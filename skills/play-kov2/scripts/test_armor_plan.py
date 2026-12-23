"""Offline lineup and custody checks. Never launch a game or alter inventories."""
from collections import Counter
import unittest

import armor_plan
import equipment
import team


class ArmorChoice(unittest.TestCase):
    def plan(self, who, floor="", gear=None, **kw):
        who = who.split()
        seats = kw.get("seats", range(1, len(who)+1))
        worn = gear.split() if gear is not None else [f"{s}:初始:无甲" for s in seats]
        result = team.recommend(who, ground=floor.split(), gear=worn, **kw)
        kit = result["equipment"]
        # A legal pickup requires a real copy on the floor at that step.
        if kit["armor_ready"]:
            stock = Counter(i for i in kit["floor"] if i in equipment.ARMOR)
            now = {r["seat"]: r["armor"] for r in kit["roster"]}
            for m in kit["armor_moves"]:
                s = m["seat"]
                self.assertEqual(now[s], m["release"] or "无甲")
                if m.get("drop_only"):
                    self.assertTrue(kw["handoff"])
                    self.assertIsNone(m["take"])
                else:
                    self.assertGreater(stock[m["take"]], 0)
                    stock[m["take"]] -= 1
                if m["release"]:
                    stock[m["release"]] += 1
                now[s] = m["take"] or "无甲"
            self.assertEqual(Counter(kit["remaining_armor"]), +stock)
            self.assertEqual(now, {r["seat"]: r["planned_armor"] for r in kit["roster"]})
        return kit

    def final(self, *args, **kw):
        return [r["planned_armor"] for r in self.plan(*args, **kw)["roster"]]

    def test_all_characters_and_coefficients(self):
        self.assertEqual(set(team.BASE), set(armor_plan.HEROES))
        for hero in team.BASE:
            r = self.plan(hero, "秦皇宝甲 蛮王藤甲", against="真吕布")["roster"][0]
            self.assertEqual(r["incoming64"], armor_plan.defense.BASE[hero])
            self.assertEqual(r["planned_factor64"], 51)
        p = self.plan("张飞 莽张飞 孙权 霸孙权", against="孙权", threat="雷")
        self.assertEqual([r["incoming64"] for r in p["roster"]], [64, 66, 48, 44])
        self.assertEqual([r["element64"] for r in p["roster"]], [88, 88, 90, 90])

    def test_same_drop_changes_hands(self):
        duo, ground = "孔明 血赵云", "蛮王藤甲 秦皇宝甲"
        self.assertEqual(self.final(duo, ground, against="吕布"), ["蛮王藤甲", "秦皇宝甲"])
        for kw in (dict(needs=["2:前排"]), dict(hp=["1:95", "2:32"])):
            self.assertEqual(self.final(duo, ground, against="吕布", **kw), ["秦皇宝甲", "蛮王藤甲"])

    def test_fire_before_grade(self):
        p = self.plan("孔明 血赵云", "张鲁战袍 锁子甲", "1:长剑:蛮王藤甲 2:长枪:无甲",
                      against="黄盖", threat="火", hp=["1:19", "2:93"])
        self.assertEqual([r["planned_armor"] for r in p["roster"]], ["张鲁战袍", "锁子甲"])
        self.assertEqual(p["remaining_armor"], ["蛮王藤甲"])
        self.assertEqual(p["armor_profile"]["coverage"], "防火")
        self.assertIn("来袭系数 76", "\n".join(equipment.describe(p)))
        self.assertEqual(self.final("孔明", "明光铠 霸王战甲", threat="火"), ["霸王战甲"])

    def test_different_attacks_same_opponent(self):
        floor = "张鲁战袍 蛮王藤甲 鹤羽宝衣"
        for threat, want in [("火", "张鲁战袍"), ("爆", "鹤羽宝衣"), ("普通", "蛮王藤甲")]:
            self.assertEqual(self.final("血赵云", floor, against="沙摩柯", threat=threat), [want])

    def test_same_team_multiple_tasks(self):
        p = self.plan("孔明 血赵云 张飞 黄忠", "张鲁战袍 鹤羽宝衣 踏云天衣 天师道袍",
                      goals=["丈八蛇矛"], needs=["1:防火", "2:防晕", "4:防偷"], threat="雷")
        self.assertEqual([r["planned_armor"] for r in p["roster"]],
                         ["张鲁战袍", "鹤羽宝衣", "踏云天衣", "天师道袍"])
        self.assertIn("跳跃", p["roster"][2]["needs"])
        self.assertIn("1P", p["armor_profile"]["flags"][0])

    def test_after_getting_the_spear(self):
        for who in ("张飞", "莽张飞"):
            for weapon, expected in [("初始", "踏云天衣"), ("丈八蛇矛", "蛮王藤甲")]:
                self.assertEqual(self.final(who, "蛮王藤甲", f"1:{weapon}:踏云天衣",
                                            goals=["丈八蛇矛"], against="吕布"), [expected])
            self.assertEqual(self.final(who, "丈八蛇矛 蛮王藤甲", "1:初始:踏云天衣",
                                        goals=["丈八蛇矛"], against="吕布"), ["蛮王藤甲"])

    def test_counter_and_wrong_custody(self):
        for task in ("收将", "控血", "刷分"):
            self.assertEqual(self.final("孔明", "反刃甲", needs=["1:"+task]), ["无甲"])
        self.assertEqual(self.final("血赵云", "风神袍", "1:长枪:反刃甲", needs=["1:控血"]), ["风神袍"])
        self.assertEqual(self.final("血赵云", "反刃甲", threat="冰", needs=["1:反伤"]), ["反刃甲"])
        with self.assertRaises(ValueError):
            self.plan("孔明", "反刃甲", needs=["1:收将", "1:反伤"])

    def test_keep_and_unidentified(self):
        p = self.plan("孔明 血赵云", "张鲁战袍", "2:长枪:无甲", threat="火", handoff=True)
        self.assertFalse(p["armor_ready"])
        self.assertFalse(p["armor_moves"])
        p = self.plan("孔明", "锁子甲", "1:长剑:蛮王藤甲", threat="火", needs=["1:保甲"], handoff=True)
        self.assertFalse(p["armor_moves"])
        self.assertIn("没有防火", p["armor_profile"]["flags"][0])

    def test_legal_handoffs_with_repeated_items(self):
        p = self.plan("孔明 血赵云", "", "1:长剑:蛮王藤甲 2:长枪:张鲁战袍",
                      threat="火", hp=["1:19", "2:93"], handoff=True)
        self.assertTrue(p["armor_moves"][0]["drop_only"])
        self.assertEqual(p["roster"][0]["planned_armor"], "张鲁战袍")
        self.assertEqual(self.final("孔明 血赵云 黄忠", "锁子甲 锁子甲", threat="火"),
                         ["锁子甲", "锁子甲", "无甲"])

    def test_all_13_and_three_weapons(self):
        items = " ".join(row["name"] for row in armor_plan.ROWS[:13])
        p = self.plan("孔明 血赵云", items+" 红缨梨花枪 五火神焰扇 天罡劈水扇", against="黄盖", threat="火")
        self.assertEqual(len(p["remaining_armor"]), 11)
        self.assertEqual(p["roster"][0]["planned_armor"], "张鲁战袍")
        self.assertIn(p["roster"][1]["planned_armor"], ("霸王战甲", "于吉仙衣"))

    def test_reported_seats_and_life(self):
        p = self.plan("孔明 血赵云", "明光铠", seats=[2, 4], hp=["2:95", "4:35"])
        self.assertEqual(p["armor_profile"]["priority"], [[4], [2]])
        self.assertEqual(p["armor_moves"][0]["seat"], 4)
        for kw in (dict(hp=["1:1"]), dict(hp=["1:1", "1:42"]), dict(hp=["1:0", "2:1"]),
                   dict(hp=["1:1.2", "2:128"]), dict(hp=["1:129", "2:128"]),
                   dict(threat="全部"), dict(against="孟优")):
            with self.assertRaises(ValueError):
                self.plan("孔明 血赵云", "张鲁战袍", **kw)


if __name__ == "__main__":
    unittest.main()
