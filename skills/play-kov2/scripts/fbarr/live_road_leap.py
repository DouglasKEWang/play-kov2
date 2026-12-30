"""React to a visible rising swordsman, before closing to normal melee reach."""
if __package__:
    from .live_throw import GOLD, WATER, bag
    from .pgm import B, C, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left, ready
else:
    from live_throw import GOLD, WATER, bag
    from pgm import B, C, DOWN, LEFT, RIGHT, UP
    from reactions import face_left, ready


RISING_CUT = (0x49DA13, 0x49DD1D, 0x4A1FBA, 0x4A21BC, 0x4A2771)
RAMP_SLASH = (0x50823C, 0x5087B2)
APPROACH_SLASH = RAMP_SLASH + (0x5084F2,)
DECK_SLASH = APPROACH_SLASH + (0x5042E9, 0x509A3A)
ARCHER_SWEEP = (0x4EA90E, 0x4EAAD2, 0x4EAC68)


def evade_dive(s, combat, motion, seat, *, stranded=False, frame=None, escape=None):
    """Leave the dive lane or face a grounded strike on the ramp and deck."""
    phase = s.get("phase_byte")
    # A lone swordsman can block the water soldiers' horizontal cuts even
    # before the ramp. At critical health preserve the original dive evasion.
    # With no meter and too little health for A+B, a long block on
    # the inner deck can leave the scholar open to a second polearm.
    hp = combat.get(36, {}).get("hp") or 0
    vault = (seat == 1 and phase == 10 and s.get("section_signal") == 3 and 0 < hp <= 8
             and s.get("players", {}).get(1, {}).get("gauge_full") == 0)
    bank = (seat == 1 and (hp > 20 or vault)
            and (phase in (0, 1, 2) or phase == 10 and not any(
                combat.get(k, {}).get("role") == 35 and combat[k].get("hp") for k in range(28, 36))))
    hazard = seat == 1 and phase == 7 and s.get("section_signal") == 2 and 0 < hp <= 24
    reserve = seat == 2 and phase == 10 and not stranded
    deck = ((reserve or stranded) and seat == 2 and phase in (7, 10)
            and not any(combat.get(k, {}).get("role") == 35 and combat[k].get("hp") for k in range(28, 36)))
    if (s.get("chapter") != 4 or not (bank or deck or hazard or phase in (1, 2, 4))
            or seat not in (1, 2) or set(s.get("players", {})) != {seat}
            or any(combat.get(k, {}).get("hp") for k in range(36, 40) if k != 35+seat)
            or any(s.get(k) for k in ("boss", "second_boss", "transition", "prompt", "chests",
                                       "pause_combat", "position_suspended", "exit_hint"))):
        return
    p = s["players"][seat]
    actor, hero = combat.get(35+seat, {}), motion.get(35+seat, {})
    who, role, weapon = (5, 5, "0x0248") if seat == 1 else (11, 13, "0x0243")
    # With no refill, an isolated spear can lose the rest of his life in
    # two cuts and a dive. Block the first cut before moving back on screen.
    approach = bank or (seat == 2 and phase in (1, 2, 4) and 20 < (actor.get("hp") or 0) <= 40
                        and (stock := bag(p)) is not None and not stock.get(WATER))
    if (not ready(p) or not p.get("panel_closed") or p.get("lives_with_current") != 1
            or p.get("character_id") != who or p.get("weapon_id_hint") != weapon
            or p.get("gauge_full") not in range(6 if deck else 3)
            or actor.get("role") != role or actor.get("form") != role
            or not 0 < (actor.get("hp") or 0) <= (88 if bank else 40 if reserve or approach else 36 if deck or hazard else 20)
            or hero.get("mode") != 2 or hero.get("vertical_offset") != 0
            or type(hero.get("world_x")) is not int or type(hero.get("world_y")) is not int):
        return
    if hazard:
        # The two consecutive ground flashes give us time to release the
        # direction before jumping. Holding forward jumps into the next one.
        x, y = p.get("center_x"), p.get("lane_y")
        if (p["gauge_full"] or not s.get("sprites") or type(x) is not int or type(y) is not int
                or face_left(s, p) is not False or any(
                    combat.get(k, {}).get("hp") and motion.get(k, {}).get("mode") != 8
                    for k in range(28, 36))):
            return
        for u, v, w, h, palette, _, shape in s.get("sprites", ()):
            if (palette == 7 and w == 144 and (shape, h) in ((0x7878D1, 77), (0x787B8A, 76))
                    and 28 <= u+w//2-x <= 112 and abs(v+h-y) <= 22):
                return B if shape == 0x787B8A else 0
        return
    # Even a healthy spear on arrival may reach the last stretch with
    # less than one hit to spare. Confirm there is no refill in the bag.
    critical = (reserve and actor["hp"] <= 10 and not p.get("open_panel")
                and (stock := bag(p)) is not None and not stock.get(WATER))
    if reserve and not critical:
        stock = bag(p) or {}
        if p.get("open_panel") or p["gauge_full"] < 3 or stock.get(WATER) != 1 or not stock.get(GOLD):
            return
        # Keep the meter and bottle for Gan Ning. A neutral jump beats a
        # lone incoming dive without giving up ground to collect a drop.
        nearby = [k for k in range(28, 36) if combat.get(k, {}).get("hp")
                  and (type(motion.get(k, {}).get("world_x")) is not int
                       or abs(motion[k]["world_x"] - hero["world_x"]) <= 360)]
        if len(nearby) != 1:
            return
    # On the outer deck keep the group intercept. Only step out of a
    # long dive on the inner deck when still low after any healing.
    dodge = not deck or (phase == 10 and actor["hp"] <= 20 and p["gauge_full"] <= 2)
    slashes = DECK_SLASH if deck else RAMP_SLASH
    near, ground = [], []
    for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
        slot = e.get("slot")
        if type(slot) is not int or not 1 <= slot <= 8:
            continue
        foe, body = combat.get(slot+27, {}), motion.get(slot+27, {})
        # Guard the bowman's close sweep before starting a long spear input.
        # A ranged arrow has a different windup and keeps its own reaction.
        sweep = (deck and phase == 7 and foe.get("role") == 60 and e.get("shape") in ARCHER_SWEEP)
        if ((foe.get("role") != 63 and not sweep) or not foe.get("hp") or body.get("mode") != 3
                or type(body.get("world_x")) is not int or type(body.get("world_y")) is not int):
            continue
        dx = body["world_x"] - hero["world_x"]
        dy = body["world_y"] - hero["world_y"]
        z = body.get("vertical_offset")
        if vault:
            if (not e.get("is_boss") and e.get("shape") == 0x50823C and z == 0
                    and 100 <= abs(dx) <= 160 and abs(dy) <= 20 and s.get("sprites")
                    and face_left(s, e) == (dx > 0) and face_left(s, p) == (dx < 0)):
                return B
            continue
        # A water soldier can begin the dive on the ground. Step off his
        # line early, but let a simultaneous, closer slash keep its guard.
        if (bank and phase == 10 and not e.get("is_boss") and abs(dx) <= 240 and abs(dy) <= 32
                and ((e.get("shape") == 0x504783 and z == 0 and s.get("sprites")
                      and face_left(s, e) == (dx > 0))
                     or (e.get("shape") in (0x508D5E, 0x509296) and z in range(-84, 0)))):
            near.append((abs(dx), dy, slot))
            continue
        if sweep or approach:
            if (z == 0 and (sweep or e.get("shape") in APPROACH_SLASH)
                    and (14 if sweep else 12) <= abs(dx) <= (145 if sweep else 190) and abs(dy) <= (23 if sweep else 20)
                    and not e.get("is_boss") and s.get("sprites") and face_left(s, e) == (dx > 0)):
                ground.append((abs(dx), LEFT if dx < 0 else RIGHT))
            continue
        if reserve and not critical:
            if (slot+27 == nearby[0] and not e.get("is_boss") and e.get("shape") == 0x508D5E
                    and z in range(-64, 0) and 140 <= abs(dx) <= 275 and abs(dy) <= 20):
                return B
            continue
        if (dodge and e.get("shape") in (0x508D5E, 0x509296) and z in range(-84, 0)
                and abs(dx) <= (275 if deck else 210) and abs(dy) <= 49):
            near.append((abs(dx), dy, slot))
        # An inner-deck slash can land before the spear turns. If already
        # moving away, leave the escape route open instead of reversing.
        elif (seat == 2 and (phase == 4 or deck) and z == 0 and e.get("shape") in slashes
              and 12 <= abs(dx) <= 190 and abs(dy) <= 20 and s.get("sprites")
              and face_left(s, e) == (dx > 0) and (phase != 10 or face_left(s, p) == (dx < 0))):
            ground.append((abs(dx), LEFT if dx < 0 else RIGHT))
    if ground:
        return min(ground)[1] | C
    if not near:
        return
    _, dy, slot = min(near)
    if not bank and abs(dy) >= 32:
        return 0
    key = UP if dy > 0 or not dy and hero["world_y"] >= 190 else DOWN
    if critical and escape is not None:
        target = (seat, slot, 63, s["chapter"], phase, s.get("section_signal"))
        return escape.step(frame, key, hero["world_y"], target)
    return key


def evade_cut(s, combat, motion, seat, identity):
    """Choose a free foot line per seat. Do not treat a jumping bystander as a strike."""
    if (s.get("chapter") != 3 or s.get("phase_byte") != 1 or s.get("section_signal") not in (1, 2, 3)
            or any(s.get(k) for k in ("boss", "second_boss", "well", "transition", "prompt",
                                       "pause_combat", "position_suspended", "exit_hint"))
            or any(p.get("open_panel") for p in s.get("players", {}).values())):
        return
    player = s.get("players", {}).get(seat)
    actor, hero = combat.get(35+seat, {}), motion.get(35+seat, {})
    if (not ready(player) or (player.get("character_id"), actor.get("role")) != identity
            or actor.get("form") != identity[1] or not 0 < (actor.get("hp") or 0) <= 48
            or hero.get("mode") != 2 or hero.get("vertical_offset") != 0
            or type(hero.get("world_x")) is not int or type(hero.get("world_y")) is not int
            or type(player.get("lane_y")) is not int):
        return
    # With a spare life and more than one heavy hit left, the normal
    # defense can protect the front line. Do not break formation early.
    if actor["hp"] > 24 and player.get("lives_with_current") != 1:
        return
    rows, nearby = s.get("sprites", ()), []
    for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
        slot, index = e.get("slot"), e.get("sprite_index")
        if (e.get("shape") not in RISING_CUT or type(slot) is not int or not 1 <= slot <= 8
                or type(index) is not int or not 0 <= index < len(rows)):
            continue
        foe, body = combat.get(slot+27, {}), motion.get(slot+27, {})
        if (foe.get("role") != 53 or not foe.get("hp") or body.get("mode") != 3
                or body.get("vertical_offset") not in range(-112, -15)
                or type(body.get("world_x")) is not int or type(body.get("world_y")) is not int):
            continue
        dx = body["world_x"] - hero["world_x"]
        dy = body["world_y"] - hero["world_y"]
        if 20 <= abs(dx) <= 215 and abs(dy) < 30 and bool(rows[index][5] & 1) == (dx > 0):
            nearby.append((abs(dx) + 3*abs(dy), dy))
    if not nearby:
        return
    dy, y = min(nearby, key=lambda t: t[0])[1], player["lane_y"]
    if not dy or (dy > 0 and y < 146) or (dy < 0 and y > 197):
        return DOWN if y < 173 else UP
    return UP if dy > 0 else DOWN
