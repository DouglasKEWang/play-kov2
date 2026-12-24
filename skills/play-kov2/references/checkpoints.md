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

## 从自己的对局建库

1. 按[构建说明](../scripts/fbarr/README.md#构建本地程序)把当前版前端编到**新目录**。`build.json` 的 `features` 需要含 `practice-state-v1`。保留原来的可执行文件和构建标记供旧快照使用。
2. 先正常运行实时双打，建议打开 `--review`。等日志写完，选定 `$run` 为含 `inputs.csv`、`checks.csv` 的对局目录。用 `review.md` 找到出手前、结果确认和风险发生前的帧。`$folder` 应是技能与代码仓库之外尚不存在的新目录。
3. 在另一台本地实例复现原输入。每个 `--point` 是帧号和名称。工具自动关闭采集实例，另起进程逐个验证。不会在原局播放时为了保存而停帧。

```powershell
& $py -B scripts/checkpoints.py "$folder" --exe "$exe" --capture "$run" --point "1856=模式页" --point "2234=双人选人" --point "22147=破洞站位" --point "22224=第一次起跳"
```

**边界。** 当前覆盖 Windows、中国版 204、双人实时输入记录，最多 360000 帧。采集过程核对从 F1856 开始的画面校验点。恢复时先重放原局的八帧以稳定调色板，核对目标帧的画面、章节、场景、人物与背包，验证时再按原操作前进最多 45 帧。日志不足 45 帧就核对到末帧。遇到版本、校验值或背包不符就停止，保留失败记录，改用原始日志另建新目录。

`.kovsave` 用 Windows 用户数据保护机制封装，绑定保存时的前端可执行文件。只在原本机用户下使用。不要把游戏、BIOS、快照、截图或个人日志上传到仓库，也不要加载别人提供的存档。技能更新不会替换这些本地资料。
