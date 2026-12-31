"""Follow a verified Xiahou Dun impact. Only a visible blade prompts collection."""
if __package__:
    from . import live_items as items
    from .live_weapon_policy import may_seek
    from .live_water import charge_keys
    from .pgm import A, LEFT, RIGHT
else:
    import live_items as items
    from live_weapon_policy import may_seek
    from live_water import charge_keys
    from pgm import A, LEFT, RIGHT


BLADE = "0x023E"


def on_floor(s, code):
    return next((d for d in s.get("drops", ()) if d.get("item_id") == code
                 and type(d.get("center_x")) is int and type(d.get("lane_y")) is int), None)


class Chase:
    """Allow two follow-ups between the first bottle and the powder field."""
    def __init__(self):
        self.previous = self.identity = self.at = self.side = None
        self.windup = None
        self.life = self.start = self.saw = None
        self.attempts = 0
        self.over = False

    def decide(self, f, s, p, hero, rider, hp, boss_hp, charge):
        if (p.get("character_id") not in (0, 9)
                or p.get("weapon_id_hint") not in (None, "0x023D") or not may_seek(p)):
            return
        bottle, blade = on_floor(s, items.WATER), on_floor(s, BLADE)
        if blade:
            if self.saw is None:
                self.saw = f
        if self.saw is not None:
            if not blade or f - self.saw > 185:
                return
            if hero["mode"] != 2 or hero["vertical_offset"]:
                return 0, "等关羽落地再拾刀"
            dx = items.distance(p, blade)
            water = (bottle and not items.quantity(p, items.WATER)
                     and p.get("inventory_slot_count", 8) <= 6 and items.distance(p, bottle) < dx)
            target = bottle if water else blade
            # The blade can land beyond the walking limit. Six matched
            # pickups show A is effective from inside that screen edge.
            edge = not water and (target["center_x"] <= 24 or target["center_x"] >= 424)
            key = items.go(p, target["center_x"], target["lane_y"], 22 if edge else 10, 7)
            return key or (A if (f-self.saw) % 7 < 3 else 0), (
                "顺路先拾神龙古水" if water else "对准掉落的青龙偃月刀")
        if self.over:
            return
        identity = p["character_id"], hp, p.get("lives_with_current")
        if self.at is None:
            # Xiahou Dun can start an attack after the first A. The first
            # dash stops issuing keys, but the bottle appears a few frames
            # later. Remember the attempt, then require a real impact.
            if charge and 8 <= f - charge[0] <= 32:
                self.windup = charge, identity
            if not self.windup:
                return
            attempt, owner = self.windup
            if owner != identity or f - attempt[0] > 32 or hero["mode"] == 8:
                self.windup = None
                return
            if not bottle:
                return
            self.identity, self.life = identity, boss_hp
            self.at, self.side = attempt
            self.start = self.previous = f
        elif self.previous != f-1 or self.identity != identity:
            self.over = True
            return
        self.previous = f
        dx = rider["world_x"] - hero["world_x"]
        dy = rider["world_y"] - hero["world_y"]
        age = f - self.at
        follow_through = (self.attempts and 8 <= age <= 17 and rider.get("attack_group") == 6)
        if (f - self.start > 103 or rider["mode"] == 3 and not follow_through or hero["mode"] == 8
                or abs(dy) > 14 or abs(dx) > 196):
            self.over = True
            return
        if self.attempts and age < 10:
            if (dx > 0) != (self.side == RIGHT) and abs(dx) > 22:
                self.over = True
                return
            return charge_keys(self.side)[age // 2], "关羽沿脚线再撞"
        if age > 43:
            self.over = True
            return
        if self.attempts >= 2:
            return 0, "核对青龙偃月刀是否落地"
        # An input is not a hit. A second impact must register on the
        # correct rider before a third charge can be attempted.
        # With the rider backed up against the screen edge a shorter gap
        # (91–94 units) allows an earlier third approach after recovery.
        minimum = (26 if abs(dx) <= 98 else 31) if self.attempts else 24
        if (age < minimum or self.attempts and boss_hp >= self.life
                or hero["mode"] != 2 or hero["vertical_offset"] or not dx):
            return 0, "等夏侯惇硬直和关羽收势"
        self.side = RIGHT if dx > 0 else LEFT
        self.at, self.life = f, boss_hp
        self.attempts += 1
        return self.side, "关羽观察击退方向后再起跑"
