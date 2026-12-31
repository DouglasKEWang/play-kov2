"""Two Cao Ren calls at the dry Wu courtyard, China 204. Inputs only."""
if __package__:
    from .live_chifeng_tomb import sword_pair
    from .live_courtyard import _rulers
    from .live_huarong import _Seal
    from .live_items import CAO_REN_SEAL, FIRE, WATER
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .live_tomb_pair import _pair
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
else:
    from live_chifeng_tomb import sword_pair
    from live_courtyard import _rulers
    from live_huarong import _Seal
    from live_items import CAO_REN_SEAL, FIRE, WATER
    from live_moves import motion_key
    from live_throw import bag, positioned
    from live_tomb_pair import _pair
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP


SAILORS, DRAGON, TIGER, SHELL = "0x0223", "0x0212", "0x0213", "0x0215"
_ITEMS = {SAILORS: "水兵策", CAO_REN_SEAL: "将军印（曹仁）", FIRE: "火焰弹",
          WATER: "神龙古水", TIGER: "白虎神器", SHELL: "玄武神器"}
_NAMES = {(26, "236B"): "曹仁天马行空", (26, "28A"): "曹仁蜻蜓点水", (26, "236A"): "曹仁破空针",
          (13, "46B"): "血赵云猛龙出闸",
          (5, "236A"): "普通孔明迎风掸尘", (13, "28A"): "血赵云大鹏展翅", (13, "236A"): "血赵云梨花刺"}
LIFT, STAB, CHASE = ("28A", 115, 21), ("236A", 115, 21), ("236A", 200, 33)
JUMP_LEFT, JUMP_RIGHT, RISE = (LEFT | B, 6), (RIGHT | B, 6), (UP | RIGHT, 33)


def _feet(m, k):
    b = m[k]
    return b["world_x"], b["world_y"], b["mode"], b["vertical_offset"]


class _Seat:
    def __init__(self, item):
        self.want = item
        self.wheel = self.move = self.escape = self.since = None
        self.ready = 0
        self.paid = []
        self.failed = False

    def _item(self, f, s, i, p, body, role):
        wheel = self.wheel
        key = wheel.poll(f, s, i, p, body)
        code = wheel.code
        summoned = code == CAO_REN_SEAL and role == 26 and wheel.sent is not None
        if wheel.done or summoned:
            stock = bag(p)
            if summoned or (wheel.sent is not None and stock is not None and stock.get(code, 0) < wheel.count):
                self.paid.append(code)
            else:
                self.failed = True
            self.wheel, self.ready = None, f + 1
        return key, "核对" + _ITEMS[code]

    def _evade(self, f, x, role, foes, m):
        keys, limit = self.escape
        if f - self.since >= limit:
            return
        if keys == C:
            target = min(foes, key=lambda k: abs(x - m[k]["world_x"]))
            return C | (RIGHT if m[target]["world_x"] > x else LEFT), "血赵云迎击格挡"
        if keys == D:
            separated = (len(foes) == 2 and all(m[k]["mode"] == 8 and abs(x - m[k]["world_x"]) > 160
                                                 for k in foes))
            if separated and role == 26 and self.paid.count(CAO_REN_SEAL) == 2:
                return D if f == self.since else 0, "两王相隔，收回曹仁换天罡劈水扇"
            return
        return keys, "错开双王夹击"

    def act(self, f, s, c, m, i, foes, pair):
        p = (s.get("players") or {}).get(i) or {}
        r = 35 + i
        role, body = c[r]["role"], m[r]
        x, y, mode, z = _feet(m, r)
        if self.wheel:
            return self._item(f, s, i, p, body, role)
        if self.escape and mode == 2 and not z and not self.move:
            if self.since is None:
                self.since = f
            dodge = self._evade(f, x, role, foes, m)
            if dodge:
                return dodge
        if self.move:
            at, code, side, who, target = self.move
            key = motion_key(code, side, f - at)
            if key is not None and who == role and target in foes and mode not in (8, 9, 10, 11, 12):
                return key, _NAMES[role, code]
            self.move, self.ready = None, f + 3
        if mode != 2 or z or f < self.ready or s.get("pause_combat") or f < pair.recover:
            return 0, "等落地或收招"
        if p.get("open_panel"):
            return C, "收起道具盘"
        if role != 26 and self.want and p.get("panel_closed"):
            count = (bag(p) or {}).get(self.want)
            if count:
                self.wheel, self.want = _Seal(f, self.want, count, once=True), None
                return self._item(f, s, i, p, body, role)

        def cost(slot):
            u, v, state, height = _feet(m, slot)
            down = state in (8, 9) and height > -22
            return abs(x - u) + 3 * abs(y - v) + 145 * down

        slot = min(foes, key=cost)
        u, v, _, _ = _feet(m, slot)
        side, axis = RIGHT if u >= x else LEFT, DOWN if v > y else UP
        dx, dy = abs(u - x), abs(v - y)
        if role == 26:
            code, reach = pair.rider
            charge = code == "236B"
            if dx > reach or dy > (21 if charge else 17):
                return (axis if dy > (9 if charge else 7) else 0) | (side if dx > reach else 0), "曹仁对线"
        else:
            code, reach, lane = pair.spear if role == 13 else ("236A", 159, 22)
            if dx >= reach or dy >= lane:
                step = 102 if role == 13 else 85
                if dx > step or dy > 16:
                    return (axis if dy > 8 else 0) | (side if dx > step else 0), "追向最近可打的首领"
                self.ready = f + 6
                return side | A, "贴身普通攻击"
        self.move = f, code, side, role, slot
        return motion_key(code, side, 0), _NAMES[role, code]


