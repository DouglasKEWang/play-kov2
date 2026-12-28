"""One free solo battle seat: finish a dodge and counter a clustered wave.

Called after mission actions and defense, before selecting a new melee target.
A frame spent on an objective, defense or a chain breaks any unfinished input.
This policy only reads current bodies; the caller owns game time and the pad.
"""
if __package__:
    from . import reactions
    from .live_chain import _body, SPEARS
    from .live_moves import motion_key
    from .live_squad import _target
    from .pgm import C, DOWN, LEFT, RIGHT, UP
else:
    import reactions
    from live_chain import _body, SPEARS
    from live_moves import motion_key
    from live_squad import _target
    from pgm import C, DOWN, LEFT, RIGHT, UP


# Combat role, not HUD order. No half-circle healing in solo and no
# single-target Rising Dragon against a pack. Check the equipped weapon.
WAVES = {
    0: ("236B", "回风扫叶"), 11: ("236B", "回风扫叶"),
    1: ("28B", "火牛撼地"), 12: ("28B", "火牛撼地"),
    2: ("28B", "狂风术"), 13: ("236B", "日月双华"),
    3: ("236B", "暴雪术"), 14: ("28B", "贯山箭"),
    4: ("28B", "滚石阵"), 15: ("28B", "滚石阵"),
    5: ("46B", "落雷术"), 16: ("236B", "洪水术"),
    6: ("236B", "暴雪术"), 17: ("236B", "暴雪术"),
    8: ("46B", "落雷术"), 19: ("236B", "滚石阵"),
    9: ("46B", "江东怒吼"), 20: ("46B", "江东怒吼"),
}
# In a crowd, do not count a downed body, a boss entering before the
# nameplate, a friendly NPC or the rearmost off-screen wave.
INFANTRY = (50, 53, 58, 59, 60)


def _wave(foes, combat, motion, hero):
    """Visible/live infantry with feet close to ours, keyed by battle slot."""
    nearby = {}
    for e in foes:
        if e.get("is_boss") or not _target(e, combat, motion):
            continue
        slot = 27 + e["slot"]
        body, enemy = motion[slot], combat[slot]
        if (enemy["role"] not in INFANTRY or body["mode"] not in (2, 3, 6)
                or abs(body["vertical_offset"]) > 28):
            continue
        dx = body["world_x"] - hero["world_x"]
        dy = body["world_y"] - hero["world_y"]
        if abs(dx) <= 145 and abs(dy) <= 48:
            nearby[slot] = dx, dy, enemy["role"]
    return nearby


def _rider(s, combat, motion, hero):
    """The visible boss bar and the actual horse survive gaps in the sprite list."""
    bar, actor, body = s.get("boss") or {}, combat.get(28, {}), motion.get(28, {})
    if (bar.get("name") != "夏侯惇" or bar.get("slot") not in (1, None)
            or actor.get("role") != 29 or (actor.get("hp") or 0) <= 1
            or not _body(body) or body["mode"] != 3):
        return
    dx = body["world_x"] - hero["world_x"]
    dy = body["world_y"] - hero["world_y"]
    if abs(dx) > 295 or abs(dy) > 36:
        return
    if body.get("attack_group") in (2, 3) and abs(dy) <= 13 and 14 <= abs(dx) <= 134:
        return (LEFT if dx < 0 else RIGHT) | C, "夏侯惇正面突进，朝来向挡"
    if abs(dy) >= 22:
        return 0, "已错开夏侯惇，等收招再靠近"
    # A vertical escape normally goes away from the horse. Near a lane
    # boundary cross it instead of pushing into an impassable wall.
    up = body["world_y"] >= 211 or (body["world_y"] >= 181 and dy >= 0)
    return UP if up else DOWN, "避开夏侯惇的冲撞线"


class Duel:
    def __init__(self):
        self.frame = self.identity = self.cast = None
        self.ready_at = 0

    def decide(self, f, s, combat, motion):
        p = s.get("players", {}).get(1)
        actor, hero = combat.get(36, {}), motion.get(36, {})
        role, hp = actor.get("role"), actor.get("hp")
        if (not s.get("chapter") or not reactions.ready(p) or not _body(hero)
                or not hp or role not in WAVES or actor.get("form") != role
                or reactions.identified_players(s).get(1, (None, None))[1] != role
                or hero["mode"] != 2 or hero["vertical_offset"]
                or any(s.get(k) for k in ("prompt", "transition", "exit_hint", "horse_race",
                                          "position_suspended", "pause_combat"))):
            self.cast = None
            return
        weapon = p.get("weapon_id_hint")
        identity = (s.get("chapter_signal"), s.get("phase_byte"), role, p.get("lives_with_current"), weapon)
        if identity != self.identity or self.frame is None or f <= self.frame:
            self.ready_at = f
        if self.frame != f - 1 or identity != self.identity:
            self.cast = None
        self.frame, self.identity = f, identity
        if s.get("boss") or s.get("second_boss"):
            self.cast = None
            return _rider(s, combat, motion, hero)

        # Keep opening meter for the rider and hold one bar on later waves.
        # Ordinary attacks take precedence
        # against an isolated target even at full meter.
        bars = p.get("gauge_full")
        if (s["chapter"] == 1 or not self.cast and f < self.ready_at
                or type(bars) is not int or not 2 <= bars <= 5
                or not weapon or role in (9, 20) and weapon != "0x0254"
                or role in (2, 13) and weapon not in SPEARS
                or role == 16 and weapon == "0x0261"
                or s.get("fire_sites") or s.get("well") or s.get("refuge_cart")):
            self.cast = None
            return
        move, name = WAVES[role]
        rows = _wave(s.get("enemies", ()), combat, motion, hero)
        if self.cast:
            began, side, life, old_bars, slot, foe = self.cast
            current = rows.get(slot)
            if (hp != life or old_bars != bars or not current or current[2] != foe
                    or len(rows) < 2 or move == "236B" and (current[0] < 0) != (side == LEFT)):
                self.cast = None
                return 0, "兵阵或状态改变，取消施招"
            key = motion_key(move, side, f-began)
            if key is None:
                self.cast = None
                return 0, "核对耗气与敌军位置"
            return key, name
        if len(rows) < 3:
            return
        left = reactions.face_left(s, p)
        slot = min(rows, key=lambda k: abs(rows[k][0]) + 3*abs(rows[k][1]))
        dx, dy, foe = rows[slot]
        if (left is None or abs(dx) > 112 or abs(dy) > 25
                or move == "236B" and left != (dx < 0)):
            return
        side = LEFT if left else RIGHT
        self.cast = f, side, hp, bars, slot, foe
        self.ready_at = f + 260
        return motion_key(move, side, 0), name
