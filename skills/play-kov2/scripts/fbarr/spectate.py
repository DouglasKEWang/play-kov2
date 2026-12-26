"""《三国战纪 2 · 群雄争霸》大陆 204 双打观战。只读当前会话的画面和状态。"""
import argparse
from dataclasses import dataclass
from pathlib import Path
import time
from zipfile import BadZipFile

try:
    import tkinter as tk
    from tkinter import font, TclError
except ImportError:  # Keep the CLI help and offline checks usable on a minimal Python build.
    tk = None
    TclError = RuntimeError

if __package__:
    from . import defense, replay, weapon_data
    from .pgm import PGM, SIZE, KEYS, keymask
else:
    import defense
    import replay
    import weapon_data
    from pgm import PGM, SIZE, KEYS, keymask


W, H = SIZE
BG, CARD, TRACK = "#0c131f", "#162335", "#2b4056"
INK, DIM, MINT, PINK = "#f1f6fd", "#adc0d4", "#64e6c1", "#ff9ca8"
GOLD, BLUE = "#ffd173", "#7ccfff"
SPEEDS = (0.25, 0.5, 1.0, 2.0, 4.0, 8.0, None)
# Use the item panel's wording. A general's name is the summon in this panel.
ITEMS = {
    "0x0212": "青龙神器", "0x0213": "白虎神器", "0x0214": "朱雀神器", "0x0215": "玄武神器",
    "0x0218": "民兵策", replay.WATER: "神龙古水", "0x021C": "威灵仙",
    replay.HERB: "薤叶芸香", "0x021F": "七星灯",
    replay.HORSE: "流马", "0x0221": "木牛", "0x0223": "水兵策", "0x0224": "连环火甲车",
    "0x0225": "孙子兵法", "0x0226": "吴子兵法", "0x0227": "刀兵策",
    "0x0228": "道家密本", "0x0229": "道家法典",
    "0x022A": "金珠", replay.FIRE: "火焰弹", replay.SMOKE: "烟雾弹", "0x022D": "铁莲花",
    "0x022E": "程昱", replay.RECRUIT: "夏侯惇", "0x0231": "徐晃", "0x0232": "许褚",
    "0x0233": "张郃", "0x0234": "牛金", replay.SEAL: "将军印（曹仁）",
    "0x022F": "夏侯渊", "0x0235": "甘宁", "0x0236": "周泰",
    "0x0237": "吕布", "0x0238": "曹操", "0x0239": "虎符", "0x023B": "令旗",
    **{code: name for name, code in weapon_data.IDS.items()},
    **{f"0x02{k:02X}": v[0] for k, v in defense.CATALOG.items()},
}
KEY_NAMES = ("投币", "开始", "↑", "↓", "←", "→", "A", "B", "C", "D")
COMMON = ((1, "冷启动"), (1856, "隐藏武将"), (2330, "马超处按六次"),
          (4479, "第一章"), (replay.FORK, "格挡对照"), (replay.DASH, "冲撞掉水"))
CHAPTER = ((12487, "火焰弹"), (13504, "最后一枚"), (14179, "双人表决"),
           (15494, "再战夏侯惇"), (16553, "收降将"), (replay.CHAPTER_TWO, "第二章"))
TEAM = ((replay.TEAM_START, "八阵图"), (replay.COMBO_FORK, "子龙朱雀"))
ROOM = ((25019, "屋顶密室"), (25720, "龙头机关"), (26156, "开箱取流马"))
RIVER = ((26808, "流马补给"), (28735, "白河投票"), (31851, "河道清兵"),
         (replay.DAM_FORK, "破闸对照"), (34436, "水退再战"), (38353, "曹仁收尾"),
         (38688, "拾取将军印"), (40156, "第二章结算"))
