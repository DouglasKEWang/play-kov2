"""Wu route, one surviving fan against the crane. The upper lane is electrified."""
if __package__:
    from .live_crane_loot import CraneLoot
    from .solo_zuoci import _talisman
    from .live_huarong import _Seal
    from .live_moves import motion_key
    from .live_throw import WATER, bag, positioned, standing
    from .live_tomb_pair import TombPair, _COVER
    from .pgm import A, B, C, LEFT, RIGHT, UP, DOWN
else:
    from live_crane_loot import CraneLoot
    from solo_zuoci import _talisman
    from live_huarong import _Seal
    from live_moves import motion_key
    from live_throw import WATER, bag, positioned, standing
    from live_tomb_pair import TombPair, _COVER
    from pgm import A, B, C, LEFT, RIGHT, UP, DOWN


def last_fan(s, combat, motion, phase):
    if ((s.get("chapter"), s.get("chapter_signal"), s.get("phase_byte")) != (6, 6, phase)
            or s.get("section_signal") not in (4, 5)
            or any(s.get(t) for t in ("prompt", "transition", "position_suspended"))
            or set(s.get("players") or {}) != {1}):
        return False
    p = s["players"][1] or {}
    hero = combat.get(36, {})
    return (p.get("character_id") == 5 and not p.get("form_hint") and p.get("weapon_id_hint") == "0x024C"
            and p.get("lives_with_current") == 1 and hero.get("role") == 5 and hero.get("form") == 5
            and type(hero.get("hp")) is int and hero["hp"] > 0 and positioned(motion.get(36, {}))
            and not any(combat.get(i, {}).get("hp") for i in (37, 38, 39)))


def _target(s, combat, motion):
    if (not last_fan(s, combat, motion, 2) or s.get("second_boss")
            or (s.get("boss") or {}).get("name") not in (None, "左慈")):
        return
    crane = escort = None
    for k in range(28, 36):
        item = combat.get(k, {})
        if not item.get("hp"):
            continue
        if not positioned(motion.get(k, {})) or item.get("form") != item.get("role"):
            return
        if item.get("role") == 44 and crane is None and 1 < item["hp"] <= 704:
            crane = k
        elif item.get("role") == 65 and escort is None:
            escort = k
        else:
            return
    if crane is not None:
        return crane, escort


class FanExit:
    """Find the centre of the right opening even if a talisman changes the directions."""
    def __init__(self):
        self.check = CraneLoot()
        self.last = self.before = self.food = self.order = None
        self.directions = {}
        self.tested_at = None
        self.swapped = self.active = False

    def poll(self, f, s, c, m):
        if (not last_fan(s, c, m, 2) or s.get("boss") or s.get("second_boss")
                or s.get("enemies") != [] or s.get("edge_attacks") or s.get("hit_lanes")
                or type(s.get("timer_hint")) is not int or not 0 <= s["timer_hint"] <= 11
                or s["players"][1].get("open_panel") or s.get("pause_combat")):
            return
        if self.last != f - 1:
            self.__init__()
        self.last = f
        if not self.check._retreat(f, s, c, m):
            return
        me, p = m[36], s["players"][1]
        x, y = me["world_x"], me["world_y"]
        marked = _talisman(s, p)
        if self.before is None:
            self.before = c[36]["hp"]
        cam = s.get("camera") or {}
        world = all(type(cam.get(k)) is int for k in ("x", "y"))
        drops = [d for d in s.get("drops") or () if world and
                 all(type(d.get(k)) is int for k in ("center_x", "lane_y"))]
        refill = next((d for d in drops if d.get("kind") == "seal_refill"), None)
        stocked = c[36]["hp"] > self.before or c[36]["hp"] >= 78
        # A grey Xiahou Dun seal is still in the pack. Count a refill only
        # once it becomes usable. Do not cross the room on a short clock.
        restore = (stocked and s["timer_hint"] >= 6 and (bag(p) or {}).get("0x0230") == 0)
        if restore and refill:
            self.order = f, cam["x"] + refill["center_x"], cam["y"] + refill["lane_y"]
        if not self.active:
            if not marked and not self.order and not (x > 1790 and (y < 175 or y > 218)):
                return
            self.active = True
        # The talisman rises with the sprite, away from the ground lane.
        if not marked and not me["vertical_offset"]:
            self.tested_at, self.swapped = None, False
        elif self.tested_at is not None and 1 <= f - self.tested_at < 14 and me["vertical_offset"] < 0:
            # A alone just made the hero jump. In this instance B is the
            # pickup button. Never try a second B until the feet are down.
            self.swapped = True
        if me["mode"] != 2 or me["vertical_offset"]:
            self.directions.clear()
            return 0, "等孔明恢复行动再离墓"
        if not marked:
            self.directions.clear()
        # If we cannot see food at the top of the screen, the lower part of
        # the room may be clipped. Move into view before trying any pickup.
        search = s["timer_hint"] >= 5 and not stocked and x < 1730
        if restore and self.order and f - self.order[0] <= 16:
            _, tx, ty = self.order
            if abs(tx - x) <= 10 and abs(ty - y) <= 5:
                self.directions.clear()
                return self._pick(f, marked, refill), "取军令状，核实夏侯惇令回补"
            return self._walk(f, x, y, tx, ty, marked, 10, 5), "吃过补给，靠近军令状"
        if search and world:
            meal = next((d for d in drops if d.get("kind") == "food"
                         and d.get("observed_heal_pixels") == 38), None)
            if meal:
                self.food = f, cam["x"] + meal["center_x"], cam["y"] + meal["lane_y"]
            if self.food and f - self.food[0] <= 16:
                _, tx, ty = self.food
                if abs(tx - x) <= 13 and abs(ty - y) <= 7:
                    self.directions.clear()
                    return self._pick(f, marked, meal), "只捡确认在脚边的补给"
                return self._walk(f, x, y, tx, ty, marked), "孔明先取左慈掉落的补给"
        ty = 217 if search and x < 1650 else 187
        return self._walk(f, x, y, x + 64, ty, marked), "回到右门中线，按实际移动方向出墓"

    def _pick(self, f, marked, item):
        if not item or f % 4 >= 2:
            return 0
        if marked and self.swapped:
            return B
        if marked:
            self.tested_at = f
        return A

    def _walk(self, f, x, y, tx, ty, marked, radius=13, margin=6):
        key = 0
        for axis, now, gap, tolerance, forward, backward in (
                (0, x, tx - x, radius, RIGHT, LEFT), (1, y, ty - y, margin, DOWN, UP)):
            if abs(gap) <= tolerance:
                self.directions.pop(axis, None)
                continue
            sign = 1 if gap > 0 else -1
            if marked:
                # Test each axis against actual foot movement. A yellow
                # marker alone does not identify which controls changed.
                start, foot, wanted, flipped = self.directions.get(axis, (f, now, sign, False))
                if wanted != sign:
                    start, foot, wanted = f, now, sign
                if f - start >= 10:
                    if (now - foot) * wanted <= 0:
                        flipped = not flipped
                    start, foot = f, now
                self.directions[axis] = start, foot, wanted, flipped
                if flipped:
                    sign *= -1
            key |= forward if sign > 0 else backward
        return key


