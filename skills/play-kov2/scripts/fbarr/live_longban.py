"""China 204 N. React to the Changban refugees, ambush and spear-room chests."""
if __package__:
    from . import live_items as items, live_pack
    from .live_armory import held, walk
    from .live_combo import can_spend
    from .pgm import A, B, D, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left, ready
else:
    import live_items as items
    import live_pack
    from live_armory import held, walk
    from live_combo import can_spend
    from pgm import A, B, D, DOWN, LEFT, RIGHT, UP
    from reactions import face_left, ready

SPEAR = live_pack.SPEAR
GOLD = "0x022A"
ELDER = {0x555BD7, 0x555C9B, 0x555D2C, 0x555DF0, 0x555EE9, 0x555FA9, 0x556065}
MILITIA = "0x0218"
GO_LEFT = {(35, 139, 64, 27, 7, 0, 0x56800A), (25, 135, 80, 28, 7, 1, 0x5682B5)}


def elder_position(s):
    return next(((x+w//2, y+h) for x, y, w, h, pal, flip, shape in s.get("sprites", ())
                 if (pal, flip) == (6, 1) and shape in ELDER), None)


class Edge:
    """Give each seat room to react while the camera is locked for a wave."""

    def __init__(self):
        self.active = {}
        self.waiting = {}
        self.recovered = {}

    def poll(self, f, s, p, seat):
        if (s.get("chapter"), s.get("phase_byte")) != (3, 0) or s.get("boss"):
            return None
        cx = (s.get("camera") or {}).get("x")
        if cx is None or s.get("exit_hint") or not ready(p):
            return None
        x = p["center_x"]
        old = self.active.get(seat)
        if old and f == old[0]+1 and old[1] == cx and f-old[2] < 100:
            if x > (217 if seat == 1 else 260) and old[3] is None:
                self.active[seat] = f, cx, old[2], None
                return LEFT, "镜头停住，从右边退回中场"
            arrived = old[3] or f
            if f - arrived < 18:
                self.active[seat] = f, cx, old[2], arrived
                self.recovered.setdefault(seat, f)
                return 0, "中场观察来敌"
        self.active.pop(seat, None)
        if x < 375:
            self.waiting.pop(seat, None)
            return None
        prev = self.waiting.get(seat)
        if not prev or f != prev[0]+1 or prev[1] != cx:
            self.waiting[seat] = f, cx, f
            return None
        if f - prev[2] < 12:
            self.waiting[seat] = f, cx, prev[2]
            return None
        self.waiting.pop(seat)
        self.active[seat] = f, cx, f, None
        return LEFT, "镜头停住，从右边退回中场"


class Changban:
    """Only the current 1P 普通孔明 and 2P 血赵云 pair can start this weapon route."""

    def __init__(self):
        self.plan = self.elder = self.attack = self.entry = self.inside = None
        self.walker = self.departed = self.thanked = self.gift = self.collected = None
        self.turn = set()
        self.gift_counts = {}
        self.cavalry = self.return_from_well = None
        self.rescue = self.adou_score = self.adou_saved = None
        self.cast = self.pearl = self.ground = self.received = self.upgrade = None
        self.leave = self.outside = self.issue = None
        self.edge = Edge()

    def report(self):
        return dict(planned_at=self.plan, elder_seen_at=self.elder, elder_left_at=self.departed,
                    elder_thanks_at=self.thanked, militia_dropped_at=self.gift, militia_received=self.collected,
                    adou_score_at=self.adou_saved,
                    door_attempt_at=self.entry,
                    chest_seen_at=self.inside, spear_seen_at=self.ground, in_bag_at=self.received,
                    equipped_at=self.upgrade.swapped if self.upgrade else None,
                    starter_removed_at=self.upgrade.discarded if self.upgrade else None,
                    outside_at=self.outside, centered_at=self.edge.recovered.copy(), issue=self.issue)

    def observe(self, f, s):
        if s.get("chapter") != 3:
            return
        if self.plan is None:
            self.plan = f
        if s.get("phase_byte") == 0 and s.get("section_signal") == 0:
            pos = elder_position(s)
            if pos:
                self.walker = f, *pos
                if pos[0] < 0 and self.departed is None:
                    self.departed = f
        if self.elder is not None and s.get("phase_byte") == 0 and self.thanked is None:
            if s.get("prompt") == "dialogue" and any(
                    (w, h, pal, shape) == (80, 64, 30, 0x68A6E7)
                    for x, y, w, h, pal, flip, shape in s.get("sprites", ())):
                self.thanked = f
                self.gift_counts = {i: items.quantity(p, MILITIA) for i, p in s["players"].items()
                                    if p.get("inventory_slot_count") is not None}
        if self.thanked is not None and self.collected is None and f - self.thanked < 720:
            if self.gift is None and any(d.get("item_id") == MILITIA for d in s.get("drops", ())):
                self.gift = f
            if self.gift is not None:
                for seat, n in self.gift_counts.items():
                    p = s["players"].get(seat)
                    if p and items.quantity(p, MILITIA) > n:
                        self.collected = dict(seat=seat, frame=f)
                        break
        if self.inside is not None and s.get("phase_byte") == 0 and not s.get("transition"):
            self.outside = self.outside or f

    def crosses_escort(self, f, p, key, reach):
        # The elder is neutral scenery and never appears in the target list.
        # Guard the final A of an already queued move, including short sprite gaps.
        if not self.walker or not p or not key & A or f - self.walker[0] > 10:
            return False
        _, x, y = self.walker
        dx = x - p["center_x"]
        return (0 <= x < 448 and abs(dx) <= reach and abs(p["lane_y"] - y) <= 40
                and (not key & (LEFT | RIGHT) or bool(key & LEFT) == (dx < 0)))

    def reserve(self, p, obj):
        return (self.plan is not None and self.received is None and self.inside is None
                and p.get("inventory_slot_count") == 7 and obj.get("kind") in ("inventory", "weapon")
                and obj.get("item_id") != SPEAR and not items.quantity(p, obj.get("item_id")))

    def poll(self, f, s, combat, motion, pair):
        phase = s.get("phase_byte")
        cam = s.get("camera") or {}
        if (self.plan is None or self.outside is not None or s.get("chapter") != 3
                or phase not in (0, 6) or s.get("boss") or cam.get("x") is None):
            return
        one, two = motion.get(36) or {}, motion.get(37) or {}
        if any(m.get(k) is None for m in (one, two) for k in ("world_x", "world_y")):
            return
        if phase == 6:
            return self._room(f, s, combat, one, two)
        if s.get("section_signal") == 0:
            return self._escort(f, s, combat, pair, one, two)
        if s.get("section_signal") != 1 or self.elder is None:
            return
        if self.entry is None and self.cavalry is None:
            self.cavalry = f
        if (self.entry is None and cam["x"] < 725 and f - self.cavalry < 435
                and any(v.get("hp") for i, v in combat.items() if 28 <= i <= 32)):
            # At the second wave the horses enter from both sides before they
            # appear in the target list. Regroup below the charge, then cover
            # the approach until the camera unlocks or the wave disperses.
            def cover(m, x):
                px = m["world_x"] - cam["x"]
                if m["world_y"] < 218:
                    return DOWN | (LEFT if px > x else 0)
                if px > 315:
                    return LEFT
                return (RIGHT if f % 30 < 4 else 0) | (A if f % 8 < 4 else 0)
            return "骑兵来袭，退到中下方迎击", cover(one, 230), cover(two, 285)
        if self.entry is None and cam["x"] >= 1024 and len(pair) == 2:
            if not items.capacity(pair[2], SPEAR):
                self.issue = "血赵云没有可确认的空格，保留原有物品"
                return
            self.issue = None
            self.entry = f
        if self.entry is None:
            return
        if f - self.entry >= 640:
            self.issue = "未能进入草垛密室，停止重复按上"
            return

        def door(m):
            dx = 1180 - m["world_x"]
            # A running hero can straddle the entrance at 1176 and 1184.
            # Both positions accept UP. Reversing again would loop forever.
            return UP if abs(dx) <= 4 else RIGHT if dx > 0 else LEFT
        return "骑兵出现后回草垛，两席分别对准入口", door(one), door(two)

    def _escort(self, f, s, combat, pair, one, two):
        sighting = elder_position(s)
        pos = sighting[0] if sighting else None
        if pos is not None and self.elder is None:
            self.elder = f
        if self.elder is None or f - self.elder >= 460:
            return
        soldiers = sum(v.get("role") == 58 and bool(v.get("hp"))
                       for i, v in combat.items() if 28 <= i <= 32)
        if self.attack is None and soldiers >= 3 and pos is not None and pos <= 245:
            if not any(can_spend(p) for p in pair.values()):
                # No safe cast is available. Resume ordinary combat immediately.
                return
            self.attack = f
        if self.attack is not None:
            age = f - self.attack
            if age >= 100 or not soldiers:
                return

            def strike(seat, beat):
                if not 0 <= beat < 12 or seat not in pair or not can_spend(pair[seat]):
                    return 0
                # Back, forward+B is facing-relative. Turn toward the pursuers
                # first, otherwise the same inputs can roll toward the elder.
                if beat == 0 and face_left(s, pair[seat]):
                    self.turn.add(seat)
                if seat in self.turn:
                    beat -= 4
                if beat < 0:
                    return RIGHT
                return LEFT if beat < 4 else RIGHT | B if beat < 8 else 0
            return "拦截追兵，保留两席最后一格气", strike(1, age-44), strike(2, age)
        if pos is not None:
            cx = s["camera"]["x"]
            return "保护老人向左撤离", walk(one, cx+327, 226, 8), walk(two, cx+355, 206, 7)

    def _rescue(self, f, s, well, left, pair, motion):
        # With a left arrow and stragglers, a jump can land back outside.
        # A is enough in this situation. Do not spend a bar or drop an item.
        kid = well.get("adou") or {}
        if (s["section_signal"] != 4 or s.get("enemies") or 1 not in pair
                or not kid.get("position_valid") or not (well.get("rim") or {}).get("position_valid")):
            return
        hero = motion.get(36, {})
        value = pair[1].get("score")
        if (hero.get("world_x") is None or hero.get("world_y") is None
                or hero.get("mode") != 2 or hero.get("vertical_offset") or value is None):
            return
        if self.rescue is None:
            if not left or abs(hero["world_x"] - kid["world_x"]) > 100:
                return
            self.rescue, self.adou_score = f, value
        if f - self.rescue >= 128:
            return
        if well.get("adou_notice") and value == self.adou_score + 600000:
            self.adou_saved = self.return_from_well = f
            return "普通孔明救起阿斗，确认增加 600000 分", LEFT, LEFT if 2 in pair else 0
        key = walk(hero, kid["world_x"], kid["world_y"], 7)
        return "普通孔明靠近阿斗，确认拾取分数", key or (A if (f-self.rescue) % 12 < 4 else 0), 0

    def regroup(self, f, s, combat, pair, motion, targets):
        # The remaining pursuers can be a screen away, outside the target list.
        if (s.get("chapter") != 3 or s.get("phase_byte") != 1 or s.get("boss")
                or s.get("section_signal") not in (3, 4) or s.get("second_boss")
                or s.get("prompt") or s.get("transition") or s.get("chests") or s.get("drops")):
            self.return_from_well = None
            return
        if targets:
            self.return_from_well = None
            return
        well = s.get("well") or {}
        if (well.get("entry_arrow")
                or not any(v.get("role") in (56, 58, 59, 60) and (v.get("hp") or 0) > 0
                           for i, v in combat.items() if 28 <= i <= 34)):
            self.return_from_well = None
            return
        left = any(tuple(sprite) in GO_LEFT for sprite in s.get("sprites", ()))
        if well.get("adou"):
            self.return_from_well = None
            # The pickup graphic can stay over the ground for a few more
            # frames. Wait for it to clear before both seats turn back.
            if self.adou_saved is None:
                return self._rescue(f, s, well, left, pair, motion)
            return
        feet = {i: motion.get(35+i, {}) for i in pair}
        ready_feet = {i: p.get("world_x") for i, p in feet.items()
                      if p.get("mode") == 2 and p.get("world_x") is not None}
        if self.return_from_well is None:
            rim = well.get("rim") or {}
            near = rim.get("position_valid") and any(
                65 <= rim["world_x"] - x <= 97 for x in ready_feet.values())
            if not ready_feet or not (near or left):
                return
            self.return_from_well = f
        if not ready_feet or f - self.return_from_well >= 245:
            return
        return ("井口仍有追兵，回头检查左侧",
                LEFT if 1 in ready_feet else 0, LEFT if 2 in ready_feet else 0)

    def switching(self):
        return self.upgrade is not None and self.leave is None and self.outside is None

    def change(self, f, s, safe):
        if not safe:
            self.issue = "换装条件中断，保留现有物品"
            self.leave = f
            return self.issue, 0, 0
        key = self.upgrade.poll(f, s)
        if self.upgrade.failure:
            self.issue = self.upgrade.failure
            self.leave = f
            return self.issue, 0, 0
        if self.upgrade.done:
            self.leave = f
            return self._run(f)
        return self.upgrade.note, 0, key

    def _room(self, f, s, combat, one, two):
        p = s["players"]
        chest = next((b for b in s.get("chests", ()) if b.get("style") == "wood"
                      and b.get("world_y") == 220 and b.get("world_x") in (704, 720)), None)
        if self.inside is None:
            if (self.entry is None or chest is None or s["camera"]["x"] < 256
                    or any(i not in p for i in (1, 2))):
                return
            self.inside = f
            self.issue = None
        if self.leave is not None:
            # A guard can keep the exit locked. After a failed dash, fight
            # until he is gone and then take the left exit even after respawn.
            if f - self.leave > 400:
                if any(e.get("slot") and combat.get(27+e["slot"], {}).get("hp")
                       for e in s.get("enemies", ())):
                    return
                return "枪房未见活兵，两席继续向左撤出", LEFT, LEFT
            return self._run(f)
        age = f - self.inside
        if age >= 950 or any(i not in p for i in (1, 2)):
            return self._abort(f, "未确认取枪或两席状态，提前撤出")
        if self.received is None and held(p[2], SPEAR):
            self.received = f
            self.upgrade = live_pack.Upgrade(f, 2, p[2])
        if self.upgrade:
            return self.change(f, s, True)
        loot = next((d for d in s["drops"] if d.get("item_id") == SPEAR
                     and d.get("center_x") is not None and d.get("lane_y") is not None), None)
        if loot:
            self.ground = self.ground or f
            if not items.capacity(p[2], SPEAR):
                return self._abort(f, "背包无法确认空格，不丢弃其他物件")
            key = items.pickup(p[2], loot, age//4) if ready(p[2]) else 0
            return "已见红缨梨花枪，血赵云对准拾取", 0, key
        if self.ground is not None or chest is None:
            return "等右下木箱掉落或背包确认", 0, 0

        # Walk until the actual feet are in range. Early inputs during the
        # automatic entrance are swallowed. Recheck both resources separately.
        guards = any(v.get("role") == 56 and v.get("hp") for i, v in combat.items() if 28 <= i <= 30)
        k1 = 0
        if self.cast is None and one["world_x"] < 383:
            k1 = RIGHT | DOWN
        elif guards and self.cast is None and can_spend(p[1]) and ready(p[1]):
            self.cast = f
        if self.cast is not None:
            beat = f - self.cast
            if beat < 4:
                k1 = LEFT
            elif beat < 8 and can_spend(p[1]):
                k1 = RIGHT | B
        elif guards and not k1:
            k1 = RIGHT | (A if age % 8 < 4 else 0)
        if (self.pearl is None and guards and two["world_x"] >= 409
                and items.item_ready(s, 2, GOLD, items.quantity(p[2], GOLD))):
            self.pearl = f
        if (self.pearl is not None and f - self.pearl < 4
                and items.item_ready(s, 2, GOLD, items.quantity(p[2], GOLD))):
            return "血赵云用金珠保护右下木箱", k1, D
        if two["world_x"] < 409:
            return "普通孔明拦截拆箱兵，血赵云去右下木箱", k1, RIGHT | DOWN
        if two["world_x"] < chest["world_x"] - 64:
            k2 = RIGHT | (DOWN if two["world_y"] < 216 else UP if two["world_y"] > 228 else 0)
        else:
            k2 = walk(two, chest["world_x"] - 52, 222, 6) | (A if age % 8 < 4 else 0)
        return "血赵云对准右下木箱开箱", k1, k2

    def _abort(self, f, reason):
        self.issue = reason
        self.leave = f
        return self._run(f)

    def _run(self, f):
        age = f - self.leave
        if age > 400:
            return
        key = 0 if 4 <= age < 8 else LEFT
        return self.issue or "两席向左冲出枪房", key, key
