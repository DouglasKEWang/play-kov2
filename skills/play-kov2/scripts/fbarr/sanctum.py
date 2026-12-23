"""大陆 M204，双人看仙鹤指路，抢时间打木人，进古墓见吕布。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, grotto
else:
    import continuation, grotto

nj, wei, zh = grotto.nj, grotto.wei, grotto.zh
START, END = grotto.END, 174410
LOG = Path(__file__).with_name("sanctum.json")
both = grotto.both

CHECKS = {
    170146: both(0x773e4172, "重现后先挡住正面，血赵云留一格起手", hp=(94, 112), chapter=6,
                 pos1=(216, 199), pos2=(184, 199), selected1="0x0230", gauge=(0, 1)),
    170191: both(0x863c76dd, "普通孔明下前攻击，血赵云准备猛龙出闸", hp=(94, 112), chapter=6,
                 pos1=(211, 180), pos2=(162, 180), gauge=(0, 0)),
    170256: both(0xb3544026, "左右错开清路，看敌方受击和两人血条", hp=(94, 112), chapter=6, hits=(3, 4),
                 gauge=(0, 0)),
    170450: both(0x742cf0ad, "核对普通孔明召出的夏侯惇", hp=(94, 112), chapter=6, form1="夏侯惇",
                 dun=(0, 0), gauge=(0, 0)),
    170775: both(0xfda036d0, "向右清兵，跟进前看两人是否同线", hp=(94, 112), chapter=6, form1="夏侯惇",
                 pos1=(313, 177), pos2=(180, 181)),
    170912: both(0x21119043, "看普通孔明是否退将，别误按两次道具键", hp=(94, 112), chapter=6, form1="夏侯惇",
                 slots=(7, 5)),
    171128: both(0x21257188, "先扫地面确认书的归属", hp=(94, 112), chapter=6, ground_manual=0,
                 manual=(0, 1), timer=90),
    171244: both(0x559427a8, "等白鹤出现，确认道家密本还在不在地上", hp=(94, 112), chapter=6,
                 manual=(0, 1), ground_manual=0),
    171341: both(0x19084eee, "血赵云的背包多了一本道家密本", hp=(94, 112), chapter=6, manual=(0, 1),
                 slots=(7, 6)),
    171410: both(0x7a76e29d, "第一批仙鹤出现时用掉道家密本，核对余量", hp=(94, 112), chapter=6,
                 manual=(0, 0), slots=(7, 5)),
    171442: both(0x03a8e9a0, "等火焰消退，盯住哪只仙鹤转向", hp=(94, 112), chapter=6, timer=87),
    171549: both(0xe34f9c3d, "四个出口亮起，这次走右上", hp=(94, 112), chapter=6, timer=11,
                 pos1=(294, 177), pos2=(216, 171)),
    171579: both(0x85051972, "普通孔明先离开石柱，血赵云开盘找铁莲花", hp=(94, 112), chapter=6,
                 panel2="items", selected2="0x022D", lotus=(0, 4)),
    171636: both(0x104ad00d, "右上冲刺，两席走同一个出口", hp=(94, 112), chapter=6, selected2="0x022D",
                 lotus=(0, 4)),
    171734: nj.mark(0x2f24e8ea, "两人进门后松手，等转场"),
    171876: nj.mark(0xf15d1da2, "不在黑屏里排长连招"),
    172013: both(0x5e7c8b99, "贴上沿避第一批落地的木人，先确认四枚铁莲花", hp=(94, 112), chapter=6,
                 selected2="0x022D", lotus=(0, 4), weapon1="0x0261", pos1=(163, 144), pos2=(174, 144)),
    172051: both(0x0759524f, "普通孔明调整朝向，血赵云留一点空间", hp=(94, 112), chapter=6,
                 pos1=(156, 144), pos2=(183, 144)),
    172111: both(0xff359e1b, "先看巫羽与木人的距离", hp=(94, 112), chapter=6, weapon1="0x0261", timer=98),
    172217: both(0xd9c9bc07, "普通孔明朝木人出手，血赵云分批投铁莲花", hp=(94, 112), chapter=6,
                 lotus=(0, 1), weapon1="0x0261", hits=()),
    172304: both(0x1fab5aab, "铁莲花数量继续下降，别丢整叠", hp=(94, 112), chapter=6, lotus=(0, 0),
                 timer=96),
    172393: both(0x13cfad74, "留意还有没有落单的木人", hp=(94, 112), chapter=6, lotus=(0, 0), timer=95),
    172501: both(0xba6a9785, "四枚都用完后检查血量，继续等掉落", hp=(94, 112), chapter=6, lotus=(0, 0),
                 score=(176799800, 39694600)),
    172571: both(0x7d73a8d6, "九十三秒，最后一批木人散开", hp=(94, 112), chapter=6, timer=93,
                 score=(176823800, 39694600)),
    172691: both(0xd2e808e4, "站稳等第二批仙鹤，别提前进门", hp=(94, 112), chapter=6, pos1=(329, 186),
                 pos2=(None, None)),
    172846: both(0x35f46c4f, "地面道家法典与前一间的道家密本不同", hp=(94, 112), chapter=6, ground_canon=1,
                 ground_manual=0, timer=91),
    172914: both(0xaf08abe7, "血赵云拾取道家法典，核对背包", hp=(94, 112), chapter=6, canon=(0, 1),
                 slots=(7, 5)),
    172968: both(0x9f6b9c4c, "五格盘左上，核对道家法典图标", hp=(94, 112), chapter=6, panel2="items",
                 selected2="0x0229", canon=(0, 1)),
    172986: both(0x9bd0efef, "关盘再用，避免误开下一个物品", hp=(94, 112), chapter=6, panel2=None,
                 selected2="0x0229", canon=(0, 1)),
    173068: both(0x9c27c686, "道家法典已消耗，等旋风过去", hp=(94, 112), chapter=6, canon=(0, 0),
                 slots=(7, 4)),
    173193: both(0xb354ef4b, "这次走右下，按时间一起冲", hp=(94, 112), chapter=6, timer=10,
                 pos1=(329, 190), pos2=(224, 173)),
    173349: nj.mark(0x165107ed, "两席进门后松开所有按键"),
    173579: both(0xa1d05ec7, "看到白虎和人物，两人都没少血", hp=(94, 112), chapter=6, timer=99,
                 pos1=(175, 204), pos2=(186, 212)),
    174217: both(0x2e1fccb2, "吕布登场，先确认是哪一条路线", hp=(94, 112), chapter=6, gauge=(1, 0),
                 score=(176823800, 39694600)),
    174410: both(0x25790182, "四条血合计一千四百零八，普通孔明有一格气", hp=(94, 112), chapter=6,
                 boss=1408, boss_name="吕布", boss_width=1408, gauge=(1, 0), score=(176823800, 39694600)),
}
CUES = (
    (START, "火焰与仙鹤"),
    (171341, "道家密本"),
    (171549, "右上"),
    (172013, "木人"),
    (172846, "道家法典"),
    (173193, "右下"),
    (END, "普通吕布"),
)
GUIDE = (
    (START, "松手等人物出现"),
    (170146, "普通孔明下前攻击，血赵云猛龙出闸"),
    (170450, "普通孔明换夏侯惇，别挡住物品"),
    (171341, "第一间拿道家密本，看仙鹤再用"),
    (171549, "这次右上，普通孔明先绕柱"),
    (172013, "贴上沿，确认铁莲花和巫羽"),
    (172217, "一枚一枚投，留意木人位置"),
    (172571, "九十三秒清完，等下一本书"),
    (172846, "血赵云接道家法典"),
    (172986, "关盘按道具键，等旋风消退"),
    (173193, "这次右下，双人过门"),
    (173579, "白虎出现，留好普通孔明的气"),
    (END, "核对吕布血条"),
)
TRIALS = {}


def read_inputs(path=LOG):
    if START != 170092 or grotto.CHECKS[START].crc != 0xc6bd7d2b:
        raise ValueError("需要两处龙纹点亮后进入石室")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, grotto.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = grotto.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class SanctumViewer(grotto.GrottoViewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "包括前段对照")


def main(argv=None):
    try:
        args = _args(argv)
        cues = (grotto.hammer.wood.axu.seven.golden.north.recruit.corner.CUES[:-1]
                + grotto.hammer.wood.axu.seven.golden.north.recruit.CUES[:-1]
                + grotto.hammer.wood.axu.seven.golden.north.CUES[:-1]
                + grotto.hammer.wood.axu.seven.golden.CUES[:-1]
                + grotto.hammer.wood.axu.seven.CUES[:-1]
                + grotto.hammer.wood.axu.CUES[:-1]
                + grotto.hammer.wood.CUES[:-1]
                + grotto.hammer.CUES[:-1]
                + grotto.CUES[:-1] + CUES)
        wei._run_lesson(args, "仙鹤指路与古墓吕布", END, cues, SanctumViewer,
                        play, args.compare, "第一本看火焰，第二本看旋风，按本局指向进门")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
