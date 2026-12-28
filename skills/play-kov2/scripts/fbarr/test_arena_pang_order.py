"""Offline evidence checks for a blinking order next to a visible bottle."""

import unittest

if __package__:
    from .arena_balance import A, B, D, HEROES, REFILL, WATER, Balance
else:
    from arena_balance import A, B, D, HEROES, REFILL, WATER, Balance


FIRST, SECOND = "0x022E", "0x0232"


def case(fault="", *, confirmed=False, until=21, initial=500, mirror=1):
    # The scene is displaced from the recorded coordinates. Only the relative
    # timing, posture, floor pattern and inventory transitions should matter.
    roles = (43, 37) if fault != "other_pair" else (39, 31)
    budget = Balance(roles)
    hero = 7 if fault != "other_hero" else 16
    x, y = 214, 158
    old = {"0x022D": 4, WATER: 5, "0x0236": 9, "0x0235": 9, FIRST: 8, SECOND: 6}
    if fault == "cap":
        old["0x0236"] = 8
    new = {**old, FIRST: 9, SECOND: 7}
    if fault == "partial":
        new[SECOND] -= 1
    if fault == "extra":
        new[SECOND] += 1
    if fault == "new_seal":
        new["0x0231"] = 1
    if fault == "water":
        new[WATER] += 1

    def order(dx, dy):
        return dict(kind=REFILL, center_x=x + mirror * dx, lane_y=y + dy)

    for t in range(-2, until + 1):
        if fault == "gap" and t == 7:
            continue
        pose = 0x17A75B
        if 2 <= t < 8:
            pose = 0x181A03
        if 8 <= t < 13:
            pose = 0x181B8D
        if t >= 14:
            pose = 0x17A88B
        pad = A if 0 <= t < 4 and fault != "no_A" else 0
        if t == 5 and fault == "extra_A":
            pad = A  # Dark icon. A second press must cancel this proof.
        if t == 6:
            pad = {"visible_A": A, "jump": B, "use": D}.get(fault, 0)
        bag = old if t < 13 or (fault == "flicker" and t == 18) else new
        items = [dict(slot=i, id=code, count=count) for i, (code, count) in enumerate(bag.items(), 1)]
        if fault == "swap" and t >= 13:
            items[-1]["slot"], items[-2]["slot"] = items[-2]["slot"], items[-1]["slot"]
        score = 30000 + (10000 if t >= 13 else 0)
        if fault == "score" and t >= 13:
            score -= 5000
        if fault == "early" and t == 12:
            score += 10000
        p = dict(
            character_id=hero,
            position_valid=True,
            lives_with_current=1,
            center_x=x - (mirror * 8 if 8 <= t < 13 else 0),
            lane_y=y,
            shape=pose,
            score=score,
            hp_pixels=42,
            gauge_full=2,
            gauge_pixels=31,
            panel_closed=True,
            inventory_slot_count=len(items),
            item_candidates=items,
            selected_slot=2,
            hud_item_id=WATER,
            hud_item_count=bag[WATER],
            weapon_id_hint="0x0251",
        )
        if fault == "wrong_icon":
            p["selected_slot"] = 1
        combat = {
            28: dict(role=roles[0], form=roles[0], hp=0),
            29: dict(role=roles[1], form=roles[1], hp=0),
            36: dict(role=HEROES[hero], form=HEROES[hero], hp=42),
        }
        drops = [] if fault == "no_neighbor" else [order(72, 22)]
        if not (fault == "bottle_missing" or (fault == "bottle_blink" and t == 17)):
            drops.append(dict(kind="inventory", item_id=WATER, center_x=x + 3, lane_y=y))
        if (t < 13 and t % 4 >= 2 and fault != "no_order" and not (fault == "blink" and t == 6)) or (
            fault == "returns" and t == 19
        ):
            drops.append(order(-39 if fault == "far" else -21, 16 if fault == "lane" else 8))
            if fault == "duplicate":
                drops.append(drops[-1].copy())
            if fault == "second_loss":
                drops.append(order(14, 7))
        s = dict(
            chapter_signal=8,
            players={1: p},
            pause_combat=False,
            position_suspended=False,
            camera=dict(x=91, y=15),
            drops=drops,
            enemies=[],
        )
        if t == 6:
            if fault == "threat":
                s["hit_labels"] = [1]
            if fault == "enemy":
                combat[28]["hp"] = 1
            if fault == "camera":
                s["camera"]["x"] -= 1
            if fault == "actor":
                combat[30] = dict(role=23, form=23, hp=0)
            if fault == "panel":
                p["open_panel"] = "items"
            if fault == "weapon":
                p["weapon_id_hint"] = "0x0253"
            if fault == "pose":
                p["shape"] = 0x181B8D
            if fault == "hp":
                p["hp_pixels"] = combat[36]["hp"] = 38
            if fault == "meter":
                p["gauge_pixels"] += 1
        if fault == "movement" and t == 18:
            p["center_x"] += 11
        receipts = []
        if confirmed and t == 13:
            receipts.append(
                dict(
                    event="实收",
                    seat=1,
                    frame=initial + t,
                    start=initial,
                    item=REFILL,
                    before=old,
                    after=new,
                    gains={FIRST: 1, SECOND: 1},
                    xy=[x - 21 + 91, y + 8 + 15],
                )
            )
        budget.observe(initial + t, s, combat, pad, receipts=receipts, post=fault != "battle")
    return budget.report()


