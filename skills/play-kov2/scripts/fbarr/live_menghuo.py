"""Short lane changes against Meng Huo after Zhang He leaves the fight."""
if __package__:
    from .live_moves import motion_key
    from .live_special import SPEARS
    from .pgm import A, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left, ready
else:
    from live_moves import motion_key
    from live_special import SPEARS
    from pgm import A, DOWN, LEFT, RIGHT, UP
    from reactions import face_left, ready


def encounter(s, combat, motion, pair, targets, guarded):
    """Check the current enemy slot even after the nameplate has gone."""
    if (s.get("chapter") != 3 or s.get("phase_byte") != 1 or s.get("section_signal") != 4
            or any(s.get(k) for k in ("transition", "prompt", "pause_combat", "position_suspended"))
            or any((s.get(k) or {}).get("name") == "张郃" for k in ("boss", "second_boss"))
            or 2 in guarded or set(pair) != {2} or not ready(pair[2])
            or any(i != 2 and p.get("lives_with_current") for i, p in s.get("players", {}).items())
            or pair[2].get("character_id") != 11 or pair[2].get("lives_with_current") != 1
            or any(combat.get(i, {}).get("hp") for i in (36, 38, 39))
            or any(a.get("role") == 32 and a.get("hp") for k, a in combat.items() if 28 <= k <= 35)):
        return
    me, hero = combat.get(37, {}), motion.get(37, {})
    if (me.get("role") != 13 or me.get("form") != 13 or not me.get("hp")
            or hero.get("mode") != 2 or hero.get("vertical_offset") != 0
            or any(type(hero.get(k)) is not int for k in ("world_x", "world_y"))):
        return
    for target in targets:
        slot = target.get("slot")
        if type(slot) is not int or not 1 <= slot <= 8:
            continue
        actor, body = combat.get(slot+27, {}), motion.get(slot+27, {})
        if (actor.get("role") == actor.get("form") == 41 and actor.get("hp")
                and all(type(body.get(k)) is int for k in ("world_x", "world_y", "mode", "vertical_offset"))):
            return slot+27, body["world_x"]-hero["world_x"], body["world_y"]-hero["world_y"]


def sidestep(hero, foe, dx, dy):
    """Step off the line, then stop instead of walking back into the swing."""
    airborne = foe["mode"] == 6 and foe["vertical_offset"] < 0
    swing = foe["mode"] == 3 and foe["vertical_offset"] == 0
    y = hero.get("lane_y")
    if (type(y) is not int or not (airborne or swing)
            or abs(dx) > (350 if airborne else 172) or abs(dy) > 42):
        return
    if abs(dy) >= 32:
        return 0
    if y >= 203:
        return UP
    if y <= 116:
        return DOWN
    return UP if dy > 0 or not dy and y >= 162 else DOWN


def clear_line(hero, motion, targets, slot, dx):
    for other in targets:
        if type(other.get("slot")) is not int or not 1 <= other["slot"] <= 8:
            return False
        k = 27 + other["slot"]
        if k == slot:
            continue
        body = motion.get(k, {})
        if any(type(body.get(v)) is not int for v in ("world_x", "world_y")):
            return False
        step = body["world_x"] - hero["world_x"]
        if step * dx >= 0 and abs(step) <= abs(dx)+8 and abs(body["world_y"]-hero["world_y"]) <= 16:
            return False
    return True


