"""M204 只读护甲表和来袭系数。参考值也可离线使用。"""
# 选人编号与战斗角色号不同，尤其是隐藏武将。
ROLES = {
    0: "关羽", 1: "张飞", 2: "赵云", 3: "黄忠", 4: "马超", 5: "孔明",
    6: "貂蝉", 8: "庞统", 9: "孙权", 11: "逆关羽", 12: "莽张飞", 13: "血赵云",
    14: "猛黄忠", 15: "锦马超", 16: "智孔明", 17: "伪貂蝉", 19: "隐庞统", 20: "霸孙权",
}
FOES = {
    29: "夏侯惇", 26: "曹仁", 32: "张郃", 41: "孟获", 30: "牛金", 39: "徐晃",
    31: "许褚", 24: "程昱", 22: "曹操", 42: "孟优骑象", 45: "孟优下象", 43: "沙摩柯",
    35: "甘宁", 36: "周泰", 38: "吕蒙", 37: "黄盖", 9: "孙权", 64: "木人",
    44: "左慈", 40: "吕布", 46: "真吕布",
}
# 名称、普通伤害因子、抗性位、防偷位、表外特性。后者不能从前三个数推导。
CATALOG = {
    0x69: ("青铜甲", 57, 0, 128, ()),
    0x6A: ("锁子甲", 56, 128, 0, ()),
    0x6B: ("明光铠", 55, 128, 0, ()),
    0x6C: ("蚩尤战甲", 56, 48, 0, ()),
    0x6D: ("秦皇宝甲", 54, 1, 0, ()),
    0x6E: ("霸王战甲", 55, 132, 0, ()),
    0x6F: ("蛮王藤甲", 51, 9, 0, ()),
    0x70: ("鹤羽宝衣", 54, 6, 0, ()),
    0x71: ("鱼鳞宝衣", 54, 48, 0, ()),
    0x72: ("于吉仙衣", 55, 132, 0, ()),
    0x73: ("太平道袍", 58, 64, 0, ()),
    0x74: ("天师道袍", 56, 10, 128, ()),
    0x75: ("张鲁战袍", 53, 192, 0, ()),
    0x76: ("踏云天衣", 58, 8, 0, ("跳跃",)),
    0x77: ("反刃甲", 58, 0, 0, ("反伤",)),
    0x79: ("金丝战袍", 60, 0, 0, ("抗打断",)),
    0x7A: ("风神袍", 59, 0, 0, ("加速",)),
    0x7B: ("黄袍", 61, 0, 0, ("集气",)),
}
BASE = dict(zip(ROLES.values(), (64, 58, 64, 64, 64, 76, 68, 72, 52,
                                66, 60, 66, 66, 66, 78, 70, 72, 54)))
EXCEPTIONS = {
    "张郃": {"孙权": 40, "霸孙权": 44},
    "孙权": {"张飞": 64, "莽张飞": 66, "孙权": 48, "霸孙权": 44},
    "木人": {"张飞": 64, "莽张飞": 66},
}
SIZE = 19 * 4 + 18 + 21 * 19
# 在 N 模式选人后从 combat() 核对。顺序为冰、火、雷、爆。
CHANNELS = {
    0: (92, 88, 88, 88), 1: (92, 88, 88, 92), 2: (92, 88, 88, 88),
    3: (92, 88, 88, 88), 4: (92, 88, 88, 88), 5: (84, 85, 80, 80),
    6: (86, 88, 82, 82), 8: (82, 82, 78, 78), 9: (70, 74, 90, 80),
    11: (92, 88, 88, 88), 12: (92, 88, 88, 88), 13: (92, 88, 88, 88),
    14: (92, 88, 88, 88), 15: (92, 88, 88, 88), 16: (84, 85, 80, 80),
    17: (86, 88, 82, 84), 19: (82, 82, 80, 80), 20: (70, 74, 90, 80),
}
FIELDS = ("ice64", "fire64", "lightning64", "blast64")


def opening_loss(foe, role, armor, attack):
    """Only the three measured hits in the two C openings. No generic damage forecast."""
    if role not in (5, 13) or (armor != 0 and not 0x69 <= armor <= 0x75):
        raise ValueError("仅核对两席与开场十三甲")
    power = {("黄盖", "火"): 16, ("沙摩柯", "爆"): 14, ("沙摩柯", "火"): 20}.get((foe, attack))
    if not power or (foe == "沙摩柯" and attack == "火" and armor not in (0x6F, 0x75, 0x6D, 0x6B)):
        raise ValueError("没有这一招的同帧对照")
    scale, mask = CATALOG[armor][1:3] if armor else (64, 0)
    base = power * BASE[ROLES[role]] * scale // 4096
    if attack == "火":
        return base // 2 if mask & 128 else base * CHANNELS[role][1] // 64
    return base if mask & 2 else base * CHANNELS[role][3] // 64


def tags(mask, extra):
    # 两件都出现 0x30，无法单凭这两件区分 0x10 与 0x20 的语义。
    result = tuple(name for bit, name in ((128, "防火"), (64, "防毒"), (8, "防雷"),
                                          (4, "防晕"), (2, "防爆"), (1, "防冰")) if mask & bit)
    if mask & 0x30 == 0x30:
        result += ("防木化", "防混乱")
    return result + (("防偷",) if extra & 128 else ())


def armor_row(item, factor, mask, extra):
    name, _, _, _, special = CATALOG[item]
    return dict(name=name, id=f"0x02{item:02X}", factor64=factor,
                defense_percent=(64 - factor) * 100 // 64,
                resist_bits=mask, extra_bits=extra, protections=tags(mask, extra),
                utility=special)


def reference():
    return dict(armor=[armor_row(k, *v[1:4]) for k, v in CATALOG.items()],
                incoming={foe: {**BASE, **EXCEPTIONS.get(foe, {})} for foe in FOES.values()})


def decode(raw):
    """Reject unknown layouts. Never substitute an offline value for a failed read."""
    if len(raw) != SIZE:
        raise ValueError("M204 防具表长度不符")
    items = []
    for i in range(19):
        key, scale, mask, extra = raw[4*i:4*i+4]
        if key != 0x69 + i:
            raise ValueError("防具编号顺序不符")
        if key == 0x78:
            if scale or mask or extra:
                raise ValueError("未识别的防具槽")
            continue
        if not 0 < scale <= 64 or extra not in (0, 128) or mask & 0x30 not in (0, 0x30):
            raise ValueError("防具字段超出已知范围")
        items.append(armor_row(key, scale, mask, extra))
    if tuple(raw[76:94]) != tuple(ROLES):
        raise ValueError("战斗角色号不符")
    incoming = {}
    for i, foe in enumerate(FOES):
        pos = 94 + 19*i
        if raw[pos] != foe or not all(raw[pos+1:pos+19]):
            raise ValueError("对手或来袭系数不符")
        incoming[FOES[foe]] = dict(zip(ROLES.values(), raw[pos+1:pos+19]))
    return dict(armor=items, incoming=incoming)
