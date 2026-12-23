"""大陆 204 第三章双打，从井口继续，交水再战、冲撞取真·方天画戟和收服张郃。"""
import argparse
import json
from pathlib import Path
from zipfile import BadZipFile
from zlib import crc32

if __package__:
    from . import longban, replay, spectate
    from .pgm import PGM, keymask
else:
    import longban
    import replay
    import spectate
    from pgm import PGM, keymask

try:
    if __package__:
        from .kov2_state import item_ready, read_hud
    else:
        from kov2_state import item_ready, read_hud
except ModuleNotFoundError as exc:
    if exc.name.rsplit(".", 1)[-1] != "kov2_state":
        raise
    read_hud = item_ready = None


LOG = Path(__file__).with_name("zhanghe.json")
START, FORK, LOOT, PICK = 55367, 59762, 60521, 60668
HALBERD, PEAR, WATER = "0x025C", longban.PEAR, replay.WATER
TOKEN = "0x0233"
DRINK = 60811
FIRST_SCORE = (3001900, 2196400)


def point(crc, text, boss, *, hp=(48, 16), water=(0, 1), weapon2=PEAR, **fields):
    return longban.mark(crc, text, boss=boss, boss_name="张郃", boss_width=704, hp=hp,
                        water=water, weapon1=longban.FAN, weapon2=weapon2,
                        armor=longban.EQUIPPED, lives=(2, 2), **fields)


def after(crc, text, **fields):
    return longban.mark(crc, text, hp=(48, 16), water=(0, 0), gauge=(0, 3), halberd=(0, 1),
                        weapon2=PEAR, armor=longban.EQUIPPED, score=FIRST_SCORE, **fields)


