"""Only record a meal on the verified HP change, even across the crane entrance."""
import io
import unittest
from types import SimpleNamespace

if __package__:
    from .live_duo import Controller
    from .live_review import Review
else:
    from live_duo import Controller
    from live_review import Review


class MealReviewTests(unittest.TestCase):
    def test_action_alone_and_post_fight_food_are_not_counted_as_the_meal(self):
        game, stream = Controller(), io.StringIO()
        review = Review(stream)
        s = dict(chapter=6, phase_byte=2, section_signal=4, players={}, drops=[],
                 observed_hero_hp={1: 3, 2: 52})
        game.crane_meal = SimpleNamespace(receipt=None)
        review.observe(140, s, game, (0, 0))
        self.assertNotIn("包子", stream.getvalue())
        s.update(section_signal=5, observed_hero_hp={1: 37, 2: 52})
        game.crane_meal.receipt = 159, 1, 3, 37
        notes = review.observe(159, s, game, (0, 0))
        self.assertIn("1P 拾取左慈进场前出现的包子，体力 3 → 37", notes)
        self.assertNotIn("1P 体力 3 → 37", notes)
        s.update(observed_hero_hp={1: 37, 2: 90})
        self.assertIn("2P 体力 52 → 90", review.observe(400, s, game, (0, 0)))
        self.assertEqual(stream.getvalue().count("包子"), 1)
