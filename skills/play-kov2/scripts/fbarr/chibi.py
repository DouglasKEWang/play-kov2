"""赤壁徐晃战。孔明开八阵图换牛金，比较血赵云留守和冲到另一侧接力。"""
from itertools import groupby
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import niujin as nj
else:
    import niujin as nj

wei, mh, zh = nj.wei, nj.mh, nj.zh
START, FORK, END = nj.CHIBI, 96200, 96513
LOG = Path(__file__).with_name("chibi.json")
START_SCORE = (21262100, 14310900)
SOLO_SCORE = (26660300, 14310900)
DUO_SCORE = (26680300, 17042100)


def mark(crc, text, **fields):
    return nj.mark(crc, text, chapter=5, hp=(68, 55), lives=(2, 2), **fields)


def battle(crc, text, pixels, **fields):
    return mark(crc, text, boss_name="徐晃", boss=pixels, boss_width=1056, **fields)


def niu(crc, text, pixels, **fields):
    return battle(crc, text, pixels, form1="牛金", niu=(0, 0), **fields)


CHECKS = {
    94005: mark(0x9b485705, "这次让孔明先清兵，血赵云分线守", niu=(1, 0), gauge=(0, 0)),
    94193: mark(0x5fb7d317, "1P 记六千，留令继续蓄气", score=(21235900, 14310900)),
    94663: mark(0x046a3847, "血赵云避开主攻线", hits=(2,)),
    94945: mark(0x76043e37, "留意气槽右边的整格数", score=(21258900, 14310900)),
    95415: mark(0x032335a2, "孔明攒够一格，确认牛金令仍有一次", gauge=(1, 0),
                score=START_SCORE, selected1=nj.NIU, niu=(1, 0)),
    95579: mark(0x926eb021, "见徐晃血条，等他落地。两人向上避箭", timer=98, gauge=(1, 0)),
    95736: battle(0x8b5364d4, "孔明在上方往下压，血赵云向左拉开", 1056, actor=1, pos1=(195, 139)),
    95767: battle(0xd4705489, "孔明上、下+B 开八阵图", 1056, pos1=(257, 185), gauge=(1, 0)),
    95862: battle(0x5d9fe69e, "阵已出现，孔明只点一次 A", 1056, gauge=(0, 0)),
    95889: battle(0xaf6ae469, "牛金令可用，孔明点 D", 1056, ready_niu=True, score=START_SCORE),
    95974: niu(0x9da29601, "确认牛金站稳，徐晃仍在阵内", 1055, actor=1, pos1=(238, 180)),
    96010: niu(0x63691be5, "朝右下前 A，先等对手回落", 1055, timer=95),
    96100: niu(0x1b52e12f, "下、右下各三帧，再点右+A", 1055, pos1=(266, 184)),
    96129: niu(0xb22dfd69, "四连，确认得分开始变化", 1048, hits=(4,), score=(21270900, 14310900)),
    96190: niu(0xf3777bd8, "二十五连，血赵云准备去右侧", 987, hits=(25,), score=(22435100, 14310900)),
    FORK: niu(0x2c9fc98a, "徐晃回落，牛金再出下前 A，血赵云冲右", 977, hits=(25,),
              score=(22435100, 14310900), pos1=(270, 190), pos2=(242, 161)),
    96218: niu(0x9465ea03, "见二十六连，1P 的输入与留守分支相同", 976, hits=(26,)),
    96272: niu(0x6f948c8e, "血赵云已绕到右边，转身向左接 A", 961, hits=(42,)),
    96280: niu(0xa415b930, "同时看到 43、44，按两席分差核实接力", 958, hits=(43, 44),
               score=(26680300, 15317300)),
    96312: niu(0x362e357d, "血赵云下上 A 之后见 45", 951, hits=(44, 45), score=(26680300, 15872500)),
    96345: niu(0x0936a817, "四十六连。等看落点，别跟着飞出画面", 940, hits=(46,), score=(26680300, 16447700)),
    96358: niu(0x4c8c82ce, "徐晃暂时不在画面，不能按旧坐标追", 940, hits=(46,), actor=None),
    96415: niu(0x0421df69, "标签暂时消失。血赵云往下微调，左+A 再下上 A", 940,
               hits=(), score=(26680300, 16447700)),
    96457: niu(0xea247a1a, "四十七连，2P 再得 594400 分", 939, hits=(47,), score=DUO_SCORE),
    END: niu(0xd1b6cb1b, "两人保持血量，接力比留守多得 2751200 分", 939, timer=90,
             score=DUO_SCORE, team_score=43722400, lamp=(1, 0)),
}
HOLD = {
    96280: niu(0xc6381ffc, "对照 · 血赵云留在左侧，牛金打到 43", 959, hits=(43,), score=SOLO_SCORE),
    96358: niu(0x7042ff7f, "对照 · 徐晃已出右边界", 959, hits=(), actor=None),
    96457: niu(0xd879da27, "对照 · 没有出现 47", 959, hits=(), score=SOLO_SCORE),
    END: niu(0x01084e1b, "对照 · 留守得分，回到 25 连的分岔", 959,
             timer=90, score=SOLO_SCORE, team_score=40971200),
}
CUES = ((1, "冷机"), (nj.START, "魏船"), (nj.FIGHT, "收牛金"), (START, "分线"), (95415, "一格气"),
        (95767, "八阵图"), (95862, "点 A"), (95889, "换牛金"), (96129, "四连"), (FORK, "接应"),
        (96280, "四十四"), (96345, "四十六"), (96457, "四十七"), (END, "核分"))
