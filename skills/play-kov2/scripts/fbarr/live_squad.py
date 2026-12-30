"""Cooperate on visible enemies using per-seat combat state, without navigating a stage."""
if __package__:
    from . import kov2_state, reactions
    from .live_chain import Chains, HERO, _body
    from .live_special import BossSpecial
    from .live_deity import Summons
    from .live_items import ArmorPickup
    from .live_tactics import Tactics
    from .pgm import A, DOWN, LEFT, RIGHT, UP, keymask
else:
    import kov2_state
    import reactions
    from live_chain import Chains, HERO, _body
    from live_special import BossSpecial
    from live_deity import Summons
    from live_items import ArmorPickup
    from live_tactics import Tactics
    from pgm import A, DOWN, LEFT, RIGHT, UP, keymask


def _aim(seat, e, motion):
    p, t = motion[35+seat], motion[27+e["slot"]]
    return t["world_x"] - p["world_x"], t["world_y"] - p["world_y"]


def _target(e, combat, motion):
    slot = e.get("slot")
    if type(slot) is not int or not 1 <= slot <= 8:
        return False
    actor, body = combat.get(27+slot, {}), motion.get(27+slot, {})
    return (actor.get("hp") and actor.get("role") and _body(body)
            and body["mode"] in (2, 3, 6, 8) and 4 <= e["center_x"] <= 443
            and 55 <= e["lane_y"] < 224 and e["xywh"][3] >= 16)


def _approach(f, i, p, target, state, motion):
    dx, dy = _aim(i, target, motion)
    side = LEFT if dx < 0 else RIGHT
    if motion[35+i]["mode"] != 2 or motion[35+i]["vertical_offset"]:
        return 0, "等收招"
    walk = (DOWN if dy > 0 else UP) if abs(dy) > 8 else 0
    if abs(dx) > 61 or (abs(dx) > 6 and reactions.face_left(state, p) != (dx < 0)):
        walk |= side
    if walk:
        if (dx < 0 and p["center_x"] < 22) or (dx > 0 and p["center_x"] > 425):
            walk &= ~(LEFT | RIGHT)
        return walk, "向目标对线"
    if abs(motion[27+target["slot"]]["vertical_offset"]) > 40:
        return 0, "等待落地"
    return (A if (f+i) % 9 < 3 else 0), "普通攻击"


