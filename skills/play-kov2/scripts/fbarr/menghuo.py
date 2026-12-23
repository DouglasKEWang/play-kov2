"""大陆 204 双打，从张郃投降后继续，分配道具、击败孟获、赛马并进入第四章。"""
import argparse
from pathlib import Path
from zipfile import BadZipFile

if __package__:
    from . import zhanghe as zh
else:
    import zhanghe as zh


LOG = Path(__file__).with_name("menghuo.json")
START, RACE, RELEASE, END = 62773, 68046, 68526, 69970
SEAL, LOTUS, TACTIC = "0x0215", "0x022D", "0x0227"
NAMES = {SEAL: "玄武神器", LOTUS: "铁莲花", TACTIC: "刀兵策"}
STAGE_SCORE = (6870900, 6654500)
FINAL_SCORE = (13870900, 6654500)
mark = zh.longban.mark


def fight(crc, text, pixels, hp, gauge, section=7, **extra):
    return mark(crc, text, second_name="孟获", second_hp=pixels, second_width=352,
                hp=hp, gauge=(0, gauge), section=section, **extra)


def packed(crc, text, *, smoke=3, **extra):
    return mark(crc, text, hp=(48, 55), slots=(8, 8), lotus=(2, 0), smoke=(smoke, 0),
                seal=(0, 1), tactic=(0, 1), token=(1, 0), halberd=(0, 1), **extra)


CHECKS = {
    62898: fight(0xeb04967d, "玄武神器和铁莲花都在地上，两人各空一格", 288, (48, 16), 3,
                 slots=(7, 7), ground_seal=1, ground_lotus=1, seal=(0, 0), lotus=(0, 0)),
    62960: fight(0xa8d0bfcd, "血赵云拿到玄武神器，留铁莲花给孔明", 288, (48, 16), 3,
                 slots=(7, 8), ground_seal=0, ground_lotus=1, seal=(0, 1)),
    63050: fight(0xfc4ac916, "孔明捡铁莲花，两人的八格都满了", 288, (48, 16), 3,
                 seal=(0, 1), lotus=(1, 0), selected2=SEAL, slots=(8, 8), ground_lotus=0),
    63180: fight(0xa824e3f3, "2P 吃掉右边的食物，血条从 16 回到 40", 288, (48, 40), 3),
    63515: fight(0xe91b5b58, "2P 向上接下+B 后还剩两格气，画面出现 3 HIT", 230, (48, 40), 2),
    63652: fight(0xa1bbbf97, "2P 向右接左+B，再用一格气", 213, (48, 40), 1),
    63964: fight(0x5d3a364d, "双人换向追击，孟获血条剩 127", 127, (47, 39), 1),
    64375: fight(0xd31ce001, "普攻后接招，血赵云还留一格气", 82, (47, 39), 1),
    64649: fight(0xfac837a5, "孔明血条降至 33，别在敌人面前久站", 58, (33, 39), 1),
    64862: fight(0x062d2b3b, "孔明先挡再攻，留意对手落点", 45, (32, 39), 1),
    64999: fight(0x49838565, "已到区段 8，继续看第二槽的孟获血条", 41, (32, 39), 1, 8),
    65136: fight(0x41a402d7, "孟获还剩 5 像素血，先松手看走位", 5, (32, 39), 1, 8),
    65457: fight(0xb9166395, "骑兵从右侧出现，两人移到下方", 5, (32, 39), 1, 8),
    65570: fight(0x7e6cef78, "两人向左格挡后，血条仍是 32 和 39", 5, (32, 39), 1, 8),
    65757: fight(0x4fc0b385, "2P 下接上+B，用掉最后一格气，孟获血条归零", 0, (32, 39), 0, 8),
    65924: mark(0x1bf95921, "孟获血条退场，1P 先关道具盘", second_hp=None, hp=(32, 39), panel1="items"),
    66016: mark(0xac5669b5, "地上两个饭团，孔明取左、血赵云取右", hp=(32, 39), rice=2,
                ground_lotus=1, ground_tactic=1, ground_smoke=1),
    66052: mark(0x97f8fd10, "左侧显示饭团，孔明的血条从 32 回到 48", hp=(48, 39), rice=1),
    66139: mark(0x39d343cc, "右侧显示饭团，血赵云的血条还在回升", hp=(48, 49)),
    66191: mark(0x6cbda804, "血赵云从 39 回到 55，两人各回 16", hp=(48, 55), rice=0,
                slots=(8, 8), score=(3158400, 2250600)),
    66225: mark(0x514eea9c, "2P 右下选烟雾弹，确认只有一枚", hp=(48, 55), slots=(8, 8),
                smoke=(1, 1), lotus=(1, 0), tactic=(0, 0), panel2="items", selected2=zh.replay.SMOKE),
    66308: packed(0xc2aaf5c0, "2P 丢烟取刀兵策，1P 铁莲花已叠到两枚", smoke=1,
                  ground_tactic=0, ground_smoke=2),
    66337: packed(0x50566dab, "2P 左上高亮刀兵策，真·方天画戟和玄武神器都保留", smoke=1,
                  panel2="items", selected2=TACTIC),
    66460: packed(0xd0a3c1b2, "孔明叠到两枚烟雾弹，地上还有一枚", smoke=2, ground_smoke=1),
    66516: packed(0xf13a43b7, "孔明已收齐三枚烟雾弹，两人背包各八格", ground_smoke=0,
                  score=(3158400, 2250600)),
    67237: mark(0x5b609071, "第三章开始结算，等数字停止滚动", score=(3158400, 2250600)),
    67348: mark(0x03194f0d, "第三章结算完成，记住两人的赛前总分", score=STAGE_SCORE),
    67809: mark(0x9ee5b3dc, "进入赛马奖励关，先等倒计时出现", race="interlude"),
    RACE: mark(0x63419f7e, "倒计时显示 16，从下一帧开始双人同步按 A",
               race="running", timer=16, meters=(0, 0), race_score=100000000),
    68118: mark(0x6ea125bb, "双人按两帧、松两帧，已完成 18 次", timer=15, meters=(1, 1)),
    68330: mark(0x989b5ab0, "已完成 71 次，保持节奏", timer=11, meters=(4, 4)),
    RELEASE: mark(0x3d3bcf21, "两人各完成 120 次，接下来同时松手",
                  race="running", timer=8, meters=(5, 5), race_score=8250030),
    68998: mark(0x0e16815c, "奖励数字仍在滚动，等名次出现", race="results", awards=(4320000, 200000)),
    69208: mark(0x34e2a31c, "1P 第一名，画面奖励 700 万，2P 第二名，画面奖励 20 万",
                race="results", awards=(7000000, 200000)),
    69518: mark(0xfb89e245, "第四章《火烧连环》"),
    69843: mark(0xefea0e32, "过场尾声，下一帧由孔明按 A"),
    END: packed(0xcf01f9b4, "铁甲骑兵开口，1P 总分增加 700 万，2P 总分未变",
                chapter=4, score=FINAL_SCORE, gauge=(0, 0), prompt="dialogue", selected2=TACTIC,
                weapon1=zh.longban.FAN, weapon2=zh.PEAR, armor=zh.longban.EQUIPPED,
                book=(0, 1), fire=(0, 4), water=(0, 0)),
}

