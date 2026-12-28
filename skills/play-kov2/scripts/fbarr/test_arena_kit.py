"""Initial C armor and weapon choices for a single synthetic player."""

import unittest

if __package__:
    from . import arena_kit as gear, pgm
else:
    import arena_kit as gear
    import pgm


COAT, SECOND, COMMON, BEAD = "0x0275", "0x026F", "0x026E", "0x022A"


def item(code, x=170, y=171):
    return dict(
        kind="equipment" if code in (COAT, SECOND, COMMON) else "weapon", item_id=code, center_x=x, lane_y=y
    )


class Opening:
    def __init__(self, portrait=1, armor=COAT, **choices):
        self.kit = gear.Kit(portrait, **choices)
        self.old, self.new = self.kit.old, self.kit.new
        self.p = dict(
            character_id=portrait,
            lives_with_current=1,
            position_valid=True,
            panel_closed=True,
            center_x=170,
            lane_y=171,
            weapon_id_hint=self.old,
            gauge_full=5,
            gauge_max_hint=True,
        )
        self.wear(armor)
        self.stock()
        self.s = dict(
            players={1: self.p},
            camera=dict(x=0, y=0),
            chapter_signal=8,
            pause_combat=False,
            drops=[item(self.new)] if self.new else [],
        )
        self.c = {36: dict(hp=128, form=self.kit.role, role=self.kit.role)}
        self.m = {36: dict(world_x=170, world_y=171, vertical_offset=0, mode=2)}
        self.trace, self.events = [], []

    def wear(self, code):
        self.p["equipment_candidates"] = [dict(id=code, slot=1, count=1)] if code else []

    def stock(self, spare=None):
        rows = [dict(id=BEAD, slot=1, count=3)]
        if spare:
            rows.append(dict(id=spare, slot=2, count=1))
        self.p.update(inventory_slot_count=len(rows), item_candidates=rows)

    def step(self, safe=True):
        result = self.kit.decide(len(self.trace), self.s, self.c, self.m, safe=safe)
        self.events.extend(self.kit.events)
        pad = None if result is None else result[0]
        directions = pgm.UP | pgm.DOWN | pgm.LEFT | pgm.RIGHT
        if pad is not None and pad not in (pgm.A, pgm.C, pgm.D) and pad & ~directions:
            raise AssertionError("unexpected button or chord")
        self.trace.append(pad)
        return pad

    def wait(self, pad, safe=True):
        for _ in range(65):
            if self.step(safe) == pad:
                return
        raise AssertionError((pad, self.events))

    def take(self):
        self.wait(pgm.A)
        self.s["drops"] = []
        self.stock(self.new)
        self.step()
        self.step()

    def menu(self, selected=False):
        self.s["pause_combat"] = True
        self.p.update(
            open_panel="items",
            panel_closed=False,
            panel_slots=[
                dict(slot=1, id=BEAD, count=3, selected=not selected, direction=4),
                dict(slot=2, id=self.new, count=1, selected=selected, direction=6),
            ],
        )

    def close(self, slot=2):
        self.s["pause_combat"] = False
        self.p.update(
            open_panel=None,
            panel_closed=True,
            selected_slot=slot,
            hud_item_id=self.new,
            hud_item_count=1,
            panel_slots=[],
        )


