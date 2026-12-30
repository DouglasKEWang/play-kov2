"""Fire fan and spear at the two rulers. Use only synthetic visible state."""
import unittest

if __package__:
    from .live_king_lift import KingLift
    from .live_items import WATER
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .test_live_tactics import body, pack, scene
else:
    from live_king_lift import KingLift
    from live_items import WATER
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from test_live_tactics import body, pack, scene


class KingLiftTest(unittest.TestCase):
    def setUp(self):
        self.plan, self.f = KingLift(), 50
        self.s, self.c, self.m = scene(who=5)
        second, actors, _ = scene(seat=2)
        self.s.update(chapter=6, chapter_signal=6, phase_byte=8, section_signal=7,
                      enemies=[], sprites=[[0, 0, 16, 32, 3, 0, 1], [0, 0, 16, 32, 4, 0, 2]])
        self.one, self.two = self.s["players"][1], second["players"][2]
        self.s["players"][2] = self.two
        self.one.update(weapon_id_hint="0x024C", gauge_full=1)
        self.two.update(weapon_id_hint="0x0243", gauge_full=0, sprite_index=1)
        pack(self.two, ("0x022C", 2), (WATER, 1))
        self.c[37] = dict(actors[37], hp=20)
        self.m.update({36: body(400, 190), 37: body(410, 185)})
        for slot, role, x in ((28, 44, 530), (29, 9, 580), (30, 22, 620), (33, 48, 860)):
            self.c[slot] = dict(role=role, form=role, hp=704 if slot != 33 else 31)
            self.m[slot] = body(x, 190, 8, -120 if slot == 28 else 0)
        self.sun, self.cao = self.m[29], self.m[30]

    def step(self, *, busy=False):
        self.f += 1
        answer = self.plan.poll(self.f, self.s, self.c, self.m, busy=busy)
        return answer and answer[1:]

    def select(self):
        self.assertEqual(self.step(), (0, 0))
        self.sun.update(mode=2)
        self.cao.update(mode=2)
        self.assertEqual(self.step(), (0, 0))
        self.sun["world_x"] -= 6
        self.assertEqual(self.step(), (0, C))
        self.row = dict(id=WATER, count=1, direction="7")
        self.two.update(open_panel="items", panel_closed=False, panel_slots=[self.row])
        self.s["pause_combat"] = True

    def lift(self):
        self.select()
        for _ in range(20):
            first, second = self.step()
            self.assertEqual(first, 0)
            if second:
                self.assertEqual(second, LEFT | UP)
                break
        else:
            self.fail("No water selection")
        self.row["selected"] = True
        pack(self.two, ("0x022C", 2), (WATER, 1), selected=2)
        self.sun["world_x"] = 485
        self.cao["world_x"] = 525
        # The spear's wheel sets pause_combat even though the fan can act.
        moves = [self.step() for _ in range(8)]
        self.assertEqual([v[0] for v in moves], [UP] * 3 + [DOWN | B] * 3 + [0, 0])
        self.assertFalse(any(v[1] & D for v in moves))
        self.assertEqual(self.step(), (0, C))
        self.two.update(panel_closed=True, open_panel=None)
        self.s.update(pause_combat=False, effects={"bagua": dict(stone_ticks=240)})
        self.one["gauge_full"] = 0
        self.sun.update(mode=12, vertical_offset=-20)
        self.cao.update(mode=12, vertical_offset=-18)

    def drink(self):
        self.lift()
        for _ in range(18):
            keys = self.step()
            if keys == (0, D):
                break
            self.assertEqual(keys, (0, 0))
        else:
            self.fail("Water was not used")
        self.assertFalse(self.plan.debited)
        self.assertEqual(self.step(), (0, 0))
        self.assertFalse(self.plan.debited)

    def align(self):
        self.drink()
        pack(self.two, ("0x022C", 2))
        self.two["gauge_full"] = 5
        self.assertEqual(self.step(), (RIGHT, RIGHT))
        self.assertTrue(self.plan.debited)
        self.m[36], self.m[37] = body(450, 190), body(453, 190)
        self.assertEqual(self.step(), (0, 0))
        self.s["effects"]["bagua"]["stone_ticks"] = 120

    def tap(self):
        self.align()
        self.assertEqual(self.step(), (RIGHT | A, RIGHT))

    def launch(self):
        self.tap()
        self.c[29]["hp"] -= 21
        self.sun.update(mode=8, world_x=515, vertical_offset=-45)
        for _ in range(40):
            keys = self.step()
            if self.plan.launch is not None:
                self.assertEqual(keys, (0, DOWN))
                return
            self.assertFalse(keys[1] & B)
        self.fail("No spear launch after a confirmed rightward rebound")

    def hit(self):
        self.launch()
        self.assertEqual([self.step()[1] for _ in range(7)], [DOWN] * 3 + [UP | B] * 4)
        self.two["gauge_full"] = 4
        self.c[29]["hp"] -= 38
        for _ in range(42):
            key = self.step()
            if self.plan.fan is not None:
                self.assertEqual(key, (DOWN, 0))
                return
        self.fail("No fan follow-up during a confirmed spear hit")

    def follow(self):
        self.hit()
        self.assertEqual([self.step() for _ in range(11)],
                         [(DOWN, 0)] * 3 + [(DOWN | RIGHT, 0)] * 4 + [(RIGHT | A, 0)] * 4)
        self.cao.update(mode=8, vertical_offset=-56)
        self.m[37]["world_x"] = 478

    def test_only_two_confirmed_players_with_original_gear_and_one_water(self):
        self.assertIsNone(self.step(busy=True))
        for obj, prop, value in ((self.s, "phase_byte", 2), (self.s, "section_signal", 8),
                                 (self.s, "pause_combat", True), (self.c[37], "hp", 25),
                                 (self.c[36], "hp", 0), (self.c[37], "form", 5),
                                 (self.one, "weapon_id_hint", "0x024D"), (self.two, "gauge_full", 1),
                                 (self.one, "gauge_full", 0), (self.m[37], "vertical_offset", -1),
                                 (self.c[29], "hp", 703), (self.cao, "world_x", 575)):
            saved, obj[prop] = obj[prop], value
            self.assertIsNone(self.step(), (prop, value))
            obj[prop] = saved
        for seat in (1, 2):
            p = self.s["players"].pop(seat)
            self.assertIsNone(self.step())
            self.s["players"][seat] = p
        pack(self.two, (WATER, 2))
        self.assertIsNone(self.step())
        pack(self.two, ("0x022C", 3))
        self.assertIsNone(self.step())
        self.assertIsNone(self.plan.start)

    def test_lift_waits_for_approach_and_cancels_if_too_close(self):
        self.select()
        self.sun["world_x"] = 459
        self.assertEqual(self.step(), (0, C))
        self.assertTrue(self.plan.done)

    def test_wrong_body_or_visible_reinforcements_do_not_enter(self):
        self.m[28]["vertical_offset"] = -80
        self.assertIsNone(self.step())
        self.plan = KingLift()
        self.m[28]["vertical_offset"] = -130
        self.s["enemies"] = [dict(slot=6)]
        self.assertIsNone(self.step())
        self.plan = KingLift()
        self.s["enemies"] = []
        self.c[31], self.m[31] = self.c[29].copy(), self.sun.copy()
        self.assertIsNone(self.step())

    def test_preselected_water_waits_for_actual_lift_and_spends_only_once(self):
        pack(self.two, (WATER, 1), ("0x022C", 2))
        self.assertEqual(self.step(), (0, 0))
        self.sun.update(world_x=540, mode=2)
        self.cao["mode"] = 2
        self.assertEqual(self.step(), (0, 0))
        self.sun["world_x"] = 485
        self.assertEqual([self.step() for _ in range(8)],
                         [(UP, 0)] * 3 + [(DOWN | B, 0)] * 3 + [(0, 0)] * 2)
        self.one["gauge_full"] = 0
        self.assertEqual(self.step(), (0, 0))
        self.s["effects"] = {"bagua": dict(stone_ticks=250)}
        self.sun.update(mode=12, vertical_offset=-20)
        self.cao.update(mode=12, vertical_offset=-18)
        self.assertEqual(self.step(), (0, D))
        self.assertEqual(self.step(), (0, 0))
        pack(self.two, ("0x022C", 2))
        self.two["gauge_full"] = 5
        self.assertNotEqual(self.step()[1], D)
        self.assertTrue(self.plan.debited)

    def test_slot_change_closes_only_our_own_pending_water_wheel(self):
        self.select()
        self.c[31], self.m[31] = self.c.pop(29), self.m.pop(29)
        self.assertEqual(self.step(), (0, C))
        self.assertTrue(self.plan.done)
        self.setUp()
        pack(self.two, (WATER, 1))
        self.step()
        self.sun.update(world_x=540, mode=2)
        self.cao["mode"] = 2
        self.assertEqual(self.step(), (0, 0))
        self.two.update(open_panel="items", panel_closed=False)
        self.c[31], self.m[31] = self.c.pop(29), self.m.pop(29)
        self.assertIsNone(self.step())
        self.assertTrue(self.plan.done)

    def test_missed_lift_closes_wheel_without_spending(self):
        self.lift()
        self.sun.update(mode=2, vertical_offset=0)
        for _ in range(20):
            keys = self.step()
            if not keys:
                break
            self.assertFalse(keys[1] & D)
        self.assertTrue(self.plan.done)
        self.assertFalse(self.plan.debited)

    def test_must_have_both_inventory_debit_and_five_bars(self):
        self.drink()
        self.two["gauge_full"] = 5
        self.assertEqual(self.step(), (0, 0))
        self.assertFalse(self.plan.debited)
        self.two["gauge_full"] = 4
        pack(self.two, ("0x022C", 2))
        self.assertIsNone(self.step())
        self.assertTrue(self.plan.done)
        self.assertFalse(self.plan.debited)

    def test_skip_tap_without_lift_height_facing_and_both_rulers_in_line(self):
        self.align()
        for obj, prop, value in ((self.sun, "vertical_offset", -25), (self.cao, "mode", 8),
                                 (self.cao, "world_y", 220), (self.cao, "world_x", 565),
                                 (self.s, "pause_combat", True)):
            old, obj[prop] = obj[prop], value
            self.assertEqual(self.step(), (0, 0))
            obj[prop] = old
        self.s["sprites"][1][5] = 1
        self.assertEqual(self.step(), (0, RIGHT))
        self.assertIsNone(self.plan.tap)

    def test_rebound_needs_damage_direction_and_height(self):
        self.tap()
        self.sun.update(mode=8, world_x=515, vertical_offset=-45)
        for _ in range(30):
            self.assertFalse(self.step()[1] & B)
        self.assertIsNone(self.plan.launch)
        self.c[29]["hp"] -= 16
        self.sun["world_x"] = 480
        self.assertEqual(self.step(), (0, 0))
        self.sun.update(world_x=515, vertical_offset=-16)
        self.assertEqual(self.step(), (0, 0))
        self.sun["vertical_offset"] = -32
        self.assertEqual(self.step(), (0, DOWN))

    def test_hit_during_the_tap_drops_queued_inputs(self):
        for slot in (36, 37):
            with self.subTest(slot=slot):
                self.setUp()
                self.tap()
                self.m[slot]["mode"] = 8
                self.assertIsNone(self.step())
                self.assertTrue(self.plan.done)

    def test_hold_new_actions_during_pause_or_obscured_portraits_and_gear(self):
        for stage in ("launch", "fan", "catch"):
            with self.subTest(stage=stage):
                self.setUp()
                if stage == "launch":
                    self.tap()
                    self.c[29]["hp"] -= 21
                    self.sun.update(mode=8, world_x=515, vertical_offset=-45)
                    for _ in range(26):
                        self.step()
                    expected = (0, DOWN)
                elif stage == "fan":
                    self.launch()
                    self.c[29]["hp"] -= 38
                    for _ in range(35):
                        self.step()
                    expected = (DOWN, 0)
                else:
                    self.follow()
                    expected = (RIGHT | A, DOWN)
                self.s["pause_combat"] = True
                self.assertEqual(self.step(), (0, 0))
                self.s["pause_combat"] = False
                for seat in (1, 2):
                    p = self.s["players"].pop(seat)
                    self.assertEqual(self.step(), (0, 0))
                    self.s["players"][seat] = p
                    for attr in ("character_id", "weapon_id_hint"):
                        value, p[attr] = p[attr], None
                        self.assertEqual(self.step(), (0, 0))
                        p[attr] = value
                self.assertIsNone(getattr(self.plan, stage))
                self.assertEqual(self.step(), expected)

    def test_brief_portrait_flash_does_not_restart_an_existing_launch(self):
        self.launch()
        for _ in range(6):
            self.step()
        spear = self.s["players"].pop(2)
        self.assertEqual(self.step(), (0, UP | B))
        self.s["players"][2] = spear
        self.assertEqual(self.step(), (0, 0))

    def test_stop_when_charge_is_lost_during_launch(self):
        self.launch()
        for _ in range(3):
            self.assertEqual(self.step(), (0, DOWN))
        self.two["gauge_full"] = 0
        self.assertIsNone(self.step())
        self.assertTrue(self.plan.done)

    def test_no_followup_without_another_hit(self):
        self.launch()
        for _ in range(80):
            keys = self.step()
            if keys is None:
                break
            self.assertFalse(keys[0] & A)
        self.assertTrue(self.plan.done)
        self.assertIsNone(self.plan.fan)

    def test_flash_and_suspended_position_wait_before_landing_chase(self):
        self.follow()
        players = self.s["players"]
        self.s.update(players={}, chapter=None, section_signal=None, pause_combat=True)
        self.assertEqual(self.step(), (0, 0))
        self.assertIsNone(self.plan.catch)
        self.s.update(players=players, chapter=6, section_signal=8, pause_combat=False)
        self.cao["vertical_offset"] = -15
        self.assertEqual(self.step(), (0, 0))
        self.cao["vertical_offset"] = -56
        self.assertEqual([self.step() for _ in range(9)],
                         [(RIGHT | A, DOWN)] * 4 + [(RIGHT | A, UP | A)] * 2
                         + [(0, UP | A)] * 2 + [(0, 0)])
        self.assertTrue(all(seat.reserve_seals for seat in self.plan.team.team))
        self.s["position_suspended"] = True
        self.assertEqual(self.step(), (0, 0))
        self.s["position_suspended"] = False
        self.c[29]["hp"] = 0
        self.assertIsNotNone(self.step())
        self.c[30]["hp"] = 0
        self.assertIsNone(self.step())

    def test_gear_swap_gap_or_replaced_ruler_cannot_resume_a_hit(self):
        for event in ("gear", "slot", "hurt", "busy", "gap"):
            with self.subTest(event=event):
                self.setUp()
                self.hit()
                if event == "gear":
                    self.two["weapon_id_hint"] = "0x0242"
                elif event == "slot":
                    self.c[32], self.m[32] = self.c.pop(29), self.m.pop(29)
                elif event == "hurt":
                    self.m[36]["mode"] = 8
                elif event == "gap":
                    self.f += 1
                self.assertIsNone(self.step(busy=event == "busy"))
                self.assertIsNone(self.step())


if __name__ == "__main__":
    unittest.main()
