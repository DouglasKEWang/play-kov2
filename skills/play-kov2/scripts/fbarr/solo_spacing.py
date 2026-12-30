"""Short, interruptible guard corrections from live lane measurements.

Use one instance per controlled seat. The solo caller decides when there
is enough evidence that no exact advice has applied to this run.
"""
if __package__:
    from . import reactions
    from .close_guard import SHIELD_SWING
    from .pgm import A, B, C, D, LEFT, RIGHT, UP, DOWN
else:
    import reactions
    from close_guard import SHIELD_SWING
    from pgm import A, B, C, D, LEFT, RIGHT, UP, DOWN


def _contacts(s, c, m, hero):
    """Only a visible, living combat slot can make a lane unsafe."""
    for enemy in s.get("enemies", ()):
        slot = enemy.get("slot")
        if type(slot) is not int or not 1 <= slot <= 8:
            continue
        i = 27 + slot
        body = m.get(i, {})
        if not c.get(i, {}).get("hp") or body.get("mode") not in (2, 3):
            continue
        if not all(type(body.get(k)) is int for k in ("world_x", "world_y", "vertical_offset")):
            continue
        dx = body["world_x"] - hero["world_x"]
        dy = body["world_y"] - hero["world_y"]
        if abs(dx) <= 168 and abs(dy) <= 56 and abs(body["vertical_offset"]) <= 90:
            yield dx, dy, body["mode"] == 3


def _shift(y, lanes):
    def cost(step):
        point = y + step
        if step and not 125 <= point <= 209:
            return float("inf")
        exposure = sum(max(0, 27 - abs(dy - step)) * (2 if attacking else 1)
                       for _, dy, attacking in lanes)
        return exposure + abs(point - 166) / 4

    better = min((-27, 27), key=cost)
    if cost(better) + 8 < cost(0):
        return better


