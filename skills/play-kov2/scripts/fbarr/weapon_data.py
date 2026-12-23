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
