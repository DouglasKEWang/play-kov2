"""大陆 M204，八阵图点一下攻击，血赵云的子龙朱雀接大鹏展翅。"""
from itertools import groupby
from zipfile import BadZipFile

if __package__:
    from . import sun
else:
    import sun

nj, wei, zh = sun.nj, sun.wei, sun.zh
START, CHANGE, END = sun.START, sun.CHANGE, sun.END
CUES = tuple(pair for pair in sun.CUES if pair[0] < CHANGE) + (
    (CHANGE, "换装"), (116798, "八阵图"), (117002, "弹飞"), (117029, "子龙朱雀"),
    (117083, "补伤"), (117134, "大鹏展翅"), (117195, "十四连"), (END, "结算"),
)


def _follow(label, weapon, start, marks, omit=None):
    """Patch individual buttons in the known Sun Quan opening, preserving the other seat."""
    source = sun.CASES[weapon][0]
    actions = [(a, b) for n, a, b in source for _ in range(n)]
    if start is not None:
        for j in range(8):
            i = start - CHANGE + j
            actions[i] = actions[i][0], 8 if j < 4 else 68
    if omit:
        seat, frame, count, keep = omit
        for i in range(frame - CHANGE, frame - CHANGE + count):
            a, b = actions[i]
            actions[i] = (a & keep, b) if seat == 1 else (a, b & keep)
    rows = [(sum(1 for _ in run), *buttons) for buttons, run in groupby(actions)]
    return rows, label, marks


