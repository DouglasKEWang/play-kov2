"""After a confirmed dismount, collect a refill without missing the raft."""
if __package__:
    from .live_duo_armor import choose as choose_armor, worn
    from .live_huarong import _Seal
    from .live_items import XIAHOU_SEAL, CAO_REN_SEAL, WATER
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .solo_river import _bridge
else:
    from live_duo_armor import choose as choose_armor, worn
    from live_huarong import _Seal
    from live_items import XIAHOU_SEAL, CAO_REN_SEAL, WATER
    from live_moves import motion_key
    from live_throw import bag, positioned
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from solo_river import _bridge


def _after_battle(s, c, m, departed=None):
    if (s.get("chapter") != 6 or s.get("chapter_signal") != 6 or s.get("phase_byte") not in (0, 4)
            or s.get("section_signal") != 2 or s.get("boss") or s.get("second_boss")
            or s.get("prompt") or s.get("transition") or s.get("pause_combat")
            or s.get("enemies") or c.get(28, {}).get("role") != 45 or c[28].get("hp") != 0
            or any(c.get(k, {}).get("hp") and c[k].get("role") in (41, 42, 45) for k in range(29, 36))
            or any(c.get(k, {}).get("hp") for k in (38, 39))):
        return False
    players = s.get("players") or {}
    partial = (s["phase_byte"] == 4 and departed in (1, 2) and set(players) == {3 - departed})
    if (not partial and set(players) != {1, 2}) or not s.get("sprites"):
        return False
    for i, role in ((1, 5), (2, 13)):
        unit, p = c.get(35 + i, {}), players.get(i, {})
        if (not unit.get("hp") or unit.get("role") != role or unit.get("form") != role
                or not positioned(m.get(35 + i, {}))):
            return False
        if partial and i == departed and m[35 + i]["world_y"] > 239:
            continue
        if not p.get("panel_closed") or p.get("open_panel"):
            return False
    return True


def _river_pair(s, c, m, keys, busy, *, primary=("0x024C", "0x024D")):
    if (busy or s.get("chapter") != 6 or s.get("chapter_signal") != 6 or s.get("phase_byte") != 4
            or s.get("section_signal") not in (2, 3, 4) or any(key & D for key in keys)
            or any(s.get(key) for key in ("pause_combat", "transition", "position_suspended",
                                             "prompt", "boss", "second_boss"))
            or set(s.get("players") or {}) != {1, 2} or any(c.get(k, {}).get("hp") for k in (38, 39))):
        return False
    for i, role, weapons in ((1, 5, primary), (2, 13, ("0x0243",))):
        actor, p = c.get(35 + i, {}), s["players"][i]
        if (not actor.get("hp") or actor.get("role") != role or actor.get("form") != role
                or not p.get("panel_closed") or p.get("open_panel")
                or p.get("weapon_id_hint") not in weapons
                or not positioned(m.get(35 + i, {}))):
            return False
    return True


