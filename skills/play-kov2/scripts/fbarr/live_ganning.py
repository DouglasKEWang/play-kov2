"""Gan Ning counterplay for the Wu ship and its two cabin routes."""
if __package__:
    from .live_items import VECTOR, XIAHOU_SEAL, item_ready
    from .live_menghuo import clear_line
    from .live_moves import motion_key
    from .live_special import SPEARS
    from .live_throw import GOLD, LOTUS, WATER, bag, positioned, standing
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left, ready
else:
    from live_items import VECTOR, XIAHOU_SEAL, item_ready
    from live_menghuo import clear_line
    from live_moves import motion_key
    from live_special import SPEARS
    from live_throw import GOLD, LOTUS, WATER, bag, positioned, standing
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from reactions import face_left, ready


class CabinReturn:
    """Some deck and hold exits land at the right edge of Gan Ning’s ship."""
    def __init__(self):
        self.since = None
        self.retry = 0
        self.active = False
        self.starboard = False

    def step(self, f, s, combat, motion):
        team = s.get("players", {})
        camera = (s.get("camera") or {}).get("x")
        if ((s.get("chapter"), s.get("phase_byte")) != (4, 9)
                or set(team) != {1, 2} or type(camera) is not int
                or any(s.get(k) for k in ("prompt", "transition", "pause_combat",
                                           "position_suspended", "exit_hint", "second_boss",
                                           "boss", "enemies"))
                or any(combat.get(k, {}).get("hp") for k in (38, 39))
                or any(v.get("role") == 35 and v.get("hp") for k, v in combat.items() if 28 <= k <= 35)):
            self.active, self.since = False, None
            return False
        offsets = []
        for seat, role in ((1, 5), (2, 13)):
            actor, body = combat.get(35 + seat, {}), motion.get(35 + seat, {})
            if (not actor.get("hp") or actor.get("role") != role or actor.get("form") != role
                    or not team[seat].get("panel_closed") or not team[seat].get("position_valid")
                    or not positioned(body) or body["mode"] != 2 or body["vertical_offset"]):
                self.active, self.since = False, None
                return False
            offsets.append(body["world_x"] - camera)
        if min(offsets) < 0 or max(offsets) > 448:
            self.active, self.since = False, None
            return False
        # The lower deck and the starboard hold can both land beyond the
        # central wall. Later waves scroll the camera back.
        if camera >= 560 and min(offsets) >= 392:
            self.starboard = True
        if not self.starboard:
            return False
        if self.active:
            self.active = max(offsets) >= 128 and camera >= 84
        elif camera > 180 and min(offsets) >= 392 and f >= self.retry:
            if self.since is None:
                self.since = f
            if f - self.since >= 18:
                self.active, self.since, self.retry = True, None, f + 256
        else:
            self.since = None
        return self.active


def cabin_guard(s, combat, motion, keys):
    """Do not cross two attacks through Gan Ning's rising or landing cut."""
    together = keys == (A, A)
    if ((s.get("chapter"), s.get("phase_byte")) != (4, 9) or not together and keys[1] != UP | A
            or any(s.get(k) for k in ("transition", "prompt", "pause_combat", "position_suspended"))
            or set(s.get("players", {})) != {1, 2}):
        return
    pair = s["players"]
    falling = keys == (0, UP | A) and combat.get(36, {}).get("hp") == 0
    if falling:
        weapon, shape = "0x024C", 0x329FBB
    else:
        weapon, shape = ("0x024C", 0x33F942) if together else ("0x0262", 0x329BB8)
    if ((pair[1].get("weapon_id_hint"), pair[2].get("weapon_id_hint")) != (weapon, "0x0243")
            or not all(p.get("panel_closed") and p.get("position_valid") for p in pair.values())
            or not any(e.get("slot") == 1 and e.get("shape") == shape for e in s.get("enemies", ()))):
        return
    for slot, role in ((28, 35), (36, 5), (37, 13)):
        body = combat.get(slot, {})
        if (body.get("role") != role or body.get("form") != role
                or not positioned(motion.get(slot, {}))):
            return
        if not (falling and slot == 36) and (not body.get("hp") or motion[slot]["vertical_offset"]):
            return
    enemy, front, spear = (motion[i] for i in (28, 36, 37))
    if enemy["mode"] != 3 or spear["mode"] != 2:
        return
    dx = enemy["world_x"] - front["world_x"]
    rear = enemy["world_x"] - spear["world_x"]
    side = RIGHT if dx > 0 else LEFT
    gap = max(abs(enemy["world_y"] - p["world_y"]) for p in (front, spear))
    if falling:
        # The defeated scholar is still bouncing through the rising
        # blade. Let him land before committing to a launcher behind him.
        if (front["mode"] == 8 and front["vertical_offset"] < 0
                and dx * rear > 0 and 48 < abs(dx) < abs(rear) <= 158 and gap <= 20):
            return side | C
    elif together:
        if (front["mode"] == 3 and dx * rear > 0 and abs(dx) <= 74
                and 82 <= abs(rear) <= 152 and gap <= 19):
            return side | C
    elif (front["mode"] in (2, 6) and dx * rear > 0 and 20 < abs(dx) <= 102
            and max(abs(dx), 50) < abs(rear) <= 158 and gap <= 20
            and keys[0] in (DOWN | side, side | A)):
        return side | C


