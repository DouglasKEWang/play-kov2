"""Frame-sensitive defense for one to four local China M204 players.

Only game observations come in and pad masks come out. No emulator handles,
sleeping, filesystem access or look-ahead in the policy.
"""
from dataclasses import dataclass

if __package__:
    from .pgm import UP, DOWN, LEFT, RIGHT, C
    from .boss_guard import BossGuard
    from .landing import AirGuard
    from .close_guard import CloseGuard
    from .breakout import Breakout
    from .defense import ROLES
else:
    from pgm import UP, DOWN, LEFT, RIGHT, C
    from boss_guard import BossGuard
    from landing import AirGuard
    from close_guard import CloseGuard
    from breakout import Breakout
    from defense import ROLES


# HUD character IDs and battle roles use different numbering after 貂蝉.
PLAYER_ROLES = tuple(sorted(ROLES))


def identified_players(state):
    result = {}
    for seat, player in state.get("players", {}).items():
        char = (player or {}).get("character_id")
        if (type(seat) is int and 1 <= seat <= 4 and type(char) is int
                and 0 <= char < len(PLAYER_ROLES)):
            result[seat] = (char, PLAYER_ROLES[char])
    return result


@dataclass(frozen=True)
class Cue:
    # Empirical distances, not collision boxes. The group is a host-defined ID.
    range_x: int
    lane: int
    hold: int
    reason: str


# Xiahou Dun only. Group 6 remains observation-only: no tested response
# prevented damage at the throw animation in the calibration run.
XIAHOU = {
    1: Cue(220, 18, 28, "旋转进攻，换线"),
    2: Cue(180, 14, 21, "正面接近"),
    3: Cue(40, 12, 21, "近身起手，格挡"),
    4: Cue(190, 18, 28, "远处起手，换线"),
    5: Cue(140, 18, 28, "连续攻击，换线"),
}
GUARD = LEFT | C, RIGHT | C
# On the return fight the second player may still be running into the lane
# when the rush starts. Track entry into range until the attack ends.
REMATCH_RUSH = Cue(270, 18, 60, "夏侯惇再战远冲，提前让开")
REMATCH_LEAP = Cue(180, 18, 42, "夏侯惇再战起跳，保持错线")


def face_left(state, actor):
    idx = actor.get("sprite_index")
    if type(idx) is not int or not 0 <= idx < len(state["sprites"]):
        return None
    return bool(state["sprites"][idx][5] & 1)


def ready(p):
    return (p and p.get("position_valid") and not p.get("form_hint")
            and not p.get("open_panel") and not p.get("pose_hint")
            and (p.get("hp_pixels") or 0) > 0 and (p.get("lives_with_current", 1) or 0) > 0)


@dataclass(frozen=True)
class Threat:
    kind: str
    front: int
    lane: int
    leftward: bool
    width: int
    warning: int
    cart_width: int = 0

    def distance(self, hero):
        if abs(self.lane - hero["lane_y"]) > self.width:
            return None
        ahead = self.front - hero["center_x"]
        return ahead if self.leftward else -ahead


# Only released arrows, moving rams and mounted thrusts. Spent flames,
# parked scenery and a rider just walking into view are not attacks.
ARROWS = {0x4EC72A, 0x4EC746, 0x4EC759, 0x4EC785, 0x4EC7B1}
RAMS = {0x780330, 0x7806A0, 0x780A1C}
CHARGES = {0x4952DF, 0x495745, 0x496125, 0x496651, 0x496B59}


