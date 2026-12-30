"""Jiangxia approach for ordinary Kongming and Blood Zhao Yun (China 204)."""
if __package__:
    from .live_throw import positioned
    from .pgm import A, B, C, LEFT, RIGHT, UP, DOWN
    from .reactions import face_left, ready
else:
    from live_throw import positioned
    from pgm import A, B, C, LEFT, RIGHT, UP, DOWN
    from reactions import face_left, ready


def _pair(s, combat, motion, started=False):
    players = s.get("players") or {}
    if (set(players) - {1, 2} or not started and set(players) != {1, 2}
            or any(combat.get(k, {}).get("hp") for k in (38, 39))
            or s.get("prompt") or s.get("transition") or s.get("second_boss")):
        return False
    for seat, hero, role in ((1, 5, 5), (2, 11, 13)):
        p = players.get(seat) or {}
        actor = combat.get(35 + seat, {})
        if not p and started and (not actor.get("hp") or motion.get(35 + seat, {}).get("mode") == 1):
            continue
        if (not started and (actor.get("hp") or 0) <= 0
                or p.get("character_id") != hero or actor.get("role") != role
                or actor.get("form") != role or not started and p.get("open_panel")
                or not positioned(motion.get(35 + seat, {}))):
            return False
    return True


def bridge(s, combat, motion):
    """The camera faces the bridge on the left after leaving the fenced hut."""
    if ((s.get("chapter"), s.get("phase_byte"), s.get("section_signal")) != (3, 3, 8)
            or not _pair(s, combat, motion) or s.get("boss") or s.get("drops")
            or s.get("chests") or any(combat.get(k, {}).get("hp") for k in range(28, 36))):
        return False
    camera_x = (s.get("camera") or {}).get("x")
    return (type(camera_x) is int and camera_x >= 1090
            and all(motion[k]["world_x"] >= 1240 and motion[k]["mode"] == 2
                    and not motion[k]["vertical_offset"] for k in (36, 37)))


class RiverRiders:
    """Intercept the opening quartet when the caster is out of meter."""
    def __init__(self):
        self.last = self.start = self.smash = self.second = None
        self.paid = self.hit = False

    @staticmethod
    def _strike(age, face, button):
        # These longer quarter circles also work while walking out of the upper lane.
        if age < 4:
            return DOWN
        if age < 8:
            return DOWN | face
        return face | button if age < 13 else 0

    def poll(self, f, s, c, m):
        if (s.get("chapter") != 4 or s.get("phase_byte") != 0 or s.get("section_signal") not in (10, 0)
                or any(s.get(k) for k in ("boss", "pause_combat", "position_suspended"))
                or not m or not s.get("sprites") or not _pair(s, c, m)
                or self.last is not None and f != self.last + 1):
            return
        group = [k for k in range(28, 36) if (c.get(k, {}).get("hp") or 0) > 0]
        if not group or any(c[k].get("role") != 52 or not positioned(m.get(k, {})) for k in group):
            return
        players = s["players"]
        spear, caster = m[37], m[36]
        x, y = spear["world_x"], spear["world_y"]
        health = c[36]["hp"], c[37]["hp"]
        total = sum(c[k]["hp"] for k in group)
        if self.start is None:
            if (len(group) != 4 or s["section_signal"] != 10 or not 0 < health[0] <= 32
                    or players[1].get("gauge_full") != 0 or players[2].get("gauge_full") != 2
                    or players[2].get("weapon_id_hint") != "0x0243" or not face_left(s, players[2])
                    or not all(p.get("lives_with_current") == 1 and ready(p) for p in players.values())
                    or any(m[i]["mode"] != 2 or m[i]["vertical_offset"] for i in (36, 37))
                    or not 120 <= y <= 195 or abs(y-caster["world_y"]) > 40
                    or not 260 <= x <= 420 or abs(x-caster["world_x"]) > 80):
                return
            # The last rider may still be behind the left edge (unsigned x).
            incoming = [(x-m[k]["world_x"], abs(y-m[k]["world_y"])) for k in group]
            if (sum(0 < dx <= 410 and dy <= 56 for dx, dy in incoming) < 3
                    or not any(160 <= dx <= 256 and dy <= 32 for dx, dy in incoming)):
                return
            self.health, self.life, self.start = health, total, f
        self.paid |= players[2].get("gauge_full") == 1
        self.hit |= total < self.life
        elapsed = f-self.start
        if (health != self.health or elapsed > 540 or elapsed > 18 and not self.paid
                or elapsed > 79 and not self.hit or self.second is not None and f-self.second > 146):
            return
        if self.second is not None and f-self.second < 14 and (
                not face_left(s, players[2]) or len(group) < 2 or players[2].get("gauge_full") != 1):
            return
        self.last = f
        key = self._caster(f, caster, m, group)
        if (self.second is None and elapsed >= 13 and self.paid and self.hit and spear["mode"] == 2
                and not spear["vertical_offset"] and players[2].get("gauge_full") == 1
                and face_left(s, players[2])
                and sum(45 < x-m[k]["world_x"] <= 202 and abs(y-m[k]["world_y"]) <= 48
                        for k in group) >= 2):
            self.second = f
        if self.second is None:
            return "血赵云日月双华拦骑兵，普通孔明走上沿", key, self._strike(elapsed, LEFT, B)
        age = f-self.second
        return "骑兵重新聚拢，血赵云错线再放日月双华", key, UP if age < 6 else self._strike(age-6, LEFT, B)

    def _caster(self, f, caster, m, group):
        x, y = caster["world_x"], caster["world_y"]
        if self.smash is None:
            if not self.hit or not any(0 < x-m[k]["world_x"] <= 232 and abs(y-m[k]["world_y"]) < 21
                                       and m[k]["mode"] in (2, 3) for k in group):
                return UP
            self.smash, self.side = f, LEFT
        if f-self.smash >= 43 and caster["mode"] == 2:
            near = min(group, key=lambda k: abs(x-m[k]["world_x"]))
            dx = x-m[near]["world_x"]
            if -120 <= dx <= 200 and abs(y-m[near]["world_y"]) <= 34:
                self.smash, self.side = f, LEFT if dx >= 0 else RIGHT
        return self._strike(f-self.smash, self.side, A)


