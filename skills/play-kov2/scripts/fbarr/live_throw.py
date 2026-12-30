"""Choose one China 204 projectile from current feet, inventory and thrower.

No input generation here. Distances are estimates from the paired trials in
references/item-trials.md, not guaranteed hitboxes or fixed chapter timings.
"""
from dataclasses import dataclass

if __package__:
    from . import reactions
    from .boss_guard import NAMES as ENEMIES
    from .item_terrain import RIPPLES
    from .kov2_state import item_ready
    from .live_items import FIRE, WATER
else:
    import reactions
    from boss_guard import NAMES as ENEMIES
    from item_terrain import RIPPLES
    from kov2_state import item_ready
    from live_items import FIRE, WATER


GOLD, SMOKE, LOTUS = "0x022A", "0x022C", "0x022D"
SUN = "0x0225"
BASIC = (LOTUS, GOLD, FIRE, SMOKE)
# The HUD shortens three names. Match only enemy slots, and require the
# actual body too. The wooden puppet (64) is a threat, not a boss.
BOSSES = {k: name for k, name in ENEMIES.items() if k != 64}
STORY_NAMES = {40: "吕布", 42: "孟优", 45: "孟优"}
# First visible burst / plume, and delay to initial lotus fragments.
# Use the *thrower's* HUD ID even when someone else picked up the item.
ARCS = ((155, 176, 36), (132, 153, 43), (142, 157, 38),
        (142, 157, 33), (149, 158, 40), (146, 167, 32),
        (134, 155, 34), (139, 154, 41), (155, 170, 43))


@dataclass(frozen=True)
class Aim:
    seat: int
    code: str
    reason: str
    score: int
    slots: tuple = ()
    give: bool = False
    evade_from: int = 0


def bag(player):
    """Require a complete unique inventory including any verified empty seals."""
    size = player.get("inventory_slot_count")
    if type(size) is not int or not 0 <= size <= 8:
        return
    rows = list(player.get("item_candidates") or ()) + list(player.get("spent_seals") or ())
    if (len(rows) != size or {r.get("slot") for r in rows} != set(range(1, size+1))
            or len({r.get("id") for r in rows}) != size
            or any(not r.get("id") or type(r.get("count")) is not int
                   or r["count"] < 0 for r in rows)):
        return
    return {r["id"]: r["count"] for r in rows}


def positioned(body):
    return all(type(body.get(k)) is int for k in ("world_x", "world_y", "mode", "vertical_offset"))


def standing(p, body):
    # A confirmed lower-edge clip is usable only with live feet and a sprite.
    return (positioned(body) and body["mode"] == 2 and body["vertical_offset"] == 0
            and (reactions.ready(p) or (p.get("clipped_edge") == "bottom"
                                        and reactions.ready(dict(p, position_valid=True)))))


def dry(s, terrain, seat, challenge):
    """Positive dry areas only. No ripple, on its own, proves nothing."""
    here = terrain.get(seat, {})
    if (not here or here.get("ripple_frames") != 0 or here.get("terrain") == "water_cue"
            or any(row[-1] in RIPPLES for row in s.get("sprites", ()) if len(row) == 7)):
        return False
    area = s.get("chapter_signal"), s.get("phase_byte")
    if challenge:
        return area == (8, 0) and s.get("section_signal") == 0
    # In particular, do not whitelist mixed bank / water areas by chapter.
    return area in ((1, 0), (2, 5), (2, 6), (3, 0), (3, 1), (7, 1), (7, 2), (7, 3), (6, 2), (6, 8))


def targets(s, combat, motion, challenge):
    cam = s.get("camera") or {}
    if not all(type(cam.get(axis)) is int for axis in ("x", "y")):
        return {}
    visible = {27+e["slot"] for e in s.get("enemies", ()) if type(e.get("slot")) is int}
    result = {}
    for slot in range(28, 36):
        actor, pos = combat.get(slot, {}), motion.get(slot, {})
        role, hp = actor.get("role"), actor.get("hp")
        if (type(role) is not int or role in (0, 52) or type(hp) is not int or hp <= 1
                or not positioned(pos) or pos["mode"] not in (1, 2, 3, 6)
                or not 0 <= pos["world_x"]-cam["x"] < 448
                or not 52 <= pos["world_y"]-cam["y"] <= 224):
            continue
        boss = role in BOSSES and actor.get("form") == role
        bars = [s.get(k) or {} for k in ("boss", "second_boss")]
        if boss and not challenge:
            names = (BOSSES[role], STORY_NAMES.get(role, BOSSES[role]))
            boss = any(bar.get("name") in names and bar.get("slot") in (None, slot-27)
                       for bar in bars)
        if role in BOSSES and not boss:
            # Wait for a nameplate instead of treating the entrance as infantry.
            continue
        # A boss at the exact bottom edge can lose its sprite lane while
        # its identity and HP remain cross-checked by the on-screen bar.
        edge = (boss and not challenge and pos["world_y"]-cam["y"] == 224
                and any(bar.get("slot") == slot-27 and bar.get("hp_pixels") == hp for bar in bars))
        if slot not in visible and not edge:
            continue
        result[slot] = (pos, boss, actor)
    return result


