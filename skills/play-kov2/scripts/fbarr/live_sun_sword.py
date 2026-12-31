"""Split the two lanes after Chifeng knocks Sun Quan against the right gate."""
if __package__:
    from .live_huarong import _Seal
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .pgm import A, B, DOWN, LEFT, RIGHT, UP
else:
    from live_huarong import _Seal
    from live_moves import motion_key
    from live_throw import bag, positioned
    from pgm import A, B, DOWN, LEFT, RIGHT, UP


MILITIA, DRAGON = "0x0218", "0x0212"


def _ground(body):
    return body["mode"] == 2 and not body["vertical_offset"]


def _seek(body, x, y):
    dx, dy = x-body["world_x"], y-body["world_y"]
    return ((RIGHT if dx > 4 else LEFT if dx < -4 else 0)
            | (DOWN if dy > 3 else UP if dy < -3 else 0))


class SwordRiver:
    """With no second lift, use one water troop call as the king gets up."""

    @staticmethod
    def ready(s, c, m):
        p, q = (s.get("players") or {}).get(1, {}), (s.get("players") or {}).get(2, {})
        e, a, b = m[28], m[36], m[37]
        return (p.get("weapon_id_hint") == "0x0262" and q.get("weapon_id_hint") == "0x0243"
                and p.get("gauge_full") == 0 and (q.get("gauge_full") or 0) >= 3
                and not s.get("pause_combat") and not p.get("open_panel") and not q.get("open_panel")
                and _ground(a) and _ground(b) and _ground(e) and e["world_x"] > 1810
                and 0 < e["world_x"]-b["world_x"] < 140 and abs(e["world_y"]-b["world_y"]) <= 25
                and b["world_y"] >= 220 and 0 < c[28]["hp"] < 740 and (bag(p) or {}).get("0x0223"))

    def __init__(self, f, p):
        self.launch = f
        self.last = f-1
        self.pounce = self.escape = None
        self.troops = _Seal(f, "0x0223", bag(p)["0x0223"], once=True)

    def poll(self, f, s, c, m):
        p, q = (s.get("players") or {}).get(1, {}), (s.get("players") or {}).get(2, {})
        e, a, b = m[28], m[36], m[37]
        x, y = e["world_x"], e["world_y"]
        age = f-self.launch
        if (f != self.last+1 or age > 1700 or q.get("open_panel") or p.get("open_panel") and self.troops.done
                or self.troops.done and self.troops.sent is None):
            return
        self.last = f

        def attack(h, offset):
            dy = y-h["world_y"]
            if abs(dy) > 9:
                return DOWN if dy > 0 else UP
            return (RIGHT if x > h["world_x"] else LEFT) | (A if (age+offset) % 10 < 4 else 0)

        first, second = attack(a, 0), attack(b, 5)
        if not self.troops.done:
            first = self.troops.poll(f, s, 1, p, a)
        if age < 133:
            second = motion_key("28B", RIGHT, age) or 0
            return (first, second), "孙权在右门起身，普通孔明用一份水兵策，血赵云接子龙朱雀"
        if (self.pounce is None and _ground(b) and x >= 1820 and e["mode"] == 8
                and any(c.get(k, {}).get("role") == 69 and c[k].get("hp") and positioned(m.get(k, {}))
                        and m[k]["mode"] == 6 and 0 < b["world_x"]-m[k]["world_x"] <= 125
                        and abs(b["world_y"]-m[k]["world_y"]) <= 14 for k in range(29, 35))):
            self.pounce = f
        if self.pounce is not None and f-self.pounce < 135:
            second = LEFT if f-self.pounce < 4 and _ground(b) else 0
        if (self.escape is None and self.troops.done and x >= 1820 and c[28]["hp"] <= 255
                and e["mode"] == 3 and _ground(a) and c[36]["hp"] > 8
                and 0 < x-a["world_x"] < 110 and abs(y-a["world_y"]) < 19):
            self.escape = f
        if self.escape is not None and f-self.escape < 40:
            first = A | B if f-self.escape < 3 else 0
            return (first, second), "孙权贴身起手，普通孔明用一次 A+B 躲开连击"
        if self.pounce is not None and f-self.pounce < 135:
            return (first, second), "豹从左后方扑来，血赵云转身，普通孔明压住孙权"
        return (first, second), "两人对准孙权脚线，交替补普通攻击"


