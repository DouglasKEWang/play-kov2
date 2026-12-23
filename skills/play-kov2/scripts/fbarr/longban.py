"""群雄争霸大陆 204 双打教学 · 长坂坡保箱取枪、救阿斗与井下取甲。"""
import argparse
from dataclasses import dataclass
from pathlib import Path
from zipfile import BadZipFile
from zlib import crc32

if __package__:
    from . import replay, spectate
    from .pgm import PGM, keymask
else:
    import replay
    import spectate
    from pgm import PGM, keymask


LOG = Path(__file__).with_name("longban.json")
START = replay.RIVER_END
ROOM, EXIT, GIFT = 45598, 46865, 47814
BRIDGE, FULL = 49031, 50654
WELL, KID = 53545, 53780
TUNNEL, TWO_BOXES, FAN_ARMOR, BOTH, BOOK_CHECK = 54184, 54452, 54599, 54878, 55034
PEAR, NORMAL, LAMP, MILITIA = "0x0243", "0x0242", "0x021F", "0x0218"
GOLD = "0x022A"
SWORD, FAN, BOOK = "0x0248", "0x024C", "0x0226"
LIGHT, CHAIN, BLADE = "0x026B", "0x026A", "0x0277"
ARMOR = (LIGHT, CHAIN)
EQUIPPED = (LIGHT, BLADE)
ARMOR_NAMES = {LIGHT: "明光铠", CHAIN: "锁子甲", BLADE: "反刃甲", "0x026C": "蚩尤战甲",
               "0x0269": "青铜甲", "0x026D": "秦皇宝甲", "0x026F": "蛮王藤甲",
               "0x0275": "张鲁战袍", "0x0279": "金丝战袍", "0x027A": "风神袍"}
NAMES = {PEAR: "红缨梨花枪", NORMAL: "长枪", LAMP: "七星灯", MILITIA: "民兵策",
         SWORD: "长剑", FAN: "五火神焰扇", BOOK: "吴子兵法"}


@dataclass(frozen=True)
class Mark:
    crc: int
    text: str
    fields: dict
    seats: tuple


def mark(crc, text, *, seats=(1, 2), **expected):
    return Mark(crc, text, expected, seats)


@dataclass(frozen=True)
class Control:
    name: str
    title: str
    rows: tuple
    checks: dict


