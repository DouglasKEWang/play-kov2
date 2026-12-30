"""Stop a genuinely motionless attack without polling the emulator a second time."""


class StalledAttack:
    reason = "出招中战况和倒计时连续 15 秒未变，停止本局"

    def __init__(self):
        self.first = self.last = self.scene = None

    @staticmethod
    def _scene(s, combat, motion):
        seats = s.get("players") or {}
        timer = s.get("timer_hint")
        if (type(timer) is not int or not 1 <= timer <= 99 or not seats
                or s.get("chapter_signal") not in range(1, 9)
                or any(s.get(k) for k in ("prompt", "pause_combat", "transition", "exit_hint",
                                          "position_suspended", "horse_race"))
                or any(p.get("open_panel") or p.get("panel_closed") is False for p in seats.values())):
            return
        if not any(combat.get(35 + i, {}).get("hp") and motion.get(35 + i, {}).get("mode") in (3, 6)
                   for i in seats if i in (1, 2, 3, 4)):
            return
        # Spent enemies can retain combat slots during victory poses. If the
        # graphics queue is available, require a drawn opponent with live HP.
        if "enemies" in s:
            enemies = {27 + e["slot"] for e in s["enemies"] if e.get("slot") in range(1, 9)}
        else:
            enemies = range(28, 36)
        if not any(combat.get(k, {}).get("hp") for k in enemies):
            return
        hud = tuple((i, p.get("lives_with_current"), p.get("score"), p.get("gauge_full"),
                     p.get("weapon_id_hint")) for i, p in seats.items())
        # Build immutable keys. A consumer may reuse a dictionary when reading
        # the next observation. The host's frame counter alone can keep moving.
        bodies = tuple((k, p.get("role"), p.get("form"), p.get("hp")) for k, p in combat.items())
        feet = tuple((k, p.get("mode"), p.get("world_x"), p.get("world_y"), p.get("vertical_offset"),
                      p.get("attack_group")) for k, p in motion.items())
        return (s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal"),
                timer, hud, bodies, feet, tuple(s.get("sprites") or ()))

    def observe(self, frame, s, combat, motion):
        scene = self._scene(s, combat, motion)
        if scene is None:
            self.first = self.last = self.scene = None
            return False
        if self.last != frame - 1 or self.scene != scene:
            self.first = frame
        self.last, self.scene = frame, scene
        return frame - self.first >= 900

    def evidence(self, s):
        return dict(first=self.first, last=self.last, timer=s["timer_hint"])
