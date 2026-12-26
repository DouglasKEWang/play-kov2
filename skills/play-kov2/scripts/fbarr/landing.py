"""Same-frame overhead threats. Marks are matched in world space, per enemy slot."""
from dataclasses import dataclass

if __package__:
    from .pgm import UP, DOWN
else:
    from pgm import UP, DOWN


# Only these unmarked poses have additional evidence. An arbitrary jump or
# a red effect by itself is never treated as a dive.
ZHANG_TAKEOFF = (0x2FC193, 0x2FC5AA, 0x2FC9CF, 0x2FCD00)
GAN_TAKEOFF = (0x32FD79, 0x340CF4, 0x3302D7, 0x33073B)


def _mark(s, motion):
    # Left edge of the 32px marker = target world X, not its sprite centre.
    camera = s.get("camera") or {}
    if not all(type(camera.get(k)) is int and type(motion.get("world_" + k)) is int
               for k in ("x", "y")):
        return False
    return any((w, h, palette, shape) == (32, 19, 5, 0x5E384F)
               and abs(x + camera["x"] - motion["world_x"]) <= 2
               and abs(y + camera["y"] + 16 - motion["world_y"]) <= 2
               for x, y, w, h, palette, _, shape in s.get("sprites", ()))


@dataclass(frozen=True)
class Landing:
    role: int
    mode: int
    x: int
    y: int
    until: int


@dataclass
class _Sidestep:
    target: Landing
    role: int
    y: int
    key: int
    still: int = 0
    turned: bool = False


