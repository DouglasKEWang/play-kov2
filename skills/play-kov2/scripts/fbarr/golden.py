"""大陆 M204，北彝陵经骑兵到华容道，跳地刺、救程昱、取巫羽。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, north
else:
    import continuation, north

nj, wei, zh = north.nj, north.wei, north.zh
START, END = north.END, 129940
LOG = Path(__file__).with_name("golden.json")


def both(crc, text, *, chapter=5, **fields):
    return nj.mark(crc, text, chapter=chapter, lives=(3, 2), **fields)

CHECKS = {
    115041: both(0x01d8b610, "同时蹲打，先确认小车位置", hp=(84, 79), pos1=(298, 207), pos2=(201, 215)),
    115158: both(0x4f68c26d, "孔明向左下前攻击", hp=(84, 79), weapon1="0x024C"),
    115209: both(0x0978ea29, "第二次仍然向左", hp=(84, 79), pos1=(319, 213), pos2=(324, 196),
                 score=(154594100, 20527200)),
    115244: both(0x2b5b765e, "小车已破，放弃右室", hp=(84, 79), pos1=(138, 220)),
    115509: both(0xd67c64d9, "上移开箱", hp=(84, 79), pos1=(396, 151), pos2=(422, 159)),
    115743: both(0xcbe09482, "先看火焰弹有没有落地", hp=(84, 79), ground_bomb=1),
    115921: both(0x0a1be416, "孔明带弹离开", hp=(84, 79), bomb=(1, 0), used=(6, 6)),
    116137: both(0xc539cd0b, "清出口处敌人", hp=(84, 79), score=(154762200, 20527700)),
    117337: both(0x06dbd24a, "刀车仍在，走上方", hp=(84, 79), pos1=(403, 164), pos2=(289, 105), timer=11),
    117753: nj.mark(0xf967a8e2, "过场，等下一幕"),
    118222: both(0x8130309c, "骑兵段起手", hp=(84, 79), timer=99),
    120791: both(0x3d91960b, "过骑兵，确认仍保留两次许褚", hp=(84, 79), chu=(2, 0),
                 score=(154829500, 20576300)),
    122468: both(0x129399a3, "往右上角走", hp=(84, 79), pos1=(406, 193), pos2=(423, 181)),
    122600: both(0xd1d8659e, "程昱登场，靠上避开正面", hp=(84, 79), boss=704, boss_name="程昱"),
    122633: both(0xa6b2f7fe, "两人同在上沿，等十三帧", hp=(84, 79), pos1=(410, 117), pos2=(424, 117)),
    122646: both(0xa6998a00, "两席只按跳四帧", hp=(84, 79), pos1=(406, 117), pos2=(423, 117)),
    122665: both(0xdede8d83, "起跳，等地面攻击过去", hp=(84, 79), pos1=(413, 117), pos2=(431, 117)),
    122700: both(0x6abbbee7, "着地前无伤", hp=(84, 79), boss=704),
    122968: both(0xcef2e66b, "先打中再追", hp=(84, 79), boss=630),
    123772: both(0x7818c61a, "追本体时避开夹击", hp=(84, 79), boss=522),
    124710: both(0xb7bcb253, "两席分散", hp=(84, 79), pos1=(420, 191), pos2=(180, 179)),
    126825: both(0x1ab7d752, "上移再折返", hp=(84, 79), pos1=(290, 178), pos2=(72, 166), timer=54),
    128148: both(0x580c91bb, "最后两击", hits=(2,)),
    128529: both(0xec01e038, "看程昱求饶", hp=(84, 79), pos1=(292, 199), pos2=(147, 171)),
    128897: both(0x3a176bd4, "快进对白，准备右防", hp=(84, 79), pos1=(292, 199), pos2=(147, 171)),
    128990: both(0x4d519bf1, "曹操血条出现，孔明位于程昱右侧", hp=(84, 79), second_hp=1056,
                 second_name="曹操", pos1=(156, 187), pos2=(162, 119), score=(154913200, 20659600)),
    129010: both(0x24c08528, "右加选物键，按二十八帧", hp=(84, 79), pos1=(158, 187), pos2=(162, 119)),
    129032: both(0x613d1b3f, "挡住第一刀", hp=(84, 79), pos1=(155, 187)),
    129038: both(0xaead0cbb, "松手，等道谢", hp=(84, 79), pos1=(155, 187)),
    129095: both(0x291dca97, "程昱道谢，先别抢扇", hp=(84, 79), second_hp=1056),
    129190: both(0x53d440f6, "点攻击键过对白，两人马上往下走", hp=(84, 79), pos1=(163, 187),
                 pos2=(162, 119)),
    129221: both(0x89831ac3, "巫羽、程昱令和烟雾弹同时出现", hp=(84, 79), ground_cheng=1, ground_wuyu=1,
                 ground_smoke=1),
    129282: both(0xc1daae8f, "孔明左上，血赵云向左防", hp=(84, 79), pos1=(104, 220), pos2=(415, 162)),
    129323: both(0xc24f6c0e, "先捡令，再向右防", hp=(84, 79), pos1=(95, 184), ground_cheng=1),
    129371: both(0x256edb32, "令在第七格，准备转向右上", hp=(84, 79), cheng=(1, 0), used=(7, 6),
                 ground_wuyu=1, ground_smoke=1),
    129410: both(0x7c62b8cb, "对准巫羽，避开烟雾弹", hp=(84, 79), pos1=(203, 173)),
    129450: both(0xa6f36cc9, "巫羽进第八格，手里仍是五火神焰扇", hp=(84, 79), wuyu=(1, 0), smoke=(0, 0),
                 weapon1="0x024C", used=(8, 6)),
    129539: both(0x633548d6, "吃包子，左上选备用巫羽", hp=(104, 79), wuyu=(1, 0), used=(8, 6)),
    129605: both(0xfbdb9e9d, "巫羽在手，五火神焰扇转为备用", hp=(104, 79), weapon1="0x0261", fan=(1, 0),
                 selected1="0x024C", used=(8, 6)),
    129681: both(0xe0b3bdd1, "丢出五火神焰扇，空出一格", hp=(104, 79), fan=(0, 0), used=(7, 6)),
    129784: both(0x67f0013a, "确认许褚仍有两次", hp=(104, 79), chu=(2, 0), used=(7, 6)),
    129848: both(0x6e8eb7b0, "孔明选中最后一枚火焰弹", hp=(104, 79), selected1="0x022B", bomb=(1, 0)),
    129940: both(0x6b02102a, "两人各腾出一格，曹操战继续", hp=(104, 79), used=(6, 5), cheng=(1, 0),
                 bomb=(0, 0), second_hp=1039, team_score=175574000),
}
CUES = (
    (START, "小车"),
    (115921, "火焰弹"),
    (122633, "跳过地刺"),
    (128990, "挡刀"),
    (129190, "退开"),
    (129371, "巫羽"),
    (129605, "换扇"),
    (END, "曹操战"),
)
GUIDE = (
    (115158, "留车或放弃右室"),
    (115244, "本线打坏小车，刀车未破"),
    (115921, "孔明取火焰弹"),
    (122646, "两人靠右上，同时短按跳"),
    (128897, "追击真身直至求饶"),
    (129010, "孔明等二十帧，再向右防"),
    (129190, "等程昱道谢，点攻击键后向下撤"),
    (129371, "先取程昱令，再向右上取扇"),
    (129539, "包子补满，左上选巫羽"),
    (129605, "核对手持，丢五火神焰扇"),
    (END, "用掉火焰弹，留两格借将"),
)
TRIALS = {
    122633: {
        "ground": ([
            (67, 0, 0),
        ], "不跳，停在右上", {
            122665: both(0x60026dc7, "比较起跳时刻", hp=(84, 79), pos1=(406, 117), pos2=(423, 117)),
            122700: both(0xfc128553, "两席都挨两点伤害", hp=(82, 77), boss=704),
        }),
    },
    128990: {
        "delay19": ([
            (19, 0, 0), (28, 288, 0), (58, 0, 0),
        ], "等19帧，再右防二十八帧", {
            129040: both(0xf1bd7f0e, "比较挡刀站位", hp=(79, 79), pos1=(164, 187)),
            129095: both(0x5e120180, "看道谢对白和血条", hp=(53, 79), pos1=(43, 187), pos2=(294, 119)),
        }),
        "delay21": ([
            (21, 0, 0), (28, 288, 0), (56, 0, 0),
        ], "等21帧，再右防二十八帧", {
            129040: both(0xd1737dac, "比较挡刀站位", hp=(84, 79), pos1=(158, 187)),
            129095: both(0x291dca97, "看道谢对白和血条", hp=(84, 79), pos1=(162, 187), pos2=(162, 119)),
        }),
        "delay40": ([
            (40, 0, 0), (28, 288, 0), (37, 0, 0),
        ], "等40帧，再右防二十八帧", {
            129040: both(0xd1737dac, "比较挡刀站位", hp=(84, 79), pos1=(158, 187)),
            129095: both(0x5673bc09, "看道谢对白和血条", hp=(84, 79), pos1=(185, 187), pos2=(162, 119)),
        }),
    },
    129190: {
        "idle": ([
            (4, 64, 0), (88, 0, 0),
        ], "过完对白两席都不走", {
            129221: both(0x3a58cb6c, "对照第一刀", hp=(70, 79), pos1=(171, 187), pos2=(169, 119)),
            129282: both(0x67562282, "孔明损失十七点", hp=(67, 79), pos1=(286, 187), pos2=(134, 119)),
        }),
    },
    129371: {
        "flat": ([
            (24, 32, 272), (8, 32, 8), (4, 0, 8), (4, 64, 8), (39, 0, 8),
        ], "孔明只向右走三十二帧再捡", {
            129410: both(0x27d9486e, "比较脚线", hp=(84, 79), pos1=(209, 184)),
            129450: both(0xc7c24309, "烟雾弹占住最后一格，巫羽还在地上", hp=(84, 79), cheng=(1, 0),
                         smoke=(1, 0), used=(8, 6), wuyu=(0, 0), ground_wuyu=1),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 114826 or north.CHECKS[START].crc != 0x6a782f1b:
        raise ValueError("需要北彝陵分还两令")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, north.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = north.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class GoldenViewer(north.NorthViewer):
    checks = CHECKS

    def preview(self, g, p1mask, p2mask, label):
        if g.frame in CHECKS:
            self._force = True
        super().preview(g, p1mask, p2mask, label)

    def _refresh(self, masks, label, state):
        super()._refresh(masks, label, state)
        if self.frame <= START:
            return
        self._detail = label
        self._caption_line()


def _args(argv):
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "含前段和六组走位、格挡及拾取对照")


def main(argv=None):
    try:
        args = _args(argv)
        cues = (north.recruit.corner.CUES[:-1] + north.recruit.CUES[:-1]
                + north.CUES[:-1] + CUES)
        wei._run_lesson(args, "北彝陵 · 五火神焰扇换巫羽", END, cues, GoldenViewer,
                        play, args.compare, "两人同跳，救下程昱")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