RELAY = tuple(cue for cue in RIVER if cue[0] < replay.RELAY_START) + (
    (replay.RELAY_START, "河道保气"), (replay.RELAY_FORK, "接力对照"),
    (34851, "孔明准备格挡"), (replay.RELAY_CUE, "18 HIT 接雷"), (35120, "双重连击数字"),
    (replay.RELAY_HIT, "23 HIT"),
)
BOLT = ((replay.TEAM_START, "保留气格"), (25108, "落雷术清兵"),
        (25376, "龙头机关"), (25838, "开箱取流马"))

# Retain each checked picture during normal and accelerated playback, including both
# outcomes at the same frame. Seeking can omit intermediate pictures, never verification.
LANDMARKS = frozenset().union(replay.CHECKS, replay.SIGNATURES, replay.CHAPTER_CHECKS,
                             replay.COMBO_CHECKS, replay.LIGHTNING_CHECKS,
                             *replay.RELAY_POINTS.values(),
                             *(part[2] for part in replay.ROOM_PATH.values()))


@dataclass(frozen=True)
class Lesson:
    title: str
    end: int
    cues: tuple
    flag: str = ""


# Only complete recordings belong here. New lessons use a replay() keyword and verified cues.
LESSONS = {
    "": Lesson("格挡取水", replay.FINISH, COMMON),
    "chapter-two": Lesson("火计劝降", replay.CHAPTER_TWO, COMMON + CHAPTER, "chapter_two"),
    "combo": Lesson("八阵图合击", replay.COMBO_END, COMMON + CHAPTER + TEAM, "combo"),
    "room": Lesson("合击取流马", replay.ROOM_END, COMMON + CHAPTER + TEAM + ROOM, "room"),
    "lightning": Lesson("落雷术取流马", replay.LIGHTNING_END, COMMON + CHAPTER + BOLT, "lightning"),
    "relay": Lesson("猛龙出闸接落雷术", replay.RELAY_END, COMMON + CHAPTER + TEAM + ROOM + RELAY, "relay"),
    "river": Lesson("水淹白河", replay.RIVER_END, COMMON + CHAPTER + TEAM + ROOM + RIVER, "river"),
}


class SpectatorClosed(Exception):
    """The viewer was closed during playback. The caller still owns the PGM context."""


class _Restart(Exception):
    """Unwind the current PGM context before replaying from a cold boot."""


def _ppm(raw):
    if len(raw) != W * H * 4:
        raise ValueError("画面尺寸应为 448 × 224 BGRX")
    rgb = bytearray(W * H * 3)
    for channel in range(3):
        rgb[channel::3] = raw[2-channel::4]
    return f"P6\n{W} {H}\n255\n".encode("ascii") + rgb


def _keys(mask):
    buttons = keymask(mask)
    return " + ".join(name for bit, name in zip(KEYS.values(), KEY_NAMES) if buttons & bit) or "松手"


def _bag(player):
    if "item_candidates" not in player:
        return "—"
    items = []
    contents = player["item_candidates"]
    if player.get("spent_seals"):
        contents = sorted(contents + player["spent_seals"], key=lambda it: it["slot"])
    for item in contents:
        code = item["id"]
        name = ITEMS.get(code, code.removeprefix("0x"))
        prefix = "▸" if player.get("hud_item_id") == code else ""
        items.append(f"{prefix}{name}×{item['count']}")
    return "   ".join(items) or "未识别到物品"


def _ratio(value, width):
    if value is None or not width or not 0 <= value <= width:
        return "—", 0
    return f"{value}/{width}", value / width


