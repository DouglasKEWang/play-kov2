"""A single confirmed weapon exchange for a solo player in a clear room."""
if __package__:
    from . import live_items as items, live_pack, live_weapon_policy as weapons, reactions
    from .live_throw import bag, positioned
    from .solo_nanjun import Select
    from .pgm import B, C, D
else:
    import live_items as items
    import live_pack
    import live_weapon_policy as weapons
    import reactions
    from live_throw import bag, positioned
    from solo_nanjun import Select
    from pgm import B, C, D


# HUD identities. The two archers share the pickup but not their B restrictions.
PAIRS = {0: ("0x023D", "0x023E"), 9: ("0x023D", "0x023E"),
         1: ("0x0240", "0x0241"), 10: ("0x0240", "0x0241"),
         4: ("0x0248", "0x024A"), 13: ("0x0248", "0x024A"),
         6: ("0x024E", "0x024F"), 15: ("0x024E", "0x024F"),
         7: ("0x0251", "0x0253"), 16: ("0x0251", "0x0253"),
         5: ("0x0248", "0x024C"), 14: ("0x0248", "0x024C"),
         3: ("0x0244", "0x0246"), 12: ("0x0244", "0x0246")}


def _clear(s, combat, motion, seat):
    if any(s.get(k) for k in ("transition", "prompt", "position_suspended", "boss", "second_boss",
                               "enemies", "edge_attacks")):
        return False
    body = motion.get(35+seat, {})
    if not positioned(body) or body["mode"] != 2 or body["vertical_offset"]:
        return False
    for j in range(28, 36):
        if not combat.get(j, {}).get("hp"):
            continue
        other = motion.get(j, {})
        if not positioned(other) or (other["mode"] in (1, 2, 3, 6, 8) and
                abs(other["world_x"] - body["world_x"]) < 244 and
                abs(other["world_y"] - body["world_y"]) < 85):
            return False
    return True


