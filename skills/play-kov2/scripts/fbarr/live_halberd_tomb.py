"""The Wu river-bank exit with Chifeng, the spear and a spare halberd."""
if __package__:
    from .live_halberd import HALBERD, SPEAR
    from .live_moves import motion_key
    from .live_throw import bag, positioned, standing
    from .live_items import WATER
    from .pgm import C, DOWN, LEFT, RIGHT
    from .reactions import face_left
else:
    from live_halberd import HALBERD, SPEAR
    from live_moves import motion_key
    from live_throw import bag, positioned, standing
    from live_items import WATER
    from pgm import C, DOWN, LEFT, RIGHT
    from reactions import face_left


class RiverExit:
    """Do not treat an unchanged register from the far bank as a visible enemy."""
    last = first = volley = bolt = None

    def __init__(self):
        self.footprints = {}

    def observe(self, f, s, c, m):
        if not self.footprints and not (bag((s.get("players") or {}).get(2, {})) or {}).get(HALBERD):
            return c
        visible = {e.get("slot") for e in (*s.get("enemies", ()), *s.get("edge_attacks", ()))}
        old, self.footprints = self.footprints, {}
        cx = (s.get("camera") or {}).get("x")
        entrance = s.get("section_signal") == 3 and cx == 0
        stale = set()
        for i in range(28, 36):
            actor, h = c.get(i, {}), m.get(i, {})
            role = actor.get("role")
            if (i-27 in visible or role not in (48, 59) or not actor.get("hp")
                    or role != actor.get("form") or not positioned(h) or h["mode"] not in (2, 8)):
                continue
            key = i, role, actor["hp"], h["world_x"], h["world_y"], h["mode"], h["vertical_offset"]
            # Track only soldiers already more than two full screens beyond
            # the left camera stop. Reuse of the slot invalidates the record.
            if key not in old and not (entrance and h["world_x"] > 896):
                continue
            n = self.footprints[key] = old.get(key, 0) + 1
            if n > 75:
                stale.add(i)
        return {k: actor for k, actor in c.items() if k not in stale} if stale else c

    def poll(self, f, s, c, m, keys, busy):
        ps = s.get("players") or {}
        p, q = ps.get(1, {}), ps.get(2, {})
        a, b = m.get(36, {}), m.get(37, {})
        if (s.get("section_signal") not in (3, 4) or s.get("prompt") or s.get("transition")
                or s.get("boss") or s.get("second_boss") or s.get("position_suspended")
                or p.get("weapon_id_hint") != "0x0262" or q.get("weapon_id_hint") != SPEAR
                or not all(c.get(i, {}).get("role") == role == c[i].get("form") and c[i].get("hp")
                           for i, role in ((36, 5), (37, 13)))
                or not positioned(a) or not positioned(b)):
            return
        if s.get("section_signal") == 4 and not s.get("pause_combat"):
            order = self._barrels(f, s, c, m, p, q, keys, busy)
            if order:
                return order
        if self.first is None:
            if (busy or s.get("section_signal") != 3 or s.get("pause_combat")
                    or not standing(p, a) or not standing(q, b)
                    or not (bag(q) or {}).get(HALBERD) or abs(a["world_x"]-b["world_x"]) > 35
                    or min(a["world_y"], b["world_y"]) > 205):
                return
            snakes = [m[k] for k in range(28, 36) if c.get(k, {}).get("role") == 72
                      and c[k].get("hp") and positioned(m.get(k, {})) and m[k]["mode"] == 2]
            if len(snakes) != 2 or any(h["world_x"] >= b["world_x"] for h in snakes):
                return
            high, low = sorted(snakes, key=lambda h: h["vertical_offset"])
            if (not -36 <= low["vertical_offset"] < 0 or high["vertical_offset"] > -125
                    or not 120 <= a["world_x"]-low["world_x"] <= 210):
                return
            self.first = f
        age = f-self.first
        if age < 12 and (not age or self.last == f-1) and all(h["mode"] in (2, 3, 6) for h in (a, b)):
            self.last = f
            return "两蛇错时下落，迎风掸尘配大鹏展翅穿过落锤", (
                motion_key("236A", RIGHT, age) or 0, motion_key("28A", RIGHT, age) or 0)
        if s.get("section_signal") != 4 or s.get("pause_combat"):
            return
        if self.volley is None:
            if (busy or keys != (RIGHT | C, RIGHT | C) or not standing(p, a) or not standing(q, b)
                    or a["world_y"] < 236 or not 12 <= a["world_y"]-b["world_y"] <= 32
                    or abs(a["world_x"]-b["world_x"]) > 35 or not 540 <= b["world_x"] <= 625
                    or (q.get("gauge_full") or 0) < 2
                    or not any(c.get(i, {}).get("role") == 72 and c[i].get("hp")
                               and positioned(m.get(i, {})) and m[i]["mode"] == 8 and -6 <= m[i]["vertical_offset"] < 0
                               and 305 < b["world_x"]-m[i]["world_x"] < 445 for i in range(28, 36))):
                return
            self.volley = f
        delay = f-self.volley
        if 0 <= delay < 12 and (not delay or self.last == f-1) and b["mode"] in (2, 3, 6):
            self.last = f
            return "后蛇将落地，血赵云开长枪阵，孔明留气", (0, motion_key("82B", RIGHT, delay) or 0)

    def _barrels(self, f, s, c, m, p, q, keys, busy):
        # Past the pins each hero can be pinned by a separate barrel. Spend
        # the last bar only with a confirmed bottle and the other seat free.
        a, b = m[36], m[37]
        if self.bolt is None:
            if (busy or keys != (DOWN, DOWN) or not standing(p, a) or not standing(q, b)
                    or not face_left(s, p) or not 215 <= b["world_x"]-a["world_x"] <= 345
                    or p.get("gauge_full") != 1 or (q.get("gauge_full") or 0) < 2
                    or (bag(p) or {}).get(WATER) != 1 or (bag(q) or {}).get(HALBERD) != 1):
                return
            enemies = [m[i] for i in range(28, 36) if c.get(i, {}).get("role") == 65
                       and c[i].get("form") == 65 and c[i].get("hp") and positioned(m.get(i, {}))
                       and m[i]["mode"] == 2 and not m[i]["vertical_offset"]]
            if len(enemies) != 2:
                return
            near, far = sorted(enemies, key=lambda h: h["world_x"])
            if (not 0 < near["world_x"]-a["world_x"] <= 45 or abs(a["world_y"]-near["world_y"]) > 16
                    or not 0 < far["world_x"]-b["world_x"] <= 88 or abs(b["world_y"]-far["world_y"]) > 28):
                return
            self.bolt = f
        age = f-self.bolt
        if (0 <= age < 12 and (not age or self.last == f-1)
                and a["mode"] in (2, 3, 6) and not p.get("open_panel")):
            self.last = f
            return "两侧木桶人同时贴近，孔明回身落雷", (motion_key("46B", LEFT, age) or 0, keys[1])