CHECKS = {
    55458: point(0x6471c729, "孔明投烟雾弹，神龙古水仍是两人各一瓶", 704,
                 water=(1, 1), smoke=(1, 1), score=(2991600, 2060100)),
    55545: point(0x700a78de, "孔明向右出招，血赵云跟进", 685, water=(1, 1)),
    57566: point(0xefe901b7, "骑兵也在场，认准张郃的血条", 309, water=(1, 1)),
    58465: point(0x33739076, "孟获也有血条，张郃还剩 30 像素", 30, water=(1, 1)),
    58564: point(0xda455051, "张郃首次血条归零，两瓶神龙古水都还在", 0,
                 water=(1, 1), score=FIRST_SCORE, slots=(7, 7)),
    58655: point(0x4ef2975c, "先停手，等张郃开口", 0, water=(1, 1)),
    58762: point(0x8040e93a, "张郃表示不服，准备让孔明交水", 0, water=(1, 1), prompt="dialogue"),
    58860: point(0x7d21b370, "等对话提示再行动，确认孔明包里有水", 0,
                 water=(1, 1), prompt="dialogue", slots=(7, 7)),
    58894: point(0xcc5050a4, "孔明道具盘已高亮神龙古水", 0,
                 water=(1, 1), selected1=WATER, panel1="items", slots=(7, 7)),
    58909: point(0x5ad8557a, "孔明按 B+C 交出一瓶，水已落在张郃附近", 0,
                 loot=(WATER, 160, 210), slots=(6, 7)),
    58920: point(0xa17c5b75, "地上的水消失，再看对话确认结果", 0, loot=None, slots=(6, 7)),
    58971: point(0x57f244fe, "诸葛亮提到神龙古水，2P 仍有一瓶", 0,
                 prompt="dialogue", slots=(6, 7)),
    59032: point(0xaa4098da, "孔明邀张郃再战，准备推进对话", 0, prompt="dialogue"),
    59179: point(0x70fe78f6, "张郃回应，血条回升至 115", 115, prompt="dialogue"),
    59243: point(0x32792841, "张郃血条回升至 179，两人准备向上", 179, prompt="dialogue"),
    59379: point(0x599519fa, "张郃恢复至 234，双人退到上方", 234, score=FIRST_SCORE),
    59463: point(0x76a62b16, "血赵云沿下方接近，孔明与他错开", 234),
    59517: point(0xc17adcf9, "张郃剩 226，暂时还没有戟掉落", 226, loot=None),
    59621: point(0x330d6df2, "张郃在右侧，等他起身再找机会", 226),
    59676: point(0x32fa98a1, "两人上下错开，留出冲刺路线", 226),
    59715: point(0xbbfb262a, "张郃贴近，孔明向左避开", 226),
    FORK: point(0xfb8a4b5c, "从这里比较两种取戟走位，血条 48／16", 226,
                halberd=(0, 0), slots=(6, 7), score=FIRST_SCORE),
    60011: point(0x3e0da69b, "张郃在右边，孔明和血赵云上下分开", 208),
    60245: point(0x6024a360, "双方仍在移动，别把冲刺输入次数当成命中次数", 208, loot=None),
    60479: point(0x483bd10e, "孔明在下，血赵云已在上方让开", 188, loot=None),
    60512: point(0xdf9ec188, "孔明向右冲到张郃身边，准备接右+A", 188, loot=None, halberd=(0, 0)),
    LOOT: point(0x25f42120, "孔明撞中，真·方天画戟已落地，尚未入袋", 187,
                loot=(HALBERD, 340, 213), halberd=(0, 0)),
    60541: point(0x38856094, "戟的位置已变化，孔明让位，血赵云准备接近", 178,
                 loot=(HALBERD, 304, 213), halberd=(0, 0), slots=(6, 7)),
    PICK: point(0x70ee5528, "血赵云已捡到戟，手上仍是红缨梨花枪，神龙古水还剩一瓶", 178,
                loot=None, halberd=(0, 1), pear=(0, 0), slots=(6, 8),
                selected2=longban.BOOK, score=FIRST_SCORE),
    60769: point(0xcd23956d, "2P 拾戟后仍有一瓶水，先继续压制张郃", 140,
                 gauge=(0, 0), halberd=(0, 1), slots=(6, 8)),
    60800: point(0x3ec471da, "血赵云打开道具盘，高亮自己的神龙古水", 140,
                 water=(0, 1), selected2=WATER, panel2="items", gauge=(0, 0)),
    DRINK: point(0xf42c3f64, "关盘确认神龙古水只剩一瓶，张郃已经收过水", 140,
                 water=(0, 1), slots=(6, 8), selected2=WATER, gauge=(0, 0), can_drink=True),
    60853: point(0xbe510f0c, "血赵云按 D 喝水，气从零格升到五格", 140,
                 water=(0, 0), slots=(6, 7), gauge=(0, 5), halberd=(0, 1), selected2=replay.FIRE, can_drink=False),
    60943: point(0x9dd9cae7, "血赵云下接上+B，气剩四格", 120, water=(0, 0), gauge=(0, 4)),
    61132: point(0x71b16102, "双人把张郃压在右侧，2P 还剩四格气", 81, water=(0, 0), gauge=(0, 4)),
    61460: point(0x8788e27d, "2P 气剩三格，张郃仍有 81 像素血", 81, water=(0, 0), gauge=(0, 3)),
    62080: point(0x5d8f8f5b, "双人继续出手，张郃血条只剩 20 像素", 20, water=(0, 0), gauge=(0, 3)),
    62196: point(0xb7831333, "张郃第二次血条归零，孟获仍在场", 0, water=(0, 0), token=(0, 0)),
    62358: point(0x19b23879, "张郃倒地，尚未取得将军令", 0, water=(0, 0), token=(0, 0), panel2="items"),
    62426: point(0x9d8db6fd, "张郃开口，停手看完对话", 0, water=(0, 0), prompt="dialogue"),
    62511: point(0x664446af, "张郃认服，接下来让孔明去接令", 0, water=(0, 0), prompt="dialogue"),
    62601: point(0x88cf5047, "对话结束前，孔明还空着两格", 0, water=(0, 0), slots=(6, 7)),
    62698: after(0xff2f0c76, "孔明靠近地面道具，令还没进包", token=(0, 0), slots=(6, 7)),
    62743: after(0x8c29e13f, "1P 拾取张郃令，已占第七格", token=(1, 0), token_slot=(7, None), slots=(7, 7)),
    62773: after(0xd4d73294, "孔明道具盘高亮张郃令，血赵云手持红缨梨花枪、包里有真·方天画戟",
                 token=(1, 0), token_slot=(7, None), slots=(7, 7), selected1=TOKEN,
                 panel1="items", weapon1=longban.FAN, form1=None),
}

