"""China 204, Wu approach and lantern deck. Keep meter for the five chests."""
if __package__:
    from .item_terrain import RIPPLES
    from .live_huarong import _Seal
    from .live_items import item_ready
    from .live_moves import motion_key
    from .live_throw import GOLD, SMOKE, bag, positioned, standing
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
    from .solo_nanjun import walk
else:
    from item_terrain import RIPPLES
    from live_huarong import _Seal
    from live_items import item_ready
    from live_moves import motion_key
    from live_throw import GOLD, SMOKE, bag, positioned, standing
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from reactions import face_left
    from solo_nanjun import walk


class RiderSmoke:
    """One early smoke on the dry road. A charging lead horse takes priority."""

    def __init__(self):
        self.select = self.sent = None
        self.confirmed = False

    def poll(self, f, s, c, m, *, held_halberd=False):
        if (s.get("chapter") != 4 or s.get("section_signal") not in (0, 5)
                or (s.get("camera") or {}).get("x") != 0 or not s.get("sprites")
                or s.get("boss") or s.get("pause_combat")
                or any(row[-1] in RIPPLES for row in s["sprites"] if len(row) == 7)):
            return
        p, q = s["players"][1], s["players"][2]
        a, b = m[36], m[37]
        count = (bag(p) or {}).get(SMOKE)
        if self.sent is not None:
            when, stock = self.sent
            if count == stock-1 or stock == 1 and bag(p) is not None and not count:
                self.confirmed = True
            if 0 <= f-when < 7 and a["mode"] in (2, 6) and b["mode"] == 2:
                key = D if f-when < 4 and item_ready(s, 1, SMOKE, stock) else 0
                return (key, LEFT), "普通孔明投烟雾弹，血赵云拉开距离"
            return
        if (not count or p.get("weapon_id_hint") != "0x024C"
                or not (held_halberd or q.get("weapon_id_hint") == "0x0243")
                or q.get("open_panel") or p.get("open_panel") not in (None, "items")
                or not 148 <= a["world_y"] <= 203 or face_left(s, p) is not True):
            return
        riders = [m[j] for j in range(28, 36) if c.get(j, {}).get("role") == 52
                  and (c[j].get("hp") or 0) >= 70 and positioned(m.get(j, {}))]
        if not item_ready(s, 1, SMOKE, count):
            # Select only while the right-hand entry is clear. Never finish a
            # selection with D until all four riders pass the distance checks.
            if self.select is None and not riders and not s.get("enemies") and not s.get("edge_attacks"):
                if s.get("section_signal") != 5 or not standing(p, a) or not p.get("panel_closed"):
                    return
                self.select = _Seal(f, SMOKE, count, once=True)
            if self.select and not self.select.done:
                if riders or s.get("enemies"):
                    self.select.done = True
                    if p.get("open_panel") == "items":
                        return (C, 0), "骑兵入场，收盘防守"
                    return
                key = self.select.poll(f, s, 1, p, a)
                return (0 if key == D else key, 0), "孔明在干地提前选烟雾弹"
            return
        if (len(riders) != 4 or s.get("section_signal") != 0 or not standing(p, a) or not standing(q, b)
                or abs(a["world_x"]-b["world_x"]) > 36 or abs(a["world_y"]-b["world_y"]) > 16
                or any(t["mode"] not in (1, 2) or t["vertical_offset"]
                       or not 0 <= t["world_x"] < a["world_x"] for t in riders)):
            return
        lead, *rear = sorted(riders, key=lambda t: -t["world_x"])
        # After the Zhang He rematch both seats can arrive one bar short
        # of their usual reserve. Cover the final grounded stride too.
        late = q.get("gauge_full") == p.get("gauge_full") == 1
        if (lead["mode"] != 2 or not (229 if late else 240) <= a["world_x"]-lead["world_x"] <= 262
                or abs(a["world_y"]-lead["world_y"]) > (14 if late else 12) or lead["world_x"]-rear[0]["world_x"] < 55
                or any(abs(t["world_y"]-a["world_y"]) > 43 for t in rear)):
            return
        self.sent = f, count
        return (D, LEFT), "前骑尚未冲刺，孔明向左投烟雾弹"


