"""Single-seat Chi Feng sword route for the two Zhuge Liang portraits.

Advance only on a visible deck ring, lit lamps, actors, intact chest lids
and verified inventory. Return None to leave ordinary combat in control.
"""
if __package__:
    from . import live_items as items, live_weapon_policy as weapons, reactions
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .solo_nanjun import Select, count, walk
else:
    import live_items as items
    import live_weapon_policy as weapons
    import reactions
    from live_moves import motion_key
    from live_throw import bag, positioned
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from solo_nanjun import Select, count, walk


FAN, SWORD = "0x024C", "0x0262"
CENTERS = (214, 254, 285, 325, 355)
LIDS = {(48, 25, 0x779F93): 17, (64, 32, 0x779E43): 23}


def _ring(s):
    state = ((s.get("wu_ship") or {}).get("ring") or {}).get("stage")
    if state in ("flat", "raised"):
        return state
    for x, y, w, h, pal, flip, shape in s.get("sprites", ()):
        if pal == 19 and shape in (0x7767A4, 0x77683F):
            return "flat" if shape == 0x7767A4 else "raised"


def _boxes(s):
    """Use the actual size and lane. Adjacent lids can overlap horizontally."""
    camera = s.get("camera") or {}
    cx, cy = camera.get("x"), camera.get("y")
    if type(cx) is not int or type(cy) is not int or not 0 <= cx <= 65:
        return {}
    result = {}
    for x, y, w, h, pal, flip, shape in s.get("sprites", ()):
        offset = LIDS.get((w, h, shape))
        if not offset or pal != 8 or flip or not -w < x < 448:
            continue
        wx, wy = x + cx + w//2, y + cy + offset
        slot = min(range(5), key=lambda i: abs(CENTERS[i]-wx))
        if abs(CENTERS[slot]-wx) <= 3 and 142 <= wy <= 252:
            if slot in result:
                return {}
            result[slot] = wx, wy, w
    return result


def _order(boxes):
    if set(boxes) != set(range(5)):
        return
    small = [i for i in range(5) if boxes[i][2] == 48]
    large = [i for i in range(5) if boxes[i][2] == 64]
    if sorted((len(small), len(large))) == [2, 3]:
        return small + large if len(small) == 3 else large + small


def _face(b, x, y, left, want, strategist):
    if b["mode"] != 2 or b["vertical_offset"]:
        return 0
    rx, ry = (10, 5) if strategist else (6, 3)
    key = walk(b["world_x"], b["world_y"], x, y, rx, ry)
    if key:
        return key
    if left != want:
        return LEFT if want else RIGHT


def _live(c, m):
    return [i for i in range(28, 36) if c.get(i, {}).get("hp")
            and positioned(m.get(i, {}))]


class Deck:
    def __init__(self):
        self.deck = self.ring = self.empty = self.raised = self.hole = None
        self.seen = self.attempt = self.quiet = 0

    def decide(self, f, s, c, m, b, p, strategist, *, aim=(940, 170)):
        room, section = s["phase_byte"], s.get("section_signal")
        x, y = b["world_x"], b["world_y"]
        cx = (s.get("camera") or {}).get("x")
        if type(cx) is not int:
            return
        near = [i for i in _live(c, m) if -64 <= m[i]["world_x"]-cx <= 520
                and 100 < m[i]["world_y"] < 270]
        timer = s.get("timer_hint") or 0
        if room == 2:
            if near:
                self.seen = max(self.seen, len(near))
                return
            if (self.deck is None and self.seen >= 2 and p.get("weapon_id_hint") == FAN
                    and section == 1 and 530 <= x < 1210 and 10 < timer < 26):
                self.deck = f
            if self.deck is not None and f-self.deck < 540:
                return LEFT | DOWN, "上层清兵后走左下甲板取赤峰剑"
            return
        ring = _ring(s)
        if self.deck is None:
            return
        if ring == "raised" and self.raised is None:
            self.raised = f
        if self.raised is not None:
            if f-self.raised >= 260:
                return
            if ring is None and self.hole is None:
                self.hole = f
            if self.hole is not None and f-self.hole > 20:
                side = LEFT if x >= 889 else RIGHT if x < 880 else 0
                return side | (UP if y > 173 else 0), "踩入铁环揭开的舱口"
            return 0, "等舱门打开"
        if near:
            self.empty = None
            return
        # The cleared deck can remain in the first section until timeout.
        # Allow the short route only with an observed flat ring and a clear lane.
        urgent = (not strategist and 0 < timer <= 5 and p.get("weapon_id_hint") == FAN
                  and p.get("position_valid") and not s.get("enemies") and not s.get("edge_attacks"))
        if ring != "flat" or not (section == 2 or section == 1
                                  and (strategist and 0 < timer < 11 or urgent)):
            return
        if self.empty is None:
            self.empty = f
        if self.ring is not None:
            age = f-self.ring
            if age < 81:
                key = DOWN | B if age < 4 else A if 23 <= age < 33 else 0
                return key, "面左蹲下攻击铁环"
            self.ring = None
        if self.attempt >= 4 or f-self.empty >= 620:
            return
        left = reactions.face_left(s, p) if p.get("position_valid") else False
        move = _face(b, *aim, left, True, strategist)
        if move is not None:
            self.quiet = 0
            return move, "对准舱口铁环"
        self.quiet += 1
        if self.quiet < 16 or f-self.empty < 50:
            return 0, "确认第二段甲板清空"
        self.attempt += 1
        self.ring = f
        return DOWN | B, "铁环右侧下蹲"