KEEP_WATER = {
    60853: point(0x065d069f, "不按 D，2P 仍是零整格，背包满八格", 140,
                 water=(0, 1), slots=(6, 8), gauge=(0, 0), halberd=(0, 1),
                 selected2=WATER, can_drink=True),
}

SWAP = {
    60106: point(0xd43f08ea, "孔明打开道具盘，选中金珠", 184, panel1="items", selected1=longban.GOLD),
    60324: point(0xe6d10f2a, "孔明受伤，血条从 48 降到 31", 142, hp=(31, 16)),
    61304: point(0x0e6decfb, "戟掉在左下方，孔明只剩 13 像素血", 67, hp=(13, 16),
                 loot=(HALBERD, 162, 205), halberd=(0, 0)),
    61370: point(0xe4bc9016, "戟还在地上，留意画面卷动", 66, hp=(13, 16),
                 loot=(HALBERD, 246, 205), halberd=(0, 0)),
    61425: point(0x09cd02d4, "2P 已拾取，血条剩 7 像素", 66, hp=(13, 7),
                 halberd=(0, 1), loot=None, slots=(6, 8)),
    61526: point(0xbe1af34a, "2P 高亮真·方天画戟，手持红缨梨花枪", 66, hp=(13, 7),
                 panel2="items", selected2=HALBERD, halberd=(0, 1), pear=(0, 0)),
    61573: point(0xbdea915d, "按 D 换上真·方天画戟，红缨梨花枪回到包里", 66, hp=(13, 7),
                 weapon2=HALBERD, selected2=PEAR, halberd=(0, 0), pear=(0, 1)),
    61620: point(0xa8450c2a, "再按 D 换回红缨梨花枪，真·方天画戟进包", 66, hp=(13, 7),
                 selected2=HALBERD, halberd=(0, 1), pear=(0, 0), slots=(6, 8)),
}

RECRUIT = {
    62839: after(0x99552b09, "孔明已化身张郃，令牌消耗一枚",
                 token=(0, 0), slots=(6, 7), form1="张郃"),
}

END = max(CHECKS)
CUES = ((1, "冷启动"), (START, "出井"), (55458, "烟雾弹"), (58465, "首轮收尾"),
        (58564, "首轮归零"), (58860, "开盘交水"), (58909, "神龙古水落地"),
        (59032, "张郃复战"), (59379, "换线"), (FORK, "取戟路线"),
        (60479, "孔明冲撞"), (LOOT, "真·方天画戟落地"), (60541, "血赵云接近"), (PICK, "核对背包"),
        (60769, "血赵云喝水"), (60853, "五格气"), (62080, "再战收尾"),
        (62358, "张郃认服"), (62698, "拿令"), (END, "查令与变身"))

