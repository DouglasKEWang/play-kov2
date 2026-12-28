"""Synthetic BGRX layouts. Substitute header signatures and a tiny test alphabet.

The real mask sampler, digit spacing, byte order, page selection and score
accounting run unchanged. These tests do not validate the game's artwork.
"""

import unittest
from unittest.mock import patch
from zlib import crc32

if __package__:
    from . import arena_award as award, arena_points
else:
    import arena_award as award
    import arena_points


SIZE = 448 * 224 * 4
# Each synthetic glyph contains one gold pixel at the column of its value.
ALPHABET = {crc32(bytes(int(k == digit) for k in range(120))): digit for digit in range(10)}
TITLE = {(140, 0, 168, 35): 0x793416D0}
PERSONAL = {**TITLE, (16, 136, 80, 14): 0xDBC55A20, (16, 160, 80, 14): 0xF87679A9}
BONUS = {(136, 8, 80, 14): 0x13BD7E78, (136, 48, 80, 14): 0x79F9488F}


def paint(data, x, y, rgb):
    i = (448 * y + x) * 4
    data[i : i + 4] = (0x77000000 | rgb).to_bytes(4, "little")


def number(data, right, top, step, text):
    for i, digit in enumerate(reversed(text)):
        if digit != " ":
            paint(data, right - step * i + 1 + int(digit), top + 2, 0xFFEF42)


def card(value, combo, *, personal=False):
    frame = bytearray(SIZE)
    if personal:
        paint(frame, 165, 4, 0xF7E7B5)
        paint(frame, 212, 13, 0xDEB584)
        number(frame, 254, 136, 14, value)
        number(frame, 254, 160, 14, combo)
    else:
        paint(frame, 138, 8, 0xADADFF)
        paint(frame, 139, 48, 0xA5A5F7)
        number(frame, 204, 25, 12, value)
        number(frame, 204, 65, 12, combo)
    return frame


def read(frame, headers):
    sample = award._mask

    def mask(pixels, x, y, width, height, colors):
        key = (x, y, width, height)
        if key in headers:
            return headers[key]
        return sample(pixels, x, y, width, height, colors)

    with patch.object(award, "_mask", mask), patch.object(award, "_DIGITS", ALPHABET):
        return award.observe(frame)


class TestArenaAward(unittest.TestCase):
    def test_invalid_or_incomplete_native_frame(self):
        for frame in (None, b"", bytes(SIZE), bytes(SIZE - 1), memoryview(bytes(2 * SIZE))[::2]):
            self.assertIsNone(award.observe(frame))
        frame = card("12345", "9")
        self.assertIsNone(award.observe(frame))
        paint(frame, 138, 8, 0)
        self.assertIsNone(read(frame, BONUS))

    def test_score_and_personal_fields_are_distinct(self):
        raw = card("125400", "17")
        expected = dict(kind="bonus", bonus=125400, combo=17)
        self.assertEqual(read(bytes(raw), BONUS), expected)
        raw[3::4] = bytes(448 * 224)
        self.assertEqual(read(memoryview(raw), BONUS), expected)
        personal = card("3125400", "28", personal=True)
        self.assertEqual(read(personal, PERSONAL), dict(kind="personal", total=3125400, combo=28))

    def test_incomplete_digits_or_invalid_alignment(self):
        for value in ("1 2", "001", " ", "10 "):
            self.assertIsNone(read(card(value, "8"), BONUS))
        raw = card("123", "5")
        paint(raw, 205, 27, 0xFFEF42)
        self.assertIsNone(read(raw, BONUS))
        self.assertEqual(read(card("0", "0"), BONUS), dict(kind="bonus", bonus=0, combo=0))

    def test_ranking_requires_five_complete_descending_values(self):
        headers = {**TITLE, (18, 36, 39, 30): 0xCC1D4A99}
        for scores, valid in (([90, 81, 72, 65, 50], True), ([90, 50, 60, 40, 30], False), ([9, 8], False)):
            raw = card("", "", personal=True)
            for i, value in enumerate(scores):
                number(raw, 382, 46 + 32 * i, 14, str(value))
            cue = read(raw, headers)
            if valid:
                self.assertEqual(cue, dict(kind="ranking", first_rank=6, scores=scores))
            else:
                self.assertIsNone(cue)

    def test_post_fight_points_are_not_part_of_the_bonus(self):
        points = arena_points.Points()
        points.begin(1)
        points.observe(1, 11000, down=True)
        points.observe(2, 16000, down=True)
        bonus = read(card("3500", "3"), BONUS)
        for f in (3, 6):
            points.observe(f, 19500, sampled=True, down=True, screen=bonus)
        self.assertEqual(
            (points.latest.on_clear, points.latest.before, points.latest.credited), (11000, 16000, 19500)
        )
        self.assertFalse(points.confirmed)
        result = read(card("19500", "3", personal=True), PERSONAL)
        points.observe(9, None, sampled=True, down=True, screen=result)
        self.assertTrue(points.confirmed)


if __name__ == "__main__":
    unittest.main()
