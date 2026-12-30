"""A final-life spear user and the two-sided support waves at Nanjun."""
if __package__:
    from . import live_throw as throw
    from .live_items import VECTOR, item_ready
    from .live_corridor import upper_sign
    from .live_baihe_hop import _SHIELD_LEAP
    from .live_beasts import facing_pack
    from .live_moves import motion_key
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left, gate_bolts, ready
else:
    import live_throw as throw
    from live_items import VECTOR, item_ready
    from live_corridor import upper_sign
    from live_baihe_hop import _SHIELD_LEAP
    from live_beasts import facing_pack
    from live_moves import motion_key
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from reactions import face_left, gate_bolts, ready


NAVAL, MILITIA, TORTOISE, SWORDS = "0x0223", "0x0218", "0x0215", "0x0227"


class GateWind:
    """Interrupt an approaching thrower before the spear gets pinned by Zhou Tai."""
    attempt = None
    retry = 0

    def poll(self, f, s, combat, motion, keys):
        prior, self.attempt = self.attempt, None
        if (s.get("section_signal") != 1 or not isinstance(s.get("boss"), dict) or s["boss"].get("name") != "周泰"
                or any(s.get(k) for k in ("prompt", "transition", "pause_combat", "position_suspended",
                                          "second_boss", "exit_hint", "chests"))
                or any(key & ~(UP | DOWN | LEFT | RIGHT) for key in keys)
                or (s.get("effects") or {}).get("shared_status_ticks")):
            return
        players = s.get("players", {})
        for i, char, role, weapon in ((1, 5, 5, "0x024C"), (2, 11, 13, "0x0243")):
            p, me = players.get(i, {}), combat.get(35+i, {})
            if (p.get("character_id") != char or p.get("lives_with_current") != 1
                    or p.get("weapon_id_hint") != weapon or not p.get("panel_closed")
                    or me.get("role") != role or me.get("form") != role
                    or not 0 < (me.get("hp") or 0) <= 24 or not throw.standing(p, motion.get(35+i, {}))):
                return
        fan, spear, boss = motion[36], motion[37], motion.get(28, {})
        if (players[1].get("gauge_full") not in (2, 3, 4, 5) or players[2].get("gauge_full") != 0
                or combat.get(28, {}).get("form") != 36 or combat[28].get("role") != 36 or not combat[28].get("hp")
                or not throw.positioned(boss) or boss["mode"] != 3 or boss["vertical_offset"]
                or not any(e.get("slot") == 1 and e.get("shape") == 0x34F4C8
                           for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())))):
            return
        side = 1 if boss["world_x"] > spear["world_x"] else -1
        if (abs(boss["world_x"] - spear["world_x"]) > 105 or abs(boss["world_y"] - spear["world_y"]) > 16
                or not 0 < (spear["world_x"] - fan["world_x"]) * side):
            return
        for k, _, _ in supports(combat, motion):
            other = motion[k]
            if (not 80 <= (fan["world_x"] - other["world_x"]) * side <= 165
                    or abs(fan["world_y"] - other["world_y"]) > 55 or other["mode"] != 2
                    or other["vertical_offset"] or not any(e.get("slot") == k-27 for e in s.get("enemies", ()))):
                continue
            key = (k, side, combat[36]["hp"], combat[37]["hp"], players[1]["gauge_full"])
            if prior and prior[:2] == (f-1, key):
                start = prior[2]
            elif f >= self.retry:
                start, self.retry = f, f+90
            else:
                return
            # Release the previous direction before starting down-up+B.
            age = f-start
            action = 0 if age < 2 else motion_key("28B", RIGHT if side > 0 else LEFT, age-2)
            if action is not None:
                self.attempt = f, key, start
                return action


class BoltPass:
    previous = None

    def poll(self, f, s, combat, motion, keys):
        """On a clear road, keep walking but open the threatened lane away from the partner."""
        old, self.previous = self.previous, None
        bolts = list(gate_bolts(s))
        team = s.get("players", {})
        if (len(bolts) != 1 or set(team) != {1, 2}
                or any(s.get(k) for k in ("prompt", "transition", "exit_hint", "position_suspended",
                                           "pause_combat", "boss", "second_boss", "chests", "drops"))
                or any(combat.get(k, {}).get("hp") for k in (*range(28, 36), 38, 39))
                or any(key not in (RIGHT, RIGHT | UP, RIGHT | DOWN) for key in keys)):
            return
        bolt = bolts[0]
        for i, char, role, weapon in ((1, 5, 5, "0x024C"), (2, 11, 13, "0x0243")):
            p, me, feet = team[i] or {}, combat.get(35+i, {}), motion.get(35+i, {})
            if (p.get("character_id") != char or p.get("lives_with_current") != 1
                    or p.get("weapon_id_hint") != weapon or not p.get("panel_closed")
                    or me.get("role") != role or me.get("form") != role or not me.get("hp")
                    or not ready(p) or not throw.standing(p, feet)
                    or type(p.get("lane_y")) is not int or type(p.get("center_x")) is not int):
                return
        for i, p in team.items():
            # The arrow travels about 10 px/tick. Walking right adds or removes
            # three from the closing speed. A diagonal step changes depth by one.
            dx = (bolt.front - p["center_x"]) * (1 if bolt.leftward else -1)
            dy = p["lane_y"] - bolt.lane
            peer = team[3-i]["lane_y"] - bolt.lane
            if not 0 <= dx <= bolt.warning or abs(peer) <= bolt.width + 4:
                continue
            step = UP if peer > 0 else DOWN
            if abs(dy) > bolt.width:
                # Only continue an existing sidestep if the same bolt still
                # approaches and returning now could put the feet back in line.
                speed = 13 if bolt.leftward else 7
                if (not old or old[:2] != (f-1, i) or old[2].leftward != bolt.leftward
                        or abs(old[2].lane - bolt.lane) > 2 or dy * peer >= 0
                        or not 0 < (old[2].front - bolt.front) * (1 if bolt.leftward else -1) <= 15
                        or abs(dy) > bolt.width + (dx + speed - 1) // speed):
                    continue
            self.previous = f, i, bolt
            if keys[i-1] != (RIGHT | step):
                return i, RIGHT | step


def contact(s, combat, motion, *, strike=False, opening=False):
    p = s.get("players", {}).get(2)
    me, boss = combat.get(37, {}), combat.get(28, {})
    hero, foe = motion.get(37, {}), motion.get(28, {})
    if (s.get("chapter") != 5 or s.get("chapter_signal") != 7 or s.get("phase_byte") != 0
            or s.get("section_signal") not in (1, 2) or set(s["players"]) != {2}
            or any(s.get(k) for k in ("prompt", "transition", "exit_hint", "position_suspended",
                                      "pause_combat", "second_boss", "chests"))
            or not isinstance(s.get("boss"), dict) or s["boss"].get("name") != "周泰"
            or not p or p.get("character_id") != 11 or p.get("lives_with_current") != 1
            or p.get("weapon_id_hint") != "0x0243"
            or not (throw.standing(p, hero) or (strike and ready(p) and throw.positioned(hero)
                                                and hero["mode"] == 3 and not hero["vertical_offset"]))
            or type(p.get("gauge_full")) is not int
            or not 0 <= p["gauge_full"] <= (5 if opening else 1)
            or me.get("role") != 13 or me.get("form") != 13 or not 0 < (me.get("hp") or 0) <= 72
            or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
            or boss.get("role") != 36 or not 1 < (boss.get("hp") or 0) <= 1056
            or not throw.positioned(foe)):
        return
    return foe["world_x"] - hero["world_x"], foe["world_y"] - hero["world_y"]


def supports(combat, motion):
    hero = motion[37]
    for k in range(29, 36):
        actor, body = combat.get(k, {}), motion.get(k, {})
        if (actor.get("role") == 53 and actor.get("hp") and throw.positioned(body)
                and body["mode"] in (1, 2, 3)):
            yield k, body["world_x"] - hero["world_x"], body["world_y"] - hero["world_y"]


def hall_pressure(s, combat, motion):
    """Leave the lower approach before a distant infantryman finishes his wind-up."""
    p = s.get("players", {}).get(2)
    me, feet = combat.get(37, {}), motion.get(37, {})
    if (s.get("chapter") != 5 or s.get("chapter_signal") != 7 or s.get("phase_byte") != 1
            or s.get("section_signal") != 3 or set(s["players"]) != {2}
            or any(s.get(k) for k in ("prompt", "transition", "exit_hint", "position_suspended",
                                      "pause_combat", "boss", "second_boss", "chests"))
            or not p or p.get("character_id") != 11 or p.get("lives_with_current") != 1
            or p.get("weapon_id_hint") != "0x0243" or not throw.standing(p, feet)
            or not p.get("position_valid") or type(p.get("lane_y")) is not int or p["lane_y"] < 160
            or me.get("role") != 13 or me.get("form") != 13 or not me.get("hp")
            or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))):
        return False
    for k in range(28, 36):
        soldier, body = combat.get(k, {}), motion.get(k, {})
        if (soldier.get("role") == 53 and soldier.get("hp") and throw.positioned(body)
                and body["mode"] == 3 and abs(body["vertical_offset"]) <= 15
                and 62 <= abs(body["world_x"]-feet["world_x"]) <= 255
                and abs(body["world_y"]-feet["world_y"]) <= 25):
            return True
    return False


