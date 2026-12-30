"""Test the two-foot-line pickup through the post-fight supplies entry point."""

import unittest

if __package__:
    from . import live_duo_supplies as supplies, live_items as items
    from .pgm import A, DOWN, UP
    from .test_live_tactics import body, pack, scene
else:
    import live_duo_supplies as supplies
    import live_items as items
    from pgm import A, DOWN, UP
    from test_live_tactics import body, pack, scene


class CaoLoot(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = scene(who=5)
        second, other, _ = scene(seat=2)
        self.one = self.s["players"][1]
        self.two = self.s["players"][2] = second["players"][2]
        pack(self.one, (items.XIAHOU_SEAL, 2))
        self.one.update(hp_width=88, hp_pixels=5, equipment_slot_count=1,
                        equipment_candidates=[dict(slot=1, id="0x026A", count=1)])
        self.two.update(hp_width=88, hp_pixels=45, equipment_slot_count=0, equipment_candidates=[])
        self.c[37] = other[37]
        self.c[36]["hp"], self.c[37]["hp"] = 20, 11
        self.m.update({36: body(1160, 188), 37: body(1180, 199)})
        self.seal = dict(kind="inventory", item_id=items.CAO_REN_SEAL, center_x=106, lane_y=168)
        self.food = dict(kind="meat_skewer", observed_heal_pixels=20, center_x=112, lane_y=176)
        self.armor = dict(kind="equipment", item_id="0x026B", center_x=92, lane_y=160)
        self.s.update(chapter=2, chapter_signal=2, phase_byte=2, enemies=[], camera=dict(x=1058, y=18),
                      drops=[self.seal, self.food, self.armor])
        self.controller = supplies.Supplies()

    def poll(self, f):
        result = self.controller.poll(f, self.s, self.c, self.m, busy=False)
        return result and result[0]

    def test_eat_first_confirm_real_health_then_only_caster_collects_seal(self):
        del self.controller.cao_loot  # Controller snapshot taken before the split was added.
        self.assertEqual(self.poll(100), (0, 0))
        self.assertEqual(self.poll(124), (0, 0))
        self.assertEqual(self.poll(125), (0, A))
        self.s["drops"].remove(self.food)
        self.two["hp_pixels"] += 20
        self.assertEqual(self.poll(126), (0, 0))
        self.c[37]["hp"] = 31
        self.assertEqual(self.poll(127), (A, 0))
        self.assertEqual(self.poll(128), (0, 0))
        self.s["drops"].remove(self.seal)
        pack(self.one, (items.XIAHOU_SEAL, 2), (items.CAO_REN_SEAL, 1))
        self.m[37].update(world_x=1150, world_y=180)
        self.assertEqual(self.poll(145), (0, 0))
        self.assertEqual(self.poll(146), (0, A))

    def test_use_outer_side_of_food_and_wait_for_both_feet_to_stop(self):
        self.m[37].update(world_y=193)
        self.assertEqual(self.poll(100), (0, DOWN))
        self.m[37].update(world_y=203)
        self.assertEqual(self.poll(125), (0, UP))
        self.m[37].update(world_y=199)
        self.assertEqual(self.poll(126), (0, 0))
        self.assertEqual(self.poll(127), (0, A))
        self.assertEqual(self.poll(128), (0, 0))
        self.assertIsNone(self.poll(152))  # Missed skewer. Release the normal seal route.

    def test_blink_and_timeout_do_not_trigger_a_blind_pickup(self):
        self.poll(1)
        self.poll(25)
        self.food.update(hidden=True)
        self.assertEqual(self.poll(26), (0, 0))
        self.food.pop("hidden")
        self.assertEqual(self.poll(27), (0, 0))
        self.assertEqual(self.poll(28), (0, A))
        self.c[37]["hp"] += 20
        self.seal.update(hidden=True)
        self.assertIsNone(self.poll(29))
        self.seal.pop("hidden")
        self.assertEqual(self.poll(30), (0, 0))
        self.assertEqual(self.poll(31), (A, 0))
        self.assertIsNone(self.poll(55))

    def test_leave_ordinary_seal_picks_and_other_rooms_alone(self):
        for row, field, value in ((self.s, "phase_byte", 1), (self.s, "chapter", 3),
                                  (self.s, "boss", dict(name="曹仁")), (self.s, "timer_hint", 3),
                                  (self.s, "drops", [self.seal, self.armor]),
                                  (self.s, "drops", [self.seal, self.food, dict(self.seal, item_id=items.XIAHOU_SEAL)]),
                                  (self.seal, "item_id", items.XIAHOU_SEAL),
                                  (self.food, "lane_y", 168), (self.food, "lane_y", 173),
                                  (self.food, "center_x", 144), (self.food, "kind", "score"),
                                  (self.food, "observed_heal_pixels", None),
                                  (self.one, "inventory_slot_count", 8),
                                  (self.c[37], "hp", 20), (self.c[37], "form", 26),
                                  (self.m[37], "vertical_offset", -4)):
            with self.subTest(field=field, value=value):
                previous = row.get(field)
                row[field] = value
                self.assertIsNone(self.poll(100))
                row[field] = previous
        pack(self.one, *[("item" + str(k), 1) for k in range(8)])
        self.assertIsNone(self.poll(101))

    def test_room_change_releases_the_previous_attempt(self):
        self.poll(1)
        self.poll(25)
        self.assertEqual(self.poll(26), (0, A))
        self.s.update(chapter=3, phase_byte=1)
        self.assertIsNone(self.poll(28))
        self.s.update(chapter=2, phase_byte=2)
        self.assertEqual(self.poll(30), (0, 0))
        self.assertEqual(self.poll(54), (0, 0))
        self.assertEqual(self.poll(55), (0, A))
