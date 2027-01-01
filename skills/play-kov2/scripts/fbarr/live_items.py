"""Per-seat decisions for visible loot and the chapter-one powder sites."""
if __package__:
    from . import live_duo_armor as armor, live_weapon_policy as weapons
    from .agent_game import VECTOR
    from .kov2_state import FIRE_POINTS, item_ready
    from .pgm import A, C, D, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
    import live_duo_armor as armor
    import live_weapon_policy as weapons
    from agent_game import VECTOR
    from kov2_state import FIRE_POINTS, item_ready
    from pgm import A, C, D, DOWN, LEFT, RIGHT, UP
    from reactions import face_left

FIRE, WATER = "0x022B", "0x021B"
HERB = "0x021E"
XIAHOU_SEAL = "0x0230"
CAO_REN_SEAL = "0x023A"
# Keep weapons and key recruits with their intended user. Never throw away an
# item, change equipment via the menu, or assume an unidentified item is food.
OWNERS = {"0x0243": 2, "0x025C": 2, "0x023F": 2, "0x0262": 1, "0x0261": 1,
          "0x024D": 1, "0x022E": 1, XIAHOU_SEAL: 1, "0x0231": 2, CAO_REN_SEAL: 1}


def distance(p, obj):
    return abs(obj["center_x"] - p["center_x"]) + 3 * abs(obj["lane_y"] - p["lane_y"])


def go(p, x, y, radius=13, margin=7):
    dx, dy = x - p["center_x"], y - p["lane_y"]
    horizontal = 0 if abs(dx) <= radius else RIGHT if dx > 0 else LEFT
    vertical = 0 if abs(dy) <= margin else DOWN if dy > 0 else UP
    return horizontal | vertical


def quantity(p, code):
    return sum(item["count"] for item in p["item_candidates"] if item["id"] == code)


def capacity(p, code):
    items = p["item_candidates"]
    slots = p.get("inventory_slot_count", len(items))
    if slots is None or slots != len(items) + len(p.get("spent_seals", ())):
        return False
    if slots == 7 and p.get("weapon_id_hint") == "0x0262" and code not in (WATER, CAO_REN_SEAL):
        # Keep the freed fan slot for recovery. Count it before matching:
        # another hero may already carry a partial stack of this item.
        return bool(quantity(p, code))
    return slots < 8 or bool(quantity(p, code))


def weapon_room(p, code, *, first=False):
    """Check before approaching a drop. capacity() also reads receipts after a pickup."""
    if not weapons.may_seek(p) or not capacity(p, code):
        return False
    hero, hand = p.get("character_id"), p.get("weapon_id_hint")
    # The starting weapon ID can first appear on the pickup frame. Only
    # designated first upgrades get this exception. A swap still needs the ID.
    if first and hand is None:
        return weapons.rank(hero, code) > 1
    return weapons.prefer(hero, hand, code)


