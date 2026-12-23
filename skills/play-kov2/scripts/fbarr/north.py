"""大陆 M204 北彝陵高分双打。徐晃收尾、近身劝降、借令后同补六将。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, recruit
else:
    import continuation, recruit

nj, wei, zh = recruit.nj, recruit.wei, recruit.zh
START, END = recruit.END, 114826
LOG = Path(__file__).with_name("north.json")
both = recruit.both

CHECKS = {
    101003: both(0x55878b0c, "两人投北彝陵，核实徐晃和曹仁在右席", hp=(68, 79), spent2=((1, "0x023A"),),
                 xu=(0, 1)),
    101410: both(0xaf187745, "先打两虎，留徐晃开路", hp=(68, 79), weapon1="0x024C", weapon2="0x0243"),
    102567: both(0x084b6e26, "血赵云蓄到一格", hp=(68, 79), gauge=(0, 1)),
    103451: both(0x41d2819a, "贴上沿打投石车", hp=(68, 79), pos1=(305, 112), pos2=(295, 96)),
    103657: both(0x41f7ca3c, "两人脚底都到上沿", hp=(68, 79), pos1=(289, 80), pos2=(277, 80)),
    103819: both(0xd4c68272, "孔明上前捡饭团", hp=(68, 79), pos1=(401, 90)),
    103941: both(0xddb3b1ec, "孔明补十六，血赵云没掉血", hp=(84, 79), score=(154455900, 20097100)),
    104069: both(0x09d8d785, "再补一枚烟雾弹", hp=(84, 79), smoke=(6, 0), xu=(0, 1)),
    104860: both(0x5d33d23c, "徐晃提示有埋伏，别按道具键", hp=(84, 79), prompt="dialogue", xu=(0, 1)),
    105134: both(0xca2425ad, "石头已开，血赵云仍有一次徐晃", hp=(84, 79), xu=(0, 1)),
    105188: both(0x58216041, "两人先左上，再右上找洞", hp=(84, 79), pos1=(263, 92), pos2=(271, 94)),
    105472: both(0x73574e84, "确认进洞后下移", hp=(84, 79), xu=(0, 1), spent2=((1, "0x023A"),)),
    105800: both(0x9dead0cf, "听完许褚对白", hp=(84, 79), prompt="dialogue", xu=(0, 1)),
    106261: both(0x65d238ba, "许褚三层血，孔明开始掷烟雾弹", hp=(84, 79), boss=1024, boss_name="许褚",
                 smoke=(6, 0)),
    106423: both(0x3a7eb977, "血赵云对准许褚放子龙朱雀", hp=(84, 79), gauge=(0, 1), pos1=(288, 132),
                 pos2=(251, 109)),
    106879: both(0x05f40d52, "看连击和余血", hp=(84, 79), hits=(5,), boss=857),
    108327: both(0xfe95a0e2, "烟雾弹用尽，徐晃保留到最后", hp=(84, 79), smoke=(0, 0), xu=(0, 1), boss=635),
    109049: both(0xf1f1c747, "孔明八阵图控住，血赵云别急着叫将", hp=(84, 79), gauge=(1, 0), boss=539,
                 xu=(0, 1)),
    109235: both(0x899230d5, "左侧对轴再进攻", hp=(84, 79), pos1=(179, 152), pos2=(288, 148), boss=539),
    109466: both(0x9bf0398f, "血赵云改选民兵册", hp=(84, 79), boss=383, militia=(0, 1)),
    109535: both(0xeb81dfbd, "从徐晃切到民兵册", hp=(84, 79), militia=(0, 1), xu=(0, 1)),
    109662: both(0x05a8484a, "民兵已出，孔明准备扔铁莲花", hp=(84, 79), boss=333, militia=(0, 0),
                 lotus=(1, 0)),
    109830: both(0xe9df2d48, "先放下攻击，检查徐晃余次", hp=(84, 79), boss=245, hits=(9,), xu=(0, 1)),
    110206: both(0xce4a1c69, "躲锤时先退到下沿", hp=(84, 79), pos1=(420, 149), pos2=(313, 169)),
    111291: both(0x9dd5b054, "再向上拉开距离", hp=(84, 79), pos1=(299, 220), pos2=(321, 220)),
    112308: both(0x6ce397b3, "看许褚只剩五十五，准备停手", hp=(84, 79), boss=55, xu=(0, 1)),
    112552: both(0x06ce0e29, "空出尾刀，血赵云叫徐晃", hp=(84, 79), boss=29, xu=(0, 1)),
    112594: both(0x7df60798, "孔明只移动，徐晃接管", hp=(84, 79), form2="徐晃", xu=(0, 0),
                 spent2=((1, "0x023A"), (5, "0x0231"))),
    112733: both(0x72f5c662, "徐晃已打到十一，别让孔明抢尾刀", hp=(84, 79), boss=11, form2="徐晃"),
    112784: both(0x0fa1169f, "确认目标在右边再下上攻击", hp=(84, 79), boss=11, form2="徐晃"),
    112818: both(0x2462ac18, "最后一格还在", hp=(84, 79), boss=1, form2="徐晃"),
    112819: both(0x3b542188, "许褚归零，等白光消失", hp=(84, 79), boss=0, form2="徐晃"),
    113005: both(0x6667d501, "血赵云换回本人，冲到许褚的落点", hp=(84, 79), form2="徐晃"),
    113141: both(0xbba2ea0d, "血赵云近，孔明远，在这里比较谁去蹲", hp=(84, 79), pos1=(419, 166),
                 pos2=(247, 223), form2=None),
    113147: both(0x05dbd5e8, "血赵云先按下六帧，接下加跳", hp=(84, 79), pos2=(267, 223)),
    113186: both(0xf5989887, "出现对白", hp=(84, 79), prompt="dialogue"),
    113225: both(0x15e721f1, "血赵云本人开口", hp=(84, 79), prompt="dialogue"),
    113617: both(0x36ece6f6, "许褚答应归降", hp=(84, 79), prompt="dialogue"),
    113785: both(0xfebdb238, "令、军令状和两枚铁莲花同屏", hp=(84, 79), ground_chu=1, refill=1,
                 ground_lotus=1),
    113848: both(0xbc583298, "孔明先瞄准右边的许褚令", hp=(84, 79), pos1=(275, 200), ground_chu=1,
                 refill=1),
    113899: both(0x0281af0c, "许褚进盘，白牌留地上", hp=(84, 79), chu=(1, 0), refill=1, used=(5, 5)),
    113959: both(0x821a8c41, "孔明先不捡牌，统计双方用尽的令", hp=(84, 79), chu=(1, 0),
                 spent1=((1, "0x0230"), (3, "0x0233"), (4, "0x0234")),
                 spent2=((1, "0x023A"), (5, "0x0231")), used=(5, 5), refill=1),
    114059: both(0x3e821429, "血赵云五格盘左上徐晃，开盘直接跳加选物", hp=(84, 79), panel_sel2=7,
                 spent2=((1, "0x023A"), (5, "0x0231"))),
    114135: both(0x6bb0d07d, "灰徐晃落地，孔明靠近按攻击", hp=(84, 79), spent_xu=1, used=(5, 4)),
    114173: both(0x6a8820f8, "血赵云四格盘正上曹仁，借给孔明", hp=(84, 79), panel_sel2=8,
                 spent1=((1, "0x0230"), (3, "0x0233"), (4, "0x0234"), (6, "0x0231")),
                 spent2=((1, "0x023A"),)),
    114247: both(0xd5de0a33, "曹仁落地，等血赵云让开", hp=(84, 79), ground_caoren=1, used=(6, 3)),
    114283: both(0xdd0cc76d, "孔明七格，六枚令和一盏灯", hp=(84, 79), used=(7, 3), lamp=(1, 0),
                 spent1=((1, "0x0230"), (3, "0x0233"), (4, "0x0234"), (6, "0x0231"), (7, "0x023A")),
                 chu=(1, 0)),
    114336: both(0x88665b22, "血赵云让开，孔明对齐白牌", hp=(84, 79), pos1=(242, 207), refill=1),
    114374: both(0x990d3819, "一张补六令，许褚两次，其余各一次", hp=(84, 79), chu=(2, 0), xu=(1, 0),
                 caoren=(1, 0), niu=(1, 0), he=(1, 0), dun=(1, 0), lamp=(1, 0), refill=0),
    114396: both(0x830b4317, "再核实孔明七格盘", hp=(84, 79), panel_sel1=1, used=(7, 3)),
    114420: both(0x89084a63, "余八秒，准备还令", hp=(84, 79), timer=8),
    114462: both(0xe7a878de, "左选徐晃，直接跳加选物", hp=(84, 79), panel_sel1=4, xu=(1, 0)),
    114553: both(0x1034f176, "血赵云第一次捡到了铁莲花，徐晃还在地上", hp=(84, 79), lotus=(0, 1),
                 ground_xu=1, panel_sel1=2),
    114624: both(0x7f76e2ed, "两令都在地上，先后各捡一次", hp=(84, 79), ground_xu=1, ground_caoren=1),
    114662: both(0xbcd15bfe, "血赵云接回徐晃", hp=(84, 79), xu=(0, 1), ground_caoren=1),
    114704: both(0x0f613149, "血赵云又接回曹仁", hp=(84, 79), xu=(0, 1), caoren=(0, 1)),
    114744: both(0xf5e81b58, "六格盘正下曹仁", hp=(84, 79), panel_sel2=2, caoren=(0, 1)),
    114760: both(0x0eeb2194, "左上徐晃", hp=(84, 79), panel_sel2=7, xu=(0, 1)),
    114798: both(0xe3486676, "孔明左上许褚两次", hp=(84, 79), panel_sel1=7, chu=(2, 0)),
    114826: both(0x6a782f1b, "两人收盘，血赵云留徐晃和曹仁，孔明留四将", hp=(84, 79), xu=(0, 1),
                 caoren=(0, 1), chu=(2, 0), niu=(1, 0), he=(1, 0), dun=(1, 0), used=(5, 6), lamp=(1, 0),
                 timer=4, score=(154563100, 20527200)),
}
CUES = (
    (START, "选北彝陵"),
    (103451, "投石车"),
    (104860, "开石"),
    (105800, "许褚"),
    (112552, "换徐晃"),
    (113141, "贴近劝降"),
    (113959, "借两枚令"),
    (114336, "一张补六"),
    (114420, "还两枚令"),
    (END, "出口"),
)
GUIDE = (
    (103451, "投 A，贴上沿打投石车"),
    (105188, "饭团给孔明，徐晃开石，不消耗令"),
    (106423, "进洞后先烟雾弹，再用子龙朱雀"),
    (109830, "八阵图后用民兵册与铁莲花"),
    (112552, "余血少时孔明停手，血赵云换徐晃"),
    (113005, "徐晃本人打出最后一击"),
    (113617, "换回本人，任一人靠近许褚落点蹲"),
    (114283, "先捡许褚令，等血赵云借来徐晃和曹仁"),
    (114420, "六令集中后再拿白牌"),
    (END, "两人各查一次盘，确认归还数量"),
)
TRIALS = {
    112733: {
        "kong_last": ([
            (70, 40, 4), (4, 96, 4), (11, 0, 4), (4, 64, 4), (12, 0, 4),
            (1, 0, 0), (4, 8, 0), (4, 40, 0), (4, 96, 0), (29, 0, 0),
            (4, 8, 0), (4, 24, 0), (4, 80, 0), (201, 0, 0), (4, 16, 512),
            (4, 0, 0), (30, 16, 0), (7, 0, 0), (6, 8, 0), (78, 136, 0),
            (140, 0, 0),
        ], "徐晃仍在，孔明抢尾刀", {
            112903: both(0x7c1dd0a9, "血条清空，徐晃还在场", hp=(84, 79), boss=0, form2="徐晃"),
            113152: both(0x787a77e6, "孔明贴身蹲", hp=(84, 79), pos1=(161, 221), prompt=None),
            113358: both(0xc9e20af5, "只有白牌和铁莲花，没许褚令", hp=(84, 79), ground_chu=0, refill=1,
                         ground_lotus=2),
        }),
    },
    112784: {
        "xu_a": ([
            (8, 0, 32), (4, 0, 96), (215, 0, 0), (4, 32, 512), (4, 0, 0),
            (44, 32, 0), (2, 32, 32), (38, 40, 32), (27, 32, 32), (20, 0, 32),
            (6, 0, 8), (78, 0, 136), (4, 64, 0), (237, 0, 0), (4, 64, 0),
            (319, 0, 0),
        ], "徐晃右加普通攻击收尾", {
            112825: both(0xa3ba3ad0, "换成普通攻击也能清空", hp=(84, 79), boss=0, form2="徐晃"),
            113234: both(0x024bd5ac, "血赵云换回本人劝降", hp=(84, 79), prompt="dialogue"),
            113798: both(0x62d539fd, "许褚令落地", hp=(84, 79), ground_chu=1, refill=1),
        }),
        "zhao_last": ([
            (4, 0, 512), (53, 0, 0), (15, 0, 32), (4, 0, 96), (9, 0, 0),
            (4, 0, 64), (10, 0, 0), (4, 0, 64), (10, 0, 0), (4, 0, 8),
            (4, 0, 68), (19, 0, 0), (4, 0, 72), (4, 0, 0), (4, 0, 64),
            (55, 0, 0), (4, 0, 8), (4, 0, 68), (19, 0, 0), (4, 0, 72),
            (4, 0, 0), (4, 0, 64), (22, 0, 0), (4, 0, 96), (206, 0, 0),
            (6, 0, 8), (78, 0, 136), (185, 0, 0),
        ], "血赵云自己收尾", {
            113059: both(0x2f0223d7, "由血赵云本体清空", hp=(84, 79), boss=0, form2=None),
            113287: both(0x48be7344, "血赵云近处蹲，没有劝降对白", hp=(84, 79), prompt=None, pos2=(321, 221)),
            113531: both(0x7f255953, "地上没有许褚令", hp=(84, 79), ground_chu=0, refill=1, ground_lotus=2),
        }),
    },
    113005: {
        "near": ([
            (4, 32, 512), (4, 0, 0), (42, 32, 0), (8, 40, 0), (9, 40, 16),
            (1, 40, 0), (46, 8, 0), (14, 0, 0), (6, 8, 0), (78, 136, 0),
            (4, 64, 0), (237, 0, 0), (4, 64, 0), (319, 0, 0),
        ], "孔明贴近单独蹲", {
            113217: both(0xbb6be4ab, "血赵云离得远，由孔明开口", hp=(84, 79), pos1=(297, 220),
                         pos2=(121, 220), prompt="dialogue"),
            113781: both(0x82032b52, "仍有许褚令", hp=(84, 79), ground_chu=1),
        }),
        "short": ([
            (4, 32, 512), (4, 0, 0), (31, 32, 0), (18, 40, 0), (1, 8, 0),
            (9, 8, 16), (36, 8, 0), (25, 0, 0), (6, 8, 0), (78, 136, 0),
            (4, 64, 0), (237, 0, 0), (4, 64, 0), (319, 0, 0),
        ], "孔明少跑十一帧", {
            113217: both(0x0cd27160, "孔明屏幕位置相似，与许褚的间距变大", hp=(84, 79), pos1=(296, 220),
                         pos2=(161, 220), prompt=None),
            113781: both(0x9f083016, "没有许褚令", hp=(84, 79), ground_chu=0),
        }),
    },
    113141: {
        "stand": ([
            (6, 0, 8), (78, 0, 0), (4, 64, 0), (237, 0, 0), (4, 64, 0),
            (319, 0, 0),
        ], "贴身站立", {
            113225: both(0x0d457659, "没有劝降对白", hp=(84, 79), prompt=None, pos2=(271, 223)),
            113789: both(0x4666ea0e, "没有许褚令", hp=(84, 79), ground_chu=0),
        }),
        "far": ([
            (6, 8, 8), (78, 136, 0), (4, 64, 0), (237, 0, 0), (4, 64, 0),
            (319, 0, 0),
        ], "远处孔明蹲", {
            113225: both(0x7722b06c, "没有劝降对白", hp=(84, 79), prompt=None, pos2=(271, 220)),
            113789: both(0x9e416f31, "没有许褚令", hp=(84, 79), ground_chu=0),
        }),
        "jump": ([
            (6, 0, 0), (1, 0, 128), (77, 0, 0), (4, 64, 0), (237, 0, 0),
            (4, 64, 0), (319, 0, 0),
        ], "贴身只按跳", {
            113225: both(0xc6009df8, "没有劝降对白", hp=(84, 79), prompt=None, pos2=(272, 223)),
            113789: both(0xb59a7965, "没有许褚令", hp=(84, 79), ground_chu=0),
        }),
        "one": ([
            (6, 0, 0), (1, 0, 136), (77, 0, 0), (4, 64, 0), (237, 0, 0),
            (4, 64, 0), (319, 0, 0),
        ], "近身同时按下和跳一帧", {
            113225: both(0x32b957c1, "出现劝降对白", hp=(84, 79), prompt="dialogue", pos2=(271, 223)),
            113789: both(0x42e6b134, "有许褚令", hp=(84, 79), ground_chu=1),
        }),
        "tap": ([
            (6, 0, 8), (1, 0, 136), (77, 0, 0), (4, 64, 0), (237, 0, 0),
            (4, 64, 0), (319, 0, 0),
        ], "先按下，再加跳一帧", {
            113225: both(0x15e721f1, "出现劝降对白", hp=(84, 79), prompt="dialogue", pos2=(268, 223)),
            113789: both(0x8205cff6, "有许褚令", hp=(84, 79), ground_chu=1),
        }),
    },
    113959: {
        "four": ([
            (9, 16, 0), (4, 0, 0), (4, 64, 0), (30, 0, 0), (4, 256, 0),
            (25, 0, 0), (4, 256, 0), (25, 0, 0),
        ], "不借直接拿", {
            114006: both(0x7eb8aca1, "单人带四枚，只补四将", hp=(84, 79), chu=(2, 0), he=(1, 0),
                         dun=(1, 0), niu=(1, 0), xu=(0, 0), caoren=(0, 0),
                         spent2=((1, "0x023A"), (5, "0x0231")), refill=0),
            114064: both(0xad62051d, "徐晃与曹仁仍用尽", hp=(84, 79),
                         spent2=((1, "0x023A"), (5, "0x0231")), lamp=(1, 0)),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 100959 or recruit.CHECKS[START].crc != 0x32f3210f:
        raise ValueError("需要赤壁高分招降徐晃")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, recruit.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = recruit.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class NorthViewer(recruit.RecruitViewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "含前段和十一组劝降、分牌对照")


def main(argv=None):
    try:
        args = _args(argv)
        cues = recruit.corner.CUES[:-1] + recruit.CUES[:-1] + CUES
        wei._run_lesson(args, "北彝陵 · 一张补六令", END, cues, NorthViewer,
                        play, args.compare, "许褚入队，借还两令")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