class StarterRelease:
    """Recover a missed or accidentally reversed discard during a forced wait."""

    def __init__(self):
        self.previous = self.stage = self.confirmed = None
        self.quiet = 0
        self.tried = set()

    def _stop(self, p):
        self.stage = None
        if self.owns_panel and p.get("open_panel") == "items":
            return C, "停止腾格，收起自动打开的道具盘"

    def decide(self, f, s, c, m, *, dock=False, blocked=False):
        last, self.previous = self.previous, None
        if set(s.get("players", ())) != {1}:
            self.stage = None
            return
        p, body, actor = s["players"][1], m.get(36, {}), c.get(36, {})
        hero, hand = p.get("character_id"), p.get("weapon_id_hint")
        room = s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal")
        if (type(hero) is not int or hero not in range(18) or hero % 9 == 8
                or actor.get("role") != reactions.PLAYER_ROLES[hero] or actor.get("form") != actor["role"]
                or not actor.get("hp") or not p.get("lives_with_current") or p.get("form_hint")
                or s.get("transition") or s.get("prompt") or s.get("position_suspended")):
            self.stage = None
            return
        old = f"0x02{live_pack.weapons.CHALLENGE[hero % 9][0]:02X}"
        identity = room, hero, hand, p["lives_with_current"], actor["hp"]
        stamp = room, hero, old
        if self.stage is None:
            if (stamp in self.tried or blocked or hand == old or not live_pack.replaceable(hero, old, hand)
                    or not reactions.ready(p) or not p.get("panel_closed") or s.get("pause_combat")
                    or s.get("drops") or s.get("chests") or not _clear(s, c, m, 1)):
                return
            x, y, timer = body["world_x"], body["world_y"], s.get("timer_hint")
            if room == (2, 4, 1) and (p.get("center_x") or 0) >= 402 and timer in (9, 10, 11):
                wait = 8
            # 莽张飞 can stop higher on the sloping rail. Confirm the
            # equipped spear, selected starter, and the same stationary wait.
            elif (room == (4, 1, 1) and dock and x >= 399 and timer == 9
                  and (y >= 234 or (hero == 10 and hand == "0x0241" and y >= 230
                                    and p.get("hud_item_id") == old))
                  and not s.get("exit_hint")):
                wait = 12
            else:
                return
            inv = bag(p)
            active = p.get("hud_item_id")
            if (not inv or inv.get(old) != 1 or hand in inv or not active or not inv.get(active)
                    or not items.item_ready(s, 1, active, inv[active])):
                return
            evidence = identity, x, y, p.get("selected_slot"), inv
            self.quiet = self.quiet + 1 if last == (f-1, evidence) else 1
            self.previous = f, evidence
            if self.quiet < wait:
                return
            self.stage, self.start, self.identity = "select", f, identity
            self.before, self.after = inv, {i: n for i, n in inv.items() if i != old}
            self.select, self.owns_panel = Select(), False
            self.immediate = wait == 12 and active != old
            self.release_at = None
            self.tried.add(stamp)
        if self.identity != identity or f-self.start > 78:
            return self._stop(p)
        inv = bag(p)
        if self.stage == "confirm":
            if inv == self.after:
                self.confirmed, self.stage = f, None
                if room[0] == 2:
                    return 0, "已核对初始武器离包"
                return
            if f-self.pressed > 30:
                self.stage = None
            if (room[0] == 2 and f-self.pressed <= 17 and not s.get("enemies")
                    and not s.get("edge_attacks")):
                return 0, "等初始武器离包"
            return
        if (inv != self.before or not _clear(s, c, m, 1) or s.get("drops")
                or (p.get("open_panel") and not self.owns_panel) or s.get("chests")):
            if self.stage == "press":
                self.stage = "confirm"
                return
            return self._stop(p)
        if f-self.start < 4 and not self.immediate:
            return 0, "等候过场，先松开方向"
        if self.stage == "select":
            key = True if self.immediate and items.item_ready(s, 1, old, 1) else self.select.choose(f, s, p, old)
            if key is None:
                return self._stop(p)
            if key is not True:
                if key == C and p.get("panel_closed"):
                    self.owns_panel = True
                return key, "核对初始" + live_pack.NAMES[old] + "的位置"
            if self.immediate:
                if self.release_at is None:
                    self.release_at = f+6
                if f < self.release_at:
                    return 0, "收盘后先松开按键"
            self.pressed, self.stage = f, "press"
        if (f-self.pressed >= (1 if room[0] == 2 else 2) or not items.item_ready(s, 1, old, 1)
                or not reactions.ready(p) or s.get("pause_combat")):
            self.stage = "confirm"
            return
        if room[0] == 2:
            self.stage = "confirm"
        return B | C, "仍持" + live_pack.NAMES[hand] + "，补丢初始" + live_pack.NAMES[old]


