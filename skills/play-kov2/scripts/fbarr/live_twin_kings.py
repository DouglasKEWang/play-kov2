"""China 204, paired Sun Quan / Cao Cao after the tomb. No input during their entrance."""
if __package__:
    from .live_bagua_kings import BaguaKings
    from .live_xiahou_kings import XiahouKings
    from .live_courtyard import _rulers
    from .live_huarong import _Seal
    from .live_items import WATER, XIAHOU_SEAL, CAO_REN_SEAL
    from .live_moves import motion_key
    from .live_throw import bag, positioned
    from .live_tomb_pair import _pair
    from .live_tiger_kings import TigerKings
    from .live_seal_kings import SealKings
    from .pgm import A, B, C, LEFT, RIGHT, UP, DOWN
else:
    from live_bagua_kings import BaguaKings
    from live_xiahou_kings import XiahouKings
    from live_courtyard import _rulers
    from live_huarong import _Seal
    from live_items import WATER, XIAHOU_SEAL, CAO_REN_SEAL
    from live_moves import motion_key
    from live_throw import bag, positioned
    from live_tomb_pair import _pair
    from live_tiger_kings import TigerKings
    from live_seal_kings import SealKings
    from pgm import A, B, C, LEFT, RIGHT, UP, DOWN

TIGER, DRAGON = "0x0213", "0x0212"
_KONGMING = ("0x0262", "0x024D")  # 赤峰剑、天罡劈水扇
_ITEMS = {TIGER: "白虎神器", DRAGON: "青龙神器", WATER: "神龙古水",
          XIAHOU_SEAL: "夏侯惇令", CAO_REN_SEAL: "将军印（曹仁）"}
_MOVES = {(5, "46B"): "普通孔明落雷术", (5, "236A"): "普通孔明迎风掸尘",
          (13, "28B"): "血赵云子龙朱雀", (13, "82B"): "血赵云长枪阵",
          (13, "28A"): "血赵云大鹏展翅",
          (13, "236A"): "血赵云梨花刺", (29, "28B"): "夏侯惇翻天斩", (26, "236B"): "曹仁天马行空"}


def _range(me, foe):
    dx, dy = foe["world_x"] - me["world_x"], foe["world_y"] - me["world_y"]
    return abs(dx), abs(dy), RIGHT if dx >= 0 else LEFT, DOWN if dy > 0 else UP


def _touching(me, foe):
    x, y, _, _ = _range(me, foe)
    return x <= 36 and y <= 22


