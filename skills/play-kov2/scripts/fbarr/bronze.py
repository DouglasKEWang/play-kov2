"""大陆 204 三人转甲教学。张飞留一件，血赵云把另一件交给孔明。"""
import argparse
import json
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import party
else:
    import party


BEGIN, END = party.END[3], 17233
CUES = (
    (7504, "三人分路清兵，4P 保持空席"),
    (9808, "沿路推进，确认三人都在场"),
    (12112, "夏侯惇入场，三人局红条上限为 528"),
    (13264, "孔明减一命后进入对话，血条已恢复"),
    (13869, "等对话结束，三人重新站位"),
    (16119, "继续夹击，首领血条降到 62"),
    (16659, "夏侯惇血条归零，等待掉落"),
    (16950, "找两件青铜甲，确认三人还未穿甲"),
    (17001, "1P 留在左边，2P 靠左甲，3P 靠右甲"),
    (17048, "2P 首次按 A 捡到烟雾弹，3P 捡到右甲"),
    (17068, "2P 与 3P 都按开始，只有 3P 显示青铜甲"),
    (17103, "2P 再按 A 取左甲，3P 保持穿甲"),
    (17123, "2P 按开始开防具盘，确认选中青铜甲"),
    (17161, "2P 在盘内按 B+C，1P 靠近落点，3P 向上让位"),
    (17213, "1P 对齐落点，松方向后按 A 接甲"),
    (17233, "1P 与 3P 同开防具盘，核对两件青铜甲"),
)
BOSS = {12112: 528, 13264: 377, 13869: 375, 16119: 62, 16659: 0}
# Owners, armor panels and the visible ground centers (screen x, lane y).
GROUND = ((167, 180),)
ARMOR = {
    16950: ((), (), ((183, 195), (305, 205))),
    17001: ((), (), ((167, 195), (305, 205))),
    17048: ((3,), (), GROUND), 17068: ((3,), (3,), GROUND),
    17103: ((2, 3), (3,), ()), 17123: ((2, 3), (2,), ()),
    17161: ((3,), (), ((287, 205),)),
    17213: ((1, 3), (), ()), 17233: ((1, 3), (1, 3), ()),
}


def schedule():
    """The checked-in tape contains only durations and four local button masks."""
    data = json.loads(Path(__file__).with_suffix(".json").read_text(encoding="utf-8"))
    stages, rows, frame = [], [], BEGIN
    if not isinstance(data, list):
        raise ValueError("转甲记录应为按键列表")
    for row in data:
        if (not isinstance(row, list) or len(row) != 5 or any(type(i) is not int for i in row)
                or row[0] <= 0 or any(m & ~0x3FE for m in row[1:]) or row[4] or frame == END):
            raise ValueError(f"F{frame} 后的三人输入无效")
        end, label = CUES[len(stages)]
        frame += row[0]
        if frame > end:
            raise ValueError(f"输入越过了检查点 F{end}")
        rows.append((row[0], tuple(row[1:])))
        if frame == end:
            stages.append(party.Stage(end, label, tuple(rows)))
            rows = []
    if frame != END:
        raise ValueError(f"转甲记录没有到达 F{END}")
    return tuple(stages)


def _check(frame, state):
    players = party._verify_team(state, 3)["players"]
    team = [players[n] for n in (1, 2, 3)]
    lives = [p["lives_with_current"] for p in team]
    if lives != [2 if frame <= 12112 else 1, 2, 2]:
        raise RuntimeError(f"F{frame} 三人命数与样本不符，读到 {lives}")
    boss = state["boss"]
    if frame in BOSS:
        if not boss or (boss["hp_pixels"], boss["hp_width"]) != (BOSS[frame], 528):
            raise RuntimeError(f"F{frame} 夏侯惇红条应为 {BOSS[frame]}/528")
    elif boss:
        raise RuntimeError(f"F{frame} 首领出现时间不同")
    if frame not in ARMOR:
        return
    owners, panels, ground = ARMOR[frame]
    found = tuple(sorted((d["center_x"], d["lane_y"]) for d in state["drops"] if d["item_id"] == "0x0269"))
    if found != ground:
        raise RuntimeError(f"F{frame} 青铜甲落点与样本不符，读到 {found}")
    bags = [[("0x022C", 3)], [("0x022A", 3)], [("0x022B", 4)]]
    if frame >= 17048:
        bags[1].append(("0x022C", 1))
    for seat, p in enumerate(team, 1):
        if [(a["id"], a["count"]) for a in p["item_candidates"]] != bags[seat-1]:
            raise RuntimeError(f"F{frame} {seat}P 普通物品有变，请核对烟雾弹与丢弃操作")
        expected = [("0x0269", 1)] if seat in owners else []
        if [(a["id"], a["count"]) for a in p["equipment_candidates"]] != expected:
            raise RuntimeError(f"F{frame} {seat}P 青铜甲归属有误")
        selected = [a["id"] for a in p["panel_slots"] if a["selected"]]
        if (p["open_panel"], selected) != (("armor", ["0x0269"]) if seat in panels else (None, [])):
            raise RuntimeError(f"F{frame} {seat}P 防具盘状态有误，停止输入")


def play(g, *, preview=None, every=4, checkpoint=None):
    """Continue a verified party.start(g, 3) session. The caller keeps the instance."""
    party._preflight(g, BEGIN, every)
    read = party.spectate.replay.read_ram
    _check(BEGIN, read(g.ram()))
    state = None

    def verify(game, record):
        nonlocal state
        state = read(game.ram())
        _check(game.frame, state)
        if checkpoint:
            checkpoint(game, record)

    party._run(g, 3, schedule(), preview, every, verify)
    return state


def _args(argv):
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("roms", type=Path, help="本机游戏与 BIOS 压缩包所在目录")
    p.add_argument("--exe", type=Path, help="本地构建的 kov2pgm.exe")
    p.add_argument("--watch", action="store_true", help="显示三人的按键与游戏画面")
    p.add_argument("--start-at", type=int, default=0, metavar="F", help="从指定帧观看")
    p.add_argument("--paused", action="store_true", help="窗口定位后暂停")
    p.add_argument("--speed", default="1", choices=("0.25", "0.5", "1", "2", "4", "8", "max"))
    args = p.parse_args(argv)
    if not 0 <= args.start_at <= END:
        p.error(f"--start-at 应在 0 至 {END} 之间")
    if not args.watch and (args.paused or args.start_at or args.speed != "1"):
        p.error("请配合 --watch 使用观战选项")
    args.speed = None if args.speed == "max" else float(args.speed)
    return args


def run(args):
    view = None
    if args.watch:
        lesson = party.spectate.Lesson("三人转甲", END, party._lesson(3).cues + CUES)
        view = party.PartyViewer(3, lesson=lesson, start_at=args.start_at, paused=args.paused, speed=args.speed)
        view._stops.update(f for f, _ in CUES)
    try:
        preview = view.preview if view else None
        while True:
            try:
                with party.PGM(args.roms, region=0, exe=args.exe) as game:
                    party.start(game, 3, preview=preview, every=1)
                    play(game, preview=preview, every=1,
                         checkpoint=lambda g, r: print(f"F{g.frame} · {r['lesson']}", flush=True))
                if view:
                    view.finish()
                break
            except party.spectate._Restart:
                continue
    except party.spectate.SpectatorClosed:
        pass
    finally:
        if view:
            view.close()


def main(argv=None):
    try:
        run(_args(argv))
    except (OSError, RuntimeError, ValueError, BadZipFile, party.spectate.TclError) as exc:
        raise SystemExit(f"三人转甲已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
