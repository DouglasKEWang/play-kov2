"""China 204 N, chapter four. Let the spear meet the opening four riders."""
if __package__:
    from .live_moves import motion_key
    from .live_special import SPEARS
    from .pgm import DOWN, LEFT, RIGHT, UP
    from .reactions import face_left, ready
else:
    from live_moves import motion_key
    from live_special import SPEARS
    from pgm import DOWN, LEFT, RIGHT, UP
    from reactions import face_left, ready


def _line(s, combat, motion, spear, *, starting):
    """Confirm a lead horse and three trailing bodies on the spear user's left."""
    x, y = spear.get("world_x"), spear.get("world_y")
    if type(x) is not int or type(y) is not int:
        return ()
    riders = {}
    for e in s.get("enemies", ()):
        n = e.get("slot")
        if type(n) is not int or not 1 <= n <= 8 or e.get("is_boss"):
            continue
        a, m = combat.get(n+27, {}), motion.get(n+27, {})
        u, v = m.get("world_x"), m.get("world_y")
        if (a.get("role") != 52 or (a.get("hp") or 0) < 70 or m.get("mode") not in (1, 2, 3)
                or m.get("vertical_offset") != 0 or type(u) is not int or type(v) is not int
                or not 0 <= u < x or abs(v-y) > 36):
            continue
        riders[n] = x-u, abs(v-y), m["mode"]
    if len(riders) != 4:
        return ()
    (gap, lane, mode), *rear = sorted(riders.values())
    # At the left edge a newly allocated slot can briefly report 65534.
    # Wait until the last horse is really in view, but allow for the six
    # direction frames needed before B. Never begin on the dialogue alone.
    if (mode not in (2, 3) or lane > 16 or not (180 if starting else 140) <= gap <= 225
            or rear[0][0]-gap < 56 or rear[-1][0] > 350):
        return ()
    return tuple(sorted(riders))


class CrossingCover:
    """One 日月双华 or a short lane change without taking over Kongming."""

    def __init__(self):
        self.frame = self.casting = self.identity = None
        self.step = None
        self.retry = 0

    def poll(self, f, s, combat, motion, keys, *, guarded=(), busy=False):
        cast = self.casting if self.frame == f-1 else None
        step = getattr(self, "step", None) if self.frame == f-1 else None
        self.step = None
        self.frame, self.casting = f, None
        players = s.get("players") or {}
        # A surviving rider may already be charging back from the right.
        # Once the spear is below its lane, don't steer back into the lance
        # just because the opening smoke gave Kongming a different target.
        cam = (s.get("camera") or {}).get("x")
        if (combat and motion and not busy and 2 not in guarded and len(keys) == 2 and keys[1] in (UP, UP | RIGHT)
                and (s.get("chapter"), s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal")) == (4, 4, 0, 0)
                and set(players) == {1, 2} and not cast and not step and s.get("sprites")
                and not any(s.get(k) for k in ("boss", "second_boss", "prompt", "transition", "pause_combat", "position_suspended"))
                and type(cam) is int and 0 <= cam <= 120
                and all(players[j].get("character_id") == role and ready(players[j]) and players[j].get("panel_closed")
                        for j, role in ((1, 5), (2, 11)))
                and players[2].get("weapon_id_hint") in SPEARS and motion.get(37, {}).get("mode") == 2
                and motion[37].get("vertical_offset") == 0 and combat.get(37, {}).get("form") == 13):
            spear = motion[37]
            for j in range(28, 36):
                t = motion.get(j, {})
                if (combat.get(j, {}).get("role") == 52 and combat[j].get("hp") and t.get("mode") == 3
                        and type(t.get("world_x")) is int and type(t.get("world_y")) is int
                        and type(spear.get("world_x")) is int and type(spear.get("world_y")) is int
                        and -30 <= t["world_x"]-spear["world_x"] <= 160
                        and 15 <= spear["world_y"]-t["world_y"] <= 34):
                    return (keys[0], 0), "骑兵从右侧回冲，血赵云留在枪线下方"
        if (busy or 2 in guarded or len(keys) != 2 or keys[1] & ~(LEFT | RIGHT | UP | DOWN)
                or (s.get("chapter"), s.get("phase_byte")) != (4, 0)
                or s.get("section_signal") not in (0, 5)
                or (s.get("camera") or {}).get("x") not in ((0, 8) if step else (0,))
                or set(players) != {1, 2} or any(s.get(k) for k in
                    ("boss", "second_boss", "prompt", "transition", "pause_combat", "position_suspended"))
                or not s.get("sprites") or not combat or not motion
                or any(a.get("hp") and (a.get("role") or 0) < 50
                       for i, a in combat.items() if 28 <= i <= 35)):
            return
        for seat, char, role in ((1, 5, 5), (2, 11, 13)):
            p, a = players[seat], combat.get(35+seat, {})
            if (p.get("character_id") != char or not ready(p) or not p.get("panel_closed")
                    or a.get("role") != role or a.get("form") != role or not a.get("hp")):
                return
        p, spear = players[2], motion.get(37, {})
        bars = p.get("gauge_full")
        if (p.get("weapon_id_hint") not in SPEARS or not face_left(s, p)
                or spear.get("vertical_offset") != 0):
            return
        identity = p.get("lives_with_current"), p["weapon_id_hint"], combat[37]["hp"]
        if (not cast and bars == 1 and spear.get("mode") == 2 and not guarded
                and s.get("section_signal") == 0 and players[1].get("gauge_full") in (2, 3, 4, 5)
                and players[1].get("lives_with_current") == identity[0] == 1
                and max(combat[i]["hp"] for i in (36, 37)) <= 32
                and (step or not keys[0] & ~(LEFT | RIGHT | UP | DOWN))):
            # With one bar, do not begin ↓↙←B. Split the pair vertically as
            # Kongming intercepts, then let normal guard take over immediately.
            targets = _line(s, combat, motion, spear, starting=step is None)
            if not targets:
                return
            lead = max((motion[27+i] for i in targets), key=lambda body: body["world_x"])
            gap = lead["world_y"] - spear["world_y"]
            if step is None:
                if f < self.retry or not 5 <= gap <= 10:
                    return
                step = f, targets, identity
                self.retry = f + 180
            age = f - step[0]
            if age < 8 and -1 <= gap <= 10 and step[1:] == (targets, identity):
                self.step = step
                return (keys[0], DOWN if age < 4 else DOWN | LEFT), "血赵云移向下路，与孔明错线拦截四骑"
            return
        if not cast:
            if f < self.retry or bars not in (2, 3, 4, 5) or spear.get("mode") != 2:
                return
            targets = _line(s, combat, motion, spear, starting=True)
            if not targets:
                return
            self.identity = identity, bars
            cast = f, LEFT, "236B", targets
            self.retry = f+180
        start, side, move, targets = cast
        age = f-start
        pad = motion_key(move, side, age)
        if pad is None or identity != self.identity[0]:
            return
        if age <= 6:
            if (spear.get("mode") != 2 or bars != self.identity[1]
                    or age and _line(s, combat, motion, spear, starting=False) != targets):
                return
        elif spear.get("mode") not in (2, 6) or bars not in (self.identity[1], self.identity[1]-1):
            return
        self.casting = cast
        return (keys[0], pad), "血赵云日月双华拦截四骑"
