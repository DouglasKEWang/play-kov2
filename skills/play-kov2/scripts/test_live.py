"""Offline loop tests. No SDL initialization, game files or emulator."""
from array import array
import contextlib
import csv
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from zlib import crc32

import live
from fbarr import duo, live_view, pgm
from fbarr.test_live_duo import pair


class FakeOutput:
    def __init__(self):
        self.data = bytearray()
        self.paused = True

    def pause(self, state):
        self.paused = state

    def clear(self):
        self.data.clear()

    def size(self):
        return len(self.data)

    def send(self, pcm):
        self.data.extend(pcm)

    def pull(self, n):
        if self.paused:
            return bytes(n)
        block = bytes(self.data[:n])
        del self.data[:n]
        return block.ljust(n, b"\0")


class Sound(unittest.TestCase):
    pcm = array("h", [16000, -12000] * 735).tobytes()

    def setUp(self):
        self.q = live_view.AudioQueue()
        self.device = FakeOutput()

    def test_volume_and_stereo(self):
        self.assertEqual(live_view.mix(self.pcm, 100, 0), self.pcm)
        for change in (-32, -11, 0, 12, 32):
            self.assertEqual(array("h", live_view.mix(self.pcm, 50, change)),
                             array("h", [8000, -6000] * (735 + change)))
            self.assertEqual(live_view.mix(self.pcm, 0, change), bytes((735 + change) * 4))

    def test_drift_correction_preserves_endpoints(self):
        pcm = array("h", range(1470))
        for change in (-32, 32):
            scaled = array("h", live_view.mix(pcm.tobytes(), 100, change))
            self.assertEqual((scaled[:2], scaled[-2:]), (pcm[:2], pcm[-2:]))
            self.assertEqual(sorted(scaled), list(scaled))

    def test_priming_and_partial_callbacks(self):
        for _ in range(2):
            self.q.feed(self.device, self.pcm)
        self.assertEqual(self.device.pull(2048), bytes(2048))
        self.q.feed(self.device, self.pcm)
        self.assertEqual(self.device.pull(2048), self.pcm[:2048])
        self.assertEqual(self.device.pull(4096), (self.pcm * 3)[2048:6144])
        self.assertEqual(self.q.underruns, 0)
        self.device.pull(4096)
        self.q.feed(self.device, self.pcm)
        self.assertTrue(self.device.paused)
        self.assertEqual(self.q.underruns, 1)

    def test_pause_and_mute(self):
        self.q.muted = True
        for _ in range(3):
            self.q.feed(self.device, self.pcm)
        self.assertEqual(self.device.pull(1024), bytes(1024))
        self.assertEqual(len(self.device.data), 3 * pgm.PCM_BYTES - 1024)
        self.q.clear(self.device)
        self.assertFalse(self.q.running)
        self.assertEqual(self.device.pull(64), bytes(64))
        self.assertEqual(self.q.underruns, 0)

    def test_no_consumer_never_blocks(self):
        for _ in range(40):
            self.q.feed(self.device, self.pcm)
        self.assertGreater(self.q.overruns, 0)
        self.assertLessEqual(len(self.device.data), 8 * pgm.PCM_BYTES)
        with self.assertRaises(ValueError):
            self.q.feed(self.device, b"tiny")

    def test_sustained_device_skew(self):
        for rate in (716, 735, 754):
            self.q.clear(self.device)
            for i in range(360):
                self.q.feed(self.device, self.pcm)
                if i >= 2:
                    self.device.pull(rate * 4)
            self.assertLess(len(self.device.data), 6 * pgm.PCM_BYTES)
            self.assertEqual((self.q.overruns, self.q.underruns), (0, 0))


class Scheduling(unittest.TestCase):
    def test_registration_is_scoped_even_after_exception(self):
        lib = unittest.mock.Mock()
        lib.AvSetMmThreadCharacteristicsW.return_value = 17
        task = live_view.PlaybackTask("Games")
        with patch.object(live_view.os, "name", "nt"), \
                patch.object(live_view.ctypes, "WinDLL", create=True, return_value=lib):
            with self.assertRaisesRegex(ValueError, "stop"):
                with task as registered:
                    self.assertTrue(registered.registered)
                    raise ValueError("stop")
        lib.AvRevertMmThreadCharacteristics.assert_called_once_with(17)
        self.assertIsNone(task.handle)

    def test_multimedia_service_unavailable(self):
        with patch.object(live_view.os, "name", "nt"), \
                patch.object(live_view.ctypes, "WinDLL", create=True, side_effect=OSError):
            with live_view.PlaybackTask("Playback") as task:
                self.assertFalse(task.registered)

    def test_no_registration_outside_windows(self):
        with patch.object(live_view.os, "name", "posix"), \
                patch.object(live_view.ctypes, "WinDLL", create=True, side_effect=AssertionError):
            with live_view.PlaybackTask("Playback") as task:
                self.assertFalse(task.registered)


