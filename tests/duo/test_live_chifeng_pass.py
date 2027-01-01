"""Chifeng on Kongming, emperor's armour in front, one life each."""
import unittest
from types import SimpleNamespace

if __package__:
    from .live_casts import attempts
    from .live_chifeng_pass import SpearGate, SwordGate, spear_armour, sword_armour, SMOKE, CAO_REN_SEAL, _MILITIA
    from .live_mountain_gate import MountainGate
    from .pgm import B, C, D, DOWN, LEFT, RIGHT, UP
    from .test_live_tactics import body, pack
else:
    from live_casts import attempts
    from live_chifeng_pass import SpearGate, SwordGate, spear_armour, sword_armour, SMOKE, CAO_REN_SEAL, _MILITIA
    from live_mountain_gate import MountainGate
    from pgm import B, C, D, DOWN, LEFT, RIGHT, UP
    from test_live_tactics import body, pack


class ChifengTests(unittest.TestCase):
    def setUp(self):
        def seat(armour, gear, gauge):
            return dict(lives_with_current=1, weapon_id_hint=gear, panel_closed=True, gauge_full=gauge,
                        equipment_slot_count=1, equipment_candidates=[dict(slot=1, id=armour, count=1)])
        self.one = seat("0x026D", "0x0262", 1)
        self.two = seat("0x026B", "0x0243", 2)
        pack(self.one, (CAO_REN_SEAL, 4))
        pack(self.two, (SMOKE, 3), (_MILITIA, 2))
        self.s = dict(chapter=6, chapter_signal=6, phase_byte=0, section_signal=0,
                      camera=dict(x=0), pause_combat=False, players={1: self.one, 2: self.two})
        self.c = {36: dict(role=5, form=5, hp=62), 37: dict(role=13, form=13, hp=60),
                  29: dict(role=58, form=58, hp=29)}
        self.m = {36: body(174, 185), 37: body(228, 203), 29: body(410, 196)}
        self.driver = SwordGate()

    def poll(self, f, keys=(RIGHT, RIGHT), **kw):
        decision = self.driver.poll(f, self.s, self.c, self.m, keys, **kw)
        return decision[1] if decision else None

    def test_armour_role_weapon_and_life_identify_the_active_pair(self):
        self.assertTrue(sword_armour(self.s, self.c))
        for source, field, value in (
                (self.one, "lives_with_current", 2), (self.two, "weapon_id_hint", "0x0242"),
                (self.one, "weapon_id_hint", "0x024D"), (self.two, "equipment_slot_count", 0),
                (self.one["equipment_candidates"][0], "id", "0x026B"),
                (self.c[36], "role", 29), (self.s, "chapter", 5)):
            before = source[field]
            source[field] = value
            self.assertFalse(sword_armour(self.s, self.c))
            source[field] = before
        self.c[38] = dict(hp=80)
        self.assertFalse(sword_armour(self.s, self.c))

    def test_only_throw_verified_smoke_at_a_grounded_enemy_and_do_not_repeat(self):
        self.assertIsNone(self.poll(0, busy=True))
        self.assertIsNone(self.poll(1, (D, 0)))
        self.m[29]["world_y"] = 170
        self.assertIsNone(self.poll(2))
        self.m[29]["world_y"] = 196
        self.two["hud_item_count"] = 1
        self.assertIsNone(self.poll(3))
        self.two["hud_item_count"] = 3
        self.assertEqual(self.poll(4), (RIGHT, D))
        for i in range(5, 48):
            self.assertNotIn(D, self.poll(i) or ())
        self.assertFalse(self.driver.paid)
        self.assertTrue(self.driver.stop)

    def test_use_militia_only_after_reselect_and_confirm_debit_through_brief_hud_gap(self):
        self.driver = MountainGate()
        self.assertEqual(self.poll(0, (UP, RIGHT)), (UP, D))
        for i in range(1, 9):
            self.assertEqual(self.poll(i), (RIGHT, 0))
        pack(self.two, (SMOKE, 2), (_MILITIA, 2))
        self.m[37] = body(285, 201)
        self.c[29]["hp"] = 0
        self.assertEqual(self.poll(9)[1], C)
        pack(self.two, (SMOKE, 2), (_MILITIA, 2), selected=2)
        self.m[36], self.m[37] = body(482, 188), body(482, 185)
        for k, x in ((28, 36), (29, 534), (30, 523)):
            self.c[k] = dict(role=53, form=53, hp=80)
            self.m[k] = body(x, 195, 1)
        self.assertIsNone(self.poll(10))
        self.m[30]["world_x"] = 521
        self.assertEqual(self.poll(11), (UP | RIGHT, D))
        self.assertFalse(self.driver.sword_gate.paid)
        self.assertEqual(self.poll(12), (UP | RIGHT, UP))
        pack(self.two, (SMOKE, 2), (_MILITIA, 1), selected=2)
        self.assertEqual(self.poll(13), (UP | RIGHT, UP))
        self.assertTrue(self.driver.sword_gate.paid)
        self.assertEqual(self.poll(17), (UP | RIGHT, UP))
        self.assertIsNone(self.poll(26))

    def test_lightning_requires_full_formation_and_militia_kept_for_the_rider(self):
        self.driver.stop = self.driver.paid = True
        self.m[36], self.m[37] = body(1499, 191), body(1499, 214)
        self.c[28] = dict(role=47, form=47, hp=94)
        self.m[28] = body(1668, 195, 1)
        for k in range(29, 33):
            self.c[k] = dict(role=48, form=48, hp=75)
            self.m[k] = body(1610, 195, 1)
        self.assertIsNone(self.poll(0))
        self.c[33], self.m[33] = self.c[32], self.m[32]
        pack(self.two, (SMOKE, 2))
        self.assertIsNone(self.poll(1))
        pack(self.two, (SMOKE, 2), (_MILITIA, 1))
        self.assertEqual(self.poll(2), (LEFT, DOWN))
        controller = SimpleNamespace(mountain_gate=SimpleNamespace(sword_gate=self.driver))
        self.assertIn((1, 2, RIGHT, "46B", "落雷术", (1, 2, 3, 4, 5, 6)), list(attempts(2, controller)))
        self.m[36]["mode"] = 8
        self.assertIsNone(self.poll(3))
        self.assertEqual(list(attempts(3, controller)), [])
        self.m[36]["mode"] = 2
        self.assertIsNone(self.poll(4))


