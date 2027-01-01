"""Follow an observed second float. No water, books or blind repeats at Zhang He."""
if __package__:
    from .live_throw import bag, positioned
    from .live_select import Select
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
    from live_throw import bag, positioned
    from live_select import Select
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from reactions import face_left


class Rebound:
    """Both heroes line up from the left. One contact before the spear special."""

    def __init__(self):
        self.phase = self.tapped = self.contact = self.launch = self.fan = self.book = None
        self.book_sent = None
        self.done = self.paid = False

    def _stop(self, f, q):
        self.done = True
        if self.book and not self.book.failed and not self.paid and q.get("open_panel") == "items":
            return (0, self.book.cancel(f, q) or 0), "浮空窗口已过，血赵云收盘"

    @staticmethod
    def _approach(s, me, p, x, y):
        dx, dy = x - me["world_x"], y - me["world_y"]
        move = (RIGHT if dx > 5 else LEFT if dx < -6 else 0) | (DOWN if dy > 3 else UP if dy < -3 else 0)
        if not move and face_left(s, p):
            return RIGHT
        return move

    def poll(self, f, s, c, m, *, relay=None, sun=None):
        if self.done:
            return
        a, b, t = (m.get(i, {}) for i in (36, 37, 28))
        team = s.get("players") or {}
        p, q = team.get(1, {}), team.get(2, {})
        if self.book and getattr(self, "book_sent", None) is not None and not self.paid:
            remaining = bag(q)
            if remaining is not None and remaining.get(self.book.code, 0) == self.book.count - 1:
                self.paid = True
        hp = c.get(28, {}).get("hp")
        if (not hp or hp < 2 or not all(positioned(j) for j in (a, b, t))
                or not all(c.get(j, {}).get("hp") for j in (36, 37))
                or s.get("prompt") or s.get("transition") or s.get("second_boss")):
            if self.phase:
                return self._stop(f, q)
            return
        x, y, mode, z = (t[k] for k in ("world_x", "world_y", "mode", "vertical_offset"))
        if not self.phase:
            if (s.get("pause_combat") or p.get("open_panel") or q.get("open_panel")
                    or not p.get("gauge_full") or not q.get("gauge_full")
                    or q.get("weapon_id_hint") != "0x0243" or a["mode"] != 2
                    or b["mode"] not in ((2,) if sun is not None else (2, 6))
                    or a["vertical_offset"] or b["vertical_offset"] or s.get("position_suspended")
                    or p.get("form_hint") or q.get("form_hint")):
                return
            self.palace = sun is not None
            if self.palace:
                stock = bag(q) or {}
                if (not sun.paid or sun.strike is None or not 80 <= f - sun.strike <= 256
                        or c[28].get("role") != 9 or not 390 <= hp <= 880
                        or not 1800 <= x <= 1871 or y < 225
                        or not (stock.get("0x025C") or stock.get("0x0225")) or b["world_y"] < y - 29
                        or not 32 <= x - a["world_x"] <= 117 or not 20 <= x - b["world_x"] <= 118
                        or abs(y - a["world_y"]) > 53 or abs(y - b["world_y"]) > 38
                        or not any(c.get(k, {}).get("role") == 69 and c[k].get("hp")
                                   for k in range(29, 36))):
                    return
                # At the right stop, chasing the distant leopard gives Sun
                # Quan a free charge. Wait for the wake-up before using B.
                if mode == 8 and x >= 1867 and -5 <= z <= 0 and stock.get("0x0225"):
                    return (0, 0), "孙权倒在右侧，留在枪距内等起身"
                if mode not in (2, 3) or z:
                    return
                self.phase = "lift"
                count = stock.get("0x0225")
                if count:
                    self.book = Select(2, "0x0225", count)
            else:
                stones = ((s.get("effects") or {}).get("bagua") or {}).get("stone_ticks") or 0
                if (not relay or relay.name != "张郃" or not relay.paid or not relay.connected
                        or (s.get("boss") or {}).get("name") != "张郃" or c[28].get("role") != 32
                        or not 310 <= hp <= 390 or mode != 12 or not -46 < z < -5
                        or not 135 <= stones <= 185 or not 25 <= a["world_x"] - x <= 64
                        or not 27 <= x - b["world_x"] <= 92 or q["gauge_full"] < 2
                        or p.get("weapon_id_hint") != "0x024C"
                        or max(abs(y - h["world_y"]) for h in (a, b)) > 14):
                    return
                self.phase = "line"
            self.start = self.last = f
        if f - self.last > 2 or f - self.start > 460:
            return self._stop(f, q)
        self.last = f
        age = f - self.start
        if self.phase == "lift":
            if age < 8:
                return (UP if age < 4 else DOWN | B, 0), "孙权下沿回身，八阵图拦截后方的豹"
            if mode != 12:
                if age > 32:
                    return self._stop(f, q)
                return (0, 0), "确认孙权确实浮空"
            self.phase = "line"
        if self.phase == "line":
            if mode != 12 or age > 210:
                return self._stop(f, q)
            if self.book and not self.paid and getattr(self, "book_sent", None) is None:
                key = self.book.poll(f, s, m)
                if self.book.failed:
                    self.book = None
                elif self.book.ready:
                    self.book_sent = f
                    return (0, D), "孙权二次浮空已确认，血赵云用孙子兵法"
                if key is not None:
                    return (0, key), "确认孙子兵法余量和高亮格"
            dx, dy = x - a["world_x"], y - a["world_y"]
            if self.palace:
                one = self._approach(s, a, p, x - 45, y)
                two = self._approach(s, b, q, x - 34, y)
                ready = (a["mode"] == b["mode"] == 2 and 30 <= dx <= 75 and abs(dy) <= 6
                         and 19 <= x - b["world_x"] <= 65 and abs(y - b["world_y"]) <= 8
                         and face_left(s, p) is False and face_left(s, q) is False)
            else:
                one = (RIGHT if dx > 63 else LEFT if dx < 55 else 0) | (
                    UP if dy < -2 else DOWN if dy > 2 else 0)
                two = self._approach(s, b, q, x - 50, y)
                ready = a["mode"] == 2 and 52 <= dx <= 69 and abs(dy) <= 5
            if (not ready or z < -45 or z >= -6 or age < (120 if self.palace else 12)):
                return (one, two), "利用现有浮空，两人到落点左侧，不重复开阵"
            self.phase, self.tapped = "hit", f
            self.origin, self.before = x, hp
        if self.phase == "hit":
            since = f - self.tapped
            if since > 73:
                return self._stop(f, q)
            if not self.contact and mode == 8 and hp < self.before and z < 0:
                self.contact = f
            room = 1871 - self.origin
            moved = x - self.origin
            if self.palace:
                confirmed = self.contact and (moved >= 49 or room <= 48 and moved >= room - 3
                                               and f - self.contact >= 24)
            else:
                confirmed = self.contact and f - self.contact >= 18 and moved >= 4
            if (not confirmed or b["mode"] != 2 or mode != 8 or z >= -16 or abs(y - b["world_y"]) > 11
                    or not 15 <= x - b["world_x"] <= 124 or not q.get("gauge_full")
                    or q.get("weapon_id_hint") != "0x0243"):
                second = 0 if self.palace else self._approach(s, b, q, self.origin - 50, y)
                return (A if since < 4 else 0, second), "孔明先普通攻击，核对弹飞与实扣"
            self.phase, self.launch = "dive", f
        elapsed = f - self.launch
        if elapsed >= 120 or elapsed > 82 and mode not in (8, 12):
            return self._stop(f, q)
        if (not self.palace and not self.fan and 15 <= elapsed < 31
                and b["mode"] == 6 and a["mode"] == 2 and p.get("weapon_id_hint") == "0x024C"):
            self.fan = f
        dt = f - self.fan if self.fan else 30
        first = DOWN if dt < 4 else DOWN | RIGHT if dt < 8 else RIGHT | A if dt < 12 else 0
        if self.palace and elapsed > 40:
            first = RIGHT | (A if elapsed % 10 < 4 else 0)
        return (first, DOWN if elapsed < 4 else UP | B if elapsed < 8 else 0), "弹飞后子龙朱雀，孔明按当前武器补伤害"
