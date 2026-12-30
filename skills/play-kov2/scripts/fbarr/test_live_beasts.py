"""Nanjun animal waves and the small right-to-left missile."""
import unittest

if __package__:
    from .live_beasts import Beasts, dart_guard
    from .live_duo import Controller
    from .live_throw import Aim, LOTUS
    from .pgm import B, C, DOWN, LEFT, RIGHT, UP
    from .test_live_corridor import gate
    from .test_live_tactics import body
else:
    from live_beasts import Beasts, dart_guard
    from live_duo import Controller
    from live_throw import Aim, LOTUS
    from pgm import B, C, DOWN, LEFT, RIGHT, UP
    from test_live_corridor import gate
    from test_live_tactics import body


class Projectiles(unittest.TestCase):
    def test_wounded_last_spear_leaves_the_stone_lion_outlet(self):
        s, c, m = gate()
        s.update(phase_byte=3, section_signal=5, camera=dict(x=1449, y=27))
        s["sprites"] = [[401, 136, 32, 28, 4, 1, 0x5B7B26]]
        c[37]["hp"] = 39
        m[37] = body(1736, 234)
        plan = Beasts()
        self.assertEqual(plan.poll(1, s, c, m)[0], LEFT | UP)
        # The same mouth extends left. Body coordinates remain in world space.
        s["sprites"] = [[225, 133, 208, 73, 4, 1, 0x5B8328]]
        self.assertEqual(plan.poll(2, s, c, m)[0], LEFT | UP)
        m[37].update(world_x=1650)
        self.assertIsNone(plan.poll(3, s, c, m))
        m[37].update(world_x=1736, world_y=192)
        self.assertIsNone(plan.poll(4, s, c, m))

    def test_no_trap_dodge_on_spent_sprite_or_outside_wounded_route(self):
        s, c, m = gate()
        s.update(phase_byte=3, section_signal=5, camera=dict(x=1449, y=27))
        s["sprites"] = [[401, 136, 32, 28, 4, 1, 0x5B7B26]]
        c[37]["hp"] = 39
        m[37] = body(1736, 234)
        mark = s["sprites"][0]
        for row, key, other in (
                (mark, 2, 48), (mark, 3, 33), (mark, 4, 7), (mark, 5, 0), (mark, 6, 0x5B95CE),
                (s, "section_signal", 6), (s, "phase_byte", 1), (s, "pause_combat", True),
                (s, "boss", {"name": "孙权"}), (c[37], "hp", 50), (s["camera"], "y", None),
                (m[37], "mode", 8), (s["players"][2], "panel_closed", False)):
            with self.subTest(key=key, other=other):
                old = row[key]
                row[key] = other
                self.assertIsNone(Beasts().poll(1, s, c, m))
                row[key] = old
        c[36] = dict(hp=1)
        self.assertIsNone(Beasts().poll(1, s, c, m))

    def test_block_after_an_item_hit_does_not_repeat_the_previous_report(self):
        s, c, m = gate()
        s.update(phase_byte=3, section_signal=5, camera=dict(x=1400, y=20))
        m[37] = body(1575, 195)
        c[29] = dict(role=69, form=69, hp=0)
        m[29] = body(1700, 187)
        ai = Controller()
        ai.tactics.frame, ai.tactics.room = 39, (7, 3)
        ai.tactics.items.track = (Aim(2, LOTUS, "拦截猛兽", 200, (29,)), 0, {29: (69, 69, 80)})
        ai.decide(40, s, c, m)
        self.assertEqual([(e["event"], e["slot"], e["before"], e["after"]) for e in ai.tactics.events],
                         [("投后敌方减血", 2, 80, 0)])
        s["sprites"].append([320, 154, 48, 6, 7, 0, 0x7CFE20])
        for frame in (41, 42):
            self.assertEqual(tuple(ai.decide(frame, s, c, m)), (0, RIGHT | C))
            self.assertIs(ai.tactics.events, ai.tactics.items.events)
            self.assertEqual(ai.tactics.events, [])

    def test_dart_response_keeps_completed_route_but_a_real_gap_resets_it(self):
        s, c, m = gate()
        s.update(phase_byte=3, section_signal=5, camera=dict(x=1400, y=20))
        m[37] = body(1575, 195)
        ai = Controller()
        ai.decide(30, s, c, m)
        road = ai.changban
        road.well.inside = 12
        s["sprites"].append([320, 154, 48, 6, 7, 0, 0x7CFE20])
        self.assertEqual(tuple(ai.decide(31, s, c, m)), (0, RIGHT | C))
        self.assertEqual(ai.last_frame, 31)
        s["sprites"].pop()
        ai.decide(32, s, c, m)
        self.assertIs(ai.changban, road)
        self.assertEqual(ai.changban.well.inside, 12)
        ai.decide(42, s, c, m)
        self.assertIsNot(ai.changban, road)

    def test_the_same_world_lane_applies_to_each_seat(self):
        s, _, m = gate()
        s.update(camera=dict(x=1400, y=20), sprites=[[320, 154, 48, 6, 7, 0, 0x7CFE20]])
        p = s["players"][2]
        s["players"] = {i: dict(p, character_id=i) for i in range(1, 5)}
        for target in range(1, 5):
            for i in range(1, 5):
                m[35+i] = body(1575, 195 if i == target else 229)
            self.assertEqual([dart_guard(s, m, i) for i in range(1, 5)],
                             [RIGHT | C if i == target else None for i in range(1, 5)])
        for bad in (True, 0, 5, "1"):
            self.assertIsNone(dart_guard(s, m, bad))

    def test_impact_shadow_and_unrelated_small_sprites_are_not_a_second_dart(self):
        s, _, m = gate()
        m[37] = body(1575, 195)
        s.update(camera=dict(x=1400, y=20))
        for test in ((320, 154, 48, 4, 8, 2, 0x7F8C53),
                     (320, 154, 32, 6, 7, 0, 0x7CFE36),
                     (320, 154, 48, 6, 7, 1, 0x7CFE20),
                     (320, 154, 48, 6, 8, 0, 0x7CFE20),
                     (320, 154, 32, 6, 7, 0, 0x7CFE20),
                     (19, 154, 48, 6, 7, 0, 0x7CFE20),
                     (419, 154, 48, 6, 7, 0, 0x7CFE20)):
            s["sprites"] = [test]
            self.assertIsNone(dart_guard(s, m, 2))
        s["sprites"] = [[320, 154, 48, 6, 7, 0, 0x7CFE20]]
        for flag in ("transition", "prompt", "pause_combat", "position_suspended"):
            self.assertIsNone(dart_guard(dict(s, **{flag: True}), m, 2))
        self.assertIsNone(dart_guard(s, {37: body(1575, 195, z=-24)}, 2))
        self.assertIsNone(dart_guard(s, {37: body(1575, 195, mode=8)}, 2))
        self.assertIsNone(dart_guard(s, {}, 2))