# Checks use the largest counter visible at that instant. Preserve all counters separately.
CASES = {
    "Plus": _follow("天罡劈水扇四次，血赵云跟大鹏展翅", "ice", 117134, {
        117134: sun._battle(0x82a5ef25, "看血赵云脚线和连击数", boss=1325,
                         hits=(5, 7), score=(20139300, 15878600), hp=(60, 71)),
        117145: sun._battle(0xfec5f073, "看血赵云脚线和连击数", boss=1314,
                         hits=(5, 9), score=(20165300, 15878600), hp=(60, 71)),
        117146: sun._battle(0x484428d6, "看血赵云脚线和连击数", boss=1313,
                         hits=(9, 10), score=(20165300, 15919800), hp=(60, 71)),
        117161: sun._battle(0xf3511240, "看血赵云脚线和连击数", boss=1298,
                         hits=(9, 11), score=(20165300, 15967000), hp=(60, 71)),
        117166: sun._battle(0x2d5d7f31, "看血赵云脚线和连击数", boss=1293,
                         hits=(11, 12), score=(20203900, 15967000), hp=(60, 71)),
        117179: sun._battle(0x24594a3a, "看血赵云脚线和连击数", boss=1280,
                         hits=(11, 13), score=(20246500, 15967000), hp=(60, 71)),
        117195: sun._battle(0x590d1350, "看血赵云脚线和连击数", boss=1264,
                         hits=(13, 14), score=(20246500, 16030200), hp=(60, 71)),
        117247: sun._battle(0x9a180786, "看血赵云脚线和连击数", boss=1212,
                         hits=(), score=(20246500, 16030200), hp=(60, 71)),
        117547: sun._battle(0x4ae6146b, "撤出后核对伤害和两席血条", boss=945,
                         hits=(), score=(20246500, 16030200), hp=(60, 71)),
    }),
    "Stock": _follow("天罡劈水扇四次，不追", "ice", None, {
        117179: sun._battle(0x382a524c, "看血赵云脚线和连击数", boss=1280,
                         hits=(11,), score=(20229500, 15878600), hp=(60, 71)),
        117547: sun._battle(0x1f40abce, "撤出后核对伤害和两席血条", boss=983,
                         hits=(), score=(20229500, 15878600), hp=(60, 71)),
    }),
    "Cast": _follow("八阵图点攻击，子龙朱雀期间不补", "ice_idle", None, {
        117098: sun._battle(0x6a2d564d, "看血赵云脚线和连击数", boss=1361,
                         hits=(4,), score=(20137500, 15878600), hp=(60, 71)),
        117547: sun._battle(0x793848fd, "撤出后核对伤害和两席血条", boss=1074,
                         hits=(), score=(20137500, 15878600), hp=(60, 71)),
    }),
    "CastPlus": _follow("不补扇，单加大鹏展翅", "ice_idle", 117134, {
        117191: sun._battle(0xd51deec0, "看血赵云脚线和连击数", boss=1268,
                         hits=(6,), score=(20137500, 15909000), hp=(60, 71)),
        117547: sun._battle(0xa3b87b84, "撤出后核对伤害和两席血条", boss=1042,
                         hits=(), score=(20137500, 15909000), hp=(60, 71)),
    }),
    "Early": _follow("大鹏展翅起手过早", "ice", 117118, {
        117179: sun._battle(0x382a524c, "看血赵云脚线和连击数", boss=1280,
                         hits=(11,), score=(20229500, 15878600), hp=(60, 71)),
        117547: sun._battle(0x1f40abce, "撤出后核对伤害和两席血条", boss=983,
                         hits=(), score=(20229500, 15878600), hp=(60, 71)),
    }),
    "Catch": _follow("迟一帧，血赵云跟上", "ice", 117119, {
        117191: sun._battle(0x9cdb416d, "看血赵云脚线和连击数", boss=1268,
                         hits=(12, 13), score=(20231700, 15995800), hp=(60, 71)),
        117547: sun._battle(0x03b67ba5, "撤出后核对伤害和两席血条", boss=954,
                         hits=(), score=(20231700, 15995800), hp=(60, 71)),
    }),
    "Late": _follow("尾端才按，观察撤退", "ice", 117139, {
        117191: sun._battle(0x56976589, "看血赵云脚线和连击数", boss=1268,
                         hits=(9, 11), score=(20165300, 15967000), hp=(60, 71)),
        117547: sun._battle(0xb072c4bd, "撤出后核对伤害和两席血条", boss=986,
                         hits=(), score=(20165300, 15967000), hp=(60, 71)),
    }),
    "Delay": _follow("退到下方再按，已经接不到", "ice", 117213, {
        117179: sun._battle(0x382a524c, "看血赵云脚线和连击数", boss=1280,
                         hits=(11,), score=(20229500, 15878600), hp=(60, 71)),
        117547: sun._battle(0x1f40abce, "撤出后核对伤害和两席血条", boss=983,
                         hits=(), score=(20229500, 15878600), hp=(60, 71)),
    }),
    "Red": _follow("赤峰剑四次，不追", "red", None, {
        117179: sun._battle(0x81e25287, "看血赵云脚线和连击数", boss=1278,
                         hits=(10,), score=(20199900, 15878600), hp=(60, 71)),
        117547: sun._battle(0xeff7ead0, "撤出后核对伤害和两席血条", boss=975,
                         hits=(), score=(20199900, 15878600), hp=(60, 71)),
    }),
    "RedPlus": _follow("赤峰剑四次再追", "red", 117134, {
        117191: sun._battle(0xfa74e28c, "看血赵云脚线和连击数", boss=1266,
                         hits=(11, 12), score=(20217300, 15963400), hp=(60, 71)),
        117547: sun._battle(0xa658f918, "撤出后核对伤害和两席血条", boss=948,
                         hits=(), score=(20217300, 15963400), hp=(60, 71)),
    }),
    "Fire": _follow("五火神焰扇下前攻，不追", "guard", None, {
        117158: sun._battle(0x24a1bbde, "看血赵云脚线和连击数", boss=1292,
                         hits=(11,), score=(20248700, 15939800), hp=(60, 71)),
        117547: sun._battle(0x05511ffd, "撤出后核对伤害和两席血条", boss=994,
                         hits=(), score=(20248700, 15939800), hp=(60, 71)),
    }),
    "FirePlus": _follow("五火神焰扇补招再追，看孔明失血", "guard", 117134, {
        117195: sun._battle(0x68522fc8, "看血赵云脚线和连击数", boss=1255,
                         hits=(12,), score=(20177900, 16079400), hp=(60, 71)),
        117547: sun._battle(0x8fd06cc9, "撤出后核对伤害和两席血条", boss=974,
                         hits=(), score=(20177900, 16079400), hp=(47, 71)),
    }),
    "NoCast": _follow("保留八阵图和大鹏展翅，取消子龙朱雀", "ice", 117134, {
        117179: sun._battle(0x026fdace, "看血赵云脚线和连击数", boss=1317,
                         hits=(7,), score=(20139900, 15817400), hp=(60, 71)),
        117547: sun._battle(0x4be0ec9e, "撤出后核对伤害和两席血条", boss=1294,
                         hits=(), score=(20139900, 15817400), hp=(52, 57)),
    }, omit=(2, 117029, 8, 0)),
    "NoArray": _follow("只删孔明八阵图", "ice", 117134, {
        117547: sun._battle(0x14a23424, "撤出后核对伤害和两席血条", boss=1392,
                         hits=(), score=(20137500, 15817400), hp=(32, 17)),
    }, omit=(1, 116798, 8, 0)),
    "Solo": _follow("血赵云单独出子龙朱雀", "ice", None, {
        117547: sun._battle(0x1af7e4a7, "撤出后核对伤害和两席血条", boss=1408,
                         hits=(), score=(20137500, 15817400), hp=(19, 43)),
    }, omit=(1, 116798, 349, 0)),
    "NoTap": _follow("孔明向左但不点攻击", "ice", 117134, {
        117002: sun._battle(0x6a7fda10, "孔明点攻击前核对位置", boss=1408,
                         hits=(), score=(20137500, 15817400), hp=(60, 71)),
        117134: sun._battle(0xaa675450, "看血赵云脚线和连击数", boss=1339,
                         hits=(), score=(20137500, 15817400), hp=(60, 71)),
        117191: sun._battle(0xd706db70, "看血赵云脚线和连击数", boss=1282,
                         hits=(4, 5), score=(20138100, 15832600), hp=(60, 71)),
        117547: sun._battle(0xc779a0b6, "撤出后核对伤害和两席血条", boss=1256,
                         hits=(), score=(20138100, 15832600), hp=(60, 71)),
    }, omit=(1, 117002, 4, 16)),
    "NoLeftTap": _follow("孔明左和攻击都松开", "ice", 117134, {
        117002: sun._battle(0x6a7fda10, "孔明点攻击前核对位置", boss=1408,
                         hits=(), score=(20137500, 15817400), hp=(60, 71)),
        117134: sun._battle(0xa7bfc2e5, "看血赵云脚线和连击数", boss=1339,
                         hits=(), score=(20137500, 15817400), hp=(60, 71)),
        117191: sun._battle(0x648e1f36, "看血赵云脚线和连击数", boss=1282,
                         hits=(4, 5), score=(20138100, 15832600), hp=(60, 71)),
        117547: sun._battle(0xc779a0b6, "撤出后核对伤害和两席血条", boss=1256,
                         hits=(), score=(20138100, 15832600), hp=(60, 71)),
    }, omit=(1, 117002, 4, 0)),
    "At132": _follow("早一帧，留意血赵云反伤", "ice", 117132, {
        117179: sun._battle(0xcbebd460, "看血赵云脚线和连击数", boss=1280,
                         hits=(11, 12), score=(20211300, 15963400), hp=(60, 71)),
        117547: sun._battle(0x2aede858, "撤出后核对伤害和两席血条", boss=965,
                         hits=(), score=(20211300, 15963400), hp=(60, 54)),
    }),
    "First": _follow("提前一帧，依旧安全", "ice", 117133, {
        117195: sun._battle(0x590d1350, "看血赵云脚线和连击数", boss=1264,
                         hits=(13, 14), score=(20246500, 16030200), hp=(60, 71)),
        117547: sun._battle(0x4ae6146b, "撤出后核对伤害和两席血条", boss=945,
                         hits=(), score=(20246500, 16030200), hp=(60, 71)),
    }),
    "At135": _follow("延迟一帧", "ice", 117135, {
        117206: sun._battle(0x9f57c16f, "看血赵云脚线和连击数", boss=1253,
                         hits=(13, 14), score=(20246500, 16030200), hp=(60, 71)),
        117547: sun._battle(0xc5443bff, "撤出后核对伤害和两席血条", boss=945,
                         hits=(), score=(20246500, 16030200), hp=(60, 71)),
    }),
    "At136": _follow("延迟两帧", "ice", 117136, {
        117206: sun._battle(0x9f57c16f, "看血赵云脚线和连击数", boss=1253,
                         hits=(13, 14), score=(20246500, 16030200), hp=(60, 71)),
        117547: sun._battle(0xc5443bff, "撤出后核对伤害和两席血条", boss=945,
                         hits=(), score=(20246500, 16030200), hp=(60, 71)),
    }),
    "At137": _follow("延迟三帧，十四连后受伤", "ice", 117137, {
        117206: sun._battle(0x351f8d84, "看血赵云脚线和连击数", boss=1253,
                         hits=(13, 14), score=(20246500, 16030200), hp=(60, 71)),
        117547: sun._battle(0x39be339a, "撤出后核对伤害和两席血条", boss=945,
                         hits=(), score=(20246500, 16030200), hp=(45, 54)),
    }),
    "Six": _follow("延迟四帧，十四连后受伤", "ice", 117138, {
        117206: sun._battle(0x351f8d84, "看血赵云脚线和连击数", boss=1253,
                         hits=(13, 14), score=(20246500, 16030200), hp=(60, 71)),
        117547: sun._battle(0x39be339a, "撤出后核对伤害和两席血条", boss=945,
                         hits=(), score=(20246500, 16030200), hp=(45, 54)),
    }),
}


