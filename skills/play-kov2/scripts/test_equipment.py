"""Inventory and route regressions for one to four local players."""
from collections import Counter
import itertools
import unittest

import equipment
import team


class Equipment(unittest.TestCase):
    roster = ["孔明", "血赵云", "黄忠", "张飞"]
    gear = ["1:火扇:明光铠", "2:梨花枪:锁子甲", "3:初始:无甲", "4:初始:踏云天衣"]

    def plan(self, *items, needs=(), **kwargs):
        return team.recommend(self.roster, gear=self.gear, ground=items, needs=needs, **kwargs)["equipment"]

    def test_starter_sword_is_shared_but_exclusive_upgrades_are_not(self):
        for sage in ("孔明", "智孔明"):
            for name in ("倚天剑", "青釭剑", "玄铁鸳鸯简"):
                self.assertIsNone(equipment.weapon_profile(sage, name))
        for rider in ("马超", "锦马超"):
            for name in ("五火神焰扇", "天罡劈水扇", "赤峰剑", "巫羽"):
                self.assertIsNone(equipment.weapon_profile(rider, name))
        for hero in ("马超", "孔明"):
            self.assertEqual(equipment.weapon_profile(hero, "初始")["id"], "0x0248")
        plan = team.recommend(["孔明", "马超"], seats=[4, 2],
                              gear=["4:五火神焰扇:无甲", "2:青釭剑:无甲"],
                              ground=["长剑", "赤峰剑"], spare=["4:长剑"])
        chosen = {v["item"]: v["seat"] for v in plan["equipment"]["weapon_moves"]}
        self.assertEqual(chosen, {"长剑": 2, "赤峰剑": 4})
        self.assertNotIn("长剑", plan["pending"])
        self.assertNotIn("长剑", [j["item"] for j in plan["jobs"]])

    def test_sword_in_hand_or_bag_and_full_inventory_skip_pickup(self):
        for held, spare, space in (("初始", [], []), ("长剑", [], []),
                                   ("青釭剑", ["1:长剑"], []), ("青釭剑", [], ["1:0"])):
            p = team.recommend(["马超"], gear=[f"1:{held}:无甲"], spare=spare,
                               ground=["长剑"], space=space)
            self.assertIsNone(p["equipment"]["weapon_moves"][0]["seat"])
        p = team.recommend(["孔明", "马超"], gear=["1:五火神焰扇:未知", "2:青釭剑:未知"],
                           ground=["长剑", "长剑"])
        self.assertCountEqual([v["seat"] for v in p["equipment"]["weapon_moves"]], [1, 2])

    def test_known_spare_counts_as_owned_but_not_equipped(self):
        r = team.recommend(["孔明"], goals=["赤峰剑"], gear=["1:五火神焰扇:无甲"],
                           spare=["1:赤峰剑"], ground=["赤峰剑"])
        self.assertIn("赤峰剑", r["fulfilled"])
        self.assertEqual(r["equipment"]["roster"][0]["weapon_profile"]["id"], "0x024C")
        self.assertIsNone(r["equipment"]["weapon_moves"][0]["seat"])
        for items in (["1:青釭剑"], ["1:长剑"], ["1:赤峰剑", "1:赤峰剑"], ["2:长剑"]):
            with self.assertRaises(ValueError):
                team.recommend(["孔明"], gear=["1:初始:无甲"], spare=items)
        with self.assertRaises(ValueError):
            team.recommend(["孔明"], space=["1:8"], spare=["1:赤峰剑"])

    def test_wu_route_uses_spear_before_the_fork_and_honors_spares(self):
        party = ["孔明", "血赵云"]
        goal = team.recommend(party)
        self.assertIn("赤峰剑", [j["item"] for j in goal["jobs"]])
        self.assertTrue(any("不交神龙古水" in n for n in goal["notes"]))
        given = team.recommend(party, goals=["张郃"], side="wei")
        self.assertFalse(any("不交神龙古水" in n for n in given["notes"]))
        self.assertNotIn("赤峰剑", [j["item"] for j in given["jobs"]])
        carried = team.recommend(party, spare=["2:红缨梨花枪"])
        self.assertNotIn("红缨梨花枪", [j["item"] for j in carried["jobs"]])
        self.assertFalse(any("先取红缨梨花枪" in n for n in carried["notes"]))

    def test_signed_pickup_power_is_independent_of_hit_count(self):
        staff = equipment.weapon_profile("孙权", "盘龙三节棍")
        self.assertEqual((staff["factor64"], staff["power_percent"]), (52, -18))
        self.assertIn("POWER -18%", equipment.weapon_text(staff))
        self.assertEqual(equipment.weapon_profile("马超", "长剑")["power_percent"], 0)
        self.assertEqual(equipment.ARMOR["蛮王藤甲"][0], 20)

    def test_ui_bow_name_and_all_starting_weapons(self):
        for weapon, bases in equipment.BASE_WEAPONS.items():
            for base in bases:
                row = team.recommend([base], gear=[f"1:{weapon}:无甲"])["equipment"]["roster"][0]
                self.assertEqual(row["weapon"], weapon)
        self.assertEqual(team.recommend(["黄忠"], goals=["天火双煞弓"]),
                         team.recommend(["黄忠"], goals=["天火双煞"]))
        self.assertEqual(team.normalize("天火双煞弓"), "天火双煞")
        self.assertRaises(ValueError, team.recommend, ["张飞"], gear=["1:长弓:无甲"])

    def test_every_listed_piece_has_a_use_and_unknown_is_silent(self):
        self.assertEqual(set(equipment.PROFILES), set(team.OWNER))
        self.assertEqual(set(equipment.ARMOR_USE), set(equipment.ARMOR) - {"无甲"})
        plain = team.recommend(["孔明"])["equipment"]["roster"][0]
        self.assertIsNone(plain["weapon_use"])
        self.assertIsNone(plain["armor_use"])
        self.assertIsNone(plain["planned_armor_use"])

    def test_context_for_worn_gear_does_not_equip_future_pickups(self):
        r = team.recommend(["孔明", "血赵云"], gear=["1:火扇:明光铠", "2:梨花枪:反刃甲"],
                           needs=["2:加速"], ground=["风神袍", "真方天画戟"], space=["2:1"])
        kong, zhao = r["equipment"]["roster"]
        self.assertIn("214A", kong["weapon_use"])
        self.assertIn("子龙朱雀", zhao["weapon_use"])
        self.assertIn("反伤", zhao["armor_use"])
        self.assertEqual(zhao["planned_armor"], "风神袍")
        self.assertIn("横走", zhao["planned_armor_use"])
        self.assertIn("备用", r["equipment"]["weapon_moves"][0]["action"])
        self.assertIn("换后", team.human(r))
        self.assertIn("214A", team.human(r))

    def test_verify_specials_before_switching_to_a_new_bow(self):
        k = self.plan("猛虎劈山弓", needs=["3:连段"], space=["3:1"])
        bow, = k["weapon_moves"]
        self.assertIn("保留手中武器", bow["action"])
        self.assertIn("爆炸箭", bow["reason"])

    def test_weapon_factors_and_effects_respect_hero(self):
        all_weapons = set(team.OWNER) | set(equipment.BASE_WEAPONS)
        self.assertEqual(all_weapons, set(equipment.wd.IDS))
        for hero, family in team.BASE.items():
            first = equipment.weapon_profile(hero, "初始")
            self.assertEqual(first["name"], equipment.wd.BASE[family])
            self.assertEqual((first["factor64"], first["blocked_b"]), (64, []))
            for item, allowed in team.OWNER.items():
                if family in allowed:
                    profile = equipment.weapon_profile(hero, item)
                    self.assertEqual(profile["id"], equipment.wd.IDS[item])
        self.assertEqual(equipment.weapon_profile("猛黄忠", "猛虎劈山弓")["blocked_b"], ["236B"])
        self.assertEqual(equipment.weapon_profile("黄忠", "猛虎劈山弓")["blocked_b"], [])
        self.assertEqual(equipment.weapon_profile("猛黄忠", "毒龙铁胎弓")["blocked_b"], ["236B"])
        self.assertEqual(equipment.weapon_profile("孔明", "巫羽")["blocked_b"], [])
        self.assertIsNone(equipment.weapon_profile("智孔明", "巫羽")["blocked_b"])
        self.assertIsNone(equipment.weapon_profile("黄忠", "毒龙铁胎弓")["normal_a"])
        self.assertIsNone(equipment.weapon_profile("马超", "未知"))

    def test_named_move_and_direction_have_equal_priority(self):
        for name in ("兽咬", "46B", "百鸟朝凤", "保留五招"):
            r = team.recommend(["马超"], gear=["1:初始:无甲"], needs=["1:" + name],
                               ground=["青釭剑", "倚天剑"], space=["1:1"])
            chosen = next(x for x in r["equipment"]["weapon_moves"] if x["seat"])
            self.assertEqual(chosen["item"], "倚天剑")
            self.assertEqual(chosen["weapon_profile"]["factor64"], 80)
        r = team.recommend(["锦马超"], gear=["1:青釭剑:无甲"], needs=["1:兽咬"])
        self.assertIn("46B", r["equipment"]["roster"][0]["move_warning"])
        self.assertIn("三次普通 A", team.human(r))
        self.assertEqual(equipment.move_risk("锦马超", "青釭剑", {"28B"}), "")
        with self.assertRaisesRegex(ValueError, "独劈华山"):
            team.recommend(["黄忠"], needs=["1:独劈华山"])

    def test_share_with_hero_who_can_still_act(self):
        r = team.recommend(["猛黄忠", "黄忠"], gear=["1:初始:无甲", "2:初始:无甲"],
                           ground=["猛虎劈山弓"], needs=["1:独劈华山", "2:236B"])
        bow, = r["equipment"]["weapon_moves"]
        self.assertEqual(bow["seat"], 2)
        self.assertEqual(bow["move_warning"], "")
        for hero, required, expected in (("孙权", "天灯阵", ""), ("霸孙权", "霸王咆哮", "28B")):
            r = team.recommend([hero], gear=["1:初始:无甲"], ground=["盘龙三节棍"], needs=["1:"+required])
            stick, = r["equipment"]["weapon_moves"]
            self.assertEqual(stick["move_warning"].split(" ")[0], expected)
        for hero in ("马超", "锦马超"):
            profile = equipment.weapon_profile(hero, "玄铁鸳鸯简")
            self.assertIn("五组方向 B", equipment.weapon_text(profile))
            self.assertEqual(equipment.move_risk(hero, "玄铁鸳鸯简", {"236B", "46B"}), "")

    def test_blood_zhao_switching_and_forced_reservation(self):
        for w in ("真方天画戟", "方天画戟"):
            profile = equipment.weapon_profile("血赵云", w)
            self.assertEqual(profile["blocked_b"], ["236B", "46B", "28B"])
            self.assertEqual(equipment.move_risk("血赵云", w, {"火弓阵", "长枪阵"}), "")
            for tag in ("猛龙出闸", "日月双华", "子龙朱雀"):
                r = team.recommend(["血赵云"], gear=["1:红缨梨花枪:无甲"],
                                   ground=[w], needs=["1:破障", "1:" + tag])
                step, = r["equipment"]["weapon_moves"]
                self.assertIn("备用", step["action"])
                self.assertTrue(step["move_warning"])
            self.assertIsNone(equipment.weapon_profile("莽张飞", w)["blocked_b"])

    def test_armor_count(self):
        self.assertEqual(len(equipment.ARMOR) - 1, 18)

    def test_known_duo_can_leave_a_drop(self):
        k = team.recommend(self.roster[:2], gear=self.gear[:2], ground=["反刃甲"])["equipment"]
        self.assertEqual(k["armor_moves"], [])
        self.assertEqual(k["remaining_armor"], ["反刃甲"])

    def test_one_piece_three_claims(self):
        k = self.plan("反刃甲", needs=["2:反伤", "4:跳跃"])
        self.assertEqual([(e["seat"], e["take"]) for e in k["armor_moves"]],
                         [(2, "反刃甲"), (3, "锁子甲")])
        self.assertEqual(k["armor_moves"][0]["lose"], ["防火"])
        self.assertEqual(k["armor_moves"][0]["change"], -3)
        self.assertEqual(k["roster"][3]["planned_armor"], "踏云天衣")

    def test_no_need_or_keep(self):
        k = self.plan("反刃甲", needs=["2:反伤", "2:保甲", "4:跳跃"])
        self.assertEqual([e["seat"] for e in k["armor_moves"]], [3])
        self.assertIn("反伤", "".join(k["warnings"]))
        self.assertEqual(self.plan("明光铠")["armor_moves"][0]["seat"], 3)

    def test_transfer_to_empty_slot(self):
        k = self.plan("明光铠", needs=["2:前排"])
        self.assertEqual([m["seat"] for m in k["armor_moves"]], [2, 3])

    def test_preserve_jump(self):
        k = self.plan("蛮王藤甲", needs=["4:跳跃", "4:防雷", "1:保甲", "2:保甲", "3:保甲"])
        self.assertFalse(k["armor_moves"])
        self.assertEqual(k["remaining_armor"], ["蛮王藤甲"])

    def test_ordered_weapon_routes(self):
        for loot in (["真方天画戟", "红樱梨花枪"], ["红缨梨花枪", "真方天画戟"]):
            k = self.plan(*loot, needs=["2:子龙朱雀"])
            self.assertEqual(next(m for m in k["weapon_moves"] if m["item"] == "真方天画戟")["seat"], 4)
        k = self.plan("真方天画戟", needs=["2:子龙朱雀"], halberd_seat=2)
        self.assertIn("备用", k["weapon_moves"][0]["action"])

    def test_conflict_for_one_weapon(self):
        k = team.recommend(["血赵云", "关羽", "张飞"], seats=[1, 3, 4],
                           gear=["1:梨花枪:无甲", "3:初始:锁子甲", "4:初始:踏云天衣"],
                           ground=["方天画戟"], needs=["1:子龙朱雀", "4:破障"])["equipment"]
        self.assertEqual(k["weapon_moves"][0]["seat"], 4)

    def test_repeated_drop(self):
        k = self.plan("锁子甲", "锁子甲", needs=["4:跳跃"])
        self.assertEqual(len(k["armor_moves"]), 1)
        self.assertEqual(k["remaining_armor"], ["锁子甲"])

    def test_unknown_is_not_empty(self):
        k = team.recommend(self.roster, gear=self.gear[:-1],
                           ground=["反刃甲", "真方天画戟"])["equipment"]
        self.assertFalse(k["armor_ready"] or k["weapon_ready"])
        self.assertEqual(len(k["warnings"]), 2)
        self.assertFalse(k["weapon_moves"] or k["armor_moves"])
        self.assertIsNone(k["roster"][-1]["defense"])

    def test_choose_room_by_current_gear(self):
        cases = [("初始", "祝融神火弓", "left"), ("青龙偃月刀", "初始", "right")]
        for blade, bow, option in cases:
            k = team.recommend(["关羽", "黄忠"], gear=[f"1:{blade}:无甲", f"2:{bow}:无甲"],
                               side="wei", white="dam")
            self.assertEqual(k["selections"]["fifth"], option)
        override = team.recommend(["关羽", "黄忠"], ["凤翔烈阳刀"], side="wei", white="dam",
                                  gear=["1:青龙偃月刀:无甲", "2:初始:无甲"])
        self.assertEqual(override["selections"]["fifth"], "left")

    def test_opt_in_relay(self):
        squad = ["孔明", "血赵云", "黄忠", "张飞"]
        gear = ["1:初始:无甲", "2:初始:无甲", "3:初始:青铜甲", "4:初始:无甲"]
        args = dict(gear=gear, needs=["4:前排"])
        self.assertFalse(team.recommend(squad, **args)["equipment"]["armor_moves"])
        res = team.recommend(squad, **args, handoff=True)
        m = res["equipment"]["armor_moves"]
        self.assertEqual([(x["seat"], x["take"], x["release"]) for x in m],
                         [(3, None, "青铜甲"), (4, "青铜甲", None)])
        self.assertTrue(m[0]["drop_only"])
        self.assertIn("Start", team.human(res))
        res = team.recommend(squad, **args, handoff=True, ground=["青铜甲"])
        self.assertEqual(len(res["equipment"]["armor_moves"]), 1)
        self.assertEqual(res["equipment"]["armor_moves"][0]["seat"], 4)

    def test_relay_priority_and_keep(self):
        args = dict(team=self.roster[:3],
                    gear=["1:火扇:反刃甲", "2:梨花枪:明光铠", "3:初始:无甲"],
                    handoff=True)
        swap = team.recommend(**args, needs=["1:防火", "2:反伤"])["equipment"]
        self.assertEqual([r["planned_armor"] for r in swap["roster"]], ["明光铠", "反刃甲", "无甲"])
        even = team.recommend(**args, needs=["1:防火", "2:保甲"])["equipment"]
        self.assertFalse(even["armor_moves"])
        held = team.recommend(**args, needs=["1:反伤", "2:防火", "3:前排"])["equipment"]
        self.assertFalse(held["armor_moves"])

    def test_weapon_capacity_and_goals(self):
        k = self.plan("真方天画戟", space=["4:0", "2:1"], needs=["2:子龙朱雀"])
        self.assertEqual(k["weapon_moves"][0]["seat"], 2)
        self.assertIn("备用", k["weapon_moves"][0]["action"])
        self.assertIsNone(self.plan("真方天画戟", space=["4:0","2:0"])["weapon_moves"][0]["seat"])
        k = team.recommend(["张飞"], goals=["真方天画戟"], gear=["1:初始:无甲"],
                           ground=["丈八蛇矛", "真方天画戟"])["equipment"]
        self.assertEqual([(m["item"], m["seat"]) for m in k["weapon_moves"]],
                         [("真方天画戟", 1), ("丈八蛇矛", None)])
        k = team.recommend(["关羽", "张飞", "血赵云"], gear=["1:初始:无甲", "2:初始:无甲", "3:初始:无甲"],
                           ground=["真方天画戟", "红缨梨花枪", "丈八蛇矛"], goals=["真方天画戟"],
                           needs=["2:破障", "3:子龙朱雀"])["equipment"]
        self.assertEqual([r["seat"] for r in k["weapon_moves"]], [1, 2, 3])

    def test_equipped_goal_does_not_force_detour(self):
        k = team.recommend(["孔明", "黄忠"], ["天罡劈水扇", "天火双煞弓"],
                           gear=["1:冰扇:无甲", "2:初始:无甲"])
        self.assertEqual(k["selections"]["fifth"], "right")
        self.assertEqual(k["fulfilled"], ["天罡劈水扇"])
        self.assertFalse(k["missed"])
        self.assertNotIn("天罡劈水扇", [row["item"] for row in k["jobs"]])

    def test_current_drop_supersedes_route_job(self):
        item = "真方天画戟"
        k = team.recommend(self.roster, [item], gear=self.gear, ground=[item],
                           space=["4:0", "2:1"], needs=["2:子龙朱雀"])
        self.assertEqual(k["pending"], [item])
        self.assertEqual(set(k["fulfilled"]), {"五火神焰扇", "红缨梨花枪"})
        self.assertFalse(k["missed"])
        self.assertEqual(k["equipment"]["weapon_moves"][0]["seat"], 2)
        self.assertNotIn(item, [row["item"] for row in k["jobs"]])
        self.assertNotIn("按目标头像", team.human(k))
        self.assertFalse(any(item in row["purpose"] for row in k["supplies"]["reserves"]))

    def test_pending_is_not_equipped_or_a_reason_to_detour(self):
        for gear in (self.gear, self.gear[:-1]):
            k = team.recommend(self.roster, ["天罡劈水扇", "天火双煞弓"], gear=gear,
                               ground=["冰扇"], space=["1:0"])
            self.assertEqual(k["pending"], ["天罡劈水扇"])
            self.assertFalse(k["missed"])
            self.assertNotIn("天罡劈水扇", k["fulfilled"])
            self.assertFalse(any(m["seat"] for m in k["equipment"]["weapon_moves"]))
            self.assertEqual(k["selections"]["fifth"], "right")
            self.assertIn("地上待确认", team.human(k))

    def test_team_halberd_goal_and_personal_goal(self):
        item = "真方天画戟"
        gear = ["1:真方天画戟:无甲", "3:初始:无甲"]
        k = team.recommend(["血赵云", "张飞"], [item], seats=[1, 3], gear=gear)
        self.assertEqual(k["fulfilled"], [item])
        self.assertNotIn(item, [row["item"] for row in k["jobs"]])
        k = team.recommend(["血赵云", "张飞"], [item], seats=[1, 3], gear=gear, halberd_seat=3)
        self.assertNotIn(item, k["fulfilled"])
        self.assertNotIn(item, [row["item"] for row in k["jobs"]])
        self.assertEqual(k["held_elsewhere"], {item: 1})
        self.assertIn("指定给 3P", team.human(k))

    def test_reject_invalid_inputs(self):
        for kw in [{"gear": ["2:初始:无甲"]}, {"gear": ["1:红缨梨花枪:明光铠"]},
                   {"gear": ["1:长剑:乱码"]}, {"gear": ["1:长剑:明光铠"] * 2},
                   {"space": ["1:9"]}, {"space": ["2:0"]}, {"space": ["1:2", "1:1"]},
                   {"needs": ["1:子龙朱雀"]}, {"needs": ["1:随意"]},
                   {"ground": ["无甲"]}, {"ground": ["反刃甲"] * 9}]:
            with self.assertRaises(ValueError):
                team.recommend(["孔明"], **kw)

    def test_move_names_do_not_spend_or_request_inventory_items(self):
        plan = self.plan("红缨梨花枪", needs=["1:八阵图", "2:子龙朱雀"])
        self.assertEqual(plan["roster"][0]["needs"], ["八阵图"])
        self.assertEqual(plan["roster"][1]["needs"], ["子龙朱雀"])
        for word in ("朱雀", "朱雀鼎", "朱雀神器"):
            with self.subTest(word=word), self.assertRaisesRegex(ValueError, "子龙朱雀.*朱雀神器"):
                self.plan(needs=["2:" + word])
        with self.assertRaisesRegex(ValueError, "狂风术"):
            team.recommend(["赵云"], needs=["1:子龙朱雀"])
        with self.assertRaisesRegex(ValueError, "普通孔明"):
            team.recommend(["智孔明"], needs=["1:八阵图"])

    def test_legacy_input_and_panel_names(self):
        for item in ("朱雀鼎", "朱雀神器"):
            r = team.recommend(["孔明", "血赵云"], stock=["1:"+item+":1"],
                               goals=["真·方天画戟"], needs=["2:子龙朱雀"])
            self.assertEqual(r["supplies"]["inventory"], [dict(seat=1, item="朱雀神器", count=1)])
            self.assertIn("真方天画戟", [j["item"] for j in r["jobs"]])
        for item in ("朱雀", "子龙朱雀"):
            with self.assertRaisesRegex(ValueError, "朱雀神器.*子龙朱雀"):
                team.recommend(["血赵云"], stock=["1:"+item+":1"])

    def test_conservation_and_no_imaginary_swaps(self):
        for loot in itertools.combinations_with_replacement(
                ["反刃甲", "明光铠", "锁子甲", "蛮王藤甲", "天师道袍", "张鲁战袍"], 3):
            k = self.plan(*loot, needs=["2:反伤", "3:防偷", "4:跳跃"])
            pool = Counter(loot)
            worn = {p["seat"]: p["armor"] for p in k["roster"]}
            for step in k["armor_moves"]:
                self.assertGreater(pool[step["take"]], 0)
                pool[step["take"]] -= 1
                if step["release"]:
                    self.assertEqual(worn[step["seat"]], step["release"])
                    pool[step["release"]] += 1
                worn[step["seat"]] = step["take"]
            self.assertEqual(+pool, Counter(k["remaining_armor"]))
            self.assertEqual(list(worn.values()), [p["planned_armor"] for p in k["roster"]])


if __name__ == "__main__":
    unittest.main()
