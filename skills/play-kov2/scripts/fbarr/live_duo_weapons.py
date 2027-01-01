"""Wu ship route for an identified Kongming and Blood Zhao Yun pair."""
if __package__:
    from . import reactions
    from .live_moves import motion_key
    from .live_weapon_policy import discardable, is_weapon
    from .live_huarong import _Seal
    from .live_throw import bag, positioned
    from .live_duo_turtle import Turtle
    from .live_sword_stern import SwordStern
    from .live_sword_gate import SwordGate
    from .live_wu_cabin import CabinPair, RiderSmoke
    from .live_gate_wing import GateWing
    from .live_palace_approach import PalaceApproach
    from .live_fan_palace import FanPalace
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .solo_chifeng import FAN, SWORD, Deck, Lamps, Treasure, _ring, _live
    from .solo_chifeng import _boxes as _wood_lids, _order
    from .solo_nanjun import walk
else:
    import reactions
    from live_moves import motion_key
    from live_weapon_policy import discardable, is_weapon
    from live_huarong import _Seal
    from live_throw import bag, positioned
    from live_duo_turtle import Turtle
    from live_sword_stern import SwordStern
    from live_sword_gate import SwordGate
    from live_wu_cabin import CabinPair, RiderSmoke
    from live_gate_wing import GateWing
    from live_palace_approach import PalaceApproach
    from live_fan_palace import FanPalace
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from solo_chifeng import FAN, SWORD, Deck, Lamps, Treasure, _ring, _live
    from solo_chifeng import _boxes as _wood_lids, _order
    from solo_nanjun import walk


def _pair(s, c, m):
    if any(c.get(k, {}).get("hp") for k in (38, 39)):
        return False
    for i, role, hero in ((1, 5, 5), (2, 13, 11)):
        a = c.get(i+35, {})
        p = (s.get("players") or {}).get(i, {})
        if (not a.get("hp") or a.get("role") != role or a.get("form") != role
                or not positioned(m.get(i+35, {})) or p.get("character_id") != hero
                or p.get("form_hint") or not p.get("lives_with_current")):
            return False
    return True


def _follow(s, c, m):
    """Changing phase hides the first portrait before the second crosses."""
    if (s.get("chapter") != 4 or s.get("phase_byte") != 18 or s.get("chapter_signal") != 4
            or s.get("section_signal") not in (2, 3, 4)
            or not 920 <= ((s.get("camera") or {}).get("x") or 0) <= 1090
            or any(c.get(i, {}).get("hp") for i in (38, 39))):
        return
    keys = []
    for i, role, hero in ((1, 5, 5), (2, 13, 11)):
        a, b = c.get(i+35, {}), m.get(i+35, {})
        if (not a.get("hp") or a.get("role") != role or a.get("form") != role or not positioned(b)
                or not 980 <= b["world_x"] <= 1540 or not 126 <= b["world_y"] <= 256):
            return
        if b["mode"] == 1 and 1290 <= b["world_x"] <= 1400 and b["world_y"] == 176:
            keys.append(0)
            continue
        p = (s.get("players") or {}).get(i, {})
        if p.get("character_id") != hero or p.get("open_panel") or p.get("form_hint"):
            return
        keys.append(UP | (RIGHT if b["world_x"] < 1320 else LEFT if b["world_x"] > 1365 else 0))
    if keys.count(0) == 1:
        return tuple(keys), "左舱一人已落下，另一人走到上沿跟进五箱房"


def _walk(b, x, y, dx=6, dy=5):
    if b["mode"] == 2 and not b["vertical_offset"]:
        return walk(b["world_x"], b["world_y"], x, y, dx, dy)
    return 0


def _gangway(s):
    camera = s.get("camera") or {}
    cx, cy = camera.get("x"), camera.get("y")
    return type(cx) is int and type(cy) is int and any(
        (x+cx, y+cy, w, h, pal, flip, shape) == (1011, 215, 80, 28, 7, 0, 0x5682B5)
        for x, y, w, h, pal, flip, shape in s.get("sprites", ()))


