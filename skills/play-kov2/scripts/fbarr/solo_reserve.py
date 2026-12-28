"""Verify the water stack for the crane or a recovery herb after the bear wave."""
if __package__:
    from . import solo_redblade as redblade
    from . import live_items as items, reactions, solo_spear
    from .live_throw import bag
    from .pgm import C, D
    from .solo_nanjun import Select, count
else:
    import solo_redblade as redblade
    import live_items as items
    import reactions
    import solo_spear
    from live_throw import bag
    from pgm import C, D
    from solo_nanjun import Select, count


def banking(s, c, p, mode="N"):
    """Keep one bar for the bridge or the ice fan's meter for the crane."""
    if solo_spear.reserve(s, c, p, mode):
        return True
    hero = c.get(36, {})
    phase = s.get("phase_byte")
    # The flood worked against incoming barrels but left the strategist
    # with too little meter to reach the crane before the room timed out.
    if (s.get("chapter_signal") == 6 and phase == 2
            and hero.get("role") == hero.get("form") == 16 and not p.get("form_hint")
            and (hero.get("hp") or 0) >= 42
            and any(c.get(i, {}).get("role") == 65 and c[i].get("hp") for i in range(28, 36))):
        return True
    if (s.get("chapter_signal") != 6 or hero.get("role") not in (5, 16)
            or hero.get("form") != hero.get("role") or (hero["role"] == 16 and phase != 2
                                                and not redblade.held(s, p, hero))
            or (p.get("weapon_id_hint") != "0x024D" and not redblade.held(s, p, hero)) or p.get("form_hint")
            or (p.get("lives_with_current") == 1 and (hero.get("hp") or 0) < 22)):
        return False
    if phase == 2:
        return not any(c.get(i, {}).get("role") == 44 and (c[i].get("hp") or 0) > 1
                       for i in range(28, 36))
    return phase in (0, 4)


def window(s, c, m):
    """Do not require a target sprite when a confirmed crane leaves the screen."""
    me = m.get(36, {})
    if (me.get("mode") != 2 or me.get("vertical_offset") != 0
            or type(me.get("world_x")) is not int or type(me.get("world_y")) is not int):
        return
    crane = None
    for i in range(28, 36):
        a, body = c.get(i, {}), m.get(i, {})
        if (a.get("hp") or 0) <= 1:
            continue
        x, y = body.get("world_x"), body.get("world_y")
        if type(x) is not int or type(y) is not int:
            return
        dx = abs(x-me["world_x"])
        if dx < 166 and abs(y-me["world_y"]) <= 46:
            return
        if (a.get("role") == a.get("form") == 44 and a["hp"] > 130 and dx >= 166
                and body.get("mode") in (2, 3, 8) and (body.get("vertical_offset") or 0) <= -35):
            crane = i
    return crane


