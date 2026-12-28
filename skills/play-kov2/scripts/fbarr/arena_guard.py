"""大陆 204 单人 C 模式。Guard 应对牛金、周泰，Evasion 在陌生开局中处理腾空预警。

接战时每帧在常规进攻前调用 Guard.decide。返回 None 就继续其余判断。
实例只属于本轮。短挡/挑击在丢帧、变身、开盘、受创或敌人退场时撤销。
"""

if __package__:
    from .pgm import A, C, DOWN, LEFT, RIGHT, UP
else:
    from pgm import A, C, DOWN, LEFT, RIGHT, UP
if __package__:
    from .reactions import PLAYER_ROLES
else:
    from reactions import PLAYER_ROLES
if __package__:
    from .close_guard import CAO_HOP
else:
    from close_guard import CAO_HOP

# 形状来自 PGM 原生绘制项。位置和威胁计算只用实时脚点。
CHARGE = frozenset((0x2B1574, 0x2B17BD, 0x2B1A6D, 0x2B1DC3))
LANDING = frozenset((0x2A6393, 0x2A65C7, 0x2A67B3))
HOOK_LIFT = frozenset((0x2A6D52, 0x2A7041, 0x2A7411))
HOOK_RETURN = 0x2A7CD9
RISE = {30: frozenset((0x2A5FE9,)), 36: frozenset((0x34D7FA, 0x34D1E6))}


def _body(a, m):
    return (
        type(a.get("hp")) is int
        and a["hp"] > 0
        and a.get("form") == a.get("role")
        and all(type(m.get(k)) is int for k in ("world_x", "world_y", "vertical_offset", "mode"))
    )


def _identity(state, combat, motion):
    if state.get("chapter_signal") != 8 or any(
        state.get(k) for k in ("position_suspended", "transition", "prompt", "horse_race")
    ):
        return
    players = state.get("players") or {}
    if set(players) != {1}:
        return
    p = players[1] or {}
    if (
        p.get("panel_closed") is not True
        or p.get("open_panel")
        or p.get("position_valid") is not True
        and not state.get("pause_combat")
    ):
        return
    portrait = p.get("character_id")
    if type(portrait) is not int or not 0 <= portrait < len(PLAYER_ROLES):
        return
    hero = combat.get(36) or {}
    if (
        hero.get("role") != PLAYER_ROLES[portrait]
        or not _body(hero, motion.get(36) or {})
        or any((combat.get(i) or {}).get("hp") for i in (37, 38, 39))
    ):
        return
    sources = []
    for i in range(28, 36):
        a, m = combat.get(i) or {}, motion.get(i) or {}
        if not a.get("hp"):
            continue
        if a.get("role") not in RISE or not _body(a, m):
            return
        sources.append((i, a["role"]))
    if sources and len(sources) == len({r for _, r in sources}):
        return (portrait, p.get("weapon_id_hint"), tuple(sources))