class FanCrane:
    def __init__(self):
        self.exit = FanExit()
        self.duel = TombPair()
        self.duel.line = _COVER
        self.last = self.move = self.wheel = self.lure = self.air = None
        self.wait = -1
        self.cleared = self.drink = False

    def poll(self, f, s, combat, motion, *, busy=False):
        pair = None if busy else _target(s, combat, motion)
        if not pair:
            self.last = None
            if not busy:
                if not hasattr(getattr(self, "exit", None), "order"):
                    self.exit = FanExit()
                return self.exit.poll(f, s, combat, motion)
            return
        slot, escort = pair
        if self.last != f - 1 or self.duel.slot != slot or not hasattr(self, "air"):
            self.__init__()
            self.duel.slot = slot
        self.last = f
        p, me, foe = s["players"][1], motion[36], motion[slot]
        if not self.cleared and escort is not None:
            return self._soldier(f, s, p, me, motion[escort])
        self.cleared = True
        self.move = None
        duel = self.duel
        duel.shield.observe(f, s, combat, motion)
        if self.wheel:
            order = self.wheel
            key = order.poll(f, s, 1, p, me)
            if order.done:
                self.wheel = None
                self.wait = f + 13
            duel.prev[1] = key
            return key, "核对普通孔明的神龙古水"
        if f < self.wait:
            duel.prev[1] = 0
            return 0, "等待收招"
        dx = foe["world_x"] - me["world_x"]
        dy = foe["world_y"] - me["world_y"]
        bar = p.get("gauge_full")
        if (bar == 0 and 1 not in duel.moves and not p.get("open_panel")):
            pack = bag(p)
            if (not self.drink and standing(p, me) and not s.get("pause_combat")
                    and pack and pack.get(WATER) == 1 and foe["mode"] in (2, 8, 12)
                    and (abs(dx) > 162 or abs(dy) > 42)):
                self.drink = True
                self.wheel = _Seal(f, WATER, 1, once=True)
                duel.prev[1] = 0
                return 0, "左慈飞离或被击退，孔明零气选神龙古水"
            if pack is not None and not pack.get(WATER):
                if (not self.air and not self.lure and escort is None
                        and me["mode"] == 2 and foe["mode"] == 8):
                    self.air = _JumpStrike(f, combat[36]["hp"])
                if self.air:
                    step = self.air.poll(f, s, me, foe, dx, dy, combat[slot]["hp"], combat[36]["hp"])
                    if step is not None:
                        duel.prev[1] = step[0]
                        return step
                    self.air = None
                    self.lure = _Lure(f)
                if self.lure and type(s.get("tomb_lightning")) is int:
                    step = self.lure.poll(f, s, p, me, dx, combat[slot]["hp"])
                    if step is not None:
                        duel.prev[1] = step[0]
                        return step
        else:
            self.lure = self.air = None
        # Reuse the fan side of the two-player defense, including the final
        # direction and gauge check before the B edge. No second pad is sent.
        step = duel._seat(f, s, combat, motion, 1)
        duel.prev[1] = step[0]
        return step

    def _soldier(self, f, s, p, me, body):
        if self.move:
            start, direction = self.move
            key = motion_key("236A", direction, f-start)
            if key is not None and me["mode"] not in (8, 9, 10, 11, 12):
                return key, "迎风掸尘先打同场木桶兵"
            self.move = None
            self.wait = f + 3
        if f < self.wait or not standing(p, me) or s.get("pause_combat"):
            return 0, "等收招再对齐木桶兵"
        x = me["world_x"]
        dx = body["world_x"] - x
        dy = body["world_y"] - me["world_y"]
        side, lane = LEFT if dx < 0 else RIGHT, UP if dy < 0 else DOWN
        if abs(dy) > 18:
            return (LEFT if x > 1710 else 0) | lane, "离开右墙，对准木桶兵脚线"
        if abs(dy) > 15:
            return lane | (side if abs(dx) > 98 else 0), "调整木桶兵脚线"
        if abs(dx) > 114:
            return side, "靠近木桶兵"
        self.move = f, side
        return motion_key("236A", side, 0), "迎风掸尘先打同场木桶兵"


