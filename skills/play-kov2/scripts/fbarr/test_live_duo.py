"""Scripted snapshots test the decision boundary, never the game itself."""
import unittest

if __package__:
    from . import live_combo, live_duo, live_items, pgm
    from .test_reactions import encounter, fighter
else:
    import live_combo
    import live_duo
    import live_items
    import pgm
    from test_reactions import encounter, fighter


def pair():
    s, c, m = encounter()
    s["players"][1].update(hp_width=88)
    s["players"][2] = dict(fighter(306, 165), hp_width=80, character_id=11)
    s["boss"]["slot"] = 1
    c[37] = dict(role=13, form=13, hp=76)
    m[37] = dict(world_x=1907, world_y=186, mode=2)
    return s, c, m


def stack(p, code, count=1):
    p.update(item_candidates=[dict(slot=1, id=code, count=count)], inventory_slot_count=1,
             panel_closed=True, selected_slot=1, hud_item_id=code, hud_item_count=count)


class Xinye(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = pair()
        self.s.update(chapter=2, chapter_signal=2, phase_byte=0, section_signal=0,
                      boss=None, enemies=[], camera={"x": 0, "y": 33}, prompt="dialogue")
        self.one, self.two = self.s["players"].values()
        self.one.update(center_x=222, lane_y=153)
        self.two.update(center_x=223, lane_y=163)
        self.ai = live_duo.Controller()

    def go(self, frame):
        return self.ai.decide(frame, self.s, self.c, self.m)

    def cleared(self):
        self.s.update(phase_byte=5, section_signal=3, prompt=None, pause_combat=True,
                      camera=dict(x=1152, y=12), sprites=[])
        self.one["position_valid"] = self.two["position_valid"] = False
        self.m[36].update(world_x=1490, world_y=181)
        self.m[37].update(world_x=1562, world_y=220)

    def test_exit_uses_feet_even_when_one_seat_leaves(self):
        self.cleared()
        self.assertEqual(self.go(0), (pgm.RIGHT, pgm.RIGHT | pgm.UP))
        self.s["players"].pop(1)
        self.assertEqual(self.go(1), (0, pgm.RIGHT | pgm.UP))
        self.m[37]["world_y"] = 198
        self.assertEqual(self.go(2), (0, pgm.RIGHT))
        for f in range(3, 42):
            self.assertEqual(self.go(f), (0, pgm.RIGHT))
        self.assertEqual(self.go(42), (0, 0))
        self.m[37]["world_x"] += 2
        self.assertEqual(self.go(43), (0, pgm.RIGHT))

    def test_exit_keeps_other_seat_moving_and_stops_at_real_transition(self):
        self.cleared()
        self.m[36].update(world_x=1270)
        self.assertEqual(self.go(4), (pgm.RIGHT, pgm.RIGHT | pgm.UP))
        self.m[37].update(mode=8)
        self.assertEqual(self.go(5), (0, 0))
        self.m[37].update(mode=2)
        for change in (dict(transition="scene"), dict(position_suspended=True), dict(phase_byte=0),
                       dict(enemies=[dict(slot=1)]), dict(sprites=[(270, 40, 96, 32, 8, 1, 0x77A001)])):
            self.assertIsNone(self.ai._leave_street(6, {**self.s, **change}, self.c, self.m))

    def test_default_skips_fire_and_leaves_after_boxes(self):
        self.assertEqual(self.go(0), (pgm.A, 0))
        self.s["prompt"] = None
        for f in range(1, 146):
            self.assertEqual(self.go(f), (pgm.UP, pgm.UP))
        self.s.update(phase_byte=6, chests=[dict(world_x=399, world_y=193),
                                            dict(world_x=418, world_y=232)])
        self.one.update(center_x=345, lane_y=160)
        self.two.update(center_x=380, lane_y=199)
        keys = [self.go(f) for f in range(146, 154)]
        for stream in zip(*keys):
            self.assertEqual(set(stream), {pgm.RIGHT, pgm.RIGHT | pgm.A})
        self.s["chests"] = []
        self.one["center_x"] = self.two["center_x"] = 225
        self.assertEqual(self.go(154), (pgm.DOWN, pgm.DOWN))
        self.s.update(phase_byte=0, prompt="dialogue")
        self.go(155)
        self.s["prompt"] = None
        self.assertTrue(all(k & pgm.RIGHT for k in self.go(156)))

    def test_roof_uses_both_attack_buttons_then_early_alley(self):
        self.ai = live_duo.Controller("roof")
        self.go(0)
        self.s["prompt"] = None
        for f in range(1, 337):
            self.assertEqual(self.go(f), (pgm.A if (f-1) % 8 < 4 else 0,) * 2)
        self.s["camera"]["x"] = 308
        self.s["xinye_fire"] = True
        self.one["center_x"], self.two["center_x"] = 284, 355
        self.assertEqual(self.go(337), (pgm.UP, pgm.LEFT))
        self.s.update(phase_byte=4, transition="scene")
        self.assertEqual(self.go(338), (0, 0))
        with self.assertRaises(ValueError):
            live_duo.Controller("unknown")

    def test_armory_time_pressure_needs_a_stalled_box_and_a_free_door(self):
        self.s.update(prompt=None, phase_byte=6, timer_hint=9,
                      chests=[dict(world_x=399, world_y=193)])
        self.m[36].update(world_x=390, world_y=193)
        self.m[37].update(world_x=226, world_y=192)
        self.one.update(center_x=350, lane_y=160)
        self.two.update(center_x=370, lane_y=160)
        for f in range(60):
            self.go(f)
        self.s["chests"][0]["world_x"] -= 20
        for f in range(60, 180):
            self.go(f)
        self.assertFalse(self.ai.leaving_box)
        self.assertEqual(self.go(180), (pgm.LEFT, pgm.DOWN))
        self.assertTrue(self.ai.leaving_box)
        self.s["timer_hint"] = None
        self.assertEqual(self.go(181), (pgm.LEFT, pgm.DOWN))
        self.assertIsNone(self.ai._vault(182, self.s, self.m[36], self.m[37], [object()]))
        self.s.update(phase_byte=0, chests=[])
        self.go(183)
        self.assertFalse(self.ai.leaving_box)
        self.assertIsNone(self.ai.last_box)

    def test_raised_corner_needs_actual_stalled_feet_before_stepping_sideways(self):
        foot = dict(mode=2, vertical_offset=0, world_x=407, world_y=167)
        def step(frame):
            self.ai.last_frame = frame
            return self.ai._dragon_step(foot, False)
        self.assertEqual([step(f) for f in range(3)], [pgm.UP, pgm.UP, pgm.LEFT])
        foot["world_x"] -= 2
        self.assertEqual(step(3), pgm.UP)
        self.assertEqual(step(5), pgm.UP)
        foot["vertical_offset"] = -5
        self.assertEqual(step(6), pgm.UP)
        foot.update(vertical_offset=0, world_y=161, world_x=179)
        self.assertEqual(step(7), 0)
        self.assertEqual(self.ai.dragon_feet, {})

    def test_ground_armory_hits_only_a_confirmed_closed_mouth_after_combat(self):
        self.s.update(phase_byte=6, prompt=None, chests=[])
        def heads(left, right):
            self.s["sprites"] = [(70, 30, 32, 32, 19, 0, left),
                                 (315, 30, 32, 32, 19, 0, right)]
        def play(f):
            return self.ai._vault(f, self.s, self.m[36], self.m[37], [])
        self.ai.vault_at = self.ai.lock_at = 0
        heads(0x7A3AED, 0x7A5DA5)
        self.assertEqual(play(0), (pgm.RIGHT, pgm.LEFT))
        self.assertEqual(play(17), (0, pgm.A))
        self.assertEqual(play(21), (0, 0))
        heads(0x7A4171, 0x7A5721)
        self.assertEqual(play(53), (pgm.A, 0))
        heads(0x7A4171, 0x7A5DA5)
        self.assertEqual(play(89), (0, 0))
        self.assertEqual(play(255), (pgm.A, 0))
        self.assertEqual(self.ai.opened, 255)
        self.ai._reset_vault()
        self.assertFalse(self.ai.partial_lock)

    def test_ground_armory_both_books_do_not_unlock_a_guarded_exit(self):
        stack(self.one, "0x0228")
        stack(self.two, "0x0225")
        self.ai.vault_at = self.ai.lock_at = self.ai.opened = 0
        self.ai.vault_box = 310
        self.m[36]["world_x"], self.m[37]["world_x"] = 260, 228
        def play(f, targets):
            return self.ai._vault(f, self.s, self.m[36], self.m[37], targets)
        self.assertIsNone(play(328, [object()]))
        self.assertIsNone(play(355, [object()]))
        self.assertEqual(play(356, []), (pgm.DOWN, pgm.DOWN))
        self.assertEqual(play(450, []), (pgm.LEFT, pgm.DOWN))

    def test_retry_only_a_stalled_crate_and_cancel_for_new_fighters(self):
        self.s.update(phase_byte=6, chests=[dict(world_x=399, world_y=193)], timer_hint=15)
        one, two = self.m[36], self.m[37]
        one.update(world_x=398, world_y=193, mode=2, vertical_offset=0)
        two.update(world_x=356, world_y=205, mode=2, vertical_offset=0)
        for f in range(75):
            self.assertIsNone(self.ai._vault(f, self.s, one, two, []))
        self.assertEqual(self.ai._vault(75, self.s, one, two, []), (pgm.LEFT, pgm.UP))
        one["world_x"] = 355
        two["world_y"] = 193
        self.assertEqual(self.ai._vault(76, self.s, one, two, []), (pgm.RIGHT, pgm.RIGHT | pgm.A))
        two["vertical_offset"] = -9
        self.assertEqual(self.ai._vault(77, self.s, one, two, [])[1], 0)
        self.assertIsNone(self.ai._vault(78, self.s, one, two, [object()]))
        self.assertIsNone(self.ai.last_box)
        self.ai.strict_vault = True
        for f in range(79, 205):
            self.assertIsNone(self.ai._vault(f, self.s, one, two, []))

    def test_clock_alone_never_cancels_the_lock_and_failures_yield_to_fighters(self):
        s = dict(chests=[dict(world_x=399, world_y=193)], timer_hint=0)
        self.ai.vault_at = 0
        for f in range(180):
            self.assertFalse(self.ai._stalled_box(f, s, []))
        self.ai._reset_vault()
        for f in range(180):
            self.assertFalse(self.ai._stalled_box(f, dict(s, timer_hint=None), []))
        self.assertFalse(self.ai._stalled_box(180, s, [object()]))
        self.assertFalse(self.ai._stalled_box(181, s, []))
        self.ai.vault_issue = "武器库两侧龙嘴未开"
        self.assertIsNone(self.ai._vault(182, self.s, self.m[36], self.m[37], [object()]))
        self.assertEqual(self.ai._vault(183, self.s, self.m[36], self.m[37], []),
                         (pgm.LEFT, pgm.LEFT))

    def test_street_trap_is_continuous_and_each_seat_must_be_free_to_walk(self):
        self.s.update(section_signal=1, pause_combat=True, prompt=None)
        for p in (self.one, self.two):
            p.update(position_valid=False, clipped_edge="bottom", center_x=None, lane_y=None)
        for f in range(59):
            self.assertEqual(self.go(f), (0, 0))
        self.m[37]["mode"] = 6
        self.assertEqual(self.go(59), (pgm.UP, 0))
        self.m[37].update(mode=2, vertical_offset=-6)
        self.assertEqual(self.go(60), (pgm.UP, 0))
        self.m[37].update(vertical_offset=0)
        self.assertEqual(self.go(61), (pgm.UP, pgm.UP))
        self.assertEqual(self.go(65), (0, 0))
        self.s["position_suspended"] = True
        for f in range(66, 130):
            self.assertEqual(self.go(f), (0, 0))
        self.s.update(position_suspended=False)
        self.assertEqual(self.go(130), (0, 0))
        self.two["open_panel"] = True
        self.go(131)
        self.assertEqual(self.ai.street_trap, 0)

    def test_outer_deck_scholar_returns_only_when_feet_are_clipped_and_pad_is_idle(self):
        s, c, m = self.s, self.c, self.m
        s.update(chapter=4, phase_byte=7, prompt=None, pause_combat=True)
        s["players"].pop(2)
        c[37]["hp"] = 0
        self.one.update(clipped_edge="bottom", position_valid=False, weapon_id_hint="0x0248",
                        lives_with_current=1, panel_closed=True)
        m[36].update(mode=2, vertical_offset=0, world_y=257)

        def walk(keys=(0, 0)):
            return self.ai._street_recovery(s, c, m, keys)

        self.assertEqual(walk(), (pgm.UP, 0))
        self.assertEqual(walk((pgm.C, 0)), (pgm.C, 0))
        for row, key, value in ((s, "phase_byte", 10), (s, "boss", {"name": "甘宁"}),
                                (s, "pause_combat", False), (self.one, "weapon_id_hint", "0x024C"),
                                (self.one, "position_valid", True), (c[37], "hp", 5),
                                (m[36], "world_y", 283), (m[36], "mode", 8)):
            old, row[key] = row[key], value
            self.assertEqual(walk(), (0, 0), key)
            row[key] = old

    def test_stern_recovers_clipped_feet_and_ignores_real_transfer(self):
        s, c, m = self.s, self.c, self.m
        s.update(chapter=4, chapter_signal=4, phase_byte=10, section_signal=3,
                 prompt=None, pause_combat=True, boss={"name": "甘宁"})
        for i, p in s["players"].items():
            p.update(clipped_edge="bottom", position_valid=False)
            m[i+35].update(mode=2, vertical_offset=0, world_y=347)
        def walk():
            return self.ai._street_recovery(s, c, m, (0, 0))
        self.assertEqual(walk(), (0, 0))
        s["camera"]["y"] = 23
        m[36]["world_y"] = m[37]["world_y"] = 247
        m[37]["mode"] = 6
        self.assertEqual(walk(), (pgm.UP, 0))
        self.one.update(clipped_edge=None, position_valid=True)
        s["pause_combat"] = False
        m[37]["mode"] = 2
        self.assertEqual(walk(), (0, pgm.UP))
        self.ai.reaction[2] = pgm.C
        self.assertEqual(walk(), (0, 0))
        self.ai.reaction.clear()
        self.one["open_panel"] = True
        self.assertEqual(walk(), (0, 0))
        self.one["open_panel"] = False
        self.assertEqual(walk(), (0, 0))

    def test_closed_or_unknown_roof_keeps_both_seats_on_the_street(self):
        self.ai = live_duo.Controller("roof")
        self.ai.opening_seen = True
        self.s.update(prompt=None, camera=dict(x=320, y=0))
        self.one.update(center_x=270, lane_y=180)
        self.two.update(center_x=280, lane_y=195)
        for f, actual in enumerate((None, False, None)):
            self.s["xinye_fire"] = actual
            self.assertEqual(self.go(f), (pgm.RIGHT, pgm.RIGHT))
            self.assertIsNone(self.ai.roof_at)
        self.s["xinye_fire"] = True
        self.assertEqual(self.go(3), (pgm.UP, pgm.UP))
        self.s["xinye_fire"] = None
        self.assertEqual(self.go(4), (pgm.UP, pgm.UP))
        self.assertTrue(self.ai.xinye_fire)
        self.assertNotIn(pgm.UP, self.go(6))
        self.assertIsNone(self.ai.xinye_fire)

    def test_bypass_the_wall_instead_of_holding_up_after_the_armory(self):
        self.ai.opening_seen = True
        self.s.update(prompt=None, camera=dict(x=0, y=0), xinye_fire=False)
        self.one.update(center_x=285, lane_y=185)
        self.two.update(center_x=305, lane_y=208)
        self.assertEqual(self.go(0), (pgm.RIGHT | pgm.DOWN,)*2)
        self.s["camera"]["x"] = 300
        self.assertEqual(self.go(1), (pgm.RIGHT,)*2)
        self.assertIsNone(self.ai.roof_at)

    def test_cao_ren_entry_tracks_two_slots_without_restarting_after_landing(self):
        self.s.update(phase_byte=2, section_signal=4, prompt=None, dam=dict(stage=1, xywh=[233, 17, 320, 200]))
        self.m[36].update(world_y=182)
        self.m[37].update(world_y=214)
        self.m[28].update(mode=1, vertical_offset=-62)
        for slot in (1, 2):
            self.ai = live_duo.Controller()
            self.s["boss"] = dict(name="曹仁", slot=slot, hp_pixels=704)
            self.c[27+slot] = dict(role=26, form=26, hp=704)
            for f in range(29):
                self.assertEqual(self.go(f), (0, 0))
            for f in range(29, 58):
                self.assertEqual(self.go(f), (pgm.DOWN, pgm.UP))
            self.go(58)
            self.assertIn("水闸", self.ai.label)
            self.assertEqual(self.ai.cao_arrival, 0)
        self.m[28].update(mode=2, vertical_offset=0)
        self.s["boss"]["slot"] = 1
        self.go(70)
        self.assertIsNone(self.ai.cao_arrival)

    def test_opening_requires_observed_dialogue_and_valid_players(self):
        self.s["prompt"] = None
        self.assertTrue(all(k & pgm.RIGHT for k in self.go(1)))
        self.s["prompt"] = "dialogue"
        self.go(2)
        self.c[37]["hp"] = 0
        self.s["prompt"] = None
        self.assertEqual(self.go(3), (pgm.UP, 0))
        self.s["pause_combat"] = True
        self.assertEqual(self.go(4), (0, 0))

    def test_prompt_may_end_before_previous_section_counter_rolls_over(self):
        for mode in ("roof", "armory"):
            self.ai = live_duo.Controller(mode)
            self.s.update(section_signal=3, prompt="dialogue")
            self.go(0)
            self.s["prompt"] = None
            for f in range(1, 70):
                if f == 52:
                    self.s["section_signal"] = 0
                key = pgm.UP if mode == "armory" else pgm.A if (f-1) % 8 < 4 else 0
                self.assertEqual(self.go(f), (key, key))
            self.assertEqual(self.ai.opening_at, 1)

    def test_stale_section_without_the_street_prompt_does_not_start_a_route(self):
        self.s.update(section_signal=3, prompt=None)
        self.go(0)
        self.assertFalse(self.ai.opening_seen)
        self.s.update(prompt="dialogue", camera={"x": 70, "y": 33})
        self.go(1)
        self.s["prompt"] = None
        self.go(2)
        self.assertFalse(self.ai.opening_seen)
        self.s["pause_combat"] = False
        self.assertTrue(self.go(6)[0] & pgm.RIGHT)

    def test_fence_needs_matching_lane_and_ahead_and_no_enemy(self):
        self.s.update(prompt=None, phase_byte=5, section_signal=2,
                      sprites=[[210, 79, 128, 86, 8, 0, 0x78BF9C]])
        self.two["lane_y"] = 195
        self.assertEqual(self.go(0)[0], pgm.RIGHT | pgm.A)
        self.assertEqual(self.ai.label, "攻击木栅栏 / 分线推进")
        self.one["center_x"] = 301
        self.assertFalse(self.go(1)[0] & pgm.A)
        self.one["center_x"] = 222
        self.s["enemies"] = [dict(center_x=198, lane_y=153, xywh=[150, 70, 96, 79],
                                  shape=4821954, slot=6, is_boss=False)]
        self.c[33] = dict(hp=21)
        self.go(2)
        self.assertNotIn("木栅栏", self.ai.label)
        self.assertIn("对线", self.ai.label)

    def test_zhao_yun_closes_the_gap_in_the_xinye_spear_wave(self):
        self.s.update(prompt=None, section_signal=1)
        self.one["center_x"], self.two["center_x"] = 135, 315
        self.s["enemies"] = [
            dict(center_x=433, lane_y=186, xywh=[385, 90, 96, 79],
                 shape=4821954, slot=k, is_boss=False) for k in (1, 2, 3, 6)]
        self.assertEqual(self.go(0)[1], pgm.LEFT)
        self.assertIn("靠拢普通孔明", self.ai.label)
        self.one["center_x"] = 215
        self.assertTrue(self.go(1)[1] & pgm.RIGHT)
        self.assertNotIn("靠拢普通孔明", self.ai.label)
        self.one.update(center_x=135, hp_pixels=0)
        self.assertTrue(self.go(2)[1] & pgm.RIGHT)
        self.one["hp_pixels"] = 76
        self.s["enemies"].pop()
        self.assertTrue(self.go(3)[1] & pgm.RIGHT)

    def test_try_attack_is_bounded_and_resets_after_movement(self):
        self.s.update(prompt=None, phase_byte=5)
        for f in range(60):
            self.assertFalse(any(k & pgm.A for k in self.go(f)))
        keys = [self.go(f) for f in range(60, 108)]
        self.assertEqual(sum(bool(k & pgm.A) for row in keys for k in row), 48)
        self.assertFalse(any(k & pgm.A for k in self.go(108)))
        for f in range(109, 225):
            self.s["camera"]["x"] += 1
            self.assertFalse(any(k & pgm.A for k in self.go(f)))

    def test_unseen_obstacle_fallback_ignores_screen_edge_and_boss(self):
        self.s.update(prompt=None, phase_byte=5)
        self.one["center_x"] = self.two["center_x"] = 415
        for f in range(100):
            self.assertFalse(any(k & pgm.A for k in self.go(f)))
        self.s["boss"] = dict(name="曹仁", hp_pixels=220)
        self.one["center_x"] = self.two["center_x"] = 222
        for f in range(100, 200):
            self.assertFalse(any(k & pgm.A for k in self.go(f)))

    def test_street_last_soldier_partly_below_screen_requires_matching_body(self):
        self.s.update(phase_byte=5, section_signal=2, prompt=None, camera=dict(x=1146, y=1))
        self.c[28].update(role=59, hp=26)
        self.m[28].update(world_x=1158, world_y=247, mode=2)
        for i in (36, 37):
            self.m[i].update(world_x=1527, world_y=187)
        self.assertFalse(any(k & pgm.LEFT for k in self.go(0)))  # stale slot
        self.s["sprites"].append((-24, 191, 96, 58, 12, 0, 0x4DD282))
        self.assertEqual(self.go(1), (pgm.LEFT | pgm.DOWN,) * 2)
        for i in (36, 37):
            self.m[i].update(world_x=1299, world_y=242)
        self.assertEqual(self.go(2), (pgm.LEFT | pgm.A, pgm.LEFT))
        self.c[28]["hp"] = 0
        self.assertFalse(any(k & pgm.LEFT for k in self.go(3)))

    def test_last_cart_requires_both_operator_and_live_launcher_in_same_lane(self):
        self.s.update(phase_byte=5, section_signal=2, prompt=None, camera=dict(x=1146, y=1))
        self.c[28].update(role=59, hp=0)
        for i in (36, 37):
            self.m[i].update(world_x=1434, world_y=230)
        self.s["sprites"] = [(84, 164, 160, 72, 8, 0, 0x77B8E4)]
        self.go(0)
        self.assertNotIn("弩车", self.ai.label)
        self.s["sprites"].append((209, 118, 64, 74, 25, 0, 0x4D4A7D))
        self.go(1)
        self.assertNotIn("弩车", self.ai.label)
        self.s["sprites"][1] = (209, 155, 64, 74, 25, 0, 0x4D4A7D)
        self.go(2)
        self.assertIn("下方弩车", self.ai.label)
        for i in (36, 37):
            self.m[i]["world_x"] = 1380
        self.assertEqual(self.go(3), (pgm.LEFT | pgm.A, pgm.LEFT))
        self.s["sprites"][0] = (84, 164, 160, 72, 8, 0, 0x77DD97)
        self.go(4)
        self.assertNotIn("弩车", self.ai.label)
        self.s["sprites"][0] = (84, 164, 160, 72, 8, 0, 0x77A268)
        self.ai.street_frames["下方"] = 240
        self.go(5)
        self.assertNotIn("弩车", self.ai.label)

    def test_armory_restarts_after_writ_only_with_two_closed_heads(self):
        self.s.update(phase_byte=6, prompt=None, drops=[], sprites=[])
        stack(self.one, live_items.XIAHOU_SEAL, 2)
        self.m[36].update(world_x=337, world_y=162)
        self.m[37].update(world_x=179, world_y=162)
        self.go(0)
        self.assertIsNone(self.ai.vault_at)
        self.s["sprites"] = [(0, 0, 64, 40, 19, 0, z) for z in (0x7A3AED, 0x7A5721)]
        self.assertEqual(self.go(1), (pgm.RIGHT, pgm.LEFT))
        self.ai.vault_issue = "武器库两侧龙嘴未开"
        self.assertEqual(self.go(2), (pgm.LEFT, pgm.RIGHT))
        self.m[36]["world_x"] = self.m[37]["world_x"] = 225
        self.assertEqual(self.go(3), (pgm.DOWN, pgm.DOWN))

    def test_armory_uses_spear_reach_then_walks_in_and_checks_bags(self):
        self.s.update(phase_byte=6, prompt=None, drops=[dict(kind="seal_refill")])
        stack(self.one, live_items.XIAHOU_SEAL)
        self.m[36].update(world_x=398, world_y=193)
        self.m[37].update(world_x=311, world_y=201)
        self.assertEqual(self.go(10), (pgm.A, pgm.UP))
        stack(self.one, live_items.XIAHOU_SEAL, 2)
        self.m[36].update(world_x=337, world_y=162)
        self.m[37].update(world_x=179, world_y=162)
        self.assertEqual(self.go(11), (pgm.RIGHT, pgm.LEFT))
        self.s["sprites"] += [(0, 0, 64, 40, 19, 0, z) for z in (0x7A4171, 0x7A5DA5)]
        self.s["sprites"].append((216, 173, 64, 32, 8, 0, 0x779E43))
        for f in range(12, 540):
            self.go(f)
        self.m[37].update(world_x=197, world_y=193)
        self.assertEqual(self.go(540)[1], pgm.A)
        self.s["drops"] = [dict(kind="inventory", item_id="0x0225")]
        self.assertEqual(self.go(541)[1], pgm.RIGHT | pgm.DOWN)
        self.assertIsNone(self.ai.books)
        stack(self.one, "0x0228")
        stack(self.two, "0x0225")
        for f in range(542, 566):
            self.assertEqual(self.go(f), (0, 0))
        self.assertEqual(self.go(566), (pgm.DOWN, pgm.DOWN))


class Control(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = pair()
        self.p = self.s["players"]
        self.ai = live_duo.Controller()

    def go(self, f):
        keys = self.ai.decide(f, self.s, self.c, self.m)
        for k in keys:
            self.assertEqual(pgm.keymask(k), k)
            self.assertFalse(k & (pgm.COIN | pgm.START))
        return keys

    def test_guard_interrupts_and_releases_attack(self):
        self.m[28].update(mode=8, attack_group=0)
        self.s["enemies"][0]["shape"] = 0x295464
        self.assertEqual(self.go(0)[0], pgm.DOWN)
        self.assertIn(1, self.ai.plans)
        self.s, self.c, self.m = pair()
        self.assertEqual(self.go(1)[0], pgm.RIGHT | pgm.C)
        self.assertNotIn(1, self.ai.plans)
        self.s["transition"] = "chapter_end"
        self.assertEqual(self.go(2), (0, 0))

    def prime_counter(self):
        self.m[28].update(mode=8, attack_group=0)
        self.s["enemies"][0]["shape"] = 0x295464
        self.go(0)
        self.s, self.c, self.m = pair()
        for f in range(1, 8):
            self.assertEqual(self.go(f)[0], pgm.C | pgm.RIGHT)
        self.m[28].update(mode=2, attack_group=0)

    def test_one_guarded_counter_when_clear(self):
        self.prime_counter()
        keys = [self.go(f)[0] for f in range(8, 20)]
        self.assertEqual(keys, [0]*2 + [pgm.RIGHT]*2 + [0]*2 + [pgm.RIGHT]*4 + [pgm.RIGHT | pgm.A]*2)
        self.assertFalse(self.ai.guarded)

    def test_no_counter_if_hurt(self):
        self.prime_counter()
        self.c[36]["hp"] -= 1
        self.go(8)
        self.assertNotIn("试撞", self.ai.label)

    def test_damage_after_start_interrupts_counter(self):
        self.prime_counter()
        self.go(8)
        self.c[36]["hp"] -= 1
        self.assertEqual(self.go(9)[0], 0)
        self.assertNotIn(1, self.ai.plans)

    def test_target_leaves_after_guard(self):
        self.prime_counter()
        self.go(8)
        self.s["enemies"] = []
        self.go(9)
        self.assertNotIn(1, self.ai.plans)

    def test_new_attack_interrupts_counter(self):
        self.prime_counter()
        self.go(8)
        self.m[28].update(mode=3, attack_group=2)
        self.assertEqual(self.go(9)[0], pgm.DOWN)
        self.assertNotIn(1, self.ai.plans)

    def test_clipped_and_missing_seats(self):
        self.p[1].update(position_valid=False, clipped_edge="right", center_x=None)
        del self.p[2]
        self.assertEqual(self.go(4), (pgm.LEFT, 0))
        self.p[1]["hp_pixels"] = 0
        self.assertEqual(self.go(5), (0, 0))

    def test_a_pan_that_hides_only_the_feet_is_not_a_new_lane(self):
        p = self.p[1]
        p.update(position_valid=False, center_x=None, lane_y=None, clipped_edge="bottom")
        self.s["camera"]["y"] = 30
        self.m[36]["world_y"] = 254
        for f in range(30):
            self.assertEqual(self.go(f)[0], 0)
        self.m[36]["world_y"] = 264
        self.assertEqual(self.go(30)[0], pgm.UP)
        self.m[36]["world_y"] = 257
        for f in range(31, 31+self.ai.bottom_grace):
            self.assertEqual(self.go(f)[0], 0)
        self.assertEqual(self.go(31+self.ai.bottom_grace)[0], pgm.UP)
        # A gap in observation cannot carry an old re-entry timer over.
        self.assertEqual(self.go(300)[0], 0)
        self.m[36].pop("world_y")
        self.assertEqual(self.go(301)[0], pgm.UP)

    def test_pause_and_disappearance_cut_off_stale_guard(self):
        self.go(10)
        self.s.update(pause_combat=True)
        self.assertEqual(self.go(11), (0, 0))
        self.assertFalse(self.ai.plans)
        self.s.update(pause_combat=False, players={})
        self.assertEqual(self.go(12), (0, 0))

    def test_delayed_ally_health(self):
        self.p[1].update(lives_with_current=0)
        self.assertEqual(self.go(50)[0], 0)

    def test_form_or_role_mismatch(self):
        self.p[1]["form_hint"] = "夏侯惇"
        self.c[37]["form"] = 1
        self.assertEqual(self.go(9), (0, 0))

    def test_down_and_dialogue_release(self):
        self.go(1)
        self.p[1]["pose_hint"] = "down"
        self.assertEqual(self.go(2)[0], 0)
        self.s.update(prompt="dialogue", pause_combat=True)
        self.assertEqual(self.go(3), (pgm.A, 0))
        self.assertFalse(self.ai.plans)

    def test_spear_opening_uses_both_last_lives_on_entry_only(self):
        ai = self.ai.special
        self.s.update(chapter=3, phase_byte=1, section_signal=4)
        self.c[28].update(role=32, form=32, hp=704)
        for i in (1, 2):
            self.p[i].update(character_id=live_duo.CHARACTER[i], lives_with_current=1)
            self.c[i+35].update(role=live_duo.ROLE[i], form=live_duo.ROLE[i], hp=32)
        self.c[36]["hp"] = 41
        ai.begin(1, self.s, self.c, self.m)
        self.c[36]["hp"] = 10
        ai.begin(2, self.s, self.c, self.m)
        self.assertFalse(ai.low_pair)
        ai.begin(5, self.s, self.c, self.m)
        self.assertTrue(ai.low_pair)
        self.p.pop(1)
        ai.begin(6, self.s, self.c, self.m)
        self.assertTrue(ai.low_pair)
        self.c[28]["hp"] = 1
        ai.begin(7, self.s, self.c, self.m)
        self.assertFalse(ai.low_pair)
        self.c[28]["hp"] = 704
        ai.begin(10, self.s, self.c, self.m)
        self.assertFalse(ai.low_pair)

    def test_safe_spear_opening_excludes_other_seats_and_rooms(self):
        for scenario in ("extra_life", "wrong_hero", "wrong_room", "wrong_enemy", "third", "no_actor"):
            with self.subTest(scenario=scenario):
                s, c, m = pair()
                s.update(chapter=3, phase_byte=1)
                c[28].update(role=32, form=32, hp=704)
                for i in (1, 2):
                    s["players"][i].update(character_id=live_duo.CHARACTER[i], lives_with_current=1)
                    c[i+35].update(role=live_duo.ROLE[i], form=live_duo.ROLE[i], hp=20)
                if scenario == "extra_life":
                    s["players"][2]["lives_with_current"] = 2
                if scenario == "wrong_hero":
                    s["players"][1]["character_id"] = 14
                if scenario == "wrong_room":
                    s["phase_byte"] = 5
                if scenario == "wrong_enemy":
                    c[28]["role"] = 41
                if scenario == "third":
                    s["players"][3] = {}
                if scenario == "no_actor":
                    c.pop(36)
                self.ai.special.begin(20, s, c, m)
                self.assertFalse(self.ai.special.low_pair)

    def test_wu_only_at_the_red_cliffs_vote(self):
        self.s.update(chapter=4, chapter_signal=4, phase_byte=1, section_signal=1,
                      prompt="choice", choice_marks={"A": 0, "B": 0}, pause_combat=True)
        self.assertFalse(self.ai.tactics.recruit_zhang_he)
        self.assertEqual(self.go(20), (pgm.B, 0))
        self.s["choice_marks"]["B"] = 1
        self.assertEqual(self.go(39), (0, pgm.B))
        self.s["choice_marks"]["B"] = 2
        self.assertEqual(self.go(40), (0, 0))
        self.ai = live_duo.Controller(side="wei", recruit_zhang_he=True)
        self.assertTrue(self.ai.tactics.recruit_zhang_he)
        self.s["choice_marks"]["B"] = 0
        self.assertEqual(self.go(44), (pgm.A, 0))
        for field in ("chapter", "phase_byte", "section_signal"):
            other = dict(self.s, **{field: 3})
            self.assertEqual(live_duo.election(other, 0), (pgm.A, 0))
        with self.assertRaises(ValueError):
            live_duo.Controller(side="either")

    def test_survivor_advances_without_adding_a_credit(self):
        self.s["players"].pop(1)
        self.s.update(prompt="dialogue", pause_combat=True)
        self.assertEqual(self.go(10), (pgm.A, 0))
        self.assertEqual(live_duo.election(self.s, 0, survivor=True), (0, pgm.A))
        self.s.update(prompt="surrender", choice_marks={"B": 0})
        self.assertEqual(self.go(11), (0, pgm.B))
        self.s["choice_marks"]["B"] = 1
        self.assertEqual(self.go(12), (0, 0))
        self.s["players"].clear()
        self.assertEqual(live_duo.election(self.s, 0), (0, 0))

    def test_votes(self):
        self.s.update(prompt="surrender", pause_combat=True)
        self.assertEqual(self.go(20), (pgm.B, 0))
        self.s["choice_marks"] = {"B": 1}
        self.assertEqual(self.go(39), (0, pgm.B))
        self.s["choice_marks"] = {"B": 2}
        self.assertEqual(self.go(40), (0, 0))
        self.s.update(prompt="river_route", choice_marks=None)
        self.assertEqual(self.go(41), (pgm.A, 0))

    def test_flickering_street_exit(self):
        self.s.update(chapter_signal=2, chapter=2, phase_byte=0, section_signal=1, boss=None,
                      camera={"x": 1086}, exit_hint={"direction": "up", "world_x": 1330})
        self.p[1]["center_x"] = 156
        self.assertEqual(self.go(10), (pgm.RIGHT, pgm.LEFT))
        self.s["exit_hint"] = None
        del self.p[1]
        self.p[2]["center_x"] = 225
        self.assertEqual(self.go(11), (0, pgm.UP))
        self.s.update(section_signal=2, enemies=[])
        self.assertTrue(self.go(12)[1] & pgm.RIGHT)

    def test_missing_or_inactive_slots(self):
        self.go(1)
        self.c.pop(36)
        self.c[37]["hp"] = 0
        self.assertEqual(self.go(2), (0, 0))
        self.assertFalse(self.ai.plans)

    def test_party_attacks_gate_only_after_boss(self):
        self.s.update(chapter=2, chapter_signal=2, phase_byte=2, boss=None, camera={"y": 0},
                      dam=dict(stage=1, xywh=[280, 17, 320, 200]), enemies=[])
        self.p[1].update(center_x=245, lane_y=152)
        self.p[2].update(center_x=224, lane_y=152)
        self.assertNotEqual(self.go(10), (pgm.DOWN, pgm.DOWN))
        self.s.update(boss={"name": "曹仁"})
        self.assertEqual(self.go(11), (pgm.DOWN, pgm.DOWN))
        for f in range(12, 15):
            self.go(f)
        self.assertEqual(self.go(15), (pgm.DOWN | pgm.RIGHT, pgm.UP | pgm.A))
        for f in range(16, 19):
            self.go(f)
        self.assertEqual(self.go(19), (pgm.RIGHT | pgm.A, 0))
        self.s["dam"]["stage"] = 3
        self.go(20)
        self.assertFalse(self.ai.plans)

    def test_gate_does_not_starve_combat_when_alignment_is_impossible(self):
        self.s.update(chapter=2, chapter_signal=2, phase_byte=2, boss=dict(name="曹仁"),
                      camera={"y": 10}, dam=dict(stage=2, xywh=[280, 7, 320, 200]), enemies=[])
        for p in self.p.values():
            p.update(center_x=235, lane_y=190)
        for f in range(300):
            self.assertTrue(all(k & pgm.UP for k in self.go(f)))
        self.s["enemies"] = [dict(slot=1, is_boss=True, center_x=260, lane_y=190,
                                 xywh=[220, 135, 80, 54])]
        self.assertEqual(self.go(300), (pgm.DOWN, pgm.DOWN))
        self.assertNotIn("水闸对线", self.ai.label)

    def test_frame_gap_discards_interrupted_move(self):
        self.go(10)
        self.assertIn(1, self.ai.plans)
        self.go(14)
        self.assertNotIn(1, self.ai.plans)

    def test_change_target_does_not_finish_stale_inputs(self):
        self.assertEqual(self.go(11)[0], pgm.DOWN)
        self.s["enemies"] = []
        self.go(12)
        self.assertEqual(self.ai.plans, {})

    def test_one_pickup_does_not_stop_partner(self):
        self.s["drops"] = [dict(kind="inventory", item_id=live_items.FIRE, center_x=305, lane_y=165)]
        self.assertEqual(self.go(4), (pgm.DOWN, pgm.A))

    def test_holding_water_no_grab_even_while_attacking(self):
        stack(self.p[1], live_items.WATER)
        self.s.update(drops=[dict(kind="inventory", item_id=live_items.WATER, center_x=414, lane_y=164)])
        for f in range(32):
            self.assertFalse(self.go(f)[0] & pgm.A)

    def crowd(self, bars, *, chest=False, boss=False):
        e = self.s["enemies"][0]
        self.s["enemies"] = [dict(e, slot=j, is_boss=boss and j == 1, center_x=421, lane_y=164)
                             for j in (1, 2, 3)]
        self.s["boss"] = self.s["boss"] if boss else None
        if chest:
            self.s.update(chapter=2, chapter_signal=2, phase_byte=8, chests=[{}])
        self.m[28].update(mode=2, attack_group=0)
        for p in self.p.values():
            p["gauge_full"] = bars

    def test_first_chapter_mobs_and_boss_crowd_always_keep_both_bars(self):
        for boss in (False, True):
            for bars in (1, 2, 5):
                with self.subTest(boss=boss, bars=bars):
                    self.setUp()
                    self.crowd(bars, boss=boss)
                    masks = [self.go(f) for f in range(36)]
                    self.assertFalse(any(k & pgm.B for row in masks for k in row))
                    self.assertIn(pgm.RIGHT | pgm.A, [k[0] for k in masks])

    def test_spare_bar_only_in_new_room_with_chests_and_three_mobs(self):
        self.crowd(2, chest=True)
        self.assertEqual([self.go(f)[0] for f in range(12)],
                         [0]*4 + [pgm.LEFT]*4 + [pgm.RIGHT | pgm.B]*4)
        for bars in (1, 0, None, 6, True, "2"):
            self.assertFalse(live_combo.can_spend(dict(gauge_full=bars)))

    def test_recheck_before_lightning(self):
        for change in ("last", "missing", "boss", "chest", "crowd"):
            with self.subTest(change=change):
                self.setUp()
                self.crowd(2, chest=True)
                for f in range(8):
                    self.go(f)
                self.assertEqual(self.ai.plans[1][1], "落雷术")
                if change == "last":
                    self.p[1]["gauge_full"] = 1
                if change == "missing":
                    self.p[1]["gauge_full"] = None
                if change == "boss":
                    self.s["enemies"][2]["is_boss"] = True
                if change == "chest":
                    self.s["chests"] = []
                if change == "crowd":
                    self.s["enemies"].pop()
                self.assertFalse(any(self.go(f)[0] & pgm.B for f in range(8, 13)))


class Bottle(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = pair()
        self.p = self.s["players"]
        self.m[28].update(mode=1, world_x=2040, world_y=186, attack_group=0)
        self.bottle = dict(kind="inventory", item_id=live_items.WATER, center_x=306, lane_y=165)
        self.ai = live_duo.Controller()
        self.water = self.ai.water

    def poll(self, f, avoid=None):
        return self.water.poll(f, self.s, self.p, self.c, self.m, avoid)

    def ready(self):
        self.assertIsNotNone(self.poll(10))
        self.m[28].update(mode=3, attack_group=6)
        self.assertEqual(self.poll(11), (pgm.UP, 0))
        self.m[28].update(mode=2, attack_group=0)

    def test_charge_pickup_and_actual_receipt_are_separate(self):
        self.ready()
        masks = [self.poll(f) for f in range(12, 23)]
        self.assertEqual([k[1] for k in masks], [pgm.RIGHT]*2 + [0]*2 + [pgm.RIGHT]*4
                         + [pgm.RIGHT | pgm.A]*2 + [0])
        self.assertFalse(any(k[0] for k in masks))
        self.s["drops"] = [self.bottle]
        self.assertEqual(self.poll(23), (0, pgm.A))
        self.assertFalse(self.water.done)
        stack(self.p[2], live_items.WATER)
        self.assertIsNone(self.poll(24))
        self.assertTrue(self.water.done)

    def test_left_charge_and_interrupts(self):
        self.ready()
        self.m[28]["world_x"] = 1774
        self.assertEqual(self.poll(12), (0, pgm.LEFT))
        self.assertIsNone(self.poll(13, {1: pgm.UP}))
        self.assertIsNone(self.water.charge)
        self.assertEqual(self.poll(14), (0, pgm.LEFT))
        self.m[28]["mode"] = 3
        self.assertIsNone(self.poll(15))
        self.assertIsNone(self.water.charge)

    def test_last_moment_lane_change_cancels_attack(self):
        self.ready()
        for f in range(12, 20):
            self.poll(f)
        self.m[28]["world_y"] += 25
        self.assertIsNone(self.poll(20))
        self.assertIsNone(self.water.charge)

    def test_entrance_required_and_bombs_first(self):
        self.s["drops"] = [dict(self.bottle, item_id=live_items.FIRE)]
        self.assertIsNone(self.poll(0))
        self.s["drops"] = []
        self.m[28]["mode"] = 2
        self.assertIsNone(self.poll(1))
        self.m[28]["mode"] = 1
        self.p[2].update(inventory_slot_count=None)
        self.assertIsNone(self.poll(2))
        self.p[2].update(inventory_slot_count=0)
        self.s["camera"] = None
        self.assertIsNone(self.poll(3))

    def test_no_endless_alignment_or_pickup(self):
        self.ready()
        self.assertIsNone(self.poll(490))
        self.assertTrue(self.water.done)
        self.water = live_duo.FirstBottle()
        self.s["drops"] = [self.bottle]
        self.assertEqual(self.poll(20), (0, pgm.A))
        self.assertIsNone(self.poll(170))
        self.assertTrue(self.water.done)

    def test_no_charge_into_hurt_or_missing_partner(self):
        self.ai.decide(10, self.s, self.c, self.m)
        self.m[28].update(mode=2, attack_group=0)
        self.assertEqual(self.ai.decide(11, self.s, self.c, self.m), (0, pgm.RIGHT))
        self.c[36]["hp"] -= 1
        self.ai.decide(12, self.s, self.c, self.m)
        self.assertIsNone(self.ai.water.charge)
        del self.m[37]
        self.ai.decide(13, self.s, self.c, self.m)
        self.assertIsNone(self.ai.water.charge)


class Items(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = pair()
        self.p = self.s["players"]
        self.d = dict(kind="inventory", item_id=live_items.WATER, center_x=414, lane_y=162)
        self.fire = live_items.Powder()
        self.enemy = self.s["enemies"][0]
        self.s.update(section_signal=3, fire_sites=[dict(point="right", position_valid=True,
                      burning=False, center_x=304, lane_y=165)])
        self.s["boss"]["hp_pixels"] = 155
        self.p[2].update(center_x=185)
        self.enemy.update(center_x=320, lane_y=165)

    def test_split_water(self):
        self.assertEqual(set(live_items.allocate(self.p, [self.d], [])), {2})
        stack(self.p[2], live_items.WATER)
        self.assertEqual(set(live_items.allocate(self.p, [self.d], [])), {1})
        stack(self.p[1], live_items.WATER)
        self.assertEqual(live_items.allocate(self.p, [self.d], []), {})

    def test_two_bottles_and_full_bag(self):
        self.assertEqual(len(live_items.allocate(self.p, [self.d, dict(self.d, center_x=240)], [])), 2)
        self.p[2].update(inventory_slot_count=8, item_candidates=[dict(id="0x022B", count=1)]*8)
        self.assertEqual(set(live_items.allocate(self.p, [self.d], [])), {1})
        self.p[1].update(inventory_slot_count=7)
        self.assertEqual(live_items.allocate(self.p, [self.d], []), {})

    def test_weapon_that_reappears_as_inventory_still_needs_the_spare_slot(self):
        drop = dict(self.d, item_id="0x0262")
        p = self.p[1]
        p["inventory_slot_count"] = 0
        self.assertFalse(live_items.allocate(self.p, [drop], []))
        p["weapon_id_hint"] = "0x024C"
        self.assertEqual(live_items.allocate(self.p, [drop], []), {1: drop})
        stack(p, "0x0248")
        self.assertFalse(live_items.allocate(self.p, [drop], []))

    def test_unknown_items_and_initial_weapons_skipped(self):
        for item in [dict(kind="unknown"), dict(item_id="0x0242", kind="weapon"),
                     dict(kind="weapon", item_id=None), dict(kind="spent_seal")]:
            self.assertFalse(live_items.allocate(self.p, [{**self.d, **item}], []))

    def test_wounded_priority(self):
        food = dict(self.d, kind="rice_ball", item_id=None, observed_heal_pixels=16)
        self.p[2]["hp_pixels"] = 12
        self.assertEqual(set(live_items.allocate(self.p, [food], [])), {2})
        for p in self.p.values():
            p["hp_pixels"] = p["hp_width"]
        self.assertFalse(live_items.allocate(self.p, [food], []))

    def fire_key(self, f=100):
        return self.fire.decide(f, self.s, self.p, self.enemy).get(2, 0)

    def test_throw_requires_verified_icon_and_free_site(self):
        stack(self.p[2], live_items.FIRE)
        self.assertEqual(self.fire_key(), pgm.D)
        self.assertNotEqual(self.fire_key(101), pgm.D)
        self.s["fire_sites"][0]["burning"] = True
        self.assertEqual(self.fire_key(190), 0)

    def test_preserve_last_bomb_and_verify_facing(self):
        stack(self.p[2], live_items.FIRE)
        self.s["sprites"][0][5] = 1
        self.assertEqual(self.fire_key(), pgm.RIGHT)
        self.enemy["center_x"] = 80
        self.assertEqual(self.fire_key(), 0)

    def test_never_use_water(self):
        stack(self.p[2], live_items.WATER)
        self.assertFalse(self.fire_key())
        stack(self.p[2], live_items.FIRE)
        self.p[2]["hud_item_count"] = 2
        self.assertEqual(self.fire_key(), pgm.C)
        self.p[2].update(open_panel="items", panel_closed=False,
                         panel_slots=[dict(id=live_items.FIRE, selected=False, direction=6)])
        self.s["pause_combat"] = True
        self.assertEqual(self.fire.panel(101, self.s), (0, 0))
        self.assertEqual(self.fire.panel(113, self.s), (0, pgm.RIGHT))
        self.p[2]["panel_slots"][0]["selected"] = True
        self.assertEqual(self.fire.panel(125, self.s), (0, pgm.C))
        self.assertFalse(self.fire_key(126))

    def test_no_throw_outside_traps(self):
        stack(self.p[2], live_items.FIRE)
        self.s["section_signal"] = 2
        self.assertEqual(self.fire_key(), 0)


class LastFire(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = pair()
        self.s.update(section_signal=3, camera={"x": 0, "y": 27})
        self.s["boss"].update(hp_pixels=111, hp_width=352)
        self.c[28]["hp"] = 111
        self.m[28].update(world_x=338, world_y=192, mode=2, attack_group=0, vertical_offset=0)
        self.m[36].update(world_x=184, world_y=193)
        self.m[37].update(world_x=97, world_y=235)
        self.s["fire_sites"] = [dict(point=name, position_valid=True, burning=name != "lower",
                                     center_x=x, lane_y=y-27)
                                for (x, y), name in live_items.FIRE_POINTS.items()]
        self.p = self.s["players"]
        stack(self.p[2], live_items.FIRE, 2)
        self.enemy = self.s["enemies"][0]
        self.ai = live_items.Powder()

    def fire(self, f=500):
        return self.ai.decide(f, self.s, self.p, self.enemy, self.c, self.m)

    def test_first_thrower_keeps_second_player_low_enough_for_lower_marker(self):
        stack(self.p[1], live_items.FIRE, 2)
        self.m[36].update(world_x=96, world_y=238, vertical_offset=0)
        self.m[37].update(world_x=182, world_y=195, vertical_offset=0)
        self.assertEqual(self.fire(), {1: 0, 2: pgm.DOWN})
        self.m[37]["world_y"] = 223
        self.assertEqual(self.fire(501), {1: pgm.D, 2: 0})

    def test_offscreen_thrower_recenters_before_throwing(self):
        stack(self.p[1], live_items.FIRE, 2)
        self.s["camera"]["y"] = 10
        self.s["fire_sites"][-1]["position_valid"] = False
        self.m[36].update(world_x=96, world_y=234, vertical_offset=0)
        self.m[37].update(world_x=290, world_y=228, vertical_offset=0)
        self.p[1].update(center_x=None, lane_y=None, position_valid=False, lives_with_current=2)
        self.assertEqual(live_duo.Controller().decide(12427, self.s, self.c, self.m),
                         (pgm.UP, pgm.DOWN))
        self.assertEqual(self.ai.recover(self.s, 1, self.m), 0)
        self.ai.lit = {"left", "right", "upper"}
        self.assertEqual(self.ai.recover(self.s, 1, self.m), pgm.UP)
        for invalid in ({"world_y": 233}, {"mode": 8}, {"vertical_offset": -1}, {"world_y": None}):
            motion = {**self.m, 36: {**self.m[36], **invalid}}
            self.assertEqual(self.ai.recover(self.s, 1, motion), 0)
        for invalid in ({"prompt": "surrender"}, {"camera": None}, {"pause_combat": True},
                        {"position_suspended": True}, {"chapter": 2}):
            self.assertEqual(self.ai.recover({**self.s, **invalid}, 1, self.m), 0)
        self.p[1]["lives_with_current"] = 0
        self.assertEqual(self.ai.recover(self.s, 1, self.m), 0)

    def test_strict_half_of_this_bar_even_with_spares(self):
        for width in (352, 528):
            for hp in (width//2 + 1, width//2, width//2 - 1):
                with self.subTest(width=width, hp=hp):
                    self.ai = live_items.Powder()
                    self.s["boss"].update(hp_width=width, hp_pixels=hp)
                    self.c[28]["hp"] = hp
                    self.assertEqual(self.fire().get(2) == pgm.D, hp < width//2)

    def test_both_hp_readings_must_pass(self):
        for bar, body in [(None, 100), (100, None), (0, 100), (100, 0), (176, 120), (123, 176)]:
            self.s["boss"]["hp_pixels"] = bar
            self.c[28]["hp"] = body
            self.assertFalse(self.fire())
        self.s["boss"].update(hp_width=None, hp_pixels=100)
        self.c[28]["hp"] = 100
        self.assertFalse(self.fire())
        self.s["boss"].update(hp_width=352)
        self.c[28]["role"] = 30
        self.assertFalse(self.fire())

    def test_two_votes_activate_rematch_only_for_first_boss(self):
        ai = live_duo.Controller()
        self.s.update(prompt="surrender", choice_marks={"B": 1})
        ai.decide(1, self.s, self.c, self.m)
        self.assertFalse(ai.rematch)
        self.s["choice_marks"] = {"B": 2}
        ai.decide(2, self.s, self.c, self.m)
        self.assertTrue(ai.rematch)
        self.s.update(section_signal=4, prompt=None)
        ai.decide(3, self.s, self.c, self.m)
        self.assertTrue(ai.rematch)
        self.s.update(chapter=2, chapter_signal=2, section_signal=0, boss=None)
        ai.decide(4, self.s, self.c, {})
        self.assertFalse(ai.rematch)

    def test_wait_for_return_and_stop_during_flight(self):
        self.m[28].update(world_x=516, world_y=208)
        self.assertEqual(self.fire(), {1: 0, 2: 0})
        self.m[28].update(world_x=338, vertical_offset=-12)
        self.assertEqual(self.fire(501), {1: 0, 2: 0})
        self.m[28].update(vertical_offset=0, mode=3)
        self.assertEqual(self.fire(502), {1: 0, 2: 0})
        self.m[28].update(mode=2)
        self.assertEqual(self.fire(503), {1: 0, 2: pgm.D})
        self.assertEqual(self.fire(504), {1: 0, 2: 0})
        self.s["fire_sites"][-1]["burning"] = True
        self.assertEqual(self.fire(536), {1: 0, 2: 0})
        self.assertEqual(self.fire(746), {})

    def test_avoid_blind_fire_when_a_marker_or_motion_disappears(self):
        self.s["fire_sites"][0]["position_valid"] = False
        self.assertEqual(self.fire(), {1: 0, 2: 0})
        self.s["fire_sites"].pop(0)
        self.assertEqual(self.fire(501), {1: 0, 2: 0})
        self.m.pop(36)
        self.assertEqual(self.fire(502), {1: 0, 2: 0})
        self.assertFalse(self.fire(1100))

    def test_item_change_rechecks_before_throwing(self):
        self.m[28].update(world_x=450)
        self.fire()
        self.m[28].update(world_x=342)
        self.p[2].update(hud_item_id=live_items.WATER)
        self.assertEqual(self.fire(501), {1: 0, 2: pgm.C})
        self.assertNotIn(pgm.D, self.fire(502).values())

    def test_two_ready_players_may_not_light_both_remaining_sites(self):
        stack(self.p[1], live_items.FIRE, 2)
        self.s["boss"]["hp_pixels"] = self.c[28]["hp"] = 180
        for obj in self.s["fire_sites"]:
            obj["burning"] = obj["point"] in ("left", "right")
        self.p[1].update(center_x=89, lane_y=133)
        self.p[2].update(center_x=89, lane_y=213)
        self.assertEqual(list(self.fire().values()).count(pgm.D), 1)
        self.assertNotIn(pgm.D, self.fire(501).values())

    def test_seal_and_nearby_rice_ball(self):
        self.s.update(boss=None, section_signal=4, enemies=[], fire_sites=[])
        seal = dict(item_id=live_items.XIAHOU_SEAL, kind="inventory", center_x=306, lane_y=165)
        food = dict(item_id=None, kind="rice_ball", observed_heal_pixels=16, center_x=307, lane_y=165)
        self.s["drops"] = [food, seal]
        self.assertIs(live_items.allocate(self.p, self.s["drops"], [])[1], seal)
        ai = live_duo.Controller()
        self.assertEqual(ai.decide(4, self.s, self.c, {})[1], 0)
        self.s["drops"] = [food]
        self.p[2]["hp_pixels"] = 9
        self.assertEqual(ai.decide(5, self.s, self.c, {})[1], pgm.A)


class Relay(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = pair()
        self.relay = live_combo.Relay()
        self.p, self.e = self.s["players"], self.s["enemies"][0]
        self.e.update(center_x=204, lane_y=163, xywh=[168, 70, 72, 90])
        for i in (1, 2):
            self.p[i].update(center_x=158 if i == 1 else 105, gauge_full=1)
        self.s["boss"]["name"] = "孙权"

    def poll(self, f):
        return self.relay.poll(f, self.s, self.p, self.e, True, self.c, self.m)

    def test_reject_unknown_immune_and_halberd(self):
        for name in ("夏侯惇", "真吕布", "左慈", "大象", "司马懿", "未确认"):
            self.s["boss"]["name"] = name
            self.assertIsNone(self.poll(2))
        self.s["boss"]["name"] = "孙权"
        self.p[2]["weapon_id_hint"] = "0x025C"
        self.assertIsNone(self.poll(4))

    def test_cao_ren_falls_from_above_and_overlaps_spear(self):
        self.s["boss"]["name"] = "曹仁"
        self.c[28].update(role=26, hp=528)
        for i in (1, 2):
            self.p[i].update(center_x=207, gauge_full=4)
        self.assertEqual(self.poll(0), (pgm.UP, 0))
        self.assertEqual(self.poll(4), (pgm.DOWN | pgm.B, 0))
        self.p[1]["gauge_full"] = 3
        self.s["effects"]["bagua"] = True
        self.e.update(shape=0x253D2C, xywh=[110, 60, 120, 64])
        self.assertEqual(self.poll(45), (0, 0))
        self.e.update(shape=0x2543AA, xywh=[110, -21, 120, 64])
        self.assertEqual(self.poll(100), (0, 0))
        self.e["xywh"][1] = 90
        self.assertEqual(self.poll(120), (0, pgm.RIGHT | pgm.A))
        self.c[28]["hp"] -= 8
        self.assertEqual(self.poll(127), (0, 0))
        self.assertEqual(self.relay.hit, 127)

    def test_each_seat_keeps_a_bar_before_timed_fight(self):
        self.s["boss"]["name"] = "牛金"
        for i in (1, 2):
            self.p[i]["gauge_full"], self.p[3-i]["gauge_full"] = 1, 2
            self.assertIsNone(self.poll(1))
        self.p[2]["gauge_full"] = 2
        self.assertEqual(self.poll(2), (pgm.UP, 0))
        self.p[2]["gauge_full"] = 1
        self.assertIsNone(self.poll(6))

    def test_final_fight_rechecks_ally_before_phoenix(self):
        self.rebound()
        self.p[2]["gauge_full"] = None
        self.assertIsNone(self.poll(172))
        self.assertIsNone(self.relay.stage)

    def test_no_resource_or_bad_line(self):
        self.p[1]["gauge_full"] = 0
        self.assertIsNone(self.poll(1))
        self.p[1]["gauge_full"] = 1
        self.p[2]["lane_y"] += 40
        self.assertIsNone(self.poll(10))

    def lifted(self):
        self.assertEqual(self.poll(0), (pgm.UP, 0))
        self.assertEqual(self.poll(4), (pgm.DOWN | pgm.B, 0))
        self.assertEqual(self.poll(20), (0, 0))
        self.s["effects"]["bagua"] = {"stone_ticks": 90}
        self.assertEqual(self.poll(55), (0, 0))
        self.e["xywh"][1] = 41
        for f in range(110, 114):
            self.assertEqual(self.poll(f), (0, pgm.RIGHT | pgm.A))
        self.assertEqual(self.poll(122), (0, 0))

    def rebound(self):
        self.lifted()
        self.c[28]["hp"] -= 8
        self.e["center_x"] += 15
        self.assertEqual(self.poll(125), (0, 0))
        self.e["xywh"][1] = 70
        self.assertEqual(self.poll(162), (0, 0))
        self.e["xywh"][1] = 55
        self.assertEqual(self.poll(168), (0, pgm.DOWN))

    def launch(self):
        self.rebound()
        self.assertEqual(self.poll(172), (0, pgm.UP | pgm.B))
        self.c[28]["hp"] -= 66

    def test_no_effect_or_no_hit(self):
        self.poll(0)
        self.assertIsNone(self.poll(85))
        self.relay = live_combo.Relay()
        self.lifted()
        self.e["center_x"] += 15
        self.assertIsNone(self.poll(136))
        self.assertIsNone(self.relay.stage)

    def test_same_living_slot_can_finish_short_command_during_flicker(self):
        self.rebound()
        self.s["boss"]["slot"] = None
        self.e = None
        self.assertEqual(self.poll(172), (0, pgm.UP | pgm.B))
        self.c[28]["role"] = 31
        self.assertIsNone(self.poll(173))

    def test_stop_if_launched_off_screen(self):
        self.lifted()
        self.c[28]["hp"] -= 8
        self.e["center_x"] = 442
        self.assertIsNone(self.poll(126))

    def test_no_projectile_when_another_enemy_is_hit(self):
        self.lifted()
        self.c[29] = dict(hp=5, role=50)
        self.e["center_x"] += 30
        self.s["hit_labels"] = [dict(value=5)]
        self.assertIsNone(self.poll(142))

    def test_cao_ren_low_hp_reserve_and_paid_miss(self):
        self.s["boss"]["name"] = "曹仁"
        self.c[28].update(role=26, hp=30)
        self.p[1]["gauge_full"], self.p[2]["gauge_full"] = 3, 2
        self.assertIsNone(self.poll(0))
        self.c[28]["hp"] = 240
        self.p[1]["gauge_full"] = 2
        self.assertIsNone(self.poll(0))
        self.p[1]["gauge_full"] = 3
        self.assertEqual(self.poll(0), (pgm.UP, 0))
        self.assertEqual(self.poll(4), (pgm.DOWN | pgm.B, 0))
        self.p[1]["gauge_full"] = 2
        self.s["effects"]["bagua"] = {"stone_ticks": 90}
        self.assertEqual(self.poll(12), (0, 0))
        self.e["xywh"][1] = 41
        self.assertEqual(self.poll(30), (0, pgm.RIGHT | pgm.A))
        self.assertIsNone(self.poll(58))
        self.s["effects"].clear()
        self.p[1]["gauge_full"] = 4
        self.assertIsNone(self.poll(800))

    def test_cao_ren_one_paid_setup_even_if_chase_connects(self):
        self.s["boss"]["name"] = "曹仁"
        self.c[28].update(role=26, hp=528)
        self.p[1]["gauge_full"] = self.p[2]["gauge_full"] = 4
        self.assertEqual(self.poll(0), (pgm.UP, 0))
        self.assertEqual(self.poll(4), (pgm.DOWN | pgm.B, 0))
        self.p[1]["gauge_full"] -= 1
        self.s["effects"]["bagua"] = True
        self.assertEqual(self.poll(15), (0, 0))
        self.relay.connected = True
        self.relay.cancel()
        self.s["effects"].clear()
        self.assertIsNone(self.poll(800))
        self.s["boss"]["name"] = "牛金"
        self.assertEqual(self.poll(805), (pgm.UP, 0))

    def test_help_during_hits(self):
        self.launch()
        self.p[1]["weapon_id_hint"] = "0x024D"
        self.assertEqual(self.poll(186), (0, 0))
        self.s["hit_labels"] = [dict(value=2)]
        self.assertEqual(self.poll(187), (pgm.RIGHT | pgm.A, 0))
        self.p[1]["weapon_id_hint"] = "0x0261"
        self.assertEqual(self.poll(200), (pgm.RIGHT | pgm.A, 0))

    def test_fire_fan_uses_directional_attack(self):
        self.launch()
        self.p[1]["weapon_id_hint"] = "0x0262"
        self.s["hit_labels"] = [dict(value=3)]
        self.assertEqual(self.poll(186), (0, 0))
        self.assertEqual(self.poll(190), (pgm.DOWN, 0))
        self.assertEqual(self.poll(194), (pgm.DOWN | pgm.RIGHT, 0))
        self.assertEqual(self.poll(198), (pgm.RIGHT | pgm.A, 0))


if __name__ == "__main__":
    unittest.main()
