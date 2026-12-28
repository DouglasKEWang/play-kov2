"""One-credit N/R solo trial. Live observations only, no recorded route or fixed battle clock."""
if __package__:
    from . import solo_redblade as redblade
    from . import live_items as items, reactions
    from .live_chain import Chains, SPEARS, _body
    from .live_field import Field
    from .live_special import BossSpecial
    from .live_deity import Summons
    from .live_tactics import Tactics
    from .solo_fire import Fire
    from .solo_xinye import Xinye
    from .solo_changban import Changban
    from .solo_well import Well
    from .solo_counsel import Counsel
    from .solo_duel import Duel
    from . import solo_campaign, solo_jiangling, solo_yiling
    from .solo_nanjun import Nanjun
    from .solo_lotus import LotusApproach
    from .solo_mount import Mount, ally
    from . import solo_river
    from .solo_hold import Hold
    from .solo_chifeng import ChiFeng
    from .solo_equip import StarterRelease
    from .solo_zuoci import ZuoCi, HeldFan
    from .solo_reserve import GateRecovery, Reserve, banking, HerbRecovery, ShoreSupply
    from .live_squad import _target, _approach, _aim
    from .live_moves import motion_key, STYLES
    from .pgm import A, B, C, LEFT, RIGHT, UP, DOWN
else:
    import solo_redblade as redblade
    import live_items as items
    import reactions
    from live_chain import Chains, SPEARS, _body
    from live_field import Field
    from live_special import BossSpecial
    from live_deity import Summons
    from live_tactics import Tactics
    from solo_fire import Fire
    from solo_xinye import Xinye
    from solo_changban import Changban
    from solo_well import Well
    from solo_counsel import Counsel
    from solo_duel import Duel
    import solo_campaign
    import solo_jiangling
    import solo_yiling
    from solo_nanjun import Nanjun
    from solo_lotus import LotusApproach
    from solo_mount import Mount, ally
    import solo_river
    from solo_hold import Hold
    from solo_chifeng import ChiFeng
    from solo_equip import StarterRelease
    from solo_zuoci import ZuoCi, HeldFan
    from solo_reserve import GateRecovery, Reserve, banking, HerbRecovery, ShoreSupply
    from live_squad import _target, _approach, _aim
    from live_moves import motion_key, STYLES
    from pgm import A, B, C, LEFT, RIGHT, UP, DOWN


