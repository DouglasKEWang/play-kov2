"""The same crouch can collect the order beyond the nearest visible icon."""

import unittest

if __package__:
    from .arena_balance import A, B, D, HEROES, REFILL, WATER, Balance
else:
    from arena_balance import A, B, D, HEROES, REFILL, WATER, Balance


ZHOU, GAN, CAO = "0x0236", "0x0235", "0x023A"


def check(scene, fault="", *, origin=(638, 13), start=600, end=21, live=False, receipt=False):
    single, early = scene == "zhang", scene == "before"
    roles = (32,) if single else (26, 35)
    if fault == "other_boss":
        roles = (26, 39)
    account = Balance(roles)
    hero = 7 if fault == "ordinary" else 16
    x, y = 183, 132
    dx, dy = (44, 3) if single else (45, 4) if early else (49, -3)
    if fault == "far":
        dx = 45 if single else 50
    if fault == "lane":
        dy = 6
    before = {WATER: 5, ZHOU: 7, "0x021E": 2}
    gains = {ZHOU: 1}
    if not early:
        before.update({GAN: 3, CAO: 2})
        gains.update({GAN: 1, CAO: 1})
    if fault == "wrong_seal":
        before["0x0234"] = before.pop(ZHOU)
        gains["0x0234"] = gains.pop(ZHOU)
    if fault == "cap":
        before["0x0230"] = 9
    after = {k: n + gains.get(k, 0) for k, n in before.items()}
    if fault == "extra":
        after[WATER] += 1
    if fault == "partial":
        after[CAO] -= 1
    if fault == "double":
        after[ZHOU] += 1

    def drop(item, u, v):
        if item == REFILL:
            return dict(kind=REFILL, center_x=x + u, lane_y=y + v)
        return dict(kind="inventory", item_id=item, center_x=x + u, lane_y=y + v)

    for t in range(-2, end + 1):
        if fault == "gap" and t == 7:
            continue
        received = t >= (12 if fault == "timing" else 13)
        bag = after if received and not (fault == "revert" and t == 17) else before
        items = [dict(slot=i, id=k, count=v) for i, (k, v) in enumerate(bag.items(), 1)]
        if received and fault == "swap":
            items[1]["slot"], items[2]["slot"] = 3, 2
        pad = A if 0 <= t < 4 and fault != "no_a" else 0
        if t == 5:
            pad = {"jump": B, "drink": D, "repeat": A}.get(fault, pad)
        pose, offset = 0x17A75B, 0
        if t == -2:
            pose, offset = (0x17BED0, 4) if early != (fault == "walk") else (0x17C019, 9)
        elif 2 <= t < 8:
            pose = 0x181A03
        elif 8 <= t < 13:
            pose, offset = 0x181B8D, 8
        elif t >= 14:
            pose = 0x17A88B
        p = dict(
            character_id=hero,
            lives_with_current=1,
            position_valid=True,
            center_x=x + offset,
            lane_y=y,
            shape=pose,
            score=8200,
            panel_closed=True,
            hp_pixels=67,
            gauge_full=3,
            gauge_pixels=19,
            weapon_id_hint="0x0253" if single else "0x0251",
            hud_item_id=WATER,
            hud_item_count=bag[WATER],
            selected_slot=1,
            item_candidates=items,
            inventory_slot_count=len(items),
        )
        c = {i: dict(role=r, form=r, hp=0) for i, r in enumerate(roles, 28)}
        c[36] = dict(role=HEROES[hero], form=HEROES[hero], hp=67)
        floor = [drop(REFILL, -70, 7)]
        if fault == "lost_both" and received:
            floor.clear()
        if single:
            floor.append(drop("0x0233", 19, 2))
        elif early:
            floor.extend(
                [
                    drop(GAN, 19, 1),
                    drop(CAO, -25, 1),
                    drop(REFILL, -2, -14),
                    drop(REFILL, -40, -11),
                    drop("0x021E", -48, -16),
                    drop("0x021E", -92, -2),
                ]
            )
        else:
            floor.extend([drop(REFILL, 14, 0), drop("0x021E", 0, -6), drop("0x021E", -59, 9)])
        if fault == "zhou_visible":
            floor.append(drop(ZHOU, -39, 4))
        if (
            t < 13
            and fault != "absent"
            and not (fault == "blink" and t == 9)
            or (fault == "returns" and t == 21)
        ):
            floor.append(drop(REFILL, dx, dy))
            if fault == "duplicate":
                floor.append(floor[-1].copy())
        if fault == "extra_drop" and t >= 13:
            floor.append(drop("0x021E", 75, 0))
        s = dict(
            chapter_signal=8,
            camera=dict(x=origin[0], y=origin[1]),
            pause_combat=False,
            position_suspended=False,
            players={1: p},
            drops=floor,
            enemies=[],
        )
        if t == 8:
            if fault == "pose":
                p["shape"] = 0x17A75B
            if fault == "offset":
                p["center_x"] += 1
            if fault == "weapon":
                p["weapon_id_hint"] = "0x0253"
            if fault == "score":
                p["score"] += 5000
            if fault == "hud":
                p["hud_item_count"] += 1
            if fault == "panel":
                p["open_panel"] = "items"
            if fault == "cast":
                c[36]["role"] = 26
            if fault == "enemy":
                c[28]["hp"] = 1
            if fault == "slots":
                c[28], c[29] = c[29], c[28]
            if fault == "camera":
                s["camera"]["x"] += 1
            if fault == "hurt":
                c[36]["hp"] = p["hp_pixels"] = 64
            if fault == "meter":
                p["gauge_pixels"] += 1
            if fault == "danger":
                s["edge_attacks"] = [1]
        if live:
            p["sprite_index"] = 0
            s["sprites"] = [(0, 0, 64, 80, 0, 1, p.pop("shape"))]
            if fault == "bad_sprite" and t == 9:
                p["sprite_index"] = 2
        receipts = []
        if receipt and t >= 13:
            receipts.append(
                dict(
                    frame=start + 13,
                    event="实收",
                    seat=1,
                    start=start,
                    item=REFILL,
                    gains=gains,
                    before=before,
                    after=after,
                    xy=[x + origin[0] + dx, y + origin[1] + dy],
                )
            )
        account.observe(start + t, s, c, pad, receipts=receipts, post=fault != "battle")
    return account.report()


