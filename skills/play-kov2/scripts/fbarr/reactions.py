"""Frame-sensitive decisions for one locally controlled China M204 duo.

Only game observations come in and pad masks come out. No emulator handles,
sleeping, filesystem access or look-ahead in the policy.
"""
from dataclasses import dataclass

if __package__:
    from .pgm import UP, DOWN, LEFT, RIGHT, C
else:
    from pgm import UP, DOWN, LEFT, RIGHT, C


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


def _response(state, body, enemy, old, hero, group, cue):
    dx = body["world_x"] - hero["world_x"]
    dy = body["world_y"] - hero["world_y"]
    # One calibrated follow-up starts just before Blood Zhao Yun lands.
    # Pre-hold the lane input there, never treat that mode as guardable.
    landing = (group == 5 and hero.get("character_id") == 11 and hero["mode"] == 6
               and -8 <= hero.get("vertical_offset", 1) <= 0)
    if abs(dx) > cue.range_x or abs(dy) > cue.lane or (hero["mode"] != 2 and not landing):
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
    def __init__(self):
        self.reset()

    def reset(self):
        self.previous = None
        self.group = 0
        self.held = {}
        self.frame = None

    def poll(self, frame, state, combat, motion, *, rematch=False):
        """Return overrides by seat. Empty means the ordinary plan stays active."""
        if (state.get("chapter") != 1 or state.get("pause_combat")
                or (state.get("boss") or {}).get("name") != "夏侯惇"
                or combat.get(28, {}).get("role") != 29 or not combat[28]["hp"]
                or not motion.get(28)):
            self.reset()
            return {}
        if self.frame is None or self.frame + 1 != frame:
            self.reset()
        self.frame = frame
        body = motion[28]
        group = body["attack_group"] if body["mode"] == 3 else 0
        enemy = next((e for e in state["enemies"] if e["is_boss"] and e["slot"] == 1), None)
        old, self.previous = self.previous, enemy
        watch_rush = rematch and group == 4
        cue = REMATCH_RUSH if watch_rush else XIAHOU.get(group)
        changed = group != self.group
        self.group = group
        if changed:
            self.held.clear()
        out = {}
        if not cue:
            return out
        for seat, role in ((1, 5), (2, 13)):
            p = state["players"].get(seat)
            slot = 35 + seat
            actor = combat.get(slot, {})
            if (not ready(p) or p.get("character_id") != (5 if seat == 1 else 11)
                    or actor.get("role") != role or actor.get("form") != role
                    or not actor.get("hp") or slot not in motion):
                self.held.pop(seat, None)
                continue
            hero = {**p, **motion[slot]}
            if changed or (watch_rush and seat not in self.held):
                key = _response(state, body, enemy, old, hero, group, cue)
                if key is not None:
                    self.held[seat] = (frame + cue.hold, key, actor["hp"])
            if seat in self.held:
                end, key, hp = self.held[seat]
                switched = key in GUARD and ((body["world_x"] < hero["world_x"]) != bool(key & LEFT))
                if frame >= end or actor["hp"] < hp or switched:
                    del self.held[seat]
                    continue
                out[seat] = key
        return out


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
