# 游戏信息从哪里读

[入口](../SKILL.md) · [双人对照](duo-204.md) · [桌面操作](desktop.md)

**读取权限仅用于观察。** 禁止写游戏内存、篡改存档或借用作弊工具。装备看防具盘，血量看同帧实血。值不一致就暂停核对，不能把数字改成预期结果。练习比较同一快照后的不同按键，保留失败记录。

让逐帧逻辑在本地判断，桌面 AI 处理选人、分路、武器分配和异常。只接入了截图工具时，就把判断范围限定在画面可见的内容。`kov2.py`、`team.py` 做离线规划。`scripts/fbarr` 下的控制前端可向自己启动的本地实例发键并读取同一帧的状态。

| 信息来源 | 能回答什么 | 容易误判的地方 |
|---|---|---|
| Nebula 控制面板、保存的 `Config` | 2P 当前对应 Z 还是 Joy 1，是否有重名按键 | 设置可能未保存。只能判断映射，无法证明按键已生效 |
| 输入记录 `.INP` | 某一段是否记录到两席输入，保持了几帧 | 按下 A 不表示出招成功。含起点数据的本地录像不要上传 |
| 窗口画面 | 模式、头像、血条、分数、物品栏、命中或受击 | 人物会重叠，命中数字可能来自道具或队友。逐一停手作对照 |
| [Nebula 存档或起始录像](nebula-probe.md) | 当时的得分、玩家位置候选、背包 | `.INP` 的起始状态不会随录像后续输入变化，不能作实时信号 |
| [本地 FBA-RR 实例](../scripts/fbarr/README.md) | 输入、画面、128 KiB 工作内存、同一实例的存取档 | 本地逐步推进。只覆盖已对照的 M204 字段 |
| [FBA-RR Lua](fbarr-probe.md) 与 [MAME Lua](mame-probe.md) | 兼容实例的脚本观测 | 导出的字段、地区、版本和时钟要逐一验。不能当成另一个核心的地址表 |

## 直接用状态控制

如允许独立开局，先完成[构建和选人](../scripts/fbarr/README.md)。以下代码从已验证的 204 双打首战开始。脚本目录为 `scripts/fbarr`。

```python
from pgm import PGM
from duo import start
from kov2_state import read_ram

def observe_pair(roms):
    with PGM(roms, region=0) as g:
        start(g)
        before = read_ram(g.ram())
        if before['pause_combat'] or set(before['players']) != {1, 2}:
            return before
        g.step(4, 'left', 'up+right')
        g.step(4)
        return read_ram(g.ram())
```

需要脚底和朝向时，用 `read_ram(g.ram(), sprites=True)`。血条、满气、所持武器、普通背包、防具、落物、画面提示和特殊场景见[字段说明](ram-204.md)。摄像机移动会改变屏幕坐标，按实际纵深对齐。张郃投降后孟获仍可能在 `second_boss`，不能看到 `boss` 为空就判定过关。显示状态与数值冲突时，先松手看图。

每 1 至 4 帧由本地程序更新一次。只在掉物、意外受伤、对话或身份变化时给上层模型发事件。人眼要看时用 [观战窗](../scripts/fbarr/SPECTATE.md)。它显示核心正在渲染的图像。等待调用时核心停在最后一步，观战暂停和读档回看也是人为停下。没有验证通用攻击起手、受击框或全部无敌帧，不能靠血条和包围盒预测所有反击。

## Nebula 2.25b

同一可执行文件的原版包在 `Docs/CHEATS.TXT` 中说明了名为 `NEBULAIPC` 的共享区，列出 64 KiB 游戏 RAM 和帧结束通知 `NEBULAVBLANK`。204 测试包没附这份说明。测试时查询现有映射和事件，均未找到可直接使用的对象。文档也涉及由客户端先建立共享区的方式，本次没有创建、写入或清零任何共享区。仅凭查询不到现有对象，不能断言版本不支持。

[MAME 的 PGM 主 RAM 映射](https://github.com/mamedev/mame/blob/master/src/mame/igs/pgm.cpp#L303)长 128 KiB。不能假定另一款模拟器描述的 64 KiB 共享区覆盖整个 PGM 地址范围。没有经过对照的血量、坐标、硬直和连击字段统一标为未知。

## 有兼容游戏包时可评估 MAME Lua

[MAME](https://github.com/mamedev/mame) 逐帧回调可在本地通知逻辑处理新帧，内存接口支持按地址空间读取数值。先核对 [MAME 对 204 的文件要求](https://github.com/mamedev/mame/blob/master/src/mame/igs/pgm.cpp#L2792-L2797)。这次所用的 Nebula `kov2nd` 与 MAME 的 `kov2p204` 至少有一个组件校验不同，不能靠改名确认兼容。不要为切换工具中断读者的对局。

### 怎样验收一个更快的读取器

- 只读采样，先用画面的倒计时和两席分数作为对照。暂停时数据应稳定，切场后要重新核验。
- 让 1P 不动、2P 单独换线，再反过来。确认两人的位置字段没有串位，能区分人物移动与卷轴移动。
- 把普攻命中、空挥、受击和用物分别记录。若用物也让 HIT 上升，需要一并看动作和库存，才能识别枪招。
- 实时处理只保留必要变化，例如席位、当前动作、分数变化、受击、拾取与选项。遇到场景转换、读数矛盾或身份不明确，再用一张当前画面复核。不把整段内存传给模型。