class Spacing:
    def __init__(self, field=None):
        self.field = field
        self.vertical = None
        self.next_turn = 0
        self.hold = None
        self.next_block = 0
        self.step = self.last = None
        self.ready_at = 0

    def decide(self, f, s, c, m, key, *, role, uses, lock, guarded, seat=1):
        delayed, self.delayed = getattr(self, "delayed", None), None
        p = (s.get("players") or {}).get(seat) or {}
        a, me = c.get(35 + seat, {}), m.get(35 + seat, {})
        hp = a.get("hp")
        identified = (s.get("chapter") and role in (5, 13) and a.get("role") == role
                      and type(hp) is int and a.get("form") == role
                      and reactions.identified_players(s).get(seat, (None, None))[1] == role)
        if (not identified or not hp or uses or lock
                or any(s.get(i) for i in ("prompt", "transition", "position_suspended",
                                          "pause_combat", "horse_race"))
                or not reactions.ready(p) or type(p.get("lane_y")) is not int
                or me.get("vertical_offset") != 0 or me.get("mode") not in (2, 3)
                or not all(type(me.get(k)) is int for k in ("world_x", "world_y"))
                or key & (A | B | D)):
            self.step = None
            return
        if self.last != f - 1:
            self.step = None
            self.press = None
        self.last = f
        if (role == 13 and seat == 1 and guarded and (delayed or key & C and me["mode"] == 3)
                and s.get("chapter") == 2 and s.get("phase_byte") in (0, 6)
                and set(s["players"]) == {1} and p.get("weapon_id_hint") == "0x0242"
                and not s.get("boss") and not s.get("second_boss")):
            retry = self._retry(f, s, c, m, me, p, hp, key, delayed)
            if retry:
                return retry, "应变补挡刀兵"
        # An attempted C block during the normal attack can open inventory.
        if me["mode"] != 2:
            self.step = None
            self.press = None
            if guarded and key & C:
                return 0, "应变收招"
            return
        if (role == 13 and seat == 1 and not guarded and not key & C
                and (s["chapter"], s.get("phase_byte")) == (2, 2) and set(s["players"]) == {1}
                and p.get("lives_with_current") == 1 and p.get("weapon_id_hint") == "0x0242"
                and p.get("panel_closed") and p["lane_y"] >= 194 and s.get("sprites")
                and not s.get("boss") and not s.get("second_boss")
                and self._bank_swing(s, c, m, me)):
            self.step = self.hold = None
            return UP, "应变白河下沿错开慢斩"
        if self.step:
            start, target, health = self.step
            gap = target - me["world_y"]
            if f - start < 16 and hp == health and abs(gap) > 3:
                move = (UP if gap < 0 else DOWN), "应变让线"
                return self._unpin(f, s, c, m, me, hp, p, move, key)
            self.step = None
        move = self._visible(f, s, c, m, me, hp, p, key, role, guarded)
        if (not move and guarded and key in (LEFT | C, RIGHT | C) and seat == 1 and role == 13
                and (s.get("chapter"), s.get("phase_byte")) == (2, 5) and set(s["players"]) == {1}
                and p.get("weapon_id_hint") == "0x0242" and p.get("panel_closed") and s.get("sprites")
                and not s.get("boss") and not s.get("second_boss")):
            correction = self._repress(f, s, c, m, me, p, hp, key)
            if correction:
                return correction
        elif key & C:
            self.press = None
        if move is not None or guarded:
            return self._unpin(f, s, c, m, me, hp, p, move, key)
        return self._recent_attack(f, s, c, m, me, hp, key)

    @staticmethod
    def _bank_swing(s, c, m, me):
        """The long wind-up outlasts the short block. Step inward while still in reach."""
        for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
            slot = e.get("slot")
            if type(slot) is not int or not 1 <= slot <= 8 or e.get("shape") not in (0x47DD08, 0x47DFBE):
                continue
            foe, body = c.get(27+slot, {}), m.get(27+slot, {})
            if (foe.get("role") != 50 or not foe.get("hp") or body.get("mode") != 3
                    or body.get("vertical_offset") != 0
                    or not all(type(body.get(i)) is int for i in ("world_x", "world_y"))):
                continue
            dx = body["world_x"] - me["world_x"]
            if (4 <= abs(dx) <= 114 and 0 <= body["world_y"] - me["world_y"] <= 18
                    and reactions.face_left(s, e) == (dx > 0)):
                return True
        return False

    def _repress(self, f, s, c, m, me, p, hp, key):
        """Repeated C after a full guard can select an item during recovery."""
        prior, self.press = getattr(self, "press", None), None
        if prior and f == prior[0] + 1 and prior[1][-2:] == (hp, key):
            slot, role, life = prior[1][:3]
            foe = c.get(27 + slot, {})
            # A brief stance change is fine. Do not transfer a held key
            # to a replacement enemy or to a second exchange of blows.
            if foe.get("role") == role and foe.get("hp") == life:
                self.press = f, prior[1], prior[2] + 1
            return
        for enemy in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
            slot = enemy.get("slot")
            if type(slot) is not int or not 1 <= slot <= 8:
                continue
            foe, body = c.get(27 + slot, {}), m.get(27 + slot, {})
            role, life = foe.get("role"), foe.get("hp")
            if (role not in (53, 59) or not life or body.get("mode") != 3 or body.get("vertical_offset") != 0
                    or not all(type(body.get(k)) is int for k in ("world_x", "world_y"))):
                continue
            dx, dy = body["world_x"] - me["world_x"], body["world_y"] - me["world_y"]
            if (not 4 <= abs(dx) <= 132 or abs(dy) > 14 or (dx < 0) != bool(key & LEFT)
                    or reactions.face_left(s, enemy) != (dx > 0)):
                continue
            token = slot, role, life, hp, key
            if prior and prior[1] == token and prior[2] >= 12 and 1 < f - prior[0] <= 12:
                shape = enemy.get("shape")
                # The basic spear hit on a swordsman dealt at least five
                # in the observed exchanges. Avoid trading with a healthy one.
                if (role == 53 and shape == 0x4A0635 and 0 < life <= 5 and 28 <= abs(dx) <= 90
                        and abs(dy) <= 10 and reactions.face_left(s, p) == (dx < 0)):
                    self.press = prior
                    return A, "应变截击残血刀兵"
                if role == 59 and shape == 0x4E0737 or role == 53 and shape in (0x4A1939, 0x4A1BE9):
                    self.press = prior
                    return 0, "应变松开格挡，防止误开道具盘"
            self.press = f, token, 1
            return

    def _retry(self, f, s, c, m, me, p, hp, key, delayed):
        """A block suppressed during an attack has never reached the pad."""
        waiting = me["mode"] == 3 and key in (LEFT | C, RIGHT | C)
        if not waiting and (not delayed or key or me["mode"] != 2 or delayed[0] != f - 1):
            return
        for enemy in s.get("enemies", ()):
            slot, shape = enemy.get("slot"), enemy.get("shape")
            if type(slot) is not int or not 1 <= slot <= 8:
                continue
            foe, body = c.get(slot + 27, {}), m.get(slot + 27, {})
            blade = foe.get("role") == 53 and shape in (0x4A0635, 0x4A080A)
            if (not (blade or foe.get("role") == 59 and shape in SHIELD_SWING)
                    or not foe.get("hp") or body.get("mode") != 3 or body.get("vertical_offset") != 0
                    or not all(type(body.get(k)) is int for k in ("world_x", "world_y"))):
                continue
            dx = body["world_x"] - me["world_x"]
            if (not 4 <= abs(dx) <= (reactions.STYLES[p["character_id"]].melee_reach if blade else 132)
                    or abs(body["world_y"] - me["world_y"]) > 14 or not s.get("sprites")
                    or reactions.face_left(s, enemy) != (dx > 0)):
                continue
            side = (LEFT if dx < 0 else RIGHT) | C
            token = s["phase_byte"], slot, foe["role"], foe["hp"], hp, side
            if waiting and key == side:
                self.delayed = f, token, 0
                return
            if (not waiting and delayed[1] == token and delayed[2] < 8
                    and reactions.face_left(s, p) == (dx < 0)):
                # Continue this press only while the very same swing remains active.
                self.delayed = f, token, delayed[2] + 1
                return side

    def _street(self, f, s, c, m, key, busy):
        """Protect the last life through Xinye, then turn on Baihe archers."""
        p = (s.get("players") or {}).get(1)
        hero, body = c.get(36, {}), m.get(36, {})
        phase = s.get("phase_byte")
        if s.get("boss") or s.get("second_boss") or not hero.get("hp"):
            self.street_watch = False
            return
        if (busy or phase not in (2, 5) or not p or set(s["players"]) != {1}
                or p.get("character_id") != 5 or p.get("lives_with_current") != 1
                or hero.get("role") != 5 or hero.get("form") != 5 or hero["hp"] > 50
                or not reactions.ready(p) or f < getattr(self, "street_hit", 0)
                or body.get("mode") != 2 or body.get("vertical_offset") != 0
                or not all(type(body.get(k)) is int for k in ("world_x", "world_y"))
                or key & (B | C | D) or any(s.get(k) for k in ("prompt", "pause_combat",
                                                               "transition", "position_suspended", "horse_race"))):
            return
        left = reactions.face_left(s, p) if s.get("sprites") else None
        if left is None:
            return
        threats = []
        for i in range(28, 36):
            foe, target = c.get(i, {}), m.get(i, {})
            kind, action = foe.get("role"), target.get("mode")
            if (not foe.get("hp") or kind not in (59, 60) or action not in (2, 3)
                    or target.get("vertical_offset") != 0
                    or not all(type(target.get(k)) is int for k in ("world_x", "world_y"))):
                continue
            dx = target["world_x"] - body["world_x"]
            dy = target["world_y"] - body["world_y"]
            if abs(dx) < 152 and abs(dy) <= 18 and (action == 3 or (dx < 0) != left):
                if phase == 5 and kind == 59 and action == 3 and abs(dx) >= 75 and 140 <= body["world_y"] <= 205:
                    self.street_watch = True
                if phase == 5 or kind == 60:
                    threats.append(dx)
        if threats and getattr(self, "street_watch", False):
            self.street_hit = f + 8
            return A | (LEFT if min(threats, key=abs) < 0 else RIGHT), "应变回身截击弓手" if phase == 2 else "应变截击街道追兵"

    def intercept(self, f, s, c, m, key, *, busy):
        """On the last life, interrupt a charge before walking to a chest."""
        if s.get("chapter") == 2:
            return self._street(f, s, c, m, key, busy)
        self.street_watch = False
        p, hero, body = (s.get("players") or {}).get(1), c.get(36, {}), m.get(36, {})
        if (busy or key & (B | C | D) or f < getattr(self, "next_hit", 0)
                or (s.get("chapter"), s.get("phase_byte")) != (3, 0)
                or set(s.get("players") or {}) != {1}
                or not reactions.ready(p) or p.get("character_id") != 5 or p.get("lives_with_current") != 1
                or hero.get("role") != 5 or hero.get("form") != 5 or not hero.get("hp")
                or body.get("mode") != 2 or body.get("vertical_offset") != 0
                or any(s.get(k) for k in ("prompt", "transition", "position_suspended", "pause_combat",
                                          "boss", "second_boss", "horse_race"))
                or not all(type(body.get(k)) is int for k in ("world_x", "world_y"))):
            return
        left = reactions.face_left(s, p) if s.get("sprites") else None
        if left is None:
            return
        strikes = []
        for i in range(28, 36):
            foe, target = c.get(i, {}), m.get(i, {})
            if (foe.get("role") != 54 or not foe.get("hp") or target.get("mode") not in (1, 2, 3, 6, 8)
                    or not all(type(target.get(k)) is int for k in ("world_x", "world_y"))):
                continue
            dx, dy = target["world_x"] - body["world_x"], target["world_y"] - body["world_y"]
            if abs(dx) <= 153 and abs(dy) <= 18 and (target["mode"] == 3 or left != (dx < 0)):
                strikes.append(dx)
        if strikes:
            self.next_hit = f + 8
            return A | (LEFT if min(strikes, key=abs) < 0 else RIGHT), "应变转身截击"

    def _visible(self, f, s, c, m, me, hp, p, key, role, guarded):
        if f < self.ready_at or guarded and not key & C:
            return
        lanes = list(_contacts(s, c, m, me))
        if not any(atk and abs(x) <= 135 and abs(y) <= 15 for x, y, atk in lanes):
            return
        # A long spear can keep a one-sided line under control.
        if role == 13 and len({x < 0 for x, y, _ in lanes if abs(y) <= 15}) < 2:
            return
        if guarded and key & C and len(lanes) < 2:
            left = reactions.face_left(s, p) if s.get("sprites") else None
            if left is not None and left != bool(key & LEFT):
                return key & ~C, "应变转身"
            return
        shift = _shift(p["lane_y"], lanes)
        if shift:
            self.step = f, me["world_y"] + shift, hp
            self.ready_at = f + 41
            return UP if shift < 0 else DOWN, "应变让线"

    def _unpin(self, f, s, c, m, me, hp, p, move, key):
        """Turn away from a blocked dodge only when the other side is clear."""
        pad = move[0] if move else key
        prev, self.vertical = self.vertical, None
        if pad not in (UP, DOWN) or s.get("boss") or s.get("second_boss"):
            return move
        y = me["world_y"]
        first = prev[0] if prev and prev[1:] == (f - 1, pad, y, hp) else f
        self.vertical = first, f, pad, y, hp
        if f - first < 5 or f < self.next_turn:
            return move
        step = 27 if pad == UP else -27
        if not 125 <= p["lane_y"] + step <= 210:
            return move
        # Require actual pressure. Do not step through a second attack.
        threats = [dy for dx, dy, attack in _contacts(s, c, m, me)
                   if attack and abs(dx) < 145 and abs(dy) <= 16]
        if not threats or any(abs(dy) > 4 and step * dy > 0 for dy in threats):
            return move
        self.step = f, y + step, hp
        self.ready_at, self.next_turn = f + 41, f + 44
        self.vertical = None
        return (UP if step < 0 else DOWN), "应变遇阻换侧"

    def _recent_attack(self, f, s, c, m, me, hp, key):
        """A recently visible soldier can start an attack at the edge of the screen."""
        prior, self.hold = self.hold, None
        field, camera = self.field, s.get("camera") or {}
        if (not field or field.frame != f or not (prior or field.missing) or key & C
                or not all(type(camera.get(k)) is int for k in ("x", "y"))):
            return
        if prior:
            last, scene, slot, target, side, until, life, foe_hp = prior
            foe, body = c.get(slot, {}), m.get(slot, {})
            if (f == last + 1 and f < until and hp == life and field.scene == scene and slot in field.seen
                    and foe.get("role") == target and 0 < (foe.get("hp") or 0) <= foe_hp
                    and body.get("mode") == 3 and body.get("vertical_offset") == 0
                    and all(type(body.get(k)) is int for k in ("world_x", "world_y"))
                    and abs(body["world_x"] - me["world_x"]) <= 135
                    and abs(body["world_y"] - me["world_y"]) <= 18
                    and (body["world_x"] < me["world_x"]) == (side == LEFT)):
                self.hold = f, scene, slot, target, side, until, hp, foe["hp"]
                return side | C, "应变遮挡格挡"
        if f < self.next_block:
            return
        for slot, x in field.missing.items():
            old = field.seen.get(slot)
            foe, body = c.get(slot, {}), m.get(slot, {})
            if (not old or not 0 < f - old[2] <= 18 or old[0] != foe.get("role")
                    or not 0 < (foe.get("hp") or 0) <= old[1]
                    or body.get("mode") != 3 or body.get("vertical_offset") != 0
                    or not all(type(body.get(i)) is int for i in ("world_x", "world_y"))):
                continue
            dx = body["world_x"] - me["world_x"]
            dy = body["world_y"] - me["world_y"]
            if 4 <= abs(dx) <= 114 and abs(dy) <= 14 and -28 <= x - camera["x"] <= 475:
                side = LEFT if dx < 0 else RIGHT
                self.hold = f, field.scene, slot, old[0], side, f + 12, hp, foe["hp"]
                self.next_block = f + 26
                return side | C, "应变遮挡格挡"
