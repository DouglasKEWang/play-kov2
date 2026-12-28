"""China 204 N. Attack a flying Zuo Ci when a tested launcher can reach him."""
if __package__:
    from . import solo_redblade as redblade
    from . import reactions
    from .live_chain import _body
    from .live_moves import motion_key
    from .pgm import A, B, DOWN, LEFT, RIGHT, UP
else:
    import solo_redblade as redblade
    import reactions
    from live_chain import _body
    from live_moves import motion_key
    from pgm import A, B, DOWN, LEFT, RIGHT, UP


# Only moves tested against the airborne crane. Measurements use the original
# characters' combat roles and the distance between their foot positions.
LAUNCH = {
    0: ("28A", "飞龙在天", 118, 8),
    1: ("236A", "狂风式", 64, 8),
    2: ("28A", "大鹏展翅", 86, 9),
    3: ("28A", "追天箭", 227, 8),
    4: ("28A", "冲腿", 131, 6),
    5: ("46B", "落雷术", 148, 12),
    6: ("28A", "天女散花", 72, 8),
    8: ("28B", "暴风术", 276, 16),
    9: ("jump", "原地跳跃攻击", 148, 15),
    11: ("28B", "狂龙旋舞", 140, 16),
    12: ("28A", "猛虎捶", 82, 10),
    13: ("28A", "大鹏展翅", 96, 8),
    14: ("28A", "追天箭", 269, 8),
    15: ("28A", "冲腿", 131, 15),
    16: ("28B", "天灯阵", 144, 9),
    # Hidden Diao Chan landed repeated hits during the crane's approach.
    # Use the meter-free launcher even with a bar available.
    17: ("28A", "天女散花", 92, 12),
    19: ("41236B", "落石阵", 436, 19),
    20: ("28A", "霸王虎爪", 50, 2),
}
# These two launchers were measured with the chapter-three spears. A
# halberd can seal the special and an unconfirmed weapon is not equivalent.
SPEARS = {12: "0x0241", 13: "0x0243"}


