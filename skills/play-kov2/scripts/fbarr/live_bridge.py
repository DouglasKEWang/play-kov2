"""Alternate pressure against Zhang He or Gan Ning, using separate fight state."""
from dataclasses import dataclass

if __package__:
    from .live_ganning import DRAW, SWING
    from .live_items import WATER, quantity
    from .live_moves import motion_key
    from .live_special import SPEARS
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left, ready
else:
    from live_ganning import DRAW, SWING
    from live_items import WATER, quantity
    from live_moves import motion_key
    from live_special import SPEARS
    from pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from reactions import face_left, ready


@dataclass(frozen=True)
class Attempt:
    start: int
    seat: int
    slot: int
    identity: tuple
    move: str
    side: int
    descending: bool = False


def spare_caster(players, combat, *, spear_lives=1):
    """Verify the wounded caster and the exact number of lives available to the spear."""
    if set(players) != {1, 2} or not combat:
        return False
    caster, spear = players[1] or {}, players[2] or {}
    return (caster.get("character_id") == 5 and spear.get("character_id") == 11
            and caster.get("lives_with_current") == 2 and spear.get("lives_with_current") == spear_lives
            and caster.get("gauge_full") in (1, 2, 3, 4) and spear.get("gauge_full") == 5
            and spear.get("weapon_id_hint") == "0x0243"
            and all(actor.get("role") == actor.get("form") == role
                    and low < (actor.get("hp") or 0) <= high
                    for actor, role, low, high in ((combat.get(36, {}), 5, 0, 16),
                                                   (combat.get(37, {}), 13, 16, 32)))
            and all(p.get("item_candidates") is not None and quantity(p, WATER) == 1
                    for p in (caster, spear)))


def tracked(body):
    return all(type(body.get(k)) is int for k in ("world_x", "world_y", "mode", "vertical_offset"))


def pick(i, p, slot, visible, s, combat, motion, *, checking=False, launcher=False,
         roles=(32, 41), requested=None):
    """Choose once. A wider follow-up check may only validate the original input."""
    me, hero = combat.get(35+i, {}), motion.get(35+i, {})
    actor, foe = combat.get(slot, {}), motion.get(slot, {})
    if (not ready(p) or p.get("character_id") != (5 if i == 1 else 11)
            or me.get("role") != (5 if i == 1 else 13) or me.get("form") != me["role"]
            or not me.get("hp") or not tracked(hero) or hero["mode"] != 2 or hero["vertical_offset"]
            or i == 2 and p.get("weapon_id_hint") not in SPEARS
            or slot not in visible or actor.get("role") not in roles
            or actor.get("form") != actor["role"] or (actor.get("hp") or 0) < 2
            or not tracked(foe) or foe["mode"] not in (2, 3, 6, 8)
            or not (-100 if actor["role"] == 35 else -60) <= foe["vertical_offset"] <= 5):
        return
    left = face_left(s, p)
    dx, dy = foe["world_x"] - hero["world_x"], foe["world_y"] - hero["world_y"]
    if left is None or not checking and (abs(dx) < 12 or i == 2 and left != (dx < 0)):
        return
    if i == 1:
        if requested in (None, "46B") and abs(dx) <= 173 and abs(dy) <= 44:
            return "46B", LEFT if left else RIGHT
        return
    extra = 12 if checking else 0
    side = LEFT if dx < 0 else RIGHT
    if launcher:
        if requested in (None, "28B") and abs(dx) <= 116+extra and abs(dy) <= 14+extra:
            return "28B", side
        return
    if (requested in (None, "46B") and abs(dx) <= 106+extra and abs(dy) <= 13+extra
            and foe["mode"] in (2, 3, 8) and not foe["vertical_offset"]):
        for n in visible:
            if n == slot or not combat.get(n, {}).get("hp"):
                continue
            block = motion.get(n, {})
            if not tracked(block):
                return
            gap = block["world_x"] - hero["world_x"]
            if gap * dx >= 0 and abs(gap) < abs(dx) and abs(block["world_y"]-hero["world_y"]) < 21:
                break
        else:
            return "46B", side
    if (requested in (None, "236B") and 16 <= abs(dx) <= 210+extra
            and abs(dy) <= 23+extra and abs(foe["vertical_offset"]) < 25):
        return "236B", side


