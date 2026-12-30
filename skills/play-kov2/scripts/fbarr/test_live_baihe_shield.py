"""China 204 Baihe. Sustain a live guard through a shield swing only."""
import unittest

if __package__:
    from .live_baihe_shield import sustain
    from .pgm import A, B, C, LEFT, RIGHT
else:
    from live_baihe_shield import sustain
    from pgm import A, B, C, LEFT, RIGHT


class Shield(unittest.TestCase):
    def setUp(self):
        self.party = {1: {"sprite_index": 0}, 2: {"sprite_index": 1}}
        self.s = dict(chapter=2, phase_byte=2, players=self.party, sprites=[[0] * 7, [0] * 7])
        self.m = {36: dict(mode=2, vertical_offset=0, world_x=120, world_y=181),
                  37: dict(mode=2, vertical_offset=0, world_x=92, world_y=175)}
        self.body = dict(mode=3, vertical_offset=0, world_x=220, world_y=184)
        self.previous = {}
        self.hold = RIGHT | C

    def tick(self, frame, keys, shape=0x4E0387, role=59, slot=1):
        incoming = [(slot, role, self.body, shape, True)]
        pads, self.previous = sustain(frame, self.s, self.m, self.party, incoming, keys, self.previous)
        return pads

    def test_extends_an_ongoing_guard_on_its_own_pad(self):
        self.tick(7, (self.hold, 0))
        self.assertEqual(self.tick(8, (0, A)), (self.hold, A))
        self.assertEqual(self.tick(9, (A, 0), 0x4E0567), (self.hold, 0))
        self.assertEqual(self.tick(10, (0, LEFT), 0x4E0737), (self.hold, LEFT))
        self.assertEqual(self.tick(11, (0, 0), 0x4E0B6B), (0, 0))

    def test_same_slot_same_swing_no_reactivation(self):
        self.tick(1, (self.hold, self.hold))
        self.assertEqual(self.tick(2, (0, 0), slot=2), (0, 0))
        self.assertEqual(self.tick(3, (0, 0)), (0, 0))
        self.tick(4, (self.hold, self.hold))
        self.assertEqual(self.tick(6, (0, 0)), (0, 0))

    def test_preserves_turn_skill_and_rider_defense(self):
        self.tick(1, (self.hold, self.hold))
        self.assertEqual(self.tick(2, (B, LEFT | C)), (B, LEFT | C))
        self.tick(3, (self.hold, self.hold), role=53)
        self.assertEqual(self.tick(4, (0, 0)), (0, 0))
        self.s["sprites"][0][5] = 1
        self.tick(5, (self.hold, self.hold))
        self.assertEqual(self.tick(6, (0, 0)), (0, self.hold))

    def test_no_persistence_through_menu_or_room_change(self):
        self.tick(0, (self.hold, self.hold))
        self.s["pause_combat"] = True
        self.assertEqual(self.tick(1, (0, 0)), (0, 0))
        self.s["pause_combat"] = False
        self.assertEqual(self.tick(2, (0, 0)), (0, 0))
        self.tick(3, (self.hold, 0))
        self.s["chapter"] = 3
        self.assertEqual(self.tick(4, (0, 0)), (0, 0))


if __name__ == "__main__":
    unittest.main()
