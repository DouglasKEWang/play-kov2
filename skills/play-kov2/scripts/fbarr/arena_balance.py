"""Per-frame 1P challenge accounting for one selected or bonus group.

Call after deciding the actual pad, before stepping the game. Neither observes
future pads nor controls play. A full bar is 64 units, MAX is always 320.
"""

from collections import Counter, deque
from dataclasses import dataclass

if __package__:
    from .boss_guard import NAMES
else:
    from boss_guard import NAMES
if __package__:
    from .challenge_ledger import FightBudget, WATER
else:
    from challenge_ledger import FightBudget, WATER
if __package__:
    from .kov2_state import item_ready
else:
    from kov2_state import item_ready
if __package__:
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
else:
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP

if __package__:
    from .arena_archer import Archer
    from .arena_pickup import HEROES, REFILL, SEALS, Press, _bag, _ground, _receipt
else:
    from arena_archer import Archer
    from arena_pickup import HEROES, REFILL, SEALS, Press, _bag, _ground, _receipt

ALLY = dict(
    zip((f"0x{i:04X}" for i in range(0x22E, 0x23B)), (24, 28, 29, 39, 31, 32, 30, 35, 36, 40, 22, 42, 26))
)
TRACK = SEALS | {WATER}
STAGES = ("opening", "battle", "post")
FIELDS = (
    "spent_bars",
    "picked",
    "used",
    "water_gain",
    "water_overflow",
    "other_gain",
    "orders",
    "new_seals",
    "seal_uses",
)
MAX = 320


def _units(p):
    a, b, hint = p.get("gauge_full"), p.get("gauge_pixels"), p.get("gauge_max_hint")
    if type(a) is not int or not 0 <= a <= 5 or type(b) is not int:
        return None
    if a == 5:
        return MAX if 0 <= b <= 64 and hint is not False else None
    return a * 64 + b if 0 <= b < 64 and hint is not True else None


def _closed(bag):
    # A snapshot of already validated counts. FightBudget checks closed bags
    # and stock deltas again; grey seals remain occupied slots.
    rows = [dict(id=k, count=v) for k, v in bag.items()]
    return {
        "players": {
            1: dict(
                panel_closed=True,
                inventory_slot_count=len(rows),
                item_candidates=[r for r in rows if r["count"]],
                spent_seals=[r for r in rows if not r["count"]],
            )
        }
    }


def _fresh(receipts, f):
    # Pickup appends in frame order. Only read the most recent suffix, even
    # when the caller passes its entire mutable list on every frame.
    rows = reversed(receipts) if hasattr(receipts, "__reversed__") else receipts
    for r in rows:
        if not isinstance(r, dict) or type(r.get("frame")) is not int:
            continue
        if r["frame"] < f and hasattr(receipts, "__reversed__"):
            break
        if r["frame"] == f and r.get("seat") == 1 and r.get("event") == "实收":
            yield r


@dataclass
class _Use:
    start: int
    item: str
    count: int
    slot: int
    loss: int | None = None
    effect: int | None = None
    before: int | None = None


@dataclass
class _Sample:
    f: int
    pad: int
    x: int
    y: int
    fixed: tuple
    slots: tuple
    bag: dict
    floor: Counter
    pang_pose: int | None = None


# Hidden Pang Tong's pickup, relative to the leading A edge. The HUD centre
# shifts when the walking pose settles, then again while lifting the order.
_HIDDEN_LIFT = (
    ((0x17C019, 9),)
    + ((0x17A75B, 0),) * 3
    + ((0x181A03, 0),) * 6
    + ((0x181B8D, 8),) * 5
    + ((0x17A75B, 0),)
    + ((0x17A88B, 0),) * 8
)


def _pang_actor(hero, roles, combat):
    return (
        (hero == HEROES[7] and roles == (43, 37) and set(combat) == {28, 29, 36})
        or (hero == HEROES[16] and roles == (32,) and set(combat) == {28, 36})
        or (hero == HEROES[16] and roles == (26, 35) and set(combat) == {28, 29, 36})
    )


def _hidden_pair(key, press, gains, x, y):
    """A right-hand order beside Cao Ren's and Gan Ning's untouched seals,
    or another order after both seals have been collected.
    """
    if not 40 < x - key.x <= 49 or abs(y - key.y) > 4:
        return None
    # Zhou Tai is the only old seal in the first pile. In particular his
    # own token must not be on the floor. Both boss seals stay untouched.
    if gains.keys() == {"0x0236"}:
        target, lead = "0x0235", (0x17BED0, 4)
        icons = {REFILL: 4, "0x021E": 2, "0x0235": 1, "0x023A": 1}
        near = {REFILL: 1, "0x0235": 1, "0x023A": 1}
    elif gains.keys() == {"0x0236", "0x0235", "0x023A"}:
        target, lead = REFILL, _HIDDEN_LIFT[0]
        icons = {REFILL: 3, "0x021E": 2}
        near = {REFILL: 1, "0x021E": 1}
    else:
        return None
    if (
        Counter(k[0] for k in key.floor) != icons
        or Counter(k[0] for k in press.nearby) != near
        or not any(k == REFILL and u < key.x - 30 for k, u, _, _ in key.floor)
        or not any(
            k == target and 0 < u - key.x <= 20 and abs(v - key.y) <= 4 and x - u <= 35 and abs(y - v) <= 6
            for k, u, v, _ in press.nearby
        )
    ):
        return None
    return lead


