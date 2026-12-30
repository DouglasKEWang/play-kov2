"""Short, interruptible China 204 attack decisions, shared by the four seats.

The policy has no access to a game instance. An owner calls begin() once per
observation and engage() only for seats that are free to fight. Distances are
measured between feet in world space, not moving weapon sprites.
"""
from dataclasses import dataclass

if __package__:
    from .pgm import A, DOWN, UP, LEFT, RIGHT
    from .reactions import face_left, ready, PLAYER_ROLES
    from .live_moves import STYLES, motion_key
else:
    from pgm import A, DOWN, UP, LEFT, RIGHT
    from reactions import face_left, ready, PLAYER_ROLES
    from live_moves import STYLES, motion_key


PANG, BLOOD = 8, 13
HERO = {PANG: 7, BLOOD: 11}  # dedicated routes
HUD = {role: idx for idx, role in enumerate(PLAYER_ROLES)}
GOALS = ("auto", "score", "damage")
TAP, FLY, LAUNCH, SPIKE, THRUST = "普通攻击", "飞天", "大鹏展翅", "指地成钢", "梨花刺"
SPEARS = {"0x0242", "0x0243"}
SWORDS = {"0x0251", "0x0252", "0x0253"}
# Start of the first impact window, timeout, maximum horizontal impact range.
# The second hit of a launcher is not a second command.
WINDOWS = {TAP: (4, 34, 118), FLY: (3, 32, 136), LAUNCH: (8, 37, 160),
           SPIKE: (18, 58, 192), THRUST: (14, 54, 236), "6A": (4, 40, 285),
           "236A": (7, 49, 226), "28A": (6, 47, 174)}


def _body(m):
    return all(type(m.get(k)) is int for k in ("world_x", "world_y", "vertical_offset", "mode"))


def _contested(seat, target, combat, motion):
    """Reject attribution when another live attack can reach the same lane."""
    for other in range(36, 40):
        if other == seat + 35 or not combat.get(other, {}).get("hp"):
            continue
        ally = motion.get(other, {})
        if not _body(ally):
            return True
        if (ally["mode"] in (3, 6) and abs(ally["world_y"] - target["world_y"]) <= 25
                and abs(ally["world_x"] - target["world_x"]) <= (176 if ally["mode"] == 3 else 320)):
            return True
    return False


def _keys(move, side, age):
    # Only a single motion is buffered. No follow-up A is queued.
    if move == TAP:
        return A if age < 3 else 0
    command = {LAUNCH: "28A", SPIKE: "28A", THRUST: "236A", FLY: "6A"}.get(move, move)
    return motion_key(command, side, age) or 0


@dataclass
class Attempt:
    identity: tuple
    slot: int
    side: int
    hp: int
    own_hp: int
    frame: int
    move: str
    started: int
    last_hit: int = -1
    hits: int = 0
    taps: int = 0
    flights: int = 0
    hit: bool = False
    chasing: bool = False
    last_damage: int = 0
    spikes: int = 0
    above: int = 0
    align: bool = False


