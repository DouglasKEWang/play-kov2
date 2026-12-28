"""M204 固定武器因子。属性、普通 A 和 B 招按角色另核，不从一个字节推断。"""
# 物品编号末字节，名称，普通攻击因子，属性。没有附加属性的武器仍可发动属性招。
CATALOG = {
    0x3D: ("大砍刀", 64, "普通"),
    0x3E: ("青龙偃月刀", 72, "普通"),
    0x3F: ("方天画戟", 93, "普通"),
    0x40: ("蛇矛", 64, "普通"),
    0x41: ("丈八蛇矛", 72, "普通"),
    0x42: ("长枪", 64, "普通"),
    0x43: ("红缨梨花枪", 76, "普通"),
    0x44: ("长弓", 64, "普通"),
    0x45: ("毒龙铁胎弓", 72, "毒"),
    0x46: ("祝融神火弓", 88, "火"),
    0x47: ("猛虎劈山弓", 128, "爆炸"),
    0x48: ("长剑", 64, "普通"),
    0x49: ("倚天剑", 80, "普通"),
    0x4A: ("青釭剑", 96, "普通"),
    0x4B: ("玄铁鸳鸯简", 71, "眩晕"),
    0x4C: ("五火神焰扇", 96, "火"),
    0x4D: ("天罡劈水扇", 82, "冰"),
    0x4E: ("匕首", 64, "普通"),
    0x4F: ("血匕首", 76, "普通"),
    0x50: ("飞天虎爪", 85, "普通"),
    0x51: ("弯刀", 64, "普通"),
    0x52: ("吴钩", 80, "普通"),
    0x53: ("巫刀", 77, "普通"),
    0x54: ("长槊", 64, "普通"),
    0x55: ("盘龙三节棍", 52, "普通"),
    0x59: ("凤翔烈阳刀", 82, "火"),
    0x5C: ("真方天画戟", 73, "火"),
    0x5D: ("天火双煞", 82, "火、雷"),
    0x61: ("巫羽", 91, "爆炸"),
    0x62: ("赤峰剑", 77, "雷"),
}
BASE = {"关羽": "大砍刀", "张飞": "蛇矛", "赵云": "长枪", "马超": "长剑", "黄忠": "长弓",
        "孔明": "长剑", "貂蝉": "匕首", "庞统": "弯刀", "孙权": "长槊"}
SIZE = 2 * len(CATALOG)
IDS = {name: f"0x02{key:02X}" for key, (name, _, _) in CATALOG.items()}


# C 武将对战中的真实拾取。下表的键是 HUD 武将编号，隐藏变体比普通武将大 9。
CHALLENGE = {
    0: (0x3D, 0x3E, 0x59), 1: (0x40, 0x41), 2: (0x42, 0x43),
    3: (0x44, 0x46, 0x47, 0x5D), 4: (0x48, 0x49, 0x4A),
    5: (0x48, 0x4C, 0x4D), 6: (0x4E, 0x4F, 0x50),
    7: (0x51, 0x52, 0x53), 8: (0x54, 0x55),
}
MOVES = ("236", "46", "28", "82", "41236")


def power_percent(factor):
    """M204 POWER goes toward zero even for 52/64. The game omits a zero label."""
    if type(factor) is not int or not 0 < factor <= 255:
        raise ValueError("武器因子无效")
    delta = factor - 64
    return (-1 if delta < 0 else 1) * (abs(delta) * 100 // 64)


def power_text(factor):
    percent = power_percent(factor)
    return f"POWER {percent:+d}%" if percent else "基准 0%"


def blocked(hero, key):
    """五组方向 B，返回实测未耗气的组。未做全组对照则返回 None。"""
    if type(hero) is not int or not 0 <= hero < 18:
        raise ValueError("需要普通或隐藏武将编号 0～17")
    if hero == 11 and key in (0x3F, 0x5C):
        return MOVES[:3]  # N 一般任务，血赵云。不同武将另测。
    if hero == 5 and key in (0x61, 0x62):  # 巫羽在魏线，赤峰剑在吴线
        return ()
    if hero == 14 and key == 0x62:  # 智孔明只验证了赤峰剑，巫羽仍待核对
        return ()
    if hero in (3, 12) and key == 0x45:  # 续关进入黄忠或猛黄忠，正门取得毒龙铁胎弓
        return ("236",) if hero == 12 else ()
    if hero in (4, 13) and key == 0x4B:  # 吴线正门，持玄铁鸳鸯简。236 先跳
        return ()
    if key not in CHALLENGE[hero % 9]:
        return None
    if key == 0x4A:
        return MOVES[:2]  # 两位马超的第一组要先跳
    if hero == 12 and key in (0x46, 0x47):
        return ("236",)
    if key == 0x50:
        return MOVES[1:] if hero == 15 else MOVES[1:4]
    if key == 0x55:
        return MOVES[:3] if hero == 17 else MOVES[:2]
    return ()


def decode(raw):
    """Reject misaligned keys and different revisions. Return only the numbers actually read."""
    if len(raw) != SIZE:
        raise ValueError("中国版 204 武器表长度不符")
    values = {}
    for i, (key, (name, factor, _)) in enumerate(CATALOG.items()):
        code, value = raw[2*i:2*i+2]
        if code != key or value != factor:
            raise ValueError(f"{name} 的物品编号或攻击因子不符，停止套用中国版 204 数据")
        values[IDS[name]] = value
    return values


def reference():
    """Names and effects are annotations. Factors alone do not predict total damage."""
    return {IDS[name]: factor for name, factor, _ in CATALOG.values()}
