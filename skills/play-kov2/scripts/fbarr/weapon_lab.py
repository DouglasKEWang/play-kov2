"""中国版 204 双人武将对战。所有装备均在地面拾取，独立重试只用原机检查点。"""
from itertools import groupby
from zlib import crc32

if __package__:
    from . import duo, pgm, weapon_data as wd
    from .armor_lab import item_id, require
    from .kov2_state import CHARACTERS, read_ram
else:
    import duo
    import pgm
    import weapon_data as wd
    from armor_lab import item_id, require
    from kov2_state import CHARACTERS, read_ram

# HUD 编号和选人菜单的顺序不同。武将对战中，1P 关羽、2P 孔明起步。
CURSOR = {6: 1, 4: 4, 3: 6, 2: 7}
# 单人取物的相对横纵步数，先纵后横。横向负数为左，纵向负数为上。
PICK = {0x4F: (0, -17), 0x50: (15, -17), 0x49: (-17, -12), 0x4A: (0, -8),
        0x46: (-16, 19), 0x47: (-2, 19), 0x5D: (12, 17), 0x43: (26, -17)}
DIR = {"1": pgm.DOWN | pgm.LEFT, "2": pgm.DOWN, "3": pgm.DOWN | pgm.RIGHT,
       "4": pgm.LEFT, "6": pgm.RIGHT, "8": pgm.UP}
MIRROR = str.maketrans("1346", "3164")
# 逐次扣血只算程昱。关羽两种角色的凤翔烈阳刀会出第四刀，此处都只打中三次。
BLADES = {
    0: {0x3D: [5, 9, 12, 18], 0x3E: [5, 10, 13, 20], 0x59: [5, 11, 15]},
    9: {0x3D: [5, 7, 11, 15], 0x3E: [5, 8, 13, 17], 0x59: [5, 9, 14]},
    1: {0x40: [6, 10, 12, 19], 0x41: [7, 11, 13, 21]},
    10: {0x40: [6, 8, 11, 18], 0x41: [7, 9, 13, 20]},
    2: {0x42: [5, 8, 9, 20], 0x43: [6, 10, 11, 24]},
    11: {0x42: [5, 7, 8, 18], 0x43: [6, 8, 10, 21]},
}
# 主表是同一次起手实扣的总量和同目标扣血次数。别用全场 HIT 计数代替。
WALL = {
    6: {0x4E: (41, 5), 0x4F: (46, 5), 0x50: (48, 5)},
    15: {0x4E: (36, 5), 0x4F: (39, 5), 0x50: (43, 5)},
    4: {0x48: (38, 4), 0x49: (47, 4), 0x4A: (42, 2)},
    13: {0x48: (34, 4), 0x49: (40, 4), 0x4A: (44, 3)},
    3: dict.fromkeys(wd.CHALLENGE[3], (41, 4)),
    12: dict.fromkeys(wd.CHALLENGE[3], (36, 4)),
}
ARROW = {
    3: {0x44: [17], 0x46: [24], 0x47: [43], 0x5D: [22, 24]},
    12: {0x44: [10], 0x46: [14], 0x47: [26], 0x5D: [13]},
}
PAIRED = {
    5: {0x48: [9, 8, 12, 12], 0x4C: [18], 0x4D: [12, 10, 15, 15]},
    14: {0x48: [8, 7, 11, 11], 0x4C: [16], 0x4D: [10, 10, 14, 14]},
    7: {0x51: [6, 7, 10, 15], 0x52: [8, 9, 10, 19], 0x53: [8, 9, 10, 18]},
    16: {0x51: [6, 6, 8, 14], 0x52: [7, 8, 8, 17], 0x53: [7, 8, 8, 17]},
    8: {0x54: [6, 11, 17, 25], 0x55: [5, 5, 9, 9, 14, 14, 20, 20]},
    17: {0x54: [5, 10, 15, 22], 0x55: [4, 4, 8, 8, 12, 12, 18, 18]},
}


def play(g, steps):
    for step in steps:
        g.step(*step)


def until(g, frame):
    require(g.frame <= frame, f"准备 F{frame}")
    if g.frame < frame:
        g.step(frame - g.frame)


def seat_of(hero):
    return 2 if hero % 9 in (1, 5, 8) else 1


