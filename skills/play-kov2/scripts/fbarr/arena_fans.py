"""Optional solo C ice/fire exchange after a verified pair KO. Pure observations.

The caller explicitly grants a quiet interval after completing pickups and
before scoring. Each instance can send at most one D, in only one direction.
No movement, save handling, game connection, replay or disposal is performed.
"""

from struct import unpack_from

if __package__:
    from .agent_game import VECTOR
else:
    from agent_game import VECTOR
if __package__:
    from .kov2_state import item_ready
else:
    from kov2_state import item_ready
if __package__:
    from .pgm import C, D
else:
    from pgm import C, D
if __package__:
    from .weapon_data import CHALLENGE, blocked
else:
    from weapon_data import CHALLENGE, blocked

if __package__:
    from .arena_pickup import _bag, _clear, REFILL, SEALS
else:
    from arena_pickup import _bag, _clear, REFILL, SEALS

SWORD, FIRE, ICE = "0x0248", "0x024C", "0x024D"
_OTHER = {FIRE: ICE, ICE: FIRE}
_TAG = {0x387480: ICE, 0x3874C0: FIRE}
_CLEARED = {FIRE: ({39, 31}, {43, 37}), ICE: ({44, 23},)}


def preferred(past, upcoming):
    """Select by verified opponent identities. An inserted bout is not yet known."""
    previous, future = set(past), set(upcoming)
    if previous == {39, 31} and future == {44, 23}:
        return FIRE
    if previous == {44, 23} and future == {43, 37}:
        return ICE
    if previous == {43, 37} and future == {28, 33}:
        # Equal against Xiahou Yuan, better against Zhang Liao. Keep the ice
        # fan in the same slot for review. No assumption about a bonus fight.
        return FIRE


_DIRECTIONS = {
    2: (4, 6),
    3: (8, 4, 6),
    4: (8, 2, 4, 6),
    5: (8, 9, 6, 4, 7),
    6: (8, 9, 6, 4, 7, 2),
    7: (8, 9, 6, 3, 1, 4, 7),
    8: (8, 9, 6, 3, 2, 1, 4, 7),
}


def _owner(ram, s, c):
    """Recover only the original ordinary strategist and the matching appearance."""
    if (
        not isinstance(ram, (bytes, bytearray))
        or len(ram) != 0x20000
        or not isinstance(s, dict)
        or not isinstance(c, dict)
    ):
        return None
    ps, a = s.get("players"), c.get(36)
    if (
        not isinstance(ps, dict)
        or set(ps) != {1}
        or not isinstance(ps[1], dict)
        or not isinstance(a, dict)
        or a.get("form") != 5
        or a.get("role") != 5
        or type(a.get("hp")) is not int
        or not 1 <= a["hp"] <= 128
        or any((c.get(i) or {}).get("hp") for i in (37, 38, 39))
    ):
        return None
    p = ps[1]
    if (
        s.get("chapter_signal") != 8
        or s.get("transition")
        or s.get("prompt")
        or s.get("position_suspended")
        or p.get("character_id") != 5
        or p.get("lives_with_current") != 1
        or p.get("form_hint")
        or ram[0x13AD1] != 8
        or ram[0x13DD4:0x13DD7] != bytes((2, 0, 5))
        or ram[0x13DDA] != 128
        or any(ram[0x13DDA + n * 0x406] for n in (1, 2, 3))
    ):
        return None
    tag, actor, active, owner = unpack_from(">IIHH", ram, 0xDB86)
    if (actor, active, owner) != (0xA00000, 2, 0x0200):
        return None
    return p, _TAG.get(tag)


def _layout(ram, p):
    """Match every used inventory slot and reject incomplete or grey layouts."""
    bag = _bag(p)
    if bag is None or p.get("spent_seals") or ram[0x11534] != len(bag):
        return None
    rows = sorted(p["item_candidates"], key=lambda row: row["slot"])
    for i, row in enumerate(rows):
        code, count = unpack_from(">HB", ram, 0x114D4 + 4 * i)
        if code >> 8 != 2 or row["slot"] != i + 1 or row["id"] != f"0x{code:04X}" or row["count"] != count:
            return None
    return tuple((r["id"], r["count"]) for r in rows)


def _closed(ram, s, p):
    return (
        ram[0x114CA] == 0
        and p.get("panel_closed") is True
        and p.get("open_panel") is None
        and not p.get("panel_slots")
        and s.get("pause_combat") is False
    )


def _items(ram, s, p):
    return (
        ram[0x114CA:0x114CC] == bytes((1, 0))
        and p.get("panel_closed") is False
        and p.get("open_panel") == "items"
        and s.get("pause_combat") is True
    )


