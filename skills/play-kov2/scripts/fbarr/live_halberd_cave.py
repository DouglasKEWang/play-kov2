"""Wu tomb. Stay below the hammers and save Azure Dragon for the final pair."""
if __package__:
    from .live_crane_charge import DRAGON
    from .live_huarong import _Seal
    from .live_items import WATER
    from .live_moves import motion_key
    from .live_throw import bag, standing
    from .live_tomb_weapon import BARREL, CRANE
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
else:
    from live_crane_charge import DRAGON
    from live_huarong import _Seal
    from live_items import WATER
    from live_moves import motion_key
    from live_throw import bag, standing
    from live_tomb_weapon import BARREL, CRANE
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP


def _low(body):
    return RIGHT | (DOWN if body["world_y"] < 244 else 0)


class HalberdCave:
    def __init__(self):
        self.snakes = self.turn = self.bolt = None
        self.crossing = {}
        self.water = self.cast = self.volley = self.food = None
        self.moves = {}

    def path(self, f, s, m, group, killed):
        """Approach both barrel pairs from below. Role 64 is a different opponent."""
        p = s["players"][1]
        a, b = m[36], m[37]
        mob = [m[j] for j, role in group.items() if role in (71, 72)]
        if killed < 2 and s.get("section_signal") in (3, 4):
            if self.snakes is None and len(mob) >= 2 and standing(p, a) and p.get("gauge_full"):
                self.snakes = f
            if self.snakes is not None and f - self.snakes < 11:
                return "成群蛇虫用一次落雷术防贴身", (motion_key("46B", RIGHT, f-self.snakes) or 0, _low(b))

        barrels = [m[j] for j, role in group.items() if role == BARREL]
        if not barrels and killed == 2:
            return "避让地刺后向右冲", (self._cross(f, 36, a), self._cross(f, 37, b))
        if barrels or self.bolt is not None and f-self.bolt < 11:
            if (barrels and all(h["mode"] not in (0, 1) for h in barrels)
                    and standing(p, a) and p.get("gauge_full")
                    and (self.bolt is None or f-self.bolt > 16)):
                self.bolt = f
            if self.bolt is not None and f-self.bolt < 11:
                return "木桶人出桶，孔明落雷，赵云守下沿", (motion_key("46B", LEFT, f-self.bolt) or 0, 0)
            if not p.get("gauge_full") and self.bolt is not None and f-self.bolt > 65:
                return
            front = max(h["world_x"] for h in barrels) - 102
            return "木桶人逼近，收在下沿", tuple(_low(h) if h["world_x"] < front else 0 for h in (a, b))
        if killed >= 4:
            return "沿下方接近左慈", (_low(a), _low(b))
        if s.get("section_signal") not in (3, 4):
            return
        if self.turn is not None and f-self.turn < 11:
            age = f-self.turn
            return "转身迎风掸尘配持戟大鹏展翅", (motion_key("236A", LEFT, age) or 0, motion_key("28A", LEFT, age) or 0)
        if mob and min(a["world_x"], b["world_x"]) > 550:
            if self.turn is not None and f-self.turn <= 58:
                return "等后方蛇虫收拢", (0, 0)
            if min(abs(h["world_x"]-a["world_x"]) for h in mob) < 170 and standing(p, a):
                self.turn = f
                return "双人转身迎击蛇虫", (DOWN, DOWN)
            if max(h["world_x"] for h in mob) < a["world_x"]-160:
                return "回靠后方蛇虫", (LEFT, LEFT)
            return
        return "两人走下沿，避开落锤", (_low(a), _low(b))

    def _cross(self, f, j, body):
        # The sword crosses first. Give the spear a separate, delayed takeoff.
        if j not in self.crossing and (1244 if j == 36 else 1238) <= body["world_x"] <= 1288 and body["mode"] == 2:
            self.crossing[j] = f
        if j not in self.crossing:
            return RIGHT
        age = f-self.crossing[j]
        if j == 36:
            return motion_key("236A", RIGHT, age) if age < 9 else RIGHT
        return 0 if age < 30 else RIGHT | B if age < 35 else RIGHT

    def anti_air(self, f, s, c, m, target):
        """Once both meters empty, approach the crane and launch from its foot line."""
        players = s["players"]
        if (target is None or c[target]["hp"] >= 480 or not (bag(players[2]) or {}).get(DRAGON)
                or any(p.get("gauge_full") != 0 or p.get("open_panel") for p in players.values())):
            return
        foe = m[target]
        pads = []
        for j, reach, code in ((36, 90, "236A"), (37, 68, "28A")):
            me = m[j]
            if j in self.moves and f-self.moves[j][0] < 11:
                start, side = self.moves[j]
                pads.append(motion_key(code, side, f-start) or 0)
                continue
            if not standing(players[j-35], me) or s.get("pause_combat"):
                pads.append(0)
                continue
            dx, dy = foe["world_x"]-me["world_x"], foe["world_y"]-me["world_y"]
            side, lane = LEFT if dx < 0 else RIGHT, UP if dy < 0 else DOWN
            if abs(dx) > reach or abs(dy) > 17:
                pads.append((side if abs(dx) > reach else 0) | (lane if abs(dy) > 8 else 0))
            else:
                self.moves[j] = f, side
                pads.append(motion_key(code, side, 0))
        return "保留青龙神器，贴近左慈落点对空", tuple(pads)

    def air(self, f, s, m, group, target, keys, follow):
        """Keep each motion intact, including releases, before spending another bar."""
        p, q = s["players"][1], s["players"][2]
        a, b = m[36], m[37]
        if self.water is not None and not self.water.done:
            pad = self.water.poll(f, s, 1, p, a)
            return "开盘补气，收盘后核对实际扣件", (pad, RIGHT if b["world_x"] < 1900 else 0)
        if p.get("open_panel") or q.get("open_panel"):
            return
        if self.cast is not None and f-self.cast[0] < 10:
            pad = motion_key("46B", self.cast[1], f-self.cast[0]) or 0
            return "孔明追鹤落雷", (pad, 0 if follow[1] & (B | C | D) else follow[1])
        if self.volley is not None and f-self.volley < 10:
            return "血赵云持戟释放长枪阵", (0, motion_key("82B", RIGHT, f-self.volley) or 0)
        if s.get("pause_combat") or (keys[0] | keys[1]) & (C | D):
            return
        if (self.water is None and p.get("gauge_full") == 0 and standing(p, a)
                and (bag(p) or {}).get(WATER) == 1 and BARREL not in group.values()):
            self.water = _Seal(f, WATER, 1, once=True)
            return "木桶已清，孔明喝油江水", (self.water.poll(f, s, 1, p, a), RIGHT if b["world_x"] < 1900 else 0)
        if target is None or m[target]["mode"] not in (1, 2, 3, 6):
            return
        x = m[target]["world_x"]
        if (p.get("gauge_full") and standing(p, a) and abs(x-a["world_x"]) <= 330
                and (self.cast is None or f-self.cast[0] > 65)):
            side = LEFT if x < a["world_x"] else RIGHT
            self.cast = f, side
            return "孔明落雷术", (motion_key("46B", side, 0), follow[1])
        if (q.get("gauge_full") and standing(q, b) and abs(x-b["world_x"]) <= 195
                and (self.volley is None or f-self.volley > 85)):
            self.volley = f
            return "血赵云长枪阵", (0, UP)

    def meal(self, f, s, c, m):
        if not any(c.get(j, {}).get("role") == CRANE and c[j].get("hp") == 1 for j in range(28, 36)):
            return
        if self.food is None:
            seat = min((36, 37), key=lambda j: c[j]["hp"])
            self.food = f, seat, c[seat]["hp"]
        start, seat, before = self.food
        if f-start >= 240 or c[seat]["hp"] > before:
            return
        # Until the meat is visible, approach the lower edge of the landing.
        x, y = 1664, 216
        cam = s.get("camera") or {}
        drop = next((d for d in s.get("drops") or () if d.get("observed_heal_pixels") == 38), None)
        if drop and all(type(t) is int for t in (drop.get("center_x"), drop.get("lane_y"), cam.get("x"), cam.get("y"))):
            x, y = drop["center_x"] + cam["x"], drop["lane_y"] + cam["y"]
        else:
            drop = None
        pads = []
        for j in (36, 37):
            dx = x + (0 if j == seat else 65) - m[j]["world_x"]
            dy = y-m[j]["world_y"]
            if j == seat and drop and abs(dx) <= 10 and abs(dy) <= 6:
                pads.append(A if m[j]["mode"] == 2 and (f-start) % 9 < 4 else 0)
            else:
                pads.append((LEFT if dx < -7 else RIGHT if dx > 7 else 0)
                            | (DOWN if dy > 4 else UP if dy < -4 else 0))
        return "左慈离场，回靠下沿取补给", tuple(pads)
