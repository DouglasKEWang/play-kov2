"""Read-only prioritisation and guarded first upgrades in Xinye and Changban."""
if __package__:
    from . import live_items as items, live_weapon_policy, weapon_data as weapons
    from .pgm import B, C, D
else:
    import live_items as items
    import live_weapon_policy
    import weapon_data as weapons
    from pgm import B, C, D

NAMES = {
    "0x0212": "青龙神器", "0x0213": "白虎神器", "0x0218": "民兵策", "0x021C": "威灵仙",
    "0x021B": "神龙古水", "0x021E": "薤叶芸香", "0x021F": "七星灯",
    "0x0220": "流马", "0x0221": "木牛", "0x022A": "金珠", "0x022D": "铁莲花",
    "0x0223": "水兵策", "0x0224": "连环火甲车", "0x0225": "孙子兵法", "0x0226": "吴子兵法",
    "0x0227": "刀兵策", "0x0228": "道家密本", "0x0229": "道家法典",
    "0x022E": "程昱令", "0x022F": "夏侯渊令", "0x0232": "许褚令", "0x0236": "周泰令",
    "0x022B": "火焰弹", "0x022C": "烟雾弹", "0x0230": "夏侯惇令", "0x0231": "徐晃令",
    "0x0233": "张郃令", "0x0234": "牛金令", "0x0235": "甘宁令", "0x0237": "吕布令",
    "0x0238": "曹操令", "0x0239": "虎符", "0x023A": "将军印（曹仁）", "0x023B": "令旗",
    "0x0214": "朱雀神器", "0x0215": "玄武神器", **{v: k for k, v in weapons.IDS.items()},
}
# Hero id, starter, upgrade. No generic drop action for other seats or variants.
UPGRADES = {1: (6, "0x024E", "0x024F"), 2: (7, "0x0251", "0x0253")}
SPEAR = "0x0243"


def replaceable(hero, old, new):
    if type(hero) is not int or not 0 <= hero < 18 or hero % 9 == 8:
        return False
    keys = weapons.CHALLENGE[hero % 9]
    if old != f"0x02{keys[0]:02X}" or new not in weapons.IDS.values():
        return False
    key = int(new, 16) & 255
    return (new != old and weapons.blocked(hero, key) == ()
            and weapons.CATALOG[key][1] > weapons.CATALOG[keys[0]][1])


def rank(players, *, fire=False, turtle=False, required=()):
    """One row per reported slot, best kept first. Advice never issues a button."""
    protect = set(required) | {items.WATER}
    if fire:
        protect.add(items.FIRE)
    if turtle:
        protect.add(items.HERB)
    rows = []
    small_party = len(players) in (1, 2)
    for seat, p in players.items():
        hero, hand = p.get("character_id"), p.get("weapon_id_hint")
        for slot in list(p.get("item_candidates", ())) + list(p.get("spent_seals", ())):
            code = slot["id"]
            if code in protect:
                level, why = 1, "任务预留，整叠保留"
            elif code not in NAMES:
                level, why = 1, "未识别，保留核对"
            elif not slot["count"]:
                level, why = 4, "零次令，先查军令状补充机会"
            elif (small_party and slot["count"] == 1 and live_weapon_policy.discardable(hero, hand, code)
                  or not small_party and replaceable(hero, code, hand)):
                level, why = 5, "新武器已在手且五组方向 B 可用，可腾格"
            elif code in ("0x022A", "0x022D", "0x022C", items.FIRE, items.HERB):
                level, why = 3, "常用消耗品，优先使用或转交"
            else:
                level, why = 2, "保留补给、降将或备用装备"
            rows.append(dict(seat=seat, item=NAMES.get(code, code), priority=level, reason=why, **slot))
    return sorted(rows, key=lambda row: (row["priority"], row["seat"], row["slot"]))


