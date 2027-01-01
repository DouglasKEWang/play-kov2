"""China 204 N. React to the Changban refugees, ambush and spear-room chests."""
if __package__:
    from . import live_items as items, live_pack, live_well
    from .live_armory import held, walk
    from .live_combo import can_spend
    from .live_moves import motion_key
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left, ready
else:
    import live_items as items
    import live_pack
    import live_well
    from live_armory import held, walk
    from live_combo import can_spend
    from live_moves import motion_key
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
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

    def poll(self, f, s, p, seat, *, infantry_seen=False):
        chapter, phase = s.get("chapter"), s.get("phase_byte")
        if chapter != 3 or phase not in (0, 1) or s.get("boss"):
            return None
        bridge = phase == 1
        # Before the infantry ambush, a camera pause can be the short
        # crossing after the horsemen. Don't turn around mid-crossing.
        if bridge and (s.get("section_signal") not in (1, 2, 3) or s.get("well")
                       or (s.get("section_signal") == 3 and not infantry_seen)
                       or s.get("chests") or s.get("drops") or s.get("second_boss")):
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
        if x < (345 if bridge else 375):
            self.waiting.pop(seat, None)
            return None
        prev = self.waiting.get(seat)
        if not prev or f != prev[0]+1 or prev[1] != cx:
            self.waiting[seat] = f, cx, f
            return None
        if f - prev[2] < (6 if bridge else 12):
            self.waiting[seat] = f, cx, prev[2]
            return None
        self.waiting.pop(seat)
        self.active[seat] = f, cx, f, None
        return LEFT, "镜头停住，从右边退回中场"


