"""Paired inventory and spacing regressions for the ordinary Kongming duo."""
import unittest

if __package__:
    from .live_duo import Controller
    from .live_well import BOOK, BLADE, FAN, Well
    from .live_items import WATER
    from .pgm import A, DOWN, LEFT, UP
    from .test_live_tactics import body, pack, scene
else:
    from live_duo import Controller
    from live_well import BOOK, BLADE, FAN, Well
    from live_items import WATER
    from pgm import A, DOWN, LEFT, UP
    from test_live_tactics import body, pack, scene


class ArmoryApproach(unittest.TestCase):
    def setUp(self):
        self.ai = Controller()
        self.s, self.c, self.m = scene(who=5)
        self.s.update(chapter=2, phase_byte=6, timer_hint=26)
        self.s["players"][2] = dict(character_id=11)
        self.c[37] = dict(role=13, hp=27)
        self.c[28].update(role=59, hp=55)
        self.m[28], self.m[36], self.m[37] = body(119, 167), body(315, 185), body(458, 247)

    def apply(self, tick=1, guard=()):
        return self.ai._clear_dragon(tick, self.s, self.c, self.m, guard, (A, LEFT))

    def lane(self):
        self.c[37].update(form=13)
        self.c[30] = dict(role=61, hp=32)
        self.m[28], self.m[36], self.m[37] = body(249, 160, 8), body(260, 167), body(232, 169, 3)

    def test_yield_only_while_the_spear_is_connecting(self):
        self.lane()
        self.assertEqual(self.apply(), (DOWN, LEFT))
        self.m[36]["world_y"] = 177
        self.assertEqual(self.apply(2, {1: DOWN}), (A, LEFT))
        self.assertEqual(self.apply(3), (0, LEFT))
        self.m[28]["mode"] = 2
        self.assertEqual(self.apply(4), (A, LEFT))
        self.m[28]["mode"] = 8
        self.assertEqual(self.apply(33), (A, LEFT))
        self.ai._reset_vault()
        self.m[36]["world_y"] = 167
        self.assertEqual(self.apply(102), (DOWN, LEFT))
        self.c[28]["hp"] = 0
        self.assertEqual(self.apply(103), (A, LEFT))

    def test_missing_partner_or_defensive_input_cannot_wait_for_spear(self):
        self.lane()
        for row, key, value in ((self.c[37], "form", 13), (self.c[37], "hp", 27),
                                (self.m[37], "mode", 3), (self.m[28], "world_y", 160),
                                (self.m[36], "world_x", 260)):
            row.pop(key)
            self.assertEqual(self.apply(), (A, LEFT))
            row[key] = value
        self.assertIsNone(self.ai.yield_lane)
        self.s["players"][2]["open_panel"] = True
        self.assertEqual(self.apply(), (A, LEFT))

    def test_pull_away_and_resume_as_soon_as_soldier_follows(self):
        self.assertEqual(self.apply(), (DOWN, 0))
        self.assertEqual(self.apply(2, {2: LEFT}), (DOWN, LEFT))
        self.m[28]["world_y"] = 180
        self.assertEqual(self.apply(3), (A, LEFT))

    def test_no_wait_with_short_timer_several_enemies_or_missing_positions(self):
        self.s["timer_hint"] = 9
        self.assertEqual(self.apply(), (A, LEFT))
        self.s["timer_hint"] = 20
        self.c[29] = dict(role=58, hp=10)
        self.assertEqual(self.apply(), (A, LEFT))
        self.c[29]["hp"] = 0
        self.m[28].pop("world_y")
        self.assertEqual(self.apply(), (A, LEFT))
        self.assertIsNone(self.ai.lure_start)

    def test_bound_and_room_reset(self):
        self.assertEqual(self.apply(15), (DOWN, 0))
        self.assertEqual(self.apply(195), (A, LEFT))
        self.assertEqual(self.apply(196), (A, LEFT))
        self.ai._reset_vault()
        self.assertEqual(self.apply(200), (DOWN, 0))


class WellSharing(unittest.TestCase):
    def setUp(self):
        self.w = Well()
        self.w.chests.update(gate=1, stream_1=2, stream_2=3)
        self.p = {1: dict(character_id=5), 2: dict(character_id=11)}
        self.base = [("0x022C", 4), ("0x0230", 2), ("0x0228", 1), ("0x022D", 3), ("0x022A", 2)]
        pack(self.p[1], *self.base)
        pack(self.p[2], ("0x022A", 2), ("0x022B", 1), (WATER, 1), ("0x0225", 1),
             ("0x021E", 1), ("0x0223", 1), ("0x022C", 1), ("0x0218", 1))

    def test_reserve_room_and_do_not_change_who_hits_the_floating_chest(self):
        self.assertTrue(self.w.book_to_first(self.p))
        self.assertEqual(self.w.assignments(self.p)[1], BOOK)
        self.w.receipts.update({FAN: {"seat": 1}, WATER: {"seat": 1}})
        pack(self.p[1], *self.base, (WATER, 1), (FAN, 1))
        self.assertEqual(self.w.assignments(self.p)[1], BOOK)
        self.w.chests["stream_3"] = 4
        self.assertEqual(self.w.assignments(self.p), (BOOK, BLADE))
        self.w.receipts[BOOK] = {"seat": 1}
        self.assertFalse(self.w.book_to_first(self.p))
        self.assertEqual(self.w.assignments(self.p)[1], BLADE)

    def test_no_handoff_if_water_or_fan_would_be_displaced(self):
        pack(self.p[1], *self.base, ("0x021E", 1))
        self.assertFalse(self.w.book_to_first(self.p))
        pack(self.p[1], *self.base, (FAN, 1))
        self.assertTrue(self.w.book_to_first(self.p))
        self.p[2]["inventory_slot_count"] = 7
        self.assertFalse(self.w.book_to_first(self.p))

    def test_missing_inventory_or_an_existing_book(self):
        self.p[1]["inventory_slot_count"] = None
        self.assertFalse(self.w.book_to_first(self.p))
        pack(self.p[1], (BOOK, 1))
        self.assertFalse(self.w.book_to_first(self.p))
        del self.p[2]["item_candidates"]
        self.assertFalse(self.w.book_to_first(self.p))
