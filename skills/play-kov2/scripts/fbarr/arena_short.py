"""Contextual solo C maneuvers. Each choice is grounded in observed fighters, never a game frame number."""

if __package__:
    from .pgm import LEFT as L, RIGHT as R, UP as U, DOWN as V, A, B, C
else:
    from pgm import LEFT as L, RIGHT as R, UP as U, DOWN as V, A, B, C
if __package__:
    from .live_moves import STYLES, motion_key
else:
    from live_moves import STYLES, motion_key
if __package__:
    from .weapon_data import blocked, CHALLENGE
else:
    from weapon_data import blocked, CHALLENGE
if __package__:
    from .reactions import PLAYER_ROLES
else:
    from reactions import PLAYER_ROLES
if __package__:
    from .arena_rounds import OFFICERS
else:
    from arena_rounds import OFFICERS

CASTS = {
    0: ("236B", "46B", "28B"),
    11: ("236B", "46B", "28B"),
    1: ("28B", "236B", "82B"),
    12: ("41236B", "28B", "236B", "82B"),
    2: ("82B", "46B", "28B", "236B"),
    13: ("236B", "46B", "28B"),
    3: ("236B", "46B", "28B", "82B"),
    14: ("28B", "46B", "236B"),
    4: ("28B", "46B", "82B", "236B"),
    15: ("28B", "46B", "82B", "236B"),
    5: ("46B", "28B", "236B", "82B"),
    16: ("41236B", "28B", "236B"),
    6: ("236B", "28B", "46B"),
    17: ("41236B", "236B", "28B"),
    8: ("82B", "41236B", "46B", "28B"),
    19: ("236B", "41236B", "28B"),
    9: ("46B", "28B", "236B"),
    20: ("28B", "46B", "236B"),
}


# The allowed range is capped by what was actually read for this hand.
def casts(role, held):
    try:
        key = int(held, 16) - 512
        hero = PLAYER_ROLES.index(role)
        if key not in CHALLENGE[hero % 9]:
            return ()
        denied = blocked(hero, key)
        if denied is None:
            return ()
    except (ValueError, TypeError):
        return ()
    return tuple(move for move in CASTS[role] if move[:-1] not in denied)


def legal_special(hero, held, bars, mode, z, move):
    """Check the weapon and the actual stance, independently of the list of preferred moves."""
    if type(bars) is not int or not 1 <= bars <= 5:
        return False
    if hero in (4, 13) and move == "236B" and not (mode in (3, 6) and z < 0):
        return False
    equipment = CHALLENGE[hero % 9]
    if held is not None:
        try:
            token = int(held, 16) - 512
        except (ValueError, TypeError):
            return False
        if token not in equipment:
            return False
        equipment = (token,)
    return bool(equipment) and all(
        (ban := blocked(hero, token)) is not None and move[:-1] not in ban for token in equipment
    )


def troop(c, m, slot):
    a, t = c.get(slot) or {}, m.get(slot) or {}
    if (
        type(a.get("role")) is not int
        or type(a.get("hp")) is not int
        or a["hp"] <= 0
        or a["role"] != a.get("form")
        or any(type(t.get(k)) is not int for k in ("world_x", "world_y", "mode", "vertical_offset"))
    ):
        return
    return (
        a["role"],
        a["hp"],
        t["world_x"],
        t["world_y"],
        t["mode"],
        t["vertical_offset"],
        t.get("attack_group") or 0,
    )


def scan(c, m, slots):
    me = troop(c, m, 36)
    if not me:
        return
    # Cheng Yu can reuse a defeated partner’s slot for a wooden soldier.
    targets = [
        (slot, t)
        for slot in slots
        if slot in range(28, 36) and (t := troop(c, m, slot)) and t[0] in OFFICERS
    ]
    if not targets:
        return
    return me, tuple(
        sorted(
            targets,
            key=lambda pair: abs(pair[1][2] - me[2])
            + 4 * abs(pair[1][3] - me[3])
            + (62 if pair[1][4] == 8 else 0),
        )
    )


def face(me, t):
    return R if t[2] >= me[2] else L


def feature(me, targets, p):
    return (p.get("weapon_id_hint"), p.get("gauge_full"), *me, *(a for i, t in targets for a in (i, *t)))


