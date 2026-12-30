"""Blood Zhao Yun can reach the upper storehouse before the archer fires."""
if __package__:
    from .live_elephant import Elephant
    from .live_tomb import Tomb
    from .live_crane import Crane
    from .live_courtyard import Courtyard
    from .solo_river import _bridge, _shore
    from .live_throw import Aim, GOLD, WATER, bag, positioned, standing
    from .pgm import A, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
    from live_elephant import Elephant
    from live_tomb import Tomb
    from live_crane import Crane
    from live_courtyard import Courtyard
    from solo_river import _bridge, _shore
    from live_throw import Aim, GOLD, WATER, bag, positioned, standing
    from pgm import A, DOWN, LEFT, RIGHT, UP
    from reactions import face_left


class Foothold:
    def __init__(self):
        self.entry = self.room = self.leaving = None
        self.loot = self.attack = self.rank = None

    def poll(self, f, s, combat, motion):
        p = s.get("players", {}).get(2) or {}
        hero, actor = motion.get(37, {}), combat.get(37, {})
        cave = s.get("phase_byte") == 7
        # Keep pulsing A through the spear follow-through only inside the
        # empty storehouse. Leave other attacks to the regular controller.
        striking = cave and positioned(hero) and hero["mode"] == 3 and not hero["vertical_offset"]
        airborne = (s.get("phase_byte") == 2 and s.get("section_signal") == 4
                    and getattr(getattr(self, "tomb", None), "jump", None) is not None
                    and positioned(hero) and hero["mode"] == 2 and hero["vertical_offset"] < 0)
        if (s.get("chapter") != 6 or s.get("chapter_signal") != 6
                or s.get("phase_byte") not in (0, 2, 4, 7, 8)
                or (s.get("section_signal") not in (0, 1, 2, 3, 4, 7)
                    and (s["phase_byte"], s.get("section_signal")) not in ((2, 5), (8, 6), (8, 7)))
                or set(s.get("players", {})) != {2} or p.get("character_id") != 11
                or p.get("weapon_id_hint") != "0x0243" or p.get("lives_with_current") != 1
                or actor.get("role") != 13 or actor.get("form") != 13
                or type(actor.get("hp")) is not int or actor["hp"] <= 0
                or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
                or p.get("open_panel") or p.get("form_hint") or not (striking or airborne or standing(p, hero))
                or any(s.get(k) for k in ("second_boss", "prompt", "transition",
                                          "pause_combat", "position_suspended"))):
            return
        if s["phase_byte"] == 8:
            if not hasattr(self, "courtyard"):
                self.courtyard = Courtyard()
            return self.courtyard.poll(f, s, combat, motion, p, hero)
        if s["phase_byte"] == 2:
            if s["section_signal"] in (4, 5):
                if not hasattr(self, "crane"):
                    self.crane = Crane()
                action = self.crane.poll(f, s, combat, motion, p, hero)
                if action is not None:
                    return action
            if not hasattr(self, "tomb"):
                self.tomb = Tomb()
            return self.tomb.poll(f, s, combat, motion, p, hero)
        if s["phase_byte"] == 4:
            if s["section_signal"] == 2 and not s.get("boss"):
                return self._ferry(combat, motion, hero)
            if s["section_signal"] in (3, 4) and not s.get("boss") and s.get("sprites"):
                camera = s.get("camera") or {}
                if type(camera.get("y")) is int:
                    return _shore(s, combat, motion, camera.get("x"), camera["y"], seat=2)
            return
        if s["section_signal"] in (3, 4):
            return
        if actor["hp"] > 16:
            body, camera = combat.get(28, {}), s.get("camera") or {}
            cx, cy, timer = camera.get("x"), camera.get("y"), s.get("timer_hint")
            if (not cave and s["section_signal"] == 2 and not s.get("boss")
                    and body.get("role") == body.get("form") == 45 and body.get("hp") == 0
                    and type(timer) is int and 0 <= timer <= 12 and type(cx) is int and type(cy) is int
                    and s.get("sprites") and not any(combat.get(k, {}).get("hp")
                         and combat[k].get("role") in (41, 42, 45) for k in range(29, 36))):
                # After healing, cross the bridge before the short countdown
                # expires. Retired infantry can still have positive HP here.
                return _bridge(s, combat, hero, cx, cy) or (RIGHT, "孟优退场，补血后赶往油江桥口")
            return
        if not cave and combat.get(28, {}).get("role") in (42, 45):
            if not hasattr(self, "elephant"):
                self.elephant = Elephant()
            return self.elephant.poll(f, s, combat, motion, p, hero)
        if s.get("boss") or s["section_signal"] in (1, 2):
            return
        if cave:
            guard = motion.get(28, {})
            if (combat.get(28, {}).get("role") == 57 and guard.get("mode") == 8
                    and (guard.get("vertical_offset") or 0) > 60):
                return self._store(f, s, p, hero)
            return
        x, y = hero["world_x"], hero["world_y"]

        def group(role):
            return [motion[k] for k in range(28, 36) if combat.get(k, {}).get("role") == role
                    and combat[k].get("hp") and positioned(motion.get(k, {}))]

        if s["section_signal"] == 7:
            rear = group(60)
            if len(rear) == 1 and len(group(58)) == 2:
                # Feet just beyond the left edge have wrapped 16-bit X.
                dx = (rear[0]["world_x"] - x + 32768) % 65536 - 32768
                if (self.entry is None and rear[0]["mode"] == 1 and -288 < dx < 0
                        and abs(rear[0]["world_y"] - y) < 48):
                    self.entry = f
                if self.entry is not None and 0 <= f-self.entry < 50:
                    return RIGHT | UP, "避开背后弓兵，从右上进入密室"
            return
        # A pair beyond the right edge cannot be attacked or tracked until
        # we scroll. Never keep walking into their attack or an active boss.
        pending = group(50)
        if (self.leaving is not None and 0 <= f-self.leaving < 480 and len(pending) == 2
                and all(b["mode"] == 0 for b in pending)
                and 0 < min(b["world_x"]-x for b in pending) <= 168):
            return RIGHT, "出密室后先向前走，让两名伏兵现身"
        # A leader and a staggered line advance together. Step out underneath
        # them until the last runner stops. The regular item planner can now
        # select the iron lotus if several living targets surround the spear.
        line = group(48)
        if (len(line) >= 4 and any(b["mode"] == 1 for b in group(47))
                and any(b["mode"] == 1 for b in line)):
            if self.rank is None and 0 <= min(b["world_x"]-x for b in line) <= 160:
                self.rank = f
            if self.rank is not None and 0 <= f-self.rank < 60:
                return DOWN, "从下侧让过整队冲兵"

    def _store(self, f, s, p, hero):
        camera = s.get("camera") or {}
        doors = [x+50 for x, y, w, h, color, flip, shape in s.get("sprites", ())
                 if (w, h, color, shape) == (256, 80, 19, 0x71F004)]
        if len(doors) != 1 or any(type(camera.get(axis)) is not int for axis in ("x", "y")):
            return
        x, y = hero["world_x"]-camera["x"], hero["world_y"]-camera["y"]
        if self.room is None:
            self.room = f
        clock = s.get("timer_hint")
        if 0 <= f-self.room < 420 and (clock is None or clock > 5):
            step = self._collect(f, s, p, x, y)
            if step is not None:
                return step
        self.leaving = f
        gap = doors[0]-x
        return UP | (LEFT if gap < -6 else RIGHT if gap > 6 else 0), "对准两柱间的出口向上走"

    def _collect(self, f, s, p, x, y):
        for item in s.get("drops", ()):
            if (item.get("kind") != "score" or item.get("observed_score") not in (30000, 60000)
                    or any(type(item.get(i)) is not int for i in ("center_x", "lane_y"))):
                continue
            if self.loot is None:
                self.loot = f
            if 0 <= f-self.loot < 80:
                dx, dy = item["center_x"]-x, item["lane_y"]-y
                key = (RIGHT if dx > 6 else LEFT if dx < -6 else 0) | (UP if dy < -4 else DOWN if dy > 4 else 0)
                if key:
                    return key, "靠近密室宝物"
                return A if (f-self.loot) % 7 < 3 else 0, "捡起密室宝物"
            break
        else:
            self.loot = None
        boxes = [(sy+27-y, sx+32-x) for sx, sy, w, h, color, flip, shape in s.get("sprites", ())
                 if (w, h, color, shape) == (64, 32, 8, 0x779E43)]
        if not boxes:
            return
        dy, dx = min(boxes)
        side = RIGHT if dx >= 0 else LEFT
        key = (DOWN if dy > 2 else UP if dy < -2 else 0) | (side if abs(dx) > 54 else 0)
        if key:
            return key, "先对准上箱，再开下箱"
        if face_left(s, p) == (dx > 0):
            return side, "转身面向密室宝箱"
        if self.attack is None or f-self.attack > 60:
            self.attack = f
        return A if (f-self.attack) % 7 < 3 else 0, "连续点按普通攻击打开宝箱"


    @staticmethod
    def _ferry(combat, motion, hero):
        """Approach idle marines from the left. Yield when one starts moving."""
        sleepers = 0
        for k in range(28, 36):
            actor = combat.get(k, {})
            if not actor.get("hp") or actor.get("role") not in (55, 63, 68):
                continue
            body = motion.get(k, {})
            if (actor["role"] != 63 or not positioned(body) or body["mode"] != 0
                    or not 0 < body["world_x"] - hero["world_x"] <= 400):
                return
            sleepers += 1
        if sleepers:
            return RIGHT, "油江右侧水兵尚未行动，先走到筏中"


    @staticmethod
    def bead_on_landing(s, combat, motion, allow_menu):
        """A bead picked up with another stack can still be spent before the tigers."""
        p, actor, feet = (s.get("players") or {}).get(2), combat.get(37, {}), motion.get(37, {})
        if ((s.get("chapter"), s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal"))
                != (6, 6, 4, 3) or not p or set(s["players"]) != {2} or not p.get("panel_closed")
                or p.get("character_id") != 11 or p.get("lives_with_current") != 1
                or p.get("weapon_id_hint") != "0x0243" or p.get("form_hint") or not standing(p, feet)
                or actor.get("role") != 13 or actor.get("form") != 13 or not actor.get("hp")
                or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
                or any(s.get(k) for k in ("boss", "second_boss", "transition", "prompt",
                                          "pause_combat", "position_suspended"))
                or not allow_menu and p.get("hud_item_id") != GOLD):
            return
        pack = bag(p) or {}
        left = face_left(s, p)
        if len(pack) != 8 or pack.get(GOLD) != 1 or WATER in pack or left is None:
            return
        # The shoreline scrolls separately. Use relative feet, never camera.x
        # as a substitute for facing. Ignore old bodies outside both lanes.
        target, flanked = None, False
        for k in range(28, 36):
            enemy, body = combat.get(k, {}), motion.get(k, {})
            if not enemy.get("hp") or not positioned(body) or body["mode"] not in (1, 2, 3):
                continue
            dx, dy = body["world_x"] - feet["world_x"], body["world_y"] - feet["world_y"]
            if abs(dx) < 104 and abs(dy) <= 30:
                return
            if (enemy.get("role") != 56 or enemy.get("form") != 56 or body["mode"] == 3
                    or body["vertical_offset"] or abs(dy) > 40 or abs(dx) > 320):
                continue
            if (dx < 0) != left:
                flanked = True
            elif 140 <= abs(dx) <= 280 and target is None:
                target = k
        if target is not None and flanked:
            return Aim(2, GOLD, "油江两侧敌兵逼近，投金珠给神龙古水腾格", 300, (target,))

    @staticmethod
    def reserve_on_raft(s, combat, item):
        """Do not leave the spear line for a gold bead when one water slot is left."""
        p, actor = (s.get("players") or {}).get(2), combat.get(37, {})
        if ((s.get("chapter"), s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal"))
                != (6, 6, 4, 3) or s.get("boss") or s.get("second_boss")
                or item.get("item_id") != GOLD or item.get("kind") != "inventory"
                or not p or set(s["players"]) != {2} or p.get("character_id") != 11
                or p.get("weapon_id_hint") != "0x0243" or p.get("lives_with_current") != 1
                or actor.get("role") != 13 or actor.get("form") != 13 or not actor.get("hp")
                or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))):
            return False
        pack = bag(p) or {}
        return len(pack) == 7 and GOLD not in pack and WATER not in pack
