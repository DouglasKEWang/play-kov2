"""China M204 selection check. Stop on the blue page, without choosing a hero."""
import argparse
import json
from zlib import crc32

if __package__:
    from . import play
    from .fbarr import duo, kov2_state, party, pgm, selection
else:
    import play
    from fbarr import duo, kov2_state, party, pgm, selection


# Raw blue-screen CRCs in E/N/R/C order, before moving any hero cursor.
BLUE = {
    1: (0x8158dd94, 0x914e9f77, 0x39342941, 0x37a8fdf7),
    2: (0x1ae5e51b, 0x33de0977, 0x9ba4bf41, 0x95386bf7),
    3: (0xe82419d7, 0x34993cc3, 0x9ce38af5, 0x927f5e43),
    4: (0xe7245568, 0xf9208201, 0x515a3437, 0x5fc6e081),
}
OFFSET = {"E": ("up",), "N": (), "R": ("down",), "C": ("down", "down")}


def enter(g, n, mode):
    if g.frame or g.region or g.fps != 60 or mode not in OFFSET or type(n) is not int or n not in BLUE:
        raise ValueError("需要全新大陆 204 实例、1 至 4 人及有效模式")
    if n < 3:
        for row in duo.TITLE + duo.ROSTER:
            g.step(*row[:n+1])
        join = [row[:n+1] for row in duo.JOIN]
    else:
        stages = party.schedule(n)
        party._run(g, n, [stage for stage in stages if stage.end <= 3401], None, 4, None)
        join = [(duration, *masks) for stage in stages if stage.end == 3719
                for duration, masks in stage.rows]
    for key in OFFSET[mode]:
        g.step(4, key)
        g.step(20)
    for row in join:
        g.step(*row)
    if crc32(g.screen()) != BLUE[n]["ENRC".index(mode)]:
        raise RuntimeError(f"F{g.frame} {mode} 模式 {n} 人选人画面不符，停止输入")


def digit(g):
    value = selection.timer(kov2_state.read_ram(g.ram(), sprites=True)["sprites"])
    if value is None:
        raise RuntimeError(f"F{g.frame} 无法确定蓝色选人页倒计时")
    return value


def measure(g, i):
    # Never count the initial 9. Give the displayed digit time to refresh.
    deadline = g.frame + 256
    while (before := digit(g)) > 7 and g.frame < deadline:
        g.step(4)
    if not 3 <= before <= 7:
        raise RuntimeError(f"F{g.frame} 倒计时异常或剩余时间不足")
    frame = g.frame
    for row in selection.CODE:
        g.step(*row)
    deadline = g.frame + 120
    while (after := digit(g)) != 9 and g.frame < deadline:
        g.step(4)
    return dict(cursor=selection.CURSORS[i], item=selection.ITEMS[i], before=before,
                start=frame, after=after, end=g.frame, reset=after == 9)


def probe(g, n, mode):
    enter(g, n, mode)
    paths = [(i, moves) for i, (moves, _) in enumerate(selection.groups(n, mode=mode))]
    if mode == "E":
        # Negative control only. The nine-hero page has no 莽张飞.
        paths = [(0, selection.groups(n)[0][0]), (2, ((4, "right"), (12,)))]
    checks = []
    for i, moves in paths:
        for row in moves:
            g.step(*row)
        checks.append(measure(g, i))
    expected = [False, False] if mode == "E" else [True]*3
    return dict(players=n, mode=mode, name=selection.MODES[mode], checks=checks,
                unavailable=["莽张飞"] if mode == "E" else [],
                matches_expected=[c["reset"] for c in checks] == expected)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--run", action="store_true", help="逐局核对选人倒计时，选定武将前停止")
    action.add_argument("--check", action="store_true", help="仅检查本机配置（默认）")
    parser.add_argument("--roms")
    parser.add_argument("--exe")
    parser.add_argument("--players", type=int, choices=tuple(BLUE), nargs="+", default=[2])
    parser.add_argument("--mode", choices=tuple(OFFSET), nargs="+", default=list(OFFSET))
    args = parser.parse_args(argv)
    results = []
    try:
        folder, exe = play.paths(args.roms, args.exe)
        if args.run:
            for n in args.players:
                for mode in args.mode:
                    with pgm.PGM(folder, exe=exe) as g:
                        results.append(probe(g, n, mode))
    except play.ERRORS as exc:
        print(json.dumps(dict(error=str(exc), results=results), ensure_ascii=False))
        return 2
    print(json.dumps(dict(run=args.run, results=results), ensure_ascii=False))
    return int(any(not r["matches_expected"] for r in results))


if __name__ == "__main__":
    raise SystemExit(main())
