"""周泰战的双人计分、收降及马超系两把武器对照。只重放数字按键。"""
import json
from pathlib import Path

if __package__:
    from . import field_lab as lab
    from . import pgm
    from .armor_lab import item_id, require
    from .kov2_state import read_ram
    from .weapon_lab import play
else:
    import field_lab as lab
    import pgm
    from armor_lab import item_id, require
    from kov2_state import read_ram
    from weapon_lab import play

LOG = Path(__file__).with_name("zhou_power.json")
START, COMBO, CHOICE = 97083, 98222, 104546
DURATIONS = {"chain": COMBO - START, "fight": CHOICE - COMBO, "pair": 1010, "ma": 1192, "jin": 1255}
SWORD, TWIN = 0x48, 0x4B


def inputs(path=LOG):
    data = json.loads(path.read_text(encoding="utf-8"))
    if type(data) is not dict or data.keys() != DURATIONS.keys():
        raise ValueError("周泰分支记录缺失")
    for name, length in DURATIONS.items():
        rows = data[name]
        if type(rows) is not list or any(
                type(v) is not list or len(v) != 3 or any(type(i) is not int for i in v)
                or v[0] <= 0 for v in rows) or sum(v[0] for v in rows) != length:
            raise ValueError(f"{name} 按键或总时长不符")
        for _, a, b in rows:
            pgm.keymask(a)
            pgm.keymask(b)
    return data


def control(rows, variant):
    """Change only the specified seat's four-frame input or the 2P assist series."""
    changes = {"no_xuan": (START, 97450, 2, pgm.D, 4),
               "no_assist": (START, 97688, 2, pgm.RIGHT | pgm.A, 112),
               "no_ma": (CHOICE, 104639, 1, pgm.LEFT, 4)}
    frame, first, seat, mask, expected = changes[variant]
    changed, out = 0, []
    for n, a, b in rows:
        pair = [n, a, b]
        if frame >= first and pair[seat] == mask:
            pair[seat] = 0
            changed += n
        out.append(pair)
        frame += n
    require(changed == expected, f"{variant} 对照修改的按键帧数")
    return out


def run_to(g, rows, first, frame, crc):
    play(g, lab.span(rows, first, g.frame, frame))
    lab.check(g, frame, crc)


def score(g):
    data = read_ram(g.ram())
    p = data["players"].get(2, {})
    foe = g.combat().get(28, {})
    require(p.get("character_id") == 11 and foe.get("role") == 36, f"F{g.frame} 血赵云和周泰")
    return p["score"], foe["hp"], [v["value"] for v in data["hit_labels"]]


def chain(g, rows):
    lab.check(g, START, 0x9bd3010b)
    require(score(g)[:2] == (15335100, 1056), "周泰开场")
    g.save(3)
    results = {}
    for variant, crc, points, hp in (("no_xuan", 0x842cae88, 15340300, 1017),
                                    ("no_assist", 0x0c787684, 15335100, 941),
                                    ("both", 0x4c11c6f8, 51423100, 868)):
        g.load(3)
        seq = rows if variant == "both" else control(rows, variant)
        if variant == "both":
            for frame, image, total, live, hits in ((98169, 0x138c8b77, 49372700, 869, 125),
                                                    (98170, 0x6566ccf8, 51423100, 868, 126)):
                run_to(g, seq, START, frame, image)
                require(score(g) == (total, live, [hits]), f"F{frame} 个人分和 HIT")
                results[str(frame)] = dict(points=total, hp=live, hits=hits)
        run_to(g, seq, START, COMBO, crc)
        require(score(g)[:2] == (points, hp), f"F{COMBO} {variant} 结算")
        results[variant] = dict(points=points, gain=points-15335100, hp=hp)
    return results


def loot(g, weapon):
    ids = [item.get("item_id") for item in read_ram(g.ram())["drops"]]
    require({"0x0213", "0x0271"} <= set(ids) and ids.count(item_id(TWIN)) == int(weapon),
            f"F{g.frame} 周泰战利品")
    return sorted(code for code in ids if code)


def dialogue(g):
    require(read_ram(g.ram()).get("prompt") == "dialogue", f"F{g.frame} 收将对白")


def partner(g, rows):
    results = []
    for hero, speech, image in ((5, 0x67d9a969, 0x2aa697a7), (4, 0x1d8c7c52, 0xa2b227d6)):
        g.load(3)
        seq = rows if hero == 4 else control(rows, "no_ma")
        run_to(g, seq, CHOICE, 105195, speech)
        dialogue(g)
        run_to(g, seq, CHOICE, 105556, image)
        p = read_ram(g.ram())["players"]
        actual = [(p[i]["character_id"], p[i]["score"]) for i in (1, 2)]
        finish = 51502301 if hero == 4 else 51509801
        require(actual == [(hero, 19683001), (11, finish)], "队友与个人分数")
        results.append(dict(team=[lab.CHARACTERS[i] for i, _ in actual],
                            score=[s for _, s in actual], drops=loot(g, hero == 4)))
    return results


