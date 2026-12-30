"""The right hold secret is an explicit opt-in for ordinary Kongming and Blood Zhao Yun."""
import unittest

if __package__:
    from .live_duo import Controller
    from .live_starboard import RightHold
    from .pgm import A, B, DOWN, LEFT, RIGHT, UP
else:
    from live_duo import Controller
    from live_starboard import RightHold
    from pgm import A, B, DOWN, LEFT, RIGHT, UP


class Starboard(unittest.TestCase):
    def setUp(self):
        self.s = dict(chapter=4, phase_byte=8, section_signal=2,
                      camera=dict(x=65, y=27), enemies=[dict(slot=4, shape=0x4DA0A1)])
        self.c = {i: dict(role=r, form=r, hp=h)
                  for i, r, h in ((31, 58, 55), (36, 5, 42), (37, 13, 44))}
        self.m = {i: dict(world_x=x, world_y=y, mode=mode, vertical_offset=0)
                  for i, x, y, mode in ((31, 580, 162, 1), (36, 375, 234, 2), (37, 482, 236, 2))}
        self.h = RightHold()

    def tick(self, f=100, **changes):
        return self.h.step(f, dict(self.s, **changes), self.c, self.m)

    def test_routes_are_explicit(self):
        self.assertIsNone(Controller().right_hold)
        self.assertIsNone(Controller(side='wei', right_hold=True).right_hold)
        bot = Controller(right_hold=True)
        self.assertEqual(bot.decide(12, self.s, self.c, self.m), (RIGHT, LEFT))
        self.assertEqual(bot.right_hold.stage, 'protect')

    def test_halt_before_rendering(self):
        keys, _ = self.tick(enemies=[])
        self.assertEqual(keys, (RIGHT, LEFT))
        self.assertEqual(self.h.stage, 'protect')

    def test_only_sleeping_role_and_room(self):
        for field in (dict(chapter=5), dict(phase_byte=5), dict(prompt='surrender'),
                      dict(transition=True), dict(boss=35), dict(pause_combat=True),
                      dict(enemies=[dict(slot=4, shape=0x4D4BA9)])):
            self.assertIsNone(self.tick(**field))
        self.c[31]['hp'] = 80
        self.assertIsNone(self.tick())
        self.c[31]['hp'] = 55
        self.m[31]['world_x'] = 1396
        self.assertIsNone(self.tick())
        self.m[31].update(world_x=580, mode=2)
        self.assertIsNone(self.tick())

    def test_other_parties_and_stale_input(self):
        self.c[38] = dict(hp=1)
        self.assertIsNone(self.tick())
        self.c.pop(38)
        self.c[37]['form'] = 26
        self.assertIsNone(self.tick())
        self.c[37]['form'] = 13
        self.tick()
        self.h.pending[36] = [RIGHT | A]
        self.assertNotIn(RIGHT | A, self.tick(180)[0])
        self.c[36]['hp'] = 0
        self.assertIsNone(self.tick(181))
        self.assertEqual(self.h.stage, 'done')

    def test_wait_out_corpses_then_approach_lower_lane(self):
        self.c[31].update(role=59, hp=0)
        self.c[29] = dict(role=53, hp=0)
        self.m[31].update(mode=8, world_x=12)
        self.s.update(camera=dict(x=0, y=27))
        self.assertIsNone(self.tick(section_signal=1))
        self.assertIsNone(self.tick(enemies=[dict(slot=6)]))
        self.assertIsNotNone(self.tick())
        self.assertEqual(self.h.stage, 'approach')
        self.assertIsNone(self.tick(660))

    def test_hatch_requires_natural_wake_after_guards(self):
        self.tick()
        self.c[31]['hp'] = 0
        self.assertIsNone(self.tick(111))
        self.assertEqual(self.h.stage, 'done')

    def test_never_attack_a_pursuer_in_the_guard_lane(self):
        self.c[28] = dict(role=59, hp=55)
        self.m[28] = dict(world_x=400, world_y=162, vertical_offset=0, mode=2)
        self.tick()
        self.m[36]['world_y'] = 164
        self.m[37]['world_y'] = 164
        for k in self.tick(199)[0]:
            self.assertFalse(k & (A | B))
        self.c[28]['hp'] = self.c[31]['hp'] = 0
        self.m[31].update(world_x=582)
        self.tick(204)
        self.assertEqual(self.h.stage, 'hatch')
        self.m[36].update(world_x=565, world_y=178, mode=1)
        self.m[37].update(world_x=579, world_y=176)
        self.assertEqual(self.tick(400, phase_byte=17)[0], (0, UP))

    def test_wait_for_both_entrants_without_counting_wrapped_positions(self):
        self.h.stage, self.h.until = 'hatch', 1200
        self.m[36].update(world_x=90, world_y=190)
        self.m[37].update(world_x=85, world_y=195)
        for k, x in ((28, 97), (29, 65526)):
            self.c[k] = dict(hp=55, role=59)
            self.m[k] = dict(world_x=x, world_y=192, mode=2, vertical_offset=0)
        self.assertEqual(self.tick(205, phase_byte=17)[0], (0, 0))
        self.m[29]['world_x'] = 78
        self.assertIsNone(self.tick(206, phase_byte=17))
        self.assertEqual(self.h.stage, 'done')

    def test_do_not_wait_if_a_guard_has_already_started(self):
        self.h.stage, self.h.until = 'hatch', 1200
        self.c[28] = dict(hp=55, role=59)
        self.m[28] = dict(world_x=111, world_y=190, mode=3, vertical_offset=0)
        self.assertIsNone(self.tick(205, phase_byte=17))
        self.assertEqual(self.h.stage, 'done')

    def test_missing_info_or_outside_the_room(self):
        self.assertIsNone(self.h.step(88, self.s, None, self.m))
        self.assertIsNone(self.h.step(88, self.s, self.c, None))
        self.assertIsNone(self.tick(phase_byte=17))
        self.assertEqual(self.h.stage, 'off')

    def test_awakened_guard_does_not_loop(self):
        self.tick()
        self.m[31].update(mode=2)
        self.assertIsNone(self.tick(106))
        self.assertEqual(self.h.stage, 'done')

    def test_interrupted_orders_stop(self):
        self.tick()
        self.assertIsNone(self.tick(101, pause_combat=True))
        self.assertIsNone(self.tick(200, phase_byte=9))
        self.assertEqual(self.h.stage, 'done')


if __name__ == '__main__':
    unittest.main()