def supply(s, combat, motion, allow_menu):
    """Screen a pair with lotus. Use one verified order while the boss is away."""
    point = contact(s, combat, motion)
    if not point:
        return
    p = s["players"][2]
    pack = throw.bag(p)
    distance = abs(point[0])
    if p["gauge_full"]:
        # A launched Zhou Tai can leave the spear with two soldiers behind.
        # Recheck both flanks after the wheel closes, before using the order.
        if (s.get("section_signal") == 1 and combat[28].get("form") == 36
                and combat[28]["hp"] < 1056 and combat[37]["hp"] > 32
                and ready(p) and p.get("panel_closed") and p["gauge_full"] == 1
                and (pack or {}).get(SWORDS) == 1 and (allow_menu or p.get("hud_item_id") == SWORDS)
                and motion[28]["mode"] == 8 and distance >= 180
                and motion[28]["vertical_offset"] < 0):
            infantry = list(supports(combat, motion))
            if len(infantry) >= 2 and all(dx * point[0] < 0 and abs(dx) >= 160
                                          and combat[k].get("form") == 53
                                          for k, dx, _ in infantry):
                return throw.Aim(2, SWORDS, "周泰被挑远，刀兵策牵制后方援兵", 288, (28,))
        return
    if not pack or distance <= 146:
        return
    troops = list(supports(combat, motion))
    if (combat[37]["hp"] <= 32 and distance > 151 and motion[28]["mode"] in (1, 2, 8)
            and troops and not any(motion[k]["mode"] == 3 and abs(dx) <= 145 and abs(dy) <= 28
                                   for k, dx, dy in troops)):
        code = NAVAL if pack.get(NAVAL) else MILITIA
        if code == MILITIA and not pack.get(code) and combat[37]["hp"] <= 8:
            code = TORTOISE
        if pack.get(code) == 1 and (allow_menu or p.get("hud_item_id") == code):
            return throw.Aim(2, code, "周泰远离，压制前后援兵", 288, (28,))
    count = pack.get(throw.LOTUS, 0)
    if not count or not throw.item_ready(s, 2, throw.LOTUS, count):
        return
    left = face_left(s, p)
    slots = tuple(k for k, dx, dy in troops
                  if abs(dy) < 35 and 25 <= abs(dx) <= 200 and left == (dx < 0)
                  and abs(motion[k]["vertical_offset"]) <= 48)
    if len(slots) >= 2:
        return throw.Aim(2, throw.LOTUS, "拦截周泰同侧援兵", 285, slots)


# Knife infantry's ground blast. These are the visible patches of fire,
# not the shadow of a grenade still in flight.
_BLAST = {
    0x6170CF: (32, 22), 0x6170FF: (80, 55), 0x617216: (96, 63),
    0x617394: (96, 66), 0x617524: (112, 67), 0x6176FD: (112, 68),
    0x6178DD: (112, 67), 0x617AB6: (128, 66), 0x617CCA: (112, 64),
    0x617E8E: (112, 65), 0x618059: (112, 59), 0x6181FA: (112, 52),
}


