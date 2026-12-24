"""Build an offline, searchable practice index from local snapshot folders."""
import argparse
import json
import os
from pathlib import Path
import sys
from urllib.parse import quote

if __package__:
    from . import checkpoints
    from .fbarr import kov2_state, live_pack
else:
    import checkpoints
    from fbarr import kov2_state, live_pack


def ps(value):
    """Quote a literal path for a PowerShell command copied locally by the reader."""
    value = str(value)
    if any(c in value for c in "\r\n\0‘’‚‛"):
        raise ValueError("目录含不支持的引号或换行")
    return "'" + value.replace("'", "''") + "'"


def inventory(p):
    slots = p.get("item_candidates") or []
    slots = slots + (p.get("spent_seals") or [])
    return [f"{live_pack.NAMES.get(v['id'], v['id'])} ×{v['count']}" for v in slots]


def player(i, p, battle):
    hero = p.get("character_id")
    if type(hero) is not int or not 0 <= hero < len(kov2_state.CHARACTERS):
        return None
    name = kov2_state.CHARACTERS[hero]
    return dict(seat=i, hero=("普通" if hero < 9 else "") + name,
                hp=battle.get(i), gauge=p.get("gauge_full"), score=p.get("score"),
                lives=p.get("lives_with_current"),
                held=live_pack.NAMES.get(p.get("weapon_id_hint")), bag=inventory(p))


def group(label, folder, output, exe=None, roms=None):
    folder = folder.resolve()
    scenes, pads = checkpoints.open_set(folder)
    try:
        prefix = quote(Path(os.path.relpath(folder, output.parent)).as_posix(), safe="/")
    except ValueError:  # e.g. multiple local drive letters
        prefix = folder.as_uri()
    command = f"& {ps(sys.executable)} -B {ps(Path(checkpoints.__file__).resolve())} {ps(folder)}"
    for key, arg in (("--exe", exe), ("--roms", roms)):
        if arg:
            command += f" {key} {ps(arg.resolve())}"
    entries = []
    for frame in sorted(map(int, scenes)):
        row = scenes[str(frame)]
        at = row["at"]
        if not all((folder / f"{frame}.{ext}").is_file() for ext in ("png", "kovsave")):
            raise ValueError(f"{label} F{frame} 缺少快照或图片")
        team = [player(i, p, at.get("battle_hp", {})) for i, p in at["players"].items()]
        entries.append(dict(f=frame, title=row["name"], chapter=at["chapter"] or 0,
                            team=[p for p in team if p]))
    return dict(name=label, prefix=prefix, command=command, end=len(pads), entries=entries)


def render(groups):
    template = Path(__file__).with_name("scene_index.html").read_text("utf-8")
    data = json.dumps(groups, ensure_ascii=False, separators=(",", ":"))
    return template.replace("/*LOCAL_SCENES*/[]", data.replace("<", "\\u003c"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="技能目录以外的新 HTML 文件")
    parser.add_argument("--set", action="append", required=True, help="路线名称=快照目录，可重复")
    parser.add_argument("--exe", type=Path)
    parser.add_argument("--roms", type=Path)
    args = parser.parse_args()
    out = args.output.resolve()
    if out.suffix.lower() != ".html" or out.is_relative_to(Path(__file__).resolve().parents[1]):
        parser.error("请将本地页面保存在技能目录之外的 .html 文件中")
    if out.exists():
        parser.error("已有同名文件，请使用新文件名")
    groups = []
    for arg in args.set:
        label, sep, path = arg.partition("=")
        if not sep or not label.strip() or not path.strip():
            parser.error("请用 --set '路线名称=快照目录'")
        groups.append(group(label.strip(), Path(path), out, args.exe, args.roms))
    doc = render(groups)
    with out.open("x", encoding="utf-8") as stream:
        stream.write(doc)
    print(f"{out.name}，{len(groups)} 条路线，{sum(len(g['entries']) for g in groups)} 个场景")


if __name__ == "__main__":
    main()
