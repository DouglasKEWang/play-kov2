"""The lookup can run without a game or credentials."""
import io
import json
import unittest
from contextlib import redirect_stdout

import challenge_profile as profiles
from challenge_plan import SINGLE, prepare
from fbarr.boss_guard import NAMES, GRID
from fbarr.boss_openings import OPENINGS


class Catalog(unittest.TestCase):
    def test_grid_and_openings(self):
        data = profiles.catalog()["bosses"]
        self.assertEqual(len(data), 23)
        self.assertEqual(len({r["role"] for r in data}), 23)
        for row, ids in enumerate(GRID, 1):
            for col, role in enumerate(ids, 1):
                record = profiles.find(role=role, form=role)
                name = NAMES[role]
                self.assertEqual(profiles.find(name=name), record)
                self.assertEqual(record["menu"], [row, col])
                hp, first, ending, _ = OPENINGS[role]
                self.assertEqual(record["hp"], hp)
                self.assertEqual(record["opening"], dict(idle_first_loss_frames=first, counter_damage=hp-ending))
                self.assertEqual(record["trial"]["received"]["神龙古水"], SINGLE[name])

    def test_ground_is_not_a_receipt(self):
        rows = [profiles.find(name=n) for n in SINGLE]
        for k, floor, bag in (("神龙古水", 24, 24), ("薤叶芸香", 20, 20), ("军令状", 40, 18)):
            self.assertEqual(sum(t["trial"]["ground"][k] for t in rows), floor)
            self.assertEqual(sum(t["trial"]["received"][k] for t in rows), bag)
        for entry in rows:
            sample = entry["trial"]
            bag = sample["received"]
            if sample["seal_item"]:
                self.assertEqual(bag["令牌最终次数"], 1 + bag["军令状"])
            self.assertLessEqual(bag["军令状"], sample["ground"]["军令状"])
        better = [t for t in rows if "additional_pickup" in t]
        self.assertEqual({t["name"] for t in better}, {"曹操", "徐晃", "许褚", "牛金", "周泰"})
        for row in better:
            self.assertEqual(row["trial"]["received"]["令牌最终次数"], 3)
            self.assertEqual(row["additional_pickup"]["令牌最终次数"], 4)
        book, _ = prepare(["曹操"], [2, 3], [])
        self.assertEqual(book.report()["bottles_picked"], 0)

    def test_extras_and_form_mismatch(self):
        self.assertEqual(profiles.find(name="吕布"), profiles.find(role=40, form=40))
        self.assertEqual(profiles.find(role=42, form=42)["trial"]["seal_item"], "0x0239")
        self.assertIsNone(profiles.find(name="真吕布")["trial"]["seal_item"])
        self.assertEqual(profiles.find(name="普通吕布")["elements"]["ice64"], 16)
        self.assertEqual(profiles.find(name="步战孟优")["hp"], 352)
        self.assertEqual(profiles.find(name="骑象孟优")["hp"], 704)
        for bad in (dict(name="孟优"), dict(role=42, form=5), dict(role=64),
                    dict(role=45, name="步战孟优"), {}):
            with self.assertRaises(ValueError):
                profiles.find(**bad)

    def test_player_readings_and_enemy_separation(self):
        heroes = profiles.catalog()["heroes"]
        self.assertEqual(len(heroes), 18)
        self.assertEqual({p["character_id"] for p in heroes}, set(range(18)))
        self.assertEqual(len({p["role"] for p in heroes}), 18)
        doc = (profiles.DATA.parents[1] / "references" / "challenge-players.md").read_text("utf-8")
        for p in heroes:
            self.assertEqual((p["hp"], p["gauge_full"], p["lives_with_current"]), (128, 5, 1))
            self.assertTrue(p["starting_weapon"]["swap_verified"])
            self.assertEqual(p["armor"], [])
            self.assertIn("|" + p["name"] + "|", doc)
        self.assertEqual(profiles.hero("普通孙权")["hp"], 128)
        self.assertEqual(profiles.find(name="孙权")["hp"], 1408)
        self.assertEqual(profiles.hero("血赵云")["starting_weapon"]["name"], "长枪")
        with self.assertRaises(ValueError):
            profiles.hero("孙权")

    def test_initial_item_damage_and_paired_observations(self):
        data = json.loads(profiles.DATA.with_name("item-trials.json").read_text("utf-8"))
        heroes = {p["name"]: p for p in profiles.catalog()["heroes"]}
        entries = data["profiles"]
        self.assertEqual(len(entries), 18)
        self.assertEqual({p["name"] for p in entries}, set(heroes))
        self.assertEqual(data["opponents"], ["夏侯惇", "程昱"])
        fields = data["sample_fields"]
        doc = (profiles.DATA.parents[1] / "references" / "item-trials.md").read_text("utf-8")
        spent = 0
        for p in entries:
            hero = heroes[p["name"]]
            self.assertEqual(p["role"], hero["role"])
            self.assertEqual((p["item"], p["count"]),
                             (hero["inventory"][0]["name"], hero["inventory"][0]["count"]))
            self.assertEqual(len(p["samples"]), 10)
            obs = [dict(zip(fields, row, strict=True)) for row in p["samples"]]
            self.assertEqual(len({r["offset"] for r in obs}), 10)
            for r in obs:
                spent += r["spent"]
                self.assertIn(r["spent"], (0, 1))
                if not r["spent"]:
                    self.assertEqual(r["xiahou_hp_loss"] + r["chengyu_hp_loss"], 0)
            proof = p["frame_test"]
            target = next(r for r in obs if r["offset"] == proof["offset"])
            losses = proof["target_hp_losses"]
            self.assertEqual(sum(value for at, value in losses), target["xiahou_hp_loss"])
            self.assertLess(proof["inventory_decreased_at"], losses[0][0])
            columns = [p["name"], p["item"], f"+{proof['inventory_decreased_at']}",
                       f"+{losses[0][0]}", *(str(r["xiahou_hp_loss"] or "·") for r in obs[1:8]),
                       f"{target['self_hp_loss']} / {target['idle_self_hp_loss']}"]
            self.assertIn("| " + " | ".join(columns) + " |", doc)
        self.assertEqual(spent, 167)
        for i in range(8):
            self.assertEqual(len({tuple(p["samples"][i][:7]) for p in entries}), 1)
            self.assertTrue(all(p["samples"][i][6] == 1 for p in entries))

    def test_throw_profiles_and_cli_do_not_mix_seats(self):
        all_heroes = profiles.catalog()["heroes"]
        roster = {p["name"]: p for p in all_heroes}
        for p in all_heroes:
            results = profiles.item_trials(p["name"])
            self.assertEqual(results["damage"]["players"], 1)
            self.assertEqual(results["throws"]["players"], 2)
            self.assertEqual(results["throws"]["seat"], 2)
            test = results["throws"]["profile"]
            self.assertEqual(test["role"], p["role"])
            items = test["items"]
            self.assertEqual(set(items), {"火焰弹", "金珠", "铁莲花", "烟雾弹"})
            for name, row in items.items():
                src = p if row["source"] == "自带" else roster[row["source"]]
                stock = src["inventory"][0]
                self.assertEqual(stock["name"], name)
                self.assertEqual(row["stock"], [stock["count"], stock["count"] - 1])
                self.assertGreater(row["spent_at"], 0)
            scholar = p["name"] in {"普通孔明", "智孔明", "普通庞统", "隐庞统"}
            self.assertEqual(test["group"], "文官" if scholar else "武将")
            self.assertEqual(items["铁莲花"]["directions"], 6 if scholar else 8)
            self.assertEqual(items["金珠"]["relative_y"], [0, 0, 0] if scholar else [0, 8, 16])
            for item in ("火焰弹", "烟雾弹"):
                effects = items[item]
                self.assertEqual(len(effects["effect_centers_dx"]), 1 if scholar else 3)
                self.assertEqual(len(effects["effect_frames"]), len(effects["effect_centers_dx"]))
                self.assertLess(effects["spent_at"], effects["effect_frames"][0])
        with self.assertRaises(ValueError):
            profiles.item_trials("孙权")
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(profiles.main(["--items", "血赵云"]), 0)
        self.assertEqual(json.loads(buf.getvalue()), profiles.item_trials("血赵云"))

    def test_unarmored_jump_is_specific_to_the_variant(self):
        data = profiles.catalog()["heroes"]
        found = set()
        for hero in data:
            jumps = hero["unarmored_jump"]
            count = jumps["observed_jumps"]
            self.assertIn(count, (1, 3))
            for field in ("r_peak_by_jump_count", "r_landing_by_jump_count"):
                values = jumps[field]
                self.assertEqual(len(values), count)
                self.assertEqual(values, sorted(set(values)))
            if count == 3:
                found.add(hero["name"])
        self.assertEqual(found, {"普通貂蝉", "伪貂蝉", "普通马超", "锦马超", "血赵云"})
        self.assertEqual(profiles.hero("普通赵云")["unarmored_jump"]["observed_jumps"], 1)
        self.assertEqual(profiles.hero("血赵云")["unarmored_jump"]["r_peak_by_jump_count"], [83, 142, 220])

    def test_portable_roster_carries_the_same_evidence(self):
        ref = profiles.DATA.parents[1] / "references"
        page = (ref / "challenge.html").read_text("utf-8")
        tag = '<script type="application/json" id="data">'
        self.assertEqual(page.count(tag), 1)
        embedded = json.loads(page.split(tag, 1)[1].split("</script>", 1)[0])
        throws = json.loads(profiles.DATA.with_name("item-throws.json").read_text("utf-8"))
        self.assertEqual(embedded["throws"], throws)
        for field in ("game", "mode", "bosses", "heroes"):
            self.assertEqual(embedded[field], profiles.catalog()[field])
        evidence = (ref / "challenge-extra.md").read_text("utf-8")
        self.assertEqual(len(embedded["trials"]), 4)
        for _, _, score, _ in embedded["trials"]:
            self.assertIn(score, evidence)
        self.assertIn("default-src 'none'", page)
        self.assertNotIn("<script src=", page)

    def test_cli_and_markdown_match(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(profiles.main(["--all"]), 0)
        doc = (profiles.DATA.parents[1] / "references" / "challenge-bosses.md").read_text("utf-8")
        for row in json.loads(buf.getvalue())["bosses"]:
            name = row["name"]
            self.assertIn(f"### {name}\n", doc)
            self.assertIn("[{}](#{})".format(name, name), doc)
            line = next(t for t in doc.splitlines() if t.startswith("|") and f"[{name}]" in t)
            self.assertIn(f"| {row['hp']:,} |", line)
            self.assertIn(" / ".join(map(str, row["elements"].values())), line)
            if row["menu"]:
                trial = row["trial"]
                self.assertIn("| {} | {} | {} / {} |".format(
                    trial["ground"]["神龙古水"], trial["ground"]["薤叶芸香"],
                    trial["ground"]["军令状"], trial["received"]["军令状"]), line)


if __name__ == "__main__":
    unittest.main()