def _lotus(local, civil):
    # Aim between enemies already on the ground and one coming down.
    group, grounded = [], False
    for slot, dx, dy, body, boss, _ in local:
        if boss or abs(body["vertical_offset"]) > 48 or body["mode"] not in (1, 2):
            continue
        if (10 <= dx <= 202 and abs(dy) <= 25) or (
                not civil and -75 <= dx <= 125 and abs(dy) <= 55):
            group.append(slot)
            grounded |= body["mode"] == 2 and body["vertical_offset"] == 0
    return tuple(group) if grounded and len(group) >= 3 else ()


def choices(i, s, combat, motion, enemies, terrain, *, challenge=False, allow_menu=True):
    """Yield plausible, affordable uses. Lower-value opportunities can wait."""
    p = s.get("players", {}).get(i)
    hero = motion.get(35+i, {})
    if not p or not standing(p, hero) or not p.get("panel_closed") or not enemies:
        return
    face = reactions.face_left(s, p)
    inventory = bag(p)
    cam = s["camera"]
    if (face is None or not inventory or not 0 <= hero["world_x"]-cam["x"] < 448
            or not 52 <= hero["world_y"]-cam["y"] <= 224):
        return
    idx = p["character_id"] % 9
    civil = idx in (5, 7)
    fire_x, smoke_x, delay = ARCS[idx]
    local = [(k, (m["world_x"]-hero["world_x"]) * (-1 if face else 1),
              m["world_y"]-hero["world_y"], m, boss, actor)
             for k, (m, boss, actor) in enemies.items()]
    # Don't open a wheel to find out whether we can act under fire.
    danger = any(abs(dx) < 93 and abs(dy) <= 22 and m["mode"] in (2, 3, 6)
                 for _, dx, dy, m, _, _ in local)
    edge = p.get("clipped_edge") == "bottom"
    arena = dry(s, terrain, i, challenge)
    for code in BASIC:
        if not inventory.get(code):
            continue
        direct = item_ready(s, i, code, inventory[code])
        if not direct and (not allow_menu or danger or edge or p.get("hud_item_id") == code
                           or not item_ready(s, i, p.get("hud_item_id"))):
            continue
        penalty = 0 if direct else 23
        if code == LOTUS:
            slots = _lotus(local, civil)
            if (slots and not edge and not any(abs(dx) < 58 and abs(dy) <= 18
                    and m["mode"] != 1 for _, dx, dy, m, _, _ in local)):
                # The soldier winding up a hit is outside the three passive
                # targets. A preselected lotus still locks the thrower in place.
                # A leaping soldier can land several lanes beyond the
                # standing range before the throw has left the hand.
                attacker = min(((abs(dx)+3*abs(dy), k) for k, dx, dy, m, _, actor in local
                                if abs(dx) < 93 and m["mode"] == 3 and (
                                    abs(dy) <= 22 and abs(m["vertical_offset"]) <= 18
                                    or actor.get("role") == 48 and abs(dy) <= 32
                                    and -54 <= m["vertical_offset"] < -18)), default=(0, 0))[1]
                yield Aim(i, code, "前方兵群合拢，六向散射" if civil else "覆盖兵群，八向散射",
                          200 + len(slots)*5 - delay - penalty, slots, evade_from=attacker)
            continue
        if code in (FIRE, SMOKE) and (not arena or edge):
            continue
        if code == FIRE and s.get("chapter") == 1 and not challenge:
            # Keep each player's share of the powder supply. Never depend
            # on an unobserved teammate, a future drop or another pickup.
            continue
        if danger and not edge:
            continue
        hits = []
        score = 0
        for slot, dx, dy, body, boss, actor in local:
            if (body["mode"] == 1 or abs(body["vertical_offset"]) > 10 or dx <= 0
                    or (not direct and dx < 155)):
                continue
            if code == GOLD:
                # A thin single lane for scholars. The extra two lanes can
                # intercept a boss walking across the outer line.
                width = (10 if civil else 21 if boss else 15)
                if (abs(dy) > width or not (115 <= dx <= 275 or
                        (edge and direct and boss and 60 <= dx < 115 and abs(dy) <= 5))):
                    continue
                reason = "单线对准" if civil else "三路对线"
                value = 81 + 18*boss + 15*edge - abs(dy)
            else:
                if (body["mode"] != 2 or abs(dy) > (23 if boss else 16)
                        or (code == FIRE and actor.get("fire64") == 0)):
                    continue
                pitches = (0,) if civil else (0, 1, 2)
                start, step = (fire_x, 78) if code == FIRE else (smoke_x, 25)
                miss = min(abs(dx - start - j*step) for j in pitches)
                if miss > (34 if code == FIRE else 42):
                    continue
                if (code == SMOKE and not boss and len(local) < 3
                        and (challenge or inventory[code] < 3 or len(local) < 2)):
                    continue
                reason = ("地面爆点" if code == FIRE else "封住来路") + ("，一处" if civil else "，三处")
                value = (109 if code == FIRE else 84) + 15*boss - miss//2 - abs(dy)
            hits.append(slot)
            score = max(score, value)
        if hits:
            yield Aim(i, code, reason, score + 5*len(hits) - penalty, tuple(hits))
