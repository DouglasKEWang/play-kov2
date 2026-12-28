"""Single-player Xiahou Dun opening and powder-field decisions for China 204."""
if __package__:
    from . import live_items as items
    from .kov2_state import FIRE_POINTS, FIRE_SHAPES, item_ready
    from .live_water import charge_keys, move
    from .solo_blade import Chase
    from .pgm import A, C, D, LEFT, RIGHT, UP
    from .reactions import face_left, ready, identified_players
else:
    import live_items as items
    from kov2_state import FIRE_POINTS, FIRE_SHAPES, item_ready
    from live_water import charge_keys, move
    from solo_blade import Chase
    from pgm import A, C, D, LEFT, RIGHT, UP
    from reactions import face_left, ready, identified_players


SITE_ANCHORS = {name: pos for pos, name in FIRE_POINTS.items()}


def _sites(s):
    """Use other site anchors to confirm a clipped queue in the solo powder field."""
    seen = {d["point"]: d for d in s.get("fire_sites", ()) if d.get("point") in FIRE_POINTS.values()}
    if len(seen) != 3 or "lower" in seen:
        return seen
    camera = s.get("camera") or {}
    cx, cy = camera.get("x"), camera.get("y")
    if type(cx) is not int or type(cy) is not int:
        return seen
    # On the solo route the bottom descriptor may not be in the small
    # foreground queue even when the marker is fully visible. Require
    # one unique sprite at its world anchor, never infer a fire from a throw.
    wx, wy = SITE_ANCHORS["lower"]
    x, y = wx - cx, wy - cy
    if not (0 <= x < 448 and 0 <= y < 224):
        return seen
    matches = []
    for row in s.get("sprites", ()):
        if len(row) != 7:
            continue
        sx, sy, w, h, pal, _, shape = row
        if (sx, sy, w, h, pal, shape) == (x - 16, y - 17, 32, 22, 21, 0x73DFFA):
            matches.append(False)
        elif (sx, sy, w, h, pal) == (x - 107, y - 69, 208, 80, 19) and shape in FIRE_SHAPES:
            matches.append(True)
    if len(matches) == 1:
        seen["lower"] = dict(position_valid=True, burning=matches[0])
    return seen


