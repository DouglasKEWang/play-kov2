"""Nanjun's right gate. Keep the item wheel closed while both flanks move in."""
if __package__:
    from .live_throw import positioned, standing
    from .reactions import ready
else:
    from live_throw import positioned, standing
    from reactions import ready


def survivor(s, combat, motion):
    p = s.get("players", {}).get(2)
    hero = combat.get(37, {})
    return (s.get("chapter") == 5 and s.get("chapter_signal") == 7 and s.get("phase_byte") == 6
            and set(s.get("players", {})) == {2} and ready(p) and standing(p, motion.get(37, {}))
            and p.get("character_id") == 11 and p.get("lives_with_current") == 1
            and p.get("weapon_id_hint") == "0x0243" and hero.get("role") == hero.get("form") == 13
            and (hero.get("hp") or 0) > 0 and not any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
            and not any(s.get(k) for k in ("prompt", "transition", "pause_combat",
                                            "position_suspended", "exit_hint", "chests")))


def flanked(s, combat, motion, *, attacking=False):
    if (s.get("section_signal") != 3 or s.get("boss") or s.get("second_boss")
            or not survivor(s, combat, motion)):
        return False
    hero = motion[37]
    left = right = close = False
    for k in range(28, 36):
        who, pos = combat.get(k, {}), motion.get(k, {})
        if (who.get("role") not in (58, 60) or not who.get("hp") or not positioned(pos)
                or pos["mode"] not in (1, 2, 3)):
            continue
        dx = pos["world_x"] - hero["world_x"]
        gap = abs(pos["world_y"] - hero["world_y"])
        if abs(dx) <= 290 and gap <= 48:
            left |= dx < 0
            right |= dx > 0
            close |= pos["mode"] == 3 and gap <= 24 and abs(pos["vertical_offset"]) < 18
    return left and right and (not attacking or close)
