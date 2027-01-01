"""Mountain entrance. Break the upper palisade and keep the spear off the burning lane."""
if __package__:
    from .kov2_state import item_ready
    from .live_chifeng_pass import ReservePass, SpearGate, SwordGate, spear_armour, sword_armour
    from .live_duo_armor import worn
    from .live_huarong import _Seal
    from .live_moves import motion_key
    from .live_throw import GOLD, LOTUS, bag, positioned, standing
    from .reactions import face_left
    from .pgm import A, D, DOWN, LEFT, RIGHT, UP
else:
    from kov2_state import item_ready
    from live_chifeng_pass import ReservePass, SpearGate, SwordGate, spear_armour, sword_armour
    from live_duo_armor import worn
    from live_huarong import _Seal
    from live_moves import motion_key
    from live_throw import GOLD, LOTUS, bag, positioned, standing
    from reactions import face_left
    from pgm import A, D, DOWN, LEFT, RIGHT, UP

_MILITIA = "0x0218"


def _palisades(s):
    camera = s.get("camera") or {}
    if not all(type(camera.get(n)) is int for n in ("x", "y")):
        return ()
    return sorted((x + 64 + camera["x"], y + 74 + camera["y"])
                  for x, y, w, h, pal, _, shape in s.get("sprites") or ()
                  if (w, h, pal, shape) == (128, 86, 8, 0x78BF9C))


def _pair(s, c, m):
    players = s.get("players") or {}
    if (s.get("chapter") != 6 or s.get("chapter_signal") != 6 or s.get("phase_byte") != 0
            or s.get("section_signal") != 0 or s.get("boss") or s.get("second_boss")
            or s.get("prompt") or s.get("transition") or s.get("position_suspended")
            or set(players) != {1, 2} or any(c.get(k, {}).get("hp") for k in (38, 39))):
        return False
    # Sun Quan's food may have put the fan above the old low-health cutoff.
    limit_one = 60 if worn(players[2]) == "0x026D" else 32
    for i, role, weapon, limit in ((1, 5, "0x024C", limit_one), (2, 13, "0x0243", 48)):
        body, unit, p = m.get(35 + i, {}), c.get(35 + i, {}), players[i]
        if (not positioned(body) or body["mode"] in (8, 9, 10, 11, 12)
                or unit.get("role") != role or unit.get("form") != role
                or not 0 < (unit.get("hp") or 0) <= limit or p.get("lives_with_current") != 1
                or p.get("weapon_id_hint") != weapon or p.get("open_panel") or not p.get("panel_closed")):
            return False
    return True


def _flank(s, c, m, foes):
    """The left lancer wraps through 65535. Wait until all three are on screen."""
    cam = (s.get("camera") or {}).get("x")
    if type(cam) is not int or len(foes) != 3:
        return False
    spear = m[37]
    if spear["mode"] != 2 or spear["vertical_offset"]:
        return False
    x = spear["world_x"]
    incoming = []
    for k in foes:
        unit, body = c[k], m.get(k, {})
        if (unit.get("role") != 53 or unit.get("form") != 53 or not positioned(body)
                or body["mode"] not in (1, 2) or body["vertical_offset"]
                or not cam <= body["world_x"] <= cam + 448
                or abs(body["world_y"] - spear["world_y"]) > 52):
            return False
        incoming.append(body["world_x"] - x)
    return min(incoming) < -64 and max(incoming) >= -28 and min(map(abs, incoming)) <= 210


