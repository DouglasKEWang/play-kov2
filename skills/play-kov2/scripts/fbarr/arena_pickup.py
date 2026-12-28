"""One-frame C post-fight pickup decisions for the sole 1P seat (China 204).

The caller proves that the last living member of this encounter dropped to
zero. No game handles, input playback, file I/O, or changes to observations.
"""

from collections import Counter
from dataclasses import dataclass

if __package__:
    from .defense import ROLES
else:
    from defense import ROLES
if __package__:
    from .live_pack import NAMES
else:
    from live_pack import NAMES
if __package__:
    from .kov2_state import BAG_DROPS
else:
    from kov2_state import BAG_DROPS
if __package__:
    from .pgm import A, DOWN, LEFT, RIGHT, UP
else:
    from pgm import A, DOWN, LEFT, RIGHT, UP

HEROES = tuple(sorted(ROLES))
WATER, MEDICINE, HERB = "0x021B", "0x021C", "0x021E"
REFILL = "seal_refill"
# Twelve generals and the elephant token. The flag has no verified refill.
SEALS = frozenset(f"0x{i:04X}" for i in range(0x22E, 0x23B))
PREFERRED = ("0x0234", "0x0239", "0x0231", "0x0232", "0x0237", "0x0233")
FOODS = {"food", "rice_ball", "meat_skewer"}
LABELS = {**NAMES, REFILL: "军令状", **{k: "食物" for k in FOODS}}
# First try the middle of the foot lane. On a miss re-aim a little lower
# then higher. These are relative approach tolerances, never stage timings.
AIMS = ((0, 0, 5, 3), (0, 5, 3, 2), (0, -4, 3, 2))


def _int(n, lo, hi):
    return type(n) is int and lo <= n <= hi


def _bag(p):
    goods, grey = p.get("item_candidates"), p.get("spent_seals", [])
    n = p.get("inventory_slot_count")
    if (
        not _int(n, 0, 8)
        or not isinstance(goods, list)
        or not isinstance(grey, list)
        or n != len(goods) + len(grey)
    ):
        return None
    out, slots = {}, set()
    for i, obj in enumerate(goods + grey):
        if not isinstance(obj, dict):
            return None
        code, count, slot = obj.get("id"), obj.get("count"), obj.get("slot")
        if not isinstance(code, str) or not code or code in out or not _int(slot, 1, n) or slot in slots:
            return None
        if i < len(goods):
            if not _int(count, 1, 9):
                return None
        elif code not in SEALS | {"0x023B"} or not _int(count, 0, 0):
            return None
        out[code] = count
        slots.add(slot)
    return out


def _clear(s, combat, motion):
    if (
        s.get("chapter_signal") != 8
        or s.get("prompt")
        or s.get("transition")
        or s.get("position_suspended")
        or s.get("enemies")
        or s.get("edge_attacks")
        or s.get("hit_lanes")
        or s.get("boss")
        or s.get("second_boss")
    ):
        return False
    # Be stricter than "no visible opponent". A second body can be offscreen.
    for n in range(28, 36):
        if n in combat and not _int((combat[n] or {}).get("hp"), 0, 0):
            return False
        if (motion.get(n) or {}).get("attack_group"):
            return False
    return not any((combat.get(n) or {}).get("hp") for n in range(37, 40))


def _raw_foot(p, s, actor, body):
    """Use the actor origin for aiming. A weapon can shift the sprite center."""
    hero = p.get("character_id")
    if not _int(hero, 0, len(HEROES) - 1):
        return None
    role, hp = HEROES[hero], actor.get("hp")
    if (
        actor.get("role") != role
        or actor.get("form") != role
        or p.get("form_hint")
        or p.get("pose_hint")
        or not _int(hp, 1, 128)
        or p.get("lives_with_current") != 1
        or p.get("position_valid") is not True
        or p.get("panel_closed") is not True
        or p.get("open_panel")
        or body.get("vertical_offset") != 0
        or body.get("mode") != 2
    ):
        return None
    cam = s.get("camera") or {}
    cx, cy = cam.get("x"), cam.get("y")
    x, y = body.get("world_x"), body.get("world_y")
    sx, sy = p.get("center_x"), p.get("lane_y")
    if (
        not all(type(v) is int for v in (cx, cy, x, y))
        or not _int(sx, 0, 447)
        or not _int(sy, 0, 223)
        or abs(x - cx - sx) > 96
        or abs(y - cy - sy) > 6
    ):
        return None
    return x, y, cx, cy


