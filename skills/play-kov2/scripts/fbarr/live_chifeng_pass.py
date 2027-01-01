"""Mountain pass with Chifeng, the pear-blossom spear and shared armour."""
if __package__:
    from .live_duo_armor import worn
    from .kov2_state import item_ready
    from .live_huarong import _Seal
    from .live_items import CAO_REN_SEAL
    from .live_moves import motion_key
    from .live_throw import SMOKE, bag, positioned
    from .pgm import A, D, DOWN, RIGHT, UP
else:
    from live_duo_armor import worn
    from kov2_state import item_ready
    from live_huarong import _Seal
    from live_items import CAO_REN_SEAL
    from live_moves import motion_key
    from live_throw import SMOKE, bag, positioned
    from pgm import A, D, DOWN, RIGHT, UP


def sword_armour(s, c):
    return _armour(s, c, "0x026D", "0x026B")


def spear_armour(s, c):
    return _armour(s, c, "0x026B", "0x026D")


def _armour(s, c, first, second, *, sword_lives=1):
    seats = s.get("players") or {}
    if (s.get("chapter") != 6 or s.get("chapter_signal") != 6 or s.get("phase_byte") != 0
            or s.get("prompt") or s.get("transition") or set(seats) != {1, 2}
            or any(c.get(j, {}).get("hp") for j in (38, 39))):
        return False
    for i, form, gear, armour in ((1, 5, "0x0262", first), (2, 13, "0x0243", second)):
        p, body = seats[i] or {}, c.get(35+i, {})
        if (not body.get("hp") or body.get("form") != form or body.get("role") != form
                or p.get("lives_with_current") != (sword_lives if i == 1 else 1)
                or p.get("weapon_id_hint") != gear
                or worn(p) != armour):
            return False
    return True


_MILITIA = "0x0218"
_HEAL = "0x021C"
_NAVAL = "0x0223"


class ReservePass:
    """The sword still has a reserve. Lead the wounded spear through the upper gap."""

    breach = storm = None

    def poll(self, f, s, c, m, keys, *, busy=False, gates=()):
        if (busy or any(key & D for key in keys) or not _armour(s, c, "0x026D", "0x026B", sword_lives=2)
                or s.get("section_signal") != 0 or s.get("boss") or s.get("second_boss")
                or s.get("position_suspended") or s.get("pause_combat")
                or any(p.get("open_panel") or not p.get("panel_closed") for p in s["players"].values())
                or any(not positioned(m.get(j, {})) or m[j]["mode"] not in (2, 3, 6) for j in (36, 37))):
            return
        a, b = m[36], m[37]
        p, q = s["players"][1], s["players"][2]
        ground = all(h["mode"] == 2 and not h["vertical_offset"] for h in (a, b))
        if gates and self.storm is None:
            x, y = gates[0]
            if self.breach is None:
                if (not ground or p.get("gauge_full") != 0 or q.get("gauge_full") != 0
                        or not 35 <= x-a["world_x"] <= 80 or abs(a["world_y"]-y) > 18
                        or not 150 < a["world_x"]-b["world_x"] <= 250
                        or not 0 < b["world_y"]-y <= 34):
                    return
                self.breach = f
                self.last = f-1
            age = f-self.breach
            # The upper panel vanishes for a few ticks on impact. Only
            # rejoin during recovery, never midway through the next motion.
            if (age >= 180 or self.last != f-1 and not (
                    1 < f-self.last <= 4 and age % 35 >= 9 and a["mode"] == 6)):
                return
            self.last = f
            key = RIGHT | (UP if b["world_y"] > y+4 else 0)
            if b["world_x"] > x-127 and age % 10 < 4:
                key |= A
            return "赤峰剑迎风掸尘拆上栅，血赵云上移避火再补枪", (motion_key("236A", RIGHT, age % 35) or 0, key)
        if self.storm is None:
            if (not ground or p.get("gauge_full") != 1 or q.get("gauge_full") != 0
                    or c.get(28, {}).get("role") != 47 or not c[28].get("hp")
                    or not positioned(m.get(28, {})) or m[28]["mode"] != 1
                    or not 45 <= m[28]["world_x"]-a["world_x"] <= 130
                    or abs(a["world_x"]-b["world_x"]) > 45 or abs(a["world_y"]-b["world_y"]) > 42):
                return
            line = [k-27 for k in range(29, 36) if c.get(k, {}).get("role") == 48 and c[k].get("hp")]
            if len(line) < 5:
                return
            self.storm, self.last = f, f-1
            self.targets = (1, *line)
        if self.last == f-1 and f-self.storm < 46:
            self.last = f
            return "长枪队长进入近身范围，普通孔明落雷术，血赵云走下路错开突刺", (
                motion_key("46B", RIGHT, f-self.storm) or 0, DOWN)


