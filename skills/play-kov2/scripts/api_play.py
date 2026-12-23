"""Bounded API play on the opening screen of an existing private practice session."""
import argparse
import json
import sys

if __package__:
    from . import api_test, model_api as api, play
    from .fbarr import agent_game as game
else:
    import api_test
    import model_api as api
    import play
    from fbarr import agent_game as game


def prompt(sample):
    # Never concatenate an arbitrary CLI reply, file, path or session identifier.
    state = json.dumps(sample, ensure_ascii=False, separators=(",", ":"))
    example = {seat: "5:4" for seat in sample["pads"]}
    shape = json.dumps({"at": sample["frame"], "moves": example}, separators=(",", ":"))
    return ("《三国战纪2 群雄争霸》中国版 204 N。第一屏只打杂兵，你控制全部机位。"
            "只读状态，只发街机按键。禁止写游戏内存、改存档或使用作弊工具。"
            "优先无伤、再得分。看每人脚下坐标和朝向，先对线，避免大家挤在一处。"
            "画面 448×224，x 向右，y 向下。foes 每项是敌人 [x,y]。朝向只作提示。\n"
            + api_test.material(["party", "field"], "compact")
            + "本轮只输出一个 JSON 对象。不要解释、不要调用工具。填本帧整数 at，每席都必须有动作。"
            "格式示例（等待只是占位）" + shape + "\n"
            "每席最多 24 帧。同帧开始，短的补松手，末尾再统一松手 1 帧。"
            "数字键盘方向 6 右 4 左 8 上 2 下 9 右上 3 右下 5 松手。"
            "每个动作默认 4 帧，空格分开，如 6:8 6A 5:4 A。只许方向、A 攻击、B 跳跃、"
            "方向加 A 或 B、4C 或 6C 格挡。禁止 D、单独 C 和多按钮。"
            "看不清就短等 5:4。\n当前局面\n" + state)


def validate(obj, sample):
    if (type(obj) is not dict or set(obj) != {"at", "moves"} or
            type(obj["at"]) is not int or obj["at"] != sample["frame"]):
        raise api.ModelError("动作缺失、帧不符或多余字段，未执行这一段")
    game.timeline(obj["moves"], len(sample["pads"]), remote=True)
    return obj["moves"]


def parser():
    p = argparse.ArgumentParser(description="仅用于本机第一屏。默认预览，不联网、不推进。",
                                allow_abbrev=False)
    p.add_argument("session", help="由本机 play.py open 启动的练习号")
    p.add_argument("--at", type=int, help="发送前核对第一帧，之后每段重新观察")
    p.add_argument("--rounds", type=int, default=1, choices=range(1, 11), help="本次最多请求数，默认 1")
    p.add_argument("--show-prompt", action="store_true", help="只查看将要发送的内容")
    api.add_provider(p)
    p.set_defaults(max_tokens=256)
    return p


def run(args, report):
    _, _, model = api.settings(args)
    report.update(provider=args.provider, model=model, limit=args.rounds,
                  skill_version=play.update.verified_version())
    answer = None
    expected = args.at
    for _ in range(args.rounds):
        sample = play.receive(args.session, "sample")
        if expected is not None and sample["frame"] != expected:
            raise api.ModelError("帧已改变，请先 look，未发送下一次请求")
        text = prompt(sample)
        if args.show_prompt:
            return text
        report.setdefault("start", sample["frame"])
        if not args.send:
            report.update(characters=len(text), seats=len(sample["pads"]), prompt_id=api_test.prompt_id(text),
                          status="仅预览。查看内容用 --show-prompt，发送并执行须 --at 帧号 --send")
            break
        if answer is None:
            answer = api.chat(args)
        report["requests"] += 1
        obj, usage = answer(text)
        entry = dict(at=sample["frame"], usage=usage, prompt_id=api_test.prompt_id(text))
        report["turns"].append(entry)
        moves = validate(obj, sample)
        # The host checks the live frame and the allowed opening again before applying any key.
        out = play.receive(args.session, "assist", at=sample["frame"], moves=moves)
        expected = out["frame"]
        entry.update(moves=moves, frame=expected, delta=out["delta"], picture_crc32=out["picture_crc32"])
        report["executed"] += 1
        if out.get("stop"):
            report["stop"] = out["stop"]
            break
    return None


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    if args.send and (args.show_prompt or args.at is None):
        p.error("--send 必须带 --at 帧号，不能同时使用 --show-prompt")
    report = {"requests": 0, "executed": 0, "turns": []}
    try:
        text = run(args, report)
    except (OSError, ValueError, RuntimeError, RecursionError) as exc:
        report["error"] = str(exc) if isinstance(exc, (ValueError, RuntimeError)) else "无法读取本地练习或技能文件"
        report["next"] = "先用 play.py look 核对。出错后不会自动重试"
        print(json.dumps(report, ensure_ascii=False), file=sys.stderr)
        return 2
    print(text if args.show_prompt else json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