def _hand(p, model, layout):
    if (
        model is None
        or not layout
        or p.get("weapon_id_hint") not in (None, model)
        or p.get("position_valid") is not True
        or p.get("pose_hint")
    ):
        return None
    weapons = {k: n for k, n in layout if "0x023D" <= k <= "0x0268"}
    return model if weapons == {SWORD: 1, _OTHER[model]: 1} else None


def fan_hand(ram, s, c):
    """Closed-bag evidence only. None for any other loadout, panel or conflict."""
    owned = _owner(ram, s, c)
    if not owned:
        return None
    p, model = owned
    return _hand(p, model, _layout(ram, p)) if _closed(ram, s, p) else None


def _quiet(target, s, p, c, m, slots, after):
    if (
        not isinstance(m, dict)
        or not isinstance(slots, (tuple, list))
        or any(not isinstance(s.get(k), (list, tuple)) for k in ("hit_lanes", "hit_labels", "edge_attacks"))
        or len(slots) != 2
        or any(type(i) is not int or i not in range(28, 36) for i in slots)
        or len(set(slots)) != 2
        or s.get("hit_labels")
        or not _clear(s, c, m)
    ):
        return None
    roles = []
    for i in slots:
        a, body = c.get(i) or {}, m.get(i) or {}
        if (
            type(a.get("hp")) is not int
            or a["hp"] != 0
            or a.get("role") != a.get("form")
            or type(a.get("role")) is not int
            or body.get("mode") != 11
            or body.get("attack_group") != 0
        ):
            return None
        roles.append((i, a["role"]))
    if {r for i, r in roles} not in _CLEARED[target]:
        return None
    body, cam = m.get(36) or {}, s.get("camera") or {}
    x, y = body.get("world_x"), body.get("world_y")
    sx, sy, cx, cy = p.get("center_x"), p.get("lane_y"), cam.get("x"), cam.get("y")
    if (
        p.get("position_valid") is not True
        or body.get("mode") not in ((2, 6) if after else (2,))
        or body.get("vertical_offset") != 0
        or body.get("attack_group") != 0
        or any(type(v) is not int for v in (x, y, sx, sy, cx, cy))
        or not 0 <= sx < 448
        or not 0 <= sy < 224
        or abs(x - cx - sx) > 96
        or abs(y - cy - sy) > 6
    ):
        return None
    return tuple(sorted(roles)), x, y, c[36]["hp"]


def _hud(ram, p, layout):
    selected = p.get("selected_slot")
    if (
        type(selected) is int
        and 1 <= selected <= len(layout)
        and ram[0x114D0] + 1 == selected
        and type(p.get("hud_item_count")) is int
        and layout[selected - 1] == (p.get("hud_item_id"), p["hud_item_count"])
    ):
        return selected
    return None


def _wheel(p, layout):
    """Return selected physical slot, or None until the complete wheel agrees."""
    rows = p.get("panel_slots")
    arrows = _DIRECTIONS.get(len(layout))
    if not arrows or not isinstance(rows, list) or len(rows) != len(layout):
        return None
    selected = []
    for i, row in enumerate(rows):
        if (
            not isinstance(row, dict)
            or type(row.get("slot")) is not int
            or row["slot"] != i + 1
            or type(row.get("direction")) is not int
            or row["direction"] != arrows[i]
            or type(row.get("count")) is not int
            or type(row.get("selected")) is not bool
            or (row.get("id"), row["count"]) != layout[i]
        ):
            return None
        if row["selected"]:
            selected.append(i + 1)
    return selected[0] if len(selected) == 1 else None


def _received(row):
    """Known receipt for one newly stored item or one real seal refill."""
    if (
        not isinstance(row, dict)
        or row.get("event") != "实收"
        or row.get("seat") != 1
        or type(row.get("start")) is not int
        or type(row.get("frame")) is not int
        or not 0 <= row["start"] < row["frame"]
        or not isinstance(row.get("item"), str)
    ):
        return None
    old, new, item = row.get("before"), row.get("after"), row["item"]
    if (
        not isinstance(old, dict)
        or not isinstance(new, dict)
        or not old.keys() <= new.keys()
        or any(
            not isinstance(k, str) or type(v) is not int or not 0 <= v <= 9
            for bag in (old, new)
            for k, v in bag.items()
        )
    ):
        return None
    gains = {k: v - old.get(k, 0) for k, v in new.items() if v != old.get(k, 0)}
    expected = {k: 1 for k, v in old.items() if k in SEALS and v < 9} if item == REFILL else {item: 1}
    if not gains or gains != expected or row.get("gains") != gains:
        return None
    return row["frame"], new.copy()


