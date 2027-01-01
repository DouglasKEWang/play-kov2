"""Coordinate the red sword at the tomb entrance when the spear can hold the lower lane."""

if __package__:
    from .live_moves import motion_key
    from .live_duo_armor import worn
    from .live_huarong import _Seal
    from .live_throw import bag, positioned
    from .live_tomb_pair import _pair
    from .pgm import C, D, LEFT, RIGHT, UP
else:
    from live_moves import motion_key
    from live_duo_armor import worn
    from live_huarong import _Seal
    from live_throw import bag, positioned
    from live_tomb_pair import _pair
    from pgm import C, D, LEFT, RIGHT, UP


def sword_pair(players):
    one, two = players.get(1) or {}, players.get(2) or {}
    return (one.get("weapon_id_hint") == "0x0262" and two.get("weapon_id_hint") == "0x0243"
            and one.get("lives_with_current") == two.get("lives_with_current") == 1
            and worn(one) == "0x026F" and worn(two) == "0x026D")


class SwordCorridor:
    """Handle the front seat only. The rear guard must continue to see both snakes."""

    snake = waiting = step = None
    tip = dash = bolt = return_at = feint = finish = None

    def crossing(self, f, players, cx, one, two, foes):
        """Spend one spare bar as the low snake lands below a second, high snake."""
        if cx >= 160 or len(foes) != 2 or not all(r == 72 for r, *_ in foes.values()):
            return
        p, q = players[1], players[2]
        gauge = p.get("gauge_full")
        if self.bolt is None:
            stock = bag(q) or {}
            if (type(gauge) is not int or gauge < 1
                    or any(b["mode"] != 2 or b["vertical_offset"] for b in (one, two))
                    or not 0 < one["world_x"] - two["world_x"] <= 40):
                return
            low, high = sorted(foes.values(), key=lambda a: -a[-1])
            if (low[3] != 8 or not -20 <= low[4] < 0 or high[3] != 2 or high[4] > -130
                    or not 30 <= low[1] - one["world_x"] <= 86
                    or not 80 <= one["world_x"] - high[1] <= 165):
                return
            dy = two["world_y"] - one["world_y"]
            if (gauge >= 2 and abs(dy) <= 12 and stock.get("0x025C") and stock.get("0x021B")
                    and q.get("gauge_full") == 0 and p.get("lives_with_current") == q.get("lives_with_current") == 1):
                code = "82B"
            elif (gauge == q.get("gauge_full") == 1 and abs(dy) <= 12 and stock.get("0x0225")
                  and (bag(p) or {}).get("0x021B") and (worn(p), worn(q)) == ("0x026B", "0x026D")):
                code = "46B"
            elif gauge >= 3 and 20 <= dy <= 48 and sword_pair(players) and stock.get("0x0225"):
                code = "46B"
            else:
                return
            self.bolt = f, set(foes), gauge, code
        at, targets, before, code = self.bolt
        if (set(foes) == targets and 0 <= f-at < 8 and one["mode"] in (2, 3, 6)
                and (f-at > 3 or gauge == before)):
            return motion_key(code, RIGHT, f-at) or 0

    rear_cast = None

    def clear_rear(self, f, players, cx, one, two, foes):
        """When the second pair is behind us, strike before turning back into poison."""
        if len(foes) != 2 or any(t[0] != 72 for t in foes.values()):
            return
        if self.rear_cast is None:
            p, q = players[1], players[2]
            if (not 160 <= cx < 250 or p.get("gauge_full") != 1 or (q.get("gauge_full") or 0) < 2
                    or not (bag(p) or {}).get("0x021B") or any(
                        h["mode"] != 2 or h["vertical_offset"] for h in (one, two))
                    or abs(one["world_x"]-two["world_x"]) >= 40
                    or not all(190 <= one["world_x"]-x <= 330 for _, x, *_ in foes.values())
                    or not any(mode == 2 and not z for _, _, _, mode, z in foes.values())
                    or not any(mode == 8 and -150 < z < -50 for _, _, _, mode, z in foes.values())):
                return
            self.rear_cast = f
        if 0 <= f-self.rear_cast < 8 and one["mode"] in (2, 3, 6):
            return motion_key("46B", LEFT, f-self.rear_cast)

    def regroup(self, f, players, cx, one, two, foes):
        """The spear can reach the hammer while both snakes are still behind the sword."""
        if self.return_at is None:
            if (not 110 <= cx <= 165 or two["mode"] != 2 or two["vertical_offset"]
                    or two["world_y"] < 230 or not 180 <= two["world_x"]-one["world_x"] <= 250
                    or len(foes) != 2 or sorted(t[0] for t in foes.values()) != [71, 72]
                    or not all(x < one["world_x"] for _, x, *_ in foes.values())
                    or not any(r == 72 and -190 <= z < -120 for r, _, _, _, z in foes.values())):
                return
            stock = bag(players[2]) or {}
            if not stock.get("0x025C") or not stock.get("0x021B"):
                return
            self.return_at = f
        if (0 <= f-self.return_at < 38 and two["mode"] == 2 and not two["vertical_offset"]
                and foes and all(t[0] in (71, 72) for t in foes.values())):
            return LEFT

    def barrels(self, f, players, c, m, foes):
        """Avoid chasing the first swordsman through the still closed barrel."""
        one, two = m[36], m[37]
        if self.feint is None:
            if (len(foes) != 1 or not 155 <= two["world_x"]-one["world_x"] <= 224
                    or min(one["world_y"], two["world_y"]) < 235
                    or any(u["mode"] != 2 or u["vertical_offset"] for u in (one, two))):
                return
            k, (role, x, y, mode, z) = next(iter(foes.items()))
            if (role != 65 or mode != 2 or z or not 0 <= x-two["world_x"] <= 24
                    or not 48 < two["world_y"] - y <= 84):
                return
            closed = [i for i in range(28, 36) if c.get(i, {}).get("hp")
                      and c[i].get("role") == c[i].get("form") == 65 and positioned(m.get(i, {}))
                      and m[i]["mode"] == 0 and not m[i]["vertical_offset"]
                      and 95 < m[i]["world_x"]-x < 165]
            stock = bag(players[2]) or {}
            if len(closed) != 1 or not stock.get("0x025C") or not stock.get("0x021B"):
                return
            self.feint = f, k, closed[0]
        at, first, second = self.feint
        if (0 <= f-at < 8 and one["mode"] == 2 and not one["vertical_offset"]
                and all(c.get(i, {}).get("role") == 65 and c[i].get("hp") for i in (first, second))):
            return LEFT if f-at < 4 else RIGHT

    def finish_barrel(self, f, players, c, m, foes):
        """One lightning cast before the isolated swordsman gets up. Save a bar for Zuo Ci."""
        if len(foes) != 1:
            return
        slot, (role, x, y, mode, z) = next(iter(foes.items()))
        if role != 65:
            return
        one, two = m[36], m[37]
        if self.finish is None:
            if (mode != 8 or z or not 0 < c[slot]["hp"] <= 64
                    or (players[1].get("gauge_full") or 0) < 2
                    or one["mode"] != 2 or one["vertical_offset"] or two["mode"] != 6
                    or not 0 <= x - one["world_x"] <= 60 or not 0 < x - two["world_x"] <= 105
                    or min(one["world_y"], two["world_y"]) < 225 or abs(y-one["world_y"]) > 20):
                return
            self.finish = f, slot
        start, target = self.finish
        if target == slot and 0 <= f-start < 8 and one["mode"] in (2, 3, 6):
            return motion_key("46B", RIGHT, f-start)

    def spikes(self, f, one, two, pins):
        """The short diagonal pin warns of the next spike on the bottom row."""
        if self.dash is not None:
            return motion_key("236A", RIGHT, f - self.dash)
        x, y = one["world_x"], one["world_y"]
        if (one["mode"] != 2 or one["vertical_offset"] or y < 235
                or not 0 < x - two["world_x"] < 40 or abs(y - two["world_y"]) > 12
                or not any(18 <= u-x <= 46 and 13 <= y-v <= 26 and tip == 0x79EE4A
                           for u, v, tip in pins)
                or not any(abs(u-x) <= 14 and 29 <= y-v <= 46 and tip == 0x79F002
                           for u, v, tip in pins)):
            self.tip = None
            return
        if self.tip is None or self.tip[:3] != (f-1, x, y):
            self.tip = f, x, y, f
        else:
            self.tip = f, x, y, self.tip[3]
        if f - self.tip[3] >= 5:
            self.dash = f
            return motion_key("236A", RIGHT, 0)

    def front(self, f, players, cx, one, two, foes):
        if (not sword_pair(players) or one["mode"] != 2 or one["vertical_offset"] or not foes):
            return
        x, y = one["world_x"], one["world_y"]
        if cx < 160 and all(r == 72 for r, *_ in foes.values()):
            if self.snake is None and len(foes) == 1:
                slot, (_, u, v, mode, z) = next(iter(foes.items()))
                if (mode == 8 and -140 <= z <= -88 and 0 < u - x <= 110 and 15 <= v - y <= 30
                        and two["mode"] == 2 and not two["vertical_offset"]
                        and abs(two["world_x"] - x) <= 35):
                    self.snake = f, slot
            if self.snake:
                at, slot = self.snake
                if 0 <= f-at < 66 and slot in foes and foes[slot][1] >= x:
                    return RIGHT | UP, "普通孔明上移绕开第一条落蛇"
        if 410 <= cx <= 600 and len(foes) == 1:
            slot, (role, u, v, mode, z) = next(iter(foes.items()))
            if (role == 65 and two["mode"] == 6 and 0 < two["world_x"]-x <= 60
                    and 0 < u-x < 58 and abs(v-y) <= 32):
                if self.waiting is None and mode == 8 and not z and y >= 242 and u - x >= 32:
                    self.waiting = f, slot
                if self.waiting and slot == self.waiting[1] and 0 <= f-self.waiting[0] < 42:
                    return 0, "血赵云已击倒刀兵，普通孔明等其起身拉开"
        if cx >= 1420 and len(foes) == 2 and all(r == 65 for r, *_ in foes.values()):
            if (self.step is None and two["mode"] == 6 and two["world_x"] < x
                    and all(abs(u-x) <= 40 and 0 < y-v <= 65 and mode == 1 and -24 <= z < 0
                            for _, u, v, mode, z in foes.values())):
                self.step = f
            if self.step is not None and 0 <= f-self.step < 14:
                # Cross behind the descending pair, then release before another thrust.
                age = f-self.step
                return (LEFT if age < 4 else RIGHT if age < 8 else 0), "双刀兵落在两侧，普通孔明横移转身"


