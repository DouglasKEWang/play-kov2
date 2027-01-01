"""Reserve the rear guard and distinguish a live gate from a remembered one."""
import unittest

if __package__:
    from .live_mountain_gate import MountainGate
    from .live_mountain_ride import MountainRide
    from .pgm import D, DOWN, RIGHT, UP
    from .test_live_tactics import body, pack, scene
else:
    from live_mountain_gate import MountainGate
    from live_mountain_ride import MountainRide
    from pgm import D, DOWN, RIGHT, UP
    from test_live_tactics import body, pack, scene


class RematchPassTests(unittest.TestCase):
    def setUp(self):
        s, c, m = scene(seat=2)
        s.update(chapter=6, chapter_signal=6, phase_byte=0, section_signal=0,
                 enemies=[], camera=dict(x=128, y=20))
        p = s["players"][1] = scene(who=5)[0]["players"][1]
        q = s["players"][2]
        p.update(weapon_id_hint="0x0262", gauge_full=0)
        q.update(weapon_id_hint="0x0243", gauge_full=2)
        for i, armor in ((1, "0x026D"), (2, "0x026B")):
            s["players"][i].update(equipment_slot_count=1, sprite_index=i-1,
                                   equipment_candidates=[dict(slot=1, id=armor, count=1)])
            s["sprites"][i-1][5] = 0
        pack(p, ("0x022A", 3), ("0x0230", 4), ("0x0233", 3))
        pack(q, ("0x0225", 1), ("0x025C", 1), ("0x0213", 1))
        c.pop(28)
        del m[28]
        c[36] = dict(hp=104, role=5, form=5)
        m[36], m[37] = body(457, 175), body(492, 200)
        s["sprites"] += [(x, y, 128, 86, 8, 0, 0x78BF9C) for x, y in [(355, 99), (404, 141)]]
        self.s, self.c, self.m, self.p, self.q = s, c, m, p, q
        self.plan = MountainGate()

    def go(self, f, busy=False):
        return self.plan.poll(f, self.s, self.c, self.m, (RIGHT, RIGHT), busy=busy)

    def test_only_one_real_throw_and_wait_for_debit(self):
        self.assertEqual(self.go(1)[1], (D, DOWN))
        self.assertFalse(self.plan.rematch_pass.paid)
        self.assertEqual(self.go(2)[1][0], 0)
        pack(self.p, ("0x022A", 2), ("0x0230", 4), ("0x0233", 3))
        self.assertEqual(self.go(3)[1][0], 0)
        self.assertTrue(self.plan.rematch_pass.paid)
        self.assertIsNone(self.go(33))

    def test_gate_and_direction_required(self):
        self.assertIsNone(self.go(1, busy=True))
        self.s["sprites"][0][5] = 1
        self.assertIsNone(self.go(2))
        self.s["sprites"][0][5] = 0
        self.s["sprites"].pop()
        self.assertIsNone(self.go(3))

    def test_captain_needs_unspent_bead_and_a_spare_charge(self):
        self.assertEqual(self.go(1)[1], (D, DOWN))
        pack(self.p, ("0x022A", 2), ("0x0230", 4), ("0x0233", 3))
        self.go(5)
        self.c[28] = dict(role=47, form=47, hp=94)
        self.m[28], self.m[36], self.m[37] = body(1716, 195, 1), body(1450, 189), body(1417, 214)
        self.q["gauge_full"] = 1
        self.assertIsNone(self.go(190))
        self.q["gauge_full"] = 2
        self.assertEqual(self.go(191)[1], (D, UP))
        self.assertEqual(self.go(192)[1][0], 0)
        pack(self.p, ("0x022A", 1), ("0x0230", 4), ("0x0233", 3))
        self.go(195)
        self.assertTrue(self.plan.rematch_pass.volley_paid)
        self.assertIsNone(self.go(225))

    def test_xiahou_and_tiger_require_both_stacks_and_the_spare(self):
        self.s.update(section_signal=1)
        self.c[28] = dict(role=42, form=42, hp=704)
        self.m[28], self.m[36], self.m[37] = body(1729, 190, 1), body(1568, 188), body(1566, 205)
        for k, role in ((29, 48), (30, 58), (31, 59)):
            self.c[k], self.m[k] = dict(role=role, form=role, hp=55), body(885, 185, 1)
        ride = MountainRide()
        for code in ("0x0213", "0x025C"):
            pack(self.q, (code, 1))
            self.assertIsNone(ride.poll(1, self.s, self.c, self.m, (0, 0)))
        pack(self.q, ("0x0213", 1), ("0x025C", 1))
        pack(self.p, ("0x0230", 4), ("0x0233", 3))
        self.assertEqual(ride.poll(2, self.s, self.c, self.m, (0, 0))[1], (0, 0))
        self.m[31]["world_x"] = 1400
        self.assertEqual(ride.poll(3, self.s, self.c, self.m, (0, 0))[1], (D, D))
        self.assertEqual(ride.spear_tiger.ally, 29)
        self.assertTrue(ride.spear_tiger.close_mount)
