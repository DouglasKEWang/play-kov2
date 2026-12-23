"""大陆 M204，吴线城后进入第六章，比较双武器与换甲，保住神龙古水。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, wuhall
else:
    import continuation, wuhall

nj, wei, zh = wuhall.nj, wuhall.wei, wuhall.zh
START, END = wuhall.END, 156888
LOG = Path(__file__).with_name("wumount.json")
both = wuhall.both

CHECKS = {
    143076: both(0x52f68a0d, "先分开两席，红缨梨花枪留在手里", hp=(88, 103), chapter=6, gauge=(1, 0),
                 armor=("0x026D", "0x027A"), score=(38708100, 35370200)),
    143607: both(0x214cfb07, "先核对剩余血量与气", hp=(88, 103), chapter=6, gauge=(0, 0),
                 team_score=74096200),
    144278: both(0x5456d930, "普通孔明还没补血，血赵云保留一格气", hp=(88, 103), chapter=6, gauge=(0, 1)),
    144307: both(0xa4389c80, "普通孔明从八十八补到一百零四", hp=(104, 103), chapter=6, gauge=(0, 1),
                 armor=("0x026D", "0x027A")),
    144909: both(0x55bbc4ff, "孟优登场，血赵云手持红缨梨花枪，真方天画戟在背包", hp=(104, 103), chapter=6,
                 boss=704, armor=("0x026D", "0x027A"), weapon2="0x0243", halberd=(0, 1), gauge=(0, 1)),
    144958: both(0xdb4c3d8a, "血赵云准备召曹仁", hp=(104, 103), chapter=6, boss=704, gauge=(0, 1),
                 caoren=(0, 1)),
    145078: both(0xbdd1b5d0, "曹仁已在场，令的次数要看退场前后", hp=(104, 103), chapter=6, form2="曹仁",
                 caoren=(0, 0), boss=704),
    145220: both(0x6bb01fd1, "普通孔明一侧也检查出场形态", hp=(104, 103), chapter=6, form1="夏侯惇",
                 form2="曹仁", dun=(0, 0)),
    147350: both(0xff0bd0e2, "第一次召张郃已扣次", hp=(104, 103), chapter=6, he=(2, 0), form1="张郃",
                 boss=434, weapon2="0x0243"),
    148623: both(0x1f9e87eb, "孟优剩三百零七，张郃还剩一次", hp=(104, 103), chapter=6, he=(1, 0), boss=307,
                 militia=(0, 1), turtle=(0, 1)),
    148708: both(0x4d3e8164, "开盘前留玄武神器给后续战斗", hp=(104, 103), chapter=6, militia=(0, 1),
                 turtle=(0, 1), gauge=(0, 1), team_score=74471100, boss=307),
    148736: both(0xda16b8b7, "选中民兵策，核对道具图标", hp=(104, 103), chapter=6, selected2="0x0218",
                 militia=(0, 1), turtle=(0, 1)),
    148775: both(0x898caec9, "民兵策用完，玄武神器还在", hp=(104, 103), chapter=6, militia=(0, 0),
                 turtle=(0, 1), boss=306),
    148969: both(0xc34993b3, "孟优还有二百六十五，记录民兵策这一段的合计分", hp=(104, 103), chapter=6,
                 boss=265, team_score=74552100),
    149432: both(0x65928035, "召张郃前核对还剩几次", hp=(104, 103), chapter=6, he=(1, 0), form1=None,
                 boss=161),
    149564: both(0xb7212263, "张郃已扣最后一次，记住灰令", hp=(104, 103), chapter=6, he=(0, 0), form1="张郃",
                 boss=151, spent1=((1, "0x0230"), (4, "0x0233")), gauge=(0, 0)),
    150118: both(0x16cf27e0, "孟优血条归零", hp=(104, 103), chapter=6, boss=0, team_score=74671600),
    150360: both(0xd2e0f2ec, "张郃退场，先盘点两席的灰令", hp=(104, 103), chapter=6, form1="张郃",
                 spent1=((1, "0x0230"), (4, "0x0233")), spent2=((6, "0x023A"),)),
    150426: both(0x46631ec4, "血赵云准备交出曹仁", hp=(104, 103), chapter=6, caoren=(0, 0),
                 spent2=((6, "0x023A"),), used=(7, 6)),
    150539: both(0x3f16fc70, "普通孔明第八格接到灰曹仁，先别拿军令状", hp=(104, 112), chapter=6,
                 spent1=((1, "0x0230"), (4, "0x0233"), (8, "0x023A")), spent2=(), used=(8, 5)),
    150619: both(0x882f993a, "第二盏七星灯与铁莲花入袋", hp=(104, 112), chapter=6, lamp=(2, 0),
                 lotus=(0, 1), used=(8, 6)),
    150665: both(0x18b8c489, "一张军令状前先看三个灰令，蛮王藤甲在地上", hp=(104, 112), chapter=6,
                 spent1=((1, "0x0230"), (4, "0x0233"), (8, "0x023A")), armor_drop="0x026F"),
    150690: both(0x6039fe57, "夏侯惇、张郃和曹仁都补到一次", hp=(104, 112), chapter=6, dun=(1, 0),
                 he=(1, 0), caoren=(1, 0), spent1=()),
    150776: both(0x2fa9ef5f, "要留秦皇宝甲就先移开，别在蛮王藤甲上点攻击", hp=(104, 112), chapter=6,
                 armor=("0x026D", "0x027A"), armor_drop="0x026F", caoren=(1, 0)),
    150875: both(0x9624e19f, "先等曹仁落地，接手者看令牌", hp=(104, 112), chapter=6, caoren=(0, 0),
                 ground_caoren=1, armor=("0x026D", "0x027A")),
    150963: both(0xacc7d245, "血赵云收回亮曹仁，两人各占七格", hp=(104, 112), chapter=6, caoren=(0, 1),
                 armor=("0x026D", "0x027A"), used=(7, 7)),
    151379: both(0xa7bbb565, "登上油江船，准备分侧清兵", hp=(104, 112), chapter=6, used=(7, 7),
                 armor=("0x026D", "0x027A"), team_score=74706600),
    154600: both(0xbbdd7194, "保住第八格，等持铲兵倒下", hp=(104, 112), chapter=6, used=(7, 7),
                 water=(0, 0), timer=33),
    156025: both(0xa7eee090, "普通孔明七格，神龙古水尚未入袋", hp=(104, 112), chapter=6, used=(7, 7),
                 water=(0, 0)),
    156154: both(0x482a0185, "普通孔明找右侧神龙古水，先向上走九帧", hp=(104, 112), chapter=6,
                 pos1=(315, 188), water=(0, 0), used=(7, 7)),
    156163: both(0x4a3fdd77, "停步点攻击四帧", hp=(104, 112), chapter=6, pos1=(316, 175), water=(0, 0)),
    156190: both(0x2ae515c9, "第八格拿到神龙古水，暂时不要喝", hp=(104, 112), chapter=6, used=(8, 7),
                 water=(1, 0)),
    156610: both(0xce2dc926, "箭头出现，向左上靠中再上行", hp=(104, 112), chapter=6, timer=10,
                 team_score=74896800),
    156888: both(0xcc3ea591, "古墓开场，两席各剩两命，普通孔明保留神龙古水", hp=(104, 112), chapter=6,
                 water=(1, 0), armor=("0x026D", "0x027A"), team_score=74896800, timer=99),
}
CUES = (
    (START, "城后第六章"),
    (144909, "孟优"),
    (148708, "民兵策"),
    (150118, "孟优归零"),
    (150665, "军令状"),
    (150776, "蛮王藤甲"),
    (151379, "油江船"),
    (156154, "神龙古水"),
    (END, "古墓入口"),
)
GUIDE = (
    (START, "孔明秦皇宝甲、血赵云风神袍"),
    (144278, "普通孔明先吃食物"),
    (144909, "红缨梨花枪对照真方天画戟"),
    (147350, "张郃还剩两次"),
    (148708, "先用民兵策，保留玄武神器"),
    (150118, "孟优归零，别急着捡白牌"),
    (150539, "先把曹仁灰令借给普通孔明"),
    (150665, "夏侯惇、张郃和曹仁都在一席"),
    (150776, "秦皇宝甲或蛮王藤甲"),
    (150963, "把曹仁交回去"),
    (151379, "油江船留一空格"),
    (156154, "普通孔明向上九帧再捡神龙古水"),
    (END, "过滚锤前核对两人实血"),
)
TRIALS = {
    144909: {
        "pear28b": ([
            (4, 8, 256), (13, 8, 0), (11, 8, 32), (4, 8, 0), (4, 8, 256),
            (39, 8, 0), (70, 0, 0), (4, 0, 8), (4, 0, 132), (16, 0, 0),
        ], "保留红缨梨花枪再试下上加跳", {
            144958: both(0x532c590a, "红缨梨花枪在手，第三格选中真方天画戟", hp=(104, 103), chapter=6,
                         selected2="0x025C", weapon2="0x0243", halberd=(0, 1), gauge=(0, 1)),
            145054: both(0x88013561, "红缨梨花枪组，两席同站位，核对备用武器", hp=(104, 103), chapter=6,
                         pear=(0, 0), halberd=(0, 1), selected2="0x025C", gauge=(0, 1), pos2=(423, 157)),
            145078: both(0x64bf42a4, "下上加跳后比较整格气和孟优血条，起手不等于命中", hp=(104, 103),
                         chapter=6, gauge=(0, 0), boss=704, pos2=(None, None), pear=(0, 0), halberd=(0, 1)),
        }),
        "halberd28b": ([
            (4, 8, 256), (13, 8, 0), (11, 8, 32), (4, 8, 0), (4, 8, 256),
            (13, 8, 0), (4, 8, 512), (22, 8, 0), (70, 0, 0), (4, 0, 8),
            (4, 0, 132), (16, 0, 0),
        ], "四帧道具键换真方天画戟再试下上加跳", {
            144958: both(0x532c590a, "红缨梨花枪在手，第三格选中真方天画戟", hp=(104, 103), chapter=6,
                         selected2="0x025C", weapon2="0x0243", halberd=(0, 1), gauge=(0, 1)),
            145054: both(0xff23e6e0, "真方天画戟组，两席同站位，核对备用武器", hp=(104, 103), chapter=6,
                         pear=(0, 1), halberd=(0, 0), selected2="0x0243", gauge=(0, 1), pos2=(423, 157)),
            145078: both(0x8f6d46d6, "下上加跳后比较整格气和孟优血条，起手不等于命中", hp=(104, 103),
                         chapter=6, gauge=(0, 1), boss=704, pos2=(423, 161), pear=(0, 1), halberd=(0, 0)),
        }),
        "pear46b": ([
            (4, 8, 256), (13, 8, 0), (11, 8, 32), (4, 8, 0), (4, 8, 256),
            (39, 8, 0), (70, 0, 0), (4, 0, 16), (4, 0, 160), (16, 0, 0),
        ], "保留红缨梨花枪再试左右加跳", {
            144958: both(0x532c590a, "红缨梨花枪在手，第三格选中真方天画戟", hp=(104, 103), chapter=6,
                         selected2="0x025C", weapon2="0x0243", halberd=(0, 1), gauge=(0, 1)),
            145054: both(0x88013561, "红缨梨花枪组，两席同站位，核对备用武器", hp=(104, 103), chapter=6,
                         pear=(0, 0), halberd=(0, 1), selected2="0x025C", gauge=(0, 1), pos2=(423, 157)),
            145078: both(0xfdf2a238, "左右加跳后比较整格气和孟优血条，起手不等于命中", hp=(104, 103),
                         chapter=6, gauge=(0, 0), boss=704, pos2=(None, None), pear=(0, 0), halberd=(0, 1)),
        }),
        "halberd46b": ([
            (4, 8, 256), (13, 8, 0), (11, 8, 32), (4, 8, 0), (4, 8, 256),
            (13, 8, 0), (4, 8, 512), (22, 8, 0), (70, 0, 0), (4, 0, 16),
            (4, 0, 160), (16, 0, 0),
        ], "四帧道具键换真方天画戟再试左右加跳", {
            144958: both(0x532c590a, "红缨梨花枪在手，第三格选中真方天画戟", hp=(104, 103), chapter=6,
                         selected2="0x025C", weapon2="0x0243", halberd=(0, 1), gauge=(0, 1)),
            145054: both(0xff23e6e0, "真方天画戟组，两席同站位，核对备用武器", hp=(104, 103), chapter=6,
                         pear=(0, 1), halberd=(0, 0), selected2="0x0243", gauge=(0, 1), pos2=(423, 157)),
            145078: both(0xa48058e5, "左右加跳后比较整格气和孟优血条，起手不等于命中", hp=(104, 103),
                         chapter=6, gauge=(0, 1), boss=704, pos2=(423, 157), pear=(0, 1), halberd=(0, 0)),
        }),
        "pear28a": ([
            (4, 8, 256), (13, 8, 0), (11, 8, 32), (4, 8, 0), (4, 8, 256),
            (39, 8, 0), (70, 0, 0), (4, 0, 8), (4, 0, 68), (16, 0, 0),
        ], "保留红缨梨花枪再试下上加攻击", {
            144958: both(0x532c590a, "红缨梨花枪在手，第三格选中真方天画戟", hp=(104, 103), chapter=6,
                         selected2="0x025C", weapon2="0x0243", halberd=(0, 1), gauge=(0, 1)),
            145054: both(0x88013561, "红缨梨花枪组，两席同站位，核对备用武器", hp=(104, 103), chapter=6,
                         pear=(0, 0), halberd=(0, 1), selected2="0x025C", gauge=(0, 1), pos2=(423, 157)),
            145078: both(0x7554c366, "下上加攻击后比较整格气和孟优血条，起手不等于命中", hp=(104, 103),
                         chapter=6, gauge=(0, 1), boss=704, pos2=(423, 165), pear=(0, 0), halberd=(0, 1)),
        }),
        "halberd28a": ([
            (4, 8, 256), (13, 8, 0), (11, 8, 32), (4, 8, 0), (4, 8, 256),
            (13, 8, 0), (4, 8, 512), (22, 8, 0), (70, 0, 0), (4, 0, 8),
            (4, 0, 68), (16, 0, 0),
        ], "四帧道具键换真方天画戟再试下上加攻击", {
            144958: both(0x532c590a, "红缨梨花枪在手，第三格选中真方天画戟", hp=(104, 103), chapter=6,
                         selected2="0x025C", weapon2="0x0243", halberd=(0, 1), gauge=(0, 1)),
            145054: both(0xff23e6e0, "真方天画戟组，两席同站位，核对备用武器", hp=(104, 103), chapter=6,
                         pear=(0, 1), halberd=(0, 0), selected2="0x0243", gauge=(0, 1), pos2=(423, 157)),
            145078: both(0xbef521f5, "下上加攻击后比较整格气和孟优血条，起手不等于命中", hp=(104, 103),
                         chapter=6, gauge=(0, 1), boss=704, pos2=(423, 165), pear=(0, 1), halberd=(0, 0)),
        }),
        "pear214a": ([
            (4, 8, 256), (13, 8, 0), (11, 8, 32), (4, 8, 0), (4, 8, 256),
            (39, 8, 0), (70, 0, 0), (4, 0, 8), (4, 0, 24), (4, 0, 80),
            (12, 0, 0),
        ], "保留红缨梨花枪再试向左下前加攻击", {
            144958: both(0x532c590a, "红缨梨花枪在手，第三格选中真方天画戟", hp=(104, 103), chapter=6,
                         selected2="0x025C", weapon2="0x0243", halberd=(0, 1), gauge=(0, 1)),
            145054: both(0x88013561, "红缨梨花枪组，两席同站位，核对备用武器", hp=(104, 103), chapter=6,
                         pear=(0, 0), halberd=(0, 1), selected2="0x025C", gauge=(0, 1), pos2=(423, 157)),
            145078: both(0xae7ed080, "向左下前加攻击后比较整格气和孟优血条，起手不等于命中",
                         hp=(104, 103), chapter=6, gauge=(0, 1), boss=704, pos2=(369, 165), pear=(0, 0),
                         halberd=(0, 1)),
        }),
        "halberd214a": ([
            (4, 8, 256), (13, 8, 0), (11, 8, 32), (4, 8, 0), (4, 8, 256),
            (13, 8, 0), (4, 8, 512), (22, 8, 0), (70, 0, 0), (4, 0, 8),
            (4, 0, 24), (4, 0, 80), (12, 0, 0),
        ], "四帧道具键换真方天画戟再试向左下前加攻击", {
            144958: both(0x532c590a, "红缨梨花枪在手，第三格选中真方天画戟", hp=(104, 103), chapter=6,
                         selected2="0x025C", weapon2="0x0243", halberd=(0, 1), gauge=(0, 1)),
            145054: both(0xff23e6e0, "真方天画戟组，两席同站位，核对备用武器", hp=(104, 103), chapter=6,
                         pear=(0, 1), halberd=(0, 0), selected2="0x0243", gauge=(0, 1), pos2=(423, 157)),
            145078: both(0xbbdbee82, "向左下前加攻击后比较整格气和孟优血条，起手不等于命中",
                         hp=(104, 103), chapter=6, gauge=(0, 1), boss=704, pos2=(369, 165), pear=(0, 1),
                         halberd=(0, 0)),
        }),
    },
    148708: {
        "turtle": ([
            (4, 8, 256), (14, 8, 0), (12, 8, 40), (4, 8, 0), (3, 8, 256),
            (1, 40, 256), (3, 40, 0), (4, 160, 0), (7, 0, 0), (4, 0, 512),
            (27, 0, 0), (4, 8, 0), (4, 40, 0), (4, 160, 16), (4, 0, 0),
            (28, 0, 16), (4, 8, 80), (4, 40, 0), (4, 160, 0), (8, 4, 0),
            (4, 4, 8), (4, 4, 68), (59, 4, 0), (47, 0, 0),
        ], "改开盘方向，使用玄武神器对照民兵策", {
            148736: both(0x239516c6, "向右下选玄武神器", hp=(104, 103), chapter=6, selected2="0x0215",
                         militia=(0, 1), turtle=(0, 1)),
            148775: both(0x09b93ab7, "玄武神器消耗，民兵策还在", hp=(104, 103), chapter=6, militia=(0, 1),
                         turtle=(0, 0), boss=307),
            148969: both(0x0a857aee, "孟优仍三百零七，记分不同", hp=(104, 103), chapter=6,
                         team_score=74471100, boss=307),
        }),
    },
    150776: {
        "vine": ([
            (10, 4, 36), (3, 4, 0), (4, 64, 0), (24, 0, 0), (4, 256, 0),
            (13, 0, 0), (13, 20, 0), (4, 0, 0), (4, 384, 0), (66, 0, 0),
            (4, 0, 64), (38, 0, 0),
        ], "移动后只加普通孔明点攻击四帧", {
            150789: both(0xb7ebc979, "在蛮王藤甲旁停住", hp=(104, 112), chapter=6,
                         armor=("0x026D", "0x027A"), armor_drop="0x026F"),
            150818: both(0x31fa7966, "普通孔明换穿蛮王藤甲", hp=(104, 112), chapter=6,
                         armor=("0x026F", "0x027A"), armor_drop="0x026D"),
            150963: both(0x864f8046, "秦皇宝甲在地上，曹仁仍交还给血赵云", hp=(104, 112), chapter=6,
                         armor=("0x026F", "0x027A"), armor_drop="0x026D", armor_xy=(119, 165),
                         caoren=(0, 1), used=(7, 7)),
        }),
    },
    156154: {
        "miss": ([
            (9, 4, 4), (28, 0, 4), (4, 16, 4), (4, 160, 4), (6, 0, 4),
            (4, 0, 16), (4, 0, 0), (23, 0, 16), (4, 0, 80), (16, 0, 0),
            (4, 0, 8), (4, 0, 68), (19, 0, 0),
        ], "只去掉普通孔明拾取神龙古水的四帧攻击", {
            156190: both(0xee928e98, "七格未变，错过右侧神龙古水", hp=(104, 112), chapter=6, water=(0, 0),
                         used=(7, 7)),
            156283: both(0x4bcbef35, "没有自动入袋", hp=(104, 112), chapter=6, water=(0, 0), used=(7, 7)),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 141420 or wuhall.CHECKS[START].crc != 0xc767d4c4:
        raise ValueError("需要吴线城后第六章入口")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, wuhall.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = wuhall.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class WumountViewer(wuhall.WuhallViewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "包括换武器、换甲、民兵策和拾取神龙古水对照")


def main(argv=None):
    try:
        args = _args(argv)
        cues = (wuhall.windcoat.lumeng.wu.CUES[:-1]
                + wuhall.windcoat.lumeng.CUES[:-1]
                + wuhall.windcoat.CUES[:-1]
                + wuhall.CUES[:-1] + CUES)
        wei._run_lesson(args, "孟优、三枚灰令、蛮王藤甲与油江船", END, cues, WumountViewer,
                        play, args.compare, "先看两席手持、气量和身上防具，别把选中当成已装备")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
