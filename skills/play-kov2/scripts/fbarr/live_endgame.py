"""Wu chapter six decisions for regular Kongming and Blood Zhao Yun."""
if __package__:
    from .kov2_state import item_ready
    from .live_halberd import HALBERD, SPEAR
    from .live_hidden_guard import hidden_guards
    from .live_landing_bottle import LandingBottle
    from .live_halberd_tomb import RiverExit
    from .live_crane_charge import CraneCharge
    from .live_tomb_weapon import TombWeapon
    from .live_throw import LOTUS, bag, positioned, standing
    from .pgm import A, B, C, D, UP
    from .reactions import face_left
else:
    from kov2_state import item_ready
    from live_halberd import HALBERD, SPEAR
    from live_hidden_guard import hidden_guards
    from live_landing_bottle import LandingBottle
    from live_halberd_tomb import RiverExit
    from live_crane_charge import CraneCharge
    from live_tomb_weapon import TombWeapon
    from live_throw import LOTUS, bag, positioned, standing
    from pgm import A, B, C, D, UP
    from reactions import face_left


def chapter_combat(f, s, combat, motion, controller):
    """Suppress a previous room's frozen guards only for chapter six decisions."""
    if s.get("chapter") != 6:
        return combat
    if getattr(controller, "pass_guard_frame", None) != f-1:
        controller.airborne_guards = {}
    controller.pass_guard_frame = f
    if (s.get("phase_byte") == 4 and s.get("section_signal") == 3
            and LandingBottle.finish_in_place(s, combat, motion, controller.chains.active.get(2))):
        controller.chains.cancel(2, "最后一名斧兵即将落地，不再向岸边追飞天")
    # In the bear room a second scan of the boat's unchanged, far bank
    # soldiers would hide the real encounter and force an early spear swap.
    landing = getattr(getattr(controller, "endgame", None), "river_exit", None)
    if s.get("phase_byte") == 8 and landing and landing.footprints:
        combat = landing.observe(f, s, combat, motion)
    stale = hidden_guards(controller, s, combat, motion)
    if not stale:
        return combat
    return {k: actor for k, actor in combat.items() if k not in stale}


def _lotus(s, c, m):
    """One ready throw instead of an eight-HP escape, never at contact."""
    p = (s.get("players") or {}).get(2, {})
    me, elephant = m.get(37, {}), m.get(28, {})
    boss, hero = c.get(28, {}), c.get(37, {})
    if (s.get("chapter_signal") != 6 or s.get("phase_byte") != 0 or s.get("section_signal") != 1
            or s.get("second_boss") or s.get("prompt") or s.get("transition")
            or s.get("position_suspended") or (s.get("boss") or {}).get("name") != "孟优"
            or boss.get("role") != 42 or boss.get("form") != 42 or not boss.get("hp")
            or hero.get("role") != 13 or hero.get("form") != 13 or not 8 < (hero.get("hp") or 0) <= 16
            or p.get("character_id") != 11 or p.get("lives_with_current") != 1
            or p.get("weapon_id_hint") != SPEAR or not standing(p, me)
            or not positioned(elephant) or not item_ready(s, 2, LOTUS, (bag(p) or {}).get(LOTUS, 0))):
        return False
    left = face_left(s, p)
    if left is None:
        return False
    x, y = me["world_x"], me["world_y"]
    if abs(elephant["world_x"]-x) < 160 or abs(elephant["world_y"]-y) < 32:
        return False
    rear = False
    front = 0
    for k in range(29, 36):
        foe, pos = c.get(k, {}), m.get(k, {})
        if not foe.get("hp") or foe.get("role") == 56:
            continue
        if foe.get("role") not in (48, 58, 59) or not positioned(pos):
            return False
        dx = (pos["world_x"] - x) * (-1 if left else 1)
        if abs(pos["world_y"] - y) > 24:
            continue
        if abs(dx) <= 48 or 0 < dx <= 120 and pos["mode"] == 3:
            return False
        if -76 <= dx < -48 and pos["mode"] == 3:
            rear = True
        if 48 < dx <= 175 and pos["mode"] in (2, 8):
            front += 1
    return rear and front >= 2


