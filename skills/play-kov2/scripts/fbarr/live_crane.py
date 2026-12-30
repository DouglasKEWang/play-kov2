"""Blood Zhao Yun can contest a diving crane before its health panel appears."""
if __package__:
    from . import live_throw as throw
    from .live_moves import motion_key
    from .pgm import LEFT, RIGHT
else:
    import live_throw as throw
    from live_moves import motion_key
    from pgm import LEFT, RIGHT


def _crane(s, combat, motion):
    """A stale, invisible infantry slot can remain after the river crossing."""
    if ((s.get("chapter"), s.get("chapter_signal"), s.get("phase_byte")) != (6, 6, 2)
            or s.get("section_signal") not in (4, 5) or s.get("second_boss")
            or (s.get("boss") or {}).get("name") not in (None, "左慈")):
        return
    slot = None
    for k in range(28, 36):
        actor = combat.get(k, {})
        if not actor.get("hp"):
            continue
        if actor.get("role") == 56 and not any(t.get("slot") == k-27 for t in s.get("enemies", ())):
            continue
        if slot is not None or actor.get("role") != 44 or not throw.positioned(motion.get(k, {})):
            return
        slot = k
    return slot


def refill(s, combat, motion, allow_menu):
    p, hero, actor = s.get("players", {}).get(2), motion.get(37, {}), combat.get(37, {})
    if (not p or set(s["players"]) != {2} or p.get("character_id") != 11
            or p.get("lives_with_current") != 1 or p.get("weapon_id_hint") != "0x0243"
            or p.get("form_hint") or p.get("gauge_full") != 0
            or actor.get("role") != 13 or actor.get("form") != 13
            or not 0 < (actor.get("hp") or 0) <= 16 or not throw.standing(p, hero)
            or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
            or any(s.get(k) for k in ("prompt", "transition", "pause_combat", "position_suspended"))
            or (throw.bag(p) or {}).get(throw.WATER) != 1
            or not allow_menu and p.get("hud_item_id") != throw.WATER):
        return
    slot = _crane(s, combat, motion)
    if slot is None:
        return
    foe = motion[slot]
    if (foe["mode"] in (2, 8) and foe["vertical_offset"] < -36
            and abs(foe["world_x"] - hero["world_x"]) >= 164):
        return throw.Aim(2, throw.WATER, "飞鹤远离，血赵云零气自饮神龙古水", 335)


_LABEL = {"236B": "日月双华拦截飞鹤", "28A": "大鹏展翅对空",
          "46B": "猛龙出闸抢到边线，再找对空机会"}


class Crane:
    """Commit only after observing the flying enemy approach on our lane."""
    def __init__(self):
        self.last = self.first = self.cast = None
        self.pair = self.at_edge = None

    def poll(self, f, s, combat, motion, player, hero):
        slot = _crane(s, combat, motion)
        if slot is None or combat[37]["hp"] > 16:
            self.cast = self.last = None
            if (self.first is not None and s["section_signal"] == 5 and combat[37]["hp"] <= 16
                    and (s.get("boss") or {}).get("name") in (None, "左慈")):
                return self._cover(f, s, combat, motion, player, hero)
            return
        foe = motion[slot]
        dx, dy = foe["world_x"] - hero["world_x"], foe["world_y"] - hero["world_y"]
        z, bars = foe["vertical_offset"], player.get("gauge_full")
        before = self.last
        self.last = f, slot, foe["world_x"], abs(dx), combat[37]["hp"]
        same = before and before[:2] == (f-1, slot) and before[4] == combat[37]["hp"]
        if self.first is None:
            if not (same and before[3] > abs(dx) and abs(foe["world_x"] - before[2]) > 4
                    and foe["mode"] == 3 and -84 < z < -32 and 150 <= abs(dx) <= 350
                    and abs(dy) <= 20 and type(bars) is int and bars > 0):
                return
            self.first = f
            self.cast = f, "236B", LEFT if dx < 0 else RIGHT
        elif self.cast and not same and f-self.cast[0] < 10:
            self.cast = None
        if self.cast and 0 <= f-self.cast[0] < 10:
            start, move, side = self.cast
            key = motion_key(move, side, f-start)
            if key is not None:
                return key, _LABEL[move]
        if (f-self.first <= 26 or self.cast and f-self.cast[0] < 19 or abs(dx) > 210
                or abs(dy) > 14 or foe["mode"] not in (2, 3, 8) or z > -36):
            return
        # Interrupt the opening rush. Once Zuo Ci starts summoning, the
        # regular launcher reaches him while keeping gauge for the next pack.
        use_bar = s["section_signal"] == 4 and type(bars) is int and bars > 0
        move, side = ("236B" if use_bar else "28A"), (LEFT if dx < 0 else RIGHT)
        # 猛龙 does not hit level flight here. Reposition underneath
        # a nearly cornered target, leaving at least one bar in reserve.
        cx = (s.get("camera") or {}).get("x")
        if (s["section_signal"] == 5 and getattr(self, "pair", None) and self.pair[-1]
                and type(cx) is int and foe["world_x"] - cx >= 384 and 80 <= dx <= 136
                and foe["mode"] in (2, 3) and z == -85 and abs(dy) <= 8
                and type(bars) is int and bars >= 2):
            if getattr(self, "at_edge", None) is None:
                self.at_edge = combat[slot]["hp"]
            elif combat[slot]["hp"] < self.at_edge and foe["mode"] == 2:
                move = "46B"
                self.at_edge = 0
        self.cast = f, move, side
        return motion_key(move, side, 0), _LABEL[move]

    def _cover(self, f, s, combat, motion, player, hero):
        """子龙朱雀 can cover the summoned barrel and the flying target together."""
        visible = {e.get("slot") for e in s.get("enemies", ())}
        occupied = [k for k in range(28, 36) if combat.get(k, {}).get("hp")
                    and (combat[k].get("role") != 56 or k-27 in visible)]
        if len(occupied) != 2 or not all(throw.positioned(motion.get(k, {})) for k in occupied):
            return
        slots = {combat[k].get("role"): k for k in occupied}
        if set(slots) != {44, 65}:
            return
        boss, wood = motion[slots[44]], motion[slots[65]]
        dx, dy = boss["world_x"]-hero["world_x"], boss["world_y"]-hero["world_y"]
        bx, by = wood["world_x"]-hero["world_x"], wood["world_y"]-hero["world_y"]
        hp, bars = combat[37]["hp"], player.get("gauge_full")
        if (type(bars) is not int or not 2 <= bars <= 5 or abs(dx) > 305 or abs(dy) > 36
                or abs(bx) > 160 or abs(by) > 24):
            return
        if getattr(self, "pair", None) is None:
            if (wood["mode"] != 1 or wood["vertical_offset"] >= -85 or abs(bx) > 100
                    or bx*dx <= 0 or abs(dx) > 200):
                return
            self.pair = f, hp, bars, False
        start, health, initial, second = self.pair
        if hp != health or not 0 <= f-start <= 500:
            return
        if (not second and bars == initial - 1 and f-start > 65 and bx*dx > 0
                and combat[slots[65]]["hp"] <= 64 and wood["mode"] == 8):
            self.pair = f, hp, bars, True
            start, initial = f, bars
        if bars == initial:
            key = motion_key("28B", LEFT if dx < 0 else RIGHT, f-start)
            if key is not None:
                return key, "木桶兵与左慈同侧，血赵云子龙朱雀对空"
