"""Only activate the Wu weapon route after actual possession."""
from types import SimpleNamespace
import unittest

from live_duo import Controller
from live_halberd import HALBERD, SPEAR
from live_halberd_ship import DRAGON, NAVY, ZHANG_HE, HalberdRoute, HalberdShip
from live_halberd_stern import Duel
from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
from test_live_tactics import body, pack
from test_live_tomb_pair import prepare


class ShipTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = prepare()
        self.s.update(chapter=3, chapter_signal=3, phase_byte=1, section_signal=5,
                      boss=None, timer_hint=90, enemies=[])
        self.p, self.q = self.s["players"].values()
        self.p["weapon_id_hint"] = "0x024C"
        self.q.update(weapon_id_hint=SPEAR, gauge_full=3)
        pack(self.p, (ZHANG_HE, 1))
        pack(self.q, (HALBERD, 1))
        self.m[37] = body(1755, 188)
        self.c[28].update(role=32, form=32, hp=1)
        self.route = HalberdRoute()
        self.ctrl = SimpleNamespace(_base_decision=lambda *args: (LEFT, RIGHT))

    def tick(self, f=5):
        return self.route.decide(self.ctrl, f, self.s, self.c, self.m)

    def test_pickup_and_receipt_are_independent(self):
        pack(self.p)
        self.assertEqual(self.tick(), (LEFT, RIGHT))
        self.assertIsNone(self.route.ship)
        pack(self.p, (ZHANG_HE, 1))
        pack(self.q, ("0x025B", 1))
        self.assertEqual(self.tick(6), (LEFT, RIGHT))
        self.assertIsNone(self.route.ship)
        pack(self.q, (HALBERD, 1))
        self.assertEqual(self.tick(7), (LEFT, D))
        self.assertEqual(self.tick(8), (LEFT, 0))
        pack(self.q, (SPEAR, 1))
        self.q["weapon_id_hint"] = None
        self.tick(9)
        self.assertTrue(self.route.ship.equipped(self.s))

    def test_selection_code_or_wrong_owner_does_not_enable(self):
        for name, value in (("character_id", 2), ("form_hint", 1), ("inventory_slot_count", 2),
                            ("weapon_id_hint", "0x0242")):
            prior = self.q.get(name)
            self.q[name] = value
            self.assertEqual(self.tick(), (LEFT, RIGHT))
            self.assertIsNone(self.route.ship)
            self.q[name] = prior

    def test_default_controller_stays_on_water(self):
        ai = Controller()
        ai._base_decision = self.ctrl._base_decision
        self.assertEqual(ai.decide(1, self.s, self.c, self.m), (LEFT, RIGHT))
        self.assertFalse(hasattr(ai, "halberd_route"))
        ai.halberd = True
        self.assertEqual(ai.decide(2, self.s, self.c, self.m), (LEFT, D))

    def test_rewind_forgets_old_exchange_and_waits_for_a_new_receipt(self):
        self.tick(8)
        pack(self.p)
        self.assertEqual(self.tick(3), (LEFT, RIGHT))
        self.assertIsNone(self.route.ship)

    def equip(self):
        ship = self.route.ship = HalberdShip()
        ship.swap.confirmed = HALBERD
        self.s.update(chapter=4, chapter_signal=4, phase_byte=0)
        pack(self.q, (SPEAR, 1))
        self.q["weapon_id_hint"] = None
        return ship

    def test_normal_enemy_takes_meterless_move_without_swap(self):
        ship = self.equip()
        self.c[28].update(role=52, form=52, hp=76)
        self.m[28] = body(1761, 184)
        self.assertEqual(self.tick(), (LEFT, DOWN))
        self.assertEqual(self.tick(9), (LEFT, UP | A))
        self.assertFalse(ship.swap.active)
        self.assertIsNone(ship.duel)

    def test_does_not_steal_a_defensive_input_or_pause(self):
        ship = self.equip()
        self.c[28].update(role=52, form=52, hp=76)
        self.m[28] = body(1761, 184)
        for key in (A | B, C, D):
            self.assertIsNone(ship.poll(10, self.s, self.c, self.m, (0, key)))
        self.s["pause_combat"] = True
        self.assertEqual(self.tick(), (LEFT, RIGHT))
        self.assertIsNone(ship.charge)

    def test_stern_must_have_a_live_gan_ning_then_a_real_descent(self):
        ship = self.equip()
        self.s.update(phase_byte=9, section_signal=4)
        self.p.update(weapon_id_hint="0x0262")
        self.c[28].update(role=35, form=35, hp=0)
        self.m.update({28: body(231, 221, 1, -240), 36: body(594, 247), 37: body(597, 247)})
        self.assertEqual(self.tick(), (LEFT, RIGHT))
        self.assertIsNone(ship.duel)
        self.c[28]["hp"] = 704
        self.assertEqual(self.tick(6)[1], 0)
        self.m[28] = body(755, 221, 1, -99)
        self.assertEqual(self.tick(7)[1], 0)
        self.m[28] = body(791, 221, 1, -88)
        self.assertEqual(self.tick(8)[1], D)
        self.assertEqual(self.tick(9)[1], 0)

    def test_landing_flash_does_not_trigger_an_early_lift(self):
        ship = self.equip()
        self.s.update(phase_byte=9, section_signal=4, timer_hint=None, pause_combat=True)
        self.p.update(weapon_id_hint="0x0262", gauge_full=2)
        self.q["weapon_id_hint"] = SPEAR
        pack(self.q, (HALBERD, 1))
        self.c[28].update(role=35, form=35, hp=704)
        self.m.update({28: body(923, 221, 1, 0), 36: body(626, 247), 37: body(597, 247, 6)})
        self.assertEqual(self.tick(75), (RIGHT, RIGHT))
        self.assertIsNone(ship.duel.chant)
        self.s["position_suspended"] = True
        self.assertEqual(self.tick(76), (0, 0))
        self.s["position_suspended"] = False
        self.m[36]["world_x"] = 650
        self.assertEqual(self.tick(83), (UP, RIGHT))
        self.assertEqual(ship.duel.chant, 83)

    def test_wait_for_zhao_to_receive_dragon_then_return_to_halberd(self):
        ship = self.equip()
        self.s.update(phase_byte=9, section_signal=4)
        ship.slot = 28
        self.c[28].update(role=35, form=35, hp=0)
        self.q["weapon_id_hint"] = SPEAR
        pack(self.q, (HALBERD, 1))
        pack(self.p, (NAVY, 2))
        self.assertEqual(self.tick(10), (0, RIGHT))
        pack(self.q, (DRAGON, 1), (HALBERD, 1), selected=2)
        self.assertEqual(self.tick(11), (LEFT, D))

    def test_follow_up_needs_both_damage_and_launch(self):
        ship = self.equip()
        self.s.update(phase_byte=9, section_signal=4)
        self.p.update(weapon_id_hint="0x0262")
        self.q["weapon_id_hint"] = SPEAR
        pack(self.q, (HALBERD, 1))
        duel = ship.duel = Duel(0, ship.swap)
        ship.slot = 28
        duel.exchanged = True
        duel.chant, duel.lift, duel.tap, duel.origin, duel.top = 10, 74, 150, 870, 704
        self.c[28].update(role=35, form=35, hp=704)
        self.m.update({28: body(882, 231, 8, -51), 36: body(845, 232), 37: body(831, 233)})
        self.assertEqual(self.tick(173)[1], 0)
        self.c[28]["hp"] -= 18
        self.m[28]["world_x"] = 870
        self.assertEqual(self.tick(174)[1], 0)
        self.m[28]["world_x"] = 882
        self.assertEqual(self.tick(175), (RIGHT, DOWN))
        self.s["players"].pop(2)
        self.m[37]["mode"] = 6
        self.assertEqual(self.tick(180), (RIGHT, UP | B))
        self.c[37]["hp"] = 0
        self.assertEqual(self.tick(181), (LEFT, RIGHT))


if __name__ == "__main__":
    unittest.main()
