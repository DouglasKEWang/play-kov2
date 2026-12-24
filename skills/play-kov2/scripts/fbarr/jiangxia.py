"""大陆 204 江夏对照和四席投票，离线重放，仅输出文字。

在 fbarr 目录内执行 python -B jiangxia.py --roms <本机目录> --players 3。
2 为双人江夏对照，3 为三人江夏，4 为第二章临时加入和补票测试。
使用项目自带的开局输入和同目录的 jiangxia.json。输入均按帧计，
每行是 [持续帧数, 1P, 2P, ...]，按键位与 pgm.keymask 一致。
"""
import argparse
import json
from pathlib import Path
from zipfile import BadZipFile
from zlib import crc32

if __package__:
    from . import longban, party, replay
    from .kov2_state import read_ram
    from .pgm import PGM, keymask
else:
    import longban
    import party
    import replay
    from kov2_state import read_ram
    from pgm import PGM, keymask


LOG = Path(__file__).with_name("jiangxia.json")
WATER = "0x021B"
DUO_START, JOIN = 48440, 32918
DUO_END, TRIO_END = 63940, 72185
# Frame -> CRC32 of the raw 448 x 224 BGRX image, summary, water by seat,
#           vote counts (A, B), and mandatory identified drops when specified.
DUO = {
    DUO_START: (0xe4e5b1bd, "先核对双人队伍中已有的神龙古水", (0, 1), (0, 0), None),
    48494: (0x3a113d57, "两票 B，前往江夏求救兵", (0, 1), (0, 2), None),
    55429: (0x8502b0cd, "司马懿出场前，别把 021E 当成神龙古水", (0, 1), None, ("0x021E", "0x022C")),
    55753: (0x4f6131ca, "两人对司马懿", (0, 1), None, None),
    62971: (0x74f72e21, "司马懿血条已空，先等战利品落地", (0, 1), None, ()),
    63421: (0xfee9bdac, "确认孙子兵法、金珠、烟雾弹、铁莲花、天师道袍", (0, 1), None,
            ("0x0225", "0x022A", "0x022C", "0x022D", "0x0274")),
    DUO_END: (0xe2da68b7, "进入下一段，2P 的一瓶是原有的", (0, 1), None, ()),
}
# The updated reader can also recognize 孙子兵法 and 天师道袍 on the ground.
# The book is visible at F71573, but no longer readable at F71600.
TRIO_LOOT = (WATER, "0x022A", "0x022A", "0x022C", "0x022C", "0x022D", "0x0274")
TRIO = {
    53013: (0x080f9b05, "孔明、血赵云、张飞全投 B", (0, 0, 0), (0, 3), None),
    53486: (0xffe6c962, "江夏护送，留意骑马的刘琦", (0, 0, 0), None, None),
    62753: (0x8f356404, "先躲开雷柱，三席都有余力", (0, 0, 0), None, None),
    64689: (0x8a6eb63c, "孔明变曹仁，队友保留侧面退路", (0, 0, 0), None, None),
    71210: (0xa527ac34, "司马懿血条已空，先停手", (0, 0, 0), None, ()),
    71573: (0x62263975, "张飞附近有一瓶神龙古水", (0, 0, 0), None, (WATER, "0x0225", *TRIO_LOOT[1:])),
    71600: (0x929c4fb0, "3P 按 A 后显示夜明珠，神龙古水仍在地上", (0, 0, 0), None, TRIO_LOOT),
    71628: (0x52ebdf8d, "3P 再按 A，第三格有一瓶神龙古水", (0, 0, 1), None, TRIO_LOOT[1:]),
    71689: (0xf4b755ff, "张飞开道具盘向右，确认神龙古水后切回金珠", (0, 0, 1), None, TRIO_LOOT[1:]),
    71740: (0xf3181a96, "孔明与血赵云分别拾取食物回血", (0, 0, 1), None, TRIO_LOOT[1:]),
    TRIO_END: (0xdf74cffc, "进入下一段，神龙古水仍在 3P 包里", (0, 0, 1), None, ()),
}
# The fourth seat joins a three-player cabinet in chapter 2.
VOTES = {
    33445: (0xf36017cd, "四人同时按 B，只看到三票", None, (0, 3), None),
    33461: (0x044f0d79, "4P 再按一次 B，四个图标齐全", None, (0, 4), None),
}


def _check_rows(data, seats, length):
    if not isinstance(data, list):
        raise ValueError("输入需要用数组表示")
    for row in data:
        if (not isinstance(row, list) or len(row) != seats + 1
                or any(type(value) is not int for value in row)
                or not 1 <= row[0] <= 36000):
            raise ValueError(f"无效的 {seats} 席输入行")
        for button in row[1:]:
            keymask(button)
    if sum(row[0] for row in data) != length:
        raise ValueError("输入记录总帧数不匹配")
    return data


def read_inputs(path=LOG):
    path = Path(path)
    if path.stat().st_size > 256 * 1024:
        raise ValueError("输入记录过大")
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    specs = {"duo": (2, DUO_END - DUO_START), "shared": (3, JOIN - party.END[3]),
             "trio": (3, TRIO_END - JOIN), "vote": (4, max(VOTES) - JOIN)}
    if not isinstance(rows, dict) or rows.keys() != specs.keys():
        raise ValueError("缺少江夏或投票输入")
    return {k: _check_rows(rows[k], *v) for k, v in specs.items()}


