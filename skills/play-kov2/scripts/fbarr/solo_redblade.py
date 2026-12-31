"""Common eligibility checks for the Red Peak Sword in a solo crane fight."""
RED = "0x0262"
FIRE = "0x024C"
ICE = "0x024D"
ARSENAL = {"0x0248", FIRE, ICE, "0x0261", RED}


def held(s, p, actor=None):
    """Confirm which strategist is holding the sword even after dropping the starting fan."""
    if (s.get("chapter_signal") != 6 or p.get("weapon_id_hint") != RED
            or set(s.get("players") or {}) != {1} or p.get("character_id") not in (5, 14)
            or not p.get("lives_with_current") or p.get("form_hint")):
        return False
    role = 5 if p["character_id"] == 5 else 16
    if actor is not None and (actor.get("role") != role or actor.get("form") != role or not actor.get("hp")):
        return False
    inv = p.get("item_candidates")
    n = p.get("inventory_slot_count")
    if (not isinstance(inv, (list, tuple)) or type(n) is not int or not 0 <= n <= 8
            or len(inv) + len(p.get("spent_seals") or ()) != n):
        return False
    slots = [r.get("slot") for r in inv]
    if (not all(type(k) is int and 1 <= k <= n for k in slots) or len(set(slots)) != len(slots)):
        return False
    spares = [r for r in inv if r.get("id") in ARSENAL]
    return (all(type(r.get("count")) is int and r["count"] == 1 for r in spares)
            and sorted(r["id"] for r in spares) in ([], [FIRE], [ICE], [FIRE, ICE]))


def safe(s, p):
    return (p.get("position_valid") and not s.get("prompt") and not s.get("transition")
            and not s.get("edge_attacks") and not s.get("hit_lanes")
            and not s.get("position_suspended") and not s.get("pause_combat")
            and type(s.get("timer_hint")) is int and s["timer_hint"] >= 8)


def flanked(f, s, c, m, plan):
    """A frontal guard can pin the sword user in a tiger's landing lane."""
    if not plan or plan[0] != f or plan[1].role != 55 or plan[1].distance > 40:
        return False
    p = (s.get("players") or {}).get(1) or {}
    actor, me = c.get(36, {}), m.get(36, {})
    if (not held(s, p, actor) or not safe(s, p) or not p.get("panel_closed")
            or p.get("open_panel") or s.get("boss") or s.get("second_boss")
            or actor["hp"] <= 24 or me.get("mode") != 2 or me.get("vertical_offset") != 0):
        return False
    front = m.get(27+plan[1].slot, {})
    x, y, screen = me.get("world_x"), me.get("world_y"), p.get("center_x")
    if not all(type(v) is int for v in (x, y, screen, front.get("world_x"))):
        return False
    side = front["world_x"] - x
    if not (side < 0 and 0 <= screen <= 64 or side > 0 and 384 <= screen < 448):
        return False
    for e in s.get("enemies", ()):
        i, j = e.get("slot"), e.get("sprite_index")
        if (type(i) is not int or not 1 <= i <= 8 or type(j) is not int
                or not 0 <= j < len(s.get("sprites") or ())):
            continue
        tiger, foot = c.get(27+i, {}), m.get(27+i, {})
        if (tiger.get("role") != 68 or tiger.get("form") != 68 or not tiger.get("hp")
                or foot.get("mode") != 6 or not all(type(foot.get(k)) is int
                        for k in ("world_x", "world_y", "vertical_offset"))):
            continue
        dx = foot["world_x"]-x
        sprite = s["sprites"][j]
        if (dx * side < 0 and abs(dx) <= 220 and abs(foot["world_y"]-y) <= 15
                and -48 <= foot["vertical_offset"] < 0 and len(sprite) >= 7
                and sprite[6] == e.get("shape") and bool(sprite[5] & 1) == (dx > 0)):
            return True
    return False


def reach(s, p, item, age, distance, targets):
    """Continue a visible, already targeted pickup while the route is clear."""
    if (s.get("section_signal") != 4 or s.get("phase_byte") != 4
            or not held(s, p) or not safe(s, p) or p.get("pose_hint") or not p.get("panel_closed")
            or p.get("open_panel") or s.get("boss") or s.get("second_boss")
            or not 100 <= age < 188 or distance > 176 or item.get("kind") != "inventory"):
        return False
    x, y = item.get("center_x"), item.get("lane_y")
    px, py = p.get("center_x"), p.get("lane_y")
    if (not all(type(v) is int for v in (x, y, px, py))
            or not 0 <= x < 448 or not 0 <= y < 224):
        return False
    for enemy in targets:
        ex, ey = enemy.get("center_x"), enemy.get("lane_y")
        if (type(ex) is not int or type(ey) is not int
                or min(px, x)-98 <= ex <= max(px, x)+98 and min(py, y)-28 <= ey <= max(py, y)+28):
            return False
    return True


def crane(s, c, slot, *, overlay=False):
    panel = s.get("boss") or {}
    actor = c.get(slot) or {}
    # During a confirmed portrait effect the target sprite disappears but its
    # bar, actor and health remain. Never start a move on this weaker signal.
    hidden = (overlay and panel.get("slot") is None and s.get("position_suspended")
              and s.get("pause_combat") and not any(i != slot and (c.get(i) or {}).get("role") == 44
                                                and c[i].get("hp") for i in range(28, 36)))
    return (panel.get("name") == "左慈" and (panel.get("slot") == slot-27 or hidden)
            and actor.get("role") == actor.get("form") == 44
            and (actor.get("hp") or 0) > 1 and actor["hp"] == panel.get("hp_pixels"))



def lamp_window(s, c, m, p):
    """A measured lamp opportunity may use a surplus bar on the mounted officer."""
    if (p.get("character_id") != 14 or s.get("phase_byte") != 0
            or not held(s, p, c.get(36) or {}) or not p.get("panel_closed")
            or p.get("open_panel") or s.get("pause_combat") or s.get("position_suspended")
            or s.get("transition") or s.get("prompt") or not p.get("position_valid")
            or type(p.get("gauge_full")) is not int or not 2 <= p["gauge_full"] <= 5):
        return False
    panel = s.get("boss") or {}
    index, cam = panel.get("slot"), (s.get("camera") or {}).get("x")
    if panel.get("name") != "孟优" or type(index) is not int or not 1 <= index <= 8 or type(cam) is not int:
        return False
    foe, body, me = c.get(index+27) or {}, m.get(index+27) or {}, m.get(36) or {}
    if (foe.get("role") != 42 or foe.get("form") != 42
            or type(foe.get("hp")) is not int or foe["hp"] <= 200 or panel.get("hp_pixels") != foe["hp"]
            or body.get("mode") not in (2, 3, 6, 8) or body.get("vertical_offset") != 0
            or me.get("mode") != 2 or me.get("vertical_offset") != 0
            or not all(type(actor.get(field)) is int for actor in (me, body) for field in ("world_x", "world_y"))):
        return False
    return (0 <= body["world_x"]-cam < 448 and abs(body["world_x"]-me["world_x"]) <= 175
            and abs(body["world_y"]-me["world_y"]) <= 24)
