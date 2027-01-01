"""Select an inventory stack. The caller still has to authorize the action."""
if __package__:
    from .agent_game import VECTOR
    from .kov2_state import item_ready
    from .live_throw import bag, standing
    from .pgm import C
else:
    from agent_game import VECTOR
    from kov2_state import item_ready
    from live_throw import bag, standing
    from pgm import C


class Select:
    """Non-blocking C, direction, C with a fresh check before handing off."""

    def __init__(self, seat, code, count):
        self.seat, self.code, self.count = seat, code, count
        self.start = self.slot = self.last = self.close = None
        self.failed = self.ready = False

    def cancel(self, f, p):
        self.failed = True
        if self.close is None and p.get("open_panel") == "items":
            self.close = f
            return C

    def poll(self, f, s, m):
        p = (s.get("players") or {}).get(self.seat, {})
        me = m.get(35 + self.seat, {})
        stock = bag(p)
        if (self.failed or not stock or stock.get(self.code) != self.count
                or s.get("prompt") or s.get("transition") or s.get("position_suspended")
                or self.last is not None and f != self.last + 1):
            return self.cancel(f, p)
        self.last = f
        if self.start is None:
            if not standing(p, me) or s.get("pause_combat") or not p.get("panel_closed"):
                return self.cancel(f, p)
            if item_ready(s, self.seat, self.code, self.count):
                self.ready = True
                return
            self.slot = next((q["slot"] for q in p["item_candidates"] if q["id"] == self.code), None)
            if self.slot is None:
                return self.cancel(f, p)
            self.start = f
            return C
        age = f - self.start
        if 13 <= age < 20:
            row = next((q for q in p.get("panel_slots", ()) if q.get("slot") == self.slot
                        and q.get("id") == self.code and q.get("count") == self.count), {})
            key = VECTOR.get(str(row.get("direction")))
            if p.get("open_panel") != "items" or not key:
                return self.cancel(f, p)
            return key
        if age == 22:
            if p.get("open_panel") != "items" or p.get("selected_slot") != self.slot:
                return self.cancel(f, p)
            self.close = f
            return C
        if age >= 32:
            if not standing(p, me) or not item_ready(s, self.seat, self.code, self.count):
                return self.cancel(f, p)
            self.ready = True
            return
        return 0
