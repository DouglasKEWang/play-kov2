"""Sun Quan after the lower-lane Cao Cao pressure. China 204, Wu oil route."""
if __package__:
    from .kov2_state import item_ready
    from .live_huarong import _Seal
    from .live_items import FIRE
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
    from kov2_state import item_ready
    from live_huarong import _Seal
    from live_items import FIRE
    from live_moves import motion_key
    from live_throw import bag, positioned
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from reactions import face_left


def _free(body):
    return body["mode"] == 2 and not body["vertical_offset"]


class SunCounter:
    """Called after a verified dual-player corner kill. No charge needed."""

    def __init__(self):
        self.last = self.enter = self.slot = self.throw = self.chase = None
        self.spent = self.pending = None
        self.stage = "turn"
        self.moves, self.ready = {}, {}
        self.escape = self.cool = 0
        self.keys = (0, 0)
        self.done = False

    def _change(self, stage):
        self.moves.clear()
        self.ready.clear()
        self.stage = stage

    def poll(self, f, s, c, m, foes):
        if self.done:
            return
        if (len(foes) != 1 or self.last is not None and self.last != f - 1
                or s.get("chapter_signal") != 6 or s.get("phase_byte") != 8
                or s.get("section_signal") not in (6, 7, 8, 9) or s.get("prompt")
                or s.get("transition") or any(c.get(k, {}).get("hp") for k in (38, 39))):
            self.done = True
            return
        slot = foes[0]
        enemy, actor = m.get(slot, {}), c.get(slot, {})
        if (not actor.get("hp") or actor.get("role") != 9 or actor.get("form") != 9
                or not positioned(enemy) or self.slot not in (None, slot)):
            self.done = True
            return
        players = s.get("players") or {}
        for seat, role, gear in ((1, 5, "0x024C"), (2, 13, "0x0243")):
            p, body = players.get(seat) or {}, c.get(35 + seat, {})
            if (not body.get("hp") or body.get("role") != role or body.get("form") != role
                    or not positioned(m.get(35 + seat, {})) or p.get("open_panel")
                    or p.get("weapon_id_hint") not in (None, gear) or p.get("form_hint")):
                self.done = True
                return
        self.last = f
        fan, spear = m[36], m[37]
        one = players.get(1) or {}
        if self.enter is None:
            if not all(90 <= me["world_x"] - enemy["world_x"] <= 350
                       and abs(me["world_y"] - enemy["world_y"]) <= 34 for me in (fan, spear)):
                self.done = True
                return
            self.enter, self.slot = f, slot
        if f - self.enter > (4800 if self.chase is not None else 330):
            self.done = True
            return
        if self.chase is None:
            # The fire bomb is already selected. Do not change the wheel in hit stop.
            if self.spent is None:
                if not (_free(fan) or _free(spear) or self.throw):
                    return "曹操退场，等双人收招", 0, 0
                second = self._act(f, 2, s, spear, enemy)
                if self.throw is None:
                    if not (_free(fan) and one.get("panel_closed")):
                        return "普通孔明等收招，血赵云追击", 0, second
                    if enemy["world_x"] >= fan["world_x"]:
                        self.done = True
                        return
                    if face_left(s, one) is False:
                        return "普通孔明回身对准孙权", LEFT, second
                    count = (bag(one) or {}).get(FIRE)
                    if not count or one.get("hud_item_id") != FIRE:
                        self.done = True
                        return
                    self.throw = _Seal(f, FIRE, count, once=True)
                if self.throw.sent is None:
                    if s.get("pause_combat") or s.get("position_suspended"):
                        return "等孙权恢复行动，再核对朝向和火焰弹", 0, second
                    if (not _free(fan) or face_left(s, one) is not True
                            or not 0 < fan["world_x"] - enemy["world_x"] <= 350
                            or abs(fan["world_y"] - enemy["world_y"]) > 34
                            or not -35 <= enemy["vertical_offset"] <= 0
                            or one.get("weapon_id_hint") != "0x024C" or not one.get("panel_closed")
                            or not item_ready(s, 1, FIRE, self.throw.count)):
                        self.done = True
                        return
                key = self.throw.poll(f, s, 1, one, fan)
                if self.throw.done:
                    stock = bag(one)
                    if self.throw.sent is None or stock is None or stock.get(FIRE, 0) >= self.throw.count:
                        self.done = True
                        return
                    self.spent = f
                return "核对普通孔明火焰弹，血赵云大鹏展翅", key, second
            if enemy["mode"] != 8 or not _free(fan):
                return "等火焰弹打中，血赵云继续压制", 0, self._act(f, 2, s, spear, enemy)
            self.chase = f
            self.origin = enemy["world_x"], enemy["world_y"]
            self._change("chase")
        if (f - self.chase) % 3 == 0:
            x, y, state, z = (enemy[key] for key in ("world_x", "world_y", "mode", "vertical_offset"))
            if (self.stage == "chase" and self.origin[0] - x >= 448 and state == 8
                    and not z and fan["mode"] == 3):
                self._change("fire")
            elif self.stage == "fire" and state == 1 and abs(x - fan["world_x"]) > 200:
                self._change("guard")
            elif (self.stage == "guard" and state == 8 and not z and fan["mode"] == 3
                    and _free(spear) and spear["world_x"] + 24 < fan["world_x"] < x
                    and y < self.origin[1] - 12):
                self._change("corner")
            elif (self.stage == "corner" and c[36]["hp"] <= 8 and state == 8 and -40 <= z < 0
                    and all(b["mode"] == 3 and b["world_x"] - x > 55 for b in (fan, spear))):
                self._change("follow")
            elif self.stage == "follow" and actor["hp"] <= 32 and state == 8:
                self._change("finish")
            keys = tuple(self._act(f, i, s, m[35+i], enemy) for i in (1, 2))
            keys = tuple(A if k == (A | B) and c[35+i]["hp"] <= 8 else k
                         for i, k in enumerate(keys, 1))
            self.keys = tuple(k & ~D for k in keys)
        else:
            keys = self.keys
        label = {"chase": "追击孙权，迎风掸尘配合大鹏展翅",
                 "fire": "普通孔明补火焰弹，血赵云拦住回击",
                 "guard": "回身挡孙权再追落点",
                 "corner": "普通孔明遇近招脱困，血赵云梨花刺",
                 "follow": "击飞后转向，血赵云格挡后用大鹏展翅",
                 "finish": "普通孔明近身点打，血赵云防反"}[self.stage]
        return label, *(0 if m[35+i]["mode"] in (8, 9, 10, 11, 12) else k
                        for i, k in enumerate(keys, 1))

    def _act(self, f, seat, s, me, enemy):
        if seat in self.moves:
            at, command, side = self.moves[seat]
            key = motion_key(command, side, f - at)
            if key is not None and me["mode"] not in (8, 9, 10, 11, 12):
                return key
            del self.moves[seat]
            self.ready[seat] = f + 3
        if not _free(me) or f < self.ready.get(seat, 0):
            return 0
        dx = enemy["world_x"] - me["world_x"]
        dy = enemy["world_y"] - me["world_y"]
        side = LEFT if dx < 0 else RIGHT
        lane = UP if dy < 0 else DOWN
        x, y = abs(dx), abs(dy)
        if seat == 1 and self.stage == "fire" and f >= self.cool:
            p = (s.get("players") or {}).get(1) or {}
            n = (bag(p) or {}).get(FIRE, 0)
            if (not s.get("position_suspended") and p.get("weapon_id_hint") == "0x024C"
                    and n and n < self.throw.count and (self.pending is None or n < self.pending)
                    and -35 <= enemy["vertical_offset"] <= 0 and x <= 365 and y < 35
                    and item_ready(s, 1, FIRE, n)):
                if face_left(s, p) is not (dx < 0):
                    return side
                self.cool, self.pending = f + 44, n
                return D
        if enemy["mode"] == 3:
            if seat == 1 and self.stage == "corner" and x < 165 and y < 28 and f > self.escape:
                self.escape = f + 81
                return A | B
            guard = self.stage == "guard" or seat == 2 and self.stage in ("fire", "follow", "finish")
            if guard and x <= 225 and y <= 35:
                return side | C
        if seat == 1 and self.stage == "finish" and x <= 107 and y <= 21:
            self.ready[seat] = f + 8
            return side | A
        if seat == 1 or self.stage == "corner":
            command, reach = "236A", 164
        else:
            command, reach = "28A", 117 if self.stage == "turn" else 124
        if x > reach or y > 25:
            return (side if x > 70 else 0) | (lane if y > 10 else 0)
        self.moves[seat] = f, command, side
        return motion_key(command, side, 0)
