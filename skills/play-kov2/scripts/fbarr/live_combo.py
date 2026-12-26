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


def tap_window(name, e):
    """Judge the first strike separately from the later rebound."""
    _, y, _, h = e["xywh"]
    height = e["lane_y"] - y - h
    if name == "曹仁":
        # A high fall can reappear at the top of the screen. The spear will
        # whiff there. His prone falling pose is reachable near the floor.
        if e["shape"] == 0x253D2C:
            return False
        if e["shape"] == 0x2543AA:
            return 4 <= height < 10 and y + h > 0
    return lifted(e) and height <= 68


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
        self.stage = self.note = self.blocked = None
        self.until = self.retry = 0
        self.paid = False

    def cancel(self):
        if self.stage and self.paid:
            # One paid setup at Cao Ren, even after a clean hit. Carry the
            # remaining bars into Changban. A miss ends retries at any boss.
            if self.name == "曹仁" or not self.connected:
                self.blocked = self.name
            if not self.connected:
                self.note = f"{self.name}合击未确认追击命中，停止重复消耗八阵图"
        self.stage = None

    def _afford(self, one, two, hp):
        if not (can_spend(one, self.name) and can_spend(two, self.name) and spear(two)):
            return False
        # Carry two bars across Cao Ren: escort and the lower-right weapon chest.
        return self.name != "曹仁" or (one["gauge_full"] >= 3 and hp >= 132)

    def poll(self, f, s, pair, e, allow_start, combat, motion):
        """Match the visible target to its battle slot before committing either special."""
        boss = s.get("boss") or {}
        name = boss.get("name")
        if not self.stage:
            if (not allow_start or not e or name not in self.candidates or name == self.blocked
                    or f < self.retry or len(pair) != 2 or s["effects"].get("bagua")
                    or motion.get(37, {}).get("mode") != 2
                    or not on_line(pair[1], e, 84) or not on_line(pair[2], e, 140)
                    or not 60 < e["center_x"] < 388):
                return None
            self.slot, self.name = e["slot"], name
            body = combat.get(27 + self.slot, {})
            self.role = body.get("role")
            if (self.role is None or not body.get("hp") or not self._afford(pair[1], pair[2], body["hp"])
                    or (name == "曹仁" and (self.role != 26 or e["shape"] == 0x253D2C
                        or not lifted(e) and motion.get(36, {}).get("mode") != 2))):
                return None
            self.stage, self.start = "八阵图", f
            self.until, self.retry = f + 300, f + 480
            self.connected = self.paid = False
            self.bars = pair[1]["gauge_full"]
            self.last_seen = f
        body = combat.get(27 + self.slot, {})
        hp = body.get("hp")
        if (f >= self.until or name != self.name or body.get("role") != self.role or not hp
                or boss.get("slot") not in (None, self.slot) or (e and e["slot"] != self.slot)):
            return self.cancel()
        if e:
            self.last_seen = f
        if self.stage == "子龙朱雀" and hp < self.launch_hp and not self.connected:
            self.connected = True
            self.note = f"子龙朱雀追击期间，{name}体力 {self.launch_hp} → {hp}"
        if len(pair) != 2:
            # The special hides Zhao Yun's portrait and sprite briefly. Never
            # restart another move, or assist from a guessed position.
            if (self.stage == "子龙朱雀" and 5 <= f - self.launch < 90
                    and all(combat.get(i, {}).get("hp") for i in (36, 37))):
                return 0, 0
            return self.cancel()
        one, two = pair[1], pair[2]
        if self.stage == "八阵图":
            age = f - self.start
            if age == 4 and (not e or not self._afford(one, two, hp)):
                return self.cancel()
            if age < 8:
                return (UP if age < 4 else DOWN | B, 0)
            self.paid |= (one.get("gauge_full") is not None and one["gauge_full"] < self.bars)
            if not s["effects"].get("bagua"):
                if age > 80 or self.paid:
                    return self.cancel()
                return 0, 0
            if not e:
                return (0, 0) if f - self.last_seen <= 64 else self.cancel()
            if not 18 <= e["center_x"] <= 429:
                return self.cancel()
            if not on_line(two, e, 108):
                return 0, go(two, e["center_x"], e["lane_y"], 84, 7)
            if motion.get(37, {}).get("mode") != 2 or not tap_window(name, e):
                return 0, 0
            self.stage, self.tap, self.until = "血赵云点 A 弹飞", f, f + 86
            self.anchor = e["center_x"], e["xywh"][1] + e["xywh"][3]
            self.side, self.tap_hp, self.hit = toward(two, e), hp, None
            # When the bodies overlap, animation changes alone can flip the
            # apparent left/right ordering. Do not turn away mid-strike.
            facing = face_left(s, two)
            if abs(two["center_x"] - e["center_x"]) < 12 and facing is not None:
                self.side = LEFT if facing else RIGHT
            self.dipped, self.aligned_at = False, f
        if self.stage == "血赵云点 A 弹飞":
            age = f - self.tap
            if age < 4:
                return 0, self.side | A
            if not s["effects"].get("bagua"):
                return self.cancel()
            if self.hit is None and hp < self.tap_hp:
                self.hit = f
                self.note = f"血赵云点 A 后，{name}体力 {self.tap_hp} → {hp}"
            if self.hit is None:
                return (0, 0) if age < 26 else self.cancel()
            if not e:
                return (0, 0) if f - self.last_seen <= 16 else self.cancel()
            if not 8 <= e["center_x"] <= 439:
                return self.cancel()
            dx = e["center_x"] - self.anchor[0]
            rise = self.anchor[1] - e["xywh"][1] - e["xywh"][3]
            height = e["lane_y"] - e["xywh"][1] - e["xywh"][3]
            # Wait out the tapping strike. Aim at the low part of the rebound.
            if age < 32 or (abs(dx) < 8 and rise < 8):
                return 0, 0
            if height < 10:
                self.dipped = True
            if not on_line(two, e, 182):
                self.aligned_at = f + 3
                return 0, go(two, e["center_x"], e["lane_y"], 135, 7)
            if age >= 45 and face_left(s, two) != (toward(two, e) == LEFT):
                self.aligned_at = f + 3
                return 0, toward(two, e)
            if (not self.dipped or not 10 <= height <= 28 or age < 45 or f < self.aligned_at
                    or motion.get(37, {}).get("mode") != 2):
                return 0, 0
            if not can_spend(two, name) or not spear(two) or hp < 45:
                return self.cancel()
            self.stage, self.launch, self.until = "子龙朱雀", f, f + 108
            self.launch_hp = hp
        age = f - self.launch
        if age == 4 and (not can_spend(two, name) or not spear(two) or hp < 45):
            return self.cancel()
        if age < 8:
            # A brief sprite dropout may not split ↓ and ↑+B. The same living
            # battle slot and boss bar are still required on every frame.
            return 0, DOWN if age < 4 else UP | B
        if not e or not self.connected:
            return 0, 0
        side = toward(one, e)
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