class Guard:
    """先错线。牛金撞到身前来不及移动时短挡，火钩看回收方向。"""

    def __init__(self, *, try_lift=False):
        self.try_lift = try_lift
        self.last_seen = None
        self.last = self.owner = self.hold = self.press = None
        self.move = None
        self.low = {}
        self.seen = {}
        self.signature = self.since = None

    def decide(self, frame, state, combat, motion):
        owner = _identity(state, combat, motion)
        if owner is None or self.owner != owner or self.last != frame - 1:
            self.hold = self.press = self.move = None
            self.low.clear()
            self.seen.clear()
            self.signature = self.since = None
            self.last_seen = None
        self.owner, self.last = owner, frame
        if not owner:
            return
        # 受击震屏时，camera.y 的负值以无符号数回绕，头像仍对、脚点仍有效。
        # 此时只允许连续两帧纵移/松手，不能发起新格挡、进攻或开盘。
        obscured = bool(state.get("pause_combat"))
        if obscured:
            cy = (state.get("camera") or {}).get("y")
            if (
                state["players"][1].get("position_valid") is not False
                or type(cy) is not int
                or not 65528 <= cy <= 65535
                or self.last_seen is None
                or frame - self.last_seen > 2
            ):
                self.owner = None
                return
            self.hold = self.press = None
        else:
            self.last_seen = frame
        portrait, weapon, sources = owner
        spear = portrait == 2 and weapon == "0x0242"
        h, hp = motion[36], combat[36]["hp"]
        x, y, z, mode = (h[k] for k in ("world_x", "world_y", "vertical_offset", "mode"))
        visible = {}
        for e in (*(state.get("enemies") or ()), *(state.get("edge_attacks") or ())):
            if type(e.get("slot")) is int and type(e.get("shape")) is int and e["shape"] > 0:
                visible.setdefault(e["slot"] + 27, e["shape"])
        # 只短时保留本轮出现过的对手。地面动画、血量和脚点全部不动时交回进攻。
        live = (
            x,
            y,
            z,
            mode,
            hp,
            tuple(
                (
                    i,
                    combat[i]["hp"],
                    visible.get(i),
                    *(motion[i][k] for k in ("world_x", "world_y", "vertical_offset", "mode")),
                )
                for i, _ in sources
            ),
        )
        if live != self.signature:
            self.signature, self.since = live, frame
        elif frame - self.since >= 90:
            self.press = self.hold = self.move = None
            self.low.clear()
            return
        threats = []
        for i, role in sources:
            b = motion[i]
            dx, dy = b["world_x"] - x, b["world_y"] - y
            shape = visible.get(i)
            if shape:
                self.seen[i] = frame
            if i not in self.seen or frame - self.seen[i] > 96 or abs(dx) > 290 or abs(dy) > 28:
                self.low.pop(i, None)
                continue
            # 刚倒地还可能弹起。连续看见其近地姿势，预留回身挥刀的时间。
            if spear and b["mode"] == 8 and shape in RISE[role] and -22 <= b["vertical_offset"] <= 0:
                self.low.setdefault(i, frame)
            else:
                self.low.pop(i, None)
            if spear and role == 30 and shape in LANDING and abs(dx) <= 122:
                # 已从跃肩落下，停止追着后摇走。由正常进攻抓这一下。
                continue
            if b["mode"] in (1, 3, 6) or (i in self.low and frame - self.low[i] >= 3):
                threats.append((abs(dx) + abs(dy) * 2, dy, dx, i, b["mode"], shape))

        if self.press:
            t, i, health = self.press
            if (
                hp == health
                and mode in (2, 6)
                and not z
                and frame - t < 6
                and motion[i]["mode"] in (3, 8)
                and abs(motion[i]["world_x"] - x) <= 64
                and abs(motion[i]["world_y"] - y) <= 18
            ):
                return (DOWN if frame - t < 3 else UP | A), "普通赵云大鹏展翅，截牛金抡钩"
            self.press = None
            if hp != health:
                return

        if self.hold:
            start, key, health = self.hold
            if frame - start < 9 and hp == health and mode in (2, 8) and not z:
                return key, "守住迎击方向"
            self.hold = None
            if mode == 2 and not z:
                return 0, "短挡后松手，重看刀路"
        if not threats or z or mode != 2:
            return
        _, dy, dx, i, stance, shape = min(threats)
        role = combat[i]["role"]
        if abs(dy) > 21:
            return 0, "错开脚线，等钩影或刀势过去"

        if not obscured and role == 30 and stance == 3 and abs(dy) <= 13:
            if (
                self.try_lift
                and spear
                and len(sources) == 1
                and shape in HOOK_LIFT
                and abs(dx) <= 31
                and abs(dy) <= 9
            ):
                self.press = (frame, i, hp)
                return DOWN, "普通赵云贴身截牛金抡钩"
            # 极近处火圈已越过自身，反向收回。按敌人所在侧会漏挡。
            hook = shape == HOOK_RETURN and 0 < abs(dx) <= 28
            if hook or shape in CHARGE and 0 < abs(dx) <= 112:
                side = LEFT if (dx < 0) != hook else RIGHT
                self.hold = frame, side | C, hp
                return side | C, ("牛金火圈已越身，挡回钩" if hook else "牛金跃肩将至，迎面短挡")
        if self.move and self.move[0] == frame - 1:
            side = self.move[1]
        else:
            side = DOWN if dy < 0 or not dy and y < 199 else UP
            if side == UP and y + dy < 191:
                side = DOWN
            elif side == DOWN and y + dy > 225:
                side = UP
        self.move = (frame, side)
        if stance == 8:
            return side, "对手倒地将起，先让过第一击"
        return side, ("牛金钩势，提前错线" if role == 30 else "周泰出刀，先走出刀路")