def _ground(drops, cx, cy):
    for d in drops:
        if not isinstance(d, dict):
            continue
        x, y = d.get("center_x"), d.get("lane_y")
        if not (_int(x, 0, 447) and _int(y, 0, 223)):
            continue
        k, item, gain = d.get("kind"), d.get("item_id"), d.get("observed_heal_pixels")
        if k == "unknown" and not item and isinstance(d.get("xywh"), (tuple, list)):
            art = (d.get("palette"), d.get("shape"), *d["xywh"][2:4])
            if all(type(v) is int for v in art):
                item, k = BAG_DROPS.get(art), "inventory"
        if k == "inventory" and isinstance(item, str) and item in SEALS | {WATER, MEDICINE, HERB}:
            yield item, x + cx, y + cy, 0
        elif not item and k == REFILL:
            yield k, x + cx, y + cy, 0
        elif not item and k in FOODS and _int(gain, 1, 128):
            yield k, x + cx, y + cy, gain


def _priority(key, bag, hp, reserve):
    item = key[0]
    if item in FOODS:
        return (0 if hp <= 48 else 2) if hp < 128 else None
    if item == REFILL:
        if any(k in SEALS and v < 9 for k, v in bag.items()):
            return 1 if len(bag) == 8 else 4
        return None
    if bag.get(item, 0) >= 9 or (item not in bag and len(bag) == 8):
        return None
    # Reserve a single slot only on an explicit, verified plan from outside.
    if reserve and reserve not in bag and item != reserve and item not in bag and len(bag) == 7:
        return None
    if item == WATER:
        return 1
    if item == MEDICINE:
        return 2
    if item in SEALS:
        return 3
    if item == HERB and (item in bag or len(bag) <= 5):
        return 5  # Antidote, not immediate healing.
    return None


@dataclass
class Press:
    frame: int
    target: tuple
    nearby: Counter
    bag: dict
    hp: int
    score: int | None
    released: bool = False


def _receipt(attempt, ground, bag, hp, score):
    """Credit exactly one observed loss on the ground and the matching 1P gain."""
    before = attempt.bag
    if any(k not in bag or bag[k] < count for k, count in before.items()):
        return None
    increase = {k: v - before.get(k, 0) for k, v in bag.items() if v > before.get(k, 0)}
    # Do not assign the credit to the intended target by default. A nearby
    # drop can be picked instead. Distinguish a new seal from an order.
    refill = {k: 1 for k, v in before.items() if k in SEALS and v < 9}
    heal = hp - attempt.hp
    matches = []
    for key, missing in (attempt.nearby - ground).items():
        if missing != 1:
            continue
        item, x, y, value = key
        if item in FOODS:
            if (
                not increase
                and heal > 0
                and heal == min(value, 128 - attempt.hp)
                and type(score) is int
                and score == attempt.score
            ):
                matches.append(key)
        elif heal == 0 and increase:
            if item == REFILL and increase == refill:
                matches.append(key)
            elif increase == {item: 1}:
                matches.append(key)
    if len(matches) != 1:
        return None
    item, x, y, value = matches[0]
    return dict(item=item, xy=[x, y], gains=increase, hp_gain=heal, before=before.copy(), after=bag.copy())