class GateSpear:
    def retap(self, f, s, combat, motion, key, previous):
        """Guard decisions can overlap. Use the last delivered C, even for a common block."""
        if previous & C:
            self.guard_key = f - 1
        released = f - getattr(self, "guard_key", f)
        return (getattr(self, "opened_with_rush", False) and key in (LEFT | C, RIGHT | C)
                and 1 < released <= 15 and not previous & C
                and contact(s, combat, motion) is not None)

    def step_into_blast(self, s, combat, motion, key):
        """Wait only while walking into a confirmed explosion near the feet."""
        camera = s.get("camera") or {}
        if (not getattr(self, "opened_with_rush", False)
                or key & ~(LEFT | RIGHT | UP | DOWN) or (key & (LEFT | RIGHT)) not in (LEFT, RIGHT)
                or type(camera.get("x")) is not int or type(camera.get("y")) is not int
                or s.get("section_signal") != 2 or not contact(s, combat, motion)
                or not any(combat.get(k, {}).get("role") == 53 and combat[k].get("hp")
                           for k in range(29, 36))):
            return False
        hero = motion[37]
        for x, y, width, height, palette, _, shape in s.get("sprites", ()):
            if palette != 4 or _BLAST.get(shape) != (width, height):
                continue
            dx = x + width//2 + camera["x"] - hero["world_x"]
            dy = y + height - 5 + camera["y"] - hero["world_y"]
            if (0 < abs(dx) <= 87 and abs(dy) <= 30
                    and key & (LEFT if dx < 0 else RIGHT)):
                return True
        return False

    @staticmethod
    def evade_arc(s, combat, motion):
        """Leave the landing line as Zhou Tai rises between two advancing swordsmen."""
        point = contact(s, combat, motion)
        if (not point or s.get("section_signal") != 1 or s["players"][2].get("gauge_full") != 0
                or not ready(s["players"][2]) or combat[28].get("form") != 36
                or combat[37]["hp"] > 25 or combat[28]["hp"] <= 528
                or motion[28]["mode"] != 3 or not -85 <= motion[28]["vertical_offset"] < 0
                or not 175 <= abs(point[0]) <= 255 or abs(point[1]) > 22
                or not any(e.get("slot") == 1 and e.get("shape") == 0x354644
                           for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())))):
            return
        hero = motion[37]
        sides = set()
        mobile = False
        for slot in range(29, 36):
            man, body = combat.get(slot, {}), motion.get(slot, {})
            if (man.get("role") != 53 or man.get("form") != 53 or not man.get("hp")
                    or not throw.positioned(body) or body["vertical_offset"]
                    or body["mode"] not in (2, 3, 8) or abs(body["world_y"]-hero["world_y"]) > 22):
                continue
            dx = body["world_x"] - hero["world_x"]
            if 0 < abs(dx) <= 140:
                sides.add(dx < 0)
                mobile |= body["mode"] in (2, 3)
        if mobile and len(sides) == 2:
            y = hero["world_y"]
            return UP if y >= 225 or (point[1] >= 0 and y > 177) else DOWN

    def __init__(self):
        self.cast = self.frame = None
        self.retry = self.burst = self.next_lift = 0
        self.lift = None

    @staticmethod
    def _sword_cover(s, combat, motion, point, previous):
        """At one slash from defeat, separate an enemy cut from Zhou Tai's return."""
        if (s["section_signal"] != 1 or combat[37]["hp"] > 11 or s["players"][2]["gauge_full"]
                or not s["players"][2].get("panel_closed") or motion[37]["mode"] != 2
                or motion[37]["vertical_offset"]):
            return
        rows = (*s.get("enemies", ()), *s.get("edge_attacks", ()))
        for k, dx, dy in supports(combat, motion):
            body = motion[k]
            if (combat[k].get("form") != 53 or body["mode"] != 3 or body["vertical_offset"]
                    or abs(dy) > 17 or not 5 <= abs(dx) <= 158):
                continue
            for e in rows:
                if e.get("slot") != k-27 or face_left(s, e) != (dx > 0):
                    continue
                pose = e.get("shape")
                # On the far side the boss is still airborne. With no bar and
                # the stick released, B can clear the low rear thrust on its own.
                if (pose in (0x4A1939, 0x4A1BE9) and abs(dx) > 100 and dx*point[0] < 0
                        and motion[28]["mode"] == 8 and motion[28]["vertical_offset"] < 0
                        and previous in (0, B)):
                    return B, "血赵云原地跳过后方刀兵突刺"
                # Leave the lower lane while the nearby blade is still winding up.
                if (pose in (0x4A0AC8, 0x4A0D14, 0x4A0FBF, 0x4A1397)
                        and abs(dx) <= 100 and motion[37]["world_y"] >= 200):
                    return UP, "血赵云在刀兵挥斩前离开下沿"

    def _flank(self, f, s, combat, motion, point, slot, turn, previous):
        """Cut a confirmed infantry string only if Zhou Tai is actually behind it."""
        dx, dy = point
        hero, foe = motion[37], motion[28]
        side = LEFT if dx < 0 else RIGHT
        left = face_left(s, s["players"][2])
        if left is None:
            return
        rows = (*s.get("enemies", ()), *s.get("edge_attacks", ()))
        if hero["mode"] == 2:
            for actor in rows:
                index = actor.get("slot")
                if type(index) is not int or not 2 <= index <= 8:
                    continue
                man, body = combat.get(27+index, {}), motion.get(27+index, {})
                if (man.get("role") != 53 or not man.get("hp") or not throw.positioned(body)
                        or body["mode"] != 3 or body["vertical_offset"]):
                    continue
                rx, ry = body["world_x"]-hero["world_x"], body["world_y"]-hero["world_y"]
                if (not 32 <= abs(rx) <= 168 or abs(ry) > 22
                        or face_left(s, actor) != (rx > 0)):
                    continue
                front = LEFT if rx < 0 else RIGHT
                shape = actor.get("shape")
                if (shape in (0x4A0AC8, 0x4A0D14, 0x4A0FBF, 0x4A1397)
                        and abs(dx) <= 132 and abs(dy) <= 30):
                    return front | C, "南郡刀兵正面突刺，先挡再追周泰"
                if (shape == 0x4A2E0D and dx*rx < 0 and foe["mode"] == 8
                        and abs(dx) <= 165 and -48 <= foe["vertical_offset"] < 0
                        and abs(ry) <= 16 and abs(rx) <= 112):
                    return (front if left != (rx < 0) else A), "周泰浮空，转身打断刀兵投掷"
            # Re-tapping C just after the hook can open the wheel. Only pay
            # for a burst if both the new charge and a rear soldier are live.
            block = getattr(self, "last_block", None)
            if (combat[37]["hp"] > 8 and block and block[1] == (side | C)
                    and previous == side and 1 < f-block[0] <= 6
                    and foe["mode"] == 3 and abs(dx) <= 210 and abs(dy) <= 20
                    and any(e.get("slot") == 1 and e.get("shape") == 0x352602 for e in rows)
                    and any(x*dx < 0 and abs(x) <= 145 and abs(y) <= 16
                            for _, x, y in supports(combat, motion))):
                return A | B, "飞钩后冲刺，刀兵夹击时解围"
        if not 48 <= abs(dx) <= 215 or abs(dy) > 30 or foe["vertical_offset"]:
            return
        if not turn:
            if (not 48 <= abs(dx) <= 195 or abs(dy) > 25 or left == (dx < 0)
                    or hero["mode"] != 3 or foe["mode"] not in (2, 3)
                    or type(slot) is not int or not 2 <= slot <= 8):
                return
            man, body = combat.get(27+slot, {}), motion.get(27+slot, {})
            if (man.get("role") != 53 or not man.get("hp") or not throw.positioned(body)
                    or body["mode"] != 8 or (body["world_x"]-hero["world_x"])*dx >= 0):
                return
            hook = foe["mode"] == 3
            if hook and not any(a.get("slot") == 1 and a.get("shape") in (0x35DDDE, 0x35E052, 0x35E2B7)
                                for a in rows):
                return
            turn = f, side, combat[37]["hp"], hook, None
        start, direction, hp, hook, cast = turn
        if (direction != side or combat[37]["hp"] != hp or f-start > 60
                or foe["mode"] != (3 if hook else 2)):
            return
        if hero["mode"] == 3:
            self.turn = turn
            return 0, "周泰迫近，停止追打受创刀兵"
        if hook:
            self.turn = turn
            return side | (UP if hero["world_y"] > 194 else DOWN), "周泰背后起钩，斜向错线"
        if left != (dx < 0):
            if cast is None:
                self.turn = turn
                return side, "转身面向周泰"
            return
        if abs(dy) <= 18 and abs(dx) <= 165:
            if cast is None:
                cast = f
            key = motion_key("28A", side, f-cast)
            if key is not None:
                self.turn = start, direction, hp, hook, cast
                return key, "大鹏展翅迎击背后接近的周泰"

    def _close_counter(self, f, s, combat, motion, previous, block, counter):
        """A fresh close guard after diagonal retreat can bring up the wheel."""
        hero, foe = motion[37], motion[28]
        if (foe["mode"] != 2 or foe["vertical_offset"] or hero["mode"] != 2
                or abs(foe["world_x"]-hero["world_x"]) > 85
                or abs(foe["world_y"]-hero["world_y"]) < 21):
            return
        left = face_left(s, s["players"][2])
        hp = combat[37]["hp"]
        for actor in s.get("enemies", ()):
            k = actor.get("slot")
            if type(k) is not int or not 2 <= k <= 8 or actor.get("shape") != 0x4A0635:
                continue
            body, man = motion.get(27+k, {}), combat.get(27+k, {})
            if (man.get("role") != 53 or not 0 < (man.get("hp") or 0) <= 18 or not throw.positioned(body)
                    or body["mode"] != 3 or body["vertical_offset"]):
                continue
            dx, dy = body["world_x"]-hero["world_x"], body["world_y"]-hero["world_y"]
            if (not 8 <= abs(dx) <= 64 or abs(dy) > 16 or left != (dx < 0)
                    or face_left(s, actor) != (dx > 0)):
                continue
            side, back = (LEFT, RIGHT) if dx < 0 else (RIGHT, LEFT)
            if counter:
                start, soldier, goal, initial = counter
                if (k, side, hp) != (soldier, goal, initial):
                    continue
            else:
                if (not block or block[1] != (side | C) or not 1 < f-block[0] <= 16
                        or previous not in (back | UP, back | DOWN)):
                    continue
                start = f
            key = motion_key("28A", side, f-start)
            if key is not None:
                self.counter = start, k, side, hp
                return key, "周泰已错线，截住面前残血援兵"

    def poll(self, f, s, combat, motion, *, busy=False, guarding=False, previous=0,
             chain_slot=None, reserved=False, close_guard=False):
        counter = getattr(self, "counter", None) if self.frame == f-1 else None
        self.counter = None
        turn = getattr(self, "turn", None) if self.frame == f-1 else None
        self.turn = None
        if self.frame != f - 1:
            self.last_block = None
        elif previous in (LEFT | C, RIGHT | C):
            self.last_block = f - 1, previous
        cast, lift = (self.cast, self.lift) if self.frame == f - 1 else (None, None)
        self.frame, self.cast, self.lift = f, None, None
        point = None if busy else contact(s, combat, motion, strike=bool(turn or chain_slot), opening=True)
        self.blade_cover = False
        if point and not reserved:
            step = self._sword_cover(s, combat, motion, point, previous)
            if step:
                self.blade_cover = True
                return step
        if (point and guarding and close_guard and not reserved and f >= self.burst
                and s["section_signal"] == 2 and not s["players"][2]["gauge_full"]
                and 8 < combat[37]["hp"] <= 16 and combat[28]["hp"] <= 300
                and motion[37]["mode"] == motion[28]["mode"] == 2 and not motion[28]["vertical_offset"]
                and 20 <= abs(point[0]) <= 105 and abs(point[1]) <= 20):
            # A second slash starting inside the first guard can turn C
            # into an item-wheel press as all three attackers converge.
            side = LEFT if point[0] < 0 else RIGHT
            troops = [k for k, dx, dy in supports(combat, motion)
                      if dx * point[0] > 0 and abs(dx) <= 95 and abs(dy) <= 16
                      and not motion[k]["vertical_offset"] and combat[k].get("form") == 53]
            if (previous == (side | C) and len(troops) >= 2
                    and any(e.get("slot") == k - 27 and e.get("shape") == 0x4A1939
                            and face_left(s, e) == (point[0] > 0)
                            for k in troops if motion[k]["mode"] == 3
                            for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())))):
                self.burst = f + 111
                return A | B, "周泰和两名刀兵贴近，血赵云用 A+B 解围"
        if (point and guarding and close_guard and not reserved and s["section_signal"] == 1
                and not s["players"][2]["gauge_full"] and combat[37]["hp"] <= 32):
            step = self._close_counter(f, s, combat, motion, previous,
                                       getattr(self, "last_block", None), counter)
            if step:
                return step
        if (point and not guarding and not reserved and s["section_signal"] == 1
                and not s["players"][2]["gauge_full"] and combat[37]["hp"] <= 25):
            step = self._flank(f, s, combat, motion, point, chain_slot, turn, previous)
            if step:
                return step
        if not point or motion[37]["mode"] != 2:
            return
        dx, dy = point
        gap = abs(dx)
        hp = combat[37]["hp"]
        p = s["players"][2]
        foe = motion[28]
        side, back = (LEFT, RIGHT) if dx < 0 else (RIGHT, LEFT)
        mode, z = foe["mode"], abs(foe["vertical_offset"])
        if (cast and len(cast) == 5) or p["gauge_full"] >= 2:
            # Keep a bar in reserve. The spear can miss even a close target
            # if Zhou Tai is still cutting across the lane when B is pressed.
            if (guarding or reserved or chain_slot or not ready(p) or not p.get("panel_closed")
                    or s["section_signal"] != 1 or mode != 2 or z
                    or combat[28].get("form") != 36 or combat[28]["hp"] != 1056
                    or not 2 <= p["gauge_full"] <= 5 or abs(dy) > 22 or not 10 <= gap <= 248
                    or not any(supports(combat, motion))):
                return
            if cast:
                if len(cast) != 5:
                    return
                start, direction, life, _, bars = cast
                if ((direction, life, bars) != (side, hp, p["gauge_full"])
                        or gap > 72 or abs(dy) > 16):
                    return
            else:
                if f < self.retry or face_left(s, p) != (dx < 0):
                    return
                if gap > 60 or abs(dy) > 11:
                    lane = DOWN if dy > 3 else UP if dy < -3 else 0
                    return side | lane, "血赵云先对准周泰脚线"
                start, self.retry = f, f + 95
            key = motion_key("46B", side, f-start)
            if key is not None:
                self.cast = start, side, hp, "46B", p["gauge_full"]
                if key & B:
                    self.opened_with_rush = True
                return key, "血赵云近身用猛龙出闸迎击周泰"
            return
        if p["gauge_full"]:
            # Confirm that the same landing is still in front before B.
            if guarding or mode not in (2, 3, 8):
                return
            # The opening rush can arrive before a safe cast. A full
            # gauge segment must not suppress the frontal block.
            if (not cast and not reserved and mode == 3 and z == 0 and s["section_signal"] == 1
                    and hp <= 32 and combat[28]["hp"] == 1056 and 45 <= gap <= 285 and abs(dy) <= 24
                    and any(e.get("slot") == 1 and face_left(s, e) == (dx > 0)
                            and e.get("shape") in (0x352602, 0x35298C, 0x352C7E, 0x353092, 0x3532D6)
                            for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())))):
                return side | C, "血赵云保留最后一格气，格挡周泰突进"
            if cast:
                start, direction, life = cast[:3]
                command = cast[3] if len(cast) > 3 else "236B"
                if (direction != side or life != hp or abs(dy) > 30 or gap > 266
                        or command == "46B" and (gap > 112 or abs(dy) > 25 or z or mode == 3)):
                    return
            else:
                if (f < self.retry or face_left(s, p) != (dx < 0) or mode == 3
                        or not 10 <= gap <= 248 or abs(dy) > 22 or z > 50):
                    return
                # On the opening approach a long sweep can spend the last
                # bar before Zhou Tai comes within reach. Keep the motion
                # interruptible and wait for a close, grounded target.
                rush = (hp <= 8 and s["section_signal"] == 1 and combat[28]["hp"] == 1056
                        and mode == 2 and not z)
                if rush and gap > 80:
                    lane = DOWN if dy > 2 else UP if dy < -2 else 0
                    return side | lane, "血赵云先靠近周泰，保留最后一格气"
                command = "46B" if rush else "236B"
                start, self.retry = f, f + 95
            key = motion_key(command, side, f-start)
            if key is not None:
                self.cast = start, side, hp, command
                if command == "46B":
                    return key, "血赵云近身用猛龙出闸迎击周泰"
                return key, "血赵云用日月双华追周泰落点"
            return

        troops = list(supports(combat, motion))
        if (s["section_signal"] == 2 and hp <= 8 and combat[28]["hp"] <= 165
                and not guarding and not reserved and gap >= 205):
            # Step across the thrower's line before committing to a long
            # launcher. A late aerial hit cannot cancel a released projectile.
            for k, x, lane in troops:
                if (dx * x < 0 and 110 <= abs(x) <= 280 and abs(lane) <= 28
                        and motion[k]["mode"] == 3 and not motion[k]["vertical_offset"]
                        and any(e.get("slot") == k - 27 and face_left(s, e) == (x > 0)
                                and e.get("shape") in (0x4A2E0D, 0x4A3017, 0x4A3197)
                                for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())))):
                    cross = UP if motion[37]["world_y"] >= 180 else DOWN
                    return cross | (RIGHT if x > 0 else LEFT), "周泰远离，斜向靠近刀兵避开投掷"
        if s["section_signal"] == 2 and hp <= 8 and combat[28]["hp"] <= 40 and abs(dy) <= 24:
            # Remain on the current lane as the officer flies out and returns.
            # Let close-range hit confirmation handle the actual finishing hits.
            if lift and lift[1] == side and 45 <= gap <= 250:
                start = lift[0]
            elif f >= self.next_lift and 80 <= gap <= 225 and mode in (1, 2, 8):
                start, self.next_lift = f, f+77
            else:
                start = None
            if start is not None:
                key = motion_key("28A", side, f-start)
                if key is not None:
                    self.lift = start, side
                    return key, "大鹏展翅守住周泰回场路线"
        if (s["section_signal"] == 2 and 8 < hp <= 16 and f >= self.burst
                and mode in (3, 8) and gap <= 92 and abs(dy) <= 23
                and any(motion[k]["mode"] == 3 and dx*x < 0 and abs(x) <= 85 and abs(y) <= 23
                        for k, x, y in troops)):
            self.burst = f+111
            return A | B, "周泰和刀兵夹击，血赵云解围"
        if mode == 8 and z == 0 and gap <= 74 and abs(dy) <= 31 and hp <= 32:
            return back, "周泰倒地，先退至枪尖距离"
        if mode != 3:
            return
        y = motion[37]["world_y"]
        if (combat[28]["hp"] <= 528 and gap <= 350 and abs(dy) <= 33 and z <= 98
                and any(motion[k]["mode"] in (2, 3) and abs(b) <= 42 and 8 < abs(a) <= 136
                        for k, a, b in troops)):
            vertical = UP if (dy >= 0 and y > 177) or y > 228 else DOWN
            return (vertical if s["section_signal"] == 2 else back | vertical), "错开周泰和援兵"
        if gap <= 225 and abs(dy) <= 26 and z <= 48:
            rear = any(x*dx < 0 and abs(x) <= 135 and abs(b) <= 10 for _, x, b in troops)
            # A throw already in flight from behind and a cut in front leave
            # no room for the usual sidestep. Pay once, then re-evaluate.
            if (not guarding and not reserved and f >= self.burst and s["section_signal"] == 1
                    and 8 < hp <= 16 and 0 < gap <= 88 and abs(dy) <= 14 and not z):
                shapes = {e.get("slot"): e.get("shape")
                          for e in (*s.get("enemies", ()), *s.get("edge_attacks", ()))}
                if (shapes.get(1) == 0x34F4C8 and any(
                        x*dx < 0 and 80 <= abs(x) <= 185 and abs(b) <= 14
                        and combat[k].get("form") == 53 and motion[k]["mode"] == 3
                        and motion[k]["vertical_offset"] == 0 and shapes.get(k-27) == 0x4A3197
                        for k, x, b in troops)):
                    self.burst = f + 111
                    return A | B, "周泰挥刀、背后刀兵投掷，血赵云用 A+B 解围"
            if gap <= 88 and (hp <= 32 or rear):
                return (UP if dy >= 0 and y > 177 else DOWN), "错开周泰双刀"
            # The opening double cut can catch a backward-facing block. Do
            # not spend health on an isolated officer or when already facing him.
            if (not guarding and not reserved and f >= self.burst and s["section_signal"] == 1
                    and gap <= 88 and 32 < hp <= 40 and not z and face_left(s, p) == (dx > 0)
                    and any(e.get("slot") == 1 and e.get("shape") == 0x34E141
                            and face_left(s, e) == (dx > 0)
                            for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())))
                    and any(x*dx < 0 and abs(x) <= 175 and abs(b) <= 16 for _, x, b in troops)):
                self.burst = f + 111
                return A | B, "背对周泰双刀且两侧受压，点按解围"
            # A frontal block can stop the first hook but leave the spear
            # exposed to its second cut. Check that the same lane is occupied
            # behind Zhou Tai before spending health to break through.
            if (not guarding and not reserved and f >= self.burst and s["section_signal"] == 1
                    and 12 < hp <= 24 and p["gauge_full"] == 0 and not z
                    and 108 <= gap <= 155 and abs(dy) <= 14
                    and any(e.get("slot") == 1 and e.get("shape") == 0x352602
                            and face_left(s, e) == (dx > 0) for e in s.get("enemies", ()))
                    and any(x * dx > 0 and gap <= abs(x) <= gap + 100 and abs(b) <= 15
                            and not motion[k]["vertical_offset"] and combat[k].get("form") == 53
                            for k, x, b in troops)):
                self.burst = f + 111
                return A | B, "周泰飞钩后有刀兵同线跟进，血赵云用 A+B 解围"
            # A frontal hook and a diving swordsman behind arrive together.
            # A block only faces one of them. Wait for the rear attacker to
            # leave the ground, so the escape lasts through both strikes.
            if (not guarding and not reserved and f >= self.burst and s["section_signal"] == 1
                    and 8 < hp <= 24 and 80 <= gap <= 155 and abs(dy) <= 20 and not z):
                shapes = {e.get("slot"): e.get("shape")
                          for e in (*s.get("enemies", ()), *s.get("edge_attacks", ()))}
                if (shapes.get(1) == 0x35DDDE and any(
                        x*dx < 0 and abs(x) <= 190 and abs(b) <= 18
                        and combat[k].get("form") == 53 and motion[k]["mode"] == 3
                        and motion[k]["vertical_offset"] <= -40 and shapes.get(k-27) == 0x49DA13
                        for k, x, b in troops)):
                    self.burst = f + 111
                    return A | B, "血赵云用 A+B 避开周泰飞钩和身后刀兵跳斩"
            block = getattr(self, "last_block", None)
            # Turning C back on too soon after the previous block opens
            # the item wheel. Keep facing the wind-up, then recheck.
            if (block and block[1] == (side | C) and previous == side and 1 < f - block[0] <= 16
                    and not guarding and not reserved and s["section_signal"] == 1 and 25 < hp <= 32
                    and 528 < combat[28]["hp"] < 1056 and 90 <= gap <= 190 and abs(dy) <= 24 and not z
                    and any(e.get("slot") == 1 and e.get("shape") in (0x34E141, 0x34E3CD)
                            and face_left(s, e) == (dx > 0)
                            for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())))):
                return side, "周泰抬刀，保持朝向后再挡"
            # When Zhou Tai immediately repeats the hook, C right after
            # backing off can open the item wheel. Release just once and
            # recheck the live attack next tick. Other guards keep priority.
            if (block and block[1] == (side | C) and 1 < f - block[0] <= 6
                    and previous in (back, back | UP, back | DOWN) and not guarding
                    and s["section_signal"] == 1 and hp <= 40 and gap <= 88 and not z
                    and any(e.get("slot") == 1 and e.get("shape") == 0x35DDDE
                            for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())))):
                return 0, "周泰再起钩，松手后重新核对格挡"
            return side | C, "血赵云格挡周泰飞钩"


