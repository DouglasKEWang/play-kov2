"""Offline regression tests. No process, ROM, game capture or Tk window is required."""
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

if __package__:
    from . import zhanghe as zh
else:
    import zhanghe as zh


def expand(rows):
    return [(a, b) for n, a, b in rows for _ in range(n)]


def digest(rows):
    return sha256(json.dumps(rows, separators=(",", ":")).encode("ascii")).hexdigest()


class Recorder:
    region, fps = 0, 60

    def __init__(self):
        self.keys, self.cuts, self.positions = [], [], {}
        self.branch = "main"

    @property
    def frame(self):
        return zh.START + len(self.keys)

    def step(self, n, a, b):
        if n <= 0:
            raise AssertionError("No progress")
        self.keys.extend([(a, b)]*n)

    def screen(self):
        if self.frame == zh.START:
            return zh.longban.CHECKS[zh.START].crc
        points = {"main": zh.CHECKS, "swap": zh.SWAP, "recruit": zh.RECRUIT,
                  "keep_water": zh.KEEP_WATER}[self.branch]
        return points[self.frame].crc

    def save(self, slot):
        self.positions[slot] = len(self.keys)
        self.branch = {zh.FORK: "swap", zh.DRINK: "keep_water", zh.END: "recruit"}[self.frame]

    def load(self, slot):
        offset = self.positions[slot]
        self.cuts.append(self.keys[offset:])
        del self.keys[offset:]
        self.branch = "main"


