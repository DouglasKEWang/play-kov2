"""KOV2 Plus VM204XX: decode a CPU-order PGM work RAM snapshot, no writes."""
import struct


# Character numbers were checked on individual 1P starts, not inferred from colors.
CHARACTERS = (
    "关羽", "张飞", "赵云", "黄忠", "马超", "孔明", "貂蝉", "庞统", "孙权",
    "逆关羽", "莽张飞", "血赵云", "猛黄忠", "锦马超", "智孔明", "伪貂蝉", "隐庞统", "霸孙权",
)

def _sprites(ram):
    """PGM source words are stored big-endian here, with no record padding."""
    for index in range(256):
        x, y, attr, low, size = struct.unpack_from(">5H", ram, index * 10)
        if (size & 0x7FFF) == 0:
            break
        yield [
            ((x & 0x7FF) ^ 0x400) - 0x400,
            ((y & 0x3FF) ^ 0x200) - 0x200,
            ((size >> 9) & 63) * 16, size & 511,
            (attr >> 8) & 31, (attr >> 13) & 3, ((attr & 127) << 16) | low,
        ]


def _hit_labels(rows):
    """Match up to three digits, ordered units first, immediately before HIT."""
    labels = []
    for i, (x, y, width, height, palette, flip, shape) in enumerate(rows):
        if (shape, width, height, palette, flip) != (0x567E08, 32, 9, 8, 0):
            continue
        if not i or not (12 <= x < 448 and 2 <= y < 224):
            continue
        count, dx = divmod(x - rows[i-1][0], 12)
        if dx or count not in (1, 2, 3) or i < count or x < 12 * count:
            continue
        value = 0
        for j in range(count):
            row = rows[i - count + j]
            if row[:6] != [x - 12*(j+1), y - 2, 16, 11, 8, 0]:
                break
            digit, remainder = divmod(row[-1] - 0x567D72, 15)
            if remainder or not 0 <= digit <= 9:
                break
            value += digit * 10**j
        else:
            if value < max(2, 10**(count-1)):
                continue
            left = rows[i-1]
            if i > count:
                prev = rows[i-count-1]
                if prev[1:6] == left[1:6] and 0 < left[0] - prev[0] <= 16:
                    continue  # Additional or displaced digit, do not truncate.
            label = {"xy": left[:2], "value": value}
            if label not in labels:
                labels.append(label)
    return labels


def _gear_labels(rows):
    """Only complete two-line messages from the active M204 drawing queue.

    The popup follows a drop, not the selected inventory icon. Do not attach it
    to a player from screen position, ordering, or the current HUD selection.
    """
    def glyph(index, x, y):
        if index >= len(rows):
            return ""
        a, b, w, h, pal, flip, shape = rows[index]
        if (a, b, w, h, pal, flip) != (x, y, 16, 8, 4, 0):
            return ""
        code, offset = divmod(shape - 0x55FE41, 12)
        return chr(code) if offset == 0 and 32 <= code <= 90 else ""

    messages = []
    for i, (x, y, _, _, _, _, shape) in enumerate(rows):
        if shape not in (0x560201, 0x560171):
            continue
        label = "POWER" if shape == 0x560201 else "DEFENSE"
        if any(glyph(i + j, x + j * 8, y) != c for j, c in enumerate(label)):
            continue
        first = i + len(label)
        if first >= len(rows):
            continue
        dx = rows[first][0] - x
        if dx not in (4, 8, 12):
            continue
        size = dx // 4 + 3  # sign, 1..3 digits, space, percent
        line = [glyph(first + j, x + dx + 8 * j, y + 8) for j in range(size)]
        digits = "".join(line[1:-2])
        if (line[0] not in ("+", "-") or line[-2:] != [" ", "%"] or
                len(digits) != size - 3 or not digits.isdigit() or digits.startswith("0")):
            continue
        value = int(line[0] + digits)
        if (label == "DEFENSE" and not 1 <= value <= 100) or not -100 <= value <= 100:
            continue
        if x + max(len(label) * 8, dx + size * 8) <= 0 or x >= 448 or y <= -16 or y >= 224:
            continue
        messages.append({"kind": label, "percent": value, "xy": [x, y]})
    return messages


def _item_candidates(ram, seat, group=0):
    """The live slot count excludes the stale tail after an item is consumed."""
    first = 0x114D4 + seat * 0x12E + 32 * group
    used = ram[0x11534 + seat * 0x12E + group]
    if used > 8:
        return
    seen = set()
    for slot in range(used):
        item, count, _ = struct.unpack_from(">HBB", ram, first + 4 * slot)
        if (item >> 8) == 2 and count and item not in seen:
            seen.add(item)
            yield {"slot": slot + 1, "id": f"0x{item:04X}", "count": count}


# Confirmed from M204 player gauges and visible inventory digits.
# Missing, duplicated or uncalibrated glyphs deliberately stay unknown.
HUD_DIGITS = {0x564EDA: 0, 0x564EE6: 1, 0x564EF2: 2, 0x564EFE: 3,
              0x564F0A: 4, 0x564F16: 5}
ITEM_DIGITS = {**HUD_DIGITS, 0x564F22: 6, 0x564F2E: 7, 0x564F3A: 8, 0x564F46: 9}
HUD_ICONS = {(7, 0x562982): "0x022A", (7, 0x5629CA): "0x022C",
             (5, 0x5629A6): "0x022B", (7, 0x562F46): "0x021B",
             (8, 0x562FFA): "0x0220", (8, 0x56301E): "0x0221", (7, 0x562FB2): "0x021E",
             (6, 0x5627F6): "0x022E", (6, 0x56283E): "0x0230", (6, 0x562862): "0x0231",
             (6, 0x562886): "0x0232", (7, 0x56323A): "0x023A", (6, 0x56325E): "0x023B",
             (7, 0x5632A6): "0x0223", (7, 0x5629EE): "0x022D", (7, 0x562F6A): "0x021C",
             (4, 0x562AEA): "0x0243", (7, 0x562AC6): "0x0242",
             (4, 0x562C2E): "0x024C", (6, 0x562B9E): "0x0248",
             (5, 0x562B9E): "0x0262", (4, 0x562C52): "0x024D", (8, 0x562C52): "0x0261",
             (6, 0x5632EE): "0x0225", (5, 0x563336): "0x0227",
             (6, 0x56335A): "0x0228", (6, 0x56337E): "0x0229",
             (7, 0x562E4A): "0x0214",
             (6, 0x56293A): "0x0237", (7, 0x563282): "0x0239",
             (6, 0x562916): "0x0236", (6, 0x56295E): "0x0238",
             (6, 0x56281A): "0x022F", (6, 0x5628F2): "0x0235",
             (6, 0x5628AA): "0x0233", (6, 0x5628CE): "0x0234", (8, 0x562E6E): "0x0215",
             (6, 0x562E02): "0x0212", (8, 0x562E26): "0x0213",
             (6, 0x563312): "0x0226", (4, 0x562A5A): "0x025C",
             (6, 0x5632CA): "0x0224", (8, 0x562FD6): "0x021F", (6, 0x562EDA): "0x0218"}
# The key is (palette, graphics index, width, height), verified before/after pickup.
BAG_DROPS = {
    (7, 0x5E045D, 48, 13): "0x021C",  # 威灵仙
    (7, 0x5E19BB, 48, 14): "0x0276",  # 踏云天衣
    (5, 0x5E02DF, 48, 19): "0x027B",  # 黄袍。张鲁战袍的调色板为 7
    (5, 0x5E0043, 16, 11): "0x022B",
    (7, 0x5E006A, 16, 10): "0x022D",
    (7, 0x5E1B02, 32, 21): "0x021B",
    (6, 0x56283E, 32, 16): "0x0230",
    (6, 0x562862, 32, 16): "0x0231",
    (6, 0x562886, 32, 16): "0x0232",
    (6, 0x5627F6, 32, 16): "0x022E",
    (6, 0x56281A, 32, 16): "0x022F",  # 夏侯渊，C 模式拾取确认
    (6, 0x5628AA, 32, 16): "0x0233",
    (6, 0x5628CE, 32, 16): "0x0234",
    (6, 0x5628F2, 32, 16): "0x0235",  # 甘宁，拾取后物品盘新增
    (6, 0x562916, 32, 16): "0x0236",  # 周泰，C 模式拾取与开盘复核
    (6, 0x56293A, 32, 16): "0x0237",
    (6, 0x56295E, 32, 16): "0x0238",  # 曹操，C 模式地面消失与同席背包新增
    (8, 0x5E1A5B, 32, 17): "0x0215",
    (7, 0x5E002D, 32, 9): "0x022A",
    (6, 0x5E0078, 48, 15): "0x0269",
    (7, 0x5E00A9, 48, 14): "0x026A",
    (5, 0x5E00A9, 48, 14): "0x0277",
    (8, 0x5E053F, 32, 22): "0x0220",
    (8, 0x5E056F, 48, 16): "0x0221",
    (7, 0x5E04C5, 32, 30): "0x021E",
    (7, 0x5E00D7, 48, 15): "0x026B",
    (7, 0x5E02DF, 48, 19): "0x0275",
    (7, 0x5E0108, 48, 14): "0x026C",
    (7, 0x5E0136, 48, 15): "0x026D",
    (7, 0x5E0167, 48, 16): "0x026E",
    (7, 0x5E019B, 48, 15): "0x026F",
    (7, 0x5E01FA, 48, 14): "0x0270",
    (7, 0x5E01CC, 48, 14): "0x0271",
    (6, 0x5E0228, 48, 19): "0x0272",
    (6, 0x5E0265, 48, 19): "0x0273",
    (7, 0x5E02A2, 48, 19): "0x0274",
    (5, 0x5E0265, 48, 19): "0x0279",
    (5, 0x5E02A2, 48, 19): "0x027A",
    (7, 0x5E031C, 32, 11): "0x023A",
    (6, 0x5E0336, 48, 13): "0x023B",  # 令旗，江夏司马懿战实捡
    (7, 0x5E0361, 32, 12): "0x0239",  # 虎符，骑象孟优退场后实捡并召唤
    (7, 0x5E037D, 32, 14): "0x0223",
    (6, 0x5E039D, 32, 14): "0x0224",
    (6, 0x5E03BD, 32, 14): "0x0225",
    (6, 0x5E03DD, 32, 14): "0x0226",
    (5, 0x5E03FD, 32, 14): "0x0227",
    (6, 0x5E041D, 32, 14): "0x0228",
    (6, 0x5E043D, 32, 14): "0x0229",
    (7, 0x5E1A35, 32, 17): "0x0214",
    (7, 0x5E0052, 32, 10): "0x022C",
    (4, 0x5E0FF6, 96, 52): "0x0243",
    (6, 0x5E05C3, 80, 16): "0x0248",
    (5, 0x5E05C3, 80, 16): "0x0262",
    (6, 0x5E19E9, 32, 17): "0x0212",
    (8, 0x5E1A0F, 32, 17): "0x0213",
    (4, 0x5E08A9, 48, 19): "0x024C",
    (4, 0x5E08E6, 48, 19): "0x024D",
    (8, 0x5E08E6, 48, 19): "0x0261",
    (7, 0x5E0EBA, 96, 52): "0x0242",
    (8, 0x5E0505, 32, 27): "0x021F",
    (6, 0x5E1A81, 48, 14): "0x0218",
}
FOOD_DROPS = {(6, 0x587562, 48, 33): ("food", 38), (6, 0x587525, 48, 19): ("food", 38),
              (31, 0x587691, 48, 29): ("food", 38),
              (6, 0x587498, 16, 9): ("rice_ball", 16),
              (6, 0x5874E2, 48, 21): ("meat_skewer", 20),
              (7, 0x5876EC, 32, 16): ("food", 24), (7, 0x587710, 32, 26): ("food", 24),
              (7, 0x587748, 32, 25): ("food", 24), (7, 0x58777E, 32, 24): ("food", 24),
              (31, 0x5877B2, 32, 25): ("food", 24)}
# The meal before the crane uses five drawings. The last one also flashes.
# Solo saves put the same food in 3 or 7 on different tomb layouts.
CRANE_APPROACH_SECTIONS = (3, 4, 5, 7)
CRANE_APPROACH_MEAL = {(6, 0x5872EC, 48, 17), (6, 0x587323, 48, 32),
                       (6, 0x587387, 48, 28), (6, 0x5873DF, 48, 29),
                       (31, 0x58743A, 48, 30), (6, 0x58743A, 48, 30)}
SCORE_DROPS = {(7, 0x5879A6, 48, 13): 5000, (31, 0x5879A6, 48, 13): 5000,
               (7, 0x587AD1, 32, 14): 300000,
               (7, 0x5879D1, 48, 16): 8000, (7, 0x587A49, 64, 16): 30000,
               (5, 0x587A8D, 48, 8): 60000, (6, 0x587AA9, 32, 10): 80000,
               (7, 0x587A05, 64, 16): 15000, (5, 0x587AC1, 16, 12): 100000,
               (31, 0x587AA9, 32, 10): 80000, (31, 0x587A49, 64, 16): 30000}
FIRE_SHAPES = {0x73FBEA, 0x73FFFE, 0x740412, 0x740826, 0x740C3A, 0x74104E}
FIRE_POINTS = {(104, 200): "left", (304, 200): "right",
               (204, 160): "upper", (204, 240): "lower"}
CHEST_SHAPES = {(0x779F93, 48, 25): "wood", (0x77A1AA, 48, 22): "silver",
                (0x779E43, 64, 32): "large"}
CHEST_LAYOUTS = {
    (2, 0): {(1018, 194): "wood"},  # street, outside the armory
    (2, 6): {(399, 193): "wood", (418, 232): "wood"},
    (2, 8): {(106, 196): "wood", (111, 240): "wood", (394, 194): "silver", (255, 200): "large"},
    (3, 0): {(736, 193): "wood", (1051, 196): "large"},
    (3, 5): {(792, 120): "wood"},
    (3, 6): {(504, 170): "wood", (704, 220): "wood", (720, 220): "wood",
             (744, 186): "wood", (775, 183): "large"},
}
WELL_BOXES = {0x17C6C: "gate", 0x17C80: "stream_1", 0x17C94: "stream_2", 0x17CA8: "stream_3"}
REFUGE_CART = {
    (0x73953F, 176, 55, 774): "intact",
    (0x739C57, 176, 55, 774): "damaged",
    (0x739EB8, 176, 54, 774): "damaged",
    (0x73A10E, 192, 53, 781): "damaged",
    (0x73A38E, 192, 48, 780): "broken",
}
# Calibrated intact rams, excluding the impact and wreck animations.
ROAD_RAMS = {(0x780330, 192, 73, 9), (0x7806A0, 192, 74, 9), (0x780A1C, 192, 73, 9),
             (0x781E31, 288, 73, 11), (0x782357, 288, 76, 11), (0x7828B3, 288, 74, 11)}
HIGHLIGHTED_ICONS = {
    0x563DFE: "0x022A", 0x563E26: "0x022B", 0x563E4E: "0x022C", 0x563E76: "0x022D",
    0x564466: "0x021B", 0x56448E: "0x021C", 0x5644DE: "0x021E", 0x563C96: "0x0230", 0x5647AE: "0x023A",
    0x5643EE: "0x0218", 0x56489E: "0x0226",
    0x563DAE: "0x0237", 0x5647FE: "0x0239", 0x5647D6: "0x023B",
    0x563D86: "0x0236", 0x563DD6: "0x0238",
    0x563C6E: "0x022F", 0x563D5E: "0x0235",
    0x563CBE: "0x0231", 0x563CE6: "0x0232", 0x563D36: "0x0234",
    0x5648C6: "0x0227", 0x564826: "0x0223", 0x563D0E: "0x0233", 0x564376: "0x0215", 0x564506: "0x021F",
    0x5648EE: "0x0228", 0x564916: "0x0229", 0x56434E: "0x0214", 0x564556: "0x0221",
    0x563EEE: "0x025C", 0x563F8E: "0x0243", 0x563F66: "0x0242", 0x5640F6: "0x024C",
    0x56411E: "0x024D",
}


# Confirmed by picking up, highlighting and switching each weapon in C or N mode.
# The two Guan Yu upgrades share both icons. So do 0245/025D. Check the palette.
# Key, palette, normal icon, selected icon, optional (ground shape, width, height).
_WEAPON_ART = (
    (0x3D, 7, 0x562A12, 0x563E9E, (0x5E0A2C, 80, 60)),
    (0x3E, 7, 0x562A36, 0x563EC6, (0x5E0B5C, 80, 60)),
    (0x40, 7, 0x562A7E, 0x563F16, (0x5E0C8C, 80, 55)),
    (0x41, 4, 0x562AA2, 0x563F3E, (0x5E0DA3, 80, 55)),
    (0x44, 7, 0x562B0E, 0x563FB6, None),
    (0x45, 4, 0x562B32, 0x563FDE, (0x5E1538, 112, 16)),
    (0x46, 4, 0x562B56, 0x564006, (0x5E15AC, 112, 16)),
    (0x47, 7, 0x562B7A, 0x56402E, (0x5E1620, 128, 19)),
    (0x49, 4, 0x562BC2, 0x56407E, (0x5E0617, 96, 43)),
    (0x4A, 4, 0x562BE6, 0x5640A6, (0x5E071D, 96, 43)),
    (0x4B, 6, 0x562C0A, 0x5640CE, (0x5E0823, 80, 26)),
    (0x4E, 4, 0x562C76, 0x564146, (0x5E16BC, 64, 17)),
    (0x4F, 7, 0x562C9A, 0x56416E, (0x5E1704, 64, 14)),
    (0x50, 4, 0x562CBE, 0x564196, (0x5E1740, 80, 23)),
    (0x51, 4, 0x562CE2, 0x5641BE, (0x5E0923, 64, 16)),
    (0x52, 5, 0x562D06, 0x5641E6, (0x5E0967, 80, 25)),
    (0x53, 4, 0x562D2A, 0x56420E, (0x5E09E8, 64, 16)),
    (0x54, 4, 0x562D4E, 0x564236, (0x5E127B, 48, 93)),
    (0x55, 4, 0x562D72, 0x56425E, (0x5E1396, 64, 78)),
    (0x59, 5, 0x562A36, 0x563EC6, (0x5E0B5C, 80, 60)),
    (0x5D, 7, 0x562B32, 0x563FDE, (0x5E1538, 112, 16)),
)
_SELECTED_WEAPONS = {(p, hi): f"0x02{k:02X}" for k, p, _, hi, _ in _WEAPON_ART}
_WEAPON_IDS = frozenset(_SELECTED_WEAPONS.values())
HUD_ICONS.update({(p, icon): f"0x02{k:02X}" for k, p, icon, _, _ in _WEAPON_ART})
BAG_DROPS.update({(p, *ground): f"0x02{k:02X}" for k, p, _, _, ground in _WEAPON_ART if ground})


