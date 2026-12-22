"""Reproduce China M204 N mode and compare independent 2P actions after a native save."""
import argparse
from pathlib import Path
from zlib import crc32

if __package__:
    from .pgm import PGM
else:
    from pgm import PGM

# Each tuple is (frames, P1 buttons, P2 buttons). An omitted seat is released.
# Only valid from a cold boot with v007's older PGM BIOS and the China region.
TITLE = ((1300,), (4, "coin", "coin"), (70,), (4, "start", "start"), (290,),
         (4, "start", "start"), (184,))
ROSTER = tuple((4, "b+d" + extra) for extra in (
    "", "+left", "", "+left", "", "+c", "", "+c", "", "+right", ""
)) + ((4,), (4, "down"), (8,))
JOIN = ((4, "a"), (120,), (4, "", "start"), (146,), (4, "", "start"), (40,))
TO_MA_CHAO = ((4, "right", "left"), (20,), (4, "right", "up"), (20,),
              (4, "right"), (20,), (4, "right"), (20,))
BCD = ((4, "b+c+d"), (4,))
TO_KONGMING = ((4, "left"), (20,)) * 5
TO_BATTLE = ((4, "a", "a"), (355,), (20, "a", "a"), (990,), (6, "a", "a"),
             (72,), (4, "start", "start"), (470,))
STEPS = TITLE + ROSTER + JOIN + TO_MA_CHAO + BCD * 6 + ((60,),) + TO_KONGMING + TO_BATTLE
ROUTE = " ".join(":".join(map(str, step)) for step in STEPS)
# Signatures are full BGRX frame CRCs from this specific setup, never ROM checks or RAM addresses.
CHECKS = {
    1856: (0xe3c6a839, "mode-14"),
    1916: (0x219a711a, "mode-N-18"),
    2330: (0xba78c020, "ma-chao"),
    2378: (0x67532988, "six-presses"),
    2438: (0xdf960447, "timer-nine"),
    2558: (0x73649829, "kongming-red-zhao"),
    4479: (0x207b3f31, "battle"),
}


def start(g, trace=None):
    """Advance a fresh session to chapter 1. Stop at the first unexpected screen."""
    if g.frame != 0 or g.region != 0 or g.fps != 60:
        raise ValueError("Expected a fresh v007 China session at 60 Hz")
    for args in STEPS:
        g.step(*args)
        if g.frame in CHECKS:
            expected, label = CHECKS[g.frame]
            actual = crc32(g.screen())
            if actual != expected:
                raise RuntimeError(f"Stopped at frame {g.frame} ({label}), picture CRC "
                                   f"{actual:08x} differs from reference {expected:08x}. "
                                   "Inspect g.screen() before continuing.")
        if trace is not None:
            trace(g)
    return g.frame


def probe(g, out=None):
    """Run the controls test in a new session. Slots 30 and 31 are used temporarily."""
    if out is not None:
        out = Path(out)
        out.mkdir(exist_ok=False)
    records = {}

    def record(label):
        image = g.screen()
        records[label] = crc32(image)
        if out is not None:
            g.snap(out / f"{g.frame:04d}-{label}.png")
        print(f"{g.frame:4d} {label:20s} {records[label]:08x}", flush=True)

    def trace(_):
        if g.frame in CHECKS:
            record(CHECKS[g.frame][1])
        if g.frame == 2330:
            g.save(31)
            for args in BCD * 5:
                g.step(*args)
            g.step(68)
            record("five-control")
            g.load(31)

    start(g, trace)
    if records["five-control"] != 0x416e1c55:
        raise RuntimeError("The five-press control did not reproduce the expected timer")
    g.step(16, "left", "up+right")
    g.save(30)
    checkpoint = (g.frame, g.screen(), g.ram())
    branches = {}
    for label, button in (("A", "a"), ("B", "b"), ("neutral", ""), ("A-repeat", "a")):
        g.load(30)
        if checkpoint != (g.frame, g.screen(), g.ram()):
            raise RuntimeError("Native restore did not reproduce the checkpoint")
        g.step(4, "", button)
        g.step(10)
        branches[label] = (g.frame, g.screen(), g.ram())
        record(label)
    expected = {"A": 0x1aa8ae07, "B": 0xb4334e50, "neutral": 0xc6b77afb}
    if any(records[label] != value for label, value in expected.items()):
        raise RuntimeError("Unexpected action picture. Check the generated frames.")
    if branches["A"] != branches["A-repeat"]:
        raise RuntimeError("Replayed attack produced a different frame or work RAM")
    g.load(30)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roms", type=Path, help="Directory containing local kov2nd.zip and pgm.zip")
    parser.add_argument("--exe", type=Path, help="Static host built locally or use KOV2_PGM_EXE")
    parser.add_argument("--out", type=Path, help="Optional new local directory for evidence PNGs")
    args = parser.parse_args()
    with PGM(args.roms, region=0, exe=args.exe) as g:
        probe(g, args.out)
        print("OK. Same-frame 2P attack, jump, neutral and native replay verified.")


if __name__ == "__main__":
    main()
