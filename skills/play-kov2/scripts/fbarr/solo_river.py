"""China 204 N, solo. Cross the bridge, board the raft and clear the last bank."""
if __package__:
    from .pgm import LEFT, RIGHT, DOWN, UP, A
    from .live_moves import STYLES, motion_key
    from .reactions import face_left
else:
    from pgm import LEFT, RIGHT, DOWN, UP, A
    from live_moves import STYLES, motion_key
    from reactions import face_left


def _bridge(s, c, body, cx, cy):
    # The yellow hand blinks and is drawn to the left of the actual opening.
    # The seam in the bridge deck stays on screen, even after overshooting.
    if any(c.get(i, {}).get("hp") and c[i].get("role") in (41, 42, 45)
           for i in range(28, 36)):
        return
    seam = next((sx + cx for sx, sy, w, h, pal, flip, shape in s["sprites"]
                 if (w, h, pal, flip, shape) == (256, 64, 22, 0, 0x7A7C39)
                 and sy + cy == 200 and sx + cx == 1848), None)
    if not seam:
        return
    x = body["world_x"]
    # Feet can reach the water before the camera pans to the boarding
    # point. On the empty bridge push the scrolling edge, then approach
    # the same seam again as usual. Don't pursue a soldier or a drop here.
    if (s.get("section_signal") == 2 and body["world_y"] == 239
            and x >= seam - 16 and x-cx >= 360 and 1380 <= cx < 1547
            and not (s.get("enemies") or s.get("edge_attacks") or s.get("drops"))
            and not any(c.get(i, {}).get("hp") for i in range(28, 36))):
        return RIGHT, "桥口仍在画面右沿，先带动画面再回到下筏口"
    if x > seam - 6:
        return LEFT | DOWN, "孟优战后已走过桥口，向左下退回油江入口"
    if x < seam - 16:
        return RIGHT, "孟优战后沿桥靠近油江下筏口"
    return DOWN, "对准桥口向下上筏，绕开火焰洞"


def _shore(s, c, m, cx, cy, *, seat=1):
    # This path scrolls independently of the combat plane. After landing,
    # camera X can read 1600 with the player at world X 1231, screen X 197.
    # Use the visible feet and the fixed shore, including between arrow flashes.
    timer = s.get("timer_hint")
    p = s["players"][seat]
    x = p.get("center_x")
    if (type(timer) is not int or not 0 <= timer <= 12 or cx != 1600
            or not p.get("position_valid") or type(x) is not int or s.get("enemies")):
        return
    # A unit can retain its HP and feet on the bridge after boarding the
    # raft. Use our own feet as the reference on this scrolling background.
    origin = m[35+seat]["world_x"] - x
    for i in range(28, 36):
        if c.get(i, {}).get("hp") and c[i].get("role") in (55, 56, 63, 68):
            feet = m.get(i, {}).get("world_x")
            if type(feet) is not int or feet - origin <= 560:
                return
    if not any((sx, sy + cy, w, h, pal, flip, shape) == (-66, 141, 192, 123, 22, 0, 0x7A98E6)
               for sx, sy, w, h, pal, flip, shape in s["sprites"]):
        return
    key = UP | (LEFT if x > 230 else RIGHT if x < 214 else 0)
    return key, "清完油江虎群，往画面中间上方进古墓"


class ShoreHeading:
    """Stabilize a tomb approach only if sprite jitter keeps reversing left/right."""

    def __init__(self):
        self.last = self.mark = self.since = None
        self.turns = 0
        self.sway = None

    def _swaying(self, f, mark, key):
        # A bow carrier can move a few pixels each way without gaining
        # height. Count actual changes of direction separately from the
        # two requested diagonals, never a one-way sidestep.
        x, y = mark[-2:]
        lane = (*mark[:-2], y)
        state = getattr(self, "sway", None)
        if (not state or self.last != f - 1 or state[0] != lane
                or max(state[3], x) - min(state[2], x) > 12):
            since, low, high, before, direction, flips, keys = f, x, x, x, 0, 0, 0
        else:
            _, since, low, high, before, direction, flips, keys = state
            low, high = min(low, x), max(high, x)
        if x != before:
            step = 1 if x > before else -1
            if direction and step != direction:
                flips += 1
            direction = step
        keys |= key & (LEFT | RIGHT)
        self.sway = lane, since, low, high, x, direction, flips, keys
        return (24 <= f - since < 40 and high - low >= 5
                and flips >= 2 and keys == (LEFT | RIGHT))

    def steer(self, f, s, c, m, step):
        # Only after _shore has recognized both the bank and a clear path.
        p = s["players"][1]
        me, b = c[36], m[36]
        x, y, sx = b["world_x"], b["world_y"], p["center_x"]
        if (step[0] not in (UP, UP | LEFT, UP | RIGHT)
                or not p.get("lives_with_current") or p.get("pose_hint") or p.get("form_hint")
                or s.get("edge_attacks") or s.get("hit_lanes") or s.get("enemies")
                or s.get("pause_combat") or s.get("position_suspended")
                or not 190 <= sx <= 255):
            self.__init__()
            return step
        # Oil River scrolls on a separate plane. Infer the current origin
        # from the feet, never from camera.x. Retired bridge units can
        # retain HP outside the bank. Keep a full margin by either edge.
        origin = x - sx
        for i in range(28, 36):
            if not c.get(i, {}).get("hp"):
                continue
            tx = m.get(i, {}).get("world_x")
            if type(tx) is not int or -112 <= tx - origin <= 560:
                self.__init__()
                return step
        mark = (s.get("section_signal"), me["role"], me["hp"], p["lives_with_current"], x, y)
        sway = self._swaying(f, mark, step[0])
        if self.last != f - 1 or mark != self.mark:
            self.mark, self.since, self.turns = mark, f, 0
        self.last = f
        self.turns |= step[0] & (LEFT | RIGHT)
        if sway or (self.turns == (LEFT | RIGHT) and 24 <= f - self.since < 40):
            return UP, "油江岸边左右反复，暂时直行进入古墓"
        return step