def _clock(frame):
    minutes, seconds = divmod(frame // 60, 60)
    return f"{minutes:02}:{seconds:02}"


def _speed_text(value):
    return "最快" if value is None else f"{value:g}×"


def _scale(width, height):
    return max(1, min((width - 28) // W, (height - 228) // H))


def _font_family(root):
    families = set(font.families(root=root))
    return next((family for family in ("Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC",
                "Noto Sans CJK SC", "WenQuanYi Micro Hei") if family in families),
                font.nametofont("TkDefaultFont", root=root).actual("family"))


class Spectator:
    """Synchronous on the Tk thread. preview() never steps, saves or restores a game."""

    def __init__(self, *, title="双打实战", mode="实战", speed=1.0, paused=False,
                 lesson=None, start_at=0, visible=True):
        if isinstance(speed, bool) or speed not in SPEEDS:
            raise ValueError("不支持此播放速度")
        if type(start_at) is not int or not 0 <= start_at <= (lesson.end if lesson else 0):
            raise ValueError("起始帧超出本段范围")
        if tk is None:
            raise RuntimeError("当前 Python 缺少 tkinter，请启用 Tcl/Tk 后重试")
        self.title, self.mode, self.lesson = title, mode, lesson
        self._hover = None
        self.speed, self.paused, self.target = speed, paused, start_at or None
        self.closed = self.done = self.neutral = self._restart = self._advance = False
        self.frame = 0
        self._due = self._drawn = self._pumped = 0
        self._force = True
        self._scale = 0
        self.root = r = tk.Tk()
        r.withdraw()
        try:
            r.title("群雄争霸 204    /    " + title)
            r.configure(bg=BG)
            r.protocol("WM_DELETE_WINDOW", self.close)
            self.family = _font_family(r)
            self.small = font.Font(root=r, family=self.family, size=-13)
            self.bold = font.Font(root=r, family=self.family, size=-14, weight="bold")
            self.canvas = tk.Canvas(r, bg=BG, highlightthickness=0, bd=0)
            self.canvas.pack(fill="both", expand=True)
            self.source = tk.PhotoImage(master=r, width=W, height=H)
            self._make_controls()
            r.bind("<KeyPress>", self._key)
            self.canvas.bind("<Configure>", lambda e: self._layout(e.width, e.height))
            self.canvas.bind("<Button-1>", self._click)
            self.canvas.bind("<Motion>", self._inspect)
            self.canvas.bind("<Leave>", lambda event: self._inspect(None))
            # Reserve space for the OS taskbar and window borders.
            factor = min(3, _scale(r.winfo_screenwidth()-30, r.winfo_screenheight()-92))
            width, height = max(780, W*factor+28), H*factor+228
            r.minsize(740, H+228)
            r.geometry(f"{width}x{height}")
            self._layout(width, height)
            if visible:
                r.deiconify()
                r.update_idletasks()
        except BaseException:
            self.close()
            raise

    def _make_controls(self):
        bar = self.bar = tk.Frame(self.root, bg=BG)
        style = dict(font=self.small, fg=INK, bg=TRACK, activeforeground=BG, activebackground=MINT,
                     relief="flat", bd=0, highlightthickness=0, pady=5, padx=10, cursor="hand2")

        def add(text, command):
            button = tk.Button(bar, text=text, command=command, **style)
            button.pack(side="left", padx=(0, 6))
            return button

        def menu(text, choices, command):
            button = tk.Menubutton(bar, text=text, **style)
            popup = tk.Menu(button, tearoff=False, font=self.small, bg=CARD, fg=INK,
                            activebackground=MINT, activeforeground=BG)
            for value, caption in choices:
                popup.add_command(label=caption, command=lambda v=value: command(v))
            button.configure(menu=popup)
            button.pack(side="left", padx=(0, 6))
            return button

        self.play = add("暂停", self.toggle)
        self.play.configure(bg=MINT, fg=BG)
        self.step_button = add("单步", self.step)
        self.rate = menu(_speed_text(self.speed) + "  ▾",
                         [(s, _speed_text(s)) for s in SPEEDS], self.set_speed)
        if self.lesson:
            menu("选段  ▾", [(n, f"{t}   ·   F{n}") for n, t in self.lesson.cues], self.seek)
            self.entry = tk.Entry(bar, width=7, bd=0, highlightthickness=1, bg=CARD, fg=INK,
                                  insertbackground=INK, highlightcolor=MINT, highlightbackground=TRACK,
                                  font=self.bold, justify="center")
            self.entry.pack(side="left", ipady=4, padx=(8, 6))
            self.entry.bind("<Return>", self._jump)
            add("跳至帧", self._jump)
        tk.Label(bar, text="空格 暂停   ·   → 单步   ·   + / − 调速", font=self.small,
                 bg=BG, fg=DIM).pack(side="right")

    def _layout(self, width, height):
        if self.closed or width < 740 or height < H+228:
            return
        c, f = self.canvas, _scale(width, height)
        if f != self._scale:
            self._scale = f
            self.picture = tk.PhotoImage(master=self.root, width=W*f, height=H*f)
            self._copy_image()
        c.delete("all")
        self._values = {}
        pad = max(14, (width - max(740, f*W)) // 2)
        left, right = pad, width - pad
        base = height - 182
        self._bounds = left, right, base
        self.bar.place(x=left, y=height-43, width=right-left, height=34)
        self.bar.lift()

        def text(x, y, value="", color=INK, strong=False, anchor="w", tag=None):
            c.create_text(x, y, text=value, fill=color, anchor=anchor,
                          font=self.bold if strong else self.small, tags=tag or ())

        text(left, 23, "群雄争霸   /   204", INK, True)
        text(left+135, 23, self.title, DIM)
        text((left+right)//2, 23, color=INK, strong=True, anchor="center", tag="chapter")
        text(right-193, 23, color=MINT, strong=True, anchor="e", tag="status")
        text(right, 23, color=DIM, anchor="e", tag="clock")
        c.create_rectangle(left, 46, right, base, fill="#05090e", outline="")
        c.create_image(width//2, (46+base)//2, image=self.picture)
        c.create_rectangle(left, base+8, left+62, base+31, fill=MINT, outline="", tags="badge")
        text(left+31, base+19, self.mode, BG, True, "center", "mode")
        text(left+74, base+19, "正在准备本地画面", INK, True, tag="lesson")
        text(right, base+19, color=DIM, anchor="e", tag="detail")
        self._card_width = size = (right-left-10)//2
        self._meters = {}
        for n, hero, color in ((1, "孔明", GOLD), (2, "血赵云", BLUE)):
            x, y = left+(n-1)*(size+10), base+38
            c.create_rectangle(x, y, x+size, y+76, fill=CARD, outline="")
            c.create_rectangle(x, y, x+3, y+76, fill=color, outline="")
            text(x+13, y+14, f"{n}P   {hero}", color, True)
            text(x+105, y+14, color=DIM, tag=f"score{n}")
            text(x+size-12, y+14, color=INK, strong=True, anchor="e", tag=f"keys{n}")
            half = (size-24)//2
            for kind, offset, start, end, fill in (("hp", 0, 33, 58, MINT),
                                                   ("gauge", half, 56, 47, BLUE)):
                name = f"{kind}{n}"
                text(x+13+offset, y+39, "血条" if kind == "hp" else "", DIM, tag=name+"label")
                x1, x2 = x+13+offset+start, x+13+offset+half-end
                c.create_rectangle(x1, y+36, x2, y+42, fill=TRACK, outline="")
                c.create_rectangle(x1, y+36, x1, y+42, fill=fill, outline="", tags=name)
                self._meters[name] = x1, y+36, x2, y+42
                text(x+8+offset+half, y+39, color=INK, anchor="e", tag=name+"value")
            text(x+13, y+62, color=DIM, tag=f"bag{n}")
        c.create_rectangle(left, base+126, right, base+131, fill=TRACK, outline="")
        c.create_rectangle(left, base+126, left, base+131, fill=MINT, outline="", tags="progress")
        if self.lesson:
            for frame, _ in self.lesson.cues:
                x = left + round((right-left)*frame/self.lesson.end)
                c.create_rectangle(x-1, base+123, x+1, base+134, fill=DIM, outline="")
            c.create_oval(0, 0, 0, 0, fill=INK, outline="", tags="knob")
        if hasattr(self, "_last"):
            self._refresh(*self._last)
        self._status()

    def _copy_image(self):
        self.root.tk.call(str(self.picture), "copy", str(self.source), "-zoom",
                          self._scale, self._scale, "-compositingrule", "set")

    def _put(self, tag, value, width=None):
        if self._values.get(tag) == value:
            return
        self._values[tag] = value
        if width:
            face = self.bold if tag == "lesson" else self.small
            if face.measure(value) > width:
                while value and face.measure(value + "…") > width:
                    value = value[:-1]
                value += "…"
        self.canvas.itemconfigure(tag, text=value)

    def _meter(self, tag, value, width):
        text, fraction = _ratio(value, width)
        self._put(tag+"value", text)
        x, y, end, bottom = self._meters[tag]
        self.canvas.coords(tag, x, y, x + round((end-x)*fraction), bottom)

    def _refresh(self, masks, label, state):
        chapter = state.get("chapter")
        transitions = {replay.CHAPTER_TWO: 2, replay.RIVER_END: 3}
        if self.lesson and (self.frame < 4479 or self.frame in transitions):
            chapter = transitions.get(self.frame)
            state = {}
        if self.lesson and self.frame < 4479:
            stage = "准备"
        elif chapter:
            stage = f"第 {chapter} 章"
        elif self.lesson and replay.read_ram is None:
            stage = "第 1 章" if self.frame < replay.CHAPTER_TWO else "第 2 章"
        else:
            stage = "章节 —"
        self._put("chapter", stage)
        boss = state.get("boss") or {}
        detail = "仅画面" if replay.read_ram is None else ""
        if boss.get("hp_pixels") is not None:
            detail = f"{boss['name']}   {boss['hp_pixels']}/{boss['hp_width']}"
        self._caption, self._detail = label, detail
        for n, mask in enumerate(masks, 1):
            p = state.get("players", {}).get(n, {})
            keys = _keys(mask)
            self._put(f"keys{n}", keys)
            score = f"得分  {p['score']:,}" if p.get("score") is not None else ""
            if self.bold.measure(keys)+self.small.measure(score) > self._card_width-128:
                score = ""
            self._put(f"score{n}", score)
            self._meter(f"hp{n}", p.get("hp_pixels"), p.get("hp_width"))
            energy = p.get("gauge_full")
            self._put(f"gauge{n}label", f"气 {energy if energy is not None else '—'} 格")
            self._meter(f"gauge{n}", p.get("gauge_pixels"), 64)
            self._put(f"bag{n}", "背包    " + _bag(p), self._card_width-24)

        self._caption_line()

    def _caption_line(self):
        left, right, _ = self._bounds
        if self._hover:
            label, detail = f"{self._hover}P   " + self._values[f"bag{self._hover}"], ""
        else:
            label, detail = self._caption, self._detail
        self._put("detail", detail)
        self._put("lesson", label, right-left-86-self.small.measure(detail))

    def _inspect(self, event):
        left, right, base = self._bounds
        seat = None
        if event and left <= event.x <= right and base+88 <= event.y <= base+113:
            seat = 1 if event.x < (left+right)//2 else 2
        if seat != self._hover and hasattr(self, "_last"):
            self._hover = seat
            self._caption_line()

    def _status(self):
        left, right, base = self._bounds
        text = "已结束" if self.done else "已暂停" if self.paused else "播放中"
        if self.target:
            text = f"定位至 F{self.target}"
        self._put("status", text)
        self._put("mode", "对照" if self.neutral else self.mode)
        self.canvas.itemconfigure("badge", fill=PINK if self.neutral else MINT)
        self.play.configure(text="重播" if self.done and self.lesson else
                            "继续" if self.paused else "暂停",
                            state="disabled" if self.done and not self.lesson else "normal")
        self.step_button.configure(state="disabled" if self.done else "normal")
        clock = f"F {self.frame}    {_clock(self.frame)}"
        if self.lesson:
            if self.frame <= self.lesson.end:
                clock += " / " + _clock(self.lesson.end)
            else:
                clock += "   延长对照"
            x = left + round((right-left)*min(self.frame, self.lesson.end)/self.lesson.end)
            self.canvas.coords("knob", x-5, base+123, x+5, base+133)
            self.canvas.coords("progress", left, base+126, x, base+131)
        self._put("clock", clock)

    def set_speed(self, value):
        if isinstance(value, bool) or value not in SPEEDS:
            raise ValueError("不支持此播放速度")
        self.speed = value
        self._due = 0
        self.rate.configure(text=_speed_text(value) + "  ▾")

    def toggle(self):
        if self.done:
            if self.lesson:
                self.seek(1)
            return
        self.paused = not self.paused
        self._advance = False
        self._due = 0
        self._status()

    def step(self):
        if not self.done:
            self.paused = self._advance = True
            self._due = 0
            self._status()

    def seek(self, frame):
        if not self.lesson or type(frame) is not int or not 1 <= frame <= self.lesson.end:
            raise ValueError("只能在选定回放的帧范围内跳转")
        self.canvas.focus_set()
        if frame == self.frame and not self.neutral and not self.target:
            return
        self._restart = frame <= self.frame or self.done
        self.target, self._advance = frame, False
        self.done = False
        self._due = 0
        self._status()

    def _jump(self, event=None):
        try:
            self.seek(int(self.entry.get().strip().lstrip("Ff")))
        except ValueError:
            self.entry.selection_range(0, "end")
            self.entry.configure(highlightcolor=PINK, highlightbackground=PINK)
            return
        self.entry.configure(highlightcolor=MINT, highlightbackground=TRACK)

    def _click(self, event):
        left, right, base = self._bounds
        self.canvas.focus_set()
        if self.lesson and left <= event.x <= right and abs(event.y-base-128) <= 10:
            self.seek(max(1, round((event.x-left)*self.lesson.end/(right-left))))

    def _key(self, event):
        key = event.keysym
        if key == "Escape":
            self.close()
        elif isinstance(event.widget, tk.Entry):
            return
        elif key == "space":
            self.toggle()
        elif key == "Right":
            self.step()
        elif key in ("plus", "equal", "minus", "KP_Add", "KP_Subtract"):
            delta = -1 if key in ("minus", "KP_Subtract") else 1
            self.set_speed(SPEEDS[max(0, min(len(SPEEDS)-1, SPEEDS.index(self.speed)+delta))])

    def _pump(self):
        if not self.closed:
            try:
                self.root.update()
            except TclError:
                if not self.closed:
                    raise
        if self.closed:
            raise SpectatorClosed()
        if self._restart:
            self._restart = False
            self._force = True
            self.frame = 0
            self.neutral = False
            raise _Restart()
        self._pumped = time.monotonic()

    def preview(self, g, p1mask, p2mask, label):
        """Render the current frame on the calling thread, optionally waiting for controls."""
        if self.closed:
            raise SpectatorClosed()
        if self._restart:
            self._pump()
        previous, was_neutral = self.frame, self.neutral
        self.frame, self.neutral = g.frame, label.startswith("对照")
        now = time.monotonic()
        if self.target and self.frame >= self.target and not self.neutral:
            self._due = 0
            self.target = None
            self._force = True
        if self.target:
            # Seeking runs the same checked input stream. Poll even when dropping pictures.
            if now-self._pumped >= 0.025:
                self._pump()
            if now-self._drawn < 0.125:
                return
        elif self.speed and not self.paused and self._due:
            delta = self.frame-previous
            wait = (delta if delta > 0 else 1)/(g.fps*self.speed)
            self._due = max(self._due+wait, now-0.06)
            while self._due > time.monotonic() and not self.paused and not self.target:
                self._pump()
                time.sleep(max(0, min(0.008, self._due-time.monotonic())))
        else:
            self._due = now
        now = time.monotonic()
        # Large Tk integer zooms may take longer than a frame. Bound the backlog by
        # dropping only intermediate pictures. No emulator input or check is skipped.
        late = self._due and now-self._due > 0.008
        interval = 1/15 if self.speed is None or late else 1/60 if self.speed > 1 else 0
        if (self.lesson and not self._force and not self.paused and not self.target
                and self.neutral == was_neutral and self.frame != self.lesson.end
                and self.frame not in LANDMARKS and now-self._drawn < interval):
            if now-self._pumped >= 0.025:
                self._pump()
            return

        self._force = False
        self._drawn = now
        raw = g.screen()
        state = replay.read_ram(g.ram()) if replay.read_ram is not None else {}
        self.source.configure(data=_ppm(raw), format="PPM")
        self._copy_image()
        self._last = ((p1mask, p2mask), label, state)
        self._refresh(*self._last)
        self._status()
        self._pump()
        while self.paused and not self._advance and not self.target:
            time.sleep(0.012)
            self._pump()
        if self._advance:
            self._force = True
            self._advance = False

    def finish(self):
        """Keep the last picture until the viewer closes it. No game handle is needed."""
        if self.closed:
            return
        self.done, self.paused = True, False
        self._status()
        try:
            while not self.closed:
                self._pump()
                time.sleep(0.016)
        except SpectatorClosed:
            pass

    def close(self):
        """Release the window. The caller is responsible for closing the PGM context."""
        if not self.closed:
            self.closed = True
            self.root.destroy()


def _args(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("roms", type=Path, help="已有 kov2nd.zip 和 pgm.zip 的本机目录")
    parser.add_argument("--exe", type=Path, help="自行构建的 kov2pgm.exe，或设置 KOV2_PGM_EXE")
    options = parser.add_mutually_exclusive_group()
    for key, lesson in LESSONS.items():
        if key:
            options.add_argument("--"+key, action="store_const", const=key, dest="route",
                                 help=f"{lesson.title}，至 F{lesson.end}")
    parser.add_argument("--main-only", action="store_true", help="只看主线，跳过对照分支")
    parser.add_argument("--paused", action="store_true", help="在首个预览帧或目标帧暂停")
    parser.add_argument("--start-at", type=int, default=0, metavar="F", help="从开机快进至此主线帧")
    parser.add_argument("--speed", default="1", choices=["0.25", "0.5", "1", "2", "4", "8", "max"])
    parser.add_argument("--every", type=int, default=1, choices=(1, 4), help="每 1 帧或 4 帧预览")
    args = parser.parse_args(argv)
    args.lesson = LESSONS[args.route or ""]
    if not 0 <= args.start_at <= args.lesson.end:
        parser.error(f"--start-at 请指定 0 至 {args.lesson.end} 之间的帧号")
    args.speed = None if args.speed == "max" else float(args.speed)
    return args


def run(args):
    lesson = args.lesson
    flags = {lesson.flag: True} if lesson.flag else {}
    view = Spectator(title=lesson.title, mode="回放", lesson=lesson, speed=args.speed,
                     paused=args.paused, start_at=args.start_at)
    try:
        while True:
            try:
                with PGM(args.roms, region=0, exe=args.exe) as g:
                    replay.replay(g, every=args.every, preview=view.preview,
                                  compare=not args.main_only, **flags)
                view.finish()
                break
            except _Restart:
                continue
    except SpectatorClosed:
        pass
    finally:
        view.close()


def main(argv=None):
    try:
        run(_args(argv))
    except (OSError, ValueError, RuntimeError, BadZipFile, TclError) as error:
        raise SystemExit(f"观战已停止，原因是 {error}") from error


if __name__ == "__main__":
    main()
