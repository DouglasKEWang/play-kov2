"""The third drifting chest and blinking rewards in the China 204 well."""
import unittest

if __package__:
    from .live_well import BLADE, BOOK, FAN, Well, Supplies, items
    from .pgm import A, LEFT, RIGHT
else:
    from live_well import BLADE, BOOK, FAN, Well, Supplies, items
    from pgm import A, LEFT, RIGHT


class LastChest(unittest.TestCase):
    def setUp(self):
        self.two = Supplies(2)
        self.two.used["0x022A"] = 1
        self.two.wait = 200
        self.box = dict(source="stream_3", floating=True, position_valid=True)
        self.s = dict(chests=[self.box], drops=[])
        self.choice = "0x022A", 1

    def test_pause_only_second_use_of_the_same_stack(self):
        self.assertTrue(self.two.wait_for_chest(211, self.s, self.choice))
        self.assertFalse(self.two.wait_for_chest(211, self.s, ("0x022D", 1)))
        self.assertFalse(self.two.wait_for_chest(211, self.s, ("0x022A", 2)))
        self.two.seat = 1
        self.assertFalse(self.two.wait_for_chest(211, self.s, self.choice))

    def test_release_as_soon_as_book_drops_even_if_lid_still_visible(self):
        self.s["drops"] = [dict(item_id=BOOK)]
        self.assertFalse(self.two.wait_for_chest(211, self.s, self.choice))

    def test_box_must_be_close_and_live_and_wait_is_bounded(self):
        self.assertFalse(self.two.wait_for_chest(321, self.s, self.choice))
        self.box.update(position_valid=False)
        self.assertFalse(self.two.wait_for_chest(211, self.s, self.choice))
        self.box.update(position_valid=True, floating=False)
        self.assertFalse(self.two.wait_for_chest(211, self.s, self.choice))
        self.box.update(source="stream_2", floating=True)
        self.assertFalse(self.two.wait_for_chest(211, self.s, self.choice))


class SplitRewards(unittest.TestCase):
    def setUp(self):
        p = dict(position_valid=True, hp_pixels=28, inventory_slot_count=0,
                 equipment_candidates=[], equipment_slot_count=0,
                 lives_with_current=1, item_candidates=[])
        self.s = dict(players={1: dict(p, character_id=5), 2: dict(p, character_id=11)},
                      camera=dict(x=366, y=0), drops=[
                          dict(item_id=BLADE, center_x=387, lane_y=188),
                          dict(item_id=FAN, center_x=384, lane_y=193)])
        self.m = {n: dict(mode=2, vertical_offset=0, world_x=670, world_y=193) for n in (36, 37)}
        self.well = Well()
        self.well.receipts = {items.WATER: {"seat": 1}, BOOK: {"seat": 2}}

    def step(self, f, i):
        return self.well._locate(f, self.s, self.m, i, FAN if i == 1 else BLADE)

    def test_armour_first_and_no_blind_pickup_during_blink(self):
        self.assertEqual(self.step(500, 1), 0)
        self.assertEqual(self.step(500, 2), RIGHT)
        self.s["drops"] = []
        self.assertEqual(self.step(501, 1), 0)
        self.assertEqual(self.step(501, 2), RIGHT)
        self.m[37]["world_x"] = 753
        self.assertEqual(self.step(502, 2), 0)
        self.s["drops"] = [dict(item_id=BLADE, center_x=387, lane_y=188)]
        self.assertEqual(self.step(503, 2), A)

    def test_first_fan_needs_a_free_weapon_slot_and_must_be_an_upgrade(self):
        p = self.s["players"][1]
        self.s["drops"] = self.s["drops"][1:]
        p.update(inventory_slot_count=1, item_candidates=[dict(slot=1, id="0x0248", count=1)])
        self.assertEqual(self.step(401, 1), 0)
        p.update(inventory_slot_count=0, item_candidates=[], weapon_id_hint="0x0262")
        self.assertEqual(self.step(402, 1), 0)
        p["weapon_id_hint"] = None
        self.assertEqual(self.step(403, 1), RIGHT)

    def test_armour_slot_must_be_read_before_picking_up(self):
        self.m[37]["world_x"] = 753
        del self.s["players"][2]["equipment_slot_count"]
        self.assertEqual(self.step(503, 2), 0)

    def test_keep_both_armors_and_take_the_fan_from_the_clear_side(self):
        for i, code in ((1, "0x026A"), (2, "0x026B")):
            self.s["players"][i].update(equipment_slot_count=1,
                                        equipment_candidates=[dict(id=code, slot=1, count=1)])
        self.well._blade_owner(self.s["players"])
        self.s["drops"][1]["lane_y"] = 190
        self.m[36].update(world_x=737, world_y=190)
        self.assertEqual(self.step(500, 2), 0)
        self.assertFalse(self.step(500, 1) & A)
        self.m[36]["world_y"] = 198
        self.assertEqual(self.step(501, 1), A)
        self.assertEqual(self.step(502, 1), 0)
        self.s["drops"].pop()
        self.assertFalse(self.step(522, 1) & A)
        self.assertNotIn(BLADE, self.well.receipts)

    def test_caster_can_clear_the_pile_when_only_the_caster_needs_armor(self):
        self.s["players"][2].update(equipment_slot_count=1,
                                    equipment_candidates=[dict(id="0x026B", slot=1, count=1)])
        for i, code in ((1, items.WATER), (2, BOOK)):
            self.s["players"][i].update(inventory_slot_count=1,
                                        item_candidates=[dict(id=code, slot=1, count=1)])
        self.well.inside, self.well.opened = 1, 250
        self.m[36].update(world_x=753, world_y=188)
        self.assertEqual(self.well.collect(500, self.s, self.m)[1:], (A, 0))
        self.assertNotIn(BLADE, self.well.receipts)
        self.s["players"][1].update(equipment_slot_count=1,
                                    equipment_candidates=[dict(id=BLADE, slot=1, count=1)])
        self.s["drops"].pop(0)
        self.assertEqual(self.well.collect(520, self.s, self.m)[1:], (A, 0))
        self.assertEqual(self.well.receipts[BLADE]["seat"], 1)
        self.assertNotIn(FAN, self.well.receipts)

    def test_last_known_position_is_in_world_coordinates_and_expires(self):
        self.assertEqual(self.step(100, 1), 0)
        self.s["drops"] = []
        self.s["camera"]["x"] = 150
        self.well.receipts[BLADE] = {"seat": 2}
        self.assertEqual(self.step(101, 1), RIGHT)
        self.assertTrue(self.step(109, 1) & LEFT)

    def test_ordinary_drops_are_unaffected(self):
        self.s["drops"][0]["center_x"] -= 50
        self.assertEqual(self.step(100, 1), RIGHT)
        self.s["drops"] = []
        self.assertTrue(self.step(101, 1) & LEFT)

    def test_both_receipts_are_required(self):
        del self.well.receipts[BOOK]
        self.step(100, 2)
        self.s["drops"] = []
        self.assertTrue(self.step(101, 2) & LEFT)

    def test_disappearing_armour_does_not_reserve_the_fan_forever(self):
        self.assertEqual(self.step(200, 1), 0)
        self.s["drops"].pop(0)
        self.assertEqual(self.step(201, 1), 0)
        self.assertEqual(self.step(209, 1), RIGHT)