class _EarlyLancers:
    """Use the first wave of three lancers to cover the approach to an intact gate."""

    def __init__(self):
        self.start = self.last = self.clear = None
        self.scroll = None
        self.done = self.used = False

    def _finish(self):
        self.done = True

    def poll(self, f, s, c, m, keys, *, busy=False):
        if self.done:
            return
        foes = [k for k in range(28, 36) if c.get(k, {}).get("hp") and c[k].get("role") != 56]
        gates = _palisades(s)
        players = s.get("players") or {}
        if self.start is None:
            if (busy or s.get("pause_combat") or len(gates) != 2 or not 1 <= len(foes) <= 3
                    or not _pair(s, c, m) or any(key & D for key in keys)
                    or any(c[k].get("role") != 53 or c[k].get("form") != 53
                           or m.get(k, {}).get("mode") != 1 for k in foes)):
                return
            (u, v), (a, b) = gates
            fan, spear = m[36], m[37]
            # In the usual close approach the upper barricade is already being hit.
            if (not 20 <= a - u <= 84 or not 30 <= b - v <= 55
                    or not 85 < u - fan["world_x"] < 170 or not 0 <= v - fan["world_y"] <= 25
                    or not 100 <= fan["world_x"] - spear["world_x"] <= 225
                    or any(r["mode"] != 2 or r["vertical_offset"] for r in (fan, spear))
                    or not (bag(players[2]) or {}).get(_MILITIA)):
                return
            self.start, self.upper = f, (u, v)
        if (busy or s.get("chapter") != 6 or s.get("chapter_signal") != 6 or s.get("phase_byte") != 0
                or s.get("section_signal") != 0 or any(s.get(k) for k in
                    ("prompt", "transition", "boss", "second_boss", "position_suspended"))
                or set(players) != {1, 2} or any(c.get(k, {}).get("hp") for k in (38, 39))
                or self.last is not None and f != self.last + 1 or f - self.start > 750
                or any(not c.get(k, {}).get("hp") or c[k].get("role") != r or c[k].get("form") != r
                       or not positioned(m.get(k, {})) or m[k]["mode"] not in (2, 3, 6)
                       for k, r in ((36, 5), (37, 13)))):
            return self._finish()
        self.last = f
        fan, spear = m[36], m[37]
        x, y = fan["world_x"], fan["world_y"]
        rear, lane = spear["world_x"], spear["world_y"]
        u, v = self.upper
        one, two = keys
        if self.clear is None and foes:
            if (any(c[k].get("role") != 53 or c[k].get("form") != 53 for k in foes) or len(foes) > 3
                    or not any(abs(v - gy) <= 4 for _, gy in gates)):
                return self._finish()
            age = f - self.start
            p = players.get(2) or {}
            # Wait for both flanks to spawn. On the first frame the incoming
            # left lancer may still be off screen with a wrapped world X.
            if not self.scroll and len(foes) == 3 and spear["mode"] == 2 and not spear["vertical_offset"]:
                count = (bag(p) or {}).get(_MILITIA)
                if count:
                    self.scroll = _Seal(f, _MILITIA, count, once=True)
            if self.scroll and not self.scroll.done:
                two = self.scroll.poll(f, s, 2, p, spear)
                if self.scroll.done:
                    stock = bag(p)
                    if not stock or stock.get(_MILITIA, 0) != self.scroll.count - 1:
                        return self._finish()
                    self.used = True
            elif age < 80 and spear["mode"] == 2:
                two = UP if lane > v - 20 else 0
            if age < 65 and 0 < u - x <= 170:
                one = motion_key("236A", RIGHT, age % 35) or 0
            return "长枪兵提前到达，孔明迎风掸尘掩护血赵云使用民兵策", (one, two)
        if not self.used or s.get("pause_combat") or any(p.get("open_panel") for p in players.values()):
            return self._finish()
        if self.clear is None:
            self.clear = f
        elapsed = f - self.clear
        if not foes and elapsed <= 245 and any(abs(v - gy) <= 4 for _, gy in gates):
            if fan["mode"] == 2 and not fan["vertical_offset"] and x < u - 93:
                one = RIGHT | (UP if y > v - 10 else 0)
            elif not fan["vertical_offset"]:
                one = motion_key("236A", RIGHT, elapsed % 35) or 0
            two = (UP if lane > v - 24 else 0) | (RIGHT if rear < u - 100 or x > u - 50 else 0)
            return "长枪兵已退，靠上拆栅", (one, two)
        # The level can preload a stationary unit beyond the opening. Its
        # first movement ends the short advance even if we are still close.
        if (any(abs(v - gy) <= 4 for _, gy in gates) or elapsed >= 328 or min(x, rear) > u + 115
                or any(c[k].get("role") != 50 or m.get(k, {}).get("mode") != 0 for k in foes)):
            return self._finish()
        return "离开上栅爆点，先过门再捡物", tuple(RIGHT | (UP if sy > v - 12 else 0) for sy in (y, lane))


