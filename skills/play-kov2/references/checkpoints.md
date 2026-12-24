# 从一帧开始复测

想重试一次冲撞、敲龙头或换武器，先选清楚**版本、阵容、分路和帧号**。同一帧在不同局可能相差一整个场景。只用自己从正常游戏保存的完整快照，原局和分支分开记分。禁止改写内存、快照内容或游戏程序。

## 选现成的场景

在技能根目录执行。`$py` 与 `$exe` 沿用[实时双打](realtime.md#开始前)的本地环境。`$folder` 指向自己保存的一个场景目录，含 `index.json`。没有配置本机游戏目录时，再加 `--roms "$roms"`。

```powershell
& $py -B scripts/checkpoints.py "$folder"
& $py -B scripts/checkpoints.py "$folder" --exe "$exe" --verify
& $py -B scripts/checkpoints.py "$folder" --exe "$exe" --show 22147 --frames 360
```

第一条只列清单。第二条启动独立实例，逐个恢复并核对。第三条从指定帧看原输入，空格暂停，Esc 退出。示例帧来自[普通貂蝉与普通庞统双打](realtime.md#普通貂蝉与普通庞统)，在自己的索引中选择实际存在的帧。末帧没有下一步时只显示静帧。

## 换一组按键

例如想知道普通貂蝉在屋顶破洞处少跳一次会怎样，选第一次起跳前的帧。用相同起点分别试一次点 B 和双人不动。`--step` 按顺序执行，每步是帧数、1P、2P。方向与 A、B、C、D 可用 `+` 同按，`-` 为松开。每步支持 1～600 帧。程序把初始状态和结束状态以 JSON 输出到终端。要保存分支末帧，加 `--snap` 和技能目录外一个尚不存在的 PNG 文件名。

```powershell
& $py -B scripts/checkpoints.py "$folder" --exe "$exe" --branch 22224 --step "3 b -" --step "39 - -"
& $py -B scripts/checkpoints.py "$folder" --exe "$exe" --branch 22224 --step "42 - -"
```

`--branch` 从指定帧的下一次按键起改用本次操作，原日志和快照都保留。比较同一帧的 `battle_hp`、人物、背包、手持、分数与画面校验值。血条像素可能比实血晚变化。比较起跳时机时，另看高度和落地帧。若需要每帧判断，在 `scripts` 目录使用 Python 接口。

```python
from pathlib import Path
import checkpoints
import play
from fbarr import pgm

roms, exe = play.paths(None, None)  # 也可传自己的两个 Path
with pgm.PGM(roms, exe=exe) as game:
    pads = checkpoints.restore(game, Path(folder), frame)
    print(game.frame, game.motion()[36])
    game.step(1, "b", "-")
    print(game.frame, game.motion()[36])
```

`folder` 和 `frame` 取自本机清单。`pads[frame]` 对应原局在这一帧观察之后提交的按键，最后一帧没有该项。返回的是机台状态，不含 Python 控制器内部的招式计划和已完成目标。接手时重新核实场景。要验整局控制器，从开机重跑。

## 只改变一个人的按键

想知道谁触发了某次掉落，或某一击是否花掉了最后一格气，给另一席填 `=`。它会逐帧照用该席的原按键，`-` 会松开全部按键。两人的位置和敌人反应仍可能因试招而改变。

在已生成的魏线主线上，可以改用以下两条命令。第一条让普通孔明停手 25 帧，第二条让普通孔明按 A 四帧再松开 21 帧。两条都保留血赵云所有原输入。

```powershell
& $py -B scripts/checkpoints.py "$root/twin" --exe "$exe" --branch 53780 --step "25 - =" --compare
& $py -B scripts/checkpoints.py "$root/twin" --exe "$exe" --branch 53780 --step "4 a =" --step "21 - =" --compare
```

加 `--compare` 会先把原输入跑到相同的结束帧，再恢复起点执行本次试招。命令行输出以下三组读数。检索页生成的分支命令已附此选项。

| 字段 | 读法 |
|---|---|
| `start` | 共同起点，尚未执行下一帧按键 |
| `recorded` | 完全照用原局按键的结果 |
| `end` | 本次试招的结果。`--snap` 保存这一帧 |

每组的 `scene` 列出首领血条、可见掉落、连击数字、火药、镜头和倒计时。地面物品看 `drops`，入包另查 `players`。未认出的名字保留为空。首领 `hp_pixels` 是显示血条，只有核实战斗槽身份的第一章夏侯惇另列 `battle_hp`。在普通关羽与血赵云的三撞练习中，第三撞刚命中时实血为 322，画面还显示 332，神龙古水与青龙偃月刀都已落地。此时仅比背包会漏掉两件物品。

新按键可以超过原局末帧，此时 `recorded` 为空，不推算原局结果。使用 `=` 的那一步必须有对应的原输入。分支只在起点与终点采样，想确定触发的瞬间，可缩短步数或比较相邻两帧。

## 从自己的对局建库

1. 按[构建说明](../scripts/fbarr/README.md#构建本地程序)把当前版前端编到**新目录**。`build.json` 的 `features` 需要含 `practice-state-v1`。保留原来的可执行文件和构建标记供旧快照使用。
2. 确定要为本局建库时，先开启实时双打记录（单局加 `--review`，预检确认 `recording=true`）。等日志写完，选定 `$run` 为含 `inputs.csv`、`checks.csv` 的对局目录。用 `review.md` 找到出手前、结果确认和风险发生前的帧。`$folder` 应是技能与代码仓库之外尚不存在的新目录。
3. 在另一台本地实例复现原输入。每个 `--point` 是帧号和名称。工具自动关闭采集实例，另起进程逐个验证。不会在原局播放时为了保存而停帧。

```powershell
& $py -B scripts/checkpoints.py "$folder" --exe "$exe" --capture "$run" --point "1856=模式页" --point "2234=双人选人" --point "22147=破洞站位" --point "22224=第一次起跳"
```

**边界。** 当前覆盖 Windows、中国版 204、双人实时输入记录，最多 360000 帧。采集过程核对从 F1856 开始的画面校验点。恢复时先重放原局的八帧以稳定调色板，核对目标帧的画面、章节、场景、人物与背包，验证时再按原操作前进最多 45 帧。日志不足 45 帧就核对到末帧。遇到版本、校验值或背包不符就停止，保留失败记录，改用原始日志另建新目录。

`.kovsave` 用 Windows 用户数据保护机制封装，绑定保存时的前端可执行文件。只在原本机用户下使用。不要把游戏、BIOS、快照、截图或个人日志上传到仓库，也不要加载别人提供的存档。技能更新不会替换这些本地资料。

## 直接从教学记录准备场景

普通孔明和血赵云的教学路线已有完整按键与画面检查点。用 [lesson_checkpoints.py](../scripts/lesson_checkpoints.py) 按原输入在自己电脑上重建。先运行 `--list` 查看名称与帧号，不需要启动游戏。生成目录时会用本机游戏从开机开始复现，可能需要几分钟。每条路线会再开一个进程逐个复验。自己另开的实时对局用上一节的 `--capture`。

```powershell
& $py -B scripts/lesson_checkpoints.py twin --list
& $py -B scripts/lesson_checkpoints.py twin "$root/twin" --exe "$exe"
& $py -B scripts/lesson_checkpoints.py win214 "$root/win214" --main "$root/twin" --exe "$exe"
& $py -B scripts/lesson_checkpoints.py duel "$root/duel" --main "$root/twin" --exe "$exe"
& $py -B scripts/lesson_checkpoints.py wuend "$root/wuend" --main "$root/twin" --exe "$exe"
```

`$root` 为仓库之外的本机练习目录。上例先建主线，再从同一个选择点改走各自的历史路线。省略 `--main` 时各自从头开始。加 `--main` 会核对分路前的原始按键和画面，复用共同前段，单独保存分路点及其后场景。已有目录不会覆盖。分路前的场景回主线找。

| 记录 | 采用上面命令后可选的范围 | 适合重测 |
|---|---|---|
| `twin` | F1856～195438 | 博望坡、白河、下井、张郃、牛金、徐晃、许褚、普通吕布与终战。例 F53780 等血赵云下井再让普通孔明捡阿斗 |
| `win214` | F96527～101241 | 徐晃战 95 连处调整时机，214 连后收将，到第五章分路截止 |
| `duel` | F100959～171866 | 改走江陵道，F157489 观察左慈，F159239 确认真吕布入场 |
| `wuend` | F74252～176048 | 吴船与城后路线，军令状补将、孙权和曹操终战 |

这四组是**历史教学复现**。即使另试按键取得更高分，也要单列分支结果。未包含的其他结局、其他阵容与多人玩法需要各自的记录。

## 在两帧之间重试

默认指定的必须是清单中的快照。加 `--seek` 时，先验证最近的前一个快照，再按原输入推进到所选帧，可以比较同一动作早一帧、晚一帧的区别。目标须在首个快照与记录末帧之间。Python 中对应 `checkpoints.seek(game, folder, frame)`。

```powershell
& $py -B scripts/checkpoints.py "$root/twin" --exe "$exe" --show 53779 --seek --frames 150
& $py -B scripts/checkpoints.py "$root/twin" --exe "$exe" --branch 53780 --step "4 a -" --step "21 - -"
& $py -B scripts/checkpoints.py "$root/twin" --exe "$exe" --branch 53780 --step "25 - -"
```

**阿斗对照。** 从 F53780 起，血赵云已经下井。普通孔明按 A 四帧后松开 21 帧，F53805 得分从 2,391,600 增至 2,991,600。同样 25 帧都松手时得分不变。两条命令分别恢复原快照，后一条不接在前一条的结尾。

**徐晃对照。** `win214` 的 F96527 已读到 95 连，画面仍显示 94 连。F96959 已读到 214 连，画面仍显示 213 连。预览 F96960 能看到 214 连。这两处画面恰好慢一帧，不把一帧当成所有招式和血条的固定延迟。

## 做一个可搜索的本地目录

把已验证的场景目录交给 [scene_index.py](../scripts/scene_index.py)。`--set` 可以写多次。输出为一个新的 HTML 文件，在本机浏览器里打开即可按路线、章节、道具和帧号查找。可预览原图、核对库存并复制 PowerShell 回放或分支命令。页面只显示选定快照的画面与状态，输入中间帧只改变复测起点。

```powershell
& $py -B scripts/scene_index.py "$root/场景复测.html" --exe "$exe" --set "魏线主线=$root/twin" --set "徐晃214连=$root/win214" --set "真吕布=$root/duel" --set "吴线城后=$root/wuend"
```

选中场景后可以收藏当前网址。例如上例的 `#2-F96960` 代表第二组里的 F96960。再次打开时会定位到该快照。手动输入的中间帧和临时试招不随书签保存。

只加入已经生成的目录。若没有配置游戏路径，建页时也给出 `--roms "$roms"`。页面中有本机路径，图片仍从各自目录读取。请勿发布生成的页面或快照。路径改变时重新生成页面，保持各组顺序以沿用书签。
