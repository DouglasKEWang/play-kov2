"""Synthetic ordinary Kongming dual-fan observations. No emulator or saved state."""

from copy import deepcopy
from struct import pack_into
import unittest

if __package__:
    from . import pgm
    from .arena_fans import FIRE, ICE, SWORD, FanSwap, fan_hand
else:
    import pgm
    from arena_fans import FIRE, ICE, SWORD, FanSwap, fan_hand

WATER = "0x021B"
MODELS = {ICE: 0x387480, FIRE: 0x3874C0}


def motion(x, y, mode=2):
    return dict(mode=mode, world_x=x, world_y=y, vertical_offset=0, attack_group=0)


class Room:
    def __init__(self, target=FIRE, *, slot=4, selected=None):
        self.f, self.actions = 1000, []
        self.target, self.old = target, ICE if target == FIRE else FIRE
        self.ram = bytearray(0x20000)
        self.ram[0x13AD1] = 8
        self.ram[0x13DD4:0x13DD7] = bytes((2, 0, 5))
        self.ram[0x13DDA] = 128
        self.ram[0x11534] = 8
        self.p = dict(
            character_id=5,
            lives_with_current=1,
            position_valid=True,
            center_x=170,
            lane_y=190,
            inventory_slot_count=8,
            spent_seals=[],
            pose_hint=None,
            form_hint=None,
        )
        self.s = dict(
            players={1: self.p},
            chapter_signal=8,
            position_suspended=False,
            camera={"x": 200, "y": 30},
            enemies=[],
            edge_attacks=[],
            hit_lanes=[],
            hit_labels=[],
        )
        self.c = {36: dict(role=5, form=5, hp=61)}
        self.m = {36: motion(370, 220)}
        self.slots = (28, 29)
        for i, role in zip(self.slots, (39, 31) if target == FIRE else (44, 23)):
            self.c[i] = dict(role=role, form=role, hp=0)
            self.m[i] = motion(412, 202, 11)
        if target == ICE:
            self.m[28]["vertical_offset"] = -85
        self.ids = ["0x022C", SWORD, target, WATER, "0x0236", "0x021E", "0x023A", "0x0235"]
        self.counts = [3, 1, 1, 6, 9, 4, 7, 5]
        self.bag()
        self.model(self.old)
        self.closed(slot if selected is None else selected)
        after = dict(zip(self.ids, self.counts))
        self.receipt = dict(
            frame=980,
            start=961,
            seat=1,
            event="实收",
            item=WATER,
            before={**after, WATER: 5},
            after=after,
            gains={WATER: 1},
        )
        self.ai = FanSwap(target, self.receipt)

    def model(self, code, hint=True):
        pack_into(">IIHH", self.ram, 0xDB86, MODELS[code], 0xA00000, 2, 0x0200)
        self.p["weapon_id_hint"] = code if hint else None

    def bag(self):
        rows = []
        for j, (k, n) in enumerate(zip(self.ids, self.counts)):
            rows.append(dict(slot=j + 1, id=k, count=n))
            pack_into(">HBB", self.ram, 0x114D4 + 4 * j, int(k, 16), n, 0)
        self.p["item_candidates"] = rows

    def hud(self, slot):
        row = self.p["item_candidates"][slot - 1]
        self.p.update(selected_slot=slot, hud_item_id=row["id"], hud_item_count=row["count"])

    def wheel(self, slot, *, lag=None):
        self.ram[0x114CA:0x114CC] = bytes((1, 0))
        self.ram[0x114D0] = slot - 1
        self.s["pause_combat"] = True
        rows = [
            dict(r, selected=r["slot"] == slot, direction=d)
            for r, d in zip(self.p["item_candidates"], (8, 9, 6, 3, 2, 1, 4, 7))
        ]
        # A closed-only supplemental reader may be silent during item selection.
        self.p.update(open_panel="items", panel_closed=False, panel_slots=rows, weapon_id_hint=None)
        self.hud(slot if lag is None else lag)

    def closed(self, slot=3, *, lag=None):
        self.ram[0x114CA:0x114CC] = bytes(2)
        self.ram[0x114D0] = slot - 1
        self.s["pause_combat"] = False
        self.p.update(open_panel=None, panel_closed=True, panel_slots=[])
        self.hud(slot if lag is None else lag)

    def step(self, *, safe=True):
        before = deepcopy((self.s, self.c, self.m, self.ram))
        ans = self.ai.poll(self.f, self.s, self.c, self.m, self.slots, ram=self.ram, safe=safe)
        self.f += 1
        assert before == (self.s, self.c, self.m, self.ram)
        if ans is None:
            return None
        mask = ans[0]
        assert mask in (0, pgm.RIGHT, pgm.UP | pgm.LEFT, pgm.C, pgm.D)
        assert not mask & (pgm.START | pgm.COIN | pgm.A | pgm.B)
        self.actions.append(mask)
        assert self.actions.count(pgm.D) <= 1
        return mask

    def until(self, mask, limit=40, **kwargs):
        for _ in range(limit):
            now = self.step(**kwargs)
            if mask == now:
                return
            if now is None:
                break
        raise AssertionError((mask, self.actions, self.ai.events))

    def pick(self):
        self.until(pgm.C)
        self.wheel(4)
        self.until(pgm.RIGHT)
        self.wheel(3, lag=4)
        assert self.step() == 0
        self.wheel(3)
        self.until(pgm.C)
        assert self.step() == 0
        self.closed(lag=4)
        assert self.step() == 0
        self.closed()
        self.until(pgm.D)

    def switched(self):
        self.ids[2] = self.old
        self.bag()
        self.closed()
        self.model(self.target, False)