class CabinPair:
    """Clear each wave with free attacks. Leave the first two lamps to Lamps."""

    ambush = retreat = None
    jumped = low_archer = False

    def __init__(self):
        self.actions = {}
        self.previous = {}
        self.edge = self.split = False
        self.last = self.dodge = self.drop = self.jump = self.start = self.rejoin = None
        self.attempt = self.quiet = 0

    def poll(self, f, s, c, m):
        panel = s.get("wu_ship") or {}
        cam = (s.get("camera") or {}).get("x")
        hits = panel.get("hit")
        if (type(cam) is not int or panel.get("blast") or hits not in ([], [3], [3, 5])
                or any(m[i]["world_x"] >= 65000 for i in (36, 37))):
            return
        if self.start is None:
            self.start = f
        if f-self.start >= 4900:
            return
        foes = [j for j in range(28, 36) if c.get(j, {}).get("hp") and c[j].get("role") in (53, 58, 59, 60, 61, 63)
                and positioned(m.get(j, {})) and m[j]["mode"] in (1, 2, 3, 6, 8, 12)
                and cam-178 <= m[j]["world_x"] <= cam+599 and 120 <= m[j]["world_y"] <= 258]
        # After the last wave the short exit clock replaces the fight timer.
        # A defeated guard can keep a stale body slot outside the left edge.
        if (hits == [3, 5] and s.get("section_signal") == 3 and (s.get("timer_hint") or 99) <= 10
                and not s.get("enemies") and not s.get("edge_attacks")):
            return self._last_lamp(f, s, m)
        if self.last != f-1:
            self.actions.clear()
        self.last = f
        if not foes:
            self.actions.clear()
            if (hits == [3, 5] and s.get("section_signal") in (2, 3) and (s.get("timer_hint") or 0) > 10
                    and not s.get("enemies")):
                # Don't pin the spear against the back rail while the last
                # swordsmen enter. Bring it across the fan's blind side.
                a, b = m[36], m[37]
                if s["section_signal"] == 3 and a["mode"] == 3 and a["vertical_offset"] < 0:
                    self.jumped = True
                early = s["section_signal"] == 2 and a["world_y"] <= 170 and self.low_archer
                if ((early or self.jumped) and self.ambush is None and a["world_x"] >= 1290 and b["world_x"] >= 1230
                        and a["mode"] == b["mode"] == 2 and not a["vertical_offset"] and not b["vertical_offset"]):
                    self.ambush = f
                if self.ambush is not None and f-self.ambush < 176:
                    return (walk(a["world_x"], a["world_y"], 1295, 186, 7, 2),
                            walk(b["world_x"], b["world_y"], 1210, 197, 7, 2)), "末波从左侧来，血赵云挡在孔明身前"
            # The rear archer can die while the spear is still rising. Release
            # the turn briefly so the fan doesn't run off with the camera.
            if hits == [3] and m[36]["world_x"]-m[37]["world_x"] > 180 and m[37]["mode"] == 6:
                if self.rejoin is None:
                    self.rejoin = f
                if f-self.rejoin < 7:
                    return (0, 0), "后排弓兵倒下，等血赵云收招再靠近第五灯"
            return
        if any(v.get("open_panel") for v in s["players"].values()):
            return
        level = max(len(hits), 2 if cam > 680 else 1 if cam > 225 else 0)
        if level == 1 and hits == [3]:
            # When the guard falls between the two heroes, his wake-up
            # swing can catch them both. Cross below the archers' lane.
            a = m[36]
            if (self.retreat is None and a["mode"] == 2 and a["world_y"] > 200
                    and 605 <= a["world_x"] <= 775
                    and any(c[j]["role"] == 61 and c[j]["hp"] <= 24 and m[j]["mode"] == 8
                            and abs(m[j]["world_x"]-a["world_x"]) < 80 for j in foes)):
                self.retreat = f
            if self.retreat is not None and f-self.retreat < 28:
                self.actions.clear()
                return tuple(walk(m[j]["world_x"], m[j]["world_y"], 610, 240, 10, 4)
                             for j in (36, 37)), "斧兵倒地，双人下移避开起身斩"
        # When the right archer is still aiming across the whole deck, keep
        # both heroes below the shot as the spear recovers from the axe guard.
        if level == 0 and len(foes) == 1:
            j, spear = foes[0], m[37]
            if (self.dodge is None and c[j]["role"] == 60 and m[j]["mode"] == 3
                    and m[j]["world_x"]-spear["world_x"] > 300 and spear["world_y"]-m[j]["world_y"] >= 20
                    and spear["mode"] == 2 and not spear["vertical_offset"]
                    and face_left(s, s["players"][2]) is False):
                self.dodge = f
            if self.dodge is not None and f-self.dodge < 30:
                return (RIGHT | DOWN, RIGHT | DOWN), "灯舱右侧弓兵拉弓，两席沿下路绕过箭线"
        return tuple(self._fight(f, s, c, m, k, foes, level) for k in (36, 37)), "灯舱分线，迎风掸尘和大鹏展翅清兵"

    def _fight(self, f, s, c, m, seat, foes, level):
        body = m[seat]
        x, y, mode = body["world_x"], body["world_y"], body["mode"]
        if seat == 37 and level == 0:
            if not self.edge and any(c[j]["role"] == 60 and m[j]["mode"] == 3 and m[j]["world_y"] >= 178
                                     and 260 <= m[j]["world_x"]-x <= 325 for j in foes):
                self.low_archer = True
            if (y < (227 if self.low_archer else 217)
                    and (not self.edge or any(c[j]["role"] == 60 and m[j]["world_x"] <= 200 for j in foes))):
                return DOWN
            self.edge = True
        if seat == 37 and level == 1 and not self.split:
            archers = [m[j]["world_x"] for j in foes if c[j]["role"] == 60 and m[j]["world_x"] < x]
            if archers:
                if x-max(archers) > 100:
                    return walk(x, y, x-50, 202, 10, 3)
                self.split = True
        if seat in self.actions:
            start, side, move = self.actions[seat]
            key = motion_key(move, side, f-start)
            if key is not None and mode not in (1, 8):
                return key
            del self.actions[seat]
        if mode not in (2, 3, 6) or body["vertical_offset"]:
            return 0

        def cost(j):
            target = m[j]
            return (abs(target["world_x"]-x) + 3*abs(target["world_y"]-y)
                    + 75*(target["mode"] == 8) - 24*(target["mode"] == 3))

        target = m[min(foes, key=cost)]
        dx, dy = target["world_x"]-x, target["world_y"]-y
        reach, lane, move = (150, 14, "236A") if seat == 36 else (101, 18, "28A")
        if abs(dx) > reach or abs(dy) > lane:
            return walk(0, 0, dx, dy, 63 if abs(dy) > 14 else 42, 9)
        if mode != 2 or f-self.previous.get(seat, -100) < 13:
            return 0
        side = LEFT if dx < 0 else RIGHT
        left = face_left(s, s["players"][seat-35])
        if left is not None and left != (dx < 0):
            return side
        self.actions[seat] = f, side, move
        self.previous[seat] = f
        return motion_key(move, side, 0)

    def _last_lamp(self, f, s, m):
        p, a, b = s["players"][1], m[36], m[37]
        mate = walk(b["world_x"], b["world_y"], 1240, 197, 15, 8)
        stock = bag(p)
        if self.drop is None and stock and len(stock) == 8 and stock.get(GOLD) and not p.get("open_panel"):
            self.drop = _Seal(f, GOLD, stock[GOLD], once=True)
        if self.drop and not self.drop.done:
            key = self.drop.poll(f, s, 1, p, a)
            return (B | C if key == D else key, mate), "末波已清，孔明丢金珠给赤峰剑留格"
        if p.get("open_panel"):
            return
        x, y, height = a["world_x"], a["world_y"], a["vertical_offset"]
        if self.jump is not None:
            age = f-self.jump
            if age < 4:
                return (B, mate), "原地跳向第六灯"
            if age < 42 or height:
                lag = (15, 12, 19, 10, 22)[(self.attempt-1) % 5]
                return (A if height < 0 and lag <= age < lag+4 else 0, mate), "空中点第六灯"
            self.jump = None
            self.quiet = 0
        key = walk(x, y, 1308, 162, 5, 2)
        if 1296 <= x <= 1318 and abs(y-163) <= 3:
            key = 0 if x >= 1298 and face_left(s, p) is False else RIGHT
        if key or a["mode"] != 2 or height:
            self.quiet = 0
            return (key, mate), "普通孔明面右对准第六灯"
        self.quiet += 1
        if self.quiet >= 7 and any(v.get("number") == 6 for v in s["wu_ship"].get("visible", ())):
            self.jump = f
            self.attempt += 1
            return (B, mate), "原地跳向第六灯"
        return (0, mate), "松方向，避免前跳"
