"""A late Sun Tzu book, two Xiahou summons, and an otherwise empty entrance."""
import unittest

if __package__:
    from .live_twin_kings import TwinKings
    from .live_xiahou_kings import SUN_TZU, XIAHOU_SEAL, XiahouKings
    from .test_live_twin_kings import entry
    from .test_live_tactics import body, pack
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
else:
    from live_twin_kings import TwinKings
    from live_xiahou_kings import SUN_TZU, XIAHOU_SEAL, XiahouKings
    from test_live_twin_kings import entry
    from test_live_tactics import body, pack
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP


class XiahouKingsTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = entry()
        self.s.update(section_signal=6, timer_hint=98)
        self.a, self.b = self.s["players"].values()
        self.a["weapon_id_hint"] = "0x0262"
        self.m[37] = body(1240, 180)
        pack(self.a, ("0x022A", 3), (XIAHOU_SEAL, 2))
        pack(self.b, (SUN_TZU, 1), ("0x022D", 2))
        self.ctrl = XiahouKings()

    def tick(self, f):
        act = self.ctrl.poll(f, self.s, self.c, self.m)
        return act[1:] if act else None

    def start(self):
        self.tick(1)
        self.m[29]["world_x"] -= 5
        return self.tick(2)

    def summoned(self):
        self.assertEqual(self.start(), (C, D))
        pack(self.a, (XIAHOU_SEAL, 2))
        pack(self.b, ("0x022D", 2))
        self.assertEqual(self.tick(16), (D, 0))
        pack(self.a, (XIAHOU_SEAL, 1))
        self.c[36]["role"] = 29
        self.m[36]["mode"] = 6
        self.m[37]["mode"] = 6
        self.tick(17)
        self.m[37]["mode"] = 2
        self.s["section_signal"] = 7

    def wide(self):
        self.m.update({36: body(1520, 170), 37: body(1302, 196)})
        pack(self.a, ("0x022B", 4), (XIAHOU_SEAL, 4), ("0x0233", 4))
        pack(self.b, ("0x025C", 1), (SUN_TZU, 1))

    def test_spare_halberd_stays_in_bag_while_selecting_sun_tzu(self):
        self.wide()
        self.assertEqual(self.start(), (DOWN, C))
        self.assertNotIn(1, self.ctrl.wheel)
        self.m[36]["world_y"] = 205
        self.assertEqual(self.tick(3), (C, 0))
        pack(self.b, ("0x025C", 1), (SUN_TZU, 1), selected=2)
        self.assertEqual(self.tick(16), (0, D))
        pack(self.b, ("0x025C", 1))
        pack(self.a, (XIAHOU_SEAL, 4), ("0x0233", 4))
        self.assertEqual(self.tick(17), (D, 0))
        self.c[36]["role"] = 29
        pack(self.a, (XIAHOU_SEAL, 3), ("0x0233", 4))
        self.tick(18)
        self.c[36]["role"] = 5
        self.assertEqual(self.tick(19)[0], D)
        self.assertEqual(self.ctrl.wheel[1].count, 3)
        self.assertEqual(self.tick(20)[0], 0)

    def test_wide_formation_requires_restored_spear_and_both_seals(self):
        self.wide()
        self.b["weapon_id_hint"] = "0x025C"
        self.assertIsNone(self.start())
        self.b["weapon_id_hint"] = "0x0243"
        pack(self.a, (XIAHOU_SEAL, 4))
        self.assertIsNone(self.start())

    def test_dodge_cao_return_when_sun_is_almost_defeated(self):
        self.wide()
        self.assertEqual(self.start(), (DOWN, C))
        self.ctrl.wheel[2].done = True
        self.c[29]["hp"], self.c[30]["hp"] = 47, 169
        self.m[29], self.m[30] = body(1298, 215, 8, -120), body(1334, 221, 3)
        self.m[37] = body(1479, 223)
        self.assertEqual(self.tick(3)[1], UP)
        self.assertEqual(self.tick(20)[1], UP)
        self.m[30] = body(1400, 223)
        self.assertNotEqual(self.tick(39)[1], UP)

    def test_vertical_camera_wrap_allows_only_confirmed_step_to_sun(self):
        self.wide()
        self.start()
        self.m[36]["world_y"] = 205
        self.tick(3)
        for wheel in self.ctrl.wheel.values():
            wheel.done = True
        self.c[36]["role"] = 29
        self.s.update(pause_combat=True, timer_hint=None, camera=dict(x=1111, y=65535))
        self.m.update({36: body(1146, 186, 6, -63), 37: body(1407, 220),
                       29: body(1217, 168, 3), 30: body(1702, 221, 8)})
        self.assertEqual(self.tick(30), (0, LEFT | UP))
        self.b.update(open_panel="items", panel_closed=False)
        self.assertEqual(self.tick(31), (0, 0))
        self.b.update(open_panel=None, panel_closed=True)
        self.s["camera"]["y"] = 10
        self.assertEqual(self.tick(32), (0, 0))
        self.s["position_suspended"] = True
        self.c[30]["hp"] = 0
        self.m.update({36: body(1834, 247), 37: body(1476, 239, 6), 29: body(1735, 227, 3)})
        self.assertEqual(self.tick(33), (0, 0))
        self.ctrl.second = True
        self.assertEqual(self.tick(34), (UP, 0))

    def test_entry_does_not_press_either_button_before_the_rulers_walk(self):
        self.assertIsNone(self.tick(0))
        self.assertIsNone(self.tick(1))
        self.m[29]["world_x"] -= 5
        self.assertEqual(self.tick(2), (C, D))
        self.assertEqual(self.tick(3), (0, 0))

    def test_controller_precedes_older_wheels_only_on_the_same_inventory(self):
        self.ctrl = TwinKings()
        self.assertEqual(self.start(), (C, D))

    def test_other_loadouts_do_not_commit_the_book(self):
        for item in ("0x025C", "0x021B", "0x0212", "0x0213"):
            pack(self.b, (SUN_TZU, 1), (item, 1))
            self.assertIsNone(self.start())
        pack(self.b, (SUN_TZU, 1))
        self.b["gauge_full"] = 1
        self.assertIsNone(self.start())

    def test_step_above_cao_then_use_escape_only_on_rear_strike(self):
        self.summoned()
        self.m.update({29: body(1680, 205, 8, -100), 30: body(1560, 247, 3), 37: body(1445, 215)})
        self.c[30]["hp"] = 464
        self.assertEqual(self.tick(18), (0, UP))
        self.m[29] = body(1428, 226, 3)
        self.m[30] = body(1605, 246, 8, -206)
        self.c[30]["hp"] = 241
        self.m[37] = body(1445, 240)
        self.assertEqual(self.tick(54), (0, A | B))
        self.assertNotEqual(self.tick(55)[1], A | B)

    def test_spend_last_seal_only_when_kongming_returns(self):
        self.summoned()
        self.c[36]["role"] = 5
        self.assertEqual(self.tick(30)[0], 0)
        self.m[36]["mode"] = 2
        self.assertEqual(self.tick(31)[0], D)
        self.assertEqual(self.tick(32)[0], 0)

    def test_same_lane_after_cao_goes_down_keeps_the_spear_moving(self):
        self.summoned()
        self.ctrl.turn = 20
        self.c[30]["hp"] = 0
        self.s.update(pause_combat=True, camera=dict(x=1456, y=34))
        self.m.update({36: body(1871, 247, 1), 37: body(1708, 247), 29: body(1871, 247, 8, -15)})
        self.s.update(position_suspended=True, timer_hint=None)
        self.assertEqual(self.tick(31), (0, 0))
        self.s["players"].pop(1)
        self.assertEqual(self.tick(32), (0, RIGHT))
        self.b["open_panel"] = "items"
        self.assertEqual(self.tick(33), (0, 0))
        self.b["open_panel"] = None
        self.m[37]["world_x"] += 30
        self.assertEqual(self.tick(34), (0, DOWN))
        self.c[29]["hp"] = 0
        self.assertIsNone(self.tick(35))


if __name__ == "__main__":
    unittest.main()
