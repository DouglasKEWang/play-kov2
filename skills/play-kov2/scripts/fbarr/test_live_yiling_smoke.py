"""A verified smoke bomb in northern Yiling spends one press, even if the icon changes."""
import unittest

if __package__:
    from . import test_live_yiling as fixtures
    from .item_terrain import RIPPLES, WINDOW
    from .live_throw import SMOKE, WATER
    from .pgm import D
    from .test_live_tactics import pack
else:
    import test_live_yiling as fixtures
    from item_terrain import RIPPLES, WINDOW
    from live_throw import SMOKE, WATER
    from pgm import D
    from test_live_tactics import pack


class YilingSmoke(unittest.TestCase):
    def setUp(self):
        self.t = fixtures.YilingHammer()
        self.t.setUp()
        self.t.c[28]["hp"] = 620
        self.p = self.t.p[1]
        self.p["gauge_full"] = 0
        pack(self.p, (SMOKE, 2), (WATER, 1))

    def key(self, f):
        return self.t.poll(f).get(1, (0,))[0]

    def test_one_pulse_even_if_next_selection_is_dragon_water(self):
        pack(self.p, (SMOKE, 1), (WATER, 1))
        self.assertEqual(self.key(0), D)
        pack(self.p, (WATER, 1))
        self.assertEqual([self.key(f) for f in range(1, 7)], [0] * 6)
        self.assertIsNone(self.t.ai.smoke_count)

    def test_unconfirmed_stack_never_earns_another_press(self):
        self.assertEqual(self.key(0), D)
        self.assertFalse(any(self.key(f) & D for f in range(1, 150)))
        self.p["item_candidates"] = []
        self.assertFalse(self.key(150) & D)
        pack(self.p, (SMOKE, 2), (WATER, 1))
        self.assertFalse(self.key(151) & D)
        pack(self.p, (SMOKE, 1), (WATER, 1))
        self.assertEqual(self.key(152), D)

    def test_must_wait_for_both_the_receipt_and_cooldown(self):
        self.assertEqual(self.key(0), D)
        pack(self.p, (SMOKE, 1), (WATER, 1))
        self.assertFalse(any(self.key(f) & D for f in range(1, 143)))
        self.assertEqual(self.key(143), D)

    def test_no_smoke_on_water_or_immediately_after_a_ripple(self):
        self.t.s["sprites"].append([112, 172, 16, 16, 8, 0, next(iter(RIPPLES))])
        self.assertFalse(self.key(0) & D)
        self.t.s["sprites"].pop()
        self.assertFalse(any(self.key(f) & D for f in range(1, WINDOW)))
        self.assertEqual(self.key(WINDOW), D)

    def test_do_not_guess_thrower_or_use_when_suspended(self):
        for field, key, value in ((self.p, "character_id", 14), (self.p, "weapon_id_hint", None),
                                  (self.t.c[36], "form", 26), (self.t.s, "position_suspended", True),
                                  (self.t.s, "pause_combat", True), (self.t.s, "sprites", [])):
            with self.subTest(key=key):
                original = field.get(key)
                field[key] = value
                self.assertFalse(self.key(0) & D)
                field[key] = original


if __name__ == "__main__":
    unittest.main()
