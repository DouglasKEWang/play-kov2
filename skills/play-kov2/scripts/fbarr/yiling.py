"""大陆 M204 双打第五章。徐晃首战后选路，分别核实降将、换甲和神龙古水。"""
from dataclasses import dataclass
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import xuhuang as xu
else:
    import xuhuang as xu

nj = xu.nj
wei, mh, zh = nj.wei, nj.mh, nj.zh
START = xu.END


@dataclass(frozen=True)
class Route:
    title: str
    filename: str
    checks: dict
    guide: tuple
    cues: tuple

    @property
    def end(self):
        return max(self.checks)


def pair(crc, text, hp=(59, 60), **fields):
    return nj.mark(crc, text, chapter=5, lives=(2, 2), hp=hp, **fields)


def wagon(crc, text, **fields):
    return pair(crc, text, phase=5, **fields)


def liao(crc, text, pixels, **fields):
    return wagon(crc, text, boss_name="张辽", boss_width=704, boss=pixels, **fields)


WAGON = Route(
    "江陵道救黄盖取神龙古水", "jiangling.json",
    {
        100865: pair(0x15f87600, "两人投 B。徐晃令仍在，张郃战的水已经用完", prompt="choice",
                     votes={"A": 0, "B": 2}, water=(0, 0), xu=(0, 1), militia=(0, 1)),
        101291: wagon(0xcfe43b9d, "黄盖求援，留人拦住向他靠近的兵", prompt="dialogue", section=2),
        101415: wagon(0x1c620f3e, "血赵云放民兵策后停 D，自动选到了火焰弹",
                      militia=(0, 0), selected2="0x022B", hits=(2, 2)),
        101823: wagon(0xa46dba69, "2P 有气，朝左拦截", timer=24, gauge=(0, 1)),
        101942: wagon(0xfa1242f0, "检查上方的漏兵", timer=23, gauge=(0, 0)),
        102476: wagon(0x4a17dee4, "黄盖邀上马车，确认救援成功", timer=18, prompt="dialogue"),
        103074: wagon(0xd1dc72dc, "马车上先守左下，两人分看两侧", section=3, timer=58),
        103133: wagon(0x47fcff51, "孔明带着两枚铁莲花上车", lotus=(2, 0), gauge=(0, 0)),
        105687: wagon(0x11ce34a0, "血赵云已攒一格，留给张辽", section=4, gauge=(0, 1)),
        106835: wagon(0x1b0e1532, "孔明也攒够，先不放耗气招", gauge=(1, 1)),
        107491: wagon(0xcfba5fae, "黄盖离车，下一步辨认地上的甲", section=4, gauge=(1, 1)),
        107605: liao(0x0442cd96, "先核对原甲，2P 穿着反刃甲", 704, armor=("0x026B", "0x0277"),
                     armor_drop="0x026C", armor_xy=(229, 184)),
        107783: liao(0x5ed06079, "1P 八阵图，2P 换蚩尤战甲，地上留下反刃甲", 704, gauge=(0, 1),
                     armor=("0x026B", "0x026C"), armor_drop="0x0277"),
        107881: liao(0x874172c2, "等张辽浮起，血赵云对线", 704, gauge=(0, 1)),
        107920: liao(0xe00f3db6, "孔明点 A，血赵云准备好子龙朱雀", 684),
        108020: liao(0xa7810d76, "两席已用气，血条还在扣", 619, hits=(3, 5), gauge=(0, 0)),
        108165: liao(0x08cf6e32, "五火神焰扇下前 A，1P 换到铁莲花", 474, selected1="0x022D"),
        108858: liao(0x16c1931c, "孔明已少五点血，注意两边增援", 365, hp=(54, 60), section=5),
        109704: liao(0x3b0d5510, "用完铁莲花和火焰弹，别连按 D", 136, hp=(54, 60),
                     lotus=(0, 0), fire=(0, 0), hits=(5, 6)),
        110349: liao(0x705a0f6c, "余十点，血赵云与孔明分开接战利品", 10, hp=(54, 60)),
        110478: liao(0x6de8a8b7, "张辽血条清零，还没捡到水", 0, hp=(54, 60), water=(0, 0)),
        110778: wagon(0xd6ae7f1f, "神龙古水在薤叶芸香右下，吴子兵法靠左", hp=(54, 60), ground_herb=1,
                      loot=("0x021B", 295, 200), used=(4, 5), water=(0, 0)),
        110866: wagon(0x82511153, "孔明取到神龙古水，薤叶芸香仍在，血赵云已补血", hp=(54, 98), water=(1, 0),
                      loot=None, used=(5, 5), ground_herb=1),
        110908: wagon(0x1d3aae89, "1P 开盘检查神龙古水一瓶", hp=(54, 98), water=(1, 0),
                      panel1="items", selected1="0x021B", gauge=(0, 0)),
        110932: wagon(0xae544490, "关盘留水，牛金、徐晃和七星灯都在", hp=(54, 98), water=(1, 0),
                      panel1=None, selected1="0x021B", niu=(1, 0), xu=(0, 1), lamp=(1, 0),
                      score=(21730000, 13940100)),
    },
    ((101291, "双人投 B，护黄盖走江陵道，不进北彝陵"),
     (102476, "2P 换民兵策，截住右上黄盖旁边的敌人"),
     (103133, "见到邀请再收铁莲花，马车先守左下"),
     (106835, "左右分工，孔明普通 A，血赵云下上 A，分别蓄气"),
     (107783, "黄盖离车后，孔明开八阵图，血赵云换甲"),
     (108165, "张辽半浮补 A，血赵云出子龙朱雀，五火神焰扇下前 A"),
     (110478, "铁莲花、火焰弹用完停 D，再收张辽"),
     (110866, "孔明接薤叶芸香右下那瓶，血赵云取食物"),
     (110932, "看清物品盘，别误饮")),
    ((100865, "投 B"), (101291, "护黄盖"), (102476, "成功"), (103074, "马车"),
     (107605, "蚩尤战甲甲"), (107881, "子龙朱雀"), (110478, "战胜"), (110778, "掉水"), (110908, "核数")),
)


