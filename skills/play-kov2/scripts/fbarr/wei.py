"""中国版 204 双打第四章。追击曹军，甲板铁环和船舱密室，附第 4 支裸烛的出枪对照。"""
import argparse
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import menghuo as mh
else:
    import menghuo as mh

zh = mh.zh
LOG = Path(__file__).with_name("wei.json")
CHOICE = 74252
START, FORK, BLAST, CELLAR, END = 69970, 80487, 80687, 81142, 83232
HP, FINAL = (48, 55), (14103300, 6754200)
mark = mh.mark


def both(crc, text, **extra):
    return mark(crc, text, chapter=4, hp=HP, lives=(2, 2), **extra)


def cabin(crc, text, candles, **extra):
    return both(crc, text, area="cabin", candles=candles, **extra)


CHECKS = {
    70280: both(0x91c20aaa, "铁甲骑兵对白，先别抢攻", prompt="dialogue"),
    70950: both(0x5aca526f, "孔明正面接敌，血赵云上移分开", gauge=(1, 0)),
    71650: both(0xcf56ebd1, "两人分线，1P 已用掉一格气", gauge=(0, 0)),
    73150: both(0xcd758454, "第一条船的右侧，继续向右", section=1),
    73940: both(0xc09312db, "甲板左侧有水兵包夹，先清掉近身敌人"),
    CHOICE: both(0xcc673c74, "选择 A 追击曹军，1P 先按", votes={"A": 0, "B": 0}, prompt="choice"),
    74270: both(0x816aae94, "已见一票，2P 随后按 A", votes={"A": 1, "B": 0}, prompt="choice"),
    74348: both(0x19e6cd6f, "表决框消失，两人松手等待切场", prompt=None),
    74821: both(0xb1c63ef9, "清甲板水兵，记住桅杆左下方的铁环"),
    75368: both(0x844ca42d, "孔明挡住下方水兵，血赵云在上侧"),
    75971: both(0xc05235b5, "甲板起火，回到铁环的右侧", area="deck", ring="flat", section=2),
    76091: both(0xb396fbe0, "出现短倒计时，让孔明朝左对齐", ring="flat", timer=9),
    76138: both(0x9985bc45, "孔明已蹲，距离平放的环 44 像素，按 A", ring="flat",
                ring_xy=(130, 151), pos1=(174, 151), timer=8),
    76148: both(0x740d522b, "A 已按十帧，松手等铁环竖起", ring="flat"),
    76172: both(0xb3d1c99c, "铁环已经竖起，别再追打", ring="raised"),
    76244: both(0x269ae50f, "孔明自动起跳，准备让血赵云向左进洞"),
    76362: mark(0x94d7001e, "血赵云向左走完，松开等切场"),
    76549: cabin(0xaf215a46, "双人到舱内，入口的罩灯不计", (), section=2, timer=98),
    77077: cabin(0xaab50790, "第一批杂兵清完，孔明上移贴墙", (), score=(14029800, 6731500)),
    77153: cabin(0x1463a7af, "孔明向左，用跳 A 打第 1 支裸烛", (), pos1=(219, 135)),
    77177: cabin(0xd0b6c67b, "1 号已记下，孔明加 100 分", (1,), score=(14029900, 6731500)),
    77333: cabin(0x3bbf4d12, "绕过 2 号，不碰它", (1,)),
    77457: cabin(0xdf611786, "血赵云牵制左边，孔明跳 A 打第 3 支", (1,), pos1=(340, 135)),
    77488: cabin(0x73e1676f, "3 号已记下，孔明再加 100 分", (1, 3), score=(14030000, 6731500)),
    78226: cabin(0x33e917a9, "跳过第 4 支，继续打右侧敌人", (1, 3), fourth=False),
    79011: cabin(0x9ca8b100, "敌人从左追来，换线清兵，先不碰 4 号", (1, 3), fourth=False),
    80243: cabin(0x722dd952, "接近清场，1P 去右上，2P 去左上", (1, 3), score=(14103200, 6754200)),
    80410: cabin(0x2af9a871, "孔明在右上转身跳 A，打第 5 支", (1, 3), pos1=(369, 133)),
    80444: cabin(0x4176d482, "第 5 支已加分，留第 4 支给 2P", (1, 3, 5), fourth=False, score=FINAL),
    FORK: cabin(0xafb8357f, "血赵云贴上墙，在第 4 支左边朝右，孔明松手", (1, 3, 5),
                fourth=False, pos2=(54, 133), timer=7),
    80555: cabin(0x6bff6163, "第一枪后没有加分，原地再跳一次", (1, 3, 5), fourth=False, score=FINAL),
    80603: cabin(0xe0785c7c, "第二枪后烛台已倾倒，分数依旧不变", (1, 3, 5), fourth=True, score=FINAL),
    BLAST: cabin(0x4f870718, "左上爆炸，等洞口出现", (1, 3, 5), fourth=True, timer=5),
    80781: cabin(0x5cce5d10, "2P 自动入洞，1P 别跟着乱跳", (1, 3, 5), fourth=True, phase=16),
    80890: mark(0x623f7dcc, "血赵云已离开画面，孔明向左冲"),
    80955: mark(0xb8ff00f8, "孔明也在入洞，接下来全松"),
    CELLAR: both(0x5a6bbdf9, "到达地下室，先比较双方八格，留好将军印（曹仁）", phase=16, section=3,
              area=None, score=FINAL, gauge=(0, 1), slots=(8, 8), fire=(0, 4), lotus=(3, 0),
              armor=zh.longban.EQUIPPED, weapon1=zh.longban.FAN, weapon2=zh.PEAR,
              halberd=(0, 1), token=(1, 0), seal=(0, 1), tactic=(0, 1), caoren=(0, 1)),
    81162: both(0x40669123, "血赵云按 C 再向上选中两颗金珠", slots=(8, 8), gold=(4, 2),
                panel2="items", selected2="0x022A"),
    81202: both(0xba7d47ff, "2P 关盘 B+C 抛出一叠金珠，1P 在右侧接", ground_gold=1,
                gold=(4, 0), selected2="0x022B", slots=(8, 7)),
    81241: both(0x8aab16a5, "1P 金珠叠到六颗，2P 空一格并已选火焰弹", gold=(6, 0),
                ground_gold=0, slots=(8, 7), fire=(0, 4), selected2="0x022B"),
    81302: both(0xb4b912b7, "火焰弹爆开，紫色刀兵策先出现", ground_tactic=1,
                fire=(0, 3), tactic=(0, 1), ground_manual=0),
    81346: both(0x94cec6c5, "上方箱子附近出现道家密本，给 1P 腾格", ground_tactic=1, ground_manual=1),
    81397: both(0x1f0a9cdd, "1P 确认已选薤叶芸香，这条路线不去龟房", selected1="0x021E",
                herb=(1, 0), slots=(8, 7)),
    81406: both(0x0910fe26, "孔明丢下薤叶芸香，先给血赵云捡紫书", ground_herb=1, ground_manual=1,
                herb=(0, 0), ground_tactic=1, slots=(7, 7)),
    81416: both(0xb223cdb6, "2P 刀兵策叠到两本，仍空一格", tactic=(0, 2), slots=(7, 7),
                ground_tactic=0, ground_manual=1),
    81495: both(0x0df85926, "孔明拿到道家密本，血赵云去找右下宝物", manual=(1, 0),
                ground_manual=0, slots=(8, 7), score=FINAL, treasure=(60000,)),
    81611: both(0xe87d9848, "孔明跳开避猪，血赵云捡右下宝物加六万", score=(14103300, 6814200)),
    81702: both(0x3f6fdc59, "左下宝物已经落地，先记孔明当前总分", score=(14103800, 6814200),
                treasure=(100000,)),
    81754: both(0x5e1b8e48, "孔明捡左下宝物加十万", score=(14203800, 6814200), treasure=()),
    81798: both(0x5bfad560, "右上铁箱开了，朱雀神器交给 2P", ground_vermilion=1,
                vermilion=(0, 0), slots=(8, 7)),
    81886: both(0xa368f0d4, "2P 朱雀神器入袋，仍持玄武神器、真方天画戟和将军印（曹仁）", vermilion=(0, 1),
                ground_vermilion=0, seal=(0, 1), tactic=(0, 2), fire=(0, 3), slots=(8, 8),
                manual=(1, 0), halberd=(0, 1), caoren=(0, 1), score=(14203800, 6814200)),
    82072: both(0x4e957846, "进入区段 4，别漏掉贴地的蛇", section=4),
    82408: both(0x4b026f86, "看右侧蛇的位置，2P 转右蹲下", gauge=(0, 1)),
    82516: both(0xd8f919cb, "两条蛇到了右下，2P 再点 A", score=(14206800, 6838800)),
    82621: both(0x4584bf41, "蛇清掉了，2P 多 1200 分，气到两格", score=(14206800, 6840000),
                gauge=(0, 2)),
    82803: both(0xd3d12ad5, "血赵云已选两本刀兵策，孔明走向左侧", selected2=mh.TACTIC, tactic=(0, 2)),
    82936: both(0x4e501d04, "两人到了最左侧的向上箭头下方，一同向上", phase=16,
                pos1=(32, 185), pos2=(45, 206)),
    82991: both(0x64db0e3e, "两人自动跳出，无需按 B", phase=13),
    83059: mark(0x6182d88e, "两人暂时离开画面，等待转场"),
    END: both(0xef0f3b35, "回到船舱上层，接下来向右上走", phase=13, section=4, timer=9,
              score=(14206800, 6840000), gauge=(0, 2), slots=(8, 8), gold=(6, 0), fire=(0, 3),
              armor=zh.longban.EQUIPPED, weapon1=zh.longban.FAN, weapon2=zh.PEAR, herb=(0, 0),
              halberd=(0, 1), token=(1, 0), seal=(0, 1), tactic=(0, 2), caoren=(0, 1),
              manual=(1, 0), vermilion=(0, 1), selected2=mh.TACTIC),
}
CUES = ((1, "冷启动"), (START, "第四章"), (73940, "水兵"), (74252, "选 A"), (74821, "甲板"),
        (75971, "铁环"), (76138, "蹲攻"), (76549, "船舱"), (77153, "第 1 支"), (77457, "第 3 支"),
        (79011, "清场"), (80410, "第 5 支"), (FORK, "第 4 支"), (80555, "第二枪"),
        (BLAST, "开门"), (80890, "孔明跟进"), (CELLAR, "地下室"),
        (81241, "火焰弹"), (81346, "分书"), (81495, "分得分宝物"), (81798, "朱雀神器"),
        (82408, "蹲打蛇"), (82803, "左上出口"), (END, "回舱"))