class Bridge:
    """An opening with a healthy pair can use both players' separate reserves.

    Never take over a hand-off or a duel that begins with a downed partner.
    Leave the low-health pair's spear opener intact. A last-life caster
    with a standing partner can still add pressure between defenses.
    """

    # Older practice checkpoints have no reserve or overlap history.
    stocked = overlap = backed = recovered = rescue = fragile = False
    roles = (32, 41)
    align_until = None
    protect_lane = False
    poke_until = None
    fan_revival = False

    @staticmethod
    def _full_reserves(players, spear_lives=1):
        # With two full gauges and a bottle each, the initial total HP alone
        # misses the need to refill after the first exchange.
        return set(players) == {1, 2} and all(
            (p := players.get(i)) and p.get("character_id") == hero
            and p.get("lives_with_current") == (1 if i == 1 else spear_lives) and p.get("gauge_full") == 5
            and p.get("item_candidates") is not None and quantity(p, WATER) == 1
            for i, hero in ((1, 5), (2, 11)))

    def _on_bridge(self, s):
        signal = s.get("section_signal")
        return signal in (3, 4, 5) or self.rescue and self.overlap and signal == 6

    def _continue_pair(self, s, combat):
        # The portrait may already be gone. Verify the actual two enemy
        # slots, and leave a lone survivor to the existing solo handlers.
        roster = s.get("players") or {}
        if (not self._on_bridge(s) or set(roster) != {1, 2}
                or any((roster.get(i) or {}).get("lives_with_current") != 1
                       or not combat.get(35+i, {}).get("hp")
                       or combat[35+i].get("role") != hero or combat[35+i].get("form") != hero
                       for i, hero in ((1, 5), (2, 13)))):
            return False
        roles = {row.get("role") for slot, row in combat.items()
                 if 28 <= slot <= 35 and row.get("hp") and row.get("role") in (32, 41)}
        if 32 in roles and 41 in roles:
            self.overlap = True
        return self.overlap and 41 in roles and 32 not in roles

    def __init__(self):
        self.enabled = None
        self.launcher = self.emergency = self.fan = self.cover = False
        self.frame = self.last_poll = self.cast = None
        self.next_turn = 0
        self.cool = {1: 0, 2: 0}

    def observe(self, f, s, combat, *, recruit, rematch, low_pair=False):
        if self.frame != f-1:
            self.stocked = self.overlap = self.rescue = False
            self.cast = None
            self.enabled = None
            self.next_turn = 0
            self.cool = {1: 0, 2: 0}
        self.frame = f
        if self.enabled is None:
            self.emergency = self.fan = self.cover = False
            self.backed = self.recovered = self.fragile = self.fan_revival = False
            self.escape_ready = 0
            self.align_until = None
            self.protect_lane = False
            self.poke_until = None
        if recruit or s.get("chapter") != 3 or s.get("phase_byte") != 1:
            self.stocked = self.overlap = self.rescue = False
            self.cast = self.enabled = None
            return
        spear_at_risk = self._spear_at_risk(s, combat)
        if (self.stocked or self.rescue or spear_at_risk) and self._continue_pair(s, combat):
            # Start the relay only after Zhang He leaves. Keep the partner
            # free for his healing pickup, then let him use his remaining bars.
            if spear_at_risk:
                self.rescue = True
            self.enabled = True
            self.emergency = self.launcher = False
            return
        if rematch:
            self.cast = self.enabled = None
            return
        boss = combat.get(28, {})
        if boss.get("role") != 32 or (boss.get("hp") or 0) <= 1:
            self.cast = self.enabled = None
            return
        if self.enabled is None and boss.get("form") == 32 and boss["hp"] >= 560:
            # Latch at entry. A later revival must not turn this on in the
            # middle of another plan. Keep the surviving seat's own cooldown.
            # Low HP with a spare life differs from a last stand. A short
            # first exchange can still launch Zhang He before the next wave.
            p = s.get("players", {}).get(2) or {}
            self.launcher = (p.get("character_id") == 11 and p.get("lives_with_current") in (2, 3)
                             and 0 < (combat.get(37, {}).get("hp") or 0) <= 16)
            # BossSpecial has verified both identities, their last lives,
            # and a fresh first encounter. Do not switch on after taking damage.
            self.cover = (low_pair and 0 < (combat.get(36, {}).get("hp") or 0) <= 16
                          and 16 < (combat.get(37, {}).get("hp") or 0) <= 40)
            limits = (0 if self.cover else 16, 0 if self.launcher else 16)
            self.enabled = all(combat.get(35+i, {}).get("role") == role
                               and combat[35+i].get("form") == role
                               and (combat[35+i].get("hp") or 0) > limits[i-1]
                               for i, role in ((1, 5), (2, 13)))
            self.launcher = self.launcher or self.cover
            # A full life in reserve for the spear user changes the cost of
            # the first exchange. When he is on his last life and the front
            # line is worn down, use a safe gap before the second wave.
            self.emergency = (self.enabled and p.get("lives_with_current") == 1
                              and combat[36]["hp"] + combat[37]["hp"] <= 96)
            self.fan = ((s.get("players", {}).get(1) or {}).get("weapon_id_hint") == "0x024C")
            self.stocked = self.enabled and self._full_reserves(s.get("players", {}))
            # A wounded caster with an intact front line can keep the same
            # launch and retry policy without blocking the spear user's book.
            players = s.get("players", {})
            caster = players.get(1) or {}
            # With a spare spear life, the caster is still on his last.
            # Let him drink in the first safe gap at low gauge. Each player
            # still needs his own last life and a fresh inventory check.
            if (self.enabled and not self.launcher
                    and caster.get("weapon_id_hint") == "0x0248" and p.get("weapon_id_hint") == "0x0243"
                    and self._full_reserves(players, spear_lives=2)):
                self.emergency = self.cover = True
            reserves = (set(players) == {1, 2}
                        and caster.get("character_id") == 5 and p.get("character_id") == 11
                        and caster.get("lives_with_current") == p.get("lives_with_current") == 1
                        and caster.get("gauge_full") in (1, 2, 3, 4) and p.get("gauge_full") == 5
                        and p.get("weapon_id_hint") in SPEARS
                        and all(a.get("item_candidates") is not None and quantity(a, WATER) == 1
                                for a in (caster, p)))
            # With both players one hit from defeat, keep normal spear
            # range instead of stepping closer to attempt 子龙朱雀.
            self.fragile = (low_pair and reserves and caster.get("weapon_id_hint") == "0x0248"
                            and p.get("weapon_id_hint") == "0x0243"
                            and all(combat.get(k, {}).get("role") == role and combat[k].get("form") == role
                                    and 0 < (combat[k].get("hp") or 0) <= 16
                                    for k, role in ((36, 5), (37, 13))))
            # The fan carrier may still withstand a light hit, but the
            # spear user cannot survive even a single 8-point strike.
            if (low_pair and reserves and self.fan and p.get("weapon_id_hint") == "0x0243"
                    and 0 < (combat.get(36, {}).get("hp") or 0) <= 24
                    and 0 < (combat.get(37, {}).get("hp") or 0) <= 8
                    and all(combat[k].get("role") == combat[k].get("form") == role
                            for k, role in ((36, 5), (37, 13)))):
                self.fragile = True
            # Recheck the actual weapon on entry. A well pickup is not
            # proof that the fan was equipped or the partner kept his water.
            self.fan_revival = self.fan and spare_caster(players, combat)
            # Both have a life to spare, but the same low health and
            # weapons still favour ranged cover. Keep the revival delay
            # exclusive to a spear already on his last life.
            if self.fan_revival or (self.fan and spare_caster(players, combat, spear_lives=2)):
                self.fragile = True
            if self.fragile:
                self.enabled = self.emergency = self.cover = True
            supplied = (self.enabled and not self.stocked and reserves
                        and 16 < combat[36]["hp"] <= 24 and combat[37]["hp"] > 16)
            healthy_front = self.emergency and supplied and combat[37]["hp"] > 40
            # If the caster still survives two light hits, keep the partner's
            # book and make room for a water refill. Below that, interrupt
            # the attackers early with items and guard against the next swing.
            keep_book = (healthy_front and combat[36]["hp"] > 20
                         and caster.get("weapon_id_hint") == "0x0248"
                         and p.get("weapon_id_hint") == "0x0243")
            self.backed = healthy_front and not keep_book
            # With water in both packs and one life each, a healthier
            # swordsman can cover a wounded spear user through one close
            # launch. Keep distance when a heavy hit alone would kill him.
            protect_spear = (self.emergency and reserves
                             and caster.get("weapon_id_hint") == "0x0248"
                             and p.get("weapon_id_hint") == "0x0243"
                             and combat[36]["hp"] > 40 and 24 < combat[37]["hp"] <= 40)
            if supplied and low_pair and combat[37]["hp"] <= 40:
                # Both are fragile, but the caster can survive one more
                # exchange. Use a short direct spear attack, then rotate.
                self.cover = True
            elif healthy_front or protect_spear:
                self.launcher = self.cover = True
            elif supplied and self.fan and p.get("weapon_id_hint") == "0x0243":
                # A healthy spear can hide how little health the caster has.
                # Keep the ordinary opening and the book. Each player can
                # still use their own bottle at low gauge and a safe distance.
                self.emergency = True
        if self.enabled and self.backed and not self.recovered:
            caster = s.get("players", {}).get(1) or {}
            self.recovered = (caster.get("item_candidates") is not None
                              and caster.get("gauge_full") in (4, 5) and quantity(caster, WATER) == 0)
        if self.stocked and self.enabled:
            a, b = (combat.get(i, {}).get("hp") or 0 for i in (36, 37))
            if a > 0 and b > 0 and a+b <= 96:
                self.emergency = True

    def sidestep(self, combat, motion, guarded, reasons):
        """Let the spear user leave a frontal rush while the partner covers.

        Retain the current block on a crowded bridge or without the partner.
        The guard checks the live tell, facing and hold duration each frame.
        """
        if (not self.enabled or not self.cover or not combat.get(36, {}).get("hp")
                or guarded.get(2) not in (LEFT | C, RIGHT | C) or reasons.get(2) != "张郃正面突进"
                or any(combat.get(j, {}).get("role") == 41 and combat[j].get("hp")
                       for j in range(28, 36))):
            return
        hero, foe = motion.get(37, {}), motion.get(28, {})
        if not tracked(hero) or not tracked(foe) or hero["mode"] != 2 or hero["vertical_offset"]:
            return
        dy = hero["world_y"] - foe["world_y"]
        guarded[2] = DOWN if dy > 0 or (not dy and hero["world_y"] < 175) else UP
        reasons[2] = "血赵云错开张郃正面突进"

    def long_reach(self, s, combat, motion, guarded, reasons):
        """Keep a safe lane against a sweep or a long grounded swing."""
        if (not self.enabled or not (self.recovered or self.fragile) or s.get("section_signal") not in (3, 4, 5)
                or any(s.get(k) for k in ("transition", "pause_combat", "prompt", "position_suspended"))):
            return
        foe = motion.get(28, {})
        if (not tracked(foe) or foe["vertical_offset"]
                or combat.get(28, {}).get("role") != 32 or combat[28].get("form") != 32):
            return
        for i, role in ((1, 5), (2, 13)):
            hero, me = motion.get(35+i, {}), combat.get(35+i, {})
            if (not me.get("hp") or me.get("role") != role or me.get("form") != role
                    or not tracked(hero) or hero["mode"] != 2 or hero["vertical_offset"]):
                continue
            dx = foe["world_x"] - hero["world_x"]
            dy = foe["world_y"] - hero["world_y"]
            if self.fragile:
                if (self.fan and i == 2 and me["hp"] <= 8 and self.frame >= self.escape_ready
                        and foe["mode"] in (3, 8) and abs(dx) <= 96 and abs(dy) <= 26
                        and (i not in guarded or "张郃" in reasons.get(i, ""))
                        and set(s.get("players") or {}) == {1, 2} and ready(s["players"][2])
                        and all(p.get("item_candidates") is not None and quantity(p, WATER) == 0
                                for p in s["players"].values())):
                    guarded[i] = A | B
                    reasons[i] = "血赵云贴身避开张郃，尝试 A+B 解围"
                    self.escape_ready = self.frame+116
                    continue
                # Widen only a live close-guard cue. Never replace a guard
                # against a different attacker or chase an unconfirmed move.
                if (guarded.get(i) not in (0, UP, DOWN) or reasons.get(i) != "张郃起身或穿身，保持错线"
                        or foe["mode"] not in (3, 8) or abs(dx) > 150 or abs(dy) > 35):
                    continue
                guarded[i] = self._lane(hero, foe, dy)
                reasons[i] = "避开张郃起身或穿身"
                continue
            if i in guarded or foe["mode"] != 3:
                continue
            # Once, when the caster has almost no life left, keep the
            # movement planner from stepping back into the short sweep.
            # Do not assume a guaranteed dodge or a fixed health cost.
            if (i == 1 and not self.rescue and me["hp"] <= 8 and combat.get(37, {}).get("hp")
                    and abs(dx) <= 140 and abs(dy) <= 20 and ready(s.get("players", {}).get(i))):
                guarded[i] = A | B
                reasons[i] = "普通孔明同时按攻击和跳跃，避开近身突进"
                self.rescue = True
                continue
            if not 140 < abs(dx) <= 300 or abs(dy) > 42:
                continue
            guarded[i] = self._lane(hero, foe, dy)
            reasons[i] = "避开张郃远距离挥击"

    @staticmethod
    def _lane(hero, foe, dy):
        # At either edge there is too little room on the nearer side.
        if abs(dy) >= 30:
            return 0
        if foe["world_y"] <= 177:
            return DOWN
        if foe["world_y"] >= 207:
            return UP
        return UP if dy > 0 or not dy and hero["world_y"] >= 190 else DOWN

    def _spear_at_risk(self, s, combat):
        players = s.get("players") or {}
        return (self.enabled and self.fragile and self.fan and set(players) == {1, 2}
                and all((p or {}).get("lives_with_current") == 1 for p in players.values())
                and 0 < (combat.get(37, {}).get("hp") or 0) <= 8)

    def _melee_opening(self, i, k, pair, combat, motion):
        """Leave a grounded, reachable opponent to normal attacks. No turn is reserved."""
        # While the fan carrier is returning, keep the short string on a
        # grounded Meng Huo, even during hit stun. Save the rush for a gap.
        # The caster may be absent from the roster during revival.
        if (i == 2 and self.fan and self.emergency and not (self.cover or self.launcher)
                and combat[k].get("role") == 41 and combat.get(28, {}).get("role") == 32
                and (combat[28].get("hp") or 0) > 1 and motion.get(36, {}).get("mode") in (1, 10)
                and 0 < (combat.get(37, {}).get("hp") or 0) <= 24
                and (pair.get(2) or {}).get("gauge_full") in (2, 3, 4, 5)):
            return (motion[k]["mode"] in (2, 8) and not motion[k]["vertical_offset"]
                    and abs(motion[k]["world_x"] - motion[37]["world_x"]) <= 64)
        # If a rush closed the gap during an ally's last-life action,
        # let the spear's normal string or short rush interrupt the next hit.
        # The partner can drop out of the control map before the strike.
        if (self.protect_lane and i == 2 and combat[k].get("role") == 32
                and (combat.get(36, {}).get("hp") or 0) <= 8
                and self._close_ground(motion[k], motion[37])):
            return True
        if (self.launcher or combat[k].get("role") != 32 or set(pair) != {1, 2}
                or not all(tracked(motion.get(j, {})) for j in (36, 37))
                or motion[k]["vertical_offset"] or motion[37]["vertical_offset"]):
            return False
        caster, spear = pair[1] or {}, pair[2] or {}
        ally, foe = motion[36], motion[k]
        gap = abs(foe["world_x"] - motion[37]["world_x"])
        if caster.get("weapon_id_hint") != "0x0248" or caster.get("lives_with_current") != 1:
            return False
        # When the partner has spare lives, keep pressure in melee.
        if self.cover and self.emergency and spear.get("lives_with_current") == 2:
            return i == 2 and gap <= 118
        # When the caster is already point-blank and the spear user has a
        # full gauge, let the opening string connect before either spends B.
        return (not self.cover and not self.emergency and not ally["vertical_offset"]
                and spear.get("lives_with_current") == 1 and spear.get("gauge_full") == 5
                and (combat.get(36, {}).get("hp") or 0) > 16 and (combat.get(37, {}).get("hp") or 0) > 40
                and 560 <= combat[k]["hp"] <= 704 and gap <= 116
                and abs(foe["world_x"] - ally["world_x"]) <= 32
                and abs(foe["world_y"] - ally["world_y"]) <= 32)

    @staticmethod
    def _close_ground(foe, hero):
        return (foe["mode"] in (2, 3, 8) and not foe["vertical_offset"]
                and abs(foe["world_x"] - hero["world_x"]) <= 118
                and abs(foe["world_y"] - hero["world_y"]) <= 25)

    def _give_normal_reach(self, f, move, k, s, combat, motion):
        """Keep the ordinary spear string available while lining up a short hit."""
        if not self.fragile:
            return False
        hp = combat.get(36, {}).get("hp") or 0
        ally = motion.get(36, {}).get("mode")
        if combat[k]["role"] != 32:
            # Do not interrupt a short string on Zhang He to switch to
            # Meng Huo while the partner is down. Guards still take priority.
            return (self.fan_revival and not hp and combat[k]["role"] == 41
                    and self.poke_until is not None and f < self.poke_until)
        if self.fan_revival:
            if self.poke_until is None and ally != 10 and hp <= 24:
                return False
        elif self.fan or not 0 < hp <= 8:
            return False
        hero, foe = motion[37], motion[k]
        gap = abs(foe["world_x"] - hero["world_x"])
        if gap > 150 or not self.fan_revival and ally in (8, 10, 11):
            self.poke_until = None
            return False
        if self.poke_until is not None:
            # A failed alignment must not keep restarting the same wait.
            return f < self.poke_until
        caster = s["players"].get(1) or {}
        both_walking = ally == foe["mode"] == 2
        covering = (ally in (3, 10) if self.fan_revival
                    else ally == 6 and caster.get("gauge_full") in (4, 5))
        if (move == "236B" and (both_walking or covering) and foe["mode"] in (2, 8)
                and not foe["vertical_offset"] and gap <= 118
                and abs(foe["world_y"] - hero["world_y"]) > 13):
            # Do not claim a skill turn. The other player, guards and
            # normal hit confirmation stay live during this short exchange.
            self.poke_until = f + 120
            return True
        return False

    def _hold_for_smoke(self, move, k, s, combat, motion):
        """At low health let the smoke cover a normal string or a close rush."""
        team = s.get("players") or {}
        if (not team or set(team) != {1, 2} or self.launcher or self.cover or self.emergency
                or combat[k]["role"] != 32 or motion[k]["mode"] not in (2, 8)):
            return False
        caster, spear = team[1] or {}, team[2] or {}
        return (caster.get("weapon_id_hint") == "0x0248" and caster.get("hud_item_id") == "0x022C"
                and caster.get("lives_with_current") == spear.get("lives_with_current") == 1
                and spear.get("gauge_full") in (1, 2) and (combat.get(36, {}).get("hp") or 0) >= 64
                and 0 < (combat.get(37, {}).get("hp") or 0) <= 24
                and not any(combat.get(j, {}).get("role") == 41 and combat[j].get("hp")
                            for j in range(28, 36))
                and (move == "236B" or abs(motion[k]["world_x"] - motion[37]["world_x"]) > 48))

    def _wait_for_pair(self, k, s, combat, motion):
        # An injured partner drops out of the control map on the hit frame.
        # Check the full roster before waiting for the arriving second boss.
        roster = s.get("players") or {}
        if (not self.cover or not self.emergency or self.launcher or set(roster) != {1, 2}
                or (roster[1] or {}).get("lives_with_current") != 1
                or (roster[2] or {}).get("lives_with_current") != 2
                or (roster[1] or {}).get("weapon_id_hint") != "0x0248"
                or not combat.get(37, {}).get("hp") or combat[37].get("role") != 13
                or combat[37].get("form") != 13 or motion.get(37, {}).get("mode") != 8
                or combat[k]["role"] not in (32, 41)):
            return False
        # Hold the thunder strike until the two bosses can be caught together.
        other = 41 if combat[k]["role"] == 32 else 32
        return any(combat.get(j, {}).get("role") == other and combat[j].get("form") == other
                   and combat[j].get("hp")
                   and tracked(motion.get(j, {})) and abs(motion[j]["world_x"] - motion[k]["world_x"]) > 116
                   for j in range(28, 36))

    def _wait_for_rush(self, f, k, combat, motion):
        # While Meng Huo is still entering, allow one short adjustment to
        # line up a rush on the standing target. Never block a distant sweep.
        hero, foe = motion[37], motion[k]
        if (combat[k]["role"] != 32 or foe["mode"] != 2 or foe["vertical_offset"]
                or abs(foe["world_x"] - hero["world_x"]) > 106
                or abs(foe["world_y"] - hero["world_y"]) <= 13
                or not any(combat.get(j, {}).get("role") == 41 and combat[j].get("hp")
                           and motion.get(j, {}).get("mode") == 1 for j in range(28, 36))):
            return False
        if self.align_until is None:
            self.align_until = f + 15
        return f < self.align_until

    @staticmethod
    def _signature(p, hero, target):
        return (p.get("weapon_id_hint"), p.get("gauge_full"), p.get("lives_with_current"),
                hero.get("hp"), hero.get("role"), target.get("role"))

    def _release_reserve(self, i, s, combat):
        return False

    def poll(self, f, s, combat, motion, pair, targets, guarded, occupied, *, busy):
        cast = self.cast if self.last_poll == f-1 else None
        self.last_poll, self.cast = f, None
        if (not self.enabled or f != self.frame or busy
                or not self._on_bridge(s)
                or any(s.get(k) for k in ("transition", "pause_combat", "position_suspended", "prompt"))
                or any(p.get("open_panel") for p in s["players"].values())):
            return
        # Leave the low-health partner free to collect the healing drop
        # after the first defeat. In the final wave, the last bar is usable.
        relaying = self.rescue and self.overlap
        finishing = relaying and s.get("section_signal") == 6
        if relaying and not finishing and any((combat.get(i, {}).get("hp") or 0) <= 16 for i in (36, 37)):
            return
        if self.poke_until is not None and motion.get(37, {}).get("mode") == 8:
            self.poke_until = None
        visible = {27+e["slot"] for e in targets if type(e.get("slot")) is int
                   and 1 <= e["slot"] <= 8 and type(e.get("center_x")) is int and 6 < e["center_x"] < 442}
        candidates = [k for k in range(28, 36) if k in visible and
                      combat.get(k, {}).get("role") in self.roles and (combat[k].get("hp") or 0) > 1]
        if not cast and f >= self.next_turn:
            for i in (1, 2):
                p = pair.get(i)
                if i in guarded or i in occupied or not ready(p) or f < self.cool[i]:
                    continue
                hero = combat.get(i+35, {})
                expend = 40 if finishing else 24
                critical = p.get("lives_with_current") == 1 and 0 < (hero.get("hp") or 0) <= expend
                bars = p.get("gauge_full")
                if not critical and bars == 1:
                    critical = self._release_reserve(i, s, combat)
                if type(bars) is not int or not (0 if critical else 1) < bars <= 5:
                    continue
                for k in candidates:
                    move = pick(i, p, k, visible, s, combat, motion, launcher=self.launcher, roles=self.roles)
                    if move:
                        if (self._melee_opening(i, k, pair, combat, motion)
                                or i == 1 and self._wait_for_pair(k, s, combat, motion)
                                or i == 2 and self._hold_for_smoke(move[0], k, s, combat, motion)
                                or i == 2 and self._give_normal_reach(f, move[0], k, s, combat, motion)):
                            continue
                        critical_sweep = (i == 2 and move[0] == "236B" and combat[k]["role"] == 32
                                          and self._spear_at_risk(s, combat))
                        if critical_sweep and self._wait_for_rush(f, k, combat, motion):
                            continue
                        descending = (i == 2 and move[0] == "236B" and combat[k]["role"] == 32
                                      and motion[k]["mode"] == 3 and motion[k]["vertical_offset"] < 0
                                      and (critical_sweep or any(e.get("slot") == k-27
                                           and e.get("shape") == 0x2F4B80 for e in targets)))
                        cast = Attempt(f, i, k, self._signature(p, hero, combat[k]), *move, descending)
                        break
                if cast:
                    break
        if not cast:
            return
        i, k = cast.seat, cast.slot
        if (i not in pair or i in guarded or i in occupied
                or self._signature(pair[i], combat.get(35+i, {}), combat.get(k, {})) != cast.identity
                or (combat.get(k, {}).get("hp") or 0) <= 1):
            return
        age = f - cast.start
        key = motion_key(cast.move, cast.side, age)
        if key is None:
            return
        if 0 < age <= (6 if cast.move == "236B" else 4):
            chosen = pick(i, pair[i], k, visible, s, combat, motion, checking=True,
                          launcher=self.launcher, roles=self.roles, requested=cast.move)
            if (not chosen or chosen[0] != cast.move
                    or i == 2 and cast.move in ("46B", "236B") and chosen[1] != cast.side):
                return
            # A wounded spear user must not run through a close landing.
            # Drop the unfinished motion without starting a different skill.
            # Normal attacks and guard can still use this frame.
            if (i == 2 and cast.move == "236B" and combat[k].get("role") == 32
                    and pair[i].get("lives_with_current") == 1 and combat[37]["hp"] <= 24
                    and motion[k]["mode"] == 8 and not motion[k]["vertical_offset"]
                    and abs(motion[k]["world_x"] - motion[37]["world_x"]) <= 48
                    and abs(motion[k]["world_y"] - motion[37]["world_y"]) <= 13):
                return
            # The movement before B can bring a distant opponent into
            # normal reach. A stray jump leaves the wounded ally exposed.
            if (i == 2 and age == 6 and cast.move == "236B" and self.emergency
                    and combat[k].get("role") == 32 and motion.get(36, {}).get("mode") == 6
                    and 0 < (combat.get(36, {}).get("hp") or 0) <= 8
                    and (s["players"].get(1) or {}).get("lives_with_current") == 1
                    and self._close_ground(motion[k], motion[37])):
                self.protect_lane = True
                return
            # A close landing during an attack can lead straight to a
            # cross-through. Leave the spear user free to dodge before B.
            if (cast.descending and motion[k]["mode"] == 3 and not motion[k]["vertical_offset"]
                    and abs(motion[k]["world_x"] - motion[37]["world_x"]) <= 106
                    and abs(motion[k]["world_y"] - motion[37]["world_y"]) <= 26):
                return
        if age == 0:
            # Reserve turns only when the first direction is actually emitted.
            self.cool[i] = f + (245 if self.launcher else 135)
            spaced = self.fan or (self.cover and not self.launcher and not self.fragile)
            self.next_turn = f + (98 if spaced else 68)
        if self.cover and i == 1:
            # Interrupted before B: preserve the partner's turn, but do not
            # charge the full cooldown for a move that was never requested.
            self.cool[i] = f + 70 if age < 4 else cast.start + 245
        self.cast = cast
        name = "落雷术" if i == 1 else {"46B": "猛龙出闸", "28B": "子龙朱雀", "236B": "日月双华"}[cast.move]
        return i, key, name + "压制" + {32: "张郃", 41: "孟获", 35: "甘宁"}[combat[k]["role"]]


