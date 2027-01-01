"""Local China 204 N duo controller. Every decision consumes only the current observation."""
if __package__:
    from . import live_items as items
    from .live_armory import Armory, walk
    from .live_duo_weapons import WeaponRoutes
    from .live_duo_supplies import Supplies
    from .live_chain import Chains, HERO
    from .live_special import BossSpecial
    from .live_cart import CartCover
    from .live_cart_pair import CartPair
    from .live_road_leap import evade_cut, evade_dive
    from .lane_escape import LaneEscape
    from .live_sweep import GateCrowd, RiderThunder, RidingWave, SpearSweep, cover_spear, road_cover
    from .live_menghuo import LastSnow, LastSpear
    from .live_starboard import RightHold
    from .live_ganning import CabinReturn, ShipScholar, ShipSpear, cabin_guard
    from .live_deck import DeckDefense
    from .live_zhoutai import BoltPass, GateScholar, GateSpear, GateWind, guard_gate, hall_pressure
    from . import live_palace as palace
    from .live_corridor import Upper, Stairs
    from .live_beasts import Beasts, dart_guard
    from .live_sunquan import Audience
    from .live_sun_pair import SunPair
    from .live_sun_left import LeftSun
    from .live_mountain_gate import MountainGate
    from .live_mountain_ride import MountainRide
    from .live_mountain_escort import MountainEscort
    from .live_pair_board import LandingWater, PairBoard, RaftEvasion
    from .live_sun_fan import SunFan
    from .live_fan_pass import FanPass, FanRider
    from .live_huarong import CaoCover
    from .live_gate_pair import GatePair
    from .live_upper_pair import PalacePair, UpperDoor, UpperStreet
    from .live_gate_food import GateFood
    from .live_gate_dragon import GateDragon
    from .live_foothold import Foothold
    from .live_tomb_entry import CraneCover, TombEntry, TombLotus, TombSwords
    from .live_temple_fan import TempleFan
    from .live_fan_crane import FanCrane
    from .live_fan_hall import BearChase, FanBears
    from .live_fan_kings import FanKings
    from .live_twin_kings import TwinKings
    from .live_king_lift import KingLift
    from .live_crane_loot import CraneLoot
    from .live_crane_meal import CraneMeal
    from .live_cavern_exit import FireCaveExit
    from .live_tomb_pair import BankExit, Bears, RetreatFood, TombPair, bear_cover, writ
    from .live_wei_relay import WeiRelay, follow_deck_exit
    from .live_jiangxia_pair import RiverFight, RiverRiders, bridge as leave_hut
    from .live_wei_medicine import WeiMedicine
    from .live_bridge import Bridge, Stern
    from .live_bridge_follow import Follow
    from .live_rebound import Rebound
    from .live_crossing_cover import CrossingCover
    from .live_deity import Summons
    from .live_tactics import Tactics, lone_spear
    from .solo_campaign import board, shore_choice
    from .live_offer import waiting as zhang_waiting
    from .live_field import Field
    from .live_longban import Changban
    from .live_yiling import Hammer
    from .live_combo import Crowd, Relay, can_spend, motion_a, on_line, toward
    from . import live_xinye_cover as cover
    from .live_xinye_cover import opening as city_opening
    from .live_water import FirstBottle
    from .live_baihe_pincer import pincer
    from .live_baihe_shield import sustain
    from .live_baihe_rear import rear
    from .live_baihe_hop import LowHop, crossed_leap, finishing_line
    from .live_xiahou_pair import XiahouPair
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from .reactions import Defense, StreetExit, face_left, inward, ready
else:
    import live_items as items
    from live_armory import Armory, walk
    from live_duo_weapons import WeaponRoutes
    from live_duo_supplies import Supplies
    from live_chain import Chains, HERO
    from live_special import BossSpecial
    from live_cart import CartCover
    from live_cart_pair import CartPair
    from live_road_leap import evade_cut, evade_dive
    from lane_escape import LaneEscape
    from live_sweep import GateCrowd, RiderThunder, RidingWave, SpearSweep, cover_spear, road_cover
    from live_menghuo import LastSnow, LastSpear
    from live_starboard import RightHold
    from live_ganning import CabinReturn, ShipScholar, ShipSpear, cabin_guard
    from live_deck import DeckDefense
    from live_zhoutai import BoltPass, GateScholar, GateSpear, GateWind, guard_gate, hall_pressure
    import live_palace as palace
    from live_corridor import Upper, Stairs
    from live_beasts import Beasts, dart_guard
    from live_sunquan import Audience
    from live_sun_pair import SunPair
    from live_sun_left import LeftSun
    from live_mountain_gate import MountainGate
    from live_mountain_ride import MountainRide
    from live_mountain_escort import MountainEscort
    from live_pair_board import LandingWater, PairBoard, RaftEvasion
    from live_sun_fan import SunFan
    from live_fan_pass import FanPass, FanRider
    from live_huarong import CaoCover
    from live_gate_pair import GatePair
    from live_upper_pair import PalacePair, UpperDoor, UpperStreet
    from live_gate_food import GateFood
    from live_gate_dragon import GateDragon
    from live_foothold import Foothold
    from live_tomb_entry import CraneCover, TombEntry, TombLotus, TombSwords
    from live_temple_fan import TempleFan
    from live_fan_crane import FanCrane
    from live_fan_hall import BearChase, FanBears
    from live_fan_kings import FanKings
    from live_twin_kings import TwinKings
    from live_king_lift import KingLift
    from live_crane_loot import CraneLoot
    from live_crane_meal import CraneMeal
    from live_cavern_exit import FireCaveExit
    from live_tomb_pair import BankExit, Bears, RetreatFood, TombPair, bear_cover, writ
    from live_wei_relay import WeiRelay, follow_deck_exit
    from live_jiangxia_pair import RiverFight, RiverRiders, bridge as leave_hut
    from live_wei_medicine import WeiMedicine
    from live_bridge import Bridge, Stern
    from live_bridge_follow import Follow
    from live_rebound import Rebound
    from live_crossing_cover import CrossingCover
    from live_deity import Summons
    from live_tactics import Tactics, lone_spear
    from solo_campaign import board, shore_choice
    from live_offer import waiting as zhang_waiting
    from live_field import Field
    from live_longban import Changban
    from live_yiling import Hammer
    from live_combo import Crowd, Relay, can_spend, motion_a, on_line, toward
    import live_xinye_cover as cover
    from live_xinye_cover import opening as city_opening
    from live_water import FirstBottle
    from live_baihe_pincer import pincer
    from live_baihe_shield import sustain
    from live_baihe_rear import rear
    from live_baihe_hop import LowHop, crossed_leap, finishing_line
    from live_xiahou_pair import XiahouPair
    from pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from reactions import Defense, StreetExit, face_left, inward, ready

SEATS = (1, 2)
CHARACTER = {1: 5, 2: 11}
ROLE = {1: 5, 2: 13}
ROSTER = {i: (CHARACTER[i], ROLE[i]) for i in SEATS}
NEUTRAL = 0, 0


def alive(i, p, combat, roster=ROSTER):
    actor = combat.get(i + 35, {})
    character, role = roster[i]
    return (p and p.get("character_id") == character and not p.get("form_hint")
            and (p.get("lives_with_current", 1) or 0) > 0
            and (p.get("hp_pixels") or 0) > 0 and actor.get("role") == role
            and actor.get("form") == role and (actor.get("hp") or 0) > 0)


def foes(s, combat):
    return [e for e in s["enemies"] if e["xywh"][3] >= 16 and 55 < e["lane_y"] < 224
            and combat.get(e["slot"] + 27, {}).get("hp", 1) > 0]


def ship_choice(s):
    return s.get("prompt") == "choice" and shore_choice(s)


def board_crew(previous, s, combat, motion):
    """After the vote, each survivor must clear their own stair or rail."""
    players = s.get("players") or {}
    if (s.get("chapter_signal") != 4 or not s.get("phase_byte") or not players
            or not players.keys() <= ROSTER.keys() or s.get("boss") or s.get("second_boss")):
        return {}, None
    seats = {i for i in SEATS if combat.get(35+i, {}).get("hp")}
    if not seats or seats != players.keys():
        return {}, None
    marks, keys, notes = {}, [0, 0], []
    for i in sorted(seats):
        p, actor = players[i], combat[35+i]
        if (p.get("character_id") != CHARACTER[i] or not p.get("lives_with_current")
                or actor.get("role") != ROLE[i] or actor.get("form") != ROLE[i]
                or p.get("open_panel") or p.get("form_hint")):
            return {}, None
        prior = previous.get(i) if isinstance(previous, dict) else None
        mark, step = board(prior, s, combat, motion, seat=i, crew_vote=True)
        if mark is not None:
            marks[i] = mark
        if step is not None:
            keys[i-1] = step[0]
            if (i == 1 and len(seats) == 2 and mark == ("back", 10) and step[0] == LEFT | DOWN
                    and actor["hp"] < combat[37]["hp"] and players[2].get("lives_with_current") == 1
                    and p.get("lives_with_current") == 1):
                foot, top = motion.get(36, {}).get("world_y"), (s.get("camera") or {}).get("y")
                if type(foot) is int and type(top) is int and 196 <= foot-top <= 247:
                    keys[0] = LEFT | UP
            notes.append(step[1])
    if s.get("pause_combat") or not notes:
        return marks, None
    return marks, (" / ".join(dict.fromkeys(notes)), *keys)


def election(s, age, side="wu", *, survivor=False):
    seats = [i for i in SEATS if i in s.get("players", {})
             and (s["players"][i].get("lives_with_current", 1) or 0) > 0]
    if not seats:
        return NEUTRAL
    if s["prompt"] == "dialogue":
        # Regular dialogue can overlap a live attack. Keep the original
        # text input on P1 so P2's next A is a new press, not a held key.
        reader = seats[0] if survivor else 1
        return tuple(A if i == reader and age % 18 < 4 else 0 for i in SEATS)
    key = B if s["prompt"] == "surrender" or (ship_choice(s) and side == "wu") else A
    voted = (s.get("choice_marks") or {}).get("B" if key == B else "A", 0)
    if voted >= len(seats):
        return NEUTRAL
    if len(seats) == 1:
        return tuple(key if i in seats and age % 48 < 5 else 0 for i in SEATS)
    return (key if not voted and age % 48 < 5 else 0, key if 19 <= age % 48 < 24 else 0)


def active_gate(s):
    return (s.get("chapter") == 2 and s.get("phase_byte") == 2
            and (s.get("boss") or {}).get("name") == "曹仁"
            and bool(s.get("dam")) and s["dam"]["stage"] < 3)


def clear_chest_room(s, p, targets):
    return (s.get("chapter") == 2 and s.get("phase_byte") == 8
            and s.get("chests") and not s.get("boss") and not s.get("second_boss")
            and len(targets) >= 3 and not any(e["is_boss"] for e in targets) and can_spend(p))