class _FanAdvance:
    """Prepare the militia before the wheel costs time in the pincer."""

    intercept = strike = clear = lotus = None

    def __init__(self):
        self.scroll = self.last = self.at_gate = self.upper = None
        self.used = self.done = False

    def _stop(self):
        self.done = True

    def _intercept(self, f, s, c, m, keys, foes):
        """The incoming archer can leap over the fan before the two swords land."""
        fan, spear = m[36], m[37]
        if (s.get("pause_combat") or (s.get("camera") or {}).get("x") != 0
                or not all(p.get("panel_closed") for p in s["players"].values())):
            return
        if self.intercept is None:
            if (len(foes) != 3 or any(b["mode"] != 2 or b["vertical_offset"] for b in (fan, spear))
                    or any(not positioned(m.get(k, {})) or m[k]["mode"] != 1
                           or c[k].get("form") != c[k].get("role") for k in foes)):
                return
            swords = [m[k] for k in foes if c[k]["role"] == 58]
            archers = [m[k] for k in foes if c[k]["role"] == 60]
            x, y = fan["world_x"], fan["world_y"]
            if (len(swords) != 2 or len(archers) != 1 or not 0 < spear["world_x"]-x < 62
                    or not min(b["world_x"] for b in swords) < x < max(b["world_x"] for b in swords)
                    or not all(b["world_y"] < y-35 for b in swords)):
                return
            foe = archers[0]
            if (not 48 <= x-foe["world_x"] <= 72 or not 14 <= foe["world_y"]-y <= 36
                    or foe["vertical_offset"] > -65):
                return
            self.intercept = f
        elif self.strike != f-1:
            return
        key = motion_key("236A", LEFT, f-self.intercept)
        if key is not None:
            self.strike = f
            return "弓兵腾空靠近，普通孔明向左迎风掸尘", (key, keys[1])

    def poll(self, f, s, c, m, keys, *, busy=False):
        if self.done:
            return
        a, b = m.get(36, {}), m.get(37, {})
        players = s.get("players") or {}
        one, two = players.get(1, {}), players.get(2, {})
        if (busy or s.get("chapter") != 6 or s.get("chapter_signal") != 6
                or s.get("phase_byte") != 0 or s.get("section_signal") not in (0, 7, 9)
                or set(players) != {1, 2} or any(c.get(k, {}).get("hp") for k in (38, 39))
                or any(s.get(k) for k in ("boss", "second_boss", "transition", "prompt", "position_suspended"))
                or one.get("open_panel") or two.get("open_panel") not in (None, "items")
                or one.get("weapon_id_hint") != "0x024D" or two.get("weapon_id_hint") != "0x0243"
                or any(key & D for key in keys) or any(
                    not positioned(m.get(k, {})) or m[k]["mode"] in (8, 9, 10, 11, 12)
                    or not c.get(k, {}).get("hp") or c[k].get("role") != r or c[k].get("form") != r
                    or players[k-35].get("lives_with_current") not in ((1, 2) if k == 36 else (1,))
                    for k, r in ((36, 5), (37, 13)))):
            if self.scroll:
                self._stop()
            return
        foes = [k for k in range(28, 36) if c.get(k, {}).get("hp") and c[k].get("role") != 56]
        # The previous section signal can linger until the first wave lands.
        if self.intercept is None or self.strike == f-1:
            answer = self._intercept(f, s, c, m, keys, foes)
            if answer:
                return answer
        # With no meter, cover the gap left by the fan's dash. Never open a
        # wheel as the archer lands or press D for a different stack.
        if (self.intercept is not None and self.lotus is None and 9 <= f-self.intercept < 35
                and b["mode"] == 2 and not b["vertical_offset"] and two.get("gauge_full") == 0
                and not keys[1] and len(foes) == 3 and two.get("hud_item_id") == LOTUS):
            stock = (bag(two) or {}).get(LOTUS)
            if (stock and item_ready(s, 2, LOTUS, stock)
                    and any(c[j].get("role") == c[j].get("form") == 60 and positioned(m.get(j, {}))
                            and m[j]["mode"] == 1 and -44 <= m[j]["vertical_offset"] <= -8
                            and 0 < b["world_x"]-m[j]["world_x"] <= 45
                            and abs(m[j]["world_y"]-b["world_y"]) <= 34 for j in foes)):
                self.lotus = f
                return "弓兵即将落地，血赵云投铁莲花", (keys[0], D)
        if s.get("section_signal") != 0:
            return
        x, y = a["world_x"], a["world_y"]
        cam = (s.get("camera") or {}).get("x")
        close = (self.intercept is not None and 0 < f-self.intercept < 660
                 and type(cam) is int and 0 <= cam <= 128 and not foes
                 and 258 < x < 450 and 248 < b["world_x"] < 490)
        waiting = None
        if close:
            if self.clear is None:
                self.clear = f
            if 0 <= f-self.clear < 165:
                # Don't chase a score drop into the fire arrows. Cover the
                # wheel from the upper lane, then advance the spear alongside.
                first, second = keys
                if a["mode"] == 2:
                    first = (UP if y > 174 else 0) | (RIGHT if x < 387 else 0)
                if b["mode"] == 2:
                    second = (UP if b["world_y"] > 182 else 0) | (RIGHT if b["world_x"] < 435 else 0)
                keys = first, second
                waiting = "先避开火箭，再迎三路长枪兵", keys
        if self.scroll is None:
            count = (bag(two) or {}).get(_MILITIA, 0)
            # Use the gap after the opening wave to select only. Keep one
            # militia for the elephant fight and leave the book untouched.
            ahead = (cam == 0 and 140 < b["world_x"]-x <= 225 and b["world_x"] >= 158
                     and c[36]["hp"] <= 32)
            if (foes or not (ahead or waiting) or count < 2
                    or not all(p.get("panel_closed") for p in (one, two))
                    or any(t["mode"] != 2 or t["vertical_offset"] for t in (a, b))
                    or s.get("pause_combat")):
                return waiting if count >= 2 and not s.get("pause_combat") else None
            self.scroll = _Seal(f, _MILITIA, count, once=True)
        elif f != self.last+1 or f-self.scroll.start > 700:
            return self._stop()
        self.last = f
        if not self.used:
            if self.scroll.sent is None:
                armed = two.get("hud_item_id") == _MILITIA and two.get("panel_closed")
                if armed:
                    # A wrapped X near 65535 is a unit outside the left edge.
                    if len(foes) != 3 or any(c[j].get("role") != 53 or c[j].get("form") != 53
                            or not positioned(m.get(j, {})) or m[j]["world_x"] > 720 for j in foes):
                        return waiting
                elif foes:
                    return self._stop()
            second = self.scroll.poll(f, s, 2, two, b)
            if self.scroll.done:
                stock = bag(two)
                self.used = bool(self.scroll.sent is not None and stock
                                 and stock.get(_MILITIA, 0) == self.scroll.count - 1)
                if not self.used:
                    self._stop()
            label = "三路长枪兵到齐，血赵云出民兵策" if self.scroll.sent is not None else "趁空档选民兵策，暂不使用"
            return label, (keys[0], second)
        if s.get("pause_combat") or two.get("open_panel"):
            return self._stop()
        gates = _palisades(s)
        if self.at_gate is None:
            if (foes or len(gates) != 2 or not 50 <= gates[0][0]-x <= 119
                    or abs(y-gates[0][1]) > 18 or abs(b["world_x"]-x) > 65):
                return
            self.at_gate, self.upper = f, gates[0]
        u, v = self.upper
        age = f-self.at_gate
        if (age >= 215 or any(c[k].get("role") != 50 for k in foes)
                or any(positioned(m.get(k, {})) and abs(m[k]["world_x"]-x) < 128 for k in foes)):
            return self._stop()
        if gates:
            return "天罡劈水扇迎风掸尘和大鹏展翅拆栅", (
                motion_key("236A", RIGHT, age % 33) or 0, motion_key("28A", RIGHT, age % 39) or 0)
        return "栅栏已破，双人离开地火", tuple(RIGHT | (UP if h["world_y"] > v-17 else 0) for h in (a, b))


