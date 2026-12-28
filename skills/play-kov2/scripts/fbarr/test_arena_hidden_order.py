"""One visible order next to Zhang He's untouched seal. No replay or external data."""

import unittest

if __package__:
    from .arena_balance import A, B, D, HEROES, REFILL, WATER, Balance
else:
    from arena_balance import A, B, D, HEROES, REFILL, WATER, Balance


ZHANG = "0x0233"
CHARGES = {"0x0234": 1, "0x023A": 1, "0x0230": 1}


def observe_order(fault="", *, start=310, camera=(70, 11), end=21, live=False, receipt=False):
    hero = 7 if fault == "ordinary" else 16
    role = 39 if fault == "boss" else 32
    account = Balance((role,))
    x, y = 182, 142
    before = {"0x022D": 2, WATER: 4, "0x0234": 3, "0x023A": 4, "0x0230": 8, "0x0251": 1}
    if fault == "already_owned":
        before[ZHANG] = 1
    if fault == "capped":
        before["0x0234"] = 9
    after = {k: min(9, n + CHARGES.get(k, 0)) for k, n in before.items()}
    if fault == "partial":
        after["0x023A"] -= 1
    if fault == "extra_charge":
        after["0x0234"] += 1
    if fault == "new_seal":
        after[ZHANG] = 1
    if fault == "water":
        after[WATER] += 1

    def order(dx, dy):
        return dict(kind=REFILL, center_x=x + dx, lane_y=y + dy)

    for t in range(-2, end + 1):
        if t == 6 and fault == "gap":
            continue
        pose, dx = 0x17A75B, 0
        if t == -2:
            pose, dx = 0x17C019, 9
        elif 2 <= t < 8:
            pose = 0x181A03
        elif 8 <= t < 13:
            pose, dx = 0x181B8D, 8
        elif t >= 14:
            pose = 0x17A88B
        pad = A if 0 <= t < 4 and fault != "no_a" else 0
        if t == 5:
            pad = {"jump": B, "use": D, "repeat": A}.get(fault, 0)
        bag = before if t < 13 or (fault == "unstable" and t == 18) else after
        items = [dict(slot=i, id=k, count=n) for i, (k, n) in enumerate(bag.items(), 1)]
        if fault == "swap" and t >= 13:
            items[2]["slot"], items[3]["slot"] = items[3]["slot"], items[2]["slot"]
        p = dict(
            character_id=hero,
            lives_with_current=1,
            position_valid=True,
            center_x=x + dx,
            lane_y=y,
            shape=pose,
            hp_pixels=79,
            gauge_full=1,
            gauge_pixels=12,
            panel_closed=True,
            selected_slot=2,
            hud_item_id=WATER,
            hud_item_count=bag[WATER],
            score=1200 + (10000 if t >= 13 and fault == "points" else 0),
            weapon_id_hint="0x0253",
            inventory_slot_count=len(items),
            item_candidates=items,
        )
        combat = {
            28: dict(role=role, form=role, hp=0),
            36: dict(role=HEROES[hero], form=HEROES[hero], hp=79),
        }
        drops = [dict(kind="inventory", item_id=ZHANG, center_x=x + 18, lane_y=y + 2)]
        if fault == "lost_seal" and t >= 13:
            drops.clear()
        if fault != "no_left" and not (fault == "lost_both" and t >= 13):
            drops.append(order(-52, 6))
        if (
            (t < 13 and fault != "absent" and not (fault == "blink" and t == 4))
            or (fault == "returns" and t == 21)
            or (fault == "late" and t == 13)
        ):
            drops.append(order(47 if fault == "far" else 44, 13 if fault == "lane" else 4))
            if fault == "duplicate":
                drops.append(drops[-1].copy())
        state = dict(
            chapter_signal=8,
            players={1: p},
            camera=dict(x=camera[0], y=camera[1]),
            pause_combat=False,
            position_suspended=False,
            drops=drops,
            enemies=[],
        )
        if t == 9:
            if fault == "pose":
                p["shape"] = 0x17A75B
            if fault == "drift":
                p["center_x"] += 3
            if fault == "cast":
                combat[36]["role"] = 26
            if fault == "other_slot":
                combat[29] = combat.pop(28)
            if fault == "enemy":
                combat[28]["hp"] = 1
            if fault == "camera":
                state["camera"]["x"] += 1
            if fault == "danger":
                state["hit_lanes"] = [1]
            if fault == "meter":
                p["gauge_pixels"] += 1
            if fault == "life":
                p["hp_pixels"] = combat[36]["hp"] = 78
            if fault == "panel":
                p["open_panel"] = "items"
            if fault == "weapon":
                p["weapon_id_hint"] = "0x0251"
            if fault == "selection":
                p["selected_slot"] = 1
        if live:
            p["sprite_index"] = 0
            state["sprites"] = [(0, 0, 64, 80, 5, 1, p.pop("shape"))]
            if fault == "bad_sprite" and t == 7:
                p["sprite_index"] = 1
        receipts = []
        if receipt and t >= 13:
            receipts.append(
                dict(
                    event="实收",
                    seat=1,
                    frame=start + 13,
                    start=start,
                    item=REFILL,
                    before=before,
                    after=after,
                    gains=CHARGES,
                    xy=[x + 44 + camera[0], y + 4 + camera[1]],
                )
            )
        account.observe(start + t, state, combat, pad, post=fault != "battle", receipts=receipts)
    return account.report()


