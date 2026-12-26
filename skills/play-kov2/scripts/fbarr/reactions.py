"""Frame-sensitive defense for one to four local China M204 players.

Only game observations come in and pad masks come out. No emulator handles,
sleeping, filesystem access or look-ahead in the policy.
"""
from dataclasses import dataclass

if __package__:
    from .pgm import UP, DOWN, LEFT, RIGHT, C
    from .boss_guard import BossGuard
    from .defense import ROLES
else:
    from pgm import UP, DOWN, LEFT, RIGHT, C
    from boss_guard import BossGuard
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
        elif shape in CHARGES and 96 <= h <= 112:
            yield Threat("骑兵冲刺", x+36 if left else x+w-36, y+h, left, 20, 112)


class GuardStyle:
    """Seat-independent timing and guard rules. A hero can override any part."""
    hold = 4
    recover = 8
    lead = 0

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

    def landing_step(self, hero, group):
        # A known follow-up starts just before landing. Only pre-hold a lane change.
        return group == 5 and hero["mode"] == 6 and -8 <= hero.get("vertical_offset", 1) <= 0


class DiaochanGuard(GuardStyle):
    def grounded(self, hero):
        # During a multi-jump the absence of a height reading is not a landing.
        return hero.get("vertical_offset") == 0 and super().grounded(hero)


class PangTongGuard(GuardStyle):
    pass


STYLES = {5: KongmingGuard(), 11: BloodZhaoYunGuard(), 6: DiaochanGuard(), 7: PangTongGuard()}
DEFAULT_STYLE = GuardStyle()


def _response(state, body, enemy, old, hero, group, cue, style):
    dx = body["world_x"] - hero["world_x"]
    dy = body["world_y"] - hero["world_y"]
    landing = style.landing_step(hero, group)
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

    def __init__(self, roster=None, *, challenge=False):
        if roster is not None and any(type(i) is not int or i not in range(1, 5) for i in roster):
            raise ValueError("座位应为 1 至 4")
        self.roster = None if roster is None else dict(roster)
        self.challenge = challenge
        self.reset()

    def reset(self):
        self.previous = None
        self.group = 0
        self.held = {}
        self.pulses = {}
        self.reasons = {}
        self.frame = None
        self.seats = {}
        self.boss_guard = BossGuard() if self.challenge else None

    def _forget(self, seat):
        self.pulses.pop(seat, None)
        self.held.pop(seat, None)
        if self.boss_guard:
            self.boss_guard.forget(seat)

    def _intercept(self, frame, seat, hero, hp, style, threats):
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
            if (age < hold + recover and threat and threat.kind == source.kind
                    and threat.leftward == source.leftward):
                self.reasons[seat] = threat.kind
                return 0  # Release C before re-guarding a sustained attack.
            del self.pulses[seat]
        if not threat:
            return None
        key = style.respond(hero, threat)
        self.pulses[seat] = frame, threat, key, hp
        self.reasons[seat] = threat.kind
        return key

    def poll(self, frame, state, combat, motion, *, rematch=False):
        if (state.get("pause_combat") or state.get("prompt") or state.get("transition")
                or state.get("position_suspended") or (not self.challenge and not state.get("chapter"))):
            self.reset()
            return {}
        if self.frame is None or self.frame + 1 != frame:
            self.reset()
        self.frame = frame
        self.reasons.clear()
        seats = identified_players(state) if self.roster is None else self.roster
        for seat, old_id in self.seats.items():
            if seats.get(seat) != old_id:
                self._forget(seat)
        self.seats = seats
        if self.boss_guard:
            self.boss_guard.observe(frame, state, combat, motion)
        threats = list(incoming(state))
        # The host's attack groups describe Xiahou Dun only. Other threats
        # always use the shared sprite and lane checks, regardless of chapter.
        body = motion.get(28)
        xiahou = (not self.challenge and (state.get("boss") or {}).get("name") == "夏侯惇"
                  and combat.get(28, {}).get("role") == 29 and combat[28].get("hp") and body)
        group = body["attack_group"] if xiahou and body["mode"] == 3 else 0
        enemy = next((e for e in state.get("enemies", ()) if e["is_boss"] and e["slot"] == 1), None) if xiahou else None
        old, self.previous = self.previous, enemy
        watch_rush = rematch and group == 4
        cue = REMATCH_RUSH if watch_rush else XIAHOU.get(group)
        changed = group != self.group
        self.group = group
        if changed:
            self.held.clear()
        out = {}
        if not self.boss_guard and not cue and not threats and not self.pulses:
            return out
        for seat, (character, role) in seats.items():
            p = state["players"].get(seat)
            slot = 35 + seat
            actor = combat.get(slot, {})
            if (not ready(p) or p.get("character_id") != character
                    or actor.get("role") != role or actor.get("form") != role
                    or not actor.get("hp") or slot not in motion):
                self._forget(seat)
                continue
            hero = {**p, **motion[slot]}
            style = STYLES.get(character, DEFAULT_STYLE)
            if self.boss_guard:
                plan = self.boss_guard.react(frame, seat, hero, actor["hp"], style)
                if plan:
                    self.pulses.pop(seat, None)
                    self.reasons[seat] = plan.reason
                    out[seat] = plan.key
                    continue
            if cue and (changed or (watch_rush and seat not in self.held)):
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
            key = self._intercept(frame, seat, hero, actor["hp"], style, threats)
            if key is not None:
                out[seat] = key
        return out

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
        active = self.poll(game.frame, state, game.combat(), motion, rematch=rematch)
        for seat in set(self.seats) - managed:
            self._forget(seat)
            self.reasons.pop(seat, None)
        return tuple(active.get(i, pad) if i in managed else pad for i, pad in enumerate(pads, 1))


class StreetExit:
    """Keep the destination during marker flicker and the first player's exit."""
    def __init__(self):
        self.world_x = None
        self.unseen = 0

    def poll(self, state):
        street = (state.get("chapter_signal") == 2 and state.get("phase_byte") == 0
                  and not state.get("transition") and not state.get("prompt") and not state.get("boss"))
        if street and self.world_x is not None and not state.get("players") and self.unseen < 30:
            self.unseen += 1
            return (0, 0)
        self.unseen = 0
        if not street or state.get("section_signal") not in (1, 0xFFFF):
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
    return {"left": RIGHT, "right": LEFT}.get(p.get("clipped_edge"), 0)
