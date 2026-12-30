"""Offline checks for one or both players approaching the Red Cliffs fleet."""
import unittest

if __package__:
    from .live_duo import Controller, board_crew, election, ship_choice
    from .live_sweep import RidingWave, SpearSweep
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .solo_campaign import board
    from .test_live_tactics import body, pack, scene, throw
else:
    from live_duo import Controller, board_crew, election, ship_choice
    from live_sweep import RidingWave, SpearSweep
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from solo_campaign import board
    from test_live_tactics import body, pack, scene, throw


def road():
    s, c, m = scene(seat=2)
    s.update(chapter=4, chapter_signal=4, phase_byte=0, section_signal=0)
    p = s["players"][2]
    p.update(weapon_id_hint="0x0243", gauge_full=0)
    pack(p, (throw.WATER, 1))
    c[37]["hp"] = 50
    c[28] = dict(role=52, form=52, hp=90)
    c[29] = c[28].copy()
    m[28], m[29] = body(388, 190), body(422, 194)
    s["enemies"].append(dict(s["enemies"][0], slot=2))
    return s, c, m


class EmptyGauge(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = road()
        self.p = self.s["players"][2]
        pack(self.p, (throw.GOLD, 2))
        self.m[37] = body(320, 173)
        self.m[28], self.m[29] = body(371, 180, 3), body(100, 162, 3)
        self.wave = RidingWave()

    def attempt(self):
        return self.wave.break_pincer(self.s, self.c, self.m)

    def defense(self, blocking=False):
        return self.wave.road_defense(self.s, self.c, self.m, blocking=blocking, free=True)

    def test_charging_rider_block_has_priority_over_a_new_burst(self):
        self.assertIsNone(self.defense(blocking=True))
        self.assertFalse(getattr(self.wave, "road_escape", False))
        self.assertEqual(self.defense()[0], A | B)
        self.assertIsNone(self.defense())

    def test_dodge_the_rear_rider_before_committing_the_spear(self):
        self.c[37]["hp"] = 36
        self.c[28]["hp"] = 0
        self.m[29] = body(88, 169, 3)
        self.s["enemies"] = [dict(slot=2, sprite_index=1, shape=0x4952DF)]
        self.s["sprites"][1][5] = 0
        self.assertIsNone(self.defense())
        self.wave.road_escape = True
        self.assertEqual(self.defense()[0], DOWN)
        self.m[29]["world_y"] = 180
        self.assertEqual(self.defense()[0], UP)
        self.s["sprites"][0][5] = 1
        self.assertIsNone(self.defense())
        self.s["sprites"][1][5] = 1
        self.m[29]["world_x"] = 579
        self.assertEqual(self.defense()[0], UP)
        for obj, key, blocked in ((self.s, "chapter", 3), (self.s, "section_signal", 1),
                                  (self.s, "phase_byte", 1), (self.s, "transition", True),
                                  (self.s["enemies"][0], "shape", 0x48DB09),
                                  (self.p, "panel_closed", False), (self.p, "gauge_full", 1),
                                  (self.c[37], "hp", 47), (self.m[37], "mode", 6),
                                  (self.m[29], "world_x", 635), (self.m[29], "world_y", 206),
                                  (self.m[29], "mode", 2), (self.m[29], "vertical_offset", -3)):
            old = obj.get(key)
            obj[key] = blocked
            self.assertIsNone(self.defense(), key)
            obj[key] = old
        pack(self.p, (throw.WATER, 1))
        self.assertIsNone(self.defense())

    def test_two_sides_before_an_escape_do_not_require_both_to_attack(self):
        self.c[37]["hp"] = 47
        self.m[37] = body(290, 158)
        self.m[28], self.m[29] = body(322, 154, 2), body(22, 158, 3)
        self.s["enemies"] = [dict(slot=2, sprite_index=1, shape=0x4952DF)]
        self.s["sprites"][1][5] = 0
        self.assertEqual(self.defense()[0], DOWN)
        self.assertFalse(getattr(self.wave, "road_escape", False))
        self.assertIsNone(self.defense(blocking=True))
        for obj, key, blocked in ((self.c[28], "hp", 0), (self.c[28], "role", 63),
                                  (self.m[28], "world_x", 240), (self.m[28], "world_y", 198),
                                  (self.m[28], "world_x", 426), (self.m[28], "mode", 8),
                                  (self.m[28], "vertical_offset", -7),
                                  (self.m[29], "world_y", 190), (self.m[29], "mode", 2),
                                  (self.s["enemies"][0], "shape", 0x48DB09),
                                  (self.p, "gauge_full", 1), (self.p, "open_panel", True)):
            old = obj.get(key)
            obj[key] = blocked
            self.assertIsNone(self.defense(), key)
            obj[key] = old
        self.m[37]["world_y"] = 182
        self.assertIsNone(self.defense())
        self.m[37] = body(290, 176)
        self.m[28], self.m[29] = body(251, 181, 2), body(500, 178, 3)
        for i in (0, 1):
            self.s["sprites"][i][5] = 1
        self.assertEqual(self.defense()[0], UP)
        pack(self.p, (throw.WATER, 1))
        self.assertIsNone(self.defense())

    def test_ground_charge_and_leaping_cut_are_different(self):
        self.c[37]["hp"] = 36
        self.c[28]["hp"] = 0
        self.c[29].update(role=63, form=63)
        self.m[29] = body(190, 176, 3)
        self.s["enemies"] = [dict(slot=2, sprite_index=1, shape=0x509784)]
        self.s["sprites"][1][5] = 0
        self.assertIsNone(self.defense())
        self.wave.road_escape = True
        self.assertEqual(self.defense()[0], LEFT | C)
        self.m[29]["vertical_offset"] = -47
        self.assertIsNone(self.defense())
        self.s["section_signal"] = 1
        self.s["enemies"][0]["shape"] = 0x508D5E
        self.p["gauge_full"] = 1
        self.assertEqual(self.defense()[0], UP)
        self.assertIsNone(self.wave.road_defense(self.s, self.c, self.m, blocking=False, free=False))
        self.m[29]["world_y"] = 203
        self.assertIsNone(self.defense())

    def test_one_burst_for_opposite_charges(self):
        self.assertTrue(self.attempt())
        self.assertFalse(self.attempt())

    def test_water_space_team_and_timing(self):
        for obj, k, blocked in ((self.p, "gauge_full", 1), (self.p, "lives_with_current", 2),
                                (self.c[37], "hp", 24), (self.c[37], "form", 17),
                                (self.m[37], "mode", 8), (self.m[37], "vertical_offset", -3),
                                (self.m[29], "world_y", 134), (self.m[29], "world_x", 402),
                                (self.m[28], "world_x", 440), (self.m[28], "mode", 2),
                                (self.s, "phase_byte", 1), (self.s, "transition", True)):
            old = obj.get(k)
            obj[k] = blocked
            self.assertFalse(self.attempt(), k)
            obj[k] = old
        self.c[36] = dict(hp=1)
        self.assertFalse(self.attempt())
        self.c.pop(36)
        pack(self.p, (throw.WATER, 1))
        self.assertFalse(self.attempt())


class Bridge(unittest.TestCase):
    def test_drink_uses_only_the_survivor_and_waits_for_the_item_receipt(self):
        s, c, m = road()
        duo = Controller()
        self.assertEqual(duo.decide(1, s, c, m), (0, D))
        self.assertIsNotNone(duo.tactics.items.pending)
        self.assertEqual(s["players"][2]["gauge_full"], 0)
        s["players"][2]["gauge_full"] = 5
        pack(s["players"][2])
        self.assertFalse(duo.decide(2, s, c, m)[1] & D)
        self.assertIsNone(duo.tactics.items.pending)

    def test_no_drink_if_a_partner_or_an_attack_is_present(self):
        for case in ("spare", "pair", "slot", "reserve", "health", "quantity", "wrong_stage",
                     "wrong_wave", "close", "eighth", "missing", "recruit", "menu", "empty"):
            with self.subTest(case=case):
                s, c, m = road()
                p = s["players"][2]
                if case == "spare":
                    p["lives_with_current"] = 2
                elif case == "pair":
                    s["players"][1] = dict(character_id=5, lives_with_current=2)
                elif case == "slot":
                    c[36] = dict(role=5, form=5, hp=8)
                elif case == "reserve":
                    p["gauge_full"] = 2
                elif case == "health":
                    c[37]["hp"] = 80
                elif case == "quantity":
                    pack(p, (throw.WATER, 2))
                elif case == "wrong_stage":
                    s["phase_byte"] = 2
                elif case == "wrong_wave":
                    c[29]["role"] = 56
                elif case == "close":
                    m[28]["world_x"] = 297
                elif case == "eighth":
                    c[35], m[35] = c[28].copy(), body(144, 178, mode=3)
                elif case == "missing":
                    m[29]["world_x"] = None
                elif case == "menu":
                    p["panel_closed"] = False
                elif case == "empty":
                    pack(p)
                ctrl = Controller(recruit_zhang_he=case == "recruit")
                aims = ctrl.tactics._options(1, s, c, m, {2})
                self.assertFalse(any(a.code == throw.WATER for a in aims))

    def test_one_bar_cannot_pay_for_a_sweep_and_keep_one_in_reserve(self):
        for bars, use in ((0, True), (1, True), (2, False), (5, False),
                          (None, False), (-1, False), (False, False)):
            with self.subTest(bars=bars):
                s, c, m = road()
                s["players"][2]["gauge_full"] = bars
                options = Controller().tactics._options(1, s, c, m, {2})
                self.assertEqual(any(a.code == throw.WATER for a in options), use)

    def test_one_bar_refill_still_requires_verified_space_and_single_bottle(self):
        for case in ("safe", "close", "ally", "two", "unread", "panel"):
            with self.subTest(case=case):
                s, c, m = road()
                p = s["players"][2]
                p["gauge_full"] = 1
                if case == "close":
                    m[29].update(world_x=275)
                elif case == "ally":
                    c[36] = dict(role=5, form=5, hp=12)
                elif case == "two":
                    pack(p, (throw.WATER, 2))
                elif case == "unread":
                    p["inventory_slot_count"] = None
                elif case == "panel":
                    p["open_panel"] = "equipment"
                options = Controller().tactics._options(1, s, c, m, {2})
                self.assertEqual(any(a.code == throw.WATER for a in options), case == "safe")

    def test_wave_has_its_own_range_and_meter_minimum(self):
        for role, dx, bars, valid in ((52, 290, 2, True), (52, 291, 2, False), (52, 230, 1, False),
                                     (63, 230, 2, True), (63, 231, 2, False), (56, 70, 3, False)):
            with self.subTest(role=role, dx=dx, bars=bars):
                s, c, m = road()
                s["players"][2]["gauge_full"] = bars
                for k in (28, 29):
                    c[k].update(role=role, form=role)
                    m[k]["world_x"] = m[37]["world_x"] + dx
                action = SpearSweep()
                pads = [action.poll(f, s, c, m, s["enemies"], chibi=True) for f in range(7)]
                expected = [DOWN]*3 + [DOWN | RIGHT]*3 + [RIGHT | B] if valid else [None]*7
                self.assertEqual(pads, expected)

    def test_one_bar_without_water_can_retry_after_a_guard_against_two_riders(self):
        s, c, m = road()
        p = s["players"][2]
        pack(p, (throw.GOLD, 2))
        p["gauge_full"], c[37]["hp"] = 1, 45
        sweep = SpearSweep()

        def poll(f, **kw):
            return sweep.poll(f, s, c, m, s["enemies"], chibi=True, **kw)

        self.assertEqual(poll(100), DOWN)
        self.assertIsNone(poll(101, guarded={2}))
        self.assertIsNone(poll(147))
        self.assertEqual([poll(f) for f in range(148, 155)],
                         [DOWN] * 3 + [DOWN | RIGHT] * 3 + [RIGHT | B])
        p["gauge_full"] = 0
        self.assertIsNone(poll(197))

    def test_last_bar_is_only_for_a_lone_wounded_survivor_and_real_riders(self):
        for case in ("two", "ally", "life", "hp", "water", "missing", "one", "other", "cross",
                     "stage", "wave", "later", "exit", "well", "chain", "guard", "unknown"):
            with self.subTest(case=case):
                s, c, m = road()
                p = s["players"][2]
                pack(p)
                p["gauge_full"], c[37]["hp"] = 1, 41
                if case == "two":
                    s["players"][1] = dict(character_id=5, lives_with_current=1)
                elif case == "ally":
                    c[36] = dict(role=5, form=5, hp=8)
                elif case == "life":
                    p["lives_with_current"] = 2
                elif case == "hp":
                    c[37]["hp"] = 46
                elif case == "water":
                    pack(p, (throw.WATER, 1))
                elif case == "missing":
                    p["inventory_slot_count"] = None
                elif case == "one":
                    c[29]["hp"] = 0
                elif case == "other":
                    c[29].update(role=63, form=63)
                    m[29]["world_x"] = 277
                elif case == "cross":
                    m[29]["world_x"] = 21
                elif case == "stage":
                    s["chapter"] = 3
                elif case == "wave":
                    s["section_signal"] = 1
                elif case == "later":
                    s["phase_byte"] = 1
                elif case == "exit":
                    s["exit_hint"] = True
                elif case == "unknown":
                    p["gauge_full"] = True
                action = SpearSweep()
                self.assertIsNone(action.poll(2, s, c, m, s["enemies"], chibi=case != "well",
                                              busy={2} if case == "chain" else (),
                                              guarded={2} if case == "guard" else ()))

    def test_last_bar_rechecks_riders_and_bag_before_b(self):
        for case in ("out", "one", "water", "stale"):
            with self.subTest(case=case):
                s, c, m = road()
                p = s["players"][2]
                pack(p)
                p["gauge_full"], c[37]["hp"] = 1, 41
                action = SpearSweep()
                for f in range(6):
                    self.assertIsNotNone(action.poll(f, s, c, m, s["enemies"], chibi=True))
                if case == "out":
                    m[29]["world_x"] = 92
                elif case == "one":
                    c[28]["hp"] = 0
                elif case == "water":
                    pack(p, (throw.WATER, 1))
                else:
                    p["inventory_slot_count"] = None
                self.assertIsNone(action.poll(6, s, c, m, s["enemies"], chibi=True))

    def test_survivor_reads_a_confirmed_vote_then_the_next_deck_arrow(self):
        s, c, m = road()
        s.update(phase_byte=1, section_signal=1, prompt="choice", choice_marks={"B": 1}, enemies=[])
        c[28]["hp"] = c[29]["hp"] = 0
        m[37].update(world_x=457, world_y=198)
        ctrl = Controller()
        self.assertEqual(ctrl.decide(2, s, c, m), (0, 0))
        s["prompt"] = None
        self.assertEqual(ctrl.decide(3, s, c, m), (0, LEFT | DOWN))
        s.update(phase_byte=2, section_signal=2, camera=dict(x=779, y=0),
                 sprites=[[232, 215, 80, 28, 7, 0, 0x5682B5]])
        m[37].update(world_x=1161, world_y=174)
        self.assertEqual(ctrl.decide(4, s, c, m), (0, LEFT | DOWN))
        s["sprites"].clear()
        m[37].update(world_x=975, world_y=231)
        self.assertEqual(ctrl.decide(5, s, c, m), (0, RIGHT | DOWN))
        self.assertEqual(board(None, s, c, m, seat=0), (None, None))

    def test_early_crew_vote_requires_a_receipt_and_keeps_solo_routes_unchanged(self):
        s, c, m = road()
        s.update(phase_byte=1, section_signal=0, prompt="choice", choice_marks={}, enemies=[])
        s["players"] = {1: dict(character_id=5, lives_with_current=1)}
        c[36], m[36], c[37]["hp"] = dict(role=5, form=5, hp=37), body(469, 173), 0
        self.assertTrue(ship_choice(s))
        self.assertEqual(election(s, 0, "wu"), (B, 0))
        self.assertEqual(election(s, 0, "wei"), (A, 0))
        self.assertEqual(board_crew({}, s, c, m), ({}, None))
        s["choice_marks"] = {"B": 1}
        self.assertEqual(election(s, 1, "wu"), (0, 0))
        self.assertEqual(board(None, s, c, m), (None, None))
        marks, action = board_crew({}, s, c, m)
        self.assertEqual((marks, action), ({1: LEFT}, None))
        s["prompt"] = None
        self.assertEqual(board_crew({}, s, c, m), ({}, None))
        self.assertEqual(board_crew(marks, s, c, m)[1][1:], (LEFT | DOWN, 0))
        self.assertEqual(board(LEFT, s, c, m), (None, None))
        s["section_signal"] = 1
        self.assertEqual(board_crew(marks, s, c, m)[1][1:], (LEFT | DOWN, 0))

    def test_early_vote_never_applies_to_a_later_prompt_or_to_a_boss(self):
        s, c, m = road()
        s.update(phase_byte=1, section_signal=0, prompt="choice", choice_marks={"A": 1})
        self.assertTrue(ship_choice(s))
        self.assertEqual(board_crew({}, s, c, m), ({2: RIGHT}, None))
        for change in (dict(chapter=5), dict(chapter_signal=7), dict(phase_byte=2),
                       dict(section_signal=2), dict(prompt="dialogue"), dict(prompt=None),
                       dict(boss={"name": "甘宁"}), dict(second_boss={"name": "左慈"})):
            with self.subTest(change=change):
                self.assertFalse(ship_choice(dict(s, **change)))

    def test_late_vote_after_extra_shore_wave_requires_countdown_and_receipt(self):
        s, c, m = road()
        s.update(phase_byte=1, section_signal=2, prompt="choice", timer_hint=9, choice_marks={}, enemies=[])
        s["players"][1] = dict(character_id=5, lives_with_current=1)
        c[36], m[36], m[37] = dict(role=5, form=5, hp=40), body(481, 174), body(455, 200)
        self.assertTrue(ship_choice(s))
        self.assertEqual(election(s, 0, "wu"), (B, 0))
        self.assertEqual(election(s, 0, "wei"), (A, 0))
        self.assertEqual(board_crew({}, s, c, m), ({}, None))
        self.assertEqual(board_crew({}, dict(s, prompt=None), c, m), ({}, None))
        self.assertEqual(board(None, s, c, m), (None, None))
        for edit in (dict(timer_hint=None), dict(timer_hint=43), dict(phase_byte=2),
                     dict(boss={"name": "甘宁"}), dict(chapter=3), dict(chapter_signal=7)):
            self.assertFalse(ship_choice(dict(s, **edit)))
        s["choice_marks"] = {"B": 1}
        self.assertEqual(election(s, 19, "wu"), (0, B))
        s["choice_marks"] = {"B": 2}
        marks, step = board_crew({}, s, c, m)
        self.assertIsNone(step)
        self.assertEqual(marks, {1: LEFT, 2: LEFT})
        self.assertEqual(board_crew(marks, dict(s, prompt=None), c, m)[1][1:],
                         (LEFT | DOWN, LEFT | DOWN))

    def test_shaking_camera_hides_late_vote_clock_without_canceling_the_exit(self):
        s, c, m = road()
        s.update(phase_byte=1, section_signal=2, prompt=None, timer_hint=None, pause_combat=True)
        self.assertFalse(ship_choice(s))
        marks = {2: LEFT}
        self.assertEqual(board_crew(marks, s, c, m), (marks, None))
        self.assertEqual(board_crew({}, s, c, m), ({}, None))
        for changes in (dict(transition=True), dict(boss={"name": "甘宁"}),
                        dict(section_signal=3), dict(timer_hint=50), dict(pause_combat=False)):
            self.assertEqual(board_crew(marks, dict(s, **changes), c, m), ({}, None))
        s.update(pause_combat=False, timer_hint=8)
        m[37] = body(98, 247)
        self.assertEqual(board_crew(marks, s, c, m)[1][1:], (0, LEFT | DOWN))

    def test_both_survivors_use_their_own_stair_on_either_route(self):
        s, c, m = road()
        s.update(phase_byte=1, section_signal=1, prompt="choice", enemies=[])
        s["players"][1] = dict(character_id=5, lives_with_current=1)
        c[36], m[36], m[37] = dict(role=5, form=5, hp=19), body(110, 198), body(455, 200)
        s["choice_marks"] = {"B": 2}
        state, action = board_crew({}, s, c, m)
        self.assertEqual(state, {1: LEFT, 2: LEFT})
        self.assertIsNone(action)
        s["prompt"] = None
        state, action = board_crew(state, s, c, m)
        self.assertEqual(action[1:], (RIGHT | DOWN, LEFT | DOWN))
        s.update(prompt="choice", choice_marks={"A": 2})
        state, _ = board_crew(state, s, c, m)
        s["prompt"] = None
        state, action = board_crew(state, s, c, m)
        self.assertEqual(action[1:], (RIGHT | DOWN, LEFT | DOWN))
        self.assertEqual(state, {1: RIGHT, 2: RIGHT})
        m[36].update(mode=6)
        self.assertEqual(board_crew(state, s, c, m)[1][1:], (0, LEFT | DOWN))

    def test_boarding_requires_a_vote_or_arrow_and_matching_live_seats(self):
        s, c, m = road()
        s.update(phase_byte=1, section_signal=1, enemies=[])
        self.assertEqual(board_crew({}, s, c, m), ({}, None))
        c[36] = dict(role=5, form=5, hp=19)
        self.assertEqual(board_crew({2: LEFT}, s, c, m), ({}, None))
        c[36]["hp"] = 0
        s["pause_combat"] = True
        self.assertIsNone(board_crew({2: LEFT}, s, c, m)[1])
        s["pause_combat"] = False
        c[37]["form"] = 28
        self.assertEqual(board_crew({2: LEFT}, s, c, m), ({}, None))

    def test_kongming_can_board_alone_without_pressing_a_dead_seats_keys(self):
        s, c, m = road()
        p = dict(character_id=5, lives_with_current=1)
        s.update(phase_byte=1, section_signal=1, enemies=[], players={1: p})
        c[36], m[36] = dict(role=5, form=5, hp=35), body(455, 198)
        c[37]["hp"] = 0
        state, action = board_crew({1: LEFT, 2: LEFT}, s, c, m)
        self.assertEqual(state, {1: LEFT})
        self.assertEqual(action[1:], (LEFT | DOWN, 0))
        p["open_panel"] = "items"
        self.assertEqual(board_crew(state, s, c, m), ({}, None))


if __name__ == "__main__":
    unittest.main()
