"""Chapter five, live weapon and supply decisions for the halberd route."""
import unittest
from types import SimpleNamespace

if __package__:
    from .live_duo_weapons import WeaponRoutes
    from .live_halberd_gate import BOOK, GOLD, HALBERD, HERB, SPEAR, TIGER, WATER, HalberdGate
    from .live_sword_gate import SwordGate
    from .live_fan_palace import FanPalace
    from .pgm import A, C, D, DOWN, LEFT, RIGHT, UP
    from .test_live_tactics import body, pack, scene
else:
    from live_duo_weapons import WeaponRoutes
    from live_halberd_gate import BOOK, GOLD, HALBERD, HERB, SPEAR, TIGER, WATER, HalberdGate
    from live_sword_gate import SwordGate
    from live_fan_palace import FanPalace
    from pgm import A, C, D, DOWN, LEFT, RIGHT, UP
    from test_live_tactics import body, pack, scene


BASE = LEFT, RIGHT


class GateTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = scene(seat=2)
        self.s.update(chapter=5, chapter_signal=7, phase_byte=0, section_signal=0, timer_hint=80)
        s, c, m = scene(who=5)
        self.s["players"][1] = self.p = s["players"][1]
        self.c[36], self.m[36] = c[36], m[36]
        self.q = self.s["players"][2]
        self.p["weapon_id_hint"], self.q["weapon_id_hint"] = "0x0262", HALBERD
        self.ai = SimpleNamespace(halberd=True, side="wu", weapon_routes=WeaponRoutes(),
                                  label="", _base_decision=self.base)
        self.routes = self.ai.weapon_routes
        self.routes.gate = SwordGate()
        self.routes.palace = FanPalace()
        self.g = HalberdGate()
        self.calls = 0
        pack(self.q, (SPEAR, 1))

    def base(self, *args):
        self.calls += 1
        self.ai.label = "普通推进"
        return BASE

    def step(self, f):
        return self.g.decide(self.ai, f, self.s, self.c, self.m)

    def enemy(self, j, role, hp, *pos):
        self.c[j], self.m[j] = dict(role=role, form=role, hp=hp), body(*pos)

    def weapon(self, hand, *items, selected=1):
        self.q.update(weapon_id_hint=hand)
        pack(self.q, (SPEAR if hand == HALBERD else HALBERD, 1), *items, selected=selected)

    def zhou(self):
        self.s["section_signal"] = 1
        self.s["camera"]["x"] = 961
        self.m[36], self.m[37] = body(1130, 168), body(1110, 168)
        self.enemy(28, 36, 1056, 1360, 235)
        self.assertEqual(self.step(1), BASE)
        self.assertTrue(self.g.zhou)

    def test_disabled_wrong_seats_scene_or_missing_inventory_use_base(self):
        self.weapon(SPEAR)
        cases = ((self.s, "chapter_signal", 6), (self.s, "chapter", 6), (self.s, "prompt", "dialogue"),
                 (self.s, "transition", True), (self.s, "position_suspended", True),
                 (self.s, "phase_byte", 8), (self.q, "weapon_id_hint", None),
                 (self.q, "inventory_slot_count", 2), (self.p, "weapon_id_hint", "0x024C"),
                 (self.q, "character_id", 2), (self.c[37], "form", 8), (self.c[36], "hp", 0),
                 (self.c, 38, dict(hp=80)), (self.m[37], "world_x", None),
                 (vars(self.ai), "halberd", False), (vars(self.ai), "side", "wei"))
        for d, k, v in cases:
            with self.subTest(k=k):
                old = d.copy()
                d[k] = v
                self.assertEqual(self.step(1), BASE)
                self.assertFalse(self.g.swap.active)
                d.clear()
                d.update(old)
        self.assertEqual(self.step(2), (0, D))
        self.assertEqual(self.g.swap.target, HALBERD)

    def test_first_wave_and_split_foot_lines(self):
        self.q["weapon_id_hint"] = None
        self.assertEqual(self.step(41), (0, 0))
        self.assertEqual(self.step(114), (0, 0))
        self.assertEqual(self.step(115), BASE)
        self.assertEqual(self.calls, 3)
        self.m[36], self.m[37] = body(606, 210), body(615, 206)
        self.enemy(30, 60, 59, 724, 190)
        self.assertEqual(self.step(150), BASE)
        self.enemy(31, 60, 59, 724, 200)
        self.assertEqual(self.step(151), (UP, DOWN))
        self.m[36]["world_y"] = 190
        self.assertEqual(self.step(152)[0], RIGHT | A)
        self.assertFalse(self.g.swap.active)

    def test_uninitialized_routes_and_direct_boss_entry(self):
        del self.ai.weapon_routes
        self.assertEqual(self.step(0), BASE)
        self.assertFalse(self.g.swap.active)
        self.ai.weapon_routes = WeaponRoutes()
        self.zhou()
        self.assertTrue(self.ai.weapon_routes.gate.regroup)

    def test_guard_waits_for_knockback_and_rear_archer_with_two_bars_in_reserve(self):
        self.m[36], self.m[37] = body(766, 207), body(754, 240)
        self.enemy(28, 53, 23, 817, 202)
        self.enemy(29, 58, 30, 895, 196)
        self.enemy(30, 58, 30, 934, 197)
        self.assertEqual(self.step(9), BASE)
        self.assertEqual(self.step(33), BASE)
        self.assertEqual(self.step(34), (DOWN, 0))
        self.m[36], self.m[37] = body(1202, 200), body(1197, 203)
        self.enemy(29, 60, 11, 853, 198, 3)
        self.enemy(30, 53, 66, 1316, 197, 8, -60)
        self.assertEqual(self.step(124), BASE)
        self.m[30]["world_x"] = 1322
        self.q["gauge_full"] = 2
        self.assertEqual(self.step(125), BASE)
        self.q["gauge_full"] = 3
        self.assertEqual(self.step(126), (LEFT, UP))
        self.assertEqual(self.step(139), BASE)

    def test_zhou_waits_for_turn_and_visible_tip_then_casts_once(self):
        self.zhou()
        gate = self.routes.gate
        self.assertTrue(gate.short_pull and gate.regroup)
        self.assertFalse(self.g.swap.active)
        gate.turn = 2
        self.q["weapon_id_hint"] = None
        self.assertEqual(self.step(2), BASE)
        self.assertIsNone(self.g.swap.confirmed)
        self.q["weapon_id_hint"] = HALBERD
        self.m[28]["mode"] = 12
        self.assertEqual(self.step(3)[1], D)
        self.assertEqual(self.g.swap.target, SPEAR)
        self.weapon(SPEAR)
        for f in range(4, 35):
            self.assertEqual(self.step(f)[1], 0)
        self.assertEqual(self.step(35), BASE)
        self.weapon(SPEAR, (BOOK, 1), selected=2)
        self.assertEqual(self.step(36)[1], D)
        self.assertEqual(self.step(37), BASE)
        self.assertEqual(self.g.spent, {BOOK: 36})

    def test_broken_book_selection_cannot_drink_water(self):
        self.zhou()
        self.weapon(SPEAR, (WATER, 1), (BOOK, 1), selected=2)
        self.routes.gate.lift = 2
        self.m[28]["mode"] = 12
        self.assertEqual(self.step(3)[1], C)
        self.q.update(open_panel="items", panel_closed=False)
        self.s["pause_combat"] = True
        self.assertEqual(self.step(5)[1], C)
        self.assertEqual(self.g.spent, {})

    def test_book_requires_lift_until_the_end_of_selection(self):
        self.zhou()
        self.weapon(SPEAR, (BOOK, 1))
        self.routes.gate.lift = 2
        self.m[28]["mode"] = 12
        self.assertEqual(self.step(3)[1], C)
        self.q.update(open_panel="items", panel_closed=False)
        self.s["pause_combat"] = True
        self.m[28]["mode"] = 8
        self.assertEqual(self.step(4), (0, C))
        self.assertTrue(self.g.wheels[BOOK].failed)
        self.assertFalse(self.g.spent)

    def test_water_needs_fresh_hud_after_closing(self):
        self.zhou()
        self.c[28]["hp"] = 0
        self.weapon(HALBERD, (BOOK, 1), (WATER, 1), selected=2)
        self.q["gauge_full"] = 0
        self.assertEqual(self.step(2), (0, C))
        self.q.update(open_panel="items", panel_closed=False,
                      panel_slots=[dict(slot=3, id=WATER, count=1, direction=6)])
        self.s["pause_combat"] = True
        for f in range(3, 24):
            self.assertFalse(self.step(f)[1] & D)
        self.q["selected_slot"] = 3
        self.assertEqual(self.step(24), (0, C))
        self.q.update(open_panel=None, panel_closed=True)
        self.s["pause_combat"] = False
        for f in range(25, 36):
            self.assertFalse(self.step(f)[1] & D)
        self.assertTrue(self.g.wheels[WATER].failed)
        self.assertFalse(self.g.spent)

    def test_water_only_after_witnessed_ko_and_empty_gauge(self):
        self.zhou()
        self.weapon(HALBERD, (WATER, 1), selected=2)
        self.c[28]["hp"] = 0
        self.assertEqual(self.step(2), BASE)
        self.q["gauge_full"] = 0
        self.assertEqual(self.step(3), (0, D))
        self.assertEqual(self.step(4), (0, 0))
        self.assertEqual(self.step(32), BASE)
        self.g = HalberdGate()
        self.assertEqual(self.step(33), BASE)
        self.assertFalse(self.g.spent)

    def test_drop_assignment_and_empty_slot(self):
        self.zhou()
        self.c[28]["hp"] = 0
        self.s["drops"] = [dict(item_id=code, center_x=130, lane_y=174)
                           for code in (HERB, BOOK, TIGER, GOLD)]
        self.assertEqual(self.step(2), (A, A))
        pack(self.p, (HERB, 1))
        self.weapon(HALBERD, (BOOK, 1))
        self.assertEqual(self.step(18), (D, A))
        self.assertEqual(self.step(19), (0, 0))
        self.weapon(HALBERD, (BOOK, 1), (TIGER, 1))
        pack(self.p)
        self.assertEqual(self.step(52), (A, 0))
        pack(self.p, (GOLD, 3))
        self.assertEqual(self.step(53), BASE)

    def test_snake_group_and_leopards_use_different_attacks(self):
        self.s["phase_byte"] = 2
        for j in range(28, 31):
            self.enemy(j, 72, 57, 350, 177)
        self.assertEqual(self.step(42), (RIGHT, RIGHT))
        self.m[36]["world_x"] = 366
        self.assertEqual(self.step(43), (0, UP))
        self.s["phase_byte"] = 3
        self.assertEqual(self.step(44), BASE)
        self.m[36], self.m[37] = body(1650, 225), body(1660, 220)
        for j in range(28, 32):
            self.enemy(j, 69, 112, 1520, 228)
        self.assertEqual(self.step(45), (0, LEFT | DOWN))
        self.m[37] = body(1610, 200)
        self.assertEqual(self.step(46), (LEFT, 0))
        self.assertIn("落雷术", self.ai.label)

    def test_sun_landing_starts_exchange_and_first_half_of_relay(self):
        self.s.update(phase_byte=3, section_signal=5)
        self.m[36], self.m[37] = body(1554, 245), body(1513, 245)
        self.enemy(28, 9, 1408, 1650, 210, 2, -8)
        self.weapon(HALBERD, (BOOK, 1), selected=2)
        self.assertEqual(self.step(10), BASE)
        self.m[28]["vertical_offset"] = 0
        self.assertEqual(self.step(11), (0, C))
        self.q.update(open_panel="items", panel_closed=False)
        self.s["pause_combat"] = True
        self.assertEqual(self.step(12), (0, 0))
        self.assertEqual(self.step(13), (UP, 0))
        self.assertEqual(self.routes.palace.sun.start, 11)

    def test_fight_at_wall_and_return_to_halberd_only_after_ko(self):
        self.s.update(phase_byte=3, section_signal=5)
        self.m[36], self.m[37] = body(1827, 247), body(1829, 247)
        self.enemy(28, 9, 68, 1871, 247, 8, -20)
        self.weapon(SPEAR)
        self.assertEqual(self.step(24), (RIGHT, RIGHT | A))
        self.assertEqual(self.step(29), (RIGHT | A, RIGHT))
        self.c[28]["hp"] = 0
        self.assertEqual(self.step(30), (0, D))
        self.assertEqual(self.g.swap.target, HALBERD)

    def test_post_sun_selects_gold_without_throwing_it(self):
        self.s.update(phase_byte=3, section_signal=6)
        self.g.sun, self.g.win = True, 22
        self.enemy(28, 9, 0, 1871, 247)
        self.weapon(HALBERD, ("0x0218", 2))
        pack(self.p, (WATER, 1), (GOLD, 3))
        self.assertEqual(self.step(150), BASE)
        self.assertEqual(self.step(151), (C, RIGHT))
        self.p.update(open_panel="items", panel_closed=False,
                      panel_slots=[dict(slot=2, id=GOLD, count=3, direction=6)])
        self.s["pause_combat"] = True
        for f in range(152, 173):
            self.assertFalse(self.step(f)[0] & D)
        pack(self.p, (WATER, 1), (GOLD, 3), selected=2)
        self.assertEqual(self.step(173), (C, RIGHT))
        self.p.update(open_panel=None, panel_closed=True)
        self.s["pause_combat"] = False
        for f in range(174, 186):
            self.assertFalse(self.step(f)[0] & D)
        self.assertTrue(self.g.wheels[GOLD].ready)
        self.ai._base_decision = lambda *args: (D, RIGHT)
        self.assertEqual(self.step(186), (0, RIGHT))


if __name__ == "__main__":
    unittest.main()
