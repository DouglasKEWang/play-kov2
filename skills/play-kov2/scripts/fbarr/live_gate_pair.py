"""吴线双人周泰战。只读战斗槽，根据当前站位、角色、库存和命中反馈接手。"""
if __package__:
    from .live_huarong import _Seal
    from .live_items import XIAHOU_SEAL
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
    from live_huarong import _Seal
    from live_items import XIAHOU_SEAL
    from live_moves import motion_key
    from live_throw import bag, positioned
    from pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from reactions import face_left

DRAGON, NAVAL, LOTUS = '0x0212', '0x0223', '0x022D'
_ITEMS = {DRAGON: "青龙神器", NAVAL: "水兵策", LOTUS: "铁莲花", XIAHOU_SEAL: "夏侯惇令"}
_ATTACK = {(5, "82B"): "普通孔明八阵图", (5, "236A"): "普通孔明迎风掸尘",
           (13, "28B"): "血赵云子龙朱雀", (13, "82B"): "血赵云长枪阵",
           (13, "236A"): "血赵云梨花刺", (29, "28B"): "夏侯惇翻天斩"}


def _dist(me, target):
    dx = target["world_x"] - me["world_x"]
    dy = target["world_y"] - me["world_y"]
    return abs(dx), abs(dy), LEFT if dx < 0 else RIGHT, UP if dy < 0 else DOWN


class _Seat:
    def __init__(self, seat):
        self.seat = seat
        self.wheel = self.move = self.escape = None
        self.ready = 0
        self.attempts = {}

    def cast(self, f, side, role, command):
        self.move = f, role, command, side
        return motion_key(command, side, 0), _ATTACK[role, command]

    def use(self, f, s, p, me, code, count):
        self.wheel = _Seal(f, code, count, once=True)
        self.attempts[code] = self.attempts.get(code, 0) + 1
        return self.select(f, s, p, me)

    def select(self, f, s, p, me):
        use = self.wheel
        key = use.poll(f, s, self.seat, p, me)
        if use.done:
            self.wheel = None
            self.ready = f + 15
        return key, "核对" + _ITEMS[use.code]

    def act(self, f, s, c, m, pair):
        i = self.seat
        p = s["players"].get(i) or {}
        actor, me, target = c[35 + i], m[35 + i], m[28]
        role = actor["role"]
        if self.wheel is not None:
            return self.select(f, s, p, me)
        if self.move is not None:
            t, before, command, side = self.move
            key = motion_key(command, side, f - t)
            if (key is not None and role == before and not p.get("open_panel")
                    and me["mode"] not in (8, 9, 10, 11, 12)):
                return key, _ATTACK[role, command]
            self.move = None
            self.ready = f + 3
        if (not p or s.get("pause_combat") or me["mode"] != 2
                or me["vertical_offset"] or f < self.ready):
            return 0, "等可行动"
        if p.get("open_panel"):
            return C, "收起道具盘"
        if not p.get("panel_closed"):
            return 0, "等道具盘关闭"

        x, y, side, step = _dist(me, target)
        action, z = target["mode"], target["vertical_offset"]
        cx = s["camera"]["x"]
        center, edge = me["world_x"] - cx, target["world_x"] - cx
        stock = bag(p) or {}
        bars = p.get("gauge_full")
        if i == 2 and not pair.charged:
            if not pair.corner and DRAGON not in self.attempts and center > 380:
                return LEFT | (UP if me["world_y"] > 166 else 0), "回到队友身边"
            if self.attempts.get(DRAGON, 0) < 2 and stock.get(DRAGON) == 1:
                return self.use(f, s, p, me, DRAGON, 1)
            return 0, "确认青龙神器起效"
        if not pair.expired and edge > 408:
            if center <= 320:
                return 0, "等周泰回场"
            return LEFT | (UP if me["world_y"] > 166 else 0), "诱周泰到场内"

        if pair.expired:
            # After a long wall bounce, a blind chase feeds Zhou's return attack.
            if pair.right_edge and edge < 0 and action == 8 and x > 80:
                return UP, "让开左侧落点"
            if not pair.right_edge and edge > 448 and action == 8 and x > 25:
                if i == 1:
                    return LEFT, "离开墙角再拦截"
                return 0, "等周泰回身"
            if action == 3 and z < 0 and x < 245 and y < 84:
                if pair.right_edge and i == 1:
                    return self.cast(f, side, role, "28B" if role == 29 else "236A")
                return UP, "错线避跳扑"
            # At a cross-up, facing can reverse before a directional guard connects.
            if role == 29 and action in (1, 3) and x <= 3 and y < 32:
                return self.cast(f, side, role, "28B")
            if action == 3 and x <= 180 and y <= 22 and abs(z) < 90:
                return side | C, "挡周泰"
            if pair.right_edge:
                item = NAVAL if role == 5 else LOTUS if role == 13 else None
                if item and stock.get(item) and self.attempts.get(item, 0) < 2:
                    return self.use(f, s, p, me, item, stock[item])
            if role == 5 and bars == 0 and stock.get(XIAHOU_SEAL) and self.attempts.get(XIAHOU_SEAL, 0) < 3:
                return self.use(f, s, p, me, XIAHOU_SEAL, stock[XIAHOU_SEAL])

        if role == 5 and bars and pair.charged and x < 112 and y < 25 and z > -110:
            return self.cast(f, side, role, "82B")
        if role == 13 and bars:
            if x <= 89 and y <= 32 and z > -110:
                return self.cast(f, side, role, "28B")
            if x <= 120 and y <= 24 and z > -90:
                return self.cast(f, side, role, "82B")
        if (role in (5, 13) and action == 3 and x <= 150 and y <= 16
                and actor["hp"] > 8 and (self.escape is None or f - self.escape > 100)):
            self.escape = f
            return A | B, "周泰近身起招，单独脱困"
        if role == 29 and x <= 114 and y <= 28:
            return self.cast(f, side, role, "28B")
        if role == 13 and x <= 102 and y <= 20:
            return self.cast(f, side, role, "236A")
        if role == 5 and pair.charged and x <= 157 and y <= 17:
            return self.cast(f, side, role, "236A")
        reach = 68 if role == 5 else 60
        if x > reach or y > 12:
            return (side if x > reach else 0) | (step if y > 8 else 0), "对准周泰"
        if not pair.charged:
            return 0, "等青龙神器"
        self.ready = f + 6
        return side | A, "近身普通攻击"


