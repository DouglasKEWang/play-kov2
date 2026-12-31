"""Solo Changban, mainland 204. Intercept the archer in the heavy infantry formation."""

if __package__:
    from .live_weapon_policy import spare_room
    from . import live_items as items, reactions
    from .live_throw import bag, positioned
    from .live_moves import motion_key
    from .live_water import move
    from .pgm import A, LEFT, RIGHT
    from .solo_equip import Exchange, _clear
else:
    from live_weapon_policy import spare_room
    import live_items as items
    import reactions
    from live_throw import bag, positioned
    from live_moves import motion_key
    from live_water import move
    from pgm import A, LEFT, RIGHT
    from solo_equip import Exchange, _clear


OLD, NEW = "0x0248", "0x024A"


def captain(s, combat, motion, mode="N"):
    """Use the untouched captain. In Expert, 84 HP can be a wounded archer."""
    if mode not in ("N", "R"):
        return
    full_hp = 109 if mode == "R" else 84
    cx = (s.get("camera") or {}).get("x")
    if type(cx) is not int or s.get("section_signal") not in (2, 3):
        return
    escorts, archers = [], []
    for slot in range(28, 36):
        actor, body = combat.get(slot, {}), motion.get(slot, {})
        if not actor.get("hp") or not positioned(body) or not -160 <= body["world_x"]-cx <= 610:
            continue
        if actor.get("role") == 56:
            escorts.append(slot)
        elif actor.get("role") == 60 and actor["hp"] == full_hp:
            archers.append(slot)
    if len(escorts) >= 2 and len(archers) == 1:
        return archers[0]


def _nearby_sword(s, obj, p, body, combat, motion):
    # When the captain and six guards scatter, the sword can disappear
    # before the screen clears. Only step down to an adjacent, visible item.
    x, y = obj["center_x"], obj["lane_y"]
    if (p.get("character_id") != 13 or s.get("section_signal") != 3
            or not 0 <= x < 448 or not 0 <= y < 224 or (s.get("timer_hint") or 0) < 8
            or type(p.get("center_x")) is not int or type(p.get("lane_y")) is not int
            or abs(x-p["center_x"]) > 32 or abs(y-p["lane_y"]) > 30):
        return False
    for i in range(28, 36):
        actor = combat.get(i, {})
        if not actor.get("hp"):
            continue
        other = motion.get(i, {})
        if not positioned(other):
            return False
        distance = abs(body["world_x"]-other["world_x"])
        if distance <= 132 or (other["mode"] in (3, 6)
                               and (actor.get("role") == 60 or distance < 196)):
            return False
    return True


