"""《三国战纪 2 群雄争霸》中国版 204，N 模式单人第一章十八将练习。"""
import argparse
from pathlib import Path
from typing import NamedTuple
from zipfile import BadZipFile
from zlib import crc32

if __package__:
    from . import selection
else:
    import selection


class Check(NamedTuple):
    peak: int
    first: int          # First frame displaying this value in the sprite list.
    score: int          # 1P total at the end of the branch.
    picture: int        # BGRX CRC two frames after first.
    final: int          # BGRX CRC at the common end frame.
    trace: int          # CRC of every frame's largest visible HIT label, zero if absent.


class Drill(NamedTuple):
    name: str
    character: int      # Character ID, distinct from the cursor position.
    taps: int
    gap: int            # Released frames between four-frame A pulses.
    delay: int          # Released frames before either follow-up.
    move: str
    entry: int
    ready: int
    release: Check
    plain: Check | None  # None only when identical to release. Still run both trials.
    special: Check

    def reference(self, branch):
        return {"release": self.release, "plain": self.plain or self.release,
                "special": self.special}[branch]


# Cursor order from the 1P starting square, first the ordinary row, then the upper row.
DRILLS = (
    Drill("关羽", 0, 4, 13, 10, "28A", 0x070e60fe, 0xfe8e3d9c,
          Check(4, 4602, 0, 0x3b3a9a26, 0x5597477a, 0x59f977c9), None,
          Check(5, 4629, 21200, 0xa11abcb0, 0xab5a02ca, 0x0a3b4e08)),
    Drill("貂蝉", 6, 4, 13, 10, "28A", 0x2788d649, 0xda9aa2f3,
          Check(4, 4603, 0, 0xd31993cb, 0xa344f9d3, 0x05f19498), None,
          Check(6, 4632, 3300, 0x6f97f28f, 0xfa16391d, 0xa299ec3f)),
    Drill("张飞", 1, 3, 10, 3, "236A", 0xfc058b85, 0xa9e3ba71,
          Check(2, 4566, 0, 0x81e6beb8, 0x6a577285, 0xdea6fa27),
          Check(3, 4585, 0, 0x60769e2e, 0xf0e1e7b8, 0xfd2584e6),
          Check(4, 4592, 10200, 0xf4adea52, 0xb18fa62e, 0xfbba7126)),
    Drill("庞统", 7, 4, 13, 36, "28A", 0xeb2a89d1, 0xba5a2399,
          Check(4, 4603, 0, 0x18eb6328, 0x059414c7, 0xc6cb8e0b), None,
          Check(5, 4662, 18200, 0xe859ab27, 0xddd54196, 0xe78bac4b)),
    Drill("马超", 4, 4, 19, 10, "28A", 0xaa46d32e, 0x53a8f305,
          Check(5, 4620, 0, 0x1b66d04c, 0x156547c4, 0x97984f46), None,
          Check(6, 4660, 16200, 0x2f8e5979, 0x12ef66de, 0x2362f18b)),
    Drill("孙权", 8, 4, 13, 9, "236A", 0xa2d84517, 0x20fcc4c1,
          Check(3, 4601, 0, 0x3c8ed091, 0x811f241a, 0x91015f53),
          Check(4, 4632, 5400, 0x8783282f, 0xf1a97097, 0x7aa80190),
          Check(4, 4636, 59600, 0x3ab17808, 0x602957a5, 0xb410731e)),
    Drill("黄忠", 3, 4, 19, 22, "236A", 0x835a9dda, 0x337f0061,
          Check(4, 4610, 0, 0x4fe38b99, 0x2093146c, 0x1da1a9b0), None,
          Check(7, 4672, 9000, 0x6da48ee4, 0x28222957, 0xb9f4c933)),
    Drill("赵云", 2, 4, 10, 36, "6A 后再点四次 A", 0xe105ea60, 0x2d9cc0bf,
          Check(3, 4588, 0, 0x3d8ef65f, 0x670caf03, 0x95dfb62d), None,
          Check(4, 4620, 1800, 0x01012020, 0x2820087d, 0x3aa1e319)),
    Drill("孔明", 5, 4, 19, 10, "236A", 0xe2abef72, 0xe0ba58bb,
          Check(4, 4602, 0, 0xff39be9e, 0x9165f680, 0x79fcc047), None,
          Check(5, 4630, 5400, 0xee56015d, 0xf1fa3e19, 0x8f72fb23)),
    Drill("逆关羽", 9, 4, 10, 16, "28A", 0x145ee930, 0x8119b9c0,
          Check(4, 4601, 0, 0x317154b7, 0x84ca68e7, 0x9033961a), None,
          Check(5, 4625, 29000, 0xa0be56c5, 0xc79940f7, 0xde171c52)),
    # After all three selection codes a few background pixels change in this
    # opening. The hit trace, timing, score and input stream remain identical.
    Drill("伪貂蝉", 15, 4, 13, 10, "28A", 0x2f6d7a4e, 0xfae717f9,
          Check(4, 4603, 0, 0x9c7172fc, 0xb1a02598, 0x05f19498), None,
          Check(6, 4632, 3600, 0x7497cceb, 0xf2e2dd81, 0xa299ec3f)),
    Drill("莽张飞", 10, 4, 16, 36, "236A", 0x98e83802, 0x4d61ada6,
          Check(4, 4630, 0, 0x670d5a1b, 0x27cb690e, 0xbd666ec5), None,
          Check(5, 4648, 22800, 0x095971db, 0x0a908987, 0x9b38a9ce)),
    Drill("隐庞统", 16, 4, 13, 36, "28A", 0x9d0094cd, 0x40c8bbe9,
          Check(4, 4603, 0, 0xefd2e0b8, 0xcc3da9b9, 0xc6cb8e0b), None,
          Check(5, 4662, 21000, 0xa52e6fc4, 0x7a1a8d27, 0xe78bac4b)),
    Drill("锦马超", 13, 4, 16, 16, "6A 后再点四次 A", 0x7335c39b, 0xac4a435a,
          Check(4, 4607, 0, 0x4d3eecb6, 0x522c9e3a, 0x5a632dc8), None,
          Check(5, 4631, 3600, 0xe65b219e, 0x09a20084, 0xb134bf18)),
    Drill("霸孙权", 17, 3, 10, 9, "236A", 0x06b235a8, 0xbc1897fc,
          Check(2, 4573, 0, 0x5aeb931c, 0x39363892, 0x61676810),
          Check(3, 4601, 0, 0x59c1a55f, 0x8e067618, 0x2b4fd438),
          Check(4, 4624, 17800, 0xec6b1879, 0x50e3fe7c, 0x1318fa1f)),
    Drill("猛黄忠", 12, 4, 13, 44, "236A", 0x4654c32f, 0x0e8c57af,
          Check(4, 4607, 0, 0xa4d7591d, 0x654f9a87, 0xa2df16bd), None,
          Check(5, 4649, 11600, 0x134fe9b4, 0x796ff750, 0x0c069510)),
    Drill("血赵云", 11, 4, 10, 36, "236A", 0xa67f6f59, 0x1515ab0e,
          Check(4, 4619, 0, 0xf805634f, 0x5a283632, 0x3ce857a0), None,
          Check(5, 4644, 39000, 0x6a4430c1, 0xb24cfe33, 0xf8c77fd5)),
    Drill("智孔明", 14, 4, 19, 10, "236A", 0x18d2efa9, 0x98868a55,
          Check(4, 4602, 0, 0x17967312, 0x4656e4c7, 0x79fcc047), None,
          Check(6, 4637, 13800, 0x9d0d9f90, 0x35b73085, 0xeeb54114)),
)
BRANCHES = {"release": "松手", "plain": "再按 A", "special": "接技能"}
SELECT, CONFIRM, ENTRY, READY = 2234, 2474, 4395, 4531
TAIL = 148
# The two forward-attack recordings include four more taps, even if a hit was missed.
FOLLOW_UP = {
    "28A": ("down",) * 3 + ("up+a",) * 4,
    "236A": ("down",) * 3 + ("down+right",) * 3 + ("right+a",) * 4,
    "6A 后再点四次 A": ("right+a",) * 4 + ("",) * 4 + (("a",) * 4 + ("",) * 4) * 4,
}


