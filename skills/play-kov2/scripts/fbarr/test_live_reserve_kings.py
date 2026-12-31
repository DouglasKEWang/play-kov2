"""Let the sword finish the last bears and keep one bottle for the spear."""
import unittest

if __package__:
    from .live_bagua_kings import BaguaKings
    from .live_reserve_kings import SwordPress
    from .live_tomb_pair import Bears
    from .pgm import A, C, DOWN, LEFT, RIGHT, UP
    from .test_live_tactics import body, pack
    from .test_live_twin_kings import entry
else:
    from live_bagua_kings import BaguaKings
    from live_reserve_kings import SwordPress
    from live_tomb_pair import Bears
    from pgm import A, C, DOWN, LEFT, RIGHT, UP
    from test_live_tactics import body, pack
    from test_live_twin_kings import entry


class LastHitTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = entry()
        self.a, self.b = self.s["players"].values()
        self.a.update(weapon_id_hint="0x0262", gauge_full=0, gauge_pixels=48, lives_with_current=2)
        self.b.update(gauge_full=0, gauge_pixels=60)
        self.m.update({36: body(1106, 224, 3), 37: body(1102, 227),
                       28: body(679, 210, 1), 29: body(1192, 229, 8, -14)})
        self.c[28].update(role=67, form=67, hp=140)
        self.c[29].update(role=67, form=67, hp=47)
        self.c[30]["hp"] = 0
        self.ctrl = Bears()

    def take(self, f=40, keys=(RIGHT | A, DOWN)):
        return self.ctrl.leave_last_hit(f, self.s, self.c, self.m, keys)

    def test_only_stop_the_spear_if_a_bar_can_be_earned(self):
        self.a["gauge_pixels"] = 47
        self.assertIsNone(self.take())
        self.a["gauge_pixels"] = 48
        self.assertEqual(self.take()[1:], (RIGHT | A, 0))
        self.assertIsNone(self.take(230))
        self.c[28]["hp"] = 0
        self.assertIsNone(self.take(231))
        self.a["gauge_full"] = 1
        self.assertIsNone(self.take(232))

    def test_protect_the_spear_and_always_allow_defence(self):
        self.a["lives_with_current"] = 1
        self.assertIsNone(self.take())
        self.a["lives_with_current"] = 2
        self.m[28]["world_x"] = 988
        self.assertIsNone(self.take())
        self.m[28]["world_x"] = 799
        self.assertIsNone(self.take(keys=(0, RIGHT | C)))
        self.c[28]["role"] = 9
        self.assertIsNone(self.take())
        self.c[28]["role"] = 67
        pack(self.b)
        self.assertIsNone(self.take())


class PressTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = entry()
        self.a, self.b = self.s["players"].values()
        self.a.update(weapon_id_hint="0x0262", gauge_full=0)
        self.b.update(gauge_full=4)
        self.m.update({29: body(1743, 184, 12, -17), 30: body(1740, 184, 12, -22),
                       36: body(1707, 191), 37: body(1706, 189)})
        self.ctrl = SwordPress(103, 29, 30)

    def keys(self, f):
        result = self.ctrl.poll(f, self.s, self.c, self.m)
        return result[1:] if result is not None else None

    def test_wait_for_both_feet_and_the_stones_to_fade(self):
        self.s["effects"] = dict(bagua=dict(stone_ticks=1))
        self.assertEqual(self.keys(103), (0, 0))
        self.s["effects"] = {}
        self.m[37] = body(1706, 189, 6)
        self.assertEqual(self.keys(104), (0, 0))
        self.assertIsNone(self.ctrl.faded)
        self.m[37] = body(1706, 189)
        for f in (105, 106, 107):
            self.assertEqual(self.keys(f), (0, 0))
        self.assertEqual(self.keys(108), (RIGHT | A, DOWN))
        self.assertEqual(self.ctrl.move, (108, "236B", RIGHT))

    def test_no_blind_cast_without_the_jump_or_a_confirmed_charge(self):
        self.ctrl.strike = 105
        self.b.update(gauge_full=3)
        self.m[29], self.m[30] = body(1862, 242), body(1728, 209)
        self.m[37] = body(1712, 197)
        self.assertEqual(self.keys(255), (0, 0))
        self.m[30] = body(1773, 224, 3, -50)
        self.assertEqual(self.keys(256), (0, 0))
        self.m[30] = body(1728, 209)
        self.assertEqual(self.keys(257), (0, DOWN))
        self.m[30], self.m[37] = body(1716, 205, 3), body(1712, 210)
        self.b["gauge_full"] = 0
        self.assertIsNone(self.keys(267))

    def test_turn_when_both_return_low_on_the_left(self):
        self.ctrl.rise = self.ctrl.strike = 105
        self.b.update(gauge_full=2)
        self.m[37] = body(1818, 218)
        self.m[29], self.m[30] = body(1704, 247), body(1628, 247)
        self.assertEqual(self.keys(215), (0, 0))
        self.ctrl.passed = True
        self.assertEqual(self.keys(216), (0, DOWN))
        self.m[37] = body(1818, 237)
        self.assertEqual(self.keys(229), (0, LEFT))
        self.assertEqual(self.keys(233), (0, DOWN))
        self.assertEqual(self.ctrl.move, (233, "28B", LEFT))
        self.c[30]["hp"] = 0
        self.assertIsNone(self.keys(234))

    def test_intercept_only_a_confirmed_counterattack(self):
        self.ctrl.strike = self.ctrl.rise = self.ctrl.counter = 209
        self.c[30]["hp"] = 5
        self.m[29], self.m[30] = body(1754, 247, 8, -15), body(1844, 245, 8)
        self.m[37] = body(1658, 245, 6)
        self.assertEqual(self.keys(304), (0, LEFT))
        self.m[37] = body(1655, 245)
        self.assertIsNone(self.keys(311))
        self.m[30] = body(1844, 245, 3)
        self.assertEqual(self.keys(312), (0, DOWN))
        self.assertEqual(self.ctrl.move, (312, "28A", LEFT))


class ReserveKingsTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = entry()
        self.a, self.b = self.s["players"].values()
        self.s.update(section_signal=8, boss=dict(name="孙权"))
        self.a.update(weapon_id_hint="0x0262", lives_with_current=2, gauge_full=1)
        self.m.update({36: body(1499, 168), 37: body(1519, 183),
                       29: body(1689, 180), 30: body(1712, 219)})
        self.ctrl = BaguaKings()

    def test_lead_from_the_sword_only_if_the_spear_has_water(self):
        pack(self.b)
        self.assertIsNone(self.ctrl.poll(20, self.s, self.c, self.m))
        pack(self.b, ("0x021B", 1))
        self.assertEqual(self.ctrl.poll(21, self.s, self.c, self.m)[1:], (RIGHT, 0))
        self.m[29]["world_x"] = 1587
        self.assertEqual(self.ctrl.poll(22, self.s, self.c, self.m)[1:], (0, 0))
        self.assertEqual(self.ctrl.poll(23, self.s, self.c, self.m)[1:], (UP, 0))

    def test_wait_for_the_spear_to_land_before_leaving_the_charge_lane(self):
        self.ctrl.saved_bar, self.ctrl.sun, self.ctrl.cao = True, 29, 30
        self.ctrl.cover = 103
        self.c[30]["hp"] = 0
        self.m[37], self.m[29] = body(1652, 247, 6), body(1822, 247, 3)
        args = self.s, self.c, self.m, [29]
        self.assertEqual(self.ctrl._pad(110, *args, 1)[0], 0)
        self.assertFalse(self.ctrl.separated)
        self.m[37] = body(1652, 247)
        self.assertEqual(self.ctrl._pad(111, *args, 1)[0], UP)
        self.m[37] = body(1652, 232)
        self.assertEqual(self.ctrl._pad(121, *args, 1)[0], RIGHT | DOWN)

    def test_critical_spear_can_back_out_before_the_last_hit(self):
        self.ctrl.saved_bar, self.ctrl.sun, self.ctrl.cao = True, 29, 30
        self.ctrl.cover = 72
        self.c[29]["hp"], self.c[30]["hp"], self.c[37]["hp"] = 14, 0, 1
        self.m.update({29: body(1871, 247, 8), 36: body(1871, 247), 37: body(1858, 247, 6)})
        self.ctrl.motion[0] = 100, 29, "236A", RIGHT
        self.assertEqual(self.ctrl._fight(105, self.s, self.c, self.m, [29])[1:], (RIGHT | A, UP))