LABELS = (
    (55458, "1P 按 C 重新选烟雾弹，收盘再按 D，保留神龙古水"),
    (55545, "孔明下、右下、右+A，血赵云错开接招"),
    (57566, "双人轮替进攻，看到对手逼近就转向格挡"),
    (58465, "留意骑兵与孟获，继续看张郃的血条"),
    (58564, "孔明向左出招，血赵云下接上+A"),
    (58860, "张郃倒下后两人停手，等对话提示"),
    (58894, "1P 按 A 推进对话，按 C 开盘，本局按左上选神龙古水"),
    (58909, "1P 按 C 收盘，等 6 帧，按 B+C 5 帧丢出神龙古水"),
    (59032, "确认地上的神龙古水消失，等孔明提出再战"),
    (59243, "1P 按 A 推进对话，观察张郃血条回升"),
    (59379, "两人一起按上 136 帧，从上方绕开"),
    (59517, "孔明与血赵云上下分开，2P 尝试向右冲撞"),
    (FORK, "绕开追击，注意看张郃起身位置"),
    (60011, "轮流向右冲，错开站线，再向上拉开"),
    (60479, "格挡与换线交替，血赵云转到上方"),
    (60512, "1P 上 18 帧、右 4 帧、松 4 帧、右 7 帧"),
    (LOOT, "1P 右+A 4 帧，2P 按上让出下方路线"),
    (60541, "看画面下方的戟，先别离开"),
    (60634, "孔明右上让开，血赵云从上方移到下方"),
    (PICK, "2P 按 A 4 帧后松手，检查背包和手持武器"),
    (60769, "孔明左+C 掩护，2P 用红缨梨花枪压制"),
    (60800, "2P 按 C 开盘，右上选神龙古水"),
    (60853, "2P 收盘后按 D 喝水，确认五格气"),
    (60943, "2P 向右 35 帧，下 4 帧、上+B 4 帧"),
    (61132, "压到右侧，留意张郃浮空和剩余气格"),
    (61460, "2P 继续出招，观察他实际消耗的气格"),
    (62080, "两人轮流反击，别把孟获的血条当作张郃"),
    (62196, "孔明连续按 A，再下、右下、右+A 收尾"),
    (62358, "留意张郃倒地，等投降对话"),
    (62601, "两人向右接近，松手看张郃认服"),
    (62698, "1P 按 A 推进对话，上移再往左下找令"),
    (62743, "孔明向下 17 帧，松 4 帧，再按 A 4 帧拾取"),
    (62773, "孔明按 C 开盘，左上高亮第七格的张郃令"),
)


def read_inputs(path=LOG):
    """The branch shares the main input through FORK. Neither stream contains saves."""
    data = json.loads(Path(path).read_text(encoding="ascii"))
    if type(data) is not dict or set(data) != {"main", "swap", "recruit"}:
        raise ValueError("需要主线、换戟和变身三组输入")
    for name, frames in (("main", END-START), ("swap", max(SWAP)-FORK), ("recruit", max(RECRUIT)-END)):
        rows = data[name]
        if type(rows) is not list:
            raise ValueError("按键记录应为数组")
        total = 0
        for row in rows:
            if type(row) is not list or len(row) != 3 or not all(type(x) is int for x in row):
                raise ValueError("每组按键应包含三个整数")
            n, a, b = row
            if not 1 <= n <= 36000:
                raise ValueError("按键持续时间越界")
            keymask(a)
            keymask(b)
            total += n
        if total != frames:
            raise ValueError(f"{name} 按键总帧数应为 {frames}，实际为 {total}")
    return data


def _summary(state):
    info = longban._summary(state)
    if item_ready is not None:
        info["can_drink"] = item_ready(state, 2, WATER, 1)
    boss = state.get("boss") or {}
    info.update(boss=boss.get("hp_pixels"), boss_width=boss.get("hp_width"),
                boss_name=boss.get("name"), prompt=state.get("prompt"))
    for field, code in (("halberd", HALBERD), ("smoke", replay.SMOKE), ("token", TOKEN)):
        info[field] = tuple(sum(it["count"] for it in state["players"][seat]["item_candidates"]
                                if it["id"] == code) for seat in (1, 2))
    info["form1"] = state["players"][1].get("form_hint")
    info["token_slot"] = tuple(next((it["slot"] for it in state["players"][seat]["item_candidates"]
                                     if it["id"] == TOKEN), None) for seat in (1, 2))
    info["loot"] = next(((d["item_id"], d.get("center_x"), d.get("lane_y"))
                         for d in state["drops"] if d["item_id"] in (WATER, HALBERD)), None)
    return info


