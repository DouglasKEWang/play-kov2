"""Separate Sun Quan's wake-up from the last beast before committing a bar."""
if __package__:
    from .live_moves import motion_key
    from .live_throw import positioned, standing
    from .pgm import B, C, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
    from live_moves import motion_key
    from live_throw import positioned, standing
    from pgm import B, C, DOWN, LEFT, RIGHT, UP
    from reactions import face_left


class Audience:
    def __init__(self):
        self.cast = self.window = None
        self.retry = 0
        self.sent = self.seen = self.edge = None
        self.pounce = self.vault = self.rise = self.retreat = self.counter = None

    def poll(self, f, s, combat, motion):
        previous, self.cast = self.cast, None
        p = s.get("players", {}).get(2)
        enemy, actor = combat.get(28, {}), combat.get(37, {})
        hero, boss = motion.get(37, {}), motion.get(28, {})
        bar = s.get("boss") or {}
        if (s.get("chapter") != 5 or s.get("chapter_signal") != 7 or s.get("phase_byte") != 3
                or s.get("section_signal") not in (5, 6)
                or set(s.get("players", {})) != {2} or not p or p.get("character_id") != 11
                or p.get("weapon_id_hint") != "0x0243" or p.get("lives_with_current") != 1
                or actor.get("role") != 13 or actor.get("form") != 13 or not 0 < (actor.get("hp") or 0) <= 52
                or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
                or not standing(p, hero) or not positioned(boss)
                or enemy.get("role") != 9 or enemy.get("form") != 9 or not 0 < (enemy.get("hp") or 0) <= 1408
                or any(combat.get(k, {}).get("role") == 9 and combat[k].get("hp") for k in range(29, 36))
                or any(s.get(k) for k in ("prompt", "pause_combat", "transition", "position_suspended", "second_boss"))):
            return
        dx = boss["world_x"] - hero["world_x"]
        dy = abs(boss["world_y"] - hero["world_y"])
        side, away = (LEFT, RIGHT) if dx < 0 else (RIGHT, LEFT)
        beasts = [motion.get(k, {}) for k in range(29, 36)
                  if combat.get(k, {}).get("role") == 69 and combat[k].get("hp")]
        known = bar.get("name") == "孙权" and bar.get("slot") == 1 and bar.get("hp_width") == 1408
        if (known and s["section_signal"] == 6 and not beasts and p.get("gauge_full") == 0
                and not s.get("exit_hint") and not s.get("chests") and 1 < enemy["hp"] <= 352):
            # When his last quarter starts there is no beast to interrupt the
            # wake-up. Break contact first. In the final tenth leave his lane
            # before closing again, even if one more spear string could finish.
            grounded = boss["mode"] == 8 and not boss["vertical_offset"]
            if grounded and enemy["hp"] <= 140 and 20 <= abs(dx) <= 168 and dy <= 20:
                if getattr(self, "rise", None) is None or f-self.rise > 96:
                    self.rise = f
            if (getattr(self, "rise", None) is not None and 0 <= f-self.rise < 72
                    and boss["mode"] in (8, 3) and abs(dx) < 264 and dy <= 32):
                return UP if hero["world_y"] <= boss["world_y"] else DOWN, "孙权残血起身，先错线再收招"
            if grounded and 0 < abs(dx) <= 100 and dy <= 26:
                if getattr(self, "retreat", None) is None or f-self.retreat > 96:
                    self.retreat = f
                if 0 <= f-self.retreat < 12:
                    return away, "孙权近身起身，先退到枪尖外"
        if (known and s["section_signal"] == 6 and 8 < abs(dx) <= 192 and dy <= 30
                and boss["mode"] == 3 and not boss["vertical_offset"]
                and any(e.get("slot") == 1 and e.get("shape") in (0x1B3C90, 0x1B3EEE, 0x1B41FE, 0x1B4522)
                        for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())))):
            if enemy["hp"] * 4 > 3 * 1408 and p.get("gauge_full") == 0 and abs(dx) >= 55:
                # Early in the fight he can hold this wind-up beyond the
                # duration of a block. Leave the lane while there is space.
                return away | (UP if hero["world_y"] <= boss["world_y"] else DOWN), "孙权远处展臂，斜退避开连击"
            return side | C, "孙权展臂，先挡正面连击"
        if known and s["section_signal"] == 6 and boss["mode"] == 3:
            # Sidestep a vault before he crosses the spear. Stop following the
            # old warning as soon as his posture or the near lane changes.
            if (abs(dx) <= 208 and dy <= 24 and not boss["vertical_offset"]
                    and any(e.get("slot") == 1 and e.get("shape") == 0x1A6F53
                            for e in s.get("enemies", ()))):
                self.vault = f
            if (getattr(self, "vault", None) is not None and 0 <= f-self.vault <= 48
                    and abs(dx) <= 240 and dy <= 32):
                return UP if hero["world_y"] <= boss["world_y"] else DOWN, "孙权跃过枪尖，先错开落点"
        inner = s["section_signal"] == 6
        if inner:
            # Cross the charge on a diagonal when there is no beast behind
            # him. The boss can disappear from the visible sprite list at
            # the edge, so track his live motion slot as long as the bar stays.
            if (bar.get("name") == "孙权" and not beasts and p.get("gauge_full") == 0
                    and 352 < enemy["hp"] <= 704
                    and boss["mode"] == 6 and not boss["vertical_offset"]
                    and 8 < abs(dx) <= 240 and dy <= 26):
                return side | (UP if hero["world_y"] <= boss["world_y"] else DOWN), "孙权地面突进，斜穿错开冲锋线"
            if not (known and beasts and p.get("gauge_full") == 0 and enemy["hp"] > 704):
                return
            # He counters out of this grounded posture. Stop guarding when he
            # leaves the lane, lifts off or the immediate counter window ends.
            if abs(dx) <= 125 and dy <= 25 and not boss["vertical_offset"]:
                if boss["mode"] == 8 and any(
                        e.get("slot") == 1 and e.get("shape") == 0x1A9E62
                        for e in (*s.get("enemies", ()), *s.get("edge_attacks", ()))):
                    self.counter = f
                if (boss["mode"] in (3, 8) and getattr(self, "counter", None) is not None
                        and 0 <= f-self.counter <= 24):
                    return side | C, "孙权近身起势，正面挡反击"
            if boss["mode"] != 8 or boss["vertical_offset"] >= 0:
                return
        if known:
            for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
                slot = e.get("slot")
                if (type(slot) is not int or not 2 <= slot <= 8
                        or e.get("shape") not in (0x547BDD, 0x547DCF, 0x5480A3)):
                    continue
                animal, feet = combat.get(27+slot, {}), motion.get(27+slot, {})
                if (animal.get("role") != 69 or not animal.get("hp") or not positioned(feet)
                        or feet["mode"] != 6 or not -50 <= feet["vertical_offset"] <= 0):
                    continue
                gap = feet["world_x"] - hero["world_x"]
                if 8 < abs(gap) <= 240 and abs(feet["world_y"] - hero["world_y"]) <= 20:
                    if inner:
                        # With Sun Quan in the air behind the beast, move
                        # away from both instead of holding a stationary block.
                        if gap * dx > 0 and abs(gap) <= 225:
                            cross = UP if feet["world_y"] >= hero["world_y"] else DOWN
                            return away | cross, "孙权腾空，斜退脱离同侧猛兽飞扑"
                        continue
                    self.pounce = f, 27+slot, actor["hp"]
                    return (LEFT if gap < 0 else RIGHT) | C, "朝猛兽飞扑方向格挡"
        if inner:
            return
        # His nameplate may disappear in the corner. A recent pounce and
        # both live slots let us step out of Sun Quan's ground charge.
        if getattr(self, "pounce", None) and (known or not bar):
            start, slot, health = self.pounce
            animal = combat.get(slot, {})
            if (0 <= f-start <= 120 and health == actor["hp"]
                    and animal.get("role") == 69 and animal.get("hp")
                    and boss["mode"] == 6 and not boss["vertical_offset"]
                    and 0 < abs(dx) <= 240 and dy <= 26):
                above = hero["world_y"] <= boss["world_y"]
                return away | (UP if above else DOWN), "挡住猛兽后斜退让过孙权冲锋"
        if not bar:
            # The body can cross the left edge and hide its name while
            # airborne. Do not start a blind advance or attack on stale data.
            camera = (s.get("camera") or {}).get("x")
            if (not beasts and self.sent is not None and self.seen is not None
                    and 0 <= f-self.sent <= 480 and 0 <= f-self.seen <= 180
                    and p.get("gauge_full") == 0
                    and type(camera) is int and -40 <= boss["world_x"] - camera <= 24
                    and -258 <= dx < 0 and dy <= 36 and boss["mode"] == 8 and boss["vertical_offset"] < 0):
                if self.edge is None:
                    self.edge = f
                if 0 <= f-self.edge < 4:
                    return 0, "孙权飞到左边界，先松手等他回到画面"
            return
        if not known:
            return
        self.seen = f
        if beasts:
            if (boss["mode"] == 8 and abs(dx) < 155 and dy <= 35 and abs(boss["vertical_offset"]) < 58
                    and any(positioned(b) and b["mode"] == 8 and abs(b["world_y"]-hero["world_y"]) <= 34
                            and abs(b["world_x"]-hero["world_x"]) < 222 for b in beasts)):
                self.window = f
                return away | UP, "孙权和猛兽一起倒地，血赵云斜退避开起身攻击"
            return
        # Commit only if the beast actually left and the same landing is
        # still in front. Let the normal planner handle a later wave.
        fuel, left = p.get("gauge_full"), face_left(s, p)
        if (self.window is None or not 0 <= f-self.window <= 180 or left is None
                or fuel not in (1, 2, 3, 4, 5)):
            return
        if previous and previous[1] == f-1:
            start, _, direction, hp, bars = previous
            if (direction != side or (side == LEFT) != left or hp != actor["hp"] or bars != fuel
                    or abs(dx) > 247 or dy > 37):
                return
        elif f >= self.retry and 4 <= abs(dx) <= 230 and dy <= 27:
            if (side == LEFT) != left:
                return side, "孙权起身前先转回枪尖"
            start, self.retry = f, f+180
        else:
            return
        key = motion_key("236B", side, f-start)
        if key is not None:
            if key & B:
                self.sent, self.edge = f, None
            self.cast = start, f, side, actor["hp"], fuel
            return key, "猛兽已退场，血赵云用日月双华接孙权"
