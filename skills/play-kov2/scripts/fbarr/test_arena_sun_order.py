"""Post-KO spear pickup next to a flashing, expired order. Synthetic 1P data."""

import unittest

if __package__:
    from .arena_balance import A, B, D, UP, LEFT, RIGHT, HEROES, REFILL, WATER, Balance
else:
    from arena_balance import A, B, D, UP, LEFT, RIGHT, HEROES, REFILL, WATER, Balance


def pickup(
    fault="",
    *,
    start=400,
    camera=(71, 17),
    side=-1,
    end=35,
    live=False,
    step=UP | LEFT,
    receipt=False,
    roles=(43, 37),
):
    account = Balance(roles)
    x, y = 222, 142
    hero = 17 if fault == "other" else 8
    old = {"0x022D": 3, "0x0236": 6, "0x0235": 9, WATER: 2, "0x0230": 8}
    if fault == "no_cap":
        old["0x0235"] = 7
    if fault == "one_stack":
        del old["0x0236"]
    gains = {k: 1 for k, n in old.items() if k.startswith("0x023") and n < 9}
    after = {k: n + gains.get(k, 0) for k, n in old.items()}
    if fault == "partial":
        after["0x0230"] -= 1
    if fault == "water":
        after[WATER] += 1
    if fault == "extra":
        after["0x0236"] += 1

    def order(u, v):
        return dict(kind=REFILL, center_x=x + u * side, lane_y=y + v)

    for t in range(-1, end + 1):
        if fault == "gap" and t == 9:
            continue
        pad = A if 0 <= t < 4 else 0
        if t == 35:
            pad = step
        if fault == "no_a":
            pad = 0
        if fault == "move_early" and t == 34:
            pad = LEFT
        if fault == "repeat" and t == 8:
            pad = A
        shape, dx = 0x19D1E9, 0
        if t == 2 or 23 <= t <= 26:
            shape, dx = 0x1A8972, 11
        elif 3 <= t <= 22:
            shape, dx = ((0x1A8BAE, 14), (0x1A9652, 14), (0x1A985E, 13), (0x1A9A6A, 13), (0x1A9C56, 14))[
                (t - 3) // 4
            ]
        elif t >= 28:
            shape = 0x19D499
        credit = t >= (26 if fault == "early" else 27)
        bag = after if credit and not (fault == "revert" and t == 30) else old
        goods = [dict(slot=i, id=k, count=n) for i, (k, n) in enumerate(bag.items(), 1)]
        if fault == "swap" and credit:
            goods[0]["slot"], goods[1]["slot"] = 2, 1
        award = 0 if fault == "no_score" else 10000 if fault == "double_score" else 5000
        p = dict(
            character_id=hero,
            lives_with_current=1,
            position_valid=True,
            shape=shape,
            center_x=x + side * dx,
            lane_y=y,
            hp_pixels=72,
            gauge_full=2,
            gauge_pixels=15,
            score=51400 + (award if credit else 0),
            panel_closed=True,
            weapon_id_hint="0x0254",
            selected_slot=list(old).index(WATER) + 1,
            hud_item_id=WATER,
            hud_item_count=bag[WATER],
            inventory_slot_count=len(goods),
            item_candidates=goods,
        )
        c = {i: dict(role=r, form=r, hp=0) for i, r in enumerate(roles, 28)}
        c[36] = dict(role=HEROES[hero], form=HEROES[hero], hp=72)
        floor = []
        if fault != "no_anchor" and not (fault == "wipe" and t >= 27):
            floor.append(order(106, -20))
        if t < 27 and t % 4 in (1, 2):
            floor.append(order(148, -17))
        if not credit and not (fault == "steady_gap" and t == 10):
            floor.append(order(21 if fault == "far" else 12, 9 if fault == "lane" else 1))
        late = 24 if fault == "late_flash" else 16
        flash = t <= late and t % 4 in (3, 0) and not (fault == "broken_flash" and t == 12)
        if flash or (fault == "lost_both" and t < 27) or fault == "visible":
            floor.append(order(22, -8))
        if fault == "duplicate" and t == 14:
            floor.append(order(12, 1))
        if fault == "relocate" and t >= 27:
            floor.append(order(14, 1))
        s = dict(
            chapter_signal=8,
            players={1: p},
            camera=dict(x=camera[0], y=camera[1]),
            drops=floor,
            pause_combat=False,
            position_suspended=False,
            enemies=[],
        )
        if t == 9:
            if fault == "pose":
                p["shape"] = 0x19D1E9
            if fault == "drift":
                p["center_x"] += 1
            if fault == "weapon":
                p["weapon_id_hint"] = "0x0255"
            if fault == "hud":
                p["hud_item_count"] += 1
            if fault == "meter":
                p["gauge_pixels"] += 1
            if fault == "injury":
                p["hp_pixels"] = c[36]["hp"] = 69
            if fault == "panel":
                p["open_panel"] = "items"
            if fault == "ally":
                c[36]["role"] = 26
            if fault == "enemy":
                c[29]["hp"] = 5
            if fault == "slots":
                c[28], c[29] = c[29], c[28]
            if fault == "camera":
                s["camera"]["x"] += 1
            if fault == "pause":
                s["pause_combat"] = True
            if fault == "attack":
                s["edge_attacks"] = [1]
        if live:
            p["sprite_index"] = 0
            s["sprites"] = [(0, 0, 64, 80, 0, 1, p.pop("shape"))]
            if fault == "sprite" and t == 5:
                p["sprite_index"] = 1
        receipts = []
        if receipt and credit:
            receipts.append(
                dict(
                    event="实收",
                    seat=1,
                    frame=start + 27,
                    start=start,
                    item=REFILL,
                    before=old,
                    after=after,
                    gains=gains,
                    xy=[camera[0] + x + 12 * side, camera[1] + y + 1],
                )
            )
        account.observe(start + t, s, c, pad, receipts=receipts, post=fault != "battle")
    return account.report()


