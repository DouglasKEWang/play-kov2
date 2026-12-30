"""One gauge on the fan, water on the spear. Catch both rulers in one Eight Trigrams."""
if __package__:
    from .live_courtyard import _rulers
    from .live_huarong import _Seal
    from .live_ice_sun import _align
    from .live_king_relief import Relief
    from .live_items import CAO_REN_SEAL, WATER
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .live_tomb_pair import _pair
    from .pgm import A, C, DOWN, LEFT, RIGHT, UP
else:
    from live_courtyard import _rulers
    from live_huarong import _Seal
    from live_ice_sun import _align
    from live_king_relief import Relief
    from live_items import CAO_REN_SEAL, WATER
    from live_moves import motion_key
    from live_throw import bag, positioned
    from live_tomb_pair import _pair
    from pgm import A, C, DOWN, LEFT, RIGHT, UP

_MANUAL = "0x0228"
_SAILORS = "0x0223"


def _ground(body):
    return body["mode"] == 2 and not body["vertical_offset"]


def _approach(s, c, m):
    if not _pair(s, c, m) or s.get("pause_combat"):
        return
    slots = _rulers(c, m)
    if not slots:
        return
    for i, weapon in ((1, "0x024D"), (2, "0x0243")):
        p = s["players"][i]
        if p.get("weapon_id_hint") != weapon or p.get("open_panel") or not p.get("panel_closed"):
            return
    first, second = (bag(s["players"][i]) or {} for i in (1, 2))
    if s["players"][1].get("gauge_full") != 1 or second.get(WATER) != 1:
        return
    sun, cao = (m[k] for k in slots)
    a, b = m[36], m[37]
    if (not all(_ground(t) for t in (sun, cao, a, b)) or any(c[k]["hp"] != 704 for k in slots)
            or abs(sun["world_y"]-a["world_y"]) > 24):
        return
    gauge = s["players"][2].get("gauge_full")
    near = sun["world_x"]-a["world_x"]
    span, lanes = cao["world_x"]-sun["world_x"], cao["world_y"]-sun["world_y"]
    lead, split = a["world_x"]-b["world_x"], b["world_y"]-a["world_y"]
    if (first.get(_MANUAL) and gauge == 0 and 120 <= near <= 152 and 0 < span < 70
            and 12 <= lanes <= 55 and 15 <= lead <= 65 and 0 < split <= 30):
        return slots
    # Sun Quan can sprint ahead when the bears were at opposite edges.
    # Cast a little sooner, so the spear has room to turn after the first pass.
    if (gauge == 1 and first.get(CAO_REN_SEAL) and not first.get(_MANUAL)
            and 110 <= near <= 165 and 0 < span < 130 and -10 <= lanes <= 55
            and -30 <= lead <= 95 and -10 < split <= 40):
        return slots


