"""Shared China 204 selection logic. Apply before confirming any heroes."""
ITEMS = ("令旗", "虎符", "真方天画戟")
CURSORS = ("普通庞统", "莽张飞", "普通马超")
MODES = {"E": "简单任务", "N": "一般任务", "R": "专家排名", "C": "武将对战"}
BCD = ((4, "b+c+d"), (4,))
CODE = BCD * 6


def groups(players, *, partner="zhao", mode="N"):
    """Return three (cursor path, chord sequence) pairs from the blue page.

    2P can move to 血赵云 or 普通庞统 or stay on the initial portrait.
    In 3P/4P the extra cursors remove portraits from the horizontal walk.
    """
    if (type(players) is not int or not 1 <= players <= 4 or not isinstance(mode, str) or mode not in MODES
            or partner not in ("zhao", "pang", "stay") or players != 2 and partner != "zhao"):
        raise ValueError("请核对选人模式、人数和队友光标")
    if mode == "E":
        return ()
    compact = players == 1 or partner == "stay"
    beat = 8 if compact else 12 if players >= 3 else 16

    def path(*directions):
        return tuple(step for key in directions for step in ((4, key), (beat-4,)))

    if compact:
        first = path("right", "right", "right")
    elif players >= 3:
        first = ((4, "right", "left"), (8,), (4, "right" if players == 3 else "", "up"), (8,))
    elif partner == "pang":
        first = ((4, "right", "left"), (12,)) * 3
    else:
        first = ((4, "right", "left"), (12,), (4, "right"), (4,), (4, "", "up"),
                 (4,), (4, "right"), (12,))
    # In 4P the ordinary 张飞 portrait is occupied. Change rows before moving left.
    second = path("up", "left") if players == 4 else path("left", "up")
    if partner == "pang":
        second = ((4, "left", "left"), (12,), (4, "up", "left"), (12,))
    presses = ((3, "b+c+d"), (3,)) * 6 if compact else CODE
    return tuple((moves, presses) for moves in (first, second, path("right", "right", "up")))


def sequence(players, **kwargs):
    return tuple(step for moves, presses in groups(players, **kwargs) for step in moves + presses)


def unlocked(ram):
    return [name for name, pos in zip(ITEMS, (0x139F0, 0x139EE, 0x139EC))
            if ram[pos:pos+2] == b"\x00\xff"]


def verify(f, ram, count=3):
    if type(count) is not int or not 1 <= count <= len(ITEMS):
        raise ValueError("需核对一至三条选人密令")
    expected = list(ITEMS[:count])
    names = unlocked(ram)
    if names != expected:
        raise RuntimeError(f"选人 F{f} 隐藏物品开启标记不符，预期 {expected}，读到 {names}")


def solo(g, position):
    """Start at ordinary 关羽. End on a selected portrait without confirming."""
    if type(position) is not int or not 0 <= position < 18:
        raise ValueError("单人选人位置超出十八将范围")
    for i, (moves, presses) in enumerate(groups(1), 1):
        for row in moves + presses:
            g.step(*row)
        verify(g.frame, g.ram(), i)
    row, column = divmod(position, 9)
    # After the third code the cursor is on ordinary 马超, column 4.
    for key in ["up"] * row + ["left" if column < 4 else "right"] * abs(column-4):
        g.step(4, key)
        g.step(8)
    verify(g.frame, g.ram())


def timer(rows):
    """The nine-hero E page places the digit 80 px above the 18-hero page."""
    digits = [9-(0x680461-shape)//0x34 for x, y, w, h, pal, flip, shape in rows
              if y in (25, 105) and (x, w, h, pal, flip) == (204, 32, 24, 7, 0)
              and shape in range(0x68028D, 0x680462, 0x34)]
    return digits[0] if len(digits) == 1 else None
