"""Only confirmed, motionless heavy guards outside the playfield can be ignored."""
import unittest

if __package__:
    from . import test_live_squad_armor as fixtures
    from .pgm import A
else:
    import test_live_squad_armor as fixtures
    from pgm import A


class HeavyGuard(unittest.TestCase):
    def setup_guard(self, mode, x, z=0):
        self.t = fixtures.SquadArmor()
        self.t.setUp()
        self.t.c[32] = dict(role=56, form=56, hp=48)
        self.t.m[32] = fixtures.foot(x, 160, mode, z)
        return self.t.tick

    def test_no_armor_while_hidden_guard_can_attack(self):
        for mode, x, z in ((3, 186, 0), (6, 186, 0), (8, 186, 0), (2, 186, 0),
                           (2, -30, 0), (8, 477, 0), (8, 512, -33), (3, 512, 0)):
            with self.subTest(mode=mode, x=x, z=z):
                tick = self.setup_guard(mode, x, z)
                self.assertEqual([tick() for _ in range(12)], [(0,)] * 12)
                self.t.c[32]["hp"] = 0
                self.assertEqual([tick(), tick()], [(0,), (A,)])

    def test_missing_foot_altered_form_and_attack_mark_block_pickup(self):
        for key, value in (("world_x", None), ("mode", None), ("attack_group", 3), ("form", 48)):
            with self.subTest(key=key):
                tick = self.setup_guard(2, -85)
                target = self.t.c if key == "form" else self.t.m
                target[32][key] = value
                self.assertEqual([tick() for _ in range(14)], [(0,)] * 14)

    def test_stale_guard_must_stay_outside_and_stationary(self):
        for mode, x in ((2, -80), (8, 520)):
            tick = self.setup_guard(mode, x)
            self.assertEqual([tick() for _ in range(9)], [(0,)] * 9)
            self.t.m[32]["world_x"] += 1
            self.assertEqual([tick() for _ in range(9)], [(0,)] * 9)
            self.assertEqual(tick(), (A,))

    def test_seat_is_not_already_committed_when_guard_returns(self):
        tick = self.setup_guard(2, 510)
        self.assertEqual([tick() for _ in range(9)], [(0,)] * 9)
        self.t.m[32].update(world_x=187, mode=3)
        self.assertEqual(tick(), (0,))
        self.assertIsNone(self.t.ai.armor.pending)


if __name__ == "__main__":
    unittest.main()
