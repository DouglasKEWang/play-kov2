"""Spend scarce solo resources only in a verified Changban boss fight."""
if __package__:
    from . import live_throw as throw, reactions
    from .live_chain import SPEARS
    from .live_tactics import Tactics
else:
    import live_throw as throw
    import reactions
    from live_chain import SPEARS
    from live_tactics import Tactics


def eligible(s, combat):
    """Only live, identified combatants count. Never infer a boss from scenery."""
    if ((s.get("chapter"), s.get("phase_byte")) != (3, 1)
            or s.get("section_signal") not in (4, 5) or set(s.get("players") or ()) != {1}
            or any(s.get(k) for k in ("prompt", "transition", "position_suspended", "pause_combat"))):
        return False
    me = combat.get(36, {})
    if (me.get("role") not in (5, 13) or me.get("role") != me.get("form") or not me.get("hp")
            or reactions.identified_players(s).get(1, (None, None))[1] != me["role"]):
        return False
    return any(c.get("role") in (32, 41) and c.get("form") == c["role"] and (c.get("hp") or 0) > 1
               for c in (combat.get(i, {}) for i in range(28, 36)))


def can_cast(s, p, combat, motion, slot, dx, dy):
    """Caller checks guard ownership, cooldown and intervening enemies."""
    target = combat[slot]
    zhang = (target["role"] == 32 and target["hp"] >= 76
             and any((s.get(k) or {}).get("name") == "张郃" for k in ("boss", "second_boss")))
    me, own, enemy = combat[36], motion[36], motion[slot]
    role, bars = me["role"], p.get("gauge_full")
    finish = (role == 5 and target["role"] == 41 and target["hp"] > 1
              and not any(combat.get(i, {}).get("role") == 32 and combat[i].get("hp")
                          for i in range(28, 36)))
    if (not (zhang or finish) or target.get("form") != target["role"]
            or role == 13 and p.get("weapon_id_hint") not in SPEARS):
        return False
    # Don't start the strategist's stationary spell on a moving entry.
    # Keep Zhao Yun's last bar on the last life for a real attack unless
    # health is critical. An idle enemy alone is not enough reason.
    if role == 5 and enemy["mode"] == 6:
        return False
    reserve = (role == 5 and me["hp"] > 22 and not finish
               or role == 13 and p.get("lives_with_current") == 1 and me["hp"] > 22
               and enemy["mode"] not in (3, 6))
    return (type(bars) is int and 1 + reserve <= bars <= 5
            and own["mode"] == 2 and not own["vertical_offset"]
            and enemy["mode"] in (2, 3, 6, 8) and not enemy["vertical_offset"]
            and 12 <= abs(dx) <= (195 if role == 5 else 124)
            and abs(dy) <= 14 and reactions.face_left(s, p) == (dx < 0))


class SoloTactics(Tactics):
    bridge_fight = False
    solo_mission = True

    def _options(self, f, s, combat, motion, free, *, allow_menu=True):
        # A sole bottle goes to the player on their last life, never to
        # Zhang He. The stock item wheel checks again before pressing D.
        if (self.bridge_fight and 1 in free and combat[36]["role"] == 5
                and f >= max(self.items.cool, self.items.wait.get((1, throw.WATER), 0))
                and (s.get("boss") or s.get("second_boss"))):
            p, origin = s["players"][1], motion.get(36, {})
            if (p.get("lives_with_current") == 1 and p.get("gauge_full") == 0
                    and p.get("panel_closed") and reactions.ready(p) and throw.standing(p, origin)
                    and (allow_menu or p.get("hud_item_id") == throw.WATER)
                    and (throw.bag(p) or {}).get(throw.WATER) == 1):
                enemies = throw.targets(s, combat, motion, False)
                if enemies and all(abs(m["world_x"] - origin["world_x"]) > 118
                                   or abs(m["world_y"] - origin["world_y"]) > 36
                                   for m, _, _ in enemies.values()):
                    yield throw.Aim(1, throw.WATER, "末命零气，趁敌人尚远自饮神龙古水", 180)
        yield from super()._options(f, s, combat, motion, free, allow_menu=allow_menu)
