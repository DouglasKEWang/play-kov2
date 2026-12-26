"""M204 第五章吴线城后。吕蒙子龙朱雀中插招，取神龙古水，集中三将再补令。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, wu
else:
    import continuation, wu

nj, wei, zh = wu.nj, wu.wei, wu.zh
START, END = wu.END, 110212
LOG = Path(__file__).with_name("lumeng.json")


def both(crc, text, **fields):
    return nj.mark(crc, text, chapter=5, lives=(2, 2), hp=(48, 63), **fields)


CHECKS = {
    93317: both(0x76824baa, "两个人都投城后，留意山贼", votes={"A": 0, "B": 2}, raw_chapter=7,
                weapon1="0x0262"),
    93737: both(0x370f18c1, "荒林先迎敌，留薤叶芸香和曹仁", herb=(1, 0), caoren=(0, 1)),
    95547: both(0xec5739d5, "血赵云收铁莲花，双满盘", lotus=(1, 1), used=(8, 8)),
    95895: both(0x67e68f7f, "血赵云先开盘选铁莲花，别用曹仁", panel2="items",
                selected2="0x022D"),
    96023: both(0xfd8faeac, "孔明再选自己的铁莲花", selected1="0x022D", lotus=(1, 0)),
    96118: both(0x57b87bcd, "两人都留出一格，核对物品数和薤叶芸香", used=(7, 7), lotus=(0, 0),
                herb=(1, 0)),
    96308: both(0xb631a23a, "左右分捡宝物，先看各自分数", score=(19730400, 15438300)),
    99423: both(0x02a5347c, "血赵云追金砖，孔明清左侧", score=(19803300, 15631100),
                gauge=(0, 1)),
    100184: both(0xa22b94df, "右侧有烟雾弹，血赵云有位置", ground_smoke=1, used=(7, 7)),
    100414: both(0xed3dade9, "血赵云带走烟雾弹，继续往右下水道", smoke=(0, 1), used=(7, 8)),
    100941: both(0xf15132dd, "入水道先防左侧，再找安全位置开盘", smoke=(0, 1)),
    101159: both(0x6cf04f53, "旧局投烟雾弹落水耗尽，实战留到干地", smoke=(0, 0)),
    101609: both(0x76f0b3fb, "留意左下的薤叶芸香，别被蛇逼进死角", ground_herb=1),
    101815: both(0x990ba8b0, "孔明身上已有两棵，仍占原来那一格", herb=(2, 0), used=(7, 7)),
    102047: both(0xa0da0823, "血赵云拿第二朵铁莲花，先观察水兵", lotus=(0, 1), used=(7, 8)),
    103138: both(0xab5d9b03, "第二批蛇来时放铁莲，给战利品留位", lotus=(0, 0), used=(7, 7)),
    103418: both(0x4f19543f, "孔明一格，血赵云两格", gauge=(1, 2)),
    103836: both(0x5597793b, "从机械兵下方穿过，不要两人挤在一条线", pos1=(195, 213),
                 pos2=(374, 196)),
    104821: both(0xa6ab0d19, "孔明和血赵云分头打山贼", hits=(2, 4)),
    105929: both(0xef91dee9, "吕蒙登场，两人至少各一格气", boss_name="吕蒙", boss_width=704,
                 boss=704, gauge=(1, 1), used=(7, 7)),
    106064: both(0xf74a8918, "孔明起八阵图，血赵云防御等待", gauge=(0, 1)),
    106166: both(0x29699142, "孔明赤峰剑单点往左送，血赵云走到右侧", weapon1="0x0262",
                 pos1=(315, 176), pos2=(335, 184)),
    106193: both(0x9b327a90, "血赵云准备下上跳，比较组从此处分开", boss=692,
                 score=(19876700, 15687100)),
    106241: both(0x81e366c8, "子龙朱雀已经命中，赤峰剑向左四十帧后点第一下", boss=678, hits=(2,),
                 gauge=(0, 0)),
    106252: both(0xb6849e33, "看孔明分数，血赵云的连段仍在进行", score=(19878300, 15687100),
                 hits=(3, 4)),
    106270: both(0x9de05041, "第三次普通攻击，观察两席分别得分", score=(19878300, 15748300),
                 hits=(4, 5)),
    106283: both(0xe5cda758, "第四次普通攻击，准备一起向上撤", score=(19888700, 15809500),
                 hits=(6, 8)),
    106331: both(0xede7a653, "画面可见十一连，别忽略先前另一组命中数", hits=(11,),
                 score=(19974100, 15809500)),
    106520: both(0x467863b3, "吕蒙血条降到四百零四，等它稳定", boss=404,
                 score=(19974100, 15809500)),
    106551: both(0xd0f1bb6e, "撤离后核对双方得分和首领剩余血量", boss=404,
                 score=(19974100, 15809500)),
    106763: both(0xdefa35eb, "还有山贼，先分开攻击", boss=366),
    107011: both(0x3b2912c5, "血赵云选水兵策，确认没有选中玄武神器", selected2="0x0223",
                 water_book=(0, 1)),
    107147: both(0x725d5375, "用水兵策，留出两格", boss=288, used=(7, 6), water_book=(0, 0)),
    107766: both(0xf6fb3b6b, "左上撤，避开铁球", boss=192, hits=(5,)),
    107964: both(0x1864afab, "血赵云开盘选民兵策", selected2="0x0218", militia=(0, 1)),
    108173: both(0x49629abf, "血赵云剩五格物品，留意旋转斩", boss=146, used=(7, 5)),
    108481: both(0x91cc25fd, "攻击后马上上移，避第二次铁球", boss=91),
    109341: both(0x4a7c4ef0, "吕蒙剩四，留意身边的兵", boss=4),
    109351: both(0xf8531c86, "吕蒙血条已空，等掉落", boss=0),
    109704: both(0x9a89bb38, "分辨三种相邻掉落，神龙古水在偏左下方", drop_xy=(239, 194),
                 ground_smoke=1, ground_water_book=1, refill=1),
    109740: both(0x53efcba1, "血赵云先捡水兵策，确认没有捡神龙古水", water_book=(0, 1),
                 water=(0, 0)),
    109790: both(0xaf68ceed, "血赵云再拾烟雾弹，两席各七格，军令状仍在", refill=1, used=(7, 7),
                 water=(0, 0), smoke=(0, 1), caoren=(0, 1), dun=(2, 0), he=(2, 0)),
    109821: both(0x470c4c15, "血赵云右上选曹仁，只交这一枚令", panel2="items",
                 selected2="0x023A"),
    109897: both(0xca6f54d6, "开盘关盘后向左交令，确认地上是曹仁", ground_caoren=1,
                 caoren=(0, 0), used=(7, 6)),
    109947: both(0x6a984d49, "孔明捡曹仁，满八格，军令状仍在地面", refill=1, dun=(2, 0),
                 he=(2, 0), caoren=(1, 0), used=(8, 6)),
    109968: both(0x343914b0, "血赵云取神龙古水，孔明走向军令状", water=(0, 1), refill=1),
    109997: both(0x39bf045f, "满盘也能补令，三种令各加一次", refill=0, dun=(3, 0), he=(3, 0),
                 caoren=(2, 0), used=(8, 7)),
    110028: both(0xcba3c93b, "孔明开盘左上选曹仁，准备归还", panel1="items", panel_sel1=7,
                 selected1="0x023A", caoren=(2, 0)),
    110070: both(0x866f4323, "曹仁整叠丢出，孔明还有两种令", ground_caoren=1, caoren=(0, 0),
                 dun=(3, 0), he=(3, 0)),
    110130: both(0xed46d109, "血赵云拿回曹仁两次，保住神龙古水", caoren=(0, 2), used=(7, 8),
                 water=(0, 1)),
    110180: both(0x6eed44ff, "血赵云第八格开盘复查", panel2="items", selected2="0x023A",
                 caoren=(0, 2), water=(0, 1)),
    110212: both(0xc8253a9b, "交接完毕，查三令、神龙古水和时间", timer=5, used=(7, 8), dun=(3, 0),
                 he=(3, 0), caoren=(0, 2), water=(0, 1), score=(20033500, 15973500)),
}
CUES = ((START, "城后"), (95547, "铁莲"), (100941, "水道"), (101609, "薤叶芸香"),
        (105929, "吕蒙"), (106193, "子龙朱雀"), (106551, "撤离"), (107766, "避球"),
        (109704, "神龙古水"), (109790, "交接"), (109997, "补三令"), (END, "归还"))
GUIDE = (
    (93737, "两票 B，进林先清山贼"),
    (96118, "两席各用一朵铁莲，留出空位"),
    (99423, "分头捡分，别让左边的大锤追上"),
    (100941, "带烟下水道，先看左面的水兵"),
    (102353, "旧局在水里浪费一枚烟雾弹，拿第二棵薤叶芸香，清蛇再过"),
    (105929, "从机械兵下方绕，确认两席各有一格气"),
    (106193, "孔明八阵图，赤峰剑往左点一下，血赵云准备接手"),
    (106311, "子龙朱雀已经出手，孔明左移四十帧，点四次 A"),
    (106551, "两人上移、右撤、向左挡，等血条停"),
    (107766, "清山贼，留意铁球，血赵云先用水兵策"),
    (109351, "血赵云再用民兵策，错开吕蒙的攻击线"),
    (109790, "神龙古水在左下，血赵云先捡书、再捡烟"),
    (109947, "血赵云合盘后向左交曹仁，孔明确认三将都在"),
    (109997, "血赵云拿神龙古水，孔明收军令状"),
    (END, "孔明左上选曹仁再丢回，血赵云接回核对两次"),
)


def assist(walk, tap):
    """Relative to F106193. Only the walk length and the four A taps change."""
    if walk not in (40, 45):
        raise ValueError("只测了左移 40 和 45 帧")
    rows = [(4, 0, 8), (4, 0, 132), (walk, 16, 0)]
    if tap:
        for gap in (11, 10, 9, 64 - walk):
            rows.extend(((4, 64, 0), (gap, 0, 0)))
    else:
        rows.append((110 - walk, 0, 0))
    return rows + [(92, 4, 4), (45, 32, 32), (42, 272, 272),
                   (5, 0, 0), (46, 272, 272), (5, 0, 0), (5, 272, 272)]


TRIALS = {
    106193: {
        "no40": (assist(40, False), "左四十帧后不补", {
            106341: both(0xcd6fe5c0, "不补，等血条稳定", score=(19876700, 15809500), hits=()),
            106551: both(0xa373d79f, "四十帧不补，结算", boss=472, score=(19876700, 15809500)),
        }),
        "no45": (assist(45, False), "左四十五帧后不补", {
            106341: both(0x3e743dd0, "不补，等血条稳定", score=(19876700, 15809500), hits=()),
            106551: both(0xa373d79f, "四十五帧不补，结算", boss=472, score=(19876700, 15809500)),
        }),
        "late": (assist(45, True), "左四十五帧，晚五帧插入四次普通攻击", {
            106341: both(0xa2b4050c, "同样有十一连，注意两人得分", hits=(11,),
                         score=(19975700, 15748300)),
            106551: both(0x44956b0a, "晚五帧的队伍分和伤害都少了", boss=436,
                         score=(19975700, 15748300)),
        }),
    },
    109790: {
        "kong": ([
            (12, 8, 0), (4, 64, 0), (29, 0, 0), (18, 32, 0), (4, 64, 0),
            (29, 0, 0), (4, 256, 0), (15, 0, 0), (10, 20, 0), (4, 0, 0),
            (4, 256, 0), (14, 0, 0), (4, 512, 0), (48, 0, 0),
        ], "不转交，孔明直接拿令和神龙古水", {
            109826: both(0x6fc916c8, "夏侯惇和张郃各补一次", refill=0, dun=(3, 0), he=(3, 0),
                         caoren=(0, 1)),
            109886: both(0x481dbdcc, "孔明取神龙古水，盘满", water=(1, 0), used=(8, 7)),
            109919: both(0x59557a90, "开盘核实神龙古水，别扔错东西", panel1="items", selected1="0x021B"),
            109937: both(0x0796be96, "关盘后再喝", selected1="0x021B", water=(1, 0), gauge=(0, 0)),
            109989: both(0x72d750e0, "孔明五整格，血赵云气不变", water=(0, 0), gauge=(5, 0),
                         used=(7, 7)),
        }),
        "zhao": ([
            (16, 4, 16), (11, 0, 16), (9, 0, 8), (4, 0, 64), (29, 0, 0),
            (13, 0, 32), (4, 0, 64), (27, 0, 0), (4, 0, 256), (15, 0, 0),
            (10, 0, 20), (4, 0, 0), (4, 0, 256), (14, 0, 0), (4, 0, 512),
            (48, 0, 0),
        ], "不转交，血赵云直接拿令和神龙古水", {
            109859: both(0x3f8f3b23, "只加血赵云的曹仁", refill=0, dun=(2, 0), he=(2, 0), caoren=(0, 2)),
            109903: both(0xd600fd77, "血赵云取神龙古水", water=(0, 1), used=(7, 8)),
            109954: both(0x8193b302, "关盘核实神龙古水", selected2="0x021B", water=(0, 1), gauge=(0, 0)),
            110006: both(0xae2db26f, "血赵云五整格，孔明气不变", water=(0, 0), gauge=(0, 5),
                         used=(7, 7)),
        }),
        "seal": ([
            (4, 0, 256), (14, 0, 0), (9, 0, 36), (4, 0, 0), (4, 0, 256),
            (14, 0, 0), (4, 0, 512), (82, 0, 0), (4, 4, 512), (10, 4, 0),
            (65, 0, 0), (4, 0, 256), (14, 0, 0), (9, 0, 36), (4, 0, 0),
            (4, 0, 256), (14, 0, 0), (29, 0, 16), (9, 0, 8), (4, 0, 64),
            (28, 0, 0), (4, 0, 256), (14, 0, 0), (9, 0, 36), (4, 0, 0),
            (4, 40, 256), (13, 40, 0), (4, 40, 512), (13, 8, 0), (4, 64, 0),
            (59, 0, 0), (4, 0, 512), (84, 0, 0), (4, 0, 256), (14, 0, 0),
            (9, 0, 36), (4, 0, 0),
        ], "零次将军印（曹仁）能否补完再用", {
            109925: both(0xf4a45a4c, "血赵云先变身曹仁", form2="曹仁", caoren=(0, 0)),
            110035: both(0xc74f83b6, "回来，开盘确认曹仁零次", panel2="items", caoren=(0, 0),
                         used=(7, 7)),
            110115: both(0xd9eb3eb5, "收下竖牌，血赵云的曹仁补回一次", refill=0, caoren=(0, 1),
                         dun=(2, 0), he=(2, 0)),
            110154: both(0x22a25762, "开盘核对次数", selected2="0x023A", caoren=(0, 1),
                         panel2="items"),
            110251: both(0xd0895b48, "血赵云再次变身，孔明拿水", form2="曹仁", caoren=(0, 0),
                         water=(1, 0)),
            110370: both(0xfe4e9266, "回来，再看将军印（曹仁）归零", caoren=(0, 0), used=(8, 7),
                         panel2="items"),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 93259 or wu.CHECKS[START].crc != 0x8f4e3984:
        raise ValueError("需要甘宁战后带赤峰剑和曹仁的队伍")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, wu.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = wu.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class LuViewer(wu.WuViewer):
    checks = CHECKS

    def preview(self, g, p1mask, p2mask, label):
        if g.frame in CHECKS:
            self._force = True
        super().preview(g, p1mask, p2mask, label)

    def _refresh(self, masks, label, state):
        super()._refresh(masks, label, state)
        if self.frame <= START:
            return
        if any(v["kind"] == "seal_refill" for v in state.get("drops", ())):
            self._detail = "军令状还在，先决定是否集中三枚令"
        elif self.frame >= 109790:
            self._detail = label
        self._caption_line()


def _args(argv):
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "对照子龙朱雀中插招时机、军令状分配、零次再用和神龙古水归属")


def main(argv=None):
    try:
        args = _args(argv)
        wei._run_lesson(args, "城后 · 吕蒙与三令", END, wu.CUES[:-1] + CUES, LuViewer,
                        play, args.compare, "复查将军印（曹仁）和神龙古水")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