class LandingWater:
    """Let a loaded fan finish the near-side wave while the spear watches the rear drop."""

    start = seen = taken = last = blink = None
    done = False

    @staticmethod
    def _danger(s, c):
        # A falling body can leave a sprite at the edge after its HP reaches zero.
        if any(h.get("seat_candidate") == 2 for h in (s.get("hit_lanes") or ())):
            return True
        for obj in (s.get("edge_attacks") or ()):
            slot = obj.get("slot")
            if type(slot) is not int or not 1 <= slot <= 8 or c.get(27+slot, {}).get("hp") != 0:
                return True
        return False

    @staticmethod
    def _rear(s, c, m, keys, pack):
        one, two = s["players"][1], s["players"][2]
        fan, spear = m[36], m[37]
        camera = (s.get("camera") or {}).get("x")
        if (not isinstance(camera, int) or not 1450 <= camera <= 1500
                or one.get("weapon_id_hint") != "0x024D" or WATER in pack or len(pack) >= 8
                or len(bag(one) or {}) != 8 or c[36]["hp"] > 12 or c[37]["hp"] < 30
                or any(p.get("lives_with_current") != 1 for p in (one, two))
                or any(t["mode"] != 2 or t["vertical_offset"] for t in (fan, spear))
                or keys[1] != RIGHT | DOWN or LandingWater._danger(s, c)
                or not 0 < spear["world_x"] - fan["world_x"] <= 40
                or abs(fan["world_y"] - spear["world_y"]) > 3
                or not 188 <= spear["world_y"] <= 210):
            return
        enemies = s.get("enemies") or ()
        if len(enemies) != 2:
            return
        rear = front = None
        for obj in enemies:
            slot = obj.get("slot")
            if type(slot) is not int or not 1 <= slot <= 8 or obj.get("is_boss"):
                return
            fighter, body = c.get(27 + slot, {}), m.get(27 + slot, {})
            if fighter.get("role") != 56 or fighter.get("form") != 56:
                return
            if fighter.get("hp") == 0:
                x, y = obj.get("center_x"), obj.get("lane_y")
                if type(x) is int and type(y) is int and 12 <= x <= 64 and 170 <= y <= 203:
                    # Project the falling soldier onto the lower lane. Only
                    # an actual water drop may supply the pickup coordinates.
                    rear = x + 6, y + 25
            elif (0 < (fighter.get("hp") or 0) <= 35 and positioned(body)
                    and body["mode"] == 2 and not body["vertical_offset"]
                    and 205 <= body["world_x"] - spear["world_x"] <= 260
                    and abs(body["world_y"] - spear["world_y"]) <= 15):
                front = slot
        return rear if front else None

    def poll(self, f, s, c, m, keys, *, busy=False):
        if self.done:
            return
        if self.start is not None and (f != self.last + 1 or f-self.start > 260):
            self.done = True
            return
        self.last = f
        # A brief empty observation as the last soldier disappears must
        # not interrupt an already confirmed return. Movement only.
        blink = s.get("pause_combat")
        if blink:
            if (self.taken is None or s.get("enemies") or self._danger(s, c)
                    or s.get("edge_attacks") or any(keys)):
                return
            if self.blink is None:
                self.blink = f
            if f - self.blink >= 2:
                return
        else:
            self.blink = None
        scene = dict(s, pause_combat=False) if blink else s
        if (s.get("section_signal") != 3 or not _river_pair(scene, c, m, keys, busy)
                or keys[1] & (B | C | D)):
            return
        p = s["players"][2]
        pack = bag(p)
        if pack is None:
            return
        if self.start is None:
            self.target = self._rear(s, c, m, keys, pack)
            if self.target is None:
                return
            self.start = f
        spear = m[37]
        if self.taken is not None:
            if (not pack.get(WATER) or f-self.taken > 150
                    or m[36]["world_x"] - spear["world_x"] <= 20):
                self.done = True
                return
            if (f-self.taken > 10 and spear["mode"] == 2 and not spear["vertical_offset"]
                    and not self._danger(s, c)):
                return "神龙古水已入包，血赵云沿上路归队", (keys[0], RIGHT | (UP if spear["world_y"] > 186 else 0))
            return
        if pack.get(WATER):
            self.taken = f
            return
        if (len(pack) >= 8 or f-self.start > 123 or self.seen is None and f-self.start > 80
                or self._danger(s, c)):
            self.done = True
            return
        x, y = p.get("center_x"), p.get("lane_y")
        if (type(x) is not int or type(y) is not int or spear["mode"] != 2 or spear["vertical_offset"]):
            return
        water = next((d for d in (s.get("drops") or ()) if d.get("item_id") == WATER
                      and type(d.get("center_x")) is int and type(d.get("lane_y")) is int), None)
        if water:
            if self.seen is None:
                self.seen = f
            self.target = water["center_x"], water["lane_y"]
        elif self.seen is not None:
            return
        dx, dy = self.target[0] - x, self.target[1] - y
        if water and abs(dx) < 19 and abs(dy) < 14:
            return "血赵云确认脚边神龙古水", (keys[0], A if (f-self.seen) % 8 < 4 else 0)
        key = (RIGHT if dx > 4 else LEFT if dx < -4 else 0) | (DOWN if dy > 4 else UP if dy < -4 else 0)
        return "普通孔明收尾，血赵云照看后方掉落", (keys[0], key)