class _Partner:
    def __init__(self, seat, f, item=None, *, reserve_seals=False):
        self.seat = seat
        self.move = None
        self.wheel = _Seal(f, item, 1, once=True) if item is not None else None
        self.tried = {item} if item is not None else set()
        self.reserve_seals = reserve_seals
        self.free = self.ready = 0
        self.second = False
        self.escape = None

    def _cast(self, f, code, side, target, role):
        self.move = f, code, side, target, role
        return motion_key(code, side, 0), _MOVES[role, code]

    def _use(self, f, code, count):
        self.wheel = _Seal(f, code, count, once=True)
        self.tried.add(code)
        return 0, "核对" + _ITEMS[code]

    def act(self, f, s, combat, motion, foes, pair):
        i = self.seat
        p = s["players"].get(i) or {}
        me, role = motion[35 + i], combat[35 + i]["role"]
        if self.wheel:
            if getattr(pair, "moving_start", False):
                # With the caster in front, a simultaneous second wheel
                # can delay the dragon until the incoming sword hits him.
                first = pair.team[0].wheel
                if i == 2 and first and first.sent is None:
                    return 0, "让普通孔明先确认道具"
                if self.wheel.sent is None and p.get("open_panel") == "items":
                    # A visible panel is already a valid observation. The
                    # wheel still checks the selected item and count before D.
                    self.wheel.retry = min(self.wheel.retry, f)
            code = self.wheel.code
            key = self.wheel.poll(f, s, i, p, me)
            if self.wheel.done:
                self.wheel = None
                self.free = f + 15
            return key, "核对" + _ITEMS[code]
        if not p or self.free > f:
            return 0, "等道具收招"
        if self.move:
            at, code, side, slot, who = self.move
            key = motion_key(code, side, f - at)
            if (key is not None and slot in foes and role == who
                    and me["mode"] not in (8, 9, 10, 11, 12)):
                return key, _MOVES[role, code]
            self.move = None
            self.ready = f + 3
        if s.get("pause_combat") or me["mode"] != 2 or me["vertical_offset"] or f < self.ready:
            return 0, "等落地或收招"
        if p.get("open_panel"):
            return C, "收起道具盘"

        def cost(slot):
            body = motion[slot]
            dx, dy, _, _ = _range(me, body)
            grounded = body["mode"] in (8, 9) and body["vertical_offset"] > -22
            priority = pair.turn and combat[slot]["role"] == 9
            return dx + 3 * dy + (155 if grounded else 0) - (80 if priority else 0)

        slot = min(foes, key=cost)
        foe = motion[slot]
        x, y, side, axis = _range(me, foe)
        # Do not walk into Cao Cao's grounded counter while he is within
        # one attack. The two partners have different starting ranges.
        if (len(foes) == 1 and combat[slot]["role"] == 22 and combat[slot]["hp"] <= 40
                and combat[36]["role"] == 29 and foe["mode"] in (2, 3)
                and not foe["vertical_offset"] and y <= 18):
            if role == 29 and x <= 155:
                return self._cast(f, "28B", side, slot, role)
            if role == 13 and x <= 165:
                return self._cast(f, "28A", side, slot, role)
        if role in (26, 29):
            reach, code = (105, "28B") if role == 29 else (153, "236B")
            if y > 16 or x > reach:
                return (axis if y > 7 else 0) | (side if x > reach else 0), "降将靠近首领"
            return self._cast(f, code, side, slot, role)

        gauge = p.get("gauge_full")
        stock = bag(p) or {}
        if (role == 5 and stock.get(XIAHOU_SEAL) and XIAHOU_SEAL not in self.tried
                and not getattr(self, "reserve_seals", False)):
            # Sun Quan can turn into the spear. When pinned to the lower edge,
            # Cao Cao can also close first. Let Zhao Yun begin refilling before
            # taking over the other wheel, unless Sun Quan is already airborne.
            sun = combat[slot]["role"] == 9
            low = min(me["world_y"], motion[37]["world_y"]) >= 205
            # If Cao Cao has already begun a strike underneath the airborne
            # spearman, open the other wheel before the two can be hit together.
            split = (sun and x < 270 and y <= 40 and foe["mode"] == 8
                     and motion[37]["world_x"] - me["world_x"] > 190
                     and motion[37]["vertical_offset"] < -22
                     and any(combat[k]["role"] == 22 and motion[k]["mode"] == 3
                             and _touching(motion[37], motion[k]) for k in foes))
            if (len(foes) == 2 and pair.charged and gauge == 0
                    and (split or (sun or low) and x <= 128 and y <= 50 and WATER in pair.team[1].tried
                         or sun and x <= 160 and y <= 32 and foe["mode"] == 8)):
                pair.cover = True
                return self._use(f, XIAHOU_SEAL, stock[XIAHOU_SEAL])
            if (len(foes) == 1 and (s["players"].get(2) or {}).get("gauge_full")
                    and x <= 128 and y <= 40):
                return self._use(f, XIAHOU_SEAL, stock[XIAHOU_SEAL])
        if (role == 13 and pair.charged and gauge == 0 and WATER not in self.tried
                and stock.get(WATER) == 1
                and not ((s.get("effects") or {}).get("artifact_counters") or {}).get(DRAGON)):
            # A wheel can get interrupted before D when landing on an attack.
            if (len(foes) == 2 and combat[slot]["role"] == 22 and foe["mode"] == 3
                    and _touching(me, foe) and combat[37]["hp"] > 8 and self.escape is None):
                self.escape = f
                return A | B, "先脱离曹操的攻击再补气"
            return self._use(f, WATER, 1)

        if (role == 13 and gauge == 0 and pair.cover and pair.drunk and pair.summoned
                and not getattr(self, "reserve_seals", False)):
            if CAO_REN_SEAL not in self.tried and stock.get(CAO_REN_SEAL) == 2:
                return self._use(f, CAO_REN_SEAL, 2)
            if (pair.cao_seen and not self.second and stock.get(CAO_REN_SEAL) == 1
                    and len(foes) == 1 and combat[slot]["role"] == 22
                    and (not pair.back or combat[slot]["hp"] > 128 or combat[37]["hp"] <= 8)):
                self.second = True
                return self._use(f, CAO_REN_SEAL, 1)

        z = foe["vertical_offset"]
        if role == 5 and gauge:
            if (gauge == 5 and x < 240 and y < 62 and z > -118
                    or x < 205 and y < 28 and foe["mode"] != 8):
                return self._cast(f, "46B", side, slot, role)
        if role == 13 and gauge:
            if gauge == 5 and x < 98 and y < 34 and z > -118:
                return self._cast(f, "28B", side, slot, role)
            if x <= (195 if len(foes) == 1 else 98) and y <= 34 and (foe["mode"] not in (8, 9) or z < -22):
                return self._cast(f, "28B" if x < 82 and y <= 22 else "82B", side, slot, role)
        # Once both recruits have actually left, save the last Cao Ren call
        # against a weakened Cao Cao. Judge A+B and its cost per hero.
        if (pair.back and gauge == 0 and len(foes) == 1 and combat[slot]["role"] == 22
                and combat[slot]["hp"] <= 128 and combat[36]["role"] == 5 and combat[37]["role"] == 13):
            if (foe["mode"] == 3 and x <= 158 and y <= 16 and motion[37]["mode"] == 2
                    and abs(motion[36]["world_x"] - motion[37]["world_x"]) <= 72
                    and combat[35 + i]["hp"] > 8 and (self.escape is None or f - self.escape > 100)):
                self.escape = f
                return A | B, "曹操近身起招，独立脱困"
            if role == 13 and stock.get(CAO_REN_SEAL) == 1 and x <= 90 and y <= 20:
                return self._cast(f, "236A", side, slot, role)
        reach = 102 if role == 13 else 85
        if x > reach or y > 16:
            if role == 5 and x <= 158 and y <= 17 and foe["mode"] in (1, 2, 3):
                return self._cast(f, "236A", side, slot, role)
            return (axis if y > 8 else 0) | (side if x > reach else 0), "对准最近可打的首领"
        if role == 13 and foe["mode"] in (8, 9):
            return self._cast(f, "236A", side, slot, role)
        self.ready = f + 6
        return side | A, "贴身普通攻击"


