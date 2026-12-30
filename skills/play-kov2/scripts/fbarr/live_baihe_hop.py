"""Short defensive reactions to an active shield leap and Cao Ren's low jump."""
if __package__:
    from .close_guard import CAO_HOP
    from .live_throw import GOLD
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
else:
    from close_guard import CAO_HOP
    from live_throw import GOLD
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP


_SHIELD_LEAP = {0x4E189B, 0x4E1B1B, 0x4E1D13, 0x4E1EC0, 0x4E236E}


def _field(state):
    return (state.get("chapter") == 2 and state.get("phase_byte") == 2
            and not any(state.get(k) for k in ("prompt", "transition", "pause_combat",
                                                "position_suspended", "exit_hint"))
            and not any(p.get("open_panel") for p in state.get("players", {}).values()))


def _tracked(body):
    return all(type(body.get(k)) is int for k in ("world_x", "world_y", "vertical_offset"))


def crossed_leap(state, combat, motion, party, bodies, responding, keys):
    """Avoid a long recovery while a second shield soldier closes from the back."""
    if (not combat or not motion or not _field(state) or state.get("section_signal") != 3
            or state.get("boss") or state.get("second_boss")):
        return keys
    guards = [motion[i] for i in range(28, 36)
              if combat.get(i, {}).get("role") == 59 and combat[i].get("hp")
              and _tracked(motion.get(i, {}))]
    if len(guards) < 2:
        return keys
    result = list(keys)
    for seat in party:
        body = motion.get(35+seat, {})
        if (seat in responding or keys[seat-1] & (B | C | D)
                or not 0 < (combat.get(35+seat, {}).get("hp") or 0) <= 24
                or body.get("mode") != 2 or not _tracked(body) or body["vertical_offset"]):
            continue
        threats = []
        for _, role, attacker, shape, left in bodies:
            if (role != 59 or shape not in _SHIELD_LEAP or attacker.get("mode") != 3
                    or not _tracked(attacker) or not -90 <= attacker["vertical_offset"] <= -15):
                continue
            dx = attacker["world_x"] - body["world_x"]
            if (35 <= abs(dx) <= 165 and left == (dx > 0)
                    and abs(attacker["world_y"] - body["world_y"]) <= 26
                    and any((g["world_x"] - body["world_x"])*dx < 0
                            and abs(g["world_x"] - body["world_x"]) <= 215 for g in guards)):
                threats.append((abs(dx), dx))
        if threats:
            result[seat-1] = (LEFT if min(threats)[1] < 0 else RIGHT) | C
    return tuple(result)


