"""Last-life response to the overlap of carts, cavalry and swordsmen at Changban."""
if __package__:
    from . import reactions
    from .lane_escape import LaneEscape
    from .live_moves import motion_key
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
else:
    import reactions
    from lane_escape import LaneEscape
    from live_moves import motion_key
    from pgm import A, B, C, DOWN, LEFT, RIGHT, UP


def eligible(s, combat, counsel):
    """No change to runs that have accepted exact advice, other modes or other seats."""
    if ((s.get("chapter"), s.get("phase_byte")) != (3, 1)
            or not counsel.enable or counsel.mode != "N" or counsel.training or counsel.uses
            or s.get("section_signal") not in (1, 2, 3)
            or set(s.get("players") or ()) != {1}
            or any(s.get(k) for k in ("boss", "second_boss", "well", "prompt", "transition",
                                      "exit_hint", "pause_combat", "position_suspended"))):
        return False
    actor, p = combat.get(36, {}), s["players"][1]
    role = actor.get("role")
    return (role in (5, 13) and actor.get("form") == role and 0 < (actor.get("hp") or 0) <= 48
            and p.get("character_id") == (5 if role == 5 else 11)
            and (role == 5 or p.get("weapon_id_hint") == "0x0243")
            and p.get("lives_with_current") == 1
            and not any(combat.get(i, {}).get("hp") for i in (37, 38, 39)))


def _positioned(body):
    return all(type(body.get(k)) is int for k in ("world_x", "world_y", "vertical_offset"))


def _crossing(s, hero):
    """A short cart is still to our right, with another cart closing off the next lane."""
    cx = (s.get("camera") or {}).get("x")
    if type(cx) is not int:
        return False
    x, y = hero["world_x"]-cx, hero["world_y"]
    same = adjacent = False
    for cart in s.get("road_carts", ()):
        rect, line = cart.get("xywh") or (), cart.get("world_y")
        if (not cart.get("position_valid") or type(line) is not int or len(rect) != 4
                or rect[2] != 192 or type(rect[0]) is not int):
            continue
        nose, offset = rect[0]+64-x, abs(line-y)
        same |= 0 < nose <= 140 and offset <= 18
        adjacent |= -100 <= nose <= 100 and 18 < offset <= 36
    return same and adjacent


def _crowd(s, combat, motion, hero):
    """Two different swordsmen have landed, one close enough to begin a swing."""
    seen, close = set(), False
    for enemy in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
        slot = enemy.get("slot")
        if type(slot) is not int or not 1 <= slot <= 8:
            continue
        foe, body = combat.get(27+slot, {}), motion.get(27+slot, {})
        if (foe.get("role") != 53 or not foe.get("hp") or not _positioned(body)
                or body.get("mode") not in (2, 3, 6) or abs(body["vertical_offset"]) >= 26):
            continue
        dx, dy = abs(body["world_x"]-hero["world_x"]), abs(body["world_y"]-hero["world_y"])
        if dx <= 240 and dy <= 54:
            seen.add(slot)
            close |= dx <= 138 and dy <= 24
    return len(seen) >= 2 and close


