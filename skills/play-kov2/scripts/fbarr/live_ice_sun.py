"""Sun Quan's left-side opening with either sword or ice fan."""
if __package__:
    from .live_huarong import _Seal
    from .live_moves import motion_key
    from .live_sun_dragon import DragonPress
    from .live_sun_sword import SwordCover, SwordReturn, SwordRiver
    from .live_throw import bag, positioned
    from .pgm import A, C, D, DOWN, LEFT, RIGHT, UP
else:
    from live_huarong import _Seal
    from live_moves import motion_key
    from live_sun_dragon import DragonPress
    from live_sun_sword import SwordCover, SwordReturn, SwordRiver
    from live_throw import bag, positioned
    from pgm import A, C, D, DOWN, LEFT, RIGHT, UP


_BOOK = "0x0225"
_SWORD = "0x0262"
_DRAGON = "0x0212"


def _match(s, c, m):
    if (s.get("chapter") != 5 or s.get("chapter_signal") != 7 or s.get("phase_byte") != 3
            or s.get("section_signal") not in (4, 5, 6, 7, 8) or s.get("second_boss") or s.get("exit_hint")
            or (s.get("boss") and s["boss"].get("name") != "孙权")
            or any(c.get(k, {}).get("hp") for k in (38, 39))
            or any(c.get(k, {}).get("role") == 9 and c[k].get("hp") for k in range(29, 35))):
        return False
    for slot, role in ((28, 9), (36, 5), (37, 13)):
        actor = c.get(slot, {})
        if (not actor.get("hp") or actor.get("role") not in ((5, 29) if slot == 36 else (role,))
                or actor.get("form") != role
                or not positioned(m.get(slot, {}))):
            return False
    return True


def _ground(h):
    return h["mode"] == 2 and not h["vertical_offset"]


def _opening(s, c, m):
    # The HUD boss entry can lag the active combat slot during a fast ascent.
    sword = (s.get("players") or {}).get(1, {}).get("weapon_id_hint") == _SWORD
    early = s.get("section_signal") in (4, 5) and not s.get("boss") and c[28].get("role") == 9
    if (s.get("section_signal") not in ((4, 5) if sword else (5, 6)) or c[36]["role"] != 5
            or (not early and (s.get("boss") or {}).get("name") != "孙权") or c[28]["hp"] != 1408
            or not _ground(m[28]) or not 1635 <= m[28]["world_x"] <= 1665 or s.get("pause_combat")):
        return False
    # Returning the spear after the last leopard may leave Zhao Yun a step
    # ahead. Both still need room underneath Sun Quan, off the fire line.
    stock = bag((s.get("players") or {}).get(2, {})) or {}
    returned = sword and stock.get("0x025C") == 1 and stock.get(_BOOK, 0) > 0
    for slot, hero, weapon in ((36, 5, _SWORD if sword else "0x024D"), (37, 11, "0x0243")):
        p = (s.get("players") or {}).get(slot-35, {})
        h = m[slot]
        limit = 1590 if slot == 37 and returned else 1570 if slot == 36 and sword else 1550
        if (not _ground(h) or not 238 <= h["world_y"] <= 248 or not (1425 <= h["world_x"] <= limit)
                or p.get("character_id") != hero or p.get("weapon_id_hint") != weapon
                or not p.get("gauge_full") or p.get("open_panel") or not p.get("panel_closed")):
            return False
    p, q = s["players"][1], s["players"][2]
    stock = bag(q) or {}
    can_restore = (sword and p.get("gauge_full") == 1 and q.get("gauge_full") == 3
                   and max(c[36]["hp"], c[37]["hp"]) <= 45 and stock.get(_DRAGON) == 1)
    behind = m[36]["world_x"] - m[37]["world_x"]
    return (behind > 0 or returned and -60 <= behind <= 0) and (stock.get(_BOOK, 0) > 0 or can_restore)


def _align(h, x, y):
    dx, dy = x-h["world_x"], y-h["world_y"]
    return ((RIGHT if dx > 0 else LEFT if dx < -8 else 0)
            | (DOWN if dy > 3 else UP if dy < -3 else 0))


