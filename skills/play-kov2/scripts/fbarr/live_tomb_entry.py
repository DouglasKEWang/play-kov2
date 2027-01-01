"""China 204. Keep both weapons and save gauge on the approach to Zuo Ci."""
if __package__:
    from .live_chifeng_tomb import CraneSupplies, SwordCorridor, sword_pair
    from .live_moves import motion_key
    from .live_reserve_corridor import CraneWard, ReserveCorridor, reserve_pair
    from .live_spear_corridor import SpearCorridor, armoured_spear
    from .live_throw import bag, item_ready, positioned
    from .live_huarong import _Seal
    from .live_tomb_pair import _pair, sword_reserve
    from .pgm import A, B, C, D, LEFT, RIGHT, UP, DOWN
else:
    from live_chifeng_tomb import CraneSupplies, SwordCorridor, sword_pair
    from live_moves import motion_key
    from live_reserve_corridor import CraneWard, ReserveCorridor, reserve_pair
    from live_spear_corridor import SpearCorridor, armoured_spear
    from live_throw import bag, item_ready, positioned
    from live_huarong import _Seal
    from live_tomb_pair import _pair, sword_reserve
    from pgm import A, B, C, D, LEFT, RIGHT, UP, DOWN


class _IceCorridor:
    """The oil-river pair may arrive with the ice fan and two snakes behind them."""

    rear = leap = counter = split = front = None

    def __init__(self):
        self.weight = self.row = self.ambush = self.confirm = self.step = None

    def front_guard(self, f, one, two, foes):
        """Block a low snake in front while a second is still falling behind."""
        group = one, two
        x, y = one["world_x"], one["world_y"]
        if self.front is None:
            if (not all(p["mode"] == 2 and not p["vertical_offset"] for p in group)
                    or abs(two["world_x"]-x) > 24 or abs(two["world_y"]-y) > 12
                    or x > 390 or len(foes) != 2 or not all(r == 72 and mode == 8
                            for r, u, v, mode, z in foes.values())
                    or not any(0 < u-x <= 90 and 0 < v-y <= 25 and -32 <= z < 0
                               for r, u, v, mode, z in foes.values())
                    or not any(u < x and z < -100 for r, u, v, mode, z in foes.values())):
                return
            self.front = f
        # A block at ground level also briefly reports mode 8. Interrupt
        # for a real launch, changed wave or when the crossfire is over.
        if not 0 <= f-self.front < 38:
            return
        if (not foes or any(t["vertical_offset"] or t["mode"] not in (2, 8) for t in group)
                or any(r != 72 for r, *_ in foes.values())):
            self.front = f-38
            return
        return "前蛇先落，两人朝前格挡，等后蛇错开", RIGHT | C, RIGHT | C

    def guard_rear(self, f, one, two, foes):
        """Hold the rear lane without splitting up to chase one retreating snake."""
        x, y = one["world_x"], one["world_y"]
        group = one, two
        grounded = all(p["mode"] == 2 and not p["vertical_offset"] for p in group)
        snakes = [(u, v, mode, z) for role, u, v, mode, z in foes.values() if role == 72]
        if self.leap is None and grounded and x < 390 and len(snakes) == len(foes) == 2:
            # The snake behind is still descending. Jump over the low one
            # before either player can be poisoned on the first landing.
            if (abs(two["world_x"]-x) < 32 and abs(two["world_y"]-y) <= 16
                    and any(0 <= u-x <= 132 and v-y > 12 and mode == 8 and -52 <= z < -22
                            for u, v, mode, z in snakes)
                    and any(u < x-40 and mode == 2 and z < -100 for u, v, mode, z in snakes)):
                self.leap = f
        if self.leap is not None and f-self.leap < 36:
            if any(p["mode"] != 2 for p in group):
                self.leap = f-36
            else:
                key = RIGHT | (B if f-self.leap < 3 and grounded else 0)
                return "高低两蛇分落前后，一起前跳避开毒牙", key, key
        if (self.leap is not None and self.counter is None and grounded
                and len(snakes) == len(foes) == 2 and min(y, two["world_y"]) >= 196
                and abs(two["world_y"]-y) <= 18 and abs(two["world_x"]-x) <= 32
                and all(mode == 2 and not z for u, v, mode, z in snakes)
                and any(u-x < -180 for u, v, mode, z in snakes)
                and any(12 <= u-x <= 72 and 0 < y-v <= 34 for u, v, mode, z in snakes)):
            self.counter = f
        if self.counter is not None and f-self.counter < 20:
            if not snakes or any(p["mode"] in (8, 9, 10, 11, 12) for p in group):
                self.counter = f-20
            else:
                age = f-self.counter
                tap = RIGHT | A if age % 10 < 5 else 0
                return "右侧近蛇准备回头，普通孔明点攻，血赵云大鹏展翅", tap, motion_key("28A", RIGHT, age) or 0
        if self.rear is None:
            if (len(foes) != 1 or abs(x - two["world_x"]) > 28
                    or abs(y - two["world_y"]) > 16
                    or not all(p["mode"] == 2 and not p["vertical_offset"] for p in (one, two))):
                return
            role, u, v, mode, z = next(iter(foes.values()))
            if role != 72 or mode != 2 or z or not 190 <= x-u <= 300 or not 0 < v-y <= 31:
                return
            self.rear = f
        age = f - self.rear
        if (not 0 <= age < 63 or any(p["mode"] in (8, 9, 10, 11, 12) for p in (one, two))
                or any(r not in (71, 72) for r, *_ in foes.values())):
            self.rear = f - 63
            return
        k1 = (motion_key("236A", LEFT, age) or 0) if age < 25 else RIGHT
        k2 = (motion_key("28A", LEFT, age) or 0) if age < 35 else RIGHT
        return "回身防蛇，迎风掸尘和大鹏展翅收招后并进", k1, k2

    def poll(self, f, section, one, two, foes, pins, weights, gauge):
        x, y = one["world_x"], one["world_y"]
        group = one, two
        grounded = all(p["mode"] == 2 and not p["vertical_offset"] for p in group)
        if (section == 3 and self.counter is not None and self.split is None
                and one["mode"] == 2 and not one["vertical_offset"] and two["mode"] == 6
                and 25 < x-two["world_x"] < 85 and abs(y-two["world_y"]) <= 20
                and len(foes) == 2 and all(r == 65 and mode == 2 and not z
                                          for r, u, v, mode, z in foes.values())
                and any(abs(u-x) < 20 and abs(v-y) <= 18 for r, u, v, mode, z in foes.values())
                and any(y-v > 35 for r, u, v, mode, z in foes.values())):
            # The fan is on top of a swordsman. Turning to attack now exposes
            # both players to his next cut. Leave the spear's own input alone.
            self.split = f
        if self.split is not None and f-self.split < 22:
            if section != 3 or one["mode"] != 2 or one["vertical_offset"] or not foes:
                self.split = f-22
            else:
                return "刀兵贴身，普通孔明向下错线，血赵云守原位", DOWN, None
        if (self.weight is None and section == 3 and len(weights) >= 2 and grounded
                and abs(x - two["world_x"]) <= 48 and abs(y - two["world_y"]) <= 20
                and foes and all(k == 72 and u < x and z < 0 for k, u, _, _, z in foes.values())
                and any(0 < u - x <= 125 and abs(v - y) < 30 for u, v in weights)):
            self.weight = f
        if self.weight is not None and f - self.weight < 43:
            # No second B in the air. A hit cancels the joint move.
            if any(p["mode"] != 2 for p in group):
                self.weight = f - 43
            else:
                key = RIGHT | (B if f - self.weight < 3 else 0)
                return "蛇群在后，向前跃过成排落锤", key, key
        if section != 4:
            return

        # The pin they can actually touch enters after the diagonal row.
        # Running forward on its first short drawing turns B into a roll.
        if (self.row is None and not foes and grounded and len(pins) >= 3
                and any(tip == 0x79EE42 and all(p["world_y"] >= 233
                        and abs(v - p["world_y"]) <= 12 and 56 <= u - p["world_x"] <= 92
                        for p in group) for u, v, tip in pins)):
            self.row = f
        if self.row is not None and not foes and f - self.row < 80:
            age = f - self.row
            if (any(p["mode"] != 2 for p in group) or age < 12 and not grounded
                    or age > 32 and grounded):
                self.row = f - 80
            elif age < 12:
                return "地刺刚露头，双人先松开方向", 0, 0
            elif age < 20:
                key = B if age < 15 else 0
                return "下路地刺升起，原地起跳", key, key
            else:
                return "保持前向，落地重新看地刺", *(RIGHT if p["vertical_offset"] else 0 for p in group)

        if (len(foes) != 2 or not all(k == 65 for k, *_ in foes.values())
                or type(gauge) is not int or gauge < 3):
            return
        if self.ambush is None:
            if (not grounded or min(y, two["world_y"]) < 232
                    or not all(state == 1 and z < -100 and 22 < y - v < 90
                               for _, u, v, state, z in foes.values())
                    or not any(-168 < u - x < -65 for _, u, *_ in foes.values())
                    or not any(abs(u - x) < 48 for _, u, *_ in foes.values())):
                return
            self.ambush = f, set(foes)
        start, slots = self.ambush
        if slots != set(foes) or f - start >= 82 or one["mode"] != 2 or one["vertical_offset"]:
            return
        if self.step is not None:
            key = motion_key("46B", RIGHT, f - self.step)
            if key is not None:
                return "下路刀兵被截住，普通孔明尝试落雷术压住另一把刀", key, None
            return
        if all(state == 1 and z < -42 for _, _, _, state, z in foes.values()):
            if y > max(v for _, _, v, *_ in foes.values()) + 14:
                return "双刀从身后落下，普通孔明先离开下沿", UP, None
        if any(state == 3 and abs(v - y) <= 27 for _, _, v, state, _ in foes.values()):
            return
        if {state for _, _, _, state, _ in foes.values()} == {3, 8}:
            if self.confirm is None:
                self.confirm = f
            if f - self.confirm >= 3:
                self.step = f
                return "血赵云已打中下路刀兵，普通孔明向左错开", LEFT, None
        else:
            self.confirm = None
        if f - start < 65:
            return "错开落点，血赵云先接近身的刀兵", 0, None


