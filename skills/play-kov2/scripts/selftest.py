"""Portable tests for the skill. No emulator, stored user data or input devices needed."""
import itertools
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import kov2
import team


class Controls(unittest.TestCase):
    def setUp(self):
        self.pads = {i: kov2.preset(i) for i in kov2.SEATS}

    def test_portable_directories(self):
        with patch.dict(os.environ, {"KOV2_GAME_DIR": "合作 204", "KOV2_CLASSIC_DIR": "Classic"}, clear=True):
            self.assertEqual(kov2.game_directory("204"), Path("合作 204"))
            for rev in ("100", "106"):
                self.assertEqual(kov2.game_directory(rev), Path("Classic"))
            for rev in kov2.ROMS:
                self.assertEqual(kov2.game_directory(rev, "explicit"), Path("explicit"))
                self.assertEqual(kov2.game_directory(rev, Path(".")), Path("."))
        with patch.dict(os.environ, {}, clear=True):
            for rev in kov2.ROMS:
                self.assertEqual(kov2.game_directory(rev), Path("."))

    def test_duo_input(self):
        steps = kov2.team_plan(self.pads, ["1:attack:right", "2:attack:left"], "204")
        self.assertEqual(set(steps[0]["hold"]), {"j", "z"})
        self.assertEqual(steps[-1], {"hold": [], "ms": 0})
        roster = kov2.unlock(self.pads[1], "roster", "cn")
        self.assertEqual([step["ms"] for step in roster], [67] * 11 + [0])
        self.assertEqual([step["hold"] for step in roster[::2]], [["k", ";"]] * 6)

    def test_four_seats(self):
        all_keys = [k for row in self.pads.values() for k in row.values()]
        self.assertEqual(len(set(all_keys)), 40)
        self.assertEqual(kov2.conflicts(self.pads, {}), {})
        self.pads[2]["A"] = "j"
        duplicate = kov2.conflicts(self.pads, {"P4.Macro1": "o"})
        self.assertEqual(set(duplicate["j"]), {"P1.A", "P2.A"})
        self.assertIn("P4.Macro1", duplicate["o"])

    def test_plans(self):
        for seat, face, move in itertools.product(kov2.SEATS, ("left", "right"), kov2.PLANS):
            keys = self.pads[seat]
            steps = kov2.plan(keys, move, face)
            self.assertEqual(steps[-1], {"hold": [], "ms": 0})
            for step in steps[:-1]:
                self.assertTrue(set(step["hold"]) <= set(keys.values()))
                self.assertGreater(step["ms"], 0)
        self.assertEqual(kov2.plan(self.pads[2], "46B", "left")[1]["hold"], ["Left", "x"])
        self.assertEqual(kov2.plan(self.pads[1], "236B", "right")[2]["hold"], ["d", "k"])
        for move, rev in (("236D", "204"), ("236B", "106"), ("82B", "100")):
            with self.assertRaises(ValueError):
                kov2.check_move(move, rev)

    def test_unlock(self):
        one = self.pads[1]
        seq = kov2.unlock(one, "roster", "cn")
        self.assertEqual([s["hold"] for s in seq],
                         [["k", ";"]] + [a for key in "aalld" for a in (["k", ";", key], ["k", ";"])] + [[]])
        for item in kov2.BONUS:
            self.assertEqual([s["hold"] for s in kov2.unlock(one, item, "cn")],
                             [["k", "l", ";"], []] * 6 + [[]])
        for hero in kov2.HEROES:
            for language in kov2.CODES:
                classic = kov2.unlock(one, hero, language)
                self.assertEqual(len(classic), 22)
                self.assertTrue(all(s["hold"][0] == "1" for s in classic[:-1]))
                self.assertEqual(classic[-1]["hold"], [])

    def test_separate_release(self):
        tracks = {i: kov2.plan(self.pads[i], action, "right") for i, action in
                  enumerate(("236A", "guard", "up", "66A"), 1)}
        merged = kov2.simultaneous(tracks)
        self.assertEqual(max(len(x["hold"]) for x in merged), 6)
        self.assertEqual(sum(x["ms"] for x in merged), 230)

        def by_time(seq):
            return [set(x["hold"]) for x in seq for _ in range(x["ms"])]

        frames = [by_time(s) for s in tracks.values()]
        expected = [set.union(*f) for f in itertools.zip_longest(*frames, fillvalue=set())]
        self.assertEqual(by_time(merged), expected)
        self.assertEqual(merged[-1], {"hold": [], "ms": 0})


