"""State-only tests for the ordinary Kongming / Blood Zhao Yun rescue."""
import unittest

if __package__:
    from . import live_duo, live_items as items, live_longban, live_well as well
    from .pgm import A, B, C, D, LEFT, RIGHT
    from .test_live_duo import pair, stack
else:
    import live_duo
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
            p.update(item_candidates=[], inventory_slot_count=0, equipment_candidates=[], equipment_slot_count=0,
                     score=10, panel_closed=True, position_valid=True, open_panel=None)
            self.m[35+i].update(mode=2, vertical_offset=0)
        self.m[36].update(world_x=1781, world_y=168)
        self.m[37].update(world_x=1871, world_y=170)
        self.w = well.Well()

    def poll(self, f):
        return self.w.poll(f, self.s, self.c, self.m, {})

    def crowded_lip(self):
        self.w.cover, self.w.rim_seen, self.w.wait = 2, 8, 3
        self.w.edge, self.w.lane, self.w.child = 1871, 168, (1812, 185)
        self.one.update(lives_with_current=2, hp_pixels=7, gauge_full=3, sprite_index=0)
        self.two.update(lives_with_current=2, hp_pixels=25, gauge_full=5)
        self.s.update(sprites=[[0, 0, 0, 0, 0, 1, 0]])
        self.m[36].update(world_x=1800, world_y=190)
        self.c[36].update(hp=7, form=5, role=5)
        self.c[37].update(hp=25, form=13, role=13)
        for slot, role, delta in ((29, 59, 166), (32, 56, 93)):
            self.c[slot] = dict(role=role, hp=20)
            self.m[slot] = dict(mode=2, world_x=1800-delta, world_y=190, vertical_offset=0)

    def test_critical_cover_is_one_facing_aware_lightning_attempt(self):
        self.crowded_lip()
        self.assertEqual([self.poll(f)[1:] for f in range(8, 14)],
                         [(RIGHT, RIGHT)]*4+[(LEFT | B, RIGHT)]*2)
        self.m[36]["mode"] = 6
        self.assertNotIn("落雷术", self.poll(14)[0])
        self.m[36]["mode"] = 2
        self.assertNotIn("落雷术", self.poll(15)[0])

    def test_rim_cover_respects_jumps_partner_lives_and_meter(self):
        self.crowded_lip()
        self.two["lives_with_current"] = 1
        self.assertNotIn("落雷术", self.poll(8)[0])
        self.two["lives_with_current"] = 2
        self.one["gauge_full"] = 1
        self.assertNotIn("落雷术", self.poll(9)[0])
        self.one["gauge_full"] = 3
        self.m[37]["vertical_offset"] = -6
        self.assertNotIn("落雷术", self.poll(10)[0])
        self.m[37]["vertical_offset"] = 0
        self.assertIn("落雷术", self.poll(11)[0])
        self.c[29]["hp"] = 0
        self.assertNotIn("落雷术", self.poll(12)[0])
        self.c[29]["hp"] = 10
        self.assertNotIn("落雷术", self.poll(13)[0])

    def test_grounded_runner_does_not_abandon_a_returning_partner(self):
        self.crowded_lip()
        self.c[36]["hp"] = 0
        self.one["hp_pixels"] = 0
        self.assertEqual(self.poll(70)[1:], (0, RIGHT))
        self.assertEqual(self.poll(185)[1:], (0, RIGHT | B))
        self.assertEqual(self.w.jump, {2: 185})
        self.assertFalse(self.w.descended)
        self.m[37].update(world_x=1963, world_y=400, mode=1, vertical_offset=-30)
        self.poll(225)
        self.assertEqual(self.w.descended, {2: 225})
        self.assertIsNone(self.w.issue)

    def test_lost_last_life_is_not_a_pending_respawn(self):
        self.crowded_lip()
        self.c[36]["hp"] = 0
        self.one.update(hp_pixels=0, lives_with_current=1)
        self.assertIsNone(self.poll(70))
        self.assertTrue(self.w.issue)
        self.assertFalse(self.w.jump)

    def test_camera_jolt_has_bounded_recovery_without_mutating_the_api(self):
        if __package__:
            from .live_duo import Controller
        else:
            from live_duo import Controller
        ctrl = Controller(recruit_zhang_he=False)
        s = dict(self.s, camera={"x": 1215, "y": -2})
        self.assertTrue(ctrl._settle_camera(100, s)["pause_combat"])
        self.assertTrue(ctrl._settle_camera(101, s)["pause_combat"])
        self.assertIs(s, ctrl._settle_camera(102, s))
        self.assertFalse(s["pause_combat"])
        self.assertTrue(ctrl._settle_camera(104, s)["pause_combat"])
        blink = dict(s, pause_combat=True)
        for f in range(105, 111):
            self.assertIs(blink, ctrl._settle_camera(f, blink))
        self.assertTrue(ctrl._settle_camera(111, s)["pause_combat"])
        self.assertIs(self.s, ctrl._settle_camera(112, self.s))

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

    def test_clear_a_jump_lane_only_after_adou_is_confirmed(self):
        self.incoming(role=60, x=1648)
        self.c[36]["hp"] = 3
        self.poll(5)
        self.s["section_signal"] = 4
        self.m[36].update(world_x=1807, world_y=187)
        self.m[37].update(mode=1, world_x=1963, world_y=400, vertical_offset=-36)
        self.m[28].update(mode=3, world_y=187, vertical_offset=-82)
        self.assertEqual(self.poll(10)[1:], (A, 0))
        self.one["score"] += 600000
        self.assertIsNone(self.w.saved)
        self.s["well"]["adou_notice"] = dict(sprite_index=9)
        self.assertEqual(self.poll(12)[1:], (well.UP, 0))
        self.assertEqual(self.w.saved, 12)
        self.assertEqual(self.w.descended, {2: 10})
        self.c[36]["hp"] = 35
        self.assertEqual(self.poll(13)[1], RIGHT | well.UP)
        self.c[36]["hp"] = 3
        self.m[28]["vertical_offset"] = 0
        self.assertEqual(self.poll(14)[1], RIGHT | well.UP)
        self.m[28]["vertical_offset"] = -30
        self.m[36]["world_y"] = 160
        self.assertEqual(self.poll(15)[1], RIGHT)
        self.m[36]["world_y"] = 187
        self.assertEqual(self.poll(70)[1], RIGHT | well.UP)

    def test_exit_survives_the_section_tick_only_after_confirmed_entry(self):
        self.s.update(phase_byte=5, section_signal=5, well={})
        self.assertIsNone(self.poll(12))
        self.assertIsNone(self.w.inside)
        self.s.update(section_signal=4, well={"gate": dict(stage="raised")})
        self.poll(20)
        self.assertEqual(self.w.inside, 20)
        self.w.leave = 50
        self.s.update(section_signal=5, well={})
        self.assertEqual(self.poll(61)[1:], (LEFT, LEFT))
        self.assertIsNone(self.w.issue)
        self.s["transition"] = "scene"
        self.assertIsNone(self.poll(62))
        self.s["transition"] = None
        self.c[37]["hp"] = 0
        self.assertIsNone(self.poll(63))
        self.assertIsNone(self.w.outside)

    def test_runner_below_the_rim_realigns_after_the_dialogue(self):
        self.m[37].update(world_x=1980, world_y=206)
        self.assertEqual(self.poll(20)[2], well.UP | LEFT)
        self.assertIsNone(self.w.cover)
        self.assertIsNone(self.w.wait)
        self.m[37].update(world_x=1871, world_y=196)
        self.assertEqual(self.poll(21)[2], well.UP)
        self.m[37].update(world_y=168)
        self.assertEqual(self.poll(22)[2], RIGHT)
        self.assertEqual(self.w.wait, 22)
        self.assertFalse(self.w.jump)
        self.m[37].update(world_x=1980, world_y=206, vertical_offset=-5)
        self.assertEqual(self.poll(23)[2], 0)

    def test_aligned_runner_keeps_the_diagonal_until_the_lip_is_passed(self):
        self.m[37].update(world_x=1871, world_y=184)
        self.assertEqual(self.poll(20)[2], well.UP | RIGHT)
        self.assertFalse(self.w.returning_to_lip)
        self.m[37].update(world_x=1877)
        self.assertEqual(self.poll(21)[2], well.UP | RIGHT)
        self.assertFalse(self.w.returning_to_lip)

    def test_covered_runner_and_wounded_reserve_break_out_together(self):
        self.incoming(mode=3, x=1699)
        self.m[36].update(world_x=1610, world_y=179)
        self.one["lives_with_current"] = 2
        self.two["lives_with_current"] = 1
        self.c[36]["hp"] = 10
        self.poll(20)
        self.m[36].update(world_x=1805)
        self.assertEqual(self.poll(194)[1], well.DOWN)
        self.assertEqual(self.poll(195)[1:], (A | B, RIGHT | B))
        self.assertEqual(self.poll(198)[1:], (A | B, RIGHT | B))
        self.assertNotEqual(self.poll(199)[1], A | B)
        self.assertIsNone(self.w.saved)
        self.assertFalse(self.w.descended)

    def test_no_pair_breakout_when_the_caster_has_no_reserve_or_too_little_health(self):
        self.incoming(mode=3, x=1699)
        self.m[36].update(world_x=1610, world_y=179)
        self.two["lives_with_current"] = 1
        self.poll(20)
        self.m[36].update(world_x=1805)
        for stock, hp in ((1, 10), (2, 8), (2, 34)):
            self.one["lives_with_current"] = stock
            self.c[36]["hp"] = hp
            self.assertNotEqual(self.poll(200)[1], A | B)

    def test_nearby_caster_takes_armour_during_the_last_lives_book_detour(self):
        self._both_full_with_book_waiting()
        self.two["item_candidates"][0]["count"] = 2
        self.s["camera"].update(x=384, y=19)
        self.s["drops"].append(dict(item_id=well.BLADE, center_x=369, lane_y=169))
        self.m[36].update(world_x=743, world_y=230)
        self.m[37].update(world_x=477, world_y=201)
        self.assertTrue(self.w.collect(520, self.s, self.m)[1] & well.UP)
        self.assertNotIn(well.BLADE, self.w.receipts)
        self.wear(self.one, "0x026A")
        self.assertEqual(self.w.collect(521, self.s, self.m)[1], 0)
        self.wear(self.one, "")
        self.one.update(lives_with_current=2)
        self.assertEqual(self.w.collect(522, self.s, self.m)[1], 0)
        self.one.update(lives_with_current=1)
        self.m[37].update(world_x=710)
        self.assertEqual(self.w.collect(523, self.s, self.m)[1], 0)
        self.m[37].update(world_x=477)
        self.two["inventory_slot_count"] = 7
        self.two["item_candidates"].pop()
        self.assertEqual(self.w.collect(524, self.s, self.m)[1], 0)

    def test_realign_below_the_lip_without_pressing_jump(self):
        self.incoming()
        self.m[37].update(world_x=1980, world_y=206)
        self.assertEqual(self.poll(20)[2], well.UP | LEFT)
        self.m[37].update(world_x=1871, world_y=179)
        self.assertEqual(self.poll(21)[2], well.UP)
        self.m[37].update(world_y=168)
        self.assertEqual(self.poll(22)[2], RIGHT)
        self.assertFalse(self.w.descended)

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

    def test_lagging_cover_moves_up_to_the_well_without_killing_the_guard(self):
        self.incoming()
        self.m[36].update(world_x=1562, world_y=188)
        self.m[37].update(world_x=1570, world_y=235)
        self.assertEqual(self.poll(70)[1], RIGHT)
        self.m[36].update(world_x=1768)
        self.assertEqual(self.poll(71)[1], RIGHT)
        self.m[36].update(world_x=1799)
        self.assertEqual(self.poll(72)[1], LEFT)
        self.assertIsNone(self.w.strike)

    def test_cover_steps_off_a_swing_but_an_existing_anchor_holds(self):
        self.incoming(mode=3, x=1750)
        self.m[36].update(world_x=1623, world_y=172)
        self.m[37].update(world_x=1763, world_y=206)
        self.assertEqual(self.poll(20)[1], well.DOWN)
        self.m[36].update(vertical_offset=-1)
        self.assertEqual(self.poll(21)[1], 0)
        self.m[36].update(vertical_offset=0, world_x=1755, world_y=190)
        self.w = well.Well()
        self.m[37].update(world_x=1761, world_y=196)
        self.assertEqual(self.poll(22)[1], 0)
        self.assertFalse(self.w.catch_up)

    def test_waiting_at_the_lip_does_not_require_a_new_attack_or_a_visible_arrow(self):
        self.incoming(x=1562)
        self.m[36].update(world_x=1799, world_y=197)
        self.m[37].update(world_x=1871, world_y=169)
        self.s["well"]["entry_arrow"] = {}
        self.poll(50)
        self.assertEqual(self.poll(294)[2], RIGHT)
        self.assertEqual(self.poll(295)[2], RIGHT | B)
        self.assertFalse(self.w.descended)
        self.m[37].update(vertical_offset=-8)
        self.assertFalse(self.poll(296)[2] & B)
        self.m[37].update(vertical_offset=0)
        self.assertFalse(self.poll(300)[2] & B)

    def test_late_drifting_armour_in_reach_does_not_block_fan_forever(self):
        self.s["camera"].update(x=442, y=6)
        self.m[37].update(world_x=738, world_y=194)
        self.m[36].update(world_x=740, world_y=191)
        self.s["drops"] = [dict(item_id=well.BLADE, center_x=311, lane_y=182),
                           dict(item_id=well.FAN, center_x=308, lane_y=185)]
        locate = lambda f: self.w._locate(f, self.s, self.m, 2, well.BLADE)
        self.assertEqual(locate(9), RIGHT)
        self.w.receipts = {well.BOOK: dict(seat=2), items.WATER: dict(seat=2)}
        for f in range(10, 16):
            self.assertEqual(locate(f), RIGHT)
        self.assertEqual(locate(16), A)
        self.assertEqual(locate(17), 0)
        self.assertEqual(self.w._locate(18, self.s, self.m, 1, well.FAN), 0)
        self.s["drops"].clear()
        self.assertEqual(locate(19), 0)
        self.assertNotIn(well.BLADE, self.w.receipts)
        self.assertNotEqual(locate(26), 0)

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
        self.assertEqual(self.poll(267)[2], RIGHT)  # 60 frames before the grounded hold ends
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
        self.assertEqual(self.poll(132)[2], RIGHT)
        self.assertEqual(self.poll(191)[2], RIGHT)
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

    def test_cover_runner_before_jump_even_when_the_rescuer_is_healthy(self):
        self.incoming(role=59, x=1640)
        self.c[36]["hp"] = 76
        self.poll(10)
        self.s["section_signal"] = 4
        self.m[36].update(world_x=1796, world_y=180)
        self.m[37].update(world_x=1871, world_y=169)
        self.assertEqual(self.poll(39)[1:], (LEFT | C, RIGHT))
        self.assertEqual(self.poll(192)[1:], (LEFT | C, RIGHT | B))
        self.assertFalse(self.w.descended)
        self.m[37].update(mode=1, world_x=1963, world_y=400, vertical_offset=-36)
        self.assertEqual(self.poll(230)[1:], (RIGHT, 0))
        self.m[36].update(world_x=1809)
        self.assertEqual(self.poll(234)[1:], (A, 0))
        self.assertIsNone(self.w.saved)

    def test_cover_runner_requires_a_live_guard_on_the_rescuers_left(self):
        self.incoming(role=60, x=1620, mode=3)
        self.c[36]["hp"] = 45
        self.poll(10)
        self.s["section_signal"] = 4
        self.m[36].update(world_x=1810, world_y=180)
        self.assertEqual(self.poll(50)[1], LEFT | C)
        for key, value in (("world_y", 211), ("world_y", None), ("world_x", 1820),
                           ("world_x", 1340), ("mode", 8), ("world_x", None)):
            before = self.m[28].copy()
            self.m[28][key] = value
            self.assertEqual(self.poll(51)[1], 0, key)
            self.m[28] = before
        self.m[36]["vertical_offset"] = -20
        self.assertEqual(self.poll(52)[1], 0)
        self.m[36].update(world_x=1750, vertical_offset=0)
        self.assertEqual(self.poll(53)[1], RIGHT)
        self.m[36]["world_x"] = 1810
        self.c[28]["hp"] = 0
        self.assertEqual(self.poll(54)[1], 0)

    def test_after_the_well_strike_keep_guarding_the_child_until_the_runner_descends(self):
        self.w.wait, self.w.strike, self.w.rim_seen = 3, 10, 1
        self.w.edge, self.w.lane, self.w.child = 1871, 168, (1812, 185)
        self.m[36].update(world_x=1812, world_y=179)
        self.c[36]["hp"], self.c[37]["hp"] = 11, 82
        self.one["lives_with_current"] = self.two["lives_with_current"] = 1
        self.m[35] = dict(world_x=1684, world_y=187, mode=3, vertical_offset=0)
        self.c[35] = dict(role=59, hp=18)

        def check(f):
            return self.w.surface(f, self.s, self.c, self.m, {})[1:]

        self.assertEqual(check(64), (0, RIGHT))
        self.assertEqual(check(65), (LEFT | C, RIGHT))
        self.two["lives_with_current"] = 2
        self.assertEqual(check(66), (0, RIGHT))
        self.two["lives_with_current"] = 1
        self.m[35]["mode"] = 8
        self.assertEqual(check(67), (0, RIGHT))
        self.m[35]["mode"] = 3
        self.assertEqual(check(190), (LEFT | C, RIGHT | B))
        self.assertIsNone(self.w.saved)
        self.m[37].update(mode=1, world_x=1963, world_y=400, vertical_offset=-36)
        self.assertEqual(check(231), (A, 0))
        self.assertEqual(self.w.descended, {2: 231})
        self.assertIsNone(self.w.saved)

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

    def test_old_grounded_wait_cannot_skip_the_rim_opening(self):
        self.w.cover, self.w.wait, self.w.rim_seen = 2, 57, 218
        self.w.edge, self.w.lane = 1871, 168
        self.m[37].update(world_x=1871, world_y=167)
        self.assertEqual(self.w._cross(239, 2, self.m[37]), RIGHT)
        self.assertEqual(self.w._cross(277, 2, self.m[37]), RIGHT)
        self.assertNotIn(2, self.w.jump)
        self.assertEqual(self.w._cross(278, 2, self.m[37]), RIGHT | B)
        self.assertFalse(self.w.descended)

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
        self.wear(self.two, well.BLADE)
        self.poll(12)
        self.assertEqual(self.w.receipts[items.WATER], dict(seat=1, frame=12))
        self.assertEqual(self.w.receipts[well.BLADE], dict(seat=2, frame=12))
        self.wear(self.two, "0x026A")
        self.poll(13)
        self.assertNotIn(well.BLADE, self.w.receipts)

    @staticmethod
    def wear(p, code):
        rows = [dict(slot=1, id=code, count=1)] if code else []
        p.update(equipment_slot_count=len(rows), equipment_candidates=rows)

    def test_stronger_armor_is_kept_without_a_fake_pickup(self):
        self.w.inside, self.w.opened = 10, 20
        self.s.update(phase_byte=5, drops=[dict(item_id=well.BLADE, kind="equipment",
                                               center_x=250, lane_y=172)])
        self.w.chests = dict.fromkeys(well.SOURCES.values(), 30)
        self.w.receipts = {well.FAN: dict(seat=1), well.BOOK: dict(seat=2)}
        self.wear(self.one, "0x026A")
        self.wear(self.two, "0x026B")
        stack(self.one, well.FAN)
        stack(self.two, well.BOOK)
        self.assertEqual(self.w.collect(40, self.s, self.m)[2], 0)
        self.assertIsNone(self.w.leave)
        self.assertEqual(self.w._missing(), {items.WATER})
        self.one["item_candidates"].append(dict(slot=2, id=items.WATER, count=1))
        self.one["inventory_slot_count"] = 2
        self.assertEqual(self.w.collect(41, self.s, self.m)[1:], (LEFT, LEFT))
        report = self.w.report()
        self.assertEqual(report["well_kept_armor"], {1: "0x026A", 2: "0x026B"})
        self.assertNotIn(well.BLADE, report["well_received"])
        self.assertEqual(report["well_missing"], [])

    def test_armor_does_not_block_freeing_the_last_slot_for_water_or_book(self):
        self._both_full_with_book_waiting()
        self.wear(self.one, "0x026A")
        self.wear(self.two, "0x026B")
        self.w._blade_owner(self.s["players"])
        self.assertTrue(self.w._slot_for_supply(600, self.s, well.BOOK))
        self.one["item_candidates"][0]["id"] = "0x022D"
        self.two["item_candidates"][0]["id"] = well.BOOK
        self.s["drops"] = [dict(kind="inventory", item_id=items.WATER)]
        del self.w.receipts[items.WATER]
        self.w.receipts[well.BOOK] = dict(seat=2)
        self.assertTrue(self.w._slot_for_water(610, self.s))
        self.two["equipment_candidates"] = []
        self.assertFalse(self.w._slot_for_water(615, self.s))

    def test_blade_changes_owner_only_on_a_confirmed_upgrade(self):
        self.wear(self.two, "0x026B")
        self.assertEqual(self.w._blade_owner(self.s["players"]), 1)
        self.wear(self.one, "0x026A")
        self.assertIsNone(self.w._blade_owner(self.s["players"]))
        self.assertTrue(self.w.kept_armor)
        self.wear(self.two, "0x027B")
        self.assertEqual(self.w._blade_owner(self.s["players"]), 2)
        self.assertIsNone(self.w.kept_armor)
        self.two["equipment_slot_count"] = 0
        self.assertIsNone(self.w._blade_owner(self.s["players"]))
        self.assertIsNone(self.w.kept_armor)
        self.assertIn(well.BLADE, self.w._missing())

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

    def after_all_chests(self):
        self.full_pack()
        self.s.update(phase_byte=5, section_signal=4, well={"gate": dict(stage="raised")},
                      drops=[dict(kind="equipment", item_id="0x026A")])
        self.one.update(lives_with_current=2, inventory_slot_count=8, weapon_id_hint="0x0248")
        self.one["item_candidates"].append(dict(slot=8, id=well.FAN, count=1))
        self.wear(self.two, well.BLADE)
        self.two.update(lives_with_current=2,
                        item_candidates=[dict(slot=1, id=well.BOOK, count=1),
                                         dict(slot=2, id=items.WATER, count=1)], inventory_slot_count=2)

    def test_flashing_fan_uses_world_coordinates_until_visible_again(self):
        self.full_pack()
        self.w.receipts = {well.BLADE: {"seat": 2}, well.BOOK: {"seat": 2}}
        self.s["camera"].update(x=462, y=6)
        self.m[36].update(world_x=710, world_y=203)
        self.s["drops"] = [dict(item_id=well.FAN, center_x=288, lane_y=192)]
        pick = lambda f: self.w._locate(f, self.s, self.m, 1, well.FAN)
        self.assertEqual(pick(1), RIGHT)
        self.s["drops"] = []
        self.s["camera"]["x"] = 380
        self.assertEqual(pick(2), RIGHT)
        self.m[36].update(world_x=746)
        self.assertEqual(pick(4), 0)
        self.assertFalse(pick(10) & RIGHT)
        self.assertNotIn(1, self.w.last_a)
        self.s["drops"] = [dict(item_id=well.FAN, center_x=370, lane_y=192)]
        self.assertEqual(pick(11), A)

    def _both_full_with_book_waiting(self):
        self.after_all_chests()
        self.one.update(lives_with_current=1)
        self.one["item_candidates"][0]["id"] = items.WATER
        self.wear(self.two, "")
        self.two.update(lives_with_current=1, inventory_slot_count=8,
                        item_candidates=[dict(slot=i+1, id=code, count=n) for i, (code, n) in enumerate((
                            ("0x022A", 3), (items.FIRE, 1), (items.WATER, 1), ("0x0225", 1),
                            ("0x021E", 1), ("0x022C", 2), ("0x0223", 1), ("0x0218", 1)))])
        self.s["drops"] = [dict(kind="inventory", item_id=well.BOOK)]
        self.w.opened, self.w.inside = 125, 50
        self.w.chests = {"gate": 130, "stream_1": 152, "stream_2": 320, "stream_3": 400}
        self.w.receipts = {well.FAN: dict(seat=1), items.WATER: dict(seat=1)}

    def test_share_the_last_slot_before_the_book_is_picked_up(self):
        self._both_full_with_book_waiting()
        del self.w.receipts[items.WATER]
        self.one["item_candidates"] = [dict(slot=1, id=items.WATER, count=1),
                                       dict(slot=2, id=well.FAN, count=1)]
        self.one["inventory_slot_count"] = 2
        self.two["item_candidates"].pop(2)
        self.two["inventory_slot_count"] = 7
        self.assertEqual(self.w.assignments(self.s["players"]), (well.BOOK, items.WATER))
        self.two["inventory_slot_count"] = 8
        self.assertFalse(self.w._share_last_slot(self.s["players"]))
        self.two["inventory_slot_count"] = 7
        self.two["item_candidates"][0].update(id=items.WATER, count=1)
        self.assertFalse(self.w._share_last_slot(self.s["players"]))

    def test_full_bags_take_the_armor_before_the_fan_can_make_space_for_the_book(self):
        self._both_full_with_book_waiting()
        self.assertEqual(self.w.assignments(self.s["players"])[1], well.BLADE)
        self.assertFalse(self.w._slot_for_supply(600, self.s, well.BOOK))
        self.w.receipts[well.BLADE] = dict(seat=2)
        self.assertFalse(self.w._slot_for_supply(605, self.s, well.BOOK))
        self.wear(self.two, well.BLADE)
        self.assertTrue(self.w._slot_for_supply(610, self.s, well.BOOK))
        self.assertFalse(self.w._slot_for_water(610, self.s))
        for t in (dict(drops=[]), dict(enemies=[{}]), dict(chests=[{}]), dict(transition=True)):
            self.assertFalse(self.w._slot_for_supply(610, dict(self.s, **t), well.BOOK))
        self.one.update(weapon_id_hint=well.FAN, inventory_slot_count=7)
        self.one["item_candidates"].pop()
        self.assertEqual(self.w.assignments(self.s["players"]), (well.BOOK, well.BLADE))
        self.assertFalse(self.w._slot_for_supply(780, self.s, well.BOOK))

    def test_no_early_wheel_when_the_book_fits_or_the_bag_read_is_incomplete(self):
        for reason in ("free", "throw", "unknown", "held", "early", "missing"):
            with self.subTest(reason=reason):
                self._both_full_with_book_waiting()
                if reason == "free":
                    self.two["inventory_slot_count"] = 7
                    self.two["item_candidates"].pop()
                elif reason == "throw":
                    self.two["item_candidates"][0]["count"] = 2
                elif reason == "unknown":
                    self.two["item_candidates"].pop()
                elif reason == "held":
                    self.two["item_candidates"][0].update(id=well.BOOK, count=1)
                elif reason == "early":
                    self.w.chests.pop("stream_3")
                elif reason == "missing":
                    self.w.receipts.pop(items.WATER)
                self.assertFalse(self.w._blocked_book(self.s["players"]))
                self.assertEqual(self.w.assignments(self.s["players"])[1], well.BOOK)

    def test_only_switch_early_for_a_confirmed_second_separate_bottle(self):
        self.after_all_chests()
        self.w.opened, self.w.inside = 125, 50
        self.s["drops"].append(dict(kind="inventory", item_id=items.WATER))
        self.one.update(lives_with_current=1)
        self.two.update(lives_with_current=1)
        self.w.receipts = {c: {"seat": seat, "frame": 150}
                           for c, seat in [(well.FAN, 1), (well.BOOK, 2), (well.BLADE, 2)]}
        self.assertTrue(self.w._slot_for_water(990, self.s))
        self.assertTrue(self.w._slot_for_water(1051, self.s))
        self.assertFalse(self.w._slot_for_water(1100, self.s))
        self.assertFalse(self.w._slot_for_water(990, dict(self.s, drops=[])))
        self.assertFalse(self.w._slot_for_water(990, dict(self.s, enemies=[{}])))
        self.two["panel_closed"] = False
        self.assertFalse(self.w._slot_for_water(990, self.s))
        self.two["panel_closed"] = True
        self.two["item_candidates"][1]["count"] = 0
        self.assertFalse(self.w._slot_for_water(990, self.s))
        self.two["item_candidates"][1]["count"] = 1
        self.w.receipts.pop(well.BLADE)
        self.assertFalse(self.w._slot_for_water(990, self.s))

    def test_first_weapon_swap_verifies_the_sword_before_making_space(self):
        self.after_all_chests()
        self.assertEqual(self.poll(100)[1:], (0, 0))
        self.assertTrue(self.w.changing_fan())
        self.assertEqual(self.poll(125)[1:], (C, 0))
        self.s["pause_combat"] = True
        self.one.update(open_panel="items", panel_closed=False,
                        panel_slots=[dict(id=well.FAN, selected=False, direction=6)])
        self.assertEqual(self.poll(146)[1:], (RIGHT, 0))
        self.one["panel_slots"][0]["selected"] = True
        self.assertEqual(self.poll(162)[1:], (C, 0))
        self.s["pause_combat"] = False
        self.one.update(open_panel=None, panel_closed=True, panel_slots=[], selected_slot=8,
                        hud_item_id=well.FAN, hud_item_count=1)
        self.assertEqual(self.poll(180)[1:], (D, 0))
        self.one["item_candidates"][-1]["id"] = "0x0248"
        self.one.update(weapon_id_hint=well.FAN, hud_item_id="0x0248")
        self.assertEqual(self.poll(215)[1:], (B | C, 0))
        self.one["item_candidates"].pop()
        self.one.update(inventory_slot_count=7, selected_slot=1, hud_item_id="0x022D")
        self.assertEqual(self.poll(241)[1:], (LEFT, LEFT))
        self.assertFalse(self.w.changing_fan())
        report = self.w.report()
        self.assertEqual((report["fan_equipped_at"], report["sword_removed_at"]), (215, 241))
        self.assertTrue(report["well_gear_on_entry"])
        self.assertFalse(report["well_received"])
        self.assertFalse(report["well_missing"])

    def test_one_spare_life_requires_both_bottles_and_all_four_receipts(self):
        self.after_all_chests()
        self.c[36].update(role=5, form=5, hp=5)
        self.c[37].update(role=13, form=13, hp=19)
        self.one.update(gauge_full=2)
        self.two.update(lives_with_current=1, gauge_full=5, weapon_id_hint="0x0243")
        self.one["item_candidates"][1]["id"] = items.WATER
        self.assertFalse(self.w._fan_ready(self.s, self.c))
        self.w.receipts = dict.fromkeys(well.SOURCES)
        self.assertTrue(self.w._fan_ready(self.s, self.c))
        for i, hp in ((36, 0), (36, 17), (37, 16), (37, 33)):
            self.assertFalse(self.w._fan_ready(self.s, {**self.c, i: dict(self.c[i], hp=hp)}))
        self.two["item_candidates"][-1]["count"] = 2
        self.assertFalse(self.w._fan_ready(self.s, self.c))

    def test_last_life_avoids_extra_menu_and_keeps_original_weapon(self):
        self.after_all_chests()
        for p in (self.one, self.two):
            p["lives_with_current"] = 1
            self.w = well.Well()
            self.assertEqual(self.poll(100)[1:], (LEFT, LEFT))
            self.assertIsNone(self.w.fan_upgrade)
            p["lives_with_current"] = 2

    def test_last_lives_allow_a_confirmed_fan_swap_with_enough_time(self):
        self.after_all_chests()
        self.w.inside, self.w.opened = 100, 310
        self.s.update(timer_hint=22, drops=[dict(kind="equipment", item_id=well.BLADE)])
        self.one.update(lives_with_current=1)
        self.two.update(lives_with_current=1)
        self.one["item_candidates"][1]["id"] = items.WATER
        self.c[36].update(role=5, form=5, hp=6)
        self.c[37].update(role=13, form=13, hp=33)
        self.wear(self.one, "0x026A")
        self.wear(self.two, "0x026B")
        self.w.chests = dict.fromkeys(well.SOURCES.values(), 480)
        self.w.receipts = {well.FAN: dict(seat=1), items.WATER: dict(seat=1), well.BOOK: dict(seat=2)}
        self.w._blade_owner(self.s["players"])
        self.assertFalse(self.w._fan_ready(dict(self.s, timer_hint=10), self.c))
        self.assertFalse(self.w._fan_ready(dict(self.s, timer_hint=None), self.c))
        self.assertFalse(self.w._fan_ready(self.s, {}))
        self.assertFalse(self.w._fan_ready(dict(self.s, boss=dict(name="张郃")), self.c))
        self.assertTrue(self.w._fan_ready(self.s, self.c))
        self.assertEqual(self.w.collect(971, self.s, self.m, self.c)[1:], (0, 0))
        self.assertTrue(self.w.changing_fan())

    def two_bottles(self):
        self.after_all_chests()
        self.one.update(lives_with_current=1)
        self.one["item_candidates"][1]["id"] = items.WATER
        self.two.update(gauge_full=0, weapon_id_hint="0x0243", hud_item_id=items.WATER,
                        hud_item_count=1, selected_slot=2)
        self.m[36].update(world_x=1722, world_y=196)
        self.m[37].update(world_x=1840, world_y=192)
        self.ai = live_duo.Controller()
        self.w = self.ai.changban.well

    def test_refill_without_swap_owns_the_controls_until_receipt(self):
        self.two_bottles()
        def go(f):
            return self.ai.decide(f, self.s, self.c, self.m)

        self.assertEqual(go(100), (LEFT, LEFT))
        self.assertIsNone(self.w.fan_upgrade)
        self.assertEqual(go(101), (0, D))
        self.assertEqual(go(102), (0, 0))
        self.two.update(gauge_full=5, inventory_slot_count=1, item_candidates=self.two["item_candidates"][:1])
        self.assertEqual(go(103), (LEFT, LEFT))
        self.assertEqual(self.ai.tactics.items.stats["2P 神龙古水消耗"], 1)
        self.assertEqual(items.quantity(self.one, items.WATER), 1)

    def test_incomplete_pickups_or_elapsed_window_do_not_start_a_drink(self):
        self.two_bottles()
        wheel = self.ai.tactics.items
        self.w.opened, self.w.leave = 10, 30
        self.assertFalse(self.w.refill_window(31, wheel))
        self.w.loaded_gear = True
        self.assertTrue(self.w.refill_window(31, wheel))
        self.assertFalse(self.w.refill_window(32, wheel))
        self.w.issue = "出井未确认"
        self.assertFalse(self.w.refill_window(31, wheel))

    def test_no_swap_with_unknown_hand_or_other_hero(self):
        self.after_all_chests()
        self.one["weapon_id_hint"] = None
        self.poll(100)
        self.assertIsNone(self.w.fan_upgrade)
        self.w = well.Well()
        self.one.update(weapon_id_hint="0x0248", character_id=4)
        self.poll(100)
        self.assertIsNone(self.w.fan_upgrade)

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

    def test_interrupted_road_selection_may_start_over_once_in_the_well(self):
        self.full_pack()
        self.supply(0)
        self.assertEqual(self.supply(6)[1], C)
        self.assertIsNone(self.supply(26))
        self.assertIsNotNone(self.supplies.error)
        self.assertIsNone(self.supply(120))
        self.s.update(phase_byte=5, section_signal=4)

        def under(f):
            return self.supplies.poll(f, self.s, self.c, self.m, {}, after_drift=True)

        self.one["panel_closed"] = False
        self.assertIsNone(under(150))
        self.one["panel_closed"] = True
        self.assertEqual(under(151)[1:], (0, 0))
        self.assertEqual(under(157)[1:], (C, 0))
        self.assertIsNone(under(177))
        self.assertIsNone(under(190))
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
