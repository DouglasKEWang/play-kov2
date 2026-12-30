"""Let the rear spearman pass, then attack the elephant on a short line."""
if __package__:
    from .live_zhoutai import MILITIA
    from .live_moves import motion_key
    from .live_throw import Aim, bag, positioned, standing
    from .pgm import DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
    from live_zhoutai import MILITIA
    from live_moves import motion_key
    from live_throw import Aim, bag, positioned, standing
    from pgm import DOWN, LEFT, RIGHT, UP
    from reactions import face_left


def foot_supply(s, combat, motion, allow_menu):
    """Call militia only while the dismounted boss is launched and both flanks are occupied."""
    p, me, boss = s.get("players", {}).get(2), combat.get(37, {}), combat.get(28, {})
    hero, foe = motion.get(37, {}), motion.get(28, {})
    bar = s.get("boss") or {}
    if (s.get("chapter") != 6 or s.get("chapter_signal") != 6
            or s.get("phase_byte") != 0 or s.get("section_signal") != 1
            or not p or set(s["players"]) != {2} or p.get("character_id") != 11
            or p.get("weapon_id_hint") != "0x0243" or p.get("lives_with_current") != 1
            or me.get("role") != 13 or me.get("form") != 13 or not 0 < (me.get("hp") or 0) <= 16
            or p.get("gauge_full") != 0 or not p.get("panel_closed") or p.get("form_hint")
            or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
            or any(s.get(k) for k in ("second_boss", "prompt", "transition", "exit_hint",
                                      "pause_combat", "position_suspended"))
            or (bar.get("slot"), bar.get("name"), bar.get("hp_width")) != (1, "孟优", 704)
            or boss.get("role") != 45 or boss.get("form") != 45 or not 1 < (boss.get("hp") or 0) <= 120
            or not standing(p, hero) or not positioned(foe) or foe["mode"] != 8
            or foe["vertical_offset"] > -32 or not 128 <= abs(foe["world_x"] - hero["world_x"]) <= 256
            or (bag(p) or {}).get(MILITIA) != 1 or not allow_menu and p.get("hud_item_id") != MILITIA):
        return
    flanks = set()
    for k in range(29, 36):
        soldier, body = combat.get(k, {}), motion.get(k, {})
        if (soldier.get("role") not in (48, 58, 59) or not soldier.get("hp")
                or not positioned(body) or body["mode"] not in (1, 2, 3)):
            continue
        dx, dy = body["world_x"] - hero["world_x"], body["world_y"] - hero["world_y"]
        if body["mode"] == 3 and abs(dx) <= 144 and abs(dy) <= 28:
            return
        if 0 < abs(dx) <= 240 and abs(dy) <= 48:
            flanks.add(dx < 0)
    if len(flanks) == 2:
        return Aim(2, MILITIA, "孟优下象后被击飞，民兵策牵制两侧兵群", 300, (28,))


