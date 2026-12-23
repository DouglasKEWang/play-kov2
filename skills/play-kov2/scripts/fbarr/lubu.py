"""大陆 M204，普通孔明与血赵云打古墓吕布，留用吕布或取方天画戟。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, sanctum
else:
    import continuation, sanctum

nj, wei, zh = sanctum.nj, sanctum.wei, sanctum.zh
START, END = sanctum.END, 184600
LOG = Path(__file__).with_name("lubu.json")
both = sanctum.both

CHECKS = {
    174430: both(0x63fcc90f, "普通孔明上、下加跳发动八阵图，血赵云开盘", hp=(94, 112), chapter=6,
                 gauge=(0, 0), panel2="items", boss=1408, boss_width=1408),
    174465: both(0x6c8fe762, "血赵云先选徐晃，普通孔明找张郃", hp=(94, 112), chapter=6, panel1="items",
                 panel2=None, selected2="0x0231", xu=(0, 1)),
    174507: both(0xbca01e5d, "两席确认收盘，等吕布浮起", hp=(94, 112), chapter=6, selected1="0x0233",
                 selected2="0x0231", he=(2, 0), xu=(0, 1), gauge=(0, 0)),
    174648: both(0xbc41bbbf, "普通孔明点攻击弹飞后换张郃，血赵云向右追", hp=(94, 112), chapter=6,
                 form1="张郃", he=(1, 0), boss=1382, pos1=(258, 200), pos2=(303, 195)),
    174811: both(0x924ef712, "张郃朝落点打乾坤火轮，别把目标赶出屏幕", hp=(94, 112), chapter=6, form1="张郃",
                 boss=1311, hits=(9,)),
    175021: both(0x541be6e6, "确认两席都没受击，再追下前加跳", hp=(94, 112), chapter=6, form1="张郃",
                 boss=1287, hits=(2,)),
    175627: both(0xa9a8cea1, "看张郃还在不在场上，别用道具键误退将", hp=(94, 112), chapter=6, form1="张郃",
                 boss=1143, score=(176938600, 39770600), timer=84),
    175914: both(0x7126a232, "退回普通孔明，再查张郃余次", hp=(94, 112), chapter=6, form1=None, he=(1, 0),
                 boss=1126),
    176315: both(0xa41d26cb, "两人错位准备第二轮，普通孔明还有一次张郃", hp=(94, 112), chapter=6,
                 he=(1, 0), form1=None, timer=78, boss=1082),
    176657: both(0x0107cec6, "第二次召张郃后图标变灰，核对变身", hp=(94, 112), chapter=6, he=(0, 0),
                 form1="张郃", boss=1043),
    177013: both(0xc2e85dac, "血赵云看徐晃是否可用", hp=(94, 112), chapter=6, xu=(0, 1),
                 selected2="0x0231", boss=1013),
    177322: both(0x30f7cd83, "这次张郃、徐晃同时在场，注意双方计时", hp=(94, 108), chapter=6, form1="张郃",
                 form2="徐晃", xu=(0, 0), he=(0, 0), boss=1012),
    177738: both(0x69a5154d, "普通孔明退将，徐晃继续追击", hp=(94, 103), chapter=6, form1=None, form2="徐晃",
                 boss=842),
    177970: both(0x5867893f, "徐晃出手后看命中，没打到先对线", hp=(94, 103), chapter=6, form2="徐晃",
                 hits=(3,), boss=779),
    178406: both(0x93064ec8, "两席退将，灰令还占背包位置", hp=(94, 103), chapter=6, form1=None, form2=None,
                 used=(8, 4), spent1=((1, "0x0230"), (3, "0x0233")), spent2=((3, "0x0231"),)),
    178986: both(0x1c6c0de6, "吕布剩七百零二，下一次命中前先避开正面", hp=(94, 103), chapter=6, boss=702,
                 timer=51),
    179932: both(0x271293ca, "本体围攻，优先躲红色预警", hp=(94, 103), chapter=6, boss=561, timer=42),
    180451: both(0x4668ac31, "普通孔明受伤，另一席牵引", hp=(85, 103), chapter=6, boss=472,
                 pos1=(179, 166), pos2=(256, 161)),
    181560: both(0x210a14fc, "剩余首领血条低于一排", hp=(85, 103), chapter=6, boss=318, timer=26),
    182815: both(0x6f4f6557, "十三秒还剩一百一十二血，停止开盘", hp=(61, 103), chapter=6, boss=112,
                 timer=13),
    183330: both(0x09df48b0, "只剩八秒，继续攻击", hp=(61, 103), chapter=6, boss=49, timer=8),
    183582: both(0x5d0f2b10, "还有一点血，别提前站住", hp=(61, 103), chapter=6, boss=1, timer=6),
    183639: both(0x2d8348a7, "等闪屏后再看血条", hp=(61, 103), chapter=6, boss=0,
                 score=(176971000, 40011800)),
    183785: both(0xa348ad23, "确认吕布血条归零，等选择出现", hp=(61, 103), chapter=6, boss=0,
                 score=(176971000, 40011800)),
    184012: both(0x978e0c34, "决定吕布命运，主线选下方留用，对照选上方", hp=(61, 103), chapter=6, timer=5,
                 score=(176971000, 40011800), used=(8, 4)),
    184047: both(0x8f182df7, "两席一起按跳跃键，选择留用吕布", hp=(61, 103), chapter=6, timer=5),
    184143: nj.mark(0x037fe502, "两席松开等回应"),
    184338: nj.mark(0x6195f6cd, "普通孔明点攻击翻过对话，血赵云准备拾取"),
    184420: both(0xce9099cb, "看到吕布图标，别把掉落当成已入包", hp=(61, 103), chapter=6, ground_lu=1,
                 lu=(0, 0), timer=4),
    184474: both(0x7c7cf838, "血赵云靠左对脚线，普通孔明去拿食物", hp=(61, 103), chapter=6, ground_lu=1,
                 lu=(0, 0)),
    184500: both(0x86b217b6, "血赵云平点攻击拾取，核对余次", hp=(61, 103), chapter=6, ground_lu=1,
                 lu=(0, 0)),
    184511: both(0x0a62fcea, "普通孔明回血，等物品确认", hp=(67, 103), chapter=6, ground_lu=1, lu=(0, 0)),
    184537: both(0x88d0caa5, "血赵云的背包已有吕布一次，看到灰徐晃也别丢", hp=(85, 103), chapter=6,
                 ground_lu=0, lu=(0, 1), used=(8, 5), spent2=((3, "0x0231"),)),
    184574: both(0x3a5a8f55, "血赵云开盘，五格已占用，确认吕布还在", hp=(85, 103), chapter=6,
                 panel2="items", lu=(0, 1), used=(8, 5)),
    184588: both(0x40ebe0c2, "吕布在左上，手里仍是红缨梨花枪", hp=(85, 103), chapter=6, selected2="0x0237",
                 panel2="items", panel_sel2=7, lu=(0, 1), weapon2="0x0243"),
    184600: both(0x62e8c727, "还剩三秒，血赵云准备收盘，派一人走下方", hp=(85, 103), chapter=6, timer=3,
                 score=(177051000, 40011800), team_score=217062800, panel2="items", selected2="0x0237",
                 lu=(0, 1), weapon2="0x0243", halberd=(0, 1), ordinary_halberd=(0, 0)),
}
CUES = (
    (START, "八阵图"),
    (174507, "点攻击"),
    (174648, "张郃"),
    (177322, "双将"),
    (178406, "两席退将"),
    (183582, "最后一点血"),
    (184012, "选择命运"),
    (184420, "捡吕布"),
    (END, "核对背包"),
)
GUIDE = (
    (START, "确认是普通吕布，有一格气"),
    (174507, "普通孔明朝目标点攻击，等浮空"),
    (174648, "张郃在场，血赵云向前跟进"),
    (175914, "先看张郃余次，别空按"),
    (177322, "张郃和徐晃同时在场"),
    (178406, "回本体，灰令仍占格"),
    (182815, "十三秒，不要开盘浪费时间"),
    (183582, "还剩一点，打完再等选项"),
    (184012, "上方给武器，下方留吕布"),
    (184420, "普通孔明捡食物，血赵云捡吕布"),
    (END, "确认吕布一次，马上找下方出口"),
)
TRIALS = {
    184012: {
        "weapon": ([
            (35, 0, 0), (4, 64, 64), (310, 0, 0), (4, 4, 16), (4, 4, 0),
            (4, 4, 16), (4, 0, 16), (4, 64, 16), (22, 0, 16), (18, 0, 0),
            (4, 0, 64), (38, 0, 0), (4, 0, 256), (22, 0, 0), (12, 0, 20),
            (9, 0, 0), (12, 0, 4), (9, 0, 0),
        ], "选上方，拿方天画戟后核对两把武器", {
            184047: both(0x8f182df7, "两席改为攻击键，同一起点作选择", hp=(61, 103), chapter=6, timer=5),
            184180: nj.mark(0xe435f3ea, "看清回应，后面两人的位置也要调整"),
            184361: both(0x8c5f4478, "地面是方天画戟，背包原有真方天画戟", hp=(61, 103), chapter=6,
                         ground_ordinary_halberd=1, halberd=(0, 1), lu=(0, 0)),
            184407: both(0x4351d0fc, "普通孔明先吃食物，血赵云向武器靠拢", hp=(85, 103), chapter=6,
                         ground_ordinary_halberd=1),
            184463: both(0x72e02f3c, "血赵云拾取后，方天画戟与真方天画戟分占两格", hp=(85, 103), chapter=6,
                         halberd=(0, 1), ordinary_halberd=(0, 1), lu=(0, 0), used=(8, 5)),
            184489: both(0xe39b63f4, "先打开物品盘，外形一致时按格位区分", hp=(85, 103), chapter=6,
                         panel2="items"),
            184510: both(0x3a19c76b, "左上选中方天画戟，物品编号0x023F", hp=(85, 103), chapter=6,
                         selected2="0x023F", panel2="items", ordinary_halberd=(0, 1)),
            184531: both(0x8fb66adf, "上方改选真方天画戟，核对编号、余次和手持", hp=(85, 103), chapter=6,
                         selected2="0x025C", panel2="items", halberd=(0, 1), ordinary_halberd=(0, 1),
                         weapon2="0x0243", lu=(0, 0)),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 174410 or sanctum.CHECKS[START].crc != 0x25790182:
        raise ValueError("需要从仙鹤指路进入白虎石室")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, sanctum.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = sanctum.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class LubuViewer(sanctum.SanctumViewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "对照选上方取得方天画戟")


def main(argv=None):
    try:
        args = _args(argv)
        cues = (sanctum.grotto.hammer.wood.axu.seven.golden.north.recruit.corner.CUES[:-1]
                + sanctum.grotto.hammer.wood.axu.seven.golden.north.recruit.CUES[:-1]
                + sanctum.grotto.hammer.wood.axu.seven.golden.north.CUES[:-1]
                + sanctum.grotto.hammer.wood.axu.seven.golden.CUES[:-1]
                + sanctum.grotto.hammer.wood.axu.seven.CUES[:-1]
                + sanctum.grotto.hammer.wood.axu.CUES[:-1]
                + sanctum.grotto.hammer.wood.CUES[:-1]
                + sanctum.grotto.hammer.CUES[:-1]
                + sanctum.grotto.CUES[:-1]
                + sanctum.CUES[:-1] + CUES)
        wei._run_lesson(args, "古墓吕布与两种奖励", END, cues, LubuViewer,
                        play, args.compare, "在选择之前先看倒计时和各席背包")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
