"""Shared Ma Chao crouch. Synthetic post-battle frames, no recording required."""

import unittest

if __package__:
    from .arena_balance import A, B, D, HEROES, REFILL, WATER, Balance
else:
    from arena_balance import A, B, D, HEROES, REFILL, WATER, Balance


def blink(
    item,
    fault="",
    *,
    end=31,
    start=600,
    camera=(88, 14),
    facing=1,
    portrait=13,
    foes=(43, 37),
    live=False,
    receipt=False,
):
    old = {"0x022A": 1, WATER: 4, "0x0230": 1, "0x0235": 8, "0x0236": 3}
    if fault == "one_stack":
        del old["0x0235"], old["0x0236"]
    if fault == "capped":
        old["0x0236"] = 9
    gain = (
        {WATER: 1} if item == WATER else {k: 1 for k, n in old.items() if k.startswith("0x023") and n < 9}
    )
    new = {k: n + gain.get(k, 0) for k, n in old.items()}
    if fault == "extra":
        new["0x022A"] += 1
    if fault == "partial":
        new["0x0235"] -= 1
    if fault == "double_water":
        new[WATER] += 1
    if fault == "wrong":
        new = dict(old)
        new["0x0230"] += 1
    take = 22 if fault == "early" else 23
    x, y = 215, 133
    dx, dy = (-21 if fault == "far" else -12), (9 if fault == "lane" else -4)
    account = Balance(foes)

    # The press is aimed at an adjacent stationary icon. The gain belongs
    # to another copy which blinks two frames on, two frames off.
    def icon(code, u, v):
        return dict(
            kind=REFILL if code == REFILL else "inventory",
            item_id=None if code == REFILL else code,
            center_x=x + u,
            lane_y=y + v,
        )

    for t in range(-2, end + 1):
        if t == 7 and fault == "gap":
            continue
        pose, off = 0xF40EB, 0
        if t == -2:
            pose, off = 0xF72A5, 3
        elif 2 <= t < 23:
            pose = (0xFC172, 0xFCEF8, 0xFD04C, 0xFD1A0, 0xFD2E8)[(t + 2) // 5]
            off = facing
        elif t >= 24:
            pose, off = 0xF4287, -2 * facing
        qty = old if t < take or (fault == "revert" and t == 27) else new
        slots = [dict(slot=i, id=k, count=n) for i, (k, n) in enumerate(qty.items(), 1)]
        if t >= take and fault == "swap":
            slots[2]["slot"], slots[3]["slot"] = 4, 3
        p = dict(
            character_id=portrait,
            lives_with_current=1,
            position_valid=True,
            center_x=x + off,
            lane_y=y,
            shape=pose,
            score=1600,
            hp_pixels=71,
            inventory_slot_count=len(qty),
            item_candidates=slots,
            selected_slot=2,
            panel_closed=True,
            weapon_id_hint="0x0249",
            hud_item_id=WATER,
            hud_item_count=qty[WATER],
            gauge_full=2,
            gauge_pixels=17,
        )
        c = {i: dict(role=r, form=r, hp=0) for i, r in enumerate(foes, 28)}
        c[36] = dict(role=HEROES[portrait], form=HEROES[portrait], hp=71)
        drops = [icon(WATER, 9, 0), icon(REFILL, 10, 3)]
        if fault == "no_anchor":
            drops = [d for d in drops if d["item_id"] != item and d["kind"] != item]
        phases = (1, 2) if facing > 0 else (2, 3)
        if (
            (t < 23 and t % 4 in phases and fault != "absent" and not (fault == "lost_flash" and t == 10))
            or (fault == "returns" and t == 30)
            or (fault == "late" and t == 23)
        ):
            drops.append(icon(item, dx, dy))
            if fault == "duplicate":
                drops.append(drops[-1].copy())
        if t % 4 < 2 and fault != "no_pulse":
            drops.append(icon(REFILL, 65, -4))
        if fault == "lost_both" and t < 23 and t % 4 in phases:
            drops.append(icon(item, -2, 2))
        if fault == "unknown" and t == 13:
            drops.append(dict(kind="unknown", center_x=x, lane_y=y))
        # An unrelated falling bottle settles before the last four cycles.
        drops.append(icon(WATER, -59 + 2 * max(0, 7 - t), 0))
        s = dict(
            chapter_signal=8,
            players={1: p},
            camera=dict(x=camera[0], y=camera[1]),
            drops=drops,
            pause_combat=False,
            position_suspended=False,
            enemies=[],
        )
        pad = A if 0 <= t < 4 and fault != "no_A" else 0
        if t == 8 and fault == "extra_A":
            pad = A  # Another dark A edge breaks the evidence chain.
        if t == 9:
            pad = {"visible_A": A, "jump": B, "use": D}.get(fault, pad)
            if fault == "pose":
                p["shape"] = 0xF40EB
            if fault == "walk":
                p["center_x"] += 1
            if fault == "camera":
                s["camera"]["x"] += 1
            if fault == "hp":
                p["hp_pixels"] = c[36]["hp"] = 70
            if fault == "gauge":
                p["gauge_pixels"] += 1
            if fault == "slot":
                p["selected_slot"] = 1
            if fault == "panel":
                p["open_panel"] = "items"
            if fault == "ally":
                c[36]["role"] = 26
            if fault == "weapon":
                p["weapon_id_hint"] = "0x0248"
            if fault == "revive":
                c[28]["hp"] = 1
            if fault == "boss_swap":
                c[28], c[29] = c[29], c[28]
            if fault == "attack":
                s["hit_lanes"] = [1]
            if fault == "pause":
                s["pause_combat"] = True
        if fault == "hud" and t >= 23:
            p["hud_item_count"] -= 1
        if live:
            p["sprite_index"] = 0
            s["sprites"] = [(0, 0, 48, 80, 0, 1, p.pop("shape"))]
            if fault == "bad_sprite" and t == 3:
                p["sprite_index"] = 2
        receipts = []
        if receipt and t >= 23:
            receipts.append(
                dict(
                    frame=start + 23,
                    start=start,
                    seat=1,
                    event="实收",
                    before=old,
                    after=new,
                    item=item,
                    gains=gain,
                    xy=[camera[0] + x + dx, camera[1] + y + dy],
                )
            )
        account.observe(start + t, s, c, pad, receipts=receipts, post=fault != "battle")
    return account.report()


class MaBlinkAccounting(unittest.TestCase):
    def test_stable_stock_and_unique_loss_on_either_phase(self):
        for item in (WATER, REFILL):
            for facing, hero, start, cam, live, foes in (
                (-1, 13, 110, (723, 11), True, (26, 35)),
                (1, 13, 1500, (38, 23), False, (43, 37)),
                (1, 4, 900, (411, 14), True, (39, 31)),
            ):
                r = blink(item, facing=facing, portrait=hero, start=start, camera=cam, live=live, foes=foes)
                self.assertTrue(r["consistent"], r["unknown"])
                self.assertEqual((r["orders"], r["picked"]), (int(item == REFILL), int(item == WATER)))
                self.assertEqual(
                    (r["used"], r["spent_bars"], r["water_gain"], r["new_seals"]), (0, 0, 0, 0)
                )
                (event,) = r["events"]
                self.assertEqual(
                    (event["item"], event["source"], event["xy"]), (item, "A", [cam[0] + 203, cam[1] + 129])
                )
                self.assertEqual(
                    (event["start"], event["frame"], event["confirmed"]), (start, start + 23, start + 31)
                )

    def test_full_window_and_deduplication(self):
        for item in (WATER, REFILL):
            for end in (23, 28, 30):
                r = blink(item, end=end)
                self.assertFalse(r["consistent"])
                self.assertIsNotNone(r["pickup_pending"])
                self.assertFalse(r["picked"] or r["orders"])
            r = blink(item, receipt=True)
            (event,) = r["events"]
            self.assertTrue(r["consistent"])
            self.assertEqual(event["source"], "receipt")
            self.assertNotIn("confirmed", event)
            # A fresh press on a visible icon still uses the ordinary path.
            r = blink(item, "visible_A")
            (event,) = r["events"]
            self.assertTrue(r["consistent"])
            self.assertEqual((event["source"], event["start"]), ("A", 609))
            self.assertNotIn("confirmed", event)

    def test_conflicting_evidence_stays_unknown(self):
        for item in (WATER, REFILL):
            faults = (
                "far",
                "lane",
                "gap",
                "early",
                "extra",
                "wrong",
                "swap",
                "unknown",
                "absent",
                "lost_flash",
                "returns",
                "late",
                "duplicate",
                "lost_both",
                "no_anchor",
                "no_pulse",
                "no_A",
                "extra_A",
                "jump",
                "use",
                "battle",
                "walk",
                "camera",
                "hp",
                "gauge",
                "slot",
                "hud",
                "panel",
                "weapon",
                "pose",
                "bad_sprite",
                "ally",
                "revive",
                "boss_swap",
                "attack",
                "pause",
                "revert",
                "double_water",
            )
            if item == REFILL:
                faults += ("one_stack", "partial", "capped")
            for fault in faults:
                with self.subTest(item=item, fault=fault):
                    r = blink(item, fault, live=fault == "bad_sprite")
                    self.assertFalse(r["consistent"])
                    self.assertFalse(r["picked"] or r["orders"])
            self.assertFalse(blink(item, portrait=7)["consistent"])


if __name__ == "__main__":
    unittest.main()
