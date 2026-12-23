"""按 M204 已核对的来袭系数分甲。只比较玩家已报告的实物。"""
from fractions import Fraction
from fbarr import defense

THREATS = {"普通": None, "冰": "防冰", "火": "防火", "雷": "防雷", "爆": "防爆",
           "毒": "防毒", "木化": "防木化", "混乱": "防混乱", "晕": "防晕", "偷": "防偷"}
ELEMENT = {"冰": 0, "火": 1, "雷": 2, "爆": 3}
HEROES = {v: k for k, v in defense.ROLES.items()}
ROWS = defense.reference()["armor"]
FACTORS = {"无甲": 64, **{row["name"]: row["factor64"] for row in ROWS}}
TAGS = {"无甲": frozenset(), **{r["name"]: frozenset(r["protections"] + r["utility"]) for r in ROWS}}
ALL = frozenset.union(*TAGS.values())
PROTECTIONS = {k: sum(t.startswith("防") for t in tags) for k, tags in TAGS.items()}
PREVENT = {"控血", "收将", "刷分"}


class Profile:
    """Tie-breaks between attainable outfits, without assuming a fixed enemy attack."""

    def __init__(self, seats, names, requests, against, threat, life):
        if against and against not in defense.FOES.values():
            raise ValueError("对手请用已核对的全名，孟优要区分骑象或下象")
        if threat not in THREATS:
            raise ValueError("请指定一种即将面对的威胁")
        if life and set(seats) != set(life):
            raise ValueError("使用 --hp 时请报齐全部在场角色的实血，或全部省略")
        self.against, self.threat, self.tag = against, threat, THREATS[threat]
        self.seats = tuple(seats)
        self.needs = requests
        self.avoid = {s for s in seats if requests[s] & PREVENT}
        self.data = {}
        self.tie = {}
        for s, hero in names.items():
            if s in self.avoid and "反伤" in requests[s]:
                raise ValueError(f"{s}P 控血、收将或刷分时不能同时要求反伤")
            factor = defense.EXCEPTIONS.get(against, {}).get(hero, defense.BASE[hero])
            channel = defense.CHANNELS[HEROES[hero]][ELEMENT[threat]] if threat in ELEMENT else None
            # Compare exact fractions. Missing HP never becomes a pretend in-game value.
            self.tie[s] = ("前排" in requests[s], Fraction(factor * (channel or 64), life.get(s, 1)))
            self.data[s] = dict(incoming64=factor, element64=channel, hp=life.get(s),
                                front="前排" in requests[s], avoid_counter=s in self.avoid)
        self.groups = tuple(tuple(i for i, s in enumerate(seats) if self.tie[s] == key)
                            for key in sorted(set(self.tie.values()), reverse=True))
        self.prefs = [requests[s] & ALL for s in seats]

    def coverage(self, item):
        return self.tag in TAGS[item]

    def useful_change(self, seat, old, item):
        return ((self.coverage(item) and not self.coverage(old))
                or (seat in self.avoid and old == "反刃甲" and item != old))

    def rank(self, worn, original):
        wins = [want & TAGS[item] for want, item in zip(self.prefs, worn)]
        resist = [self.coverage(x) for x in worn]
        defense_gain = [64 - FACTORS[x] for x in worn]
        conflicts = sum(s in self.avoid and item == "反刃甲" for s, item in zip(self.seats, worn))
        return (sum("跳跃" in w for w in wins), -conflicts, sum(map(len, wins)), sum(map(bool, wins)),
                sum(item != "无甲" for item in worn), sum(resist),
                tuple(sum(resist[i] for i in group) for group in self.groups),
                sum(defense_gain),
                tuple(sum(defense_gain[i] for i in group) for group in self.groups),
                min(defense_gain), -sum(a != b for a, b in zip(worn, original)),
                sum(PROTECTIONS[x] for x in worn),
                tuple(sum(PROTECTIONS[worn[i]] for i in group) for group in self.groups))

    def explain(self, final):
        flags = []
        for s, item in final.items():
            if item == "未知":
                continue
            if item == "反刃甲" and s in self.avoid:
                flags.append(f"{s}P 反刃甲可能抢尾刀，安全换下前别去挡刀")
            if self.tag and not self.coverage(item):
                flags.append(f"{s}P {item} 没有{self.tag}，先躲开，不要硬接")
        return dict(against=self.against or "常见对手", threat=self.threat,
                    coverage=self.tag, priority=[[self.seats[i] for i in group] for group in self.groups],
                    flags=flags)


def report(info):
    priority = " → ".join(" / ".join(f"{s}P" for s in group) for group in info["priority"])
    return [f'来袭方 {info["against"]}，当前威胁 {info["threat"]}。同等任务下优先保护 {priority}',
            "先保取物和指定用途，再补空甲和抗性。前排优先，同排按来袭系数和已报实血比较。"]
