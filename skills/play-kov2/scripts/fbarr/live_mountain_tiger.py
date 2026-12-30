"""At the mountain wall, protect the last two lives with a short Cao Ren reserve."""
if __package__:
    from .kov2_state import item_ready
    from .live_huarong import _Seal
    from .live_items import CAO_REN_SEAL
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .pgm import D, LEFT, RIGHT, UP
else:
    from kov2_state import item_ready
    from live_huarong import _Seal
    from live_items import CAO_REN_SEAL
    from live_moves import motion_key
    from live_throw import bag, positioned
    from pgm import D, LEFT, RIGHT, UP

TIGER, BOOK = "0x0213", "0x0225"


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
