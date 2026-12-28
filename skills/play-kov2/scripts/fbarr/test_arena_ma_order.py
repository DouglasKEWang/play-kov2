"""Synthetic evidence for a Ma Chao order acquired without an adjacent A."""

import unittest

if __package__:
    from .arena_balance import A, B, C, D, RIGHT, UP, HEROES, REFILL, WATER, Balance
else:
    from arena_balance import A, B, C, D, RIGHT, UP, HEROES, REFILL, WATER, Balance

GAN, CHENG, XU, NIU, ZHOU = "0x0235", "0x022E", "0x0232", "0x0234", "0x0236"
POSES = [0xFC172] + [0xFCEF8] * 5 + [0xFD04C] * 5 + [0xFD1A0] * 5 + [0xFD2E8] * 5


def sample(fault="", *, tail=8, mirror=False, origin=1000, cx=80, raw=False):
    roles = (26,) if fault == "solo" else (26, 35)
    b = Balance(roles)
    hero = 13 if fault == "variant" else 4
    role = HEROES[hero]
    before = {WATER: 3, NIU: 9, ZHOU: 9, GAN: 5, CHENG: 3, XU: 6}
    if fault == "cap":
        before[NIU] = 8
    if fault == "grey":
        before[GAN] = 0
    after = before.copy()
    for name in (GAN, CHENG, XU):
        after[name] += 1
    if fault == "partial":
        after[CHENG] -= 1
    if fault == "double":
        after[XU] += 1
    if fault == "extra":
        after["0x0233"] = 1
    if fault == "drink_delta":
        after[WATER] -= 1
    sign = -1 if mirror else 1

    def order(dx, dy):
        return dict(kind=REFILL, center_x=200 + sign * dx, lane_y=133 + dy)

    for t in range(-48, tail + 1):
        if fault == "gap" and t == -18:
            continue
        actor = dict(role=role, form=role, hp=86)
        combat = {28: dict(role=26, form=26, hp=0), 29: dict(role=35, form=35, hp=120), 36: actor}
        if fault == "solo":
            del combat[29]
        if fault == "extra_enemy":
            combat[30] = dict(role=64, form=64, hp=1)
        if fault == "changed_enemy":
            combat[29]["role"] = combat[29]["form"] = 44
        if fault == "both_live":
            combat[28]["hp"] = 100
        if fault == "both_down":
            combat[29]["hp"] = 0
        if fault == "damage" and t >= 0:
            combat[29]["hp"] -= 9
        if fault == "wounded" and t >= 0:
            actor["hp"] -= 6
        if fault == "summon":
            actor["role"] = 26
        stock = before if t < 0 or (fault == "flicker" and t == 4) else after
        items = [dict(id=k, count=v, slot=i + 1) for i, (k, v) in enumerate(stock.items())]
        if fault == "swapped" and t >= 0:
            items[1]["slot"], items[2]["slot"] = items[2]["slot"], items[1]["slot"]
        pose = POSES[t] if -21 <= t < 0 else 0xF40EB if t == 0 else 0xF7148
        if (fault == "pose" and t == -10) or (fault == "finish" and t == 0):
            pose = 0xF7148
        score = 100000 + 10000 * (t >= 0)
        if fault == "bad_score" and t >= 0:
            score -= 5000
        if fault == "early_score" and t == -1:
            score += 10000
        p = dict(
            character_id=hero,
            lives_with_current=1,
            position_valid=True,
            form_hint=None,
            item_candidates=[r for r in items if r["count"]],
            spent_seals=[r for r in items if not r["count"]],
            inventory_slot_count=len(items),
            selected_slot=1,
            hud_item_id=WATER,
            hud_item_count=stock[WATER],
            panel_closed=True,
            open_panel=None,
            panel_slots=[],
            gauge_full=1,
            gauge_pixels=15,
            gauge_max_hint=False,
            hp_pixels=actor["hp"],
            shape=pose,
            weapon_id_hint="0x0249",
            score=score,
            center_x=200 + sign * max(0, 1 + 3 * t),
            lane_y=133 - max(0, t),
        )
        if fault == "slot":
            p["selected_slot"] = 2
        if fault == "count":
            p["hud_item_count"] += 1
        if fault == "weapon":
            p["weapon_id_hint"] = None
        if fault == "early_move" and t == -2:
            p["center_x"] += 6
        if fault == "gauge" and t >= 0:
            p["gauge_pixels"] += 1
        if fault == "panel" and t == -6:
            p.update(open_panel=True, panel_closed=False)
        drops = []
        if t >= -21:
            if fault != "no_control":
                drops.append(order(88, 5))
            if fault == "other_change" and t < 0:
                drops.append(order(70, 1))
            if t < 0 or fault == "stays" or (fault == "blinks" and t == 8):
                dist = 39 if fault == "far" else 3 + 2 * max(0, -10 - t)
                drops.append(order(dist, 20 if fault == "off_lane" else 4))
                if fault == "duplicate":
                    drops.append(drops[-1])
            if fault == "unstable" and t == -5:
                drops.pop()
            drops.append(dict(kind="inventory", item_id=WATER, center_x=212, lane_y=139))
        pad = UP | RIGHT
        if t == -47 and fault != "never_A":
            pad = A
        if t == -19:
            pad = {"input": B, "panel_key": C, "use": D, "discard": B | C}.get(fault, pad)
        state = dict(
            players={1: p},
            chapter_signal=8,
            camera=dict(x=cx, y=28),
            drops=drops,
            pause_combat=(fault == "pause" and t == -3),
            position_suspended=False,
        )
        if fault == "other_seat":
            state["players"][2] = p
        if fault == "danger" and t == 2:
            state["hit_lanes"] = [True]
        if fault == "prompt" and t == 3:
            state["prompt"] = "menu"
        receipt = []
        if fault == "normal" and t == 0:
            receipt = [
                dict(
                    frame=origin,
                    start=origin - 21,
                    seat=1,
                    event="实收",
                    item=REFILL,
                    before=before,
                    after=after,
                    gains={GAN: 1, CHENG: 1, XU: 1},
                    xy=[cx + 3 + 200, 165],
                )
            ]
        if raw:
            p["sprite_index"] = 0
            state["sprites"] = [(180, 70, 40, 64, 3, 0, p.pop("shape"))]
            if t == -10:
                if fault == "index":
                    p["sprite_index"] = -1
                if fault == "empty":
                    state["sprites"] = []
                if fault == "pose_mismatch":
                    p["shape"] = 1
                if fault == "short":
                    state["sprites"] = [(3, 42)]
                if fault == "hidden":
                    p["position_valid"] = False
        b.observe(
            origin + t,
            state,
            combat,
            pad,
            receipts=receipt,
            post=fault == "post",
            opening=fault == "opening",
        )
    return b.report()


