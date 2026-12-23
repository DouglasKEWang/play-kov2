"""可复演的中国版 204 护甲比较。只读游戏状态，装备全部按 A 拾取。"""
from itertools import groupby
from zlib import crc32

if __package__:
    from . import defense, duo, pgm
    from .kov2_state import read_ram
else:
    import defense
    import duo
    import pgm
    from kov2_state import read_ram


# 1P 普通孔明、2P 血赵云。先让隐藏十八人出现，再从 N 往下两次。
OPEN = (duo.TITLE + duo.ROSTER + ((4, "down"), (20,)) * 2 + duo.JOIN +
        duo.TO_MA_CHAO + duo.BCD * 6 + ((60,),) + duo.TO_KONGMING +
        duo.TO_BATTLE[:-1] + ((240,),))
SCREENS = {1916: 0x219A711A, 1964: 0x2D47BA53, 2606: 0xD582FAA9, 4297: 0x4BCBA1A5}
# 以第四千二百九十七帧为准。地上实物的编号、横坐标、脚线。
FLOOR = (
    (0x6F, 85, 170), (0x71, 128, 170), (0x69, 178, 170),
    (0x70, 222, 170), (0x6B, 274, 170), (0x74, 317, 170),
    (0x72, 80, 190), (0x73, 125, 190), (0x6E, 178, 190), (0x75, 222, 190),
    (0x6C, 273, 190), (0x6D, 321, 190), (0x6A, 368, 190),
)
WEAPONS = {0x43: ("红缨梨花枪", 217, 148, 2, 26, -18),
           0x4C: ("五火神焰扇", 219, 208, 1, 26, 17),
           0x4D: ("天罡劈水扇", 267, 208, 1, 41, 17)}
# 从同一开场出发，先纵后横，末尾停步点 A。0 代表本席没捡。
WALK = {
    1: {0: (-2, 0), 0x6F: (-18, 0), 0x71: (-2, 0), 0x69: (14, 0),
        0x70: (30, 0), 0x6B: (46, 0), 0x74: (62, 0), 0x72: (-18, 8),
        0x73: (-3, 8), 0x6E: (13, 8), 0x75: (30, 8), 0x6C: (46, 8),
        0x6D: (64, 8), 0x6A: (80, 8)},
    2: {0: (-2, -6), 0x6F: (-15, -6), 0x71: (0, -6), 0x69: (12, -6),
        0x70: (25, -6), 0x6B: (40, -6), 0x74: (62, -6), 0x72: (-15, 4),
        0x73: (0, 4), 0x6E: (12, 4), 0x75: (25, 4), 0x6C: (40, 4),
        0x6D: (62, 4), 0x6A: (76, 4)},
}
# 程昱召木人的一次实测。鱼鳞宝衣和蚩尤战甲使受击顺序改变，单列。
CONTROL = {0x71, 0x6C}
FRAMES = (4834, 4936, 5176, 5177, 5180, 5199, 5202)
PAIRS = {
    (0x6F, 0x6D): ((113, 115), (93, 115)), (0x6D, 0x6F): ((111, 115), (89, 115)),
    (0x6F, 0x75): ((113, 115), (93, 115)), (0x75, 0x6F): ((113, 115), (93, 115)),
    (0x6F, 0x71): ((127, 127), (94, 121)), (0x71, 0x6F): ((115, 124), (115, 117)),
    (0x71, 0x6C): ((110, 120), (102, 113)), (0x6C, 0x71): ((110, 121), (102, 115)),
}


def require(ok, label):
    if not ok:
        raise RuntimeError(f"{label} 与本机 204 实测不一致，停止复演。请先核对版本、模式和画面。")


def name(item):
    return defense.CATALOG[item][0] if item else "无甲"


def item_id(item):
    return f"0x02{item:02X}"


def start(g):
    require(g.frame == 0 and g.fps == 60 and g.region == 0, "开机设置")
    for row in OPEN:
        g.step(*row)
        if g.frame in SCREENS:
            require(crc32(g.screen()) == SCREENS[g.frame], f"F{g.frame} 画面")
    state = read_ram(g.ram())
    require(g.frame == 4297 and [p["character_id"] for p in state["players"].values()] == [5, 11],
            "普通孔明和血赵云")
    expected = [(item_id(k), x, y, "equipment") for k, x, y in FLOOR]
    expected += [(item_id(k), w[1], w[2], "weapon") for k, w in WEAPONS.items()]
    actual = [(d["item_id"], d["center_x"], d["lane_y"], d["kind"]) for d in state["drops"]]
    require(sorted(expected) == sorted(actual, key=lambda row: str(row[0])), "地上十三件护甲和三件武器")
    require(not any(p["equipment_candidates"] for p in state["players"].values()), "开场未穿甲")
    require(hp(g) == (128, 128), "开场实血")
    g.save(0)


def hp(g):
    actors = g.combat()
    require([actors.get(i, {}).get("role") for i in (36, 37)] == [5, 13], "战斗角色")
    return actors[36]["hp"], actors[37]["hp"]


def walk(seat, item):
    x, y = WALK[seat][item]
    return ([0]*(96-abs(x)-abs(y)) + [pgm.UP if y < 0 else pgm.DOWN]*abs(y)
            + [pgm.LEFT if x < 0 else pgm.RIGHT]*abs(x) + [0]*4
            + [pgm.A if item else 0]*4 + [0]*32)


def gear(player):
    return [i["id"] for i in player["equipment_candidates"]]


