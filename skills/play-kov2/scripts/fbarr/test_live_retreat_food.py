"""Zuo Ci's exit, with observed drops and camera movement."""
import unittest

if __package__:
    from .live_tomb_pair import RetreatFood
    from .test_live_tomb_pair import prepare, body
    from .pgm import A, B, D, RIGHT, UP, LEFT
else:
    from live_tomb_pair import RetreatFood
    from test_live_tomb_pair import prepare, body
    from pgm import A, B, D, RIGHT, UP, LEFT


class RetreatFoodTest(unittest.TestCase):
    def setUp(self):
        self.ctrl = RetreatFood()
        self.s, self.c, self.m = prepare()
        self.s.update(camera={"x": 420, "y": 23}, timer_hint=10, section_signal=5, boss=None,
                      enemies=[dict(slot=1)], drops=[])
        self.s["players"][1].update(weapon_id_hint="0x024C", panel_closed=True)
        self.s["players"][2]["panel_closed"] = True
        self.c[36]["hp"], self.c[37]["hp"] = 3, 13
        self.c[28]["hp"] = 1
        self.m[28] = body(597, 199, 1, -85)
        self.m[36] = body(600, 232)
        self.food = dict(kind="food", observed_heal_pixels=38, center_x=155, lane_y=194)

    def move(self, f=0, keys=(RIGHT, RIGHT), busy=False):
        answer = self.ctrl.poll(f, self.s, self.c, self.m, keys, busy=busy)
        return answer[1] if answer else None

    def test_no_premature_exit_and_stop_after_real_heal(self):
        self.assertEqual(self.move(), (0, RIGHT))
        self.s["drops"].append(self.food)
        self.assertEqual(self.move(1), (LEFT | UP, 0))
        self.s["camera"]["x"] -= 25
        self.food.update(center_x=205)
        self.assertEqual(self.move(2), (UP, 0))
        self.s["drops"].clear()
        self.m[36]["world_y"] -= 14
        self.assertEqual(self.move(3), (A, 0))
        self.assertEqual(self.move(4), (0, 0))
        self.c[36]["hp"] += 38
        self.assertIsNone(self.move(5))
        self.assertTrue(self.ctrl.done)

    def test_shimmer_is_bounded_and_does_not_authorize_blind_tapping(self):
        self.s["drops"] = [self.food]
        self.move()
        self.s["drops"] = []
        for f in range(1, 13):
            self.assertEqual(self.move(f), (LEFT | UP, 0))
        self.assertIsNone(self.move(13))

    def test_does_not_wait_without_a_drop_forever(self):
        for f in range(142):
            self.assertEqual(self.move(f), (0, RIGHT))
        self.assertIsNone(self.move(142))

    def test_leave_combat_and_collection_to_the_team_when_unsafe(self):
        for row, key, value in ((self.c[28], "hp", 0), (self.c[28], "hp", 2),
                                (self.s, "timer_hint", 3), (self.s, "chapter_signal", 5),
                                (self.s, "enemies", [dict(slot=2)]), (self.s, "boss", {"name": "左慈"}),
                                (self.c[37], "hp", 2), (self.c[36], "hp", 10),
                                (self.m[36], "mode", 6), (self.m[28], "vertical_offset", 0),
                                (self.s["players"][2], "panel_closed", False),
                                (self.s["players"][1], "weapon_id_hint", "0x024D")):
            old, row[key] = row[key], value
            self.assertIsNone(self.move(), key)
            row[key] = old
        self.assertIsNone(self.move(keys=(B, RIGHT)))
        self.assertIsNone(self.move(keys=(RIGHT, D)))
        self.assertIsNone(self.move(busy=True))
        self.c[30] = dict(role=65, form=65, hp=25)
        self.assertIsNone(self.move())

    def test_incomplete_location_is_not_used_to_press_attack(self):
        self.food.update(center_x=None)
        self.s["drops"] = [self.food]
        self.assertEqual(self.move(), (0, RIGHT))
        self.s["drops"] = [self.food] * 2
        self.assertNotIn(A, self.move(1))


if __name__ == "__main__":
    unittest.main()
