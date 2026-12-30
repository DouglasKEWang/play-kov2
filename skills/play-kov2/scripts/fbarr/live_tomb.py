"""Falling snakes, rolling barrels and hanging hammers in the ancient tomb."""
if __package__:
    from . import live_throw as throw
    from .live_moves import motion_key
    from .pgm import B, C, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
    import live_throw as throw
    from live_moves import motion_key
    from pgm import B, C, DOWN, LEFT, RIGHT, UP
    from reactions import face_left


def fire_barrels(s, combat, motion, terrain, allow_menu):
    """The short, dry corridor is the only new exception for the oil bombs."""
    p, actor, hero = (s.get("players") or {}).get(2), combat.get(37, {}), motion.get(37, {})
    ground = terrain.get(2) or {}
    if ((s.get("chapter"), s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal"))
            != (6, 6, 2, 4) or not p or set(s["players"]) != {2}
            or p.get("character_id") != 11 or p.get("lives_with_current") != 1
            or p.get("weapon_id_hint") != "0x0243" or p.get("form_hint") or not p.get("panel_closed")
            or actor.get("role") != 13 or actor.get("form") != 13 or not actor.get("hp")
            or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
            or not throw.standing(p, hero) or not (throw.bag(p) or {}).get(throw.FIRE)
            or any(s.get(k) for k in ("boss", "second_boss", "prompt", "transition",
                                      "position_suspended", "pause_combat"))
            or ground.get("ripple_frames") != 0 or ground.get("terrain") == "water_cue"
            or not s.get("sprites") or any(row[-1] in throw.RIPPLES for row in s["sprites"] if len(row) == 7)
            or not allow_menu and p.get("hud_item_id") != throw.FIRE):
        return
    left = face_left(s, p)
    for k in range(28, 36):
        enemy, body = combat.get(k, {}), motion.get(k, {})
        if (enemy.get("role") != 65 or enemy.get("form") != 65 or (enemy.get("hp") or 0) <= 1
                or not throw.positioned(body) or body["mode"] not in (0, 1, 2, 8)):
            continue
        dx, dy = body["world_x"] - hero["world_x"], body["world_y"] - hero["world_y"]
        if 90 <= abs(dx) <= 210 and abs(dy) <= 42 and left == (dx < 0):
            return throw.Aim(2, throw.FIRE, "古墓干道，火焰弹拦截木桶兵", 290, (k,))


class Tomb:
    """Called only for the surviving Blood Zhao Yun on the Wu route."""
    def __init__(self):
        self.hammers = self.jump = self.entry = None
        self.release = False
        self.look = self.fall = self.cast = None
        self.snake = self.guard = self.step = None

    def poll(self, f, s, combat, motion, player, hero):
        if s.get("boss") or s.get("second_boss"):
            return
        if s["section_signal"] == 3 and not self.release:
            # The floor distinguishes the first approach from later snakes.
            # Step away until the lowest one is close enough to intercept.
            if not any(row[-1] == 0x79F422 for row in s.get("sprites", ()) if len(row) == 7):
                return
            if self.entry is None:
                self.entry = f
            snakes = [motion.get(k, {}) for k in range(28, 36)
                      if combat.get(k, {}).get("role") == 72 and combat[k].get("hp")]
            if (0 <= f-self.entry < 165 and all(throw.positioned(body)
                    and body["vertical_offset"] <= -48 for body in snakes)):
                return LEFT | UP, "古墓入口先避开滚锤，等毒蛇降下来"
            self.release = True
            return
        if s["section_signal"] != 4:
            return
        wood = [motion.get(k, {}) for k in range(28, 36)
                if combat.get(k, {}).get("role") == 65 and combat[k].get("hp")]
        crane = next((motion.get(k, {}) for k in range(28, 36)
                      if combat.get(k, {}).get("role") == 44 and combat[k].get("hp")), None)
        if wood and crane:
            action = self._watch(f, s, combat[37], hero)
            if action is not None:
                return action
            if len(wood) == 1 and any(combat.get(k, {}).get("role") == 65
                                      and 0 < (combat[k].get("hp") or 0) <= 30 for k in range(28, 36)):
                action = self._separate(f, combat[37], hero, crane, wood[0])
                if action is not None:
                    return action
        if wood and len(wood) <= 2:
            action = self._intercept(f, combat, hero, player, wood)
            if action is not None:
                return action
        if not wood and not any(combat.get(k, {}).get("role") in (64, 67, 70, 72, 74, 76)
                                and combat[k].get("hp") for k in range(28, 36)):
            return self._vault(f, s, combat[37], hero, player)
        self.jump = self.hammers = None
        if (wood and all(throw.positioned(b) and b["mode"] == 0
                         and b["world_x"] > hero["world_x"] for b in wood)
                and min(b["world_x"] - hero["world_x"] for b in wood) <= 180):
            return RIGHT, "前方木桶兵尚未出动，跟上后再出枪"

    def _watch(self, f, s, actor, hero):
        """Watch the moving floor sprite separately from the flying boss."""
        camera = s.get("camera") or {}
        cx, cy = camera.get("x"), camera.get("y")
        if type(cx) is not int or type(cy) is not int or actor["hp"] > 16:
            return
        x, y = hero["world_x"] - cx, hero["world_y"] - cy
        hazards = [x - sx - w//2 for sx, sy, w, h, pal, _, sh in s.get("sprites", ())
                   if pal == 25 and 0x54EE00 <= sh < 0x54F400 and abs(y - sy - h) <= 50
                   and -12 <= x - sx - w//2 <= 180]
        if not hazards:
            return
        d = min(hazards)
        if getattr(self, "snake", None) is None:
            self.snake = f, actor["hp"]
        start, health = self.snake
        if not 0 <= f-start < 90 or health != actor["hp"]:
            return
        if getattr(self, "guard", None) is None:
            if d > 64:
                return 0, "左慈飞过，先看地面接近的威胁"
            self.guard = f
        if 0 <= f-self.guard < 36:
            return LEFT | C, "朝正在贴近的地面威胁格挡"

    def _separate(self, f, actor, hero, crane, barrel):
        """Sidestep a crossing barrel before lining up a second spear attack."""
        if not throw.positioned(barrel) or not throw.positioned(crane) or actor["hp"] > 16:
            return
        dx, dy = crane["world_x"] - hero["world_x"], crane["world_y"] - hero["world_y"]
        bx, by = barrel["world_x"] - hero["world_x"], barrel["world_y"] - hero["world_y"]
        if abs(dx) > 72 or abs(dy) > 40 or abs(bx) > 160 or abs(by) > 36:
            return
        if getattr(self, "step", None) is None:
            if (crane["vertical_offset"] != -85 or barrel["mode"] != 2
                    or dx*bx >= 0 or dy*by >= 0 or abs(bx) < 96 or abs(by) < 12):
                return
            self.step = f, LEFT if dx < 0 else RIGHT, UP if dy < 0 else DOWN
        start, side, line = self.step
        age = f-start
        if 0 <= age < 9:
            key = line if age < 3 else side | line if age < 6 else side
            return key, "错开木桶兵的冲线，朝飞鹤一侧移半步"

    def _intercept(self, f, combat, hero, player, wood):
        """Keep a bar for Zuo Ci. Only intercept a pair landing across our lane."""
        hp, bars = combat[37]["hp"], player.get("gauge_full")
        if (hp > 16 or type(bars) is not int or bars < 2
                or not all(throw.positioned(b) and b["mode"] == 1
                           and abs(b["world_x"] - hero["world_x"]) <= 104
                           and abs(b["world_y"] - hero["world_y"]) <= 48 for b in wood)):
            return
        # Brake briefly when one high barrel drops in from behind.
        # Spend no gauge without a second drop on the other side.
        if len(wood) == 1:
            body = wood[0]
            if body["vertical_offset"] < -145 and body["world_x"] < hero["world_x"]:
                if getattr(self, "look", None) is None:
                    self.look = f
                if 0 <= f-self.look < 8:
                    return 0, "木桶兵从身后落下，先看另一侧"
            return
        depth = max(b["vertical_offset"] for b in wood)
        if getattr(self, "fall", None) is None:
            left, right = sorted(b["world_x"] for b in wood)
            if depth >= -85 or not left < hero["world_x"] < right:
                return
            self.fall = f, hp, bars
        start, health, reserve = self.fall
        if not 0 <= f-start < 42 or hp != health or bars != reserve:
            return
        if getattr(self, "cast", None) is None:
            if depth < -52:
                return 0, "两侧木桶兵从空中落下，松键稳住位置"
            if depth >= -8:
                return
            self.cast = f
        if f < self.cast:
            return
        key = motion_key("82B", RIGHT, f-self.cast)
        if key is not None:
            return key, "血赵云长枪阵同时拦截两名木桶兵，留一格气"

    def _vault(self, f, s, actor, hero, player):
        """Cross the row of hanging hammers. Observe height before pressing B again."""
        camera = s.get("camera") or {}
        cx, cy = camera.get("x"), camera.get("y")
        if type(cx) is not int or type(cy) is not int:
            self.hammers = self.jump = None
            return
        x, y, z = hero["world_x"] - cx, hero["world_y"] - cy, hero["vertical_offset"]
        pins = [(sx + 8 - x, sy + h - y) for sx, sy, w, h, pal, _, shape in s.get("sprites", ())
                if w == 16 and pal == 20 and 0x79EE00 <= shape < 0x79F160]
        if not pins:
            self.hammers = self.jump = None
            return
        if getattr(self, "hammers", None) is None:
            if z:
                return
            self.hammers = f
        # Establish a clean rightward input before jumping. Do not buffer
        # directions from an earlier fight into a special move.
        if not 0 <= f-self.hammers < 288:
            self.jump = None
            return
        if getattr(self, "jump", None) is None:
            if z:
                return
            if f-self.hammers < 8 or not any(-18 <= dx <= 120 and abs(dy) <= 18 for dx, dy in pins):
                return RIGHT, "先看同线的落锤位置"
            self.jump = (f, f, 1, 0, actor["hp"], player.get("gauge_full"))
        start, previous, count, height, hp, gauge = self.jump
        if (not 0 <= f-start < 135 or hp != actor["hp"] or player.get("gauge_full") != gauge
                or z > 0 or not z and f-start > 5):
            self.jump = None
            return
        if count < 3 and f-previous >= 24 and z < height-28:
            previous, count = f, count+1
            self.jump = start, f, count, z, hp, gauge
        key = RIGHT | (B if f-previous < 4 else 0)
        return key, f"血赵云向右跃过落锤，第{count}跳"
