"""Interruptible live relays: 八阵图 → 点 A → 子龙朱雀 and 猛龙出闸 → 落雷术."""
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


LAST_BAR_FIGHTS = {"徐晃", "孙权", "曹操", "张辽"}


def can_spend(player, boss=None):
    """Only specific boss relays can use the last bar of this seat."""
    reserve = 0 if boss in LAST_BAR_FIGHTS else 1
    bars = player.get("gauge_full")
    return type(bars) is int and reserve < bars <= 5


class Crowd:
    """One defensive thunder cast at a confirmed group. Keep two full bars."""

    def __init__(self):
        self.active = self.frame = self.room = None
        self.retry = 0

    def poll(self, f, s, combat, motion, seat, guarded):
        room = s.get("chapter_signal"), s.get("phase_byte")
        if room != self.room or self.frame != f-1:
            self.active = None
            if room != self.room or self.frame is None or f <= self.frame:
                self.retry = 0
        self.room, self.frame = room, f
        p = s.get("players", {}).get(seat)
        actor = combat.get(35+seat, {})
        body = motion.get(35+seat, {})
        bars = p.get("gauge_full") if p else None
        if (seat in guarded or not p or p.get("character_id") != 5 or not p.get("position_valid")
                or p.get("open_panel") or p.get("form_hint") or p.get("pose_hint")
                or actor.get("role") != 5 or actor.get("form") != 5 or not actor.get("hp")
                or not Relay._tracked(body) or body["vertical_offset"]
                or any(s.get(key) for key in ("prompt", "transition", "boss", "second_boss",
                                               "well", "exit_hint", "pause_combat", "position_suspended"))):
            self.active = None
            return
        near, upright = set(), set()
        for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
            slot = e["slot"]+27
            foe, enemy = motion.get(slot, {}), combat.get(slot, {})
            if (enemy.get("hp") and (enemy.get("role") or 0) >= 50
                    and foe.get("mode") in (1, 2, 3, 6, 8) and Relay._tracked(foe)
                    and abs(foe["world_x"]-body["world_x"]) <= 140
                    and abs(foe["world_y"]-body["world_y"]) <= 55):
                near.add(slot)
                # A pack already launched by the ally is not a fresh threat.
                if not foe["vertical_offset"] and foe["mode"] != 8:
                    upright.add(slot)
        if self.active:
            start, side, hp = self.active
            age = f-start
            if (actor["hp"] != hp or age >= 9 or
                    (age <= 4 and (len(near) < 2 or bars not in (3, 4, 5)))):
                self.active = None
                return
        else:
            facing = face_left(s, p)
            # Reserve the cast for real pressure on the caster, or a nearly
            # exhausted partner within reach of the group.
            danger = actor["hp"] <= 40 or any(
                j != 35 + seat and 0 < combat.get(j, {}).get("hp", 0) <= 24
                and Relay._tracked(motion.get(j, {}))
                and sum(abs(motion[j]["world_x"] - motion[n]["world_x"]) <= 140
                        and abs(motion[j]["world_y"] - motion[n]["world_y"]) <= 55
                        for n in near) >= 2
                for j in range(36, 40))
            if (f < self.retry or not danger or len(near) < 3 or len(upright) < 2
                    or bars not in (3, 4, 5)
                    or facing is None or body["mode"] != 2):
                return
            side = LEFT if facing else RIGHT
            self.targets = tuple(sorted(j-27 for j in near))
            self.active = f, side, actor["hp"]
            # At Changban a pack can split while backing up, before B was ever sent.
            # Retry only from a new threat evaluation. An actual B keeps the full lock.
            recover = (room == (3, 1) and s.get("section_signal") == 3
                       and set(s["players"]) == {1, 2} and actor["hp"] <= 40
                       and all((t or {}).get("lives_with_current") == 1 for t in s["players"].values()))
            self.retry = f + (18 if recover else 600)
            age = 0
        if age < 4:
            return RIGHT if side == LEFT else LEFT
        if age == 4:
            self.retry = start + 600
        return side | B if age < 8 else 0