def player(g, seat):
    return read_ram(g.ram())["players"][seat]


def commands(move, *, left=False, air=False):
    if move not in wd.MOVES or (air and move != "236"):
        raise ValueError("方向 B 输入不在本次对照内")
    steps = [(4, pgm.B), (5, 0)] if air else []
    for i, char in enumerate(move.translate(MIRROR) if left else move):
        steps.append((4, DIR[char] | (pgm.B if i == len(move) - 1 else 0)))
    return steps


def start(g):
    require(g.frame == 0 and g.fps == 60 and g.region == 0, "开机设置")
    play(g, duo.TITLE + duo.ROSTER + ((4, "down"), (20,)) * 2 + duo.JOIN)
    require(g.frame == 2282 and crc32(g.screen()) == 0x95386BF7, "C 模式选人")
    # Leave both cursors at their starting portraits so each hero and pair
    # comparison still begins from the same state, with all three codes set.
    play(g, duo.selection.sequence(2, partner="stay") + ((4, "left"), (4,)) * 4)
    duo.selection.verify(g.frame, g.ram())
    g.save(0)


def select(g, hero):
    g.load(0)
    base, hidden = hero % 9, hero >= 9
    if base in CURSOR:
        if hidden:
            play(g, ((4, "up"), (8,)))
        play(g, ((4, "right"), (8,)) * CURSOR[base])
    elif base == 5:
        g.step(4, "left", "up" if hidden else "")
    elif base in (7, 8):
        if hidden:
            play(g, ((4, "up", "up"), (20,)))
        play(g, ((4, "right", "left"), (20,)) * 3)
    else:
        play(g, ((4, "", "right"), (20,)) * 2)
        if hidden:
            g.step(4, "up", "up")
    until(g, 2606)
    duo.selection.verify(g.frame, g.ram())
    play(g, duo.TO_BATTLE[:-1] + ((240,),))
    p = player(g, seat_of(hero))
    require(g.frame == 4297 and p["character_id"] == hero, f"选人 {CHARACTERS[hero]}")
    g.save(1)


def bag(g, seat):
    p = player(g, seat)
    require(not p["equipment_candidates"], "测试席未拾甲")
    return [item["id"] for item in p["item_candidates"]]


def pickup_power(g, key):
    """Before changing weapons, match every POWER label with both bags as a multiset."""
    state = read_ram(g.ram())
    found = [int(item["id"], 16) - 0x200 for p in state["players"].values()
             for item in p["item_candidates"] if item["id"] in wd.IDS.values()]
    expected = sorted(wd.power_percent(wd.CATALOG[k][1]) for k in found)
    seen = sorted(row["percent"] for row in state["gear_labels"] if row["kind"] == "POWER")
    require(key in found and expected == seen, f"F{g.frame} 两席拾取 POWER {seen}，预计 {expected}")
    return dict(frame=g.frame, power_percent=wd.power_percent(wd.CATALOG[key][1]),
                all_power_labels=seen)


def single(g, key, base):
    x, y = PICK[key]
    g.step(abs(y), "up" if y < 0 else "down")
    if x:
        g.step(abs(x), "left" if x < 0 else "right")
    play(g, ((4,), (4, "a"), (29,)))
    require(item_id(key) in bag(g, 1), "拾取 " + item_id(key))
    label = pickup_power(g, key)
    play(g, ((4, "c"), (18,), (4, "right"), (8,), (4, "c"), (12,), (4, "d"), (34,)))
    require(item_id(base) in bag(g, 1) and item_id(key) not in bag(g, 1), "换下初始武器")
    return label


def pair_blades(g, key):
    # 两席同行，各走满 44 帧再点 A，1P 朝左，2P 朝右。
    shift = 1 if key == 0x59 else 15
    p1 = [pgm.UP]*18 + [pgm.LEFT]*shift + [0]*(26-shift)
    p2 = [pgm.UP]*23 + [pgm.RIGHT]*13 + [0]*8
    for (a, b), rows in groupby(zip(p1, p2)):
        g.step(sum(1 for _ in rows), a, b)
    play(g, ((4, "a", "a"), (26,)))
    label = pickup_power(g, key) if key not in (0x3D, 0x40) else None
    play(g, ((4, "c", "c"), (21,), (11, "right", "right"), (8,), (4, "c", "c"), (21,)))
    if key not in (0x3D, 0x40):
        require(item_id(key) in bag(g, 2 if key == 0x41 else 1), "关羽、张飞拾取武器")
        g.step(4, "d", "d")
    until(g, 4511)
    return label


