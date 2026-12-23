"""大陆 M204，北彝陵到曹操战，一张军令状给持有的每位降将补一次。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, golden
else:
    import continuation, golden

nj, wei, zh = golden.nj, golden.wei, golden.zh
START, END = golden.END, 140935
LOG = Path(__file__).with_name("seven.json")
both = golden.both

CHECKS = {
    130102: both(0x011c6067, "先追到右下，曹操未倒", hp=(104, 79), second_hp=1006),
    130249: both(0xf5a31549, "两人离开剑线再反打", hp=(104, 79), pos1=(437, 140), pos2=(398, 141)),
    130493: both(0x0f485e14, "先留着程昱", hp=(104, 79), cheng=(1, 0), second_hp=954),
    130939: both(0x7b4f9e5e, "夏侯惇和徐晃同时在场，确认两令都已灰", hp=(104, 79), form1="夏侯惇",
                 form2="徐晃", dun=(0, 0), xu=(0, 0), spent1=((1, "0x0230"),), spent2=((4, "0x0231"),),
                 second_hp=838),
    131474: both(0x5669d4fd, "左右分开追击", hp=(104, 79), second_hp=718, pos1=(436, 151), pos2=(82, 145)),
    131949: both(0x62ae3ee5, "血赵云已回来", hp=(104, 79), form1="夏侯惇", form2=None, second_hp=562),
    132290: both(0x916b7b47, "两人到左下角", hp=(104, 79), second_hp=506, pos1=(36, 220), pos2=(32, 220)),
    132731: both(0xe6031a50, "准备选张郃", hp=(104, 79), second_hp=506, he=(1, 0), cheng=(1, 0)),
    132931: both(0x775f1dd2, "张郃在场，程昱还在背包", hp=(104, 79), form1="张郃", he=(0, 0), cheng=(1, 0)),
    133353: both(0xd87aeb3e, "留意斜向落剑", hp=(104, 79), pos1=(343, 193), pos2=(66, 165)),
    133465: both(0xc369ecd6, "孔明席开始掉血", hp=(96, 79), form1="张郃"),
    134529: both(0x6f412ae9, "让开上下两条剑路", hp=(82, 69), timer=46),
    135859: both(0xbf661be3, "倒计时三十二秒", hp=(72, 59), timer=32),
    136343: both(0xed33ed9d, "打开六格盘，左上选许褚", hp=(62, 59), chu=(2, 0), cheng=(1, 0)),
    136374: both(0xd97c5371, "关盘，确认令还有一次", hp=(62, 59), panel_sel1=7, chu=(2, 0)),
    136445: both(0x019b0586, "看许褚出场，再输入下上跳", hp=(62, 59), form1="许褚", chu=(1, 0)),
    136574: both(0x3f902c9d, "双锤横扫，注意地上的剑", hp=(52, 49), form1="许褚"),
    136884: both(0x6cb53ac6, "别再原地硬扛", hp=(52, 49), pos1=(195, 194), pos2=(422, 117)),
    137103: both(0x5dc6776f, "准备退场，许褚还剩一次", hp=(42, 39), form1="许褚", chu=(1, 0), used=(6, 5)),
    137267: both(0x15886ab6, "孔明回来，双方沿上方拉开", hp=(42, 39), form1=None, pos1=(411, 117),
                 pos2=(54, 117)),
    137390: both(0xe9a80005, "两人保命，七枚令都留着", hp=(42, 39), he=(0, 0), niu=(1, 0), cheng=(1, 0),
                 xu=(0, 0), chu=(1, 0), caoren=(0, 1), dun=(0, 0)),
    137513: both(0x9810674c, "曹操被击飞，血条归零"),
    137647: both(0xa775cbb5, "地上还有剑，别急着靠拢", hp=(42, 39), pos1=(258, 214), pos2=(184, 172)),
    137956: both(0x3b2c0624, "往左下撤避", hp=(42, 39), pos1=(29, 214), pos2=(61, 218)),
    138030: both(0x4cd28848, "过对白，准备交令", hp=(42, 39), timer=17),
    138650: both(0x0f5fecbd, "先确认白牌仍在、孔明有两空格", hp=(42, 39), used=(6, 5),
                 spent1=((1, "0x0230"), (3, "0x0233")), spent2=((4, "0x0231"),), lamp=(1, 0),
                 caoren=(0, 1), score=(155068800, 20793000)),
    138729: both(0x81c7b039, "血赵云选中灰色徐晃，跳和选物同按", hp=(42, 39), panel_sel2=None,
                 spent2=((4, "0x0231"),)),
    138796: both(0xb981d4a5, "再给曹仁，孔明开始左移", hp=(42, 39), used=(6, 4), caoren=(0, 1)),
    138860: both(0x6d73f12d, "孔明先拿到灰徐晃，再点攻击", hp=(42, 39), used=(7, 3),
                 spent1=((1, "0x0230"), (3, "0x0233"), (7, "0x0231"))),
    138896: both(0x0ea2b939, "八格已满，七将加七星灯在同一席", hp=(42, 39), lamp=(1, 0), used=(8, 3),
                 spent1=((1, "0x0230"), (3, "0x0233"), (7, "0x0231")), caoren=(1, 0), refill=1),
    138949: both(0xc1e43318, "孔明点攻击拿白牌，血赵云去右侧吃补品", hp=(42, 39), pos1=(153, 169),
                 pos2=(286, 168)),
    138966: both(0x9cf3dd33, "核对拿牌前的七将", hp=(42, 43), dun=(0, 0), he=(0, 0), niu=(1, 0), xu=(0, 0),
                 chu=(1, 0), cheng=(1, 0), caoren=(1, 0), refill=1, used=(8, 3),
                 spent1=((1, "0x0230"), (3, "0x0233"), (7, "0x0231"))),
    138967: both(0xcd1b9f74, "拾取者持有的七将各加一次", hp=(42, 44), dun=(1, 0), he=(1, 0), niu=(2, 0),
                 xu=(1, 0), chu=(2, 0), cheng=(2, 0), caoren=(2, 0), refill=0, used=(8, 3), spent1=(),
                 lamp=(1, 0)),
    138984: both(0x61942c73, "孔明开盘，血赵云回血中", hp=(42, 61), xu=(1, 0), caoren=(2, 0), cheng=(2, 0)),
    139020: both(0xcb9aab42, "孔明左选徐晃，血赵云拿三十万", hp=(42, 77), score=(155068800, 21093000),
                 xu=(1, 0)),
    139076: both(0xf3aedab2, "徐晃已扔，曹仁仍有两次", hp=(42, 77), score=(155068800, 21123000), xu=(0, 0),
                 caoren=(2, 0), used=(7, 3)),
    139110: both(0x744c6424, "两令已离手，孔明回身向左下", hp=(42, 77), used=(6, 3), xu=(0, 0),
                 caoren=(0, 0), ground_box=1),
    139136: both(0xac90a29a, "血赵云收徐晃，孔明取蓝书", hp=(42, 77), box=(1, 0), xu=(0, 1), caoren=(0, 0),
                 used=(7, 4)),
    139156: both(0x040da12f, "确认曹仁已还", hp=(42, 77), xu=(0, 1), caoren=(0, 2), used=(7, 5)),
    139188: both(0x84bd7887, "孔明再拿金珠，先查双方背包", hp=(42, 77), xu=(0, 1), caoren=(0, 2),
                 cheng=(2, 0), chu=(2, 0), niu=(2, 0), he=(1, 0), dun=(1, 0), lamp=(1, 0), used=(8, 5),
                 box=(1, 0), gold=(1, 0), score=(155068800, 21123000), team_score=176191800),
    139596: both(0xee72e9f5, "过关前合计", team_score=176191800),
    140240: both(0x0f8aaa71, "分数还未入账", team_score=176191800),
    140268: both(0x6f99980f, "核对结算后的两席分", score=(176235500, 39317900), team_score=215553400),
    140612: both(0x13f95128, "等下一章", team_score=215553400),
    140935: both(0x05d7e083, "第六章入场，七将分给两席", chapter=6, xu=(0, 1), caoren=(0, 2), cheng=(2, 0),
                 chu=(2, 0), niu=(2, 0), he=(1, 0), dun=(1, 0), lamp=(1, 0), box=(1, 0), gold=(1, 0),
                 score=(176235500, 39317900), team_score=215553400),
}
CUES = (
    (START, "曹操战"),
    (130939, "双将"),
    (132931, "张郃"),
    (136343, "许褚"),
    (137513, "归零"),
    (138650, "交接"),
    (138967, "补给"),
    (139076, "归还"),
    (140268, "入账"),
    (END, "第六章"),
)
GUIDE = (
    (130939, "夏侯惇和徐晃合击"),
    (132290, "退场，贴下沿向两边散开"),
    (132931, "张郃入场，保留程昱令"),
    (136445, "许褚出场后下上跳"),
    (137513, "曹操倒下，先躲残剑"),
    (138650, "留两格，血赵云选徐晃"),
    (138896, "先接徐晃，再捡曹仁"),
    (138967, "八格满也能拿白牌，七将各补一次"),
    (139020, "先还徐晃"),
    (139076, "再还曹仁"),
    (139188, "检查归还数量及蓝书、金珠"),
    (END, "核对第六章开局分数"),
)
TRIALS = {
    138650: {
        "five": ([
            (39, 4, 4), (2, 32, 4), (6, 32, 16), (16, 32, 0), (83, 0, 0),
            (10, 16, 0), (6, 0, 0), (4, 64, 0), (44, 0, 0), (36, 64, 0),
            (39, 32, 32), (4, 8, 32), (6, 8, 8), (4, 0, 8), (4, 64, 8),
            (3, 0, 8), (4, 0, 0), (4, 0, 64), (20, 0, 0),
        ], "不借令，血赵云保留徐晃和曹仁", {
            138896: both(0xd4f66581, "确认七枚令的持有人", hp=(42, 39), used=(6, 5),
                         spent1=((1, "0x0230"), (3, "0x0233")), spent2=((4, "0x0231"),), caoren=(0, 1)),
            138966: both(0x6837ab2a, "白牌仍在，按席核实余次", hp=(42, 43), refill=1, dun=(0, 0),
                         he=(0, 0), niu=(1, 0), cheng=(1, 0), chu=(1, 0), xu=(0, 0), caoren=(0, 1)),
            138967: both(0x8f5d896a, "对照哪些令获得补充", hp=(42, 44), refill=0, dun=(1, 0), he=(1, 0),
                         niu=(2, 0), cheng=(2, 0), chu=(2, 0), xu=(0, 0), caoren=(0, 1), spent1=(),
                         spent2=((4, "0x0231"),)),
            138984: both(0xa7233966, "看地上物品与两席分数", hp=(42, 61), score=(155068800, 20793000),
                         used=(6, 5)),
        }),
        "six": ([
            (39, 4, 4), (2, 32, 4), (6, 32, 16), (4, 32, 256), (12, 32, 0),
            (4, 0, 0), (8, 0, 16), (4, 0, 0), (4, 0, 384), (63, 0, 0),
            (10, 16, 0), (6, 0, 0), (4, 64, 0), (44, 0, 0), (36, 64, 0),
            (39, 32, 32), (4, 8, 32), (6, 8, 8), (4, 0, 8), (4, 64, 8),
            (3, 0, 8), (4, 0, 0), (4, 0, 64), (20, 0, 0),
        ], "只借灰色徐晃令", {
            138896: both(0x4a069e80, "确认七枚令的持有人", hp=(42, 39), used=(7, 4),
                         spent1=((1, "0x0230"), (3, "0x0233"), (7, "0x0231")), spent2=(), caoren=(0, 1)),
            138966: both(0x032d4940, "白牌仍在，按席核实余次", hp=(42, 43), refill=1, dun=(0, 0),
                         he=(0, 0), niu=(1, 0), cheng=(1, 0), chu=(1, 0), xu=(0, 0), caoren=(0, 1)),
            138967: both(0x52c50b07, "对照哪些令获得补充", hp=(42, 44), refill=0, dun=(1, 0), he=(1, 0),
                         niu=(2, 0), cheng=(2, 0), chu=(2, 0), xu=(1, 0), caoren=(0, 1), spent1=(),
                         spent2=()),
            138984: both(0xfe4ab800, "看地上物品与两席分数", hp=(42, 61), score=(155068800, 20793000),
                         used=(7, 4)),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 129940 or golden.CHECKS[START].crc != 0x6b02102a:
        raise ValueError("需要北彝陵救程昱、换巫羽并腾出两格")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, golden.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = golden.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class SevenViewer(golden.GoldenViewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "含前段以及不同借令数量的对照")


def main(argv=None):
    try:
        args = _args(argv)
        cues = (golden.north.recruit.corner.CUES[:-1] + golden.north.recruit.CUES[:-1]
                + golden.north.CUES[:-1] + golden.CUES[:-1] + CUES)
        wei._run_lesson(args, "华容道 · 白牌补七将", END, cues, SevenViewer,
                        play, args.compare, "不借、借一枚、借两枚")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
