"""Cover a surrounded fan user and read the falling shots on the Nanjun stairs."""
if __package__:
    from .live_corridor import upper_sign
    from .live_huarong import _Seal
    from .live_beasts import dart_guard, facing_pack, vent_origins
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
else:
    from live_corridor import upper_sign
    from live_huarong import _Seal
    from live_beasts import dart_guard, facing_pack, vent_origins
    from live_moves import motion_key
    from live_throw import bag, positioned
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP

_SHOTS = {0x5E1B38, 0x5E1B47, 0x5E1B55, 0x5E1B60, 0x5E1B6C, 0x5E1B7B}


def _pair(c, m):
    return (not any(c.get(k, {}).get("hp") for k in (38, 39))
            and all(c.get(k, {}).get("hp") and c[k].get("role") == c[k].get("form") == role
                    and positioned(m.get(k, {})) for k, role in ((36, 5), (37, 13))))


def _equipped(s):
    players = s.get("players") or {}
    return (set(players) == {1, 2}
            and all(players[i].get("lives_with_current") == 1
                    and players[i].get("weapon_id_hint") == weapon
                    for i, weapon in ((1, "0x024C"), (2, "0x0243"))))


def _pellets(s):
    cam = s.get("camera") or {}
    if any(type(cam.get(k)) is not int for k in ("x", "y")):
        return ()
    return tuple((x + 8 + cam["x"], y + 4 + cam["y"])
                 for x, y, w, h, colour, _, shape in s.get("sprites") or ()
                 if shape in _SHOTS and colour == 5 and w == 16)


def _danger(body, shots, radius=146, low=-76):
    x, y = body["world_x"], body["world_y"]
    return min(((abs(u - x), u - x, v - y) for u, v in shots
                if abs(u - x) <= radius and low <= v - y <= 20), default=None)


def _surrounded(soldiers, me, hp, key):
    if hp > 16 or key != LEFT | C or len(soldiers) < 3 or me["mode"] != 2 or me["vertical_offset"]:
        return False
    x, y = me["world_x"], me["world_y"]
    lanes = [(r, b) for r, b in soldiers if b["world_x"] < x and abs(b["world_y"] - y) < 36]
    return len(lanes) >= 2 and any(r == 53 and b["mode"] == 3 and x - b["world_x"] < 112 for r, b in lanes)


