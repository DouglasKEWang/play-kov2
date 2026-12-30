"""Reaction windows for the N Xinye alley, ordinary Kongming and blood Zhao Yun."""
if __package__:
    from .pgm import UP, DOWN, LEFT, RIGHT, C
    from .reactions import face_left
else:
    from pgm import UP, DOWN, LEFT, RIGHT, C
    from reactions import face_left


def available(s, phase):
    return (s.get("chapter") == 2 and s.get("phase_byte") == phase
            and not any(s.get(k) for k in ("prompt", "transition", "boss", "second_boss",
                                             "pause_combat", "position_suspended", "exit_hint"))
            and not any(p.get("open_panel") for p in s.get("players", {}).values()))


# The falling object and its matching ground shadow, not a permanent map trap.
BOMBS = {0x4F2F0A, 0x4F2F34, 0x4F2F5E, 0x4F2F8A}
SHADOWS = {0x4F4CFD, 0x4F4D15, 0x4F4D2D, 0x4F4D47}


def avoid_bomb(s, party, motion, avoid, busy, reasons):
    camera = s.get("camera") or {}
    if (not available(s, 0) or camera.get("x") is None or camera.get("y") is None
            # At the armory exit an early lateral rush can scroll loot away.
            or s.get("section_signal") != 1):
        return
    rows = s.get("sprites", ())
    falling = [(x, y) for x, y, w, h, pal, _, shape in rows
               if w == 32 and h in (19, 20) and pal == 26 and shape in BOMBS]
    if not falling:
        return
    for x, y, w, h, pal, _, shape in rows:
        if not (w == 32 and h in (10, 11) and pal == 8 and shape in SHADOWS
                and any(x == u and 0 <= y - v <= 82 for u, v in falling)):
            continue
        for seat, p in party.items():
            hero = motion.get(35 + seat, {})
            if (seat in avoid or seat in busy or hero.get("mode") != 2
                    or hero.get("vertical_offset") != 0 or p.get("lane_y") is None
                    or hero.get("world_x") is None or hero.get("world_y") is None):
                continue
            dx = x + w // 2 + camera["x"] - hero["world_x"]
            dy = y + camera["y"] - hero["world_y"]
            if -15 <= dx <= 77 and abs(dy) <= 32:
                lane = p["lane_y"]
                avoid[seat] = RIGHT | (UP if lane >= 188 or lane > 123 and dy >= 0 else DOWN)
                reasons[seat] = "新野投物落地，错线离开爆炸范围"


def turn_for_sweep(f, s, party, pulses, pads):
    """Turn once before C when the archer starts a long sweep from behind."""
    if not available(s, 5) or s.get("section_signal") != 2:
        return pads
    result = list(pads)
    for seat, p in party.items():
        pulse = pulses.get(seat)
        if not pulse or pulse[0] != f:
            continue
        _, source, key, _ = pulse
        if (source.kind != "弓兵横扫" or key != pads[seat-1]
                or key not in (LEFT | C, RIGHT | C)
                or p.get("center_x") is None or p.get("lane_y") is None):
            continue
        gap = source.distance(p)
        # Only the first pose leaves room to turn. Keep close blocks and
        # every later frame of the defense controller's original pulse.
        if (gap is None or not 96 <= gap <= source.warning
                or face_left(s, p) != source.leftward):
            continue
        if any(shape == 0x4EAAD2 and x + w//2 == source.front
               and bool(flip & 1) == source.leftward
               for x, _, w, _, _, flip, shape in s.get("sprites", ())):
            result[seat-1] = key & ~C
    return tuple(result)
