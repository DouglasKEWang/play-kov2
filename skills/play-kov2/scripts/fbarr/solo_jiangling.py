"""China 204 N, solo Jiangling. The rescue clearing has two different exits."""
if __package__:
    from .pgm import A, LEFT, DOWN, RIGHT, UP
    from .reactions import face_left
    from .live_moves import STYLES
    from .live_items import WATER, quantity
    from .solo_river import _BEAR_WALK
else:
    from pgm import A, LEFT, DOWN, RIGHT, UP
    from reactions import face_left
    from live_moves import STYLES
    from live_items import WATER, quantity
    from solo_river import _BEAR_WALK


def waiting(s):
    """Huang Gai crouches at the upper right before the result dialogue."""
    return any((w, h, pal, flip, shape) == (112, 65, 25, 1, 0x377402)
               for x, y, w, h, pal, flip, shape in s.get("sprites", ()))


def _cliff(s, body, cx, cy):
    """The road narrows uphill. The upper exit opens behind the blade cart."""
    x, y = body.get("world_x"), body.get("world_y")
    if s.get("enemies") or not all(type(v) is int for v in (x, y, cy)):
        return
    tags = {(sx+cx, sy+cy, w, h, pal, flip, shape)
            for sx, sy, w, h, pal, flip, shape in s["sprites"]}
    if ((959, 38, 112, 117, 8, 0, 0x78ED6B) in tags
            or (704, 45, 80, 34, 7, 1, 0x568345) in tags):
        # Going straight to the arrow from below jams against the corner.
        # First clear the outcrop on its right, then move left into the pass.
        target = 780 if y > 94 else 704
        return UP | (LEFT if x > target+9 else RIGHT if x < target-9 else 0), "绕开刀车，从上方出口离开"
    # A wider stride can put the feet on the screen boundary past the
    # first lip. Walking right/down there pins the hero against the cliff.
    at_lip = 802 <= x <= 862 and x-cx > 380
    # In the second clearing the camera may stop a pixel farther right
    # for the same foot position. The cliff graphic still has to match.
    edge = 415 if s.get("section_signal") == 5 else 416
    # 莽张飞 carrying 丈八蛇矛 reaches the lower face of the second
    # outcrop with four pixels left to the normal horizontal limit.
    p = (s.get("players") or {}).get(1) or {}
    if (s.get("section_signal") == 5 and p.get("character_id") == 10
            and p.get("weapon_id_hint") == "0x0241" and y >= 150):
        edge = 412
    # Expert Ma Chao reaches this same face with his foot at screen x=410.
    if (s.get("section_signal") == 5 and p.get("character_id") == 4
            and p.get("weapon_id_hint") == "0x024A" and y >= 150):
        edge = 410
    pinned = 862 < x <= 960 and x-cx >= edge
    if ((at_lip or pinned) and y >= 130
            and (512, 0, 224, 128, 19, 0, 0x715625) in tags):
        return RIGHT | UP, "沿山路向右上绕过崖口"


def _falling_thieves(s, c, m, body):
    """A cluster descending onto the right wall can steal a bottle before the exit."""
    p = (s.get("players") or {}).get(1, {})
    if (s.get("section_signal") != 5 or p.get("character_id") != 16
            or p.get("weapon_id_hint") != "0x0253" or not p.get("position_valid")
            or not quantity(p, WATER) or body["mode"] != 2
            or s.get("pause_combat") or s.get("position_suspended")):
        return False
    x, y = body["world_x"], body["world_y"]
    if x < 550 or not 110 <= y <= 204:
        return False
    thieves = []
    for i in range(28, 36):
        a, b = c.get(i, {}), m.get(i, {})
        if not a.get("hp"):
            continue
        if not all(type(b.get(k)) is int for k in ("world_x", "world_y", "vertical_offset")):
            return False
        tx, ty = b["world_x"], b["world_y"]
        if not 0 <= tx < 1024:
            continue
        if (a.get("role") != 62 or b.get("mode") != 1 or b["vertical_offset"] > -75
                or tx < x-24 or abs(ty-y) > 24):
            return False
        thieves.append(tx)
    return len(thieves) == 4 and max(thieves) >= 900


