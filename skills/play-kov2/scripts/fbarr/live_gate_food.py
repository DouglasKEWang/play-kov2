"""Let Kongming return for a confirmed heal after Zhou Tai. Keep the spear's input."""
if __package__:
    from .live_throw import positioned
    from .pgm import D
else:
    from live_throw import positioned
    from pgm import D


class GateFood:
    def __init__(self):
        self.started = None

    def retire(self, f, s, combat, motion, keys):
        if (keys[0] or (self.started is not None and not 0 <= f - self.started < 4)
                or (s.get("chapter"), s.get("chapter_signal"), s.get("phase_byte"),
                    s.get("section_signal")) != (5, 7, 0, 1)
                or s.get("boss") or s.get("second_boss") or s.get("enemies") != []
                or s.get("prompt") or s.get("transition") or s.get("position_suspended")
                or s.get("pause_combat") or s.get("exit_hint")
                or set(s.get("players") or {}) != {1, 2}):
            return
        dead, first, second = (combat.get(k) or {} for k in (28, 36, 37))
        if ((dead.get("role"), dead.get("form"), dead.get("hp")) != (36, 36, 0)
                or (first.get("role"), first.get("form")) != (29, 5)
                or (second.get("role"), second.get("form")) != (13, 13)
                or any(combat.get(k, {}).get("hp") for k in (38, 39))):
            return
        # No directional input or item selection. D only dismisses a verified
        # Xiahou Dun, while he is standing and both independent HP sources agree.
        for i, body, char, form in ((1, first, 5, "夏侯惇"), (2, second, 11, None)):
            p = s["players"][i] or {}
            m = motion.get(35 + i) or {}
            if (p.get("character_id") != char or p.get("form_hint") != form or p.get("pose_hint")
                    or not p.get("panel_closed") or p.get("open_panel") or not p.get("position_valid")
                    or not positioned(m) or m["mode"] != 2 or m["vertical_offset"]
                    or type(body.get("hp")) is not int or body["hp"] <= 0 or body["hp"] != p.get("hp_pixels")):
                return
        for obj in s.get("drops") or ():
            amount = obj.get("observed_heal_pixels")
            if (obj.get("kind") == "food" and type(amount) is int and amount > 0
                    and type(obj.get("center_x")) is int and 0 <= obj["center_x"] < 448
                    and type(obj.get("lane_y")) is int and 0 <= obj["lane_y"] < 224
                    and first["hp"] < amount <= second["hp"] - first["hp"]):
                if self.started is None:
                    self.started = f
                return D, keys[1]