GUIDE = (
    (70280, "孔明按 A 推进对话，开战前松开"),
    (73150, "先对齐脚底再打，错线时由另一席接敌"),
    (73940, "过船后先避开夹击"),
    (74252, "清掉水兵，在选择框前全松"),
    (74348, "两人各投一次 A，先等 1P 的票出现"),
    (74821, "松开，等下个甲板"),
    (75971, "清水兵后留在上方，等火箭落下和短倒计时"),
    (76138, "1P 向左到环右边，下+B 蹲下，再按 A"),
    (76244, "1P 放开，观察铁环和甲板开口"),
    (76549, "2P 见孔明先跳入，再向左贴近洞口"),
    (77177, "上方罩灯不计，1P 贴墙面左打第 1 支"),
    (77488, "从 2 号下方避开，孔明跳打第 3 支"),
    (80243, "先不打第 4 支，清掉右边两波兵，避免误碰烛台"),
    (80444, "1P 向右贴上墙，转向左跳 A 打第 5 支"),
    (FORK, "1P 此后全松，2P 走上墙、点右、松开"),
    (80555, "2P 跳四帧，等十五帧，A 四帧，等落地"),
    (80603, "2P 再跳四帧，等九帧，A 四帧"),
    (80890, "停手，等烛台倾倒、爆炸和血赵云入洞"),
    (80955, "孔明向左、松、长按左，冲到洞口"),
    (CELLAR, "松开，两人到地下室后再分配物品"),
    (81241, "2P 选金珠，关盘后按 B+C，1P 在右边点 A 接整叠"),
    (81346, "1P 靠上蹲攻，2P 火焰弹向右投一枚"),
    (81416, "1P 选右下薤叶芸香，关盘 B+C，2P 捡刀兵策"),
    (81495, "孔明向右微调，捡起道家密本"),
    (81611, "1P 跳开，2P 往右下木箱处点 A"),
    (81754, "1P 攻击左下箱子，2P 向上接近铁箱"),
    (81886, "2P 向右点 A 捡朱雀神器，1P 朝左格挡"),
    (82408, "先收掉冲撞的敌人，注意贴地的小蛇"),
    (82621, "血赵云蹲下，在右下角向右连点 A"),
    (82803, "2P 离开蹲姿，按 C 向左选择刀兵策，往左走"),
    (82936, "两人往左靠，找到朝上箭头"),
    (82991, "同按上，触发自动跳出"),
    (END, "松手等待回到船舱，别留在地下室等时间到"),
)