class InputTests(unittest.TestCase):
    def setUp(self):
        self.log = zh.read_inputs()
        self.keys = expand(self.log["main"])
        source = zh.replay._plan(False, False, False, False, river=True)[0]
        self.prefix = expand(source) + expand(zh.longban.read_inputs())
        self.full = self.prefix + self.keys
        self.swap = self.full[:zh.FORK] + expand(self.log["swap"])
        self.demo = self.full + expand(self.log["recruit"])

    def test_exact_inputs_and_split(self):
        self.assertEqual((len(self.prefix), len(self.full), len(self.swap)), (55367, zh.END, 61620))
        self.assertEqual(digest(self.full[:60668]),
                         "8f121b3ab638568cd760b50507c288361c333f771aeb9e783acecb7bdd7a6f92")
        self.assertEqual(digest(self.full),
                         "8ce8e5e1d5b269c84457d6089702d7cc81061496521bcc1a583f629b0b78414a")
        self.assertEqual(digest(self.demo),
                         "990c5a4bab517cc27abf9a682343c0dc66f8112cbaef05df9b50f4af6902f484")
        self.assertEqual(digest(self.swap),
                         "e8ecd9091f9516452f303c9e42d4429d75e40f3260aadae7a16d089bb40f2a2f")
        self.assertEqual(digest(self.log["main"]),
                         "d9cffbd6af21e8c7c285650fa2bd4a8c5c6bc01d769394c849556e884dde995b")
        self.assertEqual(digest(self.log["swap"]),
                         "50a46f9b0c97fc8b8ce3e19cfbc54cee4673bc3d0dc4d8fdb9c17c98dc585428")
        self.assertEqual(self.full[:59762], self.swap[:59762])
        self.assertNotEqual(self.full[59762], self.swap[59762])
        self.assertTrue(zh.FORK in zh.CHECKS and zh.FORK < min(zh.SWAP))
        for rows in self.log.values():
            self.assertTrue(all(a[1:] != b[1:] for a, b in zip(rows, rows[1:])))
        for data in (zh.LABELS, zh.CUES):
            indices = [i for i, _ in data]
            self.assertEqual(indices, sorted(set(indices)))
            self.assertEqual(indices[-1], zh.END)

    def test_stun_first_depletion_and_water_handoff(self):
        self.assertEqual([a for a, _ in self.full[55367:55422]], [40]*10 + [256]*4
                         + [0]*14 + [4]*9 + [0]*4 + [256]*4 + [0]*6 + [512]*4)
        self.assertEqual(self.full[58564:58860], [(0, 0)]*296)
        self.assertEqual([a for a, _ in self.full[58860:58909]], [64]*4 + [0]*8 + [256]*4
                         + [0]*9 + [20]*7 + [0]*2 + [256]*4 + [0]*6 + [384]*5)
        self.assertEqual(zh.CHECKS[58894].fields["selected1"], zh.WATER)
        self.assertEqual(zh.CHECKS[58894].fields["water"], (1, 1))
        self.assertEqual(zh.CHECKS[58909].fields["loot"], (zh.WATER, 160, 210))
        self.assertIsNone(zh.CHECKS[58920].fields["loot"])
        for f in (58909, 58971, 59032, zh.PICK):
            self.assertEqual(zh.CHECKS[f].fields["water"], (0, 1))
        for f, boss in ((55458, 704), (58465, 30), (58564, 0), (59032, 0),
                        (59179, 115), (59243, 179), (59379, 234)):
            self.assertEqual(zh.CHECKS[f].fields["boss"], boss)
        self.assertEqual(self.full[59243:59379], [(4, 4)]*136)

    def test_dash_ground_and_inventory_are_different(self):
        self.assertEqual(self.full[60479:60541], expand([
            (18, 4, 4), (4, 32, 4), (4, 0, 4), (7, 32, 4), (4, 96, 4), (25, 0, 4)
        ]))
        self.assertEqual(self.full[60541:60668], expand([
            (43, 36, 4), (8, 36, 16), (34, 36, 8), (4, 0, 8),
            (4, 0, 0), (4, 0, 64), (30, 0, 0)
        ]))
        self.assertIsNone(zh.CHECKS[60512].fields["loot"])
        for f, x in ((60521, 340), (60541, 304)):
            self.assertEqual(zh.CHECKS[f].fields["loot"], (zh.HALBERD, x, 213))
            self.assertEqual(zh.CHECKS[f].fields["halberd"], (0, 0))
        pickup = zh.CHECKS[zh.PICK].fields
        self.assertEqual((pickup["halberd"], pickup["slots"]), ((0, 1), (6, 8)))
        self.assertEqual((pickup["hp"], pickup["weapon2"]), ((48, 16), zh.PEAR))
        self.assertIsNone(pickup["loot"])

    def test_swap_and_return(self):
        self.assertEqual([b for _, b in self.swap[61491:61526]],
                         [256]*4 + [0]*15 + [20]*9 + [0]*7)
        self.assertEqual([b for _, b in self.swap[61526:61620]],
                         [256]*4 + [0]*6 + [512]*4 + [0]*33 + [512]*4 + [0]*43)
        self.assertEqual(zh.SWAP[61526].fields["selected2"], zh.HALBERD)
        for frame, held, other, spear in ((61526, zh.PEAR, 1, 0), (61573, zh.HALBERD, 0, 1),
                                          (61620, zh.PEAR, 1, 0)):
            fields = zh.SWAP[frame].fields
            self.assertEqual(fields["weapon2"], held)
            self.assertEqual((fields["halberd"], fields["pear"]), ((0, other), (0, spear)))
            self.assertEqual(fields["hp"], (13, 7))

    def test_drink_last_water_after_pickup(self):
        self.assertEqual([b for _, b in self.full[60769:60853]],
                         [256]*4 + [0]*14 + [36]*9 + [0]*4 + [256]*4 + [0]*7 + [512]*4 + [0]*38)
        self.assertEqual(zh.CHECKS[60800].fields["selected2"], zh.WATER)
        self.assertEqual(zh.CHECKS[60800].fields["water"], (0, 1))
        for f, gauge, boss in ((60853, 5, 140), (60943, 4, 120), (61132, 4, 81),
                               (61460, 3, 81), (62080, 3, 20)):
            mark = zh.CHECKS[f].fields
            self.assertEqual((mark["water"], mark["gauge"], mark["boss"]), ((0, 0), (0, gauge), boss))
        self.assertEqual(zh.CHECKS[62196].fields["boss"], 0)
        self.assertEqual(zh.CHECKS[62511].fields["prompt"], "dialogue")

    def test_token_and_transformation(self):
        self.assertEqual([a for a, _ in self.full[62601:62698]], [64]*4 + [0]*36 + [4]*29 + [24]*28)
        self.assertEqual([a for a, _ in self.full[62698:62743]], [8]*17 + [0]*4 + [64]*4 + [0]*20)
        self.assertEqual([a for a, _ in self.full[62743:62773]], [256]*4 + [0]*15 + [20]*11)
        self.assertEqual(zh.CHECKS[62698].fields["token"], (0, 0))
        self.assertEqual(zh.CHECKS[62743].fields["token_slot"], (7, None))
        end = zh.CHECKS[zh.END].fields
        self.assertEqual((end["selected1"], end["halberd"], end["weapon2"]), (zh.TOKEN, (0, 1), zh.PEAR))
        self.assertEqual((end["slots"], end["form1"]), ((7, 7), None))
        self.assertEqual([a for a, _ in self.demo[62773:62839]], [0]*4 + [256]*4 + [0]*19 + [512]*4 + [0]*35)
        demo = zh.RECRUIT[62839].fields
        self.assertEqual((demo["form1"], demo["token"], demo["slots"]), ("张郃", (0, 0), (6, 7)))

    def test_reject_corrupt_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            for bad in (None, [], {}, {"main": []}, {"main": "x", "swap": []},
                        {"main": self.log["main"], "swap": []}, {**self.log, "recruit": []}):
                path.write_text(json.dumps(bad), encoding="ascii")
                with self.assertRaises(ValueError):
                    zh.read_inputs(path)
            for row in ([0, 0, 0], [1, 4], [1, False, 0], [5301, 48, 0], [5301, 0, 1024]):
                path.write_text(json.dumps({**self.log, "main": [row]}), encoding="ascii")
                with self.assertRaises(ValueError):
                    zh.read_inputs(path)