class Formation:
    """Spend one bar of a full meter on incoming riders, once per approach."""

    sidestep = 0
    flank = None
    covered = convoy = cart_guard = None

    def __init__(self):
        self.active = self.frame = self.pressed = None
        self.cover_until = self.retry = 0

    @staticmethod
    def targets(s, combat, motion, x, y, side):
        # Several horsemen can be in live slots while still outside the camera.
        # Count the same body only once, even where an edge warning overlaps it.
        group = {}
        for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
            slot = e.get("slot")
            if type(slot) is not int or not 1 <= slot <= 8 or e.get("is_boss"):
                continue
            body, foe = motion.get(27+slot, {}), combat.get(27+slot, {})
            u, v, z = (body.get(k) for k in ("world_x", "world_y", "vertical_offset"))
            if (foe.get("role") != 53 or (foe.get("hp") or 0) <= 0 or body.get("mode") != 1
                    or type(u) is not int or type(v) is not int or type(z) is not int):
                continue
            dx = u-x if side == RIGHT else x-u
            if -90 <= dx <= 145 and abs(v-y) <= 20 and -100 <= z <= 0:
                group[slot] = dx, z, foe["hp"]
        # Start as the lead rider descends. The rear rider will cross the
        # spear user's feet during the startup. A high jump alone is too early.
        if (len(group) >= 2 and sum(hp for _, _, hp in group.values()) >= 120
                and any(dx >= 40 and z >= -80 for dx, z, _ in group.values())):
            return tuple(sorted(group))

    @staticmethod
    def ground_wave(s, combat, motion, x, y, side, *, confirm=False):
        """Riders charging on the ground need more lead than a landing group."""
        riders, upper, approach = {}, {}, {}
        front = pinned = None
        ally = motion.get(36, {})
        visible = {e.get("slot") for e in s.get("enemies", ()) if not e.get("is_boss")}
        split = (s.get("section_signal") == 1 and len(visible) == 2 and not s.get("road_carts")
                 and 0 < (combat.get(37, {}).get("hp") or 0) <= 8 and ally.get("mode") == 3
                 and ally.get("vertical_offset") == 0 and type(ally.get("world_x")) is int
                 and type(ally.get("world_y")) is int)
        for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
            slot = e.get("slot")
            if type(slot) is not int or not 1 <= slot <= 8 or e.get("is_boss"):
                continue
            body, foe = motion.get(27+slot, {}), combat.get(27+slot, {})
            u, v = body.get("world_x"), body.get("world_y")
            if (foe.get("role") != 52 or (foe.get("hp") or 0) <= 0
                    or body.get("mode") not in (1, 2, 3, 8) or body.get("vertical_offset") != 0
                    or type(u) is not int or type(v) is not int):
                continue
            dx, dy = (u-x if side == RIGHT else x-u), abs(v-y)
            # One hit can finish the spear. While Kongming pins the rear
            # rider, cover the opposite lane instead of turning into his combo.
            if split and slot in visible and dy <= 36:
                if (body["mode"] == 8 and -112 <= dx < 0 and abs(u-ally["world_x"]) <= 72
                        and abs(v-ally["world_y"]) <= 16):
                    pinned = slot
                if body["mode"] in (2, 3) and 96 <= dx <= 160 and foe["hp"] >= 32:
                    front = slot
            if body["mode"] == 8:
                continue
            if slot in visible and 68 <= dx <= 148 and dy <= 16 and foe["hp"] >= 70:
                approach[slot] = body["mode"]
            if 0 <= dx <= 160 and dy <= 36 and body["mode"] != 1:
                riders[slot] = dx, dy, foe["hp"]
            # The first upper-lane charge can have one horse still entering
            # from the margin. The fire-arrow input itself backs up the spear.
            if (s.get("section_signal") == 1 and foe["hp"] >= 70
                    and 96 <= dx <= (192 if confirm else 176)
                    and 28 <= y-v <= (72 if confirm else 64)):
                upper[slot] = y-v, body["mode"]
        if front and pinned:
            return "41236B", (front, pinned), 0
        if (len(upper) >= 3 and visible.intersection(upper)
                and sum(mode != 1 for _, mode in upper.values()) >= (len(upper) if confirm else 2)
                and min(dy for dy, _ in upper.values()) <= (56 if confirm else 48)
                and ally.get("mode") == 2 and ally.get("vertical_offset") == 0
                and type(ally.get("world_y")) is int and 0 <= y-ally["world_y"] <= 32):
            return "41236B", tuple(sorted(upper)), DOWN
        slots = tuple(sorted(riders))
        on_screen = len(visible.intersection(slots))
        # On the last life, waiting for all three horses can leave no
        # time to start the spear formation. Verify two fresh, aligned
        # riders twice, then check again before committing B in poll().
        p = (s.get("players") or {}).get(2, {})
        if (s.get("section_signal") == 2 and not s.get("road_carts")
                and p.get("lives_with_current") == 1 and p.get("weapon_id_hint") == SPEAR
                and 0 < (combat.get(37, {}).get("hp") or 0) <= 10
                and len(approach) == 2 and set(approach.values()) == {1, 2}):
            return "82B", tuple(sorted(approach)), 0
        if len(slots) < 3 or not on_screen:
            return
        distance = [dx for dx, _, _ in riders.values()]
        if (on_screen >= 2 and min(distance) >= 96
                and all(hp >= 70 and dy <= 24 for _, dy, hp in riders.values())):
            return "41236B", slots, 0
        # A returning charge closes about six pixels per frame. Reassess
        # the shorter distance on the third frame before pressing B.
        if (min(distance) >= (20 if confirm else 40) and (58 if confirm else 70) <= max(distance) <= 110
                and sum(dy <= 16 for _, dy, _ in riders.values()) >= 2
                and sum(hp for _, _, hp in riders.values()) >= 140):
            return "82B", slots, 0

    @staticmethod
    def avoid_short_cart(s, combat, motion):
        """Follow the spear's clear lower lane before the short cart reaches the fan."""
        carts = s.get("road_carts") or ()
        if (s["section_signal"] != 2 or len(carts) != 1 or combat[36]["hp"] > 20
                or s.get("enemies") or s.get("edge_attacks")
                or any(not ready(p) or not p.get("panel_closed") for p in s["players"].values())):
            return False
        cart = carts[0]
        box, lane = cart.get("xywh") or (), cart.get("world_y")
        x = s["players"][1].get("center_x")
        if (not cart.get("position_valid") or len(box) != 4 or box[2] != 192
                or any(type(v) is not int for v in (x, lane, box[0]))
                or not 16 <= box[0]-x <= 112):
            return False
        fan, spear = motion.get(36, {}), motion.get(37, {})
        return (all(m.get("mode") == 2 and m.get("vertical_offset") == 0
                    and type(m.get("world_y")) is int for m in (fan, spear))
                and 6 <= fan["world_y"]-lane <= 18 and spear["world_y"]-lane >= 20)

    def _convoy(self, f, s, combat, motion, reaction, identity):
        """An archer leaps off the lower cart before two more lanes fill."""
        life, weapon, hp, section = identity
        carts = s.get("road_carts") or ()
        bars = s["players"][2].get("gauge_full")
        if (section != 3 or life != 1 or weapon != SPEAR or not 0 < hp <= 10
                or not carts or any(p.get("open_panel") for p in s["players"].values())
                or not (bars == 5 or bars == 4 and identity[:3] == self.covered)):
            return
        if 2 in reaction:
            if self.convoy is None or reaction[2] != RIGHT | C:
                return
            # Two taps of C open the wheel. After a short first guard,
            # keep moving on the second approach instead of tapping again.
            guard = self.cart_guard
            if guard and guard[1] == f-1:
                self.cart_guard = guard[0], f
                return
            if not guard or guard[1]-guard[0] >= 3 or not 1 < f-guard[1] <= 28:
                self.cart_guard = f, f
                return
        cx = (s.get("camera") or {}).get("x")
        fan, spear = motion.get(36, {}), motion.get(37, {})
        x = spear.get("world_x")
        if type(x) is not int or type(cx) is not int:
            return
        long_carts = [(v["xywh"][0], v.get("world_y")) for v in carts
                      if len(v.get("xywh") or ()) == 4 and v["xywh"][2] == 288
                      and type(v["xywh"][0]) is int]
        if self.convoy is None:
            # The archer can be hidden by his cart. Require the airborne
            # body in the same lane as the lower cart already behind us.
            if (not 350 <= x-cx <= 440 or not all(b.get("mode") == 2 and not b.get("vertical_offset")
                    and type(b.get("world_y")) is int for b in (fan, spear))
                    or not any(y == 235 and 288 <= x-cx-u <= 380 for u, y in long_carts)):
                return
            archer = any(combat.get(i, {}).get("role") == 60 and combat[i].get("hp")
                         and b.get("mode") == 1 and b.get("world_y") == 235
                         and type(b.get("world_x")) is int and 96 <= x-b["world_x"] <= 180
                         and type(b.get("vertical_offset")) is int and -40 <= b["vertical_offset"] < 0
                         for i, b in motion.items() if 28 <= i <= 35)
            if not archer:
                return
            self.convoy = f, UP if fan["world_y"] > 200 else DOWN | RIGHT
            self.cart_guard = None
        start, first = self.convoy
        if not 0 <= f-start < 75 or any(y == 170 and x-cx-u >= 64 for u, y in long_carts):
            self.convoy = None
            return
        return "弓兵跃下，错开三路冲车", reaction.get(1, first), DOWN | RIGHT

    def poll(self, f, s, combat, motion, reaction):
        active = self.active if self.frame == f-1 else None
        self.frame, self.active = f, None
        if (s.get("chapter") != 3 or s.get("phase_byte") != 1 or s.get("section_signal") not in (1, 2, 3)
                or set(s.get("players") or {}) != {1, 2}
                or any(s.get(k) for k in ("boss", "second_boss", "well", "exit_hint", "prompt",
                                          "transition", "position_suspended", "pause_combat"))
                or any(combat.get(i, {}).get("role") != role or combat[i].get("form") != role
                       or not combat[i].get("hp") for i, role in ((36, 5), (37, 13)))
                or any(a.get("hp") and (a.get("role") or 0) < 50
                       for i, a in combat.items() if 28 <= i <= 35)):
            return
        p, me = s["players"][2], motion.get(37, {})
        before = p.get("lives_with_current"), p.get("weapon_id_hint"), combat[37]["hp"], s["section_signal"]
        if self.pressed:
            sent, identity = self.pressed
            if 0 < f-sent <= 18 and before == identity and p.get("gauge_full") == 4:
                self.cover_until = f + 60
                self.covered = before[:3]
                self.pressed = None
            elif before != identity or f-sent > 18:
                self.pressed = None
        if not active and s.get("road_carts"):
            escape = self._convoy(f, s, combat, motion, reaction, before)
            if escape is not None:
                return escape
        if (not active and not reaction and p.get("weapon_id_hint") == SPEAR
                and self.avoid_short_cart(s, combat, motion)):
            return "短冲车逼近，普通孔明向右下方错线", RIGHT | DOWN, RIGHT
        finishing = active and self.pressed and active[2] == "41236B" and me.get("mode") == 6
        if (2 in reaction or not ready(p) or p.get("character_id") != 11 or not p.get("panel_closed")
                or s["players"][1].get("open_panel")
                or p.get("gauge_full") != 5 or before[1] not in ("0x0242", SPEAR)
                or (not finishing and me.get("mode") != 2) or me.get("vertical_offset") != 0
                or type(me.get("world_x")) is not int or type(me.get("world_y")) is not int):
            return
        if not active:
            if f < self.retry or not s.get("sprites"):
                return
            left = face_left(s, p)
            if left is None:
                return
            side = LEFT if left else RIGHT
            slots = self.targets(s, combat, motion, me["world_x"], me["world_y"], side)
            move, family, self.sidestep = "82B", 53, 0
            if not slots:
                order = self.ground_wave(s, combat, motion, me["world_x"], me["world_y"], side)
                if not order:
                    return
                move, slots, self.sidestep = order
                if len(slots) == 2:
                    previous, self.flank = self.flank, (f, side, slots, before)
                    if previous != (f-1, side, slots, before):
                        return
                family = 52
            active = f, side, move, slots, (before, family)
            self.retry = f + 90
        start, side, move, slots, (identity, family) = active
        if before != identity or not any(combat.get(27+j, {}).get("role") == family
                                         and combat[27+j].get("hp") for j in slots):
            return
        if f-start == (12 if move == "41236B" else 3):
            # A guard can turn into a jump if the approach is interrupted.
            if family == 52:
                order = self.ground_wave(s, combat, motion, me["world_x"], me["world_y"], side, confirm=True)
                fresh = order[1] if order and order[0] == move else ()
            else:
                fresh = self.targets(s, combat, motion, me["world_x"], me["world_y"], side)
            if not fresh or not set(fresh).intersection(slots):
                return
        key = motion_key(move, side, f-start)
        if key is not None:
            self.active = active
            if key & B:
                self.pressed = f, identity
            note = "血赵云满气用长枪阵拦截骑兵" if move == "82B" else "血赵云满气用火弓阵拦截骑兵"
            if self.sidestep and 1 not in reaction:
                note = "普通孔明向下错线 / " + note
            return note, reaction.get(1, self.sidestep), key


