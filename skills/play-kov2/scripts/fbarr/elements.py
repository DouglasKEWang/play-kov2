"""M204 只看同一帧的伤害通道、当前生命和滚动血条。"""
import argparse
from zlib import crc32

if __package__:
    from . import replay
    from .kov2_state import read_ram
    from .pgm import PGM
else:
    import replay
    from kov2_state import read_ram
    from pgm import PGM

CHANNELS = ("ice64", "fire64", "lightning64", "blast64")
# F / screen CRC / instantaneous HP / visible HP. Slot 28 is Xiahou Dun
# only on this route in this interval. Never infer a boss from a slot alone.
CHECKS = {
    12000: (0x42b5f0f5, 288, 288),
    12013: (0x433141db, 280, 288),
    12015: (0xb7acab51, 280, 286),
    12021: (0x84d996ff, 280, 280),
    12603: (0xaaa0c572, 199, 199),
    12604: (0xf393341c, 187, 199),
    12616: (0xb2a83229, 187, 187),
    12637: (0xb60db220, 175, 187),
    12675: (0x3ea775be, 163, 175),
    12693: (0x720ccc12, 163, 163),
    13277: (0x6dafac15, 163, 163),
    13278: (0x976cdff2, 124, 163),
    13279: (0x33780f5a, 124, 162),
    13317: (0xe48dd486, 124, 124),
    13361: (0x19aee719, 124, 124),
}


def scaled(base, factor):
    """One observed elemental component. Excludes other hit and state modifiers."""
    if type(base) is not int or base < 0:
        raise ValueError("基础伤害必须是非负整数")
    if type(factor) is not int or not 0 <= factor <= 255:
        raise ValueError("系数应为 0 到 255 的整数")
    return base * factor // 64


def compare(row, base=64):
    """Equal base in each channel. Do not add these alternatives together."""
    return tuple(scaled(base, row[k]) for k in CHANNELS)


def observe(g):
    rows = g.combat()
    boss = read_ram(g.ram())["boss"]
    enemy = rows.get(28)
    if (not boss or boss["name"] != "夏侯惇" or not enemy
            or enemy["role"] != 29 or compare(enemy) != (64, 64, 88, 64)):
        raise RuntimeError(f"F{g.frame} 未确认夏侯惇与四项系数，请检查驱动、版本和输入")
    return crc32(g.screen()), enemy["hp"], boss["hp_pixels"]


def _advance(g, rows, target):
    stop = 0
    for n, p, q in rows:
        stop += n
        if stop > g.frame:
            g.step(min(stop, target) - g.frame, p, q)
        if g.frame == target:
            return
    raise RuntimeError(f"输入不足，未到 F{target}")


def verify(g, control=False):
    """Run the original input stream from boot, splitting at damage samples."""
    if g.frame != 0:
        raise ValueError("从开机第 0 帧开始")
    if not control and g.combat():
        raise RuntimeError("开机前出现残留战斗数据")
    rows = replay._plan(True, False, False, False)[0]
    for target, expected in CHECKS.items():
        _advance(g, rows, target)
        if control:
            value = crc32(g.screen()), read_ram(g.ram())["boss"]["hp_pixels"]
            expected = expected[0], expected[2]
        else:
            value = observe(g)
        if value != expected or target != g.frame:
            raise RuntimeError(f"F{target}: {value} != {expected}, frame={g.frame}")
        if control:
            continue
        print(f"F{target}  实血 {value[1]:3}  血条 {value[2]:3}  CRC {value[0]:08x}")
        if target == 12000:
            g.save()
            if observe(g) != expected:
                raise RuntimeError("保存后同帧读数改变")
        if target == 12015:
            g.load()
            if g.frame != 12000 or observe(g) != CHECKS[12000]:
                raise RuntimeError("恢复后同帧读数改变")
            _advance(g, rows, target)
            if observe(g) != expected:
                raise RuntimeError("读档复跑与首次不符")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roms", help="本机已有游戏和 BIOS 的目录")
    parser.add_argument("--compare", action="store_true", help="另开空白实例，不调用 combat，核对画面和血条")
    args = parser.parse_args()
    with PGM(args.roms, region=0) as g:
        verify(g)
    print(f"夏侯惇  冰 64  火 64  雷 88  爆 64  通过 {len(CHECKS)} 帧，含保存和恢复")
    if args.compare:
        with PGM(args.roms, region=0) as g:
            verify(g, control=True)
        print("无战斗查询的独立开机对照一致")


if __name__ == "__main__":
    main()
