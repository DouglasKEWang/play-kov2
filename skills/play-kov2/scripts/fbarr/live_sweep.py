"""Blood Zhao Yun's 日月双华 against a group already in front of the spear."""
if __package__:
    from .live_moves import motion_key
    from .live_items import item_ready
    from .live_special import SPEARS
    from .live_throw import WATER, bag
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .reactions import CHARGES, face_left, incoming, ready
else:
    from live_moves import motion_key
    from live_items import item_ready
    from live_special import SPEARS
    from live_throw import WATER, bag
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from reactions import CHARGES, face_left, incoming, ready


def road_cover(s, combat, motion, reactions, reasons, keys):
    """Protect the weakened pair without stopping a spear counterattack."""
    if (s.get("chapter") != 3 or s.get("phase_byte") != 1 or s.get("section_signal") != 2
            or any(s.get(k) for k in ("well", "boss", "second_boss", "pause_combat",
                                       "transition", "position_suspended", "exit_hint", "prompt"))
            or not motion):
        return keys
    for i, role in ((1, 5), (2, 13)):
        actor, p = combat.get(35+i, {}), s.get("players", {}).get(i, {})
        if (actor.get("role") != role or actor.get("form") != role
                or not 0 < (actor.get("hp") or 0) <= 20 or not p or p.get("open_panel")):
            return keys
    # Both feet must be free. An ongoing jump already has a landing plan.
    carts = [q for q in s.get("road_carts", ()) if q.get("position_valid")
             and len(q.get("xywh") or ()) == 4 and type(q["xywh"][0]) is int
             and type(q.get("world_y")) is int]
    if ({192, 288} <= {q["xywh"][2] for q in carts} and all(
            motion.get(n, {}).get("mode") == 2 and motion[n].get("vertical_offset") == 0
            for n in (36, 37))):
        result = list(keys)
        for i in (1, 2):
            x, y = s["players"][i].get("center_x"), motion[35+i].get("world_y")
            if (type(x) is not int or type(y) is not int or keys[i-1] & D
                    or keys[i-1] & B and reasons.get(i) != "冲车逼近，原地起跳"
                    or i in reactions and not reasons.get(i, "").startswith(
                        ("冲车", "先松开方向", "松开 B"))):
                continue
            # The narrow stretch bottoms out at Y199. Keep the current defence
            # when the lower long ram is already close enough to pin this seat.
            if 184 <= y <= 199 and any(
                    q["xywh"][2] == 288 and -40 <= q["xywh"][0]-x <= 116
                    and 184 <= q["world_y"] <= 200 and abs(q["world_y"]-y) <= 12 for q in carts):
                continue
            if any(q["xywh"][2] == 192 and -192 <= q["xywh"][0]-x <= 160
                   and -44 <= q["world_y"]-y <= 64 for q in carts):
                result[i-1] = DOWN
        return tuple(result)
    hero = motion.get(36, {})
    if (1 in reactions or keys[0] & (B | D) or hero.get("mode") != 2
            or hero.get("vertical_offset") != 0 or type(hero.get("world_x")) is not int
            or type(hero.get("world_y")) is not int):
        return keys
    for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
        if e.get("shape") not in (0x4A1939, 0x4A1BE9) or type(e.get("slot")) is not int:
            continue
        n = 27+e["slot"]
        enemy, attacker = combat.get(n, {}), motion.get(n, {})
        if (enemy.get("role") != 53 or not enemy.get("hp") or attacker.get("mode") != 3
                or attacker.get("vertical_offset") != 0 or type(attacker.get("world_x")) is not int
                or type(attacker.get("world_y")) is not int):
            continue
        dx = attacker["world_x"]-hero["world_x"]
        if (12 <= abs(dx) <= 155 and abs(attacker["world_y"]-hero["world_y"]) <= 20
                and face_left(s, e) == (dx > 0)):
            return (LEFT if dx < 0 else RIGHT) | C, keys[1]
    return keys


def _ahead(targets, combat, motion, hero, left, roles, *, chibi=False):
    seen = set()
    for target in targets:
        slot = target.get("slot")
        if type(slot) is not int or not 1 <= slot <= 8 or target.get("is_boss"):
            continue
        actor, body = combat.get(27+slot, {}), motion.get(27+slot, {})
        x, y = body.get("world_x"), body.get("world_y")
        if (actor.get("role") not in roles or not actor.get("hp")
                or body.get("mode") not in (1, 2, 3, 6) or type(x) is not int or type(y) is not int):
            continue
        dx = x-hero["world_x"]
        reach = 290 if chibi and actor.get("role") == 52 else 230
        if (dx < 0) == left and 10 < abs(dx) <= reach and abs(y-hero["world_y"]) <= 40:
            seen.add(slot)
    return seen