# Selected armor labels. Require a matching live slot too. Several icons are
# reused with a different palette, including the two robes at 0x56475E.
ARMOR_HIGHLIGHTS = {
    (6, 0x5645A6): "0x0269", (7, 0x5645CE): "0x026A", (7, 0x5645F6): "0x026B",
    (7, 0x56461E): "0x026C", (7, 0x564646): "0x026D", (7, 0x56466E): "0x026E",
    (7, 0x564696): "0x026F", (7, 0x5646BE): "0x0270", (7, 0x5646E6): "0x0271",
    (6, 0x56470E): "0x0272", (6, 0x564736): "0x0273", (7, 0x56475E): "0x0274",
    (7, 0x564786): "0x0275", (5, 0x5645CE): "0x0277", (5, 0x56475E): "0x027A",
}


def _hud_match(ram, pos, queue, rows, *, icon=False, item_count=False):
    entry = ram[pos:pos + 10]
    index = queue.get(entry)
    if index is not None:
        x, y, w, h, palette, flip, shape = rows[index]
        if flip or not (0 <= x < 448 and 0 <= y < 224):
            return None
        if icon and (w, h) == (32, 16):
            return HUD_ICONS.get((palette, shape))
        if not icon and (w, h, palette) == (16, 8, 5):
            return (ITEM_DIGITS if item_count else HUD_DIGITS).get(shape)
    return None


def _panel(ram, seat, queue, rows):
    """An inventory or armor overlay changes what ordinary buttons do."""
    offset = 0x12E * seat
    opened, mode = ram[0x114CA + offset:0x114CC + offset]
    start = 0x1153C + offset
    index = queue.get(ram[start:start + 10])
    if opened != 1 or index is None:
        return None
    x, y, width, height, palette, flip, shape = rows[index]
    weapon = palette == 4 and shape in (0x562AEA, 0x563F8E, 0x562C2E, 0x5640F6,
                                      0x562C52, 0x56411E, 0x562A5A, 0x563EEE)
    weapon = weapon or (palette, shape) in _SELECTED_WEAPONS or HUD_ICONS.get((palette, shape)) in _WEAPON_IDS
    if ((width, height) not in ((32, 16), (32, 18)) or flip
            or (palette not in (5, 6, 7, 8) and not weapon)):
        return None
    if not (0 <= x < 448 and 0 <= y < 224):
        return None
    return {0: "items", 2: "armor"}.get(mode, "unknown")


def _spent_seals(ram, seat, items):
    """Only report zero-use seals if they account for every gap in the live bag."""
    offset = 0x12E * seat
    count = ram[0x11534 + offset]
    if not len(items) < count <= 8:
        return []
    by_slot = {it["slot"]: it for it in items}
    spent = []
    for slot in range(1, count+1):
        if slot in by_slot:
            continue
        pos = 0x114D4 + offset + (slot-1)*4
        raw = struct.unpack_from(">I", ram, pos)[0]
        if raw not in (0x022E0000, 0x02300000, 0x02310000, 0x02320000, 0x02330000,
                       0x02340000, 0x02370000, 0x02390000, 0x023A0000, 0x023B0000):
            return []
        code = f"0x{raw >> 16:04X}"
        if any(it["id"] == code for it in by_slot.values()):
            return []
        by_slot[slot] = dict(slot=slot, id=code, count=0)
        spent.append(by_slot[slot])
    return spent


def _panel_slots(ram, seat, panel, items, gear, queue, rows):
    """Only use calibrated menu layouts whose icons share the same inferred center."""
    if panel not in ("items", "armor"):
        return []
    offset = 0x12E * seat
    group, contents = (0, items) if panel == "items" else (2, gear)
    count = ram[0x11534 + offset + group]
    directions = {1: (5,), 2: (4, 6), 3: (8, 4, 6), 4: (8, 2, 4, 6),
                  5: (8, 9, 6, 4, 7), 6: (8, 9, 6, 4, 7, 2),
                  7: (8, 9, 6, 3, 1, 4, 7), 8: (8, 9, 6, 3, 2, 1, 4, 7)}.get(count)
    selected = ram[0x114D0 + offset + group]
    if not directions or selected >= count:
        return []
    if len(contents) != count:
        return []
    result, centers = [], set()
    for i, (direction, item) in enumerate(zip(directions, contents)):
        pos = 0x1153C + offset + i*10
        idx = queue.get(ram[pos:pos+10])
        if idx is None:
            return []
        x, y, width, height, pal, flip, shape = rows[idx]
        chosen = i == selected
        if flip or width != 32 or height != (18 if chosen else 16):
            return []
        if not item["count"]:
            code = {(7, 0x5636BA, False): "0x022E",
                    (7, 0x563702, False): "0x0230", (7, 0x564CFE, True): "0x0230",
                    (7, 0x563726, False): "0x0231",
                    (7, 0x56374A, False): "0x0232", (7, 0x564D4E, True): "0x0232",
                    (7, 0x5637FE, False): "0x0237",
                    (7, 0x56376E, False): "0x0233", (7, 0x56323A, False): "0x023A",
                    (7, 0x563282, False): "0x0239", (7, 0x5647FE, True): "0x0239",
                    (6, 0x56325E, False): "0x023B", (6, 0x5647D6, True): "0x023B",
                    (7, 0x564D26, True): "0x0231", (7, 0x5647AE, True): "0x023A"}.get((pal, shape, chosen))
        elif chosen and shape == 0x564056:
            code = {5: "0x0262", 6: "0x0248"}.get(pal)
        elif panel == "items" and chosen and (pal, shape) in _SELECTED_WEAPONS:
            code = _SELECTED_WEAPONS[pal, shape]
        elif panel == "items" and chosen and shape == 0x56411E:
            # Ice fan and Wu Yu share the same shape in three different views.
            code = {4: "0x024D", 8: "0x0261"}.get(pal)
        elif panel == "items" and chosen and shape == 0x56484E:
            code = "0x0224" if pal == 6 else None
        elif panel == "items" and chosen and shape == 0x564876:
            code = "0x0225" if pal == 6 else None
        elif panel == "items" and chosen and shape == 0x563C46:
            code = "0x022E" if pal == 6 else None
        elif panel == "items" and chosen and shape == 0x5642FE:
            code = "0x0212" if pal == 6 else None
        elif panel == "items" and chosen and shape == 0x564326:
            code = "0x0213" if pal == 8 else None
        elif panel == "armor" and chosen:
            code = ARMOR_HIGHLIGHTS.get((pal, shape))
        else:
            code = HIGHLIGHTED_ICONS.get(shape) if chosen else HUD_ICONS.get((pal, shape))
        # Both halberds share the normal AND highlighted icon. Match the live slot.
        if code == "0x025C" and item["id"] == "0x023F":
            code = item["id"]
        if code in ("0x0229", "0x022F", "0x0235", "0x0236", "0x0237", "0x0238", "0x023B") and item["count"] and pal != 6:
            return []
        if code == "0x0239" and pal != 7:
            return []
        if code != item["id"] or (code in ("0x023F", "0x0243", "0x024C", "0x024D", "0x025C") and pal != 4):
            return []
        # The highlighted icon is shifted five pixels left and one pixel up.
        dy, dx = divmod(direction - 1, 3)
        centers.add((x + 5*chosen - 28*(dx-1), y + chosen + 22*(dy-1)))
        result.append(dict(item, selected=chosen, direction=direction if count > 1 else None))
    return result if len(centers) == 1 else []


# Blood Zhao Yun's starting spear and the true halberd share an appearance tag.
# Only matched weapon-tip graphics distinguish the halberd in these poses.
HALBERD_TIPS = {(0x0BC2E5, 64, 33), (0x0BE967, 80, 27),
                (0x0C1BD6, 144, 28), (0x0C1E56, 80, 24)}


def _weapon_id_hint(ram, seat, character, items, queue, rows):
    """Cross-check the appearance record against the spare weapon in the bag."""
    if not (character in (7, 11) and seat in range(4)) and (character, seat) not in (
            (0, 0), (9, 0), (5, 0), (5, 1), (4, 0), (13, 0), (13, 1), (3, 0), (12, 1), (6, 0), (2, 0),
            (1, 0), (10, 0), (12, 0), (14, 0), (15, 0), (16, 0), (8, 0), (17, 0)):
        return None
    tag, target, active, owner = struct.unpack_from(">IIHH", ram, 0xDB86 + 32*seat)
    if (target, active, owner) != (0xA00000 + 64*seat, 2, 0x0200 + seat):
        return None
    if ram[0x11534 + 0x12E*seat] != len(items):
        return None
    if character in (8, 17):
        # Both Sun Quan portraits, 1P. A staff in reserve still leaves the
        # spear equipped. Require the reverse pair before blocking B moves.
        spear, staff = (0x387D00, 0x387D40) if character == 8 else (0x38B5C0, 0x38B600)
        spares = [(it["id"], it.get("count")) for it in items
                  if "0x023D" <= it["id"] <= "0x0255"
                  or it["id"] in ("0x0259", "0x025C", "0x025D", "0x0261", "0x0262")]
        if tag == spear and spares in ([], [("0x0255", 1)]):
            return "0x0254"
        if tag == staff and spares == [("0x0254", 1)]:
            return "0x0255"
        return None
    if character in (0, 9):
        # 1P, C challenge. Swapped each blade and then returned to the
        # starter with both portraits. Do not infer a blade from a spare.
        blades = ("0x023D", "0x023E", "0x0259")
        tags = (0x386440, 0x386480, 0x386500) if character == 0 else (0x38AF00, 0x38AF40, 0x38AFC0)
        if tag not in tags:
            return None
        held = blades[tags.index(tag)]
        spare = [it["id"] for it in items if it["id"] in (*blades, "0x023F", "0x025C")]
        if (held in spare or len(spare) != len(set(spare))
                or any(it.get("count") != 1 for it in items if it["id"] in spare)):
            return None
        if held == blades[0] and not spare and ram[0x13AD1] not in (1, 8):
            return None
        return held
    if character in (1, 10):
        # Both 1P spear pairs were switched in C in both directions. The
        # plain tag alone is not proof once other long weapons are possible.
        plain, upgrade = (0x3867C0, 0x386800) if character == 1 else (0x38B000, 0x38B080)
        spares = [(it["id"], it.get("count")) for it in items
                  if it["id"] in ("0x023F", "0x0240", "0x0241", "0x025C")]
        if tag == plain and spares == [("0x0241", 1)]:
            return "0x0240"
        if tag == upgrade and spares in ([], [("0x0240", 1)]):
            return "0x0241"
        return None
    if character == 2:
        # Ordinary Zhao Yun, 1P. Confirmed initial tag in N and both
        # directions of the spear/slot exchange in C. No halberd inference.
        spares = [(it["id"], it["count"]) for it in items
                  if it["id"] in ("0x023F", "0x0242", "0x0243", "0x025C")]
        chapter = ram[0x13AD1]
        if tag == 0x386AC0 and spares in ([], [("0x0242", 1)]):
            return "0x0243"
        if (tag == 0x386A80 and spares in ([], [("0x0243", 1)])
                and (chapter in (1, 2, 8) or chapter == 3 and struct.unpack_from(">H", ram, 0x13DC8)[0] < 6)):
            return "0x0242"
        return None
    if character in (6, 7, 15, 16):
        # Match the owner, not an assumed duo position. Tested ordinary
        # Pang Tong on all four seats. A spare alone never identifies a swap.
        old, new, plain, upgrade = {
            6: ("0x024E", "0x024F", 0x387840, 0x387880),
            7: ("0x0251", "0x0253", 0x387A40, 0x387A80),
            15: ("0x024E", "0x024F", 0x38B480, 0x38B4C0),
            16: ("0x0251", "0x0253", 0x38B500, 0x38B540),
        }[character]
        spares = [v["id"] for v in items if "0x024E" <= v["id"] <= "0x0253"]
        if tag == plain and spares in ([], [new]):
            return old
        if tag == upgrade and spares in ([], [old]):
            return new
        return None
    if character in (3, 12):
        # 正门续关。只认本机核过的机位和两弓组合。
        spares = [v["id"] for v in items if "0x0244" <= v["id"] <= "0x0247" or v["id"] == "0x025D"]
        plain, poison = (0x386C80, 0x386D40) if character == 3 else (0x38B140, 0x38B180)
        # 1P C 模式两位黄忠均实测过长弓、祝融神火弓正反两次换手。
        if seat == 0:
            fire = 0x386D00 if character == 3 else 0x38B1C0
            if tag == plain and spares == ["0x0246"]:
                return "0x0244"
            # After the archer discards his starter bow in the bandit
            # room the same owner and model record survives a scene change.
            onward = ram[0x13AD1] in range(3, 8) and _solo_first_seat(ram)
            # On the Wu route ordinary Huang Zhong can exchange the two
            # upgrades after dropping his starter. A highlighted bag slot
            # alone never tells us which bow he is holding.
            if (character == 3 and onward and ram[0x13AD1] == 7
                    and ram[0x13DD4:0x13DD7] == bytes((2, 0, 3))
                    and spares in (["0x0245"], ["0x0246"])):
                reserve = [(it["id"], it.get("count")) for it in items
                           if "0x023D" <= it["id"] <= "0x0255"
                           or it["id"] in ("0x0259", "0x025C", "0x025D", "0x0261", "0x0262")]
                if tag == fire and reserve == [("0x0245", 1)]:
                    return "0x0246"
                if tag == poison and reserve == [("0x0246", 1)]:
                    return "0x0245"
            # The solo hidden archer can leave the upper river without
            # breaking the iron chest. A missing spare is not a weapon ID.
            if (character == 12 and tag == plain and not spares and onward
                    and ram[0x13AD1] <= 6 and ram[0x13DD4:0x13DD7] == b"\x02\x00\x0c"):
                return "0x0244"
            if tag == fire and (spares == ["0x0244"] or
                    (character == 3 and not spares and (ram[0x13AD1] in (2, 8) or onward))):
                return "0x0246"
            if character == 12:
                return None
        if tag == plain and spares == ["0x0245"]:
            return "0x0244"
        if tag == poison and spares == ["0x0244"]:
            return "0x0245"
        return None
    if character in (4, 13):
        spares = [v["id"] for v in items if "0x0248" <= v["id"] <= "0x024B"]
        sword, twin = (0x3870C0, 0x387180) if character == 4 else (0x38B280, 0x38B300)
        # C, 1P, both portraits. A swap in each direction established
        # distinct 青釭剑 records. Keep the spare, as two B moves are lost.
        if seat == 0:
            blade = 0x387140 if character == 4 else 0x38B340
            if len(spares) == 1 and all(v.get("count") == 1 for v in items if v["id"] in spares):
                if tag == sword and spares == ["0x024A"]:
                    return "0x0248"
                if tag == blade and spares == ["0x0248"]:
                    return "0x024A"
            if character == 13:
                return None
        # N 正门续关，玄铁鸳鸯简只核过 1P 普通马超与 2P 锦马超。
        if tag == sword and spares == ["0x024B"]:
            return "0x0248"
        if tag == twin and spares == ["0x0248"]:
            return "0x024B"
        return None
    if character == 14:
        # The strategist's sword has its own 1P tag. A fan in the bag
        # is not proof that the fan is already held.
        spares = [(it["id"], it["count"]) for it in items
                  if it["id"] in ("0x0248", "0x024C", "0x024D", "0x0261", "0x0262")]
        if ram[0x13AD1] in (4, 5, 6, 7):
            if tag == 0x38B440 and spares in ([], [("0x024C", 1)]):
                return "0x0262"
            if tag == 0x38B3C0 and spares == [("0x0262", 1)]:
                return "0x024C"
        if tag == 0x38B380 and spares == [("0x024C", 1)] and ram[0x13AD1] == 3:
            return "0x0248"
        if (tag == 0x38B3C0 and ram[0x13AD1] in (3, 4, 5, 6, 7)
                and (spares in ([], [("0x0248", 1)]) or (
                    ram[0x13AD1] in (6, 7) and spares == [("0x024D", 1)]))):
            return "0x024C"
        # The sword and the ice fan share the same appearance tag. Require
        # the 1P render observation recorded on the ice -> fire -> ice swap.
        # These transient words can disappear in combat. Never use them alone.
        if (tag == 0x38B380 and ram[0x13AD1] in (6, 7)
                and spares == [("0x024C", 1)]
                and ram[0x1FF10:0x1FF18] == bytes.fromhex("00000011 00d090f4")):
            return "0x024D"
        return None
    if character == 5:
        spares = sorted(it["id"] for it in items
                        if it["id"] in ("0x0248", "0x024C", "0x024D", "0x0261", "0x0262"))
        # N 3, 2P joined Ma Chao at the well. Only the starter/fire fan
        # exchange was checked on this seat. The two dropped swords carry
        # the same item id, but equipped appearances are hero-specific.
        if seat == 1:
            if (ram[0x13AD1] == 3 and len(spares) == 1
                    and any(it["id"] == spares[0] and it.get("count") == 1 for it in items)):
                if tag == 0x387440 and spares == ["0x024C"]:
                    return "0x0248"
                if tag == 0x3874C0 and spares == ["0x0248"]:
                    return "0x024C"
            return None
        # On the Wu ship the bandit-room route can bypass both fans.
        # A 1P sword swap needs a matching body and one opposite spare.
        if (ram[0x13AD1] == 4 and ram[0x13AD0] in (5, 9, 18)
                and ram[0x13DD4:0x13DD7] == bytes((2, 0, 5)) and ram[0x13DDA]
                and tag in (0x387440, 0x387500)):
            other = [(v["id"], v.get("count")) for v in items
                     if "0x023D" <= v["id"] <= "0x0262"]
            if tag == 0x387440 and other == [("0x0262", 1)]:
                return "0x0248"
            if tag == 0x387500 and other == [("0x0248", 1)]:
                return "0x0262"
        # 1P received the ice fan without the fire fan on this route.
        # Follow that complementary pair onto the raft and into the tomb.
        # Both orientations were verified with normal weapon swaps.
        room = (ram[0x13AD0], struct.unpack_from(">H", ram, 0x13DC8)[0])
        if (_river_pair(ram) and (
                ram[0x13AD1] == 7 and room in ((8, 4), (2, 4), (3, 4), (3, 5), (3, 6))
                or ram[0x13AD1] == 6 and room in ((4, 2), (4, 3), (4, 4), (2, 3),
                                                  (2, 4), (2, 5), (2, 6), (2, 7), (8, 7), (8, 8)))):
            other = [(v["id"], v.get("count")) for v in items
                     if "0x023D" <= v["id"] <= "0x0262"]
            if tag == 0x387480 and other == [("0x0262", 1)]:
                return "0x024D"
            if tag == 0x387500 and other == [("0x024D", 1)]:
                return "0x0262"
        # Starting sword, fire fan, ice fan, Wu Yu, red sword. The tag belongs to
        # the equipped item, while the panel displays a spare to switch to.
        # The two fans are interchangeable after the well and turtle room.
        # Require the *other* fan in the bag and an exact one-item stack.
        if ram[0x13AD1] in (6, 7) and len(spares) == 1:
            other = {0x387480: ("0x024C", "0x024D"), 0x3874C0: ("0x024D", "0x024C")}.get(tag)
            if (other and spares == [other[0]]
                    and any(it["id"] == other[0] and it.get("count") == 1 for it in items)):
                return other[1]
        if tag == 0x3874C0 and spares in ([], ["0x0248"], ["0x0261"], ["0x0262"], ["0x024D", "0x0262"]):
            return "0x024C"
        if (tag == 0x387500 and not spares and ram[0x13AD1] in (4, 5, 6, 7)):
            return "0x0262"
        if tag == 0x387500 and spares in (["0x024C"], ["0x024C", "0x024D"]):
            return "0x0262"
        if tag == 0x387480 and (spares == ["0x024C", "0x0262"]
                                or ram[0x13AD1] in (6, 7) and spares in ([], ["0x0248"])):
            return "0x024D"
        # On the northern route the fire fan may already have been dropped.
        if tag == 0x387540 and spares in ([], ["0x024C"]):
            return "0x0261"
        if tag == 0x387440 and (spares == ["0x024C"]
                                or ram[0x13AD1] in (6, 7) and spares == ["0x024D"]):
            return "0x0248"
        return None
    weapons = {it["id"] for it in items if it["id"] in ("0x023F", "0x0242", "0x0243", "0x025C")}
    if tag == 0x38B100 and "0x0243" not in weapons:
        return "0x0243"
    # The starter and halberds can share a tag. Only identify the plain
    # spear before halberds are obtainable, or in a fresh C setup.
    chapter = ram[0x13AD1]
    if tag == 0x38B0C0 and not weapons and (chapter in (1, 2, 8) or
            chapter == 3 and struct.unpack_from(">H", ram, 0x13DC8)[0] < 6):
        return "0x0242"
    if tag == 0x38B0C0 and "0x0243" in weapons and "0x0242" not in weapons:
        pos = 0x15758 + seat*100
        idx = queue.get(ram[pos:pos+10])
        if idx is not None:
            _, _, width, height, palette, _, shape = rows[idx]
            if seat == 1 and palette == seat and (shape, width, height) in HALBERD_TIPS:
                # The tip confirms a halberd, never its variant. At the tomb
                # both fit the same stance. Check which one stayed in the bag.
                if ram[0x13AD1] == 6:
                    if weapons == {"0x0243", "0x025C"}:
                        return "0x023F"
                    if weapons == {"0x0243", "0x023F"}:
                        return "0x025C"
                    return None
                if weapons == {"0x0243"}:
                    return "0x025C"
        if weapons != {"0x0243"}:
            return None
        # Once the halberd is obtainable a missing tip is ambiguous.
        chapter = ram[0x13AD1]
        section = struct.unpack_from(">H", ram, 0x13DC8)[0]
        if chapter in (1, 2) or (chapter == 3 and section < 6):
            return "0x0242"
    return None


