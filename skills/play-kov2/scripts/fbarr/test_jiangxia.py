"""Offline checks for jiangxia.py. No emulator, games, or window needed."""
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

if __package__:
    from . import jiangxia
else:
    import jiangxia


class Cabinet:
    frame = 0
    region = 0
    fps = 60

    def __init__(self):
        self.steps = []

    def step(self, length, *seats):
        self.steps.append((length, *seats))
        self.frame += length

    def ram(self):
        return self.frame

    def screen(self):
        return b""


class JiangxiaTest(unittest.TestCase):
    def test_book_armor_and_water_are_counted_separately(self):
        for items in (jiangxia.DUO[63421][-1], jiangxia.TRIO[71573][-1]):
            self.assertIn("0x0225", items)
            self.assertIn("0x0274", items)
        self.assertNotIn("0x0225", jiangxia.TRIO[71600][-1])
        self.assertIn(jiangxia.WATER, jiangxia.TRIO[71600][-1])
        self.assertNotIn(jiangxia.WATER, jiangxia.TRIO[71628][-1])
        self.assertIn("0x0274", jiangxia.TRIO[71740][-1])

    def test_both_historical_branches_use_the_recorded_three_seat_opening(self):
        for players in (3, 4):
            g = Cabinet()
            with patch.object(jiangxia.party, "start") as opening, patch.object(jiangxia, "_through"), \
                    patch.object(jiangxia, "_run"):
                jiangxia.play(g, players)
            opening.assert_called_once_with(g, 3, legacy=True)

    def test_durations_and_seats(self):
        rows = jiangxia.read_inputs()
        self.assertEqual(sum(r[0] for r in rows["shared"]), 32918 - 5924)
        self.assertEqual(sum(r[0] for r in rows["duo"]), 63940 - 48440)
        self.assertEqual(sum(r[0] for r in rows["trio"]), jiangxia.TRIO_END - 32918)
        self.assertEqual(rows["duo"][0], [4, 128, 128])
        self.assertEqual(rows["vote"][-4:], [[4, 128, 128, 128, 128], [42, 0, 0, 0, 0],
                                              [4, 0, 0, 0, 128], [12, 0, 0, 0, 0]])

    def test_bad_inputs(self):
        for row in ([0, 0, 0], [1, 0, 0, 0], [True, 0, 0], [1, 12, 0],
                    [1, 0, 48], [1, 0, -1], [1, "A", 0], [1, 0, 1024]):
            with self.subTest(row=row), self.assertRaises(ValueError):
                jiangxia._check_rows([row], 2, 1)
        with self.assertRaises(ValueError):
            jiangxia._check_rows([[2, 1, 0]], 2, 1)

    def test_requires_fresh_cabinet(self):
        for attr, value in (("region", 1), ("fps", 59), ("frame", 1), ("closed", True)):
            g = Cabinet()
            setattr(g, attr, value)
            with self.subTest(attr=attr), self.assertRaises(ValueError):
                jiangxia.play(g, 2)
            self.assertFalse(g.steps)

    def test_cuts_input_at_fork(self):
        g = Cabinet()
        jiangxia._through(g, [[9, 16, 32], [8, 32, 16]], 12)
        self.assertEqual(g.steps, [(9, 16, 32), (3, 32, 16)])

    def test_water_is_counted_per_seat(self):
        bag = lambda code, count: {"item_candidates": [{"id": code, "count": count}]}
        players = {2: bag("0x021B", 2), 3: bag("0x021E", 1), 1: bag("0x021B", 1)}
        self.assertEqual(jiangxia._water(players), (1, 2, 0))

    def test_one_frame_drop_invalidates_duo_control(self):
        checks = {9: (0, "end", None, None, ())}

        def read(frame, sprites):
            drops = [{"item_id": jiangxia.WATER}] if frame == 5 else []
            return {"players": {1: {}, 2: {}}, "drops": drops}

        g = Cabinet()
        with (patch.object(jiangxia, "read_ram", read), redirect_stdout(StringIO()),
              self.assertRaisesRegex(RuntimeError, "神龙古水")):
            jiangxia._run(g, [[9, 64, 0]], 2, checks, 4)
        self.assertEqual([r[0] for r in g.steps], [4, 1, 1, 1, 1, 1])


if __name__ == "__main__":
    unittest.main()
