"""China 204 N live regression. 1P 普通貂蝉, 2P 普通庞统, through the Xinye exit chest."""
if __package__:
    from .live_armory import BOOK, LORE, held, walk
    from .duo import UNLOCKS
    from .selection import sequence, unlocked
    from . import duo, live_duo, live_items as items, live_pack, xinye
    from .live_water import move
    from .pgm import A, B, DOWN, LEFT, RIGHT, UP
else:
    from live_armory import BOOK, LORE, held, walk
    from duo import UNLOCKS
    from selection import sequence, unlocked
    import duo
    import live_duo
    import live_items as items
    import live_pack
    import xinye
    from live_water import move
    from pgm import A, B, DOWN, LEFT, RIGHT, UP

# The counters interact. Starting with Ma Chao can leave the other two locked.
# Walk 2P to Pang Tong during the first five steps, then keep that seat released.
STEPS = (duo.TITLE + duo.ROSTER + duo.JOIN + sequence(2, partner="pang")
         + ((4, "left"), (20,)) * 2 + ((4,),) + duo.TO_BATTLE)
CHECKS = {
    1856: duo.CHECKS[1856], 1916: duo.CHECKS[1916],
    2234: (0x33de0977, "two-players"),
    2282: (0x20fec06f, "pangtong"), 2330: (0x57e9dba3, "wood"),
    2362: (0x8250d6f3, "mang-zhangfei"), 2410: (0x5f248d89, "elephant"),
    2458: (0xe966094d, "ma-chao"), 2506: (0x64172196, "halberd"),
    2558: (0x53b300c6, "diaochan-pangtong"),
    4479: (0x66a48f5e, "battle"),
}
DAGGER, KNIFE = "0x024F", "0x0253"
WEAPONS = {DAGGER: (1, xinye.DAGGER), KNIFE: (2, xinye.KNIFE)}
HORSE = "0x0220"


def grounded(m):
    return m.get("mode") == 2 and m.get("vertical_offset") == 0