class TombEntry:
    def __init__(self):
        self.last = None
        self.seats = ()

    def poll(self, f, s, combat, motion):
        last, self.last = self.last, None
        camera = s.get("camera") or {}
        cx, cy = camera.get("x"), camera.get("y")
        if (s.get("phase_byte") != 2 or s.get("section_signal") not in (3, 4, 5)
                or s.get("boss") or s.get("second_boss") or s.get("pause_combat")
                or type(cx) is not int or type(cy) is not int or not _pair(s, combat, motion)):
            return
        weapon_id = s["players"][1].get("weapon_id_hint")
        # The oil river can hand off either section 3 or 4. Track the
        # entrance before interpreting the next section. A fresh read of
        # section 5 alone could be the cave, not the oil-river corridor.
        section = s["section_signal"]
        if section in (3, 4, 5) and cx == 0 and last != f - 1:
            self.entrance = section
            self.spear_corridor = SpearCorridor() if section == 4 and armoured_spear(s["players"]) else None
            self.reserve_path = ReserveCorridor() if section == 4 and reserve_pair(s["players"]) else None
        spear_path = getattr(self, "spear_corridor", None) if weapon_id == "0x0262" else None
        reserve = getattr(self, "reserve_path", None) if weapon_id == "0x0262" else None
        late = ((weapon_id == "0x024D" or reserve or spear_path and spear_path.from_bridge)
                and getattr(self, "entrance", None) == 4
                and section in (4, 5))
        if late:
            section -= 1
        river = weapon_id in ("0x024C", "0x024D", "0x0262") and section in (3, 4)
        if ((not river and weapon_id != "0x024D") or s["players"][2].get("weapon_id_hint") != "0x0243"
                or any(p.get("open_panel") for p in s["players"].values())):
            return

        # The fire cave starts a section later than the oil river, still at the left camera stop.
        cave = section == 5 and 0 <= cx <= 192
        foes = {}
        # A soldier allocated on the bridge can survive a room transition
        # in the actor list. Track only units first seen off the far edge.
        old = getattr(self, "bridge", {}) if last == f-1 and river else {}
        self.bridge = {}
        for slot in range(28, 36):
            info, body = combat.get(slot, {}), motion.get(slot, {})
            if not info.get("hp"):
                continue
            role = info.get("role")
            if (river and (role in (48, 56, 59) or role == 58 and spear_path)
                    and info.get("form") == role and positioned(body)
                    and body["mode"] in (2, 8)
                    and not any(e.get("slot") == slot - 27 for e in (
                        *(s.get("enemies") or ()), *(s.get("edge_attacks") or ())))):
                key = (slot, role, info["hp"], body["mode"], body["world_x"],
                       body["world_y"], body["vertical_offset"])
                far = body["world_x"] - cx > 448
                # For the ice fan, require the handover from the bank or
                # an existing track. An unknown mid-room slot may be live.
                bank = weapon_id in ("0x024C", "0x0262") or section == 3 or cx == 0
                if (far and (bank or key in old)) or (key in old and f-old[key] >= 30):
                    if role == 58 and cx == 0 and far:
                        spear_path.from_bridge = True
                    self.bridge[key] = old.get(key, f)
                    continue
            if (cave and role == 66 and info.get("form") == role and positioned(body)
                    and body["mode"] == 2 and not body["vertical_offset"]
                    and body["world_x"] - cx > 2 * 448
                    and not any(e.get("slot") == slot - 27 for e in (
                        *(s.get("enemies") or ()), *(s.get("edge_attacks") or ())))):
                continue  # A waiting soldier two screens away must not suppress the first guard.
            if role not in (65, 71, 72) or role != info.get("form") or not positioned(body):
                return  # The crane's slot can appear before its boss banner.
            if body["mode"]:
                foes[slot] = (role, body["world_x"], body["world_y"], body["mode"], body["vertical_offset"])

        pins, weights = [], []
        for x, y, w, h, palette, _, sprite in s.get("sprites") or ():
            if palette == 20:
                if w == 16 and 0x79EE00 <= sprite < 0x79F160:
                    pins.append((x + cx + 8, y + cy + h, sprite))
                if w == 80 and 0x79E700 <= sprite < 0x79EE00:
                    weights.append((x + cx + 40, y + cy + h))
        if last != f - 1:
            fire = river and weapon_id in ("0x024C", "0x0262")
            self.seats = (_Seat(1, cave, fire), _Seat(2, cave, fire))
            self.spear_guard = None
            for seat in self.seats:
                seat.sword_team = weapon_id == "0x0262"
                seat.spear_path = spear_path
        self.last = f
        pair = [seat.act(f, section, cx, motion[35 + seat.i], foes, pins, weights)
                for seat in self.seats]
        if river and weapon_id == "0x0262":
            if reserve:
                answer = reserve.poll(f, s["players"], cx, motion[36], motion[37], foes, pins, pair[1][0])
                if answer:
                    return answer
            if spear_path:
                answer = spear_path.snake(f, cx, motion[36], motion[37], foes)
                if answer:
                    return answer
            if last != f - 1 or not hasattr(self, "sword_corridor"):
                self.sword_corridor = SwordCorridor()
            if not foes and section == 4 and combat[36]["hp"] <= 20 and 650 <= cx <= 1000:
                step = self.sword_corridor.spikes(f, motion[36], motion[37], pins)
                if step is not None:
                    return "下排地刺将升起，普通孔明用迎风掸尘穿过", step, pair[1][0]
            front = self.sword_corridor.front(f, s["players"], cx, motion[36], motion[37], foes)
            if front is not None:
                pair[0] = front
            if spear_path and spear_path.from_bridge and combat[36]["hp"] <= 32:
                ambush = spear_path.turn_back(f, cx, motion[36], motion[37], s["players"], foes)
                if ambush is not None:
                    pair[1] = ambush, "后方木桶正下落，血赵云出长枪阵"
                rear = self.sword_corridor.clear_rear(f, s["players"], cx, motion[36], motion[37], foes)
                if rear is not None:
                    pair[0] = rear, "两蛇落在后方，普通孔明回身落雷"
            if combat[37]["hp"] <= 12 and section == 4:
                sidestep = self.sword_corridor.barrels(f, s["players"], combat, motion, foes)
                if sidestep is not None:
                    pair[0] = sidestep, "第一只木桶展开，孔明后撤再跟进"
                if cx >= 1400:
                    strike = self.sword_corridor.finish_barrel(f, s["players"], combat, motion, foes)
                    if strike is not None:
                        pair[0] = strike, "最后一名木桶人倒地，孔明用落雷术收尾并留一气"
                back = self.sword_corridor.regroup(f, s["players"], cx, motion[36], motion[37], foes)
                if back is not None:
                    pair[1] = back, "两蛇在后，血赵云退回队友一侧避开落锤"
            if (combat[36]["hp"] <= 32 and (section == 4 or spear_path and spear_path.from_bridge)
                    or combat[37]["hp"] <= 12 and section == 3):
                bolt = self.sword_corridor.crossing(f, s["players"], cx, motion[36], motion[37], foes)
                if bolt is not None:
                    pair[0] = bolt, ("双蛇交错下落，普通孔明开八阵图" if self.sword_corridor.bolt[3] == "82B"
                                     else "双蛇交错下落，普通孔明用余气落雷")
            # The two falling snakes cross at different heights. Releasing
            # the second guard when only the first one passes causes poison.
            spear = motion[37]
            guard = getattr(self, "spear_guard", None)
            snakes = len(foes) == 2 and all(data[0] == 72 for data in foes.values())
            if (guard is None and snakes and 0 <= cx < 160 and 320 <= spear["world_x"] <= 380
                    and spear["mode"] == 2 and not spear["vertical_offset"]
                    and any(0 < x - spear["world_x"] <= 120 and abs(y - spear["world_y"]) <= 40
                            and -40 <= z < 0 for _, x, y, _, z in foes.values())):
                guard = self.spear_guard = f
            if (guard is not None and 0 <= f - guard < 66 and foes
                    and all(data[0] == 72 for data in foes.values()) and spear["mode"] not in (8, 9, 10, 11, 12)):
                return pair[0][1] + " / 血赵云持续格挡两条落蛇", pair[0][0], RIGHT | C
        if river and weapon_id == "0x024D":
            if last != f - 1 or not hasattr(self, "corridor"):
                self.corridor = _IceCorridor()
            if late and section == 3:
                if combat[36]["hp"] <= 12:
                    guard = self.corridor.front_guard(f, motion[36], motion[37], foes)
                    if guard:
                        return guard
                rear = self.corridor.guard_rear(f, motion[36], motion[37], foes)
                if rear:
                    return rear
            order = self.corridor.poll(f, section, motion[36], motion[37],
                                       foes, pins, weights, s["players"][1].get("gauge_full"))
            if order is not None:
                name, first, second = order
                if second is None:
                    return name + " / " + pair[1][1], first, pair[1][0]
                return order
        return " / ".join(action for _, action in pair), pair[0][0], pair[1][0]


    def cancel_fan(self, f, key):
        """An interrupted lightning input must not expose the tail of a suppressed move."""
        if self.last != f or not self.seats or not self.seats[0].move:
            return False
        seat = self.seats[0]
        at, code, side, _, _ = seat.move
        if code != "236A" or key != motion_key(code, side, f - at):
            return False
        seat.move, seat.ready = None, f + 6
        return True


