"""大陆 M204，高分线两人走江陵道。黄盖救援与血赵云枪尾的五种输入对照。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, recruit
else:
    import continuation, recruit

nj, wei, zh = recruit.nj, recruit.wei, recruit.zh
START, END = recruit.END, 104263
LOG = Path(__file__).with_name("rescue.json")


def both(crc, text, **fields):
    return recruit.both(crc, text, hp=(68, 79), **fields)


CHECKS = {
    101465: both(0x7d2834f3, "黄盖在右边，准备把敌人留在左边", prompt="dialogue",
                 pos1=(167, 164), pos2=(165, 169)),
    101485: both(0xff4b5069, "等救援计时开始，两人分开", pos1=(167, 164), pos2=(163, 169),
                 timer=29, militia=(0, 1)),
    101560: both(0x8f11abe3, "孔明朝左挡兵，血赵云只用一次民兵策", militia=(0, 0), xu=(0, 1)),
    101771: both(0xc994ba40, "继续把战场往左上拉", pos2=(31, 170), timer=27),
    102034: both(0x7876b576, "从这里分开验证枪尾误伤，主线两人立即走开", pos2=(272, 141),
                 weapon2="0x0243", timer=24),
    102083: both(0xab4b6966, "血赵云离开黄盖，主线与对照位置已经不同", pos2=(160, 141),
                 weapon2="0x0243"),
    102094: both(0x0465d1bd, "枪尖和枪尾都已离开黄盖", pos2=(115, 141)),
    102218: both(0xcac0ea32, "无失败对白，两人继续向左截兵", prompt=None, pos2=(169, 180),
                 timer=22),
    102585: both(0x393425da, "右侧兵往左时才回头", pos1=(4, 201), pos2=(127, 176), timer=19),
    102759: both(0xd08fa774, "血赵云拦路，孔明准备收铁莲花", lotus=(1, 0)),
    102923: both(0x1dbd8213, "孔明两枚铁莲花，用完前别连按道具键", lotus=(2, 0), lamp=(1, 0)),
    103094: both(0xaf018edf, "孔明移到右侧等最后的盾兵", pos1=(415, 197), pos2=(88, 184)),
    103189: both(0x2aba4d26, "面朝左挡住冲击再下前攻击", pos1=(284, 151), pos2=(267, 184),
                 timer=13),
    103429: both(0xd833f6b0, "等黄盖开口，注意对白的内容", prompt="dialogue", timer=10),
    103519: both(0x963f674d, "看见邀请再走，别把失败对白当作上车指令", prompt="dialogue",
                 timer=10, score=(154411700, 20113300)),
    103919: both(0xaa7a773b, "从右下出发，确认已切场", timer=59, section=3),
    104263: both(0x60ebd325, "两人已上车，还带一盏灯和一次徐晃", xu=(0, 1), lotus=(2, 0),
                 lamp=(1, 0), section=3, score=(154411700, 20113300)),
}
CUES = ((START, "投 B"), (101485, "救黄盖"), (102034, "枪尾"), (102923, "铁莲花"),
        (103189, "格挡"), (103519, "上车邀请"), (END, "马车"))
GUIDE = (
    (101485, "两人投 B，等救援开始"),
    (102034, "孔明向左拦人，血赵云用民兵策"),
    (102218, "离开黄盖再挥枪，避免枪尾扫中他"),
    (102923, "两人在左边守路，孔明收一枚铁莲花"),
    (103189, "孔明到右边回头挡盾兵"),
    (103519, "挡后下前攻击，确认黄盖邀请"),
    (END, "从右下方上车，复核余量"),
)
TRIALS = {
    102034: {
        "reverse": ([
            (49, 0, 0), (4, 0, 80), (131, 0, 0),
        ], "左加攻击", {
            102083: both(0x4ee6fb9c, "同处右上，孔明不动，血赵云拿红缨梨花枪", pos1=(6, 167),
                         pos2=(297, 141), weapon2="0x0243"),
            102094: both(0x4b6b97a7, "黄盖中了身后的枪尾", pos2=(282, 141)),
            102218: both(0x4fcb6682, "出现见死不救的对白", prompt="dialogue", timer=23),
        }),
        "wait": ([
            (184, 0, 0),
        ], "不按", {
            102083: both(0x4ee6fb9c, "同处右上，孔明不动，血赵云拿红缨梨花枪", pos1=(6, 167),
                         pos2=(297, 141), weapon2="0x0243"),
            102094: both(0x1c98a5d5, "血赵云和孔明都松手", pos2=(289, 141)),
            102218: both(0xd62ba073, "到同一时刻没有对白", prompt=None, timer=22),
        }),
        "normal": ([
            (49, 0, 0), (4, 0, 64), (131, 0, 0),
        ], "原地普通攻击", {
            102083: both(0x4ee6fb9c, "同处右上，孔明不动，血赵云拿红缨梨花枪", pos1=(6, 167),
                         pos2=(297, 141), weapon2="0x0243"),
            102094: both(0x6d1e1f32, "只按攻击四帧", pos2=(249, 141)),
            102218: both(0xf68ef077, "没有出现失败对白", prompt=None, timer=22),
        }),
        "lift": ([
            (49, 0, 0), (4, 0, 8), (4, 0, 68), (127, 0, 0),
        ], "下上攻击", {
            102083: both(0x4ee6fb9c, "同处右上，孔明不动，血赵云拿红缨梨花枪", pos1=(6, 167),
                         pos2=(297, 141), weapon2="0x0243"),
            102094: both(0x6633f09a, "这一次单独试了下上攻击", pos2=(278, 147)),
            102218: both(0x5ff5b5fd, "同一时刻没有对白", prompt=None, timer=22),
        }),
        "away": ([
            (49, 0, 0), (12, 0, 16), (4, 0, 80), (119, 0, 0),
        ], "先离开十二帧再打", {
            102083: both(0x4ee6fb9c, "同处右上，孔明不动，血赵云拿红缨梨花枪", pos1=(6, 167),
                         pos2=(297, 141), weapon2="0x0243"),
            102094: both(0xa04ff8ba, "往左移开，下一刻才出招", pos2=(269, 141)),
            102218: both(0x690eeefd, "这次左加攻击没有伤到黄盖", prompt=None, timer=22),
        }),
    },
}



def read_inputs(path=LOG):
    if START != 100959 or recruit.CHECKS[START].crc != 0x32f3210f:
        raise ValueError("需要赤壁高分分路")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, recruit.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = recruit.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class RescueViewer(recruit.RecruitViewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "含前段和救援的五种输入对照")


def main(argv=None):
    try:
        args = _args(argv)
        wei._run_lesson(args, "江陵道 · 护黄盖", END, recruit.corner.CUES[:-1] + recruit.CUES[:-1] + CUES, RescueViewer,
                        play, args.compare, "上车前的误伤")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
