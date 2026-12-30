"""Joint defence, a safe cover throw and two bears beyond the camera."""
import unittest

if __package__:
    from .live_tomb_entry import CraneCover, _IceCorridor
    from .live_tomb_pair import Bears
    from .pgm import C, D, LEFT, RIGHT, DOWN
    from .test_live_tactics import body, pack
    from .test_live_tomb_entry import passage
else:
    from live_tomb_entry import CraneCover, _IceCorridor
    from live_tomb_pair import Bears
    from pgm import C, D, LEFT, RIGHT, DOWN
    from test_live_tactics import body, pack
    from test_live_tomb_entry import passage


class FrontGuardTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b = body(326, 190), body(320, 196)
        self.foes = {28: (72, 387, 212, 8, -32), 29: (72, 290, 241, 8, -180)}
        self.path = _IceCorridor()

    def tick(self, f):
        return self.path.front_guard(f, self.a, self.b, self.foes)

    def test_guard_covers_grounded_block_but_not_launch(self):
        self.assertEqual(self.tick(42)[1:], (RIGHT | C,) * 2)
        self.a.update(mode=8)
        self.assertEqual(self.tick(43)[1:], (RIGHT | C,) * 2)
        self.a.update(vertical_offset=-5)
        self.assertIsNone(self.tick(44))
        self.a.update(mode=2, vertical_offset=0)
        self.assertIsNone(self.tick(45))

    def test_no_early_press_or_block_after_window(self):
        self.foes[28] = (72, 387, 212, 8, -40)
        self.assertIsNone(self.tick(1))
        self.foes[28] = (72, 391, 212, 8, -26)
        self.assertIsNotNone(self.tick(2))
        self.assertIsNone(self.tick(40))


class CraneTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = passage()
        self.s.update(section_signal=5)
        self.spear = self.s["players"][2]
        self.fan = self.s["players"][1]
        self.fan["gauge_full"] = 0
        self.spear["gauge_full"] = 0
        pack(self.fan, ("0x0228", 1))
        pack(self.spear, ("0x022D", 1), ("0x021B", 1))
        self.c[36]["hp"] = 7
        self.c[28] = dict(role=65, form=65, hp=120)
        self.c[29] = dict(role=44, form=44, hp=704)
        self.m.update({28: body(1790, 170, 1, -2), 29: body(1446, 200, 3, -85),
                       36: body(1761, 210), 37: body(1754, 225)})
        self.plan = CraneCover()

    def tick(self, f, keys=(0, 0)):
        return self.plan.poll(f, self.s, self.c, self.m, keys)

    def hovering(self):
        self.assertEqual(self.tick(1, (LEFT, DOWN))[1], (D, DOWN))
        pack(self.fan)
        self.tick(2)
        self.c[28]["hp"] = 0
        self.c[29]["hp"] = 276
        self.m.update({36: body(1532, 162), 37: body(1678, 161), 29: body(1470, 198, 3, -85)})

    def test_manual_only_after_confirmation_and_close_escort(self):
        self.m[28]["vertical_offset"] = -11
        self.assertIsNone(self.tick(5))
        self.m[28]["vertical_offset"] = -1
        self.assertIsNone(self.tick(6, (0, D)))
        self.assertEqual(self.tick(7)[1], (D, 0))
        self.assertNotEqual(self.tick(8)[1][0], D)

    def test_wait_for_a_clear_lane_and_a_sustained_hover(self):
        self.hovering()
        for f in range(3, 39):
            self.assertIsNone(self.tick(f))
        self.assertEqual(self.tick(39)[1], (0, D))
        pack(self.spear, ("0x021B", 1))
        self.assertEqual(self.tick(40)[1], (0, 0))
        self.assertIsNone(self.tick(41))

    def test_gap_or_moving_partner_resets_the_wait(self):
        self.hovering()
        for f in range(3, 25):
            self.assertIsNone(self.tick(f))
        self.assertIsNone(self.tick(36))
        for f in range(37, 64):
            self.assertIsNone(self.tick(f))
        self.assertIsNone(self.tick(64, (LEFT, 0)))
        self.c[29]["form"] = 65
        for f in range(65, 112):
            self.assertIsNone(self.tick(f))


class BearTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = passage()
        self.s.update(section_signal=7, phase_byte=8, camera=dict(x=829, y=16))
        self.c[28] = dict(role=67, form=67, hp=140)
        self.c[29] = dict(role=67, form=67, hp=20)
        self.m.update({28: body(790, 210), 29: body(1339, 230),
                       36: body(1245, 210), 37: body(1245, 215)})
        self.plan = Bears()
        pack(self.s["players"][2], ("0x022C", 3))

    def tick(self, f):
        return self.plan.poll(f, self.s, self.c, self.m)

    def test_turn_back_only_on_confirmed_ko_and_cover_once(self):
        self.assertEqual(self.tick(191)[1:], (DOWN, DOWN))
        self.c[29]["hp"] = 0
        self.assertEqual(self.tick(192)[1:], (LEFT, LEFT))
        self.m.update({36: body(964, 217), 37: body(1011, 215)})
        self.assertEqual(self.tick(193)[1:], (LEFT, D))
        pack(self.s["players"][2], ("0x022C", 2))
        self.assertEqual(self.tick(194)[2], 0)
        self.assertEqual(self.tick(195)[2], LEFT)
        self.c[28]["hp"] = 0
        self.assertIsNone(self.tick(196))

    def test_boss_or_front_bear_on_screen_keeps_normal_controls(self):
        self.m[29]["world_x"] = 1250
        self.assertIsNone(self.tick(1))
        self.m[29]["world_x"] = 1339
        self.c[30] = dict(role=9, form=9, hp=704)
        self.assertIsNone(self.tick(2))
