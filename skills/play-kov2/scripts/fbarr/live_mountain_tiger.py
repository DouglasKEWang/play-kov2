"""At the mountain wall, protect the last two lives with a short Cao Ren reserve."""
if __package__:
    from .kov2_state import item_ready
    from .live_huarong import _Seal
    from .live_items import CAO_REN_SEAL, XIAHOU_SEAL
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .pgm import D, DOWN, LEFT, RIGHT, UP
else:
    from kov2_state import item_ready
    from live_huarong import _Seal
    from live_items import CAO_REN_SEAL, XIAHOU_SEAL
    from live_moves import motion_key
    from live_throw import bag, positioned
    from pgm import D, DOWN, LEFT, RIGHT, UP

TIGER, BOOK = "0x0213", "0x0225"


class SpearTiger:
    """Pin the mount with the recruited general while the spear guards the flank."""

    ally = 26
    recall = None
    recalled = False

    close_mount = False
    halberd_pass = False

    def __init__(self, f, seals, ally=26, *, close_mount=False):
        self.ally = ally
        self.close_mount = close_mount
        self.start, self.seals = f, seals
        self.moves, self.ready = {}, {}
        self.paid = set()
        self.confirmed = self.done = False

    def poll(self, f, s, c, m):
        if self.done:
            return
        age = f - self.start
        if (not 0 <= age < 4600 or s.get("transition") or s.get("prompt")
                or c.get(28, {}).get("role") not in (42, 45) or not c[28].get("hp")
                or c.get(36, {}).get("role") not in (5, self.ally) or c[36].get("form") != 5
                or c.get(37, {}).get("role") != 13 or c[37].get("form") != 13
                or any(not c[k].get("hp") or not positioned(m.get(k, {})) for k in (28, 36, 37))):
            self.done = True
            return
        p = s.get("players") or {}
        if not self.confirmed:
            seal = XIAHOU_SEAL if self.ally == 29 else CAO_REN_SEAL
            for i, key, left in ((1, seal, self.seals-1), (2, TIGER, 0)):
                stock = bag(p.get(i, {}))
                if stock is not None and stock.get(key, 0) == left:
                    self.paid.add(i)
            self.confirmed = self.paid == {1, 2} and c[36]["role"] == self.ally
            if not self.confirmed and age >= 75:
                self.done = True
                return
        name = "夏侯惇" if self.ally == 29 else "曹仁"
        if age < 42 or not self.confirmed or age < 100 and c[36]["role"] == 5:
            return f"核对{name}入场和白虎神器扣件", (0, 0)
        if any(x.get("open_panel") for x in p.values()):
            self.done = True
            return
        foot = c[28]["role"] == 45
        if foot and self.ally == 29:
            # The first summon may have expired during the chase. A second
            # charge is safe here only if its seal is still highlighted.
            one, target = m[36], m[28]
            if (self.recall is None and self.seals >= 3 and c[36]["role"] == 5
                    and one["mode"] == 2 and not one["vertical_offset"] and target["mode"] == 1
                    and not s.get("pause_combat") and c[28]["hp"] <= 210
                    and abs(one["world_x"]-target["world_x"]) < 55 and abs(one["world_y"]-target["world_y"]) < 30
                    and item_ready(s, 1, XIAHOU_SEAL, self.seals-1)):
                self.recall = f
                self.moves.pop(36, None)
                return "孟优落地，普通孔明再召夏侯惇拦住追兵", (D, self._seat(f, s, c, m, 37, True))
            if self.recall is not None and not self.recalled:
                stock = bag(p.get(1, {}))
                self.recalled = (c[36]["role"] == 29 and stock is not None
                                 and stock.get(XIAHOU_SEAL, 0) == self.seals-2)
                if f-self.recall >= 70 and not self.recalled:
                    self.done = True
                    return
        if foot:
            label = "夏侯惇翻天斩迎击步战孟优" if c[36]["role"] == 29 else "孟优落地，双人贴近追击"
        else:
            label = (f"{name}近身点攻，血赵云持枪截击战象" if c[36]["role"] == self.ally
                     else "普通孔明回场，配合血赵云继续截击战象")
        return label, tuple(self._seat(f, s, c, m, k, foot) for k in (36, 37))

    def _seat(self, f, s, c, m, k, foot):
        body, foe = m[k], m[28]
        if k in self.moves:
            start, code, side = self.moves[k]
            key = motion_key(code, side, f - start)
            if key is not None and body["mode"] in (2, 3, 6):
                return key
            del self.moves[k]
            self.ready[k] = f + 2
        if (body["mode"] != 2 or body["vertical_offset"] or s.get("pause_combat")
                or f < self.ready.get(k, 0)):
            return 0
        dx, dy = foe["world_x"] - body["world_x"], foe["world_y"] - body["world_y"]
        side, lane = LEFT if dx < 0 else RIGHT, DOWN if dy > 0 else UP
        tight = self.ally == 29 and not foot and self.halberd_pass
        if tight:
            reach = 36 if k == 36 else 30
        elif self.ally == 29 and foot:
            reach = 105 if k == 36 else 115
        elif self.ally == 29 and self.close_mount:
            # The spear's uppercut misses the rider at the tip. Close in
            # while White Tiger protects the pair on the rematch route.
            reach = 46 if k == 36 else 55
        else:
            reach = (100 if foot else 64 if self.ally == 29 else 80) if k == 36 else 122
        if abs(dx) > reach or abs(dy-4) > (14 if tight else 17):
            return (side if abs(dx) > reach else 0) | (lane if abs(dy-4) > 9 else 0)
        player = (s.get("players") or {}).get(k-35, {})
        if c[k]["role"] == self.ally:
            code = "28B" if self.ally == 29 and foot else "6A"
        elif k == 36:
            code = "46B" if player.get("gauge_full") else "236A"
        elif (self.ally == 26 and not foot and foe["mode"] != 1 and player.get("gauge_full")
              and player.get("weapon_id_hint") == "0x0243"):
            code = "28B"
        else:
            code = "28A"
        self.moves[k] = f, code, side
        return motion_key(code, side, 0)


