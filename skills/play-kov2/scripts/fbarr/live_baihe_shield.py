"""Finish a confirmed block against one Baihe shield soldier instead of tapping C twice."""
if __package__:
    from .pgm import B, C, D, LEFT, RIGHT
    from .close_guard import SHIELD_SWING
    from .reactions import face_left
else:
    from pgm import B, C, D, LEFT, RIGHT
    from close_guard import SHIELD_SWING
    from reactions import face_left


def sustain(frame, s, motion, party, bodies, keys, previous):
    if (s.get("chapter") != 2 or s.get("phase_byte") != 2 or not motion
            or any(s.get(k) for k in ("transition", "prompt", "position_suspended", "pause_combat"))
            or any(p.get("open_panel") for p in s.get("players", {}).values())):
        return keys, {}
    pads, pending = list(keys), {}
    for seat, player in party.items():
        body = motion.get(35 + seat, {})
        key = pads[seat - 1]
        if (body.get("mode") not in (2, 3) or body.get("vertical_offset") != 0
                or body.get("world_x") is None or body.get("world_y") is None or key & (B | D)):
            continue
        last = previous.get(seat)
        for slot, role, attacker, shape, left in bodies:
            if (role != 59 or attacker.get("mode") != 3 or attacker.get("vertical_offset") != 0
                    or shape not in SHIELD_SWING or attacker.get("world_x") is None
                    or attacker.get("world_y") is None):
                continue
            dx = attacker["world_x"] - body["world_x"]
            dy = attacker["world_y"] - body["world_y"]
            if (not 64 <= abs(dx) <= 136 or abs(dy) > 14
                    or left != (dx > 0) or face_left(s, player) != (dx < 0)):
                continue
            side = LEFT if dx < 0 else RIGHT
            if key & C and key != (side | C):
                continue
            # The visible wind-up outlasts the standard guard pulse. Only prolong
            # a block that is already down, never start a new one from recovery.
            if last and last[1:] == (frame - 1, slot, side) and frame - last[0] < 35:
                pending[seat] = last[0], frame, slot, side
                pads[seat - 1] = side | C
                break
            if key == (side | C) and shape == 0x4E0387:
                pending[seat] = frame, frame, slot, side
                break
    return tuple(pads), pending