def cover_spear(s, combat, *, spear_limit=16):
    """Both on their last lives. Default to a single lethal mounted hit."""
    players = s.get("players") or {}
    if ((s.get("chapter"), s.get("phase_byte"), s.get("section_signal")) != (4, 0, 0)
            or set(players) != {1, 2} or any(combat.get(k, {}).get("hp") for k in (38, 39))
            or any(s.get(k) for k in ("prompt", "exit_hint", "transition", "position_suspended",
                                      "pause_combat", "boss", "second_boss", "chests"))):
        return False
    for i, who, role, weapon, hp in ((1, 5, 5, "0x024C", 54), (2, 11, 13, "0x0243", spear_limit)):
        p, body = players[i], combat.get(35+i, {})
        if (p.get("character_id") != who or p.get("weapon_id_hint") != weapon
                or p.get("lives_with_current") != 1 or not p.get("panel_closed")
                or body.get("role") != role or body.get("form") != role
                or not 0 < (body.get("hp") or 0) <= hp):
            return False
    return players[1].get("gauge_full") in (1, 2) and players[2].get("gauge_full") in (0, 1)


def _riders(s, combat, motion, hero, left, reach, *, landed=False):
    """Edge warnings and sprites can point to the same physical rider."""
    seen, hp = set(), 0
    for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
        slot = e.get("slot")
        if type(slot) is not int or not 1 <= slot <= 8 or slot in seen:
            continue
        rider, body = combat.get(27+slot, {}), motion.get(27+slot, {})
        if (rider.get("role") not in (52, 53, 54) or (rider.get("hp") or 0) <= 0
                or body.get("mode") not in (1, 2, 3, 6) or landed and body["mode"] == 1
                or body.get("vertical_offset") not in range(-42, 5)
                or any(type(body.get(k)) is not int for k in ("world_x", "world_y"))):
            continue
        dx = body["world_x"] - hero["world_x"]
        # None is an area attack, whereas a spear needs targets in front.
        on_line = left is None or ((dx < 0) == left and abs(dx) >= 16)
        if on_line and abs(dx) <= reach and abs(body["world_y"]-hero["world_y"]) <= (55 if left is None else 35):
            seen.add(slot)
            hp += rider["hp"]
    return seen, hp


