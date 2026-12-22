# M204 的只读帧观测

[入口](../SKILL.md) · [信息来源](observation.md) · [探针](../scripts/mame_probe.lua)

只在玩家已有兼容的 MAME 环境并选择启用时使用。当前成果是核对 MAME 0.289 源码及离线 Lua 模拟测试，尚未在 MAME 中完成这款游戏的实测。Nebula 的双人记录单独保存，不能计入 MAME 验收。

## 快速启动

从技能目录运行。命令示例假设 `mame` 在命令搜索路径中，且已配置好玩家自行准备的游戏与 BIOS。

```sh
mame kov2p204 -verifyroms
mame kov2p204 -autoboot_delay 45 -autoboot_script scripts/mame_probe.lua
```

先看校验结果。缺少依赖或版本不符就保留现有环境，回到窗口观察。[MAME 驱动表](https://github.com/mamedev/mame/blob/mame0289/src/mame/igs/pgm.cpp#L5623-L5625)把 M204XX 登记为 `kov2p204`，`kov2p` 对应 M205XX。勿把 Nebula 的 `kov2nd` 改名代用。新环境也要先确认实际机位及按键。

[启动参数](https://docs.mamedev.org/commandline/commandline-all.html)中的 45 是示例延迟秒数，按目标场景调整。脚本每帧检查输入，每隔 6 次回调或按键变化时立即向控制台输出一条记录，最多观察 1,800 次回调。默认时长约 30 秒，游戏继续运行。要研究连招时序，在脚本副本中把 `STRIDE` 改成 1，先用短片段检查是否拖慢模拟速度。版本、端口或屏幕不符时看 `KOV2 probe disabled`。发生读取错误时看 `KOV2 probe stopped`。读档、复位或切换场景后重新校准。

脚本只读模拟器内部公开接口，不发按键、不连接网络、不写游戏内存，也不自行创建文件。无需扫描或挂接宿主进程。输出留在本地，只摘录必要的验证结论。

## 读一条记录

筛选以 `KOV2 {` 开头的行，去掉 `KOV2 ` 后按 JSON 解析。

| 字段 | 含义与限制 |
|---|---|
| `frame` | 模拟屏幕的帧号。按帧号差计时。PGM 这里的配置约为 59.19 Hz，不能把其他模拟器或视频的每秒帧数套进来。 |
| `keys` | 屏幕 1P、2P、3P、4P 依次对应 4 个字符串。小写 `u d l r` 为上、下、左、右，大写 `A B C D` 为四键，`S` 为开始，`K` 为投币。空串代表该席无输入。例 `["rA","","uB",""]` 表示 1P 右加攻击，3P 上加跳跃。 |
| `pixels` | 448×224 可视区内横纵各取四分之一、二分之一、四分之三处，共九个像素原值，逐行排列。可辅助判断切场，不能单凭这些点判断命中。 |
| `sprites` | 每项为 `[x,y,原始宽,原始高,调色板号,翻转位,图形索引]`，宽高以像素计，未套用缩放。取自传输前的绘图队列，可能领先显示画面。条目序号会变，一个人物可能占多个条目，阴影、枪尖和特效也可能各自占项。 |

[PGM 的端口与地址](https://github.com/mamedev/mame/blob/mame0289/src/mame/igs/pgm.cpp#L329-L421)显示 2P 的 A、B 是 `:P1P2` 中低电平有效的 `0x2000`、`0x4000`，D 和投币来自 `:Service`。脚本按[驱动的取数方式](https://github.com/mamedev/mame/blob/mame0289/src/mame/igs/pgm.cpp#L474-L531)读取主 CPU 程序空间的 `0x800000` 至 `0x8009FF`，上限 256 条，每条 10 字节。按 [IGS023 格式](https://github.com/mamedev/mame/blob/mame0289/src/mame/igs/igs023_video.cpp#L616-L673)还原有符号 X、Y，并在尺寸字的低 15 位为零时停止。这是[传输前的紧凑列表](https://github.com/mamedev/mame/blob/mame0289/src/mame/igs/igs023_video.cpp#L796-L810)，与芯片内部带填充的缓存步长不同。

## 孔明和血赵云的实测顺序

1. 先开机台 I/O Test，逐席短按 A、B、C、D，再同时按方向和 A。看端口记录和机台灯是否一致。进入游戏后再验证挥扇、出枪和起跳。分别记录这三层证据。
2. 固定镜头，孔明静止，血赵云单独左右移动、停步、上下换线，再交换。用不同步的移动排除背景与跟随特效。遇到滚屏、交叉遮挡或换武器，重新用画面确认身份。候选不唯一时报告未知。
3. 用同一名角色分别做空挥、命中、挨打、用物，让队友停手。把按键变化、图形变化、屏幕命中反馈按帧对齐。两次以上重复出现相同变化后，才将其列为待验证的招式特征。九个采样点、某个图形索引或 HIT 数都无法单独证明招式及判定框。
4. 到密室前复核机位，非拾取者退开。以拾取前后的地面物品、物品栏或武器外观、装备后攻击动作交叉验证。不要把按下 A 直接记成拿到了隐藏武器。

[帧回调](https://docs.mamedev.org/luascript/ref-common.html)、[输入端口](https://docs.mamedev.org/luascript/ref-input.html)、[地址空间](https://docs.mamedev.org/luascript/ref-mem.html)和[屏幕 API](https://docs.mamedev.org/luascript/ref-devices.html)可分别核对。需要整帧时可单独评估 `screen:pixels()` 的开销、字节序和调色板格式。这个探针只读九个点。

## 其他运行环境

- [FBNeo 的 PGM 驱动](https://github.com/libretro/FBNeo/blob/master/src/burn/drv/pgm/pgm_run.cpp)登记了 128 KiB 的 `68K RAM`。[libretro 接口](https://github.com/libretro/FBNeo/blob/master/src/burner/libretro/retro_memory.cpp)把它暴露为 `RETRO_MEMORY_SYSTEM_RAM`。自建前端需先检查返回值、长度和字节序。核心缓冲区从偏移 0 起算，不能把主 CPU 总线地址直接当偏移。
- [RetroArch AI Service](https://docs.libretro.com/guides/ai-service/)将游戏画面交给指定服务处理。启用前核实端点与数据去向。它没有定义本作的位置或动作字段。
- [BizHawk 外部工具](https://github.com/TASEmulators/BizHawk#external-tools)和其 [MAME 内存域](https://github.com/TASEmulators/BizHawk/blob/master/src/BizHawk.Emulation.Cores/Arcades/MAME/MAME.MemoryDomains.cs)可用于另建本地观测器，仍须核验内核、游戏版本和实际内存域。
- [ALE](https://ale.farama.org/) 的视觉与 RAM 双观测思路和 [retro-rl](https://github.com/mikipacman/retro-rl) 的分阶段训练可借鉴。先练单人移动、命中和拾取，再练双人配合。两项目都不能直接提供这款 PGM 游戏的角色状态。
