"""Synthetic fixtures only. No game files, private captures or executable needed."""
import hashlib
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile
from zlib import crc32

if __package__:
    from . import defense as df, gear_archive as arc, kov2_state as state, weapon_data as wd
else:
    import defense as df
    import gear_archive as arc
    import kov2_state as state
    import weapon_data as wd


def synthetic():
    data = bytearray(0x120000)
    for key, (_, value, _) in wd.CATALOG.items():
        data[0x1162AC + key] = value
    for key, row in df.CATALOG.items():
        i = 0x115DB6 + 4 * key
        data[i:i+3] = bytes(row[1:4])
    for key, foe in df.FOES.items():
        for hero, name in df.ROLES.items():
            data[0x111CD2 + 100 * key + hero] = df.reference()["incoming"][foe][name]
    for k in set(df.ROLES) | set(df.FOES):
        i = 0x11605B + 6 * k
        data[i:i+6] = bytes((k, 10, 11, 12, 13, 14))
    data[::2], data[1::2] = data[1::2], data[::2]
    return bytes(data)


def label(title, percent, x=251, y=144):
    second = f"{percent:+d} %"
    return [[x + dx + j*8, y + i*8, 16, 8, 4, 0, 0x55FE41 + ord(c)*12]
            for i, (dx, line) in enumerate(((0, title), ((len(second)-3)*4, second)))
            for j, c in enumerate(line)]


class Archive(unittest.TestCase):
    def test_fixed_measurements_and_no_files_extracted(self):
        fixture = synthetic()
        with tempfile.TemporaryDirectory() as folder, patch.multiple(
                arc, LENGTH=len(fixture), CHECKSUM=crc32(fixture),
                SHA256=hashlib.sha256(fixture).hexdigest()):
            path = Path(folder) / "sample.zip"
            with ZipFile(path, "w") as z:
                z.writestr("measured.dat", fixture)
                z.writestr("ignore.note", b"note")
            before = path.read_bytes()
            r = arc.read(path)
            self.assertEqual(r["weapons"], wd.reference())
            self.assertEqual(r["armor"], df.reference()["armor"])
            self.assertEqual(r["incoming"], df.reference()["incoming"])
            self.assertEqual(list(r["hero_elements"]["血赵云"].values()), [13, 10, 11, 13])
            self.assertEqual(list(r["foe_elements"]["真吕布"].values()), [46, 10, 11, 13])
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(list(Path(folder).iterdir()), [path])
            with patch.object(arc, "SHA256", "0" * 64), self.assertRaises(ValueError):
                arc.read(path)
            with ZipFile(path, "a") as z:
                z.writestr("other.dat", fixture)
            with self.assertRaises(ValueError):
                arc.read(path)
        with self.assertRaises(OSError):
            arc.read(path)

    def test_signed_panel_and_three_digit_value(self):
        self.assertEqual([wd.power_percent(x) for x in [52, 64, 71, 73, 76, 77, 82, 91, 93, 128]],
                         [-18, 0, 10, 14, 18, 20, 28, 42, 45, 100])
        for bad in (True, None, 0, -1, 256, "64"):
            with self.assertRaises(ValueError):
                wd.power_percent(bad)
        self.assertEqual(wd.power_text(52), "POWER -18%")
        self.assertEqual(wd.power_text(64), "基准 0%")
        self.assertEqual(wd.power_text(128), "POWER +100%")
        armor = {x["name"]: x["defense_percent"] for x in df.reference()["armor"]}
        self.assertEqual([armor[k] for k in ("蛮王藤甲", "青铜甲", "风神袍", "黄袍")],
                         [20, 10, 7, 4])

    def test_real_queue_layout_two_players_two_kinds(self):
        rows = label("POWER", 25, 190, 125) + label("POWER", -18)
        self.assertEqual([r["percent"] for r in state._gear_labels(rows)], [25, -18])
        rows = label("DEFENSE", 9, 257, 149) + label("POWER", 50, 194, 179)
        ram = bytearray(0x20000)
        for i, (x, y, w, h, p, _, k) in enumerate(rows):
            struct.pack_into(">5H", ram, 10*i, x, y, p << 8 | k >> 16, k & 0xffff, w//16 << 9 | h)
        self.assertEqual(state.read_ram(ram)["gear_labels"], [
            dict(kind="DEFENSE", percent=9, xy=[257, 149]),
            dict(kind="POWER", percent=50, xy=[194, 179])])
        duplicate = label("POWER", 12) + label("POWER", 12, 190, 125)
        self.assertEqual(len(state._gear_labels(duplicate)), 2)
        self.assertEqual(state._gear_labels(label("POWER", 100))[0]["percent"], 100)

    def test_reject_missing_sign_digits_wrong_spacing_and_stale_tail(self):
        for i, column in [(0, 6), (1, 0), (5, 0), (6, 1), (7, 6), (8, 4), (9, 5)]:
            rows = label("POWER", -18)
            rows[i][column] += 1
            self.assertFalse(state._gear_labels(rows))
        for rows in (label("POWER", 100)[:-1], label("POWER", 0), label("DEFENSE", -18),
                     label("POWER", 101), label("POWER", 12, 460, 120)):
            self.assertFalse(state._gear_labels(rows))
        rows = label("POWER", -18)
        del rows[5]
        self.assertFalse(state._gear_labels(rows + label("POWER", 20)[:-1]))

    def test_palette_distinguishes_yellow_robe_and_zhang_lu(self):
        self.assertEqual(state.BAG_DROPS[5, 0x5E02DF, 48, 19], "0x027B")
        self.assertEqual(state.BAG_DROPS[7, 0x5E02DF, 48, 19], "0x0275")
        self.assertEqual(state.BAG_DROPS[7, 0x5E19BB, 48, 14], "0x0276")


if __name__ == "__main__":
    unittest.main()