def allocate(players, drops, threats, *, powder=False):
    """Match each visible drop at most once. Only eligible seats are supplied."""
    # The seal, water troops and food can land one pickup apart. Leave the
    # first approach to Kongming before either seat spends a slot on a scroll.
    seal = next((d for d in drops if d.get("item_id") == CAO_REN_SEAL
                 and d.get("center_x") is not None and d.get("lane_y") is not None), None)
    if seal and 1 in players and capacity(players[1], CAO_REN_SEAL):
        return {1: seal}
    free = dict(players)
    result = {}
    def priority(d):
        code = d.get("item_id")
        mission = code != WATER, code != FIRE
        food = not d.get("observed_heal_pixels")
        # At Bowangpo collect ammunition for the four powder sites.
        return (code != XIAHOU_SEAL, mission, food, not code) if powder else (
            code != XIAHOU_SEAL, food, mission, not code)

    for obj in sorted(drops, key=priority):
        if not free or obj.get("center_x") is None or obj.get("lane_y") is None:
            continue
        code, kind = obj.get("item_id"), obj.get("kind")
        candidates = list(free)
        if obj.get("observed_heal_pixels"):
            hurt = [i for i in free if free[i].get("hp_width") and free[i]["hp_pixels"] < free[i]["hp_width"]]
            if not hurt:
                continue
            candidates = [min(hurt, key=lambda i: (free[i]["hp_pixels"],
                                                    free[i]["hp_pixels"] / free[i]["hp_width"],
                                                    distance(free[i], obj)))]
        elif code and kind in ("inventory", "weapon"):
            candidates = [i for i in free if capacity(free[i], code)]
            if kind == "weapon" and code not in OWNERS:
                continue
            if weapons.is_weapon(code):
                candidates = [i for i in candidates if weapon_room(free[i], code)]
            if code == WATER:
                candidates = [i for i in candidates if not quantity(free[i], WATER)]
                if 2 in candidates:
                    candidates = [2]
            elif code in OWNERS:
                candidates = [i for i in candidates if i == OWNERS[code]]
            elif code == FIRE and candidates:
                fewest = min(quantity(free[i], FIRE) for i in candidates)
                candidates = [i for i in candidates if quantity(free[i], FIRE) == fewest]
        elif kind != "score" or threats or not 12 <= obj["center_x"] <= 436:
            continue
        if candidates:
            i = min(candidates, key=lambda i: (distance(free[i], obj), i))
            result[i] = obj
            del free[i]
    return result


def pickup(p, obj, tick):
    if obj.get("item_id") == CAO_REN_SEAL:
        return go(p, obj["center_x"], obj["lane_y"], 5, 4) or (A if tick % 2 else 0)
    return go(p, obj["center_x"], obj["lane_y"]) or (A if tick % 2 else 0)


