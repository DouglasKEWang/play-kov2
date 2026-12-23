"""Test a model on held-out decisions using only this installed skill. No emulator needed."""
import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import random
import sys

if __package__:
    from . import model_api as api, update
else:
    import model_api as api
    import update


ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Case:
    topic: str
    question: str
    options: tuple[str, str, str, str]  # Correct first in local data. Shuffle before sending.


CASES = {
    "move": Case("names", "2P 血赵云手持红缨梨花枪，有一格气。要在浮空时发动子龙朱雀，按什么？",
                 ("↓↑B", "↑↓B", "开盘选朱雀神器，收盘按 D", "↓↑A")),
    "item": Case("names", "1P 想用背包 0x0214 加速，哪一套操作和反馈匹配？",
                 ("选朱雀神器，收盘按 D，确认 SPEED UP", "选朱雀神器，按 B+C，确认 SPEED UP",
                  "选玄武神器，收盘按 D，确认 SPEED UP", "按 ↓↑B，确认消耗一格气")),
    "form": Case("names", "已确认 2P 是普通赵云，手持长枪且有气。↓↑B 对应什么？",
                 ("狂风术", "子龙朱雀", "大鹏展翅", "猛龙出闸")),
    "unlock": Case("opening", "大陆 204 初始键位，选择模式时怎样开启十八人？",
                   ("按住 K 和分号，依次 A A L L D", "按住 K 和分号，依次 A A D D L",
                    "在普通马超头像同时按 B+C+D 六次", "按住 J 和 L，依次 A A L L D")),
    "control": Case("party", "1P 真人正在走位，AI 控制 2P 和 4P。要同时接敌，宿主怎样发键？",
                    ("只合并 2P 与 4P 的时间线，失焦就停", "合并全部人的输入，接敌后统一松键",
                     "每个人轮流释放所有按键", "把真人动作也发给控制 4P 的进程")),
    "well": Case("well", "长坂井下已开闸，目的是找到反刃甲和五火神焰扇。先检查哪两处？",
                 ("闸内上箱和下方第一箱", "闸内上箱和下方第二箱",
                  "下方第一箱和第三箱", "下方第二箱和第三箱")),
    "water": Case("well", "血赵云独持两瓶神龙古水且缺气。张郃尚未救，只想交一瓶，怎么处理？",
                  ("安全时先用 D 自饮，确认余一瓶再向倒地的张郃按 B+C",
                   "对倒地的张郃按一次 B+C，另一瓶自动保留", "对张郃按 D，自己保留第二瓶",
                   "整叠交给队友，再由队友按一次 B+C 分出一瓶")),
    "fan": Case("assist", "子龙朱雀正在命中。普通孔明持五火神焰扇，面对右侧目标，怎么补伤害？",
                ("命中过程中用 ↓↘→A", "等子龙朱雀结束再用 ↓↘→A",
                 "命中过程中贴身连续普通 A", "起手前先用普通 A 打出屏幕")),
    "seal": Case("seal", "1P 带两名降将，余次 0 和 2。2P 带一名降将，余次 1。1P 捡一张军令状后呢？",
                 ("1P 为 1、3，2P 为 1", "1P 为 0、3，2P 为 1",
                  "1P 为 1、3，2P 为 2", "1P 为 1、2，2P 为 1")),
    "ice": Case("ice", "同一段基础伤害，在黄盖和沙摩柯两场都能命中，应优先试什么属性？",
                ("冰", "火", "雷", "爆炸")),
    "elephant": Case("elephant", "孟优还在骑象，和下象相比，怎么安排稀缺冰属性大招？",
                     ("优先等下象后交", "上象时与下象时冰伤相同", "只在骑象时用冰，能翻倍", "两个形态都免疫冰")),
    "true": Case("names", "最后出现真吕布，普通孔明和血赵云各有气，应该怎样调整？",
                 ("跳过依赖八阵图托起的接力，改用能稳定命中的攻击", "固定八阵图托起再接子龙朱雀",
                  "先用朱雀神器保证八阵图生效", "八阵图重复两次后必定浮空")),
}

# Pin snippets by distinctive, human-readable lines. A missing match stops before a request.
TOPICS = {
    "names": ("SKILL.md", ("| 血赵云施放", "| 拾取或使用", "双人示例中，")),
    "opening": ("SKILL.md", ("| 需要隐藏人物", "| 蓝色选人页")),
    "well": ("SKILL.md", ("3. 长坂救老人",)),
    "assist": ("SKILL.md", ("2. 高分优先",)),
    "seal": ("SKILL.md", ("5. 曹线冲真吕布",)),
    "party": ("references/multiplayer.md", ("3. **每人单独决定", "4. **发送只走一个入口")),
    "ice": ("references/elements.md", ("- **沙摩柯、黄盖。",)),
    "elephant": ("references/elements.md", ("- **孟获、孟优。",)),
    "field": ("SKILL.md", ("1. 误出道具盘",)),
}


