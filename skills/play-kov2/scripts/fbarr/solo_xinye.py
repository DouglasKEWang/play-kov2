"""Mainland 204, solo N chapter 2. Navigation and gate only, no combat replay."""
if __package__:
    from . import live_items as items, live_weapon_policy as weapons, reactions
    from .kov2_state import xinye_up_arrow
    from .live_moves import motion_key, STYLES
    from .live_squad import _target
    from .live_throw import bag, positioned
    from .solo_equip import Exchange
    from .pgm import A, B, LEFT, RIGHT, UP, DOWN
else:
    import live_items as items
    import live_weapon_policy as weapons
    import reactions
    from kov2_state import xinye_up_arrow
    from live_moves import motion_key, STYLES
    from live_squad import _target
    from live_throw import bag, positioned
    from solo_equip import Exchange
    from pgm import A, B, LEFT, RIGHT, UP, DOWN

DAGGER, KNIFE, BOW = "0x024F", "0x0253", "0x0246"
REWARDS = {6: DAGGER, 17: DAGGER, 8: KNIFE, 19: KNIFE, 3: BOW, 14: BOW}
NAMES = {DAGGER: "血匕首", KNIFE: "巫刀", BOW: "祝融神火弓"}


def _wanted(role, player, weapon_goal=None):
    code = REWARDS.get(role)
    inv = bag(player)
    if not code or inv is None or player.get("weapon_id_hint") == code or inv.get(code):
        return None
    if not weapons.safe(player.get("character_id"), code) and code != weapon_goal:
        return None
    return code if weapons.spare_room(inv) else None


def _tap(f):
    return A if f % 9 < 3 else 0


def _near(x, goal, margin):
    return 0 if abs(x-goal) <= margin else RIGHT if x < goal else LEFT