def read_inputs(path=LOG):
    if mh.END != START or mh.CHECKS[START].crc != 0xcf01f9b4:
        raise ValueError("需要孟获、赛马主线接入第四章")
    return zh.replay.read_inputs(path, frames=END-START)


def prefix(rows, frames):
    """Take an exact frame prefix, splitting a held button if necessary."""
    if frames < 0:
        raise ValueError("截取帧数不能为负数")
    result = []
    for duration, p, q in rows:
        if not frames:
            break
        result.append((min(frames, duration), p, q))
        frames -= result[-1][0]
    if frames:
        raise ValueError("操作记录短于所需帧数")
    return result


def through_choice(g, *, preview=None, every=1):
    """Cold boot to the shared pursuit prompt. No selection has been made."""
    zh._check_options(every)
    rows = prefix(read_inputs(), CHOICE - START)
    checks = {f: mark for f, mark in CHECKS.items() if f < CHOICE}
    checks[CHOICE] = both(CHECKS[CHOICE].crc, "两人都松开，确认 A 和 B 都还没有票",
                          votes={"A": 0, "B": 0}, prompt="choice")
    mh.play(g, preview=preview, every=every)
    return mh._advance(g, rows, checks, GUIDE, CHOICE, _observe, preview, every, None)


def _summary(state):
    info = mh._summary(state)
    ship = state.get("wei_ship") or {}
    ring = ship.get("ring") or {}
    info.update(area=ship.get("area"), phase=state.get("phase_byte"), timer=state.get("timer_hint"),
                ring=ring.get("stage"), ring_xy=(ring.get("center_x"), ring.get("lane_y")),
                candles=tuple(ship.get("hit", ())), fourth=ship.get("fourth_tilted"))
    for i in (1, 2):
        p = state["players"][i]
        info[f"pos{i}"] = (p.get("center_x"), p.get("lane_y"))
    for name, code in (("caoren", "0x023A"), ("manual", "0x0228"),
                       ("vermilion", "0x0214"), ("herb", "0x021E"), ("gold", "0x022A")):
        info[name] = tuple(sum(x["count"] for x in state["players"][i]["item_candidates"]
                               if x["id"] == code) for i in (1, 2))
        info["ground_"+name] = sum(d["item_id"] == code for d in state["drops"])
    info["treasure"] = tuple(sorted(d["observed_score"] for d in state["drops"] if d.get("observed_score")))
    return info


