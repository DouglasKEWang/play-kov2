"""Short motions for China 204. All distances are provisional foot-to-foot ranges."""
from dataclasses import dataclass

if __package__:
    from .pgm import A, B, DOWN, LEFT, RIGHT, UP
else:
    from pgm import A, B, DOWN, LEFT, RIGHT, UP


@dataclass(frozen=True)
class Style:
    reach: int
    taps: int
    finish: str
    range_x: int
    boss: str
    boss_range: int


# Keyed by combat role, not HUD portrait order. A technique is a single
# directional motion. Only the caller may decide to begin the next one.
STYLES = {
    0: Style(78, 4, "28A", 110, "46B", 124),     # 关羽
    1: Style(75, 4, "236A", 95, "28B", 124),     # 张飞
    2: Style(94, 4, "28A", 112, "46B", 105),    # 赵云
    3: Style(65, 4, "236A", 118, "236B", 146),  # 黄忠
    4: Style(66, 4, "236A", 112, "28B", 148),   # 马超
    5: Style(67, 4, "236A", 144, "46B", 171),   # 孔明
    6: Style(56, 3, "28A", 78, "236B", 134),    # 貂蝉
    8: Style(82, 3, "28A", 116, "46B", 171),    # 庞统
    9: Style(80, 4, "28A", 108, "236B", 117),   # 孙权
    11: Style(78, 4, "28A", 110, "46B", 124),   # 逆关羽
    12: Style(72, 4, "236A", 96, "28B", 124),   # 莽张飞
    13: Style(99, 4, "28A", 120, "46B", 105),   # 血赵云
    14: Style(68, 4, "236A", 114, "46B", 155),  # 猛黄忠
    15: Style(69, 4, "28A", 92, "28B", 148),    # 锦马超
    16: Style(68, 4, "236A", 144, "28B", 148),  # 智孔明
    17: Style(55, 4, "28A", 80, "236B", 134),   # 伪貂蝉
    19: Style(74, 3, "6A", 94, "236B", 148),    # 隐庞统，在第四刀击飞前接前+A
    20: Style(80, 4, "236A", 111, "46B", 113),  # 霸孙权
}


def motion_key(command, side, age):
    """Return None at the end. Releasing between actions is the owner's job."""
    if side not in (LEFT, RIGHT) or age < 0:
        raise ValueError("需要确认朝向和动作时间")
    attack = A if command[-1] == "A" else B
    if command in ("28A", "28B"):
        return DOWN if age < 4 else UP | attack if age < 8 else None
    if command in ("236A", "236B"):
        return DOWN if age < 3 else DOWN | side if age < 6 else side | attack if age < 9 else None
    if command == "6A":
        return (side | A) if age < 3 else None
    if command == "41236B":
        back = LEFT if side == RIGHT else RIGHT
        steps = back, back | DOWN, DOWN, DOWN | side, side | B
        return steps[age//3] if age < 15 else None
    if command == "82B":
        return UP if age < 3 else DOWN | B if age < 6 else None
    if command == "46B":
        return (LEFT if side == RIGHT else RIGHT) if age < 4 else side | B if age < 8 else None
    raise ValueError("未知的短招输入")
