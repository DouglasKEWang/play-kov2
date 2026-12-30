"""Ordinary Zhuge Liang, alone in Sun Quan's hall with his own fire fan."""
if __package__:
    from .live_huarong import _Seal
    from .live_throw import bag, positioned
    from .pgm import A, DOWN, LEFT, RIGHT, UP
else:
    from live_huarong import _Seal
    from live_throw import bag, positioned
    from pgm import A, DOWN, LEFT, RIGHT, UP


SWORD, FAN, BOOK, LORE = "0x0248", "0x024C", "0x0225", "0x0228"
TITLES = {FAN: "换上五火神焰扇", BOOK: "用孙子兵法增伤", LORE: "用道家密本拦孙权"}
# Durations of the four parts of one 236A. Shorten the input when both
# opponents overlap, leave room to turn when chasing the boss alone.
WIND = {"wall": (3, 3, 4, 4), "crowd": (2, 2, 2, 2), "turn": (2, 3, 3, 4),
        "lift": (3, 3, 4, 4), "close": (2, 2, 3, 3), "finish": (2, 3, 3, 4)}


class SunFan:
    def __init__(self):
        self.wheel = self.stance = self.last = None
        self.arc = False
        self.peak = self.before = 0
        self.keys = ()

    def poll(self, f, s, combat, motion):
        players, bar = s.get("players") or {}, s.get("boss") or {}
        p = players.get(1) or {}
        me, boss = motion.get(36, {}), motion.get(28, {})
        hero, enemy = combat.get(36, {}), combat.get(28, {})
        if (s.get("chapter") != 5 or s.get("chapter_signal") != 7 or s.get("phase_byte") != 3
                or s.get("section_signal") not in (6, 7) or set(players) != {1}
                or p.get("character_id") != 5 or p.get("lives_with_current") != 1
                or p.get("weapon_id_hint") not in (SWORD, FAN) or p.get("gauge_full") != 0
                or hero.get("role") != 5 or hero.get("form") != 5 or not hero.get("hp")
                or any(combat.get(k, {}).get("hp") for k in (37, 38, 39))
                or bar.get("slot") not in (None, 1) or bar.get("name") != "孙权" or bar.get("hp_width") != 1408
                or enemy.get("role") != 9 or enemy.get("form") != 9
                or not 1 < (enemy.get("hp") or 0) <= bar["hp_width"]
                or any(combat.get(k, {}).get("role") == 9 and combat[k].get("hp") for k in range(29, 36))
                or not positioned(me) or not positioned(boss) or boss["mode"] == 1
                or any(s.get(k) for k in ("prompt", "transition", "position_suspended", "second_boss"))):
            return
        if self.last is not None and f != self.last + 1:
            self.__init__()
        self.last = f
        if self.stance is None:
            stock = bag(p) or {}
            if (bar.get("slot") != 1 or s["section_signal"] != 6 or s.get("pause_combat") or me["mode"] != 2
                    or me["vertical_offset"] or p["weapon_id_hint"] != SWORD
                    or p.get("hud_item_id") != FAN or p.get("open_panel")
                    or not all(stock.get(k) == 1 for k in TITLES)):
                return
            self.stance = "prepare"
        if self.stance == "prepare":
            order = self._equip(f, s, p, me)
            if order is not None or self.stance == "prepare":
                return order
        if (p["weapon_id_hint"] != FAN or p.get("open_panel")
                or s.get("pause_combat") and p.get("clipped_edge") not in ("right", "bottom")):
            self.keys = ()
            return
        if self.keys:
            key, *self.keys = self.keys
            return key, self.label
        cats = [motion.get(k, {}) for k in range(29, 36)
                if combat.get(k, {}).get("role") == 69 and combat[k].get("hp")]
        if not all(positioned(b) for b in cats):
            return
        return self._fight(me, boss, cats, enemy["hp"], bar["hp_width"], (s.get("camera") or {}).get("x"))

    def _equip(self, f, s, p, me):
        stock = bag(p)
        if self.wheel:
            if not self.wheel.done:
                return self.wheel.poll(f, s, 1, p, me), "孔明" + TITLES[self.wheel.code]
            if (not stock or stock.get(self.wheel.code)
                    or self.wheel.code == FAN and p["weapon_id_hint"] != FAN):
                return
            self.wheel = None
        if p["weapon_id_hint"] == FAN and stock and not stock.get(BOOK) and not stock.get(LORE):
            self.stance = "pass"
            return
        if stock and me["mode"] == 2 and not me["vertical_offset"] and not s.get("pause_combat"):
            code = FAN if p["weapon_id_hint"] == SWORD else BOOK if stock.get(BOOK) else LORE
            if stock.get(code) == 1:
                self.wheel = _Seal(f, code, 1, once=True)
                return self.wheel.poll(f, s, 1, p, me), "孔明" + TITLES[code]

    def _hold(self, keys, label):
        self.keys, self.label = keys[1:], label
        return keys[0], label

    def _wind(self, side, stance, label="孔明迎风掸尘追击孙权"):
        a, b, c, d = WIND[stance]
        return self._hold((DOWN,) * a + (DOWN | side,) * b + (side | A,) * c + (0,) * d, label)

    def _fight(self, me, boss, cats, hp, full, camera):
        x, y, mode = me["world_x"], me["world_y"], me["mode"]
        dx, dy = boss["world_x"] - x, boss["world_y"] - y
        dist, gap = abs(dx), abs(dy)
        side, step = RIGHT if dx > 0 else LEFT, DOWN if dy > 0 else UP
        state, z = boss["mode"], boss["vertical_offset"]
        down, crossed = state == 8, mode == 6 and state == 8 and z < 0
        corner = type(camera) is int and boss["world_x"] - camera >= 416 and boss["world_y"] > 226
        # Keep the normal planner until the dash has actually crossed his swing.
        if self.stance == "pass":
            if not (mode == 6 and state == 3 and 60 <= dx < 150 and cats and gap < 20):
                return
            self.stance = "press"
        elif self.stance == "press" and corner and down and not cats and y > 205:
            self.stance = "wall"
        elif self.stance == "wall" and crossed and dx < 0 and cats:
            self.stance = "crowd"
        elif self.stance == "crowd" and crossed and dx > 0 and not cats:
            self.stance = "turn"
        elif self.stance == "turn" and corner and dx > 0 and any(b["world_x"] < x for b in cats):
            self.stance = "cover"
        elif self.stance == "cover" and not cats:
            self.stance = "juggle"
        elif self.stance == "juggle":
            self.arc |= z < -75
            if self.arc and down and not z and hp * 4 <= full:
                self.stance = "lift"
        elif self.stance == "lift" and down and z < 0 and hp * 8 <= full:
            self.stance, self.before = "close", hp
        elif self.stance == "close":
            self.peak = max(self.peak, self.before - hp)
            self.before = hp
            if down and z < 0 and hp <= self.peak:
                self.stance = "finish"
        if mode not in (2, 3, 6) or me["vertical_offset"]:
            return self._hold((0,) * 6, "孔明等落地再追击")
        if self.stance == "cover":
            for b in cats:
                if (b["mode"] not in (1, 8) and abs(b["world_x"] - x) < 135 and abs(b["world_y"] - y) < 27):
                    return self._wind(RIGHT if b["world_x"] > x else LEFT, "turn", "孔明回身迎风掸尘拦猛兽")
        wall = self.stance == "wall"
        reach, lane = (80, 13) if wall or self.stance not in WIND else (135, 24)
        if self.stance in WIND and dist < (128 if wall else reach) and gap < 24:
            if self.stance == "lift" and down and z < -3:
                return self._hold((side | A,) * 3 + (0,) * 4, "孔明点扇接空中的孙权")
            return self._wind(side, self.stance)
        if mode != 2:
            return self._hold((0,) * 3, "孔明收招")
        if self.stance in ("wall", "turn", "cover") and state == 3 and dist < 245 and gap < 44:
            return self._hold((DOWN if boss["world_y"] < 202 else UP,) * 5, "孔明离开孙权进攻线")
        if gap > lane or dist > reach:
            key = (step if gap > lane else 0) | (side if dist > reach else 0)
            return self._hold((key,) * 4, "孔明跟进扇距")
        return self._hold((side | A,) * 3 + (0,) * 4, "孔明点扇压孙权落地")