def cave(crc, text, pixels, hp=(75, 60), **fields):
    return pair(crc, text, hp=hp, phase=7, boss_name="许褚", boss_width=1056, boss=pixels, **fields)


def closing(crc, text, **fields):
    return pair(crc, text, hp=(58, 52), phase=7, **fields)


def axe(crc, text, pixels, **fields):
    return cave(crc, text, pixels, hp=(58, 52), xu=(0, 0), form2="徐晃", **fields)


STONE = 104717
AXE = 113159
RETURN = 113401
NORTH = {
    100853: pair(0xe08af75c, "两人投 A，2P 保留徐晃令", votes={"A": 2, "B": 0}, xu=(0, 1)),
    101260: pair(0xde977690, "北彝陵，留意猛虎和两侧来兵", phase=1, section=2),
    102798: pair(0xd24433aa, "贴上沿前进，遇拒马要对准它的底部", gauge=(0, 1)),
    102998: pair(0xc6e21f7f, "稍向下调整再用五火神焰扇下前 A，血赵云下上 A", section=3),
    103154: pair(0xb44bafd6, "到了投石车后面，孔明收上方食物，血赵云转身拦人", xu=(0, 1)),
    103421: pair(0xea679c4f, "孔明补了十六点，保住两人的气", hp=(75, 60), gauge=(0, 1)),
    104363: pair(0x4e29f75c, "徐晃提示有埋伏，先不按 D", hp=(75, 60), prompt="dialogue", xu=(0, 1)),
    104527: pair(0x33e08124, "剧情中徐晃自己动手开石，血赵云仍是本体", hp=(75, 60), form2=None),
    STONE: pair(0xb05e79ca, "洞口已开，2P 仍有徐晃一次", hp=(75, 60), xu=(0, 1), ready_xu=True),
}

