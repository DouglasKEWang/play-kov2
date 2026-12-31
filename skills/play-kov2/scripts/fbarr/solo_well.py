"""Optional single-player Changban well. Caller selects route and game mode."""
if __package__:
    from . import live_well, reactions
    from .live_items import WATER
    from .live_weapon_policy import may_seek
    from .solo_equip import Exchange
    from .live_well import FAN, BOOK, SOURCES
    from .pgm import B, DOWN, LEFT, RIGHT, UP
else:
    import live_well
    import reactions
    from live_items import WATER
    from live_weapon_policy import may_seek
    from solo_equip import Exchange
    from live_well import FAN, BOOK, SOURCES
    from pgm import B, DOWN, LEFT, RIGHT, UP


def _known_bag(p):
    bag = p.get("item_candidates")
    count = p.get("inventory_slot_count")
    return (bag is not None and type(count) is int and 0 <= count <= 8
            and len(bag) + len(p.get("spent_seals", ())) == count)


def objectives(p, *, inside=False):
    """Add a spare bottle to a known stack on a trip we already need."""
    if not _known_bag(p):
        return ()
    slots = 8 - p["inventory_slot_count"]
    goals = []
    seek_fan = (p["character_id"] in (5, 14) and may_seek(p)
                and p.get("weapon_id_hint") in (None, "0x0248"))
    order = (FAN, WATER, BOOK) if seek_fan else (WATER, BOOK)
    for code in order:
        have = live_well.Well.count(p, code)
        if code == WATER and inside and have == 1:
            goals.append(code)
        elif not have and slots:
            goals.append(code)
            slots -= 1
    return tuple(goals)