class LastSpear:
    """Use 猛龙出闸 as a close finisher or 日月双华 to reach a sturdier target."""

    tap_slot = tap_start = None
    cover = fragile = False

    def __init__(self):
        self.frame = self.cast = None
        self.retry = 0

    def poll(self, f, s, combat, motion, pair, targets, guarded):
        active = self.cast if self.frame == f-1 else None
        self.frame, self.cast = f, None
        contact = encounter(s, combat, motion, pair, targets, guarded)
        if not contact:
            return
        slot, dx, dy = contact
        p, body = pair[2], motion[slot]
        weapon, bars = p.get("weapon_id_hint"), p.get("gauge_full")
        health, enemy_hp = combat[37]["hp"], combat[slot]["hp"]
        identity = slot, weapon, bars, health, enemy_hp
        side = LEFT if dx < 0 else RIGHT
        # With one bar left after covering a critically wounded partner,
        # leave Meng Huo's approach line first. Fire through the crowd only
        # when he closes in. Lower-health finishers retain the clear-line rule.
        # Once replenished after a close call, clear riders and Meng Huo
        # together before the next frontal rush can enter striking range.
        urgent = (self.fragile and self.cover and health > 16 and weapon == "0x0243"
                  and bars in (1, 2) and enemy_hp > 100)
        counter = self.cover and weapon in SPEARS and (health > 16 and bars == 1 or urgent)
        radius = 185 if urgent else 110
        if counter and radius < abs(dx) < 218 and abs(dy) < 24:
            return (UP if dy >= 0 else DOWN), "血赵云错开孟获和前排兵线"
        if (counter and not active and f >= self.retry and 16 <= abs(dx) <= radius
                and abs(dy) <= 22 and body["mode"] in (2, 3, 8) and not body["vertical_offset"]
                and face_left(s, p) == (dx < 0)):
            active = f, side, identity, "236B"
            self.retry = f + 95
        # At spear-tip range a grounded approach can cross the wave's
        # startup. Face the rush, release the turn, then tap A on the same
        # lane. Never chase an empty slot or press through another soldier.
        if (self.tap_slot != slot or health > 12 or weapon not in SPEARS):
            self.tap_slot = self.tap_start = None
        if (health <= 12 and weapon in SPEARS and body["mode"] in (2, 8)
                and not body["vertical_offset"] and abs(dx) < 126 and abs(dy) <= 15
                and clear_line(motion[37], motion, targets, slot, dx)):
            if (self.tap_slot is None and body["mode"] == 2 and abs(dx) > 100
                    and enemy_hp > 100 and bars == 1 and not active):
                self.tap_slot = slot
            if self.tap_slot == slot:
                facing = face_left(s, p)
                if facing is None:
                    return
                if facing != (dx < 0):
                    return side, "血赵云转向接近的孟获"
                if self.tap_start is None:
                    self.tap_start = f + 1
                return (A if (f-self.tap_start) % 6 < 3 else 0), "血赵云用枪尖普攻压制孟获"
        # A single bar can still stop a grounded approach before the next
        # two hits become lethal. Save the ranged wave for a longer gap.
        intercept = (not self.cover and weapon == "0x0243" and bars == 1
                     and 16 < health <= 24 and enemy_hp > 100
                     and body["mode"] == 2 and 16 <= abs(dx) <= 125)
        close = intercept or (health <= 16 and 0 < enemy_hp <= 100 and 12 <= abs(dx) <= 100)
        # Do not walk back into melee to finish an exposed low target
        # when the wave can reach it and there is a second bar in reserve.
        far = (health <= 16 and weapon == "0x0243" and bars in (2, 3, 4, 5)
               and 0 < enemy_hp <= 100 and 100 < abs(dx) <= 180)
        reach = far or (health <= 16 and enemy_hp > 100 and 100 < abs(dx) <= 136)
        if (not active and f >= self.retry and weapon in SPEARS and bars in range(1, 6)
                and (close or reach) and body["mode"] in (2, 8)
                and not body["vertical_offset"] and abs(dy) <= 10
                and face_left(s, p) == (dx < 0) and clear_line(motion[37], motion, targets, slot, dx)):
            active = f, side, identity, "46B" if close else "236B"
            self.retry = f + 95
        if active:
            # 猛龙出闸 begins facing backwards. Track target side and feet
            # during the turn, not the player's changing sprite direction.
            start, direction, before, move = active
            key = motion_key(move, direction, f-start)
            if (key is not None and side == direction and before == identity
                    and (not urgent or 6 <= abs(dx) <= radius+22 and body["mode"] in (2, 3, 8))
                    and not body["vertical_offset"] and (
                        counter and abs(dy) <= 30 or abs(dy) <= 16
                        and clear_line(motion[37], motion, targets, slot, dx))):
                self.cast = active
                note = "血赵云用猛龙出闸收尾" if move == "46B" else "血赵云用日月双华远击孟获"
                return key, note
        escape = sidestep(p, body, dx, dy)
        if escape is not None:
            return escape, "错开孟获跃击或冲撞的脚线"


