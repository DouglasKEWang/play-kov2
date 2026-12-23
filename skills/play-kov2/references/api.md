# 让其他模型用这份 Skill 做决策题

[返回 Skill](../SKILL.md) · [测试入口](../scripts/api_test.py) · [本地配装与物资](equipment.md)

有 Python 3.10 或更新版本和整个 `play-kov2` 技能目录就能预览。目录中应同时有 `SKILL.md`、`scripts`、`references` 和 `assets`。运行下面的命令前，先在这个目录打开终端。仅做决策题时，无需克隆仓库、安装 Python 依赖、启动模拟器或准备游戏。

实战只让模型建议街机按键。禁止写游戏内存、改存档或调用作弊工具。收到状态赋值、代码、命令或未知按键时丢弃整轮建议，保持松手。

## 本地助手也能作答

让助手在技能目录执行 `python -B scripts/api_test.py --show-prompt`，独立作答并将仅含 `answers` 的 JSON 存到技能目录以外的新 UTF-8 文件。接着用 `python -B scripts/api_test.py --grade ../答案.json` 核对。也能通过标准输入把答案交给 `--grade -`。出题和评分的 `--case`、`--seed` 和 `--mode` 保持一致。评分不读取密钥，不联网。想验证实际按键时接着用[终端实战](local-agents.md)。

## 比对不同助手的结果

