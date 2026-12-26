"""C 模式开场威胁。只看当前及此前的数据，不读未来按键或受击帧。"""
from __future__ import annotations

from dataclasses import dataclass, replace

if __package__:
    from .pgm import LEFT, RIGHT, UP, DOWN, B, C
else:
    from pgm import LEFT, RIGHT, UP, DOWN, B, C


# 204 手选页自左向右。角色编号与剧情章节、头像编号、玩家席位都无关。
GRID = ((29, 24, 41, 45), (26, 33, 32, 35, 38, 43, 23, 28),
        (9, 22, 44, 39, 31, 30, 37, 36))
NAMES = {
    29: "夏侯惇", 24: "程昱", 41: "孟获", 45: "步战孟优",
    26: "曹仁", 33: "张辽", 32: "张郃", 35: "甘宁", 38: "吕蒙", 43: "沙摩柯",
    23: "司马懿", 28: "夏侯渊", 9: "孙权", 22: "曹操", 44: "左慈", 39: "徐晃",
    31: "许褚", 30: "牛金", 37: "黄盖", 36: "周泰", 40: "普通吕布", 42: "骑象孟优", 46: "真吕布", 64: "木人",
}
# 地面接近预警，范围是本机样本的保守起点，不能当作判定框。
NEAR = {
    41: (75, 17, "俯身前冲"), 45: (84, 17, "横叉靠近"),
    33: (86, 22, "双刃接近"), 35: (67, 20, "贴近抢攻"),
    38: (76, 20, "双刀接近"), 43: (101, 25, "爆炸起手前接近"),
    28: (78, 21, "双刀冲近"), 39: (75, 20, "巨斧贴近"),
    31: (41, 11, "挺腹前撞"), 36: (83, 16, "双刀连挥"),
}
LU_BU_THUNDER = frozenset((0x3DE92B, 0x3DEDAD, 0x3DF22F, 0x3DF6BB))
LU_BU_RAISE = frozenset((0x3DFB3D, 0x3DFFFB, 0x3E05A0))
BLOCK_SPARKS = (0x580010, 0x58003A, 0x580060)
# Stable crouching body sprite and height in HUD order. The two variants
# share each pose. Ignore the brief transition when deciding to stand.
CROUCH = ((0xB2E1, 60), (0x5942D, 54), (0x96979, 59), (0xD6677, 54),
          (0xFC62E, 62), (0x12EBDB, 57), (0x14E1F9, 54), (0x180BFD, 54),
          (0x1A8BAE, 66))


@dataclass(frozen=True)
class Response:
    source: int
    key: int
    hold: int
    reason: str
    priority: int
    run: bool = False


def marks(sprites):
    """观察挡击亮斑。亮斑可能属于队友，仍要核对朝向、座位、实血和后续。"""
    return [(x, y) for x, y, w, h, pal, flip, shape in sprites
            if pal == 4 and shape in BLOCK_SPARKS]


def _together(body, rider):
    """Only a confirmed enemy rider alongside Lu Bu can close the upper lane."""
    return (rider is not None and abs(rider["world_x"] - body["world_x"]) <= 55
            and abs(rider["world_y"] - body["world_y"]) <= 16)