def _key(move, side, age, body):
    if move == "41236B":
        back = RIGHT if side == LEFT else LEFT
        directions = (back, back | DOWN, DOWN, DOWN | side, side | B)
        return directions[age // 4] if 0 <= age < 20 else None
    if move == "82B":
        return UP if age < 4 else DOWN | B if age < 8 else None
    if move == "A":
        return A if age < 4 else None
    if move in ("jump", "early"):
        strike = 12 if move == "early" else 17
        if age < 4:
            return B
        if age < strike:
            return 0
        if age < strike + 3 and body["vertical_offset"] < 0 and body["mode"] != 8:
            return A
        return None
    return motion_key(move, side, age)


class HeldFan:
    """Follow an observed ice fan while the matching spare stays in the bag."""

    def __init__(self):
        self.last = None
        self.confirmed = 0

    def observe(self, f, s, c):
        p = s.get("players", {}).get(1) or {}
        actor = c.get(36, {})
        spare = [(r.get("id"), r.get("count")) for r in p.get("item_candidates", ())
                 if r.get("id") in ("0x0248", "0x024C", "0x024D", "0x0261", "0x0262")]
        valid = (set(s.get("players") or {}) == {1} and p.get("character_id") == 14
                 and actor.get("role") == actor.get("form") == 16
                 and actor.get("hp") and not p.get("form_hint") and not s.get("transition")
                 and (s.get("chapter_signal"), s.get("phase_byte")) == (6, 2)
                 and spare == [("0x024C", 1)] and p.get("weapon_id_hint") in (None, "0x024D"))
        if not valid or self.last != f-1:
            self.confirmed = 0
        self.last = f
        if not valid:
            return s
        if p.get("weapon_id_hint") == "0x024D":
            self.confirmed = min(2, self.confirmed + 1)
        elif self.confirmed == 2:
            # This local view is for the encounter only. Keep the original
            # observation in the route history and in the combat lookup.
            return dict(s, players={1: dict(p, weapon_id_hint="0x024D")})
        else:
            self.confirmed = 0
        return s


def _talisman(s, p, width=24):
    # The same yellow talisman accompanied several different direction
    # changes. A fixed inverse sequence could spend a bar on another move.
    cx, lane = p.get("center_x"), p.get("lane_y")
    for x, y, w, h, pal, _, shape in s.get("sprites", ()):
        if (w, h, pal, shape) == (32, 19, 7, 0x5E38F7):
            if (type(cx) is not int or type(lane) is not int
                    or (abs(x + 16 - cx) <= width and 50 <= lane - (y + 9) <= 70)):
                return True
    return False


def _sun_clear(s, p, c, m, role, slot, body):
    # The attached icon moved 34–41 pixels away from Sun Quan's sprite
    # centre while the controls were still rotated. Falling paper has a
    # different shape and palette. Don't disable him for an unrelated icon.
    panel = s.get("boss") or {}
    if (p.get("character_id") != (8 if role == 9 else 17)
            or p.get("weapon_id_hint") not in ("0x0254", "0x0255")
            or _talisman(s, p, width=42) or panel.get("name") != "左慈"
            or panel.get("slot") != slot-27 or panel.get("hp_pixels") != c[slot]["hp"]
            or c[slot]["hp"] <= 1):
        return False
    for i in range(28, 36):
        if i == slot or not c.get(i, {}).get("hp"):
            continue
        other = m.get(i, {})
        if (not _body(other) or c[i].get("role") == 65
                or (abs(other["world_x"] - body["world_x"]) <= 128
                    and abs(other["world_y"] - body["world_y"]) <= 28)):
            return False
    return True


def _claw_range(dx, dy, speed, mode):
    """Sun Quan, long spear. Positive speed closes the gap during the level flight."""
    gap = abs(dx)
    if mode == 3:
        return abs(speed) <= 2 and 12 <= gap <= 35 and abs(dy) <= 7
    if mode != 2 or not 0 <= dy <= 6:
        return False
    return ((speed == 1 and 34 <= gap <= 52) or (speed == 0 and 23 <= gap <= 65)
            or (speed == -1 and 18 <= gap <= 35))


def _double_arrow(s, c, m, body, dx, dy, enemy):
    """A wooden soldier and the level crane on the next line."""
    wood = [i for i in range(28, 36) if c.get(i, {}).get("role") == 65 and c[i].get("hp")]
    if (len(wood) != 1 or enemy["mode"] != 2 or enemy["vertical_offset"] != -85
            or reactions.face_left(s, s["players"][1]) is not True):
        return False
    other = m.get(wood[0], {})
    if not _body(other) or other["vertical_offset"] != 0:
        return False
    x, gap = other["world_x"] - body["world_x"], other["world_y"] - body["world_y"]
    if other["mode"] == 2:
        return gap == 0 and -91 <= x <= -67 and dy == 34 and -159 <= dx <= -127
    if x != -85:
        return False
    if other["mode"] == 8 and gap == 0 and dy == 34 and -93 <= dx <= -69:
        return True
    return (other["mode"] in (1, 8) and -15 <= gap <= 0
            and -63 <= dx <= -35 and 19 <= dy <= 34)


class ZuoCi:
    def __init__(self):
        self.last = self.cast = None
        self.next_start = self.next_special = 0
        self.sun_line = None

    def decide(self, f, s, c, m, *, summons=None):
        if self.last != f - 1:
            self.cast = None
            self.next_start = self.next_special = 0
        self.last = f
        p = (s.get("players") or {}).get(1) or {}
        me, body = c.get(36, {}), m.get(36, {})
        role = me.get("role")
        slot = next((i for i in range(28, 36)
                     if c.get(i, {}).get("role") == 44 and c[i].get("hp")), None)
        enemy = m.get(slot, {})
        if (s.get("chapter") != 6 or s.get("phase_byte") != 2 or not slot
                or set(s.get("players") or {}) != {1} or s.get("prompt") or s.get("transition")
                or p.get("open_panel") or p.get("form_hint") or not me.get("hp")
                or not p.get("lives_with_current") or s.get("pause_combat")
                or not s.get("sprites") or s.get("position_suspended")
                or role not in LAUNCH or role != me.get("form")
                or (role in (0, 11) and p.get("weapon_id_hint") != "0x023E")
                or (role == 3 and p.get("weapon_id_hint") != "0x0246")
                or (role == 14 and (p.get("character_id") != 12
                                    or p.get("weapon_id_hint") != "0x0246"))
                or (role == 4 and p.get("weapon_id_hint") != "0x024A")
                or (role == 15 and (p.get("character_id") != 13
                                    or p.get("weapon_id_hint") != "0x024A"))
                or (role in (15, 19) and _talisman(s, p))
                or (role in (8, 19) and p.get("weapon_id_hint") != "0x0253")
                or (role in SPEARS and p.get("weapon_id_hint") != SPEARS[role])
                or not _body(body) or not _body(enemy)):
            self.cast = None
            return
        if role in (9, 20):
            if not _sun_clear(s, p, c, m, role, slot, body):
                self.cast = None
                return
            # Compare the crane's own world motion, not the closing speed
            # of both actors. A change of hand or either body invalidates it.
            identity = role, slot, p["weapon_id_hint"], me["hp"], c[slot]["hp"]
            previous = getattr(self, "sun_line", None)
            self.sun_line = f, identity, enemy["world_x"], enemy["vertical_offset"]
            same = previous and previous[:2] == (f - 1, identity)
            if self.cast and not same:
                self.cast = None
                return
        red = role in (5, 16) and p.get("weapon_id_hint") == redblade.RED
        if red or (self.cast and getattr(self, "red", False)):
            if (not red or not redblade.held(s, p, me) or not redblade.crane(s, c, slot)
                    or _talisman(s, p, width=42) or s.get("edge_attacks") or s.get("hit_lanes")
                    or (self.cast and not getattr(self, "red", False))
                    or enemy.get("mode") not in (2, 3)
                    or not -110 <= enemy["vertical_offset"] <= -35):
                self.cast = None
                return
            for i in range(28, 36):
                if i == slot or not c.get(i, {}).get("hp") or c[i].get("role") == 65:
                    continue
                other = m.get(i, {})
                if (not _body(other) or abs(other["world_x"]-body["world_x"]) <= 128
                        and abs(other["world_y"]-body["world_y"]) <= 28):
                    self.cast = None
                    return
        if self.cast:
            start, index, owner, hp, side, move, name = self.cast
            if (slot, role, me["hp"]) == (index, owner, hp):
                key = _key(move, side, f-start, body)
                if key is not None:
                    return key, name + "对空"
            self.cast = None
            return
        # In chapter six the departing crane keeps a one-point body. A late
        # movement sample must not start a new attack on the departing slot.
        if c[slot]["hp"] == 1:
            return
        if (f < self.next_start or not p.get("position_valid")
                or body["mode"] != 2 or body["vertical_offset"]
                or enemy["mode"] not in (2, 3) or not -110 <= enemy["vertical_offset"] <= -35
                or p.get("weapon_id_hint") in ("0x023F", "0x025C")):
            return
        move, name, reach, lane = LAUNCH[role]
        if role == 17 and p.get("weapon_id_hint") not in ("0x024E", "0x024F"):
            return
        dx = enemy["world_x"] - body["world_x"]
        dy = enemy["world_y"] - body["world_y"]
        double = False
        if role in (9, 20):
            if (not same or previous[3] != -85 or enemy["vertical_offset"] != -85
                    or p.get("pose_hint") or p.get("gauge_full") not in range(6)):
                return
            speed = (previous[2] - enemy["world_x"]) * (1 if dx > 0 else -1)
            if role == 9:
                # With either weapon the delayed jump caught slow passes
                # for 18. At 88 and 105 a fast approach took 40 from a
                # lantern. At 112 the same input spent a bar for nothing.
                # At close range the two bodies can wait for each other
                # until time runs out. With a spare life only break a steady
                # zero-meter standoff, never a moving or casting pass.
                claw = (p["weapon_id_hint"] == "0x0254"
                        and _claw_range(dx, dy, speed, enemy["mode"]))
                waiting = False
                if (claw and p.get("lives_with_current") == 2 and p["gauge_full"] == 0
                        and speed == 0 and enemy["mode"] == 2
                        and not s.get("edge_attacks") and not s.get("hit_lanes")):
                    pose = (identity, body["world_x"], body["world_y"], dx, dy)
                    prior = getattr(self, "sun_still", None)
                    since = prior[2] if prior and prior[:2] == (f-1, pose) else f
                    self.sun_still = f, pose, since
                    waiting = f-since >= 16
                if claw and (p.get("lives_with_current") == 1 or waiting):
                    move, name, reach, lane = "28A", "霸王虎爪", 65, 7
                elif enemy["mode"] != 2:
                    return
                elif (speed == 6 and 88 <= abs(dx) <= 105 and p["gauge_full"] >= 2
                      and f >= self.next_special):
                    move, name, reach, lane = "28B", "天灯阵", 105, 12
                elif not (speed == 1 and 124 <= abs(dx) <= 148 and 11 <= abs(dy) <= 15):
                    return
            else:
                # The stationary crane took two hits of 80 from the spear.
                # The three-section staff seals the roar, but the close
                # meter-free claw dealt 19 with either weapon.
                if speed or abs(dx) < 26:
                    return
                if (p["weapon_id_hint"] == "0x0254" and p["gauge_full"]
                        and f >= self.next_special):
                    move, name, reach, lane = "28B", "霸王咆哮", 143, 4
        if role == 11:
            # With 青龙偃月刀 all eight level passes within 140 pixels
            # took 77 damage, even with a barrel. A dive could evade it.
            if enemy["vertical_offset"] != -85:
                return
            if p.get("gauge_full") == 0:
                if not 38 <= abs(dx) <= 60:
                    return
                move, name, reach, lane = "28A", "飞龙在天", 60, 10
            elif p.get("gauge_full") not in range(1, 6) or f < self.next_special:
                return
        if role == 19:
            # With 巫刀, 落石阵 hit up to 3 times for 21 each at 20–46
            # and 362–436 pixels. At 4, 54 and 70 it spent a bar and missed.
            # The later jump attack caught the crane for 5–6 at 55–75.
            panel = s.get("boss") or {}
            if (enemy["vertical_offset"] != -85 or panel.get("name") != "左慈"
                    or panel.get("slot") != slot-27 or panel.get("hp_pixels") != c[slot]["hp"]):
                return
            if 55 <= abs(dx) <= 75 and abs(dy) <= 12:
                move, name = "jump", "原地跳跃攻击"
            elif (enemy["mode"] != 2 or p.get("gauge_full") not in range(1, 6)
                  or f < self.next_special or abs(dx) < 20 or 48 < abs(dx) < 360):
                return
        if role == 8:
            # With 巫刀, distinguish a level approach from a diving pass.
            # The body must keep its identity and cross the screen in the
            # expected direction. The score counter alone is not a hit.
            gap, z = abs(dx), enemy["vertical_offset"]
            bars = p.get("gauge_full")
            previous = getattr(self, "pang_pass", None)
            identity = (slot, c[slot]["hp"], me["hp"], p.get("lives_with_current"),
                        p["weapon_id_hint"], enemy["mode"])
            self.pang_pass = (f, identity, enemy["world_x"], z)
            same = previous and previous[:2] == (f-1, identity)
            away = (enemy["world_x"] - previous[2]) * (1 if dx > 0 else -1) if same else None
            level = (enemy["mode"] == 2 and z == -85 and gap >= 200
                     and bars in range(1, 6) and f >= self.next_special)
            if not level:
                if (not same or enemy["mode"] != 3 or abs(dy) > 6
                        or s.get("edge_attacks") or p.get("pose_hint")
                        or _talisman(s, p) or reactions.face_left(s, p) != (dx < 0)):
                    return
                if (bars in range(2, 6) and f >= self.next_special and 128 <= gap <= 146
                        and -55 <= z <= -48 and z > previous[3] and 10 <= away <= 13):
                    move, name, reach, lane = "28B", "暴风术", 146, 6
                elif bars == 0 and -79 <= z <= -68 and 24 <= gap <= 40 and 8 <= away <= 12:
                    move, name, reach, lane = "236A", "左右劈山", 40, 6
                elif bars == 0 and -80 <= z <= -66 and 124 <= gap <= 138 and away == 0:
                    move, name, reach, lane = "jump", "原地跳跃攻击", 138, 6
                else:
                    return
        if role == 0:
            # 青龙偃月刀 against the level pass. At 43, 54 and 61 pixels
            # 狂龙出海 dealt 68, 68 and 51. At 130 one attempt did no damage.
            if enemy["vertical_offset"] != -85:
                return
            if p.get("gauge_full") in range(1, 6) and f >= self.next_special:
                if not 35 <= abs(dx) <= 72:
                    return
                move, name, reach, lane = "46B", "狂龙出海", 72, 13
            elif p.get("gauge_full") != 0 or abs(dx) < 38:
                return
        if role == 14:
            # Same fire bow as ordinary Huang Zhong, different ranges.
            # At 32–193 the level pass took 22–44. At 244 or 269 the
            # charged shot only dealt 11. Save the meter for the next pass.
            panel = s.get("boss") or {}
            if (panel.get("name") != "左慈" or panel.get("slot") != slot-27
                    or panel.get("hp_pixels") != c[slot]["hp"]):
                return
            ready = p.get("gauge_full") in range(1, 6) and f >= self.next_special
            double = ready and _double_arrow(s, c, m, body, dx, dy, enemy)
            if double:
                # The same cast cleared the wooden soldier and took 55
                # from the crane, dropping to 44 on the nearer approach.
                move, name, reach, lane = "28B", "贯山箭", 159, 34
            elif ready and enemy["vertical_offset"] == -85 and 32 <= abs(dx) <= 193:
                move, name, reach, lane = "28B", "贯山箭", 193, 15
            elif (abs(dx) < 49 or not -85 <= enemy["vertical_offset"] <= -73
                  or (enemy["vertical_offset"] != -85 and abs(dx) > 159)):
                return
        if role == 3:
            # A live bar and its matching sprite exclude the parked mage
            # and the first few frames when a wooden soldier still occupies
            # the graphic slot. Only the level pass gave consistent hits.
            panel = s.get("boss") or {}
            if (enemy["vertical_offset"] != -85 or panel.get("name") != "左慈"
                    or panel.get("slot") != slot-27 or panel.get("hp_pixels") != c[slot]["hp"]):
                return
            # At 39, 52 and 83 the charged arrow dealt 44, 55 and 33.
            # Beyond that, save the bar and use the meter-free upward shot.
            if 39 <= abs(dx) <= 83 and p.get("gauge_full") in range(1, 6) and f >= self.next_special:
                move, name = "28B", "贯山箭"
            elif abs(dx) < 52:
                return
        if role == 4:
            # With 青釭剑, six level-flight casts that spent a bar hit
            # five times each. On a dip even a successful cast could miss.
            if enemy["vertical_offset"] != -85 or abs(dx) < 50:
                return
            if p.get("gauge_full") in range(1, 6) and f >= self.next_special:
                move, name = "82B", "落石阵"
            elif p.get("gauge_full") != 0:
                return
        if role == 15:
            # Jin Ma Chao with 青釭剑 hit three times for 23 on five
            # level passes. At a 25–26 pixel lane gap he still hit twice.
            panel = s.get("boss") or {}
            if (enemy["vertical_offset"] != -85 or panel.get("name") != "左慈"
                    or panel.get("slot") != slot-27 or panel.get("hp_pixels") != c[slot]["hp"]):
                return
            if p.get("gauge_full") in range(1, 6) and f >= self.next_special:
                move, name, reach, lane = "82B", "落石阵", 228, 26
            elif p.get("gauge_full") != 0:
                return
        if red:
            # Use a level pass only with matching body and boss panel.
            if enemy["vertical_offset"] != -85 or not p.get("panel_closed") or p.get("pose_hint"):
                return
            if p.get("gauge_full") == 0:
                if role == 16:
                    move, name, reach, lane = "early", "赤峰剑起跳早击", 142, 8
                elif abs(dx) <= 48:
                    move, name, reach, lane = "A", "赤峰剑普通攻击", 48, 6
                else:
                    move, name, reach, lane = "jump", "赤峰剑原地跳跃攻击", 76, 6
            elif (p.get("gauge_full") not in range(1, 6) or f < self.next_special
                  or abs(dx) < 12):
                return
            elif role == 16:
                if abs(dx) < 120:
                    if summons is not None:
                        return summons.crane(f, s, c, m, slot)
                    return
                move, name, reach, lane = "28B", "赤峰剑天灯阵", 144, 9
            else:
                move, name, reach, lane = "46B", "赤峰剑落雷术", 128, 10
        elif role == 5:
            if p.get("weapon_id_hint") != "0x024D":
                return
            if p.get("gauge_full") == 0:
                if abs(dx) <= 55:
                    move, name, reach, lane = "A", "普通攻击", 55, 6
                else:
                    move, name, reach, lane = "jump", "原地跳跃攻击", 76, 6
            elif p.get("gauge_full") not in range(1, 6) or f < self.next_special:
                return
        if role == 16 and not red:
            if p.get("weapon_id_hint") != "0x024D":
                return
            # Seven matched starts with the ice fan. Down-up A missed in
            # all seven. Attack as the crane dips or catch it at range.
            if p.get("gauge_full") == 0:
                move, name, reach, lane = "early", "起跳早击", 142, 8
            elif (p.get("gauge_full") not in range(1, 6) or f < self.next_special
                  or (enemy["vertical_offset"] <= -85 and abs(dx) < 120)):
                return
        # Lightning can also catch a barrel. Don't leave the barrels behind
        # for a single-target attack.
        # The storm also worked as a struck barrel recoiled. A barrel still
        # in motion or missing its status must keep priority.
        barrel_safe = double or move == "46B" or (role == 11 and move == "28B")
        if not barrel_safe and any(i != slot and c.get(i, {}).get("hp") and c[i].get("role") == 65
                                 and not (role == 8 and m.get(i, {}).get("mode") == 8)
                                 for i in range(28, 36)):
            return
        # On the level flight, 虎炮 hit all five measured setups. With the
        # red-tasselled spear, 日月双华 hit four of five and 猛龙出闸 none.
        if (role in SPEARS and enemy["vertical_offset"] == -85
                and p.get("gauge_full") in range(1, 6) and f >= self.next_special):
            if role == 12:
                move, name, reach, lane = "46B", "虎炮", 90, 13
            elif abs(dx) <= 61:
                move, name, reach, lane = "236B", "日月双华", 61, 14
        face = reactions.face_left(s, p)
        if abs(dx) > reach or abs(dy) > lane or face is None:
            return
        side = LEFT if dx < 0 else RIGHT
        if face != (dx < 0) and (abs(dx) > 5 or role == 5):
            return side, "转向骑鹤的左慈"
        # The flying tiger claw seals 云里翻. Unknown equipment must not
        # silently turn a planned special into a jump in front of the crane.
        if (role == 6 and p.get("weapon_id_hint") in ("0x024E", "0x024F")
                and p.get("gauge_full") in range(1, 6) and f >= self.next_special):
            move, name = "28B", "云里翻"
        if move in ("28B", "82B", "46B", "236B", "41236B"):
            self.next_special = f + 110
        self.red = red
        self.cast = f, slot, role, me["hp"], side, move, name
        self.next_start = f + 14
        return _key(move, side, 0, body), name + "对空"
