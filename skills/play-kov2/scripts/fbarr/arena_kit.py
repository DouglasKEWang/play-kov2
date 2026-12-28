"""Conservative solo 1P equipment at the initial C-mode floor of China 204.

Call once per frame after confirming the opening MAX gauge. An enemy ends the
opportunity permanently. No item discards, funds, menu starts or game handles.
"""

if __package__:
    from .agent_game import VECTOR
else:
    from agent_game import VECTOR
if __package__:
    from .kov2_state import item_ready
else:
    from kov2_state import item_ready
if __package__:
    from .live_pack import NAMES, replaceable
else:
    from live_pack import NAMES, replaceable
if __package__:
    from .pgm import A, C, D, DOWN, LEFT, RIGHT, UP
else:
    from pgm import A, C, D, DOWN, LEFT, RIGHT, UP
if __package__:
    from .weapon_data import CHALLENGE, IDS
else:
    from weapon_data import CHALLENGE, IDS

if __package__:
    from .arena_pickup import HEROES, _bag, _clear, _raw_foot
else:
    from arena_pickup import HEROES, _bag, _clear, _raw_foot

# Prefer a nearby good armor over a long trip across the floor. No armor swaps.
_ARMOR = {
    f"0x02{k:02X}": penalty
    for k, penalty in (
        (0x75, 0),
        (0x6F, 6),
        (0x6E, 18),
        (0x72, 18),
        (0x70, 24),
        (0x6D, 26),
        (0x74, 30),
        (0x71, 34),
        (0x6B, 37),
        (0x6A, 44),
        (0x6C, 52),
        (0x69, 90),
        (0x73, 100),
    )
}
# Use arena_gear.enrich on the same observation before deciding. Choose
# only weapons whose starter and replacement can be positively identified.
_PREFERRED = {
    0: 0x3E,
    9: 0x3E,
    1: 0x41,
    10: 0x41,
    2: 0x43,
    11: 0x43,
    3: 0x5D,
    12: 0x5D,
    4: 0x49,
    13: 0x49,
    5: 0x4D,
    14: 0x4D,
    6: 0x4F,
    15: 0x4F,
    7: 0x53,
    16: 0x53,
}
_OTHER = {3: (0x46, 0x47), 5: (0x4C,), 14: (0x4C,), 7: (0x52,), 16: (0x52,)}
_WEAPONS = frozenset(IDS.values())


def _armored(p):
    rows = p.get("equipment_candidates")
    if rows == []:
        return ""
    if isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], dict):
        code = rows[0].get("id")
        if isinstance(code, str) and code in _ARMOR and rows[0].get("count") == 1:
            return code
    return None


def _floor(drops, cx, cy):
    for row in drops:
        if not isinstance(row, dict):
            continue
        x, y = row.get("center_x"), row.get("lane_y")
        if type(x) is int and type(y) is int and 0 <= x < 448 and 0 <= y < 224:
            yield (row.get("kind"), row.get("item_id"), cx + x, cy + y)


def _aim(key, floor):
    """Allow a small lane offset away from a second item. Never guess on ties."""
    _, _, x, y = key
    # 204 challenge upper row: center y164 is 4px above the hard foot boundary.
    options = (0, 4, -4)
    if key[0] == "weapon" and y == 164:
        options = (4,)
    elif key[:2] == ("weapon", "0x0249") and y == 176:
        # Adjacent y186 armor intermittently disappears. Stay on the upper side.
        options = (-4,)
    for d in options:
        near = [q for q in floor if abs(q[2] - x) <= 20 and abs(q[3] - y - d) <= 12]
        if near == [key]:
            return x, y + d
    return None