def _response(slot, role, body, hero, age, shapes, *, paired=False, wood=False, isolated=False, charged=False,
              rider=None):
    x = body["world_x"] - hero["world_x"]
    y = body["world_y"] - hero["world_y"]
    z, mode = body["vertical_offset"], body["mode"]
    side = RIGHT if x > 0 else LEFT
    label = NAMES[role] + " "

    def evade(reason, *, key=DOWN, hold=30, priority=2):
        # 当前 C 模式场地世界纵坐标约 168 到 230。已脱离纵深范围时不折返。
        if hero["world_y"] >= 216 and key == DOWN:
            if y < -17:
                return None
            key = UP
        if hero["world_y"] <= 176 and key == UP:
            if y > 17:
                return None
            key = DOWN
        return Response(slot, key, hold, label + reason, priority)

    def block(reason, hold=22):
        if abs(x) < 6:
            return evade(reason + "，重叠时错线")
        return Response(slot, side | C, hold, label + reason, 1)

    if isolated and role == 43 and mode == 3 and 0x44465E in shapes and abs(y) <= 26:
        return evade("远处起爆，向前穿过旧位置", key=side, hold=40, priority=0)
    if role in NEAR and mode in (2, 3) and not z:
        reach, lane, reason = NEAR[role]
        if isolated and role == 31:
            reach, lane = 114, 18
        if abs(x) <= reach and abs(y) <= lane:
            if isolated and role in (45, 31, 36) and 52 < abs(x) and y < -5:
                return evade(reason + "，向前下方错开", key=side | DOWN, hold=48)
            return evade(reason)
    elif role == 29:
        if mode == 3 and 0x298876 in shapes and abs(x) <= 202 and abs(y) <= 15:
            return block("横扫起手，朝枪尖挡", 32)
        if mode == 3 and body.get("attack_group") == 6 and abs(x) <= 90 and abs(y) <= 16:
            return evade("贴近抓取，离开原脚线")
        if mode == 2 and -114 <= x <= -80 and abs(y) <= 10 and not z:
            return evade("从左侧重新对线")
        if mode == 3 and abs(y) <= 13:
            group = body.get("attack_group")
            if group in (1, 4, 5) and 65 <= abs(x) <= 175:
                return evade("旋身或远冲，离开攻击线")
            if group in (2, 3) and 12 <= abs(x) <= (180 if group == 2 else 104):
                return block("枪尖逼近")
    elif role == 24:
        casting = mode == 3 and 0x245712 in shapes
        if paired:
            if wood and casting and age < 5 and abs(x) < 235:
                return evade("木人仍在，避开后续追击", hold=36, priority=0)
            # 双首领进场时木人可能在脚下同时出现。先用走步预警，没看到就等抬手。
            approach = (mode == 2 and 0x23D892 in shapes and x > 240
                        and 434 <= body["world_x"] <= 448 and body["world_y"] <= 176)
            if approach or casting and not wood and 19 <= age <= 20:
                if not approach and abs(y) <= 12 and abs(x) > 185:
                    return block("与召唤者同线，挡住落点", 32)
                return Response(slot, side | B, 32, label + (
                    "进场走步预判，跳离原位" if approach else "抬手召木人，跳离原位"), 0)
        elif (isolated and not wood and 0x23D708 in shapes and abs(x) > 260
              and mode == 2 and y < -14):
            return Response(slot, side | B, 30, label + "进场逼近，跳离木人落点", 0)
        elif casting and 12 <= age <= 23:
            return evade("抬手召木人，离开原位置", hold=26, priority=0)
    elif role == 64 and abs(y) <= 16 and abs(x) <= 94:
        if mode == 1 and abs(x) <= 22:
            return evade("从脚下出现", hold=24, priority=0)
        if mode == 3:
            return block("木刺")
    elif role == 26 and mode == 3 and abs(y) <= 22 and 80 <= abs(x) <= 185 and (
            0x25889D in shapes or 0x25CDAB in shapes):
        return evade("短跃接横枪，先避枪尖", priority=0)
    elif role in (26, 32) and mode == 3 and z <= -100 and abs(x) <= 37 and abs(y) <= 20:
        return evade("已移到头顶，避开落点", priority=0)
    elif role == 23 and mode == 3 and abs(y) <= 25 and 0x22B002 in shapes:
        return evade("抬手放电，错开脚线")
    elif role == 9 and mode == 3 and 0x1B3C90 in shapes and abs(x) <= 133 and abs(y) <= 26:
        return evade("压低兵器，脱离地面火柱")
    elif role == 22 and mode == 3 and z <= -40 and abs(x) <= 178 and abs(y) <= 25:
        return evade("举剑升空，避开下劈")
    elif role == 44 and mode == 3 and z < -40 and 10 < abs(x) < 268 and abs(y) <= 23:
        return block("骑鹤俯冲，朝鹤头挡", 32)
    elif role == 30 and mode == 2 and not z:
        if isolated and -182 <= x < -45 and -16 <= y < -6:
            return evade("身后回钩，向远离钩子的方向换线", hold=33)
        if -182 <= x < -65 and -10 <= y <= 3:
            return evade("绕后回钩，避开反复穿刺", key=UP, hold=33)
    elif (role == 42 and mode == 3 and 0x418897 in shapes and hero["world_y"] >= 216
          and abs(x) <= 165 and abs(y) <= 18):
        return evade("下沿遇战象抬脚，向上避开踩踏", key=UP, hold=40, priority=0)
    elif role == 40:
        if (mode == 3 and abs(x) > 200 and abs(y) <= 16
                and (not LU_BU_RAISE.isdisjoint(shapes) or 0x3E2982 in shapes)):
            if (_together(body, rider) and rider["mode"] == 3
                    and rider["world_y"] <= hero["world_y"] <= 200):
                return evade("骑象孟优封上路，向下避开冰斩", hold=43, priority=0)
            return evade("远处起跳前抬手，先避开冰斩", key=UP, hold=56, priority=0)
        if charged and mode == 2:
            return block("指人后收手，朝来敌挡雷", 25)
        if mode == 3 and 0x3D20DC in shapes and abs(x) < 145 and abs(y) < 18:
            return block("飞踢逼近", 23)
        if mode == 6 and abs(x) < 140 and abs(y) < 20:
            return evade("绕后抓取，离开原脚线", hold=32, priority=0)
    elif role == 46:
        away = LEFT if side == RIGHT else RIGHT
        if mode == 3 and abs(x) >= 255 and abs(y) < 12 and 0x3E2982 in shapes:
            return Response(slot, away, 62, label + "同线飞戟，向远处跑", 0, run=True)
        if mode == 3 and not LU_BU_THUNDER.isdisjoint(shapes):
            if (_together(body, rider) and abs(x) > 330 and hero["world_y"] > 213
                    and hero.get("center_x") is not None and abs(hero["center_x"] - 224) > 153):
                return Response(slot, UP, 36, label + "两敌并排追雷，贴边时先纵向脱离", 0)
            if (_together(body, rider) and rider["mode"] == 2
                    and -16 <= y <= -5 and 180 <= hero["world_y"] <= 200):
                far_run = abs(x) >= 300 and 0x3DE92B in shapes
                # Resume after a tracking gap only while the elephant leads.
                ahead = abs(rider["world_x"] - hero["world_x"]) < abs(x) - 10
                if far_run or (ahead and 195 <= abs(x) <= 245 and 0x3DF22F in shapes):
                    return Response(slot, side, 41, label + "骑象孟优并排，向前跑开追雷", 0, run=far_run)
            return Response(slot, side | UP, 36, label + "追雷起手，离开原位置", 0)
        if mode == 6 and 170 <= abs(x) <= 222 and abs(y) <= 18:
            return Response(slot, away | B, 64, label + "闪现同线，跳离戟尖", 0)
        if mode == 3 and abs(x) < 125 and abs(y) <= 42 and not LU_BU_RAISE.isdisjoint(shapes):
            return Response(slot, away | B, 36, label + "仰身抬手，跳出近身地刺", 0)
    elif role == 37 and mode == 3 and abs(x) < 138 and abs(y) <= 37:
        return evade("分身逼近，退出包围圈")
    return None


