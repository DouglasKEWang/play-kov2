"""中国版 204 N 第一章离线练习。关羽撞夏侯惇，血赵云配合。"""
import argparse
import json
from pathlib import Path
import sys
from zlib import crc32

if __package__:
    from . import play, update
    from .fbarr import duo, guan_fire, kov2_state, live_duo, live_items, live_water, pgm
    from .fbarr.pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
else:
    import play
    import update
    from fbarr import duo, guan_fire, kov2_state, live_duo, live_items, live_water, pgm
    from fbarr.pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP

WATER, BLADE, ORIGINAL = live_items.WATER, "0x023E", "0x023D"
# Return to ordinary Guan Yu after entering the three codes.
OPENING = (duo.TITLE + duo.ROSTER + duo.JOIN + duo.SELECT
           + ((4, "left"), (6,)) * 4 + ((12,),) + duo.TO_BATTLE)
CHECKS = {1856: 0xe3c6a839, 1916: 0x219a711a, 2558: 0x2d1cb7f8, 4479: 0x53a54eb6,
          10273: 0x92880539, 10610: 0x21b40207, 10658: 0x8d92cf1a, 10740: 0x81fa7588}


class Approach(live_duo.Controller):
    """Guan Yu practice only. Never replace the live roster."""
    roster = {1: (0, 0), 2: (11, 13)}


def require(g, ok, why):
    if not ok:
        raise RuntimeError(f"F{g.frame} {why}，停止本次练习")


def check_picture(g):
    require(g, g.frame in CHECKS and crc32(g.screen()) == CHECKS[g.frame], "画面不匹配")


def play_steps(g, *steps):
    for step in steps:
        g.step(*step)


def approach(g):
    require(g, g.frame == 0 and g.region == 0 and g.fps == 60, "需要全新大陆 204 实例")
    for step in OPENING:
        g.step(*step)
        if g.frame in duo.UNLOCKS or g.frame == 2558:
            duo.check_unlocks(g.frame, g.ram())
        if g.frame in CHECKS:
            check_picture(g)
    ai = Approach()
    while g.frame < 10273:
        s, c = kov2_state.read_ram(g.ram(), sprites=True), g.combat()
        if g.frame == 4479:
            require(g, all(live_duo.alive(i, s["players"].get(i), c, ai.roster)
                           for i in (1, 2)), "选人或角色状态不符")
        require(g, not s.get("boss") and s.get("chapter") in (1, None), "路线偏离")
        keys = ai.decide(g.frame, s, c, {})
        require(g, all(not k & (B | D | pgm.COIN | pgm.START) for k in keys), "出现计划外按键")
        g.step(1, *keys)
    check_picture(g)
    while g.frame < 10610:
        m = g.motion()
        boss, one, two = m[28], m[36], m[37]
        require(g, boss["mode"] == 1, "夏侯惇提前结束入场")
        bx, by = boss["world_x"], boss["world_y"]
        g.step(1, live_water.move(one, bx-132, by-43), live_water.move(two, two["world_x"], by-56))
    check_picture(g)


def receipt(g):
    s, c = kov2_state.read_ram(g.ram(), sprites=True), g.combat()
    require(g, (s.get("boss") or {}).get("name") == "夏侯惇" and c.get(28, {}).get("role") == 29
            and s["chapter"] == 1 and s["section_signal"] == 2, "夏侯惇或房间不符")
    require(g, all(live_duo.alive(i, s["players"].get(i), c, Approach.roster)
                   for i in (1, 2)), "两席身份或体力未核实")
    heroes = [s["players"][i] for i in (1, 2)]
    ground = [d["item_id"] for d in s["drops"] if d.get("item_id") in (WATER, BLADE)]
    return dict(frame=g.frame, boss_hp=c[28]["hp"], hp=[c[36]["hp"], c[37]["hp"]],
                bars=[p["gauge_full"] for p in heroes], ground=sorted(ground),
                water=[live_items.quantity(p, WATER) for p in heroes],
                blade=[live_items.quantity(p, BLADE) for p in heroes],
                original=[live_items.quantity(p, ORIGINAL) for p in heroes])


def verify(g, *, hp=None, **expected):
    row = receipt(g)
    expected["hp"] = hp if hp is not None else [88, 80]
    expected["bars"] = [1, 1]
    for field, value in expected.items():
        require(g, row[field] == value, f"{field} 读到 {row[field]}，预期 {value}")
    return row


