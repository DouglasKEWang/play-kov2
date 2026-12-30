"""Sun Quan on the Nanjun route. Pay for the book only on a confirmed lift."""
if __package__:
    from .live_huarong import _Seal
    from .live_items import XIAHOU_SEAL
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .pgm import A, C, D, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
    from live_huarong import _Seal
    from live_items import XIAHOU_SEAL
    from live_moves import motion_key
    from live_throw import bag, positioned
    from pgm import A, C, D, DOWN, LEFT, RIGHT, UP
    from reactions import face_left


_BOOK = "0x0225"
_FAN, _SPEAR = "0x024C", "0x0243"


def _ground(body):
    return body["mode"] == 2 and not body["vertical_offset"]


def _team(s, c, m):
    """A summon replaces the active role, but the owner's form stays the same."""
    boss = c.get(28, {})
    fan, spear = c.get(36, {}), c.get(37, {})
    bar = s.get("boss") or {}
    return (s.get("chapter") == 5 and s.get("chapter_signal") == 7 and s.get("phase_byte") == 3
            and s.get("section_signal") in (5, 6)
            and not (s.get("prompt") or s.get("transition") or s.get("second_boss"))
            and (not bar or bar.get("name") == "孙权" and bar.get("slot") == 1)
            and boss.get("role") == boss.get("form") == 9 and 0 < (boss.get("hp") or 0) <= 1408
            and not any(c.get(k, {}).get("hp") and c[k].get("role") == 9 for k in range(29, 36))
            and fan.get("form") == 5 and fan.get("role") in (5, 29) and fan.get("hp")
            and spear.get("role") == spear.get("form") == 13 and spear.get("hp")
            and not any(c.get(k, {}).get("hp") for k in (38, 39))
            and all(positioned(m.get(k, {})) for k in (28, 36, 37)))


def _opening(s, c, m):
    p = s.get("players") or {}
    if (set(p) != {1, 2} or c[28]["hp"] != 1408 or c[36]["role"] != 5
            or s.get("pause_combat") or s.get("position_suspended")
            or (s.get("effects") or {}).get("bagua") or not _ground(m[28])):
        return False
    for i, weapon in ((1, _FAN), (2, _SPEAR)):
        hero, boss = m[35 + i], m[28]
        if (not _ground(hero) or p[i].get("weapon_id_hint") != weapon
                or p[i].get("lives_with_current") != 1 or not p[i].get("panel_closed")
                or p[i].get("open_panel") or not p[i].get("gauge_full")
                or not 65 <= hero["world_x"] - boss["world_x"] <= 145
                or abs(hero["world_y"] - boss["world_y"]) > 32):
            return False
    return ((bag(p[2]) or {}).get(_BOOK) == 1
            and bool((bag(p[1]) or {}).get(XIAHOU_SEAL)))


def _align(s, p, hero, target, distance):
    if not _ground(hero):
        return 0
    dx = hero["world_x"] - target["world_x"] - distance
    dy = target["world_y"] - hero["world_y"]
    side = LEFT if dx > 4 else RIGHT if dx < -4 else 0
    if not side and face_left(s, p) is False:
        side = LEFT
    return side | (DOWN if dy > 5 else UP if dy < -5 else 0)


