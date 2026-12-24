"""Audit Nebula KOV2 controls and print short plans. No writes, input or process access."""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import struct
import zlib

GAME_DIR_ENV = {"204": "KOV2_GAME_DIR", "100": "KOV2_CLASSIC_DIR", "106": "KOV2_CLASSIC_DIR"}
ASSETS = Path(__file__).resolve().parent.parent / "assets"
ROMS = {"204": "kov2nd", "100": "kov2", "106": "kov2106"}
SEATS = (1, 2, 3, 4)
LIMIT = 65536
NAMES = ("up", "down", "left", "right", "A", "B", "C", "D", "start", "coin")
LABELS = ("Up", "Down", "Left", "Right", "Button 1", "Button 2",
          "Button 3", "Button 4", "Start", "Coin")
KEYS = {0x39: "space", 0xC8: "Up", 0xD0: "Down", 0xCB: "Left", 0xCD: "Right",
        0xD3: "Delete", 0x01: "Escape", 0x0F: "Tab", 0x1C: "Return", 0x46: "ScrollLock",
        0x0C: "-", 0x0D: "=", 0x4A: "KP_Subtract", 0x4E: "KP_Add", 0xC5: "Pause",
        0x57: "F11", 0x58: "F12"}
for start, row in ((2, "1234567890"), (16, "qwertyuiop"), (30, "asdfghjkl;"), (44, "zxcvbnm,./")):
    KEYS.update(enumerate(row, start))
KEYS.update({0x3A + n: f"F{n}" for n in range(1, 11)})
RESERVED = {"space", "Escape", "Pause", "ScrollLock", "Tab", "Return",
            "-", "=", "KP_Subtract", "KP_Add"} | {f"F{n}" for n in range(1, 13)}
JOY = {1: "Up", 2: "Down", 3: "Left", 4: "Right",
       0x10: "B1", 0x20: "B2", 0x30: "B3", 0x40: "B4"}


def device(code):
    if code in KEYS:
        return KEYS[code]
    pad, button = divmod(code, 1 << 28)
    if pad in SEATS and button in JOY:
        return f"Joy{pad}.{JOY[button]}"
    raise ValueError(f"unassigned or unsupported control {code:#x}")


def chunks(path, magic):
    """Read only the small compressed settings files used by this installation."""
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    if len(data) > LIMIT or data[:4] != magic:
        raise ValueError("unexpected settings header or size")
    dec = zlib.decompressobj()
    raw = dec.decompress(data[4:], LIMIT + 1)
    if not dec.eof or dec.unused_data or len(raw) > LIMIT or raw[:4] != magic:
        raise ValueError("invalid compressed settings")
    offset, result = 4, {}
    while offset + 8 <= len(raw):
        tag, size = struct.unpack_from("<4sI", raw, offset)
        offset += 8
        if offset + size > len(raw) or tag in result:
            raise ValueError("invalid settings block")
        result[tag] = raw[offset:offset + size]
        offset += size
        if tag == b"END ":
            if offset != len(raw):
                raise ValueError("trailing settings blocks")
            return result
    raise ValueError("settings have no valid end marker")


def preset(seat, folder=ASSETS):
    path = folder / f"KOV2-AI-P{seat}.key"
    with path.open("rb") as stream:
        rows = stream.read(1025)
    if len(rows) > 1024:
        raise ValueError(f"unexpected layout size in {path.name}")
    lines = rows.decode("ascii").splitlines()
    if len(lines) != len(NAMES):
        raise ValueError(f"expected ten lines in {path.name}")
    result = {}
    for line, label, name in zip(lines, LABELS, NAMES):
        prefix = label + "=KEY "
        code = line[len(prefix):]
        if not line.startswith(prefix) or not 1 <= len(code) <= 2 or any(
                c not in "0123456789abcdefABCDEF" for c in code):
            raise ValueError(f"invalid {label} in {path.name}")
        result[name] = device(int(code, 16))
    if result["start"] != str(seat) or result["coin"] != str(seat + 4):
        raise ValueError(f"wrong seat in {path.name}")
    return result


def pgm(data):
    """Decode the four 14-record player banks of this Nebula PGM configuration."""
    if data is None or len(data) != 464:
        raise ValueError("unknown PGM input layout")
    pads = {}
    for seat in SEATS:
        port, high = divmod(seat - 1, 2)
        mask = 1 << (8 * high)
        fields = [(i, port, mask << (i + 1)) for i in range(7)]
        fields += [(7, 2, 1 << (seat + 7)), (12, port, mask), (13, 2, 1 << (seat - 1))]
        pads[seat] = {}
        for name, (slot, expected_port, expected_bit) in zip(NAMES, fields):
            entry = (seat - 1) * 14 + slot
            p, bit, code = struct.unpack_from("<HHI", data, entry * 8)
            if (p, bit) != (expected_port, expected_bit):
                raise ValueError(f"unknown PGM record P{seat}.{name}")
            pads[seat][name] = device(code)
        for slot in range(8, 12):
            _, bit, code = struct.unpack_from("<HHI", data, ((seat - 1) * 14 + slot) * 8)
            if bit or code:
                raise ValueError("unexpected extra PGM control")
    for offset, bit, expected in ((56, 16, "F2"), (57, 32, "F1")):
        p, b, code = struct.unpack_from("<HHI", data, offset * 8)
        if (p, b, device(code)) != (2, bit, expected):
            raise ValueError("unexpected test/service assignment")
    return pads