class PlaybackTests(unittest.TestCase):
    def test_only_the_drink_button_changes(self):
        g = Recorder()
        with patch.object(zh, "crc32", lambda x: x), patch.object(zh.replay, "read_ram", None):
            records = zh.resume(g, compare_drink=True, swap=True, recruit=True)
        self.assertEqual([r["frame"] for r in records if r["branch"] == "keep_water"], [60853])
        self.assertTrue(zh.CHECKS[zh.DRINK].fields["can_drink"])
        self.assertTrue(zh.KEEP_WATER[60853].fields["can_drink"])
        self.assertFalse(zh.CHECKS[60853].fields["can_drink"])
        self.assertEqual(zh.CHECKS[60853].fields["selected2"], zh.replay.FIRE)
        self.assertEqual(len(g.cuts), 3)
        kept = g.cuts[1]
        drank = g.keys[zh.DRINK-zh.START:60853-zh.START]
        self.assertEqual(kept, [(a, 0) for a, b in drank])
        self.assertEqual([b for a, b in drank], [512]*4+[0]*38)
        self.assertEqual(g.keys, expand(zh.read_inputs()["main"]))
        self.assertTrue(zh._args(["roms", "--compare-drink"]).compare_drink)

    def test_main_only_and_optional_restore(self):
        rows = zh.read_inputs()
        for compare, stride in ((False, 4), (True, 1), (True, 4)):
            g = Recorder()
            events, pictures = [], []
            with patch.object(zh, "crc32", lambda x: x), patch.object(zh.replay, "read_ram", None):
                records = zh.resume(g, swap=compare, every=stride,
                                    preview=lambda game, a, b, label: pictures.append(
                                        (game.frame, a, b, label.startswith("对照"))),
                                    checkpoint=lambda game, event: events.append(event))
            self.assertEqual(records, events)
            self.assertEqual(g.frame, zh.END)
            self.assertEqual(g.keys, expand(rows["main"]))
            self.assertEqual(set(g.positions), {29} if compare else set())
            self.assertEqual(g.cuts, [expand(rows["swap"])] if compare else [])
            self.assertEqual(records[-1]["branch"], "main")
            for branch, first, checks in (("main", zh.START, zh.CHECKS), ("swap", zh.FORK, zh.SWAP)):
                want = [(f, p, q) for f, (p, q) in enumerate(expand(rows[branch]), first+1)
                        if f % stride == 0 or f in checks]
                got = [(f, a, b) for f, a, b, side in pictures if side == (branch == "swap")]
                self.assertEqual(got, want if branch == "main" or compare else [])

    def test_recruit_clips_and_restores_even_if_mismatched(self):
        rows = zh.read_inputs()
        for swap in (False, True):
            g = Recorder()
            seen = []
            with patch.object(zh, "crc32", lambda x: x), patch.object(zh.replay, "read_ram", None):
                reports = zh.resume(g, swap=swap, recruit=True, every=4,
                                    preview=lambda game, a, b, label: seen.append((game.frame, label)))
            self.assertEqual(g.frame, zh.END)
            self.assertEqual(g.keys, expand(rows["main"]))
            self.assertEqual(g.cuts, ([expand(rows["swap"])] if swap else []) + [expand(rows["recruit"])])
            self.assertEqual(reports[-1]["branch"], "recruit")
            self.assertEqual(reports[-2]["frame"], zh.END)
            self.assertEqual([item[0] for item in seen[-2:]], [62839, zh.END])
            self.assertIn("恢复", seen[-1][1])
        g = Recorder()
        with patch.object(zh, "crc32", lambda x: 0 if g.frame == 62839 else x), \
                patch.object(zh.replay, "read_ram", None), self.assertRaisesRegex(RuntimeError, "62839"):
            zh.resume(g, recruit=True)
        self.assertEqual(g.frame, zh.END)
        self.assertEqual(g.keys, expand(rows["main"]))

    def test_prefix_and_errors(self):
        g = Recorder()
        with patch.object(zh.longban, "play") as earlier, patch.object(zh, "crc32", lambda x: x), \
                patch.object(zh.replay, "read_ram", None):
            zh.play(g, every=4)
            earlier.assert_called_once_with(g, preview=None, every=4, compare=False)
        for stride in (0, True, 2):
            with self.assertRaises(ValueError):
                zh.resume(Recorder(), every=stride)
        with patch.object(zh, "crc32", lambda x: 0), self.assertRaises(ValueError):
            zh.resume(Recorder())
        for failure, expected in ((58894, 58894), (61573, zh.FORK), (61620, zh.FORK), (60521, 60521)):
            g = Recorder()
            with patch.object(zh, "crc32", lambda value: 0 if g.frame == failure else value), \
                    patch.object(zh.replay, "read_ram", None), self.assertRaisesRegex(RuntimeError, str(failure)):
                zh.resume(g, swap=True)
            self.assertEqual(g.frame, expected)
        g = Recorder()
        with patch.object(zh, "crc32", lambda value: 0 if g.cuts else value), \
                patch.object(zh.replay, "read_ram", None), self.assertRaisesRegex(RuntimeError, "恢复"):
            zh.resume(g, swap=True)
        self.assertEqual(g.frame, zh.FORK)

    def test_decoder_and_screen_are_cross_checked(self):
        def player(n, hp, held, bag):
            return {"item_candidates": [{"id": code, "count": 1} for code in bag],
                    "equipment_candidates": [{"id": zh.longban.EQUIPPED[n-1], "slot": 1}],
                    "weapon_id_hint": held, "hp_pixels": hp, "lives_with_current": 2}

        state = {"players": {1: player(1, 48, zh.longban.FAN, []),
                             2: player(2, 16, zh.PEAR, [zh.WATER])},
                 "drops": [{"item_id": zh.HALBERD, "center_x": 340, "lane_y": 213}],
                 "boss": {"name": "张郃", "hp_pixels": 187, "hp_width": 704}}
        hud = {"players": {1: {"hp_pixels": 48}, 2: {"hp_pixels": 16}}, "boss": {"hp_pixels": 187}}
        mark = zh.CHECKS[zh.LOOT]
        g = SimpleNamespace(frame=zh.LOOT, screen=lambda: mark.crc, ram=lambda: b"")
        with patch.object(zh, "crc32", lambda raw: raw), \
                patch.object(zh.replay, "read_ram", return_value=state), \
                patch.object(zh, "read_hud", return_value=hud):
            event = zh._observe(g, "main", mark)
            self.assertEqual(event["loot"], (zh.HALBERD, 340, 213))
            hud["boss"]["hp_pixels"] = 188
            with self.assertRaisesRegex(RuntimeError, "血条"):
                zh._observe(g, "main", mark)
            hud["boss"]["hp_pixels"] = 187
            state["players"][2]["item_candidates"].append({"id": zh.HALBERD, "count": 1})
            with self.assertRaisesRegex(RuntimeError, "halberd"):
                zh._observe(g, "main", mark)
            state["players"][2]["weapon_id_hint"] = zh.HALBERD
            with self.assertRaisesRegex(RuntimeError, "weapon2"):
                zh._observe(g, "main", mark)
            del state["players"][2]
            with self.assertRaisesRegex(RuntimeError, "60521"):
                zh._observe(g, "main", mark)


