"""React to the visible head of a cart, then verify contact before attacking."""
if __package__:
    from .pgm import A, B, C, D, RIGHT
    from .live_water import charge_keys
    from .live_cart_rim import CartRim
else:
    from pgm import A, B, C, D, RIGHT
    from live_water import charge_keys
    from live_cart_rim import CartRim


def _incoming(s, lane, x, width):
    for cart in s.get("road_carts", ()):
        rect, y = cart.get("xywh") or (), cart.get("world_y")
        if (cart.get("position_valid") and len(rect) == 4 and rect[2] == width
                and type(rect[0]) is int and type(y) is int and abs(y-lane) <= 17):
            yield rect[0]-x, y


class CartCover:
    """Protect the sword/fan and spear pair at the right edge of the road.

    Identify carts by width and lane. Only a new approach can initiate a
    charge. The counter starts on the spear guard image, never on C alone.
    A lost track, missed sample, damage or open wheel cancels the input.
    """

    def __init__(self):
        self.active = {}
        self.next = {}

    def _step(self, f, seat, s, c, m, key):
        prev = self.active.pop(seat, None)
        if key & (B | D):
            return
        p, hero, body = s["players"][seat], m.get(35+seat, {}), c.get(35+seat, {})
        x, y = p.get("center_x"), hero.get("world_y")
        width = 192 if seat == 1 else 288
        hp, mode = body.get("hp"), hero.get("mode")
        if (type(x) is not int or type(y) is not int or not hp or p.get("open_panel")
                or p.get("form_hint") or p.get("pose_hint") or hero.get("vertical_offset") != 0):
            return
        if prev and prev[0] == f-1:
            _, start, lane, last, life, contact = prev
            if hp != life or f-start > 32:
                return
            match = [(dx,v) for dx,v in _incoming(s, lane, x, width) if v == lane]
            if len(match) != 1:
                return
            gap, _ = match[0]
            if gap > last + 10 or gap < last - 40:
                return
        else:
            if mode != 2 or x < 385 or f < self.next.get(seat, 0) or not p.get("panel_closed"):
                return
            hits = [(dx,v) for dx,v in _incoming(s, y, x, width) if 0 <= dx <= 64]
            if len(hits) != 1:
                return
            gap, lane = hits[0]
            start, contact = f, None
            if seat == 1:
                if key & (A | C) or not key & RIGHT or gap < 24:
                    return
            elif key != RIGHT | C:
                return
            self.next[seat] = f + 55
        age = f-start
        if seat == 1:
            # Already advancing. Release once, then re-enter and attack.
            if age <= 4:
                if mode != 2 or abs(y-lane) > 18 or gap < -16:
                    return
                pad = charge_keys(RIGHT)[age]
            # Input is buffered for one frame. A new guard here opens the wheel.
            elif (age == 5 and mode == 2) or (mode == 3 and age < 17):
                pad = 0
            else:
                return
            label = "普通孔明前冲撞短车"
        else:
            if contact is None and mode == 8:
                idx = p.get("sprite_index")
                sprites = s.get("sprites", ())
                if (not 0 < age <= 8 or type(idx) is not int or not 0 <= idx < len(sprites)
                        or len(sprites[idx]) < 7 or sprites[idx][6] != 0x98360):
                    return
                contact = f
            if contact is None:
                if age >= 8 or mode != 2 or abs(y-lane) > 17:
                    return
                pad, label = RIGHT | C, "血赵云迎挡长冲车"
            else:
                if f-contact >= 24 or mode not in (2, 3, 8):
                    return
                pad = A if (f-contact) % 5 < 2 else 0
                label = "血赵云格挡后普攻拆长车"
        self.active[seat] = f, start, lane, gap, hp, contact
        return pad, label

    def poll(self, f, s, combat, motion, keys):
        if (not motion or not combat or (s.get("chapter"), s.get("phase_byte"), s.get("section_signal")) not in ((3, 1, 2), (3, 1, 3))
                or not s.get("road_carts") or set(s.get("players") or {}) != {1, 2}
                or any(s.get(k) for k in ("well", "boss", "second_boss", "prompt", "transition",
                                          "pause_combat", "exit_hint", "position_suspended"))
                or s["players"][2].get("weapon_id_hint") != "0x0243"
                or not 0 < (combat.get(36, {}).get("hp") or 0) <= 40
                or (combat.get(37, {}).get("hp") or 0) <= 8
                or not any(p.get("lives_with_current") == 1 for p in s["players"].values())
                or any(s["players"][n].get("character_id") != who
                       or combat.get(35+n, {}).get("role") != role
                       or combat[35+n].get("form") != role for n, who, role in ((1, 5, 5), (2, 11, 13)))):
            self.active.clear()
            return {}
        if s.get("section_signal") == 2:
            self.active.clear()
            if not hasattr(self, "rim"):
                self.rim = CartRim()
            return self.rim.poll(f, s, combat, motion, keys, _incoming)
        return {i: a for i, k in enumerate(keys, 1)
                if (a := self._step(f, i, s, combat, motion, k)) is not None}