class Evasion:
    """For an unfamiliar opening. Recheck the lane before each step."""

    def __init__(self):
        self.line = None

    def steer(self, f, s, c, me, targets, hero, seat_slots):
        previous, self.line = self.line, None
        p = (s.get("players") or {}).get(1) or {}
        if (
            s.get("chapter_signal") != 8
            or set(s.get("players") or {}) != {1}
            or p.get("character_id") != hero
            or p.get("lives_with_current") != 1
            or p.get("panel_closed") is not True
            or p.get("open_panel")
            or p.get("form_hint")
            or not p.get("position_valid")
            or me[4:6] != (2, 0)
            or any(
                s.get(k)
                for k in ("prompt", "transition", "position_suspended", "pause_combat", "horse_race")
            )
            or any((c.get(j) or {}).get("hp") and j not in seat_slots for j in range(28, 36))
        ):
            return
        if len(targets) > 2 or not targets:
            return
        x, y = me[2:4]
        if y < 155 or y > 250:
            return
        for slot, foe in targets:
            role, hp, ox, oy, mode, z, kind = foe
            if role not in (26, 29) or mode != 3 or z > 0 or z < -150:
                continue
            if (
                c.get(slot, {}).get("role") != role
                or c[slot].get("form") != role
                or c[slot].get("hp") != hp
                or slot not in seat_slots
            ):
                continue
            dx = abs(x - ox)
            dy = oy - y
            held = (
                previous is not None
                and previous[:4] == (f - 1, me[1], slot, role)
                and f < previous[4]
                and abs(oy - previous[6]) <= 18
                and dx <= 275
                and hp <= previous[7]
            )
            if held:
                end, direction = previous[4:6]
            else:
                if role == 26:
                    if (
                        dx > 265
                        or abs(dy) > 26
                        or z < -78
                        or not any(
                            a.get("slot") == slot - 27 and a.get("shape") in CAO_HOP
                            for a in s.get("enemies") or ()
                        )
                    ):
                        continue
                    end = f + 32
                else:
                    if (
                        dx > 240
                        or kind not in (0, 1)
                        or (kind == 0 and dx < 25)
                        or not -138 <= z <= -32
                        or abs(dy) > 14
                    ):
                        continue
                    end = f + 38
                # Leave room to clear the warning even at the edges of the field.
                direction = DOWN if oy <= 189 else UP if oy >= 221 else UP if dy > 0 else DOWN
            key = 0 if abs(dy) >= 28 else direction
            if direction == UP and y <= 163 or direction == DOWN and y >= 246:
                key = 0
            # Don't move into a second officer's swing or suppress close defence.
            if any(
                q[4] == 3
                and abs(q[2] - x) < 155
                and abs(q[3] - y) < 28
                and (abs(q[3] - y) < 16 or (q[3] > y) == (direction == DOWN))
                for j, q in targets
                if j != slot
            ):
                return
            self.line = (f, me[1], slot, role, end, direction, oy, hp)
            return key, ("曹仁跳劈" if role == 26 else "夏侯惇腾空") + ("，继续错线" if key else "，等落地")
