"""Shared live consumables and airborne defense for managed seats only."""
if __package__:
    from . import live_throw as throw, reactions
    from .live_deck import fragile_spear
    from .live_inventory import Items, WEILINGXIAN, WHITE_TIGER
    from .live_jump import Evasion
    from .live_special import SPEARS
    from .live_zhoutai import supply as gate_supply
    from .live_elephant import foot_supply
    from .live_foothold import Foothold
    from .live_tomb import fire_barrels
    from .live_crane import refill as crane_refill
    from .live_courtyard import screen as court_screen
    from .live_palace import flanked
    from .live_menghuo import can_drink
    from .live_offer import Offer, aligned
    from .pgm import B, C, DOWN, UP
else:
    import live_throw as throw
    import reactions
    from live_deck import fragile_spear
    from live_inventory import Items, WEILINGXIAN, WHITE_TIGER
    from live_jump import Evasion
    from live_special import SPEARS
    from live_zhoutai import supply as gate_supply
    from live_elephant import foot_supply
    from live_foothold import Foothold
    from live_tomb import fire_barrels
    from live_crane import refill as crane_refill
    from live_courtyard import screen as court_screen
    from live_palace import flanked
    from live_menghuo import can_drink
    from live_offer import Offer, aligned
    from pgm import B, C, DOWN, UP


def field(s, challenge):
    """Only a fight. Leave votes, breakable objectives and route jumps alone."""
    if any(s.get(k) for k in ("prompt", "transition", "position_suspended", "horse_race", "exit_hint")):
        return False
    if challenge:
        return s.get("chapter_signal") == 8
    ch, phase, sec = (s.get(k) for k in ("chapter", "phase_byte", "section_signal"))
    if not ch or s.get("fire_sites") or (s.get("dam") or {}).get("stage", 3) < 3:
        return False
    if ch == 1:
        return not s.get("boss") and sec in (0, 1)
    if ch == 2:
        return phase in (0, 2, 5) and not (phase == 0 and sec == 0)
    if ch == 3:
        # Guard the elder, gun chest, rim guard and the two water outlets.
        return phase == 1 and (sec in (1, 2, 3) or bool(s.get("boss"))) and not (
            (s.get("well") or {}).get("entry_arrow") and not s.get("boss"))
    return not (s.get("fire_cave") or s.get("wei_ship") or s.get("wu_ship"))


def final_crossfire(s, combat, motion, origin):
    """Don't start a throw between the two attacking officers.

    Either nameplate can blink out. Check both bodies, including the one
    behind the thrower, before trusting a clear forward line to the target.
    """
    if (s.get("chapter_signal"), s.get("phase_byte")) != (6, 8):
        return False
    sides = {}
    for slot in range(28, 36):
        actor = combat.get(slot, {})
        role = actor.get("role")
        if role not in (9, 22) or not actor.get("hp"):
            continue
        feet = motion.get(slot, {})
        if (not throw.positioned(feet) or feet["mode"] != 3
                or abs(feet["world_y"] - origin["world_y"]) > 32):
            continue
        dx = feet["world_x"] - origin["world_x"]
        if abs(dx) <= 165:
            sides[role] = dx
    return 9 in sides and 22 in sides and sides[9]*sides[22] < 0


def actors(s, combat, managed, roster):
    result = {}
    for i, (character, role) in reactions.identified_players(s).items():
        actor = combat.get(35+i, {})
        p = s["players"][i]
        if (i in managed and actor.get("role") == actor.get("form") == role
                and (not roster or roster.get(i) == (character, role))
                and not p.get("form_hint") and type(actor.get("hp")) is int and actor["hp"] > 0
                and type(p.get("lives_with_current")) is int and p["lives_with_current"] > 0):
            result[i] = character, role, p["lives_with_current"]
    return result


def lone_spear(s, combat):
    """Only the last Blood Zhao Yun on the approach to the Red Cliffs fork."""
    p = s.get("players", {}).get(2)
    actor = combat.get(37, {})
    return (s.get("chapter") == 4 and s.get("phase_byte") == 0 and s.get("section_signal") in (0, 1)
            and not any(s.get(k) for k in ("prompt", "exit_hint", "transition", "position_suspended",
                                           "pause_combat", "boss", "second_boss"))
            and p and set(s["players"]) == {2} and not any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
            and p.get("lives_with_current") == 1 and p.get("character_id") == 11
            and p.get("weapon_id_hint") in SPEARS and actor.get("role") == actor.get("form") == 13
            and 0 < (actor.get("hp") or 0) <= 72)


