"""Solo blood Zhao Yun: spend the Azure Dragon only after supply and a clear launch."""
if __package__:
    from .live_huarong import _Seal
    from .live_throw import bag, positioned, standing
    from .live_moves import motion_key
    from .live_zhoutai import MILITIA, NAVAL, supports
    from .pgm import B, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left, ready
else:
    from live_huarong import _Seal
    from live_throw import bag, positioned, standing
    from live_moves import motion_key
    from live_zhoutai import MILITIA, NAVAL, supports
    from pgm import B, DOWN, LEFT, RIGHT, UP
    from reactions import face_left, ready


AZURE = "0x0212"


def _survivor(s, combat, motion):
    party, panel = s.get("players") or {}, s.get("boss") or {}
    p, me, enemy = party.get(2) or {}, combat.get(37, {}), combat.get(28, {})
    if (s.get("chapter") != 5 or s.get("chapter_signal") != 7 or s.get("phase_byte") != 0
            or s.get("section_signal") not in (1, 2) or set(party) != {2}
            or not isinstance(panel, dict) or panel.get("name") != "周泰" or panel.get("slot") not in (None, 1)
            or any(s.get(key) for key in ("prompt", "transition", "exit_hint", "position_suspended",
                                          "second_boss", "chests"))
            or p.get("character_id") != 11 or p.get("weapon_id_hint") != "0x0243"
            or p.get("lives_with_current") != 1 or p.get("form_hint")
            or me.get("role") != 13 or me.get("form") != 13 or not me.get("hp")
            or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
            or enemy.get("role") != 36 or enemy.get("form") != 36 or (enemy.get("hp") or 0) <= 1
            or not positioned(motion.get(37, {})) or not positioned(motion.get(28, {}))):
        return
    return p


def _clear(combat, motion):
    me = motion[37]
    for k in range(29, 36):
        other, body = combat.get(k, {}), motion.get(k, {})
        if not other.get("hp") or other.get("role") not in (53, 60):
            continue
        if not positioned(body):
            return False
        if (body["mode"] == 3 and abs(body["world_x"] - me["world_x"]) <= 220
                and abs(body["world_y"] - me["world_y"]) <= 32):
            return False
    return not any(abs(x) < 240 and abs(y) <= 32 for _, x, y in supports(combat, motion))


