"""Weapon-aware choices in the final half of a solo China 204 campaign."""
if __package__:
    from .pgm import A, B, LEFT, RIGHT, DOWN, UP
    from .live_items import quantity, HERB
    from .live_squad import _target
else:
    from pgm import A, B, LEFT, RIGHT, DOWN, UP
    from live_items import quantity, HERB
    from live_squad import _target


class DeckWatch:
    """A visible bowman can lose his sort entry while the deck is scrolling."""

    def __init__(self):
        self.track = None

    def find(self, f, s, c, m, targets):
        # Use the combat body for depth only after matching one live sprite
        # of the same slot. A stale high-numbered soldier often has HP too.
        camera = s.get("camera") or {}
        cx, cy = camera.get("x"), camera.get("y")
        p = (s.get("players") or {}).get(1) or {}
        if (targets or (s.get("chapter_signal"), s.get("phase_byte"),
                        s.get("section_signal")) != (4, 15, 3)
                or s.get("transition") or s.get("position_suspended") or s.get("prompt")
                or set(s.get("players") or {}) != {1} or not p.get("position_valid")
                or type(cx) is not int or type(cy) is not int
                or type(p.get("center_x")) is not int or not c.get(36, {}).get("hp")):
            self.track = None
            return
        for i in range(28, 36):
            a, body = c.get(i, {}), m.get(i, {})
            x, y = body.get("world_x"), body.get("world_y")
            if (a.get("role") != 60 or not a.get("hp") or body.get("mode") not in (2, 3, 8)
                    or type(x) is not int or type(y) is not int
                    or not -24 <= x-cx <= 160 or not 55 <= y-cy < 224):
                continue
            images = [(idx, row) for idx, row in enumerate(s.get("sprites", ()))
                      if row[4] == i-16 and row[6] >> 16 == 0x4E and row[3] >= 16
                      and row[0]+row[2] > 0 and abs(row[0]+row[2]//2 - (x-cx)) <= 48
                      and abs(row[1]+row[3] - (y-cy)) <= 30]
            if len(images) != 1:
                continue
            idx, row = images[0]
            owner = c[36].get("role"), p.get("lives_with_current"), i
            if not self.track or self.track[0] != owner or f-self.track[2] > 36:
                if p["center_x"] < 380:
                    return
                self.track = owner, f, f
            self.track = owner, self.track[1], f
            # Let a brief appearance or an ordinary exchange resolve first.
            if f-self.track[1] >= 200:
                return dict(slot=i-27, sprite_index=idx, xywh=row[:4], palette=row[4],
                            center_x=row[0]+row[2]//2, lane_y=y-cy, shape=row[6], is_boss=False)
            return
        if self.track and f-self.track[2] > 36:
            self.track = None


def has(p, code):
    return p.get("weapon_id_hint") == code or bool(p.get("item_candidates") and quantity(p, code))


def river(role, p):
    """Choose a ship only on the actual chapter-four vote, not during a dialogue."""
    if role in (0, 11):
        return A, "追击曹军，保留青龙偃月刀或争取凤翔烈阳刀"
    if role in (1, 12):
        return A, "追击曹军，保留蛇矛系的火牛撼地"
    if role in (2, 13):
        if has(p, "0x0243"):
            return A, "已得红缨梨花枪，保留持枪招式，追击曹军"
        return B, "枪房漏收，迎击追兵，保留长枪并观察南郡城后"
    if role in (3, 14):
        if role == 14 and has(p, "0x0246"):
            return A, "猛黄忠已有火弓，魏线观察天火双煞，保留长弓的独劈华山"
        if role == 14 and p.get("weapon_id_hint") == "0x0244":
            return A, "猛黄忠手持长弓保留独劈华山，追击曹军争取天火双煞"
        return B, "迎击追兵，后续留意甘宁掉弓和南郡的浅色弓兵"
    if role in (4, 15):
        return A, "追击曹军，保留长剑招式，寻找曹操的倚天剑"
    if role in (5, 16):
        # The herb is only needed for the fallback in Nanjun.
        if has(p, HERB):
            return B, "迎击追兵，吴船取赤峰剑，漏收时再用薤叶芸香取天罡劈水扇"
        return B, "迎击追兵，吴船取赤峰剑，不需要薤叶芸香"
    if role in (6, 17):
        if has(p, "0x024F"):
            return A, "已得血匕首，保留方向招式，追击曹军"
        if has(p, "0x0230"):
            return A, "已有夏侯惇令，魏线留意夏侯渊，保留匕首的方向招式"
        return B, "缺血匕首和夏侯惇令，转南郡城后"
    if role in (8, 19):
        if has(p, HERB) and not has(p, "0x0253"):
            return B, "没拿巫刀，带薤叶芸香去南郡正门找吴钩"
        return A, "追击曹军，持刀接敌，检查牛金掉落的吴钩"
    if role in (9, 20):
        return B, "迎击追兵，保留长槊的方向招式"


def approach(chapter_signal, role, p):
    if chapter_signal == 4:
        return river(role, p)
    if chapter_signal == 5:
        if role in (0, 11, 3, 14):
            return A, "北彝陵，确认徐晃是否开石，再决定武器房"
        if role in (6, 17):
            return A, "北彝陵，葫芦口保留夏侯惇令"
        return B, "江陵道，先救黄盖再找神龙古水"
    if chapter_signal == 7:
        if role in (0, 11, 1, 12, 2, 13, 6, 17):
            return B, "南郡城后，留意下水道兵器，保留常用招式"
        return A, "正面攻城，先过周泰再看桥头与龟房"


def _hold_exit(s, c, m, cx, seat=1):
    """Leave the tiger room and its empty cabin before the short clock expires."""
    phase, section = s["phase_byte"], s.get("section_signal")
    if not (phase in (18, 5) and section in (3, 4, 5) or (phase, section) == (9, 3)):
        return
    players = s.get("players") or {}
    me, body = c.get(35+seat, {}), m.get(35+seat, {})
    if (set(players) != {seat} or players[seat].get("open_panel") or not me.get("hp")
            or me.get("role") != me.get("form") or body.get("mode") != 2
            or body.get("vertical_offset") or s.get("boss") or s.get("second_boss")
            or s.get("edge_attacks") or s.get("enemies")):
        return
    x, y = body.get("world_x"), body.get("world_y")
    if type(x) is not int or type(y) is not int:
        return
    active = [i for i in range(28, 36) if c.get(i, {}).get("hp")]
    wait = s.get("timer_hint")
    if phase == 18:
        if not active and type(wait) is int and 0 < wait <= 5 and 0 <= cx <= 65:
            return LEFT | UP, "五箱房将超时，向左上离开"
    elif phase == 5:
        if (not active and not s.get("wu_ship") and x >= 1150 and 860 <= cx <= 1095
                and type(wait) is int and 0 < wait <= 10):
            return RIGHT | UP, "密室返回空舱，从右上回到甲板"
    elif 400 <= cx <= 790 and x > 540:
        # A missed cabin can leave five invisible soldiers in their spawn
        # positions until the camera goes left. A moved foot cancels this.
        if active:
            if active != [28, 29, 30, 31, 32]:
                return
            start = ((938, 202), (925, 181), (922, 228), (899, 183), (896, 228))
            for i, pos in zip(active, start):
                b = m.get(i, {})
                if ((c[i].get("role"), c[i]["hp"], b.get("mode")) != (59, 55, 2)
                        or (b.get("world_x"), b.get("world_y")) != pos):
                    return
        return LEFT | DOWN, "出舱后下到甲板，向左迎击伏兵"


def _gangway(previous, s, c, m, seat=1):
    """After the fire arrows, walk down off the upper rail before heading out."""
    if s.get("prompt") or s.get("transition") or s.get("position_suspended"):
        return None, None
    camera = s.get("camera") or {}
    cx, cy = camera.get("x"), camera.get("y")
    if type(cx) is not int or type(cy) is not int:
        return None, None
    escape = _hold_exit(s, c, m, cx, seat)
    if escape:
        return None, escape
    if s["phase_byte"] in (9, 10, 15):
        walk = _cross(previous, s, c, m, cx, cy, seat)
        if walk:
            return walk
    marker = ("gangway", s["phase_byte"], s.get("section_signal"))
    if previous != marker and not any(
            (x+cx, y+cy, w, h, color, flip, shape) == (1011, 215, 80, 28, 7, 0, 0x5682B5)
            for x, y, w, h, color, flip, shape in s.get("sprites", ())):
        return None, None
    a, me = c.get(35+seat, {}), m.get(35+seat, {})
    if not a.get("hp") or a.get("role") != a.get("form"):
        return None, None
    if marker == ("gangway", 7, 3):
        # On the Wu deck the exit hand can appear before the last pursuer
        # comes back on screen. Retain the exit across its blink, but let
        # combat finish the visible soldier before walking off the deck.
        for e in s.get("enemies", ()):
            if e.get("is_boss") or not _target(e, c, m):
                continue
            body = m[27 + e["slot"]]
            # A stale actor outside this camera can still have positive HP.
            if -64 <= body["world_x"]-cx <= 512 and 32 <= body["world_y"]-cy <= 248:
                return marker, None
    x, y = me.get("world_x"), me.get("world_y")
    if type(x) is not int or type(y) is not int or me.get("mode") != 2 or me.get("vertical_offset"):
        return marker, (0, "等换船落地")
    if y < 230:
        return marker, ((LEFT | DOWN) if x > 1000 else DOWN, "向船舷下方绕开栏杆")
    return marker, (RIGHT | DOWN, "沿右下箭头换船")


def _cross(previous, s, c, m, cx, cy, seat=1):
    """Different exits on the two flagships. Ignore distant, off-screen soldiers."""
    phase = s["phase_byte"]
    me, a = m.get(35+seat, {}), c.get(35+seat, {})
    x, y = me.get("world_x"), me.get("world_y")
    if (not a.get("hp") or a.get("role") != a.get("form") or s.get("boss")
            or type(x) is not int or type(y) is not int or me.get("vertical_offset")
            or me.get("mode") != 2):
        return
    for i in range(28, 36):
        ex = m.get(i, {}).get("world_x")
        if c.get(i, {}).get("hp") and (type(ex) is not int or -45 <= ex-cx <= 493):
            return
    signs = {(sx+cx, sy+cy, w, h, pal, flip, shape)
             for sx, sy, w, h, pal, flip, shape in s.get("sprites", ())}
    if phase in (9, 10):
        # The return hand is screen-anchored while the camera shakes.
        # Its world position wandered from (560,182) to (570,192).
        hand = any(15 <= sx <= 39 and 155 <= sy <= 176
                   and (w, h, pal, flip, shape) == (80, 28, 7, 1, 0x5682B5)
                   for sx, sy, w, h, pal, flip, shape in s.get("sprites", ()))
        # When the lower hold opens on the left boat the camera reaches
        # 580 before the hand flashes. It stays at x=25 on the screen.
        near = 400 <= cx <= 590 if phase == 9 else 520 <= cx <= 565
        if x > 540 and (previous == ("back", phase) or (near and hand)):
            return ("back", phase), (LEFT | DOWN, "跟左箭头回船尾迎战甘宁")
    elif 550 <= x < 1000 and (previous == ("chain", phase) or
                              (896, 180, 96, 77, 19, 0, 0x70E9D7) in signs):
        if y < 241:
            key = LEFT | DOWN if x > 660 else DOWN
            return ("chain", phase), (key, "离开铁索，绕到甲板下沿")
        return ("chain", phase), (RIGHT | DOWN, "贴下沿走过连环船")


def _dock_ramp(previous, s, c, m, seat=1):
    """Leave the low right rail only when the short boarding countdown is live."""
    if (s.get("transition") or s.get("prompt") or s.get("pause_combat")
            or s.get("position_suspended") or s.get("boss") or s.get("second_boss")
            or s.get("hit_lanes") or s.get("edge_attacks") or s.get("enemies")):
        return None, None
    t = s.get("timer_hint")
    camera = s.get("camera") or {}
    seats = s.get("players") or {}
    p, actor, me = seats.get(seat) or {}, c.get(35+seat, {}), m.get(35+seat, {})
    if (type(t) is not int or not 1 <= t <= 9 or set(seats) != {seat}
            or not p.get("position_valid") or p.get("pose_hint") or p.get("open_panel")
            or p.get("panel_closed") is not True or type(p.get("lives_with_current")) is not int
            or p["lives_with_current"] < 1
            or not actor.get("hp") or actor.get("role") is None or actor["role"] != actor.get("form")
            or me.get("mode") != 2 or me.get("vertical_offset") != 0):
        return None, None
    cx, cy = camera.get("x"), camera.get("y")
    x, y = me.get("world_x"), me.get("world_y")
    if (not all(type(n) is int for n in (cx, cy, x, y)) or cx != 1089
            or not 380 <= x - cx <= 416 or not 150 <= y <= 239):
        return None, None
    for i in range(28, 36):
        unit = c.get(i, {})
        if not unit.get("hp"):
            continue
        body = m.get(i, {})
        # The retreating sailors can retain HP. Only the exact parked
        # body above this camera is harmless. Reject every other live slot.
        if (unit.get("role") != 63 or body.get("mode") != 1
                or (body.get("world_x"), body.get("world_y")) != (1300, 22)
                or body.get("vertical_offset") != 0 or cy <= 22):
            return None, None
    owner = (actor["role"], actor["hp"], p["lives_with_current"])
    old = previous if (isinstance(previous, tuple) and len(previous) == 5
                       and previous[:2] == ("dock", owner)) else None
    # Count twelve consecutive failed steps before deviating. Stop as
    # soon as the game takes over the jump. Limit a failed attempt, too.
    if old and old[4] >= 12:
        if old[4] >= 42:
            return None, None
        ticks = old[4] + 1
    else:
        if y < 190:
            return None, None
        ticks = old[4] + 1 if old and old[2:4] == (x, y) else 0
    mark = ("dock", owner, x, y, ticks)
    if ticks < 12:
        return mark, None
    return mark, (RIGHT | UP, "甲板右下受阻，沿右上斜坡登船")


def shore_choice(s):
    """The shore wave can finish before or after the usual section change."""
    if s.get("chapter") != 4 or s.get("phase_byte") != 1:
        return False
    section = s.get("section_signal")
    if section == 1:
        return True
    if s.get("chapter_signal") != 4 or s.get("boss") or s.get("second_boss"):
        return False
    # The late boat prompt replaces the combat clock with a short countdown.
    seconds = s.get("timer_hint")
    return section == 0 or (section == 2 and type(seconds) is int and 0 <= seconds <= 10)


def board(previous, s, c, m, *, seat=1, crew_vote=False):
    """Latch each blinking exit only on its own deck, on either route."""
    if type(seat) is not int or not 1 <= seat <= 4:
        return None, None
    signal = s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal")
    if signal == (4, 0, 1):
        return _dock_ramp(previous, s, c, m, seat)
    # Both paths reuse the same exit sign. The active deck number also
    # changes with the speed of the fire, independently of the route.
    if signal[0] == 4 and signal[1] not in (None, 0, 1) and signal[2] is not None:
        return _gangway(previous, s, c, m, seat)
    # The party controller also checks votes outside the usual section.
    # A clear path alone is not a vote. Wait for a confirmed result.
    # The late exit briefly hides both the arrow and the timer during
    # camera shake. Keep an acknowledged vote, never a movement input.
    if (crew_vote and signal == (4, 1, 2) and s.get("chapter") == 4
            and s.get("pause_combat") and s.get("timer_hint") is None
            and not any(s.get(k) for k in ("boss", "second_boss", "prompt",
                                           "transition", "position_suspended"))):
        return previous, None
    off_cycle = signal != (4, 1, 1)
    if off_cycle and not (crew_vote and shore_choice(s)):
        return None, None
    if s.get("prompt") == "choice":
        votes = s.get("choice_marks") or {}
        side = LEFT if votes.get("B") else RIGHT if votes.get("A") else None
        return side, None
    if s.get("prompt") or s.get("transition") or s.get("position_suspended"):
        return None, None
    if off_cycle and previous is None:
        return None, None
    stalled = previous if isinstance(previous, tuple) and previous[:1] == ("step",) else None
    side = stalled[1] if stalled else previous if previous in (LEFT, RIGHT) else None
    cam = (s.get("camera") or {}).get("x")
    if type(cam) is not int:
        return side, None
    for x, y, w, h, color, flip, shape in s.get("sprites", ()):
        if (y, w, h, color, shape) == (192, 80, 28, 7, 0x5682B5):
            if (x+cam, flip) == (373, 0):
                side = RIGHT
            elif (x+cam, flip) == (89, 1):
                side = LEFT
    a, me = c.get(35+seat, {}), m.get(35+seat, {})
    if not side or not a.get("hp") or a.get("role") != a.get("form"):
        return side, None
    x, y = me.get("world_x"), me.get("world_y")
    if type(x) is not int or type(y) is not int or me.get("mode") != 2 or me.get("vertical_offset"):
        return side, (0, "等换船落地")
    # Moving outward from the top stair runs against the rail. Walk off
    # the high step before approaching the indicated lower gangway.
    ledge, floor = (373, 225) if side == RIGHT else (160, 220)
    state = side
    if abs(x-ledge) <= 10 and y < floor:
        # A wide stride can oscillate across the end of the rail without
        # descending a single step. Release the horizontal input in that case.
        repeat = 0
        if stalled and stalled[1] == side and (stalled[2] == y or stalled[3] >= 12):
            repeat = stalled[3]+1
        if repeat <= 24:
            state = "step", side, y, repeat
            if repeat >= 12:
                return state, (DOWN, "松开横向，走下登船楼梯")
    if side == RIGHT and x > ledge and y < floor:
        return state, (LEFT | DOWN, "先退下右侧高台")
    if side == LEFT and x < ledge and y < floor:
        return state, (RIGHT | DOWN, "先退下左侧高台")
    return state, (side | DOWN, "沿左下箭头上吴船" if side == LEFT else "沿右下箭头追曹军")


def palace_target(s, c, m, targets):
    """Reserve time for the retreat animation and the road out of Zhou Tai's field."""
    panel, seconds = s.get("boss") or {}, s.get("timer_hint")
    if ((s.get("chapter_signal"), s.get("phase_byte")) != (7, 0)
            or panel.get("name") != "周泰" or s.get("second_boss")
            or type(seconds) is not int or not 1 <= seconds <= 52):
        return
    me = m.get(36, {})
    for e in targets:
        slot = e.get("slot")
        if not e.get("is_boss") or slot not in range(1, 9) or panel.get("slot") != slot:
            continue
        a, feet = c.get(27+slot, {}), m.get(27+slot, {})
        hp = a.get("hp")
        # The fire fan launches after one A. Allow less sustained damage
        # per clock unit than the uninterrupted multi-hit weapons.
        weapon = ((s.get("players") or {}).get(1) or {}).get("weapon_id_hint")
        rate = 11 if weapon == "0x024C" else 12
        if (a.get("role") != 36 or not hp or hp != panel.get("hp_pixels")
                or hp < rate * (seconds-5) or feet.get("mode") not in (2, 3, 6, 8)
                or type(feet.get("vertical_offset")) is not int or abs(feet["vertical_offset"]) > 44
                or any(type(pos.get(v)) is not int for pos in (me, feet) for v in ("world_x", "world_y"))):
            continue
        if (abs(feet["world_x"]-me["world_x"]) <= 230
                and abs(feet["world_y"]-me["world_y"]) <= 40):
            return e


def vote(f, start, s, role, p):
    if s.get("prompt") != "choice" or not p:
        return
    option = approach(s.get("chapter_signal"), role, p)
    if not option:
        return
    key, purpose = option
    if any((s.get("choice_marks") or {}).values()):
        return 0, "选路已确认"
    return (key if (f-start) % 18 < 4 else 0), purpose