class Reserve:
    bottles = None  # A wheel opened before stack tracking must be rechecked.

    def __init__(self):
        self.selection = self.slot = self.start = None
        self.cool = 0

    @staticmethod
    def _holder(s, a, p, c=None):
        # A flight out of reach is useful with the ice fan. The archer
        # keeps the last bottle for the later pass with the fire bow.
        if a.get("role") == 14:
            if p.get("character_id") != 12 or p.get("weapon_id_hint") != "0x0246":
                return False
            if s.get("section_signal") == 8:
                return True
            panel = s.get("boss") or {}
            hp = panel.get("hp_pixels")
            foe = (c or {}).get(29, {})
            return (s.get("section_signal") == 9 and set(s.get("players") or {}) == {1}
                    and type(s.get("timer_hint")) is int and s["timer_hint"] >= 8
                    and not s.get("position_suspended") and not s.get("hit_lanes")
                    and not s.get("edge_attacks") and panel.get("name") == "左慈"
                    and panel.get("slot") == 2 and type(hp) is int and 352 < hp <= 704
                    and foe.get("role") == foe.get("form") == 44 and foe.get("hp") == hp)
        if a.get("role") in (9, 20):
            return (p.get("character_id") == (8 if a["role"] == 9 else 17)
                    and p.get("weapon_id_hint") == "0x0254"
                    and p.get("lives_with_current") and not s.get("edge_attacks")
                    and not s.get("hit_lanes") and not s.get("position_suspended")
                    and type(s.get("timer_hint")) is int and s["timer_hint"] >= 8
                    and set(s.get("players") or {}) == {1})
        if p.get("weapon_id_hint") == redblade.RED:
            return redblade.held(s, p, a) and redblade.safe(s, p)
        return a.get("role") in (5, 16) and p.get("weapon_id_hint") == "0x024D"

    def decide(self, f, s, c, m):
        p, a = (s.get("players") or {}).get(1) or {}, c.get(36, {})
        if ((s.get("chapter_signal"), s.get("phase_byte")) != (6, 2)
                or s.get("prompt") or s.get("transition") or f < self.cool
                or p.get("gauge_full") != 0 or p.get("form_hint")
                or not a.get("hp") or a.get("role") != a.get("form")
                or reactions.identified_players(s).get(1, (None, None))[1] != a.get("role")
                or count(p, items.WATER) < 1 or not items.capacity(p, items.WATER)
                or sum(r.get("id") == items.WATER for r in p["item_candidates"]) != 1
                or not any(r["id"] == items.WATER and type(r.get("slot")) is int
                           and 1 <= r["slot"] <= (p.get("inventory_slot_count") or 0)
                           for r in p["item_candidates"])):
            self.selection = None
            return
        if self.selection is None:
            # The crane can turn before a wheel selection completes. For
            # ordinary Kongming with Chi Feng only a ready HUD is actionable.
            if (a.get("role") == 5 and p.get("weapon_id_hint") == redblade.RED
                    and not items.item_ready(s, 1, items.WATER, count(p, items.WATER))):
                return
            if not self._holder(s, a, p, c):
                return
            boss = s.get("boss") or {}
            slot = window(s, c, m)
            if (slot is None or boss.get("name") != "左慈" or boss.get("slot") != slot-27
                    or not reactions.ready(p) or not p.get("panel_closed") or s.get("pause_combat")):
                return
            self.selection, self.slot, self.start = Select(), slot, f
            self.bottles = count(p, items.WATER)
            self.red = p.get("weapon_id_hint") == redblade.RED
        if getattr(self, "red", False) or p.get("weapon_id_hint") == redblade.RED:
            if (not getattr(self, "red", False) or not redblade.held(s, p, a)
                    or not redblade.safe(s, p) or not redblade.crane(s, c, self.slot)
                    or window(s, c, m) != self.slot):
                self.selection, self.cool = None, f+45
                return (C if p.get("open_panel") == "items" else 0), "赤峰剑补气窗口关闭"
        if f-self.start <= 85:
            action = self.selection.choose(f, s, p, items.WATER, expected=self.bottles)
            if action is True:
                self.selection, self.cool = None, f+80
                if (self._holder(s, a, p, c) and reactions.ready(p) and window(s, c, m) == self.slot
                        and items.item_ready(s, 1, items.WATER, self.bottles)):
                    return D, "左慈飞离身边，核对神龙古水后补气"
                return 0, "左慈回身，停止补气"
            if action is not None:
                return action, "左慈飞开，核对神龙古水"
        self.selection, self.cool = None, f+45
        return (C if p.get("open_panel") == "items" else 0), "停止选择神龙古水"


