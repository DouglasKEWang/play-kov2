"""大陆 M204，吴线油江古墓、左慈、青龙神器、交还曹仁与三熊。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, wumount
else:
    import continuation, wumount

nj, wei, zh = wumount.nj, wumount.wei, wumount.zh
START, END = wumount.END, 166598
LOG = Path(__file__).with_name("wucrane.json")
both = wumount.both

CHECKS = {
    157041: both(0xd40f76ea, "两人走左上，先避开滚锤", hp=(104, 112), chapter=6, pos1=(35, 152),
                 pos2=(45, 152)),
    157895: both(0x3e5aac51, "普通孔明掩护血赵云向右取物", hp=(104, 112), chapter=6, used=(8, 7),
                 herb=(2, 0)),
    157946: both(0x1bb6b1e1, "血赵云收到薤叶芸香，两人各占八格", hp=(104, 112), chapter=6, herb=(2, 1),
                 used=(8, 8)),
    158140: both(0x0234f154, "电像前同时往下走四十九帧", hp=(104, 112), chapter=6, pos1=(34, 152),
                 pos2=(145, 152), armor=("0x026D", "0x027A")),
    158189: both(0xd0ba5a82, "向右起步、松手、再向右冲", hp=(104, 112), chapter=6, pos1=(37, 193),
                 pos2=(154, 214)),
    158298: both(0xeb5d619a, "两席过电像仍有一百零四与一百一十二血", hp=(104, 112), chapter=6,
                 pos1=(277, 194), pos2=(423, 214)),
    158407: both(0xe6284d8d, "血赵云用左下选铁莲花", hp=(104, 112), chapter=6, selected2="0x022D",
                 lotus=(0, 1)),
    158514: both(0x2a810871, "落地后等二十一帧，不要急着投", hp=(104, 112), chapter=6, selected2="0x022D",
                 lotus=(0, 1), team_score=74965700),
    158540: both(0x4fe55c98, "血赵云向左五帧再投铁莲花", hp=(104, 112), chapter=6, selected2="0x022D",
                 lotus=(0, 1), team_score=74965700),
    158559: both(0x36d551ce, "铁莲花已消耗，当前物品变为曹仁", hp=(104, 112), chapter=6,
                 selected2="0x023A", lotus=(0, 0), caoren=(0, 1)),
    158646: both(0x322bb9a5, "两席保血，团队多一千二百分", hp=(104, 112), chapter=6, team_score=74966900),
    159574: both(0x96539f8b, "先看普通孔明面向，准备用落雷术", hp=(104, 112), chapter=6, gauge=(1, 0),
                 team_score=74996900),
    159593: both(0x0da1ad45, "普通孔明仍面右，左四帧再右加跳四帧", hp=(104, 112), chapter=6, gauge=(1, 0),
                 pos1=(None, None), team_score=74996900),
    159731: both(0x5093db71, "落雷术后团队增加六万五千六百，保住两席血量", hp=(104, 112), chapter=6,
                 gauge=(0, 0), team_score=75062500),
    159854: both(0xd10c1ea4, "普通孔明取火焰弹后准备开盘", hp=(104, 112), chapter=6, fire=(6, 0),
                 water=(1, 0), used=(8, 7)),
    159907: both(0xe3ac5d33, "八格盘向左上选到神龙古水再喝", hp=(104, 112), chapter=6, selected1="0x021B",
                 water=(1, 0), used=(8, 7), gauge=(0, 0), boss=704),
    159919: both(0x57c7c9eb, "神龙古水只补普通孔明，选中物回到夏侯惇", hp=(104, 112), chapter=6,
                 selected1="0x0230", water=(0, 0), gauge=(5, 0)),
    159936: both(0xb7cb0f8f, "左慈仍满血，血赵云没有整格气", hp=(104, 112), chapter=6, gauge=(5, 0),
                 boss=704, blue=(1, 0)),
    160804: both(0x3672ee3d, "观察首领是否下降再交追击", hp=(104, 112), chapter=6, gauge=(2, 0), boss=490),
    161534: both(0x4baba51d, "左慈还有二百八十四，普通孔明准备用青龙神器", hp=(104, 112), chapter=6,
                 blue=(1, 0), used=(7, 7), gauge=(0, 0), boss=284),
    161586: both(0x24b6850c, "普通孔明左选青龙神器，血赵云向下让开", hp=(104, 112), chapter=6, blue=(1, 0),
                 selected1="0x0212", gauge=(0, 0), boss=284),
    161590: both(0xc2b2139f, "两人同时有五整格，计时结束前用掉", hp=(104, 112), chapter=6, blue=(0, 0),
                 gauge=(5, 5), boss=284),
    161707: both(0xba021958, "锁定同一位置，比较使用与留存青龙神器", hp=(104, 112), chapter=6,
                 gauge=(5, 5), blue=(0, 0), boss=284),
    162373: both(0x51f341d9, "左慈归零，青龙神器还有效", hp=(104, 112), chapter=6, gauge=(5, 5), boss=0,
                 team_score=75153300),
    162648: both(0xcae3cbf8, "两席尚有满气效果", hp=(104, 112), chapter=6, gauge=(5, 5)),
    162649: both(0xb80baf55, "两席同时清零，不可把满气算到下一战", hp=(104, 112), chapter=6, gauge=(0, 0)),
    162679: both(0xad78ddc2, "借出的是还剩一次的曹仁令，先看归属", hp=(104, 112), chapter=6, caoren=(0, 1),
                 dun=(1, 0), he=(1, 0), used=(6, 7)),
    162728: both(0xa01df114, "血赵云向左交令，普通孔明留一个位置", hp=(104, 112), chapter=6, caoren=(0, 1),
                 used=(6, 7)),
    162838: both(0x8e0daa18, "普通孔明接到曹仁", hp=(104, 112), chapter=6, caoren=(1, 0), used=(7, 6)),
    162942: both(0x867d7501, "普通孔明捡铁莲花，确认三将同席", hp=(104, 112), chapter=6, caoren=(1, 0),
                 dun=(1, 0), he=(1, 0), lotus=(1, 0), used=(8, 6)),
    162966: both(0x82911d56, "军令状让三将各增加一次", hp=(104, 112), chapter=6, caoren=(2, 0), dun=(2, 0),
                 he=(2, 0)),
    163010: both(0x022dc65a, "确认夏侯惇、张郃和曹仁都剩两次", hp=(104, 112), chapter=6, caoren=(2, 0),
                 dun=(2, 0), he=(2, 0), used=(8, 6)),
    163076: both(0x22c5d100, "普通孔明向右还令，先确认选中曹仁", hp=(104, 112), chapter=6, caoren=(2, 0),
                 selected1="0x023A", used=(8, 6)),
    163203: both(0x294343c4, "血赵云收回有两次的曹仁", hp=(104, 112), chapter=6, caoren=(0, 2),
                 smoke=(0, 7), used=(7, 7)),
    163269: both(0xa051c1e8, "普通孔明补至一百一十二血，两人都保住命数", hp=(112, 112), chapter=6,
                 armor=("0x026D", "0x027A"), team_score=75191300),
    163540: both(0x23e205e2, "右门前向上挪位再右冲，准备打三熊", hp=(112, 112), chapter=6,
                 team_score=75191300, weapon1="0x0262", weapon2="0x0243"),
    164400: both(0x317d0ecd, "最后一笔连击分到账，等最后一只熊离场", hp=(112, 112), chapter=6,
                 team_score=75406500, score=(39484600, 35921900)),
    164513: both(0x1a8357ac, "先留在原地看左慈，不急着到右边", hp=(112, 112), chapter=6,
                 team_score=75406500, medallion=0),
    164651: both(0xccef264c, "仙鹤飞过上方，注意区分脚线与画面高度", hp=(112, 112), chapter=6, medallion=0,
                 team_score=75406500),
    164992: both(0x2edce482, "本次未见再战金牌，两席向右冲", hp=(112, 112), chapter=6, medallion=0,
                 score=(39484600, 35921900), team_score=75406500),
    165111: both(0x1a546da3, "记录没有拾牌的队分", hp=(112, 112), chapter=6, medallion=0,
                 team_score=75406500),
    165579: nj.mark(0x92ffbe76, "落雷演出，地面未确认新物品"),
    166244: nj.mark(0x2031430b, "等演出结束再认血条"),
    166454: both(0xdc728c8a, "双首领血条出现前一帧", hp=(112, 112), chapter=6, boss=None, second_hp=None,
                 team_score=75406500),
    166455: both(0xd62873c1, "画面还没画出双血条，保持距离等首领入场", hp=(112, 112), chapter=6, section=8,
                 armor=("0x026D", "0x027A")),
    166475: both(0x91709e3d, "画面和状态都能确认下方孙权、上方曹操各七百零四", hp=(112, 112), chapter=6,
                 boss=704, second_hp=704, boss_name="孙权", second_name="曹操"),
    166598: both(0xede8e6d1, "进双首领战，两席各一百一十二血，命数各二", hp=(112, 112), chapter=6,
                 boss=704, second_hp=704, timer=96, team_score=75406500, armor=("0x026D", "0x027A")),
}
CUES = (
    (START, "古墓"),
    (158140, "电像"),
    (158514, "铁莲花"),
    (159574, "落雷术"),
    (159907, "神龙古水"),
    (161534, "青龙神器"),
    (162373, "左慈归零"),
    (162679, "交还曹仁"),
    (163540, "三熊"),
    (164651, "仙鹤"),
    (END, "双首领"),
)
GUIDE = (
    (START, "两人先走左上避滚锤"),
    (157946, "血赵云拿到薤叶芸香"),
    (158140, "两席同时向下四十九帧"),
    (158540, "血赵云朝左投铁莲花"),
    (159593, "普通孔明面右，用左右加跳"),
    (159907, "普通孔明自己喝神龙古水"),
    (161534, "左慈剩二百八十四"),
    (161590, "青龙神器补两人"),
    (162373, "左慈已经归零"),
    (162649, "满气结束，两人都归零"),
    (162728, "先交出还能用一次的曹仁"),
    (162966, "同席三将各有两次"),
    (163203, "血赵云取回令牌"),
    (163540, "打完三熊先停步"),
    (164651, "合计七千五百四十万六千五百，未见金牌"),
    (166475, "画面已能核对两条满血"),
    (END, "两席满血，准备夹击孙权与曹操"),
)
TRIALS = {
    158140: {
        "upper": ([
            (49, 0, 0), (4, 32, 32), (4, 0, 0), (74, 32, 32), (17, 32, 0),
            (10, 0, 0),
        ], "把下移四十九帧改为静候", {
            158189: both(0x3bce7abc, "留在原脚线", hp=(104, 112), chapter=6, pos1=(34, 152),
                         pos2=(145, 152)),
            158298: both(0x32865d97, "血赵云碰电，剩一百零三血", hp=(104, 103), chapter=6, pos2=(80, 150)),
        }),
    },
    158514: {
        "keep": ([
            (17, 8, 0), (4, 24, 0), (4, 80, 16), (1, 0, 16), (31, 0, 0),
            (4, 8, 0), (4, 40, 0), (4, 96, 0), (39, 0, 0), (4, 8, 0),
            (4, 24, 0), (4, 80, 0), (12, 0, 0),
        ], "只省血赵云投铁莲花的四帧道具键", {
            158540: both(0x4fe55c98, "铁莲花仍选中", hp=(104, 112), chapter=6, selected2="0x022D",
                         lotus=(0, 1), team_score=74965700),
            158559: both(0xa9360b45, "没有消耗", hp=(104, 112), chapter=6, lotus=(0, 1)),
            158646: both(0xbbe28fe1, "血赵云剩一百零二，少赚一千二百", hp=(104, 102), chapter=6,
                         team_score=74965700, lotus=(0, 1)),
        }),
    },
    159574: {
        "reverse": ([
            (19, 0, 4), (4, 32, 4), (4, 144, 4), (34, 0, 4), (4, 0, 8),
            (4, 0, 68), (16, 0, 0), (4, 0, 72), (68, 0, 0),
        ], "只把落雷术输入的左右镜像", {
            159593: both(0x0da1ad45, "血量和整格气同起点", hp=(104, 112), chapter=6, gauge=(1, 0),
                         team_score=74996900),
            159601: both(0xc2fcaa5d, "方向不同，检查耗气", hp=(104, 112), chapter=6, gauge=(1, 0)),
            159731: both(0x43e770e5, "普通孔明剩七十七血，未出现同样得分", hp=(77, 112), chapter=6,
                         gauge=(1, 0), team_score=74996900),
        }),
    },
    161534: {
        "save": ([
            (4, 256, 8), (14, 0, 8), (12, 16, 8), (4, 0, 8), (4, 256, 8),
            (16, 0, 8), (4, 0, 16), (4, 0, 0), (44, 0, 16), (67, 0, 0),
        ], "不按四帧道具键，保留青龙神器", {
            161586: both(0x24b6850c, "选中图标一致", hp=(104, 112), chapter=6, selected1="0x0212",
                         blue=(1, 0)),
            161590: both(0x96145e24, "两席均没有满气", hp=(104, 112), chapter=6, blue=(1, 0), gauge=(0, 0)),
            161707: both(0xf2330b17, "左慈仍剩二百八十四，保住青龙神器", hp=(104, 112), chapter=6,
                         gauge=(0, 0), blue=(1, 0), boss=284),
        }),
    },
    161707: {
        "idle": ([
            (869, 0, 0),
        ], "使用青龙神器后两人一直松手", {
            162512: both(0x920c7ef6, "两人仍显示满气，左慈还在", hp=(69, 100), chapter=6, gauge=(5, 5),
                         boss=284),
            162513: both(0xace0b2b1, "两人都没出招，仍在同一帧清零", hp=(69, 100), chapter=6, gauge=(0, 0),
                         boss=284),
            162576: both(0xc59a15d2, "原有的气也没有自动回来", hp=(69, 100), chapter=6, gauge=(0, 0),
                         boss=284),
        }),
    },
    162679: {
        "own": ([
            (23, 32, 4), (2, 32, 16), (24, 0, 16), (48, 0, 0), (5, 0, 8),
            (7, 0, 32), (4, 0, 64), (19, 0, 0), (7, 4, 4), (3, 64, 4),
            (1, 64, 32), (15, 0, 32), (4, 0, 64), (27, 0, 0), (11, 8, 24),
            (11, 16, 24), (4, 16, 64), (4, 64, 0), (28, 0, 0), (4, 4, 0),
            (3, 4, 16), (1, 16, 16), (4, 16, 0), (4, 16, 16), (4, 64, 16),
            (16, 0, 16), (48, 0, 0),
        ], "只跳过血赵云交出亮曹仁令的四帧输入", {
            162838: both(0x0fc9c9fc, "曹仁仍在血赵云手里", hp=(104, 112), chapter=6, caoren=(0, 1),
                         used=(6, 7)),
            162966: both(0x7972fa7d, "普通孔明只补到自己的两将", hp=(104, 112), chapter=6, caoren=(0, 1),
                         he=(2, 0), dun=(2, 0)),
            163010: both(0x6ad3dcd6, "血赵云的曹仁还剩一次", hp=(104, 112), chapter=6, caoren=(0, 1),
                         dun=(2, 0), he=(2, 0), used=(7, 7)),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 156888 or wumount.CHECKS[START].crc != 0xcc3ea591:
        raise ValueError("需要吴线从油江船转入古墓")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, wumount.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = wumount.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class WucraneViewer(wumount.WumountViewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "包括电像、铁莲花、落雷术、青龙神器与曹仁令对照")


def main(argv=None):
    try:
        args = _args(argv)
        cues = (wumount.wuhall.windcoat.lumeng.wu.CUES[:-1]
                + wumount.wuhall.windcoat.lumeng.CUES[:-1]
                + wumount.wuhall.windcoat.CUES[:-1]
                + wumount.wuhall.CUES[:-1]
                + wumount.CUES[:-1] + CUES)
        wei._run_lesson(args, "双人通过电像、青龙神器与军令状", END, cues, WucraneViewer,
                        play, args.compare, "先看朝向、选中图标和队友的气，不在演出中盲按")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
