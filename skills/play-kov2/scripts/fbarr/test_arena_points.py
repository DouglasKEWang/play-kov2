if __package__:
    from .arena_points import Points
else:
    from arena_points import Points
import unittest


class TestAwards(unittest.TestCase):
    def setUp(self):
        self.points = Points()
        self.points.begin(1)
        self.points.observe(1, 0)
        self.points.observe(3, 11500, down=True)
        self.points.observe(4, 19500, down=True)  # picked a score-only object

    def bonus(self, f, score, value, combo=9):
        self.points.observe(
            f, score, sampled=True, down=True, screen={"kind": "bonus", "bonus": value, "combo": combo}
        )

    def test_confirmed_requires_both_total_and_stable_bonus(self):
        self.bonus(8, 19500, 0, 0)
        self.bonus(11, 19500, 34500)
        self.bonus(14, 105000, 85500)
        self.assertIsNone(self.points.latest.settled)
        self.bonus(17, 105000, 85500)
        self.assertEqual(self.points.latest.before, 19500)
        self.assertEqual(self.points.latest.bonus, 85500)
        self.assertEqual(self.points.latest.on_clear, 11500)
        self.assertEqual(self.points.latest.settled, 17)
        self.points.observe(20, None, sampled=True, down=True, screen=dict(kind="ranking", scores=[105000]))
        self.assertFalse(self.points.confirmed)
        self.points.observe(23, None, sampled=True, down=True, screen=dict(kind="personal", total=105000))
        self.assertTrue(self.points.confirmed)

    def test_flash_or_missing_balance_breaks_confirmation(self):
        self.bonus(8, 105000, 85500)
        self.points.observe(11, 105000, sampled=True, down=True)
        self.bonus(14, 105000, 85500)
        self.bonus(17, None, 85500)
        self.bonus(20, 105000, 85500)
        self.bonus(23, 105000, 88000)
        self.bonus(26, 105000, 88000)
        self.assertIsNone(self.points.latest.settled)

    def test_not_counted_before_the_kill_or_after_a_return(self):
        self.bonus(8, 19500, 8000)
        self.bonus(11, 19500, 8000)
        self.points.observe(14, 19600)
        self.assertIsNone(self.points.latest.settled)
        self.assertIsNone(self.points.latest.defeated)
        self.assertIn("resumed_after_zero", self.points.latest.flags)

    def test_reset_never_confirms(self):
        self.bonus(8, 100, 100)
        self.bonus(11, 19510, 10)
        self.bonus(14, 19510, 10)
        self.assertIsNone(self.points.latest.settled)

    def test_two_pictures_and_actual_personal_score(self):
        self.bonus(8, 105000, 85500)
        with self.assertRaises(ValueError):
            self.bonus(8, 105000, 85500)
        self.bonus(11, 105000, 85500)
        self.points.observe(14, None, sampled=True, down=True, screen=dict(kind="personal", total=105900))
        self.assertFalse(self.points.confirmed)
