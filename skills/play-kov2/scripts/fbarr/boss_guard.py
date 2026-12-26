"""C 模式开场威胁。只看当前及此前的数据，不读未来按键或受击帧。"""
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
    31: "许褚", 30: "牛金", 37: "黄盖", 36: "周泰", 40: "普通吕布", 46: "真吕布", 64: "木人",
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


def _response(slot, role, body, hero, age, shapes, *, paired=False, wood=False, isolated=False, charged=False):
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
    elif role == 40:
        if (mode == 3 and abs(x) > 200 and abs(y) <= 16
                and (not LU_BU_RAISE.isdisjoint(shapes) or 0x3E2982 in shapes)):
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
            return Response(slot, side | UP, 36, label + "追雷起手，离开原位置", 0)
        if mode == 6 and 170 <= abs(x) <= 222 and abs(y) <= 18:
            return Response(slot, away | B, 64, label + "闪现同线，跳离戟尖", 0)
        if mode == 3 and abs(x) < 125 and abs(y) <= 42 and not LU_BU_RAISE.isdisjoint(shapes):
            return Response(slot, away | B, 36, label + "仰身抬手，跳出近身地刺", 0)
    elif role == 37 and mode == 3 and abs(x) < 138 and abs(y) <= 37:
        return evade("分身逼近，退出包围圈")
    return None


class BossGuard:
    """Each enemy has its own tell. Holds and cooldowns belong to a single seat."""

    def __init__(self):
        self.actors = {}
        self.charged = set()
        self.active = {}
        self.busy = {}
        self.until = {}

    def forget(self, seat):
        self.busy.pop(seat, None)
        for pair in [key for key in self.until if key[0] == seat]:
            self.until.pop(pair)

    def observe(self, frame, state, combat, motion):
        self.shapes = {row[6] for row in state.get("sprites", ())}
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
        self.actors, self.active = track, current
        self.heroes = [motion[k] for k in range(36, 40) if k in motion and combat.get(k, {}).get("hp")]
        self.paired = sum(role != 64 for role, _, _ in current.values()) > 1
        self.wood = any(role == 64 for role, _, _ in current.values())
        self.until = {key: end for key, end in self.until.items()
                      if frame < end and key[1] in current and current[key[1]][0] == key[2]}

    def react(self, frame, seat, hero, hp, style):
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
                             paired=self.paired, wood=self.wood, isolated=isolated, charged=slot in self.after_charge)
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
