"""Take the bottom lane after a confirmed knockback, then restore the spear."""
if __package__:
    from .live_halberd import HALBERD, SPEAR, Swap
    from .live_moves import motion_key
    from .live_throw import positioned, standing
    from .pgm import A, DOWN, LEFT, RIGHT, UP
else:
    from live_halberd import HALBERD, SPEAR, Swap
    from live_moves import motion_key
    from live_throw import positioned, standing
    from pgm import A, DOWN, LEFT, RIGHT, UP


def _lower(h, x):
    side = LEFT if h["world_x"] > x+6 else RIGHT if h["world_x"] < x-6 else 0
    return side | (DOWN if h["world_y"] < 244 else 0)


class Flank:
    """The straggler after a volley can be the last leopard or a decoy.

    Give it time to settle before exchanging. Face each approaching cat in
    turn, including a second one entering from behind the formation.
    """
    def __init__(self):
        self.swap = Swap()
        self.volley = None
        self.start = self.held = self.fight = self.clear = None
        self.last = self.lone = None
        self.done = False

    def cover(self, f, s, cats, a, b):
        p, q = s["players"][1], s["players"][2]
        if (s.get("section_signal") != 4 or p.get("weapon_id_hint") != "0x0262"
                or not self.swap.holding(q, SPEAR) or p.get("gauge_full") != 2
                or (q.get("gauge_full") or 0) < 4 or s.get("pause_combat")
                or not standing(q, b) or not standing(p, a) or len(cats) != 4
                or not all(h["mode"] == 2 and h["world_x"] < b["world_x"] for h in cats)
                or sum(h["world_y"] < b["world_y"] for h in cats) != 3
                or not any(h["world_y"] - b["world_y"] >= 40 for h in cats)
                or not 90 <= b["world_x"] - max(h["world_x"] for h in cats) <= 128):
            return False
        self.volley, self.gauge = f, q["gauge_full"]
        return True

    def poll(self, f, s, c, m, ready):
        if (self.done or (s.get("chapter"), s.get("chapter_signal"), s.get("phase_byte"),
                         s.get("section_signal")) != (5, 7, 3, 4)):
            return
        a, b = m.get(36, {}), m.get(37, {})
        players = s.get("players") or {}
        q = players.get(2, {})
        if not positioned(a) or not positioned(b):
            return
        cats = [i for i in range(28, 36) if c.get(i, {}).get("role") == 69 and c[i].get("hp")]
        safe = (len(cats) == 1 and positioned(m.get(cats[0], {})) and m[cats[0]]["mode"] == 8
                and b["world_x"] - m[cats[0]]["world_x"] >= 215)
        volley = getattr(self, "volley", None)
        if volley is not None:
            # Wait for the front pack to fall. The lower leopard can still
            # pass down the side, but a turn up the lane cancels the swap.
            safe = (len(cats) == 1 and positioned(m.get(cats[0], {})) and m[cats[0]]["mode"] == 2
                    and m[cats[0]]["world_y"] - b["world_y"] >= 30
                    and b["world_x"] - m[cats[0]]["world_x"] >= 40)
            if self.start is None:
                age = f-volley
                if age < 12:
                    return (0, motion_key("82B", LEFT, age) or 0), "血赵云长枪阵拦上路三只豹，孔明留两格气"
                if (age > 150 or not cats or s.get("boss") or s.get("transition")
                        or any(h["mode"] == 8 for h in (a, b))
                        or age > 36 and (q.get("gauge_full") or 0) >= self.gauge):
                    self.done = True
                    return
                if not safe or not any(
                        c.get(i, {}).get("role") == 69 and c[i].get("hp") == 0
                        and m.get(i, {}).get("mode") == 8 and m[i].get("vertical_offset") == 0
                        and m[i].get("world_x", 0) > b["world_x"] for i in range(28, 36)):
                    return (0, 0), "核对上路击倒和下路豹的位置"
        if self.start is None:
            if (not ready or not safe or s.get("prompt") or s.get("pause_combat")
                    or players.get(1, {}).get("weapon_id_hint") != "0x0262"
                    or not self.swap.holding(q, SPEAR) or not standing(q, b)
                    or not 1550 <= b["world_x"] <= 1650 or a["world_x"] < 1700
                    or max(a["world_y"], b["world_y"]) > 215):
                self.lone = None
                return
            if self.lone != cats[0] or self.last != f-1:
                self.lone, self.since = cats[0], f
            self.last = f
            if volley is None and f - self.since < 5:
                return
            self.start = f
        if (s.get("boss") or s.get("second_boss") or s.get("transition")
                or any(not c.get(i, {}).get("hp") for i in (36, 37))
                or any(c.get(i, {}).get("hp") for i in (38, 39))
                or any(c.get(i, {}).get("role") in (9, 53, 58, 59)
                       and c[i].get("hp") for i in range(28, 36)) or f-self.start > 900):
            self.done = True
            if self.swap.active:
                key = self.swap.poll(f, s, c, m, SPEAR, safe=False)
                if key is not None:
                    return (0, key), self.swap.label
            return
        if self.held is None:
            key = self.swap.poll(f, s, c, m, HALBERD, safe=safe)
            if key is not None:
                return (0, key), self.swap.label
            if not self.swap.holding(q, HALBERD):
                self.done = True
                return
            self.held = f
        if cats and self.clear is None:
            if (not self.swap.holding(q, HALBERD) or f-self.held > 510
                    or not all(positioned(m.get(i, {})) for i in cats)):
                return
            if self.fight is None:
                keys = _lower(a, 1546), _lower(b, 1435)
                close = min(a["world_y"], b["world_y"]) >= 235 and any(
                    abs(m[i]["world_x"]-b["world_x"]) < 120 and m[i]["world_y"] >= 210
                    and m[i]["mode"] == 2 for i in cats)
                if any(keys) and not close and f-self.held <= 86:
                    return keys, "普通孔明和血赵云到下沿分开站，避开豹扑"
                self.fight = f

            def intercept(h, offset):
                i = min(cats, key=lambda k: abs(m[k]["world_x"]-h["world_x"])
                        + 3*abs(m[k]["world_y"]-h["world_y"]))
                face = RIGHT if m[i]["world_x"] >= h["world_x"] else LEFT
                return face | (A if (f-self.fight+offset) % 10 < 4 else 0)

            return (intercept(a, 0), intercept(b, 5)), "赤峰剑和真方天画戟交错拦截，转身防后扑"
        if self.clear is None:
            self.clear = f
        if self.swap.confirmed != SPEAR or self.swap.active:
            key = self.swap.poll(f, s, c, m, SPEAR, safe=not cats)
            if key is not None:
                return (0, key), self.swap.label
            if not self.swap.holding(q, SPEAR):
                if not cats and f-self.clear < 100:
                    return (0, 0), "等血赵云收招再换回红缨梨花枪"
                return
        # A dead leopard still has a blinking edge sprite for a short time.
        if not cats and f-self.clear < 270 and all(
                type(e.get("slot")) is int and c.get(e["slot"]+27, {}).get("hp") == 0
                for e in s.get("edge_attacks", ())):
            return (_lower(a, 1540), 0), "收戟换回红缨梨花枪，下沿等孙权"