def _hidden_order(window, press, old, bag):
    """Credit the one continuously visible order lost as the hero stands up."""
    start = press.frame
    rows = [r for r in window if r.f >= start - 2]
    gains = {k: 1 for k, n in old.items() if k in SEALS and 0 < n < 9}
    if (
        len(rows) != len(_HIDDEN_LIFT)
        or sum(k in SEALS for k in old) != len(gains)
        or "0x0233" in old
        or {k: n + gains.get(k, 0) for k, n in old.items()} != bag
    ):
        return None
    key = rows[2]
    selected = key.fixed[7]
    pair = key.fixed[10] == (28, 29)
    if (
        key.fixed[6] != ("0x0251" if pair else "0x0253")
        or not old.get(WATER)
        or key.fixed[8:10] != (WATER, old[WATER])
        or type(selected) is not int
        or not 1 <= selected <= len(key.slots)
        or key.slots[selected - 1] != WATER
    ):
        return None

    left = rows[-1].floor
    removed = key.floor - left
    if left - key.floor or sum(removed.values()) != 1:
        return None
    code, x, y, _ = next(iter(removed))
    if code != REFILL:
        return None
    lift = _HIDDEN_LIFT
    if pair:
        lead = _hidden_pair(key, press, gains, x, y)
        if lead is None:
            return None
        lift = (lead,) + lift[1:]
    else:
        # Zhang He's seal remains between the two orders. Keep the
        # original bounds for the single fight and its different weapon.
        if (
            key.fixed[10] != (28,)
            or len(gains) != 3
            or len(key.floor) != 3
            or len(left) != 2
            or len(press.nearby) != 1
        ):
            return None
        seal = next(iter(press.nearby))
        if (
            seal[0] != "0x0233"
            or left[seal] != 1
            or not any(k == REFILL and u < key.x - 36 for k, u, _, _ in left)
            or not 40 < x - key.x <= 44
            or abs(y - key.y) > 8
            or not 0 < seal[1] - key.x <= 20
            or abs(seal[2] - key.y) > 8
            or x - seal[1] > 28
            or abs(y - seal[2]) > 8
        ):
            return None

    # Require uninterrupted poses, stable camera, lane, HP, gauge and bag
    # layout. The stock gain and unique floor loss coincide with standing up.
    for i, (r, (pose, offset)) in enumerate(zip(rows, lift), -2):
        if (
            r.f != start + i
            or r.pad != (A if 0 <= i < 4 else 0)
            or r.pang_pose != pose
            or r.x != key.x + offset
            or r.fixed[:4] != key.fixed[:4]
            or r.fixed[5:] != key.fixed[5:]
            or (pair and r.fixed[4] != key.fixed[4])
            or r.slots != key.slots
            or r.bag != (old if i < 13 else bag)
            or r.floor != (key.floor if i < 13 else left)
        ):
            return None
    return dict(item=REFILL, xy=[x, y], gains=gains, before=old, after=bag, start=start)


def _pang_order(window, press, old, bag):
    """Ordinary Pang Tong lifts a blinking order beside a visible water bottle.

    The order is dark on A-down and on the stock change. Check three full
    reappearances, then two missed cycles. No item is inferred from counts alone.
    """
    start = press.frame
    rows = [r for r in window if r.f >= start - 2]
    eligible = {k: 1 for k, v in old.items() if k in SEALS and 0 < v < 9}
    if (
        len(rows) != 24
        or len(eligible) != 2
        or sum(k in SEALS for k in old) != 4
        or sum(k in SEALS and v == 9 for k, v in old.items()) != 2
        or {k: v + eligible.get(k, 0) for k, v in old.items()} != bag
    ):
        return None
    key = rows[2]
    selected = key.fixed[7]
    if (
        key.fixed[6] != "0x0251"
        or key.fixed[8:10] != (WATER, old.get(WATER))
        or type(selected) is not int
        or not 1 <= selected <= len(key.slots)
        or key.slots[selected - 1] != WATER
        or not old.get(WATER)
        or not any(k[0] == WATER for k in press.nearby)
        or not any(k[0] == REFILL for k in key.floor)
    ):
        return None
    lost = rows[0].floor - key.floor
    if sum(lost.values()) != 1:
        return None
    code, x, y, _ = next(iter(lost))
    if code != REFILL or abs(x - key.x) > 36 or abs(y - key.y) > 14:
        return None
    # One 4-frame A pulse. The sprite centre shifts during the crouch.
    lift = (0x17A75B,) * 2 + (0x181A03,) * 6 + (0x181B8D,) * 5 + (0x17A75B,)
    for i, r in enumerate(rows, -2):
        expected = key.floor + lost if i < 13 and i % 4 >= 2 else key.floor
        if (
            r.f != start + i
            or r.pad != (A if 0 <= i < 4 else 0)
            or r.pang_pose is None
            or (0 <= i < len(lift) and r.pang_pose != lift[i])
            or abs(r.x - key.x) > 8
            or r.slots != key.slots
            or r.floor != expected
            or r.bag != (old if i < 13 else bag)
            or r.fixed[:4] != key.fixed[:4]
            or r.fixed[5:] != key.fixed[5:]
            or r.fixed[4] != key.fixed[4] + (10000 if i >= 13 else 0)
        ):
            return None
    return dict(item=REFILL, xy=[x, y], gains=eligible, before=old, after=bag, start=start)


@dataclass
class _OrderFrame:
    f: int
    pad: int
    x: int
    y: int
    pose: int
    score: int
    fixed: tuple
    bag: dict
    orders: frozenset
    floor: Counter | None = None


# Ma Chao's pickup starts after his previous attack. Record the first
# visible pickup pose, without assigning this order to an earlier A.
_MA_LIFT = (0xFC172,) + (0xFCEF8,) * 5 + (0xFD04C,) * 5 + (0xFD1A0,) * 5 + (0xFD2E8,) * 5


def _ma_blink(window, press, old, bag):
    """A missed water or order in a blinking pile, after Ma Chao stands up."""
    start = press.frame
    rows = [r for r in window if r.f >= start - 2]
    # Two frames before A, a 2-frame lead-in and the full crouch. The
    # stock change coincides with standing up. Check eight more frames.
    take = 2 + len(_MA_LIFT)
    if len(rows) != take + 11:
        return None
    key = rows[2]
    selected = key.fixed[7]
    if (
        key.fixed[10] != (28, 29)
        or key.fixed[6] != "0x0249"
        or not old.get(WATER)
        or type(selected) is not int
        or not 1 <= selected <= len(key.slots)
        or key.slots[selected - 1] != WATER
    ):
        return None
    direction = rows[4].x - key.x
    if (
        abs(direction) != 1
        or abs(rows[0].x - key.x) > 3
        or rows[0].pang_pose not in (0xF7981, 0xF72A5, 0xF7453)
    ):
        return None
    poses = (0xF40EB,) * 3 + _MA_LIFT + (0xF40EB,) + (0xF4287,) * 8
    for t, r in enumerate(rows, -2):
        expected = old if t < take else bag
        dx = direction if 2 <= t < take else -2 * direction if t > take else 0
        if (
            r.f != start + t
            or r.pad != (A if 0 <= t < 4 else 0)
            or t >= -1
            and (r.pang_pose != poses[t + 1] or r.x != key.x + dx)
            or r.fixed[:9] != key.fixed[:9]
            or r.fixed[10:] != key.fixed[10:]
            or r.fixed[8] != WATER
            or type(r.fixed[9]) is not int
            or r.fixed[9] != expected.get(WATER)
            or r.bag != expected
            or r.slots != key.slots
        ):
            return None

    before, after = rows[:-9], rows[-9:]
    # Ignore the initial slide of distant drops. Compare the full scene
    # for four settled cycles before the gain and two after, by blink phase.
    cycle = {(r.f - start) % 4: r.floor for r in before[-4:]}
    icons = set().union(*cycle.values())
    left = set().union(*(r.floor for r in after))
    if left - icons or len(icons - left) != 1:
        return None
    (lost,) = icons - left
    item, x, y, _ = lost
    if (
        item not in (WATER, REFILL)
        or abs(x - key.x) > 16
        or abs(y - key.y) > 6
        or lost in key.floor
        or lost not in rows[0].floor
        or not any(
            k[0] == item
            and abs(k[1] - x) <= 24
            and abs(k[2] - y) <= 8
            and all(r.floor[k] == 1 for r in rows)
            for k in press.nearby
        )
    ):
        return None

    # A second flashing icon keeps its rhythm while the missing one
    # breaks it. A temporary disappearance or a scene clear cannot count.
    def flashes(k, samples):
        first = [i for i in range(4) if cycle[i][k]]
        return (
            len(first) == 2
            and (first[1] - first[0]) % 2 == 1
            and all((k in r.floor) == ((r.f - start) % 4 in first) for r in samples)
        )

    if not flashes(lost, before) or not any(flashes(k, rows) for k in left):
        return None
    for t, r in enumerate(rows, -2):
        expected = cycle[t % 4]
        if t >= take:
            expected = expected - Counter({lost: 1})
        if t >= take - 16:
            if r.floor != expected:
                return None
        else:
            # A moving remote icon is allowed only if item counts in its
            # phase agree, and no other reachable copy could have moved.
            def nearby(floor):
                return {
                    k for k in floor if k[0] == item and abs(k[1] - key.x) <= 36 and abs(k[2] - key.y) <= 18
                }

            if Counter(k[0] for k in r.floor) != Counter(k[0] for k in expected) or nearby(
                r.floor
            ) != nearby(expected):
                return None

    if item == WATER:
        gains = {WATER: 1}
    else:
        gains = {k: 1 for k, n in old.items() if k in SEALS and 0 < n < 9}
        if len(gains) < 2 or len(gains) != sum(k in SEALS for k in old):
            return None
    if {k: n + gains.get(k, 0) for k, n in old.items()} != bag:
        return None
    return dict(item=item, xy=[x, y], gains=gains, before=old, after=bag, start=start)


