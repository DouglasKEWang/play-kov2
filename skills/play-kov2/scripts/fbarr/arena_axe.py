"""大陆 204，单人 C、单徐晃。每场新建 Guard，已有应对优先。

仅在单敌分支旧表缺项时调用 decide(frame, state, combat, motion)。
返回 None 交回常规判断，(0, 说明) 表示明确松手，避免自动追入斧线。
双首领应显式传 paired=True。发现过双敌也会禁用到本场结束。
"""

if __package__:
    from .pgm import DOWN, UP
else:
    from pgm import DOWN, UP
if __package__:
    from .reactions import PLAYER_ROLES
else:
    from reactions import PLAYER_ROLES


def _ground(body):
    return all(type(body.get(k)) is int for k in ("world_x", "world_y", "vertical_offset", "mode"))


def _actor(state, combat, motion, slot):
    if state.get("chapter_signal") != 8 or any(
        state.get(k) for k in ("transition", "pause_combat", "position_suspended", "prompt", "horse_race")
    ):
        return
    players = state.get("players") or {}
    if set(players) != {1} or any((combat.get(i) or {}).get("hp") for i in (37, 38, 39)):
        return
    p = players[1] or {}
    portrait = p.get("character_id")
    if (
        type(portrait) is not int
        or not 0 <= portrait < len(PLAYER_ROLES)
        or p.get("position_valid") is not True
        or p.get("panel_closed") is not True
        or p.get("open_panel")
        or p.get("form_hint")
    ):
        return
    hero, boss = combat.get(36) or {}, combat.get(slot) or {}
    own, foe = motion.get(36) or {}, motion.get(slot) or {}
    if (
        hero.get("role") != PLAYER_ROLES[portrait]
        or hero.get("form") != hero.get("role")
        or type(hero.get("hp")) is not int
        or not 1 <= hero["hp"] <= 128
        or (boss.get("role"), boss.get("form")) != (39, 39)
        or type(boss.get("hp")) is not int
        or not 1 <= boss["hp"] <= 1056
        or not _ground(own)
        or not _ground(foe)
        or own["mode"] != 2
        or own["vertical_offset"]
        or foe["mode"] not in (2, 3)
        or not -112 <= foe["vertical_offset"] <= 0
    ):
        return
    return slot, portrait, hero["hp"], boss["hp"], p.get("weapon_id_hint")


class Guard:
    """已确认活体从走步切为起斧时，沿纵向让出落点。没有攻击或耗气键。"""

    def __init__(self, *, paired=False):
        self.paired = bool(paired)
        self.previous = None
        self.clear()

    def clear(self):
        self.step = self.started = self.moved = None

    def decide(self, frame, state, combat, motion):
        slots = [i for i in range(28, 36) if (combat.get(i) or {}).get("hp")]
        if len(slots) > 1:
            self.paired = True
        if self.paired or len(slots) != 1:
            self.previous = None
            self.clear()
            return
        (slot,) = slots
        owner = _actor(state, combat, motion, slot)
        last = self.previous
        if not owner:
            self.previous = None
            self.clear()
            return
        hero, enemy = motion[36], motion[slot]
        x, y = hero["world_x"], hero["world_y"]
        bx, by, z, mode = (enemy[k] for k in ("world_x", "world_y", "vertical_offset", "mode"))
        self.previous = (frame, owner, mode, bx, by, y, z)
        if not last or last[0] != frame - 1 or owner != last[1] or mode != 3:
            self.clear()
            return
        _, _, prior, old_x, old_y, old_self_y, old_z = last
        gap, dy = abs(bx - x), by - y
        # Faint first frame of mode 3 can still be outside the sprite list.
        # Only trust a grounded, consecutive transition in the same live slot.
        if prior == 2:
            self.clear()
            if (
                z
                or old_z
                or abs(bx - old_x) > 12
                or abs(by - old_y) > 6
                or not 140 <= gap <= 330
                or abs(dy) > 16
            ):
                return
            step = DOWN if dy < 0 or dy == 0 and y < 195 else UP
            # Do not steer through his line to get away from the upper/lower wall.
            if (step == DOWN and by > 214) or (step == UP and by < 182):
                return
            self.started = self.moved = frame
            self.step = step
        if self.step is None:
            return
        if y != old_self_y:
            self.moved = frame
        separation = -dy if self.step == DOWN else dy
        if (
            frame - self.started >= 96
            or gap > 345
            or abs(by - old_y) > 6
            or separation < -3
            or separation > 42
            or (separation < 30 and (frame - self.started >= 27 or frame - self.moved >= 6))
        ):
            self.clear()
            return
        if separation >= 30:
            return 0, "已错开徐晃斧线，等他收招"
        return self.step, "徐晃起斧，先纵移让出落点"