def pair_sages(g, key, *, baseline=False):
    if key in (0x48, 0x4C, 0x4D):
        shift = 29 if key == 0x4C else 43
        play(g, ((15, "", "down"), (shift, "", "right"), (4,), (4, "", "a")))
    else:
        shift = 38 if key == 0x53 else 24
        play(g, ((17, "up", "up"), (3, "right", "up"), (shift, "right", "right"),
                 (4, "", "right"), (4, "a", "right"), (41-shift, "", "right"), (4,), (4, "", "a")))
    # 吴钩先入袋。等到 F4410 时盘龙三节棍还在显示，吴钩的浮字已消失。
    until(g, 4398)
    label = pickup_power(g, key) if key not in (0x48, 0x51, 0x54) else None
    until(g, 4410)
    play(g, ((4, "c", "c"), (14,), (12, "right", "right"), (4,), (4, "c", "c"), (14,)))
    if baseline:
        # 普通 A 对照只省略测试席的 D，保留搭档 D 的四帧。
        g.step(4, 0 if key == 0x51 else pgm.D, pgm.D if key == 0x51 else 0)
    elif key not in (0x48, 0x51, 0x54):
        require(item_id(key) in bag(g, 1 if key in (0x52, 0x53) else 2), "拾取刀、扇或棍")
        g.step(4, "d", "d")
    until(g, 4511)
    return label


def gear(g, hero, key, *, baseline=False):
    g.load(1)
    family = hero % 9
    base = wd.CHALLENGE[family][0]
    if family in CURSOR:
        label = single(g, key, base) if key != base else None
    elif family in (0, 1):
        label = pair_blades(g, key)
    else:
        label = pair_sages(g, key, baseline=baseline)
    items = bag(g, seat_of(hero))
    require((item_id(base) in items) == (key != base) and item_id(key) not in items,
            f"{CHARACTERS[hero]} 换装 {item_id(key)}")
    g.save(2)
    return label


def sample_b(g, hero, key):
    seat = seat_of(hero)
    family = hero % 9
    if family in CURSOR:
        until(g, 4525)
        play(g, ((7, "right"), (38,)))
    elif family in (7, 8, 5):
        until(g, 4760)  # 隐庞统在无目标时会让有效的 28B 看似失效
    require(player(g, seat)["gauge_full"] == 5, "五格气起手")
    g.save(3)
    after = {}
    for move in wd.MOVES:
        g.load(3)
        origin = g.frame
        for n, mask in commands(move, left=family == 0, air=family == 4 and move == "236"):
            g.step(n, mask if seat == 1 else 0, mask if seat == 2 else 0)
        if family in CURSOR:
            g.step(14)
        else:
            until(g, origin + (34 if family in (0, 1) else 31))
        after[move] = player(g, seat)["gauge_full"]
    failed = tuple(m for m, bars in after.items() if bars == 5)
    require(set(after.values()) <= {4, 5} and failed == wd.blocked(hero, key),
            f"{CHARACTERS[hero]} {item_id(key)} 方向 B 剩气 {after}")
    return after


def hit_log(g, seat, taps, end, *, width=4, attack=pgm.A):
    """逐帧只看程昱本人，忽略木人、同屏其他人和飘字。"""
    before = g.frame
    last = 704
    events = []
    for t in range(end - before):
        mask = attack if any(k <= t < k + width for k in taps) else 0
        g.step(1, mask if seat == 1 else 0, mask if seat == 2 else 0)
        target = g.combat().get(28)
        if not target:  # 黄忠射箭时，程昱刚入场
            require(not events, "命中后丢失程昱")
            continue
        require(target["role"] == 24 and 0 < target["hp"] <= last, "程昱身份和血量")
        if target["hp"] != last:
            events.append((g.frame, last - target["hp"]))
            last = target["hp"]
    return dict(start=before, taps=len(taps), events=events, damage=704-last)


