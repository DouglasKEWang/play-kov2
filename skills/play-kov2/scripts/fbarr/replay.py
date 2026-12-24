"""大陆 M204 双打回放，演示格挡、劝降、合击、流马、水淹白河和猛龙出闸接雷。"""
import argparse
import json
from pathlib import Path
from zlib import crc32

if __package__:
    from .duo import LEGACY_CHECKS as CHECKS
    from .pgm import PGM, keymask
else:
    from duo import LEGACY_CHECKS as CHECKS
    from pgm import PGM, keymask

try:
    if __package__:
        from .kov2_state import read_ram
    else:
        from kov2_state import read_ram
except ModuleNotFoundError as error:
    if error.name.rsplit(".", 1)[-1] != "kov2_state":
        raise
    read_ram = None

LOG = Path(__file__).with_name("guardH2O.json")
FORK, HIT, DASH, DEFENSE, FINISH = 10559, 10600, 10638, 10705, 10761
# Screen signatures belong to this one recorded run, including the PGM boot sequence.
SIGNATURES = {FORK: 0xaa13758a, HIT: 0x92d42836, DASH: 0x6b8508c7,
              DEFENSE: 0x5d9363f3, FINISH: 0x16afd610}
NEUTRAL_SIGNATURE = 0x38ca1e69
FIRE, WATER = "0x022B", "0x021B"
CHAPTER_LOG = LOG.with_name("chapterTwo.json")
ROOM_LOG = LOG.with_name("room.json")
LIGHTNING_LOG = LOG.with_name("lightning.json")
COMBO_LOG = LOG.with_name("firstTeam.json")
CHAPTER_TWO, COMBO_END = 18651, 22000
COMBO_FORK, COMBO_HIT = 21810, 21849
TEAM_START, ROOM_END, LIGHTNING_END = 21507, 26423, 26049
RECRUIT, HORSE = "0x0230", "0x0220"
CHAPTER_CHECKS = {
    12487: (0x8ae77792, "双人都已选中火焰弹"),
    12620: (0xc416bb39, "两人同时投弹，前两处引燃"),
    12814: (0x6bd8fd9a, "2P 再投一枚，点燃第三处"),
    13504: (0x9f61e176, "2P 已转向左，最后一枚仍在手里"),
    13568: (0x1ffa80dd, "第四处爆炸，四枚火焰弹用完"),
    14033: (0x7b9c1304, "孔明确认夏侯惇中计"),
    14179: (0x1337c715, "出现决定夏侯惇命运的选项"),
    14231: (0x7b0a1908, "1P 投 B，劝降得到一票"),
    14389: (0x5462b8cd, "2P 也投 B，两票劝降"),
    14473: (0x4916615b, "孔明开口劝降，准备再战"),
    15494: (0x3d496860, "再战画面出现 6 HIT"),
    16254: (0x23bc67d3, "夏侯惇血条归零"),
    16553: (0x4c2d2f76, "夏侯惇答应投降"),
    16941: (0xb8cbc563, "1P 收下夏侯惇，2P 保留神龙古水并补到一枚火焰弹"),
    17129: (0x3d84d4ed, "两人分别补血"),
    18189: (0xa197ae65, "首关奖励 628000 和 190000"),
    CHAPTER_TWO: (0x9d6d30ee, "进入第二章过场"),
}
COMBO_CHECKS = {
    21507: (0xacf74dab, "两人各有一整格气"),
    21749: (0x7bb80d4e, "八阵图已使敌人浮空"),
    COMBO_FORK: (0x82a38b3f, "血赵云已拉开距离并转身朝左"),
    COMBO_HIT: (0x7d33f982, "血赵云 28B 命中，2P 比松手多得 3000 分"),
    21863: (0xe3ad2656, "蓝色浮空特效"),
    COMBO_END: (0xa4aab698, "两人都没有完整气格，2P 仍有部分进度"),
}
COMBO_NEUTRAL = 0xd6f18a37
ROOM_CHECKS = {
    25720: (0x10101466, "双人配合清场，准备分站两侧"),
    25902: (0xc061f259, "左二右一，龙嘴已开"),
    26156: (0x2533df4c, "中间出现新木箱"),
    26374: (0x3c437fd9, "孔明开箱，流马在地上"),
    ROOM_END: (0xcb965ef2, "孔明已拾取流马"),
}
LIGHTNING_CHECKS = {
    25108: (0xe92d1383, "孔明有两整格气，密室有四名敌兵"),
    25209: (0x0fde34a8, "落雷术击中，孔明还剩一整格气"),
    25376: (0x97fd87cf, "清场完成，龙头和原有宝箱仍在"),
    25614: (0x3b90b7e2, "左二右一，龙嘴已开"),
    25838: (0x4e7d9793, "中间出现新木箱"),
    25991: (0x746453b3, "孔明开箱，流马在地上"),
    LIGHTNING_END: (0xb40130b5, "孔明已拾取流马"),
}
LABELS = (
    (1856, "冷启动与投币"),
    (1916, "1P 按住 B+D 调出十八将"),
    (2330, "N 模式双人选将"),
    (2438, "普通马超处按六次 B+C+D"),
    (2558, "1P 普通孔明 · 2P 血赵云"),
    (4479, "进入火烧博望"),
    (FORK, "第一章 · 配合清兵与分持火焰弹"),
    (HIT, "2P 向左+C 19 帧，松开 22 帧"),
    (DASH, "2P 向左冲撞夏侯惇"),
    (DEFENSE, "2P 回防 · 1P 错开站位"),
    (FINISH, "2P 上前拾取神龙古水"),
    (12487, "压低首领血条，双人切换火焰弹"),
    (12620, "上下错位，双人同时按 D"),
    (12814, "2P 再投一枚，保留最后一枚"),
    (13504, "调整站位，等夏侯惇靠近最后一处"),
    (13568, "2P 朝左投弹，1P 防守"),
    (14179, "火计成功，等候劝降选项"),
    (14473, "1P 和 2P 各投一票 B"),
    (16254, "再战夏侯惇，打空血条"),
    (16553, "等候夏侯惇投降"),
    (16941, "1P 收夏侯惇，2P 补充火焰弹"),
    (17129, "两人分吃饭团"),
    (18189, "首关结算"),
    (CHAPTER_TWO, "进入第二章"),
    (21507, "第二章 · 清兵并分别攒气"),
    (21749, "孔明先出八阵图 · 上 4 帧，接下+B 4 帧"),
    (COMBO_FORK, "2P 先右移，再转身向左"),
    (COMBO_HIT, "血赵云接子龙朱雀 · 下 3 帧，接上+B 4 帧"),
    (21863, "观察蓝色浮空特效"),
    (COMBO_END, "核对双方整格气和 2P 得分"),
)


