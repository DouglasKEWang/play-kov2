"""Offline tactical priorities for Chinese 204 N. The letters are coaching choices."""
from collections import Counter
from itertools import combinations_with_replacement, product


# Grades correspond to the first three goals. Recruitment depends on the requested route.
GOALS = ("刷分", "速杀", "保命", "招降")
PROFILES = {
    "牛金": ("SAB", "孔明八阵图托住厚血目标，再换牛金下前 A。短命杂兵先省令。"),
    "张郃": ("ASA", "吴线周泰战可由普通孔明换张郃分身，下上 A 给血赵云接击。魏线想与牛金同时接力则分给不同席位。"),
    "曹仁": ("BSA", "先放倒牛金，错位绕背下前 B。牛金战后重新排位。"),
    "徐晃": ("ASB", "血赵云放阵后同席切徐晃。要收许褚，预留一次。"),
    "夏侯惇": ("BAB", "清兵或拆障。要走葫芦口收夏侯渊时留最后一次。"),
    "许褚": ("BAB", "孔明八阵图托起目标，许褚移到同一脚线，面向目标下上 B。骑象时先看有没有浮空。"),
    "夏侯渊": ("AAB", "见第四下挑空再下上 A 接下前 B。"),
    "程昱": ("BBS", "有安全起手时试乱心符控场，确认失控再退。"),
    "曹操": ("AAB", "八阵图控住后进场，命中才下上 A。招降前比较神器消耗。"),
    "甘宁": ("AAB", "吴线拉回后接下前 B，可配长枪阵。"),
    "周泰": ("AAB", "吴线接近后连 A、冲撞、再连 A，收将会舍掉人参。"),
    "吕布令": ("ASB", "可控首领用八阵图接近身下上 A。与真吕布路线互斥。"),
    "虎符": ("BAA", "允许时用大象踏地压住一线，别把要收的目标推出屏。"),
    "令旗": ("BBB", "木人只在避火且能控住敌人的场面试。"),
}
# These are uses to set aside, not claims that every plan requires this exact seal.
WANTS = {
    "许褚": ("徐晃", "徐晃收尾许褚，见闪光切回本体贴近蹲下"),
    "夏侯渊": ("夏侯惇", "夏侯惇击倒夏侯渊，确认形态再靠近按 A+B"),
    "飞天虎爪": ("夏侯惇", "葫芦口打夏侯渊前保留夏侯惇"),
}
ALIASES = {"张合": "张郃", "将军印": "曹仁", "吕布": "吕布令", "普通吕布": "吕布令",
           "木人": "令旗", "战旗": "令旗", "大象": "虎符", "骑象孟优": "虎符", "许诸": "许褚"}


def _entry(raw, seats, size):
    fields = raw.split(":")
    if len(fields) != size or fields[0] not in {str(s) for s in seats}:
        raise ValueError("核对席位和冒号字段，示例 1:牛金:1 或 3:14310900")
    return int(fields[0]), fields[1:]


def _name(value):
    name = ALIASES.get(value, value)
    if name not in PROFILES:
        raise ValueError(f"未知降将 {value}，用 --list 查名称")
    return name


def inventory(seats, seals):
    stock = {}
    for raw in seals:
        seat, (value, qty) = _entry(raw, seats, 3)
        key = seat, _name(value)
        if key in stock or len(qty) != 1 or qty not in "0123456789":
            raise ValueError("同席同令只报一次。余次填 0 到 9，未确认就省略")
        stock[key] = int(qty)
    return stock


def score_plan(seats, values):
    """Return a complete N-mode team total only if every actual seat is present."""
    by_seat = {}
    for raw in values:
        seat, (value,) = _entry(raw, seats, 2)
        if seat in by_seat or not value.isascii() or not value.isdigit() or len(value) > 10:
            raise ValueError("按实际席位各报一次非负整数分数，如 1:21229900")
        by_seat[seat] = int(value)
    missing = [s for s in seats if s not in by_seat]
    total = None if missing else sum(by_seat.values())
    target = 70_000_000 if len(seats) == 1 else 100_000_000
    return dict(scores=by_seat, missing=missing, team=total, target=target,
                gap=None if missing else max(0, target-total))


