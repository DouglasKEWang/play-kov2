"""Chapter-three recruitment handoff. The optional halberd rematch has its own checks."""
if __package__:
    from . import live_throw as throw, reactions
    from .pgm import A, B, UP, DOWN, LEFT, RIGHT
    from .live_special import MOVE, _open_lane
else:
    import live_throw as throw
    import reactions
    from pgm import A, B, UP, DOWN, LEFT, RIGHT
    from live_special import MOVE, _open_lane


def waiting(s, combat, motion):
    bar = s.get("boss") or {}
    actor, body = combat.get(28, {}), motion.get(28, {})
    return (s.get("chapter") == 3 and s.get("phase_byte") == 1
            and not s.get("transition") and not s.get("position_suspended")
            and bar.get("name") == "张郃" and bar.get("slot") == 1
            and bar.get("hp_pixels") == 0 and bar.get("pose_hint") == "down"
            and actor.get("role") == actor.get("form") == 32 and actor.get("hp") == 1
            and throw.positioned(body) and body["mode"] == 1 and body["vertical_offset"] == 0)


def aligned(s, motion, i):
    me, them = motion[35+i], motion[28]
    dx = them["world_x"] - me["world_x"]
    return (12 <= abs(dx) <= 137 and abs(them["world_y"]-me["world_y"]) <= 16
            and reactions.face_left(s, s["players"][i]) == (dx < 0))


