"""Reach the back of the elephant and separate the pursuers when no Xiahou Dun seal remains."""
if __package__:
    from .kov2_state import item_ready
    from .live_chifeng_pass import _armour
    from .live_items import CAO_REN_SEAL
    from .live_huarong import _Seal
    from .live_mountain_ride import MILITIA, XIAHOU_SEAL, _present
    from .live_moves import motion_key
    from .live_throw import GOLD, LOTUS, bag, positioned
    from .pgm import C, D, DOWN, LEFT, RIGHT, UP
else:
    from kov2_state import item_ready
    from live_chifeng_pass import _armour
    from live_items import CAO_REN_SEAL
    from live_huarong import _Seal
    from live_mountain_ride import MILITIA, XIAHOU_SEAL, _present
    from live_moves import motion_key
    from live_throw import GOLD, LOTUS, bag, positioned
    from pgm import C, D, DOWN, LEFT, RIGHT, UP


_WATER, _WU_BOOK = "0x0223", "0x0226"


def _loose_pair(s, c, m):
    players = s.get("players") or {}
    boss, one, two = (m[k] for k in (28, 36, 37))
    if (set(players) != {1, 2} or s.get("pause_combat") or s.get("position_suspended")
            or c[36]["role"] != 5 or c[28]["hp"] != 704 or boss["mode"] != 1
            or one["mode"] != 3 or two["mode"] != 2 or c[36]["hp"] > 32 or c[37]["hp"] > 48
            or not 120 <= two["world_x"] - one["world_x"] <= 260
            or not 170 <= boss["world_x"] - two["world_x"] <= 246
            or any(v["vertical_offset"] or abs(v["world_y"] - boss["world_y"]) > 32 for v in (one, two))):
        return False
    for i, weapon in ((1, "0x024C"), (2, "0x0243")):
        p = players[i]
        if (p.get("weapon_id_hint") != weapon or p.get("lives_with_current") != 1
                or p.get("gauge_full") != 1 or p.get("open_panel") or not p.get("panel_closed")):
            return False
    inv = bag(players[1])
    if not inv or inv.get(XIAHOU_SEAL):
        return False
    left = [k for k in range(29, 36) if c.get(k, {}).get("hp") and c[k].get("role") != 56]
    return (len(left) == 1 and c[left[0]].get("role") == 48 and positioned(m.get(left[0], {}))
            and m[left[0]]["mode"] == 1 and m[left[0]]["world_x"] < one["world_x"])


