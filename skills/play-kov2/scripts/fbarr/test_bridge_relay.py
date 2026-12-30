"""A single emergency response, followed by a live target hand-off."""
import unittest

if __package__:
    from . import test_bridge_reach
    from .pgm import A, B, C, LEFT, RIGHT
else:
    import test_bridge_reach
    from pgm import A, B, C, LEFT, RIGHT


class BridgeRelay(unittest.TestCase):
    def setUp(self):
        values = test_bridge_reach.LongReach()
        values.setUp()
        values.refilled()
        self.b, self.s, self.c, self.m = values.b, values.s, values.c, values.m
        self.pair, self.dodge = values.pair, values.dodge
        self.c[36]["hp"] = 7
        self.m[28].update(world_x=1364)

    def test_one_emergency_chord_then_release(self):
        self.assertEqual(self.dodge(), {1: A | B})
        self.assertTrue(self.b.rescue)
        self.assertFalse(self.dodge())

    def test_guard_busy_out_of_line_or_unsupported_keep_existing_controls(self):
        for case in ("guard", "menu", "busy", "partner", "distant", "healthy", "not_refilled"):
            with self.subTest(case=case):
                self.setUp()
                old = {}
                if case == "guard":
                    old[1] = LEFT | C
                elif case == "menu":
                    self.pair[1]["open_panel"] = "items"
                elif case == "busy":
                    self.m[36]["mode"] = 3
                elif case == "partner":
                    self.c[37]["hp"] = 0
                elif case == "distant":
                    self.m[28]["world_y"] += 32
                elif case == "healthy":
                    self.c[36]["hp"] = 9
                else:
                    self.b.recovered = False
                self.assertEqual(self.dodge(old), old)
                self.assertFalse(self.b.rescue)

    def overlap(self):
        self.dodge()
        self.c[29] = dict(role=41, form=41, hp=352)
        self.m[29] = dict(self.m[28], mode=2, world_x=1390)
        self.s["section_signal"] = 5
        self.c[28]["hp"] = 1
        self.b.observe(13, self.s, self.c, recruit=False, rematch=True)
        self.assertTrue(self.b.overlap)
        self.c[28] = dict(role=58, form=58, hp=55)

    def turn(self, f, **kwargs):
        self.b.observe(f, self.s, self.c, recruit=False, rematch=True)
        return self.b.poll(f, self.s, self.c, self.m, self.pair, [dict(slot=2, center_x=250)],
                           kwargs.get("guarded", ()), (), busy=False)

    def test_no_cast_during_the_first_aid_pickup(self):
        self.overlap()
        self.assertIsNone(self.turn(14))
        self.c[36]["hp"] = 31
        self.assertEqual(self.turn(15)[0], 1)

    def test_last_bar_in_the_final_wave_requires_both_partners_and_live_target(self):
        self.overlap()
        self.s["section_signal"] = 6
        self.c[36]["hp"], self.c[37]["hp"] = 31, 37
        for p in self.pair.values():
            p["gauge_full"] = 1
        self.assertEqual(self.turn(14), (1, LEFT, "落雷术压制孟获"))
        self.assertIsNone(self.turn(15, guarded={1: RIGHT | C}))
        self.c[29]["hp"] = 0
        self.assertIsNone(self.turn(16))
        self.assertFalse(self.b.enabled)

    def test_no_overlap_no_relay_and_gap_forgets_the_rescue(self):
        self.dodge()
        self.s["section_signal"] = 6
        self.c[28]["hp"] = 0
        self.c[29] = dict(role=41, form=41, hp=352)
        self.assertIsNone(self.turn(13))
        self.assertFalse(self.b.enabled)
        self.assertIsNone(self.turn(22))
        self.assertFalse(self.b.rescue)
