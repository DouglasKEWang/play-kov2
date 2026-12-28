"""Prepare a single ordinary Pang Tong for Xu Huang's approach on the Wei road.

A quick selection on an empty stretch does not authorize the throw. The
summon must independently confirm the close approach and the same item.
"""
if __package__:
    from . import live_items as items, reactions
    from .live_throw import LOTUS, bag, positioned
    from .pgm import C, DOWN, UP
    from .solo_nanjun import Select
else:
    import live_items as items
    import reactions
    from live_throw import LOTUS, bag, positioned
    from pgm import C, DOWN, UP
    from solo_nanjun import Select


def _other_threat(c, m, slot, me, radius):
    for i in range(28, 36):
        if i == slot or not c.get(i, {}).get("hp"):
            continue
        other = m.get(i, {})
        if not positioned(other):
            return True
        if (abs(other["world_x"] - me["world_x"]) <= radius
                and abs(other["world_y"] - me["world_y"]) <= (52 if radius > 150 else 36)):
            return True
    return False


class LotusApproach:
    def __init__(self):
        self.last = self.identity = self.menu = self.since = None
        self.tried = self.waited = False
        self.clear = 0

    def decide(self, f, s, c, m, *, blocked=False):
        p = (s.get("players") or {}).get(1) or {}
        body, hero = m.get(36, {}), c.get(36, {})
        boss = [i for i in range(28, 36) if c.get(i, {}).get("role") == 39
                and c[i].get("form") == 39 and (c[i].get("hp") or 0) > 130]
        slot = boss[0] if len(boss) == 1 else None
        foe = m.get(slot, {})
        stock = (bag(p) or {}).get(LOTUS, 0)
        identity = (slot, hero.get("hp"), p.get("lives_with_current"), stock)
        section, timer = s.get("section_signal"), s.get("timer_hint")
        stable = self.last == f-1 and identity == self.identity
        self.last, self.identity = f, identity
        if (blocked or not slot or not stock or not all(identity) or hero.get("form") != 8
                or hero.get("role") != 8 or p.get("character_id") != 7 or p.get("form_hint")
                or set(s.get("players") or {}) != {1} or p.get("weapon_id_hint") != "0x0253"
                or (s.get("chapter_signal"), s.get("phase_byte")) != (5, 0) or section not in (1, 2)
                or p.get("gauge_full") not in range(1, 6)
                or not positioned(body) or not positioned(foe)
                or body["mode"] != 2 or body["vertical_offset"]
                or any(s.get(k) for k in ("prompt", "transition", "second_boss", "hit_lanes"))
                or (self.menu and not stable) or (not self.menu and (
                    type(timer) is not int or timer < 16 or not reactions.ready(p)
                    or s.get("pause_combat") or s.get("position_suspended")))
                or _other_threat(c, m, slot, body, 208 if section == 1 else 136)):
            if self.since is not None:
                self.waited = True
            return self._abort(p, blocked or s.get("transition") or s.get("prompt"))
        dx, dy = foe["world_x"]-body["world_x"], foe["world_y"]-body["world_y"]
        panel = s.get("boss") or {}
        # A running axe can appear in the edge list with a known slot,
        # even before the HUD can point to an on-screen actor. It is safe
        # to line up only if this is the distant officer, not a projectile.
        if (panel.get("name") != "徐晃" or (panel.get("slot") != slot-27 and
                (panel.get("slot") is not None or panel.get("hp_pixels") != c[slot]["hp"]))
                or any(section == 1 or dx > -262 or alert.get("slot") != slot-27
                       for alert in s.get("edge_attacks", ()))):
            return self._abort(p)
        if section == 1:
            # The recovering officer is well ahead. Do not pause for a
            # wheel near any soldier, even if another slot is farther away.
            if foe["mode"] != 1 or dx < 402 or s.get("enemies") or s.get("drops"):
                return self._abort(p)
            if self.menu is None:
                if self.tried or not p.get("panel_closed") or p.get("hud_item_id") == LOTUS:
                    return
                # A struck soldier may leave and re-enter the edge list.
                # Look for a clear approach before opening the wheel.
                self.clear = getattr(self, "clear", 0) + 1 if stable else 1
                if self.clear < 13:
                    return
                self.tried, self.menu, self.opened = True, Select(), f
            key = self.menu.choose(f, s, p, LOTUS, expected=stock) if f-self.opened <= 78 else None
            if key is True:
                self.menu = None
                return 0, "铁莲花已预选，先不投"
            if key is None:
                return self._abort(p)
            return key, "空地预选铁莲花"
        if self.menu:
            return self._abort(p)
        if (self.waited or not items.item_ready(s, 1, LOTUS, stock) or reactions.face_left(s, p) is not True
                or not 370 <= (p.get("center_x") or 0) < 448 or foe["mode"] in (7, 8)
                or not -448 < dx < -100 or abs(dy) > 48
                or self.since is None and (dx > -262 or foe["vertical_offset"])
                or self.since is not None and (not stable or f-self.since > 218)):
            if self.since is not None:
                self.waited = True
            return
        if self.since is None:
            self.since = f
        if abs(dy) > 4 and dx < -210 and not foe["vertical_offset"]:
            return UP if dy < 0 else DOWN, "徐晃还远，对准他的脚线"
        return 0, "留在右侧等徐晃靠近"

    def _abort(self, p, blocked=False):
        self.clear = 0
        close = self.menu is not None and p.get("open_panel") == "items"
        self.menu = None
        if close and not blocked:
            return C, "徐晃靠近或物品变化，收盘"
