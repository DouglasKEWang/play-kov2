# 用 FBA-RR v007 按帧观察群雄争霸

[技能入口](../SKILL.md) · [只读探针](../scripts/fbarr_probe.lua) · [离线存档对照](nebula-probe.md)

仅适用于 Windows 上的 [FBA-RR v007](https://code.google.com/archive/p/fbarr/downloads) 和该版名为 `kov2p`、标题含 `VM204XX` 的游戏。请使用自己有权运行的游戏文件。[此版驱动](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/burn/drivers/pgm/d_pgm.cpp#L2065-L2123) 支持四席，也注明了芯片数据警告。碰到启动失败、卡死或状态矛盾请停止，保留原文件。其他版本即使短名相同也要另行核对。

## 玩家手动加载

1. 在本机离线打开游戏，确认版本。先结束其他脚本。v007 的 [Lua 载入器](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/burner/luaengine.cpp#L3838-L3906) 打开新脚本时会结束旧脚本。要与控制器共用，按下节载入模块。
2. 选择 [Game → Lua Scripting... → New Lua Script Window...](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/burner/win32/app.rc#L867-L898)。点 **Browse...** 选 `fbarr_probe.lua`，或把无引号的本机绝对路径粘到 **Script File**。建议用短的英文目录。点 **Run**，在 **Output Console** 查看结果。该框只显示输出。结束时点 **Stop**。[窗口定义](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/burner/win32/app.rc#L778-L792) 和 [运行按钮](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/burner/win32/luaconsole.cpp#L231-L241) 可供核对。
3. 恢复游戏运行。默认从下一个模拟帧开始，每 60 帧打印一行，共 60 次，随后解除回调。只读脚本不发按键、不强推帧、不改游戏内存、不读进程，也不保存文件。模拟器暂停时没有新帧。

输出示例来自合成测试，显示两个按键同时被检测到。

```text
F7 N6 P1 65600@-8,-2 L2 G0 H0x022Cx3 [022Cx3] P2 397876@27,81 L1 G1 H?x? [022Ax3] P1 Left+P2 Button 1
```

| 标记 | 含义 |
|---|---|
| F / N | 模拟帧号和绘图队列精灵数。重开或读档后需重新对齐帧号。 |
| P1 / P2 | 机位。分数后为主图块左上角 X、Y，允许负值。人物闪烁、过场或描述符有重复时省略该席。 |
| L / G | 含当前角色的生命候选与 HUD 已蓄满的气格。头像旁通常只显示备用命。正在蓄的部分没有计入。 |
| H / 方括号 | HUD 物品编号和数量、普通物品栏候选。只有 HUD 图标和数量与栏位吻合才报告当前编号。物品名称、隐藏武器持有状态仍须看画面。 |
| `?` | 缺乏唯一匹配或字形尚未校准。已核对数字只有 0、1、3。 |

## 在同一个 Lua 脚本里采样

把模块和调用脚本放同一目录，仅运行调用脚本。模块模式不注册回调，不自动输出。已有逐帧循环时，把采样放在每次模拟完成后，按需读取，控制台输出请限频。

```lua
local p = assert(loadfile("fbarr_probe.lua"))("module")
local s, why = p.sample()
if not s then
    print(why)
elseif s.players[1] and s.players[2] then
    print(p.format(s))
end
```

- `s.frame` 为 [emu.framecount()](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/burner/luaengine.cpp#L1630-L1636)。`s.players[1]` 至 `[4]` 可能有空缺。固定遍历 1 到 4，勿用 `#s.players` 推断人数。
- 每席含 `score`、`body.x/y/w/h`、`sprite_index`、`lives_with_current`、`gauge_full`、`hud_item_count`、`hud_item_id` 和 `item_candidates`。每个候选含 `slot`、`id`（例如 `"0x022A"`）、`count`。未知值为 `nil`。
- `s.keys` 仅保留 [joypad.get()](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/burner/luaengine.cpp#L1281-L1322) 返回的四席布尔键，名称见 [PGM 键表](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/burn/drivers/pgm/d_pgm.cpp#L44-L86)。例如 `s.keys["P1 Left"]` 和 `s.keys["P2 Button 1"]`。这是模拟器收到的输入，无法证明人物确已出招。
- 独立观察使用 [emu.registerafter](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/burner/luaengine.cpp#L674-L681)。[主循环](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/burner/win32/run.cpp#L96-L150) 先处理输入、模拟一帧，再恢复等待 `emu.frameadvance()` 的脚本，最后运行帧后回调。单个控制器要同时提交两人操作时，每帧从完整的 `joypad.get()` 表开始，保留原有数字字段，修改两席的布尔键后只提交一次，松开用 `false`。避免拿 `s.keys` 回写。[每次提交都会清空旧表](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/burner/luaengine.cpp#L1345-L1385)，[非布尔字段也会被应用](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/burner/luaengine.cpp#L4047-L4066)。

## 需要对照画面时

仅做状态采样时无需更改显示设置。另需读取游戏画面时，建议在独立测试副本确认 [Video → Select blitter → Basic (DirectDraw 7)](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/burner/win32/app.rc#L931-L939)。[该路径](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/interface/win32/vid_ddraw.cpp#L929-L945) 在画面缓冲区解锁前调用 Lua。[SoftFX](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/interface/win32/vid_ddrawfx.cpp#L382-L409) 只有部分路径会调用，Enhanced 或 Experimental 不保证逐帧触发。

v007 另有 [gui.register](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/burner/luaengine.cpp#L2936-L2956) 绘制回调。只在自己的绘制回调内可用 [gui.getpixel(x, y)](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/burner/luaengine.cpp#L2342-L2390) 取得三个 RGB 分量，先确认坐标在当前游戏画面内。整帧 [gui.gdscreenshot()](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/burner/luaengine.cpp#L2426-L2515) 返回二进制字符串，前 11 字节为 GD 头，后面每像素 4 字节，依次为 0、红、绿、蓝。448×224 一帧约 392 KiB。整帧只在确有需要时读取，无需把图像输出到控制台。跳帧时，模拟帧和实际绘制次数可能不同。探针默认不注册绘制回调，也不抓图。

## 校准步骤

1. 先看两席 HUD 分数，控制一人横移再换人，逐一确认机位。分数跨越 65,535 时复核高低字。主图块位置只适合辅助判断左右关系，需要结合滚屏、动作和角色脚点判断距离。
2. 队友保持不动，观察一席气格从 0 到 1、消耗物品前后数量变化。未知图标和数字先留空。要补录时，对照同机位同一帧的图块和 HUD，多次确认后再修改探针的 `digits` 或 `icons` 表并添加回归样本。切勿据单次相邻编号猜测。
3. 地址只取 [PGM 普通工作 RAM](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/burn/drivers/pgm/pgm_run.cpp#L701-L713)。以 `0x800000` 为基点，`n = 机位 - 1`。[memory.readword](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/burner/luaengine.cpp#L945-L970) 默认按 [68000 逻辑字节顺序](https://github.com/TASEmulators/fbarr/blob/b679678de6b9f6548c46862d4c74ba4fb7cc1fdf/fbarr/src/burn/cheat.cpp#L555-L581) 读取。分数从 `0x13DDE + 0x406*n` 起，高字在前。生命候选取 `0x13DD8 + 0x406*n` 处字的低字节。道具从 `0x114D4 + 0x12E*n` 起，共 8 格，每格两个字，首字为编号，次字的**高字节**为数量。不要把存档中每字节对的文件顺序直接套入 Lua。
4. 这些候选偏移源于 Nebula M204 的五份 1P、3P 本机存档。用 Lua 5.1 模拟逻辑读字，逐席对照分数、主图块、生命、气格、HUD 物品和库存均与离线解析一致。此项检验只验证解析逻辑。FBA 上的新机位需独立实机确认。

离线合成测试可在项目根目录运行 `lua5.1 scripts/test_fbarr_probe.lua`，无需游戏文件。
