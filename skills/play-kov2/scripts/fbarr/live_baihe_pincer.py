"""Avoid turning from one active threat into another at the Baihe gate."""
if __package__:
    from .pgm import A, B, D, DOWN, UP
    from .reactions import face_left
else:
    from pgm import A, B, D, DOWN, UP
    from reactions import face_left


def pincer(s, combat, motion, party, bodies, keys):
    """Slip off a spearman's line when Cao Ren is directly opposite."""
    if (s.get("chapter") != 2 or s.get("phase_byte") != 2 or not motion
            or s.get("pause_combat") or s.get("transition") or s.get("prompt")):
        return keys
    slot = next((i for i in range(28, 36) if combat.get(i, {}).get("role") == 26
                 and combat[i].get("hp")), None)
    boss = motion.get(slot, {})
    if (boss.get("mode") not in (2, 3) or boss.get("vertical_offset") != 0
            or boss.get("world_x") is None or boss.get("world_y") is None):
        return keys
    pads = list(keys)
    for seat, player in party.items():
        actor = motion.get(35 + seat, {})
        if (pads[seat - 1] & (A | B | D) or actor.get("mode") != 2
                or actor.get("vertical_offset") != 0 or actor.get("world_x") is None
                or actor.get("world_y") is None or not 0 < (combat.get(35 + seat, {}).get("hp") or 0) <= 24):
            continue
        x, y = actor["world_x"], actor["world_y"]
        bx, by = boss["world_x"] - x, boss["world_y"] - y
        if not 0 < abs(bx) <= 175 or abs(by) > 18 or face_left(s, player) != (bx < 0):
            continue
        for _, role, body, shape, left in bodies:
            if (role != 58 or shape not in (0x4D2C12, 0x4D2DDE) or body.get("mode") != 3
                    or body.get("vertical_offset") != 0):
                continue
            if body.get("world_x") is None or body.get("world_y") is None:
                continue
            dx, dy = body["world_x"] - x, body["world_y"] - y
            # No safe turn if already in melee range. Both attacks must be on one side of the lane.
            if (dx * bx < 0 and left == (dx > 0) and 60 <= abs(dx) <= 150
                    and 14 <= abs(dy) <= 24 and by * dy >= 0):
                pads[seat - 1] = DOWN if dy < 0 else UP
                break
    return tuple(pads)
