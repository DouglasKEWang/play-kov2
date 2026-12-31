"""Bounded, post-fight pickup window for the two heroes. No menus or inferred receipts."""
if __package__:
    from . import live_items as items, live_duo_armor as armor
    from .live_duo_cao_loot import CaoLoot
    from . import live_weapon_policy as weapons
    from .live_throw import bag, standing
    from .pgm import A
else:
    import live_items as items
    import live_duo_armor as armor
    from live_duo_cao_loot import CaoLoot
    import live_weapon_policy as weapons
    from live_throw import bag, standing
    from pgm import A


# Count all recognized active orders when assigning a writ. A zero-use
# order only counts if the inventory reader independently confirmed it.
_SEALS = frozenset(f"0x{code:04X}" for code in range(0x022E, 0x023C))
_BASIC = {"0x022A", "0x022B", "0x022C", "0x022D"}
_WATER_TROOPS = "0x0223"
_REWARDS = {(2, 2), (3, 1), (4, 10), (5, 3), (6, 0), (6, 4)}
_PUZZLES = {(2, 6), (3, 5), (3, 6), (4, 3), (4, 5), (4, 18), (5, 2), (5, 8)}


class Progress:
    """Measure approach in play frames, not sprite indices (reused during a blink)."""
    def __init__(self):
        self.best = {}
        self.expired = set()

    def pursue(self, key, f, distance, limit=54):
        if key in self.expired:
            return False
        attempts, since, best, last = self.best.get(key, (0, f, distance, f))
        if f - last > 10 or distance + 4 < best:
            since, best = f, distance
        self.best[key] = attempts + 1, since, best, f
        if f - since >= limit or attempts >= 180:
            self.expired.add(key)
            return False
        return True


