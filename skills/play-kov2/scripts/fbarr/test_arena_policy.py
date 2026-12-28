import unittest

if __package__:
    from .arena_policy import readings, validate, MOVES, DRINK, RESERVE
    from .arena_short import masks
    from .pgm import COIN, START, D
else:
    from arena_policy import readings, validate, MOVES, DRINK, RESERVE
    from arena_short import masks
    from pgm import COIN, START, D

ROW = ["0x024C", 2, 5, 116, 110, 166, 2, 0, 0, 28, 30, 320, 202, 180, 2, 0, 0, "连打"]


class Advice(unittest.TestCase):
    def test_only_one_action_per_observation(self):
        self.assertEqual(len(validate([ROW], 5, False)), 1)
        with self.assertRaises(ValueError):
            validate([ROW, ROW], 5, False)

    def test_valid_hero_and_mode(self):
        for idx, d in ((True, True), (2, 1), (18, False), (-1, False), ("../", True)):
            with self.assertRaises(ValueError):
                readings(idx, d)

    def test_no_programs_or_foreign_bodies(self):
        for i, new in [
            (0, "D"),
            (1, 6),
            (2, 1),
            (3, 0),
            (4, True),
            (7, {}),
            (9, 36),
            (10, 999),
            (11, 0),
            (-1, DRINK),
            (-1, "续币"),
            (-1, []),
        ]:
            row = ROW[:]
            row[i] = new
            with self.assertRaises(ValueError):
                validate([row], 5, False)
        both = ROW[:-1] + ROW[9:]
        with self.assertRaises(ValueError):
            validate([both], 5, True)
        both[17] = 29
        both[18] = 36
        self.assertEqual(len(validate([both], 5, True)), 1)
        with self.assertRaises(ValueError):
            validate([both], 5, False)

    def test_dragon_cannon_is_a_short_observable_hold(self):
        if __package__:
            from .pgm import A, B, RIGHT, LEFT
        else:
            from pgm import A, B, RIGHT, LEFT
        row = ROW[:]
        row[-1] = "续按A"
        with self.assertRaises(ValueError):
            validate([row], 5, False)
        row[2] = 12
        self.assertEqual(len(validate([row], 10, False)), 1)
        for x, front, back in ((150, RIGHT, LEFT), (32, LEFT, RIGHT)):
            target = [(28, (30, 320, x, 190, 2, 0, 0))]
            burst = masks("41236B", row[2:9], target)
            self.assertEqual((burst[0], burst[9], len(burst)), (back, front | B, 30))
            self.assertEqual(burst[10:], (A,) * 20)
            self.assertEqual(masks("续按A", row[2:9], target), (A,) * 24)
            self.assertNotEqual(masks("41236B", ROW[2:9], target), burst)

    def test_deployed_troop_does_not_revive_defeated_boss(self):
        if __package__:
            from .arena_short import scan
        else:
            from arena_short import scan
        people = {i: dict(role=r, form=r, hp=32) for i, r in ((36, 16), (28, 24), (29, 38))}
        motion = {
            i: dict(world_x=x, world_y=190, mode=2, vertical_offset=0)
            for i, x in ((36, 410), (28, 520), (29, 435))
        }
        self.assertEqual([t[1][0] for t in scan(people, motion, (28, 29))[1]], [38, 24])
        people[29].update(role=64, form=64, hp=149)
        self.assertEqual([t[1][0] for t in scan(people, motion, (28, 29))[1]], [24])
        people[28]["hp"] = 0
        self.assertIsNone(scan(people, motion, (28, 29)))

    def test_reserve_only_for_two_heavy_targets(self):
        for pair in (((31, 1056), (39, 1056)), ((42, 704), (40, 1408)), ((46, 1408), (42, 704))):
            for a, b in (pair, pair[::-1]):
                r = ROW[:-1] + ROW[9:]
                r[1], r[3], r[17], r[-1] = 1, 32, 29, RESERVE
                r[10:12] = a
                r[18:20] = b
                self.assertEqual(len(validate([r], 5, True)), 1)
                for i, v in ((1, 0), (1, 2), (3, 129), (11, 300), (19, 300), (10, 30), (18, 30)):
                    bad = list(r)
                    bad[i] = v
                    with self.assertRaises(ValueError):
                        validate([bad], 5, True)

    def test_fresh_axemen_require_available_reserves(self):
        if __package__:
            from .arena_pot import reserve_pair
        else:
            from arena_pot import reserve_pair
        pair = ((39, 1056), (31, 1056))
        for q in (4, 5, 9):
            for order in (pair, pair[::-1]):
                for life in (97, 115, 128):
                    self.assertTrue(reserve_pair(life, order, q))
        for q in (None, 0, 1, 2, 3, 10, True):
            self.assertFalse(reserve_pair(128, pair, q))
        for enemies in (((39, 1055), (31, 1056)), ((40, 1408), (42, 704)), ((31, 1056), (31, 1056))):
            self.assertFalse(reserve_pair(97, enemies, 9))
        self.assertTrue(reserve_pair(96, pair, 2))
        self.assertFalse(reserve_pair(96, pair, 1))

    def test_every_short_move_is_bounded(self):
        for x in (57, 245):
            target = [(28, (30, 320, x, 180, 2, 0, 0))]
            for label in MOVES - {DRINK, RESERVE}:
                pads = masks(label, ROW[2:9], target)
                self.assertTrue(0 < len(pads) <= 30, label)
                self.assertFalse(any(v & (D | START | COIN) for v in pads), label)

    def test_deployed_advice_matches_the_seat(self):
        for i in range(18):
            for pair in (False, True):
                self.assertIsInstance(readings(i, pair), dict)
