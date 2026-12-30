"""按席位判断一次离地内是否还要追加 B。只接受读数与最终执行的按键。"""
from dataclasses import dataclass

if __package__:
    from .boss_guard import NAMES as BOSS_ROLES
    from .pgm import A, B, C, UP, DOWN, LEFT, RIGHT
    from .reactions import PLAYER_ROLES, incoming, ready
else:
    from boss_guard import NAMES as BOSS_ROLES
    from pgm import A, B, C, UP, DOWN, LEFT, RIGHT
    from reactions import PLAYER_ROLES, incoming, ready


# Battle roles, not portrait indices. A carried item or floor drop is not worn.
NATIVE = frozenset((4, 6, 13, 15, 17))
CLOUD = "0x0276"
RAM, RIDER, CROWD = "冲车", "骑兵冲刺", "两侧夹击"
DIRECTIONS = UP | DOWN | LEFT | RIGHT


def _capable(role, p):
    gear = p.get("equipment_candidates") or ()
    return role in NATIVE or (len(gear) == 1 and gear[0].get("slot") == 1
                              and gear[0].get("id") == CLOUD and gear[0].get("count") == 1)


def _player(p, role, paused, airborne):
    # A jump can put both the sprite and the player's HUD estimate off-screen.
    # Only a tracked, confirmed flight may survive the missing observation.
    if not p:
        return airborne
    char = p.get("character_id")
    return (type(char) is int and 0 <= char < len(PLAYER_ROLES)
            and PLAYER_ROLES[char] == role and _capable(role, p)
            and not p.get("form_hint") and not p.get("pose_hint") and not p.get("open_panel")
            and p.get("panel_closed", True)
            and (not paused or (airborne and not p.get("position_valid"))))


def _clear(keys, *, spear_cart=False):
    # Changing direction can store 46, 28, 82 or 236 after release.
    if len(keys) < 6 or keys[-1] & ~DIRECTIONS:
        return False
    if not any(keys[-6:]):
        # A short horizontal reversal can still trigger 猛龙出闸 after nine
        # neutral frames. Let the existing guard take over at the deadline.
        if spear_cart and any(k & LEFT for k in keys[-12:]) and any(k & RIGHT for k in keys[-12:]):
            return False
        return True
    seen = 0
    for key in keys:
        seen |= key & DIRECTIONS
    return not ((seen & LEFT and seen & RIGHT) or (seen & UP and seen & DOWN)
                or (seen & DOWN and seen & (LEFT | RIGHT)))


def _foes(s, combat, motion, me, *, lane=22):
    """Only live foes associated with actual scene objects, relative to our feet."""
    visible = {e["slot"] + 27 for e in (*s.get("enemies", ()), *s.get("edge_attacks", ()))
               if type(e.get("slot")) is int and 1 <= e["slot"] <= 8 and not e.get("is_boss")}
    for slot in visible:
        actor, body = combat.get(slot, {}), motion.get(slot, {})
        # A boss bar may appear after the attacking sprite. Keep named bosses
        # and the summoned wooden soldier on their dedicated defense paths.
        role = actor.get("role")
        if (not actor.get("hp") or role in (None, 0, 52) or role in BOSS_ROLES
                or body.get("mode") not in (2, 3, 6) or body.get("vertical_offset") != 0
                or type(body.get("world_x")) is not int or type(body.get("world_y")) is not int):
            continue
        dx = body["world_x"] - me["world_x"]
        dy = body["world_y"] - me["world_y"]
        if abs(dx) <= 144 and abs(dy) <= lane:
            yield dx, dy, body["mode"] in (3, 6)


def _covered(s, combat, motion, me, foes, others, guarding):
    """Yield a possible first crowd jump to close support, never to a label."""
    defenders = []
    for i in others:
        key = guarding.get(i)
        if key not in (LEFT | C, RIGHT | C):
            continue
        p = s.get("players", {}).get(i)
        a, m = combat.get(35+i, {}), motion.get(35+i, {})
        char = (p or {}).get("character_id")
        if (not ready(p) or type(char) is not int or not 0 <= char < len(PLAYER_ROLES)
                or a.get("role") != PLAYER_ROLES[char] or a.get("form") != PLAYER_ROLES[char]
                or not a.get("hp") or m.get("vertical_offset") != 0 or m.get("mode") not in (2, 3)
                or type(m.get("world_x")) is not int or type(m.get("world_y")) is not int):
            continue
        x = m["world_x"] - me["world_x"]
        y = m["world_y"] - me["world_y"]
        if abs(y) <= 22 and ((x > 0 and key & RIGHT) or (x < 0 and key & LEFT)):
            defenders.append((x, y))
    attacks = [(x, y) for x, y, attack in foes if attack and abs(x) <= 110]
    return bool(attacks) and all(
        any((0 < x < dx or dx < x < 0) and abs(dy - y) <= 22 for x, y in defenders)
        for dx, dy in attacks)