class Squad:
    """Fight and collect safe armor. Story routes, other loot and prompts stay with the caller."""

    def __init__(self, goal="auto", *, challenge=False):
        self.chains = Chains(goal)
        self.special = BossSpecial()
        self.summons = Summons()
        self.challenge = challenge
        self.tactics = Tactics(challenge=challenge)
        self.guard = reactions.Defense(challenge=challenge, breakout=True)
        self.labels = {}
        self.assigned = {}
        self.armor = ArmorPickup()

    def decide(self, f, s, combat, motion, pads, *, seats=None):
        if not 1 <= len(pads) <= 4:
            raise ValueError("需要一至四路按键")
        managed = set(range(1, len(pads)+1)) if seats is None else set(seats)
        if any(type(i) is not int or not 1 <= i <= len(pads) for i in managed):
            raise ValueError("托管席位超出本局范围")
        out = list(map(keymask, pads))
        if self.chains.frame != f - 1:
            self.assigned.clear()
        self.chains.begin(f, s, combat, motion)
        self.special.begin(f, s, combat, motion)
        self.labels = {}
        guard = self.guard.poll(f, s, combat, motion, managed=managed)
        moves = self.tactics.poll(f, s, combat, motion, self.guard, guard, managed,
                                  busy=self.chains.active.keys() | self.special.active.keys())
        playing = ((self.challenge or s.get("chapter")) and not s.get("horse_race")
                   and not any(s.get(k) for k in ("pause_combat", "transition", "position_suspended", "prompt")))
        follow = self.summons.tick(f, s, combat, motion, managed - guard.keys() - moves.keys())
        roster = reactions.identified_players(s)
        targets = [e for e in s.get("enemies", ()) if _target(e, combat, motion)] if playing else []
        free = []
        for i in range(1, 5):
            if i not in managed:
                self.guard.release(i)
                continue
            out[i-1], self.labels[i] = 0, "松手"
            if i in moves:
                out[i-1], self.labels[i] = moves[i]
                continue
            if follow and i == follow[0]:
                out[i-1], self.labels[i] = follow[1]
                continue
            if not playing or i not in roster:
                continue
            p = s["players"][i]
            role, actor = roster[i][1], combat.get(i+35, {})
            if (actor.get("role") != role or actor.get("form") != role
                    or not actor.get("hp") or not _body(motion.get(i+35, {}))):
                continue
            if i in guard:
                out[i-1], self.labels[i] = guard[i], self.guard.reasons.get(i, "防御")
            elif (action := self.chains.obscured(i, s, combat, motion, targets)) is not None:
                out[i-1], self.labels[i] = action
            elif reactions.ready(p):
                free.append(i)
            elif (p.get("clipped_edge") and motion[35+i]["mode"] == 2
                  and not motion[35+i]["vertical_offset"] and reactions.ready({**p, "position_valid": True})):
                out[i-1], self.labels[i] = reactions.inward(p), "回到屏内"
        # Reserve ongoing contacts first. Give a new target to the closest
        # available fighter. With one opponent, others stay ready to defend.
        taken = {self.summons.active.slot-27} if follow else set()
        previous, self.assigned = self.assigned, {}
        for i in tuple(free):
            if i in self.chains.active and self.chains.target(i, targets) is None:
                self.chains.cancel(i, "目标离场")
                self.labels[i] = "目标离场"
                free.remove(i)

        if not self.challenge:
            if not hasattr(self, "armor"):
                self.armor = ArmorPickup()
            quiet = (playing and not targets and not guard and not moves and not follow
                     and not self.chains.active and not self.special.active
                     and not self.tactics.items.active and not self.tactics.items.pending)
            pickup = self.armor.poll(f, s, combat, motion, free if quiet else ())
            if self.armor.receipt and self.armor.receipt[0] == f:
                _, seat, old, code = self.armor.receipt
                self.tactics.events.append(dict(seat=seat, move="护甲", event="穿戴确认",
                                                before=old, after=code))
            if pickup:
                i, out_key, label = pickup
                out[i-1], self.labels[i] = out_key, label
                if out_key == A:
                    self.tactics.events.append(dict(seat=i, move="护甲", event="拾取按键", reason=label))
                free.remove(i)

        def cost(i, e):
            dx, dy = _aim(i, e, motion)
            return (abs(dx) + 3 * abs(dy) - 48 * (previous.get(i) == e["slot"])
                    + 66 * (motion[27+e["slot"]]["mode"] == 8))

        def priority(i):
            return (i not in self.special.active, i not in self.chains.active,
                    roster[i][1] not in HERO, min((cost(i, e) for e in targets), default=0), i)

        for i in sorted(free, key=priority):
            remaining = [e for e in targets if e["slot"] not in taken]
            if not remaining:
                self.labels[i] = "让出落点" if targets else "观察"
                continue
            e = (self.special.target(i, remaining) or self.chains.target(i, remaining)
                 or min(remaining, key=lambda e: (cost(i, e), e["slot"])))
            self.assigned[i] = e["slot"]
            taken.add(e["slot"])
            # One blade can reach several overlapping bodies. Keep allies
            # out of that arc unless a second lane needs immediate cover.
            body = motion[27+e["slot"]]
            for other in remaining:
                dest = motion[27+other["slot"]]
                if (abs(body["world_x"]-dest["world_x"]) <= 104 and
                        abs(body["world_y"]-dest["world_y"]) <= 22):
                    taken.add(other["slot"])
            action = self.special.engage(s, combat, motion, i, e)
            if action is None and i not in self.chains.active and not self.special.active:
                action = self.summons.start(f, s, combat, motion, i, e)
            if action is None:
                action = self.chains.engage(s, combat, motion, i, e, crowded=len(targets) >= 3)
            else:
                self.chains.cancel(i, "首领招式接管")
            if action is None:
                action = _approach(f, i, s["players"][i], e, s, motion)
            out[i-1], self.labels[i] = action
        self.tactics.finish(f, out)
        self.chains.finish(out)
        self.special.finish(out)
        return tuple(out)

    def control(self, game, pads, *, seats=None):
        """Only read this frame. Caller owns advancing the game and displaying AV."""
        if not game.party_motion_available:
            raise ValueError("四席战斗需要 party-motion-v1")
        f = game.frame
        s = kov2_state.read_ram(game.ram(), sprites=True)
        combat, motion = game.combat(), game.party_motion()
        if game.frame != f:
            raise RuntimeError("读取期间帧号改变，停止输入")
        return self.decide(f, s, combat, motion, pads, seats=seats)
