"""Private scene replay and alternative input tests with a synthetic clock."""
import csv
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import checkpoints as cp
from fbarr import pgm


class Clock:
    def __init__(self):
        self.frame = 0
        self.tested = []

    def load_practice(self, path):
        self.frame = int(path.stem) - 8

    def step(self, n, a, b):
        self.tested.append((n, a, b))
        self.frame += n

    def screen(self):
        return str(self.frame).encode()

    def step_av(self, a, b):
        self.step(1, a, b)
        return self.screen(), bytes(pgm.PCM_BYTES)


class View:
    def __init__(self):
        self.frames = []

    def pump(self, label):
        return True

    def present(self, raw, pcm, label):
        self.frames.append((raw, label))


class Scenes(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        self.log = self.path / "inputs.csv"
        with self.log.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["frame", "frames", "p1", "p2"])
            w.writerows((i * 60, 60, 0, pgm.A) for i in range(1, 33))
        self.index = self.path / "index.json"
        self.info = dict(format=2, inputs_sha256=hashlib.sha256(self.log.read_bytes()).hexdigest(),
                         scenes={"1856": dict(name="practice", at=dict(frame=1856, battle_hp={}),
                                              after=dict(frame=1901, battle_hp={}))})
        self.save()
        self.g = Clock()
        fake = patch.object(cp, "signature", lambda g, **kw: dict(frame=g.frame, battle_hp={}))
        fake.start()
        self.addCleanup(fake.stop)

    def save(self):
        self.index.write_text(json.dumps(self.info), "utf-8")

    def test_restore_replays_warmup_and_verifies_tail(self):
        cp.verify(self.g, self.path, 1856)
        self.assertEqual(self.g.tested, [(8, 0, pgm.A), (45, 0, pgm.A)])

    def test_branch_isolated_and_starts_before_original_input(self):
        result = cp.branch(self.g, self.path, 1856, ["3 b -", "39 - left+a"])
        self.assertEqual(self.g.tested, [(8, 0, pgm.A), (3, pgm.B, 0), (39, 0, pgm.LEFT | pgm.A)])
        self.assertEqual(result["end"]["frame"], 1898)
        self.assertTrue(result["practice"])
        cp.verify(self.g, self.path, 1856)

    def test_stop_before_a_bad_step(self):
        for step in ("0 a b", "1 up+down -", "601 a b", "1 - q", "2 a"):
            with self.assertRaises(ValueError):
                cp.branch(self.g, self.path, 1856, ["3 a -", step])
        self.assertFalse(self.g.tested)

    def test_reject_corrupt_manifest_or_log(self):
        self.info["scenes"]["1856"]["after"]["frame"] = 1856
        self.save()
        with self.assertRaises(ValueError):
            cp.open_set(self.path)
        self.log.write_bytes(b"x")
        with self.assertRaisesRegex(ValueError, "日志"):
            cp.open_set(self.path)

    def test_stop_on_wrong_health_without_new_inputs(self):
        self.info["scenes"]["1856"]["at"]["battle_hp"] = {"1": 33}
        self.save()
        with self.assertRaises(ValueError):
            cp.branch(self.g, self.path, 1856, ["3 b -"])
        self.assertEqual(self.g.tested, [(8, 0, pgm.A)])

    def test_no_scene_no_steps(self):
        with self.assertRaises(ValueError):
            cp.restore(self.g, self.path, 1857)
        self.assertFalse(self.g.tested)

    def test_show_starts_at_requested_frame_and_stops_at_log_end(self):
        view = View()
        cp.show(self.g, [(pgm.A, 0)], "here", 10, view)
        self.assertEqual(view.frames, [(b"0", "here F0"), (b"1", "here F1")])
        self.g.tested.clear()
        view = View()
        cp.show(self.g, [(pgm.A, 0)], "last", 3, view)
        self.assertEqual(view.frames, [(b"1", "last F1")] * 3)
        self.assertFalse(self.g.tested)
