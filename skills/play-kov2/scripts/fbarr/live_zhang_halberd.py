"""Optional Wu branch. Confirm the offer, three shoulder hits and the pickup separately."""
if __package__:
    from .live_offer import waiting
    from .live_throw import bag, positioned, standing
    from .live_select import Select
    from .live_halberd import HALBERD, SPEAR
    from .reactions import face_left
    from .pgm import A, B, C, LEFT, RIGHT, UP, DOWN
else:
    from live_offer import waiting
    from live_throw import bag, positioned, standing
    from live_select import Select
    from live_halberd import HALBERD, SPEAR
    from reactions import face_left
    from pgm import A, B, C, LEFT, RIGHT, UP, DOWN

WATER = "0x021B"
SEAL, TURTLE = "0x0233", "0x0215"


def walk(me, x, y, radius=5, lane=4):
    dx, dy = x - me["world_x"], y - me["world_y"]
    return ((LEFT if dx < -radius else RIGHT if dx > radius else 0)
            | (UP if dy < -lane else DOWN if dy > lane else 0))


def ground(s):
    """Keep the feet of airborne drops in world coordinates."""
    camera = s.get("camera") or {}
    x, y = camera.get("x"), camera.get("y")
    if type(x) is not int or type(y) is not int:
        return
    for d in s.get("drops", ()):
        cx, lane = d.get("center_x"), d.get("lane_y")
        if type(cx) is int and type(lane) is int:
            yield d, (cx + x, lane + y)


