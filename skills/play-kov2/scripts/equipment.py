"""群雄争霸 204 N 的当场装备决策。仅比较玩家报告的穿戴和眼前掉落。"""
from functools import lru_cache
from unicodedata import normalize as nf

# 百分数来自 references/equipment.md 的两份属性表，只作比较，不能代入伤害公式。
ARMOR = {
    "无甲": (0, ()), "太平道袍": (9, ("防毒",)), "青铜甲": (10, ("防偷",)),
    "锁子甲": (12, ("防火",)), "明光铠": (14, ("防火",)), "黄袍": (4, ("集气",)),
    "踏云天衣": (9, ("防雷", "跳跃")), "反刃甲": (9, ("反伤",)),
    "天师道袍": (12, ("防雷", "防爆", "防偷")), "霸王战甲": (14, ("防火", "防晕")),
    "于吉仙衣": (14, ("防火", "防晕")), "鱼鳞宝衣": (15, ("防木化", "防混乱")),
    "张鲁战袍": (17, ("防火", "防毒")), "风神袍": (7, ("加速",)),
    "秦皇宝甲": (15, ("防冰",)), "鹤羽宝衣": (15, ("防晕", "防爆")),
    "金丝战袍": (6, ("抗打断",)), "蚩尤战甲": (12, ("防木化", "防混乱")),
    "蛮王藤甲": (20, ("防冰", "防雷")),
}
TAGS = {tag for _, tags in ARMOR.values() for tag in tags}
REQUESTS = TAGS | {"前排", "保甲", "保武", "连段", "朱雀", "八阵", "破障"}
UNGRADED = "未知"
HALBERDS = {"方天画戟", "真·方天画戟"}
BASE_WEAPONS = {"长剑": ("孔明",), "长枪": ("赵云",)}
ITEM_ALIASES = {"明光甲": "明光铠", "反刃铠": "反刃甲", "初始武器": "初始",
                "裸装": "无甲", "無甲": "无甲", "无": "无甲", "?": UNGRADED}
SKILL_LIMITS = HALBERDS | {"青釭剑", "飞天虎爪"}
PROFILES = {
    "五火神焰扇": "火属性，普攻节奏改变，先试两段与接力",
    "天罡劈水扇": "冻结便于队友跟进，需留意解冻",
    "巫羽": "先按单击试，重测浮空接力",
    "赤峰剑": "偏雷，先核对当前目标的抗性",
    "红缨梨花枪": "保留枪系连招，血赵云练朱雀优先",
    "真·方天画戟": "可用于破障，可能封超杀。留枪给朱雀",
    "方天画戟": "可能封招，保留原武器用超杀",
    "青釭剑": "限制超杀，想用百鸟朝凤就留原武器",
    "飞天虎爪": "可能封超杀，留原武器再试",
    "丈八蛇矛": "先完成需要踏云天衣的取矛动作，再评估换甲",
    "盘龙三节棍": "普攻延长，先看末段打飞的落点",
}


def _seat(row, n, seats):
    parts = [p.strip() for p in nf("NFKC", row).split(":")]
    if (len(parts) != n or not all(parts) or parts[0] not in {str(s) for s in seats}):
        raise ValueError("装备参数要注明在场机位，并填全每项，收到 " + row)
    return int(parts[0]), parts[1:]


