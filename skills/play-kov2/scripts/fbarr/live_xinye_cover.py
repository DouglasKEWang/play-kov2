"""Reaction windows for the N Xinye alley, ordinary Kongming and blood Zhao Yun."""
if __package__:
    from . import live_throw as throw
    from .live_tactics import actors
    from .pgm import UP, DOWN, LEFT, RIGHT, B, C, D
    from .reactions import face_left, incoming, ready
else:
    import live_throw as throw
    from live_tactics import actors
    from pgm import UP, DOWN, LEFT, RIGHT, B, C, D
    from reactions import face_left, incoming, ready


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


_CROUCH = 0x49D7B4
_SMOKE_COVER = 55
_POUNCE = {0x49DA13, 0x49DD1D, 0x4A1FBA, 0x4A21BC, 0x4A2771}
_DRAW = {0x4EBEF1, 0x4EC02B, 0x4EC23F, 0x4EC40A, 0x4EC59A}
_HIGH_SHOT = {0x4EC97E, 0x4ECB4A, 0x4ECD34}


def _foes(s, combat, motion, role):
    seen = set()
    for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
        if type(e.get("slot")) is not int or not 1 <= e["slot"] <= 8:
            continue
        n = 27 + e["slot"]
        foe, body = combat.get(n, {}), motion.get(n, {})
        left = face_left(s, e)
        if (n not in seen and foe.get("role") == role and foe.get("hp")
                and throw.positioned(body) and left is not None):
            # At the camera boundary the attack and sprite lists may
            # describe the same soldier. Count the body once.
            seen.add(n)
            yield n, body, e.get("shape"), left


def _smoke(f, s, combat, ids, use, seat, slots):
    # This dry courtyard is before the street archers. Don't broaden the
    # general terrain rule to the river, or open a wheel during a wind-up.
    floor = use.terrain.get(seat) or {}
    if (ids[seat][0] != 5 or s.get("chapter_signal") != 2
            or floor.get("ripple_frames") != 0 or floor.get("terrain") == "water_cue"
            or any(row[-1] in throw.RIPPLES for row in s.get("sprites", ()) if len(row) == 7)
            or f < use.wait.get((seat, throw.SMOKE), 0)
            or not throw.item_ready(s, seat, throw.SMOKE) or use.pending or use.request):
        return
    aim = throw.Aim(seat, throw.SMOKE, "新野截住同线跳扑", 250, slots)
    return use.start(f, s, combat, ids, aim)


def _crossfire(s, hero, left, archers):
    # After a thrust the spear's sprite centre is well ahead of its feet.
    # A high arrow also crosses at a different screen Y than its landing lane.
    x, y = hero["world_x"], hero["world_y"]
    front, rear = [], []
    for n, enemy, shape, faces_left in archers:
        dx, dy = enemy["world_x"] - x, enemy["world_y"] - y
        if faces_left != (dx > 0) or abs(dy) > 18 or enemy["vertical_offset"]:
            continue
        if left == (dx < 0):
            if 12 <= abs(dx) <= 112 and enemy["mode"] in (2, 3):
                front.append(dy)
        elif (110 <= abs(dx) <= 368 and enemy["mode"] == 3
              and shape in _DRAW | _HIGH_SHOT):
            rear.append(dy)
    if not front:
        return
    cx, cy = s["camera"]["x"], s["camera"]["y"]
    for threat in incoming(s):
        if threat.kind != "飞箭" or threat.leftward != left:
            continue
        dx, dy = threat.front + cx - x, threat.lane + cy - y
        if 38 <= (dx if left else -dx) <= 245 and abs(dy) <= 18:
            rear.append(dy)
    if rear:
        return UP if y-cy >= 190 or min(rear) > 0 and min(front) > 0 else DOWN


def opening(controller, f, s, combat, motion, keys):
    """Intercept the jumping rush in Xinye and arrows from behind at Baihe."""
    phase = s.get("phase_byte")
    use = controller.tactics.items
    cam = s.get("camera") or {}
    if ((phase, s.get("section_signal")) not in ((0, 1), (2, 4))
            or not available(s, phase) or not motion or not s.get("sprites")
            or any(type(cam.get(k)) is not int for k in ("x", "y"))
            or controller.relay.stage or controller.summon_follow or use.active or controller.guard.air.active):
        return keys
    ids = actors(s, combat, range(1, len(keys)+1), controller.roster)
    foes = list(_foes(s, combat, motion, 53 if phase == 0 else 60))
    old = getattr(controller, "lane_escape", {})
    held = controller.lane_escape = {}
    turning = getattr(controller, "lane_facing", {})
    controller.lane_facing = {}
    pads = list(keys)
    for seat, identity in ids.items():
        p, hero = s["players"][seat], motion.get(35+seat, {})
        prior = old.get(seat)
        wait = use.flight and use.flight[0]
        own_smoke = (prior and wait and wait.aim.seat == seat and wait.aim.code == throw.SMOKE
                     and wait.start + _SMOKE_COVER == prior[3] and not controller.reaction.get(seat))
        if (not ready(p) or not throw.positioned(hero) or hero["vertical_offset"]
                or seat in controller.special.active or seat in controller.reaction and not own_smoke
                or keys[seat-1] & (B | C | D)):
            continue
        key = None
        if (prior and prior[:3] == (f-1, phase, identity) and f < prior[3]
                and hero["mode"] in (2, 6)):
            if own_smoke:
                # Keep tracking the impact and receipt, but don't stand still
                # to watch them while the jumping attacker is closing in.
                use.flight = None
            key = prior[4]
            held[seat] = (f, *prior[1:])
        elif (hero["mode"] == 2 and seat not in controller.tactics.moves
              and seat not in controller.plans and not use.pending):
            left = face_left(s, p)
            if left is None:
                continue
            if phase == 2:
                key = _crossfire(s, hero, left, foes)
                if key:
                    held[seat] = f, phase, identity, f+26, key
            else:
                x, y = hero["world_x"], hero["world_y"]
                controller.lane_facing[seat] = f, left
                for n, enemy, shape, faces_left in foes:
                    dx, dy = enemy["world_x"] - x, enemy["world_y"] - y
                    if (enemy["mode"] != 3 or faces_left != (dx > 0)
                            or not 62 <= abs(dx) <= 208 or abs(dy) > 18):
                        continue
                    step = UP if y-cam["y"] >= 190 or dy > 0 else DOWN
                    if (shape == _CROUCH and not enemy["vertical_offset"]
                            and left == (dx < 0) and 138 <= abs(dx) <= 192):
                        cluster = tuple(slot for slot, b, _, _ in foes
                                        if b["mode"] == 3 and abs(b["world_x"] - enemy["world_x"]) <= 52
                                        and abs(b["world_y"] - y) <= 22)
                        if len(cluster) >= 2 and turning.get(seat) == (f-1, left):
                            action = _smoke(f, s, combat, ids, use, seat, cluster)
                            if action and action[0] == D:
                                key = D
                                held[seat] = f, phase, identity, f+_SMOKE_COVER, step
                                break
                    if shape in _POUNCE and -84 <= enemy["vertical_offset"] <= -10:
                        key = step
                        held[seat] = f, phase, identity, f+38, key
                        break
        if key is not None:
            controller.label = ("白河避开身后箭线和面前弓兵" if phase == 2 else
                                "新野投烟雾弹截住跳扑" if key == D else "新野错线避开跳扑")
            controller.plans.pop(seat, None)
            controller.chains.cancel(seat, controller.label)
            pads[seat-1] = key
    return tuple(pads)