class Upgrade:
    """Re-read the menu and hand before each irreversible action. Never retry D or B+C."""

    def __init__(self, f, seat, player, *, confirmed_selection=False):
        self.confirmed_selection = confirmed_selection
        self.start, self.seat = f, seat
        self.longban = seat == 2 and player.get("character_id") == 11
        if seat == 1 and player.get("character_id") == 5:
            self.hero, self.old, self.new = 5, "0x0248", "0x024C"
        else:
            self.hero, self.old, self.new = (11, "0x0242", SPEAR) if self.longban else UPGRADES[seat]
        self.before = self.bag(player)
        self.direction = None
        self.done = self.failure = None
        self.used = self.swapped = self.discarded = None
        self.note = "等待拾取动作结束"

    @staticmethod
    def bag(p):
        return sorted((v["id"], v["count"]) for v in p["item_candidates"] + p.get("spent_seals", []))

    def stop(self, why):
        self.failure = f"{self.seat}P 换装中止，{why}"
        return 0

    def poll(self, f, s):
        age = f - self.start
        p = s["players"].get(self.seat)
        if self.failure or self.done:
            return 0
        if (not p or p.get("character_id") != self.hero or p.get("form_hint")
                or p.get("inventory_slot_count") != len(self.bag(p))
                or s.get("transition") or s.get("prompt")
                or s.get("chapter") != (3 if self.longban or self.hero == 5 else 2)
                or self.longban and s.get("phase_byte") != 6
                or self.hero == 5 and (s.get("phase_byte") != 5 or s.get("enemies")
                                       or s.get("boss") or s.get("second_boss")
                                       or s.get("players", {}).get(2, {}).get("open_panel"))):
            return self.stop("无法确认席位或库存")
        hand = p.get("weapon_id_hint")
        if self.confirmed_selection:
            # A wheel previously closed on the desired item. Check the HUD
            # and inventory again after a short neutral input.
            return self._confirm(f, s, p, hand, age - 6)
        if age < 25:
            return 0
        if age < 28:
            if (hand != self.old or items.quantity(p, self.new) != 1
                    or not replaceable(self.hero, self.old, self.new)):
                return self.stop("没有确认初始武器与目标武器")
            self.note = f"{self.seat}P 打开普通道具盘"
            return C
        if 46 <= age < 50:
            if age == 46:
                row = next((v for v in p.get("panel_slots", ()) if v["id"] == self.new), None)
                if p.get("open_panel") != "items" or not row:
                    return self.stop("道具盘未确认目标格")
                self.direction = items.VECTOR.get(str(row["direction"]), 0)
                self.note = f"{self.seat}P 选中{NAMES[self.new]}"
            return self.direction if p.get("open_panel") == "items" else 0
        if 62 <= age < 65:
            if age == 62 and not any(v["selected"] and v["id"] == self.new for v in p.get("panel_slots", ())):
                return self.stop("目标格未高亮")
            return C
        return self._confirm(f, s, p, hand, age - 80)

    def _confirm(self, f, s, p, hand, since_use):
        if since_use == 0:
            if (self.used is not None or hand != self.old
                    or not self.confirmed_selection and self.direction is None
                    or self.confirmed_selection and not replaceable(self.hero, self.old, self.new)
                    or not items.item_ready(s, self.seat, self.new, 1)
                    or self.bag(p) != self.before or (self.old, 1) in self.before):
                return self.stop("收盘后选中物或手持不符")
            self.used = f
            self.note = f"{self.seat}P 换上{NAMES[self.new]}"
            return D
        if since_use == 35:
            if self.used is None or self.swapped is not None:
                return self.stop("切换记录不完整或重复，保留整包")
            swapped = self.before.copy()
            swapped.remove((self.new, 1))
            if (hand != self.new or self.bag(p) != sorted(swapped + [(self.old, 1)])
                    or not replaceable(self.hero, self.old, hand)
                    or not items.item_ready(s, self.seat, self.old, 1)):
                return self.stop("手持、封招或旧件未核实，保留整包")
            self.swapped = f
            self.note = f"{self.seat}P 确认手持{NAMES[self.new]}，丢出初始{NAMES[self.old]}"
            return B | C
        if since_use >= 61:
            keep = [row for row in self.before if row[0] != self.new]
            if self.swapped is None or hand != self.new or self.bag(p) != keep:
                return self.stop("未确认腾出一格或其余物品发生变化")
            self.discarded = self.done = f
            self.note = f"{self.seat}P 已腾出一格，仍持{NAMES[self.new]}"
        return 0