class Sword:
    def __init__(self):
        # This dedicated mission is opt-in. Keep the long sword for the
        # blocked aerial and ground B inputs when equipping Qinggang.
        self.exchange = Exchange(weapon_goal=NEW)
        self.previous = self.started = self.cast = self.drop = None
        self.turn = 2
        self.done = False

    def _staggered(self, f, s, obj, body, combat, motion):
        # The near guard is above Ma Chao. During the walk a distant soldier
        # reaches the right edge. Check his actual slot before continuing.
        prev = getattr(self, "approach", None)
        self.approach = None
        camera = s.get("camera") or {}
        sx, sy = camera.get("x"), camera.get("y")
        if (s.get("section_signal") != 3 or (s.get("timer_hint") or 0) < 8
                or type(sx) is not int or type(sy) is not int or s.get("hit_lanes")
                or not 0 <= obj["center_x"] < 448 or not 0 <= obj["lane_y"] < 224):
            return
        x, y = obj["center_x"] + sx, obj["lane_y"] + sy
        dx, dy = x - body["world_x"], y - body["world_y"]
        if not -48 <= dx <= 0 or abs(dy) > 8:
            return
        near = dx >= -16
        units = {}
        for slot in range(28, 36):
            actor, other = combat.get(slot, {}), motion.get(slot, {})
            if not actor.get("hp"):
                continue
            if (actor.get("role") not in (56, 60) or not positioned(other)
                    or other["mode"] not in (2, 8) or other["vertical_offset"]):
                return
            gap = other["world_x"] - body["world_x"]
            lane = abs(other["world_y"] - body["world_y"])
            if lane <= 16 and gap < (15 if near else 84):
                return
            units[slot-27] = actor["role"], other["mode"], gap, lane
        if (sum(v[0] == 60 for v in units.values()) != 1
                or sum(v[0] == 56 for v in units.values()) < 4):
            return
        visible = [v.get("slot") for v in s.get("enemies", ())]
        edge = [v.get("slot") for v in s.get("edge_attacks", ())]
        if any(type(i) is not int or i not in units for i in visible + edge):
            return
        if prev and prev[0] == f-1 and prev[2:4] == (x, y):
            start, initial = prev[1], prev[4]
            if f-start > 44 or (f-start > 10 and not near and dx < initial+6):
                return
        else:
            if (edge or len(visible) != 1 or units[visible[0]][0] != 56
                    or units[visible[0]][3] <= 16
                    or (60, 8) not in [v[:2] for v in units.values()]
                    or sum(v[1] == 8 for v in units.values()) < 4):
                return
            start, initial = f, dx
        self.approach = f, start, x, y, initial
        return (A if f % 2 else 0) if near else LEFT

    def decide(self, f, s, combat, motion, mode, guarded=False):
        p = (s.get("players") or {}).get(1) or {}
        hero = p.get("character_id")
        actor, body = combat.get(36, {}), motion.get(36, {})
        if (type(hero) is not int or hero not in (4, 13) or mode not in ("N", "R") or s.get("chapter") != 3
                or s.get("phase_byte") != 1 or set(s.get("players") or {}) != {1}
                or not actor.get("hp") or not p.get("lives_with_current") or p.get("form_hint")
                or actor.get("role") != reactions.PLAYER_ROLES[hero] or actor.get("form") != actor.get("role")
                or s.get("transition") or s.get("prompt") or not positioned(body)):
            self.cast = None
            return
        if self.previous != f-1 or guarded or s.get("position_suspended"):
            self.cast = None
        self.previous = f
        if guarded or s.get("position_suspended"):
            return
        inv = bag(p)
        if self.exchange.stage or (inv and inv.get(NEW) == 1):
            self.done = True
            # In Expert a guard can flicker off the edge for a few frames
            # just after the sword wheel closes. Save the last try for a
            # continuous opening, keeping the first selection unchanged.
            if hero in (4, 13) and mode == "R" and self.exchange.attempts == 1:
                self.exchange.quiet_frames = 7
                # An interrupted first attempt cannot lend a quiet frame to the retry.
                if self.exchange.stage is not None:
                    self.exchange.quiet = 0
            return self.exchange.decide(f, s, combat, motion)
        if (self.done or not spare_room(inv)
                or p.get("weapon_id_hint") not in (None, OLD)
                or s.get("boss") or s.get("second_boss") or s.get("pause_combat")
                or not reactions.ready(p) or body["mode"] != 2 or body["vertical_offset"]):
            self.cast = None
            return
        obj = next((d for d in s.get("drops", ()) if d.get("kind") == "weapon"
                    and d.get("item_id") == NEW and type(d.get("center_x")) is int
                    and type(d.get("lane_y")) is int), None)
        if obj:
            self.cast = None
            if hero == 4 and mode == "R" and p.get("panel_closed"):
                close = self._staggered(f, s, obj, body, combat, motion)
                if close is not None:
                    if self.drop is None:
                        self.drop = f
                    return close, "趁弓兵队长倒地，向左收青釭剑"
            if s.get("edge_attacks") or (s.get("enemies")
                                         and not _nearby_sword(s, obj, p, body, combat, motion)):
                return
            # The formation often disappears behind the edge together, then
            # runs back in. Wait for the well section or a clear approach.
            if s.get("section_signal") == 2 and not _clear(s, combat, motion, 1):
                return
            if self.drop is None:
                self.drop = f
            if f-self.drop >= 450:
                self.done = True
                return
            return items.pickup(p, obj, f), "对准青釭剑落点，拾取后核对背包"
        slot = captain(s, combat, motion, mode)
        if slot is None:
            self.cast = None
            return
        target = motion[slot]
        if target["mode"] != 2 or target["vertical_offset"]:
            self.cast = None
            return
        dx, dy = target["world_x"]-body["world_x"], target["world_y"]-body["world_y"]
        side = RIGHT if dx > 0 else LEFT
        if not any(e.get("slot") == slot-27 for e in s.get("enemies", ())):
            self.cast = None
            return
        if self.cast:
            start, direction, mark = self.cast
            age = f-start
            turn = getattr(self, "turn", 2)
            if slot != mark or abs(dy) > 14 or age >= turn+8:
                self.cast = None
                return
            if age < turn:
                return direction, "面向弓兵队长"
            # Hold the initial direction through the slide, even as
            # the hero passes the captain during the last input.
            return motion_key("236A", direction, age-turn), "朝弓兵队长出地堂斩，观察青釭剑"
        if self.started is None:
            self.started = f
        if f-self.started > 150 or abs(dx) > 240:
            return
        if abs(dx) > 112 or abs(dy) > 9:
            x = target["world_x"] + (-55 if dx > 0 else 55) if abs(dx) > 112 else body["world_x"]
            return move(body, x, target["world_y"]), "对准弓兵队长"
        if hero == 4 and abs(dx) <= 66 and len(s["enemies"]) >= 3:
            # Ordinary Ma Chao already opens with 地堂斩 in a crowd. Leave
            # him his normal hit-confirm follow-up on an unobstructed line.
            other = (motion.get(27+e["slot"], {}) for e in s["enemies"]
                     if e.get("slot") and e["slot"] != slot-27)
            if not any(positioned(o) and abs(o["world_y"]-body["world_y"]) <= 10 for o in other):
                return
        # At close range Jin Ma Chao slid past the archer with a two-frame
        # turn. A single tap turned him and hit 84 → 74 with a real sword drop.
        self.turn = 1 if hero == 13 and abs(dx) <= 30 else 2
        self.cast = f, side, slot
        return side, "面向弓兵队长"
