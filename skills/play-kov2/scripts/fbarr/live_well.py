"""Observed well entry, supply checks and underwater objectives in China 204 N."""
if __package__:
    from . import live_items as items, live_pack
    from .live_armory import walk
    from .reactions import face_left, ready
    from .pgm import A, B, C, D, UP, DOWN, LEFT, RIGHT
else:
    import live_items as items
    import live_pack
    from live_armory import walk
    from reactions import face_left, ready
    from pgm import A, B, C, D, UP, DOWN, LEFT, RIGHT

FAN, BLADE, BOOK = "0x024C", "0x0277", "0x0226"
THROWABLE = ("0x022D", items.FIRE, "0x022A", "0x022C")
SOURCES = {BLADE: "gate", FAN: "stream_1", items.WATER: "stream_2", BOOK: "stream_3"}


def at_rim(s):
    """Positive China 204 N well signal, independent of seat count.

    The blinking arrow can appear after a participant has jumped. Do
    not make it a prerequisite and do not treat it as an entry receipt.
    """
    rim = (s.get("well") or {}).get("rim") or {}
    return (s.get("chapter") == 3 and s.get("phase_byte") == 1 and s.get("section_signal") == 4
            and not s.get("transition") and not s.get("prompt") and not s.get("boss")
            and bool(rim.get("position_valid"))
            and (rim.get("world_x"), rim.get("world_y")) == (1962, 180))


def below_lip(actor):
    """Positive descent only. A normal jump has height but is still outside."""
    return (actor.get("mode") == 1 and (actor.get("world_x") or 0) > 1931
            and (actor.get("world_y") or 0) > 308)


class Supplies:
    """Use only confirmed ordinary projectiles, one button per checked unit."""

    def __init__(self, seat=1):
        self.seat = seat
        self.name = "普通孔明" if seat == 1 else "血赵云"
        self.item = self.start = self.fired = self.error = None
        self.spent, self.used = {}, {}
        self.wait = 0

    def stop(self, why):
        self.item = None
        self.error = why
        return None

    def poll(self, f, s, combat, motion, reaction, after_drift=False):
        if self.error or f < self.wait or (self.seat == 2 and not after_drift):
            return
        player = s["players"].get(self.seat)
        actor = motion.get(35+self.seat, {})
        room = s.get("phase_byte"), s.get("section_signal")
        safe = (s.get("chapter") == 3 and room == ((5, 4) if after_drift else (1, 3))
                and not reaction and not s.get("boss")
                and not any(combat.get((e.get("slot") or 0)+27, {}).get("hp") != 0
                            for e in s.get("enemies", ()))
                and not s.get("prompt") and not s.get("transition") and player
                and player.get("character_id") == (5 if self.seat == 1 else 11)
                and not player.get("form_hint")
                and combat.get(36, {}).get("hp") and combat[36].get("form") == 5
                and combat.get(37, {}).get("hp") and combat[37].get("form") == 13
                and (after_drift or (actor.get("world_x") or 0) > 1440)
                and not actor.get("vertical_offset"))
        if not safe:
            if self.item:
                if self.fired is not None:
                    return self.stop("场景改变或有敌情，未能确认腾格")
                # Nothing was used. Drop a stale selection and wait for a
                # fresh safe opportunity, including the second drifting box.
                self.item, self.wait = None, f+30
            return
        if player.get("item_candidates") is None:
            return self.stop("未读到物品栏")
        bag = live_pack.Upgrade.bag(player)
        if not self.item:
            count = player.get("inventory_slot_count")
            have_fan = items.quantity(player, FAN) or player.get("weapon_id_hint") == FAN
            need = (int(not have_fan) + int(not items.quantity(player, items.WATER))
                    if self.seat == 1 else int(not items.quantity(player, BOOK)))
            if (count != len(bag) or count <= 8 - need
                    or not ready(player) or actor.get("mode") != 2 or not player.get("panel_closed")):
                return
            # In the well fire and smoke consume inventory without a useful
            # effect. Free space on the road first, or use a dry alternative.
            permitted = ("0x022D", "0x022A") if after_drift else THROWABLE
            candidates = [(v, n) for n in (1, 2) for v in permitted
                          if (v, n) in bag and self.used.get(v, 0) + n <= 2]
            if not candidates:
                return
            # The short gap before the ambush is enough for one quick
            # throw. Hold any longer inventory work until that wave has
            # actually passed, even when a frame shows no enemy sprites.
            wave_clear = (any(v.get("role") == 56 for i, v in combat.items() if 28 <= i <= 34)
                          and all(not v.get("hp") or motion.get(i, {}).get("mode") in (8, 10, 11)
                                  for i, v in combat.items() if 28 <= i <= 34))
            if not after_drift and (self.used or candidates[0][1] > 1) and not wave_clear:
                return
            self.item, self.count = candidates[0]
            self.start, self.before, self.fired = f, bag, None
        name = live_pack.NAMES[self.item]
        age = f - self.start - 6
        if age < 0:
            return f"{self.name}先松开方向，等收招后核对道具", 0, 0
        if age < 55 and (bag != self.before or player.get("inventory_slot_count") != len(bag)):
            return self.stop(f"{self.name}的背包有变")
        key = 0
        if age < 4:
            key = C
        elif 20 <= age < 26:
            row = next((r for r in player.get("panel_slots", ()) if r.get("id") == self.item), None)
            if player.get("open_panel") != "items" or not row:
                return self.stop("投掷物格未确认")
            key = items.VECTOR.get(str(row["direction"]), 0) if not row.get("selected") else 0
        elif 36 <= age < 40:
            if age == 36 and not any(r.get("selected") and r.get("id") == self.item
                                     for r in player.get("panel_slots", ())):
                return self.stop("投掷物未高亮")
            key = C
        elif age == 55:
            if (actor.get("mode") != 2 or self.fired or bag != self.before
                    or not items.item_ready(s, self.seat, self.item, self.count)):
                return self.stop("收盘后未确认同一件投掷物")
            self.fired = f
            key = D
        elif age > 55:
            after = self.before.copy()
            after.remove((self.item, self.count))
            if self.count > 1:
                after.append((self.item, self.count-1))
            if self.fired and bag == sorted(after) and player.get("inventory_slot_count") == len(bag):
                self.used[self.item] = self.used.get(self.item, 0) + 1
                if self.count == 1:
                    self.spent[self.item] = f
                self.wait = f + 50
                self.item = None
                if self.count > 1:
                    return f"已确认{name}减一，下一次另行核对", 0, 0
                return f"{self.name}用完{name}，确认腾出一格", 0, 0
            if age > 107:
                return self.stop("未确认投掷物数量下降")
        label = f"{self.name}核对并使用一枚{name}，给井内补给留格"
        return (label, key, 0) if self.seat == 1 else (label, 0, key)