NOTES = {"46B": "血赵云用猛龙出闸追击甘宁", "28B": "血赵云用子龙朱雀接浮空",
         "28A": "血赵云用大鹏展翅截甘宁拔刀",
         "236A": "血赵云用梨花刺追甘宁落点", "236B": "血赵云日月双华截甘宁起身拔刀"}


DRAW = (0x3297A0, 0x329BB8, 0x329FBB, 0x32A3A8, 0x32A84B)
SWING = 0x32AD2D


def _contact(s, combat, motion, pair, targets, *, recovered=False, dodge=False):
    p = pair.get(2)
    me, boss = combat.get(37, {}), combat.get(28, {})
    hero, foe = motion.get(37, {}), motion.get(28, {})
    if (s.get("chapter") != 4 or s.get("phase_byte") != 10 or set(s.get("players", {})) != {2}
            or any(s.get(k) for k in ("prompt", "exit_hint", "transition", "pause_combat",
                                      "position_suspended", "second_boss"))
            or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
            or not ready(p) or not standing(p, hero) or p.get("character_id") != 11
            or p.get("lives_with_current") != 1 or p.get("weapon_id_hint") not in SPEARS
            or type(p.get("gauge_full")) is not int or p["gauge_full"] not in range(6)
            or me.get("role") != 13 or me.get("form") != 13 or not 0 < (me.get("hp") or 0) <= 72
            or boss.get("role") != 35 or (boss.get("hp") or 0) <= 1 or not positioned(foe)
            or foe["mode"] not in (2, 3, 8)):
        return
    if foe["mode"] == 3:
        # Gan Ning can start drawing his weapon between the backward tap
        # and forward+B. By the final swing (0x32AD2D), it is too late.
        poses = DRAW + (SWING,) if dodge else DRAW
        if (not (recovered or dodge) or foe["vertical_offset"] or boss.get("form") != 35
                or not any(t.get("slot") == 1 and t.get("shape") in poses for t in targets)):
            return
    # A launched target can leave the sprite list. Permit only a meterless
    # follow-up when the HUD and the live body still agree on Gan Ning.
    if not any(t.get("slot") == 1 for t in targets):
        if (p["gauge_full"] or foe["mode"] != 8 or not isinstance(s.get("boss"), dict)
                or s["boss"].get("name") != "甘宁"):
            return
    dx, dy = foe["world_x"] - hero["world_x"], foe["world_y"] - hero["world_y"]
    identity = p["weapon_id_hint"], p["gauge_full"], me["hp"], boss["hp"]
    return identity, dx, abs(dy)


