"""China 204 N live practice. 1P 普通貂蝉, 2P 普通庞统, stop after the two weapon checks."""
if __package__:
    from . import duo, live_duo, live_items as items, xinye
    from .live_water import move
    from .pgm import A, B, DOWN, LEFT, RIGHT, UP
else:
    import duo
    import live_duo
    import live_items as items
    import xinye
    from live_water import move
    from pgm import A, B, DOWN, LEFT, RIGHT, UP

STEPS = (duo.TITLE + duo.ROSTER + duo.JOIN + ((4, "right", "left"), (20,))
         + ((4, "", "left"), (20,)) * 4 + ((204,),) + duo.TO_BATTLE)
CHECKS = {
    1856: duo.CHECKS[1856], 1916: duo.CHECKS[1916],
    2234: (0x33de0977, "two-players"),
    2354: (0xeb34238d, "diaochan-pangtong"),
    2558: (0xbc9a977d, "confirm"),
    4479: (0x66a48f5e, "battle"),
}
DAGGER, KNIFE = "0x024F", "0x0253"
WEAPONS = {DAGGER: (1, xinye.DAGGER), KNIFE: (2, xinye.KNIFE)}


def held(p, code):
    """A ground sprite or a partial inventory read is not a receipt."""
    return bool(p and p.get("item_candidates") and p.get("inventory_slot_count") is not None
                and items.capacity(p, code) and items.quantity(p, code))


def grounded(m):
    return m.get("mode") == 2 and m.get("vertical_offset") == 0


class GroundJumps:
    """Count completed, stationary ground jumps, never B presses or elapsed air time."""

    def __init__(self):
        self.landed = self.stable = 0
        self.last = self.press = None
        self.flying = False
        self.note = ""

    def poll(self, f, m):
        self.note = ""
        if self.last is not None and f != self.last + 1:
            self.__init__()
        self.last = f
        if self.landed == 3:
            return 0  # The scripted fall through the roof is not a fourth jump.
        z = m.get("vertical_offset")
        if not grounded(m):
            self.stable = 0
            if z is not None and z < 0 and self.press is not None and m.get("mode") == 2:
                self.flying = True
            elif z is None or m.get("mode") != 2 or z > 0:
                self.flying = False
                self.press = None
            return 0
        self.stable += 1
        if self.flying:
            self.landed += 1
            self.flying = False
            self.press = None
            self.note = f"普通貂蝉第{self.landed}跳落地"
            return 0
        if self.press is not None:
            if f - self.press < 3:
                return B
            if f - self.press >= 16:
                self.press = None  # Input ignored. Never count it as a landing.
                self.stable = 0
            return 0
        if self.stable >= (3 if self.landed else 9):
            self.press = f
            self.note = f"普通貂蝉在洞口站稳，第{self.landed+1}次原地起跳"
            return B
        return 0


