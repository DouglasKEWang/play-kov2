"""Optional receipts for actual resource changes, planned inputs and observed loot."""
if __package__:
    from .live_casts import CastReview
    from . import live_duo_armor as armor
    from .live_armory import BOOK, LORE
    from .live_roof import WEAPONS
    from .live_pack import NAMES
    from .live_combo import LAST_BAR_FIGHTS
    from .live_items import CAO_REN_SEAL, FIRE, HERB, WATER, XIAHOU_SEAL, quantity
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
else:
    from live_casts import CastReview
    import live_duo_armor as armor
    from live_armory import BOOK, LORE
    from live_roof import WEAPONS
    from live_pack import NAMES
    from live_combo import LAST_BAR_FIGHTS
    from live_items import CAO_REN_SEAL, FIRE, HERB, WATER, XIAHOU_SEAL, quantity
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP


# Ordinary supplies are compared on complete bags only. The gauge/water/fire
# triplet has its own receipt. A weapon change is tracked separately below.
_INVENTORY = frozenset(code for code in NAMES if "0x0212" <= code <= "0x023B"
                       and code not in (WATER, FIRE))


def buttons(mask):
    directions = ((UP, "↑"), (DOWN, "↓"), (LEFT, "←"), (RIGHT, "→"))
    actions = ((A, "A"), (B, "B"), (C, "C"), (D, "D"))
    return "+".join(name for bit, name in directions + actions if mask & bit) or "松开"


def stores(player):
    """Don't silently turn an unreadable inventory into a loss or a new pickup."""
    if not player:
        return None, None, None
    gauge = player.get("gauge_full")
    slots = len(player["item_candidates"]) + len(player.get("spent_seals", ()))
    if player.get("inventory_slot_count") != slots:
        return gauge, None, None
    return gauge, quantity(player, WATER), quantity(player, FIRE)


def pair_text(values):
    return " / ".join("?" if v is None else str(v) for v in values)


