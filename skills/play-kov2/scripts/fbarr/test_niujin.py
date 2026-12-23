"""Synthetic Niu Jin replay tests. The native host and game are optional."""
import io
import unittest
from contextlib import redirect_stderr
from hashlib import sha256
from unittest.mock import patch

if __package__:
    from . import niujin as nj
else:
    import niujin as nj


def expand(rows):
    return [(a, b) for n, a, b in rows for _ in range(n)]


class Clock:
    region, fps = 0, 60

    def __init__(self):
        self.frame = nj.START
        self.log = []
        self.mistake = False
        self.rewound = False
        self.trials = []

    def step(self, n, a, b):
        self.frame += n
        self.log.extend([(a, b)] * n)

    def save(self, slot):
        if slot != 28 or self.frame not in (nj.MENU, nj.CHIBI) or self.mistake:
            raise AssertionError("Unexpected fork")
        self.origin = self.frame
        self.mistake = True

    def load(self, slot):
        if slot != 28 or not self.mistake:
            raise AssertionError("Unexpected restore")
        self.frame = self.origin
        self.mistake = False
        self.rewound = True
        self.trials.append(self.log[self.origin - nj.START:])
        del self.log[self.origin - nj.START:]

    def screen(self):
        if self.frame == nj.START:
            return nj.wei.CHECKS[nj.START].crc
        points = nj.CHECKS
        if self.mistake:
            points = (nj.MISTAKE, nj.DISCARD, nj.NO_CAST, nj.CAST)[len(self.trials)]
        return points[self.frame].crc


class NiuTests(unittest.TestCase):
    def setUp(self):
        for target, attr, value in ((nj.zh, "crc32", lambda x: x), (nj.zh.replay, "read_ram", None)):
            p = patch.object(target, attr, value)
            p.start()
            self.addCleanup(p.stop)

    def test_inputs_and_resources(self):
        rows = nj.read_inputs()
        self.assertEqual(sha256(nj.LOG.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
                         "2000cf6e34f87f36458701d9aa80b4b9723ba1b0da9bbf953df29db2568cd74c")
        frames = expand(rows)
        self.assertEqual(len(frames), nj.END - nj.START)
        self.assertFalse(any((a | b) & 3 for a, b in frames))
        k = nj.FIGHT - nj.START
        self.assertEqual(frames[k:k+8], [(512, 16)]*4 + [(0, 160)]*4)
        self.assertFalse(any(a & 512 for a, _ in frames[k+4:88696-nj.START]))
        self.assertEqual(nj.CHECKS[nj.END].fields["niu"], (1, 0))
        self.assertEqual(nj.CHECKS[nj.END].fields["lamp"], (1, 0))
        self.assertEqual(nj.CHECKS[nj.FIGHT].fields["boss"], 1056)
        self.assertEqual(nj.MISTAKE[88526].fields["lamp"], (0, 0))
        self.assertTrue(any(c.fields.get("boss") == 0 for c in nj.CHECKS.values()))
        self.assertTrue(any(c.fields.get("ground_niu") == 1 for c in nj.CHECKS.values()))
        self.assertEqual(sorted(nj.CHECKS), list(nj.CHECKS))
        self.assertEqual(nj.GUIDE[-1][0], nj.END)
        self.assertEqual(nj.CUES[-1][0], nj.END)

    def test_playback_and_wrong_item_trial(self):
        for compare in (False, True):
            g, seen, previews = Clock(), [], []
            events = nj.resume(g, every=4, compare=compare,
                               preview=lambda host, a, b, text: previews.append(host.frame),
                               checkpoint=lambda host, row: seen.append(row))
            self.assertEqual(g.frame, nj.END)
            self.assertEqual(g.log, expand(nj.read_inputs()))
            self.assertEqual(events, seen)
            self.assertEqual([r["frame"] for r in events if r["branch"] == "main"], list(nj.CHECKS))
            self.assertTrue(set(nj.CHECKS).issubset(previews))
            self.assertEqual(g.rewound, compare)
            if compare:
                self.assertEqual([r["frame"] for r in events if r["branch"] == "lamp"], list(nj.MISTAKE))
                for name, checks in (("discard", nj.DISCARD), ("wait", nj.NO_CAST), ("niu", nj.CAST)):
                    self.assertEqual([r["frame"] for r in events if r["branch"] == name], list(checks))
                lamp, discard, wait, niu = g.trials
                for start, end in ((nj.MENU, 88475), (nj.CHIBI, 93945)):
                    self.assertLess(previews.index(start), previews.index(end))
                self.assertEqual(len(lamp), 88526 - nj.MENU)
                self.assertEqual(lamp[20:24], [(512, 0)]*4)
                self.assertEqual(discard[:4], [(4, 384)]*4)
                self.assertEqual(len(niu), 302)
                self.assertEqual(niu[:4], [(512, 288)]*4)
                self.assertEqual(wait[:4], [(0, 288)]*4)
                self.assertEqual(niu[4:], wait[4:])

    def test_recover_even_if_observer_cancels_comparison(self):
        def cancel(host, row):
            if row["branch"] == failure:
                raise RuntimeError("cancelled")

        for failure in ("lamp", "discard", "wait", "niu"):
            g = Clock()
            with self.assertRaisesRegex(RuntimeError, "cancelled"):
                nj.resume(g, compare=True, checkpoint=cancel)
            self.assertEqual(g.frame, nj.MENU if failure == "lamp" else nj.CHIBI)
            self.assertFalse(g.mistake)

    def test_mismatched_entry_or_hud_stops_replay(self):
        for name, value in (("frame", nj.START-1), ("region", 1), ("fps", 59)):
            g = Clock()
            setattr(g, name, value)
            with self.assertRaises(ValueError):
                nj.resume(g)
            self.assertFalse(g.log)
        g = Clock()
        g.frame = nj.FIGHT
        with patch.object(nj.zh, "read_hud", lambda raw: {"boss": {"hp_pixels": 704}}), \
                patch.object(nj.mh, "_observe", return_value={"boss": 1056}):
            with self.assertRaisesRegex(RuntimeError, str(nj.FIGHT)):
                nj._observe(g, nj.CHECKS[nj.FIGHT])

    def test_arguments_and_cold_start(self):
        with patch.object(nj.wei, "play") as previous:
            g = Clock()
            nj.play(g)
            previous.assert_called_once_with(g, preview=None, every=1)
        with redirect_stderr(io.StringIO()):
            for args in (["--paused"], ["--start-at", str(nj.END+1)], ["--compare-candles"]):
                with self.assertRaises(SystemExit):
                    nj._args(["roms", *args])
        args = nj._args(["roms", "--watch", "--compare", "--start-at", str(nj.MENU)])
        self.assertTrue(args.compare)
        self.assertEqual(args.start_at, nj.MENU)


if __name__ == "__main__":
    unittest.main()