def incoming(s):
    """Estimate the incoming edge and feet in screen coordinates, in any room."""
    for x, y, w, h, palette, flip, shape in s.get("sprites", ()):
        if x + w <= 0 or x >= 448 or y + h <= 0 or y >= 224:
            continue
        left = bool(flip & 1)
        if shape in ARROWS and 5 <= h <= 10 and w in (48, 64):
            yield Threat("飞箭", x if left else x+w, y+40, left, 15, 96)
        elif shape in (0x4EAAD2, 0x4EAC68) and (w, h) in ((96, 67), (128, 63)):
            # The archer's close sweep has a separate effect. Read the body
            # only and use its foot lane, not the curved trail or its shadow.
            for enemy in s.get("enemies", ()):
                if (enemy.get("shape") == shape and enemy.get("xywh", ())[:2] == [x, y]
                        and enemy.get("lane_y") is not None):
                    yield Threat("弓兵横扫", x+w//2, enemy["lane_y"], left, 15, 130)
                    break
        elif shape in RAMS and w == 192 and h in (73, 74) and palette == 8:
            yield Threat("冲车", x+64 if left else x+w-64, y+h-8, left, 17, 95)
        elif ((shape, w, h) in ((0x781E31, 288, 73), (0x782357, 288, 76), (0x7828B3, 288, 74))
              and palette == 8 and left):
            # The 288px ram has a longer nose and a different foot anchor.
            yield Threat("冲车", x+16, y+h-11, True, 17, 112, cart_width=w)
        elif shape in CHARGES and 96 <= h <= 112:
            yield Threat("骑兵冲刺", x+36 if left else x+w-36, y+h, left, 20, 112)


def gate_bolts(state):
    """Horizontal bolts only. Their shadows and the hall's diagonal shot use other sprites."""
    if (state.get("chapter"), state.get("chapter_signal"), state.get("phase_byte"),
            state.get("section_signal")) != (5, 7, 0, 0):
        return
    for x, y, w, h, palette, flip, shape in state.get("sprites", ()):
        if ((shape, w, h, palette) == (0x77EE0C, 64, 9, 8)
                and x + w > 0 and x < 448 and y + h > 0 and y < 224):
            left = bool(flip & 1)
            yield Threat("南郡飞箭", x if left else x+w, y+32, left, 12, 195)


def _gate_arrows(state, combat):
    """Separate the low road arrows from the diagonal arrows outside the hall."""
    room = state.get("phase_byte"), state.get("section_signal")
    if (state.get("chapter"), state.get("chapter_signal")) != (5, 7) or room not in ((0, 0), (1, 2)):
        return
    road = room == (0, 0)
    players = state.get("players", {})
    p, actor = players.get(2) or {}, combat.get(37, {})
    if (set(players) != {2} or p.get("character_id") != 11 or p.get("lives_with_current") != 1
            or p.get("weapon_id_hint") != "0x0243" or p.get("gauge_full") != (1 if road else 0)
            or not ready(p) or not p.get("panel_closed") or actor.get("role") != 13 or actor.get("form") != 13
            or not 0 < (actor.get("hp") or 0) <= (16 if road else 32)
            or any(combat.get(i, {}).get("hp") for i in (36, 38, 39))
            or any(state.get(k) for k in ("prompt", "transition", "exit_hint", "position_suspended",
                                          "pause_combat", "boss", "second_boss", "chests"))):
        return
    if road:
        yield from gate_bolts(state)
        return
    for x, y, w, h, palette, flip, shape in state.get("sprites", ()):
        if x + w <= 0 or x >= 448 or y + h <= 0 or y >= 224:
            continue
        left = bool(flip & 1)
        if (shape, w, h, palette) == (0x4EBE49, 64, 30, 14):
            # A falling shot crosses roughly 8 px horizontally for every
            # 5–6 px down. Its current height can be above the player's head.
            if type(p.get("center_x")) is not int:
                continue
            dx = (x + w//2 - p["center_x"]) * (1 if left else -1)
            # Leaving the overlap takes about 12 ticks. Don't begin a
            # late dodge as the normal attack finishes under the arrow.
            if dx - w//2 >= 96:
                yield Threat("殿前斜箭", x if left else x+w, y+h+2*dx//3, left, 23, 170)


class GuardStyle:
    """Seat-independent timing and guard rules. A hero can override any part."""
    hold = 4
    recover = 8
    lead = 0
    melee_reach = 85

    def recheck_cart(self, hero):
        return False

    def grounded(self, hero):
        return hero.get("mode") == 2 and not hero.get("vertical_offset")

    def landing_step(self, hero, group):
        return False

    def choose(self, hero, threats):
        # Intercept toward the source. A sidestep could expose the other seat.
        best = None
        for threat in threats:
            distance = threat.distance(hero)
            if distance is None or distance < -6 or distance > threat.warning + self.lead:
                continue
            if best is None or distance < best[0]:
                best = distance, threat
        return best[1] if best else None

    def respond(self, hero, threat):
        return (RIGHT if threat.leftward else LEFT) | C

    def timing(self, threat):
        # The cart and rider remain in range across multiple poses. A second
        # tap during the first block can open the inventory instead.
        if threat.kind in ("冲车", "骑兵冲刺"):
            return self.hold + 4, self.recover + 12
        return self.hold, self.recover


class KongmingGuard(GuardStyle):
    recover = 7


class BloodZhaoYunGuard(GuardStyle):
    lead = 6
    melee_reach = 93

    def respond(self, hero, threat):
        if threat.kind == "殿前斜箭":
            y = hero["lane_y"]
            if y < 140 or y >= 185:
                return DOWN if y < 140 else UP
            return DOWN if threat.lane < y else UP
        if threat.kind != "南郡飞箭":
            return super().respond(hero, threat)
        y = hero["world_y"]
        if y < 190 or y > 224:
            return DOWN if y < 190 else UP
        return DOWN if threat.lane < hero["lane_y"] else UP

    def timing(self, threat):
        # About 10 pixels per tick. Let the shaft pass before re-aiming.
        return (22, 2) if threat.kind in ("南郡飞箭", "殿前斜箭") else super().timing(threat)

    def landing_step(self, hero, group):
        # A known follow-up starts just before landing. Only pre-hold a lane change.
        return group == 5 and hero["mode"] == 6 and -8 <= hero.get("vertical_offset", 1) <= 0


class DiaochanGuard(GuardStyle):
    def grounded(self, hero):
        # During a multi-jump the absence of a height reading is not a landing.
        return hero.get("vertical_offset") == 0 and super().grounded(hero)


class PangTongGuard(GuardStyle):
    pass


class SunQuanGuard(GuardStyle):
    def recheck_cart(self, hero):
        return hero.get("weapon_id_hint") == "0x0254"


STYLES = {5: KongmingGuard(), 11: BloodZhaoYunGuard(), 6: DiaochanGuard(), 7: PangTongGuard(),
          8: SunQuanGuard(), 17: SunQuanGuard()}
DEFAULT_STYLE = GuardStyle()


def _response(state, body, enemy, old, hero, group, cue, style):
    dx = body["world_x"] - hero["world_x"]
    dy = body["world_y"] - hero["world_y"]
    landing = (style.landing_step(hero, group) or
               (cue == REMATCH_LEAP and hero.get("mode") == 3 and hero.get("vertical_offset") == 0))
    if abs(dx) > cue.range_x or abs(dy) > cue.lane or (not style.grounded(hero) and not landing):
        return None
    if group == 3:
        # The same sprite occurs while passing over a character. Require two
        # consecutive, different poses and trustworthy, mutually facing feet.
        if not old or not enemy or old["slot"] != enemy["slot"]:
            return None
        if enemy["shape"] != 0x299EC8 or old["shape"] == enemy["shape"]:
            return None
        sx = enemy["center_x"] - hero["center_x"]
        if not (8 <= abs(sx) <= cue.range_x and sx * dx > 0
                and abs(enemy["lane_y"] - hero["lane_y"]) <= cue.lane):
            return None
        if face_left(state, hero) != (dx < 0) or face_left(state, enemy) != (dx > 0):
            return None
        return (LEFT if dx < 0 else RIGHT) | C
    if group == 2 and abs(dx) >= 135 and enemy and face_left(state, enemy) == (dx > 0):
        # Long approach. A guard too early at closer range can fail.
        return (LEFT if dx < 0 else RIGHT) | C
    if hero["lane_y"] >= 190:
        return UP
    if hero["lane_y"] <= 124:
        return DOWN
    return UP if dy >= 0 else DOWN


class Defense:
    """Resolve immediate threats per seat. Leave all unthreatened seats free."""

    def __init__(self, roster=None, *, challenge=False, breakout=False, recheck_rider=False):
        if roster is not None and any(type(i) is not int or i not in range(1, 5) for i in roster):
            raise ValueError("座位应为 1 至 4")
        self.roster = None if roster is None else dict(roster)
        self.challenge = challenge
        # Passive defense drills never trade health or initiate an attack.
        self.allow_breakout = breakout
        self.recheck_rider = recheck_rider
        self.reset()

    def reset(self):
        self.previous = self.room = None
        self.bursting = set()
        self.group = 0
        self.held = {}
        self.pulses = {}
        self.ram_traces = {}
        self.reasons = {}
        self.frame = None
        self.seats = {}
        self.boss_guard = BossGuard() if self.challenge else None
        self.close = CloseGuard()
        self.air = AirGuard()
        self.escape = Breakout() if self.allow_breakout else None

    def _forget(self, seat):
        self.pulses.pop(seat, None)
        getattr(self, "ram_traces", {}).pop(seat, None)
        self.held.pop(seat, None)
        self.close.plans.pop(seat, None)
        if self.boss_guard:
            self.boss_guard.forget(seat)

    def _through_cart(self, frame, seat, hero, hp, style, threats, road_cart=False):
        # A long ram can still hit as the guard animation ends. Identify
        # the same advancing body, require a clean block, then tap once.
        trace = getattr(self, "ram_traces", {}).pop(seat, None)
        if not trace or not (road_cart or style.recheck_cart(hero)):
            return
        last, start, before, source, blocked = trace
        if last != frame-1 or frame-start > 24 or before != hp:
            return
        carts = [v for v in threats if v.kind == "冲车" and v.leftward and v.cart_width == 288
                 and 0 < source.front-v.front <= 10 and abs(v.lane-source.lane) <= 3
                 and v.distance(hero) is not None]
        if len(carts) != 1:
            return
        cart, mode = carts[0], hero.get("mode")
        if mode == 8 or (mode == 2 and not blocked and frame-start <= 4):
            self.ram_traces[seat] = frame, start, hp, cart, blocked or mode == 8
        elif (blocked and style.grounded(hero) and 15 <= frame-start <= 22
              and -110 <= cart.distance(hero) <= -48 and not style.choose(hero, threats)):
            self.pulses.pop(seat, None)
            self.reasons[seat] = "长冲车仍贴身，松开后再挡"
            return style.respond(hero, cart)

    def _intercept(self, frame, seat, hero, hp, style, threats, road_cart=False):
        again = self._through_cart(frame, seat, hero, hp, style, threats, road_cart)
        if again is not None:
            return again
        if not style.grounded(hero):
            self.pulses.pop(seat, None)
            return None
        threat = style.choose(hero, threats)
        if threat and any(t.leftward != threat.leftward and style.choose(hero, [t]) for t in threats):
            self.pulses.pop(seat, None)
            self.reasons[seat] = "两侧夹攻，先换线"
            return UP if hero["lane_y"] >= 176 else DOWN
        if seat in self.pulses:
            start, source, key, before = self.pulses[seat]
            hold, recover = style.timing(source)
            age = frame - start
            if hp < before:
                del self.pulses[seat]
                return None
            if age < hold and (not threat or threat.leftward == source.leftward):
                self.reasons[seat] = source.kind
                return key
            if (age < hold + recover and threat is None and source.kind == "骑兵冲刺"
                    and not getattr(self, "recheck_rider", False)):
                # In a group the mount may vanish behind a teammate while
                # the first block is still animating. C would open the wheel.
                # In a solo mission the rider can cross the lane while the
                # hero moves. Let the next live approach trigger a fresh block.
                return None
            if (age < hold + recover and threat and threat.kind == source.kind
                    and threat.leftward == source.leftward):
                self.reasons[seat] = threat.kind
                return 0  # Release C before re-guarding a sustained attack.
            del self.pulses[seat]
        if not threat:
            return None
        key = style.respond(hero, threat)
        if ((road_cart or style.recheck_cart(hero)) and threat.kind == "冲车" and threat.leftward
                and threat.cart_width == 288 and hero["center_x"] >= 390
                and 0 <= threat.distance(hero) <= 54):
            if not hasattr(self, "ram_traces"):
                self.ram_traces = {}
            self.ram_traces[seat] = frame, frame, hp, threat, False
        self.pulses[seat] = frame, threat, key, hp
        self.reasons[seat] = threat.kind
        return key

    def poll(self, frame, state, combat, motion, *, rematch=False, managed=None, road_cart=False):
        room = tuple(state.get(k) for k in ("chapter", "chapter_signal", "phase_byte"))
        if (state.get("prompt") or state.get("transition") or state.get("position_suspended")
                or (not self.challenge and not state.get("chapter"))):
            self.reset()
            return {}
        if state.get("pause_combat"):
            # Hit stop can briefly suspend control with the same players
            # on screen. Drop all held keys, not the cost already paid.
            last, seats = self.escape, self.seats
            uninterrupted = self.room == room and self.frame == frame - 1
            self.reset()
            if last and uninterrupted and last.attempts:
                visible = identified_players(state)
                for seat, attempt in last.attempts.items():
                    actor = combat.get(35+seat, {})
                    if (attempt.confirmed and seats.get(seat) == visible.get(seat)
                            and seat in visible and actor.get("hp")
                            and actor.get("role") == actor.get("form") == attempt.role
                            and (managed is None or seat in managed)):
                        attempt.clear = 0
                        self.escape.attempts[seat] = attempt
                        if seat in last.recent:
                            self.escape.recent[seat] = last.recent[seat]
                        self.seats[seat] = seats[seat]
                self.room, self.frame = room, frame
            return {}
        if self.frame is None or self.frame + 1 != frame or self.room != room:
            self.reset()
        self.room, self.frame = room, frame
        self.bursting.clear()
        self.reasons.clear()
        seats = identified_players(state) if self.roster is None else self.roster
        for seat, old_id in self.seats.items():
            if seats.get(seat) != old_id or (managed is not None and seat not in managed):
                self.release(seat)
        self.seats = seats
        if self.boss_guard:
            self.boss_guard.observe(frame, state, combat, motion)
        threats = list(incoming(state))
        threats.extend(_gate_arrows(state, combat))
        # The host's attack groups describe Xiahou Dun only. Other threats
        # always use the shared sprite and lane checks, regardless of chapter.
        body = motion.get(28)
        xiahou = (not self.challenge and (state.get("boss") or {}).get("name") == "夏侯惇"
                  and combat.get(28, {}).get("role") == 29 and combat[28].get("hp") and body)
        group = body["attack_group"] if xiahou and body["mode"] == 3 else 0
        enemy = next((e for e in state.get("enemies", ()) if e["is_boss"] and e["slot"] == 1), None) if xiahou else None
        old, self.previous = self.previous, enemy
        watch_rush = rematch and group == 4
        # The airborne spin in the return fight never has a host attack
        # group. Distinguish it from walking, jumping and knock-down.
        leap = (rematch and xiahou and not group and body["mode"] == 3
                and body.get("vertical_offset", 0) < 0)
        cue = REMATCH_LEAP if leap else REMATCH_RUSH if watch_rush else XIAHOU.get(group)
        signature = "leap" if leap else group
        changed = signature != self.group
        self.group = signature
        if changed:
            self.held.clear()
        out = {}
        self.close.observe(frame, state, combat, motion)
        landing = self.air.poll(frame, state, combat, motion)
        if not (self.boss_guard or cue or threats or self.pulses or landing
                or self.close.bodies or self.close.axe_rise or self.close.plans or self.escape):
            return out
        for seat, (character, role) in seats.items():
            if managed is not None and seat not in managed:
                continue
            p = state["players"].get(seat)
            slot = 35 + seat
            actor = combat.get(slot, {})
            if actor.get("hp") == 0:
                self.release(seat)
                continue
            if (not ready(p) or p.get("character_id") != character
                    or actor.get("role") != role or actor.get("form") != role
                    or not actor.get("hp") or slot not in motion):
                self._forget(seat)
                continue
            hero = {**p, **motion[slot]}
            style = STYLES.get(character, DEFAULT_STYLE)
            if seat in landing and landing[seat]:
                self._forget(seat)
                self.reasons[seat] = self.air.reasons[seat]
                out[seat] = landing[seat]
                continue
            if self.escape:
                escape = self.escape.react(
                    frame, seat, hero, actor, state, combat, motion,
                    can_block=lambda attacks: self.close.single_direction(hero, style, attacks))
                if escape is not None:
                    self._forget(seat)
                    self.bursting.add(seat)
                    out[seat], self.reasons[seat] = escape
                    continue
            if self.boss_guard:
                plan = self.boss_guard.react(frame, seat, hero, actor["hp"], style)
                if plan:
                    self.pulses.pop(seat, None)
                    self.reasons[seat] = plan.reason
                    out[seat] = plan.key
                    continue
            if cue and (changed or ((leap or watch_rush) and seat not in self.held)):
                key = _response(state, body, enemy, old, hero, group, cue, style)
                if key is not None:
                    self.held[seat] = (frame + cue.hold, key, actor["hp"])
            if seat in self.held:
                end, key, hp = self.held[seat]
                switched = key in GUARD and ((body["world_x"] < hero["world_x"]) != bool(key & LEFT))
                if frame >= end or actor["hp"] < hp or switched:
                    del self.held[seat]
                else:
                    out[seat] = key
                    self.reasons[seat] = cue.reason
                    continue
            key = self._intercept(frame, seat, hero, actor["hp"], style, threats, road_cart)
            if key is not None:
                out[seat] = key
                self.close.plans.pop(seat, None)
            elif seat in landing:
                out[seat] = landing[seat]
                self.reasons[seat] = self.air.reasons[seat]
                self.close.plans.pop(seat, None)
            else:
                move = self.close.react(frame, seat, hero, actor["hp"], style, combat, motion)
                if move:
                    out[seat], self.reasons[seat] = move
        return out

    def release(self, seat):
        """Hand control back without leaving a held key or a logged response."""
        self._forget(seat)
        self.bursting.discard(seat)
        if self.escape:
            self.escape.forget(seat)
        self.reasons.pop(seat, None)

    def protect(self, game, pads, *, seats=None, rematch=False):
        """Return a new pad tuple. Never advance the game or replace a human seat."""
        if not 1 <= len(pads) <= 4:
            raise ValueError("需要一至四个独立的按键掩码")
        managed = set(range(1, len(pads)+1)) if seats is None else set(seats)
        if any(type(i) is not int or not 1 <= i <= len(pads) for i in managed):
            raise ValueError("受保护座位不在本次按键范围内")
        if __package__:
            from .kov2_state import read_ram
        else:
            from kov2_state import read_ram
        if game.party_motion_available:
            motion = game.party_motion()
        elif any(i > 2 for i in managed) or self.challenge:
            raise ValueError("C 模式或第 3、4 席需要带 party-motion-v1 的前端")
        else:
            motion = game.motion()
        state = read_ram(game.ram(), sprites=True)
        active = self.poll(game.frame, state, game.combat(), motion, rematch=rematch, managed=managed)
        for seat in set(self.seats) - managed:
            self._forget(seat)
            self.reasons.pop(seat, None)
        return tuple(active.get(i, pad) if i in managed else pad for i, pad in enumerate(pads, 1))


class StreetExit:
    """Keep the destination during marker flicker and the first player's exit."""
    def __init__(self):
        self.world_x = None
        self.unseen = 0
        self.late = False
        self.jam = {}

    def align(self, frame, seat, body, pad):
        """An up arrow is wider than the gap between the walls.

        Only steer a seat that just failed to move. A partner who already
        left must not be pulled back to the centre of the arrow.
        """
        previous = self.jam.pop(seat, None)
        x, y = body.get("world_x"), body.get("world_y")
        if (self.world_x is None or body.get("mode") != 2 or body.get("vertical_offset") != 0
                or type(x) is not int or type(y) is not int or pad != UP):
            return pad
        dx = self.world_x - x
        if abs(dx) <= 5:
            return pad
        since, aligning = frame, False
        if previous and previous[0] == frame-1 and previous[1] == self.world_x:
            if previous[2:4] == (x, y):
                since = previous[4]
            aligning = previous[5] or frame-since >= 18
        self.jam[seat] = frame, self.world_x, x, y, since, aligning
        if aligning:
            return RIGHT if dx > 0 else LEFT
        return pad

    def poll(self, state):
        street = (state.get("chapter_signal") == 2 and state.get("phase_byte") == 0
                  and not state.get("transition") and not state.get("prompt") and not state.get("boss"))
        if street and self.world_x is not None and not state.get("players") and self.unseen < 30:
            self.unseen += 1
            return (0, 0)
        self.unseen = 0
        # A blinking arrow may bridge the departure signal, but an old
        # section-one destination cannot confirm the later street is clear.
        late = state.get("section_signal") == 2
        if late != self.late:
            self.world_x = None
        self.late = late
        if (not street or state.get("section_signal") not in (1, 2, 0xFFFF)
                or (late and state.get("enemies"))):
            self.world_x = None
            return None
        marker = state.get("exit_hint")
        if marker and marker["direction"] == "up":
            self.world_x = marker["world_x"]
        if self.world_x is None or not state.get("camera") or state.get("pause_combat"):
            return None
        # Walk horizontally first. Running past the alley can scroll a teammate
        # away from the only entry. Never press for an absent player.
        aim = self.world_x - state["camera"]["x"]
        keys = [0, 0]
        for i in (1, 2):
            p = state["players"].get(i)
            if not p:
                continue
            if p["position_valid"]:
                dx = aim - p["center_x"]
                keys[i-1] = UP if abs(dx) <= 22 else RIGHT if dx > 0 else LEFT
            else:
                keys[i-1] = inward(p)
        return tuple(keys)


def inward(p):
    return {"left": RIGHT, "right": LEFT, "bottom": UP}.get(p.get("clipped_edge"), 0)
