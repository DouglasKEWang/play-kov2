"""大陆 M204，赤壁左角二百一十四连后，在双人残血状态收徐晃。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, relay214
else:
    import continuation, relay214

nj, wei, zh = relay214.nj, relay214.wei, relay214.zh
START, END = relay214.END, 101241
LOG = Path(__file__).with_name("win214.json")
both = relay214.both

CHECKS = {
    97005: nj.mark(0x5fae0160, "孔明正在退牛金"),
    97093: both(0xfde4072a, "先确认铁莲花五枚、血赵云有民兵策", hp=(68, 55), lotus=(5, 0), militia=(0, 1),
                boss=781, timer=84, spent1=((5, "0x0233"), (8, "0x0234"))),
    97195: both(0x868e7ea9, "只扔三枚，留两枚等火书后补", hp=(68, 55), lotus=(2, 0), militia=(0, 0),
                boss=743),
    97265: both(0x1f4d8018, "留意夏侯惇的入场位置", hp=(68, 55), boss=708, timer=83),
    97322: both(0xa72839c6, "夏侯惇已上，血赵云换戟", hp=(68, 55), form1="夏侯惇", used=(8, 4)),
    97527: both(0x624e695d, "许褚尚未取得，先用夏侯惇打压制", hp=(68, 55), form1="夏侯惇", boss=639),
    97685: both(0xd8395492, "冲到另一边，及时转身", hp=(68, 55), boss=581),
    97843: both(0x108f0964, "真·方天画戟已经在手，确认枪仍在包中", hp=(68, 55), weapon2="0x025C", boss=581),
    98004: both(0x539e4737, "看剩余时间，准备退将", hp=(68, 55), timer=75, boss=484, form1="夏侯惇"),
    98164: both(0xd7866b06, "道家密本已消耗", hp=(68, 55), manual=(0, 0), used=(7, 4)),
    98214: both(0xc4b4cc1b, "看火雨覆盖位置，避开兵群", hp=(68, 55), boss=483),
    98339: both(0x94c2fd12, "还有两朵铁莲花可补", hp=(68, 55), boss=417, lotus=(2, 0)),
    98532: both(0xcb08ad2c, "铁莲花用完，确认朱雀神器还在血赵云包里", hp=(68, 55), lotus=(0, 0),
                vermilion=(0, 1)),
    98705: both(0xb0d93d25, "血赵云按 D 使用朱雀神器", hp=(68, 55), vermilion=(0, 0), boss=354),
    98862: both(0xea9d19af, "第一轮三粒金珠，剩下三粒", hp=(68, 55), gold=(3, 0), boss=327),
    99002: both(0xb0610932, "先让开，再投第二轮", hp=(68, 55), boss=253, gold=(3, 0)),
    99058: both(0x53d7cdaf, "注意血赵云已经掉血", hp=(68, 43), boss=245),
    99187: both(0x07e1fcb8, "金珠用完，选中灯就松开道具键，别误吃灯", hp=(68, 43), gold=(0, 0),
                selected1="0x021F", lamp=(1, 0), boss=180),
    99346: both(0x4fa46529, "真·方天画戟下上攻击逼到右边", hp=(68, 43), boss=116, timer=62),
    99504: both(0xf05e4547, "看落点，准备双人收尾", hp=(56, 30), boss=91, pos1=(304, 220), pos2=(347, 219)),
    99650: both(0xffd82cd6, "徐晃五十四，血赵云仅二十，向右跟进", hp=(56, 20), boss=54, timer=59,
                pos1=(419, 222), pos2=(193, 221)),
    99674: both(0x9d416d7f, "孔明左攻击，下一次攻击前必须松开", hp=(56, 20), boss=54, timer=59),
    99676: both(0x31b5288f, "血赵云攻击和跳一起按，留意自己还剩多少血", hp=(56, 20), boss=54),
    99689: both(0x73bf4a57, "血赵云剩十二，孔明再点一次攻击", hp=(56, 12), boss=54),
    99704: both(0xc5c7955f, "这里孔明补下前攻击", hp=(56, 12), boss=44),
    99722: both(0xd913ebb0, "血赵云下、上加攻击，直接追落点", hp=(56, 12), boss=33, timer=58),
    99748: both(0x5285646b, "已压到二十点", hp=(56, 12), boss=20),
    99756: both(0x173a5a95, "观察余量，别误把击退当击倒", hp=(56, 12), boss=15),
    99767: both(0x6adad158, "记住时间，闪白时计时可能被盖住", hp=(56, 12), boss=15, timer=58),
    99780: both(0xeaf07a35, "最后五点", hp=(56, 12), boss=5),
    99784: both(0x08900e2c, "最后一点", hp=(56, 12), boss=1),
    99785: both(0x2f4d5223, "徐晃血条归零", hp=(56, 12), boss=0),
    99791: both(0x2bb37f49, "两席命数仍为三和二", hp=(56, 12), boss=0),
    100163: both(0xe7f88f88, "停在五十八秒，等徐晃开口", hp=(56, 12), boss=0, timer=58),
    100460: both(0x28ac8e77, "徐晃回应，尚不能把令算作入包", hp=(56, 12), ground_xu=0, xu=(0, 0), timer=58),
    100623: both(0x72ee8a30, "看到徐晃令落地", hp=(56, 12), ground_xu=1, xu=(0, 0)),
    100643: both(0x6f08031a, "血赵云上前点攻击，孔明把令让给队友", hp=(56, 12), ground_xu=1, xu=(0, 0)),
    100678: both(0x24539a8f, "地上已无令，确认在二席第一个次数", hp=(56, 12), ground_xu=0, xu=(0, 1),
                 used=(5, 4)),
    100735: both(0x858e06a5, "孔明补民兵策，血赵云先找鸡", hp=(56, 12), militia=(0, 0)),
    100754: both(0x56d8486b, "先保两席活命，真·方天画戟还在手里", hp=(56, 12), weapon2="0x025C", militia=(1, 0)),
    100796: both(0x9d5ef352, "血赵云回血二十四，孔明带走民兵策", hp=(56, 36), score=(344104600, 36375900),
                 militia=(1, 0)),
    100828: both(0x319e7c3a, "等血赵云去右边取项链", hp=(56, 36), score=(344104600, 36435900)),
    100864: both(0xaf898659, "项链补六万分", hp=(56, 36), score=(344104600, 36435900),
                 team_score=380540500),
    100881: both(0x96cbb03f, "选红缨梨花枪", hp=(56, 36), selected2="0x0243"),
    100931: both(0x40575926, "已换回枪，真·方天画戟留包里", hp=(56, 36), weapon2="0x0243", selected2="0x025C"),
    101241: both(0x7e470d9e, "收徐晃后到分路，队分三亿八千零五十四万零五百", hp=(56, 36),
                 score=(344104600, 36435900), team_score=380540500, used=(6, 4), lamp=(1, 0), book=(0, 2),
                 weapon2="0x0243", selected2="0x025C", militia=(1, 0), xu=(0, 1), timer=58),
}
CUES = (
    (START, "退牛金"),
    (97093, "铁莲花"),
    (97322, "夏侯惇"),
    (98164, "道家密本"),
    (98705, "朱雀神器"),
    (99187, "金珠用完"),
    (99650, "右下收尾"),
    (99785, "清空血条"),
    (100460, "答应"),
    (100678, "收令"),
    (100931, "换枪"),
    (END, "分路"),
)
GUIDE = (
    (START, "退牛金，先看铁莲花数量"),
    (97093, "民兵策与三枚铁莲花"),
    (97322, "血赵云换戟，夏侯惇压制"),
    (98164, "等道家密本消耗，再出剩余铁莲花"),
    (98705, "再看朱雀神器和六颗金珠"),
    (99187, "已选到七星灯，放开道具键"),
    (99650, "血赵云靠右，孔明切左"),
    (99676, "血赵云有余血才用攻击加跳"),
    (99689, "孔明第二下攻击，别长按"),
    (99722, "血赵云追落点，下上攻击"),
    (99785, "等招降对白"),
    (100623, "血赵云收徐晃"),
    (100678, "分别收民兵策和补血"),
    (100881, "血赵云换回红缨梨花枪"),
    (END, "分路前看令、灯、武器和命数"),
)
TRIALS = {
    99674: {
        "no_ab": ([
            (4, 80, 0), (11, 0, 0), (4, 64, 0), (11, 0, 0), (4, 8, 0),
            (4, 40, 0), (4, 96, 0), (6, 0, 0), (4, 0, 8), (4, 0, 68),
            (461, 0, 0),
        ], "取消血赵云攻击加跳", {
            99689: both(0x062f14f9, "看血赵云剩余血条", hp=(56, 20), boss=54),
            99722: both(0x7ff99977, "确认压向右侧", hp=(37, 20), boss=54),
            99785: both(0x3e405622, "同一帧读首领血条", hp=(35, 1), boss=46),
            99811: both(0x82930f14, "复查血条，排除结算未完", hp=(35, 1), boss=46),
            100191: both(0x839aaf85, "等到徐晃离开，检查是否有令", hp=(35, 1), xu=(0, 0), ground_xu=0,
                         timer=54),
        }),
        "no_28": ([
            (2, 80, 0), (2, 80, 192), (2, 0, 192), (9, 0, 0), (4, 64, 0),
            (11, 0, 0), (4, 8, 0), (4, 40, 0), (4, 96, 0), (475, 0, 0),
        ], "取消血赵云下上攻击", {
            99689: both(0x73bf4a57, "看血赵云剩余血条", hp=(56, 12), boss=54),
            99722: both(0xd913ebb0, "确认压向右侧", hp=(56, 12), boss=33),
            99785: both(0x04c125a2, "同一帧读首领血条", hp=(56, 12), boss=33),
            99811: both(0x141439cb, "复查血条，排除结算未完", hp=(56, 12), boss=33),
            100191: both(0x8b3a31ce, "等到徐晃离开，检查是否有令", hp=(56, 12), xu=(0, 0), ground_xu=0,
                         timer=54),
        }),
        "no_a": ([
            (2, 80, 0), (2, 80, 192), (2, 0, 192), (24, 0, 0), (4, 8, 0),
            (4, 40, 0), (4, 96, 0), (6, 0, 0), (4, 0, 8), (4, 0, 68),
            (81, 0, 0),
        ], "取消孔明第二次攻击", {
            99689: both(0x73bf4a57, "看血赵云剩余血条", hp=(56, 12), boss=54),
            99722: both(0x1990db30, "确认压向右侧", hp=(56, 12), boss=33),
            99785: both(0xfc91ef32, "同一帧读首领血条", hp=(56, 12), boss=14),
            99811: both(0xac85921d, "复查血条，排除结算未完", hp=(56, 12), boss=14),
        }),
        "no_236": ([
            (2, 80, 0), (2, 80, 192), (2, 0, 192), (9, 0, 0), (4, 64, 0),
            (29, 0, 0), (4, 0, 8), (4, 0, 68), (81, 0, 0),
        ], "取消孔明下前攻击", {
            99689: both(0x73bf4a57, "看血赵云剩余血条", hp=(56, 12), boss=54),
            99722: both(0x2866e229, "确认压向右侧", hp=(56, 12), boss=33),
            99785: both(0x2f4d5223, "同一帧读首领血条", hp=(56, 12), boss=0),
            99811: both(0xfa56deb7, "复查血条，排除结算未完", hp=(56, 12), boss=0),
        }),
        "late": ([
            (2, 0, 0), (4, 0, 192), (5, 0, 0), (4, 80, 0), (4, 64, 0),
            (11, 0, 0), (4, 8, 0), (4, 40, 0), (4, 96, 0), (6, 0, 0),
            (4, 0, 8), (4, 0, 68), (461, 0, 0),
        ], "孔明左攻击晚十一帧，连住了第二次按键", {
            99689: both(0xd25fc918, "看血赵云剩余血条", hp=(56, 12), boss=54),
            99722: both(0xa34533e5, "确认压向右侧", hp=(56, 12), boss=33),
            99785: both(0xbe560866, "同一帧读首领血条", hp=(56, 12), boss=4),
            99811: both(0x7b8e7ab3, "复查血条，排除结算未完", hp=(56, 12), boss=4),
            100191: both(0xa5ab0424, "等到徐晃离开，检查是否有令", hp=(56, 12), xu=(0, 0), ground_xu=0,
                         timer=55),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 96960 or relay214.CHECKS[START].crc != 0xe16ee7ce:
        raise ValueError("需要赤壁二百一十四连的末帧")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, relay214.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = relay214.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class Win214Viewer(relay214.Relay214Viewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "含前段和五组收尾对照")


def main(argv=None):
    try:
        args = _args(argv)
        cues = (tuple(c for c in relay214.corner.CUES if c[0] < relay214.START)
                + relay214.CUES[:-1] + CUES)
        wei._run_lesson(args, "赤壁 · 二百一十四连后收徐晃", END, cues, Win214Viewer,
                        play, args.compare, "看两人收招、掉令和换枪")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