APPROACH = (
    (101260, "徐晃归降后双人投 A，去北彝陵"),
    (102998, "靠上沿过投石路。够不到拒马，稍往下移再打"),
    (103421, "孔明取上方食物，血赵云转身清兵"),
    (STONE, "等徐晃自动劈石，不消耗 2P 令"),
)

CHU = Route(
    "北彝陵徐晃收许褚", "yiling.json",
    {
        **NORTH,
        104771: pair(0x18777598, "从右侧走左上，再转右上进洞", hp=(75, 60), xu=(0, 1)),
        105055: pair(0xe19e2235, "确认已入洞，2P 别误按 D", hp=(75, 60), phase=7, xu=(0, 1)),
        105383: cave(0x0f23bc7e, "等许褚说完，准备一起换线", 1056, prompt="dialogue"),
        105524: cave(0xe756a47b, "两人往上避开第一轮重击，2P 留着令", 1056, ready_xu=True),
        105650: cave(0x337a32e6, "血赵云下移对线后用左右 B 猛龙出闸", 1034, gauge=(0, 0), hits=(2, 4)),
        107234: cave(0xda9c334d, "本段接到九连，两人未掉血", 730, hits=(9,)),
        108227: cave(0xc6a190fa, "孔明有一格，面向左，上下错位避扑", 659, gauge=(1, 0)),
        108421: cave(0xbb528370, "朝左落雷术压住来兵", 600, gauge=(0, 0)),
        108900: cave(0xcd904510, "确认 1P 当前为铁莲花", 568, selected1="0x022D"),
        109115: cave(0x2871564a, "铁莲花已用完，别追着按 D", 518, lotus=(0, 0)),
        110104: cave(0xb315ab26, "1P 烟雾弹，2P 还剩一枚火焰弹", 403, hp=(67, 52),
                     selected1="0x022C", fire=(0, 1)),
        110501: cave(0xc9fe420b, "2P 选民兵策，先清杂兵", 349, hp=(67, 52), selected2="0x0218"),
        110648: cave(0xb90de62e, "民兵策退格，跳到火焰弹，别再按 D", 342, hp=(67, 52),
                     selected2="0x022B", used=(4, 6), militia=(0, 0)),
        110811: cave(0xebd6d7c0, "六格盘徐晃移到正下，关盘后保持选中", 342, hp=(67, 52),
                     ready_xu=True, fire=(0, 1)),
        111243: cave(0xbcc5705d, "七连后许褚还剩二百五十一", 251, hp=(67, 52), hits=(7,)),
        112832: cave(0xba52664a, "还剩八十九，等追击收干净", 89, hp=(58, 52), xu=(0, 1)),
        113074: cave(0x4c28a67d, "还剩三十五，五火神焰扇停手，别先按 D", 35, hp=(58, 52), hits=(3,)),
        113102: cave(0xe3e8224c, "血赵云收招后 D 一次，孔明离开攻击线", 35, hp=(58, 52),
                     xu=(0, 1), ready_xu=True),
        AXE: axe(0x55fa3f1b, "徐晃面对右边下上 A，1P 只走位格挡", 35, used=(4, 6)),
        113183: axe(0xc8bfc51a, "斧击已中", 31),
        113203: axe(0x15d8cefa, "继续等多段伤害", 17),
        113225: axe(0x6a3d535c, "只剩八点，孔明不能抢最后一击", 8),
        113246: axe(0x7859c374, "徐晃击倒许褚，两席都没再掉血", 0, score=(21785000, 14114900)),
        113269: axe(0xb9ee60e5, "击飞位置靠近画面右边，先辨落点", 0),
        RETURN: axe(0xcab1ed6a, "画面恢复，按 D 切回血赵云，两人往右", 0),
        113496: closing(0xac36cae2, "确认 2P 已切回，贴到右侧倒地点", form2=None, xu=(0, 0)),
        113659: closing(0xeb2620e8, "孔明贴身蹲出招降对白", prompt="dialogue"),
        113900: closing(0x3c8797fc, "等许褚答应", prompt="dialogue"),
        114178: closing(0x0c4c570c, "令落在偏下方，孔明有空格，2P 去拿包子", ground_chu=1,
                        chu=(0, 0), used=(4, 6)),
        114323: closing(0x7cce306b, "1P 捡起许褚令，确认地上已没有", ground_chu=0,
                        chu=(1, 0), used=(5, 6)),
        114402: pair(0x198213d9, "核对左上许褚一次，零次夏侯惇和张郃仍占格", hp=(58, 86),
                     selected1="0x0232", panel1="items", chu=(1, 0), ready_chu=False,
                     exhausted1=((1, "0x0230"), (3, "0x0233"))),
        114428: pair(0x05400ded, "关盘。牛金、七星灯、许褚都在，2P 留一枚火焰弹给右路",
                     hp=(58, 86), chu=(1, 0), xu=(0, 0), niu=(1, 0), lamp=(1, 0), fire=(0, 1),
                     used=(5, 6), panel1=None, ready_chu=True, score=(21785000, 14144900)),
    },
    APPROACH + (
        (105383, "往左上对洞口，再向右上进洞"),
        (107234, "避开第一轮攻击，血赵云用猛龙出闸，两人从侧面追"),
        (108421, "留意两侧杂兵，孔明朝左出落雷术"),
        (110501, "铁莲花、烟雾弹与民兵策分次使用，别让援兵抢尾刀"),
        (112832, "2P 重新选徐晃，别扔最后一枚火焰弹"),
        (113102, "血量低了先停攻击，看清血赵云的枪和五火神焰扇都已收招"),
        (AXE, "2P 按 D，确认已经是徐晃"),
        (RETURN, "下上 A 收尾。1P 只走位和格挡"),
        (113659, "2P 切回，任一人到右侧先按下再加 B 蹲"),
        (114178, "看招降对白和令牌落点"),
        (114428, "1P 捡许褚，2P 补血，确认牛金和火焰弹仍在"),
    ),
    ((100853, "投 A"), (104363, "开石"), (105055, "入洞"), (108227, "落雷术"),
     (110811, "选徐晃"), (113074, "停手"), (AXE, "下上 A"), (RETURN, "切回"),
     (113659, "劝降"), (114178, "落令"), (114402, "盘点")),
)


