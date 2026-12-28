"""Synthetic post-KO inventory checks. No game, files or recordings needed."""

import unittest

if __package__:
    from .arena_balance import A, B, C, D, Balance, WATER, REFILL
else:
    from arena_balance import A, B, C, D, Balance, WATER, REFILL


NIU, ZHOU, XU = "0x0234", "0x0236", "0x0231"
SPEAR = "0x0242"


def drop(item, x, y=160):
    if item == REFILL:
        return dict(kind=REFILL, center_x=x, lane_y=y)
    return dict(kind="inventory", item_id=item, center_x=x, lane_y=y)


def simulate(order=False, *, issue="", age=19, proof=False, tail=8):
    """A nearby visible drop survives. A separate, initially missed one disappears."""
    old = {SPEAR: 1}
    if order:
        old.update({NIU: 3, ZHOU: 2})
        if issue == "single":
            del old[ZHOU]
        if issue == "extra":
            old[XU] = 4
        if issue == "grey":
            old[ZHOU] = 0
        if issue == "capped":
            old[XU] = 9
    observed = REFILL if order else (WATER if issue == "bottle" else NIU)
    new = old.copy()
    if order:
        new[NIU] += 2 if issue == "double" else 1
        if ZHOU in old and issue != "partial":
            new[ZHOU] += 1
    else:
        new[observed] = 2 if issue == "double" else 1
    if issue == "unrelated":
        new[XU] = 1
    actor = dict(role=13, form=13, hp=101)
    combat = {28: dict(role=30, form=30, hp=0), 29: dict(role=36, form=36, hp=0), 36: actor}
    if issue == "other_boss":
        combat[28] = dict(role=39, form=39, hp=0)
    monitor = Balance((combat[28]["role"], 36))
    other = drop(REFILL if order else WATER, 185)
    x = 167 if order else (231 if issue == "far" else 229)
    y = 179 if issue == "lane" else 163
    origin = 8300
    for t in range(-4, age + tail + 1):
        pad = A if 0 <= t < 4 else 0
        if issue == "no_press":
            pad = 0
        if issue == "attack" and pad:
            pad = A | B
        if issue == "pan" and t == 9:
            pad = C
        if issue == "use" and t == 8:
            pad = D
        if issue == "second_press" and t == 12:
            pad = A
        if issue == "discard" and t == -4:
            pad = B | C
        if issue == "pulse" and t in (1, 2, 3):
            pad = 0
        if issue == "gap" and t == 11:
            continue
        visible = (not order or t % 4 in (1, 2)) and t < age
        if issue == "early_phase" and t == age - 2:
            visible = True
        if issue == "blink_again" and t == age + 7:
            visible = True
        if issue == "sporadic" and t in (2, 7, 8, 9, 10, 11):
            visible = False
        if issue == "early" and t >= age - 1:
            visible = False
        if issue == "late" and t == age:
            visible = True
        drops = [other]
        if visible:
            drops.append(drop(observed, x, y))
            if issue == "two":
                drops.append(drop(observed, x + 1, y))
            if issue == "duplicate":
                drops.append(drop(observed, x, y))
        if issue == "moved" and t >= age:
            drops.append(drop(observed, x + 4, y))
        if issue == "no_neighbor":
            drops = drops[1:]
        x0 = 180 if order or t >= -1 or issue == "no_shift" else 200
        if issue == "outside_before" and t < -1:
            x0 = 192
        if issue == "run" and t == 15:
            x0 += 17
        items = old if t < age else new
        if issue == "stock_flicker" and t == age + 4:
            items = old
        rows = [dict(id=k, count=v, slot=i) for i, (k, v) in enumerate(items.items(), 1)]
        if issue == "slot" and t >= age:
            rows[0]["slot"], rows[-1]["slot"] = rows[-1]["slot"], rows[0]["slot"]
        p = dict(
            character_id=11,
            lives_with_current=1,
            position_valid=True,
            panel_closed=True,
            item_candidates=[r for r in rows if r["count"]],
            spent_seals=[r for r in rows if not r["count"]],
            inventory_slot_count=len(rows),
            hud_item_id=SPEAR,
            hud_item_count=1,
            selected_slot=1,
            weapon_id_hint="0x0243",
            score=8000,
            center_x=x0,
            lane_y=160,
            gauge_full=0,
            gauge_pixels=7,
        )
        s = dict(
            chapter_signal=8,
            players={1: p},
            pause_combat=False,
            position_suspended=False,
            enemies=[],
            hit_lanes=[],
            edge_attacks=[],
            hit_labels=[],
            camera=dict(x=500, y=15),
            drops=drops,
        )
        if t == 8:
            if issue == "panel":
                p.update(panel_closed=False, open_panel="items")
            if issue == "combat":
                combat[29]["hp"] = 6
            if issue == "score":
                p["score"] += 100
            if issue == "hp":
                actor["hp"] -= 1
            if issue == "weapon":
                p["weapon_id_hint"] = None
            if issue == "unsafe":
                s["edge_attacks"] = [{}]
            if issue == "hud":
                p["selected_slot"] = 2
            if issue == "camera":
                s["camera"]["x"] += 10
        rs = []
        if proof and t == age:
            rs = [
                dict(
                    frame=origin + t,
                    seat=1,
                    event="实收",
                    start=origin,
                    item=observed,
                    xy=[x + 500, y + 15],
                    before=old,
                    after=new,
                    gains={k: v - old.get(k, 0) for k, v in new.items() if old.get(k, 0) != v},
                )
            ]
        monitor.observe(origin + t, s, combat, pad, post=issue != "battle", receipts=rs)
    return monitor.report()