ROOM_LABELS = (
    (25019, "上屋顶，留兵跳洞"),
    (25720, "配合清理密室小兵"),
    (25932, "1P 左二、2P 右一，等龙嘴开启"),
    (26156, "2P 右三、1P 左二、2P 右一"),
    (26208, "看中间新木箱，别跟着箭头出门"),
    (26374, "孔明对准木箱开箱"),
    (ROOM_END, "1P 孔明拾取流马"),
)
LIGHTNING_LABELS = (
    (TEAM_START, "第二章 · 两人各攒到一整格气"),
    (25108, "保留孔明气格，上屋顶跳洞"),
    (25209, "孔明走位，向左后接右+B 落雷术"),
    (25376, "等待落雷术结束，确认密室清场"),
    (25614, "1P 左二、2P 右一，等龙嘴开启"),
    (25838, "2P 右三、1P 左二、2P 右一"),
    (25991, "孔明靠近中间新木箱开箱"),
    (LIGHTNING_END, "1P 孔明拾取流马"),
)


RIVER_LOG = LOG.with_name("river.json")
DAM_CONTROL_LOG = LOG.with_name("damOnlyA.json")
RIVER_END, DAM_FORK, DAM_HIT = 40581, 33878, 34078
DAM_BASIC = 0x546c4ce6
SMOKE, HERB, SEAL = "0x022C", "0x021E", "0x023A"
RIVER_CHECKS = {
    26808: (0x6eec5b5a, "1P 收好薤叶芸香，流马还在背包里"),
    26895: (0x19a08b2b, "1P 打开道具盘，准备切换流马"),
    26994: (0xd7fee9e5, "孔明已用流马，补给车出现"),
    27116: (0x6c92c58c, "补给尚在进行，2P 火焰弹已有四枚"),
    27315: (0x68df4da2, "流马离场，双方血条各增加 15 像素"),
    28735: (0x36178048, "岔路出现，上方 A 是水淹白河"),
    28797: (0xdac1663f, "两人各投一票 A"),
    29131: (0x63e93ab0, "两人进入白河"),
    31851: (0xec172aa0, "两人各有一整格气"),
    31951: (0xaa1dc0a3, "孔明先用落雷术"),
    32218: (0xb1539d42, "血赵云再用子龙朱雀"),
    DAM_FORK: (0x0022c530, "曹仁战起点，两人都没有整格气"),
    34021: (0x42c035cd, "水闸已受击，曹仁的两条血仍满"),
    DAM_HIT: (0x2fdc2f0c, "水闸爆开，曹仁血条开始下降"),
    34140: (0x927f008a, "洪水冲击，曹仁血条降至 627"),
    34436: (0xb6d44e0f, "水退，曹仁剩 528，双人血条保持 60 和 26"),
    36544: (0x8be39e37, "血赵云仅剩 5 像素血条"),
    38353: (0x011813bf, "曹仁剩 13，准备收尾"),
    38524: (0xe2a8a77a, "血赵云大鹏展翅挑起曹仁，首领血条已归零"),
    38688: (0xbae4250d, "曹仁退场，战利品落地"),
    38833: (0x437e1c0d, "2P 取得将军印"),
    38864: (0x7ef3db56, "查看防具，右侧孔明明光铠，左侧血赵云锁子甲"),
    39046: (0x6649eb38, "收完战利品，2P 仍有神龙古水和四枚火焰弹"),
    40156: (0x656829d9, "第二章奖励 1277600 和 1068800"),
    RIVER_END: (0x401621c9, "进入第三章过场"),
}
RIVER_LABELS = (
    (26808, "出密室，1P 回身拾取薤叶芸香"),
    (26895, "两人靠拢，孔明按 C 打开道具盘"),
    (26994, "选流马，收起道具盘后按 D"),
    (27315, "等流马补给结束，检查两人血条和库存"),
    (28735, "穿过新野，等候岔路投票"),
    (28797, "选择水淹白河 · 1P、2P 先后按 A"),
    (31851, "沿白河清兵，两人分别攒气"),
    (31951, "孔明 46B 落雷术，血赵云防守"),
    (32218, "血赵云 28B 子龙朱雀，孔明防守"),
    (DAM_FORK, "进入曹仁战，核对烟雾弹与双方状态"),
    (33974, "孔明先按 D 丢烟雾弹，血赵云从下方绕行"),
    (DAM_HIT, "破闸 · 1P 下、右下、右+A，2P 下、上+A"),
    (34436, "等洪水退去，比较曹仁与我方血条"),
    (36544, "防止被包围，轮流出手"),
    (38353, "2P 血量很低，等曹仁进入攻击线"),
    (38410, "血赵云先接近曹仁，留意站线"),
    (38418, "大鹏展翅 · 2P 下 4 帧，再上+A 4 帧"),
    (38435, "曹仁的最后 13 像素血条归零"),
    (38524, "曹仁已被击败，后续 236A 不影响击杀"),
    (38833, "分头拾取战利品，2P 补血并取将军印（曹仁）"),
    (38864, "同时按开始键，查看两人防具"),
    (39046, "收齐物品，核对神龙古水与火焰弹"),
    (40156, "一起向右撤出，查看第二章结算"),
    (RIVER_END, "进入第三章"),
)

