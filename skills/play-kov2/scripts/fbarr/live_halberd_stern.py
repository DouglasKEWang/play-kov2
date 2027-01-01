"""Gan Ning at the Wu stern. Confirm the spear and the rebound before spending meter."""
if __package__:
    from .live_duo_weapons import _pair
    from .live_halberd import HALBERD, SPEAR
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .pgm import A, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
    from live_duo_weapons import _pair
    from live_halberd import HALBERD, SPEAR
    from live_moves import motion_key
    from live_throw import bag, positioned
    from pgm import A, DOWN, LEFT, RIGHT, UP
    from reactions import face_left


def _join(me, x, y, offset):
    dx, dy = x-offset-me["world_x"], y-me["world_y"]
    return ((RIGHT if dx > 4 else LEFT if dx < -4 else 0)
            | (DOWN if dy > 3 else UP if dy < -3 else 0))


class Duel:
    """Use the first lift to drive right. A second lift needs a safe landing."""

    def __init__(self, f, swap):
        self.start, self.swap = f, swap
        self.chant = self.lift = self.tap = self.burst = self.release = None
        self.edge = self.finish = None
        self.second = self.exchanged = False

    def _approach(self, f, s, c, m, k):
        # The timer can blink on before the entrance unlocks the item key.
        # Wait until Gan Ning crosses the pair and descends on their right.
        a, b, e = m[36], m[37], m[k]
        q = s["players"][2]
        # The landing flash can hide both portraits for a frame. The two
        # verified bodies still move. A missing portrait is not arrival.
        if s.get("position_suspended") or s["players"][1].get("open_panel") or (
                q.get("open_panel") and not self.swap.active):
            return (0, 0), "等船尾恢复移动"
        step = RIGHT if a["world_x"] < 650 else 0
        if self.swap.active or not self.swap.holding(q, SPEAR):
            ready = (e["world_x"] > b["world_x"] and e["vertical_offset"] >= -90
                     and s.get("timer_hint") in range(1, 99))
            key = self.swap.poll(f, s, c, m, SPEAR, safe=self.swap.active or ready)
            if not self.swap.holding(q, SPEAR):
                return (step, key or 0), "等甘宁落到右侧再换红缨梨花枪"
        self.exchanged = True
        if step:
            return (step, RIGHT), "两人跟到甘宁左侧"

    def _retreat(self, f, s, m, k):
        a, b, e = m[36], m[37], m[k]
        x, y = e["world_x"], e["world_y"]
        age = f-self.burst
        if age > 490 or x < 1000 or not s["players"][1].get("gauge_full"):
            return
        if (x-a["world_x"] < 204 or a["mode"] != 2 or a["vertical_offset"]) and age <= 420:
            first = LEFT | (UP if a["world_y"] > y-33 else 0)
            second = (LEFT if b["world_x"] > x-204 else 0) | (UP if b["world_y"] > y-33 else 0)
            return (first, second), "甘宁靠右舷倒地，两人向左上拉开刀距"
        if self.release is None:
            self.release = f
        if f-self.release < 4 or e["vertical_offset"] < 0 or age < 265:
            return (0, 0), "确认甘宁落地，松开方向"
        self.chant, self.second = f, True
        self.lift = self.tap = self.burst = None
        return (UP, 0), "甘宁落地后错线再开八阵图"

    def _fall(self, f, s, c, m, k):
        a, b, e = m[36], m[37], m[k]
        x, y, h = e["world_x"], e["world_y"], e["vertical_offset"]
        ax, ay, bx, by = a["world_x"], a["world_y"], b["world_x"], b["world_y"]
        elapsed = f-self.lift
        if e["mode"] != 12 or elapsed > 190:
            return
        if self.second and 48 <= elapsed <= 72:
            if (elapsed >= 68 and -45 <= h < 0 and 0 < x-ax <= 52 and 0 < x-bx <= 75
                    and a["mode"] == b["mode"] == 2 and abs(ay-y) <= 10 and abs(by-y) <= 10):
                self.edge, self.top = f, c[k]["hp"]
                return (0, 0), "两人松开方向，等甘宁落入赤峰剑攻击范围"
            if abs(ay-y) < 6 and abs(by-y) < 8 and 5 < x-ax <= 48 and 8 < x-bx <= 62:
                return tuple(RIGHT if x-m[i+35]["world_x"] > gap or face_left(s, s["players"][i]) else 0
                             for i, gap in ((1, 27), (2, 39))), "守住右舷落点，确认两人面向右侧"
            def near(u, v, gap):
                return ((LEFT if x-u < gap else RIGHT if x-u > gap+2 else 0)
                        | (UP if v-y > 3 else DOWN if y-v > 3 else 0))
            return (near(ax, ay, 37), near(bx, by, 52)), "同侧等甘宁回落"
        join = _join(a, x, y, 28), _join(b, x, y, 43)
        if any(join) or elapsed < 70 or not -60 <= h < 0 or a["mode"] != 2 or b["mode"] != 2:
            return join, "八阵图已浮空，两人移到甘宁左侧"
        self.tap, self.origin, self.top = f, x, c[k]["hp"]
        return (RIGHT | A, 0), "普通孔明用赤峰剑点一次"

    def _wall(self, f, s, c, m, k):
        a, b, e = m[36], m[37], m[k]
        x, y = e["world_x"], e["world_y"]
        elapsed = f-self.edge-1
        hp = c[k]["hp"]
        if (elapsed > 640 or e["mode"] not in (8, 12, 3, 2) or x < 1000
                or not -35 < x-a["world_x"] < 126 or abs(b["world_x"]-x) >= 125
                or abs(b["world_y"]-y) > 23):
            return
        first = RIGHT | (A if elapsed % 11 < 5 else 0)
        if (self.finish is None and hp < self.top and hp <= 90 and e["mode"] == 12
                and -55 <= e["vertical_offset"] < -20 and b["mode"] == 2
                and s["players"][2].get("gauge_full") and self.swap.holding(s["players"][2], SPEAR)):
            self.finish = f
        if self.finish is not None:
            return (first, motion_key("28B", RIGHT, f-self.finish) or 0), "甘宁残血，血赵云接子龙朱雀"
        if e["mode"] not in (8, 12):
            return
        second = 0
        if hp < self.top and elapsed >= 18:
            age = (elapsed-18) % 32
            second = DOWN if age < 6 else UP | A if age < 9 else 0
        return (first, second), "赤峰剑命中后，血赵云向右舷接大鹏展翅"

    def poll(self, f, k, s, c, m):
        # Zhao Yun's portrait flickers during the rising part of his special.
        # Continue an already confirmed move using the two live combat bodies.
        players = s.get("players") or {}
        rising = (self.exchanged and (self.burst is not None or self.finish is not None)
                  and set(players) == {1} and m.get(37, {}).get("mode") == 6
                  and not any(c.get(j, {}).get("hp") for j in (38, 39))
                  and all(c.get(j, {}).get("hp") and c[j].get("role") == c[j].get("form") == role
                          and positioned(m.get(j, {})) for j, role in ((36, 5), (37, 13))))
        if (not 0 <= f-self.start <= 1500 or not (rising or _pair(s, c, m)) or s.get("prompt")
                or s.get("transition") or c.get(k, {}).get("role") != 35 or not c[k].get("hp")
                or s["players"][1].get("weapon_id_hint") != "0x0262"
                or not positioned(m.get(k, {}))):
            return
        a, b, e = m[36], m[37], m[k]
        x, y, mode, height = e["world_x"], e["world_y"], e["mode"], e["vertical_offset"]
        p, q = players[1], players.get(2, {})
        if self.chant is None:
            if f-self.start > 525:
                return
            approach = self._approach(f, s, c, m, k)
            if approach:
                return approach
            if not p.get("gauge_full") or not q.get("gauge_full"):
                return
            self.chant = f
        if self.swap.active:
            self.swap.poll(f, s, c, m, SPEAR)
        if (q.get("weapon_id_hint") == HALBERD or (bag(q) or {}).get(SPEAR)
                or p.get("open_panel") or q.get("open_panel")):
            return
        if self.edge is not None:
            return self._wall(f, s, c, m, k)
        if self.lift is None:
            age = f-self.chant
            if mode == 12 and age >= 64:
                self.lift = f
            elif age < 155:
                other = RIGHT if b["world_x"] < a["world_x"]-8 else 0
                if self.second:
                    other = LEFT | UP if b["world_y"] > y-33 and age < 30 else 0
                return (motion_key("82B", RIGHT, age) or 0, other), "普通孔明迎甘宁施放八阵图"
            else:
                return
        if self.tap is None:
            return self._fall(f, s, c, m, k)
        if self.burst is None:
            if f-self.tap >= 46:
                return
            if (mode == 8 and c[k]["hp"] < self.top and 12 <= x-self.origin <= 52
                    and -96 <= height < 0 and b["mode"] == 2 and 0 < x-b["world_x"] <= 94
                    and abs(b["world_y"]-y) <= 15 and self.swap.holding(q, SPEAR) and q.get("gauge_full")):
                self.burst = f
            else:
                return (RIGHT | A if f-self.tap < 4 else 0, 0), "等赤峰剑命中并确认弹飞"
        age = f-self.burst
        if age <= 228 and mode in (8, 12):
            first = RIGHT | (A if age >= 44 and age % 10 < 4 and x-a["world_x"] <= 68 else 0)
            second = motion_key("28B", RIGHT, age) or (RIGHT if age >= 170 else 0)
            return (first, second), "血赵云接子龙朱雀，命中时赤峰剑补伤"
        if not self.second and age >= 230:
            return self._retreat(f, s, m, k)
