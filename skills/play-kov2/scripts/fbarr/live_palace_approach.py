"""Use blood Zhao Yun's reserve to protect the two lanes before the palace."""
if __package__:
    from .live_huarong import _Seal
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .pgm import LEFT, RIGHT, UP
else:
    from live_huarong import _Seal
    from live_moves import motion_key
    from live_throw import bag, positioned
    from pgm import LEFT, RIGHT, UP


class PalaceApproach:
    dragon = None

    def __init__(self):
        self.last = self.casting = None
        self.used = set()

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
        if ((s.get("chapter"), s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal"))
                != (5, 7, 3, 5) or s.get("boss") or s.get("second_boss") or s.get("pause_combat")
                or s.get("exit_hint") or s.get("transition") or s.get("prompt")
                or any(c.get(k, {}).get("hp") for k in (38, 39))):
            return
        for i, role, char, weapon in ((1, 5, 5, "0x024D"), (2, 13, 11, "0x0243")):
            p = (s.get("players") or {}).get(i, {})
            u, body = c.get(35+i, {}), m.get(35+i, {})
            if (p.get("character_id") != char or p.get("weapon_id_hint") != weapon or p.get("form_hint")
                    or p.get("open_panel") or u.get("role") != role or u.get("form") != role
                    or not u.get("hp") or not positioned(body) or body["vertical_offset"]):
                return
        a, b = m[36], m[37]
        if current is None:
            if a["mode"] != 2 or b["mode"] != 2:
                return
            bars = s["players"][2].get("gauge_full")
            group = [k for k in range(28, 36) if c.get(k, {}).get("hp")
                     and positioned(m.get(k, {})) and m[k]["mode"] == 1
                     and 160 <= m[k]["world_y"] <= 247 and abs(m[k]["world_x"]-b["world_x"]) < 210]
            if len(group) < 2:
                return
            foes = {c[k].get("role") for k in group}
            near = min(m[k]["world_x"] for k in group)-b["world_x"]
            if (foes <= {58, 59} and bars == 5 and 940 <= b["world_x"] <= 1020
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
        if (age >= (38 if lane == "foot" else 42) or a["mode"] != 2
                or b["mode"] not in (2, 6) or age < 3 and b["mode"] != 2):
            return
        self.casting = current
        first = LEFT if lane == "foot" else LEFT | UP
        return (first, motion_key("82B", RIGHT, age) or 0), "普通孔明让开突袭路线，血赵云长枪阵接进场兵"