CUES = ((1, "冷启动"), (START, "张郃令"), (62898, "分道具"), (63050, "2P 补血"),
        (63180, "双打孟获"), (64999, "区段 8"), (65136, "残血收尾"), (65924, "分饭团"),
        (66191, "满包换物"), (66337, "收烟雾弹"), (67237, "三章结算"), (RACE, "双人赛马"),
        (RELEASE, "松手"), (69208, "奖金榜"), (END, "第四章"))

# Each label describes the inputs since the previous cut. At the exact mark, show the result.
GUIDE = (
    (62898, "保留张郃令，1P 关盘，2P 朝左下寻找地面道具"),
    (62960, "2P 右下接近，按 A 拾取玄武神器"),
    (63050, "2P 按 C 开盘、左上、C 关盘，1P 右下接 A 拾铁莲花"),
    (63180, "1P 向上让路，2P 向右再向下，连点 A 拾食物"),
    (63515, "2P 上、下+B，随后两人分开防守，再连按 A 接招"),
    (63652, "1P 普攻接下、左下、左+A，2P 右、左+B"),
    (64999, "按孟获位置转向，1P 斜下衔接横向+A，2P 下、上+A"),
    (65136, "两人向左靠拢，孔明普攻接招，血赵云下、上+A"),
    (65329, "松手等孟获回到画面，留意右边的骑兵"),
    (65570, "一起向下换线，2P 向左冲击，接着一起左+C 格挡"),
    (65757, "双人向左上接近，1P 下、左下、左+A，2P 下、上+B"),
    (65924, "观察血条归零和退场，道具盘打开时先别乱按方向"),
    (66016, "1P 按 C 关盘，两人到下方准备分拾"),
    (66191, "1P 在左，2P 在右，靠近后各按 A 拾饭团"),
    (66225, "2P 按 C 开盘，右下选择仅有一枚的烟雾弹"),
    (66308, "2P 按 C 收盘、B+C 丢烟，再左下接 A 拿刀兵策"),
    (66337, "2P 按 C 打开道具盘，左上检查新拿到的刀兵策"),
    (66516, "2P 关盘让位，1P 逐枚按 A 收烟，最后一枚在右下"),
    (67809, "停止输入，先核对第三章结算后的分数"),
    (RACE, "奖励关先等倒计时，准备双人同步按 A"),
    (RELEASE, "两人同时按 A 两帧、松两帧，持续 120 次"),
    (69208, "松开所有按键，等奖励和名次显示完整"),
    (69843, "记住画面奖励，稍后用第四章的总分核对"),
    (END, "1P 按 A 四帧推进过场，核对开场对话和双方总分"),
)


