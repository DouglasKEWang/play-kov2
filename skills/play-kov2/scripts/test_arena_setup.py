"""Offline entry-point regression checks. Never launch any process or game."""

import hashlib
import io
import json
import tempfile
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

if __package__:
    from . import arena
else:
    import arena


class ArenaSetup(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.tmp = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.exe = self.tmp / "kov2pgm.exe"
        # Empty placeholder. Its launch is prevented by both guards.
        self.exe.touch()
        self.info = self.tmp / "build.json"
        self.meta = dict(
            protocol="PGM007A",
            source_sha256=arena.pgm.TREE_SHA256,
            exe_sha256=hashlib.sha256(b"").hexdigest(),
            features=["party-motion-v1", "duo-motion-v2", "av-60-v2"],
        )
        self.info.write_text(json.dumps(self.meta), encoding="ascii")
        for name in ("pgm.zip", "kov2nd.zip"):
            with ZipFile(self.tmp / name, "w") as z:
                z.writestr("placeholder", b"no game")
        stack.enter_context(patch.object(arena.update, "verified_version", return_value="local"))
        stack.enter_context(patch.object(arena.play, "config_path", return_value=self.tmp / "paths.json"))
        stack.enter_context(patch("subprocess.Popen", side_effect=AssertionError("no subprocess")))
        self.game = stack.enter_context(
            patch.object(arena.pgm, "PGM", side_effect=AssertionError("no game"))
        )
        stack.enter_context(patch.object(arena, "readings", return_value={}))

    def call(self, *args, encoding="utf-8"):
        out = io.TextIOWrapper(io.BytesIO(), encoding=encoding, write_through=True)
        err = io.TextIOWrapper(io.BytesIO(), encoding=encoding, write_through=True)
        with redirect_stderr(err), redirect_stdout(out):
            rc = arena.main(["--headless", "--exe", str(self.exe), "--roms", str(self.tmp), *args])

        def read(s):
            return s.buffer.getvalue().decode(s.encoding)

        return rc, read(out), read(err)

    def test_pipe_with_legacy_encoding(self):
        with patch.object(arena.challenge, "paths", return_value=(self.tmp, self.exe)):
            rc, out, err = self.call("--check", encoding="cp1252")
        self.assertEqual(rc, 0, err)
        self.assertEqual(json.loads(out)["name"], "普通孔明")

    def test_pipe_with_legacy_encoding_can_report_an_error(self):
        rc, out, err = self.call("--check", "--hero", "bad", encoding="cp1252")
        self.assertEqual((rc, out), (2, ""))
        self.assertIn("武将", json.loads(err)["error"])

    def test_reject_non_mapping_manifest(self):
        self.info.write_text("[]", encoding="ascii")
        rc, _, err = self.call("--check")
        self.assertEqual(rc, 2)
        self.assertTrue(json.loads(err)["error"])

    def test_reject_non_list_features(self):
        self.info.write_text(json.dumps(dict(self.meta, features=None)), encoding="ascii")
        rc, _, err = self.call("--check")
        self.assertEqual(rc, 2)
        self.assertTrue(json.loads(err)["error"])

    def test_reject_unreadable_archives_without_launch(self):
        for name in ("pgm.zip", "kov2nd.zip"):
            with self.subTest(name=name):
                path = self.tmp / name
                backup = path.read_bytes()
                path.write_bytes(b"")
                try:
                    rc, _, err = self.call("--check", "--review")
                    self.assertEqual(rc, 2)
                    self.assertTrue(json.loads(err)["error"])
                    self.assertFalse((self.tmp / "runs").exists())
                finally:
                    path.write_bytes(backup)
        self.game.assert_not_called()

    def test_failure_before_start_does_not_leave_an_unexplained_empty_log(self):
        self.game.side_effect = RuntimeError("no frame")
        with patch.object(arena.challenge, "paths", return_value=(self.tmp, self.exe)):
            rc, _, err = self.call("--start", "--review")
        self.assertEqual(rc, 2)
        self.assertIn("no frame", json.loads(err)["error"])
        for path in self.tmp.rglob("events.jsonl"):
            self.assertTrue(path.with_name("summary.json").exists() or json.loads(err).get("output"))
