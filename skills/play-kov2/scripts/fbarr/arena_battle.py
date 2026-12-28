"""单人 C 武将对战。每一帧核对活体、菜单与胜负，再决定动作。"""

if __package__:
    from . import pgm
else:
    import pgm
if __package__:
    from .reactions import PLAYER_ROLES
else:
    from reactions import PLAYER_ROLES
if __package__:
    from .live_squad import Squad
else:
    from live_squad import Squad
if __package__:
    from .arena_rounds import Schedule
else:
    from arena_rounds import Schedule
if __package__:
    from .arena_points import Points
else:
    from arena_points import Points
if __package__:
    from .arena_award import observe as screen_read
else:
    from arena_award import observe as screen_read
if __package__:
    from .arena_fans import Exchange
else:
    from arena_fans import Exchange
if __package__:
    from .arena_pickup import Pickup
else:
    from arena_pickup import Pickup
if __package__:
    from .arena_kit import Kit
else:
    from arena_kit import Kit
if __package__:
    from .arena_panel import Panel
else:
    from arena_panel import Panel
if __package__:
    from .arena_policy import readings
else:
    from arena_policy import readings

# Close-pickup openings take a nearby coat and prefer a visible next drop.
# The other openings wait briefly to confirm blinking equipment and supplies.
CLOSE = {1, 2, 6}