class _Crossing:
    """Both players are still themselves. Cross the charge before covering the rear."""

    def __init__(self):
        self.start = self.last = self.step_until = None
        self.done = self.turned = self.threat = False
        self.ready = 0
        self.moves, self.release, self.bars = {}, {}, {}

    def poll(self, f, s, c, m, keys, *, busy=False):
        if self.done:
            return
        if (busy or any(k & D for k in keys) or not _present(s, c, m) or c[36]["role"] != 5
                or self.start is not None and (f != self.last + 1 or f - self.start > 2700)):
            self.ready = 0
            self.done = self.start is not None
            return
        if self.start is None:
            if not _loose_pair(s, c, m):
                self.ready = 0
                return
            # Confirm that the spear has actually landed and is free to walk.
            self.ready = self.ready + 1 if self.last == f - 1 else 1
            self.last = f
            if self.ready < 4:
                return
            self.start = f
        self.last = f
        players = s.get("players") or {}
        if not self.turned and not self.threat and len(self.bars) == 2 and all(
                (players.get(i) or {}).get("gauge_full") == 0 for i in (1, 2)):
            crowd = [k for k in range(29, 36) if c.get(k, {}).get("hp") and c[k].get("role") in (48, 58, 59)]
            if len(crowd) >= 3:
                self.threat = any(c[k]["role"] == 48 and positioned(m.get(k, {}))
                                  and m[k]["mode"] in (2, 3)
                                  and any(50 < m[t]["world_x"] - m[k]["world_x"] <= 295
                                          and abs(m[t]["world_y"] - m[k]["world_y"]) <= 42 for t in (36, 37))
                                  for k in crowd)
        pair = tuple(self._pad(f, i, s, c, m, players.get(i) or {}) for i in (1, 2))
        if self.step_until is not None and f < self.step_until:
            return "孔明向上避开后排攻击，血赵云继续压住战象", pair
        if self.threat or self.moves.get(1, (0, 0, None))[2] == "rear":
            return "后方敌兵接近，孔明回身迎风掸尘", pair
        return "避开战象正面，找机会贴身接大鹏展翅", pair

    def _cast(self, f, i, side, cmd):
        self.moves[i] = f, side, cmd
        return motion_key("236A" if cmd == "rear" else cmd, side, 0)

    def _pad(self, f, i, s, c, m, p):
        body, foe = m[35 + i], m[28]
        mode, x, y = body["mode"], body["world_x"], body["world_y"]
        dx, dy = foe["world_x"] - x, foe["world_y"] - y
        a, b = abs(dx), abs(dy)
        side, lane = (LEFT if dx < 0 else RIGHT), (UP if dy < 0 else DOWN)
        if i in self.moves:
            at, face, cmd = self.moves[i]
            key = motion_key("236A" if cmd == "rear" else cmd, face, f - at)
            if key is not None and mode not in (8, 9, 10, 11, 12):
                return key
            del self.moves[i]
            self.release[i] = f + 3
        if (f < self.release.get(i, 0) or s.get("pause_combat") or mode not in (2, 3, 6)
                or p.get("open_panel") or not p.get("panel_closed")):
            return 0
        if f - self.start < 125 and foe["mode"] in (1, 3):
            return side | (DOWN if dy > -43 else 0)
        if mode != 2 or body["vertical_offset"]:
            return 0
        if i == 1 and self.threat:
            self.threat, self.turned = False, True
            return self._cast(f, i, LEFT, "rear")
        if i == 1 and self.turned:
            if self.step_until is None:
                for k in range(29, 36):
                    enemy = m.get(k, {})
                    if (c.get(k, {}).get("hp") and c[k].get("role") == 48 and positioned(enemy)
                            and enemy["mode"] in (2, 3) and not enemy["vertical_offset"]
                            and 0 < x - enemy["world_x"] <= 180 and abs(y - enemy["world_y"]) < 20):
                        self.step_until = f + 36
                        break
            if self.step_until is not None and f < self.step_until:
                return UP
        if ((p.get("gauge_full") or 0) > 0 and f - self.bars.get(i, -100) > 90
                and foe["mode"] != 1 and a <= (171 if i == 1 else 148) and b <= 29):
            self.bars[i] = f
            return self._cast(f, i, side, "28B")
        if foe["mode"] == 3 and a < 245 and b <= 28:
            return side | (UP if y >= 208 else DOWN)
        if i == 1 and a < 160 and b <= 25:
            return self._cast(f, i, side, "236A")
        if i == 2 and a <= 130 and b <= 24:
            return self._cast(f, i, side, "28A")
        return (side if a > 63 else 0) | (lane if b > 9 else 0)


def _rearguard_window(s, c, m):
    """The rider is about to dismount, and both have recovered from their attacks."""
    boss, players = c[28], s.get("players") or {}
    return (boss.get("role") == 42 and 0 < (boss.get("hp") or 0) <= 220
            and m[28]["mode"] in (2, 8) and not s.get("pause_combat")
            and all(m[k]["mode"] == 2 and not m[k]["vertical_offset"] for k in (36, 37))
            and all((players.get(i) or {}).get("gauge_full") == 0 for i in (1, 2))
            and sum(1 for k in range(29, 36) if c.get(k, {}).get("role") == 48 and c[k].get("hp")
                    and positioned(m.get(k, {})) and m[k]["world_x"] < m[36]["world_x"]) >= 2)


def _foot_here(s, c, m):
    boss = s.get("boss") or {}
    return (s.get("chapter") == s.get("chapter_signal") == 6 and s.get("phase_byte") == 0
            and s.get("section_signal") in (0, 1, 2)
            and not (s.get("transition") or s.get("prompt") or s.get("second_boss"))
            and (not boss or boss.get("name") == "孟优" and boss.get("slot") in (None, 1))
            and all(c.get(k, {}).get("role") == code and c[k].get("form") == code and c[k].get("hp")
                    and positioned(m.get(k, {})) for k, code in ((28, 45), (36, 5), (37, 13)))
            and not any(c.get(k, {}).get("hp") for k in (38, 39))
            and not any(c.get(k, {}).get("hp") and c[k].get("role") in (41, 42, 45) for k in range(29, 36)))