class Well:
    """One rescuer stays on the surface until the other one really goes below."""

    def __init__(self):
        self.rim_seen = self.strike = self.wait = self.submerged = None
        self.cover = self.evade = None
        self.guarding = False
        self.distances = {}
        self.jump, self.retry = {}, {}
        self.descended = {}
        self.pick = self.credit = self.saved = None
        self.inside = self.outside = self.issue = None
        self.gate = self.opened = None
        self.right = self.left = self.sprint = None
        self.stop = self.brake = self.hit = None
        self.before, self.last_a, self.leave = {}, {}, None
        self.chests = {}
        self.receipts = {}

    def report(self):
        return dict(well_guard_at=self.cover, well_rim_at=self.rim_seen, well_jump_at=self.jump.copy(),
                    well_descent_at=self.descended.copy(), well_inside_at=self.inside,
                    well_gate_at=self.opened, well_chests=self.chests.copy(), well_received=self.receipts.copy(),
                    well_missing=sorted(set(SOURCES)-set(self.receipts)) if self.leave is not None else None,
                    well_outside_at=self.outside, well_issue=self.issue)

    def poll(self, f, s, combat, motion, reaction):
        phase = s.get("phase_byte")
        if self.outside is not None or self.issue or s.get("chapter") != 3:
            return
        if (phase == 1 and self.inside is not None and not s.get("transition")
                and s.get("camera") and any(ready(p) for p in s["players"].values())):
            self.outside = f
            return
        if phase == 1:
            for seat in self.jump:
                if seat not in self.descended and below_lip(motion.get(35+seat, {})):
                    self.descended[seat] = f
        if (phase not in (1, 5) or s.get("transition") or s.get("prompt")
                or s.get("boss") or s.get("second_boss")):
            return
        if not all(motion.get(i, {}).get(k) is not None for i in (36, 37)
                   for k in ("world_x", "world_y", "mode", "vertical_offset")):
            return
        if phase == 1 and s.get("section_signal") == 3 and self.inside is None:
            if self.cover is not None and self.evade is not None and below_lip(motion[37]):
                self.jump.setdefault(2, self.evade)
                self.descended.setdefault(2, f)
            if self.cover is not None and 2 in self.descended:
                if self.rim_seen is None:
                    self.rim_seen = f
                return self.surface(f, s, combat, motion, reaction)
            if self.rim_seen is None:
                return self._preserve(f, s, combat, motion)
        if s.get("section_signal") != 4:
            return
        if phase == 5:
            return self.underwater(f, s, motion)
        if self.rim_seen is None and self.cover is not None and at_rim(s):
            self.rim_seen = f
        well = s.get("well") or {}
        rim = well.get("rim") or {}
        kid = well.get("adou") or {}
        if self.rim_seen is None:
            if (not at_rim(s)
                    or not kid.get("position_valid") or s.get("pause_combat")
                    or any(not ready(s["players"].get(i)) or combat.get(35+i, {}).get("form") != role
                           or not combat[35+i].get("hp") for i, role in ((1, 5), (2, 13)))):
                return
            self.rim_seen = f
            self.edge = rim["world_x"] - 91
            self.lane = rim["world_y"] - 12
            self.child = kid["world_x"], kid["world_y"]
        return self.surface(f, s, combat, motion, reaction)

    def _preserve(self, f, s, combat, motion):
        """Do not kill the last guards while approaching the well."""
        if (s.get("pause_combat") or any(combat.get(i, {}).get("form") != role
                or not combat[i].get("hp") for i, role in ((36, 5), (37, 13)))):
            return
        one, two = motion[36], motion[37]
        guards = {i: motion[i] for i, c in combat.items()
                  if 28 <= i <= 35 and c.get("role") in (59, 60) and c.get("hp")
                  and (motion.get(i, {}).get("world_x") or 0) > 1100
                  and motion[i].get("world_y") is not None}
        if self.cover is None:
            well = s.get("well") or {}
            rim, kid = well.get("rim") or {}, well.get("adou") or {}
            if (not rim.get("position_valid") or not kid.get("position_valid")
                    or (rim.get("world_x"), rim.get("world_y")) != (1962, 180)
                    or kid.get("world_x") is None or kid.get("world_y") is None
                    or not all(ready(s["players"].get(i)) for i in (1, 2))
                    or not 1 <= len(guards) <= 2
                    or not any(p.get("mode") not in (None, 1, 10) and combat[i]["hp"] < 50
                               for i, p in guards.items())):
                return
            self.cover = f
            self.child = kid["world_x"], kid["world_y"]
            self.edge, self.lane = rim["world_x"]-91, rim["world_y"]-12
        if f-self.cover > 1120:
            self.issue = "留守兵后未确认井沿开放，交回地面行动"
            return
        x, y = one["world_x"], one["world_y"]
        tx, ty = two["world_x"], two["world_y"]
        if two["vertical_offset"] or two["mode"] != 2 or tx < self.edge-2 or ty > self.lane+4:
            self.wait = None
        elif self.wait is None:
            self.wait = f
        if self.guarding:
            k1 = LEFT | C
        elif x > self.child[0]-20 or y < self.lane-6:
            k1 = (LEFT if x > self.child[0]-20 else 0) | (DOWN if y < self.lane-6 else 0)
        elif ty > self.lane+2:
            k1 = 0
        else:
            self.guarding = True
            k1 = LEFT | C

        k2 = RIGHT | UP if ty > self.lane+2 else RIGHT
        # When Kongming is already drawing the pursuers onto a separate
        # lane, jumping at every feint resets Zhao Yun's approach to the lip.
        previous, self.distances = self.distances, {}
        if (two["mode"] == 2 and not two["vertical_offset"] and tx >= self.edge-8
                and abs(y-ty) <= 24):
            visible = {e.get("slot") for e in s.get("enemies", ())}
            for i, p in guards.items():
                if i-27 not in visible or abs(p["world_y"]-ty) >= 25:
                    continue
                dx = tx-p["world_x"]
                closing = (p.get("mode") == 2 and p["world_x"]-x > 96
                           and 0 < dx <= 174 and previous.get(i, dx) > dx)
                self.distances[i] = dx
                if ((p.get("mode") == 3 and abs(dx) < 163 or closing)
                        and (self.evade is None or f-self.evade >= 54)):
                    self.evade = f
                    break
            if self.evade is not None and f-self.evade < 4:
                k2 = RIGHT | B
        return "保留井口守兵，普通孔明挡左侧，血赵云避开同线追击", k1, k2

    def _cross(self, f, seat, actor, *, urgent=False):
        if seat in self.descended:
            return 0
        x, y = actor["world_x"], actor["world_y"]
        if below_lip(actor):
            self.descended[seat] = f
            return 0
        if actor["vertical_offset"] or actor["mode"] != 2:
            return RIGHT if seat in self.jump else 0
        if y > self.lane + 4:
            return RIGHT | UP
        if x < self.edge - 2:
            return RIGHT
        if seat == 2:
            if self.wait is None:
                self.wait = f
            # Going straight up while the escape route is still locked
            # loses the entry window. Cover the arriving wave at the lip.
            # The runner can reach the wall long before the passage opens.
            # Measure from both the grounded stop and the actual rim cue.
            # Repeated early jumps can strand the low-health rescuer outside.
            locked = urgent and self.cover is not None and f-self.rim_seen < 220
            if (locked or f-self.wait < (175 if urgent else 182)
                    or (self.cover is None and self.strike is None)):
                return RIGHT
        if seat not in self.jump:
            self.jump[seat] = f
        elif f-self.jump[seat] >= 85 and seat not in self.retry:
            self.retry[seat] = f
        return RIGHT | (B if f-self.retry.get(seat, self.jump[seat]) < 4 else 0)

    def surface(self, f, s, combat, motion, reaction):
        one, two = motion[36], motion[37]
        first = s["players"].get(1) or {}
        if not self.descended and (f - self.rim_seen >= 530 or
                                   any(not combat.get(i, {}).get("hp") for i in (36, 37))):
            self.issue = "未确认血赵云越过井沿，交回地面行动"
            return
        if f-self.rim_seen > 950:
            self.issue = "未确认进入井下"
            return
        urgent = 0 < (combat.get(36, {}).get("hp") or 0) <= 8
        k2 = self._cross(f, 2, two, urgent=urgent)
        visible = {e.get("slot") for e in s.get("enemies", ())}
        x, y = one["world_x"], one["world_y"]
        tx, ty = self.child
        if 2 not in self.descended:
            if self.cover is not None:
                k1 = walk(one, tx, ty, 7)
                if (urgent and not k1 and one["mode"] == 2 and not one["vertical_offset"]
                        and any(28 <= n <= 35 and c.get("hp") and c.get("role") in (59, 60)
                                and (motion.get(n, {}).get("world_x") or x) < x
                                for n, c in combat.items())):
                    return "普通孔明在阿斗身边挡住左侧追兵，血赵云先下井", LEFT | C, k2
                return "守兵尚在，普通孔明靠近阿斗，血赵云先下井", k1, k2
            if self.strike is None:
                if x > tx-24 or y < self.lane-1:
                    k1 = (LEFT if x > tx-24 else 0) | (DOWN if y < self.lane else 0)
                elif (one["mode"] == 2 and not one["vertical_offset"]
                      and any(0 < x - motion[i]["world_x"] < 225
                              and abs(motion[i]["world_y"] - y) <= 52
                              and motion[i].get("mode") not in (8, 10)
                              for i, c in combat.items() if 28 <= i <= 34 and c.get("hp")
                              and c.get("role") in (56, 58, 59, 60) and i in motion
                              and i-27 in visible and motion[i].get("world_x") is not None
                              and motion[i].get("world_y") is not None)):
                    self.strike = f
                    k1 = DOWN
                else:
                    k1 = reaction.get(1, 0)
            else:
                age = f-self.strike
                if age < 40:
                    k1 = DOWN if age < 4 else DOWN | LEFT if age < 8 else LEFT | A if age < 12 else 0
                elif age < 55:
                    k1 = reaction.get(1, 0)
                else:
                    k1 = walk(one, tx, ty, 7)
            return "普通孔明截住追兵，血赵云在井沿找起跳时机", k1, k2
        if self.saved is None and f-self.descended[2] < 145:
            well = s.get("well") or {}
            if self.pick is not None and self.credit is not None and well.get("adou_notice") and (
                    first.get("score") == self.credit + 600000):
                self.saved = f
            elif self.pick is None or f-self.pick < 64:
                if not well.get("adou"):
                    return "等阿斗拾取提示", 0, 0
                k1 = walk(one, tx, ty, 8)
                if not k1 and first.get("score") is not None and one["mode"] == 2:
                    if self.pick is None:
                        self.pick, self.credit = f, first["score"]
                    k1 = A if (f-self.pick) % 16 < 4 else 0
                return "血赵云已下井，普通孔明拾取阿斗", k1, 0
        k1 = self._cross(f, 1, one)
        return "普通孔明跟进，等井下场景确认", k1, 0

    def underwater(self, f, s, motion):
        well = s.get("well") or {}
        gate = well.get("gate") or {}
        if self.opened is None and gate.get("stage") == "raised":
            self.opened = f
        if self.gate is None and gate.get("stage") in ("partial", "raised"):
            self.gate = f
        if self.inside is None:
            if self.submerged is None:
                self.submerged = f
            if not gate or s.get("pause_combat") or not all(ready(s["players"].get(i)) for i in (1, 2)):
                if f-self.submerged > 360:
                    self.issue = "未确认井下地形或双人状态"
                    return
                if f-self.submerged > 120:
                    return "井下状态不完整，优先向左出井", LEFT, LEFT
                return "确认井下地形", 0, 0
            self.inside = f
            self.before = {(seat, code): self.count(p, code)
                           for seat, p in s["players"].items() for code in SOURCES}
        if self.gate is not None or f-self.inside >= 265:
            return self.collect(f, s, motion)
        return self.outlets(f, well, motion[36], motion[37])

    def outlets(self, f, well, one, two):
        x1, x2 = one["world_x"], two["world_x"]
        if self.right is None:
            right = well.get("right_outlet")
            if not right:
                return "等右出水口", 0, 0
            self.right = right["world_x"]
            self.upper = right["world_y"] + 25
        goal = self.right - 46
        if self.hit is None and x1 <= goal + 2 and one["world_y"] <= self.upper + 2:
            self.hit = f
        if self.hit is None:
            first = LEFT | UP
        else:
            age = f - self.hit
            first = RIGHT if age < 4 else A if 8 <= age < 12 else 0
        if self.brake is None and x2 <= self.right - 107:
            self.brake = f
        second = LEFT | UP if self.brake is None else 0
        if self.sprint is None:
            if (self.hit is None or f-self.hit < 26 or self.brake is None or f-self.brake < 8):
                return "普通孔明转身打右出水口，血赵云站上路", first, second
            self.sprint = f
        # Keep both players moving so the left outlet enters the camera.
        age = f-self.sprint
        first = LEFT if age < 6 else 0 if age < 10 else LEFT if x1 > 662 else 0
        target = well.get("left_outlet")
        if target:
            self.left = target["world_x"]
        if self.stop is None and self.left is not None and x2 <= self.left + 115:
            self.stop = f
        if self.stop is None:
            second = 0 if 4 <= age < 8 else LEFT
        else:
            wait = f-self.stop
            if wait < 16:
                second = 0
            elif x2 > self.left + 86:
                second = LEFT
            else:
                second = A if (wait - 16) % 22 < 4 else 0
        return "血赵云到左出水口，停步击打，等闸门升起", first, second

    @staticmethod
    def count(p, code):
        if code == BLADE:
            return sum(v["count"] for v in p.get("equipment_candidates", ()) if v["id"] == code)
        if code == FAN and p.get("weapon_id_hint") == FAN:
            return 1
        if p.get("inventory_slot_count") is None or not items.capacity(p, code):
            return 0
        return items.quantity(p, code)

    def _receipts(self, f, s):
        for obj in s.get("drops", ()):
            code = obj.get("item_id")
            if code in SOURCES:
                self.chests.setdefault(SOURCES[code], f)
        for seat, p in s["players"].items():
            for code, source in SOURCES.items():
                if (source in self.chests and code not in self.receipts
                        and self.count(p, code) > self.before.get((seat, code), 0)):
                    self.receipts[code] = dict(seat=seat, frame=f)

    def _locate(self, f, s, motion, seat, code, *, stack_water=False):
        actor = motion[35+seat]
        player = s["players"].get(seat)
        if not ready(player) or actor["mode"] != 2 or actor["vertical_offset"]:
            return 0
        x, y = actor["world_x"], actor["world_y"]
        target = next((v for v in s.get("drops", ()) if v.get("item_id") == code
                       and v.get("center_x") is not None and v.get("lane_y") is not None), None)
        if target:
            # B+C hands over the entire stack in a team. A solo player can
            # drink one at a time with D. Never change sides on a missing HUD.
            limit = 2 if stack_water and seat == 1 and set(s["players"]) == {1} else 1
            if code != BLADE and (not items.capacity(player, code)
                                  or code == items.WATER and items.quantity(player, code) >= limit):
                return 0
            if code == FAN and any(v.get("item_id") == BLADE
                                   and v.get("center_x") is not None and v.get("lane_y") is not None
                                   and abs(v["center_x"] - target["center_x"]) < 26
                                   and abs(v["lane_y"] - target["lane_y"]) < 15
                                   for v in s.get("drops", ())):
                return 0
            cam = s["camera"]
            step = walk(actor, target["center_x"] + cam["x"], target["lane_y"] + cam["y"], 7)
            if step:
                return step
        else:
            source = SOURCES[code]
            box = next((b for b in s.get("chests", ()) if b.get("source") == source
                        and b.get("floating") and b.get("position_valid")), None)
            waiting = {FAN: (607, 210), BLADE: (574, 168),
                       items.WATER: (514, 200), BOOK: (450, 192)}[code]
            if not box:
                return walk(actor, *waiting, 6)
            dx = box["world_x"] - x
            lane = max(168, box["world_y"])
            if abs(dx) > (90 if seat == 1 else 115):
                lead = box["world_x"] - (65 if dx > 0 else -60)
                return walk(actor, min(lead, waiting[0]) if dx > 0 else lead, lane, 6)
            if code == BLADE and lane > 168:
                lane = min(200, lane+7)
            if abs(lane-y) > 8:
                return DOWN if lane > y else UP
            if face_left(s, player) != (dx < 0):
                return LEFT if dx < 0 else RIGHT
        if f - self.last_a.get(seat, -100) < 8:
            return 0
        self.last_a[seat] = f
        return A

    def assignments(self, players):
        # Break the drifting boxes before going back for the drops.
        # Bags and the pre-existing bottle decide who can actually collect.
        lower, upper = FAN, BLADE
        if "stream_1" in self.chests and items.WATER not in self.receipts:
            lower = items.WATER
        if "gate" in self.chests or self.gate is None:
            upper = BOOK if BOOK not in self.receipts else BLADE
        if "stream_2" in self.chests and items.WATER not in self.receipts:
            def can_take(seat, reserve):
                p = players.get(seat) or {}
                slots = p.get("inventory_slot_count")
                return (slots is not None and slots < 8-reserve and items.capacity(p, items.WATER)
                        and not items.quantity(p, items.WATER))
            if not can_take(1, int(FAN not in self.receipts)):
                lower = FAN
                if "stream_3" in self.chests and can_take(2, int(BOOK not in self.receipts)):
                    upper = items.WATER
        return lower, upper

    def collect(self, f, s, motion):
        self._receipts(f, s)
        for code, received in list(self.receipts.items()):
            p = s["players"].get(received["seat"])
            if (p and p.get("inventory_slot_count") is not None
                    and self.count(p, code) <= self.before.get((received["seat"], code), 0)):
                del self.receipts[code]
        if self.leave is None and (len(self.receipts) == 4 or f-self.inside > 1180):
            self.leave = f
        if self.leave is not None:
            if f-self.leave > 360:
                self.issue = "未确认出井"
                return
            k = 0 if 4 <= f-self.leave < 8 else LEFT
            return "分别复查装备与物品，沿水路向左出井", k, k
        lower, upper = self.assignments(s["players"])
        k1 = self._locate(f, s, motion, 1, lower) if lower not in self.receipts else 0
        k2 = self._locate(f, s, motion, 2, upper) if upper not in self.receipts else 0
        return "普通孔明顾漂箱，血赵云先顾上箱，分开捡取", k1, k2