def pickup(g, first, second, *, focus=1):
    if first and first == second:
        raise ValueError("同一件甲不能分给两席")
    g.load(0)
    lines = [walk(i, item) if item or i == focus else [0]*136
             for i, item in enumerate((first, second), 1)]
    for (a, b), frames in groupby(zip(*lines)):
        g.step(sum(1 for _ in frames), a, b)
    state = read_ram(g.ram())
    expected = sorted((64 - defense.CATALOG[k][1]) * 100 // 64 for k in (first, second) if k)
    seen = sorted(x["percent"] for x in state["gear_labels"] if x["kind"] == "DEFENSE")
    require(seen == expected, f"F{g.frame} 两席拾取 DEFENSE {seen}，预计 {expected}")
    for seat, item in enumerate((first, second), 1):
        require(gear(state["players"][seat]) == ([item_id(item)] if item else []),
                f"F{g.frame} {seat}P 拾取{name(item)}")
    return seen


def panel(g, item):
    g.save(1)
    g.step(4, "start")
    g.step(25)
    p = read_ram(g.ram())["players"][1]
    require(p["open_panel"] == "armor" and [s["id"] for s in p["panel_slots"] if s["selected"]]
            == [item_id(item)], f"Start 防具盘{name(item)}")
    g.load(1)


def weapon(g, key):
    g.load(0)
    label, _, _, seat, x, y = WEAPONS[key]
    for n, k in ((abs(y), "up" if y < 0 else "down"), (x, "right"), (4, ""), (4, "a"), (29, "")):
        g.step(n, k if seat == 1 else "", k if seat == 2 else "")
    p = read_ram(g.ram())["players"][seat]
    require(any(i["id"] == item_id(key) and i["count"] == 1 for i in p["item_candidates"]),
            f"{seat}P {label}入袋")
    return label


def follow(g, pair=False):
    g.step(175, "up+left", "up+left")
    g.step(4760-g.frame)
    people = read_ram(g.ram())["players"]
    require([(p["center_x"], p["lane_y"]) for p in people.values()] == [(28, 168), (33, 168)],
            "贴住左上角")
    history = {}
    for f in FRAMES + ((5400,) if pair else ()):
        g.step(f-g.frame)
        if f == 4834:
            c = g.combat()
            require([(c[i]["role"], c[i]["hp"]) for i in (28, 29, 30)]
                    == [(24, 704), (64, 149), (64, 149)], "程昱与两个木人")
        history[f] = hp(g)
    require(history[4834] == (127, 127), "首段各扣一血")
    return history


def per_hit(seat, item):
    """Observed loss per strike in this opening only. None means a different hit sequence."""
    if item in CONTROL:
        return None
    if seat == 1:
        return 9 if not item else 7 if item in (0x6F, 0x75) else 8
    return 8 if not item else 6 if item in (0x6F, 0x75, 0x6D, 0x70) else 7


def verify_solo(seat, item, history):
    loss = per_hit(seat, item)
    if loss is None:
        require(history[4936] == ((119, 127) if seat == 1 else (127, 127))
                and history[5202] == ((115, 124) if seat == 1 else (127, 127)),
                f"{seat}P {name(item)}的另一段受击")
    else:
        d1, d2 = (loss, 8) if seat == 1 else (9, loss)
        for f, hits1, hits2 in ((4936, 0, 0), (5176, 0, 0), (5177, 0, 1), (5180, 0, 2),
                                (5199, 1, 2), (5202, 2, 2)):
            require(history[f] == (127-d1*hits1, 127-d2*hits2), f"F{f} {seat}P {name(item)}")
    return dict(seat=seat, armor=name(item), loss_per_hit=loss, hp=history)


def run(g):
    """28 single-wearer trials, 8 two-wearer trials, and separate weapon pickups."""
    start(g)
    loot = [weapon(g, key) for key in WEAPONS]
    single, pairs = [], []
    for seat in (1, 2):
        for key in WALK[seat]:
            seen = pickup(g, key if seat == 1 else 0, key if seat == 2 else 0, focus=seat)
            if seat == 1 and key:
                panel(g, key)
            single.append(dict(verify_solo(seat, key, follow(g)), defense_labels=seen))
    for (first, second), expected in PAIRS.items():
        seen = pickup(g, first, second)
        history = follow(g, pair=True)
        require((history[5202], history[5400]) == expected, f"{name(first)}和{name(second)}")
        pairs.append(dict(first=name(first), second=name(second), hp=history, defense_labels=seen))
    return dict(mode="C", start=4297, armor=[name(k) for k, _, _ in FLOOR],
                weapons=loot, single=single, pairs=pairs)


def roles(g):
    """Confirm the HUD-to-combat mapping in 18 independent N openings."""
    require(g.frame == 0 and g.fps == 60 and g.region == 0, "单人开机设置")
    for row in duo.TITLE + duo.ROSTER + duo.JOIN:
        g.step(*row[:2])
    require(g.frame == 2234, "选人")
    g.save(0)
    found = {}
    for index in range(18):
        g.load(0)
        if index >= 9:
            g.step(4, "up")
            g.step(20)
        for _ in range(index % 9):
            g.step(4, "right")
            g.step(20)
        g.step(2474-g.frame)
        for row in duo.TO_BATTLE:
            g.step(*row[:2])
        g.step(130)
        player = read_ram(g.ram())["players"][1]
        actor = g.combat()[36]
        label = player["character_name"]
        require(defense.ROLES.get(actor["role"]) == label and label not in found, f"选人 {label}")
        channels = tuple(actor[key] for key in defense.FIELDS)
        require(channels == defense.CHANNELS[actor["role"]], f"{label} 冰火雷爆受击系数")
        found[label] = dict(hud=player["character_id"], role=actor["role"], hp=actor["hp"],
                            channels=dict(zip(defense.FIELDS, channels)))
    return found
