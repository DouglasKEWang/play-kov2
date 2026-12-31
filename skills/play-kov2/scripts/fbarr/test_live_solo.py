"""Single-player trials must keep one credit and their own decision history."""
import unittest

if __package__:
    from . import live_solo as solo, reactions
    from .pgm import A, B, LEFT, RIGHT, START, COIN, keymask
    from .test_live_chain import scene
else:
    import live_solo as solo
    import reactions
    from pgm import A, B, LEFT, RIGHT, START, COIN, keymask
    from test_live_chain import scene


class Trial(unittest.TestCase):
    def test_exclusive_inputs_do_not_repeat_the_previous_frames_events(self):
        from types import SimpleNamespace
        for summoned in (True, False):
            with self.subTest(summon=summoned):
                ai = solo.Pilot()
                ai.summons = SimpleNamespace(active=SimpleNamespace(officer=9),
                                             tick=lambda *_: {1: (A, "继续跟进")} if summoned else None)
                ai.starter_release = SimpleNamespace(decide=lambda *_, **kw: (0, "等收盘"))
                events = (ai.chains.events, ai.special.events, ai.tactics.events)
                for group in events:
                    group.append(dict(seat=1, move="旧招", event="命中"))
                ai.guard.reasons[1] = "旧防守"
                for f in (7, 8):
                    self.assertEqual(ai.decide(f, dict(chapter_signal=2, phase_byte=4), {}, {}),
                                     (A,) if summoned else (0,))
                    self.assertFalse(any(events))
                    self.assertFalse(ai.guard.reasons)
                    self.assertEqual(ai.labels[1], "继续跟进" if summoned else "等收盘")
                    self.assertIs(ai.tactics.events, ai.tactics.items.events)

    def test_mission_does_not_request_a_water_handoff(self):
        for mode in ("N", "R"):
            pilot = solo.Pilot(mode=mode)
            self.assertFalse(pilot.tactics.recruit_zhang_he)
            self.assertTrue(pilot.tactics.mission)

    def test_moving_seal_on_cleared_ground(self):
        for role, mode, cleared in ((12, "R", True), (12, "N", True), (1, "R", True), (12, "R", False)):
            with self.subTest(role=role, mode=mode, cleared=cleared):
                ai = solo.Pilot(mode=mode)
                s, c, m, p, _ = scene(role)
                p.update(weapon_id_hint="0x0240", panel_closed=True, inventory_slot_count=0)
                s.update(section_signal=3, drops=[dict(item_id=solo.items.XIAHOU_SEAL, kind="inventory",
                                                       center_x=180, lane_y=166, world_x=180, world_y=166)])
                if cleared:
                    s["enemies"], c[28]["hp"] = [], 0
                key = ai.decide(9, s, c, m)
                if (role, mode, cleared) != (12, "R", True):
                    self.assertNotEqual(ai.labels.get(1), "贴近夏侯惇令再拾取")
                    continue
                self.assertEqual(key, (RIGHT | solo.DOWN,))
                p.update(center_x=173, lane_y=162)
                self.assertEqual([ai.decide(f, s, c, m) for f in (10, 11, 12)], [(0,), (A,), (0,)])
                p.update(inventory_slot_count=1, item_candidates=[dict(slot=1, id=solo.items.XIAHOU_SEAL, count=1)])
                ai.decide(13, s, c, m)
                self.assertNotEqual(ai.labels.get(1), "贴近夏侯惇令再拾取")

    def test_no_join_or_continue(self):
        for role in reactions.PLAYER_ROLES:
            ai = solo.Pilot()
            s, c, m, p, e = scene(role, gap=45)
            self.assertEqual(ai.decide(12, s, c, m), (A,))
            c[36]["hp"] = 0
            self.assertEqual(ai.decide(13, s, c, m), (0,))
            self.assertFalse(ai.chains.active)
            s["players"] = {}
            for f in range(14, 28):
                keys = ai.decide(f, s, c, m)
                self.assertEqual(len(keys), 1)
                self.assertFalse(keymask(keys[0]) & (START | COIN))

    def test_clipped_feet_return_before_solo_pause(self):
        for edge, key in (("bottom", solo.UP), ("left", RIGHT), ("right", LEFT)):
            s, c, m, p, e = scene(5, gap=45)
            s.update(camera={"x": 0, "y": 0}, pause_combat=True)
            p.update(clipped_edge=edge, position_valid=False, center_x=None, lane_y=None)
            self.assertEqual(solo.Pilot().decide(12, s, c, m), (key,))
            for values in (dict(position_suspended=True), dict(dam={"flash_level": 1}),
                           dict(transition="fade"), dict(camera=None)):
                self.assertEqual(solo.Pilot().decide(12, dict(s, **values), c, m), (0,))
            m[36]["vertical_offset"] = -20
            self.assertEqual(solo.Pilot().decide(12, s, c, m), (0,))

    def test_surrender_is_a_separate_choice(self):
        ai = solo.Pilot()
        s, c, m, p, e = scene(target=29)
        s["prompt"] = "dialogue"
        self.assertEqual(ai.decide(23, s, c, m), (A,))
        c[28]["hp"] = 1
        self.assertEqual(ai.decide(24, s, c, m), (B,))
        s["prompt"] = "surrender"
        self.assertEqual(ai.decide(25, s, c, m), (B,))
        self.assertTrue(ai.rematch)
        s["choice_marks"] = {"B": 1}
        self.assertEqual(ai.decide(26, s, c, m), (0,))

    def test_never_spend_single_target_technique_on_a_wave(self):
        for role in (2, 13):
            ai = solo.Pilot()
            s, c, m, p, e = scene(role, target=52)
            p.update(weapon_id_hint="0x0242", gauge_full=5)
            self.assertIsNone(ai._meter(10, s, p, c, m, e, [e]))
            e["is_boss"] = True
            s["boss"] = dict(name="步战孟优", slot=1)
            c[28].update(role=45, form=45)
            m[29] = dict(m[28], world_x=185)
            self.assertIsNone(ai._meter(11, s, p, c, m, e, [e, dict(slot=2)]))
            self.assertEqual(ai._meter(12, s, p, c, m, e, [e])[0], LEFT)
            self.assertEqual(ai._meter(16, s, p, c, m, e, [e])[0], RIGHT | B)
            c[36]["hp"] -= 1
            self.assertEqual(ai._meter(17, s, p, c, m, e, [e])[0], 0)
            self.assertFalse(ai.cast)

    def test_recheck_room_and_do_not_resume_previous_attack(self):
        s, c, m, p, e = scene()
        ai = solo.Pilot()
        ai.decide(20, s, c, m)
        self.assertTrue(ai.chains.active)
        s["phase_byte"] = 7
        s["transition"] = True
        self.assertEqual(ai.decide(21, s, c, m), (0,))
        self.assertFalse(ai.chains.active)
        s["transition"] = False
        c[36]["form"] = 1
        self.assertEqual(ai.decide(22, s, c, m), (0,))

    def crowd(self, x=402, y=182, gaps=((-49, 2), (-84, 8))):
        s, c, m, p, e = scene(2, target=58)
        p.update(center_x=x, lane_y=y, lives_with_current=1)
        m[36].update(world_x=x, world_y=y)
        s["enemies"] = []
        for i, (dx, dy) in enumerate(gaps, 1):
            s["enemies"].append(dict(e, slot=i, center_x=x + dx, lane_y=y + dy))
            c[27+i] = dict(c[28])
            m[27+i] = dict(m[28], world_x=x + dx, world_y=y + dy)
        return s, c, m

    def test_reposition_changes_lane_then_comes_inward(self):
        ai = solo.Pilot()
        s, c, m = self.crowd()
        self.assertEqual(ai.decide(0, s, c, m), (solo.UP,))
        self.assertIsNotNone(ai.retreat)
        m[36].update(world_y=146)
        self.assertEqual(ai.decide(1, s, c, m), (LEFT,))
        # Losing visual contact ends the move immediately.
        s["enemies"] = []
        ai.decide(2, s, c, m)
        self.assertIsNone(ai.retreat)
        s, c, m = self.crowd()
        ai.decide(3, s, c, m)
        self.assertIsNone(ai.retreat)
        ai.decide(12, s, c, m)
        self.assertIsNotNone(ai.retreat)

    def test_no_escape_against_one_foe_or_through_a_busier_lane(self):
        for options in (dict(x=237), dict(gaps=((-49, 2),)),
                        dict(y=213, gaps=((-50, -33), (-81, -41)))):
            ai = solo.Pilot()
            s, c, m = self.crowd(**options)
            ai.decide(0, s, c, m)
            self.assertIsNone(ai.retreat)
        for reason in ("boss", "down", "camera", "menu"):
            ai = solo.Pilot()
            s, c, m = self.crowd()
            if reason == "boss":
                s["boss"] = {"name": "曹仁", "slot": 1}
            elif reason == "down":
                m[29]["mode"] = 8
            elif reason == "camera":
                s["camera"].pop("y")
            else:
                s["players"][1]["open_panel"] = "items"
            ai.decide(0, s, c, m)
            self.assertIsNone(ai.retreat)

    def test_do_not_interrupt_earlier_supply_collection_to_cross_the_screen(self):
        ai = solo.Pilot()
        s, c, m = self.crowd()
        s["players"][1].update(lives_with_current=2, inventory_slot_count=0)
        s["drops"] = [dict(kind="inventory", item_id=solo.items.FIRE,
                           name="火焰弹", center_x=384, lane_y=182)]
        ai.decide(0, s, c, m)
        self.assertIsNone(ai.retreat)
        self.assertEqual(ai.labels[1], "拾取火焰弹")

    def test_single_hero_weighs_the_roast_against_the_distance_back(self):
        meal = dict(kind="food", center_x=133, lane_y=197, observed_heal_pixels=40)
        s = dict(chapter=5, chapter_signal=7, phase_byte=3, section_signal=7, drops=[meal])
        p = dict(hp_pixels=64, hp_width=104, lives_with_current=2, center_x=420, lane_y=192)
        self.assertIsNone(solo.Pilot()._take(100, s, p, ()))
        for patch in (dict(lives_with_current=1), dict(hp_pixels=52), dict(center_x=230)):
            self.assertEqual(solo.Pilot()._take(100, s, dict(p, **patch), ())[0], LEFT)

    def test_ice_fan_has_time_to_finish_the_pickup_after_guarding(self):
        pilot = solo.Pilot()
        p = dict(center_x=121, lane_y=195, item_candidates=[], weapon_id_hint="0x024D")
        bottle = dict(item_id=solo.items.WATER, center_x=39, lane_y=191)
        s = dict(chapter_signal=6, phase_byte=4, drops=[bottle])
        self.assertEqual(pilot._take(1, s, p, [])[0], LEFT)
        self.assertEqual(pilot._take(102, s, p, [])[0], LEFT)
        p.update(center_x=41)
        self.assertEqual(pilot._take(108, s, p, [])[0], A)
        p.update(item_candidates=[dict(id=solo.items.WATER, count=1)])
        self.assertIsNone(pilot._take(109, s, p, []))
        p.update(item_candidates=[])
        self.assertIsNone(pilot._take(189, s, p, []))
        self.assertIsNone(pilot._take(190, dict(s, drops=[]), p, []))

    def test_spear_owner_walks_through_a_blink_and_checks_the_inventory(self):
        for portrait in (8, 17):
            a = solo.Pilot()
            p = dict(character_id=portrait, lives_with_current=2, item_candidates=[],
                     weapon_id_hint="0x0254", position_valid=True, panel_closed=True,
                     center_x=142, lane_y=206)
            bottle = dict(kind="inventory", item_id=solo.items.WATER, center_x=39, lane_y=206)
            s = dict(players={1: p}, chapter_signal=6, phase_byte=4, section_signal=4,
                     camera=dict(x=1600, y=7), timer_hint=35, drops=[bottle])
            self.assertEqual(a._take(0, s, p, [])[0], LEFT)
            self.assertIsNone(getattr(a, "shore_water", None))
            pursuer = dict(center_x=210, lane_y=207)
            self.assertEqual(a._take(1, s, p, [pursuer])[0], LEFT)
            s.update(drops=[])
            for f in (2, 3):
                self.assertEqual(a._take(f, s, p, [])[0], LEFT)
            self.assertIsNone(a._take(4, s, p, []))
            p.update(center_x=45)
            s.update(drops=[bottle])
            self.assertEqual(a._take(5, s, p, [pursuer])[0], A)
            s.update(drops=[])
            self.assertEqual(a._take(6, s, p, [])[0], 0)
            p.update(item_candidates=[dict(id=solo.items.WATER, count=1)])
            self.assertIsNone(a._take(7, s, p, []))
            self.assertIsNone(a.shore_water)

    def test_shore_memory_ends_on_move_transition_threat_or_weapon_change(self):
        a = solo.Pilot()
        p = dict(character_id=8, lives_with_current=2, item_candidates=[], weapon_id_hint="0x0254",
                 position_valid=True, panel_closed=True, center_x=139, lane_y=210)
        b = dict(kind="inventory", item_id=solo.items.WATER, center_x=39, lane_y=210)
        s = dict(players={1: p}, chapter_signal=6, phase_byte=4, section_signal=4,
                 camera=dict(x=1600, y=3), timer_hint=35, drops=[b])
        for scene, who in ((dict(timer_hint=4), {}), (dict(camera=dict(x=1599)), {}),
                           (dict(transition="stage"), {}), (dict(phase_byte=2), {}),
                           (dict(edge_attacks=[{}]), {}), (dict(players={1: p, 2: {}}), {}),
                           ({}, dict(weapon_id_hint="0x0255")), ({}, dict(character_id=17)),
                           ({}, dict(inventory_slot_count=8)), ({}, dict(panel_closed=False))):
            self.assertEqual(a._shore_water(0, s, p)[0], LEFT)
            self.assertIsNone(a._shore_water(1, dict(s, drops=[], **scene), dict(p, **who)))
            self.assertIsNone(a.shore_water)
        for frame in range(100):
            self.assertEqual(a._shore_water(frame, s, p)[0], LEFT)
        self.assertIsNone(a._shore_water(100, s, p))

    def test_pang_tong_bridges_two_missing_frames_only_after_last_tiger_recoils(self):
        p = dict(character_id=7, lives_with_current=2, item_candidates=[], weapon_id_hint="0x0253",
                 position_valid=True, panel_closed=True, center_x=132, lane_y=203)
        b = dict(kind="inventory", item_id=solo.items.WATER, center_x=39, lane_y=186)
        tiger = dict(shape=0x53D3FE, palette=14, center_x=311, slot=3)
        s = dict(players={1: p}, chapter_signal=6, phase_byte=4, section_signal=4,
                 camera=dict(x=1600, y=7), timer_hint=32, drops=[b], enemies=[tiger])
        a = solo.Pilot()
        for scene, who in ((dict(enemies=[]), {}), (dict(enemies=[tiger, tiger]), {}),
                           (dict(enemies=[dict(tiger, shape=0x5371CD)]), {}),
                           (dict(enemies=[dict(tiger, palette=13)]), {}),
                           (dict(enemies=[dict(tiger, center_x=230)]), {}),
                           (dict(edge_attacks=[{}]), {}), (dict(hit_lanes=[{}]), {}),
                           (dict(players={1: p, 2: {}}), {}), (dict(section_signal=3), {}),
                           ({}, dict(character_id=16)), ({}, dict(weapon_id_hint="0x0251")),
                           ({}, dict(inventory_slot_count=8)), ({}, dict(panel_closed=False))):
            self.assertIsNone(a._shore_water(1, dict(s, **scene), dict(p, **who)))
        self.assertTrue(a._shore_water(10, s, p)[0] & LEFT)
        fading = dict(s, enemies=[dict(tiger, shape=0x53DCD9)], drops=[])
        self.assertTrue(a._shore_water(11, fading, p)[0] & LEFT)
        self.assertTrue(a._shore_water(12, fading, p)[0] & LEFT)
        self.assertTrue(a._shore_water(13, dict(fading, drops=[b]), p)[0] & LEFT)
        self.assertEqual(a.shore_water[2], 10)
        self.assertIsNone(a._shore_water(14, dict(fading, edge_attacks=[{}]), p))
        self.assertIsNone(a._shore_water(15, fading, p))
        self.assertIsNone(a._shore_water(16, dict(fading, drops=[b]), p))
        self.assertTrue(a._shore_water(20, s, p)[0] & LEFT)
        self.assertIsNone(a._shore_water(23, fading, p))
        self.assertTrue(a._shore_water(30, s, p)[0] & LEFT)
        self.assertIsNone(a._shore_water(31, dict(fading, enemies=[dict(tiger, center_x=205)]), p))
        self.assertTrue(a._shore_water(40, s, p)[0] & LEFT)
        self.assertFalse(a._shore_water(41, fading, dict(p, center_x=39, lane_y=186))[0] & A)

    def test_ma_chao_finishes_a_close_bottle_after_recovery(self):
        pilot = solo.Pilot()
        p = dict(center_x=68, lane_y=174, character_id=4,
                 item_candidates=[], weapon_id_hint="0x024A")
        water = dict(item_id=solo.items.WATER, center_x=39, lane_y=173)
        s = dict(chapter_signal=6, phase_byte=4, drops=[water], timer_hint=8)
        self.assertIsNotNone(pilot._take(0, s, p, []))
        for state, actor in (
                (s, dict(p, center_x=147)), (s, dict(p, character_id=13)),
                (s, dict(p, weapon_id_hint="0x0248")), (dict(s, phase_byte=3), p),
                (dict(s, timer_hint=7), p), (dict(s, timer_hint=None), p),
                (dict(s, drops=[dict(water, center_x=-1)]), dict(p, center_x=4)),
                (s, dict(p, item_candidates=[dict(id=solo.items.WATER, count=1)]))):
            self.assertIsNone(pilot._take(106, state, actor, []))
        self.assertEqual(pilot._take(107, s, p, [])[0], LEFT)
        p["center_x"] = 47
        self.assertEqual(pilot._take(204, s, p, [])[0], A)
        self.assertIsNone(pilot._take(212, s, p, []))

    def test_final_pair_can_force_a_last_life_lane_change(self):
        for blocked in ("", "life", "single", "other", "wounded", "later",
                        "unconfirmed", "offstage", "same_side"):
            with self.subTest(blocked=blocked):
                ai = solo.Pilot()
                s, _, m = self.crowd(x=358, y=200, gaps=((-5, 20), (7, 20)))
                s.update(chapter_signal=6, phase_byte=8,
                         boss=dict(name="孙权", slot=1, hp_pixels=704),
                         second_boss=dict(name="曹操", slot=2, hp_pixels=704))
                for e in s["enemies"]:
                    e["is_boss"] = True
                if blocked == "life":
                    s["players"][1]["lives_with_current"] = 2
                elif blocked == "single":
                    del s["second_boss"]
                elif blocked == "other":
                    s["boss"]["name"] = "真吕布"
                elif blocked == "wounded":
                    s["second_boss"]["hp_pixels"] = 352
                elif blocked == "later":
                    s["phase_byte"] = 2
                elif blocked == "unconfirmed":
                    s["enemies"][1]["is_boss"] = False
                elif blocked == "offstage":
                    s["second_boss"]["slot"] = None
                elif blocked == "same_side":
                    m[29]["world_x"] = 347
                action = ai._escape(10, s, 2, m, s["enemies"])
                if blocked:
                    self.assertIsNone(action)
                else:
                    self.assertEqual(action[0], solo.UP)
                    self.assertIsNotNone(ai.retreat)

    def test_both_sun_quan_forms_react_further_from_the_wall(self):
        for role in (9, 20, 0, 2, 11, 13):
            ai = solo.Pilot()
            s, c, m = self.crowd(x=351)
            c[36].update(role=role, form=role)
            s["players"][1]["character_id"] = reactions.PLAYER_ROLES.index(role)
            ai.decide(0, s, c, m)
            self.assertEqual(ai.retreat is not None, role in (9, 20))

    def test_ba_sun_quan_holds_the_middle_unless_forced_to_a_boundary(self):
        for role in (9, 20):
            ai = solo.Pilot()
            s, c, m = self.crowd(x=225, y=174, gaps=((-57, 2), (88, 8), (-115, 13)))
            c[36].update(role=role, form=role)
            s["players"][1]["character_id"] = reactions.PLAYER_ROLES.index(role)
            ai.decide(0, s, c, m)
            self.assertEqual(ai.retreat is None, role == 20)

    def test_pincers_and_guard_take_priority_over_attacking(self):
        s, c, m = self.crowd(x=225, y=174, gaps=((-57, 2), (88, 8), (-115, 13)))
        ai = solo.Pilot()
        self.assertEqual(ai.decide(0, s, c, m), (solo.UP,))
        ai.guard_keys = {1: LEFT | solo.C}
        ai.guard.reasons[1] = "近身迎击"
        self.assertEqual(ai._act(1, s, c, m), (LEFT | solo.C, "近身迎击"))
        s["transition"] = "scene"
        self.assertEqual(ai.decide(1, s, c, m), (0,))

    def test_white_tiger_route_is_for_the_hidden_archer_at_xu_huang_only(self):
        class Candidate:
            def decide(self, f, s, c, m):
                return 0, "核对白虎神器"

        for role, chapter, phase, expected in ((14, 5, 0, True), (3, 5, 0, False),
                                                (14, 5, 1, False), (14, 6, 0, False)):
            with self.subTest(role=role, chapter=chapter, phase=phase):
                s, c, m, p, e = scene(role, target=39)
                s.update(chapter=chapter, chapter_signal=chapter, phase_byte=phase)
                ai = solo.Pilot()
                ai.white_tiger = Candidate()
                ai.decide(20, s, c, m)
                self.assertEqual(ai.labels[1] == "核对白虎神器", expected)

    def test_reserve_the_first_bar_when_healthy(self):
        s, c, m, p, e = scene()
        ai = solo.Pilot()
        p["gauge_full"] = 1
        e["is_boss"] = True
        s["boss"] = dict(name="步战孟优", slot=1)
        self.assertIsNone(ai._meter(11, s, p, c, m, e, [e]))
        c[36]["hp"] = 18
        self.assertIsNotNone(ai._meter(12, s, p, c, m, e, [e]))


