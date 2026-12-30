"""Wu final pair with a fire fan and red-tasselled spear, China 204."""
if __package__:
    from .live_courtyard import _rulers
    from .live_huarong import _Seal
    from .live_items import WATER
    from .live_king_flank import CornerPress
    from .live_sun_counter import SunCounter
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .live_tomb_pair import _pair
    from .live_twin_kings import TwinKings, _Partner
    from .pgm import A, C, D, LEFT, RIGHT, UP, DOWN
    from .reactions import face_left
else:
    from live_courtyard import _rulers
    from live_huarong import _Seal
    from live_items import WATER
    from live_king_flank import CornerPress
    from live_sun_counter import SunCounter
    from live_moves import motion_key
    from live_throw import bag, positioned
    from live_tomb_pair import _pair
    from live_twin_kings import TwinKings, _Partner
    from pgm import A, C, D, LEFT, RIGHT, UP, DOWN
    from reactions import face_left


def _ground(body):
    return body["mode"] == 2 and not body["vertical_offset"]


def _line(s, p, me, target, reach):
    if not _ground(me):
        return 0
    dx = target["world_x"] - me["world_x"] - reach
    dy = target["world_y"] - me["world_y"]
    side = RIGHT if dx > 4 else LEFT if dx < -4 else 0
    if not side and face_left(s, p) is True:
        side = RIGHT
    return side | (DOWN if dy > 5 else UP if dy < -5 else 0)


def _foes(s, c, m, ids):
    """A high spectator and stale bridge units are not targets."""
    active = []
    for k in range(28, 36):
        u, b = c.get(k, {}), m.get(k, {})
        if not u.get("hp"):
            continue
        role = u.get("role")
        if role != u.get("form") or not positioned(b):
            return
        if role == 44 and b["vertical_offset"] <= -110:
            continue
        if (role in (48, 56) and b["mode"] == 8 and not b["vertical_offset"]
                and not any(e.get("slot") == k - 27 for e in s.get("enemies") or ())):
            continue
        if role not in (9, 22) or ids.get(k) != role:
            return
        active.append(k)
    return active


