"""Zhuge Liang alone at the mountain pass, from the palisade to the raft."""
if __package__:
    from .solo_river import _bridge, _shore
    from .live_foothold import Foothold
    from .live_moves import motion_key
    from .reactions import face_left
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from .live_huarong import _Seal
    from .live_throw import bag, positioned, standing
else:
    from solo_river import _bridge, _shore
    from live_foothold import Foothold
    from live_moves import motion_key
    from reactions import face_left
    from pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from live_huarong import _Seal
    from live_throw import bag, positioned, standing


MILITIA, LOTUS = "0x0218", "0x022D"
BANK_LOTUS = "孔明上岸受夹击，投最后一枚铁莲花给神龙古水腾格"
ACTIONS = {MILITIA: "孔明独守山寨，两面来兵时用民兵策", LOTUS: "孔明等叉兵成排接近后用铁莲花"}


def _incoming(s, combat, motion, hero):
    camera = (s.get("camera") or {}).get("x")
    if type(camera) is not int:
        return
    x, y = hero["world_x"], hero["world_y"]
    wings, column, leader = [], [], []
    for k in range(28, 36):
        enemy, body = combat.get(k, {}), motion.get(k, {})
        role = enemy.get("role")
        if not enemy.get("hp") or enemy.get("form") != role:
            continue
        if (not positioned(body) or body["mode"] != 1 or body["vertical_offset"]
                or abs(body["world_y"] - y) > 44):
            continue
        dx = body["world_x"] - x
        if role == 53 and body["world_x"] >= camera and abs(dx) < 400:
            wings.append(dx)
        if role == 47 and 0 < dx <= 280:
            leader.append(dx)
        if role == 48 and 0 < dx <= 200:
            column.append(dx)
    # Do not spend a scroll for a single soldier or a wrapped coordinate.
    if (len(wings) >= 3 and min(wings) < 0 < max(wings)
            and min(map(abs, wings)) <= 240):
        return MILITIA
    if leader and len(column) >= 4 and min(column) <= 108:
        return LOTUS


def _shore_lotus(s, p, combat, motion, hero):
    """An exhausted general's seal still fills a slot. Spend the last lotus on dry ground."""
    pack = bag(p)
    if (not pack or len(pack) != 8 or pack.get(LOTUS) != 1 or pack.get("0x021B")
            or not p.get("panel_closed") or not s.get("sprites")):
        return
    left = face_left(s, p)
    if left is None:
        return
    front = rear = False
    for k in range(28, 36):
        enemy, body = combat.get(k, {}), motion.get(k, {})
        if (not enemy.get("hp") or not positioned(body) or body["mode"] not in (1, 2, 3)
                or enemy.get("role") not in (55, 56, 68)):
            continue
        dx = body["world_x"] - hero["world_x"]
        dy = abs(body["world_y"] - hero["world_y"])
        if abs(dx) > 340 or dy > 72:
            continue
        if (enemy["role"] != 56 or enemy.get("form") != 56 or body["mode"] == 3
                or body["vertical_offset"] or abs(dx) < 96):
            return
        if (dx < 0) == left:
            front |= abs(dx) <= 120 and dy <= 32
        else:
            rear |= abs(dx) >= 144
    if front and rear:
        return LOTUS


def _tiger_pincer(s, combat, motion, me, *, following=False, corner=False):
    """Require a close soldier and two live tigers, one preparing to attack from behind."""
    # The shore scrolls independently of camera.x. The other tiger may still
    # be landing at an edge, but all three bodies must be on screen.
    visible = {pal + 16 for x, y, w, h, pal, _, _ in s.get("sprites") or ()
               if 12 <= pal <= 19 and x < 448 and x + w > 0 and y < 224 and y + h > 0}
    soldiers, tigers = [], []
    for i in range(28, 36):
        foe, b = combat.get(i, {}), motion.get(i, {})
        role = foe.get("role")
        if (i not in visible or role not in (55, 68) or role != foe.get("form")
                or type(foe.get("hp")) is not int or foe["hp"] <= 0 or not positioned(b)):
            continue
        dx, dy = b["world_x"] - me["world_x"], abs(b["world_y"] - me["world_y"])
        mode, z = b["mode"], b["vertical_offset"]
        if role == 55 and mode in (2, 3) and not z and 0 < abs(dx) <= 88 and dy <= 24:
            soldiers.append((i, dx))
        if role == 68 and mode in (1, 2, 3) and -64 <= z <= 0 and abs(dx) <= 240 and dy <= 32:
            tigers.append((i, dx, mode, z))
    if len(soldiers) != 1 or len(tigers) != 2:
        return
    soldier, front = soldiers[0]
    # A tiger can finish its wind-up while the player turns. Confirm the
    # same pair is still live, with a grounded threat on the far side.
    warning = any(dx * front < 0 and z == 0 and (mode == 3 or following and mode == 2)
                  for _, dx, mode, z in tigers)
    # A very short attack cue can end before the first free input. If both
    # tigers block the retreat and the soldier is at the screen edge, only
    # spend a spare bar. Never use this exception for the final bar.
    if not warning or corner:
        p = s["players"][1]
        x = p.get("center_x")
        if (p["gauge_full"] < 2 or type(x) is not int or not 0 <= x < 448
                or (x if front < 0 else 448-x) > 64
                or not all(dx * front < 0 and z == 0 and mode == 2 for _, dx, mode, z in tigers)):
            return
        corner = True
    return (LEFT if front < 0 else RIGHT), soldier, tuple(i for i, *_ in tigers), corner