class RaftCover:
    """Throw from a safe second line on the moving raft and before the two tigers close."""

    gold_spent = medicine_tried = False
    seat = 2

    def __init__(self):
        self.tried = set()
        self.wheel = self.last = None

    def _aim(self, section, c, m):
        one, two = m[36], m[37]
        x, y = two["world_x"], two["world_y"]
        if (two["mode"] != 2 or two["vertical_offset"] or c[36]["hp"] > 32
                or c[37]["hp"] < c[36]["hp"] or abs(one["world_y"]-y) > 30):
            return
        threats = [(u["role"], m[k]) for k in range(28, 36)
                   if (u := c.get(k, {})).get("hp") and u.get("role") in (55, 63, 68)
                   and u["role"] == u.get("form") and positioned(m.get(k, {}))]
        if (section == 3 and one["mode"] == 6 and 30 <= x-one["world_x"] <= 80
                and abs(one["world_y"]-y) <= 12):
            # A sailor at the spear's feet is still down. Throw before the
            # one coming from the right can interrupt a rising spear attack.
            wave = [t for r, t in threats if r == 63]
            if (len(wave) == 3 and any(t["mode"] == 1 and 105 <= t["world_x"]-x <= 155
                                       and abs(t["world_y"]-y) <= 12 for t in wave)
                    and any(t["mode"] == 8 and abs(t["world_x"]-x) < 15
                            and abs(t["world_y"]-y) <= 8 for t in wave)):
                return "0x022A"
        if section == 3 and one["mode"] == 3 and 50 <= x-one["world_x"] <= 120:
            # Both sailors in front have been knocked back. Don't walk into
            # their wake-up slashes. The third is still behind the spear.
            dx = [t["world_x"]-x for r, t in threats if r == 63 and t["mode"] == 8
                  and abs(t["world_y"]-y) <= 25]
            if (len(threats) == 3 and sum(-300 <= d <= -150 for d in dx) == 2
                    and any(d >= 150 for d in dx)):
                return "0x022A"
        if (section == 4 and one["mode"] == 2 and not one["vertical_offset"]
                and 0 <= x-one["world_x"] <= 20 and one["world_y"] < y):
            dx = [t["world_x"]-x for r, t in threats if r == 68 and t["mode"] == 1
                  and 20 <= t["world_y"]-y <= 60]
            if (len(dx) == 2 and min(dx) < -240 and 105 <= max(dx) <= 180
                    and any(r == 55 and t["world_x"] < x-180 for r, t in threats)):
                return "0x022D"

    def poll(self, f, s, c, m, keys, *, busy=False):
        section = s.get("section_signal")
        if self.wheel is None:
            if (section not in (3, 4) or not _river_pair(s, c, m, keys, busy)
                    or s["players"][1].get("weapon_id_hint") != "0x024D"):
                return
            if section not in self.tried:
                self.seat, code = 2, self._aim(section, c, m)
            elif (section == 3 and self.gold_spent and not self.medicine_tried
                  and not any(c.get(k, {}).get("hp") for k in range(28, 36))
                  and m[36]["mode"] == 2 and not m[36]["vertical_offset"]
                  and c[36]["hp"] <= 32 and c[36]["hp"] + 30 <= c[37]["hp"]):
                self.seat, code = 1, "0x021C"
            else:
                return
            if not code or not (count := (bag(s["players"][self.seat]) or {}).get(code)):
                return
            if self.seat == 1:
                self.medicine_tried = True
            self.tried.add(section)
            self.wheel, self.room = _Seal(f, code, count, once=True), section
        elif (self.last != f-1 or section != self.room or s.get("phase_byte") != 4
              or s.get("chapter") != 6 or busy or any(key & D for key in keys)
              or any(s.get(k) for k in ("boss", "second_boss", "transition", "prompt"))
              or not (s.get("players") or {}).get(self.seat) or not positioned(m.get(self.seat+35, {}))
              or any(c.get(k, {}).get("hp") for k in (38, 39))
              or not all(c.get(i, {}).get("hp") and c[i].get("role") == role
                         for i, role in ((36, 5), (37, 13)))):
            self.wheel = None
            return
        self.last = f
        wheel, player = self.wheel, s["players"][self.seat]
        if (self.seat == 1 and wheel.sent is None
                and any(c.get(k, {}).get("hp") for k in range(28, 36))):
            self.wheel = None
            return "岸边来敌，普通孔明停止选药", (C if player.get("open_panel") == "items" else 0, keys[1])
        key = wheel.poll(f, s, self.seat, player, m[35+self.seat])
        if wheel.done:
            if wheel.code == "0x022A" and wheel.sent is not None:
                stock = bag(player)
                self.gold_spent = stock is not None and stock.get(wheel.code, 0) < wheel.count
            self.wheel = None
        if self.seat == 1:
            return "水兵已清，普通孔明用威灵仙补血", (key, keys[1])
        note = "水兵将起身，血赵云留距投金珠" if section == 3 else "双虎夹击，血赵云投铁莲花"
        return note, (keys[0], key)