@dataclass(frozen=True)
class _Watch:
    mode: int
    hp: int
    charged: bool
    jumping: bool
    since: int
    action: Response | None


def _followup(slot, role, body, hero, shapes, old, base, held, *, rider=None):
    """An opponent can start a new attack before the first guard has expired."""
    if hero["mode"] != 2 or hero["vertical_offset"]:
        return None
    mode, py = body["mode"], hero["world_y"]
    before = old.mode if old else None
    x = body["world_x"] - hero["world_x"]
    y = body["world_y"] - py
    toward, away = (RIGHT, LEFT) if x > 0 else (LEFT, RIGHT)
    # World x includes scrolling. Only screen x tells us how much room remains.
    sx = hero.get("center_x")

    def avoid(key, duration, reason):
        return Response(slot, key, duration, NAMES[role] + " " + reason, 0)

    def near_wall(direction):
        return sx is not None and (sx >= 335 if direction == RIGHT else sx <= 113)

    # A distant charge can turn into a jumping ice strike without a mode change.
    # Do not replace an escape already in progress with a stationary guard.
    if role == 46 and mode == 3 and not held and not base:
        z = body["vertical_offset"]
        if 0x3D8E1B in shapes and -70 <= z <= -55 and 80 <= abs(x) <= 160 and abs(y) <= 12:
            return avoid(toward | C, 24, "同线半空举戟，朝来处挡冰劈")
        if not z and abs(y) <= 15:
            if (rider and py >= 216 and 0x3DD6C6 in shapes and 70 <= abs(x) <= 140
                    and rider["world_y"] <= py - 50 and sx is not None and not near_wall(away)):
                return avoid(UP | away, 20, "冰劈后雷光再起，沿空隙斜退")
            if 0x3D20DC in shapes and abs(x) <= 145:
                return avoid(toward | C, 20, "飞踢追击，面向来脚格挡")
            if 0x3D47F7 in shapes and abs(x) <= 185:
                return avoid(toward | C, 20, "横戟追击，面向戟尖格挡")
    if before == mode:
        # The pose can outlast the jump startup. Correct the first jump only.
        if (role == 46 and mode == 3 and 0x3DFB3D in shapes and abs(x) <= 18
                and not held and base & B and not old.jumping):
            vertical = DOWN if py < 192 else UP
            if near_wall(LEFT) or near_wall(RIGHT):
                horizontal = LEFT if near_wall(RIGHT) else RIGHT
                return avoid(horizontal | vertical | B, 60, "近身蓄力，朝场内避开")
        return None
    released = mode == 2 and before == 3 and old.charged
    if role == 40:
        if released and abs(x) <= 200:
            if base & C and base & toward and abs(y) <= 20:
                return None
            return avoid(DOWN if py <= 176 or y < 0 else UP, 32, "收手后错线避开雷击")
        if mode == 3 and 0x3D17A5 in shapes and abs(x) < 128 and abs(y) <= 14:
            return avoid(UP if y > 0 else DOWN, 24, "飞踢后出拳，离开拳路")
        if mode == 3 and 0x3D6AFD in shapes and abs(x) <= 135 and abs(y) <= 20:
            return avoid(DOWN if py <= 176 else UP, 34, "近身抬戟，避开跳劈")
        return None

    if released:
        if (_together(body, rider) and rider["mode"] == 3 and 95 <= abs(x) <= 260 and -17 <= y <= 0
                and py <= 200 and base == toward):
            return avoid(DOWN, 40, "收手时象牙迎面逼近，下移错线")
        if (rider and rider["mode"] == 2 and abs(rider["world_x"] - body["world_x"]) <= 75
                and rider["world_y"] <= py - 18 and py >= 216 and 110 <= abs(x) <= 200
                and abs(y) <= 12 and sx is not None and not near_wall(away)):
            return avoid(away, 74, "下沿遇追雷，沿空侧退开两位首领")
        if abs(x) <= 45:
            if near_wall(toward):
                return avoid(away | (UP if py > 176 else DOWN) | B, 42, "收手时靠墙，向场内移")
            return avoid(toward | B, 42, "近身收手，横向越过对手")
        if py <= 176:
            return avoid(toward | DOWN | B, 76, "上沿收手，斜向场内避开追雷")
        if y <= -15 and py >= 205:
            return avoid(away | UP | B, 76, "下沿收手，斜退避开追劈")
        return avoid(toward | UP | B, 76, "指人后收手，斜向避开延迟雷击")
    if mode == 3:
        if not LU_BU_THUNDER.isdisjoint(shapes) and py <= 176:
            return avoid(DOWN, 54, "上沿遇追雷，下移离开原位")
        if 0x3DFB3D in shapes and abs(x) <= 225 and not held:
            if abs(x) >= 125 and abs(y) <= 20 and py >= 216:
                if (rider and y > 15 and rider["world_y"] <= py - 32
                        and (rider["world_x"] - hero["world_x"]) * x < 0):
                    return None  # Outside the blade lane. Do not walk into the elephant.
                return avoid(UP, 32, "下沿仰身追劈，向上腾开")
            if 30 <= abs(y) <= 44 and 181 <= py <= 216:
                return avoid((DOWN if y < 0 else UP) | B, 41, "斜向抬手追劈，拉开纵距")
    if mode == 6 and old and 0x3CE75C in shapes and py >= 205 and abs(y) <= 18:
        edge = sx is not None and (sx + x <= 2 or sx + x >= 446)
        if 90 <= abs(x) <= 265 and (edge or abs(x) > 225):
            return avoid(UP, 36, "下沿同线伸戟，先向上避开")
    if old and (mode == 6 or mode == 2 and before == 6) and abs(x) <= 45 and abs(y) <= 20:
        return avoid(UP if py > 181 else DOWN, 21, "贴身闪现或收戟，先拉开纵距")
    if mode == 6 and old and 165 <= abs(x) <= 225 and abs(y) <= 18:
        if (rider and (rider["world_x"] - hero["world_x"]) * x < 0
                and abs(rider["world_x"] - hero["world_x"]) <= 155 and abs(rider["world_y"] - py) <= 15):
            return avoid(DOWN if py < 208 else UP, 29, "闪现夹击，纵向避开戟尖和战象")
        if near_wall(away):
            return avoid(UP if py > 192 else DOWN, 21, "同线闪现，靠墙时转向场内")
        if rider and held and old.action.key == away:
            return None  # Already retreating. Avoid restarting with a second jump.
        return avoid(away | B, 42, "同线闪现，按新朝向远离戟尖")
    return None