class Stern(Bridge):
    """Separate alternating turns on the Wu ship from the bridge encounter."""
    roles = (35,)
    flank = None
    jab = False

    @staticmethod
    def delay_fan(s, combat, motion):
        """Leave space for the spear to recover as Gan Ning hits the deck."""
        team = s.get("players", {})
        if ((s.get("chapter"), s.get("phase_byte")) != (4, 10) or set(team) != {1, 2}
                or any(s.get(k) for k in ("transition", "pause_combat", "position_suspended",
                                           "prompt", "exit_hint", "second_boss"))
                or any(combat.get(k, {}).get("hp") for k in (38, 39))
                or not any(e.get("slot") == 1 and e.get("shape") == 0x3331DA
                           for e in s.get("enemies", ()))):
            return False
        for index, role, mode in ((28, 35, 8), (36, 5, 2), (37, 13, 6)):
            actor, body = combat.get(index, {}), motion.get(index, {})
            if (actor.get("role") != role or actor.get("form") != role or not actor.get("hp")
                    or not tracked(body) or body["mode"] != mode or body["vertical_offset"]):
                return False
        for seat, who, weapon in ((1, 5, "0x024C"), (2, 11, "0x0243")):
            p = team[seat]
            if (not ready(p) or not p.get("panel_closed") or p.get("character_id") != who
                    or p.get("weapon_id_hint") != weapon):
                return False
        fan, spear, foe = motion[36], motion[37], motion[28]
        return (abs(fan["world_x"] - foe["world_x"]) <= 28
                and abs(fan["world_x"] - spear["world_x"]) <= 46
                and abs(fan["world_y"] - foe["world_y"]) <= 12
                and abs(spear["world_y"] - foe["world_y"]) <= 16)

    def watch_rear(self, f, s, combat, motion, keys):
        """Split a spear and sword caught between Gan Ning and a rising swordsman."""
        prior, held = self.flank, self.jab
        self.flank, self.jab = None, keys[1] == A
        team = s.get("players", {})
        p, actor, hero = team.get(2), combat.get(37, {}), motion.get(37, {})
        lead, boss = combat.get(28, {}), motion.get(28, {})
        if ((s.get("chapter"), s.get("phase_byte")) != (4, 10)
                or set(team) not in ({1, 2}, {2}) or self.cast
                or any(s.get(k) for k in ("pause_combat", "transition", "position_suspended",
                                           "second_boss", "exit_hint", "prompt"))
                or any(combat.get(k, {}).get("hp") for k in (38, 39))
                or lead.get("role") != 35 or lead.get("form") != 35
                or not 1 < (lead.get("hp") or 0) <= 704 or not tracked(boss)
                or actor.get("role") != 13 or actor.get("form") != 13 or not actor.get("hp")
                or not ready(p) or not p.get("panel_closed") or p.get("lives_with_current") != 1
                or p.get("character_id") != 11 or p.get("weapon_id_hint") != "0x0243"
                or not tracked(hero) or hero["mode"] not in (2, 3) or hero["vertical_offset"]):
            return
        x, y = hero["world_x"], hero["world_y"]
        dx, dy = boss["world_x"]-x, boss["world_y"]-y
        solo = 1 not in team
        if solo:
            if (combat.get(36, {}).get("hp") or keys[0] or hero["mode"] != 2
                    or keys[1] != A or held):
                return
        else:
            ally, body, mage = team[1], combat.get(36, {}), motion.get(36, {})
            if (not ready(ally) or not ally.get("panel_closed") or ally.get("lives_with_current") != 1
                    or ally.get("character_id") != 5 or ally.get("weapon_id_hint") != "0x0248"
                    or body.get("role") != 5 or body.get("form") != 5 or not body.get("hp")
                    or not tracked(mage) or mage["mode"] != 2 or mage["vertical_offset"]
                    or keys[0] & ~(LEFT | RIGHT | UP | DOWN | A) or hero["mode"] != 3
                    or lead["hp"] < 100 or abs(dx) > 96 or abs(dy) > 24
                    or abs(mage["world_y"]-y) > 26 or abs(mage["world_x"]-x) > (90 if prior else 42)):
                return
        for e in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
            slot = e.get("slot")
            if type(slot) is not int or not 2 <= slot <= 8 or e.get("is_boss"):
                continue
            foe, feet = combat.get(27+slot, {}), motion.get(27+slot, {})
            if (foe.get("role") != 63 or foe.get("form") != 63 or not foe.get("hp")
                    or not tracked(feet) or feet["vertical_offset"] or feet["mode"] not in (2, 8)):
                continue
            sx, sy = feet["world_x"]-x, feet["world_y"]-y
            if sx*dx >= 0 or abs(sx) >= 224 or abs(sy) > 21:
                continue
            side = LEFT if sx < 0 else RIGHT
            if prior:
                if prior[:2] != (slot, side) or f-prior[2] >= 24:
                    continue
            elif feet["mode"] != 8 or e.get("shape") not in (0x5074D4, 0x5076AE):
                continue
            if solo:
                # Only shift the first jab of a press, not a close finisher or a chain.
                if 80 <= abs(sx) <= 210 and abs(sy) <= 16:
                    return 2, UP if sy > 0 else DOWN, "血赵云错开身后起身的刀兵"
                continue
            if (feet["world_x"] - mage["world_x"])*sx > 0:
                self.flank = prior or (slot, side, f)
                return 1, side, "普通孔明转身截住刀兵，血赵云继续攻击甘宁"

    # Do not re-evaluate the opening resources after a partner spends a bar.
    fan_cover = escort = False
    counter = holding = ward = cross_bolt = assist = None
    ward_used = False
    answer_after = 0
    RISING = (0x3333B2, 0x33366E, 0x33398A, 0x333CC7)
    UPRIGHT = 0x334051

    @staticmethod
    def _fan_team(s, combat):
        players = s.get("players", {})
        if (set(players) != {1, 2} or (s.get("chapter"), s.get("phase_byte")) != (4, 10)
                or any(combat.get(k, {}).get("hp") for k in (38, 39))
                or any(s.get(k) for k in ("exit_hint", "prompt", "transition", "second_boss"))):
            return False
        lead = combat.get(28, {})
        if lead.get("role") != 35 or lead.get("form") != 35 or not 1 < (lead.get("hp") or 0) <= 704:
            return False
        for i, char, role, weapon in ((1, 5, 5, "0x024C"), (2, 11, 13, "0x0243")):
            p, hero = players[i] or {}, combat.get(35+i, {})
            if (p.get("character_id") != char or p.get("lives_with_current") != 1
                    or p.get("weapon_id_hint") != weapon or p.get("form_hint") or p.get("open_panel")
                    or not p.get("panel_closed") or hero.get("role") != role or hero.get("form") != role
                    or not 0 < (hero.get("hp") or 0)):
                return False
        return True

    def poll(self, f, s, combat, motion, pair, targets, guarded, occupied, *, busy):
        """When the spear has little meter, let the fire fan answer the next wake-up."""
        cover = self.fan_cover and self._fan_team(s, combat) and all(
            tracked(motion.get(i, {})) for i in (28, 36, 37))
        if self.escort and not cover:
            self.cast = None
            return
        if cover and not self.cast:
            foe = motion[28]
            # The first turn moves the fan backwards before the B press.
            # Keep room for that movement inside the ordinary 173px reach.
            if self.escort and abs(foe["world_x"] - motion[36]["world_x"]) > 164:
                guarded = set(guarded) | {1}
            # Do not spend lightning on a grounded body when either player
            # is already in range. A fall or an airborne juggle is different.
            if (foe["mode"] == 8 and not foe["vertical_offset"]
                    and (abs(foe["world_x"] - motion[36]["world_x"]) <= 70
                         or abs(foe["world_x"] - motion[37]["world_x"]) <= 164)
                    and any(e.get("slot") == 1 and e.get("shape") in (0x3331DA, *self.RISING)
                            for e in targets)):
                guarded = set(guarded) | {1}
        move = super().poll(f, s, combat, motion, pair, targets, guarded, occupied, busy=busy)
        if cover and self.cast and self.cast.seat == 1 and self.cast.start == f:
            self.cool[1] = f + 120
        return move

    def _release_reserve(self, i, s, combat):
        # On a low caster's last life, use his lightning first. Keep the
        # spear user's last bar for the final thirty percent of this fight.
        if not self.escort or not self._fan_team(s, combat) or combat[36]["hp"] > 32:
            return False
        return i == 1 or (s["players"][1].get("gauge_full") == 0 and combat[28]["hp"] <= 210)

    def cover_wakeup(self, f, s, combat, motion, keys):
        """Back the fan off the landing. Use the spear to meet the rising blade."""
        prior, held, ward = self.counter, self.holding, self.ward
        bolt, self.cross_bolt = self.cross_bolt, None
        assist, self.assist = self.assist, None
        self.counter = self.holding = self.ward = None
        if (not self.fan_cover or not self._fan_team(s, combat)
                or s.get("pause_combat") or s.get("position_suspended")
                or not all(ready(p) for p in s["players"].values())
                or not all(tracked(motion.get(k, {})) for k in (28, 36, 37))):
            return {}
        fan, spear, foe = motion[36], motion[37], motion[28]
        pose = next((e.get("shape") for e in s.get("enemies", ()) if e.get("slot") == 1), None)
        if foe["vertical_offset"]:
            # Catch the descending boss between the spear and the fan. Keep
            # landing, facing, health and meter checks through the final B.
            x, y = foe["world_x"], foe["world_y"]
            dx, fx = x - spear["world_x"], x - fan["world_x"]
            players = s["players"]
            if (foe["mode"] == 8 and pose == 0x3331DA and -60 <= foe["vertical_offset"] <= -20
                    and fan["mode"] == 3 and fan["vertical_offset"] == 0
                    and not self.cast and not (s.get("effects") or {}).get("bagua")
                    and combat[28]["hp"] <= 352 and max(combat[k]["hp"] for k in (36, 37)) <= 32
                    and all(players[i].get("gauge_full") in (3, 4, 5) for i in (1, 2))
                    and 22 <= abs(dx) <= 72 and abs(fx) <= 72 and fx * dx < 0
                    and abs(y - spear["world_y"]) <= 16 and abs(y - fan["world_y"]) <= 16
                    and spear["mode"] == 2 and not spear["vertical_offset"]
                    and not keys[1] & ~(LEFT | RIGHT | UP | DOWN) and s.get("sprites")
                    and face_left(s, players[2]) == (dx < 0)):
                side = LEFT if dx < 0 else RIGHT
                signature = (side, players[2]["gauge_full"], combat[36]["hp"], combat[37]["hp"])
                start = assist[1] if assist and assist[0] == f-1 and assist[2] == signature else f
                self.assist = f, start, signature
                if f-start <= 6:
                    key = motion_key("236B", side, f-start)
                    return {2: (key, "甘宁在两席之间下落，血赵云接日月双华")}
            return {}
        x, y = foe["world_x"], foe["world_y"]
        dx, dy = x - spear["world_x"], y - spear["world_y"]
        fx = x - fan["world_x"]
        # A jab into the spear's sweep can freeze the fight if the
        # fire-fan user is behind Gan Ning during this grounded stagger.
        if (self.escort and not self.cast and keys == (A, 0) and pose == 0x331A9E
                and foe["mode"] == 8 and fan["mode"] == 2 and spear["mode"] == 6
                and not fan["vertical_offset"] and not spear["vertical_offset"]
                and fx * dx < 0 and abs(fx) <= 74 and abs(y - fan["world_y"]) <= 14
                and abs(dx) <= 226 and abs(dy) <= 18):
            return {1: (0, "血赵云枪招未收，普通孔明暂停背后夹击")}
        steps = {}
        normal = UP | DOWN | LEFT | RIGHT | A
        if (foe["mode"] == 8 and pose in self.RISING and abs(dx) <= 160
                and abs(dy) <= 36 and 0 < abs(fx) <= 96
                and abs(y - fan["world_y"]) <= 40 and fan["mode"] == 2 and not fan["vertical_offset"]
                and not (keys[0] & ~normal) and not (self.cast and self.cast.seat == 1)):
            # With no spear bar to cover the draw, wait until Gan Ning is
            # actually rising. Earlier 82B can miss the pickup completely.
            players = s["players"]
            # A nearby spear needs its down/up input as soon as Gan Ning
            # stands. Start lightning from the opposite side while the spear
            # is still striking, before an exposed drink can break the handoff.
            if (pose == self.RISING[-2] and not self.cast and fx * dx < 0
                    and 48 <= abs(fx) <= 96 and abs(y-fan["world_y"]) <= 16
                    and 0 < abs(dx) < 48 and abs(dy) <= 16
                    and spear["mode"] == 3 and not spear["vertical_offset"]
                    and combat[36]["hp"] <= 32 and combat[37]["hp"] <= 32
                    and players[1].get("gauge_full") in (2, 3, 4, 5)
                    and players[2].get("gauge_full") == 1 and players[2].get("hud_item_id") == WATER
                    and players[2].get("item_candidates") and quantity(players[2], WATER) == 1 and not (s.get("effects") or {}).get("bagua")):
                side = LEFT if fx < 0 else RIGHT
                signature = (side, players[1]["gauge_full"], combat[36]["hp"], combat[37]["hp"])
                start = bolt[1] if bolt and bolt[0] == f-1 and bolt[2] == signature else f
                self.cross_bolt = f, start, signature
                if f-start <= 4:
                    key = motion_key("46B", side, f-start)
                    return {1: (key, "甘宁起身，普通孔明先施落雷术，血赵云接大鹏展翅")}
            # Let a grounded spear attack cover the retreat. Turn toward its
            # lane first and release early for momentum. As soon as the fan
            # crosses that lane, resume backing away from the rising blade.
            offset = spear["world_y"] - fan["world_y"]
            if (not self.cast and not (s.get("effects") or {}).get("bagua")
                    and pose == self.RISING[-2] and abs(fx) <= 56 and fx * dx > 0
                    and abs(fx) < abs(dx) <= 120 and 0 < abs(dy) <= 16
                    and offset * dy >= 0 and abs(offset) <= 12
                    and spear["mode"] == 3 and not spear["vertical_offset"]
                    and s.get("sprites") and face_left(s, players[2]) == (dx < 0)
                    and combat[36]["hp"] <= 32 and combat[37]["hp"] <= 32
                    and players[2].get("gauge_full") in (3, 4, 5)):
                move = 0 if abs(offset) <= 2 else UP if offset < 0 else DOWN
                return {1: (move, "甘宁近身起刀，普通孔明退向血赵云的枪线")}
            if (not self.ward_used and not self.cast and not (s.get("effects") or {}).get("bagua")
                    and pose == self.RISING[-2] and 48 <= abs(fx) <= 96 and abs(y-fan["world_y"]) <= 24
                    and combat[36]["hp"] <= 16 and combat[37]["hp"] <= 24
                    and players[1].get("gauge_full") in (2, 3, 4, 5)
                    and players[2].get("gauge_full") == 0):
                signature = (fx < 0, players[1]["gauge_full"], combat[36]["hp"], combat[37]["hp"])
                start = ward[1] if ward and ward[0] == f-1 and ward[2] == signature else f
                if f-start < 3:
                    self.ward = f, start, signature
                    steps[1] = UP, "甘宁将起身，普通孔明准备八阵图"
                else:
                    self.ward_used = True
                    steps[1] = DOWN | B, "普通孔明用八阵图护住无气的血赵云"
            else:
                steps[1] = (LEFT if fx > 0 else RIGHT), "甘宁起身，普通孔明持五火神焰扇拉开距离"
        if (self.cast and self.cast.seat == 2 or keys[1] & ~normal or not 0 < abs(dx) <= 145
                or abs(dy) > 32 or spear["mode"] != 2 or spear["vertical_offset"]
                or not s.get("sprites") or face_left(s, s["players"][2]) != (dx < 0)
                or not (foe["mode"] == 8 and pose in (self.RISING[-1], self.UPRIGHT)
                        or foe["mode"] == 3 and pose in (*DRAW, SWING))):
            return steps
        side = LEFT if dx < 0 else RIGHT
        if abs(dx) < 48 and abs(dy) <= 18:
            # Recheck both feet and facing through the A press. A missing
            # frame invalidates the down/up transition.
            if prior and prior[0] == f-1 and prior[2] == side:
                start = prior[1]
            elif f >= self.answer_after and foe["mode"] == 8 and pose == self.RISING[-1]:
                start, self.answer_after = f, f + 56
            else:
                return steps
            key = motion_key("28A", side, f-start)
            if key is not None:
                self.counter = f, start, side
                steps[2] = key, "血赵云用大鹏展翅迎甘宁起身"
        else:
            # One continuous guard per draw. Never pulse C on a stale pose.
            if held and held[0] == f-1 and held[2] == side:
                start = held[1]
            elif f >= self.answer_after and foe["mode"] == 8 and pose == self.RISING[-1]:
                start, self.answer_after = f, f + 56
            else:
                return steps
            self.holding = f, start, side
            if f-start < 40:
                steps[2] = side | C, "血赵云面向甘宁防备横刀"
        return steps

    def observe_ship(self, f, s, combat, *, allow_cover=False):
        # Lock the formation at contact, before the first injury changes it.
        boss = combat.get(28, {})
        present = ((s.get("chapter"), s.get("phase_byte")) == (4, 10)
                   and boss.get("role") == boss.get("form") == 35 and (boss.get("hp") or 0) > 1)
        if not present or self.frame != f-1:
            self.flank, self.jab = None, False
            self.counter = self.holding = self.ward = self.cross_bolt = self.assist = None
            self.ward_used = False
            self.fan_cover = self.escort = False
            self.answer_after = 0
            self.enabled = self.cast = self.last_poll = None
            self.next_turn = self.cool[1] = self.cool[2] = 0
        self.frame = f
        players = s.get("players", {})
        if not present or self.enabled is not None or set(players) != {1, 2}:
            return
        # A healed caster can alternate. When he is over one hit behind,
        # leave the spear user free to protect him.
        hp = [combat.get(i, {}).get("hp") or 0 for i in (36, 37)]
        self.enabled = (hp[0] > 0 and hp[0]+12 >= hp[1] > 0 and all(
            players[i].get("character_id") == hero and players[i].get("lives_with_current") == 1
            and combat[35+i].get("role") == combat[35+i].get("form") == role
            for i, hero, role in ((1, 5, 5), (2, 11, 13))))
        if (allow_cover and self._fan_team(s, combat) and players[1].get("gauge_full") in (4, 5)
                and players[2].get("gauge_full") in (0, 1, 2)):
            spear = players[2]
            # A wounded fan can still work behind the spear if he can take
            # two hits and the partner has a confirmed bead ready to throw.
            if (not self.enabled and hp[0] > 32 and spear.get("hud_item_id") == "0x022A"
                    and spear.get("item_candidates") and quantity(spear, "0x022A") > 0):
                self.enabled = self.escort = True
            self.fan_cover = self.enabled
