"""Re-engage Sun Quan and Cao Cao when the spear is still in front after landing."""
if __package__:
    from .live_moves import motion_key
    from .pgm import A, DOWN, LEFT, RIGHT
else:
    from live_moves import motion_key
    from pgm import A, DOWN, LEFT, RIGHT


def _ground(body):
    return body["mode"] == 2 and not body["vertical_offset"]


class SwordPress:
    faded = strike = close = rise = return_at = turn = counter = rear = catch = None
    flew = passed = False
    move = None

    def __init__(self, f, sun, cao):
        self.start, self.sun, self.cao = f, sun, cao

    def _move(self, f, start, cmd, direction, text, first=0):
        key = motion_key(cmd, direction, f-start)
        if key is not None:
            self.move = start, cmd, direction
            return text, first, key

    def poll(self, f, s, c, m):
        self.move = None
        a, b = m[36], m[37]
        if not c.get(self.sun, {}).get("hp") or not c.get(self.cao, {}).get("hp") or f-self.start > 850:
            return
        sun, cao = m[self.sun], m[self.cao]
        bx, by = b["world_x"], b["world_y"]
        dx, dy = cao["world_x"]-bx, cao["world_y"]-by
        ux, uy = sun["world_x"]-bx, sun["world_y"]-by
        gauge = (s["players"].get(2) or {}).get("gauge_full")
        if self.strike is None:
            if (f-self.start > 60 or sun["mode"] != 12 or cao["mode"] != 12
                    or abs(dx) > 110 or abs(ux) > 110):
                return
            stones = ((s.get("effects") or {}).get("bagua") or {}).get("stone_ticks")
            if stones or not _ground(b):
                self.faded = None
            elif self.faded is None:
                self.faded = f
            if self.faded is None or f-self.faded < 3:
                return "让血赵云落地，等八阵图石阵散去", 0, 0
            if (gauge != 4 or not _ground(a) or not _ground(b) or not 0 < ux <= 65
                    or not 0 < dx <= 65 or abs(uy) > 15 or abs(dy) > 15):
                return
            self.strike = f
        if f-self.strike < 9:
            first = RIGHT | A if f-self.strike < 4 else 0
            return self._move(f, self.strike, "236B", RIGHT, "赤峰剑补一击，血赵云用日月双华逼向右侧", first)
        if self.rise is None:
            if f-self.strike > 260 or b["mode"] == 8:
                return
            if cao["mode"] == 3 and cao["vertical_offset"] < -32:
                self.flew = True
            if self.close is None:
                if (self.flew and _ground(cao) and _ground(b) and 0 <= dx <= 16
                        and 0 <= dy <= 14 and ux > 120 and gauge == 3):
                    self.close = f
                else:
                    return "让开曹操跃击的脚线，等他回身", 0, 0
            if f-self.close > 16 or abs(dx) > 24:
                return
            if dy > -5:
                return "血赵云下移对准曹操", 0, DOWN
            if cao["mode"] != 3 or not _ground(b) or gauge != 3:
                return
            self.rise = f
        if f-self.rise < 8:
            return self._move(f, self.rise, "28B", RIGHT, "曹操近身起手，血赵云用子龙朱雀截击")
        if self.counter is None:
            if f-self.rise > 325 or b["mode"] == 8:
                return
            if ux < -165 and dx < -240:
                self.passed = True
            if self.return_at is None:
                if (self.passed and _ground(sun) and _ground(cao) and _ground(b) and gauge == 2
                        and -115 <= ux < 0 and -200 <= dx < ux and abs(uy-dy) < 10 and uy > 15):
                    self.return_at = f
                else:
                    return "两名首领从下方穿过，等他们一起回头", 0, 0
            if f-self.return_at > 27 or ux > 0 or dx > 0:
                return
            if self.turn is None:
                if uy > 10:
                    return "血赵云下移封住回冲的脚线", 0, DOWN
                self.turn = f
            if f-self.turn < 4:
                return "血赵云面向左侧两名首领", 0, LEFT
            if not _ground(b) or gauge != 2 or not -120 <= ux < 0 or abs(uy) > 18:
                return
            self.counter = f
        if f-self.counter < 8:
            return self._move(f, self.counter, "28B", LEFT, "血赵云回身用子龙朱雀迎击双王")
        if self.catch is None:
            if f-self.counter > 125 or b["mode"] == 8:
                return
            if self.rear is None:
                if (0 < c[self.cao]["hp"] <= 16 and cao["mode"] == 8 and not cao["vertical_offset"]
                        and sun["mode"] == 8 and 96 <= ux <= 125 and abs(dy) <= 15):
                    self.rear = f
                else:
                    return "核对双王受击，等曹操绕到身后", 0, 0
            if f-self.rear < 7:
                return "血赵云守住身后曹操的突进线", 0, LEFT if f-self.rear < 6 else 0
            if cao["mode"] != 3 or not _ground(b) or abs(dy) > 15:
                return
            self.catch = f
        return self._move(f, self.catch, "28A", LEFT, "血赵云用大鹏展翅截击曹操的回冲")