# Controller ports use down=8, right=32, A=64, B=128, D=512. Both players
# approach the right edge. Vary the crouching seat after an identical six frames down.
APPROACH_BODY = [(4, 32, 512), (4, 0, 0), (43, 32, 0), (92, 32, 32), (6, 8, 8)]
ANSWER = [(4, 64, 0), (237, 0, 0), (4, 64, 0), (260, 0, 0)]
NEAR = closing(0x818b5297, "两人到右侧，2P 已切回", form2=None, pos1=(415, 163), pos2=(422, 166))
TRIALS = {
    AXE: {
        "axe": ([(4, 8, 8), (4, 8, 68), (22, 8, 0), (43, 288, 0), (6, 0, 0), (31, 288, 0)],
                "徐晃只出下上 A，再不追招", {f: CHU.checks[f] for f in
                 (113183, 113203, 113225, 113246, 113269)}),
    },
    RETURN: {
        "kong": (APPROACH_BODY + [(78, 136, 0)] + ANSWER, "只有孔明蹲下", {
            113550: NEAR,
            113628: closing(0x71aad916, "诸葛亮开口劝降", prompt="dialogue", pos1=(406, 196)),
            114133: closing(0x7f436602, "许褚令落地", ground_chu=1),
        }),
        "zhao": (APPROACH_BODY + [(78, 0, 136)] + ANSWER, "只有血赵云蹲下", {
            113550: NEAR,
            113628: closing(0x7740589c, "血赵云开口劝降", prompt="dialogue", pos2=(418, 197)),
            114133: closing(0xcaf4f5df, "许褚令落地", ground_chu=1),
        }),
        "idle": (APPROACH_BODY + [(506, 0, 0)], "到场后两人都不蹲", {
            113550: NEAR,
            113628: closing(0xd106d06f, "未触发劝降对白", prompt=None),
            114056: closing(0xe79d9dd6, "有铁莲花，没有许褚令", ground_chu=0, ground_lotus=2),
        }),
        "auto": ([(4, 32, 0)] + APPROACH_BODY[1:] +
                 [(198, 136, 0), (308, 0, 0), (4, 64, 0), (454, 0, 0)],
                 "2P 不按 D，孔明蹲得久一些", {
            113550: closing(0x8a471482, "2P 还是徐晃", form2="徐晃"),
            113748: closing(0x1bcf79b7, "血赵云已经自动切回", form2=None),
            113839: closing(0x3ca19e4d, "也能触发孔明对白", prompt="dialogue"),
            114514: closing(0x97f94710, "确认落令", ground_chu=1),
        }),
    },
}