def _observe(g, branch, mark):
    pixels = g.screen()
    actual = crc32(pixels)
    if actual != mark.crc:
        raise RuntimeError(f"第 {g.frame} 帧画面不同步，实际 {actual:08x}，参考 {mark.crc:08x}")
    label = ("对照 · " if branch != "main" else "") + mark.text
    record = {"frame": g.frame, "branch": branch, "lesson": label, "picture_crc32": f"{actual:08x}"}
    if replay.read_ram is None or not mark.fields:
        return record
    try:
        info = _summary(replay.read_ram(g.ram()))
    except RuntimeError as exc:
        raise RuntimeError(f"第 {g.frame} 帧{exc}") from exc
    for field, target in mark.fields.items():
        if field not in info:
            raise RuntimeError(f"第 {g.frame} 帧缺少 {field}，请更新配套的 kov2_state.py")
        if info[field] != target:
            raise RuntimeError(f"第 {g.frame} 帧 {field} 不符，实际 {info[field]}，参考 {target}")
        record[field] = info[field]
    if read_hud is not None:
        hud = read_hud(pixels)
        hp = tuple(hud["players"].get(i, {}).get("hp_pixels") for i in (1, 2))
        boss = (hud.get("boss") or {}).get("hp_pixels")
        if hp != info["hp"] or ("boss" in mark.fields and boss != info["boss"]):
            raise RuntimeError(f"第 {g.frame} 帧画面血条和状态记录不一致")
    record.update(score=info["score"], hp_pixels=info["hp"], gauge_full=info["gauge"])
    return record


def _check_options(every):
    if type(every) is not int or every not in (1, 4):
        raise ValueError("预览间隔只能为 1 帧或 4 帧")
    if longban.END != START:
        raise ValueError("需要从相同的取甲路线接入，请检查 longban.py 的版本")


def _play_tail(g, data, preview, every, swap, recruit, checkpoint, compare_drink=False):
    if (g.frame != START or g.region != 0 or g.fps != 60
            or crc32(g.screen()) != longban.CHECKS[START].crc):
        raise ValueError(f"需要从大陆 204 双打取甲主线的第 {START} 帧续播")
    records = []
    trials = {}
    if swap:
        trials[FORK] = "swap", SWAP, "另一条取戟路线，随后演示换装"
    if compare_drink:
        # The same 42 frames as the main log, omitting only 2P's four-frame D.
        data = dict(data, keep_water=[(29, 288, 0), (13, 0, 0)])
        trials[DRINK] = "keep_water", KEEP_WATER, "这次不喝神龙古水，核对 2P 的气和空格"
    if recruit:
        trials[END] = "recruit", RECRUIT, "关盘按 D，查看张郃变身"

    def run(branch, checks, title=""):
        upcoming = iter(sorted(checks))
        point_at = next(upcoming)
        branch_caption = "对照 · " + title
        for count, a, b in data[branch]:
            until = g.frame + count
            while g.frame < until:
                stop = min(until, point_at) if point_at is not None else until
                if preview is not None:
                    stop = min(stop, g.frame + every - g.frame % every)
                g.step(stop-g.frame, a, b)
                frame = g.frame
                if frame != stop:
                    raise RuntimeError(f"机台未到达第 {stop} 帧")
                if frame == point_at:
                    result = _observe(g, branch, checks[frame])
                    records.append(result)
                    if checkpoint is not None:
                        checkpoint(g, result.copy())
                    if branch != "main":
                        branch_caption = result["lesson"]
                    point_at = next(upcoming, None)
                if preview is not None and (frame % every == 0 or frame in checks):
                    label = branch_caption if branch != "main" else next(
                        text for end, text in LABELS if frame <= end)
                    preview(g, a, b, label)
                if branch == "main" and frame in trials:
                    g.save(29)
                    try:
                        run(*trials[frame])
                    finally:
                        g.load(29)
                    if g.frame != frame or crc32(g.screen()) != CHECKS[frame].crc:
                        raise RuntimeError(f"未能恢复第 {frame} 帧的对照起点")
                    if frame == END and preview is not None:
                        preview(g, a, b, "已恢复原现场，孔明保留张郃令")
        if point_at is not None or g.frame != max(checks):
            raise RuntimeError("按键记录与教学终点不一致")

    run("main", CHECKS)
    return records


def resume(g, *, preview=None, every=1, swap=False, recruit=False, compare_drink=False, checkpoint=None):
    """Continue the verified end of longban in the same live session."""
    _check_options(every)
    return _play_tail(g, read_inputs(), preview, every, swap, recruit, checkpoint, compare_drink)