def game_directory(rev, explicit=None):
    """Use an explicit directory, the selected edition's variable, or the working directory."""
    if explicit is not None:
        return Path(explicit).expanduser()
    return Path(os.environ.get(GAME_DIR_ENV[rev]) or ".").expanduser()


def inspect(root, rev):
    path = root / "Config" / (ROMS[rev] + ".DAT")
    if not path.is_file():
        raise ValueError(f"{path.name} missing. Set --game-dir or {GAME_DIR_ENV[rev]} for revision {rev}, or use --offline")
    config = chunks(path, b"CFG2")
    source = "Config/" + path.name
    data = config.get(b"#INP")
    if data is None:
        source = "default.cfg (PGM fallback)"
        data = chunks(root / "default.cfg", b"KDEF").get(b"PGM ")
    extra, warnings = {}, []
    for tag, label in ((b"HOTK", "Hotkey"), (b"MACR", "Macro")):
        if tag not in config:
            warnings.append(f"{label} assignments unknown. Verify all players in Nebula")
            continue
        block = config[tag]
        if len(block) != 292 or any(block[288:]):
            raise ValueError(f"unsupported {label} layout")
        for i, (code,) in enumerate(struct.iter_unpack("<I", block[:288])):
            if code:
                extra[f"P{i // 18 + 1}.{label}{i % 18 + 1}"] = device(code)
    auto = config.get(b"AUTO")
    if auto is None:
        warnings.append("Check Auto in Nebula")
    elif len(auto) != 58 or any(auto):
        raise ValueError("check Auto settings before planning timed actions")
    return source, pgm(data), extra, warnings


def conflicts(pads, extra):
    owners = defaultdict(list)
    for seat, pad in pads.items():
        for name, key in pad.items():
            owners[key].append(f"P{seat}.{name}")
    for name, key in extra.items():
        owners[key].append(name)
    # Reserve both local shortcut sets, including the classic 2P Delete shortcut.
    for key in set(owners) & {"h", "i", "Delete"}:
        if key not in extra.values():
            owners[key].append("reserved local shortcut")
    for key in set(owners) & RESERVED:
        owners[key].append("emulator")
    return {key: names for key, names in sorted(owners.items()) if len(names) > 1}


# Steps describe the whole desired held set, not a sequence of independent taps.
# All durations are calibration seeds in ms, never guarantees of frame accuracy.
PLANS = {
    "forward-hit": [("f A", 75)],
    "air-down": [("B", 65), ("", 100), ("down A", 70)],
    "jump-hit": [("B", 65), ("", 100), ("A", 70)],
    "hop": [("f B", 75)],
    "dash": [("f", 55), ("", 45), ("f", 145)],
    "attack": [("A", 70)],
    "attack3": [("A", 65), ("", 65), ("A", 65), ("", 65), ("A", 65)],
    "jump": [("B", 75)],
    "guard": [("f C", 175)],
    "crouch": [("down B", 85)],
    "advance": [("f", 175)],
    "retreat": [("b", 150)],
    "up": [("up", 105)],
    "down": [("down", 105)],
    "dash-hit": [("f", 55), ("", 45), ("f", 65), ("f A", 65)],
    "slash": [("down", 50), ("down f", 50), ("f A", 65)],
    "rise": [("down", 60), ("up A", 65)],
    "super1": [("down", 50), ("down f", 50), ("f D", 65)],
    "super2": [("b", 55), ("f D", 65)],
    "super3": [("down", 60), ("up D", 65)],
}


# Arcade notation. The same physical direction can be used by different heroes.
PLANS.update({
    "attack2": PLANS["attack3"][:3],
    "attack4": PLANS["attack3"] + [("", 65), ("A", 65)],
    "6A": PLANS["forward-hit"], "66A": PLANS["dash-hit"],
    "236A": PLANS["slash"], "28A": PLANS["rise"],
    "236D": PLANS["super1"], "46D": PLANS["super2"], "28D": PLANS["super3"],
    "236B": [("down", 50), ("down f", 50), ("f B", 65)],
    "46B": [("b", 55), ("f B", 65)], "28B": [("down", 60), ("up B", 65)],
    "82B": [("up", 60), ("down B", 65)],
    "41236B": [("b", 50), ("b down", 50), ("down", 50), ("down f", 50), ("f B", 65)],
})
PLUS_ONLY = {"236B", "46B", "28B", "82B", "41236B"}
BASE_ONLY = {"super1", "super2", "super3", "236D", "46D", "28D"}
PLUS_ROSTER = {"cn": ("BD", "<<CC>"), "hk": ("CD", ">BBB<"),
               "tw": ("BC", "<D>D<"), "en": ("CD", "B<B>B"), "jp": ("BD", "<<<>C")}