class RidingWave:
    """One escape per actual wind-up, separately for each grounded teammate."""

    def __init__(self):
        self.next = {}
        self.uses = {}
        self.crossed = None

    @staticmethod
    def high_throw(s, combat, motion):
        """Stay grounded before the rider's arcing projectile (0x4952D3)."""
        if not motion or not cover_spear(s, combat):
            return
        p = s["players"][2]
        me = motion.get(37, {})
        x, y = me.get("world_x"), me.get("world_y")
        if (not ready(p) or p.get("gauge_full") != 0 or me.get("mode") != 2
                or me.get("vertical_offset") != 0 or type(x) is not int or type(y) is not int):
            return
        for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
            slot = e.get("slot")
            if (type(slot) is not int or not 1 <= slot <= 8
                    or e.get("shape") not in (0x494035, 0x4943D8, 0x494784, 0x494B84, 0x494F27)):
                continue
            rider, body = combat.get(27+slot, {}), motion.get(27+slot, {})
            rx, ry = body.get("world_x"), body.get("world_y")
            if (rider.get("role") == 52 and (rider.get("hp") or 0) > 0
                    and body.get("mode") == 3 and body.get("vertical_offset") == 0
                    and type(rx) is int and type(ry) is int and 80 <= abs(rx-x) <= 220
                    and abs(ry-y) < 25 and face_left(s, e) == (rx > x)):
                return 0

    def cross_guard(self, f, s, combat, motion, keys):
        """When the long cart catches the short one, cover the wounded spear."""
        start = getattr(self, "crossed", None)
        if ((start is not None and f != start+1)
                or (s.get("chapter"), s.get("phase_byte"), s.get("section_signal")) != (3, 1, 3)
                or any(s.get(k) for k in ("well", "boss", "second_boss", "prompt", "transition",
                                          "pause_combat", "position_suspended"))
                or set(s.get("players") or {}) != {1, 2} or not s.get("road_carts")):
            return
        pair = s["players"]
        me = motion.get(36, {})
        x, y = pair[1].get("center_x"), me.get("world_y")
        if (type(x) is not int or type(y) is not int or x < 360
                or not ready(pair[1]) or me.get("mode") != 2 or me.get("vertical_offset") != 0
                or pair[2].get("weapon_id_hint") != "0x0243" or pair[2].get("open_panel")
                or pair[2].get("lives_with_current") != 1
                or not 0 < (combat.get(37, {}).get("hp") or 0) <= 8
                or (combat.get(36, {}).get("hp") or 0) <= 32
                or any(pair[i].get("character_id") != who or combat[35+i].get("role") != role
                       or combat[35+i].get("form") != role for i, who, role in ((1, 5, 5), (2, 11, 13)))):
            return
        # Require a cart on either side of the caster's foot lane, with
        # both noses still close. Losing sight of one cancels the attack.
        above = below = False
        for cart in s["road_carts"]:
            rect, lane = cart.get("xywh") or (), cart.get("world_y")
            if (not cart.get("position_valid") or len(rect) != 4
                    or type(rect[0]) is not int or type(lane) is not int):
                continue
            dx, dy = rect[0]-x, lane-y
            above |= rect[2] == 288 and -40 <= dx <= 65 and -32 <= dy < 0
            below |= rect[2] == 192 and -80 <= dx <= 22 and 0 < dy <= 38
        if not above or not below:
            return
        if start is None:
            if keys != (RIGHT | C, RIGHT | C):
                return
            self.crossed = f
            return 0
        if keys[0] & (A | B | D):
            return
        return A | B

    @staticmethod
    def _last_spear(s, combat, motion):
        p = (s.get("players") or {}).get(2) or {}
        actor, hero = combat.get(37, {}), motion.get(37, {})
        if ((s.get("chapter"), s.get("phase_byte")) != (4, 0) or s.get("section_signal") not in (0, 1)
                or set(s.get("players") or {}) != {2}
                or any(s.get(k) for k in ("prompt", "exit_hint", "transition", "boss", "second_boss",
                                          "pause_combat", "position_suspended", "horse_race"))
                or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
                or p.get("character_id") != 11 or p.get("lives_with_current") != 1 or not ready(p)
                or p.get("weapon_id_hint") != "0x0243" or p.get("gauge_full") not in (0, 1)
                or actor.get("role") != 13 or actor.get("form") != 13 or not actor.get("hp")
                or hero.get("mode") != 2 or hero.get("vertical_offset") != 0):
            return
        x, y = hero.get("world_x"), hero.get("world_y")
        items = bag(p)
        if items is not None and WATER not in items and type(x) is int and type(y) is int:
            return p, actor["hp"], x, y

    def break_pincer(self, s, combat, motion):
        """A lone spear gets one opening after blocking the first horse."""
        if getattr(self, "road_escape", False) or s.get("section_signal") != 0:
            return False
        hero = self._last_spear(s, combat, motion)
        if not hero or hero[1] <= 24 or hero[0]["gauge_full"]:
            return False
        _, _, x, y = hero
        # An attacker has crossed the player and is still in striking range.
        # A second charge on the other side will beat a simple guard turn.
        incoming = []
        for i in range(28, 36):
            foe, body = combat.get(i, {}), motion.get(i, {})
            u, v = body.get("world_x"), body.get("world_y")
            if (foe.get("role") == 52 and foe.get("hp") and body.get("mode") == 3
                    and type(u) is int and type(v) is int and abs(v-y) <= 24 and 0 < abs(u-x) <= 240):
                incoming.append(u-x)
        if any(dx * other < 0 and abs(dx) <= 116 for dx in incoming for other in incoming):
            self.road_escape = True
            return True
        return False

    @staticmethod
    def _duel(motion, combat, x, y, facing):
        # A mounted opponent is baiting a long normal attack from the front.
        for slot in range(28, 36):
            rider, body = combat.get(slot, {}), motion.get(slot, {})
            u, v = body.get("world_x"), body.get("world_y")
            if (rider.get("role") == 52 and rider.get("hp") and body.get("mode") == 2
                    and body.get("vertical_offset") == 0 and type(u) is int and type(v) is int
                    and 0 < (u-x) * (-1 if facing else 1) <= 100 and abs(v-y) <= 32):
                return True
        return False

    def road_defense(self, s, combat, motion, *, blocking, free):
        """Do not start a long spear input with a second attack on the way."""
        if not blocking and self.break_pincer(s, combat, motion):
            return A | B, "血赵云零气用 A+B 脱离两侧骑兵"
        hero = self._last_spear(s, combat, motion)
        if not hero or not s.get("sprites"):
            return
        p, hp, x, y = hero
        if not p.get("panel_closed"):
            return
        facing = face_left(s, p)
        exposed = getattr(self, "road_escape", False) and p["gauge_full"] == 0 and hp <= 45
        duel = (not blocking and not getattr(self, "road_escape", False) and not p["gauge_full"]
                and s["section_signal"] == 0 and self._duel(motion, combat, x, y, facing))
        if hp > 45 and not duel:
            return
        near, guards, dives = [], [], []
        for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
            slot = e.get("slot")
            if type(slot) is not int or not 1 <= slot <= 8 or e.get("is_boss"):
                continue
            actor, body = combat.get(27+slot, {}), motion.get(27+slot, {})
            if (not actor.get("hp") or body.get("mode") != 3
                    or type(body.get("world_x")) is not int or type(body.get("world_y")) is not int):
                continue
            dx, dy = body["world_x"]-x, body["world_y"]-y
            left = face_left(s, e)
            if left != (dx > 0):
                continue
            z, shape = body.get("vertical_offset"), e.get("shape")
            if actor.get("role") == 63:
                if (exposed and z == 0 and shape in (0x509784, 0x509A3A)
                        and 12 <= abs(dx) <= 190 and abs(dy) <= 20):
                    guards.append((abs(dx), LEFT if dx < 0 else RIGHT))
                if (free and 20 < hp <= 45 and z in range(-84, 0) and shape in (0x508D5E, 0x509296)
                        and abs(dx) <= 210 and abs(dy) <= 16):
                    dives.append((abs(dx), slot, dy))
            # A rider closes about six pixels per frame. The normal
            # warning can arrive after the spear's long attack has started.
            if ((exposed or duel) and s["section_signal"] == 0 and actor.get("role") == 52
                    and z == 0 and shape in CHARGES and left == facing
                    and 24 <= abs(dx) <= 300 and abs(dy) <= 31):
                near.append((abs(dx), slot, dy))
        if guards:
            return min(guards)[1] | C, "血赵云迎挡刀兵突刺"
        if near or dives:
            dy = min(near or dives)[2]
            if abs(dy) <= 22:
                label = "血赵云先错开背后骑兵的冲刺线" if near else "血赵云错开刀兵跃击的落点"
                return (UP if dy > 0 or not dy and y >= 190 else DOWN), label

    def counter(self, f, s, combat, motion):
        if ((s.get("chapter"), s.get("phase_byte"), s.get("section_signal")) != (3, 1, 2)
                or set(s.get("players") or {}) != {1, 2}
                or any(s.get(k) for k in ("well", "prompt", "transition", "boss", "second_boss",
                                          "pause_combat", "position_suspended"))):
            return {}
        ps = s["players"]
        if (ps[1].get("lives_with_current") != 2 or ps[2].get("lives_with_current") != 1
                or ps[2].get("weapon_id_hint") != "0x0243"
                or any(ps[i].get("character_id") != who or combat.get(35+i, {}).get("role") != role
                       or combat[35+i].get("form") != role or not combat[35+i].get("hp") or ps[i].get("open_panel")
                       for i, who, role in ((1, 5, 5), (2, 11, 13)))):
            return {}
        # Don't trade the last protection against a 15-point charge.
        if not self.uses and (combat[36]["hp"] <= 32 or not 24 < combat[37]["hp"] <= 40):
            return {}
        riders = [motion.get(j, {}) for j in range(28, 36)
                  if combat.get(j, {}).get("role") == 52 and combat[j].get("hp")]
        if len(riders) < 3:
            return {}
        out = {}
        for i in (1, 2):
            hero = motion.get(35+i, {})
            if (self.uses.get(i, 0) >= 2 or f < self.next.get(i, 0) or not ready(ps[i])
                    or combat[35+i]["hp"] <= 24 or hero.get("mode") != 2 or hero.get("vertical_offset") != 0
                    or type(hero.get("world_x")) is not int or type(hero.get("world_y")) is not int):
                continue
            near = [(abs(b["world_x"]-hero["world_x"]), b["mode"]) for b in riders
                    if b.get("mode") in (2, 3, 6) and type(b.get("world_x")) is int
                    and type(b.get("world_y")) is int and abs(b["world_y"]-hero["world_y"]) <= 34]
            if near and min(near)[0] < 130 and min(near)[1] == 3:
                out[i] = A | B
                self.uses[i] = self.uses.get(i, 0)+1
                self.next[i] = f+112
        return out