# The C-mode tiger tally refills alongside regular seals. The wooden troops
# have not been confirmed. A full seal pays points instead of a tenth use.
REFILLABLE = frozenset(PROFILES) - {"令旗"}
REFILL_LIMIT = 9
# Observed starting counts for increases in uses, not points.
REFILL_SEEN = {"曹仁": {0, 1, 2}, "夏侯惇": {0, 1, 2}, "张郃": {0, 1, 2},
               "牛金": {0, 1, 2}, "徐晃": {0, 1, 2}, "许褚": {1}, "程昱": {0, 1, 2},
               "虎符": set(range(REFILL_LIMIT))}
# Only seals actually passed to another seat. A grey seal still needs a slot.
LOAN_SEEN = {"曹仁": {0, 1, 2}, "徐晃": {0, 1}}


def _loans(stock, remain, seats):
    """Try keeping each known type or lending it once before picking up tablets."""
    choices = []
    for name, counts in LOAN_SEEN.items():
        moves = [(holder, recipient, name) for (holder, n), q in sorted(stock.items())
                 if n == name and q in counts for recipient in sorted(set(seats))
                 if holder != recipient and (recipient, name) not in stock and remain[recipient]]
        choices.append([None] + moves)
    for moves in product(*choices):
        loans = [entry for entry in moves if entry]
        needed = Counter(taker for _, taker, _ in loans)
        # Do not assume a lender's released slot is free during a transaction.
        if all(n <= remain[s] for s, n in needed.items()):
            yield loans


def refill_choices(stock, remain, lock, priority, request, tablets=1):
    """Simulate one or two tablets. Do not change actual uses or free slots."""
    if type(tablets) is not int or tablets not in (1, 2):
        raise ValueError("军令状按地上已确认的一张或两张计算")
    target = None if request == "auto" else _name(request)
    options = []
    unknown = [(s, name, q) for (s, name), q in sorted(stock.items())
               if name in REFILLABLE and q < REFILL_LIMIT and q not in REFILL_SEEN.get(name, ())]
    totals = Counter()
    for (_, name), qty in stock.items():
        if name in REFILLABLE:
            totals[name] += qty

    for route in combinations_with_replacement(sorted(remain), tablets):
        for loans in _loans(stock, remain, route):
            before = stock.copy()
            for lender, seat, name in loans:
                before[seat, name] = before.pop((lender, name))
            after = before.copy()
            steps, unverified = [], set()
            for seat in route:
                names = []
                unchecked = []
                for holder, name in before:
                    if holder != seat or name not in REFILLABLE:
                        continue
                    count = after[seat, name]
                    if count >= REFILL_LIMIT:
                        continue
                    if count not in REFILL_SEEN.get(name, ()):
                        unchecked.append((seat, name, count))
                    after[seat, name] += 1
                    names.append(name)
                unverified.update(unchecked)
                steps.append(dict(seat=seat, names=sorted(names, key=priority),
                                  unverified=sorted(unchecked)))
            gains = [(s, n, qty, after[s, n]) for (s, n), qty in sorted(before.items())
                     if after[s, n] > qty]
            if not gains or (route[0] != route[-1] and any(not step["names"] for step in steps)):
                continue
            if any(after[s, n] == before[s, n] for _, s, n in loans):
                continue
            names = sorted({n for s, n, q, v in gains}, key=priority)
            rescue = [n for n in names if n in lock and not totals[n]]
            extra = sum(v-q for s, n, q, v in gains)
            first = next((item for item in loans if item[2] == target), loans[0] if loans else None)
            options.append(dict(seat=route[0], names=names, potential=extra, gains=gains, steps=steps,
                                projected=sum(totals.values()) + extra, loans=loans,
                                observed_pairs=extra - len(unverified),
                                lender=first[0] if first else None, loan=first[2] if first else None,
                                rescues=rescue, matches=target in names, unverified=sorted(unverified),
                                restores_target=any(n == target and q == 0 for s, n, q, v in gains),
                                target_gain=sum(v-q for s, n, q, v in gains if n == target)))
    options.sort(key=lambda v: (not v["matches"], not v["restores_target"], -len(v["rescues"]),
                                -v["target_gain"], -v["potential"], len(v["loans"]), len(v["unverified"]),
                                [priority(n) for n in v["names"]], v["seat"], v["loans"]))
    pick = options[0] if options and (target is None or options[0]["matches"]) else None
    return dict(target=target, tablets=tablets, current=sum(totals.values()),
                pick=pick, options=options, unknown=unknown)