def _barrels(s, c, m):
    """Throw while the first barrel unfolds. Two upright swordsmen are too late."""
    p = (s.get("players") or {}).get(2, {})
    me, partner = m.get(37, {}), m.get(36, {})
    if (s.get("chapter_signal") != 6 or s.get("phase_byte") != 2 or s.get("section_signal") != 4
            or any(s.get(k) for k in ("boss", "second_boss", "transition", "prompt", "position_suspended"))
            or c.get(37, {}).get("role") != 13 or c[37].get("form") != 13 or not c[37].get("hp")
            or p.get("character_id") != 11 or p.get("weapon_id_hint") != SPEAR or not standing(p, me)
            or not item_ready(s, 2, LOTUS, (bag(p) or {}).get(LOTUS, 0)) or face_left(s, p) is not False
            or c.get(36, {}).get("role") != 5 or not 0 < (c[36].get("hp") or 0) <= 24
            or not positioned(partner) or not 56 <= me["world_x"] - partner["world_x"] <= 250):
        return False
    pair = []
    for k in range(28, 36):
        foe, pos = c.get(k, {}), m.get(k, {})
        if not foe.get("hp") or foe.get("role") == 56:
            continue
        if (foe.get("role") != 65 or foe.get("form") != 65 or not positioned(pos)
                or pos["mode"] != 0 or not 15 <= me["world_y"] - pos["world_y"] <= 84):
            return False
        pair.append((pos["world_x"]-me["world_x"], pos["vertical_offset"]))
    if len(pair) != 2:
        return False
    (near, z), (far, height) = sorted(pair)
    return 40 <= near <= 105 and -32 <= z < 0 and 155 <= far <= 230 and height == 0


def _river(s, c, m):
    """Spend one selected lotus in each safe opening, freeing a slot for water."""
    section = s.get("section_signal")
    p = (s.get("players") or {}).get(2, {})
    me, partner = m.get(37, {}), m.get(36, {})
    stock = bag(p) or {}
    if (s.get("chapter_signal") != 6 or s.get("phase_byte") != 4 or section not in (2, 3)
            or any(s.get(k) for k in ("boss", "second_boss", "transition", "position_suspended", "prompt"))
            or c.get(37, {}).get("role") != 13 or c[37].get("form") != 13 or not 0 < c[37]["hp"] <= 12
            or p.get("lives_with_current") != 1 or p.get("weapon_id_hint") != SPEAR
            or not standing(p, me) or face_left(s, p) is not (section == 2)
            or not stock.get(HALBERD) or not item_ready(s, 2, LOTUS, 2 if section == 2 else 1)
            or c.get(36, {}).get("role") != 5 or not c[36].get("hp") or not positioned(partner)):
        return False
    lead = me["world_x"] - partner["world_x"]
    if not (180 <= lead <= 300 if section == 2 else 30 < lead < 110):
        return False
    foes = []
    for k in range(28, 36):
        actor, pos = c.get(k, {}), m.get(k, {})
        if not actor.get("hp"):
            continue
        if (actor.get("role") == 56 and pos.get("mode") == 8
                and not any(x.get("slot") == k-27 for x in (
                    *(s.get("enemies") or ()), *(s.get("edge_attacks") or ())))):
            continue  # Retained bridge record.
        kind = 63 if section == 2 else 56
        if actor.get("role") != kind or actor.get("form") != kind or not positioned(pos):
            return False
        if section == 3 and (pos["mode"] != 1 or pos["vertical_offset"]):
            return False
        dx = (pos["world_x"] - me["world_x"]) * (-1 if section == 2 else 1)
        foes.append((dx, pos["world_y"] - me["world_y"], pos["mode"]))
    if section == 2 and len(foes) == 3:
        # One close sailor is walking. Both others are still coming up.
        near, center, far = sorted(foes)
        return (near[2] == 2 and 24 < near[0] <= 72 and abs(near[1]) <= 24
                and center[2] == far[2] == 1 and 105 <= center[0] <= 190
                and center[1] < -40 and 245 <= far[0] <= 400)
    if section == 3 and len(foes) == 2:
        rear, front = sorted(foes)
        return (-320 <= rear[0] <= -196 and abs(rear[1]) <= 22
                and 142 <= front[0] <= 185 and 22 <= front[1] <= 40)
    return False