def _observe(g, point):
    return mh._observe(g, point, summarize=_summary)


def _contrast(g, preview, every, checkpoint):
    # Same two jumps, same length and direction. Omit exactly one four-frame attack.
    g.save(28)
    for name, attack1, attack2, note in (("skip1", 0, 64, "省第一枪"), ("skip2", 64, 0, "省第二枪")):
        rows = [(4, 0, 128), (15, 0, 0), (4, 0, attack1), (45, 0, 0),
                (4, 0, 128), (9, 0, 0), (4, 0, attack2), (115, 0, 0)]
        expected = cabin(0x56101f8d, "对照 · " + note + "，第 4 支仍直立，未开洞",
                         (1, 3, 5), fourth=False, score=FINAL, timer=5)

        def check(game, point):
            result = _observe(game, point)
            result["branch"] = name
            return result

        try:
            mh._advance(g, rows, {BLAST: expected}, ((BLAST, "对照 · " + note),), BLAST,
                        check, preview, every, checkpoint)
        finally:
            g.load(28)
        if g.frame != FORK or zh.crc32(g.screen()) != CHECKS[FORK].crc:
            raise RuntimeError("未能恢复双跳前的机台状态")


def _tail(g, rows, preview, every, compare, checkpoint):
    if (g.frame != START or g.region != 0 or g.fps != 60
            or zh.crc32(g.screen()) != mh.CHECKS[START].crc):
        raise ValueError(f"需要大陆 204 双打第四章的第 {START} 帧")
    events = []

    def capture(game, record):
        events.append(record)
        if checkpoint:
            checkpoint(game, record.copy())

    def reached(game, record):
        capture(game, record)
        if compare and game.frame == FORK:
            _contrast(game, preview, every, capture)

    mh._advance(g, rows, CHECKS, GUIDE, END, _observe, preview, every, reached)
    return events


def resume(g, *, preview=None, every=1, compare=False, checkpoint=None):
    """Resume a verified race ending. Only compare=True needs save slot 28."""
    zh._check_options(every)
    return _tail(g, read_inputs(), preview, every, compare, checkpoint)


def play(g, *, preview=None, every=1, compare=False, checkpoint=None):
    """Play from cold boot, routing only this chapter's checks to the callback."""
    zh._check_options(every)
    rows = read_inputs()
    mh.play(g, preview=preview, every=every)
    return _tail(g, rows, preview, every, compare, checkpoint)


