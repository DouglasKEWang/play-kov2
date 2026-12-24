"""Offline checks for the duo's Changban decisions, without game files."""
import unittest

if __package__:
    from . import live_duo, live_items, live_longban as lb, live_pack
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .test_live_duo import pair, stack
else:
    import live_duo
    import live_items
    import live_longban as lb
    import live_pack
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from test_live_duo import pair, stack


class Route(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = pair()
        self.s.update(chapter=3, chapter_signal=3, section_signal=0, phase_byte=0, boss=None,
                      enemies=[], camera=dict(x=65, y=0))
        self.ai = live_duo.Controller()
        self.route = self.ai.changban
        self.one, self.two = self.s["players"].values()
        self.one.update(center_x=400, gauge_full=2, inventory_slot_count=0)
        self.two.update(center_x=405, gauge_full=3, inventory_slot_count=0)
        self.m[36].update(world_x=465, world_y=176)
        self.m[37].update(world_x=470, world_y=188)

    def go(self, f):
        return self.ai.decide(f, self.s, self.c, self.m)

    def test_plan_before_the_first_action_and_reserve_a_slot(self):
        self.s["transition"] = "scene"
        self.assertEqual(self.go(5), (0, 0))
        self.assertEqual(self.route.plan, 5)
        self.two.update(item_candidates=[dict(id="0x022A", count=1)], inventory_slot_count=7)
        self.assertTrue(self.route.reserve(self.two, dict(kind="inventory", item_id="0x0223")))
        for code in (lb.GOLD, lb.SPEAR):
            self.assertFalse(self.route.reserve(self.two, dict(kind="inventory", item_id=code)))
        self.assertFalse(self.route.reserve(self.two, dict(kind="score")))
        self.assertIsNone(self.route.report()["in_bag_at"])

    def test_moving_camera_does_not_trigger_retreat(self):
        for f in range(56):
            self.s["camera"]["x"] += 1
            self.assertTrue(all(k & RIGHT for k in self.go(f)))
        self.assertFalse(self.route.edge.active)

    def test_locked_edge_releases_at_the_center_and_a_threat_interrupts(self):
        for f in range(12):
            self.assertTrue(all(k & RIGHT for k in self.go(f)))
        self.assertEqual(self.go(12), (LEFT, LEFT))
        self.one["center_x"], self.two["center_x"] = 210, 253
        self.assertEqual(self.go(13), (0, 0))
        self.assertEqual(self.route.edge.recovered, {1: 13, 2: 13})
        self.s["enemies"] = [dict(slot=1, center_x=318, lane_y=165,
                                  xywh=[276, 100, 80, 60], is_boss=False)]
        self.go(14)
        self.assertNotIn("中场观察", self.ai.label)
        self.s["enemies"] = []
        self.assertTrue(all(k & RIGHT for k in self.go(15)))

    def test_door_and_non_changban_scene_do_not_trigger_edge_actions(self):
        for area, exit_hint in (((2, 0), None), ((3, 1), None), ((3, 0), "right")):
            self.s.update(chapter=area[0], phase_byte=area[1], exit_hint=exit_hint)
            for f in range(80):
                self.assertIsNone(self.route.edge.poll(f, self.s, self.one, 1))

    def test_escort_requires_elder_and_soldiers_and_spares_last_bar(self):
        self.s["camera"]["x"] = 377
        self.s["sprites"] = [(200, 100, 64, 48, 6, 0, 0x555BD7)]
        self.go(0)
        self.assertIsNone(self.route.elder)
        self.s["sprites"] = [(200, 100, 64, 48, 6, 1, 0x555BD7)]
        self.go(1)
        self.assertEqual(self.route.elder, 1)
        self.assertIsNone(self.route.attack)
        self.c.update({i: dict(role=58, hp=55) for i in range(28, 32)})
        self.assertEqual(self.go(2)[1], LEFT)
        for f in range(3, 6):
            self.go(f)
        self.assertEqual(self.go(6)[1], RIGHT | B)
        self.two["gauge_full"] = 1
        self.assertFalse(self.go(7)[1] & B)
        self.one["gauge_full"] = 1
        for f in range(8, 63):
            self.assertFalse(self.go(f)[0] & B)

    def test_escort_returns_to_ordinary_combat_without_spare_energy(self):
        self.one["gauge_full"] = self.two["gauge_full"] = 1
        self.s["sprites"] = [(200, 100, 64, 48, 6, 1, 0x555BD7)]
        self.c.update({i: dict(role=58, hp=55) for i in range(28, 32)})
        self.assertIsNone(self.route._escort(20, self.s, self.c, self.s["players"], self.m[36], self.m[37]))
        self.assertIsNone(self.route.attack)

    def test_cavalry_response_is_limited_to_its_wave(self):
        self.s.update(section_signal=1, camera=dict(x=460, y=0))
        self.route.elder = 10
        self.c[28] = dict(role=58, hp=120)
        self.m[36].update(world_x=850)
        self.m[37].update(world_x=720)
        self.assertEqual(self.go(100), (LEFT | DOWN, DOWN))
        self.m[36].update(world_y=222)
        self.m[37].update(world_y=222)
        self.assertEqual(self.go(101)[0], LEFT)
        self.s["camera"]["x"] = 725
        self.go(102)
        self.assertNotIn("骑兵来袭", self.ai.label)

    def test_hut_entry_checks_capacity_and_each_seat_position(self):
        self.s.update(section_signal=1, camera=dict(x=1024, y=0))
        self.m[36].update(world_x=1230)
        self.m[37].update(world_x=1179)
        self.route.elder = 15
        self.two["inventory_slot_count"] = 8
        self.go(240)
        self.assertIsNone(self.route.entry)
        self.two["inventory_slot_count"] = 0
        self.assertEqual(self.go(241), (LEFT, UP))
        self.assertEqual(self.route.entry, 241)
        self.assertIsNone(self.route.issue)
        self.assertIsNone(self.route.inside)

    def enter(self):
        self.route.entry = 1
        self.s.update(phase_byte=6, camera=dict(x=256, y=16), section_signal=1,
                      chests=[dict(style="wood", world_x=704, world_y=220)])
        self.c[28] = dict(role=56, hp=80)
        self.m[36].update(world_x=384, world_y=194)
        self.m[37].update(world_x=409, world_y=216)
        stack(self.two, lb.GOLD, 5)

    def test_right_chest_requires_confirmed_usable_resources(self):
        self.enter()
        self.assertEqual(self.go(20), (LEFT, D))
        self.two["hud_item_id"] = live_items.WATER
        self.one["gauge_full"] = 1
        for f in range(21, 29):
            a, b = self.go(f)
            self.assertFalse(b & D)
            self.assertFalse(a & B)
        self.assertIsNone(self.route.received)
        self.s.update(chests=[], drops=[dict(kind="weapon", item_id=lb.SPEAR, center_x=300, lane_y=165)])
        self.go(29)
        self.assertEqual(self.route.ground, 29)
        self.assertIsNone(self.route.upgrade)

    def test_the_powder_panel_does_not_close_the_spear_menu(self):
        self.enter()
        self.two.update(weapon_id_hint="0x0242")
        stack(self.two, lb.SPEAR)
        for f in range(20, 45):
            self.assertEqual(self.go(f), (0, 0))
        self.assertEqual(self.go(45), (0, C))
        self.two.update(open_panel="items", panel_closed=False,
                        panel_slots=[dict(id=lb.SPEAR, selected=True, direction=7)])
        self.s["pause_combat"] = True
        for f in range(46, 66):
            self.go(f)
        self.assertEqual(self.go(66), (0, UP | LEFT))
        self.assertEqual(self.route.received, 20)
        self.c[37]["hp"] -= 5
        self.assertEqual(self.go(67), (0, 0))
        self.assertIsNotNone(self.route.issue)
        self.assertIsNone(self.route.upgrade.used)

    def test_wrong_room_and_unknown_starter_are_never_approved(self):
        stack(self.two, lb.SPEAR)
        self.two["weapon_id_hint"] = "0x0242"
        change = live_pack.Upgrade(0, 2, self.two)
        self.assertEqual(change.poll(25, self.s), 0)
        self.assertIsNotNone(change.failure)
        self.two["weapon_id_hint"] = None
        self.s["phase_byte"] = 6
        change = live_pack.Upgrade(0, 2, self.two)
        self.assertEqual(change.poll(25, self.s), 0)
        self.assertIsNotNone(change.failure)
        self.assertIsNone(change.discarded)

    def test_cao_ren_seal_goes_before_overlapping_food_and_scroll(self):
        seal = dict(kind="inventory", item_id=live_items.CAO_REN_SEAL, center_x=400, lane_y=165)
        food = dict(kind="meat_skewer", center_x=405, lane_y=160, observed_heal_pixels=20)
        scroll = dict(seal, item_id="0x0223", center_x=370)
        self.assertEqual(live_items.allocate(self.s["players"], [scroll, food, seal], []), {1: seal})
        self.one.update(center_x=391, lane_y=165)
        self.assertEqual(live_items.pickup(self.one, seal, 1), RIGHT)
        self.one["center_x"] = 400
        self.assertEqual(live_items.pickup(self.one, seal, 1), A)
