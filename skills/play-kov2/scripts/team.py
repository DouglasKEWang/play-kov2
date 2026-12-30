"""按阵容比较《三国战纪2 群雄争霸》中国版 204 的 N 模式路线。离线只读。"""
import argparse
import itertools
import json
import unicodedata
from typing import NamedTuple

import allies
import armor_plan
import equipment
from fbarr import xinye as city
from supplies import ALIASES as SUPPLY_NAMES, ITEMS as SUPPLY_ITEMS, plan_supplies


PAIRS = (("关羽", "逆关羽"), ("张飞", "莽张飞"), ("赵云", "血赵云"),
         ("马超", "锦马超"), ("黄忠", "猛黄忠"), ("孔明", "智孔明"),
         ("貂蝉", "伪貂蝉"), ("庞统", "隐庞统"), ("孙权", "霸孙权"))
BASE = {name: group[0] for group in PAIRS for name in group}
ALIASES = {**SUPPLY_NAMES, "血赵": "血赵云", "红樱梨花枪": "红缨梨花枪", "梨花枪": "红缨梨花枪",
           "五火神扇": "五火神焰扇", "张合": "张郃",
           "诸葛亮": "孔明", "智诸葛亮": "智孔明", "红张飞": "莽张飞", "血云": "血赵云",
           "赤锋剑": "赤峰剑", "赤锋": "赤峰剑", "赤峰": "赤峰剑",
           "天火双煞弓": "天火双煞", "青钢剑": "青釭剑", "玄铁鸳鸯剑": "玄铁鸳鸯简", "盘龙三结棍": "盘龙三节棍",
           "火扇": "五火神焰扇", "冰扇": "天罡劈水扇",
           "许诸": "许褚", "許褚": "许褚", "許諸": "许褚", "吕布": "吕布令"}
SHARED, GEAR, OWNER = equipment.SHARED, equipment.GEAR, equipment.OWNER
SPECIAL = (*allies.PROFILES, "真吕布")
LOSSES = ("夏侯惇", "牛金", "徐晃", "玄武神器", "神龙古水", "薤叶芸香", "火焰弹", "选人密码")
WHITE = {"dam": "A 水淹白河", "forest": "B 白河上游"}
FORK = {"rescue": "A 救少主", "help": "B 江夏找援军"}
FIFTH = {"left": "曹线 · 北彝陵左室", "right": "曹线 · 北彝陵右室",
         "gourd": "曹线 · 葫芦口", "wagon": "曹线 · 江陵道救黄盖上马车",
         "front": "吴线 · 南郡正门", "back": "吴线 · 城后下水道"}
ENDING = {"normal": "按通常终战推进", "cut": "古墓选斩吕布", "spare": "古墓留命收吕布",
          "true": "跳过古墓吕布，核对人数分数门槛并捡再战金牌"}


class Path(NamedTuple):
    white: str
    fork: str
    fifth: str
    end: str

    @property
    def wei(self):
        return self.fifth in ("left", "right", "gourd", "wagon")

    def route(self):
        return [WHITE[self.white], FORK[self.fork], "A 追击曹军" if self.wei else "B 迎击追兵 · 吴船左舱",
                FIFTH[self.fifth], ENDING[self.end]]


def normalize(value):
    key = unicodedata.normalize("NFKC", value).strip().replace("·", "")
    for prefix in ("普通", "正"):
        if key.startswith(prefix) and key[len(prefix):] in BASE:
            key = key[len(prefix):]
    return ALIASES.get(key, key)