class TestKit(unittest.TestCase):
    def test_standard_prefers_protection_quick_prefers_nearby(self):
        for quick in (True, False):
            t = Opening(armor=None, quick=quick)
            t.s["drops"] = [item(COMMON, 140), item(COAT, 235), item(t.new)]
            t.p["gauge_full"] = 3
            self.assertIsNone(t.step())
            t.p["gauge_full"] = 5
            self.assertEqual(t.step(), pgm.LEFT if quick else pgm.RIGHT)
            self.assertEqual(t.kit.target[1], COMMON if quick else COAT)

    def test_dont_pick_through_blink_or_replace_an_equipped_coat(self):
        t = Opening(armor=None)
        t.s["drops"] = [item(COAT), item(t.new, 260)]
        self.assertEqual(t.step(), 0)
        t.s["drops"].pop(0)
        self.assertEqual([t.step(), t.step()], [0, 0])
        t.s["drops"].insert(0, item(COAT))
        t.wait(pgm.A)
        t.wear(COAT)
        t.s["drops"].pop(0)
        t.wait(pgm.RIGHT)
        self.assertTrue(any(e["event"] == "护甲实装" for e in t.events))
        t = Opening(armor=COMMON)
        t.s["drops"] = [item(COAT), item(t.new, 230)]
        self.assertEqual(t.step(), pgm.RIGHT)

    def test_both_fans_and_all_portraits_exchange_once_without_discard(self):
        expected = (0x3E, 0x41, 0x43, 0x5D, 0x49, 0x4D, 0x4F, 0x53, None) * 2
        for idx, code in enumerate(expected):
            with self.subTest(portrait=idx):
                t = Opening(idx)
                if code is None:
                    self.assertEqual((t.old, t.new), ("0x0254", None))
                    t.s["drops"] = [item("0x0255")]
                    self.assertIsNone(t.step())
                    self.assertTrue(t.kit.done)
                    continue
                self.assertEqual(t.new, f"0x02{code:02X}")
                t.take()
                t.close()
                t.wait(pgm.D)
                t.p["weapon_id_hint"] = t.new
                t.stock(t.old)
                for _ in range(4):
                    t.step()
                self.assertTrue(t.kit.done)
                self.assertEqual(t.trace.count(pgm.D), 1)
                self.assertTrue(any(e["event"] == "换手实证" and e["returned"] == t.old for e in t.events))
        for idx in (5, 14):
            t = Opening(idx, weapon="0x024C", quick=True)
            t.take()
            t.close()
            t.wait(pgm.D)
            self.assertEqual(t.new, "0x024C")

    def test_reject_blocking_weapons_and_allow_starter_only(self):
        for idx, code in ((8, 0x55), (17, 0x55), (12, 0x46), (12, 0x47), (4, 0x4A), (13, 0x4A)):
            with self.assertRaises(ValueError):
                gear.Kit(idx, weapon=f"0x02{code:02X}")
        t = Opening(5, weapon=None)
        t.s["drops"] = [item("0x024D")]
        self.assertIsNone(t.step())
        self.assertTrue(t.kit.done)

    def test_one_highlight_and_matching_closed_slot_before_d(self):
        for slot in (1, 2):
            t = Opening()
            t.take()
            t.wait(pgm.C)
            t.menu()
            t.wait(pgm.RIGHT)
            t.menu(True)
            t.wait(pgm.C)
            t.close(slot)
            for _ in range(64):
                t.step()
            self.assertEqual(t.trace.count(pgm.D), int(slot == 2))
            self.assertFalse(any(e["event"] == "换手实证" for e in t.events))

    def test_interruption_closes_only_own_panel(self):
        t = Opening()
        t.take()
        t.wait(pgm.C)
        t.menu()
        t.wait(pgm.C, safe=False)
        t.close()
        t.step(False)
        self.assertTrue(t.kit.done)
        self.assertNotIn(pgm.D, t.trace)
        u = Opening()
        u.menu()
        self.assertIsNone(u.step(False))
        self.assertTrue(u.kit.done)

    def test_wrong_item_or_missing_weapon_never_causes_d(self):
        for wrong in (True, False):
            t = Opening()
            if wrong:
                t.wait(pgm.A)
                t.s["drops"] = []
                t.stock("0x0254")
            else:
                t.p["weapon_id_hint"] = None
                t.take()
                t.close()
            for _ in range(65):
                t.step()
            self.assertTrue(t.kit.done)
            self.assertNotIn(pgm.D, t.trace)

    def test_no_weapon_swap_with_only_one_free_slot_or_another_spare(self):
        for bag in (["0x022A", "0x0243"], [f"0x02{k:02X}" for k in range(0x2E, 0x35)]):
            t = Opening()
            t.p.update(
                inventory_slot_count=len(bag),
                item_candidates=[dict(id=v, count=1, slot=i) for i, v in enumerate(bag, 1)],
            )
            self.assertIsNone(t.step())
            self.assertTrue(t.kit.done)
            self.assertFalse(any(t.trace))

    def test_first_live_opponent_stops_the_opening_for_good(self):
        t = Opening()
        t.step()
        t.c[31] = dict(hp=1)
        self.assertIsNone(t.step())
        del t.c[31]
        self.assertIsNone(t.step())
        self.assertTrue(t.kit.done)


if __name__ == "__main__":
    unittest.main()