class Fire:
    """Return only short special actions. Let the caller handle voting and ordinary combat."""

    def __init__(self):
        self.powder = items.Powder()
        self.last = self.opening = self.charge = None
        self.charge_done = self.done = self.retried = self.picked_water = False
        self.spare_thrown = False
        self.released = -100
        self.aim_from = self.bottle_at = self.occluded = None
        self.ground_step = None

    def waiting(self, f, s):
        """Give the fire time to resolve even when a defense skips a poll."""
        at = self.powder.all_lit
        return (at is not None and 0 <= f-at < 780 and not self.done
                and s.get("chapter") == 1 and s.get("section_signal") in (2, 3)
                and (s.get("boss") or {}).get("name") == "夏侯惇"
                and not s.get("prompt") and not s.get("transition"))

    def decide(self, f, s, combat, motion, guarded=False, *, anticipate=True, expert=False):
        if self.last is not None and f != self.last + 1:
            self.__init__()
        self.last = f
        body = combat.get(28, {})
        p = s.get("players", {}).get(1)
        player = combat.get(36, {})
        if (s.get("chapter") != 1 or s.get("section_signal") not in (1, 2, 3)
                or (s.get("boss") or {}).get("name") != "夏侯惇" or s.get("second_boss")
                or body.get("role") != 29 or len(s.get("players", {})) != 1):
            self.charge = None
            return None
        if s.get("prompt") == "surrender":
            self.done = True
        if (not p or guarded or s.get("transition") or s.get("prompt")
                or not player.get("hp") or not body.get("hp") or not isinstance(motion, dict)):
            self.charge = None
            return None
        powder = self.powder
        if p.get("open_panel") and (powder.owner == 1 or powder.menu == 1):
            self.charge = None
            return powder.panel(f, s)[0], "核对火焰弹并关闭道具栏"
        powder.menu = None
        actor, rider = motion.get(36, {}), motion.get(28, {})
        if (not ready(p) or s.get("position_suspended") or s.get("pause_combat")
                or "item_candidates" not in p or type(player.get("role")) is not int
                or player.get("role") != identified_players(s).get(1, (None, None))[1]
                or player.get("role") != player.get("form") or self.done
                or any(type(m.get(k)) is not int for m in (actor, rider)
                       for k in ("mode", "world_x", "world_y", "vertical_offset"))):
            self.charge = None
            return None
        # The rider can already land in section 1. In the R solo field,
        # the fourth flame and the surrender prompt can occur in section 2.
        if s["section_signal"] in (1, 2) and not s.get("fire_sites"):
            if p.get("character_id") in (0, 9):
                if not hasattr(self, "blade"):
                    self.blade = Chase()
                blade = self.blade.decide(f, s, p, actor, rider, player["hp"], body["hp"], self.charge)
                if blade is not None:
                    return blade
            pickup = self._pickup(f, s, p, actor)
            if pickup is not None:
                return pickup
            if not self.charge_done:
                water = self._water(f, s, p, actor, rider, expert=expert)
                if water is not None:
                    return water
        if s["section_signal"] in (2, 3):
            return self._powder(f, s, p, actor, rider, body, anticipate=anticipate)
        return None

    def _pickup(self, f, s, p, actor):
        # A bottle on the floor is temporarily visible over several actions.
        # Verify the stack separately. Never count a scrolling sprite as loot.
        if items.quantity(p, items.WATER):
            self.picked_water = True
        if self.picked_water or not items.capacity(p, items.WATER):
            self.charge_done = True
            self.charge = None
            return None
        bottle = next((d for d in s.get("drops", ()) if d.get("item_id") == items.WATER
                       and d.get("center_x") is not None and d.get("lane_y") is not None), None)
        if not bottle:
            return None
        self.charge_done = True
        self.charge = None
        if self.bottle_at is None:
            self.bottle_at = f
        if f - self.bottle_at > 260:
            return None
        # Avoid buffering a directional skill while the dash is winding down.
        if actor["mode"] != 2 or actor["vertical_offset"]:
            return 0, "等待落地拾取神龙古水"
        walk = items.go(p, bottle["center_x"], bottle["lane_y"], 10, 8)
        return walk or (A if (f - self.bottle_at) % 6 == 0 else 0), "靠近并拾取神龙古水"

    def _water(self, f, s, p, actor, rider, *, expert=False):
        mode = rider["mode"]
        if self.opening is None:
            if mode != 1:
                return None
            self.opening = f
        bx, by = rider["world_x"], rider["world_y"]
        dx, dy = bx - actor["world_x"], by - actor["world_y"]
        if actor["mode"] == 8:
            self.charge = None
            return None
        # The entrance throw is a short, grounded opportunity. A different
        # attack or a defense cue cancels the approach.
        char = p.get("character_id")
        # Expert Jin Ma Chao can begin during the grounded throw. Waiting
        # for the rider to stand leaves only two frames before the spin.
        early = (char in (5, 9, 11) or (char == 13 and expert)) and rider.get("attack_group") == 6
        visible = any(e.get("is_boss") and e.get("slot") == 1 for e in s.get("enemies", ()))
        if self.charge:
            start, side = self.charge
            age = f - start
            if age >= 10:
                if age < 42:
                    return 0, "等待神龙古水掉落"
                self.charge_done = True
                self.charge = None
                return None
            if (abs(dy) > 12 or dx * (1 if side == RIGHT else -1) <= 0
                    or (mode == 3 and not early) or not visible):
                self.charge = None
                return None
            return charge_keys(side)[age // 2], "冲撞夏侯惇取神龙古水"
        # 逆关羽: approach the throwing animation from a longer runway.
        # With only 133 units, the next charge met the rider's spin.
        runup = 184 if char in (9, 11) else 132
        # Expert Guan Yu can cross the rider on the third impact with the
        # short approach. Leave space but still wait for the throw to end.
        if char == 0 and expert:
            runup = 161
        # After the entrance, yield to normal combat. Retry just once on
        # a visible low target while the player is free to run.
        if f - self.opening >= 485:
            if f - self.opening >= 1400 or self.retried or s.get("fire_sites"):
                self.charge_done = True
                return None
            if (mode == 8 and actor["mode"] == 2 and not actor["vertical_offset"]
                    and abs(rider["vertical_offset"]) <= 42 and abs(dy) <= 12
                    and 40 <= abs(dx) <= 156 and visible):
                self.retried = True
                self.charge = f, RIGHT if dx > 0 else LEFT
                return self.charge[1], "追撞夏侯惇取神龙古水"
            return None
        if mode == 1:
            clearance = 30 if char == 9 else 43
            return move(actor, bx - runup, by - clearance), "避开夏侯惇入场落点"
        if mode != 2 and not (mode == 3 and rider.get("attack_group") == 6):
            return None
        if (actor["mode"] == 2 and 80 <= abs(dx) <= 193 and abs(dy) <= (7 if char == 5 else 5)
                and (mode == 2 or early) and visible and not rider["vertical_offset"]
                and not actor["vertical_offset"]):
            side = RIGHT if dx > 0 else LEFT
            self.charge = f, side
            return side, "冲撞夏侯惇取神龙古水"
        return move(actor, bx - runup, by), "对准夏侯惇的落地脚线"

    def _spare(self, f, s, p, actor, rider, under):
        # With insufficient stock, never spend one just to light an empty site.
        # Reserve one attempt for an aligned, low, staggered rider instead.
        powder = self.powder
        dx = rider["world_x"] - actor["world_x"]
        visible = any(e.get("is_boss") and e.get("slot") == 1 for e in s.get("enemies", ()))
        if (not visible or not under or self.spare_thrown or actor["mode"] != 2 or actor["vertical_offset"]
                or rider["mode"] != 8 or abs(rider["vertical_offset"]) > 16
                or not 84 <= abs(dx) <= 140 or abs(rider["world_y"] - actor["world_y"]) > 9
                or face_left(s, p) != (dx < 0)):
            return None
        if item_ready(s, 1, items.FIRE):
            if f - powder.closing >= 12:
                self.spare_thrown = True
                return D, "火焰弹不足四处，对准受击中的夏侯惇投一枚"
            return None
        if f - powder.attempt >= 90 and p.get("panel_closed"):
            powder.approach = True
            powder.owner, powder.attempt = 1, f
            return C, "为夏侯惇保留火焰弹，核对道具栏"
        return None

    def _powder(self, f, s, p, actor, rider, body, *, anticipate=True):
        powder = self.powder
        previous = self.ground_step
        self.ground_step = ((f, rider["world_x"]) if rider["mode"] == 2
                            and not rider["vertical_offset"] else None)
        seen = _sites(s)
        prior = len(powder.lit)
        powder.lit.update(k for k, d in seen.items() if d.get("burning"))
        if len(powder.lit) > prior:
            self.aim_from = self.occluded = None
        under = items.below_half(s["boss"], body)
        if len(powder.lit) == 4:
            if powder.all_lit is None:
                powder.all_lit = f
            if f - powder.all_lit < 780:
                return 0, "四处已燃，收手等火计"
            return None
        if f - self.released < 65:
            return 0, "观察火焰弹落点"
        stock = items.quantity(p, items.FIRE)
        if not stock:
            return None
        if stock + len(powder.lit) < 4:
            return self._spare(f, s, p, actor, rider, under)
        # The fight to lower his health can last longer than an approach.
        # It must not consume the window for aiming at the last marker.
        if len(powder.lit) == 3 and not under:
            self.aim_from = self.occluded = None
            return None
        if self.aim_from is None:
            if not seen and not under:
                return None
            self.aim_from = f
        if f - self.aim_from > 1600:
            return None
        cx = (s.get("camera") or {}).get("x")
        if type(cx) is not int:
            return None
        if cx > 0:
            return LEFT | (UP if actor["world_y"] >= 170 else 0), "引夏侯惇回到左侧火药区"
        # A low camera can clip the lower marker entirely. Require the
        # chosen marker, never four simultaneously visible sprites.
        order = ("upper", "left", "lower", "right")
        point = next((k for k in order if k not in powder.lit
                      and seen.get(k, {}).get("position_valid") and seen[k].get("burning") is False), None)
        if point is None:
            if self.occluded is None:
                self.occluded = f
            cy = (s.get("camera") or {}).get("y")
            x, y = SITE_ANCHORS["lower"]
            if ("lower" not in powder.lit and seen and type(cy) is int and y - cy >= 224
                    and f - self.occluded < 90):
                step = move(actor, x - 115, y)
                if step:
                    return step, "向下移镜头确认下方火药"
            return None
        self.occluded = None
        powder.approach = True
        if not item_ready(s, 1, items.FIRE):
            if (f - powder.attempt >= 60 and f - powder.closing >= 12
                    and actor["mode"] == 2 and not actor["vertical_offset"] and p.get("panel_closed")):
                powder.owner, powder.attempt = 1, f
                return C, "打开道具栏核对火焰弹"
            return 0, "等待选中火焰弹"
        x, y = SITE_ANCHORS[point]
        left = point == "left"
        tx = x + (115 if left else -115)
        key = move(actor, tx, y)
        if not key and face_left(s, p) != left:
            key = LEFT if left else RIGHT
        if key:
            return key, "对准未燃的火药"
        if actor["mode"] != 2 or actor["vertical_offset"] or f - powder.closing < 12:
            return 0, "核对未燃的火药"
        if len(powder.lit) == 3:
            x = rider["world_x"]
            if (not self.ground_step or not 10 <= x <= 324 or abs(rider["world_y"] - 200) > 30):
                return 0, "等夏侯惇回到火药区再点第四处"
            # The last flame can appear 35 to 47 frames after release.
            # At x264 and +3/frame the rider escaped before it caught;
            # waiting until x236 and +2/frame yielded a confirmed seal.
            moving = previous and previous[0] == f - 1
            outward = moving and x - previous[1] >= 2
            if ((x > SITE_ANCHORS["right"][0] and (not moving or outward))
                    or (anticipate and x >= 240 and outward)):
                return 0, "等夏侯惇停止向火药区外快走再投最后一枚"
        self.released = f
        return D, f"投火焰弹点第{len(powder.lit) + 1}处"
