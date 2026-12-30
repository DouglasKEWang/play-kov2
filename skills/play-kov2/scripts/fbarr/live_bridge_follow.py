"""Time the first spear dive and one bounded follow-up after a verified Zhang He tap."""
if __package__:
    from .pgm import LEFT, RIGHT, UP, DOWN, A, B
    from .reactions import face_left
else:
    from pgm import LEFT, RIGHT, UP, DOWN, A, B
    from reactions import face_left


PHOENIX = "子龙朱雀"
FORMATION = "八阵图"
TEAM = ((1, 5, "0x024C"), (2, 11, "0x0243"))


def _ready(s, m, one=2, two=2, *, last_spear=False, recovering=False):
    pair = s.get("players") or {}
    if set(pair) != {1, 2} or not all(pair.values()):
        return False
    # Mixed stocks are only eligible after the last-life spear's verified tap.
    lives = pair[1].get("lives_with_current")
    expected = 1 if last_spear else lives
    return lives in (1, 2) and pair[2].get("lives_with_current") == expected and all(
        p and p.get("character_id") == hero and p.get("weapon_id_hint") == weapon
        and p.get("panel_closed")
        and p.get("position_valid") and not p.get("pose_hint")
        and type(p.get("gauge_full")) is int and (one if i == 1 else two) <= p["gauge_full"] <= 5
        and m[35+i]["mode"] == (6 if recovering and i == 2 else 2)
        and not m[35+i]["vertical_offset"]
        for i, hero, weapon in TEAM for p in (pair[i],))


def _alone(s, c, m, *, lifting, landing=False, finishing=False):
    boss = s.get("boss") or {}
    if ((s.get("chapter"), s.get("phase_byte")) != (3, 1)
            or s.get("section_signal") not in ((4, 5) if finishing else (4,))
            or boss.get("name") != "张郃" or boss.get("slot") not in (1, None)
            or any(s.get(k) for k in ("prompt", "transition", "second_boss", "pause_combat",
                                      "position_suspended", "horse_race"))
            or any(not p or p.get("open_panel") or p.get("form_hint")
                   for p in (s.get("players") or {}).values())
            or any(c.get(i, {}).get("role") == 41 and c[i].get("hp") for i in range(29, 36))):
        return False
    for n, role in ((28, 32), (36, 5), (37, 13)):
        person = c.get(n, {})
        if (person.get("role") != role or person.get("form") != role
                or (person.get("hp") or 0) <= int(n == 28)
                or any(type(m.get(n, {}).get(k)) is not int
                       for k in ("mode", "world_x", "world_y", "vertical_offset"))):
            return False
    # Old offscreen soldier slots retain HP. Visible soldiers and a live
    # flanking attack matter. A stone-bound extra cannot swing at this time.
    for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
        slot = e.get("slot")
        if type(slot) is not int or not 1 <= slot <= 8:
            return False
        if (slot != 1 and (c.get(27+slot, {}).get("hp", 2) or 0) > 1
                and m.get(27+slot, {}).get("mode") != 12):
            other = m.get(27+slot, {})
            # A falling soldier at the far edge can drift offscreen before
            # Zhang He lands. Wait only. The recast still needs a clear lane.
            if (landing and e in s.get("edge_attacks", ()) and other.get("mode") == 8
                    and type(other.get("world_x")) is int
                    and other["world_x"] - max(m[j]["world_x"] for j in (36, 37)) > 260):
                continue
            # A distant entrant may appear during the lift. Only wait for
            # it to freeze. Never use this exception to start the formation.
            if (lifting and e in s.get("edge_attacks", ()) and other.get("mode") == 2
                    and type(other.get("world_x")) is int and (s.get("effects") or {}).get("bagua")
                    and min(abs(other["world_x"] - m[j]["world_x"]) for j in (36, 37)) > 240):
                continue
            return False
    return True


