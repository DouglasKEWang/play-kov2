"""The courtyard swap requires a live pair of rulers, movement and a confirmed spare."""
import unittest

from live_halberd import HALBERD, SPEAR, Swap
from live_halberd_kings import DRAGON, HalberdKings, XIAHOU_SEAL
from pgm import A, B, C, D, DOWN, RIGHT, UP
from test_live_tactics import body, pack
from test_live_twin_kings import entry


class KingsTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = entry()
        self.s.update(section_signal=6, timer_hint=98)
        self.p, self.q = self.s["players"].values()
        self.p["weapon_id_hint"] = "0x0262"
        self.q["weapon_id_hint"] = None
        pack(self.p, (XIAHOU_SEAL, 2))
        pack(self.q, (SPEAR, 1), (DRAGON, 1))
        self.swap = Swap()
        self.swap.confirmed = HALBERD
        self.ctrl = HalberdKings(self.swap)

    def tick(self, f):
        value = self.ctrl.poll(f, self.s, self.c, self.m)
        return value[1:] if value else None

    def open(self):
        self.assertEqual(self.tick(10), (0, 0))
        self.m[29]["world_x"] -= 5
        return self.tick(11)

    def test_intro_pan_and_camera_lock_cannot_trigger(self):
        self.s.update(section_signal=5)
        self.m[29]["mode"] = 12
        self.assertEqual(self.tick(0), (0, 0))
        self.m[29]["world_x"] -= 150
        self.assertEqual(self.tick(1), (0, 0))
        self.m[29]["mode"] = 2
        self.assertEqual(self.tick(2), (0, 0))
        self.m[29]["world_x"] -= 3
        self.assertEqual(self.tick(4), (0, 0))
        self.assertEqual(self.tick(5), (0, 0))
        self.assertFalse(self.swap.active)
        self.assertFalse(self.ctrl.wheel)

    def test_held_halberd_requires_a_witnessed_swap(self):
        self.swap.confirmed = None
        self.assertIsNone(self.open())
        self.assertFalse(self.ctrl.wheel)

    def test_missing_artifact_releases_both_to_baseline(self):
        pack(self.q, (SPEAR, 1))
        self.assertIsNone(self.open())
        self.assertFalse(self.swap.active)

    def test_summon_and_swap_before_spending_dragon(self):
        self.assertEqual(self.open(), (D, D))
        self.assertEqual(self.tick(12), (0, 0))
        self.assertNotIn(2, self.ctrl.wheel)
        self.q["weapon_id_hint"] = SPEAR
        pack(self.q, (HALBERD, 1), (DRAGON, 1))
        self.c[36]["role"] = 29
        pack(self.p, (XIAHOU_SEAL, 1))
        for f in range(13, 44):
            self.assertEqual(self.tick(f)[1], 0)
        self.assertEqual(self.tick(44)[1], C)
        self.assertEqual(self.ctrl.wheel[2].code, DRAGON)
        self.assertTrue(self.swap.holding(self.q, SPEAR))

    def test_no_order_for_a_dead_seat_or_third_participant(self):
        self.c[37]["hp"] = 0
        self.assertIsNone(self.tick(10))
        self.c[37]["hp"] = 90
        self.c[38] = dict(hp=20)
        self.assertIsNone(self.tick(11))

    def test_only_break_out_once_as_kongming_not_as_summon(self):
        self.ctrl.summoned = True
        self.m[29] = body(1868, 230, 3)
        self.m[36] = body(1840, 220)
        self.c[29]["hp"] = 48
        self.c[36]["role"] = 29
        self.assertIsNone(self.ctrl._corner(1, 1, self.c, self.m, 29))
        self.c[36].update(role=5, hp=8)
        self.assertIsNone(self.ctrl._corner(1, 2, self.c, self.m, 29))
        self.c[36]["hp"] = 11
        self.assertEqual(self.ctrl._corner(1, 3, self.c, self.m, 29)[0], A | B)
        self.assertIsNone(self.ctrl._corner(1, 4, self.c, self.m, 29))

    def test_picks_spear_special_by_distance_and_vertical_reach(self):
        self.m[37] = body(1450, 208)
        self.m[29] = body(1610, 208)
        self.assertEqual(self.ctrl._cover(0, self.m, [29])[0], RIGHT)
        self.m[29] = body(1580, 208)
        self.assertEqual(self.ctrl._cover(1, self.m, [29])[0], UP)
        self.assertEqual(self.ctrl.move[2][1], "82B")
        self.m[29] = body(1530, 208, 8, -9)
        self.assertIsNone(self.ctrl._cover(2, self.m, [29]))
        self.m[29] = body(1530, 208, 8, -45)
        self.assertEqual(self.ctrl._cover(3, self.m, [29])[0], DOWN)
        self.assertEqual(self.ctrl.move[2][1], "28B")


if __name__ == "__main__":
    unittest.main()