class CraneCover:
    """Use the Taoist manual against the crane's escort when both enter together."""

    lotus = None

    # After the swordsman falls, a second window can open later. Do not
    # infer a hit from the manual being selected or a portrait disappearing.
    last_safe = since = target = throw = None

    def _sword_tiger(self, f, s, c, m, keys, busy):
        """Keep both close to the crane and save water for the next room."""
        two = (s.get("players") or {}).get(2)
        pick = getattr(self, "tiger", None)
        if self.done or busy or s.get("phase_byte") != 2 or s.get("chapter") != 6 or s.get("second_boss"):
            self.done = pick is not None
            return
        if pick is None:
            one = (s.get("players") or {}).get(1) or {}
            keep = (one.get("gauge_full") == 1 and (bag(one) or {}).get("0x0228") == 1
                    and (bag(two or {}) or {}).get("0x021B") == 1)
            limit = 500 if keep else 285
            if (not _pair(s, c, m) or s.get("pause_combat") or keys[1] & D
                    or s["players"][1].get("weapon_id_hint") != "0x0262"
                    or two.get("weapon_id_hint") != "0x0243" or (bag(two) or {}).get("0x0213") != 1
                    or one.get("gauge_full") != int(keep) or two.get("gauge_full") != 0
                    or any(not p.get("panel_closed") or p.get("open_panel") for p in (one, two))):
                return
            spear = m[37]
            target = [k for k in range(28, 36) if c.get(k, {}).get("role") == 44
                      and c[k].get("form") == 44 and 1 < (c[k].get("hp") or 0) <= limit
                      and positioned(m.get(k, {})) and m[k]["mode"] == 3
                      and m[k]["vertical_offset"] < -45
                      and abs(m[k]["world_x"]-spear["world_x"]) < 85
                      and abs(m[k]["world_y"]-spear["world_y"]) <= 25]
            if (len(target) != 1 or spear["mode"] != 2 or spear["vertical_offset"]
                    or c[37]["hp"] > 24 or any(c.get(k, {}).get("role") == 65 and c[k].get("hp")
                                              for k in range(28, 36))):
                return
            self.tiger_slot, self.save_bar = target[0], keep
            self.tiger = pick = _Seal(f, "0x0213", 1, once=True)
        elif f != self.last + 1:
            self.done = True
            return
        self.last = f
        foe = c.get(self.tiger_slot, {})
        if (not two or not positioned(m.get(37, {})) or c.get(37, {}).get("role") != 13
                or c[37].get("form") != 13 or not c[37].get("hp")):
            if f < pick.retry:
                return "等待血赵云的道具盘恢复", (keys[0], 0)
            self.done = True
            return
        if (pick.sent is None and (foe.get("role") != 44 or foe.get("form") != 44
                or not 1 < (foe.get("hp") or 0) <= (500 if self.save_bar else 285)
                or m[37]["mode"] != 2 or m[37]["vertical_offset"])):
            self.done = True
            return "取消白虎神器", (keys[0], C if two.get("open_panel") == "items" else 0)
        key = pick.poll(f, s, 2, two, m[37])
        self.done = pick.done
        return "血赵云用白虎神器迎击近身的左慈", (keys[0], key)

    def _sword_manual(self, f, s, c, m, keys, busy):
        """Save the last bar for the two rulers without spending the spear's water."""
        if (busy or s.get("chapter") != 6 or s.get("phase_byte") != 2 or s.get("second_boss")
                or self.tiger.sent is None or s.get("transition") or s.get("prompt")):
            return
        one = (s.get("players") or {}).get(1) or {}
        hero, foe = m.get(36, {}), c.get(self.tiger_slot, {})
        flying = m.get(self.tiger_slot, {})
        if not positioned(hero) or c.get(36, {}).get("role") != 5 or not c[36].get("hp"):
            return
        pick = getattr(self, "manual", None)
        target = (foe.get("role") == foe.get("form") == 44 and 1 < (foe.get("hp") or 0) <= 100)
        if pick is None:
            reserve = bag((s.get("players") or {}).get(2) or {})
            if (not target or not _pair(s, c, m) or s.get("pause_combat") or hero["mode"] != 2
                    or hero["vertical_offset"] or keys[0] & D or not positioned(flying)
                    or abs(flying["world_x"] - hero["world_x"]) > 350
                    or not one.get("panel_closed") or one.get("gauge_full") != 1
                    or one.get("weapon_id_hint") != "0x0262" or (bag(one) or {}).get("0x0228") != 1
                    or not reserve or reserve.get("0x0213") or reserve.get("0x021B") != 1):
                return
            self.manual = pick = _Seal(f, "0x0228", 1, once=True)
        elif pick.done or f != self.last + 1:
            pick.done = True
            return
        self.last = f
        if not target and pick.sent is None:
            pick.done = True
            return "左慈已退，收起道具盘", (C if one.get("open_panel") == "items" else 0, keys[1])
        return "留一格气给双王，普通孔明用道家密本", (pick.poll(f, s, 1, one, hero), keys[1])

    def _spear_cover(self, f, s, c, m, keys, busy):
        """Spend one naval order on a swordsman entering alongside the crane."""
        players = s.get("players") or {}
        two, spear = players.get(2), m.get(37, {})
        pick = getattr(self, "troops", None)
        if (busy or s.get("chapter") != 6 or s.get("chapter_signal") != 6
                or s.get("phase_byte") != 2 or s.get("section_signal") not in (4, 5)
                or any(s.get(k) for k in ("prompt", "position_suspended", "transition", "second_boss"))
                or any(c.get(k, {}).get("hp") for k in (38, 39)) or keys[1] & D
                or not positioned(spear) or c.get(37, {}).get("role") != 13
                or c[37].get("form") != 13 or not c[37].get("hp") or not c.get(36, {}).get("hp")):
            self.done = pick is not None
            return
        if pick is None:
            if (not _pair(s, c, m) or s.get("pause_combat") or any(
                    p.get("open_panel") or not p.get("panel_closed") for p in players.values())
                    or players[1].get("weapon_id_hint") != "0x0262" or two.get("weapon_id_hint") != "0x0243"
                    or not all(m[i]["mode"] == 2 and not m[i]["vertical_offset"]
                               and m[i]["world_y"] >= 225 for i in (36, 37))
                    or abs(spear["world_x"] - m[36]["world_x"]) > 80):
                return
            pair = {c[k]["role"]: k for k in range(28, 36)
                    if c.get(k, {}).get("hp") and c[k].get("role") == c[k].get("form")
                    and c[k].get("role") in (44, 65) and positioned(m.get(k, {}))
                    and m[k]["mode"] == 1 and 0 < m[k]["world_x"] - spear["world_x"] <= 140
                    and m[k]["world_y"] < spear["world_y"]}
            count = (bag(two) or {}).get("0x0223")
            if set(pair) != {44, 65} or m[pair[44]]["vertical_offset"] > -55 or not count:
                return
            self.targets = pair
            self.troops = pick = _Seal(f, "0x0223", count, once=True)
        elif self.last != f-1:
            self.done = True
            return
        self.last = f
        if not two:
            if pick.sent is not None or f < pick.retry:
                return "道具盘切换，等待血赵云的状态栏恢复", (keys[0], 0)
            self.done = True
            return
        if pick.sent is None and (two.get("open_panel") not in (None, "items")
                or spear["mode"] != 2 or spear["vertical_offset"]
                or any(not c.get(k, {}).get("hp") or c[k].get("role") != r or c[k].get("form") != r
                       for r, k in self.targets.items())):
            self.done = True
            if two.get("open_panel") == "items":
                return "刀兵退开，收起血赵云的道具盘", (keys[0], C)
            return
        key = pick.poll(f, s, 2, two, spear)
        self.done = pick.done
        return "左慈与刀兵同时进场，血赵云核对水兵策", (keys[0], key)

    def cover(self, f, s, c, m, keys, *, busy):
        if (busy or s.get("section_signal") != 5 or not _pair(s, c, m)
                or keys[0] & D or self.last_safe is not None and f != self.last_safe + 1):
            self.since = self.last_safe = None
            if self.throw:
                self.throw.done = True
            return
        self.last_safe = f
        fan, spear = m[36], m[37]
        one, two = s["players"][1], s["players"][2]
        if self.throw is None:
            crane = [k for k in range(28, 36) if c.get(k, {}).get("role") == 44
                     and c[k].get("form") == 44 and 1 < (c[k].get("hp") or 0) <= 320
                     and positioned(m.get(k, {}))]
            if (len(crane) != 1 or keys != (0, 0) or s.get("pause_combat")
                    or c[36]["hp"] > 8 or one.get("weapon_id_hint") != "0x024D"
                    or two.get("weapon_id_hint") != "0x0243"
                    or any(p.get("gauge_full") != 0 or not p.get("panel_closed") for p in (one, two))
                    or not all(t["mode"] == 2 and not t["vertical_offset"] for t in (fan, spear))
                    or any(c.get(k, {}).get("role") == 65 and c[k].get("hp") for k in range(28, 36))
                    or not (bag(two) or {}).get("0x022D")):
                self.since = None
                return
            slot = crane[0]
            bird = m[slot]
            if (bird["mode"] != 3 or bird["vertical_offset"] > -64
                    or not 35 < fan["world_x"]-bird["world_x"] < 100
                    or not 75 <= spear["world_x"]-fan["world_x"] <= 180
                    or not all(32 <= bird["world_y"]-p["world_y"] <= 65 for p in (fan, spear))):
                self.since = None
                return
            if self.since is None or self.target != slot:
                self.since, self.target = f, slot
            if f-self.since < 36:
                return
            self.throw = _Seal(f, "0x022D", bag(two)["0x022D"], once=True)
        if self.throw.done:
            return
        enemy = c.get(self.target, {})
        if (enemy.get("role") != 44 or enemy.get("form") != 44 or (enemy.get("hp") or 0) <= 1
                or not positioned(m.get(self.target, {})) or one.get("open_panel")
                or self.throw.sent is None and (spear["mode"] != 2 or spear["vertical_offset"])):
            self.throw.done = True
            if two.get("open_panel") == "items":
                return "飞鹤已离开，收起道具盘", (keys[0], C)
            return
        return "双人已脱离攻击线，血赵云用铁莲花掩护", (
            keys[0], self.throw.poll(f, s, 2, two, spear))

    def _crossing(self, f, s, c, m, keys):
        """Have the spear cover the flight past the pair, then check the actual aerial hit."""
        one, two = s["players"][1], s["players"][2]
        fan, spear = m[36], m[37]
        x, y = spear["world_x"], spear["world_y"]
        incoming = {c[k]["role"]: k for k in range(28, 36)
                    if c.get(k, {}).get("hp") and c[k].get("role") in (44, 65)
                    and c[k]["role"] == c[k].get("form") and positioned(m.get(k, {}))}
        if set(incoming) != {44, 65} or any(p.get("open_panel") for p in (one, two)):
            return
        crane, sword = (m[incoming[r]] for r in (44, 65))
        if self.lotus is None:
            if (0 < c[36]["hp"] <= 12 and one.get("panel_closed") and two.get("panel_closed")
                    and not s.get("pause_combat") and not any(k & (B | C | D) for k in keys)
                    and (bag(one) or {}).get("0x0228") == 1 and (bag(two) or {}).get("0x021B")
                    and all(t["mode"] == 2 and not t["vertical_offset"] for t in (fan, spear))
                    and crane["mode"] == 3 and crane["vertical_offset"] <= -70
                    and 205 <= fan["world_x"]-crane["world_x"] <= 360
                    and sword["mode"] == 1 and -2 <= sword["vertical_offset"] <= 0
                    and 0 < sword["world_x"]-fan["world_x"] < 60
                    and 20 <= fan["world_y"]-sword["world_y"] < 60
                    and y >= 224 and abs(fan["world_x"]-x) <= 40):
                self.targets = incoming
                self.wheel = _Seal(f, "0x0228", 1, once=True)
                return "飞鹤在后、刀兵快落地，普通孔明用道家密本掩护", (
                    self.wheel.poll(f, s, 1, one, fan), keys[1])
            count = (bag(two) or {}).get("0x022D")
            if (not count or two.get("hud_item_id") != "0x022D" or s.get("pause_combat")
                    or not all(b["mode"] == 2 and not b["vertical_offset"]
                               and b["world_y"] >= 228 for b in (fan, spear))
                    or abs(x-fan["world_x"]) > 65 or not two.get("panel_closed")
                    or crane["mode"] != 1 or sword["mode"] != 1 or crane["vertical_offset"] > -60
                    or not 0 < sword["world_x"]-x < 130 or not 15 < y-crane["world_y"] < 70):
                return
            if x < crane["world_x"]:
                if crane["vertical_offset"] <= -85 and crane["world_x"]-x < 90:
                    return "飞鹤还在前方，普通孔明守住下路", (0, keys[1])
                return
            if x - crane["world_x"] > 34:
                return
            self.crane_hp = c[incoming[44]]["hp"]
            self.lotus, self.targets = _Seal(f, "0x022D", count, once=True), incoming
        if incoming != self.targets:
            return
        if not self.lotus.done:
            key = self.lotus.poll(f, s, 2, two, spear)
            return "飞鹤越过枪位，血赵云向刀兵投铁莲花", (keys[0], key)
        if (self.lotus.sent is not None and 0 < f-self.lotus.sent <= 450
                and 1 < c[incoming[44]]["hp"] < self.crane_hp
                and (stock := bag(two)) is not None and stock.get("0x022D", 0) < self.lotus.count
                and two.get("gauge_full") == 0 and spear["mode"] == 6
                and -100 <= spear["vertical_offset"] <= -52
                and crane["mode"] == 8 and crane["vertical_offset"] < -48
                and 0 < crane["world_x"]-x < 120 and 0 < fan["world_x"]-crane["world_x"] < 170
                and fan["mode"] == 2 and not fan["vertical_offset"]
                and sword["mode"] == 3 and abs(sword["world_y"]-fan["world_y"]) <= 22
                and one.get("panel_closed") and not s.get("pause_combat")
                and (bag(one) or {}).get("0x0228") == 1):
            # The spear may finish the swordsman while the item panel opens.
            # This follow-up targets the wounded crane, never a recycled slot.
            self.targets = {44: incoming[44]}
            self.wheel = _Seal(f, "0x0228", 1, once=True)
            return "左慈空中受击，普通孔明用道家密本追击", (self.wheel.poll(f, s, 1, one, fan), keys[1])

    def __init__(self):
        self.wheel = self.last = self.targets = None
        self.done = False

    def poll(self, f, s, c, m, keys, *, busy=False):
        if getattr(self, "ward", None) is not None or reserve_pair(s.get("players") or {}):
            if not hasattr(self, "ward"):
                self.ward = CraneWard()
            order = self.ward.poll(f, s, c, m, keys, busy=busy, valid=_pair(s, c, m))
            if order is not None:
                return order
        if (getattr(self, "supplies", None) is not None or sword_pair(s.get("players") or {})):
            if not hasattr(self, "supplies"):
                self.supplies = CraneSupplies()
            order = self.supplies.poll(f, s, c, m, keys, busy)
            if order is not None:
                return order
        if self.done:
            if getattr(self, "save_bar", False):
                return self._sword_manual(f, s, c, m, keys, busy)
            if self.wheel and self.wheel.sent is not None:
                return self.cover(f, s, c, m, keys, busy=busy)
            return
        if (getattr(self, "reserve", False) or (s.get("phase_byte") == 2 and sword_reserve(s, c)
                and any(c.get(k, {}).get("role") == 44 and c[k].get("hp") for k in range(28, 36)))):
            self.reserve = True
            return self._sword_tiger(f, s, c, m, keys, busy)
        if (getattr(self, "troops", None) is not None
                or ((s.get("players") or {}).get(1) or {}).get("weapon_id_hint") == "0x0262"):
            return self._spear_cover(f, s, c, m, keys, busy)
        # A flashing spear portrait can vanish for one sample while C
        # is still being released. Do not turn a blank HUD into a new input.
        if (self.wheel and not busy and self.last == f - 1 and f < self.wheel.retry
                and getattr(self, "blind", None) != f - 1
                and set(s.get("players", {})) == {1} and s.get("chapter_signal") == 6
                and s.get("phase_byte") == 2 and s.get("section_signal") in (4, 5)
                and not s.get("transition") and not s.get("prompt") and not s.get("position_suspended")
                and c.get(37, {}).get("hp") and c[37].get("role") == c[37].get("form") == 13):
            self.last = self.blind = f
            return "道具盘切换，等血赵云状态栏恢复", (0, 0)
        if (busy or s.get("phase_byte") != 2 or s.get("section_signal") not in (4, 5)
                or not _pair(s, c, m) or keys[1] & D
                or self.wheel and self.last != f - 1):
            self.done = self.wheel is not None
            return
        self.last = f
        one, two = s["players"][1], s["players"][2]
        fan, spear = m[36], m[37]
        if (one.get("weapon_id_hint") != "0x024D" or two.get("weapon_id_hint") != "0x0243"
                or two.get("open_panel")):
            self.done = self.wheel is not None
            return
        if self.wheel is None:
            if s.get("section_signal") == 5:
                return self._crossing(f, s, c, m, keys)
            if (s.get("pause_combat")
                    or any(p.get("open_panel") or not p.get("panel_closed") for p in (one, two))
                    or not all(b["mode"] == 2 and not b["vertical_offset"]
                               and b["world_y"] >= 228 for b in (fan, spear))
                    or abs(fan["world_x"] - spear["world_x"]) > 72):
                return
            incoming = {c[k]["role"]: k for k in range(28, 36)
                        if c.get(k, {}).get("hp") and c[k].get("role") in (44, 65)
                        and c[k]["role"] == c[k].get("form") and positioned(m.get(k, {}))
                        and m[k]["mode"] == 1 and 0 < m[k]["world_x"] - fan["world_x"] <= 144
                        and m[k]["world_y"] < fan["world_y"]}
            if (set(incoming) != {44, 65} or m[incoming[44]]["vertical_offset"] > -55
                    or (bag(one) or {}).get("0x0228") != 1):
                return
            self.targets = incoming
            self.wheel = _Seal(f, "0x0228", 1, once=True)
        wheel = self.wheel
        if wheel.sent is None and (fan["mode"] != 2 or fan["vertical_offset"]
                or any(not c.get(k, {}).get("hp") or c[k].get("role") != role
                       or c[k].get("form") != role for role, k in self.targets.items())):
            self.done = True
            if wheel.tries and one.get("open_panel") == "items":
                return "鹤与刀兵阵形已变，收盘", (C, keys[1])
            return
        key = wheel.poll(f, s, 1, one, fan)
        self.done = wheel.done
        return "普通孔明核对道家密本，血赵云追鹤", (key, keys[1])


