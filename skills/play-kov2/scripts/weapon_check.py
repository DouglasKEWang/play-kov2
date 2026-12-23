"""中国版 204 武器攻击因子、C 模式换装和 N 模式武器分支复演。"""
import argparse
import json
from pathlib import Path

import play
from fbarr import gear_archive, pgm, weapon_data, weapon_lab


def observe(g):
    before = g.frame, g.ram(), g.screen()
    result = g.weapon_factors()
    if before != (g.frame, g.ram(), g.screen()):
        raise RuntimeError("武器表读取前后帧号、工作 RAM 或画面不一致")
    return result


def rows(factors):
    return [dict(id=code, name=name, factor64=factors[code], effect=effect,
                 power_percent=weapon_data.power_percent(factors[code]))
            for name, _, effect in weapon_data.CATALOG.values()
            for code in (weapon_data.IDS[name],)]


def print_case(row):
    info = row["b"]
    same = [m + "B" for m, points in info["after"].items() if points == info["before"]]
    print(row["where"], row["hero"], row["weapon"], f'F{info["frame"]} 未扣气', "、".join(same) or "无")
    if "a" in row:
        a = row["a"]
        series = "、".join(f'{v["taps"]} 次余 {v["remaining"]}' for v in a["samples"])
        print(f'  F{a["frame"]} 目标初始 {a["hp"]} 血，站 A {series}')


def present(data):
    print(data["source"], data["note"])
    for item in data["weapons"]:
        print(item["id"], item["name"], weapon_data.power_text(item["factor64"]),
              str(item["factor64"]) + "/64", item["effect"])
    if "challenge" in data:
        print("C 模式，五组方向 B 在五格气下分别出招。只列未扣气的输入。")
        for r in data["challenge"]:
            moves = [("空中 " if r["hero"] in ("马超", "锦马超") and m == "236" else "") + m + "B"
                     for m, bars in r["b_after"].items() if bars == 5]
            print(r["hero"], r["weapon"], "未扣气", "、".join(moves) or "无")
            if "pickup" in r:
                item = r["pickup"]
                print(f'  F{item["frame"]} 拾取 POWER {item["power_percent"]:+d}%')
            for field, label in (("a", "站 A"), ("forward_a", "向前 A"), ("late_a", "稍后站 A")):
                if field in r:
                    hit = r[field]
                    print(f'  {label} {hit["taps"]} 次输入，程昱掉血 {len(hit["events"])} 次，合计 {hit["damage"]}')
    if "pairs" in data:
        print("C 模式同系双打，两席依次拾取并确认各自入袋")
        for group in data["pairs"]:
            print("、".join(group["players"]), "逐件复测", "、".join(r["name"] for r in group["weapons"]))
    if "twins" in data:
        report = data["twins"]
        print("周泰战，F98222 血赵云得分和周泰余血。续关换人只用于对照。")
        for name, title in (("no_xuan", "未开玄武神器"), ("no_assist", "未接右+A"), ("both", "两者配合")):
            case = report["score"][name]
            print(title, "个人", case["points"], "本段增加", case["gain"], "周泰余血", case["hp"])
        for frame in ("98169", "98170"):
            case = report["score"][frame]
            print("F" + frame, case["hits"], "HIT，个人", case["points"])
        for row in report["partner"]:
            print("、".join(row["team"]), row["score"],
                  "有玄铁鸳鸯简" if "0x024B" in row["drops"] else "没有玄铁鸳鸯简")
        print("普通马超持长剑时，零输入对照后段也掉了 8 血。看实际命中帧，勿把所有掉血算给玩家。")
        for row in report["cases"]:
            print_case(row)
    if "field" in data:
        print("N 模式，吴线和魏线。正门用续关测试两位黄忠。")
        for item in data["field"]["pickups"]:
            print(f'  F{item["frame"]} {item["seat"]}P {item["id"]} 入袋，POWER {item["power_percent"]:+d}%')
        for row in data["field"]["cases"]:
            print_case(row)
    if "bear" in data:
        print("N 模式，站 A 四次后第一只熊的实血变化。另从一格又 2 点气起测试方向 B，扣 64 点代表起手。")
        for r in data["bear"]:
            print(r["weapon"], [hp for _, hp in r["a_remaining"]], "近身前 A 实扣", r["forward_loss"],
                  "五招剩气", r["b_after"])
            if "return_b" in r:
                print("  换回红缨梨花枪，前 A 实扣", r["return_loss"], "三招剩气", r["return_b"])
        print(data["bear_note"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--archive", action="store_true", help="只读本地游戏包的武器表，不用模拟器或 BIOS")
    source.add_argument("--compare", action="store_true", help="独立开机，从 C 模式拾取开始测方向 B 和 A")
    source.add_argument("--pairs", action="store_true", help="C 模式九对同系队友，依次拾取重叠的武器")
    source.add_argument("--twins", action="store_true", help="N 长回放。周泰战 126 连、招降和两位马超的玄铁鸳鸯简")
    source.add_argument("--field", action="store_true", help="N 长回放。赤峰剑、巫羽和两位黄忠的毒龙铁胎弓")
    source.add_argument("--bear", action="store_true", help="长回放。N 模式从开机至古墓，再测三件武器")
    parser.add_argument("--hero", choices=weapon_lab.CHARACTERS, help="只复演指定武将的 C 模式对照")
    source.add_argument("--read", action="store_true", help="从独立实例读表，核对帧号、画面和工作 RAM")
    parser.add_argument("--roms", type=Path)
    parser.add_argument("--exe", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.hero and not args.compare:
        parser.error("--hero 只配合 --compare 使用")
    if args.archive:
        if args.exe:
            parser.error("--archive 不使用 --exe")
        try:
            table = gear_archive.read(play.game_archive(args.roms))
            data = dict(source="中国版 204 本机游戏包，未启动游戏", weapons=rows(table["weapons"]))
        except play.ERRORS as exc:
            parser.error(str(exc))
    elif args.read or args.compare or args.pairs or args.bear or args.field or args.twins:
        try:
            folder, binary = play.paths(args.roms, args.exe)
            with pgm.PGM(folder, exe=binary, region=0) as g:
                data = dict(source="中国版 204 本机攻击因子", weapons=rows(observe(g)))
                if args.compare:
                    hero = weapon_lab.CHARACTERS.index(args.hero) if args.hero else None
                    data["challenge"] = weapon_lab.compare(g, hero)
                if args.pairs:
                    data["pairs"] = weapon_lab.pairs(g)
                if args.twins:
                    from fbarr import zhou_lab
                    data["twins"] = zhou_lab.compare(g)
                if args.field:
                    from fbarr import field_lab
                    data["field"] = field_lab.compare(g)
                if args.bear:
                    from fbarr import halberd_lab
                    data["bear"] = halberd_lab.compare(g)
                    data["bear_note"] = "攒气分支中血赵云损失一命。仅用于测试，实战应提前留气。"
        except play.ERRORS as exc:
            parser.error(str(exc))
    else:
        if args.roms or args.exe:
            parser.error("本机核对请加 --archive、--read、--compare、--pairs、--field、--twins 或 --bear")
        data = dict(source="中国版 204 离线参考，未启动游戏", weapons=rows(weapon_data.reference()))
    data["note"] = "名称和属性是注释。POWER 是相对 64 的面板值，向零取整。不要把系数直接乘到所有招式或一套连击上。"
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        present(data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
