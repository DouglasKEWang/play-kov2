"""Local C-mode opening: a single bar and grounded pressure for 1P regular Kongming.
Only the initial Niu Jin and Niu Jin + Zhou Tai matchups are calibrated.
Use a fresh instance per encounter. No frame schedule, restore, future data or I/O.
"""

from dataclasses import dataclass

if __package__:
    from . import reactions
else:
    import reactions
if __package__:
    from .live_moves import motion_key
else:
    from live_moves import motion_key
if __package__:
    from .pgm import UP, DOWN, LEFT, RIGHT, A
else:
    from pgm import UP, DOWN, LEFT, RIGHT, A

FIRE = "0x024C"
ICE = "0x024D"
SPELL = {"46B": "落雷术", "236B": "暴雪术", "28B": "暴风术"}


def grounded(t):
    return t.get("mode") == 2 and t.get("vertical_offset") == 0


def valid(t):
    return (
        all(type(t.get(name)) is int and 0 <= t[name] < 0x7000 for name in ("world_x", "world_y"))
        and type(t.get("vertical_offset")) is int
        and type(t.get("mode")) is int
    )


def delta(t, me):
    return t["world_x"] - me["world_x"], t["world_y"] - me["world_y"]


def active(s, c, m):
    if (
        s.get("chapter_signal") != 8
        or set(s.get("players") or {}) != {1}
        or any(
            s.get(k) for k in ("transition", "prompt", "exit_hint", "pause_combat", "position_suspended")
        )
        or any(c.get(i, {}).get("hp") for i in (37, 38, 39))
    ):
        return None
    p = s["players"][1] or {}
    a = c.get(36, {})
    me = m.get(36, {})
    if (
        p.get("character_id") != 5
        or p.get("open_panel")
        or p.get("form_hint")
        or p.get("lives_with_current") != 1
        or a.get("role") != 5
        or a.get("form") != 5
        or type(a.get("hp")) is not int
        or not 1 <= a["hp"] <= 128
        or not valid(me)
    ):
        return None
    targets = {}
    for k in range(28, 36):
        b = c.get(k, {})
        if not b.get("hp"):
            continue
        r, t = b.get("role"), m.get(k, {})
        if (
            r not in (30, 36)
            or b.get("form") != r
            or type(b["hp"]) is not int
            or b["hp"] < 1
            or not valid(t)
            or t.get("mode") in (None, 0, 11)
        ):
            return None
        targets[k] = r
    if not targets or len(targets) != len(set(targets.values())):
        return None
    return p, a, me, targets


@dataclass
class Cast:
    slot: int
    role: int
    hp: int
    weapon: str
    start: int
    direction: int
    spell: str
    gauge: int
    before: int
    paid: bool = False
    caught: bool = False
    contact: bool = False
    next_tap: int = -1
    held: int = -1
    nudge: int = -99
    taps: int = 0