class UpperStreet:
    def __init__(self):
        self.last = self.up = self.fan = self.spell = self.late = None
        self.down = 0
        self.confirmed = self.seen = False
        self.actions = {}
        self.labels = {}

    def _ready(self, s, c, m):
        return (s.get("chapter_signal") == 7 and s.get("chapter") == 5 and s.get("phase_byte") == 1
                and s.get("section_signal") in (2, 3) and not s.get("prompt") and not s.get("transition")
                and not s.get("boss") and _pair(c, m) and _equipped(s)
                and not any(p.get("open_panel") for p in s["players"].values()))

    def poll(self, f, s, c, m, keys, *, busy=False):
        if self.last != f - 1:
            self.__init__()
        if busy or not self._ready(s, c, m) or any(key & D for key in keys):
            return
        self.last = f
        order = self._act(f, s, c, m, keys)
        # Remember the applied direction, not a lower-priority proposal.
        actual = (order[1] if order else keys)[0]
        if actual == UP:
            self.up = f
        self.down = self.down + 1 if actual == DOWN else 0
        return order

    def _act(self, f, s, c, m, keys):
        me, fan = m[36], s["players"][1]
        if (self.spell is not None and f - self.spell <= 30 and fan.get("gauge_full") == 0
                and (s.get("effects") or {}).get("bagua")):
            self.confirmed = True
        mobs = [(c[k].get("role"), m[k]) for k in range(28, 36)
                if c.get(k, {}).get("hp") and positioned(m.get(k, {}))]
        if any(r not in (53, 56, 58, 59, 60, 61, 70) for r, _ in mobs):
            return
        foot = [(r, body) for r, body in mobs if r in (53, 58)]
        if self.fan is None and _surrounded(foot, me, c[36]["hp"], keys[0]):
            self.fan = f
        if self.fan is not None and f - self.fan < 26 and me["mode"] not in (8, 9, 10, 11):
            return "长枪兵近身，迎风掸尘抢先出手", (motion_key("236A", LEFT, f - self.fan) or 0, keys[1])
        birds = [body for r, body in mobs if r == 70]
        shots = _pellets(s)
        if not birds:
            self.actions.clear()
            if self.seen:
                return self._last_shot(f, me, fan, shots, keys)
            return
        self.seen = True
        if self.spell is None and fan.get("gauge_full"):
            # The preceding vertical adjustment is already the first two
            # directions of 82B. Require nearby shots and several birds.
            if (len(birds) < 2 or self.up != f - self.down - 1 or not 5 <= self.down <= 8
                    or not _danger(me, shots, 52) or me["mode"] != 2 or me["vertical_offset"]
                    or (s.get("effects") or {}).get("bagua") or c[36]["hp"] > 32):
                return
            self.spell = f
        out, labels = list(keys), []
        for i in (1, 2):
            body, player = m[35 + i], s["players"][i]
            if (body["mode"] in (8, 9, 10, 11) or (i == 1 and self.spell is not None
                    and not self.confirmed and f - self.spell >= 12 and player.get("gauge_full"))):
                self.actions.pop(i, None)
                continue
            if not self.actions.get(i):
                danger = _danger(body, shots)
                if not danger or body["mode"] != 2 or body["vertical_offset"]:
                    continue
                if i == 1:
                    if self.spell == f:
                        self.labels[i] = "飞鹰已投弹，接八阵图"
                    elif player.get("gauge_full") == 0:
                        self.labels[i] = "孔明跳过弹道后挥扇"
                    else:
                        continue
                    axis = DOWN if body["world_y"] < 340 else UP
                    self.actions[i] = [B] * 3 + [axis] * 17 + [A] * 3 + [0] * 7
                else:
                    self.labels[i] = "血赵云用大鹏展翅避弹反击"
                    face = LEFT if danger[1] < 0 else RIGHT
                    self.actions[i] = [motion_key("28A", face, t) or 0 for t in range(16)]
            out[i - 1] = self.actions[i].pop(0)
            labels.append(self.labels[i])
        if labels:
            return " / ".join(labels), tuple(out)

    def _last_shot(self, f, me, p, shots, keys):
        if self.late is None:
            # Once the gate opens, a last pellet can remain even with no birds.
            ahead = ((u, v) for u, v in shots if u >= me["world_x"])
            if (not _danger(me, ahead, 152) or me["mode"] != 2 or me["vertical_offset"]
                    or p.get("gauge_full") != 0):
                return
            self.late = f
        age = f - self.late
        if me["mode"] in (8, 9, 10, 11) or p.get("gauge_full") != 0:
            self.late = f - 20
            return
        if age >= 20:
            return
        return "飞鹰退场，跳过余弹", (B if age < 3 else RIGHT, keys[1])