class Display(unittest.TestCase):
    def test_integer_fit(self):
        for desktop, scale in [((800, 600), 1), ((1024, 768), 2), ((1366, 768), 3),
                               ((1920, 1080), 4), ((2560, 1440), 5), ((3840, 2160), 8),
                               ((5120, 1440), 6), ((7680, 4320), 8), ((0, 0), 1)]:
            with self.subTest(desktop=desktop):
                self.assertEqual(live_view.fit_scale(desktop), scale)

    def test_auto_uses_primary_after_init_and_fixed_scale_does_not_probe(self):
        calls = []
        display = SimpleNamespace(init=lambda: calls.append("init"),
                                  get_desktop_sizes=lambda: calls.append("probe") or [(1920, 1080), (1280, 720)],
                                  set_mode=calls.append, set_caption=lambda title: None)
        ui = SimpleNamespace(display=display, Surface=lambda *a, **kw: None, quit=lambda: None)
        with patch.object(live_view, "media_modules", return_value=(ui, None)):
            for setting, expected in [("auto", 4), (3, 3), (8, 8)]:
                calls.clear()
                with live_view.View(setting, sound=False) as view:
                    size = (448 * expected, 224 * expected)
                    self.assertEqual(calls, ["init", "probe", size] if setting == "auto" else ["init", size])
                    self.assertEqual(view.stats()["display_size"], list(size))
                    self.assertEqual(view.stats()["display_scale"], expected)
            display.get_desktop_sizes = lambda: []
            with live_view.View("auto", sound=False) as view:
                self.assertEqual(view.scale, 1)


