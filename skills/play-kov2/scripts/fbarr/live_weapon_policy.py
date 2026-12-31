"""China 204, one or two heroes: keep a full move set and free the inventory.

Use HUD character IDs (0..17), never combat roles. These are default route
preferences, not damage rankings. Explicit weapon missions can reserve a spare.
"""
if __package__:
    from . import weapon_data
else:
    import weapon_data


# Least to most preferred for the story. The two variants share a route, but
# weapon_data.blocked checks all five directional B inputs for each separately.
_ORDER = (
    (0x3D, 0x3E, 0x59),                # 关羽
    (0x40, 0x41),                      # 张飞
    (0x42, 0x43),                      # 赵云
    (0x44, 0x45, 0x46, 0x5D, 0x47),   # 黄忠；猛黄忠只用长弓或天火双煞
    (0x48, 0x4B, 0x49),                # 马超
    (0x48, 0x61, 0x4C, 0x4D, 0x62),   # 孔明；已有赤峰剑就不取天罡劈水扇
    (0x4E, 0x4F),                      # 貂蝉
    (0x51, 0x53, 0x52),                # 庞统
    (0x54,),                            # 孙权；盘龙三节棍不能取代长槊
)
_KEYS = {f"0x02{k:02X}": k for k in weapon_data.CATALOG}


def is_weapon(code):
    """Include restricted and untested weapons when reserving the spare slot."""
    return isinstance(code, str) and code in _KEYS


def _known(hero, code):
    return (type(hero) is int and 0 <= hero < 18 and is_weapon(code)
            and weapon_data.blocked(hero, _KEYS[code]) is not None)


def safe(hero, code):
    """True only when this variant has passed all five B checks with this weapon."""
    return _known(hero, code) and weapon_data.blocked(hero, _KEYS[code]) == ()


def rank(hero, code):
    """Higher is preferred. Zero means restricted, untested or invalid."""
    if not safe(hero, code):
        return 0
    order = _ORDER[hero % 9]
    key = _KEYS[code]
    return order.index(key) + 1 if key in order else 0


def prefer(hero, hand, candidate):
    """Whether to equip a confirmed upgrade or restore a full move set."""
    return _known(hero, hand) and rank(hero, candidate) > rank(hero, hand)


def discardable(hero, hand, spare, *, protected=()):
    """Decide only after the new hand and the old inventory slot are confirmed."""
    return (spare not in protected and _known(hero, spare)
            and rank(hero, hand) > rank(hero, spare))


def best(hero, hand, stock):
    """Return the best tested weapon from the hand and live_throw.bag(), if known."""
    if (not _known(hero, hand) or not isinstance(stock, dict) or len(stock) > 8 or hand in stock
            or any(type(n) is not int or n < 0 or (code in _KEYS and n != 1)
                   for code, n in stock.items())):
        return
    selected = hand if safe(hero, hand) else None
    for code in stock:
        if rank(hero, code) > rank(hero, selected):
            selected = code
    return selected


def spare_room(stock):
    """A known empty slot and no spare weapon, even if the portrait is momentarily hidden."""
    return (isinstance(stock, dict) and len(stock) < 8
            and not _KEYS.keys() & stock.keys()
            and all(type(n) is int and n >= 0 for n in stock.values()))


def may_seek(player):
    """For routing only. A slot number is needed for an exchange, not a pickup."""
    rows = list(player.get("item_candidates") or ()) + list(player.get("spent_seals") or ())
    count = player.get("inventory_slot_count")
    return (type(count) is int and len(rows) == count < 8
            and all(r.get("id") and not is_weapon(r["id"]) for r in rows))


def pickup(hero, hand, stock, item):
    """Do not plan a second weapon slot, even temporarily, on an ordinary pickup."""
    return prefer(hero, hand, item) and spare_room(stock)
