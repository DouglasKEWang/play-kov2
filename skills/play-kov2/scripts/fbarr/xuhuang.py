"""大陆 M204 牛金战留气，赤壁用八阵图、补 A 和子龙朱雀抢收徐晃。"""
from itertools import groupby
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import niujin as nj
else:
    import niujin as nj

wei, mh, zh = nj.wei, nj.mh, nj.zh
START, FORK, STRIKE, BIRD, STOP = 89764, 95624, 95641, 95670, 95881
END = 100809
LOG = Path(__file__).with_name("xuhuang.json")
OPENING = (21528000, 13559500)


def save(crc, text, hp=(35, 40), **fields):
    return nj.mark(crc, text, chapter=4, hp=hp, gauge=(0, 1), lives=(2, 2), **fields)


def battle(crc, text, pixels, hp=(35, 60), **fields):
    return nj.mark(crc, text, chapter=5, hp=hp, lives=(2, 2), boss_name="徐晃", boss=pixels,
                   boss_width=1056, **fields)


def red(crc, text, hp=(35, 60), **fields):
    return nj.mark(crc, text, chapter=5, hp=hp, lives=(2, 2), **fields)


CHECKS = {
    89887: save(0x59b069c1, "不用第二次耗气招。两人这次各损失 13、15", boss=163, timer=71),
    90211: save(0x59cdd6dc, "等牛金起身，防过正面攻击再出手", boss=99),
    90535: save(0xb8ca7a53, "牛金残血。保住 2P 的一格气和刀兵策", boss=47, tactic=(0, 1)),
    90859: save(0xfa27ac6e, "血条见底，等归降对白", boss=0, hits=(2,)),
    91054: save(0x75e4af44, "计时在 63，留意地上的令", timer=63),
    91394: save(0x70e5c882, "令已落地，两人尚未拾取", niu=(0, 0), ground_niu=1),
    91469: save(0x11bbe2a0, "孔明收牛金，血赵云吃肉回血", hp=(35, 60), niu=(1, 0), used=(8, 8)),
    91590: save(0xae86d289, "1P 拿项链和铁莲花。2P 仍留三枚火焰弹", hp=(35, 60), lotus=(5, 0), fire=(0, 3)),
    91623: save(0x496dc7eb, "2P 核对零次将军印，1P 选中铁莲花", hp=(35, 60), panel2="items", selected1="0x022D"),
    91647: save(0xb236ad1c, "关盘后只让 2P 点 B+C，不能再按 D", hp=(35, 60), panel2=None, used=(8, 8)),
    91698: save(0x5507efc1, "八格降到七格，自动选中民兵册", hp=(35, 60), used=(8, 7), selected2="0x0218"),
    93822: red(0x5fef1a51, "两席神龙古水都已用完，路兵让孔明打", gauge=(0, 1), water=(0, 0),
               niu=(1, 0), team_score=35050300),
    94216: red(0x8cdbcaab, "血赵云分线守，1P 先加 12000", score=(21502800, 13559500)),
    95034: red(0xa4a736b7, "孔明攒够一格。双方均有气才准备这组接力", score=OPENING, gauge=(1, 1)),
    95257: red(0xf4a71f98, "看计时重置，先往左上避箭", timer=98),
    95376: battle(0x8b7b7651, "孔明往下对线，血赵云从左边靠近", 1056, pos1=(165, 129), pos2=(154, 162)),
    95412: battle(0x44bbe1d5, "1P 上、下+B 出八阵图", 1056, pos1=(214, 182), gauge=(1, 1)),
    95507: battle(0x771c4c6e, "阵已出，2P 站到徐晃旁边，不抢先打", 1056, gauge=(0, 1)),
    FORK: battle(0xb3741da3, "两人同线，1P 向右走 17 帧", 1056, pos1=(210, 176), pos2=(272, 176),
                 gauge=(0, 1), score=OPENING),
    STRIKE: battle(0xdae15425, "见半浮，松方向，孔明只点一次 A", 1056, pos1=(250, 176), pos2=(265, 176)),
    BIRD: battle(0xe208b14d, "确认打掉 19，徐晃仍在屏内，血赵云下、上+B", 1037, gauge=(0, 1)),
    95710: battle(0xd9a2f864, "子龙朱雀已出，两席各用一格", 1033, gauge=(0, 0)),
    95750: battle(0xcc9d2d01, "四连，2P 增加 61200 分", 993, hits=(4,), score=(21528000, 13620700)),
    95824: battle(0x8a65f82b, "连击字样消失，伤害仍在结算", 919, hits=()),
    STOP: battle(0xccf152ae, "首段同帧比较，已少 194。血条仍在滚动", 862, gauge=(0, 0), score=(21528000, 13620700)),
    96049: battle(0x2e926e49, "2P 民兵册、1P 铁莲花，留意物品自动切换", 774, militia=(0, 0), lotus=(3, 0)),
    96106: battle(0x5bb341e6, "确认 2P 选到刀兵策才点 D", 774, selected2=mh.TACTIC, tactic=(0, 1)),
    96236: battle(0xe9c8bbdf, "刀兵策用完，2P 当前为火焰弹", 690, timer=90, tactic=(0, 0), fire=(0, 3)),
    96366: battle(0x9b735c3e, "2P 用吴子兵法，1P 错开徐晃冲刺的路线", 690, selected2="0x0226"),
    96502: battle(0xc4deef9e, "铁莲花用完，1P 自动转到道家密本", 648, lotus=(0, 0), selected1="0x0228"),
    96589: battle(0xceafc3f3, "道家密本已用，分开避开斧头", 648, manual=(0, 0)),
    96728: battle(0x69bbdc70, "火焰结算。要收夏侯渊时另寻替代，不能花掉夏侯惇", 562, section=1),
    96783: battle(0x9ebe76ab, "本线要收许褚，1P 选夏侯惇，关盘点 D", 562, selected1="0x0230"),
    96881: battle(0xbc6a48f8, "夏侯惇入场，下、上+B，血赵云帮忙挑空", 528, form1="夏侯惇", hits=(2,)),
    97196: battle(0x627d9777, "脱离左边界，先看徐晃回场位置", 453, actor=None, timer=80),
    97408: battle(0x3666b980, "夏侯惇继续追击", 420, hits=(3,)),
    97568: battle(0x813d8884, "第二排即将清空，不要把它当总血量", 377, form1="夏侯惇"),
    97888: battle(0xa0d21425, "只剩最后一排，继续追落点", 308, form1="夏侯惇"),
    98208: battle(0xa477a2fd, "留意换将时间，血赵云向上拉开", 281, form1="夏侯惇"),
    98422: battle(0x8a7b27c5, "1P 已回孔明。重新开盘选金珠", 270, timer=68, form1=None),
    98476: battle(0xe8072f90, "孔明与徐晃同线，金珠六颗。血赵云近身牵制", 270, selected1="0x022A", gold=(6, 0)),
    98635: battle(0xd8a9085e, "见七连，金珠还剩一颗，打完就停 D", 179, hits=(7,), gold=(1, 0)),
    98685: battle(0xff677869, "金珠已空。现在选中七星灯，切勿再按 D", 149, selected1="0x021F", lamp=(1, 0)),
    98796: battle(0xa50f6dd8, "孔明换烟雾弹，血赵云换火焰弹", 132, selected1="0x022C", selected2="0x022B"),
    99159: battle(0x0b4c0e91, "徐晃剩 81，两人保持开战血量", 81, timer=61),
    99263: battle(0xf11fc8f7, "压到左边，回身前先向右拉开", 54, timer=60, hits=(5,)),
    99318: battle(0x21f46afd, "血赵云回头扔火焰弹，孔明上下闪避", 54, timer=59, smoke=(2, 0), fire=(0, 3)),
    99432: battle(0xa98167cf, "朝左继续出招，血赵云留一枚火焰弹", 47, timer=58, smoke=(0, 0), fire=(0, 1)),
    99495: battle(0xd69b5441, "徐晃血条为零，尚未得到令", 0, niu=(1, 0), xu=(0, 0), lamp=(1, 0)),
    99793: red(0xc6101c9d, "孔明劝降，计时停在 58", timer=58, prompt="dialogue", section=2),
    100016: red(0xf16447e0, "徐晃答应，等令落地", prompt="dialogue", xu=(0, 0)),
    100118: red(0xd856dd08, "令在两人脚下，1P 上移，2P 左上", ground_xu=1, xu=(0, 0), used=(4, 5)),
    100138: red(0x780178ee, "只有血赵云点 A，别两席一起抢", ground_xu=1, xu=(0, 0)),
    100165: red(0x08bf1468, "2P 第六格徐晃一次，当前仍是火焰弹", ground_xu=0, xu=(0, 1), used=(4, 6),
                selected2="0x022B", ready_xu=False),
    100204: red(0x38ac2aad, "2P 六格盘的徐晃在下方", panel2="items", xu=(0, 1)),
    100222: red(0x0c1d6e36, "核对名字徐晃和次数一。仍在盘内", panel2="items", selected2=nj.XU, ready_xu=False),
    100244: red(0xc41efdaa, "关盘后可用，留给许褚，禁止多按 D", panel2=None, selected2=nj.XU, ready_xu=True),
    100361: red(0xa4951ce9, "孔明吃左侧鸡腿，血赵云取右下民兵册", treasure=(60000,)),
    100463: red(0x2768910f, "鸡腿回 24，项链加六万，民兵册入 2P", hp=(59, 60), militia=(0, 1), team_score=35445700),
    100614: red(0x2188bb04, "烟雾弹和铁莲花由 1P 接，给 2P 留一格", hp=(59, 60), smoke=(1, 0), lotus=(1, 0),
                xu=(0, 1), used=(6, 7)),
    END: red(0x81c065be, "分路。收许褚同选 A 北彝陵，护黄盖找神龙古水同选 B 江陵道", hp=(59, 60),
             score=(21686400, 13759300), prompt="choice", niu=(1, 0), xu=(0, 1), lamp=(1, 0), ready_xu=False),
}