def read_inputs(path=LOG):
    """Only the input after the main ending of zhanghe.py is stored here."""
    if zh.END != START or zh.CHECKS[START].crc != 0xd4d73294:
        raise ValueError("需要收服张郃并保留将军令的主线版本")
    return zh.replay.read_inputs(path, frames=END - START)


def _summary(state):
    horse = state.get("horse_race") or {}
    if horse:
        return dict(race=horse["stage"], timer=horse["time"], race_score=horse["score"],
                    meters=tuple(horse["meters"].get(i) for i in (1, 2)),
                    awards=tuple(horse["bonuses"].get(i) for i in (1, 2)))
    info = zh._summary(state)
    boss = state.get("second_boss") or {}
    info.update(second_hp=boss.get("hp_pixels"), second_width=boss.get("hp_width"),
                second_name=boss.get("name"), section=state.get("section_signal"),
                chapter=state.get("chapter"),
                rice=sum(d.get("kind") == "rice_ball" for d in state["drops"]))
    for key, code in (("seal", SEAL), ("lotus", LOTUS), ("tactic", TACTIC), ("smoke", zh.replay.SMOKE)):
        info["ground_" + key] = sum(d["item_id"] == code for d in state["drops"])
        if key != "smoke":
            info[key] = tuple(sum(it["count"] for it in state["players"][i]["item_candidates"]
                                  if it["id"] == code) for i in (1, 2))
    return info


def _observe(g, point, *, summarize=None):
    # The race has a different HUD. Use the common image check, then its own fields.
    record = zh._observe(g, "main", mark(point.crc, point.text))
    if zh.replay.read_ram is None or not point.fields:
        return record
    try:
        info = (summarize or _summary)(zh.replay.read_ram(g.ram()))
    except (KeyError, RuntimeError) as exc:
        raise RuntimeError(f"第 {g.frame} 帧无法读出现场，请确认配套的 kov2_state.py") from exc
    for field, expected in point.fields.items():
        if field not in info or info[field] != expected:
            raise RuntimeError(f"第 {g.frame} 帧 {field} 不符，实际 {info.get(field)}，参考 {expected}")
        record[field] = expected
    if "hp" in point.fields and zh.read_hud is not None:
        hud = zh.read_hud(g.screen())
        hp = tuple(hud["players"].get(i, {}).get("hp_pixels") for i in (1, 2))
        boss = (hud.get("second_boss") or {}).get("hp_pixels")
        if hp != info["hp"] or ("second_hp" in point.fields and boss != info["second_hp"]):
            raise RuntimeError(f"第 {g.frame} 帧画面血条和状态记录不一致")
    if "hp" in point.fields:
        record.update(score=info["score"], hp_pixels=info["hp"], gauge_full=info["gauge"])
    return record


def _advance(g, rows, checks, guide, end, observe, preview, every, checkpoint):
    """Advance a contiguous two-seat input log. Never stride past a check or preview."""
    if not checks or max(checks) != end or min(checks) <= g.frame:
        raise ValueError("请检查回放的起止帧")
    events = []
    pending = iter(sorted(checks))
    cut = next(pending)
    for frames, a, b in rows:
        until = g.frame + frames
        while g.frame < until:
            stop = min(until, cut)
            if preview:
                stop = min(stop, g.frame + every - g.frame % every)
            g.step(stop - g.frame, a, b)
            if g.frame != stop:
                raise RuntimeError(f"机台未到达第 {stop} 帧")
            point = checks.get(stop)
            if point:
                result = observe(g, point)
                events.append(result)
                cut = next(pending, end + 1)
            if preview and (point or stop % every == 0):
                text = point.text if point else next(t for limit, t in guide if stop <= limit)
                preview(g, a, b, text)
            # Show the fork frame before its callback can enter a contrast trial.
            # Seeking straight to the fork must still allow pausing there.
            if point and checkpoint is not None:
                checkpoint(g, result.copy())
    if g.frame != end or len(events) != len(checks):
        raise RuntimeError("按键记录与预期结束帧不一致")
    return events


def _tail(g, rows, preview, every, checkpoint):
    if (g.frame != START or g.region != 0 or g.fps != 60
            or zh.crc32(g.screen()) != zh.CHECKS[START].crc):
        raise ValueError(f"需要大陆 204 收服张郃主线的第 {START} 帧")
    return _advance(g, rows, CHECKS, GUIDE, END, _observe, preview, every, checkpoint)