def describe_refill(plan):
    if plan is None:
        return []
    lines = []
    pick = plan["pick"]
    # Always show the best option and the cost of skipping loans. Keep the full
    # ranking in JSON, including splits between different seats.
    shown = set()
    baseline = {tuple(step["seat"] for step in v["steps"]): v["potential"]
                for v in plan["options"] if not v["loans"]}
    for v in plan["options"]:
        key = tuple(step["seat"] for step in v["steps"]), len(v["loans"])
        # In a split, moving a seal between recipients may achieve nothing.
        if v != pick and v["loans"] and baseline.get(key[0], -1) >= v["potential"]:
            continue
        if key in shown or (v != pick and v["loans"] and len(v["loans"]) >= len((pick or {}).get("loans", []))):
            continue
        shown.add(key)
        action = "、".join(f"{s}P 借{n}给{t}P" for s, t, n in v["loans"])
        if action:
            action += "，"
        seats = [step["seat"] for step in v["steps"] if step["names"]]
        if len(set(seats)) == 1:
            action += f"{seats[0]}P " + ("连拾两张" if len(seats) == 2 else "拾一张")
        else:
            action += "、".join(f"{s}P" for s in seats) + " 各拾一张"
        values = "、".join(f"{s}P {n} {a}→{b}" for s, n, a, b in v["gains"])
        label = "建议" if v == pick else "备选"
        lines.append(f"军令状{label}　{action}，预计增加 {v['potential']} 次，共 {v['projected']} 次。{values}。")
        for label, step in zip(("第一张", "第二张"), v["steps"]):
            if step["unverified"]:
                pairs = "、".join(f"{s}P {n}×{q}" for s, n, q in step["unverified"])
                lines.append(f"{label}需核对　{pairs}，已按每将加一次估算，本机尚未核实该起始余次。")
    if not pick:
        label = plan["target"] or "可补的令"
        lines.insert(0, f"军令状　缺少{label}的可核对条件。先看持有人和次数，暂缓拾取。")
    elif pick["loans"]:
        names = "、".join(n for _, _, n in pick["loans"])
        lines.append(f"先确认附近安全、倒计时和空格。逐枚选中{names}，B+C 交令，接收者 A 捡令。"
                     "每次看盘确认余次再选下一枚，最后才捡军令状。"
                     f"出借者保留原空位，借入者逐枚确认选中{names}，再 B+C 整叠还回。")
    lines.insert(0, "每张军令状给拾取者携带的降将和虎符各补一次，含灰令，最多 9 次。其他席位不变。")
    lines.append("满盘也能拾取。按 C 模式的虎符与上限实测估算，令旗和满次折分未计入。每拾一张重读背包。")
    return lines