def masks(move, me, targets):
    t = targets[0][1]
    f = face(me, t)
    b = R if f == L else L
    h = U if t[3] < me[3] else V
    taps = (A, 0, 0, 0)
    fast = taps * 6
    dirs = {"上": U, "下": V, "进": f, "退": b, "上进": U | f, "上退": U | b, "下进": V | f, "下退": V | b}
    if move == "41236B" and me[0] == 12:
        # 龙炮以 B 起手，随即换按 A。只发一段，后续由新局面决定。
        return (b, b, b | V, b | V, V, V, V | f, V | f, f | B, f | B) + (A,) * 20
    if move == "续按A":
        return (A,) * 24
    # Sun Quan's airborne attack needs fresh aim at jump age 17.
    # Release first to keep a direction from becoming a B special.
    if move == "原地跳" and me[0] == 9:
        return (0, 0) + (B,) * 4 + (0,) * 13
    if move == "原地跳":
        return (0, 0, B, B) + (0,) * 18
    if move == "空中下刺":
        return (V, V | A, V | A, 0, 0, 0, 0, 0, 0)
    if move == "追加一击":
        return (A, 0, 0, 0, 0, 0, 0, 0)
    if move == "连打":
        return fast
    if move == "点按":
        return (A, 0, 0, 0, 0, 0, 0) * 3
    if move == "起手":
        return (f,) * 3 + (0,) * 2 + taps * 5
    if move == "回身":
        return (b,) * 3 + (0,) * 2 + taps * 5
    if move == "拉齐":
        return (h,) * min(11, round(abs(t[3] - me[3]) / 1.6)) + (0,) * 2 + taps * 4
    if move == "冲撞":
        return (f,) * 3 + (0, 0) + (f,) * 3 + (A,) * 2 + (0,) * 2 + taps * 3
    if move == "蹲避":
        return (V,) * 2 + (V | B,) * 3 + (0,) * 14
    if move == "突围":
        return (A | B,) * 2 + (0,) * 14
    if move == "跳攻":
        return (0,) * 2 + (f | B,) * 3 + (f,) * 6 + taps * 4
    if move == "稳住":
        return (0,) * 12
    if move in dirs:
        return (dirs[move],) * 16 + (0,) * 2
    if move in ("挡", "背挡", "长挡"):
        return (C | (b if move == "背挡" else f),) * (29 if move == "长挡" else 16) + (0,)
    if move == "快刺":
        return (V, V | f, f | A, f | A, 0, 0) + taps * 5
    if move == "快挑":
        return (V, U | A, U | A, 0, 0) + taps * 5
    if move in ("28A", "236A", "6A", "46B", "28B", "82B", "236B", "41236B"):
        keys = []
        for j in range(16):
            k = motion_key(move, f, j)
            if k is None:
                break
            keys.append(k)
        return tuple(keys) + (0,) * 2 + (taps * 4 if move.endswith("A") else (0,) * 11)
    raise ValueError("未知招式")


def needle_pose(role, mode, z, move):
    if role == 6:
        return mode in (3, 6) and z < 0
    if role == 17:
        # An uncommitted jump reads 2 even at the apex. Mode 6 is often
        # a different move already in progress, so do not start one there.
        if move == "空中下刺":
            return mode == 2 and z <= -35
        return mode in (2, 3, 6) and z < 0
    return False


def air_response(move, f, me, targets, prior):
    """A held hit frame may repeat. Allow two distinct contacts, each with a fresh drop."""
    slot, e = targets[0]
    ready = needle_pose(me[0], me[4], me[5], move)
    contact = (
        ready
        and prior
        and prior[:4] == (f, me[1], slot, e[0])
        and e[1] < prior[4]
        and prior[5] < (1 if me[0] == 17 else 2)
    )
    if not ready or (move == "追加一击" and not contact):
        return (0,) * 8, None
    seq = masks(move, me, targets)
    count = 0 if move == "空中下刺" else prior[5] + 1
    return seq, (f + len(seq), me[1], slot, e[0], e[1], count)


def options(me, targets, p, can_cast=True):
    role, hp, x, y, mode, z, grp = me
    base = STYLES[role]
    e = targets[0][1]
    dx, dy = e[2] - x, e[3] - y
    step = "下" if dy < 0 or (dy == 0 and y < 192) else "上"
    if y < 174:
        step = "下"
    if y > 215:
        step = "上"
    fall = "上" if step == "下" else "下"
    name = base.finish
    high_level = "快挑" if name == "28A" else "快刺"
    energy = casts(role, p.get("weapon_id_hint")) if can_cast and p.get("gauge_full") else ()
    if role in (4, 15):
        energy = tuple(
            c
            for c in energy
            if legal_special(
                PLAYER_ROLES.index(role), p.get("weapon_id_hint"), p.get("gauge_full"), mode, z, c
            )
        )
    if abs(dx) > 153:
        branch = [
            name,
            "挡",
            step + "进",
            high_level,
            "进",
            "跳攻",
            step,
            "拉齐",
            "冲撞",
            fall + "进",
            "稳住",
        ]
    elif abs(dy) > 21:
        branch = [
            "拉齐",
            name,
            "进" if abs(dx) > base.reach else "连打",
            fall + "进",
            high_level,
            fall,
            "挡",
            "退",
            "起手",
            step,
            "28A",
            "236A",
        ]
    elif e[4] == 3:
        branch = [
            "挡",
            high_level,
            name,
            "连打",
            step,
            fall,
            "起手",
            "跳攻",
            step + "进",
            "长挡",
            "退",
            "28A",
            "236A",
            "背挡",
            "突围",
        ]
    else:
        branch = [
            "连打" if abs(dx) < base.reach else "起手",
            name,
            high_level,
            "拉齐",
            "起手",
            "28A",
            "236A",
            "挡",
            "进",
            "点按",
            step,
            "冲撞",
            "跳攻",
            "退",
            "回身",
            "背挡",
        ]
    if mode in (3, 6):
        branch = ["连打", name, "快挑", "快刺", *branch]
    if energy:
        branch = list(energy) + branch if p["gauge_full"] == 5 else branch[:2] + list(energy) + branch[2:]
    if hp < 20 and "突围" in branch:
        branch.remove("突围")
    return list(dict.fromkeys(branch))
