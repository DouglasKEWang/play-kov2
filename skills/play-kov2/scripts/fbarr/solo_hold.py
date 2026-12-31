"""Single-player Wu treasure room. Keep the long spear for the next fight."""
if __package__:
    from . import reactions, live_items as items
    from .live_throw import bag, positioned
    from .live_weapon_policy import spare_room
    from .pgm import LEFT, RIGHT, UP, DOWN, A
else:
    import reactions
    import live_items as items
    from live_throw import bag, positioned
    from live_weapon_policy import spare_room
    from pgm import LEFT, RIGHT, UP, DOWN, A


SPEAR, STAFF = "0x0254", "0x0255"


def _left_lid(s):
    """The leftmost chest can be either size. Never substitute the next chest."""
    camera = s.get("camera") or {}
    cx, cy = camera.get("x"), camera.get("y")
    if type(cx) is not int or type(cy) is not int or not 0 <= cx <= 65:
        return
    for x, y, w, h, pal, flip, sprite in s.get("sprites", ()):
        if pal != 8 or flip or x >= 448 or x+w <= 0:
            continue
        if (w, h, sprite) == (48, 25, 0x779F93):
            center, lane = 214, y+cy+17
        elif (w, h, sprite) == (64, 32, 0x779E43):
            center, lane = 215, y+cy+23
        else:
            continue
        if x+cx+w//2 == center and lane == 195:
            return center, lane


def _drop(s, p):
    return min((item for item in s.get("drops", ())
                if item.get("item_id") == STAFF and item.get("kind") == "weapon"
                and type(item.get("center_x")) is int and 0 <= item["center_x"] < 448
                and type(item.get("lane_y")) is int and 0 < item["lane_y"] <= 250),
               key=lambda item: items.distance(p, item), default=None)


class Hold:
    def __init__(self):
        self.entered = self.found = False
        self.attempts = self.quiet = 0
        self.last = self.pick = self.swing = None

    def leave(self, s, c, m, body, timer):
        """Return up the ramp, even if a lamp or an already departed soldier remains."""
        camera = s.get("camera") or {}
        cx = camera.get("x")
        if (not self.entered or type(cx) is not int or not 860 <= cx <= 1095
                or timer > 10 or s.get("enemies") or s.get("pause_combat")
                or body["mode"] != 2 or body["vertical_offset"] or body["world_x"] < 1150):
            return
        for i in range(28, 36):
            a, b = c.get(i, {}), m.get(i, {})
            if a.get("hp") and (a.get("role") not in (53, 59) or b.get("mode") != 2
                                or type(b.get("world_x")) is not int or 0 <= b["world_x"]-cx < 448):
                return
        return RIGHT | UP, "五箱房返回原舱，走右上斜坡"

    def decide(self, f, s, c, m, *, busy=False, seek_staff=True):
        phase, section = s.get("phase_byte"), s.get("section_signal")
        if s.get("chapter_signal") != 4 or phase not in (5, 18) or section not in (3, 4, 5):
            return
        if self.last != f-1:
            self.quiet, self.swing = 0, None
        self.last = f
        crew = s.get("players") or {}
        p, hero, body = crew.get(1) or {}, c.get(36, {}), m.get(36, {})
        timer = s.get("timer_hint")
        if (set(crew) != {1} or not hero.get("hp") or hero.get("role") is None
                or hero.get("form") != hero.get("role")
                or not p.get("lives_with_current") or p.get("form_hint") or not positioned(body)
                or s.get("prompt") or s.get("transition") or s.get("position_suspended")
                or s.get("boss") or s.get("second_boss") or s.get("edge_attacks")
                or type(timer) is not int or timer <= 0 or p.get("pose_hint") or p.get("open_panel")
                or busy):
            self.quiet, self.swing = 0, None
            return
        if phase == 5:
            return self.leave(s, c, m, body, timer)
        self.entered = True
        if (not seek_staff or timer <= 5 or {8: 9, 17: 20}.get(p.get("character_id")) != hero.get("role")
                or p.get("weapon_id_hint") != SPEAR or not p.get("panel_closed")
                or s.get("pause_combat") or not reactions.ready(p)
                or not all(type(p.get(k)) is int for k in ("center_x", "lane_y"))):
            self.quiet, self.swing = 0, None
            return
        inv = bag(p)
        if not spare_room(inv):
            self.quiet, self.swing = 0, None
            return

        living = [i for i in range(28, 36) if c.get(i, {}).get("hp")]
        free = body["mode"] == 2 and not body["vertical_offset"]
        item = _drop(s, p)
        x, y = body["world_x"], body["world_y"]
        if item is not None:
            self.found = True
            self.swing = None
            if not free or (living and (items.distance(p, item) > 43 or any(
                    not positioned(m.get(i, {})) or abs(m[i]["world_x"]-x) <= 78
                    and abs(m[i]["world_y"]-y) <= 21 for i in living))):
                return
            if self.pick is None:
                self.pick = f
            if f-self.pick <= 100:
                return items.pickup(p, item, (f-self.pick)//4), "拾取盘龙三节棍，保留长槊"
            return
        if living or self.found:
            self.quiet, self.swing = 0, None
            return
        self.quiet += 1
        if self.quiet < 4:
            return
        if self.swing is not None:
            age = f-self.swing
            if age < 25:
                key = DOWN if age < 2 else DOWN | RIGHT if age < 4 else RIGHT | A if age < 8 else 0
                return key, "用长槊下前攻击，核对箱盖和掉落"
            self.swing = None
        if not free or self.attempts >= 3:
            return
        chest = _left_lid(s)
        left = reactions.face_left(s, p)
        if not chest or left is None:
            return
        tx, ty = chest
        gap = ((94, 126, 76) if tx == 215 else (90, 76, 113))[self.attempts]
        aim = tx-gap-(8 if left else 0)
        lateral = LEFT if x > aim+3 else RIGHT if x < aim-3 else 0
        if not left and abs(tx-x-gap) <= 12:
            lateral = 0
        step = lateral | (UP if y > ty+3 else DOWN if y < ty-3 else 0)
        if step or left:
            return step or RIGHT, "持长槊对齐最左木箱"
        self.swing = f
        self.attempts += 1
        return DOWN, "用虎臂勾开左箱" if hero["role"] == 9 else "用虎臂双勾开左箱"
