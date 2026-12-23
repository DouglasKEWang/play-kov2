"""大陆 M204 赤壁左角八阵图。血赵云配合牛金，比较同一帧的 99 与 109 连，再看 113 连。"""
from itertools import groupby
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import chibi, continuation
else:
    import chibi, continuation

nj, wei, zh = chibi.nj, chibi.wei, chibi.zh
mark = chibi.mark
START, LIFT, END = nj.CHIBI, 96527, 96621
LOG = Path(__file__).with_name("corner.json")


def extra(crc, text, **fields):
    return nj.mark(crc, text, chapter=5, hp=(68, 55), lives=(3, 2), **fields)


CHECKS = {
    95415: mark(0x032335a2, "孔明清兵蓄一格，确认牛金与玄武神器仍在", ready_niu=True, gauge=(1, 0), niu=(1, 0),
                turtle=(0, 1), score=(21262100, 14310900), team_score=35573000),
    95579: mark(0x926eb021, "徐晃出场先避箭", timer=98, gauge=(1, 0)),
    95736: mark(0x8b5364d4, "两人靠左，往左下角引徐晃", pos1=(195, 139), pos2=(153, 161), boss=1056,
                boss_name="徐晃", boss_width=1056),
    95811: mark(0x1a67346a, "孔明到左边后往下，血赵云别堵路", pos1=(42, 143), pos2=(14, 161)),
    95861: mark(0x9dfd1dc0, "面向右格挡，等徐晃落到自己左边", pos1=(34, 205), pos2=(87, 161)),
    95953: mark(0xde4b0e12, "孔明在右侧开八阵图，血赵云从右边回左下", pos1=(185, 205), pos2=(270, 161),
                boss=1056, timer=96),
    95997: mark(0xc66e2dbd, "阵石起，等徐晃横身", pos1=(184, 199), gauge=(0, 0)),
    96051: mark(0x8181585b, "孔明开始往左贴近，血赵云停在旁边", pos1=(181, 199), pos2=(126, 200)),
    96088: mark(0x52b7af36, "孔明松方向，核对牛金令", selected1="0x0234", niu=(1, 0)),
    96094: mark(0x8c91d88a, "贴近才点道具键，确认出场能碰到徐晃", boss=1056, pos1=(69, 199),
                pos2=(119, 200), ready_niu=True),
    96139: mark(0x6d1c84cf, "变身打中，血条已扣一，血赵云选左上玄武神器", form1="牛金", boss=1055,
                panel2="items", selected2="0x0215", turtle=(0, 1), ready_turtle=False),
    96161: mark(0x241db4b9, "关盘确认玄武神器一次，血赵云按道具键", panel2=None, selected2="0x0215",
                ready_turtle=True),
    96182: mark(0xfbd3616b, "玄武神器用掉，牛金退回右侧再转身", turtle=(0, 0), used=(8, 5), form1="牛金"),
    96207: mark(0x0f0354fa, "牛金面左第一轮，血赵云左加攻击", pos1=(167, 199), pos2=(119, 200), boss=1055,
                form1="牛金"),
    96226: mark(0x6169a78b, "看见初段数字，两人留在同线", hits=(3,), pos1=(170, 205), pos2=(105, 200)),
    96245: mark(0x5ba6d31d, "两个连击分别读，不相加", hits=(7, 10), team_score=35733000),
    96273: mark(0xf5873bdd, "血赵云跟着前段普通攻击，等回落", hits=(15, 20), pos2=(39, 200)),
    96293: mark(0x708021f1, "第二轮，血赵云准备追地", boss=987, hits=(27, 29), score=(24145700, 15104500)),
    96309: mark(0x6e2c8662, "看同屏两个数字和双方实际分数", hits=(31, 32), score=(24823300, 15674900)),
    96345: mark(0xbfc5c92b, "大数字走到四十六，牛金先别离开", hits=(32, 46), team_score=49321400),
    96379: mark(0x51eaaf4d, "先向上十帧，保持与目标纵距", pos1=(159, 205), pos2=(33, 200), hits=(56,)),
    96389: mark(0xc93e0997, "牛金面左第三轮", pos1=(164, 196), hits=(56,)),
    96430: mark(0x704a6cdd, "徐晃暂时退屏时再看血条与分数", boss=951, hits=(65,), team_score=77088600),
    96459: mark(0xc4bdb4d0, "七十七连时队伍已过一亿，第四轮朝左", hits=(77,), score=(85519300, 15674900),
                team_score=101194200,
                boss=939, timer=91),
    96481: mark(0x1ce35bb7, "这局继续压血，不能凭达标分数判断招降", hits=(81,), boss=934),
    96494: mark(0x7fb38746, "孔明九千九百五十八万零九百，仍是两命", hits=(84,), score=(99580900, 15674900)),
    96495: extra(0x847e94bd, "个人过亿，状态先报三命，画面还差一帧", hits=(85,),
                score=(101589700, 15674900)),
    96496: extra(0x4a298078, "画面显示加一，看孔明左上角，血赵云仍是两命", hits=(85,),
                score=(101589700, 15674900)),
    96502: extra(0xb0225734, "孔明已多一命，血赵云留左下", hits=(87,), pos2=(26, 200),
                 score=(105607300, 15674900)),
    96527: extra(0xf4fd8b3a, "分岔，血赵云再接下上攻击，孔明输入不变", hits=(95,), pos1=(162, 201),
                pos2=(26, 200), score=(121677700, 15674900), boss=921),
    96530: extra(0x58e4f72c, "牛金按原计划打第五轮", hits=(95,), boss=920),
    96535: extra(0xc388befa, "血赵云已输入八帧，尚需等命中结算", hits=(97,), boss=919),
    96548: extra(0xd6548158, "数字接近一百，留意左侧标签", hits=(98, 99), score=(127704100, 17745300)),
    96552: extra(0xd34d4864, "刚到一百，不能把百位漏掉", hits=(98, 100), team_score=147458200),
    96568: extra(0xb3ccd058, "首领血条还在扣，别急着退场", hits=(98, 105), boss=890),
    96579: extra(0x850eace1, "与停手分支同帧比较，两席合计已多两千余万", hits=(107, 109),
                score=(145783300, 19815700), team_score=165599000, boss=886, timer=90),
    96584: extra(0x9833fb32, "另有小兵中招，标签会交替显示", hits=(2, 107), boss=886),
    96592: extra(0x97f68794, "继续观察队伍分数，勿把多个数字相加", hits=(107, 111), team_score=169634200),
    96609: extra(0x8ee4db27, "已到一百一十三，确认两人各自分数", hits=(107, 113),
                score=(153868900, 19815700), team_score=173684600),
    96621: extra(0x430cbd58, "连击一百一十三，徐晃还有八百八十二，转入抢时间", hits=(107, 113), boss=882,
                timer=89, score=(153868900, 19815700), team_score=173684600, niu=(0, 0),
                spent1=((5, "0x0233"), (8, "0x0234")), lamp=(1, 0)),
}
CUES = ((START, "蓄气"), (95736, "拉到左角"), (95953, "八阵图"), (96094, "贴身召将"),
        (96139, "选玄武神器"), (96207, "第一轮"), (96293, "第二轮"), (96379, "上移"),
        (96389, "第三轮"), (96459, "队伍过亿"), (96495, "奖命"), (LIFT, "接或停"), (96552, "一百"),
        (96579, "同帧比"), (END, "一百一十三"))