CUES = ((1, "冷机"), (nj.START, "魏船"), (START, "留气"), (90859, "牛金"), (91623, "清背包"),
        (93822, "攒气"), (95412, "八阵图"), (FORK, "接力"), (STRIKE, "点 A"), (BIRD, "子龙朱雀"),
        (STOP, "核伤害"), (96783, "夏侯惇"), (98476, "金珠"), (99495, "归零"),
        (100118, "落令"), (100222, "核余次"), (END, "选路"))
GUIDE = (
    (90859, "牛金战后段，2P 留一格气和刀兵策"),
    (91469, "等牛金同意归降再捡令，2P 取食物"),
    (93822, "2P 核对零次将军印，丢出后别按 D"),
    (95257, "分开防守，孔明优先打路兵，攒够一格气"),
    (95412, "开战躲箭再向下对线"),
    (FORK, "1P 上、下+B 开八阵图，2P 准备接力"),
    (BIRD, "1P 微调，半浮时补 A，确认仍在场内"),
    (STOP, "血赵云下、上+B，观察血条减到哪里"),
    (96236, "民兵册、铁莲花、刀兵策轮换"),
    (96783, "用完铁莲花再单独用道家密本，换夏侯惇"),
    (98422, "夏侯惇下上 B，血赵云接住落点"),
    (98685, "1P 金珠，最后一颗后停 D，防误用七星灯"),
    (99495, "烟雾弹和火焰弹收尾，注意时间"),
    (100118, "等劝降和落令。对白期间不能操作背包"),
    (100244, "2P 取令，核对徐晃一次，关盘"),
    (END, "1P 补血收道具，2P 捡民兵册，按队伍目标选路"),
)


