"""Passive evidence for duo casts. Inputs, meter and enemy HP are independent."""
from dataclasses import dataclass

if __package__:
    from .live_moves import motion_key
    from .pgm import B, DOWN, LEFT, RIGHT, UP
else:
    from live_moves import motion_key
    from pgm import B, DOWN, LEFT, RIGHT, UP


def attempts(f, controller):
    """Inspect only the decisions still active on this very frame."""
    relay = getattr(controller, "relay", None)
    if (relay and getattr(controller, "last_frame", None) == f
            and getattr(controller, "label", None) == relay.stage):
        # These two vertical inputs do not depend on facing. The relay
        # holds each direction for four frames, unlike the spear formation.
        if relay.stage == "八阵图":
            yield 1, relay.start, RIGHT, "82B-long", relay.stage, (relay.slot,)
        elif relay.stage == "子龙朱雀":
            yield 2, relay.launch, RIGHT, "28B", relay.stage, (relay.slot,)
    follow = getattr(getattr(controller, "bridge_follow", None), "casting", None)
    if follow and getattr(controller, "last_frame", None) == f:
        seat, start, name, slot = follow
        yield seat, start, RIGHT, "82B-long" if name == "八阵图" else "28B", name, (slot,)
    route = getattr(controller, "weapon_routes", None)
    palace = getattr(route, "palace", None)
    if getattr(palace, "last_storm", None) == f and getattr(palace, "targets", ()):
        yield 1, palace.storm, RIGHT, "46B", "落雷术", palace.targets
    if getattr(palace, "last_cover", None) == f and getattr(palace, "cover_targets", ()):
        for field, side, move, name in (("fire", LEFT, "41236B", "火弓阵"),
                                        ("volley", RIGHT, "82B", "长枪阵")):
            start = getattr(palace, field, None)
            if start is not None and 0 <= f-start and motion_key(move, side, f-start) is not None:
                yield 2, start, side, move, name, palace.cover_targets
    sun = getattr(palace, "sun", None)
    press = getattr(sun, "press", None)
    if getattr(press, "last", None) == f:
        for i, (move, name) in enumerate((("46B", "落雷术"), ("28B", "子龙朱雀"))):
            cast = press.casts[i]
            if cast and 0 <= f-cast[0] < 8:
                yield i+1, cast[0], cast[1], move, name, press.targets if not i and cast[0] == press.start else (1,)
    river = getattr(sun, "river", None)
    if getattr(river, "last", None) == f and 0 <= f-river.launch < 8:
        yield 2, river.launch, RIGHT, "28B", "子龙朱雀", (1,)
    if getattr(sun, "last", None) == f and sun.start is not None:
        for lift in (sun.start+12, sun.last_cast):
            if lift is not None and 0 <= f-lift < 6:
                yield 1, lift, RIGHT, "82B", "八阵图", (1,)
        for bird in (sun.launch, sun.swoop, getattr(sun, "flank", None)):
            if bird is not None and 0 <= f-bird < 8:
                yield 2, bird, RIGHT, "28B", "子龙朱雀", (1,)
        rush = getattr(sun, "rush", None)
        if rush is not None and 0 <= f-rush < 8:
            yield 2, rush, RIGHT, "46B", "猛龙出闸", (1,)
        for field, command, name in (("fire", "41236B", "火弓阵"), ("chase", "46B", "猛龙出闸")):
            start = getattr(sun, field, None)
            if start is not None and 0 <= f-start and motion_key(command, LEFT, f-start) is not None:
                yield 2, start, LEFT, command, name, (1,)
        cover = getattr(sun, "sword_cover", None)
        if cover is not None and not sun.done:
            for seat, field, side, command, name in (
                    (1, "storm", RIGHT, "46B", "落雷术"), (2, "rush", LEFT, "46B", "猛龙出闸"),
                    (1, "cast", LEFT, "82B", "八阵图"), (2, "launch", LEFT, "28B", "子龙朱雀")):
                start = getattr(cover, field, None)
                if start is not None and f >= start and motion_key(command, side, f-start) is not None:
                    targets = getattr(cover, "storm_targets", ()) if field == "storm" else (1,)
                    if targets:
                        yield seat, start, side, command, name, targets
    duel = getattr(getattr(controller, "twin_kings", None), "dry", None)
    if getattr(duel, "last", None) == f and getattr(duel, "scene", None) == "sword":
        for i, seat, role, skill, title in (
                (1, duel.fan, 26, "236B", "曹仁天马行空"), (2, duel.lance, 13, "46B", "猛龙出闸")):
            if seat.move and seat.move[1] == skill and seat.move[3] == role:
                start, _, side, _, target = seat.move
                if f >= start and motion_key(skill, side, f-start) is not None:
                    yield i, start, side, skill, title, (target-27,)
    kings = getattr(getattr(controller, "twin_kings", None), "bagua", None)
    if getattr(kings, "last", None) == f and not kings.done:
        targets = kings.sun - 27, kings.cao - 27
        if kings.open is not None and 0 <= f-kings.open < 6:
            yield 1, kings.open, RIGHT, "82B", "八阵图", targets
        for at in (kings.launch, kings.repeat):
            if at is not None and 0 <= f-at < 8:
                yield 2, at, RIGHT, "28B", "子龙朱雀", targets
        move = getattr(getattr(kings, "press", None), "move", None)
        if move:
            at, cmd, side = move
            name = {"28B": "子龙朱雀", "236B": "日月双华", "28A": "大鹏展翅"}[cmd]
            yield 2, at, side, cmd, name, targets
        relief = getattr(kings, "relief", None)
        if relief and not relief.done and relief.last == f:
            spear = relief.actions[1]
            if spear and spear[1:3] == (13, "28B"):
                yield 2, spear[0], spear[3], "28B", "子龙朱雀", (spear[4]-27,)
        move = kings.motion[1]
        if move and move[2] == "28B":
            yield 2, move[0], move[3], "28B", "子龙朱雀", (move[1]-27,)
    entry = getattr(controller, "tomb_entry", None)
    reserve = getattr(entry, "reserve_path", None)
    if (getattr(reserve, "last", None) == f and reserve.start is not None
            and 0 <= f-reserve.start < 8):
        yield 1, reserve.start, RIGHT, "46B", "落雷术", reserve.targets
    corridor = getattr(entry, "corridor", None)
    step = getattr(corridor, "step", None)
    if (getattr(entry, "last", None) == f and step is not None and 0 <= f-step
            and motion_key("46B", RIGHT, f-step) is not None and corridor.ambush):
        yield 1, step, RIGHT, "46B", "落雷术", tuple(sorted(k-27 for k in corridor.ambush[1]))
    mountain = getattr(controller, "mountain_gate", None)
    reserve = getattr(mountain, "reserve_pass", None)
    if getattr(reserve, "last", None) == f and reserve.storm is not None and 0 <= f-reserve.storm < 8:
        yield 1, reserve.storm, RIGHT, "46B", "落雷术", reserve.targets
    if getattr(mountain, "active_frame", None) == f and 0 <= f-mountain.volley < 6:
        yield 2, mountain.volley, RIGHT, "82B", "长枪阵", mountain.targets
    for plan in (getattr(mountain, "sword_gate", None), getattr(mountain, "spear_gate", None)):
        if (getattr(plan, "last", None) == f and getattr(plan, "volley_targets", None)
                and motion_key("46B", RIGHT, f-plan.volley) is not None):
            yield 1, plan.volley, RIGHT, "46B", "落雷术", plan.volley_targets
    approach = getattr(route, "approach", None)
    if approach and approach.last == f and approach.casting:
        start, lane, targets = approach.casting
        if 0 <= f-start < 6:
            yield 2, start, RIGHT, "82B", "长枪阵", targets
    for guard in (getattr(route, "turtle", None), getattr(route, "wing", None)):
        if (getattr(guard, "storm_last", None) == f and getattr(guard, "storm", None) is not None
                and motion_key("46B", RIGHT, f-guard.storm) is not None):
            yield 1, guard.storm, RIGHT, "46B", "落雷术", guard.storm_targets
        if (getattr(guard, "last", None) == f and getattr(guard, "volley", None) is not None
                and 0 <= f-guard.volley < 6):
            yield 2, guard.volley, RIGHT, "82B", "长枪阵", guard.targets
    for room in ("stern", "gate"):
        battle = getattr(route, room, None)
        if battle is None or getattr(battle, "last", None) != f or battle.done:
            continue
        if room == "stern":
            lift, repeat = battle.cast, battle.retreat
            if repeat is not None and 79 <= f-repeat < 85:
                lift = repeat+79
        else:
            lift = battle.turn+(0 if battle.renewed else 6) if battle.turn is not None else None
            closing = getattr(battle, "closing", None)
            if closing and 0 <= f-closing[0] < (8 if closing[1] == "28B" else 6):
                side = closing[2] if len(closing) > 2 else RIGHT
                yield 2, closing[0], side, closing[1], "子龙朱雀" if closing[1] == "28B" else "猛龙出闸", (1,)
        if lift is not None and 0 <= f-lift < 6:
            yield 1, lift, RIGHT, "82B", "八阵图", (1,)
        if battle.bird is not None and 0 <= f-battle.bird < 8:
            yield 2, battle.bird, RIGHT, "28B", "子龙朱雀", (1,)
    cover = getattr(controller, "crossing_cover", None)
    if cover and cover.frame == f and cover.casting:
        start, side, move, slots = cover.casting
        yield 2, start, side, move, "日月双华", slots
    wave = getattr(getattr(controller, "changban", None), "formation", None)
    if wave and wave.frame == f and wave.active:
        start, side, move, slots, _ = wave.active
        yield 2, start, side, move, "长枪阵" if move == "82B" else "火弓阵", slots
    sweep = getattr(controller, "sweep", None)
    if sweep and sweep.frame == f and sweep.active:
        identity, start, side, _ = sweep.active
        yield identity[0], start, side, "236B", "日月双华", sweep.targets
    if sweep and sweep.rider_frame == f and sweep.rider_cast:
        start, side, identity, slots = sweep.rider_cast
        yield identity[0], start, side, "236B", "日月双华", slots
    bridge = getattr(controller, "bridge", None)
    if bridge and bridge.last_poll == f and bridge.cast:
        a = bridge.cast
        name = "落雷术" if a.seat == 1 else {"46B": "猛龙出闸", "28B": "子龙朱雀", "236B": "日月双华"}[a.move]
        yield a.seat, a.start, a.side, a.move, name, (a.slot-27,)
    survivor = getattr(controller, "last_spear", None)
    if survivor and survivor.frame == f and survivor.cast:
        start, side, identity, command = survivor.cast
        yield 2, start, side, command, "猛龙出闸" if command == "46B" else "日月双华", (identity[0]-27,)
    gate = getattr(controller, "gate_spear", None)
    if gate and gate.frame == f and gate.cast:
        # A pre-rush practice state has only the original three fields.
        start, side = gate.cast[:2]
        command = gate.cast[3] if len(gate.cast) > 3 else "236B"
        yield 2, start, side, command, "猛龙出闸" if command == "46B" else "日月双华", (1,)
    scholar = getattr(controller, "gate_scholar", None)
    if getattr(scholar, "pulse_frame", None) == f and scholar.pulse:
        start, side = scholar.pulse
        yield 1, start, side, "46B", "落雷术", (1,)
    snow = getattr(controller, "snow", None)
    if snow and snow.frame == f and snow.cast:
        start, (slot, side, _, _) = snow.cast
        yield 1, start, side, "236B", "暴雪术", (slot-27,)
    ship = getattr(controller, "ship_spear", None)
    if ship and ship.frame == f and ship.cast:
        start, _, side, command = ship.cast
        if command in ("46B", "28B"):
            yield 2, start, side, command, "猛龙出闸" if command == "46B" else "子龙朱雀", (1,)
    deck = getattr(controller, "deck", None)
    if deck and deck.request and deck.request[1] == f:
        start, _, signature, direction = deck.request
        i = signature[0]
        move, name = ("46B", "落雷术") if i == 1 else ("236B", "日月双华")
        yield i, start, direction, move, name, tuple(k-27 for k in deck.targets)
    beasts = getattr(controller, "beasts", None)
    if beasts and beasts.cast and beasts.cast[1] == f:
        start, _, side, targets, _, _ = beasts.cast
        yield 2, start, side, "28B", "子龙朱雀", tuple(k-27 for k in targets)
    audience = getattr(controller, "audience", None)
    if audience and audience.cast and audience.cast[1] == f:
        start, _, side, _, _ = audience.cast
        yield 2, start, side, "236B", "日月双华", (1,)
    intercept = getattr(controller, "intercept", None)
    if intercept and intercept.frame == f and intercept.active:
        start, side, _ = intercept.active
        yield 1, start, side, "46B", "落雷术", intercept.targets
    crowd = getattr(controller, "crowd", None)
    if crowd and crowd.frame == f and crowd.active:
        start, side, _ = crowd.active
        yield 1, start, side, "46B", "落雷术", crowd.targets