# Append verified logs in chronological order. A later endpoint includes every earlier log.
ROOM_PATH = {
    "room": (ROOM_LOG, ROOM_END, ROOM_CHECKS, ROOM_LABELS, {}),
    "river": (RIVER_LOG, RIVER_END, RIVER_CHECKS, RIVER_LABELS, {DAM_FORK: DAM_HIT}),
}


RELAY_LOG = LOG.with_name("relay.json")
RELAY_START, RELAY_FORK, RELAY_CUE, RELAY_HIT, RELAY_END = 31851, 34830, 35058, 35160, 35226
CHASE_END, SPEED_END = 35332, 35450
# CRC, lesson, boss bar, P1 and P2 scores, and all visible HIT labels in ascending order.
# HIT labels can refer to different enemies. Never add the numbers together.
RELAY_POINTS = {
    "main": {
        33923: (0x9489e8ec, "沿河清兵后，两人仍各有一格气", None, 864700, 366200, [3, 4]),
        34659: (0x1c2f12fd, "曹仁登场，两条血共 704 像素", 704, 864700, 366200, []),
        RELAY_FORK: (0xe5a474a2, "三人同线，曹仁在左，血赵云居中，孔明在右", 704, 864700, 366200, []),
        34878: (0x206745f6, "1P 格挡后松手，两人血条仍为 54 和 28", 683, 864700, 366200, [3]),
        35042: (0xe67c1ea1, "猛龙出闸已出 17 HIT，孔明继续等", 596, 864700, 831400, [17]),
        RELAY_CUE: (0x751fb9cd, "18 HIT，孔明从下一帧开始输入落雷术", 592, 864700, 1009000, [18]),
        35088: (0xf91c6e6a, "落雷术已出，两人整格气都用完", 584, 947500, 1230600, [20, 21]),
        35120: (0x376a3648, "画面同时出现 22 和 23 HIT", 552, 1042600, 1387400, [22, 23]),
        RELAY_HIT: (0x57230319, "画面上方显示 23 HIT，曹仁血条仍在下降", 512, 1042600, 1387400, [23]),
        RELAY_END: (0xb062b529, "接力结束，曹仁剩 502，两人仍有 54 和 28", 502, 1042600, 1387400, []),
    },
    "solo": {
        35134: (0x37be5fea, "对照 · 单放猛龙出闸，画面显示 21 HIT", 578, 864700, 1270600, [21]),
        RELAY_END: (0xbf78fb86, "对照 · 孔明不挡不接，曹仁剩 571", 571, 864700, 1270600, []),
    },
    "early": {
        RELAY_CUE: (0x963dc0f5, "对照 · 提前出招，孔明已用掉一格气", 563, 935600, 762600, [16, 17]),
        RELAY_END: (0x19e636d7, "对照 · 抢早接雷，曹仁剩 561", 561, 935600, 762600, []),
    },
    "team": {
        RELAY_CUE: (0xee373fb9, "对照 · 未格挡，18 HIT 时孔明已掉血", 592, 864700, 920200, [18]),
        RELAY_HIT: (0xfd168672, "对照 · 未格挡也能接出 23 HIT", 512, 1038600, 1310600, [23]),
        RELAY_END: (0xaed44638, "对照 · 只接雷不挡，曹仁剩 498", 498, 1038600, 1310600, []),
    },
    "walk": {
        35094: (0xecc261fc, "对照 · 孔明向左走到落点，准备等候", 584, 864700, 1347400, [20]),
        35158: (0x9199e8c8, "对照 · 21 HIT，站在落点不出手", 580, 864700, 1476200, [21]),
        RELAY_END: (0x784d9627, "对照 · 只走位，曹仁剩 580", 580, 864700, 1476200, []),
    },
    "land": {
        35158: (0x9199e8c8, "对照 · 与只走位同一画面，从下一帧按 A", 580, 864700, 1476200, [21]),
        35172: (0x4d759f83, "对照 · 落点单按 A，画面显示 22 HIT", 578, 1128700, 1476200, [22]),
        RELAY_END: (0x8b720c1b, "对照 · 孔明仍有一格气，曹仁剩 578", 578, 1128700, 1476200, []),
    },
    "chase": {
        35198: (0xbb3bf3fc, "对照 · 单按 A 后等 36 帧，看到 22 HIT", 578, 1128700, 1476200, [22]),
        RELAY_END: (0xb019fcf1, "对照 · 相同时间已到 23 HIT，追击仍在继续", 574, 1228300, 1476200, [23]),
        35242: (0xe37057b4, "对照 · 迎风掸尘追到 25 HIT，孔明留住一格气", 568, 1559100, 1476200, [25]),
        35260: (0xf0e54919, "对照 · 画面左上仍有 25 HIT，附近有小兵", 568, 1559100, 1476200, [25]),
        CHASE_END: (0x3788e2a4, "对照 · 追击观察结束，两人血条仍为 54 和 28", 568, 1559100, 1476200, []),
    },
    "no_a": {
        35144: (0x047ae28e, "对照 · 八阵图后不按 A，曹仁仍满血", 704, 864700, 371200, []),
        35378: (0x8b1c9d67, "对照 · 血赵云得分，曹仁血条仍满", 704, 864700, 371200, []),
        SPEED_END: (0x09a57624, "对照 · 不按 A，曹仁仍有 704", 704, 864700, 371200, []),
    },
    "no_28b": {
        35144: (0x82d1b101, "对照 · 有 A，没有子龙朱雀，血赵云仍有一格气", 694, 864700, 366200, []),
        35378: (0x2ffc4ac8, "对照 · 曹仁仍有 694，两人血条降到 40 和 18", 694, 864700, 366200, []),
        SPEED_END: (0xac7eefae, "对照 · 不接子龙朱雀，两人只剩 24 和 18", 694, 864700, 366200, []),
    },
    "no_down": {
        35144: (0x28d2fe6d, "对照 · 仍然有 4 HIT，后面不换线", 663, 864700, 429200, [4]),
        35378: (0xfb54e8cc, "对照 · 曹仁剩 430，两人只剩 43 和 15", 430, 864700, 429200, []),
        SPEED_END: (0x2d7e9673, "对照 · 不换线，两人只剩 38 和 15", 430, 864700, 429200, []),
    },
    "speed": {
        35062: (0xdd2ce713, "对照 · 八阵图中孔明补 A，曹仁血条开始下降", 703, 864700, 366200, []),
        35078: (0x24178c69, "对照 · 血赵云从下一帧起输入 28B", 694, 864700, 366200, []),
        35098: (0xcbd38f2b, "对照 · 两人整格气已用完", 694, 864700, 366200, []),
        35136: (0x5e04e17d, "对照 · 八阵图接子龙朱雀，出现 3 HIT", 671, 864700, 371200, [3]),
        35144: (0x28d2fe6d, "对照 · 现在是 4 HIT，曹仁血条仍在下降", 663, 864700, 429200, [4]),
        35162: (0x92d94507, "对照 · HIT 数字消失，曹仁剩 645", 645, 864700, 429200, []),
        35260: (0xc70d9e60, "对照 · 两人准备一起向下换线", 547, 864700, 429200, []),
        35284: (0x583ad382, "对照 · 一起下移 24 帧，松手", 523, 864700, 429200, []),
        35378: (0xaa086b5b, "对照 · 曹仁剩 430，两人仍有 54 和 28", 430, 864700, 429200, []),
        SPEED_END: (0x064f73f2, "对照 · 换线后两人血条保持，曹仁仍剩 430", 430, 864700, 429200, []),
    },
    "hold": {
        RELAY_CUE: (0x751fb9cd, "对照 · 挡住后见 18 HIT，继续松手", 592, 864700, 1009000, [18]),
        RELAY_HIT: (0x906e093b, "对照 · 只格挡，画面显示 21 HIT", 580, 864700, 1476200, [21]),
        RELAY_END: (0x4f08cc04, "对照 · 挡住不接，曹仁剩 580，孔明保留一格气", 580, 864700, 1476200, []),
    },
}
RELAY_CHECKS = RELAY_POINTS["main"]
RELAY_LABELS = (
    (33923, "这次先留气，用普通攻击和小招清兵"),
    (34659, "保留两人的气，等曹仁出场"),
    (RELAY_FORK, "对齐曹仁，2P 靠前，1P 稍后"),
    (34838, "2P 猛龙出闸 · 右 4 帧，再左+B 4 帧"),
    (34851, "两人松手 13 帧，孔明准备格挡"),
    (34875, "1P 左+C 24 帧，血赵云继续打"),
    (RELAY_CUE, "两人松手，等猛龙出闸 18 HIT"),
    (35066, "1P 落雷术 · 右 4 帧，再左+B 4 帧"),
    (RELAY_HIT, "落雷术接住猛龙出闸末段，画面上方出现 23 HIT"),
    (RELAY_END, "比较剩余血条与两人得分，留意小兵"),
)
# Replay every control from the same native snapshot. Frames here are relative to RELAY_FORK.
_DRAGON = ((4, 0, 32), (4, 0, 144))
_BOLT = ((4, 32, 0), (4, 144, 0))
_GUARD = _DRAGON + ((13, 0, 0), (24, 272, 0))
_WALK = _GUARD + ((165, 0, 0), (54, 16, 0))
_LAND = _WALK + ((64, 0, 0), (4, 64, 0))
_ARRAY = ((4, 4, 0), (4, 136, 0), (212, 0, 0))
_FAN = ((4, 64, 0), (24, 0, 0))
_PHOENIX = ((4, 0, 8), (4, 0, 132), (174, 0, 0))
_DODGE = ((24, 8, 8), (166, 0, 0))
RELAY_CONTROLS = {
    "solo": (_DRAGON + ((388, 0, 0),), "血赵云单放猛龙出闸，孔明不出手"),
    "early": (_DRAGON + ((148, 0, 0),) + _BOLT + ((232, 0, 0),),
              "不格挡，第 156 帧后抢早接雷"),
    "team": (_DRAGON + ((220, 0, 0),) + _BOLT + ((160, 0, 0),),
             "不格挡，等 18 HIT 再接雷"),
    "walk": (_WALK + ((132, 0, 0),), "格挡后左移 54 帧，等落点，不出手"),
    "land": (_LAND + ((64, 0, 0),),
             "相同位置，F35158 后按 A 四帧"),
    "chase": (_LAND + ((36, 0, 0), (4, 8, 0), (4, 24, 0), (4, 80, 0), (122, 0, 0)),
              "落点 A 后等 36 帧，接下、左下、左+A 各 4 帧"),
    "no_a": (_ARRAY + ((28, 0, 0),) + _PHOENIX + _DODGE,
             "八阵图接子龙朱雀 · 省去孔明补 A"),
    "no_28b": (_ARRAY + _FAN + ((182, 0, 0),) + _DODGE,
               "八阵图补 A · 省去血赵云 28B"),
    "no_down": (_ARRAY + _FAN + _PHOENIX + ((190, 0, 0),),
                "八阵图补 A 接子龙朱雀 · 省去两人下移"),
    "speed": (_ARRAY + _FAN + _PHOENIX + _DODGE,
              "八阵图补 A 接子龙朱雀 · 两人下移 24 帧"),
    "hold": (_GUARD + ((351, 0, 0),),
             "孔明左+C 挡住，保留一格气不接雷"),
}