class AirGuard:
    """Track each lock through a blinking marker. Target the threatened area only."""

    def __init__(self):
        self.locks = {}
        self.takeoff = {}
        self.charges = {}
        self.steps = {}
        self.reasons = {}
        self.frame = self.room = None

    @property
    def active(self):
        return bool(self.locks)

    def _observe(self, f, s, combat, motion):
        boss = s.get("boss") or {}
        shapes = {e.get("slot"): e.get("shape") for e in
                  (*s.get("enemies", ()), *s.get("edge_attacks", ()))}
        for j in range(28, 36):
            actor, body = combat.get(j, {}), motion.get(j, {})
            role, mode = actor.get("role"), body.get("mode")
            z = body.get("vertical_offset")
            if (not actor.get("hp") or type(role) is not int or mode not in (1, 3)
                    or type(z) is not int or z > 0
                    or (role == 26 and boss.get("name") == "曹仁" and boss.get("slot") not in (None, j-27))
                    or any(type(body.get(k)) is not int for k in ("world_x", "world_y"))):
                self.locks.pop(j, None)
                self.takeoff.pop(j, None)
                continue
            previous = self.locks.get(j)
            if previous and ((role, mode) != (previous.role, previous.mode) or f >= previous.until):
                del self.locks[j]
            if j in self.takeoff:
                start, source = self.takeoff[j]
                if source != role or f-start >= (95 if source == 32 else 42):
                    del self.takeoff[j]
            # No chapter, name or fixed slot is required to recognise a red lock.
            if z <= (-145 if role == 26 else -80) and _mark(s, body):
                x, y = body["world_x"], body["world_y"]
                lock = self.locks.get(j)
                if not lock or (x, y) != (lock.x, lock.y):
                    self.locks[j] = Landing(role, mode, x, y, f + (29 if mode == 1 else 47))
                self.takeoff.pop(j, None)
            elif j not in self.locks and mode == 3:
                shape = shapes.get(j-27)
                if ((role == 32 and (shape in ZHANG_TAKEOFF or z <= -140))
                        or (role == 35 and z < 0 and shape in GAN_TAKEOFF)):
                    self.takeoff.setdefault(j, (f, role))

    def _sidestep(self, seat, hero, lock, key, previous):
        # The top of the walkable area varies by arena. Count only consecutive
        # grounded attempts near the mark. Attack recovery is not a wall.
        if hero["mode"] != 2:
            return key
        y = hero["world_y"]
        step = _Sidestep(lock, hero["role"], y, key)
        if previous and previous.target is lock and previous.role == step.role:
            if previous.turned:
                # Keep the chosen exit through marker flicker and input delay.
                step.key, step.turned = previous.key, True
            elif previous.y == y and previous.key == key and abs(y-lock.y) <= 6:
                step.still = previous.still + 1
                if step.still >= 4:
                    step.key, step.turned = (DOWN if key == UP else UP), True
        self.steps[seat] = step
        return step.key

    def _response(self, f, hero, motion, seat, previous):
        x, y = hero["world_x"], hero["world_y"]
        # With simultaneous locks, move away from the nearest threatened lane.
        for lock in sorted(self.locks.values(), key=lambda q: (abs(y-q.y), abs(x-q.x), q.until)):
            cao = lock.role == 26
            radius = (68 if lock.mode == 1 else 112) if cao else 62
            if abs(x-lock.x) > radius or abs(y-lock.y) > (26 if cao else 28):
                continue
            if cao:
                # Upper edge of the dam can trap a player near the right gate.
                key = DOWN if lock.y <= (210 if lock.mode == 1 else 192) else UP
            else:
                key = UP if (y < lock.y or y == lock.y and hero.get("lane_y", y) > 165) else DOWN
            key = self._sidestep(seat, hero, lock, key, previous)
            label = {26: "曹仁", 32: "张郃", 35: "甘宁"}.get(lock.role, "敌人")
            return key, label + "红标，避开落点"
        for j, (start, role) in self.takeoff.items():
            body = motion[j]
            dx, dy = body["world_x"]-x, body["world_y"]-y
            if role == 35 and abs(dx) <= 176 and abs(dy) <= 24:
                key = UP if dy > 0 or dy == 0 and hero.get("lane_y", y) > 165 else DOWN
                return key, "甘宁起跳，错开刀线"
            # Hit-stop can delay the mark. Do not begin a long attack
            # while the same enemy is still overhead.
            if (role == 32 and (f-start < 34 or body["vertical_offset"] <= -105)
                    and (body["vertical_offset"] <= -140 or abs(dx) <= 320 and abs(dy) <= 42)):
                return 0, "张郃准备下砸，暂缓长招"

    def poll(self, frame, state, combat, motion):
        self.reasons.clear()
        room = state.get("chapter"), state.get("chapter_signal"), state.get("phase_byte")
        previous, self.steps = self.steps, {}
        paused = any(state.get(k) for k in ("prompt", "transition", "pause_combat", "position_suspended"))
        if paused or self.frame != frame-1 or room != self.room:
            self.locks.clear()
            self.takeoff.clear()
            self.charges.clear()
        self.frame, self.room = frame, room
        if paused:
            return {}
        self._observe(frame, state, combat, motion)
        prior, self.charges = self.charges, {}
        if not self.locks and not self.takeoff:
            return {}
        # A warning to stop attacking is not permission to stand in a
        # second enemy's charge. Require a visible, advancing Meng Huo.
        for e in state.get("enemies", ()):
            n = e.get("slot")
            if type(n) is not int or not 1 <= n <= 8:
                continue
            k = 27+n
            actor, body = combat.get(k, {}), motion.get(k, {})
            if (actor.get("role") == actor.get("form") == 41 and actor.get("hp")
                    and body.get("mode") == 3 and body.get("vertical_offset") == 0
                    and all(type(body.get(v)) is int for v in ("world_x", "world_y"))):
                self.charges[k] = body["world_x"]
        keys = {}
        for seat, p in state.get("players", {}).items():
            if type(seat) is not int or not 1 <= seat <= 4:
                continue
            actor, hero = combat.get(35+seat, {}), motion.get(35+seat, {})
            if (not actor.get("hp") or actor.get("role") != actor.get("form")
                    or not p.get("position_valid") or p.get("open_panel") or p.get("form_hint")
                    or hero.get("mode") not in (2, 3) or hero.get("vertical_offset") != 0
                    or hero.get("world_x") is None or hero.get("world_y") is None):
                continue
            reply = self._response(frame, {**p, **hero, "role": actor.get("role")}, motion,
                                   seat, previous.get(seat))
            if reply and not reply[0] and hero["mode"] == 2:
                for k, x in self.charges.items():
                    dx, dy = x-hero["world_x"], motion[k]["world_y"]-hero["world_y"]
                    speed = x-prior.get(k, x)
                    if abs(dx) < 220 and abs(dy) <= 42 and dx*speed < 0 and 2 <= abs(speed) <= 16:
                        key = UP if dy > 0 or dy == 0 and p.get("lane_y", 0) >= 176 else DOWN
                        reply = key, "等待落点时避开孟获冲锋"
                        break
            if reply:
                keys[seat], self.reasons[seat] = reply
        return keys