GUIDE = (
    (95415, "血赵云分线防守，孔明清兵，攒够一格再考虑八阵图"),
    (95579, "见箭头冲右，留意计时重置"),
    (95736, "向上换线避开飞箭，等徐晃回到阵前"),
    (95767, "1P 下移到同线，2P 往左侧让出空间"),
    (95889, "1P 八阵图，看见浮空才点 A，观察牛金令"),
    (96010, "1P 点 D 等牛金入场，2P 保护左边"),
    (FORK, "牛金下前 A，等徐晃回落，再次下前 A"),
    (96280, "2P 冲到右边，向下微调，转身前 A，接 A"),
    (96345, "2P 下上 A 接应，1P 继续面朝右"),
    (96457, "等徐晃落回场内，血赵云调整位置再接"),
    (END, "读双方总分和剩余时间，准备转速杀"),
)




def read_inputs(path=LOG):
    if nj.CHIBI != START or nj.CHECKS[START].crc != 0x9f9dbd42:
        raise ValueError("需要保留牛金令进入赤壁的主线")
    return zh.replay.read_inputs(path, frames=END-START)


def _guard(rows):
    """Preserve every 1P input. Vary only the response of player two."""
    p1 = [a for n, a, _ in rows for _ in range(n)][FORK-START:]
    if len(p1) != END-FORK:
        raise ValueError("接力对照缺少按键记录")
    left_c = 16 | 256
    p2 = [left_c]*40 + [0]*8 + [left_c]*64
    p2.extend([0]*(len(p1)-len(p2)))
    return [(sum(1 for _ in group), a, b) for (a, b), group in groupby(zip(p1, p2))]


def _tail(g, rows, preview, every, compare, checkpoint):
    if (g.frame != START or g.region != 0 or g.fps != 60
            or zh.crc32(g.screen()) != nj.CHECKS[START].crc):
        raise ValueError(f"需要大陆 204 双打赤壁开局的第 {START} 帧")
    events = []

    def capture(game, record):
        events.append(record)
        if checkpoint:
            checkpoint(game, record.copy())

    def reached(game, record):
        capture(game, record)
        if compare and game.frame == FORK:
            nj._trial(game, _guard(rows), HOLD, "guard", ((END, "对照 · 血赵云留在左侧格挡"),),
                      preview, every, capture)

    mh._advance(g, rows, CHECKS, GUIDE, END, nj._observe, preview, every, reached)
    return events


def resume(g, *, preview=None, every=1, compare=False, checkpoint=None):
    """Continue from niujin.enter_chibi(), before its optional 302-frame demo."""
    zh._check_options(every)
    return _tail(g, read_inputs(), preview, every, compare, checkpoint)


def play(g, *, preview=None, every=1, compare=False, checkpoint=None):
    """Recreate the duo route from power on. The comparison uses temporary slot 28."""
    zh._check_options(every)
    rows = read_inputs()
    nj.enter_chibi(g, preview=preview, every=every)
    return _tail(g, rows, preview, every, compare, checkpoint)


class ChibiViewer(nj.NiuViewer):
    def preview(self, g, p1mask, p2mask, label):
        if g.frame in CHECKS or g.frame in HOLD:
            self._force = True
        super().preview(g, p1mask, p2mask, label)


def _args(argv):
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "在 25 连处分支，比较血赵云留守和绕后接力")


def main(argv=None):
    try:
        args = _args(argv)
        wei._run_lesson(args, "赤壁牛金接力", END, CUES, ChibiViewer, play, args.compare, "核对两席得分")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
