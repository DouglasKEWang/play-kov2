"""Evidence for a regular Huang Zhong lift on the mainland C board.

Only the short lift and its return to standing are used. A selected water
stack can be verified without a floor sprite, but never assigned a location.
A reinforcement still requires a tracked, disappearing order on the ground.
"""

from collections import Counter, deque
from dataclasses import dataclass

if __package__:
    from .pgm import A, C, LEFT, RIGHT
else:
    from pgm import A, C, LEFT, RIGHT

WATER = "0x021B"
ORDER = "seal_refill"
SEALS = frozenset(f"0x{i:04X}" for i in range(0x22E, 0x23B))
LIFT = (0xD6677,) + (0xD770E,) * 4 + (0xD7868,) * 4 + (0xD79B6,) * 4 + (0xD6677,) * 4
STAND = 0xCF3E3
GRACE = 8


@dataclass
class _Look:
    f: int
    pad: int
    x: int
    y: int
    shape: int
    fixed: tuple
    bag: dict
    floor: frozenset


def _orders(r):
    return {k for k in r.floor if k[0] == ORDER}


def _static(pre, after, start):
    # With a long bow the sprite centre is offset from the foot. Only allow
    # the wider reach if the pile and a nearby visible seal stay in place.
    floor, left = start.floor, after[0].floor
    if (
        len(_orders(start)) != 2
        or len(floor - left) != 1
        or left - floor
        or any(r.floor != floor for r in pre)
        or any(r.floor != left for r in after)
    ):
        return
    code, x, y, _ = next(iter(floor - left))
    if (
        code == ORDER
        and 36 < abs(x - start.x) <= 44
        and abs(y - start.y) <= 10
        and any(
            item in SEALS
            and abs(u - start.x) <= 36
            and abs(v - start.y) <= 14
            and abs(x - u) <= 28
            and abs(y - v) <= 14
            for item, u, v, _ in left
        )
    ):
        return [x, y]


def _moving(pre, after, start):
    # A second order rolls towards the archer while the first rolls away.
    # Track both by lane and reject blinks, swaps and other missing items.
    trail = pre[-7:]
    if (
        any(len(_orders(r)) != 1 for r in pre[:-7])
        or any(len(_orders(r)) != 2 for r in trail)
        or any(len(_orders(r)) != 1 for r in after)
    ):
        return
    (survivor,) = _orders(after[0])
    _, far, lane, _ = survivor
    if any(survivor not in r.floor for r in after):
        return
    direction = 1 if far > start.x else -1
    near = []
    route = []
    for r in pre:
        kept = [u for _, u, v, _ in _orders(r) if v == lane]
        if len(kept) != 1:
            return
        route.extend(kept)
        near.extend((u, v) for _, u, v, _ in _orders(r) if v != lane)
    if (
        route[-1] != far
        or abs(far - start.x) <= 36
        or any(direction * (b - a) not in (0, 2, 4) for a, b in zip(route, route[1:]))
        or len(near) != len(trail)
    ):
        return
    x, y = near[-1]
    if (
        abs(y - start.y) > 12
        or not 0 < (start.x - x) * direction <= 32
        or any(v != y for _, v in near)
        or any((u - v) * direction not in (2, 4) for (u, _), (v, _) in zip(near, near[1:]))
    ):
        return
    # Only one new, moving seal may join the earlier item. Neither item can
    # disappear, blink or swap at the gain. Give the moving seal no credit.
    earlier = [r.floor - _orders(r) for r in pre[: -len(trail)]]
    other = [r.floor - _orders(r) for r in trail + after]
    codes = {i for i, _, _, _ in other[0]}
    first_codes = {i for i, _, _, _ in earlier[0]}
    if (
        len(first_codes) != 1
        or first_codes & SEALS
        or not first_codes < codes
        or len(codes) != 2
        or not (codes - first_codes) <= SEALS
    ):
        return
    for items, expected in ((earlier, first_codes), (other, codes)):
        if any(len(v) != len(expected) or {k for k, _, _, _ in v} != expected for v in items):
            return
    for code in codes:
        track = [
            next((u, v) for i, u, v, _ in row if i == code)
            for row in (earlier + other if code in first_codes else other)
        ]
        if any(abs(b - a) > 4 or v != w for (a, v), (b, w) in zip(track, track[1:])):
            return
    return [x, y]