class RiderThunder:
    """Intercept a heavy charge. A lone caster can spend his reserve to survive."""

    def __init__(self):
        self.frame = self.active = None
        self.retry = 0
        self.targets = ()

    def poll(self, f, s, combat, motion, pair, guarded):
        active = self.active if self.frame == f-1 else None
        self.frame, self.active = f, None
        crossing = s.get("chapter") == 4 and s.get("phase_byte") == 0
        road = (s.get("chapter") == 3 and s.get("phase_byte") == 1
                and s.get("section_signal") in (1, 2, 3))
        alone = crossing and set(pair) == {1}
        if (not (crossing or road)
                or any(s.get(k) for k in ("transition", "boss", "second_boss", "prompt",
                                           "position_suspended", "exit_hint", "pause_combat", "well"))
                or 1 in guarded or not (alone or set(pair) == {1, 2})
                or any(p.get("open_panel") for p in pair.values())):
            return
        p = pair[1]
        hero, partner = combat.get(36, {}), combat.get(37, {})
        body = motion.get(36, {})
        if (not ready(p) or p.get("character_id") != 5
                or hero.get("role") != 5 or hero.get("form") != 5 or not hero.get("hp")
                or body.get("mode") != 2 or body.get("vertical_offset") != 0
                or any(type(body.get(k)) is not int for k in ("world_x", "world_y"))):
            return
        # The last spear user may be one charge from defeat with no
        # reserve for a sweep. Cover him before the riders separate.
        rescue = crossing and not alone and p.get("gauge_full") == 2 and cover_spear(s, combat)
        if (crossing and not alone and not rescue and p.get("gauge_full") == 2
                and cover_spear(s, combat, spear_limit=54)):
            # Four fresh riders can pin both last lives to the rail. One
            # already charging, plus a second one actually entering the
            # view below, justifies spending one bar while retaining one.
            riders = [k for k in range(28, 36) if combat.get(k, {}).get("role") == 52
                      and (combat[k].get("hp") or 0) >= 60]
            rescue = len(riders) >= 4 and any(
                motion.get(k, {}).get("mode") == 3
                and isinstance(motion[k].get("world_x"), int)
                and 0 < body["world_x"] - motion[k]["world_x"] <= 265 for k in riders)
        if alone:
            # A hidden portrait is not a lost partner. Recheck both the
            # roster and all four bodies before spending a reserve bar.
            if (set(s.get("players", {})) != {1}
                    or any(combat.get(k, {}).get("hp") for k in (37, 38, 39))
                    or not p.get("panel_closed") or p.get("weapon_id_hint") != "0x024C"
                    or p.get("lives_with_current") != 1 or p.get("gauge_full") not in (1, 2, 3)
                    or not 0 < hero["hp"] <= 48):
                return
        elif (pair[2].get("character_id") != 11 or partner.get("role") != 13
              or partner.get("form") != 13 or not partner.get("hp")
              or not rescue and p.get("gauge_full") not in (3, 4, 5)):
            return
        identity = crossing, hero["hp"], p.get("weapon_id_hint"), p["gauge_full"], p.get("lives_with_current"), alone
        if rescue:
            identity += (partner["hp"], pair[2].get("gauge_full"))
        if not active:
            if f < self.retry:
                return
            if crossing and not alone:
                # Two horses can hit the scholar almost simultaneously.
                # Intercept before they reach the weaker front player.
                if (not rescue and hero["hp"] >= partner["hp"] or hero["hp"] > 54
                        or any(a.get("lives_with_current") != 1 for a in pair.values())):
                    return
            elif road:
                # On the last two lives, the spear user normally intercepts
                # a charge if healthier. Give the reverse formation a cover
                # option as well, before either player is caught in hit stun.
                cover = (s.get("section_signal") == 1 and not self.retry
                         and hero["hp"] > partner["hp"] > 36
                         and all(a.get("lives_with_current") == 1 for a in pair.values()))
                if not cover and (max(hero["hp"], partner["hp"]) > 36
                                  or hero["hp"] > 24 and hero["hp"] > partner["hp"]
                                  or not any(a.get("lives_with_current") == 1 for a in pair.values())):
                    return
            left = face_left(s, p)
            if left is None:
                return
            reach = 235 if alone else 365 if rescue else 285 if crossing else 184
            slots, life = _riders(s, combat, motion, body, None, reach)
            # Save the two-bar reserve for the bridge. With room to take
            # a hit, only front-load a cast on a full pair of heavy riders.
            minimum = 120 if crossing else 180 if cover else 115
            if len(slots) < 2 or life < minimum:
                return
            self.retry = f + 280
            self.targets = tuple(sorted(slots))
            active = f, LEFT if left else RIGHT, identity
        start, side, before = active
        if identity != before:
            return
        if 0 < f-start <= 4:
            slots, _ = _riders(s, combat, motion, body, None, 311 if alone else 365 if crossing else 255)
            if len(slots) < 2 or not slots.intersection(self.targets):
                return
        key = motion_key("46B", side, f-start)
        if key is not None:
            self.active = active
        return key


