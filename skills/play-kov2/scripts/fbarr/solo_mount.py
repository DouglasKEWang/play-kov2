"""Use confirmed recruits at the elephant or to protect the last life in the finale."""
if __package__:
    from . import live_items as items, reactions
    from .live_moves import motion_key
    from .solo_nanjun import Select
    from .live_throw import bag
    from .pgm import A, C, D, DOWN, LEFT, RIGHT, UP
else:
    import live_items as items
    import reactions
    from live_moves import motion_key
    from solo_nanjun import Select
    from live_throw import bag
    from pgm import A, C, D, DOWN, LEFT, RIGHT, UP


ALLIES = {29: ("夏侯惇", "翻天斩"), 26: ("曹仁", "上天下地"), 42: ("骑象孟优", "地动山摇")}
SEALS = {items.XIAHOU_SEAL: 29, items.CAO_REN_SEAL: 26}
TIGER = "0x0239"


def recruit_in_slot(s, a):
    """The cabinet reports the active fighting role separately from the original."""
    if (s.get("chapter_signal"), s.get("phase_byte")) not in ((6, 0), (6, 8)):
        return
    p = s.get("players", {}).get(1) or {}
    who = a.get("role")
    if who == 42 and s.get("phase_byte") != 0:
        return
    # Some portraits lose the timed badge while the active role and the
    # portrait's original role are still independently available.
    if (who in ALLIES and p.get("form_hint") in (None, ALLIES[who][0])
            and a.get("form") in reactions.PLAYER_ROLES
            and reactions.identified_players(s).get(1, (None, None))[1] == a.get("form")):
        return who


def ally(s, a):
    """Only a living recruit may receive actions. A finishing blow is report-only."""
    if a.get("hp"):
        return recruit_in_slot(s, a)


LONG_SPEARS = {8: 9, 17: 20}  # Sun Quan portraits mapped to active combat roles.


def _spear_window(role, p, body, foot):
    # A close cross-lane opening for the ordinary officer. The alternate
    # officer starts his selection while the enemy has stopped charging.
    x, y = foot.get("world_x"), foot.get("world_y")
    px, py = body.get("world_x"), body.get("world_y")
    if not all(type(v) is int for v in (x, y, px, py)):
        return False
    dx, dy = abs(x-px), abs(y-py)
    if dx > 176 or dy > 48 or (dy <= 12 and dx < 116) or foot.get("mode") == 6:
        return False
    if p.get("open_panel"):
        return p["open_panel"] == "items"
    if p.get("gauge_full") != 0:
        return False
    return foot.get("mode") == 2 if role == 20 else dy >= 24 and dx <= 96


def _tiger_target(s, c, m, *, expert=False):
    """Wait for both a known enemy body and a matching mounted health bar."""
    if ((s.get("chapter_signal"), s.get("phase_byte")) != (6, 0)
            or set(s.get("players") or {}) != {1} or s.get("transition")
            or s.get("position_suspended") or s.get("prompt")):
        return
    p, me, body = s["players"][1], c.get(36, {}), m.get(36, {})
    portrait = p.get("character_id")
    spear = expert and portrait in LONG_SPEARS
    role = LONG_SPEARS[portrait] if spear else 14
    if (s.get("section_signal") not in ((1, 2) if spear else (2,))
            or (not spear and portrait != 12) or me.get("role") != role or me.get("form") != role
            or reactions.identified_players(s).get(1, (None, None))[1] != role
            or p.get("weapon_id_hint") != ("0x0254" if spear else "0x0246") or p.get("form_hint")
            or p.get("gauge_full") not in (0, 1) or not p.get("lives_with_current")
            or (me.get("hp") or 0) < 42 or not p.get("position_valid")
            or body.get("mode") != 2 or body.get("vertical_offset") != 0
            or not p.get("item_candidates") or items.quantity(p, TIGER) != 1
            or any(items.quantity(p, code) for code in SEALS)):
        return
    panel, clock = s.get("boss") or {}, s.get("timer_hint")
    index = panel.get("slot")
    if (type(clock) is not int or not 25 <= clock <= (94 if spear else 66) or panel.get("name") != "孟优"
            or type(index) is not int or not 1 <= index <= 8):
        return
    # Ally and enemy can both be role 42. Never include the player slots.
    slot = index + 27
    enemy, foot = c.get(slot, {}), m.get(slot, {})
    x, camera = foot.get("world_x"), (s.get("camera") or {}).get("x")
    if spear and (not _spear_window(role, p, body, foot)
                  or any(a.get("slot") != index for a in s.get("edge_attacks") or ())):
        return
    if me["hp"] < 50:
        # With a spare life we can select the token nearby, but
        # must step off the elephant's lane before confirming the summon.
        y, px, py = foot.get("world_y"), body.get("world_x"), body.get("world_y")
        if (p.get("lives_with_current") != 2 or not all(type(v) is int for v in (x, y, px, py))
                or abs(x-px) > 94 or abs(y-py) > 36
                or (abs(y-py) <= 12 and items.item_ready(s, 1, TIGER, 1))):
            return
    if (enemy.get("role") == enemy.get("form") == 42
            and enemy.get("hp") == panel.get("hp_pixels") and (enemy.get("hp") or 0) >= (260 if spear else 375)
            and type(x) is int and type(camera) is int and -3 <= x-camera <= 457
            and foot.get("mode") in (2, 3, 6, 8)):
        return slot


