"""Contest the last bear, then separate the rulers on the Wu route."""
if __package__:
    from . import live_throw as throw
    from .live_moves import motion_key
    from .live_throw import positioned
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
    import live_throw as throw
    from live_moves import motion_key
    from live_throw import positioned
    from pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from reactions import face_left


FIRE_CART = "0x0224"


def _rulers(combat, motion):
    slots = {}
    for k in range(28, 36):
        actor = combat.get(k, {})
        role = actor.get("role")
        if role not in (9, 22) or not actor.get("hp"):
            continue
        if role in slots or not positioned(motion.get(k, {})):
            return
        slots[role] = k
    if set(slots) == {9, 22}:
        return slots[9], slots[22]


def screen(s, combat, motion, terrain, allow_menu):
    """This dry courtyard can host both rulers before the HUD names either."""
    p, actor, hero = (s.get("players") or {}).get(2), combat.get(37, {}), motion.get(37, {})
    ground = terrain.get(2) or {}
    section = s.get("section_signal")
    item = FIRE_CART if section == 7 else throw.SMOKE
    if ((s.get("chapter"), s.get("chapter_signal"), s.get("phase_byte")) != (6, 6, 8)
            or section not in (6, 7) or not p or set(s["players"]) != {2}
            or p.get("character_id") != 11 or p.get("lives_with_current") != 1
            or p.get("weapon_id_hint") != "0x0243" or p.get("form_hint") or not p.get("panel_closed")
            or actor.get("role") != 13 or actor.get("form") != 13 or not actor.get("hp")
            or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
            or not throw.standing(p, hero) or not (throw.bag(p) or {}).get(item)
            or any(s.get(k) for k in ("prompt", "transition", "position_suspended", "pause_combat"))
            or ground.get("ripple_frames") != 0 or ground.get("terrain") == "water_cue"
            or not s.get("sprites") or any(row[-1] in throw.RIPPLES for row in s["sprites"] if len(row) == 7)
            or not allow_menu and p.get("hud_item_id") != item):
        return
    pair = _rulers(combat, motion)
    if not pair:
        return
    if item == FIRE_CART:
        sun, cao = (motion[k] for k in pair)
        dx, dy = sun["world_x"]-hero["world_x"], sun["world_y"]-hero["world_y"]
        rx, ry = cao["world_x"]-hero["world_x"], cao["world_y"]-hero["world_y"]
        # Only open a menu with both rulers off the spear's line. The cart
        # can continue to attack after the player returns to guarding.
        if (actor["hp"] <= 24 and p.get("gauge_full") == 0 and throw.bag(p).get(item) == 1
                and combat[pair[1]]["hp"]*3 <= 704 and sun["mode"] == 2 and cao["mode"] in (2, 3)
                and dx*rx < 0 and dy*ry > 0 and min(abs(dx), abs(rx)) >= (150 if allow_menu else 120)
                and min(abs(dy), abs(ry)) > 24 and max(abs(dy), abs(ry)) <= 48):
            return throw.Aim(2, FIRE_CART, "曹操血量不足三分之一，两人都错线时放连环火甲车", 435, pair)
        return
    if any(combat[k]["hp"] != 704 or motion[k]["mode"] != 2 for k in pair):
        return
    sun, cao = (motion[k] for k in pair)
    dx = sun["world_x"] - hero["world_x"]
    if ((96 if allow_menu else 24) <= abs(dx) <= 164 and abs(sun["world_y"]-hero["world_y"]) <= 32
            and abs(cao["world_y"]-hero["world_y"]) <= 64
            and (cao["world_x"]-hero["world_x"])*dx > 0 and face_left(s, p) == (dx < 0)):
        return throw.Aim(2, throw.SMOKE, "孙权和曹操从同侧错线靠近，放烟雾弹后等两人走位", 430, pair)


