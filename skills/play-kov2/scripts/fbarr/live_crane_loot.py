"""Choose a meal and a seal refill on the two-seat tomb route."""
if __package__:
    from .live_items import go
    from .live_throw import bag, positioned
    from .live_tomb_pair import _pair, _SEALS
    from .pgm import A
else:
    from live_items import go
    from live_throw import bag, positioned
    from live_tomb_pair import _pair, _SEALS
    from pgm import A


_SEAL = {1: "0x0230", 2: "0x023A"}
_BOTH = frozenset(_SEAL.values())


def _supplies(s, combat, motion):
    if (s.get("phase_byte") != 2 or s.get("section_signal") not in (6, 7)
            or s.get("enemies") != [] or (s.get("boss") or {}).get("name") not in (None, "左慈")
            or s.get("second_boss") or s.get("pause_combat") or s.get("edge_attacks")
            or s.get("hit_lanes") or not _pair(s, combat, motion)):
        return
    timer = s.get("timer_hint")
    if type(timer) is not int or timer < 4:
        return
    packs = {}
    for i, weapons in ((1, ("0x024D", "0x0262")), (2, ("0x0243",))):
        p = s["players"][i]
        if (p.get("weapon_id_hint") not in weapons or p.get("open_panel")
                or not p.get("position_valid") or any(type(p.get(k)) is not int for k in ("center_x", "lane_y"))):
            return
        packs[i] = bag(p)
        if packs[i] is None:
            return
    owned = {i: _SEALS.intersection(pack) for i, pack in packs.items()}
    if owned == {1: {_SEAL[1]}, 2: {_SEAL[2]}}:
        return packs
    if (s["section_signal"] == 6 and owned[1] and owned[1] <= _BOTH and not owned[2]
            and all(p.get("panel_closed") for p in s["players"].values())):
        return packs