class ArmorPickup:
    """One managed seat at a time, after confirmed clearance of a story fight."""

    def __init__(self):
        self.last = self.room = self.at_feet = self.pending = self.receipt = None
        self.remnants = self.quiet_at = None
        self.pursuit = {}
        self.expired = set()

    @staticmethod
    def _writ_needed(s):
        for player in s.get("players", {}).values():
            rows = player.get("item_candidates") or ()
            if (player.get("spent_seals") or player.get("inventory_slot_count") != len(rows)
                    or any(not isinstance(row.get("id"), str) or not row["id"]
                           or "0x022E" <= row["id"] <= "0x023B" for row in rows)
                    or {row.get("slot") for row in rows} != set(range(1, len(rows)+1))):
                return True
        return False

    @staticmethod
    def _clear(s, combat):
        if (s.get("chapter") not in range(1, 7)
                or any(s.get(key) for key in ("prompt", "transition", "position_suspended", "horse_race",
                        "pause_combat", "edge_attacks", "hit_lanes", "exit_hint", "chests", "road_carts",
                        "refuge_cart", "fire_cave", "wei_ship", "wu_ship"))
                or (s.get("well") or {}).get("entry_arrow") or (s.get("dam") or {}).get("stage", 3) < 3
                or any(not d.get("burning") for d in s.get("fire_sites", ()))
                or any(p.get("open_panel") for p in s.get("players", {}).values())
                or type(s.get("timer_hint")) is int and s["timer_hint"] <= 3):
            return False
        # A boss name can linger at zero, and can also blink out while the
        # boss is still alive. Never take a missing sprite as a kill.
        for e in (s.get("boss"), s.get("second_boss"), *s.get("enemies", ())):
            if not e:
                continue
            slot = e.get("slot")
            if (type(slot) is not int or not 1 <= slot <= 8 or combat.get(slot+27, {}).get("hp") != 0
                    or e.get("hp_pixels")):
                return False
        # A has no item selector. Do not strand a shared order, a weapon, a
        # route item or a heal, or blindly press A in an overlapping pile.
        for obj in s.get("drops", ()):
            if obj.get("kind") in ("score", "equipment") and not obj.get("observed_heal_pixels"):
                continue
            if obj.get("kind") == "seal_refill" and not ArmorPickup._writ_needed(s):
                continue
            if (obj.get("kind") != "inventory" or obj.get("observed_heal_pixels")
                    or obj.get("item_id") not in ("0x0223", "0x022A", "0x022C", "0x022D")):
                return False
        return True

    def _no_attackers(self, f, combat, motion, cx):
        # Cao Ren can remain at one HP far above the playfield, with an
        # old lancer standing offscreen. Wait for repeated stationary reads.
        previous, self.remnants = self.remnants, None
        rows = []
        for k in range(28, 36):
            actor, b = combat.get(k, {}), motion.get(k, {})
            role, hp = actor.get("role"), actor.get("hp")
            if not hp:
                continue
            x, y, mode, z = (b.get(key) for key in ("world_x", "world_y", "mode", "vertical_offset"))
            if any(type(v) is not int for v in (x, y, mode, z)):
                return False
            retired = role == 26 and hp == 1 and mode == 1 and z <= -180
            outside = x < cx-30 or x >= cx+478
            beyond = role in (48, 53) and mode == 2 and z == 0 and outside
            # A missing sprite is not proof that the heavy guard has retired.
            # Only tolerate a stationary remnant well offscreen, never a swing.
            if role == 56:
                beyond = (actor.get("form") == role and outside and mode in (2, 8) and z == 0
                          and not b.get("attack_group"))
            if not (retired or beyond):
                return False
            rows.append((k, role, hp, x, y, mode, z))
        self.remnants = rows
        if rows != previous:
            self.quiet_at = f
        return not rows or f-self.quiet_at >= 8

    def poll(self, f, s, combat, motion, eligible):
        room = s.get("chapter"), s.get("phase_byte")
        if self.room != room or self.last != f-1:
            self.__init__()
            self.room = room
        self.last = f
        released, self.at_feet = self.at_feet, None
        players = s.get("players") or {}
        if self.pending:
            sent, seat, old, code, anchor, hero = self.pending
            p = players.get(seat) or {}
            if p.get("character_id") == hero and not p.get("form_hint") and armor.worn(p) == code:
                self.receipt = f, seat, old, code
                self.expired.add(anchor)
            elif f-sent < 30:
                return
            self.pending = None
        drops = s.get("drops") or ()
        if not eligible or not any(d.get("kind") == "equipment" for d in drops) or not self._clear(s, combat):
            self.remnants = None
            return
        camera = s.get("camera") or {}
        cx, cy = camera.get("x"), camera.get("y")
        if type(cx) is not int or type(cy) is not int:
            self.remnants = None
            return
        if not self._no_attackers(f, combat, motion, cx):
            return
        free = set()
        for i in eligible:
            p, me = players.get(i) or {}, motion.get(i+35, {})
            if (p.get("panel_closed") and me.get("mode") == 2 and me.get("vertical_offset") == 0
                    and type(me.get("world_x")) is int and type(me.get("world_y")) is int):
                free.add(i)
        safe = []
        for d in drops:
            if d.get("kind") != "equipment" or any(type(d.get(k)) is not int for k in ("center_x", "lane_y")):
                continue
            if (d.get("item_id"), cx+d["center_x"], cy+d["lane_y"]) in self.expired:
                continue
            if any(other is not d and type(other.get("center_x")) is int and type(other.get("lane_y")) is int
                   and abs(other["center_x"]-d["center_x"]) <= 22
                   and abs(other["lane_y"]-d["lane_y"]) <= 12 for other in drops):
                continue
            safe.append(d)
        fire = s.get("xinye_fire") is True or any(d.get("burning") for d in s.get("fire_sites", ()))
        order = armor.choose(dict(s, drops=safe), combat, eligible=free, threat="火" if fire else "普通")
        if not order:
            return
        i, d = order
        me = motion[35+i]
        code, x, y = d["item_id"], cx+d["center_x"], cy+d["lane_y"]
        anchor = code, x, y
        dx, dy = x-me["world_x"], y-me["world_y"]
        cost = abs(dx) + 3*abs(dy)
        since, best, tries = self.pursuit.get(anchor, (f, cost, 0))
        if cost+4 < best:
            since, best = f, cost
        if f-since >= 60 or tries >= 180:
            self.expired.add(anchor)
            return
        self.pursuit[anchor] = since, best, tries+1
        move = go(dict(center_x=me["world_x"], lane_y=me["world_y"]), x, y, 6, 4)
        name = armor.ROWS[code]["name"]
        if move:
            return i, move, "靠近" + name
        if released != (i, anchor):
            self.at_feet = i, anchor
            return i, 0, "松手对准" + name
        self.pending = f, i, armor.worn(players[i]), code, anchor, players[i]["character_id"]
        return i, A, "尝试拾取" + name


