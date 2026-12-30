"""Short attacks on separated rulers in the oil-river approach, China 204."""
if __package__:
    from .live_moves import motion_key
    from .pgm import A, B, LEFT, RIGHT, UP, DOWN
else:
    from live_moves import motion_key
    from pgm import A, B, LEFT, RIGHT, UP, DOWN


class CornerPress:
    """Stay with the nearer target. Each player recovers and chooses separately."""

    def __init__(self):
        self.start = None
        self.exhausted = False
        self.moves, self.cooldown = {}, {}
        self.keys = (0, 0)
        self.last_bar = None

    def _act(self, f, i, s, m, foes):
        me = m[35+i]
        if i in self.moves:
            at, cmd, side, slot = self.moves[i]
            key = motion_key(cmd, side, f-at)
            if key is not None and slot in foes and me["mode"] not in (8, 9, 10, 11, 12):
                if key & B:
                    player = s.get("players", {}).get(i) or {}
                    gauge = player.get("gauge_full")
                    if (type(gauge) is not int or not 1 <= gauge <= 5 or gauge == self.last_bar
                            or me["mode"] != 2 or me["vertical_offset"] or s.get("pause_combat")
                            or player.get("weapon_id_hint") != "0x0243" or not player.get("panel_closed")
                            or abs(m[slot]["world_x"] - me["world_x"]) > 114
                            or abs(m[slot]["world_y"] - me["world_y"]) > 30):
                        del self.moves[i]
                        return 0
                    self.last_bar = gauge
                return key
            del self.moves[i]
            self.cooldown[i] = f + 3
        if me["mode"] != 2 or me["vertical_offset"] or f < self.cooldown.get(i, 0):
            return 0

        def cost(slot):
            target = m[slot]
            down = target["mode"] == 8 and target["vertical_offset"] >= -10
            return (abs(target["world_x"] - me["world_x"])
                    + 2 * abs(target["world_y"] - me["world_y"]) + 85 * down)

        slot = min(foes, key=cost)
        dx = m[slot]["world_x"] - me["world_x"]
        dy = m[slot]["world_y"] - me["world_y"]
        side, lane = (RIGHT if dx >= 0 else LEFT), (UP if dy < 0 else DOWN)
        if self.exhausted and i == 1 and abs(dx) <= 95 and abs(dy) <= 21:
            self.cooldown[i] = f + 6
            return side | A
        if i == 1:
            cmd, reach, line = "236A", 164, 28
        elif self.exhausted:
            cmd, reach, line = "28A", 117, 25
        else:
            cmd, reach, line = "28B", 82, 25
        if abs(dx) > reach or abs(dy) > line:
            return (side if abs(dx) > 70 else 0) | (lane if abs(dy) > 10 else 0)
        p = s.get("players", {}).get(i) or {}
        gauge = p.get("gauge_full")
        if (cmd == "28B" and (type(gauge) is not int or not 1 <= gauge <= 5
                             or gauge == self.last_bar)):
            return 0
        self.moves[i] = f, cmd, side, slot
        return motion_key(cmd, side, 0)

    def poll(self, f, s, c, m, foes):
        if self.start is None:
            self.start = f
        p = s.get("players") or {}
        if len(foes) != 2 or any(c[slot]["hp"] <= 0 for slot in foes):
            return
        if s.get("position_suspended") or s.get("pause_combat"):
            self.keys = (0, 0)
            self.moves.clear()
            return "等待首领恢复行动", 0, 0
        if any(player.get("open_panel") for player in p.values()):
            return
        # Re-evaluate every short control beat, releasing for interruption immediately.
        if (f - self.start) % 3 == 0:
            gauge = (p.get(2) or {}).get("gauge_full")
            if (not self.exhausted and m[37]["mode"] == 2
                    and not m[37]["vertical_offset"] and gauge == 0):
                self.exhausted = True
                self.moves.clear()
                self.cooldown.clear()
            self.keys = tuple(self._act(f, i, s, m, foes) for i in (1, 2))
        label = ("曹操落地，普通孔明点打，血赵云接大鹏展翅" if self.exhausted
                 else "跟住双王落点，迎风掸尘配合子龙朱雀")
        return label, *(key if m[35+i]["mode"] not in (8, 9, 10, 11, 12) else 0
                        for i, key in enumerate(self.keys, 1))