# A mark with no expected fields uses only the screen. Actors can be hidden during transitions.
CHECKS = {
    41036: mark(0x1978d71e, "孔明下令掩护百姓", hp=(33, 25), score=(2177900, 1574700)),
    41209: mark(0x24a53708, "守住百姓撤离的通道", lives=(2, 2), water=(0, 1)),
    42317: mark(0x7ed7f99a, "老人从右侧出现，双人各有一格气", gauge=(1, 1)),
    42419: mark(0x3cc4cad3, "老人正往左走，两人留在右侧拦截", hp=(33, 25), gauge=(1, 1)),
    42507: mark(0x229a5619, "血赵云先出猛龙出闸，孔明接落雷术", gauge=(0, 0)),
    42659: mark(0x3cb79fa2, "老人离开画面，后面再核对答谢", hp=(33, 25), score=(2222900, 1699300)),
    44297: mark(0x1cdfdddc, "骑兵仍在附近，孔明留一格气进屋", hp=(24, 16), gauge=(1, 0)),
    45194: mark(0x670f6b0c, "屋前仍有骑兵，准备回到草垛边", gauge=(1, 0), gold=(4, 7)),
    45276: mark(0xfb95614c, "两人面向左，退到草垛上方入口附近", gold=(4, 5)),
    45360: mark(0x97fc4a55, "孔明先向上，血赵云跟进", hp=(24, 16), gauge=(1, 0)),
    45410: mark(0x456d52f0, "孔明已离开街面，血赵云还在屋外"),
    45553: mark(0x6dcbb0aa, "血赵云向左上修正位置，跟着进屋"),
    ROOM: mark(0xd37a4e7d, "密室出现三名胖兵，先保右下木箱",
               hp=(24, 16), gauge=(1, 0), gold=(4, 5), cart="intact", chest_x=704),
    45669: mark(0xa479fb11, "落雷术闪白，血赵云已用一枚金珠",
                gauge=(0, 0), gold=(4, 4), score=(2281500, 1867700)),
    45735: mark(0xae0fb7c0, "胖兵倒下，右下木箱留在原位", chest_x=704, cart="intact"),
    45778: mark(0xd8cfef57, "血赵云靠近右下木箱", pear=(0, 0), hp=(24, 16)),
    45825: mark(0xcf907669, "红缨梨花枪已掉在右下角，尚未入袋",
                pear=(0, 0), drop=PEAR, drop_xy=(391, 206)),
    45937: mark(0x508f2186, "血赵云拾取红缨梨花枪，仍选着金珠", pear=(0, 1), selected2=GOLD, drop=None, weapon2=NORMAL),
    46043: mark(0xb2c17a58, "靠近右侧木车，准备开道具盘", cart="intact"),
    46093: mark(0xbdea3987, "2P 打开道具盘，枪在下方", selected2=GOLD, panel2="items"),
    46123: mark(0x635e39c7, "2P 选中红缨梨花枪，尚未换上",
                selected2=PEAR, panel2="items", pear=(0, 1), normal=(0, 0), weapon2=NORMAL),
    46165: mark(0x997e7c7e, "按 D 换上红缨梨花枪，长枪进入背包",
                selected2=NORMAL, pear=(0, 0), normal=(0, 1), cart="damaged", weapon2=PEAR),
    46359: mark(0xe3c81f0c, "木车已散架，灯仍未入袋", cart="broken", lamp=(0, 0)),
    46593: mark(0xb58732da, "车边仍有大箱，别把得分道具当成灯",
                cart="broken", lamp=(0, 0), score=(2289800, 1927700)),
    46652: mark(0x6e971524, "七星灯已落地", drop=LAMP, drop_xy=(264, 166), lamp=(0, 0)),
    46812: mark(0x93f7959d, "画面只剩 01，孔明在灯右侧，血赵云让位",
                drop=LAMP, lamp=(0, 0), score=(2290300, 1927700)),
    EXIT: mark(0xb9f38cbe, "孔明收下七星灯，拿到目标立即往左冲",
               lamp=(1, 0), normal=(0, 1), drop=None, lives=(2, 2)),
    47070: mark(0x1a75ce62, "进入场景切换，计时回到 99"),
    47178: mark(0x566ef79f, "双人回到街面，血量与命数都保住了",
                hp=(24, 16), lives=(2, 2), lamp=(1, 0), normal=(0, 1)),
    47240: mark(0xb7c4434d, "此次按 D 后，背包里仍是长枪", normal=(0, 1), pear=(0, 0)),
    47437: mark(0x2f01ba4a, "被救的老人回来答谢", militia=(0, 0)),
    47684: mark(0x46be19b8, "老人留下民兵策，地上可见卷轴", drop=MILITIA, militia=(0, 0)),
    47713: mark(0xbfb67d68, "1P 确认灯在包里，2P 换回长枪",
                lamp=(1, 0), selected2=PEAR, normal=(0, 0), pear=(0, 1), weapon2=NORMAL),
    47762: mark(0xdecc1d8f, "2P 再按 D 装回红缨梨花枪，民兵策还在地上",
                normal=(0, 1), pear=(0, 0), selected2=NORMAL, drop=MILITIA, weapon2=PEAR),
    GIFT: mark(0x89c7d847, "2P 拾取民兵策，神龙古水仍有一瓶",
               hp=(24, 16), score=(2290300, 1927700), lamp=(1, 0), normal=(0, 1),
               militia=(0, 1), water=(0, 1), fire=(0, 4), drop=None),
    47830: mark(0x38d30521, "两人打开道具盘，各占七格", slots=(7, 7), panel2="items"),
    47844: mark(0x814344d9, "2P 从长枪切到金珠，避免误按 D 换枪",
                selected1="0x022D", selected2=GOLD, normal=(0, 1)),
    48440: mark(0xe4e5b1bd, "两人准备选 A，孤军深入长坂坡", votes={"A": 0, "B": 0}),
    48487: mark(0x865fb10a, "选项 A 已有两票", votes={"A": 2, "B": 0}),
    48707: mark(0x0f0c6a2a, "场景切换，准备应对桥上的骑兵"),
    48831: mark(0xc66a331c, "两人都在桥上，留意骑兵的冲刺路线", hp=(24, 16), gauge=(0, 0)),
    48941: mark(0x4c5e83cd, "桥头打出 3 HIT", hp=(24, 16)),
    BRIDGE: mark(0x3567afa5, "桥上打出 4 HIT，观察正面推进的风险",
                 hp=(24, 16), gauge=(1, 0), score=(2325300, 1927700)),
    49206: mark(0x7dc3886a, "两人先向上换线再反击，血条都保住了", hp=(24, 16), gauge=(1, 0)),
    49359: mark(0xde8d6171, "2P 投金珠，孔明用落雷术", gauge=(0, 0), score=(2366500, 1927700)),
    49441: mark(0x845aad2d, "2P 跟进，留意桥头还有骑兵", hp=(24, 16), score=(2366500, 1957700)),
    50457: mark(0x6cb4846b, "桥边 2P 有一格气，背包还有一个空位",
                hp=(24, 16), gauge=(0, 1), slots=(6, 7), gold=(4, 2)),
    50624: mark(0x50131bd1, "2P 使出子龙朱雀，背包此时已满",
                gauge=(0, 0), score=(2374000, 2004200), slots=(6, 8)),
    FULL: mark(0x9ebd3f16, "2P 打开道具盘，长枪在包里，当前选中金珠",
               panel2="items", selected2=GOLD, slots=(6, 8), normal=(0, 1), pear=(0, 0), weapon2=PEAR),
    50671: mark(0x43bba8ec, "2P 确认选中长枪，再收盘", panel2="items", selected2=NORMAL, slots=(6, 8)),
    50724: mark(0x0869da15, "长枪落地，红缨梨花枪仍在手里，2P 背包空出一格",
                drop=NORMAL, drop_xy=(303, 152), slots=(6, 7), normal=(0, 0), pear=(0, 0),
                selected2=MILITIA, hp=(24, 16), weapon2=PEAR),
    50760: mark(0x9664784a, "把长枪留在身后，别再按 A 捡起", drop=NORMAL, slots=(6, 7)),
    50852: mark(0xe6d85435, "重新看包，民兵策、神龙古水与火焰弹仍在",
                panel2="items", slots=(6, 7), militia=(0, 1), water=(0, 1), fire=(0, 4), normal=(0, 0), weapon2=PEAR),
    50977: mark(0x255914e1, "两人离开桥头，2P 仍有一格空位", slots=(6, 7), normal=(0, 0), drop=None),
    51144: mark(0x13fd90bf, "两人靠近画面下沿，准备向上换线", hp=(24, 16)),
    51245: mark(0x16151581, "两人已经在右上侧会合", hp=(24, 16)),
    51330: mark(0xfc169bc1, "冲车经过，1P 血条还剩 24 像素", hp=(24, 16)),
    51382: mark(0x490bfb39, "孔明回血 24 像素，2P 血量不变", hp=(48, 16), lives=(2, 2)),
    51421: mark(0x61950416, "两人准备掉头向左", hp=(48, 16)),
    51520: mark(0x43211253, "两人向左回防，孔明准备格挡", hp=(48, 16), score=(2376200, 2004200)),
    51998: mark(0xc62e99b1, "清掉追兵，再等下一波", hp=(48, 16), score=(2376200, 2031300)),
    52122: mark(0x0655cf22, "三名胖兵出现，血赵云还带着神龙古水和四枚火焰弹",
                hp=(48, 16), gauge=(0, 0), slots=(6, 7), score=(2376200, 2031300),
                lamp=(1, 0), water=(0, 1), fire=(0, 4), normal=(0, 0), weapon2=PEAR),
    52255: mark(0x7fa3a15d, "两人上下分开，2P 有一格气",
                hp=(48, 16), gauge=(0, 1), slots=(6, 6), weapon2=PEAR),
    52402: mark(0x0fc7f173, "上一次按左、右+B 后，血赵云的一格气还在",
                gauge=(0, 1), score=(2378400, 2039900)),
    52484: mark(0xc0fdebdc, "2P 向上调整后再出猛龙出闸，这次消耗了一格气",
                gauge=(0, 0), hp=(48, 16), score=(2378400, 2049900), weapon2=PEAR),
    52576: mark(0xe1daec84, "孔明跟进向左出招", score=(2389200, 2054900), hp=(48, 16)),
    52892: mark(0x1feaa27c, "两人来到井边，等对话", score=(2391600, 2060100), hp=(48, 16)),
    53307: mark(0x2b8688fc, "井边剧情，先别急着跳", hp=(48, 16), weapon2=PEAR),
    WELL: mark(0x5f848304, "孔明牵制左侧，血赵云向右准备跳井",
               hp=(48, 16), gauge=(0, 0), score=(2391600, 2060100), lamp=(1, 0), water=(0, 1)),
    KID: mark(0x98df8487, "2P 已下井，1P 看准阿斗，准备按 A",
              seats=(1,), hp=(48,), score=(2391600,), lives=(2,)),
    53805: mark(0xdc6d3282, "1P 拾取阿斗，画面出现 600000，累计分增加 60 万",
                seats=(1,), hp=(48,), score=(2991600,), lives=(2,)),
    53820: mark(0xdb85fc5b, "再核对孔明得分，随后准备进井",
                seats=(1,), score=(2991600,), lamp=(1,), slots=(6,)),
    53923: mark(0xb5a2ee74, "孔明向右跳向井口，继续按右", seats=(1,), hp=(48,), score=(2991600,)),
    53996: mark(0xe6cfadfe, "两人均已离开井口画面，等场景切换"),
    TUNNEL: mark(0x2f5bbd27, "两人在井下右侧会合，右口就在孔明身后",
                 hp=(48, 16), slots=(6, 6), water=(0, 1), weapon2=PEAR, armor=ARMOR,
                 gate="closed", gate_lift=0, chests=("gate",)),
    54201: mark(0xac423c14, "两人往左上让出转身空间", gate="closed"),
    54227: mark(0x87c204cb, "孔明朝右打出水口，此时中间的闸还没抬起",
                hp=(48, 16), gate="closed", gate_lift=0),
    54297: mark(0xbf250470, "2P 已停下，面向左侧出水口", gate="closed"),
    54345: mark(0xc2fbc148, "血赵云击中左口，闸门正在上升",
                gate="partial", gate_lift=64, chests=("gate", "stream_1")),
    54400: mark(0xf8ad13f8, "闸门升起，闸内上箱和下方第一只漂箱同时在场",
                gate="raised", gate_lift=86, chests=("gate", "stream_1")),
    TWO_BOXES: mark(0xf30ca956, "1P 打下方漂箱，2P 处理闸内上箱",
                    gate="raised", chests=("gate", "stream_1"), armor=ARMOR, fan=(0, 0)),
    54498: mark(0x74cca010, "上箱掉出反刃甲，2P 还穿着锁子甲",
                armor=ARMOR, armor_drop=BLADE, armor_xy=(422, 167), chests=("stream_1",)),
    54536: mark(0x17a91f52, "第一只漂箱开出五火神焰扇，右上方的反刃甲也在地上",
                drop=FAN, drop_xy=(269, 198), armor_drop=BLADE, armor_xy=(332, 167), armor=ARMOR),
    54558: mark(0x29e9508e, "两人分站两条线，1P 对准五火神焰扇，2P 对准反刃甲",
                armor_drop=BLADE, drop=FAN, fan=(0, 0), slots=(6, 6)),
    FAN_ARMOR: mark(0xdedd4a86, "孔明背包里有五火神焰扇，血赵云已穿上反刃甲",
                    armor=EQUIPPED, armor_drop=CHAIN, slots=(7, 6), fan=(1, 0),
                    weapon1=SWORD, weapon2=PEAR, water=(0, 1)),
    54616: mark(0xf734f1a0, "两人往左上撤，别把锁子甲捡回来",
                armor=EQUIPPED, armor_drop=CHAIN, chests=("stream_2",)),
    54662: mark(0x34ac737e, "孔明准备向右开第二只漂箱，血赵云移开",
                water=(0, 1), armor=EQUIPPED, armor_drop=CHAIN),
    54705: mark(0x11ba67e5, "第二、第三只漂箱同时在水面，孔明还剩一格空间",
                slots=(7, 6), chests=("stream_2", "stream_3"), water=(0, 1)),
    54803: mark(0x03f01c22, "孔明收下神龙古水，两人各一瓶，1P 背包满八格",
                water=(1, 1), slots=(8, 6), fan=(1, 0), weapon1=SWORD, chests=("stream_3",)),
    BOTH: mark(0x6f9fd2f9, "孔明持五火神焰扇，血赵云持红缨梨花枪、穿反刃甲",
               weapon1=FAN, weapon2=PEAR, sword=(1, 0), water=(1, 1), armor=EQUIPPED, slots=(8, 6)),
    54921: mark(0xad673e7e, "第三只漂箱掉出吴子兵法，1P 已满，留给 2P",
                drop=BOOK, drop_xy=(299, 181), book=(0, 0), armor_drop=CHAIN),
    55004: mark(0xcba3c3d3, "血赵云取到吴子兵法，反刃甲还穿在身上",
                armor=EQUIPPED, weapon1=FAN, weapon2=PEAR, book=(0, 1), slots=(8, 7), water=(1, 1)),
    BOOK_CHECK: mark(0xb4e33d56, "两人开盘，1P 高亮长剑，2P 高亮吴子兵法",
                     selected1=SWORD, selected2=BOOK, panel1="items", panel2="items",
                     weapon1=FAN, weapon2=PEAR, sword=(1, 0), book=(0, 1), armor=EQUIPPED),
    55093: mark(0x1b585d2e, "长剑落地，1P 当前选中神龙古水，避免误按 D",
                drop=SWORD, drop_xy=(99, 162), slots=(7, 7), sword=(0, 0), armor=EQUIPPED,
                selected1=replay.WATER, weapon1=FAN, water=(1, 1), book=(0, 1)),
    55367: mark(0xe33efe79, "出井核对，反刃甲仍在 2P 身上，五火神焰扇、红缨梨花枪和神龙古水都在",
                hp=(48, 16), score=(2991600, 2060100), slots=(7, 7), armor=EQUIPPED,
                weapon1=FAN, weapon2=PEAR, water=(1, 1), lamp=(1, 0), book=(0, 1),
                sword=(0, 0), normal=(0, 0), fire=(0, 4)),
}