class ShoreSupply:
    """Spend one gold pearl on an approaching soldier, then prepare the recovered bottle."""

    PEARL = "0x022A"

    def __init__(self):
        self.last = self.selection = self.thrown = None
        self.prepared = self.tried = False

    @staticmethod
    def _line(s, c, m, p, slot=None):
        """Use relative feet on the moving raft. Recheck the same visible target before D."""
        b = m.get(36, {})
        left = reactions.face_left(s, p)
        ox, oy = b.get("world_x"), b.get("world_y")
        if left is None or type(ox) is not int or type(oy) is not int:
            return
        spear = p.get("character_id") == 17
        # At the right landing the lone soldier closes faster than on the raft.
        if spear and (not left or len(s.get("enemies") or ()) != 1):
            return
        target = None
        for enemy in s.get("enemies", ()):
            n = enemy.get("slot")
            if type(n) is not int or not 1 <= n <= 8:
                return
            i = 27+n
            a, body = c.get(i, {}), m.get(i, {})
            x, y = body.get("world_x"), body.get("world_y")
            if type(x) is not int or type(y) is not int or not a.get("hp"):
                return
            dx, dy = x-ox, abs(y-oy)
            if abs(dx) < 92 and dy < 32:
                return
            if (a.get("role") != (56 if spear else 55) or body.get("mode") != 2 or body.get("vertical_offset") != 0
                    or (dx < 0) != left):
                continue
            if slot is None and 246 <= abs(dx) <= (278 if spear else 300) and dy <= (14 if spear else 40):
                target = i
            elif slot == i and 116 <= abs(dx) <= 200 and dy <= 14:
                target = i
        return target

    def decide(self, f, s, c, m, blocked=False, *, expert=False):
        a, me = c.get(36, {}), m.get(36, {})
        p = (s.get("players") or {}).get(1) or {}
        frame_ok = self.last == f-1
        self.last = f
        if not frame_ok:
            self.selection = self.thrown = None
        lives, hp = p.get("lives_with_current"), a.get("hp")
        spear = (expert and p.get("character_id") == 17 and a.get("role") == a.get("form") == 20
                 and p.get("weapon_id_hint") == "0x0254" and not p.get("form_hint") and hp and lives
                 and set(s.get("players") or {}) == {1} and (s.get("camera") or {}).get("x") == 1600)
        if (self.prepared or s.get("chapter_signal") != 6 or s.get("phase_byte") != 4
                or (not spear and (p.get("character_id") != 5 or not redblade.held(s, p, a)))
                or s.get("transition") or s.get("prompt") or s.get("position_suspended")):
            self.selection = None
            return
        inv, timer = bag(p), s.get("timer_hint")
        preparing = self.thrown is not None
        code = items.WATER if preparing else self.PEARL
        own = self.selection and p.get("open_panel") == "items"

        def cancel():
            self.selection = None
            if own and not blocked:
                return C, "油江目标变化，收起物品盘"

        if (blocked or not inv or type(timer) is not int or not p.get("position_valid")
                or me.get("mode") != 2 or me.get("vertical_offset") != 0 or p.get("pose_hint")
                or s.get("edge_attacks") or s.get("hit_lanes") or s.get("boss") or s.get("second_boss")
                or (not own and s.get("pause_combat"))):
            return cancel()
        x = p.get("center_x")
        if preparing:
            # The old seal still occupies a slot. Only a new bottle and the
            # actual disappearance of the single pearl count as a swap.
            if (spear or self.thrown != lives or self.PEARL in inv or inv.get(items.WATER) != 1
                    or s.get("enemies") or not 7 <= timer <= 12 or type(x) is not int or not 130 <= x <= 345
                    or any(c.get(i, {}).get("hp") and c[i].get("role") in (55, 68) for i in range(28, 36))):
                return cancel()
        elif (s.get("section_signal") != (5 if spear else 3) or timer < 15 or len(inv) != 8 or inv.get(self.PEARL) != 1
              or items.WATER in inv or type(x) is not int or not 72 <= x <= 380
              or not any(d.get("item_id") == items.WATER and d.get("kind") == "inventory"
                         and type(d.get("center_x")) is int and 0 <= d["center_x"] < 448
                         and (not spear or d["center_x"] == 422)
                         and type(d.get("lane_y")) is int and 0 <= d["lane_y"] < 224
                         for d in s.get("drops", ()))):
            return cancel()
        if self.selection is None:
            if not reactions.ready(p) or not p.get("panel_closed") or self.tried:
                return
            slot = None if preparing else self._line(s, c, m, p)
            if not preparing and slot is None:
                return
            self.selection = Select(), f, lives, hp, slot, inv
            self.tried = True
        wheel, start, owner, health, target, before = self.selection
        if f-start > 48 or lives != owner or hp != health or inv != before:
            return cancel()
        key = wheel.choose(f, s, p, code)
        if key is True:
            self.selection = None
            if preparing:
                self.prepared = True
                return
            if (reactions.ready(p) and items.item_ready(s, 1, self.PEARL, 1)
                    and self._line(s, c, m, p, target) == target):
                self.thrown, self.tried = lives, False
                return D, "油江背包已满，向迎面敌兵投出最后一颗金珠，为神龙古水腾格"
            return
        if key is not None:
            return key, "上岸前预选神龙古水" if preparing else "核对迎面敌兵和最后一颗金珠"
        return cancel()


