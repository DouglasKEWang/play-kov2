"""Two survivors facing mounted Meng You. Move off his line before the next charge."""
if __package__:
    from .kov2_state import item_ready
    from .live_chifeng_pass import spear_armour, sword_armour
    from .live_duo_armor import worn
    from .live_fan_pass import MILITIA
    from .live_huarong import _Seal
    from .live_items import CAO_REN_SEAL, XIAHOU_SEAL
    from .live_mountain_tiger import TIGER, SpearTiger, TigerCover, can_cover
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .pgm import A, B, D, DOWN, LEFT, RIGHT, UP
else:
    from kov2_state import item_ready
    from live_chifeng_pass import spear_armour, sword_armour
    from live_duo_armor import worn
    from live_fan_pass import MILITIA
    from live_huarong import _Seal
    from live_items import CAO_REN_SEAL, XIAHOU_SEAL
    from live_mountain_tiger import TIGER, SpearTiger, TigerCover, can_cover
    from live_moves import motion_key
    from live_throw import bag, positioned
    from pgm import A, B, D, DOWN, LEFT, RIGHT, UP


def _present(s, c, m, role=42, ally=29):
    boss, fan, spear = (c.get(k, {}) for k in (28, 36, 37))
    panel = s.get("boss") or {}
    return (s.get("chapter") == s.get("chapter_signal") == 6 and s.get("phase_byte") == 0
            and s.get("section_signal") in (0, 1, 2)
            and not (s.get("second_boss") or s.get("transition") or s.get("prompt"))
            and (not panel or panel.get("name") == "孟优" and panel.get("slot") in (None, 1))
            and boss.get("role") == boss.get("form") == role and 0 < (boss.get("hp") or 0) <= 704
            and not any(c.get(k, {}).get("role") in (41, 42, 45) and c[k].get("hp")
                        for k in range(29, 36))
            and fan.get("form") == 5 and fan.get("role") in (5, ally) and fan.get("hp")
            and spear.get("role") == spear.get("form") == 13 and spear.get("hp")
            and not any(c.get(k, {}).get("hp") for k in (38, 39))
            and all(positioned(m.get(k, {})) for k in (28, 36, 37)))


def _ice_flank(c, m, reach=500):
    """The mounted rider enters from the right. Let the rear group get close enough for militia."""
    pursuers = [m[k] for k in range(29, 36) if c.get(k, {}).get("role") in (48, 58, 59)
                and c[k].get("hp") and positioned(m.get(k, {}))]
    return len(pursuers) >= 3 and any(0 < m[37]["world_x"] - b["world_x"] < reach for b in pursuers)


def _approach(s, c, m, seal=XIAHOU_SEAL, *, prepare=False, support=MILITIA):
    # Earlier waves can leave soldiers behind the camera. Use both the
    # approaching elephant and our own formation, not a stale boss name.
    players, boss = s.get("players") or {}, m[28]
    ice = (players.get(1) or {}).get("weapon_id_hint") == "0x024D"
    cao = seal == CAO_REN_SEAL
    tiger = support == TIGER
    if tiger and not cao:
        return
    if (set(players) != {1, 2} or c[36]["role"] != 5 or c[28]["hp"] != 704
            or boss["mode"] != 1 or boss["vertical_offset"] or s.get("position_suspended")
            or cao and not ice or not cao and (c[36]["hp"] > 60 or c[37]["hp"] > (60 if ice else 48))):
        return
    if ice and (worn(players[1]) != "0x026D" or worn(players[2]) != "0x026B"
                or not prepare and not _ice_flank(c, m, 390 if tiger else 500)):
        return
    for i, weapon in ((1, "0x024D" if ice else "0x024C"), (2, "0x0243")):
        p, body = players[i], m[35 + i]
        if (p.get("lives_with_current") != 1 or p.get("weapon_id_hint") != weapon
                or ((p.get("gauge_full") or 0) < 2 if cao and not tiger else p.get("gauge_full") != 1)
                or body["mode"] != 2 or body["vertical_offset"]
                or not (140 if ice else 170) <= boss["world_x"] - body["world_x"] <= 260
                or abs(body["world_y"] - boss["world_y"]) > 32):
            return
    if not prepare and not any(c.get(k, {}).get("hp") and c[k].get("role") in (48, 58, 59)
                               for k in range(29, 36)):
        return
    a, b = bag(players[1]) or {}, bag(players[2]) or {}
    count, reserve = a.get(seal, 0), b.get(support, 0)
    if tiger and (count != 2 or reserve != 1):
        return
    if (ice or c[36]["hp"] > 32) and (count < (3 if cao and not tiger else 2) or not ice and worn(players[2]) != "0x026D"):
        return
    if (count and reserve and (prepare or item_ready(s, 1, seal, count))
            and item_ready(s, 2, support, reserve)):
        return count


