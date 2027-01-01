"""Wu tomb exit when the spearman has Sun Tzu but both meters and artifacts are spent."""
if __package__:
    from .live_courtyard import _rulers
    from .live_huarong import _Seal
    from .live_items import WATER, XIAHOU_SEAL
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .live_tomb_pair import _pair
    from .pgm import A, B, C, LEFT, RIGHT, UP, DOWN
else:
    from live_courtyard import _rulers
    from live_huarong import _Seal
    from live_items import WATER, XIAHOU_SEAL
    from live_moves import motion_key
    from live_throw import bag, positioned
    from live_tomb_pair import _pair
    from pgm import A, B, C, LEFT, RIGHT, UP, DOWN


SUN_TZU = "0x0225"
_NAMES = {"28B": "夏侯惇翻天斩", "28A": "血赵云大鹏展翅", "46B": "孔明落雷术", "236A": "孔明迎风掸尘",
          "82B": "血赵云长枪阵"}


class XiahouKings:
    # Defaults also cover a checkpoint taken before the wide formation was observed.
    halberd = False
    cross = breakaway = finish = None

    def __init__(self):
        self.slots = self.still = self.dodge = self.turn = None
        self.move, self.ready, self.wheel = {}, {}, {}
        self.summoned = self.second = False

    def _start(self, f, s, c, m):
        rulers = _rulers(c, m)
        if (not rulers or s.get("section_signal") != 6 or not _pair(s, c, m)
                or s.get("pause_combat") or s.get("timer_hint") not in range(1, 99)
                or any(m[k]["mode"] != 2 or m[k]["vertical_offset"] for k in (*rulers, 36, 37))
                or any(c[k]["hp"] != 704 for k in rulers)):
            return
        p, q = s["players"][1], s["players"][2]
        a, b = bag(p) or {}, bag(q) or {}
        lead = m[36]["world_x"]-m[37]["world_x"]
        near = min(m[k]["world_x"] for k in rulers)-m[36]["world_x"]
        original = a.get(XIAHOU_SEAL) == 2 and not b.get("0x025C") and lead >= 105 and near >= 210
        wide = (a.get(XIAHOU_SEAL) == 4 and a.get("0x0233") and b.get("0x025C") == 1
                and 185 <= lead <= 255 and 150 <= near <= 190
                and 10 <= m[37]["world_y"]-m[36]["world_y"] <= 36)
        if (p.get("weapon_id_hint") != "0x0262" or q.get("weapon_id_hint") != "0x0243"
                or not (original or wide) or b.get(SUN_TZU) != 1
                or any(stock.get(code) for stock in (a, b) for code in (WATER, "0x0212", "0x0213"))
                or any(x.get("gauge_full") != 0 or x.get("lives_with_current") != 1
                       or not x.get("panel_closed") or x.get("open_panel") for x in (p, q))):
            return
        # The camera pans over fully formed bosses while both item inputs are locked.
        here = tuple((m[k]["world_x"], m[k]["world_y"]) for k in rulers)
        previous = self.still
        self.still = f, rulers, here
        if not previous or previous[0] != f-1 or previous[1] != rulers or previous[2] == here:
            return
        self.slots = rulers
        self.halberd = wide
        self.wheel = {2: _Seal(f, SUN_TZU, 1, once=True)}
        if not wide:
            self.wheel[1] = _Seal(f, XIAHOU_SEAL, 2, once=True)

    def _follow_sun(self, i, s, c, m, live):
        # Cao Cao's defeat can hide both HUD positions during the change back
        # from Xiahou Dun. Zhao Yun still walks on the lower lane. Follow only
        # a grounded, mapped spear and an airborne Sun over the same foot line.
        sun, cao = self.slots
        players = s.get("players") or {}
        p = players.get(2) or {}
        if (i != 2 or live != [sun] or self.turn is None or not self.summoned or self.second
                or set(players) != {2} or s.get("timer_hint") is not None or not s.get("position_suspended")
                or not s.get("camera") or m[36]["mode"] != 1 or m[sun]["mode"] != 8
                or p.get("weapon_id_hint") != "0x0243" or not p.get("panel_closed")
                or any(player.get("open_panel") for player in players.values())
                or c.get(cao, {}).get("role") != 22 or c[cao].get("hp") != 0):
            return False
        x = m[37]["world_x"] - s["camera"]["x"]
        y = m[37]["world_y"] - s["camera"]["y"]
        return (0 <= x < 448 and 192 <= y < 224
                and abs(m[37]["world_y"]-m[sun]["world_y"]) <= 16
                and 0 <= m[sun]["world_x"]-m[37]["world_x"] <= 190)

    def _realign(self, i, s, c, m, live):
        # During the camera shake the projected Y coordinate can wrap to -1.
        # The world feet remain live. Allow only movement back to the lane,
        # including the first step up at the edge after Cao falls.
        sun, cao = self.slots
        ps = s.get("players") or {}
        cam = s.get("camera") or {}
        if (not self.halberd or c[36]["role"] != 29 or sun not in live or m[sun]["mode"] != 3
                or set(ps) != {1, 2} or s.get("timer_hint") is not None
                or any(not p.get("panel_closed") or p.get("open_panel") for p in ps.values())):
            return 0
        me = m[35+i]
        dx = m[sun]["world_x"]-me["world_x"]
        dy = m[sun]["world_y"]-me["world_y"]
        if (i == 2 and cao in live and cam.get("y") == 0xffff and not s.get("position_suspended")
                and m[cao]["mode"] == 8 and dx < -152 and dy < -18):
            return LEFT | UP
        if (i == 1 and cao not in live and s.get("position_suspended")
                and self.second and abs(dx) <= 114 and dy < -18 and me["world_y"] >= 235):
            return UP
        return 0

    def _act(self, i, f, s, c, m, live):
        me = m[35+i]
        role = c[35+i]["role"]
        p = (s.get("players") or {}).get(i) or {}
        if i == 1 and i not in self.wheel:
            # With the spear at the left edge, an immediate second wheel leaves
            # Kongming on Sun's approach. Step under him as Zhao Yun selects the book.
            sun = self.slots[0]
            if (sun in live and me["mode"] == 2 and f-self.wheel[2].start < 30
                    and me["world_y"]-m[sun]["world_y"] < 25):
                return DOWN, "赵云选孙子兵法，孔明下移让开孙权"
            self.wheel[i] = _Seal(f, XIAHOU_SEAL, 4, once=True)
        wheel = self.wheel[i]
        if not wheel.done:
            return wheel.poll(f, s, i, p, me), "核对夏侯惇令" if i == 1 else "核对孙子兵法"
        if i in self.move:
            start, code, side, who = self.move[i]
            key = motion_key(code, side, f-start)
            if key is not None and role == who and me["mode"] not in (8, 9, 10, 11, 12):
                return key, "血赵云子龙朱雀" if role == 13 and code == "28B" else _NAMES[code]
            del self.move[i]
            self.ready[i] = f+2
        if me["mode"] != 2 or me["vertical_offset"] or f < self.ready.get(i, 0):
            return 0, "等落地或收招"
        if ((s.get("pause_combat") or s.get("position_suspended"))
                and not self._follow_sun(i, s, c, m, live)):
            key = self._realign(i, s, c, m, live)
            return key, "镜头晃动，按脚线回位" if key else "等画面恢复"
        if (i == 1 and role == 5 and self.summoned and not self.second
                and wheel.sent is not None and (bag(p) or {}).get(XIAHOU_SEAL) == wheel.count-1):
            self.second = True
            self.wheel[i] = _Seal(f, XIAHOU_SEAL, wheel.count-1, once=True)
            return self.wheel[i].poll(f, s, i, p, me), "孔明本体回场，复核第二枚夏侯惇令"

        sun, cao = self.slots

        def cost(k):
            foe = m[k]
            score = abs(foe["world_x"]-me["world_x"]) + 3*abs(foe["world_y"]-me["world_y"])
            if foe["mode"] == 8 and foe["vertical_offset"] >= -15:
                score += 145
            if self.turn is not None and k == sun:
                score -= 290
            if self.cross is not None and self.breakaway is None and k == sun:
                score -= 155
            return score

        k = min(live, key=cost)
        foe = m[k]
        dx = foe["world_x"]-me["world_x"]
        dy = foe["world_y"]-me["world_y"]
        side = LEFT if dx < 0 else RIGHT
        if not self.halberd and i == 2:
            if (self.dodge is None and k == cao and foe["mode"] == 3 and abs(dx) < 205
                    and c[cao]["hp"] < 490 and dy > 20):
                self.dodge = f
            if self.dodge is not None and f-self.dodge < 36:
                return UP, "曹操下路突进，赵云先离开剑线"
            if (self.turn is None and k == sun and foe["mode"] == 3 and abs(dx) < 55 and abs(dy) < 30
                    and cao in live and c[cao]["hp"] < 300 and c[37]["hp"] > 8):
                self.turn = f
                return A | B, "孙权已从背后起招，赵云脱困再回击"
        reach = 112 if i == 1 else 170 if cao in live else 135
        if self.halberd:
            if (self.cross is None and i == 1 and len(live) == 2 and m[cao]["mode"] == 8
                    and c[sun]["hp"] < 460 and c[cao]["hp"] < 615
                    and abs(m[cao]["world_x"]-me["world_x"]) < 65):
                self.cross = f
            if self.cross is not None and i == 1 and f-self.cross < 42:
                return DOWN, "曹操脚下倒地，夏侯惇下移避开起身"
            reach = (122, 152)[i-1] if self.cross is None else (116, 158)[i-1]
            if (self.breakaway is None and len(live) == 2 and c[sun]["hp"] <= 370
                    and c[cao]["hp"] <= 430 and m[sun]["mode"] == 3 and abs(dx) < 130):
                self.breakaway = f
            if self.breakaway is not None:
                if f-self.breakaway < 46:
                    if i == 1:
                        return LEFT | C, "孙权穿到中间，夏侯惇向左格挡"
                    if f == self.breakaway and c[37]["hp"] > 8:
                        return A | B, "孙权从背后贴近，赵云脱困"
                reach = (114, 156)[i-1] if self.second else (110, 170)[i-1]
            if i == 2:
                if (self.finish is None and len(live) == 2 and c[sun]["hp"] <= 65
                        and c[cao]["hp"] <= 200 and m[cao]["mode"] == 3):
                    self.finish = f
                if self.finish is not None and f-self.finish < 36:
                    return UP, "孙权残血，赵云让开曹操回冲"
        if abs(dx) > reach or abs(dy) > 18:
            return (side if abs(dx) > reach else 0) | ((UP if dy < 0 else DOWN) if abs(dy) > 7 else 0), "双王对线"
        code = ("28B" if role == 29 else "28A" if role == 13
                else "46B" if p.get("gauge_full") else "236A")
        self.move[i] = f, code, side, role
        return motion_key(code, side, 0), _NAMES[code]

    def poll(self, f, s, c, m):
        if (s.get("chapter_signal") != 6 or s.get("phase_byte") != 8 or s.get("transition")
                or s.get("prompt") or any(c.get(k, {}).get("hp") for k in (38, 39))):
            return
        if self.slots is None:
            self._start(f, s, c, m)
            if self.slots is None:
                return
        if any(not c.get(k, {}).get("hp") or c[k].get("form") != form
               or c[k].get("role") not in who or not positioned(m.get(k, {}))
               for k, form, who in ((36, 5, (5, 29)), (37, 13, (13,)))):
            return
        live = [k for k in self.slots if c.get(k, {}).get("hp")]
        if not live or any(c[k].get("role") != role or not positioned(m.get(k, {}))
                           for k, role in zip(self.slots, (9, 22)) if k in live):
            return
        if c[36]["role"] == 29:
            self.summoned = True
        a, b = (self._act(i, f, s, c, m, live) for i in (1, 2))
        return a[1] + " / " + b[1], a[0], b[0]