def final_target(s, c, m, body):
    """Exclude the off-screen mage, a stale health bar and the alternative duel."""
    names = {"孙权": 9, "曹操": 22}
    candidates = []
    for label in ("boss", "second_boss"):
        panel = s.get(label) or {}
        role = names.get(panel.get("name"))
        index = panel.get("slot")
        if role is None or type(index) is not int or index not in range(1, 9):
            continue
        slot = 27 + index
        hp = panel.get("hp_pixels")
        foe = c.get(slot, {})
        if not hp or foe.get("role") != role or foe.get("hp") != hp:
            continue
        pos = m.get(slot, {})
        if all(type(row.get(k)) is int for row in (body, pos) for k in ("world_x", "world_y")):
            cost = abs(pos["world_x"]-body["world_x"])+3*abs(pos["world_y"]-body["world_y"])
            candidates.append((cost, slot))
    if candidates:
        return min(candidates)[1]


WATER_TACTIC = "0x0223"


def _water_target(s, c, m):
    """Read the elephant and bar together. The slot disappears at the edge."""
    p = (s.get("players") or {}).get(1) or {}
    hero = c.get(36, {})
    if ((s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal")) != (6, 0, 2)
            or set(s.get("players") or {}) != {1} or p.get("form_hint")
            or p.get("character_id") != 17 or hero.get("role") != 20 or hero.get("form") != 20
            or p.get("weapon_id_hint") != "0x0254" or p.get("gauge_full") != 0
            or not p.get("lives_with_current") or not hero.get("hp") or s.get("prompt")
            or s.get("transition") or s.get("position_suspended")):
        return
    inventory = bag(p) or {}
    if inventory.get(WATER_TACTIC) != 1 or any(inventory.get(k) for k in SEALS):
        return
    panel = s.get("boss") or {}
    slots = [i for i in range(28, 36) if c.get(i, {}).get("role") == 42 and c[i].get("hp")]
    if len(slots) != 1 or panel.get("name") != "孟优":
        return
    slot = slots[0]
    if (panel.get("slot") not in (None, slot-27) or c[slot]["hp"] != panel.get("hp_pixels")
            or c[slot]["hp"] <= 1):
        return
    foot, target = m.get(36, {}), m.get(slot, {})
    if (any(type(b.get(k)) is not int for b in (foot, target) for k in ("world_x", "world_y"))
            or foot.get("vertical_offset") != 0 or target.get("vertical_offset") != 0):
        return
    return slot, target["world_x"]-foot["world_x"], target["world_y"]-foot["world_y"]


def _safe_wheel(s, c, m, slot):
    """Keep the wheel closed near a guard. Ignore the far elephant and a flung soldier."""
    exempt = {slot-27}
    for i in range(28, 36):
        if i == slot or not c.get(i, {}).get("hp"):
            continue
        foot = m.get(i, {})
        if any(type(foot.get(k)) is not int for k in ("world_x", "world_y", "vertical_offset")):
            return False
        dx = abs(foot["world_x"]-m[36]["world_x"])
        if (c[i].get("role") == 48 and foot.get("mode") == 8
                and (dx > 72 or foot["vertical_offset"] < -54)):
            exempt.add(i-27)
        elif dx < 176 and abs(foot["world_y"]-m[36]["world_y"]) < 43:
            return False
    return all(mark.get("slot") in exempt for mark in s.get("edge_attacks") or ())


class WaterTactic:
    """Intercept the elephant on its return when Ba Sun Quan has no recruit or meter."""

    def __init__(self):
        self.trail = []
        self.start = self.wheel = self.owner = None
        self.retired = False

    def decide(self, f, s, c, m):
        if self.retired:
            return
        reading = _water_target(s, c, m)
        p = (s.get("players") or {}).get(1) or {}
        if reading:
            slot, dx, dy = reading
            owner = p["lives_with_current"], c[36]["hp"], slot
            if self.start is None:
                if self.trail and self.trail[-1][0] != f-1:
                    self.trail.clear()
                self.trail = [v for v in self.trail if f-v[0] <= 24 and v[1] == slot]
                x = m[slot]["world_x"]
                receding = any((x-old)*(1 if dx > 0 else -1) >= 48 for _, _, old in self.trail)
                self.trail.append((f, slot, x))
                timer = s.get("timer_hint")
                if (not receding or not 235 <= abs(dx) <= 410 or abs(dy) > 38 or s.get("edge_attacks")
                        or not reactions.ready(p) or not p.get("panel_closed") or s.get("pause_combat")
                        or m[slot].get("mode") != 3 or s["boss"].get("slot") != slot-27
                        or m[36].get("mode") != 2 or type(timer) is not int or not 10 <= timer <= 62):
                    return
                if not _safe_wheel(s, c, m, slot):
                    return
                self.start, self.owner, self.wheel = f, owner, Select()
            if (owner == self.owner and 0 <= f-self.start <= 71 and abs(dx) >= 236
                    and _safe_wheel(s, c, m, slot)):
                cue = self.wheel.choose(f, s, p, WATER_TACTIC)
                if cue is True:
                    if (m[36].get("mode") == 2 and reactions.ready(p) and p.get("panel_closed")
                            and items.item_ready(s, 1, WATER_TACTIC, 1) and abs(dx) >= 242 and abs(dy) <= 36):
                        self.retired = True
                        return D, "核对水兵策，拦截回身的骑象孟优"
                elif cue is not None:
                    return cue, "骑象孟优冲远，选择水兵策"
        if self.start is not None:
            self.retired = True
            return (C if p.get("open_panel") == "items" else 0), "停止选用水兵策"
        self.trail.clear()


class CaoRenOpener:
    """Try an A attack. Confirm each hit before pressing again, up to three times."""

    def __init__(self):
        self.opened = False
        self.owner = self.press = None
        self.last = self.start = None
        self.presses = 0

    def decide(self, f, s, c, m, *, expert):
        old, self.owner = self.owner, None
        p = (s.get("players") or {}).get(1) or {}
        me, body = c.get(36, {}), m.get(36, {})
        if ((self.opened and not old) or not p or not p.get("lives_with_current")
                or s.get("section_signal") not in (1, 2) or s.get("prompt") or s.get("transition")
                or s.get("position_suspended") or p.get("open_panel") or body.get("mode") == 8
                or set(s.get("players") or {}) != {1} or not me.get("hp") or s.get("pause_combat")):
            return
        if not old:
            if body.get("mode") != 2 or body.get("vertical_offset") != 0:
                return
            self.opened = True
            # On Normal the standard launcher is sufficient with plenty of time.
            remaining = s.get("timer_hint")
            if type(remaining) is not int or not 1 <= remaining <= (99 if expert else 65):
                return
            self.start = f
        if old and (self.last != f-1 or f-self.start > 130):
            return
        panel = s.get("boss") or {}
        index = panel.get("slot")
        if panel.get("name") != "孟优" or type(index) is not int or not 1 <= index <= 8:
            return
        slot = index+27
        enemy, feet = c.get(slot, {}), m.get(slot, {})
        who = slot, me["form"], p["lives_with_current"], me["hp"]
        if ((old and old != who) or enemy.get("role") != 42 or (enemy.get("hp") or 0) < 2
                or feet.get("vertical_offset") != 0
                or any(type(a.get(k)) is not int for a in (body, feet) for k in ("world_x", "world_y"))):
            return
        # The bar drains one pixel at a time after a hit. During our own
        # attack it must fall between the observed start and current HP.
        shown = panel.get("hp_pixels")
        ceiling = self.press[2] if self.press else enemy["hp"]
        if type(shown) is not int or not enemy["hp"] <= shown <= ceiling:
            return
        dx, dy = feet["world_x"]-body["world_x"], feet["world_y"]-body["world_y"]
        if abs(dx) > 84 or abs(dy) > 18 or feet.get("mode") not in (2, 8):
            return
        if not old:
            for i in range(28, 36):
                if i == slot or not c.get(i, {}).get("hp"):
                    continue
                guard = m.get(i, {})
                if (any(type(guard.get(k)) is not int for k in ("world_x", "world_y"))
                        or (abs(guard["world_x"]-body["world_x"]) < 108
                            and abs(guard["world_y"]-body["world_y"]) < 22)):
                    return
        self.owner, self.last = who, f
        if self.press:
            start, side, hp = self.press
            age = f-start
            if age < 9:
                return (side if age < 2 else A if age < 5 else 0), "曹仁贴身普通攻击"
            # Avoid a fourth swing as the foot soldiers close in. A miss
            # also hands control back immediately after recovery.
            if self.presses >= 3 and age >= 26:
                self.owner = None
                return
            if body.get("mode") != 2:
                return 0, "等曹仁收招"
            if enemy["hp"] >= hp or self.presses >= 3:
                self.owner = None
                return
            self.press = None
        side = RIGHT if dx > 0 else LEFT
        if abs(dx) > 50 or abs(dy) > 10:
            move = (side if abs(dx) > 50 else 0) | (UP if dy < -5 else DOWN if dy > 5 else 0)
            return move, "曹仁贴近骑象孟优"
        self.press = f, side, enemy["hp"]
        self.presses += 1
        return side, "曹仁贴身普通攻击"


class Mount:
    # Existing practice points may predate the token trial.
    ticket = summoned = stomp = None

    def __init__(self):
        self.seal = self.wait = self.cast = self.intercept = None
        self.retry = self.until = 0
        self.last = None

    def _token(self, f, s, c, m):
        if self.summoned:
            return
        slot = _tiger_target(s, c, m, expert=getattr(self, "expert", False))
        p = (s.get("players") or {}).get(1) or {}
        if not self.ticket:
            if (not slot or p.get("open_panel") or not p.get("panel_closed")
                    or s.get("pause_combat") or not reactions.ready(p)):
                return
            self.ticket = f, slot, c[36]["hp"], p["lives_with_current"], Select()
        start, original, hp, stock, wheel = self.ticket
        if (f-start <= 52 and slot == original and hp == c[36].get("hp")
                and stock == p.get("lives_with_current")):
            key = wheel.choose(f, s, p, TIGER)
            if key is True:
                self.ticket = None
                self.summoned = f, stock
                self.until = f+56
                return D, "骑象孟优逼近，用虎符接战"
            if key is not None:
                return key, "核对虎符"
        self.ticket = None
        if p.get("open_panel") == "items":
            return C, "虎符条件变化，收盘"

    def _cover_finale(self, f, s, p, a, c):
        if p["lives_with_current"] != 1:
            return False
        if a["hp"] <= 84:
            return True
        # A meal before Zuo Ci does not supply meter. With no bars, let
        # Cao Ren take the opening pincer even if the player is healthy.
        if (getattr(self, "expert", False) or a.get("role") != a.get("form") or a.get("role") != 16
                or set(s.get("players") or {}) != {1} or p.get("gauge_full") != 0):
            return False
        if f < self.until:
            return True
        # The item panel can hide the weapon or a bar. Check both again
        # once it closes, before _deploy is allowed to press D.
        if self.seal == items.CAO_REN_SEAL and (f < self.wait or p.get("open_panel") == "items"):
            return True
        if (p.get("weapon_id_hint") != "0x0262" or not p.get("item_candidates")
                or items.quantity(p, items.XIAHOU_SEAL) or not items.quantity(p, items.CAO_REN_SEAL)):
            return False
        # The second health bar can appear before its slot is identified.
        # Require both named bars and their actual living bodies. final_target
        # still requires at least one confirmed slot before opening the panel.
        bars = {(s.get(k) or {}).get("name"): (s.get(k) or {}).get("hp_pixels")
                for k in ("boss", "second_boss")}
        alive = {(c[i].get("role"), c[i]["hp"]) for i in range(28, 36) if c.get(i, {}).get("hp")}
        return (9, bars.get("孙权")) in alive and (22, bars.get("曹操")) in alive

    def _deploy(self, f, s, p, body):
        if f < self.until:
            return 0, "等降将出场"
        if self.seal is None:
            if (body.get("mode") != 2 or body.get("vertical_offset") or not reactions.ready(p)
                    or not p.get("panel_closed") or s.get("pause_combat")):
                return
            self.seal = next((k for k in SEALS if items.quantity(p, k)), None)
            if not self.seal:
                return
            self.wait, self.retry = f, 0
        code = self.seal
        qty = items.quantity(p, code)
        name = ALLIES[SEALS[code]][0]
        if f < self.wait:
            return 0, "核对降将选择"
        if not qty or self.retry > 4:
            self.seal = None
            return (C if p.get("open_panel") else 0), "令牌条件变化，停止选择"
        if items.item_ready(s, 1, code, qty) and body.get("mode") == 2:
            self.until, self.seal = f+56, None
            reason = "终战保命，请" if s.get("phase_byte") == 8 else "骑象孟优进场，请"
            return D, reason + name + "接战"
        if p.get("open_panel") == "items":
            row = next((r for r in p.get("panel_slots", ())
                        if r["id"] == code and r["count"] == qty), None)
            self.wait = f+9
            if row and row.get("selected"):
                return C, "已核对" + name + "，收盘"
            if row:
                direction = items.VECTOR.get(str(row["direction"]))
                if direction:
                    self.retry += 1
                    return direction, "转向" + name
            self.seal = None
            return C, "无法确认降将，收盘"
        if p.get("panel_closed") and body.get("mode") == 2:
            self.retry += 1
            self.wait = f+12
            return C, "查找" + name
        return 0, "等落地后确认降将"

    def _cross(self, f, actor, body, dx, dy, slot):
        """Cao Ren needs room for his forward charge, not a stationary leap."""
        if getattr(self, "intercept", None):
            start, face, hp, target = self.intercept
            key = motion_key("236B", face, f-start)
            if key is not None and actor["hp"] == hp and slot == target:
                return key, "曹仁天马行空"
            self.intercept = None
        if body.get("mode") != 2 or body.get("vertical_offset"):
            return 0, "等曹仁落地"
        side = LEFT if dx < 0 else RIGHT
        if abs(dx) > 155 or abs(dy) > 16:
            move = (side if abs(dx) > 155 else 0) | (UP if dy < -5 else DOWN if dy > 5 else 0)
            return move, "曹仁对准首领脚线"
        self.intercept = f, side, actor["hp"], slot
        return DOWN, "曹仁天马行空"

    def decide(self, f, s, c, m):
        ordinary = self._route(f, s, c, m)
        if (s.get("phase_byte") == 0 and c.get(36, {}).get("role") == 26
                and ally(s, c[36]) == 26):
            if not getattr(self, "close_ren", None):
                self.close_ren = CaoRenOpener()
            return self.close_ren.decide(f, s, c, m, expert=getattr(self, "expert", False)) or ordinary
        # The timed badge and HUD can vanish during the launcher. A gap in
        # the display must not reset the three-press limit on the same ally.
        if c.get(36, {}).get("role") != 26 or s.get("phase_byte") != 0:
            self.close_ren = None
        return ordinary

    def _route(self, f, s, c, m):
        if hasattr(self, "water_tactic") or (
                s.get("phase_byte") == 0 and c.get(36, {}).get("role") == 20):
            if not hasattr(self, "water_tactic"):
                self.water_tactic = WaterTactic()
            intercept = self.water_tactic.decide(f, s, c, m)
            if intercept is not None:
                return intercept
        if self.last != f-1:
            self.cast = self.seal = self.intercept = None
            self.ticket = self.stomp = None
        self.last = f
        a, body = c.get(36, {}), m.get(36, {})
        p = s.get("players", {}).get(1) or {}
        finale = s.get("phase_byte") == 8
        if (s.get("chapter_signal") != 6 or s.get("phase_byte") not in (0, 8)
                or not p or not a.get("hp") or s.get("transition") or s.get("prompt")
                or s.get("position_suspended") or not p.get("lives_with_current")):
            self.cast = self.seal = self.intercept = None
            self.ticket = self.stomp = None
            if s.get("chapter_signal") != 6 or s.get("phase_byte") != 0:
                self.summoned = None
            return
        if finale:
            mounted = final_target(s, c, m, body)
        else:
            mounted = next((i for i in range(28, 36) if c.get(i, {}).get("role") == 42
                            and c[i].get("hp")), None)
        role = ally(s, a)
        if not finale or role != 26 or p.get("open_panel"):
            self.intercept = None
        if role is None:
            self.cast = None
            self.stomp = None
            eligible = (a.get("role") == 14 or (getattr(self, "expert", False)
                        and a.get("role") in LONG_SPEARS.values()))
            if self.ticket or (not finale and eligible and not self.seal):
                key = self._token(f, s, c, m)
                if key is not None:
                    return key
            if finale and not self._cover_finale(f, s, p, a, c):
                self.seal = None
                return
            if (mounted and a.get("role") == a.get("form")
                    and reactions.identified_players(s).get(1, (None, None))[1] == a["role"]
                    and not p.get("form_hint") and p.get("item_candidates")):
                return self._deploy(f, s, p, body)
            self.seal = None
            return
        self.seal = None
        if role == 42:
            portrait = p.get("character_id")
            origin = 14 if portrait == 12 else None
            if getattr(self, "expert", False) and portrait in LONG_SPEARS:
                origin = LONG_SPEARS[portrait]
            if (not self.summoned or origin is None or a.get("form") != origin
                    or p.get("lives_with_current") != self.summoned[1]
                    or "item_candidates" not in p or items.quantity(p, TIGER)):
                self.stomp = None
                return 0, "核对虎符换身"
        if p.get("open_panel"):
            return C, "降将收盘"
        if s.get("pause_combat"):
            return 0, "等降将站稳"
        if mounted is None and finale:
            self.cast = None
            return 0, "核对终战首领"
        if mounted is None:
            mounted = next((i for i in range(28, 36) if c.get(i, {}).get("hp")
                            and c[i]["role"] in (45, 48, 58, 59, 60)), None)
        if mounted is None:
            return RIGHT, "骑象孟优退场后推进"
        foe = m.get(mounted, {})
        if any(type(actor.get(k)) is not int for k in ("world_x", "world_y") for actor in (foe, body)):
            return 0, "核对降将和首领脚点"
        dx, dy = foe["world_x"]-body["world_x"], foe["world_y"]-body["world_y"]
        side = RIGHT if dx > 0 else LEFT
        if role == 42:
            # The first DOWN can shift our feet by one pixel. Once begun,
            # complete DOWN-UP+B unless hurt or the target was replaced.
            target = c[mounted]
            if self.stomp:
                start, hp, victim, who, facing = self.stomp
                if (0 <= f-start < 8 and hp == a["hp"] and mounted == victim
                        and target.get("role") == who and (target.get("hp") or 0) > 1
                        and body.get("mode") != 8):
                    return motion_key("28B", facing, f-start), "降将地动山摇"
                self.stomp = None
                if f-start < 8:
                    return 0, "中止地动山摇，核对受击和目标"
            if body.get("mode") != 2 or body.get("vertical_offset") != 0 or target["hp"] <= 1:
                return 0, "等骑象孟优收招"
        if finale and role == 26:
            return self._cross(f, a, body, dx, dy, mounted)
        if foe.get("mode") == 1 and abs(dx) > 145:
            self.cast = None
            return (UP if dy < -3 else DOWN if dy > 3 else 0), "等终战首领入场" if finale else "等骑象孟优进入画面"
        reach = 188 if role == 42 else 102 if role == 29 else 125
        if body.get("mode") == 2 and (abs(dy) > 12 or abs(dx) > reach):
            self.cast = None
            move = (side if abs(dx) > reach else 0) | (UP if dy < -5 else DOWN if dy > 5 else 0)
            return move, "降将贴近终战首领" if finale else "降将贴近孟优"
        if role == 42:
            self.stomp = f, a["hp"], mounted, c[mounted]["role"], side
            return DOWN, "降将地动山摇"
        if not self.cast or f-self.cast[0] >= 12 or self.cast[1] != role:
            self.cast = f, role, side
        start, _, face = self.cast
        return motion_key("28B", face, f-start) or 0, "降将" + ALLIES[role][1]
