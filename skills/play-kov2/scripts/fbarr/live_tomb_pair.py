"""Two active seats against Zuo Ci’s crane and the three bears, China 204."""
from typing import NamedTuple

if __package__:
    from .boss_guard import BossGuard
    from .live_crane_corner import CraneCorner
    from .live_reserve_corridor import CraneFinish
    from .live_huarong import _Seal
    from .solo_river import _shore
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .pgm import A, B, C, D, LEFT, RIGHT, UP, DOWN
    from .reactions import BloodZhaoYunGuard, KongmingGuard, ready
else:
    from boss_guard import BossGuard
    from live_crane_corner import CraneCorner
    from live_reserve_corridor import CraneFinish
    from live_huarong import _Seal
    from solo_river import _shore
    from live_moves import motion_key
    from live_throw import bag, positioned
    from pgm import A, B, C, D, LEFT, RIGHT, UP, DOWN
    from reactions import BloodZhaoYunGuard, KongmingGuard, ready


_ATTACKS = {"46B": "普通孔明落雷术", "236A": "普通孔明迎风掸尘", "28A": "血赵云大鹏展翅"}
_REPEATED = frozenset((0x455833, 0x455DEF, 0x4563BD, 0x456A97))


def _pair(s, combat, motion):
    party = s.get("players", {})
    if (s.get("chapter") != 6 or s.get("chapter_signal") != 6
            or s.get("prompt") or s.get("transition") or s.get("position_suspended")
            or set(party) != {1, 2} or any(combat.get(k, {}).get("hp") for k in (38, 39))):
        return False
    for seat, role, portrait in ((1, 5, 5), (2, 13, 11)):
        body, player = combat.get(35 + seat, {}), party[seat]
        if (not body.get("hp") or body.get("role") != role or body.get("form") != role
                or player.get("character_id") != portrait or player.get("form_hint")
                or not positioned(motion.get(35 + seat, {}))):
            return False
    return True


class BankExit:
    """Check for soldiers left over from the bridge before the shore timer runs out."""

    def __init__(self):
        self.last = None
        self.stationary = {}

    def poll(self, f, s, c, m):
        if self.last != f-1:
            self.stationary.clear()
        self.last = f
        if ((s.get("camera") or {}).get("x") != 1600 or s.get("phase_byte") != 4
                or s.get("section_signal") not in (3, 4) or s.get("enemies") != []
                or any(s.get(k) for k in ("edge_attacks", "hit_lanes", "transition", "boss",
                                          "second_boss", "pause_combat", "position_suspended", "prompt"))):
            self.stationary.clear()
            return
        still = {}
        for k in range(28, 36):
            u, foot = c.get(k, {}), m.get(k, {})
            if (u.get("hp") and u.get("role") == u.get("form") == 56
                    and positioned(foot) and foot["mode"] == 2 and not foot["vertical_offset"]):
                mark = (k, u["hp"], foot["world_x"], foot["world_y"])
                still[mark] = self.stationary.get(mark, f)
        self.stationary = still
        # An inactive bridge record can project into the cave doorway.
        # Do not ignore live motion, a short blink or a new fighting stance.
        timer = s.get("timer_hint")
        if type(timer) is int and 0 < timer <= 7:
            stale = {mark[0] for mark, since in still.items() if f-since >= 30}
            if stale:
                c = {k: body for k, body in c.items() if k not in stale}
        return shore_pair(s, c, m)


def shore_pair(s, combat, motion):
    """Use each player's projected feet on the raft, not the scrolling bridge origin."""
    camera = s.get("camera") or {}
    cx, cy = camera.get("x"), camera.get("y")
    if (s.get("phase_byte") != 4 or s.get("section_signal") not in (3, 4)
            or cx != 1600 or type(cy) is not int or not s.get("sprites")
            or s.get("enemies") != [] or any(s.get(k) for k in (
                "boss", "second_boss", "pause_combat", "edge_attacks", "hit_lanes"))
            or not _pair(s, combat, motion)):
        return
    # A cleared bank can keep section 3 until both players reach the cave.
    # Keep the early regroup window. With seven seconds left, follow the
    # same landmark as section 4 instead of walking into the right wall.
    timer = s.get("timer_hint")
    if s["section_signal"] == 3 and not (type(timer) is int and 0 < timer <= 7):
        if (combat[36]["hp"] > 11 or s["players"][1].get("weapon_id_hint") != "0x024C"
                or s["players"][2].get("weapon_id_hint") != "0x0243"):
            return
    keys = []
    for i in (1, 2):
        player = s["players"][i]
        if (not player.get("panel_closed") or player.get("open_panel")
                or player.get("pose_hint") or motion[35+i]["mode"] != 2
                or motion[35+i]["vertical_offset"] != 0):
            return
        step = _shore(s, combat, motion, cx, cy, seat=i)
        if step is None:
            return
        keys.append(step[0])
    return "油江清场，两人从岸边中央向上进古墓", *keys


_SEALS = {"0x022E", "0x0230", "0x0231", "0x0232", "0x0233",
          "0x0234", "0x0237", "0x0239", "0x023A", "0x023B"}


def writ(s, combat, motion):
    """When the crane has gone, a writ restores each seal of its collector only."""
    timer = s.get("timer_hint")
    if (s.get("phase_byte") != 2 or s.get("section_signal") != 6
            or not _pair(s, combat, motion) or s.get("enemies") != []
            or s.get("pause_combat") or s.get("boss") or s.get("second_boss")
            or type(timer) is not int or timer < 5):
        return
    crane = [combat[k] for k in range(28, 36) if combat.get(k, {}).get("role") == 44]
    if len(crane) != 1 or crane[0].get("hp") != 1 or crane[0].get("form") != 44:
        return
    drops = s.get("drops") or ()
    orders = [d for d in drops if d.get("kind") == "seal_refill"]
    if len(orders) != 1 or any(type(orders[0].get(k)) is not int for k in ("center_x", "lane_y")):
        return
    counts = {}
    for i, p in s["players"].items():
        stock = bag(p)
        if (motion[35+i]["mode"] != 2 or motion[35+i]["vertical_offset"] != 0
                or stock is None or not p.get("position_valid") or p.get("open_panel")
                or any(type(p.get(k)) is not int for k in ("center_x", "lane_y"))):
            return
        counts[i] = len(_SEALS.intersection(stock))
    seat = max(counts, key=counts.get)
    other = 3 - seat
    if (counts[seat] < 3 or counts[seat] <= counts[other]
            or combat[35+seat]["hp"] > combat[35+other]["hp"]):
        return
    # Do not switch a player away from reachable food. After a pickup the
    # food sprite can linger under the partner even after real HP increased.
    partner = s["players"][other]
    for item in drops:
        if item.get("observed_heal_pixels") or item.get("kind") == "food":
            if (any(type(item.get(k)) is not int for k in ("center_x", "lane_y"))
                    or abs(partner["center_x"]-item["center_x"]) > 18
                    or abs(partner["lane_y"]-item["lane_y"]) > 10):
                return
    return seat, orders[0]