class Review:
    def __init__(self, stream, names=("普通孔明", "血赵云"), plan=None):
        self.stream = stream
        self.last = [[None] * 3 for _ in range(2)]
        self.stock = [None, None]
        self.hp = [None, None]
        self.armor = [None, None]
        self.weapon = [None, None]
        self.previous = (0, 0)
        self.ground = False
        self.area = None
        self.route_seen = {}
        self.xinye_place = None
        self.xinye_fire = None
        self.water_action = None
        self.phase = None
        self.lit = set()
        self.last_boss = self.fire_action = self.votes = None
        self.seal = [None, None]
        self.herb = [None, None]
        self.received = set()
        self.flood = False
        route = f"新野计划为{plan['label']}。{plan['reason']}。\n\n" if plan else ""
        self.stream.write("# 双打复盘\n\n" + route +
                          f"按 1P {names[0]}、2P {names[1]}排列。气量只列整格，? 代表未读到。"
                          "观察帧之后才提交预定按键。耗气和拾取看后续实际变化。体力按战斗槽读数。\n\n"
                          "| 观察帧 | 事件 | 气 | 神龙古水 | 火焰弹 | 下帧按键 |\n"
                          "|---|---|---|---|---|---|\n")

    def regression(self, result):
        title = "通过" if result["passed"] else "未通过"
        self.stream.write(f"\n## 本次路线回归{title}\n\n")
        if result.get("final_hp"):
            hp = result["final_hp"]
            self.stream.write(f"- 终点实血　1P {hp['1P']}，2P {hp['2P']}\n")
        for name, frame in result["frames"].items():
            self.stream.write(f"- F{frame}　{name}\n")
        for missing in result["missing"]:
            self.stream.write(f"- 未确认　{missing}\n")
        for reason in result["errors"]:
            self.stream.write(f"- {reason}\n")
        if result["bag_priority"]:
            self.stream.write("\n## 结束时的普通背包，数字小的优先保留\n\n")
            for row in result["bag_priority"]:
                self.stream.write(f"- 第{row['priority']}档　{row['seat']}P {row['item']} ×{row['count']}，"
                                  f"{row['reason']}\n")
        self.stream.flush()

    def _fire(self, f, s, controller, keys, notes):
        action = controller.powder.note
        if action != self.fire_action:
            if action and not any(k & D for k in keys):
                notes.append(action)
            self.fire_action = action
        for site in s.get("fire_sites", ()):
            point = site["point"]
            if not site["burning"] or point in self.lit:
                continue
            self.lit.add(point)
            where = {"left": "左", "right": "右", "upper": "上", "lower": "下"}.get(point, point)
            detail = "前一帧体力未确认"
            if self.last_boss and self.last_boss[0] == f - 1:
                _, hp, width = self.last_boss
                detail = f"起火前夏侯惇体力 {hp}/{width}（{hp/width:.1%}）"
            notes.append(f"{where}方火药起火，已见 {len(self.lit)} 处，{detail}")
        hp = controller.xiahou_hp
        width = (s.get("boss") or {}).get("hp_width")
        self.last_boss = (f, hp, width) if hp is not None and width and 0 <= hp <= width else None
        votes = (s.get("choice_marks") or {}).get("B") if s.get("prompt") == "surrender" else None
        if votes != self.votes:
            if votes is not None:
                notes.append(f"已见劝降选项，B 得 {votes} 票")
            self.votes = votes

    def observe(self, f, s, controller, keys, casts=()):
        notes = []
        for cast in casts:
            detail = cast["event"]
            if detail == "同槽减血":
                detail = (f"敌位{cast['slot']}实血 {cast['before']} → {cast['after']}，"
                          "同一时间段内减血，伤害归属待核")
            elif detail == "确认扣气":
                detail += f" {cast['before']} → {cast['after']}"
            notes.append(f"{cast['seat']}P {cast['move']}（起手帧 {cast['start']}）{detail}")
        tactics = getattr(controller, "tactics", None)
        for event in tactics.events if tactics else ():
            action = event["event"]
            prefix = f"{event['seat']}P {event['move']}"
            if action == "库存确认":
                notes.append(f"{prefix}，背包 {event['before']} → {event['after']}")
            elif action == "投后敌方减血":
                notes.append(f"{prefix}后敌位{event['slot']}实血 {event['before']} → {event['after']}，伤害归属待核")
            elif action == "张郃复战":
                notes.append("已交神龙古水，张郃实血恢复至 234")
            elif action in ("起跳按键", "准备选物", "取消选物", "未确认扣件"):
                notes.append(f"{prefix}，{action} {event.get('reason', '')}".rstrip())
        if s.get("chapter") == 2 and self.xinye_fire != controller.xinye_fire:
            self.xinye_fire = controller.xinye_fire
            if self.xinye_fire is not None:
                notes.append("新野已见火焰，屋顶入口可用" if self.xinye_fire else "新野未起火，走地面路线")
        path = controller.changban
        if s.get("chapter") == 3:
            for when, note in (
                (path.plan, "普通孔明和血赵云到长坂坡，为2P预留红缨梨花枪，先护老人再找草垛"),
                (path.elder, "看见老人向左撤离"),
                (path.departed, "老人已走到左侧画外，等答谢确认"),
                (path.thanked, "老人出现答谢对话"),
                (path.gift, "老人赠送的民兵策落地"),
                (path.inside, "进入枪房，已见右下木箱"),
                (path.received, "2P 背包确认红缨梨花枪"),
                (path.upgrade.swapped if path.upgrade else None, "2P 确认手持红缨梨花枪，初始长枪在包内"),
                (path.upgrade.discarded if path.upgrade else None, "2P 长枪已离包，红缨梨花枪仍在手，其他物品不变"),
                (path.outside, "已从草垛密室返回街面"),
            ):
                if when == f:
                    notes.append(note)
            if path.collected and path.collected["frame"] == f:
                notes.append(f"{path.collected['seat']}P 背包确认民兵策增加")
        for seat, at in getattr(controller, "equipped", {}).items():
            if at == f:
                notes.append(f"{seat}P 复核手持，初始武器离包，其余库存不变")
        for code, at in getattr(controller, "receipts", {}).items():
            if at == f:
                seat, name = WEAPONS[code]
                notes.append(f"{seat}P 背包确认{name}")
        state = [stores(s["players"].get(i)) for i in (1, 2)]
        boss = (s.get("boss") or {}).get("name")
        area = (s.get("chapter"), s.get("phase_byte"), s.get("section_signal"), boss)
        if area[:2] == (2, 2) and boss == "曹仁" and not self.flood:
            if (s.get("dam") or {}).get("stage") == 3:
                self.flood = True
                notes.append("水闸已破，确认洪水")
        if area != self.area and area[0] and area[2] is not None:
            notes.append(f"第{area[0]}章，区域 {area[1]}/{area[2]}" + (f"，{boss}" if boss else ""))
            if area[0] == 1 and self.area is None:
                notes.append("第一章两席留气，用普通攻击和方向 A 招式")
            self.area = area
        if (area[0] == 2 and not s.get("transition")
                and any(p.get("position_valid") for p in s["players"].values())):
            place = {6: "武器库", 4: "屋顶", 5: "地面街道", 8: "屋顶密室"}.get(area[1])
            if place and place != self.xinye_place:
                notes.append(f"已进入新野{place}")
            self.xinye_place = place
        if controller.route_note:
            # Do not repeat a note every time a sprite flickers off and on.
            last = self.route_seen.get(controller.route_note)
            if last is None or f - last > 60:
                notes.append(controller.route_note)
            self.route_seen[controller.route_note] = f
        meal = getattr(getattr(controller, "crane_meal", None), "receipt", None)
        for i, values in enumerate(state):
            # The animated HUD may count down by one pixel for many frames after one hit.
            hp = s.get("observed_hero_hp", controller.previous_hp).get(i + 1)
            if meal and meal[:2] == (f, i+1):
                notes.append(f"{i+1}P 拾取左慈进场前出现的包子，体力 {meal[2]} → {meal[3]}")
            elif hp is not None and self.hp[i] is not None and self.hp[i] != hp:
                notes.append(f"{i+1}P 体力 {self.hp[i]} → {hp}")
            self.hp[i] = hp
            if values[2] is not None and area[0] == 2:
                for phase, code, name in ((6, LORE, "道家密本"), (6, BOOK, "孙子兵法"),
                                          (2, CAO_REN_SEAL, "将军印（曹仁）")):
                    if area[1] == phase and (i, code) not in self.received and quantity(s["players"][i+1], code):
                        notes.append(f"{i+1}P 背包确认{name}")
                        self.received.add((i, code))
                count = quantity(s["players"][i+1], HERB)
                if count and self.herb[i] != count:
                    notes.append(f"{i+1}P 背包确认薤叶芸香 ×{count}")
                self.herb[i] = count
            if values[2] is not None and s.get("chapter") == 1:
                count = quantity(s["players"][i+1], XIAHOU_SEAL)
                if count and self.seal[i] == 0:
                    notes.append(f"{i+1}P 背包确认夏侯惇令 ×{count}")
                self.seal[i] = count
            player = s["players"].get(i+1) or {}
            # A flashing portrait, a summon or an incomplete row cannot prove a swap.
            if (area[0] and not s.get("transition") and not player.get("form_hint")
                    and player.get("character_id") is not None):
                coat = armor.worn(player)
                if coat is not None:
                    before = self.armor[i]
                    if before != coat and (before is not None or coat):
                        old = armor.ROWS[before]["name"] if before else ("空位" if before == "" else "未确认")
                        new = armor.ROWS[coat]["name"] if coat else "空位"
                        notes.append(f"{i+1}P 护甲确认 {old} → {new}")
                    self.armor[i] = coat
                weapon = player.get("weapon_id_hint")
                if weapon and weapon in NAMES and self.weapon[i] != weapon:
                    notes.append(f"{i+1}P 手持确认{NAMES[weapon]}")
                    self.weapon[i] = weapon
            if values[1] is not None:
                # Only compare complete bags. D, a discard and a pickup
                # are distinct events, even with the same item highlighted.
                stock = {}
                for item in player["item_candidates"]:
                    code = item["id"]
                    if code in _INVENTORY:
                        stock[code] = stock.get(code, 0) + item["count"]
                previous = self.stock[i]
                if previous is not None and previous != stock:
                    for code in sorted(previous.keys() | stock.keys()):
                        before, count = previous.get(code, 0), stock.get(code, 0)
                        if count != before:
                            notes.append(f"{i+1}P {NAMES[code]} {before} → {count}")
                self.stock[i] = stock
            for col, (name, value) in enumerate(zip(("气", "神龙古水", "火焰弹"), values)):
                if value is None:
                    continue
                prior = self.last[i][col]
                if prior is not None and prior != value:
                    notes.append(f"{i+1}P {name} {prior} → {value}")
                self.last[i][col] = value
            key = keys[i]
            if key & B and not self.previous[i] & B:
                if s.get("prompt"):
                    notes.append(f"{i+1}P 计划投票，{s['prompt']}")
                elif key & A:
                    notes.append(f"{i+1}P 尝试 A+B 解围")
                elif key & C:
                    notes.append(f"{i+1}P 尝试 B+C 丢出当前物品")
                elif (path.well.jump.get(i+1) == f or path.well.retry.get(i+1) == f
                      or (i == 1 and path.well.evade == f)):
                    notes.append(f"{i+1}P 井口跳跃，{controller.label}")
                elif key & (LEFT | RIGHT | UP | DOWN):
                    notes.append(f"{i+1}P 计划耗气，{controller.label}")
            if key & D and not self.previous[i] & D:
                item = player.get("hud_item_id")
                name = NAMES.get(item) if values[1] is not None and quantity(player, item) else None
                notes.append(f"{i+1}P 计划使用道具（{name or '选中项未确认'}），{controller.label}")
            if key & C and not self.previous[i] & C and key & (LEFT | RIGHT):
                reason = controller.guard.reasons.get(i+1)
                notes.append(f"{i+1}P 尝试朝来敌格挡" + (f"（{reason}）" if reason else ""))
        self.previous = keys
        drops = [d for d in s.get("drops", ()) if d.get("item_id") == WATER]
        if bool(drops) != self.ground:
            notes.append("看见地面神龙古水" if drops else "地面神龙古水离开视野")
            self.ground = bool(drops)
        self._fire(f, s, controller, keys, notes)
        if controller.relay.note:
            notes.append(controller.relay.note)
        if controller.relay.stage != self.phase:
            self.phase = controller.relay.stage
            if self.phase:
                notes.append(f"{boss}合击，{self.phase}")
                if self.phase == "八阵图":
                    notes.append("普通孔明为护送和枪房保留两格气" if boss == "曹仁" else
                                 "限时招降或终战，允许用最后一格气" if boss in LAST_BAR_FIGHTS
                                 else "两席各保留最后一格气")
        if controller.water.note != self.water_action:
            self.water_action = controller.water.note
            if self.water_action:
                notes.append(self.water_action)
        for i, (start, name, _, _, _) in controller.plans.items():
            if f != start:
                continue
            if name == "落雷术":
                notes.append("1P 新野密室清兵，有余气且宝箱仍在")
            elif name == "格挡后试撞":
                notes.append(f"{i}P 格挡后试撞夏侯惇")
        if notes:
            fields = [str(f), "。".join(notes), *(pair_text(v) for v in zip(*state)),
                      pair_text(buttons(k) for k in keys)]
            self.stream.write("| " + " | ".join(fields) + " |\n")
            self.stream.flush()
        return notes
