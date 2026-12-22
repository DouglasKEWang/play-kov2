"""Synthetic NSV2 tests. No emulator, game data or writing files."""
import io
from pathlib import Path
import struct
import unittest
from unittest.mock import patch
import zlib

import nebula_probe as probe


def block(tag, content):
    return struct.pack("<4sI", tag, len(content)) + content


def state(records=()):
    ram = bytearray(0x20000)
    for i, row in enumerate(records):
        struct.pack_into("<5H", ram, i * 10, *row)
    blob = b"NSV2" + block(b"PRE ", bytes(0x1260C - 20))
    blob += block(b"RAM ", ram) + block(b"GFX ", bytes(0x10000))
    blob += b"".join(block(f"S{i:03}".encode(), b"") for i in range(9))
    blob += block(b"PAD ", bytes(403619 - len(blob) - 17)) + block(b"END ", b"\0")
    return blob


def compressed(blob):
    return b"NSV2" + zlib.compress(blob)


def report(raw, detailed=False, *, name="KoV2nd10.InP", seats=False):
    with patch.object(Path, "is_file", return_value=True), \
            patch.object(Path, "open", return_value=io.BytesIO(raw)) as handle:
        data = probe.inspect(name, sprites=detailed, seats=seats)
        handle.assert_called_once_with("rb")
        return data


class StateTest(unittest.TestCase):
    def test_movie_start_only(self):
        raw = compressed(state())
        self.assertEqual(report(raw), {"source": "movie_start", "sprite_count": 0})
        self.assertEqual(report(raw + b"more input events" * 65536), report(raw))

    def test_rows_and_end_marker(self):
        active = [(0xFFFF, 0xF200, 0x3A02, 3, 0x8201), (1023, 511, 0xFFFF, 0xFFFF, 0xFFFF)]
        rows = active + [(1, 2, 3, 4, 0x8000)] + active
        result = report(compressed(state(rows)), True)
        self.assertEqual(result["sprites"], [[-1, -512, 16, 1, 26, 1, 131075],
                                            [1023, 511, 1008, 511, 31, 3, 8388607]])
        self.assertEqual(result["sprite_count"], 2)

    def test_256_entry_ceiling(self):
        blob = state([(1, 2, 3, 4, 5)] * 257)
        self.assertEqual(report(compressed(blob))["sprite_count"], 256)

    def test_state_and_seat_boundaries(self):
        items = [(100, 80, 0, 1, 0x842), (200, 120, 0x200, 2, 0xC44)]
        raw = bytearray(state(items))
        origin = 0x1260C
        for seat, idx, score in ((0, 1, 84000), (2, 0, 5400)):
            struct.pack_into("<5H", raw, origin + 0x1574E + seat * 100, *items[idx])
            struct.pack_into("<HH", raw, origin + 0x13DDE + seat * 0x406, *divmod(score, 65536))
        raw[origin + 0x13DD4 + 4] = 2
        raw[origin + 0x13DD4 + 2 * 0x406 + 4] = 1
        # Only current, calibrated HUD glyphs can be decoded.
        for idx, (pos, x, y, shape) in enumerate([
                (0x15CB8, 168, 9, 0x564EDA), (0x15CCC, 168, 205, 0x564EE6),
                (0x115E4, 188, 0, 0x564EFE), (0x11840, 188, 217, 0xFFFFFF)]):
            glyph = struct.pack("<5H", x, y, 0x500 | ((shape >> 16) & 0x7F), shape & 0xFFFF, 0x208)
            raw[origin + pos:origin + pos + 10] = glyph
            copy = origin + (idx + 2) * 10
            raw[copy:copy + 10] = glyph
        struct.pack_into("<HBB", raw, origin + 0x114D4 + 4, 0x22B, 0, 1)
        struct.pack_into("<HBB", raw, origin + 0x114D4 + 28, 0x21B, 0, 2)
        struct.pack_into("<HBB", raw, origin + 0x114D4 + 32, 0x21B, 0, 4)
        struct.pack_into("<HBB", raw, origin + 0x114D4 + 2 * 0x12E, 0x22A, 0, 3)
        # A stale score alone must not be enough to identify a seat.
        struct.pack_into("<HH", raw, origin + 0x13DDE + 0x406, 0, 3900)
        result = report(compressed(raw), name="kov2nd00.STA", seats=True)
        self.assertEqual(result["source"], "saved_state")
        self.assertEqual(result["seat_candidates"], [
            {"score": 84000, "sprite_index": 1, "xywh": [200, 120, 96, 68],
             "lives_with_current": 2, "gauge_full": 0, "hud_item_count": 3, "hud_item_id": None,
             "item_candidates": [{"slot": 2, "id": "0x022B", "count": 1},
                                 {"slot": 8, "id": "0x021B", "count": 2}]}, None,
            {"score": 5400, "sprite_index": 0, "xywh": [100, 80, 64, 66],
             "lives_with_current": 1, "gauge_full": 1, "hud_item_count": None, "hud_item_id": None,
             "item_candidates": [{"slot": 1, "id": "0x022A", "count": 3}]}, None])
        with self.assertRaises(ValueError):
            report(compressed(raw) + b"unexpected", name="kov2nd00.STA")
        # Duplicate a seated entry and a visible descriptor independently.
        struct.pack_into("<5H", raw, origin + 0x1574E + 300, *items[1])
        struct.pack_into("<5H", raw, origin + 20, *items[0])
        self.assertEqual(report(compressed(raw), seats=True)["seat_candidates"], [None] * 4)

    def test_icon_requires_present_matching_count(self):
        actor, icon, count = ((120, 90, 0, 7, 0x842), (186, 8, 0x756, 0x29CA, 0x410),
                              (188, 0, 0x556, 0x4EFE, 0x208))
        raw = bytearray(state([actor, icon, count]))
        origin = 0x1260C
        for pos, record in ((0x1574E, actor), (0x115DA, icon), (0x115E4, count)):
            struct.pack_into("<5H", raw, origin + pos, *record)
        for qty, expected in [(3, "0x022C"), (1, None), (0, None)]:
            struct.pack_into("<HBB", raw, origin + 0x114D4, 0x22C, 0, qty)
            result = report(compressed(raw), seats=True)["seat_candidates"][0]
            self.assertEqual(result["hud_item_id"], expected)
            self.assertEqual(bool(result["item_candidates"]), bool(qty))

    def test_wrong_path(self):
        for name in ("kov2nd.INP", "kov2p20400.INP", "kov2nd00.zip", "kov2nd12.INP.bak"):
            with self.assertRaises(ValueError), patch.object(Path, "open") as handle:
                probe.inspect(name)
            handle.assert_not_called()

    def test_malformed_snapshot(self):
        raw = state()
        for bad in [b"", b"NSV2bad", compressed(raw)[:-1], compressed(raw + bytes(1024 * 1024)),
                    compressed(raw[1:]), compressed(b"NSV1" + raw[4:]),
                    compressed(raw.replace(b"S002", b"S003")),
                    compressed(raw.replace(b"RAM ", b"RAMX")), compressed(raw.replace(b"GFX ", b"GFX2")),
                    compressed(raw.replace(b"END ", b"????")), compressed(raw.replace(b"PAD ", b"\x00PAD")),
                    compressed(raw.replace(b"RAM \x00\x00\x02\x00", b"RAM \xff\xff\xff\xff"))]:
            with self.assertRaises(ValueError):
                report(bad)


if __name__ == "__main__":
    unittest.main()