def _ambush(s, combat, motion, slot):
    """A swordsman lands beside the fire fan while the crane crosses the spear."""
    if (s.get("section_signal") != 4 or combat[slot]["hp"] <= 1
            or motion[slot]["mode"] != 1 or motion[slot]["vertical_offset"] > -40):
        return False
    fan, spear = motion[36], motion[37]
    return (any(combat[k].get("form") == 65
                and combat[k].get("hp") and positioned(motion.get(k, {}))
                and motion[k]["mode"] in (1, 2) and abs(motion[k]["world_x"] - fan["world_x"]) <= 175
                and abs(motion[k]["world_y"] - fan["world_y"]) <= 24 for k in range(28, 36)
                if combat.get(k, {}).get("role") == 65)
            and abs(spear["world_y"] - fan["world_y"]) >= 26)


def _crane(s, combat, motion, previous=None):
    if (s.get("phase_byte") != 2 or s.get("second_boss")
            or s.get("section_signal") not in (4, 5, 6, 7, 8)
            or not _pair(s, combat, motion)):
        return
    name = (s.get("boss") or {}).get("name")
    if name not in (None, "左慈"):
        return
    active = [k for k in range(28, 36) if combat.get(k, {}).get("hp")
              and combat[k].get("role") == combat[k].get("form") == 44
              and positioned(motion.get(k, {}))]
    if len(active) == 1:
        slot = active[0]
        # A real approach can precede the portrait. Never act on a stale slot alone.
        if (name or any(e.get("slot") == slot-27 for e in s.get("enemies", ()))
                or (slot == previous and s.get("section_signal") in (4, 5, 6)
                    and motion[slot]["vertical_offset"] < -12 and combat[slot]["hp"] > 1)):
            return slot


class RetreatFood:
    """Keep a wounded fire-fan player inside while Zuo Ci retreats on one HP."""

    def __init__(self):
        self.last = self.start = self.food = self.attack = None
        self.done = False

    def poll(self, f, s, c, m, keys, *, busy=False):
        if self.done:
            return
        if self.last is not None and f != self.last + 1:
            self.__init__()
        self.last = f
        timer = s.get("timer_hint")
        if (busy or s.get("phase_byte") != 2 or s.get("section_signal") != 5
                or not _pair(s, c, m) or s.get("boss") or s.get("second_boss")
                or s.get("pause_combat") or s.get("edge_attacks") or s.get("hit_lanes")
                or any(k & (B | C | D) for k in keys)
                or not 0 < c[36]["hp"] <= 8 or c[36]["hp"] >= c[37]["hp"]
                or m[36]["mode"] != 2 or m[36]["vertical_offset"]
                or type(timer) is not int or timer <= 3):
            self.done = self.start is not None
            return
        for i, gear in ((1, "0x024C"), (2, "0x0243")):
            p = s["players"][i]
            if p.get("weapon_id_hint") != gear or p.get("open_panel") or not p.get("panel_closed"):
                self.done = self.start is not None
                return
        birds = [k for k in range(28, 36) if c.get(k, {}).get("hp") == 1
                 and c[k].get("role") == c[k].get("form") == 44]
        if (len(birds) != 1 or not positioned(m.get(birds[0], {}))
                or m[birds[0]]["vertical_offset"] >= -12
                or any(u.get("slot") != birds[0] - 27 for u in s.get("enemies") or ())
                or any(c.get(k, {}).get("hp") and k != birds[0] and c[k].get("role") != 56
                       for k in range(28, 36))):
            self.done = self.start is not None
            return
        if self.start is None:
            self.start = f
        camera = s.get("camera") or {}
        items = [d for d in s.get("drops") or () if d.get("kind") == "food"
                 and d.get("observed_heal_pixels") == 38]
        if len(items) == 1:
            x, y = items[0].get("center_x"), items[0].get("lane_y")
            cx, cy = camera.get("x"), camera.get("y")
            if all(type(v) is int for v in (x, y, cx, cy)):
                self.food = f, x + cx, y + cy
        if self.food is None:
            if f - self.start < 142:
                return "左慈撤离，普通孔明留在场内等补给", (0, keys[1])
            self.done = True
            return
        at, tx, ty = self.food
        dx, dy = tx - m[36]["world_x"], ty - m[36]["world_y"]
        if (len(items) > 1 or f - at > 12 or f - self.start > 385
                or abs(dx) > 222 or abs(dy) > 74):
            self.done = True
            return
        side = LEFT if dx < -8 else RIGHT if dx > 8 else 0
        lane = UP if dy < -6 else DOWN if dy > 6 else 0
        key = side | lane
        if not key and (self.attack is None or f - self.attack >= 7):
            key, self.attack = A, f
        return "血赵云让出食物，普通孔明核对实血回升", (key, 0)


class _TombLine(NamedTuple):
    """Spacing in the current formation. Use world feet, not portrait positions."""
    spell: str
    fan: int
    lance: int
    lane: int
    launch: int
    high: int
    clear: int
    avoid: int = 10


# Close in under the crane, cover a separated partner, or fight through a swordsman.
_WIND = _TombLine("28B", 66, 85, 12, 116, -68, 35)
_COVER = _TombLine("46B", 67, 88, 11, 116, -70, 33)
_FLANK = _TombLine("46B", 73, 90, 10, 125, -55, 33, 0)
_CLOSE = _TombLine("46B", 49, 62, 8, 110, -74, 31, 24)
_CAVE = _TombLine("28B", 90, 80, 12, 120, -66, 34)
_FIRE = _TombLine("46B", 72, 80, 16, 120, -66, 32)
_RIVER = _TombLine("46B", 52, 88, 9, 120, -66, 32)
_HOVER = (2, 8, 12)


def _swordsman(c, m, x, y):
    active = [m[k] for k in range(28, 36) if c.get(k, {}).get("hp")
              and c[k].get("form") == c[k].get("role") == 65 and positioned(m.get(k, {}))
              and m[k]["mode"] in (1, 2, 3, 6) and m[k]["vertical_offset"] >= -36
              and abs(m[k]["world_x"] - x) <= 111 and abs(m[k]["world_y"] - y) <= 28]
    return active[0] if len(active) == 1 else None


