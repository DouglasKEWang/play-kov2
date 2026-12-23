"""Run with python -B -m unittest discover -s tools from the repository root."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

import prepare_skill as release


class ReleaseTest(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(["git", "-c", "core.autocrlf=false", *args], cwd=self.repo)

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name) / "技能"
        self.repo.mkdir()
        self.git("init", "-q")
        self.root = self.repo / release.SUBDIR
        self.marker = self.root / release.update.MARK
        self.page = self.root / "references/local-agents.md"
        for name in ("SKILL.md", "references/local-agents.md", "scripts/play.py",
                     "scripts/update.py", "assets/test.key", release.update.MARK):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"line\r\n" if path.suffix == ".key" else b"text\n")
        self.git("add", "--", release.SUBDIR)

    def test_marker_only_and_index_untouched(self):
        prior = self.git("ls-files", "-s")
        with self.assertRaisesRegex(ValueError, "write"):
            release.prepare(self.repo)
        version, changed = release.prepare(self.repo, True)
        self.assertTrue(changed)
        self.assertEqual(self.git("ls-files", "-s"), prior)
        self.assertEqual((self.root / "assets/test.key").read_bytes(), b"line\r\n")
        self.git("add", "--", self.marker.relative_to(self.repo).as_posix())
        self.assertEqual(release.prepare(self.repo), (version, False))
        self.assertTrue(release.update.valid(release.update.local(self.root)))

    def test_unsaved_work_and_notes_stop_release(self):
        self.page.write_bytes(b"local")
        with self.assertRaisesRegex(ValueError, "暂存"):
            release.prepare(self.repo, True)
        self.git("add", "--", release.SUBDIR)
        (self.root / "references/note.md").write_bytes(b"private")
        with self.assertRaisesRegex(ValueError, "笔记"):
            release.prepare(self.repo, True)
        self.assertEqual(self.marker.read_bytes(), b"text\n")