GOURD = Route(
    "葫芦口密室和夏侯渊的神龙古水", "gourd.json",
    {
        **NORTH,
        104825: pair(0x6105921d, "洞已开，往右下走过岔路", hp=(75, 60), xu=(0, 1), pos1=(379, 172),
                     pos2=(406, 156)),
        105694: pair(0x9d906318, "这段孔明损失八点，血赵云花了一格气清兵", hp=(67, 60), section=4, gauge=(0, 0)),
        106040: pair(0xbfa2005c, "注意投石，别沿用进许褚洞的站位", phase=3, gauge=(1, 0)),
        106528: pair(0x4156b518, "下方拒马前先准备落雷术", gauge=(1, 0)),
        106790: pair(0x1b692ec0, "落雷术已出，转身收漏掉的小兵", gauge=(0, 0)),
        108400: pair(0xbbcedf81, "两人靠上沿，留意滚石和飞扑", pos1=(103, 129), pos2=(384, 190)),
        108681: pair(0xdf48e342, "血赵云稍向左退，等第一块石头过去", section=5, pos2=(214, 119)),
        109033: pair(0xdc43b056, "敌人密集，血赵云准备向左出猛龙出闸", gauge=(0, 1)),
        109181: pair(0x33e9fd17, "血赵云已用气，找机会换到下方", gauge=(0, 0)),
        109684: pair(0xaebc5a7d, "靠墙站，孔明攒回一格", gauge=(1, 0)),
        110222: pair(0x3016e92c, "孔明已出落雷术，小心下一波落石", gauge=(0, 0)),
        111819: pair(0x2cd9d20b, "走左上进山洞，认准右侧木栅", phase=6, section=6),
        113316: pair(0x66b7e55d, "遇蛇，孔明准备落雷术", hp=(59, 58), gauge=(1, 0)),
        113460: pair(0x00a9174f, "清掉蛇，向右走到木栅旁边", hp=(59, 58), gauge=(0, 0), pos1=(176, 162),
                     pos2=(246, 148)),
        113673: pair(0xbee3f93d, "先按下再加跳，蹲住往右进密室", hp=(59, 58), pos1=(62, 142), pos2=(88, 142)),
        114614: pair(0xc99321fb, "驯兽师在场，先看地上有没有战袍", hp=(59, 58), section=7),
        115697: pair(0x0cde6890, "金丝战袍在左边，靠到与它同线按一次拾取", hp=(59, 58),
                     armor=("0x026B", "0x0277"), armor_drop="0x0279", armor_xy=(61, 156)),
        115798: pair(0x168b3fd4, "孔明换上金丝战袍，地上留下原来的明光铠", hp=(59, 58),
                     armor=("0x0279", "0x0277"), armor_drop="0x026B"),
        116380: pair(0x0cdda7b6, "取左下箱的薤叶芸香，别又把甲换回去", hp=(59, 58), armor=("0x0279", "0x0277"),
                     herb=(1, 0), used=(7, 7)),
        116803: pair(0xc92cce96, "向右出密室，准备打夏侯渊", hp=(59, 58), phase=8, gauge=(1, 0)),
        117179: pair(0xa55399ec, "两层血，血赵云先查物品，当前是徐晃", hp=(59, 58), boss_name="夏侯渊", boss=704,
                     boss_width=704, selected2="0x0231"),
        117256: pair(0x3f8fcfe4, "孔明落雷术，血赵云开盘核对民兵策", hp=(59, 58), boss=699, panel2=None,
                     selected2="0x0218", gauge=(0, 0)),
        117341: pair(0x8083f858, "民兵策已出，自动跳到火焰弹", hp=(59, 58), boss=665, militia=(0, 0),
                     selected2="0x022B"),
        117466: pair(0x2265457d, "火焰弹还在，别误用徐晃", hp=(59, 58), fire=(0, 1), xu=(0, 1)),
        117510: pair(0x470abd82, "孔明选烟雾弹，血赵云已经用完火焰弹", hp=(59, 58), selected1="0x022C",
                     fire=(0, 0)),
        117627: pair(0x7c552ea9, "烟雾弹用完跳到铁莲花，注意两侧敌人", hp=(59, 58), boss=616,
                     selected1="0x022D"),
        117913: pair(0xe4e2d0c8, "铁莲花也已用完，停止按道具键", hp=(59, 58), boss=564, lotus=(0, 0)),
        118628: pair(0x94cb3e5f, "夏侯渊第二层，注意屏外攻击", hp=(59, 58), boss=471),
        118914: pair(0x63d6dd7d, "血赵云被打中，别沿同一条线追", hp=(59, 51), boss=407),
        119885: pair(0x11d3fa91, "进入最后一层，打完一套要准备换线", hp=(59, 51), boss=287),
        121271: pair(0x92749236, "对准墙边落点再补伤害", hp=(59, 51), boss=38, section=9),
        121498: pair(0xc22a83d4, "夏侯渊血条归零，还没有水", hp=(59, 51), boss=0, water=(0, 0)),
        121808: pair(0x7a3be146, "神龙古水在两枚铁莲花偏右上，贴下边会捡错", hp=(59, 51),
                     loot=("0x021B", 299, 149), water=(0, 0), ground_lotus=2),
        121882: pair(0x969882e7, "1P只捡神龙古水，两枚铁莲花都还在", hp=(59, 51), water=(1, 0), loot=None,
                     ground_lotus=2),
        121917: pair(0x7010f62c, "六格盘选正下，核实神龙古水一瓶", hp=(59, 51), panel1="items",
                     selected1="0x021B", panel_sel1=2, water=(1, 0)),
        121942: pair(0x23e6471e, "关盘别按道具键，牛金、徐晃、灯和神龙古水都在", hp=(59, 51), panel1=None,
                     water=(1, 0), niu=(1, 0), xu=(0, 1), lamp=(1, 0), score=(21989100, 14272900)),
    },
    APPROACH + (
        (105694, "放弃进洞，沿右下往葫芦口"),
        (106790, "注意投石，五火神焰扇落雷术清兵，再破拒马"),
        (108681, "贴上沿，血赵云退半步避滚石"),
        (110222, "往下换线，血赵云猛龙出闸，孔明再落雷术"),
        (111819, "赶在下一轮落石前去左上山洞"),
        (113460, "清完蛇再靠右侧木栅"),
        (114614, "贴到栅栏先按下再加 B，向右进密室"),
        (115798, "驯兽师附近取金丝战袍，只换一次"),
        (116803, "孔明收左下角薤叶芸香，向右出密室"),
        (117466, "孔明出落雷术。血赵云核实民兵策后再出手"),
        (117913, "用火焰弹、烟雾弹和铁莲花，留降将"),
        (121498, "格挡后换线，收掉夏侯渊"),
        (121942, "神龙古水在铁莲花右上，孔明拿水关盘"),
    ),
    ((100853, "投 A"), (STONE, "过洞口"), (108400, "滚石"), (111819, "山洞"),
     (113460, "蹲进"), (115697, "换甲"), (117179, "夏侯渊"),
     (121498, "战胜"), (121808, "神龙古水"), (121917, "核数")),
)