def inventory(names, seats, bases, owners, normal, gear, needs, ground):
    current = {s: (UNGRADED, UNGRADED) for s in seats}
    targets = {s: set() for s in seats}
    seen = set()

    def item(x):
        x = normal(x)
        return ITEM_ALIASES.get(x, x)

    for row in gear:
        s, fields = _seat(row, 3, seats)
        if s in seen:
            raise ValueError("同一席位只能报告一套当前装备")
        seen.add(s)
        weapon, armor = map(item, fields)
        if (weapon not in ("初始", UNGRADED)
                and bases[s] not in owners.get(weapon, BASE_WEAPONS.get(weapon, ()))):
            raise ValueError(f"{s}P {names[s]} 无法配用或无法识别 {weapon}")
        if armor != UNGRADED and armor not in ARMOR:
            raise ValueError("未知防具 " + armor + "。没看清填未知，空装填无甲")
        current[s] = weapon, armor

    for row in needs:
        s, (tag,) = _seat(row, 2, seats)
        if tag not in REQUESTS:
            raise ValueError("装备需求可用 " + "、".join(sorted(REQUESTS)))
        if (tag == "朱雀" and names[s] != "血赵云") or (tag == "八阵" and names[s] != "孔明"):
            raise ValueError(f"请核对 {s}P 武将和招式，{tag} 在此仅指血赵云的子龙朱雀或普通孔明的八阵图")
        targets[s].add(tag)
    floor = [item(x) for x in ground]
    for x in floor:
        if (x not in ARMOR or x == "无甲") and x not in owners:
            raise ValueError("未知地上装备 " + x + "。只填已确认的掉落")
    if len(floor) > 8:
        raise ValueError("每次最多比较八件眼前掉落，移动后重新核对")
    return current, targets, floor


def _armor_plan(seats, current, needs, floor):
    """每件先在地上才能拿。换下的旧甲可由下一人拿，避免凭空轮换。"""
    initial = tuple(current[s][1] for s in seats)
    pool = tuple(sorted(x for x in floor if x in ARMOR))
    prefs = [needs[s] & TAGS for s in seats]

    def value(worn):
        table = [ARMOR[x] for x in worn]
        wins = [prefs[i].intersection(tags) for i, (_, tags) in enumerate(table)]
        jump = sum("跳跃" in w for w in wins)
        return (jump, sum(map(len, wins)), sum(bool(w) for w in wins),
                sum(x != "无甲" for x in worn), sum(d for d, _ in table),
                sum(table[i][0] for i, s in enumerate(seats) if "前排" in needs[s]),
                min(d for d, _ in table), -sum(a != b for a, b in zip(worn, initial)))

    @lru_cache(None)
    def choose(worn, free, touched):
        best = value(worn), worn, free, ()
        for i, seat in enumerate(seats):
            old = worn[i]
            if (touched & (1 << i)) or "保甲" in needs[seat]:
                continue
            for item in sorted(set(free)):
                if item == old:
                    continue
                # Do not sacrifice a declared task or lower defense for an unrelated stat.
                old_tags = prefs[i].intersection(ARMOR[old][1])
                new_tags = prefs[i].intersection(ARMOR[item][1])
                if not old_tags <= new_tags or (old_tags == new_tags and ARMOR[item][0] <= ARMOR[old][0]):
                    continue
                remaining = list(free)
                remaining.remove(item)
                if old != "无甲":
                    remaining.append(old)
                after = worn[:i] + (item,) + worn[i + 1:]
                quality, final, left, path = choose(after, tuple(sorted(remaining)), touched | (1 << i))
                if quality > best[0]:
                    best = quality, final, left, ((seat, item, old),) + path
        return best

    _, final, left, path = choose(initial, pool, 0)
    moves = [dict(seat=s, take=x, release=None if old == "无甲" else old,
                  change=ARMOR[x][0] - ARMOR[old][0],
                  gain=sorted(set(ARMOR[x][1]) - set(ARMOR[old][1])),
                  lose=sorted(set(ARMOR[old][1]) - set(ARMOR[x][1])))
             for s, x, old in path]
    return dict(zip(seats, final)), moves, list(left)


def _relay_plan(seats, current, needs, floor, baseline):
    """Try one confirmed Start + B+C handoff, then replan the whole pickup chain."""
    original = tuple(current[s][1] for s in seats)

    def rank(plan):
        final, moves, _ = plan
        worn = tuple(final[s] for s in seats)
        table = [ARMOR[x] for x in worn]
        wins = [needs[s] & set(ARMOR[final[s]][1]) for s in seats]
        return (sum("跳跃" in w for w in wins), sum(map(len, wins)), sum(bool(w) for w in wins),
                sum(x != "无甲" for x in worn), sum(d for d, _ in table),
                sum(ARMOR[final[s]][0] for s in seats if "前排" in needs[s]),
                min(d for d, _ in table), -sum(a != b for a, b in zip(worn, original)),
                -sum(m.get("drop_only", False) for m in moves), -len(moves))

    best = baseline
    for seat in seats:
        held, armor = current[seat]
        if armor == "无甲" or "保甲" in needs[seat]:
            continue
        # The donor's task and resistance must still be possible after the handoff.
        if needs[seat] & set(ARMOR[armor][1]):
            continue
        interim = {**current, seat: (held, "无甲")}
        final, picks, remaining = _armor_plan(seats, interim, needs, floor + [armor])
        if final[seat] == armor or not any(m["seat"] != seat and m["take"] == armor for m in picks):
            continue
        send = dict(seat=seat, take=None, release=armor, change=-ARMOR[armor][0],
                    gain=[], lose=list(ARMOR[armor][1]), drop_only=True)
        proposal = final, [send] + picks, remaining
        if rank(proposal) > rank(best):
            best = proposal
    return best