class TombLotus:
    """Cover the rear with one confirmed throw from the partner who has a lotus."""

    def _rear(self, f, s, c, m, keys, cx):
        """Keep a wounded fan safe when the last snake follows along the floor."""
        p, q = s["players"][1], s["players"][2]
        fan, spear = m[36], m[37]
        x, y = spear["world_x"], spear["world_y"]
        threats = {k: m[k] for k in range(28, 36) if c.get(k, {}).get("hp")
                   and c[k].get("role") == c[k].get("form") == 72 and positioned(m.get(k, {}))
                   and m[k]["mode"] == 2 and not m[k]["vertical_offset"]
                   and 0 <= x-m[k]["world_x"] <= 266 and abs(y-m[k]["world_y"]) <= 24}
        if self.wheel is None:
            if (s.get("pause_combat") or len(threats) != 1 or not 120 <= cx < 182
                    or not 0 < c[36]["hp"] <= 10 or y < 246
                    or not 24 <= x-fan["world_x"] <= 80 or abs(y-fan["world_y"]) > 32
                    or any(b["mode"] != 2 or b["vertical_offset"] for b in (fan, spear))
                    or any(not u.get("panel_closed") or u.get("open_panel") for u in (p, q))
                    or (bag(q) or {}).get("0x022D") != 1):
                return
            slot, target = next(iter(threats.items()))
            if not 200 <= x-target["world_x"] <= 260 or target["world_x"] < cx:
                return
            self.snake = slot
            self.wheel = _Seal(f, "0x022D", 1, once=True)
        if self.wheel.sent is None and (
                getattr(self, "snake", None) not in threats or spear["mode"] != 2
                or spear["vertical_offset"] or p.get("open_panel")):
            self.done = True
            if self.wheel.tries and q.get("open_panel") == "items":
                return "后方的蛇已离开，血赵云收盘", (keys[0], C)
            return
        key = self.wheel.poll(f, s, 2, q, spear)
        self.done = self.wheel.done
        return "蛇沿下路回追，血赵云用铁莲花护住残血孔明", (keys[0], key)


    def __init__(self):
        self.wheel = self.last = None
        self.done = False

    def poll(self, f, s, c, m, keys, *, busy=False):
        if self.done:
            return
        if (busy or s.get("phase_byte") != 2 or s.get("section_signal") != 4 or s.get("boss")
                or s.get("second_boss") or not _pair(s, c, m) or any(k & D for k in keys)
                or self.wheel and self.last != f - 1):
            self.done = bool(self.wheel)
            return
        self.last = f
        one, two = s["players"][1], s["players"][2]
        fan, spear = m[36], m[37]
        cx = (s.get("camera") or {}).get("x")
        if (one.get("weapon_id_hint") == "0x024D" and two.get("weapon_id_hint") == "0x0243"
                and type(cx) is int and (self.wheel is None or hasattr(self, "snake"))):
            return self._rear(f, s, c, m, keys, cx)
        if (one.get("weapon_id_hint") != "0x024C" or two.get("weapon_id_hint") != "0x0243"
                or two.get("open_panel") or type(cx) is not int or hasattr(self, "snake")):
            self.done = bool(self.wheel)
            return
        alive = [m[k] for k in range(28, 36) if c.get(k, {}).get("hp")
                 and c[k].get("role") == c[k].get("form") == 72 and positioned(m.get(k, {}))
                 and m[k]["mode"] in (1, 2, 3, 6) and 0 <= m[k]["world_x"] - cx <= 448
                 and -40 <= m[k]["vertical_offset"] <= 0
                 and -24 <= m[k]["world_x"] - fan["world_x"] <= 188
                 and abs(m[k]["world_y"] - fan["world_y"]) <= 32]
        if self.wheel is None:
            if (not 182 <= cx <= 195 or not one.get("panel_closed") or one.get("open_panel")
                    or s.get("pause_combat") or fan["mode"] != 2 or fan["vertical_offset"]
                    or not 0 < spear["world_x"] - fan["world_x"] <= 120
                    or not any(0 < e["world_x"] - fan["world_x"] <= 188
                               and abs(e["world_y"] - fan["world_y"]) <= 27
                               and not e["vertical_offset"] for e in alive)):
                return
            count = (bag(one) or {}).get("0x022D")
            if not count:
                return
            self.wheel = _Seal(f, "0x022D", count, once=True)
        if self.wheel.sent is None and (not alive or fan["mode"] != 2 or fan["vertical_offset"]):
            self.done = True
            if self.wheel.tries and one.get("open_panel") == "items":
                return "古墓蛇群已散，孔明收起道具盘", (C, keys[1])
            return
        key = self.wheel.poll(f, s, 1, one, fan)
        self.done = self.wheel.done
        return "第二批蛇逼近，孔明核对铁莲花，血赵云在前迎挡", (key, keys[1])


