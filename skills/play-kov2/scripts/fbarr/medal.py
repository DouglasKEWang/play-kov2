"""大陆 M204，从江陵道曹操战后两次补六将，找再战金牌。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, cao
else:
    import continuation, cao

nj, wei, zh = cao.nj, cao.wei, cao.zh
START, END = cao.END, 157668
LOG = Path(__file__).with_name("medal.json")
both = cao.both

CHECKS = {
    133439: both(0x321efe4e, "两人进村避开屋顶火线，确认还有三命和两命", hp=(102, 104), chapter=6,
                 timer=95, score=(174173900, 39178500)),
    135363: both(0xbad80e1e, "普通孔明向右出落雷术，血赵云转左拦兵", hp=(102, 104), chapter=6,
                 gauge=(1, 1), pos1=(421, 219), pos2=(146, 168)),
    135890: both(0x7ea3cf7e, "血赵云取到一枚火焰弹", hp=(102, 104), chapter=6, bomb=(0, 1), timer=71),
    136421: both(0xc48fdeb2, "普通孔明选连环火甲车，血赵云左右加跳", hp=(97, 104), chapter=6,
                 selected1="0x0224", gauge=(0, 1)),
    136602: both(0x31296499, "清路后看合计分数", hp=(97, 104), chapter=6, team_score=213467400, timer=64),
    136799: both(0x8306e187, "孟优骑象入场，先认目标", hp=(97, 104), chapter=6, boss_name="孟优", boss=704),
    136934: both(0xfaf18657, "普通孔明选张郃，血赵云选徐晃，确认可以召唤", hp=(97, 104), chapter=6,
                 selected1="0x0233", selected2="0x0231", xu=(0, 2), ready_xu=True, boss=704),
    137156: both(0xf8d3a638, "张郃与徐晃同场，徐晃余一次，此时别再按道具键", hp=(97, 104), chapter=6,
                 xu=(0, 1), he=(0, 0), form1="张郃", form2="徐晃", ready_xu=False, boss=704),
    137478: both(0xb6b909b9, "张郃下前加跳，徐晃下前加攻击，孟优剩五百四十九", hp=(97, 104), chapter=6,
                 form1="张郃", form2="徐晃", boss=549),
    137901: both(0x38d8fd41, "两人都往下避开冲锋，检查血条", hp=(97, 104), chapter=6, boss=377, form2="徐晃"),
    138344: both(0xcbf7730c, "血赵云已退将，徐晃仍有一次，可再次选用", hp=(73, 104), chapter=6, boss=255,
                 xu=(0, 1), form2=None, ready_xu=True),
    138781: both(0x296691cb, "孟优下象，只剩一百九十", hp=(73, 95), chapter=6, boss=190, timer=78),
    140045: both(0x8fd305ee, "普通孔明换夏侯惇，血赵云向左防守", hp=(62, 95), chapter=6, form1="夏侯惇",
                 boss=22, timer=65),
    140218: both(0xbbcb156b, "孟优归零，两人都还在场", hp=(62, 95), chapter=6, boss=0,
                 score=(174496200, 39213000)),
    140528: both(0xef5fe765, "先退将，普通孔明吃食物，血赵云准备借将", hp=(62, 95), chapter=6, used=(7, 6),
                 timer=10),
    140610: both(0x63bf5206, "普通孔明回到一百血，清空金珠所在的格子", hp=(100, 95), chapter=6,
                 selected1="0x022A", gold=(1, 0)),
    140747: both(0x09e06e7a, "普通孔明腾出两个位置，准备捡队友的徐晃和曹仁", hp=(100, 95), chapter=6,
                 used=(6, 5), xu=(0, 0), caoren=(0, 0)),
    140905: both(0x7a9e7002, "八格满，张郃零次，核对两位队友交来的降将", hp=(100, 95), chapter=6,
                 used=(8, 6), dun=(2, 0), he=(0, 0), niu=(3, 0), cheng=(1, 0), xu=(1, 0), caoren=(1, 0),
                 lamp=(2, 0), fan=(1, 0), spent1=((3, "0x0233"),)),
    140926: both(0xe2b90c43, "普通孔明准备拾军令状，先看张郃灰令", hp=(100, 95), chapter=6, he=(0, 0),
                 refill=1),
    140955: both(0xb793af70, "普通孔明所带六将各加一次，道具不变", hp=(100, 95), chapter=6, dun=(3, 0),
                 he=(1, 0), niu=(4, 0), cheng=(2, 0), xu=(2, 0), caoren=(2, 0), lamp=(2, 0), fan=(1, 0),
                 used=(8, 6)),
    141019: both(0xaee72b12, "选徐晃，朝右交还血赵云", hp=(100, 95), chapter=6, selected1="0x0231",
                 xu=(2, 0), timer=5),
    141131: both(0xaf8fa24c, "两人都剩七格，徐晃两次在血赵云手里", hp=(100, 95), chapter=6, xu=(0, 2),
                 used=(7, 7), gold=(0, 2), team_score=213744200),
    141600: both(0x7a13723b, "两人过桥，高低错开", hp=(100, 95), chapter=6, team_score=213744200),
    142208: both(0x2c350059, "血赵云再收火焰弹，共两枚", hp=(100, 95), chapter=6, bomb=(0, 2)),
    143897: both(0x18f6336e, "核对血赵云三颗金珠", hp=(100, 95), chapter=6, gold=(0, 3), timer=40),
    144493: both(0xc4034f32, "血赵云有一枚烟雾弹", hp=(100, 95), chapter=6, smoke=(0, 1)),
    145730: both(0x68171448, "普通孔明出落雷术，先找左下的神龙古水", hp=(100, 95), chapter=6, gauge=(1, 0)),
    145955: both(0xb9aaea19, "右下烟雾弹，左下神龙古水", hp=(100, 95), chapter=6, water=(0, 0),
                 ground_smoke=1),
    145997: both(0x5c9c5114, "血赵云向右取烟雾弹，别挤到普通孔明身边", hp=(100, 95), chapter=6,
                 smoke=(0, 1)),
    146018: both(0x59dfc16c, "普通孔明准备点攻击拾神龙古水", hp=(100, 95), chapter=6, water=(0, 0)),
    146080: both(0xa92777d8, "两人满八格，神龙古水交给普通孔明", hp=(100, 95), chapter=6, water=(1, 0),
                 lamp=(2, 0), smoke=(0, 2), used=(8, 8)),
    147074: both(0xd86d4a91, "油江结束，进入古墓", hp=(100, 95), chapter=6, score=(174661000, 39278600),
                 team_score=213939600),
    148143: both(0x66630363, "这条线避开普通吕布，向下避雷再往右走", hp=(100, 95), chapter=6, timer=89,
                 pos1=(54, 128), pos2=(49, 152)),
    148790: both(0x6e9f7a2f, "血赵云左转接下上攻击，先清蛇", hp=(100, 95), chapter=6, pos2=(345, 163)),
    149469: both(0x8cde1dc1, "普通孔明用落雷术，血赵云收铁莲花", hp=(100, 95), chapter=6, gauge=(1, 0),
                 lotus=(0, 1)),
    149901: both(0x3091760d, "看到锤子，普通孔明先冲跳", hp=(100, 95), chapter=6, pos1=(292, 167),
                 pos2=(132, 166)),
    150295: both(0xda88588b, "两人已经过锤，核对血量再开盘", hp=(100, 95), chapter=6, timer=41,
                 water=(1, 0)),
    150342: both(0x6f603a69, "普通孔明左上选神龙古水，确认再按道具键", hp=(100, 95), chapter=6,
                 selected1="0x021B", water=(1, 0)),
    150405: both(0x9314ef31, "神龙古水已消耗，普通孔明有五整格气", hp=(100, 95), chapter=6, gauge=(5, 0),
                 water=(0, 0), lamp=(2, 0)),
    150796: both(0xb30f0b7f, "左慈登场，从普通孔明的剩余气量判断出招", hp=(100, 95), chapter=6,
                 gauge=(4, 0)),
    151639: both(0x6041d1b8, "左慈剩四百四十四，用跳跃攻击配大鹏展翅", hp=(95, 95), chapter=6,
                 boss_name="左慈", boss=444),
    155209: both(0xe792b461, "左慈仅剩一血，仍要等命中", hp=(83, 71), chapter=6, boss=1),
    155319: both(0xa0bf6a4c, "确认左慈归零，先别抢军令状", hp=(83, 71), chapter=6, boss=0, xu=(0, 2)),
    155499: both(0x97759dfe, "军令状在左，血赵云看到食物先交出徐晃", hp=(83, 71), chapter=6, refill=1,
                 xu=(0, 2)),
    155632: both(0xee9ab04b, "地上已有徐晃，普通孔明走过去拾取", hp=(83, 71), chapter=6, ground_xu=1,
                 xu=(0, 0)),
    155742: both(0xa217c856, "普通孔明已拿到徐晃两次，血赵云吃完食物", hp=(83, 109), chapter=6,
                 used=(8, 7), dun=(3, 0), he=(1, 0), niu=(4, 0), cheng=(2, 0), xu=(2, 0), caoren=(2, 0),
                 timer=8),
    155750: both(0x6f4c29d6, "此时再捡军令状", hp=(83, 109), chapter=6, refill=1, xu=(2, 0)),
    155768: both(0x3b8823ac, "六将各加一次，核对徐晃由二变三", hp=(83, 109), chapter=6, dun=(4, 0),
                 he=(2, 0), niu=(5, 0), cheng=(3, 0), xu=(3, 0), caoren=(3, 0), lamp=(2, 0), fan=(1, 0)),
    155834: both(0xc7892ac1, "普通孔明选左上徐晃，面右交还", hp=(83, 109), chapter=6, selected1="0x0231",
                 xu=(3, 0)),
    155995: both(0x70371307, "血赵云靠近地上的徐晃再点攻击", hp=(83, 109), chapter=6, ground_xu=1,
                 xu=(0, 0)),
    156035: both(0xd551468b, "核对徐晃已交还，血赵云还有朱雀神器", hp=(83, 109), chapter=6, xu=(0, 3),
                 he=(2, 0), niu=(5, 0), cheng=(3, 0), caoren=(3, 0), dun=(4, 0), smoke=(0, 3),
                 lotus=(0, 3), vermilion=(0, 1), used=(7, 8)),
    156247: both(0x61812233, "过门到三熊阵", hp=(83, 109), chapter=6, timer=99,
                 score=(174839000, 39307900)),
    157110: both(0x141b40ab, "清中间再往两侧，普通孔明向上，血赵云向右", hp=(83, 109), chapter=6,
                 pos1=(42, 172), pos2=(382, 164), timer=21),
    157293: both(0xa2bb3371, "只余右侧，错开补攻击", hp=(83, 109), chapter=6, timer=19),
    157438: both(0x5dc51ee6, "三熊阵结束，核对两席总分和命数", hp=(83, 109), chapter=6,
                 score=(174871000, 39334300), team_score=214205300, timer=11),
    157489: both(0xcdf59858, "左慈乘鹤从左边出现，检查再战金牌", hp=(83, 109), chapter=6, medallion=1,
                 timer=11),
    157541: both(0xe03738f3, "再战金牌落稳，普通孔明向左走", hp=(83, 109), chapter=6, medallion=1,
                 pos1=(351, 187)),
    157653: both(0x52e0e206, "普通孔明已到左下，向上对准脚线", hp=(83, 109), chapter=6, medallion=1,
                 pos1=(29, 187)),
    157668: both(0x0a078aef, "普通孔明和金牌在同一脚线，要真吕布就点攻击", hp=(83, 109), chapter=6,
                 medallion=1, pos1=(29, 187), pos2=(247, 187), used=(7, 8), timer=11,
                 score=(174871000, 39334300), team_score=214205300),
}
CUES = (
    (START, "进村"),
    (136799, "孟优"),
    (140905, "借两将"),
    (141600, "油江"),
    (146080, "神龙古水"),
    (147074, "古墓"),
    (150796, "左慈"),
    (155742, "再借徐晃"),
    (156247, "三熊阵"),
    (END, "再战金牌"),
)
GUIDE = (
    (START, "血赵云留徐晃，普通孔明留张郃"),
    (136934, "两席确认选中的降将"),
    (137156, "徐晃还有一次，正在出战，别按道具键"),
    (140218, "等掉落，别先拿军令状"),
    (140905, "徐晃、曹仁归普通孔明，张郃灰令还在"),
    (140955, "六将一起补，灯和武器没变"),
    (141131, "确认徐晃交还，再出门"),
    (145955, "左边的神龙古水给普通孔明"),
    (147074, "不开古墓吕布的门"),
    (150405, "有五整格气，再看左慈"),
    (155319, "先把徐晃借给普通孔明"),
    (155768, "补完六将，把徐晃交还"),
    (157438, "观察左边的仙鹤"),
    (END, "对准再战金牌，要真吕布就点攻击"),
)
TRIALS = {}


def read_inputs(path=LOG):
    if START != 132984 or cao.CHECKS[START].crc != 0xae5b12ba:
        raise ValueError("需要江陵道曹操战后的第六章入口")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, cao.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = cao.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class MedalViewer(cao.CaoViewer):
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
        cues = (cao.cheng.cart.rescue.recruit.corner.CUES[:-1]
                + cao.cheng.cart.rescue.recruit.CUES[:-1]
                + cao.cheng.cart.rescue.CUES[:-1]
                + cao.cheng.cart.CUES[:-1]
                + cao.cheng.CUES[:-1]
                + cao.CUES[:-1] + CUES)
        wei._run_lesson(args, "两次借将与再战金牌", END, cues, MedalViewer,
                        play, args.compare, "避开古墓吕布，控制取牌的人站在落点")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