class TwinKings:
    """Spend the pair of artifacts only on a verified, live entrance."""

    def __init__(self):
        self.moving_start = False
        self.approach_sun = None
        self.last = self.first = self.seen = self.slots = None
        self.approach = 0
        self.turn = self.cover = self.drunk = self.summoned = self.charged = False
        self.cao_seen = self.back = False
        self.team = ()

    def _formation(self, combat):
        # Preserve the same recruit and the same surviving rulers, including
        # the brief blackout after one ruler's defeat.
        return tuple((k, a.get("role"), a.get("form"), bool(a.get("hp")))
                     for k in (*self.slots, 36, 37) for a in (combat.get(k, {}),))

    def quiet_frame(self, f, s, combat):
        """A team skill can blank both portraits for one sample in the same fight."""
        if hasattr(self, "bagua") and self.bagua.quiet_frame(f, s, combat):
            self.last = f
            return
        if hasattr(self, "dry") and self.dry.quiet_frame(f, s, combat):
            self.last = f
            return
        if (not self.team or not self.charged or self.last != f-1
                or getattr(self, "quiet", None) == f-1
                or s.get("chapter_signal") != 6 or s.get("phase_byte") != 8
                or s.get("section_signal") is not None or s.get("players") or not s.get("pause_combat")
                or s.get("transition") or s.get("prompt") or s.get("position_suspended")
                or any(member.wheel for member in self.team)):
            return
        if self._formation(combat) != getattr(self, "formation", None):
            return
        self.last = self.quiet = f
        for member in self.team:
            member.move = None

    @staticmethod
    def _inactive(s, c, m, k):
        actor, body = c.get(k, {}), m.get(k, {})
        if (actor.get("hp") and actor.get("role") == actor.get("form") == 56
                and positioned(body) and body["mode"] == 2 and not body["vertical_offset"]
                and not any(e.get("slot") == k-27 for e in
                            (*(s.get("enemies") or ()), *(s.get("edge_attacks") or ())))):
            return k, actor["hp"], body["world_x"], body["world_y"]

    def _reversed(self, s, c, m, rulers, first, f):
        """Kongming holds Azure Dragon. Approach and camera state decide when to open the wheels."""
        sun, cao = rulers
        a, b = s["players"][1], s["players"][2]
        advance = s.get("section_signal") == 8
        if (s.get("section_signal") not in (7, 8) or not first.get(XIAHOU_SEAL)
                or a.get("weapon_id_hint") not in _KONGMING or b.get("weapon_id_hint") != "0x0243"
                or any(p.get("gauge_full") != 0 or p.get("open_panel") or not p.get("panel_closed")
                       for p in (a, b))
                or any(m[k]["mode"] != 2 or m[k]["vertical_offset"] for k in (*rulers, 36, 37))
                or not 190 <= m[sun]["world_x"]-m[36]["world_x"] <= (320 if advance else 250)
                or not 160 <= m[cao]["world_x"]-m[37]["world_x"] <= (300 if advance else 260)
                or not 0 <= m[37]["world_x"]-m[36]["world_x"] <= (115 if advance else 42)
                or m[36]["world_y"] > 185 or abs(m[36]["world_y"]-m[37]["world_y"]) > 28):
            return
        # Unlike the far-spaced formation, both heroes are on the upper
        # lane, and the spear can be struck before its item menu closes.
        x = a.get("center_x")
        # Learn a stationary bridge remnant while the camera is still
        # panning. Never whitelist a new soldier partway through the fight.
        if type(x) is int and x < 360:
            self.bridge = {mark for k in range(28, 36) if (mark := self._inactive(s, c, m, k))
                           and mark[2] < m[36]["world_x"] - 150}
        if advance:
            # The screen can scroll over both standing rulers for a long
            # time. Wait for two consecutive steps towards the party.
            old = getattr(self, "approach_sun", None)
            sx = m[sun]["world_x"]
            steps = old[2] + 1 if old and old[0] == f-1 and 0 < old[1]-sx <= 10 else 0
            self.approach_sun = f, sx, steps
            if (steps < 2 or sx - m[36]["world_x"] > 280 or type(x) is not int
                    or not 220 <= x <= 396):
                return
            self.moving_start = True
        elif type(x) is not int or not 360 <= x <= 396:
            return
        self.swapped = True
        self.slots = {sun: 9, cao: 22}
        self.team = _Partner(1, f, DRAGON), _Partner(2, f, TIGER)

    def _start(self, f, s, c, m):
        rulers = _rulers(c, m)
        if (not rulers or not _pair(s, c, m) or s.get("pause_combat")
                or any(c[k]["hp"] != 704 for k in rulers)):
            return
        one, two = s["players"][1], s["players"][2]
        first, second = bag(one) or {}, bag(two) or {}
        if first.get(DRAGON) == second.get(TIGER) == 1 and not first.get(TIGER):
            self._reversed(s, c, m, rulers, first, f)
            return
        for i, weapons, item in ((1, _KONGMING, TIGER), (2, ("0x0243",), DRAGON)):
            p = s["players"][i]
            if (p.get("weapon_id_hint") not in weapons or p.get("open_panel")
                    or p.get("gauge_full") != 0 or (bag(p) or {}).get(item) != 1):
                return
        sun, cao = rulers
        x = m[sun]["world_x"]
        if (not 155 <= x - m[36]["world_x"] <= 350 or m[cao]["world_x"] <= m[37]["world_x"]
                or any(m[k]["mode"] not in (2, 8) for k in rulers)):
            self.seen, self.approach = None, 0
            return
        # Both combat slots may already carry full health throughout a long
        # entrance. Count only after they have landed in front of the party.
        if self.first is None:
            self.first = f
        if f - self.first > 170:
            return
        # The camera can move while the actors are already visible. Wait for
        # two samples of real movement by Sun Quan before opening either wheel.
        self.approach = self.approach + 1 if self.seen is not None and 0 < self.seen - x <= 10 else 0
        self.seen = x
        if self.approach < 2 or any(m[k]["mode"] != 2 for k in rulers):
            return "等孙权离开入场位置", 0, 0
        self.slots = {sun: 9, cao: 22}
        self.swapped = False
        self.team = _Partner(1, f, TIGER), _Partner(2, f, DRAGON)

    def poll(self, f, s, combat, motion):
        if not hasattr(self, "xiahou"):
            self.xiahou = XiahouKings()
        paired = self.xiahou.poll(f, s, combat, motion)
        if paired is not None:
            return paired
        # The sword pair can arrive a section earlier after the bear fight.
        if s.get("section_signal") in (5, 6):
            if not hasattr(self, "bagua"):
                self.bagua = BaguaKings()
            return self.bagua.poll(f, s, combat, motion)
        if (s.get("chapter") != 6 or s.get("chapter_signal") != 6 or s.get("phase_byte") != 8
                or s.get("section_signal") not in (7, 8, 9)
                or s.get("prompt") or s.get("transition") or not isinstance(s.get("players"), dict)
                or any(combat.get(k, {}).get("hp") for k in (38, 39))):
            return
        if self.last is not None and self.last != f - 1:
            self.__init__()
        self.last = f
        if not self.team:
            if not hasattr(self, "dry"):
                self.dry = SealKings()
            dry = self.dry.poll(f, s, combat, motion)
            if dry is not None:
                return dry
            if not hasattr(self, "tiger"):
                self.tiger = TigerKings()
            assisted = self.tiger.poll(f, s, combat, motion)
            if assisted is not None:
                return assisted
            if not hasattr(self, "bagua"):
                self.bagua = BaguaKings()
            control = self.bagua.poll(f, s, combat, motion)
            if control is not None:
                return control
            waiting = self._start(f, s, combat, motion)
            if not self.team:
                return waiting
            self.weapon = s["players"][1]["weapon_id_hint"]
        # The portraits can blink when an item or a recruit enters play.
        # Combat slots must still identify the two original heroes independently.
        held = getattr(self, "weapon", "0x024D")
        for i, role, hero, gear in ((1, 5, 5, held), (2, 13, 11, "0x0243")):
            body = combat.get(i + 35, {})
            p = (s.get("players") or {}).get(i) or {}
            ally = (i == 1 and XIAHOU_SEAL in self.team[0].tried and body.get("role") == 29
                    or i == 2 and CAO_REN_SEAL in self.team[1].tried and body.get("role") == 26)
            if (not body.get("hp") or body.get("form") != role or not (ally or body.get("role") == role)
                    or not positioned(motion.get(i + 35, {})) or p.get("character_id") not in (None, hero)
                    or p.get("weapon_id_hint") not in (None, gear)):
                self.team = ()
                return
        foes = []
        for k in range(28, 36):
            actor = combat.get(k, {})
            if not actor.get("hp") or actor.get("role") == 44:
                continue
            if (getattr(self, "swapped", False) and self._inactive(s, combat, motion, k)
                    in getattr(self, "bridge", ())):
                continue
            if (k not in self.slots or actor.get("role") != self.slots[k] or actor.get("form") != self.slots[k]
                    or not positioned(motion.get(k, {}))):
                self.team = ()
                return
            foes.append(k)
        if not foes:
            self.team = ()
            return
        # Knocking out one ruler briefly suspends the camera. Do not lose the
        # confirmed use of the dragon artifact while the other is still alive.
        self.formation = self._formation(combat)
        if s.get("position_suspended"):
            for partner in self.team:
                partner.move = partner.wheel = None
            return "等最后一位首领恢复行动", 0, 0
        self._observe(s, combat, motion, foes)
        one, two = (partner.act(f, s, combat, motion, foes, self) for partner in self.team)
        return one[1] + " / " + two[1], one[0], two[0]

    def _observe(self, s, c, m, foes):
        one, two = (s["players"].get(i) or {} for i in (1, 2))
        first, second = bag(one), bag(two)
        source, partner = (DRAGON, TIGER) if getattr(self, "swapped", False) else (TIGER, DRAGON)
        if (first and second and source not in first and partner not in second
                and one.get("gauge_full") == two.get("gauge_full") == 5
                and ((s.get("effects") or {}).get("artifact_counters") or {}).get(DRAGON)):
            self.charged = True
        # When both rulers turn on the spearman, give him cover against the
        # one within spear reach. Keep the focus as he leaves the pincer.
        if not self.turn and len(foes) == 2 and two.get("gauge_full") == 5:
            sun, cao = (m[k] for k in self.slots)
            x, y, _, _ = _range(m[37], sun)
            self.turn = (x <= 98 and y <= 46 and sun["mode"] == cao["mode"] == m[37]["mode"] == 2
                         and (sun["world_x"] - m[37]["world_x"]) * (cao["world_x"] - m[37]["world_x"]) < 0)
        if (WATER in self.team[1].tried and second and WATER not in second and two.get("gauge_full") == 5):
            self.drunk = True
        if c[36]["role"] == 29 and first and first.get(XIAHOU_SEAL) == 0:
            self.summoned = True
        if c[37]["role"] == 26 and second and second.get(CAO_REN_SEAL) == 1:
            self.cao_seen = True
        if (self.summoned and self.cao_seen and second and second.get(CAO_REN_SEAL) == 1
                and c[36]["role"] == 5 and c[37]["role"] == 13):
            self.back = True
