"""Recover the rear bottle after the axe soldiers fall on the Wu river bank."""
if __package__:
    from .live_chain import THRUST
    from .live_halberd import HALBERD, SPEAR
    from .live_select import Select
    from .live_throw import SMOKE, bag, positioned, standing
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
else:
    from live_chain import THRUST
    from live_halberd import HALBERD, SPEAR
    from live_select import Select
    from live_throw import SMOKE, bag, positioned, standing
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP


WATER = "0x021B"


def _drop(s):
    for obj in s.get("drops", ()):
        x, y = obj.get("center_x"), obj.get("lane_y")
        if obj.get("item_id") == WATER and type(x) is int and type(y) is int and 6 <= x <= 90 and y >= 180:
            return x, y


def _clear(s, c):
    if (s.get("section_signal") != 3 or s.get("boss") or s.get("second_boss")
            or s.get("position_suspended") or s.get("prompt") or s.get("transition")
            or any(t.get("seat_candidate") == 1 for t in s.get("hit_lanes", ()))
            or not all(c.get(k, {}).get("hp") for k in (36, 37))
            or any(c.get(k, {}).get("hp") for k in (38, 39))):
        return False
    # Two spearmen may still be registered on the mountainside. Require the
    # three actual boarders to be down and check even a blinking edge cue.
    if not all(c.get(k, {}).get("role") == role and c[k].get("hp") == 0
               for k, role in ((28, 55), (29, 68), (30, 68))):
        return False
    return all(type(e.get("slot")) is int and c.get(27+e["slot"], {}).get("hp") == 0
               for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())))


class LandingBottle:
    """One disposable stack only. Never count a selection or a ground icon as a pickup."""
    pick = sent = taken = last = anchor = seen = None
    stop = False

    @staticmethod
    def finish_in_place(s, c, m, chain):
        """A fresh launcher reaches the last falling axeman without chasing off the bank."""
        q = (s.get("players") or {}).get(2, {})
        if (not chain or chain.move != THRUST or not chain.hit or chain.side != LEFT
                or s.get("phase_byte") != 4 or s.get("section_signal") != 3
                or any(s.get(k) for k in ("boss", "second_boss", "pause_combat", "position_suspended",
                                           "transition", "prompt", "edge_attacks"))
                or _drop(s) is None or q.get("weapon_id_hint") != SPEAR
                or not (bag(q) or {}).get(HALBERD) or not standing(q, m.get(37, {}))):
            return False
        slot = chain.slot
        j = 27+slot
        target, foot = c.get(j, {}), m.get(j, {})
        return (target.get("role") == target.get("form") == 68 and 0 < (target.get("hp") or 0) <= 12
                and positioned(foot) and foot["mode"] == 8 and -12 <= foot["vertical_offset"] <= 0
                and 87 < m[37]["world_x"]-foot["world_x"] <= 100
                and abs(foot["world_y"]-m[37]["world_y"]) <= 9
                and [e.get("slot") for e in s.get("enemies", ())] == [slot]
                and all(i == j or not c.get(i, {}).get("hp") for i in (28, 29, 30)))

    def poll(self, f, s, c, m, keys, busy, *, swap=None):
        if (self.stop or s.get("phase_byte") != 4 or s.get("section_signal") != 3
                or s.get("chapter_signal") != 6 or s.get("chapter") != 6):
            return
        ps = s.get("players") or {}
        p, q = ps.get(1, {}), ps.get(2, {})
        a, b = m.get(36, {}), m.get(37, {})
        stock = bag(p)
        water = _drop(s)
        clock = s.get("timer_hint")
        # On the continuous route the tip can be hidden. Require the spare
        # spear and the same witnessed exchange used by the combat controller.
        spare = SPEAR if swap is not None else HALBERD
        armed = (not swap.active and swap.holding(q, HALBERD) if swap is not None
                 else q.get("weapon_id_hint") == SPEAR)
        ready = (_clear(s, c) and p.get("character_id") == 5 and q.get("character_id") == 11
                 and p.get("weapon_id_hint") == "0x0262" and armed
                 and not p.get("form_hint") and not q.get("form_hint")
                 and type(clock) is int and clock > 4 and positioned(a) and positioned(b))
        if self.pick is None:
            other = bag(q)
            if (not ready or not water or busy or s.get("pause_combat") or not standing(p, a)
                    or keys[0] & (A | B | C | D) or not stock or not other or not other.get(spare)
                    or len(stock) != 8 or len(other) != 8 or not stock.get(SMOKE)
                    or stock.get(WATER) or other.get(WATER) or p.get("gauge_full") not in (0, 1)
                    or (q.get("gauge_full") or 0) < 1
                    or not 92 <= a["world_x"] - b["world_x"] <= 210
                    or type(p.get("center_x")) is not int or p["center_x"] < water[0]+100):
                return
            self.start = f
            self.pick = Select(1, SMOKE, stock[SMOKE])
            self.before = stock
        if stock and stock.get(WATER) and self.sent is not None:
            self.stop, self.taken = True, f
            return
        if (not ready or f-self.start > 270 or self.last is not None and self.last != f-1
                or self.sent is None and (busy or stock != self.before)):
            self.stop = True
            if self.sent is None and self.pick.start is not None and p.get("open_panel") == "items":
                return "登岸情况变化，孔明收盘", (self.pick.cancel(f, p) or 0, keys[1])
            return
        self.last = f
        if water:
            self.anchor, self.seen = water, f
        if self.sent is None:
            key = self.pick.poll(f, s, m)
            if self.pick.failed:
                self.stop = True
                if key is not None:
                    return "烟雾弹未选稳，取消腾位", (key, keys[1])
                return
            if self.pick.ready:
                other = bag(q)
                if (not water or not other or other.get(WATER) or len(other) != 8
                        or not other.get(spare) or not standing(p, a)):
                    self.stop = True
                    return
                self.sent = f
                return "神龙古水仍在，孔明腾出整格烟雾弹", (B | C, keys[1])
            return "两人满包，孔明选烟雾弹给神龙古水腾位", (key, keys[1])
        if stock is None or SMOKE in stock or len(stock) != 7:
            if f-self.sent > 35:
                self.stop = True
                return
            return "核对烟雾弹是否离包", (0, keys[1])
        if f-self.seen > 16 or p.get("open_panel"):
            self.stop = True
            return
        if f-self.sent < 11 or a["mode"] != 2:
            return "孔明收招，确认左侧神龙古水", (0, keys[1])
        x, y = p.get("center_x"), p.get("lane_y")
        if type(x) is not int or type(y) is not int:
            return
        if not hasattr(self, "walk"):
            self.walk = f
        dx, dy = x-self.anchor[0], y-self.anchor[1]
        key = (LEFT if dx > 7 else RIGHT if dx < -9 else 0) | (UP if dy > 4 else DOWN if dy < -4 else 0)
        if not key and water and (f-self.walk) % 8 < 4:
            key = A
        return "孔明回收左侧神龙古水，血赵云看住出口", (key, keys[1])
