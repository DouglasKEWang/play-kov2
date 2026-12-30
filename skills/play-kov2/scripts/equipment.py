"""群雄争霸 204 N 的当场装备决策。仅比较玩家报告的穿戴和眼前掉落。"""
from functools import lru_cache
from unicodedata import normalize as nf

import armor_plan
from fbarr import weapon_data as wd
from fbarr.kov2_state import CHARACTERS

# 与 DEFENSE 拾取提示共用换算。不能直接当成扣血值。
ARMOR = {"无甲": (0, ()), **{a["name"]: (a["defense_percent"], a["protections"] + a["utility"])
                        for a in armor_plan.ROWS}}
TAGS = {tag for _, tags in ARMOR.values() for tag in tags}
REQUESTS = TAGS | armor_plan.PREVENT | {"前排", "保甲", "保武", "连段", "子龙朱雀", "八阵图", "破障"}
UNGRADED = "未知"
HALBERDS = {"方天画戟", "真方天画戟"}
# Only these upgrades have a route objective. Starter gear may be on the
# ground after a handoff but must never generate a new detour.
SHARED = ("关羽", "张飞", "赵云")
GEAR = {
    "关羽": ("青龙偃月刀", "凤翔烈阳刀"), "张飞": ("丈八蛇矛",),
    "赵云": ("红缨梨花枪",), "马超": ("青釭剑", "倚天剑", "玄铁鸳鸯简"),
    "黄忠": ("祝融神火弓", "猛虎劈山弓", "天火双煞", "毒龙铁胎弓"),
    "孔明": ("五火神焰扇", "赤峰剑", "巫羽", "天罡劈水扇"),
    "貂蝉": ("血匕首", "飞天虎爪"), "庞统": ("巫刀", "吴钩"), "孙权": ("盘龙三节棍",)
}
OWNER = {item: (who,) for who, items in GEAR.items() for item in items}
OWNER.update({"方天画戟": SHARED, "真方天画戟": SHARED})
BASE_WEAPONS = {"长剑": ("孔明", "马超"), "长枪": ("赵云",), "大砍刀": ("关羽",),
                "蛇矛": ("张飞",), "长弓": ("黄忠",), "匕首": ("貂蝉",),
                "弯刀": ("庞统",), "长槊": ("孙权",)}
ITEM_ALIASES = {"明光甲": "明光铠", "反刃铠": "反刃甲", "初始武器": "初始",
                "裸装": "无甲", "無甲": "无甲", "无": "无甲", "?": UNGRADED}
# See references/usage.md. A warning means "verify the relevant move first",
# not that every move, form or version locks out every special.
SKILL_LIMITS = HALBERDS | {"青釭剑", "飞天虎爪", "盘龙三节棍",
                           "祝融神火弓", "猛虎劈山弓", "天火双煞", "毒龙铁胎弓"}