class Archer:
    """Record validated closed bags and decoded drops before settling deltas."""

    def __init__(self):
        self.rows = deque(maxlen=len(LIFT) + 4 + 1 + GRACE)

    def record(self, f, s, p, combat, pad, bag, gauge, ground, *, post):
        # The caller supplies _pose, _bag, _units and Counter(_ground(...)).
        # Break the window at an uncertain use, self-discard, ally or gap.
        rows = self.rows
        if rows and f != rows[-1].f + 1:
            rows.clear()
        me = combat.get(36) or {}
        cam = s.get("camera") or {}
        cx, cy = cam.get("x"), cam.get("y")
        x, y = p.get("center_x"), p.get("lane_y")
        shape = p.get("shape")
        sel = p.get("selected_slot")
        goods = p.get("item_candidates")
        drops = s.get("drops")
        if (
            type(f) is not int
            or type(pad) is not int
            or pad not in (0, A, C | LEFT, C | RIGHT)
            or s.get("chapter_signal") != 8
            or set(s.get("players") or {}) != {1}
            or s.get("pause_combat") is not False
            or s.get("position_suspended") is not False
            or any(
                s.get(k)
                for k in ("prompt", "transition", "hit_labels", "hit_lanes", "edge_attacks", "block_sparks")
            )
            or p.get("character_id") != 3
            or p.get("lives_with_current") != 1
            or me.get("role") != 3
            or me.get("form") != 3
            or p.get("form_hint")
            or type(me.get("hp")) is not int
            or not 1 <= me["hp"] <= 128
            or p.get("hp_pixels") != me["hp"]
            or p.get("weapon_id_hint") != "0x025D"
            or p.get("panel_closed") is not True
            or p.get("open_panel")
            or p.get("panel_slots")
            or p.get("position_valid") is not True
            or type(p.get("score")) is not int
            or not all(type(v) is int for v in (x, y, cx, cy, sel, shape, gauge))
            or not 0 <= x < 448
            or not 0 <= y < 224
            or not isinstance(ground, Counter)
            or not isinstance(drops, (list, tuple))
            or len(ground) != len(drops)
            or any(n != 1 for n in ground.values())
            or not bag
            or p.get("spent_seals")
            or not isinstance(goods, list)
            or len(goods) != p.get("inventory_slot_count")
            or not 1 <= len(bag) == len(goods) <= 8
            or set(combat) != {28, 29, 36}
            or post
            and s.get("enemies")
        ):
            rows.clear()
            return
        if any(
            not isinstance(d, dict)
            or type(d.get("slot")) is not int
            or type(d.get("count")) is not int
            or not 1 <= d["count"] <= 9
            or not isinstance(d.get("id"), str)
            for d in goods
        ):
            rows.clear()
            return
        items = sorted(goods, key=lambda d: d["slot"])
        slots = tuple(d["id"] for d in items)
        if (
            any(d["slot"] != i or bag.get(d["id"]) != d["count"] for i, d in enumerate(items, 1))
            or len(set(slots)) != len(slots)
            or not 1 <= sel <= len(slots)
            or slots[sel - 1] != WATER
            or p.get("hud_item_id") != WATER
            or type(p.get("hud_item_count")) is not int
            or p["hud_item_count"] != bag[WATER]
        ):
            rows.clear()
            return
        foes = [combat[i] for i in (28, 29)]
        if any(
            not isinstance(a, dict)
            or type(a.get("hp")) is not int
            or a["hp"] < 0
            or type(a.get("role")) is not int
            or a["role"] != a.get("form")
            for a in foes
        ) or sum(a["hp"] == 0 for a in foes) != (2 if post else 1):
            rows.clear()
            return
        fixed = (
            post,
            cx,
            cy,
            y,
            me["hp"],
            p["score"],
            gauge,
            slots,
            sel,
            tuple((a["role"], a["hp"]) for a in foes),
        )
        rows.append(_Look(f, pad, cx + x, cy + y, shape, fixed, dict(bag), frozenset(ground)))

    def proof(self, at, now, old, bag):
        """Return evidence for the caller's pending change, never a credit.

        The balance may keep waiting on a partial proof. Only credit it after
        the eighth subsequent frame, once every check has run again.
        """
        first = at - len(LIFT)
        rows = [r for r in self.rows if r.f >= first - 4]
        if (
            not 0 <= now - at <= GRACE
            or len(rows) != now - first + 5
            or any(r.f != first - 4 + i for i, r in enumerate(rows))
        ):
            return
        pre, after = rows[4 : 4 + len(LIFT)], rows[4 + len(LIFT) :]
        if tuple(r.shape for r in pre) != LIFT or after[0].shape != STAND:
            return
        starts = [i for i in (1, 2) if rows[i].pad == A and rows[i - 1].pad == 0]
        if len(starts) != 1:
            return
        start = rows[starts[0]]
        if (
            any(r.fixed != start.fixed or r.bag != (old if r.f < at else bag) for r in rows[starts[0] :])
            or abs(after[0].x - start.x) > 7
            or any(abs(r.x - after[0].x) > 12 for r in pre)
        ):
            return
        post = start.fixed[0]
        if (
            not post
            and WATER in old
            and old[WATER] < 9
            and bag == {**old, WATER: old[WATER] + 1}
            and all(not r.floor for r in rows[: 4 + len(LIFT) + 1])
            and all(not any(k == WATER for k, _, _, _ in r.floor) for r in after)
            and all(r.pad in (A, 0) for r in rows[starts[0] : 4 + len(LIFT)])
        ):
            return dict(
                start=start.f,
                item=WATER,
                xy=None,
                source="pickup_pose_hud",
                gains={WATER: 1},
                before=old,
                after=bag,
            )
        gains = {k: 1 for k, n in old.items() if k in SEALS and 0 < n < 9}
        if (
            not gains
            or bag != {k: v + gains.get(k, 0) for k, v in old.items()}
            or any(k in SEALS and v >= 9 for k, v in old.items())
        ):
            return
        if post:
            if len(gains) < 2 or any(r.pad not in (0, A) for r in rows) or any(r.pad for r in after):
                return
            xy = _static(pre, after, start)
        else:
            if len(gains) != 1 or any(r.pad == A for r in pre + after):
                return
            xy = _moving(pre, after, start)
        if xy:
            return dict(
                start=start.f, item=ORDER, xy=xy, source="pickup_pose", gains=gains, before=old, after=bag
            )
