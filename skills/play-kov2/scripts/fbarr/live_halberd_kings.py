"""Spear exchange, Azure Dragon and Xiahou Dun at the Wu courtyard."""
if __package__:
    from .live_courtyard import _rulers
    from .live_halberd import HALBERD, SPEAR
    from .live_huarong import _Seal
    from .live_items import XIAHOU_SEAL
    from .live_moves import motion_key
    from .live_throw import bag, standing
    from .live_tomb_pair import _pair
    from .live_xiahou_kings import XiahouKings
    from .pgm import A, B, DOWN, LEFT, RIGHT, UP
else:
    from live_courtyard import _rulers
    from live_halberd import HALBERD, SPEAR
    from live_huarong import _Seal
    from live_items import XIAHOU_SEAL
    from live_moves import motion_key
    from live_throw import bag, standing
    from live_tomb_pair import _pair
    from live_xiahou_kings import XiahouKings
    from pgm import A, B, DOWN, LEFT, RIGHT, UP


DRAGON = "0x0212"


class HalberdKings(XiahouKings):
    def __init__(self, swap):
        super().__init__()
        self.swap = swap
        self.pinch = self.first = None
        self.released = False

    def _entry(self, f, s, c, m):
        # During the long introduction both bosses can look grounded. Wait
        # for a real step on two successive, fully visible observations.
        slots = _rulers(c, m)
        if (not slots or not _pair(s, c, m) or s.get("pause_combat")
                or s.get("timer_hint") not in range(1, 99)
                or any(m[j]["mode"] != 2 or m[j]["vertical_offset"] for j in (*slots, 36, 37))):
            self.still = None
            return
        positions = tuple(m[j]["world_x"] for j in slots)
        before, self.still = self.still, (f, slots, positions)
        if (not before or before[0] != f-1 or before[1] != slots
                or not any(0 < x-y < 12 for x, y in zip(before[2], positions))):
            return
        p, q = s["players"][1], s["players"][2]
        seals = (bag(p) or {}).get(XIAHOU_SEAL, 0)
        if (not seals or p.get("weapon_id_hint") != "0x0262" or not self.swap.holding(q, HALBERD)
                or (bag(q) or {}).get(DRAGON) != 1 or any(t.get("open_panel") for t in (p, q))):
            self.released = True
            return
        self.slots = slots
        self.wheel[1] = _Seal(f, XIAHOU_SEAL, seals, once=True)

    def poll(self, f, s, c, m):
        if (self.released or s.get("chapter_signal") != 6 or s.get("phase_byte") != 8
                or any(c.get(j, {}).get("hp") for j in (38, 39))
                or not all(c.get(j, {}).get("hp") for j in (36, 37))):
            return
        if self.slots is None:
            if self.first is None:
                self.first = f
            if f-self.first > 2100:
                self.released = True
                return
            self._entry(f, s, c, m)
            if self.released:
                return
            if self.slots is None:
                return "等孙权和曹操迈步再换枪", 0, 0
        order = super().poll(f, s, c, m)
        if order is None:
            return
        q = (s.get("players") or {}).get(2, {})
        if self.swap.active or not self.swap.holding(q, SPEAR):
            key = self.swap.poll(f, s, c, m, SPEAR)
            if key is not None:
                return "双王移动后换枪 / " + order[0], order[1], key
            if 2 not in self.wheel and f-self.wheel[1].start > 175:
                self.released = True
                return
        return order

    def _corner(self, i, f, c, m, j):
        me, e = m[i+35], m[j]
        if (c[j]["role"] != 9 or c[j]["hp"] > 110 or e["world_x"] < 1840
                or me["mode"] != 2 or me["vertical_offset"]):
            return
        dx, dy = e["world_x"]-me["world_x"], e["world_y"]-me["world_y"]
        if i == 2 and 140 < dx < 285 and abs(dy) < 26 and i not in self.move:
            return RIGHT, "孙权靠近右墙，血赵云追落点"
        if (i == 1 and self.summoned and self.pinch is None and c[36]["role"] == 5
                and abs(dx) < 63 and abs(dy) < 24 and e["mode"] == 3 and c[36]["hp"] > 8):
            self.pinch = f
            self.move.pop(1, None)
            return A | B, "普通孔明恢复本体，孙权贴身起手时用 A+B 脱困"

    def _cover(self, f, m, live):
        me = m[37]
        def delta(j):
            return m[j]["world_x"]-me["world_x"], m[j]["world_y"]-me["world_y"]
        def distance(j):
            dx, dy = delta(j)
            return abs(dx)+3*abs(dy)

        j = min(live, key=distance)
        dx, dy = delta(j)
        side = LEFT if dx < 0 else RIGHT
        if abs(dx) >= 151 or abs(dy) >= 31:
            lane = UP if dy < 0 else DOWN
            return (side if abs(dx) >= 151 else 0) | (lane if abs(dy) > 7 else 0), "血赵云跟进双王脚线"
        e = m[j]
        if e["vertical_offset"] > -119 and (e["mode"] != 8 or e["vertical_offset"] < -19):
            code = "28B" if abs(dx) < 100 else "82B"
            self.move[2] = f, code, side, 13
            return motion_key(code, side, 0), "血赵云子龙朱雀" if code == "28B" else "血赵云长枪阵"

    def _act(self, i, f, s, c, m, live):
        if len(live) == 1 and not s.get("pause_combat") and not s.get("position_suspended"):
            action = self._corner(i, f, c, m, live[0])
            if action is not None:
                return action
        if i == 1:
            if self.pinch is not None and f-self.pinch <= 8:
                return 0, "普通孔明脱困后松手"
            return super()._act(i, f, s, c, m, live)
        q = (s.get("players") or {}).get(2, {})
        if self.swap.active:
            return 0, "等血赵云换枪"
        if 2 not in self.wheel:
            if (not self.swap.holding(q, SPEAR) or (bag(q) or {}).get(DRAGON) != 1
                    or not standing(q, m[37]) or s.get("pause_combat")):
                return 0, "核对红缨梨花枪和青龙神器"
            self.wheel[2] = _Seal(f, DRAGON, 1, once=True)
        if not self.wheel[2].done:
            return self.wheel[2].poll(f, s, 2, q, m[37]), "确认青龙神器"
        if (2 not in self.move and q.get("gauge_full") and f >= self.ready.get(2, 0)
                and m[37]["mode"] == 2 and not m[37]["vertical_offset"] and not s.get("pause_combat")
                and self.swap.holding(q, SPEAR)):
            attack = self._cover(f, m, live)
            if attack is not None:
                return attack
        return super()._act(i, f, s, c, m, live)