def play(g, *, preview=None, every=1, swap=False, recruit=False, compare_drink=False, checkpoint=None):
    """Run the cold-start main line, optionally comparing the alternative with slot 29."""
    _check_options(every)
    data = read_inputs()
    longban.play(g, preview=preview, every=every, compare=False)
    return _play_tail(g, data, preview, every, swap, recruit, checkpoint, compare_drink)


class ZhangHeViewer(longban.LongbanViewer):
    def preview(self, g, p1mask, p2mask, label):
        if g.frame in CHECKS or g.frame in SWAP or g.frame in RECRUIT:
            self._force = True
        super().preview(g, p1mask, p2mask, label)

    def _refresh(self, masks, label, state):
        super()._refresh(masks, label, state)
        if self.frame <= START:
            return
        first = state.get("players", {}).get(1)
        if first:
            bag = self._values["bag1"].replace("0233×", "张郃令×")
            if first.get("form_hint") == "张郃":
                bag = "化身张郃   " + bag
            self._put("bag1", bag, self._card_width-24)
        player = state.get("players", {}).get(2)
        if not player:
            return
        bag = self._values["bag2"].replace("025C×", "真·方天画戟×")
        if player.get("weapon_id_hint") == HALBERD:
            bag = "手持真·方天画戟   " + bag
        self._put("bag2", bag, self._card_width-24)
        self._caption_line()


def _args(argv):
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("roms", type=Path, help="自己已有的游戏与 BIOS 压缩包所在目录")
    p.add_argument("--exe", type=Path, help="本机构建的 kov2pgm.exe，或设置 KOV2_PGM_EXE")
    p.add_argument("--watch", action="store_true", help="打开中文观战窗口")
    p.add_argument("--start-at", type=int, default=START, metavar="F", help="快进到主线帧，默认出井后")
    p.add_argument("--swap", action="store_true", help="先比较耗血更多的取戟与换装路线")
    p.add_argument("--recruit", action="store_true", help="拿令后演示孔明化身张郃，随后恢复原现场")
    p.add_argument("--compare-drink", action="store_true", help="在给张郃交水后，比较 2P 保留和自饮的气与空格")
    p.add_argument("--main-only", action="store_true", help="只放主线，不用存档槽，默认开启")
    p.add_argument("--paused", action="store_true", help="定位后暂停")
    p.add_argument("--speed", default="1", choices=("0.25", "0.5", "1", "2", "4", "8", "max"))
    p.add_argument("--every", type=int, choices=(1, 4), default=1, help="预览间隔")
    args = p.parse_args(argv)
    if args.main_only and (args.swap or args.recruit or args.compare_drink):
        p.error("--main-only 不能和对照参数同用")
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
        text = f"F{g.frame} · {record['lesson']} · 画面已匹配"
        if "hp_pixels" in record:
            text += f" · 血条 {record['hp_pixels']} · 神龙古水 {record['water']} · 整格气 {record['gauge_full']}"
        if "boss" in record:
            text += f" · 张郃 {record['boss']}/{record['boss_width']}"
        print(text, flush=True)

    view = None
    if args.watch:
        lesson = spectate.Lesson("张郃与真·方天画戟", END, CUES)
        view = ZhangHeViewer(title=lesson.title, mode="回放", lesson=lesson, speed=args.speed,
                             paused=args.paused, start_at=args.start_at)
    elif replay.read_ram is None:
        print("未找到 kov2_state.py，只核对关键画面。", flush=True)
    try:
        while True:
            try:
                with PGM(args.roms, region=0, exe=args.exe) as game:
                    records = play(game, swap=args.swap, recruit=args.recruit, every=args.every,
                                   compare_drink=args.compare_drink,
                                   preview=view.preview if view else None,
                                   checkpoint=None if view else show)
                if view:
                    view.finish()
                else:
                    print(f"张郃战 {len(records)} 个检查点通过，主线结束于 F{END}。")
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
    except (OSError, RuntimeError, ValueError, BadZipFile, spectate.TclError) as exc:
        raise SystemExit(f"回放已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