CONTROLS = {
    ROOM: Control(
        "short", "过早出手，观察右下木箱是否移位",
        ((12, 40, 40), (4, 40, 512), (3, 40, 0), (4, 16, 0), (4, 160, 0),
         (17, 0, 0), (4, 0, 32), (4, 0, 0), (32, 0, 32)),
        {45682: mark(0xcad08279, "胖兵仍在，右下木箱已移至画面边缘",
                     gauge=(1, 0), gold=(4, 5), chest_x=720, score=(2265900, 1862300))},
    ),
    EXIT: Control(
        "walk", "两人只按住左，未触发冲刺",
        ((233, 16, 16),),
        {47005: mark(0x79b5e4e7, "两人还在屋里，时间仍为 00", lamp=(1, 0), lives=(2, 2)),
         47098: mark(0x4097ce98, "画面显示 TIME IS UP，回到刚拿灯时")},
    ),
    BRIDGE: Control(
        "ramp", "桥头 1P 往右下，2P 一直向右",
        ((126, 40, 32),),
        {49157: mark(0xd230fb59, "两人向前直冲，2P 血条归零", hp=(24, 0))},
    ),
    KID: Control(
        "no_pick", "保持 2P 输入不变，孔明不按 A",
        ((10, 0, 32), (15, 0, 0)),
        {53805: mark(0xf5511eed, "1P 没有拾取阿斗，25 帧后得分未变",
                     seats=(1,), hp=(48,), score=(2391600,), lives=(2,))},
    ),
}

