"""大陆 M204，沙摩柯后半战、木牛补给与古墓双人机关。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, hammer
else:
    import continuation, hammer

nj, wei, zh = hammer.nj, hammer.wei, hammer.zh
START, END = hammer.END, 170092
LOG = Path(__file__).with_name("grotto.json")
both = hammer.both

CHECKS = {
    160485: both(0x1ea2a0b8, "许褚坐压后看沙摩柯剩余血量", hp=(74, 74), chapter=6, boss=749, form1=None),
    160693: both(0xa9ce7403, "普通孔明恢复，血赵云在右边同线", hp=(74, 74), chapter=6, boss=712,
                 form1=None, pos1=(419, 167), pos2=(423, 164)),
    161366: both(0x46a53c1d, "右侧错开，避开正面首领攻击", hp=(74, 74), chapter=6, boss=566, timer=82),
    161981: both(0x40b90380, "分开两席，血赵云留在较低一线", hp=(74, 74), chapter=6, boss=490,
                 pos1=(346, 150), pos2=(151, 175)),
    162357: both(0x415edd94, "普通孔明向右拉开，血赵云留左", hp=(74, 74), chapter=6, boss=430, timer=72),
    162805: both(0xe09f55af, "脱离火线后再合围", hp=(74, 74), chapter=6, boss=403),
    163589: both(0x1b893772, "两席同一高度，继续错开出手", hp=(74, 74), chapter=6, boss=287,
                 pos1=(230, 188), pos2=(152, 188), score=(176597400, 39623300)),
    164597: both(0x3b423f26, "余血进入第一条，留好木牛", hp=(74, 74), chapter=6, boss=157, ox=(1, 0)),
    165465: both(0xdb02c7c4, "沙摩柯还剩六十六，别急着开盘", hp=(74, 74), chapter=6, boss=66, timer=42),
    165940: both(0xbe829c79, "沙摩柯还有三十血", hp=(74, 74), chapter=6, boss=30,
                 score=(176612400, 39653300)),
    165990: both(0x8c44e645, "确认血条归零，刚才的九连之后两人都没掉血", hp=(74, 74), chapter=6, boss=0,
                 team_score=216265700),
    166147: both(0xf3453e80, "等倒地动作结束，先清点谁有木牛", hp=(74, 74), chapter=6, ox=(1, 0),
                 slots=(8, 5)),
    166283: both(0x42d4bb98, "普通孔明还有一只木牛，现在选中的是许褚", hp=(74, 74), chapter=6, ox=(1, 0),
                 selected1="0x0232", panel1=None),
    166333: both(0x5d3966ec, "关盘后看木牛图标再按道具键", hp=(74, 74), chapter=6, selected1="0x0221",
                 panel1=None, ox=(1, 0)),
    166390: both(0x9d6a6527, "核对木牛余数与场上物资", hp=(74, 74), chapter=6, ox=(0, 0), gold=(1, 0),
                 lotus=(0, 1)),
    166486: both(0xa7299cd3, "先把补给分开捡，留心食物", hp=(78, 77), chapter=6, ground_gold=0,
                 ground_lotus=1),
    166644: both(0x2c14f4c5, "看谁吃到食物，核对金珠和铁莲花", hp=(94, 93), chapter=6, gold=(4, 0),
                 lotus=(0, 4)),
    166730: both(0x77161465, "血赵云补到一百一十二，普通孔明拿烟雾弹", hp=(94, 112), chapter=6,
                 smoke=(1, 0), gold=(4, 0), lotus=(0, 4)),
    166870: both(0xd9474083, "向上箭头出现，两人往中间靠", hp=(94, 112), chapter=6, timer=10,
                 pos1=(240, 189), pos2=(265, 194)),
    166962: nj.mark(0xd462dc8a, "进入古墓下一段"),
    167083: both(0xbdb2b8f4, "转场时血条尚未亮起，只看场景与气格", chapter=6, gauge=(1, 1)),
    167142: both(0x50786708, "画面恢复，确认两席体力和气量", hp=(94, 112), chapter=6, gauge=(1, 1),
                 pos1=(158, 174), pos2=(150, 179)),
    167180: both(0xbc93a9fc, "血赵云错开下沿，普通孔明向右起跑", hp=(94, 112), chapter=6, gauge=(1, 1),
                 pos1=(170, 173), pos2=(166, 178)),
    167417: both(0x11c0906c, "分开打蛇和蝎子，保持高低两线", hp=(94, 112), chapter=6, pos1=(143, 209),
                 pos2=(308, 199)),
    167955: both(0x2f9158e3, "普通孔明先用落雷术，盯住气量", hp=(94, 112), chapter=6, timer=92,
                 score=(176619200, 39653300), gauge=(1, 1)),
    168225: both(0x3461ef24, "血赵云有两格气，输入左、右加跳", hp=(94, 112), chapter=6, gauge=(1, 2),
                 pos2=(164, 212)),
    168363: both(0x37146742, "血赵云放过猛龙出闸后剩一格气", hp=(94, 112), chapter=6, gauge=(1, 1)),
    168395: both(0xe29f0a08, "右边刺球入场，血赵云准备起跳", hp=(94, 112), chapter=6, pos2=(383, 212)),
    168423: both(0x62077b29, "血赵云跳过刺球，两人保持不同高度", hp=(94, 112), chapter=6, pos1=(108, 217),
                 pos2=(400, 212)),
    168482: both(0xf5c7984d, "两边分担，别让两人一起被夹", hp=(94, 112), chapter=6, pos1=(92, 217),
                 pos2=(405, 215)),
    169132: both(0xb847c470, "确认普通孔明和血赵云各自剩余气量", hp=(94, 112), chapter=6, gauge=(0, 1),
                 score=(176629800, 39653800)),
    169464: both(0x22133ad2, "看到机关，普通孔明对准上沿，血赵云对准下方", hp=(94, 112), chapter=6,
                 pos1=(148, 202), pos2=(293, 209)),
    169620: both(0x5efbc617, "普通孔明贴上沿不动，血赵云踩下方", hp=(94, 112), chapter=6, pos1=(100, 127),
                 pos2=(150, 209)),
    169641: both(0xe9dfb35c, "第一处龙纹亮起，两人继续守位", hp=(94, 112), chapter=6, pos1=(100, 127),
                 pos2=(152, 209), timer=75),
    169706: both(0xe3ea81b4, "亮起期间别把站位移开", hp=(94, 112), chapter=6, pos1=(100, 127),
                 pos2=(150, 209)),
    169825: both(0x538abed1, "第二处龙纹亮起，计时重置，准备退开", hp=(94, 112), chapter=6, timer=10,
                 pos1=(100, 127), pos2=(150, 209)),
    169949: both(0x02b64019, "血赵云已往左避开，普通孔明准备向右下", hp=(94, 112), chapter=6, timer=9,
                 pos1=(102, 130), pos2=(25, 212)),
    170033: nj.mark(0xc4fb3610, "两人经过缺口"),
    170092: nj.mark(0xc6bd7d2b, "切入下一室，别在转场盲出招"),
}
CUES = (
    (START, "沙摩柯后半战"),
    (165990, "木牛补给"),
    (166870, "双人向上"),
    (168395, "刺球"),
    (169464, "两处机关"),
    (169825, "龙纹"),
    (169949, "通过缺口"),
    (END, "下一室"),
)
GUIDE = (
    (START, "许褚退场后仍有七百多血，先稳住两边"),
    (162357, "不要挤在火线上"),
    (165990, "确认沙摩柯倒下再开盘"),
    (166283, "看普通孔明背包，木牛在左上"),
    (166644, "分开接补给，复查余量"),
    (166870, "走中间向上出口"),
    (167180, "分开清蛇与蝎子"),
    (167955, "普通孔明先放落雷术"),
    (168225, "血赵云用猛龙出闸"),
    (168395, "看到右边刺球，血赵云起跳"),
    (169464, "普通孔明上，血赵云下"),
    (169620, "停稳等两边亮起"),
    (169825, "计时回十秒，血赵云先退开"),
    (169949, "普通孔明往右下，血赵云往右"),
    (END, "等两人重现"),
)
TRIALS = {}


def read_inputs(path=LOG):
    if START != 160309 or hammer.CHECKS[START].crc != 0xed37cb68:
        raise ValueError("需要许褚接完九连，沙摩柯还有七百九十八血")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, hammer.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = hammer.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class GrottoViewer(hammer.HammerViewer):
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
        cues = (hammer.wood.axu.seven.golden.north.recruit.corner.CUES[:-1]
                + hammer.wood.axu.seven.golden.north.recruit.CUES[:-1]
                + hammer.wood.axu.seven.golden.north.CUES[:-1]
                + hammer.wood.axu.seven.golden.CUES[:-1]
                + hammer.wood.axu.seven.CUES[:-1]
                + hammer.wood.axu.CUES[:-1]
                + hammer.wood.CUES[:-1]
                + hammer.CUES[:-1] + CUES)
        wei._run_lesson(args, "沙摩柯与古墓双人机关", END, cues, GrottoViewer,
                        play, args.compare, "先补给，再上下分工，等两处龙纹亮起")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
