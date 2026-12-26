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

    def _vault_failure(self, reason):
        if self.strict_vault:
            return self._stop(reason)
        self.vault_issue = reason.replace("停止推进", "退出武器库")
        return self._act(self.vault_issue, DOWN, DOWN)

    @staticmethod
    def _door(actor):
        dx = 225 - actor["world_x"]
        return DOWN if abs(dx) <= 22 else RIGHT if dx > 0 else LEFT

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
        if actor["world_y"] > (163 if right else 162):
            return UP
        return walk(actor, 337 if right else 179, 160, 5)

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
            return self._act(self.vault_issue, self._door(one), self._door(two))
        if self.vault_at is None:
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
        if self.lock_at is None:
            keys = self._dragon_step(one, True), self._dragon_step(two, False)
            if any(keys):
                note = "夏侯惇令已两次，" if self.refilled else ""
                return self._act(f"{note}{hero}到右龙头", *keys)
            self.lock_at = f
        k = f - self.lock_at
        if k < 17:
            return self._act("武器库两人分别向外转身", RIGHT if k < 3 else 0, LEFT if k < 3 else 0)
        if k < 255:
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
            if self.strict_vault and targets:
                # An unobserved reinforcement can arrive while the two
                # books fall. Let the ordinary combat policy clear the lock.
                return
            if f - self.books < 24:
                return self._act("核对道家密本与孙子兵法")
            if self.strict_vault:
                if f - self.books > 820:
                    return self._vault_failure("双书已入包，但未确认武器库出口")
                return self._act("双书已入包，汇合后向下出武器库", self._door(one), self._door(two))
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