def wall(g, hero, key):
    g.load(2)
    seat = seat_of(hero)
    family = hero % 9
    if family == 0:
        play(g, ((88, "up+right", "up+left"), (118, "right", "up+left")))
    elif family == 1:
        play(g, ((88, "up+left", "up+right"), (118, "up+left", "right")))
    else:
        until(g, 4465)
        play(g, ((95, "up+right"), (112, "right"), (48,)))
    until(g, 4755 if family == 6 else 4750)
    if hero in BLADES:
        p = player(g, seat)
        require((p["center_x"], p["lane_y"]) == ((413, 427, 422)[family], 168), "刀、矛、枪同位对照")
    require(g.combat().get(28, {}).get("hp") == 704, "程昱满血")
    row = hit_log(g, seat, (0, 14, 35, 49 if family == 6 else 56), 4897, width=3)
    if hero in BLADES:
        match = [value for _, value in row["events"]] == BLADES[hero][key]
    else:
        match = (row["damage"], len(row["events"])) == WALL[hero][key]
    require(g.combat()[35+seat]["hp"] == 128 and match, f"{CHARACTERS[hero]} {item_id(key)} 站 A {row}")
    return row


def arrow(g, hero, key):
    g.load(2)
    until(g, 4465)
    play(g, ((95, "up+right"), (66, "right"), (44, "left"), (5, "right"), (51,)))
    p = player(g, 1)
    require((g.frame, p["center_x"], p["lane_y"]) == (4726, 307, 168), "向前 A 站位")
    row = hit_log(g, 1, (0,), 4822, attack=pgm.RIGHT | pgm.A)
    require([event[1] for event in row["events"]] == ARROW[hero][key] and g.combat()[36]["hp"] == 128,
            f"{CHARACTERS[hero]} {item_id(key)} 射箭 {row}")
    return row


def pair_a(g, hero, key, *, late=False):
    family = hero % 9
    if key == wd.CHALLENGE[family][0]:
        gear(g, hero, key, baseline=True)
    else:
        g.load(2)
    if family == 8:
        play(g, ((23, "up+left", "right"), (15, "up+left", "down"), (72, "up+left"), (408,),
                 (27, "", "right"), (39,), (4, "", "up"), (32,)))
        pos, taps, end = (5131, 295, 183), (0, 26, 52, 78), 5292
    elif family == 7:
        if key == 0x53:
            play(g, ((20, "left"), (4, "right")))
        play(g, ((73, "up", "up+left"), (56, "", "up+left")))
        until(g, 5076)
        pos, taps, end = (5076, 207, 166), (0, 19, 38, 57), 5173
    else:
        shift = 27 if key == 0x4C else 13
        play(g, ((30, "up+left", "up"), (shift, "up+left", "right"), (111-shift, "up+left"), (424,)))
        if late:
            play(g, ((32, "", "right"), (79,)))
            pos, taps, end = (5187, 291, 171), (0,), 5299
        else:
            play(g, ((31, "", "right"), (75,)))
            pos, taps, end = (5182, 290, 171), (0, 17, 34), 5294
    p = player(g, seat_of(hero))
    require((g.frame, p["center_x"], p["lane_y"]) == pos and g.combat()[28]["hp"] == 704,
            f"{CHARACTERS[hero]} {item_id(key)} 站位 {pos}")
    row = hit_log(g, seat_of(hero), taps, end)
    expect = PAIRED[hero][key] * (2 if late else 1)
    require([event[1] for event in row["events"]] == expect, f"{CHARACTERS[hero]} {item_id(key)} 站 A {row}")
    return row


# 1P 普通角色和 2P 同系隐藏角色。按选人顺序列出 HUD 编号和 F4297 画面。
PAIRS = ((0, 0xAE4E3CEF), (6, 0x682E4DB8), (1, 0x590A04F8), (7, 0x1D540CC5),
         (4, 0x8A43C340), (8, 0x63A29C32), (3, 0xD569B093), (2, 0x3EE62A25), (5, 0x3ADB2354))
PAIR_WALK = {**PICK, 0x3E: (-15, -18), 0x59: (-1, -18), 0x41: (13, -19), 0x52: (27, -17),
             0x53: (41, -17), 0x55: (49, -16), 0x4C: (29, 19), 0x4D: (43, 19)}


