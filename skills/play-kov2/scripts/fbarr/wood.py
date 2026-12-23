"""大陆 M204，火焰洞读石脸，血赵云跳打右脸，孔明取木牛。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, axu
else:
    import continuation, axu

nj, wei, zh = axu.nj, axu.wei, axu.zh
START, END = axu.END, 157095
LOG = Path(__file__).with_name("wood.json")
both = axu.both

CHECKS = {
    153230: nj.mark(0x74f50815, "过桥，走到右端再上去"),
    153333: both(0xae9e6ccd, "进入火焰洞，先看入口守兵", hp=(74, 74), chapter=6, pos1=(158, 174),
                 pos2=(150, 179)),
    153401: both(0xb854dada, "右边有坐着的兵，血赵云打左脸，孔明准备右防", hp=(74, 74), chapter=6,
                 masks=(97, 216), cave="entrance", flash=None, pos2=(239, 128)),
    153424: both(0x0c8fb085, "左加攻击，别把入口和提示打混", hp=(74, 74), chapter=6, masks=(97, 216),
                 cave="entrance", flash=None),
    153447: both(0x9688a2f7, "看到火花，先读两张石脸", hp=(74, 74), chapter=6, masks=(97, 216),
                 cave="entrance", flash=None),
    153489: both(0x56630662, "两边仍暗", hp=(74, 74), chapter=6, cave="entrance", flash=None),
    153490: both(0x6ee9b415, "第一闪，右", hp=(74, 74), chapter=6, cave="entrance", flash="right",
                 masks=(97, 216)),
    153529: both(0x39bcc6c9, "同一闪仍亮，别重复计数", hp=(74, 74), chapter=6, cave="entrance",
                 flash="right"),
    153530: both(0x1f711434, "中间熄灭，准备数第二闪", hp=(74, 74), chapter=6, cave="entrance", flash=None),
    153540: both(0xf73b1b73, "第二闪，右", hp=(74, 74), chapter=6, cave="entrance", flash="right"),
    153580: both(0xadaf17f6, "熄灭后再数", hp=(74, 74), chapter=6, cave="entrance", flash=None),
    153590: both(0x05e7e8ca, "第三闪，右", hp=(74, 74), chapter=6, cave="entrance", flash="right"),
    153629: both(0x6527c586, "画面已移动，看两脸相对位置", hp=(74, 74), chapter=6, cave="entrance",
                 masks=(19, 138), flash="right"),
    153630: both(0x94cbc87d, "结束第一轮提示", hp=(74, 74), chapter=6, cave="entrance", flash=None),
    153685: both(0x29b9c273, "下一轮重新亮起，不追加第四招", hp=(74, 74), chapter=6, cave="entrance",
                 flash="right"),
    153879: both(0xac148ede, "血赵云先入，孔明从下方绕回去", hp=(74, 74), chapter=6, pos1=(292, 221),
                 pos2=(209, 112), timer=11),
    154138: nj.mark(0xaf6f8e3e, "双人转入密室"),
    154322: both(0xc79e0380, "三头牛迎面，面左和侧线回避", hp=(74, 74), chapter=6, cave="chamber",
                 masks=(187, 387), timer=99),
    154526: both(0x7dea8819, "不在同一线抢攻，先看两人血条", hp=(74, 74), chapter=6, cave="chamber"),
    154901: both(0x455f3807, "分开压制，保住孔明一格气", hp=(74, 74), chapter=6, gauge=(0, 0),
                 cave="chamber"),
    155315: both(0xa7847a06, "躲下一批牛，找右边石脸", hp=(74, 74), chapter=6, masks=(160, 360)),
    155772: both(0xd5047259, "快清完时把人分开", hp=(74, 74), chapter=6, timer=85),
    155932: both(0x8ea22071, "计时改成十秒，往上方靠", hp=(74, 74), chapter=6, timer=10),
    155990: both(0x58f312dc, "保持右侧，别走出密室", hp=(74, 74), chapter=6, timer=9),
    156038: both(0x8f551d61, "两席在上沿，血赵云向左走", hp=(74, 74), chapter=6, pos1=(313, 125),
                 pos2=(413, 125), masks=(61, 261), cave="chamber"),
    156063: both(0x22078cdf, "右脸中心横坐标二六一，血赵云在右边朝左，红缨梨花枪在手", hp=(74, 74), chapter=6,
                 pos2=(357, 125), masks=(61, 261), weapon2="0x0243"),
    156094: both(0xb23cb776, "先跳再出枪，第一轮按攻击", hp=(74, 74), chapter=6, pos2=(353, 125)),
    156112: both(0x4730b76a, "第一轮，落枪看到火花", hp=(74, 74), chapter=6, iron=()),
    156180: both(0x3c22c67f, "第二轮，保持原位置", hp=(74, 74), chapter=6, iron=()),
    156248: both(0x871b1ffc, "第三轮，仍未见箱", hp=(74, 74), chapter=6, iron=()),
    156316: both(0x87ba2135, "第四轮，继续观察", hp=(74, 74), chapter=6, iron=()),
    156384: both(0x6540f550, "第五轮，右脸仍在", hp=(74, 74), chapter=6, iron=()),
    156403: both(0x59e22df4, "孔明开始左跑，血赵云继续第六跳", hp=(74, 74), chapter=6, masks=(61, 261),
                 pos2=(357, 125)),
    156446: both(0x0755ee04, "第六轮落枪，镜头左移", hp=(74, 74), chapter=6, masks=(81, 281), iron=()),
    156448: both(0x11314ab1, "火花仍在，铁箱尚未入画", hp=(74, 74), chapter=6, iron=()),
    156449: both(0xe31c6d1e, "见上面掉铁箱，血赵云收手", hp=(74, 74), chapter=6, masks=(81, 281),
                 iron=(181, -17)),
    156464: both(0x715873e7, "孔明去左边准备开箱", hp=(74, 74), chapter=6, iron=(181, 73)),
    156495: both(0xde7428e2, "看铁箱的落点，孔明从左边向右点攻击", hp=(74, 74), chapter=6, iron=(181, 104),
                 pos1=(81, 143)),
    156527: both(0x45ef074c, "箱子已经落稳", hp=(74, 74), chapter=6, iron=(181, 113)),
    156557: both(0x38ce1d9e, "已打破铁箱，看物品落地", hp=(74, 74), chapter=6, iron=()),
    156609: both(0x54b9958f, "木牛在空中", hp=(74, 74), chapter=6, ground_ox=1, ox=(0, 0)),
    156620: both(0x59ba0f6c, "木牛落地，孔明要向右上靠近，血赵云让位", hp=(74, 74), chapter=6, ground_ox=1,
                 ox=(0, 0), pos1=(78, 143), pos2=(196, 143), used=(7, 5)),
    156649: both(0x4385330b, "确认孔明和木牛的脚线", hp=(74, 74), chapter=6, ground_ox=1, pos1=(161, 143)),
    156660: both(0xc22d948e, "朝上走七帧之后松开点攻击", hp=(74, 74), chapter=6, ground_ox=1,
                 pos1=(171, 130)),
    156664: both(0x5e4ecaa4, "手刚伸出，物品还没有入包", hp=(74, 74), chapter=6, ground_ox=1, ox=(0, 0)),
    156680: both(0xeb829246, "孔明第八格收到木牛，血赵云背包不变", hp=(74, 74), chapter=6, ox=(1, 0),
                 ground_ox=0, used=(8, 5)),
    156690: both(0x5ff2b1ef, "双方保住血量，盘面已满", hp=(74, 74), chapter=6, timer=2, ox=(1, 0),
                 used=(8, 5)),
    156706: both(0x16895455, "八格盘左上，确认木牛", hp=(74, 74), chapter=6, panel1="items", panel_sel1=7,
                 selected1="0x0221"),
    156732: both(0xf27e38ce, "合盘，默认先带出密室，有余裕才在车旁集合", hp=(74, 74), chapter=6,
                 selected1="0x0221", panel1=None, ox=(1, 0), timer=2),
    156830: nj.mark(0xb34b6fd8, "两人向右离场"),
    157041: both(0xa15995c5, "返回火焰洞，淡入时根据所选图标核对", chapter=6, ox=(1, 0), used=(8, 5),
                 selected1="0x0221"),
    157095: both(0x7c87091e, "下一批火牛，孔明先留木牛、血赵云带枪", hp=(74, 74), chapter=6,
                 armor=("0x026F", "0x026B"), ox=(1, 0), used=(8, 5), selected1="0x0221", weapon2="0x0243",
                 gauge=(1, 0), score=(176433800, 39551900), timer=99),
}
CUES = (
    (START, "桥头"),
    (153401, "守兵在右"),
    (153490, "右脸第一闪"),
    (154322, "牛群"),
    (155932, "倒计时"),
    (156063, "血赵云跳打"),
    (156449, "铁箱"),
    (156620, "木牛"),
    (156706, "八格选物"),
    (END, "出洞"),
)
GUIDE = (
    (START, "冲到桥右端，再双双向上"),
    (153401, "血赵云打左，孔明防右，等右脸亮三次"),
    (153490, "一次发光不重复记，等暗下来"),
    (153879, "一人先入，另一人跟上"),
    (154322, "先避牛群"),
    (155932, "计时只剩十秒，血赵云去右上"),
    (156063, "每轮先跳，等下落再攻击"),
    (156403, "孔明左跑准备开箱"),
    (156449, "上方见箱，血赵云收手"),
    (156495, "孔明向右攻击"),
    (156620, "对脚线再拿木牛"),
    (156706, "八格选左上，关盘确认"),
    (END, "走回洞里，防下一批火牛"),
)
TRIALS = {
    156403: {
        "skip": ([
            (4, 16, 128), (4, 0, 0), (35, 16, 0), (31, 0, 0), (12, 8, 8),
            (6, 32, 32),
        ], "第六次照跳，松掉四帧攻击", {
            156446: both(0x24c0629b, "血赵云在下落，孔明照常跑向左面", hp=(74, 74), chapter=6, iron=()),
            156451: both(0x101991dd, "画面还没有铁箱", hp=(74, 74), chapter=6, iron=()),
            156464: both(0x22dea42c, "上面仍无箱", hp=(74, 74), chapter=6, iron=()),
            156495: both(0xeafe5fab, "到原本能开箱的时刻仍然空着", hp=(74, 74), chapter=6, iron=(),
                         ground_ox=0),
        }),
    },
    156620: {
        "zhao": ([
            (4, 0, 16), (5, 0, 0), (6, 0, 4), (4, 0, 0), (4, 0, 64),
            (24, 0, 0), (4, 0, 64), (43, 0, 0),
        ], "血赵云贴近后两次点攻击，孔明等待", {
            156639: both(0x8c393488, "血赵云脚线一三零，第一次出手", hp=(74, 74), chapter=6, pos2=(173, 130),
                         ground_ox=1),
            156667: both(0xa81d772e, "再试一次，确认血赵云有三格余量", hp=(74, 74), chapter=6, ground_ox=1,
                         used=(7, 5)),
            156714: both(0x7f75baf4, "都没拿到，木牛仍在原处", hp=(74, 74), chapter=6, ground_ox=1,
                         ox=(0, 0), pos2=(175, 130)),
        }),
        "wide": ([
            (29, 32, 32), (3, 0, 32), (8, 0, 0), (4, 64, 0), (26, 0, 0),
        ], "孔明少上移七帧，横向仍然贴近", {
            156660: both(0x598bb0d6, "脚线还在一四三", hp=(74, 74), chapter=6, pos1=(174, 143),
                         ground_ox=1),
            156690: both(0x503c3257, "木牛仍在地面，检查脚线", hp=(74, 74), chapter=6, ox=(0, 0),
                         ground_ox=1, pos1=(174, 143)),
        }),
    },
    156732: {
        "hurry": ([
            (4, 512, 0), (300, 0, 0),
        ], "倒数时原地使用木牛，两席都不移动", {
            156741: both(0xc1797581, "木牛已经用掉", hp=(74, 74), chapter=6, ox=(0, 0), used=(7, 5),
                         selected1="0x0230"),
            156764: both(0x0f2804e8, "己方补给车进场", hp=(74, 74), chapter=6, ox=(0, 0)),
            156902: both(0x20c2259a, "车已出现，两人血条暂时没变化", hp=(74, 74), chapter=6, gauge=(1, 0),
                         dun=(1, 0), chu=(2, 0), ox=(0, 0)),
            157036: both(0x3e6b4927, "时间到，别把消耗道具当成已经补给", hp=(74, 74), chapter=6,
                         gauge=(1, 0), dun=(1, 0), chu=(2, 0), ox=(0, 0)),
        }),
        "team": ([
            (4, 512, 16), (15, 0, 16), (7, 0, 4), (26, 0, 0), (16, 32, 0),
            (95, 0, 0), (4, 32, 32), (4, 0, 0), (75, 32, 32), (322, 0, 0),
        ], "两席靠木牛，再同时向右跑", {
            156820: both(0x690d74d7, "核对谁靠在木牛身旁，先看道具数", hp=(76, 77), chapter=6,
                         pos1=(228, 130), pos2=(220, 131), ox=(0, 0), gold=(4, 0), lotus=(0, 4)),
            156895: both(0xf47391e6, "开始向右跑，补血随时间变化", hp=(84, 85), chapter=6, pos1=(228, 130),
                         pos2=(229, 131), ox=(0, 0), gold=(4, 0), lotus=(0, 4)),
            156935: both(0x5dead40e, "在倒数结束前到右边", hp=(85, 85), chapter=6, pos1=(375, 130),
                         pos2=(390, 131), timer=0),
            157300: both(0xc5f08b0f, "看完两席血量，再看气、物品和七种令", hp=(85, 85), chapter=6,
                         gauge=(2, 1), ox=(0, 0), gold=(4, 0), lotus=(0, 4), dun=(1, 0), he=(2, 0),
                         niu=(3, 0), chu=(2, 0), cheng=(3, 0), xu=(0, 1), caoren=(0, 3),
                         score=(176433800, 39551900)),
        }),
        "solo": ([
            (4, 512, 0), (48, 0, 0), (16, 32, 0), (95, 0, 0), (4, 32, 32),
            (4, 0, 0), (75, 32, 32), (322, 0, 0),
        ], "只让孔明站在车旁", {
            156820: both(0xe7429257, "核对谁靠在木牛身旁，先看道具数", hp=(76, 74), chapter=6,
                         pos1=(228, 130), pos2=(289, 143), ox=(0, 0), gold=(4, 0), lotus=(0, 1)),
            156895: both(0x066c1a64, "开始向右跑，补血随时间变化", hp=(84, 74), chapter=6, pos1=(228, 130),
                         pos2=(281, 143), ox=(0, 0), gold=(4, 0), lotus=(0, 1)),
            156935: both(0xdd850572, "在倒数结束前到右边", hp=(85, 74), chapter=6, pos1=(375, 130),
                         pos2=(390, 143), timer=0),
            157300: both(0xea0b2d6e, "看完两席血量，再看气、物品和七种令", hp=(85, 74), chapter=6,
                         gauge=(2, 0), ox=(0, 0), gold=(4, 0), lotus=(0, 1), dun=(1, 0), he=(2, 0),
                         niu=(3, 0), chu=(2, 0), cheng=(3, 0), xu=(0, 1), caoren=(0, 3),
                         score=(176433800, 39551900)),
        }),
        "no_ox": ([
            (19, 0, 16), (7, 0, 4), (26, 0, 0), (16, 32, 0), (95, 0, 0),
            (4, 32, 32), (4, 0, 0), (75, 32, 32), (322, 0, 0),
        ], "两席走位相同，删孔明四帧道具键", {
            156820: both(0xbc2af225, "核对谁靠在木牛身旁，先看道具数", hp=(74, 74), chapter=6,
                         pos1=(228, 130), pos2=(220, 131), ox=(1, 0), gold=(1, 0), lotus=(0, 1)),
            156895: both(0xcb1a69f5, "开始向右跑，补血随时间变化", hp=(74, 74), chapter=6, pos1=(228, 130),
                         pos2=(229, 131), ox=(1, 0), gold=(1, 0), lotus=(0, 1)),
            156935: both(0x11301d44, "在倒数结束前到右边", hp=(74, 74), chapter=6, pos1=(375, 130),
                         pos2=(390, 131), timer=0),
            157300: both(0xda561ba1, "看完两席血量，再看气、物品和七种令", hp=(74, 74), chapter=6,
                         gauge=(1, 0), ox=(1, 0), gold=(1, 0), lotus=(0, 1), dun=(1, 0), he=(2, 0),
                         niu=(3, 0), chu=(2, 0), cheng=(3, 0), xu=(0, 1), caoren=(0, 3),
                         score=(176433800, 39551900)),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 153120 or axu.CHECKS[START].crc != 0xf664c94:
        raise ValueError("需要孟优退场和桥头的七将分配")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, axu.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = axu.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class WoodViewer(axu.AxuViewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "含前段和洞里七组对照")


def main(argv=None):
    try:
        args = _args(argv)
        cues = (axu.seven.golden.north.recruit.corner.CUES[:-1] + axu.seven.golden.north.recruit.CUES[:-1]
                + axu.seven.golden.north.CUES[:-1] + axu.seven.golden.CUES[:-1]
                + axu.seven.CUES[:-1] + axu.CUES[:-1] + CUES)
        wei._run_lesson(args, "火焰洞 · 双人取木牛", END, cues, WoodViewer,
                        play, args.compare, "看每次闪动、落枪火花和铁箱")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