class FanPass:
    def __init__(self):
        self.wheel = None
        self.tried = set()
        self.release = self.last = None

    def poll(self, f, s, combat, motion, *, busy=False):
        players = s.get("players") or {}
        p, hero, body = players.get(1) or {}, combat.get(36, {}), motion.get(36, {})
        room = s.get("phase_byte"), s.get("section_signal")
        bank = room == (4, 3)
        if (s.get("chapter") != 6 or s.get("chapter_signal") != 6
                or room != (0, 0) and not bank
                or set(players) != {1} or hero.get("role") != 5 or hero.get("form") != 5
                or p.get("character_id") != 5 or p.get("lives_with_current") != 1
                or p.get("weapon_id_hint") != "0x024C" or type(hero.get("hp")) is not int or hero["hp"] <= 0
                or any(combat.get(i, {}).get("hp") for i in (37, 38, 39))
                or any(s.get(i) for i in ("prompt", "transition", "position_suspended", "boss", "second_boss"))
                or not positioned(body) or busy
                or any(combat.get(i, {}).get("hp") and combat[i].get("role") in (41, 42, 45)
                       for i in range(28, 36))):
            self.wheel = self.release = self.tiger = None
            return
        if self.last is not None and (f != self.last + 1 or getattr(self, "room", None) != room):
            self.wheel = self.release = self.tiger = None
        self.last, self.room = f, room
        if self.wheel is not None:
            order = self.wheel
            key = order.poll(f, s, 1, p, body)
            if order.done:
                self.wheel = None
                self.release = f + 15
            return key, BANK_LOTUS if bank else ACTIONS[order.code]
        if self.release is not None and f < self.release:
            return 0, "松开道具键"
        if bank:
            order = self._tiger(f, s, p, combat, motion, body)
            if order is not None:
                return order
        if (p.get("open_panel") or s.get("pause_combat") or not standing(p, body)
                or not bank and hero["hp"] > 32):
            return
        code = _shore_lotus(s, p, combat, motion, body) if bank else _incoming(s, combat, motion, body)
        use = (room, code) if bank else code
        if not code or use in self.tried:
            return
        remaining = (bag(p) or {}).get(code)
        if remaining:
            self.tried.add(use)
            self.wheel = _Seal(f, code, remaining, once=True)
            return 0, BANK_LOTUS if bank else ACTIONS[code]

    def _tiger(self, f, s, p, combat, motion, body):
        cast = getattr(self, "tiger", None)
        self.tiger = None
        if (p.get("open_panel") or not p.get("panel_closed") or s.get("pause_combat")
                or p.get("form_hint") or body["mode"] not in (2, 6) or body["vertical_offset"]):
            return
        if cast is None and "tiger" in self.tried:
            return
        start, group = cast or (f, None)
        age = f - start
        if age <= 4:
            gauge = p.get("gauge_full")
            if type(gauge) is not int or not 1 <= gauge <= 5 or not standing(p, body):
                return
            seen = _tiger_pincer(s, combat, motion, body, following=bool(cast),
                                  corner=bool(cast and group[-1]))
            if not seen or cast and seen != group:
                return
            # The first four inputs turn away from the soldier. Check facing
            # once, then use relative positions when committing the B button.
            if not cast and face_left(s, p) != (seen[0] == LEFT):
                return
            group = seen
            self.tried.add("tiger")
        key = motion_key("46B", group[0], age)
        if key is None:
            return 0, "孔明松开落雷按键"
        self.tiger = start, group
        return key, "孔明受近兵与虎群夹击，用落雷解围"

    def crossing(self, s, combat, motion):
        p, body = (s.get("players") or {}).get(1) or {}, motion.get(36, {})
        hero = combat.get(36, {})
        cam = s.get("camera") or {}
        x, y = cam.get("x"), cam.get("y")
        phase, section = s.get("phase_byte"), s.get("section_signal")
        if (set(s.get("players") or {}) != {1} or p.get("character_id") != 5
                or p.get("form_hint") or p.get("weapon_id_hint") != "0x024C"
                or p.get("lives_with_current") != 1 or not standing(p, body)
                or hero.get("role") != 5 or hero.get("form") != 5 or not hero.get("hp")
                or s.get("chapter") != 6 or s.get("chapter_signal") != 6
                or type(x) is not int or type(y) is not int or not s.get("sprites")
                or any(combat.get(k, {}).get("hp") for k in (37, 38, 39))
                or any(s.get(k) for k in ("boss", "second_boss", "transition", "prompt",
                                          "pause_combat", "position_suspended"))):
            return
        if phase == 4:
            if section == 2:
                return Foothold._ferry(combat, motion, body)
            if section in (3, 4):
                return _shore(s, combat, motion, x, y)
        timer = s.get("timer_hint")
        old = combat.get(28, {})
        if (phase != 0 or section != 2 or old.get("role") != 45 or old.get("hp") != 0
                or type(timer) is not int or not 1 <= timer <= 12
                or any(combat.get(k, {}).get("hp") and combat[k].get("role") in (41, 42, 45)
                       for k in range(29, 36))):
            return
        if hero["hp"] <= 16 and timer > 3:
            return
        if timer > 5 and any(a.get("kind") == "inventory" and a.get("item_id") == "0x021F"
                             for a in s.get("drops", ())):
            return
        return _bridge(s, combat, body, x, y) or (RIGHT, "孟优战后直走到油江桥口")


