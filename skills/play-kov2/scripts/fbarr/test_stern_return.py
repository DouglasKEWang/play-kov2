"""Protect only a stranded final spear in the Gan Ning encounter."""
import unittest

if __package__:
    from .live_deck import DeckDefense
    from .live_duo import Controller
    from .live_ganning import ShipSpear
    from .test_live_ship import confrontation, poll
    from .test_live_tactics import pack
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
else:
    from live_deck import DeckDefense
    from live_duo import Controller
    from live_ganning import ShipSpear
    from test_live_ship import confrontation, poll
    from test_live_tactics import pack
    from pgm import A, B, C, DOWN, LEFT, RIGHT, UP


class RearGuard(unittest.TestCase):
    def setUp(self):
        self.ai = Controller()
        self.s, self.c, self.m = confrontation(hp=660, distance=-32)
        self.p = self.s["players"][2]
        self.c[35] = dict(role=63, form=63, hp=44)
        self.m[35] = dict(self.m[37], world_x=self.m[37]["world_x"]+100,
                          world_y=self.m[37]["world_y"]-5, mode=8)
        self.s["edge_attacks"] = [dict(slot=8, is_boss=False, shape=0x5076AE)]

    def duo(self):
        self.s["players"][1] = dict(self.p, character_id=5, weapon_id_hint="0x0248")
        self.c[37]["hp"] = 48
        self.c[36] = dict(hp=20, role=5, form=5)
        self.m[36] = dict(self.m[37])
        self.m[37]["mode"] = 3
        self.s["edge_attacks"][0]["shape"] = 0x5074D4

    def step(self, f=1, keys=(0, A)):
        return self.ai._stern_cover(f, self.s, self.c, self.m, keys)

    def test_one_beat_on_a_new_press_without_swallowing_the_attack(self):
        self.assertEqual(self.step(), (0, DOWN))
        self.assertEqual(self.step(2), (0, A))
        self.assertEqual(self.step(3), (0, A))
        self.assertEqual(self.step(4, (0, 0)), (0, 0))
        self.m[35]["world_y"] += 12
        self.assertEqual(self.step(5), (0, UP))
        self.assertEqual(self.step(6, (0, A | B)), (0, A | B))

    def test_rear_guard_tracks_both_sides_and_hands_off_when_the_threat_moves(self):
        self.duo()
        self.assertEqual(self.step(1, (LEFT, A)), (RIGHT, A))
        self.m[35]["mode"] = 2
        self.assertEqual(self.step(2, (0, 0)), (RIGHT, 0))
        self.m[35]["world_y"] += 40
        self.assertEqual(self.step(3), (0, A))
        self.m[35]["world_y"] -= 40
        self.assertEqual(self.step(4), (0, A))
        self.m[35].update(mode=8, world_x=self.m[37]["world_x"]-100)
        self.m[28]["world_x"] += 64
        self.assertEqual(self.step(5), (LEFT, A))
        self.c[35]["hp"] = 0
        self.assertEqual(self.step(6), (0, A))

    def test_paired_step_never_takes_a_queued_defense_or_a_fan_cast(self):
        self.duo()
        self.ai.reaction = {1: LEFT | C}
        self.assertEqual(self.step(1, (LEFT | C, A)), (LEFT | C, A))
        self.ai.reaction.clear()
        self.s["players"][1]["weapon_id_hint"] = "0x024C"
        self.assertEqual(self.step(2), (0, A))
        self.s["players"][1]["weapon_id_hint"] = "0x0248"
        self.assertEqual(self.step(3), (RIGHT, A))
        self.m[35]["mode"] = 2
        self.assertEqual(self.step(6), (0, A))

    def test_only_a_grounded_opposed_rising_cut(self):
        for actor, key, new in (
                (self.s, "transition", "out"), (self.s, "second_boss", True),
                (self.p, "position_valid", False), (self.p, "weapon_id_hint", "0x0242"),
                (self.p, "character_id", 2), (self.c[37], "form", 1), (self.c[28], "role", 44),
                (self.c[35], "form", 53), (self.m[35], "mode", 2), (self.m[35], "vertical_offset", -2),
                (self.m[35], "world_x", self.m[37]["world_x"]+63),
                (self.m[28], "world_x", self.m[37]["world_x"]+72),
                (self.s["edge_attacks"][0], "shape", 0x5084F2)):
            with self.subTest(key=key, value=new):
                old = actor.get(key)
                actor[key] = new
                self.assertEqual(self.step(), (0, A))
                actor[key] = old


