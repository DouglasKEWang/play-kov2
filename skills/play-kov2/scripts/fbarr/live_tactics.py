"""Shared live consumables and airborne defense for managed seats only."""
if __package__:
    from . import live_throw as throw, reactions
    from .live_inventory import Items
    from .live_jump import Evasion
    from .live_special import SPEARS
    from .live_offer import Offer, aligned
    from .pgm import B, C
else:
    import live_throw as throw
    import reactions
    from live_inventory import Items
    from live_jump import Evasion
    from live_special import SPEARS
    from live_offer import Offer, aligned
    from pgm import B, C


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


class Tactics:
    """Use after Defense.poll and before new attacks. Finish with real pads."""

    def __init__(self, *, challenge=False, mission=False):
        self.challenge, self.mission = challenge, mission
        self.frame = self.room = None
        self.items = Items()
        self.jump = Evasion()
        self.offer = Offer()
        self.events = self.items.events
        self.moves = {}
        self.prior = {}

    def report(self):
        return dict(inventory=dict(self.items.stats), evasion=dict(self.jump.stats))

    def _options(self, f, s, combat, motion, free, *, allow_menu=True):
        if s.get("pause_combat") or not free or f < self.items.cool:
            return
        if any(p.get("open_panel") for p in s.get("players", {}).values()):
            return
        enemies = throw.targets(s, combat, motion, self.challenge)
        if not enemies:
            return
        boss = any(t[1] for t in enemies.values())
        for i in sorted(free):
            p = s["players"][i]
            me, origin = combat[35+i], motion.get(35+i, {})
            if not throw.standing(p, origin):
                continue
            inv = throw.bag(p)
            if not inv:
                continue
            # A single bottle stays reserved through the first defeat of Zhang He.
            # Only a confirmed rematch, later chapter or challenge releases it.
            if (boss and inv.get(throw.WATER) and p.get("gauge_full") == 0
                    and f >= self.items.wait.get((i, throw.WATER), 0)
                    and (self.challenge or self.offer.accepted or (s.get("chapter") or 0) >= 4)
                    and reactions.ready(p) and p.get("panel_closed")
                    and all(abs(m["world_x"]-origin["world_x"]) > 165
                            or abs(m["world_y"]-origin["world_y"]) > 45 for m, _, _ in enemies.values())
                    and (allow_menu or p.get("hud_item_id") == throw.WATER)):
                yield throw.Aim(i, throw.WATER, "首领在场，零气且有退路", 160)
            # One attack boost on a distant first-round spin, before a
            # spear special. Never count a book as a projectile hit.
            target = enemies.get(28)
            if (not self.challenge and not self.items.boosted and inv.get(throw.SUN)
                    and (allow_menu or p.get("hud_item_id") == throw.SUN)
                    and s.get("chapter") == 3 and s.get("phase_byte") == 1
                    and s.get("section_signal") == 4 and not s.get("second_boss")
                    and (s.get("boss") or {}).get("name") == "张郃" and s["boss"].get("slot") == 1
                    and target and target[1] and target[2]["role"] == 32 and target[2]["hp"] >= 560
                    and target[0]["mode"] == 6 and not target[0]["vertical_offset"]
                    and abs(target[0]["world_x"]-origin["world_x"]) >= 170
                    and me["role"] == 13 and p.get("character_id") == 11 and reactions.ready(p)
                    and p.get("weapon_id_hint") in SPEARS and p.get("gauge_full") in (4, 5)
                    and all(abs(m["world_x"]-origin["world_x"]) > 165
                            or abs(m["world_y"]-origin["world_y"]) > 45 for m, _, _ in enemies.values())):
                yield throw.Aim(i, throw.SUN, "张郃远处挥链，持枪蓄足气迎击", 260, (28,))
            for aim in throw.choices(i, s, combat, motion, enemies, self.items.terrain,
                                     challenge=self.challenge, allow_menu=allow_menu):
                if f < self.items.wait.get((i, aim.code), 0):
                    continue
                if self.mission:
                    # Story fights have pickup and recruitment costs. Preserve
                    # supplies against isolated infantry and protect objectives.
                    if not boss and len(aim.slots) < 2:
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
                            if me["role"] == 13 and (p.get("gauge_full") or 0) >= 2:
                                continue
                yield aim

    def poll(self, f, s, combat, motion, guard, guarding, managed, *, busy=(), protected=False):
        managed = set(managed)
        room = s.get("chapter_signal"), s.get("phase_byte")
        if self.frame != f-1 or room != self.room:
            self.items.reset(f)
            self.offer = Offer()
            self.prior.clear()
        self.frame, self.room = f, room
        ids = actors(s, combat, managed, guard.roster)
        hurt = {i for i in ids if combat[i+35]["hp"] < self.prior.get(i, 0)}
        self.prior = {i: combat[35+i]["hp"] for i in ids}
        use = self.items
        use.observe(f, s, combat, motion, ids, managed)
        if self.mission:
            self.offer.observe(f, s, combat, motion, use)
        safe = field(s, self.challenge) and not protected
        eligible = managed - hurt if safe and not use.active else set()
        if guard.roster:
            eligible = {i for i in eligible if i not in s.get("players", {}) or i in ids}
        self.moves = moves = self.jump.poll(f, s, combat, motion, managed=managed,
                                           eligible=eligible, guard=guard, guarding=guarding)
        for i, (_, reason) in moves.items():
            guard.reasons[i] = reason
        free = ids.keys() - hurt - guarding.keys() - moves.keys()
        if use.active:
            i = use.active.aim.seat

            def valid(aim):
                if i not in free or protected or not throw.standing(s["players"][i], motion.get(35+i, {})):
                    return False
                if aim.give:
                    return self.offer.ready(f, s, combat, motion) and aligned(s, motion, i)
                return safe and any(a.code == aim.code and set(aim.slots).issubset(a.slots)
                                    for a in self._options(f, s, combat, motion, {i}, allow_menu=False))

            if i not in free or protected or (not safe and not use.active.aim.give):
                use.abort(f, "防守或任务接管")
            else:
                action = use.wheel(f, s, combat, ids, valid)
                if action is not None:
                    moves[i] = action
            return moves
        if self.mission and not protected:
            special = self.offer.poll(f, s, combat, motion, {i: ids[i] for i in free}, use)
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
        aim = max(candidates, key=lambda a: a.score, default=None)
        if aim:
            action = use.start(f, s, combat, ids, aim)
            if action is not None:
                moves[aim.seat] = action
        return moves

    def finish(self, f, pads):
        self.items.finish(f, pads)
        self.jump.finish(pads)
        self.offer.finish(f, pads, self.events)
        for i, (key, label) in self.moves.items():
            if i <= len(pads) and key == pads[i-1]:
                if key == B:
                    self.events.append(dict(seat=i, move="跳跃避险", event="起跳按键", reason=label))
                elif key == B | C:
                    self.offer.sent = f