def _trapped_spear(role, p, hp, foes):
    """A vertical jump puts the last spear back between both close attackers."""
    if (role != 13 or p.get("lives_with_current") != 1 or p.get("weapon_id_hint") != "0x0243"
            or p.get("gauge_full") != 0 or not 8 < hp <= 24):
        return False
    for sign in (1, -1):
        near = [attacking for dx, dy, attacking in foes if 0 < sign*dx <= 28 and abs(dy) <= 12]
        if (len(near) >= 2 and any(near)
                and any(-110 <= sign*dx < 0 and abs(dy) <= 16 for dx, dy, _ in foes)):
            return True
    return False


def _step(s, me, foes, current):
    """Step away from a flanking pack while the landing lane is still occupied."""
    y = (s.get("camera") or {}).get("y")
    if type(y) is not int:
        return None
    y = me["world_y"] - y
    near = [dy for dx, dy, _ in foes if abs(dx) <= 120]
    if len(near) < 2 or min(map(abs, near)) >= 26:
        return None
    if current in (0, DOWN) and y <= 201 and max(near) <= 0:
        return DOWN
    if current in (0, UP) and y >= 123 and min(near) >= 0:
        return UP
    return None


def _risk(s, threats, me, foes, *, airborne=False, preparing=False, reason=None, speed=0):
    # The player's rendered feet can disappear above the screen. The motion
    # packet keeps the ground lane even then.
    cam = s.get("camera") or {}
    if type(cam.get("x")) is int and type(cam.get("y")) is int:
        x, y = me["world_x"] - cam["x"], me["world_y"] - cam["y"]
        nearest = None
        for t in threats:
            if abs(y - t.lane) > t.width or (not airborne and reason != t.kind):
                continue
            distance = (t.front - x) * (1 if t.leftward else -1)
            if t.kind == RAM:
                # A long cart is still crossing after its nose has passed.
                long = t.warning == 112
                if -(220 if long else 95) <= distance <= 136:
                    nearest = distance if nearest is None else min(nearest, distance)
            if t.kind == RIDER:
                towards = speed if t.leftward else -speed
                if (airborne and 0 <= distance <= 130) or (towards >= 4 and 86 <= distance <= 140):
                    return RIDER
        # Never enable a late jump because a second cart enters another lane.
        # A nearer cart already crossing the feet takes priority over a far one.
        if nearest is not None:
            if airborne:
                return RAM
            return RAM if nearest >= (40 if preparing else 76) else None
    if airborne:
        if (any(abs(x) <= 110 and attack for x, _, attack in foes)
                or sum(abs(x) <= 90 for x, _, _ in foes) >= 2):
            return CROWD
    elif reason in (None, "近身迎击") and any(attack and abs(x) <= 110 for x, _, attack in foes):
        if any(-110 <= x < 0 for x, _, _ in foes) and any(0 < x <= 110 for x, _, _ in foes):
            return CROWD
    return None


@dataclass
class Flight:
    role: int
    hp: int
    since: int
    reason: str
    lives: int | None = None
    sent: int = -1
    count: int = 0
    pending: bool = False
    z: int = 0
    velocity: int = 0
    landed: int = -1
    step: int = 0