class _Seat:
    def __init__(self, i, cave=False, fan=False):
        self.cave, self.fan = cave, fan
        self.i = i
        self.guard = self.move = self.wait = self.jump = None
        self.heavy = False
        self.tip = None
        self.ready = self.block = self.plant = 0

    def act(self, f, section, cx, me, foes, pins, weights):
        x, y = me["world_x"], me["world_y"]
        mode, height = me["mode"], me["vertical_offset"]
        if self.move:
            at, code, side, slot, name = self.move
            key = motion_key(code, side, f - at)
            if key is not None and slot in foes and mode not in (8, 9, 10, 11, 12):
                return key, name
            self.move = None
            self.ready = f + 6
        if self.jump is not None:
            age = f - self.jump
            if mode not in (8, 9, 10) and age < 90 and (age <= 20 or height):
                return RIGHT | (B if age < 3 else 0), "前跃避险"
            self.jump = None
        if mode != 2 or height:
            return 0, "等落地或收招"
        # The next weights enter from the right while snakes can still be behind us.
        if (0 if self.cave else 182) <= cx <= 195:
            if any(-15 <= tx - x <= 105 and abs(ty - y) <= 29 for tx, ty in weights):
                self.heavy = True
                return RIGHT | C, "格挡落锤"
            if self.heavy:
                self.heavy = False
                self.block = f + 25
                self.plant = f + 16
                return 0, "松开格挡"
        if not foes:
            return self.cross(f, section, cx, x, y, pins)

        def cost(slot):
            _, tx, ty, state, z = foes[slot]
            return abs(tx - x) + 3 * abs(ty - y) + (85 if z < -55 else 0) - (34 if state == 3 else 0)

        slot = min(foes, key=cost)
        role, tx, ty, state, z = foes[slot]
        dx, dy = abs(tx - x), abs(ty - y)
        side = RIGHT if tx >= x else LEFT
        if role in (71, 72):
            # At the first drop, Kongming can still be recovering behind the guard line.
            if role == 72 and cx < 75 and tx - x >= 96 and dy <= 28 and -30 <= z < 0 and self.i == 1:
                self.jump = f
                return RIGHT | B, "错开落锤"
            if self.guard:
                at, facing, target = self.guard
                other = foes.get(target)
                if (f - at < 34 and other and abs(other[1] - x) < 182 and abs(other[2] - y) < 56):
                    return facing | C, "格挡落下的蛇"
                self.guard = None
                self.block = f + 9
                return 0, "松开格挡"
            if role == 72 and dx < 118 and z >= -30:
                if dy <= 32 and f >= self.block:
                    self.guard = f, side, slot
                    return side | C, "格挡落下的蛇"
                # Holding the same direction after the hammer can turn A into
                # a dash past the snake. Release the direction to plant the spear.
                if self.i == 2 and f < self.plant and dy < 35 and dx <= 90 and f >= self.ready:
                    return A, "挡锤后松方向，站定刺蛇"
                if dy < 30 and f >= self.ready:
                    self.ready = f + 11
                    return side | A, "格挡后普通攻击"
            if z < -45:
                return RIGHT, "避开落点"
            if cx < 180:
                return RIGHT | (DOWN if cx > 86 else 0), "向下分线"
            if z < 0:
                return RIGHT | (DOWN if y < 240 else 0), "避开落点"
        if role == 65 and y < 233 and dy > 33 and dx > 165:
            return RIGHT | DOWN, "从下路接近"
        if dy > 23:
            return (UP if ty < y else DOWN) | (side if dx > 86 else 0), "对线"
        if dx > (185 if self.i == 1 else 112):
            return side, "追击"
        if f < self.ready:
            return 0, "等收招"
        code, name = ("236A", "普通孔明迎风掸尘") if self.i == 1 else ("28A", "血赵云大鹏展翅")
        self.move = f, code, side, slot, name
        return motion_key(code, side, 0), name

    def cross(self, f, section, cx, x, y, pins):
        low = self.cave and section == 5
        if self.i == 1 and getattr(self, "spear_path", None):
            dash = self.spear_path.pins(f, cx, x, y, pins)
            if dash:
                return dash
        if (getattr(self, "sword_team", False) and y >= 232
                and any(15 <= u - x <= 88 and abs(v - y) <= 12 for u, v, _ in pins)):
            # Both runners carry forward momentum. At the last marker it
            # is already too late to stop by releasing the direction.
            self.jump = f
            return RIGHT | B, "从下路提前越过地刺"
        spike = max((tip for tx, ty, tip in pins if 26 <= tx - x <= 55 and abs(ty - y) <= 12), default=None)
        if spike is not None:
            # The last pin can enter the right edge already extended. A
            # runner at the bottom cannot stop in time by releasing RIGHT.
            if (self.fan and section in (3, 4) and y >= 235 and x - cx >= 385
                    and any(26 <= tx - x <= 40 and abs(ty - y) <= 12 and tip == 0x79EF1C
                            for tx, ty, tip in pins)):
                self.wait = None
                self.jump = f
                return RIGHT | B, "下路地刺已伸出，单独起跳越过"
            if self.wait is None:
                self.wait = f
            age = f - self.wait
            # The same drawing appears on both strokes. In the earlier corridor
            # cross only as the fully raised spike starts to retract.
            falling = spike == 0x79EF90 and self.tip == (f - 1, 0x79EF1C)
            self.tip = f, spike
            safe = falling if section in (3, 4) or low else spike == 0x79EF1C
            if age < 43 or (age < 60 and not safe):
                return 0, "等地刺回落"
            self.wait = None
            self.jump = f
            return RIGHT | B, "越过地刺"
        # After passing the weights, the cave pair only needs the spike on its own lane.
        if section in (3, 4) or (low and cx <= 192):
            if cx < 75:
                return RIGHT, "进入古墓"
            if y < (239 if low else 244):
                return RIGHT | DOWN, "贴下路"
            ahead = [tip for tx, ty, tip in pins if 8 <= tx - x <= 62 and abs(ty - y) <= 30]
            if ahead:
                if self.wait is None:
                    self.wait = f
                if f - self.wait < 240 and min(ahead) < 0x79F000:
                    return 0, "等地刺回落"
        if cx > 1360 and y > 244:
            return RIGHT | UP, "沿下路避开陷阱"
        return RIGHT, "沿古墓通道前进"


