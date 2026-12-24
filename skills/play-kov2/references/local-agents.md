# 让本地编程助手直接打《群雄争霸》

[返回 Skill](../SKILL.md) · [如何更新](#更新技能) · [操作入口](../scripts/play.py) · [决策题](api.md) · [构建与版本核对](../scripts/fbarr/README.md)

有 Python 3.10 以上、完整技能目录和能运行终端命令的助手，就能先读攻略和做离线题。**实战还需要玩家自己的中国版 204 游戏、PGM BIOS 和按构建说明核验过的本机程序**。不需要作者的测试目录。以下操作只给新开的本地练习传街机按键，不接管现有窗口。指定要续玩或有真人一起玩时先看[桌面协作](desktop.md)。

## 连续实战或分步练习

普通孔明与血赵云从选人起连续操作、同窗播放原声，见[实时双打](realtime.md)。用 `python -B scripts/live.py --check` 预检，确认开新局后运行 `python -B scripts/live.py --start`。下方 `play.py open` 供助手逐段下指令、比较按键和复演。

## 给助手的一句话

> 读这个目录的 SKILL.md 和 references/local-agents.md。只读游戏状态，只发街机按键。禁止写游戏内存、改存档、改游戏程序、调用作弊工具或委托其他助手绕过限制。在技能目录运行 python -B scripts/play.py doctor。ready 为真才开一个新的双人练习。你同时控制 1P 普通孔明、2P 血赵云，先核对两人，再根据每次返回的坐标、血量、气量和敌人选择动作。第一轮限三段，目标是两人无伤并得分。每段用最新帧号，停在首次掉血、出现掉落或看不清局势处。不要碰桌面按键、既有游戏、模型密钥或付费接口。导出按键，关闭你的练习，冷启动复演，用前后差值和校验结果说明打得怎样。

想看画面时补充「开局加 `--watch`」。窗口在每段操作后刷新，等待下一次命令时，倒计时也停着。按 Esc 或关窗口会结束该练习，想导出记录要先导出。默认不显示窗口。助手自己使用哪家模型、是否上传终端内容和怎么计费，取决于该助手的设置。`play.py` 自身不联网，不需要模型密钥。

直接运行编程助手时，下面的命令已经够用。另有[通过模型 API 试打第一屏](api.md#让模型在本机打一小段)的可选入口。

### 从哪个目录开始

直接把完整的 `play-kov2` 技能文件夹作为工作区打开即可。若拿到的是整个仓库，从仓库根目录执行 `Set-Location -LiteralPath .\skills\play-kov2`。如果工具每次都开新终端，就每次显式设置工作目录，保留上一条 JSON 里的 `session` 和最新的 `frame`。不要依赖上次 PowerShell 的变量。

希望自动发现技能时，按工具版本选一个目录，放入整个文件夹，确认里面直接是 `SKILL.md`。同一个项目避免放多份旧副本。

| 编程助手 | 项目内可选位置 | 怎么开始 |
|---|---|---|
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/play-kov2/` | 输入 `$play-kov2`，再给出目标 |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/play-kov2/` | 输入 `/play-kov2` 和目标 |
| [Antigravity](https://antigravity.google/docs/skills/) | `.agents/skills/play-kov2/` | 指明技能名、目标和席位 |
| [GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills) | `.github/skills/play-kov2/` | 让助手读该目录里的说明并运行终端命令 |

这些是接入方法。下面的游戏数据来自本机命令行验证，不能据此给四个助手的实战能力排名。只允许读取文件时，可做离线题。要操作练习，助手须能在同一个 Windows 用户环境执行 Python，并让它启动的进程在两条命令之间存活。

## 第一次检查

```powershell
python -B scripts/play.py doctor
```

先看 `ready`。为假时读 `reason`，不要凭空补路径。缺少游戏时仍可做[离线练习](api.md)。准备好自己的文件后，可沿用[构建说明](../scripts/fbarr/README.md)中的两个路径变量，在技能目录运行以下命令。

```powershell
$exe = Join-Path $localBuild 'kov2pgm.exe'
python -B scripts/play.py configure --roms "$roms" --exe "$exe"
python -B scripts/play.py doctor
```

`configure` 只在本机的 `%LOCALAPPDATA%\play-kov2\paths.json` 保存这两个路径，已有不同设置时会保留原文件。也可跳过配置，给 `doctor`、`open` 和 `verify` 传 `--roms`、`--exe`。命令行路径优先，其次是环境变量 `KOV2_ROMS`、`KOV2_PGM_EXE`，最后才读本机配置。也认识 `KOV2_GAME_DIR` 下的 `Roms`。首次开局还会按清单检查游戏文件，核对隐藏十八人、选将和第一屏。

首次打开的返回值里，`opening_checked` 记录通过开局画面核对的版本、模式、连段、人数与首帧。它只描述这次新开练习，不替其他游戏窗口作判断。 `unlocked_at` 列出三项密令的核对帧。选人阶段由 1P 统一输入，所有人数都在选定武将前做完。单独检查倒计时时，按[选人策略](hidden.md)用 `scripts/selection_check.py`，不必进入战斗。

## 三段双人练习

这是验证工具链的固定输入。自由对战时每次读完场面再决定下一步。如果一行失败就停，特别是进程超时时，不要重发上一招。

```powershell
$ErrorActionPreference = 'Stop'
function Invoke-Kov2Practice {
    $reply = python -B -X utf8 scripts/play.py @args
    if ($LASTEXITCODE -ne 0) { throw '练习命令失败，请检查上面的消息' }
    $reply | ConvertFrom-Json
}
$opened = Invoke-Kov2Practice open --players 2
$sid = $opened.session
$file = Join-Path $env:TEMP ("kov2-" + $sid + ".json")
try {
    $opened.players | ConvertTo-Json -Depth 5 -Compress
    $a = Invoke-Kov2Practice step $sid --at $opened.frame --p1 "6:12" --p2 "9:8 6A:4"
    $b = Invoke-Kov2Practice step $sid --at $a.frame --p1 "6 5 6A:8 5:20" --p2 "6:18 2 8A 5:10"
    $c = Invoke-Kov2Practice step $sid --at $b.frame --p1 "6:4 6A 5:11 A 5:11 2 3 6A 5:12" --p2 "6A 5:10 6A 5:10 6A 5:10 2 8A 5:12"
    $a, $b, $c | Select-Object frame, picture_crc32, delta | ConvertTo-Json -Depth 4
    Invoke-Kov2Practice export $sid $file | ConvertTo-Json -Compress
} finally {
    Invoke-Kov2Practice close $sid | ConvertTo-Json -Compress
}
Invoke-Kov2Practice verify $file | Select-Object verified | ConvertTo-Json -Compress
```

实测从 F4479 开始，两人向前接近，血赵云出大鹏展翅，普通孔明用下前攻击衔接。依次到 F4492、F4529、F4592，末帧画面校验值为 `8200cf59`。这次普通孔明加 3,600 分，两人都没掉血。复演应有 `verified = 3`。这只能证明输入可重复。连段要另外看命中数，不能只凭分数上涨来认定。

## 自己做决策

- `look 会话号` 不走帧。先查 `players` 的姓名、`form`、`hp`、`lives`、`gauge`、`score`、`inventory` 和 `panel`，再看 `enemies`、`drops`、`effects`。血量字段按血条像素记录，气量是完整格数。坐标是画面中心横坐标和脚下纵坐标，不能当作命中框。
- `open`、`look`、`step` 加 `--picture` 返回当前帧本机图片路径。装武器、开盘、遇到选项、方向不确定或读数缺失时，用图核对。下一次请求图片会覆盖它，关闭后删除。只看字段时不要引用上一张图。
- `step 会话号 --at 帧号 --p1 "…" --p2 "…"` 同时推进各席。数字小键盘方向，面右时 6 是前，4 是后，8 上、2 下、5 松手。每段用空格分开。一个符号默认 4 帧，`6A:8` 表示同时按右和攻击 8 帧。连点要插入松手，换向要重新判断朝向。
- 一次每席最多 120 帧，较短或未指定的席位自动松开。最后统一多走 1 帧空输入，绝不能把长动作拆在需要持续按住的地方。各席独立，不受同一键盘的按键冲突影响。真人使用的键盘仍须另测。
- 对照 `delta` 和 `players`。例如，吕布退场时血赵云会有几帧看不见，许褚换回普通孔明也一样。看到 `unseen_seats` 先核对画面，只有确认正在退将时才用 `5:4` 短等一段，重新看 `lives` 和 `form`，切勿把短暂缺席算成丢命。遇到旧帧、缺人、重叠、闪屏或面板不清楚，先 `look` 核实，确认才继续。物品落地还要核对谁拿到、数量变化以及谁的背包有空位。
- 一个助手统一合并所有席位动作，避免两个命令争同一帧。闲置 15 分钟或关闭观战窗会结束。最多记录 4,096 段。结束前将记录导出到技能目录以外，用 `export 会话号 新文件.json`，再 `close 会话号`。导出内容只有格式、人数、按键、帧号和画面校验值，已有文件会保留。用 `verify 新文件.json` 从开机逐段比对，首处分歧即停。

## 第六章容易误读的局面

- 古墓里的普通吕布和再战金牌之后的真吕布，都可能显示四条血，合计 1,408。程序同时检查章节、房间、敌人和血条。只看造型容易把 2P 变成的吕布误当成敌人。看自己一席的 `form`、物品余数和变身计时。灰色的吕布图标可以在退场后继续留着。
- 再战金牌在 `drops` 中标为 `rematch_medallion`，没有背包编号。核对仙鹤、金牌、脚线和路线后再按 A。道家密本与道家法典分别是 `0x0228` 和 `0x0229`。
- 孙权在下方，曹操在上方。读 `boss` 和 `second_boss` 的名字与血量分别判断。先被击败的一条可能会消失。只剩上方时，另一个字段为空仍要打。
- 终战白屏还有可能受伤。先避开残留攻击，等画面恢复、战利品落地，复查双方命数再报结果。清点地面和两人加分。奖励跳字停止后，再读取个人最终分。

## 三人和四人

| 选项 | 1P / 2P / 3P / 4P | 开场帧 |
|---|---|---|
| `--players 2` | 普通孔明、血赵云 | 4479 |
| `--players 3` | 普通孔明、血赵云、张飞 | 5924 |
| `--players 4` | 普通孔明、血赵云、黄忠、张飞 | 5948 |

四人练习的两条输入如下。在上面的例子中改人数，把 `try` 中的三次操作和显示结果替换为这两条，保留导出、关闭和复演。M204 实测末帧 F6019，画面校验值 `2487113f`。四人开局先清点张飞的火焰弹，开箱以后还要看两席是否拿到了同一种消耗品，按[全队取舍](equipment.md)决定归属。

```powershell
$a = Invoke-Kov2Practice step $sid --at $opened.frame --p1 "9:14 6A:4 5:15" --p2 "6:18 2 8A" --p3 "3:10 6A:4" --p4 "8:16 6A"
$b = Invoke-Kov2Practice step $sid --at $a.frame --p1 "6:10 A 5:12 A" --p2 "6A 5:12 6A 5:8 2 8A" --p3 "A 5:14 A" --p4 "9:12 6A"
```

## 独立助手实测与回放

新导出记录的 `format` 为 `play-kov2/2`，复演从三条密令开始。旧版 `play-kov2/1` 按原有的单条密令复演，不能用旧记录判定这次选人是否正确。

一次独立 Codex 试用只给了从公开仓库取得的文件（`508a4fe`），本机已配置好游戏和机台程序。助手没读开发者的对话和私有脚本。它用内置按键开到第一章 F4479，之后根据画面和局面自己决定 24 段双人输入。离线决策题另用 `compact`、种子 204，先作答再评分，12 题全对。没有向其他模型服务发请求。样本只覆盖第一屏，不能代表首次安装、跨模型胜率或整局无人指导通关。

在技能目录用 `python -B scripts/play.py verify assets/first-duo.json` 可从开机复演[这 24 段](../assets/first-duo.json)。看 `verified` 为 24、末帧 F5229、画面校验值 `e578b4ed`。这是环境验收。要考察另一个模型，请让它独立决策并导出自己的记录，评分时再比对。

| 帧 | 核实结果 | 换一个模型时要检查什么 |
|---|---|---|
| F4553 | 画面已有 3 HIT，分数仍为零 | 等分数结算。双方都得分时看各席分差 |
| F4856 | 2P 血赵云捡金元宝，加 8,000 | 拾取也加分，不能用总分替代命中 |
| F5061 | 同屏 1P 2 HIT、2P 4 HIT，这一段各加 1,800 和 2,000 | 把命中数字和角色位置、时间对应起来 |
| F5166 → F5210 → F5220 | 前两次观察的地面列表都为空，1P 背包却多了一枚火焰弹，随后开盘确认 | 物品可在两次观察间掉落并被拾取。核对前后背包，不要把当前选中图标当成新拾取物 |
| F5229 | 普通孔明 1,800 分，血赵云 37,600 分。血量 88、80，命数 2、2，全程无伤 | 报两席分数、血量、物品和复演结果。不把一次成功当作最低分要求 |

## 更新技能

**先结束练习并导出按键，再更新。** 所有模型共用一份目录就只更新一次。模型不会自动取得 GitHub 的改动，重新开个会话或明确让助手重新读 `SKILL.md` 和本次所需的参考页。API 客户端要重新构建提示词，长期驻留的进程也要重启。游戏、BIOS、模拟器和个人路径配置单独保留。

| 助手从哪里取技能 | 需要更新什么 |
|---|---|
| 共用同一个 Git 工作区的本地工具 | 只拉取一次。各自重新读取同一份入口 |
| 每位助手各有一份安装目录 | 每份独立检查，逐份升级。只拉取仓库不会改变之前复制的文件 |
| 通过模型 API 调用 | 更新生成提示词的客户端目录，重新生成提示词。若保存过远端上下文，换用新版重新创建 |
| 只上传过文件或粘贴过攻略 | 旧对话不会自动替换。另开会话，重新提供可信新版和所需参考页 |

**同一版怎么核对。** 各自在技能目录运行 `python -B scripts/play.py doctor` 和 `python -B scripts/api_test.py`。报告会带 `skill_version`。应等于 `update.py --local --json` 的 `local`，且 `clean` 为真。若 `skill_version` 为 `null`，先检查目录与本地改动。这项检查只在本机读取文件，和游戏是否就绪的 `ready` 分开。有关同一题目的比较，见[测试报告](api.md#比对不同助手的结果)。

### 用 Git 管理的工作区

在仓库根目录检查工作区、分支和远程地址。仅在本地干净、当前分支是 `main`、`origin` 指向 [DouglasKEWang/play-kov2](https://github.com/DouglasKEWang/play-kov2) 时拉取。若有本地改动或历史分叉，保留原目录，在另一个空目录取新版后逐项比较。不要强制重置。

```text
git status --short --branch
git remote get-url origin
git pull --ff-only origin main
git rev-parse --short HEAD
python -B skills/play-kov2/scripts/update.py --local
```

如果助手实际读取的是单独复制出去的技能，更新 Git 仓库后还要更新那一份。让助手说出它读取的 `SKILL.md` 位置，检查下面的本机指纹。

### 复制安装的目录或已解压的技能

在含 `SKILL.md` 的目录运行，只需 Python 3.10 以上。默认检查时，向 GitHub 读取本项目公开 main 的源代码包，在本机比较，不发送本机文件、路径、按键或密钥。只有 `--apply` 会修改安装内容。确定信任这次改动再执行。

```text
python -B scripts/update.py --local
python -B scripts/update.py --check
python -B scripts/update.py --apply
python -B scripts/update.py --local
python -B scripts/play.py doctor
```

- `--local` 离线核对整个目录。用 `--check --json` 取得本机和目标内容指纹、GitHub 提交号和差异标记。内容指纹与提交号不同，只有首页变化时无需替换技能。要锁定刚核过的版本，在 `--apply` 后加 `--expect` 和上一步的 12 位 `target`。远程版本再变化就会停下。
- 更新器只处理技能文件。发现自己改过的攻略、额外文件、链接、损坏的包或未知安装时会停止。Python 字节码缓存不参与比较。原样安装的 `027848e`、`508a4fe` 可由**新版脚本**加 `--target` 和旧技能目录更新。更老的副本请另装新版，手工迁移笔记。更新器拒绝写入 Git 工作区。
- 有变更时，先在技能目录旁生成并核对旧版 ZIP。断网更新或回退可用 `python -B scripts/update.py --package "备份文件.zip" --check`，确认后把 `--check` 改为 `--apply`。仅使用自己信任的本项目完整 ZIP。恢复到没有更新工具的旧版时，后续从新版本运行脚本并指定旧目录。指纹用于发现内容变化，不能证明第三方包的来源。
- 更新后检查本机状态。若新版练习需要重新构建本机程序，请按[构建说明](../scripts/fbarr/README.md)保留原程序并另行构建。更新器不启动游戏、不改本机配置、不重建程序。已有对局继续使用原版，不能在一条回放中途切版本。

其他 AI 可以直接照这句话操作。

> 找到你实际加载的 play-kov2 技能。先只查版本，报告本机指纹、目标指纹、有无本地改动。按我的更新指示选择 Git 或独立副本方式。更新后重新读 SKILL.md，运行离线决策题预览和 doctor，报告 skill_version、prompt_id、requests、ready，说明哪些通过了、哪些缺少本机条件。保留游戏文件、按键记录和备份。不要调用付费模型。
