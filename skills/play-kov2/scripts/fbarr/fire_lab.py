"""M204 C 模式手选黄盖与沙摩柯，区分火攻和爆炸。"""
from itertools import groupby
from zlib import crc32

if __package__:
    from . import armor_lab as lab, defense, duo
else:
    import armor_lab as lab
    import defense
    import duo


# With all three codes the intro lasts longer. Skip it at F3277 so the
# original PLAYER SELECT menu and both measured armor layouts still match.
MENU = (duo.TITLE + duo.ROSTER + ((4, "down"), (20,)) * 2 + duo.JOIN +
        duo.KONGMING +
        duo.TO_BATTLE[:2] + ((312,), (20, "a", "a"), (158,),
                             (4, "right"), (10,), (4, "a"), (38,)))
SETUPS = {
    "黄盖": (2, 6, 4111, 0x815BF576, 37, "火", (4731, 4743)),
    "沙摩柯": (1, 5, 4083, 0xA6B413DB, 43, "爆", (4600, 4600)),
}
FOLLOW = {0x6F, 0x75, 0x6D, 0x6B}


def selection(row, col):
    return (((4, "down"), (10,))*row + ((4, "right"), (10,))*col
            + ((4, "a"), (16,)) + ((4, "a"), (14,))*7 + ((100,),)
            + ((4, "a"), (24,))*4 + ((130,),))


def identify(drops):
    items = sorted((x["lane_y"], x["center_x"], x["item_id"])
                   for x in drops if x["kind"] == "equipment")
    lab.require(len(items) == len(lab.FLOOR)
                and {k for _, _, k in items} == {lab.item_id(k) for k, _, _ in lab.FLOOR},
                "十三件开场防具")
    targets = {}
    for (y, x, code), (place, cx, cy) in zip(items, lab.FLOOR):
        lab.require(y == cy and abs(x-cx) <= 10, "甲的实际位置")
        targets[int(code, 16) - 0x200] = place
    return targets


def collect(g, seat, item, layout):
    g.load(0)
    position = layout[item] if item else 0
    line = lab.walk(seat, position)
    for key, it in groupby(line):
        pad = [0, 0]
        pad[seat-1] = key
        g.step(sum(1 for _ in it), *pad)
    state = lab.read_ram(g.ram())
    for i in (1, 2):
        expected = [lab.item_id(item)] if i == seat and item else []
        lab.require(lab.gear(state["players"][i]) == expected, f"{seat}P {lab.name(item)}")
    g.step(157, "up+left", "up+left")
    g.step(27)
    players = lab.read_ram(g.ram())["players"]
    lab.require([(p["center_x"], p["lane_y"]) for p in players.values()] == [(28, 168), (25, 168)]
                and lab.hp(g) == (128, 128), "受击前站位与实血")


def measure(g, foe, seat, item, attack, frame):
    g.step(frame-1-g.frame)
    a = lab.hp(g)[seat-1]
    actors = g.combat()
    lab.require(actors[28]["role"] == SETUPS[foe][4] and actors[28]["hp"] == 1056, foe)
    player = actors[35+seat]
    role = player["role"]
    lab.require(tuple(player[k] for k in defense.FIELDS) == defense.CHANNELS[role], "角色受击系数")
    g.step(1)
    b = lab.hp(g)[seat-1]
    loss = defense.opening_loss(foe, role, item, attack)
    lab.require(a-b == loss, f"F{frame} {foe} {seat}P {lab.name(item)}{attack}伤")
    return dict(foe=foe, seat=seat, hero=defense.ROLES[role], armor=lab.name(item),
                attack=attack, frame=frame, before=a, after=b, loss=a-b)


def run(g):
    lab.require(g.frame == 0 and g.region == 0 and g.fps == 60, "开机设置")
    for row in MENU:
        g.step(*row)
        if g.frame == 2606:
            duo.selection.verify(g.frame, g.ram())
        if g.frame in lab.SCREENS:
            lab.require(crc32(g.screen()) == lab.SCREENS[g.frame], f"F{g.frame} 画面")
    lab.require(g.frame == 3511 and crc32(g.screen()) == 0xB634DB6D, "手选首领")
    g.save(2)
    results = []
    for boss, (down, right, start, image, _, attack, hits) in SETUPS.items():
        g.load(2)
        for args in selection(down, right):
            g.step(*args)
        lab.require(g.frame == start and crc32(g.screen()) == image, boss + "开场")
        layout = identify(lab.read_ram(g.ram())["drops"])
        g.save(0)
        for seat in (1, 2):
            for item in (0, *sorted(layout)):
                collect(g, seat, item, layout)
                row = measure(g, boss, seat, item, attack, hits[seat-1])
                lab.require(row["before"] == 128, "首击前实血")
                results.append(row)
                if boss == "沙摩柯" and item in FOLLOW:
                    results.append(measure(g, boss, seat, item, "火", (5013, 5091)[seat-1]))
    return results
