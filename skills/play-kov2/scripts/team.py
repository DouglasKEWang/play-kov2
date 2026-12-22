"""按阵容比较《三国战纪2 群雄争霸》中国版 204 的 N 模式路线。离线只读。"""
import argparse
import itertools
import json
import unicodedata
from typing import NamedTuple


PAIRS = (("关羽", "逆关羽"), ("张飞", "莽张飞"), ("赵云", "血赵云"),
         ("马超", "锦马超"), ("黄忠", "猛黄忠"), ("孔明", "智孔明"),
         ("貂蝉", "伪貂蝉"), ("庞统", "隐庞统"), ("孙权", "霸孙权"))
BASE = {name: group[0] for group in PAIRS for name in group}
ALIASES = {"诸葛亮": "孔明", "智诸葛亮": "智孔明", "红张飞": "莽张飞", "血云": "血赵云",
           "赤锋剑": "赤峰剑", "赤锋": "赤峰剑", "赤峰": "赤峰剑", "真方天画戟": "真·方天画戟",
           "青钢剑": "青釭剑", "玄铁鸳鸯剑": "玄铁鸳鸯简", "盘龙三结棍": "盘龙三节棍",
           "火扇": "五火神焰扇", "冰扇": "天罡劈水扇",
           "吕布": "吕布令", "神农古水": "古水", "薤叶芸香": "芸香", "神龙古水": "古水"}
SHARED = ("关羽", "张飞", "赵云")
GEAR = {
    "关羽": ("青龙偃月刀", "凤翔烈阳刀"), "张飞": ("丈八蛇矛",),
    "赵云": ("红缨梨花枪",), "马超": ("青釭剑", "倚天剑", "玄铁鸳鸯简"),
    "黄忠": ("祝融神火弓", "猛虎劈山弓", "天火双煞弓", "毒龙铁胎弓"),
    "孔明": ("五火神焰扇", "赤峰剑", "巫羽", "天罡劈水扇"),
    "貂蝉": ("血匕首", "飞天虎爪"), "庞统": ("巫刀", "吴钩"), "孙权": ("盘龙三节棍",)
}
OWNER = {item: (who,) for who, items in GEAR.items() for item in items}
OWNER.update({"方天画戟": SHARED, "真·方天画戟": SHARED})
SPECIAL = ("曹仁", "虎符", "令旗", "张郃", "吕布令", "真吕布")
LOSSES = ("夏侯惇", "徐晃", "古水", "芸香", "燃烧弹", "选人密码")
WHITE = {"dam": "A 水淹白河", "forest": "B 白河上游"}
FORK = {"rescue": "A 救少主", "help": "B 江夏找援军"}
FIFTH = {"left": "曹线 · 北彝陵左室", "right": "曹线 · 北彝陵右室",
         "gourd": "曹线 · 葫芦口", "front": "吴线 · 南郡正门", "back": "吴线 · 城后下水道"}
ENDING = {"normal": "按通常终战推进", "cut": "古墓选斩吕布", "spare": "古墓留命收吕布",
          "true": "跳过古墓吕布，七千万分并捡再战金牌"}


class Path(NamedTuple):
    white: str
    fork: str
    fifth: str
    end: str

    @property
    def wei(self):
        return self.fifth in ("left", "right", "gourd")

    def route(self):
        return [WHITE[self.white], FORK[self.fork], "A 追击曹军" if self.wei else "B 迎击追兵 · 吴船左舱",
                FIFTH[self.fifth], ENDING[self.end]]


def normalize(value):
    key = unicodedata.normalize("NFKC", value).strip().replace("·", "")
    for prefix in ("普通", "正"):
        if key.startswith(prefix) and key[len(prefix):] in BASE:
            key = key[len(prefix):]
    return ALIASES.get(key, key)