def frames(drill, branch):
    """The complete 1P input stream starting at F4532. Empty strings release all keys."""
    press = ("a",) * 4
    lead = (press + ("",) * drill.gap) * (drill.taps - 1) + press
    follow = {"release": (), "plain": press, "special": FOLLOW_UP[drill.move]}[branch]
    if drill.delay + len(follow) > TAIL:
        raise ValueError("续招超出观察窗口")
    return lead + ("",) * drill.delay + follow + ("",) * (TAIL - drill.delay - len(follow))


def select_hero(g, position, battle):
    """Slot 0 is the unconfirmed roster. Never forward any other seat's keys."""
    g.load(0)
    if g.frame != SELECT:
        raise RuntimeError(f"选人读档帧异常 F{g.frame}")
    selection.solo(g, position)
    g.step(CONFIRM - g.frame)
    advance_p1(g, battle)


def advance_p1(g, route):
    for n, *seats in route:
        g.step(n, seats[0] if seats else "")


def checkpoint(g, frame, checksum, name):
    actual = crc32(g.screen())
    if (g.frame, actual) != (frame, checksum):
        raise RuntimeError(f"{name} 画面不符，实测 F{g.frame} 0x{actual:08x}，"
                           f"参考 F{frame} 0x{checksum:08x}。请检查核心、地区和 BIOS。")