def _guide(label):
    return ((116280, label), (116798, "看阵法和两席剩余气量"), (117002, "确认浮空后点一次攻击"),
            (117029, "看子龙朱雀起手"), (117083, "孔明的补招要在子龙朱雀伤害中"),
            (117134, label), (117147, "一起脱离，留意撤退时受伤"),
            (END, label + "，复核最终血条和分数"))


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    if (g.frame != START or g.region != 0 or g.fps != 60
            or zh.crc32(g.screen()) != sun.ice.CHECKS[START].crc):
        raise ValueError(f"需要大陆 204 双打正门拿到天罡劈水扇的第 {START} 帧")
    events = sun.mh._advance(g, sun.read_inputs(), sun.CHECKS, sun.GUIDE, CHANGE,
                             nj._observe, preview, every, checkpoint)

    def capture(game, point):
        events.append(point)
        if checkpoint:
            checkpoint(game, point.copy())

    if compare:
        for name, (rows, label, checks) in CASES.items():
            if name != "Plus":
                nj._trial(g, rows, checks, name, _guide(label), preview, every, capture)
    rows, label, checks = CASES["Plus"]
    return events + sun.mh._advance(g, rows, checks, _guide(label), END, nj._observe,
                                   preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    lead = sun.ice.play(g, preview=preview, every=every, compare=compare, checkpoint=checkpoint)
    return lead + resume(g, preview=preview, every=every, compare=compare, checkpoint=checkpoint)


class PhoenixViewer(sun.SunViewer):
    def preview(self, g, p1mask, p2mask, label):
        if g.frame in CASES["Plus"][2]:
            self._force = True
        super().preview(g, p1mask, p2mask, label)


def main(argv=None):
    try:
        args = wei._lesson_args(argv, __doc__, CHANGE, END, "--compare", "比较起手、换扇、追击时机和撤退")
        wei._run_lesson(args, "孙权 · 子龙朱雀追大鹏展翅", END, CUES, PhoenixViewer,
                        play, args.compare, "血赵云接大鹏展翅，双人撤出")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
