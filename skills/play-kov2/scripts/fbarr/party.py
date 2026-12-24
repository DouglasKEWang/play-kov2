"""大陆 204 三人或四人开局。通过机台菜单设置人数，验证阵容后停在首战。"""
import argparse
from dataclasses import dataclass
from pathlib import Path
from zipfile import BadZipFile
from zlib import crc32

if __package__:
    from . import duo, spectate
    from .pgm import PGM, SIZE, keymask
else:
    import duo
    import spectate
    from pgm import PGM, SIZE, keymask


END = {3: 5924, 4: 5948}
TEAMS = {
    3: ((5, "孔明"), (11, "血赵云"), (1, "张飞")),
    4: ((5, "孔明"), (11, "血赵云"), (3, "黄忠"), (1, "张飞")),
}
RELEASED = (0, 0, 0, 0)
PANEL_FRAME = 6002
ITEMS = {"0x022C": "烟雾弹", "0x022A": "金珠", "0x022D": "铁莲花", "0x022B": "火焰弹"}
PANEL_ITEMS = (("0x022C", 3), ("0x022A", 3), ("0x022D", 4), ("0x022B", 4))
# The BIOS displays a live date and clock along the bottom. Keep only the top
# 176 rows of its main menu. The operator menu has no clock and includes EXIT.
UPPER_ONLY = {1464, 1730, 1806, 1975}
MENU = {
    1464: 0xa0e58ed4, 1521: 0x2ab72273, 1616: 0xcc874a5e, 1635: 0x8bf8b756,
    1711: 0x64693e08, 1730: 0x17cc7639, 1806: 0x10241cf9, 1975: 0xab53e7f8,
    2785: 0xbf1ed5ca,
}
# Measured pictures for the two lines. Verify the actual seats independently
# once the fight starts. A fourth JOIN IN sign does not count as a fourth player.
LEGACY_PICTURES = {
    3: {2859: 0x91517f6a, 3719: 0x34993cc3, 3791: 0x380033ef, 3883: 0x0f986f42,
        3979: 0x8195b50c, 4003: 0x04457784, 4237: 0x8461ad74},
    4: {2859: 0x79cb4afa, 3341: 0xbbe9afa8, 3401: 0x79b5768b, 3719: 0xf9208201,
        3767: 0xa9f88ea1, 3859: 0x5517c16a, 3931: 0x939d4125, 4027: 0x2fb2a635,
        4261: 0x3b84ee4d},
}


PICTURES = {
    3: {2859: 0x91517f6a, 3719: 0x34993cc3, 3743: 0xf88cf890, 3791: 0x718bd4f5,
        3815: 0x0f9a562e, 3863: 0xdd7ff69f, 3899: 0x98ae7fa8, 3947: 0x011630ec,
        4003: 0x8b1806e6, 4237: 0xf5b022dd},
    4: {2859: 0x79cb4afa, 3341: 0xbbe9afa8, 3401: 0x79b5768b, 3719: 0xf9208201,
        3743: 0xb5e8947a, 3791: 0x3cefb81f, 3815: 0xc223e8ec, 3863: 0xb7daa9b0,
        3899: 0x5517c16a, 3947: 0x6bb36fc3, 4027: 0xa0efd757, 4261: 0xc85a585e},
}
UNLOCKS = dict(zip((3791, 3863, 3947), duo.selection.ITEMS))


@dataclass(frozen=True)
class Stage:
    end: int
    label: str
    rows: tuple


def _steps(*rows):
    """Return (duration, four independent masks) pairs. Missing players are idle."""
    return tuple((n, tuple(keymask(k) for k in seats) + (0,)*(4-len(seats)))
                 for n, *seats in rows)