# Sun Quan's visible pickup animation with the spear. The offsets are the
# rendered centre's displacement during the crouch, relative to standing.
_SUN_LIFT = ((0x1A8972, 11),) + tuple(
    pose
    for pose in (
        (0x1A8BAE, 14),
        (0x1A9652, 14),
        (0x1A985E, 13),
        (0x1A9A6A, 13),
        (0x1A9C56, 14),
        (0x1A8972, 11),
    )
    for _ in range(4)
)
_SUN_TAKE = 2 + len(_SUN_LIFT)
_SUN_STEP = (0, LEFT, RIGHT, UP, DOWN, LEFT | UP, LEFT | DOWN, RIGHT | UP, RIGHT | DOWN)


def _sun_order(window, press, old, bag):
    """Two orders visible at A. Only the steady one lasts until the lift."""
    start = press.frame
    rows = [r for r in window if r.f >= start - 1]
    gains = {k: 1 for k, n in old.items() if k in SEALS and 0 < n < 9}
    capped = sum(k in SEALS and n == 9 for k, n in old.items())
    if (
        len(rows) != _SUN_TAKE + 10
        or len(gains) < 2
        or capped != 1
        or len(gains) + capped != sum(k in SEALS for k in old)
        or {k: n + gains.get(k, 0) for k, n in old.items()} != bag
    ):
        return None
    key = rows[1]
    slot = key.fixed[7]
    if (
        key.fixed[10] != (28, 29)
        or key.fixed[6] != "0x0254"
        or not old.get(WATER)
        or key.fixed[8:10] != (WATER, old[WATER])
        or type(slot) is not int
        or not 1 <= slot <= len(key.slots)
        or key.slots[slot - 1] != WATER
        or len(press.nearby) != 2
        or any(k[0] != REFILL for k in press.nearby)
    ):
        return None

    near = list(press.nearby)
    before = rows[:-9]
    steady = [k for k in near if all(r.floor[k] == 1 for r in before)]
    if len(steady) != 1:
        return None
    (lost,) = steady
    near.remove(lost)
    (blink,) = near
    _, x, y, _ = lost
    # The competing icon already missed two full blink cycles before the
    # stock change. A distant order stays visible throughout as a control.
    last = max((r.f - start for r in rows if r.floor[blink]), default=-1)
    if (
        not 12 <= last < _SUN_TAKE - 8
        or last % 4 != 0
        or abs(x - key.x) > 16
        or abs(y - key.y) > 6
        or not any(
            k[0] == REFILL and abs(k[1] - key.x) > 52 and all(r.floor[k] == 1 for r in rows)
            for k in key.floor
        )
    ):
        return None

    direction = 1 if rows[3].x > key.x else -1
    poses = ((0x19D1E9, 0),) * 3 + _SUN_LIFT + ((0x19D1E9, 0),) + ((0x19D499, 0),) * 8
    for t, r in enumerate(rows, -1):
        pose, dx = poses[t + 1]
        taken = t >= _SUN_TAKE
        allowed = _SUN_STEP if t == _SUN_TAKE + 8 else (A,) if 0 <= t < 4 else (0,)
        if (
            r.f != start + t
            or r.pad not in allowed
            or r.pang_pose != pose
            or r.x != key.x + direction * dx
            or r.slots != key.slots
            or r.bag != (bag if taken else old)
            or r.fixed[:4] != key.fixed[:4]
            or r.fixed[5:] != key.fixed[5:]
            or r.fixed[4] != key.fixed[4] + (5000 * capped if taken else 0)
            or r.floor[lost] != int(not taken)
            or r.floor[blink] != int(t <= last and t % 4 in (3, 0))
            or any(
                k not in press.nearby and abs(k[1] - key.x) <= 52 and abs(k[2] - key.y) <= 24
                for k in r.floor
            )
        ):
            return None
    return dict(item=REFILL, xy=[x, y], gains=gains, before=old, after=bag, start=start)


def _ma_order(records, at, now, old, bag):
    gains = {k: 1 for k, v in old.items() if k in SEALS and 0 < v < 9}
    start = at - len(_MA_LIFT)
    rows = [r for r in records if r.f >= start]
    if (
        not 0 <= now - at <= 8
        or len(rows) != now - start + 1
        or len(gains) != 3
        or sum(k in SEALS for k in old) != 5
        or sum(k in SEALS and v == 9 for k, v in old.items()) != 2
        or {k: v + gains.get(k, 0) for k, v in old.items()} != bag
    ):
        return None
    pre, after = rows[: len(_MA_LIFT)], rows[len(_MA_LIFT) :]
    first = pre[0]
    if (
        tuple(r.pose for r in pre) != _MA_LIFT
        or after[0].pose != 0xF40EB
        or any(
            r.f != start + i
            or r.fixed != first.fixed
            or r.floor is None
            or r.bag != (old if r.f < at else bag)
            or r.score != first.score + (10000 if r.f >= at else 0)
            for i, r in enumerate(rows)
        )
        or any((r.x, r.y) != (first.x, first.y) for r in pre)
        or abs(after[0].x - first.x) > 2
        or after[0].y != first.y
    ):
        return None
    # The drops may slide during the crouch. Require a settled pile
    # before the gain, then eight more frames without a blink or a swap.
    floor, left = pre[-1].floor, after[0].floor
    missing = floor - left
    if (
        sum(missing.values()) != 1
        or left - floor
        or not after[0].orders
        or any(r.floor != floor for r in pre[-7:])
        or any(r.floor != left for r in after)
    ):
        return None
    item, x, y, _ = next(iter(missing))
    if item != REFILL or abs(x - first.x) > 12 or abs(y - first.y) > 8:
        return None
    return dict(item=item, xy=[x, y], gains=gains, before=old, after=bag, start=start, source="pickup_pose")