class SealKings:
    """Two Cao Ren formations. Stop on changed actors, gear or unverified orders."""
    def __init__(self):
        self.slots = self.last = self.first = self.menu = self.closed = self.last_sun = None
        self.scene, self.since = "entry", 0
        self.ready = self.recover = 0
        self.selected = self.picking = False
        self.rider, self.spear = ("236B", 135), LIFT
        self.fan, self.lance = _Seat(CAO_REN_SEAL), _Seat(SAILORS)
        self.quiet = self.echo = None
        self.fallen = {}

    def _start(self, f, s, c, m):
        pair = _rulers(c, m)
        if (not pair or s.get("section_signal") != 7 or s.get("pause_combat")
                or not _pair(s, c, m) or any(c[k]["hp"] != 704 for k in pair)):
            return
        if s["players"][1].get("weapon_id_hint") == "0x0262":
            return self._sword_start(f, s, c, m, pair)
        for i, weapon in ((1, "0x024D"), (2, "0x0243")):
            p = s["players"][i]
            stock = bag(p)
            if (not p.get("panel_closed") or p.get("weapon_id_hint") != weapon or p.get("gauge_full") != 0
                    or not stock or stock.get(WATER) or stock.get(DRAGON) or not stock.get(SAILORS)
                    or i == 1 and stock.get(CAO_REN_SEAL, 0) < 2):
                return
        x, y, _, _ = _feet(m, 36)
        u, v, _, _ = _feet(m, 37)
        sx, sy, _, _ = _feet(m, pair[0])
        camera = (s.get("camera") or {}).get("x")
        if (type(camera) is int and 336 <= x - camera <= 390 and 205 <= x - u <= 248
                and 120 <= sx - x <= 186 and y <= 172 and y < v <= y + 20
                and m[pair[1]]["world_y"] - sy >= 34):
            self.slots, self.first = pair, f
            self.fallen = {k: (c[k].get("role"), c[k].get("hp"), _feet(m, k)) for k in range(28, 36)
                           if c.get(k, {}).get("hp") and c[k].get("role") in (48, 56)
                           and positioned(m.get(k, {})) and m[k]["mode"] == 8}

    def _sword_start(self, f, s, c, m, pair):
        """Let the camera catch up. The portraits can return before the rulers move."""
        one, two = s["players"][1], s["players"][2]
        if (not sword_pair(s["players"]) or any(p.get("gauge_full") != 0 or p.get("open_panel")
                or not p.get("panel_closed") for p in (one, two))):
            return
        a, b = bag(one) or {}, bag(two) or {}
        if (a.get(CAO_REN_SEAL, 0) < 2 or not b.get(WATER) or not b.get(TIGER)
                or a.get(DRAGON) or b.get(DRAGON)):
            return
        sun, cao = pair
        x, y, _, _ = _feet(m, 36)
        u, v, _, _ = _feet(m, 37)
        sx, sy, _, _ = _feet(m, sun)
        if (not all(m[k]["mode"] == 2 and not m[k]["vertical_offset"] for k in (36, 37, sun, cao))
                or not 220 <= sx-x <= 300 or not 165 <= m[cao]["world_x"]-u <= 280
                or not 45 <= u-x <= 140 or not y <= v <= y+30 or y > 190 or abs(sy-y) > 20):
            return
        self.slots, self.first, self.scene = pair, f, "sword"
        self.fallen = {k: (56, c[k]["hp"], _feet(m, k)) for k in range(28, 36)
                       if c.get(k, {}).get("hp") and c[k].get("role") == c[k].get("form") == 56
                       and positioned(m.get(k, {})) and m[k]["mode"] in (2, 8)}
        self.lance.want = None

    def _sword(self, f, s, c, m, foes):
        """Let Zhao Yun interrupt Sun Quan before calling for the tiger."""
        sun, cao = self.slots
        spear = s["players"].get(2) or {}
        if (self.fan.paid and c[36]["role"] == 5 and not self.fan.wheel
                and self.fan.paid.count(CAO_REN_SEAL) < 4):
            self.fan.want = CAO_REN_SEAL
        if not self.lance.wheel and not self.lance.want:
            if not self.lance.paid and (self.fan.paid or self.fan.wheel and self.fan.wheel.sent is not None):
                self.lance.want = TIGER
            elif (self.lance.paid == [TIGER] and spear.get("gauge_full") == 0 and len(foes) == 2
                  and c[sun]["hp"] <= 435 and m[sun]["mode"] == m[cao]["mode"] == 8
                  and m[37]["world_x"]-m[cao]["world_x"] > 260
                  and m[sun]["world_x"]-m[37]["world_x"] > 130):
                self.lance.want = WATER
        if WATER in self.lance.paid:
            charge = spear.get("gauge_full")
            if charge == 1 and self.fan.escape is None:
                self.fan.escape = JUMP_LEFT
            # Save one charge until both opponents are in front of the spear.
            # During the knockback, lift from farther away to cover the rider.
            self.spear = ("46B", 173, 30) if charge and charge > 1 else LIFT
            x, y, mode, _ = _feet(m, 36)
            u, v, state, _ = _feet(m, 37)
            if charge == 1 and len(foes) == 2:
                if (c[37]["hp"] <= 32 and max(c[k]["hp"] for k in foes) <= 350
                        and max(c[k]["hp"] for k in foes) > 245 and min(y, v) >= 226):
                    self.spear = "28A", 190, 30
                if (max(c[k]["hp"] for k in foes) <= 245 and mode == state == 2
                        and not self.fan.move and f < self.fan.ready
                        and 0 < x-u <= 60 and abs(y-v) <= 16 and m[sun]["mode"] == 8
                        and m[sun]["vertical_offset"] < -40 and 0 < m[sun]["world_x"]-u <= 155
                        and m[cao]["mode"] == 3 and m[cao]["world_x"]-u > 250):
                    self.spear = "46B", 175, 26
            if (not charge and self.lance.escape is None and state == 8 and c[37]["hp"] <= 20
                    and max(c[k]["hp"] for k in foes) <= 205 and self.fan.paid.count(CAO_REN_SEAL) >= 3):
                self.lance.escape = C, 30
            # A defeated-looking ruler can still attack on the way up. Let the
            # spear cover the final knockdown and guard the closer side.
            if (len(foes) == 2 and max(c[k]["hp"] for k in foes) <= 15
                    and self.fan.escape != (C, 30)):
                self.fan.escape, self.fan.since = (C, 30), None
            # Cao Cao's last attack can still reach the spear after his HP
            # drops to zero. When both heroes are together, stay off its line.
            if (foes == [cao] and c[cao]["hp"] <= 20 and m[cao]["mode"] == 3
                    and c[37]["hp"] <= 10 and state == 2 and not m[37]["vertical_offset"]
                    and 150 < u-m[cao]["world_x"] <= 250 and v-m[cao]["world_y"] > 32
                    and abs(x-u) <= 60 and not self.lance.wheel and not self.lance.move
                    and SHELL not in self.lance.paid and (bag(spear) or {}).get(SHELL)):
                self.lance.want = SHELL
        first = self.fan.act(f, s, c, m, 1, foes, self)
        second = self.lance.act(f, s, c, m, 2, foes, self)
        return first[1] + " / " + second[1], first[0], second[0]

    def _valid(self, s, c, m):
        players = s.get("players") or {}
        if any(i not in (1, 2) for i in players):
            return False
        primary = "0x0262" if self.scene == "sword" else "0x024D"
        for i, form, hero, weapon in ((1, 5, 5, primary), (2, 13, 11, "0x0243")):
            body = c.get(35 + i, {})
            p = players.get(i) or {}
            riding = i == 1 and body.get("role") == 26 and CAO_REN_SEAL in self.fan.paid
            wheel = self.fan.wheel
            summoning = i == 1 and wheel and wheel.code == CAO_REN_SEAL and wheel.sent is not None
            if (not body.get("hp") or body.get("form") != form or not positioned(m.get(35 + i, {}))
                    or body.get("role") != form and not (riding or summoning and body.get("role") == 26)
                    or p.get("character_id") not in (hero, None) or p.get("weapon_id_hint") not in (weapon, None)):
                return False
        for k, role in zip(self.slots, (9, 22)):
            if (c.get(k, {}).get("role") != role or c[k].get("form") != role
                    or type(c[k].get("hp")) is not int or not positioned(m.get(k, {}))):
                return False
        # Previous fights can leave inactive fallen soldiers in combat slots.
        visible = {row.get("slot") for row in (*(s.get("enemies") or ()), *(s.get("edge_attacks") or ()))}
        for k in range(28, 36):
            enemy = c.get(k, {})
            if not enemy.get("hp") or k in self.slots or enemy.get("role") == 44:
                continue
            if (k not in self.fallen or k - 27 in visible or not positioned(m.get(k, {}))
                    or self.fallen[k] != (enemy.get("role"), enemy["hp"], _feet(m, k))):
                return False
        return True

    def _entry(self, f, s, c, m, foes):
        a, b = ((s.get("players") or {}).get(i) or {} for i in (1, 2))
        x, y, _, _ = _feet(m, 36)
        v = m[37]["world_y"]
        gap = m[self.slots[0]]["world_x"] - x
        if self.closed is None:
            # Check the first wheel during the approach. Close it without
            # spending the currently selected gold bead or opening two wheels.
            if self.menu is None and 0 < gap <= 158 and v - y <= 12:
                self.menu = f
                return "普通孔明检查道具盘，血赵云上移", C, UP
            if self.menu is not None:
                if f - self.menu > 20:
                    self.fan.failed = True
                    return "道具盘未确认", C if a.get("open_panel") == "items" else 0, 0
                if a.get("open_panel") == "items" and f - self.menu >= 14:
                    self.closed = f
                    return "普通孔明让出道具盘", C, 0
            return "等孙权靠近", 0, 0 if s.get("pause_combat") else UP
        if not self.picking:
            if v > y or s.get("pause_combat") or gap > 54:
                return "血赵云移到同线", 0, UP if v > y else 0
            self.picking = True
        if not self.selected:
            if b.get("panel_closed") and b.get("hud_item_id") == SAILORS and self.lance.wheel:
                self.selected = True
            else:
                key, note = self.lance.act(f, s, c, m, 2, foes, self)
                return note, 0, key

    def _shift(self, f, name, rider, spear, *, fan=None, lance=None, react=False):
        self.scene, self.since = name, f
        self.rider, self.spear = rider, spear
        self.fan.escape, self.lance.escape = fan, lance
        self.fan.since = self.lance.since = None
        if react:
            self.ready = f

    def _pincer(self, f, c, m):
        """Adjust the charge range as the two rulers cross, fall and separate."""
        sun, cao = self.slots
        x, y, a, _ = _feet(m, 36)
        u, v, b, _ = _feet(m, 37)
        sx, sy, sm, sz = _feet(m, sun)
        cx, _, cm, cz = _feet(m, cao)
        split = sm == cm == 8
        rider = c[36]["role"] == 26
        if self.scene == "entry":
            if (rider and c[cao]["hp"] < 600 and sm == 3 and cm == 8 and cz < -60
                    and cx < x < u < sx and y > 220 and x - cx <= 68 and sy > 190):
                self._shift(f, "lift", ("28A", 151), CHASE, react=True)
        elif self.scene == "lift":
            if sm == cm == 3 and min(y, v) >= 244 and 150 < cx - x <= 196 and sx > cx and b == 6 and u > x:
                self._shift(f, "rush", ("236B", 105), STAB)
        elif self.scene == "rush":
            if split and a == 6 and b == 3 and 0 < sx - x < 100 and 0 < cx - u < 65 and x < u and y >= 243:
                self._shift(f, "landing", ("236B", 120), LIFT)
        elif self.scene == "landing":
            if split and a == b == 6 and sz == cz == 0 and x > u and 0 < sx - x <= 89 and cx - u >= 175:
                self._shift(f, "close", ("236B", 77), CHASE)
        elif self.scene == "close":
            if split and x - u > 172 and sx - u < 9 and 0 < cx - x <= 89 and sz < 0 and cz < 0:
                self._shift(f, "spread", ("236B", 135), LIFT, react=True)
        elif self.scene == "spread":
            if (split and sx < u < x < cx and x - u > 200 and a == b == 6 and sz == cz == 0
                    and x - sx > 390 and f - self.since > 40 and self.last_sun > c[sun]["hp"]):
                self._shift(f, "pin", ("236A", 151), CHASE, react=True)
        elif self.scene == "pin":
            if not rider and sm == 3 and sz <= -30 and cm == 8 and u > x and a == 6 and b == 3:
                self._shift(f, "return", self.rider, CHASE, react=True)
        elif self.scene == "return":
            if (not rider and sm == 8 and cm == 3 and 0 < cx - u <= 128 and a == b == 2
                    and (self.fan.move or self.lance.move) and self.fan.paid == [CAO_REN_SEAL]
                    and SAILORS in self.lance.paid):
                self._shift(f, "guard", ("236B", 135), LIFT, lance=(C, 30), react=True)
                self.fan.want = SAILORS
        elif self.scene == "guard":
            if SAILORS in self.fan.paid and not self.fan.wheel and self.fan.paid.count(CAO_REN_SEAL) == 1:
                self.fan.want = CAO_REN_SEAL
            wheel = self.fan.wheel
            if (wheel and wheel.code == CAO_REN_SEAL and wheel.sent is not None and f - wheel.sent >= 28
                    and split and sx < min(x, u) - 160 and cx > max(x, u) + 160):
                self._shift(f, "flank", ("236A", 151), STAB, fan=(D, 3), lance=RISE)
        self.last_sun = c[sun]["hp"]

    def _flank(self, f, c, m):
        """Choose lanes once per exchange. Each ready hit still retargets independently."""
        sun, cao = self.slots
        x, y, a, _ = _feet(m, 36)
        u, v, b, _ = _feet(m, 37)
        sx, sy, sm, _ = _feet(m, sun)
        cx, cy, cm, cz = _feet(m, cao)
        spear, fan, lance = LIFT, None, None
        if not c[sun]["hp"]:
            if sm == 8 and u - cx > 300:
                fan, lance = JUMP_RIGHT, JUMP_LEFT
            elif c[cao]["hp"] <= 16 and cm == 3 and cz < -35 and FIRE not in self.lance.paid:
                spear, self.lance.want = CHASE, FIRE
            elif cm == 8 and cz < -26 and abs(u - cx) < 165:
                spear = STAB
        elif sm == 8 and cm == 3 and cx > u and a == 8:
            spear, fan, lance = CHASE, JUMP_LEFT, (UP, 18)
        elif sm == 8 and cm == 3 and cx > u and b == 8:
            spear, lance = STAB, RISE
        elif sm == 8 and cm == 2 and abs(x - sx) < 100 and abs(u - cx) < 100 and x < u and abs(sy - cy) > 24:
            lance = JUMP_RIGHT
        elif sm == 8 and cm == 2 and x > u and cx < x - 200 and sx > x:
            spear, fan, lance = CHASE, JUMP_LEFT, (UP, 18)
        elif sm == cm == 8:
            if cx > u and sx < x and y - v > 40:
                spear, lance = CHASE, (UP, 36)
            elif sx < x and cx < u:
                spear = STAB
        elif u - x > 180 and (v - y > 28 or max(sx, cx) < u) and not (sm == 8 and cm == 3 and 0 < cx - u < 75):
            spear = CHASE
        self._shift(f, "flank", self.rider, spear, fan=fan, lance=lance, react=True)

    def _formation(self, c):
        return tuple((k, c.get(k, {}).get("role"), c.get(k, {}).get("form"), bool(c.get(k, {}).get("hp")))
                     for k in (*self.slots, 36, 37, 38, 39))

    def quiet_frame(self, f, s, c):
        """One flash after a confirmed summon can blank both portraits. Send no buttons."""
        if (self.last == f - 1 and self.quiet != f - 1 and self.slots and CAO_REN_SEAL in self.fan.paid
                and s.get("chapter_signal") == 6 and s.get("phase_byte") == 8 and s.get("pause_combat")
                and s.get("section_signal") is None and not s.get("players") and not s.get("transition")
                and not s.get("prompt") and not s.get("position_suspended") and not self.lance.wheel
                and not self.fan.wheel and self._formation(c) == self.formation):
            self.last = self.quiet = f
            return True
        return False

    def poll(self, f, s, c, m):
        if (s.get("chapter") != 6 or s.get("chapter_signal") != 6 or s.get("phase_byte") != 8
                or s.get("section_signal") not in (7, 8, 9) or s.get("prompt") or s.get("transition")
                or not isinstance(s.get("players"), dict) or any(c.get(k, {}).get("hp") for k in (38, 39))):
            self.__init__()
            return
        if self.last is not None and self.last != f - 1:
            self.__init__()
            return
        if not self.slots:
            self._start(f, s, c, m)
            if not self.slots:
                return
        if (not self._valid(s, c, m) or self.fan.failed or self.lance.failed
                or self.scene == "entry" and f - self.first > 640
                or self.scene == "sword" and f - self.first > 6500
                or self.scene not in ("entry", "sword") and f - self.since > 460):
            self.__init__()
            return
        self.last, self.formation = f, self._formation(c)
        foes = [k for k in self.slots if c[k]["hp"]]
        if foes and self.scene == "sword":
            return self._sword(f, s, c, m, foes)
        if not foes or len(foes) < 2 and self.scene != "flank":
            self.__init__()
            return
        if self.scene == "entry":
            order = self._entry(f, s, c, m, foes)
            if order is not None:
                return order
        if self.scene == "flank":
            # Keep the lane choice stable across a jump and its landing.
            # Retarget every attack below without waiting for this interval.
            if f - self.since >= 153:
                self._flank(f, c, m)
        else:
            self._pincer(f, c, m)
        if self.scene == "lift" and f - self.since < 2:
            return "曹操浮空，等孙权转向", 0, 0
        if f >= self.ready:
            if s.get("position_suspended") and not c[self.slots[0]]["hp"]:
                self.recover = f + 6
            first = self.fan.act(f, s, c, m, 1, foes, self)
            second = self.lance.act(f, s, c, m, 2, foes, self)
            self.echo = first[1] + " / " + second[1], first[0], second[0]
            fast = (self.scene == "entry" or self.fan.wheel or self.lance.wheel
                    or self.scene == "lift" and f - self.since < 8
                    or self.scene in ("spread", "pin", "return", "guard", "flank") and f - self.since < 6)
            self.ready = f + (1 if fast else 3)
        elif D in self.echo[1:]:
            # D is an edge: never hold it into a restored inventory.
            label, one, two = self.echo
            self.echo = label, 0 if one == D else one, 0 if two == D else two
        return self.echo
