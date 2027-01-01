"""Wu chapter five. Keep the true halberd between the two spear relays."""
if __package__:
    from .live_duo_weapons import _pair
    from .live_fan_palace import FanPalace
    from .live_gate_loot import BOOK, HERB, TIGER, GateLoot, _drops
    from .live_halberd import HALBERD, SPEAR, Swap
    from .live_ice_sun import IceSun
    from .live_moves import motion_key
    from .live_rebound import Rebound
    from .live_select import Select
    from .live_sword_gate import SwordGate
    from .live_throw import GOLD, WATER, bag, positioned, standing
    from .live_weapon_policy import is_weapon
    from .live_zhang_halberd import walk
    from .pgm import A, D, DOWN, LEFT, RIGHT, UP
else:
    from live_duo_weapons import _pair
    from live_fan_palace import FanPalace
    from live_gate_loot import BOOK, HERB, TIGER, GateLoot, _drops
    from live_halberd import HALBERD, SPEAR, Swap
    from live_ice_sun import IceSun
    from live_moves import motion_key
    from live_rebound import Rebound
    from live_select import Select
    from live_sword_gate import SwordGate
    from live_throw import GOLD, WATER, bag, positioned, standing
    from live_weapon_policy import is_weapon
    from live_zhang_halberd import walk
    from pgm import A, D, DOWN, LEFT, RIGHT, UP


def _foes(c, m, *roles):
    return [j for j in range(28, 36) if c.get(j, {}).get("role") in roles
            and c[j].get("hp") and positioned(m.get(j, {}))]


def _attack(side, age):
    return side | (A if age % 10 < 4 else 0)


