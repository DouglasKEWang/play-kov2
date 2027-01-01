"""Meter, target and interruption checks for the Changban mounted wave."""
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock

if __package__:
    from .live_casts import CastReview
    from .live_duo import Controller
    from .live_longban import Changban, Formation
    from .pgm import B, C, DOWN, LEFT, RIGHT, UP
    from .test_live_duo import pair
else:
    from live_casts import CastReview
    from live_duo import Controller
    from live_longban import Changban, Formation
    from pgm import B, C, DOWN, LEFT, RIGHT, UP
    from test_live_duo import pair


class MountedWave(unittest.TestCase):
    def setUp(self):
        self.wave = Formation()
        s, c, m = self.s, self.c, self.m = pair()
        s.update(chapter=3, chapter_signal=3, phase_byte=1, section_signal=2, boss=None,
                 enemies=[dict(slot=3), dict(slot=4)], edge_attacks=[dict(slot=4)])
        self.p = s["players"][2]
        self.p.update(lives_with_current=2, gauge_full=5, panel_closed=True, weapon_id_hint="0x0243")
        c.pop(28)
        c[37]["hp"] = 4
        m[37].update(world_x=387, world_y=191, mode=2, vertical_offset=0)
        for slot, x, z in ((30, 427, -75), (31, 342, -93)):
            c[slot] = dict(role=53, form=53, hp=80)
            m[slot] = dict(world_x=x, world_y=180, mode=1, vertical_offset=z)

    def poll(self, f=1, reaction=None):
        return self.wave.poll(f, self.s, self.c, self.m, reaction or {})

    def charging(self, *, near=False, left=False):
        self.p.update(weapon_id_hint="0x0242")
        self.s["sprites"][0][5] = int(left)
        self.s.update(enemies=[dict(slot=2), dict(slot=3)],
                      edge_attacks=[dict(slot=1), dict(slot=2)])
        self.c.pop(31, None)
        rows = ((99, 28, 53), (54, 8, 61), (88, 12, 61)) if near else (
            (159, 21, 93), (128, 17, 93), (143, 21, 93))
        for j, (dx, dy, hp) in enumerate(rows, 28):
            self.c[j] = dict(role=52, form=52, hp=hp)
            self.m[j] = dict(world_x=387+(-dx if left else dx), world_y=191-dy, mode=2, vertical_offset=0)

    def test_fire_arrows_start_on_a_thick_distant_line_in_both_directions(self):
        for back, front in ((LEFT, RIGHT), (RIGHT, LEFT)):
            self.wave = Formation()
            self.charging(left=front == LEFT)
            pads = []
            for f in range(15):
                if f == 13:
                    self.m[37]["mode"] = 6
                order = self.poll(f)
                self.assertIn("火弓阵", order[0])
                self.assertEqual(order[1], 0)
                pads.append(order[2])
            self.assertEqual(pads, [back]*3 + [back | DOWN]*3 + [DOWN]*3 +
                             [front | DOWN]*3 + [front | B]*3)
            self.p["gauge_full"] = 4
            self.assertIsNone(self.poll(16))
            self.assertEqual(self.wave.cover_until, 76)
            self.p["gauge_full"] = 5
            self.m[37]["mode"] = 2

    def test_close_returning_riders_allow_a_short_spear_after_guarding(self):
        self.charging(near=True)
        self.assertIsNone(self.poll(1, {2: RIGHT | C}))
        for f in range(2, 5):
            self.assertEqual(self.poll(f)[2], UP)
            for j in range(28, 31):
                self.m[j]["world_x"] -= 6
        note, one, two = self.poll(5)
        self.assertIn("长枪阵", note)
        self.assertEqual((one, two), (0, DOWN | B))

    def last_life(self):
        self.s.update(enemies=[dict(slot=1), dict(slot=2)], edge_attacks=[])
        self.s["sprites"][0][5] = 0
        self.p.update(lives_with_current=1)
        self.c[37]["hp"] = 9
        self.m[37].update(world_x=920, world_y=188)
        for slot, mode, x, y in ((28, 2, 1017, 177), (29, 1, 1059, 191)):
            self.c[slot] = dict(role=52, hp=93)
            self.m[slot] = dict(world_x=x, world_y=y, mode=mode, vertical_offset=0)

    def convoy(self):
        self.s.update(section_signal=3, enemies=[], camera=dict(x=1223, y=19),
                      road_carts=[dict(world_y=235, xywh=[76, 151, 288, 76])])
        self.m[36].update(world_x=1636, world_y=214, mode=2, vertical_offset=0)
        self.m[37].update(world_x=1637, world_y=176)
        self.c[28] = dict(role=60, hp=59)
        self.m[28].update(world_x=1501, world_y=235, mode=1, vertical_offset=-19)

    def test_early_two_rider_spear_needs_a_full_bar_then_allows_the_cart_followup(self):
        self.last_life()
        self.assertIsNone(self.poll(1))
        for f in range(2, 5):
            self.assertEqual(self.poll(f)[2], UP)
        self.assertEqual(self.poll(5)[2], DOWN | B)
        self.p["gauge_full"] = 4
        self.assertIsNone(self.poll(9))
        self.convoy()
        self.assertEqual(self.poll(900)[1:], (UP, DOWN | RIGHT))
        self.assertEqual(self.poll(901, {1: RIGHT | C})[1:], (RIGHT | C, DOWN | RIGHT))
        self.assertIsNone(self.poll(902, {2: RIGHT | C}))
        self.s["road_carts"] = [dict(world_y=170, xywh=[351, 89, 288, 73])]
        self.assertIsNotNone(self.poll(953))
        self.s["road_carts"][0]["xywh"][0] -= 1
        self.assertIsNone(self.poll(954))

    def test_two_rider_fallback_cannot_take_over_a_normal_run_or_unconfirmed_attack(self):
        self.last_life()
        for obj, key, val in ((self.p, "lives_with_current", 2), (self.p, "gauge_full", 4),
                              (self.c[37], "hp", 11), (self.m[29], "mode", 2),
                              (self.m[28], "world_y", 165), (self.c[29], "hp", 14)):
            with self.subTest(key=key):
                obj[key], old = val, obj[key]
                self.assertIsNone(self.poll(1))
                self.assertIsNone(self.poll(2))
                obj[key] = old
        self.assertIsNone(self.poll(4))
        for f in range(5, 8):
            self.assertEqual(self.poll(f)[2], UP)
        self.s["enemies"].pop()
        self.assertIsNone(self.poll(8))
        self.assertIsNone(self.wave.pressed)

    def test_first_cart_requires_airborne_archer_and_never_takes_over_an_open_wheel(self):
        self.last_life()
        self.convoy()
        self.m[36]["world_y"] = 185
        for obj, key, val in ((self.p, "gauge_full", 4), (self.p, "lives_with_current", 2),
                              (self.m[28], "vertical_offset", 0), (self.c[28], "role", 59),
                              (self.s["road_carts"][0], "world_y", 200)):
            old, obj[key] = obj[key], val
            self.assertIsNone(self.poll(1))
            obj[key] = old
        self.s["players"][1]["open_panel"] = "items"
        self.assertIsNone(self.poll(2))
        self.s["players"][1]["open_panel"] = None
        self.assertEqual(self.poll(3)[1:], (DOWN | RIGHT,) * 2)
        self.assertIsNone(self.poll(78))

    def test_convoy_keeps_a_full_guard_but_does_not_double_tap_a_short_one(self):
        self.last_life()
        self.convoy()
        for length in (3, 8):
            self.wave = Formation()
            self.assertIsNotNone(self.poll(0))
            for f in range(12, 12+length):
                self.assertIsNone(self.poll(f, {2: RIGHT | C}))
            for f in range(32+length, 40+length):
                order = self.poll(f, {1: RIGHT | C, 2: RIGHT | C})
                if length == 3:
                    self.assertEqual(order[1:], (RIGHT | C, RIGHT | DOWN))
                else:
                    self.assertIsNone(order)

    def split_charge(self):
        self.charging()
        self.s.update(section_signal=1, enemies=[dict(slot=1), dict(slot=3)], edge_attacks=[])
        self.c[29]["hp"] = 0
        self.c[28]["hp"], self.c[30]["hp"] = 48, 40
        self.m[28].update(world_x=451, world_y=165)
        self.m[30].update(world_x=227, world_y=165, mode=8)
        self.m[36].update(world_x=273, world_y=168, mode=3, vertical_offset=0)
        self.m[37].update(world_x=315, world_y=191)

    def test_critical_spear_covers_front_while_partner_pins_rear(self):
        self.split_charge()
        self.assertIsNone(self.poll(1))
        self.assertIsNone(self.poll(3))
        for f in range(4, 16):
            self.assertFalse(self.poll(f)[2] & B)
        self.m[37].update(world_x=303, world_y=199)
        self.assertEqual(self.poll(16)[1:], (0, RIGHT | B))
        self.assertEqual(self.wave.active[3], (1, 3))
        self.p["gauge_full"] = 4
        self.assertIsNone(self.poll(20))
        self.assertEqual(self.wave.cover_until, 80)

    def test_no_split_cast_when_rear_is_free_or_another_threat_appears(self):
        self.split_charge()
        for obj, field, new in (
                (self.c[37], "hp", 12), (self.c[28], "hp", 1),
                (self.m[36], "mode", 2), (self.m[36], "world_x", 359),
                (self.m[30], "mode", 3), (self.m[28], "mode", 8),
                (self.s, "enemies", [dict(slot=3)])):
            with self.subTest(field=field, new=new):
                old, obj[field] = obj[field], new
                self.assertIsNone(self.poll(1))
                self.assertIsNone(self.poll(2))
                obj[field] = old
        self.assertIsNone(self.poll(5))
        for f in range(6, 18):
            self.assertFalse(self.poll(f)[2] & B)
        self.m[30]["mode"] = 3
        self.assertIsNone(self.poll(18))
        self.assertIsNone(self.wave.pressed)

    def upper_charge(self):
        self.charging()
        self.p["weapon_id_hint"] = "0x0243"
        self.s.update(section_signal=1, enemies=[dict(slot=2)],
                      edge_attacks=[dict(slot=1), dict(slot=3)])
        self.m[36].update(world_x=433, world_y=165, mode=2, vertical_offset=0)
        self.m[37].update(world_x=374, world_y=186)
        for j, (x, y, mode) in enumerate(((545, 130, 2), (508, 128, 2), (537, 138, 1)), 28):
            self.m[j].update(world_x=x, world_y=y, mode=mode)

    def test_upper_charge_sidestep_as_third_rider_arrives_then_confirm_before_b(self):
        self.upper_charge()
        for f in range(12):
            keys = {1: RIGHT | C} if f == 3 else {}
            order = self.poll(f, keys)
            self.assertIn("火弓阵", order[0])
            self.assertEqual(order[1], keys.get(1, DOWN))
            self.assertFalse(order[2] & B)
        self.m[36].update(world_x=436, world_y=180)
        self.m[37].update(world_x=362, world_y=193)
        self.m[30].update(world_x=521, world_y=145, mode=2)
        self.assertEqual(self.poll(12)[1:], (DOWN, RIGHT | B))
        self.assertFalse(self.wave.cover_until)
        self.p["gauge_full"] = 4
        self.assertIsNone(self.poll(16))
        self.assertEqual(self.wave.cover_until, 76)

    def test_upper_charge_requires_grounded_pair_and_three_real_riders(self):
        self.upper_charge()
        for item, field, new in (
                (self.s, "section_signal", 2), (self.s, "enemies", []),
                (self.m[36], "mode", 8), (self.m[36], "vertical_offset", -8),
                (self.m[30], "vertical_offset", -1), (self.m[28], "mode", 1),
                (self.c[30], "hp", 12), (self.m[30], "world_y", 132)):
            with self.subTest(field=field, new=new):
                old, item[field] = item[field], new
                self.assertIsNone(self.poll())
                item[field] = old
        for f in range(12):
            self.assertFalse(self.poll(f)[2] & B)
        self.assertIsNone(self.poll(12))
        self.assertIsNone(self.wave.pressed)
        self.assertFalse(self.wave.cover_until)

    def test_no_arrow_on_edge_warnings_alone_or_a_retreating_group(self):
        self.charging()
        self.s["edge_attacks"].append(dict(slot=3))
        self.s["enemies"] = []
        self.assertIsNone(self.poll())
        self.s["enemies"] = [dict(slot=2)]
        self.assertIsNone(self.poll())
        self.s["enemies"].append(dict(slot=3))
        self.s["players"][1]["open_panel"] = "items"
        self.assertIsNone(self.poll())
        self.s["players"][1]["open_panel"] = None
        for f in range(12):
            self.assertFalse(self.poll(f)[2] & B)
        self.m[29]["mode"] = 8
        self.assertIsNone(self.poll(12))
        self.assertIsNone(self.wave.pressed)
        self.assertFalse(self.wave.cover_until)

    def test_short_cart_step_needs_a_free_lower_lane_and_no_other_threat(self):
        cart = dict(position_valid=True, xywh=[408, 79, 192, 74], world_y=170)
        self.s.update(road_carts=[cart], enemies=[], edge_attacks=[])
        self.c[36]["hp"] = 10
        self.c[37]["hp"] = 31
        self.s["players"][1].update(center_x=297, panel_closed=True)
        self.m[36].update(world_y=181, mode=2, vertical_offset=0)
        self.m[37].update(world_y=192)
        self.p.update(gauge_full=3)
        self.assertEqual(self.poll()[1:], (RIGHT | DOWN, RIGHT))
        self.assertFalse(self.wave.active)
        self.assertIsNone(self.poll(2, {1: RIGHT | C}))
        self.assertIsNone(self.poll(3, {2: 0}))
        for obj, field, new in (
                (self.s, "road_carts", [cart, cart]), (self.s, "section_signal", 3),
                (self.s, "enemies", [dict(slot=3)]), (self.s, "edge_attacks", [dict(slot=3)]),
                (cart, "position_valid", False), (cart, "xywh", [408, 79, 288, 74]),
                (cart, "xywh", [300, 79, 192, 74]), (self.m[37], "world_y", 180),
                (self.m[36], "world_y", 190), (self.m[36], "vertical_offset", -2),
                (self.p, "panel_closed", False), (self.c[36], "hp", 80)):
            with self.subTest(field=field, new=new):
                old, obj[field] = obj[field], new
                self.assertIsNone(self.poll(4))
                obj[field] = old

    def test_one_cast_defends_partner_and_waits_for_meter(self):
        guarded = {1: LEFT | C}
        orders = [self.poll(f, guarded) for f in range(1, 7)]
        self.assertEqual([order[1] for order in orders], [LEFT | C]*6)
        self.assertEqual([order[2] for order in orders], [UP]*3 + [DOWN | B]*3)
        self.assertFalse(self.wave.cover_until)
        self.assertIsNone(self.poll(7))
        self.p["gauge_full"] = 4
        self.assertIsNone(self.poll(8))
        self.assertEqual(self.wave.cover_until, 68)
        self.p["gauge_full"] = 5
        self.assertIsNone(self.poll(69))

    def test_missing_ground_marker_duplicate_slot_and_lone_target_do_not_cast(self):
        self.s["enemies"].pop(0)
        self.assertIsNone(self.poll())
        self.s["enemies"].append(dict(slot=3))
        self.m[30]["vertical_offset"] = -90
        self.assertIsNone(self.poll())
        self.m[30]["vertical_offset"] = -75
        self.m[31]["world_y"] = 223
        self.assertIsNone(self.poll())
        self.m[31]["world_y"] = 180
        self.c[30]["hp"] = 1
        self.assertIsNone(self.poll())
        self.c[30]["hp"] = 80
        self.assertIsNotNone(self.poll())

    def test_neither_an_interrupted_input_nor_a_missing_frame_locks_the_partner(self):
        self.assertEqual(self.poll()[2], UP)
        self.assertIsNone(self.poll(2, {2: RIGHT | C}))
        self.assertIsNone(self.poll(3))
        self.assertIsNone(self.poll(4))
        self.assertFalse(self.wave.cover_until)
        self.assertEqual(self.poll(100)[2], UP)
        self.assertIsNone(self.poll(102))
        self.assertFalse(self.wave.active)

    def test_target_left_the_screen_before_b(self):
        for f in range(1, 4):
            self.assertEqual(self.poll(f)[2], UP)
        self.s["enemies"] = []
        self.assertIsNone(self.poll(4))
        self.assertFalse(self.wave.pressed)
        self.assertFalse(self.wave.cover_until)

    def test_duo_defers_both_thunder_planners_for_exactly_sixty_frames_after_spend(self):
        ai = Controller()
        self.wave = ai.changban.formation
        for f in range(1, 7):
            self.poll(f)
        self.p["gauge_full"] = 4
        self.poll(8)
        ai.intercept.poll = Mock(return_value=None)
        ai.crowd.poll = Mock(return_value=None)
        self.s.update(enemies=[], edge_attacks=[])
        self.c[30]["hp"] = self.c[31]["hp"] = 0
        self.m[36].update(vertical_offset=0)
        for f in range(8, 68):
            ai.decide(f, self.s, self.c, self.m)
        ai.intercept.poll.assert_not_called()
        ai.crowd.poll.assert_not_called()
        ai.decide(68, self.s, self.c, self.m)
        ai.intercept.poll.assert_called_once()
        ai.crowd.poll.assert_called_once()

    def test_forbidden_during_jump_switch_boss_entry_or_escort(self):
        for row, updates in (
                (self.s, dict(phase_byte=0, section_signal=0, chapter=2, well={"entry_arrow": 1},
                              prompt="dialogue", position_suspended=True, boss={"name": "张郃"})),
                (self.p, dict(character_id=2, gauge_full=4, panel_closed=False,
                              open_panel="items", weapon_id_hint="0x025C")),
                (self.c[37], dict(form=29, hp=0)),
                (self.m[37], dict(mode=8, vertical_offset=-1))):
            old = row.copy()
            for field, value in updates.items():
                with self.subTest(field=field):
                    row[field] = value
                    self.assertIsNone(self.poll())
                    row.clear()
                    row.update(old)
        self.c[32] = dict(role=32, hp=704)
        self.assertIsNone(self.poll())

    def test_left_facing_and_observed_spend_in_review(self):
        self.s["sprites"][0][5] = 1
        for slot in (30, 31):
            self.m[slot]["world_x"] = 2*387-self.m[slot]["world_x"]
        ai = NS(changban=Changban(), enemy_hp={3: self.c[30], 4: self.c[31]})
        self.wave = ai.changban.formation
        review, events = CastReview(), []
        for f in range(8, 18):
            if f == 15:
                self.p["gauge_full"] = 4
            if f == 16:
                self.c[30]["hp"] -= 39
            order = self.poll(f)
            events.extend(review.observe(f, self.s, ai, order[1:] if order else (0, 0)))
        self.assertEqual([e["event"] for e in events], ["准备", "已按B", "确认扣气", "同槽减血"])
        self.assertEqual(events[0]["slots"], [3, 4])
        self.assertTrue(all(e["seat"] == 2 and e["move"] == "长枪阵" for e in events))


if __name__ == "__main__":
    unittest.main()
