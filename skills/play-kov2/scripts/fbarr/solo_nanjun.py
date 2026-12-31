"""Wu palace. The turtle room and first player's exchange also serve a pair."""
if __package__:
    from . import live_items as items, live_weapon_policy as weapons, reactions
    from .live_throw import bag
    from .pgm import A, B, C, D, LEFT, RIGHT, UP, DOWN
else:
    import live_items as items
    import live_weapon_policy as weapons
    import reactions
    from live_throw import bag
    from pgm import A, B, C, D, LEFT, RIGHT, UP, DOWN


ICE, SWORD, FAN, RED = "0x024D", "0x0248", "0x024C", "0x0262"
# Player feet, not click positions. Stand below the two fixed wooden boxes.
STRIKES = {"first": (214, 195, LEFT), "lower_left": (168, 236, LEFT),
           "upper_right": (329, 199, RIGHT), "third": (206, 211, LEFT),
           "center": (310, 202, LEFT)}


def walk(x, y, tx, ty, rx=3, ry=3):
    return ((LEFT if x > tx+rx else RIGHT if x < tx-rx else 0)
            | (UP if y > ty+ry else DOWN if y < ty-ry else 0))


def count(p, item):
    return items.quantity(p, item) if p.get("item_candidates") else 0


def _has_red(p):
    return p.get("weapon_id_hint") == RED or bool(count(p, RED))


def _solo_weapon(s, role, p, weapon):
    return (p.get("weapon_id_hint") == weapon
            and set(s.get("players") or {}) == {1} and p.get("lives_with_current")
            and not p.get("form_hint") and not p.get("open_panel")
            and reactions.identified_players(s).get(1, (None, -1))[1] == role)


def _fire_archer(s, role, p):
    return role == 3 and _solo_weapon(s, role, p, "0x0246")


def _spear_corridor(s, role, p, mode):
    # Regular Sun Quan meets Huang Gai alone on the right in N. In R,
    # Lü Meng can join him. Take the visible upper door with the spear.
    return (role == 20 or (role == 9 and mode == "R")) and _solo_weapon(s, role, p, "0x0254")


class Select:
    """Move the wheel only while the original quantity is still present."""

    def __init__(self):
        self.wait = self.attempts = 0

    def choose(self, f, s, p, code, *, expected=1):
        if (type(expected) is not int or expected < 1 or (expected != 1 and code not in (items.WATER, "0x022D"))
                or count(p, code) != expected or self.attempts > 4):
            return
        if f < self.wait:
            return 0
        if items.item_ready(s, 1, code, expected):
            return True
        if p.get("open_panel") == "items":
            row = next((r for r in p.get("panel_slots", ())
                        if r["id"] == code and r["count"] == expected), None)
            if not row:
                return
            self.wait = f+8
            if row.get("selected"):
                return C
            return items.VECTOR.get(str(row.get("direction")))
        if p.get("panel_closed") and not s.get("pause_combat"):
            self.attempts += 1
            self.wait = f+13
            return C
        return 0


