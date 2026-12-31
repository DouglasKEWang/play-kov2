"""Short evasive options selected from the current solo battle, never a frame log."""
from pathlib import Path
import json

if __package__:
    from . import reactions, weapon_data
    from .live_moves import STYLES, motion_key
    from .solo_duel import WAVES
    from .solo_mount import ally, ALLIES
    from .solo_reserve import banking
    from .solo_redblade import lamp_window, held as red_sword
    from .solo_yiling import archer_target
    from .pgm import A, B, C, UP, DOWN, LEFT, RIGHT
else:
    import reactions, weapon_data
    from live_moves import STYLES, motion_key
    from solo_duel import WAVES
    from solo_mount import ally, ALLIES
    from solo_reserve import banking
    from solo_redblade import lamp_window, held as red_sword
    from solo_yiling import archer_target
    from pgm import A, B, C, UP, DOWN, LEFT, RIGHT


WAVE = {role: command for role, (command, _) in WAVES.items()}
VOLLEY, PURSUIT = "随人箭连射", "平射接追魂劈"
ARCHERY = {VOLLEY, PURSUIT}
CRANE = {9: "天灯阵", 20: "霸王咆哮"}
STORM, FOLLOW = "走位引雷", "引雷后下移"
LIGHTNING = {STORM, FOLLOW}
LEAP_IN, LEAP_OUT, TUCK = "二跳向前", "二跳后撤", "站定前移"
DIAO_EVASION = {LEAP_IN, LEAP_OUT, TUCK}
MOVES = {"上切", "下切", "前挡", "后挡", "近挡", "左挡", "右挡", "抢攻", "挑击", "截击", "破围",
         "退让", "绕背", "前跳", "原地跳", "上攻", "下攻", "稳住", "反打", "右攻", "左攻",
         "下行", "上行", "左行", "右行", "右下", "右上", "左下", "左上", "闪身", "首领技",
         "落地后挡", "迎面截击", "展翅前跳"} | LIGHTNING | ARCHERY | set(CRANE.values()) | DIAO_EVASION


# A jump followed by A is an attack too. Allow plain movement, block and
# an unarmed evasive jump while the fourth flame resolves.
EVASIVE = {"上切", "下切", "前挡", "后挡", "近挡", "左挡", "右挡", "落地后挡", "稳住",
           "退让", "绕背", "上行", "下行", "左行", "右行", "右下", "右上", "左下", "左上", "闪身"} | DIAO_EVASION


BASE = 15
WITH_POSE = 18
HANDS = (None, *weapon_data.IDS.values(), *(name for name, _ in ALLIES.values()))


def threats(c, m, me, state=None, *, pose=False):
    # After the crane fight the mage remains parked near the right edge with
    # a full bar. His slot is neither a combat target nor a crowd member.
    finale = bool(state and state.get("chapter_signal") == 6 and state.get("phase_byte") == 8)
    foes = []
    for i in range(28, 36):
        a = c.get(i, {})
        if not a.get("hp") or (finale and a.get("role") == 44):
            continue
        other = m.get(i, {})
        if (type(other.get("world_x")) is not int or type(other.get("world_y")) is not int
                or type(other.get("mode")) is not int or type(a.get("role")) is not int):
            continue
        dx, dy = other["world_x"]-me["world_x"], other["world_y"]-me["world_y"]
        if abs(dx) <= 490 and abs(dy) <= 210:
            row = (abs(dx)+abs(dy)*3, dx, dy, a["role"], other["mode"], a["hp"])
            if pose:
                row += (other.get("vertical_offset"), other.get("attack_group"))
            foes.append(row)
    empty = (0, 0, 0, -1, 0, 0)
    if pose:
        return min(foes, key=lambda row: row[:6], default=empty+(None, None)), len(foes)
    return min(foes, default=empty), len(foes)


def landed(c, m, nearest):
    """A falling opponent can share all other observations with a grounded one."""
    _, dx, dy, role, mode, hp = nearest
    if not hp or role < 0:
        return False
    x, y = m[36]["world_x"]+dx, m[36]["world_y"]+dy
    matched = False
    for i in range(28, 36):
        actor, body = c.get(i, {}), m.get(i, {})
        if ((actor.get("role"), actor.get("hp"), body.get("mode"),
             body.get("world_x"), body.get("world_y")) == (role, hp, mode, x, y)):
            if body.get("vertical_offset") != 0:
                return False
            matched = True
    return matched