def _left_and_lower_bears(s, c, m, body, cx, cy):
    """A clipped bear on the left and another below the floor need a vertical scroll."""
    p, marks = s["players"][1], s.get("edge_attacks") or ()
    if (s.get("section_signal") != 8 or len(marks) != 1 or s.get("hit_lanes")
            or c[36].get("role") != 20 or p.get("character_id") != 17
            or p.get("weapon_id_hint") != "0x0254" or p.get("form_hint")
            or not p.get("lives_with_current") or not p.get("panel_closed")
            or not 365 <= body["world_x"] - cx <= 426):
        return
    # The preceding chamber can leave HP in two inactive soldier slots.
    # A rendered soldier, another enemy, or a missing bear cancels the approach.
    bears = {}
    for i in range(28, 36):
        a, b = c.get(i, {}), m.get(i, {})
        if not a.get("hp"):
            continue
        if (a.get("role") == a.get("form") == 48 and b.get("mode") == 2
                and not any(pal == i-16 and x < 448 and x+w > 0 and y < 224 and y+h > 0
                            for x, y, w, h, pal, _, _ in s["sprites"])):
            continue
        x, y = b.get("world_x"), b.get("world_y")
        if (a.get("role") != 67 or a.get("form") != 67 or b.get("mode") != 2
                or b.get("vertical_offset") != 0 or type(x) is not int or type(y) is not int):
            return
        bears[i] = (x-cx, y-cy)
    mark = marks[0]
    idx = mark.get("sprite_index")
    if len(bears) != 2 or type(idx) is not int or not 0 <= idx < len(s["sprites"]):
        return
    left, lower = sorted(bears, key=bears.get)
    lx, ly = bears[left]
    bx, by = bears[lower]
    if (mark.get("slot") != left-27 or not -48 <= lx < 0 or not 55 <= ly < 224
            or not 0 <= bx < 448 or not 224 <= by < 250 or by <= body["world_y"]-cy
            or not 0 < body["world_x"]-cx-bx <= 120):
        return
    x, y, w, h, pal, _, shape = s["sprites"][idx]
    if (shape != mark.get("shape") or shape not in _BEAR_WALK or pal != left-16
            or not x < 0 < x+w or abs(x+w//2-lx) > 16 or abs(y+h-ly) > 6):
        return
    if any(pal == lower-16 and shape in _BEAR_WALK and y < 224 < y+h
           and abs(x+w//2-bx) <= 16 and abs(y+h-by) <= 6
           for x, y, w, h, pal, _, shape in s["sprites"]):
        return DOWN, "左边和下沿各有白熊，向下带回近处白熊的脚点"


def _separated_bears(s, c, m, cx, cy):
    """Both bears can stop just outside opposite edges after a knockback."""
    # The edge list also includes visible slivers of idle bodies. Match
    # both slots so a remote actor from the previous room cannot qualify.
    marks = s.get("edge_attacks") or ()
    if len(marks) != 2:
        return
    edges = {}
    for i in range(28, 36):
        if not c.get(i, {}).get("hp"):
            continue
        other = m.get(i, {})
        x, y = other.get("world_x"), other.get("world_y")
        if type(x) is not int or type(y) is not int:
            return
        sx = x - cx
        if not -96 <= sx <= 543:
            continue
        if (c[i].get("role") != 67 or other.get("mode") != 2
                or other.get("vertical_offset") != 0 or not 55 <= y-cy < 224
                or 0 <= sx < 448):
            return
        edges[i-27] = sx
    if len(edges) != 2 or set(edges) != {mark.get("slot") for mark in marks}:
        return
    left, right = sorted(edges.values())
    # Walk towards the nearer edge, through mid-screen. Scrolling can put
    # the other bear 87 px beyond its edge before the first one reappears.
    if -48 <= left < 0 and right >= 496:
        return LEFT, "两侧白熊都已出屏，往左拉回视野"
    if left < -48 and 448 <= right <= 495:
        return RIGHT, "两侧白熊都已出屏，往右拉回视野"


_BEAR_WALK = (0x52CBF5, 0x52CDF1, 0x52CFF6, 0x52D278,
              0x52D486, 0x52D68B, 0x52D8BF, 0x52DABB)


class BridgeRush:
    """Leave before a stale edge contact sends us back for loot on the last tick."""

    last = owner = None

    def decide(self, f, s, c, m):
        last, owner = self.last, self.owner
        self.last = self.owner = None
        p = (s.get("players") or {}).get(1) or {}
        me, feet = c.get(36, {}), m.get(36, {})
        timer, cx, x = s.get("timer_hint"), (s.get("camera") or {}).get("x"), feet.get("world_x")
        if ((s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal")) != (6, 0, 3)
                or type(timer) is not int or timer not in (0, 1) or not s.get("sprites")
                or set(s.get("players") or {}) != {1} or p.get("open_panel") or p.get("form_hint")
                or s.get("prompt") or s.get("transition") or s.get("pause_combat")
                or s.get("position_suspended") or s.get("boss") or s.get("second_boss")
                or not me.get("hp") or me.get("role") != me.get("form") or me.get("role") not in STYLES
                or type(cx) is not int or not 1024 <= cx <= 1600 or not p.get("lives_with_current")
                or type(x) is not int or not 1176 <= x < 1832 or feet.get("mode") != 2
                or feet.get("vertical_offset") != 0):
            return
        live = {i-27 for i in range(28, 36) if c.get(i, {}).get("hp")}
        if any(c[j+27].get("role") not in (48, 58, 59) for j in live):
            return
        current = me["role"], me["hp"], p["lives_with_current"]
        if last != f-1 or owner != current:
            marks = {r.get("slot") for r in s.get("edge_attacks") or ()}
            if not marks or not marks <= live:
                return
        self.last, self.owner = f, current
        return RIGHT, "孟优离场，赶在计时结束前直奔桥口"


class LowerBank:
    """Get off the invisible bottom row when walking up has no effect."""

    def __init__(self):
        self.previous = self.start = self.origin = None
        self.tried = False
        self.clearing = None

    def regroup(self, f, s, c, m):
        """Do not walk back into the bank while both feet are visible again."""
        if self.clearing is None or not 0 < f-self.clearing[0] < 140:
            return
        p = (s.get("players") or {}).get(1) or {}
        camera = s.get("camera") or {}
        me, body = c.get(36, {}), m.get(36, {})
        owner = me.get("role"), me.get("hp"), p.get("lives_with_current")
        x, y = body.get("world_x"), body.get("world_y")
        cx, cy = camera.get("x"), camera.get("y")
        if ((s.get("chapter_signal"), s.get("phase_byte")) != (6, 8)
                or s.get("pause_combat") or s.get("position_suspended")
                or s.get("transition") or s.get("prompt")
                or owner != self.clearing[1] or me.get("form") != owner[0]
                or set(s.get("players") or {}) != {1} or p.get("position_valid") is not True
                or p.get("pose_hint") or p.get("open_panel") or p.get("form_hint")
                or body.get("mode") != 2 or body.get("vertical_offset") != 0
                or not all(type(n) is int for n in (x, y, cx, cy))
                or x-cx < 157 or y-cy < 175):
            return
        foes = [m.get(i, {}).get("world_x") for i in range(28, 36)
                if c.get(i, {}).get("role") in (9, 22) and c[i].get("hp")]
        if foes and all(type(fx) is int and fx < x-90 for fx in foes):
            return LEFT, "回屏后向左靠近终战对手"

    def leave(self, f, s, c, m):
        # Call only when the movement controller would issue a plain UP.
        p = (s.get("players") or {}).get(1) or {}
        me, body = c.get(36, {}), m.get(36, {})
        camera = s.get("camera") or {}
        x, y = body.get("world_x"), body.get("world_y")
        cx, cy = camera.get("x"), camera.get("y")
        if ((s.get("chapter_signal"), s.get("phase_byte")) != (6, 8)
                or s.get("prompt") or s.get("transition") or s.get("position_suspended")
                or set(s.get("players") or {}) != {1} or not s.get("pause_combat")
                or p.get("clipped_edge") != "bottom" or p.get("position_valid") is not False
                or p.get("pose_hint") or p.get("open_panel") or p.get("form_hint")
                or me.get("role") not in STYLES or me["role"] != me.get("form") or not me.get("hp")
                or body.get("mode") != 2 or body.get("vertical_offset") != 0
                or not all(type(n) is int for n in (x, y, cx, cy))
                or not any(c.get(i, {}).get("role") in (9, 22) and c[i].get("hp")
                           for i in range(28, 36))):
            self.previous = None
            return
        owner = me["role"], me["hp"], p.get("lives_with_current")
        if self.previous != (f-1, owner):
            self.tried = False
            self.origin = self.start = None
        self.previous = f, owner
        if self.start is not None:
            if f-self.start < 17 and x-cx >= 229 and y-cy == 224:
                self.clearing = f, owner
                return LEFT, "直上无效，向左绕出下沿"
            self.start = None
        if self.tried or y-cy != 224 or not 286 <= x-cx <= 290:
            self.origin = None
            return
        if self.origin is None or (x, y) != self.origin[:2]:
            self.origin = x, y, f
        elif f-self.origin[2] >= 12:
            self.tried = True
            self.start = f
            self.clearing = f, owner
            return LEFT, "直上无效，向左绕出下沿"


class SplitBears:
    """Recover when the last two bears are walking in place on opposite edges."""

    def __init__(self):
        self.pair = self.strike = self.last = None

    def _last_right(self, f, s, c, m, live, x, cx):
        """A bear past the right border can be in reach even when walking stops."""
        prior = getattr(self, "sun_bear", None)
        self.sun_bear = None
        p, a, feet = s["players"][1], c[36], m[36]
        if (s.get("pause_combat") or not s.get("sprites") or s.get("exit_hint")
                or p.get("character_id") != 17 or p.get("weapon_id_hint") != "0x0254"
                or p.get("form_hint") or a["role"] != 20 or len(live) != 1):
            return
        slot, = live
        target = m[slot]
        if c[slot].get("form") != 67:
            return
        dx = target["world_x"]-x
        dy = target["world_y"]-feet["world_y"]
        if prior:
            prev, start, locked, hp, cast = prior
            if (prev != f-1 or slot != locked or hp != a["hp"] or f-start > 400
                    or not 0 < dx <= 152):
                return
        else:
            timer, marks = s.get("timer_hint"), s.get("edge_attacks") or ()
            if (type(timer) is not int or not 1 <= timer <= 10 or s.get("enemies")
                    or not 496 <= target["world_x"]-cx <= 511 or not 0 < dx <= 145
                    or not p.get("position_valid") or p.get("pose_hint") or len(marks) != 1
                    or marks[0].get("slot") != slot-27 or target.get("mode") != 2
                    or target.get("vertical_offset") != 0 or feet.get("mode") != 2
                    or feet.get("vertical_offset") != 0):
                return
            start, cast = f, None
        if cast is not None:
            key = motion_key("236A", RIGHT, f-cast)
            if key is None:
                cast, key = None, 0
        elif feet.get("mode") != 2 or feet.get("vertical_offset") != 0:
            key = 0
        elif abs(dy) > 5:
            key = RIGHT | (UP if dy < 0 else DOWN)
        elif dx > 87:
            key = RIGHT
        else:
            cast, key = f, DOWN
        self.sun_bear = f, start, slot, a["hp"], cast
        return key, "右缘白熊仍有实血，贴线用虎臂双勾"

    def _one_left(self, f, s, c, m, slot, x, cx, *, until_visible=False):
        """Once the right bear is gone, follow the left shoulder back on screen."""
        prior = getattr(self, "lone_edge", None)
        self.lone_edge = None
        p, body = s["players"][1], m[36]
        timer = s.get("timer_hint")
        if (type(timer) is not int or not 1 <= timer <= 20
                or s.get("exit_hint") or s.get("pause_combat")
                or not p.get("position_valid") or p.get("pose_hint") or p.get("form_hint")
                or not p.get("lives_with_current") or body.get("mode") != 2
                or body.get("vertical_offset") != 0 or c[slot].get("form") != 67
                or m[slot].get("mode") != 2 or m[slot].get("vertical_offset") != 0
                or any((w, h, pal, shape) == (80, 28, 7, 0x5682B5)
                       and 0 <= u+w//2 < 448 and 0 <= v < 224
                       for u, v, w, h, pal, _, shape in s.get("sprites", ()))):
            return
        if until_visible and m[slot]["world_x"] >= cx:
            return
        for enemy in s.get("enemies", ()):
            shown = enemy.get("slot")
            # The bear's moving shoulders alternate between a clipped drawing
            # and a visible slot while the feet stay left of the camera.
            if (until_visible and prior and prior[0] == f-1 and shown == slot-27
                    and -16 <= m[slot]["world_x"]-cx < 0 and enemy.get("palette") == 14
                    and enemy.get("shape") in _BEAR_WALK):
                continue
            if shown not in range(1, 9) or shown == slot-27 or c.get(shown+27, {}).get("hp") != 0:
                return
        owner = slot, c[slot]["hp"], c[36]["hp"], p["lives_with_current"]
        if prior and prior[0] == f-1:
            _, start, old = prior
            if f-start >= 120 or owner != old:
                return
        else:
            # A wounded bear on the same lane may already be under pursuit.
            # One clearly below us at the opposite edge can be stranded at
            # any positive HP. Require the matching clipped drawing below.
            # The Chi Feng route can stop with the bear's nose still visible
            # at x=-22. Its feet have not returned until the slot reappears.
            sword = (c[36].get("role") == 5 and p.get("character_id") == 5
                     and p.get("weapon_id_hint") == "0x0262" and not s.get("hit_lanes"))
            limit = 0 if sword or until_visible else -48
            if (cx != 829 or not -96 <= m[slot]["world_x"]-cx < limit or x-cx < 385
                    or not 0 < c[slot]["hp"] <= 140 or m[slot]["world_y"]-body["world_y"] <= 12):
                return
            sprites = s.get("sprites") or ()
            for mark in s.get("edge_attacks") or ():
                index = mark.get("sprite_index")
                if mark.get("slot") != slot-27 or type(index) is not int or not 0 <= index < len(sprites):
                    continue
                sx, sy, w, h, pal, _, shape = sprites[index]
                if (sx < 0 < sx+w and 0 < sy+h and sy < 224 and pal == 14 and shape in _BEAR_WALK
                        and mark.get("shape") == shape):
                    break
            else:
                return
            start = f
        self.lone_edge = f, start, owner
        return LEFT, "左侧仍有白熊露头，向左带回画面"

    def _turn_left(self, f, s, c, m, live, x, cx):
        """At the far wall, walking right cannot pan back to the wounded bear."""
        prior = getattr(self, "far_edge", None)
        self.far_edge = None
        p, feet = s["players"][1], m[36]
        timer = s.get("timer_hint")
        if (len(live) != 2 or type(timer) is not int or not 1 <= timer <= 20
                or s.get("enemies") or s.get("exit_hint") or s.get("pause_combat")
                or not p.get("position_valid") or p.get("pose_hint") or p.get("form_hint")
                or not p.get("lives_with_current") or feet.get("mode") != 2
                or feet.get("vertical_offset") != 0 or any(c[i].get("form") != 67
                    or m[i].get("mode") != 2 or m[i].get("vertical_offset") != 0 for i in live)
                or any((w, h, pal, shape) == (80, 28, 7, 0x5682B5)
                       and 0 <= u+w//2 < 448 and 0 <= v < 224
                       for u, v, w, h, pal, _, shape in s.get("sprites", ()))):
            return
        left, right = sorted(live, key=lambda i: m[i]["world_x"])
        owner = left, right, c[36]["hp"], p["lives_with_current"], c[left]["hp"], c[right]["hp"]
        if prior and prior[0] == f-1:
            _, start, old = prior
            if f-start >= 120 or owner != old:
                return
        else:
            edges = {r.get("slot") for r in s.get("edge_attacks") or ()}
            if (edges != {left-27, right-27} or cx != 829 or x-cx < 410
                    or not -96 <= m[left]["world_x"]-cx < -48
                    or not 448 <= m[right]["world_x"]-cx <= 495
                    or m[left]["world_y"] <= m[right]["world_y"]
                    or abs(m[right]["world_y"]-feet["world_y"]) <= 12
                    or c[right]["hp"] >= c[left]["hp"]):
                return
            start = f
        self.far_edge = f, start, owner
        return LEFT, "右岸已到尽头，往左引两只白熊回到画面"

    def _lower_left_pair(self, f, s, c, m, live, x, cx, cy):
        """Two parked bears at the last scroll stop, the higher wounded one on the right."""
        last = getattr(self, "lower_pair", None)
        reach = getattr(self, "edge_reach", None)
        self.lower_pair = self.edge_reach = None
        p, feet = s["players"][1], m[36]
        timer, marks = s.get("timer_hint"), s.get("edge_attacks") or ()
        if (s.get("section_signal") != 7 or not 750 <= cx <= 829
                or type(timer) is not int or not 1 <= timer <= 20 or len(marks) != 2
                or s.get("enemies") != [] or s.get("hit_lanes") or s.get("exit_hint")
                or s.get("pause_combat") or not s.get("sprites") or not p.get("position_valid")
                or not p.get("panel_closed") or not p.get("lives_with_current") or p.get("pose_hint")
                or p.get("form_hint") or c[36].get("role") not in STYLES
                or feet.get("mode") != 2 or feet.get("vertical_offset") != 0):
            return
        if any((w, h, pal, shape) == (80, 28, 7, 0x5682B5)
               and 0 <= u+w//2 < 448 and 0 <= v < 224
               for u, v, w, h, pal, _, shape in s["sprites"]):
            return
        bodies, bears = [], []
        for i in sorted(live):
            a, b = c[i], m.get(i, {})
            tx, ty = b.get("world_x"), b.get("world_y")
            if (type(tx) is not int or type(ty) is not int or b.get("attack_group") != 0
                    or b.get("vertical_offset") != 0 or a.get("form") != a.get("role")):
                return
            if a.get("role") not in (48, 67):
                return
            if a["role"] == 67 and b.get("mode") == 2 and 55 <= ty-cy < 224:
                bears.append((tx, ty, i))
            elif (a["role"] != 48 or b.get("mode") != 8 or not 0 <= tx < cx
                  or any(pal == i-16 and u < 448 and u+w > 0 and v < 224 and v+h > 0
                         for u, v, w, h, pal, _, _ in s["sprites"])):
                return
            bodies.append((i, a["role"], a["hp"], tx, ty))
        if len(bears) != 2:
            return
        (lx, ly, left), (rx, ry, right) = sorted(bears)
        if not -48 <= lx-cx < 0 or not 448 <= rx-cx < 544 or ly <= ry or c[right]["hp"] >= c[left]["hp"]:
            return
        for slot, edge in ((left, 0), (right, 448)):
            mark = next((t for t in marks if t.get("slot") == slot-27), {})
            j = mark.get("sprite_index")
            if type(j) is not int or not 0 <= j < len(s["sprites"]):
                return
            u, v, w, h, pal, _, shape = s["sprites"][j]
            if (shape != mark.get("shape") or shape not in _BEAR_WALK or pal != slot-16
                    or not u < edge < u+w or v >= 224 or v+h <= 0):
                return
        owner = c[36]["role"], c[36]["hp"], p["lives_with_current"], tuple(bodies)
        # The longer blade can clip the wounded bear's shoulder without
        # crossing both of them. Recheck both feet until the stroke starts.
        if (c[36]["role"] == 11 and p.get("weapon_id_hint") == "0x023E"
                and len(live) == 2 and cx == 829 and 0 < rx-x <= 88
                and rx-cx <= 495 and ly-feet["world_y"] >= 15):
            gap = feet["world_y"]-ry
            if reach is None or reach[0] != f-1:
                if x-cx >= 400 and 10 < gap <= 16:
                    self.edge_reach = f, f, owner, None
                    return RIGHT | UP, "逆关羽靠近右侧伤熊的脚线"
            elif owner == reach[2] and 0 <= gap <= 16:
                _, first, _, cast = reach
                if cast is None and f-first <= 14:
                    if gap > 10:
                        self.edge_reach = f, first, owner, None
                        return RIGHT | UP, "逆关羽靠近右侧伤熊的脚线"
                    cast = f+1
                if cast is not None:
                    key = 0 if f < cast else motion_key("28A", RIGHT, f-cast)
                    if key is not None:
                        self.edge_reach = f, first, owner, cast
                        return key, "逆关羽用飞龙在天够右侧伤熊"
        if last is None or last[0] != f-1:
            if cx != 829 or x-cx < 400 or rx-cx > 495 or feet["world_y"] >= ry:
                return
            since = f
        else:
            since = last[2]
            if owner != last[1] or f-since > 155:
                return
        self.lower_pair = f, owner, since
        if f-since >= 2:
            return LEFT | UP, "右侧伤熊较高，左上走开让两熊回到画面"

    def _clipped_left_pair(self, f, s, c, m, live, x, cx, cy):
        """The left shoulder can alternate between an edge mark and a visible enemy."""
        previous = getattr(self, "clipped_pair", None)
        self.clipped_pair = None
        p, feet = s["players"][1], m[36]
        timer = s.get("timer_hint")
        if (len(live) != 2 or not 800 <= cx <= 829 or x-cx <= 100 or not s.get("sprites")
                or type(timer) is not int or not 1 <= timer <= 20 or s.get("hit_lanes")
                or s.get("pause_combat") or s.get("exit_hint") or not p.get("panel_closed")
                or not p.get("position_valid") or p.get("form_hint") or p.get("pose_hint")
                or not p.get("lives_with_current") or c[36].get("role") not in STYLES
                or feet.get("mode") != 2 or feet.get("vertical_offset") != 0
                or any(c[i].get("form") != 67 or m[i].get("mode") != 2
                       or m[i].get("vertical_offset") != 0 or m[i].get("attack_group") != 0
                       for i in live)):
            return
        if any((w, h, pal, shape) == (80, 28, 7, 0x5682B5)
               and 0 <= u+w//2 < 448 and 0 <= v < 224
               for u, v, w, h, pal, _, shape in s["sprites"]):
            return
        left, right = sorted(live, key=lambda i: m[i]["world_x"])
        lo, hi = m[left], m[right]
        if (not -16 <= lo["world_x"]-cx < 0 or not 448 <= hi["world_x"]-cx <= 495
                or not 55 <= hi["world_y"]-cy < lo["world_y"]-cy < 224
                or c[right]["hp"] >= c[left]["hp"]):
            return
        visible, edges = s.get("enemies") or (), s.get("edge_attacks") or ()
        if (len(visible) + len(edges) != 2 or len(visible) > 1
                or visible and visible[0].get("slot") != left-27):
            return
        marks = {v.get("slot"): v for v in (*visible, *edges)}
        for i, edge in ((left, 0), (right, 448)):
            mark = marks.get(i-27, {})
            j = mark.get("sprite_index")
            if type(j) is not int or not 0 <= j < len(s["sprites"]):
                return
            u, v, w, h, pal, _, shape = s["sprites"][j]
            if (pal != i-16 or shape != mark.get("shape") or shape not in _BEAR_WALK
                    or not u < edge < u+w or v >= 224 or v+h <= 0
                    or abs(u+w//2-(m[i]["world_x"]-cx)) > 16 or abs(v+h-(m[i]["world_y"]-cy)) > 7):
                return
        owner = (c[36]["role"], c[36]["hp"], p["lives_with_current"],
                 tuple((i, c[i]["hp"], m[i]["world_x"], m[i]["world_y"]) for i in (left, right)))
        if previous and previous[0] == f-1:
            _, start, original = previous
            if f-start >= 130 or owner != original:
                return
        else:
            if cx != 829 or x-cx < 365 or not visible:
                return
            start = f
        self.clipped_pair = f, start, owner
        self.pair = None
        return LEFT, "左熊脚点仍在画面外，保持向左直到脚点入画"

    def _near_pair(self, f, s, c, m, live, x, cx, cy):
        """When the left bear is higher, use the bank to choose a safe angle."""
        prior = getattr(self, "near_edge", None)
        self.near_edge = None
        p, a, feet = s["players"][1], c[36], m[36]
        timer = s.get("timer_hint")
        if (len(live) != 2 or type(timer) is not int or not 1 <= timer <= 20
                or s.get("enemies") or s.get("exit_hint") or s.get("pause_combat")
                or not s.get("sprites") or not p.get("position_valid") or p.get("pose_hint")
                or p.get("form_hint") or not p.get("lives_with_current")
                or feet.get("mode") != 2 or feet.get("vertical_offset") != 0 or x-cx <= 100
                or any(c[i].get("form") != 67 or m[i].get("mode") != 2
                       or m[i].get("vertical_offset") != 0 for i in live)
                or any((w, h, pal, shape) == (80, 28, 7, 0x5682B5)
                       and 0 <= u+w//2 < 448 and 0 <= v < 224
                       for u, v, w, h, pal, _, shape in s["sprites"])):
            return
        left, right = sorted(live, key=lambda i: m[i]["world_x"])
        first, second = m[left]["world_x"]-cx, m[right]["world_x"]-cx
        if not -48 <= first < 0 or not 448 <= second < 544:
            return
        owner = left, right, a["hp"], p["lives_with_current"]
        if prior is not None and prior[0] == f-1:
            _, start, old = prior
            if f-start >= 170 or owner != old:
                return
        else:
            edges = {r.get("slot") for r in s.get("edge_attacks") or ()}
            if (x-cx < 365 or second > 495 or edges != {left-27, right-27}
                    or not 55 <= m[left]["world_y"]-cy < m[right]["world_y"]-cy < 224):
                return
            if s.get("section_signal") == 6 and (
                    cx != 829 or x-cx < 410 or c[right]["hp"] >= c[left]["hp"]):
                return
            start = f
        self.near_edge = f, start, owner
        if s.get("section_signal") == 6:
            # With a wounded bear on the right the diagonal paths can
            # both cross an attack. Reacquire the pair before turning.
            return LEFT, "两侧白熊错线，水平向左带回画面"
        return LEFT | UP, "两侧白熊贴边，往左上拉回视野"

    def decide(self, f, s, c, m):
        if self.last != f - 1:
            self.pair = self.strike = None
        self.last = f
        if ((s.get("chapter_signal"), s.get("phase_byte")) != (6, 8)
                or s.get("section_signal") not in (5, 6, 7, 8, 9, 10, 11) or s.get("prompt") or s.get("transition")
                or s.get("position_suspended") or s.get("boss") or s.get("second_boss")
                or set(s.get("players") or {}) != {1}):
            self.pair = self.strike = None
            return
        p, me, body = s["players"][1], c.get(36, {}), m.get(36, {})
        cam = s.get("camera") or {}
        x, y = body.get("world_x"), body.get("world_y")
        cx, cy = cam.get("x"), cam.get("y")
        if (p.get("open_panel") or not me.get("hp") or me.get("role") != me.get("form")
                or not all(type(i) is int for i in (x, y, cx, cy))):
            self.pair = self.strike = None
            return
        live = {i for i in range(28, 36) if c.get(i, {}).get("hp")}
        if s["section_signal"] == 7:
            action = self._lower_left_pair(f, s, c, m, live, x, cx, cy)
            if action:
                return action
        if (not live or any(c[i].get("role") != 67 for i in live)
                or any(type(m.get(i, {}).get(k)) is not int for i in live for k in ("world_x", "world_y"))):
            self.pair = self.strike = None
            return
        if s["section_signal"] in (8, 9):
            action = self._clipped_left_pair(f, s, c, m, live, x, cx, cy)
            if action:
                return action
        # A single wounded bear can remain on the left for the whole
        # countdown. Walk horizontally first. Closing diagonally at the
        # bottom rail exposes the player to the bear's initial charge.
        timer = s.get("timer_hint")
        if s["section_signal"] == 8 and len(live) == 1 and type(timer) is int and 1 <= timer <= 10:
            slot = next(iter(live))
            if -48 <= m[slot]["world_x"]-cx < 0:
                return self._one_left(f, s, c, m, slot, x, cx, until_visible=True)
        if s["section_signal"] == 11:
            if (len(live) == 1 and me.get("role") == 14 and p.get("character_id") == 12
                    and p.get("weapon_id_hint") == "0x0246" and not s.get("hit_lanes")):
                return self._one_left(f, s, c, m, next(iter(live)), x, cx, until_visible=True)
            return
        if s["section_signal"] == 6:
            if len(live) == 1:
                return self._one_left(f, s, c, m, next(iter(live)), x, cx)
            return (self._turn_left(f, s, c, m, live, x, cx)
                    or self._near_pair(f, s, c, m, live, x, cx, cy))
        if s["section_signal"] in (7, 8):
            self.pair = self.strike = None
            if s["section_signal"] == 7:
                return self._last_right(f, s, c, m, live, x, cx)
            return self._near_pair(f, s, c, m, live, x, cx, cy)
        bow = me.get("role") == 14 and p.get("weapon_id_hint") == "0x0246"
        if self.strike:
            start, slot, side, hp = self.strike
            self.strike = None
            if (bow and slot in live and me["hp"] == hp and not body.get("vertical_offset")
                    and (m[slot]["world_x"] - x) * (1 if side == RIGHT else -1) > 0):
                key = motion_key("236A", side, f-start)
                if key is not None:
                    self.strike = start, slot, side, hp
                    return key, "猛黄忠用追魂劈打屏边白熊"
            return
        if (s.get("enemies") or s.get("exit_hint") or not p.get("position_valid")
                or s.get("pause_combat") or body.get("mode") != 2 or body.get("vertical_offset")
                or not 1 <= (s.get("timer_hint") or 0) <= 20 or not s.get("sprites")):
            return
        lower_corner = s["section_signal"] == 5
        if lower_corner and (len(live) != 2 or s.get("hit_lanes")
                or not p.get("panel_closed") or not p.get("lives_with_current")
                or p.get("form_hint") or p.get("pose_hint") or me.get("role") not in STYLES
                or any(c[i].get("form") != 67 or m[i].get("mode") != 2
                       or m[i].get("vertical_offset") != 0 or m[i].get("attack_group") != 0
                       for i in live)):
            self.pair = None
            return
        if not self.pair:
            if len(live) != 2 or x - cx < 365:
                return
            left, right = sorted(live, key=lambda i: m[i]["world_x"])
            lo, hi = m[left], m[right]
            edges = {e.get("slot") for e in s.get("edge_attacks") or ()}
            if (not -48 <= lo["world_x"]-cx <= 10 or not 448 <= hi["world_x"]-cx <= 495
                    or not 55 <= hi["world_y"]-cy < 224 or right-27 not in edges
                    or any(m[i].get("mode") != 2 or m[i].get("vertical_offset") != 0 for i in live)):
                return
            low = lo["world_y"]-cy
            if lower_corner:
                # The left bear can be below the camera instead of behind
                # the left edge. Verify both clipped drawings before turning.
                marks = s.get("edge_attacks") or ()
                if (cx != 829 or x-cx < 400 or len(marks) != 1 or not 224 <= low <= 249
                        or not 0 <= lo["world_x"]-cx <= 10 or c[right]["hp"] >= c[left]["hp"]):
                    return
                idx = marks[0].get("sprite_index")
                if type(idx) is not int or not 0 <= idx < len(s["sprites"]):
                    return
                u, v, w, h, pal, _, shape = s["sprites"][idx]
                if (shape != marks[0].get("shape") or shape not in _BEAR_WALK or pal != right-16
                        or not u < 448 < u+w or abs(u+w//2-(hi["world_x"]-cx)) > 16
                        or abs(v+h-(hi["world_y"]-cy)) > 7 or left-16 != 14):
                    return
            if not (55 <= low < 224 and left-27 in edges or 224 <= low <= 249
                    and any(pal == 14 and shape in _BEAR_WALK and sx < 0 and sy < 224
                            and (not lower_corner or sx+w > 0 and abs(sx+w//2-(lo["world_x"]-cx)) <= 16)
                            and abs(sy+h-low) <= 7 for sx, sy, w, h, pal, _, shape in s["sprites"])):
                return
            self.pair = left, right, f, low >= 224
        left, right, start, below = self.pair
        if f - start > 720 or not live.issubset({left, right}):
            self.pair = None
            return
        if not bow or (below and len(live) == 2):
            if len(live) == 2 and x-cx > 100:
                return LEFT, "两侧白熊卡住，向左让它们重新入画"
            return
        # With the fire bow the right-hand bear can be reached without
        # moving the camera. Once it falls, recover the opposite edge.
        slot = min(live, key=lambda i: abs(m[i]["world_x"] - x))
        dx, dy = m[slot]["world_x"] - x, m[slot]["world_y"] - y
        side = LEFT if dx < 0 else RIGHT
        if abs(dx) >= 127:
            return side, "追到白熊重新入画"
        if abs(dy) > 6:
            return (UP if dy < 0 else DOWN), "先对准屏边白熊的脚线"
        if not dx or face_left(s, p) != (dx < 0):
            return side, "对准屏边白熊再出招"
        self.strike = f, slot, side, me["hp"]
        return DOWN, "猛黄忠用追魂劈打屏边白熊"


def _right_dagger(s, c, m, body, cx, cy):
    """A dagger thrust can reach a bear still walking behind the far edge."""
    p = s["players"][1]
    if (s.get("section_signal") != 8 or not 1 <= s.get("timer_hint", 0) <= 10
            or c[36].get("role") != 17 or p.get("character_id") != 15
            or p.get("weapon_id_hint") != "0x024F" or p.get("form_hint")
            or not 390 <= body["world_x"] - cx <= 426):
        return
    # Only the single live bear on this bank. Ignore a stale body from
    # the preceding corridor well beyond the active scroll window.
    target = None
    for i in range(28, 36):
        a, b = c.get(i, {}), m.get(i, {})
        if not a.get("hp"):
            continue
        x, y = b.get("world_x"), b.get("world_y")
        if type(x) is not int or type(y) is not int:
            return
        if x-cx > 600 and a.get("role") == 48:
            continue
        if (target is not None or a.get("role") != 67 or a.get("form") != 67
                or not 496 <= x-cx <= 518 or not 55 <= y-cy < 224 or b.get("mode") not in (2, 3)
                or b.get("vertical_offset") != 0 or not 0 < x-body["world_x"] <= 112):
            return
        target = y - body["world_y"]
    if target is None or abs(target) > 24:
        return
    if abs(target) > 4:
        return (DOWN if target > 0 else UP), "贴齐右屏外白熊的脚线"
    return RIGHT | A, "血匕首向右突刺，追击屏外白熊"


def _right_blade(s, c, m, body, cx, cy):
    """赤峰剑可以够到右墙外的白熊。脚点消失时用同槽肩背确认。"""
    p, marks = s["players"][1], s.get("edge_attacks") or ()
    if (s.get("section_signal") != 9 or s["timer_hint"] > 14 or len(marks) != 1
            or p.get("character_id") != 14 or c[36].get("role") != 16 or p.get("form_hint")
            or p.get("weapon_id_hint") != "0x0262" or s.get("hit_lanes")
            or not 406 <= body["world_x"] - cx <= 426):
        return
    mark = marks[0]
    idx = mark.get("sprite_index")
    live = [i for i in range(28, 36) if c.get(i, {}).get("hp")]
    if (len(live) != 1 or mark.get("slot") != live[0] - 27
            or type(idx) is not int or not 0 <= idx < len(s["sprites"])):
        return
    a, b = c[live[0]], m.get(live[0], {})
    x, y = b.get("world_x"), b.get("world_y")
    if (a.get("role") != 67 or a.get("form") != 67 or b.get("mode") != 2
            or b.get("vertical_offset") != 0 or type(x) is not int or type(y) is not int
            or not 496 <= x-cx <= 515 or not 55 <= y-cy < 224
            or not 0 < x-body["world_x"] <= 90 or abs(y-body["world_y"]) > 10):
        return
    sx, sy, w, h, pal, flip, shape = s["sprites"][idx]
    if (shape == mark.get("shape") and shape in _BEAR_WALK and pal == 13 and flip
            and sx < 448 < sx+w and abs(sx+w//2 - (x-cx)) <= 16 and abs(sy+h - (y-cy)) <= 6):
        return RIGHT | A, "赤峰剑追击右墙外的白熊"


def _last_bear(f, s, c, m, body, cx, cy):
    # The last white bear may have no rendered feet at all. Waiting in
    # mid-screen can then run out the clock. Trust only a nearby live body
    # on the bank, never an old enemy slot from well outside this camera.
    timer = s.get("timer_hint")
    p = s["players"][1]
    if (type(timer) is not int or not 1 <= timer <= 20 or s.get("enemies")
            or s.get("exit_hint") or s.get("position_suspended") or s.get("pause_combat")
            or not p.get("position_valid") or p.get("pose_hint")):
        return
    # The hand can flash over a slot which has not yet been recycled.
    if any((w, h, pal, shape) == (80, 28, 7, 0x5682B5)
           and 0 <= x + w // 2 < 448 and 0 <= y < 224
           for x, y, w, h, pal, _, shape in s["sprites"]):
        return
    blade = _right_blade(s, c, m, body, cx, cy)
    if blade:
        return blade
    dagger = _right_dagger(s, c, m, body, cx, cy)
    if dagger:
        return dagger
    pair = _left_and_lower_bears(s, c, m, body, cx, cy) or _separated_bears(s, c, m, cx, cy)
    if pair:
        return pair
    if timer > 14:
        return
    bear = None
    for i in range(28, 36):
        foe, pos = c.get(i, {}), m.get(i, {})
        if not foe.get("hp"):
            continue
        tx, ty = pos.get("world_x"), pos.get("world_y")
        if type(tx) is not int or type(ty) is not int:
            return
        if not -48 <= tx - cx <= 495:
            continue
        if (foe.get("role") != 67 or bear is not None or not 55 <= ty - cy < 250
                or pos.get("mode") not in (2, 3) or pos.get("vertical_offset") != 0):
            return
        bear = pos
        bear_slot = i
    if bear is None:
        return
    dx, dy = bear["world_x"] - body["world_x"], bear["world_y"] - body["world_y"]
    sx, sy = bear["world_x"] - cx, bear["world_y"] - cy
    if sy >= 224:
        # A bear on the lower edge can keep walking in place with visible
        # shoulders but no reported feet. Move the camera down as we close.
        if (bear["mode"] == 2 and c[bear_slot].get("form") == 67
                and not any(i != bear_slot and c.get(i, {}).get("hp") for i in range(28, 36))
                and 0 <= sx < 448 and abs(dx) > 240 and dy > 0
                and any(pal == 14 and shape in _BEAR_WALK and y < 224
                        and abs(x+w//2-sx) <= 16 and abs(y+h-sy) <= 6
                        for x, y, w, h, pal, _, shape in s["sprites"])):
            return DOWN | (LEFT if dx < 0 else RIGHT), "白熊脚点出画，向下靠近找回目标"
        return
    if timer > 10 or 4 <= sx <= 443:
        return
    if not 0 < abs(dx) <= 145:
        return
    side = LEFT if dx < 0 else RIGHT
    if abs(dy) > 6:
        return (DOWN if dy > 0 else UP) | (side if abs(dx) > 66 else 0), "对准屏边最后一只白熊的脚线"
    if bear["mode"] == 3 and abs(dx) <= 126:
        return side | A, "迎着白熊起手按方向和普通攻击"
    if abs(dx) > 55 or face_left(s, p) != (dx < 0):
        return side, "靠近屏边的白熊并转身"
    return (A if f % 9 < 4 else 0), "贴近后点按普通攻击清白熊"


def walk(f, s, c, m):
    if (s.get("chapter") != 6 or s.get("phase_byte") not in (0, 4, 8)
            or set(s.get("players") or {}) != {1} or not s.get("sprites")
            or s.get("prompt") or s.get("transition") or s.get("boss")
            or s.get("second_boss") or s["players"][1].get("open_panel")):
        return
    actor, body = c.get(36, {}), m.get(36, {})
    camera = s.get("camera") or {}
    cx, cy = camera.get("x"), camera.get("y")
    if (not actor.get("hp") or actor.get("role") not in STYLES
            or actor.get("role") != actor.get("form") or body.get("mode") != 2
            or body.get("vertical_offset") != 0 or type(cx) is not int
            or type(cy) is not int or type(body.get("world_x")) is not int
            or type(body.get("world_y")) is not int):
        return
    if s["phase_byte"] == 4:
        return _shore(s, c, m, cx, cy)
    if s["phase_byte"] == 8:
        return _last_bear(f, s, c, m, body, cx, cy)
    return _bridge(s, c, body, cx, cy)