def measure(g, drill, branch, read_hit_labels, viewer=None):
    """Begin at F4531. The viewer only receives observations after a completed step."""
    trace = bytearray()
    peak = first = picture = 0
    label = f"{drill.name}  {BRANCHES[branch]}"
    if branch == "special":
        label += " " + drill.move
    for keys in frames(drill, branch):
        g.step(1, keys)
        ram = g.ram()
        value = max((item["value"] for item in read_hit_labels(ram)), default=0)
        trace.append(value)
        if value > peak:
            peak, first = value, g.frame
            picture = 0
        if first and g.frame == first + 2:
            picture = crc32(g.screen())
        if viewer is not None:
            viewer.preview(g, keys, 0, f"{label}    HIT {value or '—'}    峰值 {peak or '—'}")

    # Fixed 1P fields in the read-only, CPU-order M204 snapshot. No dependence on
    # whether the body sprite happens to be drawn in the last frame.
    if ram[0x13DD6] != drill.character or g.frame != READY + len(trace):
        raise RuntimeError(f"{label} 角色或结束帧不符，实测编号 {ram[0x13DD6]}，F{g.frame}")
    score = int.from_bytes(ram[0x13DDE:0x13DE2], "big")
    return Check(peak, first, score, picture, crc32(g.screen()), crc32(trace))


def verify(drill, branch, actual):
    expected = drill.reference(branch)
    if actual == expected:
        return
    diffs = []
    for key, got, ref in zip(Check._fields, actual, expected):
        if got != ref:
            spec = "#010x" if key in ("picture", "final", "trace") else "d"
            diffs.append(f"{key} 实测 {got:{spec}}，参考 {ref:{spec}}")
    raise RuntimeError(f"{drill.name} {BRANCHES[branch]} 不符，" + "，".join(diffs))