class Routes(unittest.TestCase):
    def test_priorities(self):
        roster = ["孔明", "血赵云", "黄忠", "关羽"]
        for goals, room in ((["天火双煞弓", "凤翔烈阳刀"], "right"),
                            (["凤翔烈阳刀", "天火双煞弓"], "left")):
            r = team.recommend(roster, goals)
            self.assertEqual(r["selections"]["fifth"], room)
            self.assertEqual([x["goal"] for x in r["missed"]], goals[1:])
            self.assertIn(goals[0], r["missed"][0]["give_up"])
            self.assertTrue({"红缨梨花枪", "五火神焰扇", goals[0]} <= {j["item"] for j in r["jobs"]})
        for goals, branch in ((["曹仁", "祝融神火弓"], "dam"), (["祝融神火弓", "曹仁"], "forest")):
            r = team.recommend(roster, goals)
            self.assertEqual(r["selections"]["white"], branch)
            self.assertEqual([x["goal"] for x in r["missed"]], goals[1:])

    def test_turtle(self):
        for a, b in itertools.permutations(["天罡劈水扇", "吴钩"]):
            r = team.recommend(["智孔明", "隐庞统"], [a, b])
            self.assertEqual(r["selections"]["fifth"], "front")
            self.assertFalse(r["missed"])
            jobs = [j for j in r["jobs"] if j["chapter"] == 5]
            self.assertEqual([j["item"] for j in jobs], [a, b])
            self.assertIn("追加箱", jobs[1]["action"])

    def test_issues(self):
        for names, goals in (([], []), (["孔明"], ["吴钩"]), (["黄忠"], ["未知"]), (["曹操"], []),
                             (["张飞"] * 5, []), (["孔明"], ["巫羽", "巫羽"])):
            with self.assertRaises(ValueError):
                team.recommend(names, goals)
        with self.assertRaises(ValueError):
            team.recommend(["张飞"], side="wu", fifth="left")
        with self.assertRaises(ValueError):
            team.recommend(["孔明", "张飞"], ["方天画戟"], halberd_seat=1)
        for name, lost, goal in (("黄忠", "徐晃", "天火双煞弓"), ("关羽", "燃烧弹", "凤翔烈阳刀"),
                                 ("孔明", "芸香", "天罡劈水扇"), ("赵云", "古水", "真·方天画戟"),
                                 ("张飞", "选人密码", "虎符")):
            self.assertEqual(team.recommend([name], [goal], [lost])["missed"][0]["goal"], goal)

    def test_all_targets(self):
        for item, heroes in team.OWNER.items():
            for hero in heroes:
                r = team.recommend([hero], [item])
                self.assertEqual(r["missed"], [], (hero, item))
                self.assertIn(item, [j["item"] for j in r["jobs"]])
        for ending in ("吕布令", "真吕布"):
            r = team.recommend(["血赵云", "张飞"], ["方天画戟", ending])
            self.assertEqual(r["selections"]["fifth"], "back")
            staff = next(j for j in r["jobs"] if j["item"] == "方天画戟")
            self.assertEqual(staff["seat"], 2)
            self.assertFalse(r["missed"])

    def test_all_rosters(self):
        count = 0
        for size in range(1, 5):
            for roster in itertools.combinations(team.BASE, size):
                r = team.recommend(roster)
                items = {j["item"] for j in r["jobs"]}
                self.assertEqual(len(items), len(r["jobs"]))
                self.assertFalse({"天火双煞弓", "凤翔烈阳刀"} <= items)
                self.assertFalse({"倚天剑", "玄铁鸳鸯简"} <= items)
                self.assertFalse({"巫羽", "天罡劈水扇"} <= items)
                self.assertFalse(r["sends_input"])
                for job in r["jobs"]:
                    who = roster[job["seat"] - 1]
                    self.assertIn(team.BASE[who], team.OWNER[job["item"]])
                count += 1
        self.assertEqual(count, 4047)


if __name__ == "__main__":
    unittest.main(verbosity=2)
