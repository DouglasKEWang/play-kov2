"""大陆 M204，孔明八阵图弹飞沙摩柯，许褚泰山压顶接六丁开山。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, wood
else:
    import continuation, wood

nj, wei, zh = wood.nj, wood.wei, wood.zh
START, END = wood.END, 160309
LOG = Path(__file__).with_name("hammer.json")
both = wood.both

CHECKS = {
    157134: both(0xf9eb8fc8, "避开正面的牛，先往上", hp=(74, 74), chapter=6, gauge=(1, 0), ox=(1, 0)),
    157254: both(0xa895bca5, "两个人靠上沿，面右防", hp=(74, 74), chapter=6, pos1=(270, 124),
                 pos2=(280, 124), gauge=(1, 0)),
    157418: both(0xb2b43e96, "观察牛群往哪边压", hp=(74, 74), chapter=6, timer=96),
    157828: both(0xbd2ccf8a, "火柱中别乱换将，先走另一条线", hp=(74, 74), chapter=6, gauge=(1, 0)),
    157933: both(0x5671a1cd, "打开一条通路，两席还没掉血", hp=(74, 74), chapter=6,
                 score=(176463800, 39551900)),
    158143: both(0xc1a78d9a, "再一次上下分开", hp=(74, 74), chapter=6, pos1=(89, 208), pos2=(274, 114)),
    158372: both(0x5621f9e7, "不往火柱上钻，注意下一批牛", hp=(74, 74), chapter=6, timer=87),
    158539: both(0xca0b19b1, "两个人各退一边", hp=(74, 74), chapter=6, ox=(1, 0)),
    158875: both(0xb4c1f27d, "段落已变，保持两席血量", hp=(74, 74), chapter=6, timer=82, section=6,
                 score=(176463800, 39551900)),
    159093: both(0x350e5328, "沙摩柯入场，先等血条", hp=(74, 74), chapter=6, boss=None),
    159543: both(0x4928606b, "入场动作没有结束，先不扔道具", hp=(74, 74), chapter=6, ox=(1, 0)),
    159730: both(0xfb26afba, "见三层血条，孔明按上、下加跳，血赵云沿下方绕开", hp=(74, 74), chapter=6,
                 boss=1056, boss_width=1056, boss_name="沙摩柯", gauge=(1, 0), score=(176463800, 39551900),
                 timer=98),
    159765: both(0xab2c353f, "阵起，避开沙摩柯的初动", hp=(74, 74), chapter=6, boss=1056, gauge=(0, 0)),
    159816: both(0x3c06e9cf, "打开八格盘，向下选择许褚", hp=(74, 74), chapter=6, panel1="items",
                 selected1="0x0221", panel_sel1=7),
    159846: both(0xbe49f9c2, "合盘，图标和余数都要确认", hp=(74, 74), chapter=6, chu=(2, 0), panel1=None,
                 selected1="0x0232", boss=1056),
    159887: both(0x808d4bc4, "孔明向左，平点一下攻击，不要立即召将", hp=(74, 74), chapter=6,
                 pos1=(324, 142), pos2=(201, 188), boss=1056, score=(176463800, 39551900)),
    159897: both(0xbc8d7c42, "沙摩柯已经弹开，点道具召许褚", hp=(74, 74), chapter=6, boss=1053),
    159913: nj.mark(0xea4fc945, "换将过渡"),
    159930: both(0x2659997e, "许褚已出场，沙摩柯还在空中", hp=(74, 74), chapter=6, form1="许褚",
                 chu=(1, 0), boss=1038),
    159950: both(0x9f3449dd, "看他向右弹，别照着孔明之前的方向出招", hp=(74, 74), chapter=6, boss=1038),
    159971: both(0xa3101805, "移到右边目标下方，按下、上加跳", hp=(74, 74), chapter=6, boss=1038,
                 form1="许褚", pos1=(348, 142)),
    160002: both(0x6d362cad, "许褚向右起跳", hp=(74, 74), chapter=6, form1="许褚", boss=1038),
    160029: both(0x422bc9d3, "下落中，确认还在版内", hp=(74, 74), chapter=6, form1="许褚"),
    160040: both(0x3f4caf79, "识别二连", hp=(74, 74), chapter=6, hits=(2,), boss=1030),
    160048: both(0x5b294bd5, "三连", hp=(74, 74), chapter=6, hits=(3,), boss=1022),
    160056: both(0xe34c4cce, "四连，孔明开始加分", hp=(74, 74), chapter=6, hits=(4,),
                 score=(176472800, 39551900)),
    160064: both(0x408a1bff, "五连", hp=(74, 74), chapter=6, hits=(5,), score=(176481800, 39551900)),
    160072: both(0x7c775ab8, "六连", hp=(74, 74), chapter=6, hits=(6,), score=(176490800, 39551900)),
    160075: both(0x87749271, "继续观察许褚的坐压动作", hp=(74, 74), chapter=6, hits=(6,), boss=995),
    160099: both(0xe64ff34b, "等坐压收尾，盯住右边目标", hp=(74, 74), chapter=6, hits=(6,), boss=971),
    160122: both(0x644ac58a, "下、右下、右加攻击，开始六丁开山", hp=(74, 74), chapter=6, hits=(6,),
                 pos1=(435, 144), form1="许褚", boss=948),
    160123: both(0x2b0f5ef4, "六连数字刚消失，不要等新数字才动手", hp=(74, 74), chapter=6, hits=()),
    160134: both(0xfb61ed19, "已转到右侧，双锤朝前", hp=(74, 74), chapter=6, form1="许褚", boss=936),
    160149: both(0x8e91783f, "七连，确认后招命中", hp=(74, 74), chapter=6, hits=(7,),
                 score=(176499800, 39551900)),
    160162: both(0xe88367cf, "八连，位置超出可读范围时别追假坐标", hp=(74, 74), chapter=6, hits=(8,),
                 score=(176516000, 39551900)),
    160175: both(0xee3b2860, "同一席显示九连，血赵云没有抢招", hp=(74, 74), chapter=6, hits=(9,),
                 score=(176542600, 39551900), boss=895),
    160225: both(0x0e6c2df7, "连击显示还在，血条仍在结算", hp=(74, 74), chapter=6, hits=(9,), boss=845),
    160226: both(0x478e9be4, "数字消失，先看血条", hp=(74, 74), chapter=6, hits=(), boss=844),
    160250: both(0x6d92d7db, "血条还在走，避免过早比较", hp=(74, 74), chapter=6, boss=820),
    160284: both(0xcd8859f3, "血条到七百九十八", hp=(74, 74), chapter=6, boss=798),
    160309: both(0xed37cb68, "复查血量和分数，保住血赵云和孔明", hp=(74, 74), chapter=6, boss=798,
                 gauge=(0, 0), score=(176542600, 39551900), team_score=216094500, form1="许褚", chu=(1, 0),
                 ox=(1, 0), timer=93),
}
CUES = (
    (START, "火焰洞"),
    (158875, "等首领"),
    (159730, "八阵图"),
    (159846, "选许褚"),
    (159887, "点攻击"),
    (159971, "泰山压顶"),
    (160122, "六丁开山"),
    (160175, "九连"),
    (END, "确认余血"),
)
GUIDE = (
    (START, "留木牛，先防牛群"),
    (158875, "等首领结束入场动作"),
    (159730, "孔明开阵，血赵云往下侧避"),
    (159846, "许褚令选好再合盘"),
    (159887, "孔明点攻击弹飞沙摩柯"),
    (159897, "召许褚，看敌人弹向哪里"),
    (159971, "许褚下上跳，追到右侧"),
    (160122, "趁目标还在空中，下前攻击"),
    (160175, "九连，等血条走完"),
    (END, "敌人还在，先决定下一步"),
)
TRIALS = {
    159846: {
        "direct": ([
            (4, 512, 0), (51, 0, 0), (16, 8, 0), (42, 0, 0), (4, 8, 0),
            (4, 132, 0), (98, 0, 0), (44, 32, 0), (4, 8, 0), (4, 40, 0),
            (4, 96, 0), (129, 0, 0),
        ], "先换许褚，省掉孔明弹飞，走另一条追击路线", {
            159959: both(0x76247382, "换许褚后就出泰山压顶", hp=(74, 74), chapter=6, pos1=(394, 157),
                         boss=1056, form1="许褚"),
            160047: both(0x58d0ff78, "伤害停在一千零二十七", hp=(74, 74), chapter=6, boss=1027),
            160065: both(0xd02c0556, "目标已在另一边，许褚转身", hp=(74, 74), chapter=6, boss=1027),
            160109: both(0x65f4c141, "走四十四帧再下前攻击", hp=(74, 74), chapter=6, boss=1027),
            160184: both(0x16566d1d, "这里见到两连", hp=(74, 74), chapter=6, hits=(2,), boss=997),
            160250: both(0x8d7f3fc7, "这个较短的对照仅供看动作，未按相同节拍", hp=(74, 74), chapter=6,
                         boss=979, score=(176463800, 39551900)),
        }),
    },
    159887: {
        "no_tap": ([
            (4, 16, 0), (6, 0, 0), (4, 512, 0), (51, 0, 0), (15, 40, 0),
            (4, 0, 0), (4, 8, 0), (4, 132, 0), (143, 0, 0), (4, 8, 0),
            (4, 40, 0), (4, 96, 0), (175, 0, 0),
        ], "左加攻击改成只向左", {
            159930: both(0x4bae86a9, "看许褚登场时的血条", hp=(74, 74), chapter=6, boss=1055, form1="许褚"),
            159971: both(0x294571cb, "对比许褚的坐标和沙摩柯位置", hp=(74, 74), chapter=6, pos1=(327, 144),
                         boss=1055),
            160075: both(0xad9bfa1b, "同帧看连击数", hp=(74, 74), chapter=6, hits=(3,),
                         score=(176463800, 39551900)),
            160175: both(0xacb5c613, "六丁开山后看屏幕计数", hp=(74, 74), chapter=6, hits=(6,),
                         score=(176490800, 39551900)),
            160309: both(0x83a197a0, "看余血和两席分数，其他按键保持相同", hp=(64, 74), chapter=6,
                         boss=925, score=(176490800, 39551900), chu=(1, 0)),
        }),
        "tap": ([
            (4, 64, 0), (6, 0, 0), (4, 512, 0), (51, 0, 0), (15, 40, 0),
            (4, 0, 0), (4, 8, 0), (4, 132, 0), (143, 0, 0), (4, 8, 0),
            (4, 40, 0), (4, 96, 0), (175, 0, 0),
        ], "只去掉左，保留点攻击", {
            159930: both(0x2659997e, "看许褚登场时的血条", hp=(74, 74), chapter=6, boss=1038, form1="许褚"),
            159971: both(0xa3101805, "对比许褚的坐标和沙摩柯位置", hp=(74, 74), chapter=6, pos1=(348, 142),
                         boss=1038),
            160075: both(0x87749271, "同帧看连击数", hp=(74, 74), chapter=6, hits=(6,),
                         score=(176490800, 39551900)),
            160175: both(0xee3b2860, "六丁开山后看屏幕计数", hp=(74, 74), chapter=6, hits=(9,),
                         score=(176542600, 39551900)),
            160309: both(0xed37cb68, "看余血和两席分数，其他按键保持相同", hp=(74, 74), chapter=6,
                         boss=798, score=(176542600, 39551900), chu=(1, 0)),
        }),
        "neither": ([
            (10, 0, 0), (4, 512, 0), (51, 0, 0), (15, 40, 0), (4, 0, 0),
            (4, 8, 0), (4, 132, 0), (143, 0, 0), (4, 8, 0), (4, 40, 0),
            (4, 96, 0), (175, 0, 0),
        ], "孔明方向和攻击一起松开", {
            159930: both(0x65b1ace7, "看许褚登场时的血条", hp=(74, 74), chapter=6, boss=1055, form1="许褚"),
            159971: both(0xd462f36c, "对比许褚的坐标和沙摩柯位置", hp=(74, 74), chapter=6, pos1=(348, 144),
                         boss=1055),
            160075: both(0xad9bfa1b, "同帧看连击数", hp=(74, 74), chapter=6, hits=(3,),
                         score=(176463800, 39551900)),
            160175: both(0xacb5c613, "六丁开山后看屏幕计数", hp=(74, 74), chapter=6, hits=(6,),
                         score=(176490800, 39551900)),
            160309: both(0x83a197a0, "看余血和两席分数，其他按键保持相同", hp=(64, 74), chapter=6,
                         boss=925, score=(176490800, 39551900), chu=(1, 0)),
        }),
    },
    159971: {
        "no_jump": ([
            (4, 8, 0), (4, 4, 0), (143, 0, 0), (4, 8, 0), (4, 40, 0),
            (4, 96, 0), (175, 0, 0),
        ], "取消许褚上加跳中的跳", {
            160075: both(0x427624b9, "沙摩柯仍在八阵图里", hp=(74, 74), chapter=6, hits=(), boss=1038),
            160175: both(0xc851070e, "只出后招的计数", hp=(74, 74), chapter=6, hits=(2,), boss=1012),
            160309: both(0x3e1a3187, "复查最终剩余血条", hp=(74, 74), chapter=6, boss=966,
                         score=(176463800, 39551900)),
        }),
    },
    160075: {
        "no_ax": ([
            (47, 0, 0), (4, 8, 0), (4, 40, 0), (4, 32, 0), (175, 0, 0),
        ], "许褚最后一次下前攻只按方向", {
            160122: both(0x644ac58a, "六连仍在", hp=(74, 74), chapter=6, hits=(6,), boss=948),
            160149: both(0x3c5c6a7e, "看许褚的出手", hp=(74, 74), chapter=6, hits=(), form1="许褚"),
            160175: both(0x6e8e5c8d, "留意有没有后面三次加分", hp=(74, 74), chapter=6, hits=(),
                         score=(176490800, 39551900)),
            160309: both(0x07f0ee3c, "对比血量和得分", hp=(43, 58), chapter=6, boss=864,
                         score=(176490800, 39551900)),
        }),
        "plain": ([
            (55, 0, 0), (4, 96, 0), (175, 0, 0),
        ], "省掉下和右下，只用右加攻击", {
            160122: both(0x644ac58a, "六连仍在", hp=(74, 74), chapter=6, hits=(6,), boss=948),
            160149: both(0xbea9765c, "看许褚的出手", hp=(74, 74), chapter=6, hits=(7,), form1="许褚"),
            160175: both(0xe8fe0d29, "留意有没有后面三次加分", hp=(74, 74), chapter=6, hits=(7,),
                         score=(176499800, 39551900)),
            160309: both(0xcafc84e4, "对比血量和得分", hp=(59, 74), chapter=6, boss=840,
                         score=(176499800, 39551900)),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 157095 or wood.CHECKS[START].crc != 0x7c87091e:
        raise ValueError("需要火焰洞取木牛后从右边离开")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, wood.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = wood.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class HammerViewer(wood.WoodViewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "含七种起手、坐压和收尾变化")


def main(argv=None):
    try:
        args = _args(argv)
        cues = (wood.axu.seven.golden.north.recruit.corner.CUES[:-1]
                + wood.axu.seven.golden.north.recruit.CUES[:-1] + wood.axu.seven.golden.north.CUES[:-1]
                + wood.axu.seven.golden.CUES[:-1] + wood.axu.seven.CUES[:-1]
                + wood.axu.CUES[:-1] + wood.CUES[:-1] + CUES)
        wei._run_lesson(args, "沙摩柯 · 八阵图接许褚九连", END, cues, HammerViewer,
                        play, args.compare, "普通攻击弹飞，坐压后继续开山")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