def _seat_candidates(ram, rows, queue):
    """Tentative M204 mapping. Drop stale or ambiguous records instead of guessing."""
    # Four body drawing blocks, ten sprite descriptors per block.
    first = [ram[p:p + 10] for p in range(0x1574E, 0x158DE, 100)]
    for seat, entry in enumerate(first):
        index = queue.get(entry)
        if first.count(entry) != 1 or index is None:
            yield None
            continue
        if not rows[index][2] or not rows[index][3]:
            yield None
            continue
        # 68000 high word first, as returned by the PGM bridge.
        base = 0x13DD4 + seat * 0x406
        high, low = struct.unpack_from(">HH", ram, base + 10)
        status, seat_id, character = ram[base:base + 3]
        if status != 2 or seat_id != seat or character >= len(CHARACTERS):
            character = None
        used = ram[0x11534 + 0x12E * seat]
        items = list(_item_candidates(ram, seat))
        spent_seals = _spent_seals(ram, seat, items)
        layout = sorted(items + spent_seals, key=lambda item: item["slot"])
        gear = list(_item_candidates(ram, seat, group=2))
        panel = _panel(ram, seat, queue, rows)
        icon = 0x115DA + 0x12E * seat
        code = _hud_match(ram, icon, queue, rows, icon=True)
        count = _hud_match(ram, icon + 10, queue, rows, item_count=True)
        selected = ram[0x114D0 + 0x12E * seat] + 1
        form = None
        if count == 0 and 1 <= selected <= ram[0x11534 + 0x12E * seat] <= 8:
            slot = 0x114D4 + 0x12E * seat + 4 * (selected - 1)
            spent = ram[slot:slot+3]
            body = rows[index][-1] >> 16
            if code == "0x023A" and body in (0x24, 0x25, 0x26) and spent == b"\x02\x3a\x00":
                form = "曹仁"
            elif seat == 1 and character == 11 and spent == b"\x02\x31\x00":
                badge = queue.get(ram[icon:icon+10])
                if (body in (0x38, 0x39, 0x3A) and badge is not None
                        and tuple(rows[badge][2:6]) == (32, 16, 7, 0) and rows[badge][-1] == 0x563726
                        and struct.unpack_from(">I", ram, 0xDBA6)[0] == 0x38B9C0):
                    form = "徐晃"
            elif seat == 1 and character == 11 and spent == b"\x02\x37\x00":
                # The gray icon persists after the transformation ends.
                badge = queue.get(ram[icon:icon+10])
                if (body in (0x3B, 0x3C, 0x3D, 0x3E) and badge is not None
                        and tuple(rows[badge][2:6]) == (32, 16, 7, 0) and rows[badge][-1] == 0x5637FE
                        and struct.unpack_from(">I", ram, 0xDBA6)[0] == 0x38BA00):
                    form = "吕布"
            elif seat == 0 and character == 5:
                # A used seal has a different icon during the timed form.
                used_icon = queue.get(ram[icon:icon+10])
                tag = struct.unpack_from(">I", ram, 0xDB86)[0]
                if used_icon is not None and tuple(rows[used_icon][2:6]) == (32, 16, 7, 0):
                    badge = rows[used_icon][-1]
                    if (spent == b"\x02\x30\x00" and body in (0x28, 0x29)
                            and tag == 0x38B780 and badge == 0x563702):
                        form = "夏侯惇"
                    elif (spent == b"\x02\x32\x00" and body in (0x2B, 0x2C, 0x2D, 0x2E)
                          and tag == 0x38B800 and badge == 0x56374A):
                        form = "许褚"
                    elif (spent == b"\x02\x33\x00" and body in (0x2E, 0x2F)
                          and tag == 0x38B840 and badge == 0x56376E):
                        form = "张郃"
                    elif (spent == b"\x02\x34\x00" and body in (0x29, 0x2A, 0x2B)
                          and tag == 0x38B7C0 and badge == 0x563792):
                        form = "牛金"
                    elif (spent == b"\x02\x2e\x00" and body == 0x23
                          and tag == 0x38B6C0 and badge == 0x5636BA):
                        form = "程昱"
        # The tiger tally keeps the same gray badge at zero and while active.
        # Do not offer D again during the mounted form, even with uses left.
        if (code == "0x0239" and count is not None and 0x3E <= rows[index][-1] >> 16 <= 0x41
                and struct.unpack_from(">I", ram, 0xDB86 + 0x20 * seat)[0] == 0x3D3458
                and any(it["slot"] == selected and it["id"] == code and it["count"] == count
                        for it in layout)):
            form = "骑象孟优"
        # The banner keeps its ordinary icon while controlling the wooden soldier.
        if (code == "0x023B" and count is not None and (rows[index][-1] >> 16) in (0x50, 0x51)
                and struct.unpack_from(">I", ram, 0xDB86 + 0x20 * seat)[0] == 0x3C4C24
                and any(it["slot"] == selected and it["id"] == code and it["count"] == count
                        for it in layout)):
            form = "木人"
        if code == "0x025C" and any(it["slot"] == selected and it["id"] == "0x023F" for it in items):
            code = "0x023F"
        if not any(it["slot"] == selected and it["id"] == code and it["count"] == count
                   for it in items):
            code, selected = None, None
        elif seat == 1 and character == 11 and count and code in ("0x0231", "0x023A"):
            # The first or second use after a refill keeps a normal, numbered seal.
            # Confirm the active fighter as well as the portrait before blocking D.
            body = rows[index][-1] >> 16
            tag = struct.unpack_from(">I", ram, 0xDBA6)[0]
            if code == "0x0231" and tag == 0x38B9C0 and body in (0x38, 0x39, 0x3A):
                form = "徐晃"
            elif code == "0x023A" and tag == 0x38B700 and body in (0x24, 0x25, 0x26):
                form = "曹仁"
        elif seat == 0 and character == 5 and count and code in ("0x0230", "0x0232", "0x0233", "0x0234"):
            # After a refill the active general can have a *live* seal icon.
            # D would now end the form, even though inventory still shows charges.
            body = rows[index][-1] >> 16
            tag = struct.unpack_from(">I", ram, 0xDB86)[0]
            if code == "0x0234" and tag == 0x38B7C0 and body in (0x29, 0x2A, 0x2B):
                form = "牛金"
            elif code == "0x0230" and tag == 0x38B780 and body in (0x28, 0x29):
                form = "夏侯惇"
            elif code == "0x0232" and tag == 0x38B800 and body in (0x2B, 0x2C, 0x2D, 0x2E):
                form = "许褚"
            elif code == "0x0233" and tag == 0x38B840 and body in (0x2E, 0x2F):
                form = "张郃"
        yield {"score": (high << 16) | low, "sprite_index": index, "xywh": rows[index][:4],
               "character_id": character,
               "character_name": CHARACTERS[character] if character is not None else None,
               "form_hint": form, "lives_with_current": ram[base + 5],
               "weapon_id_hint": _weapon_id_hint(ram, seat, character, layout, queue, rows),
               "gauge_full": _hud_match(ram, 0x15CB8 + 10 * seat, queue, rows),
               "hud_item_count": count, "hud_item_id": code,
               "selected_slot": selected, "item_candidates": items, "spent_seals": spent_seals,
               "inventory_slot_count": used if used <= 8 else None,
               "panel_closed": ram[0x114CA + 0x12E * seat] == 0,
               "equipment_candidates": gear, "equipment_slot_count": ram[0x11536 + 0x12E * seat],
               "open_panel": panel,
               "panel_slots": _panel_slots(ram, seat, panel, layout, gear, queue, rows)}


def _bar(ram, bitmap, tail, origin, width):
    """Validate the moving end of a HUD bar. Never dereference the drawing address."""
    end = struct.unpack_from(">I", ram, bitmap)[0]
    remainder = ram[tail]
    filled = (end - origin) * 2 + remainder
    if end >= origin and end % 4 == 0 and remainder <= 8 and 0 <= filled <= width:
        return filled
    return None


def _vitals(ram, seat):
    # The lower two seats occupy the left and right ends of the bottom row.
    origins = (0x904214, 0x90428C, 0x905914, 0x90598C)
    if seat >= len(origins):
        return {"hp_pixels": None, "hp_width": None, "gauge_pixels": None}
    p = 0x14014 + 0x406 * seat
    width = ram[0x13DDA + 0x406 * seat]
    hp = _bar(ram, p + 2, p, origins[seat], width) if 0 < width <= 128 else None
    gauge = ram[0x15D20 + 0x80 * seat]
    return {"hp_pixels": hp, "hp_width": width if hp is not None else None,
            "gauge_pixels": gauge if gauge <= 64 else None}


def _river_pair(ram):
    """Two active seats with matching portraits on the river and tomb routes."""
    second = 0x13DD4 + 0x406
    return (ram[0x13DD4:0x13DD7] == bytes((2, 0, 5)) and ram[0x13DDA]
            and ram[second:second+3] == bytes((2, 1, 11)) and ram[second+6]
            and not any(ram[0x13DDA + 0x406*i] for i in (2, 3)))


def _solo_first_seat(ram):
    return bool(ram[0x13DDA]) and not any(ram[0x13DDA + 0x406*i] for i in (1, 2, 3))


def observe_mountain_pair(data, state, combat, motion):
    """Report the mountain village's two visible bars for review only.

    The painted bars can trail damage by many frames. Never infer a second
    target from the lingering HUD or use an animated value for actual HP.
    """
    timer = state.get("timer_hint")
    if ((state.get("chapter_signal"), state.get("phase_byte")) != (6, 0)
            or state.get("section_signal") not in (0, 1) or set(state.get("players") or ()) != {1, 2}
            or type(timer) is not int or not 0 < timer <= 99
            or any(state.get(k) for k in ("pause_combat", "transition", "prompt", "position_suspended"))):
        return None
    camera = state.get("camera") or {}
    cx, cy = camera.get("x"), camera.get("y")
    if type(cx) is not int or type(cy) is not int:
        return None
    ram = _buffer(data, 0x20000, "M204 68000 work RAM")
    if ((ram[0x11082], ram[0x11250], ram[0x17100]) != (2, 2, 2)
            or [i for i in range(4) if ram[0x13DDA + i*0x406]] != [0, 1]):
        return None
    panels = []
    for slot, role, name, location, rows, numeric, bitmap, base in (
            (28, 42, "孟优", "lower", 2, 0x1124C, 0x11088, 0x90592C),
            (29, 41, "孟获", "upper", 1, 0x1141A, 0x11256, 0x90572C)):
        actor, body = combat.get(slot) or {}, motion.get(slot) or {}
        x, y = body.get("world_x"), body.get("world_y")
        hp = actor.get("hp")
        if ((actor.get("role"), actor.get("form")) != (role, role)
                or type(hp) is not int or not 0 < hp <= rows*352
                or type(x) is not int or type(y) is not int or not body.get("mode")
                or not 0 <= x-cx < 448 or not 0 <= y-cy < 224):
            return None
        band, pixels = divmod(hp-1, 352)
        if (struct.unpack_from(">BBH", ram, numeric) != (rows, band+1, hp)
                or _bar(ram, bitmap, bitmap-4, base+256*band, 352) != pixels+1):
            return None
        panels.append(dict(name=name, panel=location, slot=slot-27, hp_pixels=hp, hp_width=352*rows))
    return panels


