# 让本地编程助手直接打《群雄争霸》

[返回 Skill](../SKILL.md) · [操作入口](../scripts/play.py) · [决策题](api.md) · [构建与版本核对](../scripts/fbarr/README.md)

有 Python 3.10 以上、完整技能目录和能运行终端命令的助手，就能先读攻略和做离线题。**实战还需要玩家自己的中国版 204 游戏、PGM BIOS 和按构建说明核验过的本机程序**。不需要作者的测试目录。以下操作只给新开的本地练习传街机按键，不接管现有窗口。指定要续玩或有真人一起玩时先看[桌面协作](desktop.md)。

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
- 一个助手统一合并所有席位动作，避免两个命令争同一帧。闲置 15 分钟或关闭观战窗会结束。最多记录 4,096 段。结束前 `export 会话号 新文件.json`，再 `close 会话号`。导出内容只有格式、人数、按键、帧号和画面校验值，已有文件会保留。用 `verify 新文件.json` 从开机逐段比对，首处分歧即停。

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