@dataclass
class Window:
    start: int
    name: str
    identity: tuple
    bars: int
    targets: dict
    press: int = None
    spent: bool = False
    missing: int = 0
    meter_gap: int = None
    last_held: int = None


def identity(p):
    return p.get("character_id"), p.get("lives_with_current"), p.get("weapon_id_hint")


class CastReview:
    """Written only by the opt-in event log. Never feed a result back to play."""

    def __init__(self):
        self.previous = self.room = None
        self.pending = {}

    def observe(self, f, s, controller, keys):
        events = []
        room = s.get("chapter"), s.get("phase_byte")
        if self.previous != f-1 or self.room != room or s.get("transition") or s.get("prompt"):
            self.pending.clear()
        self.previous, self.room = f, room
        if s.get("transition") or s.get("prompt"):
            return events
        players = s.get("players", {})
        enemies = getattr(controller, "enemy_hp", {})
        current = {}
        # An invisible last player can suspend control without changing rooms.
        # Do not initiate a record then. Keep an already sent button briefly.
        paused = s.get("pause_combat")
        offered = () if paused and not self.pending else attempts(f, controller)
        for i, start, side, move, name, slots in offered:
            # One player's item wheel can mark the whole scene busy while
            # another player's previously started command is still accepted.
            if paused and (s.get("position_suspended") or i not in self.pending
                           or self.pending[i].start != start
                           or not any(j != i and p.get("open_panel") == "items"
                                      for j, p in players.items())):
                continue
            if not 1 <= i <= len(keys):
                continue
            age = f - start
            if move == "82B-long":
                key = UP if 0 <= age < 4 else DOWN | B if 4 <= age < 8 else None
            else:
                key = motion_key(move, side, age)
            if key is None or key != keys[i-1]:
                continue
            current[i] = start
            if start != f or i not in players:
                continue
            p = players[i]
            bars = p.get("gauge_full")
            if type(bars) is not int or bars not in range(1, 6):
                continue
            watched = {n: (enemies[n]["role"], enemies[n]["hp"]) for n in sorted(slots)
                       if n in enemies and enemies[n].get("hp")}
            self.pending[i] = Window(f, name, identity(p), bars, watched)
            events.append(dict(seat=i, move=name, start=f, event="准备", bars=bars, slots=list(watched)))
        for i, a in list(self.pending.items()):
            def note(what, **values):
                events.append(dict(seat=i, move=a.name, start=a.start, event=what, **values))

            p = players.get(i)
            if i > len(keys) or p and (identity(p) != a.identity or p.get("open_panel")):
                del self.pending[i]
                continue
            if keys[i-1] & B and a.press is not None:
                # The portrait can blink out for one frame of the same
                # held B. Only accept an uninterrupted, matching command.
                if current.get(i) != a.start or a.last_held != f-1:
                    if not a.spent:
                        note("未确认扣气")
                    del self.pending[i]
                    continue
                a.last_held = f
            if not p:
                if a.meter_gap == f - 1:
                    del self.pending[i]
                    continue
                # The meter can vanish for 1–3 frames during 猛龙出闸.
                # Continue watching the enemy slots, but book no spend until
                # the same character, weapon and life actually reappear.
                a.missing += 1
                if a.press is None or a.missing > 4:
                    del self.pending[i]
                    continue
            else:
                a.missing = 0
            bars = p.get("gauge_full") if p else None
            if a.press is None:
                if current.get(i) != a.start or bars != a.bars:
                    note("按键前中断")
                    del self.pending[i]
                elif keys[i-1] & B:
                    a.press = a.last_held = f
                    note("已按B", key=keys[i-1])
                    a.targets = {n: (role, enemies[n]["hp"]) for n, (role, _) in a.targets.items()
                                 if enemies.get(n, {}).get("role") == role and enemies[n].get("hp")}
                continue
            # No attribution after a different B input, a missed observation,
            # a switch of body/slot or the end of the short confirmation window.
            age = f-a.press
            if age > 48:
                if not a.spent:
                    note("未确认扣气")
                del self.pending[i]
                continue
            if not a.spent and p:
                # A lit meter can have no decoded count for one frame when
                # the last segment changes. It is not evidence of spending.
                # Keep the original deadline and never bridge a second gap.
                gap = (bars is None and age < 18 and a.meter_gap is None
                       and type(p.get("gauge_pixels")) is int and p["gauge_pixels"] > 0
                       and p.get("position_valid") and not p.get("form_hint")
                       and not s.get("pause_combat") and not keys[i-1] & B)
                if gap:
                    a.meter_gap = f
                elif type(bars) is not int or bars not in (a.bars, a.bars-1) or age > 18:
                    note("未确认扣气")
                    del self.pending[i]
                    continue
                if bars == a.bars-1:
                    note("确认扣气", before=a.bars, after=bars)
                    a.spent = True
            for n, (role, before) in list(a.targets.items()):
                enemy = enemies.get(n, {})
                after = enemy.get("hp")
                if (enemy.get("role") != role or type(after) is not int or after > before):
                    del a.targets[n]
                elif after < before:
                    if p:
                        note("同槽减血", slot=n, role=role, before=before, after=after)
                    del a.targets[n]
            if a.spent and not a.targets:
                del self.pending[i]
        return events
