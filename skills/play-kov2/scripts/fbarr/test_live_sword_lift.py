"""China 204: distance, hit confirmation and recruit timing with the Chifeng sword."""
import unittest
from types import SimpleNamespace

if __package__:
    from .live_bagua_kings import BaguaKings, CAO_REN_SEAL, WATER, _SAILORS
    from .live_king_relief import Relief
    from .live_twin_kings import TwinKings
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .test_live_tactics import body, pack
    from .test_live_twin_kings import entry
else:
    from live_bagua_kings import BaguaKings, CAO_REN_SEAL, WATER, _SAILORS
    from live_king_relief import Relief
    from live_twin_kings import TwinKings
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from test_live_tactics import body, pack
    from test_live_twin_kings import entry


class SwordLiftTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = entry()
        self.s.update(section_signal=6)
        self.a, self.b = self.s["players"].values()
        self.a.update(weapon_id_hint="0x0262", gauge_full=1)
        self.b.update(gauge_full=0)
        pack(self.a, (CAO_REN_SEAL, 1))
        pack(self.b, (WATER, 1), (_SAILORS, 1))
        self.m.update({36: body(1520, 168), 37: body(1456, 183),
                       29: body(1694, 180), 30: body(1714, 220)})
        self.ai = TwinKings()

    def poll(self, f):
        action = self.ai.poll(f, self.s, self.c, self.m)
        return action[1:] if action else None

    def test_wait_for_the_entrance_and_the_equipped_sword(self):
        self.s["pause_combat"] = True
        self.m[29]["world_x"] = 1662
        self.assertIsNone(self.poll(1))
        self.s["pause_combat"] = False
        pack(self.a)
        self.assertIsNone(self.poll(2))
        pack(self.a, (CAO_REN_SEAL, 1))
        self.a["weapon_id_hint"] = "0x024D"
        self.assertIsNone(self.poll(3))
        self.a["weapon_id_hint"] = "0x0262"
        self.assertEqual(self.poll(4), (0, 0))

    def test_wait_for_sword_knockback_before_the_first_bird(self):
        self.assertIsNone(self.poll(0))
        self.m[29]["world_x"] = 1662
        self.assertEqual(self.poll(1), (0, 0))
        self.m[29]["world_x"] = 1623
        self.assertEqual(self.poll(2), (0, 0))
        self.m[29]["world_x"] = 1618
        self.assertEqual([self.poll(f) for f in range(3, 9)], [(UP, 0)]*3 + [(DOWN | B, 0)]*3)
        self.a["gauge_full"] = 0
        self.m.update({29: body(1604, 198, 12, -24), 30: body(1590, 190, 12, -25)})
        self.assertEqual(self.poll(9), (0, D))
        self.s["section_signal"] = 7
        pack(self.b, (_SAILORS, 1))
        self.b["gauge_full"] = 5
        self.assertEqual(self.poll(10), (0, 0))
        self.s["effects"] = {"bagua": {"stone_ticks": 165}}
        self.m.update({36: body(1547, 201), 37: body(1564, 197)})
        self.assertEqual(self.poll(11), (RIGHT | A, RIGHT))
        self.c[29]["hp"], self.c[30]["hp"] = 688, 692
        self.m.update({29: body(1640, 198, 8, -70), 30: body(1626, 190, 8, -68)})
        self.poll(12)
        self.assertIsNone(self.ai.bagua.launch)
        self.m[29]["world_x"] = 1661
        self.m[30]["world_x"] = 1647
        self.assertEqual(self.poll(13)[1], DOWN)
        self.assertEqual(self.ai.bagua.launch, 13)
        self.assertTrue(self.ai.bagua.sword)

    def relief(self):
        self.c[36].update(role=26, form=5, hp=35)
        self.c[29]["hp"], self.c[30]["hp"] = 300, 35
        self.a.update(gauge_full=0)
        self.s.update(section_signal=7)
        pack(self.b, (_SAILORS, 1))
        t = self.ai.bagua = BaguaKings()
        t.enter, t.sun, t.cao, t.last = 1, 29, 30, 12
        t.sword, t.launch = True, 7
        t.water = SimpleNamespace(done=True)
        r = t.relief = Relief(13, 29, 30, 35, sword=True)
        r.rider = True
        return t, r

    def test_hud_loss_is_bounded_and_cannot_confirm_a_new_item(self):
        t, r = self.relief()
        blank = dict(self.s, section_signal=None, chapter=None, players={}, pause_combat=True)
        for key, value in (("position_suspended", True), ("prompt", "continue"), ("chapter_signal", 5)):
            self.ai.quiet_frame(13, dict(blank, **{key: value}), self.c)
            self.assertEqual(t.last, 12)
        r.wheel[0] = object()
        self.ai.quiet_frame(13, blank, self.c)
        self.assertEqual(t.last, 12)
        r.wheel[0] = None
        r.actions[0] = (11, 26, "236B", RIGHT, 30)
        for f in (13, 14, 15):
            self.ai.quiet_frame(f, blank, self.c)
        self.assertEqual((t.last, r.last, self.ai.last), (14, 14, 14))
        self.assertEqual(r.actions, [None, None])
        self.assertIsNone(self.poll(16))

    def test_cao_ren_covers_the_last_bar_and_then_steps_out_of_the_lane(self):
        t, r = self.relief()
        self.b["gauge_full"] = 1
        self.assertEqual(self.poll(13)[1], D)
        pack(self.b)
        self.assertNotEqual(self.poll(14)[1], D)
        self.assertIn(_SAILORS, r.paid)
        self.c[30]["hp"] = 0
        self.s.update(position_suspended=True, pause_combat=True)
        self.assertEqual(self.poll(15), (0, 0))
        self.s.update(position_suspended=False, pause_combat=False)
        self.m.update({29: body(1821, 247, 8), 36: body(1753, 247), 37: body(1835, 240)})
        self.assertEqual(self.poll(16), (UP, LEFT | C))
        self.c[29]["hp"] = 0
        self.assertIsNone(self.poll(17))