class WeaponPair(live_duo.Controller):
    roster = {1: (6, 6), 2: (7, 8)}
    names = ("普通貂蝉", "普通庞统")
    moves = ("普通貂蝉下前 A", "普通庞统指地成钢")

    def __init__(self, route="roof"):
        super().__init__(route)
        self.eagle = self.hole = self.clear = self.cart = None
        self.chase = self.dismount = self.attack = None
        self.jumps = GroundJumps()
        self.seen_room = False
        self.dodging_entry = False
        self.finished = None
        self.receipts = {}
        self.last_offset = None

    def _act(self, note, one=0, two=0):
        self._release()
        self.label = self.route_note = note
        return one, two

    def _attack(self, f, s, p, i, e, targets):
        # In the street wave, closing the gap can make Pang Tong walk
        # unguarded through the spears. Cover the left while Diaochan attacks.
        if (i == 2 and s.get("chapter") == 2 and s.get("phase_byte") == 0
                and s.get("section_signal") == 1 and len(targets) >= 4
                and not s.get("boss") and not any(t["is_boss"] for t in targets)):
            self.route_note = "长枪兵夹击，普通庞统向左边走边打"
            return (LEFT if p["center_x"] > 100 else 0) | (A if f % 8 < 4 else 0), "普通庞统掩护左侧"
        return super()._attack(f, s, p, i, e, targets)

    def _xinye(self, f, s, combat, pair, motion=None):
        keys = super()._xinye(f, s, combat, pair, motion)
        if self.roof_at is None or keys is None:
            return keys

        def enter(i):
            # Either seat can arrive first. Use the feet, not a changing sprite
            # width, to stay clear of the wall at the left lip of the alley.
            m = (motion or {}).get(35 + i)
            if (not m or m.get("mode") == 1 or m.get("world_x") is None
                    or not live_duo.alive(i, s["players"].get(i), combat, self.roster)):
                return 0
            dx = 605 - m["world_x"]
            return UP if abs(dx) <= 5 else RIGHT if dx > 0 else LEFT

        return enter(1), enter(2)

    def _pickup(self, f, s, code):
        i, name = WEAPONS[code]
        p = s["players"].get(i)
        drop = next((d for d in s["drops"] if d.get("item_id") == code
                     and d.get("center_x") is not None and d.get("lane_y") is not None), None)
        if not drop or not live_duo.ready(p) or not items.capacity(p, code):
            return self._act(f"等待核对{name}掉落与背包")
        if self.chase is None:
            self.chase = f
        key = items.pickup(p, drop, (f - self.chase) // 4 + i)
        return self._act(f"{i}P 靠近拾取{name}", key if i == 1 else 0, key if i == 2 else 0)

    def _intercept(self, f, s, m):
        if self.eagle is None:
            cx = (s.get("camera") or {}).get("x")
            if (cx is None or not grounded(m) or not 388 <= m["world_x"] - cx <= 438
                    or not 146 <= m["world_y"] <= 178):
                return
            # Stop scrolling the camera when the first eagle enters from the
            # left. Its ground shadow has another palette.
            bird = max((x + w // 2 for x, y, w, h, pal, flip, shape in s["sprites"]
                        if y < 65 and pal == 25 and not flip and shape >> 16 == 0x54), default=None)
            if bird is None or bird > 194:
                return
            if bird < 172:
                return self._act("两人停步，等第一只鹰飞近")
            self.eagle = f
        age = f - self.eagle
        if age > 310:
            self.finished = "第一只鹰已过，未确认普通貂蝉背包中的血匕首"
            return self._act(self.finished)
        if age < 42:
            key = 0
            if age < 10 and m["world_y"] < 186:
                key = DOWN
            elif 10 <= age < 12:
                key = LEFT
            elif 28 <= age < 32 and grounded(m):
                key = B
            elif 38 <= age < 42 and (m.get("vertical_offset") or 0) < 0:
                key = A
            return self._act("普通貂蝉迎第一只鹰起跳攻击，普通庞统让位", key)
        if not grounded(m):
            return self._act("普通貂蝉等落地或收招后取血匕首")
        return self._pickup(f, s, DAGGER)

    def _open_hole(self, f, s, m, partner, targets):
        if self.hole is None:
            if not (targets and grounded(m) and 1210 <= m["world_x"] <= 1260
                    and 165 <= m["world_y"] <= 221 and partner["world_x"] >= 1200):
                return
            self.hole = f
        age = f - self.hole
        if age > 440:
            self.finished = "屋顶未确认进入密室，停止本次双武器练习"
            return self._act(self.finished)
        cover = (RIGHT if partner["world_x"] < 1310 else 0) | (A if age % 8 < 4 else 0)
        dx, dy = 1150 - m["world_x"], 190 - m["world_y"]
        if self.jumps.landed == 3:
            return self._act("已完成三次落地，等屋顶密室切场", 0, cover)
        if abs(dx) > 5 or abs(dy) > 4:
            self.jumps = GroundJumps()
            side = 0 if abs(dx) <= 4 else RIGHT if dx > 0 else LEFT
            step = 0 if abs(dy) <= 3 else DOWN if dy > 0 else UP
            return self._act("普通貂蝉对准屋顶破洞，普通庞统掩护", (side | step) if grounded(m) else 0, cover)
        key = self.jumps.poll(f, m)
        return self._act(self.jumps.note or "洞口等待普通貂蝉站稳", key, cover)

    def _room(self, f, targets, one, two):
        self.seen_room = True
        if targets:
            self.clear = None
            return
        if self.clear is None:
            self.clear = f
        if f - self.clear >= 57:
            def exit_key(m):
                dx = 245 - m["world_x"]
                return DOWN if abs(dx) < 28 else RIGHT if dx > 0 else LEFT
            return self._act("密室清兵后双人居中向下离开", exit_key(one), exit_key(two))

    def _cart(self, f, s, m):
        if self.cart is None:
            self.cart = f
        if f - self.cart > 480:
            self.finished = "出密室后未确认普通庞统背包中的巫刀"
            return self._act(self.finished)
        if self.chase is not None or any(d.get("item_id") == KNIFE for d in s["drops"]):
            return self._pickup(f, s, KNIFE)
        if self.dismount is None:
            if not (grounded(m) and m["world_y"] >= 228 and
                    any(pal == 6 and shape == 0x7842D4 for x, y, w, h, pal, flip, shape in s["sprites"])):
                return self._act("确认街道弩车与两席着地")
            self.dismount = f
        if f - self.dismount < 24:
            return self._act("等出场动作结束")
        if self.attack is None:
            if m["world_y"] > 180:
                return self._act("普通庞统先向上对准弩车，避开木箱", 0, UP)
            self.attack = f
        age = f - self.attack
        if age < 120:
            return self._act("普通庞统向左打弩车", 0, LEFT | (A if age % 8 < 4 else 0))
        return self._pickup(f, s, KNIFE)

    def decide(self, f, s, combat, motion):
        self.last_offset = motion.get(36, {}).get("vertical_offset")
        if (s.get("chapter") != 1 or s.get("section_signal") != 1 or
                self.last_frame is None or f != self.last_frame + 1):
            self.dodging_entry = False
        if self.finished:
            return self._act(self.finished)
        if ((s.get("chapter") or 0) > 2 or
                (s.get("chapter") == 2 and (s.get("boss") or s.get("prompt") == "river_route"))):
            self.finished = "新野拾取窗口已过，未确认目标武器"
            return self._act(self.finished)
        return super().decide(f, s, combat, motion)

    def _ordinary(self, f, s, combat, pair, targets, avoid, motion):
        # This pair is still on the landing lane during the entry jump.
        # Split above it before FirstBottle starts the run-up in section 2.
        boss = motion.get(28, {})
        if (s.get("chapter") == 1 and s.get("section_signal") == 1
                and (s.get("boss") or {}).get("name") == "夏侯惇"
                and combat.get(28, {}).get("role") == 29 and boss.get("mode") == 1
                and (self.dodging_entry or (boss.get("vertical_offset") or 0) < 0)):
            self.dodging_entry = True

            def sidestep(i, x):
                m = motion.get(35 + i)
                if not m or not live_duo.alive(i, s["players"].get(i), combat, self.roster):
                    return 0
                return move(m, x, boss["world_y"] - 52)

            return self._act("避开夏侯惇落点，普通庞统留出冲撞距离", sidestep(1, 1680), sidestep(2, 1800))
        if s.get("chapter") == 2 and s["phase_byte"] in (4, 5, 8):
            phase, section = s["phase_byte"], s["section_signal"]
            p = s["players"]
            one, two = motion.get(36), motion.get(37)
            valid = all(actor and all(actor.get(k) is not None for k in
                                      ("mode", "vertical_offset", "world_x", "world_y"))
                        for actor in (one, two))
            if not valid or not all(live_duo.alive(i, p.get(i), combat, self.roster) for i in (1, 2)):
                return self._act("等双人位置与动作读数")
            for code, (seat, name) in WEAPONS.items():
                if code not in self.receipts and held(p[seat], code):
                    self.receipts[code] = f
                    self.chase = None
            if all(held(p[i], code) for code, (i, _) in WEAPONS.items()):
                self.finished = "双武器练习完成，普通貂蝉背包确认血匕首，普通庞统背包确认巫刀"
                return self._act(self.finished)
            if KNIFE in self.receipts:
                self.finished = ("地面练习完成，普通庞统背包确认巫刀，已放弃屋顶血匕首"
                                 if self.xinye == "armory" else "普通庞统已取巫刀，未同时确认普通貂蝉的血匕首")
                return self._act(self.finished)
            keys = None
            if phase == 4 and section == 1 and DAGGER not in self.receipts:
                keys = self._intercept(f, s, one)
            elif phase == 4 and section == 2:
                keys = self._open_hole(f, s, one, two, targets)
            elif phase == 8:
                keys = self._room(f, targets, one, two)
            elif phase == 5 and self.seen_room:
                keys = self._cart(f, s, two)
            elif phase == 5 and any(d.get("item_id") == KNIFE for d in s["drops"]):
                keys = self._pickup(f, s, KNIFE)
            if keys is not None:
                return keys
        return super()._ordinary(f, s, combat, pair, targets, avoid, motion)
