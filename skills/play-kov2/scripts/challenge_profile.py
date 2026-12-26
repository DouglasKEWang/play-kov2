"""离线查中国版 204 C 模式首领和可玩武将。只读随附资料，不能把样本记成本局收入。"""
import argparse
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "assets" / "challenge-bosses.json"


def catalog():
    bosses = json.loads(DATA.read_text(encoding="utf-8"))
    players = json.loads(DATA.with_name("challenge-players.json").read_text(encoding="utf-8"))
    return {**bosses, "heroes": players["heroes"], "hero_scope": players["scope"]}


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
    choice.add_argument("--all", action="store_true", help="列出 23 位首领与 18 名可玩武将")
    choice.add_argument("--hero", help="可玩武将全名，如 血赵云")
    choice.add_argument("--items", help="按可玩武将全名查四种投掷物弹道及自带物品实伤")
    choice.add_argument("--boss", help="首领全名，如 张郃")
    choice.add_argument("--role", type=int, help="敌方战斗槽的角色号")
    p.add_argument("--form", type=int, help="同时核对敌方战斗槽的形态")
    args = p.parse_args(argv)
    if (args.all or args.hero or args.items) and args.form is not None:
        p.error("核对形态时请指定单个首领")
    try:
        if args.all:
            result = catalog()
        elif args.hero:
            result = hero(args.hero)
        elif args.items:
            result = item_trials(args.items)
        else:
            result = find(name=args.boss, role=args.role, form=args.form)
    except ValueError as exc:
        p.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