# Confirmed 1P pickup animation for the alternate Zhang Fei. This is the
# visible sprite sequence, not the input sequence. A can be tapped again
# during the animation, before a moving order is even visible.
_LIFT = (0x5A20D,) + (0x5A384,) * 4 + (0x5A502,) * 4 + (0x5A69C,) * 4 + (0x5942D,) * 4


def _moving_order(pre, after):
    # For the last three frames a second order moves towards the player.
    # The other one continues outwards in its own lane, then comes to rest.
    key = pre[0]
    if (
        key.pad != A
        or key.orders
        or any(len(r.orders) > 1 for r in pre[:-3])
        or any(len(r.orders) != 2 for r in pre[-3:])
        or len(pre[-4].orders) != 1
        or any(len(r.orders) != 1 for r in after)
    ):
        return None
    x0, lane = next(iter(pre[-4].orders))
    near, far = [], [x0]
    for r in pre[-3:] + after:
        xs = [x for x, y in r.orders if y == lane]
        if len(xs) != 1:
            return None
        far.extend(xs)
        near.extend(k for k in r.orders if k[1] != lane)
    (x, y) = near[-1]
    sign = 1 if x > key.x else -1
    if (
        near != [(x + 8 * sign, y), (x + 4 * sign, y), (x, y)]
        or abs(y - key.y) > 14
        or not 0 < abs(x - key.x) <= 36
        or sign * (x0 - key.x) <= 36
        or any((b - a) * sign not in (2, 4) for a, b in zip(far[:4], far[1:]))
        or any((b - a) * sign not in (0, 2, 4) for a, b in zip(far[4:], far[5:]))
        or any(v != lane for r in pre[:-3] for _, v in r.orders)
    ):
        return None
    return [x, y]  # last visible ground coordinate, not the intended target


def _paired_blink(pre, after):
    # A four-frame blink continues on a second icon. At the exact stock
    # change, only the nearer icon breaks the shared rhythm. Check two
    # more cycles and keep a continuously visible neighbour as a control.
    key = pre[2]
    if (
        any(r.pad for r in pre[:2] + pre[6:] + after)
        or any(r.pad != A for r in pre[2:6])
        or any(r.x != key.x for r in pre[:4] + after)
    ):
        return None
    stable = key.orders
    if not any(abs(x - key.x) <= 36 and abs(y - key.y) <= 18 for x, y in stable):
        return None
    pair = pre[0].orders - stable
    lost = pair - after[0].orders
    if len(pair) != 2 or len(lost) != 1:
        return None
    x, y = next(iter(lost))
    if abs(x - key.x) > 36 or abs(y - key.y) > 14:
        return None
    for i, r in enumerate(pre + after):
        flash = pair if i < len(pre) else pair - lost
        if r.orders != (stable | flash if i % 4 < 2 else stable):
            return None
    return [x, y]


def _pose(s, p):
    """Read the current player sprite the same way during play and review."""
    if "sprites" not in s:
        return p
    rows = s.get("sprites")
    i = p.get("sprite_index")
    if (
        not isinstance(rows, (list, tuple))
        or type(i) is not int
        or not 0 <= i < len(rows)
        or p.get("position_valid") is not True
    ):
        return {**p, "shape": None} if "shape" in p else p
    row = rows[i]
    if (
        not isinstance(row, (list, tuple))
        or len(row) < 7
        or any(type(row[k]) is not int or row[k] <= 0 for k in (2, 3, 6))
        or type(row[5]) is not int
        or p.get("shape", row[6]) != row[6]
    ):
        return {**p, "shape": None} if "shape" in p else p
    return {**p, "shape": row[6]}