def fire_room(s):
    return (s.get("chapter") == 1 and s.get("section_signal") == 3
            and (s.get("boss") or {}).get("name") == "夏侯惇")


def below_half(boss, body):
    """Require both the displayed bar and current HP to be strictly under half."""
    width = boss.get("hp_width")
    return (type(width) is int and width > 0 and body.get("role") == 29
            and all(type(h) is int and 0 < 2 * h < width
                    for h in (boss.get("hp_pixels"), body.get("hp"))))


class Powder:
    """One seat operates the item panel at a time. D is never queued."""

    def __init__(self):
        self.owner = None
        self.opened = self.changed = self.attempt = self.closing = -100
        self.thrown = {}
        self.menu = None
        self.lit = set()
        self.wait_from = self.all_lit = None
        self.approach = False
        self.boss_x = None
        self.watch_lower = self.lowering = False
        self.note = None

    def active(self, s):
        return fire_room(s) or (self.approach and s.get("chapter") == 1 and
                                s.get("section_signal") == 2 and
                                (s.get("boss") or {}).get("name") == "夏侯惇")

    def panel(self, f, s):
        # A C press after a mistimed guard can also open the menu.
        opened = next(((i, p) for i, p in s["players"].items() if i in (1, 2)
                       and p.get("open_panel")), None)
        if not opened:
            self.menu = None
            return None
        i, p = opened
        if self.menu != i:
            self.menu = i
            self.opened = f
        key = 0
        if f - self.opened >= 12 and f - self.changed >= 10 and f - self.closing >= 16:
            row = next((x for x in p.get("panel_slots", ()) if x["id"] == FIRE), None)
            if (self.active(s) and i == self.owner and p["open_panel"] == "items" and row
                    and not row["selected"] and f - self.opened < 40
                    and VECTOR.get(str(row["direction"]))):
                key = VECTOR[str(row["direction"])]
                self.changed = f
            else:
                key = C
                self.owner = None
                self.closing = f
        return (key, 0) if i == 1 else (0, key)

    def recover(self, s, seat, motion):
        """Walk a grounded thrower back across the bottom edge before aiming."""
        if (self.lit != {"left", "right", "upper"} or not self.active(s)
                or s.get("position_suspended") or s.get("pause_combat")
                or s.get("prompt") or s.get("transition")):
            return 0
        player = s.get("players", {}).get(seat) or {}
        actor = (motion or {}).get(35 + seat, {})
        cy = (s.get("camera") or {}).get("y")
        y = actor.get("world_y")
        if (player.get("position_valid") is False and not player.get("open_panel")
                and not player.get("form_hint") and (player.get("hp_pixels") or 0) > 0
                and (player.get("lives_with_current") or 0) > 0
                and actor.get("mode") == 2 and actor.get("vertical_offset") == 0
                and cy is not None and y is not None and y - cy >= 224):
            return UP
        return 0

    def _last(self, f, s, available, combat, motion):
        # The fourth ignition, not the last bomb in the party. A spare can drop mid-fight.
        quiet = {i: 0 for i in available}
        if len(self.lit) == 4:
            if self.all_lit is None:
                self.all_lit = f
            if f - self.all_lit < (900 if self.approach else 210):
                self.note = "四处已燃，收手等火计"
                return quiet
            return {}
        (x, y), point = next((pos, name) for pos, name in FIRE_POINTS.items() if name not in self.lit)
        if f - self.thrown.get(point, -100) < 80:
            self.note = "等待第四处起火"
            return quiet
        if not below_half(s["boss"], combat.get(28, {})):
            self.note = "第四处暂缓，核对夏侯惇体力低于一半"
            return {}
        if self.wait_from is None:
            self.wait_from = f
        if f - self.wait_from >= (900 if self.approach else 600):
            return {}
        holders = [i for i, p in s["players"].items() if i in (1, 2) and quantity(p, FIRE)]
        if not holders:
            return {}
        self.note = "留第四处，引夏侯惇回火药区"
        owner = min(holders, key=lambda i: (not item_ready(s, i, FIRE), i))
        if not all(i in available and 35+i in motion for i in (1, 2)) or 28 not in motion:
            if owner not in available and 3-owner in available and self.recover(s, owner, motion):
                quiet[3-owner] = DOWN
            return quiet
        p = available[owner]
        if not item_ready(s, owner, FIRE):
            if f - self.attempt >= 75 and f - self.closing >= 12 and p.get("panel_closed"):
                self.owner, self.attempt = owner, f
                quiet[owner] = C
            return quiet
        # Stay near the left side. For the lower marker, throw from the left and
        # let the other player draw Xiahou Dun back to the middle of the fires.
        left = point == "left"
        tx = x + 115 if left else x - 115
        # With 1P aiming at world Y=240 the camera follows 2P upward.
        # Keep the lower marker visible without drawing the rider past it.
        lure_y = 220 if point == "lower" and owner == 1 else 195
        departure = 280 if self.approach else None
        if self.watch_lower and left and "lower" in self.lit:
            # The lower flame can slip off the bottom even while both players
            # are in place. Hold the helper low once it comes back into view.
            bottom = next((row for row in s.get("fire_sites", ()) if row["point"] == "lower"), None)
            cy = (s.get("camera") or {}).get("y")
            if (bottom and bottom["burning"] and not bottom["position_valid"]
                    and cy is not None and bottom.get("world_y") is not None
                    and bottom["world_y"] - cy >= 224):
                self.lowering = True
            if self.lowering:
                xs, ys = zip(*FIRE_POINTS)
                lure_y = (max(ys) + y) // 2
                departure = max(xs) - (max(xs) - min(xs)) // 8
        else:
            self.lowering = False
        for i in available:
            actor = motion[35+i]
            here = dict(center_x=actor["world_x"], lane_y=actor["world_y"])
            quiet[i] = go(here, tx, y, 12, 7) if i == owner else go(here, 180, lure_y, 8, 5)
        if quiet[owner]:
            return quiet
        if face_left(s, p) != left:
            quiet[owner] = LEFT if left else RIGHT
            return quiet
        body = motion[28]
        # A bomb takes about 30 frames to land. Don't release it as the rider
        # is leaving the right edge of the powder field.
        previous, self.boss_x = self.boss_x, body["world_x"]
        if departure is not None and self.boss_x > departure and (
                previous is None or self.boss_x >= previous):
            return quiet
        seen = {d["point"] for d in s["fire_sites"] if d["position_valid"]}
        # A rider already approaching the cross no longer needs the lure.
        # Waiting for the partner's exact X can expose the thrower to his leap.
        partner = motion[35 + 3-owner]
        returning = (self.watch_lower and point == "lower" and owner == 2
                     and previous is not None and 180 < self.boss_x < previous
                     and self.boss_x <= 304 and partner.get("mode") == 2
                     and partner.get("vertical_offset") == 0
                     and abs(partner["world_y"] - lure_y) <= 12)
        if ((not quiet[3 - owner] or returning) and seen == set(FIRE_POINTS.values()) and f - self.closing >= 12
                and motion[35 + owner]["mode"] == body["mode"] == 2
                and not motion[35 + owner].get("vertical_offset") and not body.get("vertical_offset")
                and 12 <= body["world_x"] <= (340 if self.approach else 344)
                and abs(body["world_y"] - 200) <= 30):
            self.note = f"{owner}P 投火焰弹点第四处"
            self.thrown[point] = f
            quiet[owner] = D
        return quiet

    def decide(self, f, s, available, enemy, combat=None, motion=None):
        self.note = None
        if not self.active(s):
            return {}
        self.lit.update(d["point"] for d in s.get("fire_sites", ()) if d["burning"]
                        and d["point"] in FIRE_POINTS.values())
        if len(self.lit) >= 3:
            return self._last(f, s, available, combat or {}, motion or {})
        # Earlier sites can burn above half HP. The final ignition has its own gate.
        if not enemy or not 0 < (s["boss"].get("hp_pixels") or 0) <= 210:
            return {}
        sites = [d for d in s.get("fire_sites", ()) if d["position_valid"] and not d["burning"]
                 and f - self.thrown.get(d["point"], -100) >= 80]
        if not sites or f - self.closing < 12:
            return {}
        # Leave one site unlit even when both players could throw at once.
        pending = {name for name, t in self.thrown.items() if 0 <= f - t < 80} - self.lit
        output = {}
        total = sum(quantity(p, FIRE) for p in s["players"].values())
        weapon_pair = (s["players"].get(1, {}).get("character_id") == 6 and
                       s["players"].get(2, {}).get("character_id") == 7)
        for i, p in available.items():
            if not sites or not quantity(p, FIRE):
                continue
            target = min(sites, key=lambda d: (abs(p["lane_y"] - d["lane_y"]), distance(enemy, d)))
            if total == 1 and distance(enemy, target) > 140:
                continue
            if not item_ready(s, i, FIRE):
                if not output and f - self.attempt >= 75 and p.get("panel_closed") and p.get("inventory_slot_count"):
                    self.owner, self.attempt = i, f
                    return {i: C}
                continue
            tx, ty = target["center_x"], target["lane_y"]
            left = tx < p["center_x"]
            if tx < 115:
                left = True
            if tx > 332:
                left = False
            aim, radius, reach = p, 33, 115
            actor = (combat or {}).get(35 + i, {})
            if (p.get("character_id") == actor.get("role") == actor.get("form") == 5
                    and not p.get("form_hint") and motion):
                # The leading edge of Kongming's throwing pose is not a foot.
                # A throw from only 90px away can overshoot the marker.
                hero = motion.get(35 + i, {})
                cx = (s.get("camera") or {}).get("x")
                if cx is not None and hero.get("world_x") is not None:
                    aim = dict(p, center_x=hero["world_x"] - cx)
                    radius, reach = 12, 130
            if weapon_pair and i == 1:
                # Diaochan's sprite centre can cross the aim boundary just by
                # turning. Align the feet and leave room for the turn itself.
                foot = (motion or {}).get(36, {}).get("world_x")
                cam = (s.get("camera") or {}).get("x")
                if foot is not None and cam is not None:
                    aim = dict(p, center_x=foot - cam)
                    if face_left(s, p) != left:
                        radius = 20
            k = go(aim, tx + (reach if left else -reach), ty, radius, 9)
            if not k and face_left(s, p) != left:
                k = LEFT if left else RIGHT
            if not k:
                # One edge only. Check item_ready again on any subsequent try.
                if pending:
                    # Inventory decreases before impact. Keep the next throw
                    # in reserve until the previous flame is visible or missed.
                    output[i] = 0
                    sites.remove(target)
                    self.note = "等待火药点亮"
                    continue
                k = D
                self.thrown[target["point"]] = f
                pending.add(target["point"])
                total -= 1
            output[i] = k
            sites.remove(target)
        # While retreating to the powder, the unarmed partner must not chase
        # the rider back out of the field. Defense and aimed throws take priority.
        if weapon_pair and self.approach and 1 in output and 2 in available and 2 not in output:
            partner = (motion or {}).get(37, {})
            x, y = partner.get("world_x"), partner.get("world_y")
            if x is not None and y is not None:
                output[2] = go(dict(center_x=x, lane_y=y), 200, 180, 10, 6)
                self.note = "普通貂蝉对准火药，普通庞统错线接应"
        return output