class RiverFight:
    """Track the actual body through clones, health-bar lag and off-screen movement."""

    def __init__(self):
        self._reset()

    def _reset(self):
        self.last = self.tick = self.origin = self.arrival = None
        self.stocked = False
        self.queue = {1: [], 2: []}
        self.health, self.last_bar, self.dash = {}, {}, {}
        self.pads = (0, 0)

    def poll(self, f, s, combat, motion):
        body = combat.get(28, {})
        target = motion.get(28, {})
        panel = s.get("boss") or {}
        if (self.last is not None and f != self.last + 1) or (
                (s.get("chapter"), s.get("phase_byte")) != (3, 2)
                or s.get("section_signal") not in (4, 5, 6, 7)
                or panel.get("name") != "司马懿" or panel.get("slot") not in (None, 1)
                or body.get("role") != 23 or type(body.get("hp")) is not int or not 0 < body["hp"] <= 704
                or not positioned(target) or not _pair(s, combat, motion, self.last is not None)):
            if self.last is not None:
                self._reset()
            return
        self.last = f
        # With a charged attack we can interrupt as he comes down. Otherwise
        # keep climbing for one more input before the two escorts engage.
        if body["hp"] == 704 and target["mode"] == 1:
            self.origin = self.tick = None
            self.arrival = f
            self.stocked = (s.get("players", {}).get(1, {}).get("gauge_full") or 0) > 0
        if self.arrival is not None and f - self.arrival <= (0 if self.stocked else 3) and body["hp"] == 704:
            return UP | RIGHT, UP | RIGHT
        if self.origin is None:
            self.origin = f
        # A direction or button is held for three frames. Check the fight and
        # seat identity on every intervening frame, including hit stop.
        if self.tick is None or f - self.tick >= 3:
            self.tick = f
            self.pads = tuple(self._choose(i, f, s, combat, motion) for i in (1, 2))
        return self.pads

    def _issue(self, seat, *steps):
        buttons = [key for key, ticks in steps for _ in range(ticks)]
        self.queue[seat] = buttons[1:]
        return buttons[0]

    def _choose(self, seat, f, s, combat, motion):
        hero = combat.get(35 + seat) or {}
        if not hero.get("hp") or seat not in s.get("players", {}):
            return 0
        here = motion[35 + seat]
        if hero["hp"] < self.health.get(seat, 0):
            self.queue[seat].clear()
        self.health[seat] = hero["hp"]
        if self.queue[seat]:
            return self.queue[seat].pop(0)
        player = s["players"][seat]
        if player.get("open_panel"):
            return C if (f - self.origin) % 24 == 0 else 0
        target = motion[28]
        x, y = here["world_x"], here["world_y"]
        dx, dy = target["world_x"] - x, target["world_y"] - y
        side, lane = (LEFT if dx < 0 else RIGHT), (UP if dy <= 0 else DOWN)
        foe, z, mode = target["mode"], target["vertical_offset"], here["mode"]
        if mode in (8, 10, 12):
            return 0
        if combat[28]["hp"] == 704 and z < -80:
            return (UP if y > 163 else 0) | (RIGHT if x < 1860 else 0)
        if mode not in (2, 3, 6) or (mode != 2 and foe == 8 and z < -50):
            return 0
        gap, distance = abs(dy), abs(dx)
        if distance > 160:
            if mode == 2 and distance > 224 and f - self.dash.get(seat, f - 90) > 45:
                self.dash[seat] = f
                return self._issue(seat, (side, 1), (0, 1), (side | (lane if gap > 24 else 0), 5))
            return side | (lane if gap > 14 else 0)
        if (mode == 2 and foe in (2, 3) and distance < 150 and gap < 15
                and (player.get("gauge_full") or 0) > 0 and f - self.last_bar.get(seat, f - 600) > 170):
            self.last_bar[seat] = f
            return self._issue(seat, (RIGHT if side == LEFT else LEFT, 1), (side | B, 1), (0, 6))
        if distance <= 88 and foe == 3 and gap <= 16 and z == 0 and mode == 2:
            return self._issue(seat, (side | C, 3), (0, 1))
        if gap > (11 if distance > 36 else 13):
            return lane | (side if distance > 80 else 0)
        if distance > (69 if seat == 1 else 90):
            return side
        if (mode == 2 and player.get("position_valid") and s.get("sprites")
                and face_left(s, player) == (side == RIGHT)):
            return side
        if seat == 1:
            return self._issue(seat, (side | A, 1), (0, 2))
        return self._issue(seat, (DOWN, 1), (UP | A, 1), (0, 5))
