"""At the Nanjun gate keep a sword relay inside the screen and cover the return."""
if __package__:
    from .live_huarong import _Seal
    from .live_throw import bag, positioned, standing
    from .live_items import item_ready
    from .live_moves import motion_key
    from .reactions import face_left, gate_bolts
    from .solo_nanjun import walk
    from .pgm import A, C, D, DOWN, LEFT, RIGHT, UP
else:
    from live_huarong import _Seal
    from live_throw import bag, positioned, standing
    from live_items import item_ready
    from live_moves import motion_key
    from reactions import face_left, gate_bolts
    from solo_nanjun import walk
    from pgm import A, C, D, DOWN, LEFT, RIGHT, UP


def _match(s, combat, motion):
    if ((s.get("chapter"), s.get("chapter_signal"), s.get("phase_byte")) != (5, 7, 0)
            or s.get("section_signal") not in (0, 1, 2)):
        return False
    if (s.get("second_boss") or s.get("exit_hint")
            or any(combat.get(j, {}).get("hp") for j in (38, 39))):
        return False
    for j, role in ((28, 36), (36, 5), (37, 13)):
        actor = combat.get(j, {})
        if (not actor.get("hp") or actor.get("role") != role or actor.get("form") != role
                or not positioned(motion.get(j, {}))):
            return False
    return True


def _right_edge(s, c, m, *, staggered=False):
    if (s.get("section_signal") != 1 or (s.get("boss") or {}).get("name") != "周泰" or c[28]["hp"] != 1056
            or not s.get("timer_hint") or s.get("pause_combat")):
        return False
    for seat, hero, weapon in ((1, 5, "0x0262"), (2, 11, "0x0243")):
        p = (s.get("players") or {}).get(seat, {})
        feet = m[seat+35]
        if (p.get("character_id") != hero or p.get("weapon_id_hint") != weapon
                or p.get("form_hint") or not p.get("gauge_full")
                or not p.get("position_valid") or not p.get("panel_closed")
                or not p.get("lives_with_current") or feet["mode"] != 2 or feet["vertical_offset"]
                or not (1240 if staggered else 1350) <= feet["world_x"] <= 1390):
            return False
    enemy = m[28]
    if (enemy["mode"] != 2 or enemy["vertical_offset"]
            or not 1388 <= enemy["world_x"] <= 1430 or m[37]["world_y"] < 192):
        return False
    if staggered:
        # Zhao Yun is still catching up while Zhou Tai walks along the rail.
        a, b = m[36], m[37]
        p, q = s["players"][1], s["players"][2]
        return (enemy["world_y"] >= 240 and 24 <= enemy["world_x"]-a["world_x"] <= 55
                and 75 <= a["world_x"]-b["world_x"] <= 119 and 186 <= a["world_y"] <= 215
                and abs(a["world_y"]-b["world_y"]) <= 18 and p["gauge_full"] >= 3
                and (q["gauge_full"] >= 3 or q["gauge_full"] == 2 and (bag(q) or {}).get("0x021B") == 1))
    if 182 <= enemy["world_y"] <= 194 and m[36]["world_y"] <= 182:
        return True
    # A lower approach leaves less time before the first charge.
    return (182 <= enemy["world_y"] <= 218 and 182 < m[36]["world_y"] <= 195
            and m[37]["world_y"] >= enemy["world_y"] and all(
                (s["players"][i].get("gauge_full") or 0) >= 2 for i in (1, 2)))


def _melee(t, foe, a, b, *, reach=110, tolerance=13, block=False):
    pair = []
    for j, actor in enumerate((a, b)):
        dx = foe["world_x"]-actor["world_x"]
        dy = foe["world_y"]-actor["world_y"]
        side = LEFT if dx < 0 else RIGHT
        if block:
            pair.append(side | C)
        elif abs(dy) > tolerance:
            pair.append(DOWN if dy > 0 else UP)
        elif abs(dx) > reach:
            pair.append(side)
        else:
            pair.append(side | (A if (t+5*j) % 10 < 4 else 0))
    return tuple(pair)