class FanRider:
    """Clear the charging elephant's line. The soldiers behind us can still hit."""

    def __init__(self):
        self.last = self.cast = self.hold = None
        self.turn = self.next_cast = self.release = self.counter = self.next_escape = -1
        self.tracks = {}
        self.paid = self.guard = self.climb = None
        self.recheck = -1
        self.clear = False

    def poll(self, f, s, combat, motion, *, busy=False):
        p = (s.get("players") or {}).get(1) or {}
        hero, enemy = combat.get(36, {}), combat.get(28, {})
        me, foe = motion.get(36, {}), motion.get(28, {})
        panel = s.get("boss") or {}
        if self.last is not None and f != self.last + 1:
            self.__init__()
        self.last = f
        previous = self.tracks
        self.tracks = {k: motion.get(k, {}).get("world_x") for k in range(29, 36)}
        if (busy or s.get("chapter") != 6 or s.get("chapter_signal") != 6
                or s.get("phase_byte") != 0 or s.get("section_signal") not in (0, 1, 2)
                or any(s.get(i) for i in ("prompt", "transition", "position_suspended",
                                          "pause_combat", "second_boss"))
                or set(s.get("players") or {}) != {1} or p.get("character_id") != 5
                or p.get("weapon_id_hint") != "0x024C" or p.get("open_panel")
                or p.get("form_hint") or p.get("lives_with_current") != 1
                or hero.get("role") != 5 or hero.get("form") != 5 or not hero.get("hp")
                or any(combat.get(k, {}).get("hp") for k in (37, 38, 39))
                or enemy.get("role") not in (42, 45) or enemy.get("form") != enemy["role"]
                or type(enemy.get("hp")) is not int or not 1 < enemy["hp"] <= 704
                or not positioned(me) or not positioned(foe)
                or panel and (panel.get("name") != "孟优" or panel.get("slot") not in (None, 1))):
            self.hold = self.cast = self.guard = None
            return
        if enemy["role"] == 45:
            self.hold = self.cast = None
            return self._on_foot(f, p, me, foe, enemy, s["section_signal"])
        x, y = me["world_x"], me["world_y"]
        dx, dy = foe["world_x"] - x, foe["world_y"] - y
        side = RIGHT if dx >= 0 else LEFT
        if self.cast:
            start, direction, command = self.cast
            key = motion_key(command, direction, f-start)
            if key is not None and me["mode"] not in (8, 9, 10, 11, 12):
                return key, "孔明暴风术打骑象孟优" if command == "28B" else "孔明下上加普通攻击截身后来兵"
            self.cast = None
            self.release = f + (3 if command == "28B" else 1)
        if self.paid is not None and hero["hp"] != self.paid:
            self.release = min(self.release, f + 1)
            self.paid = None
        if f < self.release:
            return 0, "收招后松开方向"
        self.paid = None
        if not standing(p, me):
            return
        if self.hold:
            end, key = self.hold
            if f < end and foe["mode"] != 1 and abs(dx) < 340:
                return key, "孔明斜向让开战象"
            self.hold = None
        # Movement can predate the nameplate. Spend a bar only against the
        # confirmed mounted boss. Leave spent-meter pressure to normal attacks.
        if (panel.get("slot") == 1 and panel.get("hp_width") == 704
                and (p.get("gauge_full") or 0) > 0 and f >= self.next_cast
                and foe["mode"] in (2, 3) and abs(dx) <= 176 and abs(dy) <= 35):
            self.cast = f, side, "28B"
            self.next_cast = f + 55
            return motion_key("28B", side, 0), "孔明暴风术打骑象孟优"
        if (foe["mode"] == 3 and f >= self.turn and abs(dx) <= 224 and abs(dy) <= 28
                and (not panel or p.get("gauge_full"))):
            key = side | (UP if y > 216 else DOWN)
            self.turn = f + 52
            self.hold = f + 46, key
            return key, "孔明斜向让开战象"

        if (s.get("section_signal") == 1 and p.get("gauge_full") == 0 and f >= self.next_escape
                and hero["hp"] > 8 and 0 < abs(dx) <= 112 and abs(dy) <= 23):
            for k in range(29, 36):
                soldier, feet = combat.get(k, {}), motion.get(k, {})
                role = soldier.get("role")
                if (not soldier.get("hp") or role not in (48, 58, 59)
                        or not positioned(feet) or feet["mode"] != 3):
                    continue
                rear = feet["world_x"] - x
                old_x = previous.get(k)
                coming = type(old_x) is int and (old_x - feet["world_x"]) * rear > 0
                if (rear * dx < 0 and abs(rear) <= 154 and abs(feet["world_y"] - y) <= 24
                        and (coming or role == 59 or abs(rear) <= 96)):
                    self.next_escape = f + 95
                    self.counter = -1
                    self.paid = hero["hp"]
                    self.release = f + 4
                    return A | B, "骑象孟优在前，身后来兵起招时孔明用 A+B 脱困"
        if (s.get("section_signal") == 1 and p.get("gauge_full") == 0 and f >= self.counter
                and 0 < abs(dx) <= 140 and abs(dy) <= 35):
            for k in range(29, 36):
                soldier, feet = combat.get(k, {}), motion.get(k, {})
                if (not soldier.get("hp") or soldier.get("role") not in (48, 58, 59)
                        or not positioned(feet) or feet["mode"] not in (2, 3) or feet["vertical_offset"]):
                    continue
                rear = feet["world_x"] - x
                if (rear * dx < 0 and abs(rear) <= 92 and abs(feet["world_y"] - y) <= 24
                        and (abs(dx) <= 84 or abs(rear) <= 12)):
                    self.cast = f, side, "28A"
                    self.counter = f + 65
                    return motion_key("28A", side, 0), "孔明下上加普通攻击截身后来兵"

    def _on_foot(self, f, p, me, foe, enemy, section):
        # The rider changes identity before the elephant sprite is clear.
        # Get out of the lower lane; release at the top of the dismount.
        if not standing(p, me):
            self.guard = None
            return
        x, y = me["world_x"], me["world_y"]
        dx, dy = foe["world_x"] - x, foe["world_y"] - y
        mode, z = foe["mode"], foe["vertical_offset"]
        if self.climb is None and section == 1 and mode == 1 and y >= 222 and abs(dx) <= 140:
            self.climb = f
        if self.climb is not None and not self.clear:
            if mode == 1 and -160 <= z <= 0 and f-self.climb < 96:
                return UP, "孟优下象，孔明向上离开象身"
            self.clear = True
            return 0, "离开象身后松手"
        # In the second half of the foot fight, guard the two distinct threats:
        # a ground strike after a knockdown, and a long airborne approach.
        if section != 2 or enemy["hp"] > 100:
            return
        if self.guard:
            start, key, span = self.guard
            if f-start < span:
                return key, "孔明挡住步战孟优"
            self.guard = None
            return 0, "格挡结束松开"
        if mode != 3 or f < self.recheck:
            return
        far = 235 < abs(dx) <= 320 and abs(dy) < 25 and z >= -100
        if far or (0 < abs(dx) <= 75 and abs(dy) <= 18 and z >= -20):
            key = (LEFT if dx < 0 else RIGHT) | C
            self.guard = f, key, (36 if far else 25)
            self.recheck = f + (80 if far else 44)
            return key, "孔明挡住步战孟优"