class TestFanSwap(unittest.TestCase):
    def test_endgame_hand_matches_the_next_selected_pair(self):
        if __package__:
            from .arena_fans import preferred
        else:
            from arena_fans import preferred
        for before, after, weapon in [
            ((39, 31), (23, 44), FIRE),
            ((23, 44), (43, 37), ICE),
            ((37, 43), (33, 28), FIRE),
            ((37, 43), (39, 31), None),
            ((43, 37), (42, 40), None),
            ((43, 31), (28, 33), None),
        ]:
            self.assertEqual(preferred(before, after), weapon)

    def test_fire_fan_only_after_both_have_retired(self):
        r = Room(FIRE)
        for i, role in zip((28, 29), (43, 37)):
            r.c[i].update(role=role, form=role)
        r.pick()
        r.switched()
        for _ in range(20):
            if r.step() is None:
                break
        self.assertTrue(r.ai.success)
        self.assertEqual(r.actions.count(pgm.D), 1)
        self.assertEqual(fan_hand(r.ram, r.s, r.c), FIRE)

    def test_both_directions_after_last_order_or_water(self):
        for target in (FIRE, ICE):
            with self.subTest(target=target):
                r = Room(target)
                if target == FIRE:
                    after = r.receipt["after"]
                    before = {**after, "0x023A": 6, "0x0235": 4}
                    r.ai = FanSwap(
                        target,
                        {
                            **r.receipt,
                            "before": before,
                            "item": "seal_refill",
                            "gains": {"0x023A": 1, "0x0235": 1},
                        },
                    )
                self.assertEqual(fan_hand(r.ram, r.s, r.c), r.old)
                r.pick()
                self.assertFalse(r.ai.success)
                r.m[36]["mode"] = 6
                for _ in range(9):
                    self.assertEqual(r.step(), 0)
                r.switched()
                self.assertEqual(fan_hand(r.ram, r.s, r.c), target)
                for _ in range(11):
                    self.assertEqual(r.step(), 0)
                r.m[36]["mode"] = 2
                self.assertEqual(r.step(), 0)
                self.assertIsNone(r.step())
                self.assertTrue(r.ai.success)
                self.assertEqual(r.actions.count(pgm.C), 2)
                self.assertEqual(r.actions.count(pgm.D), 1)
                self.assertEqual(r.ai.slot, 3)
                self.assertEqual(r.ids[1], SWORD)
                self.assertIsNone(r.step())

    def test_actual_slot_changes_after_reordering_the_entire_bag(self):
        r = Room(target=ICE)
        r.ids[2], r.ids[7] = r.ids[7], r.ids[2]
        r.counts[2], r.counts[7] = r.counts[7], r.counts[2]
        r.bag()
        r.until(pgm.C)
        r.wheel(4)
        r.until(pgm.UP | pgm.LEFT)
        r.wheel(8)
        r.until(pgm.C)
        r.closed(8)
        r.until(pgm.D)
        self.assertEqual(r.ai.slot, 8)
        r.ids[7] = FIRE
        r.bag()
        r.closed(8)
        r.model(ICE)
        r.until(None)
        self.assertTrue(r.ai.success)
        self.assertEqual(r.ids[1], SWORD)

    def test_lag_after_open_and_abort_does_not_restart_selection(self):
        r = Room()
        r.until(pgm.C)
        self.assertEqual(r.step(safe=False), 0)
        r.wheel(4)
        r.until(pgm.C)
        r.closed(4)
        self.assertIsNone(r.step())
        self.assertEqual([k for k in r.actions if k], [pgm.C, pgm.C])
        self.assertFalse(r.ai.success)

    def test_already_selected_still_observes_and_never_retries(self):
        r = Room(slot=3)
        self.assertEqual(r.step(), 0)
        r.until(pgm.D)
        self.assertNotIn(pgm.C, r.actions)
        r.until(None, limit=52)
        self.assertFalse(r.ai.success)
        self.assertEqual(r.actions.count(pgm.D), 1)
        r.switched()
        self.assertIsNone(r.step())

    def test_no_fresh_receipt_or_wrong_bag(self):
        for change in (
            None,
            dict(event="观察"),
            dict(seat=2),
            dict(frame=1000),
            dict(gains={}),
            dict(item="seal_refill"),
            dict(before={}),
            dict(after={WATER: 6}),
        ):
            r = Room()
            r.ai = FanSwap(FIRE, None if change is None else {**r.receipt, **change})
            self.assertIsNone(r.step())
            self.assertEqual(r.actions, [])
        with self.assertRaises(ValueError):
            FanSwap(SWORD, {})

    def test_only_retired_pair_without_additional_threats(self):
        for issue in (
            "live",
            "third",
            "form",
            "role",
            "wrong_pair",
            "missing",
            "other",
            "dying",
            "motion",
            "hit_lanes",
            "hit_labels",
            "edge_attacks",
            "transition",
            "moving",
            "safe",
        ):
            with self.subTest(issue=issue):
                r = Room()
                if issue == "live":
                    r.c[29]["hp"] = 1
                if issue == "third":
                    r.c[30] = dict(hp=1, role=48, form=48)
                if issue == "other":
                    r.c[38] = dict(hp=1)
                if issue == "form":
                    r.c[36]["form"] = 44
                if issue == "role":
                    r.c[36]["role"] = 44
                if issue == "wrong_pair":
                    r.c[29].update(role=44, form=44)
                if issue == "missing":
                    del r.c[29]
                if issue == "dying":
                    r.m[29]["mode"] = 8
                if issue == "motion":
                    r.m[29]["attack_group"] = 1
                if issue == "moving":
                    r.m[36]["mode"] = 3
                if issue in ("hit_lanes", "hit_labels", "edge_attacks", "transition"):
                    r.s[issue] = [1]
                self.assertIsNone(r.step(safe=issue != "safe"))
                self.assertFalse(r.actions)

    def test_identity_raw_ownership_and_slots_required(self):
        for offset in (
            0x13AD1,
            0x13DD6,
            0x13DDA,
            0xDB86,
            0xDB8A,
            0xDB8E,
            0xDB90,
            0x11534,
            0x114CA,
            0x114D4 + 4,
            0x114D4 + 9,
            0x114D4 + 10,
            0x114D4 + 28,
        ):
            with self.subTest(offset=offset):
                r = Room()
                r.ram[offset] ^= 1
                self.assertIsNone(fan_hand(r.ram, r.s, r.c))
                self.assertIsNone(r.step())
        r = Room()
        r.p["weapon_id_hint"] = FIRE
        self.assertIsNone(fan_hand(r.ram, r.s, r.c))
        self.assertIsNone(r.step())
        for issue in ("spare", "sword", "duplicate", "count", "grey", "extra"):
            r = Room()
            if issue == "spare":
                r.ids[2] = ICE
            if issue == "sword":
                r.ids[1] = "0x022B"
            if issue == "duplicate":
                r.ids[1] = FIRE
            if issue == "count":
                r.counts[2] = 2
            if issue == "extra":
                r.ids[7] = "0x0262"
            if issue == "grey":
                r.p["spent_seals"] = [dict(slot=7, id="0x023A", count=0)]
            r.bag()
            self.assertIsNone(fan_hand(r.ram, r.s, r.c))
            self.assertIsNone(r.step())

    def test_interrupt_only_closes_owned_menu(self):
        r = Room()
        r.wheel(4)
        self.assertIsNone(r.step())
        self.assertFalse(r.actions)
        for danger in ("hit_lanes", "low_hp", "unsafe", "inventory"):
            r = Room()
            r.until(pgm.C)
            r.wheel(4)
            if danger == "hit_lanes":
                r.s["hit_lanes"] = [1]
            if danger == "low_hp":
                r.c[36]["hp"] -= 1
            if danger == "inventory":
                r.counts[3] -= 1
                r.bag()
            r.until(pgm.C, safe=danger != "unsafe")
            r.closed()
            self.assertIsNone(r.step())
            self.assertFalse(r.ai.success)
            self.assertNotIn(pgm.D, r.actions)
            self.assertNotIn(pgm.RIGHT, r.actions)
        r = Room()
        r.until(pgm.C)
        r.wheel(4)
        r.p["open_panel"] = "armor"
        self.assertIsNone(r.step())
        self.assertEqual(r.actions.count(pgm.C), 1)

    def test_wrong_wheel_or_delayed_hud_never_selects_blindly(self):
        for problem in ("direction", "wrong_key", "amount", "highlight", "missing", "hud", "index"):
            with self.subTest(problem=problem):
                r = Room()
                r.until(pgm.C)
                r.wheel(4)
                rows = r.p["panel_slots"]
                if problem == "direction":
                    rows[2]["direction"] = 1
                if problem == "wrong_key":
                    rows[2]["id"] = SWORD
                if problem == "amount":
                    rows[2]["count"] = 2
                if problem == "highlight":
                    rows[2]["selected"] = True
                if problem == "missing":
                    rows.pop()
                if problem == "hud":
                    r.p["hud_item_id"] = SWORD
                if problem == "index":
                    r.ram[0x114D0] = 2
                r.until(pgm.C)
                r.closed()
                self.assertIsNone(r.step())
                self.assertNotIn(pgm.RIGHT, r.actions)
                self.assertNotIn(pgm.D, r.actions)

    def test_closing_and_panel_disappearance_require_fresh_proof(self):
        for field in ("selected_slot", "hud_item_id", "hud_item_count", "raw", "closed", "panel"):
            r = Room()
            r.until(pgm.C)
            r.wheel(4)
            r.until(pgm.RIGHT)
            r.wheel(3)
            r.until(pgm.C)
            r.closed()
            if field == "selected_slot":
                r.p[field] = 2
            if field == "hud_item_id":
                r.p[field] = SWORD
            if field == "hud_item_count":
                r.p[field] = 2
            if field == "raw":
                r.ram[0x114D0] = 1
            if field == "closed":
                r.p["panel_closed"] = None
            if field == "panel":
                r.p["panel_slots"] = [{}]
            r.until(None)
            self.assertNotIn(pgm.D, r.actions)

    def test_after_d_two_consecutive_proofs_and_no_new_keys(self):
        for issue in ("tag", "hud", "wrong_slot", "missing_old", "inventory", "pose", "danger"):
            with self.subTest(issue=issue):
                r = Room(slot=3)
                r.until(pgm.D)
                r.switched()
                self.assertEqual(r.step(), 0)
                if issue == "tag":
                    r.model(r.old)
                if issue == "hud":
                    r.hud(2)
                if issue == "wrong_slot":
                    r.ids[1], r.ids[2] = r.ids[2], r.ids[1]
                    r.bag()
                    r.closed(2)
                if issue == "missing_old":
                    r.ids[2] = FIRE
                    r.bag()
                if issue == "inventory":
                    r.counts[3] -= 1
                    r.bag()
                if issue == "pose":
                    r.p["pose_hint"] = "unknown"
                if issue == "danger":
                    r.c[29]["hp"] = 1
                r.until(None, limit=55)
                self.assertFalse(r.ai.success)
                self.assertEqual([k for k in r.actions if k], [pgm.D])

    def test_no_identity_reuse_or_discontinuous_frame(self):
        for issue in ("skip", "slot_change", "position", "hp", "external_menu", "phase"):
            r = Room(slot=3)
            r.step()
            if issue == "skip":
                r.f += 1
            if issue == "slot_change":
                r.c[28], r.c[29] = r.c[29], r.c[28]
            if issue == "position":
                r.m[36]["world_x"] += 1
            if issue == "hp":
                r.c[36]["hp"] -= 1
            if issue == "external_menu":
                r.wheel(3)
            if issue == "phase":
                r.s["transition"] = True
            self.assertIsNone(r.step())
            self.assertFalse(any(r.actions))


if __name__ == "__main__":
    unittest.main()
