"""Two allied weapons covering the last snake, the low spikes and the rear swordsmen."""
if __package__:
    from .kov2_state import item_ready
    from .live_duo_armor import worn
    from .live_huarong import _Seal
    from .live_moves import motion_key
    from .live_throw import LOTUS, bag, positioned
    from .pgm import C, D, RIGHT
else:
    from kov2_state import item_ready
    from live_duo_armor import worn
    from live_huarong import _Seal
    from live_moves import motion_key
    from live_throw import LOTUS, bag, positioned
    from pgm import C, D, RIGHT


def reserve_pair(players):
    a, b = players.get(1) or {}, players.get(2) or {}
    return (a.get("weapon_id_hint") == "0x0262" and b.get("weapon_id_hint") == "0x0243"
            and a.get("lives_with_current") == 2 and b.get("lives_with_current") == 1
            and worn(a) == "0x026F" and worn(b) == "0x026D")


class ReserveCorridor:
    """Keep a bar for the boss. Both heroes must be ready when the wave closes in."""

    swarm = blades = wait = start = last = None
    targets = ()

    def poll(self, f, players, cx, a, b, foes, pins, second):
        if not reserve_pair(players):
            return
        if self.last != f-1:
            self.start = None
        self.last = f
        grounded = all(h["mode"] == 2 and not h["vertical_offset"] for h in (a, b))
        if grounded and (players[1].get("gauge_full") or 0) >= 2:
            if (self.swarm is None and cx < 210 and len(foes) == 4
                    and sum(row[0] == 71 for row in foes.values()) == 3
                    and any(row[0] == 72 for row in foes.values())
                    and abs(a["world_x"]-b["world_x"]) < 60):
                self.swarm = self.start = f
                self.targets = tuple(sorted(j-27 for j in foes))
            elif (self.blades is None and cx >= 1350 and len(foes) == 2
                  and b["world_x"]-a["world_x"] >= 270
                  and all(role == 65 and mode == 2 and not z for role, x, y, mode, z in foes.values())
                  and all(any(0 < x-h["world_x"] <= 86 and abs(y-h["world_y"]) <= 28
                              for _, x, y, _, _ in foes.values()) for h in (a, b))):
                self.blades = self.start = f
                self.targets = tuple(sorted(j-27 for j in foes))
        if self.start is not None and 0 <= f-self.start < 14:
            age = f-self.start
            if a["mode"] in (8, 9, 10, 11):
                self.start = None
                return
            first = motion_key("46B", RIGHT, age) or 0
            if self.start == self.swarm:
                return ("蛇群落地，普通孔明落雷术，血赵云大鹏展翅", first,
                        motion_key("28A", RIGHT, age) or 0)
            return "刀兵分袭两路，普通孔明用落雷术掩护", first, second
        if foes or not grounded or not 650 <= cx <= 1000:
            return
        # The first visible retraction is on the next row up. Both must
        # brake before momentum carries the leading foot onto the last pin.
        if (self.wait is None and min(a["world_y"], b["world_y"]) >= 232
                and abs(a["world_x"]-b["world_x"]) <= 32
                and any(12 <= x-a["world_x"] <= 55 and 13 <= a["world_y"]-y <= 26 for x, y, _ in pins)):
            self.wait = f
        if self.wait is not None and 0 <= f-self.wait < 23:
            return "下路地刺尚未回落，双人先停步", 0, 0


