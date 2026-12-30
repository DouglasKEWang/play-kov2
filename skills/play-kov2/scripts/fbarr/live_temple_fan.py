"""Normal Zhuge Liang alone, Wu tomb approach. Release as soon as a boss spawns."""
if __package__:
    from .live_moves import motion_key
    from .live_throw import positioned
    from .pgm import A, B, C, LEFT, RIGHT, UP, DOWN
else:
    from live_moves import motion_key
    from live_throw import positioned
    from pgm import A, B, C, LEFT, RIGHT, UP, DOWN


class TempleFan:
    def __init__(self):
        self.last = self.hold = self.move = self.vault = self.spike = None
        self.ready = self.cast = 0
        self.met = self.crossed = False
        self.barrels = False
        self.bolt = None

    def poll(self, f, s, combat, motion, *, busy=False):
        last, self.last = self.last, None
        players, cam = s.get("players") or {}, s.get("camera") or {}
        p, hero, me = players.get(1) or {}, combat.get(36, {}), motion.get(36, {})
        cx, cy = cam.get("x"), cam.get("y")
        if (busy or s.get("chapter") != 6 or s.get("chapter_signal") != 6
                or s.get("phase_byte") != 2 or s.get("section_signal") not in (3, 4)
                or set(players) != {1} or p.get("character_id") != 5 or p.get("lives_with_current") != 1
                or hero.get("role") != 5 or hero.get("form") != 5
                or type(hero.get("hp")) is not int or hero["hp"] <= 0
                or any(combat.get(i, {}).get("hp") for i in (37, 38, 39))
                or p.get("weapon_id_hint") != "0x024C" or p.get("open_panel")
                or any(s.get(i) for i in ("prompt", "transition", "position_suspended", "pause_combat",
                                          "boss", "second_boss"))
                or type(cx) is not int or type(cy) is not int or not positioned(me)):
            return
        snakes, soldiers, falling = [], [], []
        for slot in range(28, 36):
            info, body = combat.get(slot, {}), motion.get(slot, {})
            if not info.get("hp"):
                continue
            role = info.get("role")
            if role != info.get("form") or not positioned(body):
                return
            dx, dy = body["world_x"] - me["world_x"], body["world_y"] - me["world_y"]
            mode, z = body["mode"], body["vertical_offset"]
            if role == 65:
                soldiers.append((dx, dy, mode, z))
            elif role in (71, 72):
                falling.append((dx, z))
                if z >= -55 and mode not in (10, 11):
                    snakes.append((dx, dy, mode, z))
            elif not (role == 59 and mode == 8 and body["world_x"] - cx > 2 * 448):
                return  # A defeated tiger can linger two screens away. Never filter the crane.

        if last != f - 1:
            self.__init__()
        self.last = f
        # The same bolt also appears past the first barrels. Only steer around
        # it at the initial camera stop, before the barrel soldiers have spawned.
        if soldiers:
            self.barrels = True
        if 0 <= cx <= 192 and not getattr(self, "barrels", False):
            for tx, ty, w, h, pal, _, tile in s.get("sprites") or ():
                if (pal, tile) == (4, 0x5D8A9A):
                    self.bolt = f, tx + cx + w // 2, ty + cy + h
        else:
            self.bolt = None
        if self.hold and f < self.hold[0]:
            return self.hold[1:]
        self.hold = None
        gauge = p.get("gauge_full") or 0
        # A spare cast covers a barrel charge after turning back. With just
        # the last bar for the ambush, keep advancing along the lower lane.
        if (not self.met and not soldiers and falling and gauge >= 2
                and me["mode"] == 2 and not me["vertical_offset"]
                and all(dx <= 0 and z < -55 for dx, z in falling)):
            key, label, duration = LEFT | DOWN, "向后绕开毒蛇落点", 4
        else:
            key, label, duration = self._act(f, me, snakes, soldiers, gauge, s, cx, cy)
        if duration > 1:
            self.hold = f + duration, key, label
        return key, label

    def _act(self, f, me, snakes, soldiers, gauge, s, cx, cy):
        mode, z = me["mode"], me["vertical_offset"]
        if self.move:
            start, side = self.move
            key = motion_key("46B", side, f - start)
            if key is not None and soldiers and mode not in (8, 9, 10, 11, 12):
                return key, "普通孔明落雷术", 1
            self.move = None
            self.ready = f + 5
        if self.vault is not None:
            age = f - self.vault
            if mode not in (8, 9, 10) and age < 88 and (z or age < 20):
                return RIGHT, "通过地刺", 4
            self.vault = None
        if z or mode != 2:
            return 0, "等落地或收招", 5 if soldiers and (z or mode in (8, 9, 10, 11, 12)) else 4
        if not soldiers and f < self.ready:
            return 0, "收扇", 3

        if not soldiers and not snakes:
            return self._cross(f, me, s, cx, cy)

        self.met = True

        def cost(target):
            dx, dy, state, height = target
            return abs(dx) + 3 * abs(dy) + (30 if soldiers and state == 0 else 0)

        dx, dy, state, _ = min(soldiers or snakes, key=cost)
        side, row = (LEFT if dx < 0 else RIGHT), (UP if dy < 0 else DOWN)
        distance, off = abs(dx), abs(dy)
        if soldiers:
            # Keep the last bar for the second pair. While both are dropping, casting
            # early spends gauge on their untargetable entry animation.
            close_pair = (len(soldiers) >= 2 and all(t[2] for t in soldiers)
                          and any(abs(t[0]) <= 210 for t in soldiers))
            charging = state == 3 and distance <= 170 and off <= 38
            if gauge and f >= self.cast:
                if close_pair and all(t[2] == 1 for t in soldiers):
                    return 0, "等伏兵落地", 2
                if close_pair or (gauge >= 2 and charging):
                    self.cast, self.move = f + 130, (f, side)
                    return motion_key("46B", side, 0), "普通孔明落雷术", 1
            if state == 3 and distance < 225 and off < 33:
                return side | C, "格挡冲锋", 5
            if distance > 88 or off > 15:
                return (side if distance > 80 else 0) | (row if off > 14 else 0), "对准木桶兵", 4
            if f < self.ready:
                return 0, "收扇", 3
        elif distance > 92 or off > 17:
            return (side if distance > 75 else 0) | (row if off > 13 else 0), "对准落地毒蛇", 4
        self.ready = f + 8
        return side | A, "五火神焰扇普通攻击", 3

    def _cross(self, f, me, s, cx, cy):
        x, y = me["world_x"], me["world_y"]
        # A column is drawn again every 16 frames. Recheck position between
        # pulses and never walk back toward a column that has passed us.
        if getattr(self, "bolt", None):
            seen, bx, by = self.bolt
            if f - seen <= 16 and 0 <= bx - x <= 180 and abs(by - y) <= 44:
                return DOWN, "下移绕开雷柱", 4
        # The diagonal row contains two adjacent, opposite-phase pins. Only the
        # tip aligned with our feet determines when to start a forward roll.
        pins = [(tx + cx + 8 - x, tile) for tx, ty, w, h, pal, _, tile in s.get("sprites") or ()
                if pal == 20 and w == 16 and 0x79EE00 <= tile < 0x79F160
                and abs(ty + cy + h - y) <= 10 and 15 <= tx + cx + 8 - x <= 85]
        if pins:
            distance, tile = min(pins)
            previous, self.spike = self.spike, (f, tile)
            if distance > 38:
                return RIGHT, "接近同线地刺", 1
            if tile != 0x79EF90 or previous != (f - 1, 0x79EF1C):
                return 0, "等同线地刺回落", 1
            self.vault, self.crossed = f, True
            return RIGHT | B, "前加跳穿过地刺", 3
        floor = 244 if not self.met and s['section_signal'] == 3 else 235
        return RIGHT | (DOWN if y < floor else 0), "沿下路进入古墓", 1 if self.crossed else 4
