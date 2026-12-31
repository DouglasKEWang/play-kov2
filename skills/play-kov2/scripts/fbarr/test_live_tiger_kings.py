"""No-meter final courtyard with White Tiger held by Blood Zhao Yun."""
import unittest

if __package__:
    from .live_tiger_kings import TigerKings, _BOOK
    from .live_twin_kings import DRAGON, TIGER, XIAHOU_SEAL, TwinKings
    from .pgm import A, B, C, D, DOWN, RIGHT, UP
    from .test_live_tactics import body, pack
    from .test_live_twin_kings import entry
else:
    from live_tiger_kings import TigerKings, _BOOK
    from live_twin_kings import DRAGON, TIGER, XIAHOU_SEAL, TwinKings
    from pgm import A, B, C, D, DOWN, RIGHT, UP
    from test_live_tactics import body, pack
    from test_live_twin_kings import entry


class TigerTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = entry()
        self.a, self.b = self.s["players"].values()
        pack(self.a, (XIAHOU_SEAL, 2))
        pack(self.b, (TIGER, 1), (_BOOK, 1))
        self.m.update({36: body(1325, 168), 37: body(1408, 183),
                       29: body(1684, 180), 30: body(1710, 220)})
        self.ctrl = TigerKings()

    def tick(self, f):
        result = self.ctrl.poll(f, self.s, self.c, self.m)
        return result[1:] if result else None

    def test_approach_and_inventory_are_required_without_boss_hud(self):
        self.m[29]["world_x"] = 1694
        self.assertIsNone(self.tick(0))
        self.m[29]["world_x"] = 1684
        self.assertEqual(self.tick(7), (D, RIGHT))
        self.assertNotIn(D, self.tick(8))
        self.c[36]["role"] = 29
        self.s["players"].pop(1)
        self.assertEqual(self.tick(9), (0, D))
        self.assertEqual(self.ctrl.calls, 1)
        self.assertTrue(self.ctrl.summoned)
        self.assertFalse(self.ctrl.tiger)
        pack(self.b, (_BOOK, 1))
        self.tick(10)
        self.assertTrue(self.ctrl.tiger)

    def test_existing_dual_artifact_opening_keeps_precedence(self):
        pack(self.a, (TIGER, 1), (XIAHOU_SEAL, 2))
        pack(self.b, (DRAGON, 1), (TIGER, 1), (_BOOK, 1))
        old = TwinKings()
        for f in range(3):
            self.m[29]["world_x"] = 1685-5*f
            self.m[36]["world_x"] = 1340
            self.assertIsNone(self.tick(f))
            move = old.poll(f, self.s, self.c, self.m)
        self.assertEqual(move[1:], (D, D))
        self.assertIsNone(old.tiger.start)

    def test_wrong_party_slot_weapon_or_target_yields(self):
        for data, key, value in ((self.c[36], "role", 3), (self.a, "weapon_id_hint", "0x0262"),
                                 (self.b, "gauge_full", 1), (self.c[29], "hp", 650),
                                 (self.c[30], "role", 9), (self.m[30], "mode", 8)):
            old = data[key]
            data[key] = value
            self.assertIsNone(self.tick(0))
            data[key] = old
        self.c[31] = dict(role=60, hp=15, form=60)
        self.assertIsNone(self.tick(0))
        self.assertIsNone(self.ctrl.wheel[0])

    def test_white_tiger_waits_for_dragon_on_moving_approach(self):
        self.s["section_signal"] = 8
        pack(self.a, (DRAGON, 1), (XIAHOU_SEAL, 2))
        self.a["center_x"] = 306
        self.m[36]["world_x"] = 1397
        self.m[37]["world_x"] = 1452
        old = TwinKings()
        for f in range(3):
            self.m[29]["world_x"] = 1685-5*f
            self.assertIsNone(self.tick(f))
            move = old.poll(f, self.s, self.c, self.m)
        self.assertEqual(move[1:], (D, D))
        self.assertTrue(old.moving_start)

    def test_no_press_after_role_switch_and_open_panel(self):
        self.tick(0)
        self.c[36]["role"] = 29
        self.tick(1)
        self.ctrl.motion[0] = (1, "28B", RIGHT)
        self.c[36]["role"] = 5
        self.b["open_panel"] = "items"
        self.ctrl.wheel[1] = None
        self.ctrl.motion[1] = (1, "28A", RIGHT)
        self.assertEqual(self.tick(2), (0, C))
        self.assertEqual(self.ctrl.motion, [None, None])

    def test_single_sun_counter_uses_verified_live_positions_during_hud_delay(self):
        self.tick(0)
        self.c[36]["role"] = 29
        self.tick(1)
        self.ctrl.wheel[1] = None
        self.ctrl.tiger = True
        self.s["position_suspended"] = True
        self.c[29]["hp"] = 94
        self.c[30]["hp"] = 0
        self.m.update({29: body(1662, 247), 36: body(1515, 247), 37: body(1825, 247)})
        self.assertEqual([self.tick(f) for f in range(2, 10)], [(DOWN, DOWN)]*4 + [(UP | B, UP | A)]*4)
        self.c[29]["hp"] = 0
        self.assertIsNone(self.tick(10))

    def test_book_requires_damage_and_position_and_does_not_repeat(self):
        self.tick(0)
        self.c[36]["role"] = 29
        self.tick(1)
        pack(self.b, (_BOOK, 1))
        self.tick(2)
        self.m[37] = body(1850, 247)
        self.m[29] = body(1700, 247, 8)
        self.assertNotIn(D, self.tick(3))
        self.c[29]["hp"] = 344
        self.c[30]["hp"] = 242
        self.assertEqual(self.tick(4)[1], D)
        pack(self.b, ("0x0215", 1))
        self.tick(5)
        self.assertTrue(self.ctrl.book)
        pack(self.b, (_BOOK, 1))
        self.assertFalse(self.tick(6)[1] & D)

    def test_seals_are_not_reissued_across_a_gap(self):
        self.tick(0)
        self.assertIsNone(self.tick(4))
        self.assertTrue(self.ctrl.done)
        self.assertIsNone(self.tick(5))

    def test_ambient_bodies_cannot_replace_a_confirmed_ruler(self):
        self.c[34] = dict(role=56, form=56, hp=61)
        self.assertEqual(self.tick(0), (D, RIGHT))
        self.c[30] = dict(role=44, form=44, hp=1)
        self.assertIsNone(self.tick(1))
        self.assertTrue(self.ctrl.done)


if __name__ == "__main__":
    unittest.main()
