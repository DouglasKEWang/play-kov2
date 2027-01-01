"""Spend one bar to stop verified snake poison in the Wu corridor or tomb."""
if __package__:
    from . import reactions
    from .live_moves import motion_key
    from .live_throw import positioned
    from .pgm import A, B, C, D, DOWN, RIGHT, UP
    from .solo_chifeng import SWORD
else:
    import reactions
    from live_moves import motion_key
    from live_throw import positioned
    from pgm import A, B, C, D, DOWN, RIGHT, UP
    from solo_chifeng import SWORD


TICK = 64


def _snakes(s, c, m):
    ps = s.get("players", {})
    room = s.get("chapter"), s.get("phase_byte"), s.get("section_signal")
    if (room not in ((5, 2, 3), (6, 2, 3), (6, 2, 4))
            or set(ps) != {1, 2} or ps[1].get("weapon_id_hint") != SWORD
            or any(s.get(k) for k in ("prompt", "transition", "pause_combat", "position_suspended", "boss"))):
        return
    for seat, hud, role in ((1, 5, 5), (2, 11, 13)):
        p, body = ps[seat], c.get(35+seat, {})
        if (body.get("role") != role or body.get("form") != role or not body.get("hp")
                or p.get("character_id") != hud or not p.get("lives_with_current")
                or p.get("form_hint") or not positioned(m.get(35+seat, {}))):
            return
    return {j for j in range(28, 36) if c.get(j, {}).get("role") == 72
            and c[j].get("form") == 72 and c[j].get("hp")}


def _safe(s, c, m, snakes, keys, ctrl, *, starting):
    routes = getattr(ctrl, "weapon_routes", None)
    if (not all(reactions.ready(p) and p.get("panel_closed") for p in s["players"].values())
            or m[36]["vertical_offset"] or keys[0] & (B | C | D) or keys[1] & (C | D)
            or s.get("hit_lanes") or (s.get("effects") or {}).get("shared_status_ticks")
            or ctrl.tactics.items.active or ctrl.tactics.items.pending or ctrl.tactics.moves
            or ctrl.special.active or ctrl.summon_follow or ctrl.relay.stage
            or 1 in ctrl.chains.active or 1 in ctrl.reaction or routes and routes.turtle.lotus):
        return False
    if s["chapter"] == 6:
        # A barrel or a hammer can be active before appearing in the sprite
        # list. Stay upstream of the spike crossing and check both flanks.
        a, b = m[36], m[37]
        if (not 0 <= a["world_x"] < 1100 or not 0 <= b["world_x"] < 1100
                or starting and (b["mode"] not in (2, 3, 6)
                                 or s["section_signal"] == 4 and b["vertical_offset"])):
            return False
        front, rear = (200, 110) if starting else (100, 65)
        return all(positioned(m.get(j, {})) and abs(a["world_x"]-m[j]["world_x"]) >= front
                   and abs(b["world_x"]-m[j]["world_x"]) >= rear
                   for j in range(28, 36) if c.get(j, {}).get("hp"))
    # The same retreating snake can alternate between body and edge sprites.
    slots = {j-27 for j in snakes}
    if any(e.get("slot") not in slots for e in (*s.get("enemies", ()), *s.get("edge_attacks", ()))):
        return False
    x = min(m[36]["world_x"], m[37]["world_x"])
    margin = 200 if starting else 110
    return all(positioned(m.get(j, {})) and 0 <= m[j]["world_x"] <= x-margin for j in snakes)


class Cure:
    # Practice pilots recorded before the tomb route lack these fields.
    chapter = seen = None

    def __init__(self):
        self.frame = self.cast = None
        self.chapter = self.seen = None
        self.hp, self.last_tick, self.poison = {}, {}, set()

    def _observe(self, f, c, m, recent):
        # China 204 exposes no poison flag through combat(). Use actual HP.
        # The bite and ordinary hits reset the evidence. A periodic point
        # while knocked down may start a pair but cannot confirm it alone.
        for i in (1, 2):
            now = c[35+i]["hp"]
            loss = self.hp.get(i, now) - now
            self.hp[i] = now
            elapsed = f-self.last_tick.get(i, f)
            if loss == 1 and (recent or elapsed == TICK):
                grounded = m[35+i]["mode"] in (2, 3) and not m[35+i]["vertical_offset"]
                if elapsed == TICK and (grounded or self.chapter == 6 and i in self.poison):
                    self.poison.add(i)
                else:
                    self.poison.discard(i)
                self.last_tick[i] = f
            elif loss or elapsed >= TICK:
                self.poison.discard(i)
                self.last_tick.pop(i, None)

    def poll(self, f, s, c, m, keys, controller):
        snakes = _snakes(s, c, m)
        if self.frame is not None and (self.frame != f-1 or self.chapter != s.get("chapter")):
            self.__init__()
        # In the tomb the last snake can die before the first point of
        # poison. Start evidence for at most one tick afterwards. Only
        # uninterrupted 64-frame losses can carry it through the barrels.
        if snakes:
            self.seen = f
        elif (snakes is None or s["chapter"] != 6 or self.seen is None
              or f-self.seen > TICK and not self.last_tick):
            if self.frame is not None:
                self.__init__()
            return
        self.frame, self.chapter = f, s["chapter"]
        self._observe(f, c, m, f-self.seen <= TICK)
        ps = s["players"]
        gas = ps[1].get("gauge_full")
        mode = m[36]["mode"]
        if self.cast is None:
            if not self.poison or not gas or mode != 2 or keys[0] & A:
                return
            # Leave a control move for the next fight. A single healthy
            # player loses only a few more points before the room changes.
            if len(self.poison) == 1:
                i = next(iter(self.poison))
                if (2*c[35+i]["hp"] >= (ps[i].get("hp_width") or 0)
                        or gas + (ps[2].get("gauge_full") or 0) < 2):
                    return
            if not _safe(s, c, m, snakes, keys, controller, starting=True) or not s.get("sprites"):
                return
            left = reactions.face_left(s, ps[1])
            if left is None:
                return
            # Come off the bottom rail before rolling down. Otherwise the
            # next forward+B at the spikes can leave the caster stranded.
            lift = self.chapter == 6 and s["section_signal"] == 4 and m[36]["world_y"] >= 240
            turn = left or lift or self.chapter == 6 and keys[0] & (UP | DOWN)
            self.cast = f+(6 if lift else 0)+(5 if turn else 0), gas
        start, before = self.cast
        age = f-start
        if (age >= 15 and gas == before-1 and mode == 6
                and (s.get("effects") or {}).get("shared_status_ticks")):
            self.__init__()
            return (0, keys[1]), "普通孔明恢复术出招，已耗一气"
        if (not self.poison or age > 21 or gas != before or mode not in ((2,) if age <= 12 else (2, 6))
                or not _safe(s, c, m, snakes, keys, controller, starting=False)
                or age == 0 and (not s.get("sprites") or reactions.face_left(s, ps[1]) is not False)):
            self.__init__()
            return
        key = RIGHT | UP if age < -5 else RIGHT if age < 0 else (motion_key("41236B", RIGHT, age) or 0)
        return (key, keys[1]), "普通孔明尝试恢复术解蛇毒"