def check_move(action, rev):
    if action in (BASE_ONLY if rev == "204" else PLUS_ONLY):
        raise ValueError("main-character special belongs to the other version")


def plan(keys, action, face):
    bindings = dict(keys, f=keys[face], b=keys["left" if face == "right" else "right"])
    return [{"hold": [bindings[k] for k in chord.split()], "ms": ms}
            for chord, ms in PLANS[action] + [("", 0)]]


# Absolute directions ^ v < >. Only classic codes hold P1 Start.
CODES = {
    "cn": ("DBDCCBDB^v", "CDBBCD^v^v", "BCD^v<<>CD", "BBBCDCBBvv"),
    "tw": ("^^BDCBD<<B", "^^CDDB<><>", "DCB^vDC^^B", "^^vvB>BCCD"),
    "en": ("^^vvBBCCBC", "BCDDCC<<>>", "CCBBDBBD^^", "<>BCDBBC<>"),
    "jp": ("BCDBCD<>CD", "^>v<DBBBCB", "<><>BBCDDD", "^v<>BBB<>C"),
}
HEROES = ("kongming", "diaochan", "pangtong", "sunquan")


# China 204 only. The cursor must already be at this portrait, before confirming.
BONUS = {"wood": "普通庞统", "elephant": "莽张飞", "halberd": "普通马超"}


def unlock(keys, hero, region):
    if hero in BONUS:
        steps = []
        for _ in range(6):
            steps.extend([{"hold": [keys[k] for k in "BCD"], "ms": 67}, {"hold": [], "ms": 67}])
        return steps + [{"hold": [], "ms": 0}]
    if hero == "roster":
        held, code = PLUS_ROSTER[region]
        base = [keys[k] for k in held]
    else:
        code = CODES[region][HEROES.index(hero)]
        base = [keys["start"]]
    names = {"^": "up", "v": "down", "<": "left", ">": "right"}
    # The China 204 roster was reproduced with four 60 Hz frames per phase.
    warm, press, release = (67, 67, 67) if (hero, region) == ("roster", "cn") else (75, 70, 55)
    steps = [{"hold": base, "ms": warm}]
    for symbol in code:
        key = keys[names.get(symbol, symbol)]
        steps.extend([{"hold": base + [key], "ms": press}, {"hold": base, "ms": release}])
    return steps + [{"hold": [], "ms": 0}]


def simultaneous(tracks):
    """Merge only the declared player holds. A release never clears another track."""
    changes = defaultdict(dict)
    for seat, steps in tracks.items():
        now = 0
        for step in steps:
            changes[now][seat] = step["hold"]
            now += step["ms"]
    held, result = {}, []
    times = sorted(changes)
    for when, until in zip(times, times[1:] + [times[-1]]):
        held.update(changes[when])
        keys = [key for seat in sorted(held) for key in held[seat]]
        if len(keys) != len(set(keys)):
            raise ValueError("overlapping input owners")
        result.append({"hold": keys, "ms": until - when})
    if result[-1]["hold"]:
        raise ValueError("missing final release")
    return result