class Relay:
    # A positive list avoids assuming every boss can be lifted.
    candidates = {"曹仁", "牛金", "徐晃", "孙权", "曹操", "沙摩柯", "黄盖", "张辽"}

    def __init__(self, *, cao="auto"):
        if cao not in ("auto", "phoenix", "dragon", "save"):
            raise ValueError("曹仁合击选择应为 auto、phoenix、dragon 或 save")
        self.cao = cao
        self.stage = self.note = self.blocked = None
        self.until = self.retry = 0
        self.paid = False

    def cancel(self):
        if self.stage and self.paid:
            # One paid setup at Cao Ren, even after a clean hit. Carry the
            # remaining bars into Changban. A miss ends retries at any boss.
            if self.name in ("曹仁", "张郃") or not self.connected:
                self.blocked = self.name
            if not self.connected:
                self.note = ("曹仁猛龙出闸未确认接雷，收手留气" if self.stage in ("猛龙出闸", "落雷术")
                             else f"{self.name}合击未确认追击命中，停止重复消耗八阵图")
        self.stage = None

    def _afford(self, one, two, hp):
        if not (can_spend(one, self.name) and can_spend(two, self.name) and spear(two)):
            return False
        # Carry two bars across Cao Ren: escort and the lower-right weapon chest.
        return self.name != "曹仁" or (one["gauge_full"] >= 3 and hp >= 132)

    def bridge(self, f, s, combat, motion, *, busy=False):
        """Intercept a grounded chain spin. Never chase an airborne arrival."""
        if self.stage and self.name != "张郃":
            return
        boss, body = s.get("boss") or {}, combat.get(28, {})
        pair = s.get("players") or {}
        if (busy or (s.get("chapter"), s.get("phase_byte")) != (3, 1)
                or s.get("prompt") or s.get("transition") or s.get("second_boss")
                or (boss.get("name"), boss.get("slot")) != ("张郃", 1)
                or (body.get("role"), body.get("form")) != (32, 32)
                or any(not combat.get(i, {}).get("hp") for i in (36, 37))
                or any(p.get("open_panel") or p.get("form_hint") for p in pair.values())):
            return self.cancel()
        e = next((t for t in s.get("enemies", ()) if t.get("slot") == 1 and t.get("is_boss")), None)
        if not self.stage:
            if (self.blocked == "张郃" or f < self.retry or s.get("pause_combat")
                    or not e or not 60 < e["center_x"] < 388 or set(pair) != {1, 2}
                    or (s.get("effects") or {}).get("bagua")
                    or (body.get("hp") or 0) < 240 or boss.get("hp_pixels") != body["hp"]
                    or any((combat.get(t.get("slot", 0) + 27, {}).get("hp") or 0) > 1
                           for t in s.get("enemies", ()) if t.get("slot") != 1)):
                return
            target, first, second = (motion.get(k, {}) for k in (28, 36, 37))
            if (not self._tracked(target, first, second)
                    or (target["mode"], first["mode"], second["mode"]) != (6, 2, 2)
                    or any(t["vertical_offset"] for t in (target, first, second))
                    or not 60 <= abs(first["world_x"] - target["world_x"]) <= 162
                    or abs(second["world_x"] - target["world_x"]) > 209
                    or abs(first["world_y"] - target["world_y"]) > 20
                    or abs(second["world_y"] - target["world_y"]) > 32):
                return
            for i, role, hero in ((1, 5, 5), (2, 13, 11)):
                p, a = pair[i], combat[35+i]
                if ((a.get("role"), a.get("form")) != (role, role) or p.get("character_id") != hero
                        or not p.get("position_valid") or not p.get("panel_closed")
                        or not can_spend(p)):
                    return
            if pair[2].get("weapon_id_hint") not in ("0x0242", "0x0243"):
                return
            self.slot, self.role, self.name = 1, 32, "张郃"
            self.connected = self.paid = False
            self.start = self.last_seen = f
            self.until, self.retry = f + 300, f + 480
            self.stage, self.bars = "八阵图", pair[1]["gauge_full"]
        return self.poll(f, s, pair, e, False, combat, motion)

    def _cao(self, s, pair, combat, motion):
        """Pick a branch only for a verified solitary, grounded opponent."""
        if self.cao in ("save", "phoenix"):
            return self.cao
        body = motion.get(27 + self.slot, {})
        one, two = motion.get(36, {}), motion.get(37, {})
        if not self._tracked(one, two, body):
            # Legacy two-seat host may not expose slot 2.
            return "phoenix" if self.cao == "auto" else "save"
        solo = not any(28 <= j < 36 and j != 27 + self.slot and v.get("hp")
                       for j, v in combat.items())
        if not solo:
            return "phoenix" if self.cao == "auto" else "save"
        if any(v["mode"] != 2 or v["vertical_offset"] for v in (one, two, body)):
            return "save"
        dx = body["world_x"] - two["world_x"]
        # Inside the spear's dead zone the same command can cost a bar
        # and connect only once. Use the old high-damage setup up close.
        if abs(dx) <= 35 and self.cao == "auto":
            return "phoenix" if combat[27+self.slot]["hp"] >= 210 else "save"
        if (not 72 <= abs(dx) <= 104 or s.get("hit_labels")
                or any(abs(body["world_y"] - m["world_y"]) > 10 for m in (one, two))
                or face_left(s, pair[2]) != (dx < 0)
                or face_left(s, pair[1]) != (body["world_x"] < one["world_x"])):
            return "save"
        self.side = LEFT if dx < 0 else RIGHT
        return "dragon"

    @staticmethod
    def _tracked(*bodies):
        return all(type(m.get(k)) is int for m in bodies
                   for k in ("world_x", "world_y", "vertical_offset", "mode"))

    def _dragon(self, f, s, pair, e, hp, combat, motion):
        """Confirm the actual charge and a live late hit, not just a timer."""
        target = motion.get(27 + self.slot, {})
        one, two = motion.get(36, {}), motion.get(37, {})
        if (self.last_frame + 1 != f or f - self.last_seen > 10 or not self._tracked(one, two, target)
                or any(combat.get(slot, {}).get("role") != role or combat[slot].get("form") != role
                       or combat[slot].get("hp") != self.team_hp[slot] for slot, role in ((36, 5), (37, 13)))
                or any(28 <= j < 36 and j != 27 + self.slot and v.get("hp")
                       for j, v in combat.items()) or s["effects"].get("bagua")
                or any(v.get("open_panel") or v.get("form_hint") for v in s["players"].values())):
            return self.cancel()
        self.last_frame = f
        if self.stage == "猛龙出闸":
            age = f - self.start
            if age <= 4:
                if (not e or len(pair) != 2 or not self._afford(pair[1], pair[2], hp)
                        or target.get("mode") != 2 or two.get("mode") != 2
                        or abs(target["world_y"] - two["world_y"]) > 10
                        or (target["world_x"] < two["world_x"]) != (self.side == LEFT)):
                    return self.cancel()
                if age < 4:
                    return 0, RIGHT if self.side == LEFT else LEFT
                # Once B is issued, never retry this boss after ambiguity.
                self.blocked = self.name
            if age < 8:
                return 0, self.side | B
            # Blood Zhao Yun's portrait may flicker during the charge.
            bars = s["players"].get(2, {}).get("gauge_full")
            self.paid |= bars is not None and bars < self.bars
            if hp < self.previous_hp and target.get("mode") == 8 and two.get("mode") == 6:
                self.contacts += 1
            if hp > self.previous_hp or (age > 32 and (not self.paid or not self.contacts or two["mode"] != 6)):
                return self.cancel()
            self.previous_hp = hp
            if not (self.paid and self.contacts >= 16 and e and 1 in pair
                    and any(v["value"] == 18 for v in s.get("hit_labels", ()))):
                return 0, 0
            if (hp < 44 or one.get("mode") != 2 or target.get("mode") != 8
                    or not -95 <= target.get("vertical_offset", 0) < 0
                    or abs(target["world_y"] - one["world_y"]) > 12
                    or abs(target["world_x"] - one["world_x"]) > 150):
                return self.cancel()
            self.side = LEFT if target["world_x"] < one["world_x"] else RIGHT
            if face_left(s, pair[1]) != (self.side == LEFT):
                return self.cancel()
            self.stage, self.launch, self.launch_hp = "落雷术", f, hp
            self.bolt_bars, self.bolt_paid = pair[1].get("gauge_full"), False
            self.until = f + 65
        age = f - self.launch
        if age <= 4:
            if (not e or 1 not in pair or not can_spend(pair[1]) or pair[1]["gauge_full"] < 3 or hp < 44
                    or target["mode"] != 8 or one["mode"] != 2 or abs(target["world_y"] - one["world_y"]) > 12
                    or (target["world_x"] < one["world_x"]) != (self.side == LEFT)):
                return self.cancel()
            if age < 4:
                return (RIGHT if self.side == LEFT else LEFT), 0
        if age < 8:
            return self.side | B, 0
        bars = s["players"].get(1, {}).get("gauge_full")
        self.bolt_paid |= bars is not None and bars < self.bolt_bars
        if not self.connected and self.bolt_paid and hp < self.launch_hp:
            self.connected = True
            self.note = f"落雷术接力期间，曹仁体力 {self.launch_hp} → {hp}"
        return 0, 0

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
            # Jiangling on the wagon route. Keep the last bars outside the
            # verified fan + spear pairing, even if a boss label persists.
            if name == "张辽" and (
                    (s.get("chapter"), s.get("phase_byte")) != (5, 5)
                    or e.get("slot") != 1 or boss.get("slot") != 1
                    or combat.get(28, {}).get("role") != 33
                    or (pair[1].get("character_id"), pair[2].get("character_id")) != (5, 11)
                    or pair[1].get("weapon_id_hint") != "0x024C"
                    or pair[2].get("weapon_id_hint") != "0x0243"):
                return None
            self.slot, self.name = e["slot"], name
            body = combat.get(27 + self.slot, {})
            self.role = body.get("role")
            if (self.role is None or not body.get("hp") or not self._afford(pair[1], pair[2], body["hp"])
                    or (name == "曹仁" and (self.role != 26 or e["shape"] == 0x253D2C
                        or not lifted(e) and motion.get(36, {}).get("mode") != 2))):
                return None
            kind = self._cao(s, pair, combat, motion) if name == "曹仁" else "phoenix"
            if kind == "save":
                return None
            self.start, self.last_seen = f, f
            self.until, self.retry = f + 300, f + 480
            self.connected = self.paid = False
            if kind == "dragon":
                self.stage, self.bars = "猛龙出闸", pair[2]["gauge_full"]
                self.last_frame, self.previous_hp, self.contacts = f - 1, body["hp"], 0
                self.team_hp = {i: combat.get(i, {}).get("hp") for i in (36, 37)}
            else:
                self.stage, self.bars = "八阵图", pair[1]["gauge_full"]
        body = combat.get(27 + self.slot, {})
        hp = body.get("hp")
        if (f >= self.until or name != self.name or body.get("role") != self.role or not hp
                or boss.get("slot") not in (None, self.slot) or (e and e["slot"] != self.slot)):
            return self.cancel()
        if e:
            self.last_seen = f
        if self.stage in ("猛龙出闸", "落雷术"):
            return self._dragon(f, s, pair, e, hp, combat, motion)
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
        if (weapon == "0x0262" or self.name == "张郃" and weapon == "0x024C") and 22 <= age < 34:
            return motion_a(1, side)[(age - 22) // 4], 0
        if weapon in ("0x024D", "0x0261") and 18 <= age < 74 and (age - 18) % 14 < 4:
            return side | A, 0
        return 0, 0
