"""大陆 M204，古墓倒数离场与三熊阵，保留超时对照。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, lubu
else:
    import continuation, lubu

nj, wei, zh = lubu.nj, lubu.wei, lubu.zh
START, END = lubu.END, 188297
LOG = Path(__file__).with_name("den.json")
both = lubu.both

CHECKS = {
    184635: both(0xd1b48d77, "血赵云收盘，普通孔明朝下箭头靠拢", hp=(85, 103), chapter=6, timer=2,
                 pos1=(125, 175), panel2=None),
    184683: both(0x8ec71b3e, "看血赵云入账一万五千分", hp=(85, 103), chapter=6, timer=2,
                 score=(177051000, 40026800)),
    184752: both(0xbe029b21, "一秒，血赵云已拿金珠，普通孔明立即往下走", hp=(85, 103), chapter=6,
                 gold=(4, 1), pos1=(161, 188), pos2=(173, 187), timer=1),
    184831: both(0x044a0f81, "普通孔明已下场，血赵云拾得火焰弹，仍显示零秒", hp=(85, 103), chapter=6,
                 timer=0, bomb=(0, 1), gold=(4, 1), pos1=(None, None), pos2=(122, 185)),
    184862: nj.mark(0xaac9c08a, "换景时不再追地上的物品"),
    184982: nj.mark(0xa0d3af7c, "等待下一场，先看画面"),
    185197: both(0x16345760, "两人都活着，血赵云查朱雀神器和吕布余次", hp=(85, 103), chapter=6,
                 vermilion=(0, 2), lu=(0, 1), bomb=(0, 1), gold=(4, 1), score=(177051000, 40026800)),
    185581: both(0xdc052baa, "见熊伏地，两人先对线", hp=(85, 103), chapter=6, pos1=(157, 164),
                 pos2=(144, 169), timer=99),
    185615: both(0x05868b31, "三十秒限时开始，各自往右攻", hp=(85, 103), chapter=6, timer=29),
    185733: both(0xe6f854c0, "两人错开出手，避免把目标推到身后", hp=(85, 103), chapter=6, hits=(),
                 pos1=(308, 161), pos2=(269, 182)),
    186013: both(0x795fc759, "看清各自的脚线，转身再打", hp=(85, 103), chapter=6, hits=(7,),
                 score=(177073800, 40063200)),
    186244: both(0x3da364f0, "两人靠向左边收尾", hp=(85, 103), chapter=6, timer=23, pos1=(318, 184),
                 pos2=(153, 141)),
    186456: both(0xc774e5ba, "三熊已清，核对血量与得分", hp=(85, 103), chapter=6,
                 score=(177090600, 40063200), timer=21, medallion=0),
    186649: both(0xe7c4deea, "左慈乘鹤飞过，观察是否掉落再战金牌", hp=(85, 103), chapter=6, medallion=0,
                 timer=11),
    186753: both(0x4e71e3d5, "两人同向右走，没有再战金牌", hp=(85, 103), chapter=6, medallion=0,
                 pos1=(295, 152), pos2=(252, 165)),
    186923: both(0xe89ad803, "停在场中，等首领入场", hp=(85, 103), chapter=6, medallion=0, timer=98),
    187031: nj.mark(0x430cccf2, "演出中等候，不要提前消耗降将"),
    187882: nj.mark(0x8941b383, "看孙权与曹操进场"),
    188142: nj.mark(0x53273248, "等两条血条都能读到"),
    188297: both(0xaeb25975, "孙权和曹操各七百零四血，吕布留给终战", hp=(85, 103), chapter=6, boss=704,
                 boss_name="孙权", second_hp=704, second_name="曹操", timer=98, lu=(0, 1),
                 score=(177090600, 40063200), team_score=217153800),
}
CUES = (
    (START, "三秒倒数"),
    (184752, "向下撤离"),
    (185197, "确认命数"),
    (185581, "三熊阵"),
    (186456, "检查得分"),
    (186649, "左慈"),
    (END, "双首领"),
)
GUIDE = (
    (START, "普通孔明找下箭头，血赵云就近拾取"),
    (184752, "一秒就往下，别等血赵云"),
    (184831, "计时零，先确认普通孔明已离场"),
    (185197, "两人还有三命、两命"),
    (185581, "往右面对熊，先打再调整脚线"),
    (186456, "检查血量，别追着仙鹤浪费时间"),
    (186649, "已打古墓吕布，这里未见再战金牌"),
    (END, "下方孙权，上方曹操，各七百零四血"),
)
TRIALS = {
    184752: {
        "wait": ([
            (4, 0, 64), (29, 0, 0), (34, 0, 16), (4, 0, 0), (4, 0, 64),
            (584, 0, 0),
        ], "只改普通孔明的离场动作，观察超时扣命", {
            184831: both(0x51bb169d, "同样拿到火焰弹，两人仍在场", hp=(85, 103), chapter=6, timer=0,
                         bomb=(0, 1), gold=(4, 1), pos1=(222, 188), pos2=(122, 187)),
            184982: both(0x62fd9276, "普通孔明未离场，先看时间", hp=(85, 103), chapter=6, timer=0,
                         vermilion=(0, 2)),
            185099: nj.mark(0x2c190b4d, "出现超时提示，别用不可见的血条判生死"),
            185197: nj.mark(0x50cfae8e, "等待重新入场，暂时无法确认命数"),
            185331: nj.mark(0xbe754ef9, "两人各扣一命，满血回场", hp=(112, 112), chapter=6, lives=(2, 1), timer=11),
            185411: nj.mark(0x8add3067, "核对剩余命数和物品，说明拖延有代价", hp=(112, 112), chapter=6, lives=(2, 1),
                         timer=10, vermilion=(0, 2), lu=(0, 1)),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 184600 or lubu.CHECKS[START].crc != 0x62e8c727:
        raise ValueError("需要收服吕布后的三秒")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, lubu.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = lubu.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class DenViewer(lubu.LubuViewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "包括古墓超时和前段对照")


def main(argv=None):
    try:
        args = _args(argv)
        cues = (lubu.sanctum.grotto.hammer.wood.axu.seven.golden.north.recruit.corner.CUES[:-1]
                + lubu.sanctum.grotto.hammer.wood.axu.seven.golden.north.recruit.CUES[:-1]
                + lubu.sanctum.grotto.hammer.wood.axu.seven.golden.north.CUES[:-1]
                + lubu.sanctum.grotto.hammer.wood.axu.seven.golden.CUES[:-1]
                + lubu.sanctum.grotto.hammer.wood.axu.seven.CUES[:-1]
                + lubu.sanctum.grotto.hammer.wood.axu.CUES[:-1]
                + lubu.sanctum.grotto.hammer.wood.CUES[:-1]
                + lubu.sanctum.grotto.hammer.CUES[:-1]
                + lubu.sanctum.grotto.CUES[:-1]
                + lubu.sanctum.CUES[:-1]
                + lubu.CUES[:-1] + CUES)
        wei._run_lesson(args, "古墓撤离、三熊阵与双首领登场", END, cues, DenViewer,
                        play, args.compare, "一人先走，另一人拾取。观察超时后两人的命数")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