class Courtyard:
    """Foothold has verified the remaining seat, weapon and route."""
    def __init__(self):
        self.turn = self.bear = None

    def poll(self, f, s, combat, motion, player, hero):
        if s.get("section_signal") in (6, 7):
            pair = _rulers(combat, motion)
            if pair:
                return self.duel(f, player, pair, combat, motion, hero)
            if (s["section_signal"] == 7 and combat[37]["hp"] <= 16
                    and player.get("gauge_full") == 0):
                return self._last_sun(f, combat, motion, hero)
        if s.get("boss") or s.get("second_boss") or s.get("section_signal") != 6:
            return
        visible = {v.get("slot") for v in s.get("enemies", ())}
        active = [k for k in range(28, 36) if combat.get(k, {}).get("hp")
                  and (combat[k].get("role") != 56 or k-27 in visible)]
        if len(active) != 1:
            return
        target, body = combat[active[0]], motion.get(active[0], {})
        if (target.get("role") != 67 or target["hp"] > 32 or not positioned(body)
                or body["mode"] not in (2, 3) or body["vertical_offset"]):
            return
        dx = body["world_x"] - hero["world_x"]
        dy = body["world_y"] - hero["world_y"]
        if not 126 <= abs(dx) <= 218 or abs(dy) > 18:
            return
        side = LEFT if dx < 0 else RIGHT
        if self.bear is None:
            left = face_left(s, player)
            if left is None:
                return
            if left != (dx < 0):
                if self.turn is None:
                    self.turn = f
                if 0 <= f-self.turn < 8:
                    return side, "先朝最后一只白熊转身"
                return
            self.bear = f, side, combat[37]["hp"]
        start, face, hp = self.bear
        if 0 <= f-start < 8 and side == face and hp == combat[37]["hp"]:
            return motion_key("28A", side, f-start), "血赵云用大鹏展翅，停在最后一只白熊的爪击范围外"

    def duel(self, f, player, pair, combat, motion, hero):
        """Turn after a cross-up, then wait for a real attack before A+B."""
        first, second = pair
        sun, cao = motion[first], motion[second]
        x, y = hero["world_x"], hero["world_y"]
        dx, dy = sun["world_x"] - x, sun["world_y"] - y
        rx, ry = cao["world_x"] - x, cao["world_y"] - y
        pivot = getattr(self, "pivot", None)
        if pivot is None:
            if (dx*rx >= 0 or not 40 <= abs(rx) <= 200 or not 0 < ry <= 76
                    or sun["mode"] != 8 or sun["vertical_offset"] > -55 or cao["mode"] != 2):
                return
            self.pivot = pivot = f, LEFT if rx < 0 else RIGHT, combat[37]["hp"]
            self.counter = self.ready = None
        start, side, hp = pivot
        age = f-start
        if 0 <= age < 15:
            if (dx*rx >= 0 or combat[37]["hp"] != hp or sun["mode"] != 8
                    or cao["mode"] != 2 or (side == LEFT) != (rx < 0)):
                return
            back = RIGHT if side == LEFT else LEFT
            key = side if age < 2 or age >= 11 else back | DOWN if age < 8 else DOWN
            return key, "孙权浮空，血赵云斜退半步再回身截曹操"
        if not self.ready and not (dx*rx > 0 and sun["mode"] == 8 and cao["mode"] in (3, 6)):
            return
        danger = any(abs(target["world_x"]-x) <= 212 and abs(target["world_y"]-y) <= 24
                     and abs(target["vertical_offset"]) <= 84 and target["mode"] in (3, 6)
                     for target in (sun, cao))
        if not danger:
            self.counter = None
        elif self.counter is None:
            self.counter = f
            self.ready = True
        if not hasattr(self, "parry"):
            self.parry = self.slip = None
        if player.get("gauge_full") == 0 and combat[37]["hp"] <= 32:
            # The oncoming ruler can be blocked when his partner is out of lane.
            if (danger and f == self.counter
                    and cao["mode"] == 3 and 128 <= abs(rx) <= 212 and abs(ry) <= 24
                    and abs(dy) > 24 and abs(cao["vertical_offset"]) <= 84):
                self.parry = f, RIGHT if rx > 0 else LEFT, combat[37]["hp"]
            if self.parry is not None:
                begin, face, health = self.parry
                if health != combat[37]["hp"]:
                    self.parry = None
                    return
                if 0 <= f-begin < 23:
                    return face | C, "孙权还在另一条线，先格挡曹操的正面突进"
                if (0 <= f-begin < 110 and (rx > 0) != (face == RIGHT)
                        and sun["mode"] == 3 and abs(dx) <= 56
                        and abs(dy) >= 23 and abs(rx) >= 162):
                    away = LEFT if rx > 0 else RIGHT
                    self.slip = f, away | (UP if dy > 0 else DOWN), health
                    self.parry = None
            if (self.slip is not None and 0 <= f-self.slip[0] < 35
                    and combat[37]["hp"] == self.slip[2] and sun["mode"] == 3):
                return self.slip[1], "曹操已越过身侧，先斜移离开孙权的攻击线"
        if player.get("gauge_full") == 0 and combat[37]["hp"] <= 24:
            action = self._crossfire(f, combat[37]["hp"], sun, cao, dx, dy, rx, ry)
            if action:
                return action
            action = self._turn_back(f, combat[37]["hp"], sun, cao, combat[second]["hp"], dx, dy, rx, ry)
            if action:
                return action
            drift = self._cart_step(f, player, combat[37]["hp"], sun, cao, dx, rx, ry)
            if drift:
                return drift
        if self.counter is None:
            return
        if 0 <= f-self.counter < 4:
            hp = combat[37]["hp"]
            if hp <= 16:
                # At 3 HP the A+B and A traces were identical. Do not assume
                # a free escape, or pay eight HP for an enemy crossing behind.
                if (hp > 8 and dx*rx < 0 and sun["mode"] == 8 and cao["mode"] == 3
                        and abs(dx) <= 152 and abs(rx) <= 96
                        and player.get("gauge_full") == 0):
                    return B, "曹操从背后突入，血赵云零气按 B 脱身，保留体力"
                return
            return A | B, "两名首领同场，迎击同线起手按 A+B 脱身"

    def _crossfire(self, f, hp, sun, cao, dx, dy, rx, ry):
        """Use a rising strike or a sidestep instead of paying for another A+B."""
        if not hasattr(self, "rise"):
            self.rise = self.swerve = None
        if self.counter == f and dx*rx < 0 and abs(dy) <= 20:
            if (sun["mode"] == 6 and 96 <= abs(dx) <= 180 and cao["mode"] == 3
                    and cao["vertical_offset"] < -48 and abs(rx) <= 56 and abs(ry) <= 24):
                self.rise = f, LEFT if dx < 0 else RIGHT, hp
            elif (sun["mode"] == 3 and abs(dx) <= 56 and cao["mode"] == 8
                  and abs(rx) > 160 and cao["vertical_offset"] < -48):
                self.swerve = f, RIGHT if rx > 0 else LEFT, UP if dy > 0 else DOWN, hp
        if self.rise:
            start, side, health = self.rise
            if 0 <= f-start < 8 and hp == health and sun["mode"] == 6:
                return motion_key("28A", side, f-start), "曹操还在空中，大鹏展翅截孙权"
            self.rise = None
        if self.swerve:
            start, side, step, health = self.swerve
            if (0 <= f-start < 60 and hp == health and sun["mode"] == 3
                    and dx*rx < 0 and (rx > 0) == (side == RIGHT)
                    and (cao["mode"] == 8 or abs(rx) > 152)):
                return side | step, "曹操被挑到远处，斜退让过孙权，等曹操起身后再对线"
            self.swerve = None

    def _cart_step(self, f, player, hp, sun, cao, dx, rx, ry):
        bag = throw.bag(player)
        if not bag:
            return
        if bag.get(FIRE_CART):
            self.last_cart = f
            return
        seen = getattr(self, "last_cart", None)
        if (seen is not None and 0 < f-seen <= 120 and dx*rx < 0 and abs(dx) >= 160
                and abs(rx) < 140 and abs(ry) <= 24 and cao["mode"] == 3 and sun["mode"] in (2, 8)):
            self.last_cart = None
            self.dodge = f, LEFT if rx > 0 else RIGHT, UP if ry > 0 else DOWN, hp
            self.lift = f, hp
        if getattr(self, "dodge", None):
            start, side, step, before = self.dodge
            if (0 <= f-start < 29 and hp == before and dx*rx < 0
                    and (rx < 0) == (side == RIGHT)):
                return side | step, "连环火甲车已扣，先错开曹操的攻击线"
            self.dodge = None
        # Cao Cao can reach the spear before the cart finishes lifting Sun Quan.
        # Try a short rising strike while the other ruler is still airborne.
        lifted = getattr(self, "lift", None)
        if (lifted and hp == lifted[1] and 0 < f-lifted[0] <= 100 and dx*rx < 0
                and sun["mode"] == 8 and sun["vertical_offset"] < -20 and abs(dx) >= 180
                and cao["mode"] == 2 and 116 <= abs(rx) <= 188 and abs(ry) <= 20):
            self.cart_rise = f, RIGHT if rx > 0 else LEFT, hp
            self.lift = None
            self.last_rise = f
        if getattr(self, "cart_rise", None):
            start, face, before = self.cart_rise
            if (hp == before and 0 <= f-start < 8 and (rx > 0) == (face == RIGHT)
                    and sun["mode"] == 8 and abs(dx) >= 160):
                return motion_key("28A", face, f-start), "孙权被连环火甲车击飞，输入大鹏展翅迎击曹操"
            self.cart_rise = None

    def _turn_back(self, f, hp, sun, cao, cao_hp, dx, dy, rx, ry):
        """Let the weaker ruler dash past before crossing back in a clear lane."""
        recent = getattr(self, "last_rise", None)
        if (recent is not None and 0 < f-recent <= 600 and hp <= 16 and cao_hp <= 120
                and sun["mode"] == 8 and cao["mode"] == 3 and dx*rx < 0 and dy*ry > 0
                and abs(dx) > 120 and abs(rx) > 140 and min(abs(dy), abs(ry)) >= 36):
            self.last_rise = None
            self.flank = f, LEFT if rx < 0 else RIGHT, UP if ry > 0 else DOWN, hp
        if getattr(self, "flank", None):
            start, side, step, before = self.flank
            passed = (rx > 0) != (side == RIGHT) and abs(rx) >= 80
            if (0 <= f-start < 126 and before == hp and not passed
                    and min(abs(dy), abs(ry)) >= 24):
                return side | step, "曹操已从另一条线穿过，绕到背后让两人回到同侧"
            self.flank = None

    def _last_sun(self, f, combat, motion, hero):
        """Stay off the landing lane until Sun Quan walks back into spear range."""
        lone = [i for i in range(28, 36) if combat.get(i, {}).get("role") == 9 and combat[i].get("hp")]
        defeated = [i for i in range(28, 36) if combat.get(i, {}).get("role") == 22]
        if (len(lone) != 1 or len(defeated) != 1 or combat[defeated[0]].get("hp") != 0
                or not positioned(motion.get(lone[0], {}))):
            return
        slot = lone[0]
        sun = motion[slot]
        dx, dy = sun["world_x"]-hero["world_x"], sun["world_y"]-hero["world_y"]
        hp = combat[slot]["hp"]
        if hp <= 72:
            # Catch the victim before the controller follows the apparent
            # landing point into a wake-up attack.
            if not getattr(self, "catch", None):
                if (sun["mode"] != 8 or sun["vertical_offset"] >= -24
                        or not 80 <= abs(dx) <= 176 or abs(dy) > 20):
                    return
                self.catch = f, RIGHT if dx > 0 else LEFT, combat[37]["hp"]
            start, side, before = self.catch
            if (0 <= f-start < 9 and before == combat[37]["hp"]
                    and (dx > 0) == (side == RIGHT) and sun["mode"] == 8):
                return motion_key("236A", side, f-start), "孙权尚在空中，输入梨花刺衔接落点"
            return
        if hp < 176:
            return
        if not getattr(self, "returning", None):
            if (sun["mode"] != 8 or sun["vertical_offset"] > -36 or abs(dx) <= 175
                    or abs(dy) >= 24 or getattr(self, "last_sun_hp", None) == hp):
                return
            previous = getattr(self, "last_sun_hp", 0)
            self.second_launch = previous-hp >= 48
            self.returning = f, UP if dy >= 0 else DOWN, combat[37]["hp"]
            self.dip = None
            self.last_sun_hp = hp
        start, key, before = self.returning
        if (not 0 <= f-start <= 195 or combat[37]["hp"] != before
                or (abs(dx) < 48 and sun["mode"] != 8)):
            self.returning = None
            return
        if sun["mode"] == 2 and abs(dx) <= 116:
            if not self.second_launch or dy <= 0:
                self.returning = None
                return
            if self.dip is None:
                if dy > 32:
                    return DOWN, "孙权再次走近，先往下回线"
                self.dip = f
            if 0 <= f-self.dip < 8:
                return motion_key("28A", RIGHT if dx > 0 else LEFT, f-self.dip), "大鹏展翅后等孙权的脚线再出枪"
            self.returning = None
            return
        return key, "曹操已退场，错开孙权落地后的突进，等他走回枪距"