class UpperDoor:
    """Use the marked upper entrance with both survivors. Check each foot separately."""
    def __init__(self):
        self.sign = self.last = self.release = self.tried = None
        self.wheel = None

    def poll(self, f, s, c, m, keys, *, busy=False):
        if self.last != f - 1:
            self.sign = self.release = self.wheel = None
        self.last = f
        if (busy or s.get("chapter") != 5 or s.get("chapter_signal") != 7
                or s.get("phase_byte") not in (1, 2) or s.get("section_signal") != 3
                or s.get("prompt") or s.get("transition") or s.get("boss")
                or not _pair(c, m) or any(key & D for key in keys)):
            self.sign = self.wheel = None
            return
        players = s.get("players") or {}
        stocks = [c[k].get("role") for k in range(28, 36)
                  if c.get(k, {}).get("hp") and c[k].get("role") != 56]
        vulnerable = c[36]["hp"] <= 32 and c[37]["hp"] <= 48
        if s["phase_byte"] == 2:
            # The HUD and controller can disappear between rooms. Read the
            # actual room, enemies and bag again instead of trusting an old sign.
            self.sign = None
            if (not _equipped(s) or not vulnerable or any(role != 72 for role in stocks)
                    or players[2].get("open_panel") or m[36]["mode"] in (8, 9, 10, 11)):
                self.wheel = None
                return
            return self._snakes(f, s, m, keys, stocks)
        self.wheel = None
        if (stocks or not vulnerable or not _equipped(s)
                or any(p.get("open_panel") for p in players.values())):
            self.sign = None
            return
        if upper_sign(s):
            self.sign = f
        if self.sign is None or not 0 <= f - self.sign <= 230:
            return
        out = list(keys)
        for i in (1, 2):
            hero = m[35 + i]
            x, y = hero["world_x"], hero["world_y"]
            if 1660 <= x < 2030 and hero["mode"] == 2 and not hero["vertical_offset"]:
                if x < 1900:
                    out[i - 1] = RIGHT | (DOWN if x < 1850 and y < 275 else 0)
                else:
                    out[i - 1] = UP
        if tuple(out) != keys:
            return "绕过柱脚，两人分别进入南郡上门", tuple(out)

    def _snakes(self, f, s, m, keys, stocks):
        p = s["players"][1]
        if self.wheel is not None:
            if self.wheel.sent is None and (not stocks or m[36]["mode"] != 2 or m[36]["vertical_offset"]):
                close = self.wheel.tries and p.get("open_panel") == "items"
                self.wheel = None
                if close:
                    return "蛇已离场或孔明离地，收起道具盘", (C, keys[1])
                return
            key = self.wheel.poll(f, s, 1, p, m[36])
            if self.wheel.done:
                self.wheel = None
                self.release = f + 16
            return "孔明核对铁莲花，血赵云挡蛇", (key, keys[1])
        if self.release is not None and f < self.release:
            return "孔明松开道具键", (0, keys[1])
        if (stocks and (self.tried is None or f - self.tried > 1800)
                and not p.get("open_panel") and p.get("panel_closed")
                and m[36]["world_x"] < 600 and m[36]["mode"] == 2 and not m[36]["vertical_offset"]):
            amount = (bag(p) or {}).get("0x022D")
            if amount:
                self.wheel = _Seal(f, "0x022D", amount, once=True)
                self.tried = f
                return "第一条蛇现身，孔明准备铁莲花", (0, keys[1])


