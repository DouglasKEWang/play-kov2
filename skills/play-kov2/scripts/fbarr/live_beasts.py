"""Reactions between Nanjun's two stone lions, before Sun Quan's audience."""
if __package__:
    from .live_corridor import wounded
    from .live_moves import motion_key
    from .live_throw import positioned, standing
    from .pgm import C, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
    from live_corridor import wounded
    from live_moves import motion_key
    from live_throw import positioned, standing
    from pgm import C, DOWN, LEFT, RIGHT, UP
    from reactions import face_left


def dart_guard(s, motion, seat):
    """Check only this seat's feet. The dart travels left, eight pixels per frame."""
    if (type(seat) is not int or not 1 <= seat <= 4
            or any(s.get(k) for k in ("transition", "prompt", "position_suspended", "pause_combat"))):
        return
    p = s.get("players", {}).get(seat)
    hero = motion.get(35+seat, {})
    camera = s.get("camera") or {}
    if (not p or not standing(p, hero)
            or any(type(camera.get(k)) is not int for k in ("x", "y"))):
        return
    for x, y, width, height, palette, flip, shape in s.get("sprites", ()):
        # A flash on contact uses 0x7CFE36. It is too late to block.
        if (width, height, palette, flip, shape) != (48, 6, 7, 0, 0x7CFE20):
            continue
        dx = x+camera["x"]+width//2-hero["world_x"]
        dy = y+camera["y"]+height+17-hero["world_y"]
        if 0 < dx <= 204 and abs(dy) <= 16:
            return RIGHT | C


# Warm-up and extension of the two left-facing outlets between the lions.
# Each entry gives width, height and the lane below the sprite's top edge.
_VENT = {
    0x5B7A00: (32, 55, 61), 0x5B7A72: (32, 62, 61),
    0x5B7AF2: (32, 24, 61), 0x5B7B26: (32, 28, 56),
    0x5B7B62: (32, 33, 57), 0x5B7BA8: (32, 42, 58),
    0x5B7C00: (96, 56, 56), 0x5B7D54: (160, 67, 60),
    0x5B7FF6: (176, 74, 62), 0x5B8328: (208, 73, 59),
}


def vent_origins(s):
    """World coordinates of the two lion mouths, including warm-up sprites."""
    camera = s.get("camera") or {}
    if any(type(camera.get(k)) is not int for k in ("x", "y")):
        return
    for x, y, w, h, palette, flip, shape in s.get("sprites", ()):
        cue = _VENT.get(shape)
        if cue and (w, h) == cue[:2] and (palette, flip) == (4, 1):
            # Flames extend left. Their moving center is not the source.
            yield camera["x"] + x + w - 16, camera["y"] + y + cue[2]


def _in_vent_lane(s, hero):
    return any(0 <= x - hero["world_x"] <= 210 and -26 < hero["world_y"] - y < 56
               for x, y in vent_origins(s))


def facing_pack(s, p, hero, combat, motion):
    """Direction of two or more reachable beasts that the player actually faces."""
    left = face_left(s, p)
    if left is None:
        return
    count = 0
    for k in range(28, 36):
        actor, body = combat.get(k, {}), motion.get(k, {})
        if (actor.get("role") != 69 or not actor.get("hp") or not positioned(body)
                or body["mode"] not in (2, 3, 6)):
            continue
        dx = body["world_x"] - hero["world_x"]
        if (left == (dx < 0) and 4 <= abs(dx) < 260
                and abs(body["world_y"] - hero["world_y"]) <= 45):
            count += 1
    if count >= 2:
        return LEFT if left else RIGHT


class Beasts:
    def __init__(self):
        self.cast = None
        self.ready_at = 0

    def poll(self, f, s, combat, motion):
        previous, self.cast = self.cast, None
        if (s.get("phase_byte") != 3 or s.get("section_signal") != 5 or not wounded(s, combat, motion)):
            return
        hero, p = motion[37], s["players"][2]
        if not standing(p, hero):
            return
        if (combat[37]["hp"] <= 40 and p.get("panel_closed") and not s.get("pause_combat")
                and _in_vent_lane(s, hero)):
            return LEFT | UP, "血赵云斜退避开石狮前的机关"
        nearby = {}
        for k in range(28, 36):
            actor, pos = combat.get(k, {}), motion.get(k, {})
            if actor.get("role") != 69 or not actor.get("hp") or not positioned(pos):
                continue
            dx = pos["world_x"] - hero["world_x"]
            dy = abs(pos["world_y"] - hero["world_y"])
            if pos["mode"] == 1 and abs(dx) < 230 and dy <= 66:
                return LEFT | DOWN, "血赵云向左下避开四兽进场"
            if 8 < abs(dx) <= 259 and dy < 45 and pos["mode"] in (2, 3, 6):
                nearby[k] = dx
        fuel = p.get("gauge_full")
        left = face_left(s, p)
        if len(nearby) < 2 or fuel not in (1, 2, 3, 4, 5) or left is None:
            return
        side = LEFT if 2*sum(dx < 0 for dx in nearby.values()) >= len(nearby) else RIGHT
        front = {k for k, dx in nearby.items() if (dx < 0) == (side == LEFT)}
        if previous and previous[1] == f-1:
            start, _, original, targets, before, hp = previous
            if (side != original or not targets.intersection(front) or (side == LEFT) != left
                    or before != fuel or hp != combat[37]["hp"]):
                return
        elif f >= self.ready_at:
            if (side == LEFT) != left:
                return side, "血赵云先转向近处猛兽"
            start, targets = f, front
            self.ready_at = f + 180
        else:
            return
        pad = motion_key("28B", side, f-start)
        if pad is not None:
            self.cast = start, f, side, targets, fuel, combat[37]["hp"]
            return pad, "血赵云用子龙朱雀应付近身猛兽"
