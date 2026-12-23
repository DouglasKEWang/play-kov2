"""N 一般任务，复演赤峰剑、巫羽与毒龙铁胎弓。只给本次开机的机台发送按键。"""
from zlib import crc32

if __package__:
    from . import cao, cart, cheng, corner, ice, medal, niujin, pgm, recruit, rescue, wei, wu
    from . import weapon_data as wd
    from .armor_lab import item_id, require
    from .kov2_state import CHARACTERS, read_ram
    from .weapon_lab import commands, play, player
else:
    import cao
    import cart
    import cheng
    import corner
    import ice
    import medal
    import niujin
    import pgm
    import recruit
    import rescue
    import wei
    import wu
    import weapon_data as wd
    from armor_lab import item_id, require
    from kov2_state import CHARACTERS, read_ram
    from weapon_lab import commands, play, player

FIRE, RED, DARK = 0x4C, 0x62, 0x61
BOW, POISON = 0x44, 0x45


def check(g, frame, crc):
    require(g.frame == frame and crc32(g.screen()) == crc, f"F{frame} 画面")


def span(rows, start, first, stop):
    """Take exactly [first, stop), including a partial hold at either edge."""
    if not start <= first <= stop:
        raise ValueError("按键截取起止帧错误")
    out = []
    for n, a, b in rows:
        count = min(stop, start+n) - max(start, first)
        if count > 0:
            out.append((count, a, b))
        start += n
        if start >= stop:
            break
    if sum(row[0] for row in out) != stop - first:
        raise ValueError("原按键记录不够长")
    return out


def advance(g, route, stop=None, crc=None):
    stop = route.END if stop is None else stop
    play(g, span(route.read_inputs(), route.START, g.frame, stop))
    if crc is None:
        mark = route.CHECKS.get(stop)
        require(mark is not None, f"F{stop} 缺少主线画面记录")
        crc = mark.crc
    check(g, stop, crc)


def pickup(g, seat, key, slot):
    data = read_ram(g.ram())
    pocket = data["players"].get(seat, {}).get("item_candidates", ())
    label = wd.power_percent(wd.CATALOG[key][1])
    require(any(v["slot"] == slot and v["id"] == item_id(key) for v in pocket),
            f"F{g.frame} {seat}P 第 {slot} 格 {item_id(key)}")
    require([v["percent"] for v in data["gear_labels"] if v["kind"] == "POWER"] == [label],
            f"F{g.frame} POWER {label:+d}%")
    return dict(frame=g.frame, seat=seat, id=item_id(key), slot=slot, power_percent=label)


def held(g, seat, hero, key):
    p = read_ram(g.ram())["players"].get(seat, {})
    require(p.get("character_id") == hero and p.get("weapon_id_hint") == item_id(key),
            f"F{g.frame} {seat}P {CHARACTERS[hero]} 在手 {item_id(key)}")
    return p


def skills(g, seat, hero, key, start, *, duration=None):
    """Restore this exact position for every move. One bar is 64 points."""
    p = held(g, seat, hero, key)
    before = (p["gauge_full"], p["gauge_pixels"])
    blocked = wd.blocked(hero, key)
    require(before == start and start[0] >= 1 and blocked is not None, f"F{g.frame} 起手气量")
    frame = g.frame
    g.save(0)
    result = {}
    for move in wd.MOVES:
        g.load(0)
        for n, mask in commands(move, air=hero in (4, 13) and move == "236"):
            g.step(n, mask if seat == 1 else 0, mask if seat == 2 else 0)
        g.step(14 if duration is None else frame + duration - g.frame)
        q = player(g, seat)
        after = (q["gauge_full"], q["gauge_pixels"])
        require(after == (before[0] - int(move not in blocked), before[1]),
                f"F{g.frame} {CHARACTERS[hero]} {item_id(key)} {move}B 剩气 {after}")
        result[move] = 64 * after[0] + after[1]
    g.load(0)
    return dict(frame=frame, before=64*before[0] + before[1], after=result)


def taps(g, seat, target, hp, offsets, total, expect, *, width=4, down=0, first=0):
    """按键次数与命中次数分开测量。逐帧跟同一个战斗槽的实时血量。"""
    require(len(expect) == len(offsets) + 1 - first, "普通攻击参照组数")
    start = g.frame
    original = g.combat().get(target)
    require(original and original["hp"] == hp, f"F{start} 敌人 {target} 的初始血量")
    out = []
    g.save(0)
    for count in range(first, len(offsets)+1):
        g.load(0)
        last = hp
        events = []
        for t in range(total):
            mask = pgm.A if any(i <= t < i + width for i in offsets[:count]) else 0
            g.step(1, mask if seat == 1 else 0, mask if seat == 2 else pgm.DOWN if t < down else 0)
            q = g.combat().get(target)
            require(q and q["role"] == original["role"] and 0 < q["hp"] <= last,
                    f"F{g.frame} 敌人 {target} 身份与血量")
            if q["hp"] != last:
                events.append([g.frame, last - q["hp"]])
                last = q["hp"]
        require(last == expect[count-first], f"F{g.frame} 按 {count} 次 A 后余 {last}")
        out.append(dict(taps=count, events=events, remaining=last))
    return dict(frame=start, hp=hp, target=target, samples=out)


def loadout(hero, key, where):
    return dict(hero=CHARACTERS[hero], id=item_id(key), weapon=wd.CATALOG[key][0], where=where)