def sword_reserve(s, c):
    """Both can cast on approach. Leave the naval order and water in reserve."""
    players = s.get("players") or {}
    a, b = players.get(1) or {}, players.get(2) or {}
    return (a.get("weapon_id_hint") == "0x0262" and b.get("weapon_id_hint") == "0x0243"
            and a.get("gauge_full") in (3, 4, 5) and b.get("gauge_full") in (1, 2)
            and 0 < (c.get(37, {}).get("hp") or 0) <= 24 and (bag(b) or {}).get("0x0213") == 1)


def _formation(c, m):
    a, b = m[36], m[37]
    if abs(a["world_x"] - b["world_x"]) > 110 or 8 in (a["mode"], b["mode"]):
        return _COVER
    if any(_swordsman(c, m, p["world_x"], p["world_y"]) for p in (a, b)):
        return _FLANK
    return _WIND


def _move_name(i, cmd):
    if cmd == "28B":
        return "普通孔明暴风术" if i == 1 else "血赵云子龙朱雀"
    return _ATTACKS[cmd]


class TombPair:
    """Kongming spends his charge on the flying target. Both seats fight on the ground."""
    corner = regroup = None
    fed = sword_cover = False

    def __init__(self):
        self.style = {1: KongmingGuard(), 2: BloodZhaoYunGuard()}
        self.last = self.slot = self.equipment = self.line = None
        self.cave_slot = self.check = None
        self.follow = {}
        self.naval, self.naval_done, self.covered = None, False, False
        self._reset_actions()

    def _reset_actions(self):
        self.shield = BossGuard()
        self.prev = {1: 0, 2: 0}
        self.moves, self.ready_at, self.tap, self.run, self.opened = {}, {}, {}, {}, {}
        self.last_thunder = None
        if getattr(self, "naval", None) is not None:
            self.naval_done = True
        self.naval = None

    def _regroup(self, s, combat, motion):
        """After a confirmed meal, turn together as the crane crosses behind."""
        if (not self.fed or self.equipment != ("0x024D", "0x0243")
                or self.line is None or not 1 < combat[self.slot]["hp"] <= 430):
            self.regroup = None
            return
        # The portrait can blink while the bird attacks. Keep the new spacing
        # across that gap, but never transfer it to a different actor.
        if self.regroup and self.regroup[0] == self.slot:
            self.line = self.regroup[1]
            return
        hero, bird = motion[36], motion[self.slot]
        dx = hero["world_x"] - bird["world_x"]
        dy = abs(hero["world_y"] - bird["world_y"])
        charge = s["players"][1].get("gauge_full")
        if (self.line == _WIND and charge == 1 and dx > 0 and (dx <= 25 or dy >= 36)):
            self.line = _FLANK
        elif charge == 0 and ((self.line == _COVER and dx >= 80)
                              or (self.line == _WIND and combat[self.slot]["hp"] <= 264)):
            self.line = _CLOSE
        else:
            return
        self.regroup = self.slot, self.line

    def _escort(self, f, s, combat, motion):
        # Oil river reaches the same room one section earlier. Only the actual
        # paired entrance identifies the cave formation, never a late HUD flash.
        if (s.get("phase_byte") != 2 or s.get("section_signal") != 6
                or s.get("pause_combat") or s.get("second_boss")
                or (s.get("boss") or {}).get("name") not in (None, "左慈")
                or not _pair(s, combat, motion)):
            return
        for i, weapon in ((1, "0x024D"), (2, "0x0243")):
            p = s["players"][i]
            if p.get("weapon_id_hint") != weapon or p.get("open_panel"):
                return
        actors = {}
        for k in range(28, 36):
            entry = combat.get(k, {})
            if not entry.get("hp"):
                continue
            role = entry.get("role")
            if (role not in (44, 65) or role in actors or role != entry.get("form")
                    or not positioned(motion.get(k, {}))):
                return
            actors[role] = k
        if len(actors) != 2:
            return
        slot = actors[44]
        crane, foe = motion[slot], motion[actors[65]]
        if (combat[slot]["hp"] <= 1 or crane["vertical_offset"] >= -12
                or foe["mode"] not in (1, 2, 3, 6, 8, 12)):
            return
        if self.cave_slot != slot:
            if (s.get("boss") or foe["mode"] != 1 or crane["mode"] != 1
                    or not any(abs(motion[k]["world_x"] - foe["world_x"]) <= 155
                               and abs(motion[k]["world_y"] - foe["world_y"]) <= 30
                               for k in (36, 37))):
                return
            self.cave_slot = slot
        cmds = [self._cut_in(f, i, motion[35+i], foe) for i in (1, 2)]
        return " / ".join(note for _, note in cmds), cmds[0][0], cmds[1][0]

    def _cut_in(self, f, i, p, foe):
        if p["mode"] in (8, 9, 10, 11, 12):
            self.follow.pop(i, None)
            return 0, "等受击恢复"
        if i in self.follow:
            at, cmd, side = self.follow[i]
            key = motion_key(cmd, side, f-at)
            if key is not None:
                return key, _move_name(i, cmd)
            if f-at < 13:
                return 0, "松开招式按键"
            self.follow.pop(i, None)
        if p["vertical_offset"] or p["mode"] not in (2, 3, 6):
            return 0, "等落地"
        dx, dy = foe["world_x"]-p["world_x"], foe["world_y"]-p["world_y"]
        side, lane = RIGHT if dx >= 0 else LEFT, DOWN if dy > 0 else UP
        if abs(dx) > 96 or abs(dy) > 15:
            return (side if abs(dx) > 85 else 0) | (lane if abs(dy) > 15 else 0), "先对准护卫脚线"
        cmd = "236A" if i == 1 else "28A"
        self.follow[i] = f, cmd, side
        return motion_key(cmd, side, 0), _move_name(i, cmd)

    def poll(self, f, s, combat, motion):
        old = combat.get(self.cave_slot, {})
        if (old.get("role") != 44 or old.get("form") != 44 or not old.get("hp")
                or s.get("phase_byte") != 2 or s.get("chapter") != 6):
            self.cave_slot = None
        if self.check is not None and f != self.check + 1:
            self.follow.clear()
        self.check = f
        override = self._escort(f, s, combat, motion)
        if override is not None:
            return override
        self.follow.clear()
        if self.last is not None and f != self.last + 1:
            self.slot = None
        self.last = f
        slot = _crane(s, combat, motion, self.slot if self.equipment else None)
        if slot is None:
            # A life loss suspends the pair, but does not refund spent charge.
            old = combat.get(self.slot, {})
            if (not old.get("hp") or old.get("role") != 44 or old.get("form") != 44
                    or (s.get("chapter"), s.get("phase_byte")) != (6, 2)):
                self.slot = None
            self.equipment = None
            return
        seats = s["players"]
        weapons = tuple(seats[i].get("weapon_id_hint") for i in (1, 2))
        if self.slot != slot or not self.equipment:
            charged = (seats[1].get("gauge_full") in (3, 4, 5) and seats[2].get("gauge_full") == 0)
            ice = weapons[0] == "0x024D"
            # The sword-and-spear approach is visible before the boss
            # portrait. Farther in, require the meal receipt to resume it.
            sword = weapons[0] == "0x0262" and (self.fed or s.get("section_signal") in (4, 5))
            river = (weapons[0] == "0x024C" and _ambush(s, combat, motion, slot)
                     and seats[1].get("gauge_full") == 1 and seats[2].get("gauge_full") in (1, 2)
                     and (bag(seats[1]) or {}).get("0x0223") == 2)
            fire = (weapons[0] == "0x024C" and (s.get("section_signal") == 5 or river)
                    and all(type(p.get("gauge_full")) is int and 1 <= p["gauge_full"] <= 5
                            for p in seats.values()))
            if (ice or sword) and not all(type(p.get("gauge_full")) is int and 0 <= p["gauge_full"] <= 5
                               for p in seats.values()):
                return
            if ((self.slot != slot and not (charged or ice or sword or fire))
                    or weapons[0] not in ("0x024C", "0x024D", "0x0261", "0x0262") or weapons[1] != "0x0243"
                    or any(p.get("open_panel") for p in seats.values())
                    or combat[slot]["hp"] <= 1 or motion[slot]["vertical_offset"] >= -12):
                return
            # Keep the opening formation through a brief HUD flash. Rebuild it on
            # a real target change, a weapon change or a break in observations.
            if sword and sword_reserve(s, combat):
                self.sword_cover = True
                # One Eight Trigrams can catch both rulers in the courtyard.
                self.keep_bar = ((bag(seats[1]) or {}).get("0x0228") == 1
                                 and (bag(seats[2]) or {}).get("0x021B") == 1)
            if (self.slot != slot or (ice or sword) != (self.line not in (None, _FIRE, _RIVER))
                    or self.line in (_FIRE, _RIVER) and weapons[0] != "0x024C"):
                self.line = _formation(combat, motion) if ice else _FIRE if fire or sword else None
                if sword and self.sword_cover:
                    self.line = _COVER
                if river and fire:
                    self.line = _RIVER
            self._reset_actions()
            self.slot, self.equipment = slot, weapons
        if any(weapon and weapon != old for weapon, old in zip(weapons, self.equipment)):
            self.slot = self.equipment = None
            return
        if self.line and self.cave_slot == slot:
            self.line = _CAVE
        if self.corner is None:
            self.corner = CraneCorner()
        if self.corner.observe(f, s, combat, motion, slot):
            self.line = _CAVE
        self._regroup(s, combat, motion)
        self.shield.observe(f, s, combat, motion)
        commands = [self._seat(f, s, combat, motion, i) for i in (1, 2)]
        self.prev = {i: commands[i-1][0] for i in (1, 2)}
        return " / ".join(c[1] for c in commands), self.prev[1], self.prev[2]

    def _chase(self, f, i, dx, dy, mode, x, side, lane):
        if i in self.run:
            old, at, before = self.run[i]
            age = f-at
            if old != side or abs(dx) < 82 or age > 74 or mode not in (2, 3):
                self.run.pop(i)
            elif age < 3:
                return side, "助跑"
            elif age < 6:
                return 0, "松方向"
            elif age < 14 or abs(x-before) >= 15:
                return side | (lane if abs(dy) > 10 else 0), "追鹤"
            else:
                self.run.pop(i)
        if abs(dx) > 148 and mode == 2:
            self.run[i] = side, f, x
        return side | (lane if abs(dy) > 8 else 0), "靠近飞鹤"

    def _action(self, f, i, cmd, side, hp):
        self.moves[i] = f, cmd, side, hp
        self.ready_at[i] = f + (100 if cmd.endswith("B") else 24)
        return motion_key(cmd, side, 0), _move_name(i, cmd)

    def _two_orders(self, f, s, combat, motion):
        """Cover the swordsman, then cover the spear once both gauges run dry."""
        one, two = s["players"][1], s["players"][2]
        fan, spear, bird = motion[36], motion[37], motion[self.slot]
        first = not getattr(self, "covered", False)
        count = 2 if first else 1
        stable = (not s.get("pause_combat") and not two.get("open_panel")
                  and two.get("panel_closed") and spear["mode"] in (2, 3, 6)
                  and one.get("weapon_id_hint") == "0x024C" and two.get("weapon_id_hint") == "0x0243"
                  and all(type(p.get("gauge_full")) is int for p in (one, two))
                  and fan["mode"] == 2 and not fan["vertical_offset"])
        if first:
            ready_now = (stable and _ambush(s, combat, motion, self.slot)
                         and one.get("gauge_full") == 1 and two.get("gauge_full") in (1, 2))
        else:
            ready_now = (stable and 1 < combat[self.slot]["hp"] <= 330
                         and one.get("gauge_full") == two.get("gauge_full") == 0
                         and bird["mode"] in _HOVER and bird["vertical_offset"] <= -40
                         and all(abs(b["world_x"] - bird["world_x"]) <= 85
                                 and abs(b["world_y"] - bird["world_y"]) <= 24 for b in (fan, spear)))
        if getattr(self, "naval", None) is None:
            if (not ready_now or not one.get("panel_closed") or one.get("open_panel")
                    or self.prev[1] & (A | B | C | D) or 1 in self.moves
                    or (bag(one) or {}).get("0x0223") != count):
                return
            self.naval = _Seal(f, "0x0223", count, once=True)
        wheel = self.naval
        if (wheel.sent is None and not ready_now and not s.get("pause_combat")
                and one.get("panel_closed") and not one.get("open_panel") and f >= wheel.retry):
            self.naval, self.naval_done = None, True
            return 0, "局面改变，放弃重开道具盘"
        key = wheel.poll(f, s, 1, one, fan)
        if key == D and not ready_now:
            self.naval_done = True
            return 0, "敌人已经离开，取消水兵策"
        if wheel.done:
            self.covered = first and wheel.sent is not None and (bag(one) or {}).get(wheel.code) == 1
            self.naval_done = not self.covered
            self.naval = None
        return key, ("普通孔明用水兵策拦住刀兵，血赵云追左慈" if first
                     else "两人气尽，普通孔明用剩余水兵策掩护枪线")

    def _naval(self, f, s, combat, motion):
        """Use one naval order while the spear keeps a low-health crane airborne."""
        if self.line == _RIVER and not getattr(self, "naval_done", False):
            return self._two_orders(f, s, combat, motion)
        if self.line != _FIRE or getattr(self, "naval_done", False):
            return
        one, two = s["players"][1], s["players"][2]
        fan, lance, bird = motion[36], motion[37], motion[self.slot]
        dx = abs(bird["world_x"] - fan["world_x"])
        safe = (not s.get("pause_combat") and not two.get("open_panel")
                and 1 < combat[self.slot]["hp"] <= 300 and bird["mode"] in _HOVER
                and bird["vertical_offset"] <= -40 and fan["mode"] == 2
                and not fan["vertical_offset"] and 75 <= dx <= 230
                and abs(lance["world_x"] - bird["world_x"]) <= 105
                and abs(lance["world_y"] - bird["world_y"]) <= 24)
        if self.naval is None:
            if (not safe or not one.get("panel_closed") or one.get("open_panel")
                    or self.prev[1] & (A | B | C | D) or 1 in self.moves
                    or one.get("gauge_full") != 0 or two.get("gauge_full") != 0
                    or (bag(one) or {}).get("0x0223") != 1):
                return
            self.naval = _Seal(f, "0x0223", 1, once=True)
        wheel = self.naval
        key = wheel.poll(f, s, 1, one, fan)
        if key == D and not safe:
            self.naval_done = True
            return 0, "左慈离开枪线，取消水兵策"
        self.naval_done = wheel.done
        return key, "血赵云在鹤下追击，普通孔明核对水兵策"

    def _seat(self, f, s, combat, motion, i):
        if self.fed and self.equipment == ("0x0262", "0x0243") and s.get("section_signal") == 6:
            if not hasattr(self, "finish"):
                self.finish = CraneFinish()
            action = self.finish.poll(f, s, combat, motion, i, self.slot)
            if action:
                return action
        if self.corner and self.corner.slot == self.slot:
            assist = self.corner.poll(f, s, combat, motion, i, self.prev[i], i in self.moves)
            if assist is not None:
                return assist
        if i == 1:
            support = self._naval(f, s, combat, motion)
            if support is not None:
                return support
        b = motion[35+i]
        p, hp, prev = s["players"][i], combat[35+i]["hp"], self.prev[i]
        target = motion[self.slot]
        x, y, mode, z = (b[q] for q in ("world_x", "world_y", "mode", "vertical_offset"))
        dx, dy = target["world_x"]-x, target["world_y"]-y
        height = target["vertical_offset"]
        distance, gap = abs(dx), abs(dy)
        side, lane = RIGHT if dx >= 0 else LEFT, DOWN if dy > 0 else UP
        if p.get("open_panel"):
            self.moves.pop(i, None)
            age = f-self.opened.setdefault(i, f)
            # Rapid repeated C edges can reopen the wheel on the frame it closes.
            close = age >= 12 and (age-12) % 18 == 0 and not prev & C
            return (C if close else 0), "收起道具盘"
        self.opened.pop(i, None)
        if i in self.moves:
            start, cmd, d, old = self.moves[i]
            cast = (cmd != "46B" or f-start != 4
                    or ((p.get("gauge_full") or 0) > 0 and d == side and distance <= 260
                        and abs(height) < 130 and not s.get("pause_combat")))
            if cmd == "28B" and f - start == 4:
                # Do not spend a bar as the crane flies past. Check again on the B edge.
                reach = 140 if i == 1 else self.line.launch + 18
                cast = ((p.get("gauge_full") or 0) > 0 and not s.get("pause_combat")
                        and target["mode"] in _HOVER and gap <= 28 and -112 <= height <= -9
                        and distance <= reach)
            if hp == old and cast:
                key = motion_key(cmd, d, f-start)
                if key is not None:
                    return key, _move_name(i, cmd)
            del self.moves[i]
            return 0, "收招松手"
        if s.get("pause_combat"):
            return 0, "等待飞鹤"
        if self.line == _FLANK and not z and mode == 2:
            soldier = _swordsman(combat, motion, x, y)
            if soldier:
                delta = soldier["world_x"] - x
                if soldier["mode"] != 6 or abs(delta) <= 60:
                    self.run.pop(i, None)
                    towards = RIGHT if delta >= 0 else LEFT
                    if not prev & (A | B | C | D) and f >= self.ready_at.get(i, 0):
                        return self._action(f, i, "236A" if i == 1 else "28A", towards, hp)
                    if abs(delta) <= 78 and not prev & A:
                        return towards | A, "朝近身刀兵普攻"
                    return 0, "等近身刀兵收招"
        # A stationary high attack can hit repeatedly through a long C hold.
        shape = next((e.get("shape") for e in s.get("enemies", ()) if e.get("slot") == self.slot-27), None)
        high, reach, clear = (self.line.high, self.line.avoid, self.line.clear) if self.line else (-75, 58, 31)
        if ((self.line or shape in _REPEATED) and target["mode"] == 3 and height < high and not z
                and mode == 2 and reach <= distance <= 315):
            self.run.pop(i, None)
            if gap >= clear:
                return 0, "离开连击线后停步"
            leave = DOWN if target["world_y"] <= 183 or (target["world_y"] < 212 and dy <= 0) else UP
            return leave, "高空持续出招，纵向离线"
        response = self.shield.react(f, i, dict(p, **b), hp, self.style[i])
        if response:
            if response.key & C and prev & C and not prev & (LEFT | RIGHT):
                return 0, "松开防御"
            return response.key, response.reason
        if mode not in (2, 3, 6):
            self.run.pop(i, None)
            return 0, "等待受击恢复"
        idle = mode == 2 and not z and not prev & (A | B | C | D)
        if self.line:
            can_cast = idle and f >= self.ready_at.get(i, 0)
            if can_cast and target["mode"] in _HOVER and ready(p) and (p.get("gauge_full") or 0) > 0:
                if i == 2 and distance <= self.line.launch and gap <= 18 and -100 <= height <= -9:
                    return self._action(f, i, "28B", side, hp)
                reserve = (getattr(self, "keep_bar", False) and self.sword_cover
                           and self.equipment == ("0x0262", "0x0243")
                           and p.get("gauge_full") == 1)
                if (i == 1 and not reserve and distance < 205 and abs(height) < 120
                        and (self.line.spell == "46B" or (gap <= 24 and distance <= 110))):
                    return self._action(f, i, self.line.spell, side, hp)
            space = self.line.fan if i == 1 else self.line.lance
            if gap > self.line.lane and distance <= 136:
                return lane | (side if distance > space else 0), "对准飞鹤脚线"
            if distance > space:
                return self._chase(f, i, dx, dy, mode, x, side, lane)
            self.run.pop(i, None)
            if can_cast and (i == 2 or height < -68):
                return self._action(f, i, "28A" if i == 2 else "236A", side, hp)
        else:
            if (i == 1 and idle and ready(p) and (p.get("gauge_full") or 0) > 0
                    and distance < 230 and abs(height) < 120 and (self.last_thunder is None or f-self.last_thunder >= 120)):
                self.last_thunder = f
                return self._action(f, i, "46B", side, hp)
            if gap > 13 and distance <= 130:
                return lane | (side if distance > 82 else 0), "跟随左慈脚线"
            if distance > (79 if i == 1 else 94):
                return self._chase(f, i, dx, dy, mode, x, side, lane)
            self.run.pop(i, None)
            if idle and f >= self.ready_at.get(i, 0):
                if i == 2:
                    return self._action(f, i, "28A", side, hp)
                if height < -65 or p.get("weapon_id_hint") == "0x024C":
                    return self._action(f, i, "236A", side, hp)
        age = f-self.tap.get(i, -120)
        if 2 <= age < 6:
            return 0, "松开攻击"
        if age >= 6:
            self.tap[i] = f
        return side | A, "朝飞鹤普攻"