class Endgame:
    retreat = bank = None

    def _sailors(self, f, s, c, m, keys):
        """Give the rear sailor a clear line to miss while his partner is airborne."""
        one, two = m.get(36, {}), m.get(37, {})
        players = s.get("players") or {}
        if (s.get("section_signal") != 3 or s.get("pause_combat") or s.get("transition")
                or s.get("prompt") or s.get("boss") or s.get("second_boss") or s.get("position_suspended")
                or c.get(36, {}).get("role") != 5 or c[36].get("form") != 5
                or not 0 < c[36].get("hp", 0) <= 32 or not positioned(one)
                or c.get(37, {}).get("role") != 13 or not c[37].get("hp")
                or one["mode"] != 2 or one["vertical_offset"] or keys[0] & (B | C | D)):
            return
        if self.retreat is None:
            if (not positioned(two) or not 130 <= two["world_x"]-one["world_x"] <= 205
                    or players.get(1, {}).get("weapon_id_hint") != "0x0262"
                    or not (bag(players[1]) or {}).get("0x021B")
                    or players.get(2, {}).get("weapon_id_hint") != SPEAR):
                return
            sailors = [k for k in range(28, 36) if c.get(k, {}).get("role") == 63 and c[k].get("hp")
                       and c[k].get("form") == 63 and positioned(m.get(k, {}))]
            if len(sailors) != 2:
                return
            rear, front = sorted(sailors, key=lambda k: m[k]["world_x"])
            if (m[rear]["mode"] != 3 or m[front]["mode"] != 8 or m[front]["vertical_offset"] >= -32
                    or not 190 <= one["world_x"]-m[rear]["world_x"] <= 270
                    or abs(m[rear]["world_y"]-one["world_y"]) > 19
                    or m[front]["world_x"]-one["world_x"] < 220):
                return
            self.retreat = f
        if 0 <= f-self.retreat < 52:
            return "后方水兵出招，孔明向上错线", (UP, keys[1])
        if self.bank is None:
            if not positioned(two) or two["mode"] != 2 or two["vertical_offset"]:
                return
            remaining = [k for k in range(28, 36) if c.get(k, {}).get("role") == 55 and c[k].get("hp")]
            if len(remaining) != 1 or any(c.get(k, {}).get("role") in (63, 68) and c[k].get("hp")
                                         for k in range(28, 36)):
                return
            foe = m.get(remaining[0], {})
            if (not positioned(foe) or foe["mode"] != 2
                    or not 120 <= foe["world_x"]-one["world_x"] <= 200
                    or not 0 < foe["world_x"]-two["world_x"] < 48
                    or abs(foe["world_y"]-two["world_y"]) > 20):
                return
            self.bank = f
        if 0 <= f-self.bank < 45:
            return "血赵云守住岸边，孔明上移避开反击", (UP, keys[1])

    def __init__(self):
        self.throw = self.paid = None
        self.used = set()

    def poll(self, f, s, combat, motion, keys, controller):
        p = (s.get("players") or {}).get(2, {})
        if self.throw is not None:
            start, before = self.throw
            if 0 < f-start < 3 and combat.get(37, {}).get("role") == 13:
                return "铁莲花只投一次，松手后立即恢复走位", (keys[0], 0)
            if self.paid is None and 0 < f-start <= 35:
                stock = bag(p)
                if stock is not None and stock.get(LOTUS, 0) == before-1:
                    self.paid = f
        busy = (controller.tactics.items.active or controller.tactics.items.pending
                or controller.tactics.moves or controller.relay.stage or controller.summon_follow
                or controller.special.active or controller.guard.air.active)
        phase = s.get("phase_byte")
        if phase == 2:
            if not hasattr(self, "river_exit"):
                self.river_exit = RiverExit()
            combat = self.river_exit.observe(f, s, combat, motion)
            order = self.river_exit.poll(f, s, combat, motion, keys, busy)
            if order is not None:
                return order
            if not hasattr(self, "charge"):
                self.charge = CraneCharge()
            order = self.charge.poll(f, s, combat, motion, keys, busy=busy)
            if order is not None:
                return order
        if phase == 4 and s.get("section_signal") == 3:
            if not hasattr(self, "bottle"):
                self.bottle = LandingBottle()
            order = self.bottle.poll(f, s, combat, motion, keys, busy)
            if order is not None:
                return order
        if phase == 4 and not busy:
            order = self._sailors(f, s, combat, motion, keys)
            if order is not None:
                return order
        window = (phase, s.get("section_signal")) if phase == 4 else phase
        if (not busy and window not in self.used and (
                keys[1] == A | B and _lotus(s, combat, motion)
                or not keys[1] & (A | B | C | D) and (
                    _barrels(s, combat, motion) or _river(s, combat, motion)))):
            self.used.add(window)
            self.throw = f, bag(p)[LOTUS]
            self.paid = None
            label = ("战象错线，血赵云用已选中的铁莲花解围" if phase == 0
                     else "两侧斧兵进场，血赵云投完铁莲花留一格接水" if window == (4, 3)
                     else "船上两名水兵刚登筏，血赵云回身投铁莲花" if phase == 4
                     else "首只木桶开始展开，血赵云向第二只投铁莲花")
            return label, (keys[0], D)
        if not hasattr(self, "weapon"):
            self.weapon = TombWeapon()
        order = self.weapon.poll(f, s, combat, motion, keys, busy)
        if order is not None:
            controller.plans.pop(2, None)
            controller.chains.cancel(2, order[0])
            return order
