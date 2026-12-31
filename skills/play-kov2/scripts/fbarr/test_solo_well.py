"""Synthetic solo Changban observations. No emulator or ROM required."""
import unittest

if __package__:
    from . import solo_well as well
    from .pgm import A, B, C, D, LEFT, RIGHT, UP
    from .test_live_chain import scene
else:
    import solo_well as well
    from pgm import A, B, C, D, LEFT, RIGHT, UP
    from test_live_chain import scene


def at_well(role=5, room=1):
    s, c, m, p, _ = scene(role, target=59)
    s.update(chapter=3, phase_byte=room, section_signal=3,
             well=dict(rim=dict(position_valid=True, world_x=1962, world_y=180),
                       adou=dict(position_valid=True)))
    p.update(inventory_slot_count=0)
    if role in (5, 16):
        p["weapon_id_hint"] = "0x0248"
    m[36].update(world_x=1823, world_y=215)
    return s, c, m, p


def pack(p, *items):
    p.update(inventory_slot_count=len(items),
             item_candidates=[dict(id=i, count=1) for i in items])


class SoloWell(unittest.TestCase):
    def test_wise_kongming_screens_one_rushing_guard_and_restarts_contact(self):
        def trial(role, bars, dx, dy, *, gap=1):
            state = at_well(role)
            s, c, m, p = state
            m[36].update(world_x=1871, world_y=160)
            p["gauge_full"] = bars
            m[28].update(world_x=1668-dx, world_y=160+dy, mode=2)
            ctrl = well.Well()
            for f in (1, 2):
                self.assertEqual(ctrl.decide(f, s, c, m)[0], RIGHT)
            m[28]["world_x"] += dx
            action = ctrl.decide(2+gap, s, c, m)[0]
            return ctrl, state[:3], action

        for case in ((5, 2, 4, 8), (16, 1, 4, 8), (16, 2, 1, 8), (16, 2, 4, 30)):
            self.assertEqual(trial(*case)[2], RIGHT)
        self.assertEqual(trial(16, 2, 4, 8, gap=2)[2], RIGHT)
        ctrl, obs, key = trial(16, 2, 4, 8)
        self.assertEqual(key, LEFT)
        self.assertIsNone(ctrl.touch)
        self.assertEqual(ctrl.decide(6, *obs)[0], well.DOWN)
        self.assertEqual(ctrl.decide(10, *obs)[0], UP | B)
        self.assertEqual(ctrl.decide(16, *obs)[0], RIGHT)
        self.assertEqual(ctrl.touch, 16)
        self.assertEqual(ctrl.decide(197, *obs)[0], RIGHT)
        self.assertEqual(ctrl.decide(198, *obs)[0], RIGHT | B)

    def formation_scene(self, bars=2, section=2):
        s, c, m, p = at_well()
        s.update(section_signal=section)
        m[36].update(world_x=1871, world_y=160)
        p["gauge_full"] = bars
        m[28].update(world_x=1593, world_y=169, mode=2)
        c[29] = dict(c[28])
        m[29] = dict(m[28], world_x=1708, world_y=166, mode=3)
        ctrl = well.Well()
        self.assertEqual(ctrl.decide(0, s, c, m)[0], RIGHT)
        return ctrl, s, c, m, p

    def test_normal_kongming_keeps_one_bar_and_needs_both_guards(self):
        for bars, room, key, val in [(1, 2, "mode", 3), (2, 3, "mode", 3),
                                      (2, 2, "mode", 2), (2, 2, "world_y", 175),
                                      (2, 2, "world_x", 1810)]:
            ctrl, s, c, m, _ = self.formation_scene(bars, room)
            m[29][key] = val
            self.assertEqual(ctrl.decide(1, s, c, m)[0], RIGHT)
        ctrl, s, c, m, _ = self.formation_scene()
        c[28]["hp"] = 0
        self.assertEqual(ctrl.decide(1, s, c, m)[0], RIGHT)

    def test_kongming_jumps_only_after_a_paid_formation_and_a_return_to_the_lip(self):
        ctrl, s, c, m, p = self.formation_scene()
        self.assertEqual(ctrl.decide(1, s, c, m)[0], LEFT)
        self.assertEqual(ctrl.decide(4, s, c, m)[0], UP)
        self.assertEqual(ctrl.decide(7, s, c, m)[0], well.DOWN | B)
        p["gauge_full"] = 1
        m[28]["mode"] = m[29]["mode"] = 12
        self.assertEqual(ctrl.decide(239, s, c, m)[0], RIGHT)
        self.assertEqual(ctrl.decide(240, s, c, m)[0], RIGHT | B)
        self.assertEqual(ctrl.jump, 240)
        self.assertIsNone(ctrl.sunk)

    def test_missing_formation_signal_cannot_force_the_jump(self):
        for what in ("position", "guard", "cost", "hp"):
            ctrl, s, c, m, p = self.formation_scene()
            self.assertEqual(ctrl.decide(1, s, c, m)[0], LEFT)
            p["gauge_full"] = 2 if what == "cost" else 1
            m[28]["mode"] = 3 if what == "guard" else 12
            m[29]["mode"] = 12
            if what == "position":
                m[36]["world_x"] = 1850
            if what == "hp":
                c[36]["hp"] -= 1
            ctrl.decide(240, s, c, m)
            self.assertIsNone(ctrl.jump)

    def test_second_bottle_only_on_a_solo_trip_already_underway(self):
        s, c, m, p = at_well(16, room=5)
        pack(p, well.FAN, well.WATER, well.BOOK)
        self.assertEqual(well.objectives(p), ())
        self.assertEqual(well.objectives(p, inside=True), (well.WATER,))
        s["camera"] = dict(x=0, y=0)
        s["drops"] = [dict(item_id=well.WATER, center_x=514, lane_y=200)]
        m[36].update(world_x=514, world_y=200)
        ctl = well.Well()
        self.assertEqual(ctl.loot._locate(1, s, m, 1, well.WATER), 0)
        self.assertEqual(ctl.decide(1, s, c, m)[0], A)
        self.assertFalse(ctl.loot.receipts.get(well.WATER))
        p["item_candidates"][1]["count"] = 2
        ctl.decide(2, s, c, m)
        self.assertEqual(ctl.loot.receipts[well.WATER]["frame"], 2)
        self.assertNotIn(well.WATER, well.objectives(p, inside=True))

    def test_existing_stack_does_not_cost_another_slot(self):
        s, c, m, p = at_well(16, room=5)
        pack(p, well.WATER, *[str(i) for i in range(6)])
        self.assertEqual(well.objectives(p, inside=True), (well.FAN, well.WATER))
        pack(p, well.WATER, *[str(i) for i in range(7)])
        self.assertEqual(well.objectives(p, inside=True), (well.WATER,))
        p["inventory_slot_count"] = 7
        self.assertEqual(well.objectives(p, inside=True), ())

    def test_goals_and_space(self):
        for role in (5, 16, 8, 19):
            s, c, m, p = at_well(role)
            fan = role in (5, 16)
            self.assertEqual(well.objectives(p),
                             ((well.FAN,) if fan else ()) + (well.WATER, well.BOOK))
            self.assertEqual(well.Well().decide(0, s, c, m)[0], UP)
            pack(p, well.WATER)
            result = well.Well().decide(0, s, c, m)
            self.assertEqual(result is not None, fan)
            p["weapon_id_hint"] = well.FAN
            self.assertIsNone(well.Well().decide(0, s, c, m))
            pack(p, *[hex(i) for i in range(7)])
            self.assertEqual(well.objectives(p), (well.WATER,))
            p.update(spent_seals=[dict(id="0x023B", count=0)], inventory_slot_count=8)
            self.assertIsNone(well.Well().decide(0, s, c, m))

    def test_requires_solo_eligible_role_and_actual_rim(self):
        for role in (2, 3, 9, 13, 20):
            s, c, m, _ = at_well(role)
            self.assertIsNone(well.Well().decide(0, s, c, m))
        for update in (dict(boss=True), dict(second_boss=True), dict(transition=True),
                       dict(prompt="choice"), dict(section_signal=1), dict(chapter=4)):
            s, c, m, _ = at_well()
            self.assertIsNone(well.Well().decide(0, dict(s, **update), c, m))
        s, c, m, p = at_well()
        s["players"][2] = p
        self.assertIsNone(well.Well().decide(0, s, c, m))
        del s["players"][2]
        s["well"].pop("rim")
        self.assertIsNone(well.Well().decide(0, s, c, m))

    def test_no_unconfirmed_bag_form_or_fragile_last_life(self):
        s, c, m, p = at_well()
        c[36].update(hp=29)
        p["lives_with_current"] = 1
        self.assertIsNone(well.Well().decide(0, s, c, m))
        c[36].update(hp=30, form=31)
        self.assertIsNone(well.Well().decide(0, s, c, m))
        c[36].update(form=5)
        for item in (dict(inventory_slot_count=1), dict(open_panel="items"),
                     dict(item_candidates=None), dict(position_valid=False)):
            s["players"][1] = dict(p, **item)
            self.assertIsNone(well.Well().decide(0, s, c, m))

    def test_wise_kongming_uses_the_last_gap_before_the_rush(self):
        for role, distance, dy, mode, hp, jump in (
                (16, 72, 2, 3, 46, True), (16, 64, 2, 3, 46, True),
                (16, 80, 2, 3, 46, False), (16, 64, 16, 3, 46, False),
                (16, 64, 2, 8, 46, False), (16, 64, 2, 3, 0, False),
                (5, 64, 2, 3, 46, False)):
            s, c, m, p = at_well(role)
            p["gauge_full"] = 1
            m[36].update(world_x=1871, world_y=160)
            c[28]["hp"] = hp
            m[28].update(world_x=1871-distance, world_y=160+dy, mode=mode, vertical_offset=-49)
            ctrl = well.Well()
            self.assertEqual(ctrl.decide(5, s, c, m)[0], RIGHT)
            self.assertEqual(ctrl.decide(180, s, c, m)[0], RIGHT)
            self.assertEqual(ctrl.decide(182, s, c, m)[0], RIGHT | B if jump else RIGHT)

    def test_jump_starts_at_contact_and_only_descent_is_recorded(self):
        s, c, m, p = at_well()
        ctl = well.Well()
        self.assertEqual(ctl.decide(48000, s, c, m)[0], UP)
        m[36].update(world_y=160)
        self.assertEqual(ctl.decide(48034, s, c, m)[0], RIGHT)
        self.assertIsNone(ctl.touch)
        m[36].update(world_x=1871)
        self.assertEqual(ctl.decide(48055, s, c, m)[0], RIGHT)
        self.assertEqual(ctl.decide(48236, s, c, m)[0], RIGHT)
        self.assertEqual(ctl.decide(48237, s, c, m)[0], RIGHT | B)
        m[36].update(world_x=1963, mode=1, vertical_offset=-36)
        self.assertEqual(ctl.decide(48242, s, c, m)[0], RIGHT)
        self.assertIsNone(ctl.sunk)
        m[36].update(world_y=400)
        self.assertEqual(ctl.decide(48275, s, c, m)[0], 0)
        self.assertEqual(ctl.sunk, 48275)
        self.assertIsNone(ctl.inside)

    def test_missed_jump_returns_ground_control(self):
        s, c, m, _ = at_well()
        m[36].update(world_x=1871, world_y=160)
        ctl = well.Well()
        for frame in (1, 183):
            ctl.decide(frame, s, c, m)
        self.assertIsNone(ctl.decide(258, s, c, m))
        self.assertIsNotNone(ctl.issue)
        self.assertIsNone(ctl.decide(259, s, c, m))

    def test_visible_drops_then_actual_receipts_across_room_transition(self):
        s, c, m, p = at_well(16, room=5)
        ctl = well.Well()
        m[36].update(world_x=607, world_y=210)
        s["chests"] = [dict(source="stream_1", floating=True, position_valid=True,
                            world_x=650, world_y=210)]
        self.assertEqual(ctl.decide(1, s, c, m)[0], A)
        codes = (well.FAN, well.WATER, well.BOOK)
        s["drops"] = [dict(item_id=well.FAN)]
        self.assertIn(well.WATER, ctl.decide(2, s, c, m)[1])
        s["drops"] = [dict(item_id=x) for x in codes]
        self.assertIn(well.FAN, ctl.decide(3, s, c, m)[1])
        self.assertFalse(ctl.report()["well_received"])
        for i, code in enumerate(codes, 1):
            pack(p, *codes[:i])
            key, _ = ctl.decide(4+i, s, c, m)
            self.assertEqual(ctl.loot.receipts[code], dict(seat=1, frame=4+i))
        self.assertEqual(key, LEFT)
        self.assertEqual(ctl.decide(11, s, c, m)[0], 0)
        self.assertEqual(ctl.decide(15, s, c, m)[0], LEFT)
        s["phase_byte"] = 1
        self.assertIsNone(ctl.decide(50, s, c, m))
        self.assertEqual(ctl.outside, 50)
        self.assertFalse(ctl.report()["well_missing"])

    def test_only_exchange_a_received_fan_after_the_last_pickup(self):
        for role in (5, 16):
            s, c, m, p = at_well(role, room=5)
            ctl = well.Well()
            ctl.hero = p["character_id"]
            ctl.arrived = ctl.inside = 1
            ctl.leaving = 21
            s.update(pause_combat=False, enemies=[])
            c[28]["hp"] = 0
            p.update(weapon_id_hint="0x0248", panel_closed=True, hud_item_id=well.FAN,
                     hud_item_count=1, selected_slot=1, inventory_slot_count=1,
                     item_candidates=[dict(slot=1, id=well.FAN, count=1)])
            self.assertEqual(ctl.decide(22, s, c, m)[0], LEFT)
            ctl.loot.receipts[well.FAN] = dict(seat=1, frame=21)
            for f in range(23, 29):
                self.assertEqual(ctl.decide(f, s, c, m)[0], 0)
            self.assertEqual(ctl.decide(29, s, c, m)[0], D)
            self.assertIsNone(ctl.exchange.swapped)
            self.assertEqual(ctl.decide(30, s, c, m)[0], 0)
            p.update(weapon_id_hint=well.FAN, hud_item_id="0x0248",
                     item_candidates=[dict(slot=1, id="0x0248", count=1)])
            for f in range(31, 47):
                self.assertEqual(ctl.decide(f, s, c, m)[0], 0)
            self.assertEqual(ctl.decide(47, s, c, m)[0], B | C)
            p.update(inventory_slot_count=0, item_candidates=[])
            self.assertEqual(ctl.decide(48, s, c, m)[0], 0)
            self.assertEqual(ctl.exchange.discarded, 48)
            self.assertEqual(ctl.decide(49, s, c, m)[0], LEFT)

    def test_unreadable_or_missing_loot_never_locks_exit(self):
        for known in (False, True):
            s, c, m, p = at_well(8, room=5)
            if not known:
                del p["item_candidates"]
            ctl = well.Well()
            ctl.decide(1, s, c, m)
            self.assertEqual(ctl.decide(1102, s, c, m)[0], LEFT)
            self.assertTrue(ctl.issue)
            self.assertFalse(ctl.loot.receipts)