def choices(p, bases, goals, lost):
    """Return opportunities, not promises. A cross-route alternative counts once."""
    offers = {}

    def add(chapter, item, action):
        if item in OWNER:
            if not set(OWNER[item]).intersection(bases):
                return
        elif item not in goals:
            return
        offers[item] = (chapter, action)

    add(1, "青龙偃月刀", "天亮前撞夏侯惇三次，其他人停火")
    add(2, "血匕首", "放火上屋顶，跳打从左边飞来的鹰")
    add(2, "巫刀", "屋顶破洞跳三次，出库马上破弩车")
    if p.white == "forest":
        add(2, "祝融神火弓", "上游瓦罐处向上，破右上铁箱")
    else:
        add(2, "曹仁", "曹仁登场后破闸，留技能完成最后一击")
    add(3, "红缨梨花枪", "护第二批老人，留兵进上方房，先救右下箱")
    add(3, "丈八蛇矛", "先领踏云天衣，能开井前栅栏就进屋三跳打包袱。桥上吓退会影响虎符")
    if p.fork == "rescue":
        add(3, "青釭剑", "破两批冲车，撞胖子阵的弓兵队长")
        add(3, "五火神焰扇", "留兵不拾阿斗，贴井向右五秒加跳。右左开水口，从左向右击漂来首箱")
        if "选人密码" not in lost:
            add(3, "虎符", "先在莽张飞头像开密码，打倒孟获，不要吓退")
    elif "选人密码" not in lost:
        add(3, "令旗", "先在普通庞统头像开密码，司马懿剩一条以内冲撞")
    if "古水" not in lost:
        if "选人密码" not in lost and "真·方天画戟" in goals:
            add(3, "真·方天画戟", "开局普通马超头像输入密码。限时击倒张郃，BC 丢水复活再撞三次")
        add(3, "张郃", "60 秒内打倒，用 BC 丢古水救起，最后再打倒")

    if p.wei:
        add(4, "吴钩", "牛金争取 30 秒内速杀")
        if p.fifth == "left":
            add(5, "凤翔烈阳刀", "速杀徐晃，进洞打许褚走左。五枚火弹丢栅旁，再投一枚引爆")
        if p.fifth == "right":
            add(5, "天火双煞弓", "速杀徐晃，进洞打许褚走右。点燃弩车，向右撞车开路")
        if p.fifth == "gourd":
            add(5, "盘龙三节棍", "不进许褚洞，葫芦口洞内清兵贴右蹲行，破铁箱")
            if "夏侯惇" not in lost:
                add(5, "飞天虎爪", "第一章先收夏侯惇。用他击倒夏侯渊，在倒地处按 AB")
        add(5, "巫羽", "个人四千五百万分，挡下曹操对程昱的攻击")
        add(5, "倚天剑", "曹操身上命中五次冲撞")
    else:
        add(4, "赤峰剑", "左舱打第 3、5 灯，清兵后第 6 灯两下，先开数量多的同类箱，再破落下铁箱")
        add(4, "盘龙三节棍", "左舱按大小顺序开箱，左上箱留给孙权")
        add(4, "猛虎劈山弓", "个人三千万分，争取由黄忠收尾甘宁")
        if p.fifth == "front":
            add(5, "玄铁鸳鸯简", "个人五千万分的玩家收尾周泰")
            add(5, "毒龙铁胎弓", "周泰后撞桥上跳跃的弓兵")
            if "芸香" not in lost:
                add(5, "天罡劈水扇", "正门上行，芸香喂龟，三轮只打铁箱")
                add(5, "吴钩", "正门上行，芸香喂龟，三轮只打木箱")
        else:
            add(5, "飞天虎爪", "背后跟睡兵换边蹲。入室踩板，先开四角再开中央第一箱")
            if "方天画戟" in goals:
                add(5, "方天画戟", "踩板，四角后开中央箱，躲滚石等第二箱")
    if p.end == "cut" and "方天画戟" not in offers:
        add(6, "方天画戟", "古墓跟真左慈，击败吕布后选斩")
    if p.end == "spare":
        add(6, "吕布令", "古墓跟真左慈，打倒吕布后选留命")
    if p.end == "true":
        add(6, "真吕布", "跳过古墓吕布，N 个人七千万分，末区取金牌")
    return offers