class Nanjun:
    leap = None  # Older practice snapshots have not visited the hallway yet.

    def __init__(self):
        self.upper = None
        self.since = self.corner = self.cast = self.entry = None
        self.herb, self.fan = Select(), Select()
        self.facing = self.cleared = self.packed = self.used = self.dropped = None
        self.strike = None
        self.found = set()
        self.follow = self.returned = False

    def _gate(self, s, role, p, x, *, mode="N"):
        camera = s["camera"]
        if self.upper is None:
            if not any((u+camera["x"], v+camera["y"], w, h, color, flip, shape)
                       == (1877, 174, 48, 49, 7, 2, 0x56819A)
                       for u, v, w, h, color, flip, shape in s.get("sprites", ())):
                return
            self.upper = (role in (5, 16) and not _has_red(p)
                          and count(p, items.HERB) == 1
                          and not count(p, ICE) and p.get("weapon_id_hint") != ICE)
        if x < 1900:
            return RIGHT, "走到大殿门口"
        if self.upper:
            return UP, "带薤叶芸香进上方长廊"
        if _fire_archer(s, role, p):
            return UP, "祝融神火弓已在手，从长廊避开右门黄盖"
        if role in (5, 16) and _solo_weapon(s, role, p, "0x0262"):
            return UP, "赤峰剑在手，走长廊避开右门黄盖"
        if _spear_corridor(s, role, p, mode):
            return UP, "持长槊走上廊，避开右门黄盖"
        return UP | RIGHT, "从大殿右门继续"

    def _corridor(self, f, s, c, m, p, x, y):
        if self.upper and _has_red(p) and self.cast is None:
            self.upper = False
        if self.returned or self.used or self.upper is None:
            return RIGHT | UP, "从长廊上侧出门"
        direct = self.upper is False
        if direct and (set(s.get("players") or {}) != {1} or p.get("form_hint")
                       or p.get("open_panel") or not p.get("lives_with_current")
                       or reactions.identified_players(s).get(1, (None, -1))[1] != c[36].get("role")):
            return
        if self.cast is not None:
            if any((w, h, color, flip, shape) == (48, 49, 7, 0, 0x56819A)
                   for u, v, w, h, color, flip, shape in s.get("sprites", ())):
                self.follow = True
            if self.follow:
                return DOWN, "跟随吃草后的龟进入下方密室"
            if f-self.cast > 700 or (s.get("timer_hint") or 99) <= 2:
                return RIGHT | UP, "未见密室入口，及时离场"
            return 0, "等龟吃草，避开拾取键"
        if self.since is None:
            self.since = f
        archer = direct and _fire_archer(s, c[36].get("role"), p)
        snakes = [m[i] for i in range(28, 36) if c.get(i, {}).get("role") == 72
                  and c[i].get("hp") and type(m.get(i, {}).get("world_x")) is int]
        if self.corner is None:
            if x < 972:
                if archer and self.leap is None and x < 781 and y >= 190 and any(
                        0 < t["world_x"]-x < 130 and type(t.get("world_y")) is int
                        and abs(t["world_y"]-y) <= 25 for t in snakes):
                    self.leap = f, c[36]["hp"]
                if archer and self.leap and snakes and self.leap[1] == c[36]["hp"]:
                    # Release horizontal input before B. Forward+B is 突行
                    # and can stop in the middle of the pack instead.
                    age = f-self.leap[0]
                    if 0 <= age < 10:
                        key = DOWN if age < 3 else DOWN | RIGHT if age < 6 else B
                        return key, "向下错开蛇头，松方向起跳"
                side = 0 if (f-self.since) % 46 in (3, 4, 5) else RIGHT
                return side | walk(x, y, x, 225, 0, 1), "沿下方跑到长廊尽头，避开小动物"
            self.corner = f
        if not direct and f-self.corner < 16:
            return (RIGHT if f-self.corner < 6 else 0), "到右墙松手"
        if not direct and self.facing is None:
            val = self.herb.choose(f, s, p, items.HERB)
            if val is None or f-self.corner > 150:
                self.upper = False
                return C if p.get("open_panel") else 0, "无法确认薤叶芸香，放弃投喂"
            if val is not True:
                return val, "核对薤叶芸香所在格"
            self.facing = f
        if direct:
            # The upper edge leads into four snakes. Stay on the lower path
            # and intercept at the right wall without opening the item wheel.
            snakes = [t for t in snakes if 0 <= t["world_x"] <= 1100]
            if not snakes or f-self.corner >= 1700 or s.get("timer_hint") in (0, 1, 2):
                return RIGHT | UP, "沿长廊右墙上行离开"
        if snakes:
            dx = min(x-t["world_x"] for t in snakes)
            if self.strike is None:
                if not direct and dx > 102 and x-min(t["world_x"] for t in snakes) > 148:
                    return 0, "等蛇走近再打，避开龟"
                self.strike = f
            age = f-self.strike
            if archer:
                # Holding a direction while attacking shoots over the snakes.
                # Turn separately and let the normal melee chain finish them.
                if not age or (age >= 32 and age % 46 == 0):
                    return LEFT, "背靠右墙，转身迎蛇"
                if age < 32 and dx > 170:
                    return 0, "等蛇靠近再出刀"
                return A if age % 9 < 4 else 0, "松方向近身普攻清蛇"
            side = LEFT if dx >= -8 or age < 80 else RIGHT
            return side | (A if age and (age-1) % 10 < 5 else 0), "只迎击近身的蛇"
        if self.cleared is None:
            self.cleared = f
        if f-self.cleared < 30:
            return 0, "清蛇后等收招"
        if x < 831 or x > 881 or abs(y-225) > 4:
            return walk(x, y, 857, 225, 14, 4), "为向右投草留出落点"
        if reactions.face_left(s, p):
            return RIGHT, "面右引龟"
        if items.item_ready(s, 1, items.HERB, 1) and m[36].get("mode") == 2:
            self.cast = f
            return B | C, "核对薤叶芸香后向右投出"
        return 0, "核对手中仍为薤叶芸香"

    def _exchange(self, f, s, p):
        hero, hand = p.get("character_id"), p.get("weapon_id_hint")
        stock = bag(p)
        if (hero not in (5, 14) or not p.get("lives_with_current") or p.get("form_hint")
                or _has_red(p) or s.get("enemies") or s.get("edge_attacks") or s.get("hit_lanes")
                or any(q.get("open_panel") for i, q in (s.get("players") or {}).items() if i != 1)):
            return RIGHT, "换装条件已变，保留武器离开"
        if self.packed is None:
            if (not stock or stock.get(ICE) != 1 or hand not in (SWORD, FAN)
                    or weapons.best(hero, hand, stock) != ICE):
                return RIGHT, "无法核对原武器和天罡劈水扇，离开密室"
            self.packed = f
            self.previous_hand, self.owner = hand, (hero, p["lives_with_current"])
            self.before = stock
        old = getattr(self, "previous_hand", None)
        if (not old or self.owner != (hero, p["lives_with_current"])
                or not weapons.discardable(hero, ICE, old)):
            return RIGHT, "无法核对原武器，离开密室"
        if self.used is None:
            if stock != self.before or hand != old:
                return C if p.get("open_panel") == "items" else RIGHT, "换装前背包或手持改变，停止操作"
            if f-self.packed < 7:
                return 0, "确认天罡劈水扇入包"
            val = self.fan.choose(f, s, p, ICE)
            if val is not True:
                if val is None or f-self.packed > 100:
                    return C if p.get("open_panel") else RIGHT, "未确认高亮，保留武器离场"
                return val, "选择天罡劈水扇"
            self.used = f
            return D, "换上天罡劈水扇"
        if f-self.used < 36:
            return 0, "确认天罡劈水扇换手"
        after = {k: n for k, n in self.before.items() if k != ICE}
        name = "五火神焰扇" if old == FAN else "长剑"
        if self.dropped is None:
            if hand == ICE and stock == {**after, old: 1} and items.item_ready(s, 1, old, 1):
                self.dropped = f
                return B | C, "确认天罡劈水扇在手，丢出" + name
            if f - self.used < 56:
                return 0, "复核天罡劈水扇与旧武器高亮"
            return RIGHT, "未确认换装或原格高亮，保留武器离开"
        if hand in (None, ICE) and stock == after:
            # The hidden strategist shares an appearance with his original
            # sword once the other fan leaves. Confirm the bag separately.
            if getattr(self, "discarded", None) is None:
                self.discarded = f
            suffix = "带天罡劈水扇离开" if hand == ICE else "手持待复核"
            return RIGHT, "已确认" + name + "离包，" + suffix
        if f-self.dropped < 21:
            return 0, "等" + name + "离包"
        return RIGHT, "未确认旧武器离包，不重复投掷"

    def _boxes(self, f, s, p, x, y):
        if self.entry is None:
            self.entry = f
        self.returned = True
        if _has_red(p):
            return RIGHT, "已取得赤峰剑，离开密室"
        if count(p, ICE) == 1 or self.used is not None:
            return self._exchange(f, s, p)
        if p.get("weapon_id_hint") == ICE:
            return RIGHT, "已持天罡劈水扇，离开密室"
        camera = s["camera"]
        for obj in s.get("drops", ()):
            if obj.get("item_id") == ICE:
                # Accept only a hand that _exchange can verify and release.
                # A cross-route save can show 巫羽 even though this is Wu.
                hand = p.get("weapon_id_hint")
                if hand not in (SWORD, FAN) or not weapons.pickup(p.get("character_id"), hand, bag(p), ICE):
                    return RIGHT, "无法为天罡劈水扇留出武器格，离开密室"
                key = walk(x, y, obj["center_x"]+camera["x"], obj["lane_y"]+camera["y"], 13, 6)
                return key or (A if f % 9 < 4 else 0), "拾取天罡劈水扇"
        if f-self.entry > 2150 or "center" in self.found and f-self.entry > 1800:
            return RIGHT, "未确认专武，离开吊箱密室"
        live = {b["source"] for b in s.get("chests", ()) if b.get("style") == "iron"}
        target = next((n for n in STRIKES if n in live), None)
        if target:
            self.found.add(target)
            tx, ty, side = STRIKES[target]
            center = target == "center"
            key = walk(x, y, tx, ty, 15 if center else 5, 3 if center else 1)
            left = reactions.face_left(s, p)
            if center and 290 <= x <= 325 and 196 <= y <= 207 and left:
                key = 0
            if not key:
                key = side if bool(left) != (side == LEFT) else A if f % 8 < 5 else 0
            return key, "只打落稳的铁箱，留住相邻木箱"
        if "third" in self.found:
            key = walk(x, y, 257, 201, 5, 5)
            if "center" in self.found:
                return 0, "等中央铁箱掉落"
            return key or (DOWN | B if f % 24 < 4 else 0), "中央石板下跳，检查吊箱"
        if "upper_right" in self.found:
            tx, ty = 195, 205
        elif "lower_left" in self.found:
            tx, ty = 335, 185
        elif "first" in self.found:
            tx, ty = 160, 231
        else:
            tx, ty = 216, 195
        return walk(x, y, tx, ty, 5, 4), "等下一批吊箱，避开木箱"

    def _stairs(self, f, s, c, m, p, x, y):
        """At the lower lion, pressing right and jumping can leave the feet stuck."""
        me = m.get(36) or {}
        cam = s["camera"].get("x")
        section = s.get("section_signal")
        paired = (section in (4, 5) and not s.get("drops") and not p.get("pose_hint")
                  and type(cam) is int and type(s["camera"].get("y")) is int
                  and any((sx + cam, sy + s["camera"]["y"], w, h, pal, flip, tag)
                          == (1567, 144, 208, 38, 17, 1, 0x547BDD)
                          for sx, sy, w, h, pal, flip, tag in s.get("sprites", ())))
        if (not (section == 6 or paired) or set(s.get("players") or {}) != {1}
                or any(s.get(k) for k in ("enemies", "edge_attacks", "hit_lanes", "boss",
                                         "second_boss", "pause_combat"))
                or any(c.get(i, {}).get("hp") for i in range(28, 36))
                or p.get("open_panel") or p.get("form_hint") or me.get("mode") != 2
                or me.get("vertical_offset") != 0 or type(cam) is not int or x-cam < 400
                or not 1750 <= x < 1830 or not 197 <= y < 226):
            self.stairs = None
            return
        previous, since, position, opened, shifting = getattr(self, "stairs", None) or (
            None, f, None, False, None)
        # The lower stair can stay in the same place when the section
        # advances. The exit arrow and time spent waiting belong to the
        # current section. Carrying them over can trigger the audience early.
        if previous != f-1 or position[:3] != (x, cam, section):
            since, opened, shifting = f, False, None
        if shifting is None:
            if not position or position[-1] != y:
                since = f
            # The moving right arrow blinks off. Do not move on the stone
            # decoration alone or on a lone marker with no staircase.
            arrow = lion = False
            for sx, sy, w, h, pal, flip, tag in s.get("sprites", ()):
                if sx >= 320 and 110 <= sy < 160 and pal == 7 and flip == 0:
                    arrow |= (w, h, tag) in ((64, 30, 0x56811E), (80, 28, 0x5682B5))
                if (w, h, pal, flip, tag) == (208, 38, 18, 1, 0x547BDD) and sx <= x-cam < sx+w:
                    lion = True
            opened = opened or arrow
            if opened and lion and f-since >= (72 if paired else 36) and y <= 216:
                shifting = f
        self.stairs = f, since, (x, cam, section, y), opened, shifting
        if shifting is not None and f-shifting < 20:
            return DOWN, "南郡石阶前向下错开，再按出口前进"

    def decide(self, f, s, c, m, *, mode="N"):
        p = s.get("players", {}).get(1) or {}
        me, a = m.get(36, {}), c.get(36, {})
        phase = s.get("phase_byte")
        x, y = me.get("world_x"), me.get("world_y")
        if (s.get("chapter_signal") != 7 or phase not in (1, 2, 3, 8) or not p
                or not a.get("hp") or a.get("role") != a.get("form") or s.get("transition")
                or s.get("prompt") or s.get("position_suspended") or not s.get("camera")
                or type(x) is not int or type(y) is not int):
            return
        if phase == 3:
            return self._stairs(f, s, c, m, p, x, y)
        if phase == 1:
            return self._gate(s, a["role"], p, x, mode=mode)
        striking = phase == 2 and self.strike is not None and self.cleared is None
        if (me.get("mode") != 2 or me.get("vertical_offset")) and not p.get("open_panel") and not striking:
            return 0, "等站稳"
        if phase == 2:
            if s["camera"]["x"] > 576 or x > 1050:
                return 0, "等长廊镜头切换"
            return self._corridor(f, s, c, m, p, x, y)
        if s["camera"]["x"] > 98:
            return 0, "等密室镜头切换"
        if a["role"] in (5, 16) and p.get("character_id") in (None, 5 if a["role"] == 5 else 14):
            return self._boxes(f, s, p, x, y)
