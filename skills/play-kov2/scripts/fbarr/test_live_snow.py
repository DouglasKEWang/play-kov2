"""A real third-chapter last stand, with deliberately missing or stale cues."""
import unittest

if __package__:
    from .live_casts import attempts
    from .live_duo import Controller
    from .live_throw import WATER
    from .pgm import B, DOWN, RIGHT
    from .test_live_tactics import body, pack, scene
else:
    from live_casts import attempts
    from live_duo import Controller
    from live_throw import WATER
    from pgm import B, DOWN, RIGHT
    from test_live_tactics import body, pack, scene


class LastSnowTests(unittest.TestCase):
    def setUp(self):
        self.ai = Controller(side="wu", recruit_zhang_he=False)
        self.s, self.c, self.m = scene(who=5)
        self.s.update(chapter=3, chapter_signal=3, section_signal=4, phase_byte=1)
        self.p = self.s["players"][1]
        self.p.update(weapon_id_hint="0x0248", gauge_full=1)
        self.c[36]["hp"] = 28
        self.c[28] = dict(role=41, form=41, hp=194)
        self.m[28] = body(293, 189)
        pack(self.p, (WATER, 1))

    def poll(self, f, busy=False):
        return self.ai.snow.poll(f, self.s, self.c, self.m, self.s["players"], self.s["enemies"], busy)

    def drinks(self, ai=None):
        return [a for a in (ai or self.ai).tactics._options(120, self.s, self.c, self.m, {1})
                if a.code == WATER]

    def test_only_when_alone_and_facing_the_target(self):
        self.s["sprites"][0][5] = 1
        self.assertIsNone(self.poll(10))
        self.s["sprites"][0][5] = 0
        self.c[37] = dict(role=13, hp=9)
        self.assertIsNone(self.poll(11))
        del self.c[37]
        self.assertEqual(self.poll(12), DOWN)

    def test_leaping_boss_can_continue_rising_during_cast(self):
        self.m[28].update(mode=6, vertical_offset=-33)
        self.assertEqual([self.poll(f) for f in range(6)], [DOWN]*3 + [DOWN | RIGHT]*3)
        self.m[28]["vertical_offset"] = -54
        self.assertEqual(self.poll(6), RIGHT | B)
        self.assertEqual(list(attempts(6, self.ai)), [(1, 0, RIGHT, "236B", "暴雪术", (1,))])
        self.p["gauge_full"] = 0
        self.assertIsNone(self.poll(7))

    def test_interrupts_do_not_emit_a_late_button(self):
        for case in ("facing", "hurt", "weapon", "missing", "gap", "busy", "height"):
            with self.subTest(case=case):
                self.setUp()
                for f in range(6):
                    self.assertIsNotNone(self.poll(f))
                if case == "facing":
                    self.s["sprites"][0][5] = 1
                if case == "hurt":
                    self.c[36]["hp"] -= 1
                if case == "weapon":
                    self.p["weapon_id_hint"] = "0x024C"
                if case == "missing":
                    self.m[28].pop("world_x")
                if case == "height":
                    self.m[28]["vertical_offset"] = -90
                self.assertIsNone(self.poll(7 if case == "gap" else 6, case == "busy"))
                self.assertIsNone(self.poll(8))
                self.assertFalse(list(attempts(8, self.ai)))

    def test_keep_water_during_zhang_he_or_when_recruiting(self):
        self.assertTrue(self.drinks())
        self.assertFalse(self.drinks(Controller(side="wu", recruit_zhang_he=True)))
        self.c[29] = dict(role=32, hp=180)
        self.m[29] = body(320, 189)
        self.assertFalse(self.drinks())
        self.assertIsNone(self.poll(5))
        self.c[29]["hp"] = 1
        self.s["prompt"] = "option"
        self.assertFalse(self.drinks())
        self.assertIsNone(self.poll(6))

    def test_wheel_needs_a_safe_gap_and_one_bottle(self):
        self.assertTrue(self.drinks())
        self.m[28]["world_x"] = 225
        self.assertFalse(self.drinks())
        self.m[28]["world_x"] = 300
        self.s["edge_attacks"] = [True]
        self.assertFalse(self.drinks())
        self.s["edge_attacks"] = []
        pack(self.p, (WATER, 2))
        self.assertFalse(self.drinks())
        pack(self.p, (WATER, 1))
        self.p["gauge_full"] = 2
        self.assertFalse(self.drinks())
        self.p["gauge_full"] = 0
        self.c[29] = dict(hp=8, role=56)
        self.assertFalse(self.drinks())
