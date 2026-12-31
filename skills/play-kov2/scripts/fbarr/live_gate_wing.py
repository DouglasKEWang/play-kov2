"""Protect a wounded sword and spear pair from the two ambushes after Zhou Tai."""
if __package__:
    from . import reactions
    from .live_moves import motion_key
    from .live_throw import positioned
    from .pgm import RIGHT
else:
    import reactions
    from live_moves import motion_key
    from live_throw import positioned
    from pgm import RIGHT


class GateWing:
    """Called after WeaponRoutes verifies both heroes and their feet."""

    volley = storm = None

    def poll(self, f, s, c, m):
        p, z = s["players"][1], s["players"][2]
        if (s.get("pause_combat") or p.get("open_panel") or z.get("open_panel")
                or p.get("weapon_id_hint") != "0x0262" or z.get("weapon_id_hint") != "0x0243"):
            return
        a, b = m[36], m[37]
        if self.volley is not None and 0 < f-self.volley < 90:
            if self.last != f-1 or b["mode"] not in (2, 6):
                return
            self.last = f
            return (0, motion_key("82B", RIGHT, f-self.volley) or 0), "长枪阵拦两侧伏兵，普通孔明留在阵中"
        if self.storm is not None:
            age = f-self.storm
            if not 0 < age < 110 or self.storm_last != f-1:
                return
            self.storm_last = f
            return self._cover(age)
        if (s.get("section_signal") not in (1, 2) or a["mode"] != 2 or b["mode"] != 2
                or a["vertical_offset"] or b["vertical_offset"] or max(c[36]["hp"], c[37]["hp"]) > 45
                or abs(a["world_x"]-b["world_x"]) > 40 or abs(a["world_y"]-b["world_y"]) > 18):
            return
        foes = [j for j in range(28, 36) if c.get(j, {}).get("hp")]
        if s.get("section_signal") == 1:
            if (self.volley is not None or p.get("gauge_full") != 0 or (z.get("gauge_full") or 0) < 3
                    or not 140 <= b["world_x"] <= 265 or not 365 <= b["world_y"] <= 430):
                return
            landings = [j for j in foes if c[j].get("role") == 59 and positioned(m.get(j, {}))
                        and m[j]["mode"] == 1 and m[j]["vertical_offset"] < 0
                        and abs(m[j]["world_y"]-b["world_y"]) <= 24]
            if (any(m[j]["world_x"] < a["world_x"] for j in landings)
                    and any(m[j]["world_x"] > b["world_x"] for j in landings)):
                self.last = self.volley = f
                self.targets = tuple(j-27 for j in landings)
                return (0, motion_key("82B", RIGHT, 0)), "两侧伏兵同时跳入，血赵云长枪阵护住赤峰剑"
            return
        if (len(foes) != 5 or not p.get("gauge_full") or not 1300 <= a["world_x"] <= 1640
                or not 252 <= a["world_y"] <= 340 or reactions.face_left(s, p) is not False
                or any(c[j].get("role") != 70 or not positioned(m.get(j, {})) for j in foes)):
            return
        # The first bird can already be overhead before the trailing two
        # have entered the screen. Strike upwards as the storm starts.
        if any(m[j]["vertical_offset"] < -40 and abs(m[j]["world_x"]-b["world_x"]) <= 35
               and abs(m[j]["world_y"]-b["world_y"]) <= 14 for j in foes):
            self.storm_last = self.storm = f
            self.storm_targets = tuple(j-27 for j in foes)
            return self._cover(0)

    @staticmethod
    def _cover(age):
        return (motion_key("46B", RIGHT, age) or 0,
                motion_key("28A", RIGHT, age) or 0), "鹰已压到头顶，大鹏展翅迎击，普通孔明落雷术拦后排"
