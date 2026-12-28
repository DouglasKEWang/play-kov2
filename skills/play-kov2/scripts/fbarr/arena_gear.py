"""Supplementary 1P C-mode China 204 hand evidence. Pure, no RAM or state writes."""

from struct import unpack_from

if __package__:
    from .arena_pickup import HEROES, _bag
else:
    from arena_pickup import HEROES, _bag

# (starter, appearance, tuple of (upgrade, appearance)). Positive forward
# and reverse swaps both tested in the challenge equipment menu.
_HANDS = {
    3: ("0x0244", 0x386C80, (("0x025D", 0x386D80), ("0x0247", 0x386CC0))),
    12: ("0x0244", 0x38B140, (("0x025D", 0x38B240),)),
    4: ("0x0248", 0x3870C0, (("0x0249", 0x387100),)),
    13: ("0x0248", 0x38B280, (("0x0249", 0x38B2C0),)),
    5: ("0x0248", 0x387440, (("0x024D", 0x387480),)),
    14: ("0x0248", 0x38B380, (("0x024D", 0x38B380), ("0x024C", 0x38B3C0))),
    7: ("0x0251", 0x387A40, (("0x0252", 0x387AC0),)),
    16: ("0x0251", 0x38B500, (("0x0252", 0x38B580),)),
}

# All twelve idle shapes verified separately in both 1P directions. The hidden
# strategist's ice fan shares a tag with the sword and a shape with the fire fan.
_SWORD_TIPS = frozenset((80, 25, 0, 0x13ABFD + 0x81 * i) for i in range(12))
_FAN_TIPS = frozenset((48, 25, 0, 0x140B15 + 0x4F * i) for i in range(12))


def _tip(ram, s):
    """Read a unique, visibly queued 1P weapon descriptor, not any matching shape."""
    rows = s.get("sprites") or ()
    if not isinstance(rows, (tuple, list)) or len(rows) > 256:
        return None
    ref = ram[0x15758:0x15762]
    keys = [i for i in range(len(rows)) if ram[10 * i : 10 * i + 10] == ref]
    body = s["players"][1].get("sprite_index")
    if (
        type(body) is not int
        or body < 0
        or keys != [body + 1]
        or ram[10 * body : 10 * body + 10] != ram[0x1574E:0x15758]
    ):
        return None
    pic = rows[keys[0]]
    if not isinstance(pic, (tuple, list)) or len(pic) != 7:
        return None
    _, _, attr, low, size = unpack_from(">5H", ref)
    result = ((size >> 9 & 63) * 16, size & 511, attr >> 8 & 31, (attr & 127) << 16 | low)
    if (pic[2], pic[3], pic[4], pic[6]) != result:
        return None
    return result


def _pair(idx, tag, bag, tip):
    """One identified spare in a complete 1P bag. Do not infer a hand from the spare alone."""
    spare = [k for k in bag if "0x023D" <= k <= "0x0268"]
    if len(spare) != 1 or bag[spare[0]] != 1:
        return None
    old, plain, options = _HANDS[idx]
    for extra, model in options:
        if tag == plain and spare == [extra]:
            if idx == 14 and tip not in _SWORD_TIPS:
                return None
            return old
        if tag == model and spare == [old]:
            if idx == 14 and tip not in _FAN_TIPS:
                return None
            return extra
    return None


def _two_spares(ram, p, bag, spare):
    """Match the sword and the exact other fan after verifying the exposed model."""
    if (
        ram[0x114CA] != 0
        or p.get("open_panel") is not None
        or p.get("panel_slots")
        or p.get("spent_seals")
        or len(p["item_candidates"]) != len(bag)
    ):
        return False
    weapons = {k: v for k, v in bag.items() if "0x023D" <= k <= "0x0268"}
    if weapons != {"0x0248": 1, spare: 1}:
        return False
    # The count excludes stale tail entries. Recheck every used slot of the
    # same raw, closed bag rather than trusting the presence of two icons.
    for row in p["item_candidates"]:
        code, count = unpack_from(">HB", ram, 0x114D4 + 4 * (row["slot"] - 1))
        if code >> 8 != 2 or f"0x{code:04X}" != row["id"] or count != row["count"]:
            return False
    return True


def enrich(ram, s, combat):
    """Use the same RAM observation as read_ram. Preserve all existing hints and unknowns."""
    if not isinstance(s, dict) or not isinstance(combat, dict):
        return s
    players = s.get("players")
    if not isinstance(players, dict) or set(players) != {1}:
        return s
    p = players[1]
    if not isinstance(p, dict) or p.get("weapon_id_hint") is not None:
        return s
    idx = p.get("character_id")
    if type(idx) is not int or idx not in _HANDS:
        return s
    if (
        s.get("chapter_signal") != 8
        or s.get("transition")
        or s.get("prompt")
        or s.get("pause_combat") is not False
        or s.get("position_suspended")
        or p.get("lives_with_current") != 1
        or p.get("form_hint")
        or p.get("open_panel")
        or p.get("panel_closed") is not True
        or p.get("position_valid") is not True
    ):
        return s
    a = combat.get(36)
    if (
        not isinstance(a, dict)
        or a.get("role") != HEROES[idx]
        or a.get("form") != HEROES[idx]
        or type(a.get("hp")) is not int
        or not 1 <= a["hp"] <= 128
        or any((combat.get(i) or {}).get("hp") for i in (37, 38, 39))
    ):
        return s
    if not isinstance(ram, (bytes, bytearray)) or len(ram) != 0x20000:
        return s
    if (
        ram[0x13AD1] != 8
        or ram[0x13DD4:0x13DD7] != bytes((2, 0, idx))
        or ram[0x13DDA] != 128
        or any(ram[0x13DDA + 0x406 * i] for i in (1, 2, 3))
        or ram[0x11534] != p.get("inventory_slot_count")
    ):
        return s
    tag, target, live, owner = unpack_from(">IIHH", ram, 0xDB86)
    if (target, live, owner) != (0xA00000, 2, 0x200):
        return s
    bag = _bag(p)
    if bag is None:
        return s
    held = _pair(idx, tag, bag, _tip(ram, s) if idx == 14 else None)
    if held is None and idx == 5:
        if tag == 0x387480 and _two_spares(ram, p, bag, "0x024C"):
            held = "0x024D"
        elif tag == 0x3874C0 and _two_spares(ram, p, bag, "0x024D"):
            held = "0x024C"
    if held is None:
        return s
    return {**s, "players": {1: {**p, "weapon_id_hint": held}}}