# Both experiments arrive at 54902 with the same closed panel and two bottles.
# The drink branch starts one checkpoint earlier, so a single run can restore
# its ordinary mainline input before the throw branch. Neither branch persists.
STACK_SETUP = (
    (4, 64, 0), (38, 0, 0), (15, 32, 8), (4, 0, 64), (34, 0, 0),
    (9, 0, 40), (4, 0, 0), (4, 0, 64), (36, 0, 0),
    (4, 0, 256), (18, 0, 0), (9, 0, 36), (4, 0, 0), (4, 0, 256), (10, 0, 0),
)
STACK_CHECKS = {
    54762: mark(0x2e0c96b0, "孔明开第二漂箱，2P 已有一瓶神龙古水", drop=replay.WATER, water=(0, 1)),
    54853: mark(0xb432a3bc, "2P 捡第二瓶，两瓶叠成一格", water=(0, 2), slots=(7, 6)),
    54888: mark(0x67d6a03a, "2P 朝右上选神龙古水，核对 ×2", water=(0, 2),
                panel2="items", selected2=replay.WATER),
    54902: mark(0xaa198fb1, "2P 收盘，两瓶仍在，当前零格气", panel2=None,
                selected2=replay.WATER, water=(0, 2), gauge=(0, 0)),
}

