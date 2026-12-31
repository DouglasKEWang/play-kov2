"""Two-gauge rear guard following the Chifeng mountain entrance."""
import unittest

if __package__:
    from .live_mountain_ride import MountainRide
    from .live_pair_board import RaftEvasion
    from .pgm import A, D, DOWN, LEFT, RIGHT, UP
    from .test_live_mountain_ride import MountainCase, actor, foot, player
else:
    from live_mountain_ride import MountainRide
    from live_pair_board import RaftEvasion
    from pgm import A, D, DOWN, LEFT, RIGHT, UP
    from test_live_mountain_ride import MountainCase, actor, foot, player


class ChifengRide(MountainCase):
    def setUp(self):
        super().setUp()
        self.plan = MountainRide()
        self.a.update(player("0x0262", "0x023A", 4), equipment_slot_count=1,
                      equipment_candidates=[dict(slot=1, count=1, id="0x026D")])
        self.b.update(gauge_full=2, equipment_slot_count=1,
                      equipment_candidates=[dict(slot=1, count=1, id="0x026B")])
        self.m[28] = foot(1729, 190, 1)
        self.m[36], self.m[37] = foot(1568, 189), foot(1568, 209)
        for k, role in ((29, 48), (30, 58), (31, 59)):
            self.c[k], self.m[k] = actor(role, 55), foot(885, 185, 1)

    def test_hold_until_pursuers_close_then_verify_each_item(self):
        self.b.update(gauge_full=0)
        self.assertIsNone(self.tick())
        self.assertFalse(self.plan.sword_front)
        self.b.update(gauge_full=2)
        self.assertEqual(self.tick(), (0, 0))
        self.assertTrue(self.plan.sword_front)
        self.m[31]["world_x"] = 1330
        self.assertEqual(self.tick(), (0, 0))
        self.m[31]["world_x"] = 1370
        self.assertEqual(self.tick(), (D, D))
        self.a["item_candidates"][0]["count"] = 3
        self.assertEqual(self.tick(), (0, 0))
        self.assertEqual(self.plan.paid, {1})
        self.b.update(inventory_slot_count=0, item_candidates=[])
        self.tick()
        self.assertEqual(self.plan.paid, {1, 2})
        self.assertFalse(self.plan.confirmed)

    def test_book_only_when_pinned_on_the_elephant_with_zero_meter(self):
        r = self.plan
        r.sword_front = r.confirmed = True
        r.wall_wheels = {}
        self.c[36]["role"] = 26
        self.m[28] = foot(1599, 247, 8)
        self.c[28]["hp"] = 387
        self.m[37] = foot(1568, 247)
        self.b.update(player("0x0243", "0x0226", 1), gauge_full=0)
        def respond():
            r.move.clear()
            return r._respond(300, self.s, self.c, self.m, 2, self.b)
        for obj, field, val in ((self.b, "gauge_full", 1), (self.b, "open_panel", "items"),
                                (self.m[28], "world_y", 195), (self.m[28], "mode", 2),
                                (self.c[28], "hp", 429), (self.c[36], "role", 5)):
            old = obj.get(field)
            obj[field] = val
            self.assertNotEqual(respond(), D)
            self.assertIsNone(r.book_at)
            obj[field] = old
        r.sword_front = False
        self.assertNotEqual(respond(), D)
        r.sword_front = True
        self.assertEqual(respond(), D)
        self.assertNotEqual(respond(), D)

    def foot_party(self):
        self.plan.confirmed = self.plan.sword_front = True
        self.plan.extra = self.f - 50
        self.c[28].update(role=45, form=45, hp=198)
        self.c[36].update(role=26, hp=49)
        self.c[37].update(hp=19)
        self.b["gauge_full"] = 0
        self.m[28] = foot(1594, 205)
        self.m[36] = foot(1568, 231, 6)
        self.m[37] = foot(1404, 192)

    def follow(self, keys):
        self.f += 1
        result = self.plan.follow(self.f, self.s, self.c, self.m, keys)
        return result[1] if result else keys

    def test_dismount_only_evades_two_live_spears_after_getting_up(self):
        self.foot_party()
        self.m[29] = foot(1416, 186)
        self.m[31] = foot(1536, 178)
        self.assertEqual(self.follow((RIGHT, A)), (RIGHT, A))
        self.c[31] = actor(48, 74)
        self.m[37]["mode"] = 8
        self.assertEqual(self.follow((RIGHT, A)), (RIGHT, A))
        self.m[37]["mode"] = 2
        self.assertEqual(self.follow((RIGHT, A)), (RIGHT, LEFT | DOWN))
        self.assertEqual(self.follow((RIGHT, D)), (RIGHT, D))
        self.assertEqual(self.follow((RIGHT, A)), (RIGHT, A))

    def test_keep_spear_input_until_zhao_commits_and_preserve_it_during_lightning(self):
        self.foot_party()
        self.c[36]["role"] = 5
        self.m[36], self.m[37] = foot(1510, 235), foot(1538, 235)
        self.m[28] = foot(1634, 228, 8)
        self.c[28]["hp"] = 92
        self.b["gauge_full"] = 1
        self.assertEqual(self.follow((RIGHT, DOWN)), (RIGHT, DOWN))
        self.assertEqual(self.follow((RIGHT, A)), (RIGHT, A))
        for i in range(2):
            self.assertEqual(self.follow((RIGHT, DOWN)), (RIGHT, DOWN))
        self.assertEqual(self.follow((RIGHT, DOWN)), (LEFT, DOWN))
        self.assertEqual(self.follow((RIGHT, UP | A)), (LEFT, UP | A))
        self.c[28]["hp"] = 0
        self.assertEqual(self.follow((RIGHT, DOWN)), (RIGHT, DOWN))

    def test_raft_waits_for_water_and_preserves_spear_input(self):
        self.plan = RaftEvasion()
        self.s.update(phase_byte=4, section_signal=3)
        self.a["equipment_candidates"][0]["id"] = "0x026F"
        self.b["equipment_candidates"][0]["id"] = "0x026D"
        self.a["gauge_full"] = 2
        self.m[36], self.m[37] = foot(1305, 197), foot(1298, 215)
        self.c[36]["hp"], self.c[37]["hp"] = 48, 49
        for i, role, x, y in ((28, 55, 1050, 170), (29, 68, 1222, 220), (30, 68, 932, 220)):
            self.c[i] = actor(role, 77)
            self.m[i] = foot(x, y, 1 if i > 28 else 2)
        self.assertIsNone(self.tick())
        self.b.update(player("0x0243", "0x021B", 1))
        self.assertIsNone(self.tick(busy=True))
        self.assertIsNone(self.tick((UP, D)))
        self.m[28]["world_x"] -= 70
        self.assertIsNone(self.tick())
        self.m[28]["world_x"] += 70
        self.assertEqual(self.tick((UP, A)), (DOWN, A))
        self.assertEqual(self.tick((LEFT, RIGHT)), (DOWN, RIGHT))
        self.m[36]["mode"] = 8
        self.assertIsNone(self.tick())
        self.m[36]["mode"] = 2
        self.assertIsNone(self.tick())

    def test_recalled_cao_ren_can_attack_directly_only_in_melee(self):
        r = self.plan
        r.sword_front = r.confirmed = r.called = True
        self.c[36]["role"] = 26
        self.m[28] = foot(1599, 191, 8)
        self.assertEqual(r._respond(15, self.s, self.c, self.m, 1, self.a), RIGHT | A)
        self.assertEqual(r._respond(16, self.s, self.c, self.m, 1, self.a), 0)
        self.m[28]["world_x"] = 1687
        self.assertEqual(r._respond(23, self.s, self.c, self.m, 1, self.a), DOWN)
        r.move.clear()
        self.m[28]["world_x"] = 1599
        self.c[28].update(role=45, form=45)
        self.assertEqual(r._respond(24, self.s, self.c, self.m, 1, self.a), DOWN)
