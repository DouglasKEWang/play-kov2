"""Melee warnings anchored to current sprites and live party-motion bodies."""
from dataclasses import dataclass, replace

if __package__:
    from .pgm import A, LEFT, RIGHT, UP, DOWN, C
else:
    from pgm import A, LEFT, RIGHT, UP, DOWN, C


SHIELD_START = (0x4E0387, 0x4E0737)
SHIELD_SWING = SHIELD_START + (0x4E0567,)
SHIELD_PASS = SHIELD_SWING + (0x4E0B6B, 0x4E1739)
CAO_HOP = (0x25889D, 0x25CDAB, 0x25D2AF, 0x25D74B, 0x25DD27, 0x25F6F4, 0x25FB9C)
ZHANG_RISE = (0x2EE670, 0x2ED8C4, 0x2ED2D4, 0x2EEDCE, 0x2EF04A)
ZHANG_SWEEP = (0x2FADF4, 0x2FAF60, 0x2FAFFA, 0x2FB0C6, 0x2FB221, 0x2FB385, 0x2FB41F, 0x2FB4EB,
               0x2EF306, 0x2EF64E, 0x2F5422, 0x2F558E, 0x2F571E, 0x2F584B, 0x2F5999, 0x2F5B05,
               0x2F5C95, 0x2F5DA7, 0x2F5ED7, 0x2F65DD, 0x2F62B9, 0x2F81C7)


@dataclass(frozen=True)
class Strike:
    slot: int
    role: int
    key: int
    hold: int
    reason: str
    distance: int


def _coordinates(p):
    return all(type(p.get(k)) is int for k in ("world_x", "world_y", "vertical_offset"))


def _offscreen_axe(f, state, combat, motion):
    """Follow a live Xu Huang health bar even when the sprite is outside the right edge."""
    panel = state.get("boss") or {}
    if panel.get("name") != "徐晃":
        return
    hp = panel.get("hp_pixels")
    camera = (state.get("camera") or {}).get("x")
    if type(hp) is not int or hp <= 1 or type(camera) is not int:
        return
    matches = [i for i in range(28, 36)
               if combat.get(i, {}).get("role") == 39 and combat[i].get("hp") == hp]
    if len(matches) != 1:
        return
    body = motion.get(matches[0], {})
    if (not _coordinates(body) or body.get("mode") not in (3, 8)
            or panel.get("slot") not in (None, matches[0]-27)):
        return
    return f, matches[0]-27, hp, body["mode"], camera