def _swords(s, c, m):
    foes = {}
    for slot in range(28, 36):
        unit, body = c.get(slot, {}), m.get(slot, {})
        if not unit.get("hp"):
            continue
        if not positioned(body) or unit.get("role") != unit.get("form"):
            return
        if (unit.get("role") == 56 and body["mode"] == 8 and
                not any(e.get("slot") == slot - 27 for e in (
                    *(s.get("enemies") or ()), *(s.get("edge_attacks") or ())))):
            continue  # Bridge unit still allocated, no on-screen actor or attack.
        if unit.get("role") != 65 or body["mode"] not in (1, 2, 3, 6, 8):
            return
        foes[slot] = body
    return foes


def _strike(one, two, foes):
    x, y = one["world_x"], one["world_y"]
    return (len(foes) == 2 and one["mode"] == 2 and not one["vertical_offset"]
            and two["mode"] in (2, 3, 6)
            and 0 < two["world_x"] - x <= 165 and abs(two["world_y"] - y) <= 44
            and all(b["mode"] in (2, 3) and not b["vertical_offset"]
                    and 0 < b["world_x"] - x <= 280 and abs(b["world_y"] - y) <= 44
                    for b in foes.values())
            and any(b["world_x"] - x <= 160 and abs(b["world_x"] - two["world_x"]) <= 96
                    and abs(b["world_y"] - two["world_y"]) <= 32 for b in foes.values()))


