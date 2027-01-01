"""Observed well entry, supply checks and underwater objectives in China 204 N."""
if __package__:
    from . import live_duo_armor as armor, live_items as items, live_pack
    from .live_armory import walk
    from .live_moves import motion_key
    from .live_bridge import spare_caster
    from .reactions import face_left, ready
    from .pgm import A, B, C, D, UP, DOWN, LEFT, RIGHT
else:
    import live_duo_armor as armor
    import live_items as items
    import live_pack
    from live_armory import walk
    from live_moves import motion_key
    from live_bridge import spare_caster
    from reactions import face_left, ready
    from pgm import A, B, C, D, UP, DOWN, LEFT, RIGHT

FAN, BLADE, BOOK = "0x024C", "0x0277", "0x0226"
THROWABLE = ("0x022D", items.FIRE, "0x022A", "0x022C")
SOURCES = {BLADE: "gate", FAN: "stream_1", items.WATER: "stream_2", BOOK: "stream_3"}


def _overlaps(s, obj, other):
    return any(d.get("item_id") == other and d.get("center_x") is not None
               and d.get("lane_y") is not None
               and abs(d["center_x"]-obj["center_x"]) < 26
               and abs(d["lane_y"]-obj["lane_y"]) < 15 for d in s.get("drops", ()))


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

    retry_in_well = False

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

    def wait_for_chest(self, f, s, choice):
        code, quantity = choice
        return (self.seat == 2 and quantity == 1 and self.used.get(code) == 1
                and 0 <= f-self.wait <= 120
                and any(box.get("source") == "stream_3" and box.get("floating")
                        and box.get("position_valid") for box in s.get("chests", ()))
                and not any(obj.get("item_id") == BOOK for obj in s.get("drops", ())))

    def poll(self, f, s, combat, motion, reaction, after_drift=False):
        retry = after_drift and self.retry_in_well and self.fired is None
        if (self.error and not retry) or f < self.wait or (self.seat == 2 and not after_drift):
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
            # Opening the wheel twice in a row can carry the last drifting
            # box past the spear. Finish the box between throws when visible.
            if after_drift and self.wait_for_chest(f, s, candidates[0]):
                return
            # The short gap before the ambush is enough for one quick
            # throw. Hold any longer inventory work until that wave has
            # actually passed, even when a frame shows no enemy sprites.
            wave_clear = (any(v.get("role") == 56 for i, v in combat.items() if 28 <= i <= 34)
                          and all(not v.get("hp") or motion.get(i, {}).get("mode") in (8, 10, 11)
                                  for i, v in combat.items() if 28 <= i <= 34))
            if not after_drift and (self.used or candidates[0][1] > 1) and not wave_clear:
                return
            if retry:
                # The earlier road panel never confirmed a slot. Begin a
                # fresh selection only after the well and bag checks above.
                self.error = None
                self.retry_in_well = False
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
                self.retry_in_well = not after_drift and self.fired is None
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
    # Earlier in-process practice checkpoints predate the single survivor route.
    solo_goals = None
    solo_water_at = None
    last_free_fan = None
    rim_bolt = None
    clear_jump = None
    rejoining = False
    returning_to_lip = False
    kept_armor = None
    blade_at = None

    def __init__(self):
        self.rim_seen = self.strike = self.wait = self.submerged = None
        self.cover = self.evade = None
        self.cart_guard = None
        self.catch_up = False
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
        self.gear_seen = {}
        self.armour_stop = None
        self.stacked_gear = False
        self.fan_upgrade = None
        self.loaded_gear = False

    def _missing(self):
        expected = self.solo_goals if self.solo_goals is not None else SOURCES
        missing = set(expected) - set(self.receipts)
        if self.kept_armor:
            missing.discard(BLADE)
        return missing

    def report(self):
        return dict(well_guard_at=self.cover, well_rim_at=self.rim_seen, well_jump_at=self.jump.copy(),
                    well_descent_at=self.descended.copy(), well_inside_at=self.inside,
                    well_gate_at=self.opened, well_chests=self.chests.copy(), well_received=self.receipts.copy(),
                    well_gear_on_entry=self.loaded_gear, well_kept_armor=self.kept_armor,
                    well_missing=([] if self.loaded_gear else sorted(self._missing()))
                    if self.leave is not None else None,
                    well_outside_at=self.outside, well_issue=self.issue,
                    fan_equipped_at=self.fan_upgrade.swapped if self.fan_upgrade else None,
                    sword_removed_at=self.fan_upgrade.discarded if self.fan_upgrade else None,
                    fan_issue=self.fan_upgrade.failure if self.fan_upgrade else None)

    def survivor(self, f, s, combat, motion):
        """A fallen partner cannot stand at the second outlet. Follow the drifting boxes."""
        players = s.get("players") or {}
        p = players.get(2)
        actor, feet = combat.get(37, {}), motion.get(37, {})
        if (self.outside is not None or s.get("chapter") != 3 or set(players) != {2}
                or not p or p.get("character_id") != 11 or p.get("form_hint")
                or not p.get("lives_with_current") or actor.get("role") != 13
                or actor.get("form") != 13 or not actor.get("hp")
                or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
                or any(s.get(k) for k in ("transition", "prompt", "position_suspended",
                                           "pause_combat", "boss", "second_boss"))):
            return
        if s.get("phase_byte") == 1 and self.solo_goals is not None:
            if ready(p):
                self.outside = f
            return
        if (s.get("phase_byte") != 5 or s.get("section_signal") not in (2, 3, 4)
                or p.get("open_panel") or any(type(feet.get(k)) is not int
                    for k in ("world_x", "world_y", "mode", "vertical_offset"))
                or not all(type((s.get("camera") or {}).get(k)) is int for k in ("x", "y"))):
            return
        if self.submerged is None:
            self.submerged = f
        slots = p.get("inventory_slot_count")
        known = (type(slots) is int and 0 <= slots <= 8 and p.get("item_candidates") is not None
                 and len(p["item_candidates"]) + len(p.get("spent_seals", ())) == slots)
        if self.solo_goals is None and ready(p) and known:
            # solo_well uses this class for the pickup mechanic as well.
            if __package__:
                from .solo_well import objectives
            else:
                from solo_well import objectives
            self.inside = f
            self.before = {(2, code): self.count(p, code) for code in SOURCES}
            self.solo_goals = objectives(p, inside=True)
        seconds = s.get("timer_hint")
        if (self.leave is None and (f-self.submerged >= 1100 or type(seconds) is int and seconds <= 8
                or self.solo_goals is None and f-self.submerged >= 155)):
            self.leave = f
            if self.solo_goals is None:
                self.solo_goals = ()
                self.issue = "未核实背包，保留出井时间"
        if self.solo_goals is None:
            return "核对血赵云井底背包", 0, 0
        if known:
            self._receipts(f, s)
        missing = [code for code in self.solo_goals if code not in self.receipts]
        if self.leave is None and not missing:
            self.leave = f
        if self.leave is not None:
            return "血赵云从左侧出井", 0, 0 if 4 <= f-self.leave < 8 else LEFT
        if not known:
            return "等待井底物品栏恢复", 0, 0
        code = next((k for k in missing if SOURCES[k] not in self.chests), missing[0])
        key = self._locate(f, s, motion, 2, code, stack_water=True)
        if (code == items.WATER and key == A and items.quantity(p, code) == 1
                and any(v.get("item_id") == code and v.get("center_x") is not None
                        and v.get("lane_y") is not None for v in s.get("drops", ()))):
            self.solo_water_at = f
        return "血赵云开漂箱，核对" + live_pack.NAMES[code], 0, key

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
        if phase == 5:
            # Scrolling into the well and the section counter are separate.
            # Do not surrender the two outlets to ordinary chest logic while
            # the counter is still catching up. A lone survivor uses survivor().
            section = s.get("section_signal")
            # A delayed pair can still be walking out when the counter ticks
            # over. Only continue a confirmed descent, never start one here.
            if ((section in (2, 3, 4) or (self.inside is not None and section == 5))
                    and all(combat.get(j, {}).get("hp") and combat[j].get("form") == role
                            for j, role in ((36, 5), (37, 13)))
                    and (s.get("section_signal") == 4 or (s.get("well") or {}).get("gate")
                         or self.inside is not None)):
                return self.underwater(f, s, motion, combat)
            return
        if s.get("section_signal") != 4:
            return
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
                    # With the upper cart countered, Adou can leave while all three guards still live.
                    or not 1 <= len(guards) <= (3 if getattr(self, "paired_dash", False) else 2)
                    or not any(p.get("mode") not in (None, 1, 10) and combat[i]["hp"] < 50
                               for i, p in guards.items())):
                return
            self.cover = f
            self.child = kid["world_x"], kid["world_y"]
            self.edge, self.lane = rim["world_x"]-91, rim["world_y"]-12
            # Decide once. Reclassifying a lagging partner as an anchor
            # halfway through the approach strands Zhao Yun at the scroll limit.
            self.catch_up = self.edge - one["world_x"] > 120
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
        # Below the rim the passage bends past its entrance. Walk back
        # towards the lip instead of pinning the runner at the far right.
        if (two["mode"] == 2 and not two["vertical_offset"]
                and tx >= self.edge-8 and ty > self.lane+5):
            k2 = LEFT | UP if tx > self.edge else UP
        # When Kongming is already drawing the pursuers onto a separate
        # lane, jumping at every feint resets Zhao Yun's approach to the lip.
        # Do not spend a last life. With a reserve, break an incoming hit
        # as the grounded runner jumps, before the guards can leave the well.
        first, second = (s["players"].get(i) or {} for i in (1, 2))
        if (self.wait is not None and f-self.wait >= 175 and self.guarding
                and self.catch_up and 8 < combat[36]["hp"] <= 16
                and first.get("lives_with_current") == 2 and second.get("lives_with_current") == 1
                and ready(first) and ready(second) and one["mode"] == 2 and not one["vertical_offset"]
                and not s.get("position_suspended") and (self.evade is None or f-self.evade >= 64)
                and any(t.get("mode") == 3 and 0 < x-t["world_x"] < 144
                        and abs(t["world_y"]-y) <= 19 for t in guards.values())):
            self.evade = self.clear_jump = f
        if self.clear_jump is not None and 0 <= f-self.clear_jump < 4:
            return "普通孔明解围，血赵云趁守兵出手从井沿起跳", A | B, RIGHT | B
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
        # The arrow can appear only *after* the first descent. When the
        # runner has been grounded at the lip for about four seconds, try
        # the gap once instead of waiting for another enemy swing. Walking
        # off the lip, getting hit or jumping restarts the grounded wait.
        if (self.wait is not None and f-self.wait >= 245 and ready(s["players"].get(2))
                and not s.get("position_suspended")):
            if self.evade is None or f-self.evade > 64:
                self.evade = f
            if f-self.evade < 4:
                k2 = RIGHT | B
        if one["mode"] == 2 and not one["vertical_offset"]:
            gap = self.edge - x
            if self.catch_up and y < self.lane + 19 and self._crowded(x, y, combat, motion):
                return "保留井口守兵，普通孔明向下避开追兵，给血赵云让出井沿", DOWN, k2
            if gap > (72 if self.catch_up else 120):
                return "普通孔明先跟上井沿，避免拖住血赵云的画面", RIGHT, k2
        return "保留井口守兵，普通孔明挡左侧，血赵云避开同线追击", k1, k2

    @staticmethod
    def _crowded(x, y, combat, motion):
        for slot, actor in combat.items():
            if not (28 <= slot <= 35 and actor.get("hp") and actor.get("role") in (56, 58, 59, 60)):
                continue
            enemy = motion.get(slot, {})
            if (enemy.get("mode") not in (2, 3) or enemy.get("world_x") is None
                    or enemy.get("world_y") is None or abs(enemy["world_y"] - y) > 19):
                continue
            if abs(enemy["world_x"] - x) < (144 if enemy["mode"] == 3 else 88):
                return True
        return False

    def align_runner(self, s, combat, motion):
        """The path below the well narrows before the child scrolls into view."""
        # The room's rim exists before its sprite is on camera. Use its
        # world position only to line up. at_rim() still gates the jump.
        rim = (s.get("well") or {}).get("rim") or {}
        if (self.cover is not None or self.rim_seen is not None or self.inside is not None
                or self.issue or (s.get("chapter"), s.get("phase_byte"), s.get("section_signal")) != (3, 1, 4)
                or (rim.get("world_x"), rim.get("world_y")) != (1962, 180)
                or any(s.get(k) for k in ("boss", "second_boss", "prompt", "transition",
                                          "pause_combat", "position_suspended"))
                or set(s.get("players") or {}) != {1, 2}):
            return False
        p, hero = s["players"][2], motion.get(37, {})
        if (not ready(p) or p.get("character_id") != 11 or p.get("lives_with_current") != 1
                or s["players"][1].get("lives_with_current") != 1
                or not 0 < (combat.get(37, {}).get("hp") or 0) <= 8
                or not combat.get(36, {}).get("hp") or hero.get("mode") != 2 or hero.get("vertical_offset") != 0
                or any(combat[i].get("role") != role or combat[i].get("form") != role
                       for i, role in ((36, 5), (37, 13)))
                or type(hero.get("world_x")) is not int or type(hero.get("world_y")) is not int):
            return False
        return (rim["world_x"]-230 <= hero["world_x"] <= rim["world_x"]-68
                and hero["world_y"] > rim["world_y"]-12)

    def screen_cart(self, f, s, combat, motion, reason):
        """Keep the wounded last spear on the ground when a jump would land in the next cart."""
        if (s.get("chapter") != 3 or s.get("phase_byte") != 1 or s.get("section_signal") not in (1, 2, 3)
                or self.rim_seen is not None or self.inside is not None
                or any(s.get(k) for k in ("well", "prompt", "transition", "boss", "second_boss",
                                          "pause_combat", "position_suspended"))):
            return
        players = s.get("players") or {}
        p, hero = players.get(2) or {}, motion.get(37, {})
        if (set(players) != {1, 2} or not ready(p) or p.get("character_id") != 11
                or p.get("lives_with_current") != 1 or p.get("weapon_id_hint") != "0x0243"
                or not 0 < (combat.get(37, {}).get("hp") or 0) <= 24
                or players[1].get("lives_with_current") != 2
                or any(combat.get(i, {}).get("role") != role or combat[i].get("form") != role
                       for i, role in ((36, 5), (37, 13)))
                or hero.get("mode") != 2 or hero.get("vertical_offset") != 0
                or type(p.get("center_x")) is not int or type(hero.get("world_y")) is not int):
            return
        if self.cart_guard is not None:
            age = f - self.cart_guard
            if 0 <= age < 22:
                return RIGHT | C
            if age < 132:
                return
        elif (combat[36].get("hp") or 0) <= 24:
            return
        if reason not in ("冲车逼近，原地起跳", "先松开方向，避免误出耗气招"):
            return
        for cart in s.get("road_carts", ()):
            rect = cart.get("xywh") or ()
            if (not cart.get("position_valid") or len(rect) != 4 or type(rect[0]) is not int
                    or type(cart.get("world_y")) is not int or rect[2] not in (192, 288)
                    or (rect[2] == 192 and reason != "冲车逼近，原地起跳")):
                continue
            if (-48 <= rect[0]-p["center_x"] <= 160 and abs(cart["world_y"]-hero["world_y"]) <= 38):
                self.cart_guard = f
                return RIGHT | C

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
            # Below the well the path extends to the right. Walk back to the
            # opening before steering up, just as during the guard approach.
            if seat == 2 and y > self.lane + 5:
                if x > self.edge + 8:
                    self.returning_to_lip = True
                if self.returning_to_lip and x >= self.edge - 8:
                    return LEFT | UP if x > self.edge else UP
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
            # A grounded wait can start before the actual room cue. Allow
            # the opening animation to finish before the first jumping input.
            locked = (self.cover is not None and self.rim_seen is not None
                      and f - self.rim_seen < (220 if urgent else 60))
            if (locked or f-self.wait < (175 if urgent else 182)
                    or (self.cover is None and self.strike is None)):
                return RIGHT
        if seat not in self.jump:
            self.jump[seat] = f
        elif f-self.jump[seat] >= 85 and seat not in self.retry:
            self.retry[seat] = f
        return RIGHT | (B if f-self.retry.get(seat, self.jump[seat]) < 4 else 0)

    def _shield_child(self, one, combat, motion, urgent):
        """Stand between the pursuers and the runner until descent is confirmed."""
        if one["mode"] != 2 or one["vertical_offset"]:
            return False
        x, y = one["world_x"], one["world_y"]
        tx, ty = self.child
        # A block can push Kongming just outside the pickup margin. Keep
        # covering the runner instead of turning back into a second hit.
        # Preserve the existing close stance when even a single hit is fatal.
        if abs(tx-x) > (7 if urgent else 18) or abs(ty-y) > (7 if urgent else 8):
            return False
        for n in range(28, 36):
            guard, body = combat.get(n, {}), motion.get(n, {})
            gx, gy = body.get("world_x"), body.get("world_y")
            if (guard.get("role") not in (59, 60) or not guard.get("hp")
                    or type(gx) is not int or gx >= x):
                continue
            if urgent or (body.get("mode") in (2, 3) and x-gx <= 250
                          and type(gy) is int and abs(gy-y) <= 28):
                return True
        return False

    def _cover_bolt(self, f, s, combat, motion):
        """Cut off two same-lane pursuers before a jump can break a low guard."""
        caster, runner = (s["players"].get(i) for i in (1, 2))
        one, two = motion[36], motion[37]
        fallback = self.cover is None
        if fallback and (self.strike is None or f-self.strike < 40):
            return
        lives = 1 if fallback else 2
        if (self.wait is None or self.descended or self.jump or not ready(caster) or not ready(runner)
                or one.get("mode") != 2 or one.get("vertical_offset")
                or two.get("mode") != 2 or two.get("vertical_offset")
                or two["world_x"] < self.edge-2 or two["world_y"] > self.lane+4
                or caster.get("lives_with_current") != lives or runner.get("lives_with_current") != lives
                or combat.get(36, {}).get("form") != 5 or combat.get(37, {}).get("form") != 13
                or not combat[37].get("hp") or s.get("pause_combat") or s.get("position_suspended")):
            return
        bars = caster.get("gauge_full")
        hp = combat[36].get("hp")
        if bars not in (2, 3, 4, 5) or not 0 < (hp or 0) <= (36 if fallback else 8):
            return
        count = 0
        for slot in range(28, 36):
            foe, body = combat.get(slot, {}), motion.get(slot, {})
            x, y = body.get("world_x"), body.get("world_y")
            if (foe.get("role") in (56, 58, 59, 60) and foe.get("hp") and body.get("mode") in (2, 3)
                    and type(x) is int and type(y) is int and body.get("vertical_offset") == 0
                    and 0 < one["world_x"] - x <= 180 and abs(one["world_y"] - y) <= 24):
                count += 1
        if count < 2:
            return
        if self.rim_bolt is None:
            left = face_left(s, caster) if s.get("sprites") else None
            if left is None:
                return
            start, side = f, LEFT if left else RIGHT
        else:
            start, last, side, before = self.rim_bolt
            if last != f-1 or before != (hp, bars):
                return
        key = motion_key("46B", side, f-start)
        if key is not None:
            self.rim_bolt = start, f, side, (hp, bars)
        return key

    def surface(self, f, s, combat, motion, reaction):
        one, two = motion[36], motion[37]
        first = s["players"].get(1) or {}
        # A lost life is not necessarily a lost seat. Keep the ready
        # runner on the lip while the caster with a spare life respawns.
        if (not self.descended and self.cover is not None and self.wait is not None
                and f-self.rim_seen < 530 and combat.get(36, {}).get("hp") == 0
                and combat.get(37, {}).get("form") == 13 and combat[37].get("hp")):
            runner = s["players"].get(2) or {}
            if (not self.rejoining and first.get("lives_with_current") == 2
                    and first.get("character_id") == 5 and runner.get("character_id") == 11
                    and ready(runner) and two["mode"] == 2 and not two["vertical_offset"]
                    and two["world_x"] >= self.edge-2 and two["world_y"] <= self.lane+4):
                self.rejoining = True
            if self.rejoining:
                return "普通孔明还有备用命，血赵云先下井等队友", 0, self._cross(f, 2, two)
        if not self.descended and (f - self.rim_seen >= 530 or
                                   any(not combat.get(i, {}).get("hp") for i in (36, 37))):
            self.issue = "未确认血赵云越过井沿，交回地面行动"
            return
        if f-self.rim_seen > 950:
            self.issue = "未确认进入井下"
            return
        urgent = 0 < (combat.get(36, {}).get("hp") or 0) <= 8
        # The spear is already waiting on the lip. If the remaining rescuer
        # still has a spare life, keep the approaching archer busy and go on
        # the first open window instead of waiting beside him for another hit.
        early = (urgent and self.cart_guard is not None and self.cover is not None
                 and first.get("lives_with_current") == 2 and (s["players"].get(2) or {}).get("lives_with_current") == 1
                 and 0 < (combat.get(37, {}).get("hp") or 0) <= 24 and self.wait is not None
                 and self.rim_seen-self.wait >= 182 and self.strike is None)
        if early and f-self.rim_seen < 64 and 2 not in self.jump and two.get("mode") == 2:
            k2 = RIGHT
        else:
            k2 = self._cross(f, 2, two, urgent=urgent and not early)
        visible = {e.get("slot") for e in s.get("enemies", ())}
        x, y = one["world_x"], one["world_y"]
        tx, ty = self.child
        if 2 not in self.descended:
            if self.cover is not None:
                if urgent and not early:
                    key = self._cover_bolt(f, s, combat, motion)
                    if key is not None:
                        return "普通孔明用落雷术截住同线追兵，血赵云在井沿等起跳", key, k2
                if (early and one["mode"] == 2 and not one["vertical_offset"] and f-self.rim_seen < 170
                        and abs(x-tx) <= 65 and abs(y-ty) <= 45):
                    k1 = LEFT | A if (f-self.rim_seen) % 10 < 4 else 0
                    return "普通孔明在阿斗附近迎击追兵，血赵云从井沿起跳", k1, k2
                k1 = walk(one, tx, ty, 7)
                if self._shield_child(one, combat, motion, urgent):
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
                if age >= 40:
                    key = self._cover_bolt(f, s, combat, motion)
                    if key is not None:
                        return "普通孔明出招后用落雷术截住同线追兵，血赵云先下井", key, k2
                if age < 40:
                    k1 = DOWN if age < 4 else DOWN | LEFT if age < 8 else LEFT | A if age < 12 else 0
                elif age < 55:
                    k1 = reaction.get(1, 0)
                # A second arrow can stun the rescuer until both guards
                # arrive. Cover the child even with half a bar remaining.
                elif (first.get("lives_with_current") == 1
                      and (s["players"].get(2) or {}).get("lives_with_current") == 1
                      and 0 < (combat.get(36, {}).get("hp") or 0) <= 60
                      and self._shield_child(one, combat, motion, urgent)):
                    return "普通孔明出招后在阿斗身边格挡，等血赵云先下井", LEFT | C, k2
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
        # After the rescue, a jumping guard can reach the hero before the
        # diagonal walk has cleared his lane. Gain depth first, then cross.
        if (urgent and self.saved is not None and 0 <= f-self.saved < 45
                and self.cover is not None and 1 not in self.descended
                and one["mode"] == 2 and not one["vertical_offset"] and x < self.edge-2):
            for slot in range(28, 36):
                enemy, body = combat.get(slot, {}), motion.get(slot, {})
                dx, dy = body.get("world_x"), body.get("world_y")
                if (enemy.get("role") == 60 and enemy.get("hp") and body.get("mode") == 3
                        and -125 <= (body.get("vertical_offset") or 0) < 0
                        and type(dx) is int and type(dy) is int
                        and 0 < x-dx <= 218 and 0 <= dy-y <= 26):
                    return "确认阿斗得分，普通孔明向上避开井边跳击", UP, 0
        k1 = self._cross(f, 1, one)
        return "普通孔明跟进，等井下场景确认", k1, 0

    def underwater(self, f, s, motion, combat=None):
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
            return self.collect(f, s, motion, combat)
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
            return int(armor.worn(p) == BLADE)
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

    def _separate_fan(self, f, s, actor, target):
        """Both wear better armor. Reach the fan from the side away from the armor."""
        cam = s["camera"]
        for d in s.get("drops", ()):
            if (d.get("item_id") == BLADE and d.get("center_x") is not None
                    and d.get("lane_y") is not None):
                self.blade_at = f, d["center_x"] + cam["x"], d["lane_y"] + cam["y"]
        if not target or not self.blade_at or f - self.blade_at[0] > 8:
            return None
        _, bx, by = self.blade_at
        tx, ty = target["center_x"] + cam["x"], target["lane_y"] + cam["y"]
        if abs(tx-bx) >= 26 or abs(ty-by) >= 15:
            return None
        if not items.capacity(s["players"][1], FAN):
            return 0
        x, y = actor["world_x"], actor["world_y"]
        # Two lanes apart leaves only a narrow band where A takes the fan.
        # At armor y188 and fan y190 the tested pickup line was y198.
        tight = 2 <= abs(ty-by) < 6
        if (abs(tx-x) <= 15 and abs(ty-y) <= 9
                and (abs(bx-x) >= 22 or abs(by-y) >= (10 if tight else 14))):
            if f - self.last_a.get(1, -100) < 20:
                return 0
            self.last_a[1] = f
            return A
        if abs(ty-by) >= 2:
            return walk(actor, tx, ty + (8 if ty > by else -8), 0 if tight else 2)
        if abs(tx-bx) >= 8:
            return walk(actor, tx + (14 if tx > bx else -14), ty, 2)
        return 0

    def _locate(self, f, s, motion, seat, code, *, stack_water=False):
        actor = motion[35+seat]
        player = s["players"].get(seat)
        if not ready(player) or actor["mode"] != 2 or actor["vertical_offset"]:
            return 0
        x, y = actor["world_x"], actor["world_y"]
        target = next((v for v in s.get("drops", ()) if v.get("item_id") == code
                       and v.get("center_x") is not None and v.get("lane_y") is not None), None)
        both = set(s["players"]) == {1, 2}
        if code == FAN and not items.weapon_room(player, code, first=True):
            return 0
        # Opening the upper chest and actually taking its armor are distinct.
        if code == BLADE and target and not armor.improves(player, BLADE):
            return 0
        if self.kept_armor and both and seat == 1 and code == FAN:
            key = self._separate_fan(f, s, actor, target)
            if key is not None:
                return key
        if (both and (seat, code) in ((1, FAN), (2, BLADE))
                and BOOK in self.receipts and items.WATER in self.receipts):
            # Both rewards can blink before they disappear. When the armour
            # covers the fan, keep the collector on the way to the last seen
            # position for a few frames. Only a fresh sighting can press A.
            if target and _overlaps(s, target, BLADE if code == FAN else FAN):
                self.pile_at = f
                if not hasattr(self, "pile"):
                    self.pile = {}
            if hasattr(self, "pile"):
                if target:
                    self.pile[seat] = (f, target["center_x"] + s["camera"]["x"],
                                       target["lane_y"] + s["camera"]["y"])
                if code == FAN and BLADE not in self.receipts and 0 <= f-self.pile_at <= 8:
                    return 0
                if not target and seat in self.pile and not self.stacked_gear:
                    seen, tx, ty = self.pile[seat]
                    if 0 < f-seen <= 8 and (code != FAN or items.capacity(player, FAN)):
                        return walk(actor, tx, ty, 7)
        if (code == BLADE and seat == 2 and both and target and not self.stacked_gear
                and BOOK in self.receipts and items.WATER in self.receipts):
            dx = target["center_x"] + s["camera"]["x"] - x
            dy = target["lane_y"] + s["camera"]["y"] - y
            if 7 < abs(dx) <= 18 and abs(dy) <= 10 and _overlaps(s, target, FAN):
                prev = self.armour_stop
                since = (prev[1] if prev and 0 < f-prev[0] < 8 and (x, y) == prev[2:] else f)
                self.armour_stop = f, since, x, y
                self.stacked_gear = f-since >= 6
        gear = both and self.stacked_gear and code in (FAN, BLADE)
        if target:
            # B+C hands over the entire stack in a team. A solo player can
            # drink one at a time with D. Never change sides on a missing HUD.
            limit = 2 if stack_water and set(s["players"]) == {seat} else 1
            if code != BLADE and (not items.capacity(player, code)
                                  or code == items.WATER and items.quantity(player, code) >= limit):
                return 0
            if gear:
                self.gear_seen[seat, code] = f
            if code == FAN and _overlaps(s, target, BLADE):
                return 0
            cam = s["camera"]
            tx, ty = target["center_x"] + cam["x"], target["lane_y"] + cam["y"]
            if (both and seat == 1 and code == FAN and (BLADE in self.receipts or self.kept_armor)
                    and BOOK in self.receipts and items.WATER not in self.receipts):
                self.last_free_fan = f, tx, ty
            # A wall can stop the spear user 15 units short. Once the
            # water and book are banked, reach from the same lane. Do not
            # walk the fan collector into the overlapping armour.
            reachable = gear and abs(tx-x) <= 18 and abs(ty-y) <= 10
            if not reachable:
                step = walk(actor, tx, ty, 7)
                if step:
                    return step
        else:
            if gear and f-self.gear_seen.get((seat, code), -100) < 8:
                return 0  # Let a blinking drop reappear before changing direction.
            if (both and seat == 1 and code == FAN and self.last_free_fan
                    and (BLADE in self.receipts or self.kept_armor) and BOOK in self.receipts
                    and items.WATER not in self.receipts and items.capacity(player, FAN)):
                # A blinking fan can alternate with the empty-box waypoint.
                # Follow its last world position briefly, but never pick blind.
                seen, tx, ty = self.last_free_fan
                if 0 < f - seen <= 8:
                    return walk(actor, tx, ty, 7)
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

    def book_to_first(self, players):
        """Keep Zhao Yun's consumables if Kongming can take all three items."""
        if set(players) != {1, 2} or "stream_2" not in self.chests or BOOK in self.receipts:
            return False
        one, two = players[1], players[2]
        if (one.get("character_id") != 5 or two.get("character_id") != 11
                or two.get("inventory_slot_count") != 8 or type(one.get("inventory_slot_count")) is not int
                or any(p.get("item_candidates") is None or p.get("form_hint")
                       or p["inventory_slot_count"] != len(p["item_candidates"]) + len(p.get("spent_seals", ()))
                       or items.quantity(p, BOOK) for p in (one, two))):
            return False
        reserve = int(not self.count(one, FAN)) + int(not self.count(one, items.WATER))
        return one["inventory_slot_count"] + reserve < 8 and items.capacity(one, BOOK)

    def _share_last_slot(self, players):
        """A second bottle belongs in the spear user's last slot, before the book."""
        if (set(players) != {1, 2} or "stream_3" not in self.chests
                or self.receipts.get(FAN, {}).get("seat") != 1
                or items.WATER in self.receipts or BOOK in self.receipts):
            return False
        one, two = players[1], players[2]
        if (one.get("character_id") != 5 or two.get("character_id") != 11
                or two.get("inventory_slot_count") != 7
                or any(p.get("form_hint") or p.get("item_candidates") is None
                       or p.get("inventory_slot_count") != len(live_pack.Upgrade.bag(p))
                       or items.quantity(p, BOOK) for p in players.values())):
            return False
        return (items.quantity(one, items.WATER) == 1 and not items.quantity(two, items.WATER)
                and items.capacity(one, BOOK) and items.capacity(two, items.WATER))

    def _blocked_book(self, players):
        """A full pair can still wear the armor and free one slot with the fan."""
        if (set(players) != {1, 2} or "stream_3" not in self.chests
                or self.receipts.get(FAN, {}).get("seat") != 1
                or self.receipts.get(items.WATER, {}).get("seat") != 1 or BOOK in self.receipts
                or any(p.get("inventory_slot_count") != 8 or p.get("item_candidates") is None
                       or len(live_pack.Upgrade.bag(p)) != 8 or p.get("form_hint")
                       or items.quantity(p, BOOK) or items.quantity(p, items.WATER) != 1
                       for p in players.values())):
            return False
        one, two = players[1], players[2]
        return (one.get("character_id") == 5 and two.get("character_id") == 11
                and one.get("weapon_id_hint") == "0x0248" and self.count(one, FAN) == 1
                and not any(items.quantity(two, code) in (1, 2) for code in ("0x022D", "0x022A"))
                and live_pack.replaceable(5, "0x0248", FAN))

    def assignments(self, players):
        # Break the drifting boxes before going back for the drops.
        # Bags and the pre-existing bottle decide who can actually collect.
        if self._share_last_slot(players):
            return BOOK, items.WATER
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
        if ("stream_3" in self.chests and FAN in self.receipts and items.WATER in self.receipts
                and self.book_to_first(players)):
            return BOOK, BLADE
        if (upper == BOOK and BLADE not in self.receipts and not self.kept_armor
                and self._blocked_book(players)):
            # Armor equips directly. Taking it before the weapon wheel opens
            # leaves enough time to collect both drops.
            upper = BLADE
        return lower, upper

    def changing_fan(self):
        return bool(self.fan_upgrade and not self.fan_upgrade.done and not self.fan_upgrade.failure)

    def refill_window(self, f, wheel):
        """Offer one self-use after verified pickups, even if Kongming keeps his sword."""
        if (self.leave is None or f <= self.leave or self.outside is not None or self.issue
                or self.opened is None or (not self.loaded_gear and self._missing())
                or self.fan_upgrade is not None and self.fan_upgrade.done is None):
            return False
        attempt = wheel.active or wheel.pending
        if attempt is None:
            return f == self.leave + 1
        aim = attempt.aim
        return (attempt.start > self.leave and aim.seat == 2 and aim.code == items.WATER
                and not aim.give)

    def _full_load(self, s):
        # A practice restore can already contain all four items. Read the
        # inventory without inventing pickup timestamps for that case.
        players = s.get("players", {})
        if (set(players) != {1, 2} or self.opened is None or s.get("phase_byte") != 5
                or s.get("enemies") or s.get("chests") or s.get("pause_combat")
                # Armor shed by 2P on taking the upper chest can still be
                # visible. It must not mask completion of the four pickups.
                or any(d.get("kind") != "equipment" or (d.get("item_id") == BLADE and not self.kept_armor)
                       for d in s.get("drops", ()))
                or not all(ready(p) and p.get("panel_closed") and not p.get("form_hint")
                           for p in players.values())):
            return False
        one, two = players[1], players[2]
        return (one.get("character_id") == 5 and two.get("character_id") == 11
                and self.count(one, FAN) == 1 and self._armor_ready(players)
                and any(self.count(p, BOOK) >= 1 for p in players.values())
                and any(self.count(p, items.WATER) == 1 for p in players.values()))

    def _fan_ready(self, s, combat=None):
        players = s["players"]
        one = players[1]
        if one.get("weapon_id_hint") != "0x0248":
            return False
        if one.get("inventory_slot_count") == 8 and (
                all((p.get("lives_with_current") or 0) >= 2 for p in players.values())
                or (not self._missing() and spare_caster(players, combat))):
            return True
        # Last lives do not forbid a safe swap. Require a live collection
        # window, not just a bag found after restoring an unknown room.
        timer = s.get("timer_hint")
        return (type(timer) is int and timer >= 15 and not self._missing()
                and all(source in self.chests for source in SOURCES.values())
                and not any(s.get(k) for k in ("boss", "second_boss", "prompt", "transition"))
                and all((combat or {}).get(i + 35, {}).get("form") == role
                        and combat[i + 35].get("role") == role and (combat[i + 35].get("hp") or 0) > 0
                        and self.count(players[i], items.WATER) == 1 for i, role in ((1, 5), (2, 13)))
                and live_pack.replaceable(5, "0x0248", FAN))

    def _slot_for_water(self, f, s):
        """Equip the fan to save a second bottle without stacking or throwing supplies."""
        return self._slot_for_supply(f, s, items.WATER)

    def _slot_for_supply(self, f, s, code):
        players = s.get("players", {})
        if (set(players) != {1, 2} or self.inside is None or self.opened is None
                or f - self.inside > 1040 or s.get("phase_byte") != 5
                or any(s.get(k) for k in ("transition", "prompt", "pause_combat", "enemies",
                                          "boss", "second_boss", "chests"))
                or code not in (items.WATER, BOOK) or self._missing() != {code}
                or not any(t.get("item_id") == code for t in s.get("drops", ()))
                or not all(ready(p) and p.get("panel_closed") and not p.get("form_hint")
                           and p.get("item_candidates") is not None
                           and p.get("inventory_slot_count") == len(live_pack.Upgrade.bag(p))
                           for p in players.values())):
            return False
        one, two = players[1], players[2]
        if code == BOOK:
            return self._blocked_book(players) and self._armor_ready(players)
        return (one.get("character_id") == 5 and two.get("character_id") == 11
                and one.get("weapon_id_hint") == "0x0248" and one.get("inventory_slot_count") == 8
                and self.count(one, FAN) == 1 and self._armor_ready(players)
                and any(self.count(p, BOOK) for p in players.values())
                and not items.quantity(one, items.WATER) and items.quantity(two, items.WATER) == 1
                and live_pack.replaceable(5, "0x0248", FAN))

    def _armor_ready(self, players):
        return (any(self.count(p, BLADE) == 1 for p in players.values())
                or bool(self.kept_armor and all(armor.worn(players[i]) == code
                                                for i, code in self.kept_armor.items())))

    def _blade_owner(self, players):
        """Keep stronger armor and account for the skipped chest separately."""
        if self.leave is not None:
            return None
        self.kept_armor = None
        if set(players) != {1, 2} or BLADE in self.receipts:
            return None
        decisions = {i: armor.improves(p, BLADE) for i, p in players.items()}
        if all(value is False for value in decisions.values()):
            self.kept_armor = {i: armor.worn(p) for i, p in players.items()}
        # Let the spear user take the upper lane unless the caster alone
        # is unarmored or only the caster benefits from the change.
        for seat in (2, 1):
            if decisions[seat] and not armor.worn(players[seat]):
                return seat
        return next((i for i in (2, 1) if decisions[i]), None)

    def collect(self, f, s, motion, combat=None):
        self._receipts(f, s)
        for code, received in list(self.receipts.items()):
            p = s["players"].get(received["seat"])
            if (p and p.get("inventory_slot_count") is not None
                    and self.count(p, code) <= self.before.get((received["seat"], code), 0)):
                del self.receipts[code]
        blade_owner = self._blade_owner(s["players"])
        if (self.leave is None and self.fan_upgrade is None
                and (self._slot_for_water(f, s) or self._slot_for_supply(f, s, BOOK))):
            # Let the other seat finish the two pickups first. Opening the
            # wheel earlier can carry the book or the armor out of reach.
            self.fan_upgrade = live_pack.Upgrade(f, 1, s["players"][1])
        if self.leave is None and self.fan_upgrade is None and self._full_load(s):
            if f == self.inside:
                self.loaded_gear = True
            if self._fan_ready(s, combat):
                self.fan_upgrade = live_pack.Upgrade(f, 1, s["players"][1])
            elif self.loaded_gear:
                self.leave = f
        if self.changing_fan():
            key = self.fan_upgrade.poll(f, s)
            if self.changing_fan():
                return self.fan_upgrade.note, key, 0
            if self.fan_upgrade.failure or self.loaded_gear or not self._missing():
                self.leave = f
        # The verified swap takes 141 frames. Allow a short return to the
        # bottle after a late pickup, within a hard limit for the whole room.
        deadline = 1180
        if (self.fan_upgrade and self.fan_upgrade.done and items.WATER not in self.receipts
                and not self.fan_upgrade.failure):
            deadline = max(deadline, min(1260, self.fan_upgrade.done - self.inside + 80))
        if self.leave is None and (not self._missing() or f-self.inside > deadline):
            self.leave = f
        if self.leave is not None:
            if f-self.leave > 360:
                self.issue = "未确认出井"
                return
            k = 0 if 4 <= f-self.leave < 8 else LEFT
            return "分别复查装备与物品，沿水路向左出井", k, k
        lower, upper = self.assignments(s["players"])
        # With two last lives, the book carrier may still be clearing a
        # full bag upstream. Let the unarmoured caster take the nearby armour.
        first, second = (s["players"].get(i) or {} for i in (1, 2))
        if (upper == BOOK and "stream_3" in self.chests and set(self.receipts) == {FAN, items.WATER}
                and all(t.get("seat") == 1 for t in self.receipts.values())
                and first.get("lives_with_current") == second.get("lives_with_current") == 1
                and armor.worn(first) == "" and second.get("inventory_slot_count") == 8
                and s.get("camera") and not s.get("pause_combat")):
            one, two = motion[36], motion[37]
            if (one["world_x"]-two["world_x"] > 176 and any(
                    o.get("item_id") == BLADE and o.get("center_x") is not None and o.get("lane_y") is not None
                    and abs(o["center_x"]+s["camera"]["x"]-one["world_x"]) <= 22
                    and abs(o["lane_y"]+s["camera"]["y"]-one["world_y"]) <= 56 for o in s.get("drops", ()))):
                lower = BLADE
        if "gate" in self.chests and BLADE not in self.receipts:
            if upper == BLADE and blade_owner != 2:
                upper = None
            if blade_owner == 1 and (lower in self.receipts or lower == FAN and any(
                    d.get("item_id") == FAN and d.get("center_x") is not None and d.get("lane_y") is not None
                    and _overlaps(s, d, BLADE) for d in s.get("drops", ()))):
                lower = BLADE
        k1 = self._locate(f, s, motion, 1, lower) if lower not in self.receipts else 0
        k2 = self._locate(f, s, motion, 2, upper) if upper and upper not in self.receipts else 0
        return "普通孔明顾漂箱，血赵云先顾上箱，分开捡取", k1, k2
