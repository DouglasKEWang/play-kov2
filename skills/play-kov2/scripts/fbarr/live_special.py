"""Interruptible, metered Blood Zhao Yun attacks against China 204 Zhang He."""
from dataclasses import dataclass

if __package__:
    from .pgm import B, DOWN, LEFT, RIGHT, UP
    from .reactions import face_left, ready
else:
    from pgm import B, DOWN, LEFT, RIGHT, UP
    from reactions import face_left, ready

SPEARS = ("0x0242", "0x0243")
MOVE = "猛龙出闸"
PHOENIX = "子龙朱雀"
# At the beginning and end of the entrance flourish Zhang He holds the
# same pose. Track the first transition when the entrance was visible.
REST = 0x2F5ED7


@dataclass
class Cast:
    start: int
    side: int
    weapon: str
    bars: int
    hp: int
    life: int
    rush: bool
    move: str
    windup: int
    issued: bool = False
    paid: bool = False


def _position(body):
    return all(type(body.get(k)) is int for k in ("mode", "world_x", "world_y", "vertical_offset"))


def _open_lane(s, combat, motion, origin, dx):
    """A squad behind the target is fine. A closer intervening soldier is not."""
    for enemy in s.get("enemies", ()):
        slot = 27 + enemy["slot"]
        if slot == 28 or not combat.get(slot, {}).get("hp"):
            continue
        m = motion.get(slot, {})
        if not _position(m):
            return False
        d = m["world_x"] - origin["world_x"]
        if (abs(m["world_y"] - origin["world_y"]) <= 16 and abs(m["vertical_offset"]) < 44
                and (abs(d) <= 10 or (d * dx > 0 and abs(d) <= abs(dx)+8))):
            return False
    return True