def _pincer_ready(s, c, m):
    """Two players without a summon, spear on its last life, fan covering from the front."""
    players = s.get("players") or {}
    if (set(players) != {1, 2} or not _present(s, c, m) or s.get("position_suspended")
            or c[36]["role"] != 5 or c[28]["hp"] != 704 or m[28]["mode"] != 1
            or not 0 <= m[36]["world_x"]-m[37]["world_x"] < 125):
        return False
    for i, weapon, lives in ((1, "0x024D", 2), (2, "0x0243", 1)):
        p, body = players[i], m[35+i]
        stock = bag(p)
        if (p.get("weapon_id_hint") != weapon or p.get("lives_with_current") != lives
                or p.get("gauge_full") != 1 or not stock or stock.get(XIAHOU_SEAL) or stock.get(CAO_REN_SEAL)
                or body["mode"] != 2 or body["vertical_offset"]
                or not 135 <= m[28]["world_x"]-body["world_x"] <= 275
                or abs(m[28]["world_y"]-body["world_y"]) > 35):
            return False
    # Keep at least one lotus for the second wave. Only the last militia
    # frees its slot, and even then we recheck the new HUD selection.
    first, second = bag(players[1]), bag(players[2])
    count = first.get(LOTUS, 0)
    return (count >= 2 and item_ready(s, 1, LOTUS, count) and item_ready(s, 2, MILITIA, 1)
            and first.get(_WATER, 0) > 0 and second.get(_WU_BOOK, 0) > 0)


def _reinforcements(c, m):
    return [m[k] for k in range(29, 36) if c.get(k, {}).get("hp") and c[k].get("role") in (48, 58, 59)
            and positioned(m.get(k, {}))]


class _IcePincer(_Crossing):
    """Keep the elephant by the right edge. Use supplies only against confirmed rear threats."""

    def __init__(self, f):
        super().__init__()
        self.arrival, self.last = f, f-1
        self.opening, self.rear = {}, {}
        self.water = self.finisher = None

    def _open(self, f, s, c, m):
        if f-self.arrival > 185 or not _pincer_ready(s, c, m):
            self.done = True
            return
        self.last = f
        crowd = _reinforcements(c, m)
        if len(crowd) < 3 or not any(0 < m[37]["world_x"]-b["world_x"] < 300 for b in crowd):
            return "背后追兵尚远，保持右侧站位", (0, 0)
        self.start = f
        players = s["players"]
        self.opening = {i: _Seal(f, code, bag(players[i])[code], once=True)
                        for i, code in ((1, LOTUS), (2, MILITIA))}
        return "追兵进入射程，普通孔明铁莲花配合血赵云民兵策", tuple(
            wheel.poll(f, s, i, players[i], m[35+i]) for i, wheel in self.opening.items())

    @staticmethod
    def _failed(wheel, f, s, i, m):
        if wheel.done:
            return False
        if wheel.sent is None:
            return True
        p = (s.get("players") or {}).get(i, {})
        wheel.poll(f, s, i, p, m[35+i])
        if not wheel.done:
            return False
        stock = bag(p)
        return stock is None or stock.get(wheel.code, 0) != wheel.count-1

    def _pressure(self, f, s, c, m, keys):
        order = super().poll(f, s, c, m, keys)
        if (not order or c[28]["hp"] > 560 or s.get("pause_combat")
                or set(s.get("players") or {}) != {1, 2}):
            return order
        pair = list(order[1])
        crowd = _reinforcements(c, m)
        label = order[0]
        for i, code, reach, item in ((1, LOTUS, 145, "铁莲花"), (2, _WU_BOOK, 180, "吴子兵法")):
            p, body = s["players"][i], m[35+i]
            count = (bag(p) or {}).get(code)
            if (i in self.rear or not count or not self.opening[i].done
                    or body["mode"] != 2 or body["vertical_offset"]
                    or p.get("gauge_full") != 0 or not item_ready(s, i, code, count)
                    or i in self.moves and self.moves[i][0] < f or len(crowd) < 2
                    or not any(0 < body["world_x"]-b["world_x"] < reach
                               and abs(body["world_y"]-b["world_y"]) <= 35 for b in crowd)):
                continue
            self.rear[i] = _Seal(f, code, count, once=True)
            pair[i-1] = self.rear[i].poll(f, s, i, p, body)
            self.moves.pop(i, None)
            label = f"后排逼近，{i}P 使用{item}"
        return label, tuple(pair)

    def _sweep(self, f, s, c, m):
        # Hold the upper lane only while the elephant charges past to the left.
        if f-self.water.start > 2100:
            self.done = True
            return
        self.last = f
        players = s.get("players") or {}
        one, two = players.get(1, {}), players.get(2, {})
        if (self.finisher is None and c[28]["role"] == 45 and c[28]["hp"] <= 88
                and m[28]["mode"] == 8 and m[28]["world_x"] > m[37]["world_x"]
                and m[37]["mode"] == 2 and not m[37]["vertical_offset"] and two.get("panel_closed")
                and not s.get("pause_combat") and 2 not in self.moves
                and any(0 < m[37]["world_x"]-b["world_x"] < 155
                        and abs(m[37]["world_y"]-b["world_y"]) < 30 for b in _reinforcements(c, m))):
            count = (bag(two) or {}).get(LOTUS)
            if count:
                self.finisher = _Seal(f, LOTUS, count, once=True)
        label = "下象后跟随落点，双人继续追击孟优"
        if not self.water.done:
            first = self.water.poll(f, s, 1, one, m[36])
            label = "战象向左冲过后，普通孔明出水兵策"
        else:
            first = self._pad(f, 1, s, c, m, one)
        if f-self.water.start < 84 and c[28]["role"] == 42:
            second = UP if m[37]["world_y"] > 183 else 0
        elif self.finisher is not None and not self.finisher.done:
            second = self.finisher.poll(f, s, 2, two, m[37])
            label = "步战孟优被击退，血赵云向追兵投铁莲花"
        else:
            second = self._pad(f, 2, s, c, m, two)
        return label, (first, second)

    def poll(self, f, s, c, m, keys, *, busy=False):
        if self.done:
            return
        if (busy or any(k & D for k in keys) or f != self.last+1
                or c.get(36, {}).get("role") != 5 or not (_present(s, c, m)
                or self.water is not None and _foot_here(s, c, m))):
            self.done = True
            return
        if self.start is None:
            return self._open(f, s, c, m)
        if self.water is not None:
            return self._sweep(f, s, c, m)
        if any(self._failed(wheel, f, s, seat, m)
               for group in (self.opening, self.rear) for seat, wheel in group.items()):
            self.done = True
            return
        if (len(self.rear) == 2 and all(w.done for w in self.rear.values()) and set(s.get("players") or {}) == {1, 2}
                and c[28]["hp"] <= 230 and m[28]["mode"] == 3 and not s.get("pause_combat")
                and 10 <= m[37]["world_x"]-m[28]["world_x"] <= 95
                and not self.moves and all(m[k]["mode"] == 2 and not m[k]["vertical_offset"]
                                          and s["players"][k-35].get("panel_closed") for k in (36, 37))):
            count = (bag(s["players"][1]) or {}).get(_WATER)
            if count:
                self.water = _Seal(f, _WATER, count, once=True)
                self.release.clear()
                return self._sweep(f, s, c, m)
        return self._pressure(f, s, c, m, keys)