class GateDragon:
    def __init__(self):
        self.wheel = self.order = self.previous = None
        self.confirmed = self.attempted = False
        self.next_cast = self.next_leap = -1
        self.leap = None
        self.spent = False
        self.step = None
        self.next_step = -1
        self.retreat = None
        self.withdrew = False
        self.arc = self.slip = None

    def _dive(self, f, combat, motion, dx, dy, p):
        # The landing has started only if height is decreasing. A distant arc
        # and the rising half of the same attack need no forced response.
        me, foe = motion[37], motion[28]
        old = self.arc
        self.arc = (f, foe["vertical_offset"]) if foe["mode"] == 3 else None
        if self.slip:
            start, left, cross, life = self.slip
            if f-start < 8 and left == (dx < 0) and combat[37]["hp"] == life and standing(p, me):
                return cross, "血赵云提前错开周泰落点"
            self.slip = None
            return 0, "重新确认周泰落点"
        if (old and old[0] == f-1 and self.arc and old[1] < self.arc[1]
                and -125 <= self.arc[1] <= -40 and 40 <= abs(dx) <= 145 and abs(dy) <= 24
                and standing(p, me)):
            cross = UP if me["world_y"] > 223 or (dy >= 0 and me["world_y"] > 184) else DOWN
            self.slip = f, dx < 0, cross, combat[37]["hp"]
            return cross, "血赵云提前错开周泰落点"

    def _withdraw(self, f, combat, motion, dx, dy, p):
        # At the end of a launch, avoid walking straight into two returning
        # troops on the same side. Do not hold movement through a hit.
        me, foe = motion[37], motion[28]
        if self.retreat:
            start, left, key, life = self.retreat
            if (f-start < 24 and left == (dx < 0) and standing(p, me)
                    and combat[37]["hp"] == life):
                return key, "血赵云斜退避开回场敌兵"
            self.retreat = None
            return 0, "血赵云撤离后松开方向"
        if (self.withdrew or not standing(p, me) or abs(dy) > 24 or abs(dx) < 180
                or foe["mode"] != 8 or foe["vertical_offset"] > -50):
            return
        line = [(x, y) for k, x, y in supports(combat, motion)
                if combat[k].get("form") == 53 and x*dx > 0 and abs(x) >= 220]
        if len(line) >= 2 and any(abs(y) < 20 for x, y in line):
            vertical = UP if me["world_y"] > 205 else DOWN
            key = vertical | (RIGHT if dx < 0 else LEFT)
            self.retreat = f, dx < 0, key, combat[37]["hp"]
            self.withdrew = True
            return key, "血赵云斜退避开回场敌兵"

    def _together(self, f, combat, motion, dx, dy, p):
        # A second attacker can close the recovery gap after a frontal block.
        # Step off their shared line while both feet stay on the ground.
        if self.step:
            start, side, key, health = self.step
            if combat[37]["hp"] == health and side == (dx < 0) and f-start < 20 and standing(p, motion[37]):
                if key & (LEFT | RIGHT):
                    return key, "血赵云斜向拉开与后方来兵的距离"
                return key, "血赵云错开周泰和同侧敌兵"
            self.step = None
            self.next_step = f + 12
            return 0, "停止侧移，重新确认敌兵位置"
        me, boss = motion[37], motion[28]
        # Once off the hook line, a quick return toward the boss can put
        # the spear back in a rear attack. Keep the lateral component.
        troops = list(supports(combat, motion))
        if (len(troops) == 1 and f >= max(self.next_step, self.next_leap) and standing(p, me)
                and 14 <= abs(dy) <= 24 and 25 <= abs(dx) <= 100
                and boss["mode"] == 3 and not boss["vertical_offset"]
                and any(x * dx < 0 and abs(x) <= 220 and abs(y) <= 24
                        and combat[k].get("form") == 53 and motion[k]["mode"] == 3
                        and not motion[k]["vertical_offset"] for k, x, y in troops)):
            key = (UP if dy > 0 else DOWN) | (RIGHT if dx > 0 else LEFT)
            self.step = f, dx < 0, key, combat[37]["hp"]
            return key, "血赵云斜向拉开与后方来兵的距离"
        if (f >= self.next_step and standing(p, me) and abs(dy) <= 24 and 180 <= abs(dx) <= 280
                and boss["mode"] == 3 and not boss["vertical_offset"]
                and any(x * dx > 0 and abs(x) < min(abs(dx), 220) and abs(y) <= 20
                        and combat[k].get("form") == 53 and motion[k]["mode"] == 3
                        and not motion[k]["vertical_offset"] for k, x, y in supports(combat, motion))):
            vertical = UP if me["world_y"] > 205 else DOWN
            self.step = f, dx < 0, vertical, combat[37]["hp"]
            return vertical, "血赵云错开周泰和同侧敌兵"

    def _opposite(self, f, combat, motion, dx, p):
        # Zhou Tai can leave the viewport. The opposite foot soldier can
        # strike before a missing panel slot returns. Jump away from the cut.
        me = motion[37]
        if self.leap:
            start, k, direction, health = self.leap
            actor = combat.get(k, {})
            if (combat[37]["hp"] != health or actor.get("role") != 53 or actor.get("form") != 53
                    or not actor.get("hp") or f-start >= 20):
                self.leap = None
                self.next_leap = f + 11
                return 0, "血赵云松开跳跃方向"
            return (B if f-start < 2 else direction), "血赵云斜跳避开另一侧来兵"
        if (f < self.next_leap or not standing(p, me) or abs(dx) < 300
                or motion[28]["mode"] not in (3, 8)):
            return
        for k, x, y in supports(combat, motion):
            actor, troop = combat[k], motion[k]
            if (actor.get("form") == 53 and x*dx < 0 and troop["mode"] == 3
                    and not troop["vertical_offset"] and 35 <= abs(x) <= 145 and abs(y) <= 25):
                cross = UP if me["world_y"] > 223 or (y >= 0 and me["world_y"] > 184) else DOWN
                self.leap = f, k, cross | (LEFT if x > 0 else RIGHT), combat[37]["hp"]
                return B, "血赵云起跳避开另一侧来兵"

    def poll(self, f, s, combat, motion, *, busy=False):
        # Re-read roster and feet every tick, even while selecting an item.
        p = _survivor(s, combat, motion)
        if self.previous is not None and self.previous != f - 1:
            self.order = self.wheel = self.leap = self.step = self.retreat = self.slip = self.arc = None
        self.previous = f
        if not p or busy:
            self.order = self.wheel = self.leap = self.step = self.retreat = self.slip = self.arc = None
            if s.get("transition") or s.get("exit_hint") or s.get("chapter") != 5 or s.get("phase_byte") != 0:
                self.confirmed = self.spent = False
            return
        feet, foe = motion[37], motion[28]
        dx, dy = foe["world_x"] - feet["world_x"], foe["world_y"] - feet["world_y"]
        gap, mode, z = abs(dx), foe["mode"], foe["vertical_offset"]
        effects = s.get("effects") or {}
        active = (effects.get("artifact_counters") or {}).get(AZURE)
        if not self.attempted:
            if (s["boss"].get("slot") != 1 or s.get("pause_combat") or effects.get("shared_status_ticks")
                    or active or not p.get("panel_closed") or not standing(p, feet) or not ready(p)
                    or p.get("gauge_full") != 0 or gap < 190 or mode != 8 or z > -55):
                return
            stock = bag(p) or {}
            if stock.get(AZURE) != 1 or stock.get(NAVAL) or stock.get(MILITIA) or not _clear(combat, motion):
                return
            self.wheel, self.attempted = _Seal(f, AZURE, 1, once=True), True
        if self.wheel:
            key = self.wheel.poll(f, s, 2, p, feet)
            if self.wheel.done:
                stock = bag(p)
                self.confirmed = bool(self.wheel.sent is not None and active and stock is not None
                                      and not stock.get(AZURE))
                self.wheel = None
            return key, "周泰被挑远，血赵云核对青龙神器"
        if not active and self.confirmed:
            self.confirmed, self.spent = False, True
        bars = p.get("gauge_full")
        if (self.spent and not active and bars == 0 and p.get("panel_closed")
                and not p.get("open_panel") and not s.get("pause_combat")):
            if s.get("section_signal") == 1:
                self.leap = self.step = None
                dodge = self._dive(f, combat, motion, dx, dy, p)
                if dodge is not None:
                    self.retreat = None
                    return dodge
                return self._withdraw(f, combat, motion, dx, dy, p)
            self.retreat = self.slip = self.arc = None
            sweep = None if self.leap else self._together(f, combat, motion, dx, dy, p)
            return sweep if sweep is not None else self._opposite(f, combat, motion, dx, p)
        self.leap = self.step = self.retreat = self.slip = self.arc = None
        if (not self.confirmed or type(bars) is not int or not 1 <= bars <= 5 or s.get("pause_combat")
                or not p.get("panel_closed") or p.get("open_panel") or s["boss"].get("slot") != 1):
            self.order = None
            return
        side = LEFT if dx < 0 else RIGHT
        if self.order:
            start, move, turn, health = self.order
            key = motion_key(move, turn, f - start)
            if key is not None:
                if (combat[37]["hp"] != health or turn != side or abs(dy) > 25
                        or (move == "46B" and (gap > 120 or bars < 3))):
                    self.order = None
                    return 0, "周泰脱离，停止发招"
                return key, "血赵云猛龙出闸" if move == "46B" else "血赵云日月双华"
            self.order = None
        if not standing(p, feet) or not ready(p) or f < self.next_cast:
            return 0, "青龙神器生效，等待收招"
        left = face_left(s, p) if s.get("sprites") else None
        if left is None:
            return
        intercept = mode == 3 and not z and gap > 125 and abs(dy) < 18
        if left != (dx < 0) and gap >= 12:
            return side, "血赵云转向周泰"
        if intercept or (gap <= 100 and abs(dy) <= 18 and -65 <= z <= 0 and bars >= 3):
            move = "236B" if intercept else "46B"
            self.order = f, move, side, combat[37]["hp"]
            self.next_cast = f + 25
            return motion_key(move, side, 0), "血赵云日月双华" if intercept else "血赵云猛龙出闸"
        y = DOWN if dy > 6 else UP if dy < -6 else 0
        if mode == 8 and gap > 160 and not z:
            return y, "周泰倒地，先对准落点"
        return y | (side if gap > 52 else 0), "青龙神器生效，对准周泰脚线"