class Battle:
    def __init__(self, order, hero, role):
        self.hero, self.role = hero, role
        self.schedule = Schedule(order)
        self.points = Points()
        self.pilot = Squad(challenge=True)
        self.bags, self.events = [], []
        close = hero in (1, 2, 6) or (hero == 5 and self.schedule.width == 1)
        self.quick = hero in CLOSE or (hero == 5 and self.schedule.width == 1)
        self.kit = Kit(hero, quick=self.quick, weapon="0x024C" if hero == 5 and self.quick else "auto")
        self.notes = readings(hero, self.schedule.width == 2)
        self.panels = []
        self.gear = []
        self.exchange = Exchange()
        self.no_input = self.last = None
        self.dead = self.empty = self.first = None
        self.reason = None
        self.flags = []
        self.opened = None
        self.last_valid = None
        self.missing = None

    def step(self, f, s, c, m, screen, ram=None):
        if self.last is not None and f != self.last + 1:
            raise ValueError("继续前需要连续帧")
        if self.opened is None:
            self.opened = f
        self.last = f
        a = c.get(36) or {}
        players = s.get("players") or {}
        p = players.get(1) or {}
        active = s.get("chapter_signal") == 8 and not s.get("transition")
        if active and self.no_input is None and not self.reason:
            for seat in (2, 3, 4):
                who = (players.get(seat) or {}).get("character_id")
                body = c.get(35 + seat) or {}
                if (
                    type(who) is int
                    and 0 <= who < len(PLAYER_ROLES)
                    and body.get("form") == body.get("role") == PLAYER_ROLES[who]
                    and (body.get("hp") or 0) > 0
                ):
                    self.stop(f, "检测到额外玩家")
                    break
        hud = p.get("character_id") == self.hero
        if (
            p
            and p.get("character_id") is not None
            and not hud
            and self.no_input is None
            and s.get("chapter_signal") == 8
            and not s.get("transition")
        ):
            self.stop(f, "选人身份变化")
        score = p.get("score") if hud else None
        my_body = a.get("form") == self.role and a.get("role") == self.role
        if (
            self.first is None
            and active
            and set(players) == {1}
            and hud
            and my_body
            and p.get("lives_with_current") == 1
            and a.get("hp") == 128
            and p.get("gauge_full") == 5
        ):
            self.first = dict(
                frame=f,
                hp=a["hp"],
                lives=p.get("lives_with_current"),
                bars=p.get("gauge_full"),
                score=score,
                weapon=p.get("weapon_id_hint"),
                armor=p.get("equipment_candidates"),
                bag=p.get("item_candidates"),
            )
        q = self.schedule
        parsed = q.observe(f, s, c, m)
        reset = parsed.began
        current = q.current
        if q.retired is not None:
            c = q.field(c)
        down = bool(current and current.end is not None)
        marks = {}
        if reset:
            self.bags.append(Pickup(wait_blink=not self.quick))
            self.events.append([])
            self.points.begin(f)
            self.panel = Panel(self.hero, self.notes)
            # Preserve the tested fallback in matches with a known opening.
            # An unknown first encounter enables extra live-lane checks for this run.
            if self.panels:
                self.panel.unfamiliar = self.panels[0].unfamiliar
            self.pilot = self.panel.backup
            self.panels.append(self.panel)
            marks["start"] = reset
            self.missing = None
        if (
            parsed.defend
            and (current is None or down)
            and s.get("chapter_signal") == 8
            and not s.get("transition")
        ):
            if self.missing is None:
                self.missing = f
            if f - self.missing > 120:
                self.stop(f, "未在已选名单核到完整对手")
        else:
            self.missing = None
        if parsed.finished:
            marks["end"] = True
        if my_body and a.get("hp") == 0 and self.first and not s.get("transition"):
            if self.dead is None:
                self.dead = f
                marks["zero"] = True
                if self.panels:
                    self.panel.active = ()
                    self.panel.drink = None
        elif my_body and a.get("hp"):
            if self.dead is not None:
                marks["returned"] = True
            self.dead = None
        if self.first and (hud and a.get("hp") or s.get("chapter_signal") == 8):
            self.last_valid = f
        freed = self.last_valid is not None and f - self.last_valid > 120
        seen = bool((down or self.dead is not None or freed) and f % 3 == 0)
        cue = screen_read(screen()) if seen else None
        if cue and cue["kind"] in ("name_entry", "thanks", "personal", "ranking", "credits"):
            if self.no_input is None:
                self.no_input = f
                marks["finish_screen"] = cue["kind"]
        self.points.observe(f, score, down=down, sampled=seen, screen=cue)
        tally = self.points.latest
        if tally and tally.settled == f:
            marks["award"] = True
        if tally and tally.stop_loot == f:
            marks["stop_loot"] = True
        freeze = (
            not players
            and s.get("pause_combat") is True
            and my_body
            and (a.get("hp") or 0) > 0
            and self.panels
            and parsed.defend
            and not down
        )
        enabled = (
            self.dead is None
            and self.no_input is None
            and self.reason is None
            and s.get("chapter_signal") == 8
            and not s.get("transition")
            and not s.get("prompt")
            and (set(players) == {1} and bool(p) or bool(freeze))
        )
        if not enabled and self.panels and self.panel.active:
            self.panel.interrupt(f)
        pad, label = 0, "等待"
        safe = bool(enabled and parsed.pickup and down and tally and not tally.stop_loot)
        items = None
        if enabled and self.first and not self.kit.done:
            vacant = (
                not q.rounds
                and not parsed.defend
                and not any(c.get(i, {}).get("hp") for i in range(28, 36))
            )
            items = self.kit.decide(f, s, c, m, safe=vacant)
            self.gear.extend(self.kit.events)
        if items is not None:
            pad, label = items
        elif current:
            picker = self.bags[-1]
            action = picker.decide(f, s, c, m, safe=safe)
            self.events[-1].extend(picker.events)
            if safe and action is not None:
                pad, label = action
            if parsed.defend and enabled:
                pad, label = self.combat(f, s, c, m)
        elif parsed.defend and enabled:
            pad, label = self.combat(f, s, c, m)
        if items is None and parsed.defend and enabled:
            target = getattr(self.pilot, "assigned", {}).get(1)
            if type(target) is int and 1 <= target <= 8:
                marks["assigned_slot"] = target
        if enabled and down and ram is not None and not parsed.defend:
            entry = len(self.exchange.events)
            change = self.exchange.decide(f, s, c, m, ram, self, pad)
            self.gear.extend(self.exchange.events[entry:])
            if change is not None:
                pad, label = change
        if pad & (pgm.START | pgm.COIN) or not enabled and pad:
            raise RuntimeError("按键越界")
        if self.no_input is not None:
            pad, label = 0, "结算松手"
        if cue and cue["kind"] == "personal" and self.points.personal and down:
            ranked = q.cleared and self.dead is None and self.points.confirmed
            self.reason = "个人榜" if ranked else "个人榜需对账"
        if self.no_input is not None and f - self.no_input > 5800:
            self.reason = self.reason or "结算等候上限"
        if self.dead is not None and f - self.dead > 4096 and not q.cleared:
            self.reason = self.reason or "零血后无新战斗"
        if self.first is None and f - self.opened > 3600 and not self.reason:
            self.stop(f, "开局未核到满血满气的选定武将")
        if q.cleared and current and current.end is not None and f - current.end > 9000 and not self.reason:
            self.stop(f, "末战结束但未核到个人榜")
        if not q.rounds and self.first and f - self.first["frame"] > 3600:
            self.reason = "首场未识别"
        return pad, label, cue, seen, len(q.rounds), marks

    def stop(self, f, why):
        self.flags.append([f, why])
        self.reason = why
        self.no_input = f

    def combat(self, f, s, c, m):
        if self.panels and self.schedule.current and self.schedule.current.end is None:
            return self.panel.decide(f, s, c, m, tuple(self.schedule.current.tracks))
        (pad,) = self.pilot.decide(f, s, c, m, (0,), seats={1})
        return pad, self.pilot.labels[1]

    def result(self):
        q = self.schedule
        return dict(
            learned=[
                dict(tally=a.tally, used=len(a.used), skipped=a.skipped, miss=a.first_miss)
                for a in self.panels
            ],
            end=self.last,
            reason=self.reason,
            locked=self.no_input,
            zero=self.dead,
            started=self.first,
            ordered=q.next,
            cleared=q.cleared,
            score=self.points.report(),
            flags=self.flags,
            gear=self.gear,
            rounds=q.records(),
            receipts=[t.receipts for t in self.bags],
            events=self.events,
        )
