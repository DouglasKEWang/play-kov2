"""Oil river. Confirm both live players and the crane before spending the naval order."""
import unittest

if __package__:
    from .live_tomb_pair import TombPair, _FIRE
    from .pgm import C, D
    from .test_live_tomb_pair import prepare, body, pack
else:
    from live_tomb_pair import TombPair, _FIRE
    from pgm import C, D
    from test_live_tomb_pair import prepare, body, pack


class FirePair(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = prepare()
        self.s["section_signal"] = 5
        self.one, self.two = self.s["players"].values()
        self.one.update(weapon_id_hint="0x024C", gauge_full=3)
        self.two.update(gauge_full=2)
        self.agent = TombPair()

    def stage(self):
        a = self.agent
        self.assertIsNotNone(a.poll(0, self.s, self.c, self.m))
        self.assertEqual(a.line, _FIRE)
        a.moves.clear()
        a.prev = {1: 0, 2: 0}
        self.one["gauge_full"] = self.two["gauge_full"] = 0
        pack(self.one, ("0x0223", 1))
        self.c[28]["hp"] = 299
        self.m.update({36: body(620, 190), 37: body(496, 178, 6, -34), 28: body(519, 176, 2, -85)})

    def play(self, f=1):
        return self.agent._naval(f, self.s, self.c, self.m)

    def test_only_positive_known_charges_can_start_a_joint_fire_fan_formation(self):
        for seat in (self.one, self.two):
            for invalid in (True, None, 0, -1, 6):
                seat["gauge_full"] = invalid
                a = TombPair()
                a.poll(0, self.s, self.c, self.m)
                self.assertNotEqual(a.line, _FIRE)
            seat["gauge_full"] = 2
        self.s["section_signal"] = 6
        self.assertIsNone(self.agent.poll(0, self.s, self.c, self.m))

    def test_selected_naval_order_is_tapped_only_once(self):
        self.stage()
        self.assertEqual(self.play()[0], D)
        for f in range(2, 45):
            self.assertFalse((self.play(f) or (0,))[0] & D)

    def test_preserve_water_and_do_not_confuse_another_selected_item(self):
        self.stage()
        pack(self.one, ("0x021B", 1), ("0x0223", 1))
        self.assertEqual(self.play()[0], C)
        self.one["hud_item_id"] = "0x0223"
        self.assertFalse((self.play(16) or (0,))[0] & D)

    def test_no_order_before_spear_is_under_the_crane_and_both_are_spent(self):
        self.stage()
        for obj, name, bad in ((self.two, "gauge_full", 1), (self.one, "gauge_full", None),
                               (self.c[28], "hp", 301), (self.c[28], "hp", 1),
                               (self.m[37], "world_y", 201), (self.m[37], "world_x", 410),
                               (self.m[36], "mode", 8), (self.m[36], "vertical_offset", -8),
                               (self.m[28], "mode", 3), (self.m[28], "vertical_offset", -25),
                               (self.s, "pause_combat", True), (self.two, "open_panel", "items")):
            old = obj.get(name)
            obj[name] = bad
            self.assertIsNone(self.play())
            obj[name] = old

    def test_recheck_support_on_the_actual_use_edge(self):
        self.stage()
        pack(self.one, ("0x021B", 1), ("0x0223", 1))
        self.assertEqual(self.play()[0], C)
        pack(self.one, ("0x0223", 1))
        self.m[28]["mode"] = 3
        self.assertEqual(self.play(16)[0], 0)
        self.assertTrue(self.agent.naval_done)
        self.m[28]["mode"] = 2
        self.assertIsNone(self.play(17))

    def test_real_poll_stops_on_loss_of_partner_or_replacement_of_crane(self):
        self.stage()
        self.c[37]["hp"] = 0
        self.assertIsNone(self.agent.poll(1, self.s, self.c, self.m))
        self.c[37]["hp"] = 14
        self.c[28].update(role=65, form=65)
        self.assertIsNone(self.agent.poll(2, self.s, self.c, self.m))

    def test_stale_wheel_does_not_survive_a_discontinuity(self):
        self.stage()
        pack(self.one, ("0x022B", 2), ("0x0223", 1))
        self.assertEqual(self.play()[0], C)
        pack(self.one, ("0x0223", 1))
        self.assertIsNone(self.agent.poll(8, self.s, self.c, self.m))
        self.assertIsNone(self.agent.slot)


class SwordsmanOrders(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = prepare()
        self.s.update(section_signal=4)
        self.one, self.two = self.s["players"].values()
        self.one.update(weapon_id_hint="0x024C", gauge_full=1)
        self.two.update(gauge_full=2, panel_closed=True)
        self.c[29] = dict(hp=120, role=65, form=65)
        self.m.update({28: body(677, 200, 1, -82), 29: body(739, 170, 1, -24),
                       36: body(600, 161), 37: body(620, 205)})
        self.agent = TombPair()
        pack(self.one, ("0x0223", 2))

    def step(self, f=1):
        return self.agent.poll(f, self.s, self.c, self.m)

    def spend_first(self):
        self.assertEqual(self.step()[1], D)
        pack(self.one, ("0x0223", 1))
        self.assertEqual(self.step(2)[1], 0)
        self.assertTrue(self.agent.covered)
        self.agent.prev = {1: 0, 2: 0}
        self.s.update(section_signal=5)
        self.one["gauge_full"] = self.two["gauge_full"] = 0
        self.c[28]["hp"] = 330
        self.m.update({28: body(550, 196, 8, -85), 36: body(600, 210),
                       37: body(602, 210, 6, -24)})

    def test_second_sheet_only_after_real_debit_and_spear_in_range(self):
        self.spend_first()
        self.m[37]["world_y"] = 240
        self.assertIsNone(self.agent._two_orders(3, self.s, self.c, self.m))
        self.m[37]["world_y"] = 210
        self.assertEqual(self.step(3)[1], D)
        pack(self.one)
        self.step(4)
        self.assertTrue(self.agent.naval_done)

    def test_ambush_needs_both_actors_and_known_resources(self):
        for name, val in (("hp", 0), ("role", 56), ("form", 56)):
            self.setUp()
            self.c[29][name] = val
            self.assertIsNone(self.step())
        for gauge in (0, True, 3, None):
            self.setUp()
            self.one["gauge_full"] = gauge
            self.assertIsNone(self.step())
        self.setUp()
        pack(self.one, ("0x0223", 1))
        self.assertIsNone(self.step())

    def test_never_spend_both_on_a_missing_receipt(self):
        self.assertEqual(self.step()[1], D)
        for f in range(2, 40):
            self.assertFalse(self.step(f)[1] & D)
        self.assertTrue(self.agent.naval_done)
        self.assertFalse(self.agent.covered)

    def test_abort_reopening_when_swordsman_disappears(self):
        pack(self.one, ("0x021B", 1), ("0x0223", 2))
        self.assertEqual(self.step()[1], C)
        self.c[29]["hp"] = 0
        for f in range(2, 17):
            self.assertFalse(self.step(f)[1] & (C | D))
        self.assertTrue(self.agent.naval_done)

    def test_no_second_order_on_unknown_weapon_disabled_seat_or_unclear_panel(self):
        for seat, key, val in ((1, "weapon_id_hint", None), (2, "weapon_id_hint", None),
                               (2, "panel_closed", False), (1, "gauge_full", False)):
            self.setUp()
            self.spend_first()
            self.s["players"][seat][key] = val
            self.assertFalse(self.step(3)[1] & D)
        self.setUp()
        self.spend_first()
        self.m[37]["mode"] = 0
        self.assertFalse(self.step(3)[1] & D)

    def test_pause_and_new_weapon_do_not_inherit_special_formation(self):
        self.spend_first()
        self.s.update(prompt=True)
        self.assertIsNone(self.step(3))
        self.s.update(prompt=False)
        self.one.update(weapon_id_hint="0x0261")
        self.assertFalse((self.step(4) or ("", 0))[1] & D)
        self.assertIsNone(self.agent.line)


if __name__ == "__main__":
    unittest.main()
