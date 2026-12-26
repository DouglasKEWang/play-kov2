"""State-only tests for the ordinary Kongming / Blood Zhao Yun rescue."""
import unittest

if __package__:
    from . import live_items as items, live_longban, live_well as well
    from .pgm import A, B, C, D, LEFT, RIGHT
    from .test_live_duo import pair, stack
else:
    import live_items as items
    import live_longban
    import live_well as well
    from pgm import A, B, C, D, LEFT, RIGHT
    from test_live_duo import pair, stack


def marker(x, y):
    return dict(world_x=x, world_y=y, position_valid=True)


class Rescue(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = pair()
        self.s.update(chapter=3, chapter_signal=3, phase_byte=1, section_signal=4, prompt=None,
                      pause_combat=False, boss=None, enemies=[], transition=None, drops=[], chests=[],
                      camera=dict(x=1529, y=26), sprites=[], well=dict(rim=marker(1962, 180), adou=marker(1812, 185)))
        self.one, self.two = self.s["players"].values()
        for i, p in self.s["players"].items():
            p.update(item_candidates=[], inventory_slot_count=0, equipment_candidates=[], score=10,
                     panel_closed=True, position_valid=True, open_panel=None)
            self.m[35+i].update(mode=2, vertical_offset=0)
        self.m[36].update(world_x=1781, world_y=168)
        self.m[37].update(world_x=1871, world_y=170)
        self.w = well.Well()

    def poll(self, f):
        return self.w.poll(f, self.s, self.c, self.m, {})

    def test_rim_is_independent_of_seat_count_and_blinking_arrow(self):
        self.s["players"].pop(2)
        self.assertTrue(well.at_rim(self.s))
        self.assertIsNone(self.poll(1))
        self.s["well"] = {"entry_arrow": {"sprite_index": 7}}
        self.assertFalse(well.at_rim(self.s))
        self.s["well"]["rim"] = marker(1962, 180)
        self.s["phase_byte"] = 5
        self.assertFalse(well.at_rim(self.s))

    def test_ordinary_jump_and_blink_are_not_a_descent(self):
        self.s["well"]["entry_arrow"] = {}
        self.assertFalse(self.poll(1)[2] & B)
        self.c[28] = dict(role=59, hp=20)
        self.m[28] = dict(world_x=1590, world_y=173, mode=2)
        self.poll(2)
        self.assertIsNone(self.w.strike)
        self.s["enemies"] = [dict(slot=1)]
        self.poll(3)
        self.assertEqual(self.w.strike, 3)
        self.assertEqual(self.poll(183)[2], RIGHT | B)
        self.m[37].update(vertical_offset=-80)
        self.assertFalse(self.poll(191)[2] & B)
        self.assertFalse(self.w.descended)
        self.m[37].update(mode=1, world_x=1963, world_y=400, vertical_offset=-36)
        self.m[36].update(world_x=1812, world_y=185)
        self.assertEqual(self.poll(223)[1:], (A, 0))
        self.assertEqual(self.w.descended, {2: 223})
        self.one["score"] += 600000
        self.poll(224)
        self.assertIsNone(self.w.saved)
        self.s["well"]["adou_notice"] = dict(sprite_index=9)
        self.poll(225)
        self.assertEqual(self.w.saved, 225)
        self.assertIsNone(self.w.inside)

    def incoming(self, hp=20, role=59, x=1800, mode=2):
        self.s.update(section_signal=3, enemies=[dict(slot=1)])
        self.c[28] = dict(role=role, hp=hp)
        self.m[28] = dict(world_x=x, world_y=174, mode=mode)

    def test_preserve_the_last_guard_instead_of_breaking_out_with_a_b(self):
        self.incoming()
        route = live_longban.Changban()
        label, k1, k2 = route.priority(10, self.s, self.c, self.m, {1: A | B, 2: A | B})
        self.assertEqual((k1, k2), (LEFT | C, RIGHT))
        self.assertEqual(route.report()["well_guard_at"], 10)
        self.assertIsNone(route.well.strike)
        self.assertFalse(route.well.jump)
        self.s["section_signal"] = 4
        route.priority(80, self.s, self.c, self.m, {})
        self.assertEqual(route.priority(191, self.s, self.c, self.m, {})[2], RIGHT)
        self.assertEqual(route.priority(192, self.s, self.c, self.m, {})[2], RIGHT | B)
        self.assertIsNone(route.well.strike)

    def test_avoid_the_swing_and_confirm_an_early_descent_only_once(self):
        self.incoming(mode=3)
        self.assertEqual(self.poll(90)[2], RIGHT | B)
        self.m[37].update(mode=1, world_y=170, vertical_offset=-36)
        self.assertEqual(self.poll(102)[2], RIGHT)
        self.assertFalse(self.w.jump)
        self.assertFalse(self.w.descended)
        self.m[37].update(world_x=1963, world_y=400)
        self.m[36].update(world_x=1812, world_y=185)
        self.assertEqual(self.poll(129)[1:], (A, 0))
        self.poll(130)
        self.assertEqual(self.w.jump, {2: 90})
        self.assertEqual(self.w.descended, {2: 129})
        self.assertIsNone(self.w.saved)
        self.assertIsNone(self.w.inside)

    def test_an_ordinary_evasion_restarts_the_hold_when_blood_zhao_yun_lands(self):
        self.incoming(mode=3)
        self.assertEqual(self.poll(101)[2], RIGHT | B)
        self.m[37].update(mode=2, vertical_offset=-28)
        self.assertEqual(self.poll(123)[2], RIGHT)
        self.assertIsNone(self.w.wait)
        self.m[28]["mode"] = 2
        self.m[37]["vertical_offset"] = 0
        self.poll(145)
        self.assertEqual(self.w.wait, 145)
        self.s["section_signal"] = 4
        self.assertEqual(self.poll(326)[2], RIGHT)
        self.assertFalse(self.w.jump)
        self.assertFalse(self.w.descended)
        self.assertEqual(self.poll(327)[2], RIGHT | B)

    def test_closing_guard_requires_actual_motion_and_a_grounded_evader(self):
        self.incoming(x=1696)
        self.m[36].update(world_x=1588)
        self.assertEqual(self.poll(20)[2], RIGHT)
        self.m[28]["world_x"] = 1697
        self.assertEqual(self.poll(21)[2], RIGHT | B)
        self.m[37].update(mode=1, vertical_offset=-6)
        self.m[28].update(mode=3, world_x=1750)
        self.assertEqual(self.poll(80)[2], RIGHT)
        self.assertFalse(self.w.descended)

    def test_split_lanes_keep_the_approach_through_a_crossing_feint(self):
        self.incoming(x=1696)
        self.m[36].update(world_x=1596, world_y=209)
        self.assertEqual(self.poll(10)[2], RIGHT)
        self.m[28]["world_x"] = 1697
        self.assertEqual(self.poll(11)[2], RIGHT)
        self.assertIsNone(self.w.evade)
        self.s["section_signal"] = 4
        self.assertEqual(self.poll(192)[2], RIGHT | B)

    def test_unrelated_actors_and_unready_party_do_not_arm_the_cover(self):
        for kwargs in (dict(role=56), dict(hp=0), dict(mode=10), dict(x=850)):
            self.incoming(**kwargs)
            self.assertIsNone(self.poll(0))
        self.incoming()
        self.c[37]["form"] = 9
        self.assertIsNone(self.poll(1))
        self.c[37]["form"] = 13
        for slot in (29, 30):
            self.c[slot] = self.c[28].copy()
            self.m[slot] = self.m[28].copy()
        self.assertIsNone(self.poll(2))
        self.c[30]["hp"] = 0
        self.s["well"]["adou"]["position_valid"] = False
        self.assertIsNone(self.poll(3))
        self.s["well"]["adou"]["position_valid"] = True
        self.assertIsNotNone(self.poll(4))
        self.assertIsNone(self.poll(1125))
        self.assertTrue(self.w.issue)

    def test_critical_hp_shortens_only_the_covered_jump_margin(self):
        self.c[36]["hp"] = 2
        self.assertEqual(self.poll(10)[2], RIGHT)
        self.incoming()
        self.s["section_signal"] = 4
        self.m[28]["world_x"] = 1675
        self.assertEqual(self.poll(90)[2], RIGHT)
        self.assertEqual(self.w.strike, 90)
        self.assertEqual(self.poll(184)[2], RIGHT)
        self.assertEqual(self.poll(185)[2], RIGHT | B)
        self.assertEqual(self.w.jump, {2: 185})

    def test_early_arrival_waits_for_the_lip_while_protecting_adou(self):
        self.incoming(x=1590, role=60)
        self.c[36]["hp"] = 4
        self.poll(10)
        self.s["section_signal"] = 4
        self.m[36].update(world_x=1812, world_y=185)
        self.assertEqual(self.poll(28)[1:], (LEFT | C, RIGHT))
        self.assertEqual(self.poll(185)[1:], (LEFT | C, RIGHT))
        self.assertFalse(self.w.jump)
        self.assertEqual(self.poll(248)[2], RIGHT | B)
        self.assertEqual(self.w.jump, {2: 248})
        self.assertIsNone(self.w.saved)

    def test_flying_through_the_lip_is_not_enough_to_claim_the_gate(self):
        self.s.update(phase_byte=5, well={})
        self.poll(10)
        self.assertIsNone(self.w.inside)
        self.s["well"]["gate"] = dict(stage="partial")
        self.poll(20)
        self.assertEqual(self.w.inside, 20)
        self.assertIsNone(self.w.opened)
        self.s["well"]["gate"].update(stage="raised")
        self.poll(25)
        self.assertEqual(self.w.opened, 25)
        self.s.update(phase_byte=1, well={}, transition="scene")
        self.poll(50)
        self.assertIsNone(self.w.outside)
        self.s["transition"] = None
        self.poll(60)
        self.assertEqual(self.w.outside, 60)
        self.assertIsNone(self.poll(61))

    def test_fan_has_a_slot_even_if_kongming_already_has_a_bottle(self):
        self.w.chests = dict.fromkeys(well.SOURCES.values(), 10)
        stack(self.one, items.WATER)
        self.assertEqual(self.w.assignments(self.s["players"]), (well.FAN, items.WATER))
        stack(self.two, items.WATER)
        self.assertEqual(self.w.assignments(self.s["players"]), (well.FAN, well.BOOK))

    def test_retry_only_when_already_back_on_the_ground(self):
        self.w.wait, self.w.strike = 1, 2
        self.w.edge, self.w.lane = 1871, 168
        self.assertEqual(self.w._cross(190, 2, self.m[37]), RIGHT | B)
        self.m[37]["vertical_offset"] = -6
        self.assertEqual(self.w._cross(276, 2, self.m[37]), RIGHT)
        self.m[37]["vertical_offset"] = 0
        self.assertEqual(self.w._cross(280, 2, self.m[37]), RIGHT | B)
        self.assertFalse(self.w.descended)

    def test_ground_loot_is_not_a_receipt_and_an_armor_swap_back_is_detected(self):
        self.s.update(phase_byte=5, well={"gate": dict(stage="raised")})
        stack(self.two, items.WATER)
        self.poll(10)
        self.s["drops"] = [dict(item_id=code, center_x=300, lane_y=162) for code in well.SOURCES]
        self.poll(11)
        self.assertEqual(set(self.w.chests), set(well.SOURCES.values()))
        self.assertFalse(self.w.receipts)
        stack(self.one, items.WATER)
        self.two["equipment_candidates"] = [dict(id=well.BLADE, count=1)]
        self.poll(12)
        self.assertEqual(self.w.receipts[items.WATER], dict(seat=1, frame=12))
        self.assertEqual(self.w.receipts[well.BLADE], dict(seat=2, frame=12))
        self.two["equipment_candidates"] = [dict(id="0x026A", count=1)]
        self.poll(13)
        self.assertNotIn(well.BLADE, self.w.receipts)

    def test_slot_reservation_keeps_key_drops_and_ends_on_return(self):
        route = live_longban.Changban()
        self.one.update(inventory_slot_count=6)
        ordinary = dict(kind="inventory", item_id="0x022A")
        self.assertTrue(route.reserve_kongming(self.one, ordinary, self.s))
        for code in (items.WATER, "0x0218", "0x0231", well.FAN):
            self.assertFalse(route.reserve_kongming(self.one, dict(ordinary, item_id=code), self.s))
        route.well.outside = 15
        self.assertFalse(route.reserve_kongming(self.one, ordinary, self.s))

    def full_pack(self):
        self.s["section_signal"] = 3
        self.c[28] = dict(role=56, hp=0)
        self.m[28] = dict(mode=8)
        self.one.update(character_id=5, item_candidates=[dict(slot=i+1, id=code, count=1)
                         for i, code in enumerate(("0x022D", "0x0228", "0x0218", "0x0230", "0x021E", "0x023A", "0x021F"))],
                        inventory_slot_count=7, selected_slot=1, hud_item_id="0x022D", hud_item_count=1)
        self.supplies = well.Supplies()

    def supply(self, f):
        return self.supplies.poll(f, self.s, self.c, self.m, {})

    def test_underwater_free_slot_waits_for_gate_and_second_drop_and_keeps_partner_moving(self):
        self.full_pack()
        self.s.update(phase_byte=5, section_signal=4, well={"gate": dict(stage="partial")})
        self.m[36].update(world_x=550)
        self.m[37].update(world_x=650)
        route = live_longban.Changban()

        def step(frame):
            return route.priority(frame, self.s, self.c, self.m, {})

        step(0)
        self.s["well"]["gate"]["stage"] = "raised"
        step(5)
        self.assertIsNone(route.supplies.item)
        self.s["drops"] = [dict(item_id=items.WATER, center_x=240, lane_y=170)]
        step(10)
        self.assertEqual(route.supplies.item, "0x022D")
        self.assertEqual(step(16)[1], C)
        self.assertTrue(step(17)[2] & LEFT)
        self.s["enemies"] = [dict(slot=1)]
        self.c[28]["hp"] = 20
        step(18)
        self.assertIsNone(route.supplies.item)
        self.assertIsNone(route.supplies.fired)

    def test_full_second_bag_needs_one_dry_alternative_for_the_book(self):
        self.full_pack()
        self.s.update(phase_byte=5, section_signal=4)
        self.two.update(item_candidates=self.one["item_candidates"] + [dict(slot=8, id=items.WATER, count=1)],
                        inventory_slot_count=8, selected_slot=1, hud_item_id="0x022D", hud_item_count=1)
        actor = well.Supplies(2)

        def tick(f):
            return actor.poll(f, self.s, self.c, self.m, {}, after_drift=True)

        self.assertIsNone(actor.poll(0, self.s, self.c, self.m, {}))
        self.assertEqual(tick(1)[1:], (0, 0))
        self.assertEqual(tick(7)[1:], (0, C))
        self.two.update(open_panel="items", panel_slots=[dict(id="0x022D", selected=True)])
        tick(27)
        self.assertEqual(tick(43)[1:], (0, C))
        self.two.update(open_panel=None)
        self.assertEqual(tick(62)[1:], (0, D))
        self.assertFalse(actor.spent)
        self.two.update(inventory_slot_count=7, item_candidates=self.two["item_candidates"][1:])
        self.assertEqual(tick(69)[1:], (0, 0))
        self.assertEqual(actor.spent, {"0x022D": 69})
        self.assertIsNone(tick(160))

    def test_wrong_hud_selection_never_spends_a_seal(self):
        self.full_pack()
        self.supply(0)
        self.assertEqual(self.supply(6)[1], C)
        self.one.update(open_panel="items", panel_slots=[dict(id="0x022D", selected=True)])
        self.supply(26)
        self.supply(42)
        self.one.update(open_panel=None, hud_item_id="0x0230")
        self.assertIsNone(self.supply(61))
        self.assertIsNone(self.supplies.fired)

    def test_small_stack_requires_a_fresh_check_before_the_second_use(self):
        self.full_pack()
        self.one["item_candidates"][0]["count"] = self.one["hud_item_count"] = 2
        self.supply(0)
        self.one.update(open_panel="items", panel_slots=[dict(id="0x022D", selected=True)])
        self.supply(26)
        self.supply(42)
        self.one.update(open_panel=None)
        self.assertEqual(self.supply(61)[1], D)
        self.one["item_candidates"][0]["count"] = self.one["hud_item_count"] = 1
        self.assertEqual(self.supply(64)[1], 0)
        self.assertEqual(self.supplies.used, {"0x022D": 1})
        self.assertFalse(self.supplies.spent)
        self.s["enemies"] = [dict(slot=1)]
        self.c[28]["hp"] = 4
        self.assertIsNone(self.supply(115))

    def test_guard_recovery_and_bar_confirmation_are_separate(self):
        s = self.s
        route = live_longban.Changban()
        self.one.update(sprite_index=0, gauge_full=3, center_x=330, lane_y=184)
        self.two.update(center_x=345, lane_y=178)
        s.update(phase_byte=0, section_signal=0,
                 sprites=[(0, 0, 96, 64, 0, 0, 0x12FEDB), (130, 100, 64, 48, 6, 1, 0x555BD7)])
        self.c.update({i: dict(role=58, hp=55) for i in range(28, 32)})
        s["enemies"] = [dict(slot=i, center_x=380, lane_y=178) for i in range(1, 5)]
        route.observe(10, s)
        route.priority(10, s, self.c, self.m, {1: RIGHT | C})
        self.assertIsNone(route.attack)
        s["sprites"][0] = (0, 0, 64, 69, 0, 0, 0)
        route.observe(26, s)
        self.assertEqual(route.priority(26, s, self.c, self.m, {1: RIGHT | C})[1], RIGHT)
        route.observe(35, s)
        self.assertIsNone(route.spent)
        self.one["gauge_full"] = 2
        route.observe(36, s)
        self.assertEqual(route.spent, 36)


if __name__ == "__main__":
    unittest.main()