def _warning(slot, role, hero, body, shape, left, style):
    dx, dy = body["world_x"]-hero["world_x"], body["world_y"]-hero["world_y"]
    gap, z = abs(dx), body["vertical_offset"]
    dodge = UP if dy > 0 or (dy == 0 and hero["lane_y"] > 165) else DOWN
    side = LEFT if dx < 0 else RIGHT

    def cue(key, frames, label):
        return Strike(slot, role, key, frames, label, gap)

    if (role == 55 and shape == 0x4BAB67 and body["mode"] == 3 and not z
            and hero.get("mode") == 2 and not hero.get("vertical_offset")
            and 0 < gap <= 110 and abs(dy) <= 21 and left == (dx > 0)):
        # C during normal attack recovery was too early. Start on the first
        # actionable frame of the wind-up and face the attacker independently.
        return cue(side | C, 8, "近身挥击起手，收招后迎挡")
    if role == 9 and shape == 0x1C0296 and body["mode"] == 3 and z == 0:
        # Sun Quan starts the rising fire columns before his name is
        # always available. At the right-hand stairs one step backwards
        # and down put the sword holder below both initial strikes.
        if (hero.get("weapon_id_hint") == "0x0262" and hero.get("character_id") in (5, 14)
                and hero.get("mode") == 2 and -182 <= dx <= -155 and -17 <= dy <= -6
                and 385 <= (hero.get("center_x") or 0) < 448):
            return cue(RIGHT | DOWN, 68, "孙权俯身起火柱，向右下脱离")
        return
    if role == 26:
        # A low hopping cut, separate from the marked overhead dive.
        # Its landing sends a second wave along the same ground line.
        if (body["mode"] == 3 and shape in CAO_HOP and gap <= 265
                and abs(dy) <= 44 and -78 <= z <= 0):
            if abs(dy) >= 27:
                return cue(0, 1, "曹仁跳劈，保持错线")
            # Near a boundary one direction has less than a lane to spare.
            direction = UP if hero["lane_y"] + dy >= 185 else DOWN
            return cue(direction, 1, "曹仁跳劈，离开冲击线")
        if (shape in (0x25605F, 0x256541, 0x2568F9) and not z and gap <= 232
                and abs(dy) <= 21 and left == (dx > 0)):
            return cue(side | C, 10, "曹仁横枪")
        return None

    if role == 52 and not z and left == (dx > 0):
        if shape == 0x48DB09 and gap <= 180 and abs(dy) <= 21:
            return cue(dodge, 12, "骑兵压枪，提前错线")
        if shape in (0x490D01, 0x4910C8, 0x491738, 0x491C64) and gap <= 145 and abs(dy) <= 25:
            return cue(UP if hero["lane_y"] >= 176 else DOWN, 18, "骑兵扬蹄，离开落点")
        return None

    if role == 32:
        # If a safe lane already exists, do not walk back into the sweep
        # to start a long move. Re-evaluate this instruction on every frame.
        if (not z and gap <= 150 and abs(dy) <= 35 and
                ((body["mode"] == 3 and shape in ZHANG_SWEEP)
                 or (body["mode"] == 8 and shape in ZHANG_RISE))):
            return cue(0 if abs(dy) >= 16 else dodge, 1, "张郃起身或穿身，保持错线")
        if (body["mode"] == 3 and shape == 0x2EC9A2 and gap < 55 and abs(dy) <= 24 and not z):
            return cue(side | C if abs(dy) <= 15 else 0, 8, "张郃近身起手")
        if (body["mode"] == 3 and shape == 0x2FBF51 and gap <= 134 and abs(dy) <= 15
                and not z and left == (dx > 0)):
            return cue(side | C, 16, "张郃正面突进")
        return None

    # A live slot alone can be stale. Use the attacker's stance AND facing.
    if (role not in (53, 58, 59, 60) or body["mode"] != 3 or left != (dx > 0)
            or abs(dy) > 14 or z or gap < 4):
        return None
    if role == 59 and gap <= 132 and shape in SHIELD_START:
        return cue(side | C, 12, "刀盾兵迎面起手")
    if role == 58 and shape in (0x4D2C12, 0x4D2F5C, 0x4D3104, 0x4D32C8, 0x4D348C, 0x4D35FC):
        if gap <= 133 + style.lead:
            return cue(side | C, 18, "长枪兵冲刺")
    elif gap <= style.melee_reach:
        return cue(side | C, 14, "近身迎击")
    return None


