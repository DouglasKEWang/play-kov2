"""Exchange Blood Zhao Yun's spear and true halberd without dropping either."""
if __package__:
    from .agent_game import VECTOR
    from .kov2_state import item_ready
    from .live_throw import bag, standing
    from .live_weapon_policy import is_weapon
    from .pgm import C, D
else:
    from agent_game import VECTOR
    from kov2_state import item_ready
    from live_throw import bag, standing
    from live_weapon_policy import is_weapon
    from pgm import C, D


SPEAR, HALBERD = "0x0243", "0x025C"
_OTHER = {SPEAR: HALBERD, HALBERD: SPEAR}
_NAME = {SPEAR: "红缨梨花枪", HALBERD: "真方天画戟"}


def _slot(p, code):
    return next((x.get("slot") for x in p.get("item_candidates", ())
                 if x.get("id") == code and x.get("count") == 1), None)


class Swap:
    """Call once per frame, including when unsafe. None gives back the pad.

    Only start on the ground. C, release 13, direction 11, release 4, C,
    release 13, recheck the closed wheel, D once. Already selected weapons
    skip the wheel. Allow 32 frames for recovery and 100 for the whole swap.
    A lost target cancels the selection, never repeats D or discards a spare.
    """
    def __init__(self):
        self.active = False
        self.confirmed = self.failed = self.target = None
        self.label = ""
        self.retry = 0
        self.last = None

    def holding(self, p, code):
        """The halberd tip may be hidden. Trust only a witnessed exchange."""
        stock = bag(p)
        if (code not in _OTHER or p.get("character_id") != 11 or p.get("form_hint")
                or not stock or stock.get(_OTHER[code]) != 1
                or {k for k in stock if is_weapon(k)} != {_OTHER[code]}):
            return False
        hand = p.get("weapon_id_hint")
        return (hand == code or hand is None and code == HALBERD and self.confirmed == HALBERD)

    def _finish(self, f, reason):
        self.active = False
        self.failed = reason
        self.retry = f + (90 if reason else 0)
        self.label = reason or "血赵云已换上" + _NAME[self.target]

    def _cancel(self, f, p, reason):
        self.failed = self.label = reason
        if p.get("open_panel") == "items" and self.close is None:
            self.close = f
            return C
        if p.get("panel_closed") and not p.get("open_panel") or (
                self.close is not None and f - self.close >= 16):
            self._finish(f, reason)
        return 0

    def poll(self, f, s, combat, motion, target, *, safe=True):
        p = (s.get("players") or {}).get(2, {})
        actor, me = combat.get(37, {}), motion.get(37, {})
        zone = s.get("chapter"), s.get("phase_byte")
        if self.last is not None and f < self.last:
            self.__init__()
        gap = self.active and f != self.last + 1
        self.last = f
        if (zone[0] not in (3, 4, 5, 6) or actor.get("role") != 13 or actor.get("form") != 13
                or not actor.get("hp") or p.get("character_id") != 11 or p.get("form_hint")
                or not p.get("lives_with_current") or s.get("transition") or s.get("prompt")):
            if self.active:
                self._finish(f, "切场或角色变化，停止换装")
            return
        if not self.active:
            if (not safe or f < self.retry or target not in _OTHER or not standing(p, me)
                    or not p.get("panel_closed") or s.get("pause_combat") is not False
                    or s.get("position_suspended") or not self.holding(p, _OTHER[target])):
                return
            self.target, self.slot = target, _slot(p, target)
            self.start, self.zone, self.before = f, zone, bag(p)
            self.close = self.sent = self.failed = None
            self.active = True
            self.label = "血赵云选中" + _NAME[target]
            self.direct = item_ready(s, 2, target, 1)
            if not self.direct:
                return C

        age = f - self.start
        if age >= 100 or self.zone != zone:
            self._finish(f, "换装超时或场景变化，重新看手持")
            return 0
        if self.sent is not None:
            source = _OTHER[self.target]
            expected = {source if k == self.target else k: n for k, n in self.before.items()}
            hand = p.get("weapon_id_hint")
            if f - self.sent >= 18 and bag(p) == self.before and standing(p, me):
                self._finish(f, "换装按键未生效，继续用原武器")
                return
            if (bag(p) == expected and _slot(p, source) == self.slot
                    and (hand == self.target or self.target == HALBERD and hand is None)):
                self.confirmed = self.target
                if f - self.sent >= 32 and standing(p, me) and p.get("panel_closed"):
                    self._finish(f, None)
                    return
            return 0
        if (self.failed or not safe or target != self.target or gap or s.get("position_suspended")
                or bag(p) != self.before or _slot(p, target) != self.slot):
            return self._cancel(f, p, self.failed or "换装条件变化，取消并收盘")
        if not self.direct and age < 43:
            if 14 <= age < 25:
                row = next((x for x in p.get("panel_slots", ()) if x.get("slot") == self.slot
                            and x.get("id") == target and x.get("count") == 1), {})
                key = VECTOR.get(str(row.get("direction")))
                if p.get("open_panel") != "items" or not key:
                    return self._cancel(f, p, "未确认备用武器，收盘")
                return key
            if age == 29:
                if p.get("open_panel") != "items" or p.get("selected_slot") != self.slot:
                    return self._cancel(f, p, "选中格不符，收盘")
                self.close = f
                return C
            return 0
        if (not item_ready(s, 2, target, 1) or not self.holding(p, _OTHER[target])
                or not standing(p, me)):
            return self._cancel(f, p, "未确认闭盘、手持和站稳，取消换装")
        self.sent = f
        self.label = "血赵云尝试换上" + _NAME[target] + "，核对备用格"
        return D
