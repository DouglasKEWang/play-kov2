"""Item receipts and the low pass over the deck after Gan Ning."""
if __package__:
    from . import live_throw as throw
    from .live_zhoutai import MILITIA, NAVAL
    from .pgm import DOWN, LEFT, RIGHT, UP
else:
    import live_throw as throw
    from live_zhoutai import MILITIA, NAVAL
    from pgm import DOWN, LEFT, RIGHT, UP


WU = "0x0226"


def _hero(s, combat, motion, *, max_bars=0, striking=False):
    players = s.get("players", {})
    p, body, hero = players.get(2), combat.get(37, {}), motion.get(37, {})
    if ((s.get("chapter"), s.get("phase_byte")) != (4, 10) or set(players) != {2}
            or any(s.get(k) for k in ("prompt", "pause_combat", "transition", "second_boss",
                                      "exit_hint", "position_suspended"))
            or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
            or not p or p.get("character_id") != 11 or p.get("lives_with_current") != 1
            or p.get("weapon_id_hint") != "0x0243" or not p.get("panel_closed")
            or type(p.get("gauge_full")) is not int or not 0 <= p["gauge_full"] <= max_bars
            or body.get("role") != 13 or body.get("form") != 13
            or not 0 < (body.get("hp") or 0) <= 44):
        return
    if striking:
        if (not throw.positioned(hero) or hero["mode"] != 3 or hero["vertical_offset"]
                or not throw.reactions.ready(p)):
            return
    elif not throw.standing(p, hero):
        return
    return p, hero