def choices(p, bases, goals, lost, held=()):
    """Return opportunities, not promises. A cross-route alternative counts once."""
    offers = {}

    def add(chapter, item, action):
        if item in OWNER:
            if not set(OWNER[item]).intersection(bases):
                return
        elif item not in goals and not (item == "徐晃" and "许褚" in goals
                                        and p.fifth in ("left", "right")):
            return
        offers[item] = (chapter, action)

    if "夏侯惇" not in lost and "火焰弹" not in lost:
        add(1, "夏侯惇", "压低血量，引到雷区用火攻触发劝降，选劝降后再击败")
    add(1, "青龙偃月刀", "天亮前撞夏侯惇三次，其他人停火")
    add(2, city.DAGGER, city.ROOF_DAGGER)
    add(2, city.KNIFE, city.ROOF_KNIFE)
    if p.white == "forest":
        add(2, "祝融神火弓", "上游瓦罐处向上，破右上铁箱")
    else:
        add(2, "曹仁", "曹仁登场后破闸，留技能完成最后一击")
    add(3, "红缨梨花枪", "护第二批老人，留兵在尽头两草堆间向上。先拦下路踢箱工兵，赵云开右下木箱")
    add(3, "丈八蛇矛", "先领踏云天衣，能开井前栅栏就进屋三跳打包袱。桥上吓退会影响虎符")
    if p.fork == "rescue":
        add(3, "青釭剑", "破两批冲车，撞胖子阵的弓兵队长")
        add(3, "五火神焰扇", "井口先确认孔明在队。留兵，一人贴井向右加 B，入井后另一人 A 捡阿斗再跳。先右口再冲最左口，上箱反刃甲，下方首漂箱查五火神焰扇")
        if "选人密码" not in lost:
            add(3, "虎符", "先在莽张飞头像开密码，打倒孟获，不要吓退")
    elif "选人密码" not in lost:
        add(3, "令旗", "先在普通庞统头像开密码，司马懿剩一条以内冲撞")
    if "神龙古水" not in lost:
        if "选人密码" not in lost and "真方天画戟" in goals:
            add(3, "真方天画戟", "开局第三条密令在普通马超处输入。张郃由物资计划指定的人救一次，复战时错线让路，66A 撞出真方天画戟，看到掉物再捡")
        add(3, "张郃", "争取 60 秒内击倒。按物资计划救一次，若要真方天画戟先撞，再打倒招降")

    if p.wei:
        if "牛金" not in lost:
            add(4, "牛金", "优先速杀。兵策控场，分席换曹仁、张郃，见归降对话和令牌再捡。优先留给孔明刷分")
            add(4, "吴钩", "牛金争取 30 秒内速杀")
        if "徐晃" not in lost:
            add(5, "徐晃", "第一战抢在逃走前击倒。看归降对白和令，收许褚先留一次")
        if p.fifth in ("left", "right") and "徐晃" not in lost:
            add(5, "许褚", "北彝陵确认开石。徐晃收尾，见闪光切回本体贴身蹲下")
        add(5, "程昱", "由个人达四千五百万分的角色挡下曹操出场攻击，见归降才算")
        add(5, "曹操", "准备两神器与民兵策，先核实是否要保留白虎神器给终战")
        if p.fifth == "left" and "火焰弹" not in lost:
            add(5, "凤翔烈阳刀", "速杀徐晃，进洞打许褚走左。关羽整叠放栅栏，再另取一枚引爆")
        if p.fifth == "right" and "火焰弹" not in lost:
            add(5, "天火双煞", "速杀徐晃，进洞打许褚走右。点燃弩车，向右撞车开路")
        if p.fifth == "gourd":
            add(5, "盘龙三节棍", "不进许褚洞，葫芦口洞内清兵贴右蹲行，破铁箱")
            if "夏侯惇" in held or ("夏侯惇" not in lost and "火焰弹" not in lost):
                add(5, "夏侯渊", "夏侯惇击倒夏侯渊，维持降将形态在倒地处按 A+B")
                add(5, "飞天虎爪", "第一章先收夏侯惇。用他击倒夏侯渊，在倒地处按 AB")
        add(5, "巫羽", "个人四千五百万分，挡下曹操对程昱的攻击")
        add(5, "倚天剑", "曹操身上命中五次冲撞")
    else:
        add(4, "赤峰剑", "吴船左舱从罩灯算第一盏，打第 3、5 盏，清兵后第 6 盏两下。五箱按箱盖分组，先打三个相同的，再打另两个，最后破铁箱")
        add(4, "盘龙三节棍", "左舱按大小顺序开箱，左上箱留给孙权")
        add(4, "甘宁", "个人三千万分的角色补最后一击，曹军线与吴军线二选一")
        add(4, "猛虎劈山弓", "个人三千万分，争取由黄忠收尾甘宁")
        if p.fifth == "front":
            add(5, "周泰", "个人五千万分的角色收尾，权衡放弃人参")
            add(5, "玄铁鸳鸯简", "马超或锦马超在场，个人五千万分的玩家收尾周泰")
            add(5, "毒龙铁胎弓", "周泰战后别急着过桥。黄忠撞从城门跳出的第一名浅色弓兵，停步后点 A 核对入袋")
            if "薤叶芸香" not in lost:
                add(5, "天罡劈水扇", "正门上行，薤叶芸香喂龟，三轮只打铁箱")
                add(5, "吴钩", "正门上行，薤叶芸香喂龟，三轮只打木箱")
        else:
            add(5, "飞天虎爪", "背后跟睡兵换边蹲。入室踩板，先开四角再开中央第一箱")
            if "方天画戟" in goals:
                add(5, "方天画戟", "踩板，四角后开中央箱，躲滚石等第二箱")
    if p.end == "cut" and "方天画戟" not in offers:
        add(6, "方天画戟", "古墓跟真左慈，击败吕布后选斩")
    if p.end == "spare":
        add(6, "吕布令", "古墓跟真左慈，打倒吕布后选留命")
    if p.end == "true":
        add(6, "真吕布", "剧情 N 单人参考七千万，多人合计一亿。避开古墓吕布，末区捡再战金牌，看首领名")
    return offers