def _choose(bars, hp, dx, gap, motion, targets, continuing):
    boss = motion[28]
    z, down = boss["vertical_offset"], boss["mode"] == 8
    distance = abs(dx)
    if not bars:
        if (hp <= 18 and down and -248 <= z <= -18
                and 60 <= distance <= (236 if continuing else 210) and gap <= (16 if continuing else 10)):
            return "236A"
        return
    if down and bars <= 2:
        if (-126 <= z <= -18 and 12 <= distance <= (137 if continuing else 104)
                and gap <= (22 if continuing else 13)):
            return "28B"
    elif not z and 12 <= distance <= 116 and gap <= 14 and clear_line(motion[37], motion, targets, 28, dx):
        return "46B"


class ShipSpear:
    """Guard and supply actions take priority. Recheck every input through A or B."""

    quick = False

    def __init__(self):
        self.frame = self.cast = self.wait = None
        self.retry = 0
        self.recovered = False
        self.landing = None

    @staticmethod
    def exposed(s, combat, motion):
        """At a fresh entrance the unstocked spear has no gold bead to aim."""
        p = s.get("players", {}).get(2, {})
        me, boss = combat.get(37, {}), combat.get(28, {})
        if (s.get("second_boss") or p.get("character_id") != 11 or p.get("gauge_full") not in (3, 4)
                or me.get("role") != 13 or me.get("form") != 13 or not 0 < (me.get("hp") or 0) <= 10
                or motion.get(28, {}).get("mode") != 1 or not 680 <= (boss.get("hp") or 0) <= 704):
            return False
        stock = bag(p)
        return stock is not None and not stock.get(WATER) and not stock.get(GOLD)

    def poll(self, f, s, combat, motion, pair, targets, *, busy=False, chain=False, militia=False):
        active, wait = (self.cast, self.wait) if self.frame == f - 1 else (None, None)
        landing = getattr(self, "landing", None) if self.frame == f - 1 else None
        self.frame, self.cast, self.wait, self.landing = f, None, None, None
        if busy:
            return
        recovered = getattr(self, "recovered", False)
        p = pair.get(2, {})
        dodge = (not recovered and motion.get(28, {}).get("mode") == 3
                 and p.get("gauge_full") in (0, 1) and p.get("weapon_id_hint") == "0x0243"
                 and 8 < (combat.get(37, {}).get("hp") or 0) <= 20 and p.get("panel_closed")
                 and (stock := bag(p)) is not None and not stock.get(WATER)
                 and (p["gauge_full"] == 1 or bool(stock.get(GOLD))))
        counter = (militia and p.get("weapon_id_hint") == "0x0243" and p.get("gauge_full") == 0
                   and 0 < (combat.get(37, {}).get("hp") or 0) <= 8
                   and 1 < (combat.get(28, {}).get("hp") or 0) <= 176
                   and motion.get(28, {}).get("mode") == 3)
        contact = _contact(s, combat, motion, pair, targets, recovered=recovered or counter, dodge=dodge)
        if contact is None:
            return
        identity, dx, gap = contact
        _, bars, _, hp = identity
        facing = face_left(s, pair[2])
        if facing is None:
            return
        side = LEFT if dx < 0 else RIGHT
        if dodge:
            # Starting a long input during the last sweep trades with the blade.
            # Keep the vertical gap through the swing instead of re-aiming early.
            if abs(dx) > 134 or gap > 68:
                return
            if gap >= 36:
                return 0, "血赵云等甘宁收刀，保持错线"
            y = motion[37]["world_y"]
            dy = motion[28]["world_y"] - y
            key = UP if dy > 0 or not dy and y >= 190 else DOWN
            return key, "血赵云错开甘宁拔刀"
        # Only the confirmed draw poses in _contact reach here in mode 3.
        # Release the approach while there is still room to stop safely.
        if (self.quick and not active and bars <= 1 and motion[28]["mode"] == 3
                and 142 <= abs(dx) <= 228 and gap <= 25):
            return 0, "甘宁拔刀，先停步保持枪距"
        move = _choose(bars, hp, dx, gap, motion, targets, active is not None)
        # The militia can carry Gan Ning across the player. Only punish
        # the exposed back at the start of a draw, never a frontal swing.
        if (counter and 24 <= abs(dx) <= 110 and gap <= 18 and p.get("panel_closed")
                and any(t.get("slot") == 1 and t.get("shape") in (DRAW if active else DRAW[:2])
                        and face_left(s, t) == (dx < 0) for t in targets)):
            move = "28A"
        # A low, distant launch will end before the spear can connect.
        # Close to roughly one pole length, then catch the grounded draw.
        # Only close this way with enough health for an A+B escape.
        chase = (recovered and not self.quick and bars == 2 and hp > 215
                 and identity[0] == "0x0243" and 8 < identity[2] <= 20 and pair[2].get("panel_closed")
                 and (stock := bag(pair[2])) is not None and not stock.get(WATER) and not stock.get(GOLD))
        closing = landing is not None and landing[1:] == (identity, side)
        if chase and not active and motion[28]["mode"] == 8 and f >= self.retry:
            z = motion[28]["vertical_offset"]
            if (-32 <= z <= 0 and gap <= 15 and 12 <= abs(dx) <= 140
                    and (closing or abs(dx) > 70)):
                start = landing[0] if closing else f
                if f - start < 60:
                    self.landing = start, identity, side
                    if facing != (dx < 0) or abs(dx) > 70:
                        return side, "血赵云跟近甘宁落点"
                    return 0, "血赵云留气等甘宁起身"
        if (chase and motion[28]["mode"] == 3 and move == "46B" and abs(dx) <= 92
                and (closing or active and active[3] == "236B")):
            move = "236B"
        if active:
            # 猛龙出闸 turns away before B. Track the original side of the
            # opponent throughout the turn, not the changing player sprite.
            first, before, direction, command = active
            if ((identity, side, move) != (before, direction, command)
                    or move != "46B" and facing != (dx < 0)):
                return
        elif f < self.retry or (chain and move != "28A"):
            return
        elif move and facing == (dx < 0):
            first = f
            active = first, identity, side, move
            self.retry = f + (110 if bars else 55)
        elif (bars == 1 and motion[28]["mode"] == 8 and abs(motion[28]["vertical_offset"]) <= 110
              and abs(dx) <= 130 and gap <= 22):
            # Do not spend the last bar into a grounded opponent. Reevaluate
            # the instant he stands, a guard takes over or a short limit expires.
            self.wait = wait if wait is not None else f
            if f - self.wait < 96:
                if abs(dx) < 34:
                    back = RIGHT if dx < 0 else LEFT
                    return back, "血赵云拉开枪距，留最后一格气"
                return side if facing != (dx < 0) else 0, "血赵云留最后一格气，等甘宁起身"
            return
        else:
            return
        age = f - first
        if move == "46B" and self.quick:
            age += 1  # three frames back, then forward+B
        key = motion_key(move, side, age)
        if key is not None:
            self.cast = active
            return key, NOTES[move]