class InterfaceTests(unittest.TestCase):
    def test_flags(self):
        self.assertFalse(zh._args(["roms"]).swap)
        self.assertFalse(zh._args(["roms"]).recruit)
        self.assertTrue(zh._args(["roms", "--swap", "--recruit"]).recruit)
        self.assertEqual(zh._args(["roms"]).start_at, 55367)
        args = zh._args(["roms", "--swap", "--watch", "--start-at", "59762", "--paused", "--speed", "0.5"])
        self.assertTrue(args.swap and args.watch and args.paused)
        self.assertEqual((args.start_at, args.speed), (59762, 0.5))
        with redirect_stderr(io.StringIO()):
            for invalid in (["--compare-drink", "--main-only"], ["--swap", "--main-only"], ["--recruit", "--main-only"], ["--speed", "max"], ["--paused"],
                            ["--start-at", "-1"], ["--start-at", str(zh.END+1)], ["--every", "2"]):
                with self.assertRaises(SystemExit):
                    zh._args(["roms", *invalid])

    def test_viewer_names(self):
        view = object.__new__(zh.ZhangHeViewer)
        view.frame, view._card_width = 61573, 420
        view._caption_line = Mock()
        view._values = {"bag2": "背包  红缨梨花枪×1"}
        view._put = lambda key, value, *rest: view._values.update({key: value})
        with patch.object(zh.longban.LongbanViewer, "_refresh"):
            view._refresh((0, 0), "", {"players": {2: {"weapon_id_hint": zh.HALBERD}}})
            self.assertIn("手持真·方天画戟", view._values["bag2"])
            view._values["bag2"] = "手持红缨梨花枪  背包  025C×1"
            view._refresh((0, 0), "", {"players": {2: {"weapon_id_hint": zh.PEAR}}})
            self.assertIn("真·方天画戟×1", view._values["bag2"])
            self.assertNotIn("手持真·方天画戟", view._values["bag2"])

    def test_cli_cleanup_and_restart(self):
        with patch.object(zh, "PGM") as host, patch.object(zh, "ZhangHeViewer") as view, \
                patch.object(zh, "play", side_effect=[zh.spectate._Restart(), []]) as play:
            zh.main(["roms", "--watch", "--start-at", "60512", "--swap"])
            self.assertEqual(host.return_value.__exit__.call_count, 2)
            self.assertEqual(view.call_args.kwargs["start_at"], 60512)
            self.assertTrue(play.call_args.kwargs["swap"])
            view.return_value.finish.assert_called_once()
            view.return_value.close.assert_called_once()
        with patch.object(zh, "PGM") as host, patch.object(zh, "ZhangHeViewer") as view, \
                patch.object(zh, "play", return_value=[]) as play, redirect_stdout(io.StringIO()):
            zh.main(["roms", "--main-only"])
            self.assertFalse(play.call_args.kwargs["swap"])
            self.assertIsNone(play.call_args.kwargs["preview"])
            view.assert_not_called()
            host.return_value.__exit__.assert_called_once()


if __name__ == "__main__":
    unittest.main()
