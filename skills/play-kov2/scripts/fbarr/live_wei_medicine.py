"""Take a visible dose on the Wei deck before both players disembark."""
if __package__:
    from . import live_items as items, live_pack, live_throw as throw
    from .live_inventory import WEILINGXIAN
    from .pgm import A, B, C, D, LEFT, RIGHT, UP, DOWN
else:
    import live_items as items
    import live_pack
    import live_throw as throw
    from live_inventory import WEILINGXIAN
    from pgm import A, B, C, D, LEFT, RIGHT, UP, DOWN


SWORD, FAN = "0x0248", "0x024C"


def _spare(p, bag):
    if (p.get("weapon_id_hint") == FAN and bag.get(SWORD) == 1
            and FAN not in bag and live_pack.replaceable(5, SWORD, FAN)):
        return SWORD
    # The Wu weapon detour is no longer available. Keep spent seals for a refill.
    if bag.get(items.HERB) == 1:
        return items.HERB


def _safe(s, c, m):
    if ((s.get("chapter"), s.get("phase_byte")) != (4, 12)
            or set(s.get("players", {})) != {1, 2}
            or not s.get("camera") or any(s.get(k) for k in (
                "enemies", "hit_lanes", "edge_attacks", "transition", "position_suspended",
                "boss", "second_boss", "prompt", "chests"))):
        return False
    for i, hero, role in ((1, 5, 5), (2, 11, 13)):
        p, a = s["players"][i] or {}, c.get(35+i, {})
        if (p.get("character_id") != hero or p.get("form_hint")
                or a.get("role") != role or a.get("form") != role or not a.get("hp")
                or not throw.positioned(m.get(35+i, {}))):
            return False
    # Stale soldiers from the previous ship may be alive far beyond the screen.
    for slot in range(28, 36):
        if c.get(slot, {}).get("hp"):
            x = m.get(slot, {}).get("world_x")
            if (type(x) is not int or not 0 <= x < 32768
                    or any(abs(m[j]["world_x"]-x) < 380 for j in (36, 37))):
                return False
    return True


def _dose(s):
    return next((v for v in s.get("drops", ()) if v.get("item_id") == WEILINGXIAN
                 and type(v.get("center_x")) is int and type(v.get("lane_y")) is int), None)


