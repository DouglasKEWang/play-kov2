"""Self-contained controller, sprite and comparison checks for the Wu ship."""
from contextlib import redirect_stderr
from hashlib import sha256
import io
import struct
import unittest
from unittest.mock import patch

if __package__:
    from . import wu, kov2_state as st
    from .test_wei import entry, expand
else:
    import wu
    import kov2_state as st
    from test_wei import entry, expand


class Room(unittest.TestCase):
    def setUp(self):
        self.ram, self.rows, self.queue, self.lanes = bytearray(0x20000), [], {}, {}
        for i in range(4):
            struct.pack_into(">HHB", self.ram, 0x15342 + i*32, 319 + i*256, 142, int(i % 2 == 0))
        self.ram[0x15532] = 2

    def add(self, pos, row, lane=142):
        entry(self.ram, self.rows, self.lanes, self.queue, pos, row, lane)

    def decode(self, phase=5, section=3, camera=960):
        return st._wu_ship(bytes(self.ram), self.rows, self.queue, self.lanes, phase, section, camera, 16)

    def test_deck_ring(self):
        self.add(0x17C58, [106, 150, 48, 12, 19, 0, 0x7767A4], 175)
        self.assertEqual(self.decode(3, 2, 774)["ring"]["stage"], "flat")
        self.assertIsNone(self.decode(11, 2, 774))
        self.assertIsNone(self.decode(3, 2, 772))

    def test_cabin_and_blast(self):
        self.add(0x17C76, [63, 40, 128, 86, 19, 0, 0x79C36F])
        self.add(0x17C80, [319, 40, 128, 86, 19, 0, 0x79BE07])
        before = self.decode()
        self.assertEqual(before["hit"], [3, 5])
        self.assertEqual([v["number"] for v in before["visible"]], [5, 6])
        self.assertFalse(before["blast"])
        self.add(0x1757E, [375, 94, 192, 50, 19, 0, 0x79E39E], -20000)
        self.assertTrue(self.decode()["blast"])
        self.assertIsNone(self.decode(section=4))
        self.assertIsNone(self.decode(phase=13))
        self.assertIsNone(self.decode(camera=955))
        self.ram[0x15532] = 1
        self.assertIsNone(self.decode())

    def test_solo_lamps_after_the_fire_advances(self):
        self.add(0x17C76, [63, 40, 128, 86, 19, 0, 0x79C36F])
        self.ram[0x13DDA] = 4
        self.assertEqual(self.decode(section=4)["hit"], [3, 5])
        self.assertIsNone(self.decode(section=5))
        self.ram[0x13DDA + 0x406] = 2
        self.assertIsNone(self.decode(section=4))

    def test_late_blast_requires_its_own_depth_and_room(self):
        self.add(0x175D8, [375, 94, 192, 50, 19, 0, 0x79E39E], -20000)
        self.ram[0x13DDA] = 4
        self.assertTrue(self.decode(section=4)["blast"])
        self.assertIsNone(self.decode(section=3))
        self.assertIsNone(self.decode(phase=18, section=4))
        self.assertIsNone(self.decode(section=4, camera=959))
        self.lanes[0x175D8] = 142
        self.assertIsNone(self.decode(section=4))

    def test_solo_blast_is_anchored_after_the_final_wave(self):
        self.add(0x1761E, [309, 85, 192, 50, 19, 0, 0x79E39E], -20000)

        def check(phase=5, section=3, cx=1026):
            return st._wu_ship(bytes(self.ram), self.rows, self.queue, self.lanes, phase, section, cx, 25)

        self.assertEqual(check(), dict(area="cabin", hit=[3, 5], visible=[], blast=True))
        self.assertIsNone(check(phase=18))
        self.assertIsNone(check(section=2))
        self.assertIsNone(check(cx=1027))
        self.lanes[0x1761E] = 142
        self.assertIsNone(check())
        self.rows[0] = [253, 31, 128, 86, 19, 0, 0x79BE07]
        self.assertIsNone(check())

    def test_covered_lamp_counts_first(self):
        self.add(0x17560, [31, 40, 128, 86, 19, 0, 0x79BB53])
        self.add(0x17C58, [255, 40, 128, 86, 19, 0, 0x79C0BB])
        self.assertEqual([i["number"] for i in self.decode(camera=0)["visible"]], [1, 2])
        self.ram[0x15342] ^= 1
        self.assertIsNone(self.decode(camera=0))