def _relay_reference(frame, branch, state, pair, result):
    _, _, boss, score1, score2, hits = RELAY_POINTS[branch][frame]
    hp = {33923: [54, 34], 34659: [54, 29]}.get(frame, [54, 28])
    if branch in ("solo", "early", "team"):
        hp = [28, 18] if branch == "early" and frame == RELAY_END else [40, 28]
    p1_ready = branch != "early" and (branch not in ("main", "team") or frame <= RELAY_CUE)
    p2_ready = frame <= RELAY_FORK
    if branch in ("speed", "no_a", "no_28b", "no_down"):
        p1_ready = False
        p2_ready = branch == "no_28b" or frame <= 35078
        if branch == "no_28b" and frame >= 35378:
            hp = [40, 18] if frame == 35378 else [24, 18]
        if branch == "no_down" and frame >= 35378:
            hp = [43, 15] if frame == 35378 else [38, 15]
    result["gauge_full"] = [p.get("gauge_full") for p in pair]
    checks = {"boss_pixels": boss, "score": [score1, score2], "hp_pixels": hp,
              "gauge_full": [int(p1_ready), int(p2_ready)],
              "water": [0, 1], "fire": [0, 4], "recruit": [1, 0]}
    if "hit_labels" in state:
        result["hit_labels"] = sorted(label["value"] for label in state["hit_labels"])
        checks["hit_labels"] = hits
    return checks