WEILINGXIAN = "0x021C"


class GateRecovery:
    """One safe herb between the Wu officer and the next room, not during a fight."""

    def __init__(self):
        self.last = self.identity = self.selection = self.started = None
        self.tried = False

    def decide(self, f, s, actors, motion, blocked=False):
        a, body = actors.get(36, {}), motion.get(36, {})
        p = (s.get("players") or {}).get(1) or {}
        hp, width, timer = a.get("hp"), p.get("hp_width"), s.get("timer_hint")
        role = a.get("role")
        identity = p.get("character_id"), role, p.get("lives_with_current"), hp
        if self.last != f-1 or self.identity != identity:
            self.selection = None
        self.last, self.identity = f, identity
        # Confirm that the exit is open before looking for the herb. A
        # room transition may look equally empty but swallow the wheel key.
        if (blocked or (s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal")) != (7, 0, 2)
                or set(s.get("players") or {}) != {1} or not identity[2]
                or role is None or role != a.get("form") or p.get("form_hint")
                or reactions.identified_players(s).get(1, (None, None))[1] != role
                or any(s.get(k) for k in ("transition", "prompt", "position_suspended", "boss",
                                         "second_boss", "enemies", "edge_attacks", "hit_lanes"))
                or any(actors.get(i, {}).get("hp") for i in range(28, 36))
                or type(hp) is not int or type(width) is not int or not 0 < hp <= width//3
                or width-hp < 30 or (bag(p) or {}).get(WEILINGXIAN) != 1
                or body.get("mode") != 2 or body.get("vertical_offset") != 0
                or (type(timer) is int and timer < 5)):
            close = self.selection is not None and p.get("open_panel") == "items"
            self.selection = None
            if close and not blocked and not s.get("transition") and not s.get("prompt"):
                return C, "出口环境变化，收起物品盘"
            return
        if self.selection is None:
            if (self.tried or not reactions.ready(p) or not p.get("panel_closed")
                    or s.get("pause_combat") or type(timer) is not int or timer < 8
                    or not any(x >= 368 and (w, h, pal, flip, shape) == (32, 28, 7, 0, 0x567F76)
                               for x, y, w, h, pal, flip, shape in s.get("sprites", ()))):
                return
            self.selection, self.started, self.tried = Select(), f, True
        key = self.selection.choose(f, s, p, WEILINGXIAN) if f-self.started <= 66 else None
        if key is True:
            self.selection = None
            if (type(timer) is int and timer >= 5 and reactions.ready(p)
                    and items.item_ready(s, 1, WEILINGXIAN, 1)):
                return D, "周泰退场后使用威灵仙恢复体力"
            return 0, "药草未核对，停止用药"
        if key is not None:
            return key, "周泰退场，找威灵仙"
        self.selection = None
        return C if p.get("open_panel") == "items" else 0, "停止选择威灵仙"


class HerbRecovery:
    """A single, interruptible use after a visible bear wave and before the rulers."""

    def __init__(self):
        self.last = self.owner = self.started = self.selection = None
        self.saw_bear = False
        self.last_bear = None

    def decide(self, f, s, actors, motion, blocked=False):
        # The caller excludes stale off-screen slots from earlier rooms.
        # Never discard a live foe merely because it has gone off-screen.
        p = (s.get("players") or {}).get(1) or {}
        a, me = actors.get(36, {}), motion.get(36, {})
        owner = p.get("character_id"), a.get("role"), p.get("lives_with_current")
        if self.last != f-1 or self.owner != owner:
            self.selection = None
            self.saw_bear = False
            self.last_bear = None
        self.last, self.owner = f, owner
        water = owner[:2] == (5, 5)
        item = items.WATER if water else WEILINGXIAN
        title = "神龙古水" if water else "威灵仙"
        if ((s.get("chapter_signal"), s.get("phase_byte")) != (6, 8)
                or set(s.get("players") or {}) != {1} or owner[:2] not in ((3, 3), (12, 14), (5, 5))
                or not owner[2] or a.get("form") != a.get("role") or p.get("form_hint")
                or s.get("transition") or s.get("prompt") or s.get("boss") or s.get("second_boss")):
            self.selection = None
            self.saw_bear = False
            self.last_bear = None
            return
        live = [i for i in range(28, 36) if actors.get(i, {}).get("hp")]
        if live:
            self.last_bear = ((live[0]-27, f) if len(live) == 1 and
                              actors[live[0]].get("role") == 67 else None)
        if any(actors[i].get("role") in (9, 22, 44) for i in live):
            self.saw_bear = False
        elif any(actors[i].get("role") == 67 and e.get("slot") == i-27
                 for i in live for e in s.get("enemies", ())):
            self.saw_bear = True
        hp, width, timer = a.get("hp"), p.get("hp_width"), s.get("timer_hint")
        # At the screen edge the defeated bear's last pose flickers back
        # for up to 110 frames. Other slots and new attacks still interrupt.
        fallen = actors.get(27+self.last_bear[0], {}) if self.last_bear else {}
        verified = (fallen.get("role") == fallen.get("form") == 67 and fallen.get("hp") == 0
                    and f-self.last_bear[1] <= 120)
        def flicker(cue):
            return verified and cue.get("slot") == self.last_bear[0] and cue.get("shape") == 0x531303

        edge = any(not flicker(cue) for cue in s.get("edge_attacks", ()))
        if water:
            bars = p.get("gauge_full")
            eligible = (verified and redblade.held(s, p, a) and type(bars) is int and bars in (0, 1)
                        and (self.selection is None or bars == getattr(self, "water_bars", None))
                        and p.get("position_valid") and not s.get("hit_lanes") and not p.get("pose_hint")
                        and all(flicker(e) for e in s.get("enemies", ())) and items.capacity(p, item))
        else:
            eligible = (type(hp) is int and type(width) is int and 0 < hp <= width//3 and width-hp >= 30
                        and p.get("weapon_id_hint") == "0x0246")
        if (blocked or live or edge or s.get("position_suspended") or not eligible
                or me.get("mode") != 2 or me.get("vertical_offset") != 0
                or type(timer) is not int or timer < 4 or (bag(p) or {}).get(item) != 1):
            if self.selection is not None:
                self.selection = None
                if not blocked and p.get("open_panel") == "items":
                    return C, f"停用{title}，收起物品盘"
            return
        if self.selection is None:
            if (not self.saw_bear or s.get("enemies") or not reactions.ready(p)
                    or s.get("pause_combat") or not p.get("panel_closed") or timer < 6):
                return
            self.saw_bear = False
            self.selection, self.started = Select(), f
            if water:
                self.water_bars = bars
        action = self.selection.choose(f, s, p, item) if f-self.started <= 85 else None
        if action is True:
            self.selection = None
            if reactions.ready(p) and items.item_ready(s, 1, item, 1):
                if water:
                    return D, "白熊退场，核对神龙古水后补气"
                return D, "白熊退场，核对威灵仙后恢复体力"
            return 0, f"{title}未确认，停止使用"
        if action is not None:
            return action, f"白熊退场，核对{title}"
        self.selection = None
        return (C if p.get("open_panel") == "items" else 0), f"停止选择{title}"
