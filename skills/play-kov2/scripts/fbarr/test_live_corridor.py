"""The upper door belongs to the wounded last player. Never divert a live party."""
import unittest

if __package__:
    from .live_corridor import Upper, Stairs, upper_sign
    from .pgm import A, B, LEFT, RIGHT, DOWN, UP
    from .test_live_tactics import body, scene
else:
    from live_corridor import Upper, Stairs, upper_sign
    from pgm import A, B, LEFT, RIGHT, DOWN, UP
    from test_live_tactics import body, scene


def gate():
    s, c, m = scene(seat=2)
    s.update(chapter=5, chapter_signal=7, phase_byte=1, section_signal=3, enemies=[],
             camera=dict(x=1600, y=85), sprites=[[277, 89, 48, 49, 7, 2, 0x56819A]])
    s["players"][2].update(weapon_id_hint="0x0243", gauge_full=2, hp_pixels=50)
    c[37].update(hp=50)
    m[37] = body(1837, 278)
    del c[28], m[28]
    return s, c, m


class Corridor(unittest.TestCase):
    @staticmethod
    def swoop():
        s, c, m = gate()
        s["enemies"] = [dict(slot=4, shape=0x54C8FF, sprite_index=1)]
        s["sprites"].append([36, 65, 80, 36, 8, 0, 0x54C8FF])
        c[31] = dict(role=70, hp=12)
        m[31], m[37] = body(1368, 351, 3, -63), body(1477, 345)
        return s, c, m

    def test_leave_the_lane_of_a_diving_enemy_and_stop_when_it_passes(self):
        s, c, m = self.swoop()
        path = Upper()
        self.assertEqual(RIGHT | UP, path.poll(1, s, c, m)[0])
        m[31] = body(1456, 359, 3, -47)
        self.assertEqual(RIGHT | UP, path.poll(2, s, c, m)[0])
        m[31] = body(1500, 339, 3, -47)
        self.assertIsNone(path.poll(3, s, c, m))
        s["sprites"][1][5] = 1
        self.assertEqual(LEFT | DOWN, path.poll(4, s, c, m)[0])

    def test_do_not_dodge_hovering_enemies_or_cut_off_a_defense(self):
        s, c, m = self.swoop()
        path = Upper()
        self.assertIsNone(path.poll(2, s, c, m, allow_dodge=False))
        for row, key, alternate in (
                (s["enemies"][0], "shape", 0x54CB91), (s["enemies"][0], "sprite_index", -1),
                (c[31], "hp", 0), (c[31], "role", 53), (m[31], "mode", 2),
                (m[31], "vertical_offset", -14), (m[31], "world_x", 1280),
                (m[31], "world_y", 318), (m[37], "mode", 3), (m[37], "vertical_offset", -21),
                (s, "section_signal", 2), (s, "pause_combat", True),
                (s["players"][2], "panel_closed", False), (s["players"][2], "lives_with_current", 2)):
            with self.subTest(key=key, alternate=alternate):
                saved = row[key]
                row[key] = alternate
                self.assertIsNone(path.poll(2, s, c, m))
                row[key] = saved
        c[36] = dict(hp=11)
        self.assertIsNone(path.poll(3, s, c, m))

    def test_visible_sign_only_then_hold_up_without_forward(self):
        s, c, m = gate()
        path = Upper()
        self.assertTrue(upper_sign(s))
        self.assertEqual(path.poll(1, s, c, m)[0], RIGHT)
        m[37]["world_x"] = 1901
        s["sprites"] = []
        self.assertEqual(path.poll(8, s, c, m)[0], UP)
        self.assertIsNone(path.poll(300, s, c, m))

    def test_no_rerouting_without_the_original_handoff(self):
        for case in ("wrong_arrow", "side_exit", "partner", "other_seat", "spare", "strong", "full",
                     "other_weapon", "unconfirmed", "different", "foes", "unsafe", "menu", "wrong_map",
                     "chest", "missing_hp", "marker_only", "wrong_camera", "stale_arrow"):
            with self.subTest(case=case):
                s, c, m = gate()
                p = s["players"][2]
                if case == "wrong_arrow":
                    s["sprites"][0][-2] = 0
                elif case == "side_exit":
                    s.update(phase_byte=6)
                elif case == "partner":
                    c[36] = dict(hp=1)
                elif case == "other_seat":
                    s["players"][3] = p.copy()
                elif case == "spare":
                    p.update(lives_with_current=2)
                elif case == "strong":
                    c[37]["hp"] = 85
                elif case == "full":
                    p["gauge_full"] = 5
                elif case == "other_weapon":
                    p["weapon_id_hint"] = "0x0277"
                elif case == "unconfirmed":
                    p["position_valid"] = False
                elif case == "different":
                    c[37]["form"] = 14
                elif case == "foes":
                    s.update(enemies=[dict(slot=1)])
                elif case == "unsafe":
                    s.update(edge_attacks=[dict(slot=8)])
                elif case == "menu":
                    p["open_panel"] = "items"
                elif case == "wrong_map":
                    s["chapter_signal"] = 5
                elif case == "chest":
                    s.update(chests=[dict(style="iron")])
                elif case == "missing_hp":
                    c[37].pop("hp")
                elif case == "marker_only":
                    m[37].update(world_x=None)
                elif case == "wrong_camera":
                    s["camera"]["x"] = None
                elif case == "stale_arrow":
                    s["sprites"].clear()
                self.assertIsNone(Upper().poll(1, s, c, m))

    def test_sweep_both_ways_only_on_a_living_snake_and_exit_when_clear(self):
        s, c, m = gate()
        path = Upper()
        self.assertIsNotNone(path.poll(5, s, c, m))
        s.update(phase_byte=2, sprites=[], camera=dict(x=0, y=0))
        self.assertIsNone(Upper().poll(9, s, c, m))
        self.assertEqual(path.poll(9, s, c, m)[0], 0)
        m[37] = body(287, 186)
        self.assertEqual(path.poll(10, s, c, m)[0], RIGHT | DOWN)
        c[35], m[35] = dict(role=72, hp=10), body(393, 220)
        self.assertEqual(path.poll(11, s, c, m)[0], RIGHT | DOWN)
        m[35].update(world_y=213)
        self.assertEqual(path.poll(12, s, c, m)[0], RIGHT | A)
        m[35].update(world_x=212)
        self.assertEqual(path.poll(13, s, c, m)[0], LEFT | A)
        c[35].update(role=56)
        self.assertEqual(path.poll(16, s, c, m)[0], RIGHT | DOWN)
        m[37].update(world_x=973, world_y=226)
        c[35].update(role=72)
        self.assertEqual(path.poll(17, s, c, m)[0], LEFT)
        c[35].update(hp=0)
        self.assertEqual(path.poll(18, s, c, m)[0], RIGHT | UP)
        self.assertIsNone(path.poll(3000, s, c, m))


