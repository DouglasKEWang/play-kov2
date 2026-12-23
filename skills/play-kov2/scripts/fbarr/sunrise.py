"""大陆 M204，吴线南郡正门过孙权，借灰曹仁补令、换甲后入第六章。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, sun
else:
    import continuation, sun

nj, wei, zh = sun.nj, sun.wei, sun.zh
START, END = sun.END, 125683
LOG = Path(__file__).with_name("sunrise.json")
def both(crc, text, *, chapter=5, **fields):
    return nj.mark(crc, text, chapter=chapter, lives=(2, 2), **fields)

CHECKS = {
    117644: both(0x3de5b5b4, "两人向右冲再往下，先躲豹和孙权，别急着换将", hp=(60, 71), boss=983, timer=90),
    117650: both(0x60614ebc, "右侧选张郃，血赵云已有曹仁", hp=(60, 71), caoren=(0, 1), he=(2, 0),
                 used=(7, 4), weapon1="0x024D", weapon2="0x0243"),
    117683: both(0x55cdf5b5, "曹仁已经出场，站位比抢先按键重要", hp=(60, 71), form2="曹仁", he=(2, 0),
                 selected1="0x0233"),
    117747: both(0xe8d42eb2, "确认两位降将都在场", hp=(60, 71), form1="张郃", form2="曹仁", boss=983,
                 caoren=(0, 0), he=(1, 0)),
    117896: both(0x47d8c834, "第一轮先对脚线，双方都出下前加跳", hp=(60, 71), boss=950, form1="张郃",
                 form2="曹仁"),
    118466: both(0x58d71f48, "两人转向时不要把孙权打到身后", hp=(60, 71), boss=797, timer=81),
    118694: both(0x3b23c353, "张郃与曹仁朝右追击，预备退将", hp=(60, 71), boss=748, form1="张郃",
                 form2="曹仁"),
    118866: both(0x648ce609, "回到本体，观察灰令，重新选张郃", hp=(60, 71), boss=658, form1=None,
                 form2=None, he=(1, 0), spent2=((1, "0x023A"),)),
    118915: both(0x3e93508b, "张郃第二次出场，余次归零", hp=(60, 71), form1="张郃", he=(0, 0), boss=657),
    119127: both(0x9900ca64, "被堵右下角，分开撤离，别一起跑", hp=(60, 71), pos1=(403, 217),
                 pos2=(416, 217), boss=621),
    119349: both(0x3a26fe2a, "血赵云先左跑，普通孔明一席先上移再防守，复查两人血条", hp=(60, 71), boss=586,
                 timer=73),
    120402: both(0x09a19dec, "两人同时向下对线，普通孔明天罡劈水扇已在手", hp=(60, 71), weapon1="0x024D",
                 boss=509),
    120525: both(0x7664b00f, "孙权剩四百五十六，趁间隙换武器", hp=(60, 71), boss=456),
    120577: both(0xb6a3469c, "普通孔明选夏侯惇，血赵云选真方天画戟", hp=(60, 71), selected1="0x0230",
                 selected2="0x025C", halberd=(0, 1), pear=(0, 0)),
    120587: nj.mark(0xdee7f0a1, "变身期间，先等画面稳定"),
    120628: both(0xc5b6fdae, "看夏侯惇登场，红缨梨花枪回到血赵云包里", hp=(60, 71), form1="夏侯惇",
                 pear=(0, 1), halberd=(0, 0)),
    120944: both(0x0e9f58eb, "见到戟尖才确认血赵云手中是真方天画戟", hp=(60, 71), weapon2="0x025C",
                 pear=(0, 1), boss=386),
    121533: both(0x6411eede, "两人压在同一脚线，夏侯惇下上加跳，血赵云下上加攻击", hp=(60, 71),
                 form1="夏侯惇", boss=264, weapon2="0x025C"),
    122246: both(0xc70aebf3, "普通孔明回本体，天罡劈水扇继续补伤害", hp=(60, 71), weapon1="0x024D",
                 boss=107, timer=44),
    122831: both(0xafc5b28c, "孙权只有二十七血，注意反击", hp=(60, 71), weapon2="0x025C", boss=27),
    122942: both(0xb5f0e954, "还剩最后一血", hp=(60, 71), boss=1),
    122943: both(0x0884655c, "核对首领血条归零", hp=(60, 71), boss=0, score=(20499900, 16124000)),
    122948: both(0xc92cd7ba, "等白光结束再找军令状", hp=(60, 71), boss=0, spent1=((3, "0x0233"),),
                 spent2=((1, "0x023A"),)),
    123132: both(0xcc4ac5fa, "两人先往上挪，地面物品还没掉完", hp=(60, 71), timer=37),
    123188: both(0xd5b960ef, "四格盘向上选零次曹仁，准备交给普通孔明", hp=(60, 71),
                 spent2=((1, "0x023A"),), used=(7, 4), timer=36),
    123204: both(0xf3a05485, "曹仁已经离开血赵云背包，等普通孔明来拿", hp=(60, 71), ground_caoren=1,
                 spent2=(), used=(7, 3)),
    123301: both(0x09ae226a, "普通孔明点攻击前先看地面，血赵云去看新甲", hp=(60, 71), ground_caoren=1,
                 used=(7, 3), armor=("0x026B", "0x0277")),
    123325: both(0x59b96acb, "普通孔明八格满，灰曹仁和灰张郃都在包里", hp=(60, 71),
                 spent1=((3, "0x0233"), (8, "0x023A")), used=(8, 3), refill=1),
    123390: both(0x3ed55295, "血赵云改穿秦皇宝甲，反刃甲留在地面", hp=(60, 71), armor=("0x026B", "0x026D")),
    123401: both(0xa61e9f70, "血赵云再拿一颗金珠", hp=(60, 71), armor=("0x026B", "0x026D"), gold=(0, 1)),
    123412: both(0x43f36064, "八格已满仍可拾军令状，先核对余次", hp=(60, 71), dun=(1, 0), he=(0, 0),
                 caoren=(0, 0), spent1=((3, "0x0233"), (8, "0x023A")), refill=1, used=(8, 4)),
    123413: both(0x2099d848, "夏侯惇、张郃和曹仁都加一次", hp=(60, 71), dun=(2, 0), he=(1, 0),
                 caoren=(1, 0), spent1=(), refill=0, used=(8, 4)),
    123446: both(0x27a75412, "血赵云拿到民兵策，避开地上的反刃甲", hp=(60, 71), militia=(0, 1),
                 weapon2="0x025C", armor=("0x026B", "0x026D")),
    123469: both(0x73db4ff6, "血赵云收烟雾弹，普通孔明吃食物", hp=(68, 71), smoke=(0, 1)),
    123517: both(0x4c8a86ee, "普通孔明回血四十，再拿三万分", hp=(100, 71), score=(20529900, 16124000)),
    123556: both(0xb09ab648, "核对两席血量、护甲和曹仁余次", hp=(100, 71), armor=("0x026B", "0x026D"),
                 dun=(2, 0), he=(1, 0), caoren=(1, 0), used=(8, 6), score=(20529900, 16124000)),
    123606: both(0x2d6a319e, "普通孔明把曹仁向外送出", hp=(100, 71), ground_caoren=1, caoren=(0, 0),
                 used=(7, 6)),
    123687: both(0x11ce215f, "血赵云收回一次曹仁，双方各占七格", hp=(100, 71), caoren=(0, 1),
                 armor=("0x026B", "0x026D"), used=(7, 7)),
    123711: both(0xf1d7397c, "核对第五章结束前分数", hp=(100, 71), team_score=36653900,
                 score=(20529900, 16124000)),
    125063: both(0xe606d244, "等奖励数字停止滚动", team_score=36653900, score=(20529900, 16124000)),
    125064: both(0xff29b9a4, "奖励入账，合计六千九百七十二万九千三百", score=(32417300, 37312000),
                 team_score=69729300),
    125518: nj.mark(0xe19752a1, "章名出现，先看画面"),
    125683: both(0xebcd8091, "进入第六章，命数各二，后续另测", hp=(100, 71), chapter=6,
                 score=(32417300, 37312000), team_score=69729300, caoren=(0, 1),
                 armor=("0x026B", "0x026D"), used=(7, 7)),
}
CUES = (
    (START, "躲豹"),
    (117650, "双将"),
    (119127, "分头撤离"),
    (120577, "换武器"),
    (122943, "孙权归零"),
    (123325, "借灰令"),
    (123413, "补令"),
    (123687, "交还"),
    (END, "第六章"),
)
GUIDE = (
    (START, "先冲右下，再换将"),
    (117650, "血赵云先放曹仁"),
    (117747, "方向一致后出下前加跳"),
    (119127, "右下角，两人分开撤"),
    (120577, "普通孔明叫夏侯惇，血赵云换真方天画戟"),
    (122943, "别先抢军令状"),
    (123188, "交出零次曹仁"),
    (123325, "普通孔明满八格，灰令都在"),
    (123413, "一张军令状补三将"),
    (123687, "血赵云拿回曹仁，别捡回旧甲"),
    (END, "第六章入口，两人各两命"),
)
TRIALS = {
    117547: {
        "rush": ([
            (4, 256, 512), (14, 0, 0), (11, 32, 0), (4, 0, 0), (4, 256, 0),
            (9, 0, 0), (6, 0, 8), (4, 512, 8), (22, 0, 8), (7, 0, 16),
            (4, 0, 8), (4, 0, 24), (4, 0, 144),
        ], "立刻召两将", {
            117644: both(0x19b6b713, "还没避开夹击就开盘，两人都掉血", hp=(51, 57), boss=983),
        }),
    },
    117650: {
        "track": ([
            (4, 256, 512), (14, 0, 0), (11, 32, 0), (4, 0, 0), (4, 256, 0),
            (9, 0, 0), (6, 0, 8), (4, 512, 8), (22, 0, 8), (7, 0, 16),
            (4, 0, 8), (4, 0, 24), (4, 0, 144), (47, 4, 4), (4, 8, 8),
            (4, 24, 24), (4, 144, 144), (30, 0, 0), (4, 8, 8), (4, 24, 24),
            (4, 144, 144), (48, 0, 0),
        ], "只改血赵云一席的出手和走位", {
            117896: both(0x19c393df, "血赵云换了路线，普通孔明一席反而受伤", hp=(21, 71), boss=978,
                         form1="张郃", form2="曹仁"),
        }),
    },
    119127: {
        "stand": ([
            (222, 0, 0),
        ], "两人都站住", {
            119349: both(0xab45241b, "孙权余血相同，比较普通孔明一席受到的伤害", hp=(48, 71), boss=586),
        }),
        "run": ([
            (89, 4, 4), (4, 16, 16), (4, 0, 0), (70, 16, 16), (55, 0, 0),
        ], "两人都按血赵云的路线撤退", {
            119349: both(0xb2e62211, "孙权余血相同，比较普通孔明一席受到的伤害", hp=(35, 71), boss=586),
        }),
    },
    122948: {
        "loan": ([
            (184, 0, 0), (17, 4, 4), (5, 0, 4), (147, 0, 0), (6, 32, 8),
            (4, 64, 8), (8, 0, 8), (15, 0, 16), (22, 8, 16), (4, 8, 64),
            (9, 8, 0), (14, 16, 0), (4, 16, 64), (8, 16, 0), (4, 64, 0),
            (11, 0, 0), (11, 0, 8), (4, 0, 64), (21, 0, 0), (5, 16, 4),
            (4, 16, 64), (5, 16, 0), (4, 64, 0), (28, 0, 0), (12, 4, 0),
            (11, 16, 0), (4, 64, 0), (29, 0, 0), (8, 32, 0),
        ], "省去血赵云借出灰曹仁的操作", {
            123325: both(0x1d16052f, "普通孔明少了灰曹仁，多一个空格", hp=(60, 71), used=(7, 4),
                         spent1=((3, "0x0233"),), spent2=((1, "0x023A"),)),
            123413: both(0xa467bb0c, "军令状只补了夏侯惇和张郃", hp=(60, 71), dun=(2, 0), he=(1, 0),
                         caoren=(0, 0), used=(7, 5), spent2=((1, "0x023A"),)),
            123556: both(0x3464d50c, "击倒和护甲相同，曹仁仍是零次", hp=(100, 71),
                         score=(20529900, 16124000), armor=("0x026B", "0x026D"), caoren=(0, 0),
                         spent2=((1, "0x023A"),)),
        }),
    },
    123301: {
        "relay": ([
            (6, 32, 8), (4, 64, 8), (12, 0, 8), (11, 0, 16), (19, 8, 16),
            (4, 8, 64), (12, 8, 0), (16, 16, 0), (4, 16, 64), (6, 16, 0),
            (4, 64, 0), (14, 0, 0), (4, 0, 64), (7, 0, 0), (5, 16, 16),
            (4, 16, 4), (4, 16, 64), (1, 16, 0), (4, 64, 0), (26, 0, 0),
            (2, 0, 8), (10, 4, 8), (2, 4, 16), (6, 16, 16), (4, 16, 64),
            (1, 16, 0), (4, 64, 0), (24, 0, 0), (5, 0, 4), (4, 32, 4),
            (4, 32, 0), (7, 32, 32), (4, 0, 32), (4, 256, 32), (4, 0, 64),
            (9, 0, 0), (14, 20, 0), (4, 0, 0), (4, 384, 0), (11, 0, 16),
            (13, 0, 0), (4, 0, 64), (31, 0, 0), (4, 0, 64), (23, 0, 0),
            (29, 32, 4), (21, 32, 0), (4, 64, 0), (19, 0, 0), (24, 32, 8),
            (6, 32, 32), (5, 0, 32), (4, 0, 64), (24, 0, 0),
        ], "让普通孔明穿秦皇宝甲，血赵云接明光铠", {
            123590: both(0x2456fe1a, "让开地上的旧甲，检查双方身上的实际装备", hp=(100, 71),
                         armor=("0x026B", "0x026D")),
            123806: both(0x1aa5e32c, "两人都已换好护甲，曹仁仍然交还血赵云", hp=(100, 71),
                         armor=("0x026D", "0x026B"), caoren=(0, 1), used=(7, 7)),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 117547 or sun.CASES["ice"][2][START].crc != 0x1f40abce:
        raise ValueError("需要孙权战天罡劈水扇补伤结束")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, sun.CASES["ice"][2][START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = sun.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class SunriseViewer(sun.SunViewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "包括走位、灰令和换甲的六组对照")


def main(argv=None):
    try:
        args = _args(argv)
        cues = sun.CUES[:-1] + CUES
        wei._run_lesson(args, "正门过孙权与战后分配", END, cues, SunriseViewer,
                        play, args.compare, "两席分开撤离，灰令先交接，确认后再拿军令状")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
