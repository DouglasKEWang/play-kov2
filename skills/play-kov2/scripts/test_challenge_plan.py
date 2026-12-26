"""Separate per-player gauge requests from the team supply plan and actual receipts."""
import io
import json
import unittest
from contextlib import redirect_stdout

if __package__:
    from .challenge_plan import SINGLE, main, prepare
else:
    from challenge_plan import SINGLE, main, prepare


class Plan(unittest.TestCase):
    def test_all_twenty_solo_boss_examples_are_forecasts_only(self):
        self.assertEqual(len(SINGLE), 20)
        self.assertEqual([list(SINGLE.values()).count(n) for n in range(3)], [4, 8, 8])
        for boss, bottles in SINGLE.items():
            battle, result = prepare([boss], [5, 5], [(2, 2), (1, 1)])
            self.assertEqual(result["sample_bottles"], bottles)
            self.assertEqual(result["team_limit"], 5*bottles)
            self.assertEqual(battle.report()["bottles_picked"], 0)
            self.assertEqual(battle.report()["margin"], 0)

    def test_missed_pickup_is_a_loss(self):
        battle, result = prepare(["曹仁"], [4, 5], [(1, 1), (2, 1)], spent=[1, 3])
        self.assertEqual(result["allowed"], {1: 1})
        battle.spend(1, 1)
        self.assertEqual(battle.report()["margin"], -5)
        with self.assertRaises(ValueError):
            battle.carry(1, 1)

    def test_party_and_capacity_matter(self):
        battle, result = prepare(["曹仁", "张辽"], [4, 5, 3, 2], [(3, 2), (4, 1)],
                                 spent=[2, 1, 1, 0], capacity=[0, 0, 0, 1])
        self.assertEqual(result["sample_bottles"], 4)
        self.assertEqual(result["team_limit"], 5)
        self.assertEqual(result["allowed"], {4: 1})
        self.assertEqual(battle.report()["margin"], -4)
        _, plan = prepare(["夏侯惇", "程昱"], [5]*3, [(1, 1), (2, 1), (3, 1)])
        self.assertEqual(plan["sample_bottles"], 0)
        self.assertEqual(plan["allowed"], {1: 1})

    def test_take_the_conservative_three_player_result(self):
        _, sun = prepare(["孙权"], [2], [(1, 1)])
        self.assertEqual(sun["sample_bottles"], 0)
        self.assertEqual(sun["allowed"], {})
        _, two = prepare(["曹仁", "张辽"], [3, 5], [(2, 1)], spent=[3, 1])
        self.assertEqual(two["team_limit"], 10)
        _, result = prepare(["张辽", "曹仁"], [3]*3, [(3, 2)], spent=[5, 5, 4])
        self.assertEqual(result["sample_bottles"], 3)
        self.assertEqual(result["allowed"], {})
        for n in (2, 3, 4):
            _, result = prepare(["夏侯惇", "徐晃"], [5]*n, [])
            self.assertEqual(result["team_limit"], 10)

    def test_one_player_double_boss_uses_receipts_from_the_pair(self):
        for pair, jars in [(["孙权", "步战孟优"], 2), (["张辽", "张郃"], 2),
                           (["曹操", "曹仁"], 3), (["徐晃", "夏侯惇"], 2), (["牛金", "孟获"], 2)]:
            ledger, plan = prepare(pair, [5], [(1, 1)], capacity=[1])
            self.assertEqual(plan["sample_bottles"], jars)
            self.assertEqual(plan["planned_bottles"], 1)
            self.assertEqual(ledger.report()["bottles_picked"], 0)

    def test_no_extrapolation_from_two_player_drills(self):
        _, plan = prepare(["吕蒙", "牛金"], [3], [(1, 1)])
        self.assertIsNone(plan["sample_bottles"])
        self.assertEqual(plan["two_player_reference"], 3)
        self.assertEqual(plan["allowed"], {})
        battle, plan = prepare(["吕蒙", "牛金"], [3], [(1, 1)], expected=1)
        self.assertEqual(plan["allowed"], {1: 1})
        self.assertEqual(battle.report()["covered_bars"], 0)

    def test_exempt_encounter_still_checks_personal_meter(self):
        _, plan = prepare(["普通吕布", "骑象孟优"], [1, 3], [(1, 2), (2, 3)])
        self.assertIsNone(plan["team_limit"])
        self.assertEqual(plan["allowed"], {2: 3})

    def test_cli_and_validation(self):
        out = io.StringIO()
        with redirect_stdout(out):
            main(["--boss", "张郃", "--gauges", "5", "3", "--spent", "2", "2",
                  "--ask", "2:1", "1:1"])
        self.assertEqual(json.loads(out.getvalue())["allowed"], {"2": 1})
        for kw in (dict(capacity=[1]), dict(expected=-1), dict(spent=[2]), dict(spent=[2, -1])):
            with self.assertRaises(ValueError):
                prepare(["曹仁"], [1, 1], [], **kw)
        for names, stock in ((["曹仁"]*2, [1]), (["木人"], [4]), (["黄盖"], [1, 2, 3]),
                             (["甘宁"], [6]), ([], [5]), (["曹仁"], [True])):
            with self.assertRaises(ValueError):
                prepare(names, stock, [])


if __name__ == "__main__":
    unittest.main()
