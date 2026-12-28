"""Chapter 5 Wu route and the ice fan puzzle. Synthetic data only."""
from hashlib import sha256
import struct
import unittest
from unittest.mock import patch

if __package__:
    from . import ice, kov2_state as st
    from .test_wei import entry, expand
else:
    import ice
    import kov2_state as st
    from test_wei import entry, expand


class Puzzle(unittest.TestCase):
    def setUp(self):
        self.ram, self.rows, self.lanes, self.queue = bytearray(0x20000), [], {}, {}
        struct.pack_into(">H", self.ram, 0x13DC8, 5)

    def add(self, pos, x, y, width, height, shape, depth):
        entry(self.ram, self.rows, self.lanes, self.queue, pos, (x, y, width, height, 8, 0, shape), depth)

    def boxes(self, stage=(7, 8)):
        return st._chests(bytes(self.ram), self.rows, self.lanes, self.queue, 64, 31, stage)

    def test_second_wave(self):
        self.add(0x17C58, 36, 117, 48, 25, 0x779F93, 165)
        self.add(0x17C62, 312, 117, 48, 25, 0x779F93, 165)
        self.add(0x17C6C, 294, 135, 64, 29, 0x77A066, 186)
        self.add(0x17CC6, 8, 180, 64, 29, 0x77A066, 231)
        self.add(0x17CE4, 201, 161, 48, 25, 0x779F93, 209)
        boxes = self.boxes()
        self.assertEqual([v["source"] for v in boxes], ["fixed", "fixed", "upper_right", "lower_left", "hanging"])
        self.assertEqual([(b["center_x"], b["lane_y"]) for b in boxes if b["style"] == "iron"],
                         [(326, 155), (40, 200)])
        self.assertEqual(self.boxes((5, 8)), [])
        struct.pack_into(">H", self.ram, 0x13DC8, 4)
        self.assertFalse(self.boxes())
        # 1P alone encounters the same formation with section 4. A second
        # seat at that section is still before the puzzle.
        self.ram[0x13DDA] = 1
        self.assertEqual(self.boxes(), boxes)
        self.ram[0x13DDA + 0x406] = 1
        self.assertFalse(self.boxes())

    def test_no_targets_while_descending_or_when_open(self):
        self.add(0x17C6C, 47, 118, 64, 29, 0x77A066, 205)
        self.assertFalse(self.boxes())
        self.add(0x17C6C, 47, 154, 64, 29, 0x77A066, 205)
        self.assertEqual(self.boxes()[0]["source"], "third")
        self.add(0x17C6C, 47, 143, 80, 40, 0x77A0DE, 205)
        self.assertFalse(self.boxes())

    def test_equipped_fan_needs_matching_spares(self):
        items = [{"id": x} for x in ("0x0262", "0x024C")]
        self.ram[0x11534] = len(items)
        struct.pack_into(">IIHH", self.ram, 0xDB86, 0x387480, 0xA00000, 2, 0x200)
        self.assertEqual(st._weapon_id_hint(self.ram, 0, 5, items, {}, []), "0x024D")
        items[0] = {"id": "0x024D"}
        self.assertIsNone(st._weapon_id_hint(self.ram, 0, 5, items, {}, []))
        self.assertIsNone(st._weapon_id_hint(self.ram, 0, 4, items, {}, []))


class Clock:
    frame, region, fps = ice.START, 0, 60

    def step(self, n, a, b):
        self.frame += n

    def screen(self):
        points = ice.wu.CHECKS if self.frame == ice.START else ice.CHECKS
        return points[self.frame].crc


class Lesson(unittest.TestCase):
    def test_handoff(self):
        with patch.object(ice.zh, "crc32", lambda c: c), patch.object(ice.zh.replay, "read_ram", None):
            g = Clock()
            result = ice.resume(g)
            self.assertEqual(g.frame, ice.END)
            self.assertEqual([e["frame"] for e in result], sorted(ice.CHECKS))
            with self.assertRaises(ValueError):
                ice.resume(g)
        self.assertEqual(ice.GUIDE[-1][0], ice.END)

    def test_main(self):
        self.assertEqual(sha256(ice.LOG.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
                         "79fc6c56f6f5e4cb831fb7b427c680e0c697a81c0fb089f71b583894caf9b60f")
        moves = expand(ice.read_inputs())
        self.assertFalse(any((a | b) & 3 for a, b in moves))
        self.assertEqual(moves[108174-ice.START:108178-ice.START], [(384, 16)]*4)
        points = {k: v.fields for k, v in ice.CHECKS.items()}
        self.assertEqual(points[93317]["votes"], {"A": 2, "B": 0})
        self.assertEqual(points[102810]["boss"], 0)
        self.assertEqual(points[108264]["ground_herb"], 1)
        self.assertEqual(points[108556]["ground_herb"], 0)
        for f, after in ((108965, 108999), (109338, 109388), (109711, 109763), (110315, 110412)):
            kept = tuple(x for x in points[f]["chests"] if x in ("fixed", "hanging"))
            self.assertEqual(kept, points[after]["chests"])
        self.assertEqual(points[110559]["panel_sel1"], 7)
        self.assertEqual(points[110621]["weapon1"], "0x024D")
        self.assertEqual(points[110621]["red"], (1, 0))


if __name__ == "__main__":
    unittest.main()
