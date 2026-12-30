"""China 204, after Sha Moke on the direct fire-cave path."""
if __package__:
    from .live_throw import positioned
    from .pgm import LEFT, RIGHT, UP
else:
    from live_throw import positioned
    from pgm import LEFT, RIGHT, UP


def _cleared(s, combat, motion, cx):
    # On the wooden-ox path this fight ends in a later section. At the
    # entrance the same section number and a short clock alone are ambiguous.
    boss = combat.get(28, {})
    if (s.get("chapter") != 6 or s.get("chapter_signal") != 6 or s.get("phase_byte") != 1
            or s.get("section_signal") not in (4, 5) or s.get("enemies") != []
            or any(s.get(k) for k in ("fire_cave", "transition", "prompt", "pause_combat",
                                      "position_suspended", "boss", "second_boss", "hit_lanes", "edge_attacks"))
            or (boss.get("role"), boss.get("form"), boss.get("hp")) != (43, 43, 0)
            or motion.get(28, {}).get("mode") != 11
            or any(combat.get(k, {}).get("hp") for k in (38, 39))):
        return False
    # Defeated Sha Moke can leave fire-bull slots alive well beyond the right edge.
    for k in range(29, 36):
        enemy = combat.get(k, {})
        body = motion.get(k, {})
        if enemy.get("hp") and (enemy.get("role") != 66 or enemy.get("form") != 66
                                or not positioned(body) or body["world_x"] - cx < 500):
            return False
    return True


class FireCaveExit:
    def __init__(self):
        self.last = self.marker = None
        self.leaving = False

    def poll(self, f, s, combat, motion):
        last, self.last = self.last, None
        if last != f - 1:
            self.marker = None
            self.leaving = False
        camera = s.get("camera") or {}
        cx, cy = camera.get("x"), camera.get("y")
        timer, party = s.get("timer_hint"), s.get("players") or {}
        if (type(cx) is not int or type(cy) is not int or type(timer) is not int or not 0 < timer <= 10
                or not party or set(party) - {1, 2} or not s.get("sprites")
                or not _cleared(s, combat, motion, cx)):
            return

        # The up marker blinks, sometimes twice at the same position. Its
        # world centre stays fixed while the camera follows the slower seat.
        for x, y, w, h, palette, flip, shape in s["sprites"]:
            if (w, h, palette, flip, shape) == (48, 49, 7, 2, 0x56819A):
                goal = x + cx + w // 2
                if (goal, y + cy) != (1716, 124) or not (0 <= x + 24 < 448 and 0 <= y < 224):
                    return
                self.marker = f, goal
        if self.marker is None or f - self.marker[0] > 100:
            return
        keys, crossed = [], []
        for i, role, portrait in ((1, 5, 5), (2, 13, 11)):
            actor = combat.get(35 + i, {})
            feet = motion.get(35 + i, {})
            if (not actor.get("hp") or actor.get("role") != role or actor.get("form") != role
                    or not positioned(feet) or feet["mode"] != 2 or feet["vertical_offset"]):
                return
            dx, y = self.marker[1] - feet["world_x"], feet["world_y"]
            through = abs(dx) <= 21 and 136 <= y < 144
            if i in party:
                p = party[i]
                if (p.get("character_id") != portrait or p.get("form_hint") or p.get("pose_hint")
                        or not p.get("panel_closed") or p.get("open_panel") or not p.get("position_valid")):
                    return
            elif not through:
                return  # A missing portrait by itself does not prove a crossing.
            if through:
                crossed.append(i)
                keys.append(0 if i not in party or y == 136 else UP)
            else:
                keys.append(UP | (LEFT if dx < -5 else RIGHT if dx > 5 else 0))

        self.last = f
        # Let the usual loot allocation finish first. Do not reverse for a
        # flickering unidentified object after the team has left the drop site.
        drops = s.get("drops")
        if timer > 4 and not crossed and (drops is None or any(
                not self.leaving or d.get("kind") != "unknown" for d in drops)):
            self.leaving = False
            return
        self.leaving = True
        label = "火焰洞沿上箭头进古墓"
        if crossed:
            label += "，" + "、".join(f"{i}P" for i in crossed) + "已越过入口"
        return label, *keys
