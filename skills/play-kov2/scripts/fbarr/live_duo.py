"""Local China 204 N duo controller. Every decision consumes only the current observation."""
if __package__:
    from . import live_items as items
    from .live_armory import Armory, walk
    from .live_chain import Chains, HERO
    from .live_special import BossSpecial
    from .live_deity import Summons
    from .live_tactics import Tactics
    from .live_field import Field
    from .live_longban import Changban
    from .live_combo import Crowd, Relay, can_spend, motion_a, on_line, toward
    from .live_water import FirstBottle
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from .reactions import Defense, StreetExit, face_left, inward, ready
else:
    import live_items as items
    from live_armory import Armory, walk
    from live_chain import Chains, HERO
    from live_special import BossSpecial
    from live_deity import Summons
    from live_tactics import Tactics
    from live_field import Field
    from live_longban import Changban
    from live_combo import Crowd, Relay, can_spend, motion_a, on_line, toward
    from live_water import FirstBottle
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


def election(s, age):
    if s["prompt"] == "dialogue":
        return (A if age % 18 < 4 else 0, 0)
    key = B if s["prompt"] == "surrender" else A
    voted = (s.get("choice_marks") or {}).get("B" if key == B else "A", 0)
    if voted >= 2:
        return NEUTRAL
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

    def __init__(self, xinye="armory"):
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
        self.street_frames = {"敌兵": 0, "上方": 0, "下方": 0}
        self.street_progress = {}
        self.guard, self.exit = Defense(self.roster, breakout=True), StreetExit()
        self.tactics = Tactics(mission=True, recruit_zhang_he=True)
        self.powder, self.relay = items.Powder(), Relay()
        self.water = FirstBottle()
        self.chains = Chains()
        self.crowd = Crowd()
        self.enemy_hp = {}
        self.field = Field()
        self.special = BossSpecial()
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
            move = self.chains.engage(s, combat, motion, i, e, crowded=len(targets) >= 3)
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
        if s.get("chapter") == 2 and s.get("phase_byte") == 5:
            # The two rows of spiked barricades are scenery, absent from enemies.
            for x, y, w, h, pal, flip, shape in s.get("sprites", ()):
                if (w, h, pal, shape) != (128, 86, 8, 0x78BF9C):
                    continue
                if (8 <= x + 64 - p["center_x"] <= 100
                        and abs(y + 74 - p["lane_y"]) <= 22):
                    self.route_note = "前方有木栅栏，向前连按 A"
                    return RIGHT | (A if (f // 4 + i) % 2 else 0), "攻击木栅栏"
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
        if s.get("chapter") == 3 and self.roster == ROSTER and not avoid:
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
        fire = self.powder.decide(f, s, free, boss, combat, motion)
        loot = items.allocate({i: p for i, p in free.items() if i not in fire}, s["drops"], targets)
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
                else:
                    key, label = self._advance(f, s, p, i)
            keys[i-1] = key
            labels.append(label)
        self.label = labels[0] if self.powder.note and labels == [self.powder.note] * 2 else " / ".join(labels)
        return tuple(keys)

    def decide(self, f, s, combat, motion):
        self.enemy_hp = {n-27: {"hp": actor["hp"], "role": actor["role"],
                                "visible": any(e["slot"] == n-27 for e in s.get("enemies", ()))}
                         for n, actor in combat.items() if 28 <= n <= 35 and actor.get("hp") and "role" in actor}
        self.field.observe(f, s, combat, motion)
        self.chains.begin(f, s, combat, motion)
        self.special.begin(f, s, combat, motion)
        if not hasattr(self, "summons"):
            self.summons = Summons()
        self.summon_follow = self.summons.tick(f, s, combat, motion, SEATS)
        keys = self._decide(f, s, combat, motion)
        if self.summon_follow:
            i, (key, label) = self.summon_follow
            if self.reaction.get(i, key) == key:
                keys = tuple(key if j == i else pad for j, pad in enumerate(keys, 1))
                self.label = label
            else:
                self.summons.active = None
        self.tactics.finish(f, keys)
        self.chains.finish(keys)
        self.special.finish(keys)
        return keys

    def _decide(self, f, s, combat, motion):
        self.relay.note = None
        if self.last_frame is not None and f != self.last_frame + 1:
            self.relay = Relay()
        room = (s["chapter_signal"], s["phase_byte"], s["section_signal"])
        gap = self.last_frame is not None and f != self.last_frame + 1
        if gap or self.room != room:
            self.stuck.clear()
            self.bottom_seen.clear()
            self.street_progress.clear()
            if gap or s.get("phase_byte") != 5:
                self.street_frames = {"敌兵": 0, "上方": 0, "下方": 0}
            self._release()
            self.powder = items.Powder()
            self.water = FirstBottle()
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
        if gap or s.get("chapter") != 1 or s.get("section_signal") == 2:
            self.rematch = False
        if (items.fire_room(s) and s.get("prompt") == "surrender"
                and (s.get("choice_marks") or {}).get("B", 0) >= 2):
            self.rematch = True
        self.reaction = self.guard.poll(f, s, combat, motion, rematch=self.rematch)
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
        busy = self.chains.active.keys() | self.special.active.keys() | self.plans.keys()
        if self.summon_follow:
            busy.add(self.summon_follow[0])
        moves = self.tactics.poll(
            f, s, combat, motion, self.guard, self.reaction, SEATS, busy=busy,
            protected=bool(route or self.relay.stage or self.changban.switching()
                           or self.changban.supplies.item or self.powder.owner is not None))
        self.reaction.update({i: move[0] for i, move in moves.items()})
        if self.summon_follow:
            i, (key, _) = self.summon_follow
            self.reaction.setdefault(i, key)
        if moves and (s.get("pause_combat") or s.get("prompt")):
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
        if self.prompt:
            self._release()
            self.label = "对话" if self.prompt == "dialogue" else "双人投票"
            return election(s, f - self.since)
        if (s.get("horse_race") or {}).get("stage") == "running":
            self._release()
            self.label = "赛马"
            return (A if f % 6 < 3 else 0,) * 2
        if s["transition"] or not s.get("chapter"):
            self._release()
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
            return tuple(route[i-1] if i in pair or (alive(i, s["players"].get(i), combat, self.roster)
                         and s["players"][i].get("clipped_edge")) else 0 for i in SEATS)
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
        # Before and during the rescue the escort and the weapon chest own
        # Kongming's budget. The following road admits a defensive cast.
        if (self.roster == ROSTER and s.get("chapter") == 3 and s.get("phase_byte") == 1
                and 1 in pair and not self.changban.well.rim_seen):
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
                    safe[i-1] = 0
                elif (i == 1 and self.roster == ROSTER and not key & B
                      and self.changban.reserve_kongming(p, drop, s)):
                    safe[i-1] = UP if p["lane_y"] >= 165 else DOWN
                    self.plans.pop(i, None)
                    self.route_note = "普通孔明让开脚下投掷物，为井下两件留格"
        return tuple(safe)
