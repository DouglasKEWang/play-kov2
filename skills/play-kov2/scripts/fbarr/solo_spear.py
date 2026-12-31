"""China 204 solo. At Changban Bridge, trade the tiger-token route for the spear."""

if __package__:
    from . import live_items as items, reactions
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .live_weapon_policy import spare_room
    from .solo_equip import Exchange, _clear
    from .pgm import LEFT, RIGHT, UP
else:
    import live_items as items
    import reactions
    from live_moves import motion_key
    from live_throw import bag, positioned
    from live_weapon_policy import spare_room
    from solo_equip import Exchange, _clear
    from pgm import LEFT, RIGHT, UP


OLD, NEW = "0x0240", "0x0241"


def enabled(hero, mode):
    # HUD 10 / combat 12 is 莽张飞. Ordinary N keeps the 虎符 route.
    return type(hero) is int and ((mode == "R" and hero in (1, 10))
                                 or (mode == "N" and hero == 10))


def _eligible(s, combat, p, mode):
    hero = p.get("character_id")
    if (s.get("chapter") != 3 or not enabled(hero, mode)
            or set(s.get("players") or {}) != {1} or p.get("form_hint")
            or not p.get("lives_with_current")):
        return False
    actor = combat.get(36, {})
    return (actor.get("hp") and actor.get("form") == actor.get("role")
            == reactions.PLAYER_ROLES[hero])


def _room(p):
    return spare_room(bag(p)) and p.get("weapon_id_hint") in (None, OLD)


def reserve(s, combat, p, mode):
    """Protect one bar while approaching Meng Huo. No token-route changes."""
    if (not p or p.get("gauge_full") != 1 or s.get("phase_byte") != 1
            or type(s.get("section_signal")) is not int
            or not _eligible(s, combat, p, mode) or not _room(p)):
        return False
    if s["section_signal"] < 4:
        return True
    # A slow escort can leave Zhang He alone in section four for a while.
    # Don't spend the last bar on him before Meng Huo's entrance dialogue.
    if s["section_signal"] > 4 or any(combat.get(slot, {}).get("role") == 41
                                     for slot in range(28, 36)):
        return bool(_pair(combat))
    return any(combat.get(slot, {}).get("role") == 32
               and (combat[slot].get("hp") or 0) > 1 for slot in range(28, 36))


def _pair(combat):
    hp = {}
    for slot in range(28, 36):
        actor = combat.get(slot) or {}
        role, life = actor.get("role"), actor.get("hp")
        if role in (32, 41) and type(life) is int and life > 1:
            if role in hp:
                return
            hp[role] = life
    if len(hp) == 2:
        return hp[41]


class Spear:
    """Use the two live opponents, the bridge edge, and finally the real drop."""
    wait_ship = False

    def __init__(self):
        self.exchange = Exchange()
        self.started = self.cast = self.pause = self.drop = self.previous = None
        self.safe = None
        self.bars = None
        self.done = False

    def spare(self, f, s, combat, motion):
        """Keep one attempt if the ship introduction ignores the first C."""
        if s.get("phase_byte") == 0 and s.get("section_signal") != 0:
            self.safe = None
            return
        p = s["players"][1]
        x = (s.get("camera") or {}).get("x")
        if self.wait_ship:
            if s.get("phase_byte") == 0 and x == 0 and not s.get("enemies"):
                self.safe = None
                return
            self.wait_ship = False
        if self.exchange.stage is None:
            if (s.get("pause_combat") or not reactions.ready(p) or p.get("weapon_id_hint") != OLD
                    or (bag(p) or {}).get(NEW) != 1 or not _clear(s, combat, motion, 1)):
                self.safe = None
                return
            # A flashing hostile can disappear from the visible list for
            # two frames. Require a continuous opening before entering C.
            since = self.safe[0] if self.safe and self.safe[1] == f-1 else f
            self.safe = since, f
            if f-since < 6:
                return
        opening = self.exchange.stage == "open"
        action = self.exchange.decide(f, s, combat, motion)
        # Section zero can start while C is still ignored in the ship intro.
        # If the first attempt never showed the wheel, save the remaining
        # attempt for the first real battle or camera movement.
        if (opening and self.exchange.stage is None and self.exchange.attempts == 1
                and p.get("character_id") == 10 and p.get("panel_closed")
                and not p.get("open_panel") and not s.get("enemies")
                and s.get("phase_byte") == 0 and x == 0):
            self.wait_ship = True
        return action

    def decide(self, f, s, combat, motion, mode, guarded=False):
        p = (s.get("players") or {}).get(1) or {}
        me = motion.get(36, {})
        if (s.get("phase_byte") != 1 or not _eligible(s, combat, p, mode)
                or not positioned(me) or s.get("transition") or s.get("prompt")):
            return
        inv = bag(p)
        interrupted = self.previous != f - 1 or guarded or s.get("position_suspended")
        if interrupted:
            self.pause = None
            if self.cast is not None and f - self.cast < 8 and p.get("gauge_full") == self.bars:
                self.cast = None
        self.previous = f
        if guarded or s.get("position_suspended"):
            self.pause = None
            return
        if self.exchange.stage or (inv and inv.get(NEW) == 1):
            # D requires both the original item's appearance and a confirmed
            # new spare. Exchange waits for a safe room before operating.
            self.done = True
            return self.exchange.decide(f, s, combat, motion)
        if self.done or p.get("open_panel") or s.get("pause_combat") or not _room(p):
            return
        obj = next((d for d in s.get("drops", ())
                    if d.get("kind") == "weapon" and d.get("item_id") == NEW
                    and type(d.get("center_x")) is int and type(d.get("lane_y")) is int), None)
        if obj:
            if self.drop is None:
                self.drop = f
            # Knockback from Zhang He can take over 150 frames to resolve.
            # Recheck the actual ground item after standing back up.
            if f - self.drop >= 650:
                self.done = True
                return
            if not p.get("position_valid") or me["mode"] != 2 or me["vertical_offset"]:
                return
            return items.pickup(p, obj, f), "向丈八蛇矛落点移动，核对拾取"
        if self.cast is not None:
            age = f - self.cast
            if age < 8 and me["mode"] == 2 and not me["vertical_offset"]:
                return motion_key("28B", RIGHT, age), "长坂桥左上施放火牛撼地"
            if age >= 16 and p.get("gauge_full") == self.bars:
                # An interrupted startup with no meter spent is not a shout.
                # Re-assess both opponents and the corner before trying again.
                self.cast = self.pause = None
                return
            if age <= 400:
                return 0, "等待桥头喊话和丈八蛇矛落地"
            self.done = True
            return
        hp = _pair(combat)
        if (not hp or hp >= 176 or type(s.get("section_signal")) is not int
                or s["section_signal"] < 3
                or p.get("gauge_full") not in range(1, 6)):
            self.pause = None
            return
        if self.started is None:
            self.started = f
        if f - self.started > 800:
            self.done = True
            return
        if me["mode"] != 2 or me["vertical_offset"] or not reactions.ready(p):
            self.pause = None
            return
        x, y = me["world_x"], me["world_y"]
        if x > 1060 or y > 130:
            self.pause = None
            return (LEFT if x > 1060 else 0) | (UP if y > 130 else 0), "靠近长坂桥左上"
        if x < 1050 or y < 124 or (s.get("camera") or {}).get("x") != 1024:
            return
        if self.pause is None:
            self.pause = f
        if f - self.pause < 6:
            return 0, "确认桥头脚点，松开方向"
        self.cast, self.bars = f, p["gauge_full"]
        return motion_key("28B", RIGHT, 0), "长坂桥左上施放火牛撼地"
