"""大陆 M204 孙权战。双打三把武器，在子龙朱雀仍在打时插招并比较退路。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import ice
else:
    import ice

wu, nj, wei, mh, zh = ice.wu, ice.nj, ice.wei, ice.mh, ice.zh
both = ice.both
START, CHANGE, ZHUQUE, EXIT, END = ice.END, 116174, 117037, 117147, 117547
LOG = Path(__file__).with_name("sun.json")
BASE = (20137500, 15817400)
HP = (60, 71)

CHECKS = {
    110891: both(0x5ae2f551, "两人出密室，向右进大厅", hp=(72, 71), section=5, phase=2, weapon1="0x024D"),
    111097: both(0x6e6f32fe, "先看有没有挡路兵，别在门口交道具", hp=(72, 71), phase=3, gauge=(0, 1)),
    111283: both(0x3c7dfffa, "血赵云用猛龙出闸开道，留心气量", hp=(72, 71), gauge=(0, 0)),
    111862: both(0x44c5377d, "血赵云格挡后反击，两席又各有一整格", hp=(72, 71), gauge=(1, 1)),
    113609: both(0xfbb4fc50, "天罡劈水扇换向，血赵云接下上A，顺手捡金砖", hp=(72, 71), score=(20088400, 15658400)),
    113984: both(0x1825d34e, "血赵云向右用水兵策，确认少了一格", hp=(72, 71), water_book=(0, 0), used=(7, 6),
                 hits=(2, 3)),
    114519: both(0x4a48acd7, "两人回中线，留好一格给八阵图和子龙朱雀", hp=(72, 71), gauge=(1, 1),
                 pos1=(234, 176), pos2=(226, 161)),
    114799: both(0x63270f06, "孙权登场，先处理豹群", hp=(72, 71), section=7),
    115335: both(0x45827210, "孔明落雷术后缺气，血赵云先顶住", hp=(60, 71), gauge=(0, 1)),
    115641: both(0x79bce7af, "血赵云用民兵策，观察两边的豹群", hp=(60, 71), militia=(0, 0), used=(7, 5)),
    115903: both(0xa3c096c7, "孔明用天罡劈水扇打豹补回一格", hp=(60, 71), gauge=(1, 1), weapon1="0x024D"),
    116174: both(0x0be8bd94, "从这里换武器重试，保留灯和两件神器", hp=(60, 71), gauge=(1, 1), used=(7, 4),
                 lamp=(1, 0), blue=(1, 0), tiger=(1, 0), fan=(1, 0), red=(1, 0), weapon1="0x024D",
                 score=(20137500, 15817400)),
}

CUES = ((START, "出密室"), (111283, "开道"), (113984, "兵策"), (115335, "豹群"),
        (CHANGE, "换武器"), (116798, "八阵图"), (117002, "点 A"), (117029, "子龙朱雀"),
        (117083, "插招"), (EXIT, "撤出"), (END, "结算"))

GUIDE = (
    (111097, "出密室往右进大厅"),
    (111862, "血赵云开道，挡后两下 A 接下上 A"),
    (113984, "天罡劈水扇挥向两边，血赵云兵策打金甲兵"),
    (115335, "孙权先带来豹群，落雷术后要补气"),
    (115903, "血赵云清小兵，孔明用天罡劈水扇补回一格"),
    (CHANGE, "切换武器前，先把两席气量和分数记下"),
)


def _lead(weapon):
    # Fire uses the lower right slot. An ice trial leaves the panel without
    # pressing D. Do not shift the other seat's attack when delaying the tap.
    move = [(4, 256, 0), (14, 0, 0), (9, 40 if weapon.endswith("fire") else 20, 0),
            (7, 0, 0), (4, 256, 0)]
    move += [(586, 0, 0)] if weapon == "ice" else [(18, 0, 0), (4, 512, 0), (564, 0, 0)]
    move += [(4, 4, 8), (4, 136, 8), (34, 0, 8), (48, 0, 272), (6, 0, 0),
             (18, 32, 36), (4, 16, 36), (16, 0, 36), (27, 0, 32), (4, 0, 16), (39, 0, 0)]
    if weapon == "fire":
        move += [(4, 0, 16), (4, 80, 16), (1, 0, 16)]
    else:
        move += [(4, 80, 16), (5, 0, 16)]
    return move + [(18, 0, 0), (4, 0, 8), (4, 0, 132)]


def _during(walk, action, guard):
    actions = {
        "idle": (),
        "one": ((4, 64),),
        "wait": ((8, 0), (4, 64)),
        "skill": ((4, 8), (4, 24), (4, 80)),
        "four": ((4, 64), (11, 0), (4, 64), (10, 0), (4, 64), (9, 0), (4, 64)),
    }
    move = [(walk, 16, 0)] + [(n, key, 0) for n, key in actions[action]]
    move.append((EXIT - ZHUQUE - sum(n for n, _, _ in move), 0, 0))
    retreat = ([(94, 4), (31, 32), (49, 8), (39, 272), (5, 0), (12, 272)] if guard
               else [(42, 4), (56, 32), (80, 20), (52, 4)])
    return move + [(75, 8, 8), (95, 32, 32)] + [(n, key, key) for n, key in retreat]


def _battle(crc, text, hp=HP, **expected):
    return both(crc, text, hp, boss_name="孙权", boss_width=1408, **expected)


# CRCs come from four separate lead-ins. HP is the bar remaining at Zhao's input.
LEADS = {
    "ice": ("0x024D", 0x424b12a9, 0x6fa73bb2, 0x6a7fda10, 0x184dc017, 1394),
    "red": ("0x0262", 0x250d6b87, 0x7835ca20, 0x776a7337, 0x4386d7df, 1392),
    "fire": ("0x024C", 0x0fcca5f6, 0xc074fddb, 0x816843d2, 0x1a7b3518, 1393),
    "early_fire": ("0x024C", 0x0fcca5f6, 0xc074fddb, 0x816843d2, 0x0e53e679, 1389),
}


def _case(label, weapon, walk, action, at_hits, at_score, at_combo, at_end, early, hit,
          left, delta, *, hp=HP, guard=False):
    item, equip, full, launch, cast, before = LEADS[weapon]

    def gained(extra):
        return tuple(a + b for a, b in zip(BASE, extra))

    checks = {
        116280: both(equip, label + "，核对手持武器", HP, weapon1=item, gauge=(1, 1)),
        116761: _battle(full, "孙权四层，留意两席的气", boss=1408, score=BASE),
        117002: _battle(launch, "两人在右侧朝左，按武器调整第一下", boss=1408,
                        pos1=(318, 173), pos2=(360, 179), gauge=(0, 1)),
        117029: _battle(cast, "血赵云下上 B，孔明不再调整起手", boss=before),
        117098: _battle(at_hits, label + "，看两席得分", score=gained(early), gauge=(0, 0)),
        117191: _battle(at_score, "已有得分，仍要等血条结算", hits=hit, score=gained(delta)),
        END: _battle(at_end, label + "，结算", hp=hp, boss=left, score=gained(delta)),
    }
    checks[117083] = _battle(at_combo, "子龙朱雀伤害中，留意屏内的豹", weapon1=item,
                             hits=(2, 3) if action == "skill" else (2,))
    return _lead(weapon) + _during(walk, action, guard), label, dict(sorted(checks.items()))


CASES = {
    "ice_idle": _case("天罡劈水扇走近不补", "ice", 46, "idle",
                      0x6a2d564d, 0x48009ae5, 0xf2a5817b, 0x793848fd,
                      (0, 61200), (), 1074, (0, 61200)),
    "red_idle": _case("赤峰剑走近不补", "red", 56, "idle",
                      0x26a5b7bd, 0xe1ffa921, 0xa3790e6d, 0x78f69e1a,
                      (0, 61200), (), 1072, (0, 61200)),
    "red": _case("赤峰剑等到第三击再补四次", "red", 56, "four",
                 0x0361221b, 0xca7479c7, 0xa3790e6d, 0xeff7ead0,
                 (0, 61200), (10,), 975, (62400, 61200)),
    "red_early": _case("赤峰剑照搬天罡劈水扇，留意反击", "red", 46, "four",
                       0x510b2b23, 0x9f32040f, 0xa3790e6d, 0xd317d278,
                       (1600, 61200), (11,), 947, (99000, 61200), hp=(28, 51)),
    "fire_early": _case("五火神焰扇按天罡劈水扇节拍起手", "early_fire", 46, "idle",
                        0xd0136242, 0x15ff706a, 0x00ee28e1, 0xbc473adb,
                        (0, 0), (), 1145, (0, 0), hp=(47, 71)),
    "fire_late": _case("五火神焰扇第一次A延后四帧", "fire", 46, "idle",
                       0x0a8e271f, 0x29e6010e, 0xebf44e50, 0x38f45044,
                       (0, 61200), (), 1065, (0, 61200)),
    "fire_idle": _case("五火神焰扇走近不补", "fire", 28, "idle",
                       0x6ce2cc2b, 0x83164206, 0x59196763, 0x38f45044,
                       (0, 61200), (), 1065, (0, 61200)),
    "fire_a": _case("五火神焰扇早按一下A，血赵云失分", "fire", 28, "one",
                    0xbf2036b2, 0x0415445a, 0x2f741535, 0xe8641a63,
                    (0, 0), (), 1282, (0, 0)),
    "fire_wait": _case("五火神焰扇等八帧再点A", "fire", 28, "wait",
                       0x6b33b177, 0xd04e4185, 0xb35591db, 0xb59797fa,
                       (0, 61200), (), 1122, (0, 61200)),
    "fire_s": _case("五火神焰扇下前A，原撤退会挨打", "fire", 28, "skill",
                    0xaece972a, 0x776a0c33, 0x0ea61e8d, 0x1aa4c2f9,
                    (0, 122400), (11,), 994, (111200, 122400), hp=(60, 47)),
    "guard_wait": _case("五火神焰扇等八帧点A再撤开挡", "fire", 28, "wait",
                        0x6b33b177, 0xd04e4185, 0xb35591db, 0x94098009,
                        (0, 61200), (), 1122, (0, 61200), guard=True),
    "guard": _case("五火神焰扇下前A再撤开挡", "fire", 28, "skill",
                   0xaece972a, 0x776a0c33, 0x0ea61e8d, 0x05511ffd,
                   (0, 122400), (11,), 994, (111200, 122400), guard=True),
    "ice": _case("天罡劈水扇见两击后补四次", "ice", 46, "four",
                 0xf155bb42, 0x472e1a3a, 0xf2a5817b, 0x1f40abce,
                 (600, 61200), (11,), 983, (92000, 61200)),
}


def read_inputs(path=LOG):
    if START != 110621 or ice.CHECKS[START].crc != 0x6ee98d7c:
        raise ValueError("需要密室中换好天罡劈水扇的双打路线")
    return zh.replay.read_inputs(path, frames=CHANGE - START)


def _guide(label):
    return ((116280, label), (116798, "两人各一格，等孙权出场"),
            (117002, "八阵图启动，右侧向左"), (ZHUQUE, "先点 A，再出子龙朱雀"),
            (EXIT, label), (END, label + "，一起撤开，等血条停稳"))


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    if (g.frame != START or g.region != 0 or g.fps != 60
            or zh.crc32(g.screen()) != ice.CHECKS[START].crc):
        raise ValueError(f"需要大陆 204 双打换好天罡劈水扇的第 {START} 帧")
    events = mh._advance(g, read_inputs(), CHECKS, GUIDE, CHANGE,
                         nj._observe, preview, every, checkpoint)

    def capture(game, point):
        events.append(point)
        if checkpoint:
            checkpoint(game, point.copy())

    if compare:
        for key, (rows, label, checks) in CASES.items():
            if key != "ice":
                nj._trial(g, rows, checks, key, _guide(label), preview, every, capture)
    rows, label, checks = CASES["ice"]
    return events + mh._advance(g, rows, checks, _guide(label), END, nj._observe,
                                preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    lead = ice.play(g, preview=preview, every=every, compare=compare, checkpoint=checkpoint)
    return lead + resume(g, preview=preview, every=every, compare=compare, checkpoint=checkpoint)


class SunViewer(ice.IceViewer):
    def preview(self, g, p1mask, p2mask, label):
        if g.frame in CHECKS or g.frame in CASES["ice"][2]:
            self._force = True
        super().preview(g, p1mask, p2mask, label)

    def _refresh(self, masks, label, state):
        super()._refresh(masks, label, state)
        if self.frame <= START:
            return
        item = (state.get("players", {}).get(1) or {}).get("weapon_id_hint")
        name = {"0x024D": "天罡劈水扇", "0x0262": "赤峰剑", "0x024C": "五火神焰扇"}.get(item, "检查手持")
        boss = state.get("boss") or {}
        self._detail = name + ("    孙权 " + str(boss["hp_pixels"]) + " / 1408" if boss else "")
        self._caption_line()


def _args(argv):
    return wei._lesson_args(argv, __doc__, CHANGE, END, "--compare", "对照三把武器的插招和撤退，含甘宁战")


def main(argv=None):
    try:
        args = _args(argv)
        wei._run_lesson(args, "孙权战 · 子龙朱雀中插招", END, CUES, SunViewer,
                        play, args.compare, "天罡劈水扇组结算")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
