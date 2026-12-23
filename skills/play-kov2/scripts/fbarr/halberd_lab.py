"""N 一般任务。重走古墓选 A，比较血赵云手中的枪、方天画戟和真方天画戟。"""
from zlib import crc32

if __package__:
    from . import lubu, weapon_data as wd
    from .armor_lab import item_id, require
    from .weapon_lab import commands, play, player, until
else:
    import lubu
    import weapon_data as wd
    from armor_lab import item_id, require
    from weapon_lab import commands, play, player, until

FORK = 184012
# 前十二段普通按键已经在吕布的武器分支验证过，最后一段等到 F184463。
PICKUP = tuple(lubu.TRIALS[FORK]["weapon"][0][:12])
BEAR = ((245, "down", "down"), (479, "right", "right"), (7, "up+left"))
SPEAR, ORDINARY, FIRE = 0x43, 0x3F, 0x5C
HP = {SPEAR: [134, 125, 115, 92], ORDINARY: [132, 121, 108, 80], FIRE: [131, 118, 103, 70]}
# 仅用于隔离换装变量。此路从 F185456 起，为了三组都有同一格气，2P 会损失一命。
STABS = ((4, "down+left", "down"), (4, "down+left", "up+a"))
CYCLE = STABS + ((41, "down+left"),)
BUILD = (((360, "up+left"), (134, "down+left", "down+left"), (4, "down+left", "right"),
          (4, "down+left")) + CYCLE * 21 + STABS +
         ((1, "down+left"), (163, "down+left", "up"), (16, "down+left", "down"),
          (4, "down+left", "left"), (4, "down+left")) + CYCLE * 5 + STABS +
         ((371, "down+left"), (12, "down+left", "down"), (493, "down+left"),
          (350, "down+left", "right"), (227, "down+left", "down"), (5, "", "down"), (81,)))


def equip(key, total):
    if key not in HP or total < 73:
        raise ValueError("三武器对照的编号或按键总时长不符")
    return ((4, "", "c"), (22,), (12, "", "up" if key == FIRE else "up+left"), (9,),
            (4, "", "c"), (17,), (4, "", "" if key == SPEAR else "d"), (total - 72,))


def check_bag(g, key):
    p = player(g, 2)
    current = {i["id"] for i in p["item_candidates"] if i["id"] in {item_id(k) for k in HP}}
    require(p["character_id"] == 11 and not p["open_panel"]
            and current == {item_id(k) for k in HP if k != key},
            f"F{g.frame} 血赵云手持 {item_id(key)}，其余两件在包内")
    require(p["weapon_id_hint"] in (None, item_id(key)), "手持外观和背包一致")


def alive(g, hp, bars, pixels):
    p = player(g, 2)
    require((g.combat()[37]["hp"], p["gauge_full"], p["gauge_pixels"]) == (hp, bars, pixels),
            f"F{g.frame} 血赵云实血和气量")


def bear_hp(g):
    bear = g.combat().get(28, {})
    require(bear.get("role") == 67 and bear.get("fire64") == 96, "第一只熊")
    return bear["hp"]


def position(g, expected):
    p = player(g, 2)
    require((g.frame, p["center_x"], p["lane_y"]) == expected, f"血赵云站位 {expected}")


def standing(g, key):
    g.load(1)
    play(g, BEAR)
    position(g, (185326, 165, 169))
    require(bear_hp(g) == 140, "第一只熊满血")
    g.save(2)
    events = []
    for n in range(6):
        g.load(2)
        hits, last = [], 140
        for f in range(130):
            g.step(1, "up+left", "a" if f < n*16 and f % 16 < 4 else "")
            hp = bear_hp(g)
            if hp != last:
                hits.append((g.frame, hp))
                last = hp
        require([hp for _, hp in hits] == HP[key][:n], f"{item_id(key)} 按 {n} 次 A {hits}")
        if n == 4:
            events = hits
            if key == SPEAR:
                g.save(4)
    return events


def close_attack(g, key, back):
    g.load(1)
    play(g, ((4, "", "d" if back else ""), (56,)) + BEAR + ((20, "up+left"),))
    wielded = SPEAR if back else key
    position(g, (185406, 183, 169))
    check_bag(g, wielded)
    require(bear_hp(g) == 140, "近身熊满血")
    play(g, ((4, "up+left", "right+a"), (3, "up+left")))
    hp = bear_hp(g)
    require(hp == (130 if wielded == SPEAR else 140), "近身飞天首次命中")
    g.step(57, "up+left")
    require(bear_hp(g) == hp, "近身飞天后续")
    return 140-hp


def directions(g, key, *, delayed=False):
    alive(g, 26, 1, 2)
    check_bag(g, key)
    g.save(5)
    out = {}
    for move in wd.MOVES[:3] if delayed else wd.MOVES:
        g.load(5)
        target = g.frame + 64
        for n, mask in commands(move):
            g.step(n, "", mask)
        until(g, target)
        p = player(g, 2)
        expected = 1 if move in wd.blocked(11, key) else 0
        require((p["gauge_full"], p["gauge_pixels"]) == (expected, 2),
                f"{item_id(key)} {move}B 剩气")
        out[move] = p["gauge_full"] * 64 + p["gauge_pixels"]
    return out


def exercise(g):
    require(g.frame == FORK and crc32(g.screen()) == 0x978E0C34, "古墓吕布选择前")
    play(g, PICKUP)
    require(g.frame == 184463 and crc32(g.screen()) == 0x72E02F3C, "选 A 拾取方天画戟")
    check_bag(g, SPEAR)
    g.save(0)
    data = []
    for key in HP:
        g.load(0)
        play(g, equip(key, 132))
        check_bag(g, key)
        g.save(1)
        row = dict(id=item_id(key), weapon=wd.CATALOG[key][0], a_remaining=standing(g, key),
                   forward_loss=close_attack(g, key, False))
        if key != SPEAR:
            row["return_loss"] = close_attack(g, key, True)
        data.append(row)
    g.load(4)
    require(g.frame == 185456 and crc32(g.screen()) == 0xC48E5948, "用枪打熊")
    play(g, BUILD)
    require(g.frame == 188975 and crc32(g.screen()) == 0x46F2D90E, "独立攒气对照")
    alive(g, 26, 1, 2)
    g.save(3)
    for key, row in zip(HP, data):
        g.load(3)
        play(g, equip(key, 151))
        require(g.frame == 189126 and crc32(g.screen()) == (0x42A45268 if key == SPEAR else 0x69705B5F),
                "同一格气换装")
        g.save(6)
        row["b_after"] = directions(g, key)
        for back in ((False,) if key == SPEAR else (False, True)):
            g.load(6)
            play(g, ((24, "", "right"), (13,), (4, "", "d" if back else ""), (58,),
                     (12, "", "right"), (11,)))
            position(g, (189248, 159, 220))
            row["return_b" if back else "delayed_b"] = directions(g, SPEAR if back else key, delayed=True)
    return data


def compare(g):
    def capture(game, record):
        if game.frame == FORK:
            game.save(30)
    lubu.play(g, checkpoint=capture)
    g.load(30)
    return exercise(g)