class SpearOrder(unittest.TestCase):
    def test_steady_icon_was_lifted_after_the_other_expired(self):
        for start, cam, side, step, live, roles in (
            (700, (31, 5), -1, LEFT | UP, False, (39, 31)),
            (100, (638, 23), 1, 0, True, (43, 37)),
        ):
            r = pickup(start=start, camera=cam, side=side, step=step, live=live, roles=roles)
            self.assertTrue(r["consistent"], r["unknown"])
            self.assertEqual(
                (r["orders"], r["new_seals"], r["picked"], r["used"], r["spent_bars"], r["water_gain"]),
                (1, 0, 0, 0, 0, 0),
            )
            self.assertEqual(r["seal_gains"], {"0x0230": 1, "0x0236": 1})
            (event,) = r["events"]
            self.assertEqual(
                (event["source"], event["item"], event["start"], event["frame"], event["confirmed"]),
                ("A", REFILL, start, start + 27, start + 35),
            )
            self.assertEqual(event["xy"], [cam[0] + 222 + 12 * side, cam[1] + 143])

    def test_receipt_first_and_no_premature_credit(self):
        r = pickup(receipt=True)
        (e,) = r["events"]
        self.assertEqual((r["orders"], e["source"]), (1, "receipt"))
        self.assertNotIn("confirmed", e)
        r = pickup("visible")
        (e,) = r["events"]
        self.assertEqual((r["orders"], e["source"]), (1, "A"))
        self.assertNotIn("confirmed", e)
        for end in (27, 30, 34):
            r = pickup(end=end)
            self.assertFalse(r["consistent"])
            self.assertEqual(r["orders"], 0)
            self.assertIsNotNone(r["pickup_pending"])

    def test_conflicts_remain_unconfirmed(self):
        for fault in (
            "one_stack",
            "partial",
            "water",
            "extra",
            "no_cap",
            "no_score",
            "double_score",
            "no_a",
            "repeat",
            "gap",
            "move_early",
            "swap",
            "early",
            "revert",
            "no_anchor",
            "wipe",
            "steady_gap",
            "broken_flash",
            "late_flash",
            "lost_both",
            "relocate",
            "far",
            "lane",
            "duplicate",
            "pose",
            "drift",
            "hud",
            "meter",
            "injury",
            "weapon",
            "panel",
            "ally",
            "enemy",
            "slots",
            "attack",
            "camera",
            "pause",
            "sprite",
            "other",
            "battle",
        ):
            with self.subTest(fault=fault):
                r = pickup(fault, live=fault == "sprite")
                self.assertFalse(r["consistent"])
                self.assertEqual(r["orders"], 0)
        for step in (A, B, D, LEFT | RIGHT, LEFT | A):
            with self.subTest(step=step):
                self.assertFalse(pickup(step=step)["consistent"])


if __name__ == "__main__":
    unittest.main()
