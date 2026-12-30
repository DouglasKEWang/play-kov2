"""Right hold route, opt-in. Protect the sleeping guard from both players."""
if __package__:
    from .pgm import A, DOWN, LEFT, RIGHT, UP
    from .live_throw import positioned
else:
    from pgm import A, DOWN, LEFT, RIGHT, UP
    from live_throw import positioned


def _approach(body, x, y, reach):
    if body.get('mode') != 2 or body.get('vertical_offset'):
        return 0
    dx, dy = x - body['world_x'], y - body['world_y']
    return ((RIGHT if dx > 0 else LEFT) if abs(dx) > reach else 0) | (
        (DOWN if dy > 0 else UP) if abs(dy) > reach else 0)


def _sentry(s, combat, motion):
    guy, body = combat.get(31, {}), motion.get(31, {})
    # At the screen edge the combat slot is readable before the sprite.
    if (guy.get('role') != 58 or guy.get('hp') != 55
            or body.get('world_x') != 580 or body.get('world_y') != 162
            or body.get('mode') != 1 or body.get('vertical_offset')):
        return False
    icon = next((e.get('shape') for e in s.get('enemies', ()) if e.get('slot') == 4), None)
    return icon in (None, 0x4DA0A1, 0x4DA19E)


class RightHold:
    """Join the other seat in the hatch once the guard opens it himself."""
    def __init__(self):
        self.stage = 'off'
        self.pending = {36: [], 37: []}
        self.keys = 0, 0
        self.note = ''
        self.until = self.next = self.hold = 0
        self.last = None
        self.mobs = False
        self.gather = None

    def _yield(self):
        self.stage = 'done'
        self.pending = {36: [], 37: []}
        self.keys = 0, 0

    def _order(self, f, keys, note, ticks):
        self.next, self.keys, self.note = f + ticks, keys, note
        return keys, note

    def _protect(self, k, f, motion, foes):
        me = motion[k]
        if self.pending[k]:
            return self.pending[k].pop(0)
        if me["mode"] != 2 or me["vertical_offset"]:
            return 0
        x, y = me["world_x"], me["world_y"]
        # Stand well below and left of the guard, and hit only pursuers
        # that have left his lane. Never swing a fan at the lamps.
        if not foes or f < self.hold or x > 503:
            return _approach(me, 386 if k == 36 else 409, 236, 7)
        target = min(foes, key=lambda t: abs(motion[t]["world_x"]-x)
                     + 2*abs(motion[t]["world_y"]-y))
        tx, ty = motion[target]["world_x"], motion[target]["world_y"]
        dx, dy = tx - x, ty - y
        if abs(dx) > 102 or abs(dy) > 16 or ty < 186:
            aim = min(419, max(268, tx - 55 if dx >= 0 else tx + 55))
            return _approach(me, aim, max(203, ty), 7)
        face = RIGHT if dx >= 0 else LEFT
        if k == 37:
            self.pending[k] = [0, DOWN, UP | A, 0, 0, 0]
            return face
        self.pending[k] = [0, 0]
        return face | A

    def step(self, f, s, combat, motion):
        if self.stage == 'done':
            return
        room = s.get('chapter'), s.get('phase_byte')
        if room not in ((4, 8), (4, 17)):
            if room[0] and room[1] is not None and self.stage != 'off':
                self._yield()
            return
        if any(s.get(k) for k in ("transition", "prompt", "pause_combat", "position_suspended",
                                  "boss", "second_boss")):
            return
        if not combat or not motion or any(combat.get(k, {}).get("hp") for k in (38, 39)):
            return
        for k, role in ((36, 5), (37, 13)):
            ally, body = combat.get(k, {}), motion.get(k, {})
            if (not ally.get("hp") or ally.get("role") != role or ally.get("form") != role
                    or not positioned(body)):
                if self.stage != 'off':
                    self._yield()
                return
        if self.stage != 'off' and f > self.until:
            self._yield()
            return
        if room == (4, 17):
            if self.stage != 'hatch':
                return
            group = [motion.get(k, {}) for k in (36, 37)]
            keys = tuple(UP if abs(p["world_x"] - 580) <= 25 and p["mode"] == 2
                         and 160 <= p["world_y"] <= 193 else 0 for p in group)
            if any(keys):
                return keys, '先入舱的一席停手，另一席靠近上方舱口'
            if any(p.get('mode') == 1 for p in group):
                return (0, 0), '入舱跳下后等另一席合流'
            if all(p['world_x'] < 490 for p in group):
                # Do not split into unsupported corners before both guards enter.
                ambush = [motion.get(k, {}) for k in (28, 29) if combat.get(k, {}).get('hp')
                          and combat[k].get('role') == 59]
                if self.gather is None:
                    self.gather = f + 140
                front = min(p["world_x"] for p in group)
                closing = len(ambush) == 2 and all(
                    positioned(p) and abs(p["world_x"] - front) <= 12 for p in ambush)
                if (f < min(self.gather, self.until) and not closing
                        and all(p["mode"] == 2 for p in group)
                        and not any(p.get("mode") in (3, 6) for p in ambush)):
                    return (0, 0), '舱内先合流，等两名刀兵靠近再出手'
            self._yield()
            return
        if self.last is not None and f != self.last + 1:
            self.pending = {36: [], 37: []}
            self.next = f
        self.last = f
        if f < self.next:
            return self.keys, self.note
        foes = [k for k in range(28, 31) if combat.get(k, {}).get("hp") and positioned(motion.get(k, {}))
                and motion[k]["mode"] not in (0, 10, 11)]
        sleeper = _sentry(s, combat, motion)
        if self.stage == 'off':
            if sleeper:
                self.stage = 'protect'
                self.until, self.hold = f + 2400, f + 65
            elif (not foes and combat.get(31, {}).get('role') == 59 and combat[31].get('hp') == 0
                  and all(combat.get(i.get('slot', -1) + 27, {}).get('hp') == 0 for i in s.get('enemies', ()))
                  and s.get("section_signal") == 2 and (s.get("camera") or {}).get("x") == 0
                  and any(combat.get(k, {}).get("role") == 53 for k in (28, 29, 30))
                  and all(0 < motion[k]["world_x"] < 492 for k in (36, 37))):
                self.stage, self.until = 'approach', f + 450
            else:
                return
        if self.stage == 'approach':
            if sleeper:
                self.stage, self.until, self.hold = 'protect', f + 2400, f + 65
            elif foes:
                return
            else:
                keys = tuple(_approach(motion[k], 519, 238, 5)
                             if motion[k]["world_x"] < 514 else 0 for k in (36, 37))
                return self._order(f, keys, "清完两批，走下沿观察竖枪兵", 2)
        if self.stage == 'protect':
            if not sleeper:
                guy, body = combat.get(31, {}), motion.get(31, {})
                if (guy.get('role') != 58 or guy.get('hp') != 0 or not positioned(body)
                        or not 578 <= body["world_x"] <= 752 or not self.mobs):
                    self._yield()
                    return
                self.stage, self.hold, self.until = 'hatch', f + 111, f + 680
                self.pending = {36: [], 37: []}
            else:
                if foes:
                    self.mobs = True
                if self.mobs and not foes and not any(self.pending.values()):
                    keys = tuple(_approach(motion[k], 383 if k == 36 else 409, 239, 7)
                                 for k in (36, 37))
                    return self._order(f, keys, "离开竖枪兵的脚线，等他自己醒来", 3 if any(keys) else 6)
                keys = tuple(self._protect(k, f, motion, foes) for k in (36, 37))
                return self._order(f, keys, "只打靠近左下方的追兵，保住竖枪兵", 3)
        if self.stage == 'hatch':
            keys = []
            for k in (36, 37):
                p = motion[k]
                if f < self.hold:
                    key = _approach(p, 383 if k == 36 else 409, 239, 7)
                else:
                    key = DOWN if abs(p['world_x']-580) <= 22 and p['world_y'] <= 178 else _approach(
                        p, 580, 132, 4)
                keys.append(key)
            return self._order(f, tuple(keys), "爆开后，两人靠近竖枪兵原地的舱口",
                               3 if any(keys) else 6)