- 先比较 `skill_version`。这是本机文件通过完整性核对后的 12 位内容指纹。显示 `null` 可能是改过文件、混入个人笔记或缺少版本记录。用[更新检查](local-agents.md#更新技能)排查，不要覆盖自己写的内容。
- 再比较 `prompt_id`。相同题目、模式和种子下，提示词 UTF-8 字节一致，这个值才应相同。技能其他部分更新时，题目可能仍相同。实战的提示词包含当时场面，`api_play.py` 预览时列出一次，实战记录中放进每一轮的 `turns`。
- 两个标识只写本机报告，不拼进发给模型的提示词。版本一致只说明本机技能内容一致。请确保模型重新加载过文件和提示词。预览和本机评分都应有 `requests = 0`。标明模型、种子、模式和答题方式后再对比分数。

## 第一次试 DeepSeek Flash

先查看实际会发出的内容。下面两条都不联网，也不读取密钥。

```powershell
python -B scripts/api_test.py
python -B scripts/api_test.py --show-prompt
```

决定测试后，只运行下一条。默认使用 `deepseek-flash`。没有设置 `DEEPSEEK_API_KEY` 时，在交互终端的隐藏输入提示处粘贴密钥。非交互环境请从本机密钥管理工具注入对应环境变量。不要把密钥写进聊天、命令、配置样例、截图或仓库。

```powershell
python -B scripts/api_test.py --send
```

一次请求做 12 道题。程序只发送题目和选定的公开攻略文本，本地保管答案并计分。看 `correct`、`total` 和 `wrong`。用 `answers` 对照 `expected` 查错。接口如有返回，还会列出输入量、输出量和缓存命中量，并报告耗时。仅预览时 `requests` 为 0。每次加 `--send` 都可能计费。无自动重试、无密钥文件、无模型工具调用。

这套题区分血赵云的子龙朱雀和道具盘的朱雀神器，也检查普通赵云、隐藏人物、真人席位、井下装备、神龙古水、军令状、配合补伤与首领属性。分数只衡量这组静态选择，无法证明实时操作能力。要练习第一屏走位和拾取，先看[本地机台](../scripts/fbarr/README.md)和[实机测试](../scripts/fbarr/COACH.md)。

## 控制上下文和费用

| 想比较什么 | 运行方式 |
|---|---|
| 最小单题 | `python -B scripts/api_test.py --case item --show-prompt`。确认后把最后的参数换成 `--send` |
| 不带攻略的基线 | `python -B scripts/api_test.py --mode none --seed 204 --send` |
| 按题取用攻略 | `python -B scripts/api_test.py --mode compact --seed 204 --send` |
| 入口全文加所需专题 | `python -B scripts/api_test.py --mode full --seed 204 --send` |
| 换顺序复测 | 将上面几条的种子改成同一个新整数，再比较 |

默认 `compact` 只取答题用到的行。先试 8K 上下文，带完整入口可从 16K 开始，实际看模型的分词和输出预算。预览的 `characters` 是字符数。即使模型上下文很大，也无需整库上传。每次独立提问，不附带上一次的回答。保留相同题目、种子、模型版本和输出上限，比较正确数、错误类型、耗时与用量。同一种子固定选项顺序，不保证重复推理给出相同答案。

默认输出上限是 1,024 tokens。推理模型若用完输出预算，可明确加 `--max-tokens 4096`。默认网络超时参数为 60 秒，使用 `--timeout 90` 修改。接口返回空内容、截断、题号错误或额外字段时不计分。DeepSeek 预设关闭思考模式，并请求 JSON 对象。实际单价及当前模型名以 [DeepSeek 官方说明](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/)为准。另见 [JSON 输出](https://api-docs.deepseek.com/zh-cn/guides/json_mode) 与[思考模式](https://api-docs.deepseek.com/zh-cn/guides/thinking_mode)。

## 换其他模型

用服务商控制台中的 API 模型编号。有命令行工具的订阅不一定包含独立 API 额度。支持中文单轮 JSON 即可，答题无需视觉、函数调用或桌面控制。

| `--provider` | 本机变量 | 接口 |
|---|---|---|
| `deepseek` | `DEEPSEEK_API_KEY` | [DeepSeek](https://api-docs.deepseek.com/zh-cn/)，可省略模型编号 |
| `openai` | `OPENAI_API_KEY` | [OpenAI Chat Completions](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create/) |
| `gemini` | `GEMINI_API_KEY` | [Gemini 的 OpenAI 兼容接口](https://ai.google.dev/gemini-api/docs/openai) |
| `claude` | `ANTHROPIC_API_KEY` | [Claude Messages](https://platform.claude.com/docs/en/api/messages/create) |
| `compatible` | `KOV2_API_KEY` | 自选可信网关的 HTTPS Chat Completions 地址 |
| `local` | 无 | 回环地址上的 HTTP Chat Completions 服务 |

```powershell
$model = Read-Host '输入你可用的 Gemini API 模型编号'
python -B scripts/api_test.py --provider gemini --model "$model" --case fan --send
```

使用兼容网关时加 `--endpoint` 并填写到 `/chat/completions` 的完整路径。第三方网关使用单独的密钥。官方预设不接受地址替换，不跟随跳转。若本机已有兼容服务，以实际端口和模型名为准。

```powershell
$model = Read-Host '输入本机服务中的模型编号'
python -B scripts/api_test.py --provider local --endpoint http://127.0.0.1:8000/v1/chat/completions --model "$model" --send
```

## 让模型在本机打一小段

[终端实战指南](local-agents.md)的 `doctor` 显示 `ready` 才能做这一步。先让本机新开练习，再让模型决定每席的动作。需要玩家自己的运行环境。使用编程助手自己读攻略、发按键，直接用 `play.py` 即可。下面是调用外部模型时才用的独立入口。

在技能目录开同一个 PowerShell 终端。想看图时给 `open` 加 `--watch`。以下三条不联系模型。第三条能看到拟提交的全部用户提示词。

```powershell
$game = python -B -X utf8 scripts/play.py open --players 2 | ConvertFrom-Json
python -B scripts/api_play.py $game.session
python -B scripts/api_play.py $game.session --show-prompt
```

**加 `--send` 会请求模型并将合规动作传给该练习，可能产生费用。** 先只做一次，核对 `executed`、`delta` 和新局面。`--at` 必须是刚读到的帧。其他提供商沿用上面的 `--provider`、`--model` 和相应配置。

```powershell
python -B scripts/api_play.py $game.session --at $game.frame --send
$now = python -B -X utf8 scripts/play.py look $game.session | ConvertFrom-Json
$now.players | ConvertTo-Json -Depth 5
```

- 2～4 席都归模型。每次只发攻略摘录、动作规则、当前帧、每席姓名、位置、朝向提示、血量、气格、分数和场内敌人坐标。会话号、游戏画面、本机路径、内存和前几轮聊天都不加入提示词。模型只能返回当前帧号和逐席按键，不能发命令或选择设备。
- 默认一次请求。确实要连续练习时，以新 `--at $now.frame` 发起，`--rounds 3` 表示**最多再请求三次**，每次都重新读取场面。单次命令最多 10 次，每次默认最多生成 256 个 token。请求即使没得到可执行动作也可能计费。不要把预览的字符数当作 token 数。
- 只开放第一章首屏前 1,200 帧。一次每席最多 24 帧，另有 1 帧统一松手。仅方向、攻击、跳跃和横向格挡。模型不能用道具、投币、按开始键、发组合按钮或写内存。动作开始前再核对帧号和场景。每段结束检查掉血、背包、掉落、选项、转场、席位变化或看不到敌人等情况，再决定是否请求下一段。段内仍可能受伤。
- 过期、回复有多余字段、连接超时或游戏拒绝动作都会停下。先 `look` 核对，尤其别在超时后重复发送。助手可用 `play.py` 在本机接着玩。最后导出和关闭，已有记录不会覆盖。

```powershell
$record = Join-Path $env:TEMP ("kov2-" + $game.session + ".json")
python -B scripts/play.py export $game.session "$record"
if ($LASTEXITCODE -eq 0) {
    python -B scripts/play.py close $game.session
    python -B scripts/play.py verify "$record"
}
```

本机回环测试用预设的三人动作回答请求。从 F5924 连续三段到 F5976，校验值 `637cfe95`，冷启动复演三段一致。第四次回复含 `D`，整段拒绝，仍在 F5976。这里可复核的是程序行为，模型表现需要另测。

## 开发者复核

`python -B scripts/selftest.py` 检查题目、文档片段、本机回环请求、接口格式、密钥隔离和游戏规则。测试使用模拟回复，不访问付费服务。只想接自己的程序时，`scripts/api_test.py` 中的 `exam` 返回提示词和本地答案，两者分开保存。发出提示词，收到结构化选择后用 `grade` 核分。请勿将答案作为模型输入。
