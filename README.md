# 三国战纪2 群雄争霸 · AI 实战技能

给能操作桌面的 AI 一份可执行的街机攻略。主线采用中国版 204、N 一般任务，支持分配 1～4P 的控制权、检查按键冲突、选隐藏武将、练连段和规划武器路线。附原版 Rev 100 / 106 的独立说明。

目前的实时操作由本地规则控制。让模型直接观察战况、选择操作，是[下一阶段的研究目标](#实时-ai-玩家的现状与目标)。

**单人一币进度**　N 一般任务 18/18，R 专家排名 18/18。每名武将在两种模式下都从选人开始、一币两命，另开一局复验。36 组对照的按键摘要和结算相同。普通孙权、霸孙权都保留长槊，专家结算分别剩 4 血和 68 血。查看[逐人路线、最后手持与分数](skills/play-kov2/references/one-credit.md#两次独立开局核对)。

**C 武将对战**　18 名角色各完成单首领和双首领两套固定顺序，均为单人一币一命。36 局打完 288 组手选战，覆盖全部 20 位手选首领，另打 11 场加赛。每局在另一系统从标题重新投币，Windows 和 Linux 的按键摘要、实血、补给和个人榜均相符。看[逐人战绩](skills/play-kov2/references/arena/index.md)、[按对手查打法](skills/play-kov2/references/arena/opponents.md)或[直接开局](#c-武将对战)。

**补给实收**　一般任务共捡 42 瓶神龙古水，喝掉 40 瓶。专家排名捡 37 瓶，喝掉 33 瓶。单人路线都把水留给自己。每局只统计一次，详见[入包、补气与余量记录](skills/play-kov2/assets/solo-results.json)。这些成绩只代表实测的机台、选人和路线。

**取剑和追击**　[普通孔明与智孔明进左舱取赤峰剑](skills/play-kov2/references/routes.md)要按箱盖大小分组。普通庞统持巫刀对牛金的[雷震子、二郎神追击对照](skills/play-kov2/references/pangtong.md#普通庞统持巫刀对牛金)记录了每组扣血和得分。

**双打与对战**　普通孔明和血赵云[各一币两命打到张郃复战](#n-一般任务--普通孔明与血赵云各一币两命)，合计 **9,945,600 分**。已接入 1～4P 道具和跳跃防守。真吕布横戟蓄力可用 [↓+B 下跪避石](skills/play-kov2/references/challenge-extra.md#真吕布)。

**双打怎样分配连击**　[八阵图、龙炮与降将的得分实测](skills/play-kov2/references/bagua.md)比较了两席各自增分、首领失血、己方损伤与气格消耗，也列出右边界何时该收手。

| 想查什么 | 直接进入 |
|---|---|
| 一人打八组，单首领或双首领 | [启动步骤和验收](skills/play-kov2/references/arena.md) · [角色成绩](skills/play-kov2/references/arena/index.md) · [按首领查](skills/play-kov2/references/arena/opponents.md) |
| C 武将对战，查血量、冰火雷爆、掉落、招式与实收 | [20 位手选首领和 3 位加赛首领](skills/play-kov2/references/challenge-bosses.md) · [可玩十八将初始装备与属性](skills/play-kov2/references/challenge-players.md) |
| 看招名、按键、首领起手和应对 | [离线武将档案](skills/play-kov2/references/challenge.html) · [十八将招式](skills/play-kov2/references/hero-moves.md) · [首领动作](skills/play-kov2/references/boss-moves.md) |
| 招降后怎么操作，令旗（战旗）在哪捡 | [十二名降将按键表](skills/play-kov2/references/combos-allies.md#十二名降将出招速查) · [虎符与令旗（战旗）](skills/play-kov2/references/tokens.md) |
| 基础道具给谁，铁莲花什么时候能清场 | [操作与留用顺序](skills/play-kov2/references/item-use.md) · [文官、武将的弹道与十八人实投](skills/play-kov2/references/item-trials.md) |
| 不穿踏云天衣能否三段跳，什么时候换线 | [五人三段跳、十八人跳跃高度与落地受伤对照](skills/play-kov2/references/jumping.md) |
| 自选一至四席练习，或试一次单人一币两命 | [开局方法与验证样本](skills/play-kov2/references/spar.md) · [九部通关录像和普通武将、反将实测](skills/play-kov2/references/nine-r.md) |
| 敌人起跳、贴身夹击、用气或追击 | [逐席避红标](skills/play-kov2/references/cao-ren.md) · [A+B 脱围要花多少血](skills/play-kov2/references/breakout.md) · [十八将的方向 B 招](skills/play-kov2/references/b-specials.md) |
| 看目前打到哪、哪些是分段复测 | [实战进度](#实战进度) · [路线图](#路线图) |

## 四种模式怎样输入密令

中国版 204 已从选人页实测 **4 种模式 × 1～4 人**。先由 1P 在绿色页按住 B+D，点 ← ← C C → 后全松。蓝色页先不开打，1P 为全队按 **普通庞统 → 莽张飞 → 普通马超** 的顺序，每处 B+C+D 同时按下再全松，重复六次。**倒计时重置到 9 即成功。** 最后才确认各席武将。

| 模式 | 1～4 人实测 | 选人决策 |
|---|---|---|
| E 简单任务 | 九人页没有莽张飞，另两处倒计时均未重置 | 跳过这三条密令 |
| N 一般任务 | 四种人数均为三次 7 → 9 | 令旗、虎符、真方天画戟全开 |
| R 专家排名 | 四种人数均为三次 7 → 9 | 同上 |
| C 武将对战 | 四种人数均为三次 7 → 9 | 同上 |

共确认 36 次重置。四人局普通张飞被占时，从普通庞统**先上再左**到莽张飞。[选人策略与检查命令](skills/play-kov2/references/hidden.md)列出了各人数的光标路线。只测选人时无需进关验证物品掉落。

## 实时双打

想看一局连贯的双人实战，可让本机助手读[实时双打指南](skills/play-kov2/references/realtime.md)。先在技能目录运行 `python -B scripts/live.py --check`。新版前端和媒体环境就绪后，明确要开新局才加 `--start`。默认是普通孔明和血赵云。另有普通貂蝉和普通庞统的选人、招降、密室与换装回归练习。

想在大屏上看清像素和血条，开局时用 `python -B scripts/live.py --start --scale auto`。在 1920×1080 主屏上，448×224 的游戏画面会按原比例放大到 1792×896。也可用 `--scale 4` 固定为 4 倍，省略参数保持 2 倍。**按 F2 切换原像素与平滑轮廓**，也可以先按空格暂停，再对比同一帧。加 `--smooth` 可从开局启用平滑。详见[窗口尺寸与清晰度](skills/play-kov2/references/realtime.md#放大画面)。

**四个席位分别选招。** 血赵云近身逐击确认，按浮空和站位接飞天或大鹏展翅，倒地看距离试梨花刺。普通庞统近身先看三刀能否命中，中距离再试指地成钢。只发出方向和 A 不算打中。目标换边、离屏或队友改变落点后重新判断。[连段实测](skills/play-kov2/references/spar.md)列出追分和伤害的对照。

> 用 play-kov2 在中国版 204 N 一般任务新开一局实时双打，保留原局。1P 普通孔明，2P 血赵云。先读 SKILL.md、references/hidden.md 和 references/realtime.md 并预检。使用带原声的窗口，沿用本机记录开关。只读机台状态，只发机台按键。每席一币两命，不补币、不续关、不读档。先核对三条选人密令。第一章核对神龙古水、四处火药和劝降。第二章用 --xinye auto，查两本书、未点火时沿街走、出城清兵、曹仁入场避让、破闸前后体力和将军印（曹仁）。记录曹仁红标、接力距离和两席耗气。近身开八阵图后看血赵云是否点 A 弹飞再接子龙朱雀。中距猛龙出闸要等连击确认，普通孔明才接落雷术。第三章进场先给血赵云留武器格，检查停止卷屏后回中场、救老人、开右下木箱、换红缨梨花枪和丢初始长枪。核对老人答谢和民兵策入包。检查进井、阿斗得分、四个箱子和实际入包，另记张郃战用气、近身格挡及 A+B 代价。打到两人退场或结算，报告最后场景、各自得分、每次失命和未验证项。复测分支单独汇报。

想看普通貂蝉和普通庞统双打，可把下面这段发给本机助手。

> 请用 play-kov2 在中国版 204 N 新开双人练习，保留原局。按实时双打指南预检，通过后开带声音的窗口。两步都加 `--team 普通貂蝉 普通庞统 --xinye auto`。1P 先依次检查令旗、虎符、真方天画戟的开启条件。核对神龙古水、四处起火前的夏侯惇体力和两票劝降。第二章走屋顶，检查三次落地、龙头、中央大箱、流马、双武器在手、旧件离包和薤叶芸香。到新野出口停止。按本局终端输出的 `regression` 列出结果、终点实血和未确认项。若本局开启了保存，再核对本局 `summary.json` 和复盘报告。

已有本地练习库时可直接说「请读 play-kov2 的[场景复测说明](skills/play-kov2/references/checkpoints.md)，列出本机快照，找普通貂蝉第一次起跳前的帧。先验证快照，再从同一帧比较点 B 和不跳，不动原局。」

默认 `--xinye auto` 按武器目标选路。`--xinye armory` 强制不点火，`--xinye roof` 尝试点火，确认街道着火后才尝试上屋顶。投币和选人按固定步骤进行，之后由本地规则读机台状态并决定两席的下一帧按键。无需在线模型逐帧操作。

空格暂停，M 静音，方向键上下调本窗口音量，Esc 结束。开局后每帧都能根据新状态改按键。以下的三段练习可用来单独检查模型按键与复演。

### 本机记录开关

**新安装默认不保存对局。** 关闭时只在终端显示结算，不创建日志、截图或快照。预检的 `recording` 显示本次设置。下列命令在技能目录运行，仅修改当前用户的偏好，不启动游戏。

| 目的 | 命令 |
|---|---|
| 以后默认保存按键、事件和中文复盘 | `python -B scripts/live.py --set-recording on` |
| 以后默认关闭，保留历史记录 | `python -B scripts/live.py --set-recording off` |

`live.py` 临时改一局时加 `--review` 开启，或加 `--no-record` 关闭。`spar.py` 不读这个开关，默认不写记录，明确需要保存这局才加 `--review`。即使开启日志也不会自动保存画面、音频或模拟器快照。详见[日志与验收](skills/play-kov2/references/realtime.md#日志与验收)。

## 实时 AI 玩家的现状与目标

**以下是设计提案，尚未开发。第一个目标是让模型在全新开局中自主打完第一场战斗。** 暂不追求整场通关。游戏要持续运行，模型需要根据刚看到的敌人位置和动作决定下一步。验收时不使用预设通关序列或历史回放。

### 目前的限制

| 方案 | 现有能力与限制 |
|---|---|
| Codex 配合 Skill | 能查攻略、分析战况和调用工具。逐次推理与工具往返会增加延迟，难以在短暂的格挡窗口内反应。 |
| 本地规则控制器 | 能逐帧读取机台状态并快速出招。攻击目标、走位和路线由程序选择，现有通关或回归成绩无法证明模型能自主作战。 |
| Skydive | 可作为低延迟交互的候选环境。当前项目还没有验证如何在其中直接加载现有 Codex Skill。 |

### 拟议的观察与操作循环

游戏持续输出画面 → 低延迟视觉模型结合 Skill 知识判断战况 → 模型选择短动作 → 轻量执行器发送按键 → 模型观察最新画面并重新判断。

**模型决定做什么，程序负责把动作变成按键。** 也可以把模拟器的只读状态 API 作为独立的观测方案，单独报告与视觉方案的差异。

- 保留角色招式、敌人特点、装备取舍、隐藏物件和关卡机制。把获取当前画面、按下或松开按键、执行短连招封装成基础操作。
- 在自主模式中移除自动选敌、走位和选路逻辑。模型可以选择左移、攻击、格挡或闪避，也可以随时打断连招并改发新动作。
- 游戏、模型推理和按键执行异步运行。每条指令都有有效期，到期就松键。丢弃迟到的旧指令，等待模型时游戏继续运行。
- 记录画面出现、模型返回和机台接受按键的时间。端到端延迟先以 **200–300 毫秒** 为实验目标，实际表现以测量为准。若反应太慢，优先评估更低延迟的模型或本地视觉策略模型，避免用新增的硬编码战术代替模型判断。

### 第一场战斗怎样验收

| 验收项 | 检查方法 |
|---|---|
| 自主性 | 从第一批敌人出现到清场，逐次对照观测、模型选择和实际按键。注明投币与选人由谁完成，检查是否有规则接管战斗。 |
| 实时性 | 对照机台帧号和时间戳，确认推理期间游戏仍在推进。报告从画面出现到按键生效的延迟中位数、P95 和指令超时次数。 |
| 泛化能力 | 更换武将、敌人位置或开局条件，检查模型能否根据新局面调整操作。 |
| Skill 的作用 | 固定模型、观测方式、操作接口和可比的开局条件，分别加载和不加载攻略知识，多次实战比较。 |
| 战斗结果 | 每组记录试验局数、受伤次数、得分和首战清场率。扩展到完整关卡后再统计通关率。 |

## 给 AI 的启动提示词

### 复测一币通关

```text
用本机现有的 play-kov2，读 SKILL.md 和 references/one-credit.md。
进技能目录，运行 python -B scripts/spar.py --check --team 普通孔明 --mode N --mission。
预检通过后把 --check 改为 --start 开一局。保留其他窗口，不续币、不读档。
报告实际分路、换到手的武器、最后一战、剩余命数、体力和结算总分。
如果没到结算，告诉我停在哪里。不要把分段练习算成通关。
```

把普通孔明换成想看的角色，专家排名用 `--mode R`。默认有画面和声音。仅核对结果可加 `--headless`。

### 第一次练习双打

把下面整段复制给能运行本机终端的 AI，例如 Codex、Claude Code 或 GitHub Copilot CLI。首次练习只打三段，方便核对结果。[跳到实战进度](#实战进度)

实战需要 Windows、Python 3.10 以上和玩家自行准备的[游戏、BIOS 与本机程序](skills/play-kov2/references/local-agents.md#第一次检查)。只有 Python 也能做 12 道离线决策题。

```text
请直接运行 play-kov2，带我试一局《三国战纪2 群雄争霸》中国版 204 的 N 一般任务。
你控制 1P 普通孔明和 2P 血赵云，目标是首屏两人无伤并得分。

1. 优先使用工作区的 skills/play-kov2 或已安装的 play-kov2。
   如果都没有，把 https://github.com/DouglasKEWang/play-kov2.git 克隆到新目录。
   进入含 SKILL.md 的技能目录，读 SKILL.md 和 references/local-agents.md。
   后面的命令都在这个目录运行。
2. 运行 python -B scripts/play.py doctor。仅在 ready 为 true 时运行
   python -B scripts/play.py open --players 2，新开独立练习，保留我原来的对局。
3. 核对模式和两名角色，记住 session。沿用这局，按指南的「三段双人练习」发按键。
   每次 step 都用最新 frame 填 --at，同时提交两席动作。每段核对血量和得分。
   有人受伤、角色不符或状态不清就停手。只读状态，只发街机按键，
   禁止修改游戏内存、存档或程序，禁止使用作弊工具。
4. 用 export 把按键记录保存到技能目录外的新文件。只关闭你开的练习，
   再用 verify 从开机复演。用中文报告 skill_version、两人各自增分和失血、
   复演通过的段数及记录位置。不要把预期结果当作实测。

如果无法开局，说明具体原因，跳过实战步骤。能运行 Python 时，改用
python -B scripts/api_test.py --show-prompt 独立答题，
再用 python -B scripts/api_test.py --grade - 从标准输入提交答案 JSON。
报告离线答题得分和错题。不要下载游戏或模拟器，也不要调用付费模型接口。
```

想看操作画面，可在提示词中给 `open --players 2` 追加 `--watch`。第一次练习用[固定按键](skills/play-kov2/references/local-agents.md#三段双人练习)核对环境。想测试 AI 自己的打法，可把第 3 步的固定练习改成「每段先用 `look` 读局面，自行决定两席动作，最多三段」。

## 实战进度

### 实时操作与新打法

- [血赵云和普通庞统的连段](skills/play-kov2/references/spar.md#同起点对照)适用 1～4P。血赵云近身先核对命中，再接飞天或大鹏展翅。普通庞统收刀后按敌人新位置追击。改成单人、两至四人练习时，选人和每席防守分开处理。
- [铁莲花清场与转交](skills/play-kov2/references/item-use.md)按实际使用者判断。文官六路，武将八路。烟雾弹和火焰弹在水中会扣库存而失效。查[按脚点识别水域](skills/play-kov2/references/item-trials.md#水里先停用烟雾弹和火焰弹)或逐人查看下方的档案。
- [空甲三段跳](skills/play-kov2/references/jumping.md)已核对普通貂蝉、伪貂蝉、普通马超、锦马超、血赵云。普通赵云只确认单跳。实测躲刀时，有的局面直接换线就能无伤，也有要先跳开再换线的局面。
- [1～4P 实时投掷、选物和连续起跳](skills/play-kov2/references/live-tactics.md)按席位核对背包、脚线、威胁与落点。20 段道具复测中，14 次实扣、4 次保留、2 次交接未误投。10 组跳跃防守对照有 3 组减伤、7 组末血相同。四席混合控制另有 28 段，未托管席位的按键均保持原样。

### 早期对照 · R 专家排名十八将一币两命

[九部录像的分集时间点和本机逐将结果](skills/play-kov2/references/nine-r.md)包含两轮共 36 局。每局从选人开始，核对三条密令，打到两条命用尽。录像演示的是高手通关。下表只统计本机单人结果。

| 轮次 | 普通武将进新野 | 反将进新野 | 拿到神龙古水 | 拿到夏侯惇令 | 单局最高分 |
|---|---:|---:|---:|---:|---|
| 第一轮 | 8/9 | 5/9 | 9/18 | 3/18 | 血赵云 2,367,000，22 HIT |
| 第二轮 | 8/9 | 6/9 | 9/18 | 9/18 | 血赵云 2,362,300，22 HIT |

普通貂蝉和伪貂蝉第二轮都带令进入新野，普通关羽这次止步夏侯惇。两轮均未到曹仁。一次尝试不能用来给武将排强弱。

**追加两局独立复查，不改上表。** 普通关羽补上第四处火药后拿到夏侯惇令，进入第二章，得 1,177,200 分。普通马超只用一次 A+B 脱围，得 1,437,000 分，与第二轮相同，最后一条命却早 198 帧用尽。

### C 武将对战

**一人打完整挑战。** 先看[单人操作和两套出场顺序](skills/play-kov2/references/arena.md)。单首领每组选一人，双首领每组选两人。两种赛制各有八组，加赛另计。这批完整挑战遇到的加赛都是普通吕布和骑象孟优。真吕布另见[加赛实测](skills/play-kov2/references/challenge-extra.md)。下列命令在仓库根目录执行。第一条只检查配置，第二条启动血赵云的双首领挑战。去掉 `--double` 就是单首领。

```powershell
python -B skills/play-kov2/scripts/arena.py --check --hero 血赵云 --double
python -B skills/play-kov2/scripts/arena.py --start --hero 血赵云 --double
```

以下统计每种组合的一次完整胜局。复验不重复计入。双首领的同一场只算一次，无伤按整场没有掉血计算。

| 赛制 | 手选战 | 加赛 | 无伤场数 | 神龙古水实收 / 使用 | 实际耗气 | 最高个人榜分数 |
|---|---:|---:|---:|---:|---:|---|
| 单首领 | 144 | 0 | 47 | 207 / 57 瓶 | 374 格 | 伪貂蝉 46,935,600 |
| 双首领 | 144 | 11 | 25 | 246 / 118 瓶 | 672 格 | 普通张飞 99,135,600 |

有 7 组手选战按新捡到的神龙古水每瓶五格算仍不够抵扣本组消耗。先核对[这几组的库存和气量](skills/play-kov2/references/arena/supplies.md#哪些手选战动用了已有的气或库存)。例如血赵云打夏侯渊和张辽，入场和收尾都持有九瓶，途中只用了两格气。没有新水入包也能靠之前留的气打完。

- **查掉血和得分**　[十八人逐局对照](skills/play-kov2/references/arena/index.md)列出每人两种成绩。点角色看每组的入场体力、对手、招式与结算。
- **选装备和接招**　对照[开场实装](skills/play-kov2/references/arena/kit.md)和[夹击时怎样脱身](skills/play-kov2/references/arena/pairs.md)。普通孔明按对手换扇。看[霸孙权格挡后误开物品盘](skills/play-kov2/references/arena.md#霸孙权格挡后误开物品盘怎么办)时怎样确认选中物，避免误用神龙古水。
- **算消耗**　[按对手查神龙古水和军令状](skills/play-kov2/references/arena/supplies.md)。神龙古水进包才记收入，喝下后另记实补。军令状只补拾取者持有的降将令，按每枚的实际增量分别记账。想保存本局核对结果时加 `--review`。
- **看成绩范围**　成绩取自固定开局和顺序。练习时可在同一局面比较不同操作，计成绩的两次开局都从标题开始，途中不读档。控制器按手持、位置、招式状态、气和实血精确查找短动作。脚点偏移一个单位也可能转回常规战斗逻辑。另选四名角色换序复测，普通孔明和普通赵云止于第三场，血赵云和伪貂蝉止于第一场。详见[换序对照](skills/play-kov2/references/arena.md#换顺序的实测边界)。其他版本和多人局仍须另测。

打开本地的[离线武将档案](skills/play-kov2/references/challenge.html)，能按角色、招名或按键检索。在首领页点“可招降”可看换身后的操作，另有虎符和令旗入口。页面自带数据，复制这一个文件即可离线用。GitHub 网页可直接读[招式说明](skills/play-kov2/references/hero-moves.md)与[降将按键](skills/play-kov2/references/combos-allies.md)。

共 **438 条**记录，含 18 名主将的 299 条动作、23 位首领的 64 条起手与应对、12 名降将的 66 条操作，以及虎符和令旗的 9 条操作。共通技按角色分别计。每条标注资料或实测范围，列出招式不表示控制器会自动打出所有连招。

**[首领档案](skills/play-kov2/references/challenge-bosses.md)** 可按手选位置查开场实血、受击系数、进攻前兆、反击和战利品。120 个开场的 200 个首领读数中，20 位可选首领的同一角色未出现因人数而改变实血的情况。双人单首领的 20 个击破样本共捡到 24 瓶神龙古水，见到 40 张军令状，原局只捡了 18 张。普通吕布、真吕布、骑象孟优的加赛掉落另列。

**[可玩武将](skills/play-kov2/references/challenge-players.md)** 在 C 模式统一以 128 实血、5 格气、1 条命开场。初始道具数量和受击系数仍有差别。从仓库根目录执行下面的命令即可离线查询。招式以面向右为准，朝左时左右镜像。搜 `28B` 即可比较普通赵云的狂风术、血赵云的子龙朱雀和许褚的泰山压顶。

```powershell
python -B skills/play-kov2/scripts/challenge_profile.py --boss 曹仁
python -B skills/play-kov2/scripts/challenge_profile.py --hero 血赵云
python -B skills/play-kov2/scripts/challenge_profile.py --items 普通庞统
python -B skills/play-kov2/scripts/challenge_profile.py --move 28B
python -B skills/play-kov2/scripts/challenge_profile.py --move 横戟蓄力
python -B skills/play-kov2/scripts/challenge_profile.py --ally 许褚
python -B skills/play-kov2/scripts/challenge_profile.py --ally 虎符
python -B skills/play-kov2/scripts/challenge_profile.py --ally 战旗
```

单人普通孔明打完两条九战路线。第七场结束后，**65,857,800 分遇普通吕布，129,721,400 分遇真吕布**。两场都击破了，之后仍打预选的沙摩柯。两条路线都用本机练习点比较了不同按键，再从投币复演成功分支。分数是这两局的观察值，不能用来断言精确门槛。

| 单人路线 | 英雄榜 | 最高连击 | 神龙古水落地 / 入包 / 使用 / 剩余 |
|---|---:|---:|---|
| 普通吕布 | 86,621,800 | 50 | 17 / 15 / 11 / 4 |
| 真吕布 | 158,672,600 | 112 | 17 / 16 / 9 / 7 |

[加赛与刷分方法](skills/play-kov2/references/challenge-extra.md)记录了周泰战用八阵图和牛金接力、普通吕布指人后何时格挡、真吕布如何躲地刺与冰戟。普通吕布路线中，孙权掉了两瓶神龙古水，实际一瓶也没拿到，花掉的五格气全部记亏。两条路线都没有续币，按键复演与首次游玩分开评价。

普通孔明对真吕布，按键复演时从首领入场到归零连续 5,118 帧保持 48 血。25 次暴风术、4 瓶神龙古水。首发晚一帧时，两次出招各耗一格，伤害却从 195 变成 57。建议先确认闪电是否命中，再决定追击或换线。[闪电与防守对照](skills/play-kov2/references/challenge-extra.md#暴风术的雷击落点)另列 19 个调试时机和 13 个留出的时机，后者有 10 个短段全程无伤。

打双首领时，普通赵云在第五组结算后以 64,376,600 分遇到普通吕布和骑象孟优。普通孔明则在第四组结算 60,019,400 分后继续原排阵，第五组结算 70,152,500 分后遇到真吕布和骑象孟优。

**两位首领的掉落要分两次看。** [普通孔明与普通赵云的两局对照](skills/play-kov2/references/challenge-extra.md#骑象孟优和两批掉落)中，普通孔明打完九组，英雄榜 142,616,000 分。用同一组按键从开机投币连续复演 89,240 帧，351 个画面对照点一致。加赛捡到四瓶神龙古水、八张军令状和虎符。普通赵云在普通吕布加赛只捡到两瓶和四张，结算 86,016,400 分，已核到下一组入口。两局都使用练习点试招。

[吕布与战象夹击](skills/play-kov2/references/challenge-extra.md#吕布和战象夹击时怎样让路)的防守会逐席看象牙、戟尖、追雷和场边的空位。三个单人加赛起点连续 600 帧都保住进场实血。另换走位复测 48 段，未掉血的段数从 2 增至 10。真吕布与骑象孟优夹击仍很危险。

[军令状试算](skills/play-kov2/references/allies.md#离线试算)现会计入虎符，按每枚最多 9 次估算。地上的虎符、背包内的次数和骑象孟优出战是三个不同状态。已用实机检查虎符从 0 补到 9 的每一步和满次折分。

**用气要看实际入包。** 每组所有席位一起算，实收一瓶神龙古水抵五格。预期捡到、留在地上、满包折分、队友转交都不抵。没有水时尽量省气，本人满气才考虑用一格。普通吕布与真吕布单列。[二十位首领实测表](skills/play-kov2/references/challenge.md)包括进攻信号、反击、战后实血和降将令。两人单首领的二十场独立练习均零耗气，各档每场实际拿到 0、1、2 瓶。多人双首领要重新看数量，战利品可能在第二位首领倒下前消失。

[逐席防御练习](skills/play-kov2/references/challenge.md#开场防御的实际边界)共做 100 组松键对照。两人单首领 20 组的短窗口都未失血。两人、三人、四人打双首领的 320 帧窗口，分别有 8、4、5 组全员无伤。部分组合仍会被追打，表内列出了防守反而多掉血的首领。这个入口只练开场，剧情实时双打仍使用原有阵容。

在仓库根目录运行。第一条离线试算，第二条只检查前端，后两条从独立机台练习。需要玩家自己准备游戏，见[构建说明](skills/play-kov2/scripts/fbarr/README.md)。

```powershell
python -B skills/play-kov2/scripts/challenge_plan.py --boss 曹仁 --gauges 4 5 --spent 1 3 --ask 2:1 1:1
python -B skills/play-kov2/scripts/challenge.py --check
python -B skills/play-kov2/scripts/challenge.py --run --players 2 --boss 夏侯惇 --compare --counter
python -B skills/play-kov2/scripts/challenge.py --run --players 4 --boss 曹仁 --seats 1,3 --compare
```

### N 一般任务 · 普通孔明与血赵云各一币两命

**最新单局到第三章张郃复战，共 9,945,600 分。** 1P 普通孔明 4,177,700 分，2P 血赵云 5,767,900 分。每席各投一币、两条命含当前。开机、选人后由本地规则逐帧读状态并决定按键。全程未读档、未续币，在后台核对画面和声音数据，未播放。张郃最后还有 101 实血，未收服、未通关。

| 阶段 | 这一局实际做到哪一步 |
|---|---|
| 选人和博望坡 | F2330、F2410、F2506 依次确认令旗、虎符、真方天画戟的密令。血赵云拿神龙古水，第四处起火前夏侯惇 55/352，普通孔明拿到夏侯惇令 |
| 新野和白河 | 不点火进地面武器库，两人分别收到道家密本和孙子兵法。曹仁战普通孔明开八阵图，血赵云点 A 后未确认追击命中，停止重复开阵 |
| 长坂坡 | 老人道谢、民兵策进 2P 背包。血赵云换上红缨梨花枪并丢出长枪。五轮避险，三次三段跳、两次双跳，其中一次按了第三下 B 但没有再次上升 |
| 井口和水路 | 血赵云先越井，普通孔明救阿斗加 600,000 分后跟进。2P 用完铁莲花腾格。F54355 出井，反刃甲、五火神焰扇、神龙古水、吴子兵法四件实收。两席各留一瓶神龙古水 |
| 张郃、孟获 | 血赵云用孙子兵法，第一轮四次猛龙出闸。普通孔明已退场。血赵云剩 7 血，跑近后交一瓶，F59089 背包 1→0，F59379 张郃 1→234。复战再用一次猛龙出闸，F60086 最后一命用尽 |

**如何复核。** 9,241 段按键连续覆盖 62,918 帧。复演对照 115 个画面采样，有差异的只有首次投币前的 F600。另起三次核对，F600 为机台日期和实时时钟，差异在时钟数字内。从 F1200 开始，114 个采样全部相符。跳跃再看[实测高度和落地](skills/play-kov2/references/jumping.md)，交水看[库存、复战与取武器的区分](skills/play-kov2/references/live-tactics.md#留水交水和复战)。

**再从开机独立复测。** 更新令旗识别后，重新从开机选人，每帧按当前状态决定操作。两次的按键、事件、得分和终点全部相同，采样仍只差 F600。两局各 58,439 次状态读取和决策，分别有 20 次和 4 次超过一帧的 16.67 毫秒，最长分别为 221.459 和 53.378 毫秒。后台复测无法判断窗口播放是否流畅。

#### 上一轮独立开局

**前一局打到第三章张郃首次倒地，共 8,654,100 分。** 1P 普通孔明 3,389,900 分，2P 血赵云 5,264,200 分。各投一币，两条命含当前，不续关。选人后由本地规则逐帧读状态和出招。本次在后台核对画面和音频数据，没有播放窗口或声音。

| 场景 | 这一局实际做到哪一步 |
|---|---|
| 博望坡 | 三条密令开启。血赵云拿神龙古水，两人各投两枚火焰弹，第四处起火前夏侯惇 55/352。普通孔明拿到夏侯惇令 |
| 新野 | 不放火，进武器库。两人分别收到道家密本和孙子兵法。曹仁落地先由血赵云避标，第二次两席都避标。八阵图有输入，未确认扣气或接上子龙朱雀 |
| 长坂坡 | 护送时只有普通孔明用一格气。血赵云换上红缨梨花枪、丢出长枪、取得民兵策。留守兵后先由血赵云跳井，普通孔明救起阿斗加 600,000 分再下井。开闸收齐四件，出井时每人一瓶神龙古水，五火神焰扇已入包，普通孔明仍拿长剑 |
| 张郃、孟获 | 血赵云从五格气用到一格，四次猛龙出闸。张郃首次倒地后实血剩 1，血赵云未交水，F59710 用尽最后一条命。没有复战、收将或通关 |

**分支复核不并入成绩。** [井口七个起点](skills/play-kov2/references/longban-rescue.md#复测记录怎么读)都能救阿斗、取齐四件并出井。另从这一局张郃首败后的快照，血赵云独自交一瓶神龙古水，张郃实血 1→234。自饮和不操作都没有触发复战。详见[交水和自饮对照](skills/play-kov2/references/item-use.md#张郃倒地后只剩血赵云)。

从开机再跑一遍，9,208 段输入一致。复核画面的 115 个检查点有 114 个一致，差异仅在选人前 F600。普通貂蝉与普通庞统的地面、屋顶两局复核也各有一个 F600 差异。不能称整场画面逐帧完全相同。

#### 较早版本的对照

**更早的剧情双打打到第三章张郃战，共 6,999,300 分。** 调整持续格挡后，从投币重新跑完一局，检查了 57,858 帧画面和音频数据，未在窗口播放。普通孔明 2,554,300 分，血赵云 4,445,000 分。两人都用完两条命，未击败张郃。

在[井口地面救阿斗](skills/play-kov2/references/realtime.md#井口的两种分工)得到 600,000 分。血赵云最后单独面对弓兵，F51728 横扫和 F52145 飞箭两次发出格挡后，体力保持 71 到 F52284。随后仍受伤。张郃已在场内交战，直到 F54659 控制器才读到首领名字。

下列旧版双打记录来自中国版 204 N 一般任务。固定步骤完成投币与选人，随后本地控制器根据本帧机台状态决定两席按键。先从旧局的 **13 个起点**复测，再独立开局。每席投币一次，各两条命含当前。开战后没有补币、续关、读档或拼接成绩。

| 核对项目 | 复测结果 |
|---|---|
| [新野出城](skills/play-kov2/references/realtime.md#普通孔明与血赵云) | 清掉下沿敌人和弩车后，按脚下位置离开街尾。五个旧局起点均通过。新局 F27232 到河道选择时，两人各有 40 点体力、两条命 |
| [曹仁战接力](skills/play-kov2/references/realtime.md#曹仁战的双人接力) | 普通孔明只开一次八阵图，血赵云等曹仁落低后点一次 A，实血从 528 降到 520。再接子龙朱雀，依次降到 454、388、322。两人各用一格气 |
| [护送老人和红缨梨花枪](skills/play-kov2/references/realtime.md#长坂坡救人与取枪) | 停止朝老人撤离方向出招。F41879 血赵云拿枪，完成换装和丢初始长枪。F42482 识别老人答谢，F42520 民兵策落地，F42602 血赵云收下 |
| [跨章节防御](skills/play-kov2/references/realtime.md#共用防御与角色差异) | 共用来袭方向和纵深判断，武将分别调整时机与落地要求。三个飞箭起点、一个冲车与骑兵起点在测试窗口内都没有失血。持续来袭时延长格挡再松开，其他站位仍可能受伤或误开道具盘 |

**带窗口实测**打到第三章冲车路段。普通孔明 1,906,500 分，血赵云 4,314,700 分，共 6,221,200 分。F52277 确认 GAME OVER。该局暴露了连续按 C 偶尔误开道具盘的问题。实际窗口平均 58.7 帧/秒，记录到音频缓冲不足和显示间隔过长。122 个本机快照已重新载入核对。两局输入第一次不同在 F43432。按席位统计进入冲车区后的道具盘开启信号，窗口局八次，调整后的一局一次。两局都没有在此段按 D。样本有限，不能据此推断平均存活率。

[飞花满天的 21 集分集笔记](skills/play-kov2/references/feihua.md)按角色和时间点整理了选人、连招、武器、走位与武将对战。第 21 集另外核对单首领、双首领两段共 18 场的神龙古水。录像观察与本机实测分开列出。

[普通庞统实战课](skills/play-kov2/references/pangtong.md)将 R 专家排名录像与本机双打分开。看夏侯惇换边投弹、甘宁战 49 HIT、取吴钩、等再战金牌和真吕布战零气补水。中国版 204 C 模式另用 2P 普通庞统持弯刀实测，步战孟优同一起点的 9 HIT 扣 47 血、得 38,000 分。多走一帧再接，计数分成 6 和 5，扣 86 血、本段 0 分。招式选择取决于追分还是抢时间，[短战模式](skills/play-kov2/references/spar.md)可按追分、伤害或自动选招来比较。

### 早期的分段检查

**早期五项回归从选人检查到第三章冲车区入口。** 以下帧号属于那次练习。这局使用中国版 204 N，开战后本地控制器按机台状态操作。全程未读档。可按[实战步骤](skills/play-kov2/references/realtime.md#普通孔明与血赵云)复测。

| 核对项 | 同一局观察结果 |
|---|---|
| 三条选人密令 | 快速开局 F2330、F2410、F2506 分别读到三项标记，F2558 复查，F4479 核对普通孔明和血赵云。上面的倒计时测试单独进行 |
| 未点火时走地面 | F18010 进入武器库，军令状将夏侯惇令补到两次。F19399 普通孔明拿到道家密本，F19509 血赵云拿到孙子兵法。F19855 确认街上未着火，绕过屋顶入口。F23290 打木栅栏，F23513 见薤叶芸香入包 |
| 曹仁入场 | F34044 在第二个敌位识别曹仁，F34073 两席换线。到 F34215 洪水出现，两人体力始终为 39 和 62。F38611 普通孔明收取将军印（曹仁） |
| 镜头停住时退回中场 | F40885 两席横坐标 418 和 391，F40950 回到 217 和 257。第一波敌人出现时体力仍为 43 和 52 |
| 第三章先规划血赵云专武 | F40254 预留位置。经过老人和骑兵，回草垛开右下木箱。F45457 红缨梨花枪入包，F45572 核对新枪在手和原枪选中，F45598 初始长枪离包且其他库存不变。F46337 进冲车区仍持新枪 |

第一章 F10158 血赵云取得神龙古水。第四处起火前夏侯惇体力 111/352，两席都投 B，F15697 普通孔明收取夏侯惇令。第二章血赵云损失一命，曹仁入场以后的战斗和第三章骑兵战也有受伤。终点普通孔明 1,902,800 分、体力 33、两命，血赵云 4,256,700 分、体力 34、一命。命数含当前。

早期练习检查了模拟器输出的 46,363 帧和音频数据，未评估窗口播放效果或扬声器听感。后续关卡的历史教学和通关回放另列。

### N 一般任务 · 普通貂蝉与普通庞统双路线

 中国版 204 N，屋顶和地面各自独立开机。前面采用固定选人步骤，开战后按本地实时读数决定两席按键。两次都确认了令旗、虎符、真方天画戟的开启标志。后续三件实物需要各自的掉落条件。

- 早期样本中，第一章普通庞统冲撞，F9754 神龙古水入包。普通貂蝉用四枚火焰弹，第四处起火前夏侯惇实血 138/352。两人投 B 劝降，再战后 F14102 普通貂蝉收取夏侯惇令。第一章战斗没有按 B 耗气。
- 新野按路线验证拾取和手持。血匕首、巫刀确认在手后，分别丢出初始匕首、弯刀，核对空格和其余物品。孙权和霸孙权保留长槊。见[背包五档取舍](skills/play-kov2/references/inventory.md)。

| 路线 | 1P 普通貂蝉 | 2P 普通庞统 | 终点实血 |
|---|---|---|---|
| 点火上屋顶 | 见鹰时按距离起跳，F20144 拿到血匕首，F20285 完成换装。大洞上逐次确认落地。出口取薤叶芸香 | 开中央大箱拿流马，出门先破弩车，F25917 取巫刀，F26058 完成换装 | F26158，64 / 51 |
| 不点火进武器库 | 取军令状和道家密本，保留匕首 | 取孙子兵法和薤叶芸香，先破上方弩车，完成巫刀换装 | F24418，29 / 23 |

接入道具和跳跃防守后，重新从选人跑两条路线。屋顶 2,440,900 分，地面 2,057,700 分。两局全部检查通过，两人各剩两条命。覆盖范围到第二章指定目标，未测试这对角色的全程通关或隐藏变体。[分路与开箱步骤](skills/play-kov2/references/realtime.md#普通貂蝉与普通庞统)给出具体帧号。验证采用本地模拟器和音画输出检查，窗口流畅度需在实际播放环境另看。

**按场景复测。** 用[快照工具](skills/play-kov2/references/checkpoints.md)从自己完成的对局生成本地索引。`--verify` 逐项检查，`--show` 复看原输入，`--branch` 另试双人操作。技能包和仓库不含快照、游戏或个人日志。

想只改一名玩家的操作，用 `=` 保留另一席原来的逐帧按键。例如在普通孔明与血赵云的魏线主线用 `--branch 53780 --step "25 - =" --compare`，让普通孔明停手 25 帧，血赵云的输入照旧。对照结果会同时给出原局和本次试招的得分、实血、背包、首领与地面物品。[复测示例](skills/play-kov2/references/checkpoints.md#只改变一个人的按键)

想直接练普通孔明与血赵云的后续关卡，可从[教学按键重建场景](skills/play-kov2/references/checkpoints.md#直接从教学记录准备场景)。先看 `python -B scripts/lesson_checkpoints.py twin --list`。`twin` 覆盖主线至孙权与曹操结算，`win214` 练徐晃 214 连和收将，`duel` 练再战金牌和真吕布，`wuend` 练吴船与城后终战。可用 [scene_index.py](skills/play-kov2/scripts/scene_index.py) 生成离线检索页，按首领、道具或帧号查找并复制复测命令。要提前一帧或延后一帧，给回放或分支命令加 `--seek`。

其他阵容可用 `python -B scripts/team.py --team 普通貂蝉 普通庞统 猛黄忠 智孔明 --want 血匕首 巫刀 祝融神火弓 天罡劈水扇` 查分工。规划器只给建议，支持 1～4P。

另外从旧局的故障现场单独复测。街尾回身清掉下沿盾兵后打爆弩车，两人体力保持 65 和 73。白河从卡住的水闸开始，72 帧后出现洪水。另一次有杂兵占据第一个位置时，也识别了第二个位置的曹仁并过关。

**早期分路对照。** 下面两次测试在加入武器库龙头机关前完成，每次从投币运行 27,300 帧。选屋顶时两人连按 A 放火，从前面的城门巷子上屋檐。在白河选项出现时，普通孔明和血赵云各剩两条命。体力按战斗槽读数，不能据此判断长期胜率。

| 开场选择 | 确认角色出现在目标场景 | 白河分岔 | 普通孔明体力 | 血赵云体力 |
|---|---|---|---:|---:|
| 不点火，进武器库 | F18054 | F26384 | 65 | 73 |
| 放火，走屋顶 | F19622 | F26905 | 53 | 42 |

**普通关羽和血赵云已从开机连续打到取令。** 在技能目录用 `python -B scripts/guan_check.py --check` 预检，`--recruit` 可[从取刀练到劝降](skills/play-kov2/scripts/fbarr/GUAN.md#取刀后劝降夏侯惇)。前三处起火前夏侯惇都剩 181/352。关羽补两次普通攻击，压到 167/352，血赵云再投火焰弹。再战两人都没掉血，F15732 关羽拿到夏侯惇令，神龙古水仍在。两席各留两条命和一格气。

[关羽取刀练习](skills/play-kov2/scripts/fbarr/GUAN.md)另有两个模式。`--run` 连续取两件并换刀，`--compare` 加做同起点对照。格挡反击、队友打出硬直、击飞、倒地和收招五种起手都能让关羽无伤拿到神龙古水和青龙偃月刀。另验证血赵云拿水、关羽拿刀。固定前两撞后逐帧试了 46 个间隔，只有松手 18～29 帧才出刀。其他站位要重新判断。

**实时双打已离线收服夏侯惇，进入第二章。** 从开机选人开始，1P 普通孔明和 2P 血赵云各捡两枚火焰弹，第一章都留气。血赵云等夏侯惇收招再撞，F10108 看见神龙古水，F10158 确认进了 2P 背包。

[第四处火药点燃前](skills/play-kov2/references/realtime.md#夏侯惇劝降)，先把夏侯惇打到低于 50% 体力，等他回到火药区再投。实测 F13340 还剩 111/352，下一帧点齐四处。F13725 两席都选了 B，再战后 F15697 确认夏侯惇令进了 1P 背包。进入第二章时两席分别有两格和一格气，2P 保留神龙古水。用 [`--review` 复盘](skills/play-kov2/references/realtime.md#日志与验收)可逐项核对。离线测试未播放窗口和声音。下方通关分数来自已有的分步记录。

**2026-12-23 · 主线已通关，双人合计 294,545,400 分。** 中国版 204，N 一般任务。1P 普通孔明 211,232,900 分，2P 血赵云 83,312,500 分。第六章进入古墓，选 B 收服吕布，再击败孙权与曹操。战利品拾取完毕时剩 1、17 血，命数仍是 3、2。[开机至结算](skills/play-kov2/scripts/fbarr/TWIN.md)共 195,438 帧，主线核对 561 处。

**四条路线已通关，两条剧情分支打到中途。** 古墓选 A 另做了一组武器对照，已经测完换装和出招，尚未打到结算。

### 已通关的路线

| 路线 | 结局 | 双人结算分 | 回放 |
|---|---|---:|---|
| **魏线主线 · 北彝陵** | 收服吕布，孙权与曹操已击败 | **294,545,400** | [终战与结算](skills/play-kov2/scripts/fbarr/TWIN.md) |
| 魏线 · 江陵道 | 绕开古墓吕布，拾再战金牌，真吕布已击败 | 283,980,900 | [真吕布与结算](skills/play-kov2/scripts/fbarr/DUEL.md) |
| 魏线 · 普通结局 | 孙权与曹操已击败 | 134,085,300 | [第六章结算](skills/play-kov2/scripts/fbarr/FINALE.md) |
| 吴线 · 南郡城后 | 过吕蒙、黄盖、孙权，第六章双首领已击败 | 132,834,300 | [城后终战和结算](skills/play-kov2/scripts/fbarr/WUEND.md) |

### 未打到结算的分支

| 分支 | 已完成的目标与最后核对位置 | 双人当时合计 | 回放 |
|---|---|---:|---|
| 魏线 · 徐晃 214 连 | 214 连后招降徐晃，血赵云拾取徐晃令并换回红缨梨花枪。F101241 到第五章分路，尚未选择北彝陵或江陵道 | 380,540,500 | [214 连](skills/play-kov2/scripts/fbarr/RELAY214.md) → [招降和分路](skills/play-kov2/scripts/fbarr/WIN214.md) |
| 吴线 · 南郡正门 | 已击败第五章孙权并领取过关奖励。F125683 进入第六章，尚未打完本章 | 69,729,300 | [撤离、分装和第六章入口](skills/play-kov2/scripts/fbarr/SUNRISE.md) |
| 魏线 · 古墓选 A 取武器 | 血赵云已有真方天画戟，再捡方天画戟。随后把两把戟与红缨梨花枪分别对照，完成打熊、换枪和方向 B 测试。F189312 为攒气对照的末帧 | 217,082,000 | [选 A 取戟](skills/play-kov2/scripts/fbarr/LUBU.md) → [武器对照](skills/play-kov2/references/weapons.md#血赵云换戟后能不能接力) |

**三行都是中途分数。** 古墓选 A 的分数取自武器测试，攒气时血赵云损失一命。 294,545,400 分的主线走[徐晃 113 连](skills/play-kov2/scripts/fbarr/CORNER.md)，古墓选 B 收服吕布。132,834,300 分的吴线走南郡城后。各局的武器、血量和分数分开记录，不能将不同分支的前后段拼成一次通关。

### 其他实测

**独立 AI 试用**　只给已有游戏环境的 Codex 一份公开仓库。F4479 起由它自主输入，普通孔明和血赵云首屏无伤合计 39,400 分，拾到金元宝和火焰弹。[24 段操作与复验方法](skills/play-kov2/references/local-agents.md#独立助手实测与回放)已从开机复演到 F5229。其他模型可用同一局校准环境，再独立开局。

**装备读数**　[武器篇](skills/play-kov2/references/weapons.md)列出了 30 件武器的 POWER 与出招代价，[护甲篇](skills/play-kov2/references/armor.md)列出了 18 件防具的 DEFENSE。孙权拾盘龙三节棍显示 −18%，对同一个程昱四次 A 却从 4 击变成 8 击。22 件可拾取武器和 18 件防具都已逐件核对，表值换算与实机浮字 40/40 一致。可以[只读本机游戏包](skills/play-kov2/references/ram-204.md#读游戏包与拾取浮字)，也可核对拾取时的实时浮字。

**C 模式与古墓**　[武器篇](skills/play-kov2/references/weapons.md)的 C 模式复演从开机跑完了 18 名武将、50 组手持。250 次方向 B 分别起手，232 次耗气、18 次未耗气。九对普通和隐藏武将另测了 16 种重叠武器，确认两人各能捡一件。血赵云的两把戟、红缨梨花枪在古墓选 A 后另测到 F189312。

**多人分装**　[阵容规划器](skills/play-kov2/references/equipment.md)会把手持和地上武器分开。用 `--need 1:兽咬 2:独劈华山 3:天灯阵 4:子龙朱雀` 指定要保留的招式，分配时检查各自的普通 A、属性、方向 B 与背包空格。

**吴线城后**　从开机复演至[双首领结算](skills/play-kov2/scripts/fbarr/WUEND.md)，176,048 帧、464 个检查点通过。血赵云开玄武神器，普通孔明同一段 8 连击由 19,200 分变为 38,400 分。两组首领掉血相同。

**护甲研究**　[十八件护甲与十八名武将的取舍](skills/play-kov2/references/armor.md)包含 [C 模式 36 组换甲](skills/play-kov2/scripts/fbarr/ARMOR.md)和[火攻、爆炸的 64 次命中](skills/play-kov2/scripts/fbarr/FIRE-ARMOR.md)。普通孔明挨黄盖同一记火攻，蛮王藤甲掉 19 血，锁子甲掉 8，张鲁战袍掉 7。

**周泰战 126 连**　[普通孔明换张郃，血赵云开玄武神器补击](skills/play-kov2/references/scoring.md#周泰战让血赵云先过五千万分)，血赵云在一帧内从 49,372,700 分到 51,423,100 分。[玄铁鸳鸯简](skills/play-kov2/references/weapons.md#吴线正门的玄铁鸳鸯简)另用续关换人核对。普通马超在场，高分血赵云收周泰也能出武器。用 `python -B scripts/weapon_check.py --twins` 从技能目录复演。

**普通孔明与黄忠**　[甘宁和曹操的站 A 对照](skills/play-kov2/references/weapons.md#普通孔明面对甘宁和曹操先看能否连上)已加入 `weapon_check.py --field`。对甘宁，赤峰剑按三次 A 打出四击共 77，五火神焰扇扣 19。两位黄忠另有长弓和毒龙铁胎弓对照，猛黄忠要出独劈华山可换回长弓。

**更新与复验**　用例覆盖只读状态、物品盘、逐席防御和全队收支。两种安装方式都已在独立副本实测。其他助手拿到新版后，可以从[更新步骤](skills/play-kov2/references/local-agents.md#更新技能)核对本机内容，回报 `skill_version` 和 `prompt_id`。答题预览为零次外部请求，模型实答和实机通关分别验证。

**接下来**　吴线正门第六章和徐晃 214 连后的分路还需分别跑到结算。周泰的收服条件暂按个人五千万分规划，精确门槛待验证。

[开始使用](#开始使用) · [路线图](#路线图) · [分段回放](#分段回放) · [提交记录](https://github.com/DouglasKEWang/play-kov2/commits/main/)

## 开始使用

**[从 SKILL.md 开始](skills/play-kov2/SKILL.md)** · [孔明与血赵云实测](skills/play-kov2/references/duo-204.md) · [四人键位](skills/play-kov2/references/multiplayer.md) · [装备和道具怎么用](skills/play-kov2/references/usage.md) · [Boss 属性与实血](skills/play-kov2/references/elements.md) · [比较全队装备](skills/play-kov2/references/equipment.md) · [十八人指令](skills/play-kov2/references/hidden.md) · [武器属性、连段与分配](skills/play-kov2/references/weapons.md) · [神龙古水七处来源](skills/play-kov2/references/water.md)

**[用其他模型做 12 道实战决策题](skills/play-kov2/references/api.md)**　从仓库根目录运行 `python -B skills/play-kov2/scripts/api_test.py`。默认只预览。加 `--send` 才用 DeepSeek Flash 发送一次请求，也可切换服务商。做题不需要游戏、模拟器或额外的实测目录。实战环境就绪后，还能[让模型 API 在第一屏打几招](skills/play-kov2/references/api.md#让模型在本机打一小段)，每段都能与导出的按键核对。

**[让 Codex、Claude Code、Antigravity 或 GitHub Copilot CLI 直接玩](skills/play-kov2/references/local-agents.md)**　从仓库根目录运行 `python -B skills/play-kov2/scripts/play.py doctor`。可在本机新开 2～4 人练习，读局面、同时发各席按键、导出记录并从开机核对。实战用玩家自己准备的游戏和本机构建，无需额外模型密钥。

**[已经安装，如何更新](skills/play-kov2/references/local-agents.md#更新技能)**　共用 Git 目录时，在干净的 `main` 上执行 `git pull --ff-only origin main`。独立副本在 `SKILL.md` 旁运行 `python -B scripts/update.py --check`，核对后用 `--apply` 备份并更新。遇到本地改动会停下。更新后重新让助手读取技能，再开下一局。

**怎样确认每个 AI 都拿到同一版**　在各自的技能目录运行 `python -B scripts/play.py doctor` 和 `python -B scripts/api_test.py`。两份报告的 `skill_version` 应与 `update.py --local` 的 12 位指纹相同。做相同题目的助手还可以比较 `prompt_id`。显示 `null` 时先检查目录，不要继续覆盖。没有游戏也能核对指纹和预览题目。

## 路线图

绿色表示已验证的剧情节点，蓝色表示分路。橙色表示[尚未打到结算的剧情分支](#未打到结算的分支)，紫色表示单独完成的武器测试。

```mermaid
flowchart TD
    A["第一至三章 · 普通孔明与血赵云<br/>收夏侯惇、曹仁，救阿斗，收张郃"] --> B{"第四章选船"}
    B -->|魏船| C["取七星灯，收牛金"]
    B -->|吴船| D["过甘宁，取赤峰剑"]
    C --> E{"第五章徐晃战"}
    E -->|普通路线| F["收徐晃，过江陵道与华容道"]
    E -->|挑战连段| T["徐晃 214 连，已收将<br/>第五章分路 · 未通关<br/>380,540,500 分"]
    E -->|冲分收将| G["徐晃 113 连，收将"]
    G -->|北彝陵| H["收许褚、救程昱<br/>得巫羽，军令状补七将"]
    G -->|江陵道| I["救黄盖，取巫羽，过曹操"]
    H --> U["第六章 · 孟优、火焰洞、沙摩柯"]
    U --> V["双人机关、仙鹤指路、四木人"]
    V --> R{"古墓吕布战后"}
    R -->|选 A 取方天画戟| W["两把戟与红缨梨花枪<br/>打熊与出招对照完成<br/>F189312 · 未打到结算"]
    R -->|选 B 主线| S["血赵云收服吕布，过三熊"]
    S --> X["击败孙权与曹操<br/>294,545,400 分"]
    I --> J["跳过古墓吕布，拾再战金牌<br/>击败真吕布，283,980,900 分"]
    F --> K["第六章 · 孟优、油江、左慈、三熊"]
    K --> L["击败孙权与曹操<br/>134,085,300 分"]
    D --> M{"第五章南郡"}
    M -->|正门| N["过周泰，取天罡劈水扇"]
    M -->|城后| O["过吕蒙，分配降将和神龙古水"]
    N --> P["已击败第五章孙权<br/>第六章入口 · 未通关<br/>69,729,300 分"]
    O --> Q["过黄盖与孙权，进入第六章"]
    Q --> Y["击败孙权与曹操<br/>132,834,300 分"]
    classDef done fill:#DCFCE7,stroke:#15803D,color:#123B26
    classDef partial fill:#FEF3C7,stroke:#B45309,color:#633409
    classDef test fill:#F3E8FF,stroke:#7E22CE,color:#421365
    classDef fork fill:#DBEAFE,stroke:#2563EB,color:#123467
    class A,C,D,F,G,H,I,J,K,L,N,O,Q,S,U,V,X,Y done
    class B,E,M,R fork
    class P,T partial
    class W test
```

## 分段回放

| 想看哪条线 | 可直接复演的片段 |
|---|---|
| 普通通关 | [华容道](skills/play-kov2/scripts/fbarr/HUARONG.md) → [孟优](skills/play-kov2/scripts/fbarr/MENGYOU.md) → [油江](skills/play-kov2/scripts/fbarr/RAFT.md) → [古墓](skills/play-kov2/scripts/fbarr/TOMB.md) → [普通终战与结算](skills/play-kov2/scripts/fbarr/FINALE.md) |
| 高分与招降 | [穆德视频时间点](skills/play-kov2/references/mude.md) → [113 连](skills/play-kov2/scripts/fbarr/CORNER.md) → [收徐晃](skills/play-kov2/scripts/fbarr/RECRUIT.md) |
| 北彝陵 · 第五章 | [北彝陵收许褚](skills/play-kov2/scripts/fbarr/NORTH.md) → [救程昱](skills/play-kov2/scripts/fbarr/GOLDEN.md) → [军令状补七将](skills/play-kov2/scripts/fbarr/SEVEN.md) |
| 北彝陵 · 第六章 | [八阵图接许褚](skills/play-kov2/scripts/fbarr/AXU.md) → [火焰洞木牛](skills/play-kov2/scripts/fbarr/WOOD.md) → [许褚 9 连](skills/play-kov2/scripts/fbarr/HAMMER.md) → [双人机关](skills/play-kov2/scripts/fbarr/GROTTO.md) → [仙鹤指路](skills/play-kov2/scripts/fbarr/SANCTUM.md) → [选 B 收服吕布](skills/play-kov2/scripts/fbarr/LUBU.md) → [古墓撤离](skills/play-kov2/scripts/fbarr/DEN.md) → [终战与结算](skills/play-kov2/scripts/fbarr/TWIN.md) |
| 古墓选 A · 武器对照 | [取方天画戟](skills/play-kov2/scripts/fbarr/LUBU.md) → [同一只熊的四击伤害](skills/play-kov2/references/weapons.md#血赵云的同一只熊先看四次-a-再选戟) → [方向 B 和换回枪](skills/play-kov2/references/weapons.md#血赵云换戟后能不能接力)。在技能目录运行 `python -B scripts/weapon_check.py --bear` |
| 江陵道 · 真吕布 | [江陵道救黄盖](skills/play-kov2/scripts/fbarr/RESCUE.md) → [挡刀取巫羽](skills/play-kov2/scripts/fbarr/CHENG.md) → [曹操与六令](skills/play-kov2/scripts/fbarr/CAO.md) → [两次借将](skills/play-kov2/scripts/fbarr/MEDAL.md) → [再战金牌与真吕布](skills/play-kov2/scripts/fbarr/DUEL.md) |
| 吴线 · 正门 | [取赤峰剑](skills/play-kov2/scripts/fbarr/WU.md) → [正门取天罡劈水扇](skills/play-kov2/scripts/fbarr/ICE.md) → [孙权战 13 组补伤](skills/play-kov2/scripts/fbarr/SUN.md) → [撤离与换甲](skills/play-kov2/scripts/fbarr/SUNRISE.md)。另练[子龙朱雀接大鹏展翅 14 连](skills/play-kov2/scripts/fbarr/PHOENIX.md) |
| 吴线 · 城后 | [城后打吕蒙](skills/play-kov2/scripts/fbarr/LUMENG.md) → [冲撞取风神袍](skills/play-kov2/scripts/fbarr/WINDCOAT.md) → [黄盖与孙权](skills/play-kov2/scripts/fbarr/WUHALL.md) |
| 吴线 · 城后第六章 | [孟优与油江](skills/play-kov2/scripts/fbarr/WUMOUNT.md) → [左慈与三熊](skills/play-kov2/scripts/fbarr/WUCRANE.md) → [孙权、曹操与八件奖励](skills/play-kov2/scripts/fbarr/WUEND.md) |
| 其他分支 | [第三章江夏双人与三人对照](skills/play-kov2/scripts/fbarr/JIANGXIA.md) · [四人同按与加入](skills/play-kov2/scripts/fbarr/PARTY.md) · [神龙古水七处来源与实测范围](skills/play-kov2/references/water.md) |

公开回放由按键和检查点组成。按[模拟器说明](skills/play-kov2/scripts/fbarr/README.md)自行准备游戏、BIOS 和本机程序后，用 `python -B finale.py "$roms" --compare` 从开机校验普通通关路线。仅研究某个关卡时，点表中对应的链接查看定位帧和按键。

## 游戏准备与多人分工

1. 取得本仓库后，保留 [skills/play-kov2](skills/play-kov2) 的完整目录。支持 Skill 的工具可把这个文件夹放进自己的技能目录。Computer Use、Skydive 或 Gemini 等桌面工具也可以直接读其中的 `SKILL.md` 和相对链接。
2. **游戏、ROM、BIOS 和模拟器由读者自行准备。** 本仓库只提供攻略、控制前端源码、测试和按键记录。请使用自己有权使用的本地文件。需要了解开源模拟器时可查 [FBA-RR 的 GitHub 仓库](https://github.com/TASEmulators/fbarr) 或 [MAME 的 GitHub 仓库](https://github.com/mamedev/mame)。
3. 已有对局先保留。新局请在自己的模拟器里确认 `Knights of Valour 2: Nine Dragons`、`kov2nd` 和 `M204XX`。原版 `kov2` 或 `kov2106` 没有血赵云。其他地区请先核对[分区指令](skills/play-kov2/references/hidden.md)。
4. 先试一次按键，再让 AI 接手。桌面模型需要实际的窗口观察和按键能力。遇到只能短按的工具，长按组合可由真人完成。

可以直接交给 AI 这条双人任务。

> 先读 play-kov2 的 SKILL.md。你控制 1P 普通孔明和 2P 血赵云，其他席位留空。确认群雄争霸 204 的 N 模式和多人连段。新开局时，依次到普通庞统、莽张飞、普通马超处输入三条密令，每条倒计时重置到 9 后再换头像，最后确认武将。进场后分别测试各自转向与普攻，再测两人同时攻击。第三章先争取红缨梨花枪，再走救少主拿五火神焰扇。没看到拾取证据就标记未确认。已有对局不要重置。

## 没装游戏也能先试

在仓库根目录用 Python 3.10 或更新版本运行以下命令。离线工具只用标准库，输出计划，不发送按键，也不会改游戏配置。

```text
python -B skills/play-kov2/scripts/kov2.py --offline --team 1:attack:right 2:attack:left
python -B skills/play-kov2/scripts/kov2.py --offline --region cn --unlock roster
python -B skills/play-kov2/scripts/team.py --team 孔明 血赵云 --want 红缨梨花枪 五火神焰扇
python -B skills/play-kov2/scripts/team.py --team 孔明 血赵云 --want 真吕布 许褚 --focus 刷分 --seal 1:牛金:1 1:张郃:0 2:曹仁:0 --space 1:0 2:2 --score 1:21229900 2:14310900
python -B skills/play-kov2/scripts/team.py --team 孔明 血赵云 黄忠 关羽 --gear 1:五火神焰扇:明光铠 2:红缨梨花枪:锁子甲 3:初始:无甲 4:初始:踏云天衣 --need 2:子龙朱雀 2:反伤 4:跳跃 --space 1:0 2:1 3:2 4:1 --ground 反刃甲 真方天画戟 --want 真方天画戟 天火双煞 张郃
python -B skills/play-kov2/scripts/team.py --team 孔明 血赵云 --want 牛金 徐晃 许褚 --focus 招降 --water-given --stock 1:神龙古水:0 2:神龙古水:1 --gauge 1:1 2:0
python -B skills/play-kov2/scripts/selftest.py
```

第一条预览两人同时攻击，应该同时包含 `j` 和 `z`，最后全部松开。要测键盘实际能否识别组合，在本地用浏览器打开[离线同按检测页](skills/play-kov2/assets/check-keys.html)。该页面只能显示浏览器收到的按键。

要读取已保存的 Nebula 键位，请使用 `--game-dir` 指向含 `nebula.exe` 的目录，或按[安装位置说明](skills/play-kov2/references/desktop.md#installation)设置环境变量。兼容中文和空格。技能内部命令以 `skills/play-kov2` 为工作目录。不要把游戏文件或个人配置复制到仓库。

## 用本地 API 练习

**实战规则**　AI 只读游戏状态，通过街机按键游玩。装备要靠拾取、换装或队友交接。禁止写游戏内存、改存档或用作弊工具。练习可以从同一快照重放不同按键，成绩按实际路线分别记录。

已有 Nebula 对局时先读[桌面操作](skills/play-kov2/references/desktop.md)。想让模型每几帧读取生命、坐标和背包，再同时控制四席，可以另开一个 [FBA-RR v007 练习实例](skills/play-kov2/scripts/fbarr/README.md)。需要自己准备上游源码和兼容的游戏文件。它可以[开窗观战](skills/play-kov2/scripts/fbarr/SPECTATE.md)或在后台运行，不会接管原来的窗口。判定依据和局限见 [204 工作 RAM](skills/play-kov2/references/ram-204.md)。

从仓库根目录运行 `python -B skills/play-kov2/scripts/armor_check.py` 可离线看 18 件护甲。加 `--read` 从本机前端读表，`--compare` 复演双人换甲，`--fire` 比较火攻与爆炸。三者择一，详见[操作和实血对照](skills/play-kov2/scripts/fbarr/ARMOR.md)。

## 分项练习

以下分别是中国版 204 N 的练习记录，使用过分支回放。按键序列只能复现相应的开机设置和路线。

| 目标 | 实测与复核入口 |
|---|---|
| 选人和同按 | [孔明与血赵云](skills/play-kov2/references/duo-204.md)开出十八人，2P 普攻、跳跃与待机分开验证。[三人和四人](skills/play-kov2/scripts/fbarr/PARTY.md)各席独立输入。实体键盘仍需本人测漏键。 |
| 边打边分道具 | [两至四人接敌练习](skills/play-kov2/scripts/fbarr/COACH.md)每四帧按现场位置分工，以背包确认第一处火焰弹。 |
| 走位和连段 | [十八将开场对照](skills/play-kov2/scripts/fbarr/PRACTICE.md)共 54 组。[曹仁战接力](skills/play-kov2/references/scoring.md)比较猛龙出闸末段补 A、落雷术和八阵图接子龙朱雀。 |
| 按对手分护甲 | [分甲示例](skills/play-kov2/references/armor.md)用 `team.py --against 黄盖 --threat 火` 配合 `--team`、`--gear`、`--ground` 和 `--hp`。先保取矛、控血等任务，再比较全部席位的防护和换手顺序。 |
| 背包与分装 | [首章与第二章回放](skills/play-kov2/scripts/fbarr/REPLAY.md)核对四次火焰弹投掷、首领和破闸。[三人转甲](skills/play-kov2/scripts/fbarr/BRONZE.md)演示选错装备栏会丢掉整叠物品。 |
| 第三章 | [取枪、救阿斗和井内四箱](skills/play-kov2/scripts/fbarr/LONGBAN.md)同局拿到红缨梨花枪、五火神焰扇、反刃甲。[张郃战](skills/play-kov2/scripts/fbarr/ZHANGHE.md)取得真方天画戟和张郃令。[孟获与赛马](skills/play-kov2/scripts/fbarr/MENGHUO.md)接到第四章。 |
| 第四章 | [魏船地下室](skills/play-kov2/scripts/fbarr/WEI.md)验证铁环、灯序、满包取物和左侧出口，附两次跳打的对照。[招降牛金](skills/play-kov2/scripts/fbarr/NIUJIN.md)实测两席轮换曹仁和张郃，保住七星灯。 |
| 第五章抢分 | [赤壁抢分](skills/play-kov2/scripts/fbarr/CHIBI.md)实测八阵图换牛金。血赵云绕到右边接应，43 连提高到 47 连，两席合计多 2,751,200 分。 |
| 第五章招降 | [留气抢收徐晃](skills/play-kov2/scripts/fbarr/XUHUANG.md)，孔明持牛金，血赵云收徐晃。另对照子龙朱雀还在打时插五火神焰扇下前 A 的时机，七连多打 33，八连多打 44。 |
| 降将取舍 | [十四种降将和特殊令的优先级](skills/play-kov2/references/allies.md)，按刷分、速杀、保命和后续招降分配。按实际席位记录剩余次数、空格和总分。 |

其他分支见[路线攻略](skills/play-kov2/references/routes.md)和[录像笔记](skills/play-kov2/references/video-study.md)。另见[各角色连招](skills/play-kov2/references/master.md)、[原版攻略](skills/play-kov2/references/classic-routes.md)和[可用接口](skills/play-kov2/references/observation.md)。

## 维护者发布新版

修改武将、首领、降将、特殊令牌或投掷资料后，在仓库根目录执行 `python -B tools/refresh_challenge.py --write`，再运行 `python -B tools/refresh_challenge.py --check`。同时核对[降将按键表](skills/play-kov2/references/combos-allies.md#十二名降将出招速查)和[虎符与令旗](skills/play-kov2/references/tokens.md)，随后按下面的步骤核对版本。

只更新自己的安装，请看[用户更新步骤](skills/play-kov2/references/local-agents.md#更新技能)。下面供修改仓库的人使用。版本记录覆盖 `skills/play-kov2`，单改仓库首页不会让已安装的技能显示有更新。

1. 在仓库根目录核对 `git status --short`，只暂存要发布的文件。将私人笔记、截图、游戏文件和导出的按键记录留在技能目录外。
2. 有技能改动时运行 `python -B tools/prepare_skill.py --write`。它将逐文件核对工作区和暂存区，内容一致才会更新 `assets/version.json`。用 `git add -- skills/play-kov2/assets/version.json` 暂存新指纹，再运行 `python -B tools/prepare_skill.py`。脚本本身不会暂存、提交、推送或连接网络。
3. 核对 `git diff --cached --check`，运行下列测试并更新本页实战进度。发布后从独立目录运行 `python -B scripts/update.py --check --json`，用 `commit` 核对公开提交，`target` 核对内容指纹。

```text
python -B -m unittest discover -s tools -q
python -B skills/play-kov2/scripts/selftest.py
python -B -m unittest discover -s skills/play-kov2/scripts/fbarr -q
```