def advise(kit, goals, path, *, seals=(), drops=(), scores=(), focus=None, lost=(), refill=None, tablets=None):
    """Rank reported seals. A proposed pickup never grants an available use."""
    roster = {p["seat"]: p for p in kit["roster"]}
    want = set(goals)
    if path.end != "true":
        want.discard("真吕布")
    else:
        want.add("真吕布")
    stock = inventory(roster, seals)
    floor = [_name(n) for n in drops]
    if len(set(floor)) != len(floor):
        raise ValueError("同名令先报一枚，核实是否叠加后再分下一枚")
    if set(lost) & (set(floor) | {n for (_, n), q in stock.items() if q}):
        raise ValueError("同一降将不能同时报已失去和可用，请更新现况")
    remain = {s: p["free_slots"] for s, p in roster.items()}
    for s, p in roster.items():
        if sum(i == s for i, _ in stock) > 8-(remain[s] or 0):
            raise ValueError(f"{s}P 所报降将与背包空格超过八格，零次也占一格")
    tally = score_plan(roster, scores)
    needs_points = "真吕布" in want and tally["gap"] != 0
    purpose = focus or ("刷分" if needs_points else "速杀")
    if purpose not in GOALS:
        raise ValueError("用途只能为刷分、速杀、保命或招降")
    lock = {}
    for goal, (name, why) in WANTS.items():
        if goal in want and ((name == "徐晃" and path.fifth in ("left", "right"))
                             or (name == "夏侯惇" and path.fifth == "gourd")):
            lock[name] = why
    if (("牛金" in want or needs_points) and path.wei
            and not any(n == "牛金" for _, n in stock) and "牛金" not in floor):
        lock["曹仁"] = "给抢收牛金留一次错位输出，条件不足可改用兵策或本体"
    if needs_points and purpose == "刷分":
        lock["牛金"] = "保给能稳定浮空的厚血目标，先验气和八阵图，危险或限时场景重新评估"
    if "真吕布" in want and path.wei:
        if "徐晃" in lock:
            lock["徐晃"] += "。终战配阵还需另一次，只有一次时按目标次序取舍"
        else:
            lock["徐晃"] = "终战优先给血赵云留一次阵后换将"

    for unavailable in lost:
        lock.pop(unavailable, None)
    if "牛金" in lost:
        lock.pop("曹仁", None)

    def grade(name):
        if name in lock:
            return "S"
        if purpose == "招降":
            return "A" if name in want else "B"
        return PROFILES[name][0][GOALS.index(purpose)]

    def order(name):
        return ("SAB".index(grade(name)), goals.index(name) if name in goals else len(goals), name)

    def affinity(s, name):
        actor = roster[s]["player"]
        if name == "牛金":
            return int(actor == "孔明")
        if name == "徐晃":
            return int(actor == "血赵云")
        if name == "张郃":
            return int((s, "牛金") not in stock and actor != "孔明")
        return 0

    totals = Counter()
    for (_, name), qty in stock.items():
        totals[name] += qty
    need_xu = 2 if "许褚" in want and "真吕布" in want and path.fifth in ("left", "right") else 1
    warnings = []
    # Individual recruitment checks never use the combined score.
    personal = []
    for name, target, applies, action in (
        ("程昱", 45_000_000, path.wei and bool({"程昱", "巫羽"} & want), "挡住曹操出场的攻击"),
        ("甘宁", 30_000_000, not path.wei and bool({"甘宁", "猛虎劈山弓"} & want), "完成最后一击"),
        ("周泰", 50_000_000, path.fifth == "front" and bool({"周泰", "玄铁鸳鸯简"} & want), "完成最后一击"),
    ):
        if applies:
            gaps = {s: max(0, target - tally["scores"][s]) if s in tally["scores"] else None for s in roster}
            personal.append(dict(name=name, target=target, gaps=gaps, action=action,
                                 eligible=[s for s, gap in gaps.items() if gap == 0]))
    for name in lock:
        if totals[name] == 0 and any(held == name for _, held in stock):
            warnings.append(f"{name}已报余次为零。先核实补给或换打法，不安排换将。")
    if need_xu == 2 and totals["徐晃"] == 1:
        first = next((s for s in goals if s in ("许褚", "真吕布")), "真吕布")
        warnings.append("徐晃只剩一次。" + ("优先收许褚，终战改用本体或另找补给。" if first == "许褚" else
                                         "留到终战配阵，这次先放弃徐晃收许褚，或先确认有补给。"))
    if "吕布令" in floor and path.end == "true":
        warnings.append("普通吕布令已出现，请重新核实是否已打古墓吕布，真吕布计划可能失效。")
    holdings = []
    for (seat, name), qty in sorted(stock.items(), key=lambda e: (*order(e[0][1]), e[0][0])):
        needed = (need_xu if name == "徐晃" else 1) if name in lock else 0
        action = ("零次仍占格，先看军令状补给" if qty == 0 else
                  "保留最后一次" if needed and totals[name] == 1 else
                  f"全队预留 {needed} 次，逐次核对" if needed else "可按场面使用")
        holdings.append(dict(seat=seat, name=name, uses=qty, has_uses=qty > 0, grade=grade(name), action=action,
                             reason=lock.get(name, PROFILES[name][1])))
    # Weapon drops already allocated this turn also need bag capacity.
    for row in kit["weapon_moves"]:
        seat = row["seat"]
        if seat is not None and remain[seat] is not None:
            remain[seat] -= 1

    picks = []
    for name in sorted(floor, key=order):
        available = [s for s in roster if remain[s] and (s, name) not in stock]
        if available:
            seat = max(available, key=lambda s: (affinity(s, name), remain[s], -s))
            remain[seat] -= 1
            action = "安全时接令，捡起再核实余次"
        else:
            seat = None
            action = "先查空格、是否同名及能否补充。未确认不丢"
        picks.append(dict(seat=seat, name=name, grade=grade(name), action=action,
                          reason=lock.get(name, PROFILES[name][1])))
    candidates = sorted((r for r in holdings if not r["uses"] and r["name"] not in lock),
                        key=lambda r: (-"SAB".index(r["grade"]), r["seat"]))
    tablet = None
    if refill is not None or tablets is not None:
        tablet = refill_choices(stock, remain, lock, order, "auto" if refill is None else refill,
                                1 if tablets is None else tablets)
    return dict(refill=tablet, focus=purpose, tally=tally, personal=personal, reserves=lock, inventory=holdings, warnings=warnings,
                pickups=picks, review_first=[(r["seat"], r["name"]) for r in candidates],
                sends_input=False)


