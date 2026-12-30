"""Nanjun upper exit for a wounded Blood Zhao Yun after losing Kongming."""
if __package__:
    from .live_moves import motion_key
    from .live_throw import positioned, standing
    from .reactions import face_left, ready
    from .pgm import A, LEFT, RIGHT, UP, DOWN
else:
    from live_moves import motion_key
    from live_throw import positioned, standing
    from reactions import face_left, ready
    from pgm import A, LEFT, RIGHT, UP, DOWN


def upper_sign(s):
    camera = s.get("camera") or {}
    x, y = camera.get("x"), camera.get("y")
    if type(x) is not int or type(y) is not int:
        return False
    return any((u+x, v+y, w, h, pal, flip, tag) == (1877, 174, 48, 49, 7, 2, 0x56819A)
               for u, v, w, h, pal, flip, tag in s.get("sprites", ()))


def _swoop(s, combat, motion):
    """Move away from the incoming bird and out of its landing lane."""
    hero, p = motion[37], s["players"][2]
    if (s.get("section_signal") != 3 or s.get("pause_combat") or s.get("exit_hint")
            or not p.get("panel_closed") or not ready(p) or not standing(p, hero)):
        return
    for enemy in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
        if enemy.get("shape") != 0x54C8FF or type(enemy.get("slot")) is not int:
            continue
        k = enemy["slot"] + 27
        actor, pos = combat.get(k, {}), motion.get(k, {})
        if (actor.get("role") != 70 or not actor.get("hp") or not positioned(pos)
                or pos["mode"] != 3 or not -100 <= pos["vertical_offset"] <= -21):
            continue
        dx = pos["world_x"] - hero["world_x"]
        dy = pos["world_y"] - hero["world_y"]
        if 15 <= abs(dx) <= 145 and abs(dy) <= 16 and face_left(s, enemy) == (dx > 0):
            return (LEFT if dx > 0 else RIGHT) | (UP if dy >= 0 else DOWN)


class Upper:
    """Take the upper arrow once, without spending the herb on Kongming's fan."""

    def __init__(self):
        self.sign = self.arrival = self.attack = self.corner = None

    def poll(self, f, s, combat, motion, *, allow_dodge=True):
        phase = s.get("phase_byte")
        p = s.get("players", {}).get(2)
        body = motion.get(37, {})
        if phase not in (1, 2) or not wounded(s, combat, motion):
            return
        x, y = body["world_x"], body["world_y"]
        if phase == 1:
            step = _swoop(s, combat, motion) if allow_dodge else None
            if step is not None:
                return step, "血赵云斜退避开飞扑"
            if (s.get("section_signal") != 3 or not 1700 <= x <= 1950 or s.get("enemies")
                    or s.get("edge_attacks") or s.get("hit_lanes") or body["mode"] != 2
                    or body["vertical_offset"] or not p.get("position_valid")
                    or p.get("gauge_full") not in (0, 1, 2, 3)):
                return
            if upper_sign(s):
                self.sign = f
            if self.sign is not None and 0 <= f-self.sign <= 210:
                return (RIGHT if x < 1900 else UP), "血赵云末命从南郡上门避开黄盖"
            return
        if self.sign is None or not 0 <= f-self.sign <= 2800:
            return
        if self.arrival is None:
            self.arrival = f
        camera = (s.get("camera") or {}).get("x")
        if type(camera) is not int or not 0 <= camera <= 576 or not 0 <= x <= 1050:
            return 0, "等长廊镜头切换"
        snakes = []
        for k in range(28, 36):
            enemy, pos = combat.get(k, {}), motion.get(k, {})
            if enemy.get("role") == 72 and enemy.get("hp") and positioned(pos) and 0 <= pos["world_x"] <= 1100:
                snakes.append((pos["world_x"]-x, pos["world_y"]-y))
        if self.corner is None:
            if x < 972:
                # The snakes run in from either side. Only swing while the
                # nearest one stays within the reach of the current spear.
                near = min(((abs(dx), dx) for dx, dy in snakes if abs(dy) < 34 and abs(dx) < 158), default=None)
                if near:
                    if self.attack is None:
                        self.attack = f
                    side = LEFT if near[1] < 0 else RIGHT
                    return side | (A if (f-self.attack) % 10 < 5 else 0), "血赵云转身扫开近身毒蛇"
                self.attack = None
                step = 0 if (f-self.arrival) % 46 in (3, 4, 5) else RIGHT
                return step | (UP if y > 226 else DOWN if y < 224 else 0), "走长廊下侧避开蛇群"
            self.corner = f
        age = f-self.corner
        if not snakes or age >= 1450 or s.get("timer_hint") in (0, 1, 2):
            return RIGHT | UP, "从长廊右墙上行离开"
        side = LEFT if max(dx for dx, _ in snakes) <= 8 or age < 80 else RIGHT
        return side | (A if age and (age-1) % 10 < 5 else 0), "靠墙清蛇，保留薤叶芸香"