class BombApproach(unittest.TestCase):
    def setUp(self):
        self.pilot = solo.Pilot(mode="R")
        self.player = dict(center_x=412, lane_y=177, position_valid=True, weapon_id_hint="0x0254",
                           inventory_slot_count=1, item_candidates=[dict(id=solo.items.FIRE, count=2)])
        self.bomb = dict(center_x=36, lane_y=173, shape=0x5E0043, kind="inventory", item_id=solo.items.FIRE)
        self.state = dict(chapter=1, timer_hint=67, drops=[self.bomb], camera=dict(x=577, y=25))

    def walk(self, age, *, stop=False):
        if not stop:
            self.player["center_x"] = max(42, 412 - 3 * age)
        return self.pilot._take(age, self.state, self.player, [])

    def approach(self):
        for age in range(100):
            self.assertEqual(self.walk(age)[0], LEFT)
            if age == 30:
                # Camera scroll changes the screen position, not the item's identity.
                self.bomb["center_x"] -= 3
                self.state["camera"]["x"] += 3

    def test_same_bomb_extra_walk_and_single_pickup_window(self):
        self.approach()
        self.assertEqual(self.walk(100)[0], LEFT)
        for age in range(101, 122):
            self.assertEqual(self.walk(age)[0], LEFT)
        for age in range(122, 154):
            self.assertIn(self.walk(age)[0], (0, A))
        self.assertIsNone(self.walk(154))
        self.assertIsNone(self.walk(155))

    def test_no_bonus_for_standing_still_or_already_at_marker(self):
        for x in (42, 140):
            self.setUp()
            self.player["center_x"] = x
            for age in range(100):
                self.assertIsNotNone(self.walk(age, stop=True))
            self.assertIsNone(self.walk(100, stop=True))
        self.setUp()
        self.approach()
        self.assertIsNotNone(self.walk(100))
        for age in range(101, 107):
            self.assertIsNotNone(self.walk(age, stop=True))
        self.assertIsNone(self.walk(107, stop=True))
        self.assertIsNone(self.walk(108))

    def test_cancel_approach_with_enemy_timer_or_ambiguous_drop(self):
        for change in (dict(enemies=[dict(slot=1)]), dict(edge_attacks=[dict(slot=1)]),
                       dict(boss=dict(name="夏侯惇")), dict(timer_hint=14), dict(timer_hint=None),
                       dict(fire_sites=[dict(point="upper")]), dict(transition="fade"), dict(prompt="dialogue")):
            with self.subTest(change=change):
                self.setUp()
                self.approach()
                self.assertIsNotNone(self.walk(100))
                self.state.update(change)
                self.assertIsNone(self.walk(101))
                for key in change:
                    self.state.pop(key)
                self.state["timer_hint"] = 66
                self.assertIsNone(self.walk(102))
        self.setUp()
        self.approach()
        self.state["drops"].append(dict(self.bomb, center_x=42))
        self.assertIsNone(self.walk(100))

    def test_same_code_elsewhere_gap_or_target_switch_is_not_a_continuation(self):
        for change in (dict(center_x=48), dict(lane_y=172), dict(shape=0), dict(shape=None)):
            with self.subTest(change=change):
                self.setUp()
                self.approach()
                self.bomb.update(change)
                self.assertIsNone(self.walk(100))
        self.setUp()
        self.approach()
        self.assertIsNone(self.walk(101))
        self.setUp()
        self.approach()
        self.assertIsNone(self.pilot._take(100, self.state, self.player, [dict(slot=1, center_x=280, lane_y=173)]))

    def test_no_bonus_on_normal_mode_other_weapon_or_full_supply(self):
        for mode, weapon, count in (("N", "0x0254", 3), ("R", "0x0255", 3),
                                    ("R", None, 3), ("R", "0x0254", 4), ("R", "0x0254", 1)):
            with self.subTest(mode=mode, weapon=weapon, count=count):
                self.setUp()
                self.pilot = solo.Pilot(mode=mode)
                self.player["weapon_id_hint"] = weapon
                self.player["item_candidates"][0]["count"] = count
                self.approach()
                self.assertIsNone(self.walk(100))


if __name__ == "__main__":
    unittest.main()
