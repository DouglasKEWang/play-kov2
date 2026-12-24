"""China 204 chapter-one opening. Use the first clear dash to dislodge 神龙古水."""
if __package__:
    from . import live_items as items
    from .pgm import A, LEFT, RIGHT
else:
    import live_items as items
    from pgm import A, LEFT, RIGHT


def move(actor, x, y):
    position = dict(center_x=actor["world_x"], lane_y=actor["world_y"])
    return items.go(position, x, y, 7, 5)


def charge_keys(side):
    """Two frames per entry. The attack follows the start of the run."""
    return side, 0, side, side, side | A


class FirstBottle:
    """Leave a run-up, line up after the entrance and wait for a visible bottle."""

    def __init__(self):
        self.opened = None
        self.sighted = None
        self.charge = None
        self.done = False
        self.note = None

    def cancel(self):
        self.charge = None
        self.note = None

    def poll(self, f, s, pair, combat, motion, avoid):
        self.note = None
        body = combat.get(28, {})
        if (self.done or s.get("chapter") != 1 or s.get("section_signal") != 2 or s.get("second_boss")
                or (s.get("boss") or {}).get("name") != "夏侯惇"
                or body.get("role") != 29 or (body.get("hp") or 0) <= 0):
            self.cancel()
            return None
        if any(items.quantity(p, items.WATER) for p in s["players"].values()):
            self.done = True
            self.cancel()
            return None
        camera = (s.get("camera") or {}).get("x")
        if (avoid or not (1 in pair and 2 in pair) or camera is None
                or not all(motion.get(i) for i in (28, 36, 37))
                or not items.capacity(pair[2], items.WATER)):
            self.cancel()
            return None
        bottle = next((d for d in s["drops"] if d.get("item_id") == items.WATER
                       and d.get("center_x") is not None and d.get("lane_y") is not None), None)
        if bottle:
            if self.sighted is None:
                self.sighted = f
            if f - self.sighted >= 150:
                self.done = True
                self.cancel()
                return None
            self.charge = None
            self.note = "2P 拾取神龙古水，1P 让位"
            return 0, items.pickup(pair[2], bottle, f // 4)
        boss, one, two = (motion[i] for i in (28, 36, 37))
        mode = boss["mode"]
        if self.opened is None:
            if mode != 1 or any(d.get("item_id") == items.FIRE for d in s["drops"]):
                return None
            self.opened = f
        if f - self.opened >= 480:
            self.done = True
            self.cancel()
            return None
        bx, by = boss["world_x"], boss["world_y"]
        dx, dy = bx - two["world_x"], by - two["world_y"]
        if self.charge:
            start, side = self.charge
            age = f - start
            if mode == 3 or (age < 10 and (mode != 2 or two["mode"] != 2 or abs(dy) > 12
                                          or dx * (1 if side == RIGHT else -1) <= 0)):
                self.cancel()
                return None
            if age < 10:
                self.note = "2P 冲撞夏侯惇取神龙古水"
                return 0, charge_keys(side)[age // 2]
            if age < 44:
                self.note = "等待神龙古水掉落"
                return 0, 0
            self.cancel()
        # The entrance jump and the following throw are not a guard cue.
        # Approach above the landing lane, and only cross back at a safe distance.
        if mode not in (1, 2) and not (mode == 3 and boss["attack_group"] == 6):
            return None
        if mode == 2 and two["mode"] == 2 and 105 <= abs(dx) <= 164 and abs(dy) <= 8:
            seen = any(e["is_boss"] and e["slot"] == 1 for e in s["enemies"])
            if seen and not boss.get("vertical_offset") and not two.get("vertical_offset"):
                side = RIGHT if dx > 0 else LEFT
                self.charge = f, side
                self.note = "2P 冲撞夏侯惇取神龙古水"
                return 0, side
        clear = mode == 1 or (mode == 3 and abs(dx) < 95)
        self.note = "避开夏侯惇入场" if clear else "2P 对线，留出冲撞距离"
        x = bx - 132 if bx - camera >= 165 else bx + 132
        return (move(one, one["world_x"], by - 56),
                move(two, x, by - 43 if clear else by))
