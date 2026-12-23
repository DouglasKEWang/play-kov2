"""大陆 M204，赤壁 113 连后继续招降徐晃。换戟、金珠、五火神焰扇收尾和分路前的背包。"""
from itertools import groupby
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, corner
else:
    import continuation, corner

nj, wei, zh = corner.nj, corner.wei, corner.zh
START, END = corner.END, 100959
LOG = Path(__file__).with_name("recruit.json")


def both(crc, text, hp=(68, 55), **fields):
    return nj.mark(crc, text, chapter=5, hp=hp, lives=(3, 2), **fields)


CHECKS = {
    96712: both(0x903ee548, "退出牛金再开盘，零次令仍占格子", panel1="items", form1=None,
                used=(8, 5), spent1=((5, "0x0233"), (8, "0x0234")), boss=882),
    96754: both(0x248de804, "铁莲花配民兵册，先看两人都已关盘", selected1="0x022D",
                selected2="0x0218", panel1=None, panel2=None, lotus=(5, 0), militia=(0, 1)),
    96866: both(0x2fcb8c01, "孔明已用三枚，血赵云不要误按下一本", lotus=(2, 0), militia=(0, 0),
                selected2="0x0226", book=(0, 2), boss=833),
    96922: both(0x51070586, "看血条结算后再补", boss=777, timer=86),
    97106: both(0xcf693df8, "铁莲花耗尽，轮到道家密本", lotus=(0, 0), selected1="0x0228",
                manual=(1, 0), boss=736),
    97180: both(0xf3abc7a7, "孔明面向左侧准备按道具键", manual=(1, 0), boss=697, timer=84),
    97220: both(0xdec793e3, "书已用掉，物品栏跳到烟雾弹", manual=(0, 0), selected1="0x022C",
                smoke=(4, 0)),
    97387: both(0x2033b6ae, "徐晃剩六百多，准备换将", boss=611, gauge=(0, 0)),
    97405: both(0xd82f4e49, "血赵云动用一本吴子兵法，孔明先看盘", panel1="items",
                selected2="0x0226", book=(0, 2)),
    97504: both(0x0eca3033, "确认夏侯惇和灯，血赵云还有一本", selected1="0x0230", dun=(1, 0),
                lamp=(1, 0), book=(0, 1), boss=611, timer=80),
    97539: both(0xc981535b, "夏侯惇入场碰到目标，令变灰", form1="夏侯惇", dun=(0, 0),
                spent1=((2, "0x0230"), (5, "0x0233"), (6, "0x0234")), boss=610),
    97673: both(0x835a72f7, "对线后连续下上 B，留意另一个连击数", hits=(7, 8), boss=546),
    97894: both(0x5b530371, "已压到五百以下，血赵云准备换武器", boss=495, weapon2="0x0243",
                halberd=(0, 1)),
    97904: both(0x055c58c5, "从同一帧对照红缨梨花枪和真·方天画戟", pos1=(17, 194), pos2=(354, 126),
                boss=495, score=(153961700, 19872900), timer=76),
    97932: both(0x2b8e6f35, "血赵云开盘选真·方天画戟，枪还在手里", panel2="items", selected2="0x025C",
                weapon2="0x0243", halberd=(0, 1)),
    97986: both(0x96806e33, "装上真·方天画戟，枪转入背包", weapon2="0x025C", pear=(0, 1),
                halberd=(0, 0), selected2="0x0243"),
    98195: both(0xcddeeb9f, "真·方天画戟连按普攻接下上攻击，夏侯惇继续压血", form1="夏侯惇",
                hits=(12, 15), boss=383, pear=(0, 1)),
    98239: both(0xfa71cfeb, "连击消退时再核算本轮得分", score=(154210300, 19933500), boss=354,
                hits=(), timer=73),
    98563: both(0x6036f3db, "观察双方位置，等下一次追击", pos1=(41, 169), pos2=(138, 181),
                boss=316),
    98893: both(0xd41c2d47, "双方靠近再打，保住最后一本吴子兵法", hits=(7, 8), boss=224,
                book=(0, 1)),
    98914: both(0xe65ae72d, "血赵云确认备用红缨梨花枪后换回", selected2="0x0243", pear=(0, 1),
                boss=221),
    98942: both(0xf6b2a281, "枪在手，戟在包，松开道具键", weapon2="0x0243", halberd=(0, 1),
                pear=(0, 0)),
    98993: both(0x8e6c1ea9, "轮到夏侯惇退场", form1="夏侯惇", boss=221, timer=66),
    99090: both(0x23222164, "首先开盘看金珠余量", form1=None, panel1="items",
                selected1="0x022A", gold=(6, 0)),
    99118: both(0xbfa33c08, "关盘，金珠先打三枚", panel1=None, selected1="0x022A",
                gold=(6, 0)),
    99214: both(0x0ab83146, "余三枚，五火神焰扇接朝左下前攻击", gold=(3, 0), hits=(2, 4), boss=167),
    99359: both(0xda11ee7c, "两人继续追，别在这里等气", gold=(3, 0), boss=126, timer=62),
    99512: both(0x0a420bde, "第二轮金珠已经出手", gold=(2, 0), boss=126),
    99579: both(0x47b2197a, "七星灯亮起，立刻停按道具键", gold=(0, 0), selected1="0x021F",
                lamp=(1, 0), boss=100, timer=60),
    99640: both(0x5ab08beb, "血量降到四十三，等伤害扣完", hits=(6, 7), boss=43),
    99690: both(0x24a916c2, "还剩四，不能只看连击数字", hits=(9, 10), boss=4, timer=59),
    99732: both(0xe492ba5e, "孔明向左点一次普攻，血赵云松手", pos1=(68, 174), pos2=(33, 159),
                boss=4, timer=58),
    99740: both(0xbb159c49, "看到十一连，血条延迟几帧", hits=(11,), boss=4),
    99744: both(0x837aa2f8, "血条归零，等徐晃开口", hits=(11,), boss=0,
                score=(154343900, 20050100), lamp=(1, 0)),
    99950: both(0xd13831e9, "倒计时停在五十八，先核对令是否出现", boss=0, timer=58,
                ground_xu=0),
    100072: both(0x09e047b6, "读完对白再确认", prompt="dialogue", ground_xu=0),
    100143: both(0xa2f4fe25, "徐晃令已出现，等它落稳", ground_xu=1, xu=(0, 0)),
    100347: both(0x6f300d8c, "看清令和食物，留给血赵云", ground_xu=1, xu=(0, 0),
                 score=(154343900, 20050100)),
    100405: both(0x3de5b8c1, "血赵云走到令上只点一次攻击", pos2=(170, 170), ground_xu=1),
    100431: both(0xb006d617, "血赵云包内徐晃一次，保留开石", xu=(0, 1), ground_xu=0,
                 used=(5, 5)),
    100465: both(0x1940adbf, "血赵云正在回血", hp=(68, 74), xu=(0, 1)),
    100516: both(0x4e5c088a, "已回二十四，孔明没掉血", hp=(68, 79), xu=(0, 1)),
    100575: both(0x07ee9210, "核对两人分数，准备整理背包", hp=(68, 79), score=(154403900, 20050100),
                 team_score=174454000),
    100656: both(0xa4825f07, "血赵云有徐晃，别顺手召出来", hp=(68, 79), selected2="0x0231", xu=(0, 1),
                 lamp=(1, 0)),
    100929: both(0x8d1ab4c1, "两席等分路，确认武器与剩余物资", hp=(68, 79), weapon1="0x024C",
                 weapon2="0x0243", halberd=(0, 1), book=(0, 1), militia=(0, 1)),
    100959: both(0x32f3210f, "选北彝陵带徐晃开石，或选江陵道救黄盖", hp=(68, 79), prompt="choice",
                 votes={"A": 0, "B": 0}, xu=(0, 1), lamp=(1, 0),
                 spent1=((2, "0x0230"), (4, "0x0233"), (5, "0x0234")), team_score=174454000,
                 score=(154403900, 20050100), book=(0, 1)),
}
CUES = ((START, "退场"), (96754, "铁莲花"), (97180, "道家密本"), (97504, "夏侯惇"),
        (97904, "真·方天画戟"), (98239, "比结算"), (98914, "换回枪"), (99118, "金珠"),
        (99579, "停道具"), (99732, "最后一下"), (100072, "对白"), (100431, "拿令"),
        (END, "选路"))