class _SwordPass:
    """Retreat out of the burning gap, then intercept the whole spear formation."""

    def __init__(self):
        self.scroll = self.flower = self.last = self.upper = None
        self.cleared = self.done = False

    def poll(self, f, s, c, m, keys, busy):
        p = s.get("players") or {}
        if (self.done or busy or s.get("chapter") != 6 or s.get("chapter_signal") != 6
                or s.get("phase_byte") != 0 or s.get("section_signal") != 0
                or set(p) != {1, 2} or any(c.get(k, {}).get("hp") for k in (38, 39))
                or any(s.get(k) for k in ("pause_combat", "prompt", "boss", "second_boss",
                                          "transition", "position_suspended"))
                or any(key & D for key in keys)
                or any(c.get(i, {}).get("role") != role or c[i].get("form") != role
                       or not c[i].get("hp") or not positioned(m.get(i, {}))
                       or m[i]["mode"] not in (2, 3, 6) or p[i-35].get("open_panel")
                       or not p[i-35].get("panel_closed") or p[i-35].get("weapon_id_hint") != weapon
                       for i, role, weapon in ((36, 5, "0x0262"), (37, 13, "0x0243")))):
            return
        if self.last is not None and f != self.last + 1:
            if self.flower is not None:
                self.done = True
                return
            self.cleared = True
        self.last = f
        foes = [k for k in range(28, 36) if c.get(k, {}).get("hp") and c[k].get("role") != 56]
        a, b = m[36], m[37]
        if self.scroll is None:
            gates = _palisades(s)
            if (len(gates) != 2 or len(foes) != 3 or any(
                    c[k].get("role") != 53 or c[k].get("form") != 53 or not positioned(m.get(k, {}))
                    or m[k]["mode"] != 1 for k in foes)
                    or not item_ready(s, 1, "0x0223", 1) or not item_ready(s, 2, LOTUS)
                    or any(p[i].get("gauge_full") != 0 or p[i].get("lives_with_current") != 1
                           for i in (1, 2))
                    or any(body["mode"] != 2 or body["vertical_offset"]
                           or not 20 < gates[0][0] - body["world_x"] <= 95
                           or abs(body["world_y"] - gates[0][1]) > 30 for body in (a, b))
                    or sum(0 < m[k]["world_x"] - gates[0][0] < 85 for k in foes) != 2):
                return
            self.cleared = False
            self.upper, self.scroll = gates[0], f
        age = f - self.scroll
        if not self.cleared:
            if (age > 125 or not foes or any(c[k].get("role") != 53 for k in foes)
                    or age > 24 and (bag(p[1]) or {}).get("0x0223")):
                self.cleared = True
            else:
                x, y = self.upper
                pads = []
                for idx, body in enumerate((a, b)):
                    if not age and idx == 0:
                        pads.append(D)
                        continue
                    step = ((LEFT if body["world_x"] > x - (113, 88)[idx] else 0)
                            | (UP if body["world_y"] > y else 0))
                    pads.append(step if step or age < 80 else keys[idx])
                return "普通孔明用水兵策，双人退离上栅落火", tuple(pads)
        if self.flower is None:
            if (len(foes) != 6 or c.get(28, {}).get("role") != 47
                    or not item_ready(s, 2, LOTUS) or not positioned(m.get(28, {}))
                    or any(body["mode"] != 2 or body["vertical_offset"] for body in (a, b))
                    or not 24 <= b["world_x"] - a["world_x"] <= 80
                    or not 105 <= m[28]["world_x"] - a["world_x"] <= 165
                    or any(c[k].get("role") != (47 if k == 28 else 48)
                           or c[k].get("role") != c[k].get("form") or not positioned(m.get(k, {}))
                           or m[k]["mode"] != 1 or abs(m[k]["world_y"] - b["world_y"]) > 30
                           for k in foes)):
                return
            self.flower = f
            return "血赵云向长枪队投铁莲花，普通孔明停步避让", (0, D)
        if f - self.flower < 22 and foes and all(c[k].get("role") in (47, 48) for k in foes):
            return "铁莲花已投，普通孔明留在后排", (0, keys[1])
        self.done = True


