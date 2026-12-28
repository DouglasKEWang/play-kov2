"""Per-encounter accounting from synthetic pre-step observations."""

import json
import unittest
from copy import deepcopy

if __package__:
    from . import arena_balance as ledger, pgm
else:
    import arena_balance as ledger
    import pgm


WATER, NIU, XU, TIGER = "0x021B", "0x0234", "0x0231", "0x0239"


class Meter:
    def __init__(self, bag=None, units=320, roles=(30, 36)):
        self.f = 0
        self.obs = ledger.Balance(roles)
        self.p = dict(
            character_id=5,
            lives_with_current=1,
            panel_closed=True,
            position_valid=True,
            center_x=140,
            lane_y=176,
            score=0,
        )
        self.s = dict(
            chapter_signal=8, players={1: self.p}, camera=dict(x=10, y=0), drops=[], pause_combat=False
        )
        self.c = {36: dict(role=5, form=5, hp=100)}
        self.power(units)
        self.stock(bag or {})

    def power(self, units):
        self.p.update(
            gauge_full=units // 64,
            gauge_pixels=64 if units == 320 else units % 64,
            gauge_max_hint=units == 320,
        )

    def stock(self, items):
        rows = [dict(id=k, slot=i, count=n) for i, (k, n) in enumerate(items.items(), 1)]
        self.p.update(
            inventory_slot_count=len(rows),
            item_candidates=[i for i in rows if i["count"]],
            spent_seals=[i for i in rows if not i["count"]],
        )

    def select(self, code, n=1):
        self.p.update(hud_item_id=code, hud_item_count=n, selected_slot=1)

    def step(self, pad=0, **opts):
        self.obs.observe(self.f, self.s, self.c, pad, **opts)
        self.f += 1

    def collect(self, code, bag):
        kind = "inventory" if code != ledger.REFILL else code
        value = code if kind == "inventory" else None
        self.s["drops"] = [dict(kind=kind, center_x=140, lane_y=176, item_id=value)]
        self.step(pgm.A, post=True)
        self.s["drops"] = []
        self.stock(bag)
        self.step(post=True)

    def read(self):
        return json.loads(json.dumps(self.obs.report()))


