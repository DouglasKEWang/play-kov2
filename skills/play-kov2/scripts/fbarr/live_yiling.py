"""North Yiling, grounded Xu Chu. Keep the opening swing off both lanes."""
if __package__:
    from .kov2_state import item_ready
    from .item_terrain import RIPPLES, WINDOW
    from .live_throw import SMOKE, bag, positioned
    from .pgm import A, B, D, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
    from kov2_state import item_ready
    from item_terrain import RIPPLES, WINDOW
    from live_throw import SMOKE, bag, positioned
    from pgm import A, B, D, DOWN, LEFT, RIGHT, UP
    from reactions import face_left


class Hammer:
    smoke_count = None
    dry_after = 0

    def __init__(self):
        self.frame = self.entry = None
        self.commands = {}
        self.retry = {}

    def poll(self, f, s, combat, motion, keys, busy=False, reserved=()):
        head = combat.get(28, {})
        foe = motion.get(28, {})
        if ((s.get("chapter"), s.get("phase_byte")) != (5, 7)
                or head.get("role") != 31 or not head.get("hp")
                or not positioned(foe) or foe["mode"] == 1 or s.get("prompt") or s.get("transition")):
            self.frame = None
            return {}
        if self.frame != f-1:
            self.commands.clear()
            self.retry.clear()
            self.entry = f
        self.frame = f
        # A ripple may blink out before the next frame. Even this known
        # dry encounter must respect the same water cue as an ordinary throw.
        sprites = s.get("sprites") or ()
        if any(len(row) == 7 and row[-1] in RIPPLES for row in sprites):
            self.dry_after = f + WINDOW
        if self.smoke_count is not None:
            p = s.get("players", {}).get(1) or {}
            stock = bag(p)
            if (p.get("character_id") == 5 and stock is not None
                    and stock.get(SMOKE, 0) == self.smoke_count - 1):
                self.smoke_count = None
        if busy:
            self.commands.clear()
            return {}
        moves = {}
        for i, role, weapon in ((1, 5, "0x024C"), (2, 13, "0x0243")):
            p = s.get("players", {}).get(i) or {}
            unit = motion.get(35+i, {})
            actor = combat.get(35+i, {})
            hp = actor.get("hp")
            if (i in reserved or not positioned(unit) or actor.get("role") != role or not hp or p.get("form_hint")
                    or p.get("open_panel") or p.get("weapon_id_hint") not in (weapon, None)):
                self.commands.pop(i, None)
                continue
            if not p:
                continue
            if i in self.commands:
                start, before, seq, why = self.commands[i]
                if before == hp and f-start < len(seq):
                    moves[i] = seq[f-start], why
                    continue
                del self.commands[i]
            if (not p.get("panel_closed") or p.get("weapon_id_hint") != weapon
                    or not p.get("position_valid") or p.get("pose_hint")
                    or unit.get("mode") != 2 or unit.get("vertical_offset")):
                continue
            dx = foe["world_x"] - unit["world_x"]
            dy = foe["world_y"] - unit["world_y"]
            if (f-self.entry < 122 and head["hp"] >= 1030 and foe["mode"] in (2, 3, 6)
                    and dy < 74 and abs(dx) < 215):
                moves[i] = UP, "许褚落地，向上避开第一锤"
                continue

            if (f >= self.retry.get(i, 0) and foe["vertical_offset"] >= -18
                    and sprites and face_left(s, p) == (dx < 0)):
                if (i == 1 and 26 <= abs(dx) <= 175 and abs(dy) <= 20
                        and p.get("character_id") == 5 and actor.get("form") == 5
                        and not s.get("position_suspended") and f >= self.dry_after
                        and self.smoke_count is None and item_ready(s, 1, SMOKE, p.get("hud_item_count"))):
                    why = "向许褚投烟雾弹"
                    # D is a single pulse. A new HUD selection may appear
                    # immediately after the last smoke bomb leaves the bag.
                    self.smoke_count = p["hud_item_count"]
                    self.commands[1] = f, hp, (D,) + (0,)*6, why
                    self.retry[1] = f+143
                    moves[1] = D, why
                    continue
                if (head["hp"] > 127 and (p.get("gauge_full") or 0) > 0
                        and 18 <= abs(dx) <= (80 if i == 2 else 161)
                        and abs(dy) <= 14 and foe["mode"] in (2, 3, 8)):
                    side, back = (RIGHT, LEFT) if dx > 0 else (LEFT, RIGHT)
                    why = "孔明落雷术清兵" if i == 1 else "血赵云猛龙出闸追击许褚"
                    self.commands[i] = f, hp, (back,)*4 + (side | B,)*4 + (0,)*7, why
                    self.retry[i] = f+170
                    moves[i] = back, why
                    continue
            if foe["mode"] in (3, 6) and abs(dx) < 174:
                if abs(dy) < 38:
                    away = UP if dy >= 0 else DOWN
                    if unit["world_y"] >= 224:
                        away = UP
                    elif unit["world_y"] <= 115:
                        away = DOWN
                    moves[i] = away, "许褚起锤，贴近时纵移"
                elif abs(dy) < 71 and (keys[i-1] & (UP if dy < 0 else DOWN)
                                      or i == 2 and keys[1] == A and abs(dx) < 70):
                    moves[i] = 0, "许褚挥锤时保持错线"
        return moves
