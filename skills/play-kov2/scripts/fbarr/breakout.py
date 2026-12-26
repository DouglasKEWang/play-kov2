"""One health-costing escape for an actual encirclement, per controlled player."""
from dataclasses import dataclass

if __package__:
    from .pgm import A, B
else:
    from pgm import A, B


@dataclass
class Attempt:
    start: int
    hp: int
    role: int
    confirmed: bool = False
    recovering: bool = True
    clear: int = 0


def _ground(body):
    return (body.get("vertical_offset") == 0
            and type(body.get("world_x")) is int and type(body.get("world_y")) is int)


def _pressure(s, hero, combat, motion):
    """World coordinates, not sprite widths. Ignore corpses and hit-stun."""
    seen = set()
    for enemy in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
        slot = enemy.get("slot")
        if type(slot) is not int or not 1 <= slot <= 8 or slot in seen:
            continue
        seen.add(slot)
        actor, body = combat.get(slot+27, {}), motion.get(slot+27, {})
        # Passing cavalry can cross both sides of the sprite in one
        # charge. Evade that attack without spending eight health.
        if (not actor.get("hp") or actor.get("role") in (None, 0, 52) or not _ground(body)
                or body.get("mode") not in (2, 3, 6)):
            continue
        dx = body["world_x"] - hero["world_x"]
        dy = body["world_y"] - hero["world_y"]
        if abs(dx) <= 148 and abs(dy) <= 18:
            yield slot, (dx, body["mode"] in (3, 6))


def _pinned(hero, hp, rivals):
    # Nine HP is the minimum for a burst. The final sliver is only worth
    # risking against a pile-up in a corner, not a single incoming hit.
    x, y = hero.get("center_x"), hero.get("lane_y")
    if hp <= 8 or type(x) is not int or type(y) is not int:
        return False
    swings = [dx for dx, attacking in rivals if attacking]
    close = [dx for dx, _ in rivals if abs(dx) <= 84]
    if (len(swings) < 2 or len(close) < 2 or not any(abs(dx) <= 52 for dx in swings)):
        return False
    edge = x <= 64 or x >= 384
    corner = edge and (y <= 125 or y >= 194)
    if hp <= 16:
        return corner and len(swings) >= 3
    flanked = min(swings) < 0 < max(swings)
    if flanked and (min(close) < 0 < max(close) or len(swings) >= 3):
        return True
    return edge and len(swings) >= 3


class Breakout:
    """Never hold A+B. Re-arm only after the player really gets clear."""

    def __init__(self):
        self.attempts = {}
        self.recent = {}

    def forget(self, seat):
        self.attempts.pop(seat, None)
        self.recent.pop(seat, None)

    def react(self, f, seat, hero, actor, s, combat, motion, *, can_block=None):
        hp, role = actor["hp"], actor["role"]
        mode = hero.get("mode")
        if (not _ground(hero) or not hp or role != actor.get("form")
                or s.get("horse_race") or s.get("well") or s.get("pause_combat")):
            return
        last = self.attempts.get(seat)
        if last and last.role != role:
            self.forget(seat)
            last = None
        if last and last.recovering:
            age = f-last.start
            if not last.confirmed and age <= 4 and mode == 3 and hp == last.hp-8:
                last.confirmed = True
            if last.confirmed and mode == 3 and age < 150:
                return 0, "A+B 已扣八点血，松手等收招"
            if not last.confirmed and age <= 4:
                return 0, "松手核对 A+B 解围"
            last.recovering = False
        if mode not in (2, 8):
            if last:
                last.clear = 0
            return
        rivals = dict(_pressure(s, hero, combat, motion))
        if last:
            if last.confirmed:
                last.clear = last.clear+1 if len(rivals) < 2 and mode == 2 else 0
                if last.clear < 24 or f-last.start < 120:
                    return
            elif f-last.start < 45:
                return
            self.attempts.pop(seat, None)
        if not _pinned(hero, hp, rivals.values()):
            return
        if can_block and can_block({slot for slot, (_, swings) in rivals.items() if swings}):
            return
        x, y = hero["world_x"], hero["world_y"]
        for other, (when, ox, oy) in self.recent.items():
            if other != seat and f-when < 30 and abs(x-ox) <= 125 and abs(y-oy) <= 28:
                return
        self.attempts[seat] = Attempt(f, hp, role)
        self.recent[seat] = f, x, y
        return A | B, "受围，点按 A+B 解围"