class RaftEvasion:
    """Prioritize a shared sidestep on the raft and escape the landing pincer."""

    sidestep = brace = beach = None
    turn_back = step_out = bank_dodge = axe = axe_last = None
    back_step = back_last = None
    rear_tiger = None

    def __init__(self):
        self.leap = self.shore = self.last = None
        self.done = self.left = False

    def poll(self, f, s, c, m, keys, *, busy=False):
        if ((s.get("players") or {}).get(1) or {}).get("weapon_id_hint") == "0x0262":
            if _river_pair(s, c, m, keys, busy, primary=("0x0262",)):
                if s["section_signal"] == 4:
                    return self._rear_tiger(f, s, c, m, keys)
                return self._sword_tigers(f, s, c, m, keys)
            return
        if not hasattr(self, "cover"):
            self.cover = RaftCover()
        item = self.cover.poll(f, s, c, m, keys, busy=busy)
        if item:
            return item
        if not _river_pair(s, c, m, keys, busy):
            self.done = self.leap is not None
            self.left = self.shore is not None
            return
        if self.last is not None and f != self.last + 1:
            self.done = self.leap is not None
            self.left = self.shore is not None
        if f-1 != self.last:
            self.sidestep = None
        if f-1 != self.last or getattr(self, "section", None) != s["section_signal"]:
            self.brace = None
        self.section, self.last = s["section_signal"], f
        if s["section_signal"] == 4:
            return self._tiger(f, c, m)
        if (s["section_signal"] == 3 and c[37]["hp"] <= 11 and keys[1] == A
                and m[37]["mode"] == 2 and not m[37]["vertical_offset"]
                and m[36]["world_x"] - m[37]["world_x"] > 60):
            # A newly landed sailor can be nearer than the aimed target.
            # Face him for this press only, then re-evaluate the hit.
            for j in range(28, 36):
                u, t = c.get(j, {}), m.get(j, {})
                if (u.get("hp") and u.get("role") == u.get("form") == 63
                        and positioned(t) and t["mode"] == 2 and not t["vertical_offset"]
                        and 16 <= t["world_x"]-m[37]["world_x"] <= 56
                        and abs(t["world_y"]-m[37]["world_y"]) <= 9):
                    return "水兵贴身，血赵云转向迎击", (keys[0], RIGHT | A)
        order = self._thrust(f, c, m, keys)
        if order:
            return order
        if s["players"][1]["weapon_id_hint"] == "0x024D":
            if self.section == 2:
                if (c[36]["hp"] <= 16 and c[37]["hp"] >= 30
                        and all(s["players"][i].get("lives_with_current") == 1 for i in (1, 2))):
                    answer = self._rear_landing(f, c, m, keys)
                    if answer:
                        return answer
                return self._ice_raft(f, c, m, keys)
            attack = self._axes(f, c, m, keys)
            if attack:
                return attack
            return self._bank_tiger(f, c, m)
        if s["players"][1]["weapon_id_hint"] != "0x024C":
            return
        if s["section_signal"] == 2 and not self.done:
            return self._raft(f, c, m)
        if s["section_signal"] == 3:
            order = self._water_landing(f, s, c, m, keys)
            if order:
                return order
        if s["section_signal"] == 3 and not self.left:
            return self._landing(f, c, m, keys)

    bank_cover = cover_last = None

    def _rear_tiger(self, f, s, c, m, keys):
        """The spear has the front. Do not back into the tiger's pounce."""
        body = m[36]
        if (s["players"][1].get("lives_with_current") != 2
                or s["players"][2].get("lives_with_current") != 1 or c[36]["hp"] > 16
                or m[37]["world_x"]-body["world_x"] < 150
                or body["mode"] != 2 or body["vertical_offset"]):
            return
        if self.rear_tiger is None:
            if not keys[0] & LEFT or not 195 <= body["world_y"] <= 210:
                return
            for j in range(28, 36):
                tiger, pos = c.get(j, {}), m.get(j, {})
                if (tiger.get("role") == tiger.get("form") == 68 and tiger.get("hp")
                        and positioned(pos) and pos["mode"] == 3
                        and 0 < body["world_x"]-pos["world_x"] < 170
                        and abs(body["world_y"]-pos["world_y"]) <= 18):
                    self.rear_tiger = f, j
                    break
            else:
                return
        start, slot = self.rear_tiger
        if f-start < 18 and c.get(slot, {}).get("hp") and c[slot].get("role") == 68:
            return "普通孔明向下避开身后扑来的老虎", (DOWN, keys[1])

    def _sword_tigers(self, f, s, c, m, keys):
        """Let Zhao Yun finish picking up the water before the two tigers close in."""
        if (s["section_signal"] != 3 or any(s["players"][i].get("lives_with_current") != 1
                                           for i in (1, 2))):
            return
        one, two = s["players"][1], s["players"][2]
        a, b = m[36], m[37]
        if (worn(one) != "0x026F" or worn(two) != "0x026D"
                or not (bag(two) or {}).get(WATER)):
            return
        if self.bank_cover is None:
            if (a["mode"] != 2 or a["vertical_offset"]
                    or c[36]["hp"] > c[37]["hp"] or not 0 <= a["world_x"] - b["world_x"] <= 95
                    or any(not c.get(n, {}).get("hp") or c[n].get("role") != role or c[n].get("form") != role
                           or not positioned(m.get(n, {})) for n, role in ((28, 55), (29, 68), (30, 68)))
                    or not 140 <= a["world_x"] - m[28]["world_x"] <= 260
                    or not m[30]["world_x"] < m[29]["world_x"] < a["world_x"]
                    or m[30]["mode"] != 1):
                return
            self.bank_cover = f
        elif self.cover_last != f - 1 or a["mode"] in (8, 9, 10, 11, 12):
            return
        if f - self.bank_cover <= 12:
            self.cover_last = f
            return "两虎夹击，普通孔明向左迎风掸尘", (motion_key("236A", LEFT, f - self.bank_cover) or 0, keys[1])

    def _axes(self, f, c, m, keys):
        one, two = m[36], m[37]
        if self.axe is None:
            if (one["mode"] != 2 or one["vertical_offset"]
                    or two["world_y"]-one["world_y"] < 35 or c[36]["hp"] > c[37]["hp"]):
                return
            axes = {k: m[k] for k in range(28, 36)
                    if (u := c.get(k, {})).get("hp") and u.get("role") == u.get("form") == 56
                    and positioned(m.get(k, {}))}
            if len(axes) != 2 or not any(t["world_x"] > two["world_x"]
                                         and abs(t["world_y"]-two["world_y"]) <= 20 for t in axes.values()):
                return
            for k, t in axes.items():
                if (90 <= one["world_x"]-t["world_x"] <= 125 and abs(one["world_y"]-t["world_y"]) <= 17
                        and t["mode"] in (1, 2, 3)):
                    self.axe = f, k
                    break
            else:
                return
        start, k = self.axe
        key = motion_key("236A", LEFT, f-start)
        if (key is not None and (f == start or self.axe_last == f-1)
                and one["mode"] not in (8, 9, 10, 11, 12)
                and c.get(k, {}).get("hp") and c[k]["role"] == 56 and positioned(m.get(k, {}))
                and m[k]["world_x"] < one["world_x"]):
            self.axe_last = f
            return "上下路各有斧兵，普通孔明向左迎风掸尘", (key, keys[1])

    def _thrust(self, f, c, m, keys):
        # When separated, guard the exposed spear on its own. On landing
        # the leading fan can be committed to an attack and keep attacking.
        a, b = m[36], m[37]
        if self.brace is None:
            dx = a["world_x"] - b["world_x"]
            exposed = (dx < -65 and c[37]["hp"] <= 11 if self.section == 2
                       else a["mode"] == 3 and 44 < dx < 150)
            if not exposed or b["mode"] != 2 or b["vertical_offset"]:
                return
            for j in range(28, 36):
                u, foe = c.get(j, {}), m.get(j, {})
                if (u.get("hp") and u.get("role") == u.get("form") == 63 and positioned(foe)
                        and foe["mode"] == 3 and -65 <= foe["vertical_offset"] <= -33
                        and 95 <= foe["world_x"]-b["world_x"] <= 205
                        and abs(foe["world_y"]-b["world_y"]) <= 10):
                    self.brace = f, j
                    break
            else:
                return
        start, j = self.brace
        if (f-start >= 25 or not c.get(j, {}).get("hp") or c[j]["role"] != 63
                or b["mode"] in (8, 9, 10, 11, 12) or not positioned(m.get(j, {}))
                or m[j]["world_x"] < b["world_x"]):
            self.brace = None
            return
        return "水兵同线跃刺，血赵云面右格挡", (keys[0], RIGHT | C)

    def _tiger(self, f, c, m):
        # Two grounded players low on the riverbank can leave the line of
        # the approaching tiger together. Do not follow the fallen one.
        pair = m[36], m[37]
        if self.sidestep is None:
            if (any(u["mode"] != 2 or u["vertical_offset"] or u["world_y"] < 208 for u in pair)
                    or abs(pair[0]["world_x"]-pair[1]["world_x"]) > 90):
                return
            for j in range(28, 36):
                actor, foe = c.get(j, {}), m.get(j, {})
                if (actor.get("hp") and actor.get("role") == actor.get("form") == 68
                        and positioned(foe) and foe["mode"] in (2, 3) and not foe["vertical_offset"]
                        and 155 <= foe["world_x"]-max(u["world_x"] for u in pair) <= 265
                        and max(abs(foe["world_y"]-u["world_y"]) for u in pair) <= 12):
                    self.sidestep = f, j
                    break
            else:
                return
        start, j = self.sidestep
        if (f-start >= 48 or not c.get(j, {}).get("hp") or c[j]["role"] != 68
                or any(u["mode"] != 2 for u in pair)):
            self.sidestep = None
            return
        return "避开岸边猛虎扑击，两人同时上移", (UP, UP)

    def _raft(self, f, c, m):
        if self.leap is None:
            # A separated line can already punish the first group. Act only
            # when one thrust could catch both players and knock one out.
            if (min(c[36]["hp"], c[37]["hp"]) > 11
                    or abs(m[36]["world_x"] - m[37]["world_x"]) > 42
                    or abs(m[36]["world_y"] - m[37]["world_y"]) > 20
                    or any(m[k]["mode"] != 2 or m[k]["vertical_offset"] or m[k]["world_y"] > 180
                           for k in (36, 37))):
                return
            for k in range(28, 36):
                body, foe = m.get(k, {}), c.get(k, {})
                if (not foe.get("hp") or foe.get("role") != 63 or foe.get("form") != 63 or not positioned(body)
                        or body["mode"] != 3 or not -75 <= body["vertical_offset"] <= 0):
                    continue
                if all(55 <= body["world_x"] - m[t]["world_x"] <= 256
                       and abs(body["world_y"] - m[t]["world_y"]) <= 24 for t in (36, 37)):
                    self.leap = f, k
                    break
            if self.leap is None:
                return
        start, k = self.leap
        body = m.get(k, {})
        if (f - start >= 66 or not c.get(k, {}).get("hp") or c[k].get("role") != 63 or c[k].get("form") != 63
                or not positioned(body) or body["mode"] != 3
                or any(body["world_x"] < m[t]["world_x"] - 22 or m[t]["mode"] in (8, 9, 10, 11, 12)
                       for t in (36, 37))):
            self.done = True
            return
        return "水兵同线跳刺，两人往下错开", (DOWN, DOWN)

    def _landing(self, f, c, m, keys):
        one, two = m[36], m[37]
        if self.shore is None:
            if (c[36]["hp"] > 11 or one["mode"] != 2 or one["vertical_offset"]
                    or two["mode"] != 2 or two["vertical_offset"]):
                return
            # The bridge can leave a stale role-56 record far past the scene.
            # Require a real pair appearing from opposite ends on the beach.
            sides = set()
            for k in range(28, 36):
                body = m.get(k, {})
                if (c.get(k, {}).get("hp") and c[k].get("role") == c[k].get("form") == 56
                        and positioned(body) and body["mode"] == 1
                        and abs(body["world_y"] - one["world_y"]) <= 60):
                    dx = body["world_x"] - one["world_x"]
                    if 120 < abs(dx) < 510:
                        sides.add(dx < 0)
            if len(sides) < 2:
                return
            self.shore = f
        if f - self.shore >= 38 or one["mode"] in (8, 9, 10, 11, 12):
            self.left = True
            return
        return "敌人从两侧上岸，孔明先避向右上", (RIGHT | UP, keys[1])

    def _water_landing(self, f, s, c, m, keys):
        """Slip past a soldier landing on the fan's right. Only the spear keeps attacking."""
        hero, ally = m[36], m[37]
        x, y = hero["world_x"], hero["world_y"]
        if self.beach is None:
            if (not 0 < c[36]["hp"] <= 20 or c[37]["hp"] < 30 or hero["mode"] != 2
                    or hero["vertical_offset"] or y < 192 or abs(x - ally["world_x"]) > 50
                    or abs(y - ally["world_y"]) > 25 or worn(s["players"][1]) != "0x026F"
                    or worn(s["players"][2]) != "0x026D"):
                return
            for k in range(28, 36):
                body, u = m.get(k, {}), c.get(k, {})
                if (u.get("role") == u.get("form") == 63 and u.get("hp") and positioned(body)
                        and body["mode"] == 1 and -18 <= body["vertical_offset"] <= 0
                        and 30 < body["world_x"] - x < 104 and abs(body["world_y"] - y) < 17):
                    self.beach = f, k
                    break
        if self.beach is not None:
            start, k = self.beach
            if (0 <= f - start < 35 and hero["mode"] == 2 and c.get(k, {}).get("role") == 63
                    and c[k].get("hp")):
                return "右侧水兵正落地，孔明从右下方穿过", (RIGHT | DOWN, keys[1])

    def _rear_landing(self, f, c, m, keys):
        """Stay clear of the first thrust as two sailors board from the left."""
        fan, spear = m[36], m[37]
        x, y = fan["world_x"], fan["world_y"]
        if self.back_step is None:
            if (fan["mode"] != 2 or fan["vertical_offset"] or spear["mode"] != 2
                    or not 85 <= spear["world_x"]-x <= 155 or abs(y-spear["world_y"]) > 18):
                return
            sailors = [m[k] for k in range(28, 36) if c.get(k, {}).get("role") == 63
                       and c[k].get("form") == 63 and c[k].get("hp") and positioned(m.get(k, {}))
                       and m[k]["mode"] == 1 and 70 <= x-m[k]["world_x"] <= 145]
            if (not any(not body["vertical_offset"] and 5 < body["world_y"]-y <= 27 for body in sailors)
                    or not any(-82 <= body["vertical_offset"] <= -38 for body in sailors)):
                return
            self.back_step = f
        elif f-self.back_step >= 11 or self.back_last != f-1 or fan["mode"] not in (2, 3, 6):
            return
        self.back_last = f
        key = motion_key("28A", LEFT, f-self.back_step) or 0
        return "两名水兵从左侧登筏，普通孔明小步错线迎击", (key, keys[1])

    def _ice_raft(self, f, c, m, keys):
        """Cover the rear sailor first. A later jumper may appear directly behind the spear."""
        fan, spear = m[36], m[37]
        x, y = fan["world_x"], fan["world_y"]
        u, v = spear["world_x"], spear["world_y"]
        sailors = [m[k] for k in range(28, 36) if c.get(k, {}).get("role") == 63
                   and c[k].get("form") == 63 and c[k].get("hp") and positioned(m.get(k, {}))]
        if (self.turn_back is None and fan["mode"] == 2 and not fan["vertical_offset"]
                and y >= 209 and x - u >= 60 and abs(y - v) <= 14 and len(sailors) >= 3
                and sum(b["world_x"] - x > 74 for b in sailors) >= 2
                and any(0 < u - b["world_x"] <= 95 and abs(b["world_y"] - v) < 14
                        and b["mode"] in (2, 3, 8) and not b["vertical_offset"] for b in sailors)):
            self.turn_back = f
        if (self.turn_back is not None and 0 <= f - self.turn_back < 26
                and fan["mode"] not in (8, 9, 10, 11, 12)):
            key = motion_key("236A", LEFT, f - self.turn_back) or 0
            return "血赵云身后有水兵，孔明向左迎风掸尘", (key, keys[1])
        if (self.step_out is None and spear["mode"] == 2 and not spear["vertical_offset"]
                and u - x >= 72 and fan["mode"] == 6 and v > 190
                and any(b["mode"] == 1 and -52 <= b["vertical_offset"] <= 0
                        and 18 < b["world_x"] - u < 123 and abs(b["world_y"] - v) < 19 for b in sailors)):
            self.step_out = f
        if (self.step_out is not None and 0 <= f - self.step_out < 35
                and spear["mode"] not in (8, 9, 10, 11, 12)):
            return "水兵落在血赵云身后，向下避开直刺", (keys[0], DOWN)

    def _bank_tiger(self, f, c, m):
        """Stepping clear alone redirects a close pounce onto the other player."""
        pair = m[36], m[37]
        if any(a["mode"] != 2 or a["vertical_offset"] for a in pair):
            return
        if self.bank_dodge is None:
            if min(a["world_y"] for a in pair) < 203:
                return
            for k in range(28, 36):
                u, tiger = c.get(k, {}), m.get(k, {})
                if (u.get("role") == u.get("form") == 68 and u.get("hp") and positioned(tiger)
                        and tiger["mode"] == 3 and all(40 < tiger["world_x"] - a["world_x"] <= 134
                        and abs(tiger["world_y"] - a["world_y"]) <= 18 for a in pair)):
                    self.bank_dodge = f, k
                    break
            else:
                return
        start, k = self.bank_dodge
        if 0 <= f - start < 25 and c.get(k, {}).get("role") == 68 and c[k].get("hp"):
            return "猛虎近身扑击，两人上移避开同一条线", (UP, UP)


