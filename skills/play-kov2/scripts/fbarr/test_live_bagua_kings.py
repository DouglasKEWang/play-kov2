"""The fan and spear must see two real hits before either follow-up."""
import unittest

if __package__:
    from .live_bagua_kings import BaguaKings, WATER, _MANUAL, _SAILORS
    from .live_twin_kings import TwinKings
    from .pgm import A, B, C, D, DOWN, RIGHT, UP
    from .test_live_tactics import body, pack
    from .test_live_twin_kings import entry
else:
    from live_bagua_kings import BaguaKings, WATER, _MANUAL, _SAILORS
    from live_twin_kings import TwinKings
    from pgm import A, B, C, D, DOWN, RIGHT, UP
    from test_live_tactics import body, pack
    from test_live_twin_kings import entry


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = entry()
        self.a, self.b = self.s["players"].values()
        self.a.update(weapon_id_hint="0x0262", gauge_full=1)
        self.b.update(gauge_full=1)
        pack(self.b, (WATER, 1))
        self.c[29]["hp"], self.c[30]["hp"] = 582, 627
        self.m.update({36: body(1477, 192), 37: body(1388, 199, 8),
                       29: body(1542, 199, 3), 30: body(1560, 203, 3)})
        self.plan = BaguaKings()

    def tick(self, f):
        result = self.plan.poll(f, self.s, self.c, self.m)
        return result[1:] if result else None

    def test_two_close_attacks_after_knockdown_and_no_water_while_stunned(self):
        self.assertEqual([self.tick(f) for f in range(6)], [(UP, 0)] * 3 + [(DOWN | B, 0)] * 3)
        self.a["gauge_full"] = 0
        self.m.update({29: body(1539, 199, 12, -12), 30: body(1560, 203, 12, -14)})
        self.assertEqual(self.tick(6), (0, 0))
        self.assertTrue(self.plan.recovery)
        self.m[37]["mode"] = 2
        self.assertEqual(self.tick(7), (0, D))

    def test_no_counter_during_entry_or_with_different_loadout(self):
        for d, k, v in ((self.a, "gauge_full", 0), (self.b, "gauge_full", 0),
                        (self.a, "weapon_id_hint", "0x024D"), (self.b, "open_panel", "items"),
                        (self.c[29], "hp", 704), (self.m[30], "mode", 2),
                        (self.m[36], "mode", 8), (self.m[37], "mode", 2),
                        (self.m[30], "world_y", 244)):
            with self.subTest(field=k, value=v):
                prior = d.get(k)
                d[k] = v
                self.assertIsNone(self.tick(50))
                d[k] = prior
        pack(self.b, (_SAILORS, 1))
        self.assertIsNone(self.tick(51))

    def test_both_rulers_must_lose_hp_and_fly_clear_of_the_sword(self):
        self.assertEqual(self.tick(0), (UP, 0))
        self.plan.health = self.c[29]["hp"], self.c[30]["hp"]
        self.b["gauge_full"] = 5
        self.plan.origin = 1539
        self.m.update({37: body(1505, 199), 29: body(1602, 199, 8, -80),
                       30: body(1626, 203, 8, -82)})
        def bounced():
            return self.plan._bounced(self.c, self.m, (29, 30), self.b)
        self.c[29]["hp"] -= 16
        self.c[30]["hp"] -= 12
        self.assertFalse(bounced())
        self.m[29]["world_x"] = 1605
        self.assertTrue(bounced())
        self.c[30]["hp"] += 12
        self.assertFalse(bounced())


class BaguaTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = entry()
        self.a, self.b = self.s["players"].values()
        self.a["gauge_full"] = 1
        pack(self.a, (_MANUAL, 1))
        pack(self.b, (WATER, 1), (_SAILORS, 1))
        self.m.update({36: body(1529, 179), 37: body(1491, 194),
                       29: body(1679, 183), 30: body(1708, 220)})
        self.ctrl = BaguaKings()

    def tick(self, f):
        result = self.ctrl.poll(f, self.s, self.c, self.m)
        return result[1:] if result else None

    def opening(self):
        self.assertEqual(self.tick(0), (0, 0))
        self.m[29]["world_x"] = 1639
        self.assertEqual([self.tick(i) for i in range(1, 7)],
                         [(UP, 0)]*3 + [(DOWN | B, 0)]*3)
        self.m.update({29: body(1609, 197, 12, -14), 30: body(1636, 219, 12, -37)})
        self.a["gauge_full"] = 0

    def tap(self):
        self.opening()
        self.assertEqual(self.tick(7), (0, D))
        pack(self.b, (_SAILORS, 1))
        self.b["gauge_full"] = 5
        self.assertEqual(self.tick(8), (0, 0))
        self.s["effects"] = {"bagua": {"stone_ticks": 165}}
        self.m.update({36: body(1571, 205), 37: body(1560, 204)})
        self.assertEqual(self.tick(9), (RIGHT | A, RIGHT))
        self.assertEqual(self.tick(10), (RIGHT | A, RIGHT))
        self.assertIsNone(self.ctrl.launch)

    def test_formation_gauge_inventory_and_both_targets_required(self):
        for data, key, value in ((self.a, "gauge_full", 0), (self.b, "gauge_full", 2),
                                 (self.b, "weapon_id_hint", "0x0262"), (self.b, "open_panel", "items"),
                                 (self.m[30], "world_y", 165), (self.m[29], "mode", 3),
                                 (self.c[29], "hp", 688), (self.m[36], "world_x", 1330)):
            with self.subTest(key=key, value=value):
                saved = data.get(key)
                data[key] = value
                self.assertIsNone(self.tick(0))
                data[key] = saved
        pack(self.b, (WATER, 2))
        self.assertIsNone(self.tick(0))
        pack(self.b, (WATER, 1))
        self.c[38] = dict(hp=20)
        self.assertIsNone(self.tick(0))
        self.c.pop(38)
        self.assertEqual(TwinKings().poll(12, self.s, self.c, self.m)[1:], (0, 0))

    def test_hold_water_until_lift_and_gauge_loss_then_confirm_debit(self):
        self.opening()
        self.a["gauge_full"] = 1
        self.assertEqual(self.tick(7), (0, 0))
        self.a["gauge_full"] = 0
        self.m[29]["mode"] = 2
        self.assertEqual(self.tick(8), (0, 0))
        self.m[29]["mode"] = 12
        self.assertEqual(self.tick(9), (0, D))
        for f in range(10, 46):
            self.assertEqual(self.tick(f), (0, 0))
        self.assertIsNone(self.tick(46))
        self.assertIsNone(self.ctrl.tap)

    def test_switch_or_interruption_does_not_continue_the_move(self):
        self.opening()
        self.assertEqual(self.tick(7), (0, D))
        self.b["open_panel"] = "items"
        self.assertEqual(self.tick(9), (0, C))
        self.assertIsNone(self.tick(10))
        self.assertTrue(self.ctrl.done)

    def test_damage_to_only_one_or_no_bounce_does_not_launch(self):
        self.tap()
        self.c[29]["hp"] = 690
        self.m.update({29: body(1627, 197, 8, -57), 30: body(1654, 219, 8, -60)})
        self.tick(11)
        self.assertIsNone(self.ctrl.launch)
        self.c[30]["hp"] = 690
        self.m[29]["world_x"] = 1609
        self.tick(12)
        self.assertIsNone(self.ctrl.launch)
        self.m[29]["world_x"] = 1627
        self.b["gauge_full"] = 0
        self.assertEqual(self.tick(13), (0, 0))
        self.c[37]["role"] = 29
        self.assertIsNone(self.tick(14))
        self.assertIsNone(self.ctrl.launch)

    def test_two_taps_in_one_field_require_separate_hit_checks(self):
        self.tap()
        self.c[29]["hp"] = self.c[30]["hp"] = 690
        self.m.update({29: body(1627, 197, 8, -57), 30: body(1654, 219, 8, -60),
                       37: body(1569, 204)})
        self.assertEqual(self.tick(11), (RIGHT, DOWN))
        self.m.update({36: body(1706, 205), 37: body(1679, 210, 6, -53),
                       29: body(1744, 197, 12, -20), 30: body(1771, 219, 12, -20)})
        self.c[29]["hp"], self.c[30]["hp"] = 450, 441
        self.s["effects"]["bagua"]["stone_ticks"] = 73
        self.b["gauge_full"] = 4
        keys = [self.tick(f)[1] for f in range(12, 71)]
        self.assertEqual(keys, [DOWN]*3 + [UP | B]*4 + [0]*52)
        self.assertEqual(self.tick(71), (RIGHT | A, RIGHT))
        self.m.update({37: body(1729, 210), 29: body(1762, 197, 8, -37),
                       30: body(1774, 219, 8, -21)})
        self.c[29]["hp"] = 436
        self.assertNotEqual(self.tick(72)[1], DOWN)
        self.assertIsNone(self.ctrl.repeat)
        self.c[30]["hp"] = 413
        self.assertEqual(self.tick(73), (0, DOWN))
        self.assertEqual(self.ctrl.repeat, 73)

    def test_last_cao_uses_fan_at_range_and_stops_when_he_dies(self):
        self.tick(0)
        self.ctrl.cover = 1
        self.ctrl.attempted.add(_MANUAL)
        self.c[29]["hp"], self.c[30]["hp"] = 0, 34
        self.m[30] = body(1650, 182)
        self.assertEqual(self.tick(1)[0], DOWN)
        self.assertEqual(self.ctrl.motion[0][2], "236A")
        self.c[30]["hp"] = 0
        self.assertIsNone(self.tick(2))

    def test_open_wheel_cancels_attack_and_only_manual_debit_unlocks_sailors(self):
        self.tick(0)
        self.ctrl.cover = 1
        self.ctrl.motion[1] = (1, 30, "28A", RIGHT)
        self.b["open_panel"] = "items"
        self.assertEqual(self.tick(1), (D, C))
        self.assertIsNone(self.ctrl.motion[1])
        self.b["open_panel"] = None
        self.assertNotIn(D, self.tick(2))
        self.assertNotIn(_MANUAL, self.ctrl.paid)
        pack(self.a, ("0x022A", 1))
        pack(self.b, (_SAILORS, 1))
        self.assertEqual(self.tick(3)[1], D)
        self.assertIn(_MANUAL, self.ctrl.paid)
        self.assertNotIn(_SAILORS, self.ctrl.paid)
