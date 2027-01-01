"""A paired upper corridor, turtle feeding and the hanging iron chests."""
if __package__:
    from . import live_items as items, reactions
    from .live_huarong import _Seal
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .live_corridor import upper_sign
    from .live_hidden_guard import hidden_guards
    from .live_upper_pair import _pellets
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .solo_chifeng import SWORD as CHIFENG
    from .solo_nanjun import ICE, Nanjun, walk
else:
    import live_items as items
    import reactions
    from live_huarong import _Seal
    from live_moves import motion_key
    from live_throw import bag, positioned
    from live_corridor import upper_sign
    from live_hidden_guard import hidden_guards
    from live_upper_pair import _pellets
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from solo_chifeng import SWORD as CHIFENG
    from solo_nanjun import ICE, Nanjun, walk


def _nearby(s, c):
    """A defeated bridge guard can keep stale health until the next section."""
    visible = {e.get("slot") for e in (*s.get("enemies", ()), *s.get("edge_attacks", ()))}
    return [j for j in range(28, 36) if c.get(j, {}).get("hp")
            and (c[j].get("role") != 56 or j-27 in visible)]


def _paired_chests(s):
    """In a fast pair the section counter can still be 3 when the first reel lands."""
    if s.get("chests") or s.get("section_signal") != 3:
        return s
    camera = s.get("camera") or {}
    cx, cy = camera.get("x"), camera.get("y")
    if type(cx) is not int or type(cy) is not int or not 0 <= cx <= 98:
        return s
    boxes = {(x+cx+w//2, y+cy, w, h, tag) for x, y, w, h, pal, flip, tag in s.get("sprites", ())
             if pal == 8 and flip == 0}
    if not all((x, 148, 48, 25, 0x779F93) in boxes for x in (124, 400)):
        return s
    targets = {"first": (150, 178), "lower_left": (104, 231), "upper_right": (390, 186),
               "third": (143, 205), "center": (257, 201)}
    return dict(s, chests=[dict(style="iron", source=k) for k, (x, y) in targets.items()
                           if (x, y-20, 64, 29, 0x77A066) in boxes])


class Turtle:
    skip_ice = False  # Practice snapshots from before the sword shortcut.
    late_flight = None

    def __init__(self):
        self.room = Nanjun()
        self.sign = self.start = self.lotus = self.arrow = None
        self.tried = self.give_up = False

    def poll(self, f, s, c, m):
        phase = s.get("phase_byte")
        p, other = s["players"][1], s["players"][2]
        cabinet = self.room
        # An inventory blink must not turn the upper exit into a herb throw.
        weapon, stock = p.get("weapon_id_hint"), bag(p)
        if weapon == CHIFENG or (stock or {}).get(CHIFENG):
            self.skip_ice = True
        elif weapon and stock is not None:
            self.skip_ice = False
        if self.skip_ice and p.get("open_panel") == "items":
            if phase == 1 and s.get("section_signal") == 2:
                # A guard that missed its direction can leave C held while
                # the soldiers keep moving. Release before trying to close.
                prev = getattr(self, "street_panel", None)
                age = prev[1]+1 if prev and prev[0] == f-1 else 0
                self.street_panel = f, age
                return (0 if age % 10 < 5 else C, 0), "南郡伏兵逼近，松开再按 C 收盘"
            return (C, 0), "已有赤峰剑，收起道具盘"
        if phase == 8:
            return self._prize(f, s, c, m)
        if cabinet.returned:
            return
        # The turtle may have already eaten the herb before a snapshot.
        if (not self.skip_ice and phase == 2 and (s.get("camera") or {}).get("x") == 576
                and not p.get("open_panel") and not other.get("open_panel")
                and any((w, h, pal, flip, tag) == (48, 49, 7, 0, 0x56819A)
                        for u, v, w, h, pal, flip, tag in s.get("sprites", ()))):
            cabinet.follow = True
        if not self.skip_ice and phase == 2 and cabinet.follow:
            if getattr(self, "arrow", None) is None:
                self.arrow = f
            if f-self.arrow < 195:
                return (DOWN, DOWN), "跟着吃草后的龟向下进密室"
            return
        if not self.skip_ice and cabinet.cast is None and (weapon == ICE or (stock or {}).get(items.HERB) != 1):
            return
        if phase == 1:
            hidden = hidden_guards(self, s, c, m)
            nearby = [i for i in _nearby(s, c) if i not in hidden]
            if (weapon == CHIFENG and other.get("weapon_id_hint") == "0x0243"
                    and not s.get("pause_combat") and not p.get("open_panel")
                    and not other.get("open_panel") and s.get("section_signal") in (1, 2)):
                cover = self._street(f, s, c, m, nearby)
                if cover is not None:
                    return cover
            cover = self._eagles(f, s, c, m, p, nearby)
            if cover is not None:
                return cover
            if p.get("open_panel") or s.get("section_signal") not in (2, 3, 4):
                return
            exit_seen = upper_sign(s)
            if nearby:
                camera_x = (s.get("camera") or {}).get("x")
                if (not exit_seen and self.sign is None or type(camera_x) is not int or camera_x < 1510
                        or s.get("enemies") or s.get("edge_attacks")
                        or not all(c[j].get("role") == 70 and positioned(m.get(j, {}))
                                   and m[j]["mode"] == 2 and m[j]["world_x"] < camera_x-220 for j in nearby)):
                    return
            if exit_seen:
                self.sign = f
            if self.sign is not None and f-self.sign < 200:
                note = "持赤峰剑走上门长廊，避开右门黄盖" if self.skip_ice else "沿上箭头进长廊喂龟"
                return tuple(UP if m[k]["world_x"] >= 1900 else RIGHT for k in (36, 37)), note
            return
        if self.start is None:
            self.start = f
        if f-self.start > 2200 or self.give_up:
            return
        a, b = m[36], m[37]
        snakes = [j for j in range(28, 36) if c.get(j, {}).get("role") == 72 and c[j].get("hp")]
        x, y = a["world_x"], a["world_y"]
        xx, yy = b["world_x"], b["world_y"]
        if not 0 <= x <= 1050 or not 0 <= xx <= 1050:
            return
        if self.lotus is not None:
            return self._throw(f, s, other, b)
        repeat = self._follow_lotus(f, s, m, snakes, other, a, b)
        if repeat is not None:
            return repeat
        volley = getattr(self, "volley", None)
        if volley is not None and 0 < f-volley < 95:
            if (getattr(self, "last", None) != f-1 or p.get("open_panel") or other.get("open_panel")
                    or s.get("pause_combat") or b["mode"] not in (2, 6)):
                self.volley = None
                return
            self.last = f
            return (0, motion_key("82B", RIGHT, f-volley) or 0), "血赵云长枪阵挡住蛇群，普通孔明等路口清开"
        # In this dry corridor a wheel needs a much earlier start than
        # a readied bomb. Never open it once the snakes are in reach.
        stock = bag(other) or {}
        ready = bool(stock.get("0x022B") and items.item_ready(s, 2, "0x022B", stock["0x022B"]))
        can_act = (not self.tried and snakes and a["mode"] == b["mode"] == 2
                   and not p.get("open_panel") and not other.get("open_panel")
                   and not s.get("pause_combat") and reactions.face_left(s, other) is False)
        early = (224 <= x < 246 and abs(xx-x) <= 48 and 165 <= yy <= 202
                 and all(positioned(m.get(j, {})) and abs(m[j]["world_x"]-xx) > 140 for j in snakes))
        code = "0x022B" if ready or stock.get("0x022B") and early else "0x022D"
        begin_throw = 224 if code == "0x022B" and not ready else 256 if other.get("hud_item_id") == code else 327
        # The last book can still be selected after the palace gate. Open
        # the wheel while the front and back pairs are outside bite range.
        if (self.skip_ice and code == "0x022D" and stock.get("0x025C") == 1
                and s.get("section_signal") == 3 and len(snakes) == 4
                and other.get("hud_item_id") == "0x0225" and other.get("gauge_full") != 5
                and abs(xx-x) <= 36 and 249 <= x < 310
                and all(positioned(m.get(j, {})) and abs(m[j]["world_x"]-xx) >= 172 for j in snakes)):
            begin_throw = x
        # In the earlier wave the rear pair are still out of reach at the doorway.
        late_wave = s.get("section_signal") == 2 and not stock.get("0x022B") and len(snakes) >= 4
        # In the later corridor the snakes first appear outside the spear's
        # reach. Keep walking while the front and rear pairs converge.
        close_wave = (self.skip_ice and s.get("section_signal") == 3 and len(snakes) >= 4
                      and not stock.get("0x022B") and other.get("gauge_full") == 5
                      and other.get("weapon_id_hint") == "0x0243" and abs(xx-x) <= 42)
        volley_x = 366 if close_wave else 305 if late_wave else 290
        volley_end = 454 if close_wave else 310
        if (can_act and volley_x <= x <= volley_end and not ready and len(snakes) >= 3
                and other.get("gauge_full") == 5 and other.get("weapon_id_hint") == "0x0243"
                and abs(xx-x) <= 42 and not a["vertical_offset"] and not b["vertical_offset"]
                and all(positioned(m.get(j, {})) for j in snakes)):
            self.tried = True
            self.volley = self.last = f
            self.targets = tuple(j-27 for j in snakes)
            return (0, UP), "血赵云满气，长枪阵拦蛇，普通孔明留气"
        if (can_act and (not close_wave or x > volley_end)
                and begin_throw <= x < 480 and stock.get(code)):
            self.lotus = _Seal(f, code, stock[code], once=True)
            return self._throw(f, s, other, b)
        if (self.skip_ice and not snakes and
                (cabinet.corner is not None or (s.get("camera") or {}).get("x") == 576)):
            return (RIGHT | UP, RIGHT | UP), "已有赤峰剑，保留薤叶芸香，从长廊右上离开"
        if not self.skip_ice and cabinet.cast is not None:
            if f-cabinet.cast > 750 or s.get("timer_hint") in (1, 2):
                self.give_up = True
                return (RIGHT | UP, RIGHT | UP), "未见下箭头，两人从长廊上侧出门"
            return (0, LEFT if xx > 765 else 0), "血赵云向左让位，等龟吃草，不抢地面道具"
        if cabinet.corner is None:
            if x > 900 and xx > 950:
                cabinet.corner = f
                return (0, 0), "长廊尽头放开方向，观察蛇群"
            note = "两人靠向长廊右墙" if self.skip_ice else "两人跑到长廊右侧，保住乌龟"
            return (RIGHT | (UP if y > 195 else 0), RIGHT | (UP if yy > 195 else 0)), note
        if snakes:
            cabinet.corner = f
            hit = LEFT | (A if (f-self.start) % 9 < 4 else 0)
            note = "沿右墙回身清蛇" if self.skip_ice else "到右墙转身近打，清完蛇再投草"
            return (hit if x > 964 else RIGHT, hit if xx > 962 else RIGHT), note
        if f-cabinet.corner <= 20:
            return (0, 0), "双人等清蛇后收招"
        val = cabinet.herb.choose(f, s, p, items.HERB)
        if val is None or f-cabinet.corner > 245:
            self.give_up = True
            return (C if p.get("open_panel") else 0, 0), "薤叶芸香无法确认，收盘离开"
        if val is not True:
            return (val, 0), "孔明确认唯一一份薤叶芸香"
        if x > 846 or x < 832:
            return (walk(x, y, 841, 201, 4, 3), 0), "普通孔明靠左站，血赵云守右边稳住画面"
        if reactions.face_left(s, p) is not False:
            return (RIGHT, 0), "普通孔明面右对准喂龟落点"
        if a["mode"] == 2 and not a["vertical_offset"]:
            cabinet.cast = f
            return (B | C, 0), "普通孔明投薤叶芸香引龟"
        return (0, 0), "投草前等普通孔明站稳"

    def _street(self, f, s, c, m, foes):
        """Cover the sword during recovery on both sides of the stairs."""
        if (not foes or any(c[i].get("role") not in (59, 60, 61) or not positioned(m.get(i, {}))
                            for i in foes)):
            return
        a, b = m[36], m[37]
        x, y = a["world_x"], a["world_y"]
        if s["section_signal"] == 1:
            hold = getattr(self, "street_guard", None)
            if not hold:
                if (x > 100 or not 392 <= y <= 415 or not any(c[i]["role"] == 59 and m[i]["mode"] == 8
                        and not m[i]["vertical_offset"] and abs(m[i]["world_x"]-x) <= 16
                        and abs(m[i]["world_y"]-y) <= 16 for i in foes)):
                    return
                bow = any(c[i]["role"] == 60 and m[i]["mode"] == 3 and not m[i]["vertical_offset"]
                          and 200 <= m[i]["world_x"]-x <= 355 and abs(m[i]["world_y"]-y) <= 16
                          for i in foes)
                if bow and a["mode"] == 2 and not a["vertical_offset"]:
                    hold = f, True
                elif (b["world_x"] <= 105 and abs(b["world_y"]-y) <= 12
                      and b["mode"] == 2 and not b["vertical_offset"]
                      and reactions.face_left(s, s["players"][2]) is True):
                    hold = f, False
                else:
                    return
                self.street_guard = hold
            start, arrow = hold
            age = f-start
            if arrow and 0 <= age < 25:
                return (RIGHT | DOWN, 0), "普通孔明斜下避开右侧弓手"
            if not arrow and 0 <= age < 48:
                return (A if age % 6 < 3 else 0, LEFT | C), "血赵云挡住左侧反击，普通孔明挥剑"
            return
        # Reaching for a projectile over the fallen soldier exposes the
        # sword to the next attack from the left. Split the two lanes first.
        flank = getattr(self, "street_flank", None)
        if (flank is None and a["mode"] == b["mode"] == 2 and not a["vertical_offset"]
                and not b["vertical_offset"] and 40 <= b["world_x"]-x <= 100
                and abs(b["world_y"]-y) <= 12
                and any(c[i]["role"] == 61 and m[i]["mode"] == 8
                        and 70 <= x-m[i]["world_x"] <= 110 and abs(m[i]["world_y"]-y) <= 12
                        for i in foes)
                and any(c[i]["role"] == 61 and m[i]["mode"] == 2
                        and 220 <= x-m[i]["world_x"] <= 315 and abs(m[i]["world_y"]-y) <= 12
                        for i in foes)
                and any(c[i]["role"] == 59 and 70 < m[i]["world_x"]-b["world_x"] <= 160
                        and 19 <= m[i]["world_y"]-y <= 45 for i in foes)):
            flank = self.street_flank = f
        if flank is not None and 0 <= f-flank < 23:
            return (UP, DOWN if f-flank < 12 else RIGHT | C), "普通孔明上移避开左翼，血赵云下移格挡右侧刀盾兵"
        # Start the spear lift as the second guard steps into sword reach.
        # Holding forward until he draws his weapon leaves the sword exposed.
        start = getattr(self, "sword_cover", None)
        if (start is None and len(foes) == 2 and c[36]["hp"] <= 45 and a["mode"] in (2, 3)
                and b["mode"] == 2 and not a["vertical_offset"] and not b["vertical_offset"]
                and 55 <= x-b["world_x"] <= 140 and 0 <= b["world_y"]-y <= 27
                and any(c[i]["role"] == 59 and c[i]["hp"] >= 45 and m[i]["mode"] in (2, 3)
                        and 20 <= m[i]["world_x"]-x <= 55 and 0 <= m[i]["world_y"]-y <= 15
                        and not m[i]["vertical_offset"] for i in foes)):
            start = self.sword_cover = f
        if start is not None and 0 <= f-start < 14:
            return (A, motion_key("28A", RIGHT, f-start) or 0), "赤峰剑迎击，血赵云同步用大鹏展翅"
        # After the sword dash the guard can attack from behind the
        # swordsman while the spear is still airborne.
        block = getattr(self, "street_block", None)
        if (block is None and a["mode"] == 2 and not a["vertical_offset"] and b["mode"] == 6
                and any(c[i]["role"] == 61 for i in foes)
                and any(c[i]["role"] == 59 and m[i]["mode"] == 3 and not m[i]["vertical_offset"]
                        and 98 <= m[i]["world_x"]-x <= 158 and abs(m[i]["world_y"]-y) <= 14
                        for i in foes)):
            block = self.street_block = f
        if block is not None and 0 <= f-block < 25:
            return (RIGHT | C, 0), "普通孔明回身格挡，血赵云等落地"

    def _eagles(self, f, s, c, m, p, foes):
        """Intercept the solitary leader, or wait for a clustered thunder cast."""
        if (s.get("section_signal") not in (2, 3) or p.get("open_panel")
                or any(c[j].get("role") != 70 or not positioned(m.get(j, {})) for j in foes)):
            return
        a, b = m[36], m[37]
        q = s["players"][2]
        if (p.get("weapon_id_hint") == CHIFENG and q.get("weapon_id_hint") == "0x0243"
                and not q.get("open_panel") and not s.get("pause_combat")
                and min(a["world_x"], b["world_x"]) > 1150):
            # The first bird flies in alone from the right, before the
            # flanking waves. An uppercut here also works with no meter.
            if (getattr(self, "lead_bird", None) is None and s["section_signal"] == 2
                    and len(foes) == 1 and max(a["world_x"], b["world_x"]) < 1300
                    and min(a["world_y"], b["world_y"]) > 310
                    and m[foes[0]]["world_x"] > 1660 and m[foes[0]]["vertical_offset"] < -40):
                self.lead_bird = f
            if getattr(self, "lead_bird", None) is not None and 0 <= f-self.lead_bird < 1750:
                order = self._intercept(f, s, m, foes)
                if order is not None:
                    return order
        if not foes:
            return
        # The spear can still be recovering from an attack when the last
        # eagle enters. Leaving both attacks queued here breaks the formation.
        if (self.late_flight is None and getattr(self, "flight", None) is None
                and len(foes) == 5 and s.get("section_signal") == 3
                and p.get("weapon_id_hint") == CHIFENG and p.get("gauge_full")
                and q.get("weapon_id_hint") == "0x0243" and q.get("gauge_full") == 5
                and not q.get("open_panel") and not s.get("pause_combat")
                and a["mode"] == 2 and b["mode"] == 3 and not a["vertical_offset"]
                and not b["vertical_offset"] and 1320 <= a["world_x"] <= 1660
                and 255 <= a["world_y"] <= 340 and abs(a["world_x"]-b["world_x"]) < 100):
            self.late_flight, self.storm = f, None
        if self.late_flight is not None:
            if q.get("open_panel") or s.get("pause_combat"):
                return
            if self.storm is None:
                if f-self.late_flight > 115 or len(foes) < 4 or not p.get("gauge_full"):
                    return
                spread = [m[j]["world_x"] for j in foes]
                if max(spread)-min(spread) > 555 or a["mode"] != 2 or a["vertical_offset"]:
                    return (0, 0), "等两侧鹰群都靠近，血赵云收招"
                self.storm = f
                self.storm_targets = tuple(j-27 for j in foes)
            age = f-self.storm
            if age < 110:
                if age and getattr(self, "storm_last", None) != f-1:
                    return
                self.storm_last = f
                return (motion_key("46B", RIGHT, age) or 0, 0), "普通孔明落雷术拦俯冲，血赵云留气防蛇"
            if len(foes) <= 2 and age < 360:
                return self._last_birds(f, m, foes)
            return
        if getattr(self, "flight", None) is None:
            # Below the usual approach the first three can fall to normal
            # attacks before the full flock is ever in formation.
            if (len(foes) <= 2 and p.get("weapon_id_hint") == "0x0262"
                    and s["players"][2].get("weapon_id_hint") == "0x0243"
                    and not s["players"][2].get("open_panel") and not upper_sign(s)):
                if (getattr(self, "low_flight", None) is None and len(foes) == 2
                        and s.get("section_signal") == 2 and min(a["world_y"], b["world_y"]) > 340
                        and all(900 <= h["world_x"] <= 1560 for h in (a, b))
                        and all(m[j]["vertical_offset"] < 0 for j in foes)):
                    self.low_flight = f
                if getattr(self, "low_flight", None) is not None and 0 <= f-self.low_flight <= 340:
                    return self._last_birds(f, m, foes)
            if (len(foes) < 5 or not p.get("gauge_full") or p.get("weapon_id_hint") != "0x0262"
                    or a["mode"] != 2 or b["mode"] != 2 or not 1320 <= a["world_x"] <= 1660
                    or not 255 <= a["world_y"] <= 340):
                return
            self.flight = f
            self.lightning = self.spear = None
        if self.lightning is None:
            if len(foes) <= 2:
                # A spear can already defeat three before the rear birds finish diving.
                if (self.spear is not None and 0 < f-self.spear <= 340
                        and not s["players"][2].get("open_panel") and not upper_sign(s)):
                    return self._last_birds(f, m, foes)
                return
            if f-self.flight >= 165:
                return
            spread = [m[j]["world_x"] for j in foes]
            if any(m[j]["mode"] == 1 for j in foes) or max(spread)-min(spread) > 352:
                dive = any(m[j]["mode"] == 6 and abs(m[j]["world_x"]-b["world_x"]) <= 135
                           and abs(m[j]["world_y"]-b["world_y"]) <= 20 for j in foes)
                if self.spear is None and dive and b["mode"] == 2 and f-self.flight >= 37:
                    self.spear = f
                key = 0 if self.spear is None else motion_key("28A", LEFT, f-self.spear) or 0
                return (0, key), "血赵云用大鹏展翅拦俯冲，普通孔明等末两只鹰靠近"
            if s.get("section_signal") == 2 and self.spear is None and b["mode"] == 2:
                if (len(foes) == 5 and s["players"][2].get("weapon_id_hint") == "0x0243"
                        and any(abs(m[j]["world_x"]-b["world_x"]) <= 68
                                and abs(m[j]["world_y"]-b["world_y"]) <= 12 for j in foes)):
                    self.spear = f
            if (s.get("section_signal") == 2 and self.spear is not None
                    and (f-self.spear < 8 or max(spread)-min(spread) > 304)):
                key = motion_key("28A", LEFT, f-self.spear) or 0
                return (0, key), "血赵云先用大鹏展翅，等两端的鹰全部进入落雷范围"
            if a["mode"] != 2 or not p.get("gauge_full"):
                return
            self.lightning = f
        if f-self.lightning < 108:
            return (motion_key("46B", LEFT, f-self.lightning) or 0,
                    0 if s.get("section_signal") == 2 else UP if b["world_y"] > 255 else 0), "五鹰合拢，普通孔明用一次落雷术，血赵云让出攻击线"

    def _intercept(self, f, s, m, foes):
        # The pellet persists after the last bird falls. Track the two
        # takeoffs separately and yield to the upper exit after landing.
        keys = list(self._last_birds(f, m, foes)[0]) if foes else [RIGHT, RIGHT]
        shots = _pellets(s)
        if not hasattr(self, "jumped"):
            self.jumped = {}
        dodge = waiting = False
        for j in (36, 37):
            h = m[j]
            x, y = h["world_x"], h["world_y"]
            if (len(foes) == 2 and x > 1200 and y >= 314
                    and all(m[i]["world_x"] > x+95 and m[i]["world_y"] < 300 for i in foes)):
                # Do not climb directly into the upper pair's line of fire.
                keys[j-36] = 0
                waiting = True
            if min(m[36]["world_x"], m[37]["world_x"]) <= 1190:
                continue
            age = f - self.jumped.get(j, -100)
            if (age >= 54 and h["mode"] == 2 and not h["vertical_offset"]
                    and j not in getattr(self, "lifts", {})
                    and any(8 <= u-x <= 64 and -54 <= v-y <= 18 for u, v in shots)):
                self.jumped[j] = f
                age = 0
            if 0 <= age < 35:
                if age < 4:
                    keys[j-36] = B
                dodge = True
        a, b = m[36], m[37]
        if (len(foes) >= 3 and b["mode"] == 2 and not b["vertical_offset"]
                and b["world_y"] < 310 and a["world_y"]-b["world_y"] >= 44
                and b["world_x"]-a["world_x"] >= 170 and f-self.jumped.get(37, -100) >= 35):
            # Do not send the spear alone up the exposed side of the stairs.
            self.lifts.pop(37, None)
            return (keys[0], DOWN), "鹰群分两路，血赵云下移接应普通孔明"
        cy = (s.get("camera") or {}).get("y")
        if (len(foes) == 1 and type(cy) is int and m[foes[0]]["world_y"]-cy >= 220
                and min(a["world_y"], b["world_y"])-cy >= 206):
            # If both pairs of feet clip the bottom at once, even live
            # combat can look like a room transition. Keep one in view.
            return (UP, keys[1]), "普通孔明离开画面底边，血赵云上挑截鹰"
        if dodge:
            return tuple(keys), "南郡看准飞弹，分别起跳避开"
        if waiting:
            return tuple(keys), "低处等上路双鹰靠近"
        if foes:
            return tuple(keys), "对准鹰群脚线，普通孔明与血赵云一起上挑"

    def _last_birds(self, f, m, foes):
        if not hasattr(self, "lifts") or self.last_lift != f-1:
            self.lifts = {}
        self.last_lift = f
        keys = []
        for j in (36, 37):
            h = m[j]
            x, y = h["world_x"], h["world_y"]
            if j in self.lifts:
                at, side = self.lifts[j]
                key = motion_key("28A", side, f-at)
                if key is not None:
                    keys.append(key)
                    continue
                self.lifts.pop(j)
            near = min(foes, key=lambda k: abs(m[k]["world_x"]-x) + 3*abs(m[k]["world_y"]-y))
            dx, dy = m[near]["world_x"]-x, m[near]["world_y"]-y
            side, lane = RIGHT if dx > 0 else LEFT, DOWN if dy > 0 else UP
            if h["mode"] == 2 and not h["vertical_offset"] and abs(dx) <= 95 and abs(dy) <= 18:
                self.lifts[j] = f, side
                keys.append(DOWN)
            else:
                keys.append((lane if abs(dy) > 6 else 0) | (side if abs(dx) > 95 else 0))
        return tuple(keys), "鹰群只剩一两只，跟脚线用上挑截俯冲，保留落雷术"

    def _follow_lotus(self, f, s, m, snakes, other, a, b):
        """The first rightward throw can miss the lower snake as the line closes."""
        section = s.get("section_signal")
        if not self.tried or not self.skip_ice or section not in (2, 3):
            return
        code = "0x022D"
        count = (bag(other) or {}).get(code)
        sent = getattr(self, "repeat", None)
        if sent:
            at, before = sent
            if 0 < f-at < 12 and not s.get("pause_combat") and b["mode"] in (2, 6):
                note = "确认第二枚铁莲花已投出" if count == before-1 else "投后松手，观察蛇群"
                return (RIGHT, 0), note
            return
        if len(snakes) >= 4 and b["mode"] == 6 and other.get("hud_item_id") == code:
            self.volley_end = f
        if (not 0 < f-getattr(self, "volley_end", f) <= 44 or len(snakes) != (2 if section == 2 else 3)
                or not count or s.get("pause_combat") or s.get("prompt") or s.get("transition")
                or not items.item_ready(s, 2, code, count) or reactions.face_left(s, other) is not False
                or a["mode"] != 2 or b["mode"] != 2 or a["vertical_offset"] or b["vertical_offset"]
                or not 18 <= a["world_x"] - b["world_x"] <= 72
                or not all(positioned(m.get(i, {})) for i in snakes)):
            return
        near = [m[i] for i in snakes if 65 <= m[i]["world_x"]-b["world_x"] <= 87
                and 8 <= m[i]["world_y"]-b["world_y"] <= 32 and m[i]["mode"] == 2]
        if len(near) == 1 and all(m[i] in near or b["world_x"] - m[i]["world_x"] > 95 for i in snakes):
            self.repeat = f, count
            return (RIGHT, D), "下侧蛇头即将切入，血赵云补一枚铁莲花"

    def _throw(self, f, s, other, body):
        name = "火焰弹" if self.lotus.code == "0x022B" else "铁莲花"
        key = self.lotus.poll(f, s, 2, other, body)
        if self.lotus.done:
            self.lotus, self.tried = None, True
        return (0, key), f"血赵云面右投一枚{name}，普通孔明保留薤叶芸香"

    def follow_out(self, f, s, c, m):
        """The spear can cross first, leaving the old fan over a score drop."""
        discarded = getattr(self.room, "discarded", None)
        players = s.get("players") or {}
        p = players.get(1, {})
        if (discarded is None or not 0 <= f-discarded < 150 or set(players) != {1}
                or p.get("character_id") != 5 or p.get("weapon_id_hint") != ICE
                or getattr(self.room, "owner", None) != (5, p.get("lives_with_current"))
                or p.get("open_panel") or p.get("form_hint") or s.get("pause_combat")
                or s.get("enemies") or s.get("edge_attacks") or _nearby(s, c)
                or any(c.get(k, {}).get("hp") for k in (38, 39))):
            return
        for k, role in ((36, 5), (37, 13)):
            actor, feet = c.get(k, {}), m.get(k, {})
            if (actor.get("role") != role or actor.get("form") != role or not actor.get("hp")
                    or not positioned(feet) or feet["mode"] != 2 or feet["vertical_offset"]):
                return
        cx = (s.get("camera") or {}).get("x")
        if (type(cx) is int and 0 <= cx <= 70
                and 0 < m[36]["world_x"]-cx <= 524 < m[37]["world_x"]-cx):
            return (RIGHT, 0), "血赵云已出龟房，普通孔明带天罡劈水扇跟上，不回头捡旧武器"

    def _prize(self, f, s, c, m):
        if ((s.get("camera") or {}).get("x") == 576
                and any(m[j]["mode"] == 1 and m[j]["world_y"] >= 230 for j in (36, 37))):
            return tuple(0 if m[j]["mode"] == 1 else DOWN | (RIGHT if m[j]["world_x"] < 825 else 0)
                         for j in (36, 37)), "同伴已下到龟房，另一人向右对准入口再往下"
        p = s["players"][1]
        if self.skip_ice:
            self.room.returned = True
            return (RIGHT, RIGHT), "已有赤峰剑，直接向右离开龟房"
        if (self.room.entry is None and p.get("weapon_id_hint") == ICE
                and not p.get("open_panel") and not (bag(p) or {}).get(ICE)):
            self.room.returned = True
            return (RIGHT, RIGHT), "已持天罡劈水扇，两人离开龟房"
        step = self.room.decide(f, _paired_chests(s), c, m)
        if step is None:
            return
        key, label = step
        mate = m[37]
        x, y = mate["world_x"], mate["world_y"]
        if self.room.used is not None or "离开" in label:
            second = RIGHT
        elif "third" in self.room.found:
            second = walk(x, y, 254, 202, 6, 5)
            if not second and key == DOWN | B:
                second = DOWN | B
        else:
            second = 0
        return (key, second), label