def team_plan(pads, requests, rev):
    tracks = {}
    for request in requests:
        parts = request.split(":")
        if len(parts) != 3 or parts[0] not in ("1", "2", "3", "4"):
            raise ValueError("team entries must be seat:move:face")
        seat, action, facing = int(parts[0]), parts[1], parts[2]
        if seat in tracks:
            raise ValueError(f"two actions assigned to P{seat}")
        if action not in PLANS or facing not in ("right", "left"):
            raise ValueError(f"bad move or facing in {request}")
        check_move(action, rev)
        tracks[seat] = plan(pads[seat], action, facing)
    return simultaneous(tracks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-dir", type=Path,
                        help="Nebula folder. Defaults to KOV2_GAME_DIR (204) or KOV2_CLASSIC_DIR (100/106), then the current directory")
    parser.add_argument("--rev", choices=ROMS, default="204")
    profiles = parser.add_mutually_exclusive_group()
    profiles.add_argument("--preset", type=int, choices=SEATS, nargs="+",
                          help="Preview these keyboard layouts over saved settings")
    profiles.add_argument("--offline", action="store_true",
                          help="Preview the four bundled keyboard layouts only")
    parser.add_argument("--keyboard-only", action="store_true",
                        help="Reject plans requiring a gamepad")
    parser.add_argument("--key-limit", type=int, help="Reject plans exceeding this concurrent keyboard limit")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--move", choices=PLANS)
    actions.add_argument("--team", nargs="+", metavar="P:MOVE:FACE")
    actions.add_argument("--unlock", choices=HEROES + ("roster",) + tuple(BONUS), help="P1-only title-specific select sequence")
    parser.add_argument("--seat", type=int, choices=SEATS, help="Player for --move, default 1")
    parser.add_argument("--face", choices=("left", "right"))
    parser.add_argument("--region", choices=PLUS_ROSTER, help="Language of game, required for --unlock")
    args = parser.parse_args()
    if bool(args.face) != bool(args.move) or (args.seat and not args.move):
        parser.error("use --move and --face together. --seat applies only to --move")
    if bool(args.region) != bool(args.unlock):
        parser.error("use --unlock and --region together")
    if args.unlock and ((args.rev == "204") != (args.unlock not in HEROES)):
        parser.error("204 uses --unlock roster or a bonus. 100/106 use the individual character name")
    if args.unlock in BONUS and args.region != "cn":
        parser.error("bonus plans require --region cn")
    if args.region == "hk" and args.rev != "204":
        parser.error("hk is only included for the 204 roster")
    if args.key_limit is not None and args.key_limit < 1:
        parser.error("--key-limit must be positive")
    try:
        if args.offline:
            source, pads, extra = "bundled .key only", {}, {}
            warnings = ["No saved settings checked. Verify all bindings, macros, hotkeys and Auto"]
        else:
            args.game_dir = game_directory(args.rev, args.game_dir)
            source, pads, extra, warnings = inspect(args.game_dir, args.rev)
        overlay = list(SEATS) if args.offline else (args.preset or [])
        if len(set(overlay)) != len(overlay):
            raise ValueError("duplicate seat in --preset")
        for seat in overlay:
            pads[seat] = preset(seat)
            if not args.offline:
                installed = args.game_dir / "Config"
                if not (installed / f"KOV2-AI-P{seat}.key").is_file():
                    warnings.append(f"P{seat} preset not installed. Using bundled preview only")
                elif preset(seat, installed) != pads[seat]:
                    raise ValueError(f"P{seat} installed layout differs from the bundled one")
        if overlay:
            warnings.append("Preview only. Layouts have NOT been activated")
        issues = conflicts(pads, extra)
        result = {
            "revision": args.rev, "romset": ROMS.get(args.rev), "source": source, "preview_seats": overlay,
            "pads": pads, "extra": extra, "conflicts": issues,
            "warnings": warnings, "verify_in_nebula": True, "sends_input": False,
        }
        if issues:
            print(json.dumps(result, indent=2))
            parser.exit(2, "Binding conflicts. No plan produced\n")
        if args.move:
            check_move(args.move, args.rev)
            seat = args.seat or 1
            result.update(seat=seat, move=args.move, facing=args.face,
                          steps=plan(pads[seat], args.move, args.face))
        elif args.team:
            result.update(team=args.team, steps=team_plan(pads, args.team, args.rev))
        elif args.unlock:
            result.update(seat=1, unlock=args.unlock, region=args.region,
                          steps=unlock(pads[1], args.unlock, args.region))
            if args.unlock in BONUS:
                result.update(screen="character select", cursor=BONUS[args.unlock],
                              check="Confirm that the countdown resets to 9 before moving on")
            elif args.unlock == "roster":
                result.update(screen="SELECT MODE")
                if args.region == "cn":
                    result.update(check="Confirm 18 ROLES on N before selecting the mode")
            else:
                result.update(screen="character select")
            if args.rev == "204" and args.region == "cn":
                result["selection"] = dict(modes=["N", "R", "C"], skip=["E"],
                                           before_confirm=list(BONUS), players=[1, 2, 3, 4])
        if "steps" in result:
            steps = result["steps"]
            devices = sorted({k.split(".")[0] for s in steps for k in s["hold"] if k.startswith("Joy")})
            if devices and args.keyboard_only:
                raise ValueError("needs " + ", ".join(devices) + ". Check the actual device bindings")
            peak = max(sum(not k.startswith("Joy") for k in s["hold"]) for s in steps)
            if args.key_limit is not None and peak > args.key_limit:
                raise ValueError(f"needs {peak} keyboard keys at once, exceeds --key-limit")
            result.update(peak_keyboard=peak, needs_pads=devices,
                          duration_ms=sum(s["ms"] for s in steps))
    except (OSError, zlib.error, ValueError) as error:
        parser.error(f"{error}. Verify Game > Control config. No plan produced")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