class SwordReturn:
    """Catch Sun Quan crossing back from the gate while a leopard is behind us."""

    def __init__(self, f):
        self.cast = f
        self.lift = self.tap = self.launch = self.counter = None

    @staticmethod
    def after_militia(s):
        return False

    @staticmethod
    def ready(s, c, m):
        p, q = (s.get("players") or {}).get(1, {}), (s.get("players") or {}).get(2, {})
        e, a = m[28], m[36]
        return (p.get("weapon_id_hint") == "0x0262" and q.get("weapon_id_hint") == "0x0243"
                and p.get("gauge_full") and q.get("gauge_full") and not s.get("pause_combat")
                and not p.get("open_panel") and not q.get("open_panel")
                and a["mode"] in (2, 3) and not a["vertical_offset"]
                and e["mode"] == 3 and e["world_x"] >= 1780 and e["world_y"] >= 225
                and 0 < e["world_x"]-a["world_x"] <= 125 and abs(e["world_y"]-a["world_y"]) < 60
                and 0 < c[28]["hp"] <= 820)

    def poll(self, f, s, c, m):
        e, a, b = m[28], m[36], m[37]
        x, y, hp = e["world_x"], e["world_y"], c[28]["hp"]
        p, q = (s.get("players") or {}).get(1, {}), (s.get("players") or {}).get(2, {})
        if p.get("open_panel") or q.get("open_panel"):
            return
        age = f-self.cast
        if self.lift is None:
            if age > 125:
                return
            if age < 6 or e["mode"] != 12:
                return (motion_key("82B", LEFT, age) or 0, 0), "孙权跃回下路，普通孔明再用八阵图截住他"
            self.lift = f
        if self.tap is None:
            wait = f-self.lift
            if e["mode"] != 12 or wait > 215:
                return
            first = _seek(a, x+44, y) if wait > 15 else 0
            second = _seek(b, x+30, y-6) if wait > 15 else 0
            if (first or second or wait < 130 or not -31 <= e["vertical_offset"] <= -12
                    or not _ground(a) or not _ground(b)):
                return (first, second), "两人移到孙权右侧，血赵云站高半步"
            self.tap, self.origin, self.hp = f, x, hp
        if self.launch is None:
            t = f-self.tap
            if t > 48 or not q.get("gauge_full"):
                return
            if not (hp < self.hp and e["mode"] == 8 and -100 <= e["vertical_offset"] < 0
                    and 45 <= self.origin-x <= 60 and 0 < b["world_x"]-x <= 98
                    and abs(b["world_y"]-y) <= 12 and _ground(b)):
                return ((LEFT | A, LEFT) if t < 4 else (0, 0)), "赤峰剑向左点一下，等孙权扣血向左弹飞"
            self.launch = f
        step = f-self.launch
        first = 0 if step < 18 else LEFT | (A if step >= 50 and (step-2) % 10 < 4 else 0)
        if step <= 120:
            return (first, motion_key("28B", LEFT, step) or 0), "血赵云向左接子龙朱雀，普通孔明用赤峰剑补击"
        second = LEFT | (A if (step+3) % 10 < 4 else 0)
        if self.counter is None:
            if step > 380 or step > 200 and hp > 250:
                return
            if (step > 200 and hp <= 125 and e["mode"] == 3 and _ground(b)
                    and 0 < b["world_x"]-x <= 110 and abs(b["world_y"]-y) <= 20):
                self.counter = f
        if self.counter is not None:
            elapsed = f-self.counter
            if elapsed > 550 or x > max(a["world_x"], b["world_x"])+82:
                return
            if elapsed < 140:
                return (first, motion_key("28A", LEFT, elapsed) or 0), "孙权回身进攻，血赵云大鹏展翅后等收招"
        return (first, second), "两人向左错开普通攻击，孙权退场后让出拾取"


