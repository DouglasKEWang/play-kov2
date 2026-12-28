"""Single-seat opponent menu, grounded in the current cursor. This code never drives combat."""

from collections import deque
from zlib import crc32

if __package__:
    from . import spar
    from .fbarr import pgm, kov2_state
    from .fbarr.boss_guard import GRID, NAMES
else:
    import spar
    from fbarr import pgm, kov2_state
    from fbarr.boss_guard import GRID, NAMES

ONE = (30, 26, 29, 32, 39, 44, 22, 9)
TWO = (30, 36, 26, 35, 24, 38, 41, 45, 39, 31, 44, 23, 43, 37, 28, 33)
POS = {r: (y, x) for y, row in enumerate(GRID) for x, r in enumerate(row)}
DIRECTIONS = pgm.UP, pgm.DOWN, pgm.LEFT, pgm.RIGHT


def itinerary(double, order=None):
    plan = tuple(order) if order is not None else TWO if double else ONE
    if (
        type(double) is not bool
        or len(plan) != (16 if double else 8)
        or any(type(r) is not int or r not in POS for r in plan)
        or len(set(plan)) != len(plan)
    ):
        raise ValueError("检查赛制和首领序列，每人只能手选一次")
    count = 1 + int(double)
    return tuple(plan[j : j + count] for j in range(0, len(plan), count))


def locate(rows):
    boxes = [(x, y) for x, y, w, h, pal, flip, code in rows if code == 1088501]
    if len(boxes) != 1:
        raise RuntimeError("无法唯一确定光标，停止选将")
    x, y = boxes[0]
    at = (y - 51) // 39, (x - 80) // 40
    if at not in POS.values():
        raise RuntimeError(f"光标超出手选区域 {x}, {y}")
    return at


def prefer(at, goal):
    y, x = at
    row, col = goal
    options = []
    if row > y:
        options.append(pgm.DOWN)
    elif row < y and (row or x < len(GRID[0])):
        options.append(pgm.UP)
    if col != x:
        options.append(pgm.RIGHT if col > x else pgm.LEFT)
    return tuple(dict.fromkeys((*options, *DIRECTIONS)))


def advance(edges, at, goal):
    # Learn actual transitions within this selection only. An accepted
    # portrait changes which cells can be reached at the next selection.
    queue, seen = deque([(at, None)]), {at}
    while queue:
        node, first = queue.popleft()
        for key in prefer(node, goal):
            action = key if first is None else first
            if (node, key) not in edges:
                return action
            other = edges[node, key]
            if other == goal:
                return action
            if other not in seen:
                queue.append((other, action))
                seen.add(other)
    raise RuntimeError("已查明当前可达格，无法抵达目标首领")


def go(read, tap, role):
    goal, edges = POS[role], {}
    here = read()
    for count in range(41):
        if here == goal:
            tap(pgm.A)
            return count
        if count == 40:
            break
        key = advance(edges, here, goal)
        tap(key)
        new = read()
        edges[here, key] = new
        here = new
    raise RuntimeError(f"选将步数超限，未选到{NAMES[role]}")


def select(g, name, double, order=None, notify=None):
    itinerary8 = itinerary(double, order)
    team = spar.lineup([name])
    goal = (spar.PORTRAITS[team[0]][:2],)
    spar.selection_check.enter(g, 1, "C")
    proofs = []
    for n, (moves, chord) in enumerate(spar.selection.groups(1), 1):
        for block in moves + chord:
            g.step(*block)
        spar.selection.verify(g.frame, g.ram(), n)
        proofs.append(g.frame)
    g.step(12)
    for _ in range(26):
        here = spar._positions(g, 1)
        if here == goal:
            break
        seat, key = spar._shift(here, goal)
        if seat != 0:
            raise RuntimeError("1P 之外出现选人输入")
        g.step(4, key)
        g.step(8)
    else:
        raise RuntimeError("角色选取未确认")
    spar.challenge.confirm(g, 1, double)
    screen = f"{crc32(g.screen()):08X}"
    picks = []
    if notify:
        notify("menu", g.frame, screen)

    def read():
        return locate(kov2_state.read_ram(g.ram(), sprites=True)["sprites"])

    def tap(pad):
        g.step(4, pad)
        g.step(5)

    for duo in itinerary8:
        for role in duo:
            steps = go(read, tap, role)
            picks.append(dict(frame=g.frame, cursor=POS[role], role=role, steps=steps))
            if notify:
                notify("pick", g.frame, picks[-1])
    g.step(100)
    for _ in range(4):
        g.step(4, pgm.A)
        g.step(24)
    g.step(130)
    return dict(
        name=team[0],
        player=spar.PORTRAITS[team[0]][2],
        checks=proofs,
        menu=screen,
        pairs=itinerary8,
        picks=picks,
        floor=g.frame,
    )
