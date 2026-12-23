"""帧长、变动按键范围和连击阈值的离线核对。"""
from pathlib import Path
import json
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

if __package__:
    from . import zhou_lab as z
else:
    import zhou_lab as z


def difference(original, altered):
    frame = 0
    changed = []
    for (n, a, b), (m, x, y) in zip(original, altered, strict=True):
        if n != m:
            raise AssertionError("变更了按键时长")
        if (a, b) != (x, y):
            changed += [(i, a-x, b-y) for i in range(frame, frame+n)]
        frame += n
    return changed


class ZhouTest(unittest.TestCase):
    def test_joystick_log_is_exact(self):
        rows = z.inputs()
        self.assertEqual({k: sum(n for n, _, _ in v) for k, v in rows.items()}, z.DURATIONS)
        for tag, key, expected in (("ma", 1, 105738), ("jin", 2, 105801)):
            self.assertEqual(rows[tag][-2][key], z.pgm.D)
            self.assertEqual(z.CHOICE + sum(n for n, _, _ in rows[tag]), expected)
        self.assertEqual(rows, json.loads(z.LOG.read_text("utf8")))

    def test_three_controls_and_no_other_changes(self):
        rows = z.inputs()
        pair = rows["pair"]
        self.assertEqual(difference(pair, z.control(pair, "no_ma")),
                         [(t, z.pgm.LEFT, 0) for t in range(93, 97)])
        chain = rows["chain"]
        self.assertEqual(difference(chain, z.control(chain, "no_xuan")),
                         [(t, 0, z.pgm.D) for t in range(367, 371)])
        hit = difference(chain, z.control(chain, "no_assist"))
        self.assertEqual(len(hit), 112)
        self.assertEqual(hit[0][0] + z.START, 97688)
        self.assertEqual(hit[-1][0] + z.START, 98215)
        self.assertTrue(all(not x and y == z.pgm.RIGHT | z.pgm.A for t, x, y in hit))
        self.assertEqual(rows, z.inputs())
        with self.assertRaises(RuntimeError):
            z.control(pair, "no_xuan")

    def test_corrupt_frame_count_and_conflicting_directions(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "steps.json"
            for bad in (None, [], [-1, 0, 0], [36, 8, True], [36, 12, 0], [36, 0, 2048], [37, 8, 0]):
                data = z.inputs()
                data["chain"][0] = bad
                path.write_text(json.dumps(data), encoding="utf8")
                with self.assertRaises(ValueError):
                    z.inputs(path)

    def test_dialogue_and_drops_are_different_checks(self):
        sample = {"drops": [{"item_id": code} for code in ("0x0213", "0x0271")]}
        g = Mock(frame=105556)
        with patch.object(z, "read_ram", return_value=sample):
            self.assertEqual(z.loot(g, False), ["0x0213", "0x0271"])
            with self.assertRaises(RuntimeError):
                z.loot(g, True)
            sample["drops"].append({"item_id": "0x024B"})
            z.loot(g, True)
            with self.assertRaises(RuntimeError):
                z.dialogue(g)
            sample["drops"].append({"item_id": "0x024B"})
            with self.assertRaises(RuntimeError):
                z.loot(g, True)