class HalberdGate:
    def __init__(self):
        self.swap = Swap()
        self.approach = SwordGate()
        self.watch = self.archers = self.squad = self.counter = None
        self.zhou = self.sun = False
        self.past = self.win = None
        self.retreat = self.loot = None
        self.wheels, self.spent = {}, {}
        self.volley = self.snake = self.cats = self.thunder = None
        self.guard = self.finish = None
        self.rebound = self.collected = False

    def decide(self, ai, f, s, c, m):
        phase = s.get("phase_byte")
        players = s.get("players") or {}
        routes = getattr(ai, "weapon_routes", None)
        if (not getattr(ai, "halberd", False) or ai.side != "wu"
                or routes is None or (s.get("chapter"), s.get("chapter_signal")) != (5, 7)
                or phase not in (0, 1, 2, 3) or s.get("prompt") or s.get("transition")
                or s.get("position_suspended") or s.get("second_boss")
                or set(players) != {1, 2} or players[1].get("weapon_id_hint") != "0x0262"
                or not _pair(s, c, m)):
            if self.swap.active:
                self.swap.poll(f, s, c, m, None, safe=False)
            return ai._base_decision(f, s, c, m)

        p, q = players[1], players[2]
        boss = c.get(28, {})
        role = {0: 36, 3: 9}.get(phase)
        if role and boss.get("role") == role and boss.get("form") != role:
            return ai._base_decision(f, s, c, m)
        if role and boss.get("role") == role and boss.get("form") == role:
            if boss.get("hp"):
                if role == 36:
                    self.zhou = True
                else:
                    self.sun = True
            elif boss.get("hp") == 0:
                if role == 36 and self.zhou and self.past is None:
                    self.past = f
                if role == 9 and self.sun and self.win is None:
                    self.win = f
        zhou = phase == 0 and self.zhou and self.past is None
        sun = phase == 3 and self.sun and self.win is None
        if ((zhou or sun) and (boss.get("role") != role or boss.get("form") != role
                              or not boss.get("hp") or not positioned(m.get(28, {})))):
            return ai._base_decision(f, s, c, m)

        target = HALBERD
        if zhou:
            if not hasattr(routes, "gate"):
                routes.gate = SwordGate()
            cam = (s.get("camera") or {}).get("x")
            if self.swap.active or (routes.gate.turn is not None and type(cam) is int and cam <= 961):
                target = SPEAR
            else:
                target = None
        elif sun:
            if not hasattr(routes, "palace"):
                routes.palace = FanPalace()
            landed = m[28]["mode"] == 2 and not m[28]["vertical_offset"]
            target = SPEAR if self.swap.active or landed else None
        elif phase == 0 and not self.zhou and s.get("section_signal") != 0 and not self.swap.active:
            target = None
        second = self.swap.poll(f, s, c, m, target, safe=not p.get("open_panel"))
        if second is not None:
            ai.label = self.swap.label
            first = 0
            if not self.swap.failed and target == SPEAR:
                if sun and (bag(q) or {}).get(BOOK):
                    first = self._ice(routes.palace, f, p)
                elif zhou and routes.gate.regroup and not routes.gate.done and not q.get("open_panel"):
                    relay = routes.gate._low_return(f, s, c, m)
                    if relay:
                        first = relay[0][0]
            return first, second

        # The tip is sometimes hidden even on the first wave. The lone spare
        # identifies the attack set, but never authorizes a weapon exchange.
        stock = bag(q) or {}
        pole = (q.get("weapon_id_hint") in (None, HALBERD) and stock.get(SPEAR) == 1
                and {k for k in stock if is_weapon(k)} == {SPEAR})
        spear = self.swap.holding(q, SPEAR)
        free = not (s.get("pause_combat") or p.get("open_panel") or q.get("open_panel"))
        front = (pole and free and phase == 0 and not self.zhou
                 and s.get("section_signal") == 0 and not s.get("boss"))
        order = None
        if front:
            order = self._front(f, s, c, m)
        elif zhou and (spear or pole):
            order = self._zhou(routes.gate, f, s, c, m, pole, free)
        elif phase == 0 and self.past is not None and self.swap.holding(q, HALBERD):
            order = self._supplies(f, s, c, m)
        elif free and pole and phase == 1:
            order = self._road(routes.turtle, f, s, c, m)
        elif free and pole and phase == 2:
            order = self._snakes(f, s, c, m)
        elif free and pole and phase == 3 and not self.sun:
            order = self._leopards(f, s, c, m)
        elif free and spear and sun:
            order = self._sun(routes.palace, f, s, c, m)
        if order is None:
            keys = ai._base_decision(f, s, c, m)
        else:
            keys, ai.label = order

        # Keep the regular controller observing the first waves and the post-
        # fight pickups while we adjust a lane or select gold for the mountain.
        if front and "投票" not in (ai.label or ""):
            change = self._guard(f, s, c, m, keys)
            if change:
                keys, ai.label = change
        if phase == 3 and self.win is not None and f-self.win > 128 and pole:
            count = (bag(p) or {}).get(GOLD, 0)
            if count >= 3 and stock.get("0x0218", 0) >= 2:
                key = self._select(f, s, m, 1, GOLD, count)
                if key is not None or (GOLD in self.wheels and p.get("hud_item_id") == GOLD and keys[0] & D):
                    ai.label = "普通孔明先选金珠，预备迎击山道枪兵"
                    return key or 0, keys[1]
        # A lost lift or an unexpected refill can invalidate the action
        # before Select.poll is called again. Close only a wheel we opened.
        for wheel in self.wheels.values():
            if not wheel.ready and not wheel.failed and wheel.last != f:
                close = wheel.cancel(f, players[wheel.seat])
                if close:
                    ai.label = "使用条件已变，收起道具盘"
                    return (close, 0) if wheel.seat == 1 else (0, close)
        return keys

    def _front(self, f, s, c, m):
        a, b = m[36], m[37]
        if self.archers is None and all(495 <= h["world_x"] < 675 for h in (a, b)):
            line = [m[j] for j in _foes(c, m, 60) if 460 < m[j]["world_x"] < 920]
            if len(line) >= 2 and 0 < min(h["world_x"] for h in line) - b["world_x"] <= 110:
                self.archers = f
                self.upper = min(h["world_y"] for h in line)
        if self.archers is not None and 0 <= f-self.archers < 118:
            age = f-self.archers
            dy = self.upper - a["world_y"]
            first = (UP if dy < 0 else DOWN) if abs(dy) > 8 and age < 16 else _attack(RIGHT, age)
            return (first, motion_key("28A", RIGHT, age) or 0), "普通孔明对上路脚线，血赵云持戟大鹏展翅迎下路"
        return self.approach._approach(f, s, c, m)

    def _guard(self, f, s, c, m, keys):
        a, b = m[36], m[37]
        ax, bx = a["world_x"], b["world_x"]
        if max(ax, bx) <= 144 and s.get("timer_hint"):
            if self.watch is None:
                self.watch = f
            if 0 <= f-self.watch < 74:
                return (0, 0), "看清第一波进场，留出迎击距离"
        charged = (s["players"][2].get("gauge_full") or 0) >= 3
        if self.squad is None and 718 <= bx <= 835 and 754 <= ax <= 835 and b["mode"] == 2 and charged:
            band = [c[j] for j in _foes(c, m, 53, 58) if 0 < m[j]["world_x"]-bx <= 295]
            if (any(h["role"] == 53 and h["hp"] <= 23 for h in band)
                    and sum(h["role"] == 58 and h["hp"] <= 30 for h in band) >= 2):
                self.squad = f
        if self.squad is None:
            return
        if 25 <= f-self.squad < 113:
            return tuple(DOWN if h["world_y"] < 237 else 0 for h in (a, b)), "两人收招后退往下沿避开追兵"
        # Commit only when a knocked-back guard is still in reach and the
        # archers behind have begun their volley. Save two bars for Zhou Tai.
        if (self.counter is None and charged and 1130 <= bx <= 1290 and abs(ax-bx) <= 45
                and all(h["mode"] == 2 and not h["vertical_offset"] for h in (a, b))
                and any(m[j]["world_x"] < bx and m[j]["mode"] == 3 for j in _foes(c, m, 60))
                and any(125 <= m[j]["world_x"]-bx <= 155 and m[j]["mode"] == 8
                        and m[j]["vertical_offset"] < 0 and abs(m[j]["world_y"]-b["world_y"]) <= 24
                        for j in _foes(c, m, 53))):
            self.counter = f
        if self.counter is not None and 0 <= f-self.counter < 12:
            return (keys[0], motion_key("82B", RIGHT, f-self.counter) or 0), "血赵云持戟用长枪阵截住空中追兵"

    def _select(self, f, s, m, seat, code, count=1):
        """One selection per stack. The gold wheel never authorizes D."""
        p = s["players"][seat]
        if code not in self.wheels:
            if not standing(p, m[35+seat]) or not p.get("panel_closed") or s.get("pause_combat"):
                return
            self.wheels[code] = Select(seat, code, count)
        wheel = self.wheels[code]
        if wheel.failed or wheel.ready:
            return
        key = wheel.poll(f, s, m)
        if wheel.ready and code != GOLD:
            self.spent[code] = f
            return D
        return key

    def _zhou(self, gate, f, s, c, m, pole, free):
        p, q = s["players"][1], s["players"][2]
        z, a, b = m[28], m[36], m[37]
        x, y = z["world_x"], z["world_y"]
        cam = (s.get("camera") or {}).get("x")
        ready = free and standing(p, a) and standing(q, b)
        charged = p.get("gauge_full") and q.get("gauge_full")
        if gate.done:
            return
        if gate.open is None:
            if (ready and charged and c[28]["hp"] == 1056 and not z["vertical_offset"]
                    and type(cam) is int and (cam <= 961 and x-a["world_x"] <= 320 if pole else cam == 961)):
                gate.open = gate.since = f
                gate.deep_pull = gate.regroup = gate.renewed = True
                gate.short_pull = pole
            return
        if pole or not gate.regroup:
            return
        if gate.relay and gate.turn is None:
            if self.retreat is None:
                self.retreat = f
            if charged and free and 0 <= f-self.retreat < 238:
                gate.last = f
                if (x-a["world_x"] <= 240 and x <= 1390 and z["mode"] in (2, 3)
                        and not z["vertical_offset"] and ready):
                    gate.turn = f
                    return gate._low_return(f, s, c, m)
                return (walk(a, 1110, 182, 3, 2), walk(b, 1100, 182, 3, 2)), "周泰被打向右侧，两席先错开冲锋线"
        if (gate.lift is not None and gate.tap is None and not gate.relay
                and z["mode"] == 12 and (bag(q) or {}).get(BOOK) == 1 and not p.get("open_panel")):
            k = self._select(f, s, m, 2, BOOK)
            if k is not None:
                gate.last = f
                dx, dy = x-a["world_x"]-27, y-a["world_y"]
                first = ((DOWN if dy > 4 else UP if dy < -4 else 0)
                         | (RIGHT if dx > 5 else LEFT if dx < -6 else 0))
                return (first, k), "周泰浮起后，血赵云用一次孙子兵法"

    def _supplies(self, f, s, c, m):
        if (self.collected or not 0 <= f-self.past < 1000 or (s.get("timer_hint") or 0) < 3
                or c.get(28, {}).get("role") != 36 or c[28].get("hp") != 0):
            return
        p, q = s["players"][1], s["players"][2]
        a, b = m[36], m[37]
        own, stock = bag(p), bag(q)
        if own is None or stock is None:
            return
        if stock.get(WATER) == 1 and q.get("gauge_full") == 0 and not p.get("open_panel"):
            key = self._select(f, s, m, 2, WATER)
            if key is not None:
                return (0, key), "周泰已倒，血赵云气空才喝神龙古水"
            if WATER in self.spent and f-self.spent[WATER] < 24:
                return (0, 0), "确认血赵云实际回气"

        floor = _drops(s)
        if self.loot is None:
            if not {BOOK, HERB, TIGER} <= floor.keys():
                return
            self.loot = GateLoot()
        tiger = TIGER in stock or TIGER in own
        if BOOK in stock and tiger and (GOLD in own or len(own) >= 8) and HERB not in own:
            self.collected = True
            return
        first = second = 0
        if HERB not in self.spent and c[36]["hp"] < 104 and own.get(HERB) == 1:
            first = self._select(f, s, m, 1, HERB) or 0
        elif HERB not in self.spent and c[36]["hp"] < 104 and HERB in floor and len(own) < 8:
            first = self.loot._take(f, 1, HERB, floor[HERB], p, a, s)
        elif (tiger and GOLD in floor and (GOLD in own or len(own) < 8) and own.get(GOLD, 0) < 3
              and (HERB not in self.spent or f-self.spent[HERB] >= 26)):
            first = self.loot._take(f, 1, GOLD, floor[GOLD], p, a, s)
        target = None
        if "meal" in floor and c[37]["hp"] < 99:
            target = "meal"
        elif len(stock) < 8:
            if BOOK in floor and BOOK not in stock:
                target = BOOK
            elif TIGER in floor and not tiger:
                target = TIGER
        if target:
            second = self.loot._take(f, 2, target, floor[target], q, b, s)
        return (first, second), "普通孔明取威灵仙补血，血赵云补鸡腿、孙子兵法、白虎神器"

    def _road(self, turtle, f, s, c, m):
        p, q = s["players"][1], s["players"][2]
        a, b = m[36], m[37]
        bx = b["world_x"]
        if self.volley is not None and 0 <= f-self.volley < 88:
            return (0, motion_key("82B", RIGHT, f-self.volley) or 0), "持戟长枪阵拦街口伏兵"
        birds = _foes(c, m, 70)
        if birds and min(a["world_x"], bx) > 1050:
            return turtle._intercept(f, s, m, birds)
        if not standing(q, b):
            return
        charge = q.get("gauge_full") or 0
        if self.volley is None:
            if not (standing(p, a) and charge >= 3 and 580 <= bx <= 1100):
                return
            close = [j for j in _foes(c, m, 61, 59, 58, 53) if abs(m[j]["world_x"]-bx) <= 210
                     and -180 <= m[j]["vertical_offset"] <= 0]
        else:
            if f-self.volley < 230 or bx < 820 or charge < 2:
                return
            close = [j for j in _foes(c, m, 53, 58) if abs(m[j]["world_x"]-bx) < 206]
        if len(close) >= 3:
            self.volley = f
            return (0, UP), "持戟长枪阵拦街口伏兵"

    def _snakes(self, f, s, c, m):
        a, b = m[36], m[37]
        q = s["players"][2]
        if (self.snake is None and q.get("gauge_full") and 100 <= a["world_x"] < 470
                and b["world_x"] < 480 and len(_foes(c, m, 72)) >= 3):
            if a["world_x"] < 364 or not standing(q, b):
                return (RIGHT, RIGHT), "等前后两组蛇合拢"
            self.snake = f
        if self.snake is not None and 0 <= f-self.snake < 96:
            return (0, motion_key("82B", RIGHT, f-self.snake) or 0), "血赵云持戟长枪阵清蛇"

    def _leopards(self, f, s, c, m):
        a, b = m[36], m[37]
        p = s["players"][1]
        cats = [m[j] for j in _foes(c, m, 69)]
        if self.cats is None and len(cats) >= 2 and a["world_x"] >= 1650 and b["world_x"] >= 1580:
            self.cats = f
        if self.cats is None or not 0 <= f-self.cats <= 1600:
            return
        if self.thunder is None:
            if b["world_x"] > 1620:
                return (0, LEFT | DOWN), "血赵云先持戟错开豹扑"
            if b["world_y"] > 207:
                return (0, UP), "血赵云避开下路第二次飞扑"
            if (len(cats) == 4 and all(h["mode"] == 2 and h["world_x"] >= 1280 for h in cats)
                    and sum(h["world_x"] >= 1400 for h in cats) >= 2 and p.get("gauge_full") and standing(p, a)):
                self.thunder = f
            elif f-self.cats < 250:
                return (0, 0), "等四只豹都落地"
            else:
                return
        age = f-self.thunder
        if age < 85:
            return (motion_key("46B", RIGHT, age) or 0, 0), "普通孔明发落雷术清豹"
        if age < 150:
            return (LEFT | DOWN, LEFT | DOWN), "下移避开火口"
        if cats and age < 650:
            return (_attack(LEFT, age), _attack(LEFT, age+5)), "剑戟向左交替截豹"
        if not cats and age < 850:
            return (walk(a, 1536, 242), walk(b, 1510, 242)), "剑戟在下沿整队，等待孙权"

    @staticmethod
    def _ice(palace, f, p):
        # Start the sword half of the relay as Zhao Yun opens his wheel.
        if not hasattr(palace, "sun"):
            palace.sun = IceSun()
        sun = palace.sun
        if sun.start is None:
            if not p.get("gauge_full"):
                return 0
            sun.start, sun.initial = f, p["gauge_full"]
            sun.sword = sun.early = sun.covered = True
        sun.last = f
        age = f-sun.start-2
        return (motion_key("82B", RIGHT, age) or 0) if 0 <= age < 9 else 0

    def _sun(self, palace, f, s, c, m):
        p, q = s["players"][1], s["players"][2]
        e, a, b = m[28], m[36], m[37]
        x, y, hp = e["world_x"], e["world_y"], c[28]["hp"]
        sun = getattr(palace, "sun", None)
        if (not self.rebound and sun and sun.launch is not None and f-sun.launch > 110
                and sun.paid and BOOK not in bag(q) and p.get("gauge_full") and q.get("gauge_full")
                and 360 < hp <= 835 and x >= 1830 and y >= 222 and e["mode"] in (2, 3, 8)
                and standing(p, a) and standing(q, b) and min(a["world_x"], b["world_x"]) > 1650):
            if self.guard is None:
                self.guard = f
            if f-self.guard < 310:
                if e["mode"] in (2, 3) and not e["vertical_offset"]:
                    r = palace.rebound = Rebound()
                    self.rebound = r.palace = True
                    r.phase = "lift"
                    r.start = r.last = f
                    return r.poll(f, s, c, m, sun=sun)
                return (0, 0), "孙权倒地时不回追豹，守住右边等起身"
        if (self.finish is None and 0 < hp <= 100 and x >= 1830 and y >= 220
                and all(0 <= x-h["world_x"] < 130 and abs(y-h["world_y"]) < 21 for h in (a, b))):
            self.finish = f
        if self.finish is not None and 0 <= f-self.finish < 460 and x >= 1740:
            def tap(h, delay):
                dy = y-h["world_y"]
                if abs(dy) > 9:
                    return DOWN if dy > 0 else UP
                return _attack(RIGHT if x >= h["world_x"] else LEFT, f-self.finish+delay)
            return (tap(a, 5), tap(b, 0)), "孙权已贴右门且体力很低，两人向右交替补击"