GUIDE = (
    (95415, "血赵云分线，孔明攒够一格，留牛金和玄武神器"),
    (95736, "见徐晃先上移避箭"),
    (95953, "两人拉左，孔明向下再朝右格挡"),
    (96094, "开阵后往左贴，确认能用牛金"),
    (96161, "点 D 让牛金入场命中。血赵云选玄武神器，关盘再用"),
    (96207, "牛金向右拉开距离后回头，血赵云靠近左角"),
    (96379, "牛金朝左下前攻击两轮，血赵云同线跟打"),
    (96389, "孔明向上修正十帧"),
    (96459, "牛金第三轮，先观察连击与总分"),
    (LIFT, "牛金第四轮后血赵云准备下上攻击"),
    (96579, "血赵云再打一轮下上攻击，孔明按原时机打第五轮"),
    (END, "看两个标签的较大值，核算个人分数与首领剩余血量"),
)

# Fork, first muted frame, exclusive end, caption and observations. Only 2P changes.
INTERVENTIONS = {
    "no_turtle": (96161, 96161, 96165, "省玄武神器，其余输入不变", {
        96182: mark(0xa3338454, "玄武神器仍在背包", turtle=(0, 1), used=(8, 6)),
        96459: mark(0xd07ae070, "同样七十七连，核对两席分数", hits=(77,), boss=939,
                    score=(53390700, 14992900),
                    team_score=68383600),
        96527: mark(0x66d99018, "对照，省玄武神器，其余输入不变", hits=(80,), team_score=71396800, boss=935),
        96579: mark(0xac0b0e6b, "对照，省玄武神器，其余输入不变", hits=(), team_score=71396800, boss=935),
        96621: mark(0xa52e5c83, "对照结算，省玄武神器，其余输入不变", hits=(6,), score=(56429100, 14992900),
                    team_score=71422000, boss=935, turtle=(0, 1)),
    }),
    "rest": (96161, 96161, 96621, "未放玄武神器也不追击", {
        96527: mark(0x4a4aedf5, "对照，未放玄武神器也不追击", hits=(87,), team_score=78218200, boss=955),
        96579: mark(0x51f42165, "对照，未放玄武神器也不追击", hits=(90,), team_score=81231400, boss=951),
        96621: mark(0xb6cd03dd, "对照结算，未放玄武神器也不追击", hits=(), score=(66920500, 14310900),
                    team_score=81231400, boss=951, turtle=(0, 1)),
    }),
    "no_normal": (96207, 96207, 96269, "省前三下普通攻击", {
        96527: extra(0x4fe08e84, "对照，省前三下普通攻击", hits=(89,), team_score=125284200, boss=935),
        96579: extra(0x70e8b217, "对照，省前三下普通攻击", hits=(93,), team_score=133319400, boss=930),
        96621: extra(0xe54dee1e, "对照结算，省前三下普通攻击", hits=(), score=(117699700, 15619700),
                    team_score=133319400, boss=930, turtle=(0, 0)),
    }),
    "late_only": (96207, 96207, 96307, "只留最后一次下上攻击", {
        96527: extra(0xa5479e92, "对照，只留最后一次下上攻击", hits=(87,), team_score=120863400, boss=955),
        96579: extra(0x653e14a9, "对照，只留最后一次下上攻击", hits=(91,), team_score=128898600, boss=950),
        96621: extra(0x3b4761ec, "对照结算，只留最后一次下上攻击", hits=(), score=(114587700, 14310900),
                    team_score=128898600, boss=950, turtle=(0, 0)),
    }),
    "turtle_only": (96207, 96207, 96621, "放玄武神器后停手", {
        96527: extra(0xa5479e92, "对照，放玄武神器后停手", hits=(87,), team_score=120863400, boss=955),
        96579: extra(0x28b9862b, "对照，放玄武神器后停手", hits=(91,), team_score=128898600, boss=950),
        96621: extra(0x2214a418, "对照结算，放玄武神器后停手", hits=(), score=(114587700, 14310900),
                    team_score=128898600, boss=950, turtle=(0, 0)),
    }),
    "no_first": (96293, 96299, 96307, "省第一次下上攻击", {
        96527: extra(0x0ab17ac8, "对照，省第一次下上攻击", hits=(95,), team_score=137352600, boss=921),
        96579: extra(0x850eace1, "对照，省第一次下上攻击", hits=(107, 109), team_score=165599000, boss=886),
        96621: extra(0x430cbd58, "对照结算，省第一次下上攻击", hits=(107, 113), score=(153868900, 19815700),
                    team_score=173684600, boss=882, turtle=(0, 0)),
    }),
    "no_last": (96527, 96527, 96535, "省第二次下上攻击", {
        96579: extra(0x91cfe4f4, "对照，省第二次下上攻击", hits=(99,), team_score=145387800, boss=908),
        96621: extra(0x5a02e6bb, "对照结算，省第二次下上攻击", hits=(6,), score=(129763300, 15674900),
                    team_score=145438200, boss=908, turtle=(0, 0)),
    }),
}


