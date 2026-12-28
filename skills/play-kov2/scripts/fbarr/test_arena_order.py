"""Synthetic 1P order accounting. No game, filesystem fixtures or input playback."""

import unittest

if __package__:
    from .arena_balance import A, B, C, D, HEROES, REFILL, WATER, Balance
else:
    from arena_balance import A, B, C, D, HEROES, REFILL, WATER, Balance


NIU, ZHOU, GAN, XIA = "0x0234", "0x0236", "0x0235", "0x022E"


def observe_case(post, fault="", *, tail=8, mirror=False, receipt=False):
    """Relative times are centered on the observed bag gain."""
    start = -19 if post else -18
    origin = 7000
    roles = (39, 31) if post else (26, 35)
    b = Balance(roles)
    hero = 11 if fault == "other" else 10
    body = dict(role=HEROES[hero], form=HEROES[hero], hp=90)
    combat = {
        28: dict(role=roles[0], form=roles[0], hp=0),
        29: dict(role=roles[1], form=roles[1], hp=0 if post else 120),
        36: body,
    }
    old = {WATER: 4, NIU: 9, ZHOU: 9, GAN: 2, XIA: 4} if post else {WATER: 3, NIU: 6, ZHOU: 4}
    pair = [GAN, XIA] if post else [NIU, ZHOU]
    if fault == "single":
        del old[pair.pop()]
    if fault == "cap" and post:
        del old[NIU]
    if fault == "cap" and not post:
        old[GAN] = 9
    new = old.copy()
    for k in pair:
        new[k] += 1
    if fault == "water":
        new[WATER] += 1
    if fault == "partial":
        new[pair[1]] -= 1
    if fault == "double":
        new[pair[0]] += 1
    if fault == "new":
        new["0x0230"] = 1
    sign = -1 if mirror else 1

    def drop(x, y):
        return dict(kind=REFILL, center_x=200 + sign * x, lane_y=135 + y)

    for t in range(start - 2, tail + 1):
        if fault == "gap" and t == -8:
            continue
        pad = A if (start <= t < start + 4 if post else t in (start, -12, -8, -4, 0, 4, 8)) else 0
        if t == start and fault == "no_A":
            pad = 0
        if t == -6 and fault in ("panel_key", "use", "discard"):
            pad = {"panel_key": C, "use": D, "discard": B | C}[fault]
        pose, dx = 0x50778, 0
        if t == -17:
            pose, dx = 0x5A20D, 11
        elif -16 <= t < 0:
            pos = (t + 16) // 4
            pose = (0x5A384, 0x5A502, 0x5A69C, 0x5942D)[pos]
            dx = (9, 5, 5, 11)[pos]
        if fault == "animation" and t == -11:
            pose = 0x50974
        if fault == "travel" and t == -3:
            dx = 13
        dy = 17 if fault == "offlane" else 7
        drops = []
        if post:
            if fault != "no_control":
                drops.append(drop(-8, -4))
            blink = (t + 21) % 4 < 2
            if blink and not (fault == "lost_control" and t >= 0):
                drops.append(drop(64, -11))
            if (blink and t < 0 and not (fault == "broken_blink" and t == -4)) or (
                fault == "return" and t == 5
            ):
                drops.append(drop(40 if fault == "distant" else 7, dy))
                if fault == "duplicate":
                    drops.append(drops[-1])
        else:
            if t >= -12 and not (fault == "no_control" or fault == "lost_control" and t >= 0):
                far = 90 + min(t, 1) * 2
                if t == 0 and fault == "reverse_far":
                    far -= 6
                drops.append(drop(far, 2))
            if -3 <= t < 0 or t == 4 and fault == "return":
                step = -4 if fault == "reverse" else 4
                x = (38 if fault == "distant" else 36) + (-t - 1) * step
                if not (fault == "missing" and t == -2):
                    drops.append(drop(x, dy))
                if fault == "duplicate":
                    drops.append(drops[-1])
        stock = old if t < 0 or (fault == "flicker" and t == 4) else new
        rows = [dict(slot=i, id=k, count=v) for i, (k, v) in enumerate(stock.items(), 1)]
        if fault == "slots" and t >= 0:
            rows[-1]["slot"], rows[-2]["slot"] = rows[-2]["slot"], rows[-1]["slot"]
        score = 20000 + (10000 if post and t >= 0 else 0)
        if fault == "score" and t >= 0:
            score += 5000
        if fault == "early_score" and t == -1:
            score += 10000
        p = dict(
            character_id=hero,
            lives_with_current=1,
            position_valid=True,
            hp_pixels=90,
            center_x=200 + sign * dx,
            lane_y=135,
            shape=pose,
            score=score,
            panel_closed=True,
            gauge_full=1,
            gauge_pixels=30,
            inventory_slot_count=len(rows),
            item_candidates=rows,
            selected_slot=1,
            hud_item_id=WATER,
            hud_item_count=old[WATER],
            weapon_id_hint="0x0241",
        )
        s = dict(
            chapter_signal=8,
            players={1: p},
            pause_combat=False,
            position_suspended=False,
            hit_lanes=[],
            hit_labels=[],
            enemies=[] if post else [dict(slot=2)],
            camera=dict(x=120, y=30),
            drops=drops,
        )
        if t == -6:
            if fault == "panel":
                p["open_panel"] = "items"
            if fault == "hp":
                body["hp"] = p["hp_pixels"] = 89
            if fault == "enemy":
                combat[28]["hp"] = 2
            if fault == "unknown":
                combat[30] = dict(role=31, form=31, hp=0)
            if fault == "camera":
                s["camera"]["x"] += 1
            if fault == "attack":
                s["edge_attacks"] = [dict(slot=1)]
            if fault == "gauge":
                p["gauge_pixels"] += 1
        rs = []
        if receipt and t == 0:
            rs = [
                dict(
                    frame=origin,
                    event="实收",
                    seat=1,
                    start=origin + start,
                    item=REFILL,
                    xy=[320, 165],
                    before=old,
                    after=new,
                    gains={k: 1 for k in pair},
                )
            ]
        b.observe(origin + t, s, combat, pad, post=post, receipts=rs)
    return b.report()


