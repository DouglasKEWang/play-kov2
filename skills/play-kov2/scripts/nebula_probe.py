"""Read PGM sprite metadata from one local Nebula kov2nd M204 snapshot."""
import argparse
import json
from pathlib import Path
import re
import struct
import zlib

MAGIC = b"NSV2"
STATE_LEN = 403619
RAM_LEN = 0x20000
RAM_START = 0x1260C
READ_LIMIT = 512 * 1024


def _extract(prefix, *, standalone=False):
    """Accept only the observed NSV2 layout. Never replay the trailing events."""
    if not prefix.startswith(MAGIC):
        raise ValueError("Expected a Nebula NSV2 snapshot")
    stream = zlib.decompressobj()
    try:
        raw = stream.decompress(prefix[4:], STATE_LEN + 1)
    except zlib.error as err:
        raise ValueError("Invalid NSV2 compression") from err
    if not stream.eof or len(raw) != STATE_LEN or raw[:4] != MAGIC:
        raise ValueError("Incomplete or unsupported NSV2 snapshot")
    if standalone and stream.unused_data:
        raise ValueError("Unexpected data after the standalone NSV2 state")
    # Follow section lengths, never search untrusted body bytes for a RAM tag.
    pos, seen, ram = 4, set(), None
    while pos + 8 <= len(raw):
        tag, length = struct.unpack_from("<4sI", raw, pos)
        pos += 8
        if tag in seen or pos + length > len(raw) or len(seen) >= 14:
            raise ValueError("Invalid or unknown NSV2 block layout")
        if not all(32 <= c < 127 for c in tag):
            raise ValueError("Invalid or unknown NSV2 block layout")
        seen.add(tag)
        if tag == b"RAM ":
            if pos != RAM_START or length != RAM_LEN:
                raise ValueError("Unexpected PGM work RAM layout")
            ram = raw[pos:pos + length]
        elif tag == b"GFX ":
            if pos != RAM_START + RAM_LEN + 8 or length != 0x10000:
                raise ValueError("Unexpected PGM video section")
        pos += length
        if tag == b"END ":
            if (length == 1 and pos == len(raw) and len(seen) == 14
                    and b"GFX " in seen and ram is not None):
                return ram
            break
    raise ValueError("Missing or inconsistent PGM state sections")


def _sprites(ram):
    """PGM source words are stored little-endian here, with no record padding."""
    for index in range(256):
        x, y, attr, low, size = struct.unpack_from("<5H", ram, index * 10)
        if (size & 0x7FFF) == 0:
            break
        yield [
            ((x & 0x7FF) ^ 0x400) - 0x400,
            ((y & 0x3FF) ^ 0x200) - 0x200,
            ((size >> 9) & 63) * 16, size & 511,
            (attr >> 8) & 31, (attr >> 13) & 3, ((attr & 127) << 16) | low,
        ]


def _item_candidates(ram, seat):
    """Eight normal bag slots. Do not infer the active selection or item names."""
    first = 0x114D4 + seat * 0x12E
    for slot in range(8):
        item, _, count = struct.unpack_from("<HBB", ram, first + 4 * slot)
        if (item >> 8) == 2 and count:
            yield {"slot": slot + 1, "id": f"0x{item:04X}", "count": count}


# The five controlled samples showed only digits 0, 1 and 3 in this font.
# Missing, duplicated or uncalibrated glyphs deliberately stay unknown.
HUD_DIGITS = {0x564EDA: 0, 0x564EE6: 1, 0x564EFE: 3}
HUD_ICONS = {0x562982: "0x022A", 0x5629CA: "0x022C"}


def _hud_match(ram, pos, queue, rows, *, icon=False):
    entry = ram[pos:pos + 10]
    if queue.count(entry) == 1:
        x, y, w, h, palette, flip, shape = rows[queue.index(entry)]
        expected = (32, 16, 7, 0) if icon else (16, 8, 5, 0)
        if (w, h, palette, flip) == expected and 0 <= x < 448 and 0 <= y < 224:
            return (HUD_ICONS if icon else HUD_DIGITS).get(shape)
    return None


def _seat_candidates(ram, rows):
    """Tentative M204 mapping. Drop stale or ambiguous records instead of guessing."""
    queue = [ram[i * 10:i * 10 + 10] for i in range(len(rows))]
    # Four body drawing blocks, ten sprite descriptors per block.
    first = [ram[p:p + 10] for p in range(0x1574E, 0x158DE, 100)]
    for seat, entry in enumerate(first):
        if first.count(entry) != 1 or queue.count(entry) != 1:
            yield None
            continue
        index = queue.index(entry)
        if not rows[index][2] or not rows[index][3]:
            yield None
            continue
        # 68000 words in logical order, with bytes reversed inside each word.
        base = 0x13DD4 + seat * 0x406
        high, low = struct.unpack_from("<HH", ram, base + 10)
        items = list(_item_candidates(ram, seat))
        icon = 0x115DA + 0x12E * seat
        code = _hud_match(ram, icon, queue, rows, icon=True)
        count = _hud_match(ram, icon + 10, queue, rows)
        if not any(it["id"] == code and it["count"] == count for it in items):
            code = None
        yield {"score": (high << 16) | low, "sprite_index": index, "xywh": rows[index][:4],
               "lives_with_current": ram[base + 4],
               "gauge_full": _hud_match(ram, 0x15CB8 + 10 * seat, queue, rows),
               "hud_item_count": count, "hud_item_id": code, "item_candidates": items}


def inspect(path, *, sprites=False, seats=False):
    path = Path(path)
    if not re.fullmatch(r"kov2nd[0-9]{2}\.(inp|sta)", path.name, re.I | re.ASCII):
        raise ValueError("Expected a local kov2ndNN.INP or kov2ndNN.STA file")
    if not path.is_file():
        raise ValueError("No local snapshot file at this path")
    standalone = path.suffix.lower() == ".sta"
    with path.open("rb") as handle:
        ram = _extract(handle.read(READ_LIMIT), standalone=standalone)
    rows = list(_sprites(ram))
    result = {"source": "saved_state" if standalone else "movie_start", "sprite_count": len(rows)}
    if seats:
        result["seat_candidates"] = list(_seat_candidates(ram, rows))
    if sprites:
        result["sprites"] = rows
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path, help="local kov2ndNN.STA or kov2ndNN.INP file")
    parser.add_argument("--seats", action="store_true",
                        help="match seat, primary sprite, score and tentative meter/bag data")
    parser.add_argument("--sprites", action="store_true",
                        help="also list [x, y, width, height, palette, flip, shape]")
    args = parser.parse_args()
    try:
        result = inspect(args.snapshot, sprites=args.sprites, seats=args.seats)
    except (OSError, ValueError) as err:
        parser.error(str(err))
    print(json.dumps(result, separators=(",", ":")))


if __name__ == "__main__":
    main()