class Follow:
    # Restored pilots can contain a placeholder instance with no attributes.
    stage = casting = last = origin = None
    high = grounded = False
    buffered = None
    early = False

    def __init__(self):
        self.stage = self.casting = self.last = self.origin = None
        self.buffered, self.early = None, False

    def _release(self):
        self.stage = self.casting = None
        self.buffered, self.early = None, False

    def _buffer(self, f, s, c, m, relay, busy):
        """Start ↓ during tap recovery. The relay still owns the first dive."""
        tap = relay.stage == "血赵云点 A 弹飞"
        if tap:
            if (relay.name != "张郃" or relay.slot != 1 or not relay.paid or relay.side != LEFT
                    or f - relay.tap != 28 or relay.hit != relay.tap + 6 or relay.tap_hp != 704):
                return
        elif self.buffered is None or relay.launch != self.buffered or f - self.buffered != 4:
            return
        lift = (s.get("effects") or {}).get("bagua") or {}
        safe = (not busy and s.get("sprites") and not s.get("hit_lanes") and not s.get("edge_attacks")
                and _alone(s, c, m, lifting=False)
                and c[28]["hp"] == 696 and s["boss"].get("slot") == 1
                and any(t.get("slot") == 1 and t.get("is_boss") for t in s.get("enemies", ()))
                and _ready(s, m, two=4, last_spear=True, recovering=tap)
                and face_left(s, s["players"][2]) is True
                and 260 <= (lift.get("stone_ticks") or 0) <= 282
                and m[28]["mode"] == 8 and m[28]["vertical_offset"] == (-60 if tap else -64)
                and 15 <= m[37]["world_x"] - m[28]["world_x"] <= 70
                and 5 <= m[37]["world_y"] - m[28]["world_y"] <= 8)
        if not safe:
            if not tap:
                relay.cancel()
                self._release()
                return (0, 0), "收招或目标变化，取消子龙朱雀"
            return
        if tap:
            self.buffered = f
            relay.stage, relay.launch, relay.until, relay.launch_hp = PHOENIX, f, f + 108, c[28]["hp"]

    def _cast(self, f, seat, name, s, hp):
        self.casting = seat, f, name, 1
        self.bars = s["players"][seat]["gauge_full"]
        self.hp = hp

    def _keys(self, f, s, m, visible, hp):
        seat, start, name, _ = self.casting
        age = f - start
        if age == 4:
            if (not visible or hp != self.hp
                    or not _ready(s, m, one=1 if self.stage == "finish" else 2, last_spear=self.early)
                    or s["players"][seat]["gauge_full"] != self.bars):
                return self._release()
            # Recheck immediately before B. Four frames can change the
            # target, leave a soldier free to attack, or spend the reserve.
            if seat == 1 and (m[28]["mode"] != 8 or m[28]["vertical_offset"]
                              or s.get("edge_attacks") or s.get("hit_lanes")
                              or (s.get("effects") or {}).get("bagua")):
                return self._release()
        key = (UP if age < 4 else DOWN | B) if seat == 1 else (DOWN if age < 4 else UP | B)
        return ((key, 0) if seat == 1 else (0, key)), name + "追击张郃"

    def poll(self, f, s, combat, motion, relay, *, busy=False):
        if self.last is not None and f < self.last:
            self.__init__()
        if self.stage is None and (relay.stage == "血赵云点 A 弹飞"
                                   or relay.stage == PHOENIX and self.buffered == f - 4):
            return self._buffer(f, s, combat, motion, relay, busy)
        if self.stage is None and relay.stage != PHOENIX:
            return
        # The normal relay handles the airborne frames (including a missing
        # portrait). Evaluate the landing only once the dive can have ended.
        if (self.stage is None and self.buffered is not None and self.buffered == relay.launch
                and f < self.buffered + 105):
            return
        if busy or self.stage is not None and f != self.last + 1:
            return self._release()
        waiting = self.stage == "lift" and self.casting is None
        # The bridge can advance to section 5 during the last confirmed
        # rebound. Never use this allowance to start a new combination.
        finishing = (self.early and (self.stage == "finish" or self.stage == "tap"
                     and (combat.get(28, {}).get("hp") or 999) < self.hp))
        if not _alone(s, combat, motion, lifting=waiting,
                      landing=self.early and self.stage == "land", finishing=finishing):
            return self._release()
        self.last = f
        target, caster, spear = (motion[i] for i in (28, 36, 37))
        dx = target["world_x"] - spear["world_x"]
        dy = spear["world_y"] - target["world_y"]
        mode, z = target["mode"], target["vertical_offset"]
        hp = combat[28]["hp"]
        visible = s["boss"].get("slot") == 1 and any(
            t.get("slot") == 1 and t.get("is_boss") for t in s.get("enemies", ()))
        lift = (s.get("effects") or {}).get("bagua") or {}
        ticks = lift.get("stone_ticks") or 0
        if self.stage is None:
            # The spear has landed to the left after a multi-hit dive.
            # A one-hit graze leaves Zhang He too healthy for this finish.
            early = self.buffered is not None and self.buffered == relay.launch
            if (relay.name != "张郃" or not relay.paid or not relay.connected
                    or relay.hit is None or relay.launch == self.origin
                    or not 105 <= f - relay.launch <= 107 or relay.launch_hp - hp < 175
                    or not 320 <= hp <= 465 or mode != 12
                    or not visible or s.get("edge_attacks")):
                return
            if early:
                if (relay.launch_hp - hp != 354 or not 19 <= -z <= 24 or not 162 <= ticks <= 175
                        or not 35 <= dx <= 70 or not 5 <= dy <= 8
                        or not _ready(s, motion, two=3, last_spear=True, recovering=True)):
                    return
            elif (not (17 <= -z <= 21 or 25 <= -z <= 28)
                  or not 136 <= ticks <= 142 or not 30 <= dx <= 56 or not 2 <= dy <= 8
                  or not _ready(s, motion, two=3)):
                return
            self.early = early
            self.origin, self.high = relay.launch, -z >= 25
            self.stage, self.start = ("rebound" if early else "retreat"), f
            self.health = combat[36]["hp"], combat[37]["hp"]
            relay.cancel()
        if f - self.start > 620 or self.health != (combat[36]["hp"], combat[37]["hp"]):
            return self._release()
        if self.casting:
            if f - self.casting[1] < 8:
                return self._keys(f, s, motion, visible, hp)
            self.casting = None

        if self.stage == "rebound":
            # Six hits finish later in the dive. Follow the second rise,
            # not a fixed delay: the two observed peaks differ by six frames.
            age = f - self.start
            if (not visible or mode != 12 or not 73 <= ticks <= 175 or hp != 342
                    or dx > 136 or abs(dy) > 12 or age > 96):
                return self._release()
            if age < 70 or -z < 27:
                step = LEFT if dx < 124 else 0
                if dy > 1 and age < 16:
                    step |= UP
                return (0, step), "血赵云等张郃第二次上浮"
            if -z == 27:
                return (0, RIGHT), "转身对准张郃"
            if (z != -28 or not 98 <= dx <= 114 or abs(dy) > 3 or s.get("hit_lanes")
                    or not _ready(s, motion, two=3, last_spear=True)
                    or face_left(s, s["players"][2]) is not False):
                return self._release()
            self.stage, self.dive = "dive", f
            self._cast(f, 2, PHOENIX, s, hp)
            return self._keys(f, s, motion, visible, hp)

        if self.stage == "retreat":
            # At the end of a four-hit dive Zhang He can be near the top
            # or the bottom of a bob. The high start needs another half
            # cycle. Check his height again before committing the next bar.
            launch = 73 if self.high else 105
            if not visible or mode != 12 or dx > 136 or abs(dy) > 12 or ticks < launch:
                return self._release()
            if ticks > launch + 3:
                step = LEFT if dx < 124 else 0
                if dy > 1 and f - self.start < 4:
                    step |= UP
                return (0, step), "血赵云退至八阵图外侧"
            if ticks > launch:
                return (0, RIGHT), "转身对准张郃"
            low, high = (26, 29) if self.high else (18, 22)
            if (not 98 <= dx <= 132 or abs(dy) > 6 or not low <= -z <= high
                    or not _ready(s, motion, two=3) or s.get("edge_attacks")
                    or face_left(s, s["players"][2]) is not False):
                return self._release()
            self.stage, self.dive = "dive", f
            self._cast(f, 2, PHOENIX, s, hp)
            return self._keys(f, s, motion, visible, hp)

        if self.stage == "dive":
            age = f - self.dive
            if age < 99:
                if age > 65 and hp >= self.hp:
                    return self._release()
                return (0, 0), "核对子龙朱雀伤害和落点"
            if (self.hp - hp < 170 or not 160 <= hp <= 244
                    or not _ready(s, motion, last_spear=self.early)
                    or s["players"][2]["gauge_full"] != self.bars - 1 or not visible):
                return self._release()
            self.stage, self.landed = "land", f
            self.grounded = mode == 8 and (not z or self.early and -5 <= z <= 0) and not lift
            self.landing = None

        # Reopen only for a clean, grounded finish. Leave one bar on both seats.
        if self.stage == "land":
            age = f - self.landed
            if age > 125 or not visible or mode not in (8, 12) or not 160 <= hp <= 244:
                return self._release()
            # When the lift expired during the dive the spear can back
            # away from the actual landing spot. Otherwise allow for drift.
            steps, gap = (25, 65) if self.grounded else (16, -14)
            if self.early and not self.grounded:
                steps, gap = 18, -8
            if age < steps + 3:
                key = LEFT if age < steps and dx < gap else RIGHT
                return (RIGHT if age < 3 else 0, key), "错开落点，等张郃着地"
            if lift or mode != 8 or z:
                self.landing = None
                return (0, 0), "等八阵图消失和张郃落地"
            if self.landing is None:
                self.landing = f
            if f - self.landing < 4:
                return (0, 0), "确认张郃倒地"
            if (not 48 <= dx <= 82 or abs(dy) > 7 or not _ready(s, motion, last_spear=self.early)
                    or abs(target["world_x"] - caster["world_x"]) > 140
                    or abs(target["world_y"] - caster["world_y"]) > 20
                    or s.get("edge_attacks") or s.get("hit_lanes")):
                return self._release()
            self.stage, self.recast = "lift", f
            self._cast(f, 1, FORMATION, s, hp)
            return self._keys(f, s, motion, visible, hp)

        if self.stage == "lift":
            age = f - self.recast
            if age > 215 or age > 70 and not lift:
                return self._release()
            # On this knockdown the second lift rises offscreen. The spear
            # needs a low, steady target again before starting the rebound.
            if age < 199 or not visible or mode != 12 or not -24 <= z <= -12:
                return (0, 0), "等张郃降到枪尖高度"
            if (not _ready(s, motion, one=1, last_spear=self.early)
                    or s["players"][1]["gauge_full"] != self.bars - 1
                    or not 48 <= dx <= 82 or abs(dy) > 8 or hp != self.hp):
                return self._release()
            self.stage, self.tap = "tap", f
        if self.stage == "tap":
            age = f - self.tap
            if age < 4:
                return (0, RIGHT | A), "血赵云点 A 弹飞张郃"
            if age > 60 or age > 26 and hp >= self.hp or not lift:
                return self._release()
            if age < 52 or mode != 8 or abs(z) > 10:
                return (0, 0), "确认点 A 命中和弹起位置"
            if (not visible or not _ready(s, motion, one=1, last_spear=self.early) or not 94 <= dx <= 144
                    or abs(dy) > 8 or hp > 236 or face_left(s, s["players"][2]) is not False):
                return self._release()
            self.stage, self.finish = "finish", f
            self._cast(f, 2, PHOENIX, s, hp)
            return self._keys(f, s, motion, visible, hp)
        age = f - self.finish
        if age >= 104 or age >= 65 and hp >= self.hp:
            return self._release()
        return (0, 0), "核对张郃实血，保留各自最后一格气"
