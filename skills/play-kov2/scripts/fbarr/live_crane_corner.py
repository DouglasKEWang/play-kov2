"""Oil river pair. Keep the edge combo, then support the spear from outside the dive."""
if __package__:
    from .live_huarong import _Seal
    from .live_items import WATER
    from .live_throw import bag
    from .pgm import A, B, C, D
else:
    from live_huarong import _Seal
    from live_items import WATER
    from live_throw import bag
    from pgm import A, B, C, D


NAVY = "0x0223"
LORE = "0x0228"


class CraneCorner:
    """Only a confirmed airborne hit in the right corner starts this exchange."""

    def __init__(self):
        self.slot = self.last = self.wheel = self.owner = None
        self.tried = set()
        self.drunk = self.deployed = False

    def observe(self, f, s, combat, motion, slot):
        # The portrait may blink while the spear uses a skill. Preserve the
        # formation briefly, but never resume an interrupted item selection.
        if self.last is not None and not 0 < f - self.last <= 45:
            self.__init__()
        if self.last != f - 1:
            self.wheel = self.owner = None
        self.last = f
        one, two = s["players"][1], s["players"][2]
        hp = combat[slot]["hp"]
        if (self.slot not in (None, slot) or not 1 < hp <= 450
                or s.get("section_signal") not in (5, 6)
                or one.get("weapon_id_hint") != "0x024D" or two.get("weapon_id_hint") != "0x0243"):
            self.__init__()
            return False
        if self.slot is not None:
            return True
        crane = motion[slot]
        cx = (s.get("camera") or {}).get("x")
        if (s["section_signal"] != 5 or type(cx) is not int or s.get("pause_combat")
                or crane["mode"] != 8 or crane["vertical_offset"] > -48
                or one.get("gauge_full") not in (1, 2, 3) or two.get("gauge_full") != 0
                or any(p.get("open_panel") for p in (one, two))):
            return False
        for body in (motion[36], motion[37]):
            if (body["vertical_offset"] >= 0 or not 327 <= body["world_x"] - cx <= 486
                    or abs(body["world_y"] - crane["world_y"]) > 26
                    or abs(body["world_x"] - crane["world_x"]) > 130):
                return False
        first, second = bag(one), bag(two)
        if (not first or not second or LORE in first or first.get(NAVY) != 2
                or second.get(WATER) != 1):
            return False
        self.slot = slot
        return True

    def poll(self, f, s, combat, motion, i, previous, moving):
        if self.owner not in (None, i) or (self.wheel is None and i in self.tried):
            return
        p, ally = s["players"][i], s["players"][3-i]
        body, crane = motion[35+i], motion[self.slot]
        code, count = (WATER, 1) if i == 2 else (NAVY, 2)
        safe = (not s.get("pause_combat") and not ally.get("open_panel")
                and body["mode"] == 2 and not body["vertical_offset"]
                and p.get("gauge_full") == 0)
        if i == 2:
            safe = safe and crane["mode"] in (2, 8) and crane["vertical_offset"] <= -40
        else:
            # Let the dive pass first. Holding C until the previous guard
            # is released is safer than sending a wheel input into it.
            safe = (safe and self.drunk and combat[self.slot]["hp"] <= 260
                    and ally.get("gauge_full") in (1, 2, 3, 4, 5)
                    and (abs(body["world_x"] - crane["world_x"]) > 156
                         or abs(body["world_y"] - crane["world_y"]) > 32))
        if self.wheel is None:
            if (not safe or moving or previous & (A | B | C | D)
                    or not p.get("panel_closed") or p.get("open_panel")
                    or (bag(p) or {}).get(code) != count):
                return
            self.tried.add(i)
            self.owner, self.wheel = i, _Seal(f, code, count, once=True)
        wheel = self.wheel
        key = wheel.poll(f, s, i, p, body)
        if key == D and not safe:
            self.wheel = self.owner = None
            return 0, "左慈已换位，取消道具"
        if wheel.done:
            stock = bag(p)
            if wheel.sent is not None and stock is not None and stock.get(code, 0) == count - 1:
                if i == 2:
                    self.drunk = p.get("gauge_full") == 5
                else:
                    self.deployed = True
            self.wheel = self.owner = None
        return key, ("血赵云气尽，趁左慈悬停或受击喝神龙古水" if i == 2
                     else "左慈离开攻击线，孔明用一份水兵策掩护")
