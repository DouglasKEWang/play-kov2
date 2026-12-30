"""Counter a group on the Wu ships before it separates. Yield to defense and menus."""
if __package__:
    from . import live_throw as throw
    from .live_chain import SPEARS
    from .live_moves import motion_key
    from .pgm import C, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left, ready
else:
    import live_throw as throw
    from live_chain import SPEARS
    from live_moves import motion_key
    from pgm import C, DOWN, LEFT, RIGHT, UP
    from reactions import face_left, ready


def _visible(s):
    return {e["slot"]+27 for e in (*s.get("enemies", ()), *s.get("edge_attacks", ()))
            if type(e.get("slot")) is int and 1 <= e["slot"] <= 8 and not e.get("is_boss")}


def incoming(combat, motion, feet, left, spear, *, visible=None):
    reach = 190 if visible is not None else 228
    slots = set()
    total = 0
    for slot in range(28, 36):
        if visible is not None and slot not in visible:
            continue
        actor, pos = combat.get(slot, {}), motion.get(slot, {})
        if ((actor.get("hp") or 0) <= 0 or not throw.positioned(pos)
                or pos["mode"] not in (1, 2, 3, 6) or abs(pos["vertical_offset"]) > 48):
            continue
        dx = pos["world_x"] - feet["world_x"]
        dy = pos["world_y"] - feet["world_y"]
        if spear:
            if (actor.get("role") not in (52, 53, 60, 63) or left != (dx < 0)
                    or abs(dx) > reach or abs(dy) > 48):
                continue
        elif visible is not None:
            # On the approach only count the current group of swordsmen.
            if actor.get("role") != 63 or abs(dx) > 238 or abs(dy) > 58:
                continue
        elif (actor.get("role") not in (52, 53, 56, 57, 58, 59, 60, 63)
              or abs(dx) > 222 or abs(dy) > 65):
            continue
        slots.add(slot)
        total += actor["hp"]
    return slots if len(slots) >= 2 and (spear or total >= 76) else set()


def fragile_spear(s, combat):
    """A single hit can end the spear user on the outer deck."""
    players = s.get("players") or {}
    if ((s.get("chapter"), s.get("phase_byte")) != (4, 7)
            or set(players) != {1, 2} or any(combat.get(k, {}).get("hp") for k in (38, 39))
            or any(s.get(k) for k in ("prompt", "transition", "pause_combat", "position_suspended",
                                      "boss", "second_boss", "chests"))):
        return False
    for i, char, role, weapon in ((1, 5, 5, "0x024C"), (2, 11, 13, "0x0243")):
        p, actor = players[i], combat.get(35+i, {})
        if (p.get("character_id") != char or p.get("weapon_id_hint") != weapon
                or p.get("lives_with_current") != 1 or not p.get("panel_closed")
                or actor.get("role") != role or actor.get("form") != role
                or (actor.get("hp") or 0) <= 0):
            return False
    return (combat[36]["hp"] > combat[37]["hp"] and combat[37]["hp"] <= 16
            and players[2].get("gauge_full") in (0, 1))