def _tiger_opening(s, combat, motion):
    """Sun Quan has landed, but the first attack has not started."""
    if ((s.get("chapter"), s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal"))
            != (5, 7, 3, 5) or set(s.get("players", {})) != {2}
            or (s.get("boss") or {}).get("name") != "孙权"
            or any(s.get(k) for k in ("transition", "prompt", "exit_hint", "position_suspended",
                                      "chests", "second_boss", "pause_combat"))):
        return False
    p, hero, enemy = s["players"][2], combat.get(37, {}), combat.get(28, {})
    me, boss = motion.get(37, {}), motion.get(28, {})
    return (p.get("character_id") == 11 and p.get("lives_with_current") == 1
            and p.get("gauge_full") == 0 and p.get("weapon_id_hint") == "0x0243"
            and hero.get("role") == hero.get("form") == 13 and 0 < (hero.get("hp") or 0) <= 40
            and not any(combat.get(i, {}).get("hp") for i in (36, 38, 39))
            and enemy.get("role") == enemy.get("form") == 9 and enemy.get("hp") == 1408
            and throw.standing(p, me) and throw.positioned(boss) and boss["mode"] == 2
            and not boss["vertical_offset"] and abs(me["world_x"] - boss["world_x"]) <= 180
            and abs(me["world_y"] - boss["world_y"]) <= 40
            and throw.item_ready(s, 2, WHITE_TIGER, 1) and (throw.bag(p) or {}).get(WHITE_TIGER) == 1)


def _herb_break(s, combat, motion, seat=2):
    """A cleared deck, or a lull on the approach to the Wu palace."""
    players = s.get("players") or {}
    if set(players) != {seat} or seat not in (1, 2):
        return False
    p, actor, feet = players[seat], combat.get(35+seat, {}), motion.get(35+seat, {})
    fleet = s.get("chapter") == 4 and s.get("phase_byte") not in (None, 0, 1)
    if seat == 1:
        if not fleet or s.get("phase_byte") not in (7, 10):
            return False
        who, role, weapons = 5, 5, ("0x0248",)
    else:
        palace = (s.get("chapter") == 5 and s.get("chapter_signal") == 7 and s.get("phase_byte") == 1
                  and s.get("section_signal") in (2, 3) and p and p.get("weapon_id_hint") == "0x0243")
        if not (fleet or palace):
            return False
        who, role, weapons = 11, 13, SPEARS
    if (not reactions.ready(p) or p.get("character_id") != who or p.get("lives_with_current") != 1
            or p.get("weapon_id_hint") not in weapons or not p.get("panel_closed")
            or actor.get("role") != role or actor.get("form") != role
            or any(combat.get(k, {}).get("hp") for k in range(36, 40) if k != 35+seat)
            or not throw.standing(p, feet)
            or any(s.get(k) for k in ("prompt", "transition", "position_suspended", "pause_combat",
                                      "boss", "second_boss", "edge_attacks", "hit_lanes", "exit_hint",
                                      "enemies", "chests"))
            or type(s.get("timer_hint")) is not int or s["timer_hint"] <= 7):
        return False
    hp, width = actor.get("hp"), p.get("hp_width")
    if (type(hp) is not int or type(width) is not int or not 0 < hp <= 24
            or width - hp < 30 or (throw.bag(p) or {}).get(WEILINGXIAN) != 1):
        return False
    # Enemy slots from the previous deck can remain alive well outside view.
    # A live nearby, unplaced or wrapped body still blocks the inventory wheel.
    for k in range(28, 36):
        if not combat.get(k, {}).get("hp"):
            continue
        pos = motion.get(k, {})
        if (not throw.positioned(pos) or not 0 <= pos["world_x"] < 32768
                or abs(pos["world_x"] - feet["world_x"]) < 470):
            return False
    return True


def _fan_of_blades(s, combat, motion, allow_menu):
    """Give the last swordsman time to build gauge on the road to Red Cliffs."""
    players = s.get("players", {})
    p, me, feet = players.get(1), combat.get(36, {}), motion.get(36, {})
    if (s.get("chapter") != 4 or s.get("phase_byte") != 0 or set(players) != {1}
            or not reactions.ready(p) or not throw.standing(p, feet) or not p.get("panel_closed")
            or p.get("character_id") != 5 or p.get("lives_with_current") != 1
            or p.get("weapon_id_hint") != "0x0248" or p.get("gauge_full") not in (0, 1)
            or me.get("role") != 5 or me.get("form") != 5 or not me.get("hp")
            or any(combat.get(i, {}).get("hp") for i in (37, 38, 39))
            or any(s.get(k) for k in ("prompt", "pause_combat", "exit_hint", "transition",
                                       "position_suspended", "boss", "second_boss", "chests"))
            or not allow_menu and p.get("hud_item_id") != throw.LOTUS
            or not (throw.bag(p) or {}).get(throw.LOTUS)):
        return
    left = reactions.face_left(s, p)
    if left is None:
        return
    # On a last life a crowd of mounted enemies can hit before a wheel
    # selection finishes. Start selecting while the first is still approaching.
    heavy_charge = (me["hp"] <= 48 and sum(
        combat.get(k, {}).get("role") == 52 and (combat[k].get("hp") or 0) >= 18
        for k in range(28, 36)) >= 3)
    targets = []
    for k in range(28, 36):
        foe, body = combat.get(k, {}), motion.get(k, {})
        if (foe.get("role") not in (52, 53, 63) or not foe.get("hp") or not throw.positioned(body)
                or body["mode"] not in (1, 2, 3, 6) or abs(body["vertical_offset"]) > 48):
            continue
        dx = body["world_x"] - feet["world_x"]
        reach = 270 if heavy_charge and foe["role"] == 52 else 222
        if (left == (dx < 0) and abs(dx) <= reach and abs(body["world_y"] - feet["world_y"]) <= 48):
            targets.append((abs(dx), k))
    if targets:
        distance, slot = min(targets)
        # A nearly defeated scout can still be screening an incoming group.
        support = any(k != slot and combat.get(k, {}).get("role") in (52, 53, 63)
                      and (combat[k].get("hp") or 0) >= 18
                      and throw.positioned(motion.get(k, {}))
                      and 0 < (feet["world_x"] - motion[k]["world_x"]) * (1 if left else -1) <= 370
                      for k in range(28, 36))
        if distance >= 38 and (combat[slot]["hp"] >= 18 or support):
            return throw.Aim(1, throw.LOTUS, "普通孔明用铁莲花拦截冲锋", 275, (slot,))


def _gate_smoke(s, combat, motion, terrain, allow_menu):
    """Stop two approaching archers on the dry road before Zhou Tai arrives."""
    p = (s.get("players") or {}).get(2)
    hero, me = motion.get(37, {}), combat.get(37, {})
    ground = terrain.get(2) or {}
    if ((s.get("chapter"), s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal"))
            != (5, 7, 0, 0) or not p or set(s["players"]) != {2}
            or p.get("character_id") != 11 or p.get("weapon_id_hint") != "0x0243"
            or p.get("lives_with_current") != 1 or p.get("gauge_full") != 0
            or not p.get("panel_closed") or not throw.standing(p, hero)
            or me.get("role") != 13 or me.get("form") != 13 or not 0 < (me.get("hp") or 0) <= 24
            or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
            or any(s.get(k) for k in ("prompt", "transition", "position_suspended", "pause_combat",
                                      "boss", "second_boss", "exit_hint", "chests"))
            or ground.get("ripple_frames") != 0 or ground.get("terrain") == "water_cue"
            or not s.get("sprites") or any(row[-1] in throw.RIPPLES for row in s["sprites"] if len(row) == 7)
            or not allow_menu and p.get("hud_item_id") != throw.SMOKE
            or not (throw.bag(p) or {}).get(throw.SMOKE)):
        return
    slots = []
    support = False
    for k in range(28, 36):
        foe, body = combat.get(k, {}), motion.get(k, {})
        if not foe.get("hp") or not throw.positioned(body):
            continue
        if foe.get("role") == 36:
            return
        if foe.get("role") == 53:
            support = True
        if (foe.get("role") == 60 and abs(body["world_x"] - hero["world_x"]) <= 405
                and abs(body["world_y"] - hero["world_y"]) <= 32):
            slots.append(k)
    if support and len(slots) >= 2:
        # A single throw cannot screen shooters on both sides of the player.
        gaps = [motion[k]["world_x"] - hero["world_x"] for k in slots]
        if min(gaps) > 0 or max(gaps) < 0:
            return throw.Aim(2, throw.SMOKE, "血赵云用烟雾弹拦截南郡弓兵", 400, tuple(slots))


def _approaching_archers(s, combat, motion):
    """Intercept a pair entering together before they split behind the spear."""
    players = s.get("players") or {}
    p, me, feet = players.get(2), combat.get(37, {}), motion.get(37, {})
    if (s.get("chapter") != 5 or s.get("chapter_signal") != 7 or s.get("phase_byte") != 0
            or s.get("section_signal") != 0 or set(players) != {2} or not reactions.ready(p)
            or not throw.standing(p, feet) or p.get("character_id") != 11
            or p.get("weapon_id_hint") not in SPEARS or p.get("lives_with_current") != 1
            or p.get("gauge_full") != 0 or me.get("role") != 13 or me.get("form") != 13
            or not 0 < (me.get("hp") or 0) <= 72
            or any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
            or any(s.get(k) for k in ("prompt", "transition", "position_suspended", "pause_combat",
                                      "boss", "second_boss", "hit_lanes", "exit_hint", "chests"))):
        return
    count = (throw.bag(p) or {}).get(throw.LOTUS, 0)
    if count < 2 or not throw.item_ready(s, 2, throw.LOTUS, count):
        return
    left = reactions.face_left(s, p)
    slots = []
    for k in range(28, 36):
        foe, body = combat.get(k, {}), motion.get(k, {})
        if not foe.get("hp") or not throw.positioned(body):
            continue
        dx, dy = body["world_x"] - feet["world_x"], body["world_y"] - feet["world_y"]
        if abs(dx) < 93 and abs(dy) <= 22 and body["mode"] in (2, 3, 6):
            return
        if (foe.get("role") == 60 and body["mode"] == 1 and not body["vertical_offset"]
                and 44 <= abs(dx) <= 225 and abs(dy) < 30 and left == (dx < 0)):
            slots.append(k)
    if len(slots) >= 2:
        return throw.Aim(2, throw.LOTUS, "拦截同线入场的弓兵", 276, tuple(slots))


def _distant_wave(combat, motion):
    """Count new troops before they finish appearing. Recheck when the wheel closes."""
    origin = motion.get(37, {})
    count = 0
    for k, actor in combat.items():
        if not 28 <= k <= 35 or not actor.get("hp"):
            continue
        body = motion.get(k, {})
        if not throw.positioned(body):
            return False
        if (abs(body["world_x"]-origin["world_x"]) <= 185
                and abs(body["world_y"]-origin["world_y"]) <= 40):
            return False
        if actor.get("role") in (52, 63):
            count += 1
    return count >= 2


def _rider_pair(s, combat):
    """Last-life partners approaching Red Cliffs without a thunder reserve."""
    players = s.get("players") or {}
    if ((s.get("chapter"), s.get("phase_byte"), s.get("section_signal")) != (4, 0, 0)
            or set(players) != {1, 2}
            or any(s.get(k) for k in ("prompt", "exit_hint", "transition", "position_suspended",
                                       "pause_combat", "boss", "second_boss"))):
        return False
    for i, who, role, ceiling, weapon in ((1, 5, 5, 36, "0x0248"), (2, 11, 13, 54, "0x0243")):
        p, actor = players[i], combat.get(35+i, {})
        if (not p or p.get("character_id") != who or p.get("lives_with_current") != 1
                or p.get("weapon_id_hint") != weapon or p.get("open_panel")
                or actor.get("role") != role or actor.get("form") != role
                or not 0 < (actor.get("hp") or 0) <= ceiling):
            return False
    return players[1].get("gauge_full") == 0


def _rider_drink(s, combat, motion):
    """Don't spend the last bottle on one rider, or open a wheel beside the scholar."""
    if not _rider_pair(s, combat) or s["players"][2].get("gauge_full") != 0:
        return False
    partner = motion.get(36, {})
    if not throw.positioned(partner) or not _distant_wave(combat, motion):
        return False
    horses = 0
    for k in range(28, 36):
        actor = combat.get(k, {})
        if not actor.get("hp"):
            continue
        b = motion[k]
        if (abs(b["world_x"] - partner["world_x"]) <= 185
                and abs(b["world_y"] - partner["world_y"]) <= 40):
            return False
        horses += actor.get("role") == 52
    return horses >= 2


class Tactics:
    """Use after Defense.poll and before new attacks. Finish with real pads."""

    solo_mission = False

    def __init__(self, *, challenge=False, mission=False, recruit_zhang_he=False, last_spear=False):
        self.challenge, self.mission = challenge, mission
        self.last_spear = mission and last_spear and not challenge and not recruit_zhang_he
        self.rider_refilled = False
        self.bridge_refill = self.bridge_water_only = False
        # An intentional route choice. A compatible hero or a visible bottle
        # alone is no reason to buy a second fight for 234 HP.
        self.recruit_zhang_he = mission and recruit_zhang_he
        self.frame = self.room = None
        self.items = Items()
        self.jump = Evasion()
        self.offer = Offer()
        self.events = self.items.events
        self.moves = {}
        self.prior = {}
        self.sidesteps = {}

    def report(self):
        return dict(inventory=dict(self.items.stats), evasion=dict(self.jump.stats))

    def _fight_water(self, f, s, combat, motion, free, allow_menu, *, ship=False):
        """Only self-use a single bottle in a gap. A partner's stock is never pooled."""
        lead = combat.get(28, {})
        room = (s.get("chapter"), s.get("phase_byte"))
        role = 35 if ship else 32
        if (not self.last_spear or (room != (4, 10) if ship else not self.bridge_refill or room != (3, 1))
                or s.get("section_signal") not in (3, 4, 5, 6)
                or any(s.get(k) for k in ("transition", "pause_combat", "prompt", "position_suspended"))
                or lead.get("role") != role or lead.get("form") != role or (lead.get("hp") or 0) <= 1):
            return
        visible = throw.targets(s, combat, motion, False)
        if not visible:
            return
        for i in sorted(free):
            p, me = s["players"].get(i), motion.get(i+35, {})
            if (i not in (1, 2) or not reactions.ready(p) or not throw.standing(p, me)
                    or not p.get("panel_closed") or p.get("lives_with_current") != 1
                    or type(p.get("gauge_full")) is not int or p["gauge_full"] not in (0, 1)
                    or (throw.bag(p) or {}).get(throw.WATER) != 1
                    or f < self.items.wait.get((i, throw.WATER), 0)
                    or not allow_menu and p.get("hud_item_id") != throw.WATER):
                continue
            distance = 120 if ship else 80
            if all(abs(b["world_x"] - me["world_x"]) > distance or abs(b["world_y"] - me["world_y"]) > 32
                   for b, _, _ in visible.values()):
                enemy = "甘宁" if ship else "张郃"
                yield throw.Aim(i, throw.WATER, f"末命错线，{enemy}战自饮补气", 331-i)

    def _ship_supplies(self, f, s, combat, motion, free, allow_menu):
        players = s.get("players", {})
        if (not self.last_spear or set(players) != {1, 2}
                or (s.get("chapter"), s.get("phase_byte")) != (4, 10)
                or any(players[i].get("character_id") != char or players[i].get("lives_with_current") != 1
                       or combat.get(i+35, {}).get("role") != role or combat[i+35].get("form") != role
                       or not combat[i+35].get("hp") for i, char, role in ((1, 5, 5), (2, 11, 13)))):
            return
        if combat.get(28, {}).get("role") == 35 and combat[28].get("hp"):
            yield from self._fight_water(f, s, combat, motion, free, allow_menu, ship=True)
            return
        # The rail is a short lull before the boss arrives. One player
        # heals at a time. Recheck the visible wave before pressing D.
        yield from self._herb_gap(f, s, combat, motion, free, allow_menu, 1)

    def _herb_gap(self, f, s, combat, motion, free, allow_menu, seat):
        p, hp = s["players"][seat], combat[35+seat]["hp"]
        if (seat not in free or hp > 30 or (p.get("hp_width") or 0) < hp+30
                or not reactions.ready(p) or not throw.standing(p, motion.get(35+seat, {}))
                or not p.get("panel_closed") or (throw.bag(p) or {}).get(WEILINGXIAN) != 1
                or f < self.items.wait.get((seat, WEILINGXIAN), 0)
                or not allow_menu and p.get("hud_item_id") != WEILINGXIAN
                or any(s.get(k) for k in ("enemies", "edge_attacks", "hit_lanes", "boss", "second_boss",
                                          "prompt", "transition", "pause_combat", "position_suspended"))
                or throw.targets(s, combat, motion, False)):
            return
        who = "血赵云" if seat == 2 else "普通孔明"
        yield throw.Aim(seat, WEILINGXIAN, f"吴船两席末命，空档为{who}恢复体力", 341)

    def _options(self, f, s, combat, motion, free, *, allow_menu=True):
        if s.get("pause_combat") or not free or f < self.items.cool:
            return
        if any(p.get("open_panel") for p in s.get("players", {}).values()):
            return
        if self.bridge_refill:
            yield from self._fight_water(f, s, combat, motion, free, allow_menu)
            if self.bridge_water_only:
                return
        if self.last_spear and 2 in free and fragile_spear(s, combat):
            yield from self._herb_gap(f, s, combat, motion, free, allow_menu, 2)
        if s.get("chapter") == 4 and s.get("phase_byte") == 10:
            if self.last_spear and 2 in free:
                if not self.items.boosted and f >= self.items.wait.get((2, throw.SUN), 0):
                    boost = self.items.stern.boost(s, combat, motion, allow_menu=allow_menu)
                    if boost:
                        yield boost
                aim = self.items.stern.choose(s, combat, motion)
                if (aim and f >= self.items.wait.get((2, aim.code), 0)
                        and (allow_menu or s["players"][2].get("hud_item_id") == aim.code)):
                    yield aim
                if (self.items.stern.returned and self.items.stern.supplied(s, combat)
                        and motion.get(28, {}).get("mode") in (2, 8)):
                    yield from self._fight_water(f, s, combat, motion, {2}, allow_menu, ship=True)
            yield from self._ship_supplies(f, s, combat, motion, free, allow_menu)
        if self.last_spear and 2 in free and flanked(s, combat, motion):
            return
        if self.last_spear and len(s.get("players", {})) == 1:
            seat = next(iter(s["players"]))
            if (seat in free and _herb_break(s, combat, motion, seat)
                    and f >= self.items.wait.get((seat, WEILINGXIAN), 0)
                    and (allow_menu or s["players"][seat].get("hud_item_id") == WEILINGXIAN)):
                place = "船上" if s["chapter"] == 4 else "南郡殿前"
                who = "普通孔明" if seat == 1 else "血赵云"
                yield throw.Aim(seat, WEILINGXIAN, f"{place}暂时安全，{who}恢复体力", 300)
        if self.last_spear and s.get("chapter") == 3:
            for seat, who in ((1, "普通孔明"), (2, "血赵云")):
                if seat not in free or not can_drink(s, combat, motion, seat):
                    continue
                p = s["players"][seat]
                if (p.get("gauge_full") in (0, 1) and (throw.bag(p) or {}).get(throw.WATER) == 1
                        and f >= self.items.wait.get((seat, throw.WATER), 0)
                        and (allow_menu or p.get("hud_item_id") == throw.WATER)
                        and (seat == 1 or p.get("panel_closed"))
                        and reactions.ready(p) and throw.standing(p, motion.get(seat+35, {}))):
                    yield throw.Aim(seat, throw.WATER, f"{who}独战孟获，远离敌人后自饮", 160 if seat == 1 else 344)
        if self.last_spear and 2 in free and _rider_pair(s, combat):
            p = s["players"][2]
            if ((throw.bag(p) or {}).get(throw.WATER) == 1
                    and f >= self.items.wait.get((2, throw.WATER), 0)
                    and (allow_menu or p.get("hud_item_id") == throw.WATER)
                    and p.get("panel_closed") and reactions.ready(p)
                    and throw.standing(p, motion.get(37, {})) and _rider_drink(s, combat, motion)):
                yield throw.Aim(2, throw.WATER, "双人零气，骑兵尚远，血赵云先自饮", 320)
        if self.last_spear and 2 in free and lone_spear(s, combat):
            p = s["players"][2]
            # The mounted wave needs one bar for a sweep and one in reserve.
            # A lone survivor with only one bar cannot intercept the charge.
            bars = p.get("gauge_full")
            if (type(bars) is int and bars in (0, 1) and (throw.bag(p) or {}).get(throw.WATER) == 1
                    and f >= self.items.wait.get((2, throw.WATER), 0)
                    and (allow_menu or p.get("hud_item_id") == throw.WATER)
                    and p.get("panel_closed") and reactions.ready(p)
                    and throw.standing(p, motion.get(37, {})) and _distant_wave(combat, motion)):
                note = "兵群尚远，血赵云仅剩一格气时自饮" if bars else "兵群尚远，血赵云零气自饮"
                yield throw.Aim(2, throw.WATER, note, 280)
        if self.last_spear and 1 in free and f >= self.items.wait.get((1, throw.LOTUS), 0):
            aim = _fan_of_blades(s, combat, motion, allow_menu)
            if aim:
                yield aim
        if (self.last_spear and 2 in free and s.get("chapter") == 5
                and f >= self.items.wait.get((2, throw.SMOKE), 0)):
            aim = _gate_smoke(s, combat, motion, self.items.terrain, allow_menu)
            if aim:
                yield aim
        if self.last_spear and 2 in free and f >= self.items.wait.get((2, throw.LOTUS), 0):
            aim = _approaching_archers(s, combat, motion)
            if aim:
                yield aim
        if (self.last_spear and 2 in free and f >= self.items.wait.get((2, WHITE_TIGER), 0)
                and _tiger_opening(s, combat, motion)):
            yield throw.Aim(2, WHITE_TIGER, "零气，孙权落地尚未出招", 290, (28,))
        if self.last_spear and 2 in free and s.get("chapter") == 6 and s.get("phase_byte") == 8:
            aim = court_screen(s, combat, motion, self.items.terrain, allow_menu)
            if aim and f >= self.items.wait.get((2, aim.code), 0):
                yield aim
        if self.last_spear and 2 in free and s.get("chapter") == 6 and s.get("phase_byte") == 2:
            if f >= self.items.wait.get((2, throw.WATER), 0):
                aim = crane_refill(s, combat, motion, allow_menu)
                if aim:
                    yield aim
            if f >= self.items.wait.get((2, throw.FIRE), 0):
                aim = fire_barrels(s, combat, motion, self.items.terrain, allow_menu)
                if aim:
                    yield aim
        if self.last_spear and 2 in free and s.get("chapter") == 6 and s.get("phase_byte") == 4:
            aim = Foothold.bead_on_landing(s, combat, motion, allow_menu)
            if aim and f >= self.items.wait.get((2, aim.code), 0):
                yield aim
        if self.last_spear and 2 in free and s.get("chapter") == 6 and s.get("boss"):
            aim = foot_supply(s, combat, motion, allow_menu)
            if aim and f >= self.items.wait.get((2, aim.code), 0):
                yield aim
        if self.last_spear and 2 in free and s.get("chapter") == 5 and s.get("boss"):
            aim = gate_supply(s, combat, motion, allow_menu)
            if aim and f >= self.items.wait.get((2, aim.code), 0):
                yield aim
        enemies = throw.targets(s, combat, motion, self.challenge)
        if not enemies:
            return
        boss = any(t[1] for t in enemies.values())
        for i in sorted(free):
            p = s["players"][i]
            origin = motion.get(35+i, {})
            if not throw.standing(p, origin):
                continue
            inv = throw.bag(p)
            if not inv or final_crossfire(s, combat, motion, origin):
                continue
            # Solo keeps the reserve for later fights. In a recruitment run
            # another seat can drink after the verified handoff.
            if (boss and inv.get(throw.WATER) and p.get("gauge_full") == 0
                    and f >= self.items.wait.get((i, throw.WATER), 0)
                    and (self.challenge or self.offer.accepted or (s.get("chapter") or 0) >= 4)
                    and reactions.ready(p) and p.get("panel_closed")
                    and all(abs(m["world_x"]-origin["world_x"]) > 165
                            or abs(m["world_y"]-origin["world_y"]) > 45 for m, _, _ in enemies.values())
                    and (allow_menu or p.get("hud_item_id") == throw.WATER)):
                yield throw.Aim(i, throw.WATER, "首领在场，零气且有退路", 160)
            # Keep Sun Tzu for a coordinated burst in a later encounter.
            # A distant Zhang He spin alone never justifies spending the book.
            for aim in throw.choices(i, s, combat, motion, enemies, self.items.terrain,
                                     challenge=self.challenge, allow_menu=allow_menu):
                if f < self.items.wait.get((i, aim.code), 0):
                    continue
                if self.mission:
                    # Without a partner, a low-value throw can interrupt the
                    # approach to a meal and leave the player open on recovery.
                    if self.solo_mission and not boss and (
                            len(aim.slots) < 2 or aim.code == throw.SMOKE and len(enemies) < 3):
                        continue
                    # A lone hero has no cover during either selection or
                    # recovery. Save these throws for the waves on approach.
                    if (self.solo_mission and boss and aim.code in (throw.FIRE, throw.SMOKE)
                            and (s.get("chapter") or 0) >= 5):
                        continue
                    # A spare stack may pay for a clean shot at one healthy soldier.
                    if not boss and len(aim.slots) < 2 and not (
                            aim.code in (throw.GOLD, throw.FIRE, throw.SMOKE)
                            and inv.get(aim.code, 0) >= 3 and (s.get("chapter") or 0) >= 3
                            and (p.get("hud_item_id") == aim.code or len(inv) >= 6)
                            and all(enemies[k][2].get("hp", 0) >= 20 and enemies[k][0]["mode"] == 2
                                    for k in aim.slots)):
                        continue
                    # Avoid knocking an enemy out of a partner's melee chain.
                    # Actual feet are safer than a screen-space box in a crowd.
                    if any(other != 35+i and actor.get("hp") and
                           throw.positioned(motion.get(other, {})) and
                           abs(motion[k]["world_x"] - motion[other]["world_x"]) <= 105 and
                           abs(motion[k]["world_y"] - motion[other]["world_y"]) <= 22
                           for other, actor in combat.items() if 36 <= other <= 39
                           for k in aim.slots):
                        continue
                    # Meng You can leave the sprite list during a charge.
                    # Don't open a wheel for infantry while he's still active.
                    rider = combat.get(28, {})
                    if (s.get("chapter") == 6 and s.get("phase_byte") == 0
                            and p.get("hud_item_id") != aim.code and 28 not in aim.slots
                            and rider.get("role") in (42, 45) and (rider.get("hp") or 0) > 1):
                        continue
                    # A wheel occupies both partners' attention while the
                    # enemies continue advancing. No mid-wave wheel without
                    # a clear approach and a safe partner.
                    if p.get("hud_item_id") != aim.code and (len(enemies) > 2 or any(
                            36 <= k <= 39 and k != i+35 and player.get("hp")
                            and motion.get(k, {}).get("mode") != 2
                            for k, player in combat.items())):
                        continue
                    if s.get("chapter") == 1 and aim.code != throw.LOTUS:
                        continue
                    if any(t.get("item_id") in (throw.WATER, throw.FIRE) for t in s.get("drops", ())):
                        continue
                    if s.get("chapter") == 3 and s.get("phase_byte") == 1:
                        if not boss and (origin["world_x"] >= 1440 or s.get("section_signal") == 3):
                            continue
                        if combat.get(28, {}).get("role") == 32:
                            if (combat[28].get("hp") or 0) < 90 or self.offer.accepted:
                                continue
                            if combat[35+i]["role"] == 13 and (p.get("gauge_full") or 0) >= 2:
                                continue
                yield aim

    def _sidestep(self, f, s, c, m, ids, available):
        # Step off a threatened line, not into an automatic follow-up
        # throw. Re-evaluate the original attack, body and item each tick.
        for i, (until, owner, slot, role, key, start_y) in list(self.sidesteps.items()):
            enemy, foe = c.get(slot, {}), m.get(slot, {})
            p, me = s["players"].get(i, {}), m.get(35+i, {})
            if (i not in available or ids.get(i) != owner
                    or not throw.standing(p, me) or not p.get("panel_closed")
                    or p.get("hud_item_id") != throw.LOTUS or not enemy.get("hp")
                    or enemy.get("role") != role or not throw.positioned(foe)
                    or foe["mode"] not in (2, 3)
                    or not (-54 if role == 48 else -18) <= foe["vertical_offset"] <= 18
                    or (foe["mode"] == 2 and abs(me["world_y"]-start_y) >= 28)
                    or abs(foe["world_x"]-me["world_x"]) > 145
                    or abs(foe["world_y"]-me["world_y"]) >= 42):
                del self.sidesteps[i]
                continue
            if f >= until:
                del self.sidesteps[i]
                if foe["mode"] == 3 and abs(me["world_y"]-start_y) < 28:
                    wait = self.items.wait
                    wait[i, throw.LOTUS] = max(f+12, wait.get((i, throw.LOTUS), 0))
                continue
            self.moves[i] = key, "暂缓铁莲花，错开来攻脚线"

    @staticmethod
    def _can_refill(s, motion, ids):
        # A safe zero-gauge pickup route. Reserve Kongming's bottle and
        # never drop one at the boss in place of a self-use.
        if (s.get("chapter") != 3 or s.get("phase_byte") != 5 or set(ids) != {1, 2}
                or ids[1][:2] != (5, 5) or ids[2][:2] != (11, 13)
                or any(s.get(k) for k in ("enemies", "boss", "second_boss", "chests", "transition",
                                          "position_suspended", "prompt", "pause_combat"))):
            return False
        p = s["players"]
        return (p[2].get("gauge_full") == 0 and p[2].get("weapon_id_hint") == "0x0243"
                and throw.standing(p[2], motion.get(37, {}))
                and all(p[i].get("panel_closed") and not p[i].get("open_panel")
                        and (throw.bag(p[i]) or {}).get(throw.WATER) == 1 for i in (1, 2)))

    def poll(self, f, s, combat, motion, guard, guarding, managed, *, busy=(), protected=False,
             well_exit=False):
        managed = set(managed)
        # A role-specific action can win the pad after the common guard
        # has proposed a lane change. Never resume a discarded sidestep
        # halfway through the overhead axe's swing.
        self.axe_requests = []
        close = getattr(guard, "close", None)
        if close and guarding:
            for seat, key in guarding.items():
                held = close.plans.get(seat)
                if seat in managed and held and held[1].role == 39:
                    self.axe_requests.append((close, seat, key))
        room = s.get("chapter_signal"), s.get("phase_byte")
        if self.frame != f-1 or room != self.room:
            self.items.reset(f)
            self.rider_refilled = False
            self.offer = Offer()
            self.prior.clear()
            self.sidesteps = {}
        self.frame, self.room = f, room
        if not hasattr(self, "sidesteps"):
            self.sidesteps = {}
        ids = actors(s, combat, managed, guard.roster)
        hurt = {i for i in ids if combat[i+35]["hp"] < self.prior.get(i, 0)}
        self.prior = {i: combat[35+i]["hp"] for i in ids}
        use = self.items
        pending = use.pending
        use.observe(f, s, combat, motion, ids, managed)
        if (self.last_spear and pending and not use.pending and pending.aim.seat == 2
                and pending.aim.code == throw.WATER and not pending.aim.give
                and _rider_pair(s, combat) and s["players"][2].get("gauge_full") == 5
                and any(e.get("event") == "库存确认" for e in use.events)):
            self.rider_refilled = True
        recruit = getattr(self, "recruit_zhang_he", False)
        if recruit:
            self.offer.observe(f, s, combat, motion, use)
        safe = field(s, self.challenge) and not protected
        eligible = managed - hurt if safe and not use.active else set()
        if guard.roster:
            eligible = {i for i in eligible if i not in s.get("players", {}) or i in ids}
        self.moves = moves = self.jump.poll(f, s, combat, motion, managed=managed,
                                           eligible=eligible, guard=guard, guarding=guarding,
                                           cover=self.last_spear and room == (7, 0) and s.get("chapter") == 5)
        for i, (_, reason) in moves.items():
            guard.reasons[i] = reason
        free = ids.keys() - hurt - guarding.keys() - moves.keys()
        if (well_exit and self.mission and not recruit and not protected and not busy
                and free == {1, 2} and not guarding):
            # Pickups are complete, with or without a change of weapon.
            # Reuse the normal item wheel, its receipt and any veto.
            if use.pending and use.pending.aim.code == throw.WATER:
                moves[2] = 0, "等神龙古水扣件"
                return moves
            if use.active and use.active.aim.code == throw.WATER and not use.active.aim.give:
                action = use.wheel(f, s, combat, ids, lambda _: self._can_refill(s, motion, ids))
            elif not use.active and self._can_refill(s, motion, ids):
                aim = throw.Aim(2, throw.WATER, "出井前零气自饮，普通孔明留一瓶", 160)
                action = use.start(f, s, combat, ids, aim)
            else:
                action = None
            if action is not None:
                moves[2] = action
                return moves
        if use.active:
            self.sidesteps.clear()
            i = use.active.aim.seat

            def valid(aim):
                if i not in free or protected or not throw.standing(s["players"][i], motion.get(35+i, {})):
                    return False
                if aim.give:
                    return recruit and self.offer.ready(f, s, combat, motion) and aligned(s, motion, i)
                return safe and any(not a.evade_from and a.code == aim.code and set(aim.slots).issubset(a.slots)
                                    for a in self._options(f, s, combat, motion, {i}, allow_menu=False))

            if i not in free or protected or (not safe and not use.active.aim.give):
                use.abort(f, "防守或任务接管")
            else:
                action = use.wheel(f, s, combat, ids, valid)
                if action is not None:
                    moves[i] = action
            return moves
        if self.sidesteps:
            movable = free - set(busy) if safe and not s.get("pause_combat") else set()
            self._sidestep(f, s, combat, motion, ids, movable)
            if self.sidesteps:
                return moves
        if not protected and (recruit or self.offer.dialogue is not None):
            available = {i: ids[i] for i in free}
            special = (self.offer.poll(f, s, combat, motion, available, use) if recruit
                       else self.offer.avoid_charge(s, combat, motion, available))
            if special:
                moves.update(special)
                return moves
        hold = use.wait_for_impact(f, combat, motion, free if safe else (), ids)
        if hold is not None and not s.get("pause_combat"):
            moves[hold[0]] = hold[1]
        if not safe or use.pending or moves or s.get("chests") or f < use.cool:
            return moves
        # No second commitment during another player's combo or manual wheel.
        available = free - set(busy)
        candidates = self._options(f, s, combat, motion, available,
                                   allow_menu=not guarding and not busy and f >= use.next_menu)
        options = []
        for aim in candidates:
            slot, i = aim.evade_from, aim.seat
            if not slot:
                options.append(aim)
                continue
            y = motion[35+i]["world_y"]
            dy = motion[slot]["world_y"]-y
            key = UP if dy > 0 or (not dy and y >= 190) else DOWN
            self.sidesteps[i] = f+28, ids[i], slot, combat[slot]["role"], key, y
        if self.sidesteps:
            self._sidestep(f, s, combat, motion, ids, available)
            return moves
        aim = max(options, key=lambda a: a.score, default=None)
        if aim:
            action = use.start(f, s, combat, ids, aim)
            if action is not None:
                moves[aim.seat] = action
        return moves

    def finish(self, f, pads):
        for close, seat, expected in getattr(self, "axe_requests", ()):
            if seat > len(pads) or pads[seat-1] != expected:
                close.plans.pop(seat, None)
        self.axe_requests = []
        for i, (_, _, _, _, key, _) in list(getattr(self, "sidesteps", {}).items()):
            if i > len(pads) or pads[i-1] != key:
                del self.sidesteps[i]
        self.items.finish(f, pads)
        self.jump.finish(pads)
        self.offer.finish(f, pads, self.events)
        for i, (key, label) in self.moves.items():
            if i <= len(pads) and key == pads[i-1]:
                if key == B:
                    self.events.append(dict(seat=i, move="跳跃避险", event="起跳按键", reason=label))
                elif key == B | C:
                    self.offer.sent = f
