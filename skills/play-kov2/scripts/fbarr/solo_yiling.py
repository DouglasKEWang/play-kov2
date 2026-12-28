"""魏线徐晃的第一次进场，以及北彝陵的木栅栏和投石车。"""
if __package__:
    from .pgm import RIGHT, UP, DOWN, A, C, D
    from . import live_items, reactions
    from .solo_nanjun import Select
else:
    from pgm import RIGHT, UP, DOWN, A, C, D
    import live_items
    import reactions
    from solo_nanjun import Select


def archer_target(s, c):
    """Pair the visible bar with the real officer, even as his sprite crosses the edge."""
    p = (s.get("players") or {}).get(1) or {}
    a, boss = c.get(36, {}), s.get("boss") or {}
    if ((s.get("chapter_signal"), s.get("phase_byte")) != (5, 0)
            or s.get("section_signal") not in (0, 1) or set(s.get("players") or {}) != {1}
            or p.get("character_id") != 12 or a.get("role") != 14 or a.get("form") != 14
            or not a.get("hp") or not p.get("lives_with_current") or p.get("form_hint")
            or p.get("weapon_id_hint") != "0x0246" or not p.get("position_valid")
            or s.get("prompt") or s.get("transition") or s.get("position_suspended")
            or boss.get("name") != "徐晃" or not boss.get("hp_pixels")):
        return
    matches = [i for i in range(28, 36) if c.get(i, {}).get("role") == 39 == c[i].get("form")
               and c[i].get("hp") == boss["hp_pixels"] and boss.get("slot") in (None, i-27)]
    if len(matches) == 1:
        return matches[0]


class WhiteTiger:
    """Only use 白虎神器 during the long airborne entrance. 虎符 is a different item."""
    CODE = "0x0213"

    def __init__(self):
        self.wheel = self.last = self.used = None
        self.closed = False

    def decide(self, f, s, c, m):
        if self.closed:
            return
        p = (s.get("players") or {}).get(1) or {}
        slot = archer_target(s, c)
        if (slot is None or s.get("section_signal") != 0 or not p.get("item_candidates")
                or self.last is not None and self.last != f-1):
            self.closed = self.last is not None
            return
        quantity = live_items.quantity(p, self.CODE)
        if self.used is not None:
            self.last = f
            if not quantity:
                self.closed = True
                return 0, "白虎神器已扣件"
            if f-self.used < 24:
                return 0, "等待白虎神器扣件"
            self.closed = True
            return
        enemy, body = m.get(slot, {}), m.get(36, {})
        safe = (enemy.get("mode") == 1 and c[slot]["hp"] >= 1000
                and body.get("mode") == 2 and body.get("vertical_offset") == 0)
        owner = (slot, c[36]["hp"], p["lives_with_current"])
        if self.wheel is None:
            if (not safe or (enemy.get("vertical_offset") or 0) > -60 or quantity != 1
                    or not reactions.ready(p) or not p.get("panel_closed") or s.get("pause_combat")):
                return
            self.wheel, self.owner, self.start = Select(), owner, f
        self.last = f
        if safe and self.owner == owner and f-self.start <= 43 and quantity == 1:
            action = self.wheel.choose(f, s, p, self.CODE)
            if action is True:  # Select requires a closed wheel and a matching HUD, slot and quantity.
                self.used = f
                return D, "徐晃进场，用白虎神器限制出手"
            if action is not None:
                return action, "核对物品盘白虎神器"
        self.closed = True
        return (C if p.get("open_panel") == "items" else 0), "停止选择白虎神器"


def walk(f, s, c, m):
    if ((s.get("chapter_signal"), s.get("phase_byte")) != (5, 1)
            or set(s.get("players") or {}) != {1} or s.get("transition")
            or s.get("position_suspended") or s.get("prompt") or s.get("boss")):
        return
    p, a, me = s["players"][1] or {}, c.get(36, {}), m.get(36, {})
    cam = s.get("camera") or {}
    x, y = me.get("world_x"), me.get("world_y")
    if (not a.get("hp") or a.get("role") is None or a.get("form") != a.get("role")
            or p.get("open_panel") or p.get("form_hint")
            or me.get("mode") != 2 or me.get("vertical_offset")
            or not all(type(i) is int for i in (x, y, cam.get("x"), cam.get("y")))):
        return
    # The two rows of stakes and the catapults are scenery, separate from
    # the archers. The throwing arm and base animate over the same spot.
    poles, wagons = [], []
    for sx, sy, width, height, color, flip, shape in s.get("sprites", ()):
        if (width, height, color, shape) == (128, 86, 8, 0x78BF9C):
            bx, by = sx + cam["x"] + 64, sy + cam["y"] + 74
            if 0 < bx-x <= 118:
                poles.append((bx, by))
        if (color == 8 and flip == 1 and width in (144, 160)
                and type(shape) is int and 0x77A268 <= shape <= 0x77DD97
                and 725 <= sx+cam["x"] <= 790 and 80 <= sy+cam["y"]+height <= 150):
            wagons.append(sx+cam["x"]+width//2)
    if wagons and 695 <= x <= 840:
        if y < 99:
            return DOWN, "对准投石车脚线"
        if y > 106:
            return UP, "靠上沿避开投石车"
        if min(wagons) - x > 62:
            return RIGHT, "接近投石车"
        return RIGHT | (A if f % 9 < 4 else 0), "打落上坡投石车"
    lane = min(poles, default=None)
    for i in range(28, 36):
        body = m.get(i, {})
        if not c.get(i, {}).get("hp") or body.get("mode") in (0, 1, 8):
            continue
        ex, ey = body.get("world_x"), body.get("world_y")
        if type(ex) is not int or type(ey) is not int:
            return
        if abs(ex-x) < 105 and abs(ey-y) <= 23 and (not lane or ex < lane[0]):
            return
    if lane:
        dx, dy = lane[0]-x, lane[1]-y
        if dy < -24:
            return UP | RIGHT, "上坡对准木栅栏"
        if dy > 14:
            return DOWN, "回到木栅栏脚线"
        if dx > 70 or reactions.face_left(s, p):
            return RIGHT, "靠近木栅栏"
        return RIGHT | (A if f % 9 < 4 else 0), "先打通木栅栏"
    # The slope narrows at the first fence. At the next rise, the camera
    # can hold well behind the hero until both wagons and their crew fall.
    if 460 <= x < 570 and y >= 122:
        return RIGHT | UP, "沿斜坡向上走"
    if 790 <= x < 930 and y > 87 and not any(
            c.get(i, {}).get("hp") and m.get(i, {}).get("mode") in (2, 3, 6)
            for i in range(28, 36)):
        # On the cliff lip a diagonal can pin both axes. Take the upper
        # lane first, before asking for any horizontal movement.
        if x <= 840 and y > 105:
            return UP, "先向上离开崖边"
        return RIGHT | UP, "贴近山壁过投石车阵"
