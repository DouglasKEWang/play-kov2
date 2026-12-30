"""Nanjun: a left-side, empty-gauge fan and a spear carrying Sun Tzu."""
if __package__:
    from .live_huarong import _Seal
    from .live_items import CAO_REN_SEAL, XIAHOU_SEAL
    from .live_sun_pair import _BOOK, _FAN, _SPEAR, _Pressure, _ground, _team
    from .live_throw import LOTUS, bag, positioned
    from .pgm import A, C, D, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
    from live_huarong import _Seal
    from live_items import CAO_REN_SEAL, XIAHOU_SEAL
    from live_sun_pair import _BOOK, _FAN, _SPEAR, _Pressure, _ground, _team
    from live_throw import LOTUS, bag, positioned
    from pgm import A, C, D, DOWN, LEFT, RIGHT, UP
    from reactions import face_left


_NAVY, _WU, _LORE = "0x0223", "0x0226", "0x0228"
_NAMES = {_BOOK: "孙子兵法", _WU: "吴子兵法", _LORE: "道家密本", _NAVY: "水兵策",
          LOTUS: "铁莲花", XIAHOU_SEAL: "夏侯惇令", CAO_REN_SEAL: "将军印（曹仁）"}
_FULL = 1408


def _left(s, c, m):
    players = s.get("players") or {}
    if (not _team(s, c, m) or set(players) != {1, 2} or not s.get("sprites")
            or c[28]["hp"] != _FULL or c[36]["role"] != 5 or not _ground(m[28])
            or s.get("pause_combat") or s.get("position_suspended") or (s.get("effects") or {}).get("bagua")):
        return False
    for i, weapon, reach in ((1, _FAN, 100), (2, _SPEAR, 145)):
        p, hero = players[i], m[35 + i]
        if (p.get("weapon_id_hint") != weapon or p.get("lives_with_current") != 1
                or p.get("open_panel") or not p.get("panel_closed") or not _ground(hero)
                or face_left(s, p) is not False or abs(m[28]["world_y"] - hero["world_y"]) > 16
                or not 50 <= m[28]["world_x"] - hero["world_x"] <= reach):
            return False
    one, two = bag(players[1]) or {}, bag(players[2]) or {}
    return (players[1].get("gauge_full") == 0 and bool(players[2].get("gauge_full"))
            and players[1].get("hud_item_id") == LOTUS and two.get(_BOOK) == 1
            and bool(two.get(_WU)) and all(one.get(code) for code in
                                          (LOTUS, XIAHOU_SEAL, _NAVY, CAO_REN_SEAL, _LORE)))


def _continuing(s, c, m):
    # Sun Quan's bar can lose its slot and trail the damage while he is airborne.
    # Only accept this after entry. Keep checking his actual body and all clones.
    fan, spear, boss = (c.get(k, {}) for k in (36, 37, 28))
    bar = s.get("boss") or {}
    hp = boss.get("hp") or 0
    if bar:
        if bar.get("name") != "孙权" or bar.get("slot") not in (1, None):
            return False
        if bar.get("slot") is None and not (bar.get("hp_width") == _FULL
                                           and hp <= (bar.get("hp_pixels") or 0) <= _FULL):
            return False
    return (s.get("chapter") == 5 and s.get("chapter_signal") == 7 and s.get("phase_byte") == 3
            and s.get("section_signal") in (5, 6, 7)
            and not (s.get("prompt") or s.get("transition") or s.get("second_boss"))
            and boss.get("role") == boss.get("form") == 9 and 0 < hp <= _FULL
            and not any(c.get(k, {}).get("hp") and c[k].get("role") == 9 for k in range(29, 36))
            and fan.get("form") == 5 and fan.get("role") in (5, 29, 26) and fan.get("hp")
            and spear.get("role") == spear.get("form") == 13 and spear.get("hp")
            and not any(c.get(k, {}).get("hp") for k in (38, 39))
            and all(positioned(m.get(k, {})) for k in (28, 36, 37)))


