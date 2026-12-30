"""When the lower lane has no room left, intercept the long cart before impact."""
if __package__:
    from .pgm import A, C, RIGHT
else:
    from pgm import A, C, RIGHT


class CartRim:
    def __init__(self):
        self.active = None

    def poll(self, f, s, c, m, keys, incoming):
        prev, self.active = self.active, None
        p, h = s["players"][2], m.get(37, {})
        hp = c[37]["hp"]
        x, y = p.get("center_x"), h.get("world_y")
        ahead = m.get(36, {}).get("world_x")
        pos = h.get("world_x")
        if (not p.get("position_valid") or any(type(v) is not int for v in (x, y, pos, ahead))
                or h.get("vertical_offset") != 0 or not p.get("panel_closed")
                or p.get("open_panel") or p.get("pose_hint") or p.get("form_hint")):
            return {}
        cars = [(d, v) for d, v in incoming(s, y, x, 288) if 12 <= d <= 116]
        if len(cars) != 1:
            return {}
        dx, lane = cars[0]
        mode = h.get("mode")
        if prev and prev[0] == f - 1:
            _, start, street, last, life = prev
            if hp != life or street != lane or not last - 35 <= dx <= last + 8:
                return {}
        else:
            # Long cart at the lower boundary. Moving down cannot clear it.
            # Only intervene for the rear spear at rest, not an ongoing attack.
            # Four frames to face the cart and seven more to hit it. A late
            # guard holds the spear through the collision instead of attacking.
            if (mode != 2 or keys[1] or ahead-pos < 120 or not 184 <= y <= 199
                    or not 184 <= lane <= 200
                    or dx < 104 or abs(y-lane) > 12 or p.get("lives_with_current") != 1):
                return {}
            start = f
        age = f-start
        if age >= 8 or (mode != 2 and not (mode == 6 and age >= 5)):
            return {}
        self.active = f, start, lane, dx, hp
        if age < 4:
            return {2: (RIGHT | C, "血赵云贴下沿先迎挡长冲车")}
        return {2: (A, "血赵云抢在碰撞前拆长冲车")}