class RematchPass:
    """Use a ready bead on dry ground as the spear pins the upper gate."""
    intercept = captain = None
    paid = volley_paid = False

    def poll(self, f, s, c, m, keys, busy):
        if (s.get("section_signal") != 0 or s.get("position_suspended")
                or s.get("boss") or s.get("second_boss")):
            return
        a, b = m.get(36, {}), m.get(37, {})
        p, q = s["players"][1], s["players"][2]
        if self.captain is not None:
            age = f-self.captain
            if age <= 30 and (bag(p) or {}).get(GOLD, 0) == self.stock-1:
                self.volley_paid = True
            if (0 < age < 10 and self.last == f-1 and not p.get("open_panel") and not q.get("open_panel")
                    and c.get(28, {}).get("role") == 47 and c[28].get("hp")
                    and b.get("mode") in (2, 6)):
                self.last = f
                return "孔明投金珠挡队长，血赵云用长枪阵截后队", (0, motion_key("82B", RIGHT, age) or 0)
            return
        if self.intercept is not None:
            age = f - self.intercept
            if age <= 30 and (bag(p) or {}).get(GOLD, 0) == self.count-1:
                self.paid = True
            if (0 < age < 12 and f == self.last+1 and not p.get("open_panel") and not q.get("open_panel")
                    and a.get("mode") in (2, 6) and b.get("mode") in (2, 6)):
                self.last = f
                return ("核对金珠扣件，血赵云大鹏展翅守上栅" if not self.paid else
                        "金珠已扣，血赵云等大鹏展翅收招"), (0, motion_key("28A", RIGHT, age) or 0)
            lead = m.get(28, {})
            if (self.paid and not busy and not s.get("pause_combat") and not any(k & D for k in keys)
                    and c.get(28, {}).get("role") == 47 and c[28].get("hp") and positioned(lead)
                    and lead["mode"] == 1 and not lead["vertical_offset"]
                    and standing(p, a) and standing(q, b) and face_left(s, p) is False
                    and (q.get("gauge_full") or 0) >= 2 and item_ready(s, 1, GOLD)
                    and 220 <= lead["world_x"]-a["world_x"] <= 280
                    and abs(a["world_y"]-lead["world_y"]) <= 18
                    and 0 <= a["world_x"]-b["world_x"] <= 62 and abs(b["world_y"]-lead["world_y"]) <= 35):
                self.captain = self.last = f
                self.stock = p["hud_item_count"]
                return "队长现身，孔明投金珠，血赵云起长枪阵", (D, UP)
            return
        if (busy or s.get("pause_combat") or any(k & D for k in keys)
                or not standing(p, a) or not standing(q, b)
                or not (bag(q) or {}).get("0x025C") or not item_ready(s, 1, GOLD)
                or face_left(s, p) is not False or face_left(s, q) is not False
                or (p.get("gauge_full") != 0 or (q.get("gauge_full") or 0) < 1)
                or any(c.get(i, {}).get("hp") and c[i].get("role") != 56 for i in range(28, 36))):
            return
        gates = _palisades(s)
        if len(gates) != 2:
            return
        x, y = gates[0]
        if (72 <= x - a["world_x"] <= 90 and 38 <= x - b["world_x"] <= 64
                and 8 <= y - a["world_y"] <= 24 and 0 <= b["world_y"] - y <= 12):
            self.intercept = self.last = f
            self.count = p["hud_item_count"]
            return "上栅两侧将出枪兵，孔明投金珠，血赵云出大鹏展翅", (D, DOWN)