def _cave(f, s, c, m, role, body):
    """The snakes can occupy slots 33 and 34, outside the visible enemy list."""
    x, y = body.get("world_x"), body.get("world_y")
    if (role not in STYLES or type(x) is not int or type(y) is not int
            or not 0 <= x <= 990 or not 80 <= y <= 250):
        return
    if role == 19 and _falling_thieves(s, c, m, body):
        return LEFT, "离开四名盗贼的落点，保住神龙古水"
    snakes, bears = [], []
    for i in range(28, 36):
        foe, pos = c.get(i, {}), m.get(i, {})
        if not foe.get("hp"):
            continue
        tx, ty = pos.get("world_x"), pos.get("world_y")
        if type(tx) is not int or type(ty) is not int:
            return
        if not 0 <= tx < 1024:
            continue
        if foe.get("role") == 67:
            bears.append((tx, ty, i))
            continue
        if foe.get("role") != 72:
            return
        snakes.append((tx, ty))
    if bears:
        # The last bear can slide past the visible right bank. Its combat
        # slot still gives a valid lane while the sprite is outside the view.
        cx = (s.get("camera") or {}).get("x")
        if len(bears) == 1 and not snakes and type(cx) is int:
            tx, ty, slot = bears[0]
            # Its back is still visible, but a low camera can hide both
            # feet. Move down only until normal targeting takes over.
            cy = s["camera"].get("y")
            timer = s.get("timer_hint")
            p = (s.get("players") or {}).get(1) or {}
            if (s.get("section_signal") == 5 and type(cy) is int and type(timer) is int
                    and 0 < timer <= 15 and body.get("mode") == 2 and p.get("position_valid")
                    and p.get("panel_closed") and c[slot].get("form") == 67
                    and m[slot].get("mode") == 2 and m[slot].get("vertical_offset") == 0
                    and not any(c.get(i, {}).get("hp") for i in range(28, 36) if i != slot)
                    and not any(s.get(k) for k in ("enemies", "edge_attacks", "hit_lanes", "exit_hint",
                                                   "second_boss", "position_suspended", "pause_combat"))
                    and not p.get("pose_hint") and 392 <= x-cx < 448 and abs(x-tx) <= 70
                    and ty > y and 224 <= ty-cy < 250 and 0 <= tx-cx < 448
                    and any(pal == 13 and shape in _BEAR_WALK and sy < 224
                            and abs(sx+w//2-(tx-cx)) <= 16 and abs(sy+h-(ty-cy)) <= 6
                            for sx, sy, w, h, pal, _, shape in (s.get("sprites") or ()))):
                return DOWN, "白熊脚点被下沿遮住，向下找回目标"
            # An arriving bear is also drawn over the lip. Let it walk in.
            # Chase a wounded one only while its own left edge is visible.
            if (s.get("section_signal") == 6 and body.get("mode") == 2
                    and not s.get("enemies") and 0 < c[slot]["hp"] < 140
                    and 0 < cx and -96 <= tx-cx < 0 and x-tx > 100
                    and m[slot].get("mode") == 2):
                sprites = s.get("sprites") or ()
                for cue in s.get("edge_attacks") or ():
                    index = cue.get("sprite_index")
                    if (cue.get("slot") != slot-27 or type(index) is not int
                            or not 0 <= index < len(sprites)):
                        continue
                    sx, sy, width, height, pal, _, shape = sprites[index]
                    if (shape == cue.get("shape") and pal == 12 and sx < 0 < sx+width
                            and sy < 224 and sy+height > 0):
                        return LEFT, "回身靠近左岸露头的白熊"
            if 448 <= tx-cx <= 552 and x-cx >= 385:
                if abs(ty-y) > 9:
                    return DOWN if ty > y else UP, "对准右岸最后一只白熊"
                if x-cx < 408:
                    return RIGHT, "靠近右岸的白熊"
                return RIGHT | (A if f % 9 < 3 else 0), "向右普攻，追击退到屏边的白熊"
        # The left lip blocks a direct step down to the bears. First clear
        # its horizontal edge, then let the combat controller change lanes.
        if (body["mode"] == 2 and x < 150 and y < 160 and cx == 0
                and min(row[1] for row in bears) >= 160):
            return RIGHT, "先向右脱离河岸死角，再对准下方白熊"
        return
    if not snakes:
        if not s.get("enemies") and body["mode"] == 2:
            if (s.get("camera") or {}).get("x") == 0:
                # From the left wall the upper ledge is inaccessible.
                # Step back into the river before turning up the far bank.
                side = LEFT if y <= 123 or x > 224 else RIGHT if x < 200 else 0
                return UP | side, "白熊已清，从河道中间绕向左上出口"
            if x > 723 and y < 145:
                return LEFT | DOWN, "绕过山洞上沿的突出岩壁"
            return LEFT, "沿洞口向左进入河道"
        return
    tx, ty = min(snakes, key=lambda pos: abs(pos[0]-x)+4*abs(pos[1]-y))
    dx, dy = tx-x, ty-y
    if body["mode"] == 3:
        return (A if f % 8 < 3 else 0), "毒蛇仍在，原地接普攻"
    if ty < 129 and y > 110 and x > 837:
        return LEFT | UP, "从木栅左侧绕向上方毒蛇"
    if ty >= 220 and y < 232 and x > 815:
        return LEFT | DOWN, "先绕过木车左轮，再对准下方毒蛇"
    if abs(dy) > 7:
        side = RIGHT if dx > 80 else LEFT if dx < -80 else 0
        return side | (UP if dy < 0 else DOWN), "靠近毒蛇并对线"
    reach = min(82, STYLES[role].reach+7)
    # At 69 pixels 猛黄忠 repeatedly swung over the final low snake.
    # Step closer only after the crowd thins. Closing on six snakes at
    # once cost 18 HP in the same room, and the bears share this clock.
    p = s["players"][1]
    if (len(snakes) <= 2 and role == 14 and p.get("character_id") == 12
            and p.get("weapon_id_hint") == "0x0246" and not p.get("form_hint")):
        reach = 64
    if abs(dx) > reach or face_left(s, s["players"][1]) != (dx < 0):
        return (LEFT if dx < 0 else RIGHT), "转向毒蛇"
    return (A if f % 9 < 3 else 0), "普攻清蛇，保留气量"


def _rocks(s, body, cx):
    """Keep the upper inside bend clear of the descending boulder lanes."""
    x, y = body.get("world_x"), body.get("world_y")
    if (s.get("enemies") or body["mode"] != 2 or not 0 <= cx <= 65
            or type(x) is not int or type(y) is not int or not 175 <= x <= 495):
        return
    # One identical rock stays at the source, world x=228. Waiting for that
    # graphic to disappear would strand the player after the rolling wave.
    rolling = any((w, h, pal, flip) == (112, 79, 19, 0) and sx+cx != 228 and sy >= 0
                  and shape in (0x796D43, 0x796F70, 0x79719D, 0x7973CA)
                  for sx, sy, w, h, pal, flip, shape in s["sprites"])
    if rolling:
        return UP | (LEFT if y <= 134 and x >= 220 else 0), "沿内侧岩壁避开滚石"


class ClearingExit:
    """Bridge the blink of a confirmed lower-left exit, never an active unit."""

    def __init__(self):
        self.previous = self.still = self.seen = self.identity = None

    def cliff_blocked(self, f, s, c, m, cx, cy):
        """Unstick an empty narrow lip only after both feet and camera stop."""
        player, actor, foot = s["players"][1], c[36], m[36]
        x, y = foot.get("world_x"), foot.get("world_y")
        section = s.get("section_signal")
        if (section not in (4, 5) or s.get("enemies") != []
                or s.get("edge_attacks") or s.get("hit_lanes") or s.get("second_boss") or s.get("pause_combat")
                or s.get("position_suspended") or not player.get("position_valid")
                or not player.get("panel_closed")
                or not all(type(v) is int for v in (x, y, cy))
                or not 862 < x <= 960 or y < 130
                or (section == 4 and x - cx not in (414, 415))
                or (section == 5 and (y < 150 or not 400 <= x - cx < 415))
                or not any(tuple(r) == (512-cx, -cy, 224, 128, 19, 0, 0x715625) for r in s["sprites"])):
            return False
        # At the narrower lip, two stationary bodies can remain far
        # behind. Require the fallen soldier high above the cliff or an
        # idle soldier to the left of the map. Never ignore a moving slot.
        distant = []
        for slot in range(28, 36):
            enemy, body = c.get(slot, {}), m.get(slot, {})
            if not enemy.get("hp"):
                continue
            tx = body.get("world_x")
            if type(tx) is not int:
                return False
            if not cx + 896 < tx < 0x8000:
                z = body.get("vertical_offset")
                if ((section == 4 and x - cx != 414) or body.get("attack_group") != 0
                        or type(body.get("world_y")) is not int or type(z) is not int
                        or not (enemy.get("role") == 48 and body.get("mode") == 8
                                and 0 <= tx < cx-144
                                and (z < -96 or section == 5 and z == 0 and tx < 24)
                                or enemy.get("role") == 51 and body.get("mode") == 2
                                and 0xffe0 <= tx < 0x10000 and z == 0)):
                    return False
            distant.append((slot, enemy.get("role"), enemy["hp"], tx, body.get("world_y"),
                            body.get("mode"), body.get("vertical_offset")))
        if section == 4 and x - cx == 414 and not any(
                r[1] in (48, 51) and (r[3] < cx or r[3] >= 0xffe0) for r in distant):
            return False
        # The next ledge can arrest a shorter stride before the normal
        # boundary. Never carry the first ledge's waiting time across rooms.
        same = (section, actor["role"], actor["hp"], player.get("lives_with_current"),
                player.get("weapon_id_hint"), tuple(distant))
        last, since, ident, feet, began = getattr(self, "lip", (None, f, None, None, None))
        position = x, y, cx, cy
        if last != f-1 or ident != same:
            since, began = f, None
        elif began is None:
            if position != feet:
                since = f
            elif f - since >= 90:
                began = f
        elif (f - began >= 32 or not 0 <= x - feet[0] <= 6 or not 0 <= feet[1] - y <= 4
              or not 0 <= cx - feet[2] <= 6 or abs(cy-feet[3]) > 1):
            since, began = f, None
        self.lip = f, since, same, position, began
        return began is not None

    def released(self, f, s, c, m, slot):
        actor, body = c[slot], m[slot]
        x, y = body.get("world_x"), body.get("world_y")
        if (s.get("section_signal") != 4 or s.get("enemies") != [] or waiting(s)
                or actor.get("role") != 59 or actor.get("form") != 59
                or body.get("mode") != 1 or body.get("vertical_offset") != 0
                or body.get("attack_group") != 0 or not 0 <= x < 24
                or type(y) is not int or not 145 <= y <= 247):
            self.previous = None
            return False
        identity = (slot, x, y, actor["hp"], c[36]["role"], c[36]["hp"])
        if self.previous != f-1 or identity != self.identity:
            self.still, self.seen = f, None
        self.previous, self.identity = f, identity
        # Only the full downward arrow is decisive. The first small frames
        # are shared with horizontal pointers. The sign blinks off as we walk.
        if any(0 <= sx < 56 and 120 <= sy < 188
               and (w, h, pal, flip, shape) == (48, 49, 7, 0, 0x56819A)
               for sx, sy, w, h, pal, flip, shape in s["sprites"]):
            self.seen = f
        return f-self.still >= 12 and self.seen is not None and f-self.seen <= 110


def walk(f, s, c, m, clearing=None):
    """If the rescue failed, leave by the lower left and follow the cliff road."""
    camera = s.get("camera") or {}
    cx, cy = camera.get("x"), camera.get("y")
    if (s.get("chapter") != 5 or s.get("phase_byte") not in (3, 5, 6, 8)
            or set(s.get("players") or {}) != {1} or not s.get("sprites")
            or s.get("prompt") or s.get("transition") or s.get("boss")
            or type(cx) is not int):
        return
    actor, body = c.get(36, {}), m.get(36, {})
    if (not actor.get("hp") or actor.get("role") not in STYLES
            or actor.get("role") != actor.get("form") or s["players"][1].get("open_panel")
            or body.get("mode") not in (2, 3) or body.get("vertical_offset") != 0):
        return
    if s["phase_byte"] == 8:
        return _rocks(s, body, cx)
    if s["phase_byte"] == 6:
        return _cave(f, s, c, m, actor["role"], body)
    if body["mode"] != 2:
        return
    if s["phase_byte"] == 3:
        action = _cliff(s, body, cx, cy)
        if not action and clearing and clearing.cliff_blocked(f, s, c, m, cx, cy):
            return RIGHT | UP, "空崖脚点持续受阻，右上绕行"
        return action
    timer = s.get("timer_hint")
    if not 0 <= cx < 8 or type(timer) is not int or not 0 <= timer < 30:
        return
    # An infantryman can vanish from the sprite list for a few frames while
    # still on the field. Turning away there lets him hit the player's back.
    # Conversely, live slots outside the clearing persist after the fight.
    remaining = []
    for i in range(28, 36):
        if not c.get(i, {}).get("hp"):
            continue
        x = m.get(i, {}).get("world_x")
        if type(x) is not int:
            return
        if 0 <= x < 448:
            remaining.append(i)
    if remaining:
        if (clearing and len(remaining) == 1
                and clearing.released(f, s, c, m, remaining[0])):
            return LEFT | DOWN, "左下出口已开，沿箭头绕过屏边残影"
        return
    if not waiting(s):
        return LEFT | DOWN, "黄盖离场且敌兵已清，向左下撤退"
