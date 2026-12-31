"""Separate the long approach after the oil river from the manual-assisted opening."""
import unittest

if __package__:
    from .live_bagua_kings import BaguaKings, WATER
    from .live_king_relief import CAO_REN_SEAL, SAILORS, Relief
    from .pgm import A, B, D, DOWN, LEFT, RIGHT, UP
    from .test_live_tactics import body, pack
    from .test_live_twin_kings import entry
else:
    from live_bagua_kings import BaguaKings, WATER
    from live_king_relief import CAO_REN_SEAL, SAILORS, Relief
    from pgm import A, B, D, DOWN, LEFT, RIGHT, UP
    from test_live_tactics import body, pack
    from test_live_twin_kings import entry


class SwordRecovery(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = entry()
        self.a, self.b = self.s["players"].values()
        self.a.update(weapon_id_hint="0x0262", gauge_full=0)
        self.b["gauge_full"] = 4
        pack(self.a, (CAO_REN_SEAL, 1))
        pack(self.b, ("0x022D", 1))
        self.c[29]["hp"], self.c[30]["hp"] = 150, 188
        self.m.update({36: body(1663, 205), 37: body(1625, 205, 6, -33),
                       29: body(1702, 199, 12, -20), 30: body(1723, 203, 12, -20)})

    def test_only_after_both_health_values_drop_while_the_spear_is_airborne(self):
        plan = BaguaKings()
        plan.sun, plan.cao = 29, 30
        plan.recovery = plan.sword = plan.wide = True
        plan.enter = plan.open = plan.lift = plan.tap = plan.launch = 3
        plan.follow, plan.origin, plan.last = 65, 1699, 70
        plan.health = (326, 188)
        self.s["effects"] = {"bagua": {"stone_ticks": 36}}
        plan.poll(71, self.s, self.c, self.m)
        self.assertIsNone(plan.relief)
        self.c[30]["hp"] = 187
        self.assertEqual(plan.poll(72, self.s, self.c, self.m)[1:], (D, 0))
        self.assertTrue(plan.relief.recovery)

    def test_cao_ren_strikes_close_while_spear_keeps_meter_for_the_finish(self):
        self.c[36]["role"] = 26
        self.m[37] = body(1663, 211)
        for low, expected in ((False, "28A"), (True, "28B")):
            plan = Relief(35, 29, 30, 21, sword=True, recovery=True)
            if low:
                self.c[29]["hp"], self.c[30]["hp"] = 18, 53
            self.assertEqual(plan.poll(35, self.s, self.c, self.m)[1:], (RIGHT | A, DOWN))
            self.assertEqual(plan.actions[1][2], expected)
        self.assertFalse(Relief(35, 29, 30, 21, sword=True).recovery)
        self.assertFalse(Relief(35, 29, 30, 21, recovery=True).recovery)


class LongApproach(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = entry()
        self.a, self.b = self.s["players"].values()
        self.a["gauge_full"] = self.b["gauge_full"] = 1
        pack(self.a, (CAO_REN_SEAL, 2))
        pack(self.b, (WATER, 1), (SAILORS, 1))
        self.m.update({36: body(1450, 168), 37: body(1447, 183),
                       29: body(1600, 180), 30: body(1680, 204)})
        self.ctrl = BaguaKings()

    def tick(self, f):
        return self.ctrl.poll(f, self.s, self.c, self.m)

    def test_both_gauges_and_water_are_needed_for_this_spacing(self):
        self.b["gauge_full"] = 0
        self.assertIsNone(self.tick(25))
        self.b["gauge_full"] = 1
        pack(self.b, (SAILORS, 1))
        self.assertIsNone(self.tick(26))
        pack(self.b, (WATER, 1), (SAILORS, 1))
        self.assertEqual(self.tick(27)[1:], (0, 0))
        self.m[29]["world_x"] = 1578
        self.assertEqual(self.tick(28)[1:], (UP, 0))
        self.assertTrue(self.ctrl.wide)
        self.assertIsNone(self.ctrl.water)

    def test_second_skill_turns_only_after_two_hits_and_two_knockbacks(self):
        self.tick(1)
        self.ctrl.open = self.ctrl.lift = self.ctrl.tap = self.ctrl.launch = self.ctrl.follow = 1
        self.ctrl.health, self.ctrl.origin = (450, 441), 1659
        self.s["effects"] = {"bagua": {"stone_ticks": 40}}
        self.m.update({36: body(1620, 186), 37: body(1648, 196),
                       29: body(1680, 180, 8, -35), 30: body(1768, 200, 8, -30)})
        self.c[29]["hp"], self.c[30]["hp"] = 420, 441
        self.b["gauge_full"] = 4
        for f in range(2, 9):
            self.tick(f)
        self.assertIsNone(self.ctrl.turn)
        self.c[30]["hp"] = 410
        self.assertEqual([self.tick(f)[2] for f in range(9, 17)], [RIGHT]*8)
        self.assertEqual([self.tick(f)[2] for f in range(17, 25)], [DOWN]*4 + [UP | B]*4)


class SealAndSpear(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = entry()
        self.a, self.b = self.s["players"].values()
        pack(self.a, (CAO_REN_SEAL, 2))
        pack(self.b, (SAILORS, 1))
        self.b["gauge_full"] = 3
        self.m.update({36: body(1642, 168), 37: body(1775, 198),
                       29: body(1775, 199, 8, -15), 30: body(1836, 229, 8, -14)})
        for k, hp in ((29, 350), (30, 335), (36, 40), (37, 27)):
            self.c[k]["hp"] = hp
        self.plan = Relief(22, 29, 30, 40)

    def tick(self, f):
        return self.plan.poll(f, self.s, self.c, self.m)

    def test_wait_for_both_landings_and_actual_supplies(self):
        def ready():
            return Relief.landing(self.s, self.c, self.m, 29, 30)
        self.assertTrue(ready())
        self.m[30]["vertical_offset"] = -50
        self.assertFalse(ready())
        self.m[30]["vertical_offset"] = -8
        self.m[29]["mode"] = 3
        self.assertFalse(ready())
        self.m[29]["mode"] = 8
        pack(self.a)
        self.assertFalse(ready())

    def test_only_one_seal_input_and_no_sailors_on_the_same_frame(self):
        self.assertEqual(self.tick(22)[1:], (D, DOWN))
        self.assertFalse(self.plan.paid)
        for f in range(23, 27):
            self.assertNotIn(D, self.tick(f)[1:])
        self.c[36]["role"] = 26
        self.a["weapon_id_hint"] = None
        self.tick(27)
        self.assertEqual(self.plan.paid, {CAO_REN_SEAL})
        self.assertTrue(self.plan.rider)

    def test_sailors_follow_gauge_loss_and_actual_separation(self):
        self.c[36]["role"] = 26
        self.b["gauge_full"] = 0
        self.m[30]["world_x"] = 1430
        self.assertEqual(self.tick(22)[2], D)
        self.assertNotIn(SAILORS, self.plan.paid)
        pack(self.b)
        self.assertEqual(self.tick(23)[2], 0)
        self.assertIn(SAILORS, self.plan.paid)
        self.assertNotEqual(self.tick(24)[2], D)

    def test_break_after_gap_or_another_live_seat(self):
        self.tick(22)
        self.assertIsNone(self.tick(24))
        self.plan = Relief(25, 29, 30, 40)
        self.c[38] = dict(role=1, form=1, hp=50)
        self.assertIsNone(self.tick(25))

    def test_do_not_hit_an_enemy_reusing_a_slot(self):
        self.tick(22)
        self.c[29]["role"] = 48
        self.assertIsNone(self.tick(23))

    def test_release_while_one_ruler_leaves_then_chase_the_other(self):
        self.c[36]["role"] = 26
        self.c[30]["hp"] = 0
        self.s.update(position_suspended=True, pause_combat=True)
        self.assertEqual(self.tick(22)[1:], (0, 0))
        self.s.update(position_suspended=False, pause_combat=False)
        self.m[29] = body(1350, 198)
        self.plan.rushing = True
        self.assertTrue(self.tick(23)[2] & LEFT)
        self.c[29]["hp"] = 0
        self.assertIsNone(self.tick(24))
