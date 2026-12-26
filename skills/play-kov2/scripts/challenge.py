"""大陆版 204 武将对战。只练本地独立实例的开场，不接管桌面键盘。"""
import argparse
import json
import os
from zlib import crc32

if __package__:
    from . import play, selection_check
    from .fbarr import duo, fire_lab, kov2_state, party, pgm, reactions, selection
    from .fbarr.boss_guard import GRID, NAMES
    from .fbarr.boss_openings import OPENINGS
    from .fbarr.challenge_ledger import FightBudget
else:
    import play
    import selection_check
    from fbarr import duo, fire_lab, kov2_state, party, pgm, reactions, selection
    from fbarr.boss_guard import GRID, NAMES
    from fbarr.boss_openings import OPENINGS
    from fbarr.challenge_ledger import FightBudget


ROLES = {NAMES[r]: (row, col, r) for row, group in enumerate(GRID) for col, r in enumerate(group)}
CONTROLS = {1: [5], 2: [5, 11], 3: [5, 11, 1], 4: [5, 11, 3, 1]}
FEATURE = "party-motion-v1"


def seats_for(n, value):
    if type(n) is not int or n not in CONTROLS:
        raise ValueError("参战人数应为一至四人")
    if value is None:
        return tuple(range(1, n+1))
    parts = [s.strip() for s in value.split(",")]
    if len(set(parts)) != len(parts) or any(s not in "1234"[:n] or len(s) != 1 for s in parts):
        raise ValueError("请用逗号列出本局独立席位，例如 1,3")
    return tuple(map(int, parts))


def _step(g, rows):
    for row in rows:
        g.step(*row)


def menu(g, n, double):
    """From power-on, check all three codes before choosing a hero."""
    selection_check.enter(g, n, "C")
    chord = pgm.C | pgm.D if double and n < 3 else 0
    if n == 1:
        selection.solo(g, 0)
        _step(g, ((4, pgm.LEFT), (8,)))
    elif n == 2:
        for row in duo.KONGMING:
            g.step(*row)
            if g.frame-48 in duo.UNLOCKS:
                duo.check_unlocks(g.frame-48, g.ram())
    else:
        for stage in party.schedule(n):
            if not 3719 < stage.end <= (4003 if n == 3 else 4027):
                continue
            for duration, keys in stage.rows:
                g.step(duration, *keys)
            if stage.end in party.UNLOCKS:
                selection.verify(g.frame, g.ram(), sum(t <= stage.end for t in party.UNLOCKS))
    selection.verify(g.frame, g.ram())
    g.step(4, *([pgm.A]*n))
    if n == 1:
        g.step(128, chord)
    else:
        g.step(667)
        g.step(20, *([pgm.A]*n))
        g.step(130, chord)
        g.step(28)
    _step(g, ((4, pgm.RIGHT), (10,), (4, pgm.A), (38,)))
    picture = crc32(g.screen())
    expected = 0x250E5F05 if n >= 3 else 0x8B283CC0 if double else 0xB634DB6D
    if picture != expected:
        raise RuntimeError(f"F{g.frame} 手动选将画面不符，停止输入 ({picture:08x})")


def opening(g, n, double, name):
    row, col, role = ROLES[name]
    if n >= 3 or double:
        # This is a drill against the game's next available partner, not a custom pairing.
        _step(g, ((4, pgm.DOWN), (10,))*row + ((4, pgm.RIGHT), (10,))*col
              + ((4, pgm.A), (14,))*16 + ((100,),) + ((4, pgm.A), (24,))*4 + ((130,),))
        # The two-player summon can start before the second portrait settles.
        # Observe Cheng Yu's actual cast from its first frame.
        g.step(400 if n == 2 else 405)
    else:
        _step(g, fire_lab.selection(row, col))
        # A solo Cheng Yu or Sha Moke can already be attacking at +420.
        g.step(400)
    s = kov2_state.read_ram(g.ram())
    combat = g.combat()
    people = [s["players"].get(i, {}).get("character_id") for i in range(1, n+1)]
    present = [v["role"] for k, v in combat.items() if 28 <= k < 36 and v["hp"]
               and v["role"] in OPENINGS]
    if (people != CONTROLS[n] or len(present) != (2 if n >= 3 or double else 1)
            or role not in present or min(_hp(combat, n)) <= 0):
        raise RuntimeError(f"F{g.frame} 参战核对失败，角色 {people}，首领 {present}，停止输入")
    return [NAMES[i] for i in present]


def _hp(combat, n):
    return [combat.get(slot, {}).get("hp", 0) for slot in range(36, 36+n)]


def _gauges(state, n):
    return [state["players"].get(i, {}).get("gauge_full") for i in range(1, n+1)]


