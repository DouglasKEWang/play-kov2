"""Frame, command and recording checks. No live game files or keys."""
import contextlib
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import play
from fbarr import agent_game as game
from fbarr import pgm


class Machine:
    def __init__(self):
        self.frame = 4479
        self.actions = []

    def step(self, n, *pads):
        self.frame += n
        self.actions.append((n, pads))

    def observe(self):
        return {"frame": self.frame, "picture_crc32": f"{self.frame:08x}", "players": {}}


class AgentActions(unittest.TestCase):
    def test_independent_reader_recording(self):
        path = Path(__file__).resolve().parents[1] / "assets" / "first-duo.json"
        log = json.loads(path.read_text(encoding="utf8"))
        game.validate(log)
        self.assertEqual(log["start"], [4479, "207b3f31"])
        self.assertEqual((log["players"], len(log["moves"])), (2, 24))
        self.assertEqual(log["moves"][-1][1:], [5229, "e578b4ed"])

    def test_replay_selects_old_opening_only_for_original_format(self):
        g = Machine()
        log = game.record(2, g.observe())
        self.assertEqual(log["format"], "play-kov2/2")
        with patch.object(game, "opening", return_value=g.observe()) as start:
            game.replay(g, log)
            start.assert_called_once_with(g, 2)
            log["format"] = "play-kov2/1"
            game.replay(g, log)
            start.assert_called_with(g, 2, legacy=True)
            log["format"] = "play-kov2/3"
            with self.assertRaises(ValueError):
                game.replay(g, log)
            self.assertEqual(start.call_count, 2)

    def test_independent_pad_lengths_and_release(self):
        m = {"1": "2 3 6A", "2": "2 8A"}
        self.assertEqual(game.timeline(m, 2), [
            (4, (pgm.DOWN, pgm.DOWN, 0, 0)),
            (4, (pgm.DOWN | pgm.RIGHT, pgm.UP | pgm.A, 0, 0)),
            (4, (pgm.RIGHT | pgm.A, 0, 0, 0))])
        g = Machine()
        with patch.object(game, "observe", lambda g: g.observe()):
            info = game.apply(g, 2, g.frame, m)
        self.assertEqual((info["frame"], info["advanced"]), (4492, 13))
        self.assertEqual(g.actions[-1], (1, ()))

    def test_four_playable_seats_and_local_chords(self):
        self.assertEqual(game.timeline({"1": "a", "2": "9b", "3": "4C", "4": "BC"}, 4),
                         [(4, (pgm.A, pgm.UP | pgm.RIGHT | pgm.B, pgm.LEFT | pgm.C, pgm.B | pgm.C))])
        self.assertEqual(game.sequence("5:120"), [0]*120)

    def test_validate_whole_plan_before_first_key(self):
        g = Machine()
        for spec in ("", " ", "61A", "0", "ABAA", "a::3", "5:121", "A:0", "start", "coin", "↑", "5:80 5:50"):
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                game.apply(g, 2, 4479, {"1": "A", "2": spec})
        for spec in ({}, {"3": "A"}, {1: "A"}, {"1": ["A"]}):
            with self.assertRaises(ValueError):
                game.apply(g, 2, 4479, spec)
        for f in (0, 4480, True, 4479.0, None):
            with self.assertRaises(ValueError):
                game.apply(g, 2, f, {"1": "A"})
        self.assertEqual(g.actions, [])

    def test_api_has_a_smaller_vocabulary(self):
        for spec in ("D", "BC", "AB", "1C", "C", "2:25"):
            with self.assertRaises(ValueError):
                game.timeline({"1": spec, "2": "A"}, 2, remote=True)
        with self.assertRaises(ValueError):
            game.timeline({"1": "6C"}, 2, remote=True)
        self.assertEqual(len(game.timeline({"1": "6C", "2": "2 8A"}, 2, remote=True)), 2)

    def test_inconsistent_record_and_stale_step(self):
        g = Machine()
        log = game.record(2, g.observe())
        with patch.object(game, "observe", lambda game: game.observe()), patch.object(
                game, "opening", lambda g, n: g.observe()):
            req = {"op": "step", "moves": {"1": "6:12", "2": "A"}, "at": g.frame}
            new = play.handle(g, log, req)
            with self.assertRaises(ValueError):
                play.handle(g, log, req)
            self.assertEqual(len(log["moves"]), 1)
            self.assertEqual(play.handle(g, log, {"op": "look"})["frame"], new["frame"])
            self.assertEqual(game.replay(Machine(), log)["verified"], 1)
            log["moves"][0][-1] = "00ffffff"
            with self.assertRaises(RuntimeError):
                game.replay(Machine(), log)
            log["moves"][0][-2] += 2
            with self.assertRaises(ValueError):
                game.validate(log)

    def test_protocol_has_no_system_commands(self):
        for command in (None, ["step"], {"op": "look", "picture": "file"},
                        {"op": "close", "args": []}, {"op": "shell"}, {"op": "step", "at": 4479}):
            with self.assertRaises(ValueError):
                play.handle(Machine(), {}, command)
        for session in ("../sample", "000", "a"*25, ""):
            with self.assertRaises(ValueError):
                play.directory(session)

    def test_display_and_deltas(self):
        raw = {"players": {2: {"character_id": 11, "character_name": "血赵云", "position_valid": True,
                               "sprite_index": 0, "hp_pixels": 61, "hud_item_id": "0x0214",
                               "item_candidates": [{"slot": 3, "id": "0x0214", "count": 1}],
                               "spent_seals": [{"slot": 1, "id": "0x0233", "count": 0}]}},
               "sprites": [(5, 6, 10, 14, 1, 1, 1001)], "enemies": [],
               "drops": [{"kind": "weapon", "possible_ids": ["0x023F", "0x025C"]}]}
        g = Machine()
        g.screen = lambda: b"frame"
        before = game.observe(g, raw)
        self.assertEqual(before["players"]["2"]["inventory"], [["张郃", 0], ["朱雀神器", 1]])
        self.assertEqual(before["drops"][0]["possible"], ["方天画戟", "真方天画戟"])
        raw["players"][2].update(hp_pixels=57, item_candidates=[])
        after = game.observe(g, raw)
        self.assertEqual(game.delta(before, after), {"2": {"hp": -4, "inventory_changed": True}})

    def test_unassigned_pickup_not_selected_hud_and_armor_change(self):
        g = Machine()
        g.screen = lambda: b"frame"
        raw = {"players": {1: {"character_id": 3, "hud_item_id": "0x021C"}},
               "sprites": [], "enemies": [], "drops": []}
        before = game.observe(g, raw)
        raw["gear_labels"] = [dict(kind="POWER", percent=12, xy=[238, 178])]
        raw["players"][1].update(
            item_candidates=[dict(id="0x021C", slot=1, count=1), dict(id="0x0245", slot=6, count=1)],
            equipment_candidates=[dict(id="0x0276", count=1)])
        after = game.observe(g, raw)
        self.assertEqual(after["players"]["1"]["selected"], "威灵仙")
        self.assertEqual(after["players"]["1"]["inventory"][-1], ["毒龙铁胎弓", 1])
        self.assertEqual(after["players"]["1"]["armor_hint"], "踏云天衣")
        self.assertEqual(after["gear_labels"], [dict(kind="POWER", percent=12, xy=[238, 178])])
        self.assertEqual(game.delta(before, after), {"1": dict(inventory_changed=True, armor_changed=True)})
        self.assertNotIn("gear_labels", game.prompt_state(after))

    def test_archive_lookup_does_not_require_executable_or_bios(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ, {"LOCALAPPDATA": tmp}, clear=True):
            d = Path(tmp)
            f = d / "kov2nd.zip"
            with self.assertRaises(ValueError):
                play.game_archive(d)
            f.touch()
            with patch.object(pgm, "verified_binary", side_effect=AssertionError):
                self.assertEqual(play.game_archive(d), f.resolve())
                with patch.dict(os.environ, {"KOV2_ROMS": tmp}):
                    self.assertEqual(play.game_archive(None), f.resolve())

    def test_local_config_is_optional_and_does_not_overwrite(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ, {"LOCALAPPDATA": tmp}):
            d = Path(tmp)
            with patch.object(play, "paths", return_value=(d, d / "game.exe")):
                args = play.parser().parse_args(["configure", "--roms", str(d), "--exe", str(d / "game.exe")])
                self.assertTrue(play.execute(args)["configured"])
            cfg = play.config_path()
            original = cfg.read_bytes()
            self.assertEqual(set(json.loads(original)), {"roms", "exe"})
            with patch.object(play, "paths", return_value=(d / "other", d / "new.exe")), self.assertRaises(ValueError):
                play.execute(args)
            self.assertEqual(cfg.read_bytes(), original)

    def test_missing_actor_is_not_reported_as_a_death(self):
        before = {"players": {"1": {"lives": 3}, "2": {"lives": 2}}}
        interrupted = game.check_seats({"players": {"1": {"lives": 3}}}, 2)
        self.assertTrue(interrupted["pause_combat"])
        self.assertEqual(interrupted["unseen_seats"], ["2"])
        self.assertEqual(game.delta(before, interrupted), {})
        self.assertNotIn("unseen_seats", game.check_seats(before, 2))

    def test_doctor_without_files_never_starts_a_host(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ, {"LOCALAPPDATA": tmp}, clear=True):
            out = io.StringIO()
            with patch.object(play.subprocess, "Popen") as host, contextlib.redirect_stdout(out):
                self.assertEqual(play.main(["doctor"]), 0)
                host.assert_not_called()
            self.assertFalse(json.loads(out.getvalue())["ready"])
            self.assertEqual(json.loads(out.getvalue())["skill_version"], play.update.verified_version())


if __name__ == "__main__":
    unittest.main()