_MEDICINE = "0x021C"

def _scholar(s, combat, motion, *, choosing=False, hall=False):
    """The original scholar is the Wu team's last survivor, both seals spent."""
    p = s.get("players", {}).get(1, {})
    me, hero = combat.get(36, {}), motion.get(36, {})
    if hall:
        if (s.get("boss") or s.get("chests")
                or (s.get("phase_byte"), s.get("section_signal")) not in ((1, 4), (1, 5), (3, 5), (3, 6))):
            return
    elif s.get("phase_byte") != 0 or s.get("section_signal") not in (0, 1, 2, 3):
        return
    if (s.get("chapter") != 5 or s.get("chapter_signal") != 7 or set(s.get("players", {})) != {1}
            or any(s.get(k) for k in ("position_suspended", "prompt", "transition", "exit_hint",
                                       "second_boss"))
            or (not choosing and (s.get("pause_combat") or p.get("open_panel")))
            or p.get("character_id") != 5 or p.get("lives_with_current") != 1
            or p.get("weapon_id_hint") != "0x0248" or p.get("form_hint")
            or me.get("role") != 5 or me.get("form") != 5 or not 0 < (me.get("hp") or 0) <= 64
            or any(combat.get(i, {}).get("hp") for i in (37, 38, 39))
            or not throw.positioned(hero) or (throw.bag(p) or {}).get("0x0230") != 0):
        return
    return p, hero


