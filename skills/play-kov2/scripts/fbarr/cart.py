"""大陆 M204 高分双打，车战接子龙朱雀，张辽战后实测六种军令状分法。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, rescue
else:
    import continuation, rescue

nj, wei, zh = rescue.nj, rescue.wei, rescue.zh
START, END = rescue.END, 111728
LOG = Path(__file__).with_name("cart.json")


both = rescue.recruit.both

CHECKS = {
    104498: both(0x1c89b530, "车上清左侧来兵，保持血量", hp=(68, 79), timer=55, weapon2="0x0243"),
    105401: both(0x4638c3cf, "盾兵出现，留意两侧", hp=(68, 79), pos1=(126, 198), pos2=(299, 191)),
    106961: both(0x58c4b688, "清兵蓄气", hp=(68, 79), gauge=(1, 0), hits=(2,)),
    107419: both(0xa12ecf6e, "两席都够放一招", hp=(68, 79), gauge=(1, 1), timer=27),
    107839: both(0xedf174cd, "过场前不动徐晃令", hp=(68, 79), xu=(0, 1), lotus=(2, 0)),
    108200: both(0x88298e12, "等张辽登场", hp=(68, 79), pos1=(283, 212), pos2=(114, 212)),
    108300: both(0x881a5ee0, "血赵云准备换蚩尤战甲甲，孔明备八阵图", hp=(68, 79), armor=("0x026B", "0x0277"),
                 armor_drop="0x026C", boss=704, gauge=(1, 1)),
    108360: both(0x33030ea3, "孔明已经耗气，血赵云按过拾取", hp=(68, 79), gauge=(0, 1), pos2=(274, 195)),
    108415: both(0xf5b18219, "血赵云已经换甲，反刃甲在地上", hp=(68, 79), armor=("0x026B", "0x026C"),
                 armor_drop="0x0277"),
    108471: both(0x0ebf0eb6, "对齐张辽落点，孔明朝左", hp=(68, 79), pos1=(244, 193), pos2=(238, 195),
                 boss=704),
    108513: both(0x70575e52, "血赵云下上跳，孔明五火神焰扇准备补伤", hp=(68, 79), boss=684, gauge=(0, 0)),
    108539: both(0x4fdabaf4, "子龙朱雀在打，孔明面左下前攻击", hp=(68, 79), boss=684, weapon1="0x024C",
                 weapon2="0x0243"),
    108579: both(0xfdb3a944, "保持同线", hp=(68, 79), hits=(4,), boss=647),
    108635: both(0xbd157b47, "两个连击数字不要相加", hp=(68, 79), hits=(5, 6), boss=591),
    108710: both(0x14e261d3, "连击到八", hp=(68, 79), hits=(8,), boss=516),
    108940: both(0xe5e3247c, "看伤害结束后的余血", hp=(68, 79), boss=355, timer=92),
    109148: both(0x4dde8924, "换线后追打，不花徐晃令", hp=(68, 79), xu=(0, 1), boss=311),
    109589: both(0xbc8b31cc, "继续压在同线", hp=(68, 79), hits=(7,), boss=197),
    109931: both(0x5faa1560, "边走边等下一次起手", hp=(68, 79), boss=162, timer=82),
    110325: both(0x86f9bb75, "保留两枚铁莲花", hp=(68, 79), lotus=(2, 0), boss=85),
    110445: both(0x4ccc4532, "还剩一小段血", hp=(68, 79), boss=49, hits=(3,)),
    110753: both(0xd7c22163, "盯住最后二十九", hp=(68, 79), boss=29),
    110946: both(0x10bf054c, "张辽归零，两席血量保持不变", hp=(68, 79), boss=0),
    110978: both(0x3c1d3bd6, "检查五火神焰扇与红缨梨花枪", hp=(68, 79), weapon1="0x024C", weapon2="0x0243",
                 xu=(0, 1)),
    111266: both(0xa939077e, "两张白牌都在，先数双方空格与零次令", hp=(68, 79), used=(6, 5),
                 spent1=((2, "0x0230"), (4, "0x0233"), (5, "0x0234")), spent2=((1, "0x023A"),), refill=2,
                 ground_herb=1),
    111362: both(0xa3c8129c, "简单分法先拿神龙古水，两张都还在", hp=(68, 79), water=(1, 0), used=(7, 5),
                 refill=2),
    111453: both(0x89ea8bd1, "孔明吃第一张补三将，血赵云吃食物", hp=(68, 103), dun=(1, 0), he=(1, 0),
                 niu=(1, 0), caoren=(0, 0), xu=(0, 1), refill=1),
    111547: both(0x14ac4686, "孔明再补三将，血赵云满血", hp=(68, 104), dun=(2, 0), he=(2, 0), niu=(2, 0),
                 caoren=(0, 0), xu=(0, 1), refill=0),
    111641: both(0x4ba75b4c, "收薤叶芸香和吴子兵法前再看盘", hp=(68, 104), used=(7, 5), book=(0, 2), herb=(0, 0)),
    111728: both(0x5fb864de, "孔明留神龙古水，血赵云持两本吴子兵法与薤叶芸香", hp=(68, 104), water=(1, 0), book=(0, 2),
                 herb=(0, 1), used=(7, 6), xu=(0, 1), lamp=(1, 0)),
}
CUES = (
    (START, "车战"),
    (108300, "换甲"),
    (108471, "子龙朱雀中补伤"),
    (111266, "借令"),
    (111362, "拿牌"),
    (END, "下车"),
)
GUIDE = (
    (107419, "稳住车头，先把两席气攒足"),
    (108300, "血赵云向右上找蚩尤战甲甲，孔明准备八阵图"),
    (108471, "落点在左，孔明向左，血赵云开子龙朱雀"),
    (108710, "五火神焰扇只用下前攻击补伤"),
    (110946, "不消耗徐晃，留两枚铁莲花"),
    (111266, "先核对三枚与两枚令，再分两张白牌"),
    (111547, "主线神龙古水和牌归孔明，食物归血赵云"),
    (END, "吴子兵法、薤叶芸香给血赵云"),
)
TRIALS = {
    111266: {
        "cao": ([
            (10, 32, 16), (4, 32, 0), (4, 32, 256), (15, 32, 0), (4, 0, 256),
            (14, 0, 0), (4, 0, 384), (82, 0, 0), (9, 20, 0), (4, 0, 0),
            (4, 64, 0), (41, 0, 0), (12, 40, 0), (23, 8, 0), (4, 0, 0),
            (4, 64, 0), (40, 0, 0), (4, 64, 0), (34, 0, 0), (20, 16, 0),
            (4, 0, 0), (4, 64, 0), (35, 0, 0), (12, 16, 0), (4, 0, 0),
            (4, 64, 0), (44, 0, 0),
        ], "借曹仁", {
            111403: both(0x76a08b7a, "曹仁零次落地", hp=(68, 79), ground_caoren=1, used=(6, 4)),
            111461: both(0x0aea6407, "孔明盘里有四枚用尽的令", hp=(68, 79),
                         spent1=((2, "0x0230"), (4, "0x0233"), (5, "0x0234"), (7, "0x023A")), used=(7, 4)),
            111640: both(0x30620812, "第一张给孔明，四将各补一次", hp=(68, 79), caoren=(1, 0), niu=(1, 0),
                         xu=(0, 1), refill=1),
            111709: both(0xa28f1051, "第二张给孔明，全队共九次", hp=(68, 79), caoren=(2, 0), xu=(0, 1), dun=(2, 0),
                         he=(2, 0), niu=(2, 0), refill=0),
        }),
        "xu": ([
            (10, 32, 16), (4, 32, 0), (4, 32, 256), (15, 32, 0), (10, 0, 20),
            (4, 0, 0), (4, 0, 256), (14, 0, 0), (4, 0, 384), (68, 0, 0),
            (9, 20, 0), (4, 0, 0), (4, 64, 0), (41, 0, 0), (12, 40, 0),
            (23, 8, 0), (4, 0, 0), (4, 64, 0), (40, 0, 0), (4, 64, 0),
            (34, 0, 0), (20, 16, 0), (4, 0, 0), (4, 64, 0), (35, 0, 0),
            (12, 16, 0), (4, 0, 0), (4, 64, 0), (44, 0, 0),
        ], "借徐晃", {
            111403: both(0x22aacc21, "血赵云丢出有余次的徐晃", hp=(68, 79), ground_xu=1, spent2=((1, "0x023A"),),
                         used=(6, 4)),
            111461: both(0x46421fe7, "孔明接过徐晃，保留原有一次", hp=(68, 79), xu=(1, 0), used=(7, 4)),
            111640: both(0xadc2fa36, "徐晃补到两次", hp=(68, 79), xu=(2, 0), niu=(1, 0), caoren=(0, 0), refill=1),
            111709: both(0x4db85032, "徐晃补到三次，全队共九次", hp=(68, 79), xu=(3, 0), he=(2, 0), dun=(2, 0),
                         niu=(2, 0), caoren=(0, 0)),
        }),
        "both": ([
            (10, 32, 16), (4, 32, 0), (4, 32, 256), (15, 32, 0), (4, 0, 256),
            (14, 0, 0), (4, 0, 384), (82, 0, 0), (9, 20, 0), (4, 0, 0),
            (4, 64, 0), (41, 0, 0), (4, 0, 256), (13, 0, 0), (10, 0, 32),
            (4, 0, 0), (4, 0, 256), (14, 0, 0), (4, 0, 384), (19, 0, 0),
            (19, 0, 24), (4, 64, 24), (8, 0, 24), (15, 0, 8), (4, 0, 0),
            (4, 0, 64), (1, 0, 0), (11, 24, 0), (17, 8, 0), (4, 8, 64),
            (1, 8, 0), (4, 0, 0), (4, 64, 0), (31, 0, 0), (10, 16, 0),
            (4, 0, 0), (4, 64, 0), (10, 0, 0), (4, 0, 256), (7, 0, 0),
            (4, 256, 0), (14, 0, 0),
        ], "两令都借，满八格再补", {
            111299: both(0x14333b56, "血赵云选中曹仁", hp=(68, 79), spent2=((1, "0x023A"),)),
            111403: both(0x76a08b7a, "曹仁落在两人之间", hp=(68, 79), used=(6, 4), ground_caoren=1),
            111461: both(0x0aea6407, "孔明拿到零次曹仁，剩一格", hp=(68, 79), used=(7, 4),
                         spent1=((2, "0x0230"), (4, "0x0233"), (5, "0x0234"), (7, "0x023A"))),
            111533: both(0x135bb6f0, "轮到借有一次的徐晃", hp=(68, 79), used=(7, 3), ground_xu=1),
            111585: both(0xdc82efb6, "孔明八格满，徐晃仍有一次", hp=(68, 79), used=(8, 3), xu=(1, 0)),
            111640: both(0xd6bb72a3, "神龙古水让给血赵云，两牌还在", hp=(68, 79), water=(0, 1), used=(8, 4), refill=2),
            111668: both(0x36ae5802, "第一张一次补五将", hp=(68, 79), caoren=(1, 0), xu=(2, 0), dun=(1, 0),
                         he=(1, 0), niu=(1, 0), refill=1),
            111717: both(0x600db57f, "第二张再补五将，总共十一次", hp=(68, 79), caoren=(2, 0), xu=(3, 0),
                         dun=(2, 0), he=(2, 0), niu=(2, 0), refill=0, water=(0, 1)),
        }),
    },
    111362: {
        "second": ([
            (17, 0, 24), (4, 0, 0), (4, 0, 64), (55, 0, 0), (12, 0, 16),
            (4, 0, 0), (4, 0, 64), (58, 0, 0),
        ], "两张都给血赵云", {
            111442: both(0x770de741, "血赵云拿一张，徐晃两次，曹仁一次", hp=(68, 79), xu=(0, 2), caoren=(0, 1),
                         niu=(0, 0), refill=1),
            111520: both(0xe752ef30, "血赵云拿两张，全队共五次", hp=(68, 79), xu=(0, 3), caoren=(0, 2), he=(0, 0),
                         dun=(0, 0), niu=(0, 0), refill=0),
        }),
    },
    111453: {
        "split": ([
            (38, 0, 32), (4, 0, 0), (4, 0, 64), (48, 0, 0),
        ], "一人拿一张", {
            111547: both(0x14b17b7a, "第二张给血赵云，全队共六次", hp=(68, 104), xu=(0, 2), caoren=(0, 1), he=(1, 0),
                         dun=(1, 0), niu=(1, 0), refill=0),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 104263 or rescue.CHECKS[START].crc != 0x60ebd325:
        raise ValueError("需要黄盖邀请上车")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, rescue.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = rescue.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class CartViewer(rescue.RescueViewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "含前段和五种分牌对照")


def main(argv=None):
    try:
        args = _args(argv)
        wei._run_lesson(args, "江陵道 · 张辽与两张军令状", END, rescue.recruit.corner.CUES[:-1] + rescue.recruit.CUES[:-1] + rescue.CUES[:-1] + CUES, CartViewer,
                        play, args.compare, "张辽战后两张军令状")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