class SwordGate:
    """Pull off the wall. Renew only after a confirmed return charge and landing."""
    lower = renewed = False
    charge = None
    staggered = False
    relay = 0
    water = None
    volley = None
    regroup = dry_start = False
    closing = None
    reverse = bounce = flanking = None
    pickup = None
    high = upper_entry = False
    approach_at = None
    short_pull = False
    deep_pull = aligned = wide = False
    crossing = surge = front_volley = regroup_at_gate = None

    def __init__(self):
        self.open = self.turn = self.lift = self.tap = self.bird = self.cross = self.retreat = None
        self.block = self.finish = self.breakout = None
        self.landing = self.gold = self.rush = False
        self.cool = {}
        self.done = False

    def _stop(self):
        self.done = True

    def _pass_volley(self, f, s, c, m):
        """The first arrow and the cart behind it can cover different lanes."""
        if ((s.get("chapter"), s.get("chapter_signal"), s.get("phase_byte"),
             s.get("section_signal")) != (5, 7, 0, 0)
                or not s.get("timer_hint") or s.get("pause_combat") or s.get("boss")
                or s.get("second_boss") or s.get("exit_hint")):
            return
        team = s.get("players") or {}
        if set(team) != {1, 2}:
            return
        if (not any(c.get(j, {}).get("hp") for j in (38, 39)) and all(
                team[i].get("character_id") == hero and team[i].get("weapon_id_hint") == weapon
                and not team[i].get("form_hint") and team[i].get("panel_closed")
                and c.get(i+35, {}).get("hp") and c[i+35].get("role") == c[i+35].get("form") == role
                and positioned(m.get(i+35, {}))
                for i, hero, role, weapon in ((1, 5, 5, "0x0262"), (2, 11, 13, "0x0243")))):
            move = self._approach(f, s, c, m)
            if move is not None:
                return move
        if team[2].get("lives_with_current") != 1:
            return
        # Zhou Tai can walk in before his portrait. A launch from the right
        # wall sends him beyond the spear's reach. Make space while he walks.
        z, a, b = m.get(28, {}), m.get(36, {}), m.get(37, {})
        foe = c.get(28, {})
        if foe.get("role") == 36 and positioned(a) and a["world_x"] >= 1200:
            if (foe.get("form") != 36 or foe.get("hp") != 1056
                    or not positioned(z) or z["mode"] != 2 or z["vertical_offset"]
                    or not 195 <= z["world_y"] <= 220 or not 1400 <= z["world_x"] <= 1555
                    or not 0 < (c.get(37, {}).get("hp") or 0) <= 16
                    or any(c.get(j, {}).get("hp") for j in (38, 39))
                    or team[1].get("gauge_full") not in (3, 4, 5) or team[2].get("gauge_full") != 1
                    or (bag(team[2]) or {}).get("0x021B") != 1):
                return
            for i, hero, role, weapon in ((1, 5, 5, "0x0262"), (2, 11, 13, "0x0243")):
                p, body = team[i], c.get(35+i, {})
                if (p.get("character_id") != hero or p.get("weapon_id_hint") != weapon
                        or not body.get("hp") or body.get("role") != role or body.get("form") != role
                        or not p.get("panel_closed") or not standing(p, m.get(35+i, {}))):
                    return
            if self.approach_at is None:
                if (min(a["world_x"], b["world_x"]) < 1350 or abs(a["world_x"]-b["world_x"]) > 24
                        or not 130 <= z["world_x"]-a["world_x"] <= 180):
                    return
                self.approach_at = f
            if 0 <= f-self.approach_at <= 45:
                return (LEFT | UP, LEFT | UP), "周泰进场，先向左上让出子龙朱雀的追击距离"
            return
        for i, hero, weapon in ((1, 5, "0x0262"), (2, 11, "0x0243")):
            p, feet = team[i], m.get(i+35, {})
            if (p.get("character_id") != hero or p.get("weapon_id_hint") != weapon
                    or p.get("form_hint") or not p.get("panel_closed")
                    or not 0 < (c.get(i+35, {}).get("hp") or 0) <= 40 or not standing(p, feet)
                    or not 880 <= feet["world_x"] <= 1190):
                return
        if self.volley is None:
            if not any(not arrow.leftward and type(p.get("center_x")) is int
                       and type(p.get("lane_y")) is int and 0 <= p["center_x"]-arrow.front <= 260
                       and abs(p["lane_y"]-arrow.lane) <= arrow.width+1
                       for arrow in gate_bolts(s) for p in team.values()):
                return
            self.volley = f
        if not 0 <= f-self.volley <= 125:
            return
        return (RIGHT | UP, RIGHT | (DOWN if m[37]["world_y"] < 242 else 0)), "身后飞箭，剑枪分上下两侧避开连射"

    rear_volley = None

    def _approach(self, f, s, c, m):
        a, b = m[36], m[37]
        ax, ay, bx, by = a["world_x"], a["world_y"], b["world_x"], b["world_y"]
        if c.get(28, {}).get("role") == 36:
            return
        if (self.rear_volley is None and self.regroup_at_gate is not None
                and 1100 <= ax <= 1340 and 0 <= bx-ax <= 16 and by-ay >= 18
                and a["mode"] == b["mode"] == 2 and not (a["vertical_offset"] or b["vertical_offset"])):
            q = s["players"][2]
            sx, sy = q.get("center_x"), q.get("lane_y")
            if (type(sx) is int and type(sy) is int
                    and any(not t.leftward and 0 < sx-t.front <= 200 and abs(t.lane-sy) <= t.width+3
                            for t in gate_bolts(s))):
                self.rear_volley = f
        if self.rear_volley is not None and 0 <= f-self.rear_volley < 32:
            return (RIGHT, RIGHT | (UP if by > 178 else DOWN if by < 174 else 0)), "背后飞箭追上枪位，血赵云上移避箭"
        if (self.regroup_at_gate is None and self.crossing is None and not s.get("enemies")
                and 905 <= ax <= 1000 and 1000 <= bx <= 1020 and ay <= 187 and 196 <= by <= 216
                and 570 <= ((s.get("camera") or {}).get("x") or 0) <= 630
                and a["mode"] == b["mode"] == 2 and not (a["vertical_offset"] or b["vertical_offset"])):
            self.regroup_at_gate = f
        if self.regroup_at_gate is not None and 0 <= f-self.regroup_at_gate < 94:
            # When the spear reaches the camera stop first, the next volley
            # crosses the sword's upper lane before its first arrow is visible.
            return tuple(RIGHT | (UP if v > y+2 else DOWN if v < y-2 else 0)
                         for v, y in ((ay, 210), (by, 206))), "血赵云先抵门前，剑枪沿中路避开上方连箭"
        if (self.front_volley is None and 510 <= ax <= 710 and bx-ax >= 125 and b["mode"] == 2
                and not b["vertical_offset"] and 178 <= by <= 202 and abs(ay-by) <= 16):
            q = s["players"][2]
            if any(t.leftward and t.lane < 166 and type(q.get("center_x")) is int
                   and type(q.get("lane_y")) is int and abs(q["lane_y"]-t.lane) <= t.width+2
                   and 0 < t.front-q["center_x"] <= 150 for t in gate_bolts(s)):
                self.front_volley = f
        if self.front_volley is not None and 0 <= f-self.front_volley < 40:
            # Let the sword finish its swing and go below both arrow lanes.
            return (A | RIGHT if f-self.front_volley < 6 else DOWN,
                    DOWN if by < 238 else 0), "门前右侧连箭，剑枪退往下沿"
        squad = [j for j in range(28, 36) if c.get(j, {}).get("hp")
                 and c[j].get("role") in (53, 58) and positioned(m.get(j, {}))
                 and abs(m[j]["world_x"] - ax) <= 450]
        # The second group enters at the tail of the first. Keep two bars
        # for Zhou Tai and let the front and rear guards overlap first.
        if (self.surge is None and len(squad) >= 3 and {c[j]["role"] for j in squad} == {53, 58}
                and 866 <= ax <= 990 and ay >= 210 and 0 < ax-bx < 160
                and (s["players"][1].get("gauge_full") or 0) >= 3
                and a["mode"] == 2 and not a["vertical_offset"] and b["mode"] == 2):
            self.surge = f
        if self.surge is not None and 0 <= f-self.surge < 12 and a["mode"] in (2, 6):
            return (motion_key("46B", RIGHT, f-self.surge) or 0,
                    RIGHT | (UP if by > ay+8 else 0)), "门前刀盾兵夹击，孔明留两格气再放落雷术"
        if (squad or a["mode"] != 2 or b["mode"] != 2 or a["vertical_offset"] or b["vertical_offset"]
                or not 970 <= ax <= 1320 or not 760 <= bx <= 1320):
            return
        if self.crossing is None:
            # At the first camera stop the upper lane is clear. The spear
            # can be caught by a second arrow behind the visible leading one.
            delayed = (ax-bx >= 145 and 170 <= ay <= 188 and 195 <= by <= 220
                       and 570 <= ((s.get("camera") or {}).get("x") or 0) <= 630)
            runner = s["players"][2]
            threatened = any(t.leftward and type(runner.get("center_x")) is int
                             and type(runner.get("lane_y")) is int and 12 <= t.front-runner["center_x"] <= 250
                             and abs(runner["lane_y"]-t.lane) <= t.width+9 for t in gate_bolts(s))
            if not delayed and not (threatened and ay <= 188 and by > ay+10):
                return
            self.crossing = f
        if 0 <= f-self.crossing < 160:
            return (RIGHT, RIGHT | (UP if by > 183 else DOWN if by < 179 else 0)), "门前飞箭横穿下路，血赵云向上靠近孔明"

    def _can_regroup(self, s, c, m):
        if (s.get("section_signal") not in (0, 1) or not s.get("timer_hint")
                or s.get("pause_combat") or (s.get("boss") or {}).get("name") not in (None, "周泰")
                or c[28]["hp"] != 1056 or m[28]["mode"] != 2 or m[28]["vertical_offset"]):
            return False
        team = s.get("players") or {}
        if set(team) != {1, 2} or not all(team[i].get("lives_with_current") for i in (1, 2)):
            return False
        for i, hero, weapon in ((1, 5, "0x0262"), (2, 11, "0x0243")):
            p, feet = team[i], m[35+i]
            if (p.get("character_id") != hero or p.get("weapon_id_hint") != weapon
                    or p.get("form_hint") or not p.get("panel_closed") or p.get("open_panel")
                    or not standing(p, feet) or not (960 if i == 1 else 1200) <= feet["world_x"] <= 1390):
                return False
        a, b = team[1], team[2]
        water = (bag(b) or {}).get("0x021B") == 1
        # When both arrive at the right edge together, a lower charge
        # leaves time for another hold. Both heroes need their own bars.
        z, one, two = m[28], m[36], m[37]
        if one["world_x"] < 1200:
            if (a.get("gauge_full") in (3, 4, 5)
                    and (b.get("gauge_full") in (3, 4, 5) or water and b.get("gauge_full") in (1, 2))
                    and 175 <= two["world_x"]-one["world_x"] <= 285
                    and 175 <= z["world_x"]-two["world_x"] <= 310
                    and 180 <= z["world_y"] <= 225 and abs(one["world_y"]-two["world_y"]) <= 48):
                self.wide = self.deep_pull = True
                return True
            return False
        # A fresh charge from the right can precede the nameplate. Aim to
        # launch from the lower lane with room for two more sword bounces.
        # Both healthy and wounded teams need the same spacing and reserves.
        if (a.get("gauge_full") in (3, 4, 5)
                and (b.get("gauge_full") in (3, 4, 5) or water and b.get("gauge_full") in (1, 2))
                and 1400 <= z["world_x"] <= 1570 and 180 <= z["world_x"]-one["world_x"] <= 260
                and 160 <= z["world_y"] <= 242 and abs(one["world_x"]-two["world_x"]) <= 70
                and abs(one["world_y"]-two["world_y"]) <= 60 and self.approach_at is None):
            self.deep_pull = True
            return True
        if (s.get("boss") or {}).get("name") != "周泰" or b.get("lives_with_current") != 1:
            return False
        if (self.approach_at is not None and a.get("gauge_full") in (3, 4, 5)
                and b.get("gauge_full") == 1 and water and 195 <= z["world_y"] <= 220
                and 90 <= z["world_x"]-one["world_x"] <= 140 and one["world_y"] <= 185
                and abs(one["world_x"]-two["world_x"]) <= 24):
            self.high = self.short_pull = True
            return True
        if (a.get("gauge_full") in (3, 4, 5)
                and (b.get("gauge_full") in (3, 4, 5) or b.get("gauge_full") == 2 and water)
                and min(one["world_x"], two["world_x"]) >= 1350
                and abs(one["world_x"] - two["world_x"]) <= 24
                and z["world_y"] >= 226 and z["world_y"]-max(one["world_y"], two["world_y"]) >= 30
                and 100 <= z["world_x"] - one["world_x"] <= 135):
            self.high = True
            return True
        if (self.volley is None or max(c[36]["hp"], c[37]["hp"]) > 40
                or not water or b.get("gauge_full") not in (0, 1)):
            return False
        self.dry_start = b["gauge_full"] == 0
        # Start retreating earlier if both players have already reached
        # the edge and the spear must refill on the initial hold.
        return (a.get("gauge_full") in ((2, 3, 4, 5) if self.dry_start else (3, 4, 5))
                and 1400 <= m[28]["world_x"] <= (1570 if self.dry_start else 1490)
                and 195 <= m[28]["world_y"] <= 220 and m[28]["world_x"] > m[36]["world_x"]+75
                and (not self.dry_start or item_ready(s, 2, "0x021B", 1)))

    def _below_charge(self, f, s, c, m):
        """Pull the charge away from the edge. Only refill out of its lane."""
        z, a, b = m[28], m[36], m[37]
        x, y = z["world_x"], z["world_y"]
        ax, bx = a["world_x"], b["world_x"]
        p, q = s["players"][1], s["players"][2]
        if (f-self.since > 285 or not p.get("gauge_full") or p.get("open_panel")
                or q.get("open_panel") and self.water is None or x <= ax):
            return self._stop()
        if self.wide and not self.relay:
            # The spear can finish the archers far ahead of the sword.
            # Meet below the charge, leaving room for both halves of 28B.
            if (x-ax <= 220 and a["mode"] == b["mode"] == 2 and z["mode"] in (2, 3)
                    and not z["vertical_offset"] and q.get("gauge_full")):
                self.turn = f
                return self._low_return(f, s, c, m)
            return (walk(ax, a["world_y"], 1070, 240, 6, 3),
                    walk(bx, b["world_y"], 1060, 240, 6, 3)), "剑枪分开进场，退到下沿会合再截周泰"
        if self.deep_pull and self.relay and q.get("gauge_full") and not q.get("open_panel"):
            # Stay out of the charge while drinking. Move further back only
            # once the spear is free and close enough to follow the sword.
            if self.relay == 2 or b["mode"] == 2 and bx-ax <= 112:
                self.aligned = True
            if self.aligned:
                # Waiting for the closest cast can leave both backs open to
                # the second pair of swordsmen. Launch before their slash.
                rear = any(c.get(j, {}).get("role") == 53 and c[j].get("hp")
                           and positioned(m.get(j, {})) and m[j]["mode"] == 3
                           and 0 <= ax-m[j]["world_x"] <= 80
                           and abs(m[j]["world_y"]-a["world_y"]) <= 16 for j in range(29, 36))
                if (10 <= x-ax <= (294 if rear else 222) and x < 1285 and z["mode"] in (2, 3) and not z["vertical_offset"]
                        and a["mode"] == b["mode"] == 2 and not a["vertical_offset"]
                        and not b["vertical_offset"] and abs(bx-ax) < 82):
                    self.turn = f
                    return self._low_return(f, s, c, m)
                return tuple((LEFT if u["world_x"] > 990 else 0)
                             | (UP if u["world_y"] > 243 else DOWN if u["world_y"] < 235 else 0)
                             for u in (a, b)), "剑枪退到下沿，给周泰回冲和向右弹飞留出距离"
        reach = 125 if self.relay else 212 if self.dry_start else 120
        if self.deep_pull and not self.relay and abs(y-a["world_y"]) < 23:
            # A bottom-lane charge reaches the sword before a walking boss.
            reach = 232
        if self.short_pull:
            # Let him close on foot, then catch the longer, faster last charge
            # before he leaves the ground and crosses behind the swordsman.
            reach = (95, 125, 185)[min(self.relay, 2)]
        if (ax <= 1140 and x-ax <= reach and z["mode"] in (2, 3)
                and not z["vertical_offset"] and a["mode"] == 2):
            if (not self.relay and self.dry_start and q.get("gauge_full") == 0
                    and item_ready(s, 2, "0x021B", 1) and x-bx >= 170):
                self.water = _Seal(f, "0x021B", 1, once=True)
            elif not q.get("gauge_full") or q.get("open_panel"):
                return self._stop()
            self.turn = f
            return self._low_return(f, s, c, m)
        upper = self.short_pull or self.high and self.relay == 2
        def sidestep(body):
            if upper:
                return UP if body["world_y"] > 168 else 0
            return DOWN if body["world_y"] < 239 else 0

        first = (LEFT if ax > 1140 else 0) | sidestep(a)
        second = (LEFT if bx > 1128 else RIGHT if bx < 1108 else 0) | sidestep(b)
        gap = y - b["world_y"] if upper else b["world_y"] - y
        sheltered = self.wide and self.relay == 1 and z["mode"] == 8 and gap >= 20
        if (self.relay and (gap >= 35 or sheltered) and x-bx > 180
                and not self.water and q.get("gauge_full") == 0 and (bag(q) or {}).get("0x021B") == 1):
            self.water = _Seal(f, "0x021B", 1, once=True)
        if self.water and not self.water.done:
            second = self.water.poll(f, s, 2, q, b)
            return (first, second), "错开周泰冲锋，血赵云零气才喝神龙古水"
        return (first, second), ("左上退离冲锋线，等周泰回头" if upper else "左下退离墙角，等周泰回冲再开阵")

    def _spear_return(self, f, s, c, m):
        """With no more holds, intercept a charge; turn back if Zhou Tai crosses."""
        foe, a, b = m[28], m[36], m[37]
        x, y, k, h = (foe[key] for key in ("world_x", "world_y", "mode", "vertical_offset"))
        ax, bx = a["world_x"], b["world_x"]
        ay, by = a["world_y"], b["world_y"]
        p, q = s["players"][1], s["players"][2]
        bars = q.get("gauge_full")
        if (p.get("open_panel") or q.get("open_panel") or s.get("pause_combat")
                or p.get("form_hint") or q.get("form_hint")):
            return
        if self.reverse is None:
            if (not 0 < x-bx <= 174 or abs(y-by) > 15 or k not in (2, 3) or h
                    or not 150 <= c[28]["hp"] <= 224 or b["mode"] != 2 or b["vertical_offset"]
                    or p.get("gauge_full") != 0 or bars not in (3, 4, 5)):
                return
            self.reverse, self.hp = f, c[28]["hp"]
            self.closing = f+3, "28B", RIGHT
        t = f-self.reverse
        if (self.bounce is None and 70 <= t <= 115 and k == 8 and not h and 0 <= x-bx <= 8
                and abs(y-by) <= 14 and c[28]["hp"] < self.hp and b["mode"] == 2
                and bars in (2, 3, 4, 5)):
            # The spear passes through the body. Cross the wake-up instead
            # of standing still where the returning slash would land.
            self.bounce = f
            self.closing = f+3, "28B", RIGHT
        if (self.bounce is None and t < 118) or (self.bounce is not None and f-self.bounce < 149):
            if t < 38:
                first = LEFT  # Cover the spear from the two rear swordsmen.
            else:
                first = (RIGHT if x >= ax else LEFT) | (DOWN if y-ay > 9 else UP if ay-y > 9 else 0)
            if t % 10 < 4:
                first |= A
            age = f-self.closing[0]
            second = RIGHT if age < 0 else motion_key("28B", RIGHT, age) or 0
            return (first, second), "血赵云迎周泰回冲出子龙朱雀，普通孔明先挡后方刀兵"
        if self.flanking is None:
            if (not 0 < c[28]["hp"] <= 55 or not 150 < bx-x < 250 or k not in (2, 3)
                    or x >= 950 or by >= 220 or b["mode"] != 2 or not bars
                    or not any(c.get(j, {}).get("role") == 53 and 0 < (c[j].get("hp") or 0) < 15
                               and positioned(m.get(j, {})) and m[j]["world_x"] > bx for j in (29, 30))):
                return
            self.flanking = f
        if self.closing[2] != LEFT:
            if f-self.flanking > 64 or x >= bx or not bars:
                return self._stop()
            if by < y-4 or bx-x > 145 or k == 8:
                first = (LEFT if ax > 1060 else 0) | (DOWN if ay < y-4 else 0)
                second = (LEFT if bx-x > 145 else 0) | (DOWN if by < y-4 else 0)
                return (first, second), "右侧刀兵倒地，剑枪转身对准左侧周泰"
            if abs(by-y) > 12 or b["mode"] != 2 or b["vertical_offset"]:
                return self._stop()
            self.closing = f+4, "28B", LEFT
        age = f-self.closing[0]
        if age > 125:
            return self._stop()
        first = (LEFT if ax > x else RIGHT) | (A if (age+4) % 10 < 4 else 0)
        second = LEFT if age < 0 else motion_key("28B", LEFT, age) or 0
        return (first, second), "血赵云朝左以子龙朱雀截住周泰"

    def _share_drops(self, f, s, c, m):
        """Hold the camera for food, then take White Tiger after a confirmed heal."""
        team = s.get("players") or {}
        near = self.high or self.upper_entry
        returning = self.dry_start and self.flanking is not None and self.closing and self.closing[-1] == LEFT
        if (s.get("section_signal") != 1 or set(team) != {1, 2}
                or not (near or returning)
                or any(team[i].get("open_panel") for i in (1, 2))
                or not all(c.get(j, {}).get("hp") and positioned(m.get(j, {})) for j in (36, 37))):
            return
        camera = s.get("camera") or {}
        cx, cy = camera.get("x"), camera.get("y")
        if type(cx) is not int or type(cy) is not int:
            return
        ax, bx = m[36]["world_x"], m[37]["world_x"]
        if self.pickup is None:
            if c[37]["hp"] >= c[36]["hp"]:
                return
            if near:
                # The first reward appears before the food. If both keep walking
                # right during the bounce the food leaves the screen in 18 frames.
                if (not any(v.get("kind") in ("inventory", "food") for v in s.get("drops") or ())
                        or not all(standing(team[i], m[35+i]) for i in (1, 2))):
                    return
                self.before_food = c[37]["hp"]
            elif ax-bx < 140 or ax < 1210 or cx < 810 or c[36]["hp"] > 14 or c[37]["hp"] > 5:
                return
            self.pickup = f
        age = f-self.pickup
        fed = c[37]["hp"] > (self.before_food if near else 6)
        tiger = fed or near and age > 230
        if not 0 <= age <= (360 if near else 280) or tiger and (bag(team[2]) or {}).get("0x0213"):
            return
        target = next((v for v in s.get("drops") or () if
                       (v.get("item_id") == "0x0213" if tiger else v.get("kind") == "food")
                       and type(v.get("center_x")) is int and type(v.get("lane_y")) is int), None)
        if target is None:
            return (0, RIGHT if not near and bx < 1090 else 0), "普通孔明停步，别让补给滚出左界"
        dx, dy = cx+target["center_x"]-bx, cy+target["lane_y"]-m[37]["world_y"]
        key = (RIGHT if dx > 9 else LEFT if dx < -9 else 0) | (DOWN if dy > 5 else UP if dy < -5 else 0)
        if not key and age % 8 < 4:
            key = A
        if tiger and not fed:
            return (0, key), "没等到回血，血赵云先取白虎神器"
        return (0, key), "回血确认，血赵云取白虎神器" if fed else "血赵云血量更少，先跟周泰掉落的食物"

    def _counter_lift(self, f, s, c, m):
        if (not self.lower or self.renewed or self.bird is None or self.cross is not None
                or not 0 < f-self.bird < 1400 or s.get("section_signal") != 1
                or not s.get("timer_hint") or s.get("pause_combat") or not 120 <= c[28]["hp"] <= 580):
            return
        z, a, b = m[28], m[36], m[37]
        x, y = z["world_x"], z["world_y"]
        if z["mode"] == 3 and -100 <= z["vertical_offset"] < 0 and 0 < x-a["world_x"] < 200:
            self.charge = f
            return
        if (self.charge is None or not 1 <= f-self.charge <= 36 or z["mode"] != 2
                or z["vertical_offset"] or not 20 <= x-a["world_x"] <= 60
                or not 30 <= x-b["world_x"] <= 85 or not 0 <= a["world_y"]-y <= 14
                or not 0 <= b["world_y"]-y <= 16):
            return
        for seat, role, weapon in ((1, 5, "0x0262"), (2, 11, "0x0243")):
            p = s.get("players", {}).get(seat, {})
            if (p.get("character_id") != role or p.get("weapon_id_hint") != weapon
                    or not p.get("gauge_full") or p.get("form_hint") or not p.get("position_valid")
                    or not p.get("panel_closed") or m[35+seat]["mode"] != 2
                    or m[35+seat]["vertical_offset"]):
                return
        # Both are already facing the landing. Do not walk into the blade.
        self.done, self.renewed = False, True
        self.lift = self.tap = self.bird = None
        self.open = self.turn = self.last = f
        return (UP, 0), "周泰回冲落地，两席对线后再开八阵图"

    def poll(self, f, s, c, m):
        if s.get("section_signal") == 0 and not self.deep_pull:
            if _match(s, c, m) and self.open is None and self._can_regroup(s, c, m) and self.deep_pull:
                self.open = self.since = f
                self.regroup = self.renewed = True
        if s.get("section_signal") == 0 and not self.deep_pull:
            return self._pass_volley(f, s, c, m)
        if self.approach_at is not None and not 0 <= f-self.approach_at <= 45:
            self.approach_at = None
        if (self.regroup or self.upper_entry) and not c.get(28, {}).get("hp"):
            return self._share_drops(f, s, c, m)
        if not _match(s, c, m):
            return
        if self.done:
            return self._counter_lift(f, s, c, m)
        if self.open is None and self._can_regroup(s, c, m):
            self.open = self.since = f
            self.regroup = self.renewed = True
        if self.regroup:
            if f-self.open > 2400:
                return self._stop()
            if set(s.get("players") or {}) != {1, 2}:
                return
            self.last = f
            if (self.dry_start and self.relay == 1 and self.bird is not None
                    and f-self.bird > 370):
                return self._spear_return(f, s, c, m)
            return self._low_return(f, s, c, m)
        if self.open is None:
            self.staggered = _right_edge(s, c, m, staggered=True)
            if not self.staggered and not _right_edge(s, c, m):
                return
            self.open = f
            self.lower = m[28]["world_y"] > 194
            self.upper_entry = not self.lower and m[36]["world_y"] > 182
        elif not 1 <= f-self.last <= 2 or f-self.open > 3850:
            return self._stop()
        self.last = f
        team = s.get("players") or {}
        if self.relay:
            return self._low_return(f, s, c, m)
        if any(p.get("open_panel") for p in team.values()):
            return self._stop()
        enemy, a, b = m[28], m[36], m[37]
        x, y, k, h = (enemy[n] for n in ("world_x", "world_y", "mode", "vertical_offset"))
        ax, ay = a["world_x"], a["world_y"]
        bx, by = b["world_x"], b["world_y"]
        if self.turn is None and self.staggered:
            if (k not in (2, 3) or h or f-self.open > 100 or c[28]["hp"] < 1056
                    or a["mode"] != 2 or b["mode"] != 2 or y < 232):
                return self._stop()
            if x-ax < 130:
                return (LEFT | DOWN, LEFT | DOWN), "周泰贴下沿，双人向左下退到同一条线"
            if (k != 3 or max(y-ay, y-by) > 14 or not team.get(1, {}).get("gauge_full")
                    or not team.get(2, {}).get("gauge_full")):
                return self._stop()
            self.renewed = True  # Already on the same line. No extra facing input.
            self.turn = f
        if self.turn is None:
            if k != 2 or f-self.open > 205 or c[28]["hp"] < 1056:
                return self._stop()
            # He can cut across the upper hero before reaching the rail.
            # Withdraw above the charge first and let his two guards follow.
            if self.upper_entry and ax > 1185:
                return (LEFT | (UP if ay > 148 else 0), LEFT | (UP if by > 148 else 0)), "周泰切上路，双人退往左上避锋"
            if not self.upper_entry and ax > (1185 if self.lower else 913):
                return (LEFT, LEFT), "周泰在右边界，双人左移把周泰和两名刀兵引到同一侧"
            if (not (45 if self.upper_entry else 130) < x-ax < 260 or not team.get(1, {}).get("gauge_full")
                    or not team.get(2, {}).get("gauge_full") or a["mode"] != 2):
                return self._stop()
            self.turn = f
        age = f-self.turn + (6 if self.renewed else 0)
        if age < 6:
            return (RIGHT, RIGHT), "转向右边，留出弹飞距离"
        if age < 14:
            return (motion_key("82B", RIGHT, age-6) or 0, 0), "普通孔明开八阵图控周泰"
        if self.lift is None:
            if k == 12:
                self.lift = f
            elif age > 112:
                return self._stop()
            else:
                return (0, 0), "等周泰浮起，不重复按招"
        if self.tap is None:
            if k != 12 or f-self.lift > 172:
                return self._stop()
            if f-self.lift < 48:
                return (0, 0), "等普通孔明开阵收招"
            if f-self.lift > 89 and -32 <= h < 0:
                if abs(y-ay) > 13 or abs(y-by) > 14 or not 0 < x-ax < 72 or not 0 <= x-bx < 86:
                    return self._stop()
                self.tap, self.where, self.hp = f, x, c[28]["hp"]
                return (RIGHT | A, 0), "赤峰剑单点周泰，先打出弹飞"
            first = RIGHT if ax <= x-42 else 0
            second = RIGHT if bx <= x-34 else 0
            if f-self.lift >= 51:
                if ay < y-5:
                    first |= DOWN
                elif self.upper_entry and ay > y+5:
                    first |= UP
                if by > y-3:
                    second |= UP
                elif (self.staggered or self.upper_entry) and by < y-6:
                    second |= DOWN
            return (first, second), "剑枪追上浮空，收脚准备出手"
        if self.bird is None:
            if f-self.tap > 49:
                return self._stop()
            if (c[28]["hp"] < self.hp and k == 8 and -100 <= h < 0 and 27 <= x-self.where <= 53
                    and 15 <= x-bx <= 89 and b["mode"] == 2 and abs(y-by) <= 12
                    and team.get(2, {}).get("gauge_full")):
                self.bird = f
            else:
                return (RIGHT | A if f-self.tap < 4 else 0, 0), "等周泰实际后退并掉血"
        step = f-self.bird
        if step < 18:
            return (0, motion_key("28B", RIGHT, step) or 0), "血赵云接子龙朱雀"
        if (self.staggered and k == 8 and -45 <= h <= 0 and x >= 1490 and x-ax > 100
                and y >= 235 and 0 < c[28]["hp"] <= 680):
            return self._reset_line(f, s, c, m, 2)
        if (self.upper_entry and k == 8 and -49 <= h <= 0 and y >= 196 and x >= 1390
                and 0 < c[28]["hp"] <= 610 and step >= 126 and min(ay, by) >= 168
                and all(team.get(i, {}).get("gauge_full") for i in (1, 2))):
            return self._reset_line(f, s, c, m, 2)
        if self.cross is None:
            if step > 168 or k not in (8, 12) or abs(ay-y) > 17:
                return self._stop()
            if (step >= 126 and b["mode"] == 2 and x <= bx < x+54 and c[28]["hp"] <= self.hp-135):
                self.cross = f
            else:
                hit = step >= 47 and c[28]["hp"] < self.hp-20 and (f-self.tap+1) % 10 < 4
                return (RIGHT | (A if hit else 0), 0), "子龙朱雀持续伤害时，赤峰剑补普通攻击"
        t = f-self.cross
        if self.retreat is None:
            if t > 635:
                return self._stop()
            if x >= 1440 and k == 8 and c[28]["hp"] <= 580 and y < 206:
                self.retreat = f
            else:
                first, second = _melee(t+5, enemy, a, b, tolerance=11, reach=270)
                if t < 18:
                    second = RIGHT if t < 8 else LEFT
                elif t < 60:
                    second = motion_key("28A", LEFT, t-18) or 0
                return (first, second), "血赵云过身后转向左，大鹏展翅接落点"
        t = f-self.retreat
        if t < 70:
            return tuple(LEFT | (DOWN if v < 222 else 0) for v in (ay, by)), "向左下避开周泰的回冲"
        if t > 200 and k == 3 and (self.block is None or f-self.block >= 64):
            self.block = f
        guard = self.block is not None and f-self.block < 24
        if (self.finish is None and c[28]["hp"] <= 268 and k == 8 and x >= 1470
                and ax-x < -160 and bx < ax and any(c.get(j, {}).get("role") == 53
                    and c[j].get("hp") and positioned(m.get(j, {})) and m[j]["world_x"] < bx
                    for j in (29, 30))):
            self.finish, self.block = f, None
        if self.finish is not None:
            return self._counter(f, s, c, m)
        return _melee(t, enemy, a, b, block=guard), "周泰返身先挡，刀停后双人交错普攻"

    def _counter(self, f, s, c, m):
        enemy, a, b = m[28], m[36], m[37]
        x, y = enemy["world_x"], enemy["world_y"]
        t = f-self.finish
        if (self.breakout is None and x <= 706 and a["world_x"] <= 838
                and c[28]["hp"] <= 155 and enemy["mode"] == 8):
            self.breakout = f
        if self.breakout is not None:
            return self._last(f, s, c, m)
        if enemy["mode"] == 3 and (self.block is None or f-self.block >= 64):
            self.block = f
        adds = [m[j] for j in (29, 30) if c.get(j, {}).get("role") == 53 and c[j].get("hp")
                and positioned(m.get(j, {})) and m[j]["mode"] in (2, 3)]
        if t < 180 and adds:
            keys = []
            for seat, body in ((1, a), (2, b)):
                ax, ay = body["world_x"], body["world_y"]
                target = min(adds, key=lambda v: abs(v["world_x"]-ax)+4*abs(v["world_y"]-ay))
                tx, ty = target["world_x"], target["world_y"]
                side = RIGHT if tx > ax else LEFT
                if (seat == 2 and t == 5 and side == LEFT and b["mode"] == 2
                        and item_ready(s, 2, "0x022A", 1)):
                    self.gold = True
                    keys.append(D)
                elif seat == 2 and self.gold and t < 9:
                    keys.append(0)
                elif abs(ty-ay) > 12:
                    keys.append(side | (UP if ty < ay else DOWN))
                else:
                    keys.append(side | (A if t % 10 < 4 else 0))
            return tuple(keys), "周泰退到右侧，回头截住刀兵，血赵云核对金珠"
        if t < 96:
            return (DOWN, DOWN), "避开周泰回身跳斩"
        guard = self.block is not None and f-self.block < 24
        return _melee(t+6, enemy, a, b, block=guard), "周泰冲回先挡再追"

    def _last(self, f, s, c, m):
        t = f-self.breakout
        enemy = m[28]
        x, y = enemy["world_x"], enemy["world_y"]
        if t < 100:
            return ((DOWN | (LEFT if t > 50 else 0)),)*2, "周泰退到左边界，两人向下避冲刺"
        if (not self.landing and c[28]["hp"] <= 12 and enemy["mode"] == 3
                and not enemy["vertical_offset"] and x <= m[36]["world_x"] and m[36]["world_x"] > 1200
                and not -40 < m[37]["vertical_offset"] < 0):
            self.landing = True
            self.cool.clear()
        keys = []
        for slot in (36, 37):
            body = m[slot]
            u, v = body["world_x"], body["world_y"]
            if slot in self.cool:
                command, face, when = self.cool[slot]
                key = motion_key(command, face, f-when)
                if key is not None:
                    keys.append(key)
                    continue
            side = LEFT if x < u else RIGHT
            if abs(y-v) > 13:
                key = UP if y < v else DOWN
            elif abs(x-u) > 114:
                key = side
            elif ((slot == 37 or self.landing) and body["mode"] == 2 and not body["vertical_offset"]
                  and abs(x-u) <= 93 and abs(y-v) <= 12
                  and (slot not in self.cool or f-self.cool[slot][2] > 45)):
                if slot == 37 and not self.rush and (s.get("players") or {}).get(2, {}).get("gauge_full"):
                    command = "46B"
                    self.rush = True
                else:
                    command = "28A" if slot == 37 else "236A"
                self.cool[slot] = command, side, f
                key = motion_key(command, side, 0)
            else:
                key = side | (A if (t+6+slot*5) % 10 < 4 else 0)
            keys.append(key)
        return tuple(keys), "盯住周泰的落点，血赵云转身追击，普通孔明等回身斩落地"

    def _reset_line(self, f, s, c, m, relay):
        self.relay, self.since = relay, f
        self.turn = self.lift = self.tap = self.bird = None
        return self._low_return(f, s, c, m)

    def _low_return(self, f, s, c, m):
        """Reset above the floor charge. Every hold and hit needs a new observation."""
        foe, a, b = m[28], m[36], m[37]
        x, y, k, h = (foe[key] for key in ("world_x", "world_y", "mode", "vertical_offset"))
        ax, bx = a["world_x"], b["world_x"]
        team = s.get("players") or {}
        p, q = team.get(1, {}), team.get(2, {})
        last = self.relay == 3
        if p.get("open_panel") or q.get("open_panel") and self.water is None:
            return self._stop()
        if self.regroup and self.turn is None:
            return self._below_charge(f, s, c, m)
        if self.turn is None:
            if f-self.since > 256 or min(a["world_y"], b["world_y"]) < 145:
                return self._stop()
            side = LEFT | UP
            first = side if ax >= 1210 else 0
            second = side if (bx >= 1200 if last else first) else 0
            if last and not second:
                # Use one water only after Zhao Yun has spent his last bar,
                # with both seats safely above the charge. Keep the book.
                if (self.water is None and q.get("gauge_full") == 0 and p.get("gauge_full")
                        and (bag(q) or {}).get("0x021B") == 1 and c[28]["hp"] <= 270
                        and y-max(a["world_y"], b["world_y"]) >= 35):
                    self.water = _Seal(f, "0x021B", 1, once=True)
                if self.water is not None and not self.water.done:
                    second = self.water.poll(f, s, 2, q, b)
                    return (first, second), "避开周泰的冲锋，血赵云气空才喝神龙古水"
            if first or k != 2 or h or not 0 < x-ax <= (105 if last else 50):
                return (first, second), "周泰从下沿回冲，向左上错线等他靠近"
            if (a["mode"] != 2 or not p.get("gauge_full") or not q.get("gauge_full")
                    or y-max(a["world_y"], b["world_y"]) < 30 or q.get("open_panel")):
                return self._stop()
            self.turn = f
        if self.lift is None:
            age = f-self.turn
            if age > 105:
                return self._stop()
            if k != 12:
                if self.regroup:
                    item = self.water.poll(f, s, 2, q, b) if self.water and not self.water.done else 0
                    return (motion_key("82B", RIGHT, age) or 0, item), "周泰回冲，普通孔明开八阵图"
                return (motion_key("82B", RIGHT, age) or 0, 0), "周泰从下路靠近，普通孔明再开八阵图"
            self.lift = f
        if self.tap is None:
            age = f-self.lift
            if age > 210 or k != 12:
                return self._stop()
            keys = []
            # After dodging above a very short pass, face the sword toward the
            # landing before A. A neutral tap while facing left misses the hit.
            sword = 23 if self.short_pull and self.relay == 1 else 27
            for body, reach in ((a, sword), (b, 32)):
                dx, dy = x-body["world_x"]-reach, y-body["world_y"]
                keys.append((DOWN if dy > 4 else UP if dy < -4 else 0)
                            | (RIGHT if dx > 5 else LEFT if dx < -6 else 0))
            if self.regroup:
                if self.water and not self.water.done:
                    keys[1] = self.water.poll(f, s, 2, q, b)
                # A correction after retreat must not turn the spear back
                # to the left just before the aerial hit.
                turn_end = 114 if self.dry_start else 117
                if self.relay and 112 <= age < turn_end and 0 < x-bx <= 54:
                    keys[1] = RIGHT
                if self.relay and age >= turn_end and (5 if self.high else 10) < x-bx < 45:
                    keys[1] &= ~(LEFT | RIGHT)
                if self.deep_pull and self.relay and age >= 85 and 10 <= x-ax <= 38:
                    # The charge may have crossed behind the sword. Finish
                    # the turn while Zhou Tai is still high, before tapping A.
                    keys[0] &= ~(LEFT | RIGHT)
                    if face_left(s, p) is True:
                        keys[0] |= RIGHT
            if any(keys) or age < 70 or not -60 <= h < 0 or a["mode"] != 2 or b["mode"] != 2:
                if self.deep_pull and self.relay and age > 60 and b["mode"] == 2:
                    # Match the actual landing lane before committing A.
                    dx, dy = x-bx-32, y-b["world_y"]
                    keys[1] = (LEFT if dx < -4 else RIGHT if dx > 4 else 0) | (UP if dy < -1 else DOWN if dy > 1 else 0)
                return tuple(keys), "周泰浮起后，剑枪一起对准下沿的落点"
            self.tap, self.hp, self.where = f, c[28]["hp"], x
        if self.bird is None:
            wait = f-self.tap
            if wait > 52:
                return self._stop()
            # The spear may have turned left while aligning the second hit.
            # Re-face the falling target and give it room to move past the tip.
            lo, hi = (60, 69) if self.upper_entry else (27, 53)
            if (k == 8 and c[28]["hp"] < self.hp and -100 <= h < 0 and lo <= x-self.where <= hi
                    and 15 <= x-bx <= 90 and abs(y-b["world_y"]) <= 13 and b["mode"] == 2
                    and q.get("gauge_full")):
                self.bird = f
            else:
                turn = RIGHT if 6 <= wait < 11 and x > bx and (
                    self.upper_entry or self.deep_pull and face_left(s, q) is True) else 0
                return (RIGHT | A if wait < 4 else 0, turn), "赤峰剑点一下，核对周泰扣血并向右弹飞"
        t = f-self.bird
        if self.regroup:
            if (t >= 130 and k == 8 and -45 <= h <= 0 and x >= 1490
                    and self.relay < 2 and p.get("gauge_full") and c[28]["hp"] <= 700):
                return self._reset_line(f, s, c, m, self.relay+1)
            if (self.closing is None and self.relay == 2 and c[28]["hp"] <= 40 and t >= 125
                    and k in (1, 2, 3) and not h and 0 < x-bx <= 73 and abs(y-b["world_y"]) <= 15
                    and q.get("gauge_full") and b["mode"] in (2, 3)):
                self.closing = f, "46B"
            if self.closing:
                age = f-self.closing[0]
                if age > 134:
                    return self._stop()
                return (DOWN if a["world_y"] < 215 else 0, motion_key("46B", RIGHT, age) or 0), "周泰回身，血赵云用猛龙出闸收尾"
            if t > 370:
                return self._stop()
        elif (not last and t % 10 == 8 and k == 8 and not h and y >= 235 and x >= 1550
                and x-bx >= 200 and ax >= 1355 and c[28]["hp"] <= 270):
            return self._reset_line(f, s, c, m, 3)
        elif t > 310 or k not in (8, 12):
            return self._stop()
        first = RIGHT if t >= 18 else 0
        if t >= 47 and (f-self.tap+1) % 10 < 4:
            first |= A
        second = motion_key("28B", RIGHT, t) or 0
        if t >= 118:
            second = RIGHT | (A if t % 10 < 4 else 0)
        return (first, second), "血赵云出子龙朱雀，普通孔明贴近补赤峰剑普通攻击"
