"""Shared battle rewards. Choose the injured recipient before testing pickup animation."""
import unittest

if __package__:
    from . import live_duo_supplies, test_live_duo_supplies as fixtures
    from .pgm import A
else:
    import live_duo_supplies
    import test_live_duo_supplies as fixtures
    from pgm import A


class LastMeal(unittest.TestCase):
    def setUp(self):
        p = fixtures.Pair()
        p.setUp()
        self.s, self.c, self.m = p.s, p.c, p.m
        self.s.update(timer_hint=15, drops=[fixtures.drop("food", heal=24)])
        self.m[36].update(world_x=280, world_y=189)
        self.m[37].update(world_x=203, world_y=189, mode=6)
        self.policy = live_duo_supplies.Supplies()

    def poll(self, f):
        return self.policy.poll(f, self.s, self.c, self.m, busy=False)

    def test_wait_for_attack_recovery_and_then_make_sure_the_low_player_eats(self):
        for mode in (3, 6, 8, 11):
            with self.subTest(mode=mode):
                self.setUp()
                self.m[37]["mode"] = mode
                for f in range(7):
                    self.assertEqual(self.poll(f)[0], (0, 0))
                self.m[37].update(mode=2, world_x=280)
                self.assertEqual(self.poll(7)[0], (0, 0))
                self.assertEqual(self.poll(8)[0], (0, A))

    def test_actual_health_and_each_heroes_own_maximum(self):
        for hp, width in ((1, 1), (0, 88), (1, None), (1, True), (1, 255), (2, 1)):
            with self.subTest(hp=hp, width=width):
                self.setUp()
                self.s["players"][2]["hp_width"] = width
                self.c[37]["hp"] = hp
                self.assertIn("1P", self.poll(0)[1])
                self.assertEqual(self.poll(1)[0], (A, 0))
        self.setUp()
        self.c[36]["hp"] = 80
        self.s["players"][1].update(hp_width=80, hp_pixels=25)
        self.c[37]["hp"] = 87
        self.s["players"][2].update(hp_width=96, hp_pixels=96)
        self.assertIsNone(self.poll(0))
        self.m[37]["mode"] = 2
        self.assertIn("2P", self.poll(1)[1])
        self.c[37]["hp"] = 96
        self.assertIsNone(self.poll(2))

    def test_short_or_unknown_timer_and_no_rearming_while_one_meal_stays(self):
        for timer, limit in ((18, 18), (None, 6), (8, 0)):
            with self.subTest(timer=timer):
                self.setUp()
                self.s["timer_hint"] = timer
                for f in range(limit):
                    self.assertEqual(self.poll(f)[0], (0, 0))
                self.assertIn("1P", self.poll(limit)[1])
                self.assertEqual(self.poll(limit + 1)[0], (A, 0))
        self.setUp()
        self.s["timer_hint"] = 3
        self.assertIsNone(self.poll(2))

    def test_urgent_or_unknown_enemy_and_overlapping_objectives_take_priority(self):
        for change in (dict(enemies=[dict(slot=1)]), dict(enemies=[dict(slot=None)]),
                       dict(enemies=[{}]), dict(hit_lanes=[1]), dict(edge_attacks=[{}]),
                       dict(prompt="dialogue"), dict(transition=True), dict(boss=dict(name="张郃"))):
            self.setUp()
            self.s.update(change)
            self.assertIsNone(self.poll(0), change)
        self.setUp()
        self.s["drops"].append(fixtures.drop("inventory", "0x023A"))
        self.assertIsNone(self.poll(0))
        self.setUp()
        self.s["drops"].append(fixtures.drop("food", heal=16))
        self.assertIn("1P", self.poll(0)[1])

    def test_timeout_is_local_to_a_world_position_and_seat(self):
        self.m[37].update(mode=2, world_x=110)
        self.c[36]["hp"] = 88
        for f in range(75):
            self.s["camera"]["x"] = f % 6
            self.s["drops"][0].update(center_x=280-f%6, sprite_index=f)
            out = self.poll(f)
        self.assertIsNone(out)
        order = {2: self.s["drops"][0]}
        self.policy.filter(75, self.s, self.s["players"], order)
        self.assertFalse(order)
        self.s["drops"].append(fixtures.drop("food", heal=24, x=330))
        self.assertIn("2P", self.poll(76)[1])
        order = {2: self.s["drops"][1]}
        self.policy.filter(76, self.s, self.s["players"], order)
        self.assertTrue(order)
        self.s["drops"].pop()
        self.c[36]["hp"] = 7
        self.assertIn("1P", self.poll(77)[1])
