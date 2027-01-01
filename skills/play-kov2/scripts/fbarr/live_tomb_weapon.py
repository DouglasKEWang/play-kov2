"""Target and move selection for Blood Zhao Yun's spare halberd in chapter six."""
if __package__:
    from .kov2_state import item_ready
    from .live_halberd import HALBERD, SPEAR, Swap
    from .live_moves import motion_key
    from .live_throw import positioned
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
    from kov2_state import item_ready
    from live_halberd import HALBERD, SPEAR, Swap
    from live_moves import motion_key
    from live_throw import positioned
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from reactions import face_left


CRANE, PUPPET, BARREL, BEAR = 44, 64, 65, 67


def _opponents(s, c, m):
    group = {}
    visible = {a.get("slot") for a in (*s.get("enemies", ()), *s.get("edge_attacks", ()))}
    for k in range(28, 36):
        actor, body = c.get(k, {}), m.get(k, {})
        if not actor.get("hp"):
            continue
        role = actor.get("role")
        if role == 56 and k-27 not in visible:  # oil river bridge record
            continue
        if not positioned(body) or role != actor.get("form"):
            return
        if role == CRANE and actor["hp"] == 1 and body["mode"] == 1:
            continue
        group[k] = role
    return group


def _target(s, c, m, group):
    phase = s.get("phase_byte")
    roles = set(group.values())
    if s.get("second_boss") or BARREL in roles:
        return
    if phase == 8 and roles == {BEAR} and not s.get("boss"):
        return BEAR
    if phase == 5 and PUPPET in roles and not s.get("boss"):
        return PUPPET
    if (phase == 2 and roles == {CRANE} and len(group) == 1
            and (s.get("boss") or {}).get("name") in (None, "左慈")):
        k = next(iter(group))
        if c[k]["hp"] > 1 and m[k]["vertical_offset"] <= -24:
            return CRANE


def _opening(s, m, group, target):
    p, me = s["players"][2], m[37]
    selected = item_ready(s, 2, HALBERD, 1)
    if target == PUPPET:
        # In the secret room the four puppets wait together before waking.
        return selected and sum(role == PUPPET for role in group.values()) == 4 and all(
            m[k]["mode"] == 1 if role == PUPPET else abs(m[k]["world_x"]-me["world_x"]) > 180
            for k, role in group.items())
    if target == BEAR:
        # The two heroes still walk automatically on the 99-count entrance.
        timer = s.get("timer_hint")
        return (type(timer) is int and 5 < timer <= 30
                and all(m[k]["mode"] in (0, 1, 2, 8) and abs(m[k]["world_x"]-me["world_x"]) >= 176
                        for k in group))
    if target == CRANE:
        bird = m[next(iter(group))]
        return (p.get("gauge_full") == 0 and bird["mode"] == 2
                and -100 <= bird["vertical_offset"] <= -64
                and (110 if selected else 190) <= abs(bird["world_x"]-me["world_x"]) <= 340
                and abs(bird["world_y"]-me["world_y"]) <= 32)
    return False


def _can_restore(m, group):
    me = m[37]
    return all(m[k]["mode"] in (0, 1, 8) or abs(m[k]["world_x"]-me["world_x"]) > 172
               or abs(m[k]["world_y"]-me["world_y"]) > 45 for k in group)