def bear_cover(s, combat, motion, keys):
    """Make room under a raised paw. If both bears left the screen, turn together."""
    if (s.get("phase_byte") != 8 or s.get("section_signal") not in (7, 8)
            or s.get("boss") or s.get("second_boss") or s.get("pause_combat")
            or not _pair(s, combat, motion)
            or any(p.get("open_panel") for p in s["players"].values())
            or s["players"][1].get("weapon_id_hint") != "0x024D"
            or s["players"][2].get("weapon_id_hint") != "0x0243"):
        return
    bears = []
    for k in range(28, 36):
        e = combat.get(k, {})
        if not e.get("hp"):
            continue
        if e.get("role") != 67 or e.get("form") != 67 or not positioned(motion.get(k, {})):
            return
        bears.append(motion[k])
    if len(bears) == 1 and s["section_signal"] == 8:
        bear, fan = bears[0], motion[36]
        if (bear["mode"] == 3 and not bear["vertical_offset"] and bear["world_y"] <= 200
                and fan["mode"] == 2 and not fan["vertical_offset"]
                and 90 <= bear["world_x"] - fan["world_x"] <= 210
                and -28 <= fan["world_y"] - bear["world_y"] <= 45):
            return "普通孔明向下错开白熊挥爪", DOWN, keys[1]
    if len(bears) != 2:
        return
    cx = (s.get("camera") or {}).get("x")
    rear, front = sorted(bears, key=lambda bear: bear["world_x"])
    if (type(cx) is not int or rear["world_x"] >= cx + 10 or front["world_x"] <= cx + 448
            or front["mode"] != 8 or rear["mode"] != 2):
        return
    pads = list(keys)
    for i in (0, 1):
        p = motion[36+i]
        if p["mode"] == 2 and not p["vertical_offset"] and p["world_x"] - rear["world_x"] > 115:
            dy = rear["world_y"] - p["world_y"]
            pads[i] = LEFT | ((DOWN if dy > 0 else UP) if abs(dy) > 12 else 0)
    if tuple(pads) != keys:
        return "白熊被击出右侧，两人回身对准后方的熊", *pads


