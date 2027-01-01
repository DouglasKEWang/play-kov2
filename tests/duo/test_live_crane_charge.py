"""Two distinct receipts and the rotated wheel in Zuo Ci's room."""
import unittest

if __package__:
    from .live_crane_charge import CraneCharge, DRAGON, WATER
    from .pgm import A, C, D, LEFT, RIGHT, UP
    from .test_live_tactics import body, pack
    from .test_live_tomb_pair import prepare
else:
    from live_crane_charge import CraneCharge, DRAGON, WATER
    from pgm import A, C, D, LEFT, RIGHT, UP
    from test_live_tactics import body, pack
    from test_live_tomb_pair import prepare


class CraneTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = prepare()
        self.s.update(section_signal=4, boss=None, enemies=[],
                      drops=[dict(source="crane_approach", observed_heal_pixels=34)])
        self.c.pop(28)
        self.m.update({36: body(800, 238), 37: body(825, 240, 8)})
        self.one, self.two = self.s["players"].values()
        self.one.update(gauge_full=0)
        self.two.update(gauge_full=1)
        pack(self.one, (WATER, 1))
        pack(self.two, (DRAGON, 1))
        self.ctrl = CraneCharge()

    def tick(self, f, busy=False):
        result = self.ctrl.poll(f, self.s, self.c, self.m, (RIGHT, A), busy=busy)
        return result[1] if result else None

    def drink(self):
        self.assertEqual(self.tick(0), (D, A))
        pack(self.one, ("0x022B", 3))
        self.one["gauge_full"] = 5
        self.assertEqual(self.tick(1), (0, A))
        self.assertIsNone(self.tick(2))
        self.assertTrue(self.ctrl.drunk)
        self.one["gauge_full"] = self.two["gauge_full"] = 0
        self.m.update({28: body(950, 241, 2, -115), 37: body(805, 238)})
        self.c[28] = dict(role=44, form=44, hp=440)

    def test_nothing_during_other_moves_or_until_the_last_barrel_is_gone(self):
        self.assertIsNone(self.tick(0, busy=True))
        self.c[31] = dict(role=65, form=65, hp=40)
        self.assertIsNone(self.tick(1))
        self.c[31]["hp"] = 0
        self.s["drops"] = []
        self.assertIsNone(self.tick(2))

    def test_halberd_bottle_waits_for_hitstun_and_last_barrel(self):
        self.s["drops"] = []
        self.m.update({36: body(820, 229), 37: body(700, 225), 28: body(640, 200, 8, -85)})
        self.c[28] = dict(role=44, form=44, hp=704)
        self.two["gauge_full"] = 2

        def step(f):
            return self.ctrl.poll(f, self.s, self.c, self.m, (0, A))

        self.assertIsNone(step(0))
        pack(self.two, (DRAGON, 1), ("0x025C", 1))
        self.c[29] = dict(role=65, form=65, hp=3)
        self.assertIsNone(step(1))
        self.c[29]["hp"] = 0
        self.m[28]["mode"] = 3
        self.assertIsNone(step(2))
        self.m[28]["mode"] = 8
        self.assertEqual(step(3)[1], (D, A))
        self.assertFalse(self.ctrl.drunk)

    def test_wheel_can_turn_left_input_to_bottom_highlight(self):
        rows = [dict(direction="4", id=DRAGON), dict(direction="2", selected=True)]
        p = dict(open_panel="items", panel_slots=rows)
        self.assertEqual(self.ctrl._steer(LEFT, p), LEFT)
        self.assertEqual(self.ctrl._steer(LEFT, p), UP)
        self.assertEqual(self.ctrl._steer(C, p), C)
        self.assertEqual(self.ctrl._steer(D, p), D)

    def test_dragon_requires_two_empty_meters_and_a_single_living_crane(self):
        self.drink()
        self.two["gauge_full"] = 1
        self.assertIsNone(self.tick(4))
        self.two["gauge_full"] = 0
        self.c[29] = dict(role=65, form=65, hp=20)
        self.assertIsNone(self.tick(5))
        self.c[29]["hp"] = 0
        self.assertEqual(self.tick(6), (RIGHT, D))

    def test_bolt_requires_dragon_debit_both_full_meters_and_real_remaining_hp(self):
        self.drink()
        self.assertEqual(self.tick(3), (RIGHT, D))
        pack(self.two, ("0x0225", 1))
        self.assertEqual(self.tick(4), (RIGHT, 0))
        self.one["gauge_full"] = 5
        self.c[28]["hp"] = 5
        self.assertIsNone(self.tick(5))
        self.two["gauge_full"] = 5
        self.assertEqual(self.tick(6), (LEFT, A))
        self.c[28]["hp"] = 1
        self.assertIsNone(self.tick(7))


if __name__ == "__main__":
    unittest.main()