class Kit:
    """Return None for the caller or a single (mask, label); events last one tick."""

    def __init__(self, idx, *, weapon="auto", quick=False):
        """An optional tested weapon ID selects an alternative. None keeps the starter."""
        if type(idx) is not int or not 0 <= idx < len(HEROES):
            raise ValueError("按选人头像号 0 至 17 初始化")
        self.quick = quick
        self.idx, self.role = idx, HEROES[idx]
        self.old = f"0x02{CHALLENGE[idx % 9][0]:02X}"
        self.new = f"0x02{_PREFERRED[idx]:02X}" if idx in _PREFERRED else None
        if weapon != "auto":
            if weapon is not None and (
                not isinstance(weapon, str)
                or weapon != self.new
                and weapon not in [f"0x02{k:02X}" for k in _OTHER.get(idx, ())]
            ):
                raise ValueError("本角色未核实该武器双向换手，或关键招式会受限")
            self.new = weapon
        if self.new and not replaceable(idx, self.old, self.new):
            raise ValueError("该装备无法保留本人的关键 B 招")
        self.events = []
        self.start = self.last = self.target = self.still = self.owned = None
        self.phase = "floor"
        self._stopped = False
        self.confirm = self.steps = self.close_tries = 0
        self.last_c = self.direction_at = -100
        self.until = 0
        self.initial_seen = False
        self.worn = self.seen_at = None

    @property
    def done(self):
        """True once no further input, including close-only recovery, is possible."""
        return self._stopped and self.owned is None

    def _note(self, event, **info):
        self.events.append(dict(frame=self.last, seat=1, event=event, **info))

    def _stop(self, reason, p=None):
        if not self._stopped:
            self._stopped = True
            self._note("结束开场装备", reason=reason, stage=self.phase)
        # Only close an ordinary inventory panel that this controller opened.
        # Never press C on a closed, unidentified or foreign menu.
        if self.owned is None:
            return None
        if self.last - self.owned > 100 or p and p.get("open_panel") not in (None, "items"):
            self.owned = None
            return None
        if not p:
            return None
        if p.get("open_panel") == "items" and p.get("panel_closed") is False:
            if self.last - self.last_c >= 12 and self.close_tries < 2:
                self.last_c, self.phase = self.last, "closing"
                self.close_tries += 1
                self._note("中止收盘")
                return C, "只收起自己的物品盘"
            if self.last - self.last_c < 12:
                return 0, "等物品盘收起"
            self._note("未能确认安全收盘")
            self.owned = None
        elif p.get("panel_closed") and (self.phase != "menu" or self.last - self.owned > 20):
            self.owned = None
        return None

    def _seek(self, p, bag, armor, floor, xy):
        f, (x, y) = self.last, xy
        if (
            not self.quick
            and self.target is not None
            and not armor
            and self.target[1] not in ("0x0275", "0x026F")
            and f - self.start <= 4
        ):
            self.target = None  # Re-evaluate a provisional coat while the floor blinks.
        if self.target not in floor:
            # The front row intermittently drops out for two frames. Wait for a real
            # sprite before pressing A. Retain stability only at the unchanged foot.
            if (
                not self.quick
                and self.target is not None
                and self.seen_at is not None
                and f - self.seen_at <= 3
            ):
                if self.still != xy:
                    self.still = None
                return 0, "等目标装备重新显现"
            self.target = self.still = None
        if self.target is None:
            choices = []
            if not armor:
                for q in floor:
                    if q[0] == "equipment" and isinstance(q[1], str) and q[1] in _ARMOR and _aim(q, floor):
                        distance = abs(q[2] - x) + 2 * abs(q[3] - y)
                        if distance <= 220:
                            # Prefer either fire/poison or lightning/ice protection.
                            tier = int(not self.quick and q[1] not in ("0x0275", "0x026F"))
                            choices.append((tier, distance + _ARMOR[q[1]], q))
            if choices:
                tier, _, self.target = min(choices)
                if tier and f - self.start < 4:
                    return 0, "核对附近防具"
            elif not armor and f - self.start < 18:
                return 0, "看清开场护甲"
            elif (
                not self.new
                or len(bag) >= 7
                or bag.keys() & _WEAPONS
                or p.get("weapon_id_hint") not in (None, self.old)
                or self.idx == 11
                and not self.initial_seen
            ):
                return self._stop("保留当前装备")
            else:
                weapons = [
                    q
                    for q in floor
                    if q[:2] == ("weapon", self.new)
                    and _aim(q, floor)
                    and abs(q[2] - x) + 2 * abs(q[3] - y) <= 260
                ]
                if len(weapons) != 1:
                    return None
                self.target = weapons[0]
            self.steps = 0
        self.seen_at = f
        aim = _aim(self.target, floor)
        if not aim:
            self.target = self.still = None
            return 0, "物件重叠，放弃这次拾取"
        self.steps += 1
        if self.steps > 100:
            return self._stop("接近无进展")
        kind, code, tx, ty = self.target
        if (
            kind == "equipment"
            and armor
            or kind == "weapon"
            and (len(bag) >= 7 or bag.keys() & _WEAPONS or code != self.new)
        ):
            return self._stop("接近时装备或空位改变")
        dx, dy = aim[0] - x, aim[1] - y
        # Both Sun Quan starts can overshoot the coat by 6px after stopping.
        slack = 6 if self.idx in (8, 17) and kind == "equipment" and self.steps >= 18 else 4
        hor = (LEFT if dx < 0 else RIGHT) if abs(dx) > slack else 0
        ver = (UP if dy < 0 else DOWN) if abs(dy) > 2 else 0
        if hor or ver:
            self.still = None
            return hor | ver, "接近开场装备 " + code
        if self.still != xy:
            self.still = xy
            return 0, "停步核对脚点"
        if any(q != self.target and abs(q[2] - x) <= 18 and abs(q[3] - y) <= 11 for q in floor):
            return self._stop("脚边还有其他物件")
        self.phase, self.at = "take", f
        self.before, self.armor = bag, armor
        self.release, self.confirm = False, 0
        self._note("点 A 拾装备", item=code, xy=[tx, ty], foot=[x, y])
        return A, "点 A 拾取 " + code

    def _take(self, bag, armor, floor, xy):
        kind, code, x, y = self.target
        elapsed = self.last - self.at
        coat = kind == "equipment"
        expected = self.before if coat else {**self.before, code: 1}
        result = code if coat else self.armor
        if bag not in (self.before, expected) or armor not in (self.armor, result):
            self._note("拾取有偏差", target=code, armor=armor, bag=bag)
            return self._stop("实际新增物件与目标不符")
        if (
            elapsed < 4
            and not self.release
            and self.target in floor
            and (bag == self.before and armor == self.armor and abs(x - xy[0]) <= 8 and abs(y - xy[1]) <= 7)
        ):
            return A, "点 A 拾取 " + code
        self.release = True
        self.confirm = (
            self.confirm + 1 if (bag == expected and armor == result and self.target not in floor) else 0
        )
        if self.confirm >= 2:
            self._note("护甲实装" if coat else "武器入包", item=code, start=self.at)
            if coat:
                self.worn = code
            self.phase = "floor" if coat else "equip"
            self.target = self.still = None
            self.until = self.at + 27
            self.confirm = 0
        elif elapsed >= 45:
            return self._stop("拾取未获双帧确认")
        return 0, "核对本人装备"

    def _menu(self, p):
        f, rows = self.last, p.get("panel_slots")
        age = f - self.owned
        if p.get("open_panel") == "items" and p.get("panel_closed") is False:
            if self.phase == "closing":
                if f - self.last_c > 18:
                    return self._stop("收盘未确认", p)
                return 0, "等物品盘收起"
            if age > 50:
                return self._stop("选物超时", p)
            if age >= 12 and isinstance(rows, list) and all(isinstance(q, dict) for q in rows):
                targets = [q for q in rows if q.get("id") == self.new and q.get("count") == 1]
                if (
                    len(targets) == 1
                    and sum(q.get("selected") is True for q in rows) == 1
                    and len(rows) == len(self.before) + 1
                    and {q.get("id"): q.get("count") for q in rows} == {**self.before, self.new: 1}
                ):
                    target = targets[0]
                    if target.get("selected") is True:
                        if f - self.direction_at < 2:
                            return 0, "松方向核对高亮"
                        self.phase, self.last_c, self.close_tries = "closing", f, 1
                        self._note("高亮后收盘", item=self.new)
                        return C, "选中" + NAMES[self.new] + "，收盘"
                    mask = VECTOR.get(str(target.get("direction")))
                    if mask and f - self.direction_at >= 5:
                        self.direction_at = f
                        return mask, "选中" + NAMES[self.new]
            return 0, "核对物品盘目标格"
        if p.get("open_panel"):
            self.owned = None
            return self._stop("不是普通物品盘")
        if self.phase == "closing" and p.get("panel_closed") is True:
            self.phase, self.owned = "ready", None
            self.until = self.last_c + 10
        elif age > (28 if self.phase == "menu" else 70):
            return self._stop("未读到可靠盘面", p)
        elif age < 3 and p.get("panel_closed") is True:
            self.last_c = f
            return C, "打开普通物品盘"
        return 0, "等待盘面变化"

    def _equip(self, s, p, bag, armor):
        f, hand = self.last, p.get("weapon_id_hint")
        if armor != self.armor:
            return self._stop("换装期间护甲改变")
        expected = {**self.before, self.new: 1}
        if self.phase == "verify":
            swapped = {**self.before, self.old: 1}
            if bag not in (expected, swapped):
                return self._stop("换手后出现额外库存变化")
            self.confirm = self.confirm + 1 if bag == swapped and hand == self.new else 0
            if self.confirm >= 2:
                self._note("换手实证", item=self.new, returned=self.old, start=self.used)
                return self._stop("原件已回包，保留原件")
            if f - self.used >= 48:
                return self._stop("未取得换手证据，不再按 D")
            return 0, "复核手持与原件回包"
        # Blood Zhao Yun's initial hand hint can disappear with the spare spear.
        prior = hand == self.old or (self.idx == 11 and hand is None and self.initial_seen)
        if bag != expected or not replaceable(self.idx, self.old, self.new):
            return self._stop("备用武器或可用招式改变")
        if not prior:
            if hand is not None or f - self.until > 16:
                return self._stop("无法核对原手持")
            return 0, "核对原手持"
        if item_ready(s, 1, self.new, 1):
            self.phase, self.used = "verify", f
            self._note("单次 D 换手", item=self.new, slot=p["selected_slot"], hand=hand)
            return D, "换上" + NAMES[self.new]
        if self.phase == "ready":
            if f - self.until > 20:
                return self._stop("选中格或件数不明，不按 D")
            return 0, "核对收盘后的图标与数量"
        self.phase, self.owned, self.last_c = "menu", f, f
        self._note("打开物品盘", item=self.new)
        return C, "打开普通物品盘"

    def decide(self, f, s, c, m, *, safe):
        """Use pre-step read_ram, combat and party_motion. Safe is an external gate."""
        self.events.clear()
        if self.done:
            return None
        if (
            type(f) is not int
            or not all(isinstance(v, dict) for v in (s, c, m))
            or self.last is not None
            and f != self.last + 1
        ):
            self._stopped, self.owned = True, None
            return None
        self.last = f
        players, a = s.get("players") or {}, c.get(36) or {}
        p = players.get(1) or {}
        if (
            s.get("chapter_signal") != 8
            or s.get("transition")
            or s.get("prompt")
            or set(players) - {1}
            or p
            and p.get("character_id") != self.idx
            or p.get("form_hint")
            or a
            and (a.get("form") != self.role or a.get("role") != self.role)
        ):
            self.owned = None
            return self._stop("开场身份或场景改变") if self.start is not None else None
        if self._stopped or safe is not True or not _clear(s, c, m):
            return self._stop("不再安全", p)
        if self.start is None:
            if not p or not a or p.get("gauge_full") != 5 or p.get("gauge_max_hint") is False:
                return None
            self.start = f
        if f - self.start > 420:
            return self._stop("开场操作上限", p)
        if not p or not a or p.get("lives_with_current") != 1 or not a.get("hp"):
            return self._stop("本人状态缺读", p)
        if self.owned is not None:
            return self._menu(p)
        if p.get("open_panel") or p.get("panel_closed") is not True:
            return self._stop("外部盘面")
        if f < self.until:
            return 0, "松手等收招"
        bag, armor, drops = _bag(p), _armored(p), s.get("drops")
        foot = _raw_foot(p, s, a, m.get(36) or {})
        if (
            s.get("pause_combat") is not False
            or bag is None
            or armor is None
            or foot is None
            or not isinstance(drops, list)
        ):
            self.still, self.confirm = None, 0
            if self.phase == "take":
                self.release = True
            return None
        if self.worn and armor != self.worn:
            return self._stop("已核实护甲发生变化")
        if self.phase in ("equip", "ready", "verify"):
            return self._equip(s, p, bag, armor)
        floor = list(_floor(drops, *foot[2:]))
        if self.phase == "take":
            return self._take(bag, armor, floor, foot[:2])
        if armor:
            self.worn = armor
        if p.get("weapon_id_hint") == self.old and not bag.keys() & _WEAPONS:
            self.initial_seen = True
        return self._seek(p, bag, armor, floor, foot[:2])
