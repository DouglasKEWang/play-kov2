"""Palace bears for the ice-fan pair and for a surviving ordinary Zhuge Liang."""
if __package__:
    from .live_fan_crane import last_fan
    from .live_moves import motion_key
    from .live_tomb_pair import _pair
    from .live_throw import positioned
    from .pgm import DOWN, LEFT, RIGHT, UP
else:
    from live_fan_crane import last_fan
    from live_moves import motion_key
    from live_tomb_pair import _pair
    from live_throw import positioned
    from pgm import DOWN, LEFT, RIGHT, UP


def _bears(s, combat, motion):
    if (not last_fan(s, combat, motion, 8) or s.get("boss") or s.get("second_boss")
            or s["players"][1].get("open_panel")):
        return
    bears = []
    me = motion[36]
    for k in range(28, 36):
        fighter = combat.get(k, {})
        if not fighter.get("hp"):
            continue
        role = fighter.get("role")
        body = motion.get(k, {})
        if not positioned(body) or role != fighter.get("form"):
            return
        if role == 44 and fighter["hp"] == 1 and body["mode"] == 1:
            continue
        if role != 67 or type(fighter["hp"]) is not int or not 0 < fighter["hp"] <= 140:
            return
        dx = body["world_x"] - me["world_x"]
        dy = body["world_y"] - me["world_y"]
        bears.append((abs(dx) + 2 * abs(dy) + (38 if body["mode"] == 8 else 0), dx, dy))
    if bears:
        return min(bears, key=lambda row: row[0])[1:]


class BearChase:
    """Finish the low bear, then turn to the one crossing behind the pair."""

    def __init__(self):
        self.last = self.turn = None
        self.attacks = {}

    def poll(self, f, s, c, m, keys):
        if (s.get("phase_byte") != 8 or s.get("section_signal") != 6 or s.get("boss")
                or s.get("second_boss") or s.get("pause_combat") or not _pair(s, c, m)
                or any(p.get("open_panel") for p in s["players"].values())
                or s["players"][1].get("weapon_id_hint") != "0x024D"
                or s["players"][2].get("weapon_id_hint") != "0x0243"):
            return
        if self.last != f - 1:
            self.turn = None
            self.attacks.clear()
        self.last = f
        bears = [i for i in range(28, 36) if c.get(i, {}).get("hp")
                 and c[i].get("role") == c[i].get("form") == 67 and positioned(m.get(i, {}))]
        if len(bears) != 1:
            self.attacks.clear()
            return
        slot = bears[0]
        target = m[slot]
        x, y = target["world_x"], target["world_y"]
        if self.turn is None:
            high = (y <= 205 and target["mode"] == 2 and not target["vertical_offset"]
                    and m[36]["world_x"] < m[37]["world_x"])
            if (not 0 < m[37]["world_x"] - x <= (130 if high else 100) or m[36]["world_x"] <= x
                    or abs(m[37]["world_y"] - y) > 25 or not high and target["mode"] != 8):
                return
            self.turn, self.high = f, high
        if f - self.turn >= 700:
            return
        pads = list(keys)
        for i in range(2):
            hero = m[36+i]
            move = self.attacks.get(i)
            if hero["mode"] in (8, 9, 10, 11, 12):
                self.attacks.pop(i, None)
                continue
            if not move or f - move[0] >= 14:
                dx = x - hero["world_x"]
                if (hero["mode"] != 2 or hero["vertical_offset"]
                        or abs(hero["world_y"] - y) > 30 or abs(dx) > 460):
                    continue
                move = self.attacks[i] = f, LEFT if dx < 0 else RIGHT, slot
            if slot == move[2]:
                code = "28A" if i and self.high else "236A"
                key = motion_key(code, move[1], f - move[0])
                if key is not None:
                    pads[i] = key
        if tuple(pads) != keys:
            spear = "大鹏展翅" if self.high else "梨花刺"
            return "回身用迎风掸尘和" + spear + "追击白熊", *pads


class FanBears:
    def __init__(self):
        self.last = self.swing = None
        self.ready = -1

    def poll(self, f, s, combat, motion, *, busy=False):
        target = None if busy else _bears(s, combat, motion)
        if not target:
            self.last = None
            return
        if self.last != f - 1:
            self.__init__()
        self.last = f
        me = motion[36]
        if me["mode"] in (8, 9, 10, 11, 12):
            self.swing = None
            return 0, "孔明受击，等恢复"
        if self.swing:
            start, side = self.swing
            key = motion_key("236A", side, f - start)
            if key is not None:
                return key, "迎风掸尘拦熊"
            self.swing = None
            self.ready = f + 2
        if f < self.ready or me["mode"] != 2 or me["vertical_offset"] or s.get("pause_combat"):
            return 0, "等孔明收招"
        dx, dy = target
        side = LEFT if dx < 0 else RIGHT
        if abs(dy) > 16:
            return (UP if dy < 0 else DOWN) | (side if abs(dx) > 171 else 0), "与白熊对线"
        if abs(dx) > 156:
            return side, "追到落单白熊的方向"
        self.swing = f, side
        return motion_key("236A", side, 0), "迎风掸尘拦熊"