class Changban:
    """Only the current 1P 普通孔明 and 2P 血赵云 pair can start this weapon route."""

    doorway_leader = None
    counter = None
    counter_retry = 0

    def __init__(self):
        self.plan = self.elder = self.attack = self.entry = self.inside = None
        self.walker = self.departed = self.thanked = self.gift = self.collected = None
        self.last_guard = None
        self.cast_gauge = self.spent = None
        self.supplies = live_well.Supplies()
        self.partner_bag = live_well.Supplies(2)
        self.well = live_well.Well()
        self.gift_counts = {}
        self.cavalry = self.return_from_well = None
        self.survivor = None
        self.rescue = self.rescuer = self.adou_score = self.adou_saved = None
        self.cast = self.pearl = self.ground = self.received = self.upgrade = None
        self.leave = self.outside = self.issue = None
        self.edge = Edge()
        self.formation = Formation()

    def report(self):
        return dict(planned_at=self.plan, elder_seen_at=self.elder, elder_left_at=self.departed,
                    escort_order_at=self.attack, escort_spent_at=self.spent,
                    elder_thanks_at=self.thanked, militia_dropped_at=self.gift, militia_received=self.collected,
                    adou_score_at=self.adou_saved,
                    well_freed=self.supplies.spent.copy(), well_freed_2p=self.partner_bag.spent.copy(),
                    supplies_issue=self.supplies.error or self.partner_bag.error,
                    **self.well.report(),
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
            # Ordinary Kongming can still show mode 2 during a block. For
            # a short recovery even a correct 左右B becomes a dash.
            caster = s.get("players", {}).get(1) or {}
            if (self.attack is not None and f-self.attack < 85 and self.spent is None
                    and caster.get("gauge_full") == self.cast_gauge-1):
                self.spent = f
            idx = caster.get("sprite_index")
            sprites = s.get("sprites") or ()
            if (isinstance(idx, int) and 0 <= idx < len(sprites)
                    and sprites[idx][6] == 0x12FEDB):
                self.last_guard = f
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

    def reserve_kongming(self, p, obj, s):
        """Keep two bag slots for the fan and a second, separately held bottle."""
        code = obj.get("item_id")
        if (s.get("chapter") != 3 or s.get("phase_byte") not in (0, 1)
                or s.get("boss") or self.well.outside is not None or obj.get("kind") != "inventory"
                or (s.get("phase_byte") == 1 and (s.get("section_signal") or 0) > 4)
                or code not in live_well.THROWABLE or items.quantity(p, code)):
            return False
        needed = 1 + int(not items.quantity(p, items.WATER))
        return (p.get("inventory_slot_count") or 0) >= 8 - needed

    def _after_escort(self, f, s, combat, motion, reaction):
        """Watch the right edge after the last refugee has left the lane."""
        previous, self.counter = self.counter, None
        players, body = s.get("players") or {}, motion.get(36, {})
        p = players.get(1)
        if (self.departed is None or self.entry is not None or 1 in reaction
                or set(players) != {1, 2} or not ready(p) or not p.get("panel_closed")
                or p.get("character_id") != 5 or players[2].get("open_panel")
                or any(s.get(k) for k in ("pause_combat", "position_suspended", "second_boss"))
                or any(combat.get(i, {}).get("role") != role or combat[i].get("form") != role
                       or not combat[i].get("hp") for i, role in ((36, 5), (37, 13)))
                or combat[36]["hp"] > 30 or body.get("mode") != 2 or body.get("vertical_offset") != 0
                or type(body.get("world_x")) is not int or type(body.get("world_y")) is not int):
            return
        visible = {e.get("slot") for e in (*s.get("enemies", ()), *s.get("edge_attacks", ()))}
        riders, lane, front = set(), set(), set()
        for i in range(28, 36):
            foe, pos = combat.get(i, {}), motion.get(i, {})
            if (foe.get("role") != 54 or not foe.get("hp") or pos.get("mode") not in (1, 2, 3)
                    or type(pos.get("world_x")) is not int or type(pos.get("world_y")) is not int):
                continue
            dx, dy = pos["world_x"] - body["world_x"], abs(pos["world_y"] - body["world_y"])
            if not (0 < dx <= 350 and dy <= 70):
                continue
            riders.add(i)
            if i-27 not in visible or pos.get("mode") == 1 or pos.get("vertical_offset") != 0:
                continue
            if 45 <= dx <= 150 and dy <= 15 and foe["hp"] <= 32:
                lane.add(i)
            if 30 <= dx <= 180 and dy <= 38:
                front.add(i)
        if previous and previous[0] == f-1:
            _, start, shot, targets = previous
        elif f >= self.counter_retry and (lane or len(riders) >= 3 and front):
            shot = len(riders) == 1
            if shot:
                if not items.item_ready(s, 1, GOLD):
                    return
            elif len(riders) < 3 or p.get("gauge_full") not in (3, 4, 5):
                return
            start, targets = f, lane if shot else riders
            # Leave the following bar for the weapon room, even if a single
            # horse survives the thunder. A gold shot may precede the group.
            self.counter_retry = f + (255 if shot else 500)
        else:
            return
        age = f-start
        if shot:
            if (not targets.intersection(lane) or not items.item_ready(s, 1, GOLD)
                    or age == 4 and face_left(s, p) is not False or age >= 12):
                return
            key = RIGHT if age < 4 else D if age == 4 else 0
            label = "普通孔明转向右缘，金珠迎击回身骑兵"
        else:
            if (not can_spend(p) or len(targets.intersection(riders)) < 2 or age >= 12):
                return
            key = RIGHT if age < 4 else motion_key("46B", RIGHT, age-4)
            label = "老人已离开，普通孔明落雷拦截骑兵群"
        self.counter = f, start, shot, targets
        return label, key, reaction.get(2, 0)

    def priority(self, f, s, combat, motion, reaction):
        if (s.get("chapter") != 3 or s.get("boss") or s.get("transition") or s.get("prompt")):
            return
        if s.get("phase_byte") == 0 and s.get("section_signal") == 0:
            counter = self._after_escort(f, s, combat, motion, reaction)
            if counter:
                return counter
            # In a confirmed multi-soldier chase, leave enough time to
            # intercept. Chaining guard after guard lets them reach the elder.
            caster = s["players"].get(1)
            if (reaction and self.walker and f - self.walker[0] <= 10 and self.walker[1] >= 0
                    and ready(caster) and can_spend(caster) and len(s.get("enemies") or ()) >= 2
                    and (self.attack is None or f - self.attack < 12)
                    and sum(bool(v.get("hp") and v.get("role") == 58)
                            for i, v in combat.items() if 28 <= i <= 35) >= 3
                    and (s.get("camera") or {}).get("x") is not None
                    and all(motion.get(i, {}).get(k) is not None
                            for i in (36, 37) for k in ("world_x", "world_y"))):
                pair = {i: p for i, p in s["players"].items() if ready(p)}
                answer = self._escort(f, s, combat, pair, motion[36], motion[37])
                if answer:
                    note, first, second = answer
                    return note, first, reaction.get(2, second) if 2 in pair else 0
        task = self.formation.poll(f, s, combat, motion, reaction)
        if task is not None:
            return task
        task = self.well.poll(f, s, combat, motion, reaction)
        if self.well.saved is not None:
            self.adou_saved = self.well.saved
        if task is not None:
            # A second stack can be interrupted by the well dialogue. Wait
            # until both of Kongming's moving boxes have shed their cargo.
            if (s.get("phase_byte") == 5 and self.well.opened is not None
                    and self.well.leave is None and not self.well.changing_fan()
                    and "stream_2" in self.well.chests):
                # One wheel at a time. The upper chest needs an inventory
                # slot for the book even when the armor goes straight on.
                if not self.partner_bag.item:
                    use = self.supplies.poll(f, s, combat, motion, reaction, after_drift=True)
                    if use is not None:
                        return use[0], use[1], task[2]
                book_needed = (live_well.BOOK not in self.well.receipts
                               and not self.well.book_to_first(s["players"]))
                if not self.supplies.item and (self.partner_bag.item or book_needed):
                    use = self.partner_bag.poll(f, s, combat, motion, reaction, after_drift=True)
                    if use is not None:
                        return use[0], task[1], use[2]
            return task
        if s.get("phase_byte") == 1 and self.well.outside is None:
            return self.supplies.poll(f, s, combat, motion, reaction)

    def follow_at_door(self, f, s, combat, motion, guarded):
        """The first entrant can disappear before the camera reaches X=1024."""
        if (s.get("chapter") != 3 or s.get("phase_byte") != 0 or s.get("section_signal") != 1
                or self.elder is None or self.inside is not None or self.outside is not None
                or any(s.get(k) for k in ("transition", "prompt", "pause_combat",
                                           "position_suspended", "boss", "second_boss"))
                or self.entry is not None and (self.doorway_leader is None or f - self.entry >= 640)):
            return
        timer, cam = s.get("timer_hint"), (s.get("camera") or {}).get("x")
        players = s.get("players") or {}
        if (type(timer) is not int or not 0 <= timer <= 11 or type(cam) is not int or cam < 960
                or any(p.get("open_panel") or p.get("form_hint") for p in players.values())
                or not set(players) <= {1, 2}):
            return
        for i, role in ((36, 5), (37, 13)):
            actor, body = combat.get(i, {}), motion.get(i, {})
            if (actor.get("role") != role or actor.get("form") != role or not actor.get("hp")
                    or type(body.get("world_x")) is not int or type(body.get("world_y")) is not int):
                return
        for i in (1, 2):
            if self.doorway_leader not in (None, i):
                continue
            point, other = motion[35+i], motion[38-i]
            partner = players.get(3-i)
            if (not 1150 <= point["world_x"] <= 1235 or not 156 <= point["world_y"] <= 164
                    or not ready(partner) or 3-i in guarded
                    or partner.get("character_id") != (11 if i == 1 else 5)):
                continue
            if self.entry is None:
                # The HUD of the first entrant may have disappeared already.
                # Do not assume that the two players have changed rooms.
                if 2 in players and not items.weapon_room(players[2], SPEAR, first=True):
                    return
                self.entry, self.doorway_leader = f, i
            dx = 1180 - other["world_x"]
            step = UP if abs(dx) <= 5 else (RIGHT if dx > 0 else LEFT)
            return ("队友已到草垛入口，另一席跟进", 0, step) if i == 1 else (
                "队友已到草垛入口，另一席跟进", step, 0)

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
        # The escort can end with the camera locked just before the hut.
        # Enter while a mounted pursuer is still alive. Clearing that wave
        # can freeze the clock for the elder's reward and close the door.
        mounted = any(v.get("role") in (54, 60) and (v.get("hp") or 0) > 0
                      for i, v in combat.items() if 28 <= i <= 35)
        near_hut = (cam["x"] >= 950 and self.thanked is None and mounted
                    and all(1000 <= m["world_x"] <= 1350 for m in (one, two)))
        if self.entry is None and (near_hut or cam["x"] >= 1024) and len(pair) == 2:
            if not items.weapon_room(pair[2], SPEAR, first=True):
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
        if pos is None and self.walker and f - self.walker[0] <= 10:
            pos = self.walker[1]
        if pos is not None and self.elder is None:
            self.elder = f
        if self.elder is None or f - self.elder >= 460:
            return
        # Reserve 猛龙出闸 for a durable, single target. Here the rear
        # guard wants area damage *and* the elder to stay out of the spear.
        soldiers = {i-27 for i, v in combat.items() if 28 <= i <= 35
                    and v.get("role") == 58 and v.get("hp")}
        threats = [e for e in s.get("enemies", ()) if e.get("slot") in soldiers
                   and e.get("center_x") is not None and e.get("lane_y") is not None]
        caster = pair.get(1)
        if self.attack is None and len(soldiers) >= 3:
            if not caster or not can_spend(caster):
                return
            if ((self.last_guard is None or f - self.last_guard >= 14)
                    and pos is not None and 0 < pos <= 176
                    and one.get("mode") == 2 and not one.get("vertical_offset")
                    and (len(threats) >= 4 or pos < 140 and len(threats) >= 2)
                    and any(pos < e["center_x"] <= 447 and
                            abs(e["center_x"] - caster["center_x"]) <= 150 and
                            abs(e["lane_y"] - caster["lane_y"]) <= 48 for e in threats)):
                self.attack = f
                self.cast_gauge = caster["gauge_full"]

        if self.attack is not None:
            age = f - self.attack
            if age >= 100 or not soldiers:
                return
            # Re-establish facing before 左右B, including after a guard.
            beat = age - 4
            first = second = 0
            if caster and self.spent is None and can_spend(caster) and beat < 8 and threats:
                first = RIGHT if beat < 0 else LEFT if beat < 4 else RIGHT | B
            wing = pair.get(2)
            if wing and two.get("mode") == 2 and not two.get("vertical_offset"):
                # Never thrust through the evacuee to get at a pursuer.
                ahead = any(0 <= e["center_x"] - wing["center_x"] <= 86
                            and abs(e["lane_y"] - wing["lane_y"]) <= 12 for e in threats)
                if ahead and pos is not None and pos < wing["center_x"] - 100:
                    second = RIGHT if face_left(s, wing) else A if age % 9 < 3 else 0
            return "普通孔明拦追兵，血赵云只用普攻掩护", first, second
        if pos is not None:
            cx = s["camera"]["x"]
            return "保护老人向左撤离", walk(one, cx+327, 226, 8), walk(two, cx+355, 206, 7)

    def _rescue(self, f, s, well, left, pair, motion, seat):
        # With a left arrow and stragglers, a jump can land back outside.
        # A is enough in this situation. Do not spend a bar or drop an item.
        kid = well.get("adou") or {}
        if (s["section_signal"] != 4 or s.get("enemies") or seat not in pair
                or not kid.get("position_valid") or not (well.get("rim") or {}).get("position_valid")):
            return
        hero = motion.get(35+seat, {})
        value = pair[seat].get("score")
        if (hero.get("world_x") is None or hero.get("world_y") is None
                or hero.get("mode") != 2 or hero.get("vertical_offset") or value is None):
            return
        if self.rescuer != seat:
            if not left or abs(hero["world_x"] - kid["world_x"]) > 100:
                return
            self.rescue, self.rescuer, self.adou_score = f, seat, value
        if f - self.rescue >= 128:
            return
        name = "普通孔明" if seat == 1 else "血赵云"
        if well.get("adou_notice") and value == self.adou_score + 600000:
            self.adou_saved = self.return_from_well = f
            return f"{name}救起阿斗，确认增加 600000 分", LEFT if 1 in pair else 0, LEFT if 2 in pair else 0
        key = walk(hero, kid["world_x"], kid["world_y"], 7) or (A if (f-self.rescue) % 12 < 4 else 0)
        return f"{name}靠近阿斗，确认拾取分数", key if seat == 1 else 0, key if seat == 2 else 0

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
        left = any(tuple(sprite) in GO_LEFT for sprite in s.get("sprites", ()))
        # Once a partner has left, the next wave can be entirely absent
        # until the survivor follows the blinking arrow back to the bridge.
        solo = next(iter(pair)) if len(pair) == 1 and pair.keys() == s["players"].keys() else None
        if solo and (combat.get(35+(3-solo), {}).get("hp") or s["section_signal"] != 4
                     or s.get("position_suspended") or s.get("pause_combat")
                     or s.get("edge_attacks") or s.get("hit_lanes")):
            solo = None
        returning = solo and (left or self.return_from_well is not None or self.rescuer == solo)
        pursuers = any(v.get("role") in (56, 58, 59, 60) and (v.get("hp") or 0) > 0
                       for i, v in combat.items() if 28 <= i <= 35)
        if well.get("entry_arrow") or not (pursuers or returning):
            self.return_from_well = None
            return
        if well.get("adou"):
            self.return_from_well = None
            # The pickup graphic can stay over the ground for a few more
            # frames. Wait for it to clear before both seats turn back.
            if self.adou_saved is None:
                return self._rescue(f, s, well, left, pair, motion, solo or 1)
            return
        if solo and left and not pursuers:
            self.survivor = solo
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
        return ("按回程箭头离开井口" if returning else "井口仍有追兵，回头检查左侧",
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

    @staticmethod
    def scholar_alone(s, combat, motion):
        """Kongming may cross the threshold just as the spear's owner is eliminated."""
        p = s.get("players", {}).get(1)
        actor, body = combat.get(36, {}), motion.get(36, {})
        return (s.get("chapter") == 3 and s.get("chapter_signal") == 3 and s.get("phase_byte") == 6
                and s.get("section_signal") in (1, 2) and set(s.get("players", {})) == {1}
                and not any(s.get(k) for k in ("pause_combat", "prompt", "transition", "boss",
                                               "second_boss", "position_suspended"))
                and ready(p) and p.get("character_id") == 5
                and actor.get("role") == actor.get("form") == 5 and (actor.get("hp") or 0) > 0
                and not any(combat.get(k, {}).get("hp") for k in (37, 38, 39))
                and all(type(body.get(k)) is int for k in ("world_x", "world_y", "mode", "vertical_offset")))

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
            if not items.weapon_room(p[2], SPEAR, first=True):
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
