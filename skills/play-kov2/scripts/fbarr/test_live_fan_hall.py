"""Bears on the Wu exit. Test against combat bodies, including ones off screen."""
import unittest

if __package__:
    from .live_fan_hall import BearChase, FanBears
    from .pgm import A, DOWN, LEFT, RIGHT, UP
else:
    from live_fan_hall import BearChase, FanBears
    from pgm import A, DOWN, LEFT, RIGHT, UP


def body(x, y):
    return dict(world_x=x, world_y=y, mode=2, vertical_offset=0)


class PairBearTests(unittest.TestCase):
    def setUp(self):
        self.s = dict(chapter=6, chapter_signal=6, phase_byte=8, section_signal=6, players={
            1: dict(character_id=5, weapon_id_hint="0x024D"),
            2: dict(character_id=11, weapon_id_hint="0x0243")})
        self.c = {36: dict(role=5, form=5, hp=58), 37: dict(role=13, form=13, hp=54),
                  28: dict(role=67, form=67, hp=140)}
        self.m = {36: body(940, 210), 37: body(964, 194), 28: body(834, 198)}
        self.policy = BearChase()

    def move(self, f):
        return self.policy.poll(f, self.s, self.c, self.m, (LEFT, LEFT))

    def test_approach_on_top_lane_triggers_two_different_commands(self):
        self.assertEqual(self.move(0)[1:], (DOWN, DOWN))
        for f in (1, 2, 3):
            self.move(f)
        self.assertEqual(self.move(4)[1:], (DOWN | LEFT, UP | A))
        self.move(5)
        self.m[37]["mode"] = 8
        self.assertEqual(self.move(6)[1:], (LEFT | A, LEFT))
        self.m[36]["mode"] = 8
        self.assertIsNone(self.move(7))

    def test_low_bear_requires_confirmed_hit_and_a_fresh_heading(self):
        self.m[28] = body(903, 218)
        self.assertIsNone(self.move(7))
        self.m[28]["mode"] = 8
        self.assertEqual(self.move(8)[1:], (DOWN, DOWN))
        for f in (9, 10, 11):
            self.move(f)
        self.assertEqual(self.move(12)[1:], (DOWN | LEFT, DOWN | LEFT))
        self.m[28]["world_x"] = 1000
        self.assertIsNone(self.move(15))

    def test_no_deferred_attacks_into_a_new_target_or_menu(self):
        self.move(1)
        self.c[29] = dict(role=67, form=67, hp=140)
        self.m[29] = body(1443, 232)
        self.assertIsNone(self.move(2))
        self.c[28]["hp"] = 0
        self.assertIsNone(self.move(3))
        self.m[29] = body(870, 212)
        self.s["players"][2]["open_panel"] = "items"
        self.assertIsNone(self.move(4))
        self.s["players"][2]["open_panel"] = None
        self.s["boss"] = dict(name="孙权")
        self.assertIsNone(self.move(5))


class FanBearTests(unittest.TestCase):
    def setUp(self):
        self.p = dict(character_id=5, lives_with_current=1, weapon_id_hint="0x024C")
        self.s = dict(chapter=6, chapter_signal=6, phase_byte=8, section_signal=5, players={1: self.p})
        self.c = {36: dict(role=5, form=5, hp=79), 28: dict(role=67, form=67, hp=140)}
        self.m = {36: body(900, 180), 28: body(1056, 196)}
        self.ctrl = FanBears()

    def key(self, f, **kw):
        order = self.ctrl.poll(f, self.s, self.c, self.m, **kw)
        return order[0] if order else None

    def test_tomb_exit_needs_fire_fan_alone_and_no_other_wave(self):
        self.assertIsNone(self.key(0, busy=True))
        for patch in (dict(section_signal=6), dict(players={1: self.p, 2: self.p}),
                      dict(prompt=True), dict(position_suspended=True), dict(phase_byte=2)):
            self.assertIsNone(self.ctrl.poll(1, dict(self.s, **patch), self.c, self.m))
        self.p.update(weapon_id_hint="0x024D")
        self.assertIsNone(self.key(1))
        self.p.update(weapon_id_hint="0x024C")
        self.c[37] = dict(hp=1)
        self.assertIsNone(self.key(2))

    def test_no_attack_after_crane_but_it_does_not_hide_bear(self):
        self.c[29] = dict(role=44, form=44, hp=1)
        self.m[29] = dict(body(1400, 180), mode=1, vertical_offset=-85)
        self.assertEqual(self.key(0), DOWN)
        self.c[29]["hp"] = 704
        self.assertIsNone(self.key(1))
        self.c[29].update(role=9, form=9)
        self.assertIsNone(self.key(2))
        self.c[28]["hp"] = self.c[29]["hp"] = 0
        self.assertIsNone(self.key(3))

    def test_start_before_swipe_and_recheck_on_recovery(self):
        self.assertEqual([self.key(f) for f in range(11)],
                         [DOWN]*3 + [DOWN | RIGHT]*3 + [RIGHT | A]*3 + [0, 0])
        self.m[28].update(world_x=500)
        self.assertEqual(self.key(11), LEFT)
        self.m[28].update(world_y=155)
        self.assertEqual(self.key(12), LEFT | UP)

    def test_close_grounded_threat_before_receding_body(self):
        self.m[28].update(world_x=1000, world_y=180, mode=8)
        self.c[30] = dict(role=67, form=67, hp=95)
        self.m[30] = body(780, 180)
        self.assertEqual(self.key(0), DOWN)
        self.assertEqual(self.key(3), DOWN)
        self.assertEqual(self.key(6), DOWN)
        self.assertEqual([self.key(f) for f in (7, 8, 9)], [DOWN, DOWN, DOWN | LEFT])
        self.m[36]["mode"] = 8
        self.assertEqual(self.key(10), 0)
        self.m[36]["mode"] = 2
        self.assertEqual(self.key(11), DOWN)

    def test_guard_against_cinematic_and_uncertain_body(self):
        self.s["pause_combat"] = True
        self.assertEqual(self.key(0), 0)
        self.s["pause_combat"] = False
        self.m[28].pop("world_x")
        self.assertIsNone(self.key(1))


if __name__ == "__main__":
    unittest.main()
