"""China 204 N ground armory. Both teams share the lock, but have different reach."""
if __package__:
    from . import live_items as items
    from .pgm import A, DOWN, LEFT, RIGHT, UP
else:
    import live_items as items
    from pgm import A, DOWN, LEFT, RIGHT, UP

LORE, BOOK = "0x0228", "0x0225"


def walk(m, x, y, margin=4):
    return items.go(dict(center_x=m["world_x"], lane_y=m["world_y"]), x, y, margin, margin)


def held(p, code):
    """A ground sprite or a partial inventory read is not a receipt."""
    return bool(p and p.get("item_candidates") and p.get("inventory_slot_count") is not None
                and items.capacity(p, code) and items.quantity(p, code))


class Armory:
    strict_vault = False

    def _reset_vault(self):
        self.vault_at = self.refilled = self.lock_at = None
        self.opened = self.vault_box = self.books = self.vault_issue = None
        self.last_box = None
        self.partial_lock = False
        self.dragon_feet = {}
        self.lure_start = self.yield_lane = None
        self.leaving_box = False
        self.contested_at = None

    def _share_lane(self, f, s, combat, motion, guarded, keys, soldiers):
        """Give the ongoing spear string room to finish above the chests."""
        mark = getattr(self, "yield_lane", None)
        one, two = motion.get(36, {}), motion.get(37, {})
        if (1 in guarded or keys[0] & ~(A | UP | DOWN | LEFT | RIGHT)
                or self.tactics.items.active or self.tactics.items.pending
                or one.get("mode") != 2 or one.get("vertical_offset") != 0
                or s["players"][1].get("character_id") != 5
                or s["players"][2].get("character_id") != 11
                or any(not combat.get(i, {}).get("hp") or combat[i].get("role") != role
                       or combat[i].get("form") != role for i, role in ((36, 5), (37, 13)))
                or any(type(p.get(k)) is not int for k in ("world_x", "world_y") for p in (one, two))):
            return False
        x, y = one["world_x"], one["world_y"]
        if (abs(x - two["world_x"]) > 54 or abs(y - two["world_y"]) > 16
                or two.get("mode") not in (3, 6) or y > (182 if mark else 171)):
            return False
        for i in soldiers:
            target = motion.get(i, {})
            if (combat[i].get("role") != 59 or target.get("mode") != 8
                    or type(target.get("world_x")) is not int or type(target.get("world_y")) is not int
                    or abs(target["world_x"] - x) > 78 or abs(target["world_y"] - y) > 20
                    or target["world_y"] > 172):
                continue
            if mark is None and keys[0] & A and two.get("mode") == 3:
                self.yield_lane = mark = f, i
            return mark is not None and mark[1] == i and 0 <= f - mark[0] < 32
        return False

    def _clear_dragon(self, f, s, combat, motion, guarded, keys):
        """Avoid fighting the last shield soldier against the left lock."""
        if (self.strict_vault or self.vault_at is not None or self.vault_issue
                or set(s.get("players") or {}) != {1, 2}
                or any(s.get(k) for k in ("transition", "prompt", "exit_hint", "pause_combat",
                                          "position_suspended"))
                or any(p.get("open_panel") for p in s["players"].values())
                or type(s.get("timer_hint")) is int and s["timer_hint"] <= 10):
            return keys
        soldiers = [i for i in range(28, 36) if combat.get(i, {}).get("hp")]
        if self._share_lane(f, s, combat, motion, guarded, keys, soldiers):
            self.label = "普通孔明让出上排，血赵云继续追击刀盾兵"
            return (DOWN if motion[36]["world_y"] < 172 else 0), keys[1]
        if len(soldiers) != 1 or combat[soldiers[0]].get("role") != 59:
            return keys
        enemy = motion.get(soldiers[0], {})
        x, y = enemy.get("world_x"), enemy.get("world_y")
        if (type(x) is not int or type(y) is not int or not 30 <= x <= 211 or not 150 <= y <= 171
                or any(not combat.get(n, {}).get("hp") for n in (36, 37))):
            return keys
        if self.lure_start is None:
            self.lure_start = f
        if f - self.lure_start >= 180:
            return keys
        # Stay clear of the exit lane. Do not override an active defense.
        pads = list(keys)
        for seat in (1, 2):
            body = motion.get(35+seat, {})
            if (seat in guarded or body.get("mode") != 2 or body.get("vertical_offset") != 0
                    or type(body.get("world_y")) is not int):
                continue
            pads[seat-1] = DOWN if body["world_y"] < 189 else 0
        if tuple(pads) != keys:
            self.label = "引开左龙头旁最后一名刀盾兵"
        return tuple(pads)

    def _vault_failure(self, reason):
        if self.strict_vault:
            return self._stop(reason)
        self.vault_issue = reason.replace("停止推进", "退出武器库")
        return self._act(self.vault_issue, DOWN, DOWN)

    @staticmethod
    def _door(actor, margin=22):
        dx = 225 - actor["world_x"]
        return DOWN if abs(dx) <= margin else RIGHT if dx > 0 else LEFT

    def _stalled_box(self, f, s, targets):
        """Leave a stalled wooden crate, never a lock already being solved."""
        if self.strict_vault or self.vault_at is not None:
            return False
        boxes = s.get("chests") or ()
        if targets:
            self.last_box = None
            return False
        if self.leaving_box:
            return True
        if len(boxes) != 1 or any(type(boxes[0].get(k)) is not int for k in ("world_x", "world_y")):
            self.last_box = None
            return False
        spot = boxes[0]["world_x"], boxes[0]["world_y"]
        if not self.last_box or self.last_box[0] != spot or self.last_box[1] != f - 1:
            self.last_box = spot, f, f
        else:
            self.last_box = spot, f, self.last_box[2]
        clock = s.get("timer_hint")
        self.leaving_box = (type(clock) is int and 0 <= clock <= 9 and f - self.last_box[2] >= 120)
        return self.leaving_box

    def _retry_box(self, f, actor, seat):
        """Step back to put the last crate in reach of both basic attacks."""
        if actor.get("mode") != 2 or actor.get("vertical_offset"):
            return 0
        x, y = self.last_box[0]
        dx, dy = x - actor["world_x"], y - actor["world_y"]
        if abs(dy) > 3:
            return DOWN if dy > 0 else UP
        if dx < 35:
            return LEFT
        if dx > 54:
            return RIGHT
        return RIGHT | (A if (f // 4 + seat) % 2 else 0)

    def _dragon_step(self, actor, right):
        if self.strict_vault:
            # Reversing a sprint can move the feet twelve pixels between
            # decisions. Finish the lane first and accept either edge.
            if actor["world_y"] > 163:
                return UP
            return walk(actor, 359 if right else 147, 160, 6)
        # Finish the vertical movement first. A horizontal dash can otherwise
        # oscillate across the target while the player stays below the heads.
        # Blood Zhao Yun's spear misses the left head at y=163 even
        # when he is facing it. Walk one more step toward the upper wall.
        x, y = actor["world_x"], actor["world_y"]
        target = 337 if right else 179
        previous = self.dragon_feet.pop(right, None)
        if y > (163 if right else 162):
            # The raised corner can prevent vertical movement even though
            # this actor is standing. Walk off it before retrying the lane.
            frame = self.last_frame
            if (actor.get("mode") == 2 and not actor.get("vertical_offset")
                    and type(frame) is int and abs(target - x) > 15):
                since = previous[3] if previous and previous[:3] == (frame-1, x, y) else frame
                self.dragon_feet[right] = (frame, x, y, since)
                if frame - since >= 2:
                    return RIGHT if x < target else LEFT
            return UP
        return walk(actor, target, 160, 5)

    def _act(self, note, one=0, two=0):
        self._release()
        self.label = self.route_note = note
        return one, two

    def _knock(self, age, label, order):
        index, beat = divmod(age, 36)
        seat = order[index] if index < len(order) and beat < 4 else None
        return self._act(label, A if seat == 1 else 0, A if seat == 2 else 0)

    def _vault(self, f, s, one, two, targets):
        """The ground armory reverses the seats and has a different lock."""
        team = s["players"]
        if self.vault_issue:
            if targets:
                return None
            return self._act(self.vault_issue, self._door(one), self._door(two))
        if self._stalled_box(f, s, targets):
            def leave(actor):
                if actor.get("mode") == 2 and not actor.get("vertical_offset"):
                    return self._door(actor, 10)
                return 0
            return self._act("最后一只木箱久攻未开，时间不足，向中间靠拢后下行", leave(one), leave(two))
        if self.vault_at is None:
            # Allow the current swing and its drop to resolve before repositioning.
            if not self.strict_vault and not targets and self.last_box and f - self.last_box[2] >= 75:
                return self._act("退开对准最后一只木箱，错开普通攻击",
                                 self._retry_box(f, one, 1), self._retry_box(f, two, 2))
            if targets or s.get("chests") or (self.strict_vault and self.armory_at is None):
                return None
            # A practice branch may start just after the two boxes break.
            # Use the actual writ or the recharged seal and two closed heads.
            if not any(d.get("kind") == "seal_refill" for d in s["drops"]):
                if (self.strict_vault or not held(team[1], items.XIAHOU_SEAL)
                        or items.quantity(team[1], items.XIAHOU_SEAL) != 2):
                    return None
                closed = {shape for x, y, w, h, pal, flip, shape in s["sprites"] if pal == 19}
                if not {0x7A3AED, 0x7A5721}.issubset(closed):
                    return None
            self.vault_at = f
        age = f - self.vault_at
        if age > 1000 and self.books is None:
            return self._vault_failure("武器库机关或双书未完成，停止推进")
        hero, partner = self.names
        charges = items.quantity(team[1], items.XIAHOU_SEAL)
        if self.refilled is None and (self.strict_vault or charges):
            if charges != 2:
                if age >= 125:
                    return self._vault_failure("未确认军令状把夏侯惇令从一次补至两次")
                key = walk(one, 398, 193) or (A if age % 8 < 4 else 0)
                return self._act(f"{hero}捡军令状，{partner}先到左龙头", key, self._dragon_step(two, False))
            self.refilled = f
        # A guard below the lower edge can disappear from the target list
        # just as the writ drops. Clear the room before committing to the
        # two heads. A blow partway through the sequence steals a knock.
        if not self.strict_vault and self.opened is None:
            live = any(e.get("role") in (59, 61) and e.get("hp")
                       for e in getattr(self, "enemy_hp", {}).values())
            since = getattr(self, "contested_at", None)
            if live:
                if since is None:
                    self.contested_at = f
                self.lock_at = None
                if targets:
                    return None
                return self._act("武器库仍有残兵，回中场再解龙头",
                                 walk(one, 283, 200, 9), walk(two, 227, 188, 9))
            if since is not None:
                self.vault_at += min(f - since, 600)
                self.contested_at = None
        if self.lock_at is None:
            keys = self._dragon_step(one, True), self._dragon_step(two, False)
            if any(keys):
                note = "夏侯惇令已两次，" if self.refilled else ""
                return self._act(f"{note}{hero}到右龙头", *keys)
            self.lock_at = f
        k = f - self.lock_at
        if k < 17:
            if not self.strict_vault:
                # A stray hit in combat can have opened just one mouth.
                self.partial_lock |= any(pal == 19 and shape in (0x7A4171, 0x7A5DA5)
                                         for x, y, w, h, pal, flip, shape in s["sprites"])
            return self._act("武器库两人分别向外转身", RIGHT if k < 3 else 0, LEFT if k < 3 else 0)
        if k < 255:
            if self.partial_lock:
                heads = {row[6] for row in s["sprites"] if row[4] == 19}
                if 0x7A5721 in heads or 0x7A3AED in heads:
                    seat = 1 if 0x7A5721 in heads else 2
                    return self._knock(k - 17, "武器库只敲仍闭着的龙嘴", (seat,) * 7)
                return self._act("等两侧龙嘴开口")
            return self._knock(k - 17, "武器库右二左三", (1, 1, 2, 2, 2))
        if self.opened is None:
            mouths = {shape for x, y, w, h, pal, flip, shape in s["sprites"] if pal == 19}
            if not {0x7A4171, 0x7A5DA5}.issubset(mouths):
                if k > 295:
                    return self._vault_failure("武器库两侧龙嘴未开")
                return self._act("检查武器库龙嘴")
            self.opened = f
        stage = f - self.opened
        if stage < 274:
            return self._knock(stage, "武器库右一左二右三", (1, 2, 2, 1, 1, 1))
        if self.vault_box is None:
            if not any((w, h, pal, shape) == (64, 32, 8, 0x779E43)
                       for x, y, w, h, pal, flip, shape in s["sprites"]):
                if stage > 320:
                    return self._vault_failure("未确认武器库中央大箱")
                return self._act("观察武器库中央大箱")
            self.vault_box = f
        lore, book = held(team[1], LORE), held(team[2], BOOK)
        if lore and book:
            if self.books is None:
                self.books = f
            if targets:
                # An unobserved reinforcement can arrive while the two
                # books fall. Let the ordinary combat policy clear the lock.
                return
            if f - self.books < 24:
                return self._act("核对道家密本与孙子兵法")
            if self.strict_vault:
                if f - self.books > 820:
                    return self._vault_failure("双书已入包，但未确认武器库出口")
                return self._act("双书已入包，汇合后向下出武器库", self._door(one), self._door(two))
            if f - self.books >= 100:
                return self._act("双书已入包，回到出口", self._door(one, 10), self._door(two, 10))
            return self._act("双书已入包，向下出武器库", DOWN, DOWN)
        self.books = None
        hit = A if (f - self.vault_box) % 10 < 4 else 0
        # Blood Zhao Yun's spear passes over the box from the pickup spot.
        # Approach its left side and wait for the blue book before moving in.
        blue = next((d for d in s["drops"] if d.get("item_id") == BOOK), None)
        if book:
            second = 0
        elif (self.strict_vault and blue and s.get("camera")
              and blue.get("center_x") is not None and blue.get("lane_y") is not None):
            # The same book can land a lane above the striking position.
            camera = s["camera"]
            second = walk(two, camera["x"] + blue["center_x"], camera["y"] + blue["lane_y"]) or hit
        elif not self.strict_vault and not blue:
            second = walk(two, 196, 194) or hit
        else:
            second = walk(two, 245, 210) or hit
        return self._act(f"{hero}取道家密本，{partner}打大箱取孙子兵法",
                         0 if lore else walk(one, 259, 180) or hit, second)
