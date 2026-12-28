"""Read one native China 204 C-mode 448x224 BGRX frame. Observation only.

The large SCORE on the battle panel is a stage bonus, not the total.
Unknown layouts, incomplete glyphs and most fades intentionally yield None.
"""

import sys
from array import array
from zlib import crc32

WIDTH, HEIGHT = 448, 224
# Fingerprints are CRCs of binary colour-membership masks, not whole screens.
# Static 1P C bonus cards, personal records and both ranking pages use the
# same digit strokes but different spacing and two different gold palettes.
_GOLD = frozenset((0xFFEF42, 0xFFB508, 0xF7E739, 0xF7AD00))
_DIGITS = {
    v: i
    for i, v in enumerate(
        (
            0x42A31825,
            0x74B8B2CC,
            0x26779D27,
            0xA64100CB,
            0x255F7B34,
            0x3E3FE69A,
            0x5A4BE91B,
            0x1E45CA8A,
            0x2546BFAD,
            0xC7762CB1,
        )
    )
}
_CLEAR = crc32(bytes(120))
_LETTERS = frozenset((0xADADFF, 0xA5A5F7))
_TITLE = frozenset((0xF7E7B5, 0xDEB584, 0xB58C52))
_GREYS = frozenset((0xDEDEDE, 0x9C9C9C, 0x949494, 0xB5B5B5, 0xC6C6C6, 0xF7F7F7))
# Paired black masks for the heading and the staff names underneath.
_CREDITS = {
    0x1BFC5F09: 0x9D415885,
    0xFB73DDF2: 0x91EA8F25,
    0xCFD011DA: 0xCDB28E57,
    0xAFD15FE8: 0xA4653C44,
    0xAD2772AB: 0xE5C140E1,
    0x5EA11416: 0xEE5B7177,
    0xA672FFAA: 0xC06C9E20,
}


def _mask(pixels, x, y, w, h, colors):
    return crc32(
        bytes(
            (pixels[k] & 0xFFFFFF) in colors
            for edge in range(y * WIDTH + x, (y + h) * WIDTH + x, WIDTH)
            for k in range(edge, edge + w)
        )
    )


def _number(pixels, right, top, step, places):
    """Read contiguous right-aligned digits. Reject a hole, partial or leading 0."""
    result = digits = 0
    last = None
    empty = False
    for i in range(places):
        code = _mask(pixels, right - i * step + 1, top + 2, 10, 12, _GOLD)
        if code == _CLEAR:
            empty = True
            continue
        if empty or code not in _DIGITS:
            return None
        last = _DIGITS[code]
        digits += 1
        result += last * 10**i
    if last is None or (last == 0 and digits > 1):
        return None
    return result


def _ranking(pixels):
    first = {0xC48B0CEF: 1, 0xCC1D4A99: 6}.get(_mask(pixels, 18, 36, 39, 30, {0xF7F700}))
    if first is None:
        return None
    scores = [_number(pixels, 382, 46 + 32 * i, 14, 10) for i in range(5)]
    if None in scores or any(a < b for a, b in zip(scores, scores[1:])):
        return None
    return dict(kind="ranking", first_rank=first, scores=scores)


def observe(screen):
    """Accept raw framebuffer bytes from g.screen(), never a PNG or resized view.

    This is a single-frame visual cue, not a judgment about victory or whose
    score is shown on a leaderboard. Match the caller's own score separately.
    """
    if not isinstance(screen, (bytes, bytearray, memoryview)):
        return None
    view = memoryview(screen)
    if view.nbytes != WIDTH * HEIGHT * 4 or not view.c_contiguous:
        return None
    pixels = view.cast("B").cast("I")
    if sys.byteorder != "little":
        pixels = array("I", pixels)
        pixels.byteswap()

    def rgb(x, y):
        return pixels[y * WIDTH + x] & 0xFFFFFF

    if (
        rgb(138, 8) in _LETTERS
        and rgb(139, 48) in _LETTERS
        and _mask(pixels, 136, 8, 80, 14, _LETTERS) == 0x13BD7E78
        and _mask(pixels, 136, 48, 80, 14, _LETTERS) == 0x79F9488F
    ):
        bonus = _number(pixels, 204, 25, 12, 9)
        combo = _number(pixels, 204, 65, 12, 4)
        if bonus is not None and combo is not None:
            return dict(kind="bonus", bonus=bonus, combo=combo)
        return None
    if (
        rgb(165, 4) in _TITLE
        and rgb(212, 13) in _TITLE
        and _mask(pixels, 140, 0, 168, 35, _TITLE) == 0x793416D0
    ):
        if (
            _mask(pixels, 16, 136, 80, 14, _LETTERS) == 0xDBC55A20
            and _mask(pixels, 16, 160, 80, 14, _LETTERS) == 0xF87679A9
        ):
            total = _number(pixels, 254, 136, 14, 10)
            combo = _number(pixels, 254, 160, 14, 4)
            if total is not None and combo is not None:
                return dict(kind="personal", total=total, combo=combo)
            return None
        return _ranking(pixels)
    if (
        rgb(56, 192) == 0x949494
        and rgb(335, 198) == 0xF7F7F7
        and _mask(pixels, 56, 192, 336, 16, _GREYS) == 0x7C43056A
    ):
        return dict(kind="thanks")
    if (
        rgb(49, 183) == 0xFFFFFF
        and rgb(115, 186) == 0x003100
        and _mask(pixels, 40, 180, 91, 24, {0xFFFFFF, 0x003100}) == 0x67C5F447
    ):
        return dict(kind="name_entry")
    if (
        rgb(204, 82) == 0xFF9C00
        and rgb(229, 100) == 0xFFFF00
        and _mask(pixels, 153, 79, 133, 78, {0xFFFF00, 0xFFC600, 0xFF9C00}) == 0x7DA790BE
    ):
        return dict(kind="slash")
    if rgb(251, 40) and rgb(219, 53) and not (rgb(0, 0) or rgb(447, 0) or rgb(0, 223) or rgb(447, 223)):
        title = _mask(pixels, 110, 25, 230, 38, {0})
        if title in _CREDITS and _mask(pixels, 112, 67, 225, 100, {0}) == _CREDITS[title]:
            return dict(kind="credits")
    return None