WELL_CONTROLS = {
    TUNNEL: Control(
        "drift", "沿旧水路取三件道具，不开中央闸门", (
            (4, 16, 20), (4, 0, 20), (19, 16, 20), (4, 16, 32), (4, 16, 0), (4, 16, 64),
            (10, 16, 0), (4, 16, 64), (10, 16, 0), (4, 16, 64), (16, 16, 0), (35, 16, 4),
            (4, 24, 16), (4, 24, 0), (22, 24, 16), (28, 8, 16), (4, 32, 16), (11, 0, 16),
            (4, 0, 0), (4, 0, 64), (11, 0, 0), (4, 0, 64), (11, 0, 0), (8, 4, 16),
            (4, 4, 64), (4, 4, 0), (4, 32, 0), (15, 0, 0), (12, 0, 32), (4, 64, 32),
            (6, 0, 32), (29, 0, 0), (4, 64, 0), (20, 0, 0), (4, 64, 0), (51, 0, 0),
            (14, 32, 8), (7, 32, 0), (4, 32, 64), (37, 32, 0), (4, 64, 0), (25, 0, 0),
            (6, 4, 32), (4, 4, 64), (5, 4, 0), (38, 0, 0), (4, 0, 64), (40, 0, 0),
            (6, 24, 4), (11, 16, 0), (4, 64, 0), (16, 0, 0), (4, 0, 64), (4, 0, 0),
            (4, 256, 0), (27, 0, 0), (9, 16, 0), (4, 0, 0), (4, 256, 64), (15, 0, 0),
            (1, 0, 64), (3, 512, 64), (1, 512, 0), (39, 0, 0), (4, 64, 32), (5, 0, 32),
            (4, 0, 64), (5, 0, 0), (4, 64, 0), (43, 0, 0), (4, 512, 24), (5, 0, 24),
            (19, 0, 16), (4, 0, 64), (14, 0, 0), (4, 512, 24), (6, 0, 24), (4, 0, 64),
            (38, 0, 0), (4, 256, 256), (16, 0, 0), (10, 16, 20), (3, 0, 0), (4, 256, 256),
            (13, 0, 0), (6, 384, 0), (33, 0, 0), (4, 16, 16), (4, 0, 0), (110, 16, 16),
            (156, 0, 0),
        ),
        {54545: mark(0x05a5fcf7, "第一只漂箱仍掉落五火神焰扇，闸门未开", drop=FAN, fan=(0, 0), gate="closed"),
         54665: mark(0x7a05ba95, "1P 拾取五火神焰扇，手中仍是长剑", weapon1=SWORD, fan=(1, 0)),
         54762: mark(0x06ac04e0, "第二只漂箱掉出神龙古水", drop=replay.WATER, water=(0, 1)),
         54807: mark(0x05ffbdd6, "孔明拿到神龙古水，1P 八格已满", water=(1, 1), slots=(8, 6)),
         54851: mark(0xe9f7b378, "开盘选中五火神焰扇，手中仍是长剑", panel1="items", selected1=FAN, weapon1=SWORD),
         54914: mark(0x0ba58453, "孔明持五火神焰扇，血赵云持红缨梨花枪，仍穿锁子甲",
                     weapon1=FAN, weapon2=PEAR, water=(1, 1), armor=ARMOR, gate="closed"),
         54955: mark(0xa308ff1f, "第三只漂箱掉出吴子兵法", drop=BOOK, book=(0, 0)),
         55025: mark(0x9ef69e14, "孔明暂时换回长剑，五火神焰扇回到包里",
                     weapon1=SWORD, fan=(1, 0), drop=BOOK, book=(0, 0)),
         55077: mark(0xa660b99e, "孔明再按 D 装回五火神焰扇，2P 收下兵书",
                     weapon1=FAN, weapon2=PEAR, sword=(1, 0), book=(0, 1), water=(1, 1)),
         55107: mark(0xccb29de0, "1P 高亮长剑，2P 高亮吴子兵法", selected1=SWORD, selected2=BOOK),
         55166: mark(0x117d72ef, "1P 丢下备用长剑，当心误用神龙古水", drop=SWORD, selected1=replay.WATER, slots=(7, 7)),
         55440: mark(0x1c89db2d, "旧路线出井，盔甲未变，没有取得反刃甲",
                     armor=ARMOR, weapon1=FAN, weapon2=PEAR, water=(1, 1), book=(0, 1))},
    ),
    TWO_BOXES: Control(
        "swap", "比较队友互换掉在地上的盔甲", (
            (20, 32, 32), (1, 32, 64), (3, 64, 64), (1, 64, 0), (19, 0, 0), (19, 16, 40),
            (7, 16, 32), (4, 32, 32), (1, 0, 32), (3, 0, 64), (1, 64, 64), (3, 64, 0),
            (52, 0, 0), (13, 36, 24), (19, 32, 24), (15, 32, 0), (4, 64, 0), (30, 0, 0),
            (26, 24, 36), (12, 24, 32), (3, 0, 32), (4, 0, 64), (24, 0, 0),
        ),
        {54496: mark(0xe5f9ab98, "反刃甲落地，两人暂时还穿着原来的甲",
                     armor=ARMOR, armor_drop=BLADE),
         54555: mark(0xa0c2216e, "2P 穿上反刃甲，锁子甲落地",
                     armor=EQUIPPED, armor_drop=CHAIN),
         54586: mark(0xce593d73, "锁子甲仍可拾取，2P 继续穿着反刃甲",
                     armor=EQUIPPED, armor_drop=CHAIN),
         54667: mark(0x6a1f06c6, "1P 捡起锁子甲，明光铠落地",
                     armor=(CHAIN, BLADE), armor_drop=LIGHT),
         54736: mark(0xf4fa5dfb, "2P 捡起明光铠，反刃甲掉回地上",
                     armor=(CHAIN, LIGHT), armor_drop=BLADE, slots=(6, 6))},
    ),
    54662: Control(
        "drink", "误叠后按 D 喝一瓶", (
            (4, 64, 16), (4, 0, 32), (4, 0, 0), (4, 0, 64), (27, 0, 0),
        ) + STACK_SETUP + ((4, 0, 512), (43, 0, 0)),
        {**STACK_CHECKS, 54949: mark(0xeb6a8583, "2P 喝到五格气，仍有一瓶留给张郃",
                                     water=(0, 1), gauge=(0, 5), selected2=replay.WATER)},
    ),
    54705: Control(
        "stack", "B+C 抛整叠，换人捡回核数",
        STACK_SETUP + ((4, 0, 384), (13, 0, 0), (48, 32, 0), (8, 40, 0),
                       (6, 0, 0), (4, 64, 0), (40, 0, 0)),
        {**STACK_CHECKS,
         54919: mark(0x238a26ba, "2P 只按一次 B+C，神龙古水全离包", drop=replay.WATER,
                     water=(0, 0), slots=(7, 5)),
         55025: mark(0xb98f752e, "孔明只捡一次，收到两瓶，不能靠交接拆分",
                     water=(2, 0), slots=(8, 5), armor=EQUIPPED)},
    ),
}


def _controls(compare, compare_well):
    groups = {None: (), "both": ("drift", "swap"), "water": ("drink", "stack"),
              "all": ("drift", "swap", "drink", "stack"), "drift": ("drift",), "swap": ("swap",)}
    if compare_well not in groups or (compare_well and not compare):
        raise ValueError("井下对照可选 drift、swap、both、water 或 all，不能同时关闭对照")
    active = dict(CONTROLS) if compare else {}
    for frame, control in WELL_CONTROLS.items():
        if control.name in groups[compare_well]:
            active[frame] = control
    return active


CUES = (
    (41036, "掩护百姓"), (42317, "挡住追兵"), (44297, "对付骑兵"),
    (45194, "回草垛找入口"), (ROOM, "落雷术保箱"), (45778, "开箱拾枪"),
    (46043, "换上红缨梨花枪"), (46359, "拆车开大箱"), (46812, "拾取七星灯"),
    (EXIT, "冲刺对照"), (47437, "老人答谢"), (47684, "两次换枪"), (GIFT, "取民兵策"),
    (48440, "双人选 A"), (BRIDGE, "桥头换线"), (50457, "掩护队友"),
    (FULL, "丢长枪腾一格"), (50852, "确认道具"), (51144, "冲车与回血"), (52122, "再遇胖兵"),
    (52402, "再出猛龙出闸"), (52892, "井边剧情"), (WELL, "井边分工"),
    (KID, "拾阿斗对照"), (53820, "核对得分"),
    (TUNNEL, "井下右口"), (54297, "停步打左口"), (54345, "抬闸"),
    (TWO_BOXES, "上下分打两箱"), (54536, "两件同时落地"), (FAN_ARMOR, "取甲与五火神焰扇"),
    (54705, "分神龙古水"), (BOTH, "换五火神焰扇"), (54921, "取吴子兵法"),
    (BOOK_CHECK, "丢掉长剑"), (55367, "出井核验"),
)