ROUTES = {"north": CHU, "wagon": WAGON, "gourd": GOURD}


def read_inputs(route, path=None):
    if START != 100809 or xu.CHECKS[START].crc != 0x81c065be:
        raise ValueError("需要保留牛金和徐晃令到分路的主线")
    branch = ROUTES[route]
    source = Path(__file__).with_name(branch.filename) if path is None else path
    if branch is GOURD:
        # The two northern approaches are identical through the automatic strike.
        return (wei.prefix(read_inputs("north"), STONE - START)
                + zh.replay.read_inputs(source, frames=branch.end - STONE))
    return zh.replay.read_inputs(source, frames=branch.end - START)


def _tail(g, branch, rows, preview, every, checkpoint, compare):
    if (g.frame != START or g.region != 0 or g.fps != 60
            or zh.crc32(g.screen()) != xu.CHECKS[START].crc):
        raise ValueError(f"需要大陆 204 双打徐晃归降后的第 {START} 帧")
    events = []

    def capture(game, record):
        events.append(record)
        if checkpoint:
            checkpoint(game, record.copy())

    def reached(game, record):
        capture(game, record)
        if compare and branch is CHU:
            for key, (moves, label, checks) in TRIALS.get(game.frame, {}).items():
                nj._trial(game, moves, checks, key, ((max(checks), "对照 · " + label),),
                          preview, every, capture)

    mh._advance(g, rows, branch.checks, branch.guide, branch.end,
                nj._observe, preview, every, reached)
    return events