def material(topics, mode):
    if mode == "none":
        return ""
    files = {}
    blocks = []
    if mode == "full":
        blocks.append((ROOT / "SKILL.md").read_text(encoding="utf-8").strip())
    for topic in dict.fromkeys(topics):
        path, starts = TOPICS[topic]
        if mode == "full" and path == "SKILL.md":
            continue
        if path not in files:
            files[path] = (ROOT / path).read_text(encoding="utf-8").splitlines()
        for start in starts:
            lines = [s for s in files[path] if s.startswith(start)]
            if len(lines) != 1:
                raise api.ModelError(f"核对 {path} 中的 {topic} 摘录，未发送请求")
            blocks.append(lines[0])
    return "随附攻略\n" + "\n".join(blocks) + "\n"


def exam(case, mode="compact", seed=204):
    chosen = CASES if case == "all" else {case: CASES[case]}
    questions, answers = {}, {}
    for code, item in chosen.items():
        order = list(range(4))
        random.Random(f"{seed}-{code}").shuffle(order)
        options = {letter: item.options[i] for letter, i in zip("ABCD", order)}
        questions[code] = {"题目": item.question, "选项": options}
        answers[code] = "ABCD"[order.index(0)]
    context = material([v.topic for v in chosen.values()], mode)
    prompt = ("《三国战纪2 群雄争霸》大陆版 204，N 一般任务。每题单选，独立判断。"
              "只输出一个 JSON 对象，不使用工具，不输出解释或代码围栏。"
              '格式示例 {"answers":{"题号":"B"}}。题号为下方原键名，每题只填一个大写选项字母。\n'
              + context + "题目\n" + json.dumps(questions, ensure_ascii=False, separators=(",", ":")))
    return prompt, answers


def prompt_id(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def grade(obj, expected):
    got = obj.get("answers")
    if (set(obj) != {"answers"} or type(got) is not dict or got.keys() != expected.keys()
            or any(type(a) is not str or a not in ("A", "B", "C", "D") for a in got.values())):
        raise api.ModelError("题号或选项格式错误，不计分。每题只允许 A、B、C、D 中的一个")
    wrong = [k for k, a in expected.items() if got[k] != a]
    return dict(correct=len(expected)-len(wrong), total=len(expected), wrong=wrong,
                answers=got, expected=expected)


def main(argv=None):
    parser = argparse.ArgumentParser(description="单次测试攻略决策。默认只预览，不读取密钥，不发请求。",
                                     allow_abbrev=False)
    api.add_provider(parser)
    parser.add_argument("--case", choices=["all", *CASES], default="all")
    parser.add_argument("--mode", choices=("compact", "full", "none"), default="compact",
                        help="取攻略相关行，或技能入口全文加相关攻略，或不带攻略")
    parser.add_argument("--seed", type=int, default=204, help="控制选项顺序，同题对比请保持一致")
    parser.add_argument("--show-prompt", action="store_true", help="打印实际提示词，不能同时发送")
    parser.add_argument("--grade", metavar="FILE", help="本地核对答案 JSON，减号表示标准输入。不联网")
    args = parser.parse_args(argv)
    if sum([args.show_prompt, args.send, args.grade is not None]) > 1:
        parser.error("--show-prompt、--grade 与 --send 分开使用")
    try:
        prompt, expected = exam(args.case, args.mode, args.seed)
        _, _, model = api.settings(args) if args.grade is None else ("", "", "local-grading")
        if args.show_prompt:
            print(prompt)
            return 0
        report = dict(skill_version=update.verified_version(), prompt_id=prompt_id(prompt),
                      provider=args.provider, model=model, mode=args.mode, case=args.case, seed=args.seed,
                      questions=len(expected), characters=len(prompt), requests=0)
        if args.grade is not None:
            report["provider"] = "offline"
            if args.grade == "-":
                raw = sys.stdin.read(16385)
            else:
                with Path(args.grade).open("r", encoding="utf-8-sig") as source:
                    raw = source.read(16385)
            if len(raw) > 16384:
                raise api.ModelError("本地答案超过 16384 个字符")
            report.update(grade(api.parse_object(raw.strip().lstrip("\ufeff")), expected))
        elif args.send:
            obj, usage = api.chat(args)(prompt)
            report.update(requests=1, usage=usage, **grade(obj, expected))
        else:
            report["status"] = "仅预览。--show-prompt 查看内容，--send 才发送一次"
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    except (api.ModelError, OSError, UnicodeError) as exc:
        print(str(exc) if isinstance(exc, api.ModelError) else "无法读取技能文件或答案，请检查文件路径和 UTF-8",
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
