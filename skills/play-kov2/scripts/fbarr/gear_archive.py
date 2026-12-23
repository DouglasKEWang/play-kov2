"""仅从本地 204 包中读取固定装备和受击表。不启动机台，不提取文件到磁盘。"""
import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile
from zlib import error as ZlibError

if __package__:
    from . import defense, weapon_data
else:
    import defense
    import weapon_data


LENGTH = 0x400000
CHECKSUM = 0x583E0650
SHA256 = "3652a20f104a8effc07e552015bc7ea4ab77a0022bbfc2b5ea43d5c45ea3816e"
CHANNELS = ("ice64", "fire64", "lightning64", "blast64")


def _program(path):
    # Accept only the single verified program member. Do not open any other asset.
    with ZipFile(path, "r") as z:
        matches = [e for e in z.infolist() if not e.is_dir() and
                   (e.file_size, e.CRC) == (LENGTH, CHECKSUM)]
        if len(matches) != 1:
            raise ValueError("未找到唯一的中国版 204 程序项，已停止读表")
        entry = matches[0]
        if (entry.flag_bits & 1 or entry.compress_type not in (ZIP_STORED, ZIP_DEFLATED)
                or entry.compress_size > 2 * LENGTH):
            raise ValueError("不支持此程序项的压缩格式")
        try:
            data = z.read(entry)
        except ZlibError as exc:
            raise ValueError("程序项损坏") from exc
    if len(data) != LENGTH or hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("游戏版本校验失败，不能套用 204 表")
    return data


def read(path):
    """Return structured measurements only. Fixed 16-bit words store the two bytes in reverse order."""
    data = _program(Path(path))

    def byte(offset):
        return data[offset ^ 1]

    factors = weapon_data.decode(bytes(v for key in weapon_data.CATALOG
                                       for v in (key, byte(0x1162AC + key))))
    packet = bytearray()
    for key in range(0x69, 0x7C):
        start = 0x115DB6 + 4 * key
        packet.extend((key, byte(start), byte(start + 1), byte(start + 2)))
    packet.extend(defense.ROLES)
    for enemy in defense.FOES:
        packet.append(enemy)
        packet.extend(byte(0x111CD2 + 100 * enemy + hero) for hero in defense.ROLES)
    defense_rows = defense.decode(packet)
    if defense_rows != defense.reference():
        raise ValueError("防具或普通受击表与中国版 204 不符")

    def elemental(role):
        values = [byte(0x11605B + 6 * role + n) for n in (0, 1, 2, 4)]
        return dict(zip(CHANNELS, values))

    return dict(weapons=factors, **defense_rows,
                hero_elements={hero: elemental(k) for k, hero in defense.ROLES.items()},
                foe_elements={foe: elemental(k) for k, foe in defense.FOES.items()})