def guard_gate(s, combat, motion, key):
    pair = _scholar(s, combat, motion)
    if not pair or s.get("boss") or s.get("section_signal") == 3:
        return
    p, hero = pair
    if not ready(p) or hero["mode"] != 2 or hero["vertical_offset"]:
        return
    for enemy in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
        slot = enemy.get("slot")
        if type(slot) is not int or not 1 <= slot <= 8:
            continue
        actor, foe = combat.get(27+slot, {}), motion.get(27+slot, {})
        role, pose = actor.get("role"), enemy.get("shape")
        if (not actor.get("hp") or actor.get("form") != role or not throw.positioned(foe)
                or foe["mode"] != 3):
            continue
        dx = foe["world_x"] - hero["world_x"]
        dy = foe["world_y"] - hero["world_y"]
        gap, lane, z = abs(dx), abs(dy), foe["vertical_offset"]
        if face_left(s, enemy) != (dx > 0):
            continue
        side = LEFT if dx < 0 else RIGHT
        if (role == 59 and pose in _SHIELD_LEAP and -90 <= z <= -15
                and 35 <= gap <= 165 and lane <= 26):
            return side | C, "孔明面向跳砍的刀盾兵格挡"
        if (role == 53 and pose in (0x4A2E0D, 0x4A3017, 0x4A3197)
                and not z and 105 <= gap <= 255 and lane <= 26):
            return side | C, "孔明面向投掷的刀兵格挡"