class MountainGate:
    volley = active_frame = None
    fire_start = fire_last = None
    cover_pick = cover_last = None

    def _fireline(self, f, s, c, m, keys, busy):
        """Let the spear finish the last lancer while the fan avoids the falling fire."""
        team = s.get("players") or {}
        if (busy or not self.ice.used or set(team) != {1, 2} or s.get("chapter") != 6
                or s.get("chapter_signal") != 6 or s.get("phase_byte") != 0 or s.get("section_signal") != 0
                or any(s.get(k) for k in ("boss", "second_boss", "transition", "prompt", "position_suspended"))
                or any(c.get(k, {}).get("hp") for k in (38, 39)) or any(key & D for key in keys)
                or not 0 < (c.get(36, {}).get("hp") or 0) <= 16):
            return
        for j, role, weapon in ((36, 5, "0x024D"), (37, 13, "0x0243")):
            unit, p = c.get(j, {}), team[j-35]
            if (unit.get("role") != role or unit.get("form") != role or not unit.get("hp")
                    or not positioned(m.get(j, {})) or p.get("lives_with_current") != 1
                    or p.get("weapon_id_hint") != weapon or p.get("gauge_full") != 0):
                return
        a, b = m[36], m[37]
        foes = [k for k in range(28, 36) if c.get(k, {}).get("hp") and c[k].get("role") != 56]
        cam = (s.get("camera") or {}).get("x")
        if type(cam) is int and 750 <= cam <= 1152:
            return self._reserve_lotus(f, s, c, m, keys, foes)
        if any(p.get("open_panel") or not p.get("panel_closed") for p in team.values()):
            return
        if (a["mode"] != 2 or a["vertical_offset"] or len(foes) != 1
                or c[foes[0]].get("role") != 53 or not positioned(m.get(foes[0], {}))):
            return
        if self.fire_start is None:
            enemy = m[foes[0]]
            if (b["mode"] != 2 or b["vertical_offset"] or enemy["mode"] != 3
                    or not 140 < b["world_x"] - enemy["world_x"] < 230
                    or abs(b["world_y"] - enemy["world_y"]) > 15
                    or not 0 < a["world_x"] - b["world_x"] < 65 or a["world_y"] < 186
                    or sum((w, h, pal, shape) == (48, 39, 4, 0x5DC167)
                           for _, _, w, h, pal, _, shape in s.get("sprites") or ()) < 3):
                return
            self.fire_start = f
        elif self.fire_last != f - 1 or f - self.fire_start >= 100:
            return
        self.fire_last = f
        return "普通孔明避开地火上移，血赵云拦下长枪兵", (UP if a["world_y"] > 171 else 0, keys[1])

    def _reserve_lotus(self, f, s, c, m, keys, foes):
        """Select in the clear, then wait for the captain and all five spears."""
        a, b = m[36], m[37]
        one, two = s["players"][1], s["players"][2]
        if (a["mode"] != 2 or a["vertical_offset"] or one.get("open_panel") or not one.get("panel_closed")
                or two.get("open_panel") not in (None, "items")):
            return
        if self.cover_pick is None:
            count = (bag(two) or {}).get(LOTUS)
            if (foes or s.get("pause_combat") or not count or not two.get("panel_closed")
                    or b["mode"] != 2 or b["vertical_offset"] or abs(a["world_x"] - b["world_x"]) > 18
                    or not 0 <= b["world_y"] - a["world_y"] <= 30
                    or not 1140 <= a["world_x"] <= 1300):
                return
            self.cover_pick = _Seal(f, LOTUS, count, once=True)
        elif self.cover_last != f - 1 or f - self.cover_pick.start > 240:
            return
        self.cover_last = f
        pick = self.cover_pick
        if pick.sent is not None:
            if not pick.done:
                pick.poll(f, s, 2, two, b)
            if f-pick.sent < 35 and b["world_x"]-a["world_x"] <= 80:
                return "普通孔明退到血赵云身后，错开长枪", (LEFT, keys[1])
            return
        if pick.done or b["mode"] != 2 or b["vertical_offset"]:
            return
        if not two.get("panel_closed") or two.get("hud_item_id") != LOTUS:
            if foes:
                return
            key = pick.poll(f, s, 2, two, b)
            return "空档预选铁莲花，保留民兵策", (0, 0 if key == D else key)
        if (len(foes) == 6 and sum(c[k].get("role") == 47 for k in foes) == 1
                and all(c[k].get("role") == c[k].get("form") and c[k].get("role") in (47, 48)
                        and positioned(m.get(k, {})) and m[k]["mode"] == 1
                        and 75 <= m[k]["world_x"]-b["world_x"] <= 265
                        and abs(m[k]["world_y"]-b["world_y"]) <= 30 for k in foes)
                and item_ready(s, 2, LOTUS, pick.count)):
            # The walk here can outlast the selector's timeout. This second
            # check may use the already selected stack, never reopen a wheel.
            self.cover_pick = _Seal(f, LOTUS, pick.count, once=True)
            if self.cover_pick.poll(f, s, 2, two, b) == D:
                return "领队和五名长枪兵到齐，血赵云投铁莲花", (LEFT, D)

    line_select = line_throw = line_last = None

    def _lotus_line(self, f, s, c, m, keys, busy):
        """Save the spear's last bar. Prepare a lotus between waves and throw only at the full formation."""
        players = s.get("players") or {}
        one, two = players.get(1, {}), players.get(2, {})
        cam = (s.get("camera") or {}).get("x")
        if (busy or type(cam) is not int or cam < 725 or set(players) != {1, 2}
                or s.get("chapter") != 6 or s.get("chapter_signal") != 6
                or s.get("phase_byte") != 0 or s.get("section_signal") != 0
                or any(s.get(k) for k in ("boss", "second_boss", "transition", "prompt", "position_suspended"))
                or any(c.get(k, {}).get("hp") for k in (38, 39)) or any(k & D for k in keys)
                or two.get("open_panel") or one.get("open_panel") not in (None, "items")
                or any(c.get(k, {}).get("role") != role or c[k].get("form") != role or not c[k].get("hp")
                       or not positioned(m.get(k, {})) or m[k]["mode"] in (8, 9, 10, 11, 12)
                       or players[k-35].get("weapon_id_hint") != weapon
                       or players[k-35].get("lives_with_current") != lives
                       for k, role, weapon, lives in ((36, 5, "0x024D", 2), (37, 13, "0x0243", 1)))):
            return
        fan, spear = m[36], m[37]
        if self.line_select is not None and self.line_last != f-1:
            return
        self.line_last = f
        if self.line_throw is not None:
            if self.line_throw.sent is None:
                return
            age = f-self.line_throw.sent
            if age >= 55 or s.get("pause_combat") or one.get("open_panel"):
                return
            if not self.line_throw.done:
                self.line_throw.poll(f, s, 1, one, fan)
            if self.line_throw.done and (bag(one) or {}).get(LOTUS, 0) != self.line_throw.count-1:
                return
            return "血赵云向下错开长枪兵", (0, DOWN)
        foes = [k for k in range(28, 36) if c.get(k, {}).get("hp") and c[k].get("role") != 56]
        if self.line_select is None:
            count = (bag(one) or {}).get(LOTUS)
            if (foes or cam > 900 or (count or 0) < 2 or one.get("gauge_full") != 0 or two.get("gauge_full") != 1
                    or abs(fan["world_x"]-spear["world_x"]) > 55 or s.get("pause_combat")
                    or not 0 <= spear["world_y"]-fan["world_y"] <= 35
                    or not all(p.get("panel_closed") for p in (one, two))
                    or any(b["mode"] != 2 or b["vertical_offset"] for b in (fan, spear))):
                return
            self.line_select = _Seal(f, LOTUS, count, once=True)
        if self.line_select.done or f-self.line_select.start > 250:
            return
        if one.get("hud_item_id") != LOTUS or one.get("open_panel"):
            if not foes:
                return "过栅后普通孔明预选铁莲花", (self.line_select.poll(f, s, 1, one, fan), 0)
            return
        if (len(foes) < 4 or 28 not in foes or c[28].get("role") != 47
                or not item_ready(s, 1, LOTUS, self.line_select.count) or not two.get("panel_closed")
                or any(b["mode"] != 2 or b["vertical_offset"] for b in (fan, spear))
                or any(c[k].get("role") != c[k].get("form") or k != 28 and c[k]["role"] != 48
                       or not positioned(m.get(k, {})) or m[k]["mode"] != 1
                       or abs(m[k]["world_y"]-fan["world_y"]) > 34 for k in foes)
                or not 80 <= m[28]["world_x"]-fan["world_x"] <= 210):
            return
        self.line_throw = _Seal(f, LOTUS, self.line_select.count, once=True)
        return "普通孔明用铁莲花迎击整排长枪兵", (self.line_throw.poll(f, s, 1, one, fan), DOWN)

    def _formation(self, f, s, c, m, keys, busy):
        """Sidestep with the front fan, intercept from the second rank."""
        players = s.get("players") or {}
        a, b = m.get(36, {}), m.get(37, {})
        if (busy or set(players) != {1, 2} or any(c.get(k, {}).get("hp") for k in (38, 39))
                or s.get("chapter") != 6 or s.get("chapter_signal") != 6
                or s.get("phase_byte") != 0 or s.get("section_signal") != 0
                or any(s.get(k) for k in ("boss", "second_boss", "transition", "pause_combat",
                                           "position_suspended", "prompt"))
                or any(key & D for key in keys)
                or any(not c.get(k, {}).get("hp") or c[k].get("role") != r or c[k].get("form") != r
                       or not positioned(m.get(k, {})) or m[k]["mode"] in (8, 9, 10, 11, 12)
                       or not players[k-35].get("panel_closed") or players[k-35].get("open_panel")
                       or players[k-35].get("weapon_id_hint") != weapon
                       for k, r, weapon in ((36, 5, "0x024D"), (37, 13, "0x0243")))):
            return
        if self.volley is None:
            gap = a["world_x"]-b["world_x"]
            rear = 125 < gap < 285 and min(c[36]["hp"], c[37]["hp"]) <= 32
            alongside = (abs(gap) <= 40 and 0 <= b["world_y"]-a["world_y"] <= 36
                         and self.ice.used and self.ice.intercept is not None)
            if ((players[2].get("gauge_full") or 0) < 2 or not (rear or alongside)
                    or any(h["mode"] != 2 or h["vertical_offset"] for h in (a, b))):
                return
            wave = [k for k in range(28, 36) if c.get(k, {}).get("hp")
                    and c[k].get("role") == c[k].get("form") and c[k]["role"] in (47, 48)
                    and positioned(m.get(k, {})) and m[k]["mode"] == 1
                    and abs(m[k]["world_y"] - a["world_y"]) < 32
                    and 38 <= m[k]["world_x"] - a["world_x"] <= 195]
            if (sum(c[k]["role"] == 48 for k in wave) < 3 or not any(
                    c[k]["role"] == 47 and m[k]["world_x"]-a["world_x"] <= 160 for k in wave)):
                return
            self.volley = f
            self.targets = tuple(k-27 for k in wave)
        elif self.active_frame != f-1:
            return
        age = f - self.volley
        if age >= 56:
            return
        self.active_frame = f
        return "前排向下避开长枪，血赵云长枪阵迎击", (
            DOWN if age < 48 else keys[0], motion_key("82B", RIGHT, age) or 0)


    def __init__(self):
        self.last = self.start = self.upper = None
        self.entering = self.done = False
        self.early = _EarlyLancers()
        self.scroll = None
        self.protected, self.wave = False, None

    def _cross(self, f, s, c, m, keys):
        """Once the militia arrives, keep the spear clear of the gate and the next thrust."""
        age = f - self.scroll.sent
        if not 0 < age <= 2100 or not _pair(s, c, m) or s.get("pause_combat"):
            return
        u, v = self.upper
        x, y = m[37]["world_x"], m[37]["world_y"]
        live = [k for k in range(28, 36) if (c.get(k, {}).get("hp") or 0) > 1 and c[k].get("role") != 56]
        north = UP if y > v - 20 else 0
        if not live and age <= 720 and min(x, m[36]["world_x"]) <= u + 95:
            return "长枪兵已退，血赵云沿上栅通过", (keys[0], RIGHT | north)
        if (live and age <= 470 and x <= u + 104 and m[37]["mode"] in (2, 3)
                and all(c[k].get("role") == 53 for k in live)):
            return "孔明牵制长枪兵，血赵云退到地火上沿", (keys[0], north | (LEFT if x > u - 150 else 0))
        if 28 not in live or c[28].get("role") != 47 or not positioned(m.get(28, {})):
            return
        spears = [m[k] for k in live if c[k].get("role") == 48 and positioned(m.get(k, {}))
                  and m[k]["mode"] in (1, 2, 3, 8)]
        if not spears:
            return
        if self.wave is None:
            if (len(spears) < 4 or sum(b["mode"] == 1 for b in spears) < 3
                    or not 24 <= min(b["world_x"] - x for b in spears) <= 180):
                return
            self.wave = f, m[28]["world_y"]
        start, lane = self.wave
        if 0 <= f - start < 110:
            return "血赵云向上错开整排突刺", (keys[0], UP if y > lane - 26 else 0)

    def poll(self, f, s, c, m, keys, *, busy=False):
        if ((s.get("players") or {}).get(1) or {}).get("weapon_id_hint") == "0x0262":
            if sword_armour(s, c):
                if not hasattr(self, "rematch_pass"):
                    self.rematch_pass = RematchPass()
                answer = self.rematch_pass.poll(f, s, c, m, keys, busy)
                if answer is not None:
                    return answer
                if not hasattr(self, "sword_gate"):
                    self.sword_gate = SwordGate()
                return self.sword_gate.poll(f, s, c, m, keys, busy=busy)
            if spear_armour(s, c):
                if not hasattr(self, "spear_gate"):
                    self.spear_gate = SpearGate()
                action = self.spear_gate.poll(f, s, c, m, keys, busy=busy, gates=_palisades(s))
                if action is not None:
                    return action
            if s["players"][1].get("lives_with_current") == 2:
                if not hasattr(self, "reserve_pass"):
                    self.reserve_pass = ReservePass()
                action = self.reserve_pass.poll(f, s, c, m, keys, busy=busy, gates=_palisades(s))
                if action is not None:
                    return action
            if not hasattr(self, "sword"):
                self.sword = _SwordPass()
            return self.sword.poll(f, s, c, m, keys, busy)
        if not hasattr(self, "ice"):
            self.ice = _FanAdvance()
        if ((s.get("players") or {}).get(1) or {}).get("weapon_id_hint") == "0x024D":
            return (self._fireline(f, s, c, m, keys, busy)
                    or self._formation(f, s, c, m, keys, busy)
                    or self._lotus_line(f, s, c, m, keys, busy)
                    or self.ice.poll(f, s, c, m, keys, busy=busy))
        if self.done:
            if (getattr(self, "protected", False) and self.scroll and self.scroll.done
                    and self.scroll.sent is not None and not busy and not any(k & D for k in keys)):
                return self._cross(f, s, c, m, keys)
            return
        if self.start is None:
            if not hasattr(self, "early"):
                self.early = _EarlyLancers()
            answer = self.early.poll(f, s, c, m, keys, busy=busy)
            if answer is not None:
                return answer
            if self.early.start is not None:
                self.done = True
                return
        if self.scroll and self.scroll.sent is not None:
            self.scroll.poll(f, s, 2, (s.get("players") or {}).get(2, {}), m.get(37, {}))
            self.done = self.scroll.done
            if self.done and getattr(self, "protected", False):
                stock = bag((s.get("players") or {}).get(2, {}))
                self.protected = stock is not None and stock.get(_MILITIA, 0) == self.scroll.count - 1
            if not busy and _pair(s, c, m) and not any(k & D for k in keys):
                return "血赵云核对民兵策消耗", (0, 0)
            return
        if (busy or not _pair(s, c, m) or s.get("pause_combat") or any(k & D for k in keys)
                or self.start is not None and (self.last != f - 1 or f - self.start > 250)):
            self.done = self.start is not None
            return
        self.last = f
        foes = [k for k in range(28, 36) if c.get(k, {}).get("hp") and c[k].get("role") != 56]
        gates = _palisades(s)
        x, y = m[36]["world_x"], m[36]["world_y"]
        rear, lane = m[37]["world_x"], m[37]["world_y"]
        if self.start is None:
            if foes or len(gates) != 2:
                return
            (u, v), (a, b) = gates
            if (not 20 <= a - u <= 84 or not 30 <= b - v <= 55
                    or not 20 <= u - x <= 85 or abs(v - y) > 24
                    or not 0 < x - rear <= 205 or not v - 22 <= lane <= b
                    or m[36]["vertical_offset"] or m[37]["vertical_offset"]):
                return
            self.start, self.upper = f, (u, v)
            self.protected = c[36]["hp"] > 32
        if self.entering:
            if not _flank(s, c, m, foes):
                return
            p = s["players"][2]
            count = (bag(p) or {}).get(_MILITIA)
            if not count or p.get("hud_item_id") != _MILITIA:
                return
            self.scroll = _Seal(f, _MILITIA, count, once=True)
            key = self.scroll.poll(f, s, 2, p, m[37])
            if key == D:
                return "三名长枪兵进场夹击，血赵云用民兵策", (0, D)
            return
        self.entering = bool(foes)
        if (not gates or any(c[k].get("role") != 53 for k in foes)
                or not any(-15 < gx - x < 137 for gx, _ in gates)):
            self.done = True
            return
        # Aim above the first row. The second fence remains after the upper one breaks.
        u, v = self.upper
        age = f - self.start
        fan = keys[0]
        if any(-15 < gx - x < 111 for gx, _ in gates):
            fan = motion_key("236A", RIGHT, age % 35) or 0
        spear = (UP if lane > v - 27 else 0) | (RIGHT if rear < u - 101 or x > u - 47 else 0)
        if rear > u - 121 and age // 4 % 2:
            spear |= A
        return "孔明迎风掸尘拆上栅，血赵云从地火上方跟进", (fan, spear)
