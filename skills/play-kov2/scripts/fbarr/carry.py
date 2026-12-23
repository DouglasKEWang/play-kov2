"""大陆 M204 双打借令。徐晃战省一本吴子兵法，满八格连吃两牌，再把两枚令都还给血赵云。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, corner, recruit, rescue, cart
else:
    import continuation, corner, recruit, rescue, cart

nj, wei, zh = corner.nj, corner.wei, corner.zh
START, END = corner.END, 111722
LOG = Path(__file__).with_name("carry.json")


both = recruit.both
LOAN = 111266

CHECKS = {
    96754: both(0x248de804, "分铁莲花，保住吴子兵法", hp=(68, 55), book=(0, 2), lotus=(5, 0)),
    97405: both(0xd82f4e49, "血赵云选中了吴子兵法，这一拍松开道具键", hp=(68, 55), book=(0, 2)),
    97504: both(0xd7ba2c63, "确认两本都还在", hp=(68, 55), book=(0, 2), boss=611),
    97904: both(0xb084d689, "准备换真方天画戟", hp=(68, 55), book=(0, 2), boss=495),
    98239: both(0x8a5b241a, "中途不需补交吴子兵法", hp=(68, 55), book=(0, 2), boss=354, weapon2=None),
    98942: both(0xf6b2a281, "换回红缨梨花枪", hp=(68, 55), weapon2="0x0243", book=(0, 2)),
    99744: both(0x837aa2f8, "徐晃血条清空，孔明最后一击", hp=(68, 55), boss=0, hits=(11,)),
    100431: both(0xb006d617, "血赵云捡到徐晃令，书还在", hp=(68, 55), xu=(0, 1), book=(0, 2)),
    100959: both(0x32f3210f, "到分路，与用书的路线同一画面，盘里多一本", hp=(68, 79), book=(0, 2),
                 score=(154403900, 20050100), xu=(0, 1)),
    101485: both(0xff4b5069, "走江陵道护黄盖", hp=(68, 79), book=(0, 2)),
    102034: both(0x7876b576, "留开红缨梨花枪的枪尾", hp=(68, 79), pos2=(272, 141)),
    103519: both(0x963f674d, "黄盖相邀", hp=(68, 79), book=(0, 2)),
    104263: both(0x60ebd325, "下方上车", hp=(68, 79), book=(0, 2), xu=(0, 1)),
    107419: both(0xa12ecf6e, "每人至少一格气", hp=(68, 79), gauge=(1, 1)),
    108300: both(0x881a5ee0, "张辽战换甲", hp=(68, 79), armor_drop="0x026C"),
    108710: both(0x14e261d3, "子龙朱雀中五火神焰扇补伤", hp=(68, 79), hits=(8,), boss=516),
    110946: both(0x10bf054c, "张辽归零，保住两本吴子兵法", hp=(68, 79), boss=0, book=(0, 2)),
    111266: both(0xa939077e, "一人六格一人五格，先不捡水与牌", hp=(68, 79), used=(6, 5), refill=2,
                 book=(0, 2), xu=(0, 1), spent1=((2, "0x0230"), (4, "0x0233"), (5, "0x0234")),
                 spent2=((1, "0x023A"),)),
    111299: both(0x14333b56, "血赵云开普通盘选曹仁", hp=(68, 79), spent2=((1, "0x023A"),)),
    111324: both(0x11be3fcc, "选好以后直接同按跳和选物", hp=(68, 79), ground_caoren=1, used=(6, 4)),
    111344: both(0x492bf341, "曹仁落地，孔明先过去接", hp=(68, 79), ground_caoren=1, used=(6, 4)),
    111378: both(0xe8a861fd, "孔明只剩一格，先别碰神龙古水", hp=(68, 79), used=(7, 4),
                 spent1=((2, "0x0230"), (4, "0x0233"), (5, "0x0234"), (7, "0x023A"))),
    111414: both(0xd8bf9a66, "第二枚是仍有一次的徐晃", hp=(68, 79), ground_xu=1, used=(7, 3)),
    111460: both(0x283e1cf3, "满八格，三空令、曹仁与徐晃都在孔明身上", hp=(68, 79), used=(8, 3),
                 spent1=((2, "0x0230"), (4, "0x0233"), (5, "0x0234"), (7, "0x023A")), xu=(1, 0)),
    111497: both(0x77f5fbaa, "血赵云持水，白牌还剩两张", hp=(68, 79), refill=2, water=(0, 1)),
    111523: both(0xf8d9b2ce, "第一张给孔明，五令都加一", hp=(68, 79), used=(8, 4), refill=1, xu=(2, 0),
                 caoren=(1, 0), niu=(1, 0), he=(1, 0), dun=(1, 0)),
    111557: both(0x0e70d2c2, "两人错开，留第二张给孔明", hp=(68, 79), pos1=(208, 195), pos2=(106, 194)),
    111572: both(0xef35ef13, "第二张再补五次，一共十一次", hp=(68, 79), xu=(3, 0), caoren=(2, 0),
                 niu=(2, 0), he=(2, 0), dun=(2, 0), refill=0),
    111601: both(0xfd02232d, "血赵云吃东西，孔明盘中选徐晃", hp=(68, 99), used=(8, 4)),
    111627: both(0x30f0b8b9, "徐晃先还，保留水与吴子兵法", hp=(68, 104), ground_xu=1, xu=(0, 0), water=(0, 1),
                 book=(0, 2)),
    111640: both(0x634d38c8, "地上图标不能说明还有几次", hp=(68, 104), ground_xu=1),
    111662: both(0x693f2bd9, "血赵云接回三次徐晃", hp=(68, 104), xu=(0, 3), used=(7, 5)),
    111694: both(0x94796ee3, "孔明丢第二枚令，曹仁已补过", hp=(68, 104), ground_caoren=1, caoren=(0, 0)),
    111711: both(0x19c79d85, "先捡对东西再查次数", hp=(68, 104), used=(6, 5)),
    111722: both(0x77d849ad, "还回两令，孔明还捡了一本吴子兵法", hp=(68, 104), water=(0, 1), book=(1, 2),
                 xu=(0, 3), caoren=(0, 2), niu=(2, 0), he=(2, 0), dun=(2, 0), used=(7, 6)),
}
CUES = (
    (START, "省吴子兵法"),
    (100959, "走江陵"),
    (108471, "八阵图接子龙朱雀"),
    (111266, "借令"),
    (111497, "补满"),
    (111601, "归还"),
    (END, "两席查盘"),
)
GUIDE = (
    (97405, "血赵云这次不用吴子兵法"),
    (100959, "保留两本收徐晃，分路投 B"),
    (104263, "救黄盖，上车"),
    (110946, "八阵图接子龙朱雀，保留两本过张辽"),
    (111460, "血赵云先丢曹仁，再丢徐晃"),
    (111572, "血赵云捡水，孔明满八格吃两牌"),
    (END, "先还徐晃，再还曹仁，核对三次和两次"),
)
TRIALS = {}


def read_inputs(path=LOG):
    if START != 96621 or corner.CHECKS[START].crc != 0x430cbd58:
        raise ValueError("需要徐晃左下角接到一百一十三连")
    # Reuse the exact four-frame omission tested on the earlier boss.
    base = recruit.read_inputs()
    spare, _, checks = recruit.trials(base)[97405]["book"]
    if max(checks) != rescue.START or not cart.START < LOAN < cart.END:
        raise ValueError("省吴子兵法或借令的接续点已变动")
    result = (wei.prefix(base, 97405 - START) + spare + rescue.read_inputs()
              + wei.prefix(cart.read_inputs(), LOAN - cart.START)
              + zh.replay.read_inputs(path, frames=END - LOAN))
    if sum(n for n, _, _ in result) != END - START:
        raise ValueError("借令回放长度不符")
    return result


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, corner.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = corner.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class CarryViewer(corner.CornerViewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "包括左下角的对照分支")


def main(argv=None):
    try:
        args = _args(argv)
        wei._run_lesson(args, "高分江陵 · 借令还令", END, corner.CUES[:-1] + CUES, CarryViewer,
                        play, args.compare, "两枚令回到原主")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