class Caster:
    """One encounter only. Call once per live 1P observation; None delegates to the normal player.
    The calibrated production candidate is the default fire fan, not the exploratory ice variant.
    """

    def __init__(
        self,
        *,
        maximum=1,
        reserve=1,
        solo="46B",
        pair=None,
        chase=None,
        span=211,
        ready=5,
        defend=False,
        proactive=True,
        permit_ice=False,
    ):
        if solo not in SPELL or pair and pair not in SPELL:
            raise ValueError("未试招式")
        if chase not in (None, "nudge", "tap", "none"):
            raise ValueError("追击方式未核对")
        if not (0 <= maximum <= 5 and 0 <= reserve < 5 and 1 <= ready <= 5 and 9 <= span <= 300):
            raise ValueError("复核气量或观察长度")
        self.arms = (FIRE, ICE) if permit_ice else (FIRE,)
        self.maximum = maximum
        self.reserve = reserve
        self.solo = solo
        self.pair = pair
        self.chase = chase
        self.span = span
        self.ready = ready
        self.defend = defend
        self.proactive = proactive
        self.busy = None
        self.last = None
        self.tried = 0
        self.paid = 0
        self.next_cast = -1
        self.approached = False
        self.roster = None
        self.done = False
        self.xy = None
        self.still = 0

    def reset(self):
        self.busy = None
        self.approached = False
        self.xy = None
        self.still = 0
        return None

    def decide(self, f, s, c, m):
        pre, self.last = self.last, f
        if self.done:
            return
        if pre is not None and f != pre + 1:
            return self.reset()
        state = active(s, c, m)
        if not state:
            return self.reset()
        p, a, me, live = state
        if self.roster is None:
            if 30 not in live.values():
                return
            self.roster = live.copy()
        elif live != self.roster:
            self.done = True
            return self.reset()
        arm = p.get("weapon_id_hint")
        if self.busy:
            return self._finish(f, s, c, m, p, a, me, live)
        if (
            not self.proactive
            or self.tried >= self.maximum
            or f < self.next_cast
            or 30 not in live.values()
            or arm not in self.arms
            or not p.get("position_valid")
            or not grounded(me)
            or not p.get("panel_closed")
            or p.get("pose_hint")
            or s.get("pause_combat")
            or s.get("position_suspended")
        ):
            return
        bars = p.get("gauge_full")
        if type(bars) is not int or not max(self.ready, self.reserve + 1) <= bars <= 5:
            return
        slot = next(i for i, r in live.items() if r == 30)
        foe = m[slot]
        dx, dy = delta(foe, me)
        d, y = abs(dx), abs(dy)
        if c[slot]["hp"] < 90 or not grounded(foe):
            return
        paired = len(live) == 2
        if paired:
            other = next(i for i in live if i != slot)
            xx, yy = delta(m[other], foe)
            if not grounded(m[other]) or abs(xx) > 45 or abs(yy) > 20:
                return
        side = RIGHT if dx > 0 else LEFT
        walk = UP if dy < 0 else DOWN
        # A monster can still be just beyond the edge while entering. Use world coordinates
        # to align inside; do not start an animation on an invisible, distant body.
        if d > 274 or y > 58:
            return
        for edge in s.get("edge_attacks") or ():
            entry = edge.get("slot")
            if type(entry) is not int or entry + 27 not in live or not grounded(m[entry + 27]) or d < 186:
                return
        if d > 92 or y > 15:
            xy = (me["world_x"], me["world_y"], foe["world_x"], foe["world_y"])
            self.still = self.still + 1 if xy == self.xy else 0
            self.xy = xy
            if self.still >= 12:
                self.done = True
                return self.reset()
            key = walk if y > 7 else 0
            if d > 104 and y < 57 or not key:
                key |= side
            self.approached = True
            return key, "普通孔明靠近同线首领"
        if d < 45 or not s.get("sprites") or reactions.face_left(s, p) != (dx < 0):
            return
        cx = (s.get("camera") or {}).get("x")
        if type(cx) is not int or not 0 <= foe["world_x"] - cx < 448:
            return
        if self.approached:
            self.approached = False
            return 0, "松方向再确认首领位置"
        spell = (self.pair or ("236B" if arm == ICE else "46B")) if paired else self.solo
        self.busy = Cast(slot, 30, a["hp"], arm, f, side, spell, bars, c[slot]["hp"])
        self.tried += 1
        self.next_cast = f + self.span
        return motion_key(spell, side, 0), "普通孔明起手" + SPELL[spell]

    def _finish(self, f, s, c, m, p, a, me, live):
        z = self.busy
        age = f - z.start
        if (
            age >= self.span
            or a["hp"] != z.hp
            or live.get(z.slot) != z.role
            or p.get("weapon_id_hint") not in (z.weapon, None)
            or p.get("pose_hint")
        ):
            return self.reset()
        bars = p.get("gauge_full")
        if type(bars) is int and bars < z.gauge - 1:
            return self.reset()
        if not z.paid and type(bars) is int and bars == z.gauge - 1:
            z.paid = True
            self.paid += 1
        key = motion_key(z.spell, z.direction, age)
        if key is not None:
            return key, "普通孔明" + SPELL[z.spell]
        if not z.paid:
            if age >= 22:
                return self.reset()
            return 0, "核对是否扣气"
        if not c[z.slot].get("hp"):
            return self.reset()
        target = m[z.slot]
        if target.get("mode") == 8:
            z.caught = True
        if c[z.slot]["hp"] < z.before:
            z.contact = True
        if (
            me["mode"] not in (2, 3)
            or me["vertical_offset"]
            or s.get("position_suspended")
            or s.get("pause_combat")
        ):
            return 0, "施术后等收势"
        if not p.get("panel_closed") or p.get("weapon_id_hint") != z.weapon:
            return self.reset()
        dx, dy = delta(target, me)
        d, y = abs(dx), abs(dy)
        if self.defend and any(
            m[i]["mode"] == 3 and abs(delta(m[i], me)[0]) < 118 and abs(delta(m[i], me)[1]) < 24
            for i in live
        ):
            return self.reset()
        side = RIGHT if dx > 0 else LEFT
        direction = DOWN if dy > 0 else UP
        if not z.contact and age >= 72:
            return self.reset()
        if not z.caught and not z.contact and (z.spell == "46B" or age < 27):
            return 0, "等落雷或暴雪前兆"
        chase = self.chase or ("nudge" if len(live) == 2 and z.weapon == FIRE else "tap")
        if chase == "none":
            return 0, "观察"
        if chase == "nudge":
            if grounded(me) and d <= 79 and y <= 15 and f - z.nudge >= 36:
                z.nudge, z.direction = f, side
            if 0 <= f - z.nudge < 9:
                return motion_key("236A", z.direction, f - z.nudge), "五火神焰扇下前攻击"
        walk = 0
        if grounded(me):
            if y > 6:
                walk = direction
            if d > 56:
                walk |= side
        if chase == "tap":
            if (
                (grounded(me) or me["mode"] == 3 and z.taps > 0)
                and f >= z.next_tap
                and d <= 72
                and y <= 13
                and target["vertical_offset"] >= -61
                and not walk
            ):
                z.next_tap, z.held = f + 14, f + 3
                z.taps += 1
            if f < z.held:
                return A, "施术后追普通攻击"
        return walk, "按脚线追落点" if walk else "施术后等破绽"
