"""Exercise the bounded game adviser locally, without launching an emulator or model."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import unittest
from unittest.mock import Mock, patch

import api_play as driver
from fbarr import agent_game as game
import play
from test_play import Machine


def sample(frame=4479):
    return {"frame": frame, "pads": {"1": {"name": "普通孔明"}, "2": {"name": "血赵云"}}, "foes": [[340, 168]]}


def response(frame=4479):
    return {"at": frame, "moves": {"1": "6:8", "2": "2 8A"}}


class Adviser(unittest.TestCase):
    def test_focused_prompt(self):
        p = dict(name="血赵云", x=60, y=180, facing_hint="right", hp=79, gauge=1, score=1600)
        state = {"players": {"2": dict(p, path="secret", panel="secret")}, "frame": 6002,
                 "picture": "secret", "session": "secret", "enemies": [
                     {"x": 70, "y": 170}, {"x": 5, "y": 170, "boss": True}, {"x": -1, "y": 158}]}
        s = game.prompt_state(state)
        text = driver.prompt(s)
        self.assertEqual(s, {"frame": 6002, "pads": {"2": p}, "foes": [[70, 170]]})
        self.assertNotIn("secret", text)
        self.assertIn("血赵云", text)
        self.assertIn("24 帧", text)
        self.assertIn("禁止写游戏内存", text)

    def test_no_state_assignments_or_tools(self):
        for obj in (dict(response(), inventory={}), dict(response(), hp=128),
                    dict(response(), tool="trainer"), dict(response(), moves={"1": "hp=128", "2": "A"})):
            with self.assertRaises(ValueError):
                driver.validate(obj, sample())

    def test_preview_and_stale_do_not_open_client(self):
        for flags, status in (([], 0), (["--show-prompt"], 0), (["--send", "--at", "1"], 2)):
            with patch.object(play, "receive", return_value=sample()) as call, patch.object(
                    driver.api, "chat") as client, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(driver.main(["session", *flags]), status)
                client.assert_not_called()
                call.assert_called_once_with("session", "sample")

    def test_explicit_anchor_and_budget(self):
        for flags in (["--send"], ["--show-prompt", "--send", "--at", "1"], ["--rounds", "11"],
                      ["--rounds", "0"], ["--rounds", "-2"]):
            with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()), patch.object(play, "receive") as call:
                driver.main(["session", *flags])
            call.assert_not_called()

    def test_no_tools_no_drops_no_wrong_frames(self):
        for bad in (None, {}, {"at": True, "moves": response()["moves"]}, dict(response(), at=4479.0),
                    response(4444), dict(response(), command="look"), dict(response(), moves={"1": "6A"}),
                    dict(response(), moves={"1": "5", "2": "D"}), dict(response(), moves={"1": "BC", "2": "A"}),
                    dict(response(), moves={"1": "6:24 A", "2": "6A"})):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                driver.validate(bad, sample())
        self.assertEqual(driver.validate(response(), sample()), response()["moves"])

    def test_fresh_context_and_stop(self):
        replies = [sample(), {"frame": 4488, "delta": {}, "picture_crc32": "00000000"},
                   sample(4488), {"frame": 4497, "delta": {"2": {"hp": -1}}, "stop": "受伤", "picture_crc32": "00000001"}]
        chat = Mock(side_effect=[(response(), {"input": 1}), (response(4488), {})])
        out = io.StringIO()
        with patch.object(play, "receive", side_effect=replies) as queue, patch.object(driver.api, "chat", return_value=chat), redirect_stdout(out):
            self.assertEqual(driver.main(["secret-id", "--send", "--at", "4479", "--rounds", "5"]), 0)
        self.assertEqual([call.args[1] for call in queue.call_args_list], ["sample", "assist", "sample", "assist"])
        self.assertNotIn("secret-id", str(chat.call_args_list))
        self.assertEqual(chat.call_count, 2)
        report = json.loads(out.getvalue())
        self.assertIn("skill_version", report)
        self.assertEqual(len({row["prompt_id"] for row in report["turns"]}), 2)
        self.assertEqual((report["requests"], report["executed"], report["stop"]), (2, 2, "受伤"))

    def test_no_retry_on_model_error_or_race(self):
        for answer in (driver.api.ModelError("未返回动作"), (response(1), {}), (response(), {})):
            chat = Mock(side_effect=[answer])
            with patch.object(play, "receive", side_effect=[sample(), RuntimeError("帧已变化")]), patch.object(
                    driver.api, "chat", return_value=chat), redirect_stderr(io.StringIO()) as err:
                self.assertEqual(driver.main(["s", "--send", "--at", "4479", "--rounds", "3"]), 2)
            self.assertEqual(chat.call_count, 1)
            self.assertEqual(json.loads(err.getvalue())["executed"], 0)

    def test_host_checks_before_keys(self):
        g = Machine()
        log = game.record(2, g.observe())
        cmd = {"op": "assist", **response()}
        with patch.object(game, "opening_issue", return_value="有道具"), self.assertRaises(ValueError):
            play.handle(g, log, cmd)
        with patch.object(game, "opening_issue", return_value=""):
            for bad in (dict(cmd, at=0), dict(cmd, moves={"1": "6A", "2": "D"}), dict(cmd, picture=True)):
                with self.assertRaises(ValueError):
                    play.handle(g, log, bad)
            g.frame = game.coach.OPEN[2] + game.coach.LIMIT - 3
            with self.assertRaises(ValueError):
                play.handle(g, log, dict(cmd, at=g.frame))
        self.assertEqual(g.actions, [])
        self.assertEqual(log["moves"], [])

    def test_field_checks_and_roster(self):
        g = Machine()
        g.ram = lambda: b""
        board = {"enemies": [{"center_x": 100, "lane_y": 150}], "players": {1: {}, 2: {}}}
        with patch.object(game, "read_ram", return_value=board):
            self.assertTrue(game.opening_issue(g, 2))
        with patch.object(game.coach, "stop_reason", return_value=""):
            for other in ({"drops": [1]}, {"choice_marks": [1]}, {"position_suspended": True},
                          {"enemies": []}, {"players": {1: {"form_hint": "吕布"}}}, {}):
                with patch.object(game, "read_ram", return_value=dict(board, **other)):
                    self.assertEqual(bool(game.opening_issue(g, 2)), bool(other))
        g.frame += game.coach.LIMIT
        self.assertTrue(game.opening_issue(g, 2))


if __name__ == "__main__":
    unittest.main()
