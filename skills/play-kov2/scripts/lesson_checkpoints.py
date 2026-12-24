"""Create practice libraries from the published China 204 duo arcade inputs."""
import argparse
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from . import checkpoints, play
    from .fbarr import (pgm, replay, longban, zhanghe, menghuo, wei, niujin, corner,
                        recruit, north, golden, seven, axu, wood, hammer, grotto, sanctum, lubu, den, twin,
                        relay214, win214, rescue, cart, cheng, cao, medal, duel,
                        wu, lumeng, windcoat, wuhall, wumount, wucrane, wuend)
else:
    import checkpoints
    import play
    from fbarr import (pgm, replay, longban, zhanghe, menghuo, wei, niujin, corner,
                       recruit, north, golden, seven, axu, wood, hammer, grotto, sanctum, lubu, den, twin,
                       relay214, win214, rescue, cart, cheng, cao, medal, duel,
                       wu, lumeng, windcoat, wuhall, wumount, wucrane, wuend)

SHARED = (longban, zhanghe, menghuo, wei)
CAO_ROUTE = SHARED + (niujin, corner)
ROUTES = {
    "twin": CAO_ROUTE + (recruit, north, golden, seven, axu, wood, hammer, grotto, sanctum, lubu, den, twin),
    "duel": CAO_ROUTE + (recruit, rescue, cart, cheng, cao, medal, duel),
    "win214": CAO_ROUTE + (relay214, win214),
    "wuend": SHARED + (wu, lumeng, windcoat, wuhall, wumount, wucrane, wuend),
}
FORKS = {"duel": rescue.START, "win214": relay214.START, "wuend": wu.START}
CHOICES = {"duel": "选择江陵道，准备救黄盖", "win214": "徐晃战 95 连后改节奏",
           "wuend": "两席投 B，准备转吴船"}
EARLY = {1856: "绿色模式页", 1916: "已开启十八人", 2330: "普通马超头像",
         2378: "按完六次组合键", 2438: "选人计时恢复", 2558: "确认普通孔明和血赵云",
         4479: "第一章开战", replay.FORK: "夏侯惇冲撞前", replay.HIT: "血赵云格挡",
         replay.DASH: "撞出神龙古水", replay.DEFENSE: "血赵云回防",
         replay.FINISH: "血赵云拾取神龙古水"}


def route(name):
    """Rebuild one continuous timeline. Replace an earlier tail only at its recorded fork."""
    rows, final, bounds, _, _ = replay._plan(False, False, False, False, True, False)
    initial = {**replay.CHECKS, **replay.CHAPTER_CHECKS, **replay.COMBO_CHECKS,
               **replay.ROOM_CHECKS, **replay.RIVER_CHECKS}
    for frame, crc in replay.SIGNATURES.items():
        initial[frame] = crc, EARLY[frame]
    points = {f: (initial[f][0], EARLY.get(f, initial[f][1])) for f in bounds}
    pads = []

    def append(moves, end):
        for n, a, b in moves:
            pads.extend([(pgm.keymask(a), pgm.keymask(b))] * n)
        if len(pads) != end:
            raise ValueError(f"教学记录长度不符 F{end}")

    append(rows, final)
    for part in ROUTES[name]:
        if part.START > len(pads) or part.START not in points:
            raise ValueError(f"教学记录缺少分路检查点 F{part.START}")
        del pads[part.START:]
        points = {f: entry for f, entry in points.items() if f <= part.START}
        moves = part.read_inputs()
        append(moves["main"] if part is zhanghe else moves, part.END)
        points.update({f: (v.crc, v.text) for f, v in part.CHECKS.items()})
    if max(points) != len(pads):
        raise ValueError("教学终点缺少画面核对")
    if name in FORKS:
        f = FORKS[name]
        points[f] = points[f][0], CHOICES[name]
    return pads, points


def write_run(folder, pads, points):
    """Use the same two CSV formats as the live controller, without a user log."""
    with (folder / "inputs.csv").open("x", encoding="ascii", newline="") as stream:
        log = csv.writer(stream)
        log.writerow(("frame", "frames", "p1", "p2"))
        pos = 0
        while pos < len(pads):
            end = pos + 1
            while end < len(pads) and end - pos < 60 and pads[end] == pads[pos]:
                end += 1
            log.writerow((end, end - pos, *pads[pos]))
            pos = end
    with (folder / "checks.csv").open("x", encoding="ascii", newline="") as stream:
        log = csv.writer(stream)
        for f, (crc, _) in sorted(points.items()):
            log.writerow((f, f"{crc:08x}", "lesson"))


def selected(name, points, base_folder):
    """Retain the shared decision frame, then only the requested branch."""
    if base_folder is None:
        return None, {f: text for f, (_, text) in points.items()}
    if name not in FORKS:
        raise ValueError("主线需从开机开始，不指定 --main")
    fork = FORKS[name]
    entries, _ = checkpoints.open_set(base_folder)
    anchor = max((int(f) for f in entries if int(f) in points and int(f) <= fork - 8), default=None)
    if anchor is None:
        raise ValueError("主线缺少分路前的可用快照")
    names = {f: text for f, (_, text) in points.items() if f >= fork}
    return (base_folder, anchor), names


def build(roms, exe, name, folder, base_folder=None):
    pads, points = route(name)
    base, names = selected(name, points, base_folder)
    print(f"{name}，共 {len(names)} 个场景，终点 F{len(pads)}", flush=True)

    def progress(frame, count):
        if count == 1 or count % 40 == 0 or count == len(names):
            print(f"F{frame}，已采集 {count}/{len(names)}", flush=True)

    with TemporaryDirectory() as tmp:
        write_run(Path(tmp), pads, points)
        with pgm.PGM(roms, exe=exe) as game:
            checkpoints.capture(game, Path(tmp), folder, names, base=base, progress=progress)
    dataset = checkpoints.open_set(folder)
    with pgm.PGM(roms, exe=exe) as game:
        for n, frame in enumerate(dataset[0], 1):
            checkpoints.verify(game, folder, int(frame), dataset=dataset)
            if n % 100 == 0:
                print(f"已复验 {n}/{len(names)}", flush=True)
    print(f"{name}，已跨进程校验 {len(dataset[0])} 个场景", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lesson", choices=ROUTES)
    parser.add_argument("folder", type=Path, nargs="?", help="保存快照的新目录")
    parser.add_argument("--main", type=Path, help="已建好的 twin 主线目录，仅生成分路后的快照")
    parser.add_argument("--list", action="store_true", help="仅列出教学检查点，无需机台")
    parser.add_argument("--roms", type=Path)
    parser.add_argument("--exe", type=Path)
    args = parser.parse_args()
    if args.list:
        _, points = route(args.lesson)
        _, names = selected(args.lesson, points, args.main)
        for frame, text in sorted(names.items()):
            print(frame, text)
        return
    if args.folder is None:
        parser.error("需要一个新的本地目录，或加 --list 只列出节点")
    if args.folder.exists():
        parser.error("请指定尚未使用的本地目录")
    roms, exe = play.paths(args.roms, args.exe)
    build(roms, exe, args.lesson, args.folder, args.main)


if __name__ == "__main__":
    main()