def schedule(players=4, *, legacy=False):
    """Create the input sequence. None denotes the single hardware Diagnostics 1 pulse."""
    if type(players) is not int or players not in TEAMS:
        raise ValueError("开局人数只接受 3 或 4")
    down = _steps((4, "down"), (15,))
    select = _steps((4, "a"), (15,))

    def together(n, key):
        return _steps((n, *([key]*players)))

    join = together(4, "start")
    three = players == 3
    ready = 4003 if three else 4027
    if legacy:
        first = 3791 if three else 3767
        portraits = (
            Stage(first, "旧记录定位普通马超", _steps((4, "right", "left"), (20,),
                  (4, "right", "up"), (20,)) + _steps((4, "right"), (20,))*int(three)),
            Stage(first+92, "旧记录仅输入真方天画戟", _steps(*duo.BCD)*6 + _steps((44,))),
            Stage(3979 if three else 3931, "普通孔明", _steps((4, "left"), (20,))*(4 if three else 3)),
            Stage(ready, "参战席就位", _steps((4, 0, 0, "right"), (20,))*(1 if three else 4)),
        )
    else:
        entries = []
        for (moves, chord), hero, (end, item) in zip(duo.selection.groups(players),
                                                     duo.selection.CURSORS, UNLOCKS.items()):
            entries.append(Stage(end-48, f"1P 移到{hero}", _steps(*moves)))
            entries.append(Stage(end, f"1P 六次 B+C+D，核对{item}", _steps(*chord)))
        portraits = (*entries, Stage(ready, "1P 选普通孔明，3P 定位，其余席位保持",
                     _steps((4, "left"), (4,))*(4 if three else 3)
                     + _steps((4, 0, 0, "right"), (4,))*(1 if three else 4)
                     + _steps((16 if three else 24,))))
    stages = (
        Stage(1300, "等待本地机台启动", _steps((1300,))),
        Stage(1304, "所有玩家松手，触发一次 Diagnostics 1", ((4, None),)),
        Stage(1464, "检查主菜单 MAIN MENU", _steps((160,))),
        Stage(1521, "1P 下两次，按 A 进入 OPERATOR SETTING", down*2 + select),
        Stage(1616, "1P 下五次，确认 PLAYER MODE 为 2 PLAYERS", down*5),
        Stage(1635, "按 A 一次，确认改为 4 PLAYERS", select),
        Stage(1711, "1P 下四次，选中机台设置的 EXIT", down*4),
        Stage(1730, "按 A 返回主菜单", select),
        Stage(1806, "1P 下四次，选中主菜单的 EXIT", down*4),
        Stage(1975, "按 A 退出设置，等待重新启动", select + _steps((150,))),
        Stage(2785, "等到投币画面", _steps((810,))),
        Stage(2859, f"仅给 1P 至 {players}P 同时投币", together(4, "coin") + _steps((70,))),
        Stage(3341, "参战席同时按两次开始，进入模式选择",
              join + _steps((290,)) + join + _steps((184,))),
        Stage(3401, "1P 输入隐藏角色指令，选择 N 模式多人连段", _steps(*duo.ROSTER)),
        Stage(3719, "1P 确认模式，参战席再次按开始加入",
              _steps((4, "a"), (120,)) + join + _steps((146,)) + join + _steps((40,))),
        *portraits,
        Stage(ready+234, "所有参战席同时按 A 确认", together(4, "a") + _steps((230,))),
        Stage(END[players], "等待第一章，核对实际参战玩家",
              _steps((125,)) + together(20, "a") + _steps((990,)) + together(6, "a")
              + _steps((72,)) + join + _steps((470,))),
    )
    frame = 0
    for block in stages:
        frame += sum(n for n, _ in block.rows)
        if block.end != frame:
            raise RuntimeError(f"输入计划与检查点不符，预期 F{block.end}，计算得到 F{frame}")
    return stages


PANEL_STEPS = (
    Stage(5962, "四路同时散开，左、右、下、上", _steps((14, "left", "right", "down", "up"))),
    Stage(5974, "全员松开 12 帧", _steps((12,))),
    Stage(5978, "四路同时按 C 4 帧", _steps((4, "c", "c", "c", "c"))),
    Stage(PANEL_FRAME, "全员松开 24 帧，确认四个物品盘", _steps((24,))),
)