class GroundWave:
    """A confirmed hopping cut can still hurt after its last airborne sprite."""

    def __init__(self):
        self.lanes = {}
        self.steps = {}
        self.blocks = {}

    def _guard_stalled(self, frame, seat, slot, hero, body, target, key):
        # A sprite can keep drifting as the camera moves while the hero
        # is still against a barrier. Check the ground position first.
        y = hero["world_y"]
        prev = self.steps.get(seat)
        start = prev[1] if prev and prev[0] == frame - 1 and prev[2:] == (slot, y, target) else frame
        self.steps[seat] = frame, start, slot, y, target
        dx = body["world_x"] - hero["world_x"]
        if hero["mode"] != 2 or not 5 <= abs(dx) <= 245 or abs(target - y) >= 35:
            return
        side = LEFT if dx < 0 else RIGHT
        until, previous = self.blocks.get((seat, slot), (0, None))
        if frame < until and previous == side:
            return side | C
        if frame - start >= 5 and key in (UP, DOWN) and body["vertical_offset"] >= -24:
            self.blocks[seat, slot] = frame + 14, side
            return side | C

    def poll(self, frame, state, combat, motion, party, avoid, reasons, *, block_stalled=False):
        for e in (*state.get("enemies", ()), *state.get("edge_attacks", ())):
            slot = e.get("slot")
            if type(slot) is not int or not 1 <= slot <= 8 or e.get("shape") not in CAO_HOP:
                continue
            n = slot + 27
            body, actor = motion.get(n, {}), combat.get(n, {})
            if (actor.get("role") == 26 and actor.get("hp") and body.get("mode") == 3
                    and _coordinates(body) and -78 <= body["vertical_offset"] <= 0):
                self.lanes[n] = frame, body["world_y"]
        for n, (seen, y) in tuple(self.lanes.items()):
            body, actor = motion.get(n, {}), combat.get(n, {})
            if (not 0 <= frame - seen <= 24 or actor.get("role") != 26 or not actor.get("hp")
                    or not _coordinates(body) or body.get("mode") in (None, 8)
                    or abs(body["world_y"] - y) > 16):
                del self.lanes[n]
                continue
            for i, player in party.items():
                if i in avoid and not reasons.get(i, "").startswith("曹仁跳劈"):
                    continue
                hero = motion.get(35+i, {})
                if (hero.get("mode") not in (2, 3) or not _coordinates(hero) or hero["vertical_offset"]
                        or type(player.get("lane_y")) is not int
                        or abs(hero["world_x"] - body["world_x"]) > 360):
                    continue
                dy = y - hero["world_y"]
                if abs(dy) <= 58:
                    # At offsets of 27–31 the second hit still connects. Keep
                    # the safe lane briefly instead of running back into it.
                    step = UP if player["lane_y"] + dy >= 185 else DOWN
                    avoid[i] = step if abs(dy) < 40 else 0
                    reasons[i] = "曹仁跳劈，等冲击波离开"
                    if block_stalled:
                        key = self._guard_stalled(frame, i, n, hero, body, y, avoid[i])
                        if key:
                            avoid[i] = key
                            reasons[i] = "应变冲击受阻格挡"


