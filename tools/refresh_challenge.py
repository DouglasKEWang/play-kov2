"""Synchronise the portable C roster with the packaged JSON files."""
import argparse
import json
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / "skills" / "play-kov2"
BOOK = SKILL / "references" / "challenge.html"
BLOCK = '<script type="application/json" id="data">'


def roster(rows):
    return sorted((p["role"], p["name"]) for p in rows)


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
        data[field] = src[field]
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