class DeckDefense:
    """Choose the cast by the surviving fighter, including the reserve for Gan Ning."""

    # Old practice controllers have no gangway history.
    stranded = None
    cover = None

    def __init__(self):
        self.request = None
        self.retry = 0
        self.targets = ()

    @staticmethod
    def entry_split(s, combat, motion):
        """The first horses can hit while the old section number is still visible."""
        if ((s.get("chapter"), s.get("phase_byte"), s.get("section_signal")) != (4, 0, 7)
                or not s.get("transition") or s.get("prompt") or s.get("boss") or s.get("horse_race")
                or set(s.get("players") or {}) != {1, 2}):
            return
        # Three heavy hits can finish either seat. Separate the two lanes
        # instead of spending the spear's last bar during the transition.
        pair = []
        for seat, role, weapon in ((1, 5, "0x024C"), (2, 13, "0x0243")):
            p = s["players"][seat]
            hero, body = combat.get(35+seat, {}), motion.get(35+seat, {})
            if (not ready(p) or p.get("lives_with_current") != 1 or p.get("weapon_id_hint") != weapon
                    or hero.get("role") != role or hero.get("form") != role
                    or not 0 < (hero.get("hp") or 0) <= 54 or body.get("mode") != 2
                    or body.get("vertical_offset") != 0
                    or not all(type(body.get(k)) is int for k in ("world_x", "world_y"))):
                return
            pair.append((body["world_x"], body["world_y"]))
        for slot in _visible(s):
            rider, feet = combat.get(slot, {}), motion.get(slot, {})
            x, y = feet.get("world_x"), feet.get("world_y")
            if (rider.get("role") == 52 and rider.get("hp") and feet.get("mode") == 3
                    and type(x) is int and type(y) is int
                    and any(0 < hx-x <= 215 and abs(hy-y) <= 22 for hx, hy in pair)):
                return (UP, DOWN) if pair[0][1] <= pair[1][1] else (DOWN, UP)

    @staticmethod
    def keep_distance(s, combat, motion):
        """Do not run through our front fighter into an incoming high dive."""
        players = s.get("players") or {}
        if (not fragile_spear(s, combat) or not ready(players[2])
                or not all(throw.positioned(motion.get(k, {})) for k in (36, 37))
                or motion[37]["mode"] != 2 or motion[37]["vertical_offset"]):
            return
        slots = {k for k in _visible(s) if (combat.get(k, {}).get("hp") or 0) > 0}
        if len(slots) != 1:
            return
        k = next(iter(slots))
        enemy, body = combat.get(k, {}), motion.get(k, {})
        if (enemy.get("role") != 63 or not enemy.get("hp") or not throw.positioned(body)
                or body["mode"] != 3 or body["vertical_offset"] not in range(-84, 0)):
            return
        rear, front = motion[37], motion[36]
        dx = body["world_x"] - rear["world_x"]
        x = players[2].get("center_x")
        if (type(x) is not int or not 140 <= abs(dx) <= 275
                or abs(body["world_y"]-rear["world_y"]) > 24
                or (front["world_x"]-rear["world_x"]) * dx <= 0
                or abs(front["world_x"]-rear["world_x"]) < 48):
            return
        for foe in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
            if (foe.get("slot") == k-27 and foe.get("shape") in (0x508D5E, 0x509296)
                    and not foe.get("is_boss") and face_left(s, foe) == (dx > 0)):
                if dx < 0 and x < 400:
                    return RIGHT
                if dx > 0 and x > 48:
                    return LEFT

    def _crossfire(self, f, s, combat, motion, hero, hp):
        """Guard the throw first when archers are approaching from the other side."""
        if not s.get("sprites") or hp > 20:
            return
        for foe in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
            slot, pose = foe.get("slot"), foe.get("shape")
            if (slot not in range(1, 9) or foe.get("is_boss")
                    or pose not in (0x4A2E0D, 0x4A3017, 0x4A3197)):
                continue
            body, actor = motion.get(slot+27, {}), combat.get(slot+27, {})
            if (actor.get("role") != 53 or not actor.get("hp") or not throw.positioned(body)
                    or body["mode"] != 3 or body["vertical_offset"]):
                continue
            dx = body["world_x"] - hero["world_x"]
            if (not 15 <= abs(dx) <= 155 or abs(body["world_y"]-hero["world_y"]) > 25
                    or face_left(s, foe) != (dx > 0)):
                continue
            key = RIGHT if dx > 0 else LEFT
            if self.cover and 0 <= f-self.cover[0] < 55:
                start, last, target, side, before = self.cover
                if last != f-1 or f-start >= 36 or (slot, key, hp) != (target, side, before):
                    return
            else:
                flank = incoming(combat, motion, hero, dx > 0, True, visible=_visible(s))
                if (pose != 0x4A2E0D or sum(combat[k]["role"] == 60 for k in flank) < 2):
                    continue
                start = f
            self.cover = start, f, slot, key, hp
            return key | C

    def poll(self, f, s, combat, motion, pair, guarded, *, busy):
        req, self.request = self.request, None
        phase = s.get("phase_byte")
        if (busy or s.get("chapter") != 4 or phase not in (2, 7, 10) or set(pair) not in ({1}, {2})
                or set(s.get("players", {})) != set(pair)
                or any(s.get(k) for k in ("prompt", "transition", "position_suspended",
                                           "pause_combat", "boss", "second_boss", "exit_hint", "chests"))
                or any(combat.get(k, {}).get("role") == 35 and combat[k].get("hp")
                       for k in range(28, 36))):
            return
        i = next(iter(pair))
        p, actor, feet = pair[i], combat.get(35+i, {}), motion.get(35+i, {})
        if (i in guarded or not throw.standing(p, feet) or not p.get("panel_closed")
                or p.get("lives_with_current") != 1 or (actor.get("hp") or 0) <= 0
                or any(combat.get(k, {}).get("hp") for k in range(36, 40) if k != 35+i)):
            return
        spear = i == 2
        if phase == 2 and (spear or not s.get("sprites") or not ready(p) or actor["hp"] > 20):
            return
        side, weapon = face_left(s, p), p.get("weapon_id_hint")
        bars, hp = p.get("gauge_full"), actor["hp"]
        if side is None or type(bars) is not int or bars not in range(1, 6):
            return
        visible = None
        mixed = False
        if spear:
            bag = throw.bag(p)
            # A last-life spear already close to defeat on arrival cannot
            # wait for another refill. Never switch plans after taking a hit.
            if self.stranded is None and phase == 7:
                self.stranded = (hp <= 20 and weapon == "0x0243" and bag is not None
                                 and not bag.get(throw.WATER) and p.get("character_id") == 11
                                 and actor.get("role") == actor.get("form") == 13)
            if (phase != 7 or s.get("section_signal") != 3 or bars < 2 or weapon not in SPEARS
                    or p.get("character_id") != 11 or actor.get("role") != 13 or actor.get("form") != 13
                    or bag is None):
                return
            if bag.get(throw.WATER) != 1:
                if bag.get(throw.WATER) or weapon != "0x0243":
                    return
                mixed = not self.stranded
                if (mixed and (bars != 2 or hp > 32)) or (not mixed and hp > 20):
                    return
                # With no bottle, avoid a long attempt
                # that can turn into a forward jump while closing distance.
                visible = _visible(s)
                if mixed and not req:
                    guard = self._crossfire(f, s, combat, motion, feet, hp)
                    if guard is not None:
                        return i, guard, "船上两面夹攻，先迎挡投掷再回枪"
            command, label = "236B", "血赵云日月双华拦截船上弓骑"
            if visible is not None:
                label = "血赵云尝试日月双华拦截船上兵群"
        else:
            if (p.get("character_id") != 5 or weapon != "0x0248"
                    or actor.get("role") != 5 or actor.get("form") != 5
                    or bars == 1 and hp > 40):
                return
            command, label = "46B", "普通孔明落雷术拦截船上追兵"
            if phase == 2:
                if bars > 2:
                    return
                visible = _visible(s)
                label = "普通孔明用落雷术拦水兵"
        signature = i, phase, weapon, bars, hp, visible is not None
        enemies = incoming(combat, motion, feet, side, spear, visible=visible)
        if not enemies:
            return
        if mixed:
            # A lone spear with two bars can keep one for Gan Ning. Require
            # a rider and an archer in the hit lane before spending the other.
            # The down input moves our own feet during the command.
            lane = 48 if req and req[1] == f-1 else 20
            roles = {combat[k]["role"] for k in enemies
                     if abs(motion[k]["world_y"] - feet["world_y"]) <= lane}
            if not {53, 60}.issubset(roles):
                return
        if req and req[1] == f-1:
            start, _, identity, direction = req
            if (signature != identity or not enemies.intersection(self.targets)
                    or spear and side != (direction == LEFT)):
                return
        else:
            if f < self.retry:
                return
            start, direction = f, LEFT if side else RIGHT
            self.retry = f + (236 if spear else 280)
            self.targets = tuple(sorted(enemies))
        key = motion_key(command, direction, f-start)
        if key is not None:
            self.request = start, f, signature, direction
            return i, key, label
