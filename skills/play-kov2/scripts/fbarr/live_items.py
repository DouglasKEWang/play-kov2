"""Per-seat decisions for visible loot and the chapter-one powder sites."""
if __package__:
    from .agent_game import VECTOR
    from .kov2_state import FIRE_POINTS, item_ready
    from .pgm import A, C, D, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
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
    return slots < 8 or bool(quantity(p, code))


def allocate(players, drops, threats):
    """Match each visible drop at most once. Only eligible seats are supplied."""
    # The seal, water troops and food can land one pickup apart. Leave the
    # first approach to Kongming before either seat spends a slot on a scroll.
    seal = next((d for d in drops if d.get("item_id") == CAO_REN_SEAL
                 and d.get("center_x") is not None and d.get("lane_y") is not None), None)
    if seal and 1 in players and capacity(players[1], CAO_REN_SEAL):
        return {1: seal}
    free = dict(players)
    result = {}
    for obj in sorted(drops, key=lambda d: (d.get("item_id") != XIAHOU_SEAL,
                                             d.get("item_id") != WATER, d.get("item_id") != FIRE,
                                             not d.get("observed_heal_pixels"), not d.get("item_id"))):
        if not free or obj.get("center_x") is None or obj.get("lane_y") is None:
            continue
        code, kind = obj.get("item_id"), obj.get("kind")
        candidates = list(free)
        if obj.get("observed_heal_pixels"):
            hurt = [i for i in free if free[i].get("hp_width") and free[i]["hp_pixels"] < free[i]["hp_width"]]
            if not hurt:
                continue
            candidates = [min(hurt, key=lambda i: free[i]["hp_pixels"] / free[i]["hp_width"])]
        elif code and kind in ("inventory", "weapon"):
            candidates = [i for i in free if capacity(free[i], code)]
            if kind == "weapon" and code not in OWNERS:
                continue
            if code == WATER:
                candidates = [i for i in candidates if not quantity(free[i], WATER)]
                if 2 in candidates:
                    candidates = [2]
            elif code in OWNERS:
                candidates = [i for i in candidates if i == OWNERS[code]]
            elif code == FIRE and candidates:
                fewest = min(quantity(free[i], FIRE) for i in candidates)
                candidates = [i for i in candidates if quantity(free[i], FIRE) == fewest]
        elif kind != "score" or threats:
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
        if self.approach and self.boss_x > 280 and (previous is None or self.boss_x >= previous):
            return quiet
        seen = {d["point"] for d in s["fire_sites"] if d["position_valid"]}
        if (not quiet[3 - owner] and seen == set(FIRE_POINTS.values()) and f - self.closing >= 12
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
        pending = {name for name, t in self.thrown.items() if f - t < 80}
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
            aim, radius = p, 33
            if weapon_pair and i == 1:
                # Diaochan's sprite centre can cross the aim boundary just by
                # turning. Align the feet and leave room for the turn itself.
                foot = (motion or {}).get(36, {}).get("world_x")
                cam = (s.get("camera") or {}).get("x")
                if foot is not None and cam is not None:
                    aim = dict(p, center_x=foot - cam)
                    if face_left(s, p) != left:
                        radius = 20
            k = go(aim, tx + (115 if left else -115), ty, radius, 9)
            if not k and face_left(s, p) != left:
                k = LEFT if left else RIGHT
            if not k:
                # One edge only. Check item_ready again on any subsequent try.
                if len(self.lit | pending) >= 3:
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