class CloseGuard:
    """Resolve each player independently. Never pre-hold C while airborne."""

    def __init__(self):
        self.plans = {}
        self.seen = {}
        self.axe = None
        self.axe_rise = False
        self.wave = GroundWave()
        self.bodies = []

    def sent_attacks(self, f, intended, keys):
        """Only a plain A which survived all higher-priority overrides can interrupt."""
        self.last_attacks = {seat: (f, slot) for seat, slot in intended.items()
                             if 1 <= seat <= len(keys) and keys[seat-1] == A}

    def observe(self, f, s, combat, motion):
        rows = s.get("sprites", ())
        self.contact = {}
        for seat, (at, slot) in getattr(self, "last_attacks", {}).items():
            if at != f - 1 or s.get("pause_combat"):
                continue
            player = (s.get("players") or {}).get(seat) or {}
            idx = player.get("sprite_index")
            if (type(idx) is int and 0 <= idx < len(rows) and player.get("panel_closed")
                    and not player.get("open_panel")):
                self.contact[seat] = slot, bool(rows[idx][5] & 1)
        bodies = []
        for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
            index, slot = e.get("sprite_index"), e.get("slot")
            if (type(index) is not int or not 0 <= index < len(rows)
                    or type(slot) is not int or not 1 <= slot <= 8):
                continue
            actor = combat.get(slot+27, {})
            body = motion.get(slot+27, {})
            if not actor.get("hp") or not _coordinates(body) or "mode" not in body:
                continue
            role = actor.get("role")
            self.seen[slot] = f, role
            if body["mode"] == 3 or (role == 32 and body["mode"] == 8):
                bodies.append((slot, role, body, e.get("shape"), bool(rows[index][5] & 1)))
        prior = getattr(self, "axe", None)
        self.axe = _offscreen_axe(f, s, combat, motion)
        self.axe_rise = False
        if self.axe:
            _, slot, hp, mode, camera = self.axe
            # A parked body or a late view of the swing is not a wind-up.
            self.axe_rise = (mode == 3 and prior == (f-1, slot, hp, 8, camera)
                             and (s.get("boss") or {}).get("slot") is None
                             and 448 <= motion[slot+27]["world_x"]-camera <= 648
                             and motion[slot+27]["vertical_offset"] == 0)
        self.bodies = bodies

    def shield_after_strike(self, frame, seat, hero, key):
        """Arm a frontal shield block when the player can actually raise it."""
        plan = self.plans.get(seat)
        if not plan or plan[0] != frame or key not in (LEFT | C, RIGHT | C):
            return False
        _, strike, hp = plan
        if (strike.role != 59 or strike.key != key
                or not any(slot == strike.slot and role == 59 and shape in SHIELD_START
                           for slot, role, _, shape, _ in self.bodies)):
            return False
        if hero.get("mode") == 3:
            # Pre-holding C through the spear recovery leaves the character
            # walking into the hit. Seek a fresh warning on the next tick.
            self.plans.pop(seat)
            return True
        if hero.get("mode") == 2:
            # The initial lift can precede the cut by 21 ticks.
            self.plans[seat] = frame, replace(strike, hold=22), hp
        return False

    def overlapping_shields(self, frame, seat, hero):
        """Return a short counter window only while two frontal cuts still overlap."""
        plan = self.plans.get(seat)
        ongoing = getattr(self, "shield_response", {})
        prior = ongoing.pop(seat, None)
        self.shield_response = ongoing
        if not plan or not _coordinates(hero) or hero.get("mode") != 2 or hero["vertical_offset"]:
            return
        start, strike, _ = plan
        age = frame - start - strike.hold
        if (strike.role != 59 or strike.key not in (LEFT | C, RIGHT | C) or not 0 <= age <= 4
                or (age and prior != (frame - 1, strike.slot, strike.key))):
            return
        right = bool(strike.key & RIGHT)
        lead = overlap = False
        for slot, role, body, shape, left in self.bodies:
            if (role != 59 or left != right or body["mode"] != 3 or body["vertical_offset"]
                    or abs(body["world_y"] - hero["world_y"]) > 18):
                continue
            distance = (body["world_x"] - hero["world_x"]) * (1 if right else -1)
            if slot == strike.slot and 40 <= distance <= 115 and shape in SHIELD_SWING:
                lead = True
            if (slot != strike.slot and 40 <= distance <= 155
                    and shape in SHIELD_START + (0x4DFC2D, 0x4DFDEA)):
                overlap = True
        if lead and overlap:
            ongoing[seat] = frame, strike.slot, strike.key
            return age

    def spear_lane(self, hero):
        """Signed foot-line gap to a visible spear attack, before it reaches guard range."""
        threat = self.spear_charge(hero)
        if threat:
            return threat[2]

    def spear_charge(self, hero):
        """Nearest live spear thrust, including its slot for a possible interrupt."""
        if not _coordinates(hero):
            return
        threats = []
        for slot, role, body, _, left in self.bodies:
            if role != 58 or body.get("mode") != 3 or body.get("vertical_offset") != 0:
                continue
            dx = body["world_x"] - hero["world_x"]
            dy = body["world_y"] - hero["world_y"]
            if left == (dx > 0) and 3 <= abs(dx) <= 238 and abs(dy) <= 24:
                threats.append((abs(dx), slot, dy))
        if threats:
            return min(threats)

    def single_direction(self, hero, style, attackers):
        """Two nearby attacks can travel the same way, past different sides."""
        if hero.get("mode") != 2 or len(attackers) < 2:
            return False
        seen, facing = set(), set()
        block = False
        for slot, role, body, shape, left in self.bodies:
            if slot not in attackers:
                continue
            # Only the tested frontal thrusts. Never assume the back of
            # a spinning boss, an aerial attack or an unknown move is safe.
            if (body["mode"] != 3 or body["vertical_offset"]
                    or abs(body["world_x"] - hero["world_x"]) < 4
                    or not (role == 53 and shape == 0x4A0635
                            or role == 59 and shape in SHIELD_PASS)):
                return False
            seen.add(slot)
            facing.add(left)
            cue = _warning(slot, role, hero, body, shape, left, style)
            if (role == 53 and cue and cue.key & C
                    or role == 59 and shape in SHIELD_SWING and left == (body["world_x"] > hero["world_x"])
                    and abs(body["world_x"]-hero["world_x"]) <= 132
                    and abs(body["world_y"]-hero["world_y"]) <= 14):
                block = True
        return block and len(facing) == 1 and seen == attackers

    def react(self, f, seat, hero, hp, style, combat, motion):
        if (not _coordinates(hero) or hero["vertical_offset"] or hero.get("mode") not in (2, 3)):
            self.plans.pop(seat, None)
            return
        warnings = []
        for slot, role, body, shape, left in self.bodies:
            cue = _warning(slot, role, hero, body, shape, left, style)
            if not cue:
                continue
            # A point-blank normal already started on this same target can
            # interrupt the swing. Never infer that from the partner's input.
            if (role == 55 and shape == 0x4BAB67 and 0 < cue.distance <= 40
                    and abs(body["world_y"] - hero["world_y"]) <= 12
                    and getattr(self, "contact", {}).get(seat) == (slot, body["world_x"] < hero["world_x"])):
                continue
            warnings.append(cue)
        if self.axe_rise and hero["mode"] == 2 and not warnings:
            _, slot, _, _, camera = self.axe
            body = motion[slot+27]
            gap = body["world_x"] - hero["world_x"]
            # The lower lane leaves room to cross above the landing spot.
            if (380 <= hero["world_x"]-camera < 448 and 140 <= gap <= 205
                    and hero["world_y"] >= 198 and abs(body["world_y"]-hero["world_y"]) <= 14):
                plan = Strike(slot, 39, UP, 90, "徐晃在右侧画外起斧，向上避开落点", gap)
                self.plans[seat] = f, plan, hp
                return self._action(hero, plan)
        plan = self.plans.get(seat)
        if plan and plan[1].role == 39:
            start, previous, life = plan
            if (self.axe and self.axe[1] == previous.slot and self.axe[3] == 3
                    and hp == life and hero["mode"] == 2 and f-start < previous.hold
                    and not warnings):
                # Do not walk back onto the blade while it is still active.
                # A separate, freshly confirmed counter can end the wait.
                if f-start < 33 and hero["world_y"] > motion[27+previous.slot]["world_y"] - 32:
                    return self._action(hero, previous)
                return 0, "离开落点，等徐晃收斧"
            self.plans.pop(seat)
            plan = None
        if plan:
            start, previous, life = plan
            actor, body = combat.get(27+previous.slot, {}), motion.get(27+previous.slot, {})
            seen, role = self.seen.get(previous.slot, (-99, None))
            if (hp == life and actor.get("hp") and role == actor.get("role") == previous.role
                    and _coordinates(body) and f-seen <= 5):
                dx = body["world_x"]-hero["world_x"]
                if previous.role == 9 and (body.get("mode") != 3 or body["vertical_offset"] or dx >= 0):
                    pass
                elif (previous.key & C and dx and (dx < 0) != bool(previous.key & LEFT)):
                    pass
                elif f - start < previous.hold:
                    return self._action(hero, previous)
                elif f - start < previous.hold + style.recover and warnings:
                    return 0, "松开近身防御"
            self.plans.pop(seat, None)
        if not warnings:
            return
        best = min(warnings, key=lambda v: (bool(v.key & C), v.distance, v.slot))
        if best.key & C and any(v.key & C and v.key != best.key for v in warnings):
            best = Strike(best.slot, best.role, UP if hero["lane_y"] > 166 else DOWN, 12,
                          "两面近身夹击，先换线", best.distance)
        if best.hold > 1:
            self.plans[seat] = f, best, hp
        return self._action(hero, best)

    @staticmethod
    def _action(hero, plan):
        # C while a normal attack is still active opens the item wheel.
        # Preserve the warning and arm the block on the first free frame.
        if plan.role == 32 and plan.key & C and hero["mode"] == 3:
            return 0, "等普通攻击收招再挡张郃"
        return plan.key, plan.reason
