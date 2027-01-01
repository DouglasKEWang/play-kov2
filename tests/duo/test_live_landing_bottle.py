"""Check a full bag and the actual landing before discarding smoke."""
import unittest
from types import SimpleNamespace

if __package__:
    from .live_landing_bottle import LandingBottle, WATER, SMOKE
    from .pgm import A, B, C, LEFT, RIGHT
    from .test_live_tactics import body, pack, scene
else:
    from live_landing_bottle import LandingBottle, WATER, SMOKE
    from pgm import A, B, C, LEFT, RIGHT
    from test_live_tactics import body, pack, scene


class LandingTests(unittest.TestCase):
    def setUp(self):
        s, c, m = scene(seat=2)
        self.p = s["players"][1] = scene(who=5)[0]["players"][1]
        self.q = s["players"][2]
        s.update(chapter=6, chapter_signal=6, phase_byte=4, section_signal=3,
                 timer_hint=27, enemies=[dict(slot=2)], edge_attacks=[],
                 drops=[dict(item_id=WATER, center_x=39, lane_y=221)])
        self.p.update(weapon_id_hint="0x0262", gauge_full=1, center_x=230, lane_y=220)
        self.q.update(weapon_id_hint="0x0243")
        self.rows = [(k, 1) for k in ("0x022D", "0x0225", "0x0226", "0x022A", "0x0212", "0x0218", "0x021E")]
        pack(self.p, (SMOKE, 3), *self.rows)
        pack(self.q, ("0x025C", 1), *self.rows)
        m[36], m[37] = body(1230, 220), body(1110, 220, 6)
        c[36] = dict(role=5, form=5, hp=44)
        for i, role in enumerate((55, 68, 68), 28):
            c[i] = dict(role=role, form=role, hp=0)
        self.s, self.c, self.m, self.plan = s, c, m, LandingBottle()

    def step(self, frame, busy=False):
        return self.plan.poll(frame, self.s, self.c, self.m, (RIGHT, RIGHT), busy)

    def test_stop_chasing_only_the_last_axeman_in_launcher_range(self):
        chain = SimpleNamespace(move="梨花刺", hit=True, side=LEFT, slot=2)
        finish = lambda: self.plan.finish_in_place(self.s, self.c, self.m, chain)
        self.c[29]["hp"] = 7
        self.m.update({29: body(1016, 220, 8, -4), 37: body(1105, 214)})
        self.assertTrue(finish())
        self.c[30]["hp"] = 1
        self.assertFalse(finish())
        self.c[30]["hp"] = 0
        self.m[29]["world_x"] = 960
        self.assertFalse(finish())
        self.m[29]["world_x"] = 1016
        self.s["drops"].clear()
        self.assertFalse(finish())

    def test_receipt_requires_the_bottle_not_just_a_vacant_slot(self):
        self.assertEqual(self.step(8)[1], (B | C, RIGHT))
        self.assertEqual(self.step(9)[1], (0, RIGHT))
        pack(self.p, *self.rows)
        self.p["center_x"] = 39
        for f in range(10, 19):
            self.assertEqual(self.step(f)[1], (0, RIGHT))
        self.assertEqual(self.step(19)[1], (A, RIGHT))
        self.assertIsNone(self.plan.taken)
        pack(self.p, (WATER, 1), *self.rows)
        self.assertIsNone(self.step(20))
        self.assertEqual(self.plan.taken, 20)
        self.assertIsNone(self.step(21))

    def test_cancel_if_the_item_disappears_during_selection(self):
        pack(self.p, *self.rows, (SMOKE, 3))
        self.assertEqual(self.step(10)[1], (C, RIGHT))
        self.p.update(open_panel="items", panel_closed=False)
        self.s["drops"] = []
        self.c[29]["hp"] = 1
        self.assertEqual(self.step(11)[1], (C, RIGHT))
        self.assertIsNone(self.step(12))
        self.assertIsNone(self.plan.sent)

    def test_do_not_spend_a_stack_unnecessarily(self):
        self.assertIsNone(self.step(1, True))
        self.s["timer_hint"] = 3
        self.assertIsNone(self.step(2))
        self.s["timer_hint"] = 15
        self.s["hit_lanes"] = [dict(seat_candidate=1)]
        self.assertIsNone(self.step(3))
        self.s["hit_lanes"] = []
        self.s["edge_attacks"] = [dict(slot=6)]
        self.assertIsNone(self.step(4))
        self.s["edge_attacks"] = []
        self.c[29]["hp"] = 1
        self.assertIsNone(self.step(5))
        self.c[29]["hp"] = 0
        pack(self.q, ("0x025C", 1), *self.rows[:-1])
        self.assertIsNone(self.step(6))
        self.assertIsNone(self.plan.sent)
