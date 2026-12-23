"""大陆 M204，巫羽路线打曹操，程昱接张郃，补六将后入第六章。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, cheng
else:
    import continuation, cheng

nj, wei, zh = cheng.nj, cheng.wei, cheng.zh
START, END = cheng.END, 132984
LOG = Path(__file__).with_name("cao.json")


def both(crc, text, *, chapter=5, **fields):
    return nj.mark(crc, text, chapter=chapter, lives=(3, 2), **fields)

CHECKS = {
    122743: both(0x16d0acfe, "确认道具是程昱令，再按道具键", hp=(102, 104), cheng=(1, 0),
                 selected1="0x022E", spent2=((1, "0x023A"),)),
    122780: both(0xd4b0777b, "程昱入场，血赵云刚挡完就下移", hp=(102, 104), form1="程昱", cheng=(0, 0),
                 spent1=((7, "0x022E"),), pos2=(413, 142)),
    122830: both(0xaab17f17, "避开斩击", hp=(102, 104), pos2=(404, 180)),
    122869: both(0xde0fd82e, "血赵云已脱离剑路", hp=(102, 104), pos2=(397, 180), second_hp=1056),
    123111: both(0xb548e541, "攻击时查曹操上方血条", hp=(102, 104), second_hp=1038),
    123353: both(0xa7ef9555, "准备退场，血赵云先往下走", hp=(102, 104), second_hp=979, pos1=(None, None),
                 pos2=(29, 134)),
    123493: both(0xa6dad6d3, "孔明已回来，保住两席血条", hp=(102, 104), pos1=(36, 190), pos2=(27, 220),
                 form1=None),
    123526: both(0x385a5773, "选右下张郃，留意还有两次", hp=(102, 104), he=(2, 0), panel_sel1=3),
    123542: both(0x10341308, "关盘，看道具数量", hp=(102, 104), he=(2, 0), selected1="0x0233"),
    123697: both(0xe0f5a336, "张郃入场还剩一次，先别再按道具键", hp=(102, 104), he=(1, 0), form1="张郃",
                 ready_zhang=False),
    124189: both(0xa43565e7, "对准曹操放火", hp=(102, 104), second_hp=900, hits=()),
    125673: both(0xd1d6adb9, "第一轮收尾", hp=(102, 104), second_hp=731, he=(1, 0)),
    125933: both(0xb3e51a6e, "再用张郃", hp=(102, 104), he=(1, 0), second_hp=683),
    126080: both(0xd7911ecb, "令已灰，人在场上", hp=(102, 104), form1="张郃", he=(0, 0),
                 spent1=((4, "0x0233"), (7, "0x022E")), second_hp=652),
    126564: both(0x4da0b174, "本来就在打，读两个连击数", hp=(102, 104), form1="张郃", hits=(2, 3),
                 score=(154882600, 20440000), second_hp=480),
    126618: both(0x2c944d84, "张郃下前跳，血赵云下上攻击", hp=(102, 104), hits=(4, 5), second_hp=457),
    126685: both(0xd8f17e1d, "两人接到十一连，等血条结算", hp=(102, 104), hits=(11,), second_hp=390,
                 score=(154960600, 20499200)),
    126995: both(0xb60df565, "血赵云退开，让开剑路", hp=(102, 104), second_hp=290),
    127119: both(0x2d917610, "收将，选上方烟雾弹", hp=(102, 104), smoke=(3, 0),
                 spent1=((4, "0x0233"), (7, "0x022E"))),
    127196: both(0x077e07d0, "第一颗已经扣除", hp=(102, 104), smoke=(2, 0)),
    127309: both(0x7ed9d636, "落剑，先纵向分散", hp=(102, 104), pos1=(158, 133), pos2=(None, None),
                 second_hp=268),
    127404: both(0xf1c50d60, "转为一起向右跑", hp=(102, 104), pos1=(286, 210), pos2=(178, 139)),
    127461: both(0x9ca312e5, "避开后交换上下方向", hp=(102, 104), pos1=(414, 210), pos2=(377, 139),
                 second_hp=268),
    127612: both(0x45066f45, "准备换戟，确认仍有真·方天画戟", hp=(102, 104), pear=(0, 0), halberd=(0, 1)),
    127708: both(0xe93593b5, "烟雾弹耗尽，孔明腾出一格", hp=(102, 104), smoke=(0, 0), used=(6, 5),
                 pear=(0, 1), halberd=(0, 0)),
    128106: both(0x799bfcde, "剩余血条", hp=(102, 104), second_hp=190),
    129397: both(0x717a4f34, "减少空挥，别踩落剑", hp=(102, 104), second_hp=67),
    129992: both(0x0a4f944a, "曹操最后一格", hp=(102, 104), second_hp=1),
    129993: both(0xfdca5efd, "曹操血条归零", hp=(102, 104), second_hp=0),
    130086: both(0xdd3c4671, "两人都没掉血，看背包能否借令", hp=(102, 104),
                 spent1=((3, "0x0233"), (6, "0x022E")), spent2=((1, "0x023A"),), used=(6, 5),
                 score=(155020600, 20514400)),
    130233: both(0xecdb96cb, "五格朝左选徐晃，跳和选物同按", hp=(102, 104), xu=(0, 1), panel_sel2=4),
    130362: both(0xb5286725, "孔明接到有一次的徐晃", hp=(102, 104), xu=(1, 0), used=(7, 4)),
    130383: both(0xe25881f2, "四格上选零次曹仁，核实选中方向", hp=(102, 104), spent2=((1, "0x023A"),),
                 panel_sel2=8),
    130426: both(0x0431f031, "孔明接到曹仁，八格已满", hp=(102, 104), used=(8, 3),
                 spent1=((3, "0x0233"), (6, "0x022E"), (8, "0x023A")), spent2=()),
    130816: both(0x51a1d980, "地上白牌，先把宝物留给血赵云", hp=(102, 104), refill=0),
    130944: both(0x35a08d36, "收战利品前记分", hp=(102, 104), score=(155020600, 20514400)),
    131004: both(0x01392b3f, "第一次按攻击后白牌还在，别提前走", hp=(102, 104), refill=1),
    131021: both(0xc2ced91e, "孔明拿牌前，核对六将余量", hp=(102, 104), dun=(2, 0), he=(0, 0), niu=(2, 0),
                 cheng=(0, 0), xu=(1, 0), caoren=(0, 0),
                 spent1=((3, "0x0233"), (6, "0x022E"), (8, "0x023A")), refill=1),
    131022: both(0x70d09e38, "白牌消失，六位将各加一次", hp=(102, 104), dun=(3, 0), he=(1, 0), niu=(3, 0),
                 cheng=(1, 0), xu=(2, 0), caoren=(1, 0), spent1=(), refill=0),
    131059: both(0x5a936bdd, "准备还令，血赵云已捡三件加分物", hp=(102, 104), score=(155020600, 20864400),
                 used=(8, 3), lamp=(1, 0), fan=(1, 0)),
    131109: both(0x1f8b5e06, "八格左选徐晃", hp=(102, 104), xu=(0, 0)),
    131188: both(0xd0757c22, "徐晃交回血赵云，仍有两次", hp=(102, 104), xu=(0, 2), used=(7, 4)),
    131220: both(0x2c5bfbbd, "地上连环火甲车，先还完曹仁", hp=(102, 104), ground_box=1),
    131233: both(0x473d98fc, "曹仁已归还，孔明有空格，原地点攻击", hp=(102, 104), xu=(0, 2), caoren=(0, 1),
                 used=(6, 5), ground_box=1),
    131251: both(0xaa2e3537, "连环火甲车入第七格", hp=(102, 104), box=(1, 0), ground_box=0, used=(7, 5)),
    131292: both(0x67036496, "左移取金珠", hp=(102, 104), gold=(1, 0), box=(1, 0), used=(8, 5)),
    131322: both(0x4ab694d8, "过关前检查剩余次数", hp=(102, 104), used=(8, 5), score=(155020600, 20864400),
                 dun=(3, 0), he=(1, 0), niu=(3, 0), cheng=(1, 0), xu=(0, 2), caoren=(0, 1), box=(1, 0),
                 gold=(1, 0)),
    131767: both(0x7240d0b6, "奖励在跳字，尚未计入个人分", score=(155020600, 20864400),
                 team_score=175885000),
    132270: both(0x6fb4aba9, "继续等结算", score=(155020600, 20864400), team_score=175885000),
    132379: both(0x0beb789b, "奖励已计入两席", score=(174173900, 39178500), team_score=213352400),
    132722: both(0xc7de4565, "皇冠画面，确认队分", team_score=213352400),
    132984: both(0xae5b12ba, "第六章入场，核对命数、六令和战利品", chapter=6, timer=99,
                 team_score=213352400, dun=(3, 0), he=(1, 0), niu=(3, 0), cheng=(1, 0), xu=(0, 2),
                 caoren=(0, 1), box=(1, 0), gold=(1, 0)),
}
CUES = (
    (START, "程昱入场"),
    (123353, "退场"),
    (123542, "张郃"),
    (126564, "双打十一连"),
    (127309, "躲剑"),
    (129993, "归零"),
    (130086, "借两令"),
    (131021, "补六令"),
    (131233, "蓝书"),
    (132379, "分数入账"),
    (END, "第六章"),
)
GUIDE = (
    (122869, "血赵云先左防再下移，孔明关盘后召程昱"),
    (123493, "退场，两人向下让开"),
    (123697, "孔明右下选张郃"),
    (126564, "看准同线，张郃下前跳，血赵云下上攻击"),
    (126685, "对照只留一席按键时的血量和得分"),
    (127309, "退场，烟雾弹腾格"),
    (127461, "先上下分开，再一起往右跑"),
    (129993, "血赵云换戟，等血条归零"),
    (130426, "血赵云借出一次徐晃、零次曹仁"),
    (131022, "确认补六令，血赵云扫加分物"),
    (131233, "先还徐晃再还曹仁"),
    (131322, "仍在蓝书位置时补按攻击，再去捡金珠"),
    (END, "结算入账，核对两席分数和命数"),
)
TRIALS = {
    122739: {
        "hold": ([
            (4, 256, 272), (4, 512, 272), (43, 0, 272), (6, 4, 272), (25, 4, 0),
            (4, 8, 0), (4, 24, 0), (4, 144, 0), (36, 0, 0),
        ], "挡太久", {
            122780: both(0x06428a56, "比较血赵云脚线", hp=(102, 104), pos2=(392, 142), form1="程昱"),
            122869: both(0x76b791df, "检查血赵云损血", hp=(102, 90), pos2=(401, 140), second_hp=1056),
        }),
        "early": ([
            (4, 256, 8), (4, 512, 8), (43, 0, 8), (15, 4, 8), (16, 4, 0),
            (4, 8, 0), (4, 24, 0), (4, 144, 0), (36, 0, 0),
        ], "开场直接下走", {
            122780: both(0xb7b7eeee, "比较血赵云脚线", hp=(102, 88), pos2=(None, None), form1="程昱"),
            122869: both(0x1da435b6, "检查血赵云损血", hp=(102, 88), pos2=(421, 152), second_hp=1056),
        }),
    },
    123353: {
        "wait": ([
            (4, 0, 8), (96, 8, 8), (12, 0, 8), (28, 0, 0),
        ], "只取消退场，等四帧后下移", {
            123493: both(0xd8834669, "等到同一时刻，再查两人血量", hp=(102, 104), form1="程昱",
                         pos1=(5, 220), pos2=(27, 220)),
        }),
        "stay": ([
            (96, 8, 8), (16, 0, 8), (28, 0, 0),
        ], "不退场直接下移", {
            123493: both(0x443846ab, "等到同一时刻，再查两人血量", hp=(91, 104), form1="程昱",
                         pos1=(5, 211), pos2=(27, 220)),
        }),
        "still": ([
            (4, 512, 0), (136, 0, 0),
        ], "孔明退场，其后都不走", {
            123493: both(0x9f77166f, "等到同一时刻，再查两人血量", hp=(102, 81), form1=None,
                         pos1=(36, 137), pos2=(183, 134)),
        }),
    },
    126564: {
        "one": ([
            (4, 8, 0), (4, 40, 0), (4, 160, 0), (32, 0, 0), (4, 8, 0),
            (4, 40, 0), (4, 160, 0), (25, 0, 0), (4, 8, 0), (4, 40, 0),
            (4, 160, 0), (28, 0, 0),
        ], "仅保留张郃输入", {
            126618: both(0xc2a4fea0, "比较连击", hits=(4,), second_hp=457),
            126685: both(0x8def373d, "比较得分和剩余血条", score=(154886200, 20440000), hits=(),
                         second_hp=451),
        }),
        "two": ([
            (5, 0, 4), (6, 0, 32), (4, 0, 8), (4, 0, 68), (17, 0, 0),
            (4, 0, 72), (12, 0, 0), (4, 0, 64), (14, 0, 0), (4, 0, 8),
            (4, 0, 68), (43, 0, 0),
        ], "仅保留血赵云输入", {
            126618: both(0x11d1de97, "比较连击", hp=(102, 104), hits=(4,), second_hp=459),
            126685: both(0xbfda6563, "比较得分和剩余血条", hp=(102, 104), score=(154882600, 20458400),
                         hits=(5,), second_hp=441),
        }),
    },
    127309: {
        "run": ([
            (4, 8, 32), (4, 8, 0), (87, 8, 32), (30, 8, 4), (21, 16, 4),
            (6, 0, 0),
        ], "提前横跑", {
            127461: both(0x1d0abd2b, "核实两人都中了落剑", hp=(92, 94), pos1=(None, None), pos2=(446, 218),
                         second_hp=268),
        }),
        "stop": ([
            (152, 0, 0),
        ], "原地不动", {
            127461: both(0xbd7e16b5, "核实两人都中了落剑", hp=(92, 94), pos1=(90, 133), pos2=(None, None),
                         second_hp=268),
        }),
    },
    130086: {
        "split": ([
            (105, 4, 4), (42, 0, 0), (8, 8, 0), (51, 0, 0), (4, 64, 0),
            (27, 0, 0), (4, 64, 0), (18, 0, 0), (4, 64, 0), (28, 0, 0),
            (4, 64, 0), (27, 0, 0), (4, 64, 0), (49, 0, 0), (4, 64, 0),
            (33, 0, 0), (4, 64, 0), (33, 0, 0), (4, 64, 0), (33, 0, 0),
            (4, 64, 0), (33, 0, 0), (4, 64, 0), (33, 0, 0), (4, 64, 0),
            (33, 0, 0), (4, 64, 0), (33, 0, 0), (4, 64, 0), (92, 0, 0),
            (16, 8, 8), (14, 8, 32), (7, 32, 32), (8, 32, 0), (83, 0, 0),
            (4, 64, 64), (25, 0, 0), (4, 0, 64), (27, 0, 0), (4, 64, 8),
            (15, 0, 8), (10, 0, 16), (4, 0, 64), (22, 0, 0),
        ], "取消血赵云交接，孔明拿牌", {
            130461: both(0x50c286d1, "血赵云仍有灰曹仁和一次徐晃", hp=(102, 104), spent2=((1, "0x023A"),),
                         xu=(0, 1), used=(6, 5)),
            131021: both(0xe763b6cd, "拿牌前确认战利品和六将", hp=(102, 104), refill=1, dun=(2, 0),
                         he=(0, 0), niu=(2, 0), cheng=(0, 0), xu=(0, 1), caoren=(0, 0)),
            131022: both(0xbd1e1580, "只补四将，右席两令没有补", hp=(102, 104), refill=0, dun=(3, 0),
                         he=(1, 0), niu=(3, 0), cheng=(1, 0), xu=(0, 1), caoren=(0, 0),
                         spent2=((1, "0x023A"),)),
            131059: both(0xc739dc15, "对照分数与蓝书", hp=(102, 104), score=(155020600, 20864400),
                         box=(1, 0), used=(7, 5)),
        }),
    },
    131233: {
        "skip": ([
            (24, 0, 0), (14, 16, 0), (4, 16, 64), (4, 64, 0), (23, 0, 0),
            (4, 0, 64), (16, 0, 0),
        ], "不补这一下拾取", {
            131270: both(0x7a39f6ad, "没拿到蓝书", hp=(102, 104), box=(0, 0), used=(6, 5)),
            131322: both(0x58b55c7f, "仍可捡金珠，其余不变", hp=(102, 104), gold=(1, 0), box=(0, 0),
                         used=(7, 5), score=(155020600, 20864400)),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 122739 or cheng.CHECKS[START].crc != 0x6d15a221:
        raise ValueError("需要江陵道救程昱、取巫羽并选程昱令")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, cheng.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = cheng.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class CaoViewer(cheng.ChengViewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "含前段和十一组曹操战对照")


def main(argv=None):
    try:
        args = _args(argv)
        cues = (cheng.cart.rescue.recruit.corner.CUES[:-1] + cheng.cart.rescue.recruit.CUES[:-1]
                + cheng.cart.rescue.CUES[:-1] + cheng.cart.CUES[:-1] + cheng.CUES[:-1] + CUES)
        wei._run_lesson(args, "华容道 · 双将过曹操", END, cues, CaoViewer,
                        play, args.compare, "双人避剑，借还两令")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