class WeiViewer(mh.MengHuoViewer):
    def preview(self, g, p1mask, p2mask, label):
        if g.frame in CHECKS:
            self._force = True
        super().preview(g, p1mask, p2mask, label)

    def _refresh(self, masks, label, state):
        super()._refresh(masks, label, state)
        if self.frame <= START:
            return
        for i in (1, 2):
            bag = self._values[f"bag{i}"].replace("0214×", "朱雀神器×").replace("0228×", "道家密本×")
            self._put(f"bag{i}", bag, self._card_width-24)
        ship = state.get("wei_ship") or {}
        if ship.get("area") == "deck":
            self._detail = "铁环" + ("竖起" if ship["ring"]["stage"] == "raised" else "平放")
        elif ship.get("area") == "cabin":
            hits = "、".join(map(str, ship["hit"])) or "无"
            fourth = {True: "倒下", False: "直立", None: "未确认"}[ship["fourth_tilted"]]
            self._detail = f"已打 {hits}    第 4 支{fourth}"
        self._caption_line()


def _lesson_args(argv, description, start, end, option, option_help, *, routes=None, compare_route=None):
    p = argparse.ArgumentParser(description=description, allow_abbrev=False)
    p.add_argument("roms", type=Path, help="自备的游戏与 BIOS 压缩包所在目录")
    p.add_argument("--exe", type=Path, help="本机编译的 kov2pgm.exe，或设置 KOV2_PGM_EXE")
    if compare_route:
        p.add_argument("--compare", action="store_true", help=f"在 {compare_route} 路线做收尾与蹲下对照")
    if routes:
        p.add_argument(option, choices=tuple(routes), default=next(iter(routes)), help=option_help)
    else:
        p.add_argument(option, action="store_true", help=option_help)
    p.add_argument("--watch", action="store_true", help="打开中文观战窗口")
    p.add_argument("--start-at", type=int, default=start, metavar="F", help=f"快进到指定帧，默认 {start}")
    p.add_argument("--paused", action="store_true", help="定位后暂停")
    p.add_argument("--speed", default="1", choices=("0.25", "0.5", "1", "2", "4", "8", "max"))
    p.add_argument("--every", type=int, choices=(1, 4), default=1, help="预览间隔")
    args = p.parse_args(argv)
    if routes:
        end = routes[args.route]
        if compare_route and args.compare and args.route != compare_route:
            p.error(f"--compare 适用于 --route {compare_route}")
    if not 0 <= args.start_at <= end:
        p.error(f"--start-at 应在 0 和 {end} 之间")
    if not args.watch and (args.paused or args.speed != "1" or args.every != 1):
        p.error("--paused、--speed 和 --every 用于 --watch")
    args.speed = None if args.speed == "max" else float(args.speed)
    return args


def _args(argv):
    return _lesson_args(argv, __doc__, START, END, "--compare-candles", "各省一次跳 A，对照后回到主线")


def _run_lesson(args, title, end, cues, viewer, play_lesson, compare, result):
    def show(g, record):
        if g.frame < args.start_at:
            return
        parts = [f"F{g.frame}", record["lesson"]]
        if "hp" in record:
            parts.append(f"血条 {record['hp']}")
        if record.get("boss") is not None:
            parts.append(f"首领血条 {record['boss']}")
        if "score" in record and g.frame >= 77153:
            p1, p2 = record["score"]
            parts.append(f"1P {p1:,}  2P {p2:,}  合计 {p1+p2:,}")
        print(" · ".join(parts), flush=True)

    view = None
    if args.watch:
        lesson = zh.spectate.Lesson(title, end, cues)
        view = viewer(title=lesson.title, mode="回放", lesson=lesson,
                      speed=args.speed, paused=args.paused, start_at=args.start_at)
    elif zh.replay.read_ram is None:
        print("未找到 kov2_state.py，只核对关键画面。", flush=True)
    try:
        while True:
            try:
                with zh.PGM(args.roms, region=0, exe=args.exe) as g:
                    results = play_lesson(g, every=args.every, compare=compare,
                                          preview=view.preview if view else None,
                                          checkpoint=None if view else show)
                if view:
                    view.finish()
                else:
                    print(f"{title}共 {len(results)} 个检查点通过，{result} F{end}。")
                break
            except zh.spectate._Restart:
                continue
    except zh.spectate.SpectatorClosed:
        pass
    finally:
        if view:
            view.close()


def run(args):
    _run_lesson(args, "魏船密室", END, CUES, WeiViewer, play, args.compare_candles, "安全回舱")


def main(argv=None):
    try:
        run(_args(argv))
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
