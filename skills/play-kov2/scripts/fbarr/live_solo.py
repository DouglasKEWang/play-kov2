"""One-credit N/R solo trial. Live observations only, no recorded route or fixed battle clock."""
if __package__:
    from . import live_items as items, reactions
    from .live_chain import Chains, SPEARS, _body
    from .live_field import Field
    from .live_special import BossSpecial
    from .live_tactics import Tactics
    from .solo_fire import Fire
    from .live_squad import _target, _approach, _aim
    from .live_moves import motion_key, STYLES
    from .pgm import A, B, C, LEFT, RIGHT, UP, DOWN
else:
    import live_items as items
    import reactions
    from live_chain import Chains, SPEARS, _body
    from live_field import Field
    from live_special import BossSpecial
    from live_tactics import Tactics
    from solo_fire import Fire
    from live_squad import _target, _approach, _aim
    from live_moves import motion_key, STYLES
    from pgm import A, B, C, LEFT, RIGHT, UP, DOWN


class Pilot:
    """General exploration. Timed two-player room solutions belong to live_duo."""

    def __init__(self, goal="auto"):
        self.chains = Chains(goal)
        self.guard = reactions.Defense(breakout=True)
        self.special = BossSpecial()
        self.fire = Fire()
        self.tactics = Tactics(mission=True)
        self.field = Field()
        self.exit = reactions.StreetExit()
        self.labels = {}
        self.previous = self.prompt = None
        self.last_x = self.last_camera = self.last_scene = None
        self.choice_at = self.stuck = self.next_cast = 0
        self.cast = self.loot = None
        self.rematch = False
        self.retreat = None
        self.next_retreat = 0

    def _escape(self, f, s, role, motion, targets):
        """Step into a clearer lane before crossing a crowd at the edge."""
        # This longer reposition is a last-life option. Earlier, it can
        # move the player away from the very supplies the route depends on.
        # The ordinary guard and immediate crossfire dodge run on every life.
        if (s.get("players", {}).get(1) or {}).get("lives_with_current") != 1:
            self.retreat = None
            return
        if self.retreat is None and f < self.next_retreat:
            return
        camera = s.get("camera") or {}
        hero = motion[36]
        if (s.get("boss") or s.get("second_boss") or any(e.get("is_boss") for e in targets)
                or not all(type(camera.get(k)) is int for k in ("x", "y"))
                or hero["mode"] != 2 or hero["vertical_offset"]):
            return
        x, y = hero["world_x"] - camera["x"], hero["world_y"] - camera["y"]
        pressure = []
        for e in targets:
            foe = motion[27 + e["slot"]]
            dx, dy = _aim(1, e, motion)
            if (foe["mode"] in (2, 3, 6) and abs(foe["vertical_offset"]) <= 25
                    and abs(dx) <= 192 and abs(dy) <= 67):
                pressure.append((dx, dy))
        if self.retreat and (f - self.retreat[0] > 52 or not pressure):
            self.retreat = None
        if not self.retreat:
            if f < self.next_retreat or len(pressure) < 2:
                return
            # Two attackers on the same side are avoidable in open space.
            # A dense wave can surround us before its front rank is level.
            # Both Sun Quan forms need extra room to recover. Against two
            # distant targets, keep that wider trigger off until both close.
            early = role in (9, 20)
            edge = 104 if early else 85
            width = 67 if early or len(pressure) >= 5 else 20
            flanked = (any(-130 <= dx < 0 and abs(dy) <= width for dx, dy in pressure)
                       and any(0 <= dx <= 130 and abs(dy) <= width for dx, dy in pressure))
            # In open space 霸孙权 loses his attack window if
            # he crosses on head count alone. Keep his wider wall response.
            crowded = role != 20 and len(pressure) >= 3
            if edge <= x <= 448 - edge and not (flanked and (y <= 134 or y >= 198 or crowded)):
                return
            if early and sum(abs(dx) <= 132 and abs(dy) <= 42 for dx, dy in pressure) < 2:
                return
            if not any(abs(dx) <= 92 and abs(dy) <= 42 for dx, dy in pressure):
                return

            def risk(shift):
                cross = sum(max(0, 36 - abs(dy - shift)) * (2 if abs(dx) < 92 else 1)
                            for dx, dy in pressure)
                return cross + abs(165 - y - shift) // 3

            shift = min(max(130 - y, -38), min(201 - y, 38), key=risk)
            if abs(shift) < (16 if early else 21) or risk(shift) >= risk(0):
                return
            self.retreat = f, hero["world_y"] + shift
            self.next_retreat = f + 114
        dy = self.retreat[1] - hero["world_y"]
        step = DOWN if dy > 5 else UP if dy < -5 else 0
        inward = LEFT if x > 273 else RIGHT if x < 175 else 0
        if abs(dy) > 17:
            inward = 0
        if step or inward:
            return step | inward, "换线撤出包围"
        self.retreat = None

    def _take(self, f, s, p, targets):
        # Prefer actual healing, then mission supplies. A bag with one
        # remaining slot should not automatically receive another throwable.
        prizes = []
        for d in s.get("drops", ()):
            if d.get("center_x") is None or d.get("lane_y") is None:
                continue
            code = d.get("item_id")
            if (d.get("observed_heal_pixels") and p.get("hp_width")
                    and p["hp_pixels"] < p["hp_width"]):
                rank = 0
            elif code and items.capacity(p, code):
                if code == items.FIRE and s.get("chapter") == 1 and items.quantity(p, code) < 8:
                    rank = 1
                elif code in (items.WATER, items.CAO_REN_SEAL, items.XIAHOU_SEAL, items.HERB):
                    rank = 1
                elif d.get("kind") == "weapon" and p.get("character_id") in (2, 11) and code == "0x0243":
                    rank = 1
                elif d.get("kind") == "inventory" and len(p["item_candidates"]) < 5:
                    rank = 3
                else:
                    continue
            else:
                continue
            cost = items.distance(p, d)
            if cost > 480 or targets and (rank > 1 or cost > 295):
                continue
            emergency = code == items.WATER or (code == items.FIRE and items.quantity(p, code) < 4)
            if (not emergency and targets and cost > 54
                    and any(items.distance(p, e) <= 92 for e in targets)):
                continue
            prizes.append((rank, cost, d))
        if not prizes:
            self.loot = None
            return None
        d = min(prizes, key=lambda row: row[:2])[2]
        identity = d.get("item_id"), d.get("world_x"), d.get("world_y")
        if self.loot is None or identity != self.loot[0]:
            self.loot = identity, f
        if f-self.loot[1] < 100:
            return items.pickup(p, d, f//4), "拾取" + (d.get("name") or d.get("item_id") or "补给")

    def _meter(self, f, s, p, combat, motion, e, targets):
        # Spend a bar only against a substantial, grounded, unobstructed
        # single target. In particular 46B is not a wave clearer for Zhao Yun.
        hero, actor = motion[36], combat[36]
        role, slot = actor["role"], 27+e["slot"]
        style = STYLES[role]
        bars = p.get("gauge_full")
        body, enemy = motion[slot], combat[slot]
        dx, dy = _aim(1, e, motion)
        side = LEFT if dx < 0 else RIGHT
        if self.cast:
            start, face, index, hp, initial, move = self.cast
            age = f-start
            if (side == face and index == slot and hp == actor["hp"] and initial == bars
                    and abs(dy) <= 14 and hero["mode"] == 2 and not body["vertical_offset"]):
                key = motion_key(move, face, age)
                if key is not None:
                    return key, move
            self.cast = None
            return 0, "核对耗气"
        if (f < self.next_cast or not e.get("is_boss") or not s.get("boss")
                or (role == 13 and (enemy["role"] == 32 or p.get("weapon_id_hint") not in SPEARS))
                or (s.get("chapter") == 1 and not self.rematch and enemy["hp"] < 175)
                or enemy["hp"] < 76 or body["mode"] not in (2, 8) or hero["mode"] != 2
                or body["vertical_offset"] or hero["vertical_offset"] or abs(dy) > 9
                or not 15 <= abs(dx) <= style.boss_range or reactions.face_left(s, p) != (dx < 0)
                or bars not in range(2 if actor["hp"] > 22 else 1, 6)):
            return
        if role in (2, 13):
            for other in targets:
                if other is e:
                    continue
                x, y = _aim(1, other, motion)
                if abs(y) < 16 and dx*x >= 0 and abs(x) < abs(dx)+10:
                    return
        self.cast = f, side, slot, actor["hp"], bars, style.boss
        self.next_cast = f+205
        return motion_key(style.boss, side, 0), style.boss

    def _advance(self, f, s, p, motion):
        recovery = self.field.regroup(s, p)
        if recovery is not None:
            return recovery
        body = motion[36]
        x, y = p["center_x"], p["lane_y"]
        if body["mode"] != 2 or body["vertical_offset"]:
            return 0, "等落地"
        cx = (s.get("camera") or {}).get("x")
        if self.last_camera != cx or self.last_x is None or abs(self.last_x-x) > 12:
            self.last_camera, self.last_x, self.stuck = cx, x, f
        age = f-self.stuck
        if x > 391 and age % 160 >= 28:
            return LEFT, "回到中场"
        if age > 26:
            phase = age % 216
            if phase < 56:
                return RIGHT | (A if phase % 10 < 4 else 0), "试打障碍"
            if phase < 115:
                return RIGHT | DOWN, "试走下侧"
            return RIGHT | UP, "试走上侧"
        return RIGHT | (UP if y > 188 else DOWN if y < 147 else 0), "分线前进"

    def _act(self, f, s, combat, motion):
        p = s.get("players", {}).get(1)
        actor, hero = combat.get(36, {}), motion.get(36, {})
        fire = self.fire.decide(f, s, combat, motion, guarded=1 in self.guard_keys)
        prompt = s.get("prompt")
        if prompt != self.prompt:
            self.prompt, self.choice_at = prompt, f
        if prompt:
            # The last advance and the vote can share an input window.
            # An A in the preceding dialogue can vote to execute him.
            boss = combat.get(28, {})
            vote_soon = (prompt == "dialogue" and s.get("chapter") == 1
                         and boss.get("role") == 29 and boss.get("hp") == 1)
            yes = prompt == "surrender" or vote_soon
            if prompt == "surrender":
                self.rematch = True
            vote = B if yes else A
            if (s.get("choice_marks") or {}).get("B" if yes else "A"):
                return 0, "等投票结束"
            return (vote if (f-self.choice_at) % 18 < 4 else 0), "劝降" if yes else "对话或选路"
        if s.get("transition") or not s.get("chapter") or not p or not actor.get("hp"):
            return 0, "过场或等待出场"
        if (s.get("horse_race") or {}).get("stage") == "running":
            return (A if f % 6 < 3 else 0), "赛马"
        if (actor.get("role") != actor.get("form") or not _body(hero)
                or reactions.identified_players(s).get(1, (None, None))[1] != actor.get("role")):
            return 0, "等角色核对"
        if 1 in self.guard_keys:
            return self.guard_keys[1], self.guard.reasons[1]
        if fire is not None:
            return fire
        if p.get("open_panel"):
            return (C if f%16 < 3 else 0), "收盘"
        if s.get("pause_combat") or s.get("position_suspended"):
            return 0, "等控制权"
        targets = [e for e in s.get("enemies", ()) if _target(e, combat, motion)]
        obscured = self.chains.obscured(1, s, combat, motion, targets)
        if obscured is not None:
            return obscured
        if not reactions.ready(p):
            return reactions.inward(p), "回屏"
        if self.exit_keys is not None:
            return self.exit_keys[0], "沿出口指示前进"
        supplies = (s.get("chapter") == 1 and hero["mode"] == 2 and
                    any(d.get("item_id") in (items.WATER, items.FIRE) for d in s.get("drops", ())))
        if (1 not in self.chains.active or supplies) and 1 not in self.special.active and not self.cast:
            if 1 not in self.chains.active:
                escape = self._escape(f, s, actor["role"], motion, targets)
                if escape is not None:
                    return escape
            loot = self._take(f, s, p, targets)
            if loot is not None:
                return loot
            box = self.field.chest(s, {1: p}, targets, motion) if 1 not in self.chains.active else {}
            if box:
                return box[1]
        e = self.special.target(1, targets) or self.chains.target(1, targets)
        if self.cast:
            e = next((t for t in targets if 27+t["slot"] == self.cast[2]), None)
        if not e and (self.cast or 1 in self.chains.active):
            self.cast = None
            return 0, "目标离场"
        if not targets:
            return self._advance(f, s, p, motion)
        self.last_x = None
        if not e:
            def cost(t):
                dx, dy = _aim(1, t, motion)
                body = motion[t["slot"]+27]
                return (abs(dx) + 3*abs(dy) + 40*(body["mode"] == 8)
                        + abs(body["vertical_offset"]) - 32*bool(t.get("is_boss")))
            e = min(targets, key=cost)
        action = self.special.engage(s, combat, motion, 1, e)
        if action is not None:
            return action
        if 1 not in self.chains.active:
            action = self._meter(f, s, p, combat, motion, e, targets)
            if action is not None:
                return action
        action = self.chains.engage(s, combat, motion, 1, e, crowded=len(targets) >= 3)
        return action or _approach(f, 1, p, e, s, motion)

    def decide(self, f, s, combat, motion):
        scene = (s.get("chapter_signal"), s.get("phase_byte"))
        if self.previous != f-1 or scene != self.last_scene:
            self.last_x = self.loot = self.cast = self.retreat = None
            self.next_retreat = f
            self.exit = reactions.StreetExit()
            self.stuck, self.next_cast, self.rematch = f, f, False
        self.previous, self.last_scene = f, scene
        self.field.observe(f, s, combat, motion)
        self.chains.begin(f, s, combat, motion)
        self.special.begin(f, s, combat, motion)
        self.guard_keys = self.guard.poll(f, s, combat, motion, rematch=self.rematch)
        self.exit_keys = self.exit.poll(s)
        moves = self.tactics.poll(f, s, combat, motion, self.guard, self.guard_keys, {1},
                                  busy={1} if self.cast or self.chains.active or self.special.active else (),
                                  protected=self.exit_keys is not None)
        key, label = moves[1] if 1 in moves else self._act(f, s, combat, motion)
        self.tactics.finish(f, (key,))
        if self.cast and label != self.cast[-1]:
            self.cast = None
        self.labels = {1: label}
        self.special.finish((key,))
        self.chains.finish((key,))
        return (key,)