class WeiMedicine:
    def __init__(self):
        self.start = self.opened = self.picked = self.closed = None
        self.discard = self.tossed = self.pressed = self.drank = None
        self.done = False
        self.owner = False

    def _clear(self, f, s, p, inventory, code):
        if self.opened is None:
            if not p.get("panel_closed") or s.get("pause_combat"):
                return
            self.opened, self.discard, self.before = f, code, inventory
            return C, "普通孔明开盘，为威灵仙留一格"
        if self.closed is None and f-self.opened >= 9 and p.get("open_panel") == "items":
            row = next((v for v in p.get("panel_slots", ()) if v.get("id") == code and v.get("count") == 1), None)
            if (not row or not code or code != self.discard or self.before != inventory
                    or f-self.opened > 22):
                self.done = True
                return C, "未确认目标格，收盘保留原物"
            if row.get("selected") and (self.picked is None or f-self.picked >= 4):
                self.closed, self.slot = f, row.get("slot")
                return C, "已高亮，收盘后复核"
            if not row.get("selected") and self.picked is None:
                self.picked = f
                return items.VECTOR.get(str(row.get("direction")), 0), "按当前道具盘选格"
        if self.closed is not None and f-self.closed >= 6 and p.get("panel_closed"):
            if (inventory == self.before and code == self.discard and _dose(s)
                    and p.get("selected_slot") == self.slot and items.item_ready(s, 1, code, 1)):
                self.tossed = f
                return B | C, "普通孔明腾出一格，丢出" + live_pack.NAMES[code]
            self.done = True
        if f-self.opened > 40:
            self.done = True
        return 0, "核对普通孔明的背包"

    def _cancel(self, f, p, wheel):
        self.done = True
        if self.owner and wheel.active:
            wheel.abort(f, "魏船补给中断")
        if (p.get("character_id") == 5 and p.get("open_panel") == "items"
                and (self.owner or self.opened is not None and self.tossed is None)):
            return C, "补给中断，收起自己的道具盘"

    def poll(self, f, s, combat, motion, wheel):
        if self.done:
            return
        p = s.get("players", {}).get(1) or {}
        ids = {1: (5, 5, 1)}
        if self.drank is not None:
            # Stay on the item channel through the stock receipt. A missing
            # sprite must not turn one D into a second attempt.
            if (wheel.pending and p.get("character_id") == 5 and p.get("lives_with_current") == 1
                    and combat.get(36, {}).get("form") == 5):
                wheel.observe(f, s, combat, motion, ids, {1, 2})
            if wheel.pending and f-self.drank < 12 and _safe(s, combat, motion):
                return 0, "复核威灵仙实耗"
            self.done = True
            return
        if not _safe(s, combat, motion):
            if self.start is not None:
                return self._cancel(f, p, wheel)
            return
        feet, hp, inventory = motion[36], combat[36]["hp"], throw.bag(p)
        if (p.get("lives_with_current") != 1 or not 0 < hp <= 30
                or (p.get("hp_width") or 0) < hp+30 or inventory is None
                or s["players"][2].get("open_panel")):
            if self.start is not None:
                return self._cancel(f, p, wheel)
            return
        drop = _dose(s)
        have = inventory.get(WEILINGXIAN, 0)
        if self.start is None:
            if ((s.get("timer_hint") or 0) <= 8 or not (drop or have == 1) or have > 1
                    or wheel.active or wheel.pending or s.get("pause_combat")
                    or not p.get("panel_closed") or not throw.standing(p, feet)):
                return
            self.start = f
        if f-self.start > 200 or (s.get("timer_hint") is not None and s["timer_hint"] <= 5):
            return self._cancel(f, p, wheel)
        if self.tossed is not None and self.pressed is None:
            if (self.discard in inventory or not throw.standing(p, feet)) and f-self.tossed <= 34:
                return 0, "复核腾出的格子"
            if inventory != {k: n for k, n in self.before.items() if k != self.discard}:
                return self._cancel(f, p, wheel)
        if have == 1:
            wheel.observe(f, s, combat, motion, ids, {1, 2})
            if wheel.active and self.owner:
                move = wheel.wheel(f, s, combat, ids, lambda _: throw.standing(p, feet))
            elif throw.standing(p, feet) and not wheel.active:
                move = wheel.start(f, s, combat, ids, throw.Aim(1, WEILINGXIAN, "魏船清场，孔明补血", 300))
                self.owner = bool(wheel.active)
            else:
                move = None
            if move and move[0] == D:
                self.drank = f
            if not move and self.owner:
                return self._cancel(f, p, wheel)
            return move or (0, "确认威灵仙已入包，等普通孔明收招")
        if self.opened is not None and self.tossed is None:
            return self._clear(f, s, p, inventory, _spare(p, inventory))
        if not drop:
            if self.pressed is not None and f-self.pressed <= 28:
                return 0, "等威灵仙入包"
            return
        if (self.pressed is not None and f-self.pressed < 32) or not throw.standing(p, feet):
            return 0, "威灵仙旁等收招"
        dx = drop["center_x"] + s["camera"]["x"] - feet["world_x"]
        dy = drop["lane_y"] + s["camera"]["y"] - feet["world_y"]
        if len(inventory) == 8 and not _spare(p, inventory):
            return
        if abs(dx) > 6 or abs(dy) > 5:
            key = (RIGHT if dx > 6 else LEFT if dx < -6 else 0) | (DOWN if dy > 5 else UP if dy < -5 else 0)
            return key, "孔明靠近威灵仙，血赵云暂缓下船"
        if len(inventory) == 8:
            return self._clear(f, s, p, inventory, _spare(p, inventory))
        self.pressed = f
        return A, "普通孔明拾取威灵仙"
