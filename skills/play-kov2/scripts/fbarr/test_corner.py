"""Verify the 204 N corner setup, score changes, and the last lift without a ROM."""
from hashlib import sha256
from types import SimpleNamespace
import unittest
from unittest.mock import patch

if __package__:
    from . import corner
    from .test_continuation import Clock, expand
else:
    import corner
    from test_continuation import Clock, expand


class CornerTest(unittest.TestCase):
    def test_lesson_inputs(self):
        stream = corner.LOG.read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(sha256(stream).hexdigest(),
                         "f10e3efcd5e322aba88e8c19c4de4b054f2044562f63acf40b9aee4788f1ba76")
        rows = corner.read_inputs()
        self.assertEqual(len(expand(rows)), corner.END - corner.START)
        self.assertEqual((corner.CUES[0][0], corner.CUES[-1][0]), (corner.START, corner.END))
        self.assertEqual(sorted(corner.GUIDE), list(corner.GUIDE))
        self.assertEqual(corner.GUIDE[-1][0], corner.END)

    def test_counterfactuals_only_change_declared_2p_frames(self):
        rows = corner.read_inputs()
        buttons = expand(rows)
        arms = corner.trials(rows)
        self.assertEqual(sum(map(len, arms.values())), 7)
        for key, (origin, start, until, _, checks) in corner.INTERVENTIONS.items():
            with self.subTest(variant=key):
                actual = expand(arms[origin][key][0])
                base = buttons[origin-corner.START:max(checks)-corner.START]
                self.assertNotEqual(actual, base)
                self.assertEqual(actual, [(a, 0 if start <= f < until else b)
                                           for f, (a, b) in enumerate(base, origin)])
        self.assertEqual(buttons[corner.LIFT-corner.START:corner.LIFT-corner.START+8],
                         [(0, 8)] * 3 + [(8, 8)] + [(8, 68)] * 2 + [(24, 68)] * 2)

    def test_main_input_restored_after_each_trial(self):
        rows = corner.read_inputs()
        data = SimpleNamespace(START=corner.START, CHECKS=corner.CHECKS, TRIALS=corner.trials(rows))
        for compare in (True, False):
            g = Clock(data, 0x9f9dbd42)
            with patch.object(corner.zh, "crc32", lambda v: v), patch.object(corner.zh.replay, "read_ram", None):
                result = corner.resume(g, compare=compare)
            self.assertEqual([r["frame"] for r in result if r["branch"] == "main"], sorted(data.CHECKS))
            self.assertEqual(g.moves, expand(rows))
            self.assertIsNone(g.active)
            self.assertEqual(g.frame, corner.END)
            self.assertEqual(g.arms, {f: [expand(item[0]) for item in groups.values()]
                                      for f, groups in data.TRIALS.items()} if compare else {})

    def test_personal_life_and_double_score_observations(self):
        def fields(frame):
            return corner.CHECKS[frame].fields
        early = fields(96459)
        self.assertGreater(early["team_score"], 100_000_000)
        self.assertEqual(early["lives"], (2, 2))
        self.assertLess(fields(96494)["score"][0], 100_000_000)
        self.assertEqual(fields(96494)["lives"], (2, 2))
        self.assertGreater(fields(96495)["score"][0], 100_000_000)
        self.assertEqual(fields(96495)["lives"], (3, 2))
        self.assertEqual(fields(96496)["lives"], (3, 2))
        other = corner.INTERVENTIONS["no_turtle"][-1][96459].fields
        self.assertEqual((early["hits"], early["boss"]), (other["hits"], other["boss"]))
        for base, on, off in zip(fields(95415)["score"], early["score"], other["score"]):
            self.assertEqual(on-base, (off-base)*2)

    def test_score_is_settled_for_both_seats(self):
        end = corner.CHECKS[corner.END].fields
        control = corner.INTERVENTIONS["no_last"][-1][corner.END].fields
        self.assertEqual(max(end["hits"]), 113)
        self.assertEqual(end["team_score"], sum(end["score"]))
        self.assertEqual(end["team_score"]-control["team_score"], 28_246_400)
        self.assertEqual(tuple(a-b for a, b in zip(end["score"], control["score"])),
                         (24_105_600, 4_140_800))
        self.assertEqual(end["hp"], control["hp"])
        self.assertEqual(control["boss"]-end["boss"], 26)
        self.assertEqual(corner.INTERVENTIONS["no_first"][-1][corner.END].crc, corner.CHECKS[corner.END].crc)


if __name__ == "__main__":
    unittest.main()
