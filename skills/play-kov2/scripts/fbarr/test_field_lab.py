"""Offline boundaries for the N-route weapon comparisons."""
import unittest
from unittest.mock import Mock, patch

if __package__:
    from . import field_lab as lab, pgm
else:
    import field_lab as lab
    import pgm


class FieldTest(unittest.TestCase):
    def test_segment_never_repeats_preceding_hold(self):
        rows = [(4, 1, 2), (8, 4, 8), (3, 16, 32)]
        self.assertEqual(lab.span(rows, 100, 103, 113), [(1, 1, 2), (8, 4, 8), (1, 16, 32)])
        self.assertEqual(lab.span(rows, 100, 104, 112), [rows[1]])
        self.assertEqual(lab.span(rows, 100, 104, 104), [])
        for first, stop in ((99, 110), (113, 112), (102, 116)):
            with self.assertRaises(ValueError):
                lab.span(rows, 100, first, stop)

    def test_gate_uses_only_the_continuing_seat(self):
        for seat, bag in ((1, 105457), (2, 105463)):
            rows = list(lab.seated(seat, lab.GATE[seat]))
            self.assertEqual(102184 + 2400 + sum(n for n, _, _ in rows[:-6]), bag)
            self.assertEqual(sum(n for n, _, _ in rows[-6:]), 56)
            self.assertTrue(all(pgm.keymask(r[3-seat]) == 0 for r in rows))
            self.assertEqual([pgm.keymask(r[seat]) for r in rows].count(pgm.COIN), 1)
            self.assertNotIn(pgm.D, [pgm.keymask(r[seat]) for r in rows])

    def test_label_without_expected_bag_does_not_count(self):
        p = {"item_candidates": [{"slot": 6, "id": "0x0245"}]}
        sample = {"players": {1: p}, "gear_labels": [{"kind": "POWER", "percent": 12}]}
        with patch.object(lab, "read_ram", return_value=sample):
            g = Mock(frame=105457)
            self.assertEqual(lab.pickup(g, 1, 0x45, 6)["power_percent"], 12)
            for seat, slot in ((2, 6), (1, 7)):
                with self.assertRaises(RuntimeError):
                    lab.pickup(g, seat, 0x45, slot)
            for wrong in ([], [{"kind": "DEFENSE", "percent": 12}], [{"kind": "POWER", "percent": 10}]):
                sample["gear_labels"] = wrong
                with self.assertRaises(RuntimeError):
                    lab.pickup(g, 1, 0x45, 6)

    def test_one_key_two_impacts_one_enemy(self):
        g = Mock(frame=20)
        g.step.side_effect = lambda *_: setattr(g, "frame", g.frame + 1)
        g.combat.side_effect = [{28: {"hp": hp, "role": 59}, 29: {"hp": 2*i, "role": 59}}
                                for i, hp in enumerate((55, 37, 37, 19, 19))]
        r = lab.taps(g, 2, 28, 55, (0,), 4, [19], first=1)
        self.assertEqual(r["samples"], [dict(taps=1, events=[[21, 18], [23, 18]], remaining=19)])
        self.assertTrue(all(c.args == (1, 0, pgm.A) for c in g.step.call_args_list))
        g.combat.side_effect = [{28: {"hp": 55, "role": 59}}, {28: {"hp": 37, "role": 60}}]
        with self.assertRaisesRegex(RuntimeError, "身份"):
            lab.taps(g, 2, 28, 55, (0,), 1, [37], first=1)

    def test_bow_skills_use_actual_meter_and_restart(self):
        g = Mock(frame=105652)
        init = dict(gauge_full=2, gauge_pixels=5)
        spend = dict(gauge_full=1, gauge_pixels=5)
        with patch.object(lab, "held", return_value=init), patch.object(lab, "player") as observe:
            observe.side_effect = [init] + [spend]*4
            result = lab.skills(g, 2, 12, 0x45, (2, 5))
            self.assertEqual(result["before"], 133)
            self.assertEqual(result["after"], {"236": 133, "46": 69, "28": 69, "82": 69, "41236": 69})
            self.assertEqual(g.load.call_count, 6)
            self.assertTrue(all(len(c.args) == 1 or c.args[1] == 0 for c in g.step.call_args_list))
            observe.side_effect = [spend]
            with self.assertRaisesRegex(RuntimeError, "236B"):
                lab.skills(g, 2, 12, 0x45, (2, 5))
