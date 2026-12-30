"""First fight against Xiahou Dun, ordinary Kongming and blood Zhao Yun."""
if __package__:
    from . import live_items as items
    from .pgm import UP, DOWN, LEFT, RIGHT
    from .live_water import charge_keys
else:
    import live_items as items
    from pgm import UP, DOWN, LEFT, RIGHT
    from live_water import charge_keys


def fire_lane(seat):
    """Use the powder cross as an anchor, independent of the scrolling camera."""
    xs, ys = zip(*items.FIRE_POINTS)
    x, y = (min(xs) + max(xs)) // 2, (min(ys) + max(ys)) // 2
    lane = (max(ys) - min(ys)) // 4
    return (x + lane, y - lane) if seat == 1 else (x - lane, y + lane)


class XiahouPair:
    """Keep a live landing clear. Spare the target during a feasible fire setup."""

    def __init__(self):
        self.began = None
        self.retried = False
        self.previous_x = None
        self.travel = 0
        self.entry_airborne = False
        self.entry_lanes = {}

    @staticmethod
    def away(y, dy):
        return UP if y >= 190 or (y > 124 and dy <= 0) else DOWN

    def arrival(self, state, party, avoid, motion):
        """Some entrances land before the normal bottle approach starts."""
        body = motion.get(28, {})
        if (state.get("section_signal") != 1 or state.get("second_boss") or body.get("mode") != 1
                or any(type(body.get(k)) is not int for k in ("world_x", "world_y", "vertical_offset"))):
            self.entry_airborne = False
            self.entry_lanes.clear()
            return
        # A ground-level entrance or a small hop need not disrupt an active
        # pickup. Commit only after seeing the high jump and keep its landing clear.
        self.entry_airborne |= body["vertical_offset"] < -36
        if not self.entry_airborne or any(d.get("item_id") == items.FIRE for d in state.get("drops", ())):
            self.entry_lanes.clear()
            return
        for seat, p in party.items():
            hero = motion.get(35 + seat, {})
            if (seat in avoid or hero.get("mode") != 2 or hero.get("vertical_offset") != 0
                    or p.get("lane_y") is None or hero.get("world_x") is None or hero.get("world_y") is None
                    or abs(hero["world_x"] - body["world_x"]) > 110):
                continue
            dy = hero["world_y"] - body["world_y"]
            if abs(dy) <= 28:
                self.entry_lanes.setdefault(seat, self.away(p["lane_y"], dy))
            if seat in self.entry_lanes:
                avoid[seat] = self.entry_lanes[seat] if abs(dy) < 42 else 0

    def follow(self, state, seat, combat, motion, water):
        """The entrance may have already ended. Try a single charge on hitstun."""
        if (seat != 2 or self.retried or water.sighted is not None or water.charge
                or state.get("section_signal") != 2 or state.get("fire_sites")
                or (state.get("boss") or {}).get("name") != "夏侯惇"
                or state.get("second_boss") or combat.get(28, {}).get("role") != 29
                or (combat[28].get("hp") or 0) * 2 <= (state["boss"].get("hp_width") or 0)):
            return None
        pair = state.get("players", {})
        if (not all("item_candidates" in pair.get(i, {}) for i in (1, 2))
                or not items.capacity(pair[2], items.WATER)
                or any(items.quantity(pair[i], items.WATER) for i in (1, 2))
                or any(d.get("item_id") == items.WATER for d in state.get("drops", ()))):
            return None
        hero, boss = motion.get(37, {}), motion.get(28, {})
        if (hero.get("mode") != 2 or hero.get("vertical_offset") != 0
                or boss.get("mode") != 8 or type(boss.get("vertical_offset")) is not int
                or abs(boss["vertical_offset"]) > 42
                or any(type(o.get(k)) is not int for o in (hero, boss) for k in ("world_x", "world_y"))
                or abs(boss["world_y"] - hero["world_y"]) > 12):
            return None
        dx = boss["world_x"] - hero["world_x"]
        if 40 <= abs(dx) <= 156:
            self.retried = True
            return charge_keys(RIGHT if dx > 0 else LEFT)
        return None

    def evade(self, group, party, avoid, motion):
        body = motion.get(28, {})
        x = body.get("world_x")
        if group != 5 or x is None or self.previous_x is None:
            self.travel = 0
        elif x != self.previous_x:
            self.travel = x - self.previous_x
        self.previous_x = x
        if (group != 5 or (body.get("vertical_offset") or 0) >= 0 or
                body.get("world_x") is None or body.get("world_y") is None):
            return
        # The group can outlast the first guard hold. Don't walk back into the
        # landing lane while his attack is still airborne. Never replace a guard.
        for seat, p in party.items():
            hero = motion.get(35 + seat, {})
            if (seat in avoid or hero.get("mode") != 2 or p.get("lane_y") is None
                    or hero.get("world_x") is None or hero.get("world_y") is None
                    or abs(body["world_x"] - hero["world_x"]) > 145):
                continue
            # Do not retreat from a rider already travelling away. Keep the
            # close-range exception until the body and weapon have cleared.
            dx = hero["world_x"] - body["world_x"]
            if abs(dx) > 48 and dx * self.travel < 0:
                continue
            dy = hero["world_y"] - body["world_y"]
            if abs(dy) <= 36:
                avoid[seat] = self.away(p["lane_y"], dy)

    def lure(self, frame, state, seat, combat, motion, powder):
        body = combat.get(28, {})
        if (not items.fire_room(state) or body.get("role") != 29
                or not items.below_half(state["boss"], body)
                or body["hp"] * 8 > state["boss"]["hp_width"] * 3
                or len(powder.lit) >= 3):
            return None
        # An established throw sequence already has the pair in position.
        # Starting a new lure mid-sequence can maroon a thrower under the rider.
        if self.began is None and powder.lit:
            return None
        players = state["players"]
        if any("item_candidates" not in players.get(i, {}) for i in (1, 2)):
            return None
        bombs = sum(items.quantity(players[i], items.FIRE) for i in (1, 2))
        # Count a throw in flight only until its normal miss/retry deadline.
        pending = {p for p, t in powder.thrown.items() if 0 <= frame - t < 80}
        if bombs < len(items.FIRE_POINTS) - len(powder.lit | pending):
            return None
        actor = motion.get(35 + seat, {})
        if actor.get("world_x") is None or actor.get("world_y") is None:
            return None
        if self.began is None:
            self.began = frame
        if not 0 <= frame - self.began < 600:
            return None
        point = {"center_x": actor["world_x"], "lane_y": actor["world_y"]}
        return items.go(point, *fire_lane(seat), 12, 7), "错线引夏侯惇回火药区"
