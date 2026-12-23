"""Test the real HTTP path on loopback only. No SDK, real key or emulator needed."""
import argparse
import contextlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import io
import json
import os
import re
from threading import Thread
import unittest
from unittest.mock import patch

import api_test as quiz
import model_api as api


def options(*argv):
    parser = argparse.ArgumentParser()
    api.add_provider(parser)
    return parser.parse_args(list(argv))


def response(obj, reason="stop"):
    return json.dumps({"choices": [{"message": {"content": json.dumps(obj), "reasoning_content": "ignored"},
                                    "finish_reason": reason}],
                       "usage": {"prompt_tokens": 144, "completion_tokens": 13, "prompt_cache_hit_tokens": 30}}).encode()


class Decisions(unittest.TestCase):
    def test_only_relevant_material(self):
        for name in quiz.CASES:
            small, key = quiz.exam(name)
            bare, no_key = quiz.exam(name, "none")
            full, full_key = quiz.exam(name, "full")
            self.assertEqual(key, no_key)
            self.assertEqual(key, full_key)
            self.assertLess(len(bare), len(small))
            self.assertLess(len(small), len(full))
            self.assertNotIn("随附攻略", bare)
            self.assertNotIn(str(quiz.ROOT), full)
            self.assertEqual(list(json.loads(small.rsplit("\n题目\n", 1)[1])), [name])
        self.assertLess(len(quiz.exam("all")[0]), 6000)
        self.assertNotIn("张郃", quiz.exam("item")[0])

    def test_local_report_compares_version_and_prompt_without_sending_them(self):
        out = io.StringIO()
        with patch.object(quiz.update, "verified_version", return_value="deadbeefcafe"), \
                contextlib.redirect_stdout(out):
            self.assertEqual(quiz.main([]), 0)
        prompt, _ = quiz.exam("all")
        data = json.loads(out.getvalue())
        self.assertEqual(data["skill_version"], "deadbeefcafe")
        self.assertEqual(data["prompt_id"], quiz.prompt_id(prompt))
        self.assertNotIn(data["skill_version"], prompt)
        self.assertNotIn(data["prompt_id"], prompt)
        self.assertNotEqual(data["prompt_id"], quiz.prompt_id(quiz.exam("all", seed=24)[0]))

    def test_seeded_local_scoring(self):
        prompt, key = quiz.exam("all")
        self.assertEqual((prompt, key), quiz.exam("all"))
        self.assertNotEqual(key, quiz.exam("all", seed=24)[1])
        self.assertNotIn(json.dumps(key, separators=(",", ":")), prompt)
        for seed in (0, 204, 12345):
            prompt, key = quiz.exam("all", seed=seed)
            cases = json.loads(prompt.rsplit("\n题目\n", 1)[1])
            for name, letter in key.items():
                self.assertEqual(cases[name]["选项"][letter], quiz.CASES[name].options[0])
        self.assertEqual(quiz.grade({"answers": key}, key)["correct"], len(key))
        bad = dict(key, item="B" if key["item"] == "A" else "A")
        self.assertEqual(quiz.grade({"answers": bad}, key)["wrong"], ["item"])

    def test_refuse_extra_or_incomplete_fields(self):
        for obj in ({}, {"answers": []}, {"answers": {"item": "AB"}}, {"answers": {"item": ["A"]}},
                    {"answers": {"item": "A", "extra": "B"}}, {"answers": {"item": "A"}, "shell": "x"}):
            with self.assertRaises(api.ModelError):
                quiz.grade(obj, {"item": "A"})
        for s in ('[1]', 'markdown', '{"x":1,"x":2}', '{"n":{"x":2,"x":1}}', 'run()'):
            with self.assertRaises(api.ModelError):
                api.parse_object(s)

    def test_no_secret_or_connection_without_send(self):
        for argv in ([], ["--show-prompt"], ["--mode", "none", "--case", "water"]):
            out = io.StringIO()
            with patch.object(api, "_secret") as keys, patch.object(api.urllib.request, "build_opener") as conn:
                with contextlib.redirect_stdout(out):
                    self.assertEqual(quiz.main(argv), 0)
                keys.assert_not_called()
                conn.assert_not_called()
                if "--show-prompt" not in argv:
                    self.assertEqual(json.loads(out.getvalue())["requests"], 0)
        with self.assertRaises(api.ModelError):
            api.chat(options())

    def test_offline_scoring_accepts_stdin_without_a_key(self):
        inp = io.StringIO(json.dumps({"answers": quiz.exam("all")[1]}))
        output = io.StringIO()
        with patch.object(quiz.sys, "stdin", inp), patch.object(api, "chat") as client:
            with contextlib.redirect_stdout(output):
                self.assertEqual(quiz.main(["--grade", "-"]), 0)
            client.assert_not_called()
        result = json.loads(output.getvalue())
        self.assertEqual(result["requests"], 0)
        self.assertEqual(result["correct"], len(quiz.CASES))

    def test_panel_names_in_documents(self):
        banned = re.compile(r"(?<!子龙)朱雀(?!神器)|子龙朱雀神器|朱雀鼎|八卦|八阵(?!图)|火扇|冰扇|"
                            r"真戟|(?<!红缨)梨花枪|猛龙(?!出闸)|落雷(?!术)|大鹏(?!展翅)|民兵册")
        for doc in quiz.ROOT.rglob("*.md"):
            self.assertIsNone(banned.search(doc.read_text(encoding="utf-8")), doc.name)


