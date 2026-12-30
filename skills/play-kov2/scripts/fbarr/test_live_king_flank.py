"""Formation, real debits, and interruptions at the lower edge of the dual final."""
import unittest

if __package__:
    from .live_king_flank import CornerPress
    from .live_items import WATER
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .test_live_tactics import body, pack
    from . import test_live_king_lift as normal
else:
    from live_king_flank import CornerPress
    from live_items import WATER
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from test_live_tactics import body, pack
    import test_live_king_lift as normal


class SeparateTest(unittest.TestCase):
    def setUp(self):
        game = normal.KingLiftTest()
        game.setUp()
        self.ctrl, self.s, self.c, self.m = game.plan, game.s, game.c, game.m
        self.one, self.two = game.one, game.two
        self.sun, self.cao = game.sun, game.cao
        self.s.update(section_signal=6)
        self.m.update({36: body(315, 169), 37: body(470, 184)})
        self.sun.update(mode=2, world_x=620, world_y=178)
        self.cao.update(mode=2, world_x=648, world_y=224)

    def step(self, frame):
        order = self.ctrl.poll(frame, self.s, self.c, self.m)
        return order and order[1:]

    def test_require_the_advance_and_lower_lane(self):
        for obj, name, value in ((self.cao, "world_y", 201), (self.sun, "world_x", 633),
                                 (self.m[37], "world_x", 400), (self.one, "gauge_full", 0),
                                 (self.c[37], "hp", 30), (self.two, "panel_closed", False)):
            old, obj[name] = obj[name], value
            self.assertIsNone(self.step(0))
            obj[name] = old
        self.assertEqual(self.step(1), (0, 0))
        self.assertIsInstance(self.ctrl.press, CornerPress)
        self.sun["world_x"] -= 5
        self.assertEqual(self.step(2), (0, C))

    def test_raise_before_the_spear_is_on_top_of_the_attack(self):
        pack(self.two, (WATER, 1))
        self.assertEqual(self.step(10), (0, 0))
        self.sun["world_x"] = 516
        self.assertEqual(self.step(11), (0, 0))
        self.sun["world_x"] = 515
        self.assertEqual(self.step(12), (UP, 0))
        self.assertEqual(self.ctrl.lift, 12)
        self.assertIsNone(self.ctrl.water.sent)

    def test_lower_attack_tracks_cao_and_waits_for_the_correct_hp_drop(self):
        self.step(1)
        self.ctrl.lift, self.ctrl.debited = -25, True
        self.one.update(gauge_full=0)
        self.two.update(gauge_full=5)
        self.sun.update(mode=12, vertical_offset=-18)
        self.s.update(effects={"bagua": dict(stone_ticks=190)})
        self.assertEqual(self.step(2)[0], DOWN)
        self.assertIsNone(self.ctrl.focus)
        self.cao.update(mode=12, world_x=501, vertical_offset=-16)
        self.assertEqual(self.step(3)[0], DOWN)
        self.assertEqual(self.ctrl.focus, 30)
        self.m[36] = body(460, 224)
        self.m[37] = body(463, 224)
        self.assertEqual(self.step(4), (0, 0))
        self.s["effects"]["bagua"]["stone_ticks"] = 122
        self.assertEqual(self.step(5), (RIGHT | A, RIGHT))
        self.sun.update(world_x=536, vertical_offset=-46, mode=8)
        self.c[29]["hp"] -= 30
        for f in range(6, 34):
            self.assertFalse(self.step(f)[1] & B)
        self.assertIsNone(self.ctrl.launch)
        self.cao.update(world_x=528, vertical_offset=-40, mode=8)
        self.c[30]["hp"] -= 30
        self.assertEqual(self.step(34), (0, DOWN))


class PressTest(unittest.TestCase):
    def setUp(self):
        base = SeparateTest()
        base.setUp()
        self.s, self.c, self.m = base.s, base.c, base.m
        self.m.update({36: body(500, 232), 37: body(540, 234), 30: body(567, 239, 8, -59)})
        self.s["players"][2]["gauge_full"] = 2
        self.plan = CornerPress()

    def step(self, f):
        return self.plan.poll(f, self.s, self.c, self.m, (29, 30))[1:]

    def test_distinct_pads_then_switch_to_free_attacks(self):
        self.assertEqual(self.step(3), (DOWN, DOWN))
        self.assertEqual(self.step(6), (DOWN | RIGHT, DOWN))
        self.assertEqual(self.step(9), (RIGHT | A, UP | B))
        self.s["players"][2]["gauge_full"] = 0
        self.assertEqual(self.step(12), (RIGHT | A, DOWN))
        self.assertEqual(self.step(18)[1], UP | A)

    def test_never_repeat_b_without_a_real_debit(self):
        self.step(3)
        self.step(6)
        self.assertTrue(self.step(9)[1] & B)
        # Holding for the rest of this input beat is still the first press.
        self.assertEqual(self.step(10)[1], UP | B)
        self.assertEqual(self.step(11)[1], UP | B)
        for f in range(12, 44):
            self.assertFalse(self.step(f)[1] & B)

    def test_recheck_button_edge_independently(self):
        for who, prop, value in (("seat", "weapon_id_hint", None), ("seat", "gauge_full", None),
                                 ("seat", "panel_closed", False), ("body", "mode", 8),
                                 ("target", "world_x", 850), ("target", "world_y", 178)):
            self.setUp()
            self.step(1)
            self.step(4)
            obj = {"seat": self.s["players"][2], "body": self.m[37], "target": self.m[30]}[who]
            obj[prop] = value
            fan, lance = self.step(7)
            self.assertFalse(lance & B)
            self.assertEqual(fan, RIGHT | A)

    def test_pause_and_lost_target_do_not_continue(self):
        self.step(4)
        self.s["position_suspended"] = True
        self.assertEqual(self.step(5), (0, 0))
        self.s["position_suspended"] = False
        self.assertIsNone(self.plan.poll(6, self.s, self.c, self.m, [29]))


if __name__ == "__main__":
    unittest.main()