PROFILES = {
    "青龙偃月刀": "先以惯用刀招试距离，够用就把互斥密室让给缺弓的黄忠",
    "凤翔烈阳刀": "火属性。清兵先试一刀，要收将时留意燃烧会抢尾刀",
    "丈八蛇矛": "先完成踏云天衣跳取长矛，再换甲。用矛尖试距离，别把队友的目标打出屏",
    "红缨梨花枪": "血赵云接子龙朱雀优先保枪。队友点 A 弹起目标后，确认仍在屏内再出招",
    "真方天画戟": "对木人和熊实见火伤，可以试破障。血赵云要出子龙朱雀前，先换回枪并查手持",
    "方天画戟": "同熊四击未见真方天画戟的火伤。留意末段击飞和封招，想用原超杀先换回原武器",
    "青釭剑": "短普攻试第一轮，想用百鸟朝凤先换回原武器",
    "倚天剑": "两位马超均实测四段站 A，能用空中百鸟朝凤和兽咬",
    "玄铁鸳鸯简": "起手一次 A 可连续命中两次，先看落点再接。两位马超保留五组方向 B",
    "祝融神火弓": "火箭清一线。保护任务目标时先避开射线，另留近身解围的武器",
    "猛虎劈山弓": "爆炸箭打聚集目标。队友控场收将时先停射，避免提前击杀",
    "天火双煞": "普通黄忠射箭实见两次伤害。猛黄忠能保留独劈华山，射箭另测命中",
    "毒龙铁胎弓": "普通黄忠五招可用，猛黄忠要出独劈华山先换回长弓。队友收将前提早停射",
    "五火神焰扇": "五火神焰扇普攻易打飞。血赵云的子龙朱雀仍在命中时，用下前 A 补，向左 214A，向右 236A",
    "天罡劈水扇": "天罡劈水扇可控场。孙权战子龙朱雀仍在打时，见 2 HIT 再按 A 补",
    "巫羽": "爆炸、单击普攻。先试一击和落点，别照搬天罡劈水扇的连续 A",
    "赤峰剑": "电属性。孙权战子龙朱雀仍在打时，见 3 HIT 再按 A，补完就撤",
    "血匕首": "近身试连 A，下一刀会击飞时让出队友的落点",
    "飞天虎爪": "先试短连段，要用蜂鸣等超杀时保留原武器",
    "巫刀": "先试短连段。已有巫刀时可把限时箱留给缺装备的队友",
    "吴钩": "近身试刀，保住关键控制。龟房同队孔明要天罡劈水扇时先协商开箱次序",
    "盘龙三节棍": "实测对同一程昱四次 A 八击。先让队友护背，留长槊以便换回",
}
ARMOR_USE = {
    "太平道袍": "毒区由穿袍者在前接敌，仍要留好路线需要的薤叶芸香",
    "青铜甲": "贵重物多的席位防偷，交甲时等 Start 盘显示防具名",
    "锁子甲": "负责火区开箱。换甲前先确认下一幕是否还要防火",
    "明光铠": "火区走前面。换成蛮王藤甲后可把旧甲交给要过火洞的队友",
    "黄袍": "留给要攒气发动下一轮阵法的席位，防御低，靠错线蓄气",
    "踏云天衣": "先帮张飞取到顶包再换甲。跳跃次数以当前机台为准",
    "反刃甲": "反伤可能抢招降尾刀，压到残血就让开，别故意挨打",
    "天师道袍": "有雷击、爆炸或盗贼时护送持有关键道具的席位",
    "霸王战甲": "负责穿过火线和接近会打晕人的敌人，仍要防击退",
    "于吉仙衣": "火区近战或易被打晕的席位优先，别拿来硬吃爆炸",
    "鱼鳞宝衣": "遇木化、混乱先由穿甲者近身，另一席留在安全线",
    "张鲁战袍": "火洞与毒区优先，换高防甲前确认有人接手防火防毒",
    "风神袍": "横走更快。血赵云短按先测步距，别照搬反刃甲的跑位时长",
    "秦皇宝甲": "要顶冰属性时穿。等旧甲落地再分给下一位",
    "鹤羽宝衣": "炸弹、眩晕威胁前交给开路者，队友别一起站爆点",
    "金丝战袍": "出招不易被打断，仍会扣血。留给需要站稳完成动作的队友",
    "蚩尤战甲": "对付木化和混乱，过火洞要另找防火装",
    "蛮王藤甲": "防冰雷但不防火，迎黄盖火攻先找张鲁战袍或锁子甲。没有防火甲就躲开火线",
}


# 面右记法。也接受指定方向，给没有列出中文招名的招式留入口。
NAMED_MOVES = {
    "八阵图": ("82", ("孔明",)), "落雷术": ("46", ("孔明",)),
    "日月双华": ("236", ("血赵云",)), "猛龙出闸": ("46", ("血赵云",)),
    "子龙朱雀": ("28", ("血赵云",)), "长枪阵": ("82", ("血赵云",)),
    "火弓阵": ("41236", ("血赵云", "黄忠", "猛黄忠")),
    "百鸟朝凤": ("236", ("马超", "锦马超")), "兽咬": ("46", ("马超", "锦马超")),
    "独劈华山": ("236", ("猛黄忠",)), "火牛撼地": ("28", ("张飞",)),
    "蜂鸣": ("46", ("貂蝉", "伪貂蝉")), "云里翻": ("28", ("貂蝉", "伪貂蝉")),
    "蝉蜕": ("82", ("貂蝉", "伪貂蝉")), "蝶舞": ("41236", ("伪貂蝉",)),
    "一刺定江山": ("236", ("孙权",)), "天灯阵": ("28", ("孙权",)),
    "霸王咆哮": ("28", ("霸孙权",)),
}
DIRECTIONS = {m + "B" for m in wd.MOVES}
REQUESTS.update(set(NAMED_MOVES) | DIRECTIONS | {"保留五招"})


