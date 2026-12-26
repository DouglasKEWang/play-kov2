# 用 FBA-RR v007 在本机逐帧练习多人配合

双人连续实战见[实时双打](../../references/realtime.md)。在技能目录执行 `python -B scripts/live.py --check` 检查新版前端。实时模式下，`g.step_av()` 同步提交四席并返回一帧 448×224 BGRX 画面和 735 对 44.1 kHz 双声道采样，`g.motion()` 只读三个固定动作槽。前端通过管道提供数据，Python 客户端在同一个窗口播放。原有 `g.step()` 与分步练习继续可用。

[C 武将对战练习](../../references/challenge.md)使用 `party-motion-v1`。新版 `g.party_motion()` 只读 28～35 敌方与 36～39 己方的坐标、高度和动作。用 `g.combat()` 核对角色与实血，结合当前在场图像，避免把旧槽当成仍在进攻的首领。`attack_group` 只按已识别的夏侯惇招式解读。`g.motion()` 仍返回原三个槽。已有旧前端时用下文的 `--out` 指向另一个目录，再把新生成的程序交给 `challenge.py --exe`。

只需查数字时，在技能目录执行 `python -B scripts/weapon_check.py --archive` 或 `python -B scripts/armor_check.py --archive --boss 真吕布`。只读取玩家自备的 204 游戏包，不需要 BIOS 或可执行文件。见[表值和实时浮字](../../references/ram-204.md#读游戏包与拾取浮字)。

从技能目录运行 `python -B scripts/weapon_check.py --read`，也可在本目录运行 `python -B ../weapon_check.py --read`。前端的 `g.weapon_factors()` 只返回中国版 204 的 30 个武器编号和攻击因子。旧前端如无此项，按下方说明另建新目录构建。之前的回放不依赖这项。见[武器篇](../../references/weapons.md)。

本目录运行 `python -B ../weapon_check.py --compare --hero 马超` 试三件武器，去掉 `--hero 马超` 测全体。`--pairs` 单独核对同系双人分装。`--field` 在吴线和魏线分别复演[赤峰剑、毒龙铁胎弓和巫羽](../../references/weapons.md#普通孔明面对甘宁和曹操先看能否连上)。黄忠和猛黄忠用续关选人。`--twins` 复演[周泰战 126 连](../../references/scoring.md#周泰战让血赵云先过五千万分)、两人续关选人和玄铁鸳鸯简的掉落与换装。`--bear` 单独复演古墓吕布后血赵云的枪和两把戟。加 `--json` 查看每次命中的帧号和每组剩气。

这套命令行前端只跑 v007 自带的 `kov2p` 驱动，对应 VM204XX。实例从零启动，按输入推进，空闲时暂停。它不接管正在运行的 Nebula，不读写其他进程，不联网。每名角色有一组独立的街机按钮。这里能验证游戏内的多席输入，实体键盘会不会冲键还要另外测。

想让本地编程助手自己决定每一段按键，先看[终端实战指南](../../references/local-agents.md)。从技能目录运行 `python -B scripts/play.py doctor`。需要从源代码准备核心时，再按下文操作。

只读状态。禁止用写内存、编辑存档、改游戏程序或调用作弊工具来改变对局。要比较装备，先原样保存练习分支，再各自按 A 拾取，按 Start 核对防具盘，回到同一位置比较实血。

## 先选测试方式

- 检查全部离线测试，在本目录运行 `python -B -m unittest discover`。这一步只需 Python，无需游戏或模拟器。
- 实战验证需要 Windows x64、Python 3.10 以上、可在命令行运行的 MinGW-w64 x64 GCC 和 G++、下述上游源码，以及你有权使用的本地游戏与 PGM BIOS。开发时用的是 GCC 13.2 和 Python 3.13。

## 构建本地程序

1. 开源项目见 [FBA-RR 的 GitHub 仓库](https://github.com/TASEmulators/fbarr)。本前端只接受已核验的 v007 源码树，不保证上游当前分支与 v007 相同。已有相应源码的读者可直接使用本地目录，无需压缩包。
2. 把未改动的源码放在仓库之外，保留文件名和原始换行。确认源码根目录内有 `src/license.txt`，阅读原许可及各组件说明。编译产物、原许可、游戏、截图和存档都留在本地。
3. 在此目录开 PowerShell，根据自己电脑上的位置填写路径。构建目录要全新，放在源码和技能仓库之外。

```powershell
$source = Read-Host '本地 v007 源码根目录，内含 src 子目录'
$localBuild = Read-Host '新的本机构建目录'
$roms = Read-Host '已有 kov2nd.zip 和 pgm.zip 的目录'
python -B build.py "$source" --verify-only
python -B build.py "$source" --out "$localBuild"
$env:KOV2_PGM_EXE = Join-Path "$localBuild" 'kov2pgm.exe'
python -B duo.py "$roms"
python -B elements.py "$roms" --compare
```

`--verify-only` 校验整个 `src` 文件树。构建时会再次校验，再在临时目录内逐一编译。遇到版本或换行不符请核对本地源码。输出目录包含静态链接的命令行程序、原许可全文和用于检查本地文件一致性的 `build.json`。只使用自己从已核验源码生成的程序。若不使用环境变量，可运行 `python -B duo.py "$roms" --exe "$localBuild\kov2pgm.exe"`。

游戏读入使用 v007 的 ROM 清单，匹配长度和 CRC。程序从 `kov2nd.zip` 读 12 项，从 `pgm.zip` 读 3 项，选择官方菜单中的 Older BIOS 和 China 地区。读取时不解压到磁盘，不改名，不补缺失文件。任一项不匹配就停下。现代驱动中的同名条目可能指向别的版本。

## 复现双人验证

**正常新开局。** `duo.start(g)` 先核对 1P 普通孔明、2P 血赵云的选框。F2234 见两席，1P 依次到普通庞统、莽张飞、普通马超，F2330、F2410、F2506 分别核对令旗、虎符、真方天画戟。F2558 再查三项和最终头像，F4479 检查首战。三四人调用 [party.start](PARTY.md)，单人练习也用 [selection.py](selection.py) 的相同顺序。

**只测选人。** 在此目录用 `python -B ../selection_check.py --run --players 1 2 3 4 --mode E N R C`。逐条等倒计时从 7 回到 9。E 仅作九人页对照。详见[四模式和光标绕行](../../references/hidden.md)。

**历史五次与六次对照。** 下表对应 `duo.py` 单独运行的 `probe`，保留只在普通马超处输入的旧步骤，供复现实验。默认只在终端报告结果。需要看图时加 `--out` 并指定一个新的本地目录。每张图为原始 448 × 224 帧。

| 帧 | 画面与操作 |
| --- | --- |
| 1856 → 1916 | 绿色模式页由 14 人变为 18 人，N 一般任务高亮，已选多人连段。1P 始终按住 B+D，期间点左、左、C、C、右，每次回到只按住 B+D。每段 4 帧，共 44 帧，之后全松。 |
| 2330 | 1P 在普通马超，2P 在左上角血赵云。 |
| 2378 → 2438 | 1P 按 B+C+D 4 帧、全松 4 帧，重复六次。刚结束时倒计时是 7，再等 60 帧时回到 9。同一起点只按五次，第 2438 帧为 6。回到 9 即判定该条密令成功。另见[同局取得真方天画戟](ZHANGHE.md)。 |
| 2558 → 4479 | 1P 移到普通孔明，2P 保留血赵云，确认并进入第一章。 |
| 4495 → 4509 | 两人分开后保存现场。每次重载，1P 松手，2P 分别按 A、按 B 或不按。三张图分别显示刺枪、跳跃、待机。重复 A 分支时对比完整画面、工作 RAM 和帧号。 |

参考帧校验只适合上述冷启动流程。不同步时 `start` 会在首次画面差异处停止继续按键。可先用 `g.snap(...)` 查看当时画面。机器时钟会造成跨进程的 RAM 差异，整块 RAM 只在同一进程内做存档对照。

## 选一段练习

所有命令都在本目录运行，沿用上文的 `$roms` 和 `$env:KOV2_PGM_EXE`。只给本地独立实例发街机输入。默认终端没有游戏窗口，想看动作按[观战说明](SPECTATE.md)使用 `--watch`。每次从开机开始，要跳到后面的教学点会先快速跑完前段。

| 练习 | 命令 |
|---|---|
| [十八将各练三种输入](PRACTICE.md) | `python -B practice.py "$roms" --all` |
| [四人同场与各自背包](PARTY.md) | `python -B party.py "$roms" --players 4 --panels` |
| [两到四人按当前局面接敌和捡火焰弹](COACH.md) | `python -B coach.py "$roms" --players 4 --collect-fire` |
| [三人转甲与误丢整叠](BRONZE.md) | `python -B bronze.py "$roms" --watch --start-at 16950 --paused` |
| [第一章收将、第二章破闸和曹仁接力](REPLAY.md) | `python -B replay.py "$roms" --relay` |
| [救少主和井内四箱](LONGBAN.md) | `python -B longban.py "$roms" --compare-well both` |
| [真方天画戟、换装与收张郃](ZHANGHE.md) | `python -B zhanghe.py "$roms" --swap --recruit` |
| [孟获、双人赛马与第四章](MENGHUO.md) | `python -B menghuo.py "$roms"` |
| [魏船双门、两次跳打、分装和出舱](WEI.md) | `python -B wei.py "$roms" --compare-candles` |
| [收牛金、保七星灯与赤壁开场用令对照](NIUJIN.md) | `python -B niujin.py "$roms" --compare` |
| [赤壁八阵图换牛金，血赵云接 47 连](CHIBI.md) | `python -B chibi.py "$roms" --compare` |
| [抢收徐晃，子龙朱雀期间五火神焰扇补伤害](XUHUANG.md) | `python -B xuhuang.py "$roms" --compare` |

## 后半程怎么选

每条命令都会从开机复演所需前段，挑目标运行一条即可。续接现场需满足对应模块的帧号、画面校验值和版本。不同路线的背包、分数和输入不能直接拼接。

| 练习 | 命令 |
|---|---|
| [江夏的神龙古水](JIANGXIA.md)，席位可换 2、3、4 | `python -B jiangxia.py --roms "$roms" --players 3` |
| [左角 113 连与奖命](CORNER.md) | `python -B corner.py "$roms" --compare` |
| [牛金与血赵云十轮接到 214 连](RELAY214.md) | `python -B relay214.py "$roms" --compare` |
| [214 连后收徐晃，五组右下收招对照](WIN214.md) | `python -B win214.py "$roms" --compare` |
| [刷分后收徐晃](RECRUIT.md) | `python -B recruit.py "$roms" --compare` |
| [北彝陵收许褚、一牌补六将](NORTH.md) | `python -B north.py "$roms" --compare` |
| [北彝陵右室点火撞车、分甲与四箱](RIGHT.md) | `python -B right.py "$roms" --compare` |
| [北彝陵救程昱取巫羽](GOLDEN.md) → [华容道军令状补五、六、七将对照](SEVEN.md) | `python -B seven.py "$roms" --compare` |
| [孔明八阵图托起孟优，许褚泰山压顶，七将补至十五次](AXU.md) | `python -B axu.py "$roms" --compare` |
| [血赵云跳打兽头，双人靠木牛补给](WOOD.md) | `python -B wood.py "$roms" --compare` |
| [沙摩柯 · 孔明点 A 弹飞，许褚坐压接六丁开山 9 连](HAMMER.md) | `python -B hammer.py "$roms" --compare` |
| [沙摩柯后半战、木牛补给和双人机关](GROTTO.md) | `python -B grotto.py "$roms"` |
| [两本道书、四个木人与古墓吕布](SANCTUM.md) | `python -B sanctum.py "$roms"` |
| [古墓选 B 收吕布，对照 A 取方天画戟](LUBU.md) | `python -B lubu.py "$roms" --compare` |
| [倒数撤离、超时扣命和三熊阵](DEN.md) | `python -B den.py "$roms" --compare` |
| [吕布与许褚打双首领，掉命对照与结算](TWIN.md) | `python -B twin.py "$roms" --compare` |
| [江陵道救黄盖](RESCUE.md) → [张辽战分令](CART.md) → [救程昱取巫羽](CHENG.md) → [无损过曹操](CAO.md) | `python -B cao.py "$roms" --compare` |
| [第六章借将补给、再战金牌落点](MEDAL.md) | `python -B medal.py "$roms"` |
| [再战金牌与真吕布，17 组对照](DUEL.md) | `python -B duel.py "$roms" --compare` |
| [常规路线，另可选 wagon 或 gourd](YILING.md) | `python -B yiling.py "$roms" --route north --compare` |
| [华容道](HUARONG.md) → [孟优](MENGYOU.md) → [油江神龙古水](RAFT.md) → [古墓左慈](TOMB.md) → [普通终战结算](FINALE.md) | `python -B finale.py "$roms" --compare` |
| [吴船赤峰剑](WU.md) → [南郡正门取天罡劈水扇](ICE.md) → [孙权战三武器插招](SUN.md) | `python -B sun.py "$roms" --compare` |
| [正门撤出右下角、真方天画戟与换甲](SUNRISE.md) | `python -B sunrise.py "$roms" --compare` |
| [孙权 · 漏 A 的对照与子龙朱雀接大鹏展翅 14 连](PHOENIX.md) | `python -B phoenix.py "$roms" --compare` |
| [南郡城后吕蒙、借还和补气](LUMENG.md) | `python -B lumeng.py "$roms" --compare` |
| [长廊冲撞取风神袍与步速](WINDCOAT.md) | `python -B windcoat.py "$roms" --compare` |
| [城后黄盖、孙权、神龙古水和两次借曹仁](WUHALL.md) | `python -B wuhall.py "$roms" --compare` |
| [孟优、换武器、军令状与油江](WUMOUNT.md) | `python -B wumount.py "$roms" --compare` |
| [古墓、青龙神器与三熊](WUCRANE.md) | `python -B wucrane.py "$roms" --compare` |
| [城后孙权、曹操、玄武神器与结算](WUEND.md) | `python -B wuend.py "$roms" --compare` |

## 让 AI 接手

在本目录或将它加入 Python 的模块搜索路径后，传入本机的游戏目录。下面的函数从第一章取得同一个双人现场，在两个候选动作之间回退。示例使用前面设置的 `KOV2_PGM_EXE`，也可传入 `PGM(roms, region=0, exe=exe_path)`。

```python
from duo import PGM, start

def compare_actions(roms):
    with PGM(roms, region=0) as g:
        start(g)
        g.step(16, "left", "up+right")
        g.save(0)
        observations = {}
        for action in ("a", "b", ""):
            g.load(0)
            g.step(4, p2=action)
            g.step(10)
            observations[action] = (g.frame, g.png(), g.ram())
        return observations
```

- `g.step(n, p1, p2, p3, p4)` 同时施加每席输入并推进 n 帧。默认 1 帧，未给出的席位全松。可用 `coin start up down left right a b c d`，组合如 `right+a`。同一席的反向输入会被拒绝。连续点按需插入松手帧。
- `g.frame` 为当前帧号。`g.screen()` 返回 BGRX 字节，`g.png()` 返回 PNG 字节。`g.snap(path)` 只创建新图，不覆盖现有文件。
- `g.ram()` 返回只读的 128 KiB 普通 68K 工作 RAM 副本，按 CPU 大端字节序排列。偏移 0 对应 `0x800000`，最后一个字节对应 `0x81ffff`。`kov2_state.read_ram(g.ram())` 将已校准的字段转成字典。见[各席生命、位置、物品和不确定项](../../references/ram-204.md)。
- `g.defense()` 在同一帧读取 18 件常规护甲与 21 种来袭来源对 18 名武将的数值。旧前端需用新目录重建。见[C 模式正常拾取与双人对照](ARMOR.md)。
- `g.combat()` 另读当前战斗槽的实血、角色、形态和冰火雷爆系数。见[按目标选招](../../references/elements.md)。更新过脚本要用新目录重建前端。`elements.py --compare` 独立开机两次，验证同一输入在 15 个时点的画面与血条一致，再核对存档和恢复后的实血。
- `g.save(slot)` 和 `g.load(slot)` 使用原生 BurnStateCompress / BurnStateDecompress。0 至 31 号槽位随进程结束清空。
- 中国版 204 的 `practice-state-v1` 构建另支持[本机练习快照](../../references/checkpoints.md)。`g.save_practice(path)` 和 `g.load_practice(path)` 只保存和恢复本机用户在同一可执行文件下封装的完整状态。只用 `.kovsave`，没有写内存、导入明文或局部编辑指令。复测优先用 `checkpoints.restore`，它会核对目标帧并处理刚恢复时的调色板延迟。

## 构建边界和已知限制

核心来自 v007 原始源码。只注册 `kov2p` 与 PGM BIOS，使用 Musashi 和非汇编 CPU 核心。前端关闭可选的 Lua、金手指、IPS 和高分记录，不打开图形或声音设备。宿主适配文件为旧版 ARM7 页表分配与本机指针宽度相称的空间，并满足未调用的汇编 Lua 回调声明。它们不改上游文件、游戏数据或驱动逻辑。

这是旧版模拟器。原驱动自身带有兼容性警告，旧版 68K 宿主代码在 64 位编译时也有指针转换警告。已核对十八将开局、三人和四人输入、双人多个分支、魏船与吴船、徐晃战 113 连和 214 连、子龙朱雀插招、招降和常规路线终战。每条记录只覆盖对应分支。发生进程退出、画面差异或动作异常时保留最后确认的输入序列，停止自动推进。
