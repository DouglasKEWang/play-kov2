"""China 204 N, solo Changban. The pilot still owns combat and immediate defense."""
if __package__:
    from . import live_items as items, live_pack, reactions, solo_spear, solo_sword
    from .live_armory import held, walk
    from .live_longban import GO_LEFT, elder_position
    from .live_moves import STYLES, motion_key
    from .live_weapon_policy import may_seek
    from .solo_well import objectives
    from .pgm import A, B, DOWN, LEFT, RIGHT, UP
else:
    import live_items as items
    import live_pack
    import reactions
    import solo_spear
    import solo_sword
    from live_armory import held, walk
    from live_longban import GO_LEFT, elder_position
    from live_moves import STYLES, motion_key
    from live_weapon_policy import may_seek
    from solo_well import objectives
    from pgm import A, B, DOWN, LEFT, RIGHT, UP


SPEAR = live_pack.SPEAR
PLAIN = "0x0242"


def _meter_cover(s, p, hp):
    """At critical HP, keep enough for one A+B and avoid a hurried wheel change."""
    bars = p.get("gauge_full")
    selected = p.get("hud_item_id")
    return (8 < hp < 15 and p.get("lives_with_current") == 1 and p.get("weapon_id_hint") == PLAIN
            and type(bars) is int and 1 <= bars <= 5 and selected != "0x022A"
            and items.item_ready(s, 1, selected))


def _choice(p, hp, mode="N"):
    # The refugee room is *before* this vote. Don't go to Jiangxia for a
    # spear that was missed. Neither the archers nor Sun Quan gain it there.
    hero = p["character_id"] % 9
    if solo_spear.enabled(p["character_id"], mode):
        return A, "长坂坡救主，留气在桥头取丈八蛇矛"
    if hero == 4:
        return A, "长坂坡救主，保留长剑的百鸟朝凤和兽咬"
    if hero == 5:
        return A, "长坂坡救主，先看井口是否安全"
    if hero == 7 and p.get("weapon_id_hint") == "0x0253" and items.WATER in objectives(p):
        return A, "巫刀已在手，走长坂坡争取井下神龙古水"
    if (mode == "R" and hero == 7 and p.get("weapon_id_hint") == "0x0253"
            and held(p, items.WATER)):
        return A, "巫刀和神龙古水齐备，走长坂坡避开江夏的弩车"
    if (hero in (1, 7) and p.get("lives_with_current") == 2 and hp >= 50
            and "item_candidates" in p and not held(p, items.HERB) and items.capacity(p, items.HERB)):
        return B, "江夏求援，途中留意薤叶芸香与令旗"
    return A, "长坂坡救主，避开江夏额外的司马懿战"


_BOWMEN = (0x4CBB33, 0x4CBCDB, 0x4CBE4C, 0x4CBFC2, 0x4CD48D, 0x4CD603, 0x4CD774)