class Providers(unittest.TestCase):
    def test_destinations(self):
        for provider in ("deepseek", "openai", "gemini", "claude"):
            with self.assertRaises(api.ModelError):
                api.settings(options("--provider", provider, "--model", "test", "--endpoint",
                                     "https://example.org/v1/chat/completions"))
        for provider, url in (("local", "https://example.org/v1/chat/completions"),
                              ("local", "http://127.0.0.1.example.org/v1/chat/completions"),
                              ("compatible", "http://example.org/v1/chat/completions"),
                              ("compatible", "https://example.org/chat/completions?key=x"),
                              ("compatible", "https://user@example.org/v1/chat/completions"),
                              ("compatible", "https://example.org/v1")):
            with self.assertRaises(api.ModelError):
                api.settings(options("--provider", provider, "--model", "model", "--endpoint", url))
        for argv in (["--model", "bad id"], ["--provider", "openai"], ["--timeout", "0"],
                     ["--max-tokens", "99999"]):
            with self.assertRaises(api.ModelError):
                api.settings(options(*argv))

    def test_requests(self):
        for vendor in ("deepseek", "openai", "gemini", "claude", "compatible"):
            with self.subTest(provider=vendor):
                args = options("--send", "--provider", vendor)
                if vendor != "deepseek":
                    args.model = "test"
                if vendor == "compatible":
                    args.endpoint = "https://example.org/v1/chat/completions"
                uri, variable, name = api.settings(args)
                with patch.dict(os.environ, {variable: "fixture-only"}), patch.object(api.urllib.request, "build_opener") as make:
                    stub = make.return_value.open
                    body = response({"ok": 1})
                    if vendor == "claude":
                        body = json.dumps({"stop_reason": "end_turn", "content": [{"type": "text", "text": '{"ok":1}'}],
                                           "usage": {"input_tokens": 144, "output_tokens": 13}}).encode()
                    stub.return_value.__enter__.return_value.read.return_value = body
                    obj, usage = api.chat(args)("JSON 测试")
                    self.assertEqual((obj, usage["input"], usage["output"]), ({"ok": 1}, 144, 13))
                    stub.assert_called_once()
                    req = stub.call_args.args[0]
                    self.assertEqual(req.full_url, uri)
                    self.assertNotIn(b"fixture-only", req.data)
                    data = json.loads(req.data)
                    self.assertEqual(data["model"], name)
                    self.assertEqual(data["messages"], [{"role": "user", "content": "JSON 测试"}])
                    if vendor == "claude":
                        self.assertEqual(req.get_header("X-api-key"), "fixture-only")
                    else:
                        self.assertEqual(req.get_header("Authorization"), "Bearer fixture-only")
                    if vendor == "deepseek":
                        self.assertEqual((name, data["thinking"]["type"], data["response_format"]["type"]),
                                         ("deepseek-flash", "disabled", "json_object"))
                    if vendor == "openai":
                        self.assertFalse(data["store"])

    def test_bad_finishes_and_errors(self):
        for raw in (b"[]", response({}, "length"), response({}, "tool_calls"), b"{}", b"<html>"):
            with self.assertRaises(api.ModelError):
                api._decode("deepseek", raw)
        with patch.dict(os.environ, {"DEEPSEEK_API_KEY": "fixture-only"}), patch.object(api.urllib.request, "build_opener") as make:
            stub = make.return_value.open
            stub.side_effect = api.urllib.error.HTTPError("https://example.org", 401, "fixture-only", {}, io.BytesIO())
            with self.assertRaisesRegex(api.ModelError, "401") as raised:
                api.chat(options("--send"))("JSON")
            self.assertNotIn("fixture-only", str(raised.exception))
            stub.assert_called_once()

    def test_local_post_and_no_redirect(self):
        calls = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                calls.append("redirected")
                self.send_error(400)

            def do_POST(self):
                calls.append((self.headers.get("Authorization"), json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                if len(calls) == 1:
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(response({"answers": {"item": "B"}}))
                else:
                    self.send_response(302)
                    self.send_header("Location", "/other")
                    self.end_headers()

        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            t = Thread(target=server.serve_forever, kwargs={"poll_interval": .03}, daemon=True)
            t.start()
            try:
                args = ["--send", "--provider", "local", "--endpoint",
                        f"http://127.0.0.1:{server.server_port}/v1/chat/completions", "--model", "stub"]
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    self.assertEqual(quiz.main(args + ["--case", "item"]), 0)
                self.assertEqual(json.loads(buf.getvalue())["usage"]["input"], 144)
                with self.assertRaisesRegex(api.ModelError, "302"):
                    api.chat(options(*args))("JSON")
                self.assertEqual(len(calls), 2)
                self.assertIsNone(calls[0][0])
                self.assertEqual(calls[0][1]["messages"][0]["content"], quiz.exam("item")[0])
            finally:
                server.shutdown()
                t.join(2)


if __name__ == "__main__":
    unittest.main()
