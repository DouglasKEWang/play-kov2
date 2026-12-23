"""大陆 M204 第六章。山寨清阵，夏侯惇和徐晃同场打孟优，三令与一令的选择。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, huarong
else:
    import continuation, huarong

nj, wei, zh = huarong.nj, huarong.wei, huarong.zh
START, END = huarong.END, 144589
LOG = Path(__file__).with_name("mengyou.json")


def both(crc, text, hp, **fields):
    return nj.mark(crc, text, chapter=6, lives=(2, 2), hp=hp, **fields)


CHECKS = {
    134060: nj.mark(0x9a053a2d, "五章结算还在跳字，先别把显示数额加到总分上",
                    score=(21987500, 14545700)),
    134548: nj.mark(0xdc561667, "按两席实际积分复算，合计七千四百零三万三千六百",
                    score=(38064200, 35969400), team_score=74033600),
    135039: both(0x76d35947, "第六章山寨开局，再查奖励已入账", hp=(47, 27), team_score=74033600),
    135136: both(0xf7d2479c, "新章开战，保留上章带来的牛金和徐晃", hp=(47, 27), section=0, niu=(1, 0),
                 xu=(0, 1)),
    135351: both(0x78a8049d, "破拒马后穿过，提防上面的投石车", hp=(47, 27), gauge=(0, 1)),
    136064: both(0xc11dee45, "两席朝左预备格挡，留意两边的冲撞", hp=(47, 27), pos1=(61, 197),
                 pos2=(192, 160)),
    136158: both(0xd76a3a95, "看清下一个空档，准备错线", hp=(47, 27), gauge=(0, 1)),
    136250: both(0xfbcb620b, "血赵云用猛龙出闸清路，孔明撤开", hp=(47, 27), pos1=(188, 205), pos2=(128, 148)),
    136383: both(0x9c9ad251, "过去后核对两人血量", hp=(47, 27), score=(38065700, 35996300)),
    137930: both(0x944f417e, "蛮兵列阵，两席先靠近", hp=(47, 27), gauge=(1, 0)),
    138008: both(0x2bc1ee04, "孔明已有一格，先别急着放", hp=(47, 27), pos1=(200, 167), pos2=(290, 167),
                 gauge=(1, 0)),
    138039: both(0x142bf0ca, "敌兵集中了，孔明左右跳放落雷术", hp=(47, 27), pos1=(226, 168), pos2=(177, 168)),
    138176: both(0x681c9d5e, "孔明增加四万三千分，两人没受伤", hp=(47, 27), score=(38124200, 36006800),
                 gauge=(0, 0)),
    138308: both(0x1a34b64b, "饭团交给血量较低的血赵云", hp=(47, 27), rice=1),
    138371: both(0x48e9bdde, "收下饭团，血赵云增加十六", hp=(47, 43), rice=0),
    138640: both(0x7635d76c, "孟优登场，核对两层血和两枚将军印", hp=(47, 43), boss_name="孟优",
                 boss_width=704, boss=704, dun=(1, 0), xu=(0, 1)),
    138698: both(0xdfc77453, "两席分别选夏侯惇和徐晃", hp=(47, 43), selected1="0x0230", selected2="0x0231"),
    138990: both(0xab7844cb, "确认选中物品，先让血赵云召徐晃", hp=(47, 43), selected2="0x0231", xu=(0, 1),
                 gauge=(1, 0)),
    139094: both(0x20310cda, "血赵云已变身，徐晃用空", hp=(47, 43), form2="徐晃", xu=(0, 0), boss=701),
    139211: both(0xc4d6807f, "孔明准备清杂兵，别让队友被包围", hp=(47, 43), form2="徐晃", boss=644),
    139402: both(0xb8538111, "落雷术后气空，改靠将令", hp=(47, 43), form2="徐晃", gauge=(0, 0)),
    139801: both(0x5c258396, "准备召夏侯惇，留牛金给后面", hp=(47, 43), boss=639, selected1="0x0230",
                 dun=(1, 0), niu=(1, 0)),
    139877: both(0x5b7ff9b6, "两席同时是降将，核对余量", hp=(47, 43), form1="夏侯惇", form2="徐晃",
                 dun=(0, 0), xu=(0, 0), boss=639),
    140021: both(0x702c0798, "靠近后分别出招，注意象的方向", hp=(47, 43), form1="夏侯惇", form2="徐晃",
                 boss=583),
    140165: both(0x1a1a06c4, "输出中，留意孔明的血", hp=(46, 43), form1="夏侯惇", form2="徐晃", boss=514),
    140309: both(0xf1c2b786, "血赵云已经回来，孔明仍然是夏侯惇", hp=(46, 43), form1="夏侯惇", form2=None,
                 boss=416, score=(38155000, 36050600)),
    140821: both(0x1b0b75d8, "孟优进入最后一层", hp=(46, 43), boss=299),
    141589: both(0x6aaad97c, "段号已换，夏侯惇也已退场", hp=(46, 43), section=2, form1=None, form2=None,
                 boss=297),
    142583: both(0xe4dfe2f1, "切回本体，防左侧的冲撞", hp=(45, 41), boss=195, gauge=(0, 0)),
    142955: both(0xf4206431, "孟优离象，检查余血", hp=(45, 32), boss=149),
    143149: both(0xd9b2681a, "两人被挤在同线，准备保命", hp=(45, 32), boss=149, gauge=(0, 0)),
    143268: both(0x15a1206a, "同时按攻击和跳，各掉八点血", hp=(37, 24), boss=107),
    143833: both(0x9e72d55f, "还有四十一，注意场边飞来的杂兵", hp=(37, 24), boss=41),
    143946: both(0x7d62f060, "首领血条已空，等小兵走完", hp=(37, 24), boss=0),
    144109: both(0xb407721a, "清杂兵后再分配，不要漏甲", hp=(37, 24), boss=0),
    144277: both(0xd6cc51b7, "找军令状和藤甲，先看各自的令和血量", hp=(37, 24), refill=1, dun=(0, 0),
                 he=(1, 0), niu=(1, 0), xu=(0, 0), treasure=(5000, 30000), armor=("0x026B", "0x026C")),
    144371: both(0x6dd2e1f2, "血赵云捡到三万分，留白牌给孔明", hp=(37, 24), score=(38194900, 36109300),
                 refill=1),
    144424: both(0xbd8b6c66, "孔明换蛮王藤甲。两人都有零次令，选择给谁", hp=(37, 24),
                 armor=("0x026F", "0x026C"), refill=1, dun=(0, 0), he=(1, 0), niu=(1, 0), xu=(0, 0)),
    144471: both(0xe09a014b, "选孔明，夏侯惇、张郃和牛金各加一次", hp=(37, 59), refill=0, dun=(1, 0),
                 he=(2, 0), niu=(2, 0), xu=(0, 0)),
    144525: both(0x7188a883, "血赵云回血三十八，孔明保住两盏灯", hp=(37, 62), lamp=(2, 0)),
    144589: both(0x4d1c05c9, "出发前孔明留第八格给神龙古水，血赵云取金珠和分数", hp=(37, 62), lamp=(2, 0),
                 lotus=(1, 0), gold=(0, 2), water=(0, 0), used=(7, 5), score=(38194900, 36114300)),
}
CUES = ((START, "五章末"), (134548, "结算"), (135039, "山寨"), (138039, "清阵"),
        (138640, "孟优"), (139877, "双将"), (142955, "离象"), (143946, "清场"),
        (144424, "军令状"), (END, "下桥前"))
GUIDE = (
    (135039, "五章看结算，等入账再算分差"),
    (136383, "穿过投石车，提防两边突击"),
    (138039, "移到同一条线，看到队长进入攻击范围再放落雷术"),
    (138371, "低血的血赵云取饭团"),
    (138990, "见孟优，先选定夏侯惇和徐晃"),
    (139877, "血赵云先出徐晃，孔明用完气后再叫夏侯惇"),
    (140309, "双将并肩，夏侯惇下上跳、徐晃下前攻击"),
    (142955, "离象后仍有近身攻击，换线进攻"),
    (143946, "被围时注意同时解围的血量代价"),
    (144424, "拾藤甲，找军令状，先算两人各能补几次"),
    (END, "三令给孔明补，血赵云吃包子"),
)
TRIALS = {
    144424: {
        "xu": ([
            (19, 16, 16), (7, 16, 4), (4, 16, 64), (9, 16, 0), (23, 0, 0),
        ], "让血赵云先捡军令状", {
            144450: both(0x16d533b3, "徐晃仍然用空，确认地上的竖牌", hp=(37, 24), refill=1, xu=(0, 0)),
            144486: both(0x7687e6ed, "只有徐晃恢复一次，孔明三种令不变", hp=(37, 24), refill=0, xu=(0, 1),
                         dun=(0, 0), he=(1, 0), niu=(1, 0)),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 133012 or huarong.CHECKS[START].crc != 0x99360622:
        raise ValueError("需要从华容道过关的双人路线")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, huarong.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = huarong.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class MengyouViewer(huarong.HuarongViewer):
    checks = CHECKS

    def preview(self, g, p1mask, p2mask, label):
        if g.frame in CHECKS:
            self._force = True
        super().preview(g, p1mask, p2mask, label)

    def _refresh(self, masks, label, state):
        super()._refresh(masks, label, state)
        if self.frame <= START:
            return
        boss = state.get("boss")
        self._detail = label
        if boss:
            self._detail = f"{boss['name']}    {boss['hp_pixels']} / {boss['hp_width']}"
        elif any(v["kind"] == "seal_refill" for v in state.get("drops", ())):
            self._detail = "军令状可用，救回徐晃还是补三枚令"
        self._caption_line()


def _args(argv):
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "同时对照华容道落剑、孟优战后军令状给血赵云")


def main(argv=None):
    try:
        args = _args(argv)
        wei._run_lesson(args, "山寨 · 徐晃和夏侯惇", END, huarong.CUES[:-1] + CUES, MengyouViewer,
                        play, args.compare, "核对余血和令牌")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