class BossGuard:
    """Each enemy has its own tell. Holds and cooldowns belong to a single seat."""

    def __init__(self):
        self.actors = {}
        self.charged = set()
        self.active = {}
        self.busy = {}
        self.until = {}
        self.follow = {}
        self.lu = set()
        self.kneeling = {}
        self.sprites = ()
        self.halberd = {}

    def forget(self, seat):
        self.kneeling.pop(seat, None)
        self.busy.pop(seat, None)
        for key in [key for key in self.follow if key[0] == seat]:
            self.follow.pop(key)
        for pair in [key for key in self.until if key[0] == seat]:
            self.until.pop(pair)

    def observe(self, frame, state, combat, motion):
        self.sprites = state.get("sprites", ())
        self.shapes = {row[6] for row in self.sprites}
        self.halberd = {27+e["slot"]: e.get("shape") for e in state.get("enemies", ())
                         if type(e.get("slot")) is int and combat.get(27+e["slot"], {}).get("form") == 46}
        visible = {e.get("slot") for e in state.get("enemies", ())}
        current, track = {}, {}
        for slot in range(28, 36):
            actor = combat.get(slot, {})
            body = motion.get(slot)
            role = actor.get("role")
            if not body or not actor.get("hp") or role not in NAMES:
                continue
            old = self.actors.get(slot)
            if old and old[0] != role:
                old = None
            mode = body["mode"]
            # During an edge cast the wide sprite may be clipped and absent from
            # the compact enemy list. Require the matching shape, role and mode.
            clipped = role in (40, 46) and mode == 3 and (
                0x3E2982 in self.shapes or not LU_BU_RAISE.isdisjoint(self.shapes)
                or not LU_BU_THUNDER.isdisjoint(self.shapes))
            seen = frame if slot - 27 in visible or clipped else old[3] if old else None
            # 飞出画面的首领可以在原位置落下。旧的实血槽不能单独当作首领在场。
            if seen is None or frame - seen > 100:
                continue
            start = old[2] if old and old[1] == mode else frame
            track[slot] = (role, mode, start, seen)
            current[slot] = role, body, frame-start
        self.after_charge = {s for s in self.charged if s in current and current[s][0] == 40
                             and current[s][1]["mode"] == 2}
        self.charged = {s for s, (role, body, _) in current.items()
                        if role == 40 and body["mode"] == 3 and not LU_BU_THUNDER.isdisjoint(self.shapes)}
        self.lu = {slot for slot, (role, _, _) in current.items() if role in (40, 46)}
        self.follow = {key: v for key, v in self.follow.items() if key[1] in self.lu
                       and self.actors[key[1]][0] == track[key[1]][0]}
        self.actors, self.active = track, current
        self.heroes = [motion[k] for k in range(36, 40) if k in motion and combat.get(k, {}).get("hp")]
        self.paired = sum(role != 64 for role, _, _ in current.values()) > 1
        self.wood = any(role == 64 for role, _, _ in current.values())
        self.rider = next((body for role, body, _ in current.values() if role == 42), None)
        self.until = {key: end for key, end in self.until.items()
                      if frame < end and key[1] in current and current[key[1]][0] == key[2]}

    def _stones(self, frame, seat, hero, hp, style):
        """Crouch on the raised halberd, get up only from an observed crouch."""
        char, index = hero.get("character_id"), hero.get("sprite_index")
        if (type(char) is not int or not 0 <= char < 18 or type(index) is not int
                or not 0 <= index < len(self.sprites) or hero.get("open_panel")
                or hero.get("form_hint") or not style.grounded(hero)
                or len(self.lu) != 1 or self.paired):
            self.kneeling.pop(seat, None)
            return
        slot = next(iter(self.lu))
        role, enemy, _ = self.active[slot]
        row = self.sprites[index]
        source = self.halberd.get(slot)
        low = (row[6], row[3]) == CROUCH[char % 9]
        attempt = self.kneeling.get(seat)
        if attempt:
            since, target, life, owner = attempt
            age = frame - since
            if (role != 46 or slot != target or hp != life or char != owner
                    or source is None or age >= 130 or (age >= 9 and not low)):
                self.kneeling.pop(seat)
                return
            if enemy["mode"] == 2 and low:
                self.kneeling.pop(seat)
                return Response(slot, B, 1, "真吕布收戟，确认蹲姿后起身", 0)
            return Response(slot, DOWN | B if age < 3 else 0, 1, "真吕布横戟蓄力，下跪避开飞石", 0)
        # The initial pose is shared with other moves. Require the actual
        # grounded transition and the separated lanes tested in C mode.
        if (role == 46 and source in (0x3DFFFB, 0x3E05A0) and not low
                and enemy["mode"] == 3 and enemy.get("vertical_offset") == 0
                and 100 <= abs(enemy["world_x"] - hero["world_x"]) <= 235
                and 43 <= abs(enemy["world_y"] - hero["world_y"]) <= 100):
            self.kneeling[seat] = frame, slot, hp, char
            return Response(slot, DOWN | B, 1, "真吕布横戟蓄力，下跪避开飞石", 0)

    def react(self, frame, seat, hero, hp, style):
        stones = self._stones(frame, seat, hero, hp, style)
        if stones is not None:
            self.busy.pop(seat, None)
            return stones
        plan = self._first(frame, seat, hero, hp, style)
        if not self.lu:
            return plan
        # Keep the existing parry and its recovery current, even if another
        # threat interrupts its output. Tracks belong to individual pairs.
        choices = []
        for slot in self.lu:
            role, body, _ = self.active[slot]
            key = seat, slot
            old = self.follow.get(key)
            if old and old.hp != hp:
                # Do not restart an interrupted dodge on the same attack pose.
                self.follow[key] = _Watch(body["mode"], hp, False, False, frame, None)
                continue
            held = old and old.action and frame < old.since + old.action.hold
            base = plan.key if plan and plan.source == slot else 0
            action = _followup(slot, role, body, hero, self.shapes, old, base, held, rider=self.rider)
            since = frame
            if not action and held:
                action, since = old.action, old.since
                if action.key & C and bool(action.key & LEFT) != (body["world_x"] < hero["world_x"]):
                    action = None
            self.follow[key] = _Watch(body["mode"], hp, not LU_BU_THUNDER.isdisjoint(self.shapes),
                                      bool(base & B), since, action)
            if action:
                if action.key & B and frame >= since + 4:
                    action = replace(action, key=action.key & ~B)
                choices.append((abs(hero["world_x"] - body["world_x"]), slot, action))
        return min(choices)[-1] if choices else plan

    def _first(self, frame, seat, hero, hp, style):
        if seat in self.busy:
            end, hit_points, role, plan = self.busy[seat]
            source = self.active.get(plan.source)
            valid = source and source[0] == role and frame < end and hp == hit_points
            if valid and plan.key & C:
                left = source[1]["world_x"] < hero["world_x"]
                valid = left == bool(plan.key & LEFT)
            if valid:
                if plan.run and 4 <= frame - end + plan.hold < 7:
                    return replace(plan, key=0)
                if plan.key & B and frame >= end - plan.hold + 4:
                    return replace(plan, key=plan.key & ~B)
                return plan
            self.busy.pop(seat)
        if not style.grounded(hero):
            return None
        # A long diagonal crosses both lanes. Keep shorter responses when someone
        # is fighting alongside this seat or another boss can intercept the run.
        isolated = not self.paired and sum(
            abs(other["world_x"]-hero["world_x"]) <= 160 and abs(other["world_y"]-hero["world_y"]) <= 56
            for other in self.heroes) == 1
        candidates = []
        for slot, (role, body, age) in self.active.items():
            if (seat, slot, role) in self.until:
                continue
            plan = _response(slot, role, body, hero, age, self.shapes,
                             paired=self.paired, wood=self.wood, isolated=isolated, charged=slot in self.after_charge,
                             rider=self.rider)
            if plan:
                candidates.append((plan.priority, abs(body["world_x"]-hero["world_x"]), slot, plan))
        if not candidates:
            return None
        _, _, slot, plan = min(candidates)
        if {p.key for *_, p in candidates} >= {LEFT | C, RIGHT | C}:
            plan = Response(slot, UP if hero["world_y"] > 200 else DOWN, 20, "两侧夹攻，先换线", 0)
        role = self.active[slot][0]
        self.busy[seat] = (frame+plan.hold, hp, role, plan)
        self.until[seat, slot, role] = frame+plan.hold+style.recover+16
        return plan
