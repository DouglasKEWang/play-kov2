"""《群雄争霸》N 模式物资建议，仅读取调用方提供的队伍、路线和库存。

stock 逐项写成「席位:物品:当前数量」，例如 1:神龙古水:1 和 3:火焰弹:2。
没填的格子是未知，明确填 0 表示目前没有。lost 只表示该局已无法补救的条件。
fire_target 是首关招降火弹预算，设为 0 可略过这项预算。数字不代表实测阈值。
"""
from collections.abc import Iterable
from unicodedata import normalize

WATER, FIRE, HERB, SMOKE, PEARL = "古水", "燃烧弹", "芸香", "烟雾弹", "金珠"
ALIASES = {
    "古龙水": WATER, "神龙古水": WATER, "神农古水": WATER, "神龍古水": WATER, "神農古水": WATER,
    "火焰弹": FIRE, "火弹": FIRE, "燃燒彈": FIRE, "火焰彈": FIRE, "火彈": FIRE,
    "薤叶芸香": HERB, "菲叶芸香": HERB, "解毒草": HERB, "薤葉芸香": HERB,
    "煙霧彈": SMOKE, "毒气桶": SMOKE,
}
ITEMS = (WATER, FIRE, HERB, SMOKE, PEARL)
TRUE_HALBERD, SPEAR = "真·方天画戟", "红缨梨花枪"
BLADE, BOW = "凤翔烈阳刀", "天火双煞弓"
FAN, ICE = "五火神焰扇", "天罡劈水扇"


def _inventory(seats, stock, lost):
    if isinstance(stock, (str, bytes)) or not isinstance(stock, Iterable):
        raise ValueError("库存应为多项，如 1:古水:1 3:火焰弹:2")
    result = {}
    for spec in stock:
        fields = normalize("NFKC", spec).split(":") if isinstance(spec, str) else []
        if len(fields) != 3:
            raise ValueError("库存须写成 席位:物品:数量，如 3:古水:1")
        who, name, count = (v.strip() for v in fields)
        if who not in ("1", "2", "3", "4") or int(who) not in seats:
            raise ValueError("库存席位不在本队，请用实际席位数字 1 至 4")
        seat, item = int(who), ALIASES.get(name, name)
        if item not in ITEMS:
            raise ValueError("未知库存物品 " + name + "，支持 " + "、".join(ITEMS))
        if len(count) != 1 or count not in "0123456789":
            raise ValueError("每席库存请填 0 到 9 的整数，未知则省略整项")
        value = int(count)
        if value and item in lost:
            raise ValueError(item + " 已标记无法补救，不能同时填正数库存")
        if result.get((seat, item), value) != value:
            raise ValueError(f"{seat}P 的{item}数量互相冲突，别名算同一物品")
        result[seat, item] = value
    return result


def _state(values, target):
    """仅把明确报过的单件计入，不把未取的场景资源当作现货。"""
    if sum(n or 0 for n in values) >= target:
        return "ready"
    return "unknown" if None in values else "short"


