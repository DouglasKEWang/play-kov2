"""Per-seat decisions for visible loot and the chapter-one powder sites."""
if __package__:
    from .agent_game import VECTOR
    from .kov2_state import item_ready
    from .pgm import A, C, D, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left
else:
    from agent_game import VECTOR
    from kov2_state import item_ready
    from pgm import A, C, D, DOWN, LEFT, RIGHT, UP
    from reactions import face_left

FIRE, WATER = "0x022B", "0x021B"
# Keep weapons and key recruits with their intended user. Never throw away an
# item, change equipment via the menu, or assume an unidentified item is food.
OWNERS = {"0x0243": 2, "0x025C": 2, "0x023F": 2, "0x0262": 1, "0x0261": 1,
          "0x024D": 1, "0x022E": 1, "0x0230": 1, "0x0231": 2, "0x023A": 1}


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
    free = dict(players)
    result = {}
    for obj in sorted(drops, key=lambda d: (d.get("item_id") != WATER, d.get("item_id") != FIRE,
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
    return go(p, obj["center_x"], obj["lane_y"]) or (A if tick % 2 else 0)


def fire_room(s):
    return (s.get("chapter") == 1 and s.get("section_signal") == 3
            and (s.get("boss") or {}).get("name") == "夏侯惇")


class Powder:
    """One seat operates the item panel at a time. D is never queued."""

    def __init__(self):
        self.owner = None
        self.opened = self.changed = self.attempt = self.closing = -100
        self.thrown = {}
        self.menu = None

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
            if (fire_room(s) and i == self.owner and p["open_panel"] == "items" and row
                    and not row["selected"] and f - self.opened < 40
                    and VECTOR.get(str(row["direction"]))):
                key = VECTOR[str(row["direction"])]
                self.changed = f
            else:
                key = C
                self.owner = None
                self.closing = f
        return (key, 0) if i == 1 else (0, key)

    def decide(self, f, s, available, enemy):
        if not fire_room(s) or not enemy or not 0 < (s["boss"].get("hp_pixels") or 0) <= 210:
            return {}
        sites = [d for d in s.get("fire_sites", ()) if d["position_valid"] and not d["burning"]
                 and f - self.thrown.get(d["point"], -100) >= 80]
        if not sites or f - self.closing < 12:
            return {}
        # Keep the final bomb until the boss is near the remaining site.
        output = {}
        total = sum(quantity(p, FIRE) for p in s["players"].values())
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
            k = go(p, tx + (115 if left else -115), ty, 33, 9)
            if not k and face_left(s, p) != left:
                k = LEFT if left else RIGHT
            if not k:
                # One edge only. Check item_ready again on any subsequent try.
                k = D
                self.thrown[target["point"]] = f
                total -= 1
            output[i] = k
            sites.remove(target)
        return output