class SwordCover:
    def __init__(self, f):
        self.start = f
        self.upper = self.turn = self.counter = None
        self.militia = self.evade = self.dragon = None
        self.storm = self.rush = self.cast = self.lift = None
        self.tap = self.launch = None

    def after_militia(self, s):
        """The troop arrival can blank both portraits for one video frame."""
        players = s.get("players") or {}
        return (self.turn is None and self.upper is not None and self.militia is not None
                and self.militia.done and self.militia.sent is not None
                and players.get(1, {}).get("weapon_id_hint") == "0x0262"
                and players.get(2, {}).get("weapon_id_hint") == "0x0243"
                and all(not p.get("open_panel") for p in players.values()))

    @staticmethod
    def ready(s, c, m):
        e = m[28]
        p, q = (s.get("players") or {}).get(1, {}), (s.get("players") or {}).get(2, {})
        return (c[36]["role"] == 5 and p.get("weapon_id_hint") == "0x0262"
                and q.get("weapon_id_hint") == "0x0243" and not s.get("pause_combat")
                and not p.get("open_panel") and not q.get("open_panel")
                and e["mode"] == 8 and not e["vertical_offset"] and e["world_x"] > 1820
                and e["world_y"] >= 220 and c[28]["hp"] <= 900
                and p.get("gauge_full") == q.get("gauge_full") == 0
                and all((bag(q) or {}).get(code) for code in (MILITIA, DRAGON)))

    def poll(self, f, s, c, m):
        p, q = (s.get("players") or {}).get(1, {}), (s.get("players") or {}).get(2, {})
        if (c[36].get("role") != 5 or p.get("open_panel")
                or q.get("open_panel") and not any(w and not w.done for w in (self.militia, self.dragon))
                or not 0 <= f-self.start < 3400):
            return
        e, a, b = m[28], m[36], m[37]
        x, y, mode = e["world_x"], e["world_y"], e["mode"]
        ax, ay = a["world_x"], a["world_y"]
        age = f-self.start
        cats = [m[k] for k in range(29, 36) if c.get(k, {}).get("role") == 69
                and c[k].get("hp") and positioned(m.get(k, {}))]
        if self.militia is None and _ground(b):
            count = (bag(q) or {}).get(MILITIA)
            if not count or age > 90:
                return
            self.militia = _Seal(f, MILITIA, count, once=True)
        left = LEFT | (A if (age+5) % 10 < 4 else 0)
        if self.upper is None and ax <= 1512 and ay <= 178:
            self.upper = f
        second = left if self.upper is not None else LEFT | UP
        if self.militia is not None and not self.militia.done:
            second = self.militia.poll(f, s, 2, q, b)
        if self.upper is None:
            if age > 165:
                return
            return (LEFT | UP, second), "普通孔明左上截豹，血赵云落地后用民兵策"
        if self.turn is None:
            if age > 1190 or self.militia is None:
                return
            if (mode != 8 or e["vertical_offset"] or x >= ax-90 or cats or c[28]["hp"] >= 700):
                return (LEFT | (A if age % 10 < 4 else 0), second), "分守上路和中线，等孙权倒向左侧"
            self.turn = f
        t = f-self.turn
        if self.counter is None:
            if t > 165:
                return
            if not (mode == 3 and x <= ax-128 and abs(ay-y) < 16 and _ground(a)):
                return (RIGHT, second), "孙权从左起身，普通孔明沿上边让出刀距"
            self.counter = f
        first = (RIGHT if ax <= x else LEFT) | (A if t % 10 < 4 else 0)
        if self.evade is None:
            if f-self.counter > 1500:
                return
            if not (mode == 8 and c[28]["hp"] <= 450 and any(
                    h["mode"] == 6 and h["world_x"] < ax and abs(h["world_y"]-ay) < 18 for h in cats)):
                return (first, second), "普通孔明回身打上路，血赵云向左封住中线"
            self.evade = f
        if self.dragon is None:
            if f-self.evade > 110:
                return
            if not _ground(b):
                return (DOWN, second), "豹从身后扑来，普通孔明向下闪开"
            if ((bag(q) or {}).get(DRAGON) != 1 or p.get("gauge_full") or q.get("gauge_full")
                    or (s.get("effects") or {}).get("shared_status_ticks")):
                return
            self.dragon = _Seal(f, DRAGON, 1, once=True)
        if not self.dragon.done:
            second = self.dragon.poll(f, s, 2, q, b)
            return (DOWN, second), "血赵云等孙权倒地，确认青龙神器"
        active = ((s.get("effects") or {}).get("artifact_counters") or {}).get(DRAGON)
        if not active or self.dragon.sent is None:
            return
        if self.storm is None:
            if p.get("gauge_full") != 5 or not _ground(a) or not cats:
                return
            self.storm = f
            self.storm_targets = tuple(k-27 for k in range(29, 36) if any(m.get(k) is h for h in cats))
        if self.rush is None and _ground(b) and q.get("gauge_full") == 5:
            if x >= b["world_x"] or abs(y-b["world_y"]) > 36:
                return
            self.rush = f
        if self.cast is None:
            if f-self.storm > 475:
                return
            if f-self.storm < 100:
                first = motion_key("46B", RIGHT, f-self.storm) or 0
            if self.rush is not None and f-self.rush < 111:
                second = motion_key("46B", LEFT, f-self.rush) or 0
            if (mode != 3 or not _ground(a) or cats or c[28]["hp"] > 345
                    or not 70 < ax-x <= 155 or abs(ay-y) > 50 or not p.get("gauge_full")):
                return (first, second), "普通孔明落雷术清豹，血赵云向左猛龙出闸"
            self.cast = f
        if f-self.cast < 6:
            return (motion_key("82B", LEFT, f-self.cast), second), "孙权回身出刀，普通孔明八阵图"
        if self.lift is None:
            if f-self.cast > 140:
                return
            if mode != 12:
                return (0, 0), "等孙权浮空，保留第二本孙子兵法"
            self.lift = f
        if self.tap is None:
            wait = f-self.lift
            if mode != 12 or wait > 190 or x >= ax:
                return
            first = _seek(a, x+44, y) if wait > 5 else 0
            second = _seek(b, x+30, y-6) if wait > 5 else 0
            if (first or second or wait < 90 or not -31 <= e["vertical_offset"] <= -13
                    or not _ground(a) or not _ground(b)):
                return (first, second), "两人站孙权右侧，长枪贴近落点"
            self.tap, self.origin, self.health = f, x, c[28]["hp"]
        if self.launch is None:
            if f-self.tap > 48:
                return
            if not (c[28]["hp"] < self.health and mode == 8 and 60 <= self.origin-x <= 75
                    and -95 <= e["vertical_offset"] < 0 and 0 < b["world_x"]-x <= 98
                    and abs(b["world_y"]-y) <= 12 and _ground(b) and q.get("gauge_full")):
                keys = (LEFT | A, LEFT) if f-self.tap < 4 else (0, 0)
                return keys, "普通孔明点赤峰剑，血赵云转左等孙权扣血弹飞"
            self.launch = f
        off = f-self.launch
        if off < 150:
            first = 0 if off < 20 else LEFT | (A if (off-22) % 10 < 4 else 0)
            return (first, motion_key("28B", LEFT, off) or 0), "血赵云向左接子龙朱雀，普通孔明补普通攻击"