def _ballistas(s):
    """Require both a launcher and a stationary operator on the same line."""
    cam = s["camera"]
    sprites = s.get("sprites", ())
    for x, y, w, h, pal, _, shape in sprites:
        if (pal == 8 and 0x77A000 <= shape < 0x77DD97 and -w < x < 448 and -h < y < 224
                and x+cam["x"] >= 1180 and any(
                    color == 25 and code >> 16 == 0x4D and height > 25
                    and abs(ax+width//2-(x+w)) <= 38 and abs(ay+height-(y+h-7)) <= 6
                    for ax, ay, width, height, color, _, code in sprites)):
            yield x+cam["x"]+w-58, y+cam["y"]+h-7


class Xinye:
    """Poll each frame, including dialogue. Guard commands still take priority."""

    # Older practice checkpoints predate this option.
    eagle_approach = False
    weapon_goal = None

    def __init__(self, *, roof=True, upper=True, armory=True, eagle_approach=False, weapon_goal=None):
        self.roof, self.upper, self.armory = roof, upper, armory
        self.weapon_goal = weapon_goal
        self.eagle_approach = eagle_approach
        self.previous = self.phase = self.role = self.prompt = None
        self.prompt_at = self.opening = self.alley = self.exit = None
        self.entered = self.lit = False
        self.equipment = None
        self._reset_room()

    def _reset_room(self):
        self.gate = self.cast = self.entry = self.bird = None
        self.bank_return = {}
        self.bank_wait = {}
        self.blocked_fence = self.snag = None
        self.knife_cart = self.knife_start = self.knife_fence = self.last_upper_cart = None
        self.room_at = self.exit = None
        self.writ = None
        self.limits = {}
        self.next_hit = 0

    def _limit(self, name, frames):
        age = self.limits.get(name, 0)
        self.limits[name] = age + 1
        return age < frames

    def decide(self, f, s, combat, motion):
        if s.get("chapter") != 2:
            self.previous = None
            return
        p = s.get("players", {}).get(1) or {}
        role = reactions.identified_players(s).get(1, (None, None))[1]
        phase, prompt = s.get("phase_byte"), s.get("prompt")
        if self.previous != f-1 or (role is not None and self.role not in (None, role)):
            self.__init__(roof=self.roof, upper=self.upper, armory=self.armory,
                          eagle_approach=self.eagle_approach, weapon_goal=self.weapon_goal)
        if self.phase != phase:
            self._reset_room()
            self.opening = self.alley = None
        previous = self.prompt
        if previous != prompt:
            self.prompt_at = f
        self.previous, self.phase, self.prompt = f, phase, prompt
        if role is not None:
            self.role = role
        if s.get("transition"):
            self.cast = None
            return
        if s.get("xinye_fire") is True or phase == 4:
            self.lit = True
        if phase in (4, 6):
            self.entered = True
        actor, me = combat.get(36, {}), motion.get(36, {})
        # A blade from chapter one can be in the bag during the black
        # screen before the opening dialogue. Wait for the armory or the
        # open street before spending either equipment attempt.
        blade = role in (0, 11) and (self.entered or phase in (1, 2, 3, 5))
        if role in REWARDS or blade:
            if getattr(self, "equipment", None) is None:
                self.equipment = Exchange(quiet_frames=7 if blade else 1, weapon_goal=self.weapon_goal)
            if role in (3, 14):
                # Defeated bandits blink out for four frames at a time.
                # Wait through a full flash before opening the item wheel.
                self.equipment.quiet_frames = 12 if phase == 7 else 1
            if role in (8, 19):
                # The pursuers behind the small carts also blink on defeat.
                self.equipment.quiet_frames = 12 if phase == 5 else 1
            incoming = (phase == 7 and role in (3, 14) and self.equipment.stage is None
                        and any(combat.get(i, {}).get("role") == 62 and combat[i].get("hp")
                                for i in range(28, 36)))
            change = None if incoming else self.equipment.decide(f, s, combat, motion)
            if change is not None:
                self.cast = None
                return change
        if (role not in STYLES or role != actor.get("role") or actor.get("form") != role
                or not actor.get("hp") or p.get("form_hint") or p.get("open_panel")
                or (p.get("lives_with_current") or 0) <= 0):
            self.cast = None
            return
        want = _wanted(role, p, self.weapon_goal)
        if prompt:
            self.cast = None
            if prompt == "river_route" and phase == 1:
                if any((s.get("choice_marks") or {}).values()):
                    return 0, "白河已投票"
                take_bow = self.upper and want == BOW
                return ((B if take_bow else A) if (f-self.prompt_at) % 18 < 4 else 0,
                        "白河上游争取祝融神火弓" if take_bow else "水淹白河，等曹仁出现再破闸")
            return
        cam = s.get("camera") or {}
        if (phase == 0 and not self.entered and previous == "dialogue"
                and cam.get("x") == 0 and not s.get("boss")):
            # section_signal can still contain the old chapter's counter.
            self.opening = f, self.roof and want == DAGGER
        if (s.get("position_suspended") or not positioned(me)
                or not all(type(cam.get(k)) is int for k in ("x", "y"))):
            self.cast = None
            return
        if (phase == 5 and want == KNIFE and p.get("weapon_id_hint") == "0x0251"
                and s.get("section_signal") == 1 and not s.get("boss") and not s.get("pause_combat")
                and reactions.ready(p) and not me["vertical_offset"]):
            step = self._knife(f, s, p, me)
            if step is not None:
                return step
        # A solo player with clipped feet sets pause_combat even while
        # ordinary keys work. Require the original standing body as proof.
        clipped = p.get("clipped_edge") == "bottom" and 224 <= me["world_y"]-cam["y"] <= 245
        if (phase == 5 and me["mode"] == 2 and not me["vertical_offset"]
                and not s.get("boss") and not p.get("pose_hint") and (p.get("position_valid") or clipped)
                and (not s.get("pause_combat") or clipped)):
            step = self._fence(f, s, p, me, combat, motion)
            if step is not None:
                return step
            if clipped:
                return self._unpin(f, s, me, combat, motion) or (UP, "街道下沿回屏")
        if (phase == 2 and clipped and me["mode"] == 2 and not me["vertical_offset"]
                and not p.get("pose_hint") and not p.get("position_valid")):
            # The lower end of the dam is solid. If the camera clips our
            # feet here, walking up alone cannot move the player off it.
            return self._river(f, s, combat, motion, p, me)
        if s.get("pause_combat"):
            self.cast = None
            return
        if self.opening:
            start, roof = self.opening
            if not self.lit and cam["x"] == 0 and f-start < (336 if roof else 148):
                if roof:
                    return (A if (f-start) % 8 < 4 else 0), "连按 A 点火，争取血匕首"
                if self.armory:
                    return UP, "不点火，从起点上行进武器库"
                return RIGHT, "不点火，沿街前进"
            self.opening = None
        if phase == 2:
            return self._river(f, s, combat, motion, p, me)
        if not self.lit and phase == 0 and s.get("section_signal") == 0:
            self.alley = None
        x, y = me["world_x"], me["world_y"]
        standing = me["mode"] == 2 and not me["vertical_offset"]
        enemies = [e for e in s.get("enemies", ()) if _target(e, combat, motion)]
        if phase == 0 and standing and not s.get("boss"):
            if self.lit and not self.entered and 308 <= cam["x"] <= 440:
                if self.alley is None:
                    self.alley = f
                if f-self.alley < 320:
                    return _near(x, 592, 10) or UP, "确认新野已着火，上行进入屋顶"
            # In the unlit street the up arrow may start blinking before
            # section 1. Give normal navigation time to change sections first.
            clock = s.get("timer_hint")
            urgent = (s.get("section_signal") == 0 and not self.lit and not enemies
                      and set(s.get("players") or {}) == {1} and p.get("position_valid")
                      and type(clock) is int and 0 <= clock <= 2)
            if urgent or s.get("section_signal") in (1, 0xFFFF):
                marker = (xinye_up_arrow(s.get("sprites") or (), cam) if urgent
                          else s.get("exit_hint")) or {}
                if marker.get("direction") == "up" and type(marker.get("world_x")) is int:
                    self.exit = f, marker["world_x"]
                if self.exit and f-self.exit[0] < 160 and not enemies:
                    return _near(x, self.exit[1], 6) or UP, "按脚点对准新野上行箭头"
            if not self.lit and not enemies and not s.get("chests") and not s.get("drops"):
                if 235 < x < 322 and y < 176:
                    return RIGHT | DOWN, "绕开武器库出口上方的墙"
                if 535 <= x <= 645 and y < 168:
                    return RIGHT | (DOWN if x >= 625 else 0), "未点火，绕过关闭小巷东侧的墙角"
        if phase == 4 and not enemies and s.get("section_signal") == 2:
            # The roof exit is a down arrow, not the street's up arrow.
            # It can blink away before we are directly over the opening.
            for u, v, w, h, pal, flip, shape in s.get("sprites", ()):
                if ((w, h, pal, flip, shape) == (48, 49, 7, 0, 0x56819A)
                        and 0 <= u+w//2 < 448 and 0 <= v < 224):
                    self.exit = f, u+w//2+cam["x"]
            if standing and self.exit and f-self.exit[0] < 150:
                return _near(x, self.exit[1], 5) or DOWN, "按脚点对准屋顶下行箭头"
        if want and standing and reactions.ready(p):
            drop = next((d for d in s.get("drops", ()) if d.get("item_id") == want
                         and d.get("center_x") is not None and d.get("lane_y") is not None), None)
            if drop and self._limit("weapon", 130):
                return items.pickup(p, drop, f//4), "拾取" + NAMES[want]
        if phase == 4 and want == DAGGER:
            return self._eagle(f, s, p, me, enemies)
        if (phase in (3, 7) and role in (3, 14) and self.upper
                and set(s.get("players") or {}) == {1} and not s.get("boss")):
            return self._upper_baihe(f, s, p, combat, motion, me, enemies, want)
        if not standing:
            return
        if phase in (6, 8) and not enemies:
            return self._room(f, s, p, me)
        if phase == 5:
            return self._street(f, s, combat, motion, me, enemies)

    def _returning_bandit(self, f, combat, motion, cx):
        """An off-screen bandit can get up behind the jars and run back in."""
        previous, self.bank_return = getattr(self, "bank_return", {}), {}
        returning = False
        for slot in range(28, 36):
            foe, body = combat.get(slot, {}), motion.get(slot, {})
            x, mode = body.get("world_x"), body.get("mode")
            if (foe.get("role") != 62 or not foe.get("hp") or mode not in (2, 8)
                    or type(x) is not int or not cx-224 <= x < 480 or body.get("vertical_offset") != 0):
                continue
            self.bank_return[slot] = f, x, mode
            old = previous.get(slot)
            if old and old[0] == f-1 and mode == 2 and (old[2] == 8 or x > old[1]):
                returning = True
        return returning

    def _forest_reserve(self, f, s, combat, motion, cx):
        """One panther can stay parked beyond the right edge through the next wave."""
        previous, self.bank_wait = getattr(self, "bank_wait", {}), {}
        queued, still = 0, None
        for slot in range(28, 36):
            foe, body = combat.get(slot, {}), motion.get(slot, {})
            role, hp = foe.get("role"), foe.get("hp")
            x, y = body.get("world_x"), body.get("world_y")
            if (not hp or foe.get("form") != role or type(x) is not int
                    or type(y) is not int or x-cx < 480 or body.get("vertical_offset") != 0):
                continue
            if role == 68 and body.get("mode") == 0:
                queued += 1
            if role != 69 or body.get("mode") != 2 or x > 1300:
                continue
            mark = hp, x, y
            old = previous.get(slot)
            since = old[1] if old and old[0] == f-1 and old[2] == mark else f
            self.bank_wait[slot] = f, since, mark
            if f-since >= 30:
                still = slot
        if (still is not None and queued >= 2 and s.get("sprites")
                and not s.get("enemies") and not s.get("edge_attacks")):
            return still

    def _upper_baihe(self, f, s, p, combat, motion, me, enemies, want):
        x, y = me["world_x"], me["world_y"]
        cam = s["camera"]
        ready = me["mode"] == 2 and not me["vertical_offset"] and reactions.ready(p)
        if s["phase_byte"] == 3:
            # The up arrow among the jars flashes only after the second wave.
            # At the same time the next wave can already be queued off screen.
            if want != BOW or s.get("section_signal") != 3 or not 500 <= cam["x"] < 900:
                return
            reserve = self._forest_reserve(f, s, combat, motion, cam["x"])
            if self._returning_bandit(f, combat, motion, cam["x"]) or not ready or enemies:
                return
            if any(i != reserve and combat.get(i, {}).get("hp")
                   and motion.get(i, {}).get("mode") in (1, 2, 3, 6, 8)
                   and type(motion[i].get("world_x")) is int and 480 <= motion[i]["world_x"] <= 1300
                   for i in range(28, 36)):
                return
            if not self._limit("jars", 330):
                return
            return UP | _near(x, 1043, 4), "白河上游清完第二波，从瓦罐堆上行进盗贼房"
        if self.room_at is None:
            self.room_at = f
        box = next((b for b in s.get("chests", ()) if b.get("source") == "baihe_bow"), None)
        if self.cast is not None:
            start, hp, skill = self.cast
            age = f-start
            if skill == "A236A":
                # The first cut and the forward lunge must overlap. Cancel
                # the basic swing, never continue through a hit or a thief.
                key = (A if age < 2 else 0) if age < 4 else motion_key("236A", RIGHT, age-4)
                if (self.role == 14 and key is not None and box and want == BOW
                        and not enemies and not me["vertical_offset"] and me["mode"] in (2, 3, 6)
                        and combat[36]["hp"] == hp):
                    return key, "右上铁箱普通攻击接追魂劈"
                self.cast = None
                return 0, "核对盗贼房铁箱和弓的落点"
            key = motion_key(skill, RIGHT, age)
            if key is not None and combat[36]["hp"] == hp and box and want == BOW:
                return key, "对右上铁箱使" + ("追风劈月" if self.role == 3 else "追魂劈")
            self.cast = None
            return 0, "核对盗贼房铁箱和弓的落点"
        if enemies or not ready or f-self.room_at < 120:
            return
        # After taking the bow leave by the lower opening. The scroll
        # position varies, so use the actor's world coordinates.
        if (p.get("weapon_id_hint") == BOW or s.get("timer_hint") in range(5)
                or ((bag(p) or {}).get(BOW) and self.equipment.attempts >= 2)):
            return DOWN | _near(x, 255, 8), "从盗贼房下方出口返回白河上游"
        if want == BOW and box and self._limit("bow", 620):
            if self.role == 14:
                # A single 236A only shakes the iron lid. Approach from
                # the left for a running start, clear the lower wood box.
                if any(combat.get(i, {}).get("role") == 62 and combat[i].get("hp")
                       for i in range(28, 36)):
                    return
                aim, lane = box["world_x"]-153, box["world_y"]+4
                back = reactions.face_left(s, p)
                if back and x > aim-9:
                    return LEFT, "留出追魂劈的冲刺距离"
                step = _near(x, aim, 2) | (UP if y > lane+1 else DOWN if y < lane-1 else 0)
                if step or back is not False:
                    return step or RIGHT, "对准盗贼房右上铁箱的左侧"
                # Same feet and input, but only two of four attack phases
                # opened the lid. Retry only if it visibly remains closed.
                if f < self.next_hit or f % 4 in (1, 2):
                    return 0, "等铁箱开盖"
                self.cast = f, combat[36]["hp"], "A236A"
                self.next_hit = f+54
                return A, "右上铁箱普通攻击接追魂劈"
            step = _near(x, box["world_x"]-74, 5) | (UP if y > 208 else DOWN if y < 200 else 0)
            if step:
                return step, "对准盗贼房右上铁箱"
            if reactions.face_left(s, p) is not False:
                return RIGHT, "面向盗贼房右上铁箱"
            if f < self.next_hit:
                return 0, "等铁箱开盖"
            self.cast = f, combat[36]["hp"], "236A"
            self.next_hit = f+45
            return motion_key("236A", RIGHT, 0), "对右上铁箱使" + ("追风劈月" if self.role == 3 else "追魂劈")

    def _blade_writ(self, f, s, p):
        # The order blinks near expiry. Track its *world* position across
        # the short gaps, including while the camera follows the approach.
        cam = (s.get("camera") or {}).get("x")
        if (type(cam) is not int or not reactions.ready(p) or p.get("open_panel")
                or (bag(p) or {}).get(items.XIAHOU_SEAL) != 1):
            self.writ = None
            return
        for d in s.get("drops", ()):
            if (d.get("kind") == "seal_refill" and type(d.get("center_x")) is int
                    and type(d.get("lane_y")) is int):
                self.writ = f, cam+d["center_x"], d["lane_y"]
                break
        if not getattr(self, "writ", None):
            return
        seen, world, y = self.writ
        x = world-cam
        if 0 <= f-seen <= 6 and 0 <= x < 448 and self._limit("writ", 105):
            # Guan Yu steps into pickup range before his long blade settles.
            # Allow two blind frames for the final step, never swing
            # at the old position on a longer gap.
            return items.go(p, x, y, 22, 6) or (A if f-seen <= 2 else 0)

    def _room(self, f, s, p, me):
        if self.room_at is None:
            self.room_at = f
        if f-self.room_at < 780:
            if any(d.get("observed_heal_pixels") for d in s.get("drops", ())) and (
                    p.get("hp_pixels") or 0) < (p.get("hp_width") or 0):
                return
            if self.role in (0, 11):
                take = self._blade_writ(f, s, p)
                if take is not None:
                    return take, "取军令状补充夏侯惇令"
            else:
                for d in s.get("drops", ()):
                    if (d.get("kind") == "seal_refill" and (bag(p) or {}).get(items.XIAHOU_SEAL) == 1
                            and d.get("center_x") is not None and d.get("lane_y") is not None
                            and reactions.ready(p) and self._limit("writ", 105)):
                        return items.pickup(p, d, f//4), "取军令状补充夏侯惇令"
            box = next((o for o in s.get("chests", ()) if type(o.get("world_x")) is int
                        and type(o.get("world_y")) is int), None)
            if box:
                dx, dy = box["world_x"]-me["world_x"], box["world_y"]-me["world_y"]
                if abs(dy) > 6:
                    return (UP if dy < 0 else DOWN), "密室对准木箱"
                side = LEFT if dx < 0 else RIGHT
                if abs(dx) > 47 or reactions.face_left(s, p) != (side == LEFT):
                    return side, "密室靠近木箱"
                return _tap(f), "密室站稳开箱"
        return _near(me["world_x"], 225, 17) or DOWN, "向下离开新野密室"

    def _eagle(self, f, s, p, me, enemies):
        if self.bird is None:
            if enemies or me["mode"] != 2 or me["vertical_offset"] or not reactions.ready(p):
                return
            x = me["world_x"] - s["camera"]["x"]
            bird = max((sx+w//2 for sx, sy, w, h, pal, flip, shape in s.get("sprites", ())
                        if sy < 65 and pal == 25 and not flip and shape >> 16 == 0x54), default=None)
            if bird is None:
                return
            # Correct a low approach only while the eagle is still far
            # enough away to settle before the existing turn and jump.
            if (self.eagle_approach and 191 < me["world_y"] <= 213 and 245 < x-bird <= 480
                    and not s.get("edge_attacks") and not s.get("boss") and self._limit("aim", 24)):
                return UP, "向上对准来鹰"
            if not 140 <= me["world_y"] <= 191:
                return
            if 215 < x-bird <= 480 and self._limit("bird", 85):
                return 0, "停止卷屏，等第一只鹰飞近"
            if not 146 <= x-bird <= 215:
                return
            self.bird = f
        age = f-self.bird
        if age < 10 and me["world_y"] < 186:
            return DOWN, "向下对准来鹰"
        if age < 12:
            return LEFT, "面向第一只鹰"
        if age < 28:
            return 0, "等鹰飞近"
        if age < 32 and me["mode"] == 2 and not me["vertical_offset"]:
            return B, "起跳迎鹰"
        if age < 42 and me["vertical_offset"] < 0:
            return (A if age >= 38 else 0), "空中点 A 取血匕首"

    def _knife(self, f, s, p, me):
        """Intercept the small upper cart before its driver dismounts."""
        if me["mode"] == 2:
            drop = next((d for d in s.get("drops", ()) if d.get("item_id") == KNIFE
                         and d.get("center_x") is not None and d.get("lane_y") is not None), None)
            if drop and self._limit("weapon", 130):
                return items.pickup(p, drop, f//4), "拾取巫刀"
        x, y = me["world_x"], me["world_y"]
        cam, rows = s["camera"], s.get("sprites", ())
        # The two smaller launchers flash behind the first pair of fences.
        # The later large, manned ballistas did not yield the knife.
        fences = [(u+cam["x"]+64, v+cam["y"]+74) for u, v, w, h, pal, _, shape in rows
                  if (w, h, pal, shape) == (128, 86, 8, 0x78BF9C)]
        for u, v, w, h, pal, _, shape in rows:
            if (w, h, pal, shape) == (144, 42, 6, 0x7842D4) and -w < u < 448 and -h < v < 224:
                tx, ty = u+cam["x"], v+cam["y"]+h
                if (ty <= 200 and 0 < tx-x <= 175
                        and any(40 <= tx-bx <= 130 and 0 <= by-ty <= 20 for bx, by in fences)):
                    self.knife_cart = f, tx, ty
        cart = getattr(self, "knife_cart", None)
        # Both Pang Tongs can break the upper fence before the cart
        # scrolls in. Ordinary Pang Tong needs the nearer, lower approach
        # when the camera lags. A visible cart takes priority.
        entry = getattr(self, "knife_fence", None)
        screen_x = x - cam["x"]
        near = self.role == 8 and 350 <= screen_x < 384
        edge = self.role == 19 and 384 <= screen_x < 448
        if (near or edge) and not cart and not entry and me["mode"] == 2:
            for bx, by in fences:
                if near and (bx-x > 76 or not 10 <= y-by <= 32):
                    continue
                if (0 < bx-x <= 118 and by <= 204 and abs(y-by) <= 46
                        and any(abs(lx-bx) <= 22 and 44 <= ly-by <= 64 for lx, ly in fences)):
                    self.knife_fence = entry = f, bx, by
                    break
        if entry and self.role in (8, 19):
            start, bx, by = entry
            age = f - start
            # The upper cart can flash into view during the last swing.
            # Finish one more attack if it is still on our line after a block.
            if (self.role == 19 and 300 <= age < 330 and abs(y-by) <= 8
                    and any((w, h, pal, shape) == (144, 42, 6, 0x7842D4)
                            and -w < u < 448 and -h < v < 224
                            and 25 <= u+cam["x"]-bx <= 85
                            and -12 <= u+cam["x"]-x <= 36
                            and abs(v+cam["y"]+h-by) <= 8
                            for u, v, w, h, pal, _, shape in rows)):
                self.last_upper_cart = f
            seen = getattr(self, "last_upper_cart", None)
            late = (self.role == 19 and 330 <= age < 378 and seen is not None
                    and 0 <= f-seen <= 48 and abs(y-by) <= 8 and 20 <= x-bx <= 93)
            if ((0 <= age < 330 or late) and bx-118 <= x <= bx+112 and abs(y-by) <= 46
                    and me["mode"] in (2, 3, 6)):
                if abs(y-by) > 3:
                    return (UP if y > by else DOWN), "跟住上栅栏脚线，等小弩车入画"
                if reactions.face_left(s, p) is not False:
                    return RIGHT, "转向上栅栏和小弩车"
                return ((RIGHT if x < bx+98 else 0) | (A if age % 8 < 4 else 0),
                        "沿上栅栏迎击小弩车")
            return
        if not cart or f-cart[0] > 100 or x > cart[1]+62 or abs(y-cart[2]) > 54:
            return
        if getattr(self, "knife_start", None) is None:
            if me["mode"] != 2:
                return
            self.knife_start = f
        age = f-self.knife_start
        if age >= 330 or me["mode"] not in (2, 3, 6):
            return
        # Aiming directly at the wheels can pin the feet against the stakes.
        goal = cart[2]+9
        if abs(y-goal) > 3:
            return (UP if y > goal else DOWN), "对准上方小弩车旁的栅栏"
        if reactions.face_left(s, p) is not False:
            return RIGHT, "朝向上方小弩车"
        return ((RIGHT if x < cart[1]+65 else 0) | (A if age % 8 < 4 else 0),
                "打穿上方栅栏和小弩车")

    def _fence(self, f, s, p, me, combat, motion):
        cam = s["camera"]
        x, y = me["world_x"], me["world_y"]
        rows = []
        for u, v, w, h, pal, flip, shape in s.get("sprites", ()):
            if (w, h, pal, shape) == (128, 86, 8, 0x78BF9C):
                bx, by = u+64+cam["x"], v+74+cam["y"]
                if 8 <= bx-x <= 115:
                    rows.append((abs(by-y), bx, by))
        if not rows:
            return
        gap, bx, by = min(rows)
        # Soldiers on the far side cannot be reached before breaking the
        # obstacle. A live soldier on our side still goes to combat.
        for e in s.get("enemies", ()):
            if _target(e, combat, motion) and motion[e["slot"]+27]["world_x"] <= bx:
                return
        if not self._limit(("fence", bx, by), 250):
            return self._recover_fence(f, s, p, me, combat, motion, bx, by)
        if gap > 19:
            return (UP if by < y else DOWN), "对齐木栅栏"
        if bx-x > 65 or reactions.face_left(s, p):
            return RIGHT, "靠近木栅栏"
        # Leave a neutral edge after each attack. A held direction turns
        # Zhao Yun's basic into a moving strike and can wedge him between rows.
        return _tap(f), "站稳攻击木栅栏"

    def _unpin(self, f, s, me, combat, motion):
        # At the bottom post even holding UP can leave both feet locked.
        # Only back out when we have seen the way forward, a real fence
        # and stationary footing. Recheck the retreat path every frame.
        prev = getattr(self, "snag", None)
        self.snag = None
        x, y = me["world_x"], me["world_y"]
        cx, cy = s["camera"]["x"], s["camera"]["y"]
        if (s.get("section_signal") != 2 or x-cx < 85 or s.get("enemies")
                or s.get("edge_attacks") or s.get("transition")):
            return
        for slot in range(28, 36):
            if not combat.get(slot, {}).get("hp"):
                continue
            other = motion.get(slot, {})
            if (not positioned(other) or other["world_x"]-cx < 464
                    or other["mode"] in (3, 6)):
                return
        posts = [(u+64+cx, v+74+cy) for u, v, w, h, pal, _, shape in s.get("sprites", ())
                 if (w, h, pal, shape) == (128, 86, 8, 0x78BF9C)]
        if prev and prev[0] == f-1 and prev[-1] is not None:
            _, marker, _, since = prev
            bx, by, ox, oy, cam = marker
            if ((bx, by) in posts and cam == (cx, cy) and 0 <= ox-x < 28
                    and 0 <= oy-y <= 24 and f-since < 20):
                self.snag = f, marker, None, since
                return LEFT | UP, "退出下沿木栅栏的夹角"
            return
        for bx, by in posts:
            if (not 8 <= bx-x <= 65 or abs(by-y) > 12
                    or self.limits.get(("fence", bx, by), 0) <= 250):
                continue
            marker = bx, by, x, y, (cx, cy)
            start = prev[2] if prev and prev[:2] == (f-1, marker) else f
            self.snag = f, marker, start, None
            if (f-start >= 36 and any(tuple(row) == (369, 135, 80, 28, 7, 0, 0x5682B5)
                                      for row in s.get("sprites", ()))
                    and self._limit(("back out", bx, by), 2)):
                self.snag = f, marker, None, f
                return LEFT | UP, "退出下沿木栅栏的夹角"
            return

    def _recover_fence(self, f, s, p, me, combat, motion, bx, by):
        # The lower row can pin the player against its corner. On the
        # clipped edge UP cannot budge the feet, but standing A still hits.
        # The regular budget may already be spent before the last enemy exits.
        x, y = me["world_x"], me["world_y"]
        if (s.get("section_signal") != 2 or p.get("clipped_edge") != "bottom"
                or s.get("enemies") or s.get("edge_attacks")
                or bx-x > 65 or abs(by-y) > 12):
            return
        cx = s["camera"]["x"]
        for i in range(28, 36):
            if not combat.get(i, {}).get("hp"):
                continue
            b = motion.get(i, {})
            if (not positioned(b) or -16 <= b["world_x"]-cx <= 464
                    or b.get("mode") in (3, 6)):
                return
        marker = bx, by, x, y, cx
        prev, start, key = getattr(self, "blocked_fence", None) or (None, None, None)
        if prev != f-1 or key != marker:
            start = f
        self.blocked_fence = f, start, marker
        if f-start < 12 or not any(tuple(r) == (369, 135, 80, 28, 7, 0, 0x5682B5)
                                  for r in s.get("sprites", ())):
            return
        if self._limit(("retry", bx, by), 6):
            return (RIGHT if reactions.face_left(s, p) else A), "下沿受阻，打破右箭头前的木栅栏"

    def _street(self, f, s, combat, motion, me, enemies):
        cam = s["camera"]
        x, y = me["world_x"], me["world_y"]
        if s.get("boss") or enemies:
            return
        # A real body clipped below the viewport can keep the alley locked.
        if s.get("section_signal") == 2:
            for k in range(28, 36):
                a, b = combat.get(k, {}), motion.get(k, {})
                if a.get("role") != 59 or not a.get("hp") or not positioned(b):
                    continue
                sx, sy = b["world_x"]-cam["x"], b["world_y"]
                if (-20 <= sx <= 448 and b["world_x"] <= 1250 and 220 <= sy <= 250 and any(
                        pal == 12 and h >= 16 and -w < u < 448 and -h < v < 224
                        and abs(u+w//2-sx) <= 55 for u, v, w, h, pal, _, _ in s.get("sprites", ()))
                        and self._limit("infantry", 240)):
                    dx, dy = b["world_x"]-x, sy-y
                    if abs(dy) > 8:
                        return (DOWN if dy > 0 else UP), "对准下沿残兵"
                    return (LEFT if dx < 0 else RIGHT) | (_tap(f) if abs(dx) < 95 else 0), "清理下沿残兵"
        if s.get("section_signal") not in (2, 3):
            return
        for bx, by in sorted(_ballistas(s), key=lambda z: z[1]):
            if not self._limit(("cart", by > 210), 240):
                continue
            dx, dy = bx-x, by-y
            side = RIGHT if dx > 0 else LEFT
            if abs(dy) > 6:
                return (UP if dy < 0 else DOWN) | (side if abs(dx) > 105 else 0), "对准新野弩车"
            return side | (_tap(f) if abs(dx) <= 100 else 0), "先破上弩车" if by <= 210 else "清理下弩车"
        if (s.get("section_signal") == 3 and cam["x"] >= 1130 and x-cam["x"] >= 295
                and not s.get("drops") and not s.get("chests") and self._limit("leave", 180)):
            return RIGHT | (UP if y > 199 else 0), "绕开下沿出城"

    def _river(self, f, s, combat, motion, p, me):
        gate, boss = s.get("dam") or {}, s.get("boss") or {}
        stage = gate.get("stage")
        slot = next((j for j in range(28, 36) if boss.get("slot") in (None, j-27)
                     and combat.get(j, {}).get("role") == 26 == combat[j].get("form")
                     and combat[j].get("hp")), None)
        if (stage not in (0, 1, 2) or slot is None or boss.get("name") != "曹仁"
                or not positioned(motion.get(slot, {})) or not gate.get("xywh")):
            self.cast = None
            return
        foe = motion[slot]
        if self.gate is None or self.gate[1] != stage:
            self.gate = f, stage
        if f-self.gate[0] >= 300 or combat[slot]["hp"] <= 176:
            self.cast = None
            return
        x, y = me["world_x"], me["world_y"]
        goal = gate["xywh"][0]+s["camera"]["x"]
        if (me["mode"] == 2 and not me["vertical_offset"] and y >= 214
                and 95 <= x-goal <= 203 and self._limit(("lower", stage), 100)):
            self.cast = None
            return RIGHT | (_tap(f-self.gate[0])), "水闸下沿受阻，向右破闸"
        if self.entry is None and combat[slot]["hp"] == 704 and foe["mode"] == 1 and foe["vertical_offset"] < 0:
            self.entry = f, y, DOWN if y < 200 else UP
        if self.entry and f-self.entry[0] < 58 and foe["mode"] == 1:
            age = f-self.entry[0]
            if age < 29:
                return 0, "曹仁入场，等起跳锁定"
            if abs(y-self.entry[1]) < 49:
                return self.entry[2], "错开曹仁入场落点"
        if me["mode"] != 2 or me["vertical_offset"] or not reactions.ready(p):
            self.cast = None
            return
        if self.cast is not None:
            start, hp, skill = self.cast
            key = motion_key(skill, RIGHT, f-start)
            if hp == combat[36]["hp"] and key is not None:
                return key, "破闸 " + skill
            self.cast = None
            return 0, "核对水闸变化"
        skill = STYLES[self.role].finish
        reach = 49 if self.role in (2, 13) else 30
        key = _near(x, goal-reach, 14) | (UP if y > 160 else DOWN if y < 144 else 0)
        if key:
            return key, "白河水闸对线"
        if reactions.face_left(s, p) is not False:
            return RIGHT, "面向水闸"
        if f < self.next_hit:
            return 0, "核对水闸变化"
        self.cast = f, combat[36]["hp"], skill
        self.next_hit = f+23
        return motion_key(skill, RIGHT, 0), "破闸 " + skill