def weapon_profile(hero, weapon):
    """已报手持或候选武器。HUD 编号和战斗编号不同。None 表示未核对，空列表表示五招均耗气。"""
    if weapon == UNGRADED:
        return None
    who = CHARACTERS.index(hero)
    if weapon == "初始":
        weapon = wd.BASE[CHARACTERS[who % 9]]
    if CHARACTERS[who % 9] not in OWNER.get(weapon, BASE_WEAPONS.get(weapon, ())):
        return None
    code = wd.IDS[weapon]
    key = int(code[-2:], 16)
    _, value, effect = wd.CATALOG[key]
    blocked = wd.blocked(who, key)
    if blocked is None:
        unavailable = None
    else:
        unavailable = [m + "B" for m in blocked]
    tips = {
        "青釭剑": ("两次" if hero == "马超" else "三次") + "普通 A 收尾，236B 要先跳",
        "五火神焰扇": "单按 A 可打两次，易击飞，子龙朱雀期间改用下前 A",
        "赤峰剑": "普通孔明对甘宁三次 A 共四击实扣 77。看落点再接，第四次未增伤" if hero == "孔明" else None,
        "巫羽": "普通孔明贴曹操打一次实扣 21，追加三次 A 没多扣。先试一击",
        "玄铁鸳鸯简": "普通马超单按 A 两击实扣 36，锦马超单按扣 28、两次扣 44。236B 要先跳",
        "盘龙三节棍": "墙角四次 A 实测八击。长槊保留更多 B 招",
    }
    if who % 9 == 3 and key in wd.CHALLENGE[3]:
        note = "同位近身四次 A 实扣 " + ("41" if hero == "黄忠" else "36") + "。箭伤另算"
    elif who % 9 == 6:
        note = "贴墙四次 A 实测五击"
    elif who == 11 and weapon in HALBERDS:
        note = "同一只熊四次 A 都能打中，近身飞天未起手"
    else:
        note = tips.get(weapon)
    return dict(name=weapon, id=code, factor64=value, power_percent=wd.power_percent(value),
                effect=effect, blocked_b=unavailable, normal_a=note)


def move_risk(hero, item, needs):
    """请求的方向招是否会受影响。未试过的组合保留原武器。"""
    wanted = {NAMED_MOVES[t][0] + "B" for t in needs if t in NAMED_MOVES}
    wanted |= DIRECTIONS if "保留五招" in needs else DIRECTIONS.intersection(needs)
    if not wanted:
        return ""
    profile = weapon_profile(hero, item)
    if profile is None:
        return "手持未确认"
    limits = profile["blocked_b"]
    if limits is None:
        return "这组武将与武器还没有五招对照"
    conflicts = [m for m in limits if m in wanted]
    if conflicts:
        return "、".join(conflicts) + " 对照未扣气"
    return ""


def weapon_text(profile):
    if not profile:
        return ""
    blocked = profile["blocked_b"]
    b = ("五招待测" if blocked is None else
         "、".join(blocked) + " 未扣气" if blocked else "五组方向 B 均能耗气起手")
    parts = [profile["name"], wd.power_text(profile["factor64"]),
             f'因子 {profile["factor64"]}/64', profile["effect"], b]
    if profile["normal_a"]:
        parts.append(profile["normal_a"])
    return "，".join(parts)


def _seat(row, n, seats):
    parts = [p.strip() for p in nf("NFKC", row).split(":")]
    if (len(parts) != n or not all(parts) or parts[0] not in {str(s) for s in seats}):
        raise ValueError("装备参数要注明在场机位，并填全每项，收到 " + row)
    return int(parts[0]), parts[1:]


