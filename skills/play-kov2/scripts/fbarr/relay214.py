"""大陆 M204，左角八阵图与牛金十轮攻击，血赵云配合打出 214 连。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, corner
else:
    import continuation, corner

nj, wei, zh = corner.nj, corner.wei, corner.zh
START, END = corner.LIFT, 96960
LOG = Path(__file__).with_name("relay214.json")


def both(crc, text, **fields):
    return nj.mark(crc, text, chapter=5, lives=(3, 2), **fields)


def enter(g, *, preview=None, every=1, checkpoint=None, compare=False):
    """Share the verified opening up to hit 95. Only compare the new timing here."""
    nj.enter_chibi(g, preview=preview, every=every)
    rows = []
    left = START - corner.START
    for count, p1, p2 in corner.read_inputs():
        take = min(count, left)
        rows.append((take, p1, p2))
        left -= take
        if not left:
            break
    points = {f: p for f, p in corner.CHECKS.items() if f <= START}
    captions = tuple(c for c in corner.GUIDE if c[0] <= START)
    return continuation.run(g, corner.START, nj.CHECKS[corner.START].crc, rows,
                            points, captions, {}, preview, every, checkpoint)

CHECKS = {
    96530: both(0xaec728ba, "延后三帧，两人同时起手", hp=(68, 55), hits=(95,), team_score=137352600,
                boss=920),
    96538: both(0xa6232685, "第五轮，牛金向左吸，血赵云下上攻击", hp=(68, 55), pos1=(140, 201),
                pos2=(33, 206), hits=(97,)),
    96579: both(0x5010e65f, "确认连段延续，别被重叠数字误导", hp=(68, 55), hits=(108, 109), boss=886),
    96604: both(0x4276ff2a, "第六轮，牛金下前攻击，血赵云左加攻击", hp=(68, 55), pos1=(115, 203),
                pos2=(13, 208), score=(157853700, 19815700), boss=880),
    96611: both(0x54591e26, "右席接手，画面两个连击数", hp=(68, 55), hits=(117, 118), team_score=185787800),
    96621: both(0xed1333d0, "比较同一时刻，两席分开计", hp=(68, 55), hits=(118, 119),
                score=(163880100, 23916500), team_score=187796600),
    96668: both(0x866a0cd3, "血赵云先下上攻击", hp=(68, 55), pos2=(28, 208), hits=(132,)),
    96673: both(0xb47c137a, "五帧后牛金第七轮", hp=(68, 55), hits=(134,), pos1=(162, 201)),
    96690: both(0xd332a7c3, "过线前，孔明三命", hp=(68, 55), score=(198038500, 25986900), hits=(136, 137)),
    96691: both(0xdcb6b100, "孔明个人过两亿，命数未变", hp=(68, 55), score=(200047300, 25986900),
                hits=(137, 138)),
    96699: both(0xcbfda0d1, "确认首领仍在角落，先别退场", hp=(68, 55), hits=(137, 140),
                team_score=230051800, boss=856),
    96743: both(0x7ae100d0, "第八轮牛金先动，血赵云还不能打", hp=(68, 55), hits=(146, 154), pos1=(162, 203),
                pos2=(26, 214)),
    96746: both(0xf1e3d497, "三帧后血赵云左加攻击，中间不要多点", hp=(68, 55), hits=(146, 155),
                pos2=(26, 214)),
    96754: both(0x8c8f1043, "右席接走一段", hp=(68, 55), hits=(156, 157), score=(234196900, 30107700)),
    96785: both(0x781c317b, "血赵云上移五帧", hp=(68, 55), pos2=(26, 214), hits=(157, 165)),
    96808: both(0xf4b81cf8, "修正后先下上攻击", hp=(68, 55), pos2=(26, 204), hits=(171,),
                team_score=292427800),
    96813: both(0xfe38416f, "牛金第九轮", hp=(68, 55), hits=(173,), pos1=(162, 201)),
    96865: both(0x3fdd335d, "两人同线，首领仍在画面里", hp=(68, 55), hits=(185, 187), boss=808),
    96879: both(0x713debd3, "孔明过三亿，没有再奖一命", hp=(68, 55), hits=(185, 192),
                score=(300487300, 34248500)),
    96881: both(0x0c227c92, "同屏两个标签，先看仍能不能动", hp=(68, 55), hits=(185, 193), timer=87),
    96883: both(0x08b38798, "第十轮牛金先按下", hp=(68, 55), hits=(185, 193)),
    96884: both(0xa96f6c75, "血赵云补左加攻击，提防落点变化", hp=(68, 55), pos2=(26, 210), hits=(185, 193)),
    96885: both(0x9ba62a29, "数字暂时相同，仍要查后续", hp=(68, 55), hits=(185, 193), timer=86),
    96922: both(0x7c9cd097, "复核画面二百零三，未把两端相加", hp=(68, 55), hits=(196, 203),
                team_score=356874200, timer=86),
    96959: both(0xfa76d497, "高点二百一十四，两人无损", hp=(68, 55), hits=(214,),
                score=(342696100, 36298900), boss=782),
    96960: both(0xe16ee7ce, "同一数字仍在，核对两席分数和首领余量", hp=(68, 55), hits=(214,),
                score=(342696100, 36298900), team_score=378995000, boss=781, timer=86, form1="牛金",
                spent1=((5, "0x0233"), (8, "0x0234"))),
}
CUES = (
    (START, "九十五连"),
    (96530, "一起动"),
    (96604, "同步"),
    (96668, "血赵云先"),
    (96743, "牛金先"),
    (96785, "血赵云上移"),
    (96808, "血赵云先"),
    (96883, "牛金先"),
    (96922, "二百零三"),
    (END, "二百一十四"),
)
GUIDE = (
    (96530, "两人等三帧，再同时出招"),
    (96604, "第五轮接下上攻击，第六轮接左加攻击"),
    (96668, "先让血赵云打，下一轮再让牛金先出"),
    (96743, "第七轮牛金比搭档晚五帧"),
    (96746, "到第八轮，牛金先，血赵云三帧后再打"),
    (96785, "往上五帧，修正赵云的脚线"),
    (96813, "血赵云下上攻击，随后牛金第九轮"),
    (96884, "第十轮隔一帧，血赵云补左加攻击"),
    (END, "数字分别核对，检查徐晃血条和双方分数"),
)
TRIALS = {
    96527: {
        "late": ([
            (3, 0, 0), (2, 8, 0), (1, 8, 8), (3, 24, 8), (4, 80, 68),
            (87, 0, 0),
        ], "血赵云再迟两帧", {
            96532: both(0x7917856b, "核对实际出手位置", hp=(68, 55), pos2=(26, 200)),
            96621: both(0x4f092175, "两人的接力已断", hp=(68, 55), hits=(6, 103), team_score=153596600),
            96627: both(0xb5dd27b9, "复看右席分数", hp=(68, 55), hits=(6, 103), team_score=153596600),
        }),
    },
    96604: {
        "short": ([
            (4, 0, 80), (37, 0, 0),
        ], "血赵云继续，孔明不续第六轮", {
            96611: both(0x54591e26, "到一百一十八", hp=(68, 55), hits=(117, 118),
                        score=(161871300, 23916500)),
            96645: both(0xad3d42b8, "等待连段落定", hp=(68, 55), hits=(117, 118), team_score=185787800),
        }),
    },
    96668: {
        "pause": ([
            (5, 0, 0), (3, 8, 0), (3, 24, 0), (4, 80, 0), (67, 0, 0),
        ], "省下血赵云下一发下上攻击", {
            96693: both(0xd382860a, "观察一百三十七连", hp=(68, 55), hits=(137,),
                        score=(200047300, 23916500)),
            96750: both(0x2e26290a, "观察停手后分数", hp=(68, 55), team_score=223963800, hits=(), boss=858),
        }),
    },
    96743: {
        "early": ([
            (1, 8, 0), (2, 8, 80), (2, 24, 80), (1, 24, 0), (4, 80, 0),
            (32, 0, 0), (5, 0, 4), (18, 0, 0), (4, 0, 8), (1, 0, 68),
            (3, 8, 68), (3, 24, 0), (4, 80, 0), (60, 0, 0), (1, 8, 0),
            (2, 8, 80), (2, 24, 80), (1, 24, 0), (4, 80, 0), (67, 0, 0),
        ], "第八轮血赵云早两帧，画面停滞", {
            96746: both(0xf1e3d497, "右席提前两帧已出手", hp=(68, 55), hits=(146, 155)),
            96881: both(0x0c227c92, "仍可见一百九十三", hp=(68, 55), hits=(185, 193), team_score=336744600),
            96885: both(0xa96f6c75, "保留画面校验值", hp=(68, 55), hits=(185, 193), timer=87, boss=802),
            96922: both(0xa96f6c75, "对照正常线已过两百", hp=(68, 55), hits=(185, 193), timer=87, boss=802,
                        team_score=336744600),
            96960: both(0xa96f6c75, "后续按键仍未推进画面", hp=(68, 55), hits=(185, 193),
                        score=(302496100, 34248500), team_score=336744600, boss=802, timer=87),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 96527 or corner.CHECKS[START].crc != 0xf4fd8b3a:
        raise ValueError("需要赤壁左角接力的第九十五连")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, corner.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = enter(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class Relay214Viewer(corner.CornerViewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "含四组后半段时机对照")


def main(argv=None):
    try:
        args = _args(argv)
        cues = tuple(pair for pair in corner.CUES if pair[0] < START) + CUES
        wei._run_lesson(args, "赤壁 · 双人 214 连", END, cues, Relay214Viewer,
                        play, args.compare, "观察左右两席连击数")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
