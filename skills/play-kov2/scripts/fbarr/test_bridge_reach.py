"""The front line is still healthy when only the caster needs cover."""
import unittest

if __package__:
    from . import test_live_bridge
    from .pgm import C, DOWN, LEFT, UP
else:
    import test_live_bridge
    from pgm import C, DOWN, LEFT, UP


class LongReach(unittest.TestCase):
    def setUp(self):
        case = test_live_bridge.BridgeTest()
        case.setUp()
        case.fully_supplied()
        self.b, self.s, self.c, self.m = case.b, case.s, case.c, case.m
        self.p, self.pair = case.pair[1], case.pair
        self.p["gauge_full"] = 3
        self.c[36]["hp"], self.c[37]["hp"] = 17, 71
        self.m[28].update(world_x=1530, world_y=172, mode=3)
        self.m[36].update(world_y=163)
        self.m[37].update(world_y=180)

    def observe(self, f=10, **kwargs):
        self.b.observe(f, self.s, self.c, recruit=False, rematch=False, **kwargs)

    def refilled(self):
        self.observe()
        self.p.update(gauge_full=1)
        self.observe(11)
        self.p.update(gauge_full=5, item_candidates=[])
        self.observe(12)

    def dodge(self, existing=None):
        guarded = dict(existing or {})
        self.b.long_reach(self.s, self.c, self.m, guarded, {})
        return guarded

    def test_a_lone_wounded_caster_is_not_the_two_full_reserve_plan(self):
        self.observe()
        self.assertTrue(self.b.backed and self.b.launcher and self.b.cover)
        self.assertFalse(self.b.stocked)
        self.assertFalse(self.dodge())
        self.p.update(gauge_full=5)
        self.observe(11)
        self.assertFalse(self.dodge())
        self.p.update(gauge_full=1, item_candidates=[])
        self.observe(12)
        self.assertFalse(self.dodge())

    def test_incomplete_inventory_spare_life_and_healthy_pair_stay_out(self):
        for first, second, hp in ((dict(gauge_full=5), {}, 71), (dict(lives_with_current=2), {}, 71),
                                  ({}, dict(item_candidates=None), 71), ({}, dict(gauge_full=4), 71),
                                  ({}, dict(weapon_id_hint=None), 71), ({}, {}, 88)):
            with self.subTest(first=first, second=second, health=hp):
                self.setUp()
                self.pair[1].update(first)
                self.pair[2].update(second)
                self.c[37]["hp"] = hp
                self.observe()
                self.assertFalse(self.b.backed)
                self.c[37]["hp"] = 70
                self.observe(11)
                self.assertFalse(self.b.backed)

    def test_front_can_keep_the_book_if_the_caster_survives_two_light_hits(self):
        self.c[36]["hp"] = 22
        self.observe()
        self.assertTrue(self.b.emergency and self.b.cover and self.b.launcher)
        self.assertFalse(self.b.backed)
        self.c[36]["hp"] = 9
        self.observe(20)
        self.assertFalse(self.b.backed)

    def test_upper_and_lower_edge_need_room_beyond_the_attack(self):
        self.refilled()
        self.assertEqual(self.dodge(), {1: DOWN, 2: DOWN})
        self.m[28]["world_y"] = 211
        self.m[37]["world_y"] = 218
        self.assertEqual(self.dodge(), {2: UP})
        self.m[37]["world_y"] = 179
        self.assertEqual(self.dodge(), {2: 0})

    def test_a_healthy_spear_keeps_the_ordinary_opening_without_losing_refill_windows(self):
        self.p.update(weapon_id_hint="0x024C", gauge_full=2)
        self.pair[2]["weapon_id_hint"] = "0x0243"
        self.c[36]["hp"], self.c[37]["hp"] = 23, 88
        self.observe()
        self.assertTrue(self.b.enabled and self.b.emergency)
        self.assertFalse(self.b.launcher or self.b.cover or self.b.backed or self.b.stocked)
        self.p.update(gauge_full=5, item_candidates=[])
        self.pair[2]["gauge_full"] = 1
        self.observe(11)
        self.assertTrue(self.b.emergency)
        self.assertFalse(self.b.recovered or self.dodge())

    def test_refill_permission_requires_two_independent_bottles_and_verified_upgrades(self):
        for reason in ("no_water", "stack", "sword", "starter", "reserve", "healthy", "later"):
            with self.subTest(reason=reason):
                self.setUp()
                self.p.update(weapon_id_hint="0x024C", gauge_full=2)
                self.pair[2]["weapon_id_hint"] = "0x0243"
                self.c[36]["hp"], self.c[37]["hp"] = 23, 88
                if reason == "no_water":
                    self.p["item_candidates"] = []
                elif reason == "stack":
                    self.pair[2]["item_candidates"][0]["count"] = 2
                elif reason == "sword":
                    self.p["weapon_id_hint"] = "0x0248"
                elif reason == "starter":
                    self.pair[2]["weapon_id_hint"] = "0x0242"
                elif reason == "reserve":
                    self.pair[2]["lives_with_current"] = 2
                elif reason == "healthy":
                    self.c[36]["hp"] = 25
                elif reason == "later":
                    self.c[36]["hp"] = 51
                    self.observe(9)
                    self.c[36]["hp"] = 23
                self.observe()
                self.assertFalse(self.b.emergency or self.b.backed)

    def test_require_a_grounded_reachable_attack_and_an_idle_seat(self):
        self.refilled()
        self.assertEqual(self.dodge({1: LEFT | C}), {1: LEFT | C, 2: DOWN})
        self.m[37]["mode"] = 6
        self.assertEqual(self.dodge(), {1: DOWN})
        self.m[28]["vertical_offset"] = -20
        self.assertFalse(self.dodge())
        self.m[28].update(vertical_offset=0, world_x=1640)
        self.assertFalse(self.dodge())
        self.m[28].update(world_x=1380)
        self.assertFalse(self.dodge())
        self.m[28].update(world_x=1530)
        self.s["prompt"] = "choice"
        self.assertFalse(self.dodge())
        self.s["prompt"] = None
        self.observe(15)
        self.assertFalse(self.dodge())

    def test_a_dead_partner_does_not_disable_the_surviving_spear(self):
        self.refilled()
        self.pair.pop(1)
        self.c[36]["hp"] = 0
        self.observe(13)
        self.assertEqual(self.dodge(), {2: DOWN})
        self.c[28]["hp"] = 1
        self.observe(14)
        self.assertFalse(self.dodge())