def inventory(names, seats, bases, owners, normal, gear, needs, ground, *, ranked=False):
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
        if tag in {"朱雀", "朱雀鼎", "朱雀神器"}:
            raise ValueError(f"{s}P 配装招式请写 {s}:子龙朱雀。朱雀神器是背包道具，持有一件时用 --stock {s}:朱雀神器:1")
        if tag == "八阵":
            tag = "八阵图"
        if tag not in REQUESTS:
            raise ValueError("装备需求可用 " + "、".join(sorted(REQUESTS)))
        if tag == "子龙朱雀" and names[s] != "血赵云":
            raise ValueError(f"{s}P 使用子龙朱雀需要血赵云。普通赵云的下上 B 是狂风术")
        if tag == "八阵图" and names[s] != "孔明":
            raise ValueError(f"{s}P 使用八阵图需要普通孔明")
        if tag in NAMED_MOVES and names[s] not in NAMED_MOVES[tag][1]:
            raise ValueError(f"{s}P {names[s]} 与已核对的 {tag} 武将不符，其他招请按面右输入方向 B")
        targets[s].add(tag)
    floor = [item(x) for x in ground]
    for x in floor:
        if (x not in ARMOR or x == "无甲") and x not in owners:
            raise ValueError("未知地上装备 " + x + "。只填已确认的掉落")
    if ranked:
        if sum(x in ARMOR for x in floor) > 18 or sum(x in owners for x in floor) > 8:
            raise ValueError("一次最多比较十八件地面甲、八件武器")
    elif len(floor) > 8:
        raise ValueError("每次最多比较八件眼前掉落，移动后重新核对")
    return current, targets, floor


def _armor_plan(seats, current, needs, floor, profile=None):
    """每件先在地上才能拿。换下的旧甲可由下一人拿，避免凭空轮换。"""
    initial = tuple(current[s][1] for s in seats)
    pool = tuple(sorted(x for x in floor if x in ARMOR))
    prefs = [needs[s] & TAGS for s in seats]

    def value(worn):
        if profile:
            return profile.rank(worn, initial)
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
                if item == old or (profile and seat in profile.avoid and item == "反刃甲"):
                    continue
                # Do not sacrifice a declared task or lower defense for an unrelated stat.
                old_tags = prefs[i].intersection(ARMOR[old][1])
                new_tags = prefs[i].intersection(ARMOR[item][1])
                special = profile and profile.useful_change(seat, old, item)
                if not old_tags <= new_tags or (old_tags == new_tags and not special
                                                and ARMOR[item][0] <= ARMOR[old][0]):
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
    choose.cache_clear()
    moves = [dict(seat=s, take=x, release=None if old == "无甲" else old,
                  change=ARMOR[x][0] - ARMOR[old][0],
                  gain=sorted(set(ARMOR[x][1]) - set(ARMOR[old][1])),
                  lose=sorted(set(ARMOR[old][1]) - set(ARMOR[x][1])))
             for s, x, old in path]
    return dict(zip(seats, final)), moves, list(left)


def _relay_plan(seats, current, needs, floor, baseline, profile=None):
    """Try one confirmed Start + B+C handoff, then replan the whole pickup chain."""
    original = tuple(current[s][1] for s in seats)

    def rank(plan):
        final, moves, _ = plan
        worn = tuple(final[s] for s in seats)
        if profile:
            return profile.rank(worn, original) + (-sum(bool(m.get("drop_only")) for m in moves), -len(moves))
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
        final, picks, remaining = _armor_plan(seats, interim, needs, floor + [armor], profile)
        if final[seat] == armor or not any(m["seat"] != seat and m["take"] == armor for m in picks):
            continue
        send = dict(seat=seat, take=None, release=armor, change=-ARMOR[armor][0],
                    gain=[], lose=list(ARMOR[armor][1]), drop_only=True)
        proposal = final, [send] + picks, remaining
        if rank(proposal) > rank(best):
            best = proposal
    return best


