"""Wu duo route after Blood Zhao Yun has obtained the true halberd."""
if __package__:
    from .live_duo_weapons import _pair
    from .live_halberd import HALBERD, SPEAR, Swap
    from .live_halberd_stern import Duel
    from .live_moves import motion_key
    from .live_throw import bag, positioned, standing
    from .pgm import B, C, D, DOWN, LEFT, RIGHT
    from .reactions import face_left
else:
    from live_duo_weapons import _pair
    from live_halberd import HALBERD, SPEAR, Swap
    from live_halberd_stern import Duel
    from live_moves import motion_key
    from live_throw import bag, positioned, standing
    from pgm import B, C, D, DOWN, LEFT, RIGHT
    from reactions import face_left


ZHANG_HE, NAVY, DRAGON = "0x0233", "0x0223", "0x0212"


class HalberdRoute:
    """Hand off the pair only after an actual pickup, once per chapter."""

    def __init__(self):
        self.ship = self.gate = self.mountain = self.last = None

    def decide(self, ai, f, s, c, m):
        if self.last is not None and f < self.last:
            self.__init__()
        self.last = f
        chapter = s.get("chapter")
        pair = s.get("players") or {}
        p, q = pair.get(1, {}), pair.get(2, {})
        if (any(c.get(j, {}).get("hp") for j in (38, 39)) or not set(pair) <= {1, 2}
                or p.get("character_id") not in (None, 5) or q.get("character_id") not in (None, 11)):
            return ai._base_decision(f, s, c, m)
        known = (p.get("character_id"), q.get("character_id")) == (5, 11)
        if known and self.ship is None and chapter in (3, 4) and _pair(s, c, m):
            if ((chapter == 4 or (bag(p) or {}).get(ZHANG_HE))
                    and (bag(q) or {}).get(HALBERD) == 1 and q.get("weapon_id_hint") == SPEAR):
                self.ship = HalberdShip()

        if self.ship and chapter == 5 and self.gate is None and known and not s.get("transition"):
            if __package__:
                from .live_halberd_gate import HalberdGate
            else:
                from live_halberd_gate import HalberdGate
            self.gate = HalberdGate()
        if self.gate and chapter == 6 and self.mountain is None and known:
            if __package__:
                from .live_halberd_pass import HalberdPass
            else:
                from live_halberd_pass import HalberdPass
            swap = self.gate.swap
            if not (swap.confirmed == HALBERD and not swap.active and swap.holding(q, HALBERD)):
                swap = Swap()
            self.mountain = HalberdPass(ai, swap)

        if chapter == 6 and self.mountain:
            return self.mountain.decide(ai, f, s, c, m)
        if chapter == 5 and self.gate:
            return self.gate.decide(ai, f, s, c, m)
        keys = ai._base_decision(f, s, c, m)
        if self.ship and chapter in (3, 4) and not self.gate:
            order = self.ship.poll(f, s, c, m, keys)
            if order is not None:
                keys, ai.label = order
        return keys


class HalberdShip:
    def __init__(self):
        self.swap = Swap()
        self.duel = self.slot = self.charge = self.wait = None
        self.finished = False

    def equipped(self, s):
        return self.swap.holding((s.get("players") or {}).get(2, {}), HALBERD)

    def _crowd(self, f, s, c, m, keys):
        if (s.get("phase_byte") not in (0, 1, 2, 3, 9) or not self.equipped(s)
                or any(s.get(r) for r in ("prompt", "position_suspended", "transition", "pause_combat"))
                or not _pair(s, c, m)):
            return
        p = s["players"][2]
        if not p.get("panel_closed") or p.get("open_panel"):
            return
        if self.charge is not None:
            age = f-self.charge
            if 0 <= age < 12:
                return (keys[0], motion_key("28A", RIGHT, age) or 0), "血赵云持戟用大鹏展翅"
            if age < 32:
                return
        own = m[37]
        if keys[1] & (B | C | D) or not standing(p, own):
            return
        foes = []
        for j in range(28, 36):
            h, enemy = m.get(j, {}), c.get(j, {})
            if (not enemy.get("hp") or enemy.get("role") not in (52, 53, 58, 59, 60, 61, 63)
                    or not positioned(h) or h["mode"] not in (1, 2, 3, 6)
                    or not -60 <= h["vertical_offset"] <= 0):
                continue
            dx, dy = h["world_x"]-own["world_x"], abs(h["world_y"]-own["world_y"])
            if abs(dx) <= 88 and dy <= 18:
                foes.append((abs(dx)+3*dy, j, dx))
        if foes:
            dx = min(foes)[2]
            turn = face_left(s, p)
            if abs(dx) > 14 and turn is not None and turn != (dx < 0):
                return (keys[0], LEFT if dx < 0 else RIGHT), "持戟转向近身敌兵"
            self.charge = f
            return (keys[0], DOWN), "血赵云持戟起手大鹏展翅"

    def _equip(self, f, s, c, m, keys):
        key = self.swap.poll(f, s, c, m, HALBERD)
        if key is not None:
            return (keys[0], key), self.swap.label

    def poll(self, f, s, c, m, keys):
        chapter, room = s.get("chapter"), s.get("phase_byte")
        p = (s.get("players") or {}).get(2, {})
        if chapter == 3:
            # Let both partners finish collecting Zhang He's drops.
            b = m.get(37, {})
            if self.swap.active or (room == 1 and not s.get("boss") and not s.get("prompt")
                    and standing(p, b) and b["world_x"] >= 1750 and abs(b["world_y"]-188) <= 3):
                return self._equip(f, s, c, m, keys)
            return
        if chapter != 4:
            return
        if room == 9 and self.slot is None:
            slot = next((i for i in range(28, 36) if c.get(i, {}).get("role") == 35
                         and c[i].get("hp")), None)
            if slot is not None:
                self.slot, self.duel = slot, Duel(f, self.swap)
                self.charge = None
        if self.slot is None:
            # A late pickup can miss the first window. Wait for a clear road.
            if self.swap.active or (room == 0 and not s.get("enemies") and not s.get("edge_attacks")
                                    and not s.get("boss") and self.swap.holding(p, SPEAR)):
                return self._equip(f, s, c, m, keys)
            return self._crowd(f, s, c, m, keys)
        if room != 9:
            return
        enemy = c.get(self.slot, {})
        if enemy.get("role") == 35 and enemy.get("hp"):
            return self.duel.poll(f, self.slot, s, c, m)
        # A hidden slot in the victory freeze is not a confirmed defeat.
        if enemy.get("hp") == 0 and not s.get("boss"):
            self.finished = True
        if not self.finished or s.get("boss") or s.get("transition") or s.get("prompt"):
            return
        a = bag((s.get("players") or {}).get(1, {})) or {}
        b = bag(p) or {}
        if self.wait is None and a.get(NAVY, 0) >= 2:
            self.wait = f
        if self.wait is not None and not a.get(DRAGON) and not b.get(DRAGON) and f-self.wait < 265:
            return (0, keys[1]), "普通孔明已得水兵策，青龙神器留给血赵云"
        if (self.swap.active or self.swap.holding(p, SPEAR) and
                (b.get(DRAGON) and a.get(NAVY, 0) >= 2 or not s.get("drops") and not s.get("enemies"))):
            return self._equip(f, s, c, m, keys)
