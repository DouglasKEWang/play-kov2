"""Confirm selection behavior independently of game ROMs and device bindings."""
import contextlib
import io
import json
import unittest
from unittest.mock import Mock, patch

import selection_check as check
from fbarr import selection


class Roster:
    def __init__(self):
        self.frame = 0
        self.keys = []

    def step(self, n, *keys):
        self.keys.append(keys)
        self.frame += n


class Selection(unittest.TestCase):
    def test_all_seats_use_three_separate_codes_unless_easy(self):
        for players in range(1, 5):
            self.assertEqual(selection.sequence(players, mode="E"), ())
            for mode in ("N", "R", "C"):
                groups = selection.groups(players, mode=mode)
                self.assertEqual(len(groups), 3)
                for moves, code in groups:
                    self.assertFalse(any("a" in row[1:] for row in moves))
                    self.assertEqual(code, ((code[0][0], "b+c+d"), (code[0][0],))*6)
                middle = [row[1] for row in groups[1][0] if len(row) > 1]
                self.assertEqual(middle, ["up", "left"] if players == 4 else ["left", "up"])
        for players in (0, 5, True, 1.0):
            with self.assertRaises(ValueError):
                selection.groups(players)
        with self.assertRaises(ValueError):
            selection.groups(2, mode="unknown")

    def test_each_mark_is_independent_and_must_persist(self):
        ram = bytearray(0x14000)
        for count in (0, 4, True):
            with self.assertRaises(ValueError):
                selection.verify(1, ram, count)
        for i, address in enumerate((0x139F0, 0x139EE, 0x139EC), 1):
            with self.assertRaises(RuntimeError):
                selection.verify(100, ram, i)
            ram[address+1] = 255
            selection.verify(100, ram, i)
        ram[0x139EF] = 0
        with self.assertRaises(RuntimeError):
            selection.verify(200, ram)

    def test_only_the_single_selection_digit_counts(self):
        nine = (204, 105, 32, 24, 7, 0, 0x680461)
        other = (204, 106, *nine[2:])
        self.assertEqual(selection.timer([(204, 25, *nine[2:])]), 9)
        self.assertIsNone(selection.timer([nine, (204, 25, *nine[2:])]))
        self.assertEqual(selection.timer([nine, other]), 9)
        self.assertEqual(selection.timer([(*nine[:-1], 0x6803F9)]), 7)
        for rows in ([], [other], [nine, nine], [(*nine[:-1], 0x680460)]):
            self.assertIsNone(selection.timer(rows))

    def test_waits_for_a_fresh_reset_including_display_lag(self):
        g = Roster()
        with patch.object(check, "digit", side_effect=[9, 8, 7] + [7]*8 + [9]):
            row = check.measure(g, 1)
        self.assertEqual(row, dict(cursor="莽张飞", item="虎符", before=7,
                                   start=8, after=9, end=88, reset=True))
        self.assertEqual(g.keys.count(("b+c+d",)), 6)
        self.assertEqual(g.keys[-1], ())

    def test_stale_nine_and_missing_digit_do_not_pass(self):
        for value in (9, 2):
            g = Roster()
            with patch.object(check, "digit", return_value=value), self.assertRaises(RuntimeError):
                check.measure(g, 0)
            self.assertFalse(any(g.keys))
        with patch.object(check.kov2_state, "read_ram", return_value={"sprites": []}):
            with self.assertRaises(RuntimeError):
                check.digit(Mock())

    def test_negative_control_times_out_without_substituting_zhangfei(self):
        g = Roster()
        with patch.object(check, "enter"), patch.object(check, "digit", return_value=6):
            easy = check.probe(g, 1, "E")
            normal = check.probe(g, 1, "N")
        self.assertTrue(easy["matches_expected"])
        self.assertFalse(normal["matches_expected"])
        self.assertEqual([c["cursor"] for c in easy["checks"]], ["普通庞统", "普通马超"])
        self.assertEqual(easy["unavailable"], ["莽张飞"])
        self.assertFalse(any("a" in keys for keys in g.keys))

    def test_no_emulator_until_explicit_run(self):
        output = io.StringIO()
        with patch.object(check.play, "paths", return_value=("dir", "exe")), \
                patch.object(check.pgm, "PGM") as native, contextlib.redirect_stdout(output):
            self.assertEqual(check.main([]), 0)
            native.assert_not_called()
        self.assertEqual(json.loads(output.getvalue()), {"run": False, "results": []})
