"""Exercise decisions without a running game, network, or input device."""
import unittest

import allies
import team


class AllyTests(unittest.TestCase):
    def plan(self, goals=("真吕布",), **options):
        return team.recommend(["孔明", "血赵云"], goals, **options)

    def test_live_settlement_and_held_seals(self):
        result = self.plan(scores=["1:21229900", "2:14310900"], space=["1:0", "2:2"],
                           seals=["1:牛金:1", "1:张合:0", "2:将军印:0"])
        plan = result["allies"]
        self.assertEqual(result["selections"]["white"], "dam")
        self.assertIn(result["selections"]["fifth"], ("left", "right", "gourd"))
        self.assertEqual(plan["tally"]["team"], 35_540_800)
        self.assertEqual(plan["tally"]["gap"], 64_459_200)
        self.assertEqual(plan["focus"], "刷分")
        self.assertEqual(plan["inventory"][0]["name"], "牛金")
        self.assertEqual(plan["inventory"][0]["grade"], "S")
        self.assertEqual(plan["review_first"], [(2, "曹仁"), (1, "张郃")])
        self.assertNotIn("曹仁", plan["reserves"])
        self.assertIn("64,459,200", team.human(result))
        self.assertFalse(plan["sends_input"])

    def test_corner_reserves_turtle_on_support_not_summoner(self):
        def turtles(result):
            return [v for v in result["supplies"]["reserves"] if v["item"] == "玄武神器"]
        start = dict(seats=[2, 4], seals=["2:牛金:1"], scores=["2:21262100", "4:14310900"])
        with_item = self.plan(stock=["4:玄武神器:1"], **start)
        reserve, = turtles(with_item)
        self.assertEqual((reserve["seat"], reserve["status"]), (4, "ready"))
        self.assertIn("第五轮", team.human(with_item))
        self.assertEqual(turtles(self.plan(**start))[0]["status"], "unknown")
        need = self.plan(stock=["2:玄武神器:1"], **start)
        self.assertEqual(turtles(need)[0]["status"], "short")
        self.assertIn("变身中按 D", team.human(need))
        self.assertFalse(turtles(self.plan(lost=["玄武神器"], **start)))
        self.assertFalse(turtles(self.plan(focus="速杀", **start)))
        self.assertFalse(turtles(self.plan(seals=["1:牛金:0"])))
        self.assertFalse(turtles(self.plan(scores=["1:85519300", "2:15674900"])))
        self.assertFalse(turtles(self.plan([], side="wu", focus="刷分")))
        multi = team.recommend(["血赵云", "孔明", "黄忠"], ["真吕布"], seats=[4, 2, 3],
                               seals=["2:牛金:1"], stock=["3:玄武神器:1"])
        self.assertEqual(turtles(multi)[0]["seat"], 3)
        self.assertIn("只核过双打", team.human(multi))

    def test_real_seats_missing_and_solo(self):
        self.assertEqual(allies.score_plan([4], ["4:70000001"])["gap"], 0)
        r = self.plan(seats=[1, 4], scores=["4:80000000"])
        self.assertIsNone(r["allies"]["tally"]["team"])
        self.assertIsNone(r["allies"]["tally"]["gap"])
        self.assertIn("待核 1P", team.human(r))
        r = self.plan(seats=[1, 4], scores=["4:80000000", "1:20000000"])
        self.assertEqual(r["allies"]["focus"], "速杀")
        self.assertEqual(r["allies"]["tally"]["gap"], 0)
        self.assertNotIn("牛金", r["allies"]["reserves"])

    def test_three_and_four_seat_pickups(self):
        for seats in ((1, 3, 4), (1, 2, 3, 4)):
            result = team.recommend(["关羽", "血赵云", "孔明", "张飞"][:len(seats)], ["真吕布"],
                                    seats=seats, space=[f"{s}:1" for s in seats],
                                    scores=[f"{s}:10000000" for s in seats],
                                    seal_drops=["徐晃", "牛金", "张郃"])
            plan = result["allies"]
            self.assertEqual(plan["tally"]["team"], 10_000_000 * len(seats))
            self.assertEqual({p["name"]: p["seat"] for p in plan["pickups"]},
                             {"牛金": seats[2], "徐晃": seats[1], "张郃": seats[0]})

    def test_known_space_and_weapon_reservation(self):
        for space in ((), ("1:0", "2:0")):
            p = self.plan(seal_drops=["牛金"], space=space)["allies"]
            self.assertIsNone(p["pickups"][0]["seat"])
            self.assertFalse(p["inventory"])
        p = self.plan(space=["1:1", "2:0"], seal_drops=["牛金"], ground=["五火神焰扇"],
                      gear=["1:长剑:无甲", "2:初始:无甲"])
        self.assertEqual(p["equipment"]["weapon_moves"][0]["seat"], 1)
        self.assertIsNone(p["allies"]["pickups"][0]["seat"])
        limited = self.plan(space=["1:1", "2:0"], seal_drops=["张郃", "牛金"])["allies"]
        self.assertEqual([(x["name"], x["seat"]) for x in limited["pickups"]], [("牛金", 1), ("张郃", None)])

    def test_route_goals_beat_default(self):
        r = self.plan(["真吕布", "天罡劈水扇"])
        self.assertEqual(r["selections"]["fifth"], "front")
        self.assertNotIn("曹仁", r["allies"]["reserves"])
        self.assertFalse(r["missed"])
        self.assertEqual(self.plan(["牛金", "天罡劈水扇"])["missed"][0]["goal"], "天罡劈水扇")
        self.assertEqual(self.plan(["甘宁", "牛金"])["missed"][0]["goal"], "牛金")
        self.assertIn("曹仁", self.plan(["牛金"])["allies"]["reserves"])
        self.assertNotIn("牛金", self.plan(lost=["牛金"])["allies"]["reserves"])

    def test_only_one_xu_huang_for_two_fights(self):
        for goals, text in ((["真吕布", "许褚"], "留到终战"), (["许褚", "真吕布"], "优先收许褚")):
            plan = self.plan(goals, seals=["2:徐晃:1"])["allies"]
            self.assertIn(text, plan["warnings"][0])
            self.assertEqual(plan["inventory"][0]["action"], "保留最后一次")
        p = self.plan(["许褚", "真吕布"], seals=["1:徐晃:1", "2:徐晃:1"])["allies"]
        self.assertFalse(p["warnings"])
        self.assertTrue(all("预留 2 次" in v["action"] for v in p["inventory"]))
        self.assertTrue(self.plan(["许褚"], lost=["徐晃"])["missed"])

    def test_effective_priority_is_situational(self):
        for goal, name in (("刷分", "牛金"), ("速杀", "曹仁"), ("保命", "程昱")):
            p = self.plan([], focus=goal, seals=["1:牛金:1", "2:程昱:1", "2:曹仁:1"])["allies"]
            self.assertEqual(p["inventory"][0]["name"], name)
        p = self.plan(["夏侯渊"], focus="招降", seals=["1:夏侯惇:0"])["allies"]
        self.assertEqual(p["inventory"][0]["grade"], "S")
        self.assertEqual(p["inventory"][0]["uses"], 0)
        self.assertFalse(p["review_first"])
        self.assertIn("零次", p["inventory"][0]["action"])
        for name in allies.PROFILES:
            self.assertFalse(self.plan([name])["missed"], name)

    def test_do_not_spend_an_empty_seal(self):
        r = self.plan(["许褚"], seals=["2:徐晃:0"], focus="招降")
        row = r["allies"]["inventory"][0]
        self.assertEqual(row["grade"], "S")
        self.assertFalse(row["has_uses"])
        self.assertTrue(any("不安排换将" in s for s in r["allies"]["warnings"]))
        self.assertIn("用尽　2P 徐晃×0", team.human(r))

    def test_recruit_before_fire_puzzle(self):
        r = team.recommend(["孔明", "血赵云", "关羽"], ["许褚", "凤翔烈阳刀"], lost=["火焰弹"],
                           fifth="left", seals=["2:徐晃:1"])
        self.assertEqual([v["goal"] for v in r["missed"]], ["凤翔烈阳刀"])
        self.assertIn("徐晃", r["allies"]["reserves"])
        self.assertTrue(self.plan(["夏侯渊"], lost=["火焰弹"])["missed"])
        r = self.plan(["夏侯渊"], lost=["火焰弹"], seals=["1:夏侯惇:1"])
        self.assertFalse(r["missed"])
        self.assertTrue(r["allies"]["inventory"][0]["has_uses"])

    def test_personal_score_cannot_be_pooled(self):
        r = self.plan(["真吕布", "程昱"], scores=["1:26680300", "2:17042100"])
        self.assertEqual(r["allies"]["tally"]["gap"], 56_277_600)
        item, = r["allies"]["personal"]
        self.assertEqual(item["gaps"], {1: 18_319_700, 2: 27_957_900})
        self.assertEqual(item["eligible"], [])
        r = self.plan(["周泰", "甘宁"], seats=[1, 4], scores=["4:39000000"])
        gan, zhou = r["allies"]["personal"]
        self.assertEqual(gan["eligible"], [4])
        self.assertEqual(zhou["gaps"], {1: None, 4: 11_000_000})
        self.assertIn("4P 已到线", team.human(r))

    def test_drink_one_keep_one_and_recheck(self):
        goals = ["真方天画戟", "张郃"]
        r = self.plan(goals, stock=["1:神龙古水:1", "2:神龙古水:1"], gauges=["1:0", "2:1"])
        self.assertEqual([p["decision"] for p in r["supplies"]["refills"]], ["drink", "save"])
        self.assertEqual(next(x["seat"] for x in r["supplies"]["reserves"] if x["item"] == "神龙古水"), 2)
        r = self.plan(goals, stock=["1:神龙古水:1", "2:神龙古水:0"], gauges=["1:0", "2:0"])
        self.assertEqual([p["decision"] for p in r["supplies"]["refills"]], ["reserve", "empty"])
        r = self.plan(goals, stock=["2:神龙古水:2"], gauges=["1:0", "2:1:2"])
        first, second = r["supplies"]["refills"]
        self.assertEqual(first["decision"], "check")
        self.assertEqual((second["reserve"], second["decision"]), (1, "drink"))
        self.assertIn("确认仅剩一瓶", second["action"])

    def test_water_after_zhang_he(self):
        r = self.plan(["张郃"], water_given=True, gauges=["2:0"], stock=["2:神龙古水:1"])
        self.assertEqual(r["supplies"]["refills"][0]["decision"], "drink")
        self.assertFalse(any(x["item"] == "神龙古水" for x in r["supplies"]["reserves"]))
        self.assertIn("五格气", team.human(r))
        self.assertNotIn("留一瓶救张郃", team.human(r))
        r = self.plan(["徐晃"], water_given=True, gauges=["1:0", "2:0"], stock=["1:神龙古水:0", "2:神龙古水:0"])
        self.assertEqual([v["decision"] for v in r["supplies"]["refills"]], ["empty", "empty"])
        r = self.plan([], gauges=["4:0", "3:5:5"], seats=[3, 4], stock=["4:古龍水:1"])
        self.assertEqual([v["decision"] for v in r["supplies"]["refills"]], ["save", "drink"])
        for gauge in (["1:0", "1:2"], ["1:6"], ["1:1:0"], ["4:2"], ["2:1:6"], ["2::"]):
            with self.subTest(gauge=gauge), self.assertRaises(ValueError):
                self.plan(gauges=gauge)

    def test_water_sources_are_route_specific_and_uncredited(self):
        self.assertEqual(team.normalize("许诸"), "许褚")
        r = self.plan(["牛金", "许褚"], water_given=True, gauges=["1:0", "2:0"])
        self.assertIn("徐晃", [j["item"] for j in r["jobs"]])
        self.assertIn("各留一格", team.human(r))
        self.assertEqual([x["chapter"] for x in r["supplies"]["water_sources"]], [6])
        self.assertEqual(r["supplies"]["inventory"], [])
        for choice, name in (("wagon", "张辽"), ("gourd", "夏侯渊"), ("back", "吕蒙"),
                             ("left", None), ("right", None), ("front", None)):
            r = self.plan([], fork="rescue", fifth=choice)
            points = r["supplies"]["water_sources"]
            observed = ["夏侯惇", "井下第二漂箱"]
            if choice == "wagon":
                observed.append("江陵道张辽")
            elif choice == "gourd":
                observed.append("葫芦口夏侯渊")
            elif choice == "back":
                observed.append("下水道吕蒙")
            observed.append("油江竹筏尽头")
            self.assertEqual([s["source"] for s in points if s["observed"]], observed)
            late = [x["source"] for x in points if x["chapter"] == 5]
            self.assertEqual(len(late), int(name is not None))
            if name:
                self.assertIn(name, late[0])
        for n in range(1, 5):
            r = team.recommend(["孔明", "血赵云", "黄忠", "关羽"][:n], [], fork="help")
            got = [x["source"] for x in r["supplies"]["water_sources"] if x["chapter"] == 3]
            self.assertEqual(got, ["江夏司马懿"] if n >= 3 else [])
            tested = [x["observed"] for x in r["supplies"]["water_sources"] if x["chapter"] == 3]
            self.assertEqual(tested, [n == 3] if n >= 3 else [])
        self.assertTrue(self.plan(["许褚"], fifth="wagon")["missed"])

    def test_raft_and_cave(self):
        for route in ("raft", "cave"):
            result = self.plan([], sixth=route, fifth="back", water_given=True)
            expected = ["下水道吕蒙"] + (["油江竹筏尽头"] if route == "raft" else [])
            self.assertEqual([p["source"] for p in result["supplies"]["water_sources"]], expected)
            self.assertFalse(result["supplies"]["inventory"])
            self.assertIn("下桥" if route == "raft" else "火焰洞", team.human(result))
        with self.assertRaises(ValueError):
            self.plan([], sixth="elsewhere")

    def test_lumeng_transfer_with_known_space(self):
        stock = ["1:夏侯惇:2", "1:张郃:2", "2:曹仁:1"]
        for space, count in ((["1:1", "2:1"], 3), (["1:0", "2:1"], 2), ([], 2)):
            r = self.plan([], seals=stock, space=space, refill="auto", fifth="back")
            result = r["allies"]
            pick = result["refill"]["pick"]
            self.assertEqual(pick["seat"], 1)
            self.assertEqual(pick["potential"], count)
            self.assertEqual(pick["lender"], 2 if count == 3 else None)
            self.assertEqual(sum(row["uses"] for row in result["inventory"]), 5)
            self.assertEqual("整叠还回" in team.human(r), count == 3)

    def test_mengyou_refill_zero_and_target(self):
        stock = ["1:夏侯惇:0", "1:张郃:1", "1:牛金:1", "2:徐晃:0"]
        for req, seat, count in (("auto", 1, 3), ("徐晃", 2, 1)):
            plan = self.plan([], seals=stock, refill=req, fifth="wagon")["allies"]
            self.assertEqual(plan["refill"]["pick"]["seat"], seat)
            self.assertEqual(plan["refill"]["pick"]["potential"], count)
            self.assertEqual(sum(v["uses"] for v in plan["inventory"]), 2)
        r = self.plan([], seats=[2, 4], seals=["4:曹仁:0", "2:夏侯惇:3"], refill="auto")
        self.assertEqual(r["allies"]["refill"]["pick"]["seat"], 4)
        self.assertIn("2P 夏侯惇×3", team.human(r))
        self.assertIsNone(self.plan([], refill="徐晃")["allies"]["refill"]["pick"])
        with self.assertRaises(ValueError):
            self.plan([], refill="错误")

    def test_zero_xu_can_be_transferred_for_four_refills(self):
        stock = ["1:夏侯惇:1", "1:张郃:2", "1:牛金:2", "2:徐晃:0"]
        r = self.plan([], seals=stock, refill="徐晃", space=["1:1", "2:1"])
        pick = r["allies"]["refill"]["pick"]
        self.assertEqual((pick["seat"], pick["loan"], pick["lender"], pick["potential"]),
                         (1, "徐晃", 2, 4))
        self.assertIn("确认选中徐晃", team.human(r))
        self.assertFalse(next(x for x in r["allies"]["inventory"] if x["name"] == "徐晃")["has_uses"])
        more = team.recommend(["孔明", "黄忠", "血赵云"], [], seats=[1, 3, 4],
                              seals=stock[:3] + ["3:曹仁:1", "4:徐晃:0"],
                              refill="徐晃", space=["1:2", "3:0", "4:0"])
        self.assertEqual(more["allies"]["refill"]["pick"]["lender"], 4)
        self.assertEqual(more["allies"]["refill"]["pick"]["potential"], 5)
        self.assertEqual(more["allies"]["refill"]["pick"]["loans"], [(3, 1, "曹仁"), (4, 1, "徐晃")])
        unknown = self.plan([], seals=stock[:3] + ["1:徐晃:1", "2:徐晃:0"],
                            refill="徐晃", space=["1:1"])
        self.assertEqual(unknown["allies"]["refill"]["pick"]["seat"], 2)

    def test_double_tablets_and_two_loans_at_zhang_liao(self):
        stock = ["1:夏侯惇:0", "1:张郃:0", "1:牛金:0", "2:曹仁:0", "2:徐晃:1"]
        for free, expected in [(2, 11), (1, 9), (0, 7), (None, 7)]:
            space = [] if free is None else [f"1:{free}"]
            report = self.plan([], fifth="wagon", seals=stock, space=space, tablets=2)
            plan = report["allies"]["refill"]
            self.assertEqual(plan["current"], 1)
            self.assertEqual(plan["pick"]["projected"], expected)
            self.assertEqual(plan["pick"]["potential"], expected - 1)
            self.assertEqual(sum(row["uses"] for row in report["allies"]["inventory"]), 1)
            solo = {tuple(v["seat"] for v in q["steps"]): q["projected"]
                    for q in plan["options"] if not q["loans"]}
            self.assertEqual(solo, {(1, 1): 7, (1, 2): 6, (2, 2): 5})
            if free == 2:
                self.assertEqual(plan["pick"]["loans"], [(2, 1, "曹仁"), (2, 1, "徐晃")])
                self.assertIn((1, "徐晃", 1, 3), plan["pick"]["gains"])
                self.assertIn("共 11 次", team.human(report))
                split = [line for line in team.human(report).splitlines() if "各拾一张" in line]
                self.assertEqual(len(split), 1)
                self.assertNotIn("借", split[0])
                self.assertIn("共 6 次", split[0])

    def test_one_tablet_six_seals_after_xu_chu(self):
        stock = ["1:夏侯惇:0", "1:张郃:0", "1:牛金:0", "1:许褚:1", "2:徐晃:0", "2:曹仁:0"]
        r = self.plan([], seals=stock, tablets=1, space=["1:3", "2:0"])
        plan = r["allies"]["refill"]
        self.assertEqual((plan["pick"]["potential"], plan["pick"]["projected"]), (6, 7))
        self.assertIn((1, "许褚", 1, 2), plan["pick"]["gains"])
        self.assertEqual(len(plan["pick"]["loans"]), 2)
        self.assertEqual(max(v["potential"] for v in plan["options"] if not v["loans"]), 4)

    def test_cheng_yu_and_spent_cao_ren_after_huarong(self):
        stock = ["1:夏侯惇:2", "1:张郃:0", "1:牛金:2", "1:程昱:0", "2:徐晃:1", "2:曹仁:0"]
        r = self.plan([], seals=stock, tablets=1, space=["1:2", "2:3"])
        options = r["allies"]["refill"]["options"]
        best = next(x for x in options if len(x["loans"]) == 2 and x["potential"] == 6)
        self.assertIn((1, "程昱", 0, 1), best["gains"])
        self.assertIn((1, "徐晃", 1, 2), best["gains"])
        self.assertIn((1, "曹仁", 0, 1), best["gains"])

    def test_all_seven_at_huarong(self):
        stock = ["1:夏侯惇:0", "1:张郃:0", "1:牛金:1", "1:程昱:1", "1:许褚:1",
                 "2:徐晃:0", "2:曹仁:1"]
        for space, got in [(0, 5), (1, 6), (2, 7)]:
            report = self.plan([], seals=stock, tablets=1, space=[f"1:{space}", "2:3"])
            plan = report["allies"]["refill"]
            pick = plan["pick"]
            self.assertEqual((plan["current"], pick["seat"], pick["potential"]), (4, 1, got))
            self.assertEqual(pick["observed_pairs"], got)
            self.assertEqual(len(pick["loans"]), space)
            self.assertIn((1, "程昱", 1, 2), pick["gains"])
            self.assertEqual(pick["projected"], 4 + got)
            self.assertEqual(sum(q["uses"] for q in report["allies"]["inventory"]), 4)

    def test_second_seven_general_refill_after_meng_you(self):
        stock = ["1:夏侯惇:0", "1:张郃:1", "1:牛金:2", "1:许褚:1", "1:程昱:2",
                 "2:徐晃:0", "2:曹仁:2"]
        r = self.plan([], seals=stock, space=["1:2", "2:3"], tablets=1)["allies"]["refill"]
        pick = r["pick"]
        self.assertEqual((r["current"], pick["potential"], pick["projected"]), (8, 7, 15))
        self.assertEqual((pick["observed_pairs"], pick["unverified"]), (7, []))
        self.assertIn((1, "曹仁", 2, 3), pick["gains"])
        self.assertIn((1, "程昱", 2, 3), pick["gains"])
        self.assertIn((2, 1, "曹仁"), pick["loans"])

    def test_token_aliases_share_the_same_inventory_slot(self):
        self.assertEqual(allies.inventory([1, 3], ["3:战旗:1", "1:骑象孟优:0"]),
                         {(3, "令旗"): 1, (1, "虎符"): 0})
        with self.assertRaises(ValueError):
            allies.inventory([1], ["1:战旗:0", "1:木人:1"])

    def test_unmeasured_generals_recharge_on_picker_only(self):
        stock = ["1:甘宁:0", "1:周泰:1", "1:吕布:0", "4:牛金:2", "4:曹操:1", "4:令旗:1"]
        r = self.plan([], seats=[1, 4], seals=stock, refill="auto")
        p = r["allies"]["refill"]
        self.assertEqual((p["current"], p["pick"]["seat"], p["pick"]["potential"]), (4, 1, 3))
        self.assertEqual(set(p["pick"]["names"]), {"周泰", "甘宁", "吕布令"})
        self.assertEqual(p["pick"]["observed_pairs"], 0)
        self.assertTrue(all(s == 1 and b == a+1 for s, _, a, b in p["pick"]["gains"]))
        self.assertEqual(next(o["potential"] for o in p["options"] if o["seat"] == 4), 2)
        self.assertIn("第一张需核对", team.human(r))

    def test_tiger_tally_counts_with_other_seals_and_the_wooden_troops_do_not(self):
        stock = ["1:甘宁:0", "1:周泰:1", "1:吕布:0", "4:牛金:2", "4:曹操:1", "4:虎符:1", "4:令旗:1"]
        p = self.plan([], seats=[1, 4], seals=stock, refill="大象")["allies"]["refill"]
        self.assertEqual((p["current"], p["pick"]["seat"], p["pick"]["potential"]), (5, 4, 3))
        self.assertEqual(set(p["pick"]["names"]), {"牛金", "曹操", "虎符"})
        self.assertIn((4, "虎符", 1, 2), p["pick"]["gains"])
        self.assertNotIn((4, "虎符", 1), p["pick"]["unverified"])

    def test_all_tiger_tally_counts_and_ninth_use_limit(self):
        for count in range(10):
            p = self.plan([], seals=[f"1:虎符:{count}", "1:牛金:9"], tablets=2)["allies"]["refill"]
            if count == 9:
                self.assertIsNone(p["pick"])
                continue
            gain = min(9-count, 2)
            self.assertEqual(p["pick"]["gains"], [(1, "虎符", count, count+gain)])
            self.assertEqual(p["pick"]["observed_pairs"], gain)
            self.assertEqual(p["pick"]["projected"], count+9+gain)
        result = self.plan([], seals=["1:虎符:8", "2:牛金:8"], tablets=2)
        pick = result["allies"]["refill"]["pick"]
        self.assertEqual([step["seat"] for step in pick["steps"]], [1, 2])
        self.assertEqual(pick["potential"], 2)
        self.assertIn("最多 9 次", team.human(result))

    def test_two_tablets_count_all_generals_and_flag_unseen_counts(self):
        r = self.plan([], seals=["1:徐晃:2", "1:许褚:1", "2:牛金:3"], tablets=2)
        p = r["allies"]["refill"]
        self.assertEqual(p["pick"]["potential"], 4)
        self.assertEqual(p["pick"]["observed_pairs"], 2)
        self.assertIn((1, "徐晃", 3), p["pick"]["unverified"])
        self.assertIn((2, "牛金", 3), p["unknown"])
        self.assertIn("第二张需核对", team.human(r))
        for count in (True, 0, -1, 3, "2"):
            with self.assertRaises(ValueError):
                self.plan([], tablets=count)

    def test_no_transfer_to_duplicate_or_overfull_bag(self):
        stock = ["1:曹仁:1", "1:夏侯惇:0", "2:曹仁:0", "2:徐晃:1"]
        r = self.plan([], seals=stock, tablets=2, space=["1:2", "2:0"])
        for option in r["allies"]["refill"]["options"]:
            for lender, holder, name in option["loans"]:
                self.assertEqual((lender, holder, name), (2, 1, "徐晃"))

    def test_malformed_inventory_and_duplicate_seats(self):
        for args in (dict(seals=["3:牛金:1"]), dict(scores=["1:1", "1:2"]), dict(scores=["1:-1"]),
                     dict(scores=["1:1亿"]), dict(seals=["1:张郃:1", "1:张合:0"]),
                     dict(seals=["1:张郃:1"], space=["1:8"]), dict(seals=["1:牛金:3"], lost=["牛金"]),
                     dict(seals=["1:乱:1"]), dict(seals=["1:徐晃:-1"]), dict(seal_drops=["曹仁", "将军印"]),
                     dict(focus="未知")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.plan(**args)


if __name__ == "__main__":
    unittest.main()