class Exchange:
    """Only the wheel opened here may receive a direction. No blind D or discard."""

    weapon_goal = None

    def __init__(self, *, quiet_frames=1, weapon_goal=None):
        self.weapon_goal = weapon_goal
        self.quiet_frames = quiet_frames
        self.quiet = 0
        self.stage = self.previous = self.identity = None
        self.used = self.dropped = self.swapped = self.discarded = None
        self.attempts = 0

    def _abort(self, p):
        close = self.stage in ("open", "select") and p.get("open_panel") == "items"
        self.stage = None
        if close:
            return C, "停止换装，收起道具盘"

    def _begin(self, f, p, identity, inv, old, new):
        if (self.used is not None or self.attempts >= 2 or not inv or inv.get(new) != 1 or old in inv
                or p.get("weapon_id_hint") != old or not p.get("panel_closed") or not reactions.ready(p)):
            return False
        self.identity = identity
        self.before = inv
        self.after = inv.copy()
        del self.after[new]
        self.after[old] = 1
        self.since = self.started = f
        self.stage = "settle"
        self.attempts += 1
        return True

    def decide(self, f, s, combat, motion):
        p = s.get("players", {}).get(1) or {}
        hero = p.get("character_id")
        if type(hero) is not int or hero not in PAIRS or set(s.get("players") or ()) != {1}:
            self.stage = None
            return
        old, new = PAIRS[hero]
        if not weapons.prefer(hero, old, new) and self.weapon_goal != new:
            self.stage = None
            return
        role = reactions.PLAYER_ROLES[hero]
        actor = combat.get(36, {})
        identity = (hero, p.get("lives_with_current"), actor.get("hp"), s.get("phase_byte"))
        if self.previous != f-1:
            self.stage = None
            self.quiet = 0
        self.previous = f
        if (not actor.get("hp") or actor.get("role") != role or actor.get("form") != role
                or p.get("form_hint") or not p.get("lives_with_current")
                or s.get("transition") or s.get("prompt") or s.get("position_suspended")):
            self.stage = None
            self.quiet = 0
            return
        inv = bag(p)
        if self.stage is None:
            # A defeated sprite can flash on and off. Don't use up the
            # equipment attempts in the few frames between flashes.
            if s.get("pause_combat") or not _clear(s, combat, motion, 1):
                self.quiet = 0
                return
            self.quiet = getattr(self, "quiet", 0) + 1
            if (self.quiet < getattr(self, "quiet_frames", 1)
                    or not self._begin(f, p, identity, inv, old, new)):
                return
        if identity != self.identity or f-self.started > 100:
            return self._abort(p)
        age = f-self.since
        name = live_pack.NAMES[new]
        # After D the hand and wheel update on different frames. No second
        # key until both have independently confirmed the same exchange.
        if self.stage in ("receipt", "discard"):
            if s.get("enemies") or s.get("edge_attacks") or age > 38:
                return self._abort(p)
            if self.stage == "discard":
                if p.get("weapon_id_hint") == new and inv == {k:v for k,v in self.after.items() if k != old}:
                    self.discarded, self.stage = f, None
                    return 0, "已确认腾出背包格，持" + name
                return 0, "核对初始武器离包"
            if p.get("weapon_id_hint") != new or inv != self.after:
                return 0, "核对" + name + "换装结果"
            if self.swapped is None:
                self.swapped = f
            if not weapons.discardable(hero, new, old, protected=(self.weapon_goal,)):
                self.stage = None
                return 0, "已持" + name + "，保留" + live_pack.NAMES[old]
            # Equipping a blade puts its owner in mode 6. Wait for the
            # standing pose before testing a possible discard, not just D.
            if motion.get(36, {}).get("mode") == 6:
                return 0, "等待武器换手动作结束"
            if not _clear(s, combat, motion, 1):
                self.stage = None
                return
            if (age < 18 or not reactions.ready(p) or not p.get("panel_closed")
                    or not items.item_ready(s, 1, old, 1)):
                return 0, "核对手持及初始武器高亮"
            self.dropped = self.since = f
            self.stage = "discard"
            return B | C, "已确认换上" + name + "，丢出初始" + live_pack.NAMES[old]
        if (inv != self.before or p.get("weapon_id_hint") != old or not _clear(s, combat, motion, 1)):
            return self._abort(p)
        if self.stage == "settle":
            if age < 5:
                return 0, "拾取后松手，核对" + name
            if not reactions.ready(p) or not p.get("panel_closed"):
                return self._abort(p)
            if not items.item_ready(s, 1, new, 1):
                self.stage, self.since = "open", f
                return C, "开盘寻找" + name
            self.stage = "closed"
        if self.stage in ("open", "select"):
            if age < (9 if self.stage == "open" else 4):
                return 0, "观察道具盘"
            if p.get("open_panel") != "items":
                return self._abort(p)
            row = next((v for v in p.get("panel_slots", ()) if v.get("id") == new and v.get("count") == 1), None)
            if row and row.get("selected"):
                self.stage, self.since = "closed", f
                return C, "确认" + name + "高亮，收盘"
            direction = items.VECTOR.get(str(row.get("direction"))) if row else None
            if self.stage == "open" and direction:
                self.stage, self.since = "select", f
                return direction, "转到" + name
            return self._abort(p)
        if age < 6:
            return 0, "等收盘"
        if (not reactions.ready(p) or not p.get("panel_closed") or s.get("pause_combat")
                or not items.item_ready(s, 1, new, 1)):
            return self._abort(p)
        self.used = self.since = f
        self.stage = "receipt"
        return D, "换上" + name