class FanSwap:
    """Pass the last 1P receipt of this pair and the desired next hand.

    safe=True must mean pickups are finished, the next pair is known, and
    the scoring transition has not begun. Poll every observation until None.
    """

    def __init__(self, target, receipt):
        if target not in (FIRE, ICE) or any(
            (k not in CHALLENGE[5] or blocked(5, k) != ()) for k in (0x4C, 0x4D)
        ):
            raise ValueError("只接受普通孔明两把可保留方向 B 的扇子")
        self.target, self.old = target, _OTHER[target]
        self.received, self.after = _received(receipt) or (None, None)
        self.last = self.start = self.pressed = self.finished = None
        self.origin = self.before = self.swapped = self.slot = None
        self.opened = None
        self.last_c = self.last_dir = -100
        self.phase, self.reason = "begin", None
        self.high = self.confirm = self.turns = self.closes = 0
        self.success = False
        self.events = []

    def _note(self, event):
        self.events.append(
            dict(
                frame=self.last,
                seat=1,
                event=event,
                old=self.old,
                target=self.target,
                slot=self.slot,
                reason=self.reason,
            )
        )

    def _finish(self, why, success=False):
        self.finished, self.reason, self.success = self.last, why, success
        self._note("双扇换手实证" if success else "停止换扇")
        return None

    def _stop(self, ram, s, p, why):
        if self.phase != "abort":
            self.reason, self.phase = why, "abort"
        # Only close an owned, positively identified ordinary item panel.
        if self.opened is not None and self.pressed is None:
            if _items(ram, s, p):
                if self.last - self.last_c < 6:
                    return 0, "松手确认收盘"
                if self.closes < 2:
                    self.closes += 1
                    self.last_c = self.last
                    self._note("中止收盘")
                    return C, "只收起自己打开的物品盘"
            elif self.last - self.opened < 4 and p.get("open_panel") is None:
                return 0, "等开盘响应，不选物"
        return self._finish(self.reason)

    def _menu(self, ram, s, p, closed, hud):
        age = self.last - self.opened
        if closed:
            if self.phase == "closing":
                self.opened = None
                self.phase, self.high = "ready", 0
                return 0, "确认收盘，等图标同步"
            if age <= 4:
                return 0, "等待物品盘"
            return self._stop(ram, s, p, "未确认开盘")
        if not _items(ram, s, p):
            if p.get("open_panel") is None and (
                age <= 3 or self.phase == "closing" and self.last - self.last_c <= 3
            ):
                return 0, "核对物品盘开关"
            return self._stop(ram, s, p, "不是可确认的物品盘")
        if self.phase == "closing":
            if self.last - self.last_c > 6:
                return self._stop(ram, s, p, "未确认收盘")
            return 0, "已请求收盘"
        if age > 30:
            return self._stop(ram, s, p, "选物超时")
        selected = _wheel(p, self.before)
        if selected is None or hud != selected:
            self.high = 0
            if age < 9 or self.last - self.last_dir <= 4:
                return 0, "等待图标与完整盘面同步"
            return self._stop(ram, s, p, "盘面数量、位置或高亮不符")
        if age < 9:
            return 0, "等物品盘稳定"
        if selected == self.slot:
            self.high += 1
            if self.high >= 2 and self.last - self.last_dir >= 4:
                self.phase, self.last_c, self.closes = "closing", self.last, 1
                self._note("目标扇高亮")
                return C, "核实目标扇，收盘"
            return 0, "复核目标扇高亮"
        self.high = 0
        if self.last - self.last_dir < 5:
            return 0, "等待高亮变化"
        if self.turns >= 2:
            return self._stop(ram, s, p, "高亮未移到目标扇")
        self.turns += 1
        self.last_dir = self.last
        return VECTOR[str(_DIRECTIONS[len(self.before)][self.slot - 1])], "按完整盘面选择目标扇"

    def poll(self, f, s, c, m, slots, *, ram, safe):
        """None releases control. Otherwise use only the returned one-frame mask."""
        if self.finished is not None:
            return None
        if type(f) is not int or f < 0 or self.last is not None and f != self.last + 1:
            if self.last is None:
                self.last = -1
            return self._finish("观察帧不连续")
        self.last = f
        who = _owner(ram, s, c)
        if not who:
            return self._finish("场景、席位或本人身份已变化")
        p, tag = who
        if self.phase == "abort":
            return self._stop(ram, s, p, self.reason)
        if safe is not True:
            return self._stop(ram, s, p, "外层中止")
        origin = _quiet(self.target, s, p, c, m, slots, self.pressed is not None)
        if not origin or self.origin is not None and self.origin != origin:
            return self._stop(ram, s, p, "脚点、血量、退场双槽或危险信号变化")
        closed, layout = _closed(ram, s, p), _layout(ram, p)
        if layout is None:
            return self._stop(ram, s, p, "背包不完整")
        hud = _hud(ram, p, layout)
        hand = _hand(p, tag, layout)
        if self.pressed is not None:
            if not closed or layout not in (self.before, self.swapped) or f - self.pressed > 48:
                return self._finish("换手未确认，不再按 D")
            valid = (
                layout == self.swapped
                and hand == self.target
                and hud == self.slot
                and item_ready(s, 1, self.old, 1)
                and m[36]["mode"] == 2
            )
            self.confirm = self.confirm + 1 if valid else 0
            if self.confirm >= 2:
                return self._finish("目标扇在手，原扇原格回包，长剑及其他格未变", True)
            return 0, "核对原扇回包和目标扇实持"
        if hand != self.old or self.before is not None and layout != self.before:
            return self._stop(ram, s, p, "原扇、备扇或库存不符")
        if self.start is None:
            if (
                not closed
                or self.received is None
                or not 0 <= self.received < f
                or self.after != dict(layout)
            ):
                return self._finish("缺少本组最新实收或未确认闭盘")
            self.start, self.origin, self.before = f, origin, layout
            self.slot = layout.index((self.target, 1)) + 1
            self.swapped = tuple(
                (self.old, 1) if i == self.slot else row for i, row in enumerate(layout, 1)
            )
            self._note("核实双扇与长剑")
            return 0, "松手再核对脚点"
        if f - self.start > 60:
            return self._stop(ram, s, p, "没有足够的换手窗口")
        if self.opened is not None:
            return self._menu(ram, s, p, closed, hud)
        if not closed:
            return self._finish("外部盘面或闭盘未确认")
        if hud == self.slot and item_ready(s, 1, self.target, 1):
            self.high += 1
            if self.high >= 2 and f - self.last_c >= 10:
                self.pressed = f
                self._note("单次 D 换扇")
                return D, "目标格和扇子数量已核实，单按 D"
            return 0, "等选中格连续吻合"
        self.high = 0
        if self.phase == "ready":
            if f - self.last_c > 14:
                return self._finish("收盘后选中格不符")
            return 0, "等收盘后的图标稳定"
        if hud is None:
            return self._finish("当前物品选择不明")
        self.phase, self.opened, self.last_c = "menu", f, f
        self._note("开物品盘")
        return C, "打开普通物品盘选扇"