def can_cover(s, c, m, militia):
    """Keep the other approaches when a second bar, extra lives or a third seal are available."""
    a, b, z = m[36], m[37], m[28]
    players = s["players"]
    if (s.get("pause_combat") or s.get("position_suspended") or c[36]["role"] != 5
            or c[36]["hp"] > 32 or c[37]["hp"] > 48 or c[28]["hp"] != 704
            or z["mode"] != 1 or z["vertical_offset"] or not 0 <= a["world_x"]-b["world_x"] <= 42
            or not 0 <= a["world_y"]-z["world_y"] <= 23):
        return False
    for i, actor, weapon in ((1, a, "0x024D"), (2, b, "0x0243")):
        p = players[i]
        if (actor["mode"] != 2 or actor["vertical_offset"] or p.get("weapon_id_hint") != weapon
                or p.get("gauge_full") != 1 or p.get("lives_with_current") != 1
                or p.get("open_panel") or not p.get("panel_closed")
                or not 140 <= z["world_x"]-actor["world_x"] <= 260
                or abs(actor["world_y"]-z["world_y"]) > 30):
            return False
    a_stock, b_stock = bag(players[1]) or {}, bag(players[2]) or {}
    return (a_stock.get(CAO_REN_SEAL) == 2 and b_stock.get(TIGER) == 1
            and b_stock.get(militia) == 1 and b_stock.get(BOOK) == 1
            and not any(c.get(k, {}).get("hp") and c[k].get("role") in (48, 58, 59)
                        and positioned(m.get(k, {})) and m[k]["mode"] != 8
                        and abs(m[k]["world_x"]-b["world_x"]) < 400
                        for k in range(29, 36)))