def _water(players):
    return tuple(sum(slot["count"] for slot in players[i]["item_candidates"]
                     if slot["id"] == WATER) for i in sorted(players))


def _items(state):
    return tuple(sorted(d["item_id"] for d in state["drops"] if d.get("item_id")))


def _expect(frame, label, actual, expected):
    if actual != expected:
        raise RuntimeError(f"F{frame} {label} 应为 {expected}，实测为 {actual}")


def _check(g, expected, players, state=None):
    crc, text, water, votes, drops = expected
    _expect(g.frame, "画面", f"{crc32(g.screen()):08x}", f"{crc:08x}")
    if state is None:
        state = read_ram(g.ram(), sprites=True)
    team = state["players"]
    _expect(g.frame, "席位", sorted(team), list(range(1, players + 1)))
    if water is not None:
        _expect(g.frame, "神龙古水", _water(team), water)
    if votes is not None:
        _expect(g.frame, "投票", state["choice_marks"], dict(zip("AB", votes)))
    if g.frame in (71628, 71689, TRIO_END) and players == 3:
        slot = tuple((x["slot"], x["count"]) for x in team[3]["item_candidates"] if x["id"] == WATER)
        _expect(g.frame, "3P 神龙古水格位和数量", slot, ((3, 1),))
        if g.frame == 71689:
            _expect(g.frame, "3P 道具盘", team[3]["open_panel"], "items")
            _expect(g.frame, "3P 当前选中", team[3]["hud_item_id"], WATER)
    if drops is not None:
        _expect(g.frame, "地面道具", _items(state), drops)
    print(f"F{g.frame} · {text} · {crc:08x}", flush=True)


def _through(g, rows, target):
    for n, *keys in rows:
        if g.frame == target:
            break
        g.step(min(n, target - g.frame), *keys)
    _expect(g.frame, "分支起点", g.frame, target)


def _run(g, rows, players, checks, sweep=None):
    """Watch every frame during the reward window, including blinking loot."""
    boundary = sorted(f for f in checks if f > g.frame)
    if sweep is not None:
        boundary = sorted(set(boundary) | {sweep})
    first = None
    last = None
    ground = set()
    if g.frame in checks:
        _check(g, checks[g.frame], players)
    for n, *keys in rows:
        target = g.frame + n
        while g.frame < target:
            if sweep is not None and g.frame >= sweep:
                stop = g.frame + 1
            else:
                stop = min(target, next((p for p in boundary if p > g.frame), target))
            g.step(stop - g.frame, *keys)
            state = None
            if sweep is not None and g.frame >= sweep:
                state = read_ram(g.ram(), sprites=True)
                found = _items(state)
                ground.update(found)
                if WATER in found:
                    if first is None:
                        first = g.frame
                    last = g.frame
            if g.frame in checks:
                _check(g, checks[g.frame], players, state)
    _expect(g.frame, "结束帧", g.frame, max(checks))
    if sweep is not None:
        _expect(g.frame, "神龙古水首次、末次可见帧", (first, last),
                (None, None) if players == 2 else (71446, 71618))
        print(f"F{sweep} 至 F{g.frame} 逐帧核对到的地面道具 · {', '.join(sorted(ground))}")
        if first is not None:
            print(f"神龙古水首次出现于 F{first}，最后可见于 F{last}")
        else:
            print("这次双人对照未发现新掉落的神龙古水")


def play(g, players=3):
    """Run one private China M204 test from boot. Returns with the cabinet open."""
    if type(players) is not int or players not in (2, 3, 4):
        raise ValueError("players 只能为 2、3 或 4")
    if g.frame != 0 or g.region != 0 or g.fps != 60 or getattr(g, "closed", False):
        raise ValueError("请使用刚启动的大陆版 204 机台，region=0，60 Hz")
    rows = read_inputs()
    if players == 2:
        replay.replay(g, compare=False, river=True)
        _through(g, longban.read_inputs(), DUO_START)
        _run(g, rows["duo"], players, DUO, sweep=62840)
    else:
        # Both historical branches share the old three-seat recording. A
        # different unlock set changes the picture by the F53013 vote.
        party.start(g, 3, legacy=True)
        _through(g, rows["shared"], JOIN)
        if players == 3:
            _run(g, rows["trio"], players, TRIO, sweep=70622)
        else:
            _run(g, rows["vote"], players, VOTES)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--roms", type=Path, required=True, help="本机 ROM 所在目录")
    parser.add_argument("--exe", type=Path, help="本机编译的 PGM 程序，也可设置 KOV2_PGM_EXE")
    parser.add_argument("--players", type=int, choices=(2, 3, 4), default=3,
                        help="2 双人江夏，3 三人江夏，4 白河四票复测")
    args = parser.parse_args(argv)
    try:
        with PGM(args.roms, region=0, exe=args.exe) as game:
            play(game, args.players)
    except (BadZipFile, OSError, RuntimeError, ValueError) as exc:
        raise SystemExit(f"校验停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
