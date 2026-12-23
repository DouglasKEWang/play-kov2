"""大陆 M204 华容道，程昱、曹操接战。核对自用神龙古水、躲落剑和竖牌补令。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, yiling
else:
    import continuation, yiling

nj, wei, mh, zh = yiling.nj, yiling.wei, yiling.mh, yiling.zh
both = yiling.pair
START, END = yiling.WAGON.end, 133012
LOG = Path(__file__).with_name("huarong.json")

CHECKS = {
    111018: both(0x290b287c, "马车尾声，两席核对神龙古水、吴子兵法和分数", hp=(54, 98), water=(1, 0),
                 book=(0, 2), score=(21810000, 13940100)),
    111327: nj.mark(0xe3e27f19, "华容道淡入中，等血条亮起再读", chapter=5, section=5, phase=4,
                    water=(1, 0), selected1="0x021B"),
    112274: both(0xe2d39bf3, "先退半步避地火，两人都没掉血", hp=(54, 98), gauge=(0, 0)),
    114643: both(0x23b6d7a8, "换线打骑兵，留出两侧退路", hp=(54, 98), gauge=(1, 1)),
    115471: both(0x9f057649, "注意左面的长兵，孔明别误按D", hp=(54, 98), water=(1, 0), selected1="0x021B"),
    115744: both(0x8b356c61, "先清伏兵，准备打程昱", hp=(54, 98), gauge=(1, 1)),
    116237: both(0xed459a75, "确认程昱本体和两层血，提防木人", hp=(52, 96), boss_name="程昱",
                 boss_width=704, boss=704, gauge=(1, 1)),
    116625: both(0x7182a740, "两席气空，孔明留有张辽掉的一瓶", hp=(52, 96), boss=593, water=(1, 0),
                 gauge=(0, 0), selected1="0x021B"),
    116891: both(0x0ba27011, "只喝一次，孔明气满五格，背包少一格", hp=(52, 96), boss=593, water=(0, 0),
                 gauge=(5, 0), used=(5, 5)),
    117611: both(0x754eaefe, "零散攻击后等气条更新", hp=(52, 96), boss=425, gauge=(4, 0)),
    118619: both(0x3b5aba28, "控场后气已耗尽，别再按道具键", hp=(52, 96), boss=255, gauge=(0, 0),
                 water=(0, 0)),
    119955: both(0xe1b5c6e4, "程昱只剩一小截，先看各人分数", hp=(52, 68), boss=87,
                 score=(21918000, 14144300)),
    121385: both(0x95ba77ec, "收尾前先看队友的血", hp=(52, 68), boss=11),
    121812: both(0x06e80854, "程昱求饶，别把空血条当成已经拿令", hp=(52, 68), boss=0,
                 score=(21921900, 14144300)),
    122137: both(0xcb6c7dd8, "程昱和曹操两条血同时可见", hp=(51, 67), boss=0, second_name="曹操",
                 second_hp=1056, second_width=1056),
    122339: both(0x1c89271c, "曹操在上方血条，先看食物和道具位置", hp=(51, 67), second_hp=1056),
    122419: both(0x833a9173, "孔明回血三十四点，捡道家法典", hp=(85, 67), used=(6, 6), second_hp=1056),
    122537: both(0xf54f98c7, "用掉道家法典，核对物品格和曹操血条", hp=(85, 67), used=(5, 6), second_hp=1028),
    123588: both(0x920e9d75, "两人避开同线，留意回身攻击", hp=(85, 67), second_hp=954),
    124639: both(0xc96e3a75, "血赵云消耗朱雀神器，徐晃仍有一次", hp=(85, 67), vermilion=(0, 0), xu=(0, 1),
                 second_hp=847),
    125583: both(0x008ea72d, "孔明手里还有牛金", hp=(85, 67), niu=(1, 0), second_hp=718),
    125741: both(0x7ad43b41, "孔明变成牛金，计数归零", hp=(85, 67), niu=(0, 0), form1="牛金",
                 second_hp=718),
    126932: both(0x365f635c, "曹操落剑前两席都贴下沿", hp=(85, 67), pos1=(275, 220), pos2=(239, 220),
                 form1=None, second_hp=514),
    127007: both(0x6394cfa3, "孔明上移，血赵云向左撤，均未损血", hp=(85, 67), second_hp=514),
    127820: both(0xf7123bc6, "被压左边时同时向上脱离", hp=(75, 47), pos1=(36, 144), pos2=(34, 144),
                 second_hp=372),
    127910: both(0x24497a21, "血赵云用玄武神器，确认道具自动跳回吴子兵法", hp=(75, 47), selected2="0x0226",
                 used=(5, 3), second_hp=372),
    128468: both(0x83a5c0db, "看到大范围起手，先向上撤开", hp=(75, 47), second_hp=320),
    129881: both(0x49d6ce6c, "曹操还剩一百三十一，别挤在右边挨打", hp=(65, 37), second_hp=131, timer=21),
    130220: both(0x09afe1c0, "追到左侧，留意消失后的落剑", hp=(65, 37), second_hp=77, timer=17),
    130457: both(0xf59a0aa9, "曹操抬手，不能长按格挡赌这一轮", hp=(65, 37), second_hp=77),
    131078: both(0x6152c1c6, "还剩三十五，两人都保留两命", hp=(47, 27), second_hp=35),
    131530: both(0xb04179f1, "倒计时只剩四秒，最后一轮", hp=(47, 27), second_hp=13, timer=4),
    131643: both(0xd2c6e07e, "曹操血条空了，落剑还没结束", hp=(47, 27), second_hp=0),
    131927: both(0xa105b521, "避完余下落剑才等对白，核对两人血量", hp=(47, 27), second_hp=0,
                 prompt="dialogue"),
    132828: both(0x91d04265, "留意战利品中的白色竖牌，三枚令都已经用空", hp=(47, 27), dun=(0, 0),
                 he=(0, 0), niu=(0, 0), xu=(0, 1), refill=1, used=(5, 3)),
    132871: both(0xa2be9acb, "白牌仍在地上，先看个人持有数", hp=(47, 27), refill=1, dun=(0, 0), he=(0, 0),
                 niu=(0, 0), xu=(0, 1)),
    132882: both(0x155bb8aa, "三枚令全加一次，队友的徐晃次数不变", hp=(47, 27), refill=0, dun=(1, 0),
                 he=(1, 0), niu=(1, 0), xu=(0, 1), used=(5, 3)),
    132932: both(0x40893431, "孔明另捡兵策，血赵云拿分数", hp=(47, 27), used=(6, 3),
                 score=(21987500, 14545700)),
    133012: both(0x99360622, "血赵云再拿金珠，核对两席余量与装备", hp=(47, 27), gold=(0, 1), used=(6, 4),
                 xu=(0, 1), niu=(1, 0), lamp=(1, 0), armor=("0x026B", "0x026C"),
                 score=(21987500, 14545700)),
}
CUES = ((START, "车后"), (116237, "程昱"), (116625, "神龙古水"), (121812, "求饶"),
        (122137, "曹操"), (125741, "牛金"), (126932, "落剑"), (131530, "最后四秒"),
        (132828, "竖牌"), (END, "分装"))
GUIDE = (
    (115744, "护车后清骑兵，左右来敌先避一侧"),
    (116625, "程昱有木人掩护，先找本体"),
    (116891, "孔明用掉张辽的神龙古水，血赵云守住右边"),
    (121520, "别追着木人出招，看清程昱的方向"),
    (122137, "切换血条，注意各自的分数和曹操第一击"),
    (122537, "先回血，再用道家法典，留徐晃给下一章"),
    (125741, "副手用神器，孔明换牛金"),
    (127007, "曹操抬手再落剑，孔明上移，血赵云往左跑"),
    (131643, "留出撤退路线，一边避剑一边压最后的血条"),
    (131927, "血条空了仍要躲余下的剑"),
    (132882, "孔明有三枚零次令，优先接竖牌"),
    (END, "看三枚令各自的次数，金珠交给血赵云"),
)


TRIALS = {
    126932: {
        "stand": ([(75, 0, 0)], "剑落时不动", {
            127007: both(0xa00e0a14, "同位置停步，两席各掉十点血", hp=(75, 57), second_hp=514),
        }),
    },
    131643: {
        "late": ([(284, 0, 0)], "曹操血条空了就停下", {
            131927: both(0x4baddf45, "原地等待，双方仍然各掉十点血", hp=(37, 17),
                         second_hp=0, prompt="dialogue"),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 110932 or yiling.WAGON.checks[START].crc != 0xae544490:
        raise ValueError("需要江陵道张辽战后的神龙古水和三枚令")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, yiling.WAGON.checks[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = yiling.play(g, "wagon", preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class HuarongViewer(yiling.RouteViewer):
    checks = CHECKS

    def preview(self, g, p1mask, p2mask, label):
        if g.frame in CHECKS:
            self._force = True
        super().preview(g, p1mask, p2mask, label)

    def _refresh(self, masks, label, state):
        super()._refresh(masks, label, state)
        if self.frame <= START:
            return
        second = state.get("second_boss")
        if second:
            self._detail = f"上方血条 {second['name']}    {second['hp_pixels']} / {second['hp_width']}"
        elif any(v["kind"] == "seal_refill" for v in state.get("drops", ())):
            self._detail = "军令状在地上，先数谁的令牌多"
        self._caption_line()


def _args(argv):
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "在看到落剑和曹操空血时各做一次停步对照")


def main(argv=None):
    try:
        args = _args(argv)
        wei._run_lesson(args, "华容道 · 躲剑与补令", END, yiling.WAGON.cues[:-1] + CUES, HuarongViewer,
                        play, args.compare, "检查令牌次数")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