class Well:
    def __init__(self):
        self.hero = self.previous = self.start = self.touch = self.jump = None
        self.sunk = self.inside = self.leaving = self.outside = self.issue = None
        self.arrived = self.cover = self.formation = None
        self.rear = {}
        self.goals = ()
        self.loot = live_well.Well()
        self.exchange = Exchange()

    def report(self):
        return dict(well_started_at=self.start, well_jump_at=self.jump,
                    well_descent_at=self.sunk, well_inside_at=self.inside,
                    well_chests=self.loot.chests.copy(), well_received=self.loot.receipts.copy(),
                    well_missing=[v for v in self.goals if v not in self.loot.receipts],
                    well_outside_at=self.outside, well_issue=self.issue)

    def decide(self, f, s, c, m):
        p = (s.get("players") or {}).get(1) or {}
        hero = p.get("character_id")
        if (s.get("chapter") != 3 or set(s.get("players") or {}) != {1}
                or hero not in (5, 14, 7, 16)):
            return
        if self.hero != hero or self.previous is not None and f < self.previous:
            self.__init__()
        self.hero, self.previous = hero, f
        role = reactions.PLAYER_ROLES[hero]
        a, body = c.get(36) or {}, m.get(36) or {}
        if (self.outside is not None or s.get("transition") or s.get("prompt")
                or s.get("boss") or s.get("second_boss") or s.get("position_suspended")
                or a.get("role") != role or a.get("form") != role or p.get("form_hint")
                or not (p.get("lives_with_current") or 0) > 0
                or not (a.get("hp") or 0) > 0 or not all(type(body.get(k)) is int
                    for k in ("world_x", "world_y", "mode", "vertical_offset"))):
            return
        room = s.get("phase_byte")
        # Let the last drifting pickup settle first. Keep a bounded exit
        # even if the inventory or the selected icon cannot be confirmed.
        if (room == 5 and self.leaving is not None and hero in (5, 14)
                and FAN in self.loot.receipts and 0 < f-self.leaving <= 145):
            if not hasattr(self, "exchange"):
                self.exchange = Exchange()
            change = self.exchange.decide(f, s, c, m)
            if change is not None:
                return change
        if p.get("open_panel"):
            return
        if room == 5:
            camera = s.get("camera") or {}
            if all(type(camera.get(k)) is int for k in ("x", "y")):
                return self._collect(f, s, m, p)
            return
        if room != 1:
            return
        if self.arrived is not None:
            if reactions.ready(p):
                self.outside = f
            return
        if self.issue or s.get("section_signal") not in (2, 3, 4):
            return
        return self._enter(f, s, p, a, body, c, m)

    def _formation(self, f, s, p, a, body, c, m):
        """Screen the rear wave at the lip. Keep a bar and a living guard."""
        if self.hero != 5 or s.get("section_signal") != 2:
            return
        cast = getattr(self, "formation", None)
        bars = p.get("gauge_full")
        if cast is None:
            if (self.touch is None or f - self.touch > 130 or (bars or 0) < 2
                    or not reactions.ready(p) or body["mode"] != 2 or body["vertical_offset"]
                    or not 1869 <= body["world_x"] <= 1871 or body["world_y"] > 161
                    or not ((s.get("well") or {}).get("adou") or {}).get("position_valid")):
                return
            close = follow = None
            for slot in range(28, 36):
                enemy, pos = c.get(slot) or {}, m.get(slot) or {}
                x, y = pos.get("world_x"), pos.get("world_y")
                if (enemy.get("role") != 59 or not (enemy.get("hp") or 0) > 0
                        or type(x) is not int or type(y) is not int or abs(y-body["world_y"]) > 12):
                    continue
                gap = body["world_x"]-x
                if pos.get("mode") == 3 and 130 <= gap <= 185:
                    close = slot
                if pos.get("mode") == 2 and 200 <= gap <= 320:
                    follow = slot
            if close is None or follow is None:
                return
            self.formation = cast = f, a["hp"], p["lives_with_current"], bars, close, follow
            self.touch = None
        start, hp, lives, paid, close, follow = cast
        age = f-start
        if (age < 0 or age > 239 or (a["hp"], p["lives_with_current"]) != (hp, lives)):
            return
        if age < 11:
            return (LEFT if age < 3 else UP if age < 6 else DOWN | B), "普通孔明用八阵图截住两名井后追兵"
        if age < 46:
            return RIGHT, "八阵图收招后重新靠井"
        if bars != paid-1 or any(
                (c.get(i) or {}).get("role") != 59 or ((c.get(i) or {}).get("hp") or 0) <= 0
                or (m.get(i) or {}).get("mode") != 12 for i in (close, follow)):
            return
        if body["mode"] != 2 or body["vertical_offset"] or body["world_y"] > 161:
            return
        if age < 239 or not 1869 <= body["world_x"] <= 1871:
            return RIGHT, "两名守兵均被定住，等待井口开放"
        if reactions.ready(p):
            self.jump = f
            return RIGHT | B, "八阵图留住守兵后向右越井沿"

    def _screen(self, f, p, a, body, c, m):
        """Zhi Kongming can cover a rushing guard before committing to a jump."""
        if self.hero != 14:
            return
        cover = getattr(self, "cover", None)
        if cover is None:
            if (self.touch is None or f-self.touch > 125 or not reactions.ready(p)
                    or body["mode"] != 2 or body["vertical_offset"]
                    or (p.get("gauge_full") or 0) < 2):
                return
            prior = getattr(self, "rear", {})
            self.rear = {}
            for slot in range(28, 36):
                unit, motion = c.get(slot) or {}, m.get(slot) or {}
                x, y = motion.get("world_x"), motion.get("world_y")
                if (unit.get("role") != 59 or (unit.get("hp") or 0) <= 0
                        or type(x) is not int or type(y) is not int or motion.get("mode") != 2):
                    continue
                self.rear[slot] = f, x
                last, old_x = prior.get(slot, (None, x))
                if (last == f-1 and x-old_x >= 3 and 90 <= body["world_x"]-x <= 204
                        and abs(y-body["world_y"]) <= 10):
                    self.cover = cover = f, a["hp"], p["lives_with_current"]
                    self.touch = None
                    break
            if cover is None:
                return
        start, hp, lives = cover
        age = f - start
        if age >= 45 or (hp, lives) != (a["hp"], p["lives_with_current"]):
            return
        if age < 13:
            key = LEFT if age < 3 else DOWN if age < 7 else UP | B
            return key, "智孔明用天灯阵拦住井后追兵"
        if body["mode"] == 6 and not body["vertical_offset"]:
            return RIGHT, "天灯阵收招后重新靠井"

    def _enter(self, f, s, p, a, body, c, m):
        signs = s.get("well") or {}
        rim = signs.get("rim") or {}
        x, y = body["world_x"], body["world_y"]
        grounded = body["mode"] == 2 and not body["vertical_offset"]
        if self.start is None:
            # Single-player can reach the well in section 3. Adou alone,
            # or the blinking arrow without a rim, never starts a jump.
            if (not rim.get("position_valid") or (rim.get("world_x"), rim.get("world_y")) != (1962, 180)
                    or not (signs.get("adou") or {}).get("position_valid")
                    or not grounded or not reactions.ready(p) or x > 1871
                    or p.get("lives_with_current") < 2 and a["hp"] < 30
                    or not set(objectives(p)).intersection((FAN, WATER))):
                return
            self.start = f
        if f - self.start > 510:
            self.issue = "井口停留过长，交还地面控制"
            return
        if live_well.below_lip(body) and self.sunk is None:
            self.sunk = f
        if self.sunk is not None:
            return 0, "已越井沿，等水道场景确认"
        if self.jump is not None:
            if f - self.jump > 74:
                self.issue = "跳跃未过井沿，交还地面控制"
                return
            return (RIGHT | B if f - self.jump < 5 else RIGHT), "向右跳过井沿"
        cover = self._formation(f, s, p, a, body, c, m)
        if cover is None:
            cover = self._screen(f, p, a, body, c, m)
        if cover is not None:
            return cover
        if not grounded or not reactions.ready(p):
            self.touch = None
            return
        if y > 161:
            self.touch = None
            return UP, "对齐井沿上缘"
        if x < 1869:
            self.touch = None
            return RIGHT, "靠近井沿"
        if self.touch is None:
            self.touch = f
        # Relative to verified contact at the left lip, never to chapter time.
        # Let the rear guards approach without killing the last one first.
        # The last few frames matter when a leaping soldier is directly
        # behind Zhi Kongming. Jump while there is still room to take off.
        # A fallen soldier with the same feet does not signal a rush.
        if (self.hero == 14 and s.get("section_signal") == 3 and p.get("gauge_full") == 1
                and 176 <= f-self.touch < 182 and rim.get("position_valid")
                and (rim.get("world_x"), rim.get("world_y")) == (1962, 180)):
            for slot in range(28, 36):
                unit, other = c.get(slot) or {}, m.get(slot) or {}
                rx, ry = other.get("world_x"), other.get("world_y")
                if (unit.get("role") == 59 and unit.get("hp") and other.get("mode") == 3
                        and type(other.get("vertical_offset")) is int
                        and -52 <= other["vertical_offset"] <= -36
                        and type(rx) is int and type(ry) is int
                        and 56 <= x-rx <= 72 and abs(y-ry) <= 6):
                    self.jump = f
                    return RIGHT | B, "身后守兵冲近，趁有空隙越过井沿"
        if f - self.touch < 182:
            return RIGHT, "保留守兵，在井沿等候起跳"
        self.jump = f
        return RIGHT | B, "向右越井沿"

    def _collect(self, f, s, m, p):
        if self.arrived is None:
            self.arrived = f
        if self.inside is None and f - self.arrived > 155:
            self.issue = "水道背包未确认，放弃开箱"
            return LEFT, "从左边离开水道"
        if self.inside is None:
            if not reactions.ready(p) or not _known_bag(p):
                return 0, "核对水道和背包"
            self.inside = f
            self.loot.before = {(1, code): self.loot.count(p, code) for code in SOURCES}
            self.goals = objectives(p, inside=True)
        if _known_bag(p):
            self.loot._receipts(f, s)
        # The three drifting boxes pass in order. Open them before returning
        # to the drops. The two-player gate is not a solo objective.
        unopened = next((v for v in self.goals if SOURCES[v] not in self.loot.chests), None)
        missing = next((v for v in self.goals if v not in self.loot.receipts), None)
        if self.leaving is None and (not missing or f - self.inside > 1100):
            self.leaving = f
            if missing:
                self.issue = "漂箱收取未齐，保留出井时间"
        if self.leaving is not None:
            return (0 if 4 <= f - self.leaving < 8 else LEFT), "从左边离开水道"
        if not _known_bag(p):
            return 0, "等待背包读数恢复"
        code = unopened or missing
        key = self.loot._locate(f, s, m, 1, code, stack_water=True)
        return key, ("敲打漂箱" if unopened else "回收掉落") + code