def observed(s, c, m, *, pose=False):
    """Equipment, our feet, and nearest opponent. No clock or hidden RNG state."""
    p = s.get("players", {}).get(1) or {}
    a, me = c.get(36, {}), m.get(36, {})
    role = a.get("role")
    helper = ally(s, a)
    if (not s.get("chapter") or s.get("prompt") or s.get("position_suspended")
            or s.get("transition") or p.get("open_panel") or (p.get("form_hint") and not helper)
            or s.get("horse_race") or not a.get("hp")
            or (not helper and (role != a.get("form") or role not in STYLES
                                or reactions.identified_players(s).get(1, (None, None))[1] != role))
            or type((s.get("camera") or {}).get("x")) is not int
            or me.get("mode") != 2 or me.get("vertical_offset") != 0
            or type(me.get("world_x")) is not int or type(me.get("world_y")) is not int
            or (s.get("dam") or {}).get("flash_level")):
        return
    nearest, total = threats(c, m, me, s, pose=pose)
    fields = (s.get("chapter_signal") or s["chapter"], s.get("phase_byte"), s.get("section_signal"),
              me["world_x"], me["world_y"], a["hp"], p.get("gauge_full"), p.get("lives_with_current"),
              ALLIES[helper][0] if helper else p.get("weapon_id_hint"), total, *nearest[1:6])
    if not pose:
        return fields
    # The game may turn in place or leave the ground without moving the feet.
    left = reactions.face_left(s, p) if s.get("sprites") else None
    heading = 0 if left is None else (-1 if left else 1)
    return fields + (heading, *nearest[6:])