class TigerCover:
    def __init__(self, f, militia):
        self.pick, self.armed = _Seal(f, TIGER, 1, once=True), False
        self.militia = militia
        self.book = self.scroll = None
        self.foot = self.last = None
        self.input_at = {}

    def select(self, f, s, body):
        """Arm only. The caller checks both stacks again before D."""
        p = s["players"][2]
        if p.get("hud_item_id") == TIGER and p.get("panel_closed"):
            self.armed = True
            return
        key = self.pick.poll(f, s, 2, p, body)
        return "战象尚远，血赵云先选白虎神器", (0, 0 if key == D else key)

    def press(self, f, s, c, m, p):
        """At the right edge, exploit Cao Ren's cover before the foot fight begins."""
        b, boss = m[37], m[28]
        if self.book is None:
            if (not 230 <= c[28]["hp"] <= 315 or c[36]["role"] != 26
                    or b["mode"] != 2 or b["vertical_offset"] or s.get("pause_combat")
                    or not 0 < boss["world_x"]-b["world_x"] < 49
                    or abs(m[36]["world_x"]-b["world_x"]) > 48
                    or not p.get("panel_closed") or (bag(p) or {}).get(BOOK) != 1):
                return
            self.book = _Seal(f, BOOK, 1, once=True)
        if not self.book.done:
            return self.book.poll(f, s, 2, p, b)

    def follow(self, f, s, c, m, keys):
        """Cover the left during the rider's transition. Stop as soon as his HP reaches zero."""
        fan, spear, foe = m[36], m[37], m[28]
        hp = c[28]["hp"]
        if self.foot is None:
            if (self.book is None or self.book.sent is None or not self.book.done
                    or c[36]["role"] != 26 or hp > 200 or foe["mode"] != 1
                    or not 0 < foe["world_x"] - fan["world_x"] <= 50
                    or abs(fan["world_x"]-spear["world_x"]) > 55):
                return
            self.foot = f
        elif self.last != f-1 or f-self.foot > 1360:
            return
        self.last = f
        players = s.get("players") or {}
        rear = foe["mode"] == 1 and f-self.foot < 140
        pads = []
        for i, feet in ((1, fan), (2, spear)):
            if i == 1 and hp <= 25 and foe["mode"] != 8 and feet["world_y"] > foe["world_y"]+4:
                self.input_at.pop(i, None)
                pads.append(UP)
                continue
            if i == 2 and hp <= 96:
                p = players.get(2) or {}
                if (self.scroll is None and feet["mode"] == 2 and not feet["vertical_offset"]
                        and foe["mode"] == 8 and foe["world_x"]-feet["world_x"] > 180
                        and not s.get("pause_combat") and p.get("panel_closed")
                        and (bag(p) or {}).get(self.militia) == 1):
                    self.scroll = _Seal(f, self.militia, 1, once=True)
                if self.scroll is not None and not self.scroll.done:
                    pads.append(self.scroll.poll(f, s, 2, p, feet))
                    continue
            # Never carry a summoned general's B sequence into the fan's return.
            cmd = ("236B" if c[36]["role"] == 26 else "236A") if i == 1 else "28A"
            if i not in self.input_at and feet["mode"] == 2 and not feet["vertical_offset"]:
                self.input_at[i] = f, cmd
            if i not in self.input_at:
                pads.append(0)
                continue
            start, move = self.input_at[i]
            if move != cmd or f-start >= 8:
                del self.input_at[i]
                pads.append(0)
                continue
            side = LEFT if rear or foe["world_x"] < feet["world_x"] else RIGHT
            pads.append(motion_key(cmd, side, f-start) or 0)
        if self.scroll and not self.scroll.done:
            label = "孟优被击飞，血赵云用民兵策压住后排"
        elif c[36]["role"] == 26:
            label = "曹仁天马行空拦下追兵" if rear else "曹仁天马行空配合血赵云大鹏展翅"
        else:
            label = "普通孔明找脚线迎风掸尘，血赵云大鹏展翅挡追兵"
        return label, tuple(pads)