def _river_reference(frame, basic, state, pair, bags, result):
    if frame == 40156:
        return {"score": [2177900, 1574700]}
    for name, item in (("horse", HORSE), ("smoke", SMOKE), ("herb", HERB), ("seal", SEAL)):
        result[name] = [bag.get(item, 0) for bag in bags]
    checks = {
        "horse": [int(frame < 26994), 0], "water": [0, 1], "herb": [1, 0],
        "fire": [0, 1 if frame < 27116 else 4], "recruit": [1, 0],
        "smoke": [2 if frame < 27116 else 5 if frame <= DAM_FORK else 4, int(frame >= 39046)],
        "seal": [0, int(frame >= 38833)],
    }
    if frame <= 27315:
        checks["hp_pixels"] = [51, 19] if frame < 27116 else [63, 31] if frame == 27116 else [66, 34]
    elif frame in (28735, 28797):
        if "choice_marks" in state:
            result["votes"] = state["choice_marks"]
            checks["votes"] = {"A": 0 if frame == 28735 else 2, "B": 0}
    elif frame in (31851, 31951, 32218, DAM_FORK):
        result["gauge_full"] = [p.get("gauge_full") for p in pair]
        checks["gauge_full"] = [int(frame == 31851), int(frame <= 31951)]
    if DAM_FORK <= frame <= 38524:
        checks["boss_pixels"] = 704 if basic else {
            DAM_FORK: 704, 34021: 704, DAM_HIT: 689, 34140: 627, 34436: 528,
            36544: 285, 38353: 13, 38524: 0,
        }[frame]
        checks["hp_pixels"] = [60, 26] if frame <= 34436 else [33, 5]
        if frame in (34021, DAM_HIT, 34436) and "dam" in state:
            result["dam_stage"] = (state["dam"] or {}).get("stage")
            checks["dam_stage"] = 0 if basic else 1 if frame == 34021 else 3
    elif frame >= 38833:
        checks["hp_pixels"] = [33, 25]
        if frame == 38864 and all("equipment_candidates" in p for p in pair):
            result["armor"] = [[it["id"] for it in p["equipment_candidates"]] for p in pair]
            checks["armor"] = [["0x026B"], ["0x026A"]]
        if frame == 39046:
            checks["score"] = [900300, 505900]
    return checks


def read_inputs(path=LOG, *, frames=FINISH):
    """Read only triples of frame counts and independent digital input masks."""
    path = Path(path)
    if path.stat().st_size > 256 * 1024:
        raise ValueError("按键日志过大")
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(rows, list) or not 1 <= len(rows) <= frames:
        raise ValueError("按键记录应为三元数组的列表")
    total = 0
    for row in rows:
        if not isinstance(row, list) or len(row) != 3 or any(type(v) is not int for v in row):
            raise ValueError("每条按键记录必须包含三个整数")
        n, p1, p2 = row
        if not 1 <= n <= frames:
            raise ValueError("帧数超出范围")
        keymask(p1)
        keymask(p2)
        total += n
    if total != frames:
        raise ValueError(f"这份教学日志应有 {frames} 帧，实际为 {total}")
    return rows