def path(x, y):
    return ([pgm.UP if y < 0 else pgm.DOWN]*abs(y) + [pgm.LEFT if x < 0 else pgm.RIGHT]*abs(x)
            + [0]*(80-abs(x)-abs(y)))


def shared_pickup(g, key, pos):
    """仅由入袋和还在场上的那件实物判断。开场两条重叠绘制记录不单独算两件。"""
    g.load(1)
    camera = read_ram(g.ram())["camera"]
    world = (pos[0] + camera["x"], pos[1] + camera["y"])
    x, y = PAIR_WALK[key]
    other = x - 2 if key in (0x3E, 0x46) else x
    for (a, b), rows in groupby(zip(path(x, y), path(other, y-4))):
        g.step(sum(1 for _ in rows), a, b)
    code = item_id(key)
    original = [bag(g, 1), bag(g, 2)]  # 按实际席位分别核对
    require(not any(code in items for items in original), "两席起始背包")
    for seat in (1, 2):
        g.step(4, "a" if seat == 1 else "", "a" if seat == 2 else "")
        g.step(31)
        now = read_ram(g.ram())
        original[seat-1].append(code)
        require([bag(g, 1), bag(g, 2)] == original, f"{seat}P 拾取 {code}")
        # 角色移动会带动画面上下卷动。比对场景坐标，不能直接比较两帧的屏幕脚线。
        view = now["camera"]
        current = [(d["center_x"]+view["x"], d["lane_y"]+view["y"])
                   for d in now["drops"] if d["item_id"] == code]
        require(current == ([world] if seat == 1 else []) and
                not any(r["item_id"] == code for r in now["overlapping_weapons"]),
                f"{seat}P 拾取后再核对原位 {code}")
    return dict(id=code, name=wd.CATALOG[key][0], position=pos, in_bags=[1, 2])


def pair_start(g, n):
    g.load(0)
    play(g, ((4, "", "up"), (8,)))
    for i in range(max(n, 8-n)):
        play(g, ((4, "right" if i < n else "", "left" if i < 8-n else ""), (8,)))
    until(g, 2606)
    duo.selection.verify(g.frame, g.ram())
    play(g, duo.TO_BATTLE[:-1] + ((240,),))


def check_pair(g, index):
    hero, image = PAIRS[index]
    require(g.frame == 4297 and crc32(g.screen()) == image, "同系选人")
    state = read_ram(g.ram())
    require([p["character_id"] for p in state["players"].values()] == [hero, hero+9], "同系双打")
    items = wd.CHALLENGE[hero][1:]
    hints = state["overlapping_weapons"]
    positions = {v["item_id"]: (v["center_x"], v["lane_y"]) for v in hints}
    require(len(hints) == len(items) and set(positions) == {item_id(key) for key in items},
            f"{CHARACTERS[hero]} 地上武器")
    g.save(1)
    return dict(players=[CHARACTERS[hero], CHARACTERS[hero+9]],
                weapons=[shared_pickup(g, key, positions[item_id(key)]) for key in items])


def pairs(g):
    start(g)
    data = []
    for n in range(len(PAIRS)):
        pair_start(g, n)
        data.append(check_pair(g, n))
    return data


def compare(g, hero=None):
    """从同一开机分出各组。没有实测的动作留空，未耗气不自动推断永久封招。"""
    start(g)
    data = []
    for who in range(18) if hero is None else (hero,):
        select(g, who)
        for key in wd.CHALLENGE[who % 9]:
            label = gear(g, who, key)
            row = dict(hero=CHARACTERS[who], seat=seat_of(who), id=item_id(key),
                       weapon=wd.CATALOG[key][0], b_after=sample_b(g, who, key))
            if label:
                row["pickup"] = label
            if who in WALL or who in BLADES:
                row["a"] = wall(g, who, key)
            if who in ARROW:
                row["forward_a"] = arrow(g, who, key)
            if who in PAIRED:
                row["a"] = pair_a(g, who, key)
                if key == 0x4C:
                    row["late_a"] = pair_a(g, who, key, late=True)
            data.append(row)
    return data