def read_inputs(path=LOG):
    if START != 93911 or nj.CHECKS[START].crc != 0x9f9dbd42:
        raise ValueError("需要牛金、玄武神器都在的赤壁开局")
    return zh.replay.read_inputs(path, frames=END - START)


def trials(rows):
    buttons = [(p, q) for n, p, q in rows for _ in range(n)]
    result = {}
    for key, (origin, first, until, label, checks) in INTERVENTIONS.items():
        if not origin <= first < until <= max(checks) <= END:
            raise ValueError("请核对血赵云对照输入的范围")
        segment = buttons[origin-START:max(checks)-START]
        alt = [(p, 0 if first <= f < until else q) for f, (p, q) in enumerate(segment, origin)]
        moves = [(sum(1 for _ in run), p, q) for (p, q), run in groupby(alt)]
        result.setdefault(origin, {})[key] = moves, label, checks
    return result


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    rows = read_inputs()
    return continuation.run(g, START, nj.CHECKS[START].crc, rows, CHECKS, GUIDE,
                            trials(rows) if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    nj.enter_chibi(g, preview=preview, every=every)
    return resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class CornerViewer(nj.NiuViewer):
    checks = CHECKS

    def preview(self, g, p1mask, p2mask, label):
        if g.frame in CHECKS or any(g.frame in v[4] for v in INTERVENTIONS.values()):
            self._force = True
        super().preview(g, p1mask, p2mask, label)

    def _refresh(self, masks, label, state):
        super()._refresh(masks, label, state)
        if self.frame <= START:
            return
        players = state.get("players", {})
        if 1 in players and 2 in players:
            total = sum(players[i]["score"] for i in (1, 2))
            hits = sorted({x["value"] for x in state.get("hit_labels", ())}, reverse=True)
            words = " / ".join(str(v) for v in hits)
            self._detail = f"合计 {total:,}" + (f"    HIT {words}" if words else "")
        self._caption_line()


def _args(argv):
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "分七组比较玄武神器、普通攻击及两次下上攻击")


def main(argv=None):
    try:
        args = _args(argv)
        wei._run_lesson(args, "赤壁 · 左角接力", END, CUES, CornerViewer,
                        play, args.compare, "核对两席分数和剩余时间")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