TRIALS = {
    "wait": (False, False, "两人都不再出招", {
        95750: battle(0xaa5b947b, "对照 · 只看八阵图，保住血赵云一格", 1056, gauge=(0, 1)),
        STOP: battle(0xe3cf2737, "对照 · 两人都不接，血条未减", 1056, score=OPENING, gauge=(0, 1)),
    }),
    "no_a": (False, True, "1P 不点 A，2P 照旧出子龙朱雀", {
        95750: battle(0xec066f08, "对照 · 只出子龙朱雀，徐晃已掉 41", 1015, gauge=(0, 0)),
        STOP: battle(0x787b2858, "对照 · 同样的子龙朱雀时机，少了补 A 只减 57", 999, score=OPENING, gauge=(0, 0)),
    }),
    "no_bird": (True, False, "1P 补 A，2P 不接", {
        95750: battle(0xe54b421d, "对照 · 孔明补 A，血赵云等候", 1037, gauge=(0, 1)),
        STOP: battle(0x9115ad81, "对照 · 只减了 19，保留血赵云一格", 1037, score=OPENING, gauge=(0, 1)),
    }),
}

# After the special has already started. All trials have the same 2P stream,
# identical time to settle and an identical move up by both seats.
DURING, EVADE, SETTLED = 95710, 95846, 96052
NORMAL = (21528000, 13620700)
FAN = (21550800, 13620700)
SPLIT = (21539700, 13620700)