def resume(g, route, *, preview=None, every=1, checkpoint=None, compare=False):
    """Continue from xuhuang.play(g) after the first recruitment."""
    zh._check_options(every)
    return _tail(g, ROUTES[route], read_inputs(route), preview, every, checkpoint, compare)


def play(g, route, *, preview=None, every=1, checkpoint=None, compare=False):
    """Cold boot. Each route starts with the same inventory and score."""
    zh._check_options(every)
    rows = read_inputs(route)
    xu.play(g, preview=preview, every=every)
    return _tail(g, ROUTES[route], rows, preview, every, checkpoint, compare)


class RouteViewer(xu.XuViewer):
    def preview(self, g, p1mask, p2mask, label):
        if g.frame in self.checks:
            self._force = True
        super().preview(g, p1mask, p2mask, label)

    def _refresh(self, masks, label, state):
        super()._refresh(masks, label, state)
        if self.frame <= START:
            return
        boss = state.get("boss") or {}
        if boss:
            self._detail = f"{boss['name']}    {boss['hp_pixels']} / {boss['hp_width']}"
        elif any(d.get("item_id") == zh.WATER for d in state.get("drops", ())):
            self._detail = "地上有神龙古水，先看清旁边的物品"
        else:
            self._detail = label
        self._caption_line()


def _args(argv):
    return wei._lesson_args(argv, __doc__, START, max(b.end for b in ROUTES.values()), "--route",
                            "选择分支。"+ "，".join(f"{k} 走{v.title}" for k, v in ROUTES.items()),
                            routes={k: v.end for k, v in ROUTES.items()}, compare_route="north")


def main(argv=None):
    try:
        args = _args(argv)
        branch = ROUTES[args.route]

        def run(g, *, compare=False, **kwargs):
            return play(g, args.route, compare=compare, **kwargs)

        class Viewer(RouteViewer):
            checks = branch.checks

        wei._run_lesson(args, branch.title, branch.end, xu.CUES + branch.cues, Viewer,
                        run, args.compare, "核对两席物品")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