class _Plan:
    def __init__(self, team, seats, goals, lost, selections, offers, stock, fire_target):
        if not 1 <= len(team) == len(seats) <= 4 or len(set(seats)) != len(seats):
            raise ValueError("队伍和席位应当一一对应")
        if any(type(s) is not int or not 1 <= s <= 4 for s in seats):
            raise ValueError("实际席位须为 1 到 4 的整数")
        if type(fire_target) is not int or not 0 <= fire_target <= 9:
            raise ValueError("首关火弹预算应为 0 到 9 的整数")
        self.role = dict(zip(seats, team))
        self.seats = tuple(seats)
        self.goals, self.offers = set(goals), set(offers)
        self.lost = {ALIASES.get(x, x) for x in lost}
        self.route = selections
        self.count = _inventory(seats, stock, self.lost)
        self.fire_target = fire_target
        self.actions, self.warnings, self.reserves = [], [], []
        self.water_holder = None
        self.fire_plan = None

    def amount(self, seat, item):
        return self.count.get((seat, item))

    def best(self, item, seats=None):
        """已知有货优先，其次为尚未核对者，平局按调用方顺序。"""
        if seats is None:
            seats = self.seats
        return max(seats, key=lambda s: self.amount(s, item) or
                   (0 if self.amount(s, item) is None else -1), default=None)

    def first(self, *names):
        return next((s for s, name in self.role.items() if name in names), None)

    def add(self, chapter, seat, item, action):
        self.actions.append(dict(chapter=chapter, seat=seat, item=item, action=action))

    def reserve(self, chapter, seat, item, count, status, purpose):
        self.reserves.append(dict(chapter=chapter, seat=seat, item=item, count=count,
                                  status=status, purpose=purpose))

    def water(self):
        need = self.offers & self.goals & {TRUE_HALBERD, "张郃"}
        if WATER in self.lost:
            if self.goals & {TRUE_HALBERD, "张郃"}:
                self.reserve(3, None, WATER, 1, "lost", "救起张郃")
                self.warnings.append("古水已无补给，放弃张郃复战与真戟。普通方天画戟不用水。")
            return
        amounts = {s: self.amount(s, WATER) for s in self.seats}
        single = [s for s, n in amounts.items() if n == 1]
        full = [s for s, n in amounts.items() if n and n > 1]
        empty = [s for s, n in amounts.items() if n == 0]
        maybe = [s for s, n in amounts.items() if n is None]
        holder = self.water_holder = (single or full or empty or maybe)[0]
        second = next((s for s in empty + maybe if s != holder), None)
        if full:
            self.warnings.append("、".join(f"{s}P" for s in full) +
                                 " 已叠古水。204 实测 B+C 整叠丢出，换人捡仍是一叠。优先交单瓶，缺气且有两瓶时可先 D 一次，复查余一瓶。")
        early = "夏侯惇" not in self.lost
        intro = "天亮前撞夏侯惇一次取首瓶。" if early and not (single or full) else ""
        if len(self.seats) > 1:
            intro += "前两瓶分人拿，"
            intro += f"{second}P 空手才接第二瓶。" if second else "已有水的人别再叠。"
        else:
            intro += "单人注意别把备用水整叠丢掉。"
        intro += "留一瓶救张郃，别按 D 喝。" if need else "若不收张郃也不取真戟，缺气可 D 补到五格。"
        self.add(1 if early else 3, holder, WATER, intro)
        if need:
            status = "ready" if single else "unknown" if maybe else "short"
            purpose = "、".join(x for x in ("张郃", TRUE_HALBERD) if x in need)
            self.reserve(3, holder, WATER, 1, status, purpose)
            if self.route["fork"] == "rescue":
                source = "未拿到古水，井中第二漂箱补。"
            elif len(self.seats) >= 3:
                source = "江夏三人以上查司马懿掉落。"
            else:
                source = "江夏不足三人，别指望司马懿补水。"
            delivery = "确认仅一瓶，首败张郃趁闪黄贴身 B+C 交付。"
            if TRUE_HALBERD in need:
                delivery += "复起后先撞三次取戟。"
            if "张郃" in need:
                delivery += "再打倒招降。"
            if status == "short" and not full:
                self.warnings.append("所报古水均为零。先核实补给，仍无水就放弃张郃复战。")
            self.add(3, holder, WATER, (source if not (single or full) else "") + delivery)

    def fire(self):
        """首关 D 可分席。火刀先保一整组，再另找点火弹，两者不可复用。"""
        left = self.route["fifth"] == "left" and BLADE in self.offers
        right = self.route["fifth"] == "right" and BOW in self.offers
        early = self.fire_target and "夏侯惇" not in self.lost
        if FIRE in self.lost:
            if early:
                self.reserve(1, None, FIRE, self.fire_target, "lost", "招降夏侯惇预算")
                self.warnings.append("已无法补火弹，首关改直杀，放弃火攻招降。")
            return
        held = {s: self.amount(s, FIRE) for s in self.seats}
        free = dict(held)
        if left:
            owner = self.first("关羽", "逆关羽")
            rest = [s for s in self.seats if s != owner]
            # 先为未来机关分配现货，未知留给实战核实。不假定两堆能直接触发。
            order = [owner] + sorted(rest, key=lambda s: -(held[s] or 0))
            needed, donors = 5, []
            for s in order:
                if needed and held[s]:
                    n = min(needed, held[s])
                    free[s] -= n
                    needed -= n
                    if s != owner:
                        donors.append(s)
            pile = _state([held[owner]], 5)
            if donors:
                names = "、".join(f"{s}P" for s in donors)
                self.warnings.append(f"火刀要 {owner}P 一叠至少五枚。{names} 的弹未合并，进房前在安全处 B+C 整叠转交并核数。")
            self.reserve(5, owner, FIRE, 5, pile, "火刀栅栏整组")
            # 可在首关先用转交者的富余弹。整叠转交后，同席余数不可再算作点火弹。
            separate = [s for s in rest if s not in donors]
            spare = next((s for s in separate if free[s]), None)
            if spare:
                free[spare] -= 1
                backup = f"由 {spare}P 在安全位丢出备用弹，关羽另捡。"
                status = "ready"
            else:
                backup = "开下方木箱，给关羽另捡点火弹。"
                status = _state([free[s] for s in separate], 1)
            if pile == "short" and not donors:
                self.warnings.append(f"{owner}P 尚未攒到一叠五枚火弹，缺弹可改选右室或葫芦口。")
            self.reserve(5, spare, FIRE, 1, status, "火刀另备点火弹")
            self.add(5, owner, FIRE, "许褚后走左，关羽 B+C 整组放栅外炸药旁，准备至少五枚。" +
                     backup + "关羽再 D 点火，力争五秒内完成。")
        if right:
            owner = self.first("黄忠", "猛黄忠")
            holder = self.best(FIRE, [owner] + [s for s in self.seats if s != owner])
            self.reserve(5, holder, FIRE, 1, _state(list(held.values()), 1), "右室点弩车")
            if free[holder]:
                free[holder] -= 1
            self.add(5, holder, FIRE, "许褚后走右，缺弹找上箱。站弩车左侧朝右 D 点燃，再向右 66A 撞车。")
        if not early:
            return
        budget = self.fire_target
        status = _state(list(free.values()), budget)
        # 库存相同时，首关主投手优先交给另一位玩家。
        holder = max(self.seats, key=lambda s: (free[s] if free[s] is not None else 0.5,
                                               s != self.water_holder,
                                               self.role[s] in ("赵云", "血赵云")))
        assigned = holder if len(self.seats) == 1 or (free[holder] or 0) >= budget else None
        self.reserve(1, assigned, FIRE, budget, status, "招降夏侯惇预算")
        known = sum(n or 0 for n in free.values())
        unknown = [s for s in self.seats if free[s] is None]
        remaining = budget
        doses = []
        for s in sorted(self.seats, key=lambda s: (s != holder, -(free[s] or 0))):
            count = min(free[s] or 0, remaining)
            if count:
                doses.append(dict(seat=s, count=count))
                remaining -= count
        self.fire_plan = dict(available=known, unchecked=unknown, throws=doses,
                              missing=None if status == "unknown" else remaining)
        note = f"火攻预算 {budget} 枚，已核可用 {known} 枚"
        if doses:
            note += "，" + "、".join(f'{d["seat"]}P 可投 {d["count"]}' for d in doses)
        if status == "short":
            note += f"，还差 {remaining} 枚"
        elif status == "unknown":
            note += "，先查 " + "、".join(f"{s}P" for s in unknown) + " 的余量"
        note += "，可分人 D。" if len(self.seats) > 1 else "，用 D 点火。"
        if left or right:
            note += "另留整组五枚和点火弹给关羽。" if left else "另留一枚点车。"
        self.add(1, holder, FIRE, "首屏草间往上，沿雷区下缘收弹。天亮后炸药场再撞夏侯惇试补一枚。" +
                 note + "四处留最后一处等残血入圈，缺弹可直杀。")

    def herb(self):
        if self.route["fifth"] != "front":
            return
        if HERB in self.lost:
            if self.goals & {ICE, "吴钩"}:
                self.reserve(5, None, HERB, 1, "lost", "龟房投喂")
                self.warnings.append("已无芸香，放弃喂龟。曹线的草不能带回吴线。")
            return
        if not self.offers & {ICE, "吴钩"}:
            return
        preferred = [s for s in (1, 3) if s in self.seats]
        target = self.best(HERB, preferred or self.seats)
        current = self.best(HERB)
        state = _state([self.amount(s, HERB) for s in self.seats], 1)
        self.reserve(5, target, HERB, 1, state, "龟房投喂")
        if state != "ready":
            source = "新野连 A 放火，不用库存火弹。屋顶留兵三跳，出库开弩车旁木箱。"
            source += ("错过可查江夏第二台炸弹车和末段骑兵。" if self.route["fork"] == "help"
                       else "救少主线不能绕去江夏补。")
            self.add(2, target, HERB, source + "留一份，不按 D 解毒。")
        elif not self.amount(target, HERB):
            self.add(5, current, HERB, f"进长廊前在安全处 B+C 转给 {target}P，确认捡到再走。")
        self.add(5, target, HERB, "吴线正门上行。最右朝外 B+C 喂龟，只清蛇，别伤龟兔。")

    def support(self):
        if SPEAR in self.offers:
            seat = self.first("赵云", "血赵云")
            best = self.best(PEARL, [seat] + [s for s in self.seats if s != seat])
            state = _state([self.amount(s, PEARL) for s in self.seats], 1)
            self.add(3, best, PEARL, ("无金珠，近身先拦踢箱工兵。" if state == "short" else
                                  "可留一颗同线打断下方踢箱工兵，没珠就近身打。"))
        if FAN in self.offers and self.route["fork"] == "rescue":
            seat = self.first("孔明")
            state = _state([self.amount(s, SMOKE) for s in self.seats], 1)
            if state == "short" and seat is None:
                self.add(3, None, SMOKE, "缺烟雾弹，先错位引兵，别清场，等井边安全再跳。")
            else:
                action = f"井边可让 {seat}P 孔明用 82B 八阵。" if seat else ""
                if state != "short":
                    action += "白河水面别浪费，留一颗井边拖兵。"
                self.add(3, seat if state == "short" else self.best(SMOKE), SMOKE, action)
        scholar = self.first("孔明", "智孔明", "庞统", "隐庞统")
        if scholar and self.offers & {BLADE, BOW} and FIRE not in self.lost:
            self.add(2, scholar, "流马", "新野连 A 点火，上屋顶入库。龙嘴左二右一，开后右三左二右一。军师用后查投掷物余量。")

    def build(self):
        self.water()
        self.fire()
        self.herb()
        self.support()
        inventory = [dict(seat=s, item=i, count=self.count[s, i])
                     for s in self.seats for i in ITEMS if (s, i) in self.count]
        return dict(actions=sorted(self.actions, key=lambda x: x["chapter"]),
                    warnings=self.warnings, inventory=inventory, fire_target=self.fire_target,
                    fire_plan=self.fire_plan,
                    reserves=sorted(self.reserves, key=lambda x: x["chapter"]), sends_input=False)


def plan_supplies(team, seats, goals, lost, selections, offers, stock=(), fire_target=4):
    """输入须与 team.py 同一份路线匹配。输出不自动扣数，也不假定已拾取。

    inventory 只列已报告数量。reserves 是按用途预留的预算，未知为 unknown，
    已报数量不足或尚未分成指定整组为 short，已知满足为 ready，已失条件为 lost。
    seat 为实际席位号。None 表示合计预算或届时在现场补给。
    """
    return _Plan(team, seats, goals, lost, selections, offers, stock, fire_target).build()