class SwordGate:
    """Use one smoke grenade against a closing soldier. Ready militia only after the lane clears."""

    def __init__(self):
        self.last = self.smoke = self.clear = self.charge = None
        self.selected = self.ready = self.paid = False
        self.pick = None
        self.stop = False
        self.volley = None

    def poll(self, f, s, c, m, keys, *, busy=False):
        if not sword_armour(s, c) or s.get("section_signal") != 0:
            return
        if (busy or any(k & D for k in keys) or s.get("boss") or s.get("second_boss")
                or s.get("position_suspended") or any(not positioned(m.get(n, {})) for n in (36, 37))):
            return
        if self.stop:
            if self.paid:
                return self._wave(f, s, c, m)
            return
        # A militia hit can obscure both portraits for several samples.
        # Only finish the sidestep if the debit was already verified.
        if self.last is not None and self.last != f - 1 and not (self.paid and 1 < f - self.last <= 5):
            self.stop = True
            return
        a, b = m[36], m[37]
        first, second = s["players"][1], s["players"][2]
        if (first.get("open_panel") or second.get("open_panel") not in (None, "items")
                or second.get("open_panel") and (self.pick is None or self.selected)):
            return
        foes = [k for k in range(28, 36) if c.get(k, {}).get("hp") and c[k].get("role") != 56]
        cam = (s.get("camera") or {}).get("x")
        stock = bag(second)
        if self.smoke is None:
            if (s.get("pause_combat") or cam != 0 or len(foes) != 1 or not stock
                    or b["mode"] != 2 or b["vertical_offset"] or b["world_x"] <= a["world_x"]
                    or not stock.get(SMOKE) or not item_ready(s, 2, SMOKE, stock[SMOKE])):
                return
            actor, enemy = c[foes[0]], m.get(foes[0], {})
            if (actor.get("role") != 58 or actor.get("form") != 58 or not positioned(enemy)
                    or enemy["mode"] != 2 or enemy["vertical_offset"]
                    or not 40 < enemy["world_x"] - b["world_x"] <= 185
                    or abs(enemy["world_y"] - b["world_y"]) > 18):
                return
            self.last = self.smoke = f
            self.before = stock[SMOKE]
            return "刀兵迎面逼近，血赵云投烟雾弹", (keys[0], D)

        self.last = f
        if f - self.smoke <= 8:
            return "核对烟雾弹消耗", (keys[0], 0)
        if not stock or stock.get(SMOKE, 0) != self.before-1:
            if f - self.smoke > 38:
                self.stop = True
            return
        if self.clear is None:
            if f - self.smoke > 280:
                self.stop = True
                return
            if (foes or not 275 < max(a["world_x"], b["world_x"]) < 445
                    or not stock.get(_MILITIA) or not second.get("panel_closed")
                    or b["mode"] != 2 or b["vertical_offset"] or s.get("pause_combat")):
                return
            self.clear = f
            self.pick = _Seal(f, _MILITIA, stock[_MILITIA], once=True)

        if f - self.clear > 300:
            self.stop = True
            return
        if self.charge is not None:
            return self._evade(f, c, foes, stock)
        if not self.ready:
            self.ready = all(t["world_x"] >= 445 and t["world_y"] <= 172 for t in (a, b))
        approach = not foes and not self.ready and f - self.clear < 125

        def advance(t):
            return ((RIGHT if t["world_x"] < 445 else 0)
                    | (UP if t["world_y"] > 172 else DOWN if t["world_y"] < 170 else 0))

        if second.get("hud_item_id") == _MILITIA and second.get("panel_closed"):
            self.selected = True
        elif self.selected or self.pick.done:
            self.stop = True
            return
        if not self.selected:
            code = self.pick.poll(f, s, 2, second, b)
            return "血赵云预选民兵策", (advance(a) if approach else keys[0], 0 if code == D else code)
        if approach:
            return "从栅栏上方接近，避开火箭", (advance(a), advance(b))
        if (len(foes) != 3 or any(c[n].get("role") != 53 or not positioned(m.get(n, {})) for n in foes)
                or not any(abs(m[n]["world_x"] - a["world_x"]) <= 40 for n in foes)
                or not item_ready(s, 2, _MILITIA, self.pick.count) or b["mode"] != 2 or b["vertical_offset"]):
            return
        self.charge = f
        return self._evade(f, c, foes, stock)

    def _evade(self, f, c, foes, stock):
        age = f - self.charge
        if stock.get(_MILITIA, 0) == self.pick.count - 1:
            self.paid = True
        if not self.paid and age > 35 or age > 80 or not foes:
            self.stop = True
            return
        if any(c[n].get("role") != 53 for n in foes):
            self.stop = True
            return
        return "民兵策掩护，退离长枪兵的脚线", (UP | RIGHT, D if not age else UP)

    def _wave(self, f, s, c, m):
        """One lightning cast against the captain's full spear formation. Zhao Yun keeps his meter."""
        a, b = m[36], m[37]
        one, two = s["players"][1], s["players"][2]
        if (s.get("pause_combat") or any(p.get("open_panel") for p in (one, two))
                or any(t["mode"] in (8, 9, 10, 11, 12) for t in (a, b))):
            return
        if self.volley is None:
            captain = c.get(28, {})
            if (one.get("gauge_full") != 1 or (two.get("gauge_full") or 0) < 2
                    or not (bag(one) or {}).get(CAO_REN_SEAL) or not (bag(two) or {}).get(_MILITIA)
                    or any(t["mode"] != 2 or t["vertical_offset"] for t in (a, b))
                    or abs(a["world_x"] - b["world_x"]) > 36
                    or not 0 <= b["world_y"] - a["world_y"] <= 32
                    or captain.get("role") != 47 or captain.get("form") != 47 or not captain.get("hp")
                    or not positioned(m.get(28, {})) or m[28]["mode"] != 1
                    or not 50 <= m[28]["world_x"] - a["world_x"] <= 170):
                return
            line = [k for k in range(29, 36) if c.get(k, {}).get("hp")
                    and c[k].get("role") == c[k].get("form") == 48 and positioned(m.get(k, {}))
                    and m[k]["mode"] == 1 and 0 < m[k]["world_x"] - a["world_x"] <= 180
                    and abs(m[k]["world_y"] - a["world_y"]) <= 32]
            if len(line) < 5:
                return
            self.volley = f
            self.volley_targets = (1,) + tuple(k - 27 for k in line)
        elif self.last != f - 1 or f - self.volley > 45:
            return
        self.last = f
        age = f - self.volley
        if age >= 12 and one.get("gauge_full") == 1 and a["mode"] == 2:
            return
        return "前方五枪合围，普通孔明落雷术，血赵云下移", (motion_key("46B", RIGHT, age) or 0, DOWN)