def _last_bar_vs_riders(s, combat, seat, p, hp):
    """Three 15-damage charges are lethal. Keep the bottle option if available."""
    if (seat != 2 or s.get("chapter") != 4 or s.get("phase_byte") != 0
            or s.get("section_signal") != 0 or s.get("exit_hint")
            or set(s.get("players", {})) != {seat} or p.get("lives_with_current") != 1
            or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
            or type(hp) is not int or not 0 < hp <= 45):
        return False
    items = bag(p)
    return items is not None and WATER not in items


class SpearSweep:
    """One designated seat per frame. Never turn and press B on the same approach."""

    def __init__(self):
        self.frame = self.active = None
        self.retry = 0
        self.rider_frame = self.rider_cast = None
        self.rider_retry = 0
        self.targets = ()

    def cover_partner(self, f, s, combat, motion, pair, guarded):
        """Let the healthier spear take a mounted wave when it has no spare life."""
        if (s.get("chapter") != 3 or s.get("phase_byte") != 1
                or s.get("section_signal") not in (1, 2, 3) or s.get("exit_hint") or s.get("well")
                or set(pair) != {1, 2} or pair[1].get("character_id") != 5
                or pair[2].get("lives_with_current") != 1 or any(p.get("open_panel") for p in pair.values())):
            return
        partner = combat.get(36, {})
        hp = combat.get(37, {}).get("hp")
        if (partner.get("role") != 5 or partner.get("form") != 5 or not partner.get("hp")
                or not hp or hp <= 36
                or not any(combat.get(k, {}).get("role") == 52 and combat[k].get("hp")
                           for k in range(28, 36))):
            return
        # Start covering against a full wave when the riders split the pair.
        # A second charge can be smaller, including after a partner revives.
        if not self.rider_retry:
            one, two = (motion.get(slot, {}).get("world_x") for slot in (36, 37))
            if (hp <= partner["hp"] or type(one) is not int or type(two) is not int
                    or abs(two - one) < 64
                    or sum(1 for k in range(28, 36) if combat.get(k, {}).get("role") == 52
                           and combat[k].get("hp")) < 3):
                return
        return self.poll_riders(f, s, combat, motion, guarded=guarded)

    def give_room(self, f, s, combat, motion, pair):
        """Do not knock the riders down before the landing spear can reach them."""
        if (s.get("chapter") != 3 or s.get("phase_byte") != 1 or s.get("section_signal") != 2
                or not motion or set(pair) != {1, 2}
                or any(s.get(k) for k in ("well", "boss", "second_boss", "pause_combat",
                                           "transition", "position_suspended", "exit_hint", "prompt"))
                or any(not ready(p) or p.get("lives_with_current") != 1 for p in pair.values())
                or pair[1].get("character_id") != 5 or pair[2].get("character_id") != 11
                or pair[2].get("weapon_id_hint") != "0x0243"
                or pair[2].get("gauge_full") not in (3, 4, 5)):
            return False
        one, two = (combat.get(k, {}) for k in (36, 37))
        if (one.get("role") != 5 or one.get("form") != 5 or not 0 < (one.get("hp") or 0) <= 48
                or two.get("role") != 13 or two.get("form") != 13
                or (two.get("hp") or 0) <= max(36, one["hp"])):
            return False
        front, spear = (motion.get(k, {}) for k in (36, 37))
        left = face_left(s, pair[2])
        if (left is None or front.get("mode") != 2 or spear.get("mode") != 2
                or front.get("vertical_offset") != 0 or any(type(body.get(k)) is not int
                    for body in (front, spear) for k in ("world_x", "world_y"))):
            return False
        # Yield only on the first approach, then only while the command is live.
        z = spear.get("vertical_offset")
        if not ((not self.rider_retry and type(z) is int and -110 <= z < 0)
                or (self.rider_frame == f and self.rider_cast and z == 0)):
            return False
        gap = (front["world_x"]-spear["world_x"]) * (-1 if left else 1)
        if not 48 <= gap <= 144 or abs(front["world_y"]-spear["world_y"]) > 35:
            return False
        slots, life = _riders(s, combat, motion, spear, left, 238)
        return life >= 105 and sum(combat[27+n].get("role") == 52 for n in slots) >= 2

    def poll_riders(self, f, s, combat, motion, *, seat=2, guarded=(), reach=238):
        """Use the near or early interception window. The caller owns route selection."""
        if f in (self.frame, self.rider_frame):
            return
        cast = self.rider_cast if self.rider_frame == f-1 else None
        self.rider_frame, self.rider_cast = f, None
        if (reach not in (238, 290) or type(seat) is not int or not 1 <= seat <= 4
                or seat in guarded or any(s.get(k) for k in ("boss", "second_boss", "prompt",
                                                              "transition", "pause_combat", "position_suspended"))):
            return
        p = s.get("players", {}).get(seat)
        actor, hero = combat.get(35+seat, {}), motion.get(35+seat, {})
        # Save the spear until the rest of the charge can actually be hit.
        # Spending alongside the first thunder leaves the late pair free.
        reply = (seat == 2 and reach == 238 and cover_spear(s, combat)
                 and s["players"][1]["gauge_full"] == 1 and p.get("gauge_full") == 1)
        if (not ready(p) or p.get("character_id") != 11 or p.get("weapon_id_hint") not in SPEARS
                or actor.get("role") != 13 or actor.get("form") != 13 or not actor.get("hp")
                or not reply and p.get("gauge_full") not in (3, 4, 5)
                or hero.get("mode") != 2
                or hero.get("vertical_offset") != 0
                or any(type(hero.get(k)) is not int for k in ("world_x", "world_y"))):
            return
        left = face_left(s, p)
        if left is None:
            return
        side = LEFT if left else RIGHT
        identity = seat, p["weapon_id_hint"], p.get("lives_with_current"), actor["hp"], p["gauge_full"], reach
        if not cast:
            if f < self.rider_retry:
                return
            slots, life = _riders(s, combat, motion, hero, left, reach, landed=reply)
            if len(slots) < 2 or life < 105:
                return
            self.targets = tuple(sorted(slots))
            cast = f, side, identity, slots
            self.rider_retry = f + 280
        start, direction, before, initial = cast
        if direction != side or identity != before:
            return
        if 0 < f-start <= 6:
            slots, _ = _riders(s, combat, motion, hero, left, 255 if reach == 238 else 300, landed=reply)
            if len(slots) < 2 or not initial.intersection(slots):
                return
        key = motion_key("236B", side, f-start)
        if key is not None:
            self.rider_cast = cast
        return key

    def poll(self, f, s, combat, motion, targets, *, seat=2, guarded=(), busy=(),
             roles=(56, 58, 59, 60), chibi=False, port_paid=None, flanked=False):
        if f in (self.frame, self.rider_frame):
            return
        active = self.active if self.frame == f-1 else None
        self.frame, self.active = f, None
        if (type(seat) is not int or not 1 <= seat <= 4 or seat in guarded
                or any(s.get(k) for k in ("boss", "second_boss", "prompt", "transition",
                                          "pause_combat", "position_suspended"))):
            return
        p = s.get("players", {}).get(seat)
        actor, hero = combat.get(35+seat, {}), motion.get(35+seat, {})
        if (not ready(p) or p.get("character_id") != 11 or p.get("weapon_id_hint") not in SPEARS
                or actor.get("role") != 13 or actor.get("form") != 13 or not actor.get("hp")
                or hero.get("mode") != 2 or hero.get("vertical_offset") != 0
                or any(type(hero.get(k)) is not int for k in ("world_x", "world_y"))):
            return
        bars = p.get("gauge_full")
        identity = seat, p["weapon_id_hint"], p.get("lives_with_current"), actor["hp"], bars
        # A last life on the road to Red Cliffs cannot trade three mounted
        # hits for a spare bar. The well keeps its three-target threshold.
        last_bar = (chibi or port_paid is True or (port_paid is False and flanked)) and bars == 1
        last_bar = last_bar and type(bars) is int
        if active and port_paid is False and bars == 1 and not flanked:
            return
        if chibi:
            if last_bar and not _last_bar_vs_riders(s, combat, seat, p, actor["hp"]):
                return
            roles = (52,) if last_bar else (52, 63)
        minimum = 2 if chibi or port_paid is not None else 3
        if not active:
            left = face_left(s, p)
            if (seat in busy or f < self.retry or left is None
                    or not last_bar and bars not in range(minimum, 6)):
                return
            slots = _ahead(targets, combat, motion, hero, left, roles, chibi=chibi)
            if len(slots) < minimum:
                return
            self.targets = tuple(sorted(slots))
            active = identity, f, LEFT if left else RIGHT, chibi
            # A guard can break the motion before B. Only recheck the two
            # riders early while the survivor still has the last bar.
            self.retry = f + (48 if last_bar else 225 if chibi else 250)
        previous, start, side, road = active
        if previous != identity or road != chibi:
            return
        key = motion_key("236B", side, f-start)
        if key is not None and key & B:
            # Targets may have crossed the spear while the lever was moving.
            if (face_left(s, p) != (side == LEFT)
                    or len(_ahead(targets, combat, motion, hero, side == LEFT, roles, chibi=chibi)) < minimum):
                return
        if key is not None:
            self.active = active
        return key