class CraneSupplies:
    """Heal the spear while the sword sends naval troops against the crane's escort."""

    last = targets = None
    done = False

    def _start(self, f, s, c, m, keys):
        party = s.get("players") or {}
        if (not _pair(s, c, m) or not sword_pair(party) or s.get("pause_combat")
                or s.get("second_boss") or any(key & (C | D) for key in keys)
                or not 0 < c[37]["hp"] <= 32 or c[36]["hp"] < c[37]["hp"]
                or any(p.get("open_panel") or not p.get("panel_closed") for p in party.values())
                or not all(m[i]["mode"] == 2 and not m[i]["vertical_offset"]
                           and m[i]["world_y"] >= 225 for i in (36, 37))):
            return
        a, b = m[36], m[37]
        count = (bag(party[1]) or {}).get("0x0223")
        if (not 0 <= b["world_x"]-a["world_x"] <= 96 or not count
                or (bag(party[2]) or {}).get("0x021C") != 1):
            return
        targets = {c[k]["role"]: k for k in range(28, 36) if c.get(k, {}).get("hp")
                   and c[k].get("role") == c[k].get("form") and c[k]["role"] in (44, 65)
                   and positioned(m.get(k, {})) and m[k]["mode"] == 1
                   and 0 < m[k]["world_x"]-b["world_x"] < 145 and m[k]["world_y"] < b["world_y"]}
        if set(targets) != {44, 65} or m[targets[44]]["vertical_offset"] > -60:
            return
        self.targets = targets
        self.orders = (_Seal(f, "0x0223", count, once=True), _Seal(f, "0x021C", 1, once=True))
        self.used = set()
        self.before = c[37]["hp"]

    lotus = None
    lotus_debit = False

    def lotus_cover(self, f, s, c, m, keys, busy):
        # Only when the pair has exhausted both gauges and the crane has split them.
        # The curse can turn the wheel itself. Let the verified selector give up
        # without D if the highlighted sector never matches the intended lotus.
        if getattr(self, "used", None) != {1, 2} or not self.done:
            return
        party = s.get("players") or {}
        spear = party.get(2) or {}
        slot = self.targets[44]
        bird = m.get(slot, {})
        if (busy or not _pair(s, c, m) or not sword_pair(party) or s.get("second_boss")
                or s.get("section_signal") != 5 or c.get(slot, {}).get("role") != 44
                or c[slot].get("form") != 44 or (c[slot].get("hp") or 0) <= 1
                or not positioned(bird) or party[1].get("open_panel")
                or any(c.get(k, {}).get("role") == 65 and c[k].get("hp") for k in range(28, 36))):
            if self.lotus and not self.lotus.done:
                self.lotus.done = True
                if not busy and spear.get("open_panel") == "items":
                    return "飞鹤离场，关闭投掷盘", (keys[0], C)
            return
        a, b = m[36], m[37]
        if self.lotus is None:
            count = (bag(spear) or {}).get("0x022D")
            if (not count or s.get("pause_combat") or not spear.get("panel_closed")
                    or any(p.get("gauge_full") != 0 for p in party.values())
                    or not all(me["mode"] == 2 and not me["vertical_offset"] for me in (a, b))
                    or any(k & (C | D) for k in keys) or b["world_x"] - a["world_x"] < 280
                    or not 0 < b["world_y"]-a["world_y"] <= 65 or not 0 < b["world_y"]-bird["world_y"] <= 32
                    or not 0 < b["world_x"]-bird["world_x"] < 80 or bird["mode"] != 2
                    or bird["vertical_offset"] > -65):
                return
            self.lotus = _Seal(f, "0x022D", count, once=True)
        if self.lotus.done:
            return
        if f > self.lotus.start and (self.last != f-1 or self.lotus.sent is None and
                                     (b["mode"] != 2 or b["vertical_offset"])):
            self.lotus.done = True
            if spear.get("open_panel") == "items":
                return "中断铁莲花，关闭投掷盘", (keys[0], C)
            return
        self.last = f
        key = self.lotus.poll(f, s, 2, spear, b)
        stock = bag(spear)
        if self.lotus.sent is not None and stock is not None and stock.get("0x022D", 0) < self.lotus.count:
            self.lotus_debit = True
        name = "血赵云核对铁莲花，封飞鹤横穿"
        if self.lotus.done:
            name = "铁莲花已消耗" if self.lotus_debit else "铁莲花未确认消耗，不补按"
        return name, (keys[0], key)

    def poll(self, f, s, c, m, keys, busy):
        if self.done:
            return self.lotus_cover(f, s, c, m, keys, busy)
        if self.targets is None and busy:
            return
        if self.targets is None:
            self._start(f, s, c, m, keys)
            if self.targets is None:
                return
        party = s.get("players") or {}
        if (busy or self.last is not None and self.last != f-1 or not _pair(s, c, m)
                or not sword_pair(party) or s.get("second_boss")
                or not all(c.get(k, {}).get("role") == c[k].get("form") == role
                           and c[k].get("hp") for role, k in self.targets.items())):
            self.done = True
            if not busy and any(v.get("open_panel") == "items" for v in party.values()):
                return "左慈或刀兵离场，收起道具盘", tuple(
                    C if (party.get(i) or {}).get("open_panel") == "items" else k
                    for i, k in enumerate(keys, 1))
            return
        self.last = f
        out = list(keys)
        for i, order in enumerate(self.orders, 1):
            if order.done:
                continue
            p, me = party[i], m[35+i]
            if order.sent is None and (me["mode"] != 2 or me["vertical_offset"]):
                order.done = True
                if p.get("open_panel") == "items":
                    out[i-1] = C
                continue
            out[i-1] = order.poll(f, s, i, p, me)
            stock = bag(p)
            if (order.sent is not None and stock is not None and stock.get(order.code, 0) < order.count
                    and (i == 1 or c[37]["hp"] > self.before)):
                self.used.add(i)
        self.done = all(order.done for order in self.orders)
        return "普通孔明用水兵策掩护，血赵云用威灵仙补血", tuple(out)
