"""Independent, synthetic pickup evidence. No traces, game or file I/O."""

from collections import Counter
from unittest import TestCase

if __package__:
    from .pgm import A, B, C, D, RIGHT
else:
    from pgm import A, B, C, D, RIGHT

if __package__:
    from .arena_archer import Archer, LIFT, STAND, ORDER, WATER
else:
    from arena_archer import Archer, LIFT, STAND, ORDER, WATER

OLD, NEW = "0x0236", "0x0235"
SEAL, HERB = "0x023A", "0x021E"


def sample(kind="water", change=None, *, offset=0, ending=8, gap=None, origin=400, hp=87):
    """Construct shifted lifts, moving orders, and a static post-fight cluster."""
    obs = Archer()
    old = {WATER: 3, OLD: 2, HERB: 1}
    post = kind == "post"
    if post:
        old[NEW] = 4
    bag = {**old}
    if kind == "water":
        bag[WATER] += 1
    else:
        bag[OLD] += 1
        if post:
            bag[NEW] += 1
    for t in range(-21, ending + 1):
        if t == gap:
            continue
        x, y = 151 + offset, 152
        shape = LIFT[t] if -len(LIFT) <= t < 0 else STAND
        values = dict(old if t < 0 else bag)
        p = dict(
            character_id=3,
            lives_with_current=1,
            weapon_id_hint="0x025D",
            position_valid=True,
            center_x=x,
            lane_y=y,
            shape=shape,
            score=222,
            panel_closed=True,
            hp_pixels=hp,
            selected_slot=1,
            inventory_slot_count=len(values),
            hud_item_id=WATER,
            hud_item_count=values[WATER],
            spent_seals=[],
            item_candidates=[dict(slot=i, id=k, count=n) for i, (k, n) in enumerate(values.items(), 1)],
        )
        c = {
            36: dict(role=3, form=3, hp=hp),
            28: dict(role=35, form=35, hp=0),
            29: dict(role=26, form=26, hp=0 if post else 87),
        }
        s = dict(
            chapter_signal=8,
            players={1: p},
            pause_combat=False,
            position_suspended=False,
            camera={"x": 0, "y": 0},
            enemies=[] if post else [{}],
        )
        key = A if t == -19 else 0
        if kind == "water" and t in (-20, -16, -12, -8, -4, 0):
            key = A
        floor = Counter()
        if post:
            key = A if -19 <= t <= -16 else 0
            floor.update([(SEAL, x + 22, y, 0), (ORDER, x - 42, y + 4, 0), (HERB, x - 77, y, 0)])
            if t < 0:
                floor[ORDER, x + 42, y - 3, 0] = 1
        if kind == "roll" and t >= -17:
            key = C | RIGHT if t >= -14 else 0
            floor.update(
                [(ORDER, x + 49 + min(0, t + 1) * 2, y - 10, 0), (HERB, x - 70 + min(0, t + 1) * 2, y, 0)]
            )
            if t >= -7:
                floor[NEW, x + 11 + 2 * t, y + 7, 0] = 1
                if t < 0:
                    floor[ORDER, x - 18 - 2 * (t + 1), y - 1, 0] = 1
        row = dict(f=origin + t, s=s, p=p, combat=c, pad=key, bag=values, gauge=71, ground=floor, post=post)
        if change:
            change(t, row)
        s.setdefault("drops", [{}] * sum(floor.values()))
        obs.record(**row)
    return obs.proof(origin, origin + ending, old, bag)


def edit(at, key, **changes):
    def patch(t, row):
        if t == at:
            (row[key] if key else row).update(changes)

    return patch