class Entrance(unittest.TestCase):
    def setUp(self):
        s, c, m = gate()
        s.update(phase_byte=3, section_signal=5)
        m[37] = body(1470, 211)
        for k, x in ((28, 1540), (35, 1650)):
            c[k] = dict(role=69, hp=112)
            m[k] = body(x, 189)
        self.s, self.c, self.m = s, c, m
        self.plan = Beasts()

    def key(self, f):
        return (self.plan.poll(f, self.s, self.c, self.m) or (None,))[0]

    def test_new_arrival_and_landing_transition(self):
        self.m[35].update(mode=1)
        self.assertEqual(self.key(1), LEFT | DOWN)
        self.m[35].update(mode=2)
        self.s["sprites"][0][5] = 1
        self.assertEqual(self.key(2), RIGHT)
        self.s["sprites"][0][5] = 0
        self.assertEqual(self.key(3), DOWN)
        self.assertEqual(self.key(4), DOWN)
        self.assertEqual(self.key(5), DOWN)
        self.assertEqual(self.key(6), DOWN)
        self.assertEqual(self.key(7), UP | B)
        self.assertIsNone(self.key(11))

    def test_no_b_after_actor_loss_or_disruption(self):
        self.assertEqual(self.key(1), DOWN)
        self.c[35]["hp"] = 0
        self.assertIsNone(self.key(2))
        self.c[35]["hp"] = 50
        self.assertFalse(any((self.key(f) or 0) & B for f in range(3, 12)))
        self.assertEqual(self.key(191), DOWN)
        self.s["players"][2]["gauge_full"] = 0
        self.assertIsNone(self.key(192))

    def test_never_override_sun_quan_or_a_party(self):
        self.s["boss"] = dict(name="孙权")
        self.assertIsNone(self.key(1))
        self.s["boss"] = None
        self.s["players"][1] = self.s["players"][2].copy()
        self.assertIsNone(self.key(2))


if __name__ == "__main__":
    unittest.main()
