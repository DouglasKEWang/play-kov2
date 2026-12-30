import unittest

if __package__:
    from .lane_escape import DOWN, UP, LaneEscape
    from .pgm import A, C
else:
    from lane_escape import DOWN, UP, LaneEscape
    from pgm import A, C


class LaneEscapeTests(unittest.TestCase):
    threat = (2, 3, 63, 4, 10)

    def setUp(self):
        self.dodge = LaneEscape()

    def attempt(self, f, key=UP, y=189):
        return self.dodge.step(f, key, y, self.threat)

    def test_one_missed_step_and_then_motion_is_not_a_wall(self):
        self.assertEqual([self.attempt(i, UP, y) for i, y in enumerate((189, 189, 188, 188, 186))],
                         [UP] * 5)

    def test_both_edges_and_no_bounce_towards_attack(self):
        for initial, turn, sign in ((UP, DOWN, 1), (DOWN, UP, -1)):
            self.assertEqual([self.attempt(i, initial) for i in range(3)], [initial, initial, turn])
            self.assertEqual(self.attempt(3, turn, 189 + sign), turn)
            self.assertEqual(self.attempt(4, initial, 189 + 2*sign), turn)

    def test_target_and_frame_gap_end_the_dodge(self):
        self.assertEqual([self.attempt(i) for i in range(3)], [UP, UP, DOWN])
        for other in ((1, 3, 63, 4, 10), (2, 2, 63, 4, 10), (2, 3, 58, 4, 10), (2, 3, 63, 5, 0)):
            self.assertEqual(self.dodge.step(3, UP, 189, other), UP)
            self.assertEqual([self.attempt(i) for i in range(3)], [UP, UP, DOWN])
        self.assertEqual(self.attempt(4), UP)

    def test_neutral_attack_guard_or_missing_position_unlock_immediately(self):
        for key in (0, A, UP | C, DOWN | A):
            self.assertEqual([self.attempt(i) for i in range(3)], [UP, UP, DOWN])
            self.assertEqual(self.attempt(3, key), key)
            self.assertEqual(self.attempt(4), UP)
        self.assertEqual(self.attempt(5), UP)
        self.assertEqual(self.attempt(6, y=None), UP)
        self.assertEqual(self.dodge.step(7, UP, 189, None), UP)
        self.assertEqual(self.attempt(8), UP)
