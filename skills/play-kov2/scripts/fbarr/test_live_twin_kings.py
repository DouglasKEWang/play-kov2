"""Exercise the decisions for the two rulers and paired item wheels."""
import unittest

if __package__:
    from .live_twin_kings import CAO_REN_SEAL, DRAGON, TIGER, WATER, XIAHOU_SEAL, TwinKings
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .test_live_tactics import body, pack
    from .test_live_tomb_pair import prepare
else:
    from live_twin_kings import CAO_REN_SEAL, DRAGON, TIGER, WATER, XIAHOU_SEAL, TwinKings
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from test_live_tactics import body, pack
    from test_live_tomb_pair import prepare


def entry():
    s, c, m = prepare()
    s.update(phase_byte=8, section_signal=7, boss=None, enemies=[], effects={})
    first, second = s["players"][1], s["players"][2]
    first.update(weapon_id_hint="0x024D", gauge_full=0)
    pack(first, (TIGER, 1), (XIAHOU_SEAL, 1))
    pack(second, (DRAGON, 1), (WATER, 1), (CAO_REN_SEAL, 2))
    m[28] = body(1950, 220, 2, -120)
    c[29] = dict(role=9, form=9, hp=704)
    c[30] = dict(role=22, form=22, hp=704)
    m.update({29: body(1694, 180), 30: body(1714, 220), 36: body(1391, 168), 37: body(1392, 182)})
    return s, c, m