class KingLift:
    """Use one real lift. Continue with independent targeting after the first rebound."""

    def __init__(self):
        self.last = self.start = self.slots = self.water = self.lift = None
        self.tap = self.launch = self.fan = self.catch = self.team = None
        self.debited = self.done = False
        self.press = self.focus = self.sun_counter = None

    def _begin(self, f, s, c, m):
        rulers = _rulers(c, m)
        if (not rulers or s.get("section_signal") not in (6, 7) or not _pair(s, c, m)
                or s.get("pause_combat") or any(c[k]["hp"] != 704 or m[k]["mode"] not in (2, 8)
                                               or m[k]["vertical_offset"] for k in rulers)):
            return
        one, two = s["players"][1], s["players"][2]
        sun, cao = rulers
        x = m[sun]["world_x"]
        split = s["section_signal"] == 6
        if (one.get("weapon_id_hint") != "0x024C" or two.get("weapon_id_hint") != "0x0243"
                or one.get("gauge_full") != 1 or two.get("gauge_full") != 0
                or (bag(two) or {}).get(WATER) != 1 or not 0 < c[37]["hp"] <= 24
                or any(p.get("open_panel") or not p.get("panel_closed") for p in (one, two))
                or not all(_ground(m[k]) for k in (36, 37))
                or not 130 <= x - m[36]["world_x"] <= (310 if split else 240)
                or not 0 < m[cao]["world_x"] - x <= 110):
            return
        if split:
            # The spear leads on the upper lane, Cao Cao approaches from below.
            if (not 100 <= m[37]["world_x"] - m[36]["world_x"] <= 195
                    or not 0 < x - m[37]["world_x"] <= 200
                    or m[cao]["world_y"] - m[sun]["world_y"] < 32
                    or abs(m[sun]["world_y"] - m[36]["world_y"]) > 25):
                return
            self.press = CornerPress()
        self.start, self.origin = f, x
        self.slots = {sun: 9, cao: 22}

    def _stop(self, p=None):
        self.done = True
        if (self.water and self.water.tries and self.water.sent is None
                and p and p.get("open_panel") == "items"):
            return "双王离开，收起血赵云的道具盘", 0, C

    def poll(self, f, s, c, m, *, busy=False):
        if not hasattr(self, "sun_counter"):
            self.sun_counter = None
        if not hasattr(self, "press") or self.last is not None and f != self.last + 1:
            self.__init__()
        self.last = f
        if self.done:
            return
        if (busy or s.get("chapter_signal") != 6 or s.get("phase_byte") != 8
                or s.get("prompt") or s.get("transition")
                or any(c.get(k, {}).get("hp") for k in (38, 39))):
            if self.slots:
                self._stop()
            return
        if self.slots is None:
            self._begin(f, s, c, m)
            if self.slots is None:
                return
        ps = s.get("players") or {}
        budget = 5500 if self.sun_counter is not None else 2400
        if set(ps) - {1, 2} or f - self.start > budget:
            return self._stop()
        for i, role, portrait, gear in ((1, 5, 5, "0x024C"), (2, 13, 11, "0x0243")):
            body, p = c.get(35 + i, {}), ps.get(i) or {}
            if (not body.get("hp") or body.get("role") != role or body.get("form") != role
                    or not positioned(m.get(35 + i, {})) or p.get("character_id") not in (None, portrait)
                    or p.get("form_hint") or p.get("weapon_id_hint") not in (None, gear)):
                return self._stop()
        foes = _foes(s, c, m, self.slots)
        if not foes:
            return self._stop(ps.get(2))
        # A hit flash can obscure both portraits. Never start a command in the gap.
        if (s.get("chapter") != 6 or s.get("section_signal") not in (7, 8, 9)
                and not (getattr(self, "press", None) and s.get("section_signal") == 6)):
            if s.get("pause_combat") and self.fan is not None:
                return "等命中闪光结束", 0, 0
            return self._stop()
        if self.catch is not None:
            return self._pursue(f, s, c, m, foes)
        if len(foes) != 2 or s.get("position_suspended"):
            return self._stop(ps.get(2))
        if self.tap is not None:
            return self._rebound(f, s, c, m)
        return self._open(f, s, c, m)

    def _open(self, f, s, c, m):
        sun, cao = self.slots
        foe, fan, spear = m[sun], m[36], m[37]
        ps = s.get("players") or {}
        one, two = ps.get(1) or {}, ps.get(2) or {}
        effect = (s.get("effects") or {}).get("bagua")
        if self.lift is None:
            if (f - self.start > 215 or any(c[k]["hp"] != 704 for k in self.slots)
                    or not _ground(fan) or one.get("gauge_full") != 1
                    or abs(foe["world_y"] - fan["world_y"]) > 25):
                return self._stop(two)
            if self.water is None:
                if not (_ground(foe) and _ground(m[cao]) and foe["world_x"] < self.origin):
                    return "等孙权真正向前走", 0, 0
                if (two.get("gauge_full") != 0 or (bag(two) or {}).get(WATER) != 1
                        or not _ground(spear) or not two.get("panel_closed") or s.get("pause_combat")):
                    return self._stop()
                self.water = _Seal(f, WATER, 1, once=True)
            distance = foe["world_x"] - fan["world_x"]
            if not _ground(foe) or distance < 60:
                return self._stop(two)
            if distance <= (200 if self.press else 90):
                self.lift = f
        key = 0
        if not self.debited:
            # With water already selected the first poll would press D immediately.
            # Defer that edge until the lift and the fan's debit are both visible.
            waiting = (self.water.sent is None and (self.press or not self.water.tries)
                       and two.get("hud_item_id") == WATER
                       and two.get("panel_closed") and not two.get("open_panel")
                       and (not effect or foe["mode"] != 12 or one.get("gauge_full") != 0))
            if not waiting:
                key = self.water.poll(f, s, 2, two, spear)
            if key == D and (not effect or foe["mode"] != 12 or two.get("gauge_full") != 0
                             or not _ground(spear) or one.get("gauge_full") != 0):
                return self._stop(two)
            if self.water.done:
                stock = bag(two)
                if not self.water.sent or stock is None or stock.get(WATER) or two.get("gauge_full") != 5:
                    return self._stop(two)
                self.debited = True
        if self.lift is None:
            return "普通孔明等孙权靠近，血赵云选神龙古水", 0, key
        age = f - self.lift
        if age < 8:
            if age == 3 and (not _ground(fan) or not _ground(foe) or one.get("gauge_full") != 1):
                return self._stop(two)
            return "普通孔明开八阵图，血赵云核对神龙古水", motion_key("82B", RIGHT, age) or 0, key
        if age > 440 or age > 62 and not effect:
            return self._stop(two)
        if self.press and self.debited and m[cao]["mode"] == 12 and effect:
            self.focus = cao
            foe = m[cao]
        if not effect or foe["mode"] != 12 or not self.debited or s.get("pause_combat"):
            return "确认孙权浮空和神龙古水补气", 0, key
        reach = 41 if self.press else 35
        keys = _line(s, one, fan, foe, reach), _line(s, two, spear, foe, reach - 3)
        if self.press:
            # The front player tracks the lifted ruler. The fan first changes lanes.
            dy = m[cao]["world_y"] - fan["world_y"]
            if abs(dy) > 6 and _ground(fan):
                return "普通孔明先纵向对准曹操", DOWN if dy > 0 else UP, keys[1]
        if any(keys):
            return "靠到双王左侧并对齐脚线", *keys
        if (not _ground(fan) or not _ground(spear) or not -24 <= foe["vertical_offset"] <= -12
                or not 0 < effect.get("stone_ticks", 999) <= (135 if self.press else 140)
                or not two.get("gauge_full")
                or face_left(s, one) is not False or face_left(s, two) is not False
                or m[cao]["mode"] != 12 or m[sun]["mode"] != 12
                or self.press and self.focus != cao
                or abs(m[cao]["world_y"] - foe["world_y"]) > 22
                or abs(m[cao]["world_x"] - foe["world_x"]) > 65):
            return "等曹操浮空" if self.press else "等曹操与孙权进入同一条攻击线", 0, 0
        self.tap, self.x, self.hp = f, foe["world_x"], c[self.focus or sun]["hp"]
        return self._rebound(f, s, c, m)

    def _rebound(self, f, s, c, m):
        sun, cao = self.slots
        first = self.focus or sun
        target, fan, spear = m[first], m[36], m[37]
        x, y, z = (target[k] for k in ("world_x", "world_y", "vertical_offset"))
        hp, age = c[first]["hp"], f - self.tap
        two = (s.get("players") or {}).get(2) or {}
        one = (s.get("players") or {}).get(1) or {}
        clear = (not s.get("pause_combat") and one.get("character_id") == 5
                 and two.get("character_id") == 11 and one.get("weapon_id_hint") == "0x024C"
                 and two.get("weapon_id_hint") == "0x0243" and not one.get("open_panel")
                 and not two.get("open_panel"))
        if age < 4:
            if any(m[k]["mode"] in (8, 9, 10, 11, 12) for k in (36, 37)):
                return self._stop()
            return "普通孔明点一次普通攻击，血赵云前移", RIGHT | A, RIGHT
        if self.launch is None:
            if age >= 65 or not (s.get("effects") or {}).get("bagua"):
                return self._stop()
            if not clear:
                return "等双方头像与武器恢复", 0, 0
            if (age < 27 or hp >= self.hp or x <= self.x or target["mode"] != 8 or z > -22
                    or not _ground(spear) or not two.get("gauge_full")):
                return "确认普通攻击命中并向右弹飞", 0, RIGHT if age < 9 else 0
            self.launch, self.contact = f, hp
        dt = f - self.launch
        if dt < 8:
            if dt in (0, 4) and (not _ground(spear) or not two.get("gauge_full")
                                 or face_left(s, two) is not False or target["mode"] != 8):
                return self._stop()
            return "血赵云接子龙朱雀", 0, motion_key("28B", RIGHT, dt)
        if (clear and self.fan is None and 36 <= dt <= 72 and hp < self.contact and _ground(fan)
                and -68 <= z < 0 and 0 < x - fan["world_x"] < 233
                and abs(y - fan["world_y"]) <= 25):
            self.fan = f
        if self.fan is not None and f - self.fan < 12:
            if fan["mode"] in (8, 9, 10, 11, 12):
                return self._stop()
            key = (DOWN, DOWN | RIGHT, RIGHT | A)[(f - self.fan) // 4]
            return "子龙朱雀命中期间普通孔明用迎风掸尘", key, 0
        if dt > 205 or (self.fan is None and dt > 72):
            return self._stop()
        # Wait for both players to recover. Only the paired catch needs both falls together.
        if self.press:
            in_reach = 0 < x - fan["world_x"] <= 125 and -20 < x - spear["world_x"] <= 60
        else:
            in_reach = (m[cao]["mode"] == 8 and -95 <= m[cao]["vertical_offset"] < -20
                        and abs(m[cao]["world_x"] - x) <= 80 and abs(m[cao]["world_y"] - y) <= 30
                        and 0 < x - fan["world_x"] <= 100 and 0 < x - spear["world_x"] <= 50)
        if (clear and self.fan is not None and _ground(fan) and _ground(spear)
                and in_reach and target["mode"] == 8 and -78 <= z < -25
                and abs(y - spear["world_y"]) <= 18 and abs(y - fan["world_y"]) <= 18):
            self.catch = f
            self.team = TwinKings()
            self.team.slots = self.slots
            self.team.team = (_Partner(1, f, reserve_seals=True), _Partner(2, f, reserve_seals=True))
            return self._pursue(f, s, c, m, list(self.slots))
        return "等两人收招，观察双王落点", 0, 0

    def _pursue(self, f, s, c, m, foes):
        if self.press and len(foes) == 2:
            return self.press.poll(f, s, c, m, foes) or self._stop()
        if self.press and self.press.exhausted and len(foes) == 1 and c[foes[0]]["role"] == 9:
            if self.sun_counter is None:
                self.sun_counter = SunCounter()
            return self.sun_counter.poll(f, s, c, m, foes) or self._stop()
        if s.get("position_suspended"):
            return "等另一位首领恢复行动", 0, 0
        age = f - self.catch
        if age < 9 and len(foes) == 2:
            if any(m[k]["mode"] in (8, 9, 10, 11, 12) for k in (36, 37)):
                return self._stop()
            return ("普通孔明点打，血赵云用大鹏展翅接落点",
                    RIGHT | A if age < 6 else 0, motion_key("28A", RIGHT, age) or 0)
        self.team._observe(s, c, m, foes)
        a, b = (hero.act(f, s, c, m, foes, self.team) for hero in self.team.team)
        return a[1] + " / " + b[1], a[0], b[0]
