"""大陆 M204 吴线第五章，攻正门收白虎神器，喂龟，三轮只开铁箱，双打换上天罡劈水扇。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import wu
else:
    import wu

nj, wei, mh, zh = wu.nj, wu.wei, wu.mh, wu.zh
START, END = wu.END, 110621
LOG = Path(__file__).with_name("ice.json")


def both(crc, text, hp, **fields):
    return nj.mark(crc, text, chapter=5, lives=(2, 2), hp=hp, **fields)


CHECKS = {
    93317: both(0xcc53228a, "正面攻城，两席都投 A。选完马上看刀盾兵", hp=(48, 63), votes={"A": 2, "B": 0},
                raw_chapter=7, weapon1="0x0262"),
    93441: both(0x7868bbae, "还在门前，注意身后的刀盾兵", hp=(48, 63), phase=0, herb=(1, 0)),
    94772: both(0xaf6c61d0, "血赵云补回八点，保住薤叶芸香", hp=(48, 71), herb=(1, 0), gauge=(0, 1)),
    95393: both(0x44d1488c, "双人转左，孔明先挡再下前 A，血赵云向左猛龙出闸", hp=(48, 71), gauge=(0, 1)),
    95642: both(0x31c66cb7, "孔明叠两枚铁莲花，进门前先留开格位", hp=(48, 71), lotus=(2, 0), gauge=(1, 0)),
    97083: both(0x9bd3010b, "周泰三层，孔明持赤峰剑，别丢薤叶芸香", hp=(48, 71), boss_name="周泰",
                boss_width=1056, boss=1056, herb=(1, 0)),
    97324: both(0x26fd89d8, "血赵云接地上一枚铁莲花，两席都别盲按道具键", hp=(48, 71), lotus=(0, 1),
                boss=1048),
    98156: both(0x5b14c73b, "赤峰剑下前 A 配下上 A，抓落点继续", hp=(48, 71), hits=(3, 4), boss=850),
    98912: both(0x00a3fa29, "周泰剩两层，孔明留气给后面", hp=(48, 71), boss=678),
    100928: both(0xded3571b, "进入最后一层，注意夹击", hp=(48, 71), boss=299),
    101486: both(0x491adcc5, "七连，跟随落点继续", hp=(48, 71), hits=(6, 7), boss=165),
    101861: both(0x5a834202, "血赵云确认铁莲花和三枚金珠", hp=(48, 71), gold=(0, 3), lotus=(0, 1)),
    102184: both(0x53923576, "连续投完道具后停手，检查已腾出两格", hp=(48, 71), gold=(0, 0), lotus=(0, 0),
                 used=(7, 6), boss=67),
    102810: both(0x62bead4c, "周泰归零，先看掉落", hp=(48, 71), boss=0),
    103131: both(0xca17d858, "白虎神器在场，分开接道具和鸡腿", hp=(48, 71), ground_tiger=1),
    103261: both(0x6c61f144, "孔明捡鸡腿回二十四点", hp=(72, 71), ground_tiger=1),
    103339: both(0xbff01a94, "孔明收到白虎神器，青龙神器和薤叶芸香还在", hp=(72, 71), tiger=(1, 0), blue=(1, 0),
                 herb=(1, 0)),
    103832: both(0xa9c6f486, "入城，两席还是两命", hp=(72, 71), section=3, phase=1),
    105393: both(0x7d351d1c, "孔明格挡后向左打，血赵云上移脱困", hp=(72, 71), gauge=(0, 1)),
    106610: both(0xf861831c, "阶梯处留意鹰，孔明已有一格", hp=(72, 71), gauge=(1, 1)),
    106738: both(0xd50e971e, "孔明清鹰，血赵云往上避滚火", hp=(72, 71), gauge=(0, 1)),
    107026: both(0x23bb4a9a, "孔明开盘选金珠，准备往左投", hp=(72, 71), gold=(1, 0), selected1="0x022A"),
    107467: both(0x398f0e1a, "宫门左梁前，准备右移后向上", hp=(72, 71), pos1=(398, 163), pos2=(399, 163)),
    107551: both(0x59821cfa, "看上箭头，进上方长廊", hp=(72, 71), phase=2, section=4),
    107672: both(0x5acfdf56, "见熊猫，两人向右跑，先保住龟", hp=(72, 71), herb=(1, 0)),
    107964: both(0x3bdeebc3, "1P 开盘选薤叶芸香，2P 用铁莲花清蛇", hp=(72, 71), selected1="0x021E", herb=(1, 0)),
    108174: both(0xb25c586d, "地上已清，孔明面右站稳，准备丢草", hp=(72, 71), selected1="0x021E",
                 herb=(1, 0), pos1=(268, 176)),
    108264: both(0xf73933f7, "薤叶芸香已落地，血赵云向左退，先不要按拾取", hp=(72, 71), ground_herb=1,
                 herb=(0, 0)),
    108440: both(0x6fed3ea7, "见龟向草移动，保持距离", hp=(72, 71), ground_herb=1),
    108556: both(0x7fe06ccb, "草消失，龟往右下爬，跟着它", hp=(72, 71), ground_herb=0),
    108640: both(0xfbc19579, "走下箭头，进入吊箱密室", hp=(72, 71), phase=8, section=5),
    108965: both(0x37b05498, "第一轮左上。孔明站在铁箱右边，注意相邻的固定木箱", hp=(72, 71),
                 pos1=(197, 176), chests=("first", "fixed", "fixed", "hanging", "hanging")),
    108999: both(0x5fb74814, "孔明点一下，确认第一只铁箱打开，保留木箱", hp=(72, 71),
                 chests=("fixed", "fixed", "hanging", "hanging"), score=(19763800, 15605900)),
    109338: both(0x43d449bc, "第二轮右上和左下。中间木箱不能碰", hp=(72, 71),
                 chests=("fixed", "fixed", "hanging", "lower_left", "upper_right"), pos1=(235, 152),
                 pos2=(170, 205)),
    109388: both(0x67ba1381, "两席各开一只，各加五百", hp=(72, 71), chests=("fixed", "fixed", "hanging"),
                 score=(19764300, 15606400)),
    109711: both(0xac316bc7, "第三轮左边一只，孔明向左单次普攻", hp=(72, 71),
                 chests=("fixed", "fixed", "hanging", "hanging", "third")),
    109763: both(0x7d54e8c4, "铁箱已开，木箱全部保留", hp=(72, 71),
                 chests=("fixed", "fixed", "hanging", "hanging"), score=(19764800, 15606400)),
    110004: both(0x9d387231, "珠宝盒给孔明，观察吊链升起", hp=(72, 71), score=(20064800, 15606400)),
    110218: both(0xbe3494be, "两席集中到中板，按下加跳", hp=(72, 71), pos1=(258, 207), pos2=(247, 194)),
    110315: both(0xced79970, "中央另落一只铁箱", hp=(72, 71), chests=("center", "fixed", "fixed")),
    110412: both(0x371f62de, "血赵云已打开中央铁箱", hp=(72, 71), chests=("fixed", "fixed"),
                 score=(20064800, 15606900)),
    110447: both(0xd07a0390, "天罡劈水扇落地，等孔明来拾", hp=(72, 71), ground_ice=1, weapon1="0x0262"),
    110491: both(0x6ad6b87f, "第七格收下天罡劈水扇，手持仍是赤峰剑", hp=(72, 71), ice=(1, 0), fan=(1, 0),
                 weapon1="0x0262", used=(7, 7)),
    110559: both(0xa159d6cf, "左上高亮天罡劈水扇，核对名称和席位", hp=(72, 71), panel1="items",
                 selected1="0x024D", panel_sel1=7),
    110580: both(0x8674b579, "已关盘，确认选中后才按道具键", hp=(72, 71), panel1=None, selected1="0x024D"),
    110621: both(0x6ee98d7c, "天罡劈水扇在手，赤峰剑和五火神焰扇都在包里", hp=(72, 71), weapon1="0x024D", fan=(1, 0),
                 red=(1, 0), ice=(0, 0), blue=(1, 0), tiger=(1, 0), score=(20064800, 15606900)),
}

CUES = ((START, "正门"), (97083, "周泰"), (103131, "白虎神器"), (106610, "避鹰"), (107467, "上门"),
        (108174, "薤叶芸香"), (108556, "跟龟"), (108965, "第一轮"), (109338, "第二轮"),
        (109711, "第三轮"), (110218, "中板"), (110447, "天罡劈水扇"), (END, "换装"))

GUIDE = (
    (93317, "正门路线，进门就要打兵"),
    (95642, "血赵云先补血再往左清兵，孔明保留薤叶芸香"),
    (98156, "周泰三层血，赤峰剑下前 A 和血赵云下上 A 接力"),
    (101861, "跟落点，注意别被夹在中间"),
    (102810, "用铁莲花和金珠，腾出格位"),
    (103832, "孔明拿鸡腿和白虎神器，核实青龙神器、白虎神器、薤叶芸香都在"),
    (106738, "留意滚火，贴上沿，孔明落雷术打鹰"),
    (107551, "到宫门左梁，略向右再往上走"),
    (108174, "一路到右端，清蛇，别伤乌龟和其他小动物"),
    (108556, "面右丢出薤叶芸香，等龟把草吃掉"),
    (108965, "跟到右下，进密室，确认静止的铁箱位置"),
    (108999, "第一轮孔明只开左侧铁箱"),
    (109388, "第二轮孔明右上、血赵云左下，各打一只"),
    (109763, "第三轮孔明打左边那只铁箱"),
    (110315, "等吊链升起，回到中板蹲下"),
    (110447, "血赵云开中央铁箱，孔明往前捡扇"),
    (END, "核实入袋，再开盘左上、关盘、换扇"),
)


def read_inputs(path=LOG):
    if START != 93259 or wu.CHECKS[START].crc != 0x8f4e3984:
        raise ValueError("需要孔明带着赤峰剑和薤叶芸香到吴线分路")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None):
    zh._check_options(every)
    if (g.frame != START or g.region != 0 or g.fps != 60
            or zh.crc32(g.screen()) != wu.CHECKS[START].crc):
        raise ValueError(f"需要大陆 204 双打甘宁战后的第 {START} 帧")
    return mh._advance(g, read_inputs(), CHECKS, GUIDE, END, nj._observe, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    """With --compare, check the earlier Wu ship Zhuque variants as well."""
    zh._check_options(every)
    lead = wu.play(g, preview=preview, every=every, compare=compare, checkpoint=checkpoint)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint)


class IceViewer(wu.WuViewer):
    def preview(self, g, p1mask, p2mask, label):
        if g.frame in CHECKS:
            self._force = True
        super().preview(g, p1mask, p2mask, label)

    def _refresh(self, masks, label, state):
        super()._refresh(masks, label, state)
        if self.frame <= START:
            return
        boxes = state.get("chests", ())
        if boxes:
            iron = sum(x["style"] == "iron" for x in boxes)
            self._detail = f"未开铁箱 {iron}    木箱 {len(boxes)-iron}    留住木箱"
        elif (state.get("players", {}).get(1) or {}).get("weapon_id_hint") == "0x024D":
            self._detail = "孔明手持天罡劈水扇"
        self._caption_line()


def _args(argv):
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "同时核对前一章赤峰剑的插招对照")


def main(argv=None):
    try:
        args = _args(argv)
        wei._run_lesson(args, "南郡正门与天罡劈水扇", END, wu.CUES[:-1] + CUES, IceViewer,
                        play, args.compare, "核实两席背包")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
