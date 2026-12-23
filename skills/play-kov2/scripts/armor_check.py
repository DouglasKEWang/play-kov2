"""读取中国版 204 护甲和受击系数，或开独立实例按键重放。"""
import argparse
import json
from pathlib import Path

import play
from fbarr import armor_lab, defense, fire_lab, gear_archive, pgm


def observe(g):
    """Keep the instance untouched, also across a native snapshot/restore."""
    before = g.frame, g.ram(), g.screen()
    data = g.defense()
    if before != (g.frame, g.ram(), g.screen()):
        raise RuntimeError("读取前后的帧、画面或工作 RAM 不一致")
    if data != defense.reference():
        raise RuntimeError("本机表与验证过的中国版 204 不同，停止套用参考数据")
    return data


def present(data, boss):
    print(data["source"])
    print("护甲数", len(data["armor"]), "  普通受击因子越小越好，无甲按 64 比较")
    for a in sorted(data["armor"], key=lambda it: it["factor64"]):
        print(a["id"], a["name"], f'DEFENSE +{a["defense_percent"]}%',
              str(a["factor64"]) + "/64", "、".join(a["protections"] + a["utility"]))
    print("来自", boss, "的普通受击因子")
    print("  ".join(f"{hero} {value}" for hero, value in data["incoming"][boss].items()))
    if "foe_elements" in data:
        values = data["foe_elements"][boss]
        print(boss, "承受冰、火、雷、爆的因子，基准为 64", *values.values())
    if "roles" in data:
        print("已从 N 模式选人核对", len(data["roles"]), "名角色的战斗编号")
    if "fire" in data:
        print("火攻和爆炸的各次实际扣血")
        for row in data["fire"]:
            print(f'F{row["frame"]}', row["foe"], row["attack"], row["hero"], row["armor"],
                  row["before"], "→", row["after"], "扣", row["loss"])
    if "challenge" in data:
        lab = data["challenge"]
        print("C 模式 F4297", len(lab["armor"]), "件地面甲及", "、".join(lab["weapons"]))
        print("单席试穿，含无甲对照。每行是 F4834 至 F5202 的两人实血变化")
        for row in lab["single"]:
            loss = row["loss_per_hit"]
            print(f'{row["seat"]}P', row["armor"], row["hp"][4834], "→", row["hp"][5202],
                  "受击顺序不同" if loss is None else f"试穿者两次各扣 {loss}")
        print("双人同时穿甲。依次为 F5202、F5400 两人实血")
        for row in lab["pairs"]:
            print(row["first"], row["second"], row["hp"][5202], row["hp"][5400])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--archive", action="store_true", help="直接读本地包的防具、普通受击与属性表")
    source.add_argument("--read", action="store_true", help="本地核心直接读表，不推进游戏")
    source.add_argument("--compare", action="store_true", help="C 模式开机，拾取、查防具盘并比较两人实血")
    source.add_argument("--fire", action="store_true", help="手选黄盖、沙摩柯，比较火攻与爆炸")
    source.add_argument("--roles", action="store_true", help="N 模式实际选出十八人，核对战斗编号")
    parser.add_argument("--boss", default="真吕布", choices=tuple(defense.FOES.values()))
    parser.add_argument("--roms", type=Path)
    parser.add_argument("--exe", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.archive:
        if args.exe:
            parser.error("--archive 不使用 --exe")
        try:
            table = gear_archive.read(play.game_archive(args.roms))
            data = dict(source="中国版 204 本机游戏包，未启动游戏",
                        **{k: v for k, v in table.items() if k != "weapons"})
        except play.ERRORS as exc:
            parser.error(str(exc))
    elif args.read or args.compare or args.roles or args.fire:
        try:
            folder, binary = play.paths(args.roms, args.exe)
            with pgm.PGM(folder, exe=binary, region=0) as g:
                data = dict(source="中国版 204 本机实时读取", **observe(g))
                if args.compare:
                    data["challenge"] = armor_lab.run(g)
                elif args.fire:
                    data["fire"] = fire_lab.run(g)
                elif args.roles:
                    data["roles"] = armor_lab.roles(g)
        except play.ERRORS as exc:
            parser.error(str(exc))
    else:
        if args.roms or args.exe:
            parser.error("本机请指定 --archive、--read、--compare、--fire 或 --roles")
        data = dict(source="204 离线参考表，未启动游戏", **defense.reference())
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        present(data, args.boss)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