class CraneWard:
    """Keep the wounded sword finishing its pickup as Zhao Yun handles the escort."""

    targets = wheel = last = lotus = None
    done = False

    def _opening(self, f, s, c, m):
        a, b = m[36], m[37]
        players = s["players"]
        if (s.get("section_signal") != 5 or s.get("pause_combat") or not reserve_pair(players)
                or a["mode"] != 3 or b["mode"] != 2 or a["vertical_offset"] or b["vertical_offset"]
                or abs(a["world_x"]-b["world_x"]) > 48 or min(a["world_y"], b["world_y"]) < 225
                or not all(p.get("panel_closed") and not p.get("open_panel") for p in players.values())
                or (bag(players[2]) or {}).get("0x0215") != 1):
            return
        pair = {c[j]["role"]: j for j in range(28, 36)
                if c.get(j, {}).get("hp") and c[j].get("role") in (44, 65)
                and c[j]["role"] == c[j].get("form") and positioned(m.get(j, {}))
                and m[j]["mode"] == 1 and 0 < m[j]["world_x"]-b["world_x"] <= 140
                and m[j]["world_y"] < b["world_y"]}
        if set(pair) == {44, 65} and m[pair[44]]["vertical_offset"] <= -55:
            self.targets = pair
            self.wheel = _Seal(f, "0x0215", 1, once=True)

    def _counter(self, f, s, c, m):
        enemy, fan, spear = c.get(self.targets[44], {}), m[36], m[37]
        one, two = s["players"][1], s["players"][2]
        if (self.wheel.sent is None or s.get("pause_combat") or enemy.get("role") != 44
                or not 1 < (enemy.get("hp") or 0) <= 410 or enemy.get("form") != 44
                or not reserve_pair(s["players"])
                or any(p.get("gauge_full") != 0 or not p.get("panel_closed") for p in (one, two))
                or spear["mode"] != 8 or spear["vertical_offset"] > -75
                or fan["mode"] not in (2, 3) or fan["vertical_offset"]
                or not 130 <= fan["world_x"]-spear["world_x"] <= 265):
            return
        count = (bag(one) or {}).get(LOTUS)
        current = bag(two)
        if count and current and not current.get("0x0215"):
            self.lotus = _Seal(f, LOTUS, count, once=True)

    def poll(self, f, s, c, m, keys, *, busy, valid):
        if self.done:
            return
        active = self.lotus or self.wheel
        # The incoming portrait can hide both meters for one sample. Only
        # keep an already neutral wait, without selecting or throwing blind.
        skipped_wait = active and self.last == f-2 and f < active.retry
        if (busy or s.get("phase_byte") != 2 or s.get("second_boss") or not valid
                or any(k & D for k in keys)
                or active and not active.done and f != self.last+1 and not skipped_wait):
            self.done = bool(active and not active.done)
            return
        if self.targets is None:
            self._opening(f, s, c, m)
            if self.targets is None:
                return
        self.last = f
        if self.wheel.done and self.lotus is None:
            self._counter(f, s, c, m)
            if self.lotus is None:
                return
        order = self.lotus or self.wheel
        seat = 1 if self.lotus else 2
        p, me = s["players"][seat], m[35+seat]
        required = (44,) if self.lotus else (44, 65)
        if order.sent is None and any(c.get(self.targets[r], {}).get("role") != r
                                      or not c[self.targets[r]].get("hp") for r in required):
            self.done = True
            if p.get("open_panel") == "items":
                out = list(keys)
                out[seat-1] = C
                return "敌人已退，收起道具盘", tuple(out)
            return
        key = order.poll(f, s, seat, p, me)
        if self.lotus:
            self.done = order.done
            return "血赵云被击飞，普通孔明投铁莲花掩护", (key, keys[1])
        return "血赵云核对玄武神器，掩护普通孔明拾取补给", (keys[0], key)


class CraneFinish:
    """Cover the spear's aerial follow-up, then leave the water flask for the rulers."""

    throw = troops = None

    def poll(self, f, s, c, m, i, slot):
        if (s.get("section_signal") != 6 or not reserve_pair(s["players"])
                or not 1 < c[slot]["hp"] <= 225):
            return
        one, two = s["players"][1], s["players"][2]
        a, b = m[36], m[37]
        if self.throw is None:
            if (i != 1 or not 160 <= c[slot]["hp"] <= 220 or s.get("pause_combat")
                    or any(p.get("gauge_full") != 0 for p in (one, two))
                    or a["mode"] != 2 or a["vertical_offset"] or b["mode"] != 6
                    or b["vertical_offset"] > -36 or abs(a["world_y"]-b["world_y"]) > 10
                    or abs(a["world_x"]-b["world_x"]) > 18
                    or not item_ready(s, 1, LOTUS, 2)):
                return
            self.throw = _Seal(f, LOTUS, 2, once=True)
        if i == 1 and not self.throw.done:
            key = self.throw.poll(f, s, i, one, a)
            return key, "血赵云追鹤，普通孔明投铁莲花"
        if i != 2 or not self.throw.done:
            return
        if self.troops is None:
            if (c[slot]["hp"] > 110 or s.get("pause_combat") or not two.get("panel_closed")
                    or a["mode"] != 2 or a["vertical_offset"] or b["mode"] != 6 or b["vertical_offset"]
                    or (bag(one) or {}).get(LOTUS) != 1 or (bag(two) or {}).get("0x0223") != 1
                    or not any(c.get(j, {}).get("role") == 65 and c[j].get("hp")
                               and positioned(m.get(j, {})) and m[j]["mode"] == 1 and m[j]["vertical_offset"] < -55
                               and abs(m[j]["world_x"]-b["world_x"]) <= 90 for j in range(28, 36))):
                return
            self.troops = _Seal(f, "0x0223", 1, once=True)
        if not self.troops.done:
            key = self.troops.poll(f, s, i, two, b)
            return key, "刀兵回援，血赵云用水兵策"