class BossSpecial:
    """Call begin before any early return and finish with the final, vetoed pads."""

    def __init__(self, *, last_spear=False):
        self.last_spear = last_spear
        self.alone_on_entry = False
        self.frame = self.previous = self.x = None
        self.arriving = self.entering = False
        self.first_round_over = False
        self.low_pair = False
        self.last_hp = None
        self.waiting = None
        self.active = {}
        self.events = []
        self.expected = {}
        self.retry = {}
        self.spent = 0
        self.blocked = False

    def _log(self, i, kind, **data):
        self.events.append(dict(seat=i, slot=1, move=self.active[i].move, event=kind, **data))

    def _cancel(self, i, reason):
        attempt = self.active[i]
        # If the input reached a pad, a missing gauge is not proof it was free.
        if attempt.issued:
            self.blocked = True
        self.retry[i] = self.frame + 30
        self._log(i, "停止", reason=reason)
        del self.active[i]

    def begin(self, f, s, combat, motion):
        self.events.clear()
        self.expected.clear()
        boss = combat.get(28, {})
        if self.frame != f-1 or s.get("chapter") != 3:
            self.first_round_over = False
            self.last_hp = None
        if (s.get("chapter") != 3 or s.get("phase_byte") != 1 or s.get("transition")
                or boss.get("role") != 32 or (boss.get("hp") or 0) <= 1):
            self.low_pair = False
            self.alone_on_entry = False
        elif not self.last_hp:
            # Decide once on entry, not after taking a hit or losing a seat.
            players = s.get("players", {})
            self.alone_on_entry = (
                self.last_spear and not self.first_round_over and boss["hp"] >= 560
                and boss.get("form") == 32 and s.get("section_signal") == 4
                and set(players) == {2} and players[2].get("character_id") == 11
                and players[2].get("lives_with_current") == 1
                and players[2].get("gauge_full") in (1, 2, 3)
                and not any(combat.get(j, {}).get("hp") for j in (36, 38, 39)))
            self.low_pair = (not self.first_round_over and boss["hp"] >= 560 and boss.get("form") == 32
                             and set(players) == {1, 2}
                             and all(players[i].get("character_id") == hero
                                     and players[i].get("lives_with_current") == 1
                                     and combat.get(35+i, {}).get("role") == role
                                     and combat[35+i].get("form") == role
                                     and 0 < (combat[35+i].get("hp") or 0) <= 40
                                     for i, hero, role in ((1, 5, 5), (2, 11, 13))))
        if s.get("chapter") == 3 and boss.get("role") == 32 and type(boss.get("hp")) is int:
            # After the water hand-off, leave the rematch to the weapon and
            # recruitment objectives. A fresh slot can start with zero HP.
            if self.last_hp and (not boss["hp"] or boss["hp"] > self.last_hp):
                self.first_round_over = True
            self.last_hp = boss["hp"]
        if (self.frame != f-1 or s.get("chapter") != 3 or boss.get("role") != 32
                or not boss.get("hp") or s.get("transition")):
            self.x = self.waiting = None
            self.arriving = self.entering = False
            self.active.clear()
            self.retry.clear()
            self.spent = 0
            self.blocked = False
        self.frame = f
        body = motion.get(28, {})
        visible = next((e for e in s.get("enemies", ()) if e["slot"] == 1), None)
        self.previous, self.x = self.x, (body.get("world_x") if visible and boss.get("role") == 32 else None)
        if body.get("mode") == 1:
            self.arriving = True
            if (visible and boss.get("role") == 32 and (boss.get("hp") or 0) >= 560
                    and body.get("vertical_offset", 0) < 0 and not self.first_round_over):
                self.entering = True
        elif body.get("mode") != 6 or visible and visible.get("shape") != REST:
            self.arriving = False
        if body.get("mode") not in (1, 6):
            self.entering = False
        if body.get("mode") != 6:
            self.waiting = None
        # During the super the portrait can blink out and pause_combat can
        # be true. Continue observing the cost and the actual target, not HIT.
        for i, a in list(self.active.items()):
            if not a.issued:
                continue
            p = s.get("players", {}).get(i, {})
            actor = combat.get(35+i, {})
            age = f - a.start
            if (actor.get("role") != 13 or actor.get("form") != 13
                    or actor.get("hp") != a.life or boss["hp"] > a.hp):
                self._cancel(i, "受击或目标改变")
                continue
            if not a.paid and p.get("character_id") == 11 and p.get("gauge_full") == a.bars-1:
                self.spent += 1
                a.paid = True
                self._log(i, "耗气", bars=a.bars-1)
            if (a.paid and boss["hp"] < a.hp and motion.get(28, {}).get("mode") == 8
                    and motion.get(35+i, {}).get("mode") == 6):
                self._log(i, "首领扣血", before=a.hp, after=boss["hp"])
                self.retry[i] = f + 320
                del self.active[i]
            elif age >= (90 if a.move == PHOENIX else 48):
                self._cancel(i, "未确认同槽扣血，停用本轮耗气招")

    def target(self, i, targets):
        if i in self.active:
            return next((e for e in targets if e["slot"] == 1), None)
        return None

    def _choice(self, s, combat, motion, i, e, a):
        if (type(i) is not int or not 1 <= i <= 4 or not e or e.get("slot") != 1
                or e not in s.get("enemies", ()) or s.get("chapter") != 3 or self.first_round_over
                or s.get("phase_byte") != 1 or s.get("section_signal") not in (3, 4)
                or any(s.get(k) for k in ("pause_combat", "position_suspended", "transition",
                                           "prompt", "second_boss"))
                or (s.get("boss") and (s["boss"].get("name") != "张郃" or s["boss"].get("slot") != 1))):
            return False
        p = s.get("players", {}).get(i)
        me, t = combat.get(i+35, {}), combat.get(28, {})
        # Save three bars by default. Spend down to one when the last
        # surviving player has no spare life, and that last one in peril.
        desperate = (p and p.get("lives_with_current") == 1 and 0 < (me.get("hp") or 0) <= 24
                     and not any(combat.get(j, {}).get("hp") for j in range(36, 40) if j != i+35))
        reserve = (0 if me["hp"] <= 16 else 1) if desperate else 3
        # With no partner left on arrival, waiting for low HP can lose
        # the only safe window before Meng Huo joins. Keep the hit checks.
        if (self.alone_on_entry and i == 2 and set(s.get("players", {})) == {2}
                and p.get("lives_with_current") == 1 and not combat.get(36, {}).get("hp")
                and not any(a.get("role") == 41 and a.get("hp")
                            for k, a in combat.items() if 28 <= k <= 35)):
            reserve = 0
        hero, foe = motion.get(i+35, {}), motion.get(28, {})
        if (not ready(p) or p.get("character_id") != 11 or p.get("weapon_id_hint") not in SPEARS
                or type(p.get("gauge_full")) is not int or p["gauge_full"] not in range(reserve + 1, 6)
                or not me.get("hp")
                or self.spent >= 5 - reserve
                or me.get("role") != 13 or me.get("form") != 13 or t.get("role") != 32
                or t.get("form") != 32 or type(t.get("hp")) is not int
                or not _position(hero) or not _position(foe) or hero["mode"] != 2
                or hero["vertical_offset"] or foe["vertical_offset"]
                or foe["mode"] not in (2, 3, 6) or not 18 <= e["center_x"] <= 429):
            return False
        # Same red-tassel spear, confirmed first-round hits, final survivor.
        # The shorter hit (59 measured) leaves room for the recruitment goal.
        if t["hp"] < (145 if desperate else 220):
            if not (desperate and reserve == 0 and p["gauge_full"] == 1 and self.spent >= 2
                    and p["weapon_id_hint"] == "0x0243" and t["hp"] >= 84
                    and foe["mode"] == 2 and s.get("boss")):
                return False
            move, windup = PHOENIX, 4
        else:
            move = MOVE
            # Keep the full back-step at point-blank range. A short
            # reversal can launch through Zhang He and lose the later hits.
            separated = abs(foe["world_x"] - hero["world_x"]) >= 40
            windup = 2 if desperate and self.spent >= 2 and separated else 4
        dx, dy = foe["world_x"] - hero["world_x"], foe["world_y"] - hero["world_y"]
        # After a crossover the sprite can already face the new side while
        # the rush still fires the other way. Do not chase a retreating walk.
        if (move == MOVE and foe["mode"] == 2 and type(self.previous) is int
                and (foe["world_x"] - self.previous) * dx > 0):
            return False
        # Only intercept a rush when its approach was actually observed.
        closing = (foe["mode"] == 3 and s.get("section_signal") == 4
                   and self.previous is not None and abs(dx) < abs(self.previous - hero["world_x"]))
        rush = closing if not a else a.rush
        if foe["mode"] == 3 and not rush:
            return False
        if not (12 <= abs(dx) <= (136 if rush else 88) and abs(dy) <= 10
                and _open_lane(s, combat, motion, hero, dx)):
            return False
        if a:
            # The dragon's first input is back. The sprite may turn during it.
            if (a.weapon != p["weapon_id_hint"] or me["hp"] != a.life or t["hp"] != a.hp
                    or a.bars != p["gauge_full"] or (a.side == LEFT) != (dx < 0) or a.move != move):
                return False
        elif face_left(s, p) != (dx < 0):
            return False
        return move, windup

    def _line_up(self, s, combat, motion, i, e):
        """Walk toward the landing spot once the entrance clears the ground."""
        if (self.low_pair or not self.entering or self.active or self.first_round_over or not e
                or e.get("slot") != 1 or e not in s.get("enemies", ())
                or s.get("chapter") != 3 or s.get("phase_byte") != 1 or s.get("section_signal") != 4
                or (s.get("boss") or {}).get("name") != "张郃" or s["boss"].get("slot") != 1
                or any(s.get(k) for k in ("transition", "prompt", "position_suspended", "second_boss"))):
            return
        origin, target = motion.get(35+i, {}), motion.get(28, {})
        me, enemy = combat.get(35+i, {}), combat.get(28, {})
        p = s.get("players", {}).get(i)
        if (not ready(p) or p.get("character_id") != 11 or p.get("weapon_id_hint") not in SPEARS
                or p.get("gauge_full") not in (4, 5) or me.get("role") != 13 or me.get("form") != 13
                or not me.get("hp") or enemy.get("role") != 32 or enemy.get("form") != 32
                or (enemy.get("hp") or 0) < 560 or not _position(target) or not _position(origin)
                or origin["mode"] not in (2, 6) or origin["vertical_offset"]
                or target["mode"] not in (1, 6) or target["vertical_offset"]):
            return
        dx = target["world_x"] - origin["world_x"]
        dy = target["world_y"] - origin["world_y"]
        if abs(dx) > 72 and _open_lane(s, combat, motion, origin, dx):
            horizontal = RIGHT if dx > 0 else LEFT
            vertical = (DOWN if dy > 0 else UP) if abs(dy) >= 4 else 0
            return horizontal | vertical, "张郃落地，持枪调整脚线"

    def engage(self, s, combat, motion, i, e):
        """None delegates to free attacks. Never writes a different seat's pad."""
        a = self.active.get(i)
        if (self.blocked or self.frame < self.retry.get(i, 0)
                or self.active and not a):
            return None
        if a and a.issued and (a.paid or self.frame - a.start >= a.windup + 2):
            return 0, "确认" + a.move
        approach = self._line_up(s, combat, motion, i, e)
        if approach is not None:
            return approach
        choice = self._choice(s, combat, motion, i, e, a)
        if not choice:
            if a and not a.issued:
                self._cancel(i, "目标、脚线或资源变化")
                return 0, "取消" + a.move
            return None
        if not a:
            # During the spinning chain animation a super can consume a bar
            # without landing. Hold only while aligned and safe. Guard and
            # other objectives are checked by the owner on every frame.
            if motion[28]["mode"] == 6 and (self.arriving or e.get("shape") != REST):
                if self.waiting is None:
                    self.waiting = self.frame
                return (0, "等张郃收链") if self.frame - self.waiting < 60 else None
            p = s["players"][i]
            side = LEFT if motion[28]["world_x"] < motion[35+i]["world_x"] else RIGHT
            self.active[i] = a = Cast(self.frame, side, p["weapon_id_hint"],
                                      p["gauge_full"], combat[28]["hp"], combat[35+i]["hp"],
                                      motion[28]["mode"] == 3, *choice)
            self._log(i, "准备", bars=a.bars, hp=a.hp)
        if a.move == PHOENIX:
            pad = DOWN if self.frame - a.start < a.windup else UP | B
        elif self.frame - a.start < a.windup:
            pad = LEFT if a.side == RIGHT else RIGHT
        else:
            pad = a.side | B
        self.expected[i] = pad
        return pad, a.move

    def finish(self, pads):
        for i, a in list(self.active.items()):
            if a.issued:
                continue
            key = self.expected.get(i)
            if key is None or i > len(pads) or pads[i-1] != key:
                self._cancel(i, "优先操作接管")
            elif key & B:
                a.issued = True
                self._log(i, "出招", hp=a.hp)