def dash(g, side=RIGHT):
    for key in live_water.charge_keys(side):
        g.step(2, key)


def triple(g):
    hits = []
    for delay, rest, hp in ((1, 13, 342), (9, 12, 332), (0, 17, 322)):
        dash(g)
        if delay:
            g.step(delay)
        drops = [WATER, BLADE] if hp == 322 else [WATER]
        hits.append(verify(g, boss_hp=hp, ground=drops, water=[0, 0], blade=[0, 0]))
        g.step(rest)
    check_picture(g)
    return hits


def take_both(g):
    play_steps(g, (7, UP), (7,), (4, A), (16,), (25, RIGHT), (4, A), (9,), (34, UP))
    both = verify(g, water=[1, 0], blade=[1, 0], original=[0, 0], ground=[])
    play_steps(g, (4, C), (18,), (4, RIGHT), (8,), (4, C), (12,))
    s = kov2_state.read_ram(g.ram(), sprites=True)
    require(g, kov2_state.item_ready(s, 1, BLADE, 1), "关羽未选中青龙偃月刀，禁止按 D")
    play_steps(g, (4, D), (35,))
    equipped = verify(g, water=[1, 0], blade=[0, 0], original=[1, 0], ground=[])
    return dict(held=both, equipped=equipped)


def split(g):
    play_steps(g, (10, RIGHT | UP, LEFT | DOWN), (12, RIGHT, LEFT | DOWN), (6, RIGHT, DOWN),
               (4,), (4, A, DOWN), (9, 0, DOWN), (4, 0, A), (20,))
    return verify(g, water=[0, 1], blade=[1, 0], ground=[])


def third_timing(g):
    """Vary only the release interval after the second dash at this one position."""
    g.load(1)
    check_picture(g)
    dash(g)
    g.step(14)
    dash(g)
    g.save(5)
    result = {"blade": [], "five_damage_only": [], "no_extra_damage": []}
    for gap in range(46):
        g.load(5)
        require(g, g.frame == 10692, "第二次冲撞结束帧不一致")
        if gap:
            g.step(gap)
        dash(g)
        g.step(17)
        row = verify(g, water=[0, 0], blade=[0, 0])
        hp, drops = row["boss_hp"], row["ground"]
        if hp == 322 and drops == [WATER, BLADE]:
            result["blade"].append(gap)
        elif hp in (327, 332) and drops == [WATER]:
            result["five_damage_only" if hp == 327 else "no_extra_damage"].append(gap)
        else:
            raise RuntimeError(f"等待 {gap} 帧后读数异常，夏侯惇体力 {hp}，地面 {drops}")
    return result


def same_start(g, name, side, wait, *, guard=False):
    """Keep the inputs and duration equal except for the one intervention."""
    checkpoint = (g.frame, g.screen(), g.ram())
    g.save(4)
    results = {}
    for enabled in (False, True):
        g.load(4)
        require(g, checkpoint == (g.frame, g.screen(), g.ram()), "对照起点不同")
        if guard:
            g.step(20, (RIGHT | C) if enabled else 0)
            g.step(12)
        if enabled or guard:
            dash(g, side)
        else:
            g.step(10)
        g.step(wait)
        hp = [77, 80] if guard and not enabled else [88, 80]
        results["trial" if enabled else "control"] = verify(
            g, hp=hp, ground=[WATER] if enabled else [], water=[0, 0])
    require(g, results["control"]["boss_hp"] - results["trial"]["boss_hp"] == 10,
            "未验证额外命中")
    return dict(method=name, start=checkpoint[0], **results)


def partner_hits(g, count, retreat=0):
    for i in range(count):
        key = LEFT if i < retreat else 0
        g.step(4, key, A)
        g.step(5, key)


def finish_branch(g, case, side, before_second, before_third, pickup):
    """Continue the trial in place. A control can never contribute items or hits."""
    first_hp = case["trial"]["boss_hp"]
    play_steps(g, *before_second)
    dash(g, side)
    play_steps(g, *before_third)
    case["second"] = verify(g, boss_hp=first_hp - 10, ground=[WATER])
    dash(g, side)
    g.step(17)
    case["third"] = verify(g, boss_hp=first_hp - 20, ground=[WATER, BLADE])
    play_steps(g, *pickup)
    case["held"] = verify(g, water=[1, 0], blade=[1, 0], ground=[])