class TombWeapon:
    def __init__(self):
        self.swap = Swap()
        self.used = set()
        self.attack = self.role = None
        self.ready_since = None

    def poll(self, f, s, c, m, keys, busy):
        p = (s.get("players") or {}).get(2, {})
        if (not self.swap.active and (busy or not p or p.get("open_panel")
                or p.get("character_id") != 11 or c.get(37, {}).get("role") != 13
                or c[37].get("form") != 13 or not c[37].get("hp")
                or s.get("transition") or s.get("prompt") or s.get("pause_combat")
                or s.get("position_suspended") or not positioned(m.get(37, {})))):
            self.attack = None
            return
        if not self.swap.active and not (self.swap.holding(p, SPEAR) or self.swap.holding(p, HALBERD)):
            return
        group = _opponents(s, c, m)
        role = _target(s, c, m, group) if group else None
        held = self.swap.holding(p, HALBERD)
        # A returning 28A can report mode 2 several ticks before C starts
        # opening a wheel. Let ordinary steps resume before a fresh selection.
        if m.get(37, {}).get("mode") != 2 or m[37].get("vertical_offset"):
            self.ready_since = None
        elif getattr(self, "ready_since", None) is None:
            self.ready_since = f
        # The crane's one-HP departing body identifies the empty passage to
        # the bears. The first bear can already be swinging by the time the
        # forced walk ends. Only a preselected spare is quick enough here.
        departing = (group == {} and not s.get("second_boss")
                   and s.get("phase_byte") in (2, 8) and s.get("section_signal") in (5, 6, 7)
                   and any(c.get(k, {}).get("role") == CRANE and c[k].get("hp") == 1
                           and m.get(k, {}).get("mode") == 1 for k in range(28, 36)))
        passage = departing and not s.get("boss")
        if departing and held and self.role in (CRANE, BEAR):
            # Keep the same weapon into the next fight, even while the crane
            # nameplate lingers. A double exchange can miss the food drop.
            self.role = role = BEAR
        elif passage and (self.role == BEAR or item_ready(s, 2, HALBERD, 1)):
            role = BEAR
        if group and BARREL in group.values():
            self.used.discard(CRANE)
        if self.swap.active:
            goal = self.swap.target
        elif held and self.role != role:
            goal = SPEAR
            if (not item_ready(s, 2, SPEAR, 1) and
                    (self.ready_since is None or f - self.ready_since < 3)):
                goal = None
        elif not held and role and role not in self.used and (passage or _opening(s, m, group, role)):
            goal = HALBERD
        else:
            goal = None
        if goal is not None:
            if goal == HALBERD and not self.swap.active:
                self.role = role
            safe = not busy and group is not None and positioned(m.get(37, {}))
            if safe:
                safe = (self.role == role if goal == HALBERD else _can_restore(m, group))
            if not self.swap.active and any(k & (C | D) for k in keys):
                safe = False
            pad = self.swap.poll(f, s, c, m, goal, safe=safe)
            if pad is not None:
                return self.swap.label, (keys[0], pad)
            if self.swap.holding(p, goal):
                self.used.add(self.role)
                if goal == SPEAR:
                    self.role = None
                held = goal == HALBERD
        if not held or keys[1] & (C | D) or keys[1] & A and keys[1] & B:
            return
        if group and role == self.role and role is not None:
            order = self._fight(f, s, m, keys, [k for k in group if group[k] == role])
            if role == BEAR and self._give_room(c, m, group, keys):
                return "白熊在后方，孔明回靠让赵云脱离边界", (LEFT, order[1][1] if order else keys[1])
            return order
        # The true halberd blocks 236B, 46B and 28B. Keep A+B available.
        if keys[1] & B and keys[1] & (LEFT | RIGHT | UP):
            return "等待安全切枪，保留气量", (keys[0], 0)

    @staticmethod
    def _give_room(c, m, group, keys):
        # If both seats are against opposite edges, Zhao Yun cannot reach
        # the last bear behind him. Walk the leading seat back into range.
        lead, rear = m.get(36, {}), m[37]
        return (len(group) == 1 and c[next(iter(group))]["hp"] <= 34
                and c.get(36, {}).get("role") == 5 and c[36].get("hp")
                and positioned(lead) and lead["mode"] == 2 and not lead["vertical_offset"]
                and not keys[0] & (A | B | C | D) and keys[0] & RIGHT
                and lead["world_x"]-rear["world_x"] > 96
                and m[next(iter(group))]["world_x"] < rear["world_x"])

    def _fight(self, f, s, m, keys, targets):
        me = m[37]
        x, y = me["world_x"], me["world_y"]
        if self.attack:
            start, slot, side = self.attack
            age = f - start
            if slot in targets and 0 <= age < 8 and me["mode"] in (2, 3, 6):
                return "血赵云持戟大鹏展翅", (keys[0], motion_key("28A", side, age))
            self.attack = None
        if me["mode"] != 2 or me["vertical_offset"]:
            return
        target = min(targets, key=lambda k: abs(m[k]["world_x"]-x) + 2*abs(m[k]["world_y"]-y))
        foe = m[target]
        dx, dy = foe["world_x"] - x, foe["world_y"] - y
        side = LEFT if dx < 0 else RIGHT
        radius = 108 if self.role == CRANE else 102
        if abs(dy-4) > 12:
            step = (DOWN if dy > 4 else UP) | (side if abs(dx) > radius+30 else 0)
        elif abs(dx) > radius or face_left(s, s["players"][2]) != (dx < 0):
            step = side
        elif self.role == PUPPET:
            return "密室木人，血赵云持戟向前点攻", (keys[0], side | A)
        elif foe["mode"] == 8 and (foe["vertical_offset"] < -96 or not foe["vertical_offset"]):
            step = 0
        else:
            self.attack = f, target, side
            return "血赵云持戟大鹏展翅", (keys[0], DOWN)
        return "血赵云持戟对齐脚线", (keys[0], step)
