"""Synchronise the portable C roster with the packaged JSON files."""
import argparse
import json
import re
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / "skills" / "play-kov2"
BOOK = SKILL / "references" / "challenge.html"
BLOCK = '<script type="application/json" id="data">'


def roster(rows):
    return sorted((p["role"], p["name"]) for p in rows)


def has_text(row, keys):
    return isinstance(row, dict) and all(isinstance(row.get(k), str) and row[k].strip() for k in keys)


def validate_moves(row, field):
    required = ("name", "evidence") + (("tell", "counter") if field == "bosses" else ("input", "use"))
    moves = row.get("moves")
    if not isinstance(moves, list) or not moves or not all(has_text(m, required) for m in moves):
        raise ValueError(f"{row['name']} 的招式资料不完整，请核对 {field}")


def summons(data):
    """Join by the original enemy's battle role, never by the player's portrait."""
    bosses = {row["role"]: row for row in data["bosses"]}
    seals = {role: b["trial"]["seal_item"] for role, b in bosses.items() if b["trial"].get("seal_item")}
    found = {}
    for field in ("allies", "tokens"):
        file = SKILL / "assets" / f"challenge-{field}.json"
        src = json.loads(file.read_text("utf-8"))
        if (src.get("game") != data["game"] or not has_text(src, ("scope",))
                or not isinstance(src.get(field), list) or not src[field]):
            raise ValueError(f"核对 {file.name} 的版本、用途及名单")
        for row in src[field]:
            if (not has_text(row, ("name", "item", "summon", "cost", "notes"))
                    or "role" not in row or "code" not in row
                    or not isinstance(row.get("aliases", []), list)
                    or not all(isinstance(a, str) and a.strip() for a in row.get("aliases", []))
                    or not isinstance(row.get("source_roles", []), list)
                    or not all(type(r) is int and r in bosses for r in row.get("source_roles", []))):
                raise ValueError(f"{file.name} 的召唤说明、别名或来源不完整")
            validate_moves(row, field)
            role, name, code = row["role"], row["name"], row["code"]
            if code is not None and (not isinstance(code, str) or not re.fullmatch("0x[0-9A-Fa-f]{4}", code)):
                raise ValueError(f"{name} 的物品编号格式有误")
            # The wooden soldier is a summon, not a selectable C boss.
            if field == "tokens" and name == "令旗":
                if (role != 64 or code != "0x023B" or "战旗" not in row.get("aliases", [])
                        or row.get("source_roles") != [23]):
                    raise ValueError("核对木人形态、令旗编号、战旗别名与司马懿来源")
                continue
            if type(role) is not int or role not in seals or role in found or code != seals[role]:
                raise ValueError(f"{name} 的首领战斗号或令牌编号与实收记录不符")
            if field == "allies":
                if name != bosses[role]["name"].removeprefix("普通") or role == 42:
                    raise ValueError(f"{name} 的降将与首领姓名不符")
            elif name != "虎符" or role != 42:
                raise ValueError("虎符应对应骑象孟优")
            found[role] = code
        data[field] = src
    if found != seals or len(data["tokens"]["tokens"]) != 2:
        raise ValueError("降将或特殊令牌条目不齐")


def refresh(page):
    if page.count(BLOCK) != 1:
        raise ValueError("离线档案需要恰好一个资料区")
    before, after = page.split(BLOCK)
    old, rest = after.split("</script>", 1)
    data = json.loads(old)
    for field, file in (("bosses", "challenge-bosses"), ("heroes", "challenge-players")):
        src = json.loads((SKILL / "assets" / (file + ".json")).read_text("utf-8"))
        if (src["game"], src["mode"]) != (data["game"], data["mode"]):
            raise ValueError("请确认档案对应的游戏与模式")
        for row in src[field]:
            validate_moves(row, field)
        data[field] = src[field]
    summons(data)
    throws = json.loads((SKILL / "assets" / "item-throws.json").read_text("utf-8"))
    if (throws["version"], throws["mode"]) != (data["game"], data["mode"].split()[0]):
        raise ValueError("请确认投掷资料对应的游戏与模式")
    if roster(throws["profiles"]) != roster(data["heroes"]):
        raise ValueError("投掷记录与可玩武将名单不符")
    if any(set(p["items"]) != {"金珠", "火焰弹", "烟雾弹", "铁莲花"} for p in throws["profiles"]):
        raise ValueError("每名可玩武将都需要四种基础道具的记录")
    data["throws"] = throws
    # Trial scores are historical notes, separate from the opening HP readings.
    notes = (SKILL / "references" / "challenge-extra.md").read_text("utf-8")
    if any(t[2] not in notes for t in data["trials"]):
        raise ValueError("加赛分数未能在原始记录中确认")
    content = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return before + BLOCK + content + "</script>" + rest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--write", action="store_true", help="同步离线档案的资料区")
    action.add_argument("--check", action="store_true", help="只核对离线档案的资料区（默认）")
    args = parser.parse_args()
    page = BOOK.read_text("utf-8")
    updated = refresh(page)
    if page != updated:
        if not args.write:
            parser.error("离线档案和资料有差异，核对后加 --write 同步")
        with BOOK.open("w", encoding="utf-8", newline="\n") as out:
            out.write(updated)
    print("C 武将对战离线档案已与随附资料核对")


if __name__ == "__main__":
    main()