class Controller(Armory):
    """Defense may preempt either seat between any two steps of a move."""

    roster = ROSTER
    names = ("普通孔明", "血赵云")
    moves = ("迎风掸尘", "大鹏展翅")
    bottom_grace = 45
    boarding = None

    def __init__(self, xinye="armory", *, side="wu", recruit_zhang_he=False, right_hold=False,
                 halberd=False):
        if halberd and (recruit_zhang_he or side != "wu"):
            raise ValueError("取真方天画戟仅限吴线，不能与单独招降张郃同时启用")
        self.halberd = halberd
        if side not in ("wu", "wei"):
            raise ValueError("赤壁分路请选择 wu 或 wei")
        self.side = side
        self.right_hold = RightHold() if right_hold and side == "wu" else None
        if xinye not in ("armory", "roof"):
            raise ValueError("未知新野路线")
        self.xinye = xinye
        self.opening_at = None
        self.opening_seen = False
        self.xinye_fire = self.cao_arrival = None
        self.changban = Changban()
        self.roof_at = self.armory_at = None
        self._reset_vault()
        self.gate_state = self.gate_since = None
        self.route_note = None
        self.stuck = {}
        self.bottom_seen = {}
        self.street_trap = 0
        self.returning = set()
        self.street_frames = {"敌兵": 0, "上方": 0, "下方": 0}
        self.street_progress = {}
        self.guard, self.exit = Defense(self.roster, breakout=True), StreetExit()
        self._swings = {}
        last_spear = self.roster == ROSTER and not recruit_zhang_he
        self.tactics = Tactics(mission=True, recruit_zhang_he=recruit_zhang_he, last_spear=last_spear)
        self.boarding = {}
        self.powder, self.relay = items.Powder(), Relay()
        self.supplies = Supplies()
        self.water = FirstBottle()
        self.xiahou_pair = XiahouPair() if self.roster == ROSTER else None
        self.chains = Chains()
        self.crowd = Crowd()
        self.sweep = SpearSweep()
        self.port_crowd = GateCrowd()
        self.riding_wave = RidingWave()
        self.intercept = RiderThunder()
        self.last_spear = LastSpear()
        self.ship_spear = ShipSpear()
        self.bridge = Bridge()
        self.summon_follow = None
        self.snow = LastSnow()
        self.shield = {}
        self.low_hop = LowHop()
        self.cao_finish = None
        self.enemy_hp = {}
        self.field = Field()
        self.special = BossSpecial(last_spear=last_spear)
        self.summons = Summons()
        self.plans = {}
        self.guarded = {}
        self.previous_hp = {}
        self.xiahou_hp = None
        self.rematch = False
        self.next_special = {1: 0, 2: 0}
        self.next_move = {1: 0, 2: 0}
        self.room = self.prompt = self.travel = self.last_frame = None
        self.since = self.travel_from = 0
        self.label = "准备"
        self.reaction = {}

    def _release(self):
        self.plans.clear()
        self.guarded.clear()
        self.relay.cancel()
        self.water.cancel()

    def _start(self, f, i, action, keys, target, hold=0, *, beat=4):
        self.plans[i] = (f, action, keys, target, beat)
        self.next_move[i] = f + len(keys) * beat + hold
        return keys[0], action

    def _counter(self, f, s, combat, motion, pair):
        """Try one short charge after a held guard. A new threat always wins."""
        if (s.get("chapter") != 1 or s.get("section_signal") != 2
                or (s.get("boss") or {}).get("name") != "夏侯惇"):
            self.guarded.clear()
            return
        enemy = next((e for e in s["enemies"] if e["slot"] == 1 and e["is_boss"]), None)
        for i in SEATS:
            if i not in pair or not enemy:
                self.guarded.pop(i, None)
                continue
            p = pair[i]
            hp = combat[35+i]["hp"]
            key = self.reaction.get(i)
            if key in (LEFT | C, RIGHT | C):
                last, held, old = self.guarded.get(i, (0, 0, hp))
                self.guarded[i] = f, (held + 1 if last == f-1 and old == hp else 1), hp
                continue
            if i not in self.guarded:
                continue
            last, held, old = self.guarded[i]
            if key or hp != old or f - last > 14 or held < 6:
                del self.guarded[i]
                continue
            side = toward(p, enemy)
            if (not self.guard.group and motion.get(28, {}).get("mode") == 2
                    and motion.get(35+i, {}).get("mode") == 2 and on_line(p, enemy, 104)
                    and abs(p["center_x"] - enemy["center_x"]) >= 23
                    and face_left(s, p) == (side == LEFT)):
                self._start(f, i, "格挡后试撞", (0, side, 0, side, side, side | A, 0, 0), 1, 24, beat=2)
                self.guarded.clear()
                return

    def _attack(self, f, s, p, i, e, targets, combat=None, motion=None):
        if (self.roster == ROSTER and combat and motion and s.get("chapter") == 2
                and not self.relay.stage and not self.guard.air.active):
            side = finishing_line(s, combat, motion, i, e)
            if side is not None:
                if self.cao_finish is None:
                    self.cao_finish = f, {}
                start, retry = self.cao_finish
                if 0 <= f - start < 190:
                    if not side:
                        return 0, "曹仁残血，等收招与落点"
                    if face_left(s, p) != (side == LEFT):
                        return side, "转向曹仁"
                    if f < retry.get(i, 0):
                        return 0, "等招式命中"
                    retry[i] = f + 54
                    self.chains.cancel(i, "曹仁残血，招式收尾")
                    plan = motion_a(i, side) + (0, 0)
                    return self._start(f, i, self.moves[i-1], plan, e["slot"],
                                       hold=1, beat=2)
        if (self.xiahou_pair is not None and s.get("chapter") == 1 and not self.rematch
                and e.get("is_boss") and not self.special.active and i not in self.chains.active):
            follow = self.xiahou_pair.follow(s, i, combat or {}, motion or {}, self.water)
            if follow is not None:
                return self._start(f, i, "受击时追撞夏侯惇取神龙古水", follow, e["slot"], beat=2)
            lure = self.xiahou_pair.lure(f, s, i, combat or {}, motion or {}, self.powder)
            if lure is not None:
                return lure
        # On the first street the spear wave can surround Kongming while
        # Zhao Yun pursues a much more distant target on the other side.
        if (i == 2 and s.get("chapter") == 2 and s.get("phase_byte") == 0
                and s.get("section_signal") == 1 and not s.get("boss") and len(targets) >= 4):
            friend = s["players"].get(1)
            if ready(friend) and abs(friend["center_x"] - p["center_x"]) > 100:
                self.route_note = f"新野街道敌人密集，{self.names[1]}靠拢{self.names[0]}"
                return toward(p, friend), "靠拢" + self.names[0]
        role = self.roster[i][1]
        if (role in (8, 16) and combat and motion and not self.special.active
                and i not in self.chains.active):
            cast = self.summons.start(f, s, combat, motion, i, e)
            if cast:
                return cast
        if role in HERO and combat and motion:
            special = self.special.engage(s, combat, motion, i, e)
            if special is not None:
                self.chains.cancel(i, "首领招式接管")
                return special
            reserve = getattr(self.tactics.items, "stern", None) if i == 2 and s.get("chapter") == 4 else None
            launch = (reserve and self.tactics.last_spear and e.get("slot") == 1 and i in self.chains.active
                      and reserve.low_pass(s, combat, motion, launching=True))
            move = self.chains.engage(s, combat, motion, i, e, crowded=len(targets) >= 3, early_launch=launch)
            if move is not None:
                return move
        side = toward(p, e)
        dx = e["center_x"] - p["center_x"]
        front = abs(dx) < 13 or face_left(s, p) == (dx < 0)
        distance = 66 if i == 1 else 100
        walk = items.go(p, e["center_x"], e["lane_y"], distance - 12, 9)
        if not front:
            walk |= side
        # Spend a spare bar only for the Xinye chest room, never in a boss crowd.
        if (i == 1 and self.roster == ROSTER and clear_chest_room(s, p, targets)
                and f >= self.next_special[i] and f >= self.next_move[i]):
            self.next_special[i] = f + 165
            return self._start(f, i, "落雷术", (0, LEFT, RIGHT | B, 0, 0), e["slot"], 50)
        if not front or not on_line(p, e, distance + 7):
            return walk, "对线"
        # A damaged floodgate can outlive the visible enemy body. Preserve
        # the old short clearing move when that objective cannot be aligned.
        if (role not in HERO or active_gate(s)) and f >= self.next_move[i] and (e["is_boss"] or len(targets) >= 3):
            return self._start(f, i, self.moves[i-1],
                               (*motion_a(i, side), 0, 0), e["slot"], 58)
        return walk | (A if (f // 4 + i) % 2 else 0), "普通攻击"

    def _gate(self, f, s, p, i):
        # The damaged gate keeps its left anchor until the flood. Align in its
        # lane before starting a new directional sequence, never mash A at it.
        x = s["dam"]["xywh"][0]
        # The graphic is sorted at 134. Both players stop at world Y=152.
        step = items.go(p, x - (28 if i == 1 else 54), 152 - s["camera"]["y"], 19, 8)
        if step:
            return step, "水闸对线"
        if face_left(s, p):
            return RIGHT, "面向水闸"
        if f < self.next_move[i]:
            return 0, "观察水闸"
        return self._start(f, i, "技能破闸", motion_a(i, RIGHT) + (0,) * 7, "gate", 1)

    def _street_tail(self, f, s, combat, motion, targets):
        if s.get("section_signal") not in (2, 3) or s.get("boss") or s.get("prompt"):
            return None
        cam = s.get("camera") or {}
        if cam.get("x") is None or cam.get("y") is None:
            return None
        actors = [motion.get(35+i, {}) for i in SEATS]
        if any(p.get("world_x") is None or p.get("world_y") is None
               or not alive(i, s["players"].get(i), combat, self.roster)
               for i, p in enumerate(actors, 1)):
            return None
        # A soldier can still fight with his feet below the visible 224 lines.
        # A nonzero combat record alone is not proof he is still on screen.
        sprites = s.get("sprites", ())
        body, enemy = combat.get(28, {}), motion.get(28, {})
        x, y = enemy.get("world_x"), enemy.get("world_y")
        if (s["section_signal"] == 2 and self.street_frames["敌兵"] < 240
                and body.get("role") == 59 and body.get("hp")
                and x is not None and y is not None and cam["x"] - 20 <= x <= 1250 and 220 <= y <= 250
                and any(pal == 12 and h >= 16 and sx < 448 and sx + w > 0
                        and sy < 224 and sy + h > 0 and abs(sx + w//2 + cam["x"] - x) <= 55
                        for sx, sy, w, h, pal, _, _ in sprites)):
            keys = []
            for i, p in enumerate(actors, 1):
                if 0 < p["world_x"] - x < 155 and abs(p["world_y"] - y) < 20:
                    keys.append(LEFT | (A if (f//4 + i) % 2 else 0))
                else:
                    keys.append(walk(p, x+52, y, 6))
            self.street_frames["敌兵"] += 1
            return self._act("回身清理新野街尾下方敌兵", *keys)
        if targets:
            return None
        # The crew and launcher are scenery sprites, outside the enemy slots.
        # Match them by lane. Exclude exploding wrecks and the running crew.
        for sx, sy, w, h, pal, _, shape in sprites:
            if (pal != 8 or not 0x77A000 <= shape < 0x77DD97 or sx + cam["x"] < 1180
                    or not -w < sx < 448 or not -h < sy < 224):
                continue
            if not any(color == 25 and code >> 16 == 0x4D and height > 25
                       and abs(ax + width//2 - (sx + w)) <= 38
                       and abs(ay + height - (sy + h - 7)) <= 6
                       for ax, ay, width, height, color, _, code in sprites):
                continue
            x, y = cam["x"] + sx + w - 58, cam["y"] + sy + h - 7
            lane = "下方" if y > 210 else "上方"
            if self.street_frames[lane] >= 240:
                continue
            self.street_frames[lane] += 1
            keys = []
            for i, p in enumerate(actors, 1):
                dx, dy = x - p["world_x"], y - p["world_y"]
                side = RIGHT if dx > 0 else LEFT
                if abs(dy) > 6:
                    keys.append((UP if dy < 0 else DOWN) | (side if abs(dx) > 105 else 0))
                else:
                    keys.append(side | (A if abs(dx) <= 100 and (f//4 + i) % 2 else 0))
            return self._act(f"回身攻击新野街尾{lane}弩车", *keys)

    def _street_recovery(self, s, combat, motion, keys):
        """A real transfer and feet just below the camera need different inputs."""
        team = s.get("players", {})
        ship = (s.get("chapter") == 4 and s.get("phase_byte") == 10
                and self.roster == ROSTER and not self.relay.stage and not self.tactics.moves
                and not self.tactics.items.active and not self.tactics.items.pending and not self.summon_follow)
        # A lone swordsman can also lose his feet under the outer deck
        # while the archers are still firing. Recover only an idle pad.
        scholar = (s.get("chapter") == 4 and s.get("phase_byte") == 7 and self.roster == ROSTER
                   and set(team) == {1} and team[1] and team[1].get("weapon_id_hint") == "0x0248"
                   and team[1].get("lives_with_current") == 1 and team[1].get("panel_closed")
                   and s.get("pause_combat") and not any(keys)
                   and not any(s.get(k) for k in ("boss", "second_boss", "exit_hint", "chests"))
                   and not any(combat.get(k, {}).get("hp") for k in (37, 38, 39))
                   and not self.special.active and not self.relay.stage and not self.summon_follow
                   and not self.tactics.moves and not self.tactics.items.active and not self.tactics.items.pending)
        reserve = getattr(self.tactics.items, "stern", None) if ship else None
        if (reserve and self.tactics.last_spear and not self.special.active and 2 not in self.reaction
                and not keys[0] and not (keys[1] & ~(A | UP | DOWN | LEFT | RIGHT))):
            if not keys[1] and not self.guard.air.active and reserve.low_pass(s, combat, motion):
                self.label = "血赵云落地用 A+B 避开左慈低飞"
                self.chains.cancel(2, self.label)
                return 0, A | B
            step = reserve.leave(self.last_frame, s, combat, motion)
            if step is not None:
                self.label = "血赵云绕开左慈低空经过的毒雾"
                return 0, step
            step = reserve.retreat(s, combat, motion) if not self.guard.air.active else None
            if step is not None:
                self.label = "甘宁贴上沿拔刀，血赵云斜退避开刀线"
                self.chains.cancel(2, self.label)
                self.plans.pop(2, None)
                return 0, step
        # A sole survivor also suspends visual targeting when his feet clip.
        # Only an idle pad can be borrowed. Never synthesize a valid position.
        lone = (ship and self.tactics.last_spear and set(team) == {2} and team.get(2) and not any(keys)
                and s.get("pause_combat") and not s.get("exit_hint") and not self.special.active
                and team[2].get("lives_with_current") == 1 and team[2].get("panel_closed")
                and team[2].get("weapon_id_hint") == "0x0243" and team[2].get("position_valid") is False
                and combat.get(28, {}).get("role") == combat[28].get("form") == 35
                and (combat[28].get("hp") or 0) > 1
                # At entry a loaded bead opens the exchange from range.
                # Give that throw its lane. Once the duel begins, a fleeting
                # HUD clip must not change the player's normal attack plan.
                and (getattr(getattr(self, "ship_spear", None), "recovered", False)
                     # On the previous deck the lone spear may already have
                     # spent the remaining protection against the boarding wave.
                     or getattr(getattr(self, "deck", None), "stranded", False)
                     or (reserve and motion.get(28, {}).get("mode") == 1 and combat[28]["hp"] >= 680
                         and team[2].get("gauge_full") in (3, 4, 5) and reserve.supplied(s, combat))
                     or ShipSpear.exposed(s, combat, motion)
                     or (motion.get(28, {}).get("mode") == 1 and team[2].get("gauge_full") == 5
                         and team[2].get("item_candidates") is not None
                         and not items.quantity(team[2], "0x022A")))
                and not any(combat.get(k, {}).get("hp") for k in (36, 38, 39)))
        ship = ship and (set(team) == {1, 2} or lone)
        street = (s.get("chapter") == 2 and s.get("phase_byte") == 0
                  and s.get("section_signal") in (1, 2) and not s.get("boss") and not s.get("second_boss"))
        if (not (street or ship or scholar) or s.get("transition") or s.get("prompt") or s.get("position_suspended")
                or any(p.get("open_panel") for p in team.values())):
            self.street_trap = 0
            self.returning.clear()
            return keys
        clipped = {i for i in SEATS if alive(i, team.get(i), combat, self.roster)
                   and team[i].get("clipped_edge") == "bottom" and not team[i].get("position_valid")}
        if ship or scholar:
            # Screen height is 224. During a real transfer the party may
            # also be underneath the camera, but by over a hundred pixels.
            top = (s.get("camera") or {}).get("y")
            clipped = {i for i in clipped if type(top) is int
                       and type(y := motion.get(35+i, {}).get("world_y")) is int and 224 <= y-top < 248}
        self.returning.intersection_update(clipped)
        if s.get("pause_combat") and (len(clipped) == 2 or lone and clipped == {2}
                                      or scholar and clipped == {1}):
            self.street_trap += 1
            if ship or scholar or self.street_trap >= 60:
                self.returning.update(clipped)
        else:
            self.street_trap = 0
        if not self.returning:
            return keys
        result = list(keys)
        for i in self.returning:
            actor = motion.get(35 + i, {})
            if (i not in self.reaction and actor.get("mode") == 2
                    and not actor.get("vertical_offset") and not team[i].get("pose_hint")):
                result[i-1] = UP
                if scholar:
                    self.label = self.route_note = "孔明移出甲板下沿，向上回场"
                    continue
                if lone:
                    if not hasattr(self, "ship_spear"):
                        self.ship_spear = ShipSpear()
                    self.ship_spear.recovered = True
                    if reserve:
                        reserve.returned = True
                        reserve.banked = reserve.banked or reserve.supplied(s, combat)
                        reserve.stranded = bool(getattr(getattr(self, "deck", None), "stranded", False))
                        self.ship_spear.quick = reserve.stranded and (combat[37].get("hp") or 0) > 8
                    self.label = self.route_note = "血赵云移出画面下沿，向上回场"
                    continue
                place = "吴船船尾" if ship else "新野街道"
                self.label = self.route_note = place + "两人卡在下沿，能行动者向上回场"
        return tuple(result)

    def _leave_street(self, f, s, combat, motion):
        """The alley constricts below the lower edge. A lost sprite is not a fade."""
        cam = s.get("camera") or {}
        if (s.get("chapter") != 2 or s.get("phase_byte") != 5 or s.get("section_signal") != 3
                or (cam.get("x") or 0) < 1130 or cam.get("y") is None or s.get("position_suspended")
                or s.get("prompt") or s.get("transition") or s.get("boss") or s.get("second_boss")
                or s.get("enemies") or any(p.get("open_panel") for p in s["players"].values())):
            self.street_progress.clear()
            return
        # Don't divert the party from clearing the last ballista or its operator.
        if any(pal == 8 and 0x77A000 <= shape < 0x77DD97 and -w < x < 448
               for x, y, w, h, pal, flip, shape in s.get("sprites", ())):
            return
        keys = [0, 0]
        near_exit = False
        for i in SEATS:
            p, m = s["players"].get(i), motion.get(35+i, {})
            x, y = m.get("world_x"), m.get("world_y")
            if (not alive(i, p, combat, self.roster) or m.get("mode") != 2 or p.get("pose_hint")
                    or x is None or y is None or not 0 <= x - cam["x"] <= 464 or not 140 <= y <= 255):
                continue
            near_exit |= x - cam["x"] >= 295
            old = self.street_progress.get(i)
            if not old or old[0] != f-1 or x > old[1] or (old[2] > 199 and y < old[2]):
                old = f, x, y, f
            self.street_progress[i] = f, *old[1:]
            if f - old[3] < 40:
                keys[i-1] = RIGHT | (UP if y > 199 else 0)
        if near_exit and any(keys):
            return self._act("新野出城，按脚下坐标绕开下沿", *keys)

    def _advance(self, f, s, p, i):
        if s.get("chapter") == 2 and s.get("phase_byte") == 6:
            return self._armory(f, s, p, i)
        mountain = (s.get("chapter") == 6 and s.get("chapter_signal") == 6
                    and s.get("phase_byte") == 0 and s.get("section_signal") == 0
                    and not s.get("boss") and not s.get("second_boss")
                    and type(p.get("center_x")) is int and type(p.get("lane_y")) is int
                    and i == 1 and p.get("character_id") == 5 and p.get("weapon_id_hint") == "0x024C"
                    and set(s.get("players") or {}) == {1})
        if mountain or (s.get("chapter") == 2 and s.get("phase_byte") == 5):
            # The two rows of spiked barricades are scenery, absent from enemies.
            for x, y, w, h, pal, flip, shape in s.get("sprites", ()):
                if (w, h, pal, shape) != (128, 86, 8, 0x78BF9C):
                    continue
                gap = x + 64 - p["center_x"]
                if (8 <= gap <= (112 if mountain else 100)
                        and abs(y + 74 - p["lane_y"]) <= (25 if mountain else 22)):
                    step = RIGHT if not mountain or gap > 85 else 0
                    self.route_note = "站稳连按 A 拆木栅栏" if not step else "前方有木栅栏，向前连按 A"
                    tap = (not mountain or not step) and (f // 4 + i) % 2
                    return step | (A if tap else 0), "攻击木栅栏"
        chests = [o for o in s.get("chests", ()) if o.get("center_x") is not None and o.get("lane_y") is not None]
        # Only Field can pursue a street chest. This fallback is reserved
        # for rooms with a different mechanism and no street timeout.
        if chests and s.get("phase_byte") != 0:
            obj = min(chests, key=lambda o: items.distance(p, o))
            walk = items.go(p, obj["center_x"], obj["lane_y"], 35, 9)
            if on_line(p, obj, 65) and (f // 4 + i) % 2:
                walk |= toward(p, obj) | A
            return walk, "宝箱"
        recovery = self.field.regroup(s, p) or self.changban.edge.poll(
            f, s, p, i, infantry_seen=self.field.infantry_seen)
        if recovery is not None:
            self.route_note = recovery[1]
            return recovery
        blocked = f - self.travel_from
        if (s.get("chapter") and not s.get("boss") and not s.get("second_boss")
                and not s.get("enemies") and not s.get("drops") and p["center_x"] < 410):
            # A scene entrance can hold a player still for almost a second.
            # Require continuous empty-lane travel. Moving the camera or
            # interrupting travel for other actions restarts the wait.
            old = self.stuck.get(i)
            cx = (s.get("camera") or {}).get("x")
            if not old or f != old[0] + 1 or cx != old[1] or abs(p["center_x"] - old[2]) > 8:
                old = (f, cx, p["center_x"], f)
            self.stuck[i] = (f, *old[1:])
            if cx is not None and 60 <= (f - old[3]) % 144 < 108:
                self.route_note = "镜头和角色横向位置停滞，向前试打"
                return RIGHT | (A if (f // 4 + i) % 2 else 0), "受阻向前试打"
        # The camera cannot advance if one seat has wedged itself at the edge.
        offset = blocked % 240
        if blocked >= 120 and offset < 36 and p["center_x"] >= 330:
            return LEFT, "回到屏内"
        lane = (150 if i == 1 else 175) if blocked < 150 else (116 if offset < 136 else 196)
        key = items.go(p, 470, lane, 0, 9)
        if (self.roster == ROSTER and s.get("chapter") == 2 and s.get("phase_byte") == 0
                and s.get("section_signal") == 0 and self.xinye_fire is not True
                and key & UP and (s.get("camera") or {}).get("x") is not None):
            # Do not keep pushing into the closed roof alley on the ground route.
            world_x = s["camera"]["x"] + p["center_x"]
            if 235 < world_x < 322:
                return RIGHT | DOWN, "绕过武器库出口上方的墙"
            if 535 <= world_x <= 645:
                return RIGHT, "街道直行，略过未开放的屋顶入口"
        return key, "分线推进"

    def _armory(self, f, s, p, i):
        boxes = s.get("chests", ())
        cam = s.get("camera")
        if not cam:
            return 0, "等待武器库位置"
        if self.armory_at is None:
            self.armory_at = f
        if boxes and f - self.armory_at < 1450:
            obj = min(boxes, key=lambda b: abs(b["world_y"] - (193 if i == 1 else 232)))
            dx = obj["world_x"] - cam["x"] - p["center_x"]
            dy = obj["world_y"] - cam["y"] - p["lane_y"]
            if abs(dy) > 9:
                return DOWN if dy > 0 else UP, "武器库对准木箱"
            side = RIGHT if dx >= 0 else LEFT
            self.route_note = "武器库尝试开箱"
            return side | (A if abs(dx) < 84 and (f // 4 + i) % 2 else 0), "武器库开箱"
        dx = 225 - cam["x"] - p["center_x"]
        self.route_note = "武器库向下离开" if not boxes else "开箱超时，向下离开武器库"
        return (DOWN if abs(dx) <= 22 else RIGHT if dx > 0 else LEFT), "武器库下行离开"

    def _xinye(self, f, s, combat, pair, motion=None):
        # The first dialogue is followed by the fire prompt. The later UP
        # arrow at the far end of the street does not select the rooftop.
        if self.opening_at is not None:
            age = f - self.opening_at
            if self.xinye == "armory" and age < 148:
                self.label = self.route_note = "不点火，向上进武器库"
                key = UP
            elif self.xinye == "roof" and age < 336:
                self.label = self.route_note = "两席连续按 A 放火，走屋顶"
                key = A if age % 8 < 4 else 0
            else:
                self.opening_at = None
            if self.opening_at is not None:
                self._release()
                return tuple(key if alive(i, s["players"].get(i), combat, self.roster) else 0 for i in SEATS)
        cx = (s.get("camera") or {}).get("x")
        if self.xinye != "roof" or not self.opening_seen or cx is None:
            return None
        if self.xinye_fire is not True:
            if 308 <= cx <= 440:
                self.route_note = "未确认新野起火，沿街推进"
            return None
        if self.roof_at is None and 308 <= cx <= 440:
            self.roof_at = f
        if self.roof_at is not None and f - self.roof_at < 380:
            self._release()
            self.label = self.route_note = "向上进屋顶小巷"
            keys = [0, 0]
            for i, p in pair.items():
                dx = 592 - cx - p["center_x"]
                keys[i-1] = UP if abs(dx) <= 17 else RIGHT if dx > 0 else LEFT
            return tuple(keys)

    def _cao_entry(self, f, s, combat, pair, motion):
        # The first leap locks onto the old lane before landing. Going for the
        # gate immediately takes both seats into the landing zone. Slot 2 has
        # no motion record on v007, so also check the boss bar and combat role.
        if self.guard.air.active:
            return
        if self.cao_arrival is None:
            boss = s["boss"]
            slot = boss.get("slot")
            if boss.get("hp_pixels") != 704 or slot not in (None, 1, 2):
                return None
            idx = next((n for n in (28, 29) if slot in (None, n-27)
                        and combat.get(n, {}).get("role") == 26 and combat[n].get("hp") == 704), None)
            if idx is None:
                return None
            if idx == 28 and (motion.get(idx, {}).get("mode") != 1
                              or (motion[idx].get("vertical_offset") or 0) >= 0):
                return None
            self.cao_arrival = f
            self.cao_escape = {i: DOWN if (motion.get(i+35, {}).get("world_y") or 180) < 200 else UP
                               for i in SEATS}
        age = f - self.cao_arrival
        if age < 29:
            return self._act("曹仁入场，等起跳锁定原位置")
        if age < 58:
            return self._act("避开曹仁落地攻击", *(self.cao_escape[i] if i in pair else 0 for i in SEATS))

    def _reenter(self, f, i, p, s, motion):
        # Near the bottom a camera pan can briefly hide just the feet.
        # Keep aim invalid and don't run into a new lane on the first tick.
        if self.bottom_grace and p.get("clipped_edge") == "bottom":
            y = motion.get(35+i, {}).get("world_y")
            camera_y = (s.get("camera") or {}).get("y")
            if type(y) is int and type(camera_y) is int and 224 <= y-camera_y < 234:
                previous, since = self.bottom_seen.get(i, (None, f))
                if previous != f-1:
                    since = f
                self.bottom_seen[i] = (f, since)
                if f-since < self.bottom_grace:
                    return 0
        return inward(p)

    def _ordinary(self, f, s, combat, pair, targets, avoid, motion):
        if (self.tactics.last_spear and s.get("chapter") == 4 and len(pair) == 1 and not avoid
                and not self.tactics.moves and not self.tactics.items.active and not self.tactics.items.pending
                and not self.summon_follow and not self.special.active and not self.relay.stage):
            i = next(iter(pair))
            stranded = hasattr(self, "deck") and self.deck.stranded
            if not hasattr(self, "lane_escape"):
                self.lane_escape = LaneEscape()
            step = evade_dive(s, combat, motion, i, stranded=stranded, frame=f, escape=self.lane_escape)
            if step is not None:
                note = "正面招架敌方地面横斩" if step & C else "错开水兵空中突进的脚线"
                if i == 1 and s.get("phase_byte") == 7:
                    note = "孔明原地跳过地面爆点" if step == B else "地面闪光，孔明先松方向"
                elif step == B:
                    note = ("孔明原地跳过水兵横斩" if i == 1
                            else "血赵云原地跳过水兵飞扑，保留气与神龙古水")
                self.plans.pop(i, None)
                self.chains.cancel(i, note)
                return self._act(note, step if i == 1 else 0, step if i == 2 else 0)
            # A dive or another urgent defense must interrupt even the
            # final input of the scholar's approach cast.
            if i == 1 and s.get("phase_byte") == 2:
                if not hasattr(self, "deck"):
                    self.deck = DeckDefense()
                response = self.deck.poll(f, s, combat, motion, pair, avoid, busy=False)
                if response is not None:
                    _, key, note = response
                    self.plans.pop(i, None)
                    self.chains.cancel(i, note)
                    return self._act(note, key, 0)
        if (self.tactics.last_spear and self.side == "wu" and s.get("chapter") == 5
                and s.get("phase_byte") == 0 and set(pair) == {2} and not self.tactics.moves
                and not self.tactics.items.active and not self.tactics.items.pending
                and 2 not in self.special.active and not self.summon_follow):
            action = self.port_crowd.poll(f, s, combat, motion, targets, avoid, self.guard.reasons, self.chains.active)
            if action is not None:
                key, note = action
                if key & C or key == A:
                    avoid[2], self.guard.reasons[2] = action
                self.chains.cancel(2, note)
                self.plans.pop(2, None)
                return self._act(note, 0, key)
        if (self.tactics.last_spear and s.get("chapter") == 3 and s.get("phase_byte") == 1
                and 1 in pair and 1 not in avoid and 1 not in self.special.active
                and not self.changban.well.rim_seen and not self.relay.stage and not self.tactics.moves
                and not self.tactics.items.active and not self.tactics.items.pending and not self.summon_follow
                and not self.crowd.active and not self.intercept.active and not self.sweep.rider_cast):
            step = evade_cut(s, combat, motion, 1, self.roster[1])
            if step is not None:
                note = "普通孔明错开长坂跃斩"
                self.chains.cancel(1, note)
                self.plans.pop(1, None)
                avoid[1] = step
                self.guard.reasons[1] = note
        # On the south gate approach a spear charge can catch the last
        # survivor from behind while he is finishing a different soldier.
        # Reading the live lane lets him move before the usual close guard.
        defer_loot = False
        scholar = (s.get("chapter") == 3 and s.get("phase_byte") == 6
                   and self.roster == ROSTER and set(pair) == {1} and not avoid
                   and not self.tactics.items.active and not self.tactics.items.pending
                   and not getattr(self, "summon_follow", None) and self.changban.scholar_alone(s, combat, motion))
        if scholar and not targets and not s.get("enemies") and motion[36]["mode"] == 2:
            # An outside rider can still occupy a combat slot. Only the
            # guards in the room can keep the left exit locked.
            if (not motion[36]["vertical_offset"]
                    and not any(combat.get(k, {}).get("role") == 56 and combat[k].get("hp")
                                for k in range(28, 36))):
                return self._act("血赵云已离场，普通孔明从枪房左侧撤出", LEFT, 0)
        if (self.tactics.last_spear and self.side == "wu" and s.get("phase_byte") == 3
                and s.get("chapter_signal") == 7 and set(pair) == {2}
                and not avoid and not self.special.active and not self.tactics.moves
                and not self.tactics.items.active and not self.tactics.items.pending):
            if not hasattr(self, "stairs"):
                self.stairs = Stairs()
            step = self.stairs.poll(f, s, combat, motion)
            if step is not None:
                self.chains.cancel(2, step[1])
                self.plans.pop(2, None)
                return self._act(step[1], 0, step[0])
        if (self.tactics.last_spear and s.get("chapter") == 5 and s.get("chapter_signal") == 7
                and s.get("phase_byte") == 0 and set(s.get("players") or {}) == {2}
                and 2 in pair and alive(2, pair[2], combat)
                and pair[2].get("lives_with_current") == 1
                and not any(combat.get(k, {}).get("hp") for k in (36, 38, 39))
                and not any(s.get(k) for k in ("boss", "second_boss", "prompt", "transition",
                                              "position_suspended", "pause_combat", "chests"))):
            hero = motion.get(37, {})
            if (s.get("section_signal") == 0 and 0 < (combat[37].get("hp") or 0) <= 24
                    and pair[2].get("weapon_id_hint") == "0x0243" and pair[2].get("gauge_full") == 0
                    and pair[2].get("panel_closed") and not self.tactics.moves and not self.tactics.items.active
                    and not self.tactics.items.pending and not self.special.active and not self.summon_follow):
                if self.guard.close.shield_after_strike(f, 2, hero, avoid.get(2)):
                    avoid[2] = 0
                    self.guard.reasons[2] = "血赵云先收枪，重新判断刀盾兵起手"
                elif self.guard.reasons.get(2) == "松开近身防御" and avoid.get(2) == 0:
                    age = self.guard.close.overlapping_shields(f, 2, hero)
                    if age is not None:
                        avoid[2] = DOWN if age < 4 else UP | A
                        self.guard.reasons[2] = "两名刀盾兵连续出手，血赵云用大鹏展翅反击"
            thrust = self.guard.close.spear_charge(hero)
            defer_loot = thrust is not None
            if (defer_loot and abs(thrust[2]) <= 20 and hero.get("mode") == 2 and not hero["vertical_offset"]
                    and not self.tactics.moves and not self.tactics.items.active
                    and not self.tactics.items.pending and avoid.get(2, 0) in (0, LEFT | C, RIGHT | C)):
                distance, slot, dy = thrust
                target = combat.get(27+slot, {})
                if (distance <= 96 and s.get("section_signal") == 0
                        and 0 < (combat[37].get("hp") or 0) <= 24
                        and 0 < (target.get("hp") or 0) <= 10 and target.get("form") == 58
                        and pair[2].get("weapon_id_hint") == "0x0243"
                        and pair[2].get("gauge_full") == 0 and pair[2].get("panel_closed")):
                    avoid[2] = A
                    self.guard.reasons[2] = "血赵云近身打断残血长枪兵"
                else:
                    # Break ties toward the open lane at the upper boundary.
                    # Once moving off line, reversing can cross a second thrust.
                    upper = (dy == 0 and s.get("section_signal") == 0 and hero["world_y"] <= 188
                             and target.get("role") == target.get("form") == 58 and target.get("hp"))
                    avoid[2] = DOWN if upper or dy < 0 else UP
                    self.guard.reasons[2] = "血赵云错开长枪兵冲刺"
        if (self.tactics.last_spear and s.get("chapter") == 5 and s.get("phase_byte") == 6
                and set(pair) == {2} and not avoid and not self.tactics.moves
                and not self.tactics.items.active and not self.tactics.items.pending
                and 2 not in self.special.active and palace.survivor(s, combat, motion)):
            key = None
            if palace.flanked(s, combat, motion, attacking=True):
                key, note = DOWN, "向下避开南郡两侧长枪和弓兵"
            elif s.get("section_signal") == 4:
                key = self.sweep.poll(f, s, combat, motion, targets, seat=2, guarded=avoid, roles=(53,))
                note = "血赵云用日月双华拦南郡刀兵"
            if key is not None:
                self.chains.cancel(2, note)
                self.plans.pop(2, None)
                return self._act(note, 0, key)
        if (self.tactics.last_spear and set(pair) == {2} and not avoid and not self.tactics.moves
                and not self.tactics.items.active and not self.tactics.items.pending
                and 2 not in self.special.active and hall_pressure(s, combat, motion)):
            note = "南郡殿前，向上避开刀兵起手"
            self.chains.cancel(2, note)
            self.plans.pop(2, None)
            return self._act(note, 0, UP)
        if self.tactics.last_spear and s.get("chapter") == 5 and s.get("phase_byte") == 0:
            if not hasattr(self, "gate_spear"):
                self.gate_spear = GateSpear()
            busy = (set(pair) != {2} or self.tactics.items.active or self.tactics.items.pending
                    or 2 in self.tactics.moves or 2 in self.special.active)
            pads = getattr(self.tactics.items, "last", ())
            action = self.gate_spear.poll(f, s, combat, motion, busy=busy, guarding=bool(avoid),
                                          previous=pads[1] if len(pads) >= 2 else 0,
                                          chain_slot=getattr(self.chains.active.get(2), "slot", None),
                                          close_guard=self.guard.reasons.get(2) == "近身迎击",
                                          reserved=bool(self.plans.get(2) or self.summon_follow or self.relay.stage))
            if action is not None:
                key, note = action
                if ((key == (A | B) or self.gate_spear.counter or self.gate_spear.blade_cover)
                        and self.guard.reasons.get(2) in ("近身迎击", "松开近身防御")):
                    avoid[2], self.guard.reasons[2] = action
                self.chains.cancel(2, note)
                self.plans.pop(2, None)
                return self._act(note, 0, key)
        if self.tactics.last_spear and s.get("chapter") == 4 and s.get("phase_byte") == 10:
            if not hasattr(self, "ship_spear"):
                self.ship_spear = ShipSpear()
            busy = (avoid or self.tactics.items.active or self.tactics.items.pending
                    or 2 in self.tactics.moves or 2 in self.special.active)
            response = self.ship_spear.poll(f, s, combat, motion, pair, targets, busy=busy,
                                            militia=self.tactics.items.stern.intercept,
                                            chain=2 in self.chains.active)
            if response is not None:
                key, note = response
                self.chains.cancel(2, note)
                self.plans.pop(2, None)
                return self._act(note, 0, key)
        if (self.roster == ROSTER and s.get("chapter") == 2 and not self.relay.stage
                and not self.tactics.moves and not self.summon_follow):
            cover.avoid_bomb(s, pair, motion, avoid, self.plans.keys() | self.chains.active.keys(),
                             self.guard.reasons)
        if (self.tactics.last_spear and not avoid and 2 in pair and lone_spear(s, combat)
                and not self.tactics.items.active and not self.tactics.items.pending):
            key = self.sweep.poll(f, s, combat, motion, targets, seat=2, guarded=avoid,
                                  busy=self.chains.active, chibi=True)
            if key is not None:
                self.chains.cancel(2, "日月双华")
                return self._act("血赵云日月双华拦截兵群", 0, key)
        if (self.xiahou_pair is not None and s.get("chapter") == 1 and not self.rematch
                and combat.get(28, {}).get("role") == 29):
            self.xiahou_pair.arrival(s, pair, avoid, motion)
            self.xiahou_pair.evade(self.guard.group, pair, avoid, motion)
        if self.roster == ROSTER and not self.relay.stage:
            self.guard.close.wave.poll(f, s, combat, motion, pair, avoid, self.guard.reasons)
        if s.get("chapter") == 3 and self.roster == ROSTER and not self.tactics.recruit_zhang_he:
            reply = self.last_spear.poll(f, s, combat, motion, pair, targets, avoid)
            if reply is not None:
                key, note = reply
                self.chains.cancel(2, note)
                return self._act(note, 0, key)
        if s.get("chapter") == 3 and self.roster == ROSTER and not avoid:
            action = self.changban.well.survivor(f, s, combat, motion)
            if action is None:
                action = self.changban.regroup(f, s, combat, pair, motion, targets)
            if action is None and all(combat.get(35+i, {}).get("role") == ROLE[i]
                                      and combat[35+i].get("hp") for i in SEATS):
                action = self.changban.poll(f, s, combat, motion, pair)
            if action is not None:
                return self._act(*action)
        if active_gate(s) and not avoid:
            keys = self._cao_entry(f, s, combat, pair, motion)
            if keys is not None:
                return keys
        if self.roster == ROSTER and s.get("chapter") == 2 and not avoid:
            if (s.get("phase_byte") == 6 and self.xinye == "armory"
                    and all(alive(i, s["players"].get(i), combat, self.roster)
                            and motion.get(i+35, {}).get("world_x") is not None
                            and motion[i+35].get("world_y") is not None for i in SEATS)):
                action = self._vault(f, s, motion[36], motion[37], targets)
                if action is not None:
                    return action
            if s.get("phase_byte") == 5 and not any(e["slot"] != 1 for e in targets):
                action = self._street_tail(f, s, combat, motion, targets)
                if action is not None:
                    return action
        stage = s["dam"]["stage"] if active_gate(s) else None
        if stage != self.gate_state:
            self.gate_state, self.gate_since = stage, f
        gate = stage is not None and f - self.gate_since < 300
        if stage is not None and not gate:
            self.route_note = "水闸没有变化，恢复对敌作战"
        keys, labels, taken = [0, 0], [], set()
        boss = next((e for e in targets if e["is_boss"] and e["slot"] == (s["boss"] or {}).get("slot")), None)
        if self.roster == ROSTER and not avoid and not gate:
            combo = self.relay.poll(f, s, pair, boss, not self.plans and not items.fire_room(s), combat, motion)
            if combo is not None:
                self.label = self.relay.stage
                return combo
        else:
            self.relay.cancel()
        free = {i: p for i, p in pair.items() if i not in avoid}
        self.powder.watch_lower = self.xiahou_pair is not None and not self.rematch
        fire = self.powder.decide(f, s, free, boss, combat, motion)
        collectors = {i: p for i, p in free.items() if i not in fire}
        loot = items.allocate(collectors, self.supplies.wanted(s, collectors), targets,
                              powder=s.get("chapter") == 1)
        self.supplies.filter(f, s, free, loot)
        if (self.tactics.last_spear and self.roster == ROSTER and s.get("chapter") == 6
                and len(free) == 2 and not fire and not targets):
            supply = writ(s, combat, motion)
            if supply:
                seat, order = supply
                loot[seat] = order
        if scholar and 1 in loot and not loot[1].get("observed_heal_pixels"):
            loot.pop(1)
        if defer_loot:
            loot.pop(2, None)
        if (self.tactics.last_spear and self.side == "wu" and 2 in loot
                and Foothold.reserve_on_raft(s, combat, loot[2])):
            self.route_note = "油江不追金珠，给神龙古水留格"
            del loot[2]
        if 1 in loot and self.changban.reserve_kongming(free[1], loot[1], s):
            self.route_note = "普通孔明为井下五火神焰扇和神龙古水留格"
            del loot[1]
        if 2 in loot and s.get("chapter") == 3 and self.changban.reserve(free[2], loot[2]):
            self.route_note = "血赵云为红缨梨花枪预留最后一格"
            del loot[2]
        # The first rice ball and the seal can land within one pickup radius.
        seal = loot.get(1, {}).get("item_id") == items.XIAHOU_SEAL
        spare = {i: p for i, p in free.items() if i not in fire and i not in loot
                 and i not in self.plans and i not in self.chains.active and i not in self.special.active}
        boxes = self.field.chest(s, spare, targets, motion) if not gate else {}
        for i in SEATS:
            p = s["players"].get(i)
            if i in avoid or i not in pair or i in fire or i in loot:
                self.plans.pop(i, None)
            if i in avoid:
                key = avoid[i]
                label = self.tactics.moves.get(i, (None, None))[1] or self.guard.reasons.get(i) or (
                    "换线" if key in (UP, DOWN) else "格挡" if key else "松开防御")
            elif i not in pair:
                key = (self.powder.recover(s, i, motion) or self._reenter(f, i, p, s, motion)
                       if alive(i, p, combat, self.roster) else 0)
                label = "回到屏内" if key else "松手"
            elif i in fire:
                key, label = fire[i], self.powder.note or "火焰弹"
            elif i == 2 and seal and not targets:
                self.plans.pop(i, None)
                key, label = 0, f"让{self.names[0]}先取夏侯惇令"
            elif i in loot:
                if loot[i].get("kind") == "seal_refill":
                    key = items.go(p, loot[i]["center_x"], loot[i]["lane_y"], 8, 5)
                    key, label = key or (A if f % 4 == 0 else 0), "取军令状补充降将次数"
                else:
                    key = items.pickup(p, loot[i], f // 4 + i)
                    label = "分配拾取"
            elif i in boxes:
                key, label = boxes[i]
            elif boxes and not targets:
                key, label = 0, "让队友开箱"
            else:
                if i in self.plans:
                    start, action, plan, slot, beat = self.plans[i]
                    idx = (f - start) // beat
                    present = gate if slot == "gate" else any(e["slot"] == slot for e in targets)
                    if action == "格挡后试撞" and (self.guard.group or not boss or boss["slot"] != slot):
                        present = False
                    if action == "落雷术" and idx == 2 and not clear_chest_room(s, p, targets):
                        present = False
                    if idx < len(plan) and present and gate == (slot == "gate"):
                        keys[i-1] = plan[idx]
                        labels.append(action)
                        taken.add(slot)
                        continue
                    self.plans.pop(i)
                if gate:
                    key, label = self._gate(f, s, p, i)
                elif (action := self.chains.obscured(i, s, combat, motion, targets)) is not None:
                    key, label = action
                elif targets:
                    def cost(e):
                        return (items.distance(p, e) + 55 * (e["slot"] in taken) - 110 * e["is_boss"]
                                + 60 * (e["xywh"][3] < 28), e["slot"])
                    # Zhang He enters the fight before a boss bar is reliable.
                    zhang = next((e for e in targets if e["slot"] == 1 and self.roster[i][1] == 13
                                  and combat.get(28, {}).get("role") == 32
                                  and on_line(p, e, 153)), None)
                    e = self.special.target(i, targets) or self.chains.target(i, targets) or zhang or min(targets, key=cost)
                    taken.add(e["slot"])
                    key, label = self._attack(f, s, p, i, e, targets, combat, motion)
                    if (key == A and label == "普通攻击" and type(e.get("slot")) is int
                            and combat.get(27 + e["slot"], {}).get("role") == 55):
                        self._swings[i] = e["slot"]
                else:
                    key, label = self._advance(f, s, p, i)
            keys[i-1] = key
            labels.append(label)
        self.label = labels[0] if self.powder.note and labels == [self.powder.note] * 2 else " / ".join(labels)
        return tuple(keys)

    def _settle_camera(self, f, s):
        """An impact can push the view above zero for just two frames."""
        y = (s.get("camera") or {}).get("y")
        if (s.get("chapter") != 3 or s.get("phase_byte") != 1 or y not in (-2, -1)
                or s.get("pause_combat") or s.get("prompt") or s.get("transition")
                or s.get("position_suspended")):
            self.camera_lift = None
            return s
        prior = getattr(self, "camera_lift", None)
        since = prior[0] if prior and prior[1] == f - 1 else f
        self.camera_lift = since, f
        # Preserve the actual camera and positions in the API. Suspend new
        # combat decisions during the shake only. Never wait for Y to reset.
        return dict(s, pause_combat=True) if f - since < 2 else s

    def decide(self, f, s, combat, motion):
        self._swings = {}
        # The route is opt-in. Seeing the unlock at selection is not enough:
        # first witness Zhao Yun obtain both weapons from normal play.
        if (getattr(self, "halberd", False) and self.roster == ROSTER and self.side == "wu"
                and s.get("chapter") in (3, 4, 5, 6)):
            if __package__:
                from .live_halberd_ship import HalberdRoute
            else:
                from live_halberd_ship import HalberdRoute
            if not hasattr(self, "halberd_route"):
                self.halberd_route = HalberdRoute()
            keys = self.halberd_route.decide(self, f, s, combat, motion)
        else:
            keys = self._base_decision(f, s, combat, motion)
        if self._swings:
            self.guard.close.sent_attacks(f, self._swings, keys)
        return keys

    def _base_decision(self, f, s, combat, motion):
        if self.roster == ROSTER and self.side == "wu" and s.get("chapter") == 6:
            if __package__:
                from .live_endgame import chapter_combat
            else:
                from live_endgame import chapter_combat
            combat = chapter_combat(f, s, combat, motion, self)
        self.enemy_hp = {n-27: {"hp": actor["hp"], "role": actor["role"],
                                "visible": any(e.get("slot") == n-27 for e in s.get("enemies", ()))}
                         for n, actor in combat.items() if 28 <= n <= 35 and actor.get("hp") and "role" in actor}
        self.relay.note = None
        keys = self._controls(f, s, combat, motion)
        gate = getattr(self, "gate_loot", None)
        if gate and self.roster == ROSTER and self.side == "wu" and s.get("chapter") == 5:
            cover = gate.cover(f, s, combat, motion, keys)
            if cover is not None:
                keys, self.label = cover
        ride = getattr(self, "mountain_ride", None)
        if ride and ride.confirmed and s.get("chapter") == 6 and s.get("phase_byte") == 0:
            order = ride.follow(f, s, combat, motion, keys)
            if order is not None:
                self.label, keys = order
        if (self.roster == ROSTER and self.side == "wu" and self.tactics.last_spear
                and s.get("chapter") == 6 and s.get("phase_byte") == 2
                and s.get("section_signal") in (4, 5)):
            if not hasattr(self, "crane_cover"):
                self.crane_cover = CraneCover()
            busy = bool(self.tactics.items.active or self.tactics.items.pending
                        or self.relay.stage or self.summon_follow or self.special.active)
            order = self.crane_cover.poll(f, s, combat, motion, keys, busy=busy)
            if order is not None:
                self.label, keys = order
        if (s.get("chapter") == 6 and s.get("phase_byte") == 2
                and s.get("section_signal") in (4, 5)):
            if not hasattr(self, "crane_meal"):
                self.crane_meal = CraneMeal()
            busy = bool(self.tactics.items.active or self.tactics.items.pending
                        or self.relay.stage or self.summon_follow or self.special.active)
            order = self.crane_meal.poll(f, s, combat, motion, keys, busy=busy)
            if order is not None:
                self.label, keys = order
        if (self.roster == ROSTER and self.side == "wu" and self.tactics.last_spear
                and s.get("chapter") == 6 and s.get("phase_byte") == 4 and s.get("section_signal") == 3):
            if not hasattr(self, "landing_water"):
                self.landing_water = LandingWater()
            busy = bool(self.tactics.items.active or self.tactics.items.pending or self.tactics.moves
                        or self.relay.stage or self.summon_follow or self.special.active or 2 in self.reaction)
            order = self.landing_water.poll(f, s, combat, motion, keys, busy=busy)
            if order is not None:
                self.label, keys = order
        if self.roster == ROSTER and self.side == "wu" and s.get("chapter") == 6:
            if not hasattr(self, "endgame"):
                if __package__:
                    from .live_endgame import Endgame
                else:
                    from live_endgame import Endgame
                self.endgame = Endgame()
            order = self.endgame.poll(f, s, combat, motion, keys, self)
            if order is not None:
                self.label, keys = order
        if (self.roster == ROSTER and self.side == "wu"
                and s.get("chapter") in (5, 6) and s.get("phase_byte") == 2):
            if not hasattr(self, "cure"):
                if __package__:
                    from .live_duo_cure import Cure
                else:
                    from live_duo_cure import Cure
                self.cure = Cure()
            order = self.cure.poll(f, s, combat, motion, keys, self)
            if order is not None:
                keys, self.label = order
        return keys

    def _cooperate(self, f, combat, keys, label):
        # The route owned the controls for this frame. Do not interpret
        # the hand-off as a rewind and forget the paid setup or receipts.
        self.label = label
        self.last_frame = f
        self.previous_hp = {i: combat[35+i]["hp"] for i in SEATS if 35+i in combat}
        self.reaction.clear()
        self.guarded.clear()
        self.plans.clear()
        for seat in SEATS:
            self.chains.cancel(seat, label)
        return keys

    def _controls(self, f, s, combat, motion):
        # A priority guard can return before Items.observe clears last frame's notes.
        self.tactics.events.clear()
        if self.roster == ROSTER:
            occupied = bool(self.tactics.items.active or self.tactics.items.pending or self.tactics.moves
                            or self.special.active or self.summon_follow)
            if getattr(self, "halberd", False) and s.get("chapter") == 3 and s.get("phase_byte") == 1:
                if not hasattr(self, "zhang_halberd"):
                    if __package__:
                        from .live_zhang_halberd import Rematch
                    else:
                        from live_zhang_halberd import Rematch
                    self.zhang_halberd = Rematch()
                move = self.zhang_halberd.poll(f, s, combat, motion, busy=occupied)
                if move is not None:
                    return self._cooperate(f, combat, *move)
            if self.tactics.last_spear:
                if (s.get("chapter"), s.get("phase_byte")) == (3, 1):
                    if not hasattr(self, "second_float"):
                        self.second_float = Rebound()
                    follow = self.second_float.poll(f, s, combat, motion, relay=self.relay)
                    if follow is not None:
                        return self._cooperate(f, combat, *follow)
                if not hasattr(self, "bridge_follow"):
                    self.bridge_follow = Follow()
                follow = self.bridge_follow.poll(f, s, combat, motion, self.relay, busy=occupied)
                if follow is not None:
                    self.bridge.observe(f, s, combat, recruit=False,
                                        rematch=self.special.first_round_over, low_pair=self.special.low_pair)
                    return self._cooperate(f, combat, *follow)
            if self.side == "wu" and s.get("chapter_signal") == 7 and s.get("phase_byte") == 0:
                if not hasattr(self, "gate_loot"):
                    if __package__:
                        from .live_gate_loot import GateLoot
                    else:
                        from live_gate_loot import GateLoot
                    self.gate_loot = GateLoot()
                move = self.gate_loot.poll(f, s, combat, motion, busy=bool(occupied or self.relay.stage))
                if move is not None:
                    return self._cooperate(f, combat, *move)
            collection = self.supplies.poll(f, s, combat, motion, busy=bool(occupied or self.relay.stage))
            if collection is not None:
                return self._cooperate(f, combat, *collection)
            if self.side == "wu" and s.get("chapter") in (4, 5):
                if not hasattr(self, "weapon_routes"):
                    self.weapon_routes = WeaponRoutes()
                route_state = getattr(self, "halberd_route", None)
                self.weapon_routes.held_halberd = bool(
                    route_state and route_state.ship and route_state.ship.equipped(s))
                route = self.weapon_routes.poll(f, s, combat, motion, busy=bool(occupied or self.relay.stage))
                if route is not None:
                    return self._cooperate(f, combat, *route)
            if self.tactics.last_spear and (s.get("chapter") == 3
                    or self.relay.stage and self.relay.name == "张郃"):
                move = self.relay.bridge(f, s, combat, motion, busy=occupied)
                if move is not None:
                    # Keep the opening health/reserve decision through the lift.
                    # After the follow-up Zhang He can already be below the
                    # entry threshold, so observing again then is too late.
                    self.bridge.observe(f, s, combat, recruit=False,
                                        rematch=self.special.first_round_over, low_pair=self.special.low_pair)
                    return self._cooperate(f, combat, move, self.relay.stage)
        if (self.roster == ROSTER and self.side == "wu" and self.tactics.last_spear
                and s.get("chapter_signal") == 6 and s.get("phase_byte") == 8):
            if not hasattr(self, "king_lift"):
                self.king_lift = KingLift()
            busy = bool(self.tactics.items.active or self.tactics.items.pending or self.tactics.moves
                        or self.special.active or self.relay.stage or self.summon_follow)
            pair = self.king_lift.poll(f, s, combat, motion, busy=busy)
            if pair is not None:
                self.label = pair[0]
                return pair[1:]
        if (self.roster == ROSTER and self.side == "wu" and self.tactics.last_spear
                and s.get("chapter") == 6 and s.get("phase_byte") == 0
                and combat.get(28, {}).get("role") in (42, 45)):
            if not hasattr(self, "mountain_ride"):
                self.mountain_ride = MountainRide()
            if not hasattr(self, "mountain_escort"):
                self.mountain_escort = MountainEscort()
            busy = bool(self.tactics.items.active or self.tactics.items.pending
                        or self.tactics.moves or self.relay.stage or self.summon_follow or self.special.active)
            order = self.mountain_escort.poll(f, s, combat, motion, (0, 0), busy=busy)
            if order is None and combat[28]["role"] == 42:
                order = self.mountain_ride.poll(f, s, combat, motion, (0, 0), busy=busy)
            if order is not None:
                self.label, keys = order
                return keys
        if (self.roster == ROSTER and self.side == "wu" and self.tactics.last_spear
                and s.get("chapter") == 5 and s.get("phase_byte") == 0):
            if not hasattr(self, "gate_dragon"):
                self.gate_dragon = GateDragon()
            busy = (self.tactics.items.active or self.tactics.items.pending or self.tactics.moves
                    or self.special.active or self.relay.stage or self.summon_follow)
            dragon = self.gate_dragon.poll(f, s, combat, motion, busy=bool(busy))
            if dragon is not None:
                key, self.label = dragon
                return 0, key
        if self.roster == ROSTER and s.get("chapter") == 3 and s.get("phase_byte") in (2, 3):
            if leave_hut(s, combat, motion):
                self.label = "江夏贼屋出门，向左回桥"
                return LEFT, LEFT
            if not hasattr(self, "river_fight"):
                self.river_fight = RiverFight()
            river = self.river_fight.poll(f, s, combat, motion)
            if river is not None:
                self.label = "江夏对司马懿本体，孔明近打、血赵云接大鹏展翅"
                return river
        if (self.roster == ROSTER and self.side == "wu" and self.tactics.last_spear
                and s.get("chapter") == 6 and s.get("phase_byte") in (0, 2, 4)
                and set(s.get("players") or {}) == {1}):
            if not hasattr(self, "fan_pass"):
                self.fan_pass = FanPass()
            busy = bool(self.relay.stage or self.summon_follow or self.special.active or self.tactics.moves
                        or self.tactics.items.active or self.tactics.items.pending)
            if s.get("phase_byte") == 2:
                if not hasattr(self, "temple_fan"):
                    self.temple_fan = TempleFan()
                order = self.temple_fan.poll(f, s, combat, motion, busy=busy)
                if order is None and s.get("section_signal") in (4, 5):
                    if not hasattr(self, "fan_crane"):
                        self.fan_crane = FanCrane()
                    order = self.fan_crane.poll(f, s, combat, motion, busy=busy)
            else:
                order = self.fan_pass.poll(f, s, combat, motion, busy=busy)
                if combat.get(28, {}).get("role") in (42, 45) and combat[28].get("hp"):
                    if not hasattr(self, "fan_rider"):
                        self.fan_rider = FanRider()
                    order = self.fan_rider.poll(f, s, combat, motion, busy=busy)
                elif not busy and order is None:
                    order = self.fan_pass.crossing(s, combat, motion)
            if order is not None:
                self.label = order[1]
                return order[0], 0
        elif hasattr(self, "fan_pass"):
            del self.fan_pass
            if hasattr(self, "fan_rider"):
                del self.fan_rider
            if hasattr(self, "temple_fan"):
                del self.temple_fan
            if hasattr(self, "fan_crane"):
                del self.fan_crane
        if (self.roster == ROSTER and self.side == "wu" and self.tactics.last_spear
                and s.get("chapter") == 6 and s.get("phase_byte") == 8
                and set(s.get("players") or {}) == {1}):
            if not hasattr(self, "fan_bears"):
                self.fan_bears = FanBears()
            busy = bool(self.relay.stage or self.summon_follow or self.special.active or self.tactics.moves
                        or self.tactics.items.active or self.tactics.items.pending)
            order = self.fan_bears.poll(f, s, combat, motion, busy=busy)
            if order is None:
                if not hasattr(self, "fan_kings"):
                    self.fan_kings = FanKings()
                order = self.fan_kings.poll(f, s, combat, motion, busy=busy)
            if order is not None:
                self.label = order[1]
                return order[0], 0
        hold = getattr(self, "right_hold", None)
        if hold is not None and self.roster == ROSTER:
            order = hold.step(f, s, combat, motion)
            if order is not None:
                keys, self.label = order
                return keys
        if self.roster == ROSTER and (s.get("chapter"), s.get("phase_byte")) == (4, 9):
            if getattr(self, "cabin_return", None) is None:
                self.cabin_return = CabinReturn()
            if self.cabin_return.step(f, s, combat, motion):
                self.label = "吴船右侧双人触边，向左找船头"
                return LEFT, LEFT
        elif getattr(self, "cabin_return", None) is not None and s.get("chapter"):
            self.cabin_return = None
        if (self.roster == ROSTER and self.side == "wei" and s.get("chapter") == 4
                and s.get("phase_byte") in (11, 12) and not self.tactics.items.active
                and not self.tactics.items.pending and not self.tactics.moves):
            crossing = follow_deck_exit(s, combat, motion)
            if crossing is not None:
                self.label = "魏船同伴跳下后，回到出口上方再向下"
                return crossing
        s = self._settle_camera(f, s)
        self.field.observe(f, s, combat, motion)
        self.chains.begin(f, s, combat, motion)
        self.special.begin(f, s, combat, motion)
        self.bridge.observe(f, s, combat, recruit=not self.tactics.last_spear,
                            rematch=self.special.first_round_over, low_pair=self.special.low_pair)
        self.tactics.bridge_refill = self.bridge.enabled and self.bridge.emergency
        self.tactics.bridge_water_only = self.tactics.bridge_refill and self.bridge.cover and not self.bridge.backed
        if self.bridge.enabled:
            self.last_spear.cover = self.bridge.cover
            self.last_spear.fragile = self.bridge.fragile
        elif s.get("chapter") != 3 or s.get("phase_byte") != 1:
            self.last_spear.cover = False
        if not hasattr(self, "summons"):
            self.summons = Summons()
        self.summon_follow = self.summons.tick(f, s, combat, motion, SEATS)
        # A big attack can hide the HUD for a few ticks. Reset from live
        # actors rather than assuming each missing portrait ends the duel.
        spear = getattr(self, "ship_spear", None)
        if (getattr(spear, "recovered", False)
                and ((s.get("chapter"), s.get("phase_byte")) != (4, 10)
                     or combat.get(28, {}).get("role") != 35 or not combat.get(37, {}).get("hp")
                     or any(combat.get(k, {}).get("hp") for k in (36, 38, 39)))):
            spear.recovered = False
        keys = self._decide(f, s, combat, motion)
        if self.roster == ROSTER and (s.get("chapter"), s.get("phase_byte")) == (4, 9):
            cover = cabin_guard(s, combat, motion, keys)
            if cover is not None:
                note = ("甘宁落地，血赵云先挡，错开五火神焰扇普攻" if keys == (A, A)
                        else "孔明仍在倒地，血赵云挡住甘宁拔刀再挑空" if keys[0] == 0
                        else "甘宁起身拔刀，血赵云先挡，避开赤峰剑突进")
                self.chains.cancel(2, note)
                self.label = note
                keys = keys[0], cover
        if self.roster == ROSTER and (s.get("chapter"), s.get("phase_byte")) == (4, 10):
            keys = self._stern_cover(f, s, combat, motion, keys)
            if (self.tactics.last_spear and self.stern.fan_cover and not self.reaction
                    and not self.relay.stage and not self.summon_follow and not self.special.active
                    and not self.guard.air.active and not self.tactics.moves
                    and not self.tactics.items.active and not self.tactics.items.pending):
                steps = self.stern.cover_wakeup(f, s, combat, motion, keys)
                if steps:
                    pads, notes = list(keys), []
                    for seat, (key, label) in steps.items():
                        if pads[seat-1] != key:
                            self.plans.pop(seat, None)
                            self.chains.cancel(seat, label)
                            pads[seat-1] = key
                            notes.append(label)
                    if notes:
                        keys, self.label = tuple(pads), " / ".join(notes)
            # A fire-fan jab during the spear's recovery can lock all three
            # actors on this landing. Recheck the pose, without a timed wait.
            if (keys == (A, 0) and not self.relay.stage and not self.summon_follow
                    and not self.tactics.moves and not self.tactics.items.active
                    and not self.tactics.items.pending and not self.special.active
                    and not self.stern.cast and self.stern.delay_fan(s, combat, motion)):
                self.label = "甘宁落地，五火神焰扇等血赵云收招"
                keys = 0, 0
        if self.roster == ROSTER and s.get("chapter") == 5 and s.get("phase_byte") == 4:
            if not hasattr(self, "cao_cover"):
                self.cao_cover = CaoCover()
            busy = bool(self.relay.stage or self.summon_follow)
            reserved = self.special.active.keys() | self.tactics.moves.keys()
            for use in (self.tactics.items.active, self.tactics.items.pending):
                if use:
                    reserved.add(use.aim.seat)
            steps = self.cao_cover.poll(f, s, combat, motion, busy, reserved)
            for seat, (key, label) in steps.items():
                self.label = label
                keys = tuple(key if i == seat else keys[i-1] for i in SEATS)
        keys = self._street_recovery(s, combat, motion, keys)
        if (self.tactics.last_spear and self.roster == ROSTER and s.get("chapter") == 5
                and s.get("phase_byte") == 0 and hasattr(self, "gate_spear") and not keys[0]
                and not self.relay.stage and not self.summon_follow and not self.special.active
                and not self.guard.air.active and not self.tactics.moves
                and not self.tactics.items.active and not self.tactics.items.pending):
            previous = self.tactics.items.last
            if self.gate_spear.retap(f, s, combat, motion, keys[1], previous[1] if len(previous) > 1 else 0):
                self.label = "周泰续招，松开格挡避免误开道具盘"
                keys = 0, 0
            elif not self.reaction and self.gate_spear.step_into_blast(s, combat, motion, keys[1]):
                self.label = "南郡爆炸仍在脚边，血赵云暂缓前进"
                keys = 0, 0
        if (self.tactics.last_spear and self.roster == ROSTER and s.get("chapter") == 5
                and s.get("phase_byte") == 0 and set(s.get("players", {})) == {1, 2}
                and not self.relay.stage and not self.summon_follow and not self.special.active
                and not self.guard.air.active and not self.reaction and not self.tactics.moves
                and not self.plans and not self.chains.active
                and not self.tactics.items.active and not self.tactics.items.pending):
            if not hasattr(self, "gate_wind"):
                self.gate_wind = GateWind()
            action = self.gate_wind.poll(f, s, combat, motion, keys)
            if action is not None:
                keys = action, keys[1]
                self.label = "周泰拦住血赵云，普通孔明用暴风术截住身后的刀兵"
            else:
                if not hasattr(self, "bolt_pass"):
                    self.bolt_pass = BoltPass()
                step = self.bolt_pass.poll(f, s, combat, motion, keys)
                if step:
                    seat, key = step
                    self.label = self.names[seat-1] + "避开南郡飞箭，队友继续前进"
                    keys = tuple(key if seat == i else keys[i-1] for i in SEATS)
        if (self.roster == ROSTER and self.tactics.last_spear and s.get("chapter") == 5
                and s.get("phase_byte") in (0, 1, 3) and set(s.get("players", {})) == {1}
                and not self.relay.stage and not self.summon_follow and not self.special.active
                and not self.guard.air.active and not self.tactics.moves
                and not self.tactics.items.active and not self.tactics.items.pending):
            if not hasattr(self, "gate_scholar"):
                self.gate_scholar = GateScholar()
            action = self.gate_scholar.poll(f, s, combat, motion)
            if action is None and s["phase_byte"] == 0:
                action = guard_gate(s, combat, motion, keys[0])
            if action is not None:
                key, self.label = action
                self.plans.pop(1, None)
                self.chains.cancel(1, self.label)
                keys = key, keys[1]
        if (self.tactics.last_spear and self.roster == ROSTER and s.get("chapter") == 5
                and s.get("phase_byte") == 0 and hasattr(self, "gate_spear")
                and not self.relay.stage and not self.summon_follow and not self.special.active
                and not self.tactics.items.active and not self.tactics.items.pending and not keys[0]
                and ((not self.tactics.moves and 2 not in self.reaction
                      and keys[1] in (0, LEFT, RIGHT, LEFT | C, RIGHT | C))
                     or (keys[1] == B and 2 in self.tactics.jump.active))):
            dodge = self.gate_spear.evade_arc(s, combat, motion)
            if dodge:
                self.label = "周泰起跳夹击，血赵云错开落点"
                keys = 0, dodge
        if (self.tactics.last_spear and self.roster == ROSTER and s.get("chapter") == 4
                and not self.relay.stage and not self.special.active and not self.summon_follow
                and not self.tactics.moves and not self.tactics.items.active and not self.tactics.items.pending):
            blocking = (self.guard.reasons.get(2) == "骑兵冲刺" and self.reaction.get(2) in (LEFT | C, RIGHT | C))
            escape = self.riding_wave.road_defense(s, combat, motion, blocking=blocking,
                                                   free=not keys[1] & ~(LEFT | RIGHT | UP | DOWN))
            if escape is not None:
                self.plans.pop(2, None)
                key, self.label = escape
                self.chains.cancel(2, self.label)
                keys = 0, key
        if (self.tactics.last_spear and s.get("chapter") == 3 and s.get("phase_byte") == 1
                and not self.special.active and not self.summon_follow and not self.tactics.moves
                and not self.tactics.items.active and not self.tactics.items.pending and not self.relay.stage):
            dodge = self.riding_wave.cross_guard(f, s, combat, motion, keys)
            if dodge is not None:
                keys = dodge, keys[1]
                self.label = "长短冲车夹线，普通孔明松开格挡" if not dodge else "普通孔明用 A+B 避开两辆冲车"
            bursts = self.riding_wave.counter(f, s, combat, motion)
            if bursts:
                keys = tuple(bursts.get(i, keys[i-1]) for i in SEATS)
                self.label = "、".join(str(i)+"P" for i in bursts) + "迎骑兵冲刺用 A+B 解围"
        if (self.tactics.last_spear and s.get("chapter") == 3 and s.get("phase_byte") == 1
                and not self.relay.stage and not self.summon_follow and not self.tactics.items.active
                and not self.tactics.items.pending and 2 not in self.special.active):
            # An unsafe jump is itself a pending movement. Check this cart
            # before committing the jump. finish() cancels a replaced takeoff.
            # The low health after spending A+B on the mounted wave
            # does not describe the original cart approach. Keep its jump.
            block = None
            if 2 not in self.riding_wave.uses:
                block = self.changban.well.screen_cart(f, s, combat, motion, self.guard.reasons.get(2))
            if (not self.tactics.moves and not keys[1] & ~(UP | DOWN | LEFT | RIGHT) and 2 not in self.reaction
                    and self.changban.well.align_runner(s, combat, motion)):
                keys = keys[0], UP
                self.label = self.label.split(" / ")[0] + " / 血赵云先移到井口上方"
            if block is not None:
                keys = keys[0], block
                self.label = self.label.split(" / ")[0] + " / 血赵云站稳迎挡冲车"
        if (self.roster == ROSTER and s.get("chapter") == 3 and s.get("phase_byte") == 0
                and not self.summon_follow and not self.tactics.moves and not self.relay.stage
                and not self.tactics.items.active and not self.tactics.items.pending):
            follow = self.changban.follow_at_door(f, s, combat, motion, self.reaction)
            if follow is not None:
                keys = self._act(*follow)
        if (self.roster == ROSTER and s.get("chapter") == 2 and s.get("phase_byte") == 6
                and not self.summon_follow and not self.tactics.moves and not self.relay.stage):
            keys = self._clear_dragon(f, s, combat, motion, self.reaction, keys)
        if self.summon_follow:
            i, (key, label) = self.summon_follow
            if self.reaction.get(i, key) == key:
                keys = tuple(key if j == i else pad for j, pad in enumerate(keys, 1))
                self.label = label
            else:
                self.summons.active = None
        if (self.tactics.last_spear and self.roster == ROSTER and s.get("chapter") == 3
                and s.get("phase_byte") == 1):
            if not hasattr(self, "cart_pair"):
                self.cart_pair = CartPair()
            if not hasattr(self, "cart_cover"):
                self.cart_cover = CartCover()
            busy = bool(self.relay.stage or self.summon_follow or self.tactics.items.active
                        or self.tactics.items.pending or self.tactics.moves or self.special.active)
            pair = self.cart_pair.poll(f, s, combat, motion, busy=busy)
            if pair is not None:
                if pair == (RIGHT | A, RIGHT | A):
                    self.changban.well.paired_dash = True
                self.label = ("双人迎撞长冲车" if self.cart_pair.attack or not any(pair)
                              else "下路长冲车入场，双人退到上沿留助跑距离")
                keys = pair
            elif not busy:
                steps = self.cart_cover.poll(f, s, combat, motion, keys)
                for seat, (key, label) in steps.items():
                    self.plans.pop(seat, None)
                    self.chains.cancel(seat, label)
                    self.label = label
                    keys = tuple(key if i == seat else keys[i-1] for i in SEATS)
        if self.roster == ROSTER and s.get("chapter") == 5 and s.get("phase_byte") == 7:
            if not hasattr(self, "hammer"):
                self.hammer = Hammer()
            busy = bool(self.relay.stage or self.summon_follow or self.tactics.items.active
                        or self.tactics.items.pending)
            reserved = self.special.active.keys() | self.tactics.moves.keys()
            steps = self.hammer.poll(f, s, combat, motion, keys, busy, reserved)
            for seat, (key, label) in steps.items():
                self.label = label
                keys = tuple(key if i == seat else keys[i-1] for i in SEATS)
        if (self.roster == ROSTER and self.tactics.last_spear and s.get("chapter") == 6
                and s.get("phase_byte") == 8 and not self.tactics.items.active and not self.tactics.items.pending
                and not self.relay.stage and not self.summon_follow and not self.special.active):
            if not self.tactics.moves:
                if not hasattr(self, "bear_chase"):
                    self.bear_chase = BearChase()
                cover = (self.bear_chase.poll(f, s, combat, motion, keys)
                         or bear_cover(s, combat, motion, keys))
                if cover is not None:
                    self.label, keys = cover[0], cover[1:]
            # A queued spear attack can still steal the last hit.
            if hasattr(self, "bears"):
                finish = self.bears.leave_last_hit(f, s, combat, motion, keys)
                if finish is not None:
                    self.label, keys = finish[0], finish[1:]
        if (self.roster == ROSTER and self.side == "wu" and self.tactics.last_spear
                and s.get("chapter") == 5 and s.get("phase_byte") == 3
                and s.get("chapter_signal") == 7 and set(s.get("players") or {}) == {1}
                and (s.get("boss") or {}).get("name") == "孙权"):
            if not hasattr(self, "sun_fan"):
                self.sun_fan = SunFan()
            order = self.sun_fan.poll(f, s, combat, motion)
            if order is not None:
                self.label, keys = order[1], (order[0], 0)
        elif hasattr(self, "sun_fan"):
            del self.sun_fan
        if (self.roster == ROSTER and self.side == "wu" and self.tactics.last_spear
                and s.get("chapter") == 5 and s.get("phase_byte") == 0
                and not self.relay.stage and not self.summon_follow and not self.tactics.moves
                and not self.special.active and not self.tactics.items.active and not self.tactics.items.pending):
            if not hasattr(self, "gate_food"):
                self.gate_food = GateFood()
            exit_keys = self.gate_food.retire(f, s, combat, motion, keys)
            if exit_keys is not None:
                self.label, keys = "周泰败后，夏侯惇退场让普通孔明吃补给", exit_keys
        elif hasattr(self, "gate_food"):
            del self.gate_food
        if (self.roster == ROSTER and self.side == "wu" and self.tactics.last_spear
                and s.get("chapter") == 5 and s.get("phase_byte") in (1, 2, 3)):
            if not hasattr(self, "upper_street"):
                self.upper_street, self.upper_door = UpperStreet(), UpperDoor()
            busy = bool(self.tactics.items.active or self.tactics.items.pending
                        or self.relay.stage or self.summon_follow or self.special.active)
            if s["phase_byte"] == 3:
                if not hasattr(self, "palace_pair"):
                    self.palace_pair = PalacePair()
                if not hasattr(self, "sun_pair"):
                    self.sun_pair = SunPair()
                if not hasattr(self, "sun_left"):
                    self.sun_left = LeftSun()
                if self.sun_pair.start is not None:
                    observers = (self.palace_pair, self.sun_pair)
                elif self.sun_left.start is not None:
                    observers = (self.palace_pair, self.sun_left)
                else:
                    # The openings are mutually exclusive. Never restart the
                    # other one after an interrupted cast or a side change.
                    observers = (self.palace_pair, self.sun_pair, self.sun_left)
            else:
                observers = (self.upper_street, self.upper_door)
            for observer in observers:
                order = observer.poll(f, s, combat, motion, keys, busy=busy)
                if order is not None:
                    self.label, keys = order
        if (self.roster == ROSTER and self.side == "wu" and self.tactics.last_spear
                and s.get("chapter") == 6 and s.get("phase_byte") in (0, 4)):
            if not hasattr(self, "mountain_gate"):
                self.mountain_gate = MountainGate()
            busy = bool(self.tactics.items.active or self.tactics.items.pending
                        or self.relay.stage or self.summon_follow or self.special.active)
            order = self.mountain_gate.poll(f, s, combat, motion, keys, busy=busy)
            if order is None and s.get("section_signal") == 2:
                if not hasattr(self, "pair_board"):
                    self.pair_board = PairBoard()
                order = self.pair_board.poll(f, s, combat, motion, keys, busy=busy)
            if order is None and s.get("phase_byte") == 4 and s.get("section_signal") in (2, 3, 4):
                if not hasattr(self, "raft_evasion") or not hasattr(self.raft_evasion, "leap"):
                    self.raft_evasion = RaftEvasion()
                order = self.raft_evasion.poll(f, s, combat, motion, keys, busy=busy)
            if order is not None:
                self.label, keys = order
        if (self.roster == ROSTER and self.side == "wu" and self.tactics.last_spear
                and s.get("chapter") == 6 and s.get("phase_byte") == 2
                and s.get("section_signal") in (3, 4)):
            if not hasattr(self, "tomb_swords"):
                self.tomb_swords = TombSwords()
            if not hasattr(self, "tomb_lotus"):
                self.tomb_lotus = TombLotus()
            busy = bool(self.tactics.items.active or self.tactics.items.pending
                        or self.relay.stage or self.summon_follow or self.special.active)
            order = self.tomb_lotus.poll(f, s, combat, motion, keys, busy=busy)
            if order is None:
                sword = self.tomb_swords
                casting = not sword.done and sword.bolt and 0 < f - sword.bolt[0] <= 4
                order = sword.poll(f, s, combat, motion, keys, busy=busy)
                if (casting and sword.done and order is None and not busy
                        and hasattr(self, "tomb_entry") and self.tomb_entry.cancel_fan(f, keys[0])):
                    order = "取消落雷术并松开孔明的按键", (0, keys[1])
            if order is not None:
                self.label, keys = order
        if (self.roster == ROSTER and self.side == "wu" and self.tactics.last_spear
                and s.get("chapter") == 6 and s.get("phase_byte") == 2
                and s.get("section_signal") == 5):
            if not hasattr(self, "retreat_food"):
                self.retreat_food = RetreatFood()
            busy = bool(self.tactics.items.active or self.tactics.items.pending
                        or self.relay.stage or self.summon_follow or self.special.active)
            order = self.retreat_food.poll(f, s, combat, motion, keys, busy=busy)
            if order is not None:
                self.label, keys = order
        if (self.roster == ROSTER and self.tactics.last_spear
                and s.get("chapter") == 4 and s.get("phase_byte") == 0):
            if not hasattr(self, "crossing_cover"):
                self.crossing_cover = CrossingCover()
            busy = bool(self.relay.stage or self.summon_follow or self.special.active
                        or self.tactics.moves or self.tactics.items.active
                        or self.tactics.items.pending or self.guard.air.active)
            move = self.crossing_cover.poll(f, s, combat, motion, keys,
                                            guarded=self.reaction, busy=busy)
            if move is not None:
                keys, self.label = move
                self.plans.pop(2, None)
                self.chains.cancel(2, self.label)
        if s.get("chapter") == 2 and s.get("phase_byte") in (0, 2, 5, 6):
            keys = city_opening(self, f, s, combat, motion, keys)
        self.tactics.finish(f, keys)
        self.chains.finish(keys)
        self.special.finish(keys)
        return keys

    def _stern_cover(self, f, s, combat, motion, keys):
        if not hasattr(self, "stern"):
            self.stern = Stern()
        self.stern.observe_ship(f, s, combat, allow_cover=self.tactics.last_spear)
        if set(s["players"]) == {1} or hasattr(self, "ship_scholar"):
            if not hasattr(self, "ship_scholar"):
                self.ship_scholar = ShipScholar()
            action = self.ship_scholar.poll(
                f, s, combat, motion,
                busy=bool(self.relay.stage or self.summon_follow or self.tactics.moves
                          or self.tactics.items.active or self.tactics.items.pending),
                guarded=bool(self.reaction or self.special.active or self.guard.air.active))
            if action is not None:
                key, self.label = action
                self.plans.pop(1, None)
                self.chains.cancel(1, self.label)
                return key, keys[1]
        if (self.tactics.last_spear and not self.relay.stage and not self.tactics.moves
                and not self.summon_follow and not self.tactics.items.active and not self.tactics.items.pending
                and not self.reaction and not self.special.active and not self.guard.air.active):
            step = self.stern.watch_rear(f, s, combat, motion, keys)
            if step is not None:
                seat, key, self.label = step
                if seat == 1:
                    self.plans.pop(1, None)
                    self.chains.cancel(1, self.label)
                    return key, keys[1]
                return 0, key
        else:
            self.stern.flank = None
            self.stern.jab = keys[1] == A
        if (not self.stern.enabled or set(s["players"]) != {1, 2} or self.relay.stage
                or self.tactics.moves or self.summon_follow or self.tactics.items.active
                or self.tactics.items.pending or s.get("transition") or s.get("prompt")
                or s.get("position_suspended") or s.get("pause_combat")):
            return keys
        pair = {i: p for i, p in s["players"].items() if ready(p) and alive(i, p, combat)}
        move = self.stern.poll(f, s, combat, motion, pair, foes(s, combat),
                               self.reaction, self.special.active, busy=False)
        if move is None:
            return keys
        seat, key, label = move
        self.plans.pop(seat, None)
        self.chains.cancel(seat, label)
        self.label = label
        return (key, keys[1]) if seat == 1 else (keys[0], key)

    def _decide(self, f, s, combat, motion):
        if self.last_frame is not None and f != self.last_frame + 1:
            self.relay = Relay()
        room = (s["chapter_signal"], s["phase_byte"], s["section_signal"])
        gap = self.last_frame is not None and f != self.last_frame + 1
        if gap or self.room != room:
            self.stuck.clear()
            self.bottom_seen.clear()
            self.street_trap = 0
            self.returning.clear()
            self.street_progress.clear()
            if gap or s.get("phase_byte") != 5:
                self.street_frames = {"敌兵": 0, "上方": 0, "下方": 0}
            self._release()
            self.powder = items.Powder()
            self.water = FirstBottle()
            if self.xiahou_pair is not None:
                self.xiahou_pair = XiahouPair()
            self.guard.reset()
            self.room = room
            self.travel = None
            if gap:
                self.exit = StreetExit()
            if gap or s.get("phase_byte") != 6:
                self._reset_vault()
            if gap or s.get("phase_byte") != 2:
                self.gate_state = self.gate_since = None
                self.cao_arrival = None
        hp = {i: combat[35+i]["hp"] for i in SEATS if 35+i in combat}
        body = combat.get(28, {})
        xiahou = (s.get("chapter") == 1 and (s.get("boss") or {}).get("name") == "夏侯惇"
                  and body.get("role") == 29)
        self.xiahou_hp = body.get("hp") if xiahou else None
        self.powder.note = None
        hurt = {i for i in hp if not gap and hp[i] < self.previous_hp.get(i, 0)}
        self.previous_hp = hp
        self.last_frame = f
        if (self.roster == ROSTER and self.side == "wu" and self.tactics.last_spear
                and room[:2] == (7, 0) and not self.relay.stage and not self.summon_follow
                and not self.tactics.moves and not self.special.active
                and not self.tactics.items.active and not self.tactics.items.pending):
            if gap or not hasattr(self, "gate_pair"):
                self.gate_pair = GatePair()
            action = self.gate_pair.poll(f, s, combat, motion)
            if action is not None:
                self.reaction.clear()
                for seat in SEATS:
                    self.plans.pop(seat, None)
                    self.chains.cancel(seat, action[0])
                return self._act(*action)
        if (self.roster == ROSTER and room[:2] == (4, 0) and not self.relay.stage
                and not self.tactics.moves and not self.special.active and not self.summon_follow
                and not self.tactics.items.active and not self.tactics.items.pending):
            if gap or not hasattr(self, "river_riders"):
                self.river_riders = RiverRiders()
            action = self.river_riders.poll(f, s, combat, motion)
            if action is not None:
                self.reaction.clear()
                for seat in SEATS:
                    self.plans.pop(seat, None)
                    self.chains.cancel(seat, action[0])
                return self._act(*action)
        if (self.roster == ROSTER and self.side == "wei" and room[:2] == (4, 12)
                and not self.relay.stage and not self.tactics.moves and not self.special.active
                and not self.summon_follow):
            if gap or not hasattr(self, "wei_medicine"):
                self.wei_medicine = WeiMedicine()
            action = self.wei_medicine.poll(f, s, combat, motion, self.tactics.items)
            if action is not None:
                self.reaction.clear()
                for seat in SEATS:
                    self.plans.pop(seat, None)
                    self.chains.cancel(seat, action[1])
                return self._act(action[1], action[0], 0)
        if (self.roster == ROSTER and self.side == "wei" and room[:2] in ((4, 15), (5, 0))
                and not self.tactics.moves and not self.tactics.items.active
                and not self.tactics.items.pending and not self.special.active
                and not self.summon_follow and not self.relay.stage):
            if gap or not hasattr(self, "wei_relay"):
                self.wei_relay = WeiRelay()
            action = self.wei_relay.poll(f, s, combat, motion)
            if action is not None:
                # A failed hand-off must not restart the generic lift immediately.
                if self.wei_relay.start is not None:
                    self.relay.blocked = s["boss"]["name"]
                self.reaction.clear()
                for seat in SEATS:
                    self.plans.pop(seat, None)
                    self.chains.cancel(seat, action[0])
                return self._act(*action)
        if (self.roster == ROSTER and self.tactics.last_spear
                and s.get("chapter") == 6 and s.get("phase_byte") in (1, 2, 4, 8)
                and not self.tactics.moves and not self.tactics.items.active
                and not self.tactics.items.pending and not self.special.active
                and not self.summon_follow and not self.relay.stage):
            if gap or not hasattr(self, "tomb_pair"):
                self.tomb_entry, self.tomb_pair, self.bears = TombEntry(), TombPair(), Bears()
                self.fire_cave_exit, self.crane_loot = FireCaveExit(), CraneLoot()
                self.twin_kings = TwinKings()
            if s["phase_byte"] == 1:
                coordinated = self.fire_cave_exit.poll(f, s, combat, motion)
            elif s["phase_byte"] == 4:
                if gap or not hasattr(self, "bank_exit"):
                    self.bank_exit = BankExit()
                coordinated = self.bank_exit.poll(f, s, combat, motion)
            elif s["phase_byte"] == 2:
                meal = getattr(self, "crane_meal", None)
                self.tomb_pair.fed = bool(meal and meal.receipt)
                coordinated = (self.tomb_entry.poll(f, s, combat, motion)
                               or self.crane_loot.poll(f, s, combat, motion)
                               or self.tomb_pair.poll(f, s, combat, motion))
            else:
                if not hasattr(self, "twin_kings"):
                    self.twin_kings = TwinKings()
                coordinated = (self.bears.poll(f, s, combat, motion)
                               or self.twin_kings.poll(f, s, combat, motion))
            if coordinated is not None:
                self.reaction.clear()
                for seat in SEATS:
                    self.plans.pop(seat, None)
                    self.chains.cancel(seat, coordinated[0])
                return self._act(*coordinated)
        if (self.tactics.last_spear and self.side == "wu" and s.get("chapter") == 6
                and s.get("phase_byte") in (0, 2, 4, 7, 8) and not self.tactics.items.active
                and not self.tactics.items.pending and not self.tactics.moves and not self.summon_follow
                and not self.special.active):
            if gap or not hasattr(self, "foothold"):
                self.foothold = Foothold()
            step = self.foothold.poll(f, s, combat, motion)
            if step is not None:
                self.chains.cancel(2, step[1])
                return self._act(step[1], 0, step[0])
        # A dart block and a short Sun Quan counter are still controller
        # frames. Returning earlier would erase the recorded bridge route
        # and turn a real HP change into an apparent reset.
        if (self.tactics.last_spear and self.side == "wu" and s.get("chapter") == 5
                and s.get("chapter_signal") == 7 and s.get("phase_byte") == 3
                and s.get("section_signal") in (4, 5, 6, 7) and set(s.get("players", {})) == {2}
                and not self.tactics.items.active and not self.tactics.items.pending and not self.tactics.moves
                and not self.summon_follow and not self.special.active):
            if not hasattr(self, "beasts"):
                self.beasts = Beasts()
            player = s["players"][2]
            if (player.get("character_id") == 11 and player.get("lives_with_current") == 1
                    and player.get("weapon_id_hint") == "0x0243" and combat.get(37, {}).get("hp")
                    and combat[37].get("role") == combat[37].get("form") == 13
                    and not any(combat.get(k, {}).get("hp") for k in (36, 38, 39))):
                shot = dart_guard(s, motion, 2)
                if shot is not None:
                    self.chains.cancel(2, "挡住殿前飞矢")
                    return self._act("血赵云迎面格挡飞矢", 0, shot)
            step = self.beasts.poll(f, s, combat, motion)
            if step is None and (s.get("boss") or hasattr(self, "audience")):
                if not hasattr(self, "audience"):
                    self.audience = Audience()
                step = self.audience.poll(f, s, combat, motion)
            if step is not None:
                self.chains.cancel(2, step[1])
                return self._act(step[1], 0, step[0])
        if gap or s.get("chapter") != 1 or s.get("section_signal") == 2:
            self.rematch = False
        if (items.fire_room(s) and s.get("prompt") == "surrender"
                and (s.get("choice_marks") or {}).get("B", 0) >= 2):
            self.rematch = True
        self.reaction = self.guard.poll(f, s, combat, motion, rematch=self.rematch)
        self.bridge.sidestep(combat, motion, self.reaction, self.guard.reasons)
        self.bridge.long_reach(s, combat, motion, self.reaction, self.guard.reasons)
        for i in hurt:
            # A grounded hit can be interrupted. Keep the one-shot burst and
            # its neutral release even on the exact frame it costs health.
            if i not in self.guard.bursting:
                self.reaction.pop(i, None)
            self.plans.pop(i, None)
            self.guarded.pop(i, None)
            self.relay.cancel()
        route = self.exit.poll(s)
        self.route_note = None
        if (self.tactics.last_spear and self.side == "wu" and s.get("chapter_signal") == 7
                and s.get("phase_byte") in (1, 2) and not self.tactics.items.active
                and not self.tactics.items.pending and not self.tactics.moves and not self.summon_follow):
            if gap or not hasattr(self, "upper_exit"):
                self.upper_exit = Upper()
            exit_step = self.upper_exit.poll(f, s, combat, motion,
                                             allow_dodge=not self.reaction and not self.special.active)
            if exit_step is not None:
                return self._act(exit_step[1], 0, exit_step[0])
        busy = self.chains.active.keys() | self.special.active.keys() | self.plans.keys()
        if self.summon_follow:
            busy.add(self.summon_follow[0])
        # At low health keep the spear in range and the controls free for
        # defense. Don't replace a confirmed rider block with a fresh jump.
        if self.special.low_pair and not self.tactics.bridge_water_only:
            busy.update(SEATS)
        blocking = self.special.low_pair and any(
            self.guard.reasons.get(i) == "骑兵冲刺" and k in (LEFT | C, RIGHT | C)
            for i, k in self.reaction.items())
        well = self.changban.well
        refill = (self.roster == ROSTER and not gap and s.get("chapter") == 3
                  and s.get("phase_byte") == 5 and s.get("section_signal") == 4
                  and well.refill_window(f, self.tactics.items))
        moves = self.tactics.poll(
            f, s, combat, motion, self.guard, self.reaction, SEATS, busy=busy, well_exit=refill,
            protected=bool(route or blocking or self.relay.stage or self.changban.switching()
                           or self.changban.well.changing_fan()
                           or self.changban.supplies.item or self.powder.owner is not None))
        self.reaction.update({i: move[0] for i, move in moves.items()})
        if self.summon_follow:
            i, (key, _) = self.summon_follow
            self.reaction.setdefault(i, key)
        if moves and (refill or s.get("pause_combat") or s.get("prompt")):
            return self._act(" / ".join(v[1] for v in moves.values()),
                             *(self.reaction.get(i, 0) for i in SEATS))
        if self.roster == ROSTER:
            if gap or (self.changban.plan is not None and s.get("chapter") in (1, 2)):
                self.changban = Changban()
            self.changban.observe(f, s)
            task = self.changban.priority(f, s, combat, motion, self.reaction)
            if task is not None:
                return self._act(*task)
            if self.changban.switching():
                safe = (s.get("chapter") == 3 and s.get("phase_byte") == 6 and not s.get("transition")
                        and not s.get("prompt") and 2 not in hurt
                        and motion.get(37, {}).get("mode") not in (None, 8)
                        and alive(2, s["players"].get(2), combat, self.roster))
                return self._act(*self.changban.change(f, s, safe))
        # After some chapter-one finishes the fire prompt ends before the
        # section counter wraps from 3 or 4 to 0. Use the dialogue at
        # the origin as the anchor, not the previous room's counter.
        section = s.get("section_signal")
        early = ((s.get("camera") or {}).get("x") == 0
                 and (self.prompt == "dialogue" or self.opening_at is not None))
        start = (s.get("chapter") == 2 and s.get("phase_byte") == 0
                 and (section == 0 or early) and not s.get("boss"))
        if gap or s.get("chapter") == 1:
            self.opening_at = None
            self.opening_seen = False
            self.roof_at = self.armory_at = None
            self.xinye_fire = None
        if s.get("chapter") == 2:
            if s.get("phase_byte") == 4 or s.get("xinye_fire") is True:
                self.xinye_fire = True
            elif s.get("phase_byte") == 6 or (self.xinye_fire is None and s.get("xinye_fire") is False
                                              and self.opening_seen and self.opening_at is None):
                self.xinye_fire = False
        if not start:
            self.opening_at = None
        elif (not self.opening_seen and self.prompt == "dialogue" and not s.get("prompt")
              and not gap and (s.get("camera") or {}).get("x") == 0):
            self.opening_seen = True
            self.opening_at = f
        if s.get("prompt") != self.prompt:
            self.prompt, self.since = s.get("prompt"), f
        if self.roster == ROSTER:
            self.boarding, step = board_crew(self.boarding, s, combat, motion)
            if step and not self.reaction:
                return self._act(*step)
        if self.prompt:
            self._release()
            self.label = "对话" if self.prompt == "dialogue" else "双人投票"
            if ship_choice(s):
                wu = "选吴船，争取赤峰剑" if 1 in s["players"] else "选吴船"
                self.label = wu if self.side == "wu" else "追击曹军，走魏线"
            passed = (self.prompt == "dialogue" and not self.tactics.recruit_zhang_he
                      and zhang_waiting(s, combat, motion))
            if passed:
                self.tactics.offer.dialogue = self.since
                self.label = "张郃首败，保留神龙古水"
            return election(s, f - self.since, self.side, survivor=passed)
        if (s.get("horse_race") or {}).get("stage") == "running":
            self._release()
            self.label = "赛马"
            return (A if f % 6 < 3 else 0,) * 2
        if s["transition"] or not s.get("chapter"):
            self._release()
            if self.roster == ROSTER:
                if hasattr(self, "twin_kings"):
                    self.twin_kings.quiet_frame(f, s, combat)
                split = DeckDefense.entry_split(s, combat, motion)
                if split:
                    self.label = "骑兵已冲入画面，两席上下错线"
                    return split
            self.label = "过场"
            return NEUTRAL
        panel = self.powder.panel(f, s)
        if panel is not None:
            self._release()
            self.label = "核对道具栏"
            return panel
        exit_keys = self._leave_street(f, s, combat, motion) if not self.reaction else None
        if exit_keys is not None:
            return exit_keys
        if s["pause_combat"]:
            self._release()
            self.label = "观察切场"
            return NEUTRAL
        pair = {i: p for i, p in s["players"].items() if i in SEATS and i not in hurt
                and alive(i, p, combat, self.roster) and ready(p)}
        if route is not None and not self.reaction:
            self._release()
            self.label = "新野上行"
            if (self.roster != ROSTER and self.exit.world_x is not None
                    and motion and s.get("chapter") == 2):
                # A clipped sprite may disappear while both feet and the alley
                # are still readable. The far lip is narrower than the arrow.
                def enter(i):
                    actor = motion.get(35 + i, {})
                    if (actor.get("world_x") is None or actor.get("mode") != 2
                            or not alive(i, s["players"].get(i), combat, self.roster)):
                        return 0
                    dx = self.exit.world_x - actor["world_x"]
                    return UP if abs(dx) <= 5 else RIGHT if dx > 0 else LEFT
                return enter(1), enter(2)
            return tuple(self.exit.align(f, i, motion.get(35+i, {}), route[i-1])
                         if i in pair or (alive(i, s["players"].get(i), combat, self.roster)
                                          and s["players"][i].get("clipped_edge")) else 0
                         for i in SEATS)
        if start and not self.reaction:
            keys = self._xinye(f, s, combat, pair, motion)
            if keys is not None:
                return keys
        self._counter(f, s, combat, motion, pair)
        counter = any(plan[1] == "格挡后试撞" for plan in self.plans.values())
        opening = self.water.poll(f, s, pair, combat, motion, self.reaction or counter)
        if opening is not None:
            self.plans.clear()
            self.guarded.clear()
            self.label = self.water.note
            return opening
        targets = foes(s, combat)
        position = ((s.get("camera") or {}).get("x"), bool(targets), bool(s["drops"]))
        if position != self.travel:
            self.travel, self.travel_from = position, f
        keys = self._ordinary(f, s, combat, pair, targets, self.reaction, motion)
        refilled = getattr(self.tactics, "rider_refilled", False)
        if (self.tactics.last_spear and (refilled or cover_spear(s, combat))
                and (s.get("chapter"), s.get("phase_byte"), s.get("section_signal")) == (4, 0, 0)
                and set(pair) == {1, 2} and not self.summon_follow and not self.relay.stage
                and not self.tactics.moves and not self.tactics.items.active
                and not self.tactics.items.pending and not self.special.active):
            wave = self.sweep.poll_riders(f, s, combat, motion, guarded=self.reaction,
                                          reach=290 if refilled else 238)
            if wave is not None:
                self.chains.cancel(2, "日月双华拦截骑兵")
                self.plans.pop(2, None)
                self.label = self.label.split(" / ")[0] + " / 血赵云日月双华拦截赤壁道骑兵"
                keys = keys[0], wave
            elif (self.roster == ROSTER and 2 not in self.reaction
                  and not keys[1] & ~(LEFT | RIGHT | UP | DOWN)):
                escape = self.riding_wave.high_throw(s, combat, motion)
                if escape is not None:
                    self.chains.cancel(2, "避让骑兵抛物")
                    self.plans.pop(2, None)
                    self.label = self.label.split(" / ")[0] + " / 血赵云贴地避让骑兵抛物"
                    keys = keys[0], escape
        if (self.tactics.last_spear and s.get("chapter") == 3 and not self.relay.stage
                and not self.tactics.moves and not self.summon_follow
                and not self.tactics.items.active and not self.tactics.items.pending
                and not self.crowd.active and not self.intercept.active):
            wave = self.sweep.cover_partner(f, s, combat, motion, pair, self.reaction)
            if wave is not None:
                self.plans.pop(2, None)
                self.chains.cancel(2, "日月双华拦截骑兵")
                self.crowd.retry = max(self.crowd.retry, f + 72)
                self.label = self.label.split(" / ")[0] + " / 血赵云日月双华拦截同向骑兵"
                keys = keys[0], wave
        if (self.tactics.last_spear and s.get("chapter") == 4 and s.get("phase_byte") == 0
                and not self.tactics.moves and not self.summon_follow and not self.relay.stage
                and not self.tactics.items.active and not self.tactics.items.pending and not self.special.active):
            intercept = self.intercept.poll(f, s, combat, motion, pair, self.reaction)
            if intercept is not None:
                self.plans.pop(1, None)
                self.chains.cancel(1, "赤壁道落雷术拦截骑兵")
                self.label = "普通孔明落雷术拦截赤壁道骑兵"
                keys = intercept, keys[1]
        if self.tactics.last_spear and s.get("chapter") == 4 and s.get("phase_byte") in (7, 10):
            if not hasattr(self, "deck"):
                self.deck = DeckDefense()
            busy = (self.tactics.moves or self.summon_follow or self.relay.stage
                    or self.tactics.items.active or self.tactics.items.pending or self.special.active)
            result = self.deck.poll(f, s, combat, motion, pair, self.reaction, busy=busy)
            if result is not None:
                seat, pad, self.label = result
                self.chains.cancel(seat, self.label)
                self.plans.pop(seat, None)
                keys = (pad, 0) if seat == 1 else (0, pad)
            elif (not busy and set(pair) == {1, 2} and 2 not in self.reaction
                  and not s.get("exit_hint")):
                back = self.deck.keep_distance(s, combat, motion)
                if back:
                    note = "血赵云退开水兵飞扑，留出普通孔明迎击的距离"
                    self.chains.cancel(2, note)
                    self.plans.pop(2, None)
                    self.label = self.label.split(" / ")[0] + " / " + note
                    keys = keys[0], back
        # A low-health party can face two converging waves before the exit.
        # Crowd confirms nearby bodies again before B and keeps two full bars.
        if (self.roster == ROSTER and s.get("chapter") == 2 and s.get("phase_byte") == 5
                and s.get("section_signal") in (2, 3)
                and 1 in pair and not self.relay.stage and not self.tactics.moves
                and not self.summon_follow and not self.tactics.items.active
                and not self.tactics.items.pending and not s.get("exit_hint")):
            assist = self.crowd.poll(f, s, combat, motion, 1, self.reaction)
            if assist is not None:
                self.plans.pop(1, None)
                keys = assist, keys[1]
                self.label = "普通孔明落雷术解围 / " + self.label.split(" / ")[-1]
        if self.tactics.last_spear and s.get("chapter") == 3 and s.get("phase_byte") == 1:
            snow = self.snow.poll(f, s, combat, motion, pair, targets,
                                  1 in self.reaction or 1 in self.special.active or self.relay.stage
                                  or self.tactics.moves or self.tactics.items.active or self.tactics.items.pending)
            if snow is not None:
                self.plans.pop(1, None)
                self.chains.cancel(1, "暴雪术拦孟获")
                self.label = "普通孔明暴雪术对孟获"
                keys = snow, keys[1]
        if self.bridge.enabled:
            assist = self.bridge.poll(f, s, combat, motion, pair, targets, self.reaction,
                                      self.special.active, busy=self.relay.stage or self.tactics.moves)
            if assist:
                seat, pad, label = assist
                self.plans.pop(seat, None)
                self.chains.cancel(seat, label)
                self.label = label
                keys = (pad, keys[1]) if seat == 1 else (keys[0], pad)
        # The bridge timer keeps running through successive infantry waves.
        # The boss can be in a live slot well before the nameplate appears.
        if (self.roster == ROSTER and s.get("chapter") == 3 and s.get("phase_byte") == 1
                and s.get("section_signal") == 4 and self.changban.survivor == 2
                and set(pair) == {2} and not combat.get(36, {}).get("hp")
                and not (s.get("well") or {}).get("adou")
                and not any(28 <= k <= 35 and a.get("role") in (32, 41) and a.get("hp")
                            for k, a in combat.items())):
            sweep = self.sweep.poll(f, s, combat, motion, targets, seat=2,
                                    guarded=self.reaction, busy=self.chains.active)
            if sweep is not None:
                self.chains.cancel(2, "日月双华拦截追兵")
                self.plans.pop(2, None)
                self.label = "松手 / 血赵云日月双华拦截追兵"
                keys = keys[0], sweep
        # Before and during the rescue the escort and the weapon chest own
        # Kongming's budget. The following road admits a defensive cast.
        if (self.roster == ROSTER and s.get("chapter") == 3 and s.get("phase_byte") == 1
                and 1 in pair and not self.changban.well.rim_seen
                and f >= getattr(getattr(self.changban, "formation", None), "cover_until", 0)):
            intercept = None
            if (not self.relay.stage and not self.tactics.moves and not self.summon_follow
                    and not self.tactics.items.active and not self.tactics.items.pending
                    and not self.crowd.active):
                intercept = self.intercept.poll(f, s, combat, motion, pair, self.reaction)
            if intercept is not None:
                self.plans.pop(1, None)
                self.chains.cancel(1, "落雷术拦截骑兵")
                self.crowd.retry = f + 300
                keys = intercept, keys[1]
                self.label = "普通孔明落雷术拦截骑兵 / " + self.label.split(" / ")[-1]
            else:
                assist = self.crowd.poll(f, s, combat, motion, 1, self.reaction)
                if assist is not None:
                    self.plans.pop(1, None)
                    keys = assist, keys[1]
                    self.label = "普通孔明落雷术解围 / " + self.label.split(" / ")[-1]
        if self.reaction:
            keys = tuple(self.reaction.get(i, keys[i-1]) for i in SEATS)
        if self.changban.walker and s.get("phase_byte") == 0 and s.get("section_signal") == 0:
            safe = list(keys)
            for i in SEATS:
                reach = 295 if i == 1 and i in self.plans and self.plans[i][1] == "迎风掸尘" else 105
                if self.changban.crosses_escort(f, pair.get(i), keys[i-1], reach):
                    safe[i-1] = 0 if i in self.guard.bursting else safe[i-1] & ~A
                    self.route_note = f"{self.names[i-1]}收手，避开老人撤离方向"
            keys = safe
        # A can pick up the stack at the attacker's feet even when the
        # allocator already refused it. Make room before attacking again.
        safe = list(keys)
        for i, key in enumerate(keys, 1):
            if i not in pair or not key & A:
                continue
            p = pair[i]
            for drop in s["drops"]:
                if (drop.get("center_x") is None or drop.get("lane_y") is None
                        or not on_line(p, drop, 20)):
                    continue
                if drop.get("item_id") == items.WATER and items.quantity(p, items.WATER):
                    # Only an explicit last-survivor pickup may stack a bottle.
                    # Keep blocking accidental pickups during attacks or revivals.
                    if (i == 2 and key == A and self.changban.well.solo_water_at == f
                            and set(s["players"]) == {2} and not combat.get(36, {}).get("hp")):
                        continue
                    safe[i-1] = 0
                elif (i == 1 and self.roster == ROSTER and not key & B
                      and self.changban.reserve_kongming(p, drop, s)):
                    safe[i-1] = UP if p["lane_y"] >= 165 else DOWN
                    self.plans.pop(i, None)
                    self.route_note = "普通孔明让开脚下投掷物，为井下两件留格"
        if (self.roster == ROSTER and s.get("chapter") == 3 and s.get("phase_byte") == 1
                and not self.relay.stage and not self.summon_follow and not self.crowd.active
                and not self.tactics.items.active and not self.tactics.items.pending):
            covered = road_cover(s, combat, motion, self.reaction, self.guard.reasons, tuple(safe))
            if covered != tuple(safe):
                self.label = "长短冲车交叉，向下错线" if s.get("road_carts") else "挡住骑兵迎面挥击"
                return covered
            if (self.tactics.last_spear and not self.changban.well.rim_seen
                    and not self.intercept.active and not self.special.active
                    and 1 not in self.reaction and not self.reaction.get(2)
                    and not safe[0] & ~(A | LEFT | RIGHT | UP | DOWN)
                    and self.sweep.give_room(f, s, combat, motion, pair)):
                self.plans.pop(1, None)
                self.chains.cancel(1, "让出骑兵落点")
                self.label = "孔明让出骑兵落点 / " + self.label.split(" / ")[-1]
                return 0, safe[1]
        if (self.roster == ROSTER and s.get("chapter") == 2 and s.get("phase_byte") == 5
                and not self.relay.stage and not self.tactics.moves and not self.summon_follow
                and any(0 < (combat.get(n, {}).get("hp") or 0) <= 24 for n in (36, 37))):
            turned = cover.turn_for_sweep(f, s, pair, self.guard.pulses, tuple(safe))
            if turned != tuple(safe):
                self.label = "弓兵远处起手，先转身再格挡"
                return turned
        if (self.roster == ROSTER and s.get("chapter") == 2 and s.get("phase_byte") == 2
                and not self.relay.stage and not self.tactics.moves and not self.summon_follow):
            bodies = getattr(self.guard.close, "bodies", ())
            pads = tuple(safe)
            # Finishing a basic shield block can delay the response to Cao Ren.
            # Reserve this for a vulnerable pair on the approach.
            if (any(0 < (combat.get(n, {}).get("hp") or 0) <= 24 for n in (36, 37))
                    and not any(combat.get(k, {}).get("role") == 26 and combat[k].get("hp")
                                for k in range(28, 36))):
                pads, self.shield = sustain(f, s, motion, pair, bodies, pads, self.shield)
            else:
                self.shield = {}
            if pads != tuple(safe):
                self.label = "刀盾兵挥刀中段，维持原方向格挡"
                return pads
            result = pincer(s, combat, motion, pair, bodies, pads)
            if result != pads:
                self.label = "曹仁与长枪兵夹击，错开脚线"
                return result
            result = rear(s, combat, motion, pair, bodies, self.reaction, pads)
            if result != pads:
                self.label = "面对曹仁，避开身后长兵直刺"
                return result
            if (not self.guard.air.active and not self.tactics.items.active
                    and not self.tactics.items.pending):
                result = crossed_leap(s, combat, motion, pair, bodies, self.reaction, pads)
                if result != pads:
                    for seat in SEATS:
                        if result[seat-1] != pads[seat-1]:
                            self.chains.cancel(seat, "先挡刀盾兵夹跳")
                            self.plans.pop(seat, None)
                    self.label = "刀盾兵两面夹跳，先挡正面"
                    return result
                protected = {i for i in self.reaction
                             if not self.guard.reasons.get(i, "").startswith("曹仁跳劈")}
                result = self.low_hop.poll(f, s, combat, motion, pads, protected)
                follow = self.low_hop.follow(f, s, combat, motion, result, protected,
                                             self.tactics.items.wait)
                if follow != result:
                    for seat in SEATS:
                        if result[seat-1] == A and not follow[seat-1]:
                            self.chains.cancel(seat, "刚挡下跳劈，防横枪")
                            self.plans.pop(seat, None)
                    self.label = "破闸后先挡追击，不抢普攻"
                    return follow
                if result != pads:
                    self.label = "曹仁跳劈受阻，错线或格挡"
                    return result
        return tuple(safe)