def _signature(raw, frame):
    if len(raw) != SIZE[0]*SIZE[1]*4:
        raise ValueError("需要 448×224 的原始 BGRX 画面")
    if frame in UPPER_ONLY:
        raw = raw[:SIZE[0]*176*4]
    return crc32(raw)


def _verify_team(state, players):
    live = state["players"]
    expected = TEAMS[players]
    if state.get("chapter") != 1 or set(live) != set(range(1, players+1)):
        raise RuntimeError(f"未确认第一章 {players} 人开局，实际活跃席位为 {sorted(live)}")
    for seat, (code, name) in enumerate(expected, 1):
        player = live[seat]
        if player.get("character_id") != code:
            found = player.get("character_name") or player.get("character_id")
            raise RuntimeError(f"{seat}P 的角色不符，预期 {name}，实际 {found}")
    return state


def _verify_panels(state):
    _verify_team(state, 4)
    for seat, expected in enumerate(PANEL_ITEMS, 1):
        p = state["players"][seat]
        found = p.get("hud_item_id"), p.get("hud_item_count")
        if p.get("open_panel") != "items" or found != expected:
            raise RuntimeError(f"未确认 {seat}P 已开盘并选中 {ITEMS[expected[0]]} ×{expected[1]}")
    return state


def _preflight(g, at, every):
    if type(every) is not int or every not in (1, 4):
        raise ValueError("预览间隔只能是 1 或 4 帧")
    if g.frame != at or g.region != 0 or g.fps != 60 or getattr(g, "closed", False):
        raise ValueError(f"需要大陆 M204 60 Hz 本地实例，当前帧必须为 F{at}")
    if spectate.replay.read_ram is None:
        raise RuntimeError("需要配套的 kov2_state.py 验证参战席位")


def start(g, players=4, *, preview=None, every=4, checkpoint=None, legacy=False):
    """Advance an unused, private China M204 session, then return the verified live state.

    The caller retains g. No closing, saving or loading here. Both callbacks must
    be read-only. preview(g, (mask1, mask2, mask3, mask4), label) sees the inputs,
    and checkpoint(g, record) receives one record per stage.
    """
    stages = schedule(players, legacy=legacy)
    _preflight(g, 0, every)
    if not callable(getattr(g, "diagnostics", None)):
        raise RuntimeError("缺少 diagnostics()，请使用配套的 pgm.py 和新构建的机台程序")
    return _run(g, players, stages, preview, every, checkpoint, legacy=legacy)


def open_panels(g, *, preview=None, every=4, checkpoint=None):
    """Optional four-seat demonstration. Advance F5948 to F6002 and leave all menus open."""
    _preflight(g, END[4], every)
    _verify_team(spectate.replay.read_ram(g.ram()), 4)
    return _run(g, 4, PANEL_STEPS, preview, every, checkpoint)


def _run(g, players, stages, preview, every, checkpoint, *, legacy=False):
    pictures = {**MENU, **(LEGACY_PICTURES if legacy else PICTURES)[players]}
    state = None
    for stage in stages:
        for duration, masks in stage.rows:
            end = g.frame + duration
            while g.frame < end:
                if masks is None:
                    # One pulse even in single-step viewing mode. No player's mask is active.
                    target = end
                    g.diagnostics(duration)
                else:
                    target = min(end, g.frame + every - g.frame % every) if preview else end
                    g.step(target-g.frame, *masks)
                if g.frame != target:
                    raise RuntimeError(f"机台未到达第 {target} 帧，已停止输入")
                if g.frame == stage.end:
                    record = {"frame": g.frame, "lesson": stage.label}
                    if g.frame in pictures:
                        actual = _signature(g.screen(), g.frame)
                        if actual != pictures[g.frame]:
                            raise RuntimeError(f"第 {g.frame} 帧画面与参考不同，已停止输入。{stage.label}")
                        record["signature"] = f"{actual:08x}"
                    if not legacy and (g.frame in UNLOCKS or g.frame == END[players]-1921):
                        count = sum(at <= g.frame for at in UNLOCKS)
                        duo.selection.verify(g.frame, g.ram(), count)
                        record["unlocked"] = duo.selection.ITEMS[:count]
                    if g.frame == END[players]:
                        state = _verify_team(spectate.replay.read_ram(g.ram()), players)
                        record["team"] = tuple(name for _, name in TEAMS[players])
                    if g.frame == PANEL_FRAME:
                        state = _verify_panels(spectate.replay.read_ram(g.ram()))
                        record["items"] = tuple(f"{ITEMS[code]} ×{n}" for code, n in PANEL_ITEMS)
                    if checkpoint:
                        checkpoint(g, record)
                if preview and (g.frame % every == 0 or g.frame == stage.end):
                    label = "第一章开战，全部参战席位已确认" if g.frame == END[players] else stage.label
                    preview(g, masks or RELEASED, label)
    return state