def _cart_driver(f, s, cam, x, y):
    """At the second barrier a seated driver has no fighting slot yet."""
    if s.get("section_signal") != 2 or s.get("exit_hint"):
        return
    rows = s.get("sprites", ())
    lanes = []
    for u, v, w, h, pal, flip, shape in rows:
        if ((w, h, pal, flip) != (144, 42, 6, 1) or shape not in (0x7842D4, 0x7848D5)
                or not (-w < u < 448 and -h < v < 224)
                or not 0 <= u + w + cam["x"] - x <= 34):
            continue
        if any((width, colour, turn) == (80, 25, 1) and 72 <= height <= 74
               and sprite in _BOWMEN and abs(left + width//2 - u - w) <= 15
               and abs(top + height - v - h) <= 4
               for left, top, width, height, colour, turn, sprite in rows):
            lanes.append(v + h + cam["y"])
    if not lanes:
        return
    lane = min(lanes, key=lambda aim: abs(aim-y))
    if abs(lane-y) > 4:
        return (DOWN if y < lane else UP), "对准江夏弩车手脚线"
    if reactions.face_left(s, s["players"][1]) is not False:
        return RIGHT, "先转向江夏弩车手"
    # Holding forward after aligning from above can trigger a directional
    # move that misses the driver. Release it and tap A from the ground.
    return (A if f % 8 < 4 else 0), "松开方向，普通攻击打落江夏弩车手"


def _jiangxia(f, s, body):
    """The tall, then low barricades are props and never appear in the foe list."""
    cam = s.get("camera") or {}
    if (not all(type(cam.get(k)) is int for k in ("x", "y"))
            or any(d.get("item_id") == items.HERB for d in s.get("drops", ()))):
        return
    x, y = body["world_x"], body["world_y"]
    targets = []
    for u, v, w, h, pal, _, shape in s.get("sprites", ()):
        if pal != 8 or not (-w < u < 448 and -h < v < 224):
            continue
        if (w, h, shape) == (112, 137, 0x78D2BD):
            tx, ty = u+cam["x"]+56, v+cam["y"]+h
        elif (w, h, shape) == (128, 86, 0x78BF9C):
            tx, ty = u+cam["x"]+64, v+cam["y"]+74
        elif w in (144, 160) and 0x77A000 <= shape < 0x77DD97:
            tx, ty = u+cam["x"]+w-58, v+cam["y"]+h-7
        else:
            continue
        # Clear the upper passage. Chasing the other row after the first
        # breaks can push the player into the bottom boundary under fire.
        if 8 <= tx-x <= 120 and ty <= 217:
            targets.append(ty)
    if targets:
        ty = min(targets, key=lambda t: abs(t-y))
        if abs(ty-y) > 5:
            return (UP if y > ty else DOWN), "江夏上路，对准木障或弩车"
        return RIGHT | (A if f % 6 < 3 else 0), "江夏上路，前进时连按普通攻击破障"
    return _cart_driver(f, s, cam, x, y)


class Changban:
    weapon_goal = None

    def __init__(self, *, weapon_goal=None):
        self.weapon_goal = weapon_goal
        self.previous = self.hero = self.vote = self.elder = None
        self.door = self.inside = self.received = self.leave = self.equip = None
        self.rescue = self.saved = self.returning = None
        self.entered = False
        self.spear_quiet = self.spear_cover = None
        self.pearl = None
        self.spear = None
        self.sword = None
        self.well_contact = False
        self.well_approach = None
        self.rim_stop = None
        self.rim_back = None
        self.blocked_return = None
        self.left_notice = None
        self.issue = None

    def spare(self, f, s, combat, motion, *, mode="N", guarded=False):
        """A full Zhang He rematch can leave no safe equipment window on the bridge."""
        p = (s.get("players") or {}).get(1) or {}
        if (guarded or s.get("chapter") != 4 or set(s.get("players") or {}) != {1}
                or not solo_spear.enabled(p.get("character_id"), mode)
                or s.get("transition") or s.get("prompt") or s.get("position_suspended")):
            return
        if getattr(self, "spear", None) is None:
            self.spear = solo_spear.Spear()
        return self.spear.spare(f, s, combat, motion)

    def decide(self, f, s, combat, motion, *, mode="N", guarded=False, protect_spear=False):
        p = (s.get("players") or {}).get(1) or {}
        actor, body = combat.get(36) or {}, motion.get(36) or {}
        hero = p.get("character_id")
        if (s.get("chapter") != 3 or set(s.get("players") or {}) != {1}
                or type(hero) is not int or not 0 <= hero < 18):
            return
        if self.previous != f-1 or self.hero != hero:
            # Room transitions can briefly hide 1P. Keep the visit, never a
            # pending button or menu action, over this short observation gap.
            entered = self.hero == hero and self.previous is not None and 0 < f-self.previous < 180 and self.entered
            self.__init__(weapon_goal=self.weapon_goal)
            self.entered = entered
        self.previous, self.hero = f, hero
        role = reactions.PLAYER_ROLES[hero]
        phase, section = s.get("phase_byte"), s.get("section_signal")
        if hero == 13 and mode == "R" and phase == 1 and section in (3, 4):
            if (s.get("prompt") == "dialogue" or (s.get("well") or {}).get("adou")
                    or (type(body.get("world_x")) is int and body["world_x"] >= 1962)):
                self.well_contact = True
        if hero in (4, 13) and phase == 1 and self.weapon_goal == solo_sword.NEW:
            if getattr(self, "sword", None) is None:
                self.sword = solo_sword.Sword()
            action = self.sword.decide(f, s, combat, motion, mode, guarded)
            if action is not None:
                return action
        if solo_spear.enabled(hero, mode) and phase == 1:
            if getattr(self, "spear", None) is None:
                self.spear = solo_spear.Spear()
            action = self.spear.decide(f, s, combat, motion, mode, guarded)
            if action is not None:
                return action
        if (actor.get("role") != role or actor.get("form") != role or p.get("form_hint")
                or not (actor.get("hp") or 0) > 0 or not (p.get("lives_with_current") or 0) > 0
                or s.get("boss") or s.get("second_boss") or s.get("transition")):
            self.equip = None
            return
        if s.get("prompt") == "choice" and (phase, section) == (0, 1):
            if any((s.get("choice_marks") or {}).values()):
                return 0, "等长坂分路投票结束"
            if self.vote is None:
                self.vote = f, *_choice(p, actor["hp"], mode)
            start, key, note = self.vote
            return (key if (f-start) % 18 < 4 else 0), note
        self.vote = None
        if s.get("prompt") or s.get("position_suspended"):
            return
        enemies = [e for e in s.get("enemies", ()) if e.get("slot")
                   and combat.get(27+e["slot"], {}).get("hp")]
        if self.equip:
            if phase != 6 or enemies:
                # Reinforcements can appear before the first D, even with
                # the wheel open. Yield to combat. Start from scratch only
                # after verifying the weapon and seeing a clear room.
                intact = (p.get("panel_closed") and not p.get("open_panel")
                          or p.get("open_panel") == "items" and p.get("panel_closed") is False
                          and any(r.get("id") == SPEAR for r in p.get("panel_slots") or ()))
                if (protect_spear and mode == "N" and hero == 11 and phase == 6
                        and self.spear_quiet is None and self.equip.used is None
                        and intact and p.get("weapon_id_hint") == PLAIN and held(p, SPEAR)):
                    self.spear_quiet = 0
                else:
                    self.leave = f
                self.equip = None
                return
            key = self.equip.poll(f, s)
            note = self.equip.failure or self.equip.note
            if self.equip.failure or self.equip.done:
                self.leave = f
                self.equip = None
            return key, note
        if self.spear_quiet is not None and self.leave is None:
            if phase != 6 or not protect_spear:
                self.leave = f
            elif guarded or enemies or s.get("edge_attacks"):
                self.spear_quiet = 0
                return
        if (s.get("pause_combat") or not reactions.ready(p) or body.get("mode") not in (2, 3)
                or body.get("vertical_offset") != 0 or not all(type(body.get(k)) is int
                    for k in ("world_x", "world_y"))):
            return
        if phase == 6:
            self.entered = True
            cover = (combat, motion) if protect_spear and mode == "N" and hero == 11 and not guarded else None
            return self._room(f, s, p, body, enemies, actor["hp"], cover=cover)
        if phase == 2 and section in (1, 2) and not guarded and not enemies:
            return _jiangxia(f, s, body)
        if (phase == 0 and section == 0
                and (elder_position(s) or self.elder and f-self.elder[0] <= 8)):
            return self._escort(f, s, p, role, combat, enemies)
        if phase == 0 and section in (0, 1) and hero in (2, 11) and not self.entered:
            cx = (s.get("camera") or {}).get("x")
            # The camera follows the return step and can drop below 1024
            # before the hero reaches the door. Finish by world position.
            if (type(cx) is int and (1024 <= cx <= 1180 or self.door is not None) and "item_candidates" in p
                    and may_seek(p) and p.get("weapon_id_hint") in (None, PLAIN)
                    and (p["lives_with_current"] > 1 or actor["hp"] >= 15
                         or protect_spear and mode == "N" and hero == 11 and _meter_cover(s, p, actor["hp"]))):
                if self.door is None:
                    self.door = f
                if f-self.door < 240:
                    dx = 1180 - body["world_x"]
                    key = UP if abs(dx) <= 4 else RIGHT if dx > 0 else LEFT
                    if body["world_y"] > 163:
                        key |= UP
                    return key, "对准两处草垛之间，向上进枪房"
                self.issue = "未确认草垛入口，继续向前"
        if phase == 5 and not enemies:
            return LEFT, "沿井下水道向左出井"
        if (hero == 13 and mode == "R" and phase == 1 and section == 4
                and not enemies and not guarded and body["mode"] == 2):
            step = self._approach_well(f, s, p, body, combat, motion)
            if step is not None:
                return step
        notice, self.left_notice = getattr(self, "left_notice", None), None
        if (phase == 1 and section == 5 and self.returning and not guarded
                and not s.get("enemies") and not s.get("edge_attacks") and not s.get("hit_lanes")
                and body["mode"] == 2 and 0 < (s.get("timer_hint") or 0) <= 10):
            # A second pair can linger in the slots after Adou. Follow a
            # confirmed left arrow across its blink, only while both are
            # stationary and the player still has an unobstructed path.
            slots = [i for i in range(28, 36) if combat.get(i, {}).get("hp")]
            if (len(slots) == 2 and {combat[i].get("role") for i in slots} == {58, 59}
                    and all(solo_sword.positioned(motion.get(i, {})) and motion[i]["mode"] == 2
                            and not motion[i]["vertical_offset"] and motion[i].get("attack_group") == 0
                            for i in slots)):
                pair = [(i, combat[i]["role"], combat[i]["hp"], motion[i]["world_x"],
                         motion[i]["world_y"]) for i in slots]
                if any(tuple(r) in GO_LEFT for r in s.get("sprites", ())):
                    self.left_notice = f, f, pair
                elif notice and notice[0] == f-1 and 0 < f-notice[1] <= 54 and notice[2] == pair:
                    self.left_notice = f, notice[1], pair
                if self.left_notice:
                    return LEFT, "跟随井边左箭头，回桥头迎张郃"
        if (hero == 13 and mode == "R" and phase == 1 and section == 5
                and getattr(self, "well_approach", None) is not None and self.returning
                and getattr(self, "well_contact", False)
                and body["mode"] == 2 and not guarded and not s.get("enemies")
                and not s.get("edge_attacks") and not s.get("hit_lanes")
                and p.get("weapon_id_hint") == solo_sword.NEW
                and 0 < (s.get("timer_hint") or 0) <= 10):
            # Two inactive spearmen can remain in the slots while the
            # return arrow blinks. Walk left only until Zhang He enters.
            slots = [i for i in range(28, 36) if combat.get(i, {}).get("hp")]
            if (len(slots) == 2 and all(
                    combat[i].get("role") == 58 and solo_sword.positioned(motion.get(i, {}))
                    and motion[i]["mode"] == 2 and not motion[i]["vertical_offset"]
                    and motion[i].get("attack_group") == 0 for i in slots)):
                return LEFT, "井边已折返，沿长坂坡回到桥头"
        if phase == 1 and section == 4 and not enemies and not guarded:
            step = self._check_return(f, s, p, body, combat, motion)
            if step is not None:
                return step
        if phase == 1 and section in (2, 3, 4):
            return self._bridge(f, s, p, body, enemies, guarded=guarded)

    def _escort(self, f, s, p, role, combat, enemies):
        pos = elder_position(s)
        if pos:
            self.elder = f, *pos
        if not self.elder or f-self.elder[0] > 8:
            return
        _, x, y = self.elder
        if not 0 <= x < 448:
            return
        pursuers = [e for e in enemies if combat[27+e["slot"]].get("role") == 58
                    and type(e.get("center_x")) is int and type(e.get("lane_y")) is int
                    and e["center_x"] > x]
        # Move around the civilian before turning to hit the soldier behind him.
        dx, dy = x-p["center_x"], y-p["lane_y"]
        if -14 <= dx <= STYLES[role].reach+20 and abs(dy) <= 36:
            return RIGHT | (DOWN if y < 170 else UP), "让开老人撤离的脚线"
        if not pursuers:
            return
        e = min(pursuers, key=lambda foe: foe["center_x"] + abs(foe["lane_y"]-y))
        if x < p["center_x"]-14 and e["center_x"] > p["center_x"]:
            gap = min(STYLES[role].reach-12, 62)
            key = items.go(p, e["center_x"]-gap, e["lane_y"], 11, 8)
            if key:
                return key, "错开老人，拦住追兵"
            if reactions.face_left(s, p):
                return RIGHT, "转向老人身后的追兵"
            return (A if f % 9 < 3 else 0), "朝追兵普攻，保留气量"

    def _cover_box(self, f, s, p, body, enemies, hp, combat, motion):
        """Intercept the thieves once, before they get behind us."""
        bars = p.get("gauge_full")
        # Spend one bar only when the pack could finish the last life.
        if (p.get("lives_with_current") != 1 or not 0 < hp <= 40
                or self.pearl is not None or p.get("weapon_id_hint") != PLAIN or body["mode"] != 2
                or type(bars) is not int or not 1 <= bars <= 5 or reactions.face_left(s, p) is not False):
            return
        nearby = []
        pressure = set()
        swinging = False
        for e in enemies:
            slot = e["slot"] + 27
            foe = motion.get(slot, {})
            if (combat[slot].get("role") != 56 or not solo_sword.positioned(foe)
                    or foe["mode"] not in (2, 3, 6) or abs(foe["vertical_offset"]) > 32):
                continue
            dx, dy = foe["world_x"] - body["world_x"], foe["world_y"] - body["world_y"]
            if 0 < dx <= 185 and abs(dy) <= 44:
                nearby.append((dx, dy))
                pressure.add(slot)
                if (bars == 1 and foe["mode"] == 3 and abs(dy) <= 22
                        and reactions.face_left(s, e) is True):
                    swinging = True
        # Keep the final bar unless three thieves are closing in and one
        # is swinging at us. At critical HP do not open the wheel for a bead.
        if bars == 1 and (len(pressure) < 3 or not swinging or not p.get("panel_closed")
                          or p.get("inventory_slot_count") is None or "item_candidates" not in p
                          or not items.capacity(p, SPEAR)
                          or items.quantity(p, "0x022A") and not _meter_cover(s, p, hp)):
            return
        if self.spear_cover is None:
            if len(nearby) < 2 or not any(x <= 126 and abs(y) <= 22 for x, y in nearby):
                return
            start = f
        else:
            start, before, gauge, last = self.spear_cover
            if f != last + 1 or before != hp or bars != gauge or not nearby:
                return
        key = motion_key("236B", RIGHT, f - start)
        if key is not None:
            self.spear_cover = start, hp, bars, f
            return key, "日月双华挡拆箱兵"

    def _room(self, f, s, p, body, enemies, hp, *, cover=None):
        if self.inside is None:
            self.inside = f
        age = f-self.inside
        if self.hero not in (2, 11) or self.leave is not None or age >= 1700:
            return None if enemies else (LEFT, "向左退出难民房")
        if held(p, SPEAR):
            if self.received is None:
                self.received = f
            if enemies:
                return
            if self.spear_quiet is not None and self.spear_quiet < 8:
                self.spear_quiet += 1
                return 0, "确认追兵离场，重新核对长枪"
            # A last strike can clear the room while the attack is still
            # active. Wait briefly for the panel to become usable.
            if (p.get("weapon_id_hint") == PLAIN and body.get("mode") == 3
                    and p.get("panel_closed")):
                if not hasattr(self, "equip_wait"):
                    self.equip_wait = f
                if f - self.equip_wait < 54:
                    return 0, "收招后再更换红缨梨花枪"
            if (p.get("weapon_id_hint") == PLAIN
                    and live_pack.replaceable(self.hero, PLAIN, SPEAR)
                    and p.get("panel_closed") and body.get("mode") == 2):
                # Same menu protocol as in the two-player spear room, but the
                # current owner is 1P. The hand must be re-read before D or B+C.
                selected = self.spear_quiet is not None and items.item_ready(s, 1, SPEAR, 1)
                self.equip = live_pack.Upgrade(f, 1, p, confirmed_selection=selected)
                self.equip.hero, self.equip.longban = self.hero, True
                self.equip.old, self.equip.new = PLAIN, SPEAR
                return 0, "确认红缨梨花枪入包，等拾取动作结束"
            self.leave = f
            return LEFT, "红缨梨花枪已在包内，暂不切换"
        if self.received is not None or p.get("weapon_id_hint") == SPEAR:
            return None if enemies else (LEFT, "已取红缨梨花枪，向左出房")
        if not may_seek(p):
            return None if enemies else (LEFT, "背包未确认有空位，向左出房")
        loot = next((d for d in s.get("drops", ()) if d.get("item_id") == SPEAR
                     and d.get("center_x") is not None and d.get("lane_y") is not None), None)
        if loot:
            return items.pickup(p, loot, f//4), "对准红缨梨花枪拾取"
        box = next((b for b in s.get("chests", ()) if b.get("style") == "wood"
                    and b.get("world_y") == 220
                    and (b.get("world_x") in (704, 720)
                         or b.get("source") == "refuge_spear"
                         and 720 < (b.get("world_x") or 0) <= 800)), None)
        if not box:
            return None if enemies else ((0, "等右下箱掉落") if age < 50 else (LEFT, "未见枪，向左退出"))
        # The right chest center can still be off screen, but the room's
        # mapped chest slot and the thief's approach already identify it.
        if (self.pearl is None and enemies and 405 <= body["world_x"] <= 445
                and body["world_y"] >= 201 and reactions.face_left(s, p) is False
                and items.item_ready(s, 1, "0x022A")):
            self.pearl = f
            return items.D, "金珠截住右下拆箱兵"
        if enemies and hp < 25 and p["lives_with_current"] == 1 and self.pearl is not None:
            return
        if cover and enemies:
            action = self._cover_box(f, s, p, body, enemies, hp, *cover)
            if action is not None:
                return action
        key = walk(body, box["world_x"]-52, box["world_y"], 6)
        if body["world_x"] > 545 and any(
                0 < e["center_x"]-p["center_x"] <= 100 and abs(e["lane_y"]-p["lane_y"]) < 18
                for e in enemies if e.get("center_x") is not None and e.get("lane_y") is not None):
            key = 0
        if not key:
            key = RIGHT if reactions.face_left(s, p) else A if f % 9 < 3 else 0
        return key, "站在右下木箱左侧，停步打箱"

    def _recenter(self, f, s, body, rim):
        """At the right edge the near wall can stop the camera short of the well."""
        cx = (s.get("camera") or {}).get("x")
        x, y = body["world_x"], body["world_y"]
        edge = rim.get("world_x")
        if (rim.get("position_valid") is not False or type(edge) is not int
                or type(cx) is not int or body["mode"] != 2 or body["vertical_offset"]
                or s.get("edge_attacks") or any(d.get("observed_heal_pixels")
                                               for d in s.get("drops", ()))):
            return
        last, start, foot, moving = getattr(self, "rim_back", None) or (None, f, None, False)
        # One or two frames of left input can leave both feet and camera
        # fixed. Check progress on each frame and stop before walking away.
        sx = x - cx
        retreat = last == f-1 and moving and sx > 332 and f-start < 176
        if not retreat:
            if not (400 <= sx < 448 and 88 <= edge-x <= 94):
                return
            if last != f-1 or foot != (x, y, cx) or f-start >= 176:
                start = f
            retreat = f-start >= 80
        self.rim_back = f, start, (x, y, cx), retreat
        if retreat:
            return LEFT | UP, "井前画面停住，向左上离开屏幕边缘"

    def _check_return(self, f, s, p, body, combat, motion):
        # A long fight can change the wave before the Adou dialogue.
        # Test for a hard left boundary while the two bodies are inactive,
        # without treating stale positive HP as a new attack target.
        prev = getattr(self, "blocked_return", None)
        self.blocked_return = None
        well = s.get("well") or {}
        if (not self.returning or self.rescue or self.saved is not None or self.entered
                or getattr(self, "well_contact", False) or well.get("adou") or well.get("adou_notice")
                or s.get("edge_attacks") or s.get("hit_lanes") or s.get("enemies")
                or any(tuple(r) in GO_LEFT for r in s.get("sprites", ()))
                or not p.get("panel_closed") or not p.get("position_valid")
                or body["mode"] != 2 or body["vertical_offset"]):
            return
        slots = [i for i in range(28, 36) if combat.get(i, {}).get("hp")]
        if len(slots) != 2:
            return
        pair = []
        for i in slots:
            unit = motion.get(i, {})
            if (combat[i].get("role") != 56 or not solo_sword.positioned(unit)
                    or unit["mode"] not in (2, 8) or unit["vertical_offset"] or unit.get("attack_group") != 0):
                return
            pair.append((i, combat[i]["hp"], unit["world_x"], unit["world_y"], unit["mode"]))
        cx = (s.get("camera") or {}).get("x")
        x, y = body["world_x"], body["world_y"]
        if type(cx) is not int or not 0 <= x-cx < 448:
            return
        if prev and prev[0] == f-1 and prev[1] == pair:
            _, _, origin, start, approach = prev
        else:
            origin, start, approach = (x, y, cx), f, None
        if approach is None:
            if (not 1180 <= cx <= 1300 or x-cx > 36 or origin != (x, y, cx)
                    or min(v[2] for v in pair) < cx+464 or well.get("rim")
                    or (s.get("timer_hint") or 0) < 8):
                return
            if f-start >= 36:
                approach = f
        if approach is not None and (f-approach >= 245 or x >= 1900 or cx < origin[2]):
            return
        self.blocked_return = f, pair, origin, start, approach
        if approach is not None:
            return RIGHT, "桥头左侧走不通，回到井边确认救主对话"

    def _approach_well(self, f, s, p, body, combat, motion):
        # A long fight can advance the section before the well dialogue.
        # Returning left here runs into the closed end of the scroll.
        if (self.rescue or self.saved is not None or getattr(self, "well_contact", False)
                or not p.get("panel_closed") or not p.get("position_valid")
                or (s.get("timer_hint") or 0) < 8):
            return
        hand = p.get("weapon_id_hint")
        inv = solo_sword.bag(p) or {}
        if not ((hand == solo_sword.OLD and inv.get(solo_sword.NEW) == 1)
                or (hand == solo_sword.NEW and inv.get(solo_sword.OLD) == 1)):
            return
        x, y = body["world_x"], body["world_y"]
        cx = (s.get("camera") or {}).get("x")
        if type(cx) is not int or not 0 <= x - cx < 448 or not 1200 <= x < 1962:
            return
        # Fleeting sprites with defeated slots are not the stationary
        # escort left behind the camera. Recheck every approaching step.
        for hint in (*s.get("enemies", ()), *s.get("edge_attacks", ())):
            i = hint.get("slot")
            if type(i) is not int or not 1 <= i <= 8 or combat.get(27+i, {}).get("hp") != 0:
                return
        occupied = [i for i in range(28, 36) if combat.get(i, {}).get("hp")]
        if len(occupied) != 1:
            return
        i = occupied[0]
        unit = motion.get(i, {})
        if (combat[i].get("role") != 56 or not solo_sword.positioned(unit)
                or unit["world_x"] - cx > -24 or unit["mode"] != 2 or unit["vertical_offset"]
                or unit.get("attack_group") != 0):
            return
        start = getattr(self, "well_approach", None)
        if start is None:
            if self.returning or cx > 1300 or (s.get("well") or {}).get("rim"):
                return
            self.well_approach = start = f
        if f - start < 360 and not s.get("hit_lanes"):
            return (RIGHT | DOWN if y < 200 else RIGHT), "从矮墙下侧靠近井口，等待救主对话"

    def _bridge(self, f, s, p, body, enemies, *, guarded=False):
        well = s.get("well") or {}
        kid, rim = well.get("adou") or {}, well.get("rim") or {}
        short = s.get("section_signal") == 2
        left = any(tuple(row) in GO_LEFT or short and tuple(row) == (40, 135, 64, 30, 7, 0, 0x56811E)
                   for row in s.get("sprites", ()))
        # The short ground route can end at the right side of the rim in
        # section 2. The return arrow blinks and is not always present yet.
        past = (short and not enemies and not kid and rim.get("position_valid")
                and type(rim.get("world_x")) is int and body["world_x"] > rim["world_x"]+15)
        if short and not (past or self.returning):
            if not guarded and not left and not enemies and not kid:
                return self._recenter(f, s, body, rim)
            return
        if left or past or s.get("section_signal") == 4:
            self.returning = True
        if self.rescue and self.saved is None and well.get("adou_notice"):
            if p.get("score") == self.rescue[1] + 600000:
                self.saved = f
        if enemies:
            return
        if (self.saved is None and s.get("section_signal") == 4 and kid.get("position_valid")
                and rim.get("position_valid") and type(p.get("score")) is int):
            if self.rescue is None:
                self.rescue = f, p["score"]
            if f-self.rescue[0] < 125:
                key = walk(body, kid["world_x"], kid["world_y"], 7)
                return key or (A if f % 10 < 3 else 0), "靠近阿斗救人，核对拾取和分数"
        if self.returning and not any(d.get("observed_heal_pixels") for d in s.get("drops", ())):
            return LEFT, "井边转向，沿长坂坡返回桥头"
        # At the near wall, holding right, up, A or jumping can all leave
        # the camera fixed. Do not change an active well visit or a return.
        x, y = body["world_x"], body["world_y"]
        edge = rim.get("world_x")
        if (s.get("section_signal") == 3 and self.hero not in (5, 7, 14, 16)
                and not self.returning and not kid and rim.get("position_valid") is False
                and type(edge) is int and 88 <= edge-x <= 94 and 160 <= y < 200
                and body["mode"] == 2 and not s.get("edge_attacks")
                and not any(d.get("observed_heal_pixels") for d in s.get("drops", ()))):
            last, start, foot = getattr(self, "rim_stop", None) or (None, f, None)
            if last != f-1 or foot != x:
                start = f
            self.rim_stop = f, start, x
            if f-start >= 120:
                return RIGHT | DOWN, "井口前受阻，从下方绕过矮墙"
