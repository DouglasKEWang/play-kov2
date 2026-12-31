"""Cao Ren relieves Kongming after a double knockback in the Wu courtyard."""
if __package__:
    from .live_seal_kings import CAO_REN_SEAL, SAILORS, _NAMES
    from .live_huarong import _Seal
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .pgm import A, C, DOWN, LEFT, RIGHT, UP
else:
    from live_seal_kings import CAO_REN_SEAL, SAILORS, _NAMES
    from live_huarong import _Seal
    from live_moves import motion_key
    from live_throw import bag, positioned
    from pgm import A, C, DOWN, LEFT, RIGHT, UP


class Relief:
    """Check the landing, use one seal, then react to the two rulers separately."""

    sword = recovery = False
    turn = None

    def __init__(self, f, sun, cao, hp, *, sword=False, recovery=False):
        self.start, self.last = f, f-1
        self.sun, self.cao = sun, cao
        self.hp = hp
        self.actions = [None, None]
        self.ready = [0, 0]
        self.wheel = [None, None]
        self.tried = set()
        self.paid = set()
        self.sword = self.rushing = sword
        self.recovery = sword and recovery
        self.split = self.pinned = self.rider = False
        self.done = False

    @staticmethod
    def landing(s, c, m, sun, cao):
        if not all(m[k]["mode"] == 2 and not m[k]["vertical_offset"] for k in (36, 37)):
            return False
        a, b = s["players"].get(1, {}), s["players"].get(2, {})
        return (not s.get("pause_combat") and all(p.get("panel_closed") for p in (a, b))
                and (bag(a) or {}).get(CAO_REN_SEAL) and (bag(b) or {}).get(SAILORS)
                and b.get("gauge_full") == 3
                and all(m[k]["mode"] == 8 and -16 <= m[k]["vertical_offset"] <= 0
                        and 0 < c[k]["hp"] <= 400 for k in (sun, cao))
                and 0 <= m[sun]["world_x"]-m[37]["world_x"] <= 80
                and 0 < m[cao]["world_x"]-m[sun]["world_x"] <= 98
                and abs(m[37]["world_y"]-m[sun]["world_y"]) <= 20)

    def poll(self, f, s, c, m):
        if (self.done or f != self.last+1 or f-self.start > 1950
                or s.get("chapter_signal") != 6 or s.get("phase_byte") != 8
                or s.get("prompt") or s.get("transition") or any(c.get(n, {}).get("hp") for n in (38, 39))
                or c.get(36, {}).get("role") not in (5, 26)
                or c.get(36, {}).get("form") != 5 or c.get(37, {}).get("form") != 13
                or c[37].get("role") != 13 or any(not c[k].get("hp") or not positioned(m.get(k, {}))
                                                for k in (36, 37))):
            self.done = True
            return
        self.last = f
        held = "0x0262" if self.sword else "0x024D"
        for seat, hero in ((1, 5), (2, 11)):
            p = s["players"].get(seat) or {}
            if (p.get("character_id") not in (None, hero)
                    or p.get("weapon_id_hint") not in (None, held if seat == 1 else "0x0243")):
                self.done = True
                return
        foes = []
        for k, role in ((self.sun, 9), (self.cao, 22)):
            if (c.get(k) or {}).get("hp"):
                if c[k].get("role") != role or c[k].get("form") != role or not positioned(m.get(k, {})):
                    self.done = True
                    return
                foes.append(k)
        if (not foes or self.rider and c[36]["role"] != 26
                or not self.rider and f-self.start > 150):
            self.done = True
            return
        if s.get("position_suspended"):
            if len(foes) == 1 and s.get("pause_combat") and not any(self.wheel):
                self.actions = [None, None]
                return "一名首领退场，等画面恢复", 0, 0
            self.done = True
            return
        if c[36]["role"] == 26:
            self.rider = True
        if len(foes) == 2:
            sun, cao, owner = m[self.sun], m[self.cao], m[36]
            if (self.rider and not self.pinned and not self.split and c[36]["hp"] < self.hp
                    and owner["mode"] in (2, 8) and not owner["vertical_offset"] and owner["world_y"] >= 230
                    and cao["world_x"]+100 < owner["world_x"] < sun["world_x"]-100):
                self.split = True
            if self.split and (sun["world_x"]-owner["world_x"] > 350
                               or cao["mode"] == 8 and cao["vertical_offset"] < -44
                               and abs(cao["world_x"]-owner["world_x"]) <= 85):
                self.split, self.pinned = False, True
        left, right = (self._act(i, f, s, c, m, foes) for i in (0, 1))
        return left[1] + " / " + right[1], left[0], right[0]

    def _use(self, i, f, s, p, body):
        wheel = self.wheel[i]
        key = wheel.poll(f, s, i+1, p, body)
        if wheel.done or not i and self.rider:
            stock = bag(p)
            if (wheel.sent is not None and (not i and self.rider
                    or stock is not None and stock.get(wheel.code, 0) < wheel.count)):
                self.paid.add(wheel.code)
            self.wheel[i] = None
        return key, "血赵云核对水兵策" if i else "普通孔明核对将军印（曹仁）"

    def _act(self, i, f, s, c, m, foes):
        hero, p = 36+i, s["players"].get(i+1) or {}
        role, body = c[hero]["role"], m[hero]
        x, y, mode = body["world_x"], body["world_y"], body["mode"]
        if self.wheel[i]:
            return self._use(i, f, s, p, body)
        if p.get("open_panel"):
            return C, "收起道具盘"
        if self.actions[i]:
            at, actor, cmd, side, target = self.actions[i]
            if actor == role and target in foes and mode not in (8, 9, 10, 11, 12):
                key = motion_key(cmd, side, f-at)
                if key is not None:
                    return key, self._name(role, cmd)
            self.actions[i] = None
            self.ready[i] = f+3
        if (self.sword and self.rider and foes == [self.sun] and mode == 2
                and not body["vertical_offset"] and p and not s.get("pause_combat")):
            return self._sun(i, f, m, role)
        if mode != 2 or body["vertical_offset"] or f < self.ready[i] or s.get("pause_combat") or not p:
            return 0, "等落地或收招"

        def cost(k):
            t = m[k]
            down = t["mode"] == 8 and t["vertical_offset"] > -24
            return abs(t["world_x"]-x) + 3*abs(t["world_y"]-y) + (155 if down else 0)

        slot = min(foes, key=cost)
        target = m[slot]
        u, v = target["world_x"], target["world_y"]
        dx, dy = abs(u-x), abs(v-y)
        side = RIGHT if u > x else LEFT
        axis = DOWN if v > y else UP
        item = None
        if not i and role == 5:
            item = CAO_REN_SEAL
        elif self.sword and i and self.rider and p.get("gauge_full") == 1 and len(foes) == 2:
            item = SAILORS
        elif (not self.sword and i and self.rider and p.get("gauge_full") == 0 and len(foes) == 2
              and all(m[k]["mode"] == 8 for k in foes)
              and abs(m[self.sun]["world_x"]-m[self.cao]["world_x"]) > 300):
            item = SAILORS
        if item and item not in self.tried and p.get("panel_closed") and (count := (bag(p) or {}).get(item)):
            self.wheel[i] = _Seal(f, item, count, once=True)
            self.tried.add(item)
            return self._use(i, f, s, p, body)
        if not i and not self.rider:
            return 0, "确认曹仁已上场"
        if not i and not self.rushing:
            if ((s["players"].get(2) or {}).get("gauge_full") != 0 or self.cao not in foes
                    or m[self.cao]["world_x"]-x > 150) and f-self.start < 185:
                return UP, "曹仁守上路，等曹操进入冲刺范围"
            self.rushing = True
        # At the wall a second rush can cross behind a grounded ruler.
        # Leave him in place for Zhao Yun and spend gauge only to finish.
        if self.recovery and not i and dx <= 90 and dy < 22:
            return side | A, "曹仁贴身普通攻击"
        if not i and target["mode"] in (3, 6) and dx < 184 and dy < 31 and not self.pinned:
            return UP if v >= y else DOWN, "曹仁让开起手线"
        # Split the rulers at the bottom wall. The spear can hit the right
        # corner while Cao Ren turns back on a separate opponent.
        if self.split:
            cmd, reach, lane = ("236A", 130, 21) if i else ("28A", 100, 21)
        elif self.pinned and (len(foes) == 1 or (
                all(c[k]["hp"] <= 20 for k in foes)
                and target["mode"] == 8 and not target["vertical_offset"])):
            cmd, reach, lane = "28A", (125 if i else 175), 25
        elif self.pinned:
            cmd, reach, lane = ("28A", 90, 26) if i else ("236B", 265, 26)
        elif SAILORS in self.paid and c[36]["hp"] >= self.hp:
            cmd, reach, lane = ("28A", 126, 22) if i else ("236B", 255, 22)
        else:
            cmd, reach, lane = ("28A", 143, 32) if i else ("236B", 210, 32)
        if i and p.get("gauge_full"):
            cmd = "28A" if self.recovery and any(c[k]["hp"] > 55 for k in foes) else "28B"
        if dy > lane or dx > reach:
            return (axis if dy > 7 else 0) | (side if dx > reach else 0), "对准首领脚线"
        self.actions[i] = f, role, cmd, side, slot
        return motion_key(cmd, side, 0), self._name(role, cmd)

    def _sun(self, i, f, m, role):
        """After Cao Cao falls, make room for Sun Quan's wake-up at the lower edge."""
        me, foe = m[36+i], m[self.sun]
        x, y = foe["world_x"] - me["world_x"], foe["world_y"] - me["world_y"]
        side = LEFT if x <= 0 else RIGHT
        if self.turn is None:
            self.turn = f
            self.lower = (foe["world_y"] >= 222 and abs(x) <= 150 and abs(y) <= 38)
        if (self.lower and f-self.turn < 48 and (foe["mode"] in (2, 3, 6, 8, 9) or f-self.turn < 28)):
            if i:
                return C | side, "血赵云面向孙权，挡起身反击"
            return UP, "曹仁向上让开孙权的反击线"
        if f < self.ready[i]:
            return 0, "等收招"
        if abs(x) > 140 or abs(y) > 22:
            return ((side if abs(x) > 140 else 0) | (DOWN if y > 10 else UP if y < -10 else 0),
                    "两人对准孙权脚线")
        cmd = "28A" if i else "236B"
        self.actions[i] = f, role, cmd, side, self.sun
        return motion_key(cmd, side, 0), self._name(role, cmd)

    @staticmethod
    def _name(role, cmd):
        return "血赵云子龙朱雀" if cmd == "28B" else _NAMES[role, cmd]
