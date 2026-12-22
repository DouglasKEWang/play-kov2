"""Offline tests. No game package, external emulator or compiler required."""
import hashlib
import json
from pathlib import Path
from struct import pack, unpack
import tempfile
import unittest
from zipfile import ZipFile
from zlib import crc32, decompress

if __package__:
    from . import build, duo, pgm
else:
    import build
    import duo
    import pgm


class FrameTests(unittest.TestCase):
    def test_test_button(self):
        host = object.__new__(pgm.PGM)
        sent = []
        host._command = lambda *cmd: sent.append(cmd)
        host.frame = 123
        self.assertEqual(host.diagnostics(), 123)
        host.diagnostics(1)
        host.diagnostics(30)
        for bad in (True, 4.5, None, 0, -1, 31):
            with self.assertRaises(ValueError):
                host.diagnostics(bad)
        self.assertEqual(sent, [(6, 4), (6, 1), (6, 30)])

    def test_all_inputs(self):
        self.assertEqual([1 << i for i in range(10)], list(pgm.KEYS.values()))
        self.assertEqual(pgm.keymask("A+b+C"), pgm.A | pgm.B | pgm.C)
        self.assertEqual(pgm.keymask("left+UP+a+a"), pgm.LEFT | pgm.UP | pgm.A)
        self.assertEqual(pgm.keymask("b+c+d"), 896)
        self.assertEqual(pgm.keymask("-"), 0)
        for bad in (None, True, -1, 1024, "bomb", "up+down", "a++b",
                    "left+right", pgm.LEFT | pgm.RIGHT, pgm.UP | pgm.DOWN):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                pgm.keymask(bad)

    def test_step_packet(self):
        g = pgm.PGM.__new__(pgm.PGM)
        g.frame = 0
        calls = []
        g._command = lambda *args: calls.append(args)
        g.step(4, "right+a", "left+b", "start", "coin")
        g.step()
        self.assertEqual(calls, [(1, 4, 96, 144, 2, 1), (1, 1, 0, 0, 0, 0)])
        for invalid in (-1, 36001, False, 1.5):
            with self.assertRaises(ValueError):
                g.step(invalid)
        for invalid in (-1, 32, True):
            with self.assertRaises(ValueError):
                g.save(invalid)
            with self.assertRaises(ValueError):
                g.load(invalid)
        self.assertEqual(len(calls), 2)

    def test_route_checkpoints(self):
        frame = 0
        visited = []
        for frames, *buttons in duo.STEPS:
            self.assertIn(len(buttons), (0, 1, 2))
            for key in buttons:
                pgm.keymask(key)
            frame += frames
            if frame in duo.CHECKS:
                visited.append(frame)
        self.assertEqual(frame, 4479)
        self.assertEqual(visited, list(duo.CHECKS))
        self.assertEqual(sum(t[0] for t in duo.BCD * 6), 48)
        self.assertEqual(sum(t[0] for t in duo.ROSTER[:11]), 44)

    def test_png_frame_order_and_crc(self):
        w, h = pgm.SIZE
        frame = bytes([3, 2, 1, 0]) * (w * h)
        encoded = pgm.png(frame)
        self.assertEqual(encoded[:8], b"\x89PNG\r\n\x1a\n")
        i = 8
        chunks = {}
        while i < len(encoded):
            n, tag = unpack(">I4s", encoded[i:i+8])
            data = encoded[i+8:i+8+n]
            self.assertEqual(encoded[i+8+n:i+12+n], pack(">I", crc32(tag + data)))
            chunks[tag] = data
            i += 12 + n
        self.assertEqual(decompress(chunks[b"IDAT"]), (b"\0" + b"\1\2\3" * w) * h)
        with self.assertRaises(ValueError):
            pgm.png(frame[:-4])

    def test_readonly_workram_request(self):
        g = pgm.PGM.__new__(pgm.PGM)
        g._command = lambda op, expected: (op, expected)
        self.assertEqual(g.ram(), (3, 0x20000))
        self.assertEqual(g.screen(), (2, 448 * 224 * 4))
        self.assertEqual(pgm.RAM_BASE + pgm.RAM_SIZE, 0x820000)

    def test_desync_stops_input(self):
        class Mismatch:
            frame = 0
            fps = 60
            region = 0

            def step(self, n, *keys):
                self.frame += n

            def screen(self):
                return b"wrong picture"

        g = Mismatch()
        with self.assertRaisesRegex(RuntimeError, "1856"):
            duo.start(g)
        self.assertEqual(g.frame, 1856)


class LocalFileTests(unittest.TestCase):
    def test_read_by_size_and_crc_only(self):
        with tempfile.TemporaryDirectory() as temp:
            archive = Path(temp) / "demo.zip"
            data = b"test fixture"
            with ZipFile(archive, "w") as zip_file:
                zip_file.writestr("different-name.bin", data)
                zip_file.writestr("ignored.txt", b"ignored")
            manifest = {3: (len(data), crc32(data))}
            self.assertEqual(list(pgm.read_entries(archive, [3], manifest)), [data])
            for bad in ((len(data) + 1, crc32(data)), (len(data), 0)):
                with self.assertRaises(ValueError):
                    list(pgm.read_entries(archive, [3], {3: bad}))
            self.assertEqual(list(Path(temp).iterdir()), [archive])

    def test_reject_unverified_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "src").mkdir()
            with self.assertRaises(ValueError):
                build.build(root, None, verify_only=True)
            with self.assertRaises(ValueError):
                build.build(root, root / "output")
            fake = root / "dummy.7z"
            fake.write_bytes(b"invalid")
            with self.assertRaises(ValueError):
                build.build(root, None, fake, verify_only=True)
        self.assertEqual(build.TREE_SHA256, pgm.TREE_SHA256)

    def test_reject_modified_host(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            exe = base / "kov2pgm.exe"
            exe.write_bytes(b"non-executable fixture")
            metadata = {
                "protocol": "PGM007A",
                "source_sha256": pgm.TREE_SHA256,
                "exe_sha256": hashlib.sha256(exe.read_bytes()).hexdigest(),
            }
            (base / "build.json").write_text(json.dumps(metadata), encoding="ascii")
            self.assertEqual(pgm.verified_binary(exe), exe.resolve())
            exe.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                pgm.verified_binary(exe)


if __name__ == "__main__":
    unittest.main()