class SpearGateTests(unittest.TestCase):
    def setUp(self):
        self.p = dict(lives_with_current=1, weapon_id_hint="0x0262", panel_closed=True, gauge_full=0,
                      equipment_slot_count=1, equipment_candidates=[dict(slot=1, id="0x026B", count=1)])
        self.q = dict(self.p, weapon_id_hint="0x0243", gauge_full=2,
                      equipment_candidates=[dict(slot=1, id="0x026D", count=1)])
        pack(self.p, ("0x0223", 1), (CAO_REN_SEAL, 2))
        pack(self.q, ("0x021C", 1), (_MILITIA, 1))
        self.s = dict(chapter=6, chapter_signal=6, phase_byte=0, section_signal=6, camera=dict(x=0), pause_combat=False,
                      players={1: self.p, 2: self.q})
        self.c = {36: dict(role=5, form=5, hp=52), 37: dict(role=13, form=13, hp=24)}
        self.m = {36: body(194, 174), 37: body(186, 185)}
        for slot, role in enumerate((58, 58, 60), 28):
            self.c[slot], self.m[slot] = dict(role=role, form=role, hp=55), body(80, 160, 1)
        self.gate = SpearGate()

    def poll(self, f, **kw):
        step = self.gate.poll(f, self.s, self.c, self.m, (RIGHT, RIGHT), **kw)
        return step[1] if step else None

    def test_upper_gate_launch_needs_two_spears_ahead_and_a_full_bar(self):
        self.s.update(section_signal=0)
        self.m.update({36: body(289, 176), 37: body(422, 185)})
        pack(self.q, (_MILITIA, 2))
        for slot, x in enumerate((-28, 577, 582), 28):
            self.c[slot] = dict(role=53, form=53, hp=80)
            self.m[slot] = body(x, 195, 1)
        self.q["gauge_full"] = 1
        self.assertIsNone(self.poll(0))
        self.q["gauge_full"] = 2
        self.assertEqual(self.poll(1), (RIGHT | UP, DOWN))
        self.assertEqual(self.poll(5), (RIGHT | UP, UP | B))
        self.assertIsNone(self.poll(11))

    def test_clear_fire_lane_and_wait_for_all_five_spear_tips(self):
        self.s.update(section_signal=0)
        self.gate.hook = 1
        pack(self.q, (_MILITIA, 2))
        self.p["gauge_full"] = self.q["gauge_full"] = 1
        self.m.update({36: body(453, 189), 37: body(531, 212)})
        self.c[30]["hp"] = 0
        for slot, x in enumerate((800, 885), 28):
            self.c[slot] = dict(role=50, form=50, hp=69)
            self.m[slot] = body(x, 200, 0)
        self.assertEqual(self.poll(70), (RIGHT | UP, UP))
        self.assertIsNone(self.poll(105))
        self.m.update({36: body(1466, 183), 37: body(1465, 198)})
        for slot in range(28, 33):
            role = 47 if slot == 28 else 48
            self.c[slot] = dict(role=role, form=role, hp=75)
            self.m[slot] = body(1600, 190, 1)
        self.assertIsNone(self.poll(200))
        self.c[33], self.m[33] = self.c[32].copy(), body(1596, 215, 1)
        self.assertEqual(self.poll(201), (LEFT, UP))
        self.assertEqual(self.poll(205), (RIGHT | B, DOWN | B))

    def test_no_herb_leave_the_leap_lane_and_cover_the_full_spear_line(self):
        self.s.update(section_signal=0)
        self.c[37]["hp"] = 12
        self.m.update({36: body(982, 208), 37: body(985, 228), 28: body(696, 234, 3)})
        self.c[28] = dict(role=50, form=50, hp=23)
        self.c[29]["hp"] = self.c[30]["hp"] = 0
        pack(self.q, (_MILITIA, 2))
        self.assertIsNone(self.poll(3))
        pack(self.q, (_MILITIA, 2), ("0x025C", 1))
        self.assertIsNone(self.poll(4, busy=True))
        self.assertEqual(self.poll(5), (UP, UP))
        self.assertEqual(self.poll(39), (UP, UP))
        self.assertIsNone(self.poll(40))
        self.m.update({36: body(1341, 187), 37: body(1462, 211), 28: body(1701, 195, 1)})
        self.c[28] = dict(role=47, form=47, hp=94)
        for k in range(29, 34):
            self.c[k] = dict(role=48, form=48, hp=75)
            self.m[k] = body(1614, 195, 1)
        self.c[33]["hp"] = 0
        self.assertIsNone(self.poll(70))
        self.c[33]["hp"] = 75
        self.assertEqual(self.poll(71), (UP, UP))
        self.assertEqual(self.poll(74), (UP, DOWN | B))
        self.assertEqual(self.poll(78), (UP, 0))
        self.assertIsNone(self.poll(79))

    def test_the_wounded_spear_heals_once_before_the_swords_land(self):
        self.assertFalse(sword_armour(self.s, self.c))
        self.assertTrue(spear_armour(self.s, self.c))
        self.assertIsNone(self.poll(1, busy=True))
        self.c[37]["hp"] = 42
        self.assertIsNone(self.poll(2))
        self.c[37]["hp"] = 24
        self.m[28]["mode"] = 2
        self.assertIsNone(self.poll(3))
        self.m[28]["mode"] = 1
        self.assertEqual(self.poll(4), (RIGHT, D))
        pack(self.q, (_MILITIA, 1))
        self.assertEqual(self.poll(5), (RIGHT, 0))
        self.assertIsNone(self.poll(6))

    def test_wait_for_both_flanks_then_rejoin_before_breaking_the_upper_gate(self):
        self.assertEqual(self.poll(10), (RIGHT, D))
        pack(self.q, (_MILITIA, 1))
        self.poll(11)
        self.s.update(section_signal=0)
        self.m[36], self.m[37] = body(482, 174), body(486, 198)
        for k, x in enumerate((65508, 579, 605), 28):
            self.c[k], self.m[k] = dict(role=53, form=53, hp=80), body(x, 195, 1)
        self.assertIsNone(self.poll(95))
        self.m[30]["world_x"] = 582
        self.assertEqual(self.poll(96), (D, UP))
        pack(self.p, (CAO_REN_SEAL, 2))
        self.assertEqual(self.poll(97), (RIGHT | UP, UP))
        for k in range(28, 31):
            del self.c[k]
        gates = [(547, 193), (596, 235)]
        self.m[37]["world_x"] = 375
        self.assertIsNone(self.poll(182, gates=gates))
        self.m[37]["world_x"] = 402
        self.assertEqual(self.poll(191, gates=gates)[0], DOWN)
        self.assertIsNone(self.poll(192))