def recommend(team, goals=(), lost=(), white=None, fork=None, side=None, fifth=None,
              end=None, halberd_seat=None):
    if not (1 <= len(team) <= 4):
        raise ValueError("请按席位顺序输入一至四名武将")
    for name in team:
        if name not in BASE:
            raise ValueError("无法识别武将 " + name + "。用 --list 查看阵容")
    bases = [BASE[x] for x in team]
    if len(set(goals)) != len(goals):
        raise ValueError("目标重复，请只列一次")
    for goal in goals:
        if goal in OWNER:
            if not set(bases).intersection(OWNER[goal]):
                raise ValueError(goal + " 需要 " + " / ".join(OWNER[goal]) + " 在队")
        elif goal not in SPECIAL:
            raise ValueError("无法识别目标 " + goal + "。用 --list 查名称")
    for item in lost:
        if item not in LOSSES:
            raise ValueError("未知的已失去条件 " + item)
    if halberd_seat is not None and (not 1 <= halberd_seat <= len(team)
                                      or bases[halberd_seat - 1] not in SHARED):
        raise ValueError("用戟席位须对应在队的关羽、张飞或赵云一系")
    if not end:
        ends = ["normal"]
        for item, option in (("方天画戟", "cut"), ("吕布令", "spare"), ("真吕布", "true")):
            if item in goals:
                ends.append(option)
    else:
        ends = [end]
    options = {}
    for fields in itertools.product([white] if white else WHITE, [fork] if fork else FORK,
                                    [fifth] if fifth else FIFTH, ends):
        path = Path(*fields)
        if side and path.wei != (side == "wei"):
            continue
        if path.fifth in ("left", "right") and any(x in lost for x in ("徐晃", "燃烧弹")):
            continue
        options[path] = choices(path, bases, goals, lost)
    if not options:
        raise ValueError("已选阵营、第五章路线或已失条件冲突，请检查 --side、--fifth 和 --lost")

    def score(path):
        offers = options[path]
        personal = [item for item in offers if item in OWNER and OWNER[item] != SHARED]
        # Earlier requests always win. Count each family once before counting extra weapons.
        covered = {OWNER[item][0] for item in personal}
        available = tuple(item in offers for item in goals)
        return (available, len(covered), len(personal), path.end == "normal",
                path.fifth == "gourd", path.fifth == "front")

    best = max(options, key=score)
    offers = options[best]
    notes = []
    if len(team) != len(set(bases)):
        notes.append("同系武将共用掉落。先确认本局可同选，每份装备只记一位物主。")
    if best.fork == "rescue" and "张飞" in bases:
        notes.append("井口和栅栏对留兵的要求不同。要火扇就先保井，再看栅栏或桥头机会。")
    if not best.wei and best.fifth == "front" and {"天罡劈水扇", "吴钩"}.intersection(offers):
        notes.append("第二章上屋顶取芸香，若走江夏也可补。别提前消耗。")
        if {"天罡劈水扇", "吴钩"}.issubset(offers):
            first = next((x for x in goals if x in ("吴钩", "天罡劈水扇")), "天罡劈水扇")
            second = "吴钩" if first == "天罡劈水扇" else "天罡劈水扇"
            offers[second] = (5, "如已取" + first + "，全员蹲中央石板至房内计时归零，争取追加箱")
            # Present the optional second box after the normal one.
            offers[second] = offers.pop(second)
            notes.append("龟房先取" + first + "。第二把看追加箱，不能把铁木两类混打。")
    if {"方天画戟", "真·方天画戟"}.intersection(offers):
        notes.append("戟可能封招。血赵云练飞天或猛龙时保留枪，换戟前先复核分工。")
    if {"真·方天画戟", "虎符", "令旗"}.intersection(offers):
        notes.append("先查 hidden.md，在 1P 蓝色选人页按目标头像逐项输入大陆版密码。")
    if {"真·方天画戟", "张郃"}.intersection(offers):
        notes.append("第一章天亮前撞夏侯惇一次留古水，第三章别按 D 喝掉。")
    if best.fifth in ("left", "right"):
        notes.append("第五章徐晃首战须在逃走前速杀。没开石改用 --side wei --lost 徐晃 重新评估。")
    if best.end == "true":
        notes.append("进古墓打过普通吕布就不能再沿这条线挑战真吕布。")
    if "血赵云" in team:
        notes.append("绿色 SELECT MODE 阶段先调出十八将，选择 N，接力时点亮多人连段。")

    jobs = []
    for item, (chapter, method) in sorted(offers.items(), key=lambda pair: pair[1][0]):
        possible = [i for i, who in enumerate(bases) if who in OWNER.get(item, ())]
        if not possible:
            seat = None
        elif OWNER[item] == SHARED and halberd_seat is not None:
            seat = halberd_seat
        else:
            seat = 1 + min(possible, key=lambda i: (team[i] == "血赵云", bases[i] == "赵云", i))
        jobs.append(dict(chapter=chapter, seat=seat, item=item, action=method))
    missed = []
    for goal in goals:
        if goal in offers:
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
    return dict(mode="群雄争霸 204 N", team=list(team), want=list(goals), lost=list(lost),
                route=best.route(), selections=best._asdict(), jobs=jobs, missed=missed,
                tradeoffs=tradeoffs, notes=notes, sends_input=False)


def human(result):
    lines = [result["mode"] + "　候选路线，掉落看本局结果",
             "　".join(f"{i}P {who}" for i, who in enumerate(result["team"], 1)),
             " → ".join(result["route"])]
    for entry in result["missed"]:
        lines.append("未满足　" + entry["goal"] + "　" + entry["reason"])
        if entry["change"]:
            lines.append("　改走 " + " → ".join(entry["change"]) + "，会放弃 " + "、".join(entry["give_up"]))
    for message in result["notes"]:
        lines.append("提醒　" + message)
    for j in result["jobs"]:
        who = str(j["seat"]) + "P" if j["seat"] else "队伍"
        lines.append(f'第{j["chapter"]}章　{who}　{j["item"]}　{j["action"]}')
    for choice in result["tradeoffs"]:
        lines.append("改走 " + " → ".join(choice["change"]) + " 可争取 " + "、".join(choice["gain"])
                     + ("，会失去 " + "、".join(choice["give_up"]) if choice["give_up"] else ""))
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--team", nargs="+", help="按 1P 到 4P 的顺序输入武将名")
    parser.add_argument("--want", nargs="+", default=[], help="按优先级从高到低列出武器和支线目标")
    parser.add_argument("--lost", nargs="+", default=[], help="已无法补救的缺失条件")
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
        print("关张赵共享　真·方天画戟、方天画戟")
        print("额外目标　" + "、".join(SPECIAL))
        print("已失条件　" + "、".join(LOSSES))
        return
    if not args.team:
        parser.error("请先用 --team 给出实际阵容")
    try:
        result = recommend([normalize(s) for s in args.team], [normalize(s) for s in args.want],
                           [normalize(s) for s in args.lost], args.white, args.fork, args.side,
                           args.fifth, args.end, args.halberd_seat)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else human(result))


if __name__ == "__main__":
    main()