class Pilot:
    """General exploration. Timed two-player room solutions belong to live_duo."""

    def __init__(self, goal="auto", *, mode="N"):
        self.counsel = Counsel(mode, enable=goal == "auto")
        self.chains = Chains(goal)
        self.guard = reactions.Defense(breakout=True)
        self.special = BossSpecial()
        self.summons = Summons()
        self.fire = Fire()
        self.ship = None
        self.nanjun = Nanjun()
        self.mount = Mount()
        self.zuoci = ZuoCi()
        self.reserve = Reserve()
        self.herb_recovery = HerbRecovery()
        self.bears = solo_river.SplitBears()
        self.city = Xinye()
        self.changban = Changban()
        self.well = Well()
        self.duel = Duel()
        self.route = None
        self.tactics = Tactics(mission=True, recruit_zhang_he=False)
        self.field = Field()
        self.exit = reactions.StreetExit()
        self.labels = {}
        self.previous = self.prompt = None
        self.last_x = self.last_camera = self.last_scene = None
        self.choice_at = self.stuck = self.next_cast = 0
        self.cast = self.loot = self.closing_bomb = None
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
        lower, upper = s.get("boss") or {}, s.get("second_boss") or {}
        # Only the opening pincer in the normal finale has been tested.
        # Sun Quan and Cao Cao can rush the same lane from opposite sides.
        pair = ((s.get("chapter_signal"), s.get("phase_byte")) == (6, 8)
                and lower.get("name") == "孙权" and upper.get("name") == "曹操"
                and (lower.get("hp_pixels") or 0) > 352 and (upper.get("hp_pixels") or 0) > 352)
        if not pair and (lower or upper or any(e.get("is_boss") for e in targets)):
            return
        if (not all(type(camera.get(k)) is int for k in ("x", "y"))
                or hero["mode"] != 2 or hero["vertical_offset"]):
            return
        x, y = hero["world_x"] - camera["x"], hero["world_y"] - camera["y"]
        pressure = []
        for e in targets:
            if pair and not self.retreat and (not e.get("is_boss") or e.get("slot") not in
                                              (lower.get("slot"), upper.get("slot"))):
                continue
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
            if pair and not flanked:
                return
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

    def _shore_water(self, f, s, p):
        """Bridge the two-frame blink at the fixed landing on the oil river."""
        owner = p.get("character_id")
        prior = getattr(self, "shore_water", None)
        self.shore_water = None
        if ((s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal")) != (6, 4, 4)
                or (s.get("camera") or {}).get("x") != 1600 or not (owner in (8, 17) and p.get("weapon_id_hint") == "0x0254"
                   or owner == 7 and p.get("weapon_id_hint") == "0x0253") or p.get("form_hint") or p.get("open_panel")
                or not p.get("position_valid") or not p.get("panel_closed") or p.get("pose_hint")
                or not p.get("lives_with_current") or set(s.get("players") or {}) != {1}
                or s.get("transition") or s.get("prompt") or s.get("edge_attacks")
                or s.get("position_suspended") or s.get("pause_combat") or s.get("boss")
                or type(s.get("timer_hint")) is not int or s["timer_hint"] < 8
                or not all(type(p.get(k)) is int for k in ("center_x", "lane_y"))
                or p.get("item_candidates") is None or not items.capacity(p, items.WATER)
                or items.quantity(p, items.WATER)):
            return
        drops = s.get("drops", ())
        found = [d for d in drops if d.get("item_id") == items.WATER]
        if any(d.get("observed_heal_pixels") for d in drops):
            return
        if prior and (prior[0] != owner or not 0 < f-prior[1] <= (3 if owner == 7 and found else 2)):
            prior = None
        if owner == 7:
            # Only pursue a missed bottle after the solitary tiger is
            # knocked back to the right. Stop if it closes or help arrives.
            tigers = s.get("enemies") or ()
            if len(tigers) != 1:
                return
            tiger = tigers[0]
            tx = tiger.get("center_x")
            if not prior and (tiger.get("shape") != 0x53D3FE or s.get("hit_lanes")):
                return
            if tiger.get("palette") != 14 or type(tx) is not int or tx-p["center_x"] < 105:
                return
        if found:
            x, y = found[0].get("center_x"), found[0].get("lane_y")
            if (len(found) != 1 or found[0].get("kind") != "inventory" or x != 39
                    or type(y) is not int or not 168 <= y <= 220
                    or items.distance(p, found[0]) > 220):
                return
            first = prior[2] if prior and prior[3:] == (x, y) else f
            self.shore_water = owner, f, first, x, y
        elif prior and not drops:
            self.shore_water = prior
        else:
            return
        _, _, first, x, y = self.shore_water
        if f-first >= 100:
            return
        # Keep walking across a blink, but only start the pickup on a visible bottle.
        key = items.go(p, x, y, radius=8, margin=3)
        return key or (A if found and (f//4) % 2 else 0), "靠近油江岸边的神龙古水"

    def _closing_bomb(self, f, s, p, targets, drop, age):
        # Long spear users can call Xiahou Dun later. Extend the ordinary walk
        # only while one last recruit supply is in sight and getting closer.
        prev = getattr(self, "closing_bomb", None)
        self.closing_bomb = None
        if (self.counsel.mode != "R" or s.get("chapter") != 1
                or p.get("weapon_id_hint") != "0x0254" or not p.get("position_valid")
                or targets or s.get("enemies") or s.get("edge_attacks") or s.get("boss")
                or s.get("prompt") or s.get("transition") or s.get("fire_sites")
                or type(s.get("timer_hint")) is not int or s["timer_hint"] < 15
                or drop.get("item_id") != items.FIRE or drop.get("kind") != "inventory"
                or items.quantity(p, items.FIRE) not in (2, 3)
                or sum(d.get("item_id") == items.FIRE for d in s["drops"]) != 1):
            return False
        cam = s.get("camera") or {}
        if not all(type(k) is int for k in (cam.get("x"), cam.get("y"), drop.get("shape"))):
            return False
        anchor = drop["shape"], drop["center_x"] + cam["x"], drop["lane_y"] + cam["y"]
        dist = items.distance(p, drop)
        if not prev or prev[:2] != (f - 1, anchor):
            if age < 100:
                self.closing_bomb = f, anchor, f, dist, dist, f, None, None
            return False
        _, _, start, base, best, changed, deadline, arrived = prev
        if dist < best:
            best, changed = dist, f
        if age == 100:
            if f - start < 24 or base - dist < 60 or dist > 128 or f - changed > 4:
                return False
            # Estimate remaining approach from observed progress, then allow a
            # single pickup animation. Never refresh this deadline while idle.
            walk = (dist * (f - start)) // (base - dist)
            deadline = f + min(walk + 36, 84)
        if age >= 100:
            if deadline is None or f >= deadline:
                return False
            if not items.go(p, drop["center_x"], drop["lane_y"]):
                arrived = arrived or f
                if f - arrived >= 32:
                    return False
            elif f - changed > 6 or arrived or dist > best + 8:
                return False
        self.closing_bomb = f, anchor, start, base, best, changed, deadline, arrived
        return age >= 100

    def _take(self, f, s, p, targets):
        # On a clear shore the ordinary pickup works. Only a pursuer
        # can pull us away when the bottle blinks.
        if (s.get("phase_byte") == 4 and targets) or getattr(self, "shore_water", None):
            water = self._shore_water(f, s, p)
            if water is not None:
                return water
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
        age = f-self.loot[1]
        if self._closing_bomb(f, s, p, targets, d, age) or age < 100:
            return items.pickup(p, d, f//4), "拾取" + (d.get("name") or d.get("item_id") or "补给")
        # The guard can consume the normal pickup window. With 青釭剑
        # chasing across the shore cost 29 HP. Wait out recovery only
        # when the bottle is still at our feet and the clock allows it.
        if (d.get("item_id") != items.WATER or items.quantity(p, items.WATER)
                or (s.get("chapter_signal"), s.get("phase_byte")) != (6, 4)):
            return None
        hand, distance = p.get("weapon_id_hint"), items.distance(p, d)
        ice = hand == "0x024D" and age < 188 and distance <= 176
        sword = (hand == "0x024A" and p.get("character_id") == 4 and age < 212
                 and distance <= 36 and (s.get("timer_hint") or 0) >= 8
                 and 0 <= d["center_x"] < 448 and 0 <= d["lane_y"] < 224)
        if ice or sword or redblade.reach(s, p, d, age, distance, targets):
            key = items.go(p, d["center_x"], d["lane_y"], radius=11, margin=5)
            return key or (A if (f//4) % 2 else 0), "格挡后对准油江岸边的神龙古水"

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
        panel = s.get("boss") or s.get("second_boss")
        if (f < self.next_cast or not e.get("is_boss") or not panel
                or (role in (9, 20) and p.get("weapon_id_hint") == "0x0255")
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

    def _advance(self, f, s, p, motion, combat=None):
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
        if combat and hasattr(self, "lower_bank") and getattr(self.counsel, "edge_step", False):
            leave = self.lower_bank.regroup(f, s, combat, motion)
            if leave is not None:
                return leave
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
        fire = self.fire.decide(f, s, combat, motion, guarded=1 in self.guard_keys,
                                anticipate=self.counsel.room_aware(), expert=self.counsel.mode == "R")
        prompt = s.get("prompt")
        if prompt != self.prompt:
            self.prompt, self.choice_at = prompt, f
        if prompt and self.route is not None:
            return self.route
        if prompt == "choice" and s.get("chapter") in (4, 5):
            branch = solo_campaign.vote(f, self.choice_at, s, actor.get("form"), p)
            if branch is not None:
                return branch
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
        if self.route is not None and ally(s, actor):
            return self.route
        if (actor.get("role") != actor.get("form") or not _body(hero)
                or reactions.identified_players(s).get(1, (None, None))[1] != actor.get("role")):
            return 0, "等角色核对"
        if 1 in self.guard_keys:
            return self.guard_keys[1], self.guard.reasons[1]
        if fire is not None:
            return fire
        if self.route is not None:
            return self.route
        if p.get("open_panel"):
            return (C if f%16 < 3 else 0), "收盘"
        if s.get("pause_combat") or s.get("position_suspended"):
            # With just one player, clipping our own feet can be the only
            # reason for a pause. Never try to attack an unlocated enemy.
            inward = reactions.inward(p)
            camera = s.get("camera") or {}
            if (inward and p.get("position_valid") is False and not s.get("position_suspended")
                    and not (s.get("dam") or {}).get("flash_level") and not p.get("pose_hint")
                    and hero["mode"] == 2 and not hero["vertical_offset"]
                    and all(type(camera.get(k)) is int for k in ("x", "y"))):
                if p.get("clipped_edge") == "bottom":
                    x = hero["world_x"] - camera["x"]
                    inward |= LEFT if x > 290 else RIGHT if x < 158 else 0
                self.check_bank = inward == UP and p.get("clipped_edge") == "bottom"
                return inward, "脚点出界，先回到可见区域"
            return 0, "等控制权"
        targets = [e for e in s.get("enemies", ()) if _target(e, combat, motion)]
        if not hasattr(self, "deck_watch"):
            self.deck_watch = solo_campaign.DeckWatch()
        extra = self.deck_watch.find(f, s, combat, motion, targets)
        if extra and _target(extra, combat, motion):
            targets.append(extra)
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
            # Expert 莽张飞 can swing past the moving seal at the wider loot radius.
            if (self.counsel.mode == "R" and actor.get("role") == 12 and p.get("character_id") == 10
                    and s.get("chapter") == 1 and not s.get("enemies") and not s.get("prompt")
                    and p.get("position_valid") and hero["mode"] == 2 and not hero["vertical_offset"]
                    and not items.quantity(p, items.XIAHOU_SEAL) and items.capacity(p, items.XIAHOU_SEAL)):
                seal = next((d for d in s.get("drops", ()) if d.get("item_id") == items.XIAHOU_SEAL
                             and type(d.get("center_x")) is int and type(d.get("lane_y")) is int), None)
                if seal:
                    key = items.go(p, seal["center_x"], seal["lane_y"], radius=7, margin=4)
                    return key or (A if f % 6 == 5 else 0), "贴近夏侯惇令再拾取"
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
        save_bars = banking(s, combat, p, self.counsel.mode)
        if not (save_bars or self.cast or self.special.active or self.chains.active):
            urgent = self.duel.decide(f, s, combat, motion)
            if urgent is not None:
                return urgent
        if not targets:
            return self._advance(f, s, p, motion, combat)
        self.last_x = None
        if not e:
            e = solo_campaign.palace_target(s, combat, motion, targets)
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
        if not save_bars and not self.cast and not self.special.active:
            chain = self.chains.active.get(1)
            if chain is None or not chain.hit and f-chain.started > 18:
                cast = self.summons.start(f, s, combat, motion, 1, e)
                if cast:
                    self.chains.cancel(1, "神将术接管")
                    return cast
        if not save_bars and 1 not in self.chains.active:
            action = self._meter(f, s, p, combat, motion, e, targets)
            if action is not None:
                return action
        action = self.chains.engage(s, combat, motion, 1, e, crowded=len(targets) >= 3)
        return action or _approach(f, 1, p, e, s, motion)

    def _exclusive(self, key, label):
        # These inputs bypass begin()/poll(). Keep their in-flight actions
        # intact, but do not report a hit, item or block from the prior frame.
        self.chains.events.clear()
        self.special.events.clear()
        self.tactics.events.clear()
        self.guard.reasons.clear()
        self.labels = {1: label}
        return (key,)

    def decide(self, f, s, combat, motion):
        scene = (s.get("chapter_signal"), s.get("phase_byte"))
        if not hasattr(self, "summons"):
            self.summons = Summons()
        follow = self.summons.tick(f, s, combat, motion, (1,))
        if follow:
            if self.summons.active.officer == 44:
                self.counsel.watch_crane(f, s, combat, motion)
            self.counsel.current = self.counsel.picked = self.counsel.sample = None
            return self._exclusive(*follow[1])
        if not hasattr(self, "starter_release"):
            self.starter_release = StarterRelease()
        if scene == (2, 4):
            # The rooftop wait can include a wheel operation. Don't let
            # navigation mistake time in the wheel for a blocked passage.
            release = self.starter_release.decide(f, s, combat, motion,
                                                 blocked=bool(self.cast or self.tactics.items.active))
            if release is not None:
                self.counsel.sample = self.counsel.picked = None
                return self._exclusive(*release)
        if self.previous != f-1 or scene != self.last_scene:
            self.last_x = self.loot = self.cast = self.retreat = self.closing_bomb = None
            self.next_retreat = f
            self.exit = reactions.StreetExit()
            self.stuck, self.next_cast, self.rematch = f, f, False
        self.previous, self.last_scene = f, scene
        self.field.observe(f, s, combat, motion)
        self.chains.begin(f, s, combat, motion)
        self.special.begin(f, s, combat, motion)
        self.guard_keys = self.guard.poll(f, s, combat, motion, rematch=self.rematch)
        self.exit_keys = self.exit.poll(s)
        protect_herb = protect_lotus = False
        role = combat.get(36, {}).get("form")
        expert = self.counsel.mode == "R"
        self.city.eagle_approach = role in (6, 17) and self.counsel.mode in ("N", "R")
        city_actors = self.counsel.xinye_actors(s, combat, motion)
        self.route = self.city.decide(f, s, city_actors, motion)
        if s.get("chapter") == 3:
            self.route = None
            if role in (5, 8, 16, 19):
                if not hasattr(self, "well"):
                    self.well = Well()
                self.route = self.well.decide(f, s, combat, motion)
            if self.route is None:
                self.route = self.changban.decide(f, s, combat, motion, mode=self.counsel.mode,
                                                  guarded=1 in self.guard_keys)
        elif s.get("chapter") == 4:
            actors = self.counsel.ship_actors(s, combat, motion)
            self.ship, self.route = solo_campaign.board(getattr(self, "ship", None), s, actors, motion)
            if scene in ((4, 5), (4, 18)):
                if not hasattr(self, "hold"):
                    self.hold = Hold()
                action = self.hold.decide(f, s, actors, motion,
                                          busy=bool(1 in self.guard_keys or self.tactics.items.active))
                if action is not None:
                    self.route = action
            if self.route is None and role in (1, 12):
                self.route = self.changban.spare(f, s, combat, motion, mode=self.counsel.mode,
                                                 guarded=1 in self.guard_keys)
        else:
            self.ship = None
            if s.get("chapter_signal") == 5:
                if (s.get("phase_byte") == 0 and role == 14 and self.counsel.enable
                        and not self.tactics.items.active and 1 not in self.guard_keys):
                    if not hasattr(self, "white_tiger"):
                        self.white_tiger = solo_yiling.WhiteTiger()
                    self.route = self.white_tiger.decide(f, s, combat, motion)
                elif s.get("phase_byte") == 0 and role == 8:
                    if not hasattr(self, "lotus_approach"):
                        self.lotus_approach = LotusApproach()
                    busy = bool(1 in self.guard_keys or self.tactics.items.active or self.cast
                                or self.chains.active or self.special.active)
                    self.route = self.lotus_approach.decide(f, s, combat, motion, blocked=busy)
                    protect_lotus = self.route is not None
                elif s.get("phase_byte") == 5:
                    if not hasattr(self, "clearing_exit"):
                        self.clearing_exit = solo_jiangling.ClearingExit()
                    self.route = solo_jiangling.walk(f, s, combat, motion, self.clearing_exit)
                else:
                    guide = solo_yiling if s.get("phase_byte") == 1 else solo_jiangling
                    actors = self.counsel.slope_actors(f, s, combat, motion)
                    if s.get("phase_byte") == 3:
                        if not hasattr(self, "clearing_exit"):
                            self.clearing_exit = solo_jiangling.ClearingExit()
                        self.route = guide.walk(f, s, actors, motion, self.clearing_exit)
                    else:
                        self.route = guide.walk(f, s, actors, motion)
            elif s.get("chapter_signal") == 6:
                if not hasattr(self, "mount"):
                    self.mount = Mount()
                self.mount.expert = expert
                self.route = self.mount.decide(f, s, combat, motion)
                if self.route is None and s.get("phase_byte") == 8:
                    if not hasattr(self, "bears"):
                        self.bears = solo_river.SplitBears()
                    if not hasattr(self, "herb_recovery"):
                        self.herb_recovery = HerbRecovery()
                    actors = self.counsel.bank_actors(s, combat, motion)
                    busy = (1 in self.guard_keys or self.tactics.items.active or self.cast
                            or self.chains.active or self.special.active)
                    self.route = self.herb_recovery.decide(f, s, actors, motion, blocked=busy)
                    protect_herb = self.route is not None
                    if self.route is None:
                        self.route = self.bears.decide(f, s, actors, motion)
                if self.route is None:
                    present = self.counsel.river_actors(s, combat, motion)
                    self.route = solo_river.walk(f, s, present, motion)
                    if self.route is not None and s.get("phase_byte") == 4:
                        if not hasattr(self, "shore_heading"):
                            self.shore_heading = solo_river.ShoreHeading()
                        self.route = self.shore_heading.steer(f, s, present, motion, self.route)
                    if self.route is None and s.get("phase_byte") == 0:
                        if not hasattr(self, "rush"):
                            self.rush = solo_river.BridgeRush()
                        self.route = self.rush.decide(f, s, combat, motion)
                if self.route is None and s.get("phase_byte") == 2:
                    if not hasattr(self, "zuoci"):
                        self.zuoci = ZuoCi()
                    if not hasattr(self, "reserve"):
                        self.reserve = Reserve()
                    encounter = s
                    if role == 16:
                        if not hasattr(self, "held_fan"):
                            self.held_fan = HeldFan()
                        encounter = self.held_fan.observe(f, s, combat)
                    actors = self.counsel.crane_actors(encounter, combat, motion)
                    if not self.tactics.items.active:
                        room = actors if role in (9, 20) else combat
                        self.route = self.reserve.decide(f, encounter, room, motion)
                    if self.route is None:
                        free = not (self.cast or self.special.active or self.chains.active
                                    or self.tactics.items.active or self.guard_keys or self.counsel.current)
                        self.route = self.zuoci.decide(f, encounter, actors, motion,
                                                       summons=self.summons if free else None)
            elif s.get("chapter_signal") == 7:
                if not hasattr(self, "nanjun"):
                    self.nanjun = Nanjun()
                actors = self.counsel.stair_actors(s, combat, motion)
                self.route = self.nanjun.decide(f, s, actors, motion, mode=self.counsel.mode)
                if self.route is None and s.get("phase_byte") == 0 and expert:
                    if not hasattr(self, "gate_recovery"):
                        self.gate_recovery = GateRecovery()
                    busy = bool(1 in self.guard_keys or self.tactics.items.active or self.cast
                                or self.chains.active or self.special.active or self.exit_keys is not None)
                    room = self.counsel._actors(s, combat, motion)
                    self.route = self.gate_recovery.decide(f, s, room, motion, blocked=busy)
                    protect_herb = self.route is not None
        # The first two sets of comparisons predate room filtering and
        # include counterattacks while waiting for the fire.
        observe_fire = self.counsel.room_aware()
        protect_fire = observe_fire and self.fire.waiting(f, s)
        moves = self.tactics.poll(f, s, combat, motion, self.guard, self.guard_keys, {1},
                                  busy={1} if self.cast or self.chains.active or self.special.active else (),
                                  protected=protect_fire or self.route is not None or self.exit_keys is not None)
        self.check_bank = False
        key, label = moves[1] if 1 in moves else self._act(f, s, combat, motion)
        if (self.summons.active and self.summons.active.officer == 44
                and self.route != (key, label)):
            self.summons.active = None
        if self.summons.active or protect_lotus:
            if self.summons.active and self.summons.active.officer == 44:
                self.counsel.watch_crane(f, s, combat, motion)
            # Do not replace a live summoning input with the older, generic
            # meter command. Guard, route and supply checks already ran.
            self.counsel.current = self.counsel.sample = self.counsel.picked = None
            advice = None
        else:
            advice = self.counsel.decide(f, s, combat, motion,
                                        hold_fire=observe_fire and self.fire.waiting(f, s))
        if advice is not None and not protect_herb:
            # The planned wave key will not reach the pad. Never append
            # the rest of a directional motion to the evasive input.
            self.duel.cast = None
            self.summons.active = None
            key, label = advice[0], "临战调整 " + advice[1]
        if (self.check_bank and advice is None and key == UP
                and getattr(self.counsel, "edge_step", False)):
            if not hasattr(self, "lower_bank"):
                self.lower_bank = solo_river.LowerBank()
            adjust = self.lower_bank.leave(f, s, combat, motion)
            if adjust is not None:
                key, label = adjust
        if scene != (2, 4):
            busy = (protect_fire or advice is not None or 1 in moves or self.guard_keys or self.cast
                    or self.exit_keys is not None or self.tactics.items.active or self.chains.active
                    or self.special.active or key & ~(UP | DOWN | LEFT | RIGHT))
            release = self.starter_release.decide(f, s, combat, motion, blocked=bool(busy),
                                                 dock=self.ship == RIGHT and key == (RIGHT | DOWN))
            if release is not None:
                key, label = release
        if role in (5, 16) and scene[0] == 4 and scene[1] in (2, 3, 5, 18):
            if not hasattr(self, "sword_path"):
                self.sword_path = ChiFeng()
            mission = self.sword_path.decide(f, s, self.counsel.sword_actors(s, combat, motion), motion)
            if mission is not None:
                key, label = mission
                self.duel.cast = None
                self.counsel.current = self.counsel.sample = self.counsel.picked = None
        if (scene == (6, 4) and self.counsel.enable
                and (self.counsel.mode, role) in (("N", 5), ("R", 20))):
            if not hasattr(self, "shore_supply"):
                self.shore_supply = ShoreSupply()
            blocked = (self.guard_keys or self.tactics.items.active or self.cast or self.chains.active
                       or self.special.active or self.counsel.current or advice is not None or 1 in moves
                       or self.exit_keys is not None or key & ~(UP | DOWN | LEFT | RIGHT | C))
            supply = self.shore_supply.decide(f, s, combat, motion, blocked=bool(blocked), expert=expert)
            if supply is not None:
                key, label = supply
        self.tactics.finish(f, (key,))
        if self.cast and label != self.cast[-1]:
            self.cast = None
        self.labels = {1: label}
        self.special.finish((key,))
        self.chains.finish((key,))
        return (key,)