GUIDE = (
    (96754, "退出牛金，再核对铁莲花和民兵册"),
    (97180, "分两轮用铁莲花，物品栏变动时先停"),
    (97405, "孔明用道家密本，再换夏侯惇，血赵云用吴子兵法"),
    (97904, "夏侯惇下上 B，血赵云先贴近再换真·方天画戟"),
    (98239, "确认手里是真·方天画戟，普攻接下上 A"),
    (98914, "不追出屏，等下一次同线"),
    (99118, "血赵云换回红缨梨花枪，孔明退场选金珠"),
    (99579, "两轮各三枚金珠，注意停在七星灯前"),
    (99732, "等投物伤害扣完，看准还剩几滴"),
    (100072, "五火神焰扇点左加 A，等徐晃开口"),
    (100431, "令牌给血赵云，不急着使用"),
    (END, "血赵云回血，孔明整理背包，分路前复核全队"),
)

# Each patch is (frame, seat, expected mask, replacement mask) for one four-frame tap.
CASES = {
    97405: {
        "book": ([(97405, 2, 512, 0)], "省一本吴子兵法", {
            97539: both(0x10b63c8a, "夏侯惇仍打到人，血赵云还剩两本", book=(0, 2), form1="夏侯惇",
                        boss=610),
            98239: both(0x8a5b241a, "得分与血条相同", book=(0, 2), boss=354,
                        score=(154210300, 19933500)),
            99744: both(0x837aa2f8, "徐晃归零，孔明仍有灯", boss=0, hits=(11,), book=(0, 2),
                        lamp=(1, 0)),
            100959: both(0x32f3210f, "分路前比较背包，血赵云多留一本", hp=(68, 79), book=(0, 2), xu=(0, 1),
                         team_score=174454000, score=(154403900, 20050100), prompt="choice"),
        }),
    },
    97504: {
        "dun": ([(97504, 1, 512, 0)], "不召夏侯惇，后续按键照旧", {
            97539: both(0x40bdd37f, "孔明仍是本体，令还在", form1=None, dun=(1, 0), boss=611),
            97894: both(0xa1776fd7, "按降将节奏不能替代本体打法", hp=(19, 17), boss=584, gauge=(0, 0)),
            98239: both(0xc18da8f8, "此处两人都已残血，立即结束对照", hp=(4, 17), boss=584,
                        score=(153943700, 19851700), dun=(1, 0)),
        }),
    },
    97904: {
        "spear": ([(97953, 2, 512, 0)], "跳过换戟", {
            97986: both(0xd7141fe8, "枪还在手，真·方天画戟留在包里", weapon2="0x0243", pear=(0, 0),
                        halberd=(0, 1)),
            98195: both(0x9b23d5e4, "按同一轮攻击看两人剩余血量", hp=(41, 36), boss=479, hits=()),
            98239: both(0x1b8d21ec, "首轮未能照搬戟的压制节奏", hp=(41, 36), boss=479, score=(153967300, 19872900)),
        }),
    },
    98914: {
        "halberd": ([(98914, 2, 512, 0)], "保留戟不换回红缨梨花枪", {
            98942: both(0xf9de9d9e, "枪还在包里，暂时没有伤害差异", pear=(0, 1), halberd=(0, 0),
                        boss=221),
            99359: both(0xa8b64e67, "三颗金珠后，徐晃还剩一百二十八", boss=128, hits=(2,),
                        gold=(3, 0)),
            99579: both(0x00dae2ae, "血赵云已挨招，孔明先停道具键", hp=(68, 49), boss=103, gold=(0, 0)),
            99744: both(0xbb931f1c, "同样的追击已追不上，别指望自动掉令", hp=(53, 13), timer=58, ground_xu=0),
        }),
    },
    99118: {
        "gold": ([(f, 1, 512, 0) for f in (99119, 99151, 99183, 99498, 99530, 99562)], "省六颗金珠", {
            99359: both(0xba243091, "金珠全在，检查孔明血量", hp=(31, 55), boss=179, gold=(6, 0)),
            99579: both(0x085b58d3, "还剩一百六十五，赶不上原来的收尾", hp=(31, 55), boss=165, gold=(6, 0)),
            99744: both(0xf5fd4092, "计时五十八，仍没有掉令", hp=(31, 55), boss=165, timer=58, ground_xu=0),
        }),
    },
    99732: {
        "skip": ([(99732, 1, 80, 16)], "只向左，省最后一次普攻", {
            99744: both(0x8f873afe, "还剩四点，首领没有倒下", boss=4, hits=()),
            99764: both(0x01757dd5, "血赵云遭到反击", hp=(68, 40), timer=58),
            99950: both(0x92fdcefa, "徐晃已经向右跑，未见令牌", hp=(68, 40), timer=56, ground_xu=0, xu=(0, 0)),
        }),
        "delay": ([(99732, 1, 80, 16), (99784, 1, 0, 80)], "晚五十二帧再点左加攻击", {
            99744: both(0x8f873afe, "还剩四点，等待晚按", boss=4, hits=()),
            99812: both(0x926d076e, "补得太晚，先看血赵云的血量", hp=(68, 40), timer=58),
            99950: both(0xfa485f27, "同样向右离开，未见令牌", hp=(68, 40), timer=56, ground_xu=0, xu=(0, 0)),
        }),
        "plain": ([(99732, 1, 80, 64)], "只按普通攻击，不加左方向", {
            99744: both(0x837aa2f8, "最后一下仍打出十一连", boss=0, hits=(11,)),
            100143: both(0xa2f4fe25, "徐晃令出现", ground_xu=1),
            100959: both(0x32f3210f, "同一位置只点普攻也能拿令", hp=(68, 79), xu=(0, 1), book=(0, 1),
                         team_score=174454000, prompt="choice"),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 96621 or corner.CHECKS[START].crc != 0x430cbd58:
        raise ValueError("需要左角 113 连")
    return zh.replay.read_inputs(path, frames=END - START)


def trials(rows):
    """Keep both routes in step. Change only a known button press, then restore."""
    buttons = [(p, q) for n, p, q in rows for _ in range(n)]
    result = {}
    for origin, arms in CASES.items():
        for name, (patches, label, checks) in arms.items():
            steps = [list(keys) for keys in buttons[origin-START:max(checks)-START]]
            for frame, seat, old, new in patches:
                if not origin <= frame <= max(checks)-4 or seat not in (1, 2):
                    raise ValueError(f"对照输入越界，{name} 第 {frame} 帧")
                for step in steps[frame-origin:frame-origin+4]:
                    if step[seat-1] != old:
                        raise ValueError(f"请核对 {seat}P 第 {frame} 帧的原按键")
                    step[seat-1] = new
            moves = [(sum(1 for _ in run), p, q) for (p, q), run in groupby(steps)]
            result.setdefault(origin, {})[name] = moves, label, checks
    return result


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    rows = read_inputs()
    return continuation.run(g, START, corner.CHECKS[START].crc, rows, CHECKS, GUIDE,
                            trials(rows) if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = corner.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class RecruitViewer(corner.CornerViewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "先看左角七组，再看收将八组输入对照")


def main(argv=None):
    try:
        args = _args(argv)
        wei._run_lesson(args, "赤壁 · 高分招降", END, corner.CUES[:-1] + CUES, RecruitViewer,
                        play, args.compare, "招降徐晃")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
