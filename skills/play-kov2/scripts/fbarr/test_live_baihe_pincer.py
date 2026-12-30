"""Offline samples of the gate's opposing attacks, in relative coordinates."""
import unittest

if __package__:
    from .live_baihe_pincer import pincer
    from .pgm import A, C, LEFT, RIGHT, UP, DOWN
else:
    from live_baihe_pincer import pincer
    from pgm import A, C, LEFT, RIGHT, UP, DOWN


class BaihePincer(unittest.TestCase):
    def setUp(self):
        self.party = {2: {"sprite_index": 0}}
        self.s = dict(chapter=2, phase_byte=2, sprites=[[0] * 7])
        self.c = {37: {"role": 13, "hp": 2}, 29: {"role": 26, "hp": 704}}
        self.m = {37: dict(mode=2, vertical_offset=0, world_x=100, world_y=180),
                  29: dict(mode=2, vertical_offset=0, world_x=228, world_y=178)}
        self.foe = dict(mode=3, vertical_offset=0, world_x=18, world_y=165)
        self.pads = (LEFT, RIGHT | UP)

    def react(self, role=58, shape=0x4D2C12, left=False):
        enemies = [(1, role, self.foe, shape, left)]
        return pincer(self.s, self.c, self.m, self.party, enemies, self.pads)

    def test_move_off_both_lines_without_changing_the_other_pad(self):
        self.assertEqual(self.react(), (LEFT, DOWN))
        self.m[29].update(world_y=186, mode=3)
        self.foe["world_y"] = 199
        self.pads = (A, RIGHT | C)
        self.assertEqual(self.react(shape=0x4D2DDE), (A, UP))

    def test_keep_existing_close_guard_and_do_not_apply_to_horses(self):
        self.assertEqual(self.react(role=53), self.pads)
        self.assertEqual(self.react(left=True), self.pads)
        self.assertEqual(self.react(shape=0x4D348C), self.pads)
        self.foe["world_x"] = 76
        self.assertEqual(self.react(), self.pads)

    def test_both_threats_must_be_present_on_opposite_sides(self):
        self.m[29]["world_x"] = 15
        self.assertEqual(self.react(), self.pads)
        self.m[29].update(world_x=230, world_y=196)
        self.assertEqual(self.react(), self.pads)
        self.m[29].update(world_y=178)
        self.c[29]["hp"] = 0
        self.assertEqual(self.react(), self.pads)

    def test_never_cancel_skill_or_act_in_another_room(self):
        self.pads = (0, A | RIGHT)
        self.assertEqual(self.react(), self.pads)
        self.pads = (0, UP)
        self.c[37]["hp"] = 42
        self.assertEqual(self.react(), self.pads)
        self.c[37]["hp"] = 2
        self.s["chapter"] = 3
        self.assertEqual(self.react(), self.pads)


if __name__ == "__main__":
    unittest.main()
