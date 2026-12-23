"""Tests of the fixed combat records without a ROM, emulator or save."""
from struct import pack
import unittest
from unittest.mock import Mock

if __package__:
    from . import elements, pgm
else:
    import elements
    import pgm


def packet(first=(255, 0, 0, 0, 0, 0, 0)):
    empty = (255, 0, 0, 0, 0, 0, 0)
    return pack("<84I", *first, *(empty * 7), 5, 29, 84, 84, 85, 80, 68,
                *(empty * 2), 0, 255, 0, 0, 10, 20, 30)


class FixedCombat(unittest.TestCase):
    def test_row_layout(self):
        fake = Mock()
        fake._command.return_value = packet((41, 41, 231, 72, 66, 64, 72))
        rows = pgm.PGM.combat(fake)
        fake._command.assert_called_once_with(20, expected=336)
        self.assertEqual(list(rows), [28, 36, 39])
        self.assertEqual(rows[36], dict(role=5, form=29, hp=84,
                                       ice64=84, fire64=85, lightning64=80, blast64=68))
        self.assertEqual(rows[39]["role"], 0)
        self.assertIsNone(rows[39]["form"])
        self.assertEqual(rows[39]["hp"], 0)
        self.assertEqual(elements.compare(rows[39]), (0, 10, 20, 30))
        self.assertEqual(elements.compare(rows[28], 51), (57, 52, 51, 57))

    def test_bad_fields(self):
        for col, invalid in enumerate([100, 101, 65536, 256, 257, 258, 259]):
            row = [29, 29, 288, 64, 64, 88, 64]
            row[col] = invalid
            with self.subTest(field=col), self.assertRaises(ValueError):
                pgm._combat_rows(packet(row))

    def test_upgrade_message_for_old_host_only(self):
        fake = Mock()
        for code, expected in ((99, "build.py"), (1, "code 1")):
            fake._command.side_effect = RuntimeError(f"kov2pgm command failed with code {code}")
            with self.assertRaisesRegex(RuntimeError, expected):
                pgm.PGM.combat(fake)

    def test_damage_components(self):
        self.assertEqual(elements.scaled(29, 88), 39)
        self.assertEqual(elements.scaled(16, 32), 8)
        self.assertEqual(elements.scaled(51, 72), 57)
        self.assertEqual(elements.scaled(64, 255), 255)
        self.assertEqual(elements.scaled(8, 255), 31)
        self.assertEqual(elements.scaled(0, 72), 0)
        self.assertNotEqual(2 * elements.scaled(1, 32), elements.scaled(2, 32))
        for b, f in ((-1, 0), (1, -1), (1, 256), (True, 64), (5, False), (5, 0.5)):
            with self.assertRaises(ValueError):
                elements.scaled(b, f)

    def test_resuming_within_input(self):
        class Core:
            frame = 0

            def __init__(self):
                self.stream = []

            def step(self, frames, a, b):
                self.frame += frames
                self.stream.extend([(a, b)] * frames)

        g = Core()
        rows = [(5, 16, 32), (3, 64, 0), (12, 0, 128)]
        for stop in (1, 3, 5, 8, 11, 19):
            elements._advance(g, rows, stop)
            self.assertEqual(g.frame, stop)
        self.assertEqual(g.stream, [(16, 32)] * 5 + [(64, 0)] * 3 + [(0, 128)] * 11)
        with self.assertRaises(RuntimeError):
            elements._advance(g, rows, 21)


if __name__ == "__main__":
    unittest.main()
