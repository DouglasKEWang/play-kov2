"""Short reactions to Sun Quan and Cao Cao, ordinary Zhuge Liang with the fire fan.

The empirical tree chooses just one action from the relative pose at a decision
point. It has no clock, original frame number, health, score or opening delay.
Leave the encounter immediately if either active seat or body identity changes.
"""
import json
from pathlib import Path

if __package__:
    from .live_fan_crane import last_fan
    from .live_huarong import _Seal
    from .live_items import XIAHOU_SEAL
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
else:
    from live_fan_crane import last_fan
    from live_huarong import _Seal
    from live_items import XIAHOU_SEAL
    from live_moves import motion_key
    from live_throw import bag, positioned
    from pgm import A, B, C, DOWN, LEFT, RIGHT, UP


# Load before the machine starts. A practice save keeps only motion and recovery.
try:
    _POLICY = json.loads((Path(__file__).resolve().parents[2] / "assets" / "fan-tactics.json").read_bytes())
except (OSError, ValueError):
    _POLICY = None  # Some standalone runners copy the scripts without the optional data.
_HURT = (8, 9, 10, 11)
_LABELS = {
    "jab": "转向再点普通攻击", "tap": "向前挥扇", "fast": "逼近连击", "sit": "站稳挥扇",
    "def": "面向来招短挡", "guard": "守住攻击线", "lane": "对线再挥扇",
    "236A": "迎风掸尘追击", "across": "回身迎风掸尘", "28A": "向上追击",
    "escape": "斜退离开剑路", "cross": "斜穿换线", "away": "向后腾出扇距",
    "jump": "起跳换线再打", "ride": "前跳挥扇", "wait": "松手等收招",
    "up": "向上离线", "down": "向下离线", "awaydn": "向后下方避开",
    "nearMove": "向近处首领靠拢", "farMove": "拉开距离", "nearTap": "迎面挥扇打近敌",
    "farTap": "向身后挥扇", "lure": "后撤引敌再打", "cancel": "两面受压，脱身",
}


def _distance(body):
    return abs(body[1]) + 3 * abs(body[2])


def _priority(body):
    return _distance(body) + (35 if body[3] == 8 else 0)