class KingsTests(unittest.TestCase):
    def setUp(self):
        self.state = entry()
        self.s, self.c, self.m = self.state
        self.a, self.b = self.s["players"][1], self.s["players"][2]
        self.ctrl = TwinKings()

    def tick(self, f):
        result = self.ctrl.poll(f, *self.state)
        return result[1:] if result else None

    def start(self, first=0):
        for i in range(2):
            self.m[29]["world_x"] = 1694 - 5*i
            self.assertEqual(self.tick(first+i), (0, 0))
        self.m[29]["world_x"] = 1684
        return self.tick(first+2)

    def charged(self):
        self.assertEqual(self.start(), (D, D))
        pack(self.a, (XIAHOU_SEAL, 1))
        pack(self.b, (WATER, 1), (CAO_REN_SEAL, 2))
        self.a["gauge_full"] = self.b["gauge_full"] = 5
        self.s["effects"] = dict(artifact_counters={DRAGON: 24})
        self.tick(3)
        self.assertTrue(self.ctrl.charged)

    def reversed_formation(self):
        self.a["center_x"] = 350
        pack(self.a, (DRAGON, 1), (XIAHOU_SEAL, 3))
        pack(self.b, (TIGER, 1), (WATER, 1))
        self.m[36] = body(1464, 168)
        self.m[37] = body(1486, 180)
        self.c[34] = dict(form=56, role=56, hp=61)
        self.m[34] = body(1188, 184)
        self.assertIsNone(self.tick(0))
        self.a["center_x"] = 360

    def test_swapped_artifacts_require_two_debits_and_release_on_bridge_motion(self):
        self.reversed_formation()
        self.assertEqual(self.tick(1), (D, D))
        self.a["gauge_full"] = self.b["gauge_full"] = 5
        self.s["effects"] = dict(artifact_counters={DRAGON: 24})
        pack(self.a, (XIAHOU_SEAL, 3))
        self.tick(2)
        self.assertFalse(self.ctrl.charged)
        pack(self.b, (WATER, 1))
        self.tick(3)
        self.assertTrue(self.ctrl.charged)
        self.m[34] = body(1192, 184)
        self.assertIsNone(self.tick(4))

    def test_visible_bridge_soldier_must_never_be_ignored(self):
        self.reversed_formation()
        self.s["enemies"] = [dict(slot=7)]
        self.assertIsNone(self.tick(1))

    def test_swapped_approach_uses_world_motion_then_dragon_before_tiger(self):
        self.reversed_formation()
        self.s["section_signal"] = 8
        self.a.update(weapon_id_hint="0x0262", center_x=295)
        self.m[36], self.m[37] = body(1407, 168), body(1441, 180)
        pack(self.a, (XIAHOU_SEAL, 3), (DRAGON, 1))
        for i in range(1, 6):
            self.s["camera"]["x"] += 1
            self.assertIsNone(self.tick(i))
        self.m[29]["world_x"] = 1689
        self.assertIsNone(self.tick(6))
        self.m[29]["world_x"] = 1684
        self.assertEqual(self.tick(7), (C, 0))
        self.a.update(open_panel="items", panel_closed=False,
                      panel_slots=[dict(id=DRAGON, count=1, direction="6", selected=False)])
        self.assertEqual(self.tick(8), (RIGHT, 0))
        self.a.update(open_panel=None, panel_closed=True)
        pack(self.a, (XIAHOU_SEAL, 3), (DRAGON, 1), selected=2)
        for frame in range(9, 17):
            self.assertEqual(self.tick(frame), (0, 0))
        self.assertEqual(self.tick(17), (D, D))
        self.assertEqual(self.tick(18), (0, 0))
        self.assertFalse(self.ctrl.charged)

    def test_opening_accepts_chifeng_but_releases_on_weapon_change(self):
        self.a["weapon_id_hint"] = "0x0262"
        self.assertEqual(self.start(), (D, D))
        self.a["weapon_id_hint"] = "0x024D"
        self.assertIsNone(self.tick(3))
        self.assertFalse(self.ctrl.team)

    def test_last_cao_counter_depends_on_recruit_and_each_range(self):
        self.charged()
        self.ctrl.team[0].tried.add(XIAHOU_SEAL)
        self.c[36]["role"] = 29
        self.c[29]["hp"] = 0
        self.c[30]["hp"] = 9
        self.a["gauge_full"] = self.b["gauge_full"] = 0
        pack(self.b, (CAO_REN_SEAL, 2))
        for frame in range(4, 18):
            self.tick(frame)
        self.m[30] = body(1600, 222, 3)
        self.m[36], self.m[37] = body(1444, 210), body(1434, 213)
        self.assertEqual(self.tick(18), (RIGHT | DOWN, RIGHT | DOWN))
        self.assertFalse(any(player.move for player in self.ctrl.team))
        self.m[30]["world_x"] -= 1
        self.assertEqual(self.tick(19), (DOWN, DOWN))
        self.assertEqual([player.move[1] for player in self.ctrl.team], ["28B", "28A"])
        self.c[30]["hp"] = 0
        self.assertIsNone(self.tick(20))

    def test_one_dark_hud_frame_drops_the_move_but_keeps_the_confirmed_pair(self):
        self.charged()
        self.ctrl.team[0].move = (3, "46B", RIGHT, 29, 5)
        gap = dict(self.s, players={}, pause_combat=True, section_signal=None, chapter=None)
        self.ctrl.quiet_frame(4, gap, self.c)
        self.assertIsNone(self.ctrl.team[0].move)
        self.assertEqual(self.ctrl.last, 4)
        self.assertIsNotNone(self.tick(5))
        self.ctrl.quiet_frame(6, gap, self.c)
        self.ctrl.quiet_frame(7, gap, self.c)
        self.assertIsNone(self.tick(8))
        self.assertFalse(self.ctrl.team)

    def test_blackout_is_not_a_free_pass_across_transitions_or_changed_boss(self):
        self.charged()
        gap = dict(self.s, players={}, pause_combat=True, section_signal=None, chapter=None)
        self.ctrl.quiet_frame(4, dict(gap, transition="scoreboard"), self.c)
        self.assertEqual(self.ctrl.last, 3)
        self.c[30]["hp"] = 0
        self.ctrl.quiet_frame(4, gap, self.c)
        self.assertEqual(self.ctrl.last, 3)

    def test_wait_for_actual_approach_not_camera_movement(self):
        for i in range(120):
            self.s["camera"]["x"] = 1450 - 3*i
            self.assertEqual(self.tick(i), (0, 0))
        self.assertEqual(self.start(120), (D, D))
        self.assertEqual(self.tick(123), (0, 0))
        self.assertFalse(self.ctrl.charged)

    def test_nonmatching_inventory_or_scene_is_left_to_the_default_controller(self):
        for data, key, value in (
                (self.s, "chapter", 5), (self.s, "phase_byte", 2), (self.s, "prompt", "route"),
                (self.s, "section_signal", 6), (self.s, "transition", True),
                (self.a, "gauge_full", 3), (self.b, "open_panel", "items"),
                (self.b, "inventory_slot_count", 7), (self.a, "weapon_id_hint", "0x024C"),
                (self.c[29], "hp", 703), (self.c[30], "role", 46), (self.c[36], "hp", 0),
                (self.m[30], "mode", 12), (self.m[29], "world_x", None)):
            old = data[key]
            data[key] = value
            self.assertIsNone(TwinKings().poll(2, *self.state), key)
            data[key] = old
        self.c[38] = {"hp": 30}
        self.assertIsNone(self.tick(30))

    def test_full_hp_during_unplayable_entrance_does_not_start_the_timer(self):
        for i in range(200):
            self.m[29] = body(1680, 182, 12, -36)
            self.assertIsNone(self.tick(i))
        self.assertIsNone(self.ctrl.first)
        self.m[29] = body(1694, 180)
        self.assertEqual(self.start(200), (D, D))

    def test_interrupted_approach_has_to_be_verified_again(self):
        self.assertEqual(self.tick(1), (0, 0))
        self.m[29]["world_x"] -= 6
        self.assertEqual(self.tick(2), (0, 0))
        self.m[29]["world_x"] -= 6
        self.assertEqual(self.tick(4), (0, 0))
        self.assertEqual(self.tick(5), (0, 0))

    def test_obscured_wheel_cannot_use_an_unverified_replacement_item(self):
        pack(self.a, (XIAHOU_SEAL, 1), (TIGER, 1))
        pack(self.b, (CAO_REN_SEAL, 2), (DRAGON, 1), (WATER, 1))
        self.assertEqual(self.start(), (C, C))
        self.s["pause_combat"] = True
        for p, code in ((self.a, TIGER), (self.b, DRAGON)):
            p.update(open_panel="items", panel_closed=False, hud_item_id=code, hud_item_count=1,
                     selected_slot=2, panel_slots=[])
        for f in range(3, 16):
            self.assertEqual(self.tick(f), (0, 0))
        self.assertEqual(self.tick(16), (C, C))
        self.s["pause_combat"] = False
        for p in (self.a, self.b):
            p.update(open_panel=None, panel_closed=True)
        self.b["selected_slot"] = 1
        self.assertEqual([self.tick(i) for i in range(17, 27)], [(0, 0)] * 10)
        self.assertEqual(self.tick(27), (D, 0))
        self.assertEqual(self.tick(28), (0, 0))

    def test_one_debit_is_insufficient_and_water_cannot_be_spent_early(self):
        self.assertEqual(self.start(), (D, D))
        pack(self.b, (WATER, 1), (CAO_REN_SEAL, 2))
        self.s["effects"] = dict(artifact_counters={DRAGON: 24})
        self.b["gauge_full"] = 5
        self.tick(3)
        self.b["gauge_full"] = 0
        for f in range(4, 40):
            self.assertNotIn(D, self.tick(f))
        self.assertFalse(self.ctrl.charged)
        self.assertNotIn(WATER, self.ctrl.team[1].tried)

    def test_release_on_a_lost_life_wrong_form_or_extra_fighter(self):
        for code in ("dead", "replaced", "extra", "form", "gear", "slot"):
            with self.subTest(code=code):
                s, c, m = entry()
                agent = TwinKings()
                for j in range(3):
                    m[29]["world_x"] -= 4
                    agent.poll(j, s, c, m)
                if code == "dead":
                    c[36]["hp"] = 0
                elif code == "replaced":
                    c[30]["role"] = 46
                elif code == "extra":
                    c[31] = dict(role=67, hp=10)
                elif code == "form":
                    c[37]["role"] = 26
                elif code == "gear":
                    s["players"][2]["weapon_id_hint"] = "0x0242"
                else:
                    del m[30]
                self.assertIsNone(agent.poll(3, s, c, m))

    def test_dead_sun_quan_wait_out_the_pause_and_verify_water(self):
        self.charged()
        self.c[29]["hp"] = 0
        self.s.update(position_suspended=True, pause_combat=True, section_signal=8, effects={})
        self.a["gauge_full"] = self.b["gauge_full"] = 0
        for frame in range(4, 191):
            self.assertEqual(self.tick(frame), (0, 0))
        self.s.update(position_suspended=False, pause_combat=False)
        self.assertEqual(self.tick(191)[1], 0)
        self.assertEqual(self.tick(192)[1], D)
        self.assertEqual(self.tick(193)[1], 0)
        self.assertFalse(self.ctrl.drunk)
        self.b["gauge_full"] = 5
        pack(self.b, (CAO_REN_SEAL, 2))
        self.tick(194)
        self.assertTrue(self.ctrl.drunk)
        self.c[30]["hp"] = 0
        self.assertIsNone(self.tick(195))

    def returned_pair(self, *, observed=True):
        self.charged()
        self.s.update(effects={})
        self.a["gauge_full"] = self.b["gauge_full"] = 0
        pack(self.a, (XIAHOU_SEAL, 0))
        pack(self.b, (CAO_REN_SEAL, 1))
        self.ctrl.cover = self.ctrl.drunk = True
        self.ctrl.team[0].tried.add(XIAHOU_SEAL)
        self.ctrl.team[1].tried.update((WATER, CAO_REN_SEAL))
        self.c[29]["hp"] = 0
        self.c[30]["hp"] = 110
        self.c[36].update(role=29, hp=39)
        self.c[37].update(role=26 if observed else 13, hp=63)
        self.tick(4)
        self.c[36]["role"], self.c[37]["role"] = 5, 13
        self.m[36], self.m[37], self.m[30] = body(1300, 240), body(1302, 240), body(1600, 247, 3)
        self.assertFalse(self.ctrl.back)
        for i in range(5, 19):
            self.tick(i)
        self.m[30]["world_x"] = 1460

    def test_each_hero_has_own_range_health_and_escape_cooldown(self):
        self.returned_pair()
        self.assertTrue(self.ctrl.back)
        self.assertEqual(self.tick(19), (RIGHT, A | B))
        self.m[36]["world_x"] += 3
        self.c[36]["hp"] = 8
        self.assertNotIn(A | B, self.tick(20))
        self.assertIsNone(self.ctrl.team[0].escape)
        self.c[36]["hp"] = 9
        self.assertIsNotNone(self.ctrl.team[0].move)
        self.assertNotIn(A | B, self.tick(21))
        responses = [self.tick(i) for i in range(22, 120)]
        self.assertEqual(sum(a == A | B for a, _ in responses), 1)
        self.assertFalse(any(b == A | B for _, b in responses))
        self.assertEqual(self.tick(120)[1], A | B)
        self.assertFalse(self.ctrl.team[1].second)

    def test_threat_must_be_on_line_and_spearman_free(self):
        self.returned_pair()
        self.m[30]["world_y"] = 258
        self.assertNotIn(A | B, self.tick(19))
        self.m[30]["world_y"] = 247
        self.m[37]["mode"] = 8
        self.assertNotIn(A | B, self.tick(20))
        self.m[37]["mode"] = 2
        self.m[30]["mode"] = 2
        self.assertNotIn(A | B, self.tick(21))
        self.m[36]["world_x"] += 4
        self.m[30]["mode"] = 3
        self.assertEqual(self.tick(22), (A | B, A | B))

    def test_menu_attempt_is_not_proof_of_a_recruit_returning(self):
        self.returned_pair(observed=False)
        self.assertNotIn(A | B, self.tick(19))
        self.assertFalse(self.ctrl.back)

    def test_another_call_remains_available_if_zhao_cannot_pay_for_escape(self):
        self.returned_pair()
        self.c[37]["hp"] = 8
        self.assertEqual(self.tick(19)[1], 0)
        self.assertTrue(self.ctrl.team[1].second)
        self.assertEqual(self.tick(20)[1], D)

    def split(self):
        self.charged()
        self.s["effects"] = {}
        self.a["gauge_full"] = self.b["gauge_full"] = 0
        self.m[29] = body(1300, 196, 8)
        self.m[30] = body(1860, 240, 3)
        self.m[36], self.m[37] = body(1580, 190), body(1860, 240, 6, -70)
        for i in range(4, 18):
            self.tick(i)

    def test_split_heroes_cover_landing_then_refill_after_escape(self):
        self.split()
        self.tick(18)
        self.assertFalse(self.ctrl.cover)
        self.m[36]["world_x"] = 1560
        self.tick(19)
        self.assertTrue(self.ctrl.cover)
        self.assertIn(XIAHOU_SEAL, self.ctrl.team[0].tried)
        self.m[37] = body(1830, 240)
        self.assertEqual(self.tick(20)[1], A | B)
        self.assertNotIn(WATER, self.ctrl.team[1].tried)
        self.m[37]["mode"] = 3
        self.assertEqual(self.tick(21)[1], 0)
        self.m[37]["mode"] = 2
        self.assertEqual(self.tick(22)[1], 0)
        self.assertIn(WATER, self.ctrl.team[1].tried)

    def test_spearman_never_spends_the_last_eight_hp_before_refilling(self):
        self.split()
        self.m[37] = body(1830, 240)
        self.c[37]["hp"] = 8
        self.assertEqual(self.tick(18)[1], 0)
        self.assertIn(WATER, self.ctrl.team[1].tried)

    def test_low_edge_cover_as_zhao_begins_refilling(self):
        self.charged()
        self.s["effects"] = {}
        self.a["gauge_full"] = self.b["gauge_full"] = 0
        self.m[30] = body(1400, 223)
        self.m[36], self.m[37] = body(1380, 205), body(1382, 215)
        for frame in range(4, 20):
            self.tick(frame)
        self.assertTrue(self.ctrl.cover)
        self.assertIn(XIAHOU_SEAL, self.ctrl.team[0].tried)
        self.assertIn(WATER, self.ctrl.team[1].tried)

    def test_sun_and_cao_have_to_be_on_opposite_sides_for_the_turn(self):
        self.charged()
        self.m[37] = body(1688, 208)
        self.m[29] = body(1607, 172)
        self.m[30] = body(1610, 218)
        self.tick(4)
        self.assertFalse(self.ctrl.turn)
        self.m[30] = body(1817, 218)
        self.tick(5)
        self.assertTrue(self.ctrl.turn)
