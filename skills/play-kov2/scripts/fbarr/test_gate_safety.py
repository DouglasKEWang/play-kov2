"""Avoid walking into ground blasts and starting a wheel on a second guard."""
import unittest

if __package__:
    from .live_zhoutai import GateSpear
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .test_live_tactics import body
    from .test_live_zhoutai import gate
else:
    from live_zhoutai import GateSpear
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from test_live_tactics import body
    from test_live_zhoutai import gate


class Footwork(unittest.TestCase):
    def setUp(self):
        self.ai = GateSpear()
        self.ai.opened_with_rush = True
        self.s, self.c, self.m = gate(37)
        self.s.update(section_signal=2, camera=dict(x=800, y=30))
        self.m[37] = body(1032, 213)
        self.s["sprites"].append([270, 123, 96, 63, 4, 0, 0x617216])

    def threatened(self, key):
        return self.ai.step_into_blast(self.s, self.c, self.m, key)

    def test_live_footprint_only_while_stepping_in(self):
        for key in (RIGHT, RIGHT | UP, RIGHT | DOWN):
            self.assertTrue(self.threatened(key))
        for key in (LEFT, LEFT | DOWN, UP, DOWN, 0, RIGHT | LEFT,
                    RIGHT | A, RIGHT | B, RIGHT | C, RIGHT | D):
            self.assertFalse(self.threatened(key))
        self.m[37]["world_x"] = 1180
        self.assertTrue(self.threatened(LEFT))
        self.assertFalse(self.threatened(RIGHT))
        self.s["sprites"].pop()
        self.assertFalse(self.threatened(LEFT))

    def test_reject_unrelated_effects_and_stale_targets(self):
        for row, key, bad in ((self.s["sprites"][-1], -1, 0x617217),
                              (self.s["sprites"][-1], 4, 8),
                              (self.s["sprites"][-1], 2, 64),
                              (self.s["camera"], "x", None),
                              (self.s, "section_signal", 1),
                              (self.m[37], "world_y", 172),
                              (self.m[37], "world_x", 1000),
                              (self.m[37], "mode", 3),
                              (self.c[28], "role", 35)):
            old, row[key] = row[key], bad
            self.assertFalse(self.threatened(RIGHT))
            row[key] = old
        self.ai.opened_with_rush = False
        self.assertFalse(self.threatened(RIGHT))
        self.ai.opened_with_rush = True
        self.c[29]["hp"] = self.c[35]["hp"] = 0
        self.assertFalse(self.threatened(RIGHT))

    def test_only_a_second_guard_is_suppressed(self):
        hold = LEFT | C
        def press(f, now, last):
            return self.ai.retap(f, self.s, self.c, self.m, now, last)
        self.assertFalse(press(0, hold, 0))
        self.assertFalse(press(1, hold, hold))
        self.assertFalse(press(2, UP, hold))
        for now in (hold, RIGHT | C):
            self.assertTrue(press(3, now, UP))
            self.assertTrue(press(12, now, 0))
            self.assertTrue(press(16, now, 0))
            self.assertFalse(press(17, now, 0))
        for now in (0, C, A | B, D, DOWN):
            self.assertFalse(press(4, now, 0))
        self.ai.opened_with_rush = False
        self.assertFalse(press(4, hold, 0))
