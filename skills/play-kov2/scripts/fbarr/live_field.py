"""Short-lived visual contacts and single-owner ground chests, in world space."""
if __package__:
    from .pgm import A, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
    from pgm import A, DOWN, LEFT, RIGHT, UP
    from reactions import face_left


class Field:
    def __init__(self):
        self.frame = self.scene = self.box = None
        self.seen = {}
        self.infantry_seen = False
        self.missing = {}
        self.started = None

    def observe(self, f, state, combat, motion):
        scene = tuple(state.get(k) for k in ("chapter_signal", "phase_byte", "section_signal"))
        if (self.frame != f-1 or scene != self.scene or state.get("transition")
                or state.get("position_suspended") or state.get("prompt")):
            self.seen.clear()
            self.infantry_seen = False
            self.box = None
        self.frame, self.scene = f, scene
        self.missing.clear()
        visible = {e["slot"] + 27 for e in state.get("enemies", ())}
        for n in range(28, 36):
            enemy, foot = combat.get(n, {}), motion.get(n, {})
            role, hp = enemy.get("role"), enemy.get("hp")
            old = self.seen.get(n)
            if (not hp or type(role) is not int or role < 50 or not foot
                    or type(foot.get("world_x")) is not int or foot.get("mode") not in (1, 2, 3, 6, 8)):
                self.seen.pop(n, None)
            elif n in visible:
                self.infantry_seen |= role in (56, 60)
                self.seen[n] = role, hp, f
            elif old:
                # Reading a live but recycled slot is not a new visual lock.
                if old[0] != role or hp > old[1] or f - old[2] > 115:
                    del self.seen[n]
                elif foot["mode"] != 8:
                    self.missing[n] = foot["world_x"]

    def regroup(self, state, p):
        if not self.missing or state.get("boss") or state.get("exit_hint"):
            return
        cx = (state.get("camera") or {}).get("x")
        if cx is None:
            return
        x = p.get("center_x")
        if x is None or not any(not 14 <= wx-cx <= 434 for wx in self.missing.values()):
            return
        return (LEFT if x > 270 else RIGHT if x < 165 else 0), "残兵离屏，回中场等目标"

    def chest(self, state, free, targets, motion):
        # Timed rescues, treasury rooms and moving well chests have their
        # own higher-priority owners. Only a mapped, closed street box qualifies.
        if state.get("phase_byte") != 0 or state.get("boss") or state.get("second_boss"):
            return {}
        boxes = [o for o in state.get("chests", ()) if o.get("position_valid")
                 and o.get("style") in ("wood", "large") and o.get("world_x") is not None
                 and o.get("world_y") is not None]
        if not boxes:
            self.box = None
            return {}
        pairs = []
        for i, p in free.items():
            m = motion.get(i+35, {})
            x, y = m.get("world_x"), m.get("world_y")
            if m.get("mode") not in (2, 3) or m.get("vertical_offset") or x is None or y is None:
                continue
            if any(abs(e["center_x"]-p["center_x"]) < 125 and abs(e["lane_y"]-p["lane_y"]) < 29
                   and e["xywh"][3] >= 40 for e in targets):
                continue
            for o in boxes:
                dx, dy = o["world_x"]-x, o["world_y"]-y
                if abs(dx) > 168 or abs(dy) > 68:
                    continue
                key = i, o["world_x"], o["world_y"]
                cost = abs(dx) + 2*abs(dy)
                if self.box and self.box[0] == key:
                    cost -= 96
                pairs.append((cost, key, dx, dy))
        if not pairs:
            return {}
        _, key, dx, dy = min(pairs)
        if not self.box or self.box[0] != key:
            self.box = key, self.frame
            self.started = None
        age = self.frame-self.box[1]
        if age >= 110:
            return {}
        side = LEFT if dx < 0 else RIGHT
        actor = free[key[0]]
        if abs(dy) > 3:
            mask = DOWN if dy > 0 else UP
            if abs(dx) > 48:
                mask |= side
        elif abs(dx) < 19:
            mask = RIGHT if dx < 0 else LEFT
        elif (abs(dx) > (67 if actor.get("character_id") == 11 else 42)
              or face_left(state, actor) != (dx < 0)):
            mask = side
        else:
            if self.started is None:
                self.started = self.frame
            # An extra forward+A can launch the spearman over the lid.
            mask = A if (self.frame - self.started) % 10 < 3 else 0
        return {key[0]: (mask, "对准地面宝箱" if not mask & A else "打开地面宝箱")}