def _chapter_reference(frame):
    """Compare only values independently observed on these battle screens."""
    if frame == 18189:
        # The result screen shows the stage bonus. The counters hold cumulative scores.
        return {"score": [749900, 259800]}
    fire = [1, 3] if frame == 12487 else [0, 2] if frame == 12620 else [0, 1]
    if 13568 <= frame < 16941:
        fire = [0, 0]
    checks = {"fire": fire, "water": [0, 1], "recruit": [int(frame >= 16941), 0]}
    if frame == 12487:
        checks["selected"] = [FIRE, FIRE]
    if frame <= 16553:
        checks["boss_pixels"] = {
            12487: 199, 12620: 187, 12814: 163, 13504: 124, 13568: 124, 14033: 9,
            14179: 1, 14231: 1, 14389: 1, 14473: 1, 15494: 49, 16254: 0, 16553: 0,
        }[frame]
    if frame == 16941:
        checks.update(score=[121900, 69800], hp_pixels=[35, 24])
    if frame == 17129:
        checks["hp_pixels"] = [51, 40]
    return checks


def _combo_reference(frame, neutral, state, pair, result):
    result["gauge_full"] = [p.get("gauge_full") for p in pair]
    result["gauge_pixels"] = [p.get("gauge_pixels") for p in pair]
    hit = frame >= COMBO_HIT and not neutral
    checks = {
        "score": [766900, 281600 if hit else 278600],
        "gauge_full": [int(frame == 21507), int(not hit)],
    }
    if frame == COMBO_FORK:
        # Report ground lanes before the attack. Airborne animation sprites can be offscreen.
        target = next((e for e in state["enemies"] if e["slot"] == 1), {})
        result["player_xy"] = [pair[1].get("center_x"), pair[1].get("lane_y")]
        result["target_xy"] = [target.get("center_x"), target.get("lane_y")]
        checks.update(player_xy=[316, 162], target_xy=[178, 161])
    if frame == COMBO_END:
        checks["gauge_pixels"] = [0, 24]
    return checks


def _room_reference(frame, state, pair, bags, result):
    result.update(horse=[bag.get(HORSE, 0) for bag in bags],
                  enemy_count=len(state["enemies"]),
                  gauge_full=[p.get("gauge_full") for p in pair])
    picked = frame in (ROOM_END, LIGHTNING_END)
    checks = {"horse": [int(picked), 0], "water": [0, 1]}
    if frame in LIGHTNING_CHECKS:
        checks["gauge_full"] = [2 if frame == 25108 else 1, 1]
        if frame == 25108:
            checks["enemy_count"] = 4
        elif frame >= 25376:
            checks["enemy_count"] = 0
        if picked:
            checks.update(score=[841300, 300700], hp_pixels=[29, 23])
    else:
        checks["enemy_count"] = 0
        if picked:
            checks.update(score=[820200, 318800], hp_pixels=[51, 19])
    return checks


def _observe(g, neutral=False, *, relay_branch=None):
    branch = "neutral" if neutral else "main"
    if relay_branch is not None:
        branch = relay_branch
        expected, lesson = RELAY_POINTS[branch][g.frame][:2]
    elif g.frame in RIVER_CHECKS:
        expected, lesson = RIVER_CHECKS[g.frame]
        if neutral:
            expected, lesson, branch = DAM_BASIC, "对照 · 同样入位后，双人各用普通攻击", "basic"
    elif g.frame in ROOM_CHECKS:
        expected, lesson = ROOM_CHECKS[g.frame]
    elif g.frame in LIGHTNING_CHECKS:
        expected, lesson = LIGHTNING_CHECKS[g.frame]
    elif g.frame in CHAPTER_CHECKS:
        expected, lesson = CHAPTER_CHECKS[g.frame]
    elif g.frame in COMBO_CHECKS:
        expected, lesson = COMBO_CHECKS[g.frame]
        if neutral:
            expected, lesson = COMBO_NEUTRAL, "对照 · 双方松手 39 帧"
    else:
        expected = NEUTRAL_SIGNATURE if neutral else SIGNATURES[g.frame]
        lesson = "对照 · 双方松手 41 帧" if neutral else {
            FORK: "比较起点", HIT: "2P 格挡", DASH: "冲撞掉水",
            DEFENSE: "2P 回防", FINISH: "2P 拾取神龙古水",
        }[g.frame]
    actual = crc32(g.screen())
    if actual != expected:
        raise RuntimeError(f"第 {g.frame} 帧画面不同步，已停在当前帧。"
                           f"实际 {actual:08x}，参考 {expected:08x}")
    result = {"frame": g.frame, "branch": branch,
              "picture_crc32": f"{actual:08x}", "lesson": lesson}
    if read_ram is None or g.frame in (CHAPTER_TWO, RIVER_END):
        return result
    state = read_ram(g.ram())
    players = state["players"]
    if not all(i in players for i in (1, 2)):
        raise RuntimeError(f"第 {g.frame} 帧无法独立识别两名玩家")
    pair = [players[i] for i in (1, 2)]
    result["score"] = [p["score"] for p in pair]
    bags = []
    if g.frame not in (18189, 40156):
        # A consumed final bomb can leave an inactive copy of the next item.
        # Never add duplicate candidates from the same seat together.
        bags = [{item["id"]: item["count"] for item in p["item_candidates"]} for p in pair]
        result.update(
            hp_pixels=[p["hp_pixels"] for p in pair],
            boss_pixels=(state.get("boss") or {}).get("hp_pixels"),
            fire=[bag.get(FIRE, 0) for bag in bags],
            water=[bag.get(WATER, 0) for bag in bags],
            recruit=[bag.get(RECRUIT, 0) for bag in bags],
            selected=[p.get("hud_item_id") for p in pair],
            water_on_ground=any(drop.get("item_id") == WATER for drop in state["drops"]),
        )
    if relay_branch is not None:
        checks = _relay_reference(g.frame, branch, state, pair, result)
    elif g.frame in RIVER_CHECKS:
        checks = _river_reference(g.frame, neutral, state, pair, bags, result)
    elif g.frame in ROOM_CHECKS or g.frame in LIGHTNING_CHECKS:
        checks = _room_reference(g.frame, state, pair, bags, result)
    elif g.frame in COMBO_CHECKS:
        checks = _combo_reference(g.frame, neutral, state, pair, result)
    elif g.frame in CHAPTER_CHECKS:
        checks = _chapter_reference(g.frame)
    else:
        checks = {
            "hp_pixels": [74, 69 if neutral else 80],
            "boss_pixels": 352 if g.frame < DASH else 343,
            "score": [41800, 21600],
            "fire": [1, 3],
            "water": [0, int(g.frame == FINISH)],
            "water_on_ground": DASH <= g.frame < FINISH,
        }
    for name, value in checks.items():
        if result[name] != value:
            raise RuntimeError(f"第 {g.frame} 帧 {name} 与参考不符，实际 {result[name]}，参考 {value}")
    return result