def gan_ning(g):
    """两组只差 F86809 起的四帧 D。在 F87328 重试五招，再向左靠近。"""
    g.save(2)
    for key, b_crc, a_crc, remaining in (
        (RED, 0xc1621a73, 0xfaa6e3e1, [704, 686, 671, 627, 627]),
        (FIRE, 0xfd816f7c, 0x714e3786, [704, 685, 685, 685, 685]),
    ):
        g.load(2)
        play(g, ((4, "d" if key == FIRE else ""), (418,), (35, "right", "up+right"),
                 (4, "right", "right"), (4, "right"), (11, "right", "right"), (44,)))
        check(g, 87328, b_crc)
        row = loadout(5, key, "甘宁")
        row["b"] = skills(g, 1, 5, key, (1, 16), duration=38)
        play(g, ((13, "left"), (51,)))
        check(g, 87392, a_crc)
        held(g, 1, 5, key)
        row["a"] = taps(g, 1, 28, 704, (0, 18, 36, 54), 129, remaining)
        yield row
    g.load(2)


# 两条续关从同一帧开始。黄忠 1P、猛黄忠 2P。经过换人、撞弓兵、拾取和选弓。
GATE = {
    1: ((4, "coin"), (24,), (4, "start"), (61,), (4, "left"), (18,), (4, "left"), (18,),
        (4, "a"), (98,), (4, "right+a"), (340,), (40, "down"), (4, "right"), (4,),
        (72, "right"), (28,), (4, "right"), (4,), (8, "right"), (4, "right+a"), (93,),
        (4, "a"), (25,), (4, "c"), (18,), (4, "down"), (12,), (4, "c"), (14,)),
    2: ((4, "coin"), (24,), (4, "start"), (61,), (4, "right"), (18,), (4, "a"), (98,),
        (4, "right+a"), (345,), (42, "down"), (4, "right"), (4,), (75, "right"), (29,),
        (4, "right"), (4,), (8, "right"), (4, "right+a"), (93,), (17, "left"),
        (4, "a"), (25,), (4, "c"), (18,), (4, "down"), (12,), (4, "c"), (14,)),
}


def seated(seat, rows):
    for n, *button in rows:
        k = button[0] if button else ""
        yield n, k if seat == 1 else "", k if seat == 2 else ""


def bows(g, pickups):
    g.save(2)
    for seat, hero, bag_crc, ready, plain, poison in (
        (1, 3, 0x8a27cd81, 105580, 0xc0b9f106, 0x85cd4062),
        (2, 12, 0xf8b1d99a, 105652, 0x47252138, 0x6c2e32b8),
    ):
        g.load(2)
        g.step(2400)
        play(g, seated(seat, GATE[seat][:-6]))
        check(g, 105457 if seat == 1 else 105463, bag_crc)
        pickups.append(pickup(g, seat, POISON, 6))
        play(g, seated(seat, GATE[seat][-6:]))
        require(held(g, seat, hero, BOW)["hud_item_id"] == item_id(POISON), "选中毒龙铁胎弓")
        g.save(1)
        for key, image in ((BOW, plain), (POISON, poison)):
            g.load(1)
            play(g, seated(seat, ((4, "d" if key == POISON else ""), (38,))))
            if seat == 2:
                play(g, ((6, "", "right"), (60,)))
            play(g, seated(seat, ((4, "b"), (21,))))
            check(g, ready, image)
            row = loadout(hero, key, "吴线正门")
            row["b"] = skills(g, seat, hero, key, (2, 5))
            yield row


def cao_cao(g):
    """曹操的普通攻击对照在 F122723，测 B 另走到一格气的村口。"""
    g.save(2)
    found = []
    for key, trial, crc, damage in ((DARK, "dark", 0x3329d336, 21), (FIRE, "fire", 0xbeb47d99, 22)):
        g.load(2)
        play(g, wei.prefix(cheng.TRIALS[122600][trial][0], 123))
        check(g, 122723, crc)
        held(g, 1, 5, key)
        row = loadout(5, key, "曹操与村口")
        row["a"] = taps(g, 1, 29, 1056, (0, 17, 34, 51), 117, [1056] + [1056-damage]*4, down=24)
        found.append(row)
    g.load(2)
    return found


def village(g, found):
    play(g, ((6,), (4, "c"), (14,), (10, "down"), (4,), (4, "c"), (14,)))
    check(g, 135419, 0xd0865e45)
    g.save(2)
    for row, key, image in zip(found, (DARK, FIRE), (0x527f9d89, 0x09eb8ee6)):
        g.load(2)
        play(g, ((4, "d" if key == FIRE else ""), (40,)))
        check(g, 135463, image)
        require(row["id"] == item_id(key), "魏线武器顺序")
        row["b"] = skills(g, 1, 5, key, (1, 0), duration=38)


def compare(g):
    wei.through_choice(g)
    check(g, 74252, 0xcc673c74)
    g.save(3)
    advance(g, wu, 83820)
    pickups = [pickup(g, 1, RED, 8)]
    advance(g, wu, 86808, 0x9c7aad69)
    cases = list(gan_ning(g))
    advance(g, wu)
    advance(g, ice, 102184)
    cases.extend(bows(g, pickups))

    g.load(3)
    advance(g, wei)
    advance(g, niujin, niujin.CHIBI)
    for route in (corner, recruit, rescue, cart):
        advance(g, route)
    advance(g, cheng, 122475, 0x7eeb0637)
    pickups.append(pickup(g, 1, DARK, 6))
    advance(g, cheng, 122600)
    northern = cao_cao(g)
    advance(g, cheng)
    advance(g, cao)
    advance(g, medal, 135363)
    village(g, northern)
    cases.extend(northern)
    return dict(cases=cases, pickups=pickups)