class Regression:
    """Evaluate observations even with --review off. A planned input earns no credit."""

    def __init__(self, route):
        self.route = route
        self.at = {}
        self.previous = None
        self.lit = set()
        self.before_fourth = None
        self.errors = set()
        self.ranking = []
        self.end_hp = {}

    def observe(self, f, s, pilot, keys):
        def mark(name, value):
            if value:
                self.at.setdefault(name, f)

        team = s["players"]
        one, two = team.get(1, {}), team.get(2, {})
        if s.get("chapter") == 1:
            if not s.get("prompt") and any(k & B for k in keys):
                self.errors.add("第一章战斗出现 B 输入")
            mark("2P 神龙古水", held(two, items.WATER))
            mark("1P 夏侯惇令", held(one, items.XIAHOU_SEAL))
            mark("劝降两票", s.get("prompt") == "surrender" and (s.get("choice_marks") or {}).get("B") == 2)
            for site in s.get("fire_sites", ()):
                if site["burning"] and site["point"] in items.FIRE_POINTS.values():
                    self.lit.add(site["point"])
            if len(self.lit) == 4 and "四处起火" not in self.at:
                self.at["四处起火"] = f
                if self.previous and self.previous[0] == f - 1:
                    self.before_fourth = self.previous[1]
                if not self.before_fourth or not 0 < self.before_fourth < 176:
                    self.errors.add("第四处起火前未确认夏侯惇体力低于一半")
            self.previous = f, pilot.xiahou_hp
        if s.get("chapter") != 2:
            return
        phase = s.get("phase_byte")
        mark("屋顶", phase == 4)
        mark("地面武器库", phase == 6 and not s.get("transition")
             and any(p.get("position_valid") for p in team.values()))
        mark("军令状补夏侯惇令至两次", phase == 6 and pilot.refilled is not None
             and held(one, items.XIAHOU_SEAL) and items.quantity(one, items.XIAHOU_SEAL) == 2)
        mark("武器库双龙开口", pilot.opened is not None)
        mark("武器库中央大箱", pilot.vault_box is not None)
        mark("1P 道家密本", phase == 6 and held(one, LORE))
        mark("2P 孙子兵法", phase == 6 and held(two, BOOK))
        mark("2P 薤叶芸香", phase == 5 and held(two, items.HERB))
        mark("三次落地", pilot.jumps.landed == 3)
        mark("屋顶密室", phase == 8)
        mark("龙嘴开启", pilot.dragon_open is not None)
        mark("中央大箱", pilot.central is not None)
        mark("2P 流马", phase == 8 and held(two, HORSE))
        mark("密室清箱", pilot.loot is not None)
        mark("出口木箱出现", phase == 5 and pilot.box_seen)
        mark("1P 薤叶芸香", pilot.herb is not None)
        for code, (seat, name) in WEAPONS.items():
            mark(name + "入包", code in pilot.receipts)
            mark(name + "在手且初始武器离包", seat in pilot.equipped and
                 team.get(seat, {}).get("weapon_id_hint") == code)
        if pilot.finished and one and two:
            self.end_hp = {f"{i}P": pilot.previous_hp.get(i) for i in (1, 2)}
            if not all((v or 0) > 0 for v in self.end_hp.values()):
                self.errors.add("终点未确认双人实血")
            self.ranking = live_pack.rank(team, turtle=True, required=(items.XIAHOU_SEAL,))
            if not (held(one, items.XIAHOU_SEAL) and items.quantity(two, items.WATER) == 1):
                self.errors.add("未保留夏侯惇令和单瓶神龙古水")
            for seat, (_, old, new) in live_pack.UPGRADES.items():
                if seat == 1 and self.route == "armory":
                    continue
                if team[seat].get("weapon_id_hint") != new or items.quantity(team[seat], old):
                    self.errors.add(f"{seat}P 最终手持或初始武器不符")
            if self.route == "roof" and not (held(two, HORSE) and held(one, items.HERB)):
                self.errors.add("未保留流马和薤叶芸香")
            if self.route == "armory" and not held(two, items.HERB):
                self.errors.add("地面路线未保留薤叶芸香")
            if self.route == "armory" and not (held(one, LORE) and held(two, BOOK)
                                               and items.quantity(one, items.XIAHOU_SEAL) == 2):
                self.errors.add("未带出武器库双书和两次夏侯惇令")
            if any(p.get("lives_with_current") != 2 for p in (one, two)):
                self.errors.add("未保住两席初始命数")

    def result(self, unlocks):
        goals = ["2P 神龙古水", "四处起火", "劝降两票", "1P 夏侯惇令"]
        if self.route == "roof":
            goals += ["屋顶", "血匕首入包", "血匕首在手且初始武器离包", "三次落地", "屋顶密室",
                      "龙嘴开启", "中央大箱", "2P 流马", "密室清箱"]
        else:
            goals += ["地面武器库", "军令状补夏侯惇令至两次", "武器库双龙开口",
                      "武器库中央大箱", "1P 道家密本", "2P 孙子兵法", "2P 薤叶芸香"]
        goals += ["巫刀入包", "巫刀在手且初始武器离包"]
        if self.route == "roof":
            goals += ["出口木箱出现", "1P 薤叶芸香"]
        missing = [name for name in UNLOCKS.values() if name not in unlocks]
        missing += [name for name in goals if name not in self.at]
        return dict(passed=not missing and not self.errors and bool(self.ranking),
                    frames={**unlocks, **self.at}, missing=missing, errors=sorted(self.errors),
                    hp_before_fourth=self.before_fourth, final_hp=self.end_hp, bag_priority=self.ranking)


class GroundJumps:
    """Count completed, stationary ground jumps, never B presses or elapsed air time."""

    def __init__(self):
        self.landed = self.stable = 0
        self.last = self.press = None
        self.flying = False
        self.note = ""

    def poll(self, f, m):
        self.note = ""
        if self.last is not None and f != self.last + 1:
            self.__init__()
        self.last = f
        if self.landed == 3:
            return 0  # The scripted fall through the roof is not a fourth jump.
        z = m.get("vertical_offset")
        if not grounded(m):
            self.stable = 0
            if z is not None and z < 0 and self.press is not None and m.get("mode") == 2:
                self.flying = True
            elif z is None or m.get("mode") != 2 or z > 0:
                self.flying = False
                self.press = None
            return 0
        self.stable += 1
        if self.flying:
            self.landed += 1
            self.flying = False
            self.press = None
            self.note = f"普通貂蝉第{self.landed}跳落地"
            return 0
        if self.press is not None:
            if f - self.press < 3:
                return B
            if f - self.press >= 16:
                self.press = None  # Input ignored. Never count it as a landing.
                self.stable = 0
            return 0
        if self.stable >= (3 if self.landed else 9):
            self.press = f
            self.note = f"普通貂蝉在洞口站稳，第{self.landed+1}次原地起跳"
            return B
        return 0


