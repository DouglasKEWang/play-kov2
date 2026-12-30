"""Baihe, China 204. Step out of the long grounded thrust behind a pressured duo."""
if __package__:
    from .pgm import B, D, UP, DOWN
else:
    from pgm import B, D, UP, DOWN


def rear(s, combat, motion, party, bodies, guarded, keys):
    if (s.get("chapter") != 2 or s.get("phase_byte") != 2 or not motion
            or any(s.get(k) for k in ("prompt", "transition", "pause_combat", "exit_hint",
                                     "position_suspended"))):
        return keys
    boss = next((motion.get(n, {}) for n in range(28, 36)
                 if combat.get(n, {}).get("role") == 26 and combat[n].get("hp")), {})
    if boss.get("world_x") is None or boss.get("world_y") is None:
        return keys
    pads = list(keys)
    for seat in party:
        actor = motion.get(35 + seat, {})
        hp = combat.get(35 + seat, {}).get("hp") or 0
        if (seat in guarded or not 0 < hp <= 36 or pads[seat - 1] & (B | D)
                or actor.get("mode") != 2 or actor.get("vertical_offset") != 0
                or actor.get("world_x") is None or actor.get("world_y") is None):
            continue
        ahead = boss["world_x"] - actor["world_x"]
        for _, role, foe, shape, left in bodies:
            if (role != 50 or shape not in (0x47DD08, 0x47DFBE, 0x47E27E)
                    or foe.get("mode") != 3 or foe.get("vertical_offset") != 0
                    or foe.get("world_x") is None or foe.get("world_y") is None):
                continue
            dx = foe["world_x"] - actor["world_x"]
            dy = foe["world_y"] - actor["world_y"]
            # Keep adjacent melee to the normal defense. Watch a reaching
            # thrust from the side opposite Cao Ren without turning into it.
            if (100 <= abs(dx) <= 210 and abs(dy) <= 23 and dx * ahead < 0
                    and left == (dx > 0)):
                pads[seat - 1] = DOWN if dy < 0 else UP
                break
    return tuple(pads)