def _weapons(names, seats, bases, owners, current, needs, floor, halberd_seat, space, goals, spares):
    """Plan one immediate pickup per seat. Maximize team coverage across legal matchings."""
    weapons = sorted((x for x in floor if x in owners),
                     key=lambda x: (goals.index(x) if x in goals else len(goals), len(owners[x]), x))

    def option(item, seat):
        if bases[seat] not in owners[item] or space[seat] == 0:
            return None
        held = current[seat][0]
        if held == "初始":
            held = wd.BASE[bases[seat]]
        if (held == item or item in spares[seat] or
                (item in HALBERDS and halberd_seat is not None and seat != halberd_seat)):
            return None
        initial = held == "初始" or held in BASE_WEAPONS
        risk = move_risk(names[seat], item, needs[seat])
        breaks = (item in SKILL_LIMITS and "连段" in needs[seat]) or bool(risk)
        if item in HALBERDS and names[seat] == "血赵云" and "破障" not in needs[seat]:
            breaks = True
        equip = "保武" not in needs[seat] and not breaks
        explicit = ((item == "长剑" and held == "青釭剑") or
                    (item in HALBERDS and "破障" in needs[seat]) or
                    (item == "红缨梨花枪" and "子龙朱雀" in needs[seat]))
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
        if item == "长剑":
            action = "确认包内没有长剑再点 A，先作备用"
        elif not equip:
            action = "有空格才收作备用，保留手中武器"
        elif (not initial and not explicit) or item in SKILL_LIMITS:
            action = "先收作备用，核对招式再决定切换"
        else:
            action = "收下，安全时试装"
        if not known:
            action = "先查空格，再" + action
        reason = PROFILES.get(item, "先看主力招式与当前武器的差别")
        if item == "长剑":
            reason = ("青釭剑限制空中百鸟朝凤和兽咬，换回长剑可恢复" if current[seat][0] == "青釭剑"
                      else "普通孔明与普通马超已验证可互拾长剑，换装前核对手持和备用")
        profile = weapon_profile(names[seat], item)
        risk = move_risk(names[seat], item, needs[seat])
        if risk:
            reason = risk + "。保住指定招式，等确认后再换。" + reason
        moves.append(dict(item=item, seat=seat, action=action, reason=reason,
                          weapon_profile=profile, move_warning=risk))
    return moves


def evaluate(team, seats, families, owners, normal, gear=(), needs=(), ground=(), halberd_seat=None,
             space=(), goals=(), handoff=False, *, against=None, threat=None, hp=(), spare=()):
    names, bases = dict(zip(seats, team)), dict(zip(seats, families))
    ranked = bool(against or threat or hp)
    owners = {**owners, "长剑": BASE_WEAPONS["长剑"]}
    current, wants, floor = inventory(names, seats, bases, owners, normal, gear, needs, ground, ranked=ranked)
    spares = {s: set() for s in seats}
    for row in spare:
        seat, (raw,) = _seat(row, 2, seats)
        item = normal(raw)
        held = current[seat][0]
        if held == "初始":
            held = wd.BASE[bases[seat]]
        if (bases[seat] not in owners.get(item, BASE_WEAPONS.get(item, ()))
                or held == item or item in spares[seat]):
            raise ValueError(f"{seat}P 备用武器不适用或重复，请核对手持和背包中的 {item}")
        spares[seat].add(item)
    life = {}
    for row in hp:
        seat, (value,) = _seat(row, 2, seats)
        if (seat in life or not value.isascii() or not value.isdecimal() or len(value) > 3
                or not 1 <= int(value) <= 128):
            raise ValueError("每席只报一次 1 到 128 的当前实血，已退场的席位不要参与分配")
        life[seat] = int(value)
    if ("丈八蛇矛" in goals and "丈八蛇矛" not in floor
            and all(weapon != "丈八蛇矛" for weapon, _ in current.values())):
        # One declared weapon goal. If multiple relatives are present, choose a seat explicitly.
        flying = [s for s in seats if bases[s] == "张飞"]
        if len(flying) == 1:
            wants[flying[0]].add("跳跃")
    profile = None
    if ranked or any(tags & armor_plan.PREVENT for tags in wants.values()):
        profile = armor_plan.Profile(seats, names, wants, against, threat or "普通", life)
    vacancies = dict.fromkeys(seats)
    for row in space:
        seat, (count,) = _seat(row, 2, seats)
        if vacancies[seat] is not None or len(count) != 1 or count not in "012345678":
            raise ValueError("每人只报一次普通背包的空格数，范围是 0 到 8")
        vacancies[seat] = int(count)
    for seat in seats:
        if len(spares[seat]) + (vacancies[seat] or 0) > 8:
            raise ValueError(f"{seat}P 备用武器与空格合计超过八格")
    armor_ready = all(a != UNGRADED for _, a in current.values())
    weapon_ready = all(w != UNGRADED for w, _ in current.values())
    warnings = []
    if "长剑" in floor:
        warnings.append("长剑与赤峰剑外形相同。确认是长剑再交接，手持或包内有长剑不能再捡。")
    if not armor_ready and (handoff or any(x in ARMOR for x in floor)):
        warnings.append("有防具未核实。全员先用自己的 Start，看清旧甲后再决定归属。")
    if not weapon_ready and any(x in owners for x in floor):
        warnings.append("有武器未核实。先查当前手持和备用，再分武器。")
    final = {s: current[s][1] for s in seats}
    moves, left, weapons = [], [], []
    if armor_ready:
        plan = _armor_plan(seats, current, wants, floor, profile)
        if handoff:
            plan = _relay_plan(seats, current, wants, floor, plan, profile)
        final, moves, left = plan
    if weapon_ready:
        weapons = _weapons(names, seats, bases, owners, current, wants, floor, halberd_seat,
                           vacancies, goals, spares)
    roster = []
    for s in seats:
        old, armor = current[s]
        need = sorted(wants[s])
        missing = sorted((wants[s] & TAGS) - set(ARMOR[final[s]][1])) if armor_ready else []
        if missing:
            warnings.append(f'{s}P 此轮未满足 ' + '、'.join(missing))
        risk = move_risk(names[s], old, wants[s])
        if risk:
            warnings.append(f"{s}P 当前 {old}，{risk}。先查背包，保留能用所需招式的武器。")
        elif old in SKILL_LIMITS and "连段" in wants[s]:
            warnings.append(f"{s}P 要保连段，先试 {old} 的击飞和收尾，确认备用武器在包里。")
        roster.append(dict(seat=s, player=names[s], weapon=old, armor=armor, free_slots=vacancies[s],
                           spare=sorted(spares[s]),
                           defense=ARMOR.get(armor, (None,))[0], needs=need,
                           weapon_use=PROFILES.get(old), armor_use=ARMOR_USE.get(armor),
                           weapon_profile=weapon_profile(names[s], old), move_warning=risk,
                           planned_armor_use=ARMOR_USE.get(final[s]),
                           planned_armor=final[s], planned_defense=ARMOR.get(final[s], (None,))[0]))
    if profile:
        for row in roster:
            row.update(profile.data[row["seat"]])
            row["planned_factor64"] = armor_plan.FACTORS.get(row["planned_armor"])
        analysis = profile.explain(final)
        warnings.extend(analysis["flags"])
    if any(m.get("drop_only") for m in moves):
        warnings.append("只在安全位置转甲。Start 看到防具名再按 B+C。未显示甲时会丢普通物品，可能一整叠。")
    if moves:
        warnings.append("每次只让收件人点 A。旧甲落地先核名称，再让下一人接。地上不符立即重算。")
    if weapons:
        warnings.append("武器先进普通背包，C 选中并收盘，D 切换。核对招式和容量，别覆盖神龙古水或任务物品。")
    return dict(roster=roster, floor=floor, armor_profile=analysis if profile else None,
                armor_ready=armor_ready, weapon_ready=weapon_ready,
                armor_moves=moves, weapon_moves=weapons, remaining_armor=left, warnings=warnings)


