"""Tests use only the input log, synthetic state and a clock. No GUI or emulator."""
from contextlib import redirect_stderr
from hashlib import sha256
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

if __package__:
    from . import menghuo as mh
else:
    import menghuo as mh


def expand(rows):
    return [(a, b) for n, a, b in rows for _ in range(n)]


def digest(keys):
    return sha256(json.dumps(keys, separators=(",", ":")).encode("ascii")).hexdigest()


class InputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = mh.read_inputs()
        prefix = mh.zh.replay._plan(False, False, False, False, river=True)[0]
        cls.prior = (expand(prefix) + expand(mh.zh.longban.read_inputs())
                     + expand(mh.zh.read_inputs()["main"]))
        cls.keys = cls.prior + expand(cls.rows)

    def test_exact_prefix_and_complete_log(self):
        self.assertEqual((len(self.prior), len(self.keys)), (mh.START, mh.END))
        self.assertEqual(digest(self.keys),
                         "e59e4ab7277ccbe6bcd11751f2c1f1d04b6cd733ffc37d08613b8c92578b1c4f")
        self.assertEqual(digest(expand(self.rows)),
                         "aae09a8b0e2be5295ca4e4919b7ff33c179cc37ee648cc78900006ed948a0de2")
        self.assertEqual(len(self.rows), 651)
        self.assertTrue(all(a[1:] != b[1:] for a, b in zip(self.rows, self.rows[1:])))
        for guide in (mh.CUES, mh.GUIDE):
            frames = [f for f, _ in guide]
            self.assertEqual(frames, sorted(set(frames)))
            self.assertEqual(frames[-1], mh.END)
        self.assertEqual(max(mh.CHECKS), mh.END)
        self.assertGreater(min(mh.CHECKS), mh.START)

    def test_loot_and_last_gauge(self):
        self.assertEqual([b for _, b in self.keys[62939:62943]], [64]*4)
        self.assertEqual(mh.CHECKS[62960].fields["seal"], (0, 1))
        self.assertEqual(mh.CHECKS[63050].fields["lotus"], (1, 0))
        self.assertEqual(mh.CHECKS[63050].fields["slots"], (8, 8))
        self.assertEqual(mh.CHECKS[63180].fields["hp"], (48, 40))
        for frame, life, gauge in ((63180, 288, 3), (63515, 230, 2), (63652, 213, 1),
                                   (64999, 41, 1), (65136, 5, 1), (65570, 5, 1), (65757, 0, 0)):
            fields = mh.CHECKS[frame].fields
            self.assertEqual((fields["second_hp"], fields["gauge"]), (life, (0, gauge)))
            self.assertEqual(fields["section"], 7 if frame < 64999 else 8)
        self.assertEqual(self.keys[65457:65570], [(272, 272)]*113)
        self.assertEqual([b for _, b in self.keys[65606:65614]], [8]*4 + [132]*4)
        self.assertIsNone(mh.CHECKS[65924].fields["second_hp"])

    def test_heal_and_full_bag(self):
        for f, hp, rice in ((66016, (32, 39), 2), (66052, (48, 39), 1), (66191, (48, 55), 0)):
            self.assertEqual((mh.CHECKS[f].fields["hp"], mh.CHECKS[f].fields["rice"]), (hp, rice))
        self.assertEqual([b for _, b in self.keys[66225:66284]],
                         [256]*4 + [0]*11 + [384]*4 + [0]*22 + [24]*10 + [0]*4 + [64]*4)
        self.assertEqual(mh.CHECKS[66225].fields["selected2"], mh.zh.replay.SMOKE)
        self.assertEqual(mh.CHECKS[66337].fields["selected2"], mh.TACTIC)
        for f, bag, ground in ((66308, 1, 2), (66460, 2, 1), (66516, 3, 0)):
            m = mh.CHECKS[f].fields
            self.assertEqual((m["smoke"], m["ground_smoke"]), ((bag, 0), ground))
            self.assertEqual((m["lotus"], m["tactic"], m["slots"]), ((2, 0), (0, 1), (8, 8)))

    def test_both_riders_and_real_score_delta(self):
        self.assertEqual(self.keys[66516:mh.RACE], [(0, 0)]*(mh.RACE - 66516))
        self.assertEqual(self.keys[mh.RACE:mh.RELEASE], ([(64, 64)]*2 + [(0, 0)]*2)*120)
        self.assertEqual(self.keys[mh.RELEASE:69843], [(0, 0)]*(69843 - mh.RELEASE))
        self.assertEqual(self.keys[69843:], [(64, 0)]*4 + [(0, 0)]*123)
        self.assertEqual(mh.CHECKS[69208].fields["awards"], (7000000, 200000))
        before, after = mh.CHECKS[67348].fields["score"], mh.CHECKS[mh.END].fields["score"]
        self.assertEqual(tuple(b-a for a, b in zip(before, after)), (7000000, 0))
        self.assertEqual(mh.CHECKS[mh.END].fields["chapter"], 4)

    def test_reject_corrupt_log_before_stepping(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"input.json"
            for bad in (None, {}, [], [[0, 0, 0]], [[7197, True, 0]], [[7197, 0, 1024]],
                        [[7197, 0]], [[7198, 0, 0]], [[7196, 0, 0]]):
                path.write_text(json.dumps(bad), encoding="ascii")
                with self.assertRaises(ValueError):
                    mh.read_inputs(path)


class Recorder:
    region, fps = 0, 60

    def __init__(self):
        self.frame = mh.START
        self.keys = []

    def step(self, n, a, b):
        if n < 1:
            raise AssertionError("non-positive duration")
        self.frame += n
        self.keys.extend([(a, b)] * n)

    def screen(self):
        if self.frame == mh.START:
            return mh.zh.CHECKS[mh.START].crc
        return mh.CHECKS[self.frame].crc


class PlaybackTests(unittest.TestCase):
    def test_preview_schedule_without_saves(self):
        for stride in (1, 4):
            game = Recorder()
            previews, events = [], []
            with patch.object(mh.zh, "crc32", lambda x: x), patch.object(mh.zh.replay, "read_ram", None):
                records = mh.resume(game, every=stride, checkpoint=lambda g, r: events.append(r),
                                    preview=lambda g, a, b, label: previews.append((g.frame, a, b, label)))
            self.assertEqual(events, records)
            self.assertEqual([event["frame"] for event in events], sorted(mh.CHECKS))
            self.assertEqual(game.keys, expand(mh.read_inputs()))
            self.assertEqual(game.frame, mh.END)
            expected = [f for f in range(mh.START + 1, mh.END + 1) if f % stride == 0 or f in mh.CHECKS]
            self.assertEqual([p[0] for p in previews], expected)
            for f, a, b, label in previews:
                self.assertTrue(label)
                self.assertEqual((a, b), game.keys[f - mh.START - 1])

    def test_cold_main_only_and_bad_origin(self):
        game = Recorder()
        with patch.object(mh.zh, "crc32", lambda x: x), patch.object(mh.zh.replay, "read_ram", None), \
                patch.object(mh.zh, "play") as prior:
            records = mh.play(game)
            prior.assert_called_once_with(game, preview=None, every=1)
        self.assertEqual(records[-1]["frame"], mh.END)
        with self.assertRaises(ValueError):
            mh.resume(game)
        for field, value in (("region", 1), ("fps", 59), ("frame", mh.START - 1)):
            game = Recorder()
            setattr(game, field, value)
            with self.assertRaises(ValueError):
                mh.resume(game)
            self.assertFalse(game.keys)
        for stride in (0, True, 2, 10):
            with self.assertRaises(ValueError):
                mh.resume(Recorder(), every=stride)

    def test_desync_or_stalled_clock_is_fatal(self):
        game = Recorder()
        game.step = lambda *args: None
        with patch.object(mh.zh, "crc32", lambda x: x), self.assertRaises(RuntimeError):
            mh.resume(game)
        game = Recorder()
        game.frame = 65757
        with patch.object(mh.zh, "crc32", lambda x: x + 1), self.assertRaisesRegex(RuntimeError, "65757"):
            mh._observe(game, mh.CHECKS[game.frame])

    def test_bonus_uses_the_race_display_only(self):
        game = Recorder()
        game.frame = 69208
        state = {"horse_race": {"stage": "results", "time": None, "score": None, "meters": {},
                                 "bonuses": {1: 7000000, 2: 200000}}}
        game.ram = lambda: state
        with patch.object(mh.zh, "crc32", lambda x: x), patch.object(mh.zh.replay, "read_ram", lambda x: x):
            result = mh._observe(game, mh.CHECKS[game.frame])
            self.assertEqual(result["awards"], (7000000, 200000))
            self.assertNotIn("score", result)
            state["horse_race"]["bonuses"][2] = 0
            with self.assertRaisesRegex(RuntimeError, "awards"):
                mh._observe(game, mh.CHECKS[game.frame])

    def test_second_boss_hud_mismatch(self):
        game = Recorder()
        game.frame = 65757
        game.ram = lambda: b""
        point = mh.CHECKS[game.frame]
        info = dict(point.fields, score=(0, 0))
        hud = {"players": {1: {"hp_pixels": 32}, 2: {"hp_pixels": 39}}, "second_boss": {"hp_pixels": 5}}
        with patch.object(mh.zh, "crc32", lambda x: x), patch.object(mh.zh.replay, "read_ram", lambda x: x), \
                patch.object(mh, "_summary", return_value=info), patch.object(mh.zh, "read_hud", return_value=hud):
            with self.assertRaisesRegex(RuntimeError, "血条"):
                mh._observe(game, point)
            hud["second_boss"]["hp_pixels"] = 0
            self.assertEqual(mh._observe(game, point)["second_hp"], 0)

    def test_cli_options_and_cleanup(self):
        with redirect_stderr(io.StringIO()):
            for args in (["--start-at", "69971"], ["--every", "4"], ["--paused"], ["--swap"]):
                with self.assertRaises(SystemExit):
                    mh._args(["roms", *args])
        args = mh._args(["roms", "--watch", "--start-at", "68046", "--speed", "max", "--every", "4"])
        self.assertEqual((args.start_at, args.speed, args.every), (68046, None, 4))
        view = Mock()
        with patch.object(mh, "MengHuoViewer", return_value=view), patch.object(mh.zh, "PGM") as engine, \
                patch.object(mh, "play", side_effect=mh.zh.spectate.SpectatorClosed()):
            mh.run(args)
            engine.return_value.__exit__.assert_called_once()
            view.close.assert_called_once()
            view.finish.assert_not_called()

    def test_viewer_labels_race_without_players(self):
        seen = {}
        view = object.__new__(mh.MengHuoViewer)
        view.frame = 69208
        view._put = lambda key, val: seen.update({key: val})
        view._caption_line = lambda: None
        with patch.object(mh.zh.ZhangHeViewer, "_refresh"):
            view._refresh((0, 0), "", {"horse_race": {"stage": "results",
                                                      "bonuses": {1: 7000000, 2: 200000}}})
        self.assertEqual(seen["chapter"], "赛马")
        self.assertIn("200,000", seen["score2"])


if __name__ == "__main__":
    unittest.main()