def wounded(s, combat, motion):
    p = s.get("players", {}).get(2)
    hero = combat.get(37, {})
    return (s.get("chapter") == 5 and s.get("chapter_signal") == 7
            and set(s.get("players", {})) == {2} and p and not p.get("open_panel") and not p.get("form_hint")
            and p.get("character_id") == 11 and p.get("lives_with_current") == 1
            and p.get("weapon_id_hint") == "0x0243" and 0 < (hero.get("hp") or 0) <= 52
            and hero.get("role") == hero.get("form") == 13 and positioned(motion.get(37, {}))
            and not any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
            and not any(s.get(k) for k in ("prompt", "boss", "second_boss", "transition",
                                            "position_suspended", "chests")))


class Stairs:
    """Let the wave land in front of the spear, before pursuing loot."""

    def __init__(self):
        self.cast = None
        self.retry = 0

    def poll(self, f, s, combat, motion):
        cast, self.cast = self.cast, None
        if (s.get("phase_byte") != 3 or s.get("section_signal") != 4
                or s.get("pause_combat") or not wounded(s, combat, motion)):
            return
        body, p = motion[37], s["players"][2]
        camera = (s.get("camera") or {}).get("x")
        if type(camera) is not int or not ready(p) or not standing(p, body):
            return
        incoming = False
        blades = {LEFT: set(), RIGHT: set()}
        for k in range(28, 36):
            enemy, pos = combat.get(k, {}), motion.get(k, {})
            if not (enemy.get("role") in (53, 58, 59, 60, 61) and enemy.get("hp") and positioned(pos)):
                continue
            dx = pos["world_x"]-body["world_x"]
            dy = abs(pos["world_y"]-body["world_y"])
            incoming |= pos["mode"] == 1 and 0 < dx <= 264 and dy <= 70
            # Troops still in the air are visible in their actor slots
            # before they can be selected by the normal ground planner.
            if (enemy["role"] == 53 and 12 <= abs(dx) <= 255 and dy <= 39
                    and pos["mode"] in (1, 2, 3) and abs(pos["vertical_offset"]) <= 110):
                blades[LEFT if dx < 0 else RIGHT].add(k)
        side = RIGHT if len(blades[RIGHT]) >= len(blades[LEFT]) else LEFT
        facing = face_left(s, p)
        bars = p.get("gauge_full")
        if len(blades[side]) >= 3 and bars in (2, 3, 4, 5) and facing is not None:
            if cast and cast[1] == f-1:
                start, _, original, slots, hp, fuel = cast
                if (original != side or facing != (side == LEFT) or hp != combat[37]["hp"]
                        or fuel != bars or not slots.intersection(blades[side])):
                    return
            elif f >= self.retry:
                if facing != (side == LEFT):
                    # Turning with a bare forward tap can become a dash
                    # when the quarter-circle repeats forward. A jump in
                    # the right third exposes the back as the wave lands.
                    if side == RIGHT and incoming and 448 * 2 // 3 < body["world_x"] - camera <= 448:
                        return DOWN | RIGHT, "石阶右侧斜转，等刀兵落地"
                    return side, "先转向同侧刀兵"
                start, slots = f, blades[side]
                self.retry = f + 235
            else:
                start = None
            if start is not None:
                key = motion_key("236B", side, f-start)
                if key is not None:
                    self.cast = start, f, side, slots, combat[37]["hp"], bars
                    return key, "血赵云用日月双华拦住石阶刀兵"
        if incoming and 225 < body["world_x"]-camera <= 448:
            return LEFT, "新兵从前方入场，后撤到中线"