class Balance:
    """One instance per 1P encounter. Provide every observed frame in order."""

    def __init__(self, roles):
        self.roles = tuple(roles)
        if len(self.roles) not in (1, 2) or any(
            type(n) is not int or n not in NAMES or n == 64 for n in self.roles
        ):
            raise ValueError("按本组一至两名首领的实战号建账")
        self.book = FightBudget([NAMES[n] for n in self.roles], [1])
        self.by_phase = {s: Counter({k: 0 for k in FIELDS}) for s in STAGES}
        self.events, self.unknown = [], []
        self.frame = self.start = self.hero = self.ally = None
        self.gauge = self.initial_gauge = self.gauge_at = None
        self.bag = self.initial_bag = self.bag_at = None
        self.use = self.press = self.awaiting = self.discard = None
        self.pad = 0
        self.phase = "battle"
        self.missing = Counter()
        self.untrusted = set()
        self.ids = set()
        self.seal_gains = Counter()
        self.seal_uses = Counter()
        self._floor = deque(maxlen=_SUN_TAKE + 10)
        self._orders = deque(maxlen=30)
        self._archer = Archer()

    def _note(self, event, *, unknown=False, **data):
        dst = self.unknown if unknown else self.events
        dst.append(dict(frame=self.frame, phase=self.phase, event=event, **data))

    def _cancel_use(self, reason):
        u = self.use
        if u:
            self._note(
                "use_unconfirmed" if u.loss is not None or u.effect is not None else "use_no_effect",
                unknown=u.loss is not None or u.effect is not None,
                reason=reason,
                **vars(u),
            )
            self.use = None

    def _settle(self):
        u = self.use
        if not u or u.loss is None or u.effect is None:
            return
        if u.item == WATER:
            if abs(u.loss - u.effect) > 6:
                self._cancel_use("stock_meter_gap")
                return
            bars, pixels = divmod(u.before, 64)
            self.book.drink(1, bars, 5, pixels_before=pixels, pixels_after=64)
            self.by_phase[self.phase].update(used=1, water_gain=MAX - u.before, water_overflow=u.before)
            self._note("drink", **vars(u), gain=MAX - u.before, overflow=u.before)
        else:
            self.ally = ALLY[u.item]
            self.seal_uses[u.item] += 1
            self.by_phase[self.phase]["seal_uses"] += 1
            self._note("summon", **vars(u), role=self.ally)
        self.use = None

    def _gauge(self, now):
        f, old, u = self.frame, self.gauge, self.use
        if now is None:
            self.missing["gauge"] += 1
            return
        if old is None:
            self.initial_gauge = now
        elif now != old:
            change = now - old
            meta = dict(before=old, after=now, since=self.gauge_at)
            if f - self.gauge_at > 8:
                self._note("gauge_gap", unknown=True, **meta)
            elif change < 0 and change % 64 == 0:
                n = -change // 64
                self.book.spend(1, n)
                self.by_phase[self.phase]["spent_bars"] += n
                self._note("spend", bars=n, **meta)
            elif change > 0 and now == MAX and u and u.item == WATER and u.effect is None:
                u.before, u.effect = old, f
            elif 0 < change < 64:
                self.by_phase[self.phase]["other_gain"] += change
                self._note("other_gain", units=change, **meta)
            else:
                self._note("gauge_unconfirmed", unknown=True, **meta)
        self.gauge, self.gauge_at = now, f

    def _selection(self, s, p, actor, bag, gauge):
        code = p.get("hud_item_id")
        ready = (
            bag is not None
            and isinstance(code, str)
            and bag.get(code, 0) > 0
            and actor.get("role") == self.hero
            and not s.get("transition")
            and item_ready(s, 1, code, bag[code])
        )
        slot = p.get("selected_slot")
        self._note(
            "select_D", item=code, count=p.get("hud_item_count"), slot=slot, ready=ready, gauge=gauge
        )
        if ready and code in TRACK:
            self._cancel_use("next_D")
            self.use = _Use(self.frame, code, bag[code], slot)

    def _body(self, role):
        if self.ally is not None:
            if role == self.hero:
                self._note("return", role=self.ally)
                self.ally = None
            elif role != self.ally:
                self._note("ally_change", unknown=True, before=self.ally, after=role)
                self.ally = None
        u = self.use
        if u and u.item in ALLY and role == ALLY[u.item] and u.effect is None:
            u.effect = self.frame

    def _income(self, old, bag, receipt, source):
        item = receipt.get("item")
        start, xy = receipt.get("start"), receipt.get("xy")
        no_floor = (
            source == "pickup_pose_hud"
            and item == WATER
            and xy is None
            and self.hero == HEROES[3]
            and self.phase == "battle"
        )
        gains = {k: n - old.get(k, 0) for k, n in bag.items() if n > old.get(k, 0)}
        if (
            type(start) is not int
            or not self.start <= start < self.frame
            or (
                not no_floor
                and (
                    not isinstance(xy, (list, tuple)) or len(xy) != 2 or any(type(v) is not int for v in xy)
                )
            )
            or not isinstance(item, str)
            or receipt.get("before") != old
            or receipt.get("after") != bag
            or receipt.get("gains") != gains
            or any(k not in bag or bag[k] < count for k, count in old.items())
        ):
            return False
        # A single press cannot credit multiple items. Multiple +1 seal
        # changes under one order are a single receipt, never new seals.
        stamp = start
        if item in self.untrusted or stamp in self.ids:
            return False
        info = dict(start=start, source=source, item=item, xy=None if no_floor else list(xy), gains=gains)
        phase = self.by_phase[self.phase]
        if item == REFILL:
            eligible = {k: 1 for k, n in old.items() if k in SEALS and n < 9}
            if not eligible or eligible != gains:
                return False
            phase["orders"] += 1
            self.seal_gains.update(gains)
            self._note("order", **info, revived=[k for k in gains if old[k] == 0])
        else:
            if gains != {item: 1}:
                return False
            if not self.book.pickup(str(stamp), item, 1, _closed(old), _closed(bag)):
                return False
            if item in SEALS:
                self.seal_gains.update(gains)
                if item not in old:
                    phase["new_seals"] += 1
            if item == WATER:
                phase["picked"] += 1
            event = "seal_charge" if item in SEALS and item in old else "pickup"
            self._note(event, **info)
        self.ids.add(stamp)
        self.press = None
        return True

    def _unknown_stock(self, since, old, bag):
        diff = {k for k in old.keys() | bag.keys() if bag.get(k) != old.get(k)}
        if self.discard is not None and self.frame - self.discard <= 32:
            # A possible self-discard must not be credited again if repicked.
            self.untrusted.update(k for k in diff & TRACK if bag.get(k, 0) < old.get(k, 0))
        self._note(
            "stock_unconfirmed" if diff & TRACK else "stock_other",
            unknown=bool(diff & TRACK),
            since=since,
            before=old,
            after=bag,
        )

    def _remember_floor(self, s, p, combat, pad, bag, gauge, ground):
        # Extra evidence only. The normal receipt and live A paths take priority.
        # Keep the last three neutral frames, one pickup and the existing grace
        # period. No change in hit boxes or pickup behaviour.
        foes = [combat[i] for i in range(28, 36) if i in combat]
        cam = s.get("camera") or {}
        x, y = p.get("center_x"), p.get("lane_y")
        # This final observation precedes the next movement input. Keep it
        # only for Sun Quan's pending eight-frame confirmation, never for A/B/C/D.
        reaim = (
            self.hero == HEROES[8]
            and self.press
            and self.awaiting
            and self.frame - self.press.frame == _SUN_TAKE + 8
            and self.frame - self.awaiting[1] == 8
            and pad in _SUN_STEP
        )
        if (
            bag is None
            or ground is None
            or self.discard is not None
            or (pad not in (0, A) and not reaim)
            or s.get("pause_combat") is not False
            or s.get("position_suspended") is not False
            or any(
                s.get(k)
                for k in (
                    "prompt",
                    "transition",
                    "enemies",
                    "hit_labels",
                    "hit_lanes",
                    "edge_attacks",
                    "block_sparks",
                )
            )
            or len(foes) != len(self.roles)
            or any(
                not isinstance(a, dict)
                or type(a.get("hp")) is not int
                or a["hp"] != 0
                or type(a.get("role")) is not int
                or a["role"] != a.get("form")
                for a in foes
            )
            or {a["role"] for a in foes} != set(self.roles)
            or combat[36]["role"] != self.hero
            or p.get("form_hint")
            or p.get("panel_slots")
            or p.get("position_valid") is not True
            or type(x) is not int
            or type(y) is not int
            or not 0 <= x < 448
            or not 0 <= y < 224
            or type(p.get("score")) is not int
            or gauge is None
        ):
            self._floor.clear()
            return
        items = list(p.get("item_candidates") or []) + list(p.get("spent_seals") or [])
        slots = tuple(row["id"] for row in sorted(items, key=lambda r: r["slot"]))
        fixed = (
            cam["x"],
            cam["y"],
            y,
            combat[36]["hp"],
            p["score"],
            gauge,
            p.get("weapon_id_hint"),
            p.get("selected_slot"),
            p.get("hud_item_id"),
            p.get("hud_item_count"),
            tuple(i for i in range(28, 36) if i in combat),
        )
        pose = None
        ma = (
            self.hero in (HEROES[4], HEROES[13])
            and set(combat) == {28, 29, 36}
            and p.get("weapon_id_hint") == "0x0249"
            and not p.get("pose_hint")
        )
        sun = (
            self.hero == HEROES[8]
            and set(combat) == {28, 29, 36}
            and p.get("weapon_id_hint") == "0x0254"
            and not p.get("pose_hint")
        )
        if (
            (_pang_actor(self.hero, self.roles, combat) or ma or sun)
            and tuple(a["role"] for a in foes) == self.roles
            and type(p.get("shape")) is int
            and p.get("hp_pixels") == combat[36]["hp"]
            and not (self.use or self.ally or self.untrusted)
            and len(ground) == len(s["drops"])
            and all(n == 1 for n in ground.values())
        ):
            pose = p["shape"]
        self._floor.append(
            _Sample(self.frame, pad, x + cam["x"], y + cam["y"], fixed, slots, bag, ground, pose)
        )

    def _late_pickup(self, at, old, bag):
        """A missed seal or a blinking order, only after eight stable follow-up frames."""
        press = self.press
        check = None
        if (
            self.phase == "post"
            and press
            and press.bag == old
            and self.frame == at + 8
            and press.frame not in self.ids
        ):
            delay = at - press.frame
            if self.hero == HEROES[8] and delay == _SUN_TAKE:
                check = _sun_order
            elif self.hero in (HEROES[4], HEROES[13]) and delay == 2 + len(_MA_LIFT):
                check = _ma_blink
            elif self.hero in (HEROES[7], HEROES[16]) and delay == 13:
                check = _hidden_order if self.hero == HEROES[16] else _pang_order
        if check:
            proof = check(self._floor, press, old, bag)
            if proof and self._income(old, bag, proof, "A"):
                self.events[-1].update(frame=at, confirmed=self.frame)
                return True
            return False
        if (
            not press
            or self.frame != at + 8
            or not 18 <= at - press.frame <= 19
            or press.bag != old
            or press.frame in self.ids
        ):
            return False
        start = press.frame
        samples = [r for r in self._floor if r.f >= start - 3]
        if len(samples) != self.frame - start + 4 or any(
            r.f != start - 3 + i or r.fixed != samples[0].fixed or r.bag != (old if r.f < at else bag)
            for i, r in enumerate(samples)
        ):
            return False
        pre, after = samples[:-9], samples[-9:]
        key = pre[3]
        if (
            key.pad != A
            or any(r.pad for r in pre[:3] + after)
            or any(r.pad for r in pre[7:])
            or any(r.slots != key.slots for r in pre)
            or any(r.slots != after[0].slots for r in after)
            or any(abs(r.x - key.x) > 10 for r in samples[3:])
        ):
            return False
        gains = {k: n - old.get(k, 0) for k, n in bag.items() if n != old.get(k, 0)}
        eligible = {k: 1 for k, n in old.items() if k in SEALS and n < 9}
        if len(eligible) >= 2 and gains == eligible and after[0].slots == key.slots:
            item = REFILL
        elif len(gains) == 1:
            item, count = next(iter(gains.items()))
            if (
                item not in SEALS
                or item in old
                or count != 1
                or ALLY[item] not in self.roles
                or after[0].slots != key.slots + (item,)
            ):
                return False
        else:
            return False
        # A changing pose can move the apparent centre, and an adjacent icon
        # may blink on the A edge. Require one and only one terminal loss,
        # even considering every other matching sprite in the entire scene.
        shown = [{k for k in r.floor if k[0] == item} for r in samples]
        before = set.union(*shown[:-9])
        kept = set.union(*shown[-9:])
        if not kept <= before or len(before - kept) != 1:
            return False
        (lost,) = before - kept
        _, x, y, _ = lost
        if (
            abs(y - key.y) > 14
            or any(r.floor[lost] != 1 for r in pre[:2] + pre[-2:])
            or any(r.floor[lost] > 1 for r in pre)
            or any(abs(r.x - x) > 36 for r in pre[:2])
        ):
            return False
        if item == REFILL:
            # Two visible frames during the same A pulse, then at least
            # two more flashes. The originally visible order remains.
            if (
                abs(key.x - x) > 36
                or key.floor[lost]
                or not all(r.pad == A and r.floor[lost] == 1 for r in pre[4:6])
                or sum(r.floor[lost] for r in pre[6:-2]) < 4
                or not any(k[0] == REFILL and all(r.floor[k] == 1 for r in samples) for k in press.nearby)
            ):
                return False
        elif (
            not 36 < abs(key.x - x) <= 50
            or abs(pre[2].x - key.x) > 2
            or not 12 <= abs(pre[1].x - pre[2].x) <= 24
            or any(r.floor[lost] != 1 for r in pre)
            or not any(all(r.floor[k] == 1 for r in samples) for k in press.nearby)
        ):
            return False
        proof = dict(item=item, xy=[x, y], gains=gains, before=old, after=bag, start=start)
        if not self._income(old, bag, proof, "A"):
            return False
        self.events[-1].update(frame=at, confirmed=self.frame)
        return True

    def _remember_order(self, s, p, combat, pad, bag, gauge, ground):
        # Separate from the normal A-edge tracker: never create a general
        # press for an absent icon, nor expand the radius for other items.
        records = self._orders
        ma = self.hero == HEROES[4]
        if ma and (
            self.phase != "battle" or (not self.awaiting and p.get("shape") not in _MA_LIFT + (0xF40EB,))
        ):
            records.clear()
            return
        post = self.phase == "post"
        if (
            bag is None
            or self.use
            or self.ally
            or self.discard is not None
            or self.untrusted
            or self.phase == "opening"
            or len(self.roles) != 2
            or gauge is None
            or pad & ~(A | LEFT | RIGHT | UP | DOWN)
            or s.get("pause_combat") is not False
            or s.get("position_suspended") is not False
            or any(
                s.get(k)
                for k in ("prompt", "transition", "hit_labels", "hit_lanes", "edge_attacks", "block_sparks")
            )
            or p.get("form_hint")
            or p.get("panel_slots")
            or p.get("position_valid") is not True
            or combat[36]["role"] != self.hero
            or p.get("hp_pixels") != combat[36]["hp"]
            or sum(k in SEALS and v < 9 for k, v in bag.items()) < 2
        ):
            records.clear()
            return
        foes = [combat[i] for i in range(28, 36) if i in combat]
        cam = s.get("camera") or {}
        cx, cy = cam.get("x"), cam.get("y")
        x, y = p.get("center_x"), p.get("lane_y")
        pose, score = p.get("shape"), p.get("score")
        if (
            not all(type(n) is int for n in (x, y, cx, cy, pose, score))
            or not 0 <= x < 448
            or not 0 <= y < 224
            or 28 not in combat
            or 29 not in combat
            or len(foes) != 2
            or any(
                not isinstance(a, dict)
                or type(a.get("role")) is not int
                or a.get("role") != a.get("form")
                or type(a.get("hp")) is not int
                or a["hp"] < 0
                for a in foes
            )
            or tuple(a["role"] for a in foes) != self.roles
            or sum(a["hp"] == 0 for a in foes) != (2 if post else 1)
            or (post and s.get("enemies"))
            or not isinstance(s.get("drops"), (tuple, list))
        ):
            records.clear()
            return
        if ground is None:
            ground = Counter(_ground(s["drops"], cx, cy))
        orders = frozenset((x, y) for k, x, y, _ in ground if k == REFILL)
        if any(n != 1 for k, n in ground.items() if k[0] == REFILL):
            records.clear()
            return
        items = list(p.get("item_candidates") or []) + list(p.get("spent_seals") or [])
        slots = tuple(row["id"] for row in sorted(items, key=lambda r: r["slot"]))
        if ma:
            slot = p.get("selected_slot")
            if (
                set(combat) != {28, 29, 36}
                or self.press
                or pad & A
                or p.get("weapon_id_hint") != "0x0249"
                or p.get("spent_seals")
                or type(slot) is not int
                or not 1 <= slot <= len(slots)
                or p.get("hud_item_id") != slots[slot - 1]
                or type(p.get("hud_item_count")) is not int
                or p["hud_item_count"] != bag[slots[slot - 1]]
                or len(ground) != len(s["drops"])
                or any(n != 1 for n in ground.values())
            ):
                records.clear()
                return
        fixed = (
            post,
            cx,
            cy,
            None if ma else y,
            combat[36]["hp"],
            gauge,
            slots,
            p.get("weapon_id_hint"),
            p.get("selected_slot"),
            p.get("hud_item_id"),
            p.get("hud_item_count"),
            tuple(a["hp"] for a in foes),
        )
        records.append(
            _OrderFrame(
                self.frame, pad, x + cx, y + cy, pose, score, fixed, bag, orders, ground if ma else None
            )
        )

    def _order_proof(self, at, old, bag):
        if self.hero == HEROES[3]:
            return self._archer.proof(at, self.frame, old, bag)
        if not self._orders:
            return None
        if self.hero == HEROES[4]:
            if self.phase == "battle" and self.press is None and at - len(_MA_LIFT) not in self.ids:
                return _ma_order(self._orders, at, self.frame, old, bag)
            return None
        post = self.phase == "post"
        start = at - (19 if post else 18)
        capped = sum(k in SEALS and v == 9 for k, v in old.items())
        gains = {k: 1 for k, v in old.items() if k in SEALS and v < 9}
        if (
            len(gains) != 2
            or capped != (2 if post else 0)
            or start in self.ids
            or {k: v + gains.get(k, 0) for k, v in old.items()} != bag
        ):
            return None
        # Two capped stacks coincided with +10,000 on the gain frame.
        # All uncapped pairs in battle showed zero score change.
        rows = [r for r in self._orders if r.f >= start - 2]
        if len(rows) != self.frame - start + 3 or any(
            r.f != start - 2 + i
            or r.fixed != rows[0].fixed
            or r.bag != (old if r.f < at else bag)
            or r.score != rows[0].score + (5000 * capped if r.f >= at else 0)
            for i, r in enumerate(rows)
        ):
            return None
        pre, after = rows[: at - start + 2], rows[at - start + 2 :]
        key = pre[2]
        if (
            any(r.pad for r in pre[:2])
            or key.pad != A
            or key.pose not in (0x50778, 0x50974)
            or after[0].pose != 0x50778
            or tuple(r.pose for r in pre[-17:]) != _LIFT
            or any(abs(r.x - key.x) > 11 for r in pre)
            or after[0].x != key.x
        ):
            return None
        if post:
            if not self.press or self.press.frame != start or self.press.bag != old:
                return None
            xy = _paired_blink(pre, after)
        else:
            if self.press is not None:
                return None
            xy = _moving_order(pre[2:], after)
        if xy:
            return dict(item=REFILL, xy=xy, gains=gains, before=old, after=bag, start=start)

    def _inventory(self, bag, receipts, ground, hp, score):
        f, old = self.frame, self.bag
        if bag is None:
            self.missing["inventory"] += 1
            return
        if self.awaiting:
            since, at, before, after = self.awaiting
            if bag != after or f - at > 8:
                self._unknown_stock(since, before, after)
                self.awaiting = self.press = None
        if old is None:
            self.initial_bag = bag
        elif bag != old:
            u = self.use
            changed = {k for k in old.keys() | bag.keys() if bag.get(k) != old.get(k)}
            if (
                u
                and changed == {u.item}
                and u.loss is None
                and old.get(u.item) == u.count
                and bag.get(u.item, 0) == u.count - 1
            ):
                u.loss = f
            elif all(k in bag and bag[k] >= v for k, v in old.items()):
                self.awaiting = (self.bag_at, f, old, bag)
            else:
                self._unknown_stock(self.bag_at, old, bag)
                self.press = None
        if self.awaiting:
            since, at, before, after = self.awaiting
            ok = any(self._income(before, after, r, "receipt") for r in _fresh(receipts, f))
            if not ok and self.press and self.press.bag == before and ground is not None:
                got = _receipt(self.press, ground, after, hp, score)
                if got:
                    ok = self._income(before, after, dict(start=self.press.frame, **got), "A")
            if not ok and f - at == 8:
                ok = self._late_pickup(at, before, after)
            proof = None
            if not ok and (self.press is None or f - at == 8):
                proof = self._order_proof(at, before, after)
                if proof and f - at == 8 and self._income(before, after, proof, proof.get("source", "A")):
                    self.events[-1].update(frame=at, confirmed=f)
                    ok = True
            if ok:
                self.awaiting = None
            elif f - at >= 8 or (self.press is None and not proof):
                self._unknown_stock(since, before, after)
                self.awaiting = self.press = None
        self.bag, self.bag_at = bag, f

    def _observe_floor(self, s, p, bag, actor, pressed):
        cam, drops = s.get("camera") or {}, s.get("drops")
        cx, cy = cam.get("x"), cam.get("y")
        if not isinstance(drops, (tuple, list)) or type(cx) is not int or type(cy) is not int:
            return None
        floor = Counter(_ground(drops, cx, cy))
        x, y = p.get("center_x"), p.get("lane_y")
        if (
            pressed
            and self.awaiting is None
            and bag is not None
            and p.get("position_valid") is True
            and actor["role"] == self.hero
            and not p.get("form_hint")
            and type(x) is int
            and type(y) is int
            and not s.get("transition")
        ):
            near = Counter(
                {k: n for k, n in floor.items() if abs(k[1] - cx - x) <= 36 and abs(k[2] - cy - y) <= 18}
            )
            # In a pile of seals, the visible weapon can shift the sprite
            # centre. Only widen order evidence after KO, when at least
            # two separate old stacks can confirm an order. Ordinary
            # items keep their range. _receipt still requires a unique
            # disappearance and every eligible stack to gain exactly one.
            if (
                self.phase == "post"
                and s.get("pause_combat") is False
                and not s.get("prompt")
                and not s.get("position_suspended")
                and sum(k in SEALS and v < 9 for k, v in bag.items()) >= 2
            ):
                seals = [k for k in near if k[0] in SEALS]
                for k, count in floor.items():
                    if (
                        k[0] == REFILL
                        and count == 1
                        and 36 < abs(k[1] - cx - x) <= 40
                        and abs(k[2] - cy - y) <= 14
                        and any(abs(k[1] - q[1]) <= 28 and abs(k[2] - q[2]) <= 14 for q in seals)
                    ):
                        near[k] = 1
            if near:
                self.press = Press(self.frame, (), near, bag, actor["hp"], p.get("score"))
        return floor

    def observe(self, f, s, combat, pad, *, receipts=(), opening=False, post=False):
        """Supply the current pre-step state and the final 1P pad for that step."""
        if (
            type(f) is not int
            or f < 0
            or type(pad) is not int
            or pad < 0
            or opening
            and post
            or self.frame is not None
            and f < self.frame
        ):
            raise ValueError("帧号递增、按键为非负整数，开局与战后不能重叠")
        if self.frame == f:
            return
        if self.start is None:
            self.start = f
        self.frame = f
        self.phase = "opening" if opening else "post" if post else "battle"
        prev, self.pad = self.pad, pad
        players = s.get("players") or {}
        p, actor = players.get(1) or {}, combat.get(36) or {}
        portrait, hp = p.get("character_id"), actor.get("hp")
        if (
            s.get("chapter_signal") != 8
            or set(players) != {1}
            or any((combat.get(i) or {}).get("hp") for i in (37, 38, 39))
            or type(portrait) is not int
            or not 0 <= portrait < len(HEROES)
            or actor.get("form") != HEROES[portrait]
            or type(actor.get("role")) is not int
            or self.hero is not None
            and self.hero != HEROES[portrait]
            or type(hp) is not int
            or not 0 < hp <= 128
            or p.get("lives_with_current") != 1
        ):
            self.missing["player"] += 1
            self._cancel_use("lost_identity")
            self.press = None
            return
        self.hero = HEROES[portrait]
        if portrait in (3, 4, 7, 8, 10, 13, 16):
            p = _pose(s, p)
        if self.use and f - self.use.start > (24 if self.use.item == WATER else 96):
            self._cancel_use("timeout")
        if self.press and f - self.press.frame > 40:
            self.press = None
        bag = _bag(p) if p.get("panel_closed") is True and not p.get("open_panel") else None
        gauge = _units(p)
        buttons = pad & (A | B | C | D)
        down_a = buttons == A and not prev & A
        ground = None
        if self.press or post:
            ground = self._observe_floor(s, p, bag, actor, False)
        if post:
            self._remember_floor(s, p, combat, pad, bag, gauge, ground)
        if self.hero in (HEROES[10], HEROES[4]):
            self._remember_order(s, p, combat, pad, bag, gauge, ground)
        if self.hero == HEROES[3] and len(self.roles) == 2:
            if (
                self.use
                or self.ally
                or self.discard is not None
                or self.untrusted
                or opening
                or tuple((combat.get(i) or {}).get("role") for i in (28, 29)) != self.roles
            ):
                self._archer.rows.clear()
            else:
                if ground is None:
                    ground = self._observe_floor(s, p, bag, actor, False)
                self._archer.record(f, s, p, combat, pad, bag, gauge, ground, post=post)
        self._body(actor["role"])
        self._gauge(gauge)
        self._inventory(bag, receipts, ground, hp, p.get("score"))
        self._settle()
        # This pad has not yet affected the observation. Never attribute a
        # decrement already visible on this frame to the button just selected.
        if down_a:
            self._observe_floor(s, p, bag, actor, True)
        elif buttons == D and not prev & D:
            self._selection(s, p, actor, bag, gauge)
        elif buttons & (B | C) == B | C:
            self.discard = f
            self._cancel_use("discard_input")
            self.press = None

    def report(self):
        """A JSON-ready snapshot. Report-only diagnostics cannot alter the ledger."""
        b = self.book.report()
        totals = {k: sum(c[k] for c in self.by_phase.values()) for k in FIELDS}
        assert (totals["spent_bars"], totals["picked"], totals["used"], totals["water_gain"]) == (
            b["team_spent"],
            b["bottles_picked"],
            b["bottles_used"],
            b["actual_water_gain"] * 64,
        )
        first = None if self.initial_bag is None else self.initial_bag.get(WATER, 0)
        last = None if self.bag is None else self.bag.get(WATER, 0)
        water_error = None if first is None else last - (first + totals["picked"] - totals["used"])
        meter_error = (
            None
            if self.gauge is None
            else self.gauge
            - (self.initial_gauge + totals["water_gain"] + totals["other_gain"] - 64 * totals["spent_bars"])
        )
        pending = vars(self.use).copy() if self.use else None
        unresolved = bool(self.use and (self.use.loss is not None or self.use.effect is not None))
        ok = not (self.unknown or unresolved or self.awaiting) and meter_error == 0 and water_error == 0
        return dict(
            roles=list(self.roles),
            bosses=list(self.book.bosses),
            seat=1,
            frames=[self.start, self.frame],
            gauge_start=self.initial_gauge,
            gauge_end=self.gauge,
            water_start=first,
            water_end=last,
            **totals,
            gauge_error=meter_error,
            water_error=water_error,
            gross_budget=5 * totals["picked"] - totals["spent_bars"],
            margin=b["margin"] if ok else None,
            result=b["result"] if ok or self.book.exempt else "待核",
            exempt=self.book.exempt,
            consistent=ok,
            pending=pending,
            pickup_pending=list(self.awaiting) if self.awaiting else None,
            by_phase={k: dict(v) for k, v in self.by_phase.items()},
            seal_gains=dict(self.seal_gains),
            seals_spent=dict(self.seal_uses),
            ally_active=self.ally,
            missing=dict(self.missing),
            last_valid=dict(gauge=self.gauge_at, inventory=self.bag_at),
            events=list(self.events),
            unknown=list(self.unknown),
        )