# End frames are inclusive. The input following a mark starts on the next frame.
LABELS = (
    (41209, "第三章 · 跟着百姓向右，截住追兵"),
    (42317, "清路，留两人的气保护老人"),
    (42419, "两人到右下方挡住追兵"),
    (42463, "2P 先清兵，左 4 帧接右+B 4 帧"),
    (42507, "1P 等前一招发动，再左 4 帧接右+B 4 帧"),
    (42659, "让老人从左侧离开"),
    (44297, "骑兵来回冲，孔明重新攒一格气"),
    (45194, "找到草垛与屋门，向上靠近街边"),
    (45276, "面对左侧骑兵，孔明出招，血赵云投金珠"),
    (45360, "1P 向左上回撤，接着按上"),
    (45553, "两人都按上，2P 再向左上修正后按上"),
    (ROOM, "等画面切入密室，留意右下角胖兵"),
    (45629, "两人同时往右下走 31 帧"),
    (45644, "1P 左接右+B，2P 继续右下再按 D 投金珠"),
    (45778, "等落雷术清兵，2P 向右走到木箱旁"),
    (45825, "2P 向下对准右下木箱，用 A 攻击"),
    (45937, "2P 调整位置按 A，确认红缨梨花枪入袋"),
    (46093, "向右找到木车，2P 按 C 开道具盘"),
    (46123, "2P 按下选择红缨梨花枪"),
    (46165, "2P 按 C 收盘，按 D 换枪"),
    (46359, "两人夹击木车，移到箱子所在的站线"),
    (46593, "打散木车后继续开箱，留意时间"),
    (46652, "1P 与 2P 从两边开箱"),
    (46812, "找到轮子旁的七星灯，孔明从右侧靠近"),
    (EXIT, "1P 左 17 帧、上 7 帧、A 4 帧，2P 往右让位"),
    (47070, "拿到就走 · 两人左 4 帧、松 4 帧，再按住左冲刺"),
    (47178, "回到街上，核对两人是否都还在"),
    (47437, "等待老人答谢，按键后看背包确认换枪"),
    (47684, "老人留下地上的卷轴"),
    (47713, "1P 打开道具盘，2P 按 D 换回长枪"),
    (47762, "2P 再按 D，红缨梨花枪重新上手"),
    (GIFT, "2P 走到卷轴上按 A 取民兵策"),
    (47844, "道具盘里换好下一件消耗品，避免误换武器"),
    (48440, "两人一起向右冲，等路线选择"),
    (48487, "1P 按 A 5 帧，松 8 帧，2P 再按 A 5 帧"),
    (48831, "选择深入长坂坡，过桥时留意骑兵"),
    (BRIDGE, "对准骑兵反击，先别急着推进"),
    (49126, "两人一起往上走 95 帧，躲开正面路线"),
    (49206, "2P 下接上+A，1P 转身向左反击"),
    (49441, "2P 按 D 投金珠，孔明用落雷术，2P 接 A"),
    (50457, "继续清桥头的追兵，保住血赵云的一格气"),
    (50624, "1P 左+C 格挡后出招，2P 下接上+B"),
    (FULL, "2P 确认手中是红缨梨花枪，再按 C 看背包"),
    (50671, "本局 2P 按左下 12 帧选长枪，先认名称"),
    (50701, "2P 按 C 收盘，等 18 帧，再向左转身"),
    (50724, "2P 同按 B+C 4 帧，将长枪丢在身后"),
    (50852, "1P 往右走，2P 再开道具盘检查空格"),
    (51144, "2P 继续向右，两人到画面下沿会合"),
    (51277, "两人一起往上避开冲车路线"),
    (51382, "两人同时反击，留意 1P 血条变化"),
    (51520, "转身向左，2P 先出招，1P 跟进"),
    (51625, "孔明左+C 掩护，血赵云向左按 D"),
    (51998, "两人交错普攻，留出对方出手的空间"),
    (52122, "停手观察新出现的胖兵"),
    (52255, "1P 往上，2P 往下，错开站线再用道具"),
    (52402, "1P 朝右格挡，2P 按左、右+B 后看气格"),
    (52484, "1P 朝左格挡，2P 上 36 帧再左 4 帧、右+B 4 帧"),
    (52892, "孔明向左跟进，清兵后两人向右到井边"),
    (WELL, "井边剧情，等到能操作再分工"),
    (53737, "2P 一直向右，1P 向左出招、格挡，再折返"),
    (53742, "2P 右+B 5 帧跳井，1P 留在上面"),
    (KID, "2P 继续向右，孔明靠近阿斗，找下箭头"),
    (53784, "1P 按 A 4 帧拾取阿斗"),
    (53820, "观察 1P 累计分增加 60 万"),
    (53996, "1P 向上对准井口，再往右走、右+B 跳、继续按右"),
    (TUNNEL, "等水路画面出现，孔明靠右，血赵云准备向左"),
    (54201, "两人同时往左上走 17 帧，给孔明留出转身空间"),
    (54227, "1P 右 4 帧、松 4 帧、A 4 帧打右口"),
    (54287, "向左冲，2P 左 4 帧、松 4 帧、左 52 帧"),
    (54297, "2P 先停，1P 继续往左 10 帧"),
    (54307, "2P 再停 6 帧后按 A 打左口，1P 回身向右"),
    (54345, "看中间闸门是否开始抬起"),
    (54400, "孔明向下找第一只漂箱，血赵云向右靠近闸内上箱"),
    (TWO_BOXES, "上下错开，1P 打下方漂箱，2P 打闸内上箱"),
    (54498, "2P 向右 20 帧、A 4 帧，注意反刃甲落点"),
    (54536, "1P 再按 A 打开漂箱，2P 往右下接近反刃甲"),
    (54558, "1P 向右下 22 帧追五火神焰扇，2P 在上方等"),
    (FAN_ARMOR, "1P 向右上、2P 向右，停下后分别按 A"),
    (54616, "一起向左上撤，地上的锁子甲不要再捡"),
    (54705, "孔明在第二只漂箱左侧等，给血赵云留出空间"),
    (54803, "孔明开箱后向右追神龙古水，2P 向左让开"),
    (BOTH, "1P 按 C 开盘、左选五火神焰扇、按 C 收盘、按 D 换上"),
    (54921, "2P 向右走，按 A 开第三只漂箱"),
    (55004, "1P 往左上让位，2P 向右追书并按 A 拾取"),
    (BOOK_CHECK, "双人开盘，1P 高亮长剑，2P 查看吴子兵法"),
    (55093, "收盘，1P 按 B+C 6 帧丢长剑，别误按 D"),
    (55217, "两人一起左 4 帧、松 4 帧、左 116 帧，冲出水路"),
    (55367, "等待切换，核对 2P 反刃甲与两瓶神龙古水"),
)