class ShipScholar:
    """Last-life Kongming on the stern. Only own a token that we selected."""

    def __init__(self):
        self.opened = self.waiting = self.command = self.align = None
        self.used = self.misses = self.next_bolt = 0
        self.before = None
        self.menu_sent = self.closed = self.picked = self.cancelled = False

    @staticmethod
    def _left(p):
        stacks = [row.get("count") for row in p.get("item_candidates", ())
                  if row.get("id") == XIAHOU_SEAL]
        if not stacks:
            return 0
        return stacks[0] if len(stacks) == 1 and type(stacks[0]) is int else None

    def _abort(self, p, *, close=False):
        owned = self.opened is not None and self.menu_sent and not self.closed
        self.opened = self.waiting = self.command = None
        self.cancelled = True
        if close and owned and p.get("open_panel") == "items":
            return C, "取消夏侯惇令，收起道具盘"

    def _use(self, f):
        self.waiting, self.opened, self.command = f, None, None
        return D, "孔明使用夏侯惇令，等次数和身份确认"

    def _wheel(self, f, s, p, gap, safe):
        elapsed = f - self.opened
        if not safe or gap < 180 or elapsed > 52 or self._left(p) != 2:
            return self._abort(p, close=True)
        if elapsed < 4:
            return 0, "孔明先松开方向"
        if elapsed == 4:
            if not p.get("panel_closed") or p.get("open_panel") or s.get("pause_combat"):
                return self._abort(p)
            self.menu_sent = True
            return C, "开道具盘找夏侯惇令"
        # Use fresh panel rows, then wait for the actual closed HUD.
        if elapsed < self.read_at:
            return 0, "核对夏侯惇令"
        if self.closed:
            if item_ready(s, 1, XIAHOU_SEAL, 2):
                return self._use(f)
            return self._abort(p)
        if p.get("open_panel") != "items":
            return self._abort(p)
        row = next((v for v in p.get("panel_slots", ())
                    if v.get("id") == XIAHOU_SEAL and v.get("count") == 2), None)
        self.read_at = elapsed + 8
        if row and row.get("selected"):
            self.closed = True
            return C, "夏侯惇令已选中，收盘"
        key = row and VECTOR.get(str(row.get("direction")))
        if not key or self.picked:
            return self._abort(p, close=True)
        self.picked = True
        return key, "选择夏侯惇令"

    def _roll(self, f, s, p, hero, foe, hp, dx, dy):
        gap, lane = abs(dx), abs(dy)
        side = LEFT if dx < 0 else RIGHT
        if self.command:
            start, move, direction = self.command
            key = motion_key(move, direction, f - start)
            if key is not None:
                return key, "夏侯惇翻天斩" if move == "28B" else "夏侯惇破空针"
            self.command = None
        if hero["mode"] != 2 or hero["vertical_offset"]:
            return
        if p.get("clipped_edge") == "bottom":
            return UP, "夏侯惇离开下船沿"
        if s.get("pause_combat") or foe["mode"] not in (2, 3, 8):
            return
        # The deck can block vertical movement. Only relax alignment when
        # repeated movement in the same direction fails to move our feet.
        y = hero["world_y"]
        stuck = self.align[1]+1 if self.align and self.align[0] == y and self.align[2] == (dy > 0) else 0
        self.align = None
        if lane > 7 and not (stuck >= 4 and lane <= 14):
            self.align = y, stuck, dy > 0
            return DOWN if dy > 0 else UP, "夏侯惇对准甘宁落点"
        if face_left(s, p) != (dx < 0) and gap >= 20:
            return side, "夏侯惇回身"
        if gap >= 350:
            return side, "夏侯惇缩短距离"
        if foe["mode"] == 8 and not foe["vertical_offset"] and 74 <= gap <= 183:
            pose = next((e.get("shape") for e in (*s.get("enemies", ()), *s.get("edge_attacks", ()))
                         if e.get("slot") == 1), None)
            if pose in (0x33366E, 0x33398A, 0x333CC7):
                return DOWN if dy <= 0 else UP, "甘宁起身，夏侯惇错线"
        # Keep the juggle while HP follows up. If repeated spins don't
        # connect, stop running through the target and change the attack.
        self.misses = self.misses + 1 if self.before == hp else 0
        self.before = hp
        move = "28B"
        if self.misses >= 4:
            move, self.misses = "236A", 0
        self.command = f, move, side
        return DOWN, "夏侯惇翻天斩" if move == "28B" else "夏侯惇破空针"

    def poll(self, f, s, combat, motion, *, busy=False, guarded=False):
        if self.cancelled:
            return
        # The portrait disappears during a real transformation. Do not
        # treat an empty HUD as a seat handoff or assume D succeeded.
        if not s.get("players") and self.opened is None:
            return
        me, boss = combat.get(36, {}), combat.get(28, {})
        hero, foe = motion.get(36, {}), motion.get(28, {})
        p = s.get("players", {}).get(1, {})
        if ((s.get("chapter"), s.get("phase_byte")) != (4, 10)
                or set(s.get("players", {})) != {1} or any(combat.get(i, {}).get("hp") for i in (37, 38, 39))
                or p.get("character_id") != 5 or p.get("lives_with_current") != 1
                or me.get("form") != 5 or not me.get("hp")
                or boss.get("role") != 35 or boss.get("form") != 35 or (boss.get("hp") or 0) < 2
                or any(s.get(k) for k in ("prompt", "transition", "second_boss", "exit_hint"))
                or busy):
            if self.used or self.opened is not None or self.waiting is not None:
                return self._abort(p)
            return
        if guarded:
            if self.opened is not None:
                return self._abort(p, close=True)
            self.command = None
            return
        if s.get("position_suspended") or not positioned(hero) or not positioned(foe):
            if self.opened is not None:
                return self._abort(p)
            return
        dx, dy = foe["world_x"] - hero["world_x"], foe["world_y"] - hero["world_y"]
        gap = abs(dx)
        general = me.get("role") == 29 and p.get("form_hint") == "夏侯惇"
        original = me.get("role") == 5 and p.get("weapon_id_hint") == "0x0248" and not p.get("form_hint")
        if self.waiting is not None:
            if f - self.waiting > 74:
                return self._abort(p)
            if not general or self._left(p) != 1 - self.used:
                return
            self.waiting = self.align = self.before = None
            self.used += 1
            self.misses = 0
        if general and self.used and not p.get("open_panel"):
            return self._roll(f, s, p, hero, foe, boss["hp"], dx, dy)
        free = hero["mode"] == 2 and not hero["vertical_offset"] and foe["mode"] in (2, 3, 8)
        if self.opened is not None:
            return self._wheel(f, s, p, gap, original and free and p.get("position_valid"))
        if (not original or p.get("open_panel") or not p.get("panel_closed")
                or not p.get("position_valid") or s.get("pause_combat")):
            return
        bars = p.get("gauge_full")
        if not self.used:
            # A second blade can catch the scholar turning back toward Gan
            # Ning. Escape forward only when both threats are behind him.
            if (free and bars == 0 and me["hp"] <= 8 and self._left(p) == 0
                    and 64 <= gap <= 180 and abs(dy) <= 20 and face_left(s, p) == (dx > 0)):
                for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
                    if e.get("slot") not in range(2, 9) or e.get("shape") != 0x509784:
                        continue
                    k = e["slot"] + 27
                    soldier = motion.get(k, {})
                    if (combat.get(k, {}).get("role") == 63 and combat[k].get("hp")
                            and positioned(soldier) and soldier["mode"] == 3 and not soldier["vertical_offset"]
                            and 150 <= (soldier["world_x"] - hero["world_x"]) * (1 if dx > 0 else -1) <= 230
                            and abs(soldier["world_y"] - hero["world_y"]) <= 12
                            and face_left(s, e) == (dx > 0)):
                        return (LEFT if dx > 0 else RIGHT) | B, "孔明向前脱离身后水兵突斩"
            # A lone scholar without meter or a token can interrupt Gan
            # Ning's approach without opening a menu. Never repeat D just
            # because the HUD has not yet reflected the throw.
            if (free and bars == 0 and 8 < me["hp"] <= 24 and self._left(p) == 0
                    and not getattr(self, "lotus_sent", False) and foe["mode"] == 2
                    and not foe["vertical_offset"] and 56 <= gap <= 120 and abs(dy) <= 24
                    and face_left(s, p) == (dx < 0) and item_ready(s, 1, LOTUS, 1)):
                self.lotus_sent = True
                return D, "普通孔明正面投铁莲花拦截甘宁"
            if free and gap >= 180 and type(bars) is int and 0 <= bars <= 1 and self._left(p) == 2:
                self.opened, self.read_at = f, 17
                return self._wheel(f, s, p, gap, True)
            return
        if self.command and self.command[1] == "46B":
            start, move, side = self.command
            key = motion_key(move, side, f - start)
            if key is not None:
                return key, "孔明落雷术"
        self.command = None
        if not free or type(bars) is not int or bars < 0:
            return
        if (self.used == 1 and not bars and gap >= 82 and item_ready(s, 1, XIAHOU_SEAL, 1)):
            return self._use(f)
        if (bars and gap <= 175 and abs(dy) <= 42 and foe["vertical_offset"] >= -35
                and f >= self.next_bolt):
            side = LEFT if face_left(s, p) else RIGHT
            self.command, self.next_bolt = (f, "46B", side), f + 315
            return motion_key("46B", side, 0), "孔明落雷术"
