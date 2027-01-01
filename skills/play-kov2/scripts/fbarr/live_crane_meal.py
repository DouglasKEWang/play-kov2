"""Take the meal before Zuo Ci's crane without chasing a disappearing sprite."""
if __package__:
    from . import reactions
    from .kov2_state import CRANE_APPROACH_SECTIONS
    from .live_throw import positioned, standing
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
else:
    import reactions
    from kov2_state import CRANE_APPROACH_SECTIONS
    from live_throw import positioned, standing
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP


class CraneMeal:
    settling = backtrack = None

    def __init__(self):
        self.last = self.owner = self.pressed = self.receipt = None
        self.previous = self.goal = self.expected = None
        self.attempts = self.quiet = 0

    def poll(self, f, s, combat, motion, keys, *, busy=False):
        if ((s.get("chapter"), s.get("phase_byte")) != (6, 2)
                or s.get("section_signal") not in CRANE_APPROACH_SECTIONS or len(keys) not in (1, 2)):
            return
        if self.last is None or f <= self.last or f-self.last > 60:
            self.__init__()
        self.last = f
        if self.receipt:
            return
        if self.pressed:
            when, seat, hp = self.pressed
            actor = combat.get(35+seat, {})
            now = actor.get("hp")
            p = (s.get("players") or {}).get(seat) or {}
            if (f-when > 22 or not now or p.get("lives_with_current") != self.expected[0]
                    or actor.get("role") != actor.get("form") or actor.get("role") != self.expected[1]):
                return
            # The crane's entrance can delay the health debit/credit until
            # the standing pickup animation ends. Never extend the A window.
            foot = motion.get(35+seat, {})
            near = (self.goal and positioned(foot) and not foot["vertical_offset"]
                    and abs(self.goal[0]-foot["world_x"]) <= 23 and abs(self.goal[1]-foot["world_y"]) <= 10)
            if f-when <= 12 and near and foot["mode"] == 3 and now == hp:
                self.settling = when
            if f-when > 12 and (self.settling != when or not near or now != self.expected[2]):
                return
            if now == self.expected[2]:
                self.receipt = f, seat, hp, now
                return
            if now != hp or self.attempts >= 3:
                return
        cam = s.get("camera") or {}
        meal = next((d for d in s.get("drops", ()) if d.get("source") == "crane_approach"
                     and d.get("kind") == "food" and d.get("observed_heal_pixels") == 34), None)
        if not meal or any(type(x) is not int for x in (
                cam.get("x"), cam.get("y"), meal.get("center_x"), meal.get("lane_y"))):
            return
        tx, ty = cam["x"] + meal["center_x"], cam["y"] + meal["lane_y"]
        if (busy or any(s.get(k) for k in ("transition", "position_suspended", "prompt",
                "pause_combat", "exit_hint", "second_boss", "hit_lanes"))
                or (s.get("boss") or {}).get("name") not in (None, "左慈")
                or any(k & (B | C | D) for k in keys)):
            return
        if len(keys) == 2 and not self.pressed and self.goal is None and s.get("section_signal") == 4:
            turn = self._return_for_food(f, s, combat, motion, keys, tx, ty)
            if turn is not None:
                return turn
        if any(type(e.get("slot")) is not int or combat.get(27+e["slot"], {}).get("hp") != 0
               for e in s.get("edge_attacks", ())):
            return
        players = s.get("players") or {}
        if any(i not in range(1, len(keys)+1) for i in players):
            return
        identified = reactions.identified_players(s)
        if any(combat.get(35+i, {}).get("hp") and i not in identified for i in range(1, 5)):
            return
        hurt = []
        for i, (_, role) in identified.items():
            a = combat.get(35+i, {})
            p = players[i]
            hp, width = a.get("hp"), p.get("hp_width")
            if not hp:
                continue
            if (type(hp) is not int or type(width) is not int or not 0 < hp <= width <= 128
                    or a.get("role") != role or a.get("form") != role or p.get("form_hint")):
                return
            if hp < width:
                hurt.append((hp, i))
        if not hurt:
            return
        hp, seat = min(hurt)
        me = motion.get(35+seat, {})
        if (keys[seat-1] & A or not players[seat].get("panel_closed")
                or not standing(players[seat], me) or self.owner not in (None, seat)):
            return
        x, y = me["world_x"], me["world_y"]
        dx, dy = tx-x, ty-y
        prev, self.previous = self.previous, (f, seat, x, y)
        if not prev or prev[:2] != (f-1, seat):
            self.quiet = 0
        self.quiet = self.quiet+1 if not any(keys) else 0
        crane = None
        for k in range(28, 36):
            foe, b = combat.get(k, {}), motion.get(k, {})
            if not foe.get("hp"):
                continue
            if not positioned(b):
                return
            gap = abs(b["world_x"]-x)
            if foe.get("role") == foe.get("form") == 44:
                if b["vertical_offset"] > -40 or gap < 108:
                    return
                crane = b
            elif (b["mode"] != 8 and gap < 110 and abs(b["world_y"]-y) <= 31):
                return
        if self.goal is None:
            if abs(dx) > 40 or abs(dy) > 20:
                return
            if not crane:
                if abs(dx) > 25 or not keys[seat-1] & (LEFT | RIGHT):
                    return
            else:
                idle = self.quiet >= 2 and abs(dy) <= 10
                rising = crane["mode"] == 8 and abs(dx) <= 26 and abs(dy) > 10
                aligned = (prev and prev[:2] == (f-1, seat) and abs(x-prev[2]) <= 1
                           and abs(dx) <= 22 and abs(dy) <= 8
                           and (keys[seat-1] != DOWN or abs(dy) >= 6))
                if not (idle or rising or aligned):
                    return
            self.goal, self.owner = (tx, ty, f), seat
        if (self.goal[:2] != (tx, ty) or f-self.goal[2] > 30 or abs(dx) > 48 or abs(dy) > 28):
            return
        key = 0
        if abs(dx) <= 23 and abs(dy) <= 8:
            if not self.pressed or f-self.pressed[0] >= 3:
                self.pressed = f, seat, hp
                p = players[seat]
                self.expected = p.get("lives_with_current"), combat[35+seat]["role"], min(hp+34, p["hp_width"])
                self.attempts += 1
                key = A
        else:
            if abs(dx) > 20 and (abs(dy) <= 10 or not crane):
                key |= RIGHT if dx > 0 else LEFT
            if abs(dy) > 6:
                key |= DOWN if dy > 0 else UP
        out = list(keys)
        out[seat-1] = key
        return f"{seat}P 低血先取飞鹤前的补给", tuple(out)

    def _return_for_food(self, f, s, combat, motion, keys, tx, ty):
        # A low-health spear can reach the meal while both new enemies
        # are still on their entrance animation. The moving sprites may
        # hide the HUD for a few frames. Require the HUD again before A.
        players = s.get("players") or {}
        spear = players.get(2) or {}
        me, body = motion.get(37, {}), combat.get(37, {})
        hp = body.get("hp") or 0
        if (not 0 < hp <= 16 or body.get("role") != 13 or body.get("form") != 13
                or not positioned(me) or me["mode"] != 2 or me["vertical_offset"]
                or not combat.get(36, {}).get("hp") or combat[36]["hp"] < hp
                or any(combat.get(k, {}).get("hp") for k in (38, 39))
                or spear.get("open_panel") or keys[1] & A):
            return
        dx, dy = tx-me["world_x"], ty-me["world_y"]
        if self.backtrack is None:
            if (spear.get("weapon_id_hint") != "0x0243" or spear.get("lives_with_current") != 1
                    or spear.get("gauge_full") != 0 or not standing(spear, me)
                    or players.get(1, {}).get("weapon_id_hint") != "0x0262"
                    or not -325 <= dx <= -220 or not -28 <= dy <= 0 or not keys[1] & RIGHT
                    or not positioned(motion.get(36, {}))
                    or abs(motion[36]["world_x"]-me["world_x"]) >= 48):
                return
            self.backtrack = tx, ty, f
        if (self.backtrack[:2] != (tx, ty) or f-self.backtrack[2] >= 126
                or not -335 <= dx <= 0 or abs(dy) > 30):
            return
        for k in range(28, 36):
            actor, pos = combat.get(k, {}), motion.get(k, {})
            if not actor.get("hp") or actor.get("role") == 56 and pos.get("mode") == 8:
                continue
            if (not positioned(pos) or actor.get("role") not in (44, 65)
                    or pos["mode"] != 1 or pos["world_y"] >= ty-20):
                return
        if abs(dx) <= 23 and abs(dy) <= 8:
            if (not spear.get("panel_closed") or spear.get("lives_with_current") != 1
                    or (spear.get("hp_width") or 0) < hp+34):
                return
            self.owner, self.goal = 2, (tx, ty, f)
            self.pressed, self.attempts = (f, 2, hp), 1
            self.expected = 1, 13, hp+34
            return "血赵云拾取飞鹤前的补给", (keys[0], A)
        key = LEFT if abs(dx) > 15 else 0
        if abs(dy) > 5:
            key |= UP if dy < 0 else DOWN
        return "木桶已清，血赵云折返取补给", (keys[0], 0 if f-self.backtrack[2] == 2 else key)