class Elephant:
    """Called only for the last survivor at the opening of chapter six."""
    def __init__(self):
        self.retreat = self.thrust = self.cast = self.seen = None
        self.last_strike = None
        self.retry = 0

    def poll(self, f, s, combat, motion, player, hero):
        rider, feet = combat.get(28, {}), motion.get(28, {})
        bar = s.get("boss") or {}
        if rider.get("role") == 45:
            return self._on_foot(f, s, rider, feet, combat[37], hero, bar)
        if (rider.get("role") != 42 or rider.get("form") != 42
                or not 1 < (rider.get("hp") or 0) <= 704 or not positioned(feet)
                or feet["vertical_offset"] or s.get("section_signal") not in (0, 1)
                or bar and (bar.get("slot"), bar.get("name"), bar.get("hp_width")) != (1, "孟优", 704)):
            return
        if bar:
            self.seen = f
        x, y = hero["world_x"], hero["world_y"]
        dx, dy = feet["world_x"] - x, feet["world_y"] - y
        side, away = (LEFT, RIGHT) if dx < 0 else (RIGHT, LEFT)
        # The spearman charges from behind while the elephant is still making
        # its entrance. Keep the dodge short and never cross the elephant.
        if feet["mode"] == 1 and 0 < dx <= 320 and dy < -2:
            if self.retreat is None:
                for k in range(29, 36):
                    soldier, runner = combat.get(k, {}), motion.get(k, {})
                    if (soldier.get("role") == 58 and soldier.get("hp") and positioned(runner)
                            and runner["mode"] == 3 and 0 < x-runner["world_x"] <= 200
                            and abs(y-runner["world_y"]) <= 24):
                        self.retreat = f
                        break
            if self.retreat is not None and 0 <= f-self.retreat < 50:
                return RIGHT | UP, "骑象孟优进场，向右上避开背后的冲兵"
        # His first charge starts before the nameplate. The rider in slot 28
        # is enough to step aside, but not to spend a bar.
        if feet["mode"] == 3 and abs(dx) <= 288 and abs(dy) <= 28:
            self.cast = self.thrust = None
            # The elephant can pin the spear against the bottom while a
            # soldier winds up behind us. Interrupt the closer attack lane.
            if bar and abs(dx) <= 64 and abs(dy) <= 23:
                for k in range(29, 36):
                    soldier, flank = combat.get(k, {}), motion.get(k, {})
                    if (soldier.get("role") == 48 and soldier.get("hp") and positioned(flank)
                            and flank["mode"] == 3 and (flank["world_x"]-x)*dx < 0
                            and abs(flank["world_x"]-x) <= 116 and abs(flank["world_y"]-y) <= 12):
                        return motion_key("6A", away, 0), "先打断身后同线起手的敌兵"
            cy = (s.get("camera") or {}).get("y")
            if bar and type(cy) is int and y-cy >= 205 and abs(dx) <= 130 and abs(dy) <= 23:
                return motion_key("6A", side, 0), "贴近下沿，前加普通攻击截住象身"
            return away | DOWN, "骑象孟优同线起手，斜退到下方"
        if (s["section_signal"] != 1 or self.seen is None or not 0 <= f-self.seen <= 180):
            return
        # A short 236A carries the spear clear when he dismounts. Read the
        # current body again each frame. 45 is already the unmounted boss.
        if (bar and rider["hp"] <= 210 and feet["mode"] in (2, 8)
                and abs(dx) <= 128 and abs(dy) <= 24):
            if getattr(self, "last_strike", None) is None:
                self.last_strike = f, side, combat[37]["hp"]
            start, direction, hp = self.last_strike
            if direction == side and hp == combat[37]["hp"]:
                key = motion_key("236A", side, f-start)
                if key is not None:
                    return key, "孟优将要下象，改用下、斜下、前加普通攻击"
        if self.cast:
            start, direction, hp, bars = self.cast
            key = motion_key("46B", direction, f-start)
            if (key is not None and side == direction and abs(dx) <= 88 and abs(dy) <= 22
                    and combat[37]["hp"] == hp and player.get("gauge_full") == bars and bar):
                return key, "猛龙出闸截住骑象孟优"
            self.cast = None
        # Keep a bar on the edge of his lane. Let him turn first and aim the
        # long single-target attack only once the spear is actually facing him.
        left = face_left(s, player)
        bars = player.get("gauge_full")
        if (bar and f >= self.retry and feet["mode"] == 2 and bars in (1, 2, 3, 4, 5)
                and 32 <= abs(dx) <= 64 and abs(dy) <= 18 and (side == LEFT) == left):
            self.retry = f+85
            self.cast = f, side, combat[37]["hp"], bars
            self.thrust = None
            return motion_key("46B", side, 0), "猛龙出闸截住骑象孟优"
        if self.thrust:
            start, direction = self.thrust
            key = motion_key("6A", direction, f-start)
            if key is not None and direction == side:
                return key, "朝骑象孟优按前和普通攻击"
            self.thrust = None
        if feet["mode"] in (2, 8) and abs(dx) <= 192 and abs(dy) <= 21 and left is not None:
            if (side == LEFT) != left:
                return side, "枪尖转向骑象孟优"
            self.thrust = f, side
            return motion_key("6A", side, 0), "朝骑象孟优按前和普通攻击"


    def _on_foot(self, f, s, rider, feet, actor, hero, bar):
        """Close the distance when the leaping attack lands on the far side."""
        if (s.get("section_signal") != 2 or rider.get("form") != 45
                or (bar.get("slot"), bar.get("name"), bar.get("hp_width")) != (1, "孟优", 704)
                or not 1 < (rider.get("hp") or 0) <= 64 or not positioned(feet)
                or feet["mode"] not in (2, 3) or feet["vertical_offset"]):
            return
        dx, dy = feet["world_x"] - hero["world_x"], feet["world_y"] - hero["world_y"]
        if not 28 <= abs(dx) <= 148 or abs(dy) > 26:
            return
        side = LEFT if dx < 0 else RIGHT
        if not hasattr(self, "follow"):
            if feet["mode"] != 3:
                return
            self.follow = f, side, actor["hp"]
        start, direction, hp = self.follow
        if direction == side and actor["hp"] == hp:
            key = motion_key("236A", side, f-start)
            if key is not None:
                return key, "孟优落地收招，用下、斜下、前加普通攻击跟进"
