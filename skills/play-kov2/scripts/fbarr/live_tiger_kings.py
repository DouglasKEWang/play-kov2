"""Two grounded rulers, no meter, two Xiahou Dun calls and White Tiger on seat two."""
if __package__:
    from .live_courtyard import _rulers
    from .live_huarong import _Seal
    from .live_items import XIAHOU_SEAL
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .live_tomb_pair import _pair
    from .pgm import A, C, DOWN, LEFT, RIGHT, UP
else:
    from live_courtyard import _rulers
    from live_huarong import _Seal
    from live_items import XIAHOU_SEAL
    from live_moves import motion_key
    from live_throw import bag, positioned
    from live_tomb_pair import _pair
    from pgm import A, C, DOWN, LEFT, RIGHT, UP


_TIGER, _BOOK = "0x0213", "0x0225"
_NAMES = {XIAHOU_SEAL: "夏侯惇令", _TIGER: "白虎神器", _BOOK: "孙子兵法"}


def _opening(s, c, m):
    rulers = _rulers(c, m)
    if not rulers or not _pair(s, c, m) or s.get("pause_combat"):
        return
    sun, cao = rulers
    one, two = s["players"][1], s["players"][2]
    if (one.get("weapon_id_hint") != "0x024D" or two.get("weapon_id_hint") != "0x0243"
            or any(p.get("gauge_full") != 0 or p.get("open_panel") or not p.get("panel_closed")
                   for p in (one, two))):
        return
    supplies = bag(two) or {}
    cache = bag(one) or {}
    if (cache.get(_TIGER) and supplies.get("0x0212")
            or s.get("section_signal") == 8 and cache.get("0x0212") and supplies.get(_TIGER)):
        return  # Keep the existing twin-artifact opening.
    if (cache.get(XIAHOU_SEAL, 0) < 2 or supplies.get(_TIGER) != 1 or supplies.get(_BOOK) != 1
            or any(c[k]["hp"] != 704 or m[k]["mode"] != 2 or m[k]["vertical_offset"] for k in rulers)
            or not 250 <= m[sun]["world_x"]-m[36]["world_x"] <= 360
            or not 200 <= m[cao]["world_x"]-m[37]["world_x"] <= 330
            or m[36]["world_y"] > 185 or not 45 <= m[37]["world_x"]-m[36]["world_x"] <= 115):
        return
    return sun, cao