class HiddenPangOrder(unittest.TestCase):
    def test_unique_disappearance_and_three_refills(self):
        for start, camera, live in ((102, (31, 10), False), (960, (513, 17), True)):
            report = observe_order(start=start, camera=camera, live=live)
            self.assertTrue(report["consistent"])
            self.assertEqual(report["orders"], 1)
            self.assertEqual(report["seal_gains"], CHARGES)
            self.assertEqual(
                (
                    report["new_seals"],
                    report["picked"],
                    report["used"],
                    report["water_gain"],
                    report["spent_bars"],
                ),
                (0, 0, 0, 0, 0),
            )
            (event,) = report["events"]
            self.assertEqual(
                (event["start"], event["frame"], event["confirmed"]), (start, start + 13, start + 21)
            )
            self.assertEqual(event["xy"], [226 + camera[0], 146 + camera[1]])
            self.assertEqual((event["source"], event["item"]), ("A", REFILL))

    def test_points_are_not_evidence(self):
        self.assertEqual(observe_order("points"), observe_order())

    def test_waits_for_all_eight_follow_up_frames(self):
        for t in (13, 17, 20):
            report = observe_order(end=t)
            self.assertFalse(report["consistent"])
            self.assertEqual(report["orders"], 0)
            self.assertIsNotNone(report["pickup_pending"])

    def test_direct_confirmation_wins_and_is_counted_once(self):
        report = observe_order(receipt=True, end=26)
        self.assertTrue(report["consistent"])
        self.assertEqual(report["orders"], 1)
        (event,) = report["events"]
        self.assertEqual((event["source"], event["frame"]), ("receipt", 323))
        self.assertNotIn("confirmed", event)

    def test_no_credit_for_missing_or_conflicting_evidence(self):
        for fault in (
            "ordinary",
            "boss",
            "battle",
            "cast",
            "enemy",
            "other_slot",
            "life",
            "danger",
            "weapon",
            "selection",
            "panel",
            "camera",
            "pose",
            "drift",
            "bad_sprite",
            "gap",
            "jump",
            "use",
            "repeat",
            "no_a",
            "swap",
            "unstable",
            "water",
            "meter",
            "capped",
            "extra_charge",
            "partial",
            "new_seal",
            "already_owned",
            "lost_seal",
            "no_left",
            "lost_both",
            "absent",
            "blink",
            "returns",
            "late",
            "far",
            "lane",
            "duplicate",
        ):
            with self.subTest(fault=fault):
                report = observe_order(fault, live=fault == "bad_sprite")
                self.assertEqual(report["orders"], 0)
                self.assertFalse(report["consistent"])


if __name__ == "__main__":
    unittest.main()