def _rear(c, m, x, y, dx):
    for k in range(29, 36):
        u, body = c.get(k, {}), m.get(k, {})
        if not u.get("hp") or u.get("role") == 56 or not positioned(body):
            continue
        delta = body["world_x"] - x
        if (body["mode"] == 3 and delta * dx < 0 and abs(delta) < 145
                and abs(body["world_y"] - y) < 26 and abs(body["vertical_offset"]) < 39):
            return True
    return False


class _SwordFoot:
    """Leave the rear thrusts to Cao Ren, then cover the next spear attack."""
    step = last = cover = wind = None

    def poll(self, f, s, c, m, keys):
        if (s.get("chapter") != 6 or s.get("chapter_signal") != 6 or s.get("phase_byte") != 0
                or s.get("transition") or s.get("prompt") or s.get("second_boss") or s.get("pause_combat")
                or any(c.get(i, {}).get("hp") for i in (38, 39))
                or c.get(28, {}).get("role") != 45 or c[28].get("form") != 45 or not c[28].get("hp")
                or c.get(36, {}).get("role") not in (5, 26) or c[36].get("form") != 5
                or c.get(37, {}).get("role") != 13 or c[37].get("form") != 13
                or not c[36].get("hp") or not c[37].get("hp") or any(k & D for k in keys)
                or any(not positioned(m.get(i, {})) for i in (28, 36, 37))):
            return
        seats = s.get("players") or {}
        one, two = seats.get(1) or {}, seats.get(2) or {}
        a, b, foe = m[36], m[37], m[28]
        if (not two.get("panel_closed") or two.get("open_panel") or one.get("open_panel")
                or two.get("weapon_id_hint") != "0x0243" or two.get("lives_with_current") != 1):
            return
        if c[36]["role"] == 26:
            if self.step is None:
                if (b["mode"] != 2 or b["vertical_offset"] or c[37]["hp"] > 24
                        or two.get("gauge_full") != 0 or not 100 <= foe["world_x"] - b["world_x"] <= 235
                        or b["world_y"] > 208 or a["world_x"] - b["world_x"] < 98):
                    return
                line = [k for k in range(29, 36) if c.get(k, {}).get("hp") and c[k].get("role") == 48
                        and positioned(m.get(k, {})) and m[k]["mode"] in (2, 3)
                        and abs(m[k]["world_y"] - b["world_y"]) < 25
                        and 0 < m[k]["world_x"] - b["world_x"] < 165]
                if len(line) < 2:
                    return
                self.step = f
            if (f - self.step > 65 or self.last is not None and self.last != f - 1
                    or b["mode"] in (8, 9, 10, 11, 12)):
                return
            self.last = f
            return "血赵云起身后左下错开两支长枪", (keys[0], LEFT | DOWN)
        if (not one.get("panel_closed") or one.get("weapon_id_hint") != "0x0262"
                or a["mode"] in (8, 9, 10, 11, 12)):
            return
        # A single down input is also ordinary lane movement. Wait for
        # the spear to commit before spending Kongming's last gauge.
        if self.cover is None:
            if (one.get("gauge_full") != 1 or not two.get("gauge_full")
                    or c[28]["hp"] > 100 or foe["mode"] != 8 or a["mode"] != 2 or a["vertical_offset"]
                    or keys[1] != DOWN or not 92 < foe["world_x"] - a["world_x"] <= 145
                    or not 0 < foe["world_x"] - b["world_x"] <= 125
                    or abs(a["world_y"] - foe["world_y"]) > 24 or c[37]["hp"] > 24):
                self.wind = None
                return
            if self.wind is None or self.last != f - 1:
                self.wind = f
            self.last = f
            if f - self.wind < 2:
                return
            self.cover = f
        elif self.last != f - 1:
            return
        age = f - self.cover
        if age <= 11:
            self.last = f
            return "血赵云起枪，普通孔明落雷术掩护", (motion_key("46B", RIGHT, age) or 0, keys[1])


