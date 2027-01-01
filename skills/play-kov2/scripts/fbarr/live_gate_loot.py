"""Divide Zhou Tai's timed spoils before either seat scrolls them off screen."""
if __package__:
    from .live_select import Select
    from .live_throw import bag, standing
    from .pgm import A, D, DOWN, LEFT, RIGHT, UP
else:
    from live_select import Select
    from live_throw import bag, standing
    from pgm import A, D, DOWN, LEFT, RIGHT, UP

HERB, BOOK, TIGER, PEARL = "0x021C", "0x0225", "0x0213", "0x022A"
NAMES = {"meal": "低血同伴的鸡腿", "score": "宝物", BOOK: "孙子兵法", HERB: "威灵仙",
         TIGER: "白虎神器", PEARL: "金珠"}


def _drops(s):
    floor = {}
    for d in s.get("drops", ()):
        key = ("meal" if d.get("observed_heal_pixels") else "score" if d.get("observed_score")
               else d.get("item_id"))
        if key in NAMES and type(d.get("center_x")) is int and type(d.get("lane_y")) is int:
            floor[key] = d
    return floor


class GateLoot:
    def __init__(self):
        self.start = self.wheel = self.sent = None
        self.done = False
        self.retry = {}
        self.attempts = {}
        self.spent = self.healed = False

    def _take(self, f, i, code, target, p, me, scene=None):
        x, y = p.get("center_x"), p.get("lane_y")
        if (not standing(p, me) or type(x) is not int or type(y) is not int
                or f < self.retry.get(i, 0)):
            return 0
        dx, dy = target["center_x"] - x, target["lane_y"] - y
        if code == TIGER and scene:
            # Do not use the sprite centre between these adjacent stacks.
            # The pickup reaches further to the right than the hero's feet.
            cart = next((d for d in scene.get("drops", ()) if d.get("item_id") == "0x0224"
                         and type(d.get("center_x")) is int and type(d.get("lane_y")) is int
                         and 18 <= d["center_x"] - target["center_x"] <= 42
                         and abs(d["lane_y"] - target["lane_y"]) <= 13), None)
            camera = scene.get("camera") or {}
            if cart and all(type(camera.get(k)) is int for k in ("x", "y")):
                dx = target["center_x"] + camera["x"] - 15 - me["world_x"]
                dy = target["lane_y"] + camera["y"] - me["world_y"]
                if abs(dx) > 2 or abs(dy) > 2:
                    return ((RIGHT if dx > 2 else LEFT if dx < -2 else 0)
                            | (DOWN if dy > 2 else UP if dy < -2 else 0))
        # A book can land against the upper wall, above the walkable floor.
        edge = code == BOOK and me["world_y"] <= 184 and -15 <= dy < 0
        if abs(dx) <= (18 if code == HERB else 12) and (abs(dy) <= 6 or edge):
            self.retry[i] = f + 16
            self.attempts[i, code] = self.attempts.get((i, code), 0) + 1
            return A
        return ((RIGHT if dx > 9 else LEFT if dx < -9 else 0)
                | (DOWN if dy > 4 else UP if dy < -4 else 0))

    def _use(self, f, s, c, m, team, stock):
        i = self.herbalist
        if not i or self.spent:
            return
        if self.sent is not None:
            if HERB not in stock[i] and c[35+i]["hp"] > self.before:
                self.spent = self.healed = True
            elif f - self.sent < 42:
                return 0
            else:
                self.spent = True
            return
        if self.wheel is None:
            if HERB not in stock[i] and len(stock[i]) == 8:
                self.spent = True
                return
            if (stock[i].get(HERB) != 1 or not standing(team[i], m[35+i])
                    or s.get("pause_combat")):
                return
            self.wheel = Select(i, HERB, 1)
        key = self.wheel.poll(f, s, m)
        if self.wheel.failed:
            self.spent = True
            return key
        if self.wheel.ready:
            self.before = c[35+i]["hp"]
            self.sent = f
            return D
        return key

    def cover(self, f, s, c, m, keys):
        """One free slot after stacking books. Leave the other seat on guard."""
        if (self.start is not None or self.done or s.get("chapter_signal") != 7
                or s.get("phase_byte") != 0 or s.get("section_signal") != 1
                or c.get(28, {}).get("role") != 36 or c[28].get("hp") != 0
                or not 5 <= (s.get("timer_hint") or 0) <= 10
                or any(s.get(k) for k in ("prompt", "pause_combat", "boss", "second_boss",
                                           "edge_attacks", "transition", "position_suspended"))
                or len(keys) != 2 or keys[1] & ~(UP | DOWN | LEFT | RIGHT | A)):
            return
        p = s.get("players") or {}
        q, b = p.get(2, {}), m.get(37, {})
        stock, other = bag(q) or {}, bag(p.get(1, {}))
        if (other is None or not standing(q, b) or c.get(37, {}).get("hp", 0) <= 58
                or len(stock) != 7 or TIGER in stock or TIGER in other
                or stock.get(BOOK, 0) < 2 or self.attempts.get((2, TIGER), 0) >= 3):
            return
        floor = _drops(s)
        if TIGER not in floor or HERB not in floor or BOOK in floor:
            return
        for enemy in s.get("enemies", ()):
            n = enemy.get("slot")
            foe = m.get(n + 27, {}) if type(n) is int else {}
            if foe.get("mode") not in (8, 12) and (type(foe.get("world_y")) is not int
                                                  or abs(foe["world_y"] - b["world_y"]) <= 24):
                return
        key = self._take(f, 2, TIGER, floor[TIGER], q, b, s)
        return (keys[0], key), "血赵云已拿孙子兵法，留下最后一格收白虎神器"

    def poll(self, f, s, c, m, *, busy):
        if (self.done or s.get("chapter_signal") != 7 or s.get("phase_byte") != 0
                or s.get("section_signal") != 1):
            return
        if not hasattr(self, "attempts"):
            self.attempts = {}
        team = s.get("players") or {}
        stock = {i: bag(team.get(i, {})) for i in (1, 2)}
        floor = _drops(s)
        # The reward positions are fixed relative to the camera as Zhou Tai
        # leaves. Scrolling now puts the book above the walkable palace steps.
        if (self.start is None and (s.get("boss") or {}).get("name") == "周泰"
                and c.get(28, {}).get("role") == 36 and c[28].get("hp") == 0
                and (s.get("timer_hint") or 0) >= 8 and not busy and not s.get("pause_combat")
                and not s.get("edge_attacks") and not any(not e.get("is_boss") for e in s.get("enemies", ()))
                and set(team) == {1, 2} and all(standing(team[i], m.get(35+i, {})) for i in (1, 2))):
            self.hold = getattr(self, "hold", f)
            if f - self.hold < 125:
                return (0, 0), "周泰倒下，稳住镜头让孙子兵法落在台阶前"
        carrying = next((i for i in (1, 2) if (stock[i] or {}).get(HERB) == 1), None)
        safe = (not busy and not s.get("boss") and not s.get("second_boss") and not s.get("enemies")
                and not s.get("edge_attacks") and not s.get("prompt") and not s.get("transition")
                and not s.get("position_suspended") and set(team) == {1, 2}
                and all(stock[i] is not None and c.get(35+i, {}).get("hp") for i in (1, 2)))
        if self.start is None:
            if (not safe or HERB not in floor and not carrying or not 5 <= (s.get("timer_hint") or 0) <= 11
                    or c.get(28, {}).get("role") != 36 or c[28].get("hp") != 0
                    or not all(standing(team[i], m.get(35+i, {})) for i in (1, 2))):
                return
            self.start, self.initial = f, stock
            self.life = {i: c[35+i]["hp"] for i in (1, 2)}
            self.food = min(self.life, key=self.life.get)
            self.herbalist = (carrying if carrying and self.life[carrying] <= 58 else
                              next((i for i in (1, 2) if len(stock[i]) < 8 and HERB not in stock[i]
                                    and self.life[i] <= 58 and HERB in floor), None))
        age = f - self.start
        if (not safe or age > 330 or (s.get("timer_hint") or 10) <= 3
                or any(team[i].get("open_panel") and (not self.wheel or i != self.herbalist)
                       for i in (1, 2))):
            self.done = True
            if self.wheel and not self.sent:
                key = self.wheel.cancel(f, team.get(self.herbalist, {}))
                if key:
                    return (key if self.herbalist == 1 else 0, key if self.herbalist == 2 else 0), "周泰战后收盘"
            return
        med = self._use(f, s, c, m, team, stock)
        if med is not None:
            return (med if self.herbalist == 1 else 0, med if self.herbalist == 2 else 0), "确认威灵仙入包，使用后核对回血"
        if s.get("pause_combat"):
            return (0, 0), "等周泰战后道具盘恢复"
        tasks = {}
        if "meal" in floor and c[self.food + 35]["hp"] <= self.life[self.food]:
            tasks[self.food] = "meal"
        if (self.herbalist and not self.spent and HERB in floor and HERB not in stock[self.herbalist]
                and age < 182):
            tasks.setdefault(self.herbalist, HERB)
        for code, order in ((BOOK, (2, 1)), (TIGER, (2, 1)), (PEARL, (1, 2))):
            if (code not in floor or code == TIGER and any(code in x for x in stock.values())
                    or any(stock[i].get(code, 0) > self.initial[i].get(code, 0) for i in (1, 2))):
                continue
            owner = next((i for i in order if code in stock[i] and stock[i][code] < 9), None)
            if not owner and code != PEARL:
                owner = next((i for i in order if len(stock[i]) < 8), None)
            if owner and self.attempts.get((owner, code), 0) < 3:
                tasks.setdefault(owner, code)
        if "score" in floor and 2 not in tasks and age < 235:
            tasks[2] = "score"
        if not tasks and age > 108 and not any(f < d for d in self.retry.values()):
            self.done = True
            return
        keys = [0, 0]
        for i, code in tasks.items():
            keys[i-1] = self._take(f, i, code, floor[code], team[i], m[35+i], s)
        return tuple(keys), "周泰战后分取" + "、".join(NAMES[k] for k in tasks.values()) if tasks else "守住周泰掉落，等待物资落地"
