"""Long ground thrust from the side opposite Cao Ren."""
import unittest

if __package__:
    from .live_baihe_rear import rear
    from .pgm import A, B, C, D, LEFT, RIGHT, UP, DOWN
else:
    from live_baihe_rear import rear
    from pgm import A, B, C, D, LEFT, RIGHT, UP, DOWN


class RearThrust(unittest.TestCase):
    def setUp(self):
        self.s = dict(chapter=2, phase_byte=2)
        self.c = {29: {"role": 26, "hp": 260}, 36: {"role": 5, "hp": 27}, 37: {"role": 13, "hp": 22}}
        self.m = {29: dict(mode=8, world_x=380, world_y=184),
                  36: dict(mode=2, vertical_offset=0, world_x=300, world_y=182),
                  37: dict(mode=2, vertical_offset=0, world_x=268, world_y=176)}
        self.enemy = dict(mode=3, vertical_offset=0, world_x=144, world_y=178)

    def threat(self, keys=(A, RIGHT), *, role=50, shape=0x47DD08, left=False, guarded=()):
        bodies = [(1, role, self.enemy, shape, left)]
        return rear(self.s, self.c, self.m, {1: {}, 2: {}}, bodies, guarded, keys)

    def test_each_seat_moves_away_from_the_attack_line(self):
        self.assertEqual(self.threat(), (DOWN, UP))
        self.assertEqual(self.threat((A, C | LEFT), guarded={2: C | LEFT}), (DOWN, C | LEFT))
        self.m[36]["mode"] = 3
        self.assertEqual(self.threat(shape=0x47DFBE), (A, UP))
        self.assertEqual(self.threat((B, D)), (B, D))

    def test_hp_and_melee_limits(self):
        self.c[36]["hp"] = 62
        self.assertEqual(self.threat(shape=0x47E27E), (A, UP))
        self.enemy["world_x"] = 205
        self.assertEqual(self.threat(), (A, RIGHT))

    def test_requires_cao_ren_and_known_rear_thrust(self):
        self.assertEqual(self.threat(role=58), (A, RIGHT))
        self.assertEqual(self.threat(shape=0x47ED63), (A, RIGHT))
        self.assertEqual(self.threat(left=True), (A, RIGHT))
        self.m[29]["world_x"] = 128
        self.assertEqual(self.threat(), (A, RIGHT))
        self.m[29]["world_x"] = 380
        self.c[29]["hp"] = 0
        self.assertEqual(self.threat(), (A, RIGHT))

    def test_never_overrides_cutscene_or_other_chapter(self):
        self.s["pause_combat"] = True
        self.assertEqual(self.threat(), (A, RIGHT))
        self.s.update(pause_combat=False, chapter=3)
        self.assertEqual(self.threat(), (A, RIGHT))


if __name__ == "__main__":
    unittest.main()