END = max(CHECKS)
LANDMARKS = set(CHECKS).union(*(control.checks for control in _controls(True, "all").values()))
ITEMS = {"pear": PEAR, "normal": NORMAL, "lamp": LAMP, "militia": MILITIA,
         "sword": SWORD, "fan": FAN, "book": BOOK,
         "water": replay.WATER, "fire": replay.FIRE, "gold": GOLD}


def read_inputs(path=LOG):
    """Read just the frames after the river lesson, rejecting malformed schedules."""
    rows = replay.read_inputs(path, frames=END - START)
    available = _controls(True, "all")
    if not set(available) <= CHECKS.keys() or LABELS[-1][0] != END:
        raise ValueError("教学分段与检查点不一致")
    for start, control in available.items():
        duration = 0
        for n, a, b in control.rows:
            keymask(a)
            keymask(b)
            if type(n) is not int or not 1 <= n <= 36000:
                raise ValueError("对照按键时长无效")
            duration += n
        if min(control.checks) <= start or max(control.checks) != start + duration:
            raise ValueError("对照按键时长与检查点不一致")
    return rows


def _summary(state, seats=(1, 2)):
    # After one character jumps, never treat the off-screen player's HP as zero.
    players = [state["players"].get(i) for i in seats]
    if not all(players):
        raise RuntimeError("无法确认画面上的指定玩家")
    bags = [{item["id"]: item["count"] for item in p["item_candidates"]} for p in players]
    info = {key: tuple(p.get(attr) for p in players)
            for key, attr in (("score", "score"), ("hp", "hp_pixels"),
                              ("gauge", "gauge_full"), ("lives", "lives_with_current"))}
    for key, code in ITEMS.items():
        info[key] = tuple(bag.get(code, 0) for bag in bags)
    info["slots"] = tuple(len(p["item_candidates"]) for p in players)
    info["votes"] = state.get("choice_marks")
    if all("equipment_candidates" in p for p in players):
        info["armor"] = tuple(next((it["id"] for it in p["equipment_candidates"]
                                    if it["slot"] == 1), None) for p in players)
    for seat, player in zip(seats, players):
        info[f"selected{seat}"] = player.get("hud_item_id")
        info[f"panel{seat}"] = player.get("open_panel")
        if "weapon_id_hint" in player:
            info[f"weapon{seat}"] = player["weapon_id_hint"]
    drop = next((item for item in state["drops"] if item["item_id"] in
                 (PEAR, LAMP, MILITIA, NORMAL, SWORD, FAN, BOOK, replay.WATER)), {})
    info["drop"] = drop.get("item_id")
    info["drop_xy"] = (drop.get("center_x"), drop.get("lane_y"))
    armor_drop = next((it for it in state["drops"] if it["item_id"] in ARMOR_NAMES), {})
    info["armor_drop"] = armor_drop.get("item_id")
    info["armor_xy"] = (armor_drop.get("center_x"), armor_drop.get("lane_y"))
    if "well" in state:
        gate = (state["well"] or {}).get("gate") or {}
        info["gate"] = gate.get("stage")
        info["gate_lift"] = gate.get("raised_pixels")
        info["chests"] = tuple(sorted(box["source"] for box in state.get("chests", [])
                                      if box.get("source")))
    if "refuge_cart" in state:
        info["cart"] = (state["refuge_cart"] or {}).get("stage")
        info["chest_x"] = max((box["world_x"] for box in state["chests"]
                               if box.get("style") == "wood"), default=None)
    return info


def _observe(g, branch, expected):
    actual = crc32(g.screen())
    if actual != expected.crc:
        raise RuntimeError(f"第 {g.frame} 帧画面不同步，实际 {actual:08x}，参考 {expected.crc:08x}")
    note = expected.text if branch == "main" else "对照 · " + expected.text
    record = {"frame": g.frame, "branch": branch, "lesson": note, "picture_crc32": f"{actual:08x}"}
    if replay.read_ram is None or not expected.fields:
        return record
    try:
        info = _summary(replay.read_ram(g.ram()), expected.seats)
    except RuntimeError as exc:
        raise RuntimeError(f"第 {g.frame} 帧{exc}") from exc
    for field, reference in expected.fields.items():
        if field in ("cart", "chest_x", "weapon1", "weapon2", "armor") and field not in info:
            continue  # Earlier decoders do not identify these objects.
        if field not in info:
            raise RuntimeError(f"第 {g.frame} 帧缺少 {field}，请使用配套版本的 kov2_state.py")
        if info[field] != reference:
            raise RuntimeError(f"第 {g.frame} 帧 {field} 不符，实际 {info[field]}，参考 {reference}")
        record[field] = info[field]
    record.update(seats=expected.seats, score=info["score"], hp_pixels=info["hp"], gauge_full=info["gauge"])
    return record