class Rematch:
    def __init__(self):
        self.stage = None
        self.paid = self.recovered = self.got = self.landed = False
        self.hits = 0
        self.reason = None
        self.drop = self.attack = self.hit = self.dash = None
        self.select = Select(1, WATER, 1)

    def _phase(self, f, name):
        self.stage, self.start = name, f

    def _end(self, reason):
        self.reason = reason
        self.stage = "done"

    @staticmethod
    def _eligible(p, q):
        spare = bag(q)
        return (p.get("character_id") == 5 and q.get("character_id") == 11
                and (bag(p) or {}).get(WATER) == 1 and spare is not None and len(spare) < 8
                and HALBERD not in spare and q.get("weapon_id_hint") == SPEAR
                and not q.get("open_panel") and all(x.get("gauge_full") and not x.get("form_hint")
                                                   for x in (p, q)))

    @staticmethod
    def _line(s, p, a, t):
        dx = t["world_x"] - a["world_x"]
        return (12 <= abs(dx) <= 190 and abs(t["world_y"] - a["world_y"]) <= 15
                and face_left(s, p) == (dx < 0))

    def poll(self, f, s, c, m, *, busy=False):
        if self.stage == "done" or (s.get("chapter"), s.get("phase_byte")) != (3, 1):
            return
        team = s.get("players") or {}
        p, q = team.get(1, {}), team.get(2, {})
        a, b, t = (m.get(i, {}) for i in (36, 37, 28))
        if self.stage is None:
            if busy or s.get("prompt") != "dialogue" or not waiting(s, c, m):
                return
            if (set(team) != {1, 2} or not all(positioned(x) for x in (a, b, t))
                    or p.get("open_panel") or not self._eligible(p, q)):
                return self._end("交水或复战条件不齐，保留神龙古水")
            self._phase(f, "talk")
            self.first = f
        # 子龙朱雀起跳时血赵云的精灵会短暂消失。已经出手后依靠实体确认，
        # 此窗口只允许孔明补招，不再向缺席的席位发送输入。
        airborne = self.stage == "phoenix" and f - self.start >= 5 and 1 in team
        if (f - self.first > 2600 or f - self.start > 640 or set(team) != {1, 2} and not airborne
                or any(not c.get(i, {}).get("hp") for i in (36, 37))
                or not all(positioned(x) for x in (a, b, t)) or s.get("transition")):
            key = self.select.cancel(f, p)
            self._end("场景变化，结束取戟配合")
            if key:
                return (key, 0), "交水前收盘"
            return
        age = f - self.start
        hp = c.get(28, {}).get("hp")
        if self.stage == "talk":
            if s.get("prompt") == "dialogue":
                return (A if age >= 90 and age % 10 < 4 else 0, 0), "张郃收招，确认交水站位"
            if age < 102 or s.get("pause_combat"):
                return (0, 0), "张郃对话结束，松开攻击"
            # Beside the right wall a backwards throw would miss, and there
            # is no space for a leftward run-up. Cross above the kneeling foe.
            if t["world_x"] >= 1540 and a["world_x"] > t["world_x"] - 50:
                self._phase(f, "cross")
            else:
                self._phase(f, "select")
        if self.stage == "cross":
            if not waiting(s, c, m) or f - self.start > 81:
                return self._end("错过交水窗口，保水")
            if t["world_x"] - a["world_x"] < 110:
                return (LEFT | UP, 0), "孔明从张郃上侧绕到左方，为三次肩撞留距离"
            self._phase(f, "turn")
        if self.stage == "turn":
            if f - self.start < 8:
                return (RIGHT if f - self.start < 4 else 0, 0), "孔明转身面向张郃"
            self._phase(f, "select")
        if self.stage == "select":
            if not waiting(s, c, m) or not self._eligible(p, q):
                key = self.select.cancel(f, p)
                self._end("张郃、同伴或背包条件改变，取消交水")
                if key:
                    return (key, 0), "交水前收盘"
                return
            if not self._line(s, p, a, t) and self.select.start is None:
                if f - self.start > 62:
                    return self._end("交水距离不足")
                dx = t["world_x"] - a["world_x"]
                shift = walk(a, t["world_x"] - (80 if dx >= 0 else -80), t["world_y"])
                return (shift or (RIGHT if dx >= 0 else LEFT), 0), "孔明面向张郃对线"
            key = (self.select.poll(f, s, m) if self._line(s, p, a, t)
                   else self.select.cancel(f, p))
            if self.select.failed:
                self._end("水瓶、站位或选中格有变化，取消交水")
                if key:
                    return (key, 0), "交水前收盘"
                return
            if key is not None:
                return (key, 0), "孔明单选一瓶神龙古水"
            self._phase(f, "offer")
            return (B | C, 0), "孔明面向张郃交出一瓶神龙古水"
        if self.stage == "offer":
            stock = bag(p)
            self.paid |= stock is not None and WATER not in stock
            if not self.paid and age > 30:
                return self._end("交水未扣件，不再交第二瓶")
            if self.paid and hp == 234 and c[28].get("role") == 32:
                self.recovered = True
                self._phase(f, "rematch")
            elif s.get("prompt") == "dialogue" and self.paid:
                return (A if age >= 115 and (age - 115) % 12 < 4 else 0, 0), "交水已扣件，确认张郃复战"
            elif age > 210:
                return self._end("张郃未复战")
            else:
                return (0, 0), "等待张郃接水"
        if self.stage == "rematch":
            if s.get("prompt") or s.get("pause_combat"):
                return (0, 0), "张郃恢复体力，保留血赵云的神龙古水"
            self._phase(f, "charge")
        if self.stage == "charge":
            return self._charge(f, s, a, b, t, hp)
        if self.stage == "scoop":
            return self._scoop(f, s, a, b, t, q)
        if self.stage in ("evade", "lift", "catch", "phoenix"):
            return self._combo(f, s, a, b, t, p, q, hp)
        return self._reward(f, s, c, a, b, t, p, q)

    def _charge(self, f, s, a, b, t, hp):
        if not hp or hp < 150 or f - self.start > 320:
            return self._end("复战撞击窗口结束")
        if self.attack is not None:
            elapsed = f - self.attack
            if self.hit is None and self.before - hp == 10 and t["mode"] == 8:
                self.hit = f
                self.hits += 1
            for d, pos in ground(s):
                if HALBERD == d.get("item_id") or HALBERD in (d.get("possible_ids") or ()):
                    self.drop = pos
            if self.hits == 3 and self.hit is not None and f - self.hit >= 9:
                if self.drop:
                    self._phase(f, "scoop")
                    return self._scoop(f, s, a, b, t, s["players"][2])
                if f - self.hit > 42:
                    return self._end("三次命中后未发现画戟落点")
                return (0, DOWN), "三次命中，等武器落下"
            if (a["mode"] != 2 or elapsed < (22 if self.hits <= 1 else 25)
                    or self.hit is None and elapsed < 33):
                return ((self.side | A) if elapsed < 4 else 0, DOWN), "孔明撞后查张郃实扣和武器落点"
            self.attack = self.dash = self.hit = None
        dx, dy = t["world_x"] - a["world_x"], t["world_y"] - a["world_y"]
        if self.dash is None:
            if not self.hits and f - self.start < 18:
                return (UP if dy <= 8 else DOWN, DOWN), "孔明靠近张郃脚线，血赵云先让线"
            if abs(dy) > 10 or a["mode"] != 2:
                return (UP if dy < -4 else DOWN if dy > 4 else 0, DOWN), "孔明重找撞击线"
            self.side = RIGHT if dx >= 0 else LEFT
            self.dash = f
        age = f - self.dash
        if age > 60 or abs(dy) > 20:
            self.dash = None
            return (0, DOWN), "张郃变线，取消冲刺"
        # At the right edge the player cannot close the gap. Hit the start
        # of the return charge instead of waiting to be inside the blade.
        cx = (s.get("camera") or {}).get("x")
        counter = (self.hits == 2 and self.side == RIGHT and type(cx) is int
                   and a["world_x"] - cx >= 400 and 50 < dx <= 85 and t["mode"] == 3)
        reach = 106 if not self.hits else 85 if counter else 50
        if (age >= (14 if counter else 11) and abs(dx) <= reach and abs(dy) <= 10
                and not t["vertical_offset"]):
            self.attack, self.before = f, hp
            return (self.side | A, DOWN), "孔明肩撞张郃"
        return (0 if 4 <= age < 8 else self.side, DOWN), "孔明跟进张郃落点"

    def _scoop(self, f, s, a, b, t, q):
        if HALBERD in (bag(q) or {}):
            self.got = True
            self._phase(f, "evade")
            camera_x = (s.get("camera") or {}).get("x")
            if (type(camera_x) is int and a["world_x"] - camera_x >= 400
                    and t["world_x"] > b["world_x"] + 60 and t["mode"] == 8):
                self.retreat = camera_x
            return (DOWN, 0), "真方天画戟入包，孔明下移避开张郃"
        for d, pos in ground(s):
            if HALBERD == d.get("item_id") or HALBERD in (d.get("possible_ids") or ()):
                self.drop = pos
        if f - self.start > 200:
            return self._end("未确认真方天画戟入包")
        guard = (LEFT if t["world_x"] < a["world_x"] else RIGHT) | C if a["mode"] == 2 else 0
        key = walk(b, *self.drop, radius=6)
        if not key and (f - self.start) % 7 < 3:
            key = A
        return (guard, key), "孔明面向张郃格挡，血赵云追画戟落点"

    def _combo(self, f, s, a, b, t, p, q, hp):
        age = f - self.start
        x, y, z = t["world_x"], t["world_y"], t["vertical_offset"]
        if not hp or hp == 1:
            self._phase(f, "wait")
            self.last_line = y
            self.rewards, self.retry = {}, {}
            return (0, 0), "复战停止追击，等候张郃令"
        if self.stage == "evade":
            edge = getattr(self, "retreat", None)
            if age > (255 if edge is not None else 190) or q.get("weapon_id_hint") != SPEAR:
                return self._end("复战落点不宜合击")
            ready = t["mode"] == a["mode"] == b["mode"] == 2 and not z
            if edge is not None:
                # Exit the chain's lane first. Run past the foot soldier toward
                # the previous left edge until Zhang He lands within range.
                if a["world_y"] > 239 and b["world_y"] > 237:
                    self.cleared = True
                if not getattr(self, "cleared", False):
                    return (DOWN, DOWN), "两人下移让过张郃回冲"
                if not (ready and 0 < x-a["world_x"] < 210 and 0 < x-b["world_x"] < 210):
                    keys = tuple((LEFT if me["world_x"] > dest + 6 else 0)
                                 | (DOWN if me["world_y"] < 232 else 0)
                                 for me, dest in ((a, edge-5), (b, edge+5)))
                    return keys, "沿下沿绕过追兵，等张郃收链落地"
            elif not ready or not -75 <= x - b["world_x"] <= 8:
                return (DOWN, 0), "孔明引开跳扑，血赵云留在落点外侧"
            if not p.get("gauge_full") or not q.get("gauge_full"):
                return self._end("复战气量不足")
            self._phase(f, "lift")
            self.turn = {}
            self.tap = self.hit = None
            age = 0
        if self.stage == "lift":
            if age > 197 or age > 18 and t["mode"] != 12:
                return self._end("未确认八阵图浮空，不重复交气")
            keys = []
            for i, me, distance, wait in ((1, a, 61, 39), (2, b, 41, 0)):
                if i == 1 and age < wait:
                    keys.append(UP if age < 4 else DOWN | B if age < 8 else 0)
                    continue
                if i not in self.turn:
                    key = walk(me, x - distance, y, 2 if i == 1 else 3, 1 if i == 1 else 6)
                    if not key:
                        self.turn[i] = f
                else:
                    elapsed = f - self.turn[i]
                    key = RIGHT if 4 <= elapsed < 8 else 0
                keys.append(key)
            if (t["mode"] == 12 and -64 <= z < -20 and age > 65 and a["mode"] == 2
                    and 12 < x - a["world_x"] < 86 and abs(y - a["world_y"]) <= 10
                    and not face_left(s, p)):
                self._phase(f, "catch")
                self.tap_hp, self.tap_x = hp, x
                return (A, 0), "张郃落下时孔明普通攻击弹飞"
            return tuple(keys), "八阵图浮空，血赵云移到张郃身后"
        if self.stage == "catch":
            if age > 68 or q.get("weapon_id_hint") != SPEAR:
                return self._end("未确认弹飞或持枪，保留子龙朱雀")
            if hp < self.tap_hp and t["mode"] == 8 and z < 0:
                self.hit = True
            if (self.hit and x - self.tap_x >= 51 and z < -30 and t["mode"] == 8
                    and abs(y - b["world_y"]) <= 12 and 32 < x - b["world_x"] < 135
                    and not face_left(s, q) and standing(q, b) and q.get("gauge_full")):
                self._phase(f, "phoenix")
                self.pre = hp
                self.fan = None
                return (0, DOWN), "普通攻击已弹飞，血赵云起子龙朱雀"
            return (A if age < 4 else 0, 0), "确认张郃离地和横向弹飞"
        if age > 125:
            return self._end("合击结束，继续应战")
        if (self.fan is None and 15 <= age < 26 and b["mode"] == 6
                and p.get("weapon_id_hint") == "0x024C" and a["mode"] == 2):
            self.fan = f
        dt = f - self.fan if self.fan is not None else 30
        one = DOWN if dt < 4 else DOWN | RIGHT if dt < 8 else RIGHT | A if dt < 12 else 0
        self.landed |= hp < self.pre
        two = DOWN if age < 4 else UP | B if age < 8 and q else 0
        return (one, two), "子龙朱雀期间五火神焰扇追击"

    def _reward(self, f, s, c, a, b, t, p, q):
        if self.stage == "wait":
            if s.get("prompt") == "dialogue":
                self.talk = getattr(self, "talk", f)
                return (A if (f - self.talk) % 12 < 4 else 0, 0), "确认张郃降伏"
            if not hasattr(self, "talk") or s.get("pause_combat"):
                return (0, 0), "等候张郃降伏"
            self._phase(f, "rewards")
            self.healer = 2 if c[37]["hp"] <= c[36]["hp"] else 1
            self.before_meal = c[35 + self.healer]["hp"]
        if f - self.start > 255:
            return self._end("结束张郃战后收集")
        for d, pos in ground(s):
            code = "food" if d.get("observed_heal_pixels") else d.get("item_id")
            if code in (SEAL, TURTLE, "food"):
                self.rewards[code] = pos
        book = bag(p) or {}
        seal = next((k for k in (SEAL, TURTLE) if k not in book and len(book) < 8), None)
        need = c[35 + self.healer]["hp"] <= self.before_meal and self.before_meal < 80
        if not seal and not need:
            return self._end("张郃战后收集完毕")
        keys = [0, 0]
        for i, me in ((1, a), (2, b)):
            code = "food" if need and self.healer == i else seal if i == 1 else None
            if not code or me["mode"] != 2 or me["vertical_offset"]:
                continue
            pos = self.rewards.get(code)
            if pos:
                keys[i-1] = walk(me, *pos)
                if not keys[i-1] and f >= self.retry.get(i, 0):
                    keys[i-1] = A
                    self.retry[i] = f + 23
            elif f - self.start < 80:
                keys[i-1] = walk(me, t["world_x"] + (55 if code == "food" else -70), self.last_line + 8)
        return tuple(keys), "张郃令与玄武神器分开收，鸡腿留给低血同伴"