def compare(g):
    g.load(1)
    check_picture(g)
    cases = [same_start(g, "收招", RIGHT, 22)]
    g.load(1)
    play_steps(g, (8, UP), (88,))
    cases.append(same_start(g, "正面格挡后撞", RIGHT, 14, guard=True))
    finish_branch(g, cases[-1], RIGHT, (), ((21,),),
                  ((23, RIGHT), (6,), (4, A), (26,), (4, A), (20,)))
    g.load(0)
    check_picture(g)
    play_steps(g, (17, 0, DOWN), (10, DOWN, DOWN), (10, DOWN, DOWN | LEFT), (4, DOWN, LEFT), (3,))
    partner_hits(g, 7)
    verify(g, boss_hp=347, ground=[])
    g.save(3)
    cases.append(same_start(g, "血赵云打出硬直", RIGHT, 21))
    finish_branch(g, cases[-1], RIGHT, (), ((21,),),
                  ((4, A, UP), (19, 0, UP), (25, UP | RIGHT, UP), (12, DOWN), (3,), (4, A), (22,)))
    for name, retreat, delay, side, wait in (("击飞", 6, 4, RIGHT, 18), ("倒地", 2, 42, LEFT, 20)):
        g.load(3)
        partner_hits(g, 8, retreat)
        g.step(delay)
        verify(g, boss_hp=315, ground=[])
        cases.append(same_start(g, name, side, wait))
        if side == RIGHT:
            # Catch the return jump twice. Move the helper off the landing lane.
            finish_branch(g, cases[-1], side, ((84-wait,),), ((36, 0, UP), (62,)),
                          ((12, LEFT), (4, A), (25,), (45, RIGHT), (5,), (4, A), (19,)))
        else:
            # At the left boundary, wait for re-entry and sidestep the next attack.
            finish_branch(g, cases[-1], side, ((246-wait,),),
                          ((36, UP), (24, RIGHT), (22, RIGHT | DOWN), (4,)),
                          ((31, LEFT), (4,), (4, A), (22,), (4, RIGHT), (3,), (4, A), (19,)))
    return cases


def run(g, comparisons=False, *, recruit=False):
    require(g, not (comparisons and recruit), "连续劝降练习与分支对照请分开运行")
    approach(g)
    if comparisons:
        g.save(0)
    g.step(17)
    motion = g.motion()[28]
    require(g, motion["mode"] == 3 and motion["attack_group"] == 6, "夏侯惇入场招式不匹配")
    play_steps(g, (24, DOWN), (7,))
    check_picture(g)
    start = verify(g, boss_hp=352, ground=[], water=[0, 0], blade=[0, 0])
    if comparisons:
        g.save(1)
    hits = triple(g)
    if comparisons:
        g.save(2)
    result = dict(start=start, hits=hits, **take_both(g))
    if recruit:
        result["recruit"] = guan_fire.run(g, Approach)
    if comparisons:
        g.load(2)
        check_picture(g)
        result["split_branch"] = split(g)
        result["comparisons"] = compare(g)
        result["third_gap_frames"] = third_timing(g)
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="只检查文件，默认行为")
    mode.add_argument("--run", action="store_true", help="新开独立离线机台，取水、取刀并换刀")
    mode.add_argument("--recruit", action="store_true", help="换刀后继续点火、双人劝降、再战并取夏侯惇令")
    mode.add_argument("--compare", action="store_true", help="另从本次原样快照核对分配、五组对照和第三撞间隔")
    p.add_argument("--roms", type=Path)
    p.add_argument("--exe", type=Path)
    args = p.parse_args(argv)
    try:
        roms, exe = play.paths(args.roms, args.exe)
        exe = pgm.realtime_binary(exe)
        report = dict(skill_version=update.verified_version(), started=args.run or args.compare or args.recruit,
                      players=["普通关羽", "血赵云"], water=WATER, blade=BLADE, original=ORIGINAL)
        if report["started"]:
            with pgm.PGM(roms, exe=exe) as g:
                report["result"] = run(g, args.compare, recruit=args.recruit)
        print(json.dumps(report, ensure_ascii=False))
        return 0
    except play.ERRORS as exc:
        print(json.dumps(dict(error=str(exc)), ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
