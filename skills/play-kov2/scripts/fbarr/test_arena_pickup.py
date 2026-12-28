"""One-seat C post-fight pickups. All observations are synthetic."""

import unittest

if __package__:
    from . import arena_pickup as loot, pgm
else:
    import arena_pickup as loot
    import pgm


NIU, XU, TIGER = "0x0234", "0x0231", "0x0239"


def drop(code, x=170, y=171, heal=None):
    item = code if code.startswith("0x") else None
    return dict(
        kind="inventory" if item else code, item_id=item, center_x=x, lane_y=y, observed_heal_pixels=heal
    )


class Scene:
    def __init__(self, *items, bag=None, hp=112, **options):
        self.f = 0
        self.picker = loot.Pickup(**options)
        self.player = dict(
            character_id=5,
            lives_with_current=1,
            position_valid=True,
            panel_closed=True,
            center_x=170,
            lane_y=171,
            score=1000,
        )
        self.stock(bag or {})
        self.state = dict(
            chapter_signal=8,
            pause_combat=False,
            camera=dict(x=480, y=16),
            players={1: self.player},
            drops=list(items),
        )
        self.combat = {28: dict(hp=0), 36: dict(role=5, form=5, hp=hp)}
        self.motion = {36: dict(mode=2, vertical_offset=0, world_x=650, world_y=187)}

    def stock(self, bag):
        rows = [dict(id=code, slot=i, count=n) for i, (code, n) in enumerate(bag.items(), 1)]
        self.player.update(
            inventory_slot_count=len(rows),
            item_candidates=[x for x in rows if x["count"]],
            spent_seals=[x for x in rows if not x["count"]],
        )

    def step(self, safe=True):
        out = self.picker.decide(self.f, self.state, self.combat, self.motion, safe=safe)
        self.f += 1
        if out is None:
            return None
        pad, label = out
        if not label or (pad != pgm.A and pad & ~(pgm.UP | pgm.DOWN | pgm.LEFT | pgm.RIGHT)):
            raise AssertionError(out)
        return pad

    def press(self):
        for _ in range(8):
            if self.step() == pgm.A:
                return
        raise AssertionError("expected a visible target")


class TestPickup(unittest.TestCase):
    def test_explicit_gate_second_enemy_and_pending_interrupt(self):
        for slot in range(28, 36):
            t = Scene(drop(loot.WATER))
            self.assertIsNone(t.step(1))
            t.combat[slot] = dict(hp=1)
            self.assertIsNone(t.step())
            t.combat[slot]["hp"] = 0
            t.press()
            t.motion[slot] = dict(attack_group=2)
            self.assertIsNone(t.step())
            t.motion[slot].clear()
            t.state["drops"] = []
            t.stock({loot.WATER: 1})
            self.assertIsNone(t.step())
            self.assertFalse(t.picker.receipts)

    def test_world_position_and_neighbour_credit(self):
        t = Scene(drop(loot.WATER), drop(NIU, 174))
        t.press()
        t.state["camera"]["x"] -= 4
        t.state["drops"] = [drop(loot.WATER, 174)]
        t.stock({NIU: 1})
        t.step()
        (r,) = t.picker.receipts
        self.assertEqual(
            (r["target"], r["item"], r["xy"], r["gains"]), (loot.WATER, NIU, [654, 187], {NIU: 1})
        )

    def test_ambiguous_or_no_effect_is_not_a_receipt(self):
        for n, after, visible in ((2, 1, False), (1, 0, False), (1, 1, True)):
            t = Scene(*[drop(loot.WATER) for _ in range(n)])
            t.press()
            if not visible:
                t.state["drops"] = []
            t.stock({loot.WATER: after} if after else {})
            for _ in range(36):
                t.step()
            self.assertFalse(t.picker.receipts)

    def test_full_bag_stacks_grey_seals_and_reserved_slot(self):
        bag = {NIU: 0, XU: 9, TIGER: 2, loot.HERB: 1, "0x022A": 3, "0x0248": 1, "0x0233": 9}
        t = Scene(drop("0x0235"), bag=bag, reserve=loot.WATER)
        self.assertIsNone(t.step())
        t.state["drops"].append(drop(loot.WATER))
        t.press()
        bag[loot.WATER] = 8
        Scene(drop(loot.WATER), bag=bag).press()
        self.assertIsNone(Scene(drop(loot.MEDICINE), bag=bag).step())
        t = Scene(drop(loot.REFILL), bag=bag)
        t.press()
        t.state["drops"] = []
        t.stock({**bag, NIU: 1})
        t.step()
        self.assertFalse(t.picker.receipts)
        t.stock({**bag, NIU: 1, TIGER: 3})
        t.step()
        self.assertEqual(t.picker.receipts[0]["gains"], {NIU: 1, TIGER: 1})

    def test_food_requires_personal_hp_gain_without_score_jump(self):
        for gain, points, accepted in ((7, 0, True), (0, 0, False), (6, 0, False), (7, 1000, False)):
            t = Scene(drop("rice_ball", heal=16), hp=121)
            t.press()
            t.state["drops"] = []
            t.combat[36]["hp"] += gain
            t.player["score"] += points
            t.step()
            self.assertEqual(bool(t.picker.receipts), accepted)

    def test_two_frame_blink_only_over_a_lower_priority_item(self):
        for wait in (True, False):
            t = Scene(drop(loot.REFILL, 176, 155), drop(loot.HERB, 150, 151), bag={NIU: 2}, wait_blink=wait)
            towards = pgm.RIGHT | pgm.UP
            away = pgm.LEFT | pgm.UP
            self.assertEqual([t.step(), t.step()], [towards] * 2)
            t.state["drops"].pop(0)
            self.assertEqual([t.step(), t.step()], [towards if wait else away] * 2)
            self.assertEqual(t.step(), away)

    def test_blink_cannot_trigger_or_restart_a_press(self):
        t = Scene(drop(loot.REFILL), bag={NIU: 2})
        self.assertEqual([t.step(), t.step()], [0, 0])
        t.state["drops"] = []
        self.assertEqual([t.step(), t.step()], [0, 0])
        t.state["drops"] = [drop(loot.REFILL)]
        self.assertEqual(t.step(), pgm.A)
        t.state["drops"] = []
        self.assertEqual(t.step(), 0)
        t.state["drops"] = [drop(loot.REFILL)]
        self.assertEqual(t.step(), 0)
        self.assertFalse(t.picker.receipts)

    def test_lost_context_cancels_blink(self):
        for change in ("safe", "time", "hp", "bag", "camera", "water"):
            with self.subTest(change=change):
                t = Scene(drop(loot.REFILL, 180), bag={NIU: 2})
                self.assertEqual([t.step(), t.step()], [pgm.RIGHT] * 2)
                t.state["drops"] = [drop(loot.HERB, 140)]
                if change == "safe":
                    self.assertIsNone(t.step(False))
                elif change == "time":
                    t.f += 1
                elif change == "hp":
                    t.combat[36]["hp"] -= 1
                elif change == "bag":
                    t.stock({NIU: 3})
                elif change == "camera":
                    t.state["camera"]["x"] += 1
                else:
                    t.state["drops"].append(drop(loot.WATER, 105))
                self.assertEqual(t.step(), pgm.LEFT)


if __name__ == "__main__":
    unittest.main()