class TombSwords:
    def _smoke(self, f, s, c, m, keys):
        # Both swordsmen have been knocked back but can stand up on
        # opposite sides of the wounded fan. Cover the first recovery.
        fan, spear = m[36], m[37]
        p, q = s["players"][1], s["players"][2]
        if (q.get("weapon_id_hint") != "0x0243" or p.get("open_panel") or q.get("open_panel")
                or not 0 < c[36]["hp"] <= 10 or any(key & (B | C | D) for key in keys)):
            return
        if getattr(self, "smoke", None) is None:
            x, y = fan["world_x"], fan["world_y"]
            if (fan["mode"] not in (3, 6) or fan["vertical_offset"] or spear["mode"] != 2
                    or spear["vertical_offset"] or not 60 <= spear["world_x"]-x <= 165
                    or abs(y-spear["world_y"]) > 20 or not q.get("panel_closed")
                    or q.get("hud_item_id") != "0x022C"):
                return
            foes = [m[k] for k in range(28, 36) if c.get(k, {}).get("hp")
                    and c[k].get("role") == c[k].get("form") == 65 and positioned(m.get(k, {}))
                    and m[k]["mode"] == 8 and abs(m[k]["vertical_offset"]) < 24
                    and abs(m[k]["world_x"] - x) < 95 and 0 <= y-m[k]["world_y"] <= 64]
            stock = (bag(q) or {}).get("0x022C")
            if (len(foes) != 2 or not stock or not any(abs(b["world_x"]-x) <= 24 for b in foes)
                    or not item_ready(s, 2, "0x022C", stock)):
                return
            self.smoke = _Seal(f, "0x022C", stock, once=True)
        key = self.smoke.poll(f, s, 2, q, spear)
        self.done = self.smoke.done
        return "两名刀兵同时受击，血赵云向普通孔明身边投烟雾弹", (keys[0], key)

    def __init__(self):
        self.last = self.bolt = self.drop = self.landed = None
        self.done = self.spent = False
        self.moves, self.ready = {}, {}

    def poll(self, f, s, c, m, keys, *, busy=False):
        if self.done:
            return
        section = s.get("section_signal")
        if (busy or s.get("phase_byte") != 2 or section not in (3, 4) or s.get("boss")
                or s.get("second_boss") or s.get("pause_combat") or any(k & D for k in keys)
                or not _pair(s, c, m) or self.bolt is not None and self.last != f - 1):
            self.done = self.bolt is not None
            return
        self.last = f
        if section == 4 and s["players"][1].get("weapon_id_hint") == "0x024D":
            return self._smoke(f, s, c, m, keys)
        for seat, code in ((1, "0x024C"), (2, "0x0243")):
            p = s["players"][seat]
            if p.get("weapon_id_hint") != code or not p.get("panel_closed") or p.get("open_panel"):
                self.done = self.bolt is not None
                return
        one, two = m[36], m[37]
        foes = _swords(s, c, m)
        if section == 3 and self.drop is None:
            gauge = s["players"][1].get("gauge_full")
            if self.bolt is None:
                if (not foes or not _strike(one, two, foes) or type(gauge) is not int
                        or not 2 <= gauge <= 5 or two["mode"] != 2 or two["vertical_offset"]):
                    return
                self.bolt = f, gauge, set(foes)
            at, before, targets = self.bolt
            age = f - at
            if age >= 8:
                if age <= 30 and type(gauge) is int and gauge == before - 1:
                    self.spent = True
                return
            if (not foes or set(foes) != targets or one["mode"] in (8, 9, 10, 11, 12)
                    or age <= 4 and (not _strike(one, two, foes) or gauge != before)):
                self.done = True
                return
            return "双刀兵逼近，普通孔明落雷术留一气，血赵云迎击", (motion_key("46B", RIGHT, age), keys[1])

        # Only the pair that took the preceding corridor handles the rear ambush.
        if section != 4 or not self.spent or not foes or len(foes) > 2:
            self.done = self.drop is not None
            return
        if self.drop is None:
            if (len(foes) != 2 or any(b["mode"] != 2 or b["vertical_offset"] for b in (one, two))
                    or not all(b["mode"] == 1 and b["vertical_offset"] < -80
                               and 0 < min(one["world_x"], two["world_x"]) - b["world_x"] <= 260
                               and 0 < min(one["world_y"], two["world_y"]) - b["world_y"] <= 78
                               for b in foes.values())):
                return
            self.drop = f, set(foes)
        at, targets = self.drop
        if (f - at > 750 or not targets.issuperset(foes)
                or self.landed is None and f - at > 45):
            self.done = True
            return
        if self.landed is None:
            if all(b["vertical_offset"] < -28 for b in foes.values()):
                if any(b["mode"] != 2 or b["vertical_offset"] for b in (one, two)):
                    self.done = True
                    return
                return "后方双刀兵尚在高空，两人先向下避开落点", (DOWN, DOWN)
            self.landed = f
        return "刀兵将落，普通孔明迎风掸尘和血赵云大鹏展翅各自追击", tuple(
            self._pad(f, seat, m[35 + seat], foes) for seat in (1, 2))

    def _pad(self, f, seat, me, foes):
        if seat in self.moves:
            at, cmd, side, target = self.moves[seat]
            key = motion_key(cmd, side, f - at)
            if key is not None and target in foes and me["mode"] not in (8, 9, 10, 11, 12):
                return key
            del self.moves[seat]
            self.ready[seat] = f + 3
        if me["mode"] != 2 or me["vertical_offset"] or f < self.ready.get(seat, 0):
            return 0
        x, y = me["world_x"], me["world_y"]
        slot = min(foes, key=lambda k: abs(foes[k]["world_x"] - x) + 2 * abs(foes[k]["world_y"] - y))
        dx, dy = foes[slot]["world_x"] - x, foes[slot]["world_y"] - y
        side, lane = (LEFT if dx < 0 else RIGHT), (UP if dy < 0 else DOWN)
        if ((f == self.landed and -130 <= dx < 0 and abs(dy) <= 55)
                or (abs(dx) <= (165 if seat == 1 else 123) and abs(dy) <= 25)):
            cmd = "236A" if seat == 1 else "28A"
            self.moves[seat] = f, cmd, side, slot
            return motion_key(cmd, side, 0)
        return (side if abs(dx) > 75 else 0) | (lane if abs(dy) > 10 else 0)