def recommend(team, goals=(), lost=(), white=None, fork=None, side=None, fifth=None,
              end=None, halberd_seat=None, seats=None, stock=(), fire_target=4,
              gear=(), needs=(), ground=(), space=(), handoff=False, *,
              seals=(), seal_drops=(), scores=(), focus=None, gauges=(), water_given=False,
              sixth=None, refill=None, tablets=None, against=None, threat=None, hp=(), xinye="auto",
              spare=()):
    if xinye not in city.OPTIONS:
        raise ValueError("新野开场请选择 auto、armory 或 roof")
    if sixth not in (None, 'raft', 'cave'):
        raise ValueError('第六章选 raft 下桥，或 cave 走火焰洞')
    if not (1 <= len(team) <= 4):
        raise ValueError("请按席位顺序输入一至四名武将")
    seats = list(range(1, len(team) + 1)) if seats is None else list(seats)
    if (len(seats) != len(team) or any(type(s) is not int or not 1 <= s <= 4 for s in seats)
            or len(set(seats)) != len(team)):
        raise ValueError("--seats 应为每位武将分配一个不同的实际席位，范围是 1 到 4")
    for name in team:
        if name not in BASE:
            raise ValueError("无法识别武将 " + name + "。用 --list 查看阵容")
    bases = [BASE[x] for x in team]
    goals = [normalize(name) for name in goals]
    if len(set(goals)) != len(goals):
        raise ValueError("目标重复，请只列一次")
    for goal in goals:
        if goal in OWNER:
            if not set(bases).intersection(OWNER[goal]):
                raise ValueError(goal + " 需要 " + " / ".join(OWNER[goal]) + " 在队")
        elif goal not in SPECIAL:
            raise ValueError("无法识别目标 " + goal + "。用 --list 查名称")
    lost = [SUPPLY_NAMES.get(item, item) for item in lost]
    for item in lost:
        if item not in LOSSES:
            raise ValueError("未知的已失去条件 " + item)
    if halberd_seat is not None and (type(halberd_seat) is not int or halberd_seat not in seats
                                      or bases[seats.index(halberd_seat)] not in SHARED):
        raise ValueError("用戟席位须对应在队的关羽、张飞或赵云一系")
    kit = equipment.evaluate(team, seats, bases, OWNER, normalize, gear, needs, ground, halberd_seat,
                             space=space, goals=goals, handoff=handoff,
                             against=against, threat=threat, hp=hp, spare=spare)
    current = {row["seat"]: row for row in kit["roster"]}
    # A named goal means one copy for the team. Respect a named halberd user.
    # Ground items are pending, never proof of a pickup.
    fulfilled = set()
    elsewhere = {}
    for item, family in OWNER.items():
        eligible = [s for s, hero in zip(seats, bases) if hero in family]
        holders = [s for s in eligible if current[s]["weapon"] == item or item in current[s]["spare"]]
        if item in equipment.HALBERDS and halberd_seat is not None:
            if item in goals and holders and halberd_seat not in holders:
                elsewhere[item] = holders[0]
            holders = [s for s in holders if s == halberd_seat]
        if holders:
            fulfilled.add(item)
    pending = set(kit["floor"]).intersection(OWNER) - fulfilled
    for item in pending:
        elsewhere.pop(item, None)
    accounted = fulfilled | pending | set(elsewhere)
    route_goals = [goal for goal in goals if goal not in accounted]
    # A floor item is still pending. Neither it nor a duplicate already held
    # justifies a detour. An explicit wish may still request a backup weapon.
    skip = set()
    for item, upgrade in ((city.DAGGER, "飞天虎爪"), (city.KNIFE, city.HOOK)):
        owners = [current[s] for s, base in zip(seats, bases) if base in OWNER[item]]
        if item not in goals and owners and all(
                "保武" in r["needs"] or r["weapon"] == upgrade for r in owners):
            skip.add(item)
    if xinye == "armory":
        skip.add(city.DAGGER)
    if not end:
        ends = ["normal"]
        for item, option in (("方天画戟", "cut"), ("吕布令", "spare"), ("真吕布", "true")):
            if item in route_goals:
                ends.append(option)
    else:
        ends = [end]
    if water_given and "神龙古水" in lost:
        raise ValueError("张郃已收过水时，用 --stock 报当前剩余量，不要把交水条件标为已失")
    seal_stock = allies.inventory(seats, seals)
    held = {name for (_, name), qty in seal_stock.items() if qty}
    options = {}
    for fields in itertools.product([white] if white else WHITE, [fork] if fork else FORK,
                                    [fifth] if fifth else FIFTH, ends):
        path = Path(*fields)
        if side and path.wei != (side == "wei"):
            continue
        if path.fifth in ("left", "right") and "徐晃" in lost:
            continue
        options[path] = {k: v for k, v in choices(path, bases, route_goals, lost, held).items()
                         if k not in accounted and k not in skip}
    if not options:
        raise ValueError("已选阵营、第五章路线或已失条件冲突，请检查 --side、--fifth 和 --lost")

    tally = allies.score_plan(seats, scores)

    def score(path):
        offers = options[path]
        personal = [item for item in offers if item in OWNER and OWNER[item] != SHARED]
        # Earlier requests always win. Count each family once before counting extra weapons.
        covered = {OWNER[item][0] for item in personal}
        available = tuple(item in offers for item in route_goals)
        # Known, already equipped drops do not improve that seat again.
        new_options = [item for item in personal if any(
            hero in OWNER[item] and current[s]["weapon"] != item and "保武" not in current[s]["needs"]
            and not equipment.move_risk(current[s]["player"], item, current[s]["needs"])
            for s, hero in zip(seats, bases))]
        unequipped = {hero for s, hero in zip(seats, bases)
                      if current[s]["weapon"] in ("初始", "长剑", "长枪", "未知")
                      and "保武" not in current[s]["needs"]}
        new_owners = {OWNER[item][0] for item in new_options}
        # Compare the mutually exclusive fifth-chapter upgrades themselves.
        late = {OWNER[item][0] for item in new_options if offers[item][0] == 5}
        improve = len(unequipped & late) if any(v["weapon"] != "未知" for v in current.values()) else 0
        # Explicit goals always win. Otherwise prefer a repeatable scoring route when short.
        scoring = (path.end == "true" and tally["gap"] != 0 and "牛金" not in lost) or "牛金" in offers
        return (available, scoring and path.wei, scoring and path.wei and path.white == "dam",
                improve, len(unequipped & new_owners), len(new_owners), len(new_options),
                len(covered), len(personal), path.end == "normal",
                path.fifth == "gourd", path.fifth == "front")

    best = max(options, key=score)
    offers = options[best]
    notes = []
    if water_given:
        notes.append("张郃已收过水，不再留第二瓶。剩余神龙古水可给缺气者自用。")
        if "张郃" in offers:
            offers["张郃"] = (3, "交水已完成。如要真方天画戟先撞出，再打倒招降")
        if "真方天画戟" in offers:
            offers["真方天画戟"] = (3, "已交水，复战错线让路，66A 撞出真方天画戟，看到掉物再捡")
    if fulfilled:
        notes.append("已经手持，不重复争取　" + "、".join(sorted(fulfilled)))
    if pending:
        notes.append("地上待确认　" + "、".join(sorted(pending)) +
                     "。只按眼前分配处理，捡起先查背包。若消失或错过，更新掉落和已失条件再算。")
    for item, holder in sorted(elsewhere.items()):
        notes.append(f"{item} 在 {holder}P 手中，指定给 {halberd_seat}P 的目标未完成。"
                     "先核备用武器、背包空格和能否转交。不要重取或直接丢手上武器。")
    if len(team) >= 3:
        notes.append("先核全队装备。三四人若走屋顶，第二屏铁甲兵有额外锁子甲的攻略记录，见到再分。")
        if not kit["armor_ready"] or not kit["weapon_ready"]:
            notes.append("未报齐时只列候选路线，用 --gear 配齐每席，用 --ground 报眼前掉落。")
    if len(team) != len(set(bases)):
        notes.append("同系武将共用掉落。先确认本局可同选，每份装备只记一位物主。")
    if best.fork == "rescue" and "张飞" in bases:
        notes.append("井口和栅栏对留兵的要求不同。要五火神焰扇就先保井，再看栅栏或桥头机会。")
    if not best.wei and best.fifth == "front" and {"天罡劈水扇", "吴钩"}.intersection(offers):
        if {"天罡劈水扇", "吴钩"}.issubset(offers):
            first = next((x for x in goals if x in ("吴钩", "天罡劈水扇")), "天罡劈水扇")
            second = "吴钩" if first == "天罡劈水扇" else "天罡劈水扇"
            offers[second] = (5, "如已取" + first + "，全员蹲中央石板至房内计时归零，争取追加箱")
            # Present the optional second box after the normal one.
            offers[second] = offers.pop(second)
            notes.append("龟房先取" + first + "。第二把看追加箱，不能把铁木两类混打。")
    if {"方天画戟", "真方天画戟"}.intersection(offers):
        notes.append("戟可能封招。血赵云练飞天或猛龙出闸时保留枪，换戟前先复核分工。")
    if "选人密码" not in lost:
        notes.append("新开局先查 hidden.md。大陆 204 的 N、R、C 由 1P 在普通庞统、莽张飞、普通马超处"
                     "依次同按 B+C+D 各六次，每条倒计时回到 9 再换头像。E 跳过。")
    if best.fifth in ("left", "right"):
        notes.append("第五章徐晃首战须在逃走前速杀。没开石改用 --side wei --lost 徐晃 重新评估。")
        if "火焰弹" in lost:
            notes.append("缺火焰弹仍可争取收许褚，先放弃依赖火攻的火刀或天火双煞。")
    duo = best.wei and {"孔明", "血赵云"}.issubset(team)
    scoring = (focus == "刷分" or (not focus and best.end == "true" and tally["gap"] != 0))
    niu_left = [n for (_, name), n in seal_stock.items() if name == "牛金"]
    corner = duo and scoring and "牛金" not in lost and (not niu_left or any(niu_left))
    if duo and {"徐晃", "许褚"}.intersection(offers) and not corner:
        notes.append("牛金后紧接徐晃，走子龙朱雀速杀时孔明和血赵云各留一格。先看神龙古水和气，缺气者打路兵。"
                     "八阵图托住，轻点 A，血赵云同线接子龙朱雀。")
    if best.end == "true":
        notes.append("进古墓打过普通吕布就不能再沿这条线挑战真吕布。")
        if tally["gap"] != 0:
            if best.wei and "牛金" not in lost:
                if niu_left and not any(niu_left):
                    notes.append("牛金零次，等军令状实际补充后再部署。先用本体接力和结算分。")
                elif scoring:
                    notes.append("优先速杀收牛金，第四章留格捡令，赤壁用来刷分。")
            else:
                notes.append("本局不再指望牛金，改用厚血目标的接力连段和过关奖励追分。")
    if "血赵云" in team:
        notes.append("绿色 SELECT MODE 阶段先调出十八将，选择 N，接力时点亮多人连段。")

    if len(team) == 2 and set(team) == {"孔明", "血赵云"}:
        if not water_given and not {"张郃", "真方天画戟"}.intersection(route_goals):
            notes.append("保命优先，张郃首次倒地时不交神龙古水。留给缺气者自用，避免追加复战。")
        if not best.wei and "赤峰剑" in offers:
            gun = "血赵云第三章先取红缨梨花枪。" if "红缨梨花枪" in offers else ""
            notes.append(gun + "第四章把吴船左舱的赤峰剑留给普通孔明。"
                         "确认子龙朱雀正在命中，再用赤峰剑点 A，持五火神焰扇则朝目标下前 A。")
    jobs = []
    for item, (chapter, method) in sorted(offers.items(), key=lambda pair: pair[1][0]):
        possible = [i for i, who in enumerate(bases) if who in OWNER.get(item, ())]
        if not possible:
            seat = None
        elif OWNER[item] == SHARED and halberd_seat is not None:
            seat = halberd_seat
        else:
            def prefer(i):
                row = current[seats[i]]
                keep = ("保武" in row["needs"] or bool(equipment.move_risk(team[i], item, row["needs"]))
                        or (item in equipment.HALBERDS and "连段" in row["needs"]))
                return (row["weapon"] == item, keep, "破障" not in row["needs"] if item in equipment.HALBERDS else False,
                        team[i] == "血赵云", row["weapon"] not in {"初始", "长剑", "长枪", "未知"}, bases[i] == "赵云", i)
            seat = seats[min(possible, key=prefer)]
        jobs.append(dict(chapter=chapter, seat=seat, item=item, action=method))
    missed = []
    for goal in goals:
        if goal in offers or goal in accounted:
            continue
        if goal == city.DAGGER and xinye == "armory":
            missed.append(dict(goal=goal, reason="不点火进武器库会错过屋顶第一只鹰",
                               change=[city.ROUTES["roof"]], give_up=["第一间武器库"]))
            continue
        alternatives = [p for p, items in options.items() if goal in items]
        if not alternatives:
            missed.append(dict(goal=goal, reason="已锁路线或已失条件下无可用分支", change=[], give_up=[]))
            continue
        alt = max(alternatives, key=score)
        dropped = [x for x in offers if x not in options[alt]]
        change = [new for old, new in zip(best.route(), alt.route()) if old != new]
        missed.append(dict(goal=goal, reason="与优先目标有冲突", change=change, give_up=dropped))
    tradeoffs = []
    for path in sorted(options, key=score, reverse=True):
        if path == best or path.end != best.end:
            continue
        change = [new for old, new in zip(best.route(), path.route()) if old != new]
        # Explain one decision at a time, counting the coupled chapters 4 and 5 as one.
        if sum(a != b for a, b in zip(best, path)) != 1:
            continue
        added = [g for g in options[path] if g not in offers]
        if added and not any(set(x["gain"]) >= set(added) for x in tradeoffs):
            tradeoffs.append(dict(change=change, gain=added,
                                  give_up=[g for g in offers if g not in options[path]]))
    selections = best._asdict()
    if sixth:
        selections["sixth"] = sixth
    def full_name(hero):
        return "普通" + hero if BASE[hero] == hero else hero

    targets = {j["item"]: (j["seat"], full_name(current[j["seat"]]["player"])) for j in jobs if j["seat"]}
    if xinye == "armory" and city.DAGGER not in accounted and "貂蝉" in bases:
        i = bases.index("貂蝉")
        targets[city.DAGGER] = (seats[i], full_name(team[i]))
    horse = (bool({"孔明", "庞统"}.intersection(bases)) and "火焰弹" not in lost
             and bool({"凤翔烈阳刀", "天火双煞"}.intersection(offers)))
    selections["xinye"] = city.choose(targets, xinye, horse)
    if selections["xinye"] == "armory":
        for job in jobs:
            if job["item"] == city.KNIFE:
                job["action"] = city.GROUND_KNIFE
    supplies = plan_supplies(team, seats, route_goals, lost, selections, offers, stock,
                             fire_target, gauges=gauges, water_given=water_given, corner=corner)
    have_herb = any(v["item"] == "薤叶芸香" and v["count"] for v in supplies["inventory"])
    opening = city.plan(targets, mode=xinye, turtle=best.fifth == "front", have_herb=have_herb, horse=horse)
    priority = None
    if (refill is not None or tablets is not None or seals or seal_drops or scores or focus or best.end == "true"
            or any(item in allies.PROFILES for item in offers)):
        priority = allies.advise(kit, goals, best, seals=seals, drops=seal_drops, scores=scores,
                                 focus=focus, lost=lost, refill=refill, tablets=tablets)
    return dict(mode="群雄争霸 204 N", team=list(team), seats=seats, supplies=supplies, equipment=kit,
                allies=priority,
                want=list(goals), fulfilled=sorted(fulfilled), pending=sorted(pending), held_elsewhere=elsewhere,
                lost=list(lost),
                route=[opening["label"], *best.route()], xinye=opening,
                selections=selections, jobs=jobs, missed=missed,
                tradeoffs=tradeoffs, notes=notes, sends_input=False)