class SternReturn(unittest.TestCase):
    def setUp(self):
        self.ai = Controller()
        self.s, self.c, self.m = confrontation(bars=5, hp=704, mode=1)
        self.p = self.s["players"][2]
        self.p.update(clipped_edge="bottom", position_valid=False, center_x=None, lane_y=None)
        self.s.update(pause_combat=True, camera={"x": 398, "y": 23})
        self.m[37].update(mode=2, vertical_offset=0, world_y=247)

    def step(self, keys=(0, 0)):
        return self.ai._street_recovery(self.s, self.c, self.m, keys)

    def test_empty_bead_slot_allows_a_critical_spear_to_rejoin_the_entrance(self):
        self.p.update(gauge_full=3)
        self.c[37]["hp"] = 10
        pack(self.p, ("0x0225", 1), ("0x0226", 1))
        for obj, field, value in (
                (self.p, "inventory_slot_count", 1), (self.p, "gauge_full", 2),
                (self.p["item_candidates"][0], "id", "0x021B"),
                (self.p["item_candidates"][1], "id", "0x022A"),
                (self.c[37], "hp", 11), (self.c[37], "form", 5),
                (self.m[28], "mode", 2), (self.c[28], "hp", 550)):
            with self.subTest(field=field, value=value):
                previous = obj[field]
                obj[field] = value
                self.assertEqual(self.step(), (0, 0))
                obj[field] = previous
        self.assertEqual(self.step(), (0, UP))
        self.assertTrue(self.ai.ship_spear.recovered)
        self.assertFalse(self.ai.tactics.items.stern.banked)
        self.assertFalse(self.ai.tactics.items.stern.stranded)
        self.assertFalse(self.p["position_valid"])

    def test_only_nudge_inward_until_position_recovers(self):
        self.assertEqual(self.step(), (0, UP))
        self.assertTrue(self.ai.ship_spear.recovered)
        self.assertFalse(self.p["position_valid"])
        self.assertIsNone(self.p["center_x"])
        self.assertIsNone(self.p["lane_y"])
        self.p.update(position_valid=True, clipped_edge=None)
        self.s.update(pause_combat=False)
        self.assertEqual(self.step((0, RIGHT)), (0, RIGHT))
        self.assertFalse(self.ai.returning)

    def test_keep_the_earlier_deck_peril_separate_from_the_loaded_bead_opener(self):
        from types import SimpleNamespace
        self.ai.deck = SimpleNamespace(stranded=False)
        self.p.update(gauge_full=2, item_candidates=[dict(slot=1, id="0x022A", count=1)])
        self.assertEqual(self.step(), (0, 0))
        self.ai.deck.stranded = True
        self.assertEqual(self.step(), (0, UP))
        self.s["transition"] = "fade"
        self.assertEqual(self.step(), (0, 0))

    def test_dry_spear_spends_naval_only_as_a_distant_target_lands(self):
        s, c, m = confrontation(0, distance=230, hp=355, mode=8, height=-26)
        p = s["players"][2]
        c[37]["hp"] = 10
        pack(p, ("0x0223", 1), ("0x0226", 1))
        stern = self.ai.tactics.items.stern
        self.assertIsNone(stern.choose(s, c, m))
        stern.returned = True
        self.assertEqual(stern.choose(s, c, m).code, "0x0223")
        for obj, key, value in (
                (m[28], "vertical_offset", -36), (m[28], "world_x", m[37]["world_x"]+70),
                (m[28], "world_y", m[37]["world_y"]+38), (m[28], "mode", 2),
                (c[28], "form", 63), (p, "gauge_full", 1), (p, "inventory_slot_count", 1),
                (p["item_candidates"][1], "id", "0x022A"), (p["item_candidates"][1], "id", "0x021B")):
            with self.subTest(key=key):
                before = obj[key]
                obj[key] = value
                self.assertIsNone(stern.choose(s, c, m))
                obj[key] = before
        stern.paid = "0x0223"
        self.assertIsNone(stern.choose(s, c, m))
        c[28]["hp"] = 180
        self.assertEqual(stern.choose(s, c, m).code, "0x0226")

    def test_bottle_and_beads_permit_return_on_entry_not_during_a_transfer(self):
        self.p.update(gauge_full=4)
        self.c[37]["hp"] = 38
        pack(self.p, ("0x0223", 1), ("0x022A", 3), ("0x021B", 1))
        for obj, field, value in (
                (self.p, "inventory_slot_count", 2), (self.p, "gauge_full", 2),
                (self.p["item_candidates"][2], "count", 0), (self.m[28], "mode", 2),
                (self.c[28], "hp", 460), (self.c[37], "hp", 58),
                (self.s, "position_suspended", True), (self.s, "second_boss", True)):
            with self.subTest(field=field, value=value):
                previous = obj.get(field)
                obj[field] = value
                self.assertEqual(self.step(), (0, 0))
                obj[field] = previous
        self.assertEqual(self.step(), (0, UP))
        self.assertTrue(self.ai.tactics.items.stern.returned)
        self.assertFalse(self.ai.ship_spear.quick)

    def test_one_bar_is_refilled_only_in_a_recovered_opening(self):
        s, c, m = confrontation(bars=1, hp=419, distance=155)
        p, ai = s["players"][2], self.ai.tactics
        pack(p, ("0x021B", 1), ("0x022A", 3))

        def available():
            return any(a.code == "0x021B" for a in ai._options(12, s, c, m, {2}))

        self.assertFalse(available())
        ai.items.stern.returned = True
        self.assertTrue(available())
        m[28]["mode"] = 3
        self.assertFalse(available())
        m[28]["mode"] = 2
        m[28]["world_x"] = m[37]["world_x"] + 81
        self.assertFalse(available())
        m[28]["world_x"] += 100
        p["gauge_full"] = 2
        self.assertFalse(available())

    def test_empty_spear_steps_back_from_both_sides_only_on_the_upper_rail(self):
        s, c, m = confrontation(bars=0, hp=54, distance=79, mode=3)
        d = self.ai.tactics.items.stern
        d.returned = True
        m[37]["world_y"], m[28]["world_y"] = 170, 155
        s["enemies"][0]["shape"] = 0x329BB8
        self.assertIsNone(d.retreat(s, c, m))
        d.banked = True
        self.assertEqual(d.retreat(s, c, m), DOWN | LEFT)
        m[28]["world_x"] = m[37]["world_x"] - 74
        self.assertEqual(d.retreat(s, c, m), DOWN | RIGHT)
        for obj, field, value in (
                (s["enemies"][0], "shape", 0x324AB4), (s["players"][2], "gauge_full", 1),
                (m[28], "vertical_offset", -10), (m[28], "world_y", 210),
                (m[28], "mode", 2), (m[37], "mode", 6), (m[37], "world_y", 192),
                (c[28], "hp", 350), (c[28], "role", 36)):
            with self.subTest(field=field):
                old, obj[field] = obj[field], value
                self.assertIsNone(d.retreat(s, c, m))
                obj[field] = old

    def test_back_away_from_resumed_draw_only_after_a_confirmed_naval_scroll(self):
        s, c, m = confrontation(bars=0, hp=303, distance=34, mode=8)
        c[37]["hp"] = 10
        s["enemies"][0]["shape"] = 0x329FBB
        m[37]["world_y"], m[28]["world_y"] = 181, 173
        stern = self.ai.tactics.items.stern
        stern.returned = True
        self.assertIsNone(stern.retreat(s, c, m))
        stern.paid = "0x0223"
        self.assertEqual(stern.retreat(s, c, m), DOWN | LEFT)
        m[28].update(mode=3, world_x=m[37]["world_x"]-71)
        self.assertEqual(stern.retreat(s, c, m), DOWN | RIGHT)
        for obj, key, value in (
                (s["enemies"][0], "shape", 0x33F942), (s["players"][2], "gauge_full", 1),
                (m[28], "mode", 2), (m[28], "vertical_offset", -8),
                (c[28], "hp", 215), (c[37], "hp", 11), (m[37], "world_y", 226)):
            with self.subTest(key=key):
                before = obj[key]
                obj[key] = value
                self.assertIsNone(stern.retreat(s, c, m))
                obj[key] = before
        stern.stranded = True
        self.assertIsNone(stern.retreat(s, c, m))

    def test_save_wu_with_a_bead_and_a_nearly_defeated_target(self):
        d = self.ai.tactics.items.stern
        d.returned = True
        self.c[28]["hp"] = 16
        inv = {"0x0226": 1, "0x022A": 3}
        self.assertTrue(d.valid("0x0226", inv, self.c))
        d.banked = True
        self.assertFalse(d.valid("0x0226", inv, self.c))
        self.assertTrue(d.valid("0x0226", {"0x0226": 1}, self.c))
        self.c[28]["hp"] = 140
        self.assertTrue(d.valid("0x0226", inv, self.c))

    def test_not_a_transfer_menu_missing_sprite_or_ordinary_move(self):
        for row, key, value in (
                (self.s, "phase_byte", 4), (self.s, "pause_combat", False),
                (self.s, "transition", True), (self.s, "prompt", "choice"),
                (self.s, "position_suspended", True), (self.s, "exit_hint", "left"),
                (self.p, "open_panel", True), (self.p, "panel_closed", False),
                (self.p, "position_valid", None), (self.p, "clipped_edge", None),
                (self.p, "clipped_edge", "right"), (self.p, "lives_with_current", 2),
                (self.p, "weapon_id_hint", "0x0240"), (self.p, "pose_hint", "down"),
                (self.m[37], "world_y", 246), (self.m[37], "world_y", 271),
                (self.m[37], "vertical_offset", -1), (self.m[37], "mode", 8),
                (self.c[28], "role", 63), (self.c[28], "hp", 1), (self.c[37], "hp", 0)):
            with self.subTest(key=key, value=value):
                old = row.get(key)
                row[key] = value
                self.assertEqual(self.step(), (0, 0))
                row[key] = old
        self.assertEqual(self.step((0, B)), (0, B))
        self.ai.reaction[2] = C
        self.assertEqual(self.step(), (0, 0))
        self.assertFalse(self.ai.ship_spear.recovered)

    def test_no_nudge_if_another_fighter_is_alive_or_the_camera_is_unknown(self):
        self.c[36] = dict(hp=5)
        self.assertEqual(self.step(), (0, 0))
        self.c[36]["hp"] = 0
        self.s["camera"] = None
        self.assertEqual(self.step(), (0, 0))

    def test_shorter_turn_for_a_recovered_spear_with_health_to_spare(self):
        self.ai.deck = DeckDefense()
        self.ai.deck.stranded = True
        self.p["gauge_full"] = 3
        self.assertEqual(self.step(), (0, UP))
        self.assertTrue(self.ai.tactics.items.stern.stranded)
        skill = self.ai.ship_spear
        self.assertTrue(skill.quick)
        field = confrontation(bars=3)
        self.assertEqual([poll(skill, f, field)[0] for f in range(4)], [LEFT]*3 + [RIGHT | B])
        self.assertEqual(poll(ShipSpear(), 1, field)[0], LEFT)
        self.c[37]["hp"] = 1
        self.assertEqual(self.step(), (0, UP))
        self.assertFalse(skill.quick)

    def test_release_only_on_confirmed_draw_outside_spear_reach(self):
        skill = ShipSpear()
        skill.quick = skill.recovered = True
        field = confrontation(bars=1, distance=204, mode=3)
        field[0]["enemies"][0]["shape"] = 0x329BB8
        self.assertEqual(poll(skill, 8, field)[0], 0)
        self.assertIsNone(poll(skill, 9, field, busy=True))
        field[0]["enemies"][0]["shape"] = 0x32AD2D
        self.assertIsNone(poll(skill, 10, field))
        field[0]["enemies"][0]["shape"] = 0x329BB8
        skill.quick = False
        self.assertIsNone(poll(skill, 11, field))

    def test_keep_bead_lane_and_ignore_clipping_during_an_existing_fight(self):
        self.p["item_candidates"] = [dict(slot=1, id="0x022A", count=1)]
        self.assertEqual(self.step(), (0, 0))
        self.p["item_candidates"] = None
        self.assertEqual(self.step(), (0, 0))
        self.p["item_candidates"] = []
        self.p["inventory_slot_count"] = 0
        self.p["gauge_full"] = 3
        self.assertEqual(self.step(), (0, 0))
        self.p["gauge_full"] = 5
        self.m[28]["mode"] = 2
        self.assertEqual(self.step(), (0, 0))
        self.assertFalse(self.ai.ship_spear.recovered)
        self.m[28]["mode"] = 1
        self.assertEqual(self.step(), (0, UP))
        self.m[28]["mode"] = 2
        self.p["gauge_full"] = 4
        self.assertEqual(self.step(), (0, UP))

    def test_confirm_the_same_grounded_target_through_the_turn(self):
        for eligible, shape, vertical, expected in (
                (False, 0x3297A0, 0, False), (True, 0x3297A0, 0, True),
                (True, 0x329BB8, 0, True), (True, 0x3297A0, -5, False),
                (True, 0x32AD2D, 0, False), (True, 0xFFFF, 0, False)):
            with self.subTest(eligible=eligible, shape=shape, vertical=vertical):
                field, skill = confrontation(), ShipSpear()
                skill.recovered = eligible
                self.assertEqual(poll(skill, 5, field)[0], LEFT)
                field[2][28].update(mode=3, vertical_offset=vertical)
                field[0]["enemies"][0]["shape"] = shape
                field[0]["sprites"][0][5] = 1
                if expected:
                    self.assertEqual([poll(skill, f, field)[0] for f in range(6, 10)], [LEFT]*3+[RIGHT | B])
                else:
                    self.assertIsNone(poll(skill, 6, field))
