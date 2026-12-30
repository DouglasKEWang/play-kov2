"""在同一目录运行 python -B -m unittest -v test_supplies，不依赖游戏。"""
import itertools
import json
import unittest

from supplies import plan_supplies


WATER, FIRE, HERB = "神龙古水", "火焰弹", "薤叶芸香"
TRUE, SPEAR = "真方天画戟", "红缨梨花枪"
FAN, ICE, BLADE, BOW = "五火神焰扇", "天罡劈水扇", "凤翔烈阳刀", "天火双煞"


def run(*stock, team=("孔明", "血赵云"), seats=(1, 3), goals=(), lost=(),
        fork="rescue", fifth="front", offers=(SPEAR, FAN, ICE), target=4):
    route = dict(white="dam", fork=fork, fifth=fifth, end="normal")
    return plan_supplies(list(team), list(seats), list(goals), list(lost), route,
                         set(offers), list(stock), target)


def jobs(plan, item, chapter=None, key="actions"):
    return [row for row in plan[key] if row["item"] == item and
            (chapter is None or row["chapter"] == chapter)]


def reserve(plan, item, chapter=None):
    return jobs(plan, item, chapter, "reserves")


def description(plan, item):
    return "".join(x["action"] for x in jobs(plan, item))


def left(*stock, **kw):
    return run(*stock, team=("逆关羽", "血赵云"), seats=(3, 1),
               fifth="left", offers=(BLADE, SPEAR), **kw)