class BaguaKings:
    wide = False
    turn = relief = None

    def __init__(self):
        self.last = self.enter = self.open = self.lift = self.water = None
        self.tap = self.launch = self.follow = self.repeat = self.retreat = None
        self.wake = self.cover = self.guard = self.action = None
        self.motion, self.ready, self.attempted = [None, None], [0, 0], set()
        self.paid = set()
        self.done = False

    def _stop(self, s):
        self.done = True
        seat, item = self.action or (1, self.water)
        owner = s.get("players", {}).get(seat+1) or {}
        if item and not item.done and owner.get("open_panel") == "items":
            return "双王已脱阵，收起道具盘", *((0, C) if seat else (C, 0))

    def poll(self, f, s, c, m):
        if self.done:
            return
        if (s.get("chapter") != 6 or s.get("chapter_signal") != 6 or s.get("phase_byte") != 8
                or s.get("section_signal") not in (7, 8, 9) or s.get("prompt") or s.get("transition")
                or not isinstance(s.get("players"), dict) or any(c.get(i, {}).get("hp") for i in (38, 39))):
            return
        if self.enter is None:
            slots = _approach(s, c, m)
            if not slots:
                return
            self.sun, self.cao = slots
            self.wide = s["players"][2].get("gauge_full") == 1
            self.enter = f
        elif self.last != f-1:
            return self._stop(s)
        self.last = f
        if self.relief is not None:
            return self.relief.poll(f, s, c, m)
        for j, role, weapon in ((36, 5, "0x024D"), (37, 13, "0x0243")):
            unit = c.get(j, {})
            if ((s["players"].get(j-35) or {}).get("weapon_id_hint") not in (None, weapon)
                    or unit.get("role") != role or unit.get("form") != role
                    or not unit.get("hp") or not positioned(m.get(j, {}))):
                return self._stop(s)
        foes = []
        for slot, role in ((self.sun, 9), (self.cao, 22)):
            unit = c.get(slot, {})
            if unit.get("hp"):
                if unit.get("role") != role or unit.get("form") != role or not positioned(m.get(slot, {})):
                    return self._stop(s)
                foes.append(slot)
        if not foes:
            return self._stop(s)
        if self.cover is not None:
            return self._fight(f, s, c, m, foes)
        if len(foes) != 2 or any(m[k]["mode"] in (8, 9, 10, 11, 12) for k in (36, 37)):
            return self._stop(s)
        sun, cao, a, b = (m[k] for k in (*foes, 36, 37))
        x, y = sun["world_x"], sun["world_y"]
        one, two = (s["players"].get(j, {}) for j in (1, 2))
        if self.open is None:
            if f-self.enter > 24 or not all(_ground(t) for t in (a, b, sun, cao)):
                return self._stop(s)
            reach = 130 if self.wide else 110
            if x-a["world_x"] > reach:
                return "孙权接近，松开两席方向键", 0, 0
            if (one.get("gauge_full") != 1 or two.get("gauge_full") != int(self.wide)
                    or (bag(two) or {}).get(WATER) != 1 or not 62 <= x-a["world_x"] <= reach):
                return self._stop(s)
            self.open = f
        age = f-self.open
        if age < 6:
            return "双王同向逼近，普通孔明开八阵图", motion_key("82B", RIGHT, age), 0
        if self.lift is None:
            if age > 48:
                return self._stop(s)
            if sun["mode"] != 12 or one.get("gauge_full") != 0:
                return "等八阵图实际浮起孙权", 0, 0
            if two.get("gauge_full") != int(self.wide) or (bag(two) or {}).get(WATER) != 1:
                return self._stop(s)
            self.lift, self.water = f, _Seal(f, WATER, 1, once=True)
        stones = ((s.get("effects") or {}).get("bagua") or {}).get("stone_ticks") or 0
        if self.tap is None:
            if f-self.lift > 250 or sun["mode"] != 12:
                return self._stop(s)
            # Both targets need to lie in the fan swing. The spear steps
            # forward to face right while the fan starts the first hit.
            line = y + min(10, max(0, (cao["world_y"]-y)//3 + 1))
            first = _align(a, x-44, line) if f-self.lift > 40 else 0
            if not self.water.done:
                return "孙权已浮空，血赵云用神龙古水", first, self.water.poll(f, s, 2, two, b)
            if self.water.sent is None or bag(two) is None or bag(two).get(WATER):
                return self._stop(s)
            second = _align(b, x-51, line)
            if (first or second or not _ground(a) or not _ground(b) or not 0 < stones <= 165
                    or not -32 <= sun["vertical_offset"] <= -10 or cao["mode"] != 12
                    or not -55 <= cao["vertical_offset"] <= -5 or two.get("gauge_full") != 5):
                return "两人对准两名首领之间，等两人落回扇面", first, second
            self.tap, self.origin = f, x
            self.health = tuple(c[k]["hp"] for k in foes)
        if self.launch is None:
            if f-self.tap > 48:
                return self._stop(s)
            if not self._bounced(c, m, foes, two):
                return ("普通孔明点扇，血赵云向右转身", RIGHT | A, RIGHT) if f-self.tap < 4 else (
                    "核对两名首领掉血、向右弹飞", 0, 0)
            self.launch = f
        if self.follow is None:
            age = f-self.launch
            if age > 105:
                return self._stop(s)
            if not (age >= 60 and 0 < stones <= 73 and _ground(a) and 0 < x-a["world_x"] < 75
                    and all(m[k]["mode"] == 12 and c[k]["hp"] <= before-180
                            for k, before in zip(foes, self.health))):
                return ("血赵云子龙朱雀，普通孔明跟到下一次浮空处",
                        _align(a, x-42, y+8), motion_key("28B", RIGHT, age) or 0)
            self.follow, self.origin = f, x
            self.health = tuple(c[k]["hp"] for k in foes)
        if self.repeat is None:
            if f-self.follow > 55 or not stones:
                return self._stop(s)
            if not self._bounced(c, m, foes, two):
                return ("两名首领再次浮起，普通孔明再点一下", RIGHT | A if f-self.follow < 5 else 0,
                        _align(b, self.origin-16, y+15))
            if self.wide:
                if self.turn is None:
                    self.turn = f
                if f-self.turn < 8:
                    # The spear backed up to the fan. Down-up-B alone
                    # cannot correct a left-facing start.
                    return "两人已弹起，血赵云先向右转身", 0, RIGHT
            self.repeat = f
        if self.retreat is None:
            age = f-self.repeat
            if age > 65:
                return self._stop(s)
            if not (age >= 24 and b["mode"] == 6 and b["world_x"] >= x
                    and -102 <= b["vertical_offset"] < -40):
                return "再次确认弹飞，血赵云第二次子龙朱雀", 0, motion_key("28B", RIGHT, age) or 0
            self.retreat = f
        if f-self.retreat > 175:
            return self._stop(s)
        if self.wide and Relief.landing(s, c, m, self.sun, self.cao):
            self.relief = Relief(f, self.sun, self.cao, c[36]["hp"])
            return self.relief.poll(f, s, c, m)
        if self.wake is None and all(m[k]["mode"] == 3 and not m[k]["vertical_offset"] for k in foes):
            self.wake = f
        if self.wake is None or f-self.wake < 13:
            return "双王将起身，普通孔明向上让开回冲", *(UP if t["world_y"] > 165 else 0 for t in (a, b))
        self.cover = f
        return self._fight(f, s, c, m, foes)

    def _bounced(self, c, m, foes, two):
        sun, spear = m[self.sun], m[37]
        return (all(c[k]["hp"] < before and m[k]["mode"] == 8 for k, before in zip(foes, self.health))
                and sun["world_x"]-self.origin >= 18 and -95 <= sun["vertical_offset"] < 0
                and _ground(spear) and two.get("gauge_full")
                and 0 < sun["world_x"]-spear["world_x"] <= 98)

    def _fight(self, f, s, c, m, foes):
        cao, spear = m.get(self.cao), m[37]
        if (self.guard is None and self.action is None and self.cao in foes and cao["mode"] == 3 and cao["vertical_offset"] < -24
                and 0 <= cao["world_x"]-spear["world_x"] <= 85
                and abs(cao["world_y"]-spear["world_y"]) < 30):
            self.guard = f
            self.motion = [None, None]
        if self.guard is not None and f-self.guard < 42:
            return "近身曹操腾空，面向落点格挡", RIGHT | C, RIGHT | C
        left, right = (self._pad(f, s, c, m, foes, j) for j in (0, 1))
        return left[1] + " / " + right[1], left[0], right[0]

    def _pad(self, f, s, c, m, foes, j):
        p, me = s["players"].get(j+1, {}), m[36+j]
        x, y = me["world_x"], me["world_y"]
        if self.action and self.action[0] == j:
            wheel = self.action[1]
            key = wheel.poll(f, s, j+1, p, me)
            if wheel.done:
                stock = bag(p)
                if wheel.sent is not None and stock is not None and stock.get(wheel.code, 0) < wheel.count:
                    self.paid.add(wheel.code)
                self.action = None
            return key, "核对水兵策" if j else "核对道家密本"
        if p.get("open_panel"):
            self.motion[j] = None
            return C, "收起道具盘"
        if self.motion[j]:
            at, target, cmd, facing = self.motion[j]
            key = motion_key(cmd, facing, f-at)
            if key is not None and target in foes and me["mode"] not in (8, 9, 10):
                return key, _MOVES[cmd]
            self.motion[j] = None
            self.ready[j] = f+3
        if not p or not _ground(me) or f < self.ready[j]:
            return 0, "等落地或收招"

        def cost(k):
            foe = m[k]
            fallen = foe["mode"] == 8 and foe["vertical_offset"] > -22
            return abs(x-foe["world_x"]) + 3*abs(y-foe["world_y"]) + (150 if fallen else 0)

        slot = min(foes, key=cost)
        foe = m[slot]
        dx, dy = abs(x-foe["world_x"]), abs(y-foe["world_y"])
        side = LEFT if x > foe["world_x"] else RIGHT
        lane = UP if y > foe["world_y"] else DOWN
        code = _SAILORS if j else _MANUAL
        if self.action is None and code not in self.attempted and (not j or _MANUAL in self.paid):
            count = (bag(p) or {}).get(code)
            if count:
                wheel = _Seal(f, code, count, once=True)
                self.attempted.add(code)
                self.action = j, wheel
                return wheel.poll(f, s, j+1, p, me), "选择水兵策" if j else "选择道家密本"

        def cast(cmd):
            self.motion[j] = f, slot, cmd, side
            return motion_key(cmd, side, 0), _MOVES[cmd]

        if (j and p.get("gauge_full") and dx < 145 and dy <= 24
                and foe["mode"] in (1, 2, 3, 6, 8)):
            return cast("28B")
        if (not j and len(foes) == 1 and slot == self.cao and c[slot]["hp"] <= 40
                and dx < 150 and dy <= 25):
            return cast("236A")
        if dx <= 108 and dy <= 18:
            if j:
                return cast("28A")
            if dx <= 64:
                return side | (A if (f-self.cover-1) % 10 < 5 else 0), "贴身普通攻击"
            return cast("236A")
        return (side if dx > 72 else 0) | (lane if dy > 8 else 0), "对准首领脚线"


_MOVES = {"28B": "血赵云子龙朱雀", "28A": "血赵云大鹏展翅", "236A": "普通孔明迎风掸尘"}
