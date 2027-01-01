"""The straggler after a volley must be far enough to exchange weapons."""
import unittest

if __package__:
    from .live_fan_palace import FanPalace
    from .live_leopard import Flank, HALBERD, SPEAR
    from .pgm import A, C, D, LEFT, RIGHT, UP
    from .test_live_tactics import body, pack, scene
else:
    from live_fan_palace import FanPalace
    from live_leopard import Flank, HALBERD, SPEAR
    from pgm import A, C, D, LEFT, RIGHT, UP
    from test_live_tactics import body, pack, scene


class FlankTests(unittest.TestCase):
    def setUp(self):
        s, c, m = scene(seat=2)
        s.update(chapter=5, chapter_signal=7, phase_byte=3, section_signal=4)
        p = s["players"][1] = scene(who=5)[0]["players"][1]
        p.update(weapon_id_hint="0x0262", gauge_full=2)
        q = s["players"][2]
        q.update(weapon_id_hint=SPEAR, gauge_full=4)
        pack(q, ("0x0225", 2), (HALBERD, 1))
        c[36] = dict(hp=78, role=5, form=5)
        m[36], m[37] = body(1768, 192), body(1613, 202)
        for k, xy in enumerate(((1502, 176), (1395, 247), (1406, 180), (1310, 180)), 28):
            m[k], c[k] = body(*xy), dict(hp=112, role=69, form=69)
        self.s, self.c, self.m = s, c, m
        self.p, self.q = p, q
        self.flank = Flank()
        self.palace = FanPalace()
        self.palace.cats = 1
        self.palace.storm = None

    def cover(self):
        return self.flank.cover(90, self.s, [self.m[k] for k in range(28, 32)], self.m[36], self.m[37])

    def tick(self, f):
        return self.flank.poll(f, self.s, self.c, self.m, True)

    def test_cast_needs_spare_weapon_and_three_on_the_upper_lane(self):
        self.q["gauge_full"] = 3
        self.assertFalse(self.cover())
        self.q["gauge_full"] = 4
        self.m[30]["world_y"] = 219
        self.assertFalse(self.cover())
        self.m[30]["world_y"] = 180
        pack(self.q, ("0x0225", 2))
        self.assertFalse(self.cover())
        pack(self.q, ("0x0225", 2), (HALBERD, 1))
        self.assertEqual(self.palace.poll(90, self.s, self.c, self.m)[0], (0, UP))

    def test_no_confirmed_charge_or_fall_no_exchange(self):
        self.assertTrue(self.cover())
        self.assertIsNone(self.tick(135))
        self.assertTrue(self.flank.done)
        self.flank = Flank()
        self.assertTrue(self.cover())
        self.q["gauge_full"] = 3
        for i in (28, 30, 31):
            self.c[i]["hp"] = 0
            self.m[i] = body(1700, 180, 8, -10)
        self.assertEqual(self.tick(184)[0], (0, 0))
        self.m[28]["vertical_offset"] = 0
        self.assertEqual(self.tick(185)[0], (0, C))
        self.q.update(open_panel="items", panel_closed=False)
        self.m[29]["world_y"] = 215
        self.assertEqual(self.tick(186)[0], (0, C))
        self.assertIsNone(self.flank.swap.sent)

    def test_distant_stagger_must_persist_before_switching(self):
        for i in (28, 29, 30):
            self.c[i]["hp"] = 0
        self.m[31].update(mode=8)
        for f in range(5):
            self.assertIsNone(self.tick(f))
        self.m[31]["mode"] = 2
        self.assertIsNone(self.tick(5))
        self.m[31]["mode"] = 8
        for f in range(10, 15):
            self.assertIsNone(self.tick(f))
        self.assertEqual(self.tick(15)[0], (0, C))

    def test_both_attack_the_nearer_leopard_then_restore_the_spear(self):
        self.flank.start, self.flank.held, self.flank.fight = 10, 85, 165
        self.q["weapon_id_hint"] = None
        self.flank.swap.confirmed = HALBERD
        pack(self.q, (SPEAR, 1))
        self.m[36], self.m[37] = body(1545, 246), body(1430, 246)
        self.m[28], self.m[29] = body(1600, 240), body(1400, 244)
        self.c[30]["hp"] = self.c[31]["hp"] = 0
        self.assertEqual(self.tick(165)[0], (RIGHT | A, LEFT))
        self.assertEqual(self.tick(170)[0], (RIGHT, LEFT | A))
        self.c[28]["hp"] = self.c[29]["hp"] = 0
        self.assertEqual(self.tick(171)[0], (0, D))
        self.assertEqual(self.tick(172)[0], (0, 0))
        self.assertFalse(self.flank.done)
        self.assertEqual(self.flank.swap.sent, 171)

    def test_ignore_only_verified_zero_hp_edge_sprite(self):
        self.flank.start, self.flank.held, self.flank.clear = 5, 80, 133
        self.flank.swap.confirmed = SPEAR
        for i in range(28, 32):
            self.c[i]["hp"] = 0
        self.m[36] = body(1575, 246)
        self.s["edge_attacks"] = [dict(slot=4)]
        self.assertEqual(self.tick(190)[0], (LEFT, 0))
        self.s["edge_attacks"] = [dict(slot=7)]
        self.assertIsNone(self.tick(191))
        self.s["edge_attacks"] = []
        self.c[28].update(role=9, hp=1408)
        self.assertIsNone(self.tick(192))