def _survivor(s, combat, seat):
    """The other seat must actually be out, not waiting to respawn."""
    char, role = (5, 5) if seat == 1 else (11, 13)
    p, me = s.get("players", {}).get(seat, {}), combat.get(35+seat, {})
    if (s.get("chapter") != 3 or s.get("phase_byte") != 1 or s.get("section_signal") != 4
            or any(s.get(k) for k in ("transition", "prompt", "pause_combat", "position_suspended"))
            or p.get("lives_with_current") != 1 or p.get("character_id") != char
            or me.get("role") != role or me.get("form") != role or not me.get("hp")
            or any(i != seat and combat.get(i+35, {}).get("hp") for i in (1, 2, 3, 4))
            or any(i != seat and a.get("lives_with_current") for i, a in s["players"].items())):
        return False
    enemies = [combat.get(k, {}) for k in range(28, 36)]
    # At one HP Zhang He can be waiting at the prompt. The explicit
    # recruitment route is excluded by the caller. Never interrupt a prompt.
    return (not any(a.get("role") == 32 and (a.get("hp") or 0) > 1 for a in enemies)
            and any(a.get("role") == 41 and a.get("hp") for a in enemies))


def last_scholar(s, combat):
    return _survivor(s, combat, 1)


def can_drink(s, combat, motion, seat=1):
    """Only drink off the attack line with a known distance to every live enemy."""
    if (seat not in (1, 2) or not _survivor(s, combat, seat)
            or s.get("edge_attacks") or s.get("hit_lanes")):
        return False
    if seat == 2 and (combat[37]["hp"] > 24 or s["players"][2].get("weapon_id_hint") != "0x0243"):
        return False
    body = motion.get(35+seat, {})
    for slot in range(28, 36):
        actor = combat.get(slot, {})
        if not actor.get("hp") or (seat == 2 and actor.get("role") == 32 and actor["hp"] == 1):
            continue
        other = motion.get(slot, {})
        if (any(type(m.get(k)) is not int for m in (body, other) for k in ("world_x", "world_y"))
                or (abs(other["world_x"]-body["world_x"]) < 145
                    and abs(other["world_y"]-body["world_y"]) < 43)):
            return False
    return True


class LastSnow:
    """Recheck Meng Huo and facing on every step of 暴雪术."""

    def __init__(self):
        self.frame = self.cast = None
        self.retry = 0

    def poll(self, f, s, combat, motion, pair, targets, busy):
        active = self.cast if self.frame == f-1 else None
        self.frame, self.cast = f, None
        if busy or 1 not in pair or not last_scholar(s, combat):
            return
        hero, p = motion.get(36, {}), pair[1]
        facing = face_left(s, p)
        if (not ready(p) or facing is None or hero.get("mode") != 2 or hero.get("vertical_offset") != 0
                or p.get("gauge_full") not in range(1, 6) or p.get("weapon_id_hint") != "0x0248"
                or any(a.get("open_panel") for a in s["players"].values())
                or not active and self.retry > f):
            return
        for index in sorted({a["slot"] for a in targets if type(a.get("slot")) is int and 1 <= a["slot"] <= 8}):
            slot = index + 27
            actor, foe = combat.get(slot, {}), motion.get(slot, {})
            if (actor.get("role") != 41 or not actor.get("hp") or foe.get("mode") not in (2, 3, 6, 8)
                    or type(foe.get("vertical_offset")) is not int or abs(foe["vertical_offset"]) > (80 if active else 50)
                    or any(type(m.get(k)) is not int for m in (hero, foe) for k in ("world_x", "world_y"))):
                continue
            dx, dy = foe["world_x"]-hero["world_x"], foe["world_y"]-hero["world_y"]
            if not 6 <= abs(dx) <= 178 or abs(dy) > 36 or facing != (dx < 0):
                continue
            side = LEFT if dx < 0 else RIGHT
            signature = slot, side, p["gauge_full"], combat[36]["hp"]
            if not active:
                active = f, signature
                self.retry = f + 158
            start, original = active
            key = motion_key("236B", side, f-start)
            if original == signature and key is not None:
                self.cast = active
                return key