class TigerKings:
    def __init__(self):
        self.start = self.last = None
        self.done = self.summoned = self.tiger = self.book = False
        self.calls = 0
        self.wheel = [None, None]
        self.ready = [0, 0]
        self.motion = [None, None]
        self.failures = {}
        self.retry = [0, 0]

    def _finish(self):
        self.done = True

    def poll(self, f, s, c, m):
        if (self.done or (s.get("chapter"), s.get("chapter_signal"), s.get("phase_byte")) != (6, 6, 8)
                or s.get("section_signal") not in (7, 8) or s.get("prompt") or s.get("transition")
                or not isinstance(s.get("players"), dict)
                or any(c.get(k, {}).get("hp") for k in (38, 39))):
            return
        if self.start is None:
            slots = _opening(s, c, m)
            if not slots:
                return
            self.sun, self.cao = slots
            self.start = f
        elif f != self.last+1:
            return self._finish()
        self.last = f
        for slot, hero, role, weapon in ((36, 5, 5, "0x024D"), (37, 11, 13, "0x0243")):
            actor = c.get(slot, {})
            p = (s.get("players") or {}).get(slot-35, {})
            if (not actor.get("hp") or actor.get("form") != role or not positioned(m.get(slot, {}))
                    or actor.get("role") not in ((5, 29) if slot == 36 else (13,))
                    or p.get("character_id") not in (hero, None) or p.get("weapon_id_hint") not in (weapon, None)):
                return self._finish()
        foes = []
        for slot in range(28, 36):
            enemy = c.get(slot, {})
            if not enemy.get("hp"):
                continue
            if slot not in (self.sun, self.cao) and enemy.get("role") in (44, 56):
                continue
            role = 9 if slot == self.sun else 22 if slot == self.cao else None
            if (role is None or enemy.get("role") != role or enemy.get("form") != role
                    or not positioned(m.get(slot, {}))):
                return self._finish()
            foes.append(slot)
        if not foes:
            return self._finish()
        self.summoned |= c[36]["role"] == 29
        one, two = (self._act(j, f, s, c, m, foes) for j in (0, 1))
        return one[1] + " / " + two[1], one[0], two[0]

    def _use(self, j, f, s, p, me, role):
        action = self.wheel[j]
        key = action.poll(f, s, j+1, p, me)
        # The inventory can vanish as the portrait changes. The new body itself proves a call.
        changed = action.code == XIAHOU_SEAL and role == 29 and action.sent is not None
        if changed or action.done:
            self.wheel[j] = None
            remaining = bag(p)
            if changed or (action.sent is not None and remaining is not None
                           and remaining.get(action.code, 0) < action.count):
                if action.code == XIAHOU_SEAL:
                    self.calls += 1
                elif action.code == _TIGER:
                    self.tiger = True
                else:
                    self.book = True
            else:
                # A hit can cancel the selection before D. Only an unspent selection may be retried.
                self.retry[j] = f+16
                self.failures[action.code] = 2 if action.sent is not None else self.failures.get(action.code, 0)+1
        return key, "核对" + _NAMES[action.code]

    def _choice(self, j, c, m, foes):
        if not j:
            if c[36]["role"] != 5:
                return
            if (self.calls == 0 or self.calls == 1 and self.summoned
                    and any(c[k]["hp"] <= 350 for k in foes)):
                return XIAHOU_SEAL
        elif self.summoned:
            if not self.tiger:
                return _TIGER
            if (not self.book and len(foes) == 2 and c[self.sun]["hp"] <= 350
                    and c[self.cao]["hp"] <= 275 and m[37]["world_y"] >= 230
                    and m[37]["world_x"]-m[self.sun]["world_x"] > 108):
                return _BOOK

    def _act(self, j, f, s, c, m, foes):
        slot = j+36
        p = s["players"].get(j+1) or {}
        me, role = m[slot], c[slot]["role"]
        x, y, mode = me["world_x"], me["world_y"], me["mode"]
        if self.wheel[j]:
            return self._use(j, f, s, p, me, role)
        if p.get("open_panel"):
            self.motion[j] = None
            return C if p["open_panel"] == "items" and f > self.retry[j] else 0, "先收起道具盘"
        if self.motion[j]:
            if role != (13 if j else 29):
                self.motion[j] = None
                return 0, "降将退场，松开招式按键"
            at, command, facing = self.motion[j]
            key = motion_key(command, facing, f-at)
            if key is not None and mode not in (7, 8, 9, 10):
                return key, "大鹏展翅" if j else "夏侯惇翻天斩"
            self.motion[j] = None
            self.ready[j] = f+4

        def cost(k):
            body = m[k]
            down = body["mode"] == 8 and body["vertical_offset"] > -25
            return abs(x-body["world_x"]) + 3*abs(y-body["world_y"]) + (152 if down else 0)

        target = min(foes, key=cost)
        foe = m[target]
        dx, dy = abs(x-foe["world_x"]), abs(y-foe["world_y"])
        side = RIGHT if x < foe["world_x"] else LEFT
        axis = DOWN if y < foe["world_y"] else UP
        grounded = mode == 2 and not me["vertical_offset"]
        if (grounded and not self.wheel[1-j] and f >= self.retry[j]
                and (not j or dx > 66 or target == self.cao or foe["mode"] == 8)):
            item = self._choice(j, c, m, foes)
            count = (bag(p) or {}).get(item, 0)
            if item and count and self.failures.get(item, 0) < 2:
                self.wheel[j] = _Seal(f, item, count, once=True)
                return self._use(j, f, s, p, me, role)
        if grounded and self.ready[j] <= f:
            # Sun Quan can rise while the defeated Cao Cao still blocks the HUD.
            # With no second target, cover the charge before he gets into striking distance.
            last_sun = len(foes) == 1 and target == self.sun and c[target]["hp"] <= 120
            reach = (166 if j else 152) if last_sun else (101 if j else 118)
            if role in (29, 13) and dx <= reach and dy <= (19 if j else 20):
                command = "28A" if j else "28B"
                self.motion[j] = f, command, side
                return motion_key(command, side, 0), "大鹏展翅" if j else "夏侯惇翻天斩"
        if dx > 113 or dy > 16:
            return (side if dx > 113 else 0) | (axis if dy > 7 else 0), "两席分别对准可打的首领"
        return side | (A if (f-self.start+5*j) % 10 < 4 else 0), "贴身错开普通攻击"