def _prefix(rows, frames):
    """Keep an exact prefix even when a new route splits a long input."""
    for n, p1, p2 in rows:
        take = min(n, frames)
        yield [take, p1, p2]
        frames -= take
        if not frames:
            return
    raise ValueError("按键日志过短，无法到达分支起点")


def _plan(chapter_two, combo, room, lightning, river=False, relay=False):
    if river and relay:
        raise ValueError("水淹白河与保气接雷的操作不同，请只选一条路线")
    target = "river" if river else "room" if room or relay else None
    room = target is not None
    if lightning and (room or combo):
        raise ValueError("保气落雷术和先打八阵图是两条不同路线，请只选一种")
    rows = read_inputs()
    final = FINISH
    points = set(CHECKS) | set(SIGNATURES)
    comparisons = {FORK: HIT}
    labels = LABELS
    if chapter_two or combo or room or lightning:
        rows += read_inputs(CHAPTER_LOG, frames=CHAPTER_TWO - FINISH)
        final = CHAPTER_TWO
        points.update(CHAPTER_CHECKS)
    if combo or room or lightning:
        team = read_inputs(COMBO_LOG, frames=COMBO_END - CHAPTER_TWO)
        if lightning:
            # The two logs are identical through 21507, including the initial fight.
            rows += _prefix(team, TEAM_START - CHAPTER_TWO)
            rows += read_inputs(LIGHTNING_LOG, frames=LIGHTNING_END - TEAM_START)
            final = LIGHTNING_END
            points.add(TEAM_START)
            points.update(LIGHTNING_CHECKS)
            labels = tuple(row for row in LABELS if row[0] <= CHAPTER_TWO) + LIGHTNING_LABELS
        else:
            rows += team
            final = COMBO_END
            points.update(COMBO_CHECKS)
            comparisons[COMBO_FORK] = COMBO_HIT
    if room:
        for name, (path, end, checks, cues, forks) in ROOM_PATH.items():
            rows += read_inputs(path, frames=end - final)
            final = end
            points.update(checks)
            comparisons.update(forks)
            labels += cues
            if name == target:
                break
    if relay:
        river_rows = read_inputs(RIVER_LOG, frames=RIVER_END - ROOM_END)
        rows += _prefix(river_rows, RELAY_START - ROOM_END)
        rows += read_inputs(RELAY_LOG, frames=RELAY_END - RELAY_START)
        final = RELAY_END
        points.update(f for f in RIVER_CHECKS if f <= RELAY_START)
        points.update(RELAY_CHECKS)
        labels += tuple(cue for cue in RIVER_LABELS if cue[0] <= RELAY_START) + RELAY_LABELS
        comparisons[RELAY_FORK] = RELAY_END
    return rows, final, sorted(points), comparisons, labels