class Evasion:
    """Observe after Defense.poll. Always call finish with the executed masks."""
    def __init__(self):
        self.frame = self.room = None
        self._flight = {}
        self._recent = {}
        self._x = {}
        self._until = {}
        self._requests = None
        self.stats = dict(started=0, takeoff=0, second=0, third=0, landed=0,
                          hit=0, cancelled=0, missed=0, release=0)

    @property
    def active(self):
        return frozenset(self._flight)

    def _stop(self, seat, key=None):
        if key:
            self.stats[key] += 1
        self._flight.pop(seat, None)
        self._until[seat] = self.frame + 60

    def poll(self, f, s, combat, motion, *, managed, eligible, guard, guarding=None, cover=False):
        room = tuple(s.get(k) for k in ("chapter", "chapter_signal", "phase_byte"))
        blocked = any(s.get(k) for k in ("transition", "prompt", "position_suspended", "horse_race"))
        if self.frame != f - 1 or self.room != room or self._requests is not None or blocked:
            self._flight.clear()
            self._recent.clear()
            self._x.clear()
            self._until.clear()
        self.frame, self.room, self._requests = f, room, {}
        seats = {i for i in managed if type(i) is int and 1 <= i <= 4}
        for i in self._recent.keys() - seats:
            self._recent.pop(i)
            self._x.pop(i, None)
            self._until.pop(i, None)
            self._flight.pop(i, None)
        if blocked:
            return {}
        threats = tuple(incoming(s))
        for i in seats:
            keys = self._recent.setdefault(i, [])
            p = s.get("players", {}).get(i) or {}
            a, m = combat.get(35+i, {}), motion.get(35+i, {})
            x, z, role = m.get("world_x"), m.get("vertical_offset"), a.get("role")
            old = self._x.get(i)
            self._x[i] = x
            jump = self._flight.get(i)
            airborne = bool(jump and jump.count and type(z) is int and z < 0)
            if jump and role == jump.role and type(a.get("hp")) is int and a["hp"] < jump.hp:
                self._stop(i, "hit")
                continue
            lives = p.get("lives_with_current")
            if jump and type(lives) is int:
                if lives <= 0 or (jump.lives is not None and lives != jump.lives):
                    self._stop(i, "cancelled")
                    continue
                jump.lives = lives
            defending = i in guard.bursting or i in guard.air.reasons
            valid = (type(x) is int and type(m.get("world_y")) is int and type(z) is int
                     and type(a.get("hp")) is int and a["hp"] > 0 and a.get("form") == role
                     and type(role) is int and _player(p, role, s.get("pause_combat"), airborne))
            if i not in eligible or defending or not valid:
                if jump:
                    # A guard may take over on the landing frame. Count
                    # the observed touchdown without issuing another pad.
                    landed = (defending and valid and p.get("position_valid") and m.get("mode") == 2
                              and jump.role == role and f - jump.since <= 145 and jump.count
                              and jump.z < 0 and z == 0 and jump.landed < 0)
                    self._stop(i, "landed" if landed else "cancelled")
                continue
            if m.get("mode") != 2 or (jump and (jump.role != role or f - jump.since > 145)):
                if jump:
                    self._stop(i, "cancelled")
                continue
            if jump and jump.count and (z == 0 or jump.landed >= 0):
                if jump.landed < 0:
                    self.stats["landed"] += 1
                    jump.landed = f
                if (jump.reason == CROWD and ready(p) and not z and f - jump.landed < 18
                        and not guard.reasons.get(i)):
                    key = _step(s, m, _foes(s, combat, motion, m, lane=52), jump.step)
                    if key:
                        jump.step = key
                        self._requests[i] = key, "落地后向空侧错线"
                        continue
                self._stop(i)
                continue
            if jump and jump.sent >= 0:
                dz = z - jump.z
                if jump.pending:
                    rising = dz < 0 and (jump.velocity >= 0 or dz <= jump.velocity - 3)
                    if z < 0 and (not jump.count or rising):
                        jump.pending = False
                        self.stats[("takeoff", "second", "third")[jump.count]] += 1
                        jump.count += 1
                    elif f - jump.sent > 9:
                        self._stop(i, "missed")
                        continue
                jump.z, jump.velocity = z, dz
                if not jump.pending and jump.count < 3 and f - jump.sent >= 24 and z < -18:
                    why = _risk(s, threats, m, list(_foes(s, combat, motion, m)), airborne=True)
                    if why:
                        self._requests[i] = B, f"{why}仍在落点，空中第{jump.count+1}跳"
                        continue
                self._requests[i] = 0, "松开 B，观察离地与落点"
                continue
            if z != 0 or not ready(p) or f < self._until.get(i, -1):
                if jump:
                    self._stop(i, "cancelled")
                continue
            foes = list(_foes(s, combat, motion, m))
            why = _risk(s, threats, m, foes, preparing=bool(jump),
                        reason=guard.reasons.get(i), speed=x-old if isinstance(old, int) else 0)
            if why == CROWD and guarding and _covered(
                    s, combat, motion, m, foes, seats - {i} - self.active, guarding):
                why = None
            if not why or (jump and (why != jump.reason or f - jump.since > 6)):
                if jump:
                    self._stop(i, "cancelled")
                continue
            # Respect a real guard input and its release before attempting B.
            if not jump and why == RAM and any(k in (LEFT | C, RIGHT | C) for k in keys[-6:]):
                continue
            if not jump:
                self._flight[i] = Flight(role, a["hp"], f, why, lives=lives)
            spear_cart = role == 13 and why == RAM and p.get("gauge_full") in (1, 2, 3, 4, 5)
            if not _clear(keys, spear_cart=spear_cart):
                self._requests[i] = 0, "先松开方向，避免误出耗气招"
                self.stats["release"] += 1
            elif (cover and why == CROWD and not keys[-1] and _trapped_spear(role, p, a["hp"], foes)
                  and all(not combat.get(slot, {}).get("hp") for slot in range(36, 40) if slot != 35+i)
                  and not s.get("boss") and not s.get("second_boss")):
                self._stop(i)
                self._requests[i] = A | B, "枪前两兵贴身且退路被堵，用一次 A+B 解围"
            else:
                self._requests[i] = B, f"{why}逼近，原地起跳"
        return dict(self._requests)

    def finish(self, pads):
        requested = self._requests or {}
        for i, keys in self._recent.items():
            key = pads[i-1] if i <= len(pads) else None
            if type(key) is not int:
                keys.clear()
            else:
                keys.append(key)
                del keys[:-18]
            if i not in requested:
                continue
            if key != requested[i][0]:
                self._stop(i, "cancelled")
            elif key == B:
                jump = self._flight[i]
                if not jump.count:
                    self.stats["started"] += 1
                jump.sent, jump.pending = self.frame, True
        self._requests = None
