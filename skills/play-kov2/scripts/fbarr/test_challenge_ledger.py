"""Inventory and gauge accounting in the China 204 challenge."""
import unittest

if __package__:
    from .challenge_ledger import FightBudget, WATER
else:
    from challenge_ledger import FightBudget, WATER


def wallets(*levels):
    players = {}
    for i, n in enumerate(levels, 1):
        bag = [{"id": "0x022A", "count": 3}]
        if n:
            bag.append({"id": WATER, "count": n})
        players[i] = dict(item_candidates=bag, inventory_slot_count=len(bag), panel_closed=True)
    return dict(players=players)


class FightBudgetTest(unittest.TestCase):
    def test_priority_is_shared_not_one_bottle_per_person(self):
        for n in (1, 2, 3, 4):
            seats = list(range(1, n+1))
            ledger = FightBudget("曹仁", seats, expected_water=1)
            ledger.spend(1, 4)
            proposals = [(i, 1) for i in reversed(seats)]
            self.assertEqual(ledger.propose(dict.fromkeys(seats, 5), proposals), {n: 1})
            self.assertEqual(ledger.spent, 4)
            ledger.spend(n, 1)
            self.assertEqual(ledger.propose(dict.fromkeys(seats, 5), proposals), {})
            self.assertEqual(ledger.report()["margin"], -5)
            before = wallets(*([0]*n))
            after = wallets(*([0]*(n-1)+[1]))
            self.assertEqual(ledger.pickup("曹仁-水1", WATER, n, before, after), 1)
            self.assertEqual(ledger.report()["result"], "持平")
            ledger.spend(1, 1)
            self.assertEqual(ledger.report()["margin"], -1)

    def test_only_one_own_full_bar_may_be_spent_when_no_water_expected(self):
        ledger = FightBudget(["夏侯惇", "程昱"], (1, 2, 3, 4))
        self.assertEqual(ledger.propose({1: 4, 2: 5, 3: 5}, [(1, 1), (2, 1), (3, 2), (4, 1)]), {2: 1})
        self.assertEqual(ledger.report()["margin"], 0)
        ledger.spend(2, 1)
        self.assertEqual(ledger.report()["margin"], -1)
        self.assertEqual(ledger.propose({2: 4}, [(2, 1)]), {})

    def test_only_proven_inventory_increase_counts(self):
        ledger = FightBudget(("夏侯惇", "徐晃"), (1, 2))
        old = wallets(8, 1)
        # A transfer, a capped pickup granting points, or a reappearance never earns water.
        self.assertEqual(ledger.pickup("1", WATER, 1, old, wallets(9, 0)), 0)
        self.assertEqual(ledger.pickup("2", WATER, 1, wallets(9, 0), wallets(9, 0)), 0)
        self.assertEqual(ledger.pickup("3", WATER, 1, old, wallets(9)), 0)
        ambiguous = wallets(9, 1)
        ambiguous["players"][1]["open_panel"] = "items"
        self.assertEqual(ledger.pickup("4", WATER, 1, old, ambiguous), 0)
        self.assertEqual(ledger.pickup("4", WATER, 1, old, wallets(9, 1)), 1)
        self.assertEqual(ledger.pickup("4", WATER, 1, old, wallets(9, 1)), 0)
        self.assertEqual(ledger.pickup("4", WATER, 2, old, wallets(8, 2)), 0)
        self.assertEqual(ledger.report()["covered_bars"], 5)

    def test_two_players_pick_two_bottles_on_the_same_frame(self):
        ledger = FightBudget("徐晃", (1, 2))
        before, after = wallets(0, 0), wallets(1, 1)
        self.assertEqual(ledger.pickup("left", WATER, 1, before, after), 1)
        self.assertEqual(ledger.pickup("right", WATER, 2, before, after), 1)
        self.assertEqual(ledger.report()["covered_bars"], 10)

    def test_drinking_and_seal_pickups_are_separate(self):
        ledger = FightBudget("牛金", [1], expected_water=2)
        ledger.spend(1, 4)
        self.assertEqual(ledger.pickup("a", WATER, 1, wallets(0), wallets(1)), 1)
        ledger.drink(1, 1, 5)
        before = wallets(0)
        p = before["players"][1]
        p["item_candidates"].append({"id": "0x0231", "count": 1})
        p["inventory_slot_count"] += 1
        self.assertEqual(ledger.pickup("seal", "0x0231", 1, wallets(0), before), 1)
        self.assertEqual(ledger.report()["margin"], 1)
        ledger.pickup("b", WATER, 1, wallets(0), wallets(1))
        self.assertEqual(ledger.report()["margin"], 6)
        self.assertEqual(ledger.report()["seats"][1]["actual_water_gain"], 4)

    def test_missing_slot_is_only_explained_by_a_verified_zero_use_seal(self):
        ledger = FightBudget("孙权", (1,))
        before, after = wallets(3), wallets(4)
        for state in (before, after):
            state["players"][1]["inventory_slot_count"] += 1
        self.assertEqual(ledger.pickup("a", WATER, 1, before, after), 0)
        for state in (before, after):
            state["players"][1]["spent_seals"] = [dict(id="0x0231", slot=3, count=0)]
        self.assertEqual(ledger.pickup("a", WATER, 1, before, after), 1)
        self.assertEqual(ledger.report()["seats"][1]["items"], {WATER: 1})
        before["players"][1]["spent_seals"][0]["count"] = 2
        self.assertEqual(ledger.pickup("b", WATER, 1, before, after), 0)

    def test_avoid_repeated_full_seat_exceptions_in_the_same_batch(self):
        ledger = FightBudget("孟获", (1, 2, 3))
        self.assertEqual(ledger.propose({1: 5, 2: 5, 3: 5}, [(3, 1), (1, 1), (2, 1)]), {3: 1})
        self.assertEqual(ledger.report()["team_spent"], 0)

    def test_one_physical_jar_cannot_be_credited_as_two(self):
        ledger = FightBudget("许褚", (1,))
        self.assertEqual(ledger.pickup("single", WATER, 1, wallets(2), wallets(4)), 0)
        self.assertEqual(ledger.report()["covered_bars"], 0)

    def test_first_drink_then_claim_at_capacity_only_the_new_jar_counts(self):
        ledger = FightBudget("黄盖", (1,), expected_water=2)
        ledger.spend(1, 5)
        self.assertEqual(ledger.pickup("one", WATER, 1, wallets(8), wallets(9)), 1)
        self.assertEqual(ledger.pickup("overflow", WATER, 1, wallets(9), wallets(9)), 0)
        ledger.drink(1, 0, 5, pixels_before=25, pixels_after=64)
        self.assertEqual(ledger.report()["margin"], 0)
        self.assertEqual(ledger.report()["bottles_used"], 1)
        self.assertEqual(ledger.report()["actual_water_gain"], 4 + 39/64)
        self.assertEqual(ledger.pickup("two", WATER, 1, wallets(8), wallets(9)), 1)
        self.assertEqual(ledger.report()["margin"], 5)
        with self.assertRaises(ValueError):
            ledger.drink(1, 3, 5, pixels_before=64)

    def test_lubu_exceptions_still_report_spending(self):
        for name in ("吕布", "真吕布", "普通吕布"):
            ledger = FightBudget(["骑象孟优", name], [1, 3])
            self.assertEqual(ledger.propose({1: 2, 3: 0}, [(1, 2), (3, 1)]), {1: 2})
            ledger.spend(1, 2)
            self.assertEqual(ledger.report()["team_spent"], 2)
            self.assertIsNone(ledger.report()["margin"])

    def test_direct_pickup_and_recovery_from_a_missing_sprite(self):
        book = FightBudget(("曹仁", "张辽"), [1, 2, 3, 4])
        start, first = wallets(0, 0, 0, 0), wallets(1, 0, 0, 0)
        missing, end = wallets(1), wallets(1, 1, 1, 1)
        # A jar can land in a bag before its ground tile is ever drawn.
        self.assertEqual(book.pickup("first", WATER, 1, start, first), 1)
        for seat in (2, 3, 4):
            receipt = f"second-{seat}"
            for a, b in ((first, missing), (missing, end)):
                self.assertEqual(book.pickup(receipt, WATER, seat, a, b), 0)
            self.assertEqual(book.pickup(receipt, WATER, seat, first, end), 1)
            self.assertEqual(book.pickup(receipt, WATER, seat, first, end), 0)
        self.assertEqual(book.report()["covered_bars"], 20)
        self.assertEqual(book.report()["actual_water_gain"], 0)

    def test_incomplete_bag_or_bad_input(self):
        ledger = FightBudget("牛金", [2])
        partial = wallets(1, 1)
        partial["players"][2]["inventory_slot_count"] = 3
        self.assertEqual(ledger.pickup("a", WATER, 2, wallets(1, 0), partial), 0)
        for seats in ([], [1, 1], [True], [0], [5]):
            with self.assertRaises(ValueError):
                FightBudget("牛金", seats)
        for args in ((1, 1), (2, 0), (2, -1), (True, 1), (2, True)):
            with self.assertRaises(ValueError):
                ledger.spend(*args)
        with self.assertRaises(ValueError):
            ledger.propose({2: 5}, [(2, 1), (2, 1)])
        with self.assertRaises(ValueError):
            ledger.drink(2, 5, 2)


if __name__ == "__main__":
    unittest.main()