class _JumpStrike:
    """Close the lane on the floor, then swing once at the measured height."""

    def __init__(self, f, hp):
        self.health, self.last_hit = hp, f
        self.jump = self.swung = self.previous = None
        self.airborne = False

    def poll(self, f, s, me, foe, dx, dy, hp, health):
        if self.previous is not None and hp < self.previous:
            self.last_hit = f
        self.previous = hp
        mode, z = me["mode"], me["vertical_offset"]
        if mode in (8, 9, 10, 11, 12):
            self.jump = None
            return 0, "孔明受击，停止跳攻"
        if s.get("pause_combat"):
            return 0, "等对话或暂停结束"
        if self.jump is not None:
            age = f - self.jump
            self.airborne |= z < 0
            if age < 2:
                return B, "原地起跳"
            if age < 79 and (z or (not self.airborne and age < 14)):
                if self.swung is None and z <= -56:
                    self.swung = f
                if self.swung is not None and f - self.swung < 4:
                    return A, "孔明跳到鹤身高度，普通攻击"
                return 0, "等跳攻高度或落地"
            self.jump = None
        if mode != 2 or z:
            return 0, "确认落地再追左慈"
        if health < self.health or f - self.last_hit > 200:
            return
        side = LEFT if dx < 0 else RIGHT
        if (foe["mode"] == 3 and abs(dy) < 23 and abs(dx) < 168
                and foe["vertical_offset"] >= -70):
            return side | C, "近身低飞，面向左慈格挡"
        if abs(dy) > 16:
            return (UP if dy < 0 else DOWN) | (side if abs(dx) > 95 else 0), "对准左慈脚线"
        if abs(dx) > 88:
            return side, "接近左慈再起跳"
        self.jump, self.swung, self.airborne = f, None, False
        return B, "原地起跳"


class _Lure:
    """While the crane is active, draw the map's lightning off the top strip."""

    def __init__(self, f):
        self.previous = self.flash = self.hp = None
        self.last_hit = f

    def poll(self, f, s, p, me, dx, hp):
        if self.hp is not None and hp < self.hp:
            self.last_hit = f
        self.hp = hp
        if f - self.last_hit > 500:
            return
        if not standing(p, me) or s.get("pause_combat"):
            return 0, "等孔明恢复行动"
        meter = s["tomb_lightning"]
        if self.previous == 0 and meter == 100:
            self.flash = f
        self.previous = meter
        x, y = me["world_x"], me["world_y"]
        if self.flash is not None and f-self.flash < 72:
            if f-self.flash <= 40:
                return 0, "机关触发，先松开方向"
            return DOWN if y < 206 else 0, "向下引开后续雷柱"
        row = UP if y > 170 else DOWN if y < 154 else 0
        if not 1351 <= x <= 1473:
            return (LEFT if x > 1473 else RIGHT) | row, "靠近古墓后侧引雷区"
        if row:
            return row, "对准引雷区"
        return (LEFT if dx < 0 else RIGHT) | C, "孔明面向左慈格挡，等机关触发"