class Lamps:
    # Immutable defaults also let an older practice session start with a fresh turn.
    over = backing = False
    last_over = -100

    def __init__(self):
        self.drink = self.storm = self.number = self.jump = self.start = None
        self.storms = []
        self.drunk = self.seen = False
        self.quiet = self.tried = self.axe_tries = 0

    def decide(self, f, s, c, m, b, p, strategist):
        if self.start is None:
            self.start = f
        panel = s.get("wu_ship") or {}
        spell = "236B" if strategist else "46B"
        label = "洪水术冲开拦路兵" if strategist else "落雷术拦住弓箭兵"
        if self.storm:
            start, side = self.storm
            key = motion_key(spell, side, f-start)
            if key is not None:
                return key, label
            self.storm = None
        hit = panel.get("hit")
        if panel.get("blast"):
            return 0, "等第六盏灯后的密门打开"
        if f-self.start >= 5200 or hit is not None and hit not in ([], [3], [3, 5]):
            return
        stationary = b["mode"] == 2 and not b["vertical_offset"]
        valid, bars = p.get("position_valid"), p.get("gauge_full")
        water = count(p, items.WATER)
        if (hit == [3, 5] and not self.drunk and bars == 0 and
                (self.drink or (stationary and water in (1, 2) and p.get("panel_closed")))):
            if not self.drink:
                self.drink = Select()
            action = self.drink.choose(f, s, p, items.WATER, expected=water)
            if action is True:
                self.drunk = True
                self.drink = None
                if items.item_ready(s, 1, items.WATER, water):
                    return D, "第五灯已亮且气空，喝一瓶神龙古水"
                return 0, "不确定选中物，松手"
            if action is not None:
                return action, "核对神龙古水"
            self.drink = None
        if p.get("open_panel"):
            return
        x, y = b["world_x"], b["world_y"]
        live = _live(c, m)
        if (strategist and hit == [3, 5] and x > 1100 and stationary and bars
                and self.tried and self.axe_tries < 4
                and any(c[i].get("role") == 59 and -360 < m[i]["world_x"]-x < 130
                        and 130 <= m[i]["world_y"] <= 252 for i in live)):
            self.axe_tries += 1
            self.storm = f, LEFT
            self.storms.append(f)
            return motion_key(spell, LEFT, 0), "回身拦住斧兵，保住末灯落脚点"
        archers = sum(c[i].get("role") == 60 and abs(m[i]["world_x"]-x) < 440
                      and m[i]["mode"] in (2, 3) for i in live)
        wave = hit == [3, 5] and sum(
            c[i].get("role") in (53, 59, 60) and m[i]["mode"] in (2, 3)
            and not m[i]["vertical_offset"] and abs(m[i]["world_x"]-x) < 340
            for i in live) >= 2
        if ((wave or archers >= 2 or archers and x > 300) and len(self.storms) < 8
                and (not self.storms or f-self.storms[-1] > 130) and bars and valid and stationary):
            self.storms.append(f)
            side = LEFT if reactions.face_left(s, p) else RIGHT
            self.storm = f, side
            return motion_key(spell, side, 0), label
        if hit is None:
            return
        active = 3 if not hit else 5 if hit == [3] else 6
        if self.number != active:
            self.number = active
            self.quiet = self.tried = 0
            self.jump, self.seen = None, False
        if self.jump is not None:
            age = f-self.jump
            if b["vertical_offset"] < -12:
                self.seen = True
            if age < 4:
                return B, f"原地跳向第{active}灯"
            if self.seen and age <= 40:
                lag = (15, 12, 19, 10, 22)[(self.tried-1) % 5]
                return A if lag <= age < lag+4 else 0, f"空中点第{active}灯"
            if age < 16 or not stationary:
                return 0, "等落地后再跳"
            self.jump, self.seen, self.quiet = None, False, 0
        if self.tried >= 12:
            return
        near = any(abs(m[i]["world_x"]-x) <= 216 and abs(m[i]["world_y"]-y) < 75
                   and 100 <= m[i]["world_y"] <= 250
                   and not (m[i]["mode"] == 8 and m[i]["world_x"] > 1600) for i in live)
        if strategist and active == 6 and stationary and valid and not near:
            # Reversing the fan can move the feet another eight pixels.
            # After two overshoots in quick succession, leave room to turn.
            if x > 1316 and not self.over:
                if (f - self.last_over <= 24 and
                        160 <= y <= 164 and x <= 1322 and
                        not any(abs(m[i]["world_x"] - x) < 350 for i in live)):
                    self.backing = True
                self.last_over = f
            self.over = x > 1316
            if self.over or (self.backing and x > 1304):
                if self.backing:
                    self.quiet = 0
                return LEFT | (UP if y > 162 else 0), "避开右舱口，回到灯下"
            self.backing = False
        if near or not stationary or not valid:
            self.quiet = 0
            return
        offsets = (0, -8, -12, -4, -16) if strategist and active == 6 else (0, -12, 11, -20, 19)
        tx = {3: 544, 5: 1057, 6: 1308}[active] + offsets[(self.tried//2) % len(offsets)]
        ty = 160 if active == 3 else 163
        # The sixth lamp can leave the fire fan in a turn loop. After
        # several misses, settle inside the proven neutral jump band.
        if not strategist and active == 6 and self.tried >= 6:
            tx = 1308
        left = reactions.face_left(s, p)
        move = _face(b, tx, ty, left, False, strategist)
        if active == 6 and abs(x-tx) <= 13 and abs(y-ty) <= 4:
            move = None if left is False else RIGHT
        if move is not None:
            self.quiet = 0
            return move, f"对准第{active}灯"
        if not any(v.get("number") == active for v in panel.get("visible", ())):
            return
        self.quiet += 1
        if self.quiet < 7:
            return 0, "松方向，避免前跳"
        self.jump = f
        self.tried += 1
        return B, f"原地跳向第{active}灯"


class Treasure:
    def __init__(self):
        self.cast = self.quiet = self.where = self.punch = self.wait = self.landing = None
        self.found = self.used = self.picked = self.drop = self.enter = self.drank = None
        self.started = self.last_cast = self.lids = None
        self.waves = 0
        self.clear = self.leave = False
        self.panel = Select()
        self.replaced = FAN

    def _spell(self, f, command):
        self.cast = f, command
        self.last_cast = f
        self.waves += 1
        self.clear = False
        return self._input(f)

    def _input(self, f):
        start, cmd = self.cast
        key = motion_key(cmd, RIGHT, f-start)
        if key is not None:
            name = {"46B": "落雷术", "236B": "洪水术", "41236B": "神将术·二郎神"}[cmd]
            return key, "五箱房" + name
        self.cast = None

    def _guard(self, f, s, p, b, enemies, c, m, free, strategist):
        """Wait for the second pack to enter from the left. Do not slash the lids."""
        if self.cast is not None:
            step = self._input(f)
            if step is not None:
                return step
        if self.started is None and free:
            self.started = f
        if self.started is None:
            return 0, "等进舱落地"
        if not enemies and self.waves == 1:
            self.clear = True
        bars = p.get("gauge_full")
        age = f-self.started
        if age >= 850:
            self.leave = True
            return
        if not self.waves and free and len(enemies) >= 3 and bars:
            if not strategist:
                return self._spell(f, "46B")
            # The nearest tiger leaps through the starting lane. Move up
            # first, then release the direction before beginning the half circle.
            if b["world_y"] > 165 and age < 17:
                return UP, "先避开虎扑，保护五箱"
            if age >= 24:
                return self._spell(f, "41236B")
        if self.waves == 1:
            lag = f-self.last_cast
            if self.drank is not None and f-self.drank < 3:
                return D, "喝一瓶后松手"
            if (self.drank is None and bars == 0 and self.clear and free
                    and (not strategist or lag >= 180)
                    and items.item_ready(s, 1, items.WATER, 1)):
                self.drank = f
                return D, "第一群虎已清，零气喝一瓶神龙古水"
            if free and bars and self.clear and len(enemies) >= 3:
                tigers = [m[i]["world_x"] for i in enemies if c[i]["role"] == 69]
                if strategist:
                    if len(tigers) >= 3 and min(tigers) >= 8:
                        return self._spell(f, "236B")
                elif (sum(x-b["world_x"] >= 12 for x in tigers) >= 3
                      and all(not m[i]["vertical_offset"] for i in enemies if c[i]["role"] == 55)):
                    return self._spell(f, "46B")
        if self.waves < 2 or enemies:
            self.quiet = None
            return 0, "看清两波虎的位置，避免误开箱"
        if strategist and f-self.last_cast < 167:
            return 0, "等水势过去"
        if self.quiet is None:
            self.quiet = f
        if free and f-self.quiet >= 60:
            self.lids = _order(_boxes(s))
        if self.lids is None:
            return 0, "确认五箱完整，先开同尺寸的三箱"

    def _wood(self, f, s, p, x, y, free):
        present = _boxes(s)
        if self.wait is not None and f-self.wait < 16:
            return 0, "等开箱动作结束"
        if self.lids[0] not in present:
            # The second flame from a fire fan can open another lid of
            # the same size on the same lane. Re-read the entire row.
            if (self.punch is not None or self.wait is not None) and (present or len(self.lids) <= 2):
                while self.lids and self.lids[0] not in present:
                    self.lids.pop(0)
                self.punch = self.where = None
                self.wait = f
            elif self.punch is not None and f-self.punch > 157:
                self.leave = True
            return 0, "复核开箱次序"
        if self.punch is not None:
            if f-self.punch > 157:
                self.leave = True
                return 0, "箱子未打开，及时离场"
            return A if (f-self.punch) % 9 < 3 else 0, "点开目标木箱"
        if not free:
            return 0, "等站稳"
        if self.where is None:
            self.where = present[self.lids[0]][:2]
        tx, ty = self.where
        # With the halberd partner at the exit the fire fan can clip the
        # small lid behind the last large one. Back up and aim a little low.
        wide = (getattr(self, "wide_approach", False) and (tx, ty) == (255, 230)
                and present.get(1) == (255, 230, 64) and (285, 170, 64) not in present.values()
                and any(lid[2] == 48 for lid in present.values()))
        if wide:
            key = walk(x, y, tx-85, ty+2, 2, 1)
            aligned = 80 <= tx-x <= 90
        else:
            key = walk(x, y, tx-60, ty, 4, 4)
            aligned = 50 <= tx-x <= 74
        if aligned:
            key &= UP | DOWN
        if key:
            return key, "站到目标箱左侧"
        if reactions.face_left(s, p) is not False:
            return RIGHT, "面对目标箱"
        self.punch = f
        return A, "开第%d个木箱" % (6-len(self.lids))

    def _equip(self, f, s, p, x, y, free):
        old = getattr(self, "replaced", FAN)
        name = "五火神焰扇" if old == FAN else "长剑"
        if self.drop is not None:
            if f-self.drop < 2 and p.get("weapon_id_hint") == SWORD and items.item_ready(s, 1, old, 1):
                return B | C, "丢弃" + name + "，只留赤峰剑"
            if f-self.drop >= 42:
                self.leave = True
            return 0, "复核赤峰剑仍在手，松开道具键"
        if self.used is not None:
            age = f-self.used
            # The duo separately confirms the freed inventory slot before
            # moving. Give that check the end of the swap recovery window.
            if age >= (30 if 2 in s.get("players", {}) else 45) and free:
                stock = bag(p)
                if (p.get("weapon_id_hint") == SWORD and stock and SWORD not in stock
                        and stock.get(old) == 1 and items.item_ready(s, 1, old, 1)
                        and weapons.discardable(p.get("character_id"), SWORD, old)):
                    self.drop = f
                    return B | C, "确认赤峰剑在手，丢弃" + name
                self.leave = True
            if age > 78:
                self.leave = True
            return 0, "核对手持和旧扇所在格"
        if count(p, SWORD) == 1:
            if self.picked is None:
                self.picked = f
            if f-self.picked > 115:
                self.leave = True
                return C if p.get("open_panel") else 0, "没有确认赤峰剑所在格，收手"
            if free and f-self.picked > 3:
                # Once the wheel has closed with the sword actually selected,
                # both heroes can resume sooner than a full cursor blink.
                if (2 in s.get("players", {}) and f >= self.panel.wait - 2
                        and items.item_ready(s, 1, SWORD, 1)):
                    action = True
                else:
                    action = self.panel.choose(f, s, p, SWORD)
                if action is True:
                    hand, stock = p.get("weapon_id_hint"), bag(p)
                    if (not items.item_ready(s, 1, SWORD, 1) or hand not in (FAN, "0x0248")
                            or weapons.best(p.get("character_id"), hand, stock) != SWORD):
                        self.leave = True
                        return 0, "切换条件不足，保留两把"
                    self.used, self.replaced = f, hand
                    return D, "换上赤峰剑"
                return action or 0, "核对赤峰剑所在格"
            return 0, "赤峰剑已入包，等站稳"
        sword = next((d for d in s.get("drops", ()) if d.get("item_id") == SWORD
                      and d.get("kind") == "weapon" and type(d.get("center_x")) is int
                      and type(d.get("lane_y")) is int), None)
        if sword:
            if not items.weapon_room(p, SWORD, first=True):
                if any(weapons.is_weapon(k) for k in (bag(p) or {})):
                    self.leave = True
                return 0, "核对空格，不占第二个武器格"
            if self.found is None:
                self.found = f
            key = items.pickup(p, sword, (f-self.found)//4) if free else 0
            return key, "捡赤峰剑，再看背包"
        if self.found is not None:
            return 0, "等拾取确认"
        if self.landing is None:
            if not free or not any(a[6] == 0x77A066 for a in s.get("sprites", ())):
                return 0, "确认铁箱落下"
            if y > 198 or y < 194:
                return UP if y > 198 else DOWN, "对齐铁箱"
            if x < 224 or reactions.face_left(s, p):
                return RIGHT, "面对铁箱"
            self.landing = f
        return A if (f-self.landing) % 9 < 3 else 0, "五火神焰扇开铁箱"

    def decide(self, f, s, c, m, b, p, strategist):
        if self.enter is None:
            self.enter = f
        if (self.leave or f-self.enter > 2020
                or self.started is not None and s.get("timer_hint") == 1 and self.used is None):
            return UP | LEFT, "离开五箱房"
        free = b["mode"] == 2 and not b["vertical_offset"] and p.get("position_valid")
        enemies = [i for i in _live(c, m) if -40 <= m[i]["world_x"] <= 520
                   and 85 <= m[i]["world_y"] <= 289]
        if self.lids is None:
            result = self._guard(f, s, p, b, enemies, c, m, free, strategist)
            if result is not None or self.lids is None:
                return result
        if enemies:
            self.leave = True
            return
        if self.lids:
            return self._wood(f, s, p, b["world_x"], b["world_y"], free)
        return self._equip(f, s, p, b["world_x"], b["world_y"], free)


class ChiFeng:
    """Only the solo fourth chapter and the two identified strategists."""

    def __init__(self):
        self.deck = Deck()
        self.lamps = Lamps()
        self.treasure = Treasure()
        self.owner = self.leave = None

    def decide(self, f, s, c, m):
        crew = s.get("players") or {}
        p, a, body = crew.get(1) or {}, c.get(36, {}), m.get(36, {})
        phase = s.get("phase_byte")
        role = a.get("role")
        if (s.get("chapter_signal") != 4 or phase not in (2, 3, 5, 18) or set(crew) != {1}
                or role not in (5, 16) or a.get("form") != role or not a.get("hp") or p.get("form_hint")
                or not positioned(body) or s.get("prompt") or s.get("transition")
                or s.get("position_suspended") or s.get("boss") or s.get("second_boss")):
            return
        if p.get("lives_with_current") and p.get("character_id") == (5 if role == 5 else 14):
            identity = role, p["lives_with_current"]
            if self.owner is None:
                self.owner = identity
            if self.owner != identity:
                return
        if self.owner is None or self.owner[0] != role:
            return
        args = f, s, c, m, body, p, role == 16
        if phase in (2, 3):
            return self.deck.decide(*args)
        if phase == 18:
            return self.treasure.decide(*args)
        if self.treasure.enter is None:
            return self.lamps.decide(*args)
        if self.leave is None:
            self.leave = f
        if f-self.leave < 460 and not s.get("enemies") and body["mode"] == 2:
            return UP | RIGHT, "五箱房返回原舱，走右上斜坡"