class SpearGate(SwordGate):
    """The emperor's armour is on the wounded spear. Recover before the swords land."""

    breach = leap = crossfire = hook = fires = volley_pair = None

    def _wounded(self, f, s, c, m, foes):
        """No herb. Sidestep the rear leap, then intercept the five spear tips."""
        a, b = m[36], m[37]
        p, q = s["players"][1], s["players"][2]
        if (s.get("section_signal") != 0 or s.get("pause_combat")
                or any(x.get("open_panel") for x in (p, q))
                or any(c[k].get("form") != c[k].get("role") or not positioned(m.get(k, {})) for k in foes)):
            return
        if self.fires is not None and self.volley_pair is None and len(foes) == 6:
            if (c[foes[0]]["role"] == 47 and all(c[k]["role"] == 48 for k in foes[1:])
                    and all(m[k]["mode"] == 1 and 0 < m[k]["world_x"]-b["world_x"] < 260 for k in foes)
                    and p.get("gauge_full") == q.get("gauge_full") == 1
                    and all(t["mode"] == 2 and not t["vertical_offset"] for t in (a, b))
                    and abs(a["world_x"]-b["world_x"]) < 40):
                self.volley_pair = f
        if self.volley_pair is not None and 0 <= f-self.volley_pair < 9:
            age = f-self.volley_pair
            return "队长和五名枪兵同时进场，落雷配长枪阵", (
                motion_key("46B", RIGHT, age) or 0, motion_key("82B", RIGHT, age) or 0)
        if self.hook is not None and len(foes) == 2 and all(
                c[k]["role"] == 50 and m[k]["mode"] == 0 for k in foes):
            if (self.fires is None and all(t["mode"] == 2 and not t["vertical_offset"] for t in (a, b))
                    and 52 <= b["world_x"]-a["world_x"] <= 108 and 14 <= b["world_y"]-a["world_y"] <= 40
                    and 195 <= b["world_y"] <= 223
                    and 205 <= min(m[k]["world_x"] for k in foes)-b["world_x"] <= 320):
                self.fires = f
            if self.fires is not None and 0 <= f-self.fires < 35:
                return "两名伏兵还未起身，孔明向上抢位，赵云让开地火", (RIGHT | UP, UP)
        if self.hook is None and len(foes) == 3:
            # One spear is coming from behind. Launch the two ahead while
            # Kongming is still behind Zhao Yun and can move off their line.
            if (all(c[k]["role"] == 53 and m[k]["mode"] == 1 for k in foes)
                    and p.get("gauge_full") == 0 and (q.get("gauge_full") or 0) >= 2
                    and all(t["mode"] == 2 and not t["vertical_offset"] for t in (a, b))
                    and 95 <= b["world_x"]-a["world_x"] <= 165 and abs(b["world_y"]-a["world_y"]) <= 20
                    and sum(120 <= m[k]["world_x"]-b["world_x"] <= 175
                            and abs(m[k]["world_y"]-b["world_y"]) <= 36 for k in foes) == 2):
                self.hook = f
        if self.hook is not None and 0 <= f-self.hook < 10 and foes and all(c[k]["role"] == 53 for k in foes):
            return "两名枪兵堵住上栅，普通孔明走上路，血赵云先出子龙朱雀", (
                RIGHT | UP, motion_key("28B", RIGHT, f-self.hook) or 0)
        if self.leap is not None:
            start, slot = self.leap
            if (0 <= f-start < 35 and foes == [slot] and c[slot]["role"] == 50
                    and all(t["mode"] == 2 and not t["vertical_offset"] for t in (a, b))):
                return "山寨后兵起跳，两席向上让开落点", (UP, UP)
        if self.crossfire is not None:
            start, slots = self.crossfire
            age = f - start
            if (0 <= age < 8 and tuple(foes) == slots and c[slots[0]]["role"] == 47
                    and all(c[k]["role"] == 48 for k in slots[1:])
                    and all(t["mode"] in (2, 3, 6) for t in (a, b))):
                return "五枪齐进，普通孔明上移让位，血赵云用长枪阵", (
                    UP, motion_key("82B", RIGHT, age) or 0)
            return
        if (c[37]["hp"] > 16 or not (bag(q) or {}).get("0x025C")
                or any(t["mode"] != 2 or t["vertical_offset"] for t in (a, b))):
            return
        if len(foes) == 1 and self.leap is None:
            slot = foes[0]
            rear = m[slot]
            if (c[slot]["role"] == 50 and rear["mode"] == 3 and not rear["vertical_offset"]
                    and all(225 <= t["world_x"] - rear["world_x"] <= 330
                            and abs(t["world_y"]-rear["world_y"]) <= 32 and t["world_y"] >= 198
                            for t in (a, b))):
                self.leap = f, slot
                return "山寨后兵起跳，两席向上让开落点", (UP, UP)
        if (len(foes) == 6 and c[foes[0]]["role"] == 47
                and (q.get("gauge_full") or 0) >= 2 and 80 <= b["world_x"]-a["world_x"] <= 210
                and 0 <= b["world_y"]-a["world_y"] <= 40 and m[foes[0]]["mode"] == 1
                and all(c[k]["role"] == 48 and m[k]["mode"] == 1
                        and 75 <= m[k]["world_x"] - b["world_x"] <= 235
                        and abs(m[k]["world_y"]-b["world_y"]) <= 45 for k in foes[1:])):
            self.crossfire = f, tuple(foes)
            return "五枪齐进，普通孔明上移让位，血赵云用长枪阵", (UP, UP)

    def __init__(self):
        super().__init__()
        self.remedy = self.naval = self.breach = None

    def poll(self, f, s, c, m, keys, *, busy=False, gates=()):
        # On the first descent the section counter may still show the palace.
        if (not spear_armour(s, c) or s.get("section_signal") not in (0, 6)
                or busy or any(k & D for k in keys) or s.get("boss") or s.get("second_boss")
                or s.get("position_suspended") or any(not positioned(m.get(k, {})) for k in (36, 37))):
            return
        p, q = s["players"][1], s["players"][2]
        a, b = m[36], m[37]
        foes = [k for k in range(28, 36) if c.get(k, {}).get("hp") and c[k].get("role") != 56]
        if self.remedy is None:
            stock = bag(q) or {}
            if not stock.get(_HEAL):
                return self._wounded(f, s, c, m, foes)
            if ((s.get("camera") or {}).get("x") != 0 or c[37]["hp"] > 30
                    or not p.get("panel_closed") or not q.get("panel_closed") or s.get("pause_combat")
                    or b["mode"] != 2 or b["vertical_offset"] or not 170 <= b["world_x"] <= 250
                    or sorted(c[k].get("role", 0) for k in foes) != [58, 58, 60]
                    or not all(m.get(k, {}).get("mode") == 1 for k in foes)):
                return
            self.remedy = _Seal(f, _HEAL, stock[_HEAL], once=True)
        if not self.remedy.done:
            if p.get("open_panel") or q.get("open_panel") not in (None, "items"):
                return
            key = self.remedy.poll(f, s, 2, q, b)
            return "刀兵尚未落地，血赵云用威灵仙自救", (keys[0], key)
        if self.remedy.sent is None or any(h.get("open_panel") for h in (p, q)):
            return
        if self.naval is None:
            if (s.get("section_signal") != 0 or s.get("pause_combat") or len(foes) != 3
                    or not all(c[k].get("role") == 53 and m.get(k, {}).get("mode") == 1 for k in foes)
                    or not item_ready(s, 1, _NAVAL, 1) or a["mode"] != 2 or a["vertical_offset"]
                    or not all(h.get("panel_closed") for h in (p, q))
                    or sum(0 < m[k]["world_x"]-a["world_x"] <= 110 for k in foes) < 2):
                return
            self.naval = f
        age = f-self.naval
        if age <= 75 and foes and all(c[k].get("role") == 53 for k in foes):
            if age > 20 and (bag(p) or {}).get(_NAVAL):
                return
            return "两侧长枪兵同时进场，普通孔明用水兵策，双人向上错线", (D if not age else RIGHT | UP, UP)
        if gates and all(c[k].get("role") == 50 for k in foes):
            # Wait for the spear to rejoin after collecting the rear drop.
            if self.breach is None:
                x, y = gates[0]
                if (len(gates) != 2 or not 20 <= x-a["world_x"] <= 75
                        or abs(a["world_y"]-y) > 25 or not 0 < x-b["world_x"] <= 147
                        or abs(b["world_y"]-y) > 28 or s.get("pause_combat")
                        or any(t["mode"] != 2 or t["vertical_offset"] for t in (a, b))):
                    return
                self.breach = f
            t = f-self.breach
            if t < 240 and not s.get("pause_combat") and (not t or self.last == f-1):
                self.last = f
                return "普通孔明迎风掸尘拆栅栏，血赵云跟进补枪", (
                    motion_key("236A", RIGHT, t % 35) or 0, RIGHT | (A if t % 10 < 4 else 0))
        return self._wave(f, s, c, m)