class OrderTests(unittest.TestCase):
    def test_moving_and_blinking_order(self):
        for post in (False, True):
            for mirror in (False, True):
                with self.subTest(post=post, mirror=mirror):
                    got = observe_case(post, mirror=mirror)
                    self.assertTrue(got["consistent"])
                    self.assertEqual(
                        (got["orders"], got["new_seals"], got["picked"], got["used"]), (1, 0, 0, 0)
                    )
                    self.assertEqual(got["seal_gains"], {GAN: 1, XIA: 1} if post else {NIU: 1, ZHOU: 1})
                    (row,) = got["events"]
                    self.assertEqual((row["event"], row["source"], row["item"]), ("order", "A", REFILL))
                    self.assertEqual((row["frame"], row["confirmed"]), (7000, 7008))
                    self.assertEqual(row["start"], 6981 if post else 6982)
                    self.assertEqual(row["xy"], [320 + (-1 if mirror else 1) * (7 if post else 36), 172])
                    self.assertEqual(row["phase"], "post" if post else "battle")

    def test_follow_up_is_required(self):
        for post in (False, True):
            got = observe_case(post, tail=7)
            self.assertFalse(got["consistent"])
            self.assertIsNotNone(got["pickup_pending"])
            self.assertEqual(got["orders"], 0)

    def test_original_proof_wins(self):
        for post in (False, True):
            got = observe_case(post, receipt=True)
            self.assertTrue(got["consistent"])
            self.assertEqual([e["source"] for e in got["events"]], ["receipt"])
            self.assertEqual(got["orders"], 1)

    def test_decline_unconfirmed_changes(self):
        common = (
            "single",
            "cap",
            "partial",
            "double",
            "new",
            "water",
            "other",
            "slots",
            "no_A",
            "animation",
            "travel",
            "offlane",
            "no_control",
            "lost_control",
            "return",
            "distant",
            "duplicate",
            "discard",
            "use",
            "panel_key",
            "panel",
            "gap",
            "camera",
            "enemy",
            "unknown",
            "attack",
            "gauge",
            "hp",
            "flicker",
            "score",
            "early_score",
        )
        for post in (False, True):
            extra = ("broken_blink",) if post else ("missing", "reverse", "reverse_far")
            for fault in common + extra:
                with self.subTest(post=post, fault=fault):
                    got = observe_case(post, fault)
                    self.assertFalse(got["consistent"])
                    self.assertFalse(got["seal_gains"])
                    self.assertEqual((got["picked"], got["orders"], got["new_seals"]), (0, 0, 0))


if __name__ == "__main__":
    unittest.main()