class PairBoard:
    departed = None

    def __init__(self):
        self.start = self.health = self.stock = self.last = None
        self.departed = None
        self.leave = False

    def poll(self, f, s, c, m, keys, *, busy=False):
        if self.last != f - 1:
            self.__init__()
        self.last = f
        old, self.health = self.health, c.get(36, {}).get("hp")
        if busy or any(key & D for key in keys) or not _after_battle(s, c, m, self.departed):
            self.start = self.stock = None
            self.departed = None
            self.leave = False
            return
        cam, timer = s.get("camera") or {}, s.get("timer_hint")
        cx, cy = cam.get("x"), cam.get("y")
        if not all(type(n) is int for n in (cx, cy, timer)) or not 0 <= timer <= 12:
            return
        step = [_bridge(s, c, m[k], cx, cy) for k in (36, 37)]
        # Phase 4 starts as soon as ONE player steps off the bridge. Keep
        # steering the player who is still on the planks until both descend.
        if s["phase_byte"] == 4:
            if all(step) and any(m[k]["mode"] == 2 and 150 <= m[k]["world_y"] <= 239
                                 and not m[k]["vertical_offset"] for k in (36, 37)):
                # A jumper's HUD vanishes before the last hero reaches the
                # opening. Remember that seat only after seeing its descent.
                for k in (36, 37):
                    if m[k]["mode"] == 1 and m[k]["world_y"] > 239:
                        self.departed = k - 35
                pads = tuple(step[k - 36][0] if m[k]["mode"] == 2 and m[k]["world_y"] <= 239
                             and not m[k]["vertical_offset"] else 0 for k in (36, 37))
                return "同伴已跳下，桥上另一人继续对齐下筏口", pads
            return
        if all(step):
            # A player still on the upper lip can run into the end of the
            # planks once the leader enters the raft and the camera changes.
            pads = [part[0] for part in step]
            for n, k in enumerate((36, 37)):
                rear, lead = m[k], m[73 - k]
                if (pads[n] == RIGHT and rear["mode"] == 2 and not rear["vertical_offset"]
                        and rear["world_y"] < 216 and lead["world_y"] - rear["world_y"] > 4
                        and lead["world_x"] - rear["world_x"] >= 72):
                    pads[n] |= DOWN
            return "两人各自对准桥缝，向下进入油江", tuple(pads)
        if self.leave:
            return "先带动桥面，等下筏口出现", (RIGHT, RIGHT)
        if self.start is None and (not old or self.health <= old):
            return
        # Sending the spear ahead scrolls the left-hand coat out of reach.
        # Leave both pickups to the shared allocator while an upgrade is visible.
        if timer >= 5 and choose_armor(s, c, threat="雷"):
            self.start = self.stock = None
            return
        refill = next((obj for obj in s.get("drops") or () if obj.get("kind") == "seal_refill"
                       and type(obj.get("center_x")) is int and type(obj.get("lane_y")) is int), None)
        pack = bag(s["players"][1])
        if self.start is None:
            if (not refill or not pack or timer < 5 or self.health < 30
                    or not all(k in pack for k in (XIAHOU_SEAL, CAO_REN_SEAL))):
                return
            self.start, self.stock = f, pack
        if (timer < 5 or f - self.start >= 180 or not refill or pack is not None
                and any(pack.get(k, 0) > self.stock[k] for k in (XIAHOU_SEAL, CAO_REN_SEAL))):
            self.leave = True
            return "拾取结束或时间不足，两人先上桥", (RIGHT, RIGHT)
        # The lamp can overlap the writ. Approach the right shoulder of the
        # writ and keep the second player clear until the stock has changed.
        body = m[36]
        dx = refill["center_x"] + cx + 10 - body["world_x"]
        dy = refill["lane_y"] + cy - body["world_y"]
        key = (RIGHT if dx > 3 else LEFT if dx < -3 else 0) | (DOWN if dy > 2 else UP if dy < -2 else 0)
        if not key and (f - self.start) % 9 < 4:
            key = A
        return "孔明吃完食物再取军令状，血赵云先往桥头走", (key, RIGHT)