class Reinforcements(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = gate()
        self.s.update(phase_byte=3, section_signal=4, camera=dict(x=550, y=0))
        self.m[37] = body(750, 180)
        for k, x, y in ((28, 858, 160), (29, 908, 216), (35, 996, 180)):
            self.m[k] = body(x, y, mode=1, z=-88)
            self.c[k] = dict(role=53, hp=80)
        self.plan = Stairs()

    def poll(self, f):
        return (self.plan.poll(f, self.s, self.c, self.m) or (None,))[0]

    def test_turn_diagonally_before_the_sweep_near_the_right_side(self):
        for x, airborne, expected in ((348, True, RIGHT | DOWN), (226, True, RIGHT), (348, False, RIGHT)):
            with self.subTest(x=x, airborne=airborne):
                self.setUp()
                self.s["camera"]["x"] = self.m[37]["world_x"] - x
                self.s["sprites"][0][5] |= 1
                if not airborne:
                    for k in (28, 29, 35):
                        self.m[k].update(mode=2, vertical_offset=0)
                self.assertEqual(self.poll(1), expected)
                self.s["sprites"][0][5] &= ~1
                self.assertEqual([self.poll(f) for f in range(2, 9)],
                                 [DOWN] * 3 + [DOWN | RIGHT] * 3 + [RIGHT | B])
                self.s["players"][2]["gauge_full"] = 1
                self.assertFalse((self.poll(9) or 0) & B)

    def test_retreat_to_middle_while_new_soldiers_approach_not_after_landing(self):
        self.m[37]["world_x"] = 870
        self.c[35]["role"] = 59
        self.assertEqual(self.poll(1), LEFT)
        for k in (28, 29, 35):
            self.m[k].update(mode=2, vertical_offset=0)
        self.assertIsNone(self.poll(2))
        self.m[35].update(mode=1, vertical_offset=-80)
        self.m[37]["world_x"] = 750
        self.assertIsNone(self.poll(3))

    def test_turn_separately_and_recheck_before_releasing_the_skill(self):
        self.s["sprites"][0][5] = 1
        self.assertEqual(self.poll(1), RIGHT)
        self.s["sprites"][0][5] = 0
        self.assertEqual(self.poll(2), DOWN)
        self.assertTrue(any((self.poll(f) or 0) & B for f in range(3, 12)))
        self.assertIsNone(self.poll(14))

    def test_last_bar_different_target_or_lost_position_cannot_force_the_move(self):
        for case in ("bars", "lane", "rear", "different", "far", "boss", "menu", "damage",
                     "weapon", "turn", "hero", "last", "empty", "new_slots", "gap", "too_high"):
            with self.subTest(case=case):
                self.setUp()
                self.assertEqual(self.poll(1), DOWN)
                p = self.s["players"][2]
                if case == "bars":
                    p["gauge_full"] = 1
                elif case == "lane":
                    self.m[35]["world_y"] = 223
                elif case == "rear":
                    self.m[35]["world_x"] = 715
                elif case == "different":
                    self.c[35]["role"] = 59
                elif case == "far":
                    self.m[35]["world_x"] = 1050
                elif case == "boss":
                    self.s["boss"] = dict(name="孙权")
                elif case == "menu":
                    p["open_panel"] = "items"
                elif case == "damage":
                    self.c[37]["hp"] -= 1
                elif case == "weapon":
                    p["weapon_id_hint"] = "0x0248"
                elif case == "turn":
                    self.s["sprites"][0][5] = 1
                elif case == "hero":
                    self.c[37]["form"] = 11
                elif case == "last":
                    p["lives_with_current"] = 2
                elif case == "empty":
                    self.c[35]["hp"] = 0
                elif case == "new_slots":
                    for i, k in enumerate((28, 29, 35), 30):
                        self.c[i], self.m[i] = self.c.pop(k), self.m.pop(k)
                elif case == "too_high":
                    self.m[35]["vertical_offset"] = -159
                self.assertFalse(any((self.poll(f) or 0) & B for f in range(3 if case == "gap" else 2, 12)))


if __name__ == "__main__":
    unittest.main()
    unittest.main()