class Chains:
    """Per-seat ownership. Calling code can preempt a seat even on the A frame."""

    def __init__(self, goal="auto"):
        if goal not in GOALS:
            raise ValueError("连招偏好应为 auto、score 或 damage")
        self.goal = goal
        self.active = {}
        self.events = []
        self.frame = self.scene = None
        self.pursued = {}
        self.recover = {}

    def begin(self, f, state, combat=None, motion=None):
        self.events.clear()
        scene = tuple(state.get(k) for k in ("chapter_signal", "phase_byte", "section_signal"))
        if self.frame != f - 1 or self.scene != scene:
            self.active.clear()
            self.pursued.clear()
            self.recover.clear()
        self.frame, self.scene = f, scene
        for seat, a in list(self.active.items()):
            if a.frame != f - 1:
                self.cancel(seat, "优先操作接管")
            elif combat is not None and motion is not None:
                self._last_contact(seat, a, state, combat, motion)

    def _contact(self, i, a, hero, foe, gap, dy, combat, motion):
        age = self.frame - a.started
        earliest, timeout, reach = WINDOWS[a.move]
        mode = hero["mode"]
        active = mode == 3 if a.move == TAP else mode == 6
        # Some directional commands also deal damage in a standing pose.
        # Record contact following the input, never infer a move animation.
        if a.move == "6A" or (a.identity[0] == 20 and a.move == "236A"):
            active = mode in (3, 6)
        lingering = a.move == SPIKE and a.hit and age <= 108
        return (age >= earliest and (a.hit or age <= timeout) and (active or lingering)
                and foe["mode"] == 8 and abs(dy) <= 18 and gap <= reach + (60 if a.hit else 0)
                and not _contested(i, foe, combat, motion))

    def _confirmed(self, i, a, hp, mode):
        damage = a.last_damage = a.hp - hp
        a.hp, a.last_hit, a.hit = hp, self.frame, True
        a.hits += 1
        a.taps += int(a.move == TAP)
        self._log(i, a, "命中", damage=damage, owner_mode=mode, terminal=hp == 0)

    def _last_contact(self, i, a, state, combat, motion):
        # A defeated enemy drops out of the target list on the damage
        # frame. Observe that final hit without scheduling another input.
        slot = 27+a.slot
        target = combat.get(slot, {})
        if target.get("hp") != 0 or a.hp <= 0:
            return
        owner, p = combat.get(35+i, {}), state.get("players", {}).get(i, {})
        hero, foe = motion.get(35+i, {}), motion.get(slot, {})
        role = a.identity[0]
        if (not _body(hero) or not _body(foe) or not ready(p) or p.get("character_id") != HUD[role]
                or owner.get("role") != role or owner.get("form") != role or owner.get("hp") != a.own_hp
                or p.get("weapon_id_hint") != a.identity[1]
                or (target.get("role"), target.get("form")) != a.identity[3:]
                or any(state.get(k) for k in ("transition", "prompt", "position_suspended", "pause_combat"))):
            return
        dx, dy = foe["world_x"]-hero["world_x"], foe["world_y"]-hero["world_y"]
        if abs(dx) > 6 and (dx < 0) != (a.side == LEFT):
            return
        if self._contact(i, a, hero, foe, abs(dx), dy, combat, motion):
            self._confirmed(i, a, 0, hero["mode"])

    def finish(self, pads):
        """Drop requests that lost ownership to an objective, guard or veto."""
        for i, a in list(self.active.items()):
            if (a.frame != self.frame or i > len(pads)
                    or (not a.hit and _keys(a.move, a.side, self.frame - a.started) != pads[i-1])):
                self.cancel(i, "优先操作接管")

    def target(self, seat, targets):
        a = self.active.get(seat)
        if a is not None:
            return next((e for e in targets if e["slot"] == a.slot), None)

    def _log(self, i, a, kind, **info):
        self.events.append(dict(seat=i, slot=a.slot, move=a.move, event=kind,
                                hits=a.hits, hp=a.hp, **info))

    def cancel(self, i, reason):
        a = self.active.pop(i, None)
        if a and not (a.hp == 0 and a.hit):
            self._log(i, a, "停止", reason=reason)
        return 0, reason

    def _issue(self, i, a, move):
        a.started, a.move, a.hit, a.chasing = self.frame, move, False, False
        if move == FLY:
            a.flights += 1
        elif move == SPIKE:
            a.spikes += 1
            a.align = False
        if move in ("28A", "236A", "6A"):
            self.recover[i] = self.frame + 58
        self._log(i, a, "出招")
        return _keys(move, a.side, 0), move

    def _chase(self, i, a, dx, dy, reach):
        # Re-evaluate direction and lane every tick. Never run out the
        # previous mask for a memorized number of frames.
        key = (DOWN if dy > 0 else UP) if abs(dy) > 5 else 0
        if dx > reach:
            key |= a.side
        if not a.chasing and key:
            self._log(i, a, "追击", gap=dx, lane=dy)
            a.chasing = True
        return key, "追击补位" if key else "等落点"

    def obscured(self, i, state, combat, motion, targets):
        """Keep an identified airborne body over a brief gap in the sprite list."""
        a = self.active.get(i)
        if not a or a.move != SPIKE or not a.hits or a.identity[3] != 45:
            return
        p = state.get("players", {}).get(i)
        if ready(p) and self.target(i, targets) is not None:
            return
        body = motion.get(27 + a.slot, {})
        camera = (state.get("camera") or {}).get("x")
        if (not p or not _body(body) or body["mode"] != 8 or a.above >= 22
                or type(camera) is not int or not -20 <= body["world_x"]-camera <= 516
                or (not a.above and abs(body["vertical_offset"]) < 100 and ready(p))):
            return self.cancel(i, "浮空目标离场")
        a.above += 1
        return self.engage(state, combat, motion, i, None, crowded=bool(targets), tracked=True)

    def engage(self, state, combat, motion, i, e, *, crowded=False, tracked=False, early_launch=False):
        """Return (buttons, description) or None for an unsupported situation."""
        p = state.get("players", {}).get(i)
        body, hero = combat.get(i+35, {}), motion.get(i+35, {})
        role = body.get("role")
        old = self.active.get(i)
        slot = old.slot if tracked and old else e.get("slot") if e else None
        if old and not tracked:
            old.above = 0
        # A thrust can clip its owner's sprite before the second impact.
        # Only observe the already issued move then. Do not buffer new keys.
        watching = (old and old.move == THRUST and self.frame-old.started >= 9
                    and p and not p.get("position_valid") and hero.get("mode") == 6
                    and ready({**p, "position_valid": True}))
        # A brief camera scroll can also hide our own sprite. Never
        # attack on an absent owner's behalf. Recheck the world bodies.
        clipped = (tracked and old and old.above <= 4 and p and not p.get("position_valid")
                   and ready({**p, "position_valid": True}))
        if (not (ready(p) or watching or clipped) or role not in STYLES or p.get("character_id") != HUD[role]
                or body.get("form") != role or not body.get("hp") or not _body(hero)
                or type(slot) is not int or not 1 <= slot <= 8
                or any(state.get(k) for k in ("pause_combat", "position_suspended", "transition", "prompt"))):
            return self.cancel(i, "玩家或目标不可用") if old else None
        enemy, foe = combat.get(27+slot, {}), motion.get(27+slot, {})
        hp = enemy.get("hp")
        if (not hp or not enemy.get("role") or not _body(foe)
                or not tracked and (e not in state.get("enemies", ()) or not 4 <= e["center_x"] <= 443)):
            return self.cancel(i, "目标离场") if old else None
        gear = p.get("weapon_id_hint")
        identity = (role, gear, slot, enemy["role"], enemy.get("form"))
        dx, dy = foe["world_x"] - hero["world_x"], foe["world_y"] - hero["world_y"]
        side, gap = (LEFT if dx < 0 else RIGHT), abs(dx)
        mode, z = hero["mode"], abs(foe["vertical_offset"])
        if old:
            if (old.identity != identity or old.frame != self.frame - 1 or hp > old.hp
                    or mode not in (2, 3, 6) or body["hp"] < old.own_hp):
                return self.cancel(i, "受击、换装或目标改变")
            if gap > 260 or abs(dy) > 25 or (gap > 6 and side != old.side):
                return self.cancel(i, "距离过远或换边")
            old.frame = self.frame
            action = self._follow(i, old, hp, hero, foe, gap, dy, z, combat, motion, crowded, early_launch)
            if clipped and action[0]:
                return 0, "等脚位恢复"
            if watching and action[0]:
                return self.cancel(i, "出画停止追击")
            return action
        if mode != 2 or hero["vertical_offset"] or foe["mode"] not in (2, 3, 6, 8):
            return 0, "等收招"
        shoot = role in (3, 14) and 128 <= gap <= 248 and abs(dy) <= 10
        distant = (role == PANG and enemy["role"] == 45 and gear in SWORDS and not crowded
                   and 116 < gap <= 152 and not z and foe["mode"] == 2)
        if (gap > 142 and not shoot and not distant) or abs(dy) > 19 or z > 75:
            return None
        if abs(dy) > 9:
            return (DOWN if dy > 0 else UP), "调整脚线"
        facing = face_left(state, p)
        if facing is None:
            return None
        if gap > 6 and facing != (side == LEFT):
            return side, "转向目标"
        if z > 46:
            return 0, "等落点"
        prone = (foe["mode"] == 8 and not z and e["xywh"][3] <= 45)
        if prone:
            # A horizontal body on the ground, not a standing hit-stun.
            # One attempt per knockdown. Do not mash A through a wake-up.
            if (role == BLOOD and gear in SPEARS and 58 <= gap <= 140
                    and self.frame >= self.pursued.get((i, slot), 0)):
                self.pursued[i, slot] = self.frame + 90
                move = THRUST
            else:
                return 0, "等起身"
        elif role not in HERO:
            style = STYLES[role]
            available = self.frame >= self.recover.get(i, 0)
            if shoot and available:
                move = "6A"
            elif available and gap <= style.range_x and (gap > style.reach or crowded or z):
                move = style.finish
            elif gap > style.reach:
                return side, "进入攻击距离"
            else:
                move = TAP
        elif role == PANG:
            if gap > 116 and not distant:
                return side, "靠近刀距"
            move = SPIKE if gap > 82 or (crowded and gap > 64) else TAP
        elif gear not in SPEARS:
            if gap > 88:
                return side, "靠近武器攻击范围"
            move = TAP
        elif z or (crowded and gap >= 74) or gap > 87 and foe["mode"] == 3:
            move = LAUNCH
        elif gap > 100:
            return side, "靠近枪距"
        else:
            move = TAP
        self.active[i] = a = Attempt(identity, slot, side, hp, body["hp"], self.frame, move, self.frame)
        return self._issue(i, a, move)

    def _follow(self, i, a, hp, hero, foe, gap, dy, z, combat, motion, crowded, early_launch=False):
        age = self.frame - a.started
        role, gear = a.identity[:2]
        mode = hero["mode"]
        earliest, timeout, _ = WINDOWS[a.move]
        if hp < a.hp:
            # HIT, score, enemy pose or pickup sparkle alone are not proof.
            # A second spike can still land after Pang Tong has recovered.
            if not self._contact(i, a, hero, foe, gap, dy, combat, motion):
                return self.cancel(i, "归属不明")
            self._confirmed(i, a, hp, mode)
        if not a.hit:
            recovered = role not in HERO and mode == 2 and age > max(earliest + 6, 14)
            if age >= timeout or recovered or (age >= earliest and abs(dy) > 14):
                return self.cancel(i, "未确认命中")
            # The down command itself shifts Pang Tong's foot line.
            if age < earliest and abs(dy) > (14 if a.move == SPIKE else 12):
                return self.cancel(i, "出招前偏线")
            return _keys(a.move, a.side, age), a.move if age < earliest else "等命中"

        elapsed = self.frame - a.last_hit
        spike_track = (a.move == SPIKE and a.identity[3] == 45 and gear in SWORDS and not crowded)
        if foe["mode"] != 8 or elapsed > (90 if spike_track else 60):
            return self.cancel(i, "硬直结束")
        if role not in HERO:
            style = STYLES[role]
            if a.move != TAP:
                if mode == 2:
                    return self.cancel(i, "单招收势")
                return 0, "等收势"
            if elapsed < 3:
                return 0, "确认普通攻击"
            if (gap > style.range_x or abs(dy) > 10 or z > 40
                    or (mode != 3 and mode != 2)):
                return self.cancel(i, "目标离开攻击范围")
            if a.taps < style.taps and gap <= style.reach + 8 and not z:
                return self._issue(i, a, TAP)
            return self._issue(i, a, style.finish)
        if role == PANG:
            if a.move == SPIKE:
                if spike_track and a.spikes < 3 and mode == 2 and not hero["vertical_offset"]:
                    # Only the heavy Meng You body has a measured second
                    # launch and a reachable ground impact after this arc.
                    if a.spikes == 1 and a.hits == 1 and not z and elapsed > 34:
                        return self.cancel(i, "未浮空")
                    if a.spikes == 1 and a.hits < 2 and age > 108:
                        return self.cancel(i, "未确认第二击")
                    a.align = abs(dy) > (1 if a.align else 8)
                    reach = 99 if a.spikes == 1 else 197
                    lane = (UP if dy < 0 else DOWN) if a.align else 0
                    advance = a.side if gap > reach else 0
                    if lane or advance:
                        if not a.chasing:
                            self._log(i, a, "追击", gap=gap, lane=dy)
                            a.chasing = True
                        return lane | advance, "追击地刺落点"
                    if not a.above and a.hits >= a.spikes+1 and (a.spikes == 1 or not z):
                        return self._issue(i, a, SPIKE)
                    return 0, "确认地刺落点"
                if mode == 2 and (a.hits >= 2 or elapsed >= 54):
                    return self.cancel(i, "指地成钢结束")
                return 0, "观察指地成钢"
            if gear not in SWORDS or a.taps >= 12 or (a.taps >= 9 and a.last_damage <= 1) or z > 0:
                return self.cancel(i, "刀段结束")
            if a.taps % 3:
                if elapsed < 3:
                    return 0, "确认刀段"
                if gap <= 93 and abs(dy) <= 10 and mode == 3:
                    return self._issue(i, a, TAP)
                return self.cancel(i, "刀距不足")
            if mode != 2:
                return 0, "等三刀收招"
            # Keep the hit counter or give the next volley a fresh damage
            # scale. The late window is only open while the foe is reeling.
            reset = a.taps == 6 and (self.goal == "damage" or
                                     self.goal == "auto" and hp >= 80 and not crowded)
            deadline = 27 if reset else 26
            if elapsed > 32 or gap > 120:
                return self.cancel(i, "错过追刀")
            if (gap > 82 or abs(dy) > 9 or
                    (elapsed < deadline and (reset or gap >= 60))):
                return self._chase(i, a, gap, dy, 54)
            return self._issue(i, a, TAP)

        if gear not in SPEARS:
            return self.cancel(i, "武器未确认可接枪招")
        if a.move == TAP:
            if a.taps < 4:
                if elapsed < 3:
                    return 0, "确认枪段"
                if gap > 108 or abs(dy) > 10 or z > 24:
                    return self.cancel(i, "超出枪距")
                if early_launch and a.taps == 3 and gap <= 96 and not z:
                    return self._issue(i, a, LAUNCH)
                if a.taps == 3 and (self.goal == "score" or (crowded and self.goal == "auto")):
                    return self._issue(i, a, FLY)
                return self._issue(i, a, TAP)
            if gap > 142 or abs(dy) > 10 or z > 36:
                return self.cancel(i, "枪段结束")
            return self._issue(i, a, THRUST if gap > 96 else LAUNCH)
        if a.move == FLY:
            if a.flights >= 3:
                if mode == 6 and elapsed <= 36:
                    return 0, "等飞天落地"
                if (mode == 2 and not hero["vertical_offset"] and elapsed <= 36
                        and gap <= 86 and abs(dy) <= 10 and 12 <= z <= 114):
                    return self._issue(i, a, LAUNCH)
                return self.cancel(i, "飞天结束")
            if elapsed < 13:
                return 0, "确认飞天"
            if mode == 6 and abs(dy) <= 10 and gap <= 95 and z <= 110:
                return self._issue(i, a, FLY)
            return self.cancel(i, "浮空落点过远")
        if mode != 2 or hero["vertical_offset"]:
            return 0, "等枪招收势"
        if a.flights >= 3 or gap > 172 or elapsed > 40 or z > 128:
            return self.cancel(i, "落点不可追")
        if abs(dy) > 9 or gap > 87 or z > 58:
            return self._chase(i, a, gap, dy, 60)
        return self._issue(i, a, FLY)