class Pickup:
    """Call on every frame, including unsafe frames. The caller applies one pad."""

    def __init__(self, *, exclude=(), reserve=None, wait_blink=True):
        self.wait_blink = wait_blink
        self.exclude = frozenset((exclude,) if isinstance(exclude, str) else exclude)
        if reserve is not None and (reserve not in SEALS | {WATER} or reserve in self.exclude):
            raise ValueError("预留格应指定可收的神龙古水或降将令")
        self.reserve = reserve
        self.receipts = []
        self.events = []
        self.last_frame = None
        self._cancel()

    def _cancel(self):
        self.character = None
        self.pending = self.target = self.still = self._visible = None
        self.stable = 0
        self.seen = {}
        self.tries = Counter()
        self.blocked = set()
        self.best = self.improved = None
        self.release_until = 0

    def _note(self, f, event, **info):
        entry = dict(frame=f, seat=1, event=event, **info)
        self.events.append(entry)
        return entry

    def _forget(self):
        self.target = self.still = self.best = self.improved = self._visible = None
        self.stable = 0

    def _pending(self, f, ground, bag, hp, score, x, y):
        attempt = self.pending
        key = attempt.target
        item, tx, ty, _ = key
        name = LABELS[item]
        delta = f - attempt.frame
        receipt = _receipt(attempt, ground, bag, hp, score)
        if receipt:
            self.receipts.append(self._note(f, "实收", start=attempt.frame, target=item, **receipt))
            self.pending = None
            self._forget()
            self.release_until = max(f + 1, attempt.frame + 25)
            return 0, "1P 已收" + LABELS[receipt["item"]]
        # Keep the A edge short, and never restart a released pulse.
        if (
            not attempt.released
            and delta < 4
            and key in ground
            and bag == attempt.bag
            and abs(tx - x) <= 10
            and abs(ty - y) <= 9
        ):
            return A, "点 A 拾" + name
        attempt.released = True
        if delta < 34:
            return 0, "核对 1P " + name
        self._note(f, "未确认", start=attempt.frame, target=item, xy=[tx, ty])
        self.pending = None
        self._forget()
        return 0, "松手重看地面"

    def _brief_gap(self, f, ground, bag, hp, x, y, camera, choices, protected):
        # During a two-frame blink a visible herb may point the other way.
        # Retain only a nearby stationary target verified on consecutive reads.
        key = self.target
        if not key or key in ground or not self._visible:
            return False
        last, streak, old_bag, old_hp, old_camera, px, py = self._visible
        item, tx, ty, _ = key
        if (
            not 1 <= f - last <= 2
            or streak < 2
            or (old_bag, old_hp, old_camera) != (bag, hp, camera)
            or abs(x - px) > 12
            or abs(y - py) > 8
            or abs(x - tx) > 24
            or abs(y - ty) > 20
            or item in FOODS
            or item in self.exclude
            or item == HERB
            or key in self.blocked
            or self.tries[key] >= len(AIMS)
            or any(abs(k[1] - tx) <= 12 and abs(k[2] - ty) <= 7 for k in protected)
        ):
            return False
        priority = _priority(key, bag, hp, self.reserve)
        return priority is not None and all(q[0] > priority for q in choices)

    def _approach(self, f, ground, bag, hp, score, x, y, camera):
        # Track world positions, never the drawing queue index. A spent target
        # cannot suppress a later wave in the same spot after a real gap.
        for key, last in tuple(self.seen.items()):
            if f - last > 40:
                del self.seen[key]
                self.tries.pop(key, None)
                self.blocked.discard(key)
        protected = [k for k in ground if k[0] in self.exclude]
        choices = []
        for key in ground:
            self.seen[key] = f
            if key in self.blocked or self.tries[key] >= len(AIMS):
                continue
            if any(abs(k[1] - key[1]) <= 12 and abs(k[2] - key[2]) <= 7 for k in protected):
                continue
            priority = _priority(key, bag, hp, self.reserve)
            if priority is None:
                continue
            item, tx, ty, _ = key
            distance = abs(tx - x) + 2 * abs(ty - y)
            # Do not spend the whole pickup window walking through the
            # pile to a distant seal, but prefer a strong one when close.
            penalty = 30 if item in SEALS and item not in PREFERRED else 0
            choices.append((priority, int(key != self.target), distance + penalty, key))
        gap = self.wait_blink and self._brief_gap(f, ground, bag, hp, x, y, camera, choices, protected)
        if gap:
            key = self.target
        else:
            if not choices:
                self._forget()
                return None
            key = min(choices)[-1]
            if self.target != key:
                self._forget()
                self.target = key
            v = self._visible
            consecutive = v and f == v[0] + 1 and v[2:5] == (bag, hp, camera)
            self._visible = (f, v[1] + 1 if consecutive else 1, bag, hp, camera, x, y)
        item, tx, ty, _ = key
        name = LABELS[item]
        ox, oy, rx, ry = AIMS[self.tries[key]]
        dx, dy = tx + ox - x, ty + oy - y
        dist = abs(dx) + 2 * abs(dy)
        if self.best is None or dist < self.best:
            self.best, self.improved = dist, f
        elif f - self.improved >= 32:
            self.blocked.add(key)
            self._note(f, "未能接近", target=item, xy=[tx, ty])
            self._forget()
            return 0, "改看其他掉落"
        horizontal = (LEFT if dx < 0 else RIGHT) if abs(dx) > rx else 0
        vertical = (UP if dy < 0 else DOWN) if abs(dy) > ry else 0
        if horizontal or vertical:
            self.still, self.stable = None, 0
            return horizontal | vertical, ("闪烁时靠近" if gap else "接近") + name
        self.stable = self.stable + 1 if self.still == (x, y) else 1
        self.still = x, y
        # Never pulse A or add an invisible item to a receipt candidate.
        if gap:
            return 0, "等目标重现" + name
        if self.stable < 3:
            return 0, "对准" + name
        nearby = Counter({k: n for k, n in ground.items() if abs(k[1] - x) <= 28 and abs(k[2] - y) <= 14})
        self.pending = Press(f, key, nearby, bag, hp, score)
        self.tries[key] += 1
        self._note(f, "点 A", target=item, xy=[tx, ty], foot=[x, y], attempt=self.tries[key])
        return A, "点 A 拾" + name

    def decide(self, f, s, combat, motion, *, safe):
        """Return None for caller control, or (integer 1P mask, Chinese label)."""
        self.events.clear()
        if (
            type(f) is not int
            or f < 0
            or not isinstance(s, dict)
            or not isinstance(combat, dict)
            or not isinstance(motion, dict)
        ):
            self._cancel()
            self.last_frame = None
            return None
        if self.last_frame is not None and f != self.last_frame + 1:
            self._cancel()
        self.last_frame = f
        if safe is not True or not _clear(s, combat, motion) or set(s.get("players") or {}) - {1}:
            self._cancel()
            return None
        p = (s.get("players") or {}).get(1) or {}
        actor, body = combat.get(36) or {}, motion.get(36) or {}
        if (
            p.get("open_panel")
            or p.get("panel_closed") is False
            or p.get("form_hint")
            or (self.character is not None and p and p.get("character_id") != self.character)
            or (self.character is not None and actor.get("role") != HEROES[self.character])
            or actor.get("role") != actor.get("form")
            or not _int(actor.get("hp"), 1, 128)
            or (self.pending and actor["hp"] < self.pending.hp)
        ):
            self._cancel()
            return None
        foot = _raw_foot(p, s, actor, body)
        bag, drops = _bag(p), s.get("drops")
        if s.get("pause_combat") or foot is None or bag is None or not isinstance(drops, list):
            # A brief HUD gap is not a loss. Do not move or press through it.
            if self.pending:
                self.pending.released = True
                if f - self.pending.frame >= 34:
                    self.pending = None
            self._forget()
            return None
        self.character = p["character_id"]
        x, y, cx, cy = foot
        ground = Counter(_ground(drops, cx, cy))
        if self.pending:
            return self._pending(f, ground, bag, actor["hp"], p.get("score"), x, y)
        if f < self.release_until:
            return 0, "松手等收招"
        return self._approach(f, ground, bag, actor["hp"], p.get("score"), x, y, (cx, cy))
