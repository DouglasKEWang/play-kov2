"""Seat-local summon and grounded follow-up. Commands use relative directions.

The portrait overlay can hide the feet in the video stream while the body
records and inputs remain live. Permit a pursuit only for the confirmed
caster, on the original target and while this particular overlay is present.
"""
from dataclasses import dataclass

if __package__:
    from . import reactions, solo_redblade as blade
    from .live_moves import motion_key
    from .live_throw import positioned, bag
    from .kov2_state import item_ready
    from .pgm import LEFT, RIGHT, UP, DOWN, A, B, D
else:
    import reactions
    import solo_redblade as blade
    from live_moves import motion_key
    from live_throw import positioned, bag
    from kov2_state import item_ready
    from pgm import LEFT, RIGHT, UP, DOWN, A, B, D


THUNDER, FIRE = "82B", "41236B"
NAMES = {THUNDER: "神将术·雷震子", FIRE: "神将术·二郎神"}
PORTRAIT = {8: 7, 16: 14}


LOTUS = "0x022D"


@dataclass
class Follow:
    selected: int
    count: int
    fired: int = -1
    spent: bool = False
    released: int = -1
    lifted_hp: int = 0
    previous_z: int = 0
    second: bool = False


@dataclass
class Chance:
    seat: int
    slot: int
    officer: int
    role: int
    weapon: str
    health: int
    stock: int
    target_hp: int
    bars: int
    scene: tuple
    side: int
    start: int
    spell: str
    paid: bool = False
    bound: bool = False
    hit: bool = False
    next_a: int = 0
    spike: int = -1
    lotus: Follow = None
    locked_at: int = None


def _scene(s):
    return s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal")


def _gap(me, foe):
    return foe["world_x"]-me["world_x"], foe["world_y"]-me["world_y"]


def _pair(i, slot, c, m):
    a, enemy = c.get(35+i, {}), c.get(slot, {})
    me, foe = m.get(35+i, {}), m.get(slot, {})
    if (not positioned(me) or not positioned(foe) or not a.get("hp") or not enemy.get("hp")
            or a.get("form") != a.get("role") or enemy.get("hp") <= 1):
        return
    return a, enemy, me, foe


def _choice(role, weapon, enemy, dx, dy, mode):
    if mode not in (2, 3) or abs(dy) > 18:
        return
    if role == 8 and enemy == 30 and weapon == "0x0253":
        # A quick thunder call can leave the extra distance needed to
        # advance and strike. At the edge, align the slower earth spike.
        if 60 <= abs(dx) <= 90 and abs(dy) <= 8:
            return THUNDER
        if 74 <= abs(dx) <= 105 and abs(dy) <= 12:
            return FIRE
    if role == 16 and enemy == 35 and weapon in ("0x024C", "0x0262") and mode == 2 and 22 <= abs(dx) <= 70:
        return FIRE


def _armed(s, i, p, target, enemy, foe, dx, dy):
    """One confirmed stack and one charging Xu Huang. Never open a wheel."""
    if (p.get("character_id") != 7 or p.get("weapon_id_hint") != "0x0253"
            or enemy.get("role") != 39 or enemy.get("form") != 39
            or target.get("shape") != 0x394706
            or (s.get("boss") or {}).get("name") != "徐晃" or foe["mode"] != 3
            or not 91 <= abs(dx) <= 103 or not -5 <= dy <= 4):
        return
    n = (bag(p) or {}).get(LOTUS)
    if n and item_ready(s, i, LOTUS, n):
        return Follow(p["selected_slot"], n)