def observe_late_mount(data, state, combat, motion):
    """Read the late mounted panel for review only. Never add a combat target.

    Section 4 also contains the dismount. Require a fresh match between the
    body, ground lane, enemy slot, numeric HUD and drawn bar on this frame.
    """
    timer = state.get("timer_hint")
    if ((state.get("chapter_signal"), state.get("phase_byte"), state.get("section_signal")) != (6, 0, 4)
            or set(state.get("players") or ()) != {1} or state.get("boss")
            or type(timer) is not int or not 0 < timer <= 99
            or any(state.get(k) for k in ("pause_combat", "transition", "prompt", "position_suspended"))):
        return None
    actor, foe, body = combat.get(36) or {}, combat.get(28) or {}, motion.get(28) or {}
    hp = foe.get("hp")
    if (actor.get("role") in (None, 42, 45) or actor.get("role") != actor.get("form")
            or (foe.get("role"), foe.get("form")) != (42, 42) or type(hp) is not int or not 200 <= hp <= 352
            or body.get("vertical_offset") != 0 or body.get("mode") not in (2, 3, 8)):
        return None
    ram = _buffer(data, 0x20000, "M204 68000 work RAM")
    if (not _solo_first_seat(ram)
            or (ram[0x11082], ram[0x17100], ram[0x11250], ram[0x1141A]) != (2, 1, 0, 0)
            or struct.unpack_from(">BBH", ram, 0x1124C) != (2, 1, hp)
            or _bar(ram, 0x11088, 0x11084, 0x90592C, 352) != hp):
        return None
    pos = 0x16E1C
    pose = ram[pos+5] & 127, ram[0x17121] & 127
    if pose not in ((62, 66), (63, 66), (64, 67), (65, 67), (64, 66), (66, 67), (62, 67), (63, 67)):
        return None
    descriptor = ram[pos:pos+10]
    rows = [row for i, row in enumerate(state.get("sprites") or ()) if ram[i*10:i*10+10] == descriptor]
    if len(rows) != 1:
        return None
    x, y, w, h, palette, _, shape = rows[0]
    wx, wy = body.get("world_x"), body.get("world_y")
    camera = state.get("camera") or {}
    cx, cy, lane = camera.get("x"), camera.get("y"), _draw_lanes(ram).get(pos)
    if (not all(type(v) is int for v in (wx, wy, cx, cy, lane)) or not w or not h
            or not 0 <= x+w//2 < 448 or not -h < y < 224 or palette not in (9, 12) or shape >> 16 != pose[0]
            or not 0 <= wx-cx < 448 or not 0 <= wy-cy < 224 or abs(wy-lane) > 3 or abs(wx-cx-(x+w//2)) > 80):
        return None
    return dict(name="孟优", form="骑象", panel="lower", slot=1, hp_pixels=hp, hp_width=704)


def _meng_you_pose(ram, active):
    """The same lower panel spans Meng You leaving the elephant."""
    section = struct.unpack_from(">H", ram, 0x13DC8)[0]
    if section not in (1, 2, 3):
        return False
    pose = ram[0x16E21] & 0x7F, ram[0x17121] & 0x7F
    if pose in ((0x3E, 0x42), (0x3F, 0x42), (0x40, 0x43), (0x41, 0x43)):
        return True
    if ram[0x11250] or not _solo_first_seat(ram):
        return False
    if pose == (0x41, 0x42):
        return active == 1 and section == 2
    return pose in ((0x40, 0x42), (0x42, 0x43), (0x3E, 0x43), (0x3F, 0x43))


def _solo_final_pair(ram, section):
    if section in (11, 12, 13):
        # The crane in the first slot can still hold 704 after leaving.
        # Only slots 2 and 3 draw the corresponding lower and upper bars.
        if (not _solo_first_seat(ram) or ram[0x17100] != 2
                or ram[0x11082] != 2 or ram[0x11250] != 2
                or ram[0x13B17] != 100 or not 1 < ram[0x13B16] <= 100
                or (ram[0x16E85] & 127, ram[0x1712B] & 127) not in (
                    (0x19, 0x1E), (0x1A, 0x1E), (0x1B, 0x1E), (0x1C, 0x1F))
                or ram[0x16EE9] & 127 not in (0x1F, 0x20, 0x21)
                or ram[0x17135] & 127 != 0x21):
            return False
        # In section 11 the late low-health pair and single-survivor
        # layouts have separate evidence. Leave those paths alone.
        if section == 11 and ram[0x1124D] != 2 and ram[0x1141B] != 2:
            return False
        # Only a simultaneous pair on their last layers was seen this late.
        if section == 13 and (ram[0x1124D], ram[0x1141B]) != (1, 1):
            return False
        for base, start in ((0x11082, 0x90592C), (0x11250, 0x90572C)):
            total, layer, hp = struct.unpack_from(">BBH", ram, base + 0x1CA)
            width = hp - 352 * (layer - 1)
            if (total != 2 or layer not in (1, 2) or not 1 <= width <= 352
                    or _bar(ram, base + 6, base + 2, start + (layer-1)*0x100, 352) != width):
                return False
        return True
    return (section == 7 and _solo_first_seat(ram) and ram[0x17100] == 2
            and ram[0x11082] == ram[0x11250] == 2 and ram[0x1124C] == ram[0x1141A] == 2)


def _early_final_pair(ram):
    """Read both opening HUD bars before the regular fight sector starts.

    The actors and the pose shadows exist before either bar is painted.
    This evidence is for observation only. It never promotes a target.
    """
    if (not _solo_first_seat(ram) or ram[0x17100] != 2
            or ram[0x11082] != 2 or ram[0x11250] != 2
            or (ram[0x16E85] & 0x7F) not in range(0x19, 0x1D)
            or (ram[0x1712B] & 0x7F) not in (0x1E, 0x1F)
            or (ram[0x16EE9] & 0x7F) not in (0x1F, 0x20, 0x21)
            or ram[0x17135] & 0x7F != 0x21):
        return None
    pair = {}
    for panel, name, base, origin in (("lower", "孙权", 0x11082, 0x905A2C),
                                      ("upper", "曹操", 0x11250, 0x90582C)):
        total, active, hp = struct.unpack_from(">BBH", ram, base + 0x1CA)
        if ((total, active) != (2, 2) or not 352 < hp <= 704
                or _bar(ram, base + 6, base + 2, origin, 352) != hp - 352):
            return None
        pair[panel] = {"name": name, "hp_pixels": hp, "hp_width": 704, "slot": None}
    return pair


def _final_sun(ram):
    section = struct.unpack_from(">H", ram, 0x13DC8)[0]
    layout = section, ram[0x17100], ram[0x11250]
    if (layout not in ((8, 2, 2), (9, 2, 2), (10, 2, 2), (11, 1, 0),
                       (15, 2, 2), (16, 2, 2), (17, 2, 2))
            and not _solo_final_pair(ram, section)):
        return False
    pose = ram[0x16E85] & 0x7F, ram[0x1712B] & 0x7F
    if pose in ((0x19, 0x1E), (0x1A, 0x1E), (0x1B, 0x1E), (0x1C, 0x1F)):
        return True
    # While changing poses the shadow can lag one frame behind Sun Quan.
    return (_solo_first_seat(ram) and section in (7, 8)
            and pose in ((0x19, 0x1F), (0x1A, 0x1F), (0x1B, 0x1F), (0x1C, 0x1E)))


def _boss(ram, chapter, *, solo_live=False, last_second=False):
    # The result register lingers after the HUD disappears. Require two flags,
    # an observed stage/layout pair and independent bar geometry.
    allowed_counts = (1, 2) if chapter == 3 or (chapter, ram[0x13AD0]) in ((5, 4), (6, 8)) else (1,)
    # On the solo Wu ship the count can rise to two on Gan Ning's last
    # row without a second bar. Require the original one-player layout,
    # then independently verify Gan Ning's body, shadow and bar below.
    solo_gan = ((chapter, ram[0x13AD0]) == (4, 10) and ram[0x17100] == 2
                and struct.unpack_from(">H", ram, 0x13DC8)[0] in (4, 5)
                and ram[0x1124D] == 1 and not ram[0x11250] and not ram[0x1141A]
                and _solo_first_seat(ram))
    # On the left deck the fire can advance before the last hit.
    # A life bar can linger after a timeout. Never identify that as
    # an active encounter from the remaining boss bar alone.
    left_gan = False
    if ((chapter, ram[0x13AD0]) == (4, 9) and solo_live and _solo_first_seat(ram)
            and not ram[0x11250] and not ram[0x1141A] and ram[0x13B17] == 100
            and 1 < ram[0x13B16] <= 100):
        segment = struct.unpack_from(">H", ram, 0x13DC8)[0]
        left_gan = segment in (4, 7) and ram[0x17100] == 1
        if segment in (5, 6, 7, 8) and ram[0x17100] == 2 and ram[0x1124D] == 1:
            # The crane in the distance has not opened an upper bar.
            solo_gan = True
    if solo_gan:
        allowed_counts = (1, 2)
    if ram[0x11082] != 2 or ram[0x17100] not in allowed_counts:
        return None
    total, active, hp = struct.unpack_from(">BBH", ram, 0x1124C)
    capacity = total * 352
    early_wu = (last_second and chapter == 7 and ram[0x13AD0] in (3, 6)
                and struct.unpack_from(">H", ram, 0x13DC8)[0] == 5
                and not ram[0x11250] and not ram[0x1141A] and 0 < hp <= capacity
                and ram[0x13B17] == 100 and 1 < ram[0x13B16] <= 100)
    # A fresh wave can start before Xiahou Yuan or Cheng Yu has left.
    # Only their final lower row survived in these single-player rooms.
    late_wei = (chapter == 5 and total == 2 and active == 1 and 0 < hp <= 352
                and (ram[0x13AD0], struct.unpack_from(">H", ram, 0x13DC8)[0])
                in ((8, 10), (4, 13)) and _solo_first_seat(ram)
                and ram[0x17100] == 1 and not ram[0x11250] and not ram[0x1141A])
    if chapter == 1 and (active, total) == (1, 1):
        name = "夏侯惇"
        # The lower player row moves the boss panel in the 1P + 3P sample.
        origins = (0x90592C, 0x90542C) if ram[0x13DDA + 2 * 0x406] else (0x90592C,)
    elif (chapter == 1 and total == 2 and active in (1, 2)
          and sum(bool(ram[0x13DDA + seat*0x406]) for seat in range(4)) >= 3
          and (ram[0x16E21] & 0x7F) in (0x28, 0x29)):
        # The three- and four-player layout adds half a row to the full row.
        name = "夏侯惇"
        capacity = 352 + 176
        origins = (0x90542C if active == 1 else 0x90552C,)
    elif (chapter, ram[0x13AD0]) == (2, 2) and total == 2 and active in (1, 2):
        name = "曹仁"
        origins = (0x90592C if active == 1 else 0x905A2C,)
    elif ((chapter, ram[0x13AD0]) == (2, 3) and total == 2 and active in (1, 2)
          and _solo_first_seat(ram) and not ram[0x11250]
          and struct.unpack_from(">H", ram, 0x13DC8)[0] in (4, 5, 6)
          and (ram[0x16E21] & 0x7F) in (0x24, 0x25) and (ram[0x17121] & 0x7F) == 0x26):
        # Upstream Cao Ren replaces a leopard. Wait for both the officer
        # and his shadow rather than trusting the previous occupant.
        name = "曹仁"
        origins = (0x90592C if active == 1 else 0x905A2C,)
    elif ((chapter, ram[0x13AD0]) == (3, 2) and total == 2 and active in (1, 2) and hp > 0
          and ram[0x17100] == 1 and not ram[0x11250] and not ram[0x1141A]
          and ram[0x13DDA] and ram[0x13DDA+0x406]
          and not any(ram[0x13DDA + i*0x406] for i in (2, 3))
          and struct.unpack_from(">H", ram, 0x13DC8)[0] in (4, 5, 6, 7)
          and (ram[0x16E21] & 0x7F) in (0x21, 0x22) and (ram[0x17121] & 0x7F) == 0x23):
        # Jiangxia, seats 1 and 2. The curtain can show a full bar before
        # the first body arrives. Keep the single-seat observation separate.
        name = "司马懿"
        origins = (0x905A2C if active == 2 else 0x90592C,)
    elif ((chapter, ram[0x13AD0]) == (3, 3) and total == 2 and active in (1, 2) and hp > 0
          and ram[0x17100] == 1 and not ram[0x11250] and not ram[0x1141A]
          and ram[0x13DDA] and ram[0x13DDA+0x406]
          and not any(ram[0x13DDA + i*0x406] for i in (2, 3))
          and struct.unpack_from(">H", ram, 0x13DC8)[0] in (7, 8, 9)
          and (ram[0x16E21] & 0x7F) in (0x2E, 0x2F) and (ram[0x17121] & 0x7F) == 0x30):
        # Returning from Jiangxia, with or without the room behind the fence.
        name = "张郃"
        origins = (0x90592C if active == 1 else 0x905A2C,)
    elif ((chapter, ram[0x13AD0]) == (3, 1) and total == 2 and active in (1, 2)
          and struct.unpack_from(">H", ram, 0x13DC8)[0] in (4, 5, 6, 7)
          and (ram[0x16E21] & 0x7F) in (0x2E, 0x2F) and (ram[0x17121] & 0x7F) == 0x30):
        # After the well, match the first enemy's body and shadow graphics groups.
        name = "张郃"
        origins = (0x90592C if active == 1 else 0x905A2C,)
    elif (chapter == 4 and total == 2 and active in (1, 2)
          and (left_gan or solo_gan or (ram[0x13AD0], struct.unpack_from(">H", ram, 0x13DC8)[0])
               in ((9, 5), (9, 6), (10, 3), (10, 4)))
          and (ram[0x16E21] & 0x7F) in (0x32, 0x33, 0x34) and (ram[0x17121] & 0x7F) == 0x34):
        name = "甘宁"
        origins = (0x905A2C if active == 2 else 0x90592C,)
    elif ((chapter, ram[0x13AD0]) == (4, 15) and total == 3 and active in (1, 2, 3)
          and (struct.unpack_from(">H", ram, 0x13DC8)[0] in (5, 6)
               or (struct.unpack_from(">H", ram, 0x13DC8)[0] in (3, 4)
                   and (_solo_first_seat(ram) or _river_pair(ram))))
          and (ram[0x16E85] & 0x7F) in (0x29, 0x2A, 0x2B) and (ram[0x1712B] & 0x7F) == 0x2B):
        # Both a solo 1P and a 1P+2P pair bypassing the cabin reach section
        # 3 or 4. His body remains in slot two and the top row wraps.
        name = "牛金"
        origins = (0x905A2C if active == 2 else 0x90592C,)
    elif ((chapter, ram[0x13AD0]) == (7, 0) and total == 3 and active in (1, 2, 3)
          and struct.unpack_from(">H", ram, 0x13DC8)[0] in (1, 2, 3)
          and (ram[0x16E21] & 0x7F) in (0x34, 0x35) and (ram[0x17121] & 0x7F) in (0x35, 0x36)):
        name = "周泰"
        origins = (0x905A2C if active == 2 else 0x90592C,)
    elif ((chapter, ram[0x13AD0]) == (7, 5) and total == 2 and active in (1, 2)
          and struct.unpack_from(">H", ram, 0x13DC8)[0] in (4, 5)
          and (ram[0x16E21] & 0x7F) in (0x37, 0x38) and (ram[0x17121] & 0x7F) == 0x38):
        name = "吕蒙"
        origins = (0x905A2C if active == 2 else 0x90592C,)
    elif ((chapter, ram[0x13AD0]) == (7, 6) and total == 3 and active in (1, 2, 3)
          and (struct.unpack_from(">H", ram, 0x13DC8)[0] in (7, 8, 9, 10)
               # Nanjun's right gate can introduce Huang Gai in section 5
               # after 1P is out. His predecessor's sprite lasts an extra
               # frame. Require both body and shadow, and a live 2P panel.
               or early_wu
               or (struct.unpack_from(">H", ram, 0x13DC8)[0] == 6 and _solo_first_seat(ram)
                   and not ram[0x11250] and not ram[0x1141A]))
          and (ram[0x16E21] & 0x7F) in (0x36, 0x37) and (ram[0x17121] & 0x7F) == 0x37):
        name = "黄盖"
        origins = (0x905A2C if active == 2 else 0x90592C,)
    elif ((chapter, ram[0x13AD0]) == (7, 3) and total == 4 and active in (1, 2, 3, 4)
          and (struct.unpack_from(">H", ram, 0x13DC8)[0] in (6, 7, 8, 9, 12, 13, 14, 15)
               or early_wu)
          and (ram[0x16E21] & 0x7F) in (0x19, 0x1A, 0x1B, 0x1C)
          and (ram[0x17121] & 0x7F) in (0x1E, 0x1F)):
        name = "孙权"
        origins = (0x905A2C if active in (2, 4) else 0x90592C,)
    elif ((chapter, ram[0x13AD0]) == (5, 0) and total == 3 and active in (1, 2, 3)
          and (struct.unpack_from(">H", ram, 0x13DC8)[0] in (0, 1)
               or (struct.unpack_from(">H", ram, 0x13DC8)[0] in (2, 3)
                   and active in (1, 2) and _solo_first_seat(ram))
               or (struct.unpack_from(">H", ram, 0x13DC8)[0] == 2 and active == 1
                   and (ram[0x16E21] & 0x7F) == 0x39 and ram[0x13B16] == 59))
          and (ram[0x16E21] & 0x7F) in (0x38, 0x39, 0x3A) and (ram[0x17121] & 0x7F) == 0x3B):
        # The solo pursuit reuses the body, shadow and three-row bar. The
        # displayed count varies throughout the fight; it is not a cue.
        name = "徐晃"
        origins = (0x905A2C if active == 2 else 0x90592C,)
    elif ((chapter, ram[0x13AD0]) == (5, 4) and total == 2 and active in (1, 2)
          and (late_wei or struct.unpack_from(">H", ram, 0x13DC8)[0] in (7, 8, 9)
               or (struct.unpack_from(">H", ram, 0x13DC8)[0] in (10, 11, 12)
                   and _solo_first_seat(ram)
                   and ((ram[0x17100] == 1 and not ram[0x11250])
                        or (ram[0x17100] == 2 and not hp and ram[0x11250] == 2
                            and ram[0x1141A] == 3))))
          and (ram[0x16E21] & 0x7F) in (0x23, 0x24) and (ram[0x17121] & 0x7F) == 0x24):
        name = "程昱"
        origins = (0x905A2C if active == 2 else 0x90592C,)
    elif ((chapter, ram[0x13AD0]) == (5, 5) and total == 2 and active in (1, 2)
          and struct.unpack_from(">H", ram, 0x13DC8)[0] in (4, 5)
          and (ram[0x16E21] & 0x7F) in (0x30, 0x31) and (ram[0x17121] & 0x7F) == 0x32):
        name = "张辽"
        origins = (0x905A2C if active == 2 else 0x90592C,)
    elif ((chapter, ram[0x13AD0]) == (5, 7) and total == 3 and active in (1, 2, 3)
          and struct.unpack_from(">H", ram, 0x13DC8)[0] in (3, 4, 5, 6)
          and (ram[0x16E21] & 0x7F) in (0x2B, 0x2C, 0x2D) and (ram[0x17121] & 0x7F) == 0x2E):
        name = "许褚"
        origins = (0x905A2C if active == 2 else 0x90592C,)
    elif ((chapter, ram[0x13AD0]) == (5, 8) and total == 2 and active in (1, 2)
          and (late_wei or struct.unpack_from(">H", ram, 0x13DC8)[0] in (7, 8, 9)
               or (struct.unpack_from(">H", ram, 0x13DC8)[0] in (5, 6) and _solo_first_seat(ram)))
          and (ram[0x16E21] & 0x7F) in (0x26, 0x27, 0x28) and (ram[0x17121] & 0x7F) == 0x28):
        name = "夏侯渊"
        origins = (0x905A2C if active == 2 else 0x90592C,)
    elif ((chapter, ram[0x13AD0]) == (6, 0) and total == 2 and active in (1, 2)
          and _meng_you_pose(ram, active)):
        # The combat role distinguishes mounted (42) from dismounted (45).
        name = "孟优"
        origins = (0x905A2C if active == 2 else 0x90592C,)
    elif ((chapter, ram[0x13AD0]) == (6, 1) and total == 3 and active in (1, 2, 3)
          and struct.unpack_from(">H", ram, 0x13DC8)[0] in (6, 7, 8) and not ram[0x11250]
          and (ram[0x16E21] & 0x7F) in (0x43, 0x44) and (ram[0x17121] & 0x7F) == 0x44):
        name = "沙摩柯"
        origins = (0x905A2C if active == 2 else 0x90592C,)
    elif ((chapter, ram[0x13AD0]) == (6, 2) and total == 2 and active in (1, 2)
          and (struct.unpack_from(">H", ram, 0x13DC8)[0] in (6, 7)
               or ((struct.unpack_from(">H", ram, 0x13DC8)[0] in (5, 8)
                    # A slow approach can leave the first 352-pixel strip
                    # visible in section 9. Require the live countdown as
                    # well as the same solo body, shadow and bar geometry.
                    or (struct.unpack_from(">H", ram, 0x13DC8)[0] == 9
                        and active == 2 and not ram[0x1141A] and ram[0x13B17] == 100
                        and 1 < ram[0x13B16] <= 100)
                    # Solo, late in the fight. The same crane, shadow and
                    # last strip can persist into both following sections.
                    or (struct.unpack_from(">H", ram, 0x13DC8)[0] in (9, 10)
                        and active == 1 and not ram[0x1141A])
                    or (struct.unpack_from(">H", ram, 0x13DC8)[0] == 4 and not ram[0x1141A]))
                   and not ram[0x11250] and _solo_first_seat(ram)))
          and (ram[0x16E85] & 0x7F) in (0x44, 0x45) and (ram[0x1712B] & 0x7F) == 0x45):
        # The bucket soldier can still occupy the first actor slot.
        name = "左慈"
        origins = (0x905A2C if active == 2 else 0x90592C,)
    elif (chapter == 6 and ram[0x13AD0] in (5, 8) and total == 4
          and active in (1, 2, 3, 4) and ram[0x17100] == 1 and not ram[0x11250]):
        # Four strips on both paths. The actor/shadow pair moves to another
        # draw slot when the medallion replaces the two last bosses.
        section = struct.unpack_from(">H", ram, 0x13DC8)[0]
        if ram[0x13AD0] == 5 and section in (11, 12, 13, 14):
            name, sprite, shadow = "吕布", 0x16E85, 0x1712B
        elif ram[0x13AD0] == 8 and section in (8, 9, 10, 11):
            name, sprite, shadow = "真吕布", 0x16F4D, 0x1713F
        else:
            return None
        if (ram[sprite] & 0x7F) not in range(0x3B, 0x3F) or ram[shadow] & 0x7F != 0x3E:
            return None
        origins = (0x905A2C if active in (2, 4) else 0x90592C,)
    elif ((chapter, ram[0x13AD0]) == (6, 8) and total == 2 and active in (1, 2)
          and _final_sun(ram)):
        # The normal ending puts Sun Quan below Cao Cao. Only the lower
        # panel remains after Cao Cao exits in section 11.
        name = "孙权"
        origins = (0x905A2C if active == 2 else 0x90592C,)
    else:
        return None
    part = hp - (active - 1) * 352
    if hp > capacity or not any(_bar(ram, 0x11088, 0x11084, o, 352) == part for o in origins):
        return None
    return {"name": name, "hp_pixels": hp, "hp_width": capacity, "slot": None}


# These Huarong poses share their high byte with the shadow. Do not use the
# whole sprite family as proof of Cao Cao, especially when the woodman exits.
_HUARONG_CAO_POSES = frozenset((0x21087A, 0x210E4F, 0x211124, 0x2112A2, 0x2112F6))


def _observed_boss_panel(ram, chapter, phase):
    """Extra solo HUD evidence. Do not promote it to an attack target."""
    if ((chapter, phase) not in ((3, 1), (3, 2), (4, 10), (5, 0), (5, 4))
            or not _solo_first_seat(ram)):
        return None
    section = struct.unpack_from(">H", ram, 0x13DC8)[0]
    lower = struct.unpack_from(">BBH", ram, 0x1124C)
    if chapter == 4:
        # The ship's later waves can begin before Gan Ning is defeated.
        # Only the visibly measured row is reported. It can lag the fight.
        _, active, hp = lower
        width = hp - (active - 1) * 352
        origin = 0x905A2C if active == 2 else 0x90592C
        if ((section, active, ram[0x17100]) in ((5, 2, 1), (6, 1, 2))
                and lower[0] == 2 and 0 < width <= 352 and ram[0x11082] == 2
                and not ram[0x11250] and not ram[0x1141A]
                and not struct.unpack_from(">H", ram, 0x1141C)[0]
                and (ram[0x16E21] & 0x7F) in (0x32, 0x33, 0x34)
                and (ram[0x17121] & 0x7F) == 0x34
                and _bar(ram, 0x11088, 0x11084, origin, 352) == width):
            return dict(name="甘宁", panel="lower", hp_pixels=hp, hp_width=704, slot=None)
        return None
    if ram[0x17100] != 1:
        return None
    if (chapter, phase) == (3, 1):
        # The bridge can still show Zhang He on his last row after the
        # next wave. The retired upper row can retain its layer counters.
        hp = lower[2]
        if (section == 8 and lower[:2] == (2, 1) and 0 < hp <= 352
                and ram[0x11082] == 2 and not ram[0x11250]
                and not struct.unpack_from(">H", ram, 0x1141C)[0]
                and (ram[0x16E21] & 0x7F) in (0x2E, 0x2F) and (ram[0x17121] & 0x7F) == 0x30
                and _bar(ram, 0x11088, 0x11084, 0x90592C, 352) == hp):
            return dict(name="张郃", panel="lower", hp_pixels=hp, hp_width=704, slot=None)
        return None
    if chapter == 3:
        # Jiangxia. Sima Yi can throw from off screen while a soldier is
        # still visible. Only the first bar was observed, and it can lag.
        hp = lower[2]
        if (section in (2, 3) and lower[:2] == (2, 2) and 352 < hp <= 704
                and ram[0x11082] == 2 and not ram[0x11250] and not ram[0x1141A]
                and ram[0x16E21] & 0x7F in (0x21, 0x22) and ram[0x17121] & 0x7F == 0x23
                and _bar(ram, 0x11088, 0x11084, 0x905A2C, 352) == hp - 352):
            return dict(name="司马懿", panel="lower", hp_pixels=hp, hp_width=704, slot=None)
        return None
    if phase == 0:
        # After pursuit Xu Huang can regain the third row. Its displayed
        # value trails the body during hit stop. Never infer real HP here.
        hp = lower[2]
        if (section == 2 and lower[:2] == (3, 3) and 704 < hp <= 1056
                and ram[0x11082] == 2 and not ram[0x11250] and not ram[0x1141A]
                and (ram[0x16E21] & 0x7F) in (0x38, 0x39, 0x3A)
                and (ram[0x17121] & 0x7F) == 0x3B
                and _bar(ram, 0x11088, 0x11084, 0x90592C, 352) == hp - 704):
            return dict(name="徐晃", panel="lower", hp_pixels=hp, hp_width=1056, slot=None)
        return None
    if section == 14:
        # Cheng Yu can still be alive when the next wave arrives.
        hp = lower[2]
        if (lower[:2] == (2, 1) and 0 < hp <= 352 and ram[0x11082] == 2
                and not ram[0x11250] and not ram[0x1141A]
                and (ram[0x16E21] & 0x7F) in (0x23, 0x24) and ram[0x17121] & 0x7F == 0x24
                and _bar(ram, 0x11088, 0x11084, 0x90592C, 352) == hp):
            return dict(name="程昱", panel="lower", hp_pixels=hp, hp_width=704, slot=None)
        return None
    if section not in (15, 16) or lower != (2, 1, 0) or ram[0x11082] or ram[0x11250] != 2:
        return None
    # Section 15, row 1 already has an independently tested combat route.
    total, active, hp = struct.unpack_from(">BBH", ram, 0x1141A)
    pose = int.from_bytes(ram[0x16E85:0x16E88], "big") & 0x7FFFFF
    width = hp - (active - 1) * 352
    origin = 0x90582C if active == 2 else 0x90572C
    if (total == 3 and (section, active) in ((15, 3), (15, 2), (16, 2), (16, 1))
            and 0 < width <= 352 and (pose >> 16 in (0x1F, 0x20) or pose in _HUARONG_CAO_POSES)
            and ram[0x1712B] & 0x7F == 0x21 and _bar(ram, 0x11256, 0x11252, origin, 352) == width):
        return dict(name="曹操", panel="upper", hp_pixels=hp, hp_width=1056, slot=None)
    return None


def _second_boss(ram, chapter, phase):
    """Recognize upper panels at the well, Huarong, and the normal final battle."""
    section = struct.unpack_from(">H", ram, 0x13DC8)[0]
    if (chapter, phase) == (6, 8):
        total, active, hp = struct.unpack_from(">BBH", ram, 0x1141A)
        # The two paths can leave different survivors. The upper panel stays
        # live after the lower one disappears on the rear-gate Wu route.
        dual = (_solo_final_pair(ram, section)
                or (section in (8, 9, 10, 15, 16, 17) and ram[0x17100] == 2 and ram[0x11082] == 2))
        # A solo Wei run can retire Sun Quan earlier. Require his spent
        # two-row panel as well as the single remaining upper bar.
        retired = (section in (8, 9) and _solo_first_seat(ram)
                   and struct.unpack_from(">BBH", ram, 0x1124C) == (2, 1, 0))
        solo = ((section in (10, 17) or retired) and ram[0x17100] == 1
                and not ram[0x11082] and active == 1)
        if (not (dual or solo) or ram[0x11250] != 2
                or total != 2 or active not in (1, 2)
                or (ram[0x16EE9] & 0x7F) not in (0x1F, 0x20, 0x21)
                or (ram[0x17135] & 0x7F) != 0x21):
            return None
        origin = 0x90582C if active == 2 else 0x90572C
        if _bar(ram, 0x11256, 0x11252, origin, 352) != hp - (active-1)*352:
            return None
        return {"name": "曹操", "hp_pixels": hp, "hp_width": 704, "slot": None}
    if (chapter, phase) == (5, 4):
        total, active, hp = struct.unpack_from(">BBH", ram, 0x1141A)
        # The next reinforcement wave can arrive with Cao Cao still on his
        # last row. Require the retired two-row bar of Cheng Yu as well.
        last_wave = (section == 15 and active == 1 and 0 < hp <= 352
                     and struct.unpack_from(">BBH", ram, 0x1124C) == (2, 1, 0))
        late = ((section in (13, 14) or last_wave) and _solo_first_seat(ram) and not ram[0x11082]
                and ram[0x17100] == 1)
        pose = int.from_bytes(ram[0x16E85:0x16E88], "big") & 0x7FFFFF
        if ((section not in (9, 10, 11, 12) and not late) or ram[0x11250] != 2
                or ram[0x17100] != (2 if ram[0x11082] == 2 else 1)
                or total != 3 or active not in (1, 2, 3)
                or (pose >> 16 not in (0x1F, 0x20)
                    and not (pose in _HUARONG_CAO_POSES and _solo_first_seat(ram)))
                or (ram[0x1712B] & 0x7F) != 0x21):
            return None
        origin = 0x90582C if active == 2 else 0x90572C
        if _bar(ram, 0x11256, 0x11252, origin, 352) != hp - (active-1)*352:
            return None
        return {"name": "曹操", "hp_pixels": hp, "hp_width": 1056, "slot": None}
    # After Zhang He withdraws, Meng Huo retains the upper bar and second slot.
    alone = section in (7, 8) and ram[0x11082] == 0 and ram[0x17100] == 1
    if ((chapter, phase) != (3, 1) or section not in (5, 6, 7, 8)
            or (ram[0x17100] != 2 and not alone) or ram[0x11250] != 2):
        return None
    total, active, hp = struct.unpack_from(">BBH", ram, 0x1141A)
    if (total, active) != (1, 1) or _bar(ram, 0x11256, 0x11252, 0x90572C, 352) != hp:
        return None
    return {"name": "孟获", "hp_pixels": hp, "hp_width": 352, "slot": None}


def _draw_lanes(ram):
    """Map a drawing descriptor to its sole active ground depth, not the sprite's top."""
    result = {}
    for offset in range(0xF902, 0x10000, 16):
        flags, depth, address = struct.unpack_from(">HhI", ram, offset)
        if 0x0201 <= flags <= 0x020A and 0x815000 <= address < 0x818000:
            rel = address - 0x800000
            result[rel] = depth if rel not in result else None
    return result


def _fire_sites(ram, rows, lanes, queue, cx, cy):
    """A site keeps its world anchor as the small marker changes to a large flame."""
    sites = {}
    # Fire markers may occupy four consecutive descriptors or alternate
    # entries starting at 0x17C6C (the lower one is then at 0x17CA8).
    for pos in range(0x17C58, 0x17CB2, 10):
        idx = queue.get(ram[pos:pos+10])
        depth = lanes.get(pos)
        if idx is None or depth is None:
            continue
        x, y, width, height, palette, _, shape = rows[idx]
        if (palette, shape, width, height) == (21, 0x73DFFA, 32, 22):
            dx, dy, burning = 16, 17, False
        elif (palette, width, height) == (19, 208, 80) and shape in FIRE_SHAPES:
            dx, dy, burning = 107, 69, True
        else:
            continue
        point = FIRE_POINTS.get((x + cx + dx, depth))
        if point is None or y + cy + dy != depth:
            continue
        on_screen = 0 <= x + dx < 448 and 0 <= y + dy < 224
        row = {"point": point, "burning": burning, "sprite_index": idx,
               "world_x": x + cx + dx, "world_y": depth, "position_valid": on_screen,
               "center_x": x + dx if on_screen else None, "lane_y": y + dy if on_screen else None}
        sites[point] = row if point not in sites else None
    return [sites[k] for k in FIRE_POINTS.values() if sites.get(k)]


def _marker(idx, wx, wy, cx, cy):
    valid = 0 <= wx-cx < 448 and 0 <= wy-cy < 224
    return {"sprite_index": idx, "world_x": wx, "world_y": wy, "position_valid": valid,
            "center_x": wx-cx if valid else None, "lane_y": wy-cy if valid else None}


def _fan_chests(ram, rows, lanes, queue, cx, cy):
    """Ignore boxes in transit. Differentiate the stationary and hanging wood."""
    result = []
    for pos in range(0x17C58, 0x17CEE, 10):
        idx = queue.get(ram[pos:pos+10])
        depth = lanes.get(pos)
        if idx is None or depth is None:
            continue
        x, y, w, h, pal, flip, shape = rows[idx]
        wx = x + cx + w//2
        if pal != 8 or flip:
            continue
        if (shape, w, h) == (0x77A066, 64, 29) and y + cy + 20 == depth:
            source = {(0x17C6C, 150, 178): "first", (0x17C6C, 390, 186): "upper_right",
                      (0x17CC6, 104, 231): "lower_left", (0x17C6C, 143, 205): "third",
                      (0x17CC6, 390, 186): "upper_right", (0x17CE4, 104, 231): "lower_left",
                      (0x17C6C, 257, 201): "center"}.get((pos, wx, depth))
            if not source:
                continue
            style = "iron"
        elif (shape, w, h) == (0x779F93, 48, 25) and y + cy + 17 == depth:
            source = "fixed" if pos in (0x17C58, 0x17C62) else "hanging"
            if source == "fixed" and (wx, depth) not in ((124, 165), (400, 165)):
                continue
            style = "wood"
        else:
            continue
        result.append(dict(_marker(idx, wx, depth, cx, cy), style=style, source=source))
    return result


def _fire_cave(rows, phase, section, cx, cy):
    """Recognize the two masks in world coordinates. Never infer a missing flash."""
    outside = (phase, section) == (1, 4)
    if not outside and (phase != 6 or section not in (4, 5)):
        return None
    centers, top, color = ((97, 216), 51, 21) if outside else ((495, 695), 48, 19)
    found, boxes = {}, []
    for x, y, width, height, palette, flip, shape in rows:
        if flip:
            continue
        if (not outside and section == 5 and (shape, width, height, palette) == (0x77A066, 64, 29, 8)
                and x + cx == 563 and -height < y < 224):
            boxes.append((x + width // 2, y))
        if (shape not in (0x799E4A, 0x799F2E) or (width, height, palette) != (64, 56, color)
                or y + cy != top):
            continue
        key = x + cx + 32
        if key in centers:
            if key in found:
                return None
            found[key] = shape
    if len(found) != 2 or len(boxes) > 1:
        return None
    lit = [side for key, side in zip(centers, ("left", "right")) if found[key] == 0x799F2E]
    if len(lit) > 1 or (lit and not outside):
        return None
    return {"area": "entrance" if outside else "chamber",
            "mask_x": [v - cx for v in centers], "flash": lit[0] if lit else None,
            "iron_box": list(boxes[0]) if boxes else None}


def cave_flashes(samples):
    """Read a continuous run starting before the first light. Stop after a full triplet."""
    sequence = []
    previous = None
    armed = False
    for frame, state in samples:
        scene = state.get("fire_cave")
        if (not scene or scene["area"] != "entrance" or state.get("transition")
                or (previous is not None and frame != previous + 1)):
            return None
        previous = frame
        light = scene["flash"]
        if light is None:
            armed = True
        elif armed:
            sequence.append(light)
            armed = False
            if len(sequence) == 3:
                return tuple(sequence)
        elif not sequence or light != sequence[-1]:
            return None
    return None


def _chests(ram, rows, lanes, queue, cx, cy, room):
    """Closed chests. In the well, separate fixed and drifting chests."""
    if room == (2, 7) and _solo_first_seat(ram):
        # Upper Baihe bandit room. A hit can move the lid a pixel before
        # it opens. The open lid (0x77A0DE) is not a second target.
        pos = 0x17C76
        i = queue.get(ram[pos:pos+10])
        if i is not None and lanes.get(pos) == 204:
            x, _, w, h, pal, _, shape = rows[i]
            wx = x + cx + w//2
            if (w, h, pal, shape) == (64, 29, 8, 0x77A066) and 438 <= wx <= 439:
                return [dict(_marker(i, wx, 204, cx, cy), style="iron", source="baihe_bow")]
        return []
    if room == (7, 8):
        wave = struct.unpack_from(">H", ram, 0x13DC8)[0]
        if wave == 5 or (wave == 4 and (_solo_first_seat(ram) or _river_pair(ram))):
            return _fan_chests(ram, rows, lanes, queue, cx, cy)
    layout = CHEST_LAYOUTS.get(room)
    if not layout:
        return []
    result = []
    for pos in range(0x17C58, 0x17CB2, 10):
        idx = queue.get(ram[pos:pos+10])
        depth = lanes.get(pos)
        if idx is None or depth is None:
            continue
        x, _, width, height, palette, _, shape = rows[idx]
        wx = x + cx + width // 2
        kind = CHEST_SHAPES.get((shape, width, height))
        if palette != 8 or kind is None:
            continue
        # Drift lanes vary by attempt. Match the slot, not one sampled Y value.
        origin = WELL_BOXES.get(pos) if room == (3, 5) and kind == "wood" else None
        floating = origin is not None and 120 < depth < 256
        if room == (3, 5) and (not origin or (not floating and origin != "gate")):
            continue
        # In solo Changban a kick can push the still-closed spear chest
        # past x=720. Only follow its original queue slot and depth.
        displaced = (room == (3, 6) and pos == 0x17C62 and kind == "wood"
                     and depth == 220 and 720 < wx <= 800 and _solo_first_seat(ram))
        if not floating and not displaced and layout.get((wx, depth)) != kind:
            continue
        entry = dict(_marker(idx, wx, depth, cx, cy), style=kind)
        if displaced:
            entry["source"] = "refuge_spear"
        if room == (3, 5):
            entry.update(floating=floating, source=origin)
        result.append(entry)
    return result


def _well(ram, rows, lanes, queue, cx, cy, phase):
    """Return only matched markers. An absent water sprite does not prove success."""
    points = {}
    for pos, depth in lanes.items():
        if not 0x17560 <= pos <= 0x17C62 or depth is None:
            continue
        idx = queue.get(ram[pos:pos+10])
        if idx is None:
            continue
        x, y, w, h, pal, _, shape = rows[idx]
        wx = x + cx + w//2
        key = (wx, depth, pal, w, h)
        name = None
        if phase == 1:
            if key == (1962, 180, 21, 128, 72) and shape == 0x74B1B1:
                name = "rim"
            elif key == (1812, 185, 6, 64, 20) and shape in (0x587AF1, 0x587B45):
                name = "adou"
            elif key == (1961, 30171, 7, 48, 49) and shape == 0x56819A:
                # This is a blinking UI arrow. Its sort depth is not a lane.
                points["entry_arrow"] = {"sprite_index": idx}
            elif (depth, pal, w, h, shape) == (15000, 7, 32, 12, 0x6983AC) and 0 <= x < 448:
                points["adou_notice"] = {"sprite_index": idx}
        elif phase == 5:
            if key == (749, 145, 21, 176, 156) and shape == 0x7B71C7:
                # Camera Y can change during the lift. The gate's depth stays fixed.
                raised = -(y + cy)
                if 0 <= raised <= 86:
                    stage = {0: "closed", 86: "raised"}.get(raised, "partial")
                    points["gate"] = dict(_marker(idx, wx, depth, cx, cy),
                                          raised_pixels=raised, stage=stage)
            elif ((depth, pal, w, h) == (143, 19, 112, 80)
                  and shape in (0x7B5FDF, 0x7B6213, 0x7B6447, 0x7B667B)):
                name = {360: "left_outlet", 936: "right_outlet"}.get(wx)
        if name:
            points[name] = _marker(idx, wx, depth, cx, cy)
    return points


def _road_carts(ram, rows, queue, lanes, cy):
    """Show visible sprite extent, not the collision box or a safe movement command."""
    result = []
    for pos in range(0x17C58, 0x17C80, 10):
        idx = queue.get(ram[pos:pos+10])
        depth = lanes.get(pos)
        if idx is None or depth is None:
            continue
        x, y, width, height, pal, flip, shape = rows[idx]
        line = depth - cy
        if ((pal, flip) == (8, 1) and x < 448 and x+width > 0 and y < 224 and y+height > 0
                and (shape, width, height, y+height-line) in ROAD_RAMS):
            valid = 0 <= line < 224
            result.append({"sprite_index": idx, "xywh": [x, y, width, height],
                           "world_y": depth, "lane_y": line if valid else None,
                           "position_valid": valid})
    return result


def _refuge_cart(ram, rows, queue, lanes, cx, cy):
    pos = 0x17C58
    idx = queue.get(ram[pos:pos+10])
    if idx is None or lanes.get(pos) != 180:
        return None
    x, _, width, height, palette, flip, shape = rows[idx]
    world_x = cx + x + width//2
    stage = REFUGE_CART.get((shape, width, height, world_x))
    if not stage or palette != 21 or flip:
        return None
    return dict(_marker(idx, world_x, 180, cx, cy), stage=stage)


def _dam(ram, rows, queue, lanes, cx, cy):
    """The gate changes graphic and width when the flood starts."""
    pos = 0x17C58
    idx = queue.get(ram[pos:pos + 10])
    if idx is None or lanes.get(pos) != 134:
        return None
    x, y, width, height, palette, flip, shape = rows[idx]
    stages = {0x745055: 0, 0x745FF9: 1, 0x746F9D: 2, 0x747F41: 3}
    stage = stages.get(shape)
    if (stage is None or palette != 20 or flip or y + cy != 17 or
            abs(x + cx - 1283) > 2 or
            (width, height) != ((240, 192) if stage == 3 else (320, 200))):
        return None
    # Three unrelated HUD colors gain the same blue component during the flash.
    blue = {ram[p + 1] & 31 for p in (0xBE18, 0xBE1C, 0xBEA4)}
    return {"stage": stage, "sprite_index": idx, "shape": shape,
            "xywh": [x, y, width, height], "flash_level": blue.pop() if len(blue) == 1 else None}


def _deck(ram, rows, queue, lanes, cx, cy):
    idx = queue.get(ram[0x17C58:0x17C62])
    if idx is None or lanes.get(0x17C58) != 175:
        return None
    x, y, w, h, pal, flip, shape = rows[idx]
    stages = {(0x7767A4, 48, 12, 166): "flat", (0x77683F, 32, 28, 150): "raised"}
    stage = stages.get((shape, w, h, y + cy))
    if stage is None or x + cx != 880 or pal != 19 or flip:
        return None
    ring = _marker(idx, x + cx + w//2, 175, cx, cy)
    ring.update(stage=stage, xywh=[x, y, w, h])
    return {"area": "deck", "ring": ring}


def _wu_ship(ram, rows, queue, lanes, phase, section, cx, cy):
    """Wu numbers the covered lamp first. Only lamps 2–5 have these active bits."""
    if (phase, section) == (3, 2):
        return _deck(ram, rows, queue, lanes, cx, cy)
    if phase != 5 or not (section in (2, 3) or (section in (1, 4) and _solo_first_seat(ram))):
        return None
    bits = {}
    for index in range(4):
        wx, wy, active = struct.unpack_from(">HHB", ram, 0x15342 + 0x20*index)
        if (wx, wy) != (319 + 256*index, 142) or active not in (0, 1):
            return None
        bits[index + 2] = active
    if ram[0x15532] != sum(bits.values()):
        return None
    seen, blast = {}, False
    numbers = {31: 1, 255: 2, 511: 3, 767: 4, 1023: 5, 1279: 6}
    for pos, depth in lanes.items():
        # A late duo blast in section 3 uses 0x175EC. These extra slots
        # can confirm the exact door sprite and depth, never a lamp.
        blast_only = ((pos in (0x175EC, 0x1761E) and section == 3) or
                      (pos == 0x175D8 and section == 4 and _solo_first_seat(ram)))
        if not (0x17C58 <= pos < 0x17CB2 or 0x17560 <= pos < 0x175C4 or blast_only):
            continue
        idx = queue.get(ram[pos:pos+10])
        if idx is None:
            continue
        x, y, w, h, pal, flip, shape = rows[idx]
        if pal != 19 or flip or not (x < 448 and x+w > 0):
            continue
        if (x+cx, y+cy, w, h, shape, depth) == (1335, 110, 192, 50, 0x79E39E, -20000):
            blast = True
        if blast_only:
            continue
        number = numbers.get(x+cx)
        if (not number or (y+cy, w, h, depth) != (56, 128, 86, 142)
                or shape not in (0x79BB53, 0x79BE07, 0x79C0BB, 0x79C36F)):
            continue
        seen[number] = dict(number=number, sprite_index=idx, xywh=[x, y, w, h])
    if not seen and not blast:
        return None
    return {"area": "cabin", "hit": [k for k, v in bits.items() if not v],
            "visible": [seen[n] for n in sorted(seen)], "blast": blast}


def _wei_ship(ram, rows, queue, lanes, phase, section, cx, cy):
    """Chapter 4. Deck ring or the cabin's bare candles. Verify both world and draw data."""
    if (phase, section) == (11, 2):
        return _deck(ram, rows, queue, lanes, cx, cy)
    # Fast clears can advance to section 4 while both candles and the
    # hatch are still on screen. Keep the same world and draw checks.
    if phase not in (13, 16) or section not in (2, 3, 4):
        return None
    # Only 1, 2, 3 and 5 are represented in this group. A hit on 4 can give no score.
    bits = {}
    for i, number in enumerate((1, 2, 3, 5)):
        wx, wy, active = struct.unpack_from(">HHB", ram, 0x15342 + 0x20*i)
        if (wx, wy) != (63 + 256*number, 142) or active not in (0, 1):
            return None
        bits[number] = active
    if ram[0x15532] != sum(bits.values()):
        return None
    seen = {}
    for pos in range(0x17C58, 0x17C8A, 10):
        idx = queue.get(ram[pos:pos+10])
        if idx is None:
            continue
        x, y, w, h, pal, flip, shape = rows[idx]
        if pal != 19 or flip or w != 112:
            continue
        if (shape, h, x + cx, y + cy, lanes.get(pos)) == (0x79CD72, 73, 1027, 70, 0):
            number, tilted = 4, True
        elif (shape in (0x79C623, 0x79C7FC, 0x79C9CE, 0x79CBA0)
              and h in (66, 67) and y + cy + h == 142 and lanes.get(pos) == 142):
            number = (x + cx)//256
            if number not in range(1, 6) or not 13 <= x + cx - number*256 <= 15:
                continue
            tilted = False
        else:
            continue
        # Sprite bounds are visual cues. Avoid treating the midpoint as a hit box.
        if not (x < 448 and x+w > 0):
            continue
        seen[number] = dict(number=number, sprite_index=idx, xywh=[x, y, w, h], tilted=tilted)
    if not seen:
        return None
    return {"area": "cabin", "hit": [i for i in bits if bits[i] == 0],
            "visible": [seen[i] for i in sorted(seen)],
            "fourth_tilted": seen.get(4, {}).get("tilted")}


def _prompt(ram, rows, queue, lanes, chapter, phase, boss):
    """Detect the dialogue frame and visually distinct A/B rows and vote icons."""
    panel = a = b = False
    marks = {"A": 0, "B": 0}
    for pos, depth in lanes.items():
        if not (0x17C58 <= pos < 0x17D20 and depth in (30071, 30072)):
            continue
        idx = queue.get(ram[pos:pos + 10])
        if idx is None:
            continue
        x, y, width, height, pal, _, shape = rows[idx]
        if (pal, shape, width, height) == (6, 0x68902C, 352, 93):
            panel = True
        elif x == 112 and pal == 4 and width == 32:
            a |= y in (105, 106) and shape in (0x68982E, 0x68984E)
            b |= y in (121, 122) and shape in (0x68986C, 0x68988C)
        elif (pal, shape, width, height) == (4, 0x6898E8, 16, 15):
            if x in (48, 64, 80, 96) and y in (105, 121):
                marks["A" if y == 105 else "B"] += 1
    if not panel:
        return None, None
    if not (a and b):
        return "dialogue", None
    kind = "choice"
    if chapter == 1 and boss:
        kind = "surrender"
    elif (chapter, phase) == (2, 1):
        kind = "river_route"
    return kind, marks


def _hit_lanes(ram, rows, queue, lanes, players, cy, labels):
    """The label retains its launch lane while the player can move away."""
    if not labels:
        return []
    depths = {}
    for pos, depth in lanes.items():
        if not 0x17560 <= pos < 0x17880 or depth is None:
            continue
        idx = queue.get(ram[pos:pos+10])
        if idx is None:
            continue
        x, y, _, _, palette, _, shape = rows[idx]
        if palette == 8 and 0x567D72 <= shape <= 0x567E08:
            key = (x-12, y-2) if shape == 0x567E08 else (x, y)
            depths.setdefault(key, []).append(depth)
    result = []
    for label in labels:
        x, y = label["xy"]
        digits = len(str(label["value"]))
        group = [d for j in range(digits) for d in depths.get((x+12*j, y), [])]
        lane = seat = None
        if len(group) == digits + 1 and len(set(group)) == 1:
            twice = group[0] - label["value"] - 2
            if not twice % 2 and 0 <= twice // 2 - cy < 224:
                lane = twice // 2
                matches = [k for k, p in players.items() if p["lane_y"] == lane - cy]
                if len(matches) == 1 and all(p["position_valid"] for p in players.values()):
                    seat = matches[0]
        result.append({"world_y": lane, "seat_candidate": seat})
    return result


def _timer_hint(ram, players, transition):
    """Countdown display units, not wall time. Scene changes may jump ahead."""
    ticks, limit = ram[0x13B16:0x13B18]
    # Oil River uses a 50-unit counter, distinct from the bridge and tomb.
    raft = limit == 51 and ram[0x13AD0:0x13AD2] == b"\x04\x06"
    # Snakes and bears share a countdown. The cave hides TIME until 10.
    # The same limit can linger on either side of the entrance and exit.
    cave = limit == 71 and ram[0x13AD0:0x13AD2] == b"\x06\x05"
    # The Wu ship's tiger room also starts at 50. The same bytes can
    # survive leaving through the upper-left opening, back to phase 5.
    hold = False
    if limit == 51 and ram[0x13AD0:0x13AD2] == b"\x12\x04":
        section = struct.unpack_from(">H", ram, 0x13DC8)[0]
        # Single-player Zhuge Liang sees both waves in section 2.
        # The clock shortens abruptly once the last lids are broken.
        solo = set(players) == {1} and _solo_first_seat(ram)
        early = section == 2 and ram[0x13DD4:0x13DD7] in (bytes((2, 0, 5)), bytes((2, 0, 14)))
        hold = section in (3, 4) or (solo and (section == 5 or early))
    if transition or (limit not in (31, 100) and not (raft or cave or hold)) or ticks > limit:
        return None
    if not any(p["position_valid"] for p in players.values()):
        return None
    return max(0, ticks-1)


def _horse_race(ram, rows, transition):
    """Chapter 4 is already signalled during the preceding two-seat bonus stage."""
    sky = {(r[0], r[1], r[-1]) for r in rows if r[2:6] == [256, 98, 21, 0] and -98 < r[1] < 0}
    if not any(shape == 0x6F84A5 and ((x+256, y, 0x6F8AC9) in sky or
                                      (x-256, y, 0x6F8AC9) in sky) for x, y, shape in sky):
        return None
    race = {"stage": "interlude", "time": None, "score": None, "meters": {}, "bonuses": {}}
    if transition == "scoreboard":
        race["stage"] = "results"
        # Match the rolling numeral sprites against the counter, not a presumed payout.
        for seat in (1, 2):
            value = struct.unpack_from(">I", ram, 0x1FD84 + 4*(seat-1))[0]
            text = str(value)
            if len(text) > 9:
                continue
            end = 204 + (seat-1)*224
            actual = [r for r in rows if end-96 <= r[0] <= end and r[1:6] == [88, 16, 16, 17, 0]]
            expect = [[end - 12*j, 88, 16, 16, 17, 0, 0x568FFF + 20*int(c)]
                      for j, c in enumerate(reversed(text))]
            if sorted(actual) == sorted(expect):
                race["bonuses"][seat] = value
        return race
    for seat in (1, 2):
        x = 168 + (seat-1)*240
        icons = [r[-1] for r in rows if r[:6] == [x, 9, 16, 8, 5, 0]]
        if len(icons) == 1 and icons[0] in HUD_DIGITS:
            race["meters"][seat] = HUD_DIGITS[icons[0]]
    if len(race["meters"]) != 2:
        return race
    # Temporary mirrors are overwritten during the finish, even while the same
    # background is visible. Reject stale readings unless all four copies agree.
    timers = {struct.unpack_from(">H", ram, pos)[0] for pos in (0x1FE6E, 0x1FF0A, 0x1FF4A, 0x1FF8E)}
    scores = {struct.unpack_from(">I", ram, pos)[0] for pos in (0x1FE70, 0x1FEC0, 0x1FEF0, 0x1FF4C)}
    if len(timers) == len(scores) == 1:
        time, score = timers.pop(), scores.pop()
        if 0 < time <= 16 and 0 < score <= 100_000_000:
            race.update(stage="running", time=time, score=score)
    return race


def _transition(rows):
    if len(rows) == 1 and rows[0][:6] == [0, 0, 448, 224, 5, 0]:
        if rows[0][-1] in (0x6D11AC, 0x6D2A30, 0x6D42B4):
            return "chapter_intro"
    if len(rows) == 2 and rows == [[162, 62, 144, 31, 3, 0, 0x6DADE7],
                                  [130, 105, 192, 26, 3, 0, 0x6DC011]]:
        return "chapter_intro"
    panels = [r[0] for r in rows if r[1:] == [0, 112, 84, 29, 0, 0x68C403]]
    if 0 in panels and 224 in panels:
        return "scoreboard"
    return None


def _overlapping_weapons(ram, rows, players, queue, lanes, cy):
    """C opening only. Two identical drawings are a hint to check, never two inventory grants."""
    if set(players) != {1, 2}:
        return []
    a, b = (players[s].get("character_id") for s in (1, 2))
    if a is None or b is None or not (0 <= a < 9 and b == a+9):
        return []
    found = {}
    for pos in range(0x175CE, 0x17601, 10):
        key = ram[pos:pos+10]
        if key in queue and queue[key] is None and lanes.get(pos) is not None:
            found.setdefault(key, []).append(lanes[pos])
    result = []
    for key, depths in found.items():
        if len(depths) != 2 or depths[0] != depths[1]:
            continue
        copies = [row for i, row in enumerate(rows) if ram[10*i:10*i+10] == key]
        if len(copies) != 2:
            continue
        x, y, w, h, pal, flip, shape = copies[0]
        code = BAG_DROPS.get((pal, shape, w, h))
        if code not in _WEAPON_IDS and code not in ("0x0243", "0x024C", "0x024D"):
            continue
        cx, lane = x + w//2, depths[0] - cy
        if not flip and 0 <= cx < 448 and 0 <= lane < 224 and y < 224 and y + h > 0:
            result.append(dict(item_id=code, center_x=cx, lane_y=lane))
    return result


def xinye_exit(rows, camera, chapter, phase, section):
    """Recognise the blinking up marker in the street, not the HURRY UP text."""
    if not camera or (chapter, phase) != (2, 0) or section not in (1, 2, 0xFFFF):
        return None
    return xinye_up_arrow(rows, camera)


def xinye_up_arrow(rows, camera):
    """Only accept the street marker at its known map position."""
    if not camera or type(camera.get("x")) is not int or type(camera.get("y")) is not int:
        return None
    for x, y, w, h, pal, flip, shape in rows:
        if ((w, h, pal, flip, shape) == (48, 49, 7, 2, 0x56819A)
                and (x + camera["x"], y + camera["y"]) == (1306, 104)
                and 0 <= x + 24 < 448 and 0 <= y < 224):
            return dict(direction="up", world_x=1330, center_x=x + 24, top=y)
    return None


def _xinye_fire(rows, chapter, phase):
    """Street decorations in China 204. The intact roof also appears during the vote."""
    if (chapter, phase) != (2, 0):
        return None
    intact = None
    for x, y, w, h, pal, flip, shape in rows:
        if (pal, flip) != (20, 0):
            continue
        if h == 80 and ((w == 208 and shape in range(0x73FBEA, 0x741462, 0x414))
                        or (w == 224 and shape in range(0x741462, 0x742EBA, 0x464))):
            return True
        if (w, h, shape) == (224, 48, 0x742EBA):
            intact = False
    return intact


def _scene(ram, rows, players, queue, labels):
    lanes = _draw_lanes(ram)
    cx, cy = struct.unpack_from(">H4xH", ram, 0xF5CC)
    # Small negative camera excursions at the edges of the first map.
    if ram[0x13AD0:0x13AD2] == b"\x00\x01" and players:
        if cx >= 65531:
            cx -= 65536
        if cy >= 65534:
            cy -= 65536

    elif (ram[0x13AD0:0x13AD2] in (b"\x01\x03", b"\x02\x02")
          and cx < 32768 and cy in (65534, 65535)):
        # At the Baihe gate and on the road to the well the camera can pan two pixels above
        # zero. Accept the signed Y only when a visible player's drawn
        # feet agree with a live sort lane. Keep all other sentinels invalid.
        y_offset = cy - 65536
        for seat, player in players.items():
            lane = lanes.get(0x1574E + 100 * (seat - 1))
            x, y, w, h = player["xywh"]
            if (lane is not None and 0 <= lane - y_offset < 224 and w and h
                    and 0 <= x + w // 2 < 448 and 0 < y + h <= 240
                    and abs((y + h) - (lane - y_offset)) <= 16):
                cy = y_offset
                break

    # During full-screen finishers, the game uses a large sort value as depth.
    actor_offsets = [0x1574E + 100 * (n - 1) for n in players]
    actor_offsets.extend(0x16E1C + 100 * n for n in range(5))
    suspended = any((lanes.get(pos) or 0) >= 0x7000 and
                    queue.get(ram[pos:pos + 10]) is not None for pos in actor_offsets)

    def locate(pos):
        index = queue.get(ram[pos:pos + 10])
        depth = lanes.get(pos)
        if index is None or depth is None:
            return None
        x, y, width, height, palette, flip, shape = rows[index]
        if not (width and height and 0 <= x + width // 2 < 448
                and 0 <= depth - cy < 224 and y < 224 and y + height > 0):
            return None
        return {"sprite_index": index, "xywh": [x, y, width, height],
                "center_x": x + width // 2, "lane_y": depth - cy,
                "palette": palette, "shape": shape}

    for seat, player in players.items():
        depth = lanes.get(0x1574E + 100 * (seat - 1))
        x, y, width, height = player["xywh"]
        valid = (not suspended and depth is not None and 0 <= depth - cy < 224 and
                 0 <= x + width // 2 < 448 and y < 224 and y + height > 0)
        player.update(position_valid=valid, center_x=x + width // 2 if valid else None,
                      lane_y=depth - cy if valid else None)
        # A long spear can push the sprite midpoint beyond the screen. Keep the
        # combat coordinates unknown and only hint which way leads back inside.
        if (not valid and not suspended and depth is not None and 0 <= depth - cy < 224
                and x < 448 and x + width > 0 and y < 224 and y + height > 0
                and player.get("character_id") is not None):
            player["clipped_edge"] = "left" if x + width // 2 < 0 else "right"
        elif (not valid and not suspended and depth is not None and 224 <= depth - cy <= 248
              and 0 <= x + width // 2 < 448 and y < 224 and y + height > 0
              and player.get("character_id") is not None):
            # A vertical camera pan can leave the feet, but not the torso,
            # beneath the frame. Keep aim invalid until we can see the lane.
            player["clipped_edge"] = "bottom"
        player.update(_vitals(ram, seat - 1))
        # At MAX the animation still shows a full 64-pixel gauge under the five.
        # A full progress bar on its own is insufficient evidence of MAX.
        full, pixels = player["gauge_full"], player["gauge_pixels"]
        flag = ram[0x15D1F + 0x80*(seat-1)]
        player["gauge_max_hint"] = None
        if (flag, full, pixels) == (1, 5, 64):
            player["gauge_max_hint"] = True
        elif flag == 0 and full is not None and full < 5 and pixels is not None and pixels < 64:
            player["gauge_max_hint"] = False
        # Blood Zhao Yun lying down. An unmatched sprite says nothing about recovery.
        pose = None
        if valid and player["character_id"] == 11:
            shape = rows[player["sprite_index"]][-1]
            distance = y + height - player["lane_y"]
            if (shape, width, height, distance) in ((0x09CE38, 144, 30, 5), (0x09DB42, 192, 38, 11)):
                pose = "down"
        player["pose_hint"] = pose

    phase, chapter = ram[0x13AD0:0x13AD2]
    live_crew = (chapter == 4 and phase == 9 and len(players) == 1 and 1 in players
                 and bool(players[1].get("hp_pixels")) and players[1].get("position_valid") is True
                 and not suspended)
    last_second = (chapter == 7 and phase in (3, 6) and set(players) == {2} and not suspended
                   and players[2].get("position_valid") is True and bool(players[2].get("hp_pixels"))
                   and _vitals(ram, 0)["hp_pixels"] == 0
                   and not any(ram[0x13DDA + 0x406*i] for i in (2, 3)))
    if last_second and phase == 3:
        # Sun Quan's entrance art and shadow can precede his boss panel.
        # Only accept the early layout with a visible first-slot body.
        actor = locate(0x16E1C)
        last_second = actor is not None and actor["palette"] == 12
    boss = _boss(ram, chapter, solo_live=live_crew, last_second=last_second)
    second = _second_boss(ram, chapter, phase)
    observed = (_observed_boss_panel(ram, chapter, phase)
                if (chapter, phase) in ((3, 1), (3, 2), (4, 10), (5, 0), (5, 4)) and not boss and not second
                and not suspended and set(players) == {1} else None)
    enemies, drops = [], []
    boss_shapes = {1: (0x28, 0x29), 2: (0x24, 0x25, 0x26),
                   3: (0x21, 0x22) if phase == 2 else (0x2E, 0x2F),
                   4: (0x32, 0x33, 0x34) if phase in (9, 10) else (),
                   6: {0: (0x3E, 0x3F, 0x40, 0x41, 0x42), 1: (0x43, 0x44)}.get(phase, ()),
                   7: {0: (0x34, 0x35), 3: (0x19, 0x1A, 0x1B, 0x1C), 5: (0x37, 0x38),
                       6: (0x36, 0x37)}.get(phase, ()),
                   5: {0: (0x38, 0x39, 0x3A), 4: (0x23, 0x24), 5: (0x30, 0x31),
                       7: (0x2B, 0x2C, 0x2D), 8: (0x26, 0x27, 0x28)}.get(phase, ())}.get(chapter, ())
    # Xinye, Changban and the mountain village can keep a live sixth
    # soldier after the first five vanish. Cropped attacks remain cues only.
    edge_attacks = []
    # On the upper deck one more soldier can charge from behind after
    # the first five disappear. The lower path and a stale seventh slot
    # have no such evidence. Use ground depth, not the sprite's top.
    upper_deck = ((chapter, phase) == (4, 12) and struct.unpack_from(">H", ram, 0x13DC8)[0] == 2
                  and set(players) == {1} and _solo_first_seat(ram)
                  and players[1].get("position_valid") and players[1]["lane_y"] + cy < 192)
    for n in range(6 if upper_deck or chapter in (2, 3, 6) else 5):
        pos = 0x16E1C + 100*n
        if upper_deck and n == 5 and (enemies or lanes.get(pos) is None or lanes[pos] >= 192):
            break
        actor = locate(pos)
        if not actor and not suspended:
            idx = queue.get(ram[pos:pos + 10])
            if idx is not None and lanes.get(pos) is not None:
                x, y, w, h, pal, flip, shape = rows[idx]
                if (pal == 12+n and x < 448 and x+w > 0 and 0 <= lanes[pos]-cy < 224
                        and y < 224 and y+h > 0 and not 0 <= x+w//2 < 448):
                    edge_attacks.append(dict(sprite_index=idx, shape=shape, slot=n+1))
        if not actor or suspended:
            continue
        group = actor["shape"] >> 16
        matched = boss if n == 0 and group in boss_shapes else None
        # In Baihe a surviving soldier can still occupy the first slot
        # when Cao Ren arrives. His bar and sprite group are unchanged.
        if (chapter, phase, n) == (2, 2, 1) and group in boss_shapes and boss and boss["slot"] is None:
            matched = boss
        if n == 1 and (chapter, phase) == (4, 15) and group in (0x29, 0x2A, 0x2B):
            matched = boss
        if n == 1 and (chapter, phase) == (6, 2) and group in (0x44, 0x45):
            matched = boss
        if chapter == 6 and boss and group in range(0x3B, 0x3F):
            if (phase, n, boss["name"]) in ((5, 1, "吕布"), (8, 3, "真吕布")):
                matched = boss
        if (chapter, phase) == (6, 8):
            if n == 1 and group in (0x19, 0x1A, 0x1B, 0x1C) and boss and boss["name"] == "孙权":
                matched = boss
            elif n == 2 and group in (0x1F, 0x20, 0x21):
                matched = second
        if (n == 1 and (chapter, phase) == (5, 4)
                and (group in (0x1F, 0x20) or actor["shape"] in _HUARONG_CAO_POSES)):
            matched = second
        # Link only the independent HUD hint. Changing matched would affect
        # is_boss, enemy selection and the existing controller's inputs.
        if (observed and chapter == 5 and actor["palette"] in (9, 10, 12 + n)
                and ((n == 0 and observed["panel"] == "lower" and group in boss_shapes)
                     or (n == 1 and observed["panel"] == "upper"
                         and (group in (0x1F, 0x20) or actor["shape"] in _HUARONG_CAO_POSES)))):
            observed["slot"] = n + 1
        if chapter == 3 and n == 1 and group in (0x3E, 0x3F, 0x40, 0x41) and (ram[0x1712B] & 0x7F) in (0x42, 0x43):
            matched = second
        early_zhang = (chapter == 3 and phase == 1 and n == 0 and actor["palette"] == 9
                       and group in (0x2E, 0x2F))
        if actor["palette"] == 12 + n or early_zhang or (matched and actor["palette"] in (9, 10)):
            if matched:
                matched["slot"] = n + 1
                if (chapter == 3 and n == 0 and not matched["hp_pixels"]
                        and actor["shape"] == 0x2EE80B and actor["xywh"][2:] == [144, 58]):
                    matched["pose_hint"] = "down"
            enemies.append(dict(actor, slot=n + 1, is_boss=matched is not None))
    if observed and (chapter, phase) in ((3, 1), (4, 10)):
        # Both extensions require a visible matching body, never just a
        # retained shadow. Keep the existing combat classification intact.
        body = int.from_bytes(ram[0x16E21:0x16E24], "big") & 0x7FFFFF
        shadow = int.from_bytes(ram[0x17121:0x17124], "big") & 0x7FFFFF
        if body != shadow and any(e["slot"] == 1 and e["shape"] == body for e in enemies):
            observed["slot"] = 1
        else:
            observed = None
    # The C arena reuses four early armor descriptors for the victory drops.
    # A water bottle can be fully visible in the queue without a separate shadow.
    arena = ram[0x13AD0:0x13AD4] == b"\x00\x08\x00\xff"
    for pos in lanes:
        early = pos in (0x17538, 0x1754C) or arena and pos in (0x17542, 0x17556)
        if not early and not (0x17560 <= pos < 0x17880 and (pos - 0x17560) % 10 == 0):
            continue
        item = locate(pos)
        if not item or item["palette"] not in (4, 5, 6, 7, 8, 31):
            continue
        shadow = queue.get(ram[pos - 0x320:pos - 0x320 + 10])
        x, _, width, height = item["xywh"]
        if shadow is not None and (rows[shadow][4] != 8 or rows[shadow][0] != x):
            shadow = None
        key = item["palette"], item["shape"], width, height
        item_id = BAG_DROPS.get(key)
        armor = item_id is not None and "0x0269" <= item_id <= "0x027B" and item_id != "0x0278"
        reward = arena and (key == (8, 0x5DFF97, 32, 35)
                            or item_id is not None and "0x021B" <= item_id <= "0x023E")
        if early and not reward and (shadow is None or not armor):
            continue
        kind, heal = FOOD_DROPS.get(key, ("unknown", None))
        # The slot and the landing coordinates vary with the preceding fight.
        if ((chapter, phase) == (6, 2) and key in CRANE_APPROACH_MEAL
                and struct.unpack_from(">H", ram, 0x13DC8)[0] in CRANE_APPROACH_SECTIONS):
            kind, heal = "food", 34
            item["source"] = "crane_approach"
        # Sun Quan's banquet: a single roast, four alternating drawings.
        # Both seats separately gained 40 actual HP from this reward.
        if (chapter, phase) == (7, 3) and key in (
                (7, 0x5877E8, 48, 17), (7, 0x58781F, 48, 31),
                (7, 0x587880, 48, 34), (7, 0x5878EA, 48, 30)):
            kind, heal = "food", 40
        # After the crane retreats the same meal cycles through five drawings.
        # Only these two extra phases were checked on the two-seat tomb route.
        if ((chapter, phase) == (6, 2) and key in ((6, 0x5875C9, 48, 31), (6, 0x58762A, 48, 33))
                and struct.unpack_from(">H", ram, 0x13DC8)[0] in (6, 7) and _river_pair(ram)):
            kind, heal = "food", 38
        score = SCORE_DROPS.get(key)
        if (key == (7, 0x5E1AD1, 48, 15) and pos == 0x17574 and (chapter, phase) == (6, 8)
                and struct.unpack_from(">H", ram, 0x13DC8)[0] in (7, 8)):
            # A route choice under Zuo Ci's crane, not an inventory object.
            kind = "rematch_medallion"
        elif key == (4, 0x5E1132, 80, 65):
            # M204 draws both halberds with exactly the same sprite. Use the
            # verified source event only. A thrown weapon can be either one.
            section = struct.unpack_from(">H", ram, 0x13DC8)[0]
            if (chapter, phase, section) == (3, 1, 6):
                item_id = "0x025C"
            elif (chapter, phase, section, pos) == (6, 5, 14, 0x175B0) and not any(
                    v["id"] == "0x023F" for p in players.values() for v in p["item_candidates"]):
                item_id = "0x023F"
            else:
                item["possible_ids"] = ["0x023F", "0x025C"]
            kind = "weapon"
        elif item_id in _WEAPON_IDS or item_id in (
                "0x0242", "0x0243", "0x0248", "0x024C", "0x024D", "0x025C", "0x0261", "0x0262"):
            kind = "weapon"
        elif item_id:
            kind = "equipment" if armor else "inventory"
        elif key == (7, 0x563726, 32, 16):
            # Same ID after a transfer, but no summon until the refill.
            item_id, kind = "0x0231", "spent_seal"
        elif key == (8, 0x5DFF97, 32, 35):
            kind = "seal_refill"
        elif score:
            kind = "score"
        elif not heal and (shadow is None or item["palette"] not in (5, 7)):
            continue
        drops.append(dict(item, shadow_index=shadow, item_id=item_id, kind=kind,
                          observed_heal_pixels=heal, observed_score=score))

    camera = {"x": cx, "y": cy} if players or enemies or boss or second else None
    section = struct.unpack_from(">H", ram, 0x13DC8)[0]
    fires = _fire_sites(ram, rows, lanes, queue, cx, cy) if chapter == 1 else []
    chests = _chests(ram, rows, lanes, queue, cx, cy, (chapter, phase))
    well = _well(ram, rows, lanes, queue, cx, cy, phase) if chapter == 3 and phase in (1, 5) else {}
    dam = _dam(ram, rows, queue, lanes, cx, cy) if (chapter, phase) == (2, 2) else None
    cart = _refuge_cart(ram, rows, queue, lanes, cx, cy) if (chapter, phase) == (3, 6) else None
    road = _road_carts(ram, rows, queue, lanes, cy) if (chapter, phase) == (3, 1) else []
    ship = _wei_ship(ram, rows, queue, lanes, phase, section, cx, cy) if chapter == 4 and camera else None
    wu = _wu_ship(ram, rows, queue, lanes, phase, section, cx, cy) if chapter == 4 and camera else None
    prompt, marks = _prompt(ram, rows, queue, lanes, chapter, phase, boss)
    transition = _transition(rows)
    race = _horse_race(ram, rows, transition) if (chapter, phase) == (4, 0) else None
    if race:
        transition = transition or "horse_race"
        camera = None
        for player in players.values():
            player.update(position_valid=False, center_x=None, lane_y=None)
    if transition is None and (chapter, phase, section) in ((3, 0, 8), (4, 0, 7)) and not ram[0x17100]:
        transition = "chapter_end"
    pause = (suspended or prompt is not None or transition is not None
             or any(p["open_panel"] for p in players.values())
             or bool(dam and dam["stage"] == 3 and dam["flash_level"])
             or not any(p["position_valid"] for p in players.values()))
    # The Wu route uses 7 for chapter five. Keep the raw signal for routing.
    story = 5 if chapter == 7 else chapter
    return {"camera": camera, "chapter": story if camera and story in (1, 2, 3, 4, 5, 6) else None,
            "transition": transition, "timer_hint": _timer_hint(ram, players, transition),
            "pause_combat": pause, "prompt": prompt, "choice_marks": marks,
            "hit_lanes": _hit_lanes(ram, rows, queue, lanes, players, cy, labels),
            "phase_byte": phase, "chapter_signal": chapter, "position_suspended": suspended,
            "fire_cave": _fire_cave(rows, phase, section, cx, cy) if chapter == 6 and camera else None,
            "fire_sites": fires, "xinye_fire": _xinye_fire(rows, chapter, phase),
            "chests": chests, "dam": dam, "refuge_cart": cart,
            "road_carts": road, "well": well, "horse_race": race, "wei_ship": ship, "wu_ship": wu,
            "section_signal": section if camera else None, "enemies": enemies, "drops": drops,
            "edge_attacks": edge_attacks,
            "exit_hint": xinye_exit(rows, camera, chapter, phase, section) if not pause else None,
            "overlapping_weapons": (_overlapping_weapons(ram, rows, players, queue, lanes, cy)
                                    if (chapter, phase, section) == (8, 0, 0) else []),
            "boss": boss, "second_boss": second,
            "observed_final_pair": (_early_final_pair(ram) if (chapter, phase, section) == (6, 8, 6)
                                    and not pause and set(players) == {1} and not boss and not second else None),
            "observed_boss_panel": observed if not transition and not prompt else None}


def _buffer(data, size, description):
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise TypeError(f"Expected a byte buffer for {description}")
    if memoryview(data).nbytes != size:
        raise ValueError(f"Expected {size} bytes of {description}")
    return bytes(data)


def read_hud(screen):
    """Independent N-mode pixel check for both player rows and both boss panels.

    Supply g.screen() in 448 x 224 BGRX, with no scaling, filters or overlays.
    The returned counts measure colored pixels, not internal damage or attack power.
    """
    image = _buffer(screen, 448 * 224 * 4, "448 x 224 BGRX")
    gold, bronze = b"\x00\xe7\xff", b"\x10\x73\xbd"

    def color(x, y):
        pos = 4 * (y * 448 + x)
        return image[pos:pos + 3]

    def border(x, y, width, expected):
        pos = 4 * (y * 448 + x)
        return all(image[pos+j:pos+j+4*width:4] == bytes([v])*width
                   for j, v in enumerate(expected))

    def fill(x, y, width, high, low, height=3):
        length = 0
        for j in range(width):
            bright = color(x+j, y) == high
            dark = color(x+j, y+height-1) == low
            if bright != dark or (bright and length != j):
                return None
            if bright:
                length += 1
        return length

    players = {}
    # The rooftop and the following room use a dimmer version of the same HUD.
    styles = {
        (gold, bronze): (0x7BEF00, 0x529C00, 0x00C6FF, 0x0008FF),
        (b"\x00\xde\xf7", b"\x08\x6b\xb5"): (0x73E700, 0x4A9400, 0x00BDF7, 0x0000F7),
    }
    for seat, offset in ((1, 0), (2, 240), (3, 0), (4, 240)):
        start = 37 + offset
        lower = seat > 2
        hp_top = 202 if lower else 18
        top, bottom = color(start, hp_top), color(start, hp_top + 4)
        style = styles.get((top, bottom))
        if style is None:
            continue
        green, green_low, blue, blue_low = (v.to_bytes(3, "little") for v in style)
        span = 0
        while (span < 137 and color(start+span, hp_top) == top
               and color(start+span, hp_top+4) == bottom):
            span += 1
        if not 16 <= span <= 136 or span % 8:
            continue
        width = span - 8
        hp = fill(start+4, hp_top+1, width, green, green_low)
        gauge = None
        if lower:
            if border(92+offset, 211, 74, top) and border(91+offset, 208, 76, bottom):
                gauge = fill(97+offset, 209, 64, blue_low, blue, 2)
        elif border(92+offset, 12, 74, top) and border(91+offset, 15, 76, bottom):
            gauge = fill(97+offset, 13, 64, blue, blue_low, 2)
            if (border(97+offset, 13, 64, b"\xff\xde\xff")
                    and border(97+offset, 14, 64, b"\x00\x00\xff")):
                gauge = 64
        players[seat] = {"hp_pixels": hp, "hp_width": width, "gauge_pixels": gauge}
    boss = second = None
    for (top, bottom), red, dim in (
        ((gold, bronze), 0xEF, 0x9C),
        ((b"\x00\xde\xf7", b"\x08\x6b\xb5"), 0xE7, 0x94),
    ):
        if (3 in players or 4 in players) and border(85, 162, 360, top) and border(85, 166, 360, bottom):
            # With three or four players the panel moves 40 pixels up. The second border
            # covers 176 filled pixels and 8 pixels of end caps.
            if (border(85, 170, 184, top) and border(85, 174, 184, bottom)
                    and (color(269, 170), color(269, 174)) != (top, bottom)):
                high, low = bytes((0, 0, red)), bytes((0, 0, dim))
                left = fill(89, 163, 352, high, low)
                extra = fill(89, 171, 176, high, low)
                if None not in (left, extra) and (left == 352 or not extra):
                    boss = {"hp_pixels": left + extra, "hp_width": 528}
            break
        def read_panel(y):
            if not (border(85, y, 360, top) and border(85, y+4, 360, bottom)):
                return None
            second_top = border(85, y+8, 360, top)
            second_bottom = border(85, y+12, 360, bottom)
            if second_top != second_bottom:
                return None
            high, low = bytes((0, 0, red)), bytes((0, 0, dim))
            blue_top, blue_bottom = ((b"\xff\x8c\x8c", b"\xad\x39\x63") if top == gold
                                     else (b"\xf7\x84\x84", b"\xa5\x31\x5a"))
            widths = [y+1, y+9] if second_top else [y+1]
            # A blue prefix overlays a full red row. Row two gets blue only
            # after row one is completely blue. A single frame proves no more
            # than the number of layers currently visible.
            filled = 0
            layers = len(widths)
            for idx, row in enumerate(widths):
                if color(89, row) == blue_top:
                    extra = fill(89, row, 352, blue_top, blue_bottom)
                    if (len(widths) != 2 or (idx and filled != 704) or not extra
                            or not border(89+extra, row, 352-extra, high)
                            or not border(89+extra, row+2, 352-extra, low)):
                        return None
                    filled += 352 + extra
                    layers += 1
                else:
                    length = fill(89, row, 352, high, low)
                    if (length is None or (idx and filled > 352 and length != 352)
                            or (idx and filled < 352 and length)):
                        return None
                    filled += length
            return {"hp_pixels": filled, "hp_width": 352 * layers}

        second = second or read_panel(186)
        boss = read_panel(202)
        if boss:
            break
    return {"players": players, "boss": boss, "second_boss": second}


def read_screen_hits(screen):
    """Optionally cross-check unobscured HIT digits on a 448 x 224 frame."""
    image = _buffer(screen, 448 * 224 * 4, "448 x 224 BGRX")
    signatures = {(38, 6, 6, 15): 0, (23, 3, 2, 8): 1, (42, 6, 9, 15): 2,
                  (42, 6, 7, 17): 3, (37, 5, 3, 13): 4, (41, 3, 7, 16): 5,
                  (37, 4, 7, 14): 6, (35, 7, 3, 15): 7, (36, 5, 7, 12): 8,
                  (36, 6, 4, 14): 9}

    def strokes(x, y, width, height, white):
        result = []
        for i in range(height):
            start = 4 * ((y+i) * 448 + x)
            result.append(sum(image[j:j+3] == white for j in range(start, start+4*width, 4)))
        return result

    def recognize(lines):
        # A nearby effect may add a white pixel or two around the digit.
        observed = (sum(lines), lines[0], lines[-1], sum(lines[3:7]))
        if observed in signatures:
            return signatures[observed]
        matches = []
        for reference, digit in signatures.items():
            total, top, bottom, mid = (a-b for a, b in zip(observed, reference))
            if min(top, bottom, mid) >= 0 and top + bottom + mid <= total <= 2:
                matches.append(digit)
        return matches[0] if len(matches) == 1 else None

    labels = []
    blue = image[::4]
    # The T has a light horizontal stroke with a dark interior on the next row.
    for level in (255, 247):
        run = bytes([level]) * 6
        pos = blue.find(run)
        while pos >= 0:
            row, col = divmod(pos, 448)
            x, y = col - 24, row - 2
            center = blue[pos+448:pos+454]
            pos = blue.find(run, pos + 6)
            if center != bytes(6) or not (12 <= x <= 417 and 0 <= y <= 213):
                continue
            white = run[:3]
            hit = strokes(x+12, y+2, 19, 9, white)
            if ((hit[2], hit[5]) != (6, 5) or not 12 <= hit[0] <= 14
                    or not 8 <= hit[8] <= 13 or not 46 <= sum(hit[1:8]) <= 48):
                continue
            ones = recognize(strokes(x, y, 11, 11, white))
            if ones is None:
                continue
            # A zero may sit in the middle of e.g. 107. Reject a partial
            # left column instead of turning an obscured 107 into a 7.
            value = ones
            for digits in (1, 2, 3):
                if x < 12:
                    break
                left = strokes(x-12, y, 11, 11, white)
                if sum(left) < 16:
                    if value >= max(2, 10**(digits-1)):
                        labels.append({"xy": [x, y], "value": value})
                    break
                digit = recognize(left)
                if digit is None:
                    break
                x -= 12
                value += digit * 10**digits
    return labels


def read_visual_cues(state, screen):
    """Count distinct orange and fire colors inside a matched boss region.

    Use two inputs from the same frame. This is not an attack or guard classifier.
    """
    from collections import Counter

    image = _buffer(screen, 448 * 224 * 4, "448 x 224 BGRX")
    actor = next((a for a in state["enemies"] if a["is_boss"]), None)
    if not actor or state["position_suspended"] or state.get("chapter", 1) != 1:
        return None
    x, y, width, height = actor["xywh"]
    left, right = max(0, x), min(448, x + width)
    top, bottom = max(24, y), min(198, y + height)
    if left >= right or top >= bottom or (right - left) * (bottom - top) < 1024:
        return None
    crop = b"".join(image[4*(448*j+left):4*(448*j+right)] for j in range(top, bottom))
    pixels = Counter(zip(crop[2::4], crop[1::4], crop[::4]))

    def count(rgb):
        return pixels[(rgb >> 16, (rgb >> 8) & 255, rgb & 255)]

    orange = [count(v) for v in (0xFF3100, 0xFF6300, 0xFF9C00, 0xFFCE00)]
    fire = sum(count(v) for v in (0xCE4A00, 0xEF6B00, 0xFFB500, 0xFFDE08, 0xFFFF73))
    area = len(crop) // 4
    return {"area_pixels": area, "orange_pixels": sum(orange),
            "flame_pixels": fire, "blue_pixels": count(0x425AA5),
            "orange_cluster": min(orange) >= 32 and 10 * sum(orange) >= area}


def read_hit_labels(data):
    """For combo trials that only need the current numeric HIT labels."""
    ram = _buffer(data, 0x20000, "M204 68000 work RAM")
    return _hit_labels(list(_sprites(ram)))


def _effects(ram):
    # Other spells also set the first counter and the marker. On M204 the
    # observed Stone Formation keeps *two* phase clocks exactly 50 ticks ahead.
    values = struct.unpack_from(">8H", ram, 0x1100C)
    stones, phase, status, marker = values[0], values[4], values[6], values[7]
    match = (0 < stones <= 350 and marker == 18 and phase == status == stones + 50
             and not any(values[i] for i in (1, 2, 3, 5)))
    # These three independent HUD counters were matched to an item being
    # consumed. Timer units are not seconds. Never infer the owner from them.
    items = {}
    if ram[0x10A22] == 1:
        for code, offset in (("0x0212", 0x10A1E), ("0x0215", 0x10A1F), ("0x0214", 0x10A20)):
            left = ram[offset]
            if 0 < left <= 25:
                items[code] = left
    return {"bagua": {"stone_ticks": stones, "status_ticks": status} if match else None,
            "shared_status_ticks": status if 0 < status <= 400 else None,
            "artifact_counters": items}


def read_effects(data):
    """Read spell and artifact clocks only. These signals prove neither a hit nor a launch."""
    return _effects(_buffer(data, 0x20000, "M204 68000 work RAM"))


def read_ram(data, *, sprites=False):
    """Decode g.ram() in 68000 byte order. Empty or ambiguous seats stay None."""
    ram = _buffer(data, 0x20000, "M204 68000 work RAM")
    rows = list(_sprites(ram))
    queue = {}
    for index in range(len(rows)):
        desc = ram[index * 10:index * 10 + 10]
        queue[desc] = index if desc not in queue else None
    seats = list(_seat_candidates(ram, rows, queue))
    state = {"effects": _effects(ram), "sprite_count": len(rows), "seat_candidates": seats, "hit_labels": _hit_labels(rows),
             "players": {i: value for i, value in enumerate(seats, 1) if value is not None}}
    state["gear_labels"] = _gear_labels(rows)
    state.update(_scene(ram, rows, state["players"], queue, state["hit_labels"]))
    # The same upper-lane trap runs in the approach and the crane room.
    # A reset signals a new volley, not a hit and not the hero's spell.
    if (state.get("chapter") == state.get("chapter_signal") == 6
            and state.get("phase_byte") == 2 and ram[0x170E0] <= 100):
        state["tomb_lightning"] = ram[0x170E0]
    if sprites:
        state["sprites"] = rows
    return state


def item_ready(state, seat, item_id, count=None):
    """Check selection in a fresh snapshot before D. Never send input or assume a hit.

    If a count is supplied it must match both the icon and the selected stack.
    Zero-use seals occupy a menu slot but cannot pass this check.
    """
    if type(seat) is not int or seat not in (1, 2, 3, 4) or not item_id:
        return False
    if count is not None and (type(count) is not int or count <= 0):
        return False
    p = state.get("players", {}).get(seat)
    if (not p or state.get("pause_combat") is not False or not p.get("panel_closed")
            or p.get("open_panel") or p.get("form_hint") or p.get("hud_item_id") != item_id):
        return False
    selected, qty = p.get("selected_slot"), p.get("hud_item_count")
    if (type(selected) is not int or not 1 <= selected <= (p.get("inventory_slot_count") or 0)
            or type(qty) is not int or qty <= 0 or (count is not None and count != qty)):
        return False
    return any(x.get("slot") == selected and x.get("id") == item_id and x.get("count") == qty
               for x in p.get("item_candidates", ()))


def compare_frames(previous, current):
    """Compare two consecutive read_ram results from the same run, without rewinds."""
    a, b = previous["chapter"], current["chapter"]
    change = None
    if a is not None and b is not None:
        change = (a, previous["phase_byte"]) != (b, current["phase_byte"])
    result = {"scene_changed": change, "hp_delta": {}, "boss_hp_delta": None}
    if change is not False or previous["transition"] or current["transition"]:
        return result
    for seat, now in current["players"].items():
        old = previous["players"].get(seat)
        if (old and old["lives_with_current"] == now["lives_with_current"]
                and old["hp_width"] == now["hp_width"] and now["hp_width"]):
            result["hp_delta"][seat] = now["hp_pixels"] - old["hp_pixels"]
    old, now = previous["boss"], current["boss"]
    if old and now and old["name"] == now["name"] and old["hp_width"] == now["hp_width"]:
        result["boss_hp_delta"] = now["hp_pixels"] - old["hp_pixels"]
    old, now = previous.get("second_boss"), current.get("second_boss")
    if old and now and old["name"] == now["name"] and old["hp_width"] == now["hp_width"]:
        result["second_boss_hp_delta"] = now["hp_pixels"] - old["hp_pixels"]
    return result


def main(argv=None):
    """Read one explicitly supplied private work RAM snapshot. Print only decoded values."""
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path, help="128 KiB M204 CPU-order work RAM")
    parser.add_argument("--sprites", action="store_true", help="include the current graphics queue")
    args = parser.parse_args(argv)
    try:
        with args.snapshot.open("rb") as source:
            state = read_ram(source.read(0x20001), sprites=args.sprites)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    del state["seat_candidates"]  # Same records as players, omitted from the compact CLI.
    print(json.dumps(state, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
