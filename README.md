# 三国战纪2 群雄争霸 · AI 实战技能

给能操作桌面的 AI 一份可执行的街机攻略。主线采用中国版 204、N 一般任务，支持分配 1～4P 的控制权、检查按键冲突、选隐藏武将、练连段和规划武器路线。附原版 Rev 100 / 106 的独立说明。

**[从 SKILL.md 开始](skills/play-kov2/SKILL.md)** · [孔明与血赵云实测](skills/play-kov2/references/duo-204.md) · [四人键位](skills/play-kov2/references/multiplayer.md) · [装备和道具怎么用](skills/play-kov2/references/usage.md) · [Boss 属性与实血](skills/play-kov2/references/elements.md) · [比较全队装备](skills/play-kov2/references/equipment.md) · [十八人指令](skills/play-kov2/references/hidden.md) · [武器分配](skills/play-kov2/references/weapons.md) · [神龙古水七处来源](skills/play-kov2/references/water.md)

**[用其他模型做 12 道实战决策题](skills/play-kov2/references/api.md)**　从仓库根目录运行 `python -B skills/play-kov2/scripts/api_test.py`。默认只预览。加 `--send` 才用 DeepSeek Flash 发送一次请求，也可切换服务商。做题不需要游戏、模拟器或额外的实测目录。实战环境就绪后，还能[让模型 API 在第一屏打几招](skills/play-kov2/references/api.md#让模型在本机打一小段)，每段都能与导出的按键核对。

**[让 Codex、Claude Code、Antigravity 或 GitHub Copilot CLI 直接玩](skills/play-kov2/references/local-agents.md)**　从仓库根目录运行 `python -B skills/play-kov2/scripts/play.py doctor`。可在本机新开 2～4 人练习，读局面、同时发各席按键、导出记录并从开机核对。实战用玩家自己准备的游戏和本机构建，无需额外模型密钥。

## 实战进度

**普通魏线已从开机复演到第六章结算，双人合计 134,085,300 分。** 徐晃战已实测 [214 连](skills/play-kov2/scripts/fbarr/RELAY214.md)，队分 378,995,000，[收徐晃并换回红缨梨花枪](skills/play-kov2/scripts/fbarr/WIN214.md)后达到 380,540,500。高分通关练习从另一条 113 连收将路线继续。吴线第五章的正门和城后都已打过，孙权战目前验证到首轮补伤。

本图只标中国版 204 N 的实测进度。绿色表示已完成图中目标，橙色表示只验证到写明的步骤，灰色表示待验证。不同分支取自同一开局的多次回放，不能把互斥路线的战利品算到同一局。

```mermaid
flowchart TD
    A["一至三章 · 孔明与血赵云<br/>夏侯惇、曹仁、救阿斗、收张郃"] --> B{"第四章 · 选船"}
    B -->|魏船| C["取七星灯、收牛金"]
    B -->|吴船| D["过甘宁、取赤峰剑"]
    C --> E{"第五章 · 赤壁徐晃"}
    E -->|抢时间| F["收徐晃、江陵道<br/>华容道过曹操"]
    E -->|挑战高连| T["牛金与血赵云 214 连<br/>收徐晃、分路 380,540,500 分"]
    E -->|冲分收将| G["八阵图接牛金 113 连<br/>血赵云接力、收徐晃"]
    G -->|北彝陵| H["许褚归降<br/>一张军令状补六将"]
    G -->|江陵道| I["救黄盖、取巫羽<br/>过曹操，入场 2.13 亿"]
    H --> U["挡刀得巫羽、过曹操<br/>一张牌补七将，入场 2.16 亿"]
    U --> V["孟优离象、八阵图接许褚<br/>七枚令共十五次、两人接甲"]
    V --> W["火焰洞 · 取木牛<br/>两人靠车各补一格气"]
    W --> X["沙摩柯 · 八阵图点 A<br/>许褚坐压接开山，9 连"]
    X --> R{"高分第六章 · 古墓分流"}
    I --> R
    R -->|入密室| S["木牛补给、双人机关、两次仙鹤<br/>已到古墓吕布，待同步终战"]
    R -->|绕开密室| J["待测 · 再战金牌与真吕布"]
    F --> K["第六章 · 孟优、油江<br/>古墓左慈、三熊"]
    K --> L["已通关 · 普通终战<br/>曹操、孙权归零并结算"]
    D --> M{"第五章 · 南郡"}
    M -->|正门| N["过周泰、取天罡劈水扇"]
    M -->|城后| O["过吕蒙、分令和神龙古水"]
    N --> P["已测孙权首轮 14 连<br/>待核击破和结算"]
    O --> Q["待核城后至孙权结算"]
    classDef done fill:#DCFCE7,stroke:#15803D,color:#123B26
    classDef partial fill:#FEF3C7,stroke:#B45309,color:#633409
    classDef pending fill:#F1F5F9,stroke:#64748B,color:#27364A
    classDef fork fill:#DBEAFE,stroke:#2563EB,color:#123467
    class A,C,D,F,G,H,I,K,L,N,O,T,U,V,W,X done
    class B,E,M,R fork
    class P,S partial
    class J,Q pending
```

| 想看哪条线 | 可直接复演的片段 |
|---|---|
| 普通通关 | [华容道](skills/play-kov2/scripts/fbarr/HUARONG.md) → [孟优](skills/play-kov2/scripts/fbarr/MENGYOU.md) → [油江](skills/play-kov2/scripts/fbarr/RAFT.md) → [古墓](skills/play-kov2/scripts/fbarr/TOMB.md) → [普通终战与结算](skills/play-kov2/scripts/fbarr/FINALE.md) |
| 高分与招降 | [穆德视频时间点](skills/play-kov2/references/mude.md) → [113 连](skills/play-kov2/scripts/fbarr/CORNER.md) → [收徐晃](skills/play-kov2/scripts/fbarr/RECRUIT.md)，再选 [北彝陵收许褚](skills/play-kov2/scripts/fbarr/NORTH.md) → [救程昱](skills/play-kov2/scripts/fbarr/GOLDEN.md) → [白牌补七将](skills/play-kov2/scripts/fbarr/SEVEN.md) → [八阵图接许褚](skills/play-kov2/scripts/fbarr/AXU.md) → [火焰洞木牛](skills/play-kov2/scripts/fbarr/WOOD.md) → [许褚 9 连](skills/play-kov2/scripts/fbarr/HAMMER.md) → [双人机关](skills/play-kov2/scripts/fbarr/GROTTO.md) → [仙鹤指路](skills/play-kov2/scripts/fbarr/SANCTUM.md)，或 [江陵道救黄盖](skills/play-kov2/scripts/fbarr/RESCUE.md) → [挡刀取巫羽](skills/play-kov2/scripts/fbarr/CHENG.md) → [曹操与六令](skills/play-kov2/scripts/fbarr/CAO.md) |
| 吴船与南郡 | [取赤峰剑](skills/play-kov2/scripts/fbarr/WU.md) → [正门取天罡劈水扇](skills/play-kov2/scripts/fbarr/ICE.md) → [孙权战 13 组补伤](skills/play-kov2/scripts/fbarr/SUN.md) → [子龙朱雀接大鹏展翅 14 连](skills/play-kov2/scripts/fbarr/PHOENIX.md)，另可走 [城后打吕蒙](skills/play-kov2/scripts/fbarr/LUMENG.md) |
| 其他分支 | [第三章江夏双人与三人对照](skills/play-kov2/scripts/fbarr/JIANGXIA.md) · [四人同按与加入](skills/play-kov2/scripts/fbarr/PARTY.md) · [神龙古水七处来源与实测范围](skills/play-kov2/references/water.md) |

按[模拟器说明](skills/play-kov2/scripts/fbarr/README.md)准备好自己的文件后，用 `python -B finale.py "$roms" --compare` 从开机校验普通通关路线。仅研究某个关卡时，点表中对应的链接查看定位帧和按键。

## 如何开始

1. 取得本仓库后，保留 [skills/play-kov2](skills/play-kov2) 的完整目录。支持 Skill 的工具可把这个文件夹放进自己的技能目录。Computer Use、Skydive 或 Gemini 等桌面工具也可以直接读其中的 `SKILL.md` 和相对链接。
2. **游戏、ROM、BIOS 和模拟器由读者自行准备。** 本仓库只提供攻略、控制前端源码、测试和按键记录。请使用自己有权使用的本地文件。需要了解开源模拟器时可查 [FBA-RR 的 GitHub 仓库](https://github.com/TASEmulators/fbarr) 或 [MAME 的 GitHub 仓库](https://github.com/mamedev/mame)。
3. 已有对局先保留。新局请在自己的模拟器里确认 `Knights of Valour 2: Nine Dragons`、`kov2nd` 和 `M204XX`。原版 `kov2` 或 `kov2106` 没有血赵云。其他地区请先核对[分区指令](skills/play-kov2/references/hidden.md)。
4. 先试一次按键，再让 AI 接手。桌面模型需要实际的窗口观察和按键能力。遇到只能短按的工具，长按组合可由真人完成。

可以直接交给 AI 这条双人任务。

> 先读 play-kov2 的 SKILL.md。你控制 1P 普通孔明和 2P 血赵云，其他席位留空。确认群雄争霸 204 的 N 模式和多人连段，先分别测试各自转向与普攻，再测两人同时攻击。第三章先争取红缨梨花枪，再走救少主拿五火神焰扇。没看到拾取证据就标记未确认。已有对局不要重置。

## 没装游戏也能先试

在仓库根目录用 Python 3.10 或更新版本运行以下命令。离线工具只用标准库，输出计划，不发送按键，也不会改游戏配置。

```text
python -B skills/play-kov2/scripts/kov2.py --offline --team 1:attack:right 2:attack:left
python -B skills/play-kov2/scripts/kov2.py --offline --region cn --unlock roster
python -B skills/play-kov2/scripts/team.py --team 孔明 血赵云 --want 红缨梨花枪 五火神焰扇
python -B skills/play-kov2/scripts/team.py --team 孔明 血赵云 --want 真吕布 许褚 --focus 刷分 --seal 1:牛金:1 1:张郃:0 2:曹仁:0 --space 1:0 2:2 --score 1:21229900 2:14310900
python -B skills/play-kov2/scripts/team.py --team 孔明 血赵云 黄忠 关羽 --gear 1:五火神焰扇:明光铠 2:红缨梨花枪:锁子甲 3:初始:无甲 4:初始:踏云天衣 --need 2:子龙朱雀 2:反伤 4:跳跃 --space 1:0 2:1 3:2 4:1 --ground 反刃甲 真方天画戟 --want 真方天画戟 天火双煞弓 张郃
python -B skills/play-kov2/scripts/team.py --team 孔明 血赵云 --want 牛金 徐晃 许褚 --focus 招降 --water-given --stock 1:神龙古水:0 2:神龙古水:1 --gauge 1:1 2:0
python -B skills/play-kov2/scripts/selftest.py
```

第一条预览两人同时攻击，应该同时包含 `j` 和 `z`，最后全部松开。要测键盘实际能否识别组合，在本地用浏览器打开[离线同按检测页](skills/play-kov2/assets/check-keys.html)。该页面只能显示浏览器收到的按键。

要读取已保存的 Nebula 键位，请使用 `--game-dir` 指向含 `nebula.exe` 的目录，或按[安装位置说明](skills/play-kov2/references/desktop.md#installation)设置环境变量。兼容中文和空格。技能内部命令以 `skills/play-kov2` 为工作目录。不要把游戏文件或个人配置复制到仓库。

## 用本地 API 练习

已有 Nebula 对局时先读[桌面操作](skills/play-kov2/references/desktop.md)。想让模型每几帧读取生命、坐标和背包，再同时控制四席，可以另开一个 [FBA-RR v007 练习实例](skills/play-kov2/scripts/fbarr/README.md)。需要自己准备上游源码和兼容的游戏文件。它可以[开窗观战](skills/play-kov2/scripts/fbarr/SPECTATE.md)或在后台运行，不会接管原来的窗口。判定依据和局限见 [204 工作 RAM](skills/play-kov2/references/ram-204.md)。

## 分项练习

以下分别是中国版 204 N 的练习记录，使用过分支回放。按键序列只能复现相应的开机设置和路线。

| 目标 | 实测与复核入口 |
|---|---|
| 选人和同按 | [孔明与血赵云](skills/play-kov2/references/duo-204.md)开出十八人，2P 普攻、跳跃与待机分开验证。[三人和四人](skills/play-kov2/scripts/fbarr/PARTY.md)各席独立输入。实体键盘仍需本人测漏键。 |
| 边打边分道具 | [两至四人接敌练习](skills/play-kov2/scripts/fbarr/COACH.md)每四帧按现场位置分工，以背包确认第一处火焰弹。 |
| 走位和连段 | [十八将开场对照](skills/play-kov2/scripts/fbarr/PRACTICE.md)共 54 组。[曹仁战接力](skills/play-kov2/references/scoring.md)比较猛龙出闸末段补 A、落雷术和八阵图接子龙朱雀。 |
| 背包与分装 | [首章与第二章回放](skills/play-kov2/scripts/fbarr/REPLAY.md)核对四次火焰弹投掷、首领和破闸。[三人转甲](skills/play-kov2/scripts/fbarr/BRONZE.md)演示选错装备栏会丢掉整叠物品。 |
| 第三章 | [取枪、救阿斗和井内四箱](skills/play-kov2/scripts/fbarr/LONGBAN.md)同局拿到红缨梨花枪、五火神焰扇、反刃甲。[张郃战](skills/play-kov2/scripts/fbarr/ZHANGHE.md)取得真方天画戟和张郃令。[孟获与赛马](skills/play-kov2/scripts/fbarr/MENGHUO.md)接到第四章。 |
| 第四章 | [魏船地下室](skills/play-kov2/scripts/fbarr/WEI.md)验证铁环、灯序、满包取物和左侧出口，附两次跳打的对照。[招降牛金](skills/play-kov2/scripts/fbarr/NIUJIN.md)实测两席轮换曹仁和张郃，保住七星灯。 |
| 第五章抢分 | [赤壁抢分](skills/play-kov2/scripts/fbarr/CHIBI.md)实测八阵图换牛金。血赵云绕到右边接应，43 连提高到 47 连，两席合计多 2,751,200 分。 |
| 第五章招降 | [留气抢收徐晃](skills/play-kov2/scripts/fbarr/XUHUANG.md)，孔明持牛金，血赵云收徐晃。另对照子龙朱雀还在打时插五火神焰扇下前 A 的时机，七连多打 33，八连多打 44。 |
| 降将取舍 | [十四种降将和特殊令的优先级](skills/play-kov2/references/allies.md)，按刷分、速杀、保命和后续招降分配。按实际席位记录剩余次数、空格和总分。 |

其他分支见[路线攻略](skills/play-kov2/references/routes.md)和[录像笔记](skills/play-kov2/references/video-study.md)。另见[各角色连招](skills/play-kov2/references/master.md)、[原版攻略](skills/play-kov2/references/classic-routes.md)和[可用接口](skills/play-kov2/references/observation.md)。