class IceSun:
    early = covered = sword = False
    opening_item = _BOOK
    sword_cover = river = press = None
    dragon = None
    fire = chase = None

    def __init__(self):
        self.strike = self.withdraw = self.lower = self.summon = self.roll = None
        self.start = self.lift = self.book = self.tap = self.launch = None
        self.turn = self.north = self.split = None
        self.linger = False
        self.rest = self.last_cast = self.floating = self.touched = self.swoop = None
        self.done = self.paid = False
        self.flank = self.rush = None
        self.stages = {}
        self.deadline = None

    def _ready(self, f, name, observed, limit):
        """Latch a formation once. On timeout give control back to normal combat."""
        if name in self.stages:
            return True
        if observed:
            self.stages[name] = f
            self.deadline = None
            return True
        if self.deadline is None:
            self.deadline = f + limit
        return False

    def _stop(self):
        self.done = True

    def poll(self, f, s, c, m):
        if not _match(s, c, m):
            return
        # An effect may blank both portraits just after the upward strike.
        # Reacquire the fight from a fresh stand-up, never a half-entered move.
        if (self.press is None and self.opening_item == _DRAGON and self.sword and self.paid
                and self.strike is not None and 35 <= f-self.strike <= 130
                and DragonPress.ready(s, c, m)):
            self.press = DragonPress(f, c)
        if self.press is not None:
            return self.press.poll(f, s, c, m)
        if (self.river is None and self.opening_item == _BOOK and self.sword and self.sword_cover is None
                and self.strike is not None and 75 <= f-self.strike <= 195
                and SwordRiver.ready(s, c, m)):
            self.river = SwordRiver(f, s["players"][1])
        if self.river is not None:
            return self.river.poll(f, s, c, m)
        if self.done:
            return
        if not hasattr(self, "stages"):
            # Legacy mid-fight snapshots lack event history. Never repeat the book or a cast.
            if self.start is not None:
                return self._stop()
            self.__init__()
        if self.start is None:
            if not _opening(s, c, m):
                return
            self.start = f
            self.sword = s["players"][1].get("weapon_id_hint") == _SWORD
            self.early = self.sword or s.get("section_signal") == 5
            self.initial = s["players"][1]["gauge_full"]
            if not (bag(s["players"][2]) or {}).get(_BOOK):
                self.opening_item = _DRAGON
        elif (self.last != f-1 and not (self.last == f-2 and self.sword_cover is not None
                                       and self.sword_cover.after_militia(s))
              or f-self.start > 6600
              or self.deadline is not None and f > self.deadline):
            return self._stop()
        self.last = f
        age = f-self.start
        foe, a, b = m[28], m[36], m[37]
        x, y = foe["world_x"], foe["world_y"]
        mode, height = foe["mode"], foe["vertical_offset"]
        players = s.get("players") or {}
        one, two = players.get(1, {}), players.get(2, {})
        if age < 12:
            return (0, 0), "孙权刚登场，先松开方向，等他靠近"
        if age == 12 and not (_ground(a) and _ground(b) and one.get("gauge_full")
                              and two.get("gauge_full") and _ground(foe)
                              and 30 <= x-a["world_x"] <= 130 and abs(y-a["world_y"]) <= 55):
            return self._stop()
        if age < 18:
            return (motion_key("82B", RIGHT, age-12), 0), "普通孔明开八阵图控孙权"
        if self.lift is None:
            if mode != 12:
                if age > 60:
                    return self._stop()
                return (0, 0), "等孙权实际浮起"
            self.lift = f
            count = (bag(two) or {}).get(self.opening_item, 0)
            if (count < 1 or not two.get("gauge_full") or one.get("gauge_full") is None
                    or one["gauge_full"] >= self.initial):
                return self._stop()
            self.book = _Seal(f, self.opening_item, count, once=True)
        if self.tap is None:
            if (mode != 12 or f-self.lift > 260 or a["mode"] == 8 or b["mode"] == 8):
                if two.get("open_panel") == "items":
                    self.done = True
                    return (0, C), "浮空已结束，收起道具盘"
                return self._stop()
            reach = 36 if self.opening_item == _DRAGON else 40 if self.covered else 44
            first = _align(a, x-reach, y) if f-self.lift > 40 else 0
            if not self.book.done:
                second = self.book.poll(f, s, 2, two, b)
                if self.opening_item == _DRAGON:
                    return (first, second), "确认孙权浮起，血赵云用一次青龙神器补气"
                return (first, second), "确认孙权浮起，血赵云用一次孙子兵法"
            if not self.paid:
                stock = bag(two)
                if self.book.sent is None or stock is None or stock.get(self.opening_item, 0) >= self.book.count:
                    return self._stop()
                self.paid = True
            second = _align(b, x-(28 if self.covered else 30 if self.early else 39),
                            y-6 if self.sword else y)
            stones = ((s.get("effects") or {}).get("bagua") or {}).get("stone_ticks")
            if (first or second or not _ground(a) or not _ground(b)
                    or not -32 <= height <= -10 or not 0 < (stones or 0) <= 165):
                return (first, second), "两人站孙权左侧，等孙权落回攻击范围"
            self.tap, self.origin, self.health = f, x, c[28]["hp"]
        t = f-self.tap
        if self.launch is None:
            if t > 48:
                return self._stop()
            # At the sword's first contact, a fan-timed jump passes under
            # Sun Quan. Wait until the actual knockback approaches its apex.
            near, far = (60, 75) if self.sword else (24 if self.early else 18, 50)
            if (c[28]["hp"] < self.health and mode == 8 and -95 <= height < 0
                    and near <= x-self.origin <= far and 0 < x-b["world_x"] <= 98
                    and abs(y-b["world_y"]) <= 12 and _ground(b) and two.get("gauge_full")):
                self.launch = f
            else:
                face = RIGHT if self.sword and t < 3 else 0
                name = "赤峰剑" if self.sword else "天罡劈水扇"
                return (RIGHT | A if t < 4 else 0, face), name + "点一下，确认孙权掉血弹飞"
        step = f-self.launch
        if step < 18:
            return (0, motion_key("28B", RIGHT, step) or 0), "血赵云接子龙朱雀，追孙权落点"
        first = RIGHT | (A if step >= 50 and (t+1) % 10 < 4 else 0)
        if t < 112:
            name = "赤峰剑" if self.sword else "天罡劈水扇"
            return (first, 0), "子龙朱雀出招期间，普通孔明用" + name + "补普通攻击"
        if self.strike is None:
            if t > (180 if self.covered else 162) or c[28]["hp"] >= self.health-220 or mode not in (8, 12):
                return self._stop()
            if t >= 144 and 8 <= x-b["world_x"] <= 80 and abs(y-b["world_y"]) <= 13 and _ground(b):
                self.strike = f
            else:
                return (first, 0), "血赵云等孙权落回枪尖，留住最后一格气"
        if self.sword and (self.sword_cover is not None or SwordCover.ready(s, c, m)):
            if self.sword_cover is None:
                self.sword_cover = SwordCover(f)
            move = self.sword_cover.poll(f, s, c, m)
            if move is None:
                return self._stop()
            return move
        if f-self.strike < 74:
            return (first, motion_key("28A", RIGHT, f-self.strike) or 0), "大鹏展翅追孙权落点"
        second = RIGHT | (A if t % 10 < 4 else 0)
        leopards = [m[k] for k in range(29, 35)
                    if c.get(k, {}).get("role") == 69 and c[k].get("hp") and positioned(m.get(k, {}))]
        left = any(h["world_x"] < a["world_x"] for h in leopards)
        if self.sword and left and self.withdraw is None and SwordReturn.ready(s, c, m):
            if not _ground(a) or height >= 0:
                # Keep the attack direction until the sword is retracting.
                if (t+1) % 10 < 8:
                    return (first, second), "孙权起身，等他向左跃起再截击"
                return (LEFT, LEFT), "赤峰剑收招，两人转身迎向孙权"
            self.sword_cover = SwordReturn(f)
            return self.sword_cover.poll(f, s, c, m)
        if self.withdraw is None:
            if (t >= 316 and x >= 1855 and mode == 8 and not height and y >= 234
                    and left):
                self.withdraw = f
            elif t > 345:
                return self._stop()
            else:
                return (first, second), "孙权退到门边，保持距离压制"
        if f-self.withdraw < 75:
            return (UP | LEFT, UP | LEFT), "孙权右下起身前，双人往左上避开冲锋"
        if self.covered:
            return self._restore(f, s, c, m, leopards)
        if self.early:
            return self._upper_lane(f, s, c, m, leopards)
        if self.lower is None:
            # Finish the current alternating attack. One more pair of hits if a leopard stayed left.
            press = f-self.withdraw-75
            if (press % 10 == 9 and mode == 8 and x < a["world_x"]-100
                    and y <= 190 and c[28]["hp"] <= 790):
                if left and not self.linger:
                    self.linger = True
                else:
                    self.lower = f
            if self.lower is None:
                if press > 355:
                    return self._stop()
                pair = tuple(LEFT | (A if (f-self.withdraw+5*j) % 10 < 4 else 0) for j in range(2))
                return pair, "先清上路的豹，再前后交错打回身的孙权"
        offset = f-self.lower
        if offset < 95:
            return (DOWN, DOWN), "孙权退到左侧，沿纵向移到下线避开回冲"
        second = LEFT | (A if (offset+5) % 10 < 4 else 0)
        if self.summon is None:
            reserve = (bag(one) or {}).get("0x0230")
            if not reserve or not _ground(a) or y >= a["world_y"]-28 or x >= a["world_x"]-145:
                return self._stop()
            self.summon = _Seal(f, "0x0230", reserve, once=True)
        if not self.summon.done:
            first = self.summon.poll(f, s, 1, one, a)
            return (first, second), "孙权在上路，孔明选夏侯惇令，血赵云守下路"
        if self.roll is None:
            if self.summon.sent is None or offset > 235:
                return self._stop()
            if c[36]["role"] != 29 or not _ground(a):
                return (0, second), "等夏侯惇登场，避免重复使用令牌"
            self.roll = f
        r = f-self.roll
        if r < 66:
            return (motion_key("28B", RIGHT, r) or 0, second), "夏侯惇向右滚出孙权冲刺线，血赵云接回身"
        if self.linger:
            closing = (mode == 2 and x <= b["world_x"]-90 and y >= 219 and c[28]["hp"] <= 735)
            if self._ready(f, "closing", closing, 560):
                t = f-self.stages["closing"]
                stagger = (mode == 8 and c[28]["hp"] < 730 and y >= 223 and x <= b["world_x"]-90
                           and a["world_x"] <= b["world_x"]+8)
                if not self._ready(f, "stagger", stagger, 110):
                    pair = tuple(LEFT | (A if (t+5*j) % 10 < 4 else 0) for j in range(2))
                    return pair, "孙权正向下路逼近，两人错开普攻"
                return self._lower_line(f, s, c, m, leopards)
            return (LEFT | (A if r % 10 < 4 else 0), second), "夏侯惇守下路，等孙权向血赵云回冲"
        if self.turn is None and mode == 8 and x < b["world_x"] and y >= 224 and c[28]["hp"] <= 690:
            self.turn = f
        if self.turn is None or f == self.turn:
            if offset > 750:
                return self._stop()
            return (LEFT | (A if r % 10 < 4 else 0), second), "夏侯惇压住下路，血赵云用长枪守住孙权落地"
        d = f-self.turn-1
        if self.north is None and mode == 8 and x <= 1270 and y >= 224:
            self.north = f
        if self.north is None:
            if d > 105:
                return self._stop()
            return tuple(LEFT | (A if (d+5*j) % 10 < 4 else 0) for j in range(2)), "背靠下线，压住孙权起身"
        if f-self.north < 90:
            return (UP, UP), "孙权从左侧再突进，两人移到上路"
        if (self.split is None and mode == 8 and x <= 1080 and y < 188
                and any(h["mode"] == 1 and h["world_y"] >= 235 for h in leopards)):
            self.split = f
        if self.split is None:
            if d > 580:
                return self._stop()
            return tuple(LEFT | (A if (d+5*j) % 10 < 4 else 0) for j in range(2)), "截住孙权上行，留出回身距离"
        t = f-self.split
        first = RIGHT | DOWN if t < 120 else LEFT | (A if t % 10 < 4 else 0)
        second = DOWN if t < 94 else LEFT | (A if (t+5) % 10 < 4 else 0)
        ax, bx = a["world_x"], b["world_x"]
        hp = c[28]["hp"]
        approach = (t % 10 == 0 and mode == 2 and ax > bx+200 and bx-65 < x < bx
                    and y >= 180 and a["world_y"] >= 233)
        if not self._ready(f, "approach", approach, 350):
            return (first, second), "孙权被击出左侧，夏侯惇走右下，血赵云回身截豹"
        pushed = (t % 10 == 0 and mode == 8 and hp <= 550 and x >= ax-35 and y >= 225 and height < 0)
        if not self._ready(f, "pushed", pushed, 245):
            return (first, RIGHT | (A if (t+5) % 10 < 4 else 0)), "看孙权下行，血赵云转向右侧，与夏侯惇夹击"
        j = f-self.stages["pushed"]
        right = tuple(RIGHT | (A if (j+5*i) % 10 < 4 else 0) for i in range(2))
        above = a["world_y"] <= 178 and _ground(a) and mode == 3 and x > ax
        if not self._ready(f, "above", above, 98):
            return (UP, right[1]), "孙权被击退至右侧，夏侯惇上移牵制豹，血赵云守下路"
        back = (j % 10 == 5 and c[36]["role"] == 5 and hp <= 490 and mode == 8 and x > bx
                and any(h["world_x"] <= ax-80 for h in leopards))
        if not self._ready(f, "back", back, 530):
            return right, "两席上下分开，血赵云对准孙权返身蓄势"
        clear = (j % 10 == 5 and not leopards and hp <= 360 and mode == 8 and x > ax+45
                 and c[36]["role"] == 5 and one.get("gauge_full"))
        if not self._ready(f, "clear", clear, 795):
            return (LEFT | (A if j % 10 < 4 else 0), right[1]), "退将后天罡劈水扇转身清豹，血赵云保持长枪封下线"
        return self._finish(f, s, c, m, right[1])

    def _finish(self, f, s, c, m, poke):
        foe, a, b = m[28], m[36], m[37]
        x, y = foe["world_x"], foe["world_y"]
        mode, height = foe["mode"], foe["vertical_offset"]
        players = s.get("players") or {}
        p, q = players.get(1, {}), players.get(2, {})
        if self.rest is None:
            self.rest = f
        if self.last_cast is None:
            if f-self.rest > 360:
                return self._stop()
            if (f-self.rest >= 195 and c[36]["role"] == 5 and _ground(a)
                    and p.get("gauge_full") and q.get("gauge_full") and mode in (2, 8)
                    and y >= 238 and b["world_x"] < x < a["world_x"] and c[28]["hp"] <= 330):
                self.last_cast = f
            else:
                return (0, poke), "等孙权回冲，血赵云守下线，孔明收扇准备接力"
        t = f-self.last_cast
        if self.floating is None:
            if t > 112:
                return self._stop()
            if mode != 12:
                return (motion_key("82B", RIGHT, t) or 0, poke), "枪尖已截住回冲，普通孔明再开八阵图"
            self.floating = f
        if self.touched is None:
            elapsed = f-self.floating
            if elapsed > 280:
                return self._stop()
            first = _align(a, x-36, y) if elapsed > 41 else 0
            second = _align(b, x-41, y)
            if (first or second or not _ground(a) or not _ground(b)
                    or elapsed < 183 or not -28 <= height <= -12 or mode != 12):
                return (first, second), "等孙权再次浮起，冰扇与长枪贴到同一脚线"
            self.touched, self.ref, self.life = f, x, c[28]["hp"]
        delay = f-self.touched
        if self.swoop is None:
            if delay > 45:
                return self._stop()
            if (c[28]["hp"] < self.life and mode == 8 and -92 <= height < 0
                    and 21 <= abs(x-self.ref) <= 52 and _ground(b) and q.get("gauge_full")):
                self.swoop = f
            else:
                return (RIGHT | A if delay < 4 else 0, 0), "天罡劈水扇先发，确认孙权掉血和弹飞方向"
        elapsed = f-self.swoop
        if elapsed > 120:
            return self._stop()
        first = RIGHT if elapsed >= 18 else 0
        if elapsed >= 50 and (delay+1) % 10 < 4:
            first |= A
        return (first, motion_key("28B", RIGHT, elapsed) or 0), "血赵云用子龙朱雀收尾，孔明错开放招位置"

    def _lower_line(self, f, s, c, m, leopards):
        foe, a, b = m[28], m[36], m[37]
        x, y, mode, hp = foe["world_x"], foe["world_y"], foe["mode"], c[28]["hp"]
        ax, ay, bx, by = a["world_x"], a["world_y"], b["world_x"], b["world_y"]
        t = f-self.stages["stagger"]
        ready = (t >= 94 and mode == 3 and hp < 710 and y >= 230 and _ground(a) and _ground(b))
        if not self._ready(f, "brace", ready, 138):
            return (DOWN, DOWN), "孙权停在下线，贴下沿松攻击再迎击"
        pair = tuple(LEFT | (A if (t+5*j) % 10 < 4 else 0) for j in range(2))
        hurt = (t % 10 == 0 and mode == 8 and hp <= 630 and y > 220 and x < bx and a["mode"] == 8)
        if not self._ready(f, "hurt", hurt, 365) or f-self.stages["hurt"] < 10:
            return pair, "守住下路，打孙权再起步时的停顿"
        if not self._ready(f, "high", hp <= 620 and x < bx and by <= 172 and leopards, 112):
            return (pair[0], UP), "孙权受击后退，血赵云向上避开扑来的豹"
        tossed = (t % 10 == 5 and hp <= 550 and mode == 8 and x <= ax-290
                  and any(h["mode"] == 8 for h in leopards))
        if not self._ready(f, "tossed", tossed, 465):
            return pair, "夏侯惇打下路，血赵云守上路"
        over = ay < 204 and y > 215 and not leopards and mode == 3 and ax-bx >= 296
        if not self._ready(f, "over", over, 118):
            return (RIGHT | UP, pair[1]), "等豹到枪尖，夏侯惇从右侧上移避开孙权"
        tap = A if (f-self.stages["tossed"]) % 10 < 4 else 0
        first, second = LEFT | tap, RIGHT | tap
        rising = mode == 2 and bx < x < ax and y <= 237 and ax-x < 200
        if not self._ready(f, "rising", rising, 176):
            return (first, pair[1]), "从两侧截住孙权上行"
        gauge = (s.get("players") or {}).get(2, {}).get("gauge_full") or 0
        if self.flank is None:
            if gauge < 2 or hp >= 580:
                return self._stop()
            aligned = _ground(b) and mode == 2 and 0 < x-bx <= 215 and 0 < y-by <= 50
            if not self._ready(f, "aligned", aligned, 35):
                return (first, RIGHT), "血赵云回身，与进入上路的孙权留一枪距离"
            self.flank = f
        if f-self.flank < 75:
            return (first, motion_key("28B", RIGHT, f-self.flank) or 0), "血赵云从左侧出子龙朱雀，阻断孙权上行"
        pushed = ((f-self.flank) % 10 == 9 and hp <= 425 and x > bx+150
                  and bx-ax >= 140 and mode == 8 and y >= 215 and not foe["vertical_offset"])
        if not self._ready(f, "separate", pushed, 385):
            return (first, second), "追子龙朱雀落点，长枪压住右侧，孔明留左路"
        split = f-self.stages["separate"]
        front = RIGHT | (A if split % 10 < 4 else 0)
        back = (split % 10 == 1 and y >= 241 and 0 < x-ax <= 136 and hp <= 380 and mode == 2
                and a["mode"] == b["mode"] == 3)
        if not self._ready(f, "returning", back, 525):
            return (DOWN if split < 78 else front, (UP | LEFT) if split < 68 else front), "避开孙权返身，血赵云左上拉开距离，孔明去下路"
        same = hp <= 300 and mode == 2 and bx < x < ax and y <= 222 and ay < 188
        if not self._ready(f, "pinch", same, 633):
            first = UP if f-self.stages["returning"] < 83 else front
            return (first, LEFT | (A if split % 10 < 4 else 0)), "上移避开孙权的水平攻击，两人背靠背拦截"
        pinch = f-self.stages["pinch"]
        hold = A if (pinch+6) % 10 < 4 else 0
        if self.rush is None:
            if gauge < 2 or hp > 300:
                return self._stop()
            lane = mode == 2 and bx < x < ax and 0 <= y-by <= 42 and _ground(b)
            if not self._ready(f, "lane", lane, 32):
                return (LEFT | hold, RIGHT), "孙权回跑，两人从左右包夹"
            self.rush = f
        if f-self.rush < 77:
            return (LEFT | hold, motion_key("46B", RIGHT, f-self.rush) or 0), "血赵云用猛龙出闸拦孙权，留一格气"
        flank = (pinch % 10 == 0 and hp < 220 and bx < x < ax and mode == 8
                 and not foe["vertical_offset"] and any(h["world_x"] < x for h in leopards))
        if not self._ready(f, "retreat", flank, 280):
            return (LEFT | hold, RIGHT | hold), "两边压制孙权起身"
        retreat = f-self.stages["retreat"]
        nearing = (retreat % 10 == 0 and mode == 2 and y < 190 and 0 < x-bx <= 50
                   and any(h["world_y"] < 200 for h in leopards))
        if not self._ready(f, "counter", nearing, 441):
            return (DOWN if retreat < 69 else LEFT | (A if (retreat+1) % 10 < 4 else 0),
                    RIGHT | DOWN if retreat < 57 else LEFT | hold), "孙权起身前先走下线，两人相隔一条脚线"
        counter = f-self.stages["counter"]
        attack = LEFT | (A if (counter+6) % 10 < 4 else 0)
        clear = (counter % 10 == 0 and hp < 140 and mode == 8 and x < ax-100
                 and any(h["world_x"] > bx for h in leopards))
        if not self._ready(f, "clear", clear, 221):
            return (attack, attack), "枪扇向左合击，阻截孙权从上方压近"
        high = (f-self.stages["clear"] >= 76 and max(ay, by) < 180 and mode == 3 and _ground(a) and _ground(b))
        if not self._ready(f, "counter_high", high, 107):
            return (UP, UP), "孙权被打退，趁豹还在右侧上移躲开回冲"
        closer = (counter % 10 == 6 and mode == 3 and hp <= 80 and 120 <= ax-x <= 200
                  and any(h["mode"] == 8 for h in leopards))
        if not self._ready(f, "closer", closer, 452):
            return (attack, attack), "守住上沿，拦截孙权和绕回来的豹"
        separated = (f-self.stages["closer"] >= 75 and ay >= 244 and _ground(a) and hp < 115 and mode == 8 and x < bx)
        if not self._ready(f, "low", separated, 106):
            return (DOWN, attack), "孙权余血很少，孔明向下错线，血赵云留在上沿"
        if f-self.stages["low"] > 690 or hp > 115:
            return self._stop()
        return (attack, attack), "两人分线收尾，孙权退场后让出拾取"

    def _upper_lane(self, f, s, c, m, leopards):
        """Intercept the leopard and Sun Quan together, then cover his get-up."""
        foe, a, b = m[28], m[36], m[37]
        x, y = foe["world_x"], foe["world_y"]
        ax, ay = a["world_x"], a["world_y"]
        bx, by = b["world_x"], b["world_y"]
        hp = c[28]["hp"]
        gauge = (s.get("players") or {}).get(2, {}).get("gauge_full") or 0
        near = (hp <= 650 and _ground(foe) and ax < x <= ax+38 and bx-140 <= x < bx
                and 0 <= y-ay <= 50 and any(x < h["world_x"] <= bx for h in leopards))
        if not self._ready(f, "near", near, 345):
            pair = tuple(LEFT | (A if (f-self.withdraw+5*j) % 10 < 4 else 0) for j in range(2))
            return pair, "上沿错开攻击，等孙权和豹一起逼近"
        t = f-self.stages["near"]
        front = RIGHT if x > ax else LEFT
        first = front | (A if t % 10 < 4 else 0)
        if abs(y-ay) > 14:
            first = DOWN if y > ay else UP
        if self.fire is None:
            if gauge < 2 or t > 32 or not leopards:
                return self._stop()
            if not (_ground(b) and abs(y-by) <= 34 and 0 < bx-x <= 140):
                return (first, (DOWN if y > by else UP) | (LEFT if bx-x > 85 else 0)), "普通孔明贴近孙权，血赵云从右侧找射线"
            self.fire = f
        shot = f-self.fire
        if shot < 145:
            return (first, motion_key("41236B", LEFT, shot) or 0), "血赵云向左放火弓阵，普通孔明补扇击清豹"
        pushed = (t % 10 == 0 and not leopards and hp <= 520 and foe["mode"] == 8
                  and 0 < ax-x <= 42 and 0 < bx-x <= 210 and _ground(a))
        if not self._ready(f, "pushed", pushed, 150):
            return (first, (RIGHT if bx < x else LEFT) | (A if shot % 10 < 4 else 0)), "孙权被击退，双人补普通攻击"
        delay = f-self.stages["pushed"]
        if self.chase is None:
            if gauge < 2 or delay > 80:
                return self._stop()
            if not (t % 10 == 0 and foe["mode"] == 3 and _ground(a) and _ground(b)
                    and 0 < ax-x <= 36 and 0 < bx-x <= 210 and abs(y-by) < 12):
                return (first, 0), "血赵云停枪等孙权起身"
            self.chase = f
        step = f-self.chase
        if step < 142:
            return (first, motion_key("46B", LEFT, step) or 0), "血赵云用猛龙出闸截住孙权起身"
        second = (RIGHT if bx < x else LEFT) | (A if step % 10 < 4 else 0)

        crossed = x >= 1020 and hp <= 420 and y > 213 and foe["mode"] in (1, 2, 3, 6)
        if not self._ready(f, "crossed", crossed, 355):
            return (first, second), "压住左侧，等孙权向下换线"
        second = (RIGHT if x > bx else LEFT) | (A if (t+3) % 10 < 4 else 0)
        if abs(y-by) > 10:
            second = DOWN if y > by else UP
        together = (_ground(a) and hp <= 210 and foe["mode"] == 8 and x < ax-440
                    and ay >= 228 and by >= 228 and ax <= bx)
        if not self._ready(f, "together", together, 1290):
            return (first, second), "两侧跟进，扇和枪交错压住孙权起身"
        pull = f-self.stages["together"]
        if pull < 60:
            return (UP, LEFT | UP), "孙权从左侧回冲，分开向上让出下路"
        if pull > 1510:
            return self._stop()
        returning = hp <= 150 or (x > bx and ax-bx > 100 and hp <= 180)
        if not self._ready(f, "back", returning, 280):
            first = front | (A if t % 10 < 4 else 0)
            return (first, second), "普通孔明守上路，血赵云从下路截住孙权"
        return (first, second), "两人按孙权脚线错开追击，退场后让出拾取"

    def _restore(self, f, s, c, m, leopards):
        foe, a, b = m[28], m[36], m[37]
        x, y, mode = foe["world_x"], foe["world_y"], foe["mode"]
        ax, ay = a["world_x"], a["world_y"]
        bx, by = b["world_x"], b["world_y"]
        hp = c[28]["hp"]
        close = (not leopards and mode == 2 and hp < 675 and 0 < x-ax <= 220
                 and x > bx and y-ay >= 44 and max(ay, by) <= 180)
        if not self._ready(f, "free", close, 360):
            return tuple(LEFT | (A if (f-self.withdraw+5*j) % 10 < 4 else 0) for j in range(2)), "两席上移截住回头豹，避开孙权下路反击"
        t = f-self.stages["free"]
        first = (RIGHT if x >= ax else LEFT) | (A if t % 10 < 4 else 0)
        players = s.get("players") or {}
        one, two = players.get(1, {}), players.get(2, {})
        second = (RIGHT if x >= bx else LEFT) | (A if (t+5) % 10 < 4 else 0)
        if self.dragon is None:
            opening = (t % 10 == 0 and hp <= 600 and mode == 8 and ax-x >= 215 and _ground(a))
            if not self._ready(f, "safe", opening, 375):
                return (first, second), "普通孔明转身挡住上路，血赵云保持枪距"
            if ((bag(two) or {}).get("0x0212") != 1 or one.get("gauge_full") != 0
                    or two.get("gauge_full") not in (0, 1)):
                return self._stop()
            self.dragon = _Seal(f, "0x0212", 1, once=True)
        if not self.dragon.done:
            return (first, self.dragon.poll(f, s, 2, two, b)), "孙权被击出左侧，血赵云趁空当用青龙神器"
        if self.dragon.sent is None:
            return self._stop()
        active = ((s.get("effects") or {}).get("artifact_counters") or {}).get("0x0212")
        if self.last_cast is None:
            ready = (active and one.get("gauge_full") == two.get("gauge_full") == 5 and _ground(a)
                     and _ground(b) and 0 < x-ax <= 150 and abs(y-ay) < 62 and _ground(foe))
            if not self._ready(f, "dragon", ready, 320):
                return (first, 0), "等两席气量恢复，孙权回冲进入八阵图范围"
            self.last_cast = f
        if not active:
            return self._stop()
        age = f-self.last_cast
        if self.floating is None:
            if age > 65:
                return self._stop()
            if mode != 12 or age < 6:
                return (motion_key("82B", RIGHT, age) or 0, 0), "青龙神器生效后，普通孔明用八阵图拦截孙权"
            self.floating = f
            return (0, 0), "孙权浮起，等两席收招"
        if self.touched is None:
            wait = f-self.floating
            if mode != 12 or wait > 265:
                return self._stop()
            first = _align(a, x-44, y) if wait > 40 else 0
            second = _align(b, x-30, y) if wait > 40 else 0
            if first or second or not (_ground(a) and _ground(b)) or wait < 137 or not -32 <= foe["vertical_offset"] <= -10:
                return (first, second), "贴着孙权左侧等他降到扇面"
            self.touched, self.origin, self.health = f, x, hp
        hit = f-self.touched
        if self.swoop is None:
            if hit > 48:
                return self._stop()
            if not (hp < self.health and mode == 8 and 24 <= x-self.origin <= 50 and _ground(b)
                    and 0 < x-bx <= 98 and abs(y-by) <= 12 and two.get("gauge_full")):
                return (RIGHT | A if hit < 4 else 0, 0), "扇面点一次，确认孙权扣血向右弹开"
            self.swoop = f
        off = f-self.swoop
        first = 0 if off < 18 else RIGHT | (A if off >= 50 and (hit+1) % 10 < 4 else 0)
        second = motion_key("28B", RIGHT, off) or 0
        if off >= 144:
            second = RIGHT | (A if hit % 10 < 4 else 0)
        stagger = hp <= 95 and mode == 8 and foe["vertical_offset"] < 0 and _ground(b)
        if not self._ready(f, "toss", stagger, 217) or f-self.stages["toss"] < 2:
            return (first, second), "子龙朱雀命中时，普通孔明继续用天罡劈水扇补击"
        turn = (mode == 3 and _ground(a) and _ground(b) and x-bx >= 455 and y-by > 60)
        if not self._ready(f, "turn", turn, 262):
            return (LEFT | UP, LEFT | UP), "孙权被击退，两人向左上引开回冲"
        counter = f-self.stages["toss"]-2
        if self.flank is None:
            if not two.get("gauge_full"):
                return self._stop()
            close = mode == 2 and 0 < x-bx <= 40 and 0 < y-by <= 45 and _ground(b)
            if not self._ready(f, "against", close, 158):
                return (RIGHT, RIGHT), "两人沿上侧回身，等孙权向血赵云枪尖靠近"
            self.flank = f
        if f-self.flank > 160:
            return self._stop()
        first = (RIGHT if x > ax else LEFT) | (A if counter % 10 < 4 else 0)
        second = motion_key("28B", RIGHT, f-self.flank)
        if second is None:
            second = (RIGHT if x > bx else LEFT) | (A if (counter+5) % 10 < 4 else 0)
        return (first, second), "子龙朱雀迎击孙权，天罡劈水扇补普通攻击"