class GateScholar:
    """Wait for a confirmed opening before spending the survivor's two bars."""

    def __init__(self):
        self.pulse = self.full_hp = self.last_meter = None
        self.next_cast = self.attempts = 0

    @staticmethod
    def _support(s, combat, motion, enemies, hero, distant, fallen):
        for enemy in enemies:
            slot = enemy.get("slot")
            if type(slot) is not int or not 2 <= slot <= 8:
                continue
            man, body = combat.get(27+slot, {}), motion.get(27+slot, {})
            if (man.get("role") != 53 or man.get("form") != 53 or not man.get("hp")
                    or not throw.positioned(body) or body["mode"] != 3 or body["vertical_offset"]):
                continue
            dx = body["world_x"] - hero["world_x"]
            dy = abs(body["world_y"] - hero["world_y"])
            if face_left(s, enemy) != (dx > 0):
                continue
            side, pose = LEFT if dx < 0 else RIGHT, enemy.get("shape")
            if (distant and pose in (0x4A2E0D, 0x4A3017, 0x4A3197)
                    and 28 <= abs(dx) <= 201 and dy <= 24):
                return side | A, "周泰远离，孔明打断刀兵投掷"
            if (fallen and pose in (0x4A0AC8, 0x4A0D14, 0x4A0FBF, 0x4A1397, 0x4A1939, 0x4A1BE9)
                    and 12 <= abs(dx) <= 155 and dy <= 20):
                return side | C, "周泰离开攻击线，孔明迎挡援兵突刺"


    @staticmethod
    def _crossfire(combat, motion, hero, gap, lane):
        if not 155 <= gap <= 250 or lane > 24:
            return
        # Two upright soldiers on opposite flanks can punish a long
        # blade animation. Leave their common line before either swings.
        sides = set()
        for slot in range(29, 36):
            man, body = combat.get(slot, {}), motion.get(slot, {})
            if (man.get("role") == man.get("form") == 53 and man.get("hp")
                    and throw.positioned(body) and body["mode"] == 2 and not body["vertical_offset"]):
                dx = body["world_x"] - hero["world_x"]
                if 0 < abs(dx) <= 135 and abs(body["world_y"] - hero["world_y"]) <= 22:
                    sides.add(dx < 0)
        return len(sides) == 2

    @staticmethod
    def _escort(enemies, combat, motion, hero):
        """Use only live, grounded swordsmen with known feet."""
        for slot in range(29, 36):
            man, body = combat.get(slot, {}), motion.get(slot, {})
            if (man.get("role") != 53 or man.get("form") != 53 or not man.get("hp")
                    or not throw.positioned(body) or body["mode"] not in (2, 3)
                    or body["vertical_offset"]):
                continue
            image = next((e for e in enemies if e.get("slot") == slot - 27), {})
            yield (body["world_x"] - hero["world_x"], body["world_y"] - hero["world_y"],
                   body["mode"], image)

    def _relief(self, f, s, p, combat, motion, hero, foe, enemies, pose, dx, dy, recovered):
        """Win a little space before choosing an item. Verify each dose separately."""
        section = s.get("section_signal")
        if section not in (2, 3) or not p.get("panel_closed"):
            return
        gap, lane = abs(dx), abs(dy)
        hp = combat[36]["hp"]
        stock = throw.bag(p) or {}
        x, y = p.get("center_x"), p.get("lane_y")
        facing = pose and face_left(s, next(e for e in enemies if e.get("slot") == 1)) == (dx > 0)
        swords = list(self._escort(enemies, combat, motion, hero))
        if section == 2:
            if hp <= 24 and stock.get(_MEDICINE) == 1:
                # A second attacker behind Zhou Tai will punish a chase
                # as he recovers. Step off their shared attack line.
                if (pose == 0x352296 and foe["mode"] == 3 and not foe["vertical_offset"]
                        and 110 <= gap <= 170 and lane <= 20 and type(y) is int and y < 180
                        and face_left(s, p) == (dx < 0)
                        and any(rx*dx > 0 and gap < abs(rx) <= 245 and abs(ry) <= 24
                                for rx, ry, _, _ in swords)
                        and not any(abs(rx) <= gap and abs(ry) <= 20 for rx, ry, _, _ in swords)):
                    return DOWN, "孔明让开周泰和同侧刀兵"
                if (facing and foe["mode"] == 3 and not foe["vertical_offset"]
                        and pose in (0x353092, 0x3532D6, 0x35355A, 0x3537BE)
                        and type(x) is int and abs(x - 224) >= 96 and 80 <= gap <= 275 and lane <= 22):
                    return (LEFT if dx < 0 else RIGHT) | C, "孔明提前架住周泰的冲刺"
                if foe["mode"] in (3, 8) and gap > 220:
                    for rx, ry, mode, image in swords:
                        if (rx*dx < 0 and mode == 3 and 110 <= abs(rx) <= 220 and abs(ry) <= 24
                                and image.get("shape") in (0x4A2E0D, 0x4A3017, 0x4A3197)
                                and face_left(s, image) == (rx > 0)):
                            return LEFT if dx < 0 else RIGHT, "周泰离远，孔明拉开背后的投掷刀兵"
            if recovered and not getattr(self, "naval_checked", False):
                if (facing and foe["mode"] == 3 and -150 <= foe["vertical_offset"] <= 0
                        and pose in (0x354B70, 0x354644, 0x35AA41, 0x35AD6A, 0x35B3C7)
                        and type(y) is int and y < 170 and 55 <= gap <= 170 and lane <= 28):
                    return DOWN, "孔明向下让开周泰的跳斩"
                if (stock.get(NAVAL) == 2 and foe["vertical_offset"] < 0
                        and self._opening(combat, motion, hero, naval=True)):
                    self.naval_checked = True
                    return self._choose(f, p, hp, naval=True)
        elif getattr(self, "naval_left", None) is not None:
            if (self.naval_left == 1 and foe["mode"] == 8 and 60 <= gap <= 180
                    and stock.get(NAVAL) == 1 and item_ready(s, 1, NAVAL, 1)
                    and 0 <= f - getattr(self, "last_naval", f) < 2
                    and any(mode == 3 and abs(rx) <= 75 and abs(ry) <= 22
                            and image.get("shape") == 0x49D7B4 for rx, ry, mode, image in swords)):
                if not hasattr(self, "last_naval"):
                    self.last_naval = f
                    self.naval_request = (f, 1)
                return D, "周泰浮空，孔明再用水兵策拦贴身的刀兵"
            if (self.naval_left == 0 and facing and foe["mode"] == 3 and not foe["vertical_offset"]
                    and pose in (0x35DDDE, 0x35E052, 0x35E2B7, 0x35E489)
                    and 100 <= gap <= 220 and lane <= 24 and type(y) is int and y >= 140
                    and any(rx*dx > 0 and abs(rx) < gap and abs(ry) <= 20
                            for rx, ry, _, _ in swords)):
                return UP, "孔明向上离开周泰和刀兵的合击线"

    def _choose(self, f, p, hp, *, naval=False):
        self.menu, self.naval = f, naval
        self.check_at = 8 if not naval and hp > 8 else 17
        self.step = 4 if self.check_at == 8 else 8
        self.before_bag, self.previous_hp = throw.bag(p), hp
        self.own_wheel = self.picked = False
        return 0, "水兵策开盘前松键" if naval else "威灵仙开盘前松键"

    @staticmethod
    def _opening(combat, motion, hero, *, naval=False):
        # Do not open a menu while a close support can get up and swing.
        for slot in range(28, 36):
            if not combat.get(slot, {}).get("hp"):
                continue
            foe = motion.get(slot, {})
            if not throw.positioned(foe):
                return False
            gap = abs(foe["world_x"] - hero["world_x"])
            if naval and slot != 28 and gap < 210:
                return False
            if gap < 120 or (not naval and gap < 320 and foe["mode"] != 8):
                return False
        return motion[28]["mode"] == 8

    def _restore(self, f, s, combat, motion):
        pair = _scholar(s, combat, motion, choosing=True)
        boss = combat.get(28, {})
        if (not pair or s.get("section_signal") != 2 or boss.get("role") != 36
                or boss.get("form") != 36 or not boss.get("hp")):
            self.menu = None
            return
        p, hero = pair
        stock = throw.bag(p)
        naval = getattr(self, "naval", False)
        code, count, title = (NAVAL, 2, "水兵策") if naval else (_MEDICINE, 1, "威灵仙")
        age = f - self.menu
        if (not 0 <= age <= 46 or s.get("position_suspended") or stock != self.before_bag
                or not throw.positioned(hero) or hero["mode"] != 2 or hero["vertical_offset"]
                or not self._opening(combat, motion, hero, naval=naval)):
            self.menu = None
            if self.own_wheel and p.get("open_panel") == "items":
                return C, f"援兵回场，取消{title}"
            return
        if age == 4:
            if p.get("open_panel") or not p.get("panel_closed") or s.get("pause_combat"):
                self.menu = None
                return
            self.own_wheel = True
            return C, f"孔明开盘找{title}"
        if age < self.check_at:
            return 0, f"孔明确认{title}"
        if p.get("open_panel") == "items" and self.own_wheel:
            row = next((r for r in p.get("panel_slots", ())
                        if r.get("id") == code and r.get("count") == count), None)
            self.check_at = age + getattr(self, "step", 8)
            if row and row.get("selected"):
                self.own_wheel = False
                return C, f"已选{title}，收盘"
            direction = row and VECTOR.get(str(row.get("direction")))
            if not self.picked and direction:
                self.picked = True
                return direction, f"选择{title}"
            self.menu = None
            return C, "取消选物，收盘"
        self.menu = None
        if not self.own_wheel and item_ready(s, 1, code, count):
            if naval:
                self.naval_request = (f, 2)
                return D, "周泰远离，孔明先用水兵策"
            self.drank = f
            return D, "周泰和援兵倒地，孔明用威灵仙"

    def _beasts(self, f, s, p, hero, combat, motion, bars):
        # Only cast a second time after observing a lower meter and a
        # fresh approach. Do not treat the command itself as a hit.
        if (not 1 <= bars < getattr(self, "pack_meter", 3)
                or f < getattr(self, "pack_retry", 0)):
            return
        side = facing_pack(s, p, hero, combat, motion)
        if side is not None:
            self.pack_meter, self.pack_retry = bars, f + 128
            self.hall_cast = f, side, 3
            return motion_key("46B", side, 0), "孔明等四兽同侧靠近再用落雷术"

    def _hall(self, f, s, combat, motion):
        pair = _scholar(s, combat, motion, hall=True)
        if (not pair or not ready(pair[0]) or not pair[0].get("panel_closed")
                or pair[1]["vertical_offset"] or combat[36]["hp"] > 48):
            self.hall_cast = None
            return
        p, hero = pair
        if getattr(self, "hall_cast", None):
            start, side, phase = self.hall_cast
            if s["phase_byte"] == phase and 0 <= f - start < 8 and hero["mode"] in (2, 6):
                label = "孔明靠墙用落雷术拦截双枪" if phase == 1 else "孔明等四兽同侧靠近再用落雷术"
                return motion_key("46B", side, f - start), label
            self.hall_cast = None
        bars = p.get("gauge_full")
        x, y = p.get("center_x"), p.get("lane_y")
        if (hero["mode"] != 2 or not s.get("sprites") or type(bars) is not int
                or not 0 <= bars <= 5 or type(x) is not int or type(y) is not int):
            return
        if s["phase_byte"] == 1 and s["section_signal"] == 5:
            # Approach the same upper exit as Blood Zhao Yun. Do not turn
            # toward it before seeing the arrow, or while a target remains.
            wx = hero["world_x"]
            if (not 1700 <= wx <= 1950 or s.get("enemies") or s.get("edge_attacks")
                    or s.get("hit_lanes")):
                return
            if upper_sign(s) and getattr(self, "seen_arrow", None) is None:
                self.seen_arrow = f
            if wx < 1900:
                return RIGHT, "孔明沿长廊靠近南郡上门"
            if getattr(self, "seen_arrow", None) is not None and 0 <= f - self.seen_arrow <= 210:
                return UP, "孔明见上门箭头，避开黄盖"
            return
        if s["phase_byte"] == 3 and s["section_signal"] == 6:
            # The right edge curves down before the stone lions. Walking
            # straight into the wall can keep the camera still for seconds.
            if (hero["world_x"] >= 1600 and x >= 370 and y < 194
                    and not s.get("enemies") and not s.get("edge_attacks") and not s.get("hit_lanes")):
                return RIGHT | DOWN, "孔明沿右墙向下绕过台阶"
            cast = self._beasts(f, s, p, hero, combat, motion, bars)
            if cast is not None:
                return cast
        spears = []
        for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
            slot = e.get("slot")
            if type(slot) is not int or not 1 <= slot <= 8:
                continue
            actor, body = combat.get(slot+27, {}), motion.get(slot+27, {})
            if (s["phase_byte"] == 3 and s["section_signal"] == 6
                    and actor.get("role") == 53 and actor.get("form") == 53 and actor.get("hp")
                    and throw.positioned(body) and body["mode"] == 3 and not body["vertical_offset"]
                    and e.get("shape") in (0x4A1939, 0x4A1BE9)):
                dx = body["world_x"] - hero["world_x"]
                if (0 < abs(dx) <= 130 and abs(body["world_y"] - hero["world_y"]) <= 23
                        and face_left(s, e) == (dx > 0)):
                    return (LEFT if dx < 0 else RIGHT) | C, "孔明面向突进的刀兵格挡"
            if (s["phase_byte"] == 1 and actor.get("role") == 70 and actor.get("hp") and throw.positioned(body)
                    and body["mode"] == 3 and -136 <= body["vertical_offset"] <= -60
                    and (x <= 95 or x >= 353) and y >= 180):
                dx = body["world_x"] - hero["world_x"]
                if (0 < abs(dx) < 225 and abs(body["world_y"] - hero["world_y"]) <= 24
                        and face_left(s, e) == (dx > 0)):
                    return (LEFT if dx < 0 else RIGHT) | C, "孔明面向俯冲飞鹰，避免在墙边背身起招"
            if (actor.get("role") != 58 or actor.get("form") != 58 or not actor.get("hp")
                    or not throw.positioned(body) or body["vertical_offset"] or body["mode"] not in (2, 3)):
                continue
            dx, dy = body["world_x"] - hero["world_x"], body["world_y"] - hero["world_y"]
            if dx and abs(dy) <= 24 and face_left(s, e) == (dx > 0):
                spears.append((dx, dy, body["mode"], e.get("shape")))
        if s["phase_byte"] == 3:
            # Separate the two spears before the front soldier closes
            # to point-blank range and the other one begins a lunge.
            if (s["section_signal"] == 5 and y >= 161 and any(abs(dx) <= 72 and abs(dy) <= 22 and dx * other < 0
                    and 100 <= abs(other) <= 165 and abs(lane) <= 22
                    for dx, dy, _, _ in spears for other, lane, _, _ in spears)):
                return UP, "孔明向上避开前后长枪夹击"
            return
        if not bars or 113 <= x <= 335 or getattr(self, "hall_attempted", False):
            return
        for dx, dy, mode, pose in spears:
            if (mode == 3 and pose in (0x4D630D, 0x4D72A1, 0x4D7425)
                    and 18 <= abs(dx) <= 160 and abs(dy) <= 20
                    and any(dx * other > 0 and abs(dx) < abs(other) <= 280 for other, *_ in spears)):
                side = LEFT if dx < 0 else RIGHT
                self.hall_attempted = True
                self.hall_cast = f, side, 1
                return motion_key("46B", side, 0), "孔明靠墙用落雷术拦截双枪"

    def poll(self, f, s, combat, motion):
        if s.get("phase_byte") in (1, 3):
            return self._hall(f, s, combat, motion)
        if getattr(self, "menu", None) is not None:
            return self._restore(f, s, combat, motion)
        pair = _scholar(s, combat, motion)
        boss, foe = combat.get(28, {}), motion.get(28, {})
        hp = boss.get("hp")
        if (pair and getattr(self, "drank", None) is not None and 0 < f - self.drank <= 60
                and _MEDICINE not in throw.bag(pair[0]) and combat[36]["hp"] > self.previous_hp):
            self.healed_until, self.drank = f + 840, None
        # A command alone is insufficient. Keep the two volleys separate
        # and count only an observed 2 -> 1 or 1 -> 0 in a complete bag.
        if pair and getattr(self, "naval_request", None):
            sent, before = self.naval_request
            if not 0 <= f - sent <= 60:
                self.naval_request = None
            elif throw.bag(pair[0]).get(NAVAL, 0) == before - 1:
                self.naval_left, self.naval_request = before - 1, None
        recovered = f < getattr(self, "healed_until", 0)
        if (not pair or s.get("section_signal") not in (1, 2, 3)
                or combat[36]["hp"] > (48 if recovered else 24)
                or boss.get("role") != 36 or boss.get("form") != 36
                or type(hp) is not int or hp <= 1 or not throw.positioned(foe)):
            self.pulse = None
            return
        p, hero = pair
        if not self.full_hp:
            self.full_hp = hp
        if self.pulse:
            start, side = self.pulse
            if 0 <= f - start < 8:
                self.pulse_frame = f
                return motion_key("46B", side, f - start), "孔明落雷术"
            self.pulse = None
        bars = p.get("gauge_full")
        boss_hud = s.get("boss")
        if (not ready(p) or hero["mode"] != 2 or hero["vertical_offset"]
                or not isinstance(boss_hud, dict) or boss_hud.get("name") != "周泰"
                or type(bars) is not int or not 0 <= bars <= 2 or foe["mode"] not in (2, 3, 8)):
            return
        dx, dy = foe["world_x"] - hero["world_x"], foe["world_y"] - hero["world_y"]
        gap, lane = abs(dx), abs(dy)
        enemies = (*s.get("enemies", ()), *s.get("edge_attacks", ()))
        pose = next((e.get("shape") for e in enemies if e.get("slot") == 1), None)
        if not bars:
            assist = self._relief(f, s, p, combat, motion, hero, foe, enemies, pose, dx, dy, recovered)
            if assist is not None:
                return assist
        if (s.get("section_signal") == 3 and not bars and combat[36]["hp"] <= 8
                and p.get("panel_closed") and type(p.get("lane_y")) is int):
            if (foe["mode"] == 8 and gap >= 175 and type(p.get("center_x")) is int
                    and (p["center_x"] <= 100 or p["center_x"] >= 348)
                    and any(e.get("slot") in range(2, 9)
                            and e.get("shape") in (0x4A2E0D, 0x4A3017, 0x4A3197)
                            and combat.get(e["slot"]+27, {}).get("role") == 53
                            and combat[e["slot"]+27].get("hp") for e in enemies)):
                # A thrown charge stays dangerous after its owner falls.
                # Jump before committing to a long attack over its shadow.
                for sprite in s.get("sprites", ()):
                    if len(sprite) != 7:
                        continue
                    x, y, w, h, pal, _, shape = sprite
                    if ((shape, w, h, pal) in ((0x4A2FDF, 16, 16, 13), (0x4A2FF3, 32, 16, 31))
                            and abs(x+w//2-p["center_x"]) <= 24 and abs(y+h-p["lane_y"]) <= 24):
                        return B, "孔明跳过刀兵投下的爆炸物"
            if (foe["mode"] == 3 and not foe["vertical_offset"] and pose == 0x35A2DD
                    and 155 <= gap <= 320 and -24 < dy <= 0
                    and 116 <= p["lane_y"] <= 178):
                target = next(e for e in enemies if e.get("slot") == 1)
                if face_left(s, target) == (dx > 0):
                    # Move diagonally when the lower lane would bring a
                    # pursuer into melee. Avoid turning to guard the rear.
                    for slot in range(29, 36):
                        man, body = combat.get(slot, {}), motion.get(slot, {})
                        if (man.get("role") == man.get("form") == 53 and man.get("hp")
                                and throw.positioned(body) and body["mode"] in (2, 3)
                                and not body["vertical_offset"]):
                            rx = body["world_x"] - hero["world_x"]
                            if (lane >= 8 and rx * dx < 0 and abs(rx) <= 255
                                    and abs(body["world_y"] - hero["world_y"]) <= 40):
                                return DOWN | (LEFT if dx < 0 else RIGHT), "孔明斜移，拉开背后刀兵"
                    if lane <= 20:
                        return DOWN, "孔明避开周泰远程攻击的脚线"
        if not bars and s.get("section_signal") == 2:
            cy = (s.get("camera") or {}).get("y")
            if (foe["mode"] == 2 and type(cy) is int and 168 <= hero["world_y"] - cy < 224
                    and self._crossfire(combat, motion, hero, gap, lane)):
                return UP, "孔明离开左右刀兵的夹击线"
            critical = combat[36]["hp"] <= 8
            early = combat[36]["hp"] <= 20 and hp <= self.full_hp // 2
            if ((critical or early) and not hasattr(self, "checked_medicine")
                    and (throw.bag(p) or {}).get(_MEDICINE) == 1 and self._opening(combat, motion, hero)):
                self.checked_medicine = True
                return self._choose(f, p, combat[36]["hp"])
        if not bars and (foe["mode"] == 8 or gap >= 155):
            reply = self._support(s, combat, motion, enemies, hero, gap >= 155, foe["mode"] == 8)
            if reply is not None:
                return reply
        if (foe["mode"] == 3 and not foe["vertical_offset"] and lane <= 26
                and (20 <= gap <= 166 and pose in (0x34E3CD, 0x34ED05, 0x34FF94, 0x3514BE)
                     or 25 <= gap <= 166 and pose in (0x35298C, 0x352C7E, 0x35E2B7,
                                                        0x35E489, 0x35041F, 0x350BDE))):
            return (LEFT if dx < 0 else RIGHT) | C, "孔明格挡周泰横刀"
        # The third wave reuses the same boss slot. A running slash can
        # already reach this lane while the supporting swordsman is closer.
        if s.get("section_signal") == 3 and not bars and foe["mode"] == 3 and lane <= 23:
            target = next((e for e in enemies if e.get("slot") == 1), None)
            if target and face_left(s, target) == (dx > 0):
                if (65 <= gap <= 205 and pose in (0x353092, 0x3532D6, 0x35355A, 0x3537BE)
                        or not foe["vertical_offset"] and 15 <= gap <= 160 and lane <= 22
                        and pose in (0x34E141, 0x34E8B7, 0x34F4C8)):
                    return (LEFT if dx < 0 else RIGHT) | C, "孔明格挡周泰追刀"
        # A failed motion must not be interpreted as meter spent. Retry
        # only in a new opening, at most once for an unchanged gauge.
        if (not bars or hp >= self.full_hp or not pose or foe["mode"] == 8
                or gap > 136 or lane > 22 or foe["vertical_offset"] < -35 or f < self.next_cast):
            return
        if self.last_meter != bars:
            self.last_meter, self.attempts = bars, 0
        if self.attempts >= 2:
            return
        left = face_left(s, p)
        if left is None:
            return
        side = LEFT if left else RIGHT
        self.attempts += 1
        self.next_cast = f + 140
        self.pulse_frame, self.pulse = f, (f, side)
        return motion_key("46B", side, 0), "孔明落雷术"
