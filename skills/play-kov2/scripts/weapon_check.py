"""中国版 204 武器攻击因子。实际招式限制见 references/weapons.md。"""
import argparse
import json
from pathlib import Path

import play
from fbarr import pgm, weapon_data


def observe(g):
    before = g.frame, g.ram(), g.screen()
    result = g.weapon_factors()
    if before != (g.frame, g.ram(), g.screen()):
        raise RuntimeError("武器表读取前后帧号、工作 RAM 或画面不一致")
    return result


def rows(factors):
    return [dict(id=code, name=name, factor64=factors[code], effect=effect)
            for name, _, effect in weapon_data.CATALOG.values()
            for code in (weapon_data.IDS[name],)]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--read", action="store_true", help="从独立实例读表，核对帧号、画面和工作 RAM")
    parser.add_argument("--roms", type=Path)
    parser.add_argument("--exe", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.read:
        try:
            folder, binary = play.paths(args.roms, args.exe)
            with pgm.PGM(folder, exe=binary, region=0) as g:
                data = dict(source="中国版 204 本机攻击因子", weapons=rows(observe(g)))
        except play.ERRORS as exc:
            parser.error(str(exc))
    else:
        if args.roms or args.exe:
            parser.error("本机核对请加 --read")
        data = dict(source="中国版 204 离线参考，未启动游戏", weapons=rows(weapon_data.reference()))
    data["note"] = "名称和属性是注释。64 为基准。不要把系数直接乘到所有招式或一套连击上。"
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(data["source"], data["note"])
        for item in data["weapons"]:
            print(item["id"], item["name"], str(item["factor64"]) + "/64", item["effect"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