class ArcherLiftTest(TestCase):
    def test_hud_receipt_does_not_invent_drop(self):
        r = sample()
        self.assertEqual(
            (r["item"], r["xy"], r["source"], r["gains"]), (WATER, None, "pickup_pose_hud", {WATER: 1})
        )

    def test_flying_pair_leaves_other_order_and_seal(self):
        r = sample("roll")
        self.assertEqual((r["item"], r["xy"], r["gains"]), (ORDER, [133, 151], {OLD: 1}))

    def test_two_charges_are_one_order_not_the_visible_seal(self):
        r = sample("post")
        self.assertEqual((r["item"], r["xy"], r["gains"]), (ORDER, [193, 149], {OLD: 1, NEW: 1}))
        self.assertNotIn(SEAL, r["after"])

    def test_evidence_does_not_depend_on_world_position_time_or_hp(self):
        for kind in ("water", "roll", "post"):
            r = sample(kind, offset=25, origin=82, hp=12)
            self.assertIsNotNone(r)
            if r["xy"]:
                self.assertEqual(r["xy"][0], sample(kind)["xy"][0] + 25)

    def test_pose_needs_full_continuous_window(self):
        for kind in ("water", "roll", "post"):
            for gap in (-16, -3, 0, 6):
                self.assertIsNone(sample(kind, gap=gap))
            for t in (-14, -7, 0):
                self.assertIsNone(sample(kind, edit(t, "p", shape=0x123)))

    def test_actual_a_edge_required(self):
        for kind in ("water", "roll", "post"):
            self.assertIsNone(sample(kind, lambda t, r: r.update(pad=0)))

    def test_intervening_use_or_change_abort(self):
        for pad in (D, B | C, A | B, B):
            for t in (-14, 0, 3):
                self.assertIsNone(sample("water", edit(t, None, pad=pad)))
        for key, val in (
            ("character_id", 12),
            ("weapon_id_hint", "0x0244"),
            ("lives_with_current", 2),
            ("form_hint", 1),
            ("open_panel", 1),
            ("hp_pixels", 0),
        ):
            self.assertIsNone(sample("water", edit(-4, "p", **{key: val})))

    def test_missing_hud_or_one_frame_lag_rejected(self):
        for k, v in (
            ("hud_item_id", OLD),
            ("selected_slot", 2),
            ("hud_item_count", 3),
            ("hud_item_count", None),
            ("inventory_slot_count", 2),
        ):
            self.assertIsNone(sample("water", edit(0, "p", **{k: v})))
        self.assertIsNone(sample("water", edit(7, "p", hud_item_count=3)))

    def test_slots_and_all_other_counts_are_fixed(self):
        def simultaneous(t, r):
            if t >= 0:
                r["p"]["item_candidates"][1]["count"] += 1
                r["bag"][OLD] += 1

        self.assertIsNone(sample("water", simultaneous))

        def swap(t, r):
            if t >= 0:
                a, b = r["p"]["item_candidates"][1:3]
                a["slot"], b["slot"] = b["slot"], a["slot"]

        self.assertIsNone(sample("post", swap))
        self.assertIsNone(sample("roll", edit(7, "p", item_candidates=[])))

    def test_forbid_incomplete_drops_and_ambiguous_water(self):
        self.assertIsNone(sample("water", edit(-2, "s", drops=[{}])))

        def blink(t, r):
            if t == -6:
                r["ground"][WATER, 170, 149, 0] = 1

        self.assertIsNone(sample("water", blink))

    def test_missing_second_order_reappears_after_several_frames(self):
        for kind in ("roll", "post"):

            def fake(t, r):
                if t == 7:
                    r["ground"][ORDER, 193, 149, 0] = 1

            self.assertIsNone(sample(kind, fake))

    def test_moving_orders_require_continuous_separate_tracks(self):
        for at in (-12, -5, -1, 0, 8):

            def missing(t, r):
                if t == at:
                    r["ground"].pop(next(k for k in r["ground"] if k[0] == ORDER))

            self.assertIsNone(sample("roll", missing))

        def redirected(t, r):
            if t == -4:
                r["ground"].pop(next(k for k in r["ground"] if k[0] == ORDER and k[2] == 151))
                r["ground"][ORDER, 130, 151, 0] = 1

        self.assertIsNone(sample("roll", redirected))

    def test_visible_seal_must_stay_on_the_ground(self):
        for kind in ("roll", "post"):
            for at in (-3, 0, 6):

                def swapped(t, r):
                    if t == at:
                        r["ground"].pop(next(k for k in r["ground"] if k[0] in (NEW, SEAL)))

                self.assertIsNone(sample(kind, swapped))

    def test_changing_life_meter_or_companion_is_not_stable(self):
        self.assertIsNone(sample("post", edit(-6, None, gauge=72)))
        self.assertIsNone(sample("roll", edit(-3, "p", score=123)))
        self.assertIsNone(sample("post", edit(-6, "s", enemies=[{}])))

        def change(t, r):
            if t == -5:
                r["combat"][36]["role"] = 26

        self.assertIsNone(sample("water", change))