class LowHop:
    """Cover a blocked retreat when the low jumping cut crosses the screen edge."""
    def __init__(self):
        self.arc = self.seen = None
        self.hidden = None
        self.still = {}
        self.hold = {}
        self.spears = {}

    def _watch(self, f, slot, body, shape):
        y, z = body["world_y"], body["vertical_offset"]
        prev = self.arc
        if (not prev or prev[:3] != (f-1, slot, y) or not -75 <= z < 0
                or abs(z - prev[3]) > 10):
            high, falling, rising = z, 0, 0
        else:
            high = min(prev[4], z)
            falling = prev[5] + 1 if z > prev[3] else 0
            rising = prev[6] + (z < prev[3])
        self.arc = f, slot, y, z, high, falling, rising
        if shape in CAO_HOP:
            self.seen = f, slot, y
        # If the feet have crossed the viewport, require the measured short
        # arc and a real descent. Never infer the marked high dive from this.
        if shape is None and rising >= 2 and -66 <= high <= -47 and falling >= 2 and -52 <= z < 0:
            self.seen = f, slot, y
            self.hidden = f, slot
        return falling

    def poll(self, f, state, combat, motion, keys, protected=()):
        if not combat or not motion or not _field(state):
            return keys
        slot = next((i for i in range(28, 36)
                     if combat.get(i, {}).get("role") == 26 and combat[i].get("hp")), None)
        attacker = motion.get(slot, {})
        if (slot is None or not _tracked(attacker) or attacker.get("mode") != 3
                or not -80 <= attacker["vertical_offset"] <= 0):
            return keys
        shape = next((e.get("shape") for e in (*state.get("enemies", ()), *state.get("edge_attacks", ()))
                      if e.get("slot") == slot-27), None)
        falling = self._watch(f, slot, attacker, shape)
        if (not self.seen or self.seen[1] != slot or not 0 <= f-self.seen[0] <= 45
                or abs(self.seen[2] - attacker["world_y"]) > 12):
            return keys
        result = list(keys)
        for seat, role in ((1, 5), (2, 13)):
            actor = combat.get(35+seat, {})
            hero = motion.get(35+seat, {})
            if (seat in protected or actor.get("role") != role or actor.get("form") != role
                    or not 0 < (actor.get("hp") or 0) <= 20
                    or hero.get("mode") != 2 or not _tracked(hero) or hero["vertical_offset"]
                    or keys[seat-1] & (A | B | C | D)):
                continue
            dx = attacker["world_x"] - hero["world_x"]
            dy = attacker["world_y"] - hero["world_y"]
            if abs(dx) > 245 or abs(dy) > 24:
                continue
            prev = self.still.get(seat)
            unchanged = prev and prev[:3] == (f-1, slot, hero["world_y"])
            wait = prev[3]+1 if unchanged else 0
            self.still[seat] = f, slot, hero["world_y"], wait
            old = self.hold.get(seat)
            if (old and prev and prev[0] == f-1 and old[0] == slot
                    and old[1] <= f < old[2]):
                result[seat-1] = old[3]
            elif (self.hidden and self.hidden[1] == slot and 0 <= f-self.hidden[0] <= 6
                  and wait and abs(dx) >= 70 and (abs(dy) >= 8 or abs(dx) > 160)):
                # Diagonal movement into a wall can cancel the vertical escape.
                result[seat-1] = UP if dy > 0 else DOWN
                self.hold[seat] = slot, f, f+4, result[seat-1]
            elif wait >= 4 and falling >= 2 and attacker["vertical_offset"] >= -24 and abs(dx) >= 5:
                # The first grounded pose is the wind-up, not the landing.
                result[seat-1] = (LEFT if dx < 0 else RIGHT) | C
                self.hold[seat] = slot, f, f+35, result[seat-1]
        return tuple(result)

    def follow(self, f, state, combat, motion, keys, protected, wait):
        """Keep a guarded pair free to block the next thrust after the flood."""
        if (not combat or not motion or not _field(state)
                or state.get("section_signal") not in (5, 6)
                or (state.get("dam") or {}).get("stage") != 3):
            return keys
        slot = next((n for n in range(28, 36)
                     if combat.get(n, {}).get("role") == 26 and combat[n].get("hp")), None)
        body = motion.get(slot, {})
        if slot is None or not _tracked(body):
            return keys
        # A leaping spearman can cross the bottom edge with no visible sprite.
        # Require successive positions on the same lane, moving towards us.
        if not hasattr(self, "spears"):  # older controller snapshots
            self.spears = {}
        leaps = []
        for n in range(28, 36):
            tip = motion.get(n, {})
            if (combat.get(n, {}).get("role") != 50 or not combat[n].get("hp")
                    or not _tracked(tip) or tip.get("mode") != 3
                    or not -84 <= tip["vertical_offset"] <= -14):
                continue
            x, y = tip["world_x"], tip["world_y"]
            prev = self.spears.get(n)
            self.spears[n] = f, x, y
            if prev and prev[0] == f-1 and prev[2] == y and 0 < abs(x-prev[1]) <= 10:
                leaps.append((x, y, x-prev[1]))
        result = list(keys)
        for seat, role in ((1, 5), (2, 13)):
            hero, actor = motion.get(35+seat, {}), combat.get(35+seat, {})
            key = keys[seat-1]
            if (seat in protected or actor.get("role") != role or actor.get("form") != role
                    or not 0 < (actor.get("hp") or 0) <= 8 or hero.get("mode") != 2
                    or not _tracked(hero) or hero["vertical_offset"]):
                continue
            dx = body["world_x"] - hero["world_x"]
            dy = abs(body["world_y"] - hero["world_y"])
            if key == A:
                # After a block, an off-line jab locks the pad before the sweep.
                old = self.hold.get(seat)
                if (old and old[0] == slot and old[3] & C and 0 < f-old[1] <= 56
                        and body.get("mode") == 2 and not body["vertical_offset"]
                        and abs(dx) <= 46 and 7 <= dy <= 16):
                    result[seat-1] = 0
                continue
            if key not in (0, UP, DOWN):
                continue
            # A teammate who has just landed has no stationary history yet.
            partner = self.hold.get(3-seat)
            block = (LEFT if dx < 0 else RIGHT) | C
            if (body.get("mode") == 3 and -24 <= body["vertical_offset"] <= 0
                    and 6 <= abs(dx) <= 45 and dy <= 12 and partner and partner[0] == slot
                    and 0 <= f-partner[1] <= 11 and partner[3] == keys[2-seat] == block):
                result[seat-1] = block
                continue
            for x, y, speed in leaps:
                gap = x - hero["world_x"]
                if (65 <= abs(gap) <= 212 and gap*speed < 0 and abs(y-hero["world_y"]) <= 18):
                    result[seat-1] = (LEFT if gap < 0 else RIGHT) | C
                    # A gold bead thrown right after impact prevents the next block.
                    wait[seat, GOLD] = max(f+32, wait.get((seat, GOLD), 0))
                    break
        return tuple(result)


def finishing_line(s, combat, motion, seat, enemy):
    """Both fighters are one hit from falling. Aim skill A instead of mashing A."""
    if (not _field(s) or s.get("section_signal") != 6 or not enemy.get("is_boss")
            or not all(0 < (combat.get(i, {}).get("hp") or 0) <= 24 for i in (36, 37))):
        return None
    n = 27 + enemy["slot"]
    actor = combat.get(n, {})
    body, hero = motion.get(n, {}), motion.get(35+seat, {})
    if (actor.get("role") != 26 or not 1 < (actor.get("hp") or 0) <= 9
            or not _tracked(body) or not _tracked(hero) or body.get("mode") not in (2, 3, 8)):
        return None
    dx = body["world_x"] - hero["world_x"]
    if abs(dx) > (105 if seat == 1 else 142) or abs(body["world_y"] - hero["world_y"]) > 22:
        return None
    if hero.get("mode") != 2 or hero["vertical_offset"] or body["vertical_offset"] < -38:
        return 0
    return LEFT if dx < 0 else RIGHT