def _lesson(players, panels=False):
    checkpoints = schedule(players)
    cues = tuple((s.end, caption) for s, caption in zip(checkpoints, (
        "诊断键之前", "", "主菜单", "机台设置", "检查原设置", "四人模式", "", "",
        "退出设置", "", "投币前", "检查点数", "选模式", "隐藏武将", "选人",
        "普通庞统", "令旗", "莽张飞", "虎符", "普通马超", "真方天画戟", "全队就位", "确认", "首战",
    )) if caption)
    if panels:
        if players != 4:
            raise ValueError("同时开盘演示只适用于四人阵容")
        cues += ((5974, "四席开盘前"), (PANEL_FRAME, "四盘同开"))
    return spectate.Lesson(f"{players} 人开局", PANEL_FRAME if panels else END[players], cues)


class PartyViewer(spectate.Spectator):
    """The shared spectator controls with a separate input card for every seat."""

    def __init__(self, players=4, *, panels=False, lesson=None, live=False, **options):
        self.count = players
        self._stops = {stage.end for stage in schedule(players)}
        self._buttons = RELEASED
        self._building = False
        if live:
            if panels or lesson is not None:
                raise ValueError("实时练习不能同时播放教学")
            super().__init__(title=f"{players} 人接敌练习", mode="实战", **options)
            return
        lesson = lesson or _lesson(players, panels)
        if panels:
            self._stops.update(stage.end for stage in PANEL_STEPS)
        super().__init__(title=lesson.title, lesson=lesson, mode="开局", **options)

    def preview(self, g, masks, label):
        self._buttons = tuple(masks)
        if g.frame in self._stops:
            self._force = True
        super().preview(g, masks[0], masks[1], label)

    def _layout(self, width, height):
        if self.closed or width < 740 or height < SIZE[1]+228:
            return
        self._building = True
        try:
            super()._layout(width, height)
        finally:
            self._building = False
        left, right, base = self._bounds
        self._party_width = (right-left-18)//4
        canvas = self.canvas
        canvas.create_rectangle(left, base+36, right, base+116, fill=spectate.BG, outline="")
        for n, color in enumerate((spectate.GOLD, spectate.BLUE, spectate.MINT, spectate.PINK), 1):
            x, y = left+(n-1)*(self._party_width+6), base+38
            active = n <= self.count
            color = color if active else spectate.DIM
            canvas.create_rectangle(x, y, x+self._party_width, y+76, fill=spectate.CARD, outline="")
            canvas.create_rectangle(x, y, x+self._party_width, y+3, fill=color, outline="")
            for name, offset, fill, font in (("seat", 17, color, self.bold),
                                           ("input", 40, spectate.INK, self.bold),
                                           ("summary", 62, spectate.DIM, self.small)):
                canvas.create_text(x+10, y+offset, text="", fill=fill, anchor="w",
                                   font=font, tags=f"team_{name}{n}")
        if hasattr(self, "_last"):
            self._refresh(*self._last)
        else:
            self._refresh(RELEASED, "准备冷启动", {})

    def _refresh(self, masks, label, state):
        if self._building:
            return
        ready = self.frame >= END[self.count]
        self._put("chapter", "第一章" if ready else "选人" if self.frame >= 3401 else "准备")
        self._caption, self._detail = label, ""
        for seat, buttons in enumerate(self._buttons, 1):
            active = seat <= self.count
            p = state.get("players", {}).get(seat, {}) if active and ready else {}
            title = f"{seat}P   "
            if active:
                title += ("" if ready else "目标  ") + TEAMS[self.count][seat-1][1]
            else:
                title += "空席"
            hp, life, energy = (p.get(key) for key in ("hp_pixels", "lives_with_current", "gauge_full"))
            summary = "等待入场" if active else "未加入"
            if p:
                summary = "   ".join(f"{key} {value if value is not None else '—'}"
                                     for key, value in (("血", hp), ("命", life), ("气", energy)))
            code = p.get("hud_item_id")
            if p.get("open_panel") == "items" and code in ITEMS:
                summary = f"开盘  {ITEMS[code]} ×{p.get('hud_item_count')}"
            self._put(f"team_seat{seat}", title)
            self._put(f"team_input{seat}", spectate._keys(buttons) if active else "—")
            self._put(f"team_summary{seat}", summary, self._party_width-20)
            bag = spectate._bag(p).replace("022D×", "铁莲花×")
            self._values[f"bag{seat}"] = "背包   " + bag if p else summary
        self._caption_line()

    def _inspect(self, event):
        left, right, base = self._bounds
        seat = None
        if event and left <= event.x < right and base+38 <= event.y <= base+114:
            seat = min(4, 1 + (event.x-left)//(self._party_width+6))
        if seat != self._hover and hasattr(self, "_last"):
            self._hover = seat
            self._caption_line()


def _args(argv):
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("roms", type=Path, help="自己已有的游戏和 BIOS 压缩包所在目录")
    p.add_argument("--exe", type=Path, help="本机新构建的 kov2pgm.exe，也可设 KOV2_PGM_EXE")
    p.add_argument("--players", type=int, choices=(3, 4), default=4, help="参战人数，默认四人")
    p.add_argument("--panels", action="store_true", help="仅四人，开战后继续到四席同时开物品盘")
    p.add_argument("--watch", action="store_true", help="显示四路按键和首战阵容")
    p.add_argument("--start-at", type=int, default=0, metavar="F", help="快进到观战帧")
    p.add_argument("--paused", action="store_true", help="窗口定位后暂停")
    p.add_argument("--speed", default="1", choices=("0.25", "0.5", "1", "2", "4", "8", "max"))
    p.add_argument("--every", type=int, default=1, choices=(1, 4), help="预览间隔")
    args = p.parse_args(argv)
    if args.panels and args.players != 4:
        p.error("--panels 只适用于四人开局")
    end = PANEL_FRAME if args.panels else END[args.players]
    if not 0 <= args.start_at <= end:
        p.error(f"--start-at 应在 0 和 {end} 之间")
    if not args.watch and (args.paused or args.start_at or args.speed != "1" or args.every != 1):
        p.error("--start-at、--paused、--speed 和 --every 用于 --watch")
    args.speed = None if args.speed == "max" else float(args.speed)
    return args


def run(args):
    def show(g, record):
        if "team" in record:
            detail = "、".join(f"{seat}P {name}" for seat, name in enumerate(record["team"], 1))
            print(f"F{g.frame} · 第一章已核对 {detail}", flush=True)
        elif "items" in record:
            print(f"F{g.frame} · 四席同时开盘 · " + "、".join(record["items"]), flush=True)
        elif "signature" in record:
            print(f"F{g.frame} · {record['lesson']} · 画面已核对", flush=True)

    view = None
    if args.watch:
        view = PartyViewer(args.players, panels=args.panels, start_at=args.start_at,
                           paused=args.paused, speed=args.speed)
    try:
        while True:
            try:
                with PGM(args.roms, region=0, exe=args.exe) as game:
                    start(game, args.players, preview=view.preview if view else None,
                          every=args.every, checkpoint=show)
                    if args.panels:
                        open_panels(game, preview=view.preview if view else None,
                                    every=args.every, checkpoint=show)
                if view:
                    view.finish()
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
        raise SystemExit(f"开局已停止，原因是 {exc}") from exc


if __name__ == "__main__":
    main()
