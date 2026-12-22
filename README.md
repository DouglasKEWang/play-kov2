# 三国战纪2 群雄争霸 · AI 实战技能

给能操作桌面的 AI 一份可执行的街机攻略。主线采用中国版 204、N 一般任务，支持分配 1～4P 的控制权、检查按键冲突、选隐藏武将、练连段和规划武器路线。附原版 Rev 100 / 106 的独立说明。

**[从 SKILL.md 开始](skills/play-kov2/SKILL.md)** · [孔明与血赵云实测](skills/play-kov2/references/duo-204.md) · [四人键位](skills/play-kov2/references/multiplayer.md) · [十八人指令](skills/play-kov2/references/hidden.md) · [武器分配](skills/play-kov2/references/weapons.md)

## 如何开始

1. 下载本仓库，保留 [skills/play-kov2](skills/play-kov2) 的完整目录。支持 Skill 的工具可把这个文件夹放进自己的技能目录。Computer Use、Skydive 或 Gemini 等桌面工具也可以直接读其中的 `SKILL.md` 和相对链接。
2. **游戏与模拟器由读者自行下载和安装。** 使用自己有权使用的版本。测试者提供的[第三方来源页面](https://www.pcsoft.com.cn/yx/30220473.html)仅供辨认，页面当前内容和下载文件未核验。项目不提供 ROM、模拟器、存档、录像或自动下载功能。
3. 已有对局先保留。新局请在自己的模拟器里确认 `Knights of Valour 2: Nine Dragons`、`kov2nd` 和 `M204XX`。原版 `kov2` 或 `kov2106` 没有血赵云。其他地区请先核对[分区指令](skills/play-kov2/references/hidden.md)。
4. 先试一次按键，再让 AI 接手。桌面模型需要实际的窗口观察和按键能力。遇到只能短按的工具，长按组合可由真人完成。

可以直接交给 AI 的双人任务：

> 先读 play-kov2 的 SKILL.md。你控制 1P 普通孔明和 2P 血赵云，其他席位留空。确认群雄争霸 204 的 N 模式和多人连段，先分别测试各自转向与普攻，再测两人同时攻击。第三章先争取红缨梨花枪，再走救少主拿五火神焰扇。没看到拾取证据就标记未确认。已有对局不要重置。

## 没装游戏也能先试

在仓库根目录执行。Python 3.9 以上，仅用标准库。工具会输出计划，不发送按键，也不会改游戏配置。

```text
python -B skills/play-kov2/scripts/kov2.py --offline --team 1:attack:right 2:attack:left
python -B skills/play-kov2/scripts/kov2.py --offline --region cn --unlock roster
python -B skills/play-kov2/scripts/team.py --team 孔明 血赵云 --want 红缨梨花枪 五火神焰扇
python -B skills/play-kov2/scripts/selftest.py
```

第一条预览两人同时攻击，应该同时包含 `j` 和 `z`，最后全部松开。要测键盘实际能否识别组合，下载后用浏览器打开[离线同按检测页](skills/play-kov2/assets/check-keys.html)。该页面只能显示浏览器收到的按键。

要读取已保存的 Nebula 键位，请使用 `--game-dir` 指向含 `nebula.exe` 的目录，或按[安装位置说明](skills/play-kov2/references/desktop.md#installation)设置环境变量。兼容中文和空格。技能内部命令以 `skills/play-kov2` 为工作目录。不要把游戏文件或个人配置复制到仓库。

## 实测范围

| 已核对 | 还需要更多实战 |
|---|---|
| N 模式由 14 人变成 18 人，1P 黄字孔明、2P 青蓝字红衣赵云同场 | 2P 普攻和梨花刺的稳定输入，两人接力长连段 |
| 两席移动，孔明得分，2P 使用道具后出现 4 HIT | 第三章两件武器实际入手，四人同屏和六章通关 |

按键脚本的测试结果与实机战绩分开记录。还可以查[角色连招](skills/play-kov2/references/master.md)、[六章分路](skills/play-kov2/references/routes.md)、[原版攻略](skills/play-kov2/references/classic-routes.md)和[游戏信息读取方式](skills/play-kov2/references/observation.md)。
