import unittest

if __package__:
    from .arena_rounds import Schedule
else:
    from arena_rounds import Schedule


class League(unittest.TestCase):
    def run_frame(self, *records, **kv):
        self.f += 1
        c = {
            slot: dict(role=role, hp=hp, form=args[0] if args else role)
            for slot, role, hp, *args in records
        }
        m = {slot: dict(mode=2) for slot in c}
        return self.q.observe(self.f, dict(chapter_signal=8, **kv), c, m)

    def setUp(self):
        self.f = 0
        self.q = Schedule(((30, 36), (26, 35)))

    def test_roster_is_proven_as_a_group(self):
        a = (28, 30, 704)
        self.assertTrue(self.run_frame(a).defend)
        self.assertIsNone(self.q.current)
        self.assertIsNone(self.run_frame(a, (29, 64, 50), (36, 36, 128)).began)
        self.assertIsNone(self.run_frame(a, (29, 36, 128, 30)).began)
        self.assertEqual(self.run_frame(a, (29, 36, 128)).began, {28: 30, 29: 36})
        self.assertFalse(self.run_frame().pickup)
        self.assertFalse(self.run_frame((28, 30, 0)).pickup)
        self.assertFalse(self.run_frame((29, 36, 1), transition=True).finished)
        self.assertTrue(self.run_frame((29, 36, 0)).finished)
        self.assertEqual(self.q.current.tracks[28][0].falls, 704)
        self.assertFalse(self.q.cleared)

    def test_single_credits_do_not_advance_when_unrelated_enemy_is_missing(self):
        self.q = Schedule(((26,), (35,)))
        self.run_frame((28, 26, 704))
        self.assertFalse(self.run_frame((28, 35, 104)).finished)
        self.assertTrue(self.q.current.flags)
        self.assertFalse(self.q.cleared)
        self.assertEqual(len(self.q.rounds), 1)

    def test_rider_at_one_waits_for_zero_then_returns_to_the_queue(self):
        self.run_frame((28, 30, 704), (29, 36, 104))
        self.run_frame((28, 30, 0), (29, 36, 0))
        self.assertTrue(self.run_frame((29, 42, 704), (28, 46, 1408)).began)
        self.assertIsNone(self.q.current.index)
        self.assertFalse(self.run_frame((29, 42, 1), (28, 46, 0)).pickup)
        self.assertTrue(self.run_frame((29, 42, 0)).finished)
        self.assertFalse(self.run_frame((29, 42, 40)).pickup)
        self.assertTrue(self.q.current.flags)
        self.assertIsNone(self.q.current.end)
        self.assertTrue(self.run_frame((29, 42, 0)).pickup)
        self.assertFalse(self.run_frame(transition=True).pickup)
        self.assertFalse(self.run_frame().pickup)
        self.assertTrue(self.run_frame((29, 35, 500), (28, 26, 704)).began)
        self.assertFalse(self.q.cleared)
        self.assertTrue(self.run_frame((28, 26, 0), (29, 35, 0)).pickup)
        self.assertTrue(self.q.cleared)

    def test_changes_form_while_ruler_lives(self):
        self.run_frame((28, 40, 1408), (29, 42, 74))
        self.run_frame((28, 40, 900), (29, 45, 105))
        self.assertEqual([b.role for b in self.q.current.tracks[29]], [42, 45])
        self.assertFalse(self.run_frame((28, 40, 0), (29, 45, 5)).pickup)
        self.assertTrue(self.run_frame((29, 45, 0)).pickup)
        self.assertEqual(self.q.next, 0)

    def test_wrong_and_stale_reads_cannot_start_a_fight(self):
        x = ((28, 35, 500), (29, 26, 704))
        self.assertIsNone(self.run_frame(*x).began)
        self.assertIsNone(self.q.current)
        with self.assertRaises(ValueError):
            self.q.observe(self.f, {}, {}, {})
        for bad in ((), ((30, 30),), ((30,), (29, 31)), ((30, 64),), ((40, 42),)):
            with self.assertRaises(ValueError):
                Schedule(bad)
