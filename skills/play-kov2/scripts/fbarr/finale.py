"""大陆 M204 N，普通结局。三熊后战孙权和曹操，核对避剑、掉落与两人的最终得分。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, tomb
else:
    import continuation, tomb

nj, wei, zh = tomb.nj, tomb.wei, tomb.zh
both = tomb.both
START, END = tomb.END, 172576
LOG = Path(__file__).with_name("finale.json")

CHECKS = {
    159454: both(0x23cd270d, "孔明先选牛金，血赵云先打右侧", hp=(75, 62), selected1="0x0234", niu=(3, 0),
                 he=(3, 0), dun=(2, 0), xu=(0, 1), timer=29),
    159638: both(0xdb883a77, "孔明下前攻击打熊，队友守住右边", hp=(75, 62), pos1=(276, 180),
                 pos2=(190, 171)),
    159928: both(0x8627543f, "还有一头在左下方，两席向下错线", hp=(75, 62), timer=24, pos1=(390, 161),
                 pos2=(146, 179)),
    159982: both(0xef11390d, "下沿会合，回头往左截击", hp=(75, 62), pos1=(359, 220), pos2=(151, 220)),
    160208: both(0x53f11385, "三熊打完，两人无损，合计未到一亿", hp=(75, 62), gauge=(1, 0),
                 score=(38488500, 36466000), team_score=74954500),
    160306: both(0xf74d8702, "左慈乘鹤，先查有无金牌", hp=(75, 62), timer=11),
    160445: both(0xa87e3236, "本局走普通终战，跟箭头向右", hp=(75, 62), team_score=74954500),
    160577: both(0xcb41a6e4, "看完入场剧情再找两个血条", hp=(75, 62), timer=98),
    160926: nj.mark(0xc3f3d8f6, "先看剧情，左慈骑鹤飞过，场地变化"),
    161922: both(0x6cafd3ce, "等两人回到同一片场地", hp=(75, 62), section=8),
    162030: both(0xe8ff9565, "下方孙权，上方曹操，分别有两层", hp=(75, 62), boss_name="孙权",
                 boss_width=704, boss=704, second_name="曹操", second_width=704, second_hp=704,
                 gauge=(1, 0), team_score=74954500),
    162287: both(0x79cfc6ee, "孔明留一格阵，血赵云向下引两人", hp=(75, 62), pos1=(43, 222), pos2=(113, 168),
                 gauge=(1, 0), timer=95),
    162467: both(0x580ac5be, "八阵图已出，血赵云回到侧面", hp=(75, 62), gauge=(0, 0), selected1="0x0234",
                 ready_niu=True),
    162582: both(0x1d28da83, "牛金出场，令还有两次，此时道具键是退场", hp=(75, 62), niu=(2, 0), form1="牛金",
                 ready_niu=False),
    162657: both(0x455eb31d, "牛金朝右吸，血赵云同线下上攻击", hp=(75, 62), hits=(), boss=697, second_hp=693),
    162731: both(0x837ec16c, "血赵云开盘准备换徐晃", hp=(75, 62), hits=(24,), boss=697, second_hp=638,
                 xu=(0, 1)),
    162808: both(0x4c718949, "走到二十九连，看两条血和个人积分", hp=(75, 62), hits=(29,), boss=697,
                 second_hp=588, score=(40227300, 36466000)),
    163067: both(0xae47b77a, "等徐晃令确认，再次合击", hp=(75, 62), selected2="0x0231", xu=(0, 1)),
    163284: both(0xdd81860b, "第二次牛金配徐晃，两人已在同一条线", hp=(75, 62), form1="牛金", form2="徐晃",
                 niu=(1, 0), xu=(0, 0), pos1=(151, 172), pos2=(324, 172)),
    163474: both(0x2f087176, "两人都受击，先错开再出招", hp=(65, 52), boss=675, second_hp=588),
    163709: both(0x134fd55d, "血赵云还是徐晃，孔明换回本体", hp=(65, 51), form1=None, form2="徐晃",
                 hits=(3,)),
    164303: both(0x05d43967, "夏侯惇和徐晃同时出场", hp=(65, 51), form1="夏侯惇", form2="徐晃", boss=567,
                 second_hp=447, dun=(1, 0)),
    164900: both(0x30bbcd2a, "血赵云已回来，孔明还有一次夏侯惇", hp=(65, 41), form1="夏侯惇", form2=None,
                 dun=(1, 0), boss=553, second_hp=426),
    165177: both(0x76a23cc3, "看清剑雨，孔明向左，血赵云向右下", hp=(65, 41), boss=516, second_hp=415,
                 pos1=(162, 214), pos2=(163, 138)),
    165353: both(0x6393d561, "两人从下边两角上移，朝中间交叉跑", hp=(65, 41), form1="夏侯惇", dun=(0, 0),
                 pos1=(48, 214), pos2=(422, 214)),
    165412: both(0x0459702c, "抓准落剑时机，血赵云向左，孔明向右", hp=(65, 41), pos1=(59, 164),
                 pos2=(404, 144)),
    165560: both(0x4d6f09e4, "先跑过剑，再换方向回撤", hp=(65, 41), form1=None, pos1=(166, 164),
                 pos2=(194, 145)),
    165669: both(0xdea28464, "两人均未损血，孔明选张郃，血赵云向下离线", hp=(65, 41), boss=516,
                 second_hp=415, he=(3, 0)),
    165797: both(0x51cc41ee, "张郃第一次出场，还有两次", hp=(65, 41), form1="张郃", he=(2, 0),
                 ready_zhang=False),
    165960: both(0xd4d26e21, "对准两名首领用下前加跳", hp=(65, 41), hits=(6,), boss=466, second_hp=399),
    166314: both(0xeeb252c9, "换线后小心地火，留第二次令", hp=(65, 41), boss=432, second_hp=367),
    166620: both(0x2087e8b5, "这一段孔明失血十六，别挤在火里", hp=(49, 41), boss=381, second_hp=321),
    167000: both(0x7dee8213, "退回孔明，核实仍有两次张郃", hp=(49, 41), form1=None, he=(2, 0),
                 ready_zhang=True),
    167163: both(0x5a2cac5f, "再召张郃，剩一次", hp=(49, 41), form1="张郃", he=(1, 0), boss=307,
                 second_hp=276),
    167356: both(0x64f36613, "先下上攻击再下前加跳，血赵云跑开", hp=(39, 41), form1="张郃", boss=270,
                 second_hp=206),
    167532: both(0x30140e7b, "十三连，曹操的上方血条已经见底", hp=(39, 41), hits=(13,), boss=255,
                 second_hp=71, score=(40576300, 36512400)),
    167656: both(0x83db29f2, "上条余四十七，孔明准备最后一次张郃", hp=(39, 41), selected1="0x0233",
                 form1=None, he=(1, 0), boss=255, second_hp=47),
    167737: both(0xf27efe53, "已是张郃，令归零", hp=(39, 41), form1="张郃", he=(0, 0),
                 spent1=((1, "0x0230"), (3, "0x0233"))),
    167842: both(0xbbed43c2, "曹操归零，孙权还剩二百一十八，继续战斗", hp=(39, 41), boss=218, second_hp=0,
                 hits=(3,)),
    168004: both(0x4041a835, "零值仍显示在上方，别跟着飞走的目标", hp=(39, 41), boss=218, second_hp=0,
                 section=10),
    168148: both(0x3ebc43a2, "上方血条退场，下面是孙权", hp=(39, 41), boss=193, boss_name="孙权",
                 second_hp=None, section=11),
    168580: both(0xf326d079, "躲开正面的冲击，留意张郃退场时机", hp=(39, 41), boss=147, form1="张郃"),
    168868: both(0x5e3eab7d, "孙权换招时各自准备撤开", hp=(39, 41), boss=110, timer=32),
    169083: both(0xac85a286, "孔明换回本体，血赵云先挡后追", hp=(39, 41), form1=None, boss=94),
    169595: both(0xf49e078b, "还余三十八，留在范围内", hp=(39, 41), boss=38, timer=24),
    169723: both(0xe0417333, "孙权余二十七，两人往左追", hp=(39, 41), boss=27, timer=23),
    169802: both(0xe1880806, "同时出招，等血条结算", hp=(39, 41), boss=20, hits=(2,)),
    169843: both(0x76b067e3, "孙权归零，先等倒地", hp=(39, 41), boss=0, boss_name="孙权"),
    169851: both(0x1eedfe0b, "保住两席各两命，先等掉落", hp=(39, 41), boss=0, hits=(3,),
                 score=(40726700, 36515600), team_score=77242300),
    170094: both(0x99d4f624, "倒计时停下，两人仍然各有两命", hp=(39, 41), timer=21, boss=0,
                 score=(40726700, 36515600)),
    170262: both(0xe5cce18c, "物品还在闪，先认出三十万分的珠宝盒", hp=(39, 41),
                 treasure=(5000, 5000, 8000, 30000, 60000, 80000, 300000), score=(40726700, 36515600)),
    170315: both(0x0e85fb0b, "孔明拿到三十万，其他物品分开捡", hp=(39, 41), score=(41026700, 36515600)),
    170351: both(0xc6c24bc4, "再各取金砖和孔方兄", hp=(39, 41), score=(41056700, 36520600)),
    170383: both(0x675bd426, "孔明拿戒指，血赵云拿银锭", hp=(39, 41), score=(41136700, 36535600)),
    170418: both(0xff332ef2, "血赵云拿到六万分项链", hp=(39, 41), score=(41136700, 36595600)),
    170450: both(0x89295792, "再找还没捡完的金元宝", hp=(39, 41), score=(41136700, 36600600)),
    170528: both(0x61a7a3eb, "八份战利品全取，入账共五十万三千", hp=(39, 41), score=(41144700, 36600600),
                 team_score=77745300),
    170790: both(0xcba622f0, "等结算，别把余命当成已入账的得分", hp=(39, 41), score=(41144700, 36600600),
                 team_score=77745300),
    171038: nj.mark(0x2c0c7225, "章末敌将挫败奖励出现，先等数字停", score=(41144700, 36600600),
                    team_score=77745300),
    171720: nj.mark(0xd9cae873, "奖励还在跳动，暂未计入个人分", score=(41144700, 36600600),
                    team_score=77745300),
    171921: nj.mark(0x69544bfc, "结算入账，全队此时才超过一亿", score=(68599500, 65485800),
                    team_score=134085300, lives=(2, 2)),
    172058: nj.mark(0xccb45643, "两人的奖励分别计入，转入回顾前再看一次", score=(68599500, 65485800),
                    team_score=134085300, lives=(2, 2)),
    172340: nj.mark(0xa974a226, "黑白通关回顾开始，不要把回顾中的连击计入实战"),
    172576: nj.mark(0x9480cefc, "回顾换场，双人普通终战复演结束"),
}
CUES = ((START, "三熊"), (160306, "左慈"), (162030, "双首领"), (162287, "八阵图"),
        (162808, "牛金"), (163284, "徐晃"), (164303, "夏侯惇"), (165353, "避剑"),
        (165797, "张郃"), (167842, "曹操归零"), (169851, "孙权归零"),
        (170262, "战利品"), (171921, "入账"), (END, "通关回顾"))
GUIDE = (
    (160208, "血赵云向右拦熊，孔明先选牛金再出招。最后一头向左下找"),
    (160445, "本局合计七千四百余万，未见再战金牌，朝右走"),
    (162030, "等两个满血条出来再读"),
    (162467, "拉到下沿，孔明开八阵图，血赵云挡后移开"),
    (162808, "牛金下前 A，血赵云追击后选徐晃"),
    (164303, "牛金接徐晃，再换夏侯惇"),
    (165353, "前后夹击要留退路，曹操抬手注意上方"),
    (165669, "先上移，再交叉跑，落剑还没停就折返"),
    (167000, "张郃下前 B 朝同线出手，血赵云远离火柱"),
    (167656, "继续用张郃，留出队友跑动的空间"),
    (167842, "盯住曹操剩余血条，归零后还有孙权"),
    (169851, "孙权起手先让开，再从侧面追击，五火神焰扇下前 A 收尾"),
    (170262, "两人各留在一边，看清掉落"),
    (170528, "孔明先取三十万分的珠宝盒，血赵云扫左边"),
    (171921, "等两席奖励实际入账"),
    (END, "通关回顾开始，不再输入"),
)
TRIALS = {
    165353: {
        "still": ([
            (316, 0, 0),
        ], "原地等落剑", {
            165493: both(0x54bf18d0, "站在两角，两人都开始受击", hp=(48, 36), pos1=(56, 214), pos2=(444, 214)),
            165669: both(0xaa918520, "同时刻两人各损二十九和二十", hp=(36, 21), boss=516, second_hp=415, timer=62),
        }),
        "face": ([
            (44, 288, 272), (4, 0, 0), (44, 288, 272), (4, 0, 0), (44, 288, 272),
            (4, 0, 0), (44, 288, 272), (4, 0, 0), (44, 288, 272), (4, 0, 0),
            (44, 288, 272), (4, 0, 0), (28, 288, 272),
        ], "朝场中重复方向加防御", {
            165493: both(0x3d5989ae, "原地尝试朝中间挡，没能保住血量", hp=(42, 40), pos1=(180, 214),
                         pos2=(217, 214)),
            165669: both(0xd2ef59e6, "仅重复防御输入也不能避开这一整轮", hp=(29, 20), boss=516, second_hp=415,
                         timer=62),
        }),
    },
    170262: {
        "wait": ([
            (266, 0, 0),
        ], "放着战利品不捡", {
            170528: both(0x0fd8660c, "等相同时间，八件战利品都在，尚未加分", hp=(39, 41),
                         treasure=(5000, 5000, 8000, 15000, 30000, 60000, 80000, 300000),
                         score=(40726700, 36515600), team_score=77242300),
        }),
    },
}



def read_inputs(path=LOG):
    if START != 159401 or tomb.CHECKS[START].crc != 0xadd05adb:
        raise ValueError("需要古墓补四令后的熊阵")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, tomb.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = tomb.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class FinalViewer(tomb.TombViewer):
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
        lower, upper = state.get("boss"), state.get("second_boss")
        if lower and upper:
            self._detail = (f"孙权 {lower['hp_pixels']}    曹操 {upper['hp_pixels']}    "
                            f"{label}")
        self._caption_line()


def _args(argv):
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "含前章、原地等候与重复格挡三组对照")


def main(argv=None):
    try:
        args = _args(argv)
        wei._run_lesson(args, "群雄争霸 · 双人普通通关", END, tomb.CUES[:-1] + CUES, FinalViewer,
                        play, args.compare, "双人普通结局")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
