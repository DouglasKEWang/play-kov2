"""大陆 M204，南郡城后打黄盖与孙权，比较神龙古水、火墙和借将。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, windcoat
else:
    import continuation, windcoat

nj, wei, zh = windcoat.nj, windcoat.wei, windcoat.zh
START, END = windcoat.END, 141420
LOG = Path(__file__).with_name("wuhall.json")
both = windcoat.both

CHECKS = {
    116248: both(0x05278735, "两席先错开，保留神龙古水", hp=(48, 63), armor=("0x026B", "0x027A"), boss=905,
                 water=(0, 1)),
    116842: both(0x5f58ec8b, "普通孔明换夏侯惇，血赵云向左移动再召曹仁", hp=(48, 63), caoren=(0, 2),
                 dun=(3, 0), boss=902),
    116978: both(0xf3f2ca1d, "曹仁已在场，图标仍剩一次，别再按道具键", hp=(48, 63), form1="夏侯惇",
                 form2="曹仁", caoren=(0, 1), boss=825),
    117332: both(0x577be165, "观察两席出场形态和黄盖的方向", hp=(48, 63), form1="夏侯惇", form2="曹仁",
                 boss=806),
    118277: both(0x7fd99cb6, "黄盖还剩六百九十一，先躲火线", hp=(48, 63), boss=691, timer=67),
    119918: both(0x4493f463, "黄盖剩五百二十一，准备下一轮", hp=(48, 63), boss=521),
    120254: both(0x46f4288c, "普通孔明找张郃，血赵云准备水兵策", hp=(48, 63), he=(3, 0), boss=521),
    120797: both(0xf63921c1, "张郃准备退将，先查剩余次数", hp=(48, 63), form1="张郃", he=(2, 0), boss=408),
    121433: both(0x4253425e, "黄盖还有三百二十四血，血赵云开七格盘找神龙古水", hp=(48, 63), form1="张郃",
                 boss=324, water=(0, 1), used=(7, 7), gauge=(0, 0)),
    121480: both(0x9592c776, "关盘后确认神龙古水，才按道具键", hp=(48, 63), selected2="0x021B",
                 water=(0, 1), can_drink=True),
    121513: both(0xb28f3d73, "血赵云有五整格气，水已用完，选中物变成金珠", hp=(48, 63), gauge=(0, 5),
                 water=(0, 0), selected2="0x022A", boss=324),
    121909: both(0xa694b8b0, "黄盖剩三百一十六，血赵云下上加跳，发动子龙朱雀", hp=(48, 63), boss=316,
                 gauge=(0, 5)),
    121957: both(0xdade94ae, "先看第一轮耗气，保持脚线", hp=(48, 63), gauge=(0, 4), boss=306),
    122050: both(0x2c18e06e, "血条降到二百二十八，准备接下一次", hp=(48, 63), boss=228, gauge=(0, 4)),
    122153: both(0x1c216eeb, "黄盖剩一百五十九，比较不喝神龙古水的结果", hp=(48, 63), boss=159,
                 gauge=(0, 3)),
    122193: both(0x0fa87a8c, "盯住一百四十血的黄盖，别以为攻击结束", hp=(48, 63), boss=140),
    123012: both(0x95d7ded8, "普通孔明向左下前攻击，血赵云配合子龙朱雀", hp=(48, 63), boss=140,
                 gauge=(0, 2)),
    123109: both(0x71892c70, "黄盖还剩七十六血，先看队友站位", hp=(48, 63), boss=76),
    123216: both(0xb5d600c4, "黄盖只剩十三，继续收尾", hp=(48, 63), boss=13),
    123568: both(0x1d228718, "确认黄盖归零，马上离开火墙", hp=(48, 63), boss=0),
    123722: both(0xc4488a8e, "普通孔明先向上撤七十四帧再找食物", hp=(48, 63), boss=0),
    123882: both(0x8251cec1, "两人暂时未掉血，检查甲和曹仁余次", hp=(48, 63), armor=("0x026B", "0x027A"),
                 caoren=(0, 1)),
    123937: both(0xa9f8805f, "血赵云交出曹仁，普通孔明准备拾取", hp=(83, 63), caoren=(0, 1)),
    123996: both(0x89141277, "曹仁在地上，普通孔明已回四十血", hp=(88, 63), ground_caoren=1, caoren=(0, 0)),
    124119: both(0x70aba5db, "普通孔明收到曹仁一次，先看另外两将", hp=(88, 63), dun=(2, 0), he=(1, 0),
                 caoren=(1, 0), used=(8, 5)),
    124152: both(0xdcec1025, "军令状同时补三将，曹仁恢复到两次", hp=(88, 63), dun=(3, 0), he=(2, 0),
                 caoren=(2, 0), used=(8, 5)),
    124327: both(0x1813a891, "血赵云已经拿回曹仁，准备进大殿", hp=(88, 63), caoren=(0, 2), used=(7, 7)),
    124717: both(0x5274858f, "进入大殿，确认两席位置", hp=(88, 63), score=(20231800, 16271400), timer=99,
                 armor=("0x026B", "0x027A"), caoren=(0, 2)),
    126061: both(0x1bffcd40, "血赵云按道具键用刀兵策", hp=(88, 63), selected2="0x0227"),
    128019: both(0xf0efca9d, "普通孔明点攻击过对话，右边留给血赵云", hp=(88, 63), timer=67),
    129291: both(0xde00aef7, "两人移到左侧，避开追来的豹", hp=(88, 63), pos1=(170, 199), pos2=(162, 141)),
    129813: both(0x08ad4f90, "孙权登场，普通孔明向下，血赵云向上", hp=(88, 63), boss=1408, boss_name="孙权",
                 boss_width=1408),
    129971: both(0x2bf0b30e, "普通孔明换夏侯惇，血赵云先保留曹仁", hp=(88, 63), dun=(3, 0), caoren=(0, 2)),
    130640: both(0x5d480537, "画面显示十三连，孙权还剩一千二百零五", hp=(88, 63), hits=(13,), boss=1205,
                 form1="夏侯惇"),
    132420: both(0xd762d0e5, "准备第二次夏侯惇，另一席稍后换曹仁", hp=(88, 63), boss=942, dun=(2, 0),
                 caoren=(0, 2)),
    132969: both(0xe4e42c12, "夏侯惇和曹仁同时在场，各有一次余量", hp=(88, 63), form1="夏侯惇", form2="曹仁",
                 dun=(1, 0), caoren=(0, 1), boss=861),
    134207: both(0x934b14a3, "两席准备同时按道具键，末次用完留下两枚灰令", hp=(88, 63), dun=(1, 0),
                 caoren=(0, 1)),
    134372: both(0x44afcf5c, "两位降将都在，图标次数已归零", hp=(88, 63), form1="夏侯惇", form2="曹仁",
                 dun=(0, 0), caoren=(0, 0), boss=766),
    136412: both(0x828e3381, "两人分头离开上沿，别靠同一边", hp=(88, 63), boss=364, timer=34),
    138526: both(0xf4cb9a41, "孙权剩八十，注意最后一轮反击", hp=(88, 63), boss=80),
    138733: both(0xfa429945, "还剩一点血，等命中", hp=(88, 63), boss=1),
    138734: both(0x6615d100, "孙权血条已归零", hp=(88, 63), boss=0, score=(20701200, 16595200)),
    138907: both(0xbd15503d, "掉落分批出现，先把曹仁借给普通孔明", hp=(88, 63), spent1=((1, "0x0230"),),
                 spent2=((6, "0x023A"),), used=(7, 6)),
    138962: both(0xc90df422, "血赵云六格盘下选灰曹仁，跳跃加物品选择交出", hp=(88, 63),
                 spent2=((6, "0x023A"),)),
    138974: both(0x217451af, "曹仁已经离包，核对地面与背包", hp=(88, 63), ground_caoren=1, spent2=(),
                 used=(7, 5)),
    139067: both(0xaa0b25c3, "普通孔明第八格是灰曹仁，确认再拿军令状", hp=(88, 63),
                 spent1=((1, "0x0230"), (8, "0x023A")), used=(8, 5), dun=(0, 0), he=(2, 0), caoren=(0, 0)),
    139121: both(0xb1ebb307, "灰夏侯惇、灰曹仁和张郃都多一次", hp=(88, 63), caoren=(1, 0), dun=(1, 0),
                 he=(3, 0), used=(8, 6)),
    139232: both(0x94b34bbf, "秦皇宝甲在地上，普通孔明来捡", hp=(88, 63), armor_drop="0x026D",
                 armor=("0x026B", "0x027A")),
    139233: both(0xfa22d18e, "普通孔明穿秦皇宝甲，血赵云保留风神袍", hp=(88, 63),
                 armor=("0x026D", "0x027A"), armor_drop="0x026B"),
    139314: both(0xd92397ae, "血赵云吃食物回到一百零三血", hp=(88, 103), armor=("0x026D", "0x027A"),
                 score=(20701200, 16625200)),
    139326: both(0x34a926cd, "现在应交还曹仁，别让血赵云捡回明光铠", hp=(88, 103),
                 armor=("0x026D", "0x027A"), caoren=(1, 0), used=(8, 6)),
    139374: both(0xb7b7762c, "普通孔明选左上曹仁，朝左交还", hp=(88, 103), selected1="0x023A",
                 caoren=(1, 0)),
    139469: both(0xaf866a46, "血赵云收回一次，双方各占七格", hp=(88, 103), caoren=(0, 1), used=(7, 7),
                 armor=("0x026D", "0x027A")),
    139500: both(0xcc32970a, "按结算前总分记账", hp=(88, 103), score=(20701200, 16625200),
                 team_score=37326400),
    140744: both(0xcfdfa5b8, "奖励仍在变动", score=(20701200, 16625200), team_score=37326400),
    140810: both(0x92a26a4c, "奖励已到账，合计七千四百零一万六千四百", score=(38671000, 35345400),
                 team_score=74016400),
    141230: nj.mark(0xe19752a1, "第六章标题出现，先看画面"),
    141420: both(0xc767d4c4, "普通孔明穿秦皇宝甲，血赵云保留风神袍，核对命数", hp=(88, 103), chapter=6,
                 armor=("0x026D", "0x027A"), used=(7, 7), caoren=(0, 1), score=(38671000, 35345400),
                 team_score=74016400, timer=99),
}
CUES = (
    (START, "黄盖"),
    (116978, "夏侯惇与曹仁"),
    (121433, "神龙古水"),
    (123568, "黄盖归零"),
    (124152, "补将"),
    (124717, "大殿"),
    (129813, "孙权"),
    (130640, "十三连"),
    (138734, "孙权归零"),
    (139121, "补灰令"),
    (END, "第六章"),
)
GUIDE = (
    (START, "黄盖还有九百六十八血"),
    (116978, "曹仁正在场上，图标还有一次"),
    (121433, "七格盘向左找神龙古水"),
    (121513, "五整格气，下上加跳"),
    (123568, "先离开火墙"),
    (123937, "借出曹仁再取军令状"),
    (124327, "确认曹仁已交还"),
    (129813, "孙权登场，上下分开"),
    (130640, "十三连，血赵云保留曹仁"),
    (134207, "两席同时换将"),
    (138907, "先交出曹仁灰令"),
    (139121, "补完三将，普通孔明捡甲"),
    (139469, "看血赵云有没有拿回曹仁"),
    (END, "合计七千四百零一万六千四百"),
)
TRIALS = {
    121433: {
        "save": ([
            (4, 8, 256), (14, 8, 0), (10, 8, 16), (4, 8, 0), (4, 8, 256),
            (40, 8, 0), (21, 8, 8), (60, 0, 8), (15, 0, 0), (4, 8, 8),
            (4, 40, 132), (4, 160, 0), (32, 0, 0), (4, 8, 0), (4, 24, 0),
            (4, 144, 0), (73, 0, 0), (26, 4, 4), (5, 4, 16), (2, 8, 16),
            (2, 8, 8), (2, 24, 8), (2, 24, 132), (2, 144, 132), (2, 144, 0),
            (29, 0, 0), (4, 8, 0), (4, 40, 0), (4, 160, 0), (64, 0, 0),
            (27, 4, 16), (4, 4, 8), (4, 4, 132), (32, 4, 0), (101, 0, 0),
            (4, 4, 8), (4, 4, 132), (59, 4, 0), (36, 0, 0),
        ], "只去掉血赵云喝神龙古水的四帧道具键", {
            121480: both(0x9592c776, "同样选中了神龙古水", hp=(48, 63), selected2="0x021B", water=(0, 1)),
            121513: both(0xa06b9150, "仍有一瓶，但没有整格气", hp=(48, 63), gauge=(0, 0), water=(0, 1),
                         selected2="0x021B", boss=324),
            121909: both(0x59390a7b, "血赵云无法按原计划发动子龙朱雀", hp=(21, 52), boss=324, gauge=(0, 0)),
            122153: both(0x43a1c3a8, "相同后续输入下，两人都已低血", hp=(1, 9), boss=323, gauge=(0, 0),
                         water=(0, 1)),
        }),
    },
    123722: {
        "stay": ([
            (125, 0, 0), (4, 16, 256), (23, 16, 0), (8, 0, 0),
        ], "黄盖归零后不向上走", {
            123882: both(0x110ba714, "普通孔明在火墙内少了两血", hp=(46, 63), armor=("0x026B", "0x027A")),
        }),
    },
    138907: {
        "keep": ([
            (21, 4, 4), (4, 0, 256), (14, 0, 0), (12, 0, 8), (84, 0, 0),
            (7, 36, 16), (4, 64, 16), (23, 0, 16), (6, 16, 16), (10, 16, 8),
            (4, 16, 64), (7, 16, 0), (4, 64, 0), (59, 0, 0), (7, 32, 20),
            (4, 32, 64), (25, 32, 0), (4, 32, 64), (3, 32, 0), (7, 4, 0),
            (4, 64, 0), (11, 0, 0), (4, 0, 64), (10, 0, 0), (9, 16, 0),
            (6, 0, 0), (13, 0, 16), (4, 0, 64), (49, 0, 0),
        ], "仅省血赵云借出曹仁的跳跃加物品选择", {
            139067: both(0x9abf6660, "灰曹仁仍然留在血赵云手中", hp=(88, 63), used=(7, 6),
                         spent2=((6, "0x023A"),)),
            139121: both(0x490237ee, "只有夏侯惇和张郃补上，曹仁仍然零次", hp=(88, 63), caoren=(0, 0),
                         dun=(1, 0), he=(3, 0), spent2=((6, "0x023A"),)),
            139326: both(0xd5ac6654, "位置改变，误换回明光铠，还没吃到食物", hp=(88, 63),
                         armor=("0x026D", "0x026B"), caoren=(0, 0), used=(7, 6)),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 115930 or windcoat.CHECKS[START].crc != 0x2e7b3742:
        raise ValueError("需要黄盖战穿上风神袍之后")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, windcoat.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = windcoat.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class WuhallViewer(windcoat.WindcoatViewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "包括喝水、避火和借将对照")


def main(argv=None):
    try:
        args = _args(argv)
        cues = (windcoat.lumeng.wu.CUES[:-1]
                + windcoat.lumeng.CUES[:-1]
                + windcoat.CUES[:-1] + CUES)
        wei._run_lesson(args, "黄盖战神龙古水、孙权战与交还曹仁", END, cues, WuhallViewer,
                        play, args.compare, "看手持和两人的血量，不要把角色出招和道具弄混")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