def _spike_lane(s):
    """A moving row of floor spikes still threatens an otherwise empty tomb."""
    if (s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal")) != (6, 2, 5):
        return False
    phases = {(4, 0x79EE42), (23, 0x79EE4A), (60, 0x79EE65), (115, 0x79EEA5),
              (112, 0x79EF1C), (110, 0x79EF90), (94, 0x79F002)}
    columns = {x for x, y, w, h, pal, _, shape in s.get("sprites", ())
               if (w, pal) == (16, 20) and -16 < x < 448 and y < 224 and y+h > 0
               and (h, shape) in phases}
    return len(columns) >= 2


def direct_window(role, sample):
    """Is the nearest fighter a grounded officer lined up for the opening?

    A long-range technique may still land from outside this window. Count
    the decision separately from meter changes and damage attribution.
    """
    if role not in STYLES or not sample or len(sample) != WITH_POSE:
        return False
    dx, dy, enemy, mode, hp, facing, height = sample[10:17]
    return bool((enemy == 9 or enemy in range(21, 47)) and hp and height == 0
                and mode in (2, 3, 6, 8) and abs(dy) <= 14
                and 12 <= dx * facing <= STYLES[role].boss_range)


def storm_tap(k):
    """Approach the rear strip from a measured edge, never from a room timer."""
    if (not k or len(k) != WITH_POSE or k[:2] != (6, 2) or k[12] != 44 or k[14] <= 1
            or k[13] not in (2, 3) or type(k[16]) is not int or not -110 <= k[16] <= -35
            or abs(k[10]) > 185 or abs(k[11]) > 38):
        return
    x, y = k[3:5]
    if 1348 <= x <= 1477 and 174 <= y <= 176:
        return UP
    if 152 <= y <= 173:
        if 1478 <= x <= 1482:
            return LEFT
        if 1345 <= x <= 1347:
            return RIGHT


def option(name, age, face, role):
    """Maximum duration in frames. Let the general pilot resume between options."""
    back = RIGHT if face == LEFT else LEFT
    if name in DIAO_EVASION:
        if role not in (6, 17) or face not in (LEFT, RIGHT) or not 0 <= age < 30:
            return
        if name == TUCK:
            return (0 if age < 5 else face | B) if age < 8 else None
        if age == 29:
            return face if name == LEAP_IN else back
        return B if 5 <= age < 8 or age == 28 else 0
    if name in ARCHERY:
        if role != 14 or face not in (LEFT, RIGHT) or not 0 <= age < 31:
            return
        if name == VOLLEY:
            return face | A if age % 4 < 2 else 0
        if age < 4:
            return A if age < 2 else 0
        return motion_key("236A", face, (age-4) % 9)
    if name in LIGHTNING:
        if role not in STYLES or face not in (LEFT, RIGHT, UP) or not 0 <= age < (23 if name == FOLLOW else 14):
            return
        if age == 0:
            return face
        return DOWN if name == FOLLOW and age >= 7 else 0
    if name in CRANE.values():
        return motion_key("28B", face, age) if name == CRANE.get(role) else None
    if name == "展翅前跳":
        name = "前跳"
    if name == "迎面截击":
        name = "截击"
    if name in ("挑击", "破围", "首领技", "截击"):
        if role == 42:
            move = "28A" if name == "截击" else "28B"
        elif role in ALLIES:
            move = "236B" if name == "截击" else "28B"
        else:
            move = {"挑击": "28A", "破围": WAVE[role], "首领技": STYLES[role].boss,
                    "截击": STYLES[role].finish}[name]
        return motion_key(move, face, age)
    if name in ("原地跳", "前跳", "闪身"):
        if age < 3:
            return 0
        if age < 7:
            return B | (face if name != "原地跳" else 0)
        if age < 24:
            return face if name == "闪身" else (A if age in (15,16) else 0)
        return
    if name == "落地后挡":
        name = "后挡"
    if name in ("前挡", "后挡", "近挡", "左挡", "右挡"):
        if age < (11 if name == "近挡" else 23):
            return C | {"左挡": LEFT, "右挡": RIGHT, "后挡": back}.get(name, face)
        return
    if name in ("抢攻", "反打", "上攻", "下攻", "左攻", "右攻"):
        if age >= 23:
            return
        side = {"左攻": LEFT, "右攻": RIGHT, "反打": back}.get(name, face)
        if name in ("上攻", "下攻") and age < 9:
            return UP if name == "上攻" else DOWN
        return side if age % 8 < 3 else A if age % 8 < 6 else 0
    if name not in MOVES:
        raise ValueError("未识别的防守动作")
    if age < (14 if name in ("上切", "下切", "稳住") else 29):
        return {"上切": UP, "下切": DOWN, "退让": back, "绕背": face, "稳住": 0,
                "上行": UP, "下行": DOWN, "左行": LEFT, "右行": RIGHT,
                "右下": RIGHT|DOWN, "右上": RIGHT|UP, "左下": LEFT|DOWN, "左上": LEFT|UP}[name]


class Counsel:
    """Sparse, per-character choices learned by comparing local practice branches."""
    def __init__(self, mode="N", *, enable=True):
        self.mode = mode
        self.enable = enable
        self.lookup = {}
        self.owner = self.last = self.current = None
        self.uses = 0
        self.cast_choices = dict(aligned=0, other=0)
        self.edge_step = True
        self.training = False
        # Older tables used every nearby slot to define their lookup keys.
        self.room_slots = None
        self.repeat = None
        self.sample = self.picked = None

    def read(self, role):
        self.owner = role
        self.lookup = {}
        path = Path(__file__).resolve().parents[2]/"assets"/"solo"/f"{self.mode}-{role}.json"
        self.edge_step = True
        self.room_slots = None
        try:
            data = json.loads(path.read_text("utf-8"))
        except FileNotFoundError:
            return None
        except (OSError, ValueError, RecursionError):
            raise ValueError("单人实战选择表无法读取，请检查安装内容") from None
        if not isinstance(data, dict) or not isinstance(data.get("choices"), list):
            raise ValueError("单人实战选择表格式无效")
        if data.get("edge") not in (None, "left"):
            raise ValueError("无法识别下沿脱困方式")
        # A profile is validated with one movement policy. For an older
        # one without an edge option, keep the original straight return.
        self.edge_step = data.get("edge") == "left"
        if data.get("contacts") not in (None, "room"):
            raise ValueError("无法识别单人敌人筛选方式")
        self.room_slots = {} if data.get("contacts") == "room" else None
        if (data.get("mode") != self.mode or type(data.get("role")) is not int
                or data["role"] != role):
            raise ValueError("单人实战选择的模式或武将不符")
        width = None
        for row in data["choices"]:
            if (not isinstance(row, list) or len(row) not in (BASE+1, WITH_POSE+1)
                    or width not in (None, len(row))
                    or any(type(v) is not int for v in row[:8]+row[9:BASE]) or row[8] not in HANDS
                    or (len(row) == WITH_POSE+1 and (type(row[15]) is not int or row[15] not in (-1, 0, 1)
                        or any(v is not None and type(v) is not int for v in row[16:18])))
                    or not isinstance(row[-1], str) or row[-1] not in MOVES):
                raise ValueError("单人实战选择无效")
            width = len(row)
            observed_state = tuple(row[:-1])
            if observed_state in self.lookup:
                raise ValueError("同一局面不能有两种实战选择")
            self.lookup[observed_state] = row[-1]
        return len(self.lookup)

    def _actors(self, s, c, m, *, update=False, deck=None):
        """Ignore an unchanged, unrendered opponent left over from another room.

        A new soldier can be outside the display while approaching. Keep that
        soldier until evidence of a room change, and restore a slot as soon
        as its body moves, its status changes or it is actually drawn again.
        """
        previous = deck if deck is not None else getattr(self, "room_slots", None)
        room = s.get("chapter_signal"), s.get("phase_byte")
        if (previous is None or room[0] not in range(1, 8) or type(room[1]) is not int
                or s.get("transition") or s.get("position_suspended")):
            return c
        drawn = {27+e["slot"] for e in s.get("enemies", ()) if e.get("slot") in range(1, 9)}
        stale = set()
        current = {}
        for i in range(28, 36):
            actor, pos = c.get(i, {}), m.get(i, {})
            if not actor.get("hp") or not pos:
                continue
            stamp = (actor.get("role"), actor["hp"], pos.get("world_x"), pos.get("world_y"),
                     pos.get("mode"), pos.get("vertical_offset"), pos.get("attack_group"))
            old_room, old_stamp, expired = previous.get(i, (None, None, False))
            hidden = i not in drawn and stamp == old_stamp and (old_room != room or expired)
            if hidden:
                stale.add(i)
            current[i] = room, stamp, hidden
        if deck is not None:
            deck.clear()
            deck.update(current)
        elif update:
            self.room_slots = current
        return {i: a for i, a in c.items() if i not in stale} if stale else c

    def sword_actors(self, s, c, m):
        # Legacy choices count every slot. For the cabin only, watch which
        # bodies really cross decks without changing any combat lookup key.
        if getattr(self, "room_slots", None) is not None:
            return self._actors(s, c, m)
        # A blank HUD during boarding does not invalidate observed deck contacts.
        if (not s.get("players") and s.get("chapter_signal") == 4
                and s.get("phase_byte") in (2, 3, 5, 18)):
            return c
        if (s.get("chapter_signal") != 4 or s.get("phase_byte") not in (2, 3, 5, 18)
                or set(s.get("players") or {}) != {1} or c.get(36, {}).get("role") not in (5, 16)):
            self.deck_slots = {}
            return c
        if not hasattr(self, "deck_slots"):
            self.deck_slots = {}
        return self._actors(s, c, m, deck=self.deck_slots)

    def xinye_actors(self, s, c, m):
        # A soldier left on the street can occupy the same slot throughout
        # several waves upstream. Never drop an arriving or drawn enemy.
        if s.get("chapter_signal") == 2 and set(s.get("players") or {}) == {1}:
            player = c.get(36, {})
            room = s.get("phase_byte")
            if (player.get("role") == player.get("form") in (3, 14)
                    and (room == 7 or (room == 3 and s.get("section_signal") == 3))):
                return self._actors(s, c, m)
        return c

    def slope_actors(self, f, s, c, m):
        """A stale off-screen guard can mask the exit on the north cliff."""
        pos, camera = m.get(36) or {}, s.get("camera") or {}
        x, y, cam = pos.get("world_x"), pos.get("world_y"), camera.get("x")
        if ((s.get("chapter_signal"), s.get("phase_byte")) != (5, 1)
                or s.get("section_signal") not in (4, 5, 6)
                or set(s.get("players") or {}) != {1} or s.get("transition") or s.get("boss")
                or s.get("position_suspended") or s.get("prompt")
                or not all(type(v) is int for v in (x, y, cam)) or not 790 <= x < 930):
            self.cliff = None
            return c
        last, start, foot, climb = getattr(self, "cliff", None) or (None, f, None, False)
        # A section can change just as the player clears the lip. Once
        # above it, leave the new room to normal movement. A hero still
        # blocked below it must be able to continue climbing.
        section = s["section_signal"]
        crossed = getattr(self, "cliff_section", section) != section
        self.cliff_section = section
        if last != f-1 or (crossed and y <= 105):
            climb = False
            foot = None
        if not climb:
            if x-cam < 410 or x > 840 or y <= 105 or pos.get("mode") != 2 or pos.get("vertical_offset"):
                self.cliff = None
                return c
            if foot != (x, y, cam):
                start = f
            climb = f-start >= 12
        self.cliff = f, start, (x, y, cam), climb
        # Re-evaluate on every step. A new arrival or a soldier that moves,
        # gets drawn or changes state must still be handled by the route.
        return self._actors(s, c, m) if climb else c

    def ship_actors(self, s, c, m):
        # Record the ferry before boarding, but never filter that battle.
        if (getattr(self, "room_slots", None) is None and s.get("chapter_signal") == 4
                and s.get("phase_byte") == 1 and set(s.get("players") or {}) == {1}
                and c.get(36, {}).get("role") in (5, 16)):
            if not hasattr(self, "deck_slots"):
                self.deck_slots = {}
            self._actors(s, c, m, deck=self.deck_slots)
        # Sailors from the previous room can retain positive HP while
        # the countdown runs in the five-chest room or the empty cabin.
        if (s.get("chapter_signal") == 4 and s.get("phase_byte") in (5, 9, 18)
                and set(s.get("players") or {}) == {1}):
            return self._actors(s, c, m)
        return c

    def watch_crane(self, f, s, c, m):
        """A known close-up suppresses inputs, not continuity of the room observation."""
        if self.last == f-1:
            self._actors(s, c, m, update=True)
            self.last = f

    def _sword_contacts(self, s, c, m, *, observe, remnants):
        """For old tables, confirm continuity on the way to the next room.

        Do not remove actors from the observations used for combat lookups.
        Only a previously seen, motionless, undrawn slot of a known type
        may be ignored by the specified exit or target check.
        """
        team = s.get("players") or {}
        if not team or self.mode != "N" or getattr(self, "room_slots", None) is not None:
            return c
        hero, p = c.get(36, {}), team.get(1) or {}
        role, chapter = hero.get("role"), s.get("chapter_signal")
        if (set(team) != {1} or role not in (5, 16) or hero.get("form") != role
                or p.get("character_id") != (5 if role == 5 else 14)
                or p.get("weapon_id_hint") not in (None, "0x0262")):
            self.sword_contacts = None
            return c
        if chapter == 6:
            confirmed = red_sword(s, p, hero)
        else:
            confirmed = (hero.get("hp") and p.get("lives_with_current") and not p.get("form_hint")
                         and p.get("weapon_id_hint") == "0x0262")
            if not confirmed:
                return c
        previous = getattr(self, "sword_contacts", None)
        if previous is None or previous[:2] != (chapter, role):
            if not observe or not confirmed:
                return c
            self.sword_contacts = previous = chapter, role, {}
        present = self._actors(s, c, m, deck=previous[2])
        if observe or not confirmed or present is c:
            return c
        kept = {i: a for i, a in c.items() if i in present or a.get("role") not in remnants}
        return kept if len(kept) != len(c) else c

    def _sword_bank(self, s, c, m):
        phase = s.get("phase_byte")
        if s.get("chapter_signal") != 6 or phase not in (4, 2, 8):
            return c
        return self._sword_contacts(s, c, m, observe=phase == 4, remnants=(48, 56, 59))

    def stair_actors(self, s, c, m):
        phase = s.get("phase_byte")
        if getattr(self, "room_slots", None) is not None:
            return self._actors(s, c, m) if phase == 3 else c
        if s.get("chapter_signal") != 7 or phase not in (1, 2, 3):
            return c
        return self._sword_contacts(s, c, m, observe=phase != 3, remnants=(56, 70))

    def crane_actors(self, s, c, m):
        # A raft soldier can retain HP and look close to the fight on
        # the far bank. Never hide a wooden puppet or the crane itself.
        if ((s.get("chapter_signal"), s.get("phase_byte")) != (6, 2)
                or set(s.get("players") or {}) != {1}):
            return c
        if getattr(self, "room_slots", None) is None:
            return self._sword_bank(s, c, m)
        present = self._actors(s, c, m)
        if present is c:
            return c
        player, hero = s["players"].get(1) or {}, c.get(36) or {}
        hp = (s.get("boss") or {}).get("hp_pixels")
        # Only the tested, close-range fire finish needs to disregard a
        # third raft slot. Earlier ranged casts retain their own guards.
        red = (type(hp) is int and 1 < hp <= 250 and player.get("character_id") == 14
               and player.get("weapon_id_hint") == "0x0262"
               and hero.get("role") == hero.get("form") == 16 and (s.get("boss") or {}).get("name") == "左慈")
        return {i: unit for i, unit in c.items()
                if i in present or (unit.get("role") not in (48, 59)
                                    and not (red and unit.get("role") == 56
                                             and (m.get(i) or {}).get("mode") == 8))}

    def bank_actors(self, s, c, m):
        """Check the whole last bank before chasing bears or opening the bag."""
        if (s.get("chapter_signal"), s.get("phase_byte")) == (6, 8):
            if getattr(self, "room_slots", None) is None:
                return self._sword_bank(s, c, m)
            return self._actors(s, c, m)
        return c

    def river_actors(self, s, c, m):
        if s.get("phase_byte") == 4:
            self._sword_bank(s, c, m)
            return c
        # A last soldier from the raft can outlive multiple room changes
        # in an unused slot. The bear is still identifiable by its shoulders.
        player = (s.get("players") or {}).get(1) or {}
        edge = (s.get("section_signal") == 9 and player.get("character_id") == 14
                and player.get("weapon_id_hint") == "0x0262" and s.get("edge_attacks"))
        if ((s.get("chapter_signal"), s.get("phase_byte")) == (6, 8)
                and (s.get("section_signal") == 8 or edge)
                and not s.get("enemies") and 1 <= (s.get("timer_hint") or 0) <= 14):
            return self.bank_actors(s, c, m)
        return c

    def room_aware(self):
        return getattr(self, "room_slots", None) is not None or not self.lookup

    def situation(self, s, c, m):
        # Every file uses one layout. New comparisons include posture, while
        # the initial four tables use explicit turn and landing checks.
        return self._key(s, self._actors(s, c, m), m)

    def _key(self, s, c, m):
        first = next(iter(self.lookup), None)
        return observed(s, c, m, pose=self.training if first is None else len(first) == WITH_POSE)

    def _aim(self, name, side, age, s, c, m):
        """Do not carry a volley across a turn, a retreat or a change of target."""
        slot = archer_target(s, c)
        if slot is None or s.get("pause_combat") or not s.get("sprites"):
            return False
        p, me, target = s["players"][1], m.get(36, {}), m.get(slot, {})
        cx = (s.get("camera") or {}).get("x")
        if (not p.get("panel_closed") or p.get("open_panel")
                or reactions.face_left(s, p) != (side == LEFT)
                or target.get("mode") not in (2, 3, 6, 8) or type(cx) is not int
                or not all(type(a.get(k)) is int for a in (me, target)
                           for k in ("world_x", "world_y", "vertical_offset"))):
            return False
        dx = (target["world_x"]-me["world_x"])*(-1 if side == LEFT else 1)
        dy = abs(target["world_y"]-me["world_y"])
        if not -16 <= target["world_x"]-cx <= 465 or dx <= 0 or dy > 18:
            return False
        hp = c[slot]["hp"]
        if not age:
            nearest = threats(c, m, me, s)[0]
            if (target["vertical_offset"] or target["mode"] == 8 or dy > 14
                    or dx > (175 if name == PURSUIT else 335)
                    or nearest[1:] != (target["world_x"]-me["world_x"], target["world_y"]-me["world_y"],
                                       39, target["mode"], hp)):
                return False
            self.aim = slot, hp
            return True
        previous, start = getattr(self, "aim", (None, None))
        # Never try the next slash if the opening failed to lower this officer's bar.
        return previous == slot and (name != PURSUIT or age < 13 or hp < start)

    def _choice(self, f, meal):
        name = self.lookup.get(self.sample)
        if (name or self.training or not self.sample or self.mode != "N" or self.owner != 16
                or not meal or not meal.receipt):
            return name
        # The same intercept works after the bun. Compare only decisions
        # tested with the full heal, leaving the live sample and interrupt
        # checks on actual HP, including during the Cao Ren transformation.
        when, seat, before, after = meal.receipt
        k = self.sample
        if (when >= f or seat != 1 or after-before != 34 or meal.expected != (1, 16, after)
                or k[0] != 6 or k[7] != 1 or not 0 < k[5] <= after or k[8] not in ("0x0262", "曹仁")
                or not (k[1] == 2 and k[2] in (7, 8, 9) or k[1] == 8 and k[2] in (9, 10, 11))):
            return
        hp_before_bonus = k[5] - (after-before)
        return self.lookup.get(k[:5] + (hp_before_bonus,) + k[6:])

    def decide(self, f, s, c, m, *, hold_fire=False, meal=None):
        self.sample = self.picked = None
        if not self.enable:
            return
        ident = reactions.identified_players(s).get(1)
        role = (ident or (None, None))[1]
        if role is not None and self.owner != role:
            self.read(role)
            self.current = None
        if self.last != f-1:
            self.current = None
            if getattr(self, "room_slots", None):
                self.room_slots = {}
        self.last = f
        if not self.training and not self.lookup:
            return
        c = self._actors(s, c, m, update=True)
        p = (s.get("players") or {}).get(1) or {}
        a = c.get(36, {})
        scene = (s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal"))
        if hold_fire and self.current and self.current[0] not in EVASIVE:
            self.current = None
        if self.current:
            name, start, place, side, hp, bars, stock = self.current
            body = ally(s, a) or (a.get("role") if not p.get("form_hint") else None)
            if (place == scene and role == self.owner == a.get("form")
                    and body == getattr(self, "body", role)
                    and hp == a.get("hp") and stock == p.get("lives_with_current")
                    and not s.get("transition") and not s.get("position_suspended")
                    and not s.get("prompt") and not p.get("open_panel")
                    and not (s.get("dam") or {}).get("flash_level")
                    and (name not in ARCHERY or self._aim(name, side, f-start, s, c, m))
                    and (name not in LIGHTNING or self._storm(s, c, m, name))
                    and (name not in ("破围", "首领技", *CRANE.values()) or bars == p.get("gauge_full"))):
                if name in DIAO_EVASION:
                    key = self._evasion(name, f-start, side, body, bars, s, p, m)
                else:
                    key = option(name, f-start, side, body)
                if key is not None:
                    return key, name
            self.current = None
        self.sample = self._key(s, c, m)
        name = self._choice(f, meal)
        if name and (not hold_fire or name in EVASIVE):
            # Guard/attack cycles can also revisit several adjacent marks.
            # Check displacement from the first mark, not the last step.
            # Leave a longer grace period than the identical-mark guard.
            idle = getattr(self, "idle_area", None)
            self.idle_area = None
            if not (self.sample[9] or s.get("enemies") or s.get("edge_attacks")):
                anchor, since = self.sample, f
                if idle and 0 < f-idle[2] <= 90:
                    old = idle[0]
                    if (old[:3] == self.sample[:3] and old[5:15] == self.sample[5:15]
                            and abs(old[3]-self.sample[3]) <= 16 and abs(old[4]-self.sample[4]) <= 8):
                        anchor, since = old, idle[1]
                        # Do not force a walk into a spike row just because
                        # the last enemy left. Allow one more bounded interval.
                        if f-since >= 900 and (f-since >= 1800 or not _spike_lane(s)):
                            self.idle_area = idle
                            return
                self.idle_area = anchor, since, f
            # A sidestep can alternate with another choice, e.g. guard at a
            # wall, walk back, sidestep into the same spot. Keep a short
            # history of the actual lateral starts, even across a guard.
            if name in ("上切", "下切", "上行", "下行"):
                cuts = {k: v for k, v in getattr(self, "cuts", {}).items()
                        if 0 < f-v[1] <= 90}
                stamp = (self.sample, name)
                since, _, visits = cuts.get(stamp, (f, f, 0))
                self.cuts = cuts
                if visits >= 8 and f-since >= 270:
                    return
                cuts[stamp] = since, f, visits+1
            # Returning from a jump to the same mark can rediscover a stale
            # foe outside the room. Yield to navigation when the exit flashes.
            previous = getattr(self, "repeat", None)
            if previous and previous[0] == self.sample and 0 < f-previous[2] <= 90:
                _, first, last, count = previous
                exit_hand = (count >= 3 and not s.get("enemies") and
                             any((w, h, pal, shape) == (80, 28, 7, 0x5682B5)
                                 for _, _, w, h, pal, _, shape in s.get("sprites", ())))
                if exit_hand or f-first >= 720:
                    return
            else:
                first, count = f, 0
            answer = self.begin(name, f, s, c, m)
            if answer is not None:
                self.repeat = self.sample, first, f, count+1
            return answer

    def _crane_jump(self, f, s):
        # Same position, HP and height during a long hover. Count the
        # visible transitions into spread wings, never repeated video frames.
        k = self.sample
        if (not k or len(k) != WITH_POSE or k[:2] != (6, 2)
                or k[12:14] != (44, 3) or k[16] != -85):
            return False
        boss = s.get("boss") or {}
        slot = boss.get("slot")
        if (boss.get("name") != "左慈" or slot not in range(1, 9)
                or boss.get("hp_pixels") != k[14]):
            return False
        shape = next((e.get("shape") for e in s.get("enemies", ())
                      if e.get("slot") == slot and e.get("is_boss") and e.get("palette") == 13), None)
        if shape not in (0x455833, 0x455DEF, 0x4563BD, 0x456A97):
            return False
        last, old, prior, n = getattr(self, "wings", (None, None, None, 0))
        if last != f-1 or k != old:
            prior, n = None, 0
        spread = prior == 0x455DEF and shape == 0x4563BD
        n += int(spread)
        self.wings = f, k, shape, n
        return spread and n == 3

    def _storm(self, s, c, m, name, *, start=False):
        """One directional tap in a confirmed crane pass. Other damage interrupts the wait."""
        p = (s.get("players") or {}).get(1) or {}
        boss = s.get("boss") or {}
        slot = boss.get("slot")
        if ((s.get("chapter_signal"), s.get("phase_byte")) != (6, 2)
                or set(s.get("players") or {}) != {1} or boss.get("name") != "左慈"
                or type(slot) is not int or not 1 <= slot <= 8 or s.get("pause_combat")
                or not p.get("position_valid") or p.get("open_panel") or p.get("form_hint")):
            return False
        target, flight = c.get(slot+27, {}), m.get(slot+27, {})
        hp = target.get("hp")
        if (target.get("role") != 44 or type(hp) is not int or hp <= 1
                or hp != boss.get("hp_pixels") or flight.get("mode") not in (2, 3)
                or type(flight.get("vertical_offset")) is not int
                or not -110 <= flight["vertical_offset"] <= -35):
            return False
        if not start:
            if getattr(self, "storm_target", None) != (slot, hp):
                return False
            if name == FOLLOW:
                y, target = m.get(36, {}).get("world_y"), flight.get("world_y")
                if type(y) is not int or type(target) is not int or y > target+4:
                    return False
            return True
        k = self.sample
        if not storm_tap(k) or hp != k[14]:
            return False
        if name == FOLLOW and (k[11] < 20 or not 168 <= k[4] <= 173):
            return False
        self.storm_target = slot, hp
        return True

    def _evasion(self, name, age, side, body, bars, s, p, m):
        """A second B is allowed only after seeing this jump leave the ground."""
        me = m.get(36, {})
        z = me.get("vertical_offset")
        if (type(z) is not int or s.get("pause_combat") or p.get("form_hint")
                or bars != p.get("gauge_full") or not p.get("panel_closed")
                or body not in (6, 17) or me.get("mode") not in (2, 6)):
            return
        if age <= 5 and (z or me.get("mode") != 2):
            return
        if name == TUCK or age <= 6:
            return option(name, age, side, body)
        if age in (7, 8) and z < 0 and self.lifted is None:
            self.lifted = age
        if age == 7 and self.lifted is None:
            return B
        if (self.lifted is None or z >= 0 or age > self.lifted + 22
                or (age >= self.lifted + 21 and not -86 <= z <= -63)):
            return
        # The first playable upward frame shifts by one on alternate samples.
        # B alone, then release it as the new horizontal direction arrives.
        step = age if age < 8 else age - (self.lifted - 7)
        return option(name, step, side, body)

    def begin(self, name, f, s, c, m):
        p, a = s["players"][1], c[36]
        role = self.body = a["role"]
        bars = p.get("gauge_full")
        if name in DIAO_EVASION:
            if (role not in (6, 17) or a.get("form") != role or p.get("form_hint")
                    or not p.get("panel_closed") or s.get("pause_combat") or bars is None
                    or m[36].get("mode") != 2 or m[36].get("vertical_offset") != 0):
                return
            self.lifted = None
        if name in LIGHTNING and not self._storm(s, c, m, name, start=True):
            return
        if name in CRANE.values():
            boss, k = s.get("boss") or {}, self.sample
            if (name != CRANE.get(role) or p.get("weapon_id_hint") != "0x0254"
                    or role != a.get("form") or p.get("form_hint") or p.get("open_panel")
                    or not k or len(k) != WITH_POSE or k[:2] != (6, 2) or k[12] != 44
                    or type(k[16]) is not int or not -110 <= k[16] <= -35 or k[14] <= 1
                    or boss.get("name") != "左慈" or boss.get("hp_pixels") != k[14]
                    or abs(k[10]) > 240 or abs(k[11]) > 30 or not bars):
                return
        if name in ("首领技", "破围"):
            if not bars:
                return
            if (banking(s, c, p, self.mode)
                    and not (name == "首领技" and role == 16 and lamp_window(s, c, m, p))):
                return
        if name == "首领技" and not (s.get("boss") or s.get("second_boss")):
            return
        weapon = p.get("weapon_id_hint")
        if name in ("破围", "首领技") and (
                role in (9, 20) and weapon == "0x0255"
                or role == 16 and name == "破围" and weapon == "0x0261"):
            return
        nearest, _ = threats(c, m, m[36], s)
        if name == "展翅前跳" and not self._crane_jump(f, s):
            return
        if name == "落地后挡" and not landed(c, m, nearest):
            return
        # Turning around may leave both fighters' feet unchanged. Don't
        # interrupt the turn with a directional move aimed the wrong way.
        if name == "迎面截击" and (not nearest[1]
                              or reactions.face_left(s, p) != (nearest[1] < 0)):
            return
        side = LEFT if (nearest[1] < 0 if nearest[1] else reactions.face_left(s, p)) else RIGHT
        if name in DIAO_EVASION:
            x = p.get("center_x")
            direction = (RIGHT if side == LEFT else LEFT) if name == LEAP_OUT else side
            needed = (95 if role == 6 else 165) if name == TUCK else 210
            if (type(x) is not int or not 0 <= x < 448
                    or (x if direction == LEFT else 447-x) < needed):
                return
            if name == TUCK and reactions.face_left(s, p) != (side == LEFT):
                return
        if name in LIGHTNING:
            side = storm_tap(self.sample)
        if name in ARCHERY and not self._aim(name, side, 0, s, c, m):
            return
        scene = (s.get("chapter_signal"), s.get("phase_byte"), s.get("section_signal"))
        self.current = name, f, scene, side, a["hp"], bars, p.get("lives_with_current")
        if name == "首领技":
            if not hasattr(self, "cast_choices"):
                self.cast_choices = dict(aligned=0, other=0)
            if role in ALLIES:
                self.cast_choices["ally"] = self.cast_choices.get("ally", 0) + 1
            else:
                direct = direct_window(role, observed(s, c, m, pose=True))
                self.cast_choices["aligned" if direct else "other"] += 1
        self.uses += 1
        self.picked = name
        return option(name, 0, side, role), name