class CraneLoot:
    """Let normal three-seal allocation handle the Wei route independently."""
    def __init__(self):
        self.last = self.start = self.wait = self.still = self.order = None
        self.done = False

    def _retreat(self, f, s, combat, motion, together=False):
        cranes, extra, bridge = [], [], []
        for n in range(28, 36):
            actor = combat.get(n, {})
            if not actor.get("hp"):
                continue
            body = motion.get(n, {})
            if not positioned(body):
                return False
            role = actor.get("role")
            if (role == actor.get("form") == 44 and actor["hp"] == 1 and body["mode"] == 1
                    and body["vertical_offset"] < -12):
                cranes.append(n)
            elif (together and role == actor.get("form") and role in (48, 56)
                  and body["mode"] == 8):
                # Two units left on the bridge may still occupy slots. Do
                # not act on a hit animation until the entire pose is fixed.
                bridge.append((n, role, actor["hp"], body["world_x"], body["world_y"],
                               body["vertical_offset"]))
            elif (role == actor.get("form") and body["mode"] == 2
                  and (role == 65 or together and role == 56
                       and type((s.get("camera") or {}).get("x")) is int
                       and body["world_x"] < s["camera"]["x"])
                  and not body["vertical_offset"] and s["timer_hint"] <= 11 and not s.get("boss")):
                extra.append((n, body["world_x"], body["world_y"], actor["hp"]))
            else:
                return False
        if len(cranes) != 1 or len(extra) > 1:
            return False
        if bridge:
            if extra or len(bridge) > 2 or len({b[1] for b in bridge}) != len(bridge):
                return False
            previous = getattr(self, "bridge", None)
            if not previous or previous[0] != bridge or previous[2] != f-1:
                self.bridge = bridge, f, f
                return False
            self.bridge = bridge, previous[1], f
            if f-previous[1] < 12:
                return False
        if extra:
            # A swordsman or an off-screen bridge soldier may keep a frozen
            # slot. Cancel on movement or any enemy drawn back into play.
            if not self.still or self.still[0] != extra[0] or self.still[2] != f - 1:
                self.still = extra[0], f, f
                return False
            self.still = extra[0], self.still[1], f
            if f - self.still[1] < 12:
                return False
        return True

    def poll(self, f, s, combat, motion):
        if self.last != f - 1:
            self.start = self.wait = self.still = self.order = None
            self.done = False
        if self.done:
            self.last = f
            return
        packs = _supplies(s, combat, motion)
        if not packs:
            return
        self.last = f
        together = not _SEALS.intersection(packs[2])
        if not self._retreat(f, s, combat, motion, together):
            return
        if together:
            return self._combined(f, s, combat, motion, packs)
        if s["timer_hint"] > 11 or s.get("boss"):
            if self.wait is None:
                self.wait = f
            if f - self.wait < 74:
                return "等左慈退场", 0, 0
            return
        hp = {i: combat[35+i]["hp"] for i in (1, 2)}
        if self.start is None:
            self.start = f
            self.hungry = min(hp, key=hp.get)
            self.owner = 2 if packs[2][_SEAL[2]] <= packs[1][_SEAL[1]] else 1
            self.before = hp
            self.quota = packs[self.owner][_SEAL[self.owner]]
            self.lotus = packs[1].get("0x022D", 0)
        if f - self.start > 355 or packs[self.owner][_SEAL[self.owner]] > self.quota:
            self.done = True
            return

        drops = [d for d in s.get("drops") or () if all(
            type(d.get(k)) is int for k in ("center_x", "lane_y"))]
        meal = next((d for d in drops if d.get("observed_heal_pixels") == 38), None)
        order = next((d for d in drops if d.get("kind") == "seal_refill"), None)
        flower = next((d for d in drops if d.get("item_id") == "0x022D"), None)
        cam = s.get("camera") or {}
        cx, cy = cam.get("x"), cam.get("y")
        view = type(cx) is int and type(cy) is int
        if order and view:
            self.order = f, order["center_x"] + cx, order["lane_y"] + cy
        if hp[self.hungry] > self.before[self.hungry]:
            meal = None
        keys, reasons = {1: 0, 2: 0}, []
        for i, p in s["players"].items():
            if motion[35+i]["mode"] != 2 or motion[35+i]["vertical_offset"]:
                continue
            if i == self.hungry and meal:
                target = meal
                reasons.append("残血先吃补给")
            elif i == self.owner and order:
                target = order
                reasons.append("取军令状")
            elif i == self.owner and self.order and view and f - self.order[0] <= 125:
                # Walk back toward a known drop outside the camera. Only press A
                # once the actual item is visible again.
                _, x, y = self.order
                keys[i] = go(p, x - cx, y - cy, 8, 5)
                reasons.append("回到军令状附近")
                continue
            elif i == 1 and flower and self.lotus and packs[1].get("0x022D", 0) <= self.lotus:
                target = flower
                reasons.append("收铁莲花")
            else:
                continue
            keys[i] = go(p, target["center_x"], target["lane_y"], 8, 5) or (A if f % 4 == 0 else 0)
        return " / ".join(reasons) or "等补给落地", keys[1], keys[2]

    def _combined(self, f, s, combat, motion, packs):
        """Wait for actual gains when the fan is the sole owner of the seals."""
        cam = s.get("camera") or {}
        cx, cy = cam.get("x"), cam.get("y")
        if type(cx) is not int or type(cy) is not int:
            return
        if s["timer_hint"] > 11 or s.get("boss"):
            if self.wait is None:
                self.wait = f
            if f - self.wait < 74 and max(motion[i]["world_x"]-cx for i in (36, 37)) >= 390:
                return "左慈仍在退场，等补给出现再过门", 0, 0
            return
        if self.start is None:
            self.start = f
            self.hungry = 2 if combat[37]["hp"] < combat[36]["hp"] else 1
            self.health = combat[35 + self.hungry]["hp"]
            self.uses = {code: packs[1][code] for code in _BOTH.intersection(packs[1])}
            self.spots, self.pressed = {}, {}
        ate = combat[35 + self.hungry]["hp"] > self.health
        took = all(packs[1].get(code, 0) > n for code, n in self.uses.items())
        if (ate and took) or f - self.start > 315:
            self.done = True
            return
        drops = [d for d in s.get("drops") or () if all(
            type(d.get(k)) is int for k in ("center_x", "lane_y"))]
        food = next((d for d in drops if d.get("observed_heal_pixels") == 38), None)
        writ = next((d for d in drops if d.get("kind") == "seal_refill"), None)
        keys = [0, 0]
        for i in (1, 2):
            meal = i == self.hungry and not ate
            if not meal and (i != 1 or took):
                continue
            obj = food if meal else writ
            if obj:
                self.spots[meal] = f, obj["center_x"] + cx, obj["lane_y"] + cy
            if meal not in self.spots:
                continue
            seen, x, y = self.spots[meal]
            body = motion[35 + i]
            if f - seen > 117 or body["mode"] != 2 or body["vertical_offset"]:
                continue
            feet = dict(center_x=body["world_x"], lane_y=body["world_y"])
            key = go(feet, x, y, 8, 5)
            if not key and obj and f - self.pressed.get(i, f-8) >= 8:
                key, self.pressed[i] = A, f
            keys[i-1] = key
        return ("低血量先吃补给，普通孔明持双令取军令状" if len(self.uses) == 2 else
                "低血量先吃补给，持令的普通孔明再取军令状"), *keys
