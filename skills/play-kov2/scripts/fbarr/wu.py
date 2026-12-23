"""M204 双打第四章吴船。计灯开舱取赤峰剑，分次测试子龙朱雀伤害期间的普通 A。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import niujin as nj
else:
    import niujin as nj

wei, mh, zh = nj.wei, nj.mh, nj.zh
both = nj.pair
LOG = Path(__file__).with_name("wu.json")
START, FORK, SETTLED, END = wei.CHOICE, 87531, 88001, 93259
CHECKS = {
    74270: both(0x45fc056a, "先由孔明投 B，另一席还没确认", votes={"A": 0, "B": 1}),
    74301: both(0x9f936eaf, "血赵云也投 B，核对两票", votes={"A": 0, "B": 2}),
    74757: both(0xc44facf3, "朝左下登吴船", phase=1),
    75163: both(0xd95138d7, "1P 开盘选金珠，保留薤叶芸香", gold=(4, 2), herb=(1, 0), panel1="items",
                selected1="0x022A"),
    75221: both(0x10cd0376, "金珠整叠转出，等 2P 来捡", gold=(0, 2), ground_gold=1),
    75293: both(0x8f73bc12, "2P 合为六枚，1P 腾出赤峰剑的位置", gold=(0, 6), herb=(1, 0), used=(7, 8)),
    77755: both(0x86e1e3ac, "进入甲板找扁平铁环", wu_area="deck", wu_ring="flat", phase=3),
    78001: both(0xafa8843a, "孔明站右侧朝左，准备蹲下拉环", pos1=(233, 154), wu_ring="flat", timer=16,
                fire=(0, 5)),
    78024: both(0x3dc85b78, "下加跳后先松开，再按攻击", pos1=(241, 164)),
    78052: both(0x1713c1fb, "铁环竖起，停止按攻击", wu_ring="raised", timer=15),
    78105: both(0x11bab6a8, "观察舱门是否打开", wu_ring=None, timer=15),
    78166: both(0x495db343, "孔明往上再往左，血赵云错开位置", pos1=(266, 163), pos2=(132, 145)),
    78428: both(0x2bf94f47, "罩灯算第一，旁边普通灯算第二", wu_area="cabin", wu_hit=(), wu_visible=(1, 2)),
    79069: both(0x553aec13, "第三和第四盏同时在画面里，避开第四盏", wu_visible=(3, 4), wu_hit=()),
    79248: both(0x0422ad26, "只有第三盏已中", wu_hit=(3,)),
    79894: both(0xb30b6dc5, "第五盏进入视野，核对有没有误打第四盏", wu_visible=(4, 5), wu_hit=(3,)),
    79971: both(0x91897ee7, "第三、第五盏已中，不补第四盏", wu_hit=(3, 5)),
    80218: both(0x4a3a73a5, "到最右侧，清兵时别提前打末灯", wu_visible=(5, 6), wu_hit=(3, 5)),
    81778: both(0x3fe0f287, "清场后计时只剩八秒，两人各一格", timer=8, gauge=(1, 1), wu_hit=(3, 5)),
    81864: both(0x008812aa, "孔明站在末灯左侧，向右跳打两轮", pos1=(290, 134), wu_visible=(5, 6),
                wu_hit=(3, 5)),
    81954: both(0xa2eddd75, "最后一盏附近出现爆炸，保留第三和第五两位标记", wu_hit=(3, 5), wu_blast=True),
    82083: both(0x86cadfbc, "下到密室，亮灯标志已退出", phase=18, wu_area=None),
    82331: both(0x4f56abe9, "孔明准备出落雷术，把五个箱子留到虎死后", gauge=(1, 1)),
    82400: both(0xddff934b, "孔明已花一格，血赵云留气", gauge=(0, 1)),
    82895: both(0xc47c69f0, "先开小箱，清掉脚下的杂物", used=(7, 8)),
    83393: both(0xfd6c7932, "大箱分工，孔明守上方，血赵云守下方", pos1=(201, 148), pos2=(267, 200)),
    83536: both(0x954b8c35, "中间落下铁箱，别让血赵云拿剑", used=(7, 8)),
    83778: both(0xfd30bd40, "赤峰剑落地，孔明还拿着五火神焰扇", ground_red=1, weapon1="0x024C"),
    83820: both(0x0398d092, "先确认赤峰剑进了第八格，尚未装备", used=(8, 8), red=(1, 0), ground_red=0,
                weapon1="0x024C"),
    83846: both(0x785c83fc, "八格盘左上高亮赤峰剑，核对红色剑身", panel1="items", panel_sel1=7,
                selected1="0x0262"),
    83869: both(0x1d6da834, "关盘看清所选，再按一次道具键", panel1=None, selected1="0x0262"),
    83902: both(0xd5d628ba, "1P 已装备赤峰剑，五火神焰扇退到物品盘", weapon1="0x0262", fan=(1, 0), red=(0, 0)),
    84380: both(0x3d5d02a0, "出舱再看武器，别按道具键切回五火神焰扇", weapon1="0x0262"),
    86159: both(0xdad48b91, "两人都攒回一格，留给甘宁", gauge=(1, 1)),
    87064: both(0x00476d6f, "甘宁两层血，确认孔明拿着赤峰剑", boss=704, boss_name="甘宁", boss_width=704,
                weapon1="0x0262"),
    87284: both(0xe524282f, "孔明与血赵云对线，准备开八阵图", gauge=(1, 1), pos1=(278, 188), pos2=(202, 193)),
    87360: both(0x0f560742, "孔明已开八阵图，血赵云仍有一格", gauge=(0, 1), boss=704),
    87491: both(0xacf8616f, "看浮空高度，留意右侧距离", pos1=(296, 189), pos2=(256, 199)),
    87523: both(0x78098635, "孔明点过第一下，血赵云开始输入子龙朱雀", gauge=(0, 1), boss=686),
    87531: both(0x3f439033, "子龙朱雀启动，进入赤峰剑插招对照", boss=686, gauge=(0, 0),
                score=(14541400, 6979200)),
    87577: both(0xf0f153d3, "画面出现两连，孔明开始点第一次普攻", hits=(2,), score=(14541400, 6979200)),
    87588: both(0xd07fee17, "1P 先加一千六，子龙朱雀尚在打", hits=(3, 4), score=(14543000, 6979200)),
    87591: both(0x81b6564e, "2P 加六万一千二，孔明继续接", hits=(4, 5), score=(14543000, 7040400)),
    87601: both(0x7f996a1a, "1P 继续得分，不能等子龙朱雀收招", hits=(5, 6), score=(14544600, 7040400)),
    87641: both(0x185af49c, "两人同时往上换线，等血条扣完", boss=603, hits=(5, 7),
                score=(14546200, 7040400)),
    87692: both(0xcfb57b50, "已到九连，暂时不要再出手", hits=(9,), score=(14574200, 7040400)),
    88001: both(0x9f732e90, "血条稳定，甘宁余二百九十九，二人未受伤", boss=299, score=(14574200, 7040400)),
    89565: both(0x8917e471, "甘宁不足一百，防止被夹击", boss=95),
    90524: both(0x55b2aee7, "甘宁归零，仍要注意落地伤害", boss=0),
    90815: both(0xd1b7b825, "血赵云在收招时损失十二点，认准青龙神器和白牌", hp=(48, 43), ground_blue=1,
                refill=1, dun=(1, 0), he=(1, 0), caoren=(0, 1)),
    90884: both(0xfbf28e00, "孔明已拿青龙神器，两枚令仍各一次", hp=(48, 43), blue=(1, 0), refill=1, dun=(1, 0),
                he=(1, 0)),
    90914: both(0x72b1f3b6, "白牌消失，1P 两枚令各加一次，2P 的曹仁没变", hp=(48, 43), refill=0, dun=(2, 0),
                he=(2, 0), caoren=(0, 1), used=(6, 6)),
    91042: both(0x43757a7c, "血赵云吃肉补二十点，准备过关", hp=(48, 63), gauge=(0, 0)),
    93259: nj.mark(0x8f4e3984, "吴线第五章选择框出现，A 和 B 都还没投", hp=(48, 63), raw_chapter=7, lives=(2, 2),
                votes={"A": 0, "B": 0}, score=(19526200, 15291800), weapon1="0x0262"),
}
CUES = ((1, "冷启动"), (START, "投 B"), (75163, "让格"), (78001, "铁环"), (78428, "罩灯"),
        (79069, "第三盏"), (79894, "第五盏"), (81864, "末灯"), (82331, "五箱"),
        (83778, "赤峰剑"), (87064, "甘宁"), (FORK, "子龙朱雀"), (SETTLED, "读数"),
        (90815, "白牌"), (END, "分路"))
GUIDE = (
    (74301, "1P 先投 B，再由 2P 补齐，核对两票"),
    (75293, "孔明先把金珠交给血赵云，给赤峰剑留一个空位"),
    (78001, "绕到铁环右侧，朝左站"),
    (78166, "下加跳，松手，按攻击。等铁环竖起再找舱门"),
    (78428, "孔明先向上再向左，血赵云向右下错开"),
    (79248, "第一盏带罩，跳打第三盏"),
    (79971, "绕过第四盏，打第五盏"),
    (81778, "留最右边第六盏，先清场"),
    (82083, "孔明在灯左侧朝右，两次跳 A，看爆炸和转场"),
    (82895, "落雷术清虎，血赵云开小箱"),
    (83536, "孔明开上方大箱，血赵云开下方大箱，再等铁箱落地"),
    (83902, "孔明捡剑，开盘选左上，关盘后换赤峰剑"),
    (87064, "保留五火神焰扇备用，两席蓄气见甘宁"),
    (87523, "八阵图让甘宁浮空，孔明 A 一下，血赵云看落点"),
    (FORK, "血赵云下上 B 放子龙朱雀"),
    (87641, "赤峰剑跟上，两连出现时开始点 A"),
    (SETTLED, "两人同时往上避开，等血条结算"),
    (90524, "防增援，别追进甘宁身后"),
    (91042, "孔明拿白牌加两枚令的次数，血赵云取肉"),
    (END, "确认赤峰剑、五火神焰扇和两席的血量"),
)


def taps(count, lead=46):
    """From the same Zhuque frame, vary only 1P until the joint move upwards."""
    if count not in range(5) or lead not in (26, 46):
        raise ValueError("只复现零至四次普通 A，起步为 26 或 46 帧")
    rows = [(lead, 32, 0)]
    for gap in (0, 11, 10, 9)[:count]:
        if gap:
            rows.append((gap, 0, 0))
        rows.append((4, 64, 0))
    return rows + [(110 - sum(r[0] for r in rows), 0, 0), (96, 4, 4), (264, 0, 0)]


def trial(label, rows, first, first_score, last, left, score, hp=wei.HP):
    return rows, label, {
        87591: both(first, label + "，看血赵云得分", score=(first_score, score[1])),
        SETTLED: nj.mark(last, label + "，等结算后再比较", chapter=4, lives=(2, 2), hp=hp,
                         boss_name="甘宁", boss=left, score=score),
    }


TRIALS = {
    "zero": trial("不按 A", taps(0), 0xbab93fad, 14541400, 0x520d5000, 390, (14541400, 7040400)),
    "one": trial("只按一下", taps(1), 0x81b6564e, 14543000, 0x4e6307e0, 354, (14544600, 7040400)),
    "two": trial("点两下", taps(2), 0x81b6564e, 14543000, 0x256741ae, 339, (14546200, 7040400)),
    "three": trial("点三下", taps(3), 0x81b6564e, 14543000, 0x256741ae, 339, (14546200, 7040400)),
    "early": trial("提前二十帧打一下", taps(1, 26), 0x33bcaf2e, 14541400, 0xdfd8a6c1, 576,
                   (14541400, 6979200), hp=(48, 40)),
}


def read_inputs(path=LOG):
    if START != 74252 or wei.CHECKS[START].crc != 0xcc673c74:
        raise ValueError("需要第四章清掉水兵后还没投票的画面")
    return zh.replay.read_inputs(path, frames=END - START)


def _tail(g, rows, preview, every, checkpoint, compare):
    if (g.frame != START or g.region != 0 or g.fps != 60
            or zh.crc32(g.screen()) != wei.CHECKS[START].crc):
        raise ValueError(f"需要大陆 204 双打第四章选追击方向前的第 {START} 帧")
    events = []

    def capture(game, record):
        events.append(record)
        if checkpoint:
            checkpoint(game, record.copy())

    def reached(game, record):
        capture(game, record)
        if compare and game.frame == FORK:
            for key, (moves, label, checks) in TRIALS.items():
                nj._trial(game, moves, checks, key, ((SETTLED, "对照 · " + label),),
                          preview, every, capture)

    mh._advance(g, rows, CHECKS, GUIDE, END, nj._observe, preview, every, reached)
    return events


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    """Continue after wei.through_choice, before either seat votes."""
    zh._check_options(every)
    return _tail(g, read_inputs(), preview, every, checkpoint, compare)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    rows = read_inputs()
    wei.through_choice(g, preview=preview, every=every)
    return _tail(g, rows, preview, every, checkpoint, compare)


class WuViewer(wei.WeiViewer):
    def preview(self, g, p1mask, p2mask, label):
        if g.frame in CHECKS:
            self._force = True
        super().preview(g, p1mask, p2mask, label)

    def _refresh(self, masks, label, state):
        super()._refresh(masks, label, state)
        if self.frame <= START:
            return
        ship, boss = state.get("wu_ship") or {}, state.get("boss") or {}
        if ship.get("area") == "deck":
            self._detail = "铁环" + ("竖起" if ship["ring"]["stage"] == "raised" else "平放")
        elif ship.get("area") == "cabin":
            hit = "、".join(map(str, ship["hit"])) or "无"
            self._detail = "末灯爆炸" if ship["blast"] else f"第 2～5 盏里已打 {hit}"
        elif boss:
            self._detail = f"{boss['name']}    {boss['hp_pixels']} / {boss['hp_width']}"
        else:
            self._detail = label
        self._caption_line()


def _args(argv):
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "对照补零至四次 A 及提前一击")


def main(argv=None):
    try:
        args = _args(argv)
        wei._run_lesson(args, "吴船赤峰剑与甘宁", END, CUES, WuViewer,
                        play, args.compare, "到吴线第五章分路")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
