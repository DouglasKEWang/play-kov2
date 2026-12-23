"""独立技能副本的离线升级、拒绝覆盖和回退。使用临时合成文件。"""
from contextlib import redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import update as u


def sample(tag):
    files = {"SKILL.md": tag, "references/local-agents.md": b"how", "scripts/play.py": tag,
             "scripts/update.py": b"not executed", "assets/demo.key": b"line\r\nend"}
    files[u.MARK] = u.stamp(files)
    return files


def pack(files, official=False, stamp=b"1"*40):
    f = BytesIO()
    with ZipFile(f, "w") as z:
        if official:
            z.comment = stamp
            z.writestr("play-kov2-main/README.md", b"not part of the skill")
        for k, v in files.items():
            z.writestr(("play-kov2-main/skills/" if official else "") + "play-kov2/" + k, v)
    return f.getvalue()


class Update(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "技能 副本"
        self.old = sample(b"old")
        self.new = sample(b"new")
        del self.new["assets/demo.key"]
        self.new["scripts/fbarr/abc.py"] = b"raise ValueError"
        self.new[u.MARK] = u.stamp(self.new)
        for k, v in self.old.items():
            (self.root/k).parent.mkdir(parents=True, exist_ok=True)
            (self.root/k).write_bytes(v)
        self.package = self.root.parent / "release.zip"
        self.package.write_bytes(pack(self.new, True))

    def invoke(self, *args):
        stream = StringIO()
        with patch.object(u, "build_opener", side_effect=AssertionError), redirect_stdout(stream):
            ret = u.main(["--json", "--target", str(self.root), *map(str, args)])
        self.assertEqual(ret, 0)
        return json.loads(stream.getvalue())

    def test_verified_version_only_reports_intact_trees(self):
        with patch.object(u, "build_opener", side_effect=AssertionError):
            self.assertEqual(u.verified_version(self.root), u.digest(self.old)[:12])
            (self.root/"SKILL.md").write_bytes(b"local")
            self.assertIsNone(u.verified_version(self.root))
            (self.root/"SKILL.md").write_bytes(self.old["SKILL.md"])
            (self.root/"notes.txt").write_bytes(b"personal notes")
            self.assertIsNone(u.verified_version(self.root))
            self.assertIsNone(u.verified_version(self.root/"missing"))

    def test_preview_install_and_restore(self):
        self.assertTrue(self.invoke("--local")["clean"])
        report = self.invoke("--package", self.package)
        self.assertTrue(report["changed"])
        self.assertEqual(report["commit"], "1"*40)
        self.assertEqual(u.local(self.root), self.old)
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
            self.invoke("--apply", "--package", self.package, "--expect", "bad")
        self.assertEqual(u.local(self.root), self.old)
        r = self.invoke("--apply", "--package", self.package, "--expect", report["target"])
        self.assertEqual(u.local(self.root), self.new)
        self.assertEqual(u.fetch(Path(r["backup"]))[0], self.old)
        self.assertIsNone(self.invoke("--apply", "--package", self.package)["backup"])
        self.invoke("--apply", "--package", r["backup"])
        self.assertEqual(u.local(self.root), self.old)

    def test_refuse_edited_or_unidentified_tree(self):
        for name in ("scripts/play.py", "scripts/private.py", u.MARK):
            with self.subTest(name=name):
                (self.root/name).write_bytes(b"mine")
                actual = u.local(self.root)
                self.assertFalse(u.valid(actual))
                with self.assertRaises(ValueError):
                    u.install(self.root, actual, self.new)
                self.assertEqual(u.local(self.root), actual)
                if name in self.old:
                    (self.root/name).write_bytes(self.old[name])
                else:
                    (self.root/name).unlink()
        (self.root/"private.rom").write_bytes(b"mine")
        with self.assertRaises(ValueError):
            u.local(self.root)

    def test_reject_links_before_reading(self):
        with patch.object(u, "linked", side_effect=lambda f: f.name == "scripts"):
            with self.assertRaises(ValueError):
                u.local(self.root)
        with self.assertRaises(ValueError):
            u.install(self.root, self.old, {**self.new, "malformed": b"!"})

    def test_refuse_vcs_and_change_between_check_and_apply(self):
        (self.root.parent/".git").mkdir()
        with self.assertRaisesRegex(ValueError, "git pull"):
            u.install(self.root, self.old, self.new)
        (self.root.parent/".git").rmdir()
        (self.root/"SKILL.md").write_text("mine")
        with self.assertRaises(ValueError):
            u.install(self.root, self.old, self.new)
        self.assertEqual((self.root/"SKILL.md").read_text(), "mine")

    def test_restore_on_write_failure(self):
        original = u.replace_one

        def block(path, old, new):
            if path.name == "abc.py":
                raise OSError("busy")
            return original(path, old, new)

        with patch.object(u, "replace_one", side_effect=block):
            with self.assertRaisesRegex(RuntimeError, "已回退"):
                u.install(self.root, self.old, self.new)
        self.assertEqual(u.local(self.root), self.old)

    def test_reject_malformed_or_incomplete_release(self):
        for bad in ("../x.py", "scripts/../x.py", "scripts/a:b.py", "assets/file.exe",
                    "scripts/PRN.py", "scripts/PLAY.py", "scripts\\bad.py", "/scripts/x.py"):
            files = {**self.new, bad: b"not a skill file"}
            files[u.MARK] = u.stamp(files)
            with self.subTest(name=bad), self.assertRaises(ValueError):
                u.unpack(pack(files), official=False)
        for item in (pack(self.new), pack(self.new, True, b"bad"),
                     pack({**self.new, "SKILL.md": b"oops"}, True)):
            with self.assertRaises(ValueError):
                u.unpack(item, official=True)


if __name__ == "__main__":
    unittest.main()
