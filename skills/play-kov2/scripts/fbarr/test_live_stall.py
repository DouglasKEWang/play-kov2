"""The live and headless drivers stop on the same progressing host, frozen match."""
import unittest

if __package__:
    from .live_stall import StalledAttack
else:
    from live_stall import StalledAttack


class FrozenAttack(unittest.TestCase):
    def setUp(self):
        self.s = dict(chapter_signal=4, phase_byte=9, section_signal=5, timer_hint=94,
                      players={i: dict(lives_with_current=2, panel_closed=True) for i in (1, 2)},
                      enemies=[dict(slot=1)], sprites=[(22, 4, 6)])
        self.c = {28: dict(hp=665), 36: dict(hp=48), 37: dict(hp=55)}
        self.m = {28: dict(mode=3, world_y=159), 36: dict(mode=6, world_x=881),
                  37: dict(mode=6, world_x=722, vertical_offset=-6)}
        self.watch = StalledAttack()

    def tick(self, f, **options):
        return self.watch.observe(f, dict(self.s, **options), self.c, self.m)

    def test_running_host_can_freeze_with_both_heroes_in_attack(self):
        self.assertFalse(any(self.tick(f) for f in range(900)))
        self.assertTrue(self.tick(900))
        self.assertEqual(self.watch.evidence(self.s), dict(first=0, last=900, timer=94))
        self.assertFalse(self.tick(902))

    def test_changes_in_place_reset_the_timer(self):
        self.tick(1)
        self.m[37]["world_x"] += 1
        self.tick(2)
        self.assertEqual(self.watch.first, 2)
        self.c[28]["hp"] -= 1
        self.tick(3)
        self.assertEqual(self.watch.first, 3)
        self.s["sprites"].append((1, 2, 3))
        self.tick(4)
        self.assertEqual(self.watch.first, 4)
        self.s["players"][1]["score"] = 100
        self.tick(5)
        self.assertEqual(self.watch.first, 5)

    def test_no_out_of_combat_stop(self):
        for skip in ("horse_race", "prompt", "pause_combat", "transition", "position_suspended", "exit_hint"):
            self.tick(1)
            self.tick(2, **{skip: True})
            self.assertIsNone(self.watch.first)
        for change in (dict(enemies=[]), dict(players={}), dict(timer_hint=0),
                       dict(players={1: dict(open_panel="gear")}), dict(chapter_signal=None)):
            self.tick(1)
            self.tick(2, **change)
            self.assertIsNone(self.watch.first)
        self.c[28].update(hp=0)
        self.assertFalse(any(self.tick(f) for f in range(910)))
        self.c[28].update(hp=200)
        self.m[36]["mode"] = 8
        self.m[37]["mode"] = 10
        self.assertFalse(any(self.tick(f) for f in range(910)))

    def test_other_active_seats_and_challenge_mode(self):
        for i in (2, 3, 4):
            self.c[i+35] = dict(hp=18)
            self.m[i+35] = dict(mode=3)
            opt = dict(players={i: {}}, chapter_signal=8)
            self.assertFalse(any(self.tick(f, **opt) for f in range(900)))
            self.assertTrue(self.tick(900, **opt))
