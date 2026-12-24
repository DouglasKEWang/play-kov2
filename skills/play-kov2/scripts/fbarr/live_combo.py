"""A live, interruptible attempt at 八阵图 → 点 A → 子龙朱雀, never a replay."""
if __package__:
    from .live_items import go
    from .pgm import A, B, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
    from live_items import go
    from pgm import A, B, DOWN, LEFT, RIGHT, UP
    from reactions import face_left


def toward(p, target):
    return LEFT if target["center_x"] < p["center_x"] else RIGHT


def motion_a(i, side):
    return (DOWN, DOWN | side, side | A) if i == 1 else (DOWN, UP | A)


def lifted(e):
    # A visual proxy, never a hitbox. Reject an edge or a missing body.
    x, y, w, h = e["xywh"]
    return 18 <= e["center_x"] <= 429 and y + h > 0 and e["lane_y"] - (y + h) >= 10


def on_line(p, e, reach):
    return (abs(p["center_x"] - e["center_x"]) <= reach
            and abs(p["lane_y"] - e["lane_y"]) <= 12)


def spear(p):
    return p.get("weapon_id_hint") in (None, "0x0242", "0x0243") and not (
        p.get("weapon_id_hint") is None and any(v["id"] in ("0x0243", "0x025C", "0x023F")
                                               for v in p["item_candidates"]))


LAST_BAR_FIGHTS = {"徐晃", "孙权", "曹操"}


def can_spend(player, boss=None):
    """A timed recruitment or a final fight can use the last bar of this seat."""
    reserve = 0 if boss in LAST_BAR_FIGHTS else 1
    bars = player.get("gauge_full")
    return type(bars) is int and reserve < bars <= 5


class Relay:
    # A positive list avoids assuming every boss can be lifted.
    candidates = {"曹仁", "牛金", "徐晃", "孙权", "曹操", "沙摩柯", "黄盖"}

    def __init__(self):
        self.stage = None
        self.until = 0
        self.retry = 0

    def cancel(self):
        self.stage = None

    def poll(self, f, s, pair, e, allow_start):
        """Return a pair of masks, including neutral holds, or None to fight normally."""
        name = (s["boss"] or {}).get("name")
        if self.stage and (f >= self.until or name != self.name or not e or e["slot"] != self.slot):
            self.cancel()
        if len(pair) != 2 or not e:
            self.cancel()
            return None
        one, two = pair[1], pair[2]
        if not self.stage:
            if (not allow_start or name not in self.candidates or f < self.retry
                    or not all(can_spend(p, name) for p in pair.values())
                    or not spear(two) or not on_line(one, e, 84) or not on_line(two, e, 140)
                    or not 60 < e["center_x"] < 388 or s["effects"].get("bagua")):
                return None
            self.stage, self.start, self.slot, self.name = "八阵图", f, e["slot"], name
            self.until, self.retry = f + 360, f + 480
        side = toward(one, e)
        if self.stage == "八阵图":
            age = f - self.start
            if age == 4 and (not all(can_spend(p, name) for p in pair.values()) or not spear(two)):
                self.cancel()
                return None
            if age < 8:
                return (UP if age < 4 else DOWN | B, 0)
            if not s["effects"].get("bagua"):
                if age > 80:
                    self.cancel()
                    return None
                return 0, 0
            if not lifted(e) or not on_line(one, e, 64):
                return go(one, e["center_x"], e["lane_y"], 46, 7), go(two, e["center_x"], e["lane_y"], 110, 7)
            self.stage, self.tap, self.until = "点 A 弹飞", f, f + 55
            self.anchor = e["center_x"], e["xywh"][1] + e["xywh"][3]
            self.side = side
        if self.stage == "点 A 弹飞":
            age = f - self.tap
            if age < 4:
                return self.side | A, 0
            if not 18 <= e["center_x"] <= 429:
                self.cancel()
                return None
            dx = e["center_x"] - self.anchor[0]
            rise = self.anchor[1] - e["xywh"][1] - e["xywh"][3]
            moved = dx * (-1 if self.side == LEFT else 1) >= 8 or rise >= 8
            if not on_line(two, e, 145):
                return 0, go(two, e["center_x"], e["lane_y"], 112, 7)
            if face_left(s, two) != (toward(two, e) == LEFT):
                return 0, toward(two, e)
            if age < 10 or not moved or not lifted(e):
                return 0, 0
            if not can_spend(two, name) or not spear(two):
                self.cancel()
                return None
            self.stage, self.launch, self.until = "子龙朱雀", f, f + 108
        age = f - self.launch
        if age == 4 and (not can_spend(two, name) or not spear(two)):
            self.cancel()
            return None
        if age < 8:
            return 0, DOWN if age < 4 else UP | B
        hits = any(h["value"] >= 2 for h in s.get("hit_labels", ()))
        if not lifted(e) or not hits:
            return 0, 0
        if 88 <= age < 96 and on_line(two, e, 106):
            return 0, motion_a(2, toward(two, e))[(age - 88) // 4]
        if not on_line(one, e, 64):
            return go(one, e["center_x"], e["lane_y"], 48, 7), 0
        # Only assist while the target is up and the hit count is visible.
        weapon = one.get("weapon_id_hint")
        if weapon == "0x0262" and 22 <= age < 34:
            return motion_a(1, side)[(age - 22) // 4], 0
        if weapon in ("0x024D", "0x0261") and 18 <= age < 74 and (age - 18) % 14 < 4:
            return side | A, 0
        return 0, 0