def _play_tail(g, rows, preview, every, controls, checkpoint):
    if type(every) is not int or every not in (1, 4):
        raise ValueError("每次预览只能间隔 1 帧或 4 帧")
    if (g.region != 0 or g.fps != 60 or g.frame != START
            or crc32(g.screen()) != replay.RIVER_CHECKS[START][0]):
        raise ValueError(f"需要从大陆 204 双打白河主线第 {START} 帧的原现场续播")
    results = []

    def run(sequence, checks, branch="main", label=None):
        points = iter(sorted(checks))
        point = next(points, None)
        for n, p1, p2 in sequence:
            until = g.frame + n
            while g.frame < until:
                stop = min(point, until) if point is not None else until
                if preview is not None:
                    stop = min(stop, g.frame + every - g.frame % every)
                g.step(stop - g.frame, p1, p2)
                frame = g.frame
                if frame == point:
                    record = _observe(g, branch, checks[frame])
                    results.append(record)
                    if branch != "main":
                        label = record["lesson"]
                    if checkpoint is not None:
                        checkpoint(g, record.copy())
                    point = next(points, None)
                if preview is not None and (frame % every == 0 or frame in checks):
                    cue = label or next(text for end, text in LABELS if frame <= end)
                    preview(g, p1, p2, cue)
                if branch == "main" and frame in controls:
                    control = controls[frame]
                    g.save(29)
                    try:
                        run(control.rows, control.checks, control.name, "对照 · " + control.title)
                    finally:
                        g.load(29)
                    if g.frame != frame or crc32(g.screen()) != checks[frame].crc:
                        raise RuntimeError(f"未能恢复第 {frame} 帧的对照起点")
        if point is not None or g.frame != max(checks):
            raise RuntimeError("回放未到达预定终点")

    run(rows, CHECKS)
    return results


def resume(g, *, preview=None, every=1, compare=True, compare_well=None, checkpoint=None):
    """Continue an exact river endpoint in the existing PGM process. Comparisons use slot 29."""
    return _play_tail(g, read_inputs(), preview, every, _controls(compare, compare_well), checkpoint)


def play(g, *, preview=None, every=1, compare=True, compare_well=None, checkpoint=None):
    """Start cold and follow the river main route. Return this chapter's records only."""
    controls = _controls(compare, compare_well)
    rows = read_inputs()
    replay.replay(g, river=True, compare=False, every=every, preview=preview)
    return _play_tail(g, rows, preview, every, controls, checkpoint)


class LongbanViewer(spectate.Spectator):
    """Use local captions and names without altering the shared spectator module."""

    def preview(self, g, p1mask, p2mask, label):
        if g.frame in LANDMARKS:
            self._force = True
        super().preview(g, p1mask, p2mask, label)

    def _refresh(self, masks, label, state):
        super()._refresh(masks, label, state)
        if self.frame <= START:
            return
        if replay.read_ram is None:
            self._put("chapter", "第 3 章")
        for seat, p in state.get("players", {}).items():
            if seat not in (1, 2):
                continue
            bag = spectate._bag(p)
            for code, name in NAMES.items():
                bag = bag.replace(code[2:] + "×", name + "×")
            weapon = p.get("weapon_id_hint")
            held = f"手持{NAMES[weapon]}   " if weapon in (PEAR, NORMAL, SWORD, FAN) else ""
            gear = next((it["id"] for it in p.get("equipment_candidates", []) if it["slot"] == 1), None)
            wearing = ARMOR_NAMES[gear] + "   " if gear in ARMOR_NAMES else ""
            self._put(f"bag{seat}", held + wearing + "背包    " + bag, self._card_width - 24)
        self._caption_line()


def _args(argv):
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("roms", type=Path, help="自己已有的游戏和 BIOS 压缩包所在目录")
    p.add_argument("--exe", type=Path, help="本地构建的 kov2pgm.exe，也可用 KOV2_PGM_EXE")
    p.add_argument("--watch", action="store_true", help="打开中文观战窗口")
    p.add_argument("--start-at", type=int, default=START, metavar="F", help="快进到主线帧，默认第三章过场")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--main-only", action="store_true", help="不放对照，不用存档槽")
    group.add_argument("--compare-well", nargs="?", const="both", choices=("drift", "swap", "both", "water", "all"),
                       help="drift 不开闸，swap 换甲，both 两者都放，water 神龙古水整叠和喝一瓶，all 全部")
    p.add_argument("--paused", action="store_true", help="定位后暂停")
    p.add_argument("--speed", default="1", choices=("0.25", "0.5", "1", "2", "4", "8", "max"))
    p.add_argument("--every", type=int, default=1, choices=(1, 4), help="每 1 或 4 帧预览")
    args = p.parse_args(argv)
    if not 0 <= args.start_at <= END:
        p.error(f"--start-at 需要 0 到 {END} 之间的主线帧号")
    if not args.watch and (args.paused or args.speed != "1" or args.every != 1):
        p.error("--paused、--speed 和 --every 用于 --watch 窗口")
    args.speed = None if args.speed == "max" else float(args.speed)
    return args


def run(args):
    def show(g, result):
        if g.frame < args.start_at:
            return
        text = f"F{g.frame} · {result['lesson']} · 画面已匹配"
        if "hp_pixels" in result:
            for seat, hp, score in zip(result["seats"], result["hp_pixels"], result["score"]):
                text += f" · {seat}P 血条 {hp} 累计分 {score}"
        print(text, flush=True)

    view = None
    if args.watch:
        lesson = spectate.Lesson("长坂坡双打", END, ((1, "开机"), (START, "第三章")) + CUES)
        view = LongbanViewer(title=lesson.title, mode="回放", lesson=lesson, speed=args.speed,
                             paused=args.paused, start_at=args.start_at)
    else:
        print("从大陆 204 开机，沿白河路线复现第三章。", flush=True)
        if replay.read_ram is None:
            print("没有 kov2_state.py，本次仅核对关键画面。", flush=True)
    try:
        while True:
            try:
                with PGM(args.roms, region=0, exe=args.exe) as game:
                    records = play(game, compare=not args.main_only, compare_well=args.compare_well,
                                   every=args.every,
                                   preview=view.preview if view else None,
                                   checkpoint=None if view else show)
                if view:
                    view.finish()
                else:
                    print(f"第三章 {len(records)} 个检查点均通过，主线结束于 F{END}。")
                break
            except spectate._Restart:
                continue
    except spectate.SpectatorClosed:
        pass
    finally:
        if view:
            view.close()


def main(argv=None):
    try:
        run(_args(argv))
    except (OSError, RuntimeError, ValueError, BadZipFile, spectate.TclError) as err:
        raise SystemExit(f"回放已停止，原因是 {err}") from err


if __name__ == "__main__":
    main()