def ordinary(g, row, key):
    # 普通马超从 F105738 走到下一批刀兵。B 组和站 A 组分别入场。
    play(g, ((28, 8, 8), (4, 32, 8), (4, 0, 8), (9, 32, 8), (4, 32, 32), (4, 32, 0),
             (119, 32, 32), (6, 0, 32), (76,), (4, 32, 32), (4,), (63, 32, 32), (29, 32), (138,)))
    g.save(1)
    play(g, ((4, "b"), (21,)))
    lab.check(g, 106255, 0x30a2bd32 if key == SWORD else 0xb09cd8c1)
    row["b"] = lab.skills(g, 1, 4, key, (2, 0), duration=40)
    g.load(1)
    play(g, ((32,), (4, "left"), (9,)))
    lab.check(g, 106275, 0x7bc6ee9a if key == SWORD else 0x12c14075)
    lab.held(g, 1, 4, key)
    # 零输入时盾兵后段也能掉血。记录原始事件，不能作为武器命中。
    expect = [47, 47, 38, 28, 7] if key == SWORD else [55, 19, 19, 19, 19]
    row["a"] = lab.taps(g, 1, 28, 55, (0, 14, 35, 56), 81, expect, width=3)
    first = row["a"]["samples"][1]["events"]
    require(first == ([[106287, 8]] if key == SWORD else [[106287, 18], [106302, 18]]),
            "普通马超第一次输入的命中时机")


def hidden(g, row, key):
    play(g, ((8, "", "right"), (45,), (110, "", "right"), (120, "", "right"),
             (330,), (70, "", "right"), (188,), (4, "", "b"), (21,)))
    lab.check(g, 106697, 0xfbaf7675 if key == SWORD else 0x7eba0b8b)
    row["b"] = lab.skills(g, 2, 13, key, (2, 2))
    play(g, ((12, "", "left"), (4,)))
    lab.check(g, 106713, 0x0d9767a8 if key == SWORD else 0x0775945c)
    lab.held(g, 2, 13, key)
    expect = [55, 49, 41, 31, 12] if key == SWORD else [55, 27, 11, 11, 11]
    row["a"] = lab.taps(g, 2, 28, 55, (0, 17, 34, 51), 113, expect)
    one = row["a"]["samples"][1]["events"]
    require(one == ([[106726, 6]] if key == SWORD else [[106726, 14], [106737, 14]]),
            "锦马超第一次输入的命中时机")


def equip(g, steps, seat, pickups):
    g.load(3)
    if seat == 1:
        hero, speech, ground, bag, slot = 4, 105189, 105544, 105654, 6
        images = (0x81eef6da, 0x0e962774, 0x080ccbf5, 0x0f1a24c5, 0x7aeae5a1, 0x53198331)
    else:
        hero, speech, ground, bag, slot = 13, 105241, 105596, 105717, 7
        images = (0xb5606b52, 0xd4c2d7c5, 0xd459b268, 0xa50f3890, 0xf185c78f, 0xbb3d9483)
    run_to(g, steps, CHOICE, speech, images[0])
    dialogue(g)
    run_to(g, steps, CHOICE, ground, images[1])
    loot(g, True)
    run_to(g, steps, CHOICE, bag, images[2])
    pickups.append(lab.pickup(g, seat, TWIN, slot))
    run_to(g, steps, CHOICE, bag+40, images[3])
    p = lab.held(g, seat, hero, SWORD)
    require(p["hud_item_id"] == item_id(TWIN), "收盘选中玄铁鸳鸯简")
    require(steps[-2:] == [[4, pgm.D if seat == 1 else 0, pgm.D if seat == 2 else 0], [40, 0, 0]],
            "最后一按 D")
    g.save(2)
    for key, crc in zip((SWORD, TWIN), images[4:]):
        g.load(2)
        if key == SWORD:
            g.step(44)
        else:
            play(g, steps[-2:])
        lab.check(g, bag+84, crc)
        p = lab.held(g, seat, hero, key)
        spare = item_id(SWORD if key == TWIN else TWIN)
        require(any(v["slot"] == slot and v["id"] == spare for v in p["item_candidates"]), "备用武器")
        row = lab.loadout(hero, key, "周泰战后")
        if seat == 1:
            ordinary(g, row, key)
        else:
            hidden(g, row, key)
        yield row


def compare(g):
    rows = inputs()
    lab.wei.through_choice(g)
    lab.advance(g, lab.wu)
    lab.advance(g, lab.ice, START)
    scores = chain(g, rows["chain"])
    run_to(g, rows["fight"], COMBO, CHOICE, 0x4bbb0f7d)
    require(g.combat()[28]["hp"] == 2, "普通续关前周泰剩两点血")
    g.save(3)
    pair = partner(g, rows["pair"])
    pickups = []
    cases = list(equip(g, rows["ma"], 1, pickups))
    cases.extend(equip(g, rows["jin"], 2, pickups))
    return dict(score=scores, partner=pair, pickups=pickups, cases=cases)
