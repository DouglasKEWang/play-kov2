"""Intercept Gan Ning's jump, level slash or upper-deck approach with sword and spear."""
if __package__:
    from .live_moves import motion_key
    from .live_huarong import _Seal
    from .live_throw import GOLD, LOTUS, SMOKE, bag, positioned
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
    from .solo_nanjun import walk
else:
    from live_moves import motion_key
    from live_huarong import _Seal
    from live_throw import GOLD, LOTUS, SMOKE, bag, positioned
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from reactions import face_left
    from solo_nanjun import walk


def _ready(s, c, m):
    if (s.get("chapter"), s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal")) != (4, 4, 9, 4):
        return False
    if s.get("second_boss") or any(c.get(k, {}).get("hp") for k in (38, 39)):
        return False
    for k, role in ((28, 35), (36, 5), (37, 13)):
        a = c.get(k, {})
        if not a.get("hp") or a.get("role") != role or a.get("form") != role or not positioned(m.get(k, {})):
            return False
    return True


def _opening(s, c, m, *, high=False, level=False):
    if not s.get("timer_hint") or s.get("pause_combat"):
        return False
    for i, hero, weapon in ((1, 5, "0x0262"), (2, 11, "0x0243")):
        p = (s.get("players") or {}).get(i, {})
        b = m[35+i]
        if (level or c[37]["hp"] > 16) and (p.get("gauge_full") or 0) < 2:
            return False
        if (p.get("character_id") != hero or p.get("form_hint") or not p.get("gauge_full")
                or p.get("weapon_id_hint") != weapon or not p.get("position_valid")
                or not p.get("panel_closed") or not p.get("lives_with_current")
                or b["mode"] != 2 or b["vertical_offset"] or b["world_y"] < (196 if level else 207 if high else 240)):
            return False
    a, b, g = m[36], m[37], m[28]
    if level:
        # An on-foot slash begins closer to the team than the upper jump.
        # Move both seats into range together, without steering up into it.
        return (c[28]["hp"] == 704 and g["mode"] == 3 and not g["vertical_offset"]
                and 196 <= g["world_x"]-a["world_x"] <= 221 and 200 <= g["world_y"] <= 221
                and 0 <= a["world_x"]-b["world_x"] <= 42 and abs(a["world_y"]-b["world_y"]) <= 16
                and max(abs(u["world_y"]-g["world_y"]) for u in (a, b)) <= 12)
    if high:
        # Gan Ning can jump from the upper lane before the team gets to
        # the old lower-edge mark. Check the actual takeoff and approach.
        return (c[28]["hp"] == 704 and g["mode"] == 3 and not g["vertical_offset"]
                and 230 <= g["world_x"]-a["world_x"] <= 270 and 210 <= g["world_y"] < 232
                and abs(a["world_x"]-b["world_x"]) <= 22 and abs(a["world_y"]-b["world_y"]) <= 14
                and abs(a["world_y"]-g["world_y"]) <= 16)
    return ((c[37]["hp"] <= 16 or min(a["world_x"], b["world_x"]) >= 625)
            and c[28]["hp"] == 704 and g["mode"] == 2 and not g["vertical_offset"]
            and 230 <= g["world_x"]-a["world_x"] <= 255 and g["world_y"] >= 232
            and abs(a["world_x"]-b["world_x"]) <= 22)


def _walk_in(s, c, m, *, released=False):
    """A low-HP pair can meet a walking Gan Ning before he draws his blade."""
    foe, a, b = m[28], m[36], m[37]
    team = s.get("players") or {}
    if (not s.get("timer_hint") or s.get("pause_combat")
            or c[28]["hp"] != 704 or foe["mode"] != 2 or foe["vertical_offset"]
            or not 150 <= foe["world_y"] <= 188 or c[36]["hp"] > 40 or c[37]["hp"] > 20):
        return False
    # A ship guard can still be walking in far behind Gan Ning.
    for e in s.get("edge_attacks", ()):
        if (e.get("slot") != 2 or c.get(29, {}).get("role") != 63 or m.get(29, {}).get("mode") != 2
                or not positioned(m[29]) or m[29]["world_x"] - a["world_x"] < 260):
            return False
    for i, hero, weapon in ((1, 5, "0x0262"), (2, 11, "0x0243")):
        p = team.get(i) or {}
        if (p.get("character_id") != hero or p.get("weapon_id_hint") != weapon or p.get("form_hint")
                or p.get("open_panel") or not p.get("panel_closed") or not p.get("position_valid")
                or p.get("lives_with_current") not in ((1, 2) if i == 1 else (1,))
                or m[35+i]["mode"] != 2 or m[35+i]["vertical_offset"]):
            return False
    fan, spear = team[1].get("gauge_full"), team[2].get("gauge_full")
    if fan not in (2, 3, 4, 5) or spear not in (1, 2, 3, 4, 5) or fan+spear < 4:
        return False
    dx, dy = foe["world_x"] - a["world_x"], a["world_y"] - foe["world_y"]
    return (0 <= a["world_x"] - b["world_x"] <= 14 and abs(a["world_y"] - b["world_y"]) <= 10
            and 40 <= dy <= 50 and (102 if released else 118) <= dx <= (128 if spear == 1 else 132))


class SwordStern:
    """Issue one paired launch. Reserve a second solo hold for a lethal wake-up."""

    upper = level = False
    wall = recast = floating = touched = follow = None
    release = extra = None
    walking = blades = pinned_once = short_landing = False
    muster = dodge = None
    approach = from_right = delayed = False
    release_muster = None
    claim = clear = None
    turned_back = False
    diver = flanker = None
    crossing = None

    def _sidestep(self, f, s, c, m):
        """A rear guard can jump through both heroes while the sword recovers."""
        if (s.get("chapter") != 4 or s.get("section_signal") != 4 or s.get("boss")
                or c.get(28, {}).get("role") == 35 or s.get("pause_combat")
                or set(s.get("players") or {}) != {1, 2}):
            return
        for seat, hero, role, weapon in ((1, 5, 5, "0x0262"), (2, 11, 13, "0x0243")):
            p, actor = s["players"][seat], c.get(35+seat, {})
            if (p.get("weapon_id_hint") != weapon or p.get("character_id") != hero
                    or p.get("open_panel") or p.get("form_hint") or not actor.get("hp")
                    or actor.get("form") != role or not positioned(m.get(35+seat, {}))):
                return
        a, b = m[36], m[37]
        if (self.flanker is None and a["world_x"] >= 820 and b["world_x"]-a["world_x"] > 60
                and a["mode"] == b["mode"] == 2 and not (a["vertical_offset"] or b["vertical_offset"])):
            for j in range(28, 36):
                e = m.get(j, {})
                if (c.get(j, {}).get("role") == 63 and 0 < (c[j].get("hp") or 0) <= 55
                        and positioned(e) and e["mode"] == 2 and 35 <= e["world_x"]-b["world_x"] <= 110
                        and 0 <= e["world_y"]-b["world_y"] <= 22):
                    self.flanker = f
                    break
        if self.flanker is not None and 0 <= f-self.flanker < 16:
            age = f-self.flanker
            return (motion_key("236A", RIGHT, age) or 0, motion_key("28A", RIGHT, age) or 0), "船尾伏兵回头，剑枪迎击"
        if self.diver is None:
            if not (a["world_y"] < b["world_y"] < 196 and a["world_x"]-b["world_x"] >= 45):
                return
            for j in range(28, 36):
                e = m.get(j, {})
                if (c.get(j, {}).get("role") == 63 and c[j].get("hp") == 75 and positioned(e)
                        and e["mode"] == 3 and 185 <= b["world_x"]-e["world_x"] <= 275
                        and abs(e["world_y"]-b["world_y"]) < 12):
                    self.diver = f, j
                    break
        if self.diver is not None:
            start, slot = self.diver
            if 0 <= f-start < (67 if m.get(slot, {}).get("mode") == 3 else 50):
                return (walk(a["world_x"], a["world_y"], 865, 232, 10, 3),
                        walk(b["world_x"], b["world_y"], 841, 232, 10, 3)), "双人下移，错开船尾伏兵的飞扑"

    def __init__(self):
        self.started = self.cast = self.lift = self.tap = self.bird = None
        self.chase = self.retreat = None
        self.turned = set()
        self.done = False

    def _hold(self, f, anchor):
        self.recast = self.cast = f
        self.anchor = anchor
        self.lift = self.tap = self.bird = self.chase = self.extra = None
        self.turned.clear()

    def rewards(self, f, s, c, m):
        """Stack the naval order on the sword user, leave a slot for the dragon."""
        if (s.get("section_signal") not in (4, 5) or c.get(28, {}).get("hp") or s.get("boss")
                or s.get("enemies") or s.get("edge_attacks")
                or set(s.get("players") or {}) != {1, 2}):
            return
        team = s["players"]
        for i, hero, role, weapon in ((1, 5, 5, "0x0262"), (2, 11, 13, "0x0243")):
            body, p = c.get(35+i, {}), team[i]
            if (p.get("character_id") != hero or p.get("form_hint") or p.get("weapon_id_hint") != weapon
                    or not body.get("hp") or body.get("role") != role or body.get("form") != role
                    or not positioned(m.get(35+i, {})) or p.get("open_panel") not in (None, "items")):
                return
        if any(c.get(j, {}).get("hp") for j in (38, 39)) or team[1].get("open_panel"):
            return
        if self.clear and not self.clear.done:
            # Opening the inventory hides the camera and world drops.
            # Let the selector verify the slot before asking for B+C.
            return self._discard(f, s, team[2], m[37])
        if s.get("pause_combat"):
            return
        first, second = bag(team[1]), bag(team[2])
        cam = s.get("camera") or {}
        cx, cy = cam.get("x"), cam.get("y")
        if not first or not second or type(cx) is not int or type(cy) is not int:
            return
        drops = {d.get("item_id") or d.get("kind"): d for d in s.get("drops", ())
                 if type(d.get("center_x")) is int and type(d.get("lane_y")) is int}
        naval, dragon = "0x0223", "0x0212"
        if self.claim is None:
            if (not first.get(naval) or naval not in drops and first[naval] < 2
                    or dragon not in drops or second.get(dragon) or team[2].get("open_panel")):
                return
            # The order can be picked up while the last guard is leaving.
            # The dragon still needs its own slot after the guard disappears.
            self.claim = f, first[naval] if naval in drops and first[naval] < 3 else 0
            self.last_pick = {}
        since, original = self.claim
        if not 0 <= f-since < 256:
            return
        if len(second) == 8 and dragon in drops and not second.get(dragon) and self.clear is None:
            code = GOLD if second.get(GOLD) else min((k for k in (SMOKE, LOTUS) if second.get(k)),
                                                    key=second.get, default=None)
            if code is None:
                return
            self.clear = _Seal(f, code, second[code], once=True)
            return self._discard(f, s, team[2], m[37])
        if team[2].get("open_panel") or len(second) == 8 and not second.get(dragon):
            return
        stacked = first.get(naval, 0) > original
        writ = drops.get("seal_refill") if any(k in first for k in ("0x0230", "0x0233", "0x023A")) else None
        goals = (writ if stacked else drops.get(naval), None if second.get(dragon) else drops.get(dragon))
        if not any(goals):
            return
        together = (all(goals) and abs(goals[0]["center_x"]-goals[1]["center_x"]) < 24
                    and abs(goals[0]["lane_y"]-goals[1]["lane_y"]) < 18)
        keys = []
        for seat, target in enumerate(goals, 1):
            b = m[35+seat]
            if target is None or b["mode"] != 2 or b["vertical_offset"]:
                keys.append(0)
                continue
            dx, dy = cx+target["center_x"]-b["world_x"], cy+target["lane_y"]-b["world_y"]
            if together and seat == 2:
                # The writ and dragon may land inside the same pickup radius.
                # Approach from the outside while Kongming holds his A input.
                dx += -7 if target["center_x"] < goals[0]["center_x"] else 7
            key = walk(0, 0, dx, dy, 7, 2)
            if abs(dx) <= 8 and abs(dy) <= 3:
                key = 0
                if not (together and seat == 1) and f-self.last_pick.get(seat, -10) > 7:
                    key = A
                    self.last_pick[seat] = f
            keys.append(key)
        return tuple(keys), "普通孔明叠水兵策、取军令状，血赵云拿青龙神器"

    def _discard(self, f, s, p, body):
        key = self.clear.poll(f, s, 2, p, body)
        if key == D:
            # Only a closed wheel shows both the selected stack and the floor.
            # Do not drop an entire stack on the strength of an earlier sighting.
            stock = bag(p)
            visible = any(d.get("item_id") == "0x0212" and type(d.get("center_x")) is int
                          and type(d.get("lane_y")) is int for d in s.get("drops", ()))
            if not visible or not stock or len(stock) != 8 or "0x0212" in stock:
                self.clear.done, self.clear.sent = True, None
                return (0, 0), "青龙落点或背包已变化，保留投掷物"
        name = {GOLD: "金珠", SMOKE: "烟雾弹", LOTUS: "铁莲花"}[self.clear.code]
        return (0, B | C if key == D else key), f"甘宁掉下青龙神器，血赵云先丢{name}腾格"

    def _meet(self, f, s, c, m):
        """Leave the obscured bottom corner together. Never cast on blind feet."""
        team = s.get("players") or {}
        if (c[28]["hp"] != 704 or set(team) != {1, 2} or s.get("prompt") or s.get("transition")
                or s.get("position_suspended") or not 520 <= m[36]["world_x"] <= 760):
            return
        for seat, hero, weapon in ((1, 5, "0x0262"), (2, 11, "0x0243")):
            p, body = team[seat], m[35+seat]
            if (p.get("character_id") != hero or p.get("form_hint") or p.get("weapon_id_hint") != weapon
                    or not p.get("panel_closed") or p.get("open_panel") or not p.get("lives_with_current")
                    or (p.get("gauge_full") or 0) < 2 or body["mode"] != 2 or body["vertical_offset"]):
                return
        foe, a, b = m[28], m[36], m[37]
        x, y, mode = foe["world_x"], foe["world_y"], foe["mode"]
        dx = x-a["world_x"]
        obscured = s.get("pause_combat") or not s.get("timer_hint")
        if self.muster is None:
            # The rear guard's dive can leave both seats against the top
            # rail. Join below the incoming leap instead of chasing it.
            above = (not obscured and 154 <= a["world_y"] <= b["world_y"] <= 208
                     and 212 <= y <= 226 and 0 <= a["world_x"]-b["world_x"] <= 56)
            if (mode != 1 or foe["vertical_offset"] >= 0 or dx < -86
                    or not above and min(a["world_y"], b["world_y"]) < 232
                    or abs(a["world_x"]-b["world_x"]) > 90):
                return
            if obscured and (dx < 130 or abs(a["world_x"]-b["world_x"]) > 24):
                return
            self.muster = f
            self.delayed = bool(above or obscured or dx >= 120)
        if not 0 <= f-self.muster <= 200 or mode not in (1, 2, 3) or mode != 1 and dx < 85:
            return
        if not obscured and self.approach:
            if (85 <= dx <= (205 if mode == 3 else 176) and max(abs(body["world_y"]-y) for body in (a, b)) <= 45
                    and abs(a["world_x"]-b["world_x"]) <= 64):
                if a["world_y"] > 215 and self.release_muster is None:
                    self.release_muster = f
                if self.release_muster is not None and f-self.release_muster < 3:
                    return (0, 0), "先松开上方向，确认八阵图起手"
                self.started = self.cast = f
                self.anchor = a["world_x"]
                self.upper = True
                return
        # Coming down from the upper rail the spear can arrive a step
        # after Gan Ning draws his blade. Hold him before he crosses us.
        drawing = mode == 3 and a["world_y"] <= 208 and b["world_y"] >= 220
        if ((mode == 2 or drawing) and y <= 222 and a["world_x"] >= 660 and b["world_x"] >= 654
                and abs(a["world_x"]-b["world_x"]) <= 24 and dx >= 205
                and (self.delayed or team[2]["gauge_full"] == 2)):
            self.approach = True
        if self.approach:
            return tuple((UP if body["world_y"] > 218 else 0)
                         | (RIGHT if body["world_x"] < 679 else 0) for body in (a, b)), "甘宁沿中路接近，剑枪一起移出下沿"
        return tuple(walk(body["world_x"], body["world_y"], tx,
                          224 if body["world_x"] < tx-45 else 247, 2, 1)
                     for body, tx in ((a, 665), (b, 659))), "甘宁跃入船尾，剑枪先在下路合流"

    def _wake(self, f, s, c, m):
        """After a confirmed launch, use the opposite side of the wall on wake-up."""
        z, a, b = m[28], m[36], m[37]
        x, y = z["world_x"], z["world_y"]
        if self.dodge is None:
            if (self.bird is None or self.recast is not None or self.level or self.walking
                    or not 1 < c[28]["hp"] <= 370 or z["mode"] != 8 or y < 200
                    or c[28]["hp"] > 330 and z["vertical_offset"]
                    or not (x <= 515 or 1000 <= x <= 1140)
                    or max(abs(u["world_x"]-x) for u in (a, b)) > (115 if x >= 1000 else 130)
                    or x <= 515 and (a["mode"] != 2 or b["mode"] not in (2, 3, 6))):
                return
            self.from_right = x >= 1000
            team = s.get("players") or {}
            if ((team.get(1, {}).get("gauge_full") or 0) < 2
                    or (team.get(2, {}).get("gauge_full") or 0) < (1 if self.from_right else 2)):
                return
            self.dodge = f
        if (f-self.dodge > 240 or a["mode"] == 8 or b["mode"] == 8
                or not 1 < c[28]["hp"] <= 370):
            self.done = True
            return
        if self.from_right:
            ready = min(y-u["world_y"] for u in (a, b)) > 9 and x-max(a["world_x"], b["world_x"]) >= 70
            keys = tuple((LEFT if x-u["world_x"] < 70 else 0) | (UP if y-u["world_y"] < 21 else 0)
                         for u in (a, b))
            # A fast wake-up on the lower lane can beat the second
            # 八阵图. Let the jump pass overhead, then catch his landing.
            if (self.crossing is None and ready and z["mode"] == 3 and y >= 210
                    and f-self.cast < 450 and x-a["world_x"] >= 100):
                self.crossing = f
            if self.crossing is not None and f-self.crossing < 24 and z["mode"] == 3:
                if z["vertical_offset"] <= -60 and x <= a["world_x"]-10:
                    self.from_right = False
                    ready = True
                elif f-self.crossing < 8 or z["vertical_offset"] < 0:
                    return (0, 0), "甘宁提前起跳，等他跃到剑枪左边再接八阵图"
        else:
            ready = y-a["world_y"] >= 12 and z["vertical_offset"] <= 0 and x-a["world_x"] >= -145
            keys = tuple((RIGHT if u["world_x"] < 620 else 0) | (UP if y-u["world_y"] < 24 else 0)
                         for u in (a, b))
        if (not ready or z["mode"] != 3 or a["mode"] != 2 or b["mode"] != 2
                or s.get("pause_combat") or not s.get("timer_hint")
                or not all((s.get("players") or {}).get(i, {}).get("gauge_full") for i in (1, 2))):
            return keys, "甘宁靠墙倒地，两席错开起身刀线"
        self._hold(f, a["world_x"])
        self.dodge = None
        self.upper = False

    def poll(self, f, s, c, m):
        if self.done:
            return
        if not _ready(s, c, m):
            if self.started is None:
                return self._sidestep(f, s, c, m)
            return
        # A hit flash occasionally removes both portraits for one frame.
        # Never resume a partial meter command after losing observation.
        if self.started is not None and f != self.last + 1 and not (
                self.blades and self.tap is not None and f == self.last + 2 and f-self.tap >= 22) and not (
                f == self.last + 2 and self.bird is not None and f-self.bird > 9 and self.wall is None
                and (self.retreat is None or not 75 <= f-self.retreat < 91)):
            self.done = True
            return
        self.last = f
        team = s.get("players") or {}
        if self.started is None:
            self.level = _opening(s, c, m, level=True)
            self.upper = self.level or not self.approach and _opening(s, c, m, high=True)
            if not self.upper and not _opening(s, c, m):
                order = self._meet(f, s, c, m)
                if order is not None:
                    return order
                if self.cast is None:
                    if not _walk_in(s, c, m):
                        return
                    self.walking = self.upper = True
            self.started = f
            self.anchor = m[36]["world_x"]
        if any(p.get("open_panel") for p in team.values()) or not 0 <= f-self.started <= 1220:
            self.done = True
            return
        z, a, b = m[28], m[36], m[37]
        x, y, k, h = (z[name] for name in ("world_x", "world_y", "mode", "vertical_offset"))
        ax, ay = a["world_x"], a["world_y"]
        bx, by = b["world_x"], b["world_y"]
        if self.wall is not None:
            return self._wall(f, team, c, m)
        if self.muster is not None:
            order = self._wake(f, s, c, m)
            if order is not None or self.done:
                return order
        if self.walking and self.bird is not None and self.recast is None:
            # Wait for a real bounce after the sword's follow-up hits.
            # At the right edge the spear may have spent its only bar.
            bars = team.get(2, {}).get("gauge_full")
            grounded = (bars in (1, 2, 3, 4, 5) and not h and 100 <= x-ax <= 115)
            pinned = (bars == 0 and x >= 1120 and -6 <= h <= 0 and 78 <= x-ax <= 86)
            # When the first launch falls short of the rail, the next sword hit
            # sends Gan Ning across the remaining deck. Leave room to run after it.
            short = (bars == 0 and 990 <= x < 1050 and -6 <= h <= 0 and 80 <= x-ax <= 84
                     and team.get(1, {}).get("gauge_full") in (3, 4, 5))
            if (225 <= f-self.bird <= 305 and k == 8 and (short or x >= 1030 and (grounded or pinned))
                    and 315 <= c[28]["hp"] <= 350 and abs(y-ay) <= 5 and abs(y-by) <= 20
                    and 20 <= x-bx <= 46 and a["mode"] == b["mode"] == 2
                    and not a["vertical_offset"] and not b["vertical_offset"]
                    and not (s.get("effects") or {}).get("bagua")
                    and team.get(1, {}).get("gauge_full") in (1, 2, 3, 4, 5)
                    and all(team.get(i, {}).get("panel_closed") for i in (1, 2))):
                self.short_landing = short
                self.blades = short or pinned
                self._hold(f, ax)
        finish = (self.short_landing and 0 < c[28]["hp"] <= 40
                  and 0 <= x-ax <= 34 and 0 <= x-bx <= 16)
        if (self.blades and not self.pinned_once and self.tap is not None and f-self.tap >= 340
                and k == 8 and not h and x >= 1120 and abs(y-ay) <= 3 and abs(y-by) <= 12
                and (finish or abs(x-ax) <= 2 and 20 <= x-bx <= 44 and 86 <= c[28]["hp"] <= 120)
                and a["mode"] == b["mode"] == 2 and not a["vertical_offset"] and not b["vertical_offset"]
                and not (s.get("effects") or {}).get("bagua")
                and all(team.get(i, {}).get("panel_closed") for i in (1, 2))
                and team[1].get("gauge_full") in (2, 3, 4, 5) and team[2].get("gauge_full") == 0):
            # Both players have recovered at the wall. Keep one bar for Kongming.
            self.pinned_once = True
            self._hold(f, ax)
        if self.cast is None:
            if self.walking:
                # Both seats were holding up. Release it before ↑↓B.
                if f-self.started < 4:
                    return (0, 0), "松开上方向，等甘宁靠近上路"
                if not _walk_in(s, c, m, released=True):
                    self.done = True
                    return
                self.cast = f
                self.anchor = ax
            elif self.level:
                if (k != 3 or h or f-self.started > 24 or x-ax < 150 or abs(ay-y) > 15
                        or a["mode"] != 2 or b["mode"] != 2 or c[28]["hp"] != 704):
                    self.done = True
                    return
                if x-ax > 176:
                    return (RIGHT, RIGHT), "甘宁站在中路起手，赤峰剑与长枪一同靠近"
            elif self.upper:
                if k != 3 or f-self.started > 48 or x < ax-24 or a["mode"] != 2:
                    self.done = True
                    return
                if self.release is None:
                    if x-ax > 110 or h > -45:
                        return (UP, UP), "甘宁从上路起跳，两人向上错开刀线"
                    self.release = f
                if f-self.release < 3:
                    return (0, 0), "先松开上方向，避免八阵图输入被走位吞掉"
            elif ay > 233:
                return (UP, UP), "船舱下沿，迎甘宁跳劈向上错线"
            if not team.get(1, {}).get("gauge_full") or a["mode"] != 2 or (not self.walking and k != 3):
                self.done = True
                return
            self.cast = f
        age = f-self.cast
        if age <= 64:
            return (motion_key("82B", RIGHT, age) or 0, UP if by > ay-4 else 0), "甘宁越过脚线，普通孔明开一次八阵图"
        if self.lift is None:
            if k == 12:
                self.lift = f
            elif age > 160:
                self.done = True
                return
            elif age >= 90 and 0 < ax-x <= 22:
                return (DOWN, DOWN), "甘宁回头靠近，准备追浮空"
            elif self.from_right and ax-x > 145:
                return (LEFT | DOWN, LEFT | DOWN), "甘宁从右舷跳过剑枪，追向左侧落点"
            else:
                return (RIGHT if ax < self.anchor+37 else 0, RIGHT if bx < self.anchor+31 else 0), "右侧给赤峰剑留出转身距离"
        attack, back, sign = (RIGHT, LEFT, 1) if self.upper else (LEFT, RIGHT, -1)
        da, db = (x-ax)*sign, (x-bx)*sign
        if self.tap is None:
            if k != 12 or f-self.lift > 146:
                self.done = True
                return
            if f-self.lift >= 70 and -60 <= h < 0:
                if (a["mode"] != 2 or not 0 < da < 60 or abs(ay-y) > 12
                        or abs(by-y) > 15 or not 10 <= db <= 75):
                    self.done = True
                    return
                self.tap, self.hp, self.hit_x = f, c[28]["hp"], x
                return (attack | A, 0), "八阵图回落，普通孔明先点一下赤峰剑"
            if self.from_right and not self.upper and x >= 1050 and f-self.lift >= 80:
                # The rail can prevent the usual step back. Release right,
                # then face left before A so the sword doesn't miss the lift.
                keys = []
                for i, gap, minimum in ((1, da, 5), (2, db, 11)):
                    keys.append(RIGHT if gap < minimum else LEFT if face_left(s, team[i]) is False else 0)
                return tuple(keys), "右舷靠墙，剑枪转向左侧的甘宁"
            keys = []
            for j, u, v, lane, start in ((36, da, ay, 3, 27), (37, db, by, 9, 44)):
                if self.walking and v > y+lane:
                    keys.append(UP)
                elif v < y-lane:
                    keys.append(DOWN)
                elif u < 50 and j not in self.turned:
                    keys.append(back)
                else:
                    self.turned.add(j)
                    keys.append(attack if u > start else 0)
            return tuple(keys), ("两人在甘宁左边对线，转向右侧落点" if self.upper else "两人在甘宁右边对线，转向左侧落点")
        if self.blades and f-self.tap >= 14:
            # At the wall, a clean sword hit can lift Gan Ning without
            # moving him horizontally. Keep B out of the empty spear input.
            n = f-self.tap-14
            minimum, sword, spear = (990, 140, 156) if self.short_landing else (1050, 48, 60)
            if (n > 400 or x < minimum or c[28]["hp"] >= self.hp or abs(x-ax) > sword
                    or abs(x-bx) > spear or abs(y-ay) > 10 or abs(y-by) > 16):
                self.done = True
                return
            if k not in (8, 12):
                return
            first = RIGHT | (A if n % 10 < 4 else 0)
            if self.short_landing:
                if x-ax > 46:
                    first = RIGHT
                if x-bx > 53:
                    return (first, RIGHT), "甘宁向右弹飞，血赵云跟进到枪尖能打到的位置"
            if c[28]["hp"] > 85:
                return (first, motion_key("28A", RIGHT, n % 45) or 0), "赤峰剑补伤，血赵云用大鹏展翅追击"
            second = UP if by-y >= 7 else RIGHT | A if n % 12 < 3 else 0
            return (first, second), "甘宁贴右舷，两人普通攻击追击"
        if self.bird is None:
            if f-self.tap > 48:
                self.done = True
                return
            # A charge can cross the sword on its last active frame. Wait
            # for the actual recoil before turning the spear back toward it.
            if (self.from_right and self.recast and not self.upper and c[28]["hp"] < self.hp
                    and k == 8 and -92 <= h < 0 and x-self.hit_x >= 9):
                self.upper = self.turned_back = True
                return (0, RIGHT), "甘宁向右弹出，血赵云转身对准落点"
            if self.turned_back and b["mode"] == 2 and face_left(s, team.get(2, {})) is not False:
                return (0, RIGHT), "确认红缨梨花枪已朝右"
            if (c[28]["hp"] < self.hp and 20 <= sign*(x-self.hit_x) <= (96 if self.turned_back else 52)
                    and -92 <= h < 0 and k == 8 and (15 if self.turned_back else 28) <= db <= 94
                    and abs(by-y) <= 15 and b["mode"] == 2
                    and team.get(2, {}).get("gauge_full")):
                self.bird = f
            else:
                return (attack | A if f-self.tap < 4 else 0, 0), "确认甘宁扣血并朝攻击方向弹飞"
        step = f-self.bird
        if step < 8:
            return (0, motion_key("28B", attack, step)), "血赵云对准弹飞落点接子龙朱雀"
        n = step-8
        if self.upper:
            if (self.level and k == 8 and not h and 1080 <= x <= 1140
                    and 0 < da <= 18 and 0 < db <= 52 and abs(ay-y) <= 12 and abs(by-y) <= 15
                    and 0 < c[28]["hp"] <= 350 and a["mode"] == 2 and self.extra is not None
                    and all((team.get(i, {}).get("gauge_full") or 0) >= 2 for i in (1, 2))):
                self.wall = f
                return self._wall(f, team, c, m)
            if n >= 321 or k not in (8, 12):
                self.done = True
                return
            # The right-going flight crosses most of the deck. Run until
            # each player is in reach instead of jabbing at the old hit.
            first = RIGHT if da > 50 else LEFT if da < -50 else RIGHT | (A if n % 10 < 4 else 0)
            if (self.chase is None and n >= 82 and b["mode"] in (2, 6)
                    and abs(db) < 70 and abs(by-y) <= 14):
                self.chase = f
            second = 0
            if self.chase is not None:
                age = f-self.chase
                if age < 68:
                    second = motion_key("28A", RIGHT, age) or 0
                else:
                    second = RIGHT if db > 42 else LEFT if db < -50 else 0
                    if (self.extra is None and k == 12 and -45 <= h < 0 and 0 <= db <= 36
                            and abs(by-y) <= 10 and b["mode"] == 2):
                        self.extra = f
                    if self.extra is not None:
                        age = f-self.extra
                        if age < 18:
                            second = motion_key("28A", RIGHT, age) or 0
                        elif age >= 68 and 0 <= db <= 82 and age % 8 < 3:
                            second |= A
            return (first, second), "普通孔明用赤峰剑追击，血赵云跑到浮空落点接大鹏展翅"
        if n < 321 and k in (8, 12):
            first = LEFT if ax > x+45 and n < 36 else LEFT | (A if n % 10 < 4 else 0)
            if (n >= 82 and not (n-82) % 26 and b["mode"] in (2, 6)
                    and abs(bx-x) < 70 and abs(by-y) <= 14):
                # Buffer the next free juggle just before the current spear recovery.
                self.chase = f
            second = 0 if self.chase is None else motion_key("28A", LEFT, f-self.chase) or 0
            return (first, second), "赤峰剑补普通攻击，血赵云落地用大鹏展翅追击"
        if (n < 321 or k != 8 or h or c[28]["hp"] > 200) and self.retreat is None:
            self.done = True
            return
        if self.retreat is None:
            if (not team.get(1, {}).get("gauge_full") or c[37]["hp"] > 8
                    or c[36]["hp"] > 32 or x > 510 or max(abs(ax-x), abs(bx-x)) > 27):
                self.done = True
                return
            self.retreat = f
            self.raised = False
        t = f-self.retreat
        if t == 79 and (k != 8 or h or a["mode"] != 2 or not team.get(1, {}).get("gauge_full")
                        or y-ay < 25 or y-by < 21):
            self.done = True
            return
        if t < 95:
            first = RIGHT | UP if t < 46 and ax-x < 130 else LEFT if t < 56 else 0
            second = RIGHT | UP if t < 72 and bx-x < 152 else LEFT if t < 84 else 0
            if t >= 79:
                first = motion_key("82B", LEFT, t-79) or 0
            return (first, second), "甘宁倒在左墙，两人斜退避起身，普通孔明单独补控"
        if k == 12:
            self.raised = True
        if not self.raised:
            if t > 240:
                self.done = True
                return
            return (0, 0), "留在刀线上方，确认甘宁再次浮起"
        if k not in (8, 12):
            self.done = True
            return
        keys = []
        for u, v in ((ax, ay), (bx, by)):
            if abs(v-y) > 8:
                keys.append(DOWN if v < y else UP)
            else:
                keys.append((LEFT if u > x else RIGHT) | (A if t % 10 < 4 else 0))
        return tuple(keys), "赤峰剑与红缨梨花枪同时普攻，血赵云留气"

    def _wall(self, f, team, c, m):
        """Break the line before a wall wake-up. No recast without a safe reserve."""
        foe, a, b = m[28], m[36], m[37]
        x, y = foe["world_x"], foe["world_y"]
        mode, height = foe["mode"], foe["vertical_offset"]
        if self.recast is None:
            if (f-self.wall > 76 or height or mode != 8 or c[28]["hp"] > 350
                    or a["mode"] == 8 or b["mode"] == 8):
                self.done = True
                return
            if x-a["world_x"] < 150:
                return (LEFT | DOWN, LEFT | DOWN), "甘宁在右舷倒地，两人往左下错线"
            if (a["mode"] != 2 or b["mode"] != 2 or min(a["world_y"], b["world_y"])-y < 28
                    or not all((team.get(i, {}).get("gauge_full") or 0) >= 2 for i in (1, 2))):
                self.done = True
                return
            self.recast = self.cast = f
        if self.floating is None:
            age = f-self.recast
            if age > 154:
                self.done = True
                return
            if mode != 12:
                return (motion_key("82B", RIGHT, age) or 0, 0), "站稳下线，两席各留一格气，普通孔明再开八阵图"
            self.floating = f
        if self.touched is None:
            age = f-self.floating
            if age > 210 or mode != 12:
                self.done = True
                return
            keys = []
            for h, distance in ((a, 27), (b, 39)):
                dx, dy = x-h["world_x"]-distance, y-h["world_y"]
                keys.append((RIGHT if dx > 5 else LEFT if dx < -6 else 0)
                            | (DOWN if dy > 4 else UP if dy < -4 else 0))
            if any(keys) or age < 70 or not -60 <= height < 0 or a["mode"] != 2 or b["mode"] != 2:
                return tuple(keys), "回到甘宁左侧，等他落入赤峰剑攻击范围"
            self.touched, self.life, self.origin = f, c[28]["hp"], x
        if self.follow is None:
            t = f-self.touched
            if t > 46:
                self.done = True
                return
            if (mode == 8 and c[28]["hp"] < self.life and 12 <= x-self.origin <= 50
                    and -92 <= height < 0 and b["mode"] == 2 and 0 < x-b["world_x"] <= 90
                    and abs(y-b["world_y"]) <= 15 and (team.get(2, {}).get("gauge_full") or 0) >= 2):
                self.follow = self.bird = f
            else:
                return (RIGHT | A if t < 4 else 0, 0), "赤峰剑点一下，确认甘宁掉血并向右弹飞"
        t = f-self.follow
        if t > 178 or mode not in (8, 12):
            self.done = True
            return
        first = RIGHT | (A if t >= 50 and t % 10 < 4 else 0)
        return (first, motion_key("28B", RIGHT, t) or 0), "血赵云接子龙朱雀，普通孔明贴右舷补普通攻击"
