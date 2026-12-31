"""Coordinate the red sword at the tomb entrance when the spear can hold the lower lane."""

if __package__:
    from .live_duo_armor import worn
    from .live_huarong import _Seal
    from .live_throw import bag, positioned
    from .live_tomb_pair import _pair
    from .pgm import C, D, LEFT, RIGHT, UP
else:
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