def _fire(wait, *, attack=True):
    return [(wait, 0), (4, 8), (4, 40), (4, 96 if attack else 32)]


def _during(inputs):
    """End on a common evasive move so that the HP meter finishes scrolling."""
    left = EVADE-DURING-sum(n for n, _ in inputs)
    if left < 0:
        raise ValueError("子龙朱雀中的补招超过换线时机")
    rows = [(n, a, 0) for n, a in inputs]
    if left:
        rows.append((left, 0, 0))
    return rows + [(SETTLED-EVADE, 4, 4)]


EXTRA = {
    "idle": ([], "孔明不追，等子龙朱雀结算", {
        95810: battle(0x58c97afd, "对照 · 未追，血条还在滚动", 933, hits=(), score=NORMAL),
        95980: battle(0x73b0ed05, "对照 · 子龙朱雀单独结算完成", 809, score=NORMAL),
        SETTLED: battle(0x81234228, "对照 · 两人同向上移，徐晃剩 809", 809, score=NORMAL),
    }),
    "walk": ([(36, 32)], "只靠近，不点 A", {
        95810: battle(0x5e0331c9, "对照 · 只走近，徐晃仍在场内", 933, actor=1),
        SETTLED: battle(0x8758e593, "对照 · 靠近后不打，徐晃剩 809", 809, score=NORMAL),
    }),
    "tap": ([(36, 32), (4, 64)], "靠近后只补一次普通 A", {
        95753: battle(0x0bc95fac, "对照 · 五火神焰扇普通 A，1P 加 300", 990, hits=(4, 5), score=(21528300, 13620700)),
        95810: battle(0xc8ed1759, "对照 · 目标已出画，不能继续照打", 933, actor=None),
        SETTLED: battle(0xdad50042, "对照 · 普通 A 比只走近多减 19", 790, score=(21528300, 13620700)),
    }),
    "move": (_fire(17, attack=False), "下、右下、右，省掉最后的 A", {
        95810: battle(0xc406ac04, "对照 · 方向相同，右键没有加 A", 933, actor=1),
        SETTLED: battle(0xd604eaac, "对照 · 只走方向，徐晃剩 809", 809, score=NORMAL),
    }),
    "early": (_fire(1), "试一次过早的下前 A", {
        95810: battle(0x3644aebe, "对照 · 抢先打飞，血赵云这一段没得分", 933, actor=None),
        SETTLED: battle(0xd08c929a, "对照 · 抢先出手反而少减 92", 901, score=(21531900, 13559500)),
    }),
    "inside": (_fire(6), "子龙朱雀仍在命中，五火神焰扇插入下前 A", {
        95735: battle(0xa9aa6254, "插招 · 1P 已加 3900，2P 还没结算", 1008, hits=(3, 4), score=(21531900, 13559500)),
        95739: battle(0x8e08aa3b, "插招 · 2P 继续打中，增加 61200", 1004, hits=(4, 5), score=(21531900, 13620700)),
        95753: battle(0x1e973945, "插招 · 1P 又加 3900，屏上五、六连", 990, hits=(5, 6), score=(21535800, 13620700)),
        95786: battle(0xf1ba7ce9, "插招 · 1P 第三次得分，接到七连", 957, hits=(5, 7), score=SPLIT),
        SETTLED: battle(0xcb372d32, "插招 · 保住 2P 得分，额外减 33", 776, score=SPLIT),
    }),
    "fire": (_fire(17), "晚 11 帧，同样在子龙朱雀中打下前 A", {
        95727: battle(0x1d1649dd, "五火神焰扇 · 见两连，开始下、右下、右+A", 1016, hits=(2,), score=OPENING),
        95739: battle(0xc4d75766, "五火神焰扇 · 血赵云打到四连", 1004, hits=(4,), score=NORMAL),
        95741: battle(0xe92f5c90, "五火神焰扇 · 只隔两帧，1P 接到五连", 1002, hits=(4, 5), score=(21531900, 13620700)),
        95766: battle(0xea17fda0, "五火神焰扇 · 2P 的四连仍在画面，1P 接到六连", 977, hits=(4, 6)),
        95786: battle(0xa159d854, "五火神焰扇 · 七连。观察目标有没有出界", 957, hits=(4, 7), score=SPLIT),
        95810: battle(0x0138ed34, "五火神焰扇 · 八连，1P 累计加 22800，2P 得分保留", 933, actor=1, hits=(8,), score=FAN),
        EVADE: battle(0x562f4419, "五火神焰扇 · 即将出界，两人都向上移，停手核算", 897, hits=(8,)),
        95980: battle(0x588be945, "五火神焰扇 · 血条滚到 765", 765, score=FAN),
        SETTLED: battle(0x9562743a, "五火神焰扇 · 确认不再减。比同走向少 44，两人无伤", 765, team_score=35171500, score=FAN),
    }),
}