class Offer:
    def __init__(self):
        self.dialogue = self.sent = self.accepted = self.escape = None
        self.receipt = False
        self.dodge = {}
        self.approach = self.run = None
        self.counter = self.last = self.request = None

    def avoid_charge(self, s, combat, motion, ids):
        """After declining the rematch, sidestep a distant Meng Huo. Keep
        the regular spear counter at close range and never aim at Zhang He."""
        if (self.dialogue is None or self.sent is not None or s.get("prompt")
                or s.get("pause_combat") or not waiting(s, combat, motion)):
            return {}
        foe = next((motion[k] for k in range(29, 36)
                    if combat.get(k, {}).get("role") == 41 and combat[k].get("hp")
                    and throw.positioned(motion.get(k, {}))), None)
        if not foe:
            return {}
        out = {}
        for i, actor in ids.items():
            if actor != (11, 13, 1) or any(combat.get(k, {}).get("hp")
                                           for k in range(36, 40) if k != 35+i):
                continue
            p, me = s["players"][i], motion.get(35+i, {})
            if not reactions.ready(p) or not throw.standing(p, me):
                continue
            dx = abs(me["world_x"]-foe["world_x"])
            dy = abs(me["world_y"]-foe["world_y"])
            if i not in self.dodge and 170 <= dx <= 350 and dy <= 20:
                self.dodge[i] = UP if p["lane_y"] >= 155 else DOWN
            if i in self.dodge:
                out[i] = (0 if dy >= 45 else self.dodge[i]), "保留神龙古水，错开孟获冲锋"
        return out

    def observe(self, f, s, combat, motion, items):
        if self.sent is None:
            if waiting(s, combat, motion) and s.get("prompt") == "dialogue":
                if self.dialogue is None:
                    self.dialogue = f
            return
        if self.accepted is not None:
            if self.escape is None and not s.get("pause_combat") and not s.get("prompt"):
                self.escape = f
            return
        if f-self.sent > 600:
            return
        if any(e["event"] == "库存确认" and e["move"] == "交出神龙古水" for e in items.events):
            self.receipt = True
        actor = combat.get(28, {})
        if (self.receipt and actor.get("role") == 32 and actor.get("hp") == 234
                and (s.get("boss") or {}).get("name") == "张郃"):
            self.accepted = f
            items.stats["张郃恢复至234"] += 1
            items.note(self.aim, "张郃复战", hp=234)

    def ready(self, f, s, combat, motion):
        return (self.sent is None and self.dialogue is not None and f-self.dialogue <= 360
                and waiting(s, combat, motion))

    def _intercept(self, f, s, combat, motion, ids):
        """Only a confirmed donor, alone and in danger as the rematch starts."""
        i = self.aim.seat
        if (i not in ids or f - self.escape > 4 or ids[i] != (11, 13, 1)
                or any(combat.get(j, {}).get("hp") for j in range(36, 40) if j != 35+i)
                or any(s.get(k) for k in ("prompt", "pause_combat", "transition", "position_suspended"))
                or (s.get("boss") or {}).get("name") != "张郃" or s["boss"].get("slot") not in (1, None)):
            return
        p, me, boss = s["players"][i], combat[35+i], combat.get(28, {})
        origin, target = motion.get(35+i, {}), motion.get(28, {})
        # The nameplate flickers here. Require the same recovered body, the
        # exact confirmed 234 HP and a clear line on every part of the input.
        if (boss.get("role") != 32 or boss.get("form") != 32 or boss.get("hp") != 234
                or p.get("gauge_full") != 1 or p.get("weapon_id_hint") != "0x0243"
                or not 0 < me["hp"] <= 12 or not reactions.ready(p) or not p.get("panel_closed")
                or not throw.standing(p, origin) or not throw.positioned(target)
                or target["mode"] != 2 or target["vertical_offset"]):
            return
        dx, dy = target["world_x"] - origin["world_x"], target["world_y"] - origin["world_y"]
        if not 36 <= abs(dx) <= 88 or abs(dy) > 10 or not _open_lane(s, combat, motion, origin, dx):
            return
        side = LEFT if dx < 0 else RIGHT
        if f == self.escape:
            if reactions.face_left(s, p) != (dx < 0):
                return
            self.counter = side, me["hp"]
        if self.counter != (side, me["hp"]) or self.last != f-1:
            return
        return (side | B if f - self.escape == 4 else RIGHT if dx < 0 else LEFT)

    def finish(self, f, pads, events):
        if self.request:
            i, key = self.request
            if i <= len(pads) and pads[i-1] == key:
                self.last = f
                if key & B:
                    events.append(dict(seat=i, event="复战出招按键", move=MOVE))
            self.request = None

    def poll(self, f, s, combat, motion, ids, items):
        if self.escape is not None and f-self.escape < 100:
            if f == self.escape:
                self.last = f-1
            pad = self._intercept(f, s, combat, motion, ids)
            if pad:
                i = self.aim.seat
                self.request = i, pad
                return {i: (pad, "交水后只剩一人，近身用" + MOVE + "抢先截击")}
            # Move vertically away from a live second opponent. Never use an
            # old direction after the scene changes or a fresh guard cue.
            foe = next((motion[k] for k in range(29, 36) if combat.get(k, {}).get("role") == 41
                        and combat[k].get("hp") and throw.positioned(motion.get(k, {}))), None)
            if (not foe or s.get("pause_combat") or s.get("prompt")
                    or (f-self.escape >= 34 and foe["mode"] not in (3, 6))):
                return {}
            out = {}
            for i in ids:
                p, me = s["players"][i], motion.get(35+i, {})
                if (not reactions.ready(p) or not throw.standing(p, me)
                        or abs(me["world_x"]-foe["world_x"]) > 350):
                    continue
                key = self.dodge.setdefault(i, UP if p["lane_y"] >= 155 else DOWN)
                clear = abs(me["world_y"]-foe["world_y"]) >= 45
                out[i] = 0 if clear else key, "交水复战，避开孟获"
            return out
        if not self.ready(f, s, combat, motion):
            return {}
        players = s["players"]
        candidates = []
        approach = []
        for i in sorted(ids):
            p, me = players[i], motion.get(35+i, {})
            if (not reactions.ready(p) or not throw.standing(p, me)
                    or (throw.bag(p) or {}).get(throw.WATER) != 1):
                continue
            if aligned(s, motion, i):
                candidates.append(i)
                continue
            dx = motion[28]["world_x"] - me["world_x"]
            dy = motion[28]["world_y"] - me["world_y"]
            # Only close a gap observed during this dialogue. Never chase a
            # replacement, force a turn at point-blank range or throw blind.
            if 30 <= abs(dx) <= 270 and abs(dy) <= 16:
                side = LEFT if dx < 0 else RIGHT
                if (s.get("prompt") == "dialogue" or self.approach == (i, ids[i], side)):
                    approach.append((i, ids[i], side))
        if candidates:
            self.approach = None
            i = max(candidates, key=lambda j: (players[j].get("hud_item_id") == throw.WATER,
                                               combat[35+j]["hp"]))
        elif approach:
            self.approach = min(approach, key=lambda row: abs(
                motion[28]["world_x"] - motion[35+row[0]]["world_x"]))
            i, _, side = self.approach
            if not s.get("prompt") and not s.get("pause_combat"):
                if self.run is None and abs(motion[28]["world_x"]-motion[35+i]["world_x"]) > 175:
                    self.run = f, self.approach
                if self.run and self.approach == self.run[1] and 3 <= f-self.run[0] < 6:
                    return {i: (0, "松开方向，准备跑近张郃")}
                return {i: (side, "接近倒地的张郃，核对交水距离")}
        else:
            return {}
        if s.get("prompt") == "dialogue":
            # Dialogue may have outlived 1P. Advance with the actual donor.
            key = A if (f-self.dialogue) % 18 < 2 else 0
            return {i: (key, "张郃首败，推进对话")}
        if not s.get("pause_combat") and not s.get("prompt"):
            self.aim = throw.Aim(i, throw.WATER, "张郃首败后核对单瓶", 0, give=True)
            move = items.start(f, s, combat, ids, self.aim)
            if move is not None:
                return {i: move}
        return {}
