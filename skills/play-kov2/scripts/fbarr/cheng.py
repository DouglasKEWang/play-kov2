"""大陆 M204，孔明高分救程昱，切换巫羽。对照挡刀时机、挡刀人、两把扇的普通攻击。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, cart
else:
    import continuation, cart

nj, wei, zh = cart.nj, cart.wei, cart.zh
START, END = cart.END, 122739
LOG = Path(__file__).with_name("cheng.json")
both = cart.both

CHECKS = {
    111924: both(0xfd902786, "两人转入华容道，先存神龙古水", hp=(68, 104), water=(1, 0), book=(0, 2), timer=99),
    112886: both(0x793986bc, "从侧面清骑兵", hp=(68, 104), hits=(4,), gauge=(0, 0)),
    114413: both(0x79e2ec49, "各有一整格后收手留气", hp=(68, 104), gauge=(1, 1)),
    115990: both(0x3ebcc6a3, "下一波从边缘出现，先看站位", hp=(68, 104), pos1=(443, 206), pos2=(419, 211)),
    116190: both(0xfa328564, "认准程昱本体的两层血", hp=(68, 104), boss_name="程昱", boss=704,
                 gauge=(1, 1)),
    116386: both(0x5ce2147f, "孔明先耗一格，血赵云仍能放子龙朱雀", hp=(68, 104), boss=662, gauge=(0, 1)),
    116590: both(0x433c3f1e, "血赵云耗气，两人血量不变", hp=(68, 104), boss=644, gauge=(0, 0)),
    116744: both(0xfd4fadc8, "血赵云远离木人，孔明准备喝神龙古水", hp=(68, 104), water=(1, 0), gauge=(0, 0)),
    116782: both(0x6b1c9595, "确认神龙古水确实选中再按道具键", hp=(68, 104), can_drink1=True,
                 selected1="0x021B", water=(1, 0)),
    116836: both(0xfd58beb8, "水已用掉，孔明切回烟雾弹", hp=(68, 104), selected1="0x022C", water=(0, 0),
                 gauge=(4, 0)),
    116938: both(0xeb845d8b, "连续出招后的气量与伤害", hp=(68, 104), gauge=(4, 0), boss=506),
    117407: both(0x914834c4, "还剩三格整气，继续压住程昱", hp=(68, 104), gauge=(3, 0), boss=470),
    118231: both(0xfb76ba84, "只剩一格，保住两颗额外命标记", hp=(68, 104), gauge=(1, 0), boss=372),
    118976: both(0xfa0a6ee5, "不再耗令，边移动边进攻", hp=(68, 104), boss=276, xu=(0, 1), niu=(2, 0)),
    119993: both(0x76294963, "追击后拉开距离", hp=(68, 104), boss=156, hits=(3,)),
    120762: both(0x92375193, "只剩一小段血", hp=(68, 104), boss=67, hits=(3,)),
    120951: both(0xbcdc0c24, "收尾准备，留意程昱落点", hp=(68, 104), boss=31, pos1=(None, None),
                 pos2=(285, 200)),
    121164: both(0x53a24694, "程昱血条清空，别追着打", hp=(68, 104), boss=0),
    121495: both(0x0293de4a, "求饶对白，先不换武器", hp=(68, 104), prompt="dialogue"),
    121728: both(0x26ae6caa, "看两人个人分，交给孔明挡刀", hp=(68, 104), prompt="dialogue",
                 score=(154726400, 20422400)),
    121929: both(0x09279523, "同一起点，孔明左上，血赵云往上让线", hp=(68, 104), score=(154726400, 20422400),
                 pos1=(431, 220), pos2=(274, 205)),
    121964: both(0x54943537, "孔明开始向左走六十九帧", hp=(68, 104), pos1=(337, 187), pos2=(265, 154)),
    122033: both(0xec3abf74, "立刻转右加选物键格挡", hp=(68, 104), pos1=(152, 211), pos2=(310, 144)),
    122052: both(0x7ad38be0, "曹操出手，保持向右格挡", hp=(68, 104), boss=0, second_hp=1056,
                 second_name="曹操", pos1=(156, 211)),
    122060: both(0xd317a32d, "两人都没掉血，继续看对白", hp=(68, 104), pos1=(159, 211), pos2=(311, 144)),
    122066: both(0xc58081a0, "解除格挡，等程昱结果", hp=(68, 104), pos1=(156, 211)),
    122116: both(0x4d25a5ef, "确认出现新对白", hp=(68, 104), prompt="dialogue"),
    122151: both(0x1983aa4c, "程昱道谢并请求效命", hp=(68, 104), prompt="dialogue", second_hp=1056),
    122311: both(0x1488616f, "程昱血条消失，曹操仍有三层", hp=(68, 104), second_hp=1056, second_name="曹操"),
    122396: both(0x036c3e30, "巫羽和程昱令分在两边，先拿右边的扇子", hp=(68, 104), ground_wuyu=1,
                 ground_cheng=1, pos1=(165, 211)),
    122443: both(0x06af15d2, "到右侧落点，留意重叠的烟雾弹", hp=(68, 104), pos1=(291, 211), ground_wuyu=1),
    122489: both(0xf9de65af, "巫羽入袋，装备仍是五火神焰扇", hp=(68, 104), wuyu=(1, 0), weapon1="0x024C",
                 ground_cheng=1),
    122521: both(0x0806ebf7, "六格盘正下巫羽", hp=(68, 104), panel_sel1=2, used=(6, 5), wuyu=(1, 0)),
    122549: both(0x98715228, "已按过 D，图标尚未换，继续等", hp=(68, 104), selected1="0x0261", wuyu=(1, 0)),
    122600: both(0xb97cd5f2, "孔明手上换成巫羽，盘里是五火神焰扇", hp=(68, 104), weapon1="0x0261", fan=(1, 0),
                 wuyu=(0, 0), ground_cheng=1),
    122651: both(0x17b43c08, "孔明回左，血赵云在右挡住曹操", hp=(68, 104), pos1=(144, 211), pos2=(316, 144),
                 ground_cheng=1),
    122702: both(0x68a52bed, "同时收到程昱令和包子", hp=(102, 104), cheng=(1, 0), ground_cheng=0,
                 weapon1="0x0261"),
    122739: both(0x6d15a221, "七格盘左上程昱令，孔明血量一百零二", hp=(102, 104), panel_sel1=7,
                 cheng=(1, 0), used=(7, 5), weapon1="0x0261", fan=(1, 0), score=(154726400, 20422400)),
}
CUES = (
    (START, "华容道"),
    (116190, "程昱"),
    (116782, "神龙古水"),
    (121495, "求饶"),
    (121929, "挡刀"),
    (122151, "效命"),
    (122396, "巫羽"),
    (122600, "换扇"),
    (END, "程昱令"),
)
GUIDE = (
    (116190, "清骑兵，存气进程昱战"),
    (116782, "各用一格再喝神龙古水"),
    (121164, "留住牛金和徐晃，注意程昱落点"),
    (121929, "让个人分高的孔明站到程昱前面"),
    (122061, "血赵云让线，孔明面向曹操格挡"),
    (122396, "等待道谢，先瞄准右边的巫羽"),
    (122600, "选正下巫羽，收盘后换扇"),
    (END, "回左拿程昱令和食物，查盘确认"),
)
TRIALS = {
    121929: {
        "miss": ([
            (35, 20, 4), (53, 16, 4), (16, 16, 0), (28, 32, 0), (160, 0, 0),
        ], "到位只转向，不按格挡", {
            122033: both(0xec3abf74, "挡刀位置和时机作对照", hp=(68, 104), pos1=(152, 211)),
            122061: both(0xec7f0325, "观察曹操出刀时的站位", hp=(67, 104), pos1=(198, 211),
                         pos2=(306, 144)),
            122151: both(0x26a11cc6, "没有成功对白，孔明掉了一点", hp=(67, 104), prompt=None),
            122221: both(0xb06637db, "没出现两个目标物", hp=(67, 104), ground_wuyu=0, ground_cheng=0),
        }),
        "early": ([
            (35, 20, 4), (53, 16, 4), (15, 16, 0), (28, 288, 0), (161, 0, 0),
        ], "孔明向左少走一帧", {
            122033: both(0xec3abf74, "挡刀位置和时机作对照", hp=(68, 104), pos1=(166, 211)),
            122061: both(0x37df4984, "观察曹操出刀时的站位", hp=(67, 104), pos1=(156, 211),
                         pos2=(324, 144)),
            122151: both(0x05d58fb6, "没有成功对白，孔明掉了一点", hp=(67, 104), prompt=None),
            122221: both(0x8ee28b91, "没出现两个目标物", hp=(67, 104), ground_wuyu=0, ground_cheng=0),
        }),
        "late": ([
            (35, 20, 4), (53, 16, 4), (17, 16, 0), (28, 288, 0), (159, 0, 0),
        ], "孔明向左多走一帧", {
            122033: both(0xec3abf74, "挡刀位置和时机作对照", hp=(68, 104), pos1=(152, 211)),
            122061: both(0x85fa43e3, "观察曹操出刀时的站位", hp=(67, 104), pos1=(156, 211),
                         pos2=(322, 144)),
            122151: both(0xfc961b1e, "没有成功对白，孔明掉了一点", hp=(67, 104), prompt=None),
            122221: both(0xce8d658e, "没出现两个目标物", hp=(67, 104), ground_wuyu=0, ground_cheng=0),
        }),
        "guard2": ([
            (60, 4, 0), (5, 4, 20), (16, 0, 20), (30, 0, 16), (28, 0, 288),
            (232, 0, 0),
        ], "低分血赵云挡刀", {
            122058: both(0xe2248ce1, "血赵云挡刀对照，看蓝色格挡标记", hp=(68, 104), pos1=(432, 147),
                         pos2=(146, 214)),
            122151: both(0x10adebc9, "同看对白及两席血条", hp=(68, 104), prompt=None,
                         score=(154726400, 20422400)),
            122300: both(0xaf11d72a, "未出现目标掉落", hp=(68, 104), ground_wuyu=0, ground_cheng=0),
        }),
        "plain2": ([
            (60, 4, 0), (5, 4, 20), (16, 0, 20), (30, 0, 16), (28, 0, 32),
            (154, 0, 0),
        ], "血赵云同一路线不按选物键", {
            122058: both(0xa574953b, "血赵云挡刀对照，看蓝色格挡标记", hp=(68, 103), pos1=(432, 147),
                         pos2=(181, 214)),
            122151: both(0x2ab79a59, "同看对白及两席血条", hp=(68, 103), prompt=None,
                         score=(154726400, 20422400)),
            122222: both(0x888534f8, "未出现目标掉落", hp=(68, 103), ground_wuyu=0, ground_cheng=0),
        }),
    },
    122600: {
        "swap": ([
            (4, 512, 40), (40, 0, 40), (4, 512, 40), (12, 0, 40), (34, 0, 0),
        ], "切回五火神焰扇再换巫羽", {
            122616: both(0x385b0591, "五火神焰扇在手，巫羽进包", hp=(68, 104), weapon1="0x024C", wuyu=(1, 0),
                         selected1="0x0261"),
            122659: both(0x7e75ee9d, "巫羽又在手中，五火神焰扇进包", hp=(68, 104), weapon1="0x0261", fan=(1, 0),
                         selected1="0x024C"),
            122694: both(0xd9cdf7c5, "原武器仍可切回", hp=(68, 104), weapon1="0x0261", fan=(1, 0)),
        }),
        "fire": ([
            (4, 512, 40), (56, 0, 40), (34, 0, 0), (18, 4, 8), (11, 0, 8),
            (4, 64, 8), (20, 0, 8), (93, 0, 0),
        ], "五火神焰扇普通攻击", {
            122659: both(0xb1e64ca1, "核对当前武器", hp=(68, 104), weapon1="0x024C", wuyu=(1, 0),
                         fan=(0, 0)),
            122723: both(0xbeb47d99, "同一位置按一次普通攻击", hp=(68, 104), pos1=(261, 153),
                         second_hp=1056),
            122742: both(0x54cb5799, "曹操在火光中离地", hp=(68, 104), second_hp=1045),
            122840: both(0x68441b9c, "读完整伤害后的血条", hp=(68, 104), second_hp=1034, weapon1="0x024C"),
        }),
        "dark": ([
            (4, 512, 40), (40, 0, 40), (4, 512, 40), (12, 0, 40), (34, 0, 0),
            (18, 4, 8), (11, 0, 8), (4, 64, 8), (20, 0, 8), (93, 0, 0),
        ], "巫羽普通攻击", {
            122659: both(0x7e75ee9d, "核对当前武器", hp=(68, 104), weapon1="0x0261", wuyu=(0, 0),
                         fan=(1, 0)),
            122723: both(0x3329d336, "同一位置按一次普通攻击", hp=(68, 104), pos1=(261, 153),
                         second_hp=1056),
            122742: both(0x2202dc0c, "曹操在火光中离地", hp=(68, 104), second_hp=1045),
            122840: both(0xa4919437, "读完整伤害后的血条", hp=(68, 104), second_hp=1035, weapon1="0x0261"),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 111728 or cart.CHECKS[START].crc != 0x5fb864de:
        raise ValueError("需要江陵道上车并用两张牌补孔明的三枚令")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, cart.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = cart.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class ChengViewer(cart.CartViewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "含前段、挡刀五组和换扇三组对照")


def main(argv=None):
    try:
        args = _args(argv)
        cues = (cart.rescue.recruit.corner.CUES[:-1] + cart.rescue.recruit.CUES[:-1]
                + cart.rescue.CUES[:-1] + cart.CUES[:-1] + CUES)
        wei._run_lesson(args, "华容道 · 挡刀收程昱", END, cues, ChengViewer,
                        play, args.compare, "巫羽和程昱令")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