class Bears:
    """Break a two-edge camera lock or turn back for the last isolated bear."""
    flank = paired = smoke = counter = None

    def leave_last_hit(self, f, s, combat, motion, keys):
        """One bear adds eight pixels to the finisher. Let the sword earn the missing bar."""
        if (s.get("section_signal") not in (7, 8) or s.get("boss") or s.get("second_boss")
                or s.get("pause_combat") or not _pair(s, combat, motion) or keys[1] & (B | C | D)):
            return
        one, two = s["players"][1], s["players"][2]
        bar = one.get("gauge_pixels")
        if (one.get("weapon_id_hint") != "0x0262" or two.get("weapon_id_hint") != "0x0243"
                or one.get("lives_with_current") != 2 or two.get("lives_with_current") != 1
                or one.get("gauge_full") != 0 or two.get("gauge_full") != 0
                or type(bar) is not int or not 48 <= bar < 64
                or (bag(two) or {}).get("0x021B") != 1 or (bag(one) or {}).get("0x021B")
                or any(not p.get("panel_closed") or p.get("open_panel") for p in (one, two))):
            return
        live = [k for k in range(28, 36) if combat.get(k, {}).get("hp")]
        if (not 1 <= len(live) <= 2 or bar + len(live)*8 < 64
                or any(combat[k].get("role") != 67 or combat[k].get("form") != 67
                       or not positioned(motion.get(k, {})) for k in live)):
            return
        k = min(live, key=lambda i: combat[i]["hp"])
        a, b, bear = motion[36], motion[37], motion[k]
        if (combat[k]["hp"] > 60 or bear["mode"] not in (2, 3, 8)
                or bear["mode"] == 3 and abs(bear["world_x"]-b["world_x"]) < 140
                or a["mode"] not in (2, 3, 6) or b["mode"] not in (2, 3, 6)
                or abs(bear["world_x"]-a["world_x"]) > 148 or abs(bear["world_y"]-a["world_y"]) > 20
                or any(i != k and abs(motion[i]["world_x"]-b["world_x"]) < 164 for i in live)):
            return
        if getattr(self, "yield_bear", None) != k:
            self.yield_bear, self.yield_since = k, f
        if f-self.yield_since < 190:
            return "白熊已残血，血赵云停手让普通孔明攒出八阵图", keys[0], 0

    def _counter(self, f, s, c, m, bears):
        """Cover the exposed caster while the spear interrupts the raised paw."""
        old, self.counter = self.counter, None
        if (len(bears) != 2 or self.flank is not None or s.get("pause_combat")
                or s.get("section_signal") not in (6, 7, 8) or c[36]["hp"] >= c[37]["hp"]
                or s["players"][1].get("weapon_id_hint") not in ("0x024D", "0x0262")
                or s["players"][2].get("weapon_id_hint") != "0x0243"):
            return
        left, right = sorted(bears, key=lambda k: m[k]["world_x"])
        paw, caster, spear = m[left], m[36], m[37]
        x, y = paw["world_x"], paw["world_y"]
        dx = spear["world_x"] - x
        if (paw["mode"] != 3 or paw["vertical_offset"] or y <= 215
                or m[right]["world_x"] - spear["world_x"] <= 165
                or not 0 < caster["world_x"] - x <= 120 or not 0 < dx <= 190
                or max(abs(y - hero["world_y"]) for hero in (caster, spear)) >= 25):
            return
        identity = left, right, c[36]["hp"], c[37]["hp"]
        if old and old[0] == f - 1:
            start, strike = old[2:]
            if old[1] != identity or f - start >= 22 or caster["mode"] != 2 or spear["mode"] not in (2, 6):
                # Do not start a second input sequence against the same
                # raised paw while waiting for a hit or a recovery.
                self.counter = f, *old[1:]
                return
        else:
            if (not x < caster["world_x"] < spear["world_x"] or dx <= 120
                    or any(p["mode"] != 2 or p["vertical_offset"] for p in (caster, spear))):
                return
            start, strike = f, None
        if strike is None and dx <= 160:
            strike = f
        self.counter = f, identity, start, strike
        key = LEFT if strike is None else motion_key("28A", LEFT, f - strike) or 0
        return "普通孔明格挡熊爪，血赵云靠近后用大鹏展翅截击", LEFT | C, key

    def _wall_pair(self, f, s, c, m, bears):
        """A single bear on the left can claw twice before the next normal hit."""
        if (len(bears) != 1 or (s.get("section_signal") not in (6, 7)
                and not (s.get("section_signal") == 8 and getattr(self, "pinned_bear", None) == bears[0]))
                or s["players"][1].get("weapon_id_hint") != "0x0262"
                or s["players"][2].get("weapon_id_hint") != "0x0243"):
            return
        n = bears[0]
        target = m[n]
        cx = (s.get("camera") or {}).get("x")
        x, y = target["world_x"], target["world_y"]
        if type(cx) is not int or not -104 <= x - cx <= 100:
            return
        if not hasattr(self, "rear_at"):
            if (target["mode"] != 8 or x - cx > 24 or s.get("pause_combat")
                    or not all(0 < m[i]["world_x"] - x <= 90 and abs(m[i]["world_y"] - y) <= 23
                               for i in (36, 37))):
                return
            self.rear_at, self.rear_slot, self.thrust = f, n, None
        elif (self.rear_slot != n or self.rear_last != f - 1 or f - self.rear_at > 540
                or any(m[i]["mode"] in (8, 9, 10, 11, 12) for i in (36, 37))):
            return
        self.rear_last = f
        pads = []
        for i in (36, 37):
            me = m[i]
            dx, dy = me["world_x"] - x, me["world_y"] - y
            if i == 37 and self.thrust is not None:
                key = motion_key("28A", LEFT, f - self.thrust)
                if key is not None:
                    pads.append(key)
                    continue
                self.thrust = None
            if me["mode"] != 2 or me["vertical_offset"]:
                pads.append(0)
            elif dx > 100 or abs(dy) > 16:
                pads.append((LEFT if dx > 90 else 0) | (DOWN if dy < -10 else UP if dy > 10 else 0))
            elif i == 36:
                pads.append(LEFT | C)
            else:
                self.thrust = f
                pads.append(motion_key("28A", LEFT, 0))
        return "左边界的白熊倒地，普通孔明格挡起身爪，血赵云接大鹏展翅", *pads

    def _flanks(self, f, s, c, m, bears):
        """The camera locks when both bears wait off opposite edges."""
        weapon = s["players"][1].get("weapon_id_hint")
        if (s.get("section_signal") != 7 or not bears or len(bears) > 2
                or weapon not in ("0x024D", "0x0262")
                or s["players"][2].get("weapon_id_hint") != "0x0243"):
            return
        if self.flank is None:
            cx = (s.get("camera") or {}).get("x")
            if len(bears) != 2 or type(cx) is not int or s.get("pause_combat"):
                return
            rear, front = sorted(bears, key=lambda k: m[k]["world_x"])
            # Finish the weaker bear in reach. A clear health advantage
            # also warrants turning together when one flurry will not finish it.
            weak, strong = c[front]["hp"], c[rear]["hp"]
            if (not cx-80 <= m[rear]["world_x"] < cx
                    or not cx+448 < m[front]["world_x"] <= cx+540
                    or weak >= strong or (weak > 32 and 2 * weak > strong)
                    or not all(t["mode"] == 2 and not t["vertical_offset"]
                               for t in (m[rear], m[front], m[36], m[37]))
                    or any(not 0 < m[front]["world_x"] - m[k]["world_x"] <= 101
                           or abs(m[front]["world_y"]-m[k]["world_y"]) > 36 for k in (36, 37))):
                return
            self.flank, self.paired = f, (front, rear)
        if (not 0 <= f-self.flank < 650 or not set(bears).issubset(self.paired)
                or any(m[k]["mode"] in (8, 9, 10, 11, 12) for k in (36, 37))):
            self.flank = f - 650
            return
        front, rear = self.paired
        fighting_front = front in bears
        target = m[front if fighting_front else rear]

        def approach(slot):
            me = m[slot]
            dx, dy = target["world_x"]-me["world_x"], target["world_y"]-me["world_y"]
            side = RIGHT if dx > 0 else LEFT
            lane = DOWN if dy > 7 else UP if dy < -7 else 0
            if (not fighting_front and target["mode"] == 3 and target["world_y"] <= 207
                    and me["mode"] == 2 and -240 < dx < 0):
                return LEFT | DOWN
            # Start the fan swing before pushing the remaining bear past
            # the left camera stop. Keep the sword and spear closer.
            reach = 110 if not fighting_front and slot == 36 and weapon == "0x024D" else 101
            if abs(dx) > reach:
                return side | lane
            if abs(dy) > 14:
                return lane
            return side | (A if (f-self.flank+1) % 6 < 3 else 0)

        first, second = (approach(k) for k in (36, 37))
        p = s["players"][2]
        if (not fighting_front and self.smoke is None and target["mode"] == 2
                and not target["vertical_offset"] and not s.get("pause_combat")
                and m[37]["mode"] == 2 and not m[37]["vertical_offset"]
                and 115 < m[36]["world_x"]-target["world_x"] <= 175
                and 170 < m[37]["world_x"]-target["world_x"] <= 235
                and abs(m[37]["world_y"]-target["world_y"]) <= 14
                and p.get("hud_item_id") == "0x022C"
                and (count := (bag(p) or {}).get("0x022C"))):
            self.smoke = _Seal(f, "0x022C", count, once=True)
        if self.smoke and not self.smoke.done:
            second = self.smoke.poll(f, s, 2, p, m[37])
            return "血赵云投烟雾弹，掩护普通孔明回身打熊", first, second
        return ("先打右侧残血的熊" if fighting_front else "确认右熊倒下，回身清左侧的熊"), first, second

    def __init__(self):
        self.last = self.slot = None
        self.keys = (0, 0)

    def poll(self, f, s, combat, motion):
        if (s.get("phase_byte") != 8 or s.get("boss") or s.get("second_boss")
                or not _pair(s, combat, motion)
                or any(p.get("open_panel") for p in s["players"].values())):
            return
        bears = []
        for k in range(28, 36):
            enemy = combat.get(k, {})
            if not enemy.get("hp"):
                continue
            role = enemy.get("role")
            # A one-HP crane or an invisible infantry slot may remain from the previous room.
            if role == 44 and enemy["hp"] == 1:
                continue
            if role == 56 and not any(e.get("slot") == k-27 for e in s.get("enemies", ())):
                continue
            if (role == enemy.get("form") == 48 and positioned(motion.get(k, {}))
                    and motion[k]["mode"] == 8 and motion[k]["vertical_offset"] < -32
                    and not any(e.get("slot") == k - 27 for e in (
                        *(s.get("enemies") or ()), *(s.get("edge_attacks") or ())))):
                # A bridge soldier can remain frozen in mid-air through the
                # tomb. A newly hit soldier, even off-screen, must still move.
                b = motion[k]
                mark = k, enemy["hp"], b["world_x"], b["world_y"], b["vertical_offset"]
                old = getattr(self, "bridge", None)
                since = old[1] if old and old[0] == mark and old[2] == f-1 else f
                self.bridge = mark, since, f
                if f-since >= 24:
                    continue
            if role != 67 or enemy.get("form") != role or not positioned(motion.get(k, {})):
                return
            bears.append(k)
        action = (self._counter(f, s, combat, motion, bears)
                  or self._flanks(f, s, combat, motion, bears)
                  or self._wall_pair(f, s, combat, motion, bears))
        if action is not None:
            return action
        if len(bears) != 1:
            return
        slot = bears[0]
        target = motion[slot]
        # Knockback can leave the last bear behind the left camera stop. The
        # ice fan still reaches it when walking left no longer moves either seat.
        cx = (s.get("camera") or {}).get("x")
        fan = motion[36]
        wall = (s.get("section_signal") == 7 and type(cx) is int and target["world_x"] < cx
                and s["players"][1].get("weapon_id_hint") == "0x024D"
                and s["players"][2].get("weapon_id_hint") == "0x0243"
                and 0 <= fan["world_x"] - cx <= 34 and target["world_y"] <= 207
                and 92 < fan["world_x"] - target["world_x"] <= 104
                and abs(target["world_y"] - fan["world_y"]) <= 17
                and target["mode"] == fan["mode"] == 2
                and not target["vertical_offset"] and not fan["vertical_offset"])
        if self.last != f - 1 or self.slot != slot:
            lead = min(motion[a]["world_x"] - target["world_x"] for a in (36, 37))
            self.upper = wall or (target["world_y"] <= 207 and lead >= 330)
            if not self.upper and (target["world_y"] < 240 or lead <= 155):
                return
            self.keys = (0, 0)
            self.crowded, self.separate = 0, False
            self.pinned = None
        self.last, self.slot = f, slot
        if s.get("pause_combat"):
            self.keys = (0, 0)
            self.crowded = 0
        elif wall:
            self.keys = (LEFT if self.keys[0] & A else LEFT | A, 0)
            return "普通孔明朝左用天罡劈水扇收尾", *self.keys
        else:
            # In either lane both heroes can run through the bear, turn
            # and cancel every attack. Reopen striking distance if pinned.
            if not getattr(self, "separate", False):
                close = (target["mode"] == 2 and not target["vertical_offset"]
                         and all(motion[k]["mode"] == 2 and not motion[k]["vertical_offset"]
                                 and abs(motion[k]["world_x"] - target["world_x"]) <= 20
                                 and abs(motion[k]["world_y"] - target["world_y"]) <= 17
                                 for k in (36, 37)))
                self.crowded = getattr(self, "crowded", 0) + 1 if close else 0
                self.separate = self.crowded >= 20
            if self.separate:
                # At the camera stop there may be less than 44 px to retreat.
                # Recheck both feet and the original bear before turning back.
                feet = tuple((motion[k]["world_x"], motion[k]["world_y"]) for k in (36, 37, slot))
                pinned = getattr(self, "pinned", None)
                if (pinned and pinned[0] == feet and f - pinned[1] >= 12
                        and s.get("section_signal") == 8 and type(cx) is int
                        and 0 <= target["world_x"] - cx <= 78
                        and s["players"][1].get("weapon_id_hint") == "0x0262"
                        and s["players"][2].get("weapon_id_hint") == "0x0243"
                        and all(motion[k]["mode"] == 2 and not motion[k]["vertical_offset"]
                                for k in (36, 37, slot))):
                    self.separate, self.crowded, self.pinned = False, 0, None
                    self.rear_at, self.rear_last, self.rear_slot = f, f, slot
                    self.pinned_bear, self.thrust = slot, f
                    return "左墙无法拉开，先用大鹏展翅打倒白熊", 0, DOWN
                elif not pinned or pinned[0] != feet:
                    self.pinned = feet, f
            self.keys = tuple(self.chase(motion[36+i], target, self.keys[i]) for i in (0, 1))
        return "回身清掉后方落单的熊", *self.keys

    def chase(self, hero, target, prev):
        dx, dy = target["world_x"]-hero["world_x"], target["world_y"]-hero["world_y"]
        side, lane = RIGHT if dx >= 0 else LEFT, DOWN if dy > 0 else UP
        if (getattr(self, "separate", False) and abs(dx) < 44 and abs(dy) <= 17
                and hero["mode"] == target["mode"] == 2
                and not hero["vertical_offset"] and not target["vertical_offset"]):
            return (RIGHT if dx <= 0 else LEFT) | (lane if abs(dy) > 8 else 0)
        if not self.upper and target["mode"] == 8 and abs(dx) <= 92 and abs(dy) <= 17:
            # In the lower lane, let the bear land at striking distance
            # instead of walking into the recovering sprite.
            return 0
        if target["mode"] == 3 and abs(dx) > 65 and abs(dy) < 34:
            return side | (DOWN if self.upper else UP)
        if abs(dx) > 92:
            return side | (lane if abs(dy) > 12 else 0)
        if abs(dy) > 17:
            return lane
        return side if prev & A else side | A