def _signals(y, enemies, previous, still):
    """Relative horizontal, lane and altitude bins. A missing second rival is distinct."""
    width, lane, height = _POLICY["bins"]
    main, *others = sorted(enemies, key=_priority)
    sign = 1 if main[1] >= 0 else -1
    obs = dict(dual=int(bool(others)), near=main[0], rear=int(bool(others) and others[0][1] * sign < 0),
               line=(y - 150) // _POLICY["line"], stuck=min(still, 3), look=int(sign > 0))
    for prefix, (role, dx, dy, mode, z) in zip(("main_", "other_"), (main, *others)):
        prior = next((b for b in previous if b[0] == role), None)
        obs[prefix + "dx"] = dx * sign // width
        obs[prefix + "dy"] = dy // lane
        obs[prefix + "mode"] = mode
        obs[prefix + "height"] = -z // height
        obs[prefix + "speed"] = max(-4, min(4, (abs(dx) - abs(prior[1])) // 32)) if prior else 0
        obs[prefix + "rise"] = max(-2, min(2, (z - prior[4]) // 25)) if prior else 0
    return obs


def _choose(obs):
    node = _POLICY["tree"]
    while isinstance(node, list):
        field, cutoff, low, high = node
        node = low if obs.get(field, -99) <= cutoff else high
    return node


def _technique(action, y, enemies):
    """Return button holds (key, frames) and whether to confirm recovery."""
    _, dx, dy, _, _ = min(enemies, key=_priority)
    side, back = (LEFT, RIGHT) if dx < 0 else (RIGHT, LEFT)
    axis = UP if dy < 0 else DOWN
    out = UP if y > 207 else DOWN
    if action in ("236A", "across", "28A"):
        cmd = "28A" if action == "28A" else "236A"
        face = back if action == "across" else side
        step = 4 if cmd == "28A" else 3
        taps = [(motion_key(cmd, face, n), step) for n in range(0, 8, step)]
        return [(face, 3), (0, 2), *taps, (0, 8)], True
    # For guard or switching sides the closer body matters even in hit stun.
    near, far = (LEFT, RIGHT) if min(enemies, key=_distance)[1] < 0 else (RIGHT, LEFT)
    moves = {
        "jab": [(side, 2), (A, 3), (0, 6)] * 3,
        "tap": [(side | A, 4), (0, 4)] * 4,
        "fast": [(side | A, 3), (side, 4)] * 4,
        "sit": [(A, 3), (0, 6)] * 4,
        "guard": [(side | C, 20), (0, 4)],
        "lane": [(axis | (side if abs(dx) > 115 else 0), min(24, max(6, abs(dy) // 2))),
                 (side | A, 4), (0, 8)],
        "escape": [(out | back, 24)],
        "cross": [(out | side, 24)],
        "away": [(back, 20)],
        "jump": [(B, 2), (side | out, 20), (A, 3), (0, 12)],
        "wait": [(0, 12)],
        "cancel": [(A | B, 2), (0, 22)],
    }
    if action in moves:
        return moves[action], True
    return {
        "def": [(near | C, 8), (0, 3)],
        "up": [(UP, 18)],
        "down": [(DOWN, 19)],
        "awaydn": [(far | DOWN, 24)],
        "ride": [(near | B, 2), (near, 18), (A, 2), (0, 20)],
        "lure": [(far, 2), (A, 3), (0, 5)] * 4,
        "nearMove": [(near, 27)],
        "farMove": [(far, 27)],
        "nearTap": [(near | A, 4), (0, 4)] * 7,
        "farTap": [(far | A, 4), (0, 4)] * 7,
    }[action], False


class _Duel:
    def __init__(self):
        self.press = []
        self.cooldown = self.still = 0
        self.previous = ()
        self.foot = None
        self.label = ""

    def act(self, me, foes, health):
        if not self.press:
            mode, z = me["mode"], me["vertical_offset"]
            if self.cooldown and (mode != 2 or z) and mode not in _HURT:
                self.cooldown -= 1
                self.press = [(0, 5)]
                self.label = "等孔明收招"
            else:
                foot = me["world_x"], me["world_y"]
                self.still = self.still + 1 if self.foot == foot and self.previous == foes else 0
                state = _signals(foot[1], foes, self.previous, self.still)
                action = _choose(state) if mode == 2 and not z else "wait"
                if action == "cancel" and health <= 8:
                    action = "def"
                self.label = _LABELS[action]
                self.press, recover = _technique(action, foot[1], foes)
                self.cooldown = 9 if recover else 0
                self.foot, self.previous = foot, foes
        key, length = self.press[0]
        if length == 1:
            self.press.pop(0)
        else:
            self.press[0] = key, length - 1
        return key, self.label


def _rivals(c, m):
    rows = []
    me = m[36]
    for k in range(28, 36):
        actor = c.get(k, {})
        if not actor.get("hp"):
            continue
        role = actor.get("role")
        if role == 44 and actor.get("form") == 44:
            continue  # Left over from the introduction.
        body = m.get(k, {})
        if (role not in (9, 22) or role != actor.get("form") or not positioned(body)
                or type(actor["hp"]) is not int or not 0 < actor["hp"] <= 704
                or any(r[0] == role for r in rows)):
            return ()
        rows.append((role, body["world_x"] - me["world_x"], body["world_y"] - me["world_y"],
                     body["mode"], body["vertical_offset"]))
    return tuple(rows)


class FanKings:
    """Use the fire fan while unhurt. Use a confirmed spare seal on a recovery opportunity."""
    def __init__(self):
        self.last = self.health = self.wheel = None
        self.duel = _Duel()
        self.hit = self.tried = self.recruited = False
        self.cut = None
        self.free = -1
        self.panel = None
        self.approach = None
        self.wait_entry = False

    def _meet(self, f, me, foes):
        """Only commit to the first strike while the same opponent is in front."""
        start, foot, opening, hold = self.approach
        first = min(foes, key=lambda r: r[1])
        queued = bool(self.duel.press)
        if (f - start >= 180 or len(foes) != 2 or self.hit or first[0] != 9
                or me["mode"] not in ((2, 3) if queued else (2,)) or me["vertical_offset"]
                or me["world_y"] != foot[1] or not 0 <= me["world_x"] - foot[0] <= 6
                or any(r[3] not in (2, 8) or r[4] for r in foes)
                or not (144 if queued else 168) <= first[1] <= 252 or abs(first[2]) > 14):
            self.approach = None
            self.duel = _Duel()
            return 0, "重新确认脚线和来招"
        if queued:
            if not self.duel.press[0][0]:
                self.approach = None
            return
        if hold:
            if first[1] > 192:
                return 0, "等远处首领逼近扇距"
            step = 2
        else:
            if me["world_x"] == foot[0]:
                return RIGHT, "确认孔明已经迈步"
            step = 1
        self.duel.foot, self.duel.previous = foot, opening
        self.duel.press = [(RIGHT, step), (A, 3), (0, 6)]
        self.duel.cooldown, self.duel.label = 9, _LABELS["jab"]

    def poll(self, f, s, c, m, *, busy=False):
        p = (s.get("players") or {}).get(1) or {}
        me, hero = m.get(36, {}), c.get(36, {})
        if (busy or not _POLICY or (s.get("chapter"), s.get("chapter_signal"), s.get("phase_byte")) != (6, 6, 8)
                or s.get("section_signal") not in (4, 5, 6, 7, 8, 9)
                or s.get("prompt") or s.get("transition") or set(s.get("players") or {}) != {1}
                or hero.get("form") != 5 or type(hero.get("hp")) is not int or hero["hp"] <= 0
                or any(c.get(i, {}).get("hp") for i in (37, 38, 39)) or not positioned(me)
                or p.get("character_id") not in (5, None) or p.get("weapon_id_hint") not in ("0x024C", None)):
            return
        foes = _rivals(c, m)
        if not foes:
            return
        if self.last != f - 1:
            if (not last_fan(s, c, m, 8) or s.get("pause_combat") or len(foes) != 2
                    or s.get("position_suspended") or p.get("open_panel") or p.get("gauge_full") != 0
                    or type(s.get("timer_hint")) is not int or s["timer_hint"] < 90
                    or any(r[3] == 12 for r in foes)
                    or (bag(p) or {}).get(XIAHOU_SEAL) != 1):
                return
            self.__init__()
            self.health = hero["hp"]
            first = min(foes, key=lambda r: r[1])
            if (first[0] == 9 and first[1] > 0 and all(
                    c[k].get("hp") == 704 for k in range(28, 36)
                    if c.get(k, {}).get("role") in (9, 22) and c[k].get("hp"))):
                self.approach = f, (me["world_x"], me["world_y"]), foes, first[1] > 210
        role = hero.get("role")
        if role != 5 and not (role == 29 and self.tried):
            return
        self.last = f
        if hero["hp"] < self.health:
            self.duel = _Duel()
            self.hit = True
            self.approach = None
            self.cut = None
        self.health = hero["hp"]
        # The first knockout hides screen positions while the remaining
        # opponent is still moving. Only continue with verified world bodies.
        if s.get("position_suspended") and (len(foes) != 1 or role != 5 or self.hit):
            self.duel = _Duel()
            self.approach = self.cut = self.wheel = None
            return 0, "等双王恢复行动"
        # During the entrance a pause cancels even a queued first tap.
        # Later the same HUD flag also covers normal attack animations
        # with valid world positions. Do not erase their recovery counter.
        if ((getattr(self, "approach", None) or getattr(self, "wait_entry", False))
                and (s.get("pause_combat") or p.get("open_panel"))):
            self.duel = _Duel()
            self.approach = None
            self.wait_entry = True
            return 0, "先确认孔明可以行动"
        self.wait_entry = False
        if self.wheel:
            key = self.wheel.poll(f, s, 1, p, me)
            if self.wheel.done:
                self.wheel = None
                self.free = f + 15
            return key, "核对夏侯惇令和剩余次数"
        # A guard edge can flash the panel during a short guard. The fan
        # repertoire never contains D. Do not double-tap C to close a flash.
        if p.get("open_panel"):
            if self.panel is None:
                self.panel = f
            if self.hit or role == 29 or f - self.panel >= 40:
                self.duel = _Duel()
                return (C if (f - self.panel) % 18 == 12 else 0), "先收起道具盘"
        else:
            self.panel = None
        if f < self.free:
            return 0, "核对夏侯惇是否出场"
        if role == 29:
            self.recruited = True
            return self._roll(f, s, me, foes)
        self.cut = None
        if self.hit and me["mode"] in _HURT:
            return 0, "实血下降，等受击结束"
        if (self.hit and not self.tried and not self.duel.press and not s.get("pause_combat")
                and me["mode"] == 2 and not me["vertical_offset"]
                and (bag(p) or {}).get(XIAHOU_SEAL) == 1
                and any(r[3] == 8 and r[4] < -16 for r in foes)
                and not any(r[3] == 3 and abs(r[1]) < 150 and abs(r[2]) < 34 for r in foes)):
            self.tried = True
            self.wheel = _Seal(f, XIAHOU_SEAL, 1, once=True)
            self.duel = _Duel()
            return 0, "双王有人浮空，尝试夏侯惇令"
        if getattr(self, "approach", None):
            opening = self._meet(f, me, foes)
            if opening is not None:
                return opening
        return self.duel.act(me, foes, hero["hp"])

    def _roll(self, f, s, me, foes):
        if me["mode"] in _HURT or s.get("pause_combat"):
            self.cut = None
            return 0, "等夏侯惇恢复"
        if self.cut:
            start, side = self.cut
            key = motion_key("28B", side, f - start)
            if key is not None:
                return key, "夏侯惇翻天斩"
            self.cut = None
            self.free = f + 3
            return 0, "松开翻天斩"
        if me["mode"] != 2 or me["vertical_offset"]:
            return 0, "等夏侯惇落地"
        _, dx, dy, _, _ = min(foes, key=_priority)
        side, axis = (LEFT if dx < 0 else RIGHT), (UP if dy < 0 else DOWN)
        if abs(dy) > 16 or abs(dx) > 78:
            return (axis if abs(dy) > 7 else 0) | (side if abs(dx) > 78 else 0), "夏侯惇靠近首领"
        self.cut = f, side
        return DOWN, "夏侯惇翻天斩"
