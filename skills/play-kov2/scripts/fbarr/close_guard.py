"""Melee warnings anchored to current sprites and live party-motion bodies."""
from dataclasses import dataclass

if __package__:
    from .pgm import LEFT, RIGHT, UP, DOWN, C
else:
    from pgm import LEFT, RIGHT, UP, DOWN, C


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


class CloseGuard:
    """Resolve each player independently. Never pre-hold C while airborne."""

    def __init__(self):
        self.plans = {}
        self.seen = {}
        self.axe = None
        self.axe_rise = False

    def observe(self, f, s, combat, motion):
        rows = s.get("sprites", ())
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
        warnings = [cue for slot, role, body, shape, left in self.bodies
                    if (cue := _warning(slot, role, hero, body, shape, left, style))]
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
