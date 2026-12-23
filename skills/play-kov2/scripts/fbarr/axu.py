"""大陆 M204，孟优离象后，孔明八阵图浮空接许褚泰山压顶。补七将后再换甲。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, seven
else:
    import continuation, seven

nj, wei, zh = seven.nj, seven.wei, seven.zh
START, END = seven.END, 153120
LOG = Path(__file__).with_name("axu.json")
both = seven.both

CHECKS = {
    141021: both(0x2f1eb5ec, "确认七枚令、蓝书、金珠和两件甲", hp=(42, 77), chapter=6, used=(8, 5),
                 lamp=(1, 0), box=(1, 0), gold=(1, 0), armor=("0x026B", "0x0277"), he=(1, 0), dun=(1, 0),
                 xu=(0, 1), niu=(2, 0), chu=(2, 0), caoren=(0, 2), cheng=(2, 0)),
    141642: both(0xb602af52, "清山寨，先攒气", hp=(42, 77), chapter=6, pos1=(407, 169), pos2=(321, 216)),
    142672: both(0x09992acc, "孔明先有一格", hp=(42, 77), chapter=6, gauge=(1, 0)),
    143772: both(0xdc18dd31, "两人各有一格", hp=(42, 77), chapter=6, gauge=(1, 1)),
    144687: both(0xa78b1ca2, "孔明攒到两格", hp=(42, 77), chapter=6, gauge=(2, 0)),
    144946: both(0x246eb958, "孟优出场，确认只有一条首领血条", hp=(42, 77), chapter=6, boss=704,
                 boss_width=704, boss_name="孟优"),
    145105: both(0x3fcfa0d6, "孔明落雷术，留一格给后半程", hp=(42, 77), chapter=6, gauge=(2, 0), boss=704),
    145202: both(0x246f6323, "清兵，别连续用光气", hp=(42, 77), chapter=6, gauge=(1, 0)),
    145906: both(0x54dac4d7, "骑象阶段先错线", hp=(42, 77), chapter=6, boss=633),
    146484: both(0x9abc54b3, "反复确认许褚有两次，再选夏侯惇", hp=(42, 77), chapter=6, chu=(2, 0),
                 boss=610, gauge=(1, 0)),
    146617: both(0x943f263a, "两席同时换将", hp=(42, 77), chapter=6, form1="夏侯惇", form2="徐晃",
                 used=(8, 5)),
    146875: both(0x4daa0572, "夏侯惇和徐晃压象", hp=(42, 77), chapter=6, form1="夏侯惇", form2="徐晃",
                 spent1=((1, "0x0230"),), spent2=((4, "0x0231"),)),
    147537: both(0xa1ab1700, "血赵云已退，向右上避开", hp=(42, 76), chapter=6, pos2=(358, 137), form2=None),
    147651: both(0xc74388a0, "血赵云开盘前确认吴子兵法", hp=(42, 76), chapter=6, used=(8, 5)),
    147696: both(0xb3c1e7ff, "确认选中再按道具键", hp=(42, 76), chapter=6, selected2="0x0226"),
    147777: both(0xe60cc338, "血赵云少一格，注意有抗打断也要躲伤害", hp=(42, 76), chapter=6, used=(8, 4)),
    148494: both(0xb2cac708, "孔明回来，仍保有许褚两次", hp=(38, 76), chapter=6, chu=(2, 0), gauge=(1, 0)),
    149041: both(0x0bfb70ee, "孟优剩一层血条", hp=(38, 76), chapter=6, boss=343),
    150451: both(0x2b2be804, "回避起身枪击", hp=(36, 74), chapter=6, boss=119, timer=43),
    150592: both(0x48e672d9, "许褚尚未使用，蓝书留到这里", hp=(36, 74), chapter=6, boss=89, box=(1, 0),
                 gold=(1, 0), chu=(2, 0)),
    150646: both(0x54516d82, "选择连环火甲车", hp=(36, 74), chapter=6, selected1="0x0224", box=(1, 0)),
    150744: both(0xd57fb918, "连环火甲车出场，腾出一格", hp=(36, 74), chapter=6, box=(0, 0), used=(7, 4)),
    150802: both(0x6088c210, "再选金珠，向左投", hp=(36, 74), chapter=6, selected1="0x022A", gold=(1, 0),
                 boss=70),
    150907: both(0x0f04e720, "孔明回到六格，留两格借令", hp=(36, 74), chapter=6, used=(6, 4), box=(0, 0),
                 gold=(0, 0)),
    151355: both(0x0dd7d649, "身位分开，别把队友挤到角落", hp=(36, 74), chapter=6, pos1=(182, 160),
                 pos2=(384, 137), boss=55),
    151594: both(0x3a8b0541, "孟优剩十九，保住一格气", hp=(36, 74), chapter=6, boss=19, gauge=(1, 0)),
    151641: both(0xc3db9318, "见孟优离象，孔明上、下加跳", hp=(36, 74), chapter=6, pos1=(168, 151),
                 boss=19, gauge=(1, 0), chu=(2, 0)),
    151697: both(0x5fa1ffb7, "观察阵法和气槽", hp=(36, 74), chapter=6, gauge=(0, 0)),
    151761: both(0xc34cc213, "六格盘左上许褚，关盘后用令", hp=(36, 74), chapter=6, selected1="0x0232",
                 gauge=(0, 0), chu=(2, 0), boss=19),
    151800: both(0x1b95bc6c, "许褚已出场，先确认不是孔明", hp=(36, 74), chapter=6, form1="许褚",
                 chu=(1, 0)),
    151850: both(0x1fc294b2, "朝下微调脚线", hp=(36, 74), chapter=6, pos1=(183, 185), form1="许褚",
                 boss=19),
    151948: both(0xb52c4118, "孟优在阵里浮空，许褚脚线对齐，输入下上跳", hp=(36, 74), chapter=6,
                 pos1=(186, 189), pos2=(316, 141), form1="许褚", chu=(1, 0), gauge=(0, 0), boss=19),
    151970: both(0x7b8e9b3a, "许褚向右起跳，血赵云向左防", hp=(36, 74), chapter=6, pos1=(207, 193),
                 pos2=(295, 141), form1="许褚"),
    151978: both(0x3ed4798d, "双脚离地，追向阵中目标", hp=(36, 74), chapter=6, form1="许褚", boss=19),
    151990: both(0x292dc7c6, "追到目标上方，尚未扣完", hp=(36, 74), chapter=6, boss=19),
    152008: both(0x5a5b01c2, "先看最后十九点", hp=(36, 74), chapter=6, boss=19),
    152009: both(0x64ed7bcd, "空中接到，血条开始下降", hp=(36, 74), chapter=6, boss=18),
    152038: both(0x98fb2e2c, "观察血条结算", hp=(36, 74), chapter=6, boss=0),
    152086: both(0xd2f07449, "孟优血条清空，两席仍为三十六和七十四", hp=(36, 74), chapter=6, boss=0,
                 chu=(1, 0)),
    152123: both(0x3552f792, "双锤展开，许褚双腿分开坐地", hp=(36, 74), chapter=6, form1="许褚"),
    152229: both(0xbd44ddf7, "等落地，按道具键退场", hp=(36, 74), chapter=6, form1="许褚", chu=(1, 0),
                 used=(6, 4)),
    152316: both(0xd05de513, "白牌还在，血赵云四格盘向左选徐晃", hp=(36, 74), chapter=6, used=(6, 4),
                 refill=1, spent2=((3, "0x0231"),), caoren=(0, 2)),
    152348: both(0x07f30e16, "第一枚已离包，核对新选中的是曹仁", hp=(36, 74), chapter=6, used=(6, 3),
                 selected2="0x023A"),
    152384: both(0xf85d097e, "第二次按跳和选物键前核实数量", hp=(36, 74), chapter=6, caoren=(0, 2)),
    152422: both(0x8a1c93ce, "孔明收到灰徐晃，继续收曹仁", hp=(36, 74), chapter=6,
                 spent1=((1, "0x0230"), (7, "0x0231")), used=(7, 2)),
    152452: both(0x757c84f8, "两枚已收到，八格满，白牌留地上", hp=(36, 74), chapter=6, caoren=(2, 0),
                 spent1=((1, "0x0230"), (7, "0x0231")), used=(8, 2), refill=1),
    152548: both(0x9f2a9c2f, "孔明吃补品，血赵云拿分", hp=(74, 74), chapter=6, score=(176369400, 39536900),
                 refill=1),
    152628: both(0xce90dc11, "第一按只收了七星灯，别走", hp=(74, 74), chapter=6, lamp=(2, 0), lotus=(0, 1),
                 refill=1, used=(8, 3)),
    152644: both(0xb26f688d, "七将都在孔明手上，白牌还在", hp=(74, 74), chapter=6, lamp=(2, 0), dun=(0, 0),
                 he=(1, 0), niu=(2, 0), cheng=(2, 0), xu=(0, 0), chu=(1, 0), caoren=(2, 0),
                 spent1=((1, "0x0230"), (7, "0x0231")), refill=1),
    152645: both(0xd96b5d47, "拾取者的七将都加一次，灯的数量不变", hp=(74, 74), chapter=6, lamp=(2, 0),
                 dun=(1, 0), he=(2, 0), niu=(3, 0), cheng=(3, 0), xu=(1, 0), chu=(2, 0), caoren=(3, 0),
                 spent1=(), refill=0),
    152666: both(0xb0474edd, "脚下出现七次，准备拿甲", hp=(74, 74), chapter=6, armor=("0x026B", "0x0277")),
    152730: both(0xaedd4a99, "孔明穿蛮王藤甲，明光铠落地", hp=(74, 74), chapter=6, armor=("0x026F", "0x0277")),
    152812: both(0x141dd440, "徐晃已扔，选中的曹仁有三次", hp=(74, 74), chapter=6, selected1="0x023A",
                 xu=(0, 0), caoren=(3, 0)),
    152844: both(0xd23af552, "徐晃归还，等曹仁", hp=(74, 74), chapter=6, xu=(0, 1), caoren=(0, 0),
                 used=(6, 4)),
    152880: both(0x26c65d96, "曹仁也已归还", hp=(74, 74), chapter=6, xu=(0, 1), caoren=(0, 3)),
    152915: both(0x3c4941a8, "孔明回收金珠，血赵云准备接甲", hp=(74, 74), chapter=6, gold=(1, 0),
                 used=(7, 5)),
    152985: both(0x176315da, "明光铠给血赵云，反刃甲落地", hp=(74, 74), chapter=6,
                 armor=("0x026F", "0x026B"), lamp=(2, 0), gold=(1, 0), lotus=(0, 1), xu=(0, 1),
                 caoren=(0, 3), timer=4),
    153120: both(0x0f664c94, "双人来到桥边，七种令合计十五次", hp=(74, 74), chapter=6,
                 armor=("0x026F", "0x026B"), lamp=(2, 0), dun=(1, 0), he=(2, 0), niu=(3, 0), cheng=(3, 0),
                 xu=(0, 1), chu=(2, 0), caoren=(0, 3), score=(176369400, 39536900), team_score=215906300,
                 used=(7, 5), timer=3),
}
CUES = (
    (START, "山寨"),
    (144946, "骑象"),
    (146617, "双将"),
    (150592, "蓝书"),
    (151641, "八阵图"),
    (151948, "泰山压顶"),
    (152086, "血条清空"),
    (152316, "借令"),
    (152645, "补七将"),
    (152985, "接甲"),
    (END, "桥头"),
)
GUIDE = (
    (144946, "攒气，守住两次许褚"),
    (145202, "落雷术清杂兵"),
    (146617, "夏侯惇配徐晃"),
    (150592, "保留一格气，先腾出两格"),
    (151641, "离象后看落点，孔明上、下跳"),
    (151761, "找许褚后按道具键"),
    (151948, "许褚下移，与目标脚线重合再下上跳"),
    (152086, "观察阵中的目标是否仍能受击"),
    (152316, "血赵云交出灰徐晃和两次曹仁"),
    (152645, "孔明先拿灯，再点一次攻击取白牌"),
    (152880, "还徐晃和曹仁"),
    (152985, "血赵云接明光铠"),
    (END, "两人到桥上决定路线"),
)
TRIALS = {
    151641: {
        "bare": ([
            (4, 4, 4), (4, 8, 4), (53, 0, 4), (10, 0, 272), (4, 256, 272),
            (16, 0, 272), (11, 20, 272), (4, 0, 272), (1, 256, 272), (3, 256, 0),
            (10, 0, 0), (4, 512, 4), (46, 0, 4), (41, 8, 4), (39, 0, 4),
            (57, 0, 0), (4, 8, 272), (4, 132, 272), (52, 0, 272), (78, 0, 0),
        ], "只取消上、下加跳里的跳", {
            151761: both(0x6fd23ee5, "仍有一格气，许褚选中", hp=(36, 74), chapter=6, gauge=(1, 0),
                         selected1="0x0232"),
            151850: both(0x86190f85, "许褚已在场", hp=(27, 74), chapter=6, form1="许褚"),
            151948: both(0x2c829a88, "孟优没有被托在原处", hp=(27, 70), chapter=6, boss=19,
                         pos1=(345, 165)),
            152086: both(0x89b6d1d3, "两人受伤，孟优仍有十九", hp=(27, 58), chapter=6, boss=19),
        }),
    },
    151761: {
        "high": ([
            (4, 512, 4), (46, 0, 4), (41, 4, 4), (39, 0, 4), (57, 0, 0),
            (4, 8, 272), (4, 132, 272), (52, 0, 272), (78, 0, 0),
        ], "许褚向上走，改动脚线", {
            151850: both(0x6345978f, "许褚靠上", hp=(36, 74), chapter=6, pos1=(183, 141), form1="许褚"),
            151948: both(0x5b093373, "错开目标四十八像素", hp=(36, 74), chapter=6, pos1=(186, 141),
                         boss=19),
            152009: both(0x39fe6f30, "同一时刻仍未扣血", hp=(36, 74), chapter=6, pos1=(301, 145), boss=19),
            152086: both(0x41a399ff, "双锤落空", hp=(36, 74), chapter=6, boss=19),
        }),
    },
    151948: {
        "no_b": ([
            (4, 8, 272), (4, 4, 272), (52, 0, 272), (78, 0, 0),
        ], "保留下上方向，只删最后四帧跳键", {
            151980: both(0x9d946a4a, "许褚没打出双锤", hp=(36, 74), chapter=6, form1="许褚"),
            152009: both(0x09675918, "孟优血量不动", hp=(36, 74), chapter=6, boss=19),
            152086: both(0x2686502f, "孟优仍剩十九", hp=(36, 74), chapter=6, boss=19, chu=(1, 0)),
        }),
        "reverse": ([
            (4, 4, 272), (4, 136, 272), (52, 0, 272), (78, 0, 0),
        ], "只把许褚下上加跳改成上、下加跳", {
            151978: both(0xb73f1e1c, "许褚仍在原地，没有起跳", hp=(36, 74), chapter=6, form1="许褚",
                         pos1=(186, 188), boss=19),
            152008: both(0xa7093c48, "目标仍在阵中，许褚没有坐压", hp=(36, 74), chapter=6, boss=19),
            152009: both(0x09675918, "正向已命中，这里仍剩十九", hp=(36, 74), chapter=6, boss=19),
            152086: both(0x2686502f, "孟优落地时仍剩十九", hp=(36, 74), chapter=6, boss=19, chu=(1, 0)),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 140935 or seven.CHECKS[START].crc != 0x5d7e083:
        raise ValueError("需要北彝陵收许褚、华容道补七将")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, seven.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = seven.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class AxuViewer(seven.SevenViewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "含前段和四组八阵图接许褚的对照")


def main(argv=None):
    try:
        args = _args(argv)
        cues = (seven.golden.north.recruit.corner.CUES[:-1] + seven.golden.north.recruit.CUES[:-1]
                + seven.golden.north.CUES[:-1] + seven.golden.CUES[:-1]
                + seven.CUES[:-1] + CUES)
        wei._run_lesson(args, "山寨 · 八阵图接泰山压顶", END, cues, AxuViewer,
                        play, args.compare, "同线、错线、方向颠倒和少按一个键")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