class TestOrderEvidence(unittest.TestCase):
    def test_live_sprites_match_review_without_trusting_an_invalid_pose(self):
        self.assertEqual(sample(raw=True), sample())
        for broken in ("index", "empty", "pose_mismatch", "short", "hidden"):
            with self.subTest(broken=broken):
                self.assertFalse(sample(broken, raw=True)["consistent"])

    def test_confirm_and_locate_without_assigning_A(self):
        for mode, mirror, frame, cam in [("", False, 1000, 80), ("never_A", True, 700, 35)]:
            r = sample(mode, mirror=mirror, origin=frame, cx=cam)
            self.assertTrue(r["consistent"])
            self.assertEqual(r["orders"], 1)
            self.assertEqual(r["seal_gains"], {GAN: 1, CHENG: 1, XU: 1})
            self.assertEqual(
                (r["gauge_start"], r["gauge_end"], r["water_start"], r["water_end"]), (79, 79, 3, 3)
            )
            self.assertEqual((r["spent_bars"], r["picked"], r["used"], r["margin"]), (0, 0, 0, 0))
            (e,) = r["events"]
            self.assertEqual((e["event"], e["phase"], e["source"]), ("order", "battle", "pickup_pose"))
            self.assertEqual((e["start"], e["frame"], e["confirmed"]), (frame - 21, frame, frame + 8))
            self.assertEqual(e["xy"], [cam + (197 if mirror else 203), 165])

    def test_wait_full_eight_frames(self):
        for delay in (0, 1, 7):
            r = sample(tail=delay)
            self.assertIsNotNone(r["pickup_pending"])
            self.assertFalse(r["consistent"])
            self.assertEqual(r["orders"], 0)

    def test_real_receipt_takes_priority(self):
        r = sample("normal")
        self.assertTrue(r["consistent"])
        self.assertEqual([e["source"] for e in r["events"]], ["receipt"])

    def test_reject_incomplete_or_contradictory_evidence(self):
        for fault in (
            "variant solo extra_enemy changed_enemy both_live both_down damage wounded summon "
            "cap grey partial double extra drink_delta gap flicker swapped pose finish bad_score "
            "early_score slot count weapon early_move gauge panel no_control other_change stays "
            "blinks far off_lane duplicate unstable input panel_key use discard pause other_seat "
            "danger prompt post opening"
        ).split():
            with self.subTest(fault=fault):
                got = sample(fault)
                self.assertEqual((got["orders"], got["seal_gains"]), (0, {}))
                self.assertFalse(got["consistent"])


if __name__ == "__main__":
    unittest.main()