class Controls(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.ui = SimpleNamespace(QUIT=0, KEYDOWN=1, K_ESCAPE=2, K_SPACE=3, K_m=4,
                                  K_UP=5, K_DOWN=6, K_F2=7, event=SimpleNamespace(get=self.pop))
        with patch.object(live_view, "media_modules", return_value=(self.ui, None)):
            self.view = live_view.View()
        self.view.caption = lambda text: None
        self.view.device = FakeOutput()

    def pop(self):
        return self.events.pop(0)

    def key(self, code):
        return SimpleNamespace(type=self.ui.KEYDOWN, key=code)

    def test_toggle_is_display_only_and_works_while_paused(self):
        calls = []
        self.ui.display = SimpleNamespace(flip=lambda: calls.append("flip"))
        self.view.draw = lambda: calls.append("draw")
        self.view.frames, self.view.sent, self.view.due = 22, 4, 0.5
        self.events = [[self.key(7)]]
        self.assertTrue(self.view.pump("running"))
        self.assertTrue(self.view.smooth)
        self.assertEqual(self.view.stats()["display_filter"], "scale2x")
        self.assertEqual((self.view.sent, self.view.due, self.view.frames), (4, 0.5, 22))
        self.assertEqual(calls, [])
        self.events = [[self.key(3), self.key(7), self.key(3)]]
        self.assertTrue(self.view.pump("paused"))
        self.assertEqual(self.view.stats()["display_filter"], "pixel")
        self.assertEqual(calls, ["draw", "flip"])
        self.assertEqual(self.view.frames, 22)
        self.view.scale = 1
        self.events = [[self.key(7)]]
        self.assertTrue(self.view.pump("native"))
        self.assertFalse(self.view.smooth)

    def test_scaling_uses_the_source_again_and_reuses_the_buffers(self):
        calls = []
        def surface(size, **kwargs):
            return SimpleNamespace(get_size=lambda: size, get_masks=lambda: (1, 2, 4, 0))
        self.ui.Surface = surface
        self.ui.transform = SimpleNamespace(
            scale2x=lambda src, dst: calls.append((src.get_size()[0], dst.get_size()[0])),
            scale=lambda src, size, dst: calls.append(("fit", src.get_size()[0], size[0])))
        self.view.source = surface(pgm.SIZE)
        for factor in range(1, 9):
            self.view.scale, self.view.smooth = factor, factor > 1
            self.view.passes.clear()
            self.view.window = surface(tuple(n * factor for n in pgm.SIZE))
            steps = [(448, 896)] if factor >= 2 else []
            if factor >= 4:
                steps.append((896, 1792))
            if factor not in (2, 4):
                steps.append(("fit", steps[-1][1] if steps else 448, 448 * factor))
            calls.clear()
            self.view.draw()
            surfaces = tuple(self.view.passes)
            self.view.draw()
            self.assertEqual(calls, steps * 2)
            self.assertTrue(all(a is b for a, b in zip(surfaces, self.view.passes)))
            self.view.smooth = False
            self.view.draw()
            self.assertEqual(calls[-1], ("fit", 448, 448 * factor))

    def test_pause_resume_clears_stale_sound(self):
        self.view.device.send(b"queued")
        self.view.due = 5
        self.view.sent = 4
        self.events = [[self.key(3)], [self.key(3)]]
        with patch.object(live_view, "sleep"):
            self.assertTrue(self.view.pump("test"))
        self.assertEqual(self.view.pauses, 1)
        self.assertFalse(self.view.paused)
        self.assertIsNone(self.view.due)
        self.assertEqual(self.view.device.size(), 0)
        self.assertEqual(self.view.sent, 0)

    def test_volume_and_mute(self):
        self.events = [[self.key(5)] * 21 + [self.key(4)], [self.key(6)] * 25 + [self.key(4)]]
        self.view.pump("test")
        self.assertEqual(self.view.volume, 100)
        self.assertTrue(self.view.audio.muted)
        self.view.pump("test")
        self.assertEqual(self.view.volume, 0)
        self.assertFalse(self.view.audio.muted)

    def test_escape_while_paused(self):
        self.events = [[self.key(3)], [self.key(2)]]
        with patch.object(live_view, "sleep"):
            self.assertFalse(self.view.pump("test"))
        self.assertTrue(self.view.closed)

    def test_no_duplicate_audio_with_overlap_or_drain(self):
        frames = [bytes([i, 0]) * (pgm.PCM_BYTES // 2) for i in range(6)]
        self.view.volume = 100
        self.view.submit_audio(frames[:5])
        self.assertEqual(bytes(self.view.device.data), b"".join(frames[:5]))
        self.view.device.pull(pgm.PCM_BYTES)
        self.view.submit_audio(frames[1:])
        self.assertEqual(bytes(self.view.device.data), b"".join(frames[1:]))
        self.view.device.pull(pgm.PCM_BYTES)
        self.view.submit_audio(frames[2:])
        self.assertEqual(bytes(self.view.device.data), b"".join(frames[2:]))
        self.assertEqual(self.view.audio.blocks, 6)

    def test_reset_to_current_window_after_delay(self):
        self.view.volume = 100
        frames = [bytes([i, 0]) * (pgm.PCM_BYTES // 2) for i in range(5)]
        self.view.submit_audio(frames)
        self.view.device.clear()
        self.view.submit_audio(frames)
        self.assertEqual(self.view.audio.underruns, 1)
        self.assertEqual(bytes(self.view.device.data), b"".join(frames))
        self.view.device.send(bytes(3 * pgm.PCM_BYTES))
        self.view.submit_audio(frames)
        self.assertEqual(self.view.audio.overruns, 1)
        self.assertEqual(bytes(self.view.device.data), b"".join(frames))

    def test_invalid_media_length(self):
        with self.assertRaises(ValueError):
            self.view.present(b"x", b"y", "test")


class FakeGame:
    region = frame = 0
    fps = 60

    def __init__(self):
        self.s, self.c, self.m = pair()
        self.moves = []

    def step_av(self, *pads):
        self.frame += 1
        self.moves.append(pads)
        return b"rgb", b"pcm"

    def ram(self):
        return b"ram"

    def combat(self):
        return self.c

    def motion(self):
        return self.m


class FakeView:
    audio_error = None

    def __init__(self, limit=20):
        self.seen = []
        self.limit = limit

    def pump(self, label):
        return len(self.seen) < self.limit

    def present(self, rgb, pcm, label):
        self.seen.append((rgb, pcm))

    def stats(self):
        return {"presented": len(self.seen)}


class QueueView(FakeView):
    depth = 5

    def __init__(self, game, limit=20):
        super().__init__(limit)
        self.game = game
        self.depths = []

    def present(self, rgb, pcm, label, *, ahead):
        self.depths.append(self.game.frame - len(self.seen))
        if len(ahead) >= self.depth:
            raise AssertionError("unbounded pending audio")
        super().present(rgb, pcm, label)


class Live(unittest.TestCase):
    def setUp(self):
        self.g = FakeGame()
        self.view = FakeView()
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.out = Path(d.name) / "实测"
        config = patch.object(live.play, "config_path", return_value=self.out.parent / "settings" / "paths.json")
        config.start()
        self.addCleanup(config.stop)

    def cli(self, *args):
        self.g, self.view = FakeGame(), FakeView()
        with patch.object(live, "prepare", return_value=("roms", "exe", {"skill_version": "test"})), \
             patch.object(duo, "CHECKS", {2: (crc32(b"rgb"), "opening")}), \
             patch.object(duo, "STEPS", [(1, "coin", "coin"), (1,)]), \
             patch.object(live.coach, "stop_reason", return_value=""), \
             patch.object(live.kov2_state, "read_ram", return_value=self.g.s), \
             patch.object(pgm, "PGM", return_value=contextlib.nullcontext(self.g)), \
             patch.object(live_view, "View", return_value=contextlib.nullcontext(self.view)), \
             contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(live.main(args), 0)
        return json.loads(output.getvalue())

    def test_duo_weapon_route_and_explicit_recruitment(self):
        args = ("--start", "--frames", "7", "--no-record")
        self.assertEqual(self.cli(*args)["mission"], {"side": "wu", "recruit_zhang_he": False})
        route = self.cli(*args, "--side", "wei", "--recruit-zhang-he")["mission"]
        self.assertEqual(route, {"side": "wei", "recruit_zhang_he": True})
        with self.assertRaises(ValueError):
            live.mission(live.live_roof.WeaponPair.names, "wu")

    def test_halberd_route_is_opt_in_and_mutually_exclusive(self):
        result = self.cli("--start", "--frames", "7", "--no-record", "--halberd")
        self.assertEqual(result["mission"], {"side": "wu", "recruit_zhang_he": False, "halberd": True})
        self.assertNotIn("0x025C", result["weapons_in_bag_at"])
        for team, side, recruit in ((live.live_duo.Controller.names, "wei", False),
                                    (live.live_duo.Controller.names, "wu", True),
                                    (live.live_roof.WeaponPair.names, None, False)):
            with self.assertRaises(ValueError):
                live.mission(team, side, recruit, halberd=True)

    def test_coin_delay_shifts_only_the_opening_and_preserves_real_time(self):
        result = self.cli("--start", "--frames", "7", "--no-record", "--coin-delay", "1")
        self.assertEqual((result["frame"], result["opening_frames"], result["decisions"]), (7, 3, 4))
        self.assertEqual(result["coin_delay"], 1)
        self.assertEqual(self.g.moves[:3], [(0, 0), (1, 1), (0, 0)])
        self.assertEqual(len(self.view.seen), 7)
        with live.Record(coin_delay=1) as rec:
            ram = bytearray(0x14000)
            for f, offset in zip(duo.UNLOCKS, (0x139F1, 0x139EF, 0x139ED)):
                ram[offset] = 255
                rec.check_unlocks(f + 1, ram)
            rec.check_unlocks(2559, ram)
            self.assertEqual(rec.unlocks, {item: f+1 for f, item in duo.UNLOCKS.items()})
        for delay in (2, 10):
            with live.Record(coin_delay=delay) as rec:
                self.assertEqual(rec.coin_delay, delay)
                ram = bytearray(0x14000)
                for f, offset in zip(duo.UNLOCKS, (0x139F1, 0x139EF, 0x139ED)):
                    ram[offset] = 255
                    rec.check_unlocks(f + delay, ram)
                rec.check_unlocks(2558 + delay, ram)
                self.assertEqual(rec.unlocks, {item: f+delay for f, item in duo.UNLOCKS.items()})
            with self.assertRaises(ValueError):
                live.Record(team=("貂蝉", "庞统"), coin_delay=delay)
        for delay in (-1, 3, 11, True, "1"):
            with self.assertRaises(ValueError):
                live.Record(coin_delay=delay)
        with self.assertRaises(ValueError):
            live.Record(team=("貂蝉", "庞统"), coin_delay=1)

    def test_separate_settlement_for_survivor_preserves_departed_partners_score(self):
        from fbarr.test_solo_finish import board
        with live.Record() as rec:
            player = dict(character_id=11, score=300, lives_with_current=1)
            s = dict(chapter=6, chapter_signal=6, phase_byte=8,
                     players={1: dict(character_id=5, score=100), 2: player})
            c = {29: dict(role=9, hp=704), 30: dict(role=22, hp=704), 37: dict(hp=9)}
            rec.observe_end(1, s, c)
            del s["players"][1]
            c[29]["hp"] = c[30]["hp"] = 0
            rec.observe_end(2, s, c)
            s = dict(players={2: player}, sprites=[[224+x, *r] for x, *r in board(80)["sprites"]])
            player["score"] += 80
            rec.observe_end(3, s, {})
            self.assertFalse(rec.completion)
            rec.observe_end(4, s, {})
            report = rec.finish(self.view, "手动停止", "test")
            self.assertFalse(report["recording"])
            self.assertEqual(report["peak_scores"], [100, 380])
            self.assertEqual(list(report["completion"]), [2])
            self.assertEqual(report["completion"][2]["bonus"], 80)
            self.assertEqual(report["completion"][2]["settled"], 4)

    def test_no_completion_from_disappearing_hud_or_one_surviving_opponent(self):
        with live.Record() as rec:
            s = dict(chapter=6, chapter_signal=6, phase_byte=8, players={
                1: dict(character_id=5, score=511),
                2: dict(character_id=11, score=333, lives_with_current=1)})
            c = {37: dict(hp=9), 29: dict(role=9, hp=704), 30: dict(role=22, hp=704)}
            rec.observe_end(1, s, c)
            del s["players"][1]
            c[29]["hp"] = 0
            rec.observe_end(2, s, c)
            rec.observe_end(3, {}, {})
            self.assertEqual(rec.peak_scores, [511, 333])
            self.assertNotIn("completion", rec.finish(self.view, "手动停止", "test"))

    def test_default_session_writes_nothing_even_with_output_path(self):
        for extra in ([], ["--output", str(self.out)]):
            with patch.object(live, "sample", side_effect=AssertionError):
                result = self.cli("--start", "--frames", "7", *extra)
            self.assertFalse(result["recording"])
            self.assertIsNone(result["output"])
            self.assertEqual((result["frame"], result["decisions"]), (7, 5))
            self.assertEqual(list(self.out.parent.iterdir()), [])

    def test_local_default_and_overrides_are_independent(self):
        args = ("--start", "--frames", "7", "--output", str(self.out))
        with patch.object(live, "prepare", side_effect=AssertionError):
            self.assertTrue(self.cli_setting("on"))
        self.assertTrue(self.cli("--check")["recording"])
        self.assertFalse(self.cli(*args, "--no-record")["recording"])
        moves = self.g.moves
        self.assertFalse(self.out.exists())
        result = self.cli(*args)
        self.assertTrue(result["recording"] and result["review"])
        self.assertEqual(self.g.moves, moves)
        self.assertEqual({p.name for p in self.out.iterdir()},
                         {"summary.json", "checks.csv", "events.jsonl", "inputs.csv", "review.md"})
        self.assertFalse(self.cli_setting("off"))
        self.assertTrue(self.cli("--start", "--frames", "7", "--review")["recording"])
        self.assertFalse(self.cli("--check")["recording"])
        self.assertTrue((self.out / "summary.json").exists())

    def cli_setting(self, value):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(live.main(["--set-recording", value]), 0)
        return json.loads(output.getvalue())["recording"]

    def test_bad_recording_config_does_not_enable_logging(self):
        cfg = live.recording_path()
        cfg.parent.mkdir()
        for data in ('{"enabled":"false"}', '{"enabled":1}', '{', 'null', '{"enabled":true,"extra":1}'):
            cfg.write_text(data, encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertFalse(self.cli("--check")["recording"])
            self.assertEqual(cfg.read_text("utf-8"), data)

    def test_memory_only_checks_opening_and_preserves_regression(self):
        with live.Record(team=("貂蝉", "庞统")) as rec:
            with patch.object(rec.program, "CHECKS", {1: (0, "opening")}):
                with self.assertRaisesRegex(RuntimeError, "不匹配"):
                    rec.frame_done(1, (0, 0), b"rgb")
            self.assertFalse(rec.finish(self.view, "error", "test")["regression"]["passed"])
        self.assertFalse(self.out.exists())

    def drive(self, cap=7, *, expected=crc32(b"rgb"), issue="", review=False):
        with patch.object(duo, "CHECKS", {2: (expected, "opening")}), \
             patch.object(duo, "STEPS", [(1, "coin", "coin"), (1,)]), \
             patch.object(live.coach, "stop_reason", return_value=issue), \
             patch.object(live.kov2_state, "read_ram", return_value=self.g.s), \
             live.Record(self.out, review=review) as rec:
            reason = "error"
            try:
                reason = live.run(self.g, self.view, rec, cap)
            finally:
                report = rec.finish(self.view, reason, "fixture")
        return report

    def test_selection_ends_at_verified_handoff(self):
        pads = list(live.opening())
        self.assertEqual(len(pads), 4479)
        self.assertEqual(pads[1300], (pgm.COIN, pgm.COIN))
        self.assertEqual(pads[-1], (0, 0))
        self.assertTrue(all(len(p) == 2 for p in pads))
        self.assertEqual(pads[2258], (0, pgm.UP))
        for f in duo.UNLOCKS:
            self.assertEqual(pads[f-48:f], ([(pgm.B | pgm.C | pgm.D, 0)] * 4 + [(0, 0)] * 4) * 6)
        with live.Record() as rec:
            ram = bytearray(0x14000)
            for f, offset in zip(duo.UNLOCKS, (0x139F1, 0x139EF, 0x139ED)):
                with self.assertRaisesRegex(RuntimeError, "隐藏物品"):
                    rec.check_unlocks(f, ram)
                ram[offset] = 255
                rec.check_unlocks(f, ram)
            self.assertEqual(rec.unlocks, {v: k for k, v in duo.UNLOCKS.items()})
            ram[0x139F1] = 0
            with self.assertRaisesRegex(RuntimeError, "隐藏物品"):
                rec.check_unlocks(2558, ram)

    def test_fresh_duos_resolve_goals_before_boot(self):
        for team, option, expected, jobs in (
            (("孔明", "血赵云"), "auto", "armory", ["天罡劈水扇"]),
            (("普通孔明", "血赵云"), "roof", "roof", ["天罡劈水扇"]),
            (("貂蝉", "庞统"), "auto", "roof", ["血匕首", "巫刀"]),
            (("普通貂蝉", "普通庞统"), "armory", "armory", ["巫刀"]),
        ):
            rec = live.Record(self.out, team=team, xinye=option)
            self.assertEqual(rec.xinye, expected)
            self.assertEqual([job["item"] for job in rec.plan["tasks"]], jobs)
            self.assertEqual(rec.plan["fire"], expected == "roof")
            self.assertFalse(self.out.exists())
        for wrong in (("伪貂蝉", "隐庞统"), ("庞统", "貂蝉"), ("普通孔明", "赵云")):
            with self.assertRaises(ValueError):
                live.Record(self.out, team=wrong)

    def test_weapon_practice_has_its_own_opening_and_review(self):
        with live.Record(self.out, team=("貂蝉", "庞统"), review=True) as rec:
            keys = list(live.opening(rec.program))
            self.assertEqual(len(keys), max(rec.program.CHECKS))
            self.assertEqual(keys[2234], (pgm.RIGHT, pgm.LEFT))
            self.assertEqual(keys[2250], (pgm.RIGHT, pgm.LEFT))
            self.assertEqual(keys[2258], (0, 0))
            presses = [(pgm.B | pgm.C | pgm.D, 0)] * 4 + [(0, 0)] * 4
            for end in rec.program.UNLOCKS:
                self.assertEqual(keys[end-48:end], presses * 6)
            self.assertNotEqual(rec.program.CHECKS[4479], duo.CHECKS[4479])
            ai = live.live_roof.WeaponPair()
            ai.receipts = {live.live_roof.DAGGER: 9}
            self.g.s["chapter"] = 2
            rec.decision(9, self.g.s, ai, (0, 0), 0)
            report = rec.finish(self.view, "fixture", "fixture")
        self.assertEqual(report["weapons_in_bag_at"], {"0x024F": 9})
        self.assertFalse(report["regression"]["passed"])
        self.assertIn("令旗", report["regression"]["missing"])
        self.assertIn("2P 流马", report["regression"]["missing"])
        review = (self.out / "review.md").read_text("utf8")
        self.assertIn("1P 普通貂蝉、2P 普通庞统", review)
        self.assertIn("1P 背包确认血匕首", review)
        self.assertNotIn("血赵云", review)
        self.assertNotIn("背包确认巫刀", review)

    def test_every_step_has_video_audio_and_a_logged_input(self):
        result = self.drive()
        self.assertEqual((result["frame"], result["decisions"], result["presented"]), (7, 5, 7))
        self.assertEqual((result["controller"], result["opening_frames"], result["xinye"]),
                         ("local_rules", 2, "armory"))
        self.assertEqual(self.view.seen, [(b"rgb", b"pcm")] * 7)
        self.assertEqual(self.g.moves[:2], [(1, 1), (0, 0)])
        reconstructed = []
        with (self.out / "inputs.csv").open(encoding="utf8") as f:
            for r in csv.DictReader(f):
                reconstructed.extend([(int(r["p1"]), int(r["p2"]))] * int(r["frames"]))
                self.assertEqual(len(reconstructed), int(r["frame"]))
        self.assertEqual(self.g.moves, reconstructed)
        state = json.loads((self.out / "events.jsonl").read_text("utf8").splitlines()[0])
        self.assertEqual(state["frame"], 2)
        self.assertEqual(state["next_input"], list(reconstructed[2]))
        self.assertNotIn("review", state)
        self.assertFalse(result["review"])
        self.assertFalse((self.out / "review.md").exists())

    def test_review_is_opt_in_and_does_not_change_controls(self):
        self.drive()
        expected = (self.out / "inputs.csv").read_bytes()
        self.out = self.out.parent / "复盘"
        self.view, self.g = FakeView(), FakeGame()
        self.assertTrue(self.drive(review=True)["review"])
        self.assertEqual((self.out / "inputs.csv").read_bytes(), expected)
        first = json.loads((self.out / "events.jsonl").read_text("utf8").splitlines()[0])
        self.assertEqual(first["drops"], [])
        self.assertTrue(first["review"])
        self.assertIn("两席留气", (self.out / "review.md").read_text("utf8"))

    def test_events_include_short_unusual_inputs_and_gauge_change_without_review(self):
        ai, s = live.live_duo.Controller(), self.g.s
        with live.Record(self.out) as rec:
            rec.decision(31, s, ai, (0, 0), 0)
            rec.decision(32, s, ai, (pgm.RIGHT | pgm.B, 0), 0)
            rec.decision(33, s, ai, (0, pgm.D), 0)
            s["players"][1]["gauge_full"] = 1
            rec.decision(34, s, ai, (0, 0), 0)
            rec.decision(35, s, ai, (0, 0), 0)
        data = [json.loads(x) for x in (self.out / "events.jsonl").read_text("utf8").splitlines()]
        self.assertEqual([x["frame"] for x in data], [31, 32, 33, 34])

    def test_equipment_confirmation_uses_complete_rows_and_actual_health(self):
        ai, s = live.live_duo.Controller(), self.g.s
        p = s["players"][2]
        p.update(equipment_slot_count=0, equipment_candidates=[])
        s.update(observed_hero_hp={1: 19, 2: 11})
        with live.Record(self.out, review=True) as rec:
            rec.decision(5, s, ai, (0, 0), 0)
            p["equipment_slot_count"] = 1
            rec.decision(6, s, ai, (0, 0), 0)
            p["equipment_candidates"] = [dict(slot=1, id="0x026B", count=1)]
            rec.decision(7, s, ai, (0, 0), 0)
            p["equipment_candidates"] = []
            rec.decision(8, s, ai, (0, 0), 0)
            s["observed_hero_hp"][2] = 31
            rec.decision(9, s, ai, (0, 0), 0)
        data = [json.loads(x) for x in (self.out / "events.jsonl").read_text("utf8").splitlines()]
        self.assertIn(7, [r["frame"] for r in data])
        self.assertEqual(data[-1]["hero_hp"]["2"], 31)
        notes = (self.out / "review.md").read_text("utf8")
        self.assertEqual(notes.count("2P 护甲确认"), 1)
        self.assertIn("空位 → 明光铠", notes)
        self.assertIn("2P 体力 11 → 31", notes)

    def test_review_tracks_book_cost_and_order_refills_through_a_partial_bag(self):
        ai, s = live.live_duo.Controller(), self.g.s
        review = live.live_review.Review(io.StringIO())
        p = s["players"][2]
        p.update(inventory_slot_count=3, item_candidates=[
            dict(id=item, count=n) for item, n in (("0x0225", 2), ("0x0230", 1), ("0x023A", 4))])
        review.observe(1, s, ai, (0, 0))
        p["item_candidates"] = []
        notes = review.observe(2, s, ai, (0, 0))
        self.assertNotIn("孙子兵法 2 → 0", " ".join(notes))
        p["item_candidates"] = [dict(id=item, count=n) for item, n in
                                (("0x0225", 1), ("0x0230", 2), ("0x023A", 5))]
        notes = review.observe(3, s, ai, (0, 0))
        self.assertIn("2P 孙子兵法 2 → 1", notes)
        self.assertIn("2P 夏侯惇令 1 → 2", notes)
        self.assertIn("2P 将军印（曹仁） 4 → 5", notes)

    def test_review_tracks_orders_and_artifacts_only_from_matching_stock(self):
        ai, s = live.live_duo.Controller(), self.g.s
        review = live.live_review.Review(io.StringIO())
        p = s["players"][1]
        codes = ("0x0228", "0x0223", "0x0218", "0x0213", "0x021B", "0x022B")
        p.update(inventory_slot_count=len(codes),
                 item_candidates=[dict(id=code, count=1) for code in codes])
        review.observe(1, s, ai, (0, 0))
        p["item_candidates"] = []
        self.assertNotIn("1P 民兵策 1 → 0", review.observe(2, s, ai, (pgm.D, 0)))
        p["inventory_slot_count"] = 0
        confirmed = review.observe(3, s, ai, (0, 0))
        for name in ("道家密本", "水兵策", "民兵策", "白虎神器", "神龙古水", "火焰弹"):
            self.assertEqual(confirmed.count(f"1P {name} 1 → 0"), 1)
        p.update(inventory_slot_count=2, item_candidates=[dict(id="0x0223", count=1)] * 2)
        self.assertIn("1P 水兵策 0 → 2", review.observe(4, s, ai, (0, 0)))

    def test_review_separates_jump_escape_and_item_inputs_from_actual_costs(self):
        ai, s = live.live_duo.Controller(), self.g.s
        review = live.live_review.Review(io.StringIO())
        p = s["players"][1]
        p.update(inventory_slot_count=1, hud_item_id="0x022D",
                 item_candidates=[dict(id="0x022D", count=3)])
        ai.changban.well.jump[2] = 10
        notes = review.observe(10, s, ai, (pgm.D, pgm.RIGHT | pgm.B))
        self.assertIn("1P 计划使用道具（铁莲花）", " ".join(notes))
        self.assertIn("2P 井口跳跃", " ".join(notes))
        self.assertNotIn("计划耗气", " ".join(notes))
        self.assertNotIn("铁莲花 3 →", " ".join(notes))
        p["item_candidates"] = []
        self.assertFalse(review.observe(11, s, ai, (0, 0)))
        p["item_candidates"] = [dict(id="0x022D", count=2)]
        notes = review.observe(12, s, ai, (pgm.A | pgm.B, pgm.B | pgm.C))
        self.assertIn("1P 铁莲花 3 → 2", notes)
        self.assertIn("1P 尝试 A+B 解围", notes)
        self.assertIn("2P 尝试 B+C 丢出当前物品", notes)
        self.assertNotIn("计划耗气", " ".join(notes))

    def test_review_separates_plan_cost_drop_and_pickup(self):
        out = io.StringIO()
        review = live.live_review.Review(out)
        ai, s = live.live_duo.Controller(), self.g.s
        p, q = s["players"].values()
        p.update(gauge_full=1, inventory_slot_count=0)
        q.update(inventory_slot_count=0)
        ai.label = "落雷术 / 大鹏展翅"
        keys = (pgm.RIGHT | pgm.B, pgm.UP | pgm.A)
        first = review.observe(11, s, ai, keys)
        self.assertIn("1P 计划耗气", " ".join(first))
        self.assertNotIn("2P 计划耗气", " ".join(first))
        self.assertFalse(review.observe(12, s, ai, keys))
        p.update(gauge_full=0)
        s["drops"] = [dict(item_id="0x021B")]
        change = review.observe(13, s, ai, (0, 0))
        self.assertIn("1P 气 1 → 0", change)
        self.assertIn("看见地面神龙古水", change)
        s["drops"] = []
        q.update(inventory_slot_count=1)
        self.assertEqual(review.observe(14, s, ai, (0, 0)), ["地面神龙古水离开视野"])
        q.update(item_candidates=[dict(id="0x021B", count=1)])
        self.assertEqual(review.observe(15, s, ai, (0, 0)), ["2P 神龙古水 0 → 1"])
        s["prompt"] = "surrender"
        self.assertEqual(review.observe(16, s, ai, (0, pgm.B)), ["2P 计划投票，surrender"])
        self.assertEqual(out.getvalue().count("计划耗气"), 1)

    def test_xinye_plan_and_reached_area_are_separate_events(self):
        ai, s = live.live_duo.Controller("roof"), self.g.s
        review = live.live_review.Review(io.StringIO())
        s.update(chapter=2, phase_byte=0, section_signal=0, boss=None)
        ai.route_note = "两席连续按 A 放火，走屋顶"
        keys = (pgm.A, pgm.A)
        notes = review.observe(10, s, ai, keys)
        self.assertIn(ai.route_note, notes)
        self.assertNotIn("已进入新野屋顶", notes)
        self.assertFalse(review.observe(11, s, ai, keys))
        ai.route_note = None
        s.update(phase_byte=4)
        s["players"][1]["position_valid"] = s["players"][2]["position_valid"] = False
        self.assertNotIn("已进入新野屋顶", review.observe(12, s, ai, (0, 0)))
        s["players"][1]["position_valid"] = True
        self.assertIn("已进入新野屋顶", review.observe(13, s, ai, (0, 0)))
        self.assertFalse(review.observe(14, s, ai, (0, 0)))

    def test_review_confirms_armory_books_and_flood_only_from_observed_state(self):
        ai, s = live.live_duo.Controller(), self.g.s
        review = live.live_review.Review(io.StringIO())
        s.update(chapter=2, phase_byte=6, section_signal=0, boss=None,
                 drops=[dict(item_id="0x0225")])
        for p, code in zip(s["players"].values(), ("0x0228", "0x0225")):
            p.update(inventory_slot_count=2, item_candidates=[dict(id=code, count=1)])
        self.assertNotIn("背包确认", " ".join(review.observe(20, s, ai, (0, 0))))
        for p in s["players"].values():
            p.update(inventory_slot_count=1)
        notes = review.observe(21, s, ai, (0, 0))
        self.assertIn("1P 背包确认道家密本", notes)
        self.assertIn("2P 背包确认孙子兵法", notes)
        self.assertFalse(review.observe(22, s, ai, (0, 0)))
        s.update(phase_byte=2, boss=dict(name="曹仁", slot=2), dam=dict(stage=2))
        self.assertNotIn("洪水", " ".join(review.observe(23, s, ai, (0, 0))))
        s["dam"]["stage"] = 3
        self.assertIn("水闸已破，确认洪水", review.observe(24, s, ai, (0, 0)))
        self.assertFalse(review.observe(25, s, ai, (0, 0)))
        s["players"][1].update(inventory_slot_count=1, item_candidates=[dict(id="0x023A", count=1)])
        self.assertIn("1P 背包确认将军印（曹仁）", review.observe(26, s, ai, (0, 0)))
        self.assertFalse(review.observe(27, s, ai, (0, 0)))

    def test_fire_review_uses_the_frame_before_ignition_and_confirms_vote_and_seal(self):
        ai, s = live.live_duo.Controller(), self.g.s
        s["boss"].update(hp_width=352)
        s["section_signal"] = 3
        for p in s["players"].values():
            p["inventory_slot_count"] = 0
        ai.xiahou_hp = 111
        s["fire_sites"] = [dict(point=x, burning=True) for x in ("upper", "left", "right")]
        review = live.live_review.Review(io.StringIO())
        review.observe(19, s, ai, (0, 0))
        s["fire_sites"].append(dict(point="lower", burning=True))
        ai.xiahou_hp = 99
        notes = review.observe(20, s, ai, (0, 0))
        self.assertEqual(notes, ["下方火药起火，已见 4 处，起火前夏侯惇体力 111/352（31.5%）"])
        s.update(prompt="surrender", choice_marks={"A": 0, "B": 2})
        self.assertIn("已见劝降选项，B 得 2 票", review.observe(21, s, ai, (0, 0)))
        self.assertFalse(review.observe(22, s, ai, (0, 0)))
        s.update(prompt=None, choice_marks=None)
        s["players"][1].update(inventory_slot_count=1, item_candidates=[dict(id="0x0230", count=1)])
        self.assertIn("1P 背包确认夏侯惇令 ×1", review.observe(23, s, ai, (0, 0)))

    def test_fire_review_does_not_bridge_a_gap(self):
        ai, s = live.live_duo.Controller(), self.g.s
        s["boss"].update(hp_width=352)
        ai.xiahou_hp = 175
        review = live.live_review.Review(io.StringIO())
        review.observe(40, s, ai, (0, 0))
        s["fire_sites"] = [dict(point="upper", burning=True)]
        self.assertIn("前一帧体力未确认", " ".join(review.observe(42, s, ai, (0, 0))))

    def test_review_one_hit_is_not_a_series_of_hud_ticks(self):
        out = io.StringIO()
        review = live.live_review.Review(out)
        ai, s = live.live_duo.Controller(), self.g.s
        for f, hp in enumerate((76, 65, 65, 65)):
            ai.previous_hp[1] = hp
            s["players"][1]["hp_pixels"] = 76 - f
            review.observe(f, s, ai, (0, 0))
        self.assertEqual(out.getvalue().count("1P 体力"), 1)
        self.assertIn("1P 体力 76 → 65", out.getvalue())

    def test_buffer_flushes_final_frames(self):
        self.view = QueueView(self.g, limit=100)
        result = self.drive(32)
        self.assertEqual(result["presented"], 32)
        self.assertEqual(result["frame"], 32)
        self.assertEqual(self.view.depths[0], 5)
        self.assertTrue(all(1 <= d <= 5 for d in self.view.depths))

    def test_short_session_drains_without_full_buffer(self):
        self.view = QueueView(self.g)
        result = self.drive(2)
        self.assertEqual(result["presented"], 2)

    def test_buffered_early_quit_joins_producer(self):
        self.view = QueueView(self.g, limit=1)
        result = self.drive(50)
        self.assertEqual(result["reason"], "窗口关闭")
        self.assertEqual(result["presented"], 1)
        self.assertLessEqual(result["frame"], 6)

    def test_closed_window_does_not_start_producer(self):
        self.view = QueueView(self.g, limit=0)
        self.assertEqual(self.drive()["frame"], 0)

    def test_buffer_does_not_swallow_worker_failure(self):
        self.view = QueueView(self.g)
        with self.assertRaisesRegex(RuntimeError, "不匹配"):
            self.drive(expected=0)
        self.assertEqual(self.g.frame, 2)

    def test_window_close_stops_before_step(self):
        self.view.limit = 1
        result = self.drive()
        self.assertEqual(result["reason"], "窗口关闭")
        self.assertEqual(len(self.g.moves), 1)

    def test_mismatch_does_not_start_combat(self):
        with self.assertRaisesRegex(RuntimeError, "不匹配"):
            self.drive(expected=0)
        self.assertEqual(self.g.frame, 2)
        self.assertEqual(json.loads((self.out / "summary.json").read_text("utf8"))["frame"], 2)

    def test_wrong_team(self):
        with self.assertRaisesRegex(RuntimeError, "选人"):
            self.drive(issue="2P")
        self.assertEqual(len(self.g.moves), 2)

    def test_not_fresh(self):
        self.g.frame = 1
        with self.assertRaises(ValueError):
            self.drive()
        self.assertFalse(self.g.moves)

    def test_no_unrequested_credits(self):
        with patch.object(live.live_duo.Controller, "decide", return_value=(pgm.COIN, 0)):
            with self.assertRaisesRegex(RuntimeError, "输入越界"):
                self.drive()
        self.assertEqual(len(self.g.moves), 2)

    def test_no_overwrite(self):
        self.out.mkdir()
        with self.assertRaises(FileExistsError):
            self.drive()
        self.assertFalse(self.g.moves)

    def test_reject_invalid_scale_before_preflight(self):
        for value in ("0", "-1", "9", "1.5", "fit"):
            with self.subTest(value=value), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                live.main(["--check", "--scale", value])

    def test_preflight_never_opens_game_or_devices(self):
        version = SimpleNamespace(ver="test")
        host = self.out.parent / "host"
        host.with_name("build.json").write_text('{"features":["party-motion-v1"]}', encoding="ascii")
        with patch.object(live.play, "paths", return_value=("roms", "exe")), \
             patch.object(live.update, "verified_version", return_value="test"), \
             patch.object(pgm, "realtime_binary", return_value=host), \
             patch.object(live_view, "media_modules", return_value=(SimpleNamespace(version=version), None)), \
             patch.object(pgm, "PGM", side_effect=AssertionError), \
             patch.object(live_view, "View", side_effect=AssertionError):
            for args in ([], ["--check", "--output", str(self.out), "--review"],
                         ["--check", "--team", "貂蝉", "庞统"], ["--check", "--scale", "auto"],
                         ["--check", "--scale", "4"], ["--check", "--scale", "8"],
                         ["--check", "--smooth", "--scale", "auto"]):
                with contextlib.redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(live.main(args), 0)
                info = json.loads(output.getvalue())
                self.assertFalse(info["started"])
                self.assertTrue(info["party_motion"])
                self.assertEqual(info["source_size"], [448, 224])
                self.assertEqual(info["requested_filter"], "scale2x" if "--smooth" in args else "pixel")
                self.assertEqual(str(info["requested_scale"]), args[-1] if "--scale" in args else "2")
                self.assertEqual(json.loads(output.getvalue())["review"], "--review" in args)
                self.assertEqual(json.loads(output.getvalue())["xinye"], "roof" if "--team" in args else "armory")
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
