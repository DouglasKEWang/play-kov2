"""Coordinate lifts on the Wei ship and at the axe ambush, China 204.

The paired exit works before acquiring a fan. The lift requires an equipped
fire fan and upgraded spear. No branch voting or inventory rotation.
"""
if __package__:
    from .live_items import HERB, VECTOR, item_ready
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .pgm import A, B, C, D, LEFT, RIGHT, UP, DOWN
    from .reactions import face_left, ready
else:
    from live_items import HERB, VECTOR, item_ready
    from live_moves import motion_key
    from live_throw import bag, positioned
    from pgm import A, B, C, D, LEFT, RIGHT, UP, DOWN
    from reactions import face_left, ready


BOOK = "0x0225"
NIU_SWEEP = (0x2B522C, 0x2B5546, 0x2B587E, 0x2B5BFC, 0x2B5F33, 0x2B6198, 0x2B64B4)
ROOMS = {(4, 15): ("牛金", 29, 30), (5, 0): ("徐晃", 28, 39)}


def follow_deck_exit(s, combat, motion):
    """The first jumper removes the arrow even if their partner is still on deck."""
    phase = s.get("phase_byte")
    # A quick crossing can advance the room before the section counter.
    # Phase 12 still requires exactly one jumper and one grounded partner.
    section = s.get("section_signal")
    early = phase == 12 and section == 1 and s.get("timer_hint") in range(1, 11)
    if (s.get("chapter") != 4 or phase not in (11, 12) or (section != 2 and not early)
            or any(s.get(k) for k in ("boss", "second_boss", "prompt", "chests", "transition",
                                     "enemies", "hit_lanes", "edge_attacks"))
            or any(combat.get(k, {}).get("hp") for k in (38, 39))
            or not 700 <= ((s.get("camera") or {}).get("x") or 0) <= 820):
        return
    ship = s.get("wei_ship") or {}
    if phase == 11:
        if (ship.get("area") != "deck" or (ship.get("ring") or {}).get("stage") != "flat"
                or s.get("timer_hint") not in range(1, 11)):
            return
    keys, jumped = [], 0
    for seat, hero, role in ((1, 5, 5), (2, 11, 13)):
        actor, feet = combat.get(35 + seat, {}), motion.get(35 + seat, {})
        if (not actor.get("hp") or actor.get("role") != role or actor.get("form") != role
                or not positioned(feet) or feet["mode"] != 2):
            return
        x, y = feet["world_x"], feet["world_y"]
        if phase == 12 and 300 <= y <= 360 and 1030 <= x <= 1440:
            jumped += 1
            keys.append(0)
            continue
        player = (s.get("players") or {}).get(seat) or {}
        if (player.get("character_id") != hero or player.get("open_panel") or player.get("form_hint")
                or not 1016 <= x <= 1184 or not 144 <= y <= 250 or feet["vertical_offset"]):
            return
        keys.append(DOWN | (LEFT if x > 1074 else RIGHT if x < 1055 else 0))
    if phase == 11 or jumped == 1:
        return tuple(keys)


def selected(p, item):
    stock = bag(p)
    if not stock or p.get("hud_item_id") != item or not p.get("panel_closed") or p.get("open_panel"):
        return False
    count = p.get("hud_item_count")
    return type(count) is int and count > 0 and stock.get(item) == count and (item != BOOK or count == 1)


def _known(team):
    return all((team.get(i) or {}).get("character_id") == hero and
               team[i].get("weapon_id_hint") == gear
               for i, hero, gear in ((1, 5, "0x024C"), (2, 11, "0x0243")))


def _idle(p, m):
    return ready(p) and m["mode"] == 2 and m["vertical_offset"] == 0


def _seats(s, c, m, *, opening):
    if any(c.get(n, {}).get("hp") for n in (38, 39)):
        return False
    for seat, role, hero, weapon in ((1, 5, 5, "0x024C"), (2, 13, 11, "0x0243")):
        body = c.get(35+seat, {})
        if (type(body.get("hp")) is not int or body["hp"] <= 0 or body.get("role") != role or body.get("form") != role
                or not positioned(m.get(35+seat, {}))):
            return False
        p = (s.get("players") or {}).get(seat)
        # Zhao Yun's portrait can briefly disappear after he starts the dive.
        if p and (p.get("form_hint") or p.get("open_panel") or p.get("character_id") not in (None, hero)
                  or p.get("weapon_id_hint") not in (None, weapon)):
            return False
        if opening and (not p or p.get("weapon_id_hint") != weapon or p.get("character_id") != hero
                        or not _idle(p, m[35+seat])):
            return False
    return True


