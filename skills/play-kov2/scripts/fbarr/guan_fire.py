"""Reproduce the first recruitment after the Guan Yu equipment drill, China 204 N."""
from zlib import crc32

from . import kov2_state, live_items
from .pgm import A, B, COIN, D, DOWN, LEFT, RIGHT, START, UP


# This is a drill for one measured position. Do not use its delays in free play.
# Check the scene before taking control, throwing, voting and handing back.
PICTURES = {10935: 0x02982EFC, 13051: 0x95EEFAE3, 13480: 0x7B501E9A,
            13512: 0x8E4DF3C6, 13513: 0xA8144155, 14082: 0x129DF97C,
            14102: 0xD568F057, 14700: 0x627EDAE5, 14894: 0x48AFEDBD,
            15138: 0x5A057984, 15352: 0x11ABEFD4, 16302: 0x28056A09}

# Draw him away from the soldier, hit A twice and retreat to the lower marker.
FINISH_FIRE = (
    (28, DOWN | RIGHT, DOWN | LEFT), (28, DOWN, DOWN), (3, 0, RIGHT), (151, 0, 0),
    (34, RIGHT, 0), (2, A, 0), (14, 0, 0), (4, A, 0), (28, 0, 0),
    (23, UP | LEFT, 0), (25, LEFT, 0), (89, 0, 0), (1, 0, D), (601, 0, 0),
)
# Sidestep each leap. Get back on the landing line and attack together.
BOTH_A = ((4, 0, 0), (4, A, A))
REMATCH = (
    (41, UP | LEFT, UP | LEFT), (29, LEFT, 0), (12, LEFT | DOWN, 0),
    (9, DOWN, DOWN), (2, DOWN, RIGHT), (2, 0, DOWN), (3, A, UP | A),
    *(BOTH_A * 12),
    (44, LEFT, LEFT), (35, RIGHT | UP, RIGHT | UP), (23, 0, RIGHT), (24, 0, 0),
    (18, DOWN, DOWN), (4, LEFT | DOWN, LEFT | DOWN), *(BOTH_A * 12),
    (54, LEFT, LEFT), (22, RIGHT | UP, RIGHT | UP), (13, UP, UP), (22, 0, 0),
    (31, DOWN, DOWN), *(BOTH_A * 9),
)


def fixed_keys(steps):
    for duration, p1, p2 in steps:
        for _ in range(duration):
            yield p1, p2


def require(frame, ok, why):
    if not ok:
        raise RuntimeError(f"F{frame} 关羽劝降练习停止，{why}")


def check_keys(f, keys, s, combat, lit):
    for seat, key in enumerate(keys, 1):
        require(f, not key & (COIN | START), "出现计划外投币或开始")
        if key & B:
            require(f, s.get("prompt") == "surrender", "战斗中不使用 B")
        if key & D:
            require(f, live_items.fire_room(s) and kov2_state.item_ready(s, seat, live_items.FIRE),
                    "投弹前未核实火焰弹")
            if len(lit) >= 3 or f == 13480:
                # The lower sprite is partly visible at F13480. Its reference point
                # is at screen y=225. Match all four world positions and the CRC.
                sites = s.get("fire_sites", ())
                markers = {(p.get("world_x"), p.get("world_y")): p["point"] for p in sites}
                burning = {p["point"] for p in sites if p.get("burning")}
                require(f, keys == (0, D) and f == 13480 and lit == {"upper", "left", "right"}
                        and len(sites) == 4 and markers == kov2_state.FIRE_POINTS and burning == lit
                        and live_items.below_half(s["boss"], combat.get(28, {})),
                        "第四处点火条件不符")


def outcome(f, s, c):
    require(f, all(i in s["players"] and 35 + i in c for i in (1, 2)), "无法核对两名队员")

    def counts(code):
        return [live_items.quantity(s["players"][i], code) for i in (1, 2)]
    return dict(frame=f, hp=[c[n]["hp"] for n in (36, 37)],
                lives=[s["players"][i]["lives_with_current"] for i in (1, 2)],
                bars=[s["players"][i]["gauge_full"] for i in (1, 2)],
                seal=counts(live_items.XIAHOU_SEAL), water=counts(live_items.WATER))


def run(g, controller):
    """Continue the same machine, checking observed effects separately from inputs."""
    require(g.frame, g.frame == 10935, "须从本局关羽换刀后开始")
    lit, ignitions, previous = set(), [], None
    script = iter(())
    ai = controller()
    offer = votes = down = seal = None
    rematch_hp = None
    while True:
        f = g.frame
        if f in PICTURES:
            require(f, crc32(g.screen()) == PICTURES[f], "画面与练习起点或进度不符")
        s, c = kov2_state.read_ram(g.ram(), sprites=True), g.combat()
        boss = s.get("boss") or {}
        body = c.get(28, {})
        hp = body.get("hp") if body.get("role") == 29 and boss.get("name") == "夏侯惇" else None
        if live_items.fire_room(s):
            for site in s["fire_sites"]:
                name = site["point"]
                if site["burning"] and name in kov2_state.FIRE_POINTS.values() and name not in lit:
                    require(f, previous and previous["frame"] == f - 1, "缺少点火前的体力")
                    lit.add(name)
                    ignitions.append(dict(point=name, frame=f, before_hp=previous["hp"],
                                          before_bar=previous["bar"], width=previous["width"]))
                    if len(lit) == 4:
                        require(f, previous["below_half"], "第四处点燃前体力没有低于一半")
        previous = (dict(frame=f, hp=hp, bar=boss.get("hp_pixels"), width=boss.get("hp_width"),
                         below_half=live_items.below_half(boss, body)) if hp is not None else None)
        if s.get("prompt") == "surrender":
            offer = offer or f
            if (s.get("choice_marks") or {}).get("B") == 2:
                votes = votes or f
        if 13051 <= f <= 15352:
            team_hp = [c.get(n, {}).get("hp") for n in (36, 37)]
            if f == 13051:
                require(f, team_hp == [21, 57], "第三处起火时队员体力与练习不符")
                rematch_hp = team_hp
            require(f, team_hp == rematch_hp, "第三处点燃后队员体力变化")
        if f >= 14700 and hp == 0:
            down = down or f
        if (f >= 15352 and not seal and 1 in s["players"]
                and live_items.quantity(s["players"][1], live_items.XIAHOU_SEAL)):
            seal = f
        if f == 16302:
            end = outcome(f, s, c)
            require(f, len(lit) == 4 and offer and votes and down and seal
                    and ignitions[-1]["frame"] < offer < votes < down < seal,
                    "起火、劝降、再战或取令记录不完整")
            require(f, end["lives"] == [2, 2] and end["bars"] == [1, 1]
                    and end["seal"] == end["water"] == [1, 0], "命数、气量或背包不符")
            return dict(ignitions=ignitions, surrender=offer, two_votes=votes, rematch_hp=rematch_hp,
                        rematch_down=down, seal_frame=seal, end=end)
        if f in (13051, 14700):
            script = fixed_keys(FINISH_FIRE if f == 13051 else REMATCH)
        keys = next(script, None)
        if keys is None:
            if f in (14082, 15352):
                ai = controller()
            motion = g.motion() if boss.get("name") == "夏侯惇" else {}
            keys = ai.decide(f, s, c, motion)
        check_keys(f, keys, s, c, lit)
        g.step(1, *keys)