class PalacePair:
    """Protect the exposed rear player when the second line of enemies appears."""

    def __init__(self):
        self.last = self.wind = self.guard = None
        self.retreat = self.cast = None
        self.turned = self.clear = False
        self.hold = {}

    def poll(self, f, s, c, m, keys, *, busy=False):
        if (busy or s.get("chapter_signal") != 7 or s.get("chapter") != 5 or s.get("phase_byte") != 3
                or s.get("section_signal") not in (4, 5) or s.get("prompt") or s.get("transition")
                or s.get("boss") or not _pair(c, m) or not _equipped(s)
                or any(p.get("open_panel") for p in s["players"].values())
                or any(k & D for k in keys)):
            return
        if self.last != f - 1 or not hasattr(self, "clear"):
            self.__init__()
        self.last = f
        enemies = {k: c[k].get("role") for k in range(28, 36)
                   if c.get(k, {}).get("hp") and c[k].get("role") != 56}
        if self.turned and not enemies:
            self.clear = True
        if self.clear and set(enemies.values()) <= {69}:
            return self._corridor(f, s, m, keys)
        if not enemies or not all(positioned(m.get(k, {})) for k in enemies):
            return
        if set(enemies.values()) == {69}:
            return self._beasts(f, s, m, c, keys, enemies)
        if s["section_signal"] != 4 or not set(enemies.values()) <= {53, 58, 59}:
            return
        me, ally = m[36], m[37]
        x, y = me["world_x"], me["world_y"]
        if me["mode"] in (8, 9, 10, 11) or me["vertical_offset"]:
            return
        # Before the wave closes on the forward seat, cross the gap with 236A.
        ahead = ally["world_x"] - x
        if (self.wind is None and ahead >= 150 and set(enemies.values()) == {58, 59}
                and len(enemies) >= 3 and me["mode"] == ally["mode"] == 2
                and all(m[k]["mode"] == 1 and x < m[k]["world_x"] <= x + 350 for k in enemies)
                and s["players"][1].get("gauge_full") == 0 and c[36]["hp"] <= 32):
            self.wind = f
        if self.wind is not None and f - self.wind < 16:
            return "前锋被围前，孔明用迎风掸尘接应", (motion_key("236A", RIGHT, f - self.wind) or 0, keys[1])
        # Both charging ahead leaves the wounded fan in the path of the spears.
        if (self.guard is None and c[36]["hp"] <= 16 and x >= 1200 and ahead >= 75
                and me["mode"] == 2 and set(enemies.values()) == {53} and len(enemies) >= 2
                and all(m[k]["mode"] == 1 and 0 < m[k]["world_x"] - x <= 320 for k in enemies)
                and any(abs(m[k]["world_y"] - y) <= 36 for k in enemies)):
            self.guard = f
        if self.guard is not None and f - self.guard < 26 and me["mode"] == 2:
            return "孔明先挡第二波长枪兵，血赵云保持前位", (RIGHT | C, keys[1])

    def _beasts(self, f, s, m, c, keys, enemies):
        fan, spear = m[36], m[37]
        p = s["players"][1]
        if self.retreat is None:
            if (not any(m[k]["mode"] == 1 for k in enemies)
                    or min(fan["world_x"], spear["world_x"]) < 1650
                    or c[36]["hp"] > 32 or c[37]["hp"] > 48):
                return
            self.retreat = f
        if not self.turned:
            # The lower beast leaps past the stone lion. Wait for its feet
            # to touch the party's lane before turning. Never chase offscreen.
            crossing = any(
                m[k]["mode"] == 1 and m[k]["vertical_offset"] == 0
                and abs(m[k]["world_y"] - fan["world_y"]) < 16
                and -12 <= m[k]["world_x"] - fan["world_x"] < 0 for k in enemies)
            if not crossing and f - self.retreat < 110 and fan["world_x"] > 1410:
                out = list(keys)
                for i in (1, 2):
                    body = m[35+i]
                    if body["mode"] == 2 and not body["vertical_offset"]:
                        out[i-1] = LEFT | DOWN
                if tuple(out) != keys:
                    return "四兽入场，沿左下方撤出石狮火线", tuple(out)
                return
            self.turned = True
        if self.cast is None and fan["mode"] == 2 and not fan["vertical_offset"] and p.get("gauge_full"):
            side = facing_pack(s, p, fan, c, m)
            if side:
                self.cast = f, side
        if self.cast:
            start, side = self.cast
            if f - start < 11 and fan["mode"] not in (8, 9, 10, 11):
                return "猛兽同侧落地，孔明用落雷术", (motion_key("46B", side, f - start) or 0, keys[1])

    def _corridor(self, f, s, m, keys):
        if s.get("pause_combat"):
            return
        vents = list(vent_origins(s))
        out, blocking = list(keys), False
        for i in (1, 2):
            body = m[35+i]
            if (body["mode"] != 2 or body["vertical_offset"]
                    or not s["players"][i].get("panel_closed")):
                continue
            if dart_guard(s, m, i):
                self.hold[i] = f + 8
            if f < self.hold.get(i, 0):
                out[i-1], blocking = RIGHT | C, True
                continue
            x, y = body["world_x"], body["world_y"]
            nearest = min(((u - x, v) for u, v in vents if -24 <= u - x <= 210), default=None)
            if nearest is None:
                continue
            dx, lane = nearest
            if lane < 188 and y < lane + 56 and dx >= -20:
                out[i-1] = LEFT | DOWN
            elif lane >= 188 and -30 < y - lane < 56:
                # The spear is at the front. Leave it room to move up.
                out[i-1] = LEFT | UP if i == 1 else UP
        if tuple(out) != keys:
            label = "长廊飞镖，朝右格挡" if blocking else "避开石狮喷火，上口往下、下口往上"
            return label, tuple(out)