class OrderProof(unittest.TestCase):
    def test_first_dark_then_three_flashes_and_two_missed_cycles(self):
        for direction in (1, -1):
            report = case(initial=890, mirror=direction)
            self.assertTrue(report["consistent"])
            self.assertEqual(report["orders"], 1)
            self.assertEqual(report["seal_gains"], {FIRST: 1, SECOND: 1})
            self.assertEqual((report["picked"], report["new_seals"], report["used"]), (0, 0, 0))
            self.assertEqual(report["water_end"], 5)
            (event,) = report["events"]
            self.assertEqual((event["start"], event["frame"], event["confirmed"]), (890, 903, 911))
            self.assertEqual(event["xy"], [214 - 21 * direction + 91, 158 + 8 + 15])

    def test_no_credit_until_end_of_followup(self):
        for end in (13, 16, 20):
            report = case(until=end)
            self.assertEqual(report["orders"], 0)
            self.assertFalse(report["consistent"])
            self.assertIsNotNone(report["pickup_pending"])

    def test_real_receipt_keeps_precedence(self):
        report = case(confirmed=True)
        self.assertTrue(report["consistent"])
        self.assertEqual(report["orders"], 1)
        (event,) = report["events"]
        self.assertEqual((event["frame"], event["source"]), (513, "receipt"))
        self.assertNotIn("confirmed", event)

    def test_new_press_on_lit_icon_stays_with_the_ordinary_tracker(self):
        report = case("visible_A")
        self.assertTrue(report["consistent"])
        (event,) = report["events"]
        self.assertEqual((event["start"], event["frame"], event["source"]), (506, 513, "A"))
        self.assertNotIn("confirmed", event)

    def test_ambiguous_gain_never_counted_as_order(self):
        for fault in (
            "other_pair",
            "other_hero",
            "cap",
            "partial",
            "extra",
            "new_seal",
            "water",
            "gap",
            "no_A",
            "extra_A",
            "jump",
            "use",
            "flicker",
            "swap",
            "score",
            "early",
            "no_neighbor",
            "bottle_missing",
            "bottle_blink",
            "no_order",
            "blink",
            "returns",
            "far",
            "lane",
            "duplicate",
            "second_loss",
            "threat",
            "enemy",
            "camera",
            "actor",
            "panel",
            "pose",
            "hp",
            "meter",
            "movement",
            "weapon",
            "wrong_icon",
            "battle",
        ):
            with self.subTest(fault=fault):
                report = case(fault)
                self.assertFalse(report["consistent"])
                self.assertEqual((report["orders"], report["seal_gains"]), (0, {}))
                self.assertTrue(any(e["event"] == "stock_unconfirmed" for e in report["unknown"]))


if __name__ == "__main__":
    unittest.main()