class TestBalance(unittest.TestCase):
    def test_one_drink_and_one_new_bottle_across_two_bosses(self):
        t = Meter({WATER: 1}, units=19)
        t.select(WATER)
        t.step(pgm.D)
        t.stock({})
        t.step()
        self.assertFalse(t.read()["consistent"])
        t.power(320)
        t.step()
        t.power(64)
        t.step()
        t.collect(WATER, {WATER: 1})
        r = t.read()
        self.assertTrue(r["consistent"])
        self.assertEqual((r["water_start"], r["water_end"], r["used"], r["picked"]), (1, 1, 1, 1))
        self.assertEqual(
            (r["water_gain"], r["water_overflow"], r["spent_bars"], r["margin"]), (301, 19, 4, 1)
        )
        self.assertEqual(r["by_phase"]["post"]["picked"], 1)

    def test_credit_is_unique_per_press_with_cumulative_receipts(self):
        t = Meter()
        receipts = []
        for count in (1, 2):
            start = t.f
            t.step(pgm.A, receipts=receipts, post=True)
            t.stock({WATER: count})
            receipts.append(
                dict(
                    frame=t.f,
                    start=start,
                    event="实收",
                    seat=1,
                    item=WATER,
                    xy=[150, 176],
                    before={WATER: 1} if count == 2 else {},
                    after={WATER: count},
                    gains={WATER: 1},
                )
            )
            t.step(receipts=receipts * 2, post=True)
            t.step(receipts=receipts, post=True)
        r = t.read()
        self.assertEqual((r["picked"], r["margin"], r["water_error"]), (2, 10, 0))

    def test_order_revives_grey_and_respects_nine(self):
        t = Meter({NIU: 0, XU: 9, TIGER: 2})
        t.collect(ledger.REFILL, {NIU: 1, XU: 9, TIGER: 3})
        r = t.read()
        self.assertTrue(r["consistent"])
        self.assertEqual((r["orders"], r["new_seals"], r["seal_gains"]), (1, 0, {NIU: 1, TIGER: 1}))
        self.assertEqual(r["events"][-1]["revived"], [NIU])

    def test_order_next_to_a_seal_follows_the_actual_gain(self):
        for dx, post, nearby, missing, complete in (
            (39, True, True, True, True),
            (41, True, True, True, True),
            (39, False, True, True, True),
            (39, True, False, True, True),
            (39, True, True, False, True),
            (39, True, True, True, False),
        ):
            with self.subTest(dx=dx, post=post, nearby=nearby, missing=missing, complete=complete):
                t = Meter({NIU: 6, XU: 2, WATER: 3})
                seal = dict(kind="inventory", item_id=TIGER, center_x=153, lane_y=178)
                order = dict(kind=ledger.REFILL, center_x=140 + dx, lane_y=180)
                t.s["drops"] = [seal, order] if nearby else [order]
                t.step(pgm.A, post=post)
                if missing:
                    t.s["drops"].remove(order)
                t.stock({NIU: 7, XU: 3 if complete else 2, WATER: 3})
                for _ in range(10):
                    t.step(post=post)
                r = t.read()
                ok = dx == 39 and post and nearby and missing and complete
                self.assertEqual(r["consistent"], ok)
                self.assertEqual((r["orders"], r["new_seals"], r["picked"]), (int(ok), 0, 0))
                if ok:
                    self.assertEqual(r["events"][-1]["xy"], [189, 180])
                    self.assertEqual(r["seal_gains"], {NIU: 1, XU: 1})

    def test_ally_requires_matching_body_and_stock_loss(self):
        for role in (30, 42):
            t = Meter({NIU: 1})
            t.select(NIU)
            t.step(pgm.D)
            t.stock({NIU: 0})
            t.step()
            t.c[36]["role"] = role
            t.step()
            t.c[36]["role"] = 5
            t.step()
            self.assertEqual(t.read()["seal_uses"], int(role == 30))
            self.assertIsNone(t.read()["ally_active"])

    def test_unselected_wrong_slot_or_combined_input_is_not_drinking(self):
        for pad, slot in ((0, 1), (pgm.D, 2), (pgm.C | pgm.D, 1)):
            t = Meter({WATER: 1}, units=0)
            t.select(WATER)
            t.p["selected_slot"] = slot
            t.step(pad)
            t.stock({})
            t.power(320)
            t.step()
            r = t.read()
            self.assertEqual((r["used"], r["water_gain"], r["margin"]), (0, 0, None))

    def test_self_discard_cannot_create_credit(self):
        t = Meter({WATER: 1})
        t.step(pgm.B | pgm.C)
        t.stock({})
        t.step()
        t.collect(WATER, {WATER: 1})
        self.assertEqual(t.read()["picked"], 0)
        self.assertFalse(t.read()["consistent"])

    def test_noninteger_spend_and_missing_gauge_are_not_free_power(self):
        t = Meter()
        t.step(opening=True)
        t.p["gauge_full"] = None
        t.step()
        t.power(257)
        t.step()
        r = t.read()
        self.assertEqual((r["spent_bars"], r["margin"], r["missing"]["gauge"]), (0, None, 1))

    def test_bonus_encounter_exempt_and_state_unchanged(self):
        t = Meter(roles=(46, 42))
        old = deepcopy((t.s, t.c))
        t.step()
        self.assertEqual((t.s, t.c), old)
        t.power(256)
        t.step()
        r = t.read()
        self.assertEqual((r["spent_bars"], r["exempt"], r["margin"]), (1, True, None))


if __name__ == "__main__":
    unittest.main()