class Road:
    def __init__(self):
        self.block = self.cast = self.opening = None
        self.attempted = False
        self.previous = 0
        self.lane = LaneEscape()
        self.corner = None
        self.countered = False

    def _crossfire(self, f, s, combat, motion, hero, hp, bars, key, previous):
        """A light attack cannot stop the horse charging from behind."""
        ongoing, self.corner = self.corner, None
        if not bars or hp > 16 or (not ongoing and (key != A or self.countered or previous & B)):
            return
        close, threats = [], []
        for slot in range(28, 36):
            foe, body = combat.get(slot, {}), motion.get(slot, {})
            if (foe.get("role") != 52 or not foe.get("hp") or not _positioned(body)
                    or body["vertical_offset"] or body.get("mode") not in (2, 3)
                    or abs(body["world_y"]-hero["world_y"]) > 18):
                continue
            dx = body["world_x"]-hero["world_x"]
            if abs(dx) <= 90:
                close.append(dx)
            if body["mode"] == 3 and 100 <= abs(dx) <= 200:
                threats.append(dx)
        if not any(front * rear < 0 for front in close for rear in threats):
            return
        if ongoing:
            start, last, before, left = ongoing
            if last != f-1 or before != (hp, bars):
                return
        else:
            if not s.get("sprites"):
                return
            left = reactions.face_left(s, s["players"][1])
            if left is None:
                return
            start = f
            self.countered = True
        button = motion_key("46B", LEFT if left else RIGHT, f-start)
        if button is not None:
            self.corner = start, f, (hp, bars), left
            return button, "落雷术避开两侧骑兵夹击"

    def poll(self, f, s, combat, motion, key, *, busy, guarded, retreat=None):
        block, self.block = self.block, None
        cast, self.cast = self.cast, None
        previous, self.previous = self.previous, key
        hero, p = motion.get(36, {}), s["players"][1]
        if (busy or not reactions.ready(p) or not _positioned(hero)
                or hero.get("mode") != 2 or hero["vertical_offset"]):
            return
        a = combat[36]
        role, hp, bars = a["role"], a["hp"], p.get("gauge_full")
        if s.get("section_signal") == 2:
            if role == 5 and not guarded:
                return self._crossfire(f, s, combat, motion, hero, hp, bars, key, previous)
            if role != 13 or hp > 24 or not retreat or key not in (UP, DOWN):
                return
            cx = (s.get("camera") or {}).get("x")
            if type(cx) is not int:
                return
            x, y = hero["world_x"] - cx, hero["world_y"]
            inward = LEFT if x > 273 else RIGHT if x < 175 else 0
            if not inward:
                return
            # Keep the current crowd as one threat. An individual rider can
            # pass behind us without the other flank becoming safe.
            step = self.lane.step(f, key, y, (role, retreat[0]))
            if step != key:
                return step | inward, "长坂撤步受阻，斜向回中场"
            return
        identity = role, hp, p.get("weapon_id_hint")
        horses = [motion.get(k, {}) for k in range(28, 36)
                  if combat.get(k, {}).get("role") == 52 and combat[k].get("hp")]
        approaching = any(_positioned(t) and t.get("mode") in (1, 2, 3, 6)
                          and 0 < t["world_x"]-hero["world_x"] <= 290
                          and abs(t["world_y"]-hero["world_y"]) <= 22 for t in horses)
        if block:
            start, last, before = block
            if (last == f-1 and identity == before and f-start < 16 and approaching
                    and s.get("road_carts")):
                self.block = start, f, identity
                return RIGHT | C, "血赵云迎挡冲车，避免落在骑兵枪尖"
            return
        if self.opening is None:
            if (s.get("section_signal") != 1 or hp > 32 or not guarded or not approaching
                    or not _crossing(s, hero)):
                return
            # With a cart in the adjacent lane, a neutral jump can land on
            # the first spear. The scholar's second C can open the wheel.
            if role == 5 and key == RIGHT | C and hp > 8 and not previous & (A | B):
                self.opening = role
                return A | B, "普通孔明用 A+B 避开冲车和骑兵"
            if role == 13 and key == B:
                self.opening = role
                self.block = f, f, identity
                return RIGHT | C, "血赵云迎挡冲车，避免落在骑兵枪尖"
            return
        if self.opening != role or horses or s.get("section_signal") != 1:
            return
        if cast:
            start, last, before, meter, side = cast
            if last != f-1 or identity != before or bars != meter or not _crowd(s, combat, motion, hero):
                return
        else:
            if (self.attempted or guarded or previous & B or bars not in (2, 3, 4, 5)
                    or not s.get("sprites") or not _crowd(s, combat, motion, hero)):
                return
            left = reactions.face_left(s, p)
            if left is None:
                return
            start, side = f, LEFT if left else RIGHT
            self.attempted = True
        command, move = ("46B", "落雷术") if role == 5 else ("236B", "日月双华")
        button = motion_key(command, side, f-start)
        if button is not None:
            self.cast = start, f, identity, bars, side
            return button, move + "拦截落地刀兵"
