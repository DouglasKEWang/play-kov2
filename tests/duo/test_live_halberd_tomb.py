"""Read-only corpses, changing targets and one short input per opening."""
import unittest

if __package__:
    from .live_halberd_tomb import HALBERD, WATER, RiverExit
    from .pgm import C, DOWN, RIGHT, UP
    from .test_live_tactics import body, pack
    from .test_live_tomb_pair import prepare
else:
    from live_halberd_tomb import HALBERD, WATER, RiverExit
    from pgm import C, DOWN, RIGHT, UP
    from test_live_tactics import body, pack
    from test_live_tomb_pair import prepare


class TombTests(unittest.TestCase):
    def setUp(self):
        self.exit = RiverExit()
        self.s, self.c, self.m = prepare()
        self.s.update(section_signal=3, enemies=[], boss=None)
        self.one, self.two = self.s["players"].values()
        self.one.update(gauge_full=1)
        self.two.update(gauge_full=2)
        pack(self.one, (WATER, 1))
        pack(self.two, (HALBERD, 1))
        self.c.update({i: dict(role=72, form=72, hp=42) for i in (28, 29)})
        self.m.update({36: body(350, 185), 37: body(355, 183),
                       28: body(180, 188, 2, -36), 29: body(205, 208, 2, -182)})

    def poll(self, f, keys=(DOWN, DOWN), busy=False):
        result = self.exit.poll(f, self.s, self.c, self.m, keys, busy)
        return result and result[1]

    def test_only_unchanged_distant_soldier_absent_from_both_sprite_lists(self):
        self.c[31] = dict(role=59, form=59, hp=55)
        self.m[31] = body(1531, 168)
        self.c[33] = dict(role=48, form=48, hp=45)
        self.m[33] = body(705, 216, 8)

        def observed(f):
            return self.exit.observe(f, self.s, self.c, self.m)

        for t in range(75):
            self.assertIs(observed(t), self.c)
        visible = observed(75)
        self.assertEqual(set(self.c)-set(visible), {31})
        self.s.update(phase_byte=8, section_signal=5, edge_attacks=[dict(slot=4)])
        self.assertIs(observed(76), self.c)
        self.s["edge_attacks"].clear()
        for t in range(77, 160):
            self.assertIs(observed(t), self.c)
        self.assertEqual(self.c[31]["hp"], 55)

    def test_slot_motion_or_reuse_invalidates_footprint(self):
        self.c[31] = dict(role=59, form=59, hp=55)
        self.m[31] = body(1531, 168)
        for t in range(90):
            filtered = self.exit.observe(t, self.s, self.c, self.m)
        self.assertNotIn(31, filtered)
        self.m[31]["world_x"] -= 1
        self.assertIs(self.exit.observe(90, self.s, self.c, self.m), self.c)
        self.c[31].update(role=67, form=67, hp=140)
        self.assertIs(self.exit.observe(91, self.s, self.c, self.m), self.c)

    def test_two_different_snake_heights_and_no_late_motion_replay(self):
        self.assertIsNone(self.poll(0, busy=True))
        self.m[29]["vertical_offset"] = -35
        self.assertIsNone(self.poll(1))
        self.m[29]["vertical_offset"] = -181
        self.assertEqual(self.poll(2), (DOWN, DOWN))
        self.assertIsNone(self.poll(4))
        self.assertIsNone(self.poll(80))

    def test_rear_snake_falling_after_both_guard(self):
        self.exit.first = 3
        self.s["section_signal"] = 4
        self.m.update({36: body(580, 240), 37: body(590, 216), 28: body(240, 219, 8, -5)})
        guard = (RIGHT | C, RIGHT | C)
        self.assertIsNone(self.poll(77))
        self.two["gauge_full"] = 1
        self.assertIsNone(self.poll(78, guard))
        self.two["gauge_full"] = 2
        del self.m[28]["world_x"]
        self.assertIsNone(self.poll(79, guard))
        self.m[28]["world_x"] = 240
        self.assertEqual(self.poll(80, guard), (0, UP))
        self.assertIsNone(self.poll(100, guard))

    def test_last_meter_only_when_both_threatened_and_bottle_owned(self):
        self.s["section_signal"] = 4
        self.s["sprites"][0][5] = 1
        self.c.update({i: dict(role=65, form=65, hp=120) for i in (28, 29)})
        self.m.update({36: body(1591, 239), 37: body(1871, 201),
                       28: body(1931, 221), 29: body(1614, 229)})
        pack(self.one, ("0x022D", 1))
        self.assertIsNone(self.poll(8))
        pack(self.one, (WATER, 1))
        self.assertIsNone(self.poll(9, busy=True))
        self.m[28]["world_y"] = 168
        self.assertIsNone(self.poll(10))
        self.m[28]["world_y"] = 221
        self.assertEqual(self.poll(11), (RIGHT, DOWN))
        self.assertIsNone(self.poll(23))


if __name__ == "__main__":
    unittest.main()