class LateChecks(unittest.TestCase):
    def test_seal_and_blinking_order(self):
        for order in (False, True):
            for age in (18, 19):
                with self.subTest(order=order, age=age):
                    result = simulate(order, age=age, issue="early_phase" if order and age == 18 else "")
                    self.assertTrue(result["consistent"])
                    self.assertEqual((result["orders"], result["new_seals"]), (int(order), int(not order)))
                    self.assertEqual((result["used"], result["picked"], result["spent_bars"]), (0, 0, 0))
                    self.assertEqual(result["seal_gains"], {NIU: 1, ZHOU: 1} if order else {NIU: 1})
                    (row,) = result["events"]
                    self.assertEqual(row["frame"], 8300 + age)
                    self.assertEqual(row["confirmed"], 8300 + age + 8)
                    self.assertEqual(row["xy"], [667 if order else 729, 178])
                    self.assertEqual(row["item"], REFILL if order else NIU)

    def test_grey_stack_returns_without_becoming_new(self):
        result = simulate(True, issue="grey")
        self.assertEqual(result["events"][0]["revived"], [ZHOU])
        self.assertEqual(result["new_seals"], 0)
        self.assertEqual(result["orders"], 1)

    def test_only_valid_stacks_and_final_sightings(self):
        self.assertEqual(simulate(True, issue="capped")["seal_gains"], {NIU: 1, ZHOU: 1})
        # The icon did not appear in both frames before the stock change.
        self.assertFalse(simulate(True, age=18)["consistent"])

    def test_requires_whole_stable_grace_period(self):
        for order in (False, True):
            result = simulate(order, tail=7)
            self.assertFalse(result["consistent"])
            self.assertIsNotNone(result["pickup_pending"])
            self.assertEqual(result["seal_gains"], {})
            for age in (17, 20, 25):
                self.assertFalse(simulate(order, age=age)["consistent"])

    def test_no_guesses_when_scene_or_evidence_changes(self):
        common = (
            "no_press",
            "attack",
            "pan",
            "use",
            "discard",
            "second_press",
            "gap",
            "blink_again",
            "sporadic",
            "early",
            "late",
            "two",
            "duplicate",
            "moved",
            "no_neighbor",
            "run",
            "panel",
            "combat",
            "score",
            "hp",
            "unsafe",
            "hud",
            "camera",
            "weapon",
            "battle",
            "lane",
            "double",
            "slot",
            "unrelated",
            "stock_flicker",
        )
        for order in (False, True):
            extra = (
                ("single", "partial", "extra", "pulse")
                if order
                else ("other_boss", "far", "outside_before", "no_shift", "bottle")
            )
            for issue in common + extra:
                with self.subTest(order=order, issue=issue):
                    result = simulate(order, issue=issue)
                    self.assertFalse(result["consistent"])
                    self.assertFalse(result["seal_gains"])
                    self.assertEqual((result["orders"], result["new_seals"], result["picked"]), (0, 0, 0))

    def test_real_receipt_precedes_secondary_review(self):
        for order in (False, True):
            result = simulate(order, proof=True)
            self.assertTrue(result["consistent"])
            self.assertEqual([r["source"] for r in result["events"]], ["receipt"])


if __name__ == "__main__":
    unittest.main()