class Summons:
    """One spell at a time. A new seat cannot inherit another caster's inputs."""

    def __init__(self):
        self.active = self.last = None
        self.ready_at = 0

    def start(self, f, s, c, m, i, target, *, reserve=None):
        if (self.active or f < self.ready_at or i not in (1, 2, 3, 4) or not target
                or not target.get("is_boss") or type(target.get("slot")) is not int
                or target["slot"] not in range(1, 9)
                or (s.get("boss") or {}).get("slot") != target["slot"]
                or any(s.get(k) for k in ("transition", "position_suspended", "pause_combat",
                                         "prompt", "exit_hint", "second_boss", "edge_attacks"))):
            return
        slot = target["slot"]+27
        p = (s.get("players") or {}).get(i) or {}
        pair = _pair(i, slot, c, m)
        if not pair or not reactions.ready(p) or not p.get("panel_closed"):
            return
        a, enemy, me, foe = pair
        role, bars = a.get("role"), p.get("gauge_full")
        if (role not in PORTRAIT or p.get("character_id") != PORTRAIT[role]
                or type(bars) is not int or not 1 <= bars <= 5 or not p.get("lives_with_current")
                or me["mode"] != 2 or me["vertical_offset"] or foe["vertical_offset"]
                or enemy["hp"] < 95):
            return
        dx, dy = _gap(me, foe)
        lotus = _armed(s, i, p, target, enemy, foe, dx, dy) if role == 8 else None
        # Only this prepared solo counter may spend the final bar by default.
        if reserve is None:
            solo = (i == 1 and set(s["players"]) == {1}
                    and not any(c.get(k, {}).get("hp") for k in (37, 38, 39)))
            reserve = 0 if lotus and solo else 1
        if bars <= reserve:
            return
        spell = THUNDER if lotus else _choice(role, p.get("weapon_id_hint"), enemy.get("role"), dx, dy, foe["mode"])
        if not spell or reactions.face_left(s, p) != (dx < 0):
            return
        for j in range(28, 36):
            if j == slot or not c.get(j, {}).get("hp") or not positioned(m.get(j, {})):
                continue
            x, y = _gap(me, m[j])
            if abs(x) <= 115 and abs(y) <= 32 and m[j]["mode"] in (2, 3, 6):
                return
        side = LEFT if dx < 0 else RIGHT
        self.active = Chance(i, slot, enemy["role"], role, p["weapon_id_hint"], a["hp"],
                             p["lives_with_current"], enemy["hp"], bars, _scene(s), side, f, spell, lotus=lotus)
        self.last, self.ready_at = f, f+420
        return motion_key(spell, side, 0), NAMES[spell]

    def crane(self, f, s, c, m, slot):
        """Close pass in either direction, 智孔明 carrying 赤峰剑. The jump needs the fire freeze."""
        if (self.active or f < self.ready_at or set(s.get("players") or {}) != {1}
                or _scene(s)[:2] != (6, 2) or type(slot) is not int or not 28 <= slot <= 35
                or not blade.crane(s, c, slot) or not s.get("sprites")
                or any(s.get(k) for k in ("transition", "position_suspended", "pause_combat",
                                         "prompt", "exit_hint", "second_boss", "edge_attacks", "hit_lanes"))):
            return
        pair, p = _pair(1, slot, c, m), s["players"][1]
        cx = (s.get("camera") or {}).get("x")
        if not pair or not p or not p.get("panel_closed") or p.get("open_panel") or p.get("pose_hint"):
            return
        me, enemy, body, foe = pair
        bars = p.get("gauge_full")
        dx, dy = _gap(body, foe)
        if (not blade.held(s, p, me) or me.get("role") != 16 or not p.get("position_valid")
                or not 1 < enemy["hp"] <= 250 or type(bars) is not int or not 1 <= bars <= 5
                or type(cx) is not int or not 4 <= foe["world_x"]-cx < 444
                or foe["mode"] not in (2, 3) or foe["vertical_offset"] != -85
                or body["mode"] != 2 or body["vertical_offset"]
                or not 18 <= abs(dx) <= 62 or abs(dy) > 8 or reactions.face_left(s, p) != (dx < 0)
                or any(c.get(i, {}).get("hp") for i in range(28, 36) if i != slot)):
            return
        side = LEFT if dx < 0 else RIGHT
        self.active = Chance(1, slot, 44, 16, blade.RED, me["hp"], p["lives_with_current"],
                             enemy["hp"], bars, _scene(s), side, f, FIRE)
        self.last, self.ready_at = f, f+284
        return motion_key(FIRE, side, 0), NAMES[FIRE] + "拦截左慈"

    def _air(self, f, s, c, m, a):
        """A single rising A can hit before the fire. Do not jump on a failed summon."""
        p = (s.get("players") or {}).get(1) or {}
        pair = _pair(1, a.slot, c, m)
        if (not pair or _scene(s) != a.scene or a.role != 16 or a.spell != FIRE
                or not blade.held(s, p, c.get(36) or {}) or not blade.crane(s, c, a.slot, overlay=True)
                or p.get("open_panel") or not p.get("panel_closed") or p.get("lives_with_current") != a.stock
                or any(s.get(k) for k in ("transition", "prompt", "exit_hint", "second_boss",
                                         "edge_attacks", "hit_lanes"))):
            return
        hero, target, body, foe = pair
        age, bars = f-a.start, p.get("gauge_full")
        dx, dy = _gap(body, foe)
        if (hero["hp"] != a.health or target["hp"] != a.target_hp or type(bars) is not int
                or body["mode"] in (7, 8) or foe["mode"] not in (2, 3)
                or foe["vertical_offset"] != -85 or not 0 < abs(dx) <= 94 or (dx < 0) != (a.side == LEFT) or abs(dy) > 13):
            return
        masked = s.get("position_suspended") and s.get("pause_combat")
        if a.locked_at is None:
            if age > 24 or body["vertical_offset"]:
                return
            if not masked:
                if (bars != a.bars or s.get("pause_combat") or s.get("position_suspended")
                        or not p.get("position_valid")):
                    return
                return motion_key(FIRE, a.side, age) or 0, NAMES[FIRE] + "拦截左慈"
            if bars != a.bars-1 or age < 12:
                return
            a.locked_at = f
        if not masked or bars != a.bars-1 or reactions.face_left(s, p) != (a.side == LEFT):
            return
        step = f-a.locked_at-120
        if step < 0:
            return (0, "确认左慈仍被二郎神定住") if not body["vertical_offset"] else None
        if step == 0 and (body["mode"] != 2 or body["vertical_offset"] or abs(dx) > 85):
            return
        if step < 4:
            return B, "二郎神定身期间起跳"
        if step < 12:
            return 0, "等待上升"
        if step < 15 and -75 <= body["vertical_offset"] < 0 and body["mode"] == 2:
            return A, "左慈仍在身前，上升中补普通攻击"

    def tick(self, f, s, c, m, seats):
        """Uninterrupted state is mandatory even when the normal targeting UI vanishes."""
        a = self.active
        if a is None:
            return
        action = None
        if a.seat in seats and self.last == f-1:
            if a.officer == 44:
                action = self._air(f, s, c, m, a)
            else:
                action = self._tick(f, s, c, m, a)
        self.last = f
        if action is None:
            self.active = None
            return
        return a.seat, action

    def _tick(self, f, s, c, m, a):
        p = (s.get("players") or {}).get(a.seat) or {}
        pair = _pair(a.seat, a.slot, c, m)
        age = f-a.start
        if (not pair or a.scene != _scene(s) or age > 320
                or p.get("form_hint") or p.get("open_panel") or not p.get("panel_closed")
                or p.get("character_id") != PORTRAIT[a.role] or p.get("weapon_id_hint") != a.weapon
                or p.get("lives_with_current") != a.stock
                or any(s.get(k) for k in ("transition", "prompt", "second_boss", "exit_hint"))):
            return
        me, enemy, body, foe = pair
        if (me.get("role") != a.role or me["hp"] != a.health
                or enemy.get("role") != a.officer or enemy["hp"] > a.target_hp
                or body["mode"] in (7, 8) or body["vertical_offset"]):
            return
        dx, dy = _gap(body, foe)
        bars = p.get("gauge_full")
        if abs(dx) > 179 or abs(dy) > 36 or type(bars) is not int:
            return
        if not a.paid:
            if bars == a.bars-1:
                a.paid = True
            elif (bars != a.bars or age > 24 or s.get("pause_combat") or s.get("position_suspended")
                  or (dx < 0) != (a.side == LEFT)):
                return
            else:
                return motion_key(a.spell, a.side, age) or 0, NAMES[a.spell]
        masked = s.get("position_suspended") and s.get("pause_combat")
        if masked and age <= 28:
            a.bound = True
        if (not a.bound or (s.get("pause_combat") or s.get("position_suspended")) and not masked
                or masked and age > (149 if a.spell == THUNDER else 190)):
            return
        if enemy["hp"] < a.target_hp:
            a.hit = True
        if not masked and (not a.hit or foe["mode"] not in (7, 8)):
            return
        if not masked and not reactions.ready(p):
            return
        if not masked:
            for warning in s.get("edge_attacks", ()):
                slot = warning.get("slot")
                if type(slot) is not int or slot not in range(1, 9):
                    return
                other = m.get(slot+27, {})
                if not positioned(other):
                    return
                x, y = _gap(body, other)
                if abs(x) <= 185 and abs(y) <= 32 and abs(other["vertical_offset"]) <= 65:
                    return
        if a.lotus:
            return self._lotus(f, s, p, a, enemy, body, foe, dx, dy, masked)
        if a.role == 8 and a.spell == FIRE:
            return self._earth(f, a, body, foe, dx, dy)
        if age < 38:
            return 0, "等神将特写内本人收招"
        return self._follow(f, a, body, dx, dy)

    def _lotus(self, f, s, p, a, enemy, body, foe, dx, dy, masked):
        """Confirm payment and the frozen target, then watch the landing."""
        pack, age = a.lotus, f-a.start
        boss = s.get("boss") or {}
        if (boss.get("name") != "徐晃" or boss.get("slot") not in (None, a.slot-27)
                or p.get("pose_hint") or (masked and s.get("edge_attacks"))
                or enemy.get("form") != a.officer or p.get("gauge_full") != a.bars-1
                or (dx < 0) != (a.side == LEFT) or abs(dy) > 15):
            return
        inventory = bag(p)
        if inventory is None:
            return
        remaining = inventory.get(LOTUS, 0)
        if not pack.spent and pack.fired >= 0 and remaining == pack.count-1:
            pack.spent = True
        if remaining != pack.count-int(pack.spent):
            return
        if not pack.spent:
            # item_ready() was checked before the cast. During the confirmed
            # portrait the game still consumes D while the feet are hidden.
            if (not masked or p.get("selected_slot") != pack.selected
                    or p.get("hud_item_id") != LOTUS or p.get("hud_item_count") != pack.count
                    or age > 96):
                return
            if age < 74:
                return 0, "等雷震子定身，核对已选铁莲花"
            if pack.fired < 0:
                if (body["mode"] != 2 or foe["mode"] != 2 or foe["vertical_offset"]
                        or a.hit or not 65 <= abs(dx) <= 80 or abs(dy) > 10):
                    return
                pack.fired = f
            if f-pack.fired < 3:
                return D, "雷震子定身时投一枚铁莲花"
            return 0, "核对铁莲花实际消耗"
        if masked:
            return 0, "等徐晃受击后接地刺"
        if pack.released < 0:
            pack.released = f
        if a.spike >= 0:
            key = motion_key("28A", a.side, f-a.spike)
            if key is not None:
                return key, "指地成钢接徐晃"
            a.spike = -1
            if pack.second:
                return
        z = foe["vertical_offset"]
        descending = z > pack.previous_z
        pack.previous_z = z
        if pack.lifted_hp:
            if f-pack.released > 98 or abs(dx) > 160:
                return
            if not (enemy["hp"] < pack.lifted_hp and body["mode"] == 2
                    and descending and -124 <= z < 0):
                return 0, "确认挑起命中，观察徐晃落点"
            pack.second = True
        else:
            if f-pack.released < 3:
                return 0, "确认雷震子结束后的受击姿态"
            if body["mode"] != 2 or abs(dx) > 100 or not -40 <= z <= 0:
                return
            pack.lifted_hp = enemy["hp"]
        a.spike = f
        return DOWN, "徐晃下落，再接指地成钢" if pack.second else "铁莲花后接指地成钢"

    def _earth(self, f, a, body, foe, dx, dy):
        if a.spike >= 0:
            key = motion_key("28A", a.side, f-a.spike)
            if key is not None:
                return key, "二郎神命中前接指地成钢"
            a.spike = -1
        if f-a.start < 144 or body["mode"] != 2:
            return 0, "等二郎神定住目标，保持地刺距离"
        if ((dx < 0) != (a.side == LEFT) or abs(dy) > 15 or abs(dx) > 176
                or f-a.start > 181 and not a.hit):
            return
        a.spike = f
        return DOWN, "二郎神定身时起指地成钢"

    def _follow(self, f, a, body, dx, dy):
        direction = LEFT if dx < 0 else RIGHT
        if body["mode"] == 2:
            step = (direction if abs(dx) > 57 else 0) | (UP if dy < -6 else DOWN if dy > 6 else 0)
            if step:
                return step, "神将特写内追到同线"
            if abs(dx) > 5 and direction != a.side:
                return
            if f >= a.next_a:
                a.next_a = f+5
                return A, "定身或浮空尚在，贴身补击"
        elif body["mode"] == 3 and (f-a.start) % 7 < 2:
            return A, "对准受击落点接刀"
        return 0, "等攻击收招"
