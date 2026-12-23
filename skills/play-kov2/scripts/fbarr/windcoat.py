"""大陆 M204，吴线南郡城后，过长廊取风神袍并量步速。"""
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import continuation, lumeng
else:
    import continuation, lumeng

nj, wei, zh = lumeng.nj, lumeng.wei, lumeng.zh
START, END = lumeng.END, 115930
LOG = Path(__file__).with_name("windcoat.json")
def both(crc, text, *, chapter=5, **fields):
    return nj.mark(crc, text, chapter=chapter, lives=(2, 2), **fields)

CHECKS = {
    110239: both(0x2c27a3e4, "普通孔明先走，血赵云右上对准台阶", hp=(48, 63), timer=5, pos1=(208, 200),
                 pos2=(331, 195)),
    110256: both(0x2087cb51, "血赵云改为持续向上，别留在台阶外侧", hp=(48, 63), pos2=(315, 179), timer=5),
    110284: both(0x14798c94, "看两人是否跨过楼梯的位置", hp=(48, 63), pos1=(279, 181), pos2=(283, 138),
                 timer=4),
    110385: nj.mark(0xa024dd01, "等待换景，先看画面"),
    110465: both(0xf6832a79, "已进长廊，倒数重置为九十九", hp=(48, 63), timer=99,
                 score=(20033500, 15973500)),
    111425: both(0xed1929bb, "两人错开纵向，保留神龙古水", hp=(48, 63), water=(0, 1), pos1=(42, 182),
                 pos2=(163, 171)),
    113229: both(0x50f5ade6, "先清堵路敌人，边界有电", hp=(48, 63), timer=72),
    114355: both(0x60362c72, "看两人血量和道具数量，别误用神龙古水", hp=(48, 63), water=(0, 1),
                 armor=("0x026B", "0x0277"), timer=96),
    115139: both(0x22456285, "黄盖战开始，避开火圈，准备第一次冲撞", hp=(48, 63),
                 armor=("0x026B", "0x0277"), gauge=(2, 2)),
    115277: both(0x0074052b, "血赵云接近后右、松、右，最后加攻击", hp=(48, 63), pos2=(423, 177)),
    115293: both(0xf488ccf6, "血赵云朝右冲撞，核对黄盖初始血量", hp=(48, 63), boss_name="黄盖", boss=1056),
    115306: both(0x08707bcf, "第一下造成扣血，暂未掉风神袍", hp=(48, 63), boss=1049, armor_drop=None),
    115610: both(0x3b61258b, "普通孔明向左找第二次冲撞的起点", hp=(48, 63), boss=1005, pos1=(295, 147),
                 pos2=(174, 147)),
    115624: both(0x51deb8cc, "普通孔明左、松、左，再加攻击", hp=(48, 63), pos1=(281, 167)),
    115637: both(0xb75ff356, "普通孔明冲撞，血赵云向右让出位置", hp=(48, 63), boss=1005, armor_drop=None),
    115665: both(0xc5f8efaa, "血赵云向左准备第三次冲撞", hp=(48, 63), pos2=(295, 168), boss=995),
    115679: both(0xc90cec72, "血赵云面左加攻击，先等风神袍落下", hp=(48, 63), boss=995, armor_drop=None),
    115685: both(0x60e889fe, "地上首次出现风神袍，先看位置", hp=(48, 63), boss=995, armor_drop="0x027A",
                 armor_xy=(126, 176)),
    115725: both(0x1a678aeb, "风神袍在左侧，别把冲刺全算成有效冲撞", hp=(48, 63), boss=983,
                 armor_drop="0x027A", armor_xy=(128, 176)),
    115814: both(0xa7f1fac3, "血赵云下移接近，普通孔明用落雷术掩护", hp=(48, 63), boss=968,
                 armor_drop="0x027A", armor_xy=(155, 176)),
    115841: both(0xc79ab912, "血赵云穿上风神袍，地上改为反刃甲", hp=(48, 63), armor=("0x026B", "0x027A"),
                 armor_drop="0x0277", armor_xy=(158, 176)),
    115873: both(0xea3f5307, "神龙古水仍在，检查换下的旧甲", hp=(48, 63), armor=("0x026B", "0x027A"),
                 armor_drop="0x0277", used=(7, 8), water=(0, 1)),
    115907: both(0x2f53c4ac, "血赵云调整步距，注意边缘火圈", hp=(48, 63), armor=("0x026B", "0x027A"),
                 boss=968),
    115930: both(0x2e7b3742, "黄盖还剩九百六十八，留神龙古水给血赵云", hp=(48, 63),
                 armor=("0x026B", "0x027A"), water=(0, 1), boss=968, timer=90, team_score=36150100),
}
CUES = (
    (START, "台阶"),
    (110465, "长廊"),
    (115139, "黄盖"),
    (115293, "血赵云"),
    (115637, "普通孔明"),
    (115679, "血赵云"),
    (115685, "风神袍"),
    (115814, "拾取"),
    (END, "继续打黄盖"),
)
GUIDE = (
    (START, "血赵云右上十七帧再按上"),
    (110465, "长廊计时九十九秒"),
    (115139, "火圈之外接近，先找冲撞"),
    (115277, "血赵云面右冲撞"),
    (115624, "普通孔明面左冲撞"),
    (115665, "血赵云面左冲撞"),
    (115685, "确认紫袍掉落再接近"),
    (115814, "普通孔明掩护，血赵云换甲"),
    (115873, "已穿风神袍，别捡回反刃甲"),
    (END, "余一瓶神龙古水，留给血赵云"),
)
TRIALS = {
    110212: {
        "stairs": ([
            (4, 256, 0), (6, 0, 0), (4, 32, 0), (4, 0, 0), (9, 32, 0),
            (29, 32, 4), (119, 4, 4), (24, 0, 4), (54, 0, 0),
        ], "只删血赵云靠向台阶的右方向", {
            110465: nj.mark(0x51b83bfe, "还有两秒，尚未成功换景"),
        }),
    },
    115139: {
        "one": ([
            (52, 4, 4), (4, 16, 4), (4, 160, 4), (1, 0, 4), (20, 0, 8),
            (4, 0, 32), (4, 0, 0), (13, 0, 32), (4, 0, 96), (32, 0, 0),
            (4, 0, 32), (4, 0, 0), (12, 0, 32), (31, 0, 0), (4, 0, 32),
            (4, 0, 0), (6, 0, 32), (4, 0, 96), (50, 0, 0), (9, 32, 4),
            (4, 16, 4), (4, 160, 4), (13, 0, 4), (4, 0, 16), (4, 0, 0),
            (9, 0, 16), (4, 0, 80), (51, 0, 0), (36, 32, 272), (7, 32, 0),
            (21, 32, 272), (23, 288, 272), (25, 288, 0), (14, 8, 8), (1, 16, 8),
            (3, 16, 32), (1, 0, 32), (3, 0, 0), (1, 16, 0), (4, 16, 32),
            (1, 80, 32), (3, 80, 96), (1, 0, 96), (21, 0, 0), (2, 32, 0),
            (2, 32, 16), (2, 0, 16), (2, 0, 0), (2, 32, 0), (4, 32, 16),
            (2, 96, 16), (2, 96, 80), (2, 0, 80), (42, 0, 0),
        ], "省掉血赵云第一次冲撞的攻击键", {
            115306: both(0xb2dc193d, "这次黄盖没有扣血", hp=(48, 63), boss=1056, armor_drop=None),
            115725: both(0x9069b427, "没见风神袍，血赵云受伤", hp=(48, 21), boss=1009, armor_drop=None),
        }),
    },
    115610: {
        "two": ([
            (14, 8, 8), (1, 16, 8), (3, 16, 32), (1, 0, 32), (3, 0, 0),
            (1, 16, 0), (5, 16, 32), (3, 16, 96), (1, 0, 96), (21, 0, 0),
            (2, 32, 0), (2, 32, 16), (2, 0, 16), (2, 0, 0), (2, 32, 0),
            (4, 32, 16), (2, 96, 16), (2, 96, 80), (2, 0, 80), (42, 0, 0),
        ], "省去普通孔明冲撞的攻击键", {
            115725: both(0xdebf3798, "仍未见地上有风神袍，方向输入完全保留", hp=(48, 63), boss=993,
                         armor_drop=None),
        }),
        "three": ([
            (14, 8, 8), (1, 16, 8), (3, 16, 32), (1, 0, 32), (3, 0, 0),
            (1, 16, 0), (4, 16, 32), (1, 80, 32), (3, 80, 96), (1, 0, 96),
            (21, 0, 0), (2, 32, 0), (2, 32, 16), (2, 0, 16), (2, 0, 0),
            (2, 32, 0), (4, 32, 16), (4, 96, 16), (2, 0, 16), (42, 0, 0),
        ], "省去血赵云第三次冲撞的攻击键", {
            115725: both(0x0968e1dd, "仍未见地上有风神袍，方向输入完全保留", hp=(48, 63), boss=995,
                         armor_drop=None),
        }),
    },
    115814: {
        "wind": ([
            (4, 32, 24), (4, 144, 24), (1, 0, 24), (6, 0, 0), (4, 0, 64),
            (38, 0, 0), (36, 0, 32),
        ], "穿风神袍向右走", {
            115875: both(0xb8f9d717, "两组脚线和起始位置相同", hp=(48, 63), armor=("0x026B", "0x027A"),
                         pos2=(149, 179), boss=968),
            115891: both(0x4d0ad022, "第一段开始，比较血赵云横坐标", hp=(48, 63),
                         armor=("0x026B", "0x027A"), pos2=(195, 179)),
            115895: both(0xe16d8311, "第一段走完四帧", hp=(48, 63), pos2=(211, 179)),
            115896: both(0xec7cc47c, "第二段开始，保持方向", hp=(48, 63), pos2=(213, 179)),
            115900: both(0x448a8422, "第二段结束，仍在同一脚线", hp=(48, 63), pos2=(229, 179)),
            115901: both(0x362c669e, "第三段开始", hp=(48, 63), pos2=(235, 179)),
            115905: both(0x85707f76, "第三段结束，核对每四帧位移", hp=(48, 63), pos2=(251, 179)),
            115907: both(0xc8cc8ddd, "结束按右，检查黄盖和两人血条", hp=(48, 63),
                         armor=("0x026B", "0x027A"), pos2=(268, 179), boss=968),
        }),
        "blade": ([
            (4, 32, 24), (4, 144, 24), (1, 0, 24), (48, 0, 0), (36, 0, 32),
        ], "不拾取，穿反刃甲向右走", {
            115875: both(0xfb25d424, "两组脚线和起始位置相同", hp=(48, 63), armor=("0x026B", "0x0277"),
                         pos2=(149, 179), boss=968),
            115891: both(0x026303b4, "第一段开始，比较血赵云横坐标", hp=(48, 63),
                         armor=("0x026B", "0x0277"), pos2=(179, 179)),
            115895: both(0xf9109184, "第一段走完四帧", hp=(48, 63), pos2=(191, 179)),
            115896: both(0x6da3c642, "第二段开始，保持方向", hp=(48, 63), pos2=(192, 179)),
            115900: both(0x777d787b, "第二段结束，仍在同一脚线", hp=(48, 63), pos2=(204, 179)),
            115901: both(0x051819d8, "第三段开始", hp=(48, 63), pos2=(209, 179)),
            115905: both(0x9749c3c9, "第三段结束，核对每四帧位移", hp=(48, 63), pos2=(221, 179)),
            115907: both(0x4167b510, "结束按右，检查黄盖和两人血条", hp=(48, 63),
                         armor=("0x026B", "0x0277"), pos2=(236, 179), boss=968),
        }),
    },
}


def read_inputs(path=LOG):
    if START != 110212 or lumeng.CHECKS[START].crc != 0xc8253a9b:
        raise ValueError("需要吕蒙战后双方令牌交接完毕")
    return zh.replay.read_inputs(path, frames=END - START)


def resume(g, *, preview=None, every=1, checkpoint=None, compare=False):
    return continuation.run(g, START, lumeng.CHECKS[START].crc, read_inputs(),
                            CHECKS, GUIDE, TRIALS if compare else {}, preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None, compare=False):
    zh._check_options(every)
    lead = lumeng.play(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)
    return lead + resume(g, preview=preview, every=every, checkpoint=checkpoint, compare=compare)


class WindcoatViewer(lumeng.LuViewer):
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
    return wei._lesson_args(argv, __doc__, START, END, "--compare", "包括上楼、三次冲撞与横向步速对照")


def main(argv=None):
    try:
        args = _args(argv)
        cues = (lumeng.wu.CUES[:-1]
                + lumeng.CUES[:-1] + CUES)
        wei._run_lesson(args, "长廊三次冲撞与风神袍", END, cues, WindcoatViewer,
                        play, args.compare, "两人先对准台阶，换甲后重新估算步距")
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