class WeaponSlot:
    """Handle an incidental weapon after the room-specific controllers have yielded.

    One transaction at a time. A switch needs a new reading of both hand and
    inventory. Discarding the replaced item is always a separate decision.
    """

    def __init__(self):
        self.last = self.stable = self.active = self.pressed = None
        self.tried = set()
        self.swapped = self.discarded = None

    def _stop(self, p):
        self.active = self.stable = None
        if self.opened and p.get("open_panel") == "items":
            return C, "停止换装，收起道具盘"

    def _plan(self, hero, hand, stock, goal):
        target = weapons.best(hero, hand, stock)
        if not target or hand == goal and target != hand:
            return
        if target != hand:
            return D, target
        spare = next((code for code in stock
                      if weapons.discardable(hero, hand, code, protected=(goal,))), None)
        if spare is not None:
            return B | C, spare

    def decide(self, f, s, c, m, *, busy=False, weapon_goal=None):
        players = s.get("players") or {}
        p, actor = players.get(1) or {}, c.get(36, {})
        hero, hand, lives = p.get("character_id"), p.get("weapon_id_hint"), p.get("lives_with_current")
        room = s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal")
        previous, self.last = self.last, f
        if previous != f - 1:
            self.active = self.stable = None
        if (set(players) != {1} or s.get("chapter") not in range(1, 7) or type(hero) is not int
                or not 0 <= hero < 18 or not lives or not actor.get("hp") or p.get("form_hint")
                or actor.get("role") != actor.get("form") or actor.get("form") != reactions.PLAYER_ROLES[hero]
                or s.get("transition") or s.get("prompt") or s.get("position_suspended")):
            self.active = self.stable = None
            return
        owner = room, hero, lives, actor["hp"]
        stock = bag(p)
        if self.active and self.pressed is not None:
            key, item = self.active
            # No inference from the cursor. A new hit or room invalidates a
            # pending receipt. Never repeat an irreversible key on timeout.
            if self.owner == owner and stock == self.after and hand == self.expected:
                if key == D:
                    self.swapped = f, item
                else:
                    self.discarded = f, item
                self.active = None
            elif self.owner != owner or f - self.pressed > 42:
                self.active = None
            elif not busy and _clear(s, c, m, 1):
                return 0, "核对手持武器和背包变动"
            return
        if (busy or not stock or not _clear(s, c, m, 1) or s.get("hit_lanes")
                or s.get("drops") or s.get("chests") or s.get("horse_race")
                or s.get("timer_hint") in range(7)):
            self.stable = None
            if self.active:
                return self._stop(p)
            return
        plan = self._plan(hero, hand, stock, weapon_goal)
        if self.active is None:
            stamp = room, hero, lives, hand, plan
            if (not plan or stamp in self.tried or not p.get("panel_closed") or p.get("open_panel")
                    or s.get("pause_combat") or not reactions.ready(p)):
                self.stable = None
                return
            evidence = owner, hand, stock, plan
            if self.stable != evidence:
                self.stable, self.since = evidence, f
            if f - self.since < 8:
                return
            self.owner, self.hand, self.before, self.active = evidence
            self.start, self.opened, self.select = f, False, Select()
            self.stable = self.pressed = None
            self.tried.add(stamp)
            return 0, "清场后先松手，核对备用武器"
        if (self.owner != owner or self.hand != hand or self.before != stock or self.active != plan
                or f - self.start > 80 or p.get("open_panel") and not self.opened):
            return self._stop(p)
        key, item = plan
        name = live_pack.NAMES[item]
        selected = self.select.choose(f, s, p, item)
        if selected is None:
            return self._stop(p)
        if selected is not True:
            if selected == C and p.get("panel_closed"):
                self.opened = True
            return selected, "选择" + name
        if not reactions.ready(p) or not items.item_ready(s, 1, item, 1):
            return self._stop(p)
        self.pressed, self.expected = f, item if key == D else hand
        self.after = {code: n for code, n in stock.items() if code != item}
        if key == D:
            self.after[hand] = 1
            return D, "换上" + name
        return B | C, "已持" + live_pack.NAMES[hand] + "，丢出" + name