_MANUAL = "0x0228"


class _SwordEscort(_Crossing):
    """Move across the charge, then cover the upper lane before opening either wheel."""
    guard = None

    def __init__(self, f):
        super().__init__()
        self.start, self.last = f, f-1
        self.turn = self.wave = self.manual = None
        self.spent = 0

    @staticmethod
    def accepts(s, c, m):
        if (not _present(s, c, m) or c[28]["hp"] != 704 or m[28]["mode"] != 1
                or not _armour(s, c, "0x026D", "0x026B", sword_lives=2)
                or s.get("position_suspended") or s.get("pause_combat")
                or not 0 < m[37]["world_x"]-m[36]["world_x"] <= 120):
            return False
        for i, p in s["players"].items():
            stock, body = bag(p), m[35+i]
            if (p.get("gauge_full") != 0 or p.get("open_panel") or not p.get("panel_closed")
                    or not stock or stock.get(XIAHOU_SEAL) or stock.get(CAO_REN_SEAL)
                    or body["mode"] != 2 or body["vertical_offset"]
                    or not 145 <= m[28]["world_x"]-body["world_x"] <= 280
                    or abs(m[28]["world_y"]-body["world_y"]) > 34):
                return False
        one, two = (bag(s["players"][i]) for i in (1, 2))
        return (one.get(_MANUAL, 0) > 0 and one.get(GOLD, 0) > 0 and item_ready(s, 1, GOLD, one[GOLD])
                and two.get(MILITIA, 0) >= 2)

    def _guard(self, f, s, c, m):
        """Block a close thrust while the sword finishes the dismounted rider."""
        body, p = m[37], s["players"][2]
        if (s.get("pause_combat") or p.get("open_panel") or not p.get("panel_closed")
                or body["vertical_offset"] or c[28]["hp"] > 36):
            return False
        if self.guard is None and body["mode"] == 2:
            if any(c.get(j, {}).get("role") == 48 and c[j].get("hp")
                   and positioned(m.get(j, {})) and m[j]["mode"] == 3
                   and 0 < body["world_x"]-m[j]["world_x"] < 45
                   and abs(body["world_y"]-m[j]["world_y"]) <= 15 for j in range(29, 36)):
                self.guard = f
        return self.guard is not None and f-self.guard < 14

    def _rider(self, f, s, c, m):
        a, b, foe = m[36], m[37], m[28]
        one, two = (bag(s["players"][i]) or {} for i in (1, 2))
        if self.turn is None:
            if (foe["mode"] == 3 and a["mode"] == 2 and not a["vertical_offset"]
                    and foe["world_y"]-a["world_y"] >= 45 and b["world_y"] <= 195
                    and one.get(GOLD) and item_ready(s, 1, GOLD, one[GOLD])
                    and any(c.get(j, {}).get("role") == 59 and 0 < (c[j].get("hp") or 0) <= 12
                            and positioned(m.get(j, {})) and m[j]["mode"] == 2
                            and 0 < a["world_x"]-m[j]["world_x"] <= 210
                            and abs(a["world_y"]-m[j]["world_y"]) <= 14 for j in range(29, 36))):
                self.turn = f, one[GOLD]
            return
        stock = two.get(MILITIA)
        if (not stock or foe["mode"] != 2 or b["mode"] != 2 or b["vertical_offset"]
                or foe["world_y"]-b["world_y"] < 36 or s.get("pause_combat")
                or not s["players"][2].get("panel_closed")):
            return
        dx = foe["world_x"]-b["world_x"]
        # First flank when both are clear of the elephant. Save the second
        # for the next charge ending to our left under pressure from behind.
        if self.wave is None:
            if (one.get(GOLD, 0) == self.turn[1]-1 and 18 <= dx <= 60
                    and a["world_x"] > foe["world_x"] and b["world_y"] >= 185):
                self.wave = _Seal(f, MILITIA, stock, once=True)
                self.spent = 1
        elif (self.spent == 1 and self.wave.done and stock == self.wave.count-1 and -90 <= dx <= -20
              and a["world_x"] > b["world_x"] and max(a["world_y"], b["world_y"]) <= 180
              and any(0 < h["world_x"]-a["world_x"] < 140
                      and abs(h["world_y"]-a["world_y"]) <= 30 for h in _reinforcements(c, m))
              and item_ready(s, 2, MILITIA, stock)):
            self.wave = _Seal(f, MILITIA, stock, once=True)
            self.spent = 2

    def poll(self, f, s, c, m, keys, *, busy=False):
        if self.done:
            return
        if (busy or any(k & D for k in keys) or f != self.last+1 or f-self.start > 6200
                or set(s.get("players") or {}) != {1, 2} or c.get(36, {}).get("role") != 5
                or not (_present(s, c, m) or _foot_here(s, c, m))):
            self.done = True
            return
        self.last = f
        riding = c[28]["role"] == 42
        if riding:
            self._rider(f, s, c, m)
        elif self.manual is None and _reinforcements(c, m):
            count = (bag(s["players"][1]) or {}).get(_MANUAL)
            if count:
                self.manual = _Seal(f, _MANUAL, count, once=True)
        label = "错开战象的冲锋路线，向背后追击" if riding else "双人追击步战孟优"
        pair = []
        for i in (1, 2):
            p, body, foe = s["players"][i], m[35+i], m[28]
            wheel = self.manual if i == 1 else self.wave
            if wheel is not None and not wheel.done:
                label = "孟优下象，普通孔明用道家密本清后排" if i == 1 else "战象停步，血赵云用民兵策"
                key = wheel.poll(f, s, i, p, body)
            elif i == 2 and not riding and self._guard(f, s, c, m):
                label = "血赵云面向左侧近兵格挡，普通孔明继续追击孟优"
                key = LEFT | C
            elif i == 1 and self.turn and f-self.turn[0] <= 3:
                label = "普通孔明回身向追兵投金珠"
                key = LEFT if f-self.turn[0] < 3 else (
                    D if body["mode"] == 2 and item_ready(s, 1, GOLD, self.turn[1]) else 0)
            elif riding and foe["mode"] == 3 and abs(foe["world_x"]-body["world_x"]) < 265:
                key = UP if foe["world_y"] >= 205 else DOWN
                if abs(foe["world_y"]-body["world_y"]) >= 46:
                    key = 0
            else:
                key = self._pad(f, i, s, c, m, p)
            pair.append(key)
        return label, tuple(pair)