class Supplies:
    relief = None

    def __init__(self):
        self.room = self.last = None
        self.progress = Progress()
        self.jewels = Progress()
        self.settle = 0
        self.release = self.recent = None
        self.cao_loot = None

    def observe(self, f, s):
        room = s.get("chapter"), s.get("phase_byte")
        if room != self.room or self.last is not None and (f <= self.last or f - self.last > 90):
            self.__init__()
            self.room = room
        self.last = f

    def wanted(self, s, free):
        """Leave a weapon slot. Skip walking back for another full stack."""
        chapter = s.get("chapter")
        if not chapter or chapter < 3:
            return s.get("drops", ())
        # Both players must reach the bridge. A full scholar's pack can
        # leave the other player attacking the same lamp until time runs out.
        # poll() has already had first refusal on food, armor and the writ.
        timer = s.get("timer_hint")
        leave = ((chapter, s.get("phase_byte"), s.get("section_signal")) == (6, 0, 2)
                 and not s.get("boss") and not s.get("second_boss")
                 and type(timer) is int and 0 <= timer <= 8)
        result = []
        for d in s.get("drops", ()):
            code = d.get("item_id")
            # An unequipped weapon can reappear as a generic inventory drop.
            # Do not walk back to recover the item just released by a hero.
            if weapons.is_weapon(code) and not any(
                    weapons.pickup(p.get("character_id"), p.get("weapon_id_hint"), bag(p), code)
                    for p in free.values()):
                continue
            if d.get("source") == "crane_approach":
                # The crane entry controller checks actual feet and cover.
                continue
            if leave and d.get("kind") in ("inventory", "score") and not d.get("observed_heal_pixels"):
                continue
            if d.get("kind") == "inventory" and code in _BASIC:
                if not any(self.can_take(p, code, i, chapter) for i, p in free.items()):
                    continue
            result.append(d)
        return result

    @staticmethod
    def can_take(p, code, seat, chapter):
        stock = bag(p)
        if stock is None:
            return False
        if code in stock:
            return stock[code] < (5 if code == items.FIRE else 3)
        return len(stock) < (7 if chapter <= 5 or seat == 1 else 8)

    @staticmethod
    def _reserve_herb(s, free, orders):
        # Only Kongming feeds the turtle. A second herb in the same slot
        # makes the single-item B+C check fail. Leave a nearer spear free.
        team = s.get("players") or {}
        one, two = team.get(1) or {}, team.get(2) or {}
        if (set(team) != {1, 2} or one.get("character_id") != 5 or two.get("character_id") != 11
                or one.get("weapon_id_hint") in ("0x0262", "0x024D")):
            return
        stock = bag(one)
        if stock and (stock.get("0x0262") or stock.get("0x024D")):
            return
        # While 1P is guarding, let 2P close the gap to cover the drop.
        # Stop before pickup() would issue A. Do not send the spear away
        # into a different lane just because 1P is busy for a moment.
        offer = orders.get(2, {})
        if (1 not in free and 2 in free and offer.get("item_id") == items.HERB
                and items.go(free[2], offer["center_x"], offer["lane_y"])):
            return
        herb = None
        for seat in (1, 2):
            if orders.get(seat, {}).get("item_id") == items.HERB:
                obj = orders.pop(seat)
                if herb is None:
                    herb = obj
        if (herb is not None and 1 in free and 1 not in orders
                and not one.get("open_panel") and not one.get("form_hint")
                and stock is not None and len(stock) < 8 and items.HERB not in stock):
            orders[1] = herb

    def filter(self, f, s, free, orders):
        """Bound one blocked pickup. Other visible rewards stay eligible."""
        if s.get("chapter") in (2, 3, 4) and any(d.get("item_id") == items.HERB for d in orders.values()):
            self._reserve_herb(s, free, orders)
        if (self.relief and self.relief[0] == f and set(free) == {1, 2}
                and orders.get(1, {}).get("observed_heal_pixels")
                and self._meal(s, 2, orders[1]) == self.relief[1]
                and (2 not in orders or orders[2].get("item_id") in _BASIC | {"0x021F"})
                and self.progress.pursue(self.relief[1], f, items.distance(free[2], orders[1]))):
            # The sword is free to cover the rear instead of going for a second drop.
            orders[2] = orders.pop(1)
        for seat, obj in list(orders.items()):
            code = obj.get("item_id")
            if (seat == 2 and code == _WATER_TROOPS
                    and (s.get("chapter"), s.get("phase_byte"), s.get("section_signal")) == (6, 4, 3)):
                # A flask drops behind the soldiers. Keep the last free slot
                # if the fan already has troops and the spear has neither.
                players = s.get("players") or {}
                one, two = players.get(1, {}), players.get(2, {})
                stock = bag(two) or {}
                if (set(players) == {1, 2} and one.get("weapon_id_hint") in ("0x024D", "0x0262")
                        and two.get("weapon_id_hint") == "0x0243" and len(stock) == 7
                        and items.WATER not in stock and _WATER_TROOPS not in stock
                        and (bag(one) or {}).get(_WATER_TROOPS, 0) > 0):
                    del orders[seat]
                    continue
            if code in _BASIC and (s.get("chapter") or 0) >= 3 and not self.can_take(
                    free[seat], code, seat, s["chapter"]):
                del orders[seat]
                continue
            if obj.get("observed_heal_pixels") and self._meal(s, seat, obj) in self.progress.expired:
                del orders[seat]
                continue
            ordinary = (s.get("chapter") == 6 and obj.get("kind") == "inventory"
                        and code not in _SEALS and code != items.WATER and not obj.get("observed_heal_pixels"))
            if obj.get("kind") != "score" and not ordinary:
                continue
            camera = s.get("camera") or {}
            key = (code or obj.get("shape"), (camera.get("x") or 0) + obj["center_x"],
                   (camera.get("y") or 0) + obj["lane_y"])
            if not self.jewels.pursue((seat, key), f, items.distance(free[seat], obj)):
                del orders[seat]

    @staticmethod
    def _hurt(p, a):
        hp, width = a.get("hp"), p.get("hp_width")
        return type(hp) is int and type(width) is int and 0 < hp < width <= 128

    def _spear_meal(self, s, c, m):
        """One meal before boarding. Protect a critically hurt last life if the way is clear."""
        players = s.get("players") or {}
        if (s.get("section_signal") != 2 or s.get("boss") or s.get("second_boss")
                or s.get("prompt") or s.get("transition") or s.get("pause_combat")
                or c.get(28, {}).get("role") != 45 or c[28].get("hp") != 0
                or set(players) != {1, 2} or players[1].get("lives_with_current") != 2
                or players[2].get("lives_with_current") != 1
                or type(s.get("timer_hint")) is not int or s["timer_hint"] <= 8
                or any(h.get("seat_candidate") == 2 for h in s.get("hit_lanes", ()))):
            return
        for i, role in ((1, 5), (2, 13)):
            actor, player = c.get(35+i, {}), players[i]
            if (actor.get("role") != role or actor.get("form") != role
                    or not self._hurt(player, actor) or not standing(player, m.get(35+i, {}))):
                return
        food = [d for d in s.get("drops", ()) if d.get("observed_heal_pixels")]
        if (len(food) != 1 or not c[36]["hp"] < c[37]["hp"] <= 16
                or any(c.get(j, {}).get("hp") and (type(m.get(j, {}).get("world_x")) is not int
                       or m[j]["world_x"] > m[37]["world_x"]-44) for j in range(29, 36))):
            return
        key = self._meal(s, 2, food[0])
        if (key and key not in self.progress.expired
                and -12 <= key[2]-m[37]["world_x"] <= 130
                and abs(key[3]-m[37]["world_y"]) <= 26):
            return key

    @staticmethod
    def _meal(s, seat, obj):
        """A flashing sprite can change index. The food stays on the same patch of ground."""
        cam = s.get("camera") or {}
        x, y, u, v = cam.get("x"), cam.get("y"), obj.get("center_x"), obj.get("lane_y")
        if all(type(n) is int for n in (x, y, u, v)):
            return obj.get("item_id") or obj.get("kind"), seat, x + u, y + v

    def _recovering(self, f, s, c, m, seat, drops):
        """Give an injured partner a brief chance to finish recovering after a fight."""
        foods = [d for d in drops if d.get("observed_heal_pixels")]
        timer = s.get("timer_hint")
        if (len(foods) != 1 or foods[0].get("hidden") or s.get("enemies")
                or s.get("exit_hint") or s.get("road_carts") or s.get("chests")
                or type(timer) is int and timer <= 8):
            return
        other = 3 - seat
        p = s.get("players", {}).get(other, {})
        a, feet = c.get(35 + other, {}), m.get(35 + other, {})
        role, hero = (5, 5) if other == 1 else (13, 11)
        if (p.get("character_id") != hero or not p.get("panel_closed")
                or not p.get("position_valid") or a.get("role") != role or a.get("form") != role
                or not self._hurt(p, a) or a["hp"] >= c[35 + seat]["hp"]
                or feet.get("mode") not in (3, 6, 8, 11)
                or type(feet.get("vertical_offset")) is not int):
            return
        # A short blink or a moving camera cannot start another wait for the same meal.
        if not hasattr(self, "held_meals"):
            self.held_meals = {}
        key = self._meal(s, other, foods[0])
        since = self.held_meals.setdefault(key, f)
        if key not in self.progress.expired and f - since < (18 if type(timer) is int else 6):
            return (0, 0), f"等{other}P收招，保留补血物品"

    @classmethod
    def _choose(cls, s, c, available, drops, *, expired=()):
        # The Cao Ren seal can overlap the food and armor. Only its intended
        # owner may pick there until the seal has actually left the ground.
        if any(d.get("item_id") in (items.CAO_REN_SEAL, items.XIAHOU_SEAL) for d in drops):
            return
        food = [d for d in drops if (d.get("observed_heal_pixels") or 0) > 0]
        if food:
            hurt = [i for i, p in available.items() if cls._hurt(p, c[35+i])]
            for i in sorted(hurt, key=lambda k: (c[35+k]["hp"], k)):
                reachable = [d for d in food if cls._meal(s, i, d) not in expired]
                if reachable:
                    obj = max(reachable, key=lambda d: (d["observed_heal_pixels"], -items.distance(available[i], d)))
                    return i, obj, "低血量优先补血"
        # An observed fire, or the thunder approach after the elephant,
        # can justify changing coats even at equal ordinary protection.
        burning = s.get("xinye_fire") is True or any(a.get("burning") for a in s.get("fire_sites", ()))
        thunder = (s.get("chapter"), s.get("phase_byte")) == (6, 0) and any(
            d.get("kind") == "seal_refill" for d in drops)
        threat = "火" if burning else "雷" if thunder else "普通"
        upgrade = armor.choose(dict(s, drops=drops), c, eligible=set(available), threat=threat)
        if upgrade:
            i, obj = upgrade
            return i, obj, "取" + armor.ROWS[obj["item_id"]]["name"]
        order = next((d for d in drops if d.get("kind") == "seal_refill"), None)
        if order:
            # A writ restores the collector's seals only. Prefer spent seals.
            rank = {i: (len(p.get("spent_seals", ())), len(set(bag(p) or {}) & _SEALS),
                        -items.distance(p, order)) for i, p in available.items() if bag(p) is not None}
            if rank and max(rank.values())[:2] > (0, 0):
                return max(rank, key=rank.get), order, "取军令状补充降将次数"

    def poll(self, f, s, c, m, *, busy):
        self.observe(f, s)
        key = self._spear_meal(s, c, m) if not busy and self.room == (6, 0) else None
        self.relief = (f, key) if key else None
        # A plain armor drop elsewhere uses the same comparison. Leave
        # puzzle chests, escorts and overlapping mission drops to their owners.
        if self.room not in _REWARDS:
            floor = s.get("drops", ())
            # At Bowangpo the first rice ball sits on top of the armor.
            # Keep both players collecting in parallel while the food is out.
            if (self.room[0] not in range(1, 7) or self.room in _PUZZLES or self.room == (3, 0)
                    or self.room[0] == 1 and any(d.get("observed_heal_pixels") for d in floor)
                    or not any(d.get("kind") == "equipment" for d in floor)
                    or s.get("chests") or any(d.get("kind") == "weapon"
                       or d.get("item_id") in _SEALS | {items.WATER} for d in floor)):
                return
        if (busy or s.get("edge_attacks") or s.get("hit_lanes")
                or s.get("prompt") or s.get("transition") or s.get("boss") or s.get("second_boss")
                or s.get("pause_combat") or s.get("position_suspended") or s.get("horse_race")
                or any(type(e.get("slot")) is not int or not 1 <= e["slot"] <= 8
                       or type(c.get(27 + e["slot"], {}).get("hp")) is not int
                       or c[27 + e["slot"]]["hp"] > 1 and not (
                    self.room == (6, 0) and c.get(28, {}).get("role") == 45
                    and c[28].get("hp") in (0, 1) and e.get("center_x", 0) > 395
                    and any(d.get("kind") == "seal_refill" for d in s.get("drops", ())))
                       for e in s.get("enemies", ()))
                or type(s.get("timer_hint")) is int and s["timer_hint"] <= 3):
            return
        camera = s.get("camera") or {}
        if any(type(camera.get(k)) is not int for k in ("x", "y")):
            return
        if any(p.get("open_panel") or p.get("form_hint") for p in s.get("players", {}).values()):
            return
        if f < self.settle:
            return (0, 0), "松开攻击，核对实际拾取"
        drops = [d for d in s.get("drops", ()) if type(d.get("center_x")) is int
                 and type(d.get("lane_y")) is int and 0 <= d["center_x"] < 448 and 0 < d["lane_y"] < 224]
        # Flashing rewards temporarily lose their drawing. Follow the
        # last observed world position, never a stale screen coordinate.
        if self.recent and f - self.recent[0] <= 10:
            _, previous, wx, wy = self.recent
            if not any((d.get("kind"), d.get("item_id")) ==
                       (previous.get("kind"), previous.get("item_id")) for d in drops):
                drops.append(dict(previous, center_x=wx-camera["x"], lane_y=wy-camera["y"], hidden=True))
        if not drops:
            return
        available = {}
        for i, role, hero in ((1, 5, 5), (2, 13, 11)):
            p, a = (s.get("players") or {}).get(i), c.get(35+i, {})
            if (p and p.get("character_id") == hero and p.get("panel_closed")
                    and (a.get("role"), a.get("form")) == (role, role)
                    and (a.get("hp") or 0) > 0 and standing(p, m.get(35+i, {}))
                    and type(p.get("center_x")) is int and type(p.get("lane_y")) is int):
                available[i] = p
        if not available:
            return
        if self.room == (2, 2):
            if getattr(self, "cao_loot", None) is None:
                self.cao_loot = CaoLoot()
            split = self.cao_loot.poll(f, s, c, m, available, drops)
            if split is not None:
                return split
        selection = self._choose(s, c, available, drops, expired=self.progress.expired)
        if not selection:
            return
        i, obj, reason = selection
        if (i == 1 and self.relief and 2 in available and obj.get("observed_heal_pixels")
                and self._meal(s, 2, obj) == self.relief[1]):
            i, reason = 2, "优先保住血赵云的最后一条命"
        body = m[35+i]
        if obj.get("observed_heal_pixels"):
            if len(available) == 1:
                hold = self._recovering(f, s, c, m, i, drops)
                if hold:
                    return hold
            key = self._meal(s, i, obj)
        else:
            key = obj.get("item_id") or obj.get("kind"), i
        x, y = obj["center_x"] + camera["x"], obj["lane_y"] + camera["y"]
        if not obj.get("hidden"):
            self.recent = f, obj, x, y
        pos = dict(center_x=body["world_x"], lane_y=body["world_y"])
        distance = abs(body["world_x"] - x) + 3 * abs(body["world_y"] - y)
        if not self.progress.pursue(key, f, distance, 65):
            return
        move = items.go(pos, x, y, 6, 4)
        if not move:
            if self.release == (key, f-1) and not obj.get("hidden"):
                move = A
                self.settle = f + 22
            self.release = key, f
        return ((move, 0) if i == 1 else (0, move)), f"{i}P {reason}"