class SunPair:
    """A right-side opening, with a separate response to the right-wall wake-up."""

    def __init__(self):
        self.last = self.start = self.origin = self.health = None
        self.done = self.paid = self.connected = False
        self.book = self.tap = self.launch = self.follow = None
        self.pressure = None

    def _stop(self):
        self.done = True

    def poll(self, f, s, c, m, keys, *, busy=False):
        if self.done:
            return
        if busy or not _team(s, c, m):
            if self.start is not None:
                self._stop()
            return
        hp = c[36]["hp"], c[37]["hp"]
        if self.start is None:
            if any(key & D for key in keys) or not _opening(s, c, m):
                return
            self.start, self.health, self.origin = f, hp, m[28]["world_x"]
            self.initial = s["players"][1]["gauge_full"]
        elif self.last != f - 1 or hp != self.health or f - self.start > 3600:
            return self._stop()
        self.last = f
        if self.pressure is None:
            if c[36]["role"] != 5 or (m[36]["mode"] in (8, 9, 10, 11)
                                      or m[37]["mode"] in (8, 9, 10, 11)):
                return self._stop()
            result = self._lift(f, s, c, m)
            if self.pressure is None:
                return result
        return self.pressure.poll(f, s, c, m)

    def _cancel_book(self, two):
        self._stop()
        if (self.book and self.book.sent is None and self.book.tries
                and two.get("open_panel") == "items"):
            return "合击条件已变，血赵云收起道具盘", (0, C)

    def _lift(self, f, s, c, m):
        age = f - self.start
        players = s.get("players") or {}
        one, two = players.get(1) or {}, players.get(2) or {}
        target, fan, spear = m[28], m[36], m[37]
        effect = (s.get("effects") or {}).get("bagua")
        if age < 11:
            # On the first walk cycle the game can still swallow a direction.
            if age == 3 and (not _ground(target) or not 0 < target["world_x"] - self.origin < 24
                             or not _ground(fan) or not one.get("gauge_full")):
                return self._stop()
            key = motion_key("82B", LEFT, age - 3) if age >= 3 else 0
            return "等孙权迈步，孔明开八阵图", (key or 0, DOWN if age < 9 else LEFT | C)
        if self.tap is not None:
            return self._rebound(f, s, c, m)
        if age > 350:
            return self._cancel_book(two)
        if target["mode"] != 12 or not effect:
            if self.book or self.paid or age >= 50:
                return self._cancel_book(two)
            return "等八阵图实际浮空", (0, LEFT | C)
        if not self.paid:
            if self.book is None:
                if (one.get("gauge_full") is None or one["gauge_full"] >= self.initial
                        or not two.get("gauge_full") or not _ground(spear)
                        or (bag(two) or {}).get(_BOOK) != 1):
                    return self._stop()
                self.book = _Seal(f, _BOOK, 1, once=True)
            if self.book.sent is None and (not two.get("gauge_full") or not _ground(spear)):
                return self._cancel_book(two)
            key = self.book.poll(f, s, 2, two, spear)
            if self.book.done:
                stock = bag(two)
                if self.book.sent is None or stock is None or stock.get(_BOOK, 0):
                    return self._cancel_book(two)
                self.paid = True
            return "确认孙权浮空，血赵云用孙子兵法", (0, key)
        if s.get("pause_combat"):
            return "等道具生效", (0, 0)
        keys = _align(s, one, fan, target, 35), _align(s, two, spear, target, 32)
        if any(keys):
            return "靠到孙权右侧，对齐脚线", keys
        if (not _ground(fan) or not _ground(spear) or not -24 <= target["vertical_offset"] <= -12
                or not 0 < effect.get("stone_ticks", 999) <= 140 or not two.get("gauge_full")
                or face_left(s, one) is not True or face_left(s, two) is not True):
            return "等孙权回落到五火神焰扇能点中的高度", (0, 0)
        self.tap, self.before, self.x = f, c[28]["hp"], target["world_x"]
        return self._rebound(f, s, c, m)

    def _rebound(self, f, s, c, m):
        dt = f - self.tap
        foe, fan, spear = m[28], m[36], m[37]
        x, y, z = foe["world_x"], foe["world_y"], foe["vertical_offset"]
        team = s.get("players") or {}
        hp = c[28]["hp"]
        if dt < 4:
            return "孔明点一次普通攻击，血赵云靠近", (LEFT | A, LEFT)
        if self.launch is None:
            if dt >= 65 or not (s.get("effects") or {}).get("bagua"):
                return self._stop()
            if (dt < 27 or hp >= self.before or foe["mode"] != 8 or z > -22
                    or x >= self.x or not _ground(spear) or not (team.get(2) or {}).get("gauge_full")):
                return "核对点打失血和弹飞方向", (0, LEFT if dt < 9 else 0)
            self.launch, self.contact = f, hp
        age = f - self.launch
        if age < 8:
            if age in (0, 4) and (not _ground(spear) or not team.get(2, {}).get("gauge_full")
                                 or face_left(s, team[2]) is not True):
                return self._stop()
            return "血赵云接子龙朱雀", (0, motion_key("28B", LEFT, age))
        if hp < self.contact:
            self.connected = True
        if self.follow is None and 36 <= age <= 68 and self.connected and _ground(fan):
            if (team.get(1, {}).get("weapon_id_hint") == _FAN and -65 <= z < 0
                    and 0 < fan["world_x"] - x < 233 and abs(y - fan["world_y"]) <= 22):
                self.follow = f
        if self.follow is not None and f - self.follow < 12:
            key = (DOWN, DOWN | LEFT, LEFT | A)[(f - self.follow) // 4]
            return "子龙朱雀命中期间，孔明迎风掸尘补伤", (key, 0)
        if age < 95:
            return "核对子龙朱雀实扣", (0, 0)
        if not self.connected:
            return self._stop()
        if age < 134:
            return "向右分开脚线避开孙权反击", (RIGHT | UP, RIGHT | DOWN)
        self.pressure = _Pressure()


class _Pressure:
    """Keep checking reach, impact lane and form after every short attack."""

    def __init__(self):
        self.commands, self.ready = {}, {}
        self.summon = self.edge = self.escape = None
        self.started = set()

    def _cast(self, i, f, role, command, side):
        self.commands[i] = f, role, command, side
        self.ready[i] = f + 11
        return motion_key(command, side, 0)

    def poll(self, f, s, c, m):
        foe = m[28]
        if (self.edge is None and foe["mode"] == 8 and not foe["vertical_offset"]
                and foe["world_x"] > 1800 and c[28]["hp"] < 704):
            self.edge = f
        pads = tuple(self._seat(i, f, s, c, m) for i in (1, 2))
        if self.summon:
            label = "血赵云掩护孔明用夏侯惇令"
        elif self.escape is not None and f - self.escape < 32:
            label = "孙权贴墙落地，夏侯惇上移躲反击"
        elif c[36]["role"] == 29:
            label = "夏侯惇用翻天斩，血赵云看脚线跟进"
        else:
            label = "孔明和血赵云重新对线"
        return label, pads

    def _seat(self, i, f, s, c, m):
        me, foe = m[35 + i], m[28]
        role = c[35 + i]["role"]
        p = (s.get("players") or {}).get(i) or {}
        if i == 1 and self.summon is not None:
            key = self.summon.poll(f, s, i, p, me)
            if self.summon.done:
                self.summon = None
                self.ready[i] = f + 6
            return key
        if i in self.commands:
            start, owner, code, side = self.commands[i]
            key = motion_key(code, side, f - start)
            if (key is not None and owner == role and me["mode"] not in (8, 9, 10, 11, 12)
                    and not p.get("open_panel")):
                return key
            del self.commands[i]
        if (not _ground(me) or f < self.ready.get(i, 0) or s.get("pause_combat")
                or p.get("open_panel") or not p.get("panel_closed")):
            return 0
        dx, dy = foe["world_x"] - me["world_x"], foe["world_y"] - me["world_y"]
        x, y, z = abs(dx), abs(dy), foe["vertical_offset"]
        side = RIGHT if dx > 0 else LEFT
        if i == 1 and self.edge is not None:
            if self.escape is None:
                self.escape = f
            if f - self.escape < 32:
                return UP
        if i not in self.started:
            self.started.add(i)
            if i == 1:
                count = (bag(p) or {}).get(XIAHOU_SEAL)
                if count and role == 5 and not p.get("gauge_full"):
                    self.summon = _Seal(f, XIAHOU_SEAL, count, once=True)
                    return self.summon.poll(f, s, i, p, me)
            elif x <= 105 and y <= 32:
                return self._cast(i, f, role, "236A", side)
        if foe["mode"] == 3 and x < 188 and y < 25 and abs(z) < 100 and role != 29:
            return C | side
        if role == 29 and x <= 158 and y <= 30:
            return self._cast(i, f, role, "28B", side)
        if role in (5, 13) and x <= (104 if i == 2 else 150) and y < 19 and z > -66:
            return self._cast(i, f, role, "236A", side)
        if x > 54 or y > 14:
            return (side if x > 54 else 0) | ((DOWN if dy > 0 else UP) if y > 10 else 0)
        self.ready[i] = f + 5
        return side | A
