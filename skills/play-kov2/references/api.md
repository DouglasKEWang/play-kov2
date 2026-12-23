# 让其他模型用这份 Skill 做决策题

[返回 Skill](../SKILL.md) · [测试入口](../scripts/api_test.py) · [本地配装与物资](equipment.md)

有 Python 3.10 或更新版本和整个 `play-kov2` 技能目录就能预览。目录中应同时有 `SKILL.md`、`scripts`、`references` 和 `assets`。运行下面的命令前，先在这个目录打开终端。无需克隆仓库、安装 Python 依赖、启动模拟器或准备游戏。

## 本地助手也能作答

让助手在技能目录执行 `python -B scripts/api_test.py --show-prompt`，独立作答并将仅含 `answers` 的 JSON 存到新的本地 UTF-8 文件。接着用 `python -B scripts/api_test.py --grade 答案.json` 核对。也能通过标准输入把答案交给 `--grade -`。出题和评分的 `--case`、`--seed` 和 `--mode` 保持一致。评分不读取密钥，不联网。想验证实际按键时接着用[终端实战](local-agents.md)。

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

## 开发者复核

`python -B scripts/selftest.py` 检查题目、文档片段、本机回环请求、接口格式、密钥隔离和游戏规则。测试使用模拟回复，不访问付费服务。只想接自己的程序时，`scripts/api_test.py` 中的 `exam` 返回提示词和本地答案，两者分开保存。发出提示词，收到结构化选择后用 `grade` 核分。请勿将答案作为模型输入。