class _Lift:
    """One live 八阵图 launch. No B follow-up on a missed normal attack."""

    def __init__(self, f, s, m):
        x = m[28]['world_x']
        self.sign = 1 if x >= m[36]['world_x'] or x - s['camera']['x'] >= 370 else -1
        self.start = f
        self.tap = self.hp = self.sent = None

    def poll(self, f, s, c, m):
        target, first, second = m[28], m[36], m[37]
        x, y = target["world_x"], target["world_y"]
        mode, z = target["mode"], target["vertical_offset"]
        face, back = (RIGHT, LEFT) if self.sign > 0 else (LEFT, RIGHT)
        spear = s["players"].get(2) or {}
        if f - self.start > 390:
            return
        if self.tap is None:
            if mode != 12:
                return

            def approach(p):
                dx, dy = self.sign * (x - p["world_x"]), y - p["world_y"]
                horizontal = face if dx > 39 else back if dx < 31 else 0
                return horizontal | (DOWN if dy > 7 else UP if dy < -6 else 0)

            one, two = approach(first), approach(second)
            gap = self.sign * (x - second["world_x"])
            if spear and "sprites" in s:
                toward = face_left(s, spear) == (self.sign < 0)
                if not toward and not two and gap > 16:
                    return "血赵云转向周泰", one, face
                if toward and 17 <= gap < 35 and abs(y - second["world_y"]) <= 6:
                    two = 0
            if one or two:
                return "靠向八阵图同侧", one, two
            if not -21 <= z <= -14 or any(q["mode"] != 2 or q["vertical_offset"] for q in (first, second)):
                return "等八阵图回落", 0, 0
            self.tap, self.hp = f, c[28]["hp"]
        age = f - self.tap
        if age < 4:
            return "血赵云普通攻击点飞", 0, A
        if self.sent is None:
            if age > 52:
                return
            if (age < 29 or mode != 8 or c[28]["hp"] >= self.hp or s.get("pause_combat")
                    or z > -26 or second["mode"] != 2
                    or second["vertical_offset"] or not spear.get("gauge_full")):
                return "检查周泰是否弹飞", 0, 0
            self.sent = f
        age = f - self.sent
        if age <= 8:
            return "确认弹飞再接子龙朱雀", 0, motion_key("28B", face, age) or 0
        if age < 30:
            return "等子龙朱雀命中", 0, 0
        if age < 45:
            return "五火神焰扇迎风掸尘补伤害", motion_key("236A", face, age - 30) or 0, 0
        if age < 76:
            return "确认周泰位置", 0, 0