class MountainEscort(_Crossing):
    pincer = sword = None

    def __init__(self):
        super().__init__()
        self.covering = self.wheel = None
        self.called = self.cleared = self.paid = False

    def poll(self, f, s, c, m, keys, *, busy=False):
        if self.done:
            return
        if (self.pincer is None and self.start is None and not busy and not any(k & D for k in keys)
                and _pincer_ready(s, c, m)):
            self.pincer = _IcePincer(f)
        if self.pincer is not None:
            return self.pincer.poll(f, s, c, m, keys, busy=busy)
        if (self.sword is None and self.start is None and not busy and not any(k & D for k in keys)
                and _SwordEscort.accepts(s, c, m)):
            self.sword = _SwordEscort(f)
        if self.sword is not None:
            return self.sword.poll(f, s, c, m, keys, busy=busy)
        if self.covering is None:
            if (self.start is None or not self.turned or self.step_until is None or self.moves
                    or not _present(s, c, m) or not _rearguard_window(s, c, m)):
                return super().poll(f, s, c, m, keys, busy=busy)
            self.covering = f
        if (busy or any(k & D for k in keys) or self.last != f - 1 or f - self.covering > 2100 or c.get(36, {}).get("role") != 5
                or not (_present(s, c, m) or _foot_here(s, c, m))):
            self.done = True
            return
        self.last = f
        players = s.get("players") or {}
        pair = tuple(self._cover(f, i, s, c, m, players.get(i) or {}) for i in (1, 2))
        if self.wheel and not self.wheel.done:
            return "趁步战孟优被挑飞，血赵云用民兵策牵制追兵", pair
        if self.moves.get(1, (0, 0, ""))[2] == "rear":
            return "孟优即将下象或已被打远，孔明回身挡住追兵", pair
        return "下象后观察孟优落点，孔明迎风掸尘配合血赵云大鹏展翅", pair

    def _cover(self, f, i, s, c, m, p):
        body, boss = m[35 + i], m[28]
        if i == 1 and f == self.covering:
            return self._cast(f, 1, LEFT, "rear")
        if (c[28]["role"] == 45 and c[28]["hp"] <= 120 and boss["mode"] == 8
                and boss["vertical_offset"] < -32 and 128 < boss["world_x"] - body["world_x"] < 310
                and body["mode"] == 2 and not body["vertical_offset"] and i not in self.moves
                and not s.get("pause_combat") and not p.get("open_panel") and p.get("panel_closed")):
            if i == 2 and not self.called:
                self.called = True
                count = (bag(p) or {}).get(MILITIA)
                if count and any(c.get(k, {}).get("hp") and c[k].get("role") in (48, 58, 59)
                                 for k in range(29, 36)):
                    self.wheel = _Seal(f, MILITIA, count, once=True)
            if i == 1 and not self.cleared and self.paid:
                if any(c.get(k, {}).get("hp") and c[k].get("role") in (48, 58, 59)
                       and positioned(m.get(k, {})) and 0 < body["world_x"] - m[k]["world_x"] <= 172
                       and abs(body["world_y"] - m[k]["world_y"]) <= 28 for k in range(29, 36)):
                    self.cleared = True
                    return self._cast(f, 1, LEFT, "rear")
        if i == 2 and self.wheel and not self.wheel.done:
            if self.wheel.sent is None and (body["mode"] != 2 or body["vertical_offset"]
                    or c[28].get("role") != 45 or not c[28].get("hp")
                    or not any(c.get(k, {}).get("hp") and c[k].get("role") in (48, 58, 59)
                               for k in range(29, 36))):
                self.wheel.done = True
                return C if p.get("open_panel") == "items" else 0
            key = self.wheel.poll(f, s, i, p, body)
            if self.wheel.done:
                inv = bag(p)
                self.paid = inv is not None and inv.get(MILITIA, 0) == self.wheel.count - 1
            return key
        return super()._pad(f, i, s, c, m, p)