class Clock:
    fps, region = 60, 0

    def __init__(self):
        self.frame = wu.START
        self.main = []
        self.sides = []
        self.side = None

    def step(self, n, a, b):
        (self.main if self.side is None else self.sides[-1]).extend([(a, b)]*n)
        self.frame += n

    def screen(self):
        if self.frame == wu.START:
            return wu.wei.CHECKS[wu.START].crc
        return (self.side if self.side is not None else wu.CHECKS)[self.frame].crc

    def save(self, slot):
        assert self.side is None and slot == 28 and self.frame == wu.FORK
        self.side = list(wu.TRIALS.values())[len(self.sides)][2]
        self.sides.append([])

    def load(self, slot):
        assert self.side is not None and slot == 28
        self.frame, self.side = wu.FORK, None


class Lesson(unittest.TestCase):
    def setUp(self):
        for mod, key, value in ((wu.zh, "crc32", lambda v: v), (wu.zh.replay, "read_ram", None)):
            p = patch.object(mod, key, value)
            p.start()
            self.addCleanup(p.stop)

    def test_log_and_boundary(self):
        data = wu.LOG.read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(sha256(data).hexdigest(),
                         "52e3600cf24e831c3dffe7131fc8470caebc5f7df51442ad9f99afac2414339d")
        main = expand(wu.read_inputs())
        self.assertEqual(len(main), wu.END - wu.START)
        self.assertFalse(any((a | b) & 3 for a, b in main))
        self.assertEqual(main[wu.FORK-wu.START:wu.SETTLED-wu.START], expand(wu.taps(4)))
        self.assertEqual(wu.CHECKS[74301].fields["votes"], {"A": 0, "B": 2})
        self.assertEqual(wu.CHECKS[81954].fields["wu_hit"], (3, 5))
        self.assertEqual(wu.CHECKS[83846].fields["selected1"], "0x0262")
        self.assertEqual(wu.CHECKS[83902].fields["weapon1"], "0x0262")
        self.assertEqual(wu.CHECKS[90914].fields["caoren"], (0, 1))
        self.assertEqual(wu.CHECKS[90914].fields["he"], (2, 0))
        self.assertEqual(wu.GUIDE[-1][0], wu.END)

    def test_separate_inputs_and_restore(self):
        g = Clock()
        report = wu.resume(g, compare=True)
        self.assertEqual(g.frame, wu.END)
        self.assertEqual(g.main, expand(wu.read_inputs()))
        self.assertEqual(g.sides, [expand(v[0]) for v in wu.TRIALS.values()])
        self.assertEqual([m["frame"] for m in report if m["branch"] == "main"], sorted(wu.CHECKS))
        self.assertEqual(len(report), len(wu.CHECKS)+10)
        for arm in g.sides:
            self.assertEqual(arm[110:], [(4, 4)]*96 + [(0, 0)]*264)
            self.assertFalse(any(b for _, b in arm[:110]))
        early = g.sides[-1]
        self.assertEqual(early[26:30], [(64, 0)] * 4)
        for count, arm in enumerate(g.sides[:4]):
            self.assertEqual(arm, expand(wu.taps(count)))
            self.assertEqual(arm[:46], [(32, 0)]*46)
            self.assertEqual(arm.count((64, 0)), count*4)
        trials = [arm[-1][wu.SETTLED].fields for arm in wu.TRIALS.values()]
        self.assertEqual([r["boss"] for r in trials], [390, 354, 339, 339, 576])
        self.assertEqual(wu.CHECKS[wu.SETTLED].fields["boss"], 299)
        self.assertEqual(trials[0]["score"][1] - trials[-1]["score"][1], 61200)
        self.assertEqual(trials[-1]["hp"], (48, 40))
        self.assertEqual(wu.CHECKS[87692].fields["hits"], (9,))

    def test_shared_approach_and_drift(self):
        self.assertEqual(wu.wei.prefix([(7, 1, 2), (10, 3, 4)], 9), [(7, 1, 2), (2, 3, 4)])
        for n in (-1, 3):
            with self.assertRaises(ValueError):
                wu.wei.prefix([(2, 0, 0)], n)
        with self.assertRaises(ValueError):
            wu.taps(5)
        g = Clock()
        g.frame += 1
        with self.assertRaises(ValueError):
            wu.resume(g)
        self.assertFalse(g.main)
        with patch.object(wu.wei, "through_choice") as choice:
            g = Clock()
            wu.play(g)
            choice.assert_called_once_with(g, preview=None, every=1)
            self.assertFalse(g.sides)
        self.assertTrue(wu._args(["roms", "--compare"]).compare)
        with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
            wu._args(["roms", "--start-at", "93260"])


if __name__ == "__main__":
    unittest.main()