def read_inputs(path=LOG):
    if nj.CHECKS[START].crc != 0xfb0acc7a:
        raise ValueError("需要双人牛金战八连的主线")
    return zh.replay.read_inputs(path, frames=END-START)


def _variant(rows, tap, bird):
    """Change only the four A frames and the two four-frame steps of the special."""
    frames = [(a, b) for n, a, b in rows for _ in range(n)][FORK-START:STOP-START]
    expected = ([(32, 0)] * (STRIKE-FORK) + [(64, 0)] * 4 + [(0, 0)] * (BIRD-STRIKE-4)
                + [(0, 8)] * 4 + [(0, 132)] * 4 + [(0, 0)] * (STOP-BIRD-8))
    if frames != expected:
        raise ValueError("八阵图接力的原始按键已经变化")
    moves = ((a if tap or a != 64 else 0, b if bird else 0) for a, b in frames)
    return [(sum(1 for _ in group), a, b) for (a, b), group in groupby(moves)]


def _tail(g, rows, preview, every, compare, checkpoint):
    if (g.frame != START or g.region != 0 or g.fps != 60
            or zh.crc32(g.screen()) != nj.CHECKS[START].crc):
        raise ValueError(f"需要大陆 204 双打牛金战的第 {START} 帧")
    events = []

    def capture(game, record):
        events.append(record)
        if checkpoint:
            checkpoint(game, record.copy())

    def reached(game, record):
        capture(game, record)
        if compare and game.frame == FORK:
            for name, (tap, bird, label, checks) in TRIALS.items():
                nj._trial(game, _variant(rows, tap, bird), checks, name, ((STOP, "对照 · " + label),),
                          preview, every, capture)

        if compare and game.frame == DURING:
            for name, (moves, label, checks) in EXTRA.items():
                tips = ((EVADE, label), (SETTLED, "双方上移，等血条停止变化"))
                nj._trial(game, _during(moves), checks, name, tips, preview, every, capture)

    mh._advance(g, rows, CHECKS, GUIDE, END, nj._observe, preview, every, reached)
    return events


def resume(g, *, preview=None, every=1, compare=False, checkpoint=None):
    """Start at niujin.through(g, START)."""
    zh._check_options(every)
    return _tail(g, read_inputs(), preview, every, compare, checkpoint)


def play(g, *, preview=None, every=1, compare=False, checkpoint=None):
    """Replay from a cold boot. The optional comparisons use temporary slot 28."""
    zh._check_options(every)
    rows = read_inputs()
    nj.through(g, START, preview=preview, every=every)
    return _tail(g, rows, preview, every, compare, checkpoint)


class XuViewer(nj.NiuViewer):
    def preview(self, g, p1mask, p2mask, label):
        if g.frame in CHECKS or any(g.frame in checks for _, _, checks in EXTRA.values()):
            self._force = True
        super().preview(g, p1mask, p2mask, label)


def _args(argv):
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "对照八阵图后的接力，以及子龙朱雀伤害中的五火神焰扇插招")


def main(argv=None):
    try:
        args = _args(argv)
        wei._run_lesson(args, "留气抢收徐晃", END, CUES, XuViewer, play, args.compare, "核对徐晃令")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
