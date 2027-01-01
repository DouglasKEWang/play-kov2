"""Wu chapter six after carrying the true halberd through the palace."""
from collections import Counter

if __package__:
    from .kov2_state import item_ready
    from .live_endgame import Endgame
    from .live_halberd import HALBERD, SPEAR
    from .live_halberd_cave import HalberdCave
    from .live_items import XIAHOU_SEAL
    from .live_landing_bottle import LandingBottle
    from .live_mountain_gate import _palisades
    from .live_moves import motion_key
    from .live_select import Select
    from .live_throw import GOLD, bag, positioned, standing
    from .live_tomb_weapon import BARREL, BEAR, CRANE, TombWeapon
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
    from kov2_state import item_ready
    from live_endgame import Endgame
    from live_halberd import HALBERD, SPEAR
    from live_halberd_cave import HalberdCave
    from live_items import XIAHOU_SEAL
    from live_landing_bottle import LandingBottle
    from live_mountain_gate import _palisades
    from live_moves import motion_key
    from live_select import Select
    from live_throw import GOLD, bag, positioned, standing
    from live_tomb_weapon import BARREL, BEAR, CRANE, TombWeapon
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from reactions import face_left


class HalberdPass(TombWeapon):
    """One weapon owner across the bridge, the tomb and both final bosses."""

    def __init__(self, ai, swap):
        super().__init__()
        self.swap = swap
        if not hasattr(ai, "endgame"):
            ai.endgame = Endgame()
        ai.endgame.weapon = self
        self.mode = "mountain"
        self.seen, self.kills, self.previous = set(), Counter(), {}
        self.stable = 0
        self.bead = self.captain = self.gate = None
        self.gate_moves = {}
        self.cleared = False
        self.bottle = LandingBottle()
        self.cave = HalberdCave()
        self.rack = self.seal = self.kings = None
        self.retry = 0

    def poll(self, f, s, c, m, keys, busy):
        # Endgame still checks projectiles and landing hazards. Leave all
        # exchanges to decide(), once the baseline controls are available.
        return None

    def _observe(self, s, c, m):
        self.group, self.visible = {}, set()
        if s.get("chapter") != 6:
            return
        phase = s.get("phase_byte")
        live = {j: c[j]["role"] for j in range(28, 36)
                if c.get(j, {}).get("hp") and c[j].get("role") is not None}
        for j, role in self.previous.items():
            if c.get(j, {}).get("role") == role and c[j].get("hp") == 0:
                self.kills[role] += 1
        self.previous = live
        self.seen.update(live.values())
        me = m.get(37, {})
        self.stable = self.stable + 1 if me.get("mode") == 2 and me.get("vertical_offset") == 0 else 0
        if not positioned(me):
            return
        self.visible = {e["slot"]+27 for e in (*(s.get("enemies") or ()), *(s.get("edge_attacks") or ()))
                        if type(e.get("slot")) is int and 1 <= e["slot"] <= 8}
        # Old rooms can retain live HP offscreen. Keep every visible slot,
        # including edge cues, and the incoming waves in the current room.
        room = {2: (64, BARREL, CRANE, 71, 72), 4: (55, 56, 63, 68), 8: (BEAR, CRANE, 9, 22)}
        for j, role in live.items():
            body = m.get(j, {})
            if not positioned(body):
                continue
            if j not in self.visible and (role in (48, 56, 58, 59)
                    or phase in room and role not in room[phase]
                    or abs(body["world_x"]-me["world_x"]) > 450):
                continue
            if role == CRANE and c[j]["hp"] == 1 and body["mode"] == 1:
                continue
            self.group[j] = role
        roles = set(self.group.values())
        if self.mode == "mountain" and (42 in self.seen or self.kills[47] and not roles & {47, 48}):
            self.mode = "elephant"
        if self.kills[45] or phase in (2, 4, 8):
            self.mode = "river"
        if phase == 8 and self.kills[BEAR] >= 3 and BEAR not in roles:
            self.mode = "kings"

    def _safe(self, s, m):
        q = m[37]
        after = (self.kills[45] and s.get("phase_byte") == 0 and s.get("section_signal") == 1
                 and (s.get("timer_hint") or 0) > 15)
        for j, role in self.group.items():
            h = m[j]
            dx, dy = abs(h["world_x"]-q["world_x"]), abs(h["world_y"]-q["world_y"])
            if after:
                if h["mode"] not in (0, 1, 8) and dx <= 124 and dy < 35:
                    return False
            elif h["mode"] in (0, 1, 8) and (dy >= 40 or dx >= 96):
                continue
            elif not (role == 42 and h["mode"] == 1) and dx < 160 and dy < 42:
                return False
        return True

    def _gate(self, f, s, c, m):
        p, q = s["players"][1], s["players"][2]
        a, b = m[36], m[37]
        if 47 in self.seen:
            if self.captain is not None and f-self.captain < 10:
                return "双排枪兵，孔明金珠配血赵云长枪阵", (0, motion_key("82B", RIGHT, f-self.captain) or 0)
            if (self.captain is None and self.group.get(28) == 47 and standing(p, a) and standing(q, b)
                    and item_ready(s, 1, GOLD) and face_left(s, p) is False and q.get("gauge_full")
                    and 100 <= m[28]["world_x"]-a["world_x"] <= 280):
                self.captain = f
                return "队长前压，金珠掩护", (D, UP)
            return
        gates = _palisades(s)
        if self.kills[53] >= 3:
            if self.gate is None and gates and -20 < gates[0][0]-max(a["world_x"], b["world_x"]) < 295:
                self.gate = gates[0]
            if (self.gate and min(a["world_x"], b["world_x"]) < self.gate[0]+72
                    and all(role == 50 for role in self.group.values())):
                return "栅门向上避火", (self._breach(f, 36, a), self._breach(f, 37, b))
        if self.bead is not None and f-self.bead < 12:
            return "金珠配合持戟大鹏展翅", (0, motion_key("28A", RIGHT, f-self.bead) or 0)
        if self.bead is None and self.kills[60] and 53 not in self.seen and len(gates) == 2:
            ax, bx = gates[0][0]-a["world_x"], gates[0][0]-b["world_x"]
            if -24 <= ax < 150 and -24 <= bx < 150:
                if (ax <= 88 and bx <= 62 and standing(p, a) and standing(q, b)
                        and item_ready(s, 1, GOLD) and face_left(s, p) is False):
                    self.bead = f
                    return "上栅金珠配合持戟大鹏展翅", (D, DOWN)
                if (ax <= 88) != (bx <= 62):
                    return "上栅等同伴对线", (0 if ax <= 88 else RIGHT, 0 if bx <= 62 else RIGHT)

    def _breach(self, f, j, h):
        dx, dy = self.gate[0]-h["world_x"], h["world_y"]-self.gate[1]
        code, reach, delay, length = ("236A", 130, 39, 10) if j == 36 else ("28A", 115, 62, 9)
        last = self.gate_moves.get(j)
        if -18 < dx < reach and h["mode"] == 2 and (last is None or f-last > delay):
            self.gate_moves[j] = last = f
        if last is not None and f-last < length:
            return motion_key(code, RIGHT, f-last) or 0
        if dx > 160:
            return RIGHT | (UP if dy > -22 else DOWN if dy < -26 else 0)
        return RIGHT | (UP if dx > 8 and dy > -10 else 0)

    def _bridge(self, s, c, m, players):
        a, b = m[36], m[37]
        if s.get("section_signal") != 1 or not self.kills[45] or s.get("transition"):
            return
        if s.get("phase_byte") == 4:
            if max(a["world_x"], b["world_x"]) > 1700 and min(a["world_y"], b["world_y"]) <= 239:
                def descend(h):
                    x = h["world_x"]
                    return 0 if h["world_y"] > 239 else DOWN | (RIGHT if x < 1834 else LEFT if x > 1860 else 0)
                return "各自下桥，已经落下的松手", (descend(a), descend(b))
            return
        timer = s.get("timer_hint")
        if (s.get("phase_byte") != 0 or type(timer) is not int or timer > 11
                or self.swap.active or any(t.get("open_panel") for t in players.values())):
            return
        rear = min(a["world_x"], b["world_x"])
        if rear <= 1080:
            self.cleared = True
        elif (timer > 5 and not self.cleared and self.swap.confirmed == HALBERD
              and any(c.get(j, {}).get("role") == 58 and c[j].get("hp")
                      and positioned(m.get(j, {})) and m[j]["world_x"] < 1010 for j in range(28, 36))):
            return "桥前拉回离屏兵到视野", (LEFT, LEFT)
        if timer <= 6 and (rear >= 1370 or timer <= 4):
            def turn(h):
                x = h["world_x"]
                return (RIGHT if x < 1855 else LEFT if x > 1880 else 0) | (DOWN if h["world_y"] < 232 or x >= 1820 else 0)
            return "桥口先对准缝隙再向下", (turn(a), turn(b))

    def _fight_group(self, f, s, c, m, keys, busy):
        if any(s.get(a) for a in ("prompt", "transition", "position_suspended", "pause_combat")):
            return
        if any(p.get("open_panel") for p in s["players"].values()):
            return
        if self.mode == "mountain":
            order = self._gate(f, s, c, m)
            if order is not None:
                return order
        if self.mode == "river" and s.get("phase_byte") == 2 and CRANE not in self.seen:
            order = self.cave.path(f, s, m, self.group, self.kills[BARREL])
            if order is not None:
                return order
        if keys[1] & (C | D) or keys[1] & B and keys[1] & A:
            return
        roles = set(self.group.values())
        close = (50, 51, 53, 63, BARREL, BEAR, CRANE)
        targets = [j for j, role in self.group.items() if role in close
                   or j in self.visible and role in (47, 48, 55, 56, 58, 59, 60, 68, 71, 72)]
        if targets and not busy:
            self.role = CRANE if roles == {CRANE} else BEAR
            order = self._fight(f, s, m, keys, targets)
            if roles == {BEAR} and self._give_room(c, m, self.group, keys):
                return "孔明回靠，让赵云接近后方白熊", (LEFT, order[1][1] if order else keys[1])
            if order is not None:
                return order
        if keys[1] & B and keys[1] & (LEFT | RIGHT | UP):
            return "持戟保留气量", (keys[0], 0)

    def _spare(self, f, s, m, keys):
        """Select the gun during the empty passage. Never press D before the kings."""
        if self.rack is None and self.stable >= 8 and not keys[1] & (A | B | C | D) and f >= self.retry:
            self.rack = Select(2, SPEAR, 1)
        if self.rack is not None and not self.rack.ready:
            pad = self.rack.poll(f, s, m)
            if self.rack.failed:
                self.rack, self.retry = None, f+25
            if pad is not None:
                return "鹤退先选枪格，继续持戟清白熊", (keys[0], pad)

    def _prepare(self, f, s, m):
        if s.get("prompt") or s.get("transition"):
            return
        p = s["players"][1]
        count = (bag(p) or {}).get(XIAHOU_SEAL, 0)
        if (self.seal is None and count and standing(p, m[36]) and p.get("panel_closed")
                and not s.get("pause_combat") and not s.get("position_suspended")):
            self.seal = Select(1, XIAHOU_SEAL, count)
        if self.seal is not None and not self.seal.ready and not self.seal.failed:
            pad = self.seal.poll(f, s, m)
            if pad is not None:
                return "三头白熊都已倒地，孔明预选夏侯惇令", (pad, 0)

    def _weapon(self, ai, f, s, c, m, keys):
        # A cleared captain permits staging, never a spear exchange. Wait
        # for the mounted or dismounted boss to occupy a live combat slot.
        goal = SPEAR if self.mode == "elephant" else HALBERD
        if not self.swap.active and self.swap.holding(s["players"][2], goal):
            return
        rider = next((j for j, role in self.group.items() if role in (42, 45)), None)
        if goal == SPEAR and rider is None and not self.swap.active:
            return
        safe = ((goal != SPEAR or rider is not None)
                and (self.swap.active or self.stable >= 3 and not (keys[0] | keys[1]) & (C | D)
                     and self._safe(s, m)))
        pad = self.swap.poll(f, s, c, m, goal, safe=safe)
        if pad is not None:
            ai.plans.pop(2, None)
            ai.chains.cancel(2, self.swap.label)
            lead = keys[0]
            if (self.swap.active and goal == SPEAR and rider is not None
                    and m[36]["world_y"] > m[rider]["world_y"] and lead & DOWN):
                lead = RIGHT
            return self.swap.label, (lead, pad)

    def _act(self, ai, f, s, c, m, keys):
        if self.mode == "kings":
            return self._prepare(f, s, m)
        players = s["players"]
        q = players[2]
        phase = s.get("phase_byte")
        busy = ai.tactics.items.active or ai.tactics.items.pending or ai.special.active
        if phase == 4 and s.get("section_signal") == 3:
            order = self.bottle.poll(f, s, c, m, keys, busy, swap=self.swap)
            if order is not None:
                return order
        order = self._weapon(ai, f, s, c, m, keys)
        if self.mode == "elephant":
            if 42 not in self.seen and not self.group and self.stable >= 3:
                gap = m[36]["world_x"]-m[37]["world_x"]
                if gap <= 68:
                    return "赵云让出前位，持戟看后排", (keys[0], RIGHT | DOWN if gap > 56 else 0)
            return order
        held = self.swap.holding(q, HALBERD)
        crane = phase == 2 and (CRANE in self.seen or self.kills[BARREL] >= 4)
        clear = not any(s.get(a) for a in ("transition", "position_suspended", "prompt"))
        if crane and held and clear:
            target = next((j for j, role in self.group.items() if role == CRANE and c[j]["hp"] > 1), None)
            intercept = self.cave.anti_air(f, s, c, m, target)
            if intercept is not None:
                return intercept
        if held and order is None:
            order = self._fight_group(f, s, c, m, keys, busy)
        if crane and held and clear:
            order = self.cave.air(f, s, m, self.group, target, keys, order[1] if order else keys) or order
        if phase in (2, 8) and BEAR not in self.seen and self.mode == "river":
            x = m[37]["world_x"]
            if x > 1350:
                order = self.cave.meal(f, s, c, m) or order
            if x > 1300 and held and self.kills[CRANE] and clear:
                order = self._spare(f, s, m, order[1] if order else keys) or order
        return self._bridge(s, c, m, players) or order

    def decide(self, ai, f, s, c, m):
        self._observe(s, c, m)
        tiger = getattr(getattr(ai, "mountain_ride", None), "spear_tiger", None)
        if tiger is not None and self.swap.confirmed == SPEAR:
            tiger.halberd_pass = True
        keys = ai._base_decision(f, s, c, m)
        if (self.kings is None and s.get("chapter") == 6 and s.get("phase_byte") == 8
                and any(c.get(j, {}).get("role") in (9, 22) and c[j].get("hp") for j in range(28, 36))):
            if __package__:
                from .live_halberd_kings import HalberdKings
            else:
                from live_halberd_kings import HalberdKings
            self.kings = HalberdKings(self.swap)
        if self.kings is not None:
            ret = self.kings.poll(f, s, c, m)
            if ret is not None:
                ai.label, one, two = ret
                return one, two
            return keys
        players = s.get("players") or {}
        if (s.get("chapter") != 6 or set(players) != {1, 2} or c.get(37, {}).get("role") != 13
                or not all(c.get(j, {}).get("hp") and positioned(m.get(j, {})) for j in (36, 37))):
            return keys
        order = self._act(ai, f, s, c, m, keys)
        if order is not None:
            ai.label, keys = order
        return keys