def human(result):
    lines = [result["mode"] + "　候选路线，掉落看本局结果",
             "　".join(f"{i}P {who}" for i, who in zip(result["seats"], result["team"])),
             " → ".join(result["route"]), "新野决策　" + result["xinye"]["reason"]]
    if len(result["team"]) >= 3 or result["equipment"]["floor"] or result["equipment"]["armor_profile"] or any(
            row["armor"] != "未知" or row["weapon"] != "未知" or row["spare"] or row["needs"] or row["free_slots"] is not None for row in result["equipment"]["roster"]):
        lines.extend(equipment.describe(result["equipment"]))
    for entry in result["missed"]:
        lines.append("未满足　" + entry["goal"] + "　" + entry["reason"])
        if entry["change"]:
            lines.append("　改走 " + " → ".join(entry["change"]) + "，会放弃 " + "、".join(entry["give_up"]))
    for message in result["notes"]:
        lines.append("提醒　" + message)
    if result.get("allies"):
        lines.extend(allies.describe(result["allies"]))
    supplies = result["supplies"]
    if supplies["inventory"]:
        lines.append("已报库存　" + "，".join(
            f'{v["seat"]}P {v["item"]}×{v["count"]}' for v in supplies["inventory"]))
    for row in supplies["refills"]:
        lines.append(f"补气　{row['seat']}P 有 {row['full']} 格，预计用 {row['target']} 格。{row['action']}")
    label = {"ready": "已够", "short": "不足或需分装", "unknown": "待核数", "lost": "已错过"}
    for r in supplies["reserves"]:
        who = f'{r["seat"]}P' if r["seat"] else "队伍"
        lines.append(f'预留　{r["purpose"]}　{who} {r["item"]}×{r["count"]}　{label[r["status"]]}')
    sixth = result["selections"].get("sixth")
    if sixth == "cave":
        lines.append("第6章　上方火焰洞，跳过竹筏神龙古水。")
    elif sixth == "raft":
        lines.append("第6章　两人以上留意最右一席，先靠近下箭头，再一起下桥。")
    if sixth or supplies["refills"] or any(k["item"] == "神龙古水" for k in supplies["inventory"]):
        for src in supplies["water_sources"]:
            lines.append(f"神龙古水候选　第{src['chapter']}章　{src['source']}。{src['condition']}")
    for warning in supplies["warnings"]:
        lines.append("注意　" + warning)
    for j in sorted(supplies["actions"] + result["jobs"], key=lambda j: j["chapter"]):
        who = str(j["seat"]) + "P" if j["seat"] else "队伍"
        lines.append(f'第{j["chapter"]}章　{who}　{j["item"]}　{j["action"]}')
    for choice in result["tradeoffs"]:
        lines.append("改走 " + " → ".join(choice["change"]) + " 可争取 " + "、".join(choice["gain"])
                     + ("，会失去 " + "、".join(choice["give_up"]) if choice["give_up"] else ""))
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--team", nargs="+", help="按队伍顺序输入一至四个武将名")
    parser.add_argument("--seats", type=int, nargs="+", help="实际机位，按武将顺序，如 1 3。省略则从 1P 连排")
    parser.add_argument("--stock", nargs="+", default=[], help="逐席已确认库存，如 1:神龙古水:1 3:火焰弹:2。省略为未知")
    parser.add_argument("--gauge", nargs="+", default=[], help="席位:当前整格[:计划用几格]，如 1:1 2:0:2。未报不算")
    parser.add_argument("--water-given", action="store_true", help="已给张郃交过一瓶，按当前剩余神龙古水评估自用")
    parser.add_argument("--fire-target", type=int, default=4, help="第一章火攻预算，0 至 9 枚。0 跳过，默认 4 不是最低要求")
    parser.add_argument("--gear", nargs="+", default=[], help="各席当前装备，如 1:长剑:明光铠 2:初始:无甲。看不清填未知")
    parser.add_argument("--spare", nargs="+", default=[], help="只报背包中已核实的备用武器，如 1:长剑 2:赤峰剑")
    parser.add_argument("--space", nargs="+", default=[], help="普通背包空格数，0 至 8，如 1:0 2:1。未报为未知")
    parser.add_argument("--seal", nargs="+", default=[], help="按席报已持降将和次数，如 1:牛金:1 2:曹仁:0")
    parser.add_argument("--sixth", choices=("raft", "cave"), help="第六章下桥油江，或火焰洞。影响后续神龙古水候选")
    parser.add_argument("--refill", nargs="?", const="auto", metavar="降将",
                        help="每张军令状给拾取者携带的每位降将各补一次。按 --seal 和 --space 比较，急需某将时用 --refill 徐晃")
    parser.add_argument("--tablets", type=int, choices=(1, 2),
                        help="地上实际看到几张军令状。两张时比较集中拾取、分开拾取和借令")
    parser.add_argument("--seal-drop", nargs="+", default=[], help="只报地上已确认的令，如 牛金 张郃")
    parser.add_argument("--focus", choices=allies.GOALS, help="本轮降将用途，冲真吕布且缺分时默认刷分")
    parser.add_argument("--score", nargs="+", default=[], help="各席总分，如 1:21229900 2:14310900")
    parser.add_argument("--handoff", action="store_true", help="安全时比较主动转甲。要看到防具名才按 B+C")
    parser.add_argument("--against", choices=tuple(armor_plan.defense.FOES.values()), help="来袭者，如黄盖或木人")
    parser.add_argument("--threat", choices=tuple(armor_plan.THREATS), help="下一段实际威胁，如火、爆、木化")
    parser.add_argument("--hp", nargs="+", default=[], help="各席实血，如 1:42 2:85。不确定时全部省略")
    parser.add_argument("--ground", nargs="+", default=[], help="已出现的装备，每件报一次，含重名掉落")
    parser.add_argument("--need", nargs="+", default=[], help="按席指定用途，如 1:防火 2:子龙朱雀 3:兽咬 4:保留五招。可按面右方向指定 3:46B")
    parser.add_argument("--want", nargs="+", default=[], help="按优先级从高到低列出武器和支线目标")
    parser.add_argument("--lost", nargs="+", default=[], help="已无法补救的缺失条件")
    parser.add_argument("--xinye", choices=city.OPTIONS, default="auto",
                        help="按英雄、武器和补给选新野入口。armory 强制不点火，roof 强制放火")
    parser.add_argument("--white", choices=WHITE, help="已选白河分支")
    parser.add_argument("--fork", choices=FORK, help="已选长坂分支")
    parser.add_argument("--side", choices=("wei", "wu"), help="已选曹线或吴线")
    parser.add_argument("--fifth", choices=FIFTH, help="已选第五章分支")
    parser.add_argument("--end", choices=ENDING, help="锁定终战目标")
    parser.add_argument("--halberd-seat", type=int, help="指定哪位关、张或赵拿戟")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--list", action="store_true", help="列出所有可用名称")
    args = parser.parse_args()
    if args.list:
        for a, b in PAIRS:
            print(a + " / " + b + "　" + "、".join(GEAR[a]))
        print("关张赵共享　真方天画戟、方天画戟")
        print("额外目标　" + "、".join(SPECIAL))
        print("已失条件　" + "、".join(LOSSES))
        print("防具　" + "、".join(equipment.ARMOR))
        print("装备需求　" + "、".join(sorted(equipment.REQUESTS)))
        print("按席库存　" + "、".join(SUPPLY_ITEMS))
        return
    if not args.team:
        parser.error("请先用 --team 给出实际阵容")
    try:
        result = recommend([normalize(s) for s in args.team], [normalize(s) for s in args.want],
                           [normalize(s) for s in args.lost], args.white, args.fork, args.side,
                           args.fifth, args.end, args.halberd_seat, args.seats, args.stock,
                           args.fire_target, args.gear, args.need, args.ground, args.space, args.handoff,
                           seals=args.seal, seal_drops=args.seal_drop, scores=args.score, focus=args.focus,
                           gauges=args.gauge, water_given=args.water_given,
                           sixth=args.sixth, refill=args.refill, tablets=args.tablets,
                           against=args.against, threat=args.threat, hp=args.hp, xinye=args.xinye,
                           spare=args.spare)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else human(result))


if __name__ == "__main__":
    main()
