"""Single-seat C challenge. Interpret situational moves from current bodies, never an action tape."""

if __package__:
    from .arena_short import scan, feature, masks, air_response, legal_special
else:
    from arena_short import scan, feature, masks, air_response, legal_special
if __package__:
    from .pgm import COIN, START, A, D, B, C
else:
    from pgm import COIN, START, A, D, B, C
if __package__:
    from .live_squad import Squad
else:
    from live_squad import Squad
if __package__:
    from .live_tactics import Tactics
else:
    from live_tactics import Tactics
if __package__:
    from .live_items import WATER
else:
    from live_items import WATER
if __package__:
    from . import reactions
else:
    import reactions
if __package__:
    from .arena_guard import Guard, Evasion
else:
    from arena_guard import Guard, Evasion
if __package__:
    from .arena_caster import Caster
else:
    from arena_caster import Caster

if __package__:
    from .arena_pot import DRINK, RESERVE, Drink, stock, calm, alert, repeat_water, after_rider
else:
    from arena_pot import DRINK, RESERVE, Drink, stock, calm, alert, repeat_water, after_rider
if __package__:
    from .arena_axe import Guard as AxeGuard
else:
    from arena_axe import Guard as AxeGuard


class ArenaTactics(Tactics):
    """Keep the same veto for a fallback drink and for the final wheel confirmation."""

    allow_water = False

    def _options(self, *args, **kwargs):
        for aim in super()._options(*args, **kwargs):
            if aim.code != WATER or self.allow_water:
                yield aim


