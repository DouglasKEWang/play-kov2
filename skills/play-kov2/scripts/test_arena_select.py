import unittest

if __package__:
    from .arena_select import GRID, ONE, TWO, POS, pgm, go, locate, itinerary
else:
    from arena_select import GRID, ONE, TWO, POS, pgm, go, locate, itinerary


def loc(p):
    r, c = p
    return (c * 40 + 80, r * 39 + 51, 32, 32, 14, 0, 1088501)


def check(start, double, skip=False):
    at = start
    picked = []

    def read():
        return locate([loc(at)])

    def tap(k):
        nonlocal at
        if k == pgm.A:
            assert GRID[at[0]][at[1]] not in picked
            picked.append(GRID[at[0]][at[1]])
            if len(picked) < len(POS):
                y, x = at
                for j in range(1, 22):
                    i = list(POS)[(list(POS).index(GRID[y][x]) + j) % 20]
                    if i not in picked:
                        at = POS[i]
                        break
            return
        dy, dx = {pgm.UP: (-1, 0), pgm.DOWN: (1, 0), pgm.LEFT: (0, -1), pgm.RIGHT: (0, 1)}[k]
        r, c = at
        for shift in range(1, 10):
            p = ((r + dy * shift) % 3, (c + dx * shift) % len(GRID[r]))
            if p not in POS.values():
                continue
            if skip and GRID[p[0]][p[1]] in picked:
                continue
            at = p
            break

    seq = sum(itinerary(double), ())
    for i in seq:
        go(read, tap, i)
    assert tuple(picked) == seq


class Controls(unittest.TestCase):
    def test_both_formats_together_cover_every_manual_opponent(self):
        self.assertEqual(set(ONE) | set(TWO), set(POS))
        self.assertEqual(set(ONE) & set(TWO), {30, 26, 39, 44})

    def test_refuse_missing_repeated_and_unknown_targets(self):
        for order in [(1,) * 8, (26,) * 8, ONE[:-1], ONE + (44,), ONE[1:] + ("31",), ONE[1:] + (73,)]:
            with self.assertRaises(ValueError):
                itinerary(False, order)

    def test_unique_cursor_inside_the_grid(self):
        for rows in ([], [loc((0, 0)), loc((0, 1))], [loc((-1, 1))], [loc((3, 1))]):
            with self.assertRaises(RuntimeError):
                locate(rows)

    def test_walk_from_every_initial_cell_with_and_without_skips(self):
        for start in POS.values():
            for double in (False, True):
                for skip in (False, True):
                    with self.subTest(start=start, double=double, skip=skip):
                        check(start, double, skip)