class WeiRelay:
    """One attempt per officer. Use live battle-slot health throughout a lift."""
    def __init__(self):
        self.room = self.last = self.start = self.tap = self.done = None
        self.face = [False, False]
        self.step = None
        self.paid = self.landed = self.confirmed = False
        self.placed = [False, False]
        self.approach = self.meet = self.back = None
        self.sweep = self.rising = self.drake = None
        self.tried_drake = False
        self.wide_return = False
        self.walk_ins = 0
        self.axe_attempted = False
        self.axe_retreat = None
        self.retreat = None
        self.turned = set()
        self.wall = self.recast = False
        self.appeared = self.rear = self.finish = None

    def _stop(self):
        self.done = self.room
        self.start = self.tap = self.finish = None

    @staticmethod
    def _afford(team, niu):
        # Leave a bar for the second officer on the ship.
        low = 2 if niu else 1
        return all(type((team.get(i) or {}).get("gauge_full")) is int
                   and low <= team[i]["gauge_full"] <= 5 for i in (1, 2))

    def _niu_guard(self, f, s, c, m):
        """Track a single visible ground slash, a wake-up rush or a close recovery."""
        previous = getattr(self, "sweep", None)
        rising = getattr(self, "rising", None)
        drake = getattr(self, "drake", None)
        self.sweep = self.rising = self.drake = None
        team = s.get("players") or {}
        foe, feet = c.get(29, {}), m.get(29, {})
        panel = s.get("boss") or {}
        if (self.start is not None or s.get("chapter_signal") != 4
                or panel.get("name") != "牛金" or panel.get("slot") not in (None, 2)
                or any(s.get(k) for k in ("transition", "prompt", "pause_combat", "second_boss", "position_suspended"))
                or foe.get("role") != 30 or foe.get("form") != 30
                or type(foe.get("hp")) is not int or not 1 < foe["hp"] <= 704
                or not positioned(feet) or feet["vertical_offset"]
                or not _seats(s, c, m, opening=False)):
            return
        sprite = next((e for e in s.get("enemies", ()) if e.get("is_boss") and e.get("slot") == 2), {})
        shape = sprite.get("shape")
        if sprite.get("palette") != 13 or not shape:
            return
        if foe["hp"] <= 352 and (drake or _known(team)):
            response = self._niu_rise(f, s, c, m, shape, rising, drake)
            if response is not None:
                return response
        if feet["mode"] != 3 or shape not in NIU_SWEEP or not _known(team):
            return
        phase = NIU_SWEEP.index(shape)
        if previous is None or previous[0] != f-1:
            if phase:
                return
            first, health = f, [c[36]["hp"], c[37]["hp"]]
        else:
            _, first, old, hp, health = previous
            if foe["hp"] != hp or not old <= phase <= old+1:
                return
        # Keep a timed-out pose disarmed until it ends, even if its animation freezes.
        self.sweep = f, first, phase, foe["hp"], health
        if f-first >= 42:
            return
        keys = [0, 0]
        for index, slot in enumerate((36, 37)):
            player, pos = team[index+1], m[slot]
            if (not player.get("panel_closed") or pos["mode"] != 2 or pos["vertical_offset"]
                    or health[index] != c[slot]["hp"]):
                health[index] = None
                continue
            dx = feet["world_x"]-pos["world_x"]
            if abs(dx) <= 180 and abs(feet["world_y"]-pos["world_y"]) <= 15:
                keys[index] = (LEFT if dx < 0 else RIGHT) | C
        if any(keys):
            return "牛金贴身挥刀，正面格挡", *keys

    def _niu_rise(self, f, s, c, m, shape, rising, drake):
        feet = m[29]
        x, y, hp = feet["world_x"], feet["world_y"], c[29]["hp"]
        if feet["mode"] == 8 and shape == 0x2A5FE9:
            self.rising = f, x, hp
        # A charge straight from the ground can hit three frames after startup.
        if (rising and rising[0] == f-1 and hp == rising[2] and feet["mode"] == 3
                and shape == 0x2B1574):
            keys = [0, 0]
            for i, slot in enumerate((36, 37)):
                pos = m[slot]
                dx = x-pos["world_x"]
                if (dx*(rising[1]-x) > 0 and abs(dx) <= 96 and abs(y-pos["world_y"]) <= 22
                        and c[slot]["hp"] > 16 and pos["mode"] == 2 and not pos["vertical_offset"]
                        and s["players"][i+1].get("panel_closed")):
                    keys[i] = A | B
            if any(keys):
                return "牛金起身直冲，同线角色按 A+B 脱身", *keys
        # Spend at most one bar on a close recovery. Save at least two for Xu Huang.
        if feet["mode"] != 8 or shape not in (0x2A6393, 0x2A65C7, 0x2A67B3):
            return
        player, pos = (s.get("players") or {}).get(2) or {}, m[37]
        dx, life = x-pos["world_x"], (c[36]["hp"], c[37]["hp"])
        if not drake:
            if getattr(self, "tried_drake", False) or face_left(s, player) != (dx < 0):
                return
            drake = f, f-1, LEFT if dx < 0 else RIGHT, life, hp
        first, last, side, health, target = drake
        age = f-first
        if (last != f-1 or life != health or age >= 8 or pos["vertical_offset"]
                or pos["mode"] not in (2, 6) or player.get("open_panel")):
            return
        if age <= 4:
            # The back input can flip the sprite. Recheck the original lane, including the B frame.
            forward = -dx if side == LEFT else dx
            bars = player.get("gauge_full")
            if (hp != target or not 15 <= forward <= 80 or abs(y-pos["world_y"]) > 17
                    or pos["mode"] != 2 or not player.get("panel_closed") or not _known(s.get("players") or {})
                    or type(bars) is not int or not 3 <= bars <= 5):
                return
            self.tried_drake = True
        self.drake = first, f, side, life, target
        return "牛金近身起身，血赵云用猛龙出闸", 0, motion_key("46B", side, age)

    def _close_axe(self, f, s, c, m):
        """Make room above a close entrance. The regular lift still checks its own range."""
        retreat = getattr(self, "axe_retreat", None)
        self.axe_retreat = None
        if (self.start is not None or self.appeared is not None
                or (retreat is None and getattr(self, "axe_attempted", False))):
            return
        team, panel = s.get("players") or {}, s.get("boss") or {}
        boss, feet = c.get(28, {}), m.get(28, {})
        camera = (s.get("camera") or {}).get("x")
        if (panel.get("name") != "徐晃" or panel.get("slot") not in (None, 1)
                or s.get("chapter_signal") != 5 or type(camera) is not int
                or boss.get("role") != 39 or boss.get("form") != 39 or boss.get("hp") != 1056
                or not positioned(feet) or feet["mode"] != 1 or not _known(team)
                or not _seats(s, c, m, opening=False) or not self._afford(team, True)
                or any(s.get(k) for k in ("second_boss", "prompt", "pause_combat", "transition",
                                          "position_suspended"))
                or any(not team[i].get("panel_closed") or m[35+i]["mode"] != 2
                       or m[35+i]["vertical_offset"] for i in (1, 2))
                or team[2].get("hud_item_id") == BOOK or BOOK in (bag(team[2]) or {})):
            return
        hero, other = m[36], m[37]
        x, y = feet["world_x"], feet["world_y"]
        life = c[36]["hp"], c[37]["hp"]
        if retreat is None:
            if (not 0 < x-hero["world_x"] <= 112 or feet["vertical_offset"] >= -48
                    or abs(y-other["world_y"]) >= 24
                    or min(hero["world_x"], other["world_x"])-camera < 380):
                return
            self.axe_attempted = True
            # The camera pans back with us. Keep the original upper-lane targets fixed.
            retreat = f, f-1, life, camera
        first, last, health, origin = retreat
        if f != last+1 or health != life or f-first >= 115:
            return

        def back(pos, anchor, clearance):
            return ((LEFT if pos["world_x"]-origin > anchor else 0)
                    | (UP if pos["world_y"] > y-clearance else 0))

        first_keys, second_keys = back(hero, 144, 32), back(other, 192, 48)
        if first_keys or second_keys:
            self.axe_retreat = first, f, health, origin
            return "徐晃近身跳劈，两人退到上沿", first_keys, second_keys

    def poll(self, f, s, c, m):
        room = (s.get("chapter"), s.get("phase_byte"))
        if room not in ROOMS:
            self.axe_retreat = None
            self.sweep = self.rising = self.drake = None
            if self.start is not None:
                self._stop()
            return
        name, slot, role = ROOMS[room]
        if self.room != room:
            self.__init__()
            self.room = room
        if room == (4, 15):
            counter = self._niu_guard(f, s, c, m)
            if counter is not None:
                return counter
        if room == (5, 0) and self.start is None and not s.get("boss"):
            if not hasattr(self, "axe_seal"):
                self.axe_seal = AxeSeal()
            order = self.axe_seal.poll(f, s, c, m)
            if order is not None:
                return order
        if room == self.done:
            return
        if room == (5, 0):
            escape = self._close_axe(f, s, c, m)
            if escape is not None:
                return escape
        gap = self.last is not None and f != self.last+1
        self.last = f
        hero, other, foe = (m.get(k, {}) for k in (36, 37, slot))
        team = s.get("players") or {}
        panel, data = s.get("boss") or {}, c.get(slot, {})
        active = self.start is not None
        camera = (s.get("camera") or {}).get("x")
        good = (type(camera) is int and s.get("chapter_signal") == room[0] and not s.get("prompt") and not s.get("transition")
                and not s.get("second_boss") and panel.get("name") == name
                and panel.get("slot") in (None, slot-27) and data.get("role") == data.get("form") == role
                and type(data.get("hp")) is int and 1 < data["hp"] <= 1056 and positioned(foe)
                and _seats(s, c, m, opening=not active))
        if not good or (active and gap):
            if active:
                self._stop()
            return
        x, y, z = (foe[k] for k in ("world_x", "world_y", "vertical_offset"))
        niu = role == 30
        life = (c[36]["hp"], c[37]["hp"])
        hp = data["hp"]
        field = (s.get("effects") or {}).get("bagua")
        if not active:
            if (s.get("pause_combat") or s.get("position_suspended") or field
                    or hp < 700 or not self._afford(team, niu)):
                return
            dx, dy = x-hero["world_x"], y-hero["world_y"]
            book = selected(team[2], BOOK)
            if niu and hp == 1056 and book and foe["mode"] in (1, 2, 6) and not z:
                if self.approach is None:
                    self.approach = f
                if (f-self.approach <= 310 and 12 <= dx <= 300 and y >= 213
                        and 4 < dy < 105 and abs(other["world_x"]-x) <= 288
                        and not (self.retreat and foe["mode"] == 2 and dy <= 15 and dx < 76)):
                    anchor = hero["world_x"]-camera
                    if foe["mode"] == 1 and anchor < 316:
                        return "等船尾镜头停稳，留在上沿", 0, 0
                    if not self.meet:
                        if dx < 108 and foe["mode"] == 1:
                            self.retreat = (x-139, x-121)
                        self.meet = (hero["world_x"]+9, other["world_x"]+18) if dx > 116 else (0, 0)
                    if self.retreat:
                        def step(i, b):
                            if i not in self.turned and b["world_x"] > self.retreat[i]:
                                return DOWN | LEFT
                            self.turned.add(i)
                            if face_left(s, team[i+1]) is not False:
                                return DOWN | RIGHT
                            return DOWN
                        return "从牛金正下方退开，留出起手距离", step(0, hero), step(1, other)
                    return ("从上沿走到牛金脚线后方",
                            DOWN | (RIGHT if hero["world_x"] < self.meet[0] else 0),
                            DOWN | (RIGHT if other["world_x"] < self.meet[1] else 0))
            if not niu and hp == 1056 and 10 < dy < 83 and y-other["world_y"] >= 24:
                anchor = other["world_x"]-camera
                if foe["mode"] == 1 and dx > 112:
                    if self.appeared is None:
                        self.appeared = f
                    if f-self.appeared < 138:
                        # Back out of his jumping axe. Keep the second player above the lane.
                        if self.rear is None and book and z < -48 and anchor < 341:
                            return "徐晃跳劈，血赵云先把斧头引向外侧", 0, RIGHT
                        self.rear = True
                        return ("普通孔明留在上方，血赵云回到中间", 0,
                                LEFT if anchor > (244 if book else 252) else 0)
                if (foe["mode"] == 2 and self.appeared is not None and f-self.appeared < 435
                        and ((book and (y < 242 or dx < 10)) or (not book and dx > 64))):
                    return "错开徐晃落地处，等他转身", 0, 0
            if not niu and hp == 1056 and foe["mode"] == 2 and not z and 30 < dy < 90:
                # Let the axe approach from the lower lane. Do not walk into his swing.
                if self.approach is None:
                    self.approach = f
                if (f-self.approach < 80 and (64 < dx <= 142 or book and -24 < dx < 10)
                        and abs(y-other["world_y"]) >= 26):
                    return "等徐晃走到两人下方", 0, 0
            if (z or foe["mode"] not in (2, 6) or panel.get("slot") != slot-27
                    or not 64 < x-camera < 420):
                return
            if niu:
                if not (30 <= dx <= 82 and abs(dy) <= 16 and 0 < x-other["world_x"] <= 85
                        and abs(y-other["world_y"]) < 23 and (foe["mode"] == 6 or self.retreat and foe["mode"] == 2)):
                    return
            elif (not 15 <= dy <= 78 or not (10 <= dx <= (40 if book else 64))
                  or abs(x-other["world_x"]) > 125 or y < 209):
                return
            self.start, self.team_hp, self.bars = f, life, team[1]["gauge_full"]
            self.book = book
        walk_ins = getattr(self, "walk_ins", 0)
        age = f-self.start
        if self.finish is not None:
            if f-self.finish.start > 1850:
                return self._stop()
            action = self.finish.poll(f, s, c, m)
            if action is None:
                self._stop()
            return action
        if life != self.team_hp or age > 705:
            return self._stop()
        if age < 8:
            if walk_ins and age <= 4 and (
                    not _seats(s, c, m, opening=True) or s.get("pause_combat")
                    or any(not team[i].get("panel_closed") for i in (1, 2))
                    or s.get("position_suspended") or field or hp != self.walk_life
                    or foe["mode"] != 2 or z or not 10 <= x-hero["world_x"] <= 64
                    or not 15 <= y-hero["world_y"] <= 84 or abs(x-other["world_x"]) > 125
                    or y-other["world_y"] <= 21 or not 64 < x-camera < 420
                    or panel.get("slot") != 1 or not self._afford(team, False)):
                return self._stop()
            if age == 4 and (not _known(team) or panel.get("slot") != slot-27
                             or not self.wall and (not self._afford(team, niu)
                                                   or hp < (350 if self.recast else 420 if walk_ins else 580))
                             or (self.wall and not self._afford(team, False))
                             or (self.wall and not self._afford_after(team.get(2), True))
                             or s.get("pause_combat")):
                return self._stop()
            return ("普通孔明八阵图，血赵云用孙子兵法" if self.book else "普通孔明八阵图，血赵云留位",
                    UP if age < 4 else DOWN | B, D if self.book and age == 0 else 0)
        bar = (team.get(1) or {}).get("gauge_full")
        self.paid |= type(bar) is int and 0 <= bar < self.bars
        if self.tap is None:
            if age > 260 or age > 32 and not (self.paid and field):
                return self._stop()
            if not field or foe["mode"] != 12 or age < 88:
                return "确认八阵图扣气和首领浮空", 0, 0
            ticks = field.get("stone_ticks")
            if type(ticks) is not int or ticks < 103:
                return self._stop()
            if not (_idle(team.get(1), hero) and (niu or _idle(team.get(2), other))):
                return "等待两人落地", 0, 0
            if niu:
                if self.retreat and not self.wall and ticks < 211 and y-hero["world_y"] > 9:
                    return "靠下对齐牛金的脚线", DOWN, 0
                if ticks > (121 if self.wall else 165):
                    return "等牛金从高处回落", 0, 0
                first = RIGHT if x-hero["world_x"] > (37 if self.wall else 39) else 0
                second = RIGHT if ((self.wall and x-other["world_x"] > 84)
                                 or self.retreat and not self.wall and x-other["world_x"] > 27) else 0
            else:
                if self.recast:
                    if ticks > 236:
                        return "等徐晃第二次落回枪尖高度", 0, 0
                    first = (RIGHT if x-hero["world_x"] > 39 else 0) | (DOWN if y-hero["world_y"] > 10 else 0)
                    second = (RIGHT if x-other["world_x"] > 42 and y-other["world_y"] < 26 else 0)
                    if y-other["world_y"] > 9:
                        second |= DOWN
                else:
                    first, second = self._place(f, s, hero, other, x, y)
            last_step = self.recast and x-other["world_x"] <= 45 and abs(y-other["world_y"]) <= 10
            if first or (second and not last_step):
                return "两人调脚线，留出向右弹飞的空间", first, second
            aim = (ticks <= 157 and -24 <= z <= -16) if niu else (
                ticks <= (130 if self.book else 131) and -16 <= z <= -13)
            if self.recast:
                aim = ticks <= 220 and -22 <= z <= -16
            elif walk_ins:
                # On a fresh ground approach the stones can release him before the lower arc.
                aim = ticks <= 160 and -20 <= z <= -13
            elif self.wall:
                aim = ticks <= 112 and -24 <= z <= -10
            if not aim:
                return "等首领低空定住", 0, 0
            aimed = _known(team) and all(
                18 <= x-b["world_x"] <= (90 if self.wall and i == 2 else 50)
                and abs(y-b["world_y"]) <= 13 and face_left(s, team[i]) is False
                for i, b in ((1, hero), (2, other)))
            if (not aimed
                    or not self._afford_after(team[2], niu) or panel.get("slot") != slot-27):
                return self._stop()
            self.tap, self.impact, self.x, self.y = f, hp, x, y
        dt = f-self.tap
        if dt < 4:
            return "普通孔明点一次普攻弹飞", A, (DOWN | RIGHT) if self.recast and dt == 0 else 0
        launch = 34 if self.wall else 29
        if dt < launch+8:
            if not field or abs(y-self.y) > 20 or hp < 48:
                return self._stop()
            if hp < self.impact and foe["mode"] == 8:
                self.landed = True
            if dt < launch:
                return "检查点按实扣和回弹", 0, 0
            if dt in (launch, launch+4) and (not _known(team) or not self.landed or z > -32
                                   or (x-self.x < 18 and not self.wall) or panel.get("slot") != slot-27
                                   or not self._afford_after(team.get(2), niu)
                                   or not _idle(team.get(2), other)
                                   or face_left(s, team[2]) is not False):
                return self._stop()
            self.launch_hp = hp
            return "血赵云子龙朱雀", 0, DOWN if dt < launch+4 else UP | B
        if hp < self.launch_hp:
            self.confirmed = True
        follow = dt-(79 if self.wall else 57 if niu else 77)
        if 0 <= follow < 12:
            one = team.get(1)
            if (not one or one.get("weapon_id_hint") != "0x024C" or not field
                    or not (0 < x-hero["world_x"] <= 208 and abs(y-hero["world_y"]) <= 20)
                    or not -40 <= z < 0 or (follow >= 8 and not self.confirmed)):
                return self._stop()
            return "子龙朱雀伤害中，五火神焰扇接迎风掸尘", (DOWN, DOWN | RIGHT, RIGHT | A)[follow//4], 0
        if dt > 90 and not self.confirmed:
            return self._stop()
        if not niu and ((self.recast and dt >= 174) or (self.book and dt >= 173)):
            if not (self.confirmed and hp < 660 and _known(team)
                    and team.get(2, {}).get("gauge_full") == 0):
                return self._stop()
            self.finish = AxeReturn(f, high=self.book)
            return self.finish.poll(f, s, c, m)
        if not (self.wall or self.recast) and dt >= (162 if niu else 173):
            if self.back is None:
                self.back = f
                self.corner = x
            if niu and 240 <= hp <= 620 and self.book and self._afford(team, False) and x == self.corner:
                # Keep the spear's last bar for the next officer.
                if not _known(team) or not self._afford_after(team.get(2), True):
                    return self._stop()
                if abs(y-hero["world_y"]) <= 12 and f-self.back <= 55:
                    remaining = (s.get("effects") or {}).get("shared_status_ticks")
                    if (z == 0 and foe["mode"] == 8 and 36 <= x-hero["world_x"] <= 80
                            and (remaining is None or type(remaining) is int and remaining <= 4)):
                        self.wall, self.book = True, False
                        self.landed = self.paid = self.confirmed = False
                        self.tap, self.start = None, f
                        self.bars = team[1]["gauge_full"]
                        return "确认牛金碰壁，八阵图接落地", UP, 0
                    return ("牛金贴墙，两人给落点让位",
                            LEFT if x-hero["world_x"] < 40 else 0,
                            LEFT if x-other["world_x"] < 78 else 0)
            if not niu and (hp > 100 or walk_ins):
                if f-self.back <= 55:
                    return ("避开徐晃回身，向上错线",
                            (UP | LEFT) if y-hero["world_y"] < 29 else (RIGHT if face_left(s, team.get(1) or {}) else 0),
                            (UP | LEFT) if y-other["world_y"] < 42 else (RIGHT if face_left(s, team.get(2) or {}) or
                                other["world_x"] < hero["world_x"]-3 else 0))
                dx, dy = x-hero["world_x"], y-hero["world_y"]
                # A long launch can carry him well beyond the visible right edge.
                # Keep his combat slot while the HUD has no sprite. Never cast off-screen.
                if (self.confirmed and self.landed and self.paid and not field and not self.book
                        and 330 < dx <= 365 and 448 <= x-camera <= 630 and foe["mode"] == 8
                        and dy > 18 and y-other["world_y"] > 21):
                    self.wide_return = True
                wide = getattr(self, "wide_return", False)
                if wide and (s.get("pause_combat") or s.get("position_suspended") or not _known(team)):
                    return self._stop()
                if (wide and walk_ins and self.confirmed and 1 < hp <= 180 and not field
                        and foe["mode"] == 8 and 170 < dx <= 365 and dy > 18 and y-other["world_y"] > 21
                        and all(type(team[i].get("gauge_full")) is int and team[i]["gauge_full"] == 0
                                for i in (1, 2))
                        and selected(team[2], "0x022D") and _seats(s, c, m, opening=True)):
                    self.finish = AxeLotus(f)
                    return self.finish.poll(f, s, c, m)
                if (f-self.back <= 244 and hp >= 420 and self._afford(team, False) and not field
                        and 55 < dx <= (365 if wide else 330) and dy > 18 and y-other["world_y"] > 21):
                    if (wide and walk_ins < 2 and self.confirmed and self.landed and self.paid
                            and foe["mode"] == 2 and not z and dx <= 64 and dy <= 78
                            and abs(x-other["world_x"]) <= 125 and y >= 209
                            and 64 < x-camera < 420 and panel.get("slot") == 1
                            and _seats(s, c, m, opening=True)
                            and all(team[i].get("panel_closed") for i in (1, 2))):
                        self.walk_life, self.walk_ins = hp, walk_ins + 1
                        self.landed = self.paid = self.confirmed = False
                        self.tap = self.step = self.back = None
                        self.placed, self.face = [False, False], [False, False]
                        self.start, self.bars = f, team[1]["gauge_full"]
                        return "徐晃走到下方，八阵图拦回身", UP, 0
                    if not walk_ins and foe["mode"] == 2 and -86 <= z <= -70 and dx < 108 and dy <= 25:
                        if (s.get("pause_combat") or not _seats(s, c, m, opening=True)
                                or panel.get("slot") != slot-27):
                            return self._stop()
                        self.recast = True
                        self.landed = self.paid = self.confirmed = False
                        self.tap, self.start = None, f
                        self.bars = team[1]["gauge_full"]
                        return "徐晃跳回两人下方，八阵图接回身", UP, 0
                    if foe["mode"] in (8, 3, 2):
                        return "徐晃仍在回身挥斧，不追到右下角", 0, 0
            return self._stop()
        if dt > 177:
            return self._stop()
        return "观察子龙朱雀连击和落点", 0, 0

    @staticmethod
    def _afford_after(p, niu):
        return bool(p) and type(p.get("gauge_full")) is int and (2 if niu else 1) <= p["gauge_full"] <= 5

    def _place(self, f, s, hero, other, x, y):
        if self.step and f < self.step:
            return self.moving
        move = []
        for i, b in enumerate((hero, other)):
            dx, dy = x-40-b["world_x"], y-(11-i)-b["world_y"]
            if self.placed[i] and abs(dx) <= 8 and abs(dy) <= 6:
                key = 0
            elif abs(dx) > 5:
                key = RIGHT if dx > 0 else LEFT
                self.face[i] = dx > 0
            elif not self.face[i]:
                key, self.face[i] = RIGHT, True
            elif abs(dy) > 2:
                key = UP if dy < 0 else DOWN
            else:
                key = 0
                self.placed[i] = True
            if key in (LEFT, RIGHT) and abs(dy) > 6:
                key |= DOWN if dy > 0 else UP
            move.append(key)
        self.step, self.moving = f+3, move
        return move


class AxeReturn:
    """The axe can come back from off-screen. Get clear of its lane before attacking."""
    def __init__(self, f, high):
        self.start = f
        self.high = high
        self.queue = {1: [], 2: []}
        self.last_hp = {}
        self.action_at = {1: -500, 2: -500}
        self.order = None
        self.note = {}

    def poll(self, f, s, c, m):
        if (f-self.start) % 3 == 0:
            keys = [self._choose(f, s, c, m, i) for i in (1, 2)]
            if not _known(s.get("players") or {}):
                keys = [k & ~(D | B | A | C) for k in keys]
            self.order = ("徐晃回场，" + " / ".join(self.note.values()), *keys)
        return self.order

    def _choose(self, f, s, c, m, seat):
        q = self.queue[seat]
        p = (s.get("players") or {}).get(seat) or {}
        body, foe = m[35+seat], m[28]
        x, y = foe["world_x"], foe["world_y"]
        mode, z = foe["mode"], foe["vertical_offset"]
        u, w = body["world_x"], body["world_y"]
        hp = c[35+seat]["hp"]
        if self.last_hp.get(seat, hp) != hp:
            q.clear()
        self.last_hp[seat] = hp
        if q:
            if q[0] & B:
                meter = p.get("gauge_full")
                if type(meter) is not int or not 0 < meter <= 5 or not _known(s.get("players") or {}):
                    q.clear()
                    return 0
            return q.pop(0)
        age = f-self.start
        self.note[seat] = "等待收招"
        if body["mode"] in (8, 10, 12):
            return 0

        def play(label, *parts):
            self.note[seat] = label
            self.action_at[seat] = age
            for key, length in parts:
                q.extend([key]*length)
            return q.pop(0)

        side = LEFT if x < u else RIGHT
        back = RIGHT if side == LEFT else LEFT
        lane = DOWN if w < y else UP
        far, dist = abs(x-u), abs(w-y)
        left = face_left(s, p) if p.get("position_valid") else None
        turn = left != (x < u)
        idle = body["mode"] == 2 and not body["vertical_offset"]
        meter = p.get("gauge_full")
        if (age < 46 and mode in (8, 12) and c[28]["hp"] < 395 and seat == 2):
            self.note[seat] = "给挑空留位置"
            if far < 61:
                return back
            if turn:
                return side
            if idle:
                return play("大鹏展翅接回落", (DOWN, 1), (UP | A, 1), (0, 6))
        anchor = x - s["camera"]["x"]
        if not 10 <= anchor <= 442 or mode == 1 or (mode == 8 and z < -63):
            self.note[seat] = "离开斧线"
            if self.high:
                if w > (165 if seat == 2 else 174):
                    return UP
            elif dist < 36 and far > 95:
                return UP if y >= 196 else DOWN
            return side if turn else 0
        if not idle or not p:
            return 0
        if mode == 3 and dist <= 19 and far < 180 and -22 <= z <= 0:
            if far < 82 or w < 155 or w > 240:
                return play("迎面格挡", (side | C, 3), (0, 1))
            self.note[seat] = "避开直线斧"
            return UP if w <= y else DOWN
        elapsed = age-self.action_at[seat]
        if (seat == 1 and type(meter) is int and 0 < meter <= 5 and elapsed > 42
                and age > 80 and not (s.get("effects") or {}).get("bagua")
                and far < 248 and mode in (2, 3, 6) and z > -66):
            if self.high and dist < 52:
                return play("暴风术", (DOWN, 1), (UP | B, 1), (0, 20))
            if dist < 33:
                return play("落雷术", (back, 1), (side | B, 1), (0, 20))
        self.note[seat] = "调整脚线"
        if dist > (12 if seat == 1 else 14):
            if mode == 3:
                return side if turn else 0
            if mode == 8 and z == 0 and dist > 28 and far < 89:
                return 0
            return lane | (side if far > 169 else 0)
        if mode == 8 and z == 0 and far < 92:
            return back
        if turn:
            return side
        if (seat == 2 and not self.high and 58 < far < 258 and mode in (2, 3, 6, 12)
                and selected(p, "0x022D") and elapsed > 45):
            return play("铁莲花拦回身", (D, 1), (0, 9))
        if far > (139 if seat == 1 else 89):
            return side
        if seat == 1:
            return play("迎风掸尘", (DOWN, 1), (DOWN | side, 1), (side | A, 1), (0, 6))
        if mode == 8 and z == 0:
            return play("追倒地", (DOWN, 1), (DOWN | side, 1), (side | A, 1), (0, 5))
        return play("大鹏展翅", (DOWN, 1), (UP | A, 1), (0, 6))


class AxeLotus:
    """Empty gauges. Stay above the moving axe, then cover the landing with iron lotuses."""
    def __init__(self, f):
        self.start = f
        self.wait = True
        self.fan = None
        self.count = self.used = 0
        self.last = [f-14, f-14]

    def poll(self, f, s, c, m):
        team = s.get("players") or {}
        if (f-self.start > 400 or not _known(team) or s.get("position_suspended")
                or s.get("pause_combat") or any(not team[i].get("panel_closed") for i in (1, 2))):
            return
        foe = m[28]
        if foe["mode"] == 2 and not foe["vertical_offset"]:
            self.wait = False
        if not 1 < c[28]["hp"] <= 180 or (s.get("effects") or {}).get("bagua"):
            return
        orders = [self._choose(f, s, team[i], m[35+i], foe, i) for i in (1, 2)]
        return "徐晃挥斧先错线，普通孔明掩护，血赵云投铁莲花", *orders

    def _choose(self, f, s, p, pos, foe, seat):
        dx, dy = foe["world_x"]-pos["world_x"], foe["world_y"]-pos["world_y"]
        side = RIGHT if dx > 0 else LEFT
        if seat == 1 and self.fan:
            start, heading = self.fan
            if f-start < 9 and side == heading and pos["mode"] in (2, 3, 6) and not pos["vertical_offset"]:
                return (DOWN, DOWN | side, side | A)[(f-start)//3]
            self.fan = None
        if pos["mode"] != 2 or pos["vertical_offset"]:
            return 0
        if self.wait:
            return UP if dy < 23 else DOWN if dy > 28 else 0
        if foe["mode"] == 3 and abs(dx) > 84:
            return (UP | (LEFT if dx > 0 else RIGHT)) if dy < 40 else 0
        if abs(dy) > (12 if seat == 1 else 10):
            return (DOWN if dy > 0 else UP) | (side if abs(dx) > 167 else 0)
        if face_left(s, p) != (dx < 0) or abs(dx) > (142 if seat == 1 else 180):
            return side
        if f-self.last[seat-1] < 14:
            return 0
        self.last[seat-1] = f
        if seat == 1:
            self.fan = f, side
            return DOWN
        if (not selected(p, "0x022D") or self.used >= 3 or not ready(p)
                or type(p.get("gauge_full")) is not int or p["gauge_full"] != 0
                or not 0 <= foe["world_x"]-s["camera"]["x"] <= 447
                or foe["mode"] not in (2, 8) or dx == 0):
            return 0
        count = p["hud_item_count"]
        if self.used and count != self.count-1:
            return 0
        self.count = count
        self.used += 1
        return D


class AxeSeal:
    """After the officer leaves, free a slot only for a visible Xu Huang seal."""
    def __init__(self):
        self.start = self.opened = self.picked = self.closed = None
        self.last = self.thrown = self.tapped = None
        self.done = False

    def _end(self, p):
        self.done = True
        if self.opened is not None and self.closed is None and p.get("open_panel") == "items":
            return "未确认薤叶芸香，收盘保留物品", C, 0

    def poll(self, f, s, c, m):
        if self.done:
            return
        team = s.get("players") or {}
        p = team.get(1) or {}
        stock, spare = bag(p), bag(team.get(2) or {})
        seals = [v for v in s.get("drops", ()) if v.get("item_id") == "0x0231"]
        seal = seals[0] if len(seals) == 1 else {}
        camera = s.get("camera") or {}
        actor, feet = c.get(28, {}), m.get(36, {})
        valid = (s.get("chapter_signal") == 5 and s.get("section_signal") == 1
                 and type(camera.get("x")) is int and positioned(m.get(28, {}))
                 and m[28]["world_x"]-camera["x"] > 448
                 and type(seal.get("center_x")) is int and 0 <= seal["center_x"] <= 447
                 and type(seal.get("lane_y")) is int and 0 <= seal["lane_y"] <= 223
                 and actor.get("role") == actor.get("form") == 39 and actor.get("hp") == 1
                 and not any(s.get(k) for k in ("boss", "second_boss", "prompt", "transition", "position_suspended"))
                 and _known(team) and not team[2].get("open_panel")
                 and not any(c.get(k, {}).get("hp") for k in (38, 39))
                 and all(k in c and c[k].get("role") == c[k].get("form") == role
                         and type(c[k].get("hp")) is int and c[k]["hp"] > 0
                         for k, role in ((36, 5), (37, 13)))
                 and stock is not None and spare is not None and "0x0231" not in spare and positioned(feet))
        life = (c[36]["hp"], c[37]["hp"]) if valid else None
        if self.start is None:
            if (not valid or "0x0231" in stock
                    or c[36]["hp"] <= 16 or not _idle(p, feet) or not p.get("panel_closed")
                    or s.get("pause_combat") or any(d.get("observed_heal_pixels") for d in s["drops"])
                    or (len(stock) == 8 and (len(spare) != 8 or stock.get(HERB) != 1))):
                return
            self.start, self.last, self.before, self.life = f, f-1, stock, life
        if (not valid or self.last != f-1 or f-self.start >= 170
                or life != self.life or "0x0231" in stock):
            return self._end(p)
        self.last = f
        if len(self.before) == 8 and self.thrown is None:
            if stock != self.before:
                return self._end(p)
            if self.opened is None:
                self.opened = f
                return "徐晃令落地，普通孔明开盘", C, 0
            if self.closed is None and f-self.opened >= 9 and p.get("open_panel") == "items":
                row = next((v for v in p.get("panel_slots", ()) if v.get("id") == HERB and v.get("count") == 1), None)
                if not row or type(row.get("slot")) is not int or f-self.opened > 22:
                    return self._end(p)
                if row.get("selected") and (self.picked is None or f-self.picked >= 4):
                    self.closed, self.slot = f, row.get("slot")
                    return "薤叶芸香已高亮，收盘后复核", C, 0
                if not row.get("selected") and self.picked is None:
                    self.picked = f
                    return "普通孔明选中薤叶芸香", VECTOR.get(str(row.get("direction")), 0), 0
            if self.closed is not None and f-self.closed >= 6 and p.get("panel_closed"):
                if (len(spare) == 8 and p.get("selected_slot") == self.slot and item_ready(s, 1, HERB, 1)
                        and _idle(p, feet)):
                    self.thrown = f
                    return "为徐晃令腾一格，只丢薤叶芸香", B | C, 0
                return self._end(p)
            if f-self.opened > 40:
                return self._end(p)
            return "核对单份薤叶芸香", 0, 0
        if self.thrown is not None:
            if stock == self.before and f-self.thrown <= 34:
                return "确认薤叶芸香已离包", 0, 0
            if stock != {k: v for k, v in self.before.items() if k != HERB}:
                return self._end(p)
        if not p.get("panel_closed") or s.get("pause_combat"):
            return self._end(p)
        if not _idle(p, feet):
            return "普通孔明等收招", 0, 0
        if (type(p.get("center_x")) is not int or type(p.get("lane_y")) is not int
                or (self.thrown is None and stock != self.before)):
            return self._end(p)
        dx = seal["center_x"]-p["center_x"]
        dy = seal["lane_y"]-p["lane_y"]
        move = (RIGHT if dx > 14 else LEFT if dx < -14 else 0) | (DOWN if dy > 4 else UP if dy < -4 else 0)
        if not move and (self.tapped is None or f-self.tapped >= 12):
            self.tapped = f
            return "普通孔明点按普通攻击捡徐晃令", A, 0
        return "普通孔明靠近徐晃令", move, 0
