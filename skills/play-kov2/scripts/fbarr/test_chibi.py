"""Two-seat Chibi traces, clock isolation and per-player credit. No ROM needed."""
import io
import unittest
from contextlib import redirect_stderr
from hashlib import sha256
from unittest.mock import patch

if __package__:
    from . import chibi as ch
    from .test_niujin import expand
else:
    import chibi as ch
    from test_niujin import expand


class Clock:
    region, fps = 0, 60

    def __init__(self):
        self.frame = ch.START
        self.in_trial = False
        self.moves = []
        self.trial = []

    def save(self, slot):
        if self.frame != ch.FORK or slot != 28 or self.in_trial:
            raise AssertionError("unexpected fork")
        self.in_trial = True

    def load(self, slot):
        if slot != 28 or not self.in_trial:
            raise AssertionError("unexpected rewind")
        self.frame = ch.FORK
        self.in_trial = False

    def screen(self):
        if self.frame == ch.START:
            return ch.nj.CHECKS[self.frame].crc
        return (ch.HOLD if self.in_trial else ch.CHECKS)[self.frame].crc

    def step(self, n, a, b):
        self.frame += n
        (self.trial if self.in_trial else self.moves).extend([(a, b)] * n)


class ChibiTests(unittest.TestCase):
    def setUp(self):
        for target, key, value in ((ch.zh, "crc32", lambda v: v), (ch.zh.replay, "read_ram", None)):
            p = patch.object(target, key, value)
            p.start()
            self.addCleanup(p.stop)

    def test_same_player_one(self):
        rows = ch.read_inputs()
        self.assertEqual(sha256(ch.LOG.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
                         "572e1c7c5dc8c65882b690dd8848fc243d206eb24974b5a7a063ffb4b73c78dc")
        full, guard = expand(rows), expand(ch._guard(rows))
        self.assertFalse(any((a | b) & 3 for a, b in full))
        self.assertEqual(len(full), ch.END-ch.START)
        self.assertEqual(len(guard), ch.END-ch.FORK)
        self.assertEqual([a for a, _ in full[ch.FORK-ch.START:]], [a for a, _ in guard])
        self.assertEqual([b for _, b in guard], [272]*40 + [0]*8 + [272]*64 + [0]*201)
        self.assertEqual(full[95889-ch.START][0], 512)
        self.assertEqual(full[ch.FORK-ch.START][1], 32)
        with self.assertRaises(ValueError):
            ch._guard(rows[:-1])

    def test_two_routes_and_blank_hit_counter(self):
        for points, peak, increase, hp in ((ch.CHECKS, 47, 8_149_400, 939), (ch.HOLD, 43, 5_398_200, 959)):
            self.assertEqual(max(c for p in points.values() for c in p.fields.get("hits", ())), peak)
            final = points[ch.END].fields
            self.assertEqual(final["team_score"], sum(final["score"]))
            self.assertEqual(final["team_score"] - sum(ch.START_SCORE), increase)
            self.assertEqual(final["boss"], hp)
            self.assertEqual(final["hp"], (68, 55))
        self.assertEqual(sum(ch.DUO_SCORE)-sum(ch.SOLO_SCORE), 2_751_200)
        self.assertEqual(ch.CHECKS[96415].fields["hits"], ())
        self.assertEqual(ch.CHECKS[96457].fields["score"][1]-ch.CHECKS[96415].fields["score"][1], 594400)
        self.assertEqual(ch.CUES[-1][0], ch.GUIDE[-1][0])
        self.assertEqual(ch.CUES[-1][0], ch.END)

    def test_control_and_cold_start(self):
        for compare in (False, True):
            g, seen, frames = Clock(), [], []
            with patch.object(ch.nj, "enter_chibi") as boot:
                events = ch.play(g, compare=compare, every=4, checkpoint=lambda host, row: seen.append(row),
                                 preview=lambda host, a, b, label: frames.append(host.frame))
                boot.assert_called_once()
            self.assertEqual(g.frame, ch.END)
            self.assertEqual(g.moves, expand(ch.read_inputs()))
            self.assertEqual(events, seen)
            self.assertEqual([e["frame"] for e in events if e["branch"] == "main"], list(ch.CHECKS))
            self.assertEqual([e["frame"] for e in events if e["branch"] == "guard"], list(ch.HOLD) if compare else [])
            self.assertEqual(g.trial, expand(ch._guard(ch.read_inputs())) if compare else [])
            self.assertTrue(set(ch.CHECKS).issubset(frames))
            if compare:
                self.assertLess(frames.index(ch.FORK), frames.index(min(ch.HOLD)))

    def test_restore_and_bad_entry(self):
        def stop(host, row):
            if row["branch"] == "guard":
                raise RuntimeError("stop")

        g = Clock()
        with self.assertRaisesRegex(RuntimeError, "stop"):
            ch.resume(g, compare=True, checkpoint=stop)
        self.assertEqual(g.frame, ch.FORK)
        self.assertFalse(g.in_trial)
        for attr, val in (("frame", ch.nj.END), ("fps", 59), ("region", 1)):
            g = Clock()
            setattr(g, attr, val)
            with self.assertRaises(ValueError):
                ch.resume(g)
            self.assertFalse(g.moves)

    def test_options_and_upstream(self):
        g = Clock()
        g.frame = ch.nj.START
        with patch.object(ch.wei, "play") as boot, patch.object(g, "screen") as screen:
            screen.side_effect = lambda: (ch.wei.CHECKS if g.frame == ch.nj.START else ch.nj.CHECKS)[g.frame].crc
            ch.nj.enter_chibi(g)
            boot.assert_called_once()
            self.assertEqual(g.frame, ch.START)
            self.assertEqual(g.moves, expand(ch.nj.read_inputs())[:ch.START-ch.nj.START])
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            ch._args(["roms", "--start-at", str(ch.END+1)])
        args = ch._args(["roms", "--watch", "--start-at", "96200", "--compare", "--paused"])
        self.assertTrue(args.compare and args.paused)
        self.assertEqual(args.start_at, ch.FORK)


if __name__ == "__main__":
    unittest.main()