class Stern:
    """Reset with the item wheel on any gap or room change."""

    stranded = False
    banked = False

    def __init__(self):
        self.returned = False
        self.paid = None
        self.trail = None

    @property
    def intercept(self):
        return not self.returned and self.paid == MILITIA

    @staticmethod
    def supplied(s, combat):
        """Only a live, lone Blood Zhao Yun with a confirmed personal reserve."""
        players = s.get("players", {})
        body, lead = combat.get(37, {}), combat.get(28, {})
        if ((s.get("chapter"), s.get("phase_byte")) != (4, 10) or set(players) != {2}
                or any(s.get(k) for k in ("second_boss", "prompt", "transition", "exit_hint", "position_suspended"))
                or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
                or body.get("role") != 13 or body.get("form") != 13 or not 0 < (body.get("hp") or 0) <= 40
                or lead.get("role") != 35 or lead.get("form") != 35 or not 1 < (lead.get("hp") or 0) <= 704):
            return False
        p = players[2]
        stock = throw.bag(p) or {}
        return (p.get("character_id") == 11 and p.get("lives_with_current") == 1
                and p.get("weapon_id_hint") == "0x0243" and p.get("panel_closed") and not p.get("open_panel")
                and stock.get(throw.WATER) == 1 and bool(stock.get(throw.GOLD)))

    def _naval_opening(self, inventory, combat):
        """A returned spear can still run dry even after clearing the outer deck."""
        return (self.returned and not self.banked and not self.stranded and self.paid is None
                and 0 < (combat.get(37, {}).get("hp") or 0) <= 10
                and 215 < (combat.get(28, {}).get("hp") or 0) <= 704
                and inventory is not None and inventory.get(NAVAL) == 1
                and not inventory.get(throw.GOLD) and not inventory.get(throw.WATER))

    def valid(self, code, inventory, combat):
        boss, player = combat.get(28, {}), combat.get(37, {})
        if (inventory.get(code) != 1
                or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
                or player.get("role") != 13 or player.get("form") != 13
                or not 0 < (player.get("hp") or 0) <= 44
                or boss.get("role") != 35 or boss.get("form") != 35):
            return False
        hp = boss.get("hp") or 0
        if not self.returned:
            # A partner can fall without the spear ever clipping the deck edge.
            # Only the militia already at hand has time to act during this launch.
            return (self.paid is None and code == MILITIA and player["hp"] <= 8 and 1 < hp <= 176
                    and not inventory.get(throw.GOLD) and not inventory.get(throw.WATER))
        if code == NAVAL and not self.stranded:
            return self._naval_opening(inventory, combat)
        if self.stranded and 215 < hp <= 704 and player["hp"] <= 36:
            if code == NAVAL:
                return self.paid is None
            # Keep the militia for the normal finishing sequence if Wu
            # is still available. A pressed D is not a spent naval scroll.
            return (code == MILITIA and self.paid == NAVAL
                    and not inventory.get(NAVAL) and not inventory.get(WU))
        if code == WU:
            if self.banked and hp <= 45 and inventory.get(throw.GOLD):
                return False
            return self.paid in (None, NAVAL) and 1 < hp <= 215
        return code == MILITIA and self.paid == WU and not inventory.get(WU) and 1 < hp <= 85

    def boost(self, s, combat, motion, *, allow_menu):
        """Use the book before the first cast or while Gan Ning is high in the air."""
        pair = _hero(s, combat, motion, max_bars=2)
        foe, enemy = motion.get(28, {}), combat.get(28, {})
        if (not pair or self.paid or enemy.get("role") != 35 or enemy.get("form") != 35
                or not throw.positioned(foe) or not 215 < (enemy.get("hp") or 0) <= 704):
            return
        p, hero = pair
        stock = throw.bag(p)
        if (not p.get("position_valid") or not stock or stock.get(throw.SUN) != 1
                or stock.get(throw.WATER) or abs(foe["world_y"] - hero["world_y"]) > 36):
            return
        selected = throw.item_ready(s, 2, throw.SUN, 1)
        dx = foe["world_x"] - hero["world_x"]
        z, hp = foe["vertical_offset"], combat[37]["hp"]
        if (self.returned and self.stranded and hp <= 8 and p["gauge_full"] == 2
                and stock.get(throw.GOLD) and enemy["hp"] == 704 and foe["mode"] == 1
                and 165 <= dx <= 360 and -135 <= z < 0
                and (selected or allow_menu and z <= -65)):
            return throw.Aim(2, throw.SUN, "甘宁还在登船，血赵云准备接连出招", 310, (28,))
        if (selected and p["gauge_full"] == 1 and hp <= 36 and not stock.get(throw.GOLD)
                and foe["mode"] == 8 and z <= -90 and 160 <= abs(dx) <= 275):
            return throw.Aim(2, throw.SUN, "甘宁被打到远处高空，血赵云趁机增伤", 310, (28,))

    def choose(self, s, combat, motion):
        if self.paid == MILITIA:
            return
        early = self.stranded and (combat.get(28, {}).get("hp") or 0) > 215
        last_bar = early and self.paid is None and 0 < (combat.get(37, {}).get("hp") or 0) <= 8
        pair = _hero(s, combat, motion, max_bars=int(last_bar))
        foe = motion.get(28, {})
        if not pair or not throw.positioned(foe):
            return
        p, hero = pair
        bags = throw.bag(p)
        if not self.returned:
            if (bags and self.valid(MILITIA, bags, combat) and throw.item_ready(s, 2, MILITIA, 1)
                    and p.get("position_valid") and foe["mode"] == 8 and foe["vertical_offset"] <= -32
                    and 76 <= abs(foe["world_x"] - hero["world_x"]) <= 180
                    and abs(foe["world_y"] - hero["world_y"]) <= 24):
                return throw.Aim(2, MILITIA, "甘宁浮空，血赵云直接用选中的民兵策", 426, (28,))
            return
        code = MILITIA if self.paid == WU else WU
        if early:
            code = NAVAL if self.paid is None else MILITIA
        elif self._naval_opening(bags, combat):
            code = NAVAL
        if not bags or not self.valid(code, bags, combat):
            return
        dx = abs(foe["world_x"] - hero["world_x"])
        dy = abs(foe["world_y"] - hero["world_y"])
        if code == NAVAL and not early:
            # Start selecting near the landing, outside normal spear reach.
            if foe["mode"] == 8 and -28 <= foe["vertical_offset"] <= 0 and 180 <= dx <= 360 and dy <= 24:
                return throw.Aim(2, NAVAL, "血赵云零气，水兵策接甘宁落点", 426, (28,))
            return
        if early:
            if (foe["mode"] == 8 and dx <= 360 and dy <= 38
                    or code == MILITIA and foe["mode"] == 2 and 189 <= dx <= 384 and dy <= 45):
                reason = "甘宁受击，血赵云用水兵策接手" if code == NAVAL else "血赵云用民兵策接水兵策"
                return throw.Aim(2, code, reason, 426, (28,))
            return
        if code == WU and foe["mode"] == 8 and dx <= 360 and dy <= 30:
            return throw.Aim(2, code, "甘宁浮空，血赵云零气用吴子兵法", 420, (28,))
        if code == MILITIA and foe["mode"] in (2, 8) and 125 <= dx <= 390 and dy <= 38:
            return throw.Aim(2, code, "甘宁拉开，血赵云用民兵策接落点", 435, (28,))

    def low_pass(self, s, combat, motion, *, launching=False):
        """A same-lane low pass endangers the end of a long spear combo."""
        if (not self.returned or self.banked or self.stranded or self.paid != NAVAL
                or not 8 < (combat.get(37, {}).get("hp") or 0) <= 16):
            return False
        pair = _hero(s, combat, motion, striking=launching)
        lead, foe = combat.get(28, {}), motion.get(28, {})
        if (not pair or not pair[0].get("position_valid") or lead.get("role") != 35 or lead.get("form") != 35
                or not 215 < (lead.get("hp") or 0) <= 704 or not throw.positioned(foe) or foe["mode"] != 8):
            return False
        hero = pair[1]
        if not launching and (foe["vertical_offset"] > -36 or abs(foe["world_x"] - hero["world_x"]) < 128):
            return False
        for slot in range(29, 36):
            body, caster = combat.get(slot, {}), motion.get(slot, {})
            if (body.get("role") == body.get("form") == 44 and body.get("hp") and throw.positioned(caster)
                    and caster["mode"] == 1 and caster["vertical_offset"] == -80
                    and abs(caster["world_y"] - hero["world_y"]) <= 24):
                gap = abs(caster["world_x"] - hero["world_x"])
                if (launching and 145 <= gap <= 270) or (not launching and gap <= 144):
                    return True
        return False

    def retreat(self, s, combat, motion):
        """At the upper rail, do not chase a foot line above our walking limit."""
        after_naval = (self.paid == NAVAL and not self.banked and not self.stranded
                       and 0 < (combat.get(37, {}).get("hp") or 0) <= 10)
        if not self.returned or not (self.banked or after_naval) or not s.get("sprites"):
            return
        pair = _hero(s, combat, motion)
        lead, foe = combat.get(28, {}), motion.get(28, {})
        if (not pair or not pair[0].get("position_valid") or lead.get("role") != 35 or lead.get("form") != 35
                or not throw.positioned(foe) or foe["vertical_offset"] or foe["world_y"] > 177):
            return
        _, hero = pair
        dx, dy = foe["world_x"] - hero["world_x"], foe["world_y"] - hero["world_y"]
        poses = (0x3297A0, 0x329BB8, 0x329FBB, 0x32A3A8, 0x32A84B, 0x32AD2D)
        hp = lead.get("hp") or 0
        if after_naval:
            # A brief stagger can retain the draw pose before the swing resumes.
            if not (215 < hp <= 704 and foe["mode"] in (3, 8) and 12 <= abs(dx) <= 166 and -52 <= dy < 0):
                return
        elif not (1 < hp <= 215 and foe["mode"] == 3 and 12 <= abs(dx) <= 150 and -31 <= dy <= 0):
            return
        else:
            poses += (0x33F942,)
        if any(e.get("slot") == 1 and e.get("shape") in poses
               for e in (*s.get("enemies", ()), *s.get("edge_attacks", ()))):
            return DOWN | (RIGHT if dx < 0 else LEFT)

    def leave(self, f, s, combat, motion):
        # Do not chase loot back through a lingering cloud. Move only as
        # far as needed to clear the caster's lane. Stay clear for up to
        # four seconds, rechecking real enemies and the exit every tick.
        if (self.paid != MILITIA or not self.returned or combat.get(28, {}).get("hp")
                or not 8 < (combat.get(37, {}).get("hp") or 0) <= 30):
            return
        pair = _hero(s, combat, motion)
        if not pair:
            return
        _, hero = pair
        x, y = hero["world_x"], hero["world_y"]
        caster = None
        for slot in range(29, 36):
            body, foe = combat.get(slot, {}), motion.get(slot, {})
            if not body.get("hp"):
                continue
            if not throw.positioned(foe):
                return
            dx, dy = foe["world_x"] - x, foe["world_y"] - y
            if body.get("role") == body.get("form") == 44:
                if (foe["mode"] == 1 and foe["vertical_offset"] == -80
                        and 0 < dx <= 264 and 0 <= dy < 56):
                    caster = foe
            elif abs(dx) <= 270:
                return
        if self.trail is None and caster:
            self.trail = f + 240, caster["world_x"] + 64, caster["world_y"] - 66
        if self.trail and f < self.trail[0]:
            _, right, above = self.trail
            return (RIGHT if x < right else 0) | (UP if y > above else 0)