def run(g, drills, route, read_hit_labels, *, compare=True, viewer=None):
    """Run selected drills in a dedicated fresh host. Slots 0 and 1 are process-local."""
    if (g.frame, g.region, g.fps) != (0, 0, 60):
        raise ValueError("需要从零启动的 60 Hz 中国版 M204 主机")
    advance_p1(g, route.TITLE + route.ROSTER + route.JOIN)
    if g.frame != SELECT:
        raise RuntimeError(f"单人选人应在 F{SELECT}，实际为 F{g.frame}")
    g.save(0)
    completed = 0
    for drill in drills:
        select_hero(g, DRILLS.index(drill), route.TO_BATTLE)
        checkpoint(g, ENTRY, drill.entry, drill.name)
        g.step(READY - ENTRY)
        g.save(1)
        for branch in (BRANCHES if compare else ("special",)):
            g.load(1)
            checkpoint(g, READY, drill.ready, drill.name)
            result = measure(g, drill, branch, read_hit_labels, viewer)
            verify(drill, branch, result)
            completed += 1
            print(f"{drill.name}  {BRANCHES[branch]}  {result.peak} HIT @ F{result.first}"
                  f"  得分 {result.score}  F{result.first + 2} CRC {result.picture:08x}"
                  f"  F{g.frame} CRC {result.final:08x}  通过", flush=True)
    return completed


def preview(drills):
    print("中国版 M204  N 单人  第一章  参考值，未启动游戏")
    print("角色  A 次数  中间松开帧  续招前松开帧  续招  峰值与得分（松手 / 再按 A / 接技能）")
    for d in drills:
        summary = " / ".join(f"{d.reference(k).peak} HIT {d.reference(k).score}分" for k in BRANCHES)
        print(f"{d.name}  {d.taps}  {d.gap}  {d.delay}  {d.move}  {summary}")
    print("每次 A 按 4 帧。6A 表示前和 A 同按。峰值不判定目标归属。")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roms", nargs="?", type=Path, help="本地游戏与 BIOS 压缩包所在目录")
    parser.add_argument("--exe", type=Path, help="自建的 kov2pgm.exe，也可设 KOV2_PGM_EXE")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--hero", choices=[d.name for d in DRILLS], help="指定一名武将")
    group.add_argument("--all", action="store_true", help="依次跑十八将")
    parser.add_argument("--list", action="store_true", help="只预览节奏与参考数据，无需 ROM")
    parser.add_argument("--compare", action=argparse.BooleanOptionalAction, default=True,
                        help="默认对照三支，--no-compare 只跑技能支并照常核验")
    parser.add_argument("--watch", action="store_true", help="在练习段显示可暂停的观战窗口")
    args = parser.parse_args(argv)
    chosen = [d for d in DRILLS if not args.hero or d.name == args.hero]
    if args.list:
        preview(chosen)
        return 0
    if not args.roms or not (args.hero or args.all):
        parser.error("请指定游戏目录和 --hero 角色名 或 --all，也可先用 --list")
    try:
        if __package__:
            from . import duo
            from .kov2_state import read_hit_labels
            from .pgm import PGM
        else:
            import duo
            from kov2_state import read_hit_labels
            from pgm import PGM

        def play(viewer=None):
            with PGM(args.roms, region=0, exe=args.exe) as g:
                count = run(g, chosen, duo, read_hit_labels, compare=args.compare, viewer=viewer)
            print(f"核验完成，共 {len(chosen)} 名角色，{count} 个分支。", flush=True)

        if not args.watch:
            play()
            return 0
        if __package__:
            from . import spectate
        else:
            import spectate
        try:
            viewer = spectate.Spectator(title="十八将单人练习", mode="练习")
            try:
                play(viewer)
                viewer.finish()
            finally:
                viewer.close()
        except spectate.SpectatorClosed:
            print("观战已关闭，未完成的练习没有计为通过。")
            return 130
        except spectate.TclError as error:
            raise RuntimeError(f"观战窗口不可用，{error}") from error
    except (ValueError, RuntimeError, OSError, ImportError, BadZipFile) as error:
        parser.exit(1, f"练习停止，{error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
