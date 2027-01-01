"""Sword front should evade or wait without taking control of the spear."""
if __package__:
    from .live_chifeng_tomb import SwordCorridor
    from .live_tomb_entry import CraneCover, TombEntry
    from .pgm import C, D, LEFT, RIGHT, UP
    from .test_live_mountain_ride import MountainCase, actor, foot, player
else:
    from live_chifeng_tomb import SwordCorridor
    from live_tomb_entry import CraneCover, TombEntry
    from pgm import C, D, LEFT, RIGHT, UP
    from test_live_mountain_ride import MountainCase, actor, foot, player


class RedSword(MountainCase):
    def setUp(self):
        super().setUp()
        for p, armor in ((self.a, "0x026F"), (self.b, "0x026D")):
            p.update(equipment_slot_count=1, equipment_candidates=[dict(slot=1, count=1, id=armor)])
        self.a.update(weapon_id_hint="0x0262", character_id=5)
        self.b.update(character_id=11)
        self.s.update(phase_byte=2, section_signal=4, camera=dict(x=0, y=0))
        self.one, self.two = foot(250, 190), foot(247, 195)
        self.plan = SwordCorridor()

    def front(self, foes, cx=0, step=1):
        self.f += step
        pick = self.plan.front(self.f, self.s["players"], cx, self.one, self.two, foes)
        return pick[0] if pick else None

    def test_clear_first_snake_until_crossing(self):
        foes = {29: (72, 341, 212, 8, -144)}
        self.assertIsNone(self.front(foes))
        foes[29] = (72, 343, 212, 8, -140)
        self.assertEqual(self.front(foes), RIGHT | UP)
        foes[30] = (72, 150, 240, 1, -60)
        self.assertEqual(self.front(foes), RIGHT | UP)
        self.one["world_x"] = 344
        self.assertIsNone(self.front(foes))

    def test_rear_guard_independent(self):
        plan = TombEntry()
        self.c.update({28: actor(72, 10), 29: actor(72, 0)})
        self.m.update({28: dict(foot(335, 212, 8), vertical_offset=-140), 36: self.one, 37: self.two})
        self.assertEqual(plan.poll(12, self.s, self.c, self.m)[1], RIGHT | UP)
        self.m[28].update(world_x=405, vertical_offset=-32)
        self.m[29] = dict(foot(210, 237, 1), vertical_offset=-100)
        self.c[29]["hp"] = 10
        self.one.update(world_x=382, world_y=156)
        self.two.update(world_x=331)
        self.assertEqual(plan.poll(13, self.s, self.c, self.m)[1:], (RIGHT | UP, RIGHT | C))

    def test_wrong_armour_spare_life_or_read_gap_leave_the_default_approach(self):
        foes = {28: (72, 341, 212, 8, -130)}
        self.a["equipment_candidates"][0]["id"] = "0x026B"
        self.assertIsNone(self.front(foes))
        self.a["equipment_candidates"][0]["id"] = "0x026F"
        self.b["lives_with_current"] = 2
        self.assertIsNone(self.front(foes))
        self.b["lives_with_current"] = 1
        self.a["equipment_slot_count"] = None
        self.assertIsNone(self.front(foes))

    def test_wait_for_spear_does_not_cross_into_recovery(self):
        self.one, self.two = foot(670, 247), foot(685, 233, 6)
        foes = {30: (65, 710, 224, 8, 0)}
        self.assertEqual(self.front(foes, 500), 0)
        self.assertIsNone(self.front({28: foes[30]}, 500))
        self.assertIsNone(self.front({30: (65, 730, 227, 2, 0)}, 500))
        self.assertIsNone(self.front(foes, 500, 44))

    def test_no_super_when_two_swords_land_across_each_other(self):
        self.one, self.two = foot(1760, 230), foot(1710, 215, 6)
        foes = {30: (65, 1788, 175, 1, -9), 31: (65, 1753, 205, 1, -6)}
        self.assertEqual(self.front(foes, 1470), LEFT)
        self.assertEqual(self.front(foes, 1470, 4), RIGHT)
        self.assertEqual(self.front(foes, 1470, 4), 0)
        self.assertIsNone(self.front(foes, 1470, 6))

    def crane(self):
        self.plan = CraneCover()
        self.a.update(player("0x0262", "0x0223", 3))
        self.b.update(player("0x0243", "0x021C", 1))
        self.c = {28: actor(65, 120), 29: actor(44, 704), 36: actor(5, 54), 37: actor(13, 30)}
        self.m = {28: dict(foot(2000, 170, 1), vertical_offset=-20),
                  29: dict(foot(1958, 200, 1), vertical_offset=-85),
                  36: foot(1840, 244), 37: foot(1915, 243)}

    def test_crossing_uses_herb_and_naval_order_once_only_after_both_icons_match(self):
        self.crane()
        self.assertEqual(self.tick(), (D, D))
        self.assertEqual(self.tick(), (0, 0))
        self.assertEqual(self.plan.supplies.used, set())
        self.a["item_candidates"][0]["count"] = 2
        self.b.update(inventory_slot_count=0, item_candidates=[])
        self.c[37]["hp"] += 30
        self.assertEqual(self.tick(), (0, 0))
        self.assertEqual(self.plan.supplies.used, {1, 2})
        self.assertIsNone(self.tick())

    def test_no_receipt_when_health_unchanged_or_no_debit(self):
        self.crane()
        self.tick()
        self.b.update(inventory_slot_count=0, item_candidates=[])
        for _ in range(38):
            self.tick()
        self.assertEqual(self.plan.supplies.used, set())

    def test_skip_heal_during_other_orders_or_if_spear_is_healthy(self):
        self.crane()
        self.assertIsNone(self.tick(busy=True))
        self.c[37]["hp"] = 55
        self.assertIsNone(self.tick())
        self.c[37]["hp"] = 28
        self.m[29]["vertical_offset"] = -20
        self.assertIsNone(self.tick())
        self.m[29]["vertical_offset"] = -90
        self.a.update(hud_item_id="0x0230")
        self.b.update(hud_item_id="0x0215")
        self.assertEqual(self.tick(), (C, C))
        self.a.update(open_panel="items")
        self.c[28]["hp"] = 0
        self.assertEqual(self.tick(), (C, 0))
        self.assertTrue(self.plan.supplies.done)

    def test_do_not_throw_highlighted_tiger_when_lotus_wheel_direction_is_rotated(self):
        self.crane()
        self.tick()
        self.a["item_candidates"][0]["count"] = 2
        self.b.update(inventory_slot_count=0, item_candidates=[])
        self.c[37]["hp"] = 60
        self.tick()
        self.s.update(section_signal=5)
        self.a.update(gauge_full=0)
        self.b.update(gauge_full=0, inventory_slot_count=2, hud_item_id="0x0213", hud_item_count=1,
                      item_candidates=[dict(slot=1, id="0x0213", count=1),
                                       dict(slot=2, id="0x022D", count=3)])
        self.c[28]["hp"] = 0
        self.c[29]["hp"] = 375
        self.m.update({29: dict(foot(1640, 218), vertical_offset=-85),
                       36: foot(1313, 182), 37: foot(1693, 247)})
        self.assertEqual(self.tick((RIGHT, UP)), (RIGHT, C))
        self.b.update(open_panel="items", panel_closed=False,
                      panel_slots=[dict(direction=3, id="0x0213", count=1, selected=True),
                                   dict(direction=9, id="0x022D", count=3, selected=False)])
        seen = []
        for _ in range(140):
            decision = self.tick((RIGHT, UP))
            self.assertEqual(decision[0], RIGHT)
            seen.append(decision[1])
            if self.plan.supplies.lotus.done:
                break
        self.assertNotIn(D, seen)
        self.assertEqual(seen[-1], C)
        self.assertFalse(self.plan.supplies.lotus_debit)
        self.assertIsNone(self.tick())