def describe(plan):
    def show(a):
        return a if a not in ARMOR else f"{a}（{ARMOR[a][0]}%）"

    out = ["当前穿戴与实际掉落。百分数按基础防具因子取整，每招还受属性和取整影响。"]
    if plan.get("armor_profile"):
        out.extend(armor_plan.report(plan["armor_profile"]))
    for row in plan["roster"]:
        line = f'{row["seat"]}P {row["player"]}　{row["weapon"]}　{show(row["armor"])}'
        if "incoming64" in row:
            line += f'　来袭系数 {row["incoming64"]}'
            if row["element64"] is not None:
                line += f'　属性系数 {row["element64"]}'
            if row["hp"] is not None:
                line += f'　实血 {row["hp"]}'
        if row["free_slots"] is not None:
            line += f'　背包空 {row["free_slots"]} 格'
        if row.get("spare"):
            line += "　备用 " + "、".join(row["spare"])
        if row["needs"]:
            line += "　需要 " + "、".join(row["needs"])
        if row["armor"] != row["planned_armor"]:
            line += "　拟换 " + show(row["planned_armor"])
        out.append(line)
        if row.get("weapon_profile"):
            out.append("  武器　" + weapon_text(row["weapon_profile"]))
        if row["weapon_use"]:
            out.append("  手持　" + row["weapon_use"])
        if row["armor_use"]:
            out.append("  身上　" + row["armor_use"])
        if row["planned_armor"] != row["armor"] and row["planned_armor_use"]:
            out.append("  换后　" + row["planned_armor_use"])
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
        if m.get("weapon_profile"):
            out.append("  换上后　" + weapon_text(m["weapon_profile"]))
    out.extend(plan["warnings"])
    return out