class MountainRide:
    tiger = spear_tiger = None
    support = MILITIA
    ice = False
    selection = None
    ally, seal, militia, uses = 29, XIAHOU_SEAL, 1, 1
    book_at = book_paid = None
    protected = returned = confirmed = False
    extra = foot = slash = flank = cut = cut_last = None

    def __init__(self):
        self.start = self.last = self.count = None
        self.done = self.called = False
        self.paid = set()
        self.move, self.release, self.hold, self.spent = {}, {}, {}, {}
        self.escape = self.turn = 0

    # The red sword leaves the front pair short on meter, but the floor
    # pickups can supply both Cao Ren and a militia charge. Select while
    # the rider is still entering. Spending before the pursuers arrive
    # wastes the militia, and selecting again under charge is unsafe.
    wall_wheels = None
    sword_front = False
    spear_front = False
    charge_book = None

    def _wall(self, f, s, c, m, keys):
        p = s.get("players") or {}
        a, b, foe = m[36], m[37], m[28]
        if self.wall_wheels is None:
            # Wu after the Zhang He rematch. Use the spare Xiahou Dun seals
            # even if the armour went to Kongming and the pair kept their
            # charges. The halberd must be in the pack, not in the spear hand.
            rematch = (sword_armour(s, c) and (bag(p[2]) or {}).get("0x025C") == 1
                       and (bag(p[2]) or {}).get(TIGER) == 1 and (bag(p[1]) or {}).get("0x0233")
                       and (bag(p[1]) or {}).get(XIAHOU_SEAL, 0) >= 2)
            xiahou = rematch or (spear_armour(s, c) and p[2].get("gauge_full") == 0
                      and p[1].get("gauge_full") == 2 and (bag(p[1]) or {}).get("0x021B") == 1
                      and (bag(p[1]) or {}).get(XIAHOU_SEAL, 0) >= 2
                      and (bag(p[2]) or {}).get(TIGER) == 1)
            rear_ready = spear_armour(s, c) and p[2].get("gauge_full") == 2
            tiger_ready = (rear_ready and p[1].get("gauge_full") == 2
                           and c[36]["hp"] <= 48 and c[37]["hp"] <= 16
                           and (bag(p[2]) or {}).get("0x025C") == 1 and (bag(p[2]) or {}).get(TIGER) == 1)
            front = sword_armour(s, c) or rear_ready
            if (set(p) != {1, 2} or c[36]["role"] != 5 or s.get("pause_combat")
                    or s.get("position_suspended") or s.get("section_signal") not in (
                        (0, 1) if rear_ready or rematch else (0,))
                    or c[28]["hp"] != 704 or foe["mode"] != 1 or foe["vertical_offset"]
                    or not front and (worn(p[2]) != "0x026D" or worn(p[1]) != "0x026B")
                    or p[1].get("weapon_id_hint") != "0x0262" or p[2].get("weapon_id_hint") != "0x0243"
                    or not rematch and (p[1].get("gauge_full") != (2 if tiger_ready or xiahou else 1)
                                        or p[2].get("gauge_full") != (2 if front else 0))
                    or any(q.get("lives_with_current") != 1 or q.get("open_panel") or not q.get("panel_closed")
                           for q in p.values())
                    or any((h["mode"] != 2 and not (xiahou and h is a and h["mode"] == 3))
                           or h["vertical_offset"] or not 135 <= foe["world_x"] - h["world_x"] <= 215
                           or abs(foe["world_y"] - h["world_y"]) > 26 for h in (a, b))
                    or _ice_flank(c, m, 350)):
                return
            seal = XIAHOU_SEAL if xiahou else CAO_REN_SEAL
            seals = (bag(p[1]) or {}).get(seal, 0)
            self.support = TIGER if tiger_ready or xiahou else MILITIA
            militia = (bag(p[2]) or {}).get(self.support, 0)
            if seals < 2 or not militia:
                return
            self.close_mount = bool(rematch)
            self.sword_front = front or xiahou
            self.spear_front = rear_ready
            self.ally, self.seal, self.count, self.militia = (29 if xiahou else 26), seal, seals, militia
            self.wall_wheels = {1: _Seal(f, self.seal, seals, once=True), 2: _Seal(f, self.support, militia, once=True)}
        if (set(p) != {1, 2} or f-self.wall_wheels[1].start > 280 or c[28]["hp"] != 704
                or foe["mode"] != 1 or c[36]["role"] != 5
                or any(p[i].get("open_panel") not in (None, "items") or m[35+i]["vertical_offset"]
                           or m[35+i]["mode"] != 2 and not (
                           self.ally == 29 and i == 1 and m[36]["mode"] == 3 and f-self.wall_wheels[1].start < 8)
                       for i in (1, 2))):
            self.done = True
            return
        selection = [0, 0]
        waiting = False
        for i, pick in self.wall_wheels.items():
            if item_ready(s, i, pick.code, pick.count):
                continue
            waiting = True
            key = pick.poll(f, s, i, p[i], m[35+i])
            if pick.done:
                self.done = True
            selection[i-1] = 0 if key == D else key
        name = "夏侯惇" if self.ally == 29 else "曹仁"
        if waiting:
            if self.support == TIGER:
                return f"战象进场，分选{name}令和白虎神器", tuple(selection)
            return "骑象孟优还在进场，分选将军印（曹仁）和民兵策", tuple(selection)
        if s.get("pause_combat") or not _ice_flank(c, m, 205 if self.sword_front else 250):
            return "双人选好道具，等三名追兵逼近", keys
        self.start, self.protected, self.evade = f, True, {}
        if self.support == TIGER:
            self.spear_tiger = SpearTiger(f, self.count, self.ally,
                                          close_mount=getattr(self, "close_mount", False))
            return f"追兵近身，普通孔明召{name}，血赵云用白虎神器", (D, D)
        return "追兵近身，普通孔明召曹仁，血赵云用民兵策", (D, D)

    def _prepare(self, f, s, c, m, keys):
        """Select Cao Ren before the rear wave arrives. Never spend from the wheel."""
        p = s["players"][1]
        if self.selection is None:
            if (self.tiger is None and can_cover(s, c, m, MILITIA)
                    and worn(p) == "0x026D" and worn(s["players"][2]) == "0x026B"):
                self.tiger = TigerCover(f, MILITIA)
                self.support = TIGER
            if self.tiger and not self.tiger.armed:
                reply = self.tiger.select(f, s, m[37])
                if reply:
                    self.done = self.tiger.pick.done
                    return reply
            if (s.get("pause_combat") or not p.get("panel_closed") or p.get("open_panel")
                    or _ice_flank(c, m, 390 if self.tiger else 500) or p.get("hud_item_id") == XIAHOU_SEAL
                    or any(c.get(k, {}).get("hp") and positioned(m.get(k, {}))
                           and m[k]["mode"] in (2, 3, 6)
                           and abs(m[k]["world_x"] - m[36]["world_x"]) < 260 for k in range(29, 36))):
                return
            count = _approach(s, c, m, CAO_REN_SEAL, prepare=True, support=self.support)
            if not count:
                return
            self.ally, self.seal = 26, CAO_REN_SEAL
            self.selection = _Seal(f, self.seal, count, once=True)
        pick = self.selection
        if (f-pick.start > 170 or c[28]["hp"] != 704 or m[28]["mode"] != 1
                or p.get("open_panel") not in (None, "items") or c[36]["role"] != 5
                or m[36]["mode"] != 2 or m[36]["vertical_offset"]):
            self.done = True
            return
        if not (p.get("hud_item_id") == self.seal and p.get("panel_closed")):
            pad = pick.poll(f, s, 1, p, m[36])
            if pick.done or pad == D:
                self.done = True
            return "战象进场，普通孔明预选将军印（曹仁）", (0 if pad == D else pad, keys[1])
        if self.tiger and not _ice_flank(c, m, 390):
            return "将军印和白虎神器已选，等追兵靠近", keys
        if not _ice_flank(c, m):
            return "将军印已选，等追兵进入民兵策范围", keys

    def poll(self, f, s, c, m, keys, *, busy=False):
        if self.done:
            return
        if (busy or not _present(s, c, m, ally=self.ally)
                or (self.start is not None or self.selection or self.wall_wheels) and self.last != f-1
                or self.start is not None and f-self.start > (4600 if self.spear_tiger else 2700)):
            self.done = self.start is not None or self.selection is not None or self.wall_wheels is not None
            return
        self.last = f
        if self.start is None:
            if any(key & D for key in keys):
                return
            if self.wall_wheels is not None or ((s.get("players") or {}).get(1) or {}).get("weapon_id_hint") == "0x0262":
                return self._wall(f, s, c, m, keys)
            if set(s.get("players") or {}) == {1, 2}:
                selection = self._prepare(f, s, c, m, keys)
                if self.done or selection:
                    return selection
            self.count = _approach(s, c, m, self.seal, support=self.support)
            if not self.count:
                return
            self.militia = bag(s["players"][2])[self.support]
            self.start = f
            self.ice = s["players"][1]["weapon_id_hint"] == "0x024D"
            self.protected = self.ice or c[36]["hp"] > 32
            self.evade = {}
            name = "将军印（曹仁）" if self.ally == 26 else "夏侯惇令"
            if self.tiger:
                return "追兵逼近，孔明召曹仁，血赵云用白虎神器", (D, D)
            return f"战象逼近，孔明用{name}，血赵云用民兵策", (D, D)
        if self.spear_tiger:
            action = self.spear_tiger.poll(f, s, c, m)
            self.confirmed, self.done = self.spear_tiger.confirmed, self.spear_tiger.done
            return action
        if c[36]["role"] == self.ally:
            self.called = True
        elif self.protected and self.called:
            self.returned = True
        if self.extra is not None and not self.confirmed:
            stock = bag((s.get("players") or {}).get(1, {}))
            if (c[36]["role"] == self.ally and stock is not None
                    and stock.get(self.seal, 0) == self.count - self.uses):
                self.confirmed = True
            elif f - self.extra > 55:
                self.done = True
                return
        pads = []
        for i, code, count in ((1, self.seal, self.count), (2, self.support, self.militia)):
            p = (s.get("players") or {}).get(i) or {}
            if i not in self.paid:
                inv = bag(p)
                if inv is not None and inv.get(code, 0) == count - 1:
                    self.paid.add(i)
                if f - self.start >= 36 and i not in self.paid:
                    self.done = True
                    return
                pads.append(0)
            else:
                pads.append(self._respond(f, s, c, m, i, p))
        if not self.called and f - self.start >= 55:
            self.done = True
            return
        if self.book_at is not None and self.book_paid is None:
            stock = bag((s.get("players") or {}).get(2, {}))
            if stock is not None and not stock.get("0x0226"):
                self.book_paid = f
            elif f - self.book_at > 36:
                self.book_paid = False
        if self.charge_book is not None and not self.charge_book.done:
            label = "曹仁缠住战象，血赵云确认孙子兵法"
        elif self.tiger and self.tiger.book and not self.tiger.book.done:
            label = "曹仁牵制战象，血赵云确认孙子兵法"
        elif self.book_at == f:
            label = "血赵云使用已选的吴子兵法"
        elif self.extra == f:
            label = "战象尚未倒下，孔明再召曹仁" if self.ally == 26 else "战象尚未倒下，孔明再用一次夏侯惇令"
        elif 1 in self.hold or 2 in self.hold and self.hold[2][1] != (A | B):
            label = "错开战象冲锋，靠近后再接招"
        elif 2 in self.hold:
            label = "血赵云身后有兵出招，普通攻击加跳跃解围"
        elif not self.called:
            label = "核对降将入场和白虎神器扣件" if self.tiger else "核对降将入场和民兵策扣件"
        elif c[36]["role"] == 26:
            if self.sword_front and (self.confirmed or self.spear_front) and pads[0] in (RIGHT | A, LEFT | A):
                label = "曹仁贴身普攻，血赵云对准战象"
            else:
                label = "曹仁蜻蜓点水，血赵云对准战象" if self.confirmed else "曹仁天马行空，血赵云对准战象"
        elif c[36]["role"] == 29:
            label = "夏侯惇找翻天斩距离，血赵云对准战象"
        else:
            label = "孔明回场，再看战象脚线与剩余气量"
        return label, tuple(pads)

    wall_book = None

    def _foot_book(self, f, s, c, m, keys):
        """Cover the first rush on foot when the spear cannot afford another escape."""
        if (self.wall_wheels is None or not self.confirmed or s.get("transition")
                or s.get("chapter_signal") != 6 or s.get("chapter") != 6 or s.get("phase_byte") != 0
                or s.get("second_boss") or s.get("prompt") or any(c.get(k, {}).get("hp") for k in (38, 39))
                or c.get(28, {}).get("role") != 45 or c[28].get("form") != 45 or not c[28].get("hp")
                or c.get(37, {}).get("role") != 13 or c[37].get("form") != 13 or not c[37].get("hp")):
            return
        p, b = (s.get("players") or {}).get(2), m.get(37, {})
        if not p or not positioned(b) or p.get("open_panel") not in (None, "items"):
            return
        if self.wall_book is None:
            foe = m.get(28, {})
            if (c[37]["hp"] > 8 or c[28]["hp"] > 210 or not positioned(foe) or foe["mode"] != 1
                    or abs(b["world_x"] - foe["world_x"]) > 84 or b["mode"] != 2 or b["vertical_offset"]
                    or not p.get("panel_closed") or p.get("lives_with_current") != 1
                    or p.get("gauge_full") != 0 or s.get("pause_combat") or keys[1] & D
                    or (bag(p) or {}).get("0x0225") != 1):
                return
            self.wall_book = _Seal(f, "0x0225", 1, once=True)
        if self.wall_book.done:
            return
        key = self.wall_book.poll(f, s, 2, p, b)
        return "孟优下象，血赵云用孙子兵法掩护，普通孔明继续迎敌", (keys[0], key)

    def follow(self, f, s, c, m, keys):
        """After dismount, keep the spear's independent inputs during the follow-up."""
        if self.spear_tiger:
            return self.spear_tiger.poll(f, s, c, m)
        book = self._foot_book(f, s, c, m, keys)
        if book:
            return book
        order = self._dismounted(f, s, c, m, keys)
        if self.sword_front and self.confirmed and self.extra is not None and 0 < f - self.extra <= 2600:
            if not hasattr(self, "sword_foot"):
                self.sword_foot = _SwordFoot()
            guard = self.sword_foot.poll(f, s, c, m, order[1] if order else keys)
            if guard:
                return guard
        return order

    def _dismounted(self, f, s, c, m, keys):
        if (self.done or not self.confirmed or self.extra is None or not 0 < f - self.extra <= 2600
                or s.get("chapter") != 6 or s.get("phase_byte") != 0
                or s.get("pause_combat") or s.get("transition") or c.get(28, {}).get("role") != 45):
            return
        if self.tiger and _present(s, c, m, role=45, ally=26):
            answer = self.tiger.follow(f, s, c, m, keys)
            if answer:
                return answer
        if self.ally == 26 and c.get(36, {}).get("role") == 5:
            cover = self._lower_lane(f, s, c, m, keys)
            if cover:
                return cover
        if c[28].get("hp") == 0:
            # Escaping infantry still draw attack lanes. Advancing both heroes
            # here pushes the writ and the armor off the left edge.
            if (s.get("section_signal") == 2 and not s.get("boss") and not s.get("second_boss")
                    and (s.get("hit_lanes") or s.get("edge_attacks")) and (s.get("timer_hint") or 0) > 5
                    and all(k & RIGHT and not k & ~(UP | DOWN | RIGHT) for k in keys)
                    and all(c.get(k, {}).get("role") == r and m.get(k, {}).get("mode") == 2
                            for k, r in ((36, 5), (37, 13)))
                    and any(d.get("kind") == "seal_refill" and type(d.get("center_x")) is int
                            and 0 <= d["center_x"] < 92 for d in s.get("drops", ()))):
                return "留住左侧军令状，先错开杂兵撤退路线", tuple(k & ~RIGHT for k in keys)
            return
        if not _present(s, c, m, 45, self.ally) or c[36]["role"] != self.ally or keys[0]:
            return
        if self.foot is None:
            self.foot = f
            self.move.clear()
            self.hold.clear()
        p = (s.get("players") or {}).get(1, {})
        if p.get("open_panel"):
            return
        key = self._respond(f, s, c, m, 1, p)
        if self.ally == 29 and 0 < c[28]["hp"] <= 75 and 0 <= f - self.foot < 1040:
            answer = self._spears(f, c, m, (key, keys[1]))
            if answer:
                return answer
        if key:
            if self.ally == 26:
                return "孟优已下象，曹仁贴近后用蜻蜓点水", (key, keys[1])
            return "孟优已下象，夏侯惇接近后用翻天斩", (key, keys[1])

    def _lower_lane(self, f, s, c, m, keys):
        """On the bottom line cover the spear, then keep the armor on screen."""
        players, fan = s.get("players") or {}, m.get(36, {})
        if (s.get("section_signal") != 2 or s.get("prompt") or s.get("second_boss")
                or set(players) != {1, 2} or not positioned(fan)
                or players[1].get("weapon_id_hint") != "0x024D"
                or players[1].get("open_panel") or keys[0] & D
                or not c[36].get("hp") or not c.get(37, {}).get("hp")):
            return
        x, y = fan["world_x"], fan["world_y"]
        if c[28]["hp"] == 0:
            # A queued A can complete a right-facing rush and scroll the
            # left drop beyond the walkable limit before either seat gets it.
            cam = (s.get("camera") or {}).get("x")
            if (keys[0] & A and not keys[0] & ~(A | LEFT | UP | DOWN)
                    and fan["mode"] == 2 and not fan["vertical_offset"]
                    and c[37]["hp"] > c[36]["hp"] and type(cam) is int
                    and worn(players[1]) == "0x026D" and worn(players[2]) == "0x026B"
                    and (s.get("timer_hint") or 0) > 5 and any(
                        d.get("item_id") == "0x026F" and type(d.get("center_x")) is int
                        and 0 < d["center_x"] < 88 and x-cam-d["center_x"] > 75
                        for d in s.get("drops", ()))):
                return "先靠近左边的蛮王藤甲，避免误出招", (LEFT, keys[1])
            return
        if self.cut is None:
            if (not 0 < c[28]["hp"] <= 70 or y < 232 or fan["mode"] != 2 or fan["vertical_offset"]
                    or not any(c.get(k, {}).get("role") == 59 and c[k].get("hp")
                               and positioned(m.get(k, {})) and m[k]["mode"] == 3
                               and m[k]["vertical_offset"] < -12 and 0 < x-m[k]["world_x"] < 185
                               and abs(y-m[k]["world_y"]) < 18 for k in range(29, 36))):
                return
            self.cut = f
        elif self.cut_last != f-1 or fan["mode"] in (8, 9, 10, 11, 12):
            return
        key = motion_key("236A", LEFT, f-self.cut)
        if key is not None:
            self.cut_last = f
            return "下路追兵跳起，普通孔明回身迎风掸尘", (key, keys[1])

    def _spears(self, f, c, m, keys):
        """One forward slash against a thrust, then a sidestep only if the spear is flanked."""
        hero, ally, boss = m[36], m[37], m[28]
        threats = [m[k] for k in range(29, 36) if c.get(k, {}).get("role") == 48 and c[k].get("hp")
                   and positioned(m.get(k, {})) and not m[k]["vertical_offset"]]
        if (self.slash is None and hero["mode"] == 2 and not hero["vertical_offset"] and boss["mode"] == 3
                and boss["world_x"] - hero["world_x"] > 120 and 25 <= boss["world_y"] - hero["world_y"] <= 58
                and any(t["mode"] == 3 and 0 < t["world_x"] - hero["world_x"] < 335
                        and abs(t["world_y"] - hero["world_y"]) < 26 for t in threats)):
            self.slash = f
        if self.slash is None:
            return
        if 0 <= f - self.slash < 8 and hero["mode"] not in (8, 9, 10, 11, 12):
            return "前方长枪兵出招，夏侯惇提前翻天斩", (motion_key("28B", RIGHT, f - self.slash), keys[1])
        if (self.flank is None and not keys[1] and ally["mode"] == 2 and not ally["vertical_offset"]
                and ally["world_y"] > 210 and boss["world_x"] - ally["world_x"] > 186
                and any(t["mode"] in (2, 3) and 0 < ally["world_x"] - t["world_x"] < 60
                        and abs(ally["world_y"] - t["world_y"]) < 18 for t in threats)):
            self.flank = f
        if (self.flank is not None and 0 <= f - self.flank < 24 and ally["mode"] == 2
                and not keys[1] & ~(UP | DOWN | RIGHT | LEFT | A)):
            return "血赵云背后有长枪兵，朝上错位", (keys[0], UP)

    def _avoid(self, f, s, c, m, i, p):
        """Leave the elephant's lane after the first summon, including at a blocked right edge."""
        body, foe = m[35 + i], m[28]
        if (body["mode"] != 2 or body["vertical_offset"] or i in self.hold or i in self.move
                or s.get("pause_combat") or c[35+i]["role"] not in (5, 13)):
            return
        x, y = body["world_x"], body["world_y"]
        dx, dy = foe["world_x"] - x, foe["world_y"] - y
        side = LEFT if dx < 0 else RIGHT
        camera = (s.get("camera") or {}).get("x")
        if (i == 1 and type(camera) is int and x - camera >= 385 and y <= 213
                and foe["mode"] == 3 and abs(dx) < 135 and abs(dy) <= 42
                and not p.get("open_panel") and p.get("panel_closed")):
            self.hold[i] = f + 26, UP
            return UP
        # The elephant is still mounted. Never send D while the previous
        # ally is active or while its inventory receipt is missing.
        again = self.ally == 26 and self.uses == 2 and self.confirmed
        ceiling = (375 if again else 530) if self.ally == 26 else (420 if self.ice else 290)
        if i == 1 and (self.extra is None or again) and (190 if again else 170) < c[28]["hp"] <= ceiling:
            count = self.count - self.uses
            if count > 0 and (bag(p) or {}).get(self.seal) == count and item_ready(s, 1, self.seal, count):
                self.uses += 1
                self.confirmed = False
                self.extra = self.start = f
                return D
        if (i == 2 and self.extra is not None and foe["mode"] == 3 and abs(dx) < 250 and abs(dy) < 25):
            key = UP if y >= 205 else DOWN
            self.hold[i] = f + 28, key
            return key
        if f < self.release.get(i, 0) or p.get("open_panel") or not p.get("panel_closed"):
            return
        if (y > 213 and foe["world_y"] >= 215 and abs(dx) < 275 and f >= self.evade.get(i, 0)
                and (foe["mode"] == 3 or abs(dy) < 22 and c[28]["hp"] <= 405)):
            self.evade[i] = f + 72
            self.hold[i] = f + 34, UP | side
            return UP | side
        if i == 2 and y > 225 and c[37]["hp"] <= 16 and _rear(c, m, x, y, dx):
            self.hold[i] = f + 23, UP | side
            return UP | side

    def _cast(self, i, f, role, cmd, side):
        self.move[i] = f, role, cmd, side
        return motion_key(cmd, side, 0)

    def _pin_rider(self, f, s, c, m, i, p):
        """Save the spear's two bars for contact. Back out when the mount breaks hit stun."""
        me, foe = m[35+i], m[28]
        if i == 2 and self.charge_book is not None:
            if not self.charge_book.done:
                return self.charge_book.poll(f, s, i, p, me)
            return
        if (c[36]["role"] != 26 or self.extra is not None or c[28]["role"] != 42
                or me["mode"] != 2 or me["vertical_offset"] or s.get("pause_combat")
                or p.get("open_panel") or not p.get("panel_closed") or i in self.move or i in self.hold):
            return
        dx, dy = foe["world_x"] - me["world_x"], foe["world_y"] - me["world_y"]
        if i == 2:
            # The rider must already have reached the two fighters. If he
            # starts his charge, leave the wheel closed and use the regular dodge.
            if (foe["mode"] == 1 and -80 <= dx <= 0 and abs(dy) <= 26
                    and abs(m[36]["world_x"] - foe["world_x"]) <= 85
                    and (p.get("gauge_full") or 0) >= 2):
                count = (bag(p) or {}).get("0x0225")
                if count:
                    self.charge_book = _Seal(f, "0x0225", count, once=True)
                    return self.charge_book.poll(f, s, i, p, me)
            return
        if f < self.release.get(i, 0) or abs(dy) > 29:
            return
        if c[28]["hp"] <= 265 and foe["mode"] == 3 and abs(dx) <= 142:
            key = UP if me["world_y"] >= 196 else DOWN
            self.hold[i] = f + 27, key
            return key
        if abs(dx) <= 85:
            self.release[i] = f + 6
            return (RIGHT if dx > 0 else LEFT) | A

    def _respond(self, f, s, c, m, i, p):
        if self.spear_front:
            key = self._pin_rider(f, s, c, m, i, p)
            if key is not None:
                return key
        if self.tiger and self.confirmed and i == 2 and i not in self.move:
            key = self.tiger.press(f, s, c, m, p)
            if key is not None:
                return key
        # A previous militia use may select a different item. Do not open
        # a wheel under charge or assume the next item is Wu Zi Bing Fa.
        # With both fighters at the wall and no spear gauge, extend
        # Cao Ren's hits before the elephant can start another charge.
        pinned = (self.sword_front and i == 2 and p.get("gauge_full") == 0 and c[36]["role"] == 26
                  and m[28]["mode"] == 8 and 0 <= m[28]["world_x"] - m[37]["world_x"] <= 85
                  and abs(m[28]["world_y"] - m[37]["world_y"]) <= 25)
        if ((self.ice or self.wall_wheels is not None) and self.confirmed and self.book_at is None and i == 2
                and c[28]["role"] == 42 and 0 < c[28]["hp"] <= (400 if pinned else 260)
                and m[37]["mode"] == 2 and not m[37]["vertical_offset"]
                and i not in self.move and i not in self.hold
                and item_ready(s, 2, "0x0226", 1)):
            self.book_at = f
            return D
        if self.returned and c[28]["role"] == 42:
            key = self._avoid(f, s, c, m, i, p)
            if key is not None:
                return key
        body, foe = m[35 + i], m[28]
        unit, boss = c[35 + i], c[28]
        role, mode = unit["role"], body["mode"]
        x, y = body["world_x"], body["world_y"]
        dx, dy = foe["world_x"] - x, foe["world_y"] - y
        a, b = abs(dx), abs(dy)
        side, lane = (LEFT if dx < 0 else RIGHT), (UP if dy < 0 else DOWN)
        if i in self.hold:
            end, key = self.hold[i]
            if f < end and mode not in (8, 9, 10, 11, 12):
                return key
            del self.hold[i]
        late = boss["hp"] <= 380
        # Once the elephant has crossed the field, close the gap only after
        # leaving its attack line. A long-range slash can land inside the charge.
        if (role == self.ally and late and mode == 2 and not body["vertical_offset"] and i not in self.move
                and f >= self.release.get(i, 0) and not s.get("pause_combat")):
            if foe["mode"] == 3 and a < 244 and b <= 28 and f >= self.turn:
                key = side | (UP if y >= 208 else DOWN)
                self.turn = f + 59
                self.hold[i] = f + 40, key
                return key
            if a <= 95 and b <= 29:
                return self._cast(i, f, role, "28A" if role == 26 else "28B", side)
            return (side if a > 95 else 0) | (lane if b > 10 else 0)
        if i in self.move:
            start, owner, cmd, direction = self.move[i]
            key = motion_key(cmd, direction, f - start)
            if owner == role and mode not in (8, 9, 10, 11, 12) and key is not None:
                return key
            del self.move[i]
            self.release[i] = f + 2
        if (mode != 2 or body["vertical_offset"] or f < self.release.get(i, 0)
                or s.get("pause_combat") or p.get("open_panel") or not p.get("panel_closed")
                or role == 5 and not self.called):
            return 0
        charged = (p.get("gauge_full") or 0) > 0 and f >= self.spent.get(i, 0)
        if (foe["mode"] != 1 and charged and (role == 13 and a <= 157 and b <= 28
                                               or role == 5 and a < 180 and b <= 32)):
            self.spent[i] = f + 120
            return self._cast(i, f, role, "28B", side)
        if role == 13 and unit["hp"] > 8 and f >= self.escape and _rear(c, m, x, y, dx):
            self.escape = f + 65
            self.hold[i] = f + 3, A | B
            return A | B
        if (self.sword_front and role == 26 and self.confirmed and boss["role"] == 42
                and a <= 85 and b <= 29):
            self.release[i] = f + 6
            return side | A
        if role == 26 and a <= 185 and b <= 29:
            return self._cast(i, f, role, "28A" if self.confirmed else "236B", side)
        if role == 29 and a <= 159 and b <= 29:
            return self._cast(i, f, role, "28B", side)
        if role == 13 and a < 125 and b <= 26:
            return self._cast(i, f, role, "28A", side)
        if role == 5 and a < 160 and b <= 25:
            return self._cast(i, f, role, "236A", side)
        return (side if a > 66 else 0) | (lane if b > 9 else 0)