class GatePair:
    def __init__(self):
        self.clear()

    def clear(self):
        self.lift = self.last = self.start = self.prevx = self.awaiting = None
        self.team = ()
        self.corner = self.right_edge = self.charged = self.expired = self.failed = False

    def _begin(self, f, s, c, m):
        if (self.failed or (s.get("boss") or {}).get("name") != "周泰"
                or s.get("section_signal") != 1 or s.get("pause_combat")
                or m[28]["mode"] not in (2, 3) or m[28]["vertical_offset"]
                or _dist(m[37], m[28])[0] > 275 or c[36].get("role") != 5):
            return
        p = s["players"]
        for seat, char, weapon in ((1, 5, "0x024C"), (2, 11, "0x0243")):
            hero = p.get(seat) or {}
            if (hero.get("character_id") != char or hero.get("weapon_id_hint") != weapon
                    or not hero.get("panel_closed") or hero.get("open_panel") or hero.get("form_hint")):
                return
        two = p[2]
        if (m[37]["mode"] != 2 or m[37]["vertical_offset"] or two.get("pose_hint")
                or not two.get("position_valid") or (bag(two) or {}).get(DRAGON) != 1):
            return
        old, self.prevx = self.prevx, m[28]["world_x"]
        if old is None or not 0 < old - self.prevx <= 12:
            if self.awaiting is None:
                self.awaiting = f
            if f - self.awaiting >= 180:
                self.failed = True
                return
            return "等周泰开始逼近", 0, 0
        self.corner = all(m[k]["world_x"] - s["camera"]["x"] >= 365 for k in (36, 37))
        self.team = _Seat(1), _Seat(2)
        self.start = f

    def poll(self, f, s, combat, motion):
        if self.last is not None and self.last != f - 1:
            self.clear()
        self.last = f
        c, m = combat, motion
        if (s.get("chapter") != 5 or s.get("chapter_signal") != 7 or s.get("phase_byte") != 0
                or s.get("section_signal") not in (0, 1, 2)
                or s.get("transition") or s.get("prompt") or s.get("exit_hint") or s.get("second_boss")
                or not isinstance(s.get("players"), dict) or type((s.get("camera") or {}).get("x")) is not int
                or set(s["players"]) - {1, 2} or any(c.get(k, {}).get("hp") for k in (38, 39))
                or any(not c.get(k, {}).get("hp") or not positioned(m.get(k, {})) for k in (28, 36, 37))
                or c[28].get("role") != 36 or c[28].get("form") != 36
                or c[36].get("form") != 5 or c[37].get("role") != 13 or c[37].get("form") != 13
                or (s.get("boss") or {}).get("name") not in (None, "周泰")):
            self.clear()
            return
        if s.get("position_suspended"):
            if self.team:
                for seat in self.team:
                    seat.move = None
                self.lift = None
                return "等画面稳定", 0, 0
            return
        if not self.team:
            waiting = self._begin(f, s, c, m)
            if not self.team:
                return waiting
        first, second = self.team
        role = c[36].get("role")
        if role != 5 and not (role == 29 and XIAHOU_SEAL in first.attempts):
            self.clear()
            return
        effects = s.get("effects") or {}
        active = (effects.get("artifact_counters") or {}).get(DRAGON)
        stock = bag(s["players"].get(2) or {})
        if active and stock is not None and not stock.get(DRAGON) and DRAGON in second.attempts:
            self.charged = True
        if self.charged and not active and not self.expired:
            self.expired = True
            # Choose support by the current landing side, not the original spawn.
            self.right_edge = m[28]["world_x"] - s["camera"]["x"] > 448
        if not self.charged and f - self.start > 180:
            self.team = ()
            self.failed = True
            return
        if role == 5 and self.charged and not first.wheel and not second.wheel:
            if not self.lift and m[28]["mode"] == 12 and effects.get("bagua"):
                self.lift = _Lift(f, s, m)
                first.move = second.move = None
            if self.lift:
                action = self.lift.poll(f, s, c, m)
                if action is not None:
                    return action
                self.lift = None
        k1, text1 = first.act(f, s, c, m, self)
        k2, text2 = second.act(f, s, c, m, self)
        return text1 + " / " + text2, k1, k2
