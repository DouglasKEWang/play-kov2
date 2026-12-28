"""按当前武器、气量、脚点、实血、招式状态和活跃首领组合查找短动作。"""

import json
from pathlib import Path
import re

if __package__:
    from .arena_rounds import OFFICERS
    from .arena_short import legal_special, needle_pose
    from .arena_pot import DRINK, RESERVE, reserve_pair
    from .reactions import PLAYER_ROLES
else:
    from arena_rounds import OFFICERS
    from arena_short import legal_special, needle_pose
    from arena_pot import DRINK, RESERVE, reserve_pair
    from reactions import PLAYER_ROLES

FOLDER = Path(__file__).resolve().parents[2] / "assets" / "arena"
MOVES = frozenset(
    "连打 点按 起手 回身 拉齐 冲撞 蹲避 突围 跳攻 稳住 上 下 进 退 上进 上退 下进 下退 挡 背挡 长挡 快刺 快挑 28A 236A 6A 46B 28B 82B 236B 41236B 续按A 原地跳 空中下刺 追加一击".split()
) | {DRINK, RESERVE}


def validate(rows, hero, double):
    if type(hero) is not int or not 0 <= hero < len(PLAYER_ROLES) or type(double) is not bool:
        raise ValueError("角色或赛制无效")
    if not isinstance(rows, list) or len(rows) > 16000:
        raise ValueError("局面数量无效")
    tips = {}
    for r in rows:
        if not isinstance(r, list) or len(r) not in ((18, 26) if double else (18,)):
            raise ValueError("战斗状态长度无效")
        gear, bars, role, hp = r[:4]
        if gear is not None and (not isinstance(gear, str) or not re.fullmatch("0x02[0-9A-F]{2}", gear)):
            raise ValueError("手持装备格式无效")
        if bars is not None and (type(bars) is not int or not 0 <= bars <= 5):
            raise ValueError("气量无效")
        if (
            any(type(x) is not int or abs(x) > 65535 for x in r[2:-1])
            or role != PLAYER_ROLES[hero]
            or not 1 <= hp <= 128
        ):
            raise ValueError("人物状态无效")
        slots = set()
        for i in range(9, len(r) - 1, 8):
            slot, boss, life = r[i : i + 3]
            if slot not in range(28, 36) or slot in slots or boss not in OFFICERS or life <= 0:
                raise ValueError("首领状态无效")
            slots.add(slot)
        k = tuple(r[:-1])
        if (
            k in tips
            or not isinstance(r[-1], str)
            or r[-1] not in MOVES
            or (r[-1] == "续按A" and role != 12)
            or (
                r[-1] == "原地跳"
                and (
                    r[6:8] != [2, 0]
                    or not (role == 17 or (role == 9 and gear == "0x0254" and r[10] == 44 and r[15] < 0))
                )
            )
            or (r[-1] in ("空中下刺", "追加一击") and not needle_pose(role, r[6], r[7], r[-1]))
            or (r[-1].endswith("B") and not legal_special(hero, gear, bars, r[6], r[7], r[-1]))
            or (
                r[-1] == RESERVE
                and (
                    not double
                    or bars != 1
                    or len(r) != 26
                    or not reserve_pair(hp, [(r[10], r[11]), (r[18], r[19])], supply=4)
                )
            )
            or (r[-1] == DRINK and bars != 0)
            or (r[-1] == "突围" and hp <= 8)
        ):
            raise ValueError("应对动作无效或同一局面重复")
        tips[k] = r[-1]
    return tips


def readings(hero, double):
    validate([], hero, double)
    table = FOLDER / (("d" if double else "s") + str(hero) + ".json")
    if not table.exists():
        return {}
    if table.is_symlink() or not table.is_file() or table.stat().st_size > 2 * 1024 * 1024:
        raise ValueError("局面表无效")
    return validate(json.loads(table.read_bytes()), hero, double)