class Panel:
    def __init__(self, hero, choices=None):
        self.role = reactions.PLAYER_ROLES[hero]
        self.hero = hero
        self.choices = choices if choices is not None else {}
        self.active = ()
        self.label = None
        self.tally = self.skipped = self.first_miss = 0
        self.used = set()
        self.bars = None
        self.expense = 0
        self.pending_b = None
        self.last = None
        self.pick = None
        self.backup = Squad(challenge=True)
        self.backup.tactics = ArenaTactics(challenge=True)
        self.guard = Guard()
        self.caster = Caster()
        self.drink = None
        self.drinks = 0
        self.water_after = 0
        self.axe = AxeGuard()
        self.evasion = Evasion()
        self.unfamiliar = None
        self.needle = None
        self.air_issued = False
        self.guard_until = None
        self.guard_started = None
        self.opened_by_guard = False
        self.cancel_by = None
        self.wheel_step = False
        self.direct_guard = False

    def interrupt(self, f):
        self.wheel_step = False
        self.direct_guard = False
        self.evasion.line = None
        self.active = ()
        self.needle = None
        self.air_issued = False
        self.pending_b = None
        self.guard_until = self.guard_started = self.cancel_by = None
        self.opened_by_guard = False
        if self.drink and self.drink.pressed is None and self.drink.finished is None:
            self.drink.finished = f

    def valid_start(self, p, c, m, slots):
        move, prior = self.pending_b
        snap = scan(c, m, slots)
        if not snap or p.get("open_panel") or p.get("form_hint"):
            return False
        me, targets = snap
        if me[4] in (8, 9) or me[1] < prior[3]:
            return False
        if not set(prior[10::8]).intersection(t[0] for _, t in targets):
            return False
        # The hand icon can briefly disappear during motion. Never treat that as
        # a weapon switch. Explicit depletion before the first B cancels the cast.
        gear = p.get("weapon_id_hint")
        bars = p.get("gauge_full")
        return legal_special(
            self.hero,
            prior[0] if gear is None else gear,
            prior[1] if bars is None else bars,
            me[4],
            me[5],
            move,
        )

    def decide(self, f, s, c, m, slots):
        if self.last is not None and self.last + 1 != f:
            self.interrupt(f)
        self.last = f
        p = (s.get("players") or {}).get(1) or {}
        current = c.get(36) or {}
        if self.role == 17 and (m.get(36) or {}).get("vertical_offset") == 0:
            self.air_issued = False
        # The portrait may blink during an already running special. A verified body
        # can finish a short hold or directions during that freeze. The first
        # special button still requires live 1P. Missing 1P in open play,
        # a selection prompt or a foreign wheel must never inherit the input.
        frozen = (
            not s.get("players")
            and s.get("pause_combat") is True
            and s.get("chapter_signal") == 8
            and current.get("form") == self.role
            and (current.get("hp") or 0) > 0
        )
        if (
            s.get("prompt")
            or s.get("transition")
            or (not p and not frozen)
            or (set(s.get("players") or {}) - {1})
            or p.get("character_id") not in (None, self.hero)
            or current.get("role") != self.role
        ):
            self.bars = None
            self.interrupt(f)
            return 0, "重看出场"
        if type(p.get("gauge_full")) is int and 0 <= p["gauge_full"] <= 5:
            v = p["gauge_full"]
            if self.bars is not None:
                self.expense += max(0, self.bars - v)
            self.bars = v
        wheel = self.backup.tactics.items
        self.water_after = max(self.water_after, wheel.wait.get((1, WATER), 0))
        if wheel.active is not None or wheel.pending is not None:
            # Keep the entire wheel transaction with the handler that opened it,
            # including the release and the final recheck after closing.
            self.interrupt(f)
            return self._regular(f, s, c, m, slots, p)
        if self.drink is not None:
            request = self.drink.poll(f, s, c, m, slots)
            if request is not None:
                return request
        if self.active:
            if self.wheel_step:
                now = scan(c, m, slots)
                if (
                    not now
                    or p.get("open_panel") != "items"
                    or not self.pick
                    or now[0][4:6] != (2, 0)
                    or now[0][1] != self.pick[3]
                    or p.get("character_id") != self.hero
                    or p.get("form_hint")
                    or s.get("position_suspended")
                ):
                    self.interrupt(f)
                    return 0, "斜移条件变化，松手"
            panel = p.get("open_panel")
            if panel and not (
                panel == "items"
                and self.guard_until is not None
                and self.guard_started is not None
                and f < self.guard_until
            ):
                self.interrupt(f)
                return 0, "盘面改变，松手"
            # Guard recoil also has motion 8. Require an actual loss since
            # this short action began. An intact block can still counter.
            if (
                (m.get(36) or {}).get("mode") in (8, 9)
                and self.pick
                and type(current.get("hp")) is int
                and current["hp"] < self.pick[3]
                and any(k & (A | B) for k in self.active)
            ):
                left = 0 if self.pending_b else len(self.active) - 1
                self.interrupt(f)
                self.active = (0,) * left
                self.label = "等受身"
                return 0, self.label
            if self.guard_until is not None and f < self.guard_until:
                self.opened_by_guard = p.get("open_panel") == "items"
                if self.direct_guard and (
                    not self.opened_by_guard
                    or s.get("position_suspended")
                    or p.get("form_hint")
                    or p.get("character_id") != self.hero
                    or not self.pick
                    or current.get("hp") != self.pick[3]
                ):
                    self.direct_guard = False
            if self.cancel_by is not None and f >= self.cancel_by:
                self.cancel_by = None
                if p.get("open_panel"):
                    self.active = ()
                    return 0, "物品盘未关闭，松手"
            key, self.active = self.active[0], self.active[1:]
            if self.pending_b and self.pending_b[0] == "原地跳" and key & B:
                before = self.pending_b[1]
                self.pending_b = None
                fresh = scan(c, m, slots)
                valid_jump = self.hero == 15 or (
                    self.hero == 8
                    and before[10] == 44
                    and before[0] == p.get("weapon_id_hint") == "0x0254"
                    and fresh
                    and fresh[1][0][1][5] < 0
                )
                if (
                    not fresh
                    or not valid_jump
                    or p.get("character_id") != self.hero
                    or p.get("open_panel")
                    or p.get("form_hint")
                    or p.get("panel_closed") is not True
                    or fresh[0][1] != before[3]
                    or fresh[0][4:6] != (2, 0)
                    or (fresh[1][0][0], fresh[1][0][1][0]) != before[9:11]
                ):
                    self.active = ()
                    return 0, "起跳条件变化，松手"
            if (
                self.role == 17
                and key & A
                and self.needle
                and self.label == "应对 空中下刺"
                and f == self.needle[0] - 8
            ):
                # The down direction was sent a tick before the actual strike.
                # Dropping out of the air cancels this attempt, as do hurt or a changed target.
                fresh = scan(c, m, slots)
                if (
                    not fresh
                    or p.get("character_id") != self.hero
                    or p.get("open_panel")
                    or p.get("form_hint")
                    or fresh[0][1] != self.needle[1]
                    or fresh[0][4] != 2
                    or fresh[0][5] >= 0
                    or (fresh[1][0][0], fresh[1][0][1][0]) != self.needle[2:4]
                ):
                    self.active = ()
                    self.needle = None
                    return 0, "离地或目标条件变化，松手"
            if key & B and self.pending_b:
                valid = bool(p) and self.valid_start(p, c, m, slots)
                self.pending_b = None
                if not valid:
                    self.active = ()
                    return 0, "受击或起手条件变化，松手"
            return key, self.label
        self.pending_b = None
        snap = scan(c, m, slots)
        owned = False
        self.wheel_step = False
        if p.get("open_panel"):
            # An attempted block may bring up our own wheel. A fresh
            # observation can confirm ordinary attacks, guard or a grounded
            # diagonal step. Do not cast, use an item or touch a foreign panel.
            follow = self.choices.get(feature(*snap, p)) if snap else None
            move_only = (
                self.direct_guard
                and not s.get("position_suspended")
                and follow in ("上进", "下进", "上退", "下退")
                and self.label in ("应对 挡", "应对 背挡", "应对 长挡")
                and self.guard_started is not None
                and f - self.guard_started == (30 if self.label == "应对 长挡" else 17)
                and p.get("character_id") == self.hero
                and snap[0][4:6] == (2, 0)
                and self.pick is not None
                and snap[0][1] == self.pick[3]
                and set(s.get("players") or {}) == {1}
            )
            owned = (
                f == self.guard_until
                and self.opened_by_guard
                and self.guard_started is not None
                and f - self.guard_started <= 240
                and p.get("open_panel") == "items"
                and (
                    move_only
                    or follow
                    in (
                        "连打",
                        "点按",
                        "挡",
                        "背挡",
                        "长挡",
                        "快刺",
                        "快挑",
                        "236A",
                        "6A",
                        "28A",
                        "起手",
                        "拉齐",
                        "回身",
                        "冲撞",
                    )
                )
                and snap[0][4] not in (8, 9)
                and not p.get("form_hint")
            )
            if not owned:
                self.needle = None
                return 0, "道具盘仍在，暂停战斗输入"
            if follow in ("连打", "点按"):
                self.cancel_by = f + 3
        self.guard_until = None
        self.direct_guard = False
        self.opened_by_guard = False
        needle, self.needle = self.needle, None
        if snap:
            me, t = snap
            if me[4] in (8, 9):
                self.active = (0,) * 5
                self.label = "等受身"
                return 0, self.label
            key = feature(me, t, p)
            self.pick = key
            action = self.choices.get(key)
            if self.unfamiliar is None:
                self.unfamiliar = action is None
            if action in (DRINK, RESERVE) and f < self.water_after:
                action = None
            if action in (DRINK, RESERVE):
                tail = after_rider(c, slots)
                again = (
                    action == DRINK
                    and self.drink is not None
                    and self.drink.success
                    and f - self.drink.finished >= 140
                    and p.get("gauge_full") == 0
                    and key not in self.used
                    and not alert(s)
                    and repeat_water(
                        self.drinks,
                        self.expense,
                        stock(p),
                        [(z[0], z[1]) for _, z in t],
                        survivor=bool(tail),
                    )
                )
                if self.drink is None or again:
                    self.drinks += 1
                    pair = tuple((c.get(i) or {}).get("role") for i in slots)
                    observe = pair if again and set(pair) in ({31, 39}, {23, 44}) else ()
                    self.drink = Drink(
                        f, p, reserve=action == RESERVE, tail=tail if again else (), pair=observe
                    )
                    request = self.drink.poll(f, s, c, m, slots)
                    if request is not None:
                        self.tally += 1
                        self.used.add(key)
                        return request
                action = None
            if action is not None:
                self.tally += 1
                self.used.add(key)
                self.label = "应对 " + action
                if action in ("空中下刺", "追加一击"):
                    if self.role == 17 and action == "空中下刺" and self.air_issued:
                        hold, self.needle = (0,) * 8, None
                    else:
                        hold, self.needle = air_response(action, f, me, t, needle)
                        if self.role == 17 and self.needle:
                            self.air_issued = True
                    if not self.needle:
                        self.label = "未确认新命中，松手"
                else:
                    hold = masks(action, me, t)
                if not 1 <= len(hold) <= 30 or any(v & (D | START | COIN) for v in hold):
                    raise ValueError("应对按键越界")
                # In a pair fight the camera can lose our sprite while the first
                # officer leaves. Require two original slots, a witnessed zero,
                # one living opponent and a grounded, identified player.
                leaving = (
                    s.get("chapter_signal") == 8
                    and s.get("position_suspended") is True
                    and not s.get("transition")
                    and not s.get("prompt")
                    and set(s.get("players") or {}) == {1}
                    and p.get("character_id") == self.hero
                    and not p.get("form_hint")
                    and current.get("form") == self.role
                    and me[4] == 2
                    and not me[5]
                    and len(slots) == 2
                    and len(t) == 1
                    and any((c.get(slot) or {}).get("hp") == 0 for slot in slots)
                )
                if (
                    action in ("挡", "背挡", "长挡")
                    and p.get("panel_closed") is True
                    and not p.get("open_panel")
                    and (not s.get("pause_combat") or leaving)
                ):
                    self.direct_guard = (
                        p.get("character_id") == self.hero
                        and not p.get("form_hint")
                        and not s.get("position_suspended")
                        and not s.get("pause_combat")
                    )
                    self.guard_started = f
                    self.guard_until = f + len(hold)
                elif owned:
                    self.wheel_step = move_only
                    if move_only and any(v & (A | B | C | D) for v in hold):
                        raise ValueError("格挡开的物品盘里，斜移只能按方向")
                    if any(v & (B | D) for v in hold):
                        raise ValueError("格挡开的盘面仅允许普通攻击、格挡或斜移")
                    self.guard_until = f + len(hold)
                    self.opened_by_guard = True
                if (action.endswith("B") or action == "原地跳") and not hold[0] & B:
                    self.pending_b = (action, key)
                self.active = hold[1:]
                return hold[0], self.label
            self.skipped += 1
            if not self.first_miss:
                self.first_miss = (f, key)
            if self.unfamiliar and not owned:
                step = self.evasion.steer(f, s, c, me, t, self.hero, slots)
                if step is not None:
                    return step
        if snap and len(slots) == 1 and snap[1][0][1][0] == 39:
            move = self.axe.decide(f, s, c, m)
            if move is not None:
                return move
        if snap and any(t[0] == 30 for _, t in snap[1]):
            move = self.caster.decide(f, s, c, m) if self.role == 5 else None
            if move is None:
                move = self.guard.decide(f, s, c, m)
            if move is not None:
                return move
        return self._regular(f, s, c, m, slots, p)

    def _regular(self, f, s, c, m, slots, p):
        self.backup.tactics.allow_water = (
            self.drink is None
            and f >= self.water_after
            and not alert(s)
            and not s.get("position_suspended")
            and calm(c, m, slots)
            and stock(p) >= 2
        )
        (pad,) = self.backup.decide(f, s, c, m, (0,), seats={1})
        # The common inventory can clear its local timer when the panel
        # hands control back. Keep the last water cooldown for this fight.
        self.water_after = max(self.water_after, self.backup.tactics.items.wait.get((1, WATER), 0))
        return pad, self.backup.labels[1]