class SuppliesTests(unittest.TestCase):
    def test_default_and_no_side_effect(self):
        p = run()
        self.assertEqual(json.loads(json.dumps(p)), p)
        self.assertEqual(p["inventory"], [])
        self.assertFalse(p["sends_input"])
        self.assertEqual(p["fire_target"], 4)
        self.assertEqual(reserve(p, FIRE, 1)[0]["status"], "unknown")
        self.assertIn("分人拿", description(p, WATER))
        self.assertIn("3P", description(p, WATER))
        self.assertIn("天亮前", description(p, WATER))
        self.assertIn("天亮后", description(p, FIRE))
        self.assertNotIn("复起", description(p, WATER))

    def test_collision_runner_takes_the_first_bottle_unless_stock_is_known(self):
        for seats in ((1, 2), (4, 3)):
            with self.subTest(seats=seats):
                p = run(seats=seats)
                self.assertEqual(jobs(p, WATER)[0]["seat"], seats[1])
                self.assertIn(f"{seats[0]}P 空手才接第二瓶", description(p, WATER))
                p = run(f"{seats[0]}:神龙古水:1", seats=seats)
                self.assertEqual(jobs(p, WATER)[0]["seat"], seats[0])
                self.assertNotIn("取首瓶", description(p, WATER))

    def test_real_seats_not_roster_indices(self):
        p = run("3:神农古水:1", "1:火焰弹:4", seats=(3, 1), goals=("张郃",), offers=("张郃",))
        self.assertEqual(reserve(p, WATER)[0]["seat"], 3)
        self.assertEqual(jobs(p, FIRE, 1)[0]["seat"], 1)
        self.assertTrue(all(a["seat"] in (1, 3, None) for a in p["actions"] + p["reserves"]))

    def test_alias_idempotence_and_zero(self):
        p = run(" ３ ： 神農古水 ： １ ", "3:古水:1", "3:火弹:0", "1:解毒草:1")
        self.assertEqual(len(p["inventory"]), 3)
        self.assertIn(dict(seat=3, item=FIRE, count=0), p["inventory"])
        self.assertEqual(reserve(p, FIRE)[0]["status"], "unknown")
        self.assertEqual(reserve(p, HERB)[0]["status"], "ready")
        for name in ("薤叶芸香", "菲叶芸香", "薤叶芸香", "解毒草"):
            self.assertEqual(reserve(run("1:" + name + ":1"), HERB)[0]["status"], "ready")

    def test_bad_stock_and_conflicts(self):
        for spec in ("", "bad", None, "3::1", "0:古水:1", "2:古水:1", "1:古水:-1",
                     "1:神龙古水", "1:火焰弹:1.5", "3:神龙古水:0:2", "1:草:0", "1:神龙古水:10"):
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                run(spec)
        with self.assertRaises(ValueError):
            run("1:神龙古水:1", "1:古水:0")
        with self.assertRaises(ValueError):
            run("3:火弹:2", lost=(FIRE,))
        with self.assertRaises(ValueError):
            run("1:解毒草:1", lost=(HERB,))
        for t in (-1, 10, True, "4", 4.5):
            with self.subTest(t=t), self.assertRaises(ValueError):
                run(target=t)

    def test_invalid_roster(self):
        for seats in ((1, 1), (2, 5), (0, 3), (True, 2), (1,), ("1", "3")):
            with self.subTest(seats=seats), self.assertRaises(ValueError):
                run(seats=seats)

    def test_one_payment_for_two_goals(self):
        both = (TRUE, "张郃")
        p = run("1:古水:2", "3:神龙古水:1", goals=both, offers=both)
        self.assertEqual(len(reserve(p, WATER)), 1)
        r = reserve(p, WATER)[0]
        self.assertEqual((r["seat"], r["count"], r["status"]), (3, 1, "ready"))
        self.assertEqual(description(p, WATER).count("B+C"), 1)
        self.assertIn("先撞三次", description(p, WATER))
        self.assertIn("再打倒招降", description(p, WATER))
        self.assertIn("整叠", "".join(p["warnings"]))

    def test_stacked_only_requires_preparation(self):
        p = run("1:古水:2", "3:古水:0", goals=("张郃",), offers=("张郃",))
        self.assertEqual(reserve(p, WATER)[0]["status"], "short")
        self.assertIn("已叠", "".join(p["warnings"]))
        self.assertIn("仅一瓶", description(p, WATER))
        self.assertNotIn("均为零", "".join(p["warnings"]))

    def test_no_water_for_standard_halberd_and_no_password_needed_for_zhang(self):
        p = run(goals=("方天画戟",), offers=("方天画戟",), fifth="back")
        self.assertFalse(reserve(p, WATER))
        self.assertNotIn("B+C", description(p, WATER))
        p = run(goals=(TRUE, "张郃"), offers=("张郃",), lost=("选人密码",))
        self.assertEqual(len(reserve(p, WATER)), 1)
        self.assertNotIn("先撞三次", description(p, WATER))
        self.assertIn("再打倒招降", description(p, WATER))

    def test_empty_differs_from_lost_and_player_count(self):
        args = dict(goals=("张郃",), offers=("张郃",))
        p = run("1:古水:0", "3:古水:0", **args)
        self.assertEqual(reserve(p, WATER)[0]["status"], "short")
        self.assertIn("第二漂箱", description(p, WATER))
        p = run("1:古水:0", lost=(WATER,), goals=("张郃",), offers=())
        self.assertEqual(reserve(p, WATER)[0]["status"], "lost")
        self.assertFalse(jobs(p, WATER))
        self.assertIn("不足三人", description(run(fork="help", **args), WATER))
        p = run(fork="help", team=("张飞", "孔明", "赵云"), seats=(1, 3, 4), **args)
        self.assertIn("三人以上", description(p, WATER))

    def test_first_fire_budget(self):
        p = run("1:火弹:1", "3:火弹:2")
        self.assertEqual(reserve(p, FIRE)[0]["status"], "short")
        self.assertIn("还差 1", description(p, FIRE))
        p = run("1:火弹:1", "3:火焰弹:2", target=3)
        self.assertEqual(reserve(p, FIRE)[0]["status"], "ready")
        self.assertIsNone(reserve(p, FIRE)[0]["seat"])
        self.assertFalse(reserve(run(target=0), FIRE))
        self.assertFalse(jobs(run(lost=("夏侯惇",)), FIRE, 1))
        self.assertFalse(jobs(run(lost=(FIRE,)), FIRE))
        self.assertEqual(reserve(run(lost=(FIRE,)), FIRE)[0]["status"], "lost")

    def test_fire_assignment_uses_confirmed_spares_only(self):
        p = run("1:火弹:1", "3:火焰弹:2")["fire_plan"]
        self.assertEqual((p["available"], p["missing"]), (3, 1))
        self.assertEqual(p["throws"], [{"seat": 3, "count": 2}, {"seat": 1, "count": 1}])
        p = run("1:燃烧弹:2")["fire_plan"]
        self.assertEqual(p["unchecked"], [3])
        self.assertIsNone(p["missing"])
        self.assertEqual(p["throws"], [{"seat": 1, "count": 2}])
        self.assertIsNone(run(target=0)["fire_plan"])
        self.assertEqual(left("3:火焰弹:5", "1:火焰弹:1")["fire_plan"]["throws"], [])
        self.assertEqual(left("3:火焰弹:7", "1:火焰弹:6")["fire_plan"]["throws"],
                         [{"seat": 1, "count": 4}])

    def test_guan_separate_pile_and_spark(self):
        p = left("3:火焰弹:5", "1:火焰弹:1")
        r = reserve(p, FIRE, 5)
        self.assertEqual([(x["seat"], x["count"], x["status"]) for x in r],
                         [(3, 5, "ready"), (1, 1, "ready")])
        self.assertEqual(reserve(p, FIRE, 1)[0]["status"], "short")
        self.assertIn("还差 4", description(p, FIRE))
        self.assertIn("B+C", description(p, FIRE))
        self.assertIn("关羽再 D", description(p, FIRE))
        p = left("3:火焰弹:5", "1:火焰弹:5")
        self.assertEqual(reserve(p, FIRE, 1)[0]["status"], "ready")

    def test_no_split_from_bigger_pile(self):
        p = left("3:火焰弹:8", "1:火焰弹:0")
        r = reserve(p, FIRE, 5)
        self.assertEqual([x["status"] for x in r], ["ready", "short"])
        self.assertIn("下方木箱", description(p, FIRE))
        p = left("3:火焰弹:3", "1:火焰弹:3")
        self.assertEqual(reserve(p, FIRE, 5)[0]["status"], "short")
        self.assertIn("整叠转交", "".join(p["warnings"]))
        p = run("1:燃烧弹:6", team=("关羽",), seats=(1,), fifth="left", offers=(BLADE,))
        self.assertEqual(reserve(p, FIRE, 5)[1]["status"], "short")
        self.assertNotIn("分人拿", description(p, WATER))

    def test_bow_does_not_require_five(self):
        p = run("1:火弹:0", "3:火弹:1", fifth="right",
                team=("孔明", "黄忠"), offers=(BOW,))
        self.assertEqual(len(reserve(p, FIRE, 5)), 1)
        self.assertEqual(reserve(p, FIRE, 5)[0]["count"], 1)
        self.assertIn("缺弹找上箱", description(p, FIRE))
        self.assertIn("66A", description(p, FIRE))
        self.assertIn("龙嘴", description(p, "流马"))
        self.assertFalse(reserve(p, HERB))

    def test_wu_grass_single_and_hand_off(self):
        p = run("4:菲叶芸香:1", "1:薤叶芸香:0", team=("孔明", "庞统"),
                seats=(1, 4), offers=(ICE, "吴钩"))
        self.assertEqual(len(reserve(p, HERB)), 1)
        self.assertEqual([x["seat"] for x in jobs(p, HERB)], [4, 1])
        self.assertIn("转给 1P", description(p, HERB))
        self.assertNotIn("江夏", description(p, HERB))
        self.assertIn("江夏第二台", description(run(fork="help"), HERB))
        self.assertNotIn("江夏第二台", description(run(), HERB))
        self.assertFalse(reserve(run(fifth="back", offers=(SPEAR,)), HERB))
        p = run(lost=(HERB,), goals=(ICE,), offers=(SPEAR,))
        self.assertEqual(reserve(p, HERB)[0]["status"], "lost")
        self.assertFalse(jobs(p, HERB))

    def test_support_optional_and_character_specific(self):
        p = run("1:金珠:0", "3:金珠:0", "1:烟雾弹:0", "3:烟雾弹:0")
        self.assertIn("近身", description(p, "金珠"))
        self.assertIn("82B", description(p, "烟雾弹"))
        p = run("1:烟雾弹:0", "3:烟雾弹:0", team=("智孔明", "血赵云"))
        self.assertNotIn("82B", description(p, "烟雾弹"))
        self.assertFalse(reserve(p, "烟雾弹"))

    def test_give_excess_before_whole_pile_transfer(self):
        p = left("3:火焰弹:3", "1:火焰弹:7")
        self.assertEqual(reserve(p, FIRE, 1)[0]["status"], "ready")
        self.assertEqual(reserve(p, FIRE, 5)[1]["status"], "short")
        self.assertIn("下方木箱", description(p, FIRE))

    def test_lost_conditions_stay_lost(self):
        p = run(lost=(WATER, FIRE, HERB), goals=("张郃", ICE), offers=())
        self.assertEqual([r["status"] for r in p["reserves"]], ["lost"] * 3)
        self.assertNotIn("撞取神龙古水", "".join(p["warnings"]))
        self.assertFalse(p["actions"])

    def test_tie_breaker_and_solo(self):
        for team in (("赵云", "孔明"), ("马超", "黄忠"), ("逆关羽", "张飞")):
            p = run(team=team, offers=())
            self.assertNotEqual(jobs(p, WATER)[0]["seat"], jobs(p, FIRE)[0]["seat"])
        p = run(team=("马超",), seats=(4,), offers=())
        self.assertNotIn("分人", description(p, FIRE))

    def test_solo_spare_water_and_explicit_halberd_goal(self):
        for hero in ("智孔明", "关羽", "张飞", "血赵云"):
            plan = run("1:神龙古水:2", team=(hero,), seats=(1,), offers=())
            self.assertFalse(reserve(plan, WATER))
            self.assertIn("分次补气", description(plan, WATER))
            source = next(x for x in plan["water_sources"] if x["source"] == "井下第二漂箱")
            self.assertIn("再捡一瓶", source["condition"])
        plan = run("1:神龙古水:1", team=("关羽",), seats=(1,), goals=(TRUE,), offers=(TRUE,))
        self.assertEqual(reserve(plan, WATER)[0]["count"], 1)
        self.assertIn("复起后先撞", description(plan, WATER))

    def test_only_distinct_reserves_marked_ready(self):
        for a, b in itertools.product(range(10), repeat=2):
            p = left(f"3:火焰弹:{a}", f"1:火焰弹:{b}")
            first = reserve(p, FIRE, 1)[0]
            pile, spark = reserve(p, FIRE, 5)
            self.assertEqual(pile["status"] == "ready", a >= 5)
            self.assertEqual(spark["status"] == "ready", b > 0 and a >= 5)
            expected = a + b - 5 - int(spark["status"] == "ready")
            self.assertEqual(first["status"] == "ready", expected >= 4)

    def test_seat_permutations_and_zero_to_nine(self):
        for a, b in itertools.permutations(range(1, 5), 2):
            for x, y in itertools.product(range(10), repeat=2):
                p = run(f"{a}:古水:{x}", f"{b}:古水:{y}", f"{a}:火弹:{x}", f"{b}:火弹:{y}",
                        seats=(a, b), goals=("张郃",), offers=(FAN, SPEAR, ICE, "张郃"))
                self.assertEqual(p["actions"], sorted(p["actions"], key=lambda d: d["chapter"]))
                self.assertTrue(all(r["seat"] in (a, b, None) for r in p["actions"] + p["reserves"]))
                self.assertEqual(reserve(p, WATER)[0]["status"] == "ready", 1 in (x, y))
                self.assertEqual(reserve(p, FIRE, 1)[0]["status"] == "ready", x + y >= 4)


if __name__ == "__main__":
    unittest.main()
