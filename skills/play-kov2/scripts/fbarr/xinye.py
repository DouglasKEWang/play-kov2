"""Opening of China 204 N chapter two. The White River vote is independent."""

OPTIONS = ("auto", "armory", "roof")
ROUTES = {"armory": "新野不点火，向上进武器库", "roof": "新野连按 A 点火，走屋顶"}
DAGGER, KNIFE, ICE, HOOK = "血匕首", "巫刀", "天罡劈水扇", "吴钩"
GROUND_KNIFE = "不点火，出武器库后沿街上行，木栅栏旁两台弩车先破上方那台，再靠近点 A 核对巫刀入包"
ROOF_KNIFE = "屋顶末段留兵，大破洞上原地跳三次，每次落地站稳再按 B。出密室先向上对线，再向左打弩车，先拿巫刀再开木箱"
ROOF_DAGGER = "放火上屋顶，第一只飞鹰出现就停卷屏，面向来鹰，看相对距离起跳出 A，中场也能打，落地靠近再按 A 拾取"


def choose(targets, mode, horse):
    if mode not in OPTIONS:
        raise ValueError("新野开场请选择 auto、armory 或 roof")
    if mode != "auto":
        return mode
    return "roof" if DAGGER in targets or KNIFE in targets or horse else "armory"


def plan(targets, *, mode="auto", turtle=False, have_herb=False, horse=False):
    """Targets map an available, still needed weapon to its (seat, hero) owner.

    The caller filters inventory, incompatible owners and closed branches.
    Decide before the fire prompt. Neither a target nor a drop proves pickup.
    """
    direct = [name for name in (DAGGER, KNIFE) if name in targets]
    herb = [name for name in (ICE, HOOK) if turtle and name in targets and not have_herb]
    route = choose(targets, mode, horse)
    tasks, reasons = [], []
    if mode != "auto":
        reasons.append("按指定路线执行")
    for item in direct + herb:
        seat, hero = targets[item]
        who = f"{seat}P {hero}"
        if item == DAGGER:
            if route == "armory":
                reasons.append(f"{who}会错过屋顶第一只鹰的血匕首")
                continue
            action = ROOF_DAGGER
            reasons.append(f"{who}要取屋顶第一只鹰的血匕首")
        elif item == KNIFE:
            action = ROOF_KNIFE if route == "roof" else GROUND_KNIFE
            where = "屋顶密室出口" if route == "roof" else "地面街道"
            reasons.append(f"{who}要从{where}的弩车取巫刀")
        else:
            action = "全队留一份薤叶芸香到南郡正门。以背包为准"
        tasks.append(dict(seat=seat, hero=hero, item=item, action=action))
    if herb:
        owners = "、".join(f"{targets[item][0]}P {targets[item][1]}的{item}" for item in herb)
        reasons.append(f"为第五章{owners}全队合留一份薤叶芸香，地面和屋顶密室出口都能找")
    if route == "roof" and horse:
        reasons.append("军师可在屋顶密室争取流马，补后续武器所需的火焰弹")
    if mode == "auto" and route == "armory":
        reasons.insert(0, "没有需要上屋顶争取的武器或补给")
    if "祝融神火弓" in targets:
        seat, hero = targets["祝融神火弓"]
        reasons.append(f"{seat}P {hero}的祝融神火弓看下一次白河上游选择，开场不受它限制")
    return dict(mode=mode, route=route, fire=route == "roof", label=ROUTES[route],
                reason="。".join(reasons), tasks=tasks, reserve_herb=bool(herb))