def defend(g, n, bosses, seats, frames):
    """Run a finite defensive drill. No attacks or pickups are requested here."""
    policy = reactions.Defense(challenge=True)
    budget = FightBudget(bosses, range(1, n+1))
    initial = _hp(g.combat(), n)
    state = kov2_state.read_ram(g.ram())
    gauges = _gauges(state, n)
    old = initial
    last = None
    changes, events = [], []
    start = g.frame
    for _ in range(frames):
        pads = policy.protect(g, (0,)*n, seats=seats) if seats else (0,)*n
        if pads != last and any(pads):
            events.append(dict(frame=g.frame, pads=pads, reasons=dict(policy.reasons)))
        last = pads
        g.step(1, *pads)
        current = _hp(g.combat(), n)
        if old != current:
            changes.append((g.frame, current))
            old = current
            if min(current) <= 0:
                break
    final = _gauges(kov2_state.read_ram(g.ram()), n)
    # Defend uses only one direction plus B (jump), C (guard) or neither.
    # Never assume a net gauge delta tells us the count of casts in a full fight.
    return dict(start=start, end=g.frame, before=initial, after=old, hp_changes=changes,
                protected=seats, events=events, gauges_before=gauges, gauges_after=final,
                budget=budget.report() if gauges == final == [5]*n else None)


def counter(g, role):
    """Run the short two-player test and its no-A control from the same native slot."""
    maximum, _, expected, rows = OPENINGS[role]
    result = {}
    for apply in (False, True):
        g.load(1)
        c = g.combat()
        if c[28]["role"] != role or c[28]["hp"] != maximum or _hp(c, 2) != [128, 128]:
            raise RuntimeError("反击练习开场与校验样本不符")
        for duration, a, b in rows:
            g.step(duration, a if apply else a & ~pgm.A, b if apply else b & ~pgm.A)
        c = g.combat()
        state = kov2_state.read_ram(g.ram())
        result["attack" if apply else "without_a"] = dict(
            end=g.frame, hp=_hp(c, 2), boss_hp=c[28]["hp"], gauges=_gauges(state, 2))
    hit, control = result["attack"], result["without_a"]
    result["verified"] = bool(control["boss_hp"] == maximum and hit["boss_hp"] == expected < maximum
                              and hit["hp"] == [128, 128] and hit["gauges"] == [5, 5])
    return result


def run(g, args, seats):
    n = args.players
    paired = args.double or n >= 3
    menu(g, n, paired)
    g.save(0)
    for name in ROLES if args.all else [args.boss]:
        g.load(0)
        bosses = opening(g, n, paired, name)
        role = ROLES[name][-1]
        frames = args.frames
        if frames is None:
            frames = (OPENINGS[role][1] + 58 if n == 2 and not paired else
                      550 if n == 1 and not paired else 320)
        result = dict(players=n, bosses=bosses, frames=frames, codes=selection.ITEMS)
        g.save(1)
        if args.compare:
            result["idle"] = defend(g, n, bosses, (), frames)
            g.load(1)
        result["defense"] = defend(g, n, bosses, seats, frames)
        if args.counter:
            result["counter"] = counter(g, role)
        yield result


def paths(roms, exe):
    # An explicit executable always wins. Existing live and practice configurations stay intact.
    if not exe and not os.getenv("KOV2_PGM_EXE"):
        sibling = play.config_path().parent / "v007-party-01" / "kov2pgm.exe"
        if sibling.is_file():
            exe = sibling
    folder, binary = play.paths(roms, exe)
    if FEATURE not in json.loads(binary.with_name("build.json").read_text("ascii")).get("features", []):
        raise ValueError("本练习需要 party-motion-v1。请用本版 build.py 在新目录编译，--exe 指向新前端")
    return folder, binary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check", action="store_true", help="只检查配置（默认）")
    action.add_argument("--run", action="store_true", help="独立开局并运行有限的防御练习")
    parser.add_argument("--players", type=int, choices=tuple(CONTROLS), default=2)
    parser.add_argument("--seats", help="只保护这些席位，用逗号分隔。其余席位保持松键")
    parser.add_argument("--double", action="store_true", help="一、二人选双首领。三、四人自动双首领")
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--boss", choices=tuple(ROLES), default="夏侯惇")
    choice.add_argument("--all", action="store_true", help="逐个练习二十位可选首领")
    parser.add_argument("--frames", type=int, help="防御观察长度，1 到 1800 帧")
    parser.add_argument("--compare", action="store_true", help="加一次同起点松键对照")
    parser.add_argument("--counter", action="store_true", help="另做固定的两人单首领短反击和撤去 A 的对照")
    parser.add_argument("--roms")
    parser.add_argument("--exe")
    args = parser.parse_args(argv)
    try:
        seats = seats_for(args.players, args.seats)
        if args.frames is not None and not 1 <= args.frames <= 1800:
            raise ValueError("请把防御观察长度设在 1 至 1800 帧内")
        if args.counter and (args.players != 2 or args.double or set(seats) != {1, 2}):
            raise ValueError("固定反击对照只适用普通孔明、血赵云两席同时受控的单首领局")
        folder, binary = paths(args.roms, args.exe)
        if not args.run:
            print(json.dumps(dict(run=False, feature=FEATURE, seats=seats, bosses=len(ROLES))))
            return 0
        ok = True
        with pgm.PGM(folder, exe=binary) as g:
            for result in run(g, args, seats):
                print(json.dumps(result, ensure_ascii=False), flush=True)
                ok = ok and result.get("counter", {}).get("verified", True)
        return 0 if ok else 1
    except play.ERRORS as exc:
        print(json.dumps(dict(error=str(exc)), ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
