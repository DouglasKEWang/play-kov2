"""大陆 M204 第六章。油江神龙古水打左慈，血赵云借出零次徐晃令，孔明满包一次补四令。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, raft
else:
    import continuation, raft

nj, wei, zh = raft.nj, raft.wei, raft.zh
both = raft.mengyou.both
START, END = raft.END, 159401
LOG = Path(__file__).with_name("tomb.json")

CHECKS = {
    151079: both(0x5a8767ed, "开场两席先往左上挪开滚锤", hp=(37, 62), pos1=(32, 152), pos2=(34, 152),
                 timer=98),
    151128: both(0x1ec5ed46, "看到蛇后再转向，别挤到画面最右", hp=(37, 62), pos1=(37, 152), pos2=(38, 152)),
    151297: both(0xedddd684, "孔明用下前攻击清路，地上出现薤叶芸香", hp=(37, 62), ground_herb=1, gauge=(1, 1)),
    151705: both(0x78010acf, "薤叶芸香给仍有位置的血赵云", hp=(37, 62), herb=(1, 1), used=(8, 7)),
    152242: both(0x12a2e3cb, "石像放电前先沿上沿走", hp=(37, 62), pos1=(290, 161), pos2=(247, 162)),
    152799: both(0xa276f2e0, "对付蓝蝎，别在电线上停步", hp=(37, 62), section=5,
                 score=(38280300, 36251400)),
    153057: both(0x06703d78, "桶怪滚来，孔明可用左右跳", hp=(37, 62), gauge=(1, 1), pos1=(415, 216)),
    153220: both(0xade60208, "雷停后两人沿上沿分开", hp=(37, 62), hits=(), gauge=(0, 1)),
    153792: both(0x7b88798c, "确认铁莲花，保持面右", hp=(37, 62), selected1="0x022D", water=(1, 0),
                 lotus=(1, 0)),
    153866: both(0x2c586bb8, "右边桶怪靠近后再投", hp=(37, 62), selected1="0x022D", gauge=(0, 1)),
    153947: both(0xc13e586d, "看清铁莲花已用掉和自动换位后的道具", hp=(37, 62), selected1="0x0230",
                 lotus=(0, 0), score=(38346900, 36251400)),
    154108: both(0x63703b8c, "一人取分一人等，准备冲跳", hp=(37, 62), pos1=(358, 152), pos2=(418, 152),
                 treasure=()),
    154231: both(0x580c648f, "先让孔明跳过铁锤，别连按攻击", hp=(37, 62), pos1=(417, 152), pos2=(128, 152)),
    154472: both(0x7096234a, "血赵云等下一次空隙，往右冲跳", hp=(37, 62), pos1=(417, 152), pos2=(135, 152)),
    154705: both(0x90635faf, "两人向右下让开电击", hp=(37, 62), pos1=(292, 175), pos2=(262, 214)),
    155405: both(0x4f484317, "确认还带着油江的水，先别开将令", hp=(37, 62), water=(1, 0), gauge=(0, 0),
                 used=(8, 7)),
    155675: both(0x62cefe94, "左慈骑鹤，第一只桶怪也在场", hp=(37, 62), boss=704, boss_name="左慈",
                 boss_width=704, actor=2, timer=98),
    155708: both(0x91eed2a8, "盘面左侧是神龙古水，盘未关不能喝", hp=(37, 62), panel1="items", panel_sel1=4,
                 selected1="0x021B", can_drink1=False),
    155731: both(0x81f3d820, "选中一瓶神龙古水，关盘后按一次道具键", hp=(37, 62), selected1="0x021B",
                 can_drink1=True, water=(1, 0), gauge=(0, 0)),
    155743: both(0x203565ab, "已到五整格，自动切回夏侯惇，不连按", hp=(37, 62), gauge=(5, 0), water=(0, 0),
                 selected1="0x0230", can_drink1=False),
    155799: both(0xd86fa753, "左慈还满血，先处理地面干扰", hp=(37, 62), boss=704, gauge=(5, 0)),
    155831: both(0x4faaf607, "换回牛金作备用，等他降下来", hp=(37, 62), panel_sel1=3, selected1="0x0234",
                 niu=(2, 0)),
    155918: both(0xd66aa023, "孔明左右跳打左慈兼清场", hp=(37, 62), boss=704, timer=96, gauge=(5, 0)),
    156065: both(0x15b9d5ab, "第一发后检查血条，别原地连续开招", hp=(37, 62), boss=639, gauge=(4, 0)),
    156238: both(0x085e78ac, "左慈飞低，孔明跳击，血赵云下上攻击", hp=(37, 62), boss=639, pos1=(412, 176),
                 pos2=(415, 176)),
    156474: both(0x54c69185, "跟着飞行方向转身，再试空中攻击", hp=(37, 62), boss=569, gauge=(4, 0),
                 actor=2),
    157118: both(0xc19efc9c, "只在首领降到可打高度时出手", hp=(37, 62), boss=473, timer=84, gauge=(4, 0)),
    157264: both(0x4acd45ed, "再用落雷术，血赵云等低点", hp=(37, 62), boss=398, gauge=(4, 0)),
    157410: both(0x750e8f55, "左慈只剩一层，别换掉身上的灯", hp=(37, 62), boss=333, gauge=(3, 0),
                 lamp=(2, 0)),
    157702: both(0x54577c85, "压到最后一段，转回跳攻", hp=(37, 62), boss=189, gauge=(1, 0)),
    157994: both(0x4f975cf4, "再看血条，不能凭退屏认定击破", hp=(37, 62), boss=64, timer=75),
    158286: both(0x1b73f715, "血条空，双方血量保持不变", hp=(37, 62), boss=0, timer=72, niu=(2, 0)),
    158460: both(0xa85af62b, "等军令状落地，暂时都不拾取", hp=(37, 62), refill=1, spent2=((3, "0x0231"),),
                 used=(7, 7)),
    158472: both(0xcd6c405f, "血赵云开盘，徐晃零次仍占第三格", hp=(37, 62), spent2=((3, "0x0231"),),
                 ready_xu=False, used=(7, 7)),
    158504: both(0x265cc5b8, "选中右边灰令，别误选真·方天画戟", hp=(37, 62), panel2="items",
                 spent2=((3, "0x0231"),), halberd=(0, 1)),
    158537: both(0xd912638e, "关盘后朝左交令，孔明在左边等", hp=(37, 62), panel2=None,
                 spent2=((3, "0x0231"),)),
    158597: both(0x551a03e7, "灰徐晃令在地上，尚不可召唤", hp=(37, 62), spent_xu=1, ground_xu=0,
                 used=(7, 6), refill=1),
    158635: both(0x81b732c2, "孔明先接将令，别碰左边的军令状", hp=(37, 62), pos1=(226, 147), spent_xu=1),
    158661: both(0x46589ed1, "第八格装着零次徐晃，满包也可吃军令状", hp=(37, 62), spent1=((8, "0x0231"),),
                 used=(8, 6), refill=1),
    158711: both(0x82f75523, "开盘核对左上灰令，保留选中", hp=(37, 62), exhausted1=((8, "0x0231"),),
                 panel_sel1=7, spent1=((8, "0x0231"),)),
    158783: both(0x8a1ad381, "先确认四枚将令的余次，再按攻击", hp=(37, 62), dun=(1, 0), he=(2, 0),
                 niu=(2, 0), xu=(0, 0), refill=1),
    158816: both(0x6eaba78c, "一张军令状同时补四枚，检查已选徐晃", hp=(37, 62), dun=(2, 0), he=(3, 0),
                 niu=(3, 0), xu=(1, 0), selected1="0x0231", refill=0, used=(8, 6)),
    158830: both(0x9157448e, "孔明转向右，准备把徐晃还给血赵云", hp=(37, 62), selected1="0x0231",
                 pos1=(148, 158), pos2=(296, 180)),
    158893: both(0xf6c1ba19, "右边亮令是补过的徐晃，等血赵云来接", hp=(37, 62), ground_xu=1, spent_xu=0,
                 xu=(0, 0)),
    158975: both(0x82aaed53, "孔明吃包子，血赵云还没捡到将令", hp=(75, 62), ground_xu=1, xu=(0, 0),
                 score=(38395900, 36389200)),
    159020: both(0x66c7554f, "血赵云上移再拾取，确认两人原有装备", hp=(75, 62), xu=(0, 1), niu=(3, 0),
                 armor=("0x026F", "0x026C"), halberd=(0, 1), used=(7, 7)),
    159107: both(0x2525bb42, "检查铁莲花和烟雾弹，收好再前进", hp=(75, 62), lotus=(2, 0), smoke=(0, 2),
                 lamp=(2, 0), xu=(0, 1), niu=(3, 0)),
    159401: both(0xadd05adb, "熊阵开始，保留一格气和三次牛金", hp=(75, 62), phase=8, section=8,
                 gauge=(1, 0), niu=(3, 0), team_score=74815100),
}
CUES = ((START, "滚锤"), (151297, "薤叶芸香"), (153057, "桶怪"), (154108, "冲跳"),
        (155675, "神龙古水"), (155918, "左慈"), (156238, "对空"), (158286, "战后"),
        (158504, "借灰令"), (158711, "满八格"), (158816, "补四令"),
        (158893, "还徐晃"), (END, "熊阵"))
GUIDE = (
    (151297, "先往左上，滚锤过去后孔明下前攻击清蛇"),
    (152799, "血赵云可捡薤叶芸香，沿上沿穿过放电石像"),
    (153866, "遇桶怪，落雷术清场，再选铁莲花"),
    (154705, "孔明先冲跳，血赵云等第二个空隙跟上"),
    (155675, "留意电线，沿斜线绕开"),
    (155799, "神龙古水关盘后按一次 D，别连按"),
    (156238, "落雷术同时清桶怪和打左慈"),
    (158286, "孔明跳攻、血赵云下上攻击，落雷术等能同时命中再出"),
    (158597, "先别拾军令状，血赵云选灰徐晃，关盘后向左 B+C"),
    (158711, "孔明先接灰令，盘面左上确认零次"),
    (158816, "满八格也能吃军令状，四枚将令分别加一"),
    (158975, "把补好的徐晃令朝右交回，孔明吃包子"),
    (END, "血赵云上移接令，再确认各人的道具"),
)
TRIALS = {}


def read_inputs(path=LOG):
    if START != 150949 or raft.CHECKS[START].crc != 0x4c15cecc:
        raise ValueError("需要油江战后带一瓶神龙古水")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, raft.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = raft.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class TombViewer(raft.RaftViewer):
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
        if any(v.get("kind") == "spent_seal" for v in state.get("drops", ())):
            self._detail = "左边是军令状，先让孔明接灰色徐晃令"
        elif any(v.get("item_id") == nj.XU for v in state.get("drops", ())):
            self._detail = "已归还徐晃，等血赵云上移捡起亮令"
        self._caption_line()


def _args(argv):
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "同时重看岸边掉落、补令取舍和避剑")


def main(argv=None):
    try:
        args = _args(argv)
        wei._run_lesson(args, "古墓 · 换令", END, raft.CUES[:-1] + CUES, TombViewer,
                        play, args.compare, "抵达熊阵")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
