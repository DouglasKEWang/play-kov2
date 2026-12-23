"""大陆 M204 第六章油江。下桥、分工清水兵、岸边核实神龙古水，再过虎群。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, mengyou
else:
    import continuation, mengyou

nj, wei, zh = mengyou.nj, mengyou.wei, mengyou.zh
START, END = mengyou.END, 150949
LOG = Path(__file__).with_name("raft.json")


def both(crc, text, **fields):
    return nj.mark(crc, text, chapter=6, lives=(2, 2), hp=(37, 62), **fields)


CHECKS = {
    144693: both(0x1f4d076a, "孔明冲桥，血赵云准备先停，别往右跑掉", pos1=(194, 200),
                 pos2=(269, 200)),
    144728: both(0x82e395d9, "两席靠近下箭头，开始同时向下", pos1=(266, 184), pos2=(282, 200),
                 timer=5),
    144760: both(0xbc68a0a8, "两人往下，别让其中一人卡在最右边", phase=4),
    145050: both(0x771d5e36, "油江迎击水兵，确认倒计时五十", phase=4, timer=50),
    145422: both(0xa0e962b2, "孔明先清水兵，观察气和分数", gauge=(0, 0),
                 score=(38221900, 36114300)),
    146414: both(0xa1978514, "第二波，血赵云负责右边", hits=(4,), pos2=(372, 165)),
    147110: both(0xed14b017, "右下有火焰弹，中间是金珠，烟在上方", ground_smoke=1,
                 ground_gold=1, fire=(0, 1)),
    147206: both(0xbb59a9dd, "血赵云加一枚火焰弹、一枚烟雾弹", fire=(0, 2), smoke=(0, 1),
                 used=(7, 6)),
    147442: both(0xf098a872, "两人沿上沿交错攻击，继续看各自血条", hits=(2, 3)),
    148477: both(0x156637b3, "筏到尽头，等自动跳上岸", timer=49),
    148699: both(0x41797462, "看右上角的洞口，清场前不用进", pos1=(225, 202), pos2=(245, 217)),
    148794: both(0x7f373ee8, "左边带铲的胖兵和右边另一名胖兵一起出现", pos1=(288, 202),
                 pos2=(302, 217), gauge=(1, 0)),
    148878: both(0xad17aa6d, "孔明左右跳，先用落雷术压两边", hits=(2,)),
    148916: both(0x7802065b, "注意左边敌人的起身，右边先看掉落", score=(38264500, 36173700)),
    149021: both(0xd0debc4e, "右边落下的是烟雾弹，神龙古水未出现", ground_smoke=1, water=(0, 0)),
    149158: both(0x8e500d4b, "看到左边胖兵回头，孔明先贴上沿", pos1=(35, 152),
                 pos2=(322, 152)),
    149199: both(0xbe92699d, "孔明向左出下前攻击，血赵云与他拉开", pos1=(44, 152),
                 pos2=(329, 152)),
    149244: both(0xc5f7daf4, "左侧胖兵中招，留在左上别急着走", hits=(2,)),
    149297: both(0x941cad3a, "确认分数增加，再等掉落", score=(38269500, 36173700),
                 water=(0, 0)),
    149382: both(0x7f591f55, "左上神龙古水，右侧烟雾弹，先别按道具键", drop="0x021B",
                 drop_xy=(39, 146), ground_smoke=1, water=(0, 0)),
    149402: both(0xf0d0cc7f, "孔明留在神龙古水旁，等老虎冲过来前按攻击", pos1=(33, 151),
                 drop_xy=(39, 146), used=(7, 6)),
    149432: both(0x288cc784, "神龙古水入孔明第八格，背包已满", water=(1, 0), used=(8, 6),
                 niu=(2, 0), lamp=(2, 0)),
    149536: both(0x991a6c31, "两席别往同一条线逃，提防老虎折返", water=(1, 0)),
    149952: both(0xdcfecc9d, "还有老虎，不要提前走", section=5, hits=(2,)),
    150138: both(0xd0aa2a5c, "下方来虎，马上两人往上走", pos1=(310, 216), pos2=(249, 216)),
    150216: both(0x5e48d900, "两席都在上沿", pos1=(236, 141), pos2=(247, 141)),
    150474: both(0xf72af6ee, "虎已回头，孔明向左出招，血赵云接下上攻击", gauge=(0, 0)),
    150553: both(0xb6133720, "回击后等上箭头出现", score=(38272500, 36220900), hits=(3, 4)),
    150648: both(0x4a92f645, "见上箭头才进入古墓，水和两盏七星灯还在", timer=11, lamp=(2, 0),
                 water=(1, 0)),
    150949: both(0x4c15cecc, "古墓开场，保持两席血量，先往左上躲滚锤", timer=99,
                 score=(38272500, 36220900), water=(1, 0), gauge=(0, 1), phase=2),
}
CUES = ((START, "木桥"), (144728, "往下"), (145050, "水兵"), (147110, "分配"),
        (148794, "两胖兵"), (148916, "看左侧"), (149382, "神龙古水"), (149432, "收好"),
        (150138, "避虎"), (150648, "进洞"), (END, "古墓"))
GUIDE = (
    (144760, "1P 稍慢，2P 先停，两人靠近黄箭头向下"),
    (146414, "上筏时对付冲来的水兵，打够一格留给岸边"),
    (147442, "血赵云捡火焰弹和烟雾，孔明不占最后一格"),
    (148794, "到岸先认两侧的兵，留意左边拿铲的"),
    (148916, "孔明左右跳放落雷术"),
    (149297, "孔明向左，血赵云向右，别遮住掉落物"),
    (149432, "认准神龙古水按 A，右边还有烟雾弹"),
    (150216, "清驯兽师和虎群，注意反扑，提前向上换线"),
    (150648, "没有敌人了再接近上箭头"),
    (END, "两人靠近中间，向上进古墓"),
)
TRIALS = {
    148916: {
        "bank": ([
            (15, 4, 4), (22, 4, 32), (9, 4, 0), (9, 16, 0), (35, 0, 0),
            (24, 32, 4), (4, 8, 4), (4, 24, 4), (4, 80, 80), (9, 0, 0),
            (4, 0, 64), (9, 0, 0), (4, 0, 64), (9, 0, 0), (4, 8, 64),
            (4, 40, 0), (4, 96, 0), (161, 0, 0), (4, 8, 80), (4, 24, 0),
            (4, 80, 0), (4, 0, 64), (9, 0, 0), (4, 0, 64), (6, 0, 0),
            (2, 8, 0), (2, 8, 8), (2, 40, 8), (2, 40, 68), (2, 96, 68),
            (2, 96, 0), (198, 0, 0),
        ], "让出左侧视野，确认拿铲胖兵掉的是神龙古水", {
            149006: both(0xa7f55e9c, "单独看仍在动的拿铲胖兵", ground_smoke=1),
            149250: both(0x39ab4f6a, "两人站远一点，看清敌人走近", pos1=(210, 154), pos2=(300, 148)),
            149327: both(0x540d4940, "孔明左击，胖兵被打向左边", score=(38269500, 36173700)),
            149457: both(0xa383ef82, "神龙古水留在左上，右边还是烟雾弹", drop_xy=(39, 152),
                         ground_smoke=1),
            149495: both(0x913034c5, "老虎和驯兽师进来时神龙古水已经在地上", drop="0x021B", water=(0, 0)),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 144589 or mengyou.CHECKS[START].crc != 0x4d1c05c9:
        raise ValueError("需要孟优战后留好第八格")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, mengyou.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = mengyou.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class RaftViewer(mengyou.MengyouViewer):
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
        if any(v.get("item_id") == zh.WATER for v in state.get("drops", ())):
            self._detail = "左上神龙古水，右边烟雾弹，等水落地按 A"
        self._caption_line()


def _args(argv):
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "加看筏尾另一种站位、孟优补令、华容道避剑")


def main(argv=None):
    try:
        args = _args(argv)
        wei._run_lesson(args, "油江 · 靠岸拿神龙古水", END, mengyou.CUES[:-1] + CUES, RaftViewer,
                        play, args.compare, "到古墓入口")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