def _gate_pincer(combat, motion, hero, facing):
    """A pair behind the spear can recover before a long launcher ends."""
    if facing is None:
        return False
    rear = 0
    for slot in range(28, 36):
        actor, foe = combat.get(slot, {}), motion.get(slot, {})
        if (actor.get("role") != 53 or not actor.get("hp") or foe.get("mode") not in (2, 3, 8)
                or any(type(foe.get(k)) is not int for k in ("world_x", "world_y", "vertical_offset"))
                or abs(foe["vertical_offset"]) > 14 or abs(foe["world_y"] - hero["world_y"]) > 40):
            continue
        dx = foe["world_x"] - hero["world_x"]
        if 10 < abs(dx) <= 260 and (dx < 0) != facing:
            rear += 1
    return rear >= 2


class GateCrowd:
    """When the last spear reaches 南郡 with reserves, spend against a real pair."""

    brace = None
    militia_retry = 0

    @staticmethod
    def _shield_group(s, combat, motion, hero):
        """An unbroken front rank is worth the last militia charge."""
        sides = set()
        slots = set()
        for target in s.get("enemies", ()):
            slot = target.get("slot")
            if type(slot) is not int or not 1 <= slot <= 8:
                continue
            actor, body = combat.get(27 + slot, {}), motion.get(27 + slot, {})
            if (actor.get("role") != 59 or actor.get("form") != 59 or (actor.get("hp") or 0) < 42
                    or body.get("mode") not in (1, 2) or body.get("vertical_offset") != 0
                    or type(body.get("world_y")) is not int or type(body.get("world_x")) is not int):
                continue
            dx = body["world_x"] - hero["world_x"]
            if 100 <= abs(dx) <= 235 and abs(body["world_y"] - hero["world_y"]) <= 40:
                sides.add(dx < 0)
                slots.add(slot)
        return len(slots) >= 3 and len(sides) == 1

    def __init__(self):
        self.wave = SpearSweep()
        self.paid = False
        self.sent = None

    def poll(self, f, s, combat, motion, targets, guarded, reasons, busy):
        prior, self.brace = self.brace, None
        if (s.get("chapter") != 5 or s.get("phase_byte") != 0 or s.get("section_signal") != 0
                or set(s.get("players") or {}) != {2}
                or any(s.get(k) for k in ("boss", "second_boss", "prompt", "transition",
                                          "position_suspended", "pause_combat", "chests"))
                or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
                or any(combat.get(k, {}).get("role") == 36 and combat[k].get("hp") for k in range(28, 36))):
            return
        p, actor, hero = s["players"][2], combat.get(37, {}), motion.get(37, {})
        bars = p.get("gauge_full")
        if (not ready(p) or p.get("weapon_id_hint") != "0x0243" or p.get("character_id") != 11
                or p.get("lives_with_current") != 1 or actor.get("role") != 13 or actor.get("form") != 13
                or not 0 < (actor.get("hp") or 0) <= 48 or type(bars) is not int
                or any(type(hero.get(k)) is not int for k in ("world_x", "world_y"))):
            return
        if (bars == 0 and actor["hp"] <= 32 and not guarded and not busy and f >= self.militia_retry
                and hero.get("mode") == 2 and hero.get("vertical_offset") == 0
                and item_ready(s, 2, "0x0218", 1) and self._shield_group(s, combat, motion, hero)):
            self.militia_retry = f + 30
            return D, "三名刀盾兵从同侧逼近，血赵云用民兵策"
        if self.sent:
            frame, before = self.sent
            if 0 < f-frame <= 60 and bars == before-1:
                self.paid = True
            if f-frame > 60 or self.paid:
                self.sent = None
        # Only after a paid cast. A short forward guard must not override a
        # different reaction (e.g. an approaching arrow) or an ongoing 236B.
        if (self.paid and not self.wave.active and hero.get("mode") == 2 and hero.get("vertical_offset") == 0
                and (not guarded.get(2) or reasons.get(2) in ("近身迎击", "松开近身防御"))):
            nearest = None
            for target in targets:
                slot = target.get("slot")
                if type(slot) is not int or not 1 <= slot <= 8 or target.get("is_boss"):
                    continue
                actor, body = combat.get(27+slot, {}), motion.get(27+slot, {})
                if (actor.get("role") != 53 or not actor.get("hp") or body.get("mode") != 3
                        or any(type(body.get(k)) is not int for k in ("world_x", "world_y", "vertical_offset"))
                        or abs(body["vertical_offset"]) > 14 or abs(body["world_y"]-hero["world_y"]) > 30):
                    continue
                dx = body["world_x"]-hero["world_x"]
                if 3 <= abs(dx) <= 148 and (nearest is None or abs(dx) < abs(nearest)):
                    nearest = dx
                    attacker, pose, lane = slot, target.get("shape"), body["world_y"]-hero["world_y"]
            if nearest:
                side = LEFT if nearest < 0 else RIGHT
                same = prior is not None and prior[:3] == (f-1, attacker, side)
                # Waiting for this cut to hit the shield leaves no time to
                # turn back to a trailing arrow. Interrupt the wind-up once.
                if (same and not prior[3] and pose == 0x4A1939
                        and combat[27+attacker].get("form") == 53
                        and 64 <= abs(nearest) <= 108 and abs(lane) <= 15
                        and bars == 1 and combat[37]["hp"] >= 32 and not busy
                        and guarded.get(2) in (None, 0, side | C)
                        and p.get("panel_closed") and type(p.get("center_x")) is int
                        and type(p.get("lane_y")) is int
                        and any(t.kind == "飞箭" and t.leftward == (side == LEFT)
                                and 180 <= (t.distance(p) or 0) <= 260 for t in incoming(s))):
                    self.brace = f, attacker, side, True
                    return A, "背后飞箭逼近，血赵云抢先打断正面刀兵"
                self.brace = f, attacker, side, same and prior[3]
                return side | C, "南郡门前迎挡刀兵"
        if not guarded:
            # Three incoming hits can use the last 25 HP. Only break the
            # reserve when two archers are still ahead and two enemies are
            # behind. A failed motion does not unlock the post-cast guard.
            flanked = (not self.paid and bars == 1 and actor["hp"] <= 25
                       and _gate_pincer(combat, motion, hero, face_left(s, p)))
            key = self.wave.poll(f, s, combat, motion, targets, busy=busy, port_paid=self.paid,
                                 flanked=flanked, roles=(60,) if flanked else (59, 58, 60, 56, 53, 52))
            if key is not None:
                if key & B and not self.paid:
                    self.sent = f, bars
                return key, "血赵云在南郡门前用日月双华拦截兵群"