def describe(plan):
    result = []
    score = plan["tally"]
    if score["team"] is None:
        absent = "、".join(f"{i}P" for i in score["missing"])
        result.append(f"真吕布 N 剧情参考 {score['target']:,} 分，待核 {absent} 分数")
    else:
        result.append(f"剧情 N 合计 {score['team']:,} 分，距真吕布参考线还差 {score['gap']:,}。"
                      "避开古墓普通吕布，见再战金牌再拾取。")
    for item in plan["personal"]:
        detail = "、".join(f"{seat}P " + ("待核" if gap is None else f"差 {gap:,}" if gap else "已到线")
                          for seat, gap in item["gaps"].items())
        result.append(f"{item['name']} 个人参考 {item['target']:,} 分，{detail}。达标者{item['action']}。")
    result.append(f"按{plan['focus']}分档，S 优先保留，A 场面合适就用，B 有空再留")
    result.extend("注意　" + note for note in plan["warnings"])
    reported = set()
    for key, prefix in (("inventory", "持有"), ("pickups", "待捡")):
        for row in plan[key]:
            who = f"{row['seat']}P" if row["seat"] else "待分配"
            amount = f"×{row['uses']}" if key == "inventory" else ""
            label = "用尽" if row.get("has_uses") is False else prefix
            result.append(f"{label}　{who} {row['name']}{amount} [{row['grade']}]　"
                          f"{row['action']}。{row['reason']}")
            reported.add(row["name"])
    for name, reason in plan["reserves"].items():
        if name not in reported:
            result.append(f"待核　{name}　{reason}")
    result.extend(describe_refill(plan.get("refill")))
    if plan["review_first"] and not plan.get("refill"):
        result.append("缺格先核零次令　" + "、".join(f"{s}P {n}" for s, n in plan["review_first"])
                      + "。先看补充机会，未确认不丢。")
    return result
