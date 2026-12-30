"""Long carts at Changban. Take a run-up on the upper lane and break the cart as a pair."""
if __package__:
    from .pgm import A, DOWN, LEFT, RIGHT, UP
    from .live_water import charge_keys
    from .reactions import ready
else:
    from pgm import A, DOWN, LEFT, RIGHT, UP
    from live_water import charge_keys
    from reactions import ready


def _rams(s, camera):
    for ram in s.get("road_carts", ()):
        rect = ram.get("xywh") or ()
        idx = ram.get("sprite_index")
        if (not ram.get("position_valid") or len(rect) != 4 or rect[2] != 288
                or type(rect[0]) is not int or not -288 < rect[0] < 448
                or type(ram.get("world_y")) is not int or type(idx) is not int
                or not 0 <= idx < len(s.get("sprites", ()))):
            continue
        x, y, w, h, pal, flip, shape = s["sprites"][idx]
        if (pal == 8 and flip == 1 and [x, y, w, h] == list(rect)
                and (shape, w, h) in ((0x781E31, 288, 73), (0x782357, 288, 76), (0x7828B3, 288, 74))):
            yield camera+x+16, ram["world_y"]


class CartPair:
    """Give both players room to double-tap. A stale or obstructed dash cannot spend an attack."""

    def __init__(self):
        self.since = self.target = self.last = self.attack = None
        self.done = False

    def _leave(self):
        self.done |= self.since is not None
        self.last = self.since = self.attack = self.target = None

    def poll(self, f, s, combat, motion, *, busy=False):
        if self.done:
            return
        camera = (s.get("camera") or {}).get("x")
        ps = s.get("players", {})
        if (busy or type(camera) is not int or set(ps) != {1, 2}
                or any(combat.get(k, {}).get("hp") for k in (38, 39))
                or (s.get("chapter"), s.get("phase_byte"), s.get("section_signal")) != (3, 1, 3)
                or any(s.get(k) for k in ("pause_combat", "prompt", "transition", "position_suspended",
                                           "boss", "second_boss"))):
            self._leave()
            return
        old = self.last
        if old and f != old[0]+1:
            self._leave()
            return
        feet = []
        for i, char, role in ((1, 5, 5), (2, 11, 13)):
            hero, body, p = combat.get(35+i, {}), motion.get(35+i, {}), ps[i]
            if (p.get("character_id") != char or not p.get("panel_closed") or not p.get("position_valid")
                    or (i == 2 and p.get("weapon_id_hint") != "0x0243") or p.get("form_hint")
                    or hero.get("role") != role or hero.get("form") != role or not hero.get("hp")
                    or type(body.get("world_x")) is not int or type(body.get("world_y")) is not int):
                self._leave()
                return
            feet.append((body["world_x"], body["world_y"]))
        rams = list(_rams(s, camera))
        if self.since is None:
            # Only risk a joint counter if the lead can die in three 16-HP
            # impacts and a follow-up after that impact could also drop the spear.
            if (ps[1].get("lives_with_current") != 1 or (ps[2].get("lives_with_current") or 0) < 2
                    or combat[36]["hp"] > 48 or combat[37]["hp"] > 24
                    or any(x-camera < 330 for x, y in feet) or abs(feet[0][1]-feet[1][1]) > 20
                    or any(combat.get(k, {}).get("hp") for k in range(28, 36))):
                return
            low = next((y for front, y in rams if all(20 < front-x <= 140 and 12 <= y-z <= 42
                                                       for x, z in feet)), None)
            if low is None:
                return
            self.since, self.target = f, low-80
        hp = combat[36]["hp"], combat[37]["hp"]
        self.last = f, feet, hp
        if f-self.since > 144:
            self._leave()
            return
        modes = (2,)
        if self.attack:
            start, lane, nose = self.attack
            age = f-start
            if age == 10:
                self._leave()
                return 0, 0
            if age == 9:
                # The first tap can already have started one player's attack.
                if not old or len(old) < 3 or old[2] != hp:
                    self._leave()
                    return
                modes = (2, 3)
            min_advance = 0 if age == 9 else 1
            closing = next((front for front, y in rams if y == lane and min_advance <= nose-front <= 12
                            and all(0 < front-x and abs(y-z) <= 16 for x, z in feet)), None)
            if closing is None:
                self._leave()
                return
            self.attack = start, lane, closing
        if any(not ready(ps[i]) or motion[35+i].get("mode") not in modes or motion[35+i].get("vertical_offset")
               for i in (1, 2)):
            self._leave()
            return
        if not self.attack:
            upper = next(((front, y) for front, y in rams if all(
                196 <= front-x <= 253 and abs(y-z) <= 16 for x, z in feet)), None)
            if upper is None:
                # The lower vehicle may still be drawn when its feet are
                # below the viewport. It can guide spacing, never a strike.
                if not s.get("road_carts") or any(
                        0 <= front-x < 196 and abs(y-z) <= 16 for front, y in rams for x, z in feet):
                    self._leave()
                    return
                return tuple((LEFT if x-camera > 224 else RIGHT if x-camera < 212 else 0)
                             | (UP if y > self.target+1 else DOWN if y < self.target-1 else 0)
                             for x, y in feet)
            self.attack = f, upper[1], upper[0]
            age = 0
        if age == 8:
            # Check movement independently. A wall slide and a stationary double tap are not a run.
            for i in (1, 2):
                idx = ps[i].get("sprite_index")
                if (not 4 <= feet[i-1][0]-old[1][i-1][0] <= 7 or type(idx) is not int
                        or not 0 <= idx < len(s["sprites"]) or s["sprites"][idx][5] & 1):
                    self._leave()
                    return
        key = charge_keys(RIGHT)[age//2]
        return key, key
