"""Use blood Zhao Yun's reserve to protect the two lanes before the palace."""
if __package__:
    from .item_terrain import RIPPLES
    from .live_huarong import _Seal
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .pgm import A, D, LEFT, RIGHT, UP
    from .kov2_state import item_ready
    from .reactions import face_left
else:
    from item_terrain import RIPPLES
    from live_huarong import _Seal
    from live_moves import motion_key
    from live_throw import bag, positioned
    from pgm import A, D, LEFT, RIGHT, UP
    from kov2_state import item_ready
    from reactions import face_left


class PalaceApproach:
    dragon = troops = flank = None

    def __init__(self):
        self.last = self.casting = None
        self.used = set()

    def _cover(self, f, s, c, m, last):
        """Shield the wounded swordsman while his partner recovers a charge."""
        p, q = s["players"][1], s["players"][2]
        a, b = m[36], m[37]
        smoke = getattr(self, "smoke", None)
        if smoke is not None and 0 < f-smoke[0] < 9 and last == f-1:
            stock = bag(p)
            used = stock is not None and stock.get("0x022C", 0) == smoke[1]-1
            return (0, RIGHT), "烟雾弹已扣件，继续穿过合围" if used else "孔明松手，血赵云沿原路前进"
        if (smoke is None and s.get("section_signal") == 3 and a["mode"] == b["mode"] == 2
                and 156 <= b["world_x"] - a["world_x"] <= 252 and 6 <= b["world_y"] - a["world_y"] <= 42
                and s.get("sprites") and not any(row[-1] in RIPPLES for row in s["sprites"] if len(row) == 7)
                and face_left(s, p) is False and item_ready(s, 1, "0x022C")):
            incoming = any(c.get(i, {}).get("role") == 59 and c[i].get("hp") and positioned(m.get(i, {}))
                           and m[i]["mode"] == 1 and -50 <= m[i]["vertical_offset"] <= -16
                           and 104 <= m[i]["world_x"] - b["world_x"] <= 146
                           and abs(m[i]["world_y"] - b["world_y"]) <= 12 for i in range(28, 36))
            if incoming:
                self.smoke = f, p["hud_item_count"]
                return (D, RIGHT), "前排跃向血赵云，孔明提前投烟雾弹拦截"
        if c[36]["hp"] > 12 and (self.troops is None or self.troops.done):
            return
        x, xx = a["world_x"], b["world_x"]
        if self.troops is None and 940 <= x <= 1020 and 0 <= x-xx <= 220:
            incoming = [k for k in range(28, 36) if c.get(k, {}).get("role") in (58, 59) and c[k].get("hp")
                        and positioned(m.get(k, {})) and m[k]["mode"] == 1
                        and 65 <= m[k]["world_x"]-x <= 200]
            count = (bag(p) or {}).get("0x0223", 0)
            if (len(incoming) >= 2 and a["mode"] == b["mode"] == 2 and q.get("gauge_full") == 0
                    and count and p.get("panel_closed")):
                self.troops = _Seal(f, "0x0223", count, once=True)
        if self.troops is not None and not self.troops.done:
            if f != self.troops.start and last != f-1 or f-self.troops.start > 130:
                self.troops.done = True
                return
            key = self.troops.poll(f, s, 1, p, a)
            return (key, UP), "第二批枪兵落地，普通孔明用水兵策，血赵云上移"
        if self.troops is not None and self.troops.sent is not None and f-self.troops.start < 45:
            return (UP, UP), "两人离开长枪冲刺线"
        blades = [k for k in range(28, 36) if c.get(k, {}).get("role") == 53 and c[k].get("hp")]
        if len(blades) != 1 or not 1050 <= x <= 1460:
            return
        k = blades[0]
        e = m.get(k, {})
        if self.flank is None:
            if (not positioned(e) or e["mode"] != 3 or c[k]["hp"] > 25
                    or not 125 <= e["world_x"]-x <= 240 or abs(e["world_y"]-a["world_y"]) > 18
                    or not 0 <= xx-e["world_x"] < 55 or a["mode"] != 2 or b["mode"] != 2):
                return
            self.flank = f
        if 0 <= f-self.flank < 90 and last == f-1:
            return (UP, LEFT | (A if (f-self.flank) % 10 < 4 else 0)), "普通孔明上移避刀，血赵云从背后收掉末兵"

    def _last_charge(self, f, s, c, m):
        """Refill both seats off the lower rail after the second hold fades."""
        if ((s.get("boss") or {}).get("name") != "孙权" or s.get("second_boss")
                or s.get("transition") or s.get("prompt") or s.get("exit_hint")
                or any(c.get(k, {}).get("hp") for k in (38, 39))
                or (s.get("effects") or {}).get("shared_status_ticks")):
            return
        team = s.get("players") or {}
        if set(team) != {1, 2} or self.dragon and self.dragon.done:
            return
        for i, role, hero, weapon in ((1, 5, 5, "0x024D"), (2, 13, 11, "0x0243")):
            p, actor = team[i], c.get(35+i, {})
            if (actor.get("role") != role or actor.get("form") != role or not actor.get("hp")
                    or p.get("character_id") != hero or p.get("weapon_id_hint") != weapon
                    or p.get("form_hint") or not positioned(m.get(35+i, {}))):
                return
        a, b, z = m[36], m[37], m.get(28, {})
        boss = c.get(28, {})
        if boss.get("role") != 9 or boss.get("form") != 9 or not boss.get("hp") or not positioned(z):
            return
        if self.dragon is None:
            if (boss["hp"] > 180 or z["mode"] != 8 or z["vertical_offset"] or z["world_y"] < 234
                    or not 30 <= a["world_x"]-z["world_x"] <= 88
                    or not 205 <= b["world_x"]-z["world_x"] <= 285
                    or (bag(team[2]) or {}).get("0x0212") != 1 or s.get("pause_combat")):
                return
            for i, feet in ((1, a), (2, b)):
                if (team[i].get("gauge_full") != 0 or team[i].get("lives_with_current") != 1
                        or not team[i].get("panel_closed") or c[35+i]["hp"] > 10
                        or feet["mode"] != 2 or feet["vertical_offset"] or feet["world_y"] < 235):
                    return
            self.dragon = _Seal(f, "0x0212", 1, once=True)
        # A shared status can reject D without consuming the artifact.
        # The wheel checks the selected slot and count before one press.
        key = self.dragon.poll(f, s, 2, team[2], b)
        return (UP if a["world_y"] > 209 else 0, key), "普通孔明向上避开回击，血赵云等八阵图结束后用青龙神器"

    def poll(self, f, s, c, m):
        last = self.last
        self.last, current, self.casting = f, self.casting, None
        if (s.get("chapter"), s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal")) == (5, 7, 3, 6):
            return self._last_charge(f, s, c, m)
        sword = (s.get("players") or {}).get(1, {}).get("weapon_id_hint") == "0x0262"
        choosing = (sword and self.troops is not None and not self.troops.done
                    and s["players"][1].get("open_panel") == "items")
        if ((s.get("chapter"), s.get("chapter_signal"), s.get("phase_byte")) != (5, 7, 3)
                or s.get("section_signal") not in ((3, 4, 5) if sword else (5,))
                or s.get("boss") or s.get("second_boss") or s.get("pause_combat") and not choosing
                or s.get("exit_hint") or s.get("transition") or s.get("prompt")
                or any(c.get(k, {}).get("hp") for k in (38, 39))):
            return
        for i, role, char, weapon in ((1, 5, 5, "0x0262" if sword else "0x024D"), (2, 13, 11, "0x0243")):
            p = (s.get("players") or {}).get(i, {})
            u, body = c.get(35+i, {}), m.get(35+i, {})
            if (p.get("character_id") != char or p.get("weapon_id_hint") != weapon or p.get("form_hint")
                    or p.get("open_panel") and not (i == 1 and choosing)
                    or u.get("role") != role or u.get("form") != role
                    or not u.get("hp") or not positioned(body) or body["vertical_offset"]):
                return
        a, b = m[36], m[37]
        if current is None:
            if sword:
                cover = self._cover(f, s, c, m, last)
                if cover is not None:
                    return cover
            if a["mode"] != 2 or b["mode"] != 2:
                return
            bars = s["players"][2].get("gauge_full")
            group = [k for k in range(28, 36) if c.get(k, {}).get("hp")
                     and positioned(m.get(k, {})) and m[k]["mode"] == 1
                     and 160 <= m[k]["world_y"] <= 247
                     and abs(m[k]["world_x"]-b["world_x"]) < (215 if sword else 210)]
            if len(group) < 2:
                return
            foes = {c[k].get("role") for k in group}
            near = min(m[k]["world_x"] for k in group)-b["world_x"]
            if sword:
                # Bypassing the turtle room brings the blades down onto the
                # first barrier. Wait for the front one to reach spear range.
                if (foes <= {58, 59} and c[36]["hp"] <= 12 and bars in (1, 2, 3, 4, 5)
                        and 210 <= b["world_x"] <= 350 and 0 <= near <= 140
                        and abs(a["world_x"]-b["world_x"]) <= 60
                        and all(m[k]["world_y"] > b["world_y"] for k in group)):
                    lane = "lower"
                elif (foes == {53} and bars in (3, 4, 5) and 900 <= b["world_x"] <= 1020
                      and abs(a["world_x"]-b["world_x"]) <= 60 and 0 <= near <= 45):
                    lane = "blades"
                else:
                    return
            elif (foes <= {58, 59} and bars == 5 and 940 <= b["world_x"] <= 1020
                    and 12 <= near <= 65 and abs(a["world_x"]-b["world_x"]) < 60):
                lane = "foot"
            elif (foes == {53} and len(group) >= 3 and bars in (4, 5)
                  and 1440 <= b["world_x"] <= 1540 and -36 <= near <= 0
                  and any(m[k]["vertical_offset"] < -55 for k in group)):
                lane = "air"
            else:
                return
            if lane in self.used:
                return
            self.used.add(lane)
            current = f, lane, tuple(k-27 for k in group)
        elif last != f-1:
            return
        start, lane, targets = current
        age = f-start
        if (sword != (lane in ("blades", "lower")) or age >= (38 if lane == "foot" else 42) or a["mode"] != 2
                or b["mode"] not in (2, 6) or age < 3 and b["mode"] != 2):
            return
        self.casting = current
        first = UP if lane == "lower" else LEFT if lane == "foot" else LEFT | UP
        return (first, motion_key("82B", RIGHT, age) or 0), "普通孔明让开突袭路线，血赵云长枪阵接进场兵"