class Leopard:
    def __init__(self):
        self.swap = Swap()
        self.start = self.held = self.cast = self.ko = None
        self.returning = self.done = False

    def poll(self, f, s, c, m):
        if (self.done and self.ko and self.swap.confirmed == SPEAR and f - self.ko < 255
                and s.get("section_signal") == 4 and not s.get("boss")
                and not any(c.get(i, {}).get("role") in (9, 53, 58, 59, 69)
                            and c[i].get("hp") for i in range(28, 36))):
            return (0, 0), "豹已倒，等孙权入场，避开中线喷火口"
        if (self.done or s.get("chapter_signal") != 7 or s.get("phase_byte") != 3
                or s.get("section_signal") not in (4, 5)):
            return
        p = (s.get("players") or {}).get(2, {})
        a, b = m.get(36, {}), m.get(37, {})
        if not positioned(a) or not positioned(b):
            return
        cats = [k for k in range(28, 36) if c.get(k, {}).get("role") == 69 and c[k].get("hp")]
        if self.start is None:
            if (s.get("boss") or s.get("pause_combat") or s.get("prompt")
                    or not self.swap.holding(p, SPEAR) or not 1 <= len(cats) <= 2
                    or not all(positioned(m.get(k, {})) for k in cats)
                    or min(a["world_y"], b["world_y"]) < 238 or not 30 < a["world_x"] - b["world_x"] < 168
                    or not 1320 <= b["world_x"] <= 1510 or not standing(p, b)):
                return
            ready = [k for k in cats if c[k]["hp"] > 65 and m[k]["mode"] in (2, 3)
                     and not m[k]["vertical_offset"] and abs(m[k]["world_y"] - b["world_y"]) <= 9
                     and 213 <= m[k]["world_x"] - b["world_x"] <= 290]
            if (len(ready) != 1 or any(m[k]["mode"] != 8 or m[k]["vertical_offset"] >= 0
                                       for k in cats if k != ready[0])):
                return
            self.start, self.target = f, ready[0]
        target = m.get(self.target, {})
        alive = self.target in cats and positioned(target)
        if f - self.start > 460:
            self.done = True
            return
        if self.held is None:
            safe = (alive and target["world_x"] - b["world_x"] >= 173 and not s.get("boss")
                    and all(k == self.target or m.get(k, {}).get("mode") == 8 for k in cats))
            key = self.swap.poll(f, s, c, m, HALBERD, safe=safe)
            if key is not None:
                return (0, key), self.swap.label
            if not self.swap.holding(p, HALBERD):
                self.done = True
                return
            self.held = f
        if self.cast is None and alive and not self.returning:
            dx = target["world_x"] - b["world_x"]
            dy = target["world_y"] - b["world_y"]
            if f - self.held < 5:
                return (0, 0), "确认真方天画戟换装收招"
            if 84 < dx < 310 and abs(dy) <= 12 and f - self.held < 110:
                return (0, RIGHT), "血赵云沿下沿逼近最后一只豹"
            if 10 <= dx <= 84 and abs(dy) <= 12 and self.swap.holding(p, HALBERD):
                self.cast = f
            else:
                self.returning = True
        if self.cast is not None and not self.returning:
            age = f - self.cast
            if age < 8:
                return (0, DOWN if age < 4 else UP | A), "真方天画戟大鹏展翅追豹"
            if not alive and self.ko is None:
                self.ko = f
            if ((not self.ko and age < 116) or self.ko and age < 126 and target.get("mode") == 8
                    or b["mode"] == 6 or b["vertical_offset"]):
                return (0, 0), "确认大鹏展翅命中与落地"
        self.returning = True
        key = self.swap.poll(f, s, c, m, SPEAR, safe=not any(
            abs(m[k]["world_x"] - b["world_x"]) < 76 and m[k]["mode"] in (2, 3)
            for k in cats if positioned(m.get(k, {}))))
        if key is not None:
            return (0, key), self.swap.label
        if self.swap.holding(p, SPEAR):
            self.done = True
            return (0, 0), "红缨梨花枪回手，真方天画戟已入包"