class HiddenPairOrder(unittest.TestCase):
    def test_only_the_right_hand_order_disappears(self):
        for scene, gains, dx, dy in (
            ("before", {ZHOU: 1}, 45, 4),
            ("after", {ZHOU: 1, CAO: 1, GAN: 1}, 49, -3),
        ):
            for live, cam, start in ((True, (370, 22), 317), (False, (51, 12), 1800)):
                r = check(scene, live=live, origin=cam, start=start)
                self.assertTrue(r["consistent"], r["unknown"])
                self.assertEqual(
                    (r["orders"], r["new_seals"], r["picked"], r["used"], r["spent_bars"], r["water_gain"]),
                    (1, 0, 0, 0, 0, 0),
                )
                self.assertEqual(r["seal_gains"], gains)
                (e,) = r["events"]
                self.assertEqual((e["start"], e["frame"], e["confirmed"]), (start, start + 13, start + 21))
                self.assertEqual(
                    (e["source"], e["item"], e["xy"]), ("A", REFILL, [183 + cam[0] + dx, 132 + cam[1] + dy])
                )

    def test_zhang_keeps_its_old_limits(self):
        self.assertTrue(check("zhang")["consistent"])
        for fault in ("far", "walk"):
            self.assertFalse(check("zhang", fault)["consistent"])

    def test_deduplication_and_confirmation(self):
        for scene in ("before", "after"):
            r = check(scene, receipt=True)
            (e,) = r["events"]
            self.assertEqual(e["source"], "receipt")
            self.assertNotIn("confirmed", e)
            for end in (13, 16, 20):
                r = check(scene, end=end)
                self.assertFalse(r["consistent"])
                self.assertEqual(r["orders"], 0)
                self.assertIsNotNone(r["pickup_pending"])

    def test_no_credit_without_the_full_evidence(self):
        for scene in ("before", "after"):
            for fault in (
                "ordinary",
                "other_boss",
                "battle",
                "slots",
                "enemy",
                "cast",
                "danger",
                "hurt",
                "meter",
                "pose",
                "offset",
                "walk",
                "camera",
                "score",
                "panel",
                "hud",
                "bad_sprite",
                "weapon",
                "jump",
                "drink",
                "repeat",
                "no_a",
                "gap",
                "timing",
                "swap",
                "extra",
                "double",
                "revert",
                "cap",
                "wrong_seal",
                "zhou_visible",
                "absent",
                "blink",
                "returns",
                "duplicate",
                "lost_both",
                "extra_drop",
                "far",
                "lane",
            ):
                with self.subTest(scene=scene, fault=fault):
                    r = check(scene, fault, live=fault == "bad_sprite")
                    self.assertFalse(r["consistent"])
                    self.assertEqual(r["orders"], 0)
        self.assertFalse(check("after", "partial")["consistent"])


if __name__ == "__main__":
    unittest.main()