class WeaponRoutes:
    """Interact only in Wu weapon rooms. The normal controller still fights on deck."""

    held_halberd = False

    def __init__(self):
        self.deck = Deck()
        self.lamps = Lamps()
        self.treasure = Treasure()
        self.turtle = Turtle()
        self.room = self.mail = self.start = self.blast = self.returned = None
        self.made_space = False

    def poll(self, f, s, c, m, *, busy=False):
        raw, phase = s.get("chapter_signal"), s.get("phase_byte")
        if busy or s.get("prompt") or s.get("transition") or s.get("position_suspended") or s.get("second_boss"):
            return
        if raw == 4 and phase == 0 and _pair(s, c, m):
            if not hasattr(self, "smoke"):
                self.smoke = RiderSmoke()
            return self.smoke.poll(f, s, c, m, held_halberd=self.held_halberd)
        if raw == 4 and phase == 9:
            if not hasattr(self, "stern"):
                self.stern = SwordStern()
            if not c.get(28, {}).get("hp"):
                rewards = self.stern.rewards(f, s, c, m)
                if rewards is not None:
                    return rewards
            return self.stern.poll(f, s, c, m)
        if raw == 7 and phase == 0:
            if not hasattr(self, "gate"):
                self.gate = SwordGate()
            return self.gate.poll(f, s, c, m)
        if raw == 7 and phase == 3:
            if not hasattr(self, "approach"):
                self.approach = PalaceApproach()
            group = self.approach.poll(f, s, c, m)
            if group is not None:
                return group
            if not hasattr(self, "palace"):
                self.palace = FanPalace()
            return self.palace.poll(f, s, c, m)
        if s.get("boss"):
            return
        if phase == 5 and raw == 4 and self.treasure.enter is not None:
            cam = (s.get("camera") or {}).get("x")
            if type(cam) is int and 0 <= cam <= 65 and any(
                    m.get(k, {}).get("mode") == 1 and m[k].get("world_y") == 160 for k in (36, 37)):
                keys = []
                for k, role, hero in ((36, 5, 5), (37, 13, 11)):
                    actor, body = c.get(k, {}), m.get(k, {})
                    p = s.get("players", {}).get(k-35, {})
                    if (not actor.get("hp") or actor.get("role") != role or actor.get("form") != role
                            or not positioned(body) or p.get("open_panel")):
                        return
                    if body["mode"] == 1 and body["world_y"] == 160:
                        keys.append(0)
                    elif p.get("character_id") == hero:
                        keys.append(UP | LEFT)
                    else:
                        return
                return tuple(keys), "五箱房已有人上行，同伴跟到左上出口"
        if phase == 18:
            following = _follow(s, c, m)
            if following:
                return following
        if not _pair(s, c, m):
            if raw == 7 and s.get("chapter") == 5 and phase == 8:
                return self.turtle.follow_out(f, s, c, m)
            return
        p, z = s["players"][1], s["players"][2]
        if (z.get("open_panel") and not (phase == 2 and raw == 7 and z.get("open_panel") == "items"
                                         and getattr(self.turtle, "lotus", None) is not None)
                or p.get("open_panel") not in (None, "items")):
            return
        if raw == 7 and s.get("chapter") == 5 and phase in (1, 2, 8):
            if phase == 1:
                if not hasattr(self, "wing"):
                    self.wing = GateWing()
                cover = self.wing.poll(f, s, c, m)
                if cover is not None:
                    return cover
            return self.turtle.poll(f, s, c, m)
        if (raw != 4 or s.get("chapter") != 4 or phase not in (2, 3, 5, 18)
                or p.get("weapon_id_hint") not in (FAN, "0x0248", SWORD)):
            return
        if self.room != phase:
            self.start, self.room = f, phase
        if phase == 2:
            # The section can advance while the last guards are still alive.
            # Either section can show the first gangway arrow. Latch only
            # the visible exit on a clear deck, then allow the arrow to blink.
            if p.get("open_panel") or s.get("section_signal") not in (1, 2):
                return
            if self.deck.deck is None:
                if not _gangway(s) or s.get("enemies") or s.get("edge_attacks"):
                    return
                self.deck.deck = f
            if 0 <= f-self.deck.deck < 520:
                if self.held_halberd:
                    keys = tuple(LEFT | (DOWN if m[k]["world_x"] < 890 else 0) for k in (36, 37))
                    return keys, "两人各自通过甲板缺口后下行"
                # Crossing the entire deck at the bottom edge can miss
                # both exits. Bring a leader across before moving down.
                if min(m[k]["world_x"] for k in (36, 37)) > 890:
                    keys = tuple(LEFT | (UP if m[k]["world_y"] > 202 else 0) for k in (36, 37))
                    return keys, "两席仍在右舷，先向左横过甲板"
                return (LEFT | DOWN, LEFT | DOWN), "甲板清空，两席向左下找舱口"
            return
        if phase in (3, 5, 18):
            # A guard from the bridge can keep a nonzero slot at his old
            # world position. Count him only if he is actually on this ship.
            visible = {e.get("slot") for e in (*s.get("enemies", ()), *s.get("edge_attacks", ()))}
            c = {k: v for k, v in c.items() if not 28 <= k <= 35
                 or v.get("role") != 56 or k-27 in visible}
        if phase == 3:
            return self._ring(f, s, c, m, p)
        if phase == 5:
            return self._lamps(f, s, c, m, p)
        return self._boxes(f, s, c, m, p)

    def _ring(self, f, s, c, m, p):
        if p.get("open_panel") or f-self.start >= 2500:
            return
        casting = getattr(self, "guarding", None)
        pack = [k for k in range(28, 36) if c.get(k, {}).get("hp") and c[k].get("role") in (63, 58)]
        if (casting is None and len(pack) >= 3 and c[37]["hp"] <= 16 and p.get("gauge_full", 0)
                and _ring(s) == "flat" and m[36]["mode"] == 2 and s.get("enemies")):
            self.guarding = casting = f
        if casting is not None and 0 <= f-casting < 18:
            return (motion_key("46B", RIGHT, f-casting) or 0, RIGHT | C), "落雷术掩护残血的血赵云"
        if pack:
            # An interrupted crouch is not an attempt on the cleared deck.
            if self.deck.raised is None:
                self.deck.empty = self.deck.ring = None
                self.deck.attempt = self.deck.quiet = 0
            return
        if self.deck.deck is None and _ring(s) == "flat":
            self.deck.deck = f
        if self.deck.deck is None:
            return
        # Turning a fan user shifts the feet by eight pixels. Walk beyond
        # the strike point before facing left, then let the feet settle.
        if (self.deck.empty is not None and self.deck.ring is None and self.deck.raised is None
                and m[36]["mode"] == 2 and _ring(s) == "flat" and not s.get("enemies")):
            x = m[36]["world_x"]
            if x < 938 or x < 946 and reactions.face_left(s, p) is False:
                self.deck.quiet = 0
                return (RIGHT, _walk(m[37], 835, 175)), "在铁环右边留出转身距离"
        # On the first straight approach from the right the fan coasts
        # another six pixels. After a miss, close the remaining step
        # instead of crouching at the same point four times.
        x, y = m[36]["world_x"], m[36]["world_y"]
        coasting = (not self.deck.attempt and x > 946 and abs(y-170) <= 2
                    and reactions.face_left(s, p) is True)
        aim = (943, 170) if coasting else (940, 170)
        step = self.deck.decide(f, s, c, m, m[36], p, False, aim=aim)
        if step is None:
            return
        key, label = step
        if self.deck.hole is not None:
            mate = _walk(m[37], 890, 172)
        else:
            mate = _walk(m[37], 835, 175)
        return (key, mate), label

    def _lamps(self, f, s, c, m, p):
        if self.treasure.enter is not None or p.get("weapon_id_hint") == SWORD:
            if self.returned is None:
                self.returned = f
            if f-self.returned < 300 and not s.get("enemies"):
                return (RIGHT | UP, RIGHT | UP), "从五箱房回到左舱，走右上斜坡"
            return
        if self.blast is None and (s.get("wu_ship") or {}).get("blast"):
            self.blast = f
        if self.blast is not None and f-self.blast < 235:
            return tuple(_walk(m[j], 1325, 162, 22, 3) for j in (36, 37)), "密门爆开，两席对准上沿进入五箱房"
        # Start the two-person clear before the archer split. On a late
        # entry we have no evidence of which wave has already left.
        if (self.blast is None and p.get("weapon_id_hint") == FAN
                and ((s.get("wu_ship") or {}).get("hit") == [] or hasattr(self, "pair_cabin"))
                and (self.held_halberd or s["players"][2].get("weapon_id_hint") == "0x0243")):
            if not hasattr(self, "pair_cabin"):
                self.pair_cabin = CabinPair()
            order = self.pair_cabin.poll(f, s, c, m)
            if order is not None:
                return order
        if p.get("open_panel") and not self.lamps.drink:
            return
        archers = [k for k in range(28, 36) if c.get(k, {}).get("role") == 60 and c[k].get("hp")]
        cover = getattr(self, "cabin_cover", None)
        if (cover is None and (s.get("wu_ship") or {}).get("hit") == [3] and sum(m.get(k, {}).get("mode") == 3 for k in archers) >= 2
                and p.get("gauge_full") and m[36]["mode"] == 2 and m[36]["world_x"] >= 800
                and not p.get("open_panel")):
            self.cabin_cover = cover = f
        if cover is not None and 0 <= f-cover < 60:
            step = f-cover
            return (motion_key("46B", RIGHT, step) or 0, UP), "孔明先放落雷术，血赵云上移避开左边弓兵"
        pack = [k for k in _live(c, m) if c[k].get("role") in (53, 59)
                and 60 <= m[36]["world_x"]-m[k]["world_x"] <= 315]
        back = getattr(self, "rear", None)
        if (back is None and len(pack) >= 2 and m[36]["world_x"] >= 1250
                and m[36]["mode"] == 2 and not m[36]["vertical_offset"]
                and (p.get("gauge_full") or 0) >= 3 and not p.get("open_panel")):
            self.rear = back = f
        if back is not None and 0 <= f-back < 55:
            return (motion_key("46B", LEFT, f-back) or 0, UP), "末灯前先截住左边斧兵"
        crowd = [m[k]["world_x"] for k in _live(c, m) if c[k].get("role") in (53, 59)]
        cam = (s.get("camera") or {}).get("x")
        if (len(crowd) >= 5 and type(cam) is int and min(crowd) < cam and max(crowd) <= cam + 70
                and m[36]["world_x"] > cam + 170 and m[36]["mode"] == 2
                and not m[36]["vertical_offset"] and p.get("gauge_full")):
            return (0, UP if m[37]["world_y"] > 164 else 0), "等末批斧兵进画面再放落雷术"
        panel = s.get("wu_ship") or {}
        x, y = m[36]["world_x"], m[36]["world_y"]
        if (s.get("section_signal") == 3 and panel.get("hit") == [3, 5]
                and self.lamps.number == 6 and 6 <= self.lamps.tried < 12
                and self.blast is None and type(cam) is int and 1250 <= x <= 1320
                and any(v.get("number") == 6 for v in panel.get("visible", ()))):
            near = [k for k in _live(c, m) if abs(m[k]["world_x"]-x) <= 216
                    and abs(m[k]["world_y"]-y) < 75]
            if len(near) == 1 and c[near[0]].get("role") == 59:
                k = near[0]
                axe = m[k]
                ax = axe["world_x"]
                last, slot, old_x = getattr(self, "last_axe", (-1, None, ax))
                self.last_axe = f, k, ax
                if ax > cam+448 and not any(e.get("slot") == k-27 for e in (
                        *s.get("enemies", ()), *s.get("edge_attacks", ()))):
                    # The fleeing soldier retains full HP beyond the right
                    # edge. Ignore only this slot for the lamp decision.
                    c = {i: a for i, a in c.items() if i != k}
                elif (x >= 1290 and last == f-1 and slot == k and 2 <= ax-old_x <= 6
                      and self.lamps.jump is None and m[36]["mode"] == axe["mode"] == 2
                      and not m[36]["vertical_offset"] and not axe["vertical_offset"]):
                    return (UP if y > 166 else 0, UP if m[37]["world_y"] > 190 else 0), "让过右撤的斧兵，守住第六灯"
        step = self.lamps.decide(f, s, c, m, m[36], p, False)
        if step is None:
            return
        if (self.lamps.storm and getattr(self, "pair_cabin", None) and self.pair_cabin.start is not None
                and f-self.pair_cabin.start < 4900):
            # The wave can still be walking in beyond the right edge. Let
            # both heroes wait out the solo cast instead of spending a bar.
            return (0, 0), "弓兵和斧兵还在屏外，先等他们入场"
        key, label = step
        mate = _walk(m[37], m[36]["world_x"]-42, 194, 28, 8)
        # At the back of the accepted jump band the fan can miss every
        # attack height. After repeated misses, reset the feet once before
        # the next stationary jump. Never interrupt a jump or item input.
        if (not key and self.lamps.number == 6 and self.lamps.tried >= 6
                and self.lamps.jump is None and self.lamps.quiet == 1
                and not self.lamps.storm and self.lamps.drink is None and p.get("position_valid")
                and not p.get("open_panel") and m[36]["mode"] == 2 and not m[36]["vertical_offset"]
                and panel.get("hit") == [3, 5] and y > 165):
            self.lamps.quiet = 0
            return (UP, mate), "第六灯连续落空，向上调整脚线再原地跳"
        return (key, mate), label

    def _space(self, f, s, p, me):
        stock = bag(p)
        if self.mail is None:
            if self.made_space or not stock or len(stock) < 8 or any(map(is_weapon, stock)):
                return
            # Prefer a replaceable basic stack. Never touch a weapon, herb,
            # seal, book or the dragon water reserved for the next fight.
            code = next((k for k in ("0x022A", "0x022C", "0x022B", "0x022D") if stock.get(k)), None)
            if not code:
                return
            self.mail = _Seal(f, code, stock[code], once=True)
        key = self.mail.poll(f, s, 1, p, me)
        if key == D:
            key = B | C
        if self.mail.done:
            self.mail = None
            self.made_space = True
        return (key, 0), "腾出赤峰剑的格位，保留薤叶芸香和神龙古水"

    def _boxes(self, f, s, c, m, p):
        # In a low-meter room Kongming may have spent his last bar on
        # the first wave. Face the handler away from the wooden lids
        # while Blood Zhao Yun stops the second pack with 长枪阵.
        t, z = self.treasure, s["players"][2]
        t.wide_approach = self.held_halberd
        cover = getattr(self, "tiger_cover", None)
        if t.lids is None and not t.leave and (cover or t.clear and t.waves == 1):
            live = [i for i in _live(c, m) if 0 <= m[i]["world_x"] <= 520]
            handler = next((m[i] for i in live if c[i].get("role") == 55), None)
            tigers = [m[i]["world_x"] for i in live if c[i].get("role") == 69]
            stock = bag(p)
            depleted = p.get("gauge_full") == 0 and stock is not None and not stock.get("0x021B")
            # A mixed-life party can lose the spear before all three tigers
            # cross Kongming's lane. Wait only for the third tiger to enter.
            fragile = (p.get("lives_with_current") == 2 and z.get("lives_with_current") == 1
                       and c[37]["hp"] <= 24 and p.get("gauge_full") in (2, 3, 4, 5)
                       and s.get("section_signal") == 3 and 82 <= m[36]["world_x"] <= 96
                       and 102 <= m[37]["world_x"] <= 116)
            first, last = (16, 20) if fragile else (12, 16)
            if (cover is None and (depleted or fragile)
                    and p.get("weapon_id_hint") == FAN and (self.held_halberd or z.get("weapon_id_hint") == "0x0243")
                    and (z.get("gauge_full") or 0) >= 2 and not p.get("open_panel") and not z.get("open_panel")
                    and m[36]["mode"] == m[37]["mode"] == 2
                    and not m[36]["vertical_offset"] and not m[37]["vertical_offset"]
                    and handler and handler["world_x"] < 60 and len(tigers) == 3
                    and first <= min(tigers) <= last and max(tigers) <= 120):
                self.tiger_cover = cover = f, z["gauge_full"]
                self.finish_tiger = fragile
            if cover is not None:
                age = f-cover[0]
                if 0 <= age < 15 and z.get("gauge_full") == cover[1]-1:
                    t.waves = 2
                if 0 <= age < 230 and (handler or tigers):
                    key = 0
                    if (handler and m[36]["world_x"] > handler["world_x"]
                            and m[36]["mode"] == 2 and not m[36]["vertical_offset"]):
                        if reactions.face_left(s, p) is not True or m[36]["world_x"]-handler["world_x"] > 60:
                            key = LEFT
                        elif age % 8 < 3:
                            key = A
                    elif (not handler and getattr(self, "finish_tiger", False) and t.waves == 2
                          and len(live) == len(tigers) == 1 and 0 < c[live[0]]["hp"] <= 8
                          and m[36]["mode"] == 2 and not m[36]["vertical_offset"] and not p.get("open_panel")
                          and 12 < m[36]["world_x"]-tigers[0] <= 68
                          and abs(m[36]["world_y"]-m[live[0]]["world_y"]) <= 12):
                        # The last tiger can get up on the left with 8 HP.
                        # Turn away from the unopened lids before pressing A.
                        key = A if reactions.face_left(s, p) is True else LEFT
                    return (key, motion_key("82B", RIGHT, age) or 0), "血赵云长枪阵拦虎，孔明回身普攻驯虎兵"
                # The second wave can leave barely enough time to equip the
                # sword. Start only if all five lids and the 3+2 order are
                # visible, after the ground has stayed clear for 22 frames.
                if (getattr(self, "finish_tiger", False) and not live and t.waves == 2
                        and t.quiet is not None and f-t.quiet >= 22
                        and m[36]["mode"] == 2 and not m[36]["vertical_offset"]
                        and p.get("position_valid") and not p.get("open_panel")):
                    t.lids = _order(_wood_lids(s))
                if not live and t.quiet is not None and f-t.quiet >= 27:
                    # The fire fan's first turning frame can eat B+C.
                    # Free a slot while facing left, before walking to the lids.
                    out = self._space(f, s, p, m[36])
                    if out is not None:
                        return out
        if self.mail or (self.treasure.lids is not None and self.treasure.picked is None
                         and not any(c[k].get("role") != 56 for k in _live(c, m))):
            out = self._space(f, s, p, m[36])
            if out is not None:
                return out
        if p.get("open_panel") and self.treasure.picked is None:
            return
        step = self.treasure.decide(f, s, c, m, m[36], p, False)
        if step is None:
            return
        key, label = step
        if key == B | C and t.drop is not None:
            # Treasure checked the selected item against the closed wheel.
            # Require the complete post-swap inventory and a free seat.
            stock, old = bag(p), getattr(t, "replaced", FAN)
            if (t.drop != f or t.used is None or m[36]["mode"] != 2 or m[36]["vertical_offset"]
                    or p.get("weapon_id_hint") != SWORD or not stock or stock.get(old) != 1
                    or SWORD in stock or z.get("open_panel")
                    or not discardable(p.get("character_id"), SWORD, old)):
                return (0, 0), "等换装确认，松开投掷键"
            self.after_drop = {code: n for code, n in stock.items() if code != old}
            name = "五火神焰扇" if old == FAN else "长剑"
            return (B | C, 0), "确认赤峰剑在手，丢出" + name
        if getattr(self, "after_drop", None) is not None:
            if (p.get("weapon_id_hint") == SWORD and bag(p) == self.after_drop
                    and f - t.drop >= 17):
                self.after_drop = None
                t.leave = True
                return (0, 0), "已腾出一格，只留赤峰剑"
            if not t.leave:
                return (0, 0), "等旧武器离包，不重复投掷"
            self.after_drop = None
        if self.treasure.leave or label == "离开五箱房":
            return (key, UP | LEFT), label
        mate = _walk(m[37], 109, 163)
        return (key, mate), label
