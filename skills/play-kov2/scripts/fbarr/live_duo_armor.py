"""One ground-armor pickup for the current M204 observation, without opening menus."""

if __package__:
    from . import defense
    from .reactions import PLAYER_ROLES, ready
else:
    import defense
    from reactions import PLAYER_ROLES, ready


ROWS = {r["id"]: r for r in defense.reference()["armor"]}
TAGS = {k: frozenset(r["protections"] + r["utility"]) for k, r in ROWS.items()}
TAGS[""] = frozenset()
CHANNEL = {"冰": 0, "火": 1, "雷": 2, "爆": 3}
AVOID_COUNTER = {"收将", "控血", "刷分"}


def worn(p):
    """Return '' only for a confirmed empty slot. An unreadable row is not empty."""
    if not p:
        return None
    n, rows = p.get("equipment_slot_count"), p.get("equipment_candidates")
    if type(n) is not int or not isinstance(rows, list) or len(rows) != n:
        return None
    if n == 0:
        return ""
    if n == 1 and isinstance(rows[0], dict):
        row = rows[0]
        code = row.get("id")
        if (type(row.get("slot")) is int and row["slot"] == 1
                and type(row.get("count")) is int and row["count"] == 1
                and isinstance(code, str) and code in ROWS):
            return code
    return None


def _visible(o):
    x, y = o.get("center_x"), o.get("lane_y")
    return type(x) is int and type(y) is int and 0 <= x < 448 and 0 <= y < 224


def _gain(old, code, wants, resist):
    if old == code or "保甲" in wants or (wants & AVOID_COUNTER and code == "0x0277"):
        return None
    before, after = TAGS[old], TAGS[code]
    lost = before - after
    if lost & wants or resist in lost:
        return None
    added = after - before
    task = added & wants
    protected = resist in added
    gain = (ROWS[old]["factor64"] if old else 64) - ROWS[code]["factor64"]
    if gain <= 0 and not (protected or task):
        return None
    return ("跳跃" in task, len(task), not old, protected, gain)


def improves(p, code):
    """Would this raise ordinary defense? Unknown gear cannot authorize a swap."""
    old = worn(p)
    if old is None or not isinstance(code, str) or code not in ROWS:
        return None
    return _gain(old, code, set(), None) is not None


def choose(s, combat, *, threat="普通", eligible=None, needs=None):
    """Return (seat, original drop) or None. Caller handles safety, time and pickup.

    Pass eligible seats after reserving partners for healing or route tasks.
    Re-evaluate with each observation, including the armor actually worn and
    any old piece which has really landed. Do not infer damage type from a name.
    """
    if s.get("transition") or s.get("prompt") or s.get("pause_combat") or s.get("horse_race"):
        return None
    floor = [d for d in s.get("drops", ()) if d.get("kind") == "equipment"
             and isinstance(d.get("item_id"), str) and d["item_id"] in ROWS and _visible(d)]
    if not floor:
        return None
    resist = "防" + threat if threat and threat != "普通" else None
    foe = (s.get("boss") or {}).get("name")
    best = pick = None
    for seat, p in s.get("players", {}).items():
        if (type(seat) is not int or not 1 <= seat <= 4
                or eligible is not None and seat not in eligible
                or not ready(p) or p.get("panel_closed") is False or not _visible(p)):
            continue
        old, portrait = worn(p), p.get("character_id")
        if old is None or type(portrait) is not int or not 0 <= portrait < len(PLAYER_ROLES):
            continue
        role = PLAYER_ROLES[portrait]
        body = combat.get(35 + seat, {})
        hp = body.get("hp")
        if (body.get("role") != role or body.get("form") != role
                or type(hp) is not int or not 1 <= hp <= 128):
            continue
        hero = defense.ROLES[role]
        incoming = defense.EXCEPTIONS.get(foe, {}).get(hero, defense.BASE[hero])
        channel = defense.CHANNELS[role][CHANNEL[threat]] if threat in CHANNEL else 64
        wants = set((needs or {}).get(seat, ()))
        priority = ("前排" in wants, incoming * channel / hp)
        for d in floor:
            code = d["item_id"]
            result = _gain(old, code, wants, resist)
            if result is None:
                continue
            distance = abs(p["center_x"] - d["center_x"]) + 3 * abs(p["lane_y"] - d["lane_y"])
            # A better-protected but fragile partner can pass the old piece on.
            # Confirm that piece on the floor before planning the second pickup.
            jump, tasks, empty, protected, gain = result
            rank = (jump, tasks, empty, protected, priority, gain,
                    len(ROWS[code]["protections"]), -distance, -seat)
            if best is None or rank > best:
                best, pick = rank, (seat, d)
    return pick