class LeftSun(_Pressure):
    """Pay once per item. Gate each follow-up on the live body, stock and lane."""

    def __init__(self):
        super().__init__()
        self.started = {1, 2}  # Bypass the right-side first moves in _Pressure.
        self.start = self.last = self.health = None
        self.done = False
        self.wheel, self.paid = {}, set()
        self.xia = self.cao = self.finishing = self.chased = False
        self.retreat = self.wait = self.tide = None
        self.joined = self.braced = False
        self.edge_down = self.late_down = 0
        self.note = ""

    def _stop(self):
        self.done = True
        self.commands.clear()
        self.wheel.clear()

    def _expect(self, code):
        use = self.wheel.get(1)
        return code in self.paid or (use and use.code == code and use.sent is not None)

    def poll(self, f, s, c, m, keys, *, busy=False):
        if self.done:
            return
        if self.start is None:
            if busy or any(key & D for key in keys) or not _left(s, c, m):
                return
            self.start, self.health = f, (c[36]["hp"], c[37]["hp"])
        elif (busy or f != self.last + 1 or f - self.start > 6900 or not _continuing(s, c, m)
              or (not self.xia and (c[36]["hp"], c[37]["hp"]) != self.health)):
            return self._stop()
        self.last = f
        role, boss, remaining = c[36]["role"], m[28], c[28]["hp"]
        if role == 29:
            if self.cao or not self._expect(XIAHOU_SEAL):
                return self._stop()
            self.xia = True
        elif role == 26:
            if self.finishing or not self._expect(CAO_REN_SEAL):
                return self._stop()
            self.cao = True
        elif self.cao and CAO_REN_SEAL in self.paid and remaining <= _FULL / 10:
            self.finishing = True
        if not self.xia and (f - self.start > 270 or (remaining == _FULL and f - self.start > 48)
                             or any(m[k]["mode"] in (8, 9, 10, 11, 12) for k in (36, 37))):
            return self._stop()
        down = boss["mode"] == 8 and not boss["vertical_offset"]
        if boss["mode"] != 3:
            self.edge_down = self.edge_down + 1 if down and boss["world_x"] >= 1800 else 0
            self.late_down = self.late_down + 1 if down and self.cao and remaining <= _FULL * .16 else 0
        self.note = {29: "夏侯惇翻天斩", 26: "曹仁天马行空"}.get(role, "普通孔明与血赵云对线追击")
        pads = tuple(self._play(i, f, s, c, m) for i in (1, 2))
        return self.note, pads

    def _item(self, i, f, s, c, m, code=None):
        p, me = (s.get("players") or {}).get(i) or {}, m[35 + i]
        if code:
            count = (bag(p) or {}).get(code)
            if not count or code in self.paid:
                return 0
            self.wheel[i] = _Seal(f, code, count, once=True)
        use = self.wheel[i]
        self.note = "核对" + _NAMES[use.code]
        if use.sent is None:
            if me["mode"] != 2 or me["vertical_offset"]:
                self._stop()
                return C if p.get("open_panel") == "items" else 0
            # Selecting the book can overlap the tap. Wait for HP loss before D.
            if use.code == _BOOK and p.get("panel_closed") and p.get("hud_item_id") == _BOOK:
                if c[28]["hp"] == _FULL or m[28]["mode"] != 8 or not p.get("gauge_full"):
                    return 0
        key = use.poll(f, s, i, p, me)
        if use.done:
            stock = bag(p)
            if use.sent is None or stock is None or stock.get(use.code, 0) >= use.count:
                self._stop()
                return key
            self.paid.add(use.code)
            del self.wheel[i]
            self.ready[i] = f + 6
        return key

    def _play(self, i, f, s, c, m):
        if self.done:
            return 0
        p, hero, foe = (s.get("players") or {}).get(i) or {}, m[35 + i], m[28]
        role, hp = c[35 + i]["role"], c[28]["hp"]
        dx = foe["world_x"] - hero["world_x"]
        dy = abs(foe["world_y"] - hero["world_y"])
        side = RIGHT if dx > 0 else LEFT
        if i in self.wheel:
            return self._item(i, f, s, c, m)
        if i == 1 and f - self.start < 4:
            self.note = "普通孔明先点一次普通攻击"
            return A
        free = _ground(hero) and not s.get("pause_combat") and p.get("panel_closed") and not p.get("open_panel")
        if self.finishing and free and f >= self.ready.get(i, 0):
            item = _LORE if i == 1 else _WU
            if item not in self.paid and hp <= _FULL / 10 and abs(dx) <= 225 and dy <= 45:
                return self._item(i, f, s, c, m, item)
        edge = self.edge_down >= 55 and hp <= _FULL * .4 and dy <= 52
        late = (self.cao and not self.finishing and hp <= _FULL * .16 and dy <= 58
                and (self.late_down >= 25 or foe["mode"] == 3))
        if free and abs(dx) <= 190 and (edge or late):
            self.commands.pop(i, None)
            self.ready[i] = f + 1
            self.note = "孙权即将起身或已突进，向左上错开"
            return LEFT | UP
        if role == 26 and free and f >= self.ready.get(i, 0) and abs(dx) < 145 and dy < 35:
            return self._cast(i, f, role, "236B", RIGHT if dx >= 0 else LEFT)
        if i in self.commands:
            key = super()._seat(i, f, s, c, m)
            if key or i in self.commands:
                return key
        if not free or f < self.ready.get(i, 0):
            return 0
        if i == 2:
            if _BOOK not in self.paid:
                return self._item(i, f, s, c, m, _BOOK)
            if not self.chased:
                if (f - self.start > 160 or foe["mode"] != 8 or not p.get("gauge_full")
                        or not 110 < dx <= 320 or dy > 30):
                    self._stop()
                    return 0
                if foe["world_x"] < 1820 or foe["vertical_offset"]:
                    self.note = "等孙权靠右墙落地"
                    return 0
                self.chased = True
                self.note = "血赵云向右猛龙出闸"
                return self._cast(i, f, role, "46B", RIGHT)
            if _NAVY in self.paid and hp <= _FULL / 4 and not self.cao and not self.braced and foe["mode"] == 8:
                if self.wait is None:
                    self.wait = f
                if f - self.wait < 33 and abs(dx) < 150:
                    return DOWN
                self.braced = True
        elif role == 5:
            if not self.xia and foe["mode"] == 8:
                if _BOOK in self.paid and LOTUS not in self.paid and 80 <= dx <= 275 and dy <= 32:
                    return self._item(i, f, s, c, m, LOTUS)
                if LOTUS in self.paid and XIAHOU_SEAL not in self.paid and dx > 120:
                    return self._item(i, f, s, c, m, XIAHOU_SEAL)
            elif (foe["mode"] == 8 and hp <= _FULL / 4 and not self.cao and _NAVY in self.paid
                  and CAO_REN_SEAL not in self.paid and abs(dx) < 160 and p.get("gauge_full") == 0):
                return self._item(i, f, s, c, m, CAO_REN_SEAL)
            elif self.xia and foe["mode"] == 8 and foe["world_x"] > 1800:
                troops = [m[k] for k in range(29, 36) if c.get(k, {}).get("role") == 69
                          and c[k].get("hp") and positioned(m.get(k, {}))]
                if troops and _NAVY not in self.paid:
                    return self._item(i, f, s, c, m, _NAVY)
                if troops and not self.joined:
                    if self.tide is None:
                        self.tide = f
                    if f - self.tide < 54:
                        if foe["vertical_offset"] < 0 and any(abs(t["world_x"] - foe["world_x"]) < 5
                                                              and not t["vertical_offset"] for t in troops):
                            self.joined = True
                            self.ready[i] = f + 5
                        self.note = "等增援与孙权挤到同一墙角"
                        return 0
        elif role == 29:
            if foe["world_x"] >= 1820 and foe["mode"] == 8:
                if self.retreat is None and 0 <= dx <= 12:
                    self.retreat = f
                if self.retreat is not None and f - self.retreat < 24 and dx < 45:
                    self.note = "夏侯惇贴墙过近，让出攻击距离"
                    return LEFT
            self.retreat = None
        if not (foe["mode"] == 3 and abs(dx) < 188 and dy < 25 and abs(foe["vertical_offset"]) < 100):
            if role == 5 and p.get("gauge_full") and abs(dx) <= 140 and dy <= 26 and foe["vertical_offset"] > -95:
                return self._cast(i, f, role, "46B", side)
            if role == 13 and p.get("gauge_full") and abs(dx) <= 103 and dy <= 28 and foe["vertical_offset"] > -115:
                return self._cast(i, f, role, "28B", side)
        return super()._seat(i, f, s, c, m)
