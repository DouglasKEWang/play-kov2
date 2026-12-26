"""离线查中国版 204 首领、玩家武将、可招降武将与特殊令牌。样本收入须与本局区分。"""
import argparse
import json
import re
import unicodedata
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "assets" / "challenge-bosses.json"


def catalog():
    bosses = json.loads(DATA.read_text(encoding="utf-8"))
    players = json.loads(DATA.with_name("challenge-players.json").read_text(encoding="utf-8"))
    extras = {k: json.loads(DATA.with_name(f"challenge-{k}.json").read_text(encoding="utf-8"))
              for k in ("allies", "tokens")}
    return {**bosses, "heroes": players["heroes"], "hero_scope": players["scope"], **extras}


def hero(name):
    for player in catalog()["heroes"]:
        if player["name"] == name:
            return player
    raise ValueError("请指定完整武将名，区分普通武将、反将和敌方首领")


def find(*, name=None, role=None, form=None):
    """An enemy role alone is not proof of its current form or side."""
    if (name is None) == (role is None):
        raise ValueError("按首领名或按战斗角色号查询，二选一")
    if name == "吕布":
        name = "普通吕布"
    for item in catalog()["bosses"]:
        if (name == item["name"] or role == item["role"]) and (form is None or item["form"] == form):
            return item
    raise ValueError("没有匹配的首领或形态。孟优请区分步战孟优与骑象孟优")


def _canonical(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    text = re.sub(r"\s|[\ufe0e\ufe0f]", "", text).translate(str.maketrans("↙↓↘←→↖↑↗", "12346789"))
    # Ignore a final direction/button join, but keep A+B distinct from AB.
    return re.sub(r"(?<=[1-9])\+(?=[1-9abcd])", "", text)


def _summons(data):
    for field, kind in (("allies", "降将"), ("tokens", "特殊令牌")):
        for record in data[field][field]:
            yield kind, record


def ally(name):
    """Do not infer that an enemy form is summonable from the boss roster."""
    q = _canonical(name)
    for kind, owner in _summons(catalog()):
        names = (owner["name"], owner["item"], owner["code"], *owner.get("aliases", ()))
        if q and any(_canonical(label) == q for label in names if label):
            return dict(kind=kind, **owner)
    raise ValueError("请给出降将、令牌或已核对的道具编号，如 许褚、虎符、战旗、0x023A")


def moves(query):
    """Return only matched moves, with the owner's full name and evidence."""
    q = _canonical(query)
    if not q:
        raise ValueError("请给出招式名或出招按键")
    # A short motion such as 236B must not match the end of 41236B.
    key = (re.compile(r"(?<![1-9])" + re.escape(q)) if re.fullmatch(r"[1-9]+[abcd]+", q)
           else re.compile(re.escape(q)))
    data = catalog()
    result = []
    roster = [(kind, owner) for group, kind in (("heroes", "武将"), ("bosses", "首领"))
              for owner in data[group]]
    for kind, owner in (*roster, *_summons(data)):
        hits = [m for m in owner["moves"] if q in _canonical(m["name"])
                or key.search(_canonical(m.get("input", "")))]
        detail = {}
        if "summon" in owner:
            detail = {k: owner[k] for k in ("item", "summon", "cost")}
        if hits or (q in ("a+b", "d") and any(q in _canonical(v) for v in detail.values())):
            result.append(dict(kind=kind, name=owner["name"], moves=hits, **detail))
    if not result:
        raise ValueError("没有匹配的动作。试试 子龙朱雀、28B 或 红圈落枪")
    return result


def item_trials(name):
    """Keep single-player damage separate from 2P projectile observations."""
    def lookup(asset):
        data = json.loads(DATA.with_name(asset).read_text(encoding="utf-8"))
        entries = data.pop("profiles")
        for row in entries:
            if name == row["name"]:
                return {**data, "profile": row}
        raise ValueError("请指定可玩武将全名，例如 普通孔明 或 血赵云")

    return {"throws": lookup("item-throws.json"), "damage": lookup("item-trials.json")}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    choice = p.add_mutually_exclusive_group(required=True)
    choice.add_argument("--all", action="store_true", help="列出 23 位首领、18 名可玩武将、12 名降将与两枚特殊令牌")
    choice.add_argument("--ally", help="降将名、令牌或道具编号，如 曹仁、虎符、战旗、0x0239")
    choice.add_argument("--hero", help="可玩武将全名，如 血赵云")
    choice.add_argument("--move", help="按招名或按键查动作，例 子龙朱雀、28B、红圈落枪")
    choice.add_argument("--items", help="按可玩武将全名查四种投掷物弹道及自带物品实伤")
    choice.add_argument("--boss", help="首领全名，如 张郃")
    choice.add_argument("--role", type=int, help="敌方战斗槽的角色号")
    p.add_argument("--form", type=int, help="同时核对敌方战斗槽的形态")
    args = p.parse_args(argv)
    if args.form is not None and args.boss is None and args.role is None:
        p.error("核对形态时请指定单个首领")
    try:
        if args.all:
            result = catalog()
        elif args.ally is not None:
            result = ally(args.ally)
        elif args.hero:
            result = hero(args.hero)
        elif args.items:
            result = item_trials(args.items)
        elif args.move is not None:
            result = moves(args.move)
        else:
            result = find(name=args.boss, role=args.role, form=args.form)
    except ValueError as exc:
        p.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