class WeaponPair(live_duo.Controller):
    roster = {1: (6, 6), 2: (7, 8)}
    names = ("普通貂蝉", "普通庞统")
    bottom_grace = 0  # Reacquire the lane immediately for the weapon pickups.
    moves = ("普通貂蝉下前 A", "普通庞统指地成钢")

    def __init__(self, route="roof"):
        super().__init__(route, side="wei", recruit_zhang_he=True)
        self.eagle = self.hole = self.clear = self.cart = None
        self.upper_cart = None
        self.cart_delay = None
        self.cart_behind_fence = False
        self.low_chest_at = None
        self.wood_at = None
        self.chase = self.dismount = self.attack = None
        self.jumps = GroundJumps()
        self.seen_room = False
        self.dodging_entry = False
        self.flanked = False
        self.finished = None
        self.receipts = {}
        self.upgrade = None
        self.equipped = {}
        self.street_at = None
        self.dragon = self.box = self.loot = self.score = None
        self.dragon_open = self.central = self.horse = self.herb = None
        self.box_seen = False
        self.last_offset = None
        self.knocking, self.recent_boxes = {}, {}
        self.last_knock = None

    def _attack(self, f, s, p, i, e, targets, combat=None, motion=None):
        # In the street wave, closing the gap can make Pang Tong walk
        # unguarded through the spears. Cover the left while Diaochan attacks.
        if (i == 2 and s.get("chapter") == 2 and s.get("phase_byte") == 0
                and s.get("section_signal") == 1 and len(targets) >= 4
                and not s.get("boss") and not any(t["is_boss"] for t in targets)):
            self.route_note = "长枪兵夹击，普通庞统向左边走边打"
            return (LEFT if p["center_x"] > 100 else 0) | (A if f % 8 < 4 else 0), "普通庞统掩护左侧"
        return super()._attack(f, s, p, i, e, targets, combat, motion)

    def _xinye(self, f, s, combat, pair, motion=None):
        keys = super()._xinye(f, s, combat, pair, motion)
        if self.roof_at is None or keys is None:
            return keys

        def enter(i):
            # Either seat can arrive first. Use the feet, not a changing sprite
            # width, to stay clear of the wall at the left lip of the alley.
            m = (motion or {}).get(35 + i)
            if (not m or m.get("mode") == 1 or m.get("world_x") is None
                    or not live_duo.alive(i, s["players"].get(i), combat, self.roster)):
                return 0
            dx = 605 - m["world_x"]
            return UP if abs(dx) <= 5 else RIGHT if dx > 0 else LEFT

        return enter(1), enter(2)

    def _pickup(self, f, s, code):
        i, name = WEAPONS[code]
        p = s["players"].get(i)
        drop = next((d for d in s["drops"] if d.get("item_id") == code
                     and d.get("center_x") is not None and d.get("lane_y") is not None), None)
        if not drop or not live_duo.ready(p) or not items.capacity(p, code):
            return self._act(f"等待核对{name}掉落与背包")
        if not items.weapon_room(p, code, first=True):
            return self._act(f"{i}P 核对手持与备用武器格，暂不拾取{name}")
        if self.chase is None:
            self.chase = f
        key = items.pickup(p, drop, (f - self.chase) // 4 + i)
        return self._act(f"{i}P 靠近拾取{name}", key if i == 1 else 0, key if i == 2 else 0)

    def _intercept(self, f, s, m, targets=()):
        if self.eagle is None:
            cx = (s.get("camera") or {}).get("x")
            if cx is None or not grounded(m):
                return
            # Either partner can move the camera. When Pang Tong is ahead,
            # the eagle can reach Diao Chan before the section counter changes.
            bird = max((x + w // 2 for x, y, w, h, pal, flip, shape in s["sprites"]
                        if y < 65 and pal == 25 and not flip and shape >> 16 == 0x54), default=None)
            if bird is None:
                return
            x, y = m["world_x"] - cx, m["world_y"]
            if (s.get("section_signal") == 1 and 388 <= x <= 438 and 146 <= y <= 178):
                if bird > 194:
                    return
                if bird < 172:
                    return self._act("两人停步，等第一只鹰飞近")
            elif targets or not (140 <= y <= 191 and 146 <= x - bird <= 174):
                return
            self.eagle = f
        age = f - self.eagle
        if age > 310:
            self.finished = "第一只鹰已过，未确认普通貂蝉背包中的血匕首"
            return self._act(self.finished)
        if age < 42:
            key = 0
            if age < 10 and m["world_y"] < 186:
                key = DOWN
            elif 10 <= age < 12:
                key = LEFT
            elif 28 <= age < 32 and grounded(m):
                key = B
            elif 38 <= age < 42 and (m.get("vertical_offset") or 0) < 0:
                key = A
            return self._act("普通貂蝉迎第一只鹰起跳攻击，普通庞统让位", key)
        if not grounded(m):
            return self._act("普通貂蝉等落地或收招后取血匕首")
        return self._pickup(f, s, DAGGER)

    def _open_hole(self, f, s, m, partner, targets):
        if self.hole is None:
            if not (targets and grounded(m) and 1100 <= m["world_x"] <= 1400
                    and 145 <= m["world_y"] <= 235 and partner["world_x"] >= 1080):
                return
            self.hole = f
        age = f - self.hole
        if age > 440:
            self.finished = "屋顶未确认进入密室，停止本次双武器练习"
            return self._act(self.finished)
        cover = (RIGHT if partner["world_x"] < 1310 else 0) | (A if age % 8 < 4 else 0)
        dx, dy = 1150 - m["world_x"], 190 - m["world_y"]
        if self.jumps.landed == 3:
            return self._act("已完成三次落地，等屋顶密室切场", 0, cover)
        if abs(dx) > 5 or abs(dy) > 4:
            self.jumps = GroundJumps()
            side = 0 if abs(dx) <= 4 else RIGHT if dx > 0 else LEFT
            step = 0 if abs(dy) <= 3 else DOWN if dy > 0 else UP
            return self._act("普通貂蝉对准屋顶破洞，普通庞统掩护", (side | step) if grounded(m) else 0, cover)
        key = self.jumps.poll(f, m)
        return self._act(self.jumps.note or "洞口等待普通貂蝉站稳", key, cover)

    strict_vault = True

    def _stop(self, message):
        self.finished = message
        return self._act(message)

    def _room(self, f, s, targets, one, two):
        self.seen_room = True
        if targets:
            self.clear = None
            return
        if self.clear is None:
            self.clear = f
        if f - self.clear < 45:
            return
        if f - self.clear > 1100:
            return self._stop("屋顶密室未完成，检查机关、宝箱和流马归属")
        if self.dragon is None:
            keys = walk(one, 147, 160, 2), walk(two, 359, 160, 2)
            if any(keys):
                return self._act("两人上行，分站左右龙头", *keys)
            self.dragon = f
        age = f - self.dragon
        if age < 17:
            return self._act("转向各自龙头", LEFT if age < 3 else 0, RIGHT if age < 3 else 0)
        if self.dragon_open is None:
            # A stray hit during the fight can already have opened either
            # mouth. Check each side independently before every new tap.
            mouths = {shape for _, _, w, h, pal, _, shape in s.get("sprites", ())
                      if pal == 19 and w == 64 and 40 <= h <= 47}
            left, right = 0x7A4171 in mouths, 0x7A5DA5 in mouths
            if not (left and right):
                if age > 322:
                    return self._stop("未确认两侧龙嘴打开，停止敲击")
                beat = (age-17) % 36
                if beat < 4:
                    if not left and 0x7A3AED in mouths:
                        self.last_knock = f
                        return self._act("左侧龙嘴还闭着，普通貂蝉补打", A)
                    if not right and 0x7A5721 in mouths:
                        self.last_knock = f
                        return self._act("右侧龙嘴还闭着，普通庞统补打", 0, A)
                return self._act("分别核对左右龙嘴")
            if age < 221 or (self.last_knock is not None and f-self.last_knock < 52):
                return self._act("左右龙嘴均已打开，等收招")
            self.dragon_open = f
        stage = f - self.dragon_open
        if stage < 286:
            return self._knock(stage, "龙嘴已开，右三左二右一", (2, 2, 2, 1, 1, 2))
        boxes = s.get("chests", ())
        if self.central is None:
            if not any(b["style"] == "large" for b in boxes):
                if stage > 346:
                    return self._stop("未见密室中央大箱")
                return self._act("等中央大箱出现")
            self.central = f
        if self.box is None:
            keys = walk(one, 148, 197), walk(two, 285, 199)
            if any(keys):
                return self._act("普通貂蝉对左上木箱，普通庞统对中央大箱", *keys)
            self.box = f
        age = f - self.box
        if age < 13:
            key = LEFT if age < 3 else 0
            return self._act("两人面向宝箱", key, key)
        if age < 95:
            hit = age < 73 and (age - 13) % 12 < 4
            return self._act("普通貂蝉下加 A 开木箱，普通庞统开大箱取流马",
                             DOWN | A if hit else 0, A if hit else 0)
        if self.horse is None:
            if not held(s["players"][2], HORSE):
                drop = next((d for d in s["drops"] if d.get("item_id") == HORSE), None)
                key = items.pickup(s["players"][2], drop, f // 4) if drop else (A if f % 10 < 4 else 0)
                return self._act("等普通庞统背包确认流马", 0, key)
            self.horse = f
        # A damaged silver chest can blink off for four frames. Keep its
        # own recent observation while the partner attacks another box.
        for box in boxes:
            self.recent_boxes[box["world_x"], box["world_y"]] = f, box
        pending = [box for seen, box in self.recent_boxes.values() if f-seen < 10]
        if pending:
            return self._remaining(f, pending, one, two)
        if self.score is None:
            score = next((d for d in s["drops"] if d.get("kind") == "score"), None)
            if score and f - self.horse < 90:
                k = walk(one, score["center_x"] + s["camera"]["x"], score["lane_y"] + s["camera"]["y"], 3)
                if k:
                    return self._act("普通庞统已取流马，普通貂蝉拾取分数物品", k)
            self.score = f
        if f - self.score < 28:
            return self._act("复核宝箱和流马", A if f - self.score < 4 else 0)
        if self.loot is None:
            keys = walk(one, 236, 214, 5), walk(two, 260, 215, 5)
            if any(keys):
                return self._act("密室开箱完毕，双人居中", *keys)
            self.loot = f
        return self._act("已确认流马，向下离开密室", DOWN, DOWN)

    def _remaining(self, f, boxes, one, two):
        first = second = 0
        wood = next((v for v in boxes if v["style"] != "silver" and v["world_y"] < 232), None)
        if wood:
            step = walk(one, wood["world_x"] + 40, wood["world_y"])
            first = step or (LEFT | DOWN | A if f % 10 < 4 else 0)
        for box in boxes:
            silver = box["style"] == "silver"
            if (silver and wood) or (not silver and box["world_y"] < 232):
                continue
            # Standing dagger swings pass over the bottom box. The silver
            # box on the right needs a low strike even when the feet line up.
            pos = box["world_x"], box["world_y"]
            actor = one if silver else two
            if pos not in self.knocking:
                key = walk(actor, pos[0] - 60 if silver else pos[0] + 36, pos[1], 3)
                if not key:
                    self.knocking[pos] = f
            if pos in self.knocking:
                age = f - self.knocking[pos]
                if silver:
                    beat = (age-10) % 44
                    if age < 10:
                        key = RIGHT if age < 3 else 0
                    else:
                        key = DOWN if beat < 4 else DOWN | RIGHT if beat < 8 else RIGHT | A if beat < 12 else 0
                else:
                    key = LEFT if age < 3 else A if age >= 10 and (age-10) % 20 < 4 else 0
            if silver:
                first = key
            else:
                second = key
        return self._act("普通貂蝉补上箱和银箱，普通庞统顾左下木箱", first, second)

    def _street(self, f, s, one, two):
        if not self.seen_room or self.horse is None or self.central is None:
            return self._stop("未完成屋顶密室，不能计为双打回归通过")
        if self.street_at is None:
            self.street_at = f
        if f - self.street_at > 360:
            return self._stop("出口木箱未确认薤叶芸香入包")
        box = any((w, h, pal, shape) == (48, 25, 8, 0x779F93)
                  for x, y, w, h, pal, flip, shape in s["sprites"])
        self.box_seen |= box
        if self.box_seen and not box and held(s["players"][1], items.HERB):
            self.herb = f
            return self._stop("出口木箱已开，普通貂蝉已取薤叶芸香")
        if box:
            if two["world_y"] < 197:
                return self._act("巫刀已在手，普通庞统向下对准木箱", 0, DOWN)
            return self._act("普通庞统开出口木箱", 0, A if f % 12 < 4 else 0)
        herb = next((d for d in s["drops"] if d.get("item_id") == items.HERB), None)
        if herb and items.capacity(s["players"][1], items.HERB):
            key = walk(one, herb["center_x"] + s["camera"]["x"], herb["lane_y"] + s["camera"]["y"], 3)
            return self._act("普通貂蝉取薤叶芸香", key or (A if f % 8 < 4 else 0))
        return self._act("等待薤叶芸香落地")

    def _ground_herb(self, f, s, two):
        if held(s["players"][2], items.HERB):
            return None
        cam = s.get("camera") or {}
        if cam.get("x") is None:
            return
        # When one pursuer is still alive the camera can lock at 193.
        # Look for the actual box and stay within the playable part of the lane.
        box = next((v for v in s.get("sprites", ()) if v[-1] == 0x779F93 and v[0] + cam["x"] == 613), None)
        herb = next((d for d in s.get("drops", ()) if d.get("item_id") == items.HERB
                     and d.get("center_x") is not None and d.get("lane_y") is not None), None)
        if not (box or herb):
            return
        if self.wood_at is None:
            self.wood_at = f
        if f - self.wood_at > 360:
            return self._stop("地面街道木箱未确认薤叶芸香")
        hit = A if f % 8 < 4 else 0
        if herb:
            step = walk(two, herb["center_x"] + cam["x"], herb["lane_y"] + cam["y"], 3)
            return self._act("普通庞统捡薤叶芸香", hit, step or hit)
        if two["world_x"] < 593 or abs(two["world_y"] - 198) > 3:
            key = walk(two, min(601, cam["x"] + 413), 198, 3)
        else:
            key = RIGHT | hit
        return self._act("普通庞统对线开地面木箱", hit, key)

    def _vault(self, f, s, one, two, targets):
        # The writ can be collected during combat, before the second box
        # breaks. Its floor sprite is gone by the time the last soldier dies.
        hero = s["players"].get(1)
        if (self.vault_at is None and not targets and held(hero, items.XIAHOU_SEAL)
                and items.quantity(hero, items.XIAHOU_SEAL) == 2):
            boxes = s.get("chests", ())
            if len(boxes) == 1 and boxes[0]["world_y"] >= 220 and boxes[0].get("style") == "wood":
                if self.low_chest_at is None:
                    self.low_chest_at = f
                if f - self.low_chest_at < 240:
                    # Pang Tong's walking slash can pass over this low box.
                    # Align his feet, turn toward it, then attack standing.
                    box = boxes[0]
                    key = walk(two, box["world_x"] - 44, box["world_y"], 3)
                    if not key:
                        if items.face_left(s, s["players"][2]):
                            key = RIGHT
                        elif f % 12 < 4:
                            key = A
                    return self._act("夏侯惇令已补满，普通庞统站稳开下方木箱",
                                     self._dragon_step(one, True), key)
            if not boxes:
                closed = {row[-1] for row in s.get("sprites", ()) if row[4] == 19}
                if {0x7A3AED, 0x7A5721}.issubset(closed):
                    self.vault_at = f
        return super()._vault(f, s, one, two, targets)

    def _street_cart(self, f, s, two):
        # The armory team approaches the pair of carts from the left, in
        # the middle of a wave. Finish the close exchange before splitting.
        sprites = s.get("sprites", ())
        camera_y = (s.get("camera") or {}).get("y")
        upper_fence = camera_y is not None and any(
            shape == 0x78BF9C and y + camera_y < 140
            for x, y, w, h, pal, flip, shape in sprites)
        if self.upper_cart is None:
            # On the herb route only the lower cart's edge may be visible.
            close = (two["world_x"] >= 770 and any(v[-1] == 0x78BF9C for v in sprites)
                     and any(v[-1] == 0x7842D4 for v in sprites))
            if not close and not any(pal == 6 and shape == 0x7842D4 and 0 <= x <= 440 and y < 165
                                     for x, y, w, h, pal, flip, shape in sprites):
                return None
            self.upper_cart = f
            self.cart_delay = 15 if close else 45
            self.cart_behind_fence = upper_fence
        age = f - self.upper_cart
        if age < self.cart_delay:
            return None
        if age > 420:
            self.finished = "地面上方弩车未确认巫刀，停止追车"
            return self._act(self.finished)
        hit = A if f % 8 < 4 else 0
        y = two["world_y"]
        side = RIGHT if two["world_x"] < 960 else 0
        # If the cart entered behind the upper barricade, aligning immediately
        # after the break walks Pang Tong into its first volley. Cross between
        # the two firing lanes together, then turn up next to the upper cart.
        if self.cart_behind_fence and camera_y is not None and not upper_fence and side:
            lane = UP if y > 204 else DOWN if y < 196 else 0
            return self._act("上排木栅栏已破，双人沿两排火箭之间接近弩车", RIGHT, RIGHT | lane)
        return self._act("普通貂蝉掩护，普通庞统对准上方弩车",
                         RIGHT | hit, UP if y > 181 else DOWN if y < 176 else side | hit)

    def _cart(self, f, s, m):
        if self.cart is None:
            self.cart = f
        if f - self.cart > 480:
            self.finished = "出密室后未确认普通庞统背包中的巫刀"
            return self._act(self.finished)
        if self.chase is not None or any(d.get("item_id") == KNIFE for d in s["drops"]):
            return self._pickup(f, s, KNIFE)
        if self.dismount is None:
            if not (grounded(m) and m["world_y"] >= 228 and
                    any(pal == 6 and shape == 0x7842D4 for x, y, w, h, pal, flip, shape in s["sprites"])):
                return self._act("确认街道弩车与两席着地")
            self.dismount = f
        if f - self.dismount < 24:
            return self._act("等出场动作结束")
        if self.attack is None:
            if m["world_y"] > 180:
                return self._act("普通庞统先向上对准弩车，避开木箱", 0, UP)
            self.attack = f
        age = f - self.attack
        if age < 120:
            return self._act("普通庞统向左打弩车", 0, LEFT | (A if age % 8 < 4 else 0))
        return self._pickup(f, s, KNIFE)

    def _switch(self, f, s, combat, motion):
        change = self.upgrade
        seat = change.seat
        if not live_duo.alive(seat, s["players"].get(seat), combat, self.roster):
            self.finished = "换装时失去角色读数"
            return self._act(self.finished)
        if f - change.start in (25, 80, 115) and motion.get(35 + seat, {}).get("mode") == 8:
            return self._stop("换装时受到攻击，保留当前背包")
        key = change.poll(f, s)
        if change.failure:
            self.finished = change.failure
            return self._act(self.finished)
        if change.done:
            self.equipped[seat] = f
            self.upgrade = None
            self.chase = None
            return None
        # The fight on the ground route continues around the equipment menu.
        # Cover the left approach without moving into Pang Tong's pickup.
        cover = (self.xinye == "armory" and self.upper_cart is not None
                 and seat == 2 and s.get("phase_byte") == 5
                 and not s.get("pause_combat") and not s["players"].get(1, {}).get("open_panel")
                 and live_duo.alive(1, s["players"].get(1), combat, self.roster))
        if cover:
            return self._act(change.note + "，普通貂蝉向左掩护", LEFT | (A if f % 8 < 4 else 0), key)
        return self._act(change.note, key if seat == 1 else 0, key if seat == 2 else 0)

    def _decide(self, f, s, combat, motion):
        self.last_offset = motion.get(36, {}).get("vertical_offset")
        if (s.get("chapter") != 1 or s.get("section_signal") != 1 or
                self.last_frame is None or f != self.last_frame + 1):
            self.dodging_entry = False
        if self.finished:
            return self._act(self.finished)
        if self.upgrade:
            self.previous_hp = {i: combat[35+i]["hp"] for i in (1, 2) if 35+i in combat}
            if f != self.last_frame + 1:
                self.finished = "换装观察中断，停止输入"
                return self._act(self.finished)
            keys = self._switch(f, s, combat, motion)
            if keys is not None:
                self.last_frame = f
                self.reaction = {}
                return keys
        if ((s.get("chapter") or 0) > 2 or
                (s.get("chapter") == 2 and (s.get("boss") or s.get("prompt") == "river_route"))):
            self.finished = "新野拾取窗口已过，未确认目标武器"
            return self._act(self.finished)
        return super()._decide(f, s, combat, motion)

    def _ordinary(self, f, s, combat, pair, targets, avoid, motion):
        if avoid:
            # A 2P block must not interrupt 1P's take-off/landing samples.
            if (2 in avoid and 1 not in avoid and self.hole is not None and s.get("chapter") == 2
                    and s.get("phase_byte") == 4 and s.get("section_signal") == 2
                    and all(live_duo.alive(i, s["players"].get(i), combat, self.roster) for i in (1, 2))
                    and all(motion.get(i, {}).get(k) is not None for i in (36, 37)
                            for k in ("world_x", "world_y", "vertical_offset", "mode"))):
                first, _ = self._open_hole(f, s, motion[36], motion[37], targets)
                return first, avoid[2]
            return super()._ordinary(f, s, combat, pair, targets, avoid, motion)
        if (s.get("chapter") == 1 and (s.get("boss") or {}).get("name") == "夏侯惇"
                and self.xiahou_hp and all(motion.get(i) for i in (28, 36, 37))):
            rider, one = motion[28], motion[36]
            # The markers enter the camera before the section counter advances.
            # Stop chasing as soon as we have the bottle, fuel and a low boss.
            if (s.get("section_signal") == 2 and s.get("fire_sites")
                    and items.below_half(s["boss"], combat[28])
                    and any(items.quantity(p, items.WATER) for p in s["players"].values())
                    and sum(items.quantity(p, items.FIRE) for p in s["players"].values()) >= 4):
                if not self.powder.approach and (s.get("camera") or {}).get("x", 0) > 0:
                    return self._act("夏侯惇已低于半血，双人向左上撤回火药区", LEFT | UP, LEFT | UP)
                self.powder.approach = True
            if self.rematch and not self.flanked:
                if one["world_x"] > rider["world_x"] + 18 or one["world_x"] > 390 or rider["world_x"] > 400:
                    self.flanked = True
                else:
                    cover = super()._ordinary(f, s, combat, pair, targets, avoid, motion)[1]
                    side = RIGHT | (UP if one["world_y"] > rider["world_y"] - 40 else 0)
                    return self._act("再战普通貂蝉错线绕后，普通庞统掩护", side, cover)
        # This pair is still on the landing lane during the entry jump.
        # Split above it before FirstBottle starts the run-up in section 2.
        boss = motion.get(28, {})
        if (s.get("chapter") == 1 and s.get("section_signal") == 1
                and (s.get("boss") or {}).get("name") == "夏侯惇"
                and combat.get(28, {}).get("role") == 29 and boss.get("mode") == 1
                and (self.dodging_entry or (boss.get("vertical_offset") or 0) < 0)):
            self.dodging_entry = True

            def sidestep(i, x):
                m = motion.get(35 + i)
                if not m or not live_duo.alive(i, s["players"].get(i), combat, self.roster):
                    return 0
                return move(m, x, boss["world_y"] - 52)

            return self._act("避开夏侯惇落点，普通庞统留出冲撞距离", sidestep(1, 1680), sidestep(2, 1800))
        if s.get("chapter") == 2 and s["phase_byte"] in (4, 5, 6, 8):
            phase, section = s["phase_byte"], s["section_signal"]
            p = s["players"]
            one, two = motion.get(36), motion.get(37)
            valid = all(actor and all(actor.get(k) is not None for k in
                                      ("mode", "vertical_offset", "world_x", "world_y"))
                        for actor in (one, two))
            if not valid or not all(live_duo.alive(i, p.get(i), combat, self.roster) for i in (1, 2)):
                return self._act("等双人位置与动作读数")
            if phase == 6 and self.xinye == "armory":
                keys = self._vault(f, s, one, two, targets)
                if keys is not None:
                    return keys
            for code, (seat, name) in WEAPONS.items():
                if code not in self.receipts and held(p[seat], code):
                    self.receipts[code] = f
                    self.chase = None
                    self.upgrade = live_pack.Upgrade(f, seat, p[seat])
                    return self._switch(f, s, combat, motion)
            if KNIFE in self.receipts:
                if self.xinye == "armory":
                    self.finished = "地面练习完成，普通庞统已换巫刀，已放弃屋顶血匕首"
                    return self._act(self.finished)
                return self._street(f, s, one, two)
            if phase == 5 and section in (1, 2) and self.xinye == "armory" and self.upper_cart is None:
                key = self._ground_herb(f, s, two)
                if key is not None:
                    return key
            keys = None
            if phase == 4 and section in (0, 1) and DAGGER not in self.receipts:
                keys = self._intercept(f, s, one, targets)
            elif phase == 4 and section == 2:
                keys = self._open_hole(f, s, one, two, targets)
            elif phase == 8:
                keys = self._room(f, s, targets, one, two)
            elif phase == 5 and self.seen_room:
                keys = self._cart(f, s, two)
            elif phase == 5 and any(d.get("item_id") == KNIFE for d in s["drops"]):
                keys = self._pickup(f, s, KNIFE)
            elif phase == 5 and section == 2 and self.xinye == "armory":
                keys = self._street_cart(f, s, two)
            if keys is not None:
                return keys
        return super()._ordinary(f, s, combat, pair, targets, avoid, motion)