def resume(g, *, preview=None, every=1, checkpoint=None):
    """Continue the live end of zhanghe without loading a state or taking ownership."""
    zh._check_options(every)
    return _tail(g, read_inputs(), preview, every, checkpoint)


def play(g, *, preview=None, every=1, checkpoint=None):
    """Run from a cold machine. Only this extension's checks go to checkpoint."""
    zh._check_options(every)
    rows = read_inputs()
    zh.play(g, preview=preview, every=every)
    return _tail(g, rows, preview, every, checkpoint)


class MengHuoViewer(zh.ZhangHeViewer):
    def preview(self, g, p1mask, p2mask, label):
        if g.frame in CHECKS:
            self._force = True
        super().preview(g, p1mask, p2mask, label)

    def _refresh(self, masks, label, state):
        super()._refresh(masks, label, state)
        if self.frame <= START:
            return
        horse = state.get("horse_race") or {}
        boss = state.get("second_boss") or {}
        if horse or 67809 <= self.frame < 69518:
            self._put("chapter", "赛马")
            if horse.get("time") is not None:
                self._detail = f"倒计时 {horse['time']}   场内分 {horse['score']:,}"
            for i in (1, 2):
                bonus = horse.get("bonuses", {}).get(i)
                meter = horse.get("meters", {}).get(i)
                self._put(f"score{i}", "" if bonus is None else f"奖励  {bonus:,}")
                self._put(f"gauge{i}label", "赛马" if meter is None else f"进度 {meter}")
        else:
            chapter = state.get("chapter") or (4 if self.frame >= 69518 else 3)
            self._put("chapter", f"第 {chapter} 章")
            if boss.get("hp_pixels") is not None:
                self._detail = f"{boss['name']}   {boss['hp_pixels']}/{boss['hp_width']}"
            for i in (1, 2):
                bag = self._values[f"bag{i}"]
                for code, name in NAMES.items():
                    bag = bag.replace(code[2:] + "×", name + "×")
                self._put(f"bag{i}", bag, self._card_width - 24)
        self._caption_line()


def _args(argv):
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("roms", type=Path, help="自备的游戏与 BIOS 压缩包所在目录")
    p.add_argument("--exe", type=Path, help="本机编译的 kov2pgm.exe，或设置 KOV2_PGM_EXE")
    p.add_argument("--watch", action="store_true", help="打开中文观战窗口")
    p.add_argument("--start-at", type=int, default=START, metavar="F", help="快进到指定帧，默认张郃战后")
    p.add_argument("--paused", action="store_true", help="定位后暂停")
    p.add_argument("--speed", default="1", choices=("0.25", "0.5", "1", "2", "4", "8", "max"))
    p.add_argument("--every", type=int, choices=(1, 4), default=1, help="预览间隔")
    args = p.parse_args(argv)
    if not 0 <= args.start_at <= END:
        p.error(f"--start-at 应在 0 和 {END} 之间")
    if not args.watch and (args.paused or args.speed != "1" or args.every != 1):
        p.error("--paused、--speed 和 --every 用于 --watch")
    args.speed = None if args.speed == "max" else float(args.speed)
    return args


def run(args):
    def show(g, record):
        if g.frame < args.start_at:
            return
        parts = [f"F{g.frame}", record["lesson"]]
        if "hp" in record:
            parts.append(f"血条 {record['hp']}")
        if record.get("second_hp") is not None:
            parts.append(f"孟获 {record['second_hp']}/{record['second_width']}")
        if "score" in record and g.frame >= 67237:
            parts.append(f"总分 {record['score']}")
        print(" · ".join(parts), flush=True)

    view = None
    if args.watch:
        lesson = zh.spectate.Lesson("孟获与赛马", END, CUES)
        view = MengHuoViewer(title=lesson.title, mode="回放", lesson=lesson,
                            speed=args.speed, paused=args.paused, start_at=args.start_at)
    elif zh.replay.read_ram is None:
        print("未找到 kov2_state.py，只核对关键画面。", flush=True)
    try:
        while True:
            try:
                with zh.PGM(args.roms, region=0, exe=args.exe) as g:
                    results = play(g, every=args.every, preview=view.preview if view else None,
                                   checkpoint=None if view else show)
                if view:
                    view.finish()
                else:
                    print(f"孟获与赛马共 {len(results)} 个检查点通过，第四章开场 F{END}。")
                break
            except zh.spectate._Restart:
                continue
    except zh.spectate.SpectatorClosed:
        pass
    finally:
        if view:
            view.close()


def main(argv=None):
    try:
        run(_args(argv))
    except (OSError, RuntimeError, ValueError, BadZipFile, zh.spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