def _weapons(names, seats, bases, owners, current, needs, floor, halberd_seat, space, goals):
    """Plan one immediate pickup per seat. Maximize team coverage across legal matchings."""
    weapons = sorted((x for x in floor if x in owners),
                     key=lambda x: (goals.index(x) if x in goals else len(goals), len(owners[x]), x))

    def option(item, seat):
        if bases[seat] not in owners[item] or space[seat] == 0:
            return None
        held = current[seat][0]
        if held == item or (item in HALBERDS and halberd_seat is not None and seat != halberd_seat):
            return None
        initial = held in {"初始", "长剑", "长枪"}
        combo = bool(needs[seat] & {"连段", "朱雀", "八阵"})
        breaks = item in SKILL_LIMITS and combo
        if item in HALBERDS and names[seat] == "血赵云" and "破障" not in needs[seat]:
            breaks = True
        equip = "保武" not in needs[seat] and not breaks
        explicit = ((item in HALBERDS and "破障" in needs[seat]) or
                    (item == "红缨梨花枪" and "朱雀" in needs[seat]))
        return (int(equip and explicit), int(equip), int(initial), int(space[seat] is not None),
                int(item not in HALBERDS or bases[seat] != "赵云"))

    @lru_cache(None)
    def assign(i, used):
        if i == len(weapons):
            return (tuple(0 for _ in goals), 0, 0, 0, 0, 0, 0), ()
        item = weapons[i]
        best = None
        for seat in [*seats, None]:
            if seat is not None and used & (1 << seat):
                continue
            points = option(item, seat) if seat is not None else (0,) * 5
            if points is None:
                continue
            tail, path = assign(i + 1, used if seat is None else used | (1 << seat))
            fulfilled = tuple(max(t, int(seat is not None and item == g))
                              for t, g in zip(tail[0], goals))
            score = (fulfilled, tail[1] + int(seat is not None),
                     *(p + q for p, q in zip(points, tail[2:])))
            if best is None or score > best[0]:
                best = score, (seat,) + path
        return best

    moves = []
    for item, seat in zip(weapons, assign(0, 0)[1]):
        if seat is None:
            moves.append(dict(item=item, seat=None, action="暂缓",
                              reason="核对适用武将、空格与同屏其他掉落。每人本轮只安排一件，捡完再算"))
            continue
        explicit, equip, initial, known, _ = option(item, seat)
        if not equip:
            action = "有空格才收作备用，保留手中武器"
        elif (not initial and not explicit) or item in SKILL_LIMITS:
            action = "先收作备用，核对招式再决定切换"
        else:
            action = "收下，安全时试装"
        if not known:
            action = "先查空格，再" + action
        reason = PROFILES.get(item, "先看主力招式与当前武器的差别")
        moves.append(dict(item=item, seat=seat, action=action, reason=reason))
    return moves