def replay(g, *, preview=None, every=4, compare=True, checkpoint=None,
           chapter_two=False, combo=False, room=False, lightning=False, river=False,
           relay=False):
    """Leave the session running at the selected lesson endpoint. Optional comparisons reuse native slot 29.

    preview(g, p1_mask, p2_mask, label) receives every 1st or 4th absolute frame
    plus the final frame. checkpoint(g, result) receives each teaching checkpoint.
    Neither callback should advance the emulator or change its slots.
    """
    if g.frame != 0 or g.region != 0 or g.fps != 60:
        raise ValueError("需要从大陆版 204 的 60 Hz 冷启动开始")
    if type(every) is not int or every not in (1, 4):
        raise ValueError("every 只接受 1 或 4")
    rows, final, boundaries, comparisons, labels = _plan(
        chapter_two, combo, room, lightning, river, relay
    )
    observations = []

    def observe(control=False, branch="main"):
        variant = branch if relay and g.frame > RELAY_START else None
        record = _observe(g, control, relay_branch=variant)
        observations.append(record)
        if checkpoint is not None:
            checkpoint(g, record.copy())

    def advance(end, a, b, control_label=None, endpoint=final):
        while g.frame < end:
            stop = end
            if preview is not None:
                stop = min(stop, g.frame + every - g.frame % every)
            g.step(stop - g.frame, a, b)
            if preview is not None and (g.frame % every == 0 or g.frame == endpoint):
                label = control_label or next(text for limit, text in labels if g.frame <= limit)
                preview(g, a, b, label)

    def compare_inputs(start, end, expected):
        if start == RELAY_FORK:
            cases = {name: (control, f"对照 {i} · {label}", RELAY_POINTS[name])
                     for i, (name, (control, label)) in enumerate(RELAY_CONTROLS.items(), 1)}
        elif start == DAM_FORK:
            control = read_inputs(DAM_CONTROL_LOG, frames=end-start)
            cases = {"basic": (control, "对照 · 同样投烟雾弹和入位，再用 A 键普攻", [end])}
        else:
            cases = {"neutral": ([(end-start, 0, 0)], f"对照 · 两人松手 {end-start} 帧", [end])}
        g.save(29)
        for branch, (control, label, checks) in cases.items():
            remaining = sorted(checks)
            # Pursuit and formation controls continue beyond the relay endpoint, then rewind.
            target = remaining[-1] if start == RELAY_FORK else end
            endpoint = target if start == RELAY_FORK else final
            for count, a, b in control:
                stop = g.frame + count
                while remaining and remaining[0] <= stop:
                    advance(remaining.pop(0), a, b, label, endpoint)
                    observe(control=True, branch=branch)
                advance(stop, a, b, label, endpoint)
            if remaining or g.frame != target:
                raise RuntimeError("对照长度与教学检查点不一致")
            g.load(29)
            if g.frame != start or crc32(g.screen()) != expected:
                raise RuntimeError("未能恢复对照前的现场")

    for n, p1, p2 in rows:
        end = g.frame + n
        while boundaries and boundaries[0] <= end:
            frame = boundaries.pop(0)
            advance(frame, p1, p2)
            if frame in CHECKS:
                if crc32(g.screen()) != CHECKS[frame][0]:
                    raise RuntimeError(f"第 {frame} 帧启动画面与参考不符，停止输入")
            else:
                observe()
            if compare and frame in comparisons:
                compare_inputs(frame, comparisons[frame], int(observations[-1]["picture_crc32"], 16))
        advance(end, p1, p2)
    return observations


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roms", type=Path, help="本机已有 kov2nd.zip 和 pgm.zip 的目录")
    parser.add_argument("--exe", type=Path, help="本地构建的 kov2pgm.exe，也可设置 KOV2_PGM_EXE")
    parser.add_argument("--main-only", action="store_true", help="只放主线，跳过读档对照")
    parser.add_argument("--chapter-two", action="store_true", help="继续至首关劝降和第二章过场")
    parser.add_argument("--combo", action="store_true", help="包含首关劝降，继续至第二章合击")
    parser.add_argument("--room", action="store_true", help="先打合击，再进屋顶密室取流马")
    parser.add_argument("--lightning", action="store_true", help="跳过合击，留两格气在密室落雷术取流马")
    parser.add_argument("--river", action="store_true", help="合击取流马后水淹白河，继续至第三章过场")
    parser.add_argument("--relay", action="store_true", help="曹仁战保气，比较落点追击、八阵图接子龙朱雀和格挡接雷")
    parser.add_argument("--out", type=Path, help="可选的全新本地目录，保存关键帧 PNG")
    args = parser.parse_args()
    if args.river and args.relay:
        parser.error("--river 与 --relay 不能同时选择")
    if args.lightning and (args.room or args.combo or args.river or args.relay):
        parser.error("--lightning 与 --room、--combo、--river、--relay 不能同时选择")
    if args.out is not None:
        args.out.mkdir(exist_ok=False)

    def show(g, result):
        print(f"第 {g.frame} 帧 · {result['lesson']} · 画面已匹配", flush=True)
        fields = (("hp_pixels", "血条像素"), ("boss_pixels", "首领血条"), ("score", "累计分"),
                  ("fire", "火焰弹"), ("water", "神龙古水"), ("recruit", "夏侯惇降将"),
                  ("gauge_full", "整格气"), ("gauge_pixels", "气槽进度像素"),
                  ("horse", "流马"), ("enemy_count", "识别到的小兵数"),
                  ("player_xy", "2P 横坐标与站线"), ("target_xy", "目标横坐标与站线"),
                  ("votes", "投票"), ("dam_stage", "水闸阶段"), ("smoke", "烟雾弹"),
                  ("herb", "薤叶芸香"), ("seal", "将军印"), ("armor", "防具编号"),
                  ("hit_labels", "画面 HIT 数字"))
        values = [f"{text} {result[key]}" for key, text in fields if result.get(key) is not None]
        if result.get("water_on_ground"):
            values.append("地上有水")
        if values:
            print("  " + "  ".join(values), flush=True)
        if args.out is not None:
            g.snap(args.out / f"{g.frame}-{result['branch']}.png")

    if read_ram is None:
        print("未找到 kov2_state.py，本次只核对画面，不报告库存或血条读数。", flush=True)
    print("开始大陆 M204 双打冷启动回放。", flush=True)
    with PGM(args.roms, region=0, exe=args.exe) as g:
        replay(g, compare=not args.main_only, checkpoint=show,
               chapter_two=args.chapter_two, combo=args.combo,
               room=args.room, lightning=args.lightning, river=args.river, relay=args.relay)
    if args.relay:
        print("血赵云出猛龙出闸，孔明先挡再等 18 HIT 接雷，出现 23 HIT。这段两人都没掉血。")
    elif args.river:
        print("同样投烟雾弹、走位，再比较双人普攻与 236A、28A 破闸。")
    elif args.room or args.lightning:
        print("龙嘴开启后，右三、左二、右一。看中间新木箱，交给孔明取流马。")
    elif args.combo:
        print("孔明先出 82B，血赵云拉开距离、转身，再出 28B。")
    elif args.chapter_two:
        print("火计后，两人各按 B 表决劝降。再战获胜后由 1P 收下夏侯惇。")
    else:
        print("这次来敌在左侧，2P 按左+C 19 帧，松手 22 帧再冲撞。先回防，再拾取神龙古水。")


if __name__ == "__main__":
    main()
