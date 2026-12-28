"""Check the published one-credit records without a ROM, emulator, or local run files."""
from hashlib import sha256
import json
from pathlib import Path
import unittest

if __package__:
    from . import defense, live_pack, pgm, reactions, selection, solo_counsel as advice
else:
    import defense
    import live_pack
    import pgm
    import reactions
    import selection
    import solo_counsel as advice

ASSETS = Path(__file__).resolve().parents[2]/"assets"
ROSTER = reactions.PLAYER_ROLES
EXPECTED = {(mode, i) for mode in ("N", "R") for i in range(18)}


class Records(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = json.loads((ASSETS/"solo-results.json").read_text(encoding="utf-8"))
        cls.runs = cls.book["runs"]

    def test_one_result_per_mode_and_portrait(self):
        self.assertEqual(len(ROSTER), 18)
        self.assertEqual(len(self.runs), len(EXPECTED))
        self.assertEqual({(v["mode"], v["portrait"]) for v in self.runs}, EXPECTED)
        self.assertEqual(self.book["codes"], list(selection.ITEMS))
        self.assertEqual(self.book["players"], 1)
        self.assertEqual(self.book["cabinet"], "China 204")
        self.assertEqual({p.stem for p in (ASSETS/"solo").glob("*.json")},
                         {f"{m}-{ROSTER[i]}" for m, i in EXPECTED})
        for mode in ("N", "R"):
            groups = [[v["portrait"] for v in self.runs if v["batch"] == k and v["mode"] == mode]
                      for k in range(1, 6)]
            self.assertEqual(list(map(len, groups)), [4, 4, 4, 4, 2])

    def test_independent_start_and_bonus(self):
        for row in self.runs:
            with self.subTest(mode=row["mode"], name=row["name"]):
                self.assertEqual((row["credits"], row["starting_lives"], row["restores"]), (1, 2, 0))
                self.assertEqual(row["audit"]["cold_runs"], 2)
                self.assertRegex(row["audit"]["buttons_sha256"], "^[a-f0-9]{64}$")
                self.assertGreater(row["audit"]["comparisons"], 0)
                result = row["completion"]
                self.assertIn(set(result["defeated"]), ({"孙权", "曹操"}, {"真吕布"}))
                self.assertLess(max(result["defeated"].values()), result["scoreboard"])
                self.assertLess(result["scoreboard"], result["settled"])
                self.assertLessEqual(result["settled"] - row["opening"], 240_000)
                self.assertGreater(min(result["hp"], result["lives"], result["bonus"]), 0)
                self.assertEqual(result["score_before_bonus"] + result["bonus"], result["total"])
                self.assertLessEqual(row["ally_hp_lost"], row["hp_lost"])
                self.assertLessEqual(row["ally_hp_drops"], row["hp_drops"])

    def test_only_bottles_in_inventory_can_refill_the_meter(self):
        for row in self.runs:
            with self.subTest(row=row["name"], mode=row["mode"]):
                stock = picked = used = last = 0
                water = row["dragon_water"]
                for step in water["events"]:
                    if "pickup_by" in step:
                        self.assertGreater(step["pickup_by"], last)
                        self.assertGreater(step["stock"], stock)
                        picked += step["stock"] - stock
                        last = step["pickup_by"]
                    else:
                        self.assertGreater(stock, 0)
                        self.assertEqual(step["stock"], stock - 1)
                        self.assertIn(step["from_bars"], range(5))
                        self.assertGreater(step["use_key"], last)
                        self.assertIn(step["refill"] - step["use_key"], range(1, 14))
                        last = step["refill"]
                        used += 1
                    stock = step["stock"]
                self.assertLess(last, row["completion"]["settled"])
                self.assertEqual((picked, used, stock), (water["picked"], water["used"], water["left"]))
                self.assertEqual(picked, used + stock)

    def test_route_and_holdings(self):
        for row in self.runs:
            with self.subTest(mode=row["mode"], name=row["name"]):
                route = row["route"]
                self.assertEqual([v["chapter"] for v in route["chapters"]], list(range(1, 7)))
                self.assertIn(route["chapters"][4]["branch"], ("魏", "吴"))
                frames = [v["frame"] for v in route["chapters"]]
                self.assertEqual(sorted(set(frames)), frames)
                self.assertGreaterEqual(frames[0], row["opening"])
                self.assertLess(frames[-1], min(row["completion"]["defeated"].values()))
                for weapon in route["weapons"]:
                    self.assertIn(weapon["id"], live_pack.NAMES)
                high = {}
                for item in route["inventory_highs"]:
                    code = item["id"]
                    self.assertEqual(item["name"], live_pack.NAMES[code])
                    self.assertGreater(item["count"], high.get(code, 0))
                    high[code] = item["count"]

    def test_solo_kongming_confirms_the_pickup_and_fan_drop_in_both_modes(self):
        for row in self.runs:
            if row["portrait"] not in (5, 14):
                self.assertNotIn("red_blade", row)
                continue
            with self.subTest(mode=row["mode"], name=row["name"]):
                proof = row["red_blade"]
                route = row["route"]
                self.assertEqual(route["chapters"][4]["branch"], "吴")
                self.assertEqual(route["weapons"][-1]["id"], "0x0262")
                timeline = [route["chapters"][3]["frame"], proof["blade_floor"],
                            proof["blade_bag"], proof["blade_equipped"],
                            proof["fan_out"], route["chapters"][4]["frame"]]
                self.assertEqual(sorted(set(timeline)), timeline)
                self.assertLess(proof["blade_equipped"], proof["fan_floor"])
                self.assertLessEqual(abs(proof["fan_out"] - proof["fan_floor"]), 32)

    def test_choices_match_the_verified_roster_and_only_emit_battle_actions(self):
        checked = set()
        for row in self.runs:
            with self.subTest(mode=row["mode"], name=row["name"]):
                i = row["portrait"]
                mode, role = row["mode"], ROSTER[i]
                self.assertEqual(role, row["role"])
                self.assertEqual(row["name"], ("普通" if i < 9 else "") + defense.ROLES[role])
                profile = ASSETS/"solo"/f"{mode}-{role}.json"
                digest = sha256(profile.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                self.assertEqual(digest, row["audit"]["profile_sha256"])
                ctrl = advice.Counsel(mode)
                ctrl.read(role)
                self.assertTrue(ctrl.lookup)
                self.assertEqual(len(ctrl.lookup), row["choices"]["distinct"])
                self.assertGreaterEqual(row["choices"]["uses"], len(ctrl.lookup))
                for sample, move in ctrl.lookup.items():
                    self.assertGreater(min(sample[5], sample[7]), 0)
                    self.assertEqual(bool(sample[9]), sample[12] != -1 and sample[14] > 0)
                    unit = next((k for k, v in advice.ALLIES.items() if v[0] == sample[8]), role)
                    if move in advice.ARCHERY:
                        self.assertEqual((unit, sample[:2], sample[8], sample[12]),
                                         (14, (5, 0), "0x0246", 39))
                    if move in advice.LIGHTNING:
                        self.assertIn(advice.storm_tap(sample), (pgm.UP, pgm.LEFT, pgm.RIGHT))
                        self.assertEqual(sample[:2], (6, 2))
                        self.assertEqual(sample[12], 44)
                        self.assertEqual(len(sample), advice.WITH_POSE)
                        self.assertTrue(-110 <= sample[16] <= -35)
                        self.assertGreater(sample[14], 1)
                    if move in advice.CRANE.values():
                        self.assertEqual(move, advice.CRANE.get(unit))
                        self.assertEqual((sample[:2], sample[8], sample[12]),
                                         ((6, 2), "0x0254", 44))
                        self.assertGreater(sample[6], 0)
                        self.assertGreater(sample[14], 1)
                        self.assertLessEqual(-110, sample[16])
                        self.assertLessEqual(sample[16], -35)
                    if move in advice.DIAO_EVASION:
                        self.assertIn(unit, (6, 17))
                    duration = 31 if move in advice.ARCHERY else 30
                    if (unit, move) in checked:
                        continue
                    checked.add((unit, move))
                    for direction in (pgm.LEFT, pgm.RIGHT):
                        for age in range(duration):
                            key = advice.option(move, age, direction, unit)
                            if key is not None:
                                self.assertIs(type(key), int)
                                self.assertFalse(key & (pgm.COIN | pgm.START | pgm.D))
                        self.assertIsNone(advice.option(move, duration, direction, unit))


if __name__ == "__main__":
    unittest.main()
