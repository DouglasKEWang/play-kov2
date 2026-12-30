"""Huarong. Use verified seals against Cao Cao, then cover his sword approach."""
if __package__:
    from .agent_game import VECTOR
    from .kov2_state import item_ready
    from .live_throw import bag, positioned
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
    from agent_game import VECTOR
    from kov2_state import item_ready
    from live_throw import bag, positioned
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from reactions import face_left


XU_CHU, XU_HUANG, ZHANG_HE = "0x0232", "0x0231", "0x0233"


class _Seal:
    """A single verified use. Disappearance of a panel is not proof of a debit."""

    def __init__(self, f, code, count, *, once=False):
        self.once = once
        self.start, self.code, self.count = f, code, count
        self.retry = self.tries = 0
        self.sent = None
        self.done = False

    def poll(self, f, s, i, p, me):
        stock = bag(p)
        if self.sent is not None:
            if (stock is not None and stock.get(self.code, 0) < self.count
                    or f-self.sent >= 36):
                self.done = True
            if not self.once and f-self.sent <= 3 and item_ready(s, i, self.code, self.count):
                return D
            return 0
        if f < self.retry:
            return 0
        opened = p.get("open_panel") == "items"
        if self.tries >= 3 or f-self.start >= 125 or not stock or stock.get(self.code) != self.count:
            self.done = True
            return C if opened else 0
        if item_ready(s, i, self.code, self.count) and me["mode"] == 2:
            self.sent = f
            return D
        if opened:
            row = next((r for r in p.get("panel_slots", ()) if r.get("id") == self.code
                        and r.get("count") == self.count), None)
            if not row:
                # Simultaneous wheels can obscure one set of arrows. Close it,
                # then check the selected slot and count afresh before D.
                if self.once and p.get("hud_item_id") == self.code and f-self.start < 65:
                    self.retry = f+11
                    return C
                self.done = True
                return C
            if row.get("selected"):
                self.retry = f+11
                return C
            self.retry = f+9
            return VECTOR.get(str(row.get("direction")), 0)
        if (p.get("hud_item_id") != self.code and p.get("panel_closed")
                and not s.get("pause_combat") and me["mode"] == 2):
            self.tries += 1
            self.retry = f+14
            return C
        return 0


class CaoCover:
    def __init__(self):
        self.frame = self.order = None
        self.wheel = {}
        self.ready = {}
        self.acts = {}
        self.strikes = {}

    def _start(self, s, combat):
        p = s.get("players", {})
        one, two = p.get(1) or {}, p.get(2) or {}
        if (one.get("character_id") != 5 or two.get("character_id") != 11
                or two.get("weapon_id_hint") != "0x0243"
                or combat.get(36, {}).get("role") != 5 or combat.get(37, {}).get("role") != 13):
            return
        first = bag(one) or {}
        if (one.get("weapon_id_hint") == "0x024C" and item_ready(s, 1, XU_CHU)
                and item_ready(s, 2, XU_HUANG) and first.get(ZHANG_HE)):
            return {1: [XU_CHU, ZHANG_HE], 2: [XU_HUANG]}
        if (one.get("weapon_id_hint") == "0x0261" and first.get(ZHANG_HE, 0) >= 2
                and first.get("0x022E") and not one.get("form_hint")):
            return {1: [ZHANG_HE, ZHANG_HE], 2: [XU_HUANG]}

    def poll(self, f, s, combat, motion, busy=False, reserved=()):
        target = combat.get(29, {})
        foe = motion.get(29, {})
        if ((s.get("chapter"), s.get("phase_byte")) != (5, 4)
                or target.get("role") != 22 or not target.get("hp") or not positioned(foe)):
            self.frame = None
            return {}
        # Cancel commands across a gap. Brief overlays do not replenish seals.
        if self.frame is None or f <= self.frame or f-self.frame > 64:
            self.__init__()
        elif f > self.frame+1:
            self.acts.clear()
            self.wheel.clear()
        self.frame = f
        if s.get("prompt") or s.get("transition") or busy:
            self.acts.clear()
            return {}
        if self.order is None:
            bar = s.get("second_boss") or {}
            if bar.get("name") != "曹操" or bar.get("slot") != 2 or s.get("boss"):
                return {}
            self.order = self._start(s, combat)
            if not self.order:
                return {}
        commands = {}
        for seat in (1, 2):
            if seat in reserved:
                self.acts.pop(seat, None)
                continue
            p = s.get("players", {}).get(seat)
            actor, me = combat.get(35+seat, {}), motion.get(35+seat, {})
            if p and actor.get("hp") and positioned(me):
                step = self._seat(f, s, seat, p, actor, me, foe)
                if step is not None:
                    commands[seat] = step
        return commands

    def _seat(self, f, s, i, p, actor, me, foe):
        form = p.get("form_hint")
        if i in self.acts:
            when, hp, keys, label = self.acts[i]
            if hp == actor["hp"] and f-when < len(keys) and not p.get("open_panel"):
                return keys[f-when], label
            del self.acts[i]
        if (i not in self.wheel and self.order[i] and not form and actor["role"] in (5, 13)
                and (p.get("open_panel") == "items"
                     or p.get("panel_closed") and me["mode"] == 2 and not p.get("pose_hint")
                     and not me["vertical_offset"] and f >= self.ready.get(i, 0))):
            stock = bag(p)
            if stock and stock.get(self.order[i][0]):
                code = self.order[i].pop(0)
                self.wheel[i] = _Seal(f, code, stock[code])
        if i in self.wheel:
            use = self.wheel[i]
            key = use.poll(f, s, i, p, me)
            if use.done:
                del self.wheel[i]
                self.ready[i] = f+132
            return key, "华容道核对武将令"
        if not p.get("position_valid") or not p.get("panel_closed") or me["mode"] != 2 or me["vertical_offset"]:
            return
        dx, dy = foe["world_x"]-me["world_x"], foe["world_y"]-me["world_y"]
        if (foe["mode"] in (3, 6) and abs(dx) < 166 and abs(dy) <= 22
                and (not form or abs(dx) > 85 or foe["vertical_offset"] < -50)):
            away = UP if dy >= 0 else DOWN
            if me["world_y"] < 110:
                away = DOWN
            elif me["world_y"] > 225:
                away = UP
            self.acts[i] = f, actor["hp"], (away,)*16, "错开曹操刀线"
            return away, "错开曹操刀线"
        if (form, actor["role"]) not in (("许褚", 31), ("徐晃", 39), ("张郃", 32)):
            return
        face = LEFT if dx < 0 else RIGHT
        if abs(dy) > 14:
            return (UP if dy < 0 else DOWN) | (face if abs(dx) > 94 else 0), form + "对线"
        if abs(dx) > 114 or face_left(s, p) != (dx < 0):
            return face, form + "追击曹操"
        count = self.strikes.get(i, 0)
        self.strikes[i] = count+1
        if form == "许褚" and count % 2 == 0:
            seq, label = (DOWN,)*4 + (UP | B,)*4, "许褚泰山压顶"
        elif form == "徐晃" and count % 3 != 2:
            seq, label = (DOWN,)*4 + (UP | A,)*4, "徐晃劈柴"
        else:
            turn = form == "张郃" and count % 3 != 1
            labels = {"许褚": "六丁开山", "徐晃": "砍树", "张郃": "乾坤火轮" if turn else "鹰扬猛袭"}
            seq = (DOWN,)*4 + (DOWN | face,)*4 + (face | (B if turn else A),)*4
            label = form + labels[form]
        self.acts[i] = f, actor["hp"], seq + (0,)*9, label
        return seq[0], label