def evaluate(team, seats, families, owners, normal, gear=(), needs=(), ground=(), halberd_seat=None,
             space=(), goals=(), handoff=False):
    names, bases = dict(zip(seats, team)), dict(zip(seats, families))
    current, wants, floor = inventory(names, seats, bases, owners, normal, gear, needs, ground)
    vacancies = dict.fromkeys(seats)
    for row in space:
        seat, (count,) = _seat(row, 2, seats)
        if vacancies[seat] is not None or len(count) != 1 or count not in "012345678":
            raise ValueError("每人只报一次普通背包的空格数，范围是 0 到 8")
        vacancies[seat] = int(count)
    armor_ready = all(a != UNGRADED for _, a in current.values())
    weapon_ready = all(w != UNGRADED for w, _ in current.values())
    warnings = []
    if not armor_ready and (handoff or any(x in ARMOR for x in floor)):
        warnings.append("有防具未核实。全员先用自己的 Start，看清旧甲后再决定归属。")
    if not weapon_ready and any(x in owners for x in floor):
        warnings.append("有武器未核实。先查当前手持和备用，再分武器。")
    final = {s: current[s][1] for s in seats}
    moves, left, weapons = [], [], []
    if armor_ready:
        plan = _armor_plan(seats, current, wants, floor)
        if handoff:
            plan = _relay_plan(seats, current, wants, floor, plan)
        final, moves, left = plan
    if weapon_ready:
        weapons = _weapons(names, seats, bases, owners, current, wants, floor, halberd_seat, vacancies, goals)
    roster = []
    for s in seats:
        old, armor = current[s]
        need = sorted(wants[s])
        missing = sorted((wants[s] & TAGS) - set(ARMOR[final[s]][1])) if armor_ready else []
        if missing:
            warnings.append(f'{s}P 此轮未满足 ' + '、'.join(missing))
        if old in SKILL_LIMITS and wants[s] & {"连段", "朱雀", "八阵"}:
            warnings.append(f"{s}P 当前 {old} 可能封招，核实背包有原武器再换回。")
        roster.append(dict(seat=s, player=names[s], weapon=old, armor=armor, free_slots=vacancies[s],
                           defense=ARMOR.get(armor, (None,))[0], needs=need,
                           planned_armor=final[s], planned_defense=ARMOR.get(final[s], (None,))[0]))
    if any(m.get("drop_only") for m in moves):
        warnings.append("只在安全位置转甲。Start 看到防具名再按 B+C。未显示甲时会丢普通物品，可能一整叠。")
    if moves:
        warnings.append("每次只让收件人点 A。旧甲落地先核名称，再让下一人接。地上不符立即重算。")
    if weapons:
        warnings.append("武器先进普通背包，C 选中并收盘，D 切换。核对招式和容量，别覆盖古水或任务物品。")
    return dict(roster=roster, floor=floor, armor_ready=armor_ready, weapon_ready=weapon_ready,
                armor_moves=moves, weapon_moves=weapons, remaining_armor=left, warnings=warnings)


def describe(plan):
    def show(a):
        return a if a not in ARMOR else f"{a}（{ARMOR[a][0]}%）"

    out = ["当前穿戴与实际掉落。防御数字来自攻略，属性和任务也会影响取舍。"]
    for row in plan["roster"]:
        line = f'{row["seat"]}P {row["player"]}　{row["weapon"]}　{show(row["armor"])}'
        if row["free_slots"] is not None:
            line += f'　背包空 {row["free_slots"]} 格'
        if row["needs"]:
            line += "　需要 " + "、".join(row["needs"])
        if row["armor"] != row["planned_armor"]:
            line += "　拟换 " + show(row["planned_armor"])
        out.append(line)
    for step, m in enumerate(plan["armor_moves"], 1):
        if m.get("drop_only"):
            out.append(f'{step}. {m["seat"]}P 朝接手人，Start 确认显示 {m["release"]} 后才按 B+C。确认甲落地')
            continue
        line = f'{step}. {m["seat"]}P 捡 {m["take"]}（表列防御差 {m["change"]:+d} 个百分点）'
        if m["release"]:
            line += "，检查落地的" + m["release"]
        if m["gain"]:
            line += "，获得" + "、".join(m["gain"])
        if m["lose"]:
            line += "，失去" + "、".join(m["lose"])
        out.append(line)
    if plan["remaining_armor"]:
        out.append("留在地上，别连按 A　" + "、".join(plan["remaining_armor"]))
    for m in plan["weapon_moves"]:
        seat = f'{m["seat"]}P' if m["seat"] else "全员"
        out.append(f'{m["item"]}　{seat} {m["action"]}。{m["reason"]}')
    out.extend(plan["warnings"])
    return out