class Exchange:
    """Use a true after-loot pause only when the next two pairings warrant a fan change."""

    def __init__(self):
        self.current = self.item = None
        self.quiet = 0
        self.events = []
        self.cursor = 0

    def decide(self, f, s, c, m, ram, b, pad):
        q = b.schedule
        team = q.current
        if (
            ram is None
            or b.hero != 5
            or q.width != 2
            or not team
            or team.end is None
            or team.index is None
            or b.no_input is not None
            or b.dead is not None
            or b.reason
        ):
            return
        if self.current is not team:
            self.item = None
            self.current = team
            self.quiet = self.cursor = 0
        if q.next >= len(q.order):
            return
        past = set(team.initial.values())
        future = set(q.order[q.next])
        target = preferred(past, future)
        if target is None:
            return
        tally = b.points.latest
        picker = b.bags[-1]
        receipts = picker.receipts
        slots = tuple(team.tracks)
        if (
            not receipts
            or not tally
            or tally.stop_loot
            or pad
            or q.cleared
            or team.switched
            or s.get("chapter_signal") != 8
            or s.get("transition")
        ):
            self.quiet = 0
            return
        if self.item is None:
            if (
                picker.pending is not None
                or picker.target is not None
                or f - receipts[-1]["frame"] < 16
                or not _quiet(target, s, (s.get("players") or {}).get(1) or {}, c, m, slots, False)
                or fan_hand(ram, s, c) != _OTHER[target]
            ):
                self.quiet = 0
                return
            self.quiet += 1
            if self.quiet < 6:
                return
            self.item = FanSwap(target, receipts[-1])
        response = self.item.poll(f, s, c, m, slots, ram=ram, safe=True)
        self.events.extend(self.item.events[self.cursor :])
        self.cursor = len(self.item.events)
        return response
