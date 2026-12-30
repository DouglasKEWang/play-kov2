import unittest

if __package__:
    from .live_sunquan import Audience
    from .pgm import B, C, DOWN, LEFT, RIGHT, UP
    from .test_live_corridor import gate
    from .test_live_tactics import body
else:
    from live_sunquan import Audience
    from pgm import B, C, DOWN, LEFT, RIGHT, UP
    from test_live_corridor import gate
    from test_live_tactics import body


def duel():
    s, c, m = gate()
    s.update(phase_byte=3, section_signal=5, boss=dict(name="孙权", slot=1, hp_pixels=1246, hp_width=1408))
    s["players"][2]["gauge_full"] = 1
    c[37]["hp"] = 26
    c[28] = dict(role=9, form=9, hp=1246)
    c[35] = dict(role=69, form=69, hp=4)
    m[37] = body(1447, 239)
    m[28], m[35] = body(1326, 247, mode=8, z=-54), body(1279, 238, mode=8, z=-54)
    return s, c, m


def pounce():
    s, c, m = duel()
    s["enemies"] = [dict(slot=8, shape=0x547DCF)]
    m[28] = body(1219, 245, mode=3)
    m[35] = body(1302, 245, mode=6, z=-34)
    c[35]["hp"] = 112
    s["players"][2]["gauge_full"] = 0
    return s, c, m


class Pounce(unittest.TestCase):
    def test_diagonal_charge_cross_uses_both_coordinates_and_live_boss_motion(self):
        s, c, m = pounce()
        s.update(section_signal=6, enemies=[])
        c[28]["hp"], c[35]["hp"] = 682, 0
        m[28] = body(1211, 235, mode=6)
        plan = Audience()
        self.assertEqual(plan.poll(21, s, c, m)[0], LEFT | DOWN)
        s["boss"] = dict(name="孙权")  # Cropped at the edge, motion slot still active.
        m[28] = body(1610, 246, mode=6)
        self.assertEqual(plan.poll(22, s, c, m)[0], RIGHT | UP)
        s["boss"] = None
        self.assertIsNone(plan.poll(23, s, c, m))

    def test_charge_cross_rejects_unsafe_crossing_or_another_phase(self):
        for hp, gauge, beast, z, gap, lane, mode in (
                (352, 0, 0, 0, 145, 3, 6), (705, 0, 0, 0, 145, 3, 6),
                (682, 1, 0, 0, 145, 3, 6), (682, 0, 4, 0, 145, 3, 6),
                (682, 0, 0, -8, 145, 3, 6), (682, 0, 0, 0, 260, 3, 6),
                (682, 0, 0, 0, 4, 3, 6), (682, 0, 0, 0, 145, 40, 6),
                (682, 0, 0, 0, 145, 3, 2)):
            s, c, m = pounce()
            s.update(section_signal=6, enemies=[])
            s["players"][2]["gauge_full"] = gauge
            c[28]["hp"], c[35]["hp"] = hp, beast
            m[28] = body(1447+gap, 239+lane, mode=mode, z=z)
            self.assertIsNone(Audience().poll(10, s, c, m))

    def test_inner_counter_begins_on_the_ground_and_stops_out_of_lane(self):
        s, c, m = pounce()
        s.update(section_signal=6, enemies=[dict(slot=1, shape=0x1A9E62)])
        c[28]["hp"] = 900
        m[28] = body(1491, 228, mode=8)
        plan = Audience()
        self.assertEqual(plan.poll(50, s, c, m)[0], RIGHT | C)
        s["enemies"].clear()
        m[28].update(world_x=1390, mode=3)
        self.assertEqual(plan.poll(65, s, c, m)[0], LEFT | C)
        m[28]["world_y"] = 180
        self.assertIsNone(plan.poll(66, s, c, m))
        m[28]["world_y"] = 235
        self.assertIsNone(plan.poll(75, s, c, m))

    def test_inner_counter_needs_the_correct_warning_and_no_meter(self):
        for shape, hp, gauge, beast, z, gap in (
                (0x1A9E61, 900, 0, 4, 0, 42), (0x1A9E62, 704, 0, 4, 0, 42),
                (0x1A9E62, 900, 1, 4, 0, 42), (0x1A9E62, 900, 0, 0, 0, 42),
                (0x1A9E62, 900, 0, 4, -1, 42), (0x1A9E62, 900, 0, 4, 0, 150)):
            s, c, m = pounce()
            s.update(section_signal=6, enemies=[dict(slot=1, shape=shape)])
            s["players"][2]["gauge_full"] = gauge
            c[28]["hp"], c[35]["hp"] = hp, beast
            m[28] = body(1447+gap, 228, mode=8, z=z)
            self.assertIsNone(Audience().poll(10, s, c, m))

    def test_inner_beast_sidestep_requires_sun_quan_airborne_on_same_side(self):
        s, c, m = pounce()
        s["section_signal"] = 6
        m[28] = body(1228, 229, mode=8, z=-128)
        m[35] = body(1250, 238, mode=6, z=-34)
        plan = Audience()
        self.assertEqual(plan.poll(21, s, c, m)[0], RIGHT | DOWN)
        self.assertIsNone(plan.pounce)
        m[35].update(world_x=1644, world_y=240)
        self.assertIsNone(plan.poll(22, s, c, m))
        m[28]["world_x"] = 1666
        self.assertEqual(plan.poll(23, s, c, m)[0], LEFT | UP)
        m[28]["vertical_offset"] = 0
        self.assertIsNone(plan.poll(24, s, c, m))

    def test_guard_then_step_out_of_the_charge_after_the_nameplate_disappears(self):
        s, c, m = pounce()
        plan = Audience()
        self.assertEqual(plan.poll(100, s, c, m)[0], LEFT | C)
        m[35] = body(1604, 245, mode=8, z=-74)
        m[28] = body(1246, 245, mode=6)
        s["boss"] = None
        self.assertEqual(plan.poll(176, s, c, m)[0], RIGHT | UP)
        self.assertIsNone(plan.poll(221, s, c, m))

    def test_pounce_needs_an_active_grounded_survivor_and_approaching_beast(self):
        for case in ("not_shown", "swapped", "wrong_pose", "high", "wide", "down",
                     "dead", "other", "not_sun", "partner", "air", "menu", "phase"):
            with self.subTest(case=case):
                s, c, m = pounce()
                if case == "not_shown":
                    s["enemies"].clear()
                elif case == "swapped":
                    s["enemies"][0]["slot"] = 2
                elif case == "wrong_pose":
                    s["enemies"][0]["shape"] = 0x546C21
                elif case == "high":
                    m[35]["vertical_offset"] = -80
                elif case == "wide":
                    m[35]["world_y"] = 200
                elif case == "down":
                    m[35]["mode"] = 8
                elif case == "dead":
                    c[35]["hp"] = 0
                elif case == "other":
                    c[35]["role"] = 56
                elif case == "not_sun":
                    s["boss"] = None
                elif case == "partner":
                    c[36] = dict(role=5, form=5, hp=5)
                elif case == "air":
                    m[37]["vertical_offset"] = -16
                elif case == "menu":
                    s["players"][2]["open_panel"] = "items"
                elif case == "phase":
                    s["phase_byte"] = 6
                self.assertIsNone(Audience().poll(11, s, c, m))

    def test_grounded_wake_up_pullback_is_directional_and_has_no_b_button(self):
        s, c, m = pounce()
        s["section_signal"] = 6
        c[28]["hp"], c[35]["hp"] = 262, 0
        m[28] = body(1495, 245, mode=8)
        plan = Audience()
        self.assertEqual(plan.poll(10, s, c, m)[0], LEFT)
        m[28]["world_x"] = 1395
        self.assertEqual(plan.poll(21, s, c, m)[0], RIGHT)
        self.assertIsNone(plan.poll(22, s, c, m))
        for hp, beast, section, gauge, height in ((353, 0, 6, 0, 0), (252, 4, 6, 0, 0),
                                                 (252, 0, 7, 0, 0), (252, 0, 6, 2, 0), (252, 0, 6, 0, -8)):
            c[28]["hp"], c[35]["hp"] = hp, beast
            s["section_signal"], s["players"][2]["gauge_full"] = section, gauge
            m[28]["vertical_offset"] = height
            self.assertIsNone(Audience().poll(105, s, c, m))

    def test_low_sun_quan_wait_for_wake_up_counter_before_going_back_in(self):
        s, c, m = pounce()
        s["section_signal"] = 6
        c[28]["hp"], c[35]["hp"] = 85, 0
        m[28] = body(1281, 241, mode=8)
        plan = Audience()
        self.assertEqual(plan.poll(73, s, c, m)[0], UP)
        m[28].update(mode=3, world_y=223)
        self.assertEqual(plan.poll(82, s, c, m)[0], DOWN)
        self.assertIsNone(Audience().poll(82, s, c, m))
        s["boss"] = None
        self.assertIsNone(plan.poll(83, s, c, m))
        s["boss"] = dict(name="孙权", slot=1, hp_width=1408)
        m[28]["mode"] = 2
        self.assertIsNone(plan.poll(84, s, c, m))
        m[28]["mode"] = 3
        self.assertIsNone(plan.poll(145, s, c, m))

    def test_sun_quan_vault_is_not_a_grounded_arm_swing(self):
        s, c, m = duel()
        s.update(section_signal=6, enemies=[dict(slot=1, shape=0x1A6F53)])
        m[28] = body(1301, 246, mode=3)
        plan = Audience()
        self.assertEqual(plan.poll(130, s, c, m)[0], UP)
        m[28].update(world_x=1499, vertical_offset=-37)
        s["enemies"][0]["shape"] = 0x1A7570
        self.assertEqual(plan.poll(146, s, c, m)[0], UP)
        m[37]["world_y"] = 203
        self.assertIsNone(plan.poll(151, s, c, m))
        m[37]["world_y"] = 236
        self.assertIsNone(plan.poll(187, s, c, m))
        self.assertIsNone(Audience().poll(146, s, c, m))

    def test_empty_gauge_with_room_to_leave_the_long_opening_windup(self):
        s, c, m = duel()
        s.update(section_signal=6, enemies=[dict(slot=1, shape=0x1B3C90)])
        s["players"][2]["gauge_full"] = 0
        m[37], m[28] = body(1687, 176), body(1550, 168, mode=3)
        self.assertEqual(Audience().poll(1, s, c, m)[0], RIGHT | DOWN)
        m[28].update(world_x=1810, world_y=198)
        self.assertEqual(Audience().poll(2, s, c, m)[0], LEFT | UP)
        m[28]["world_x"] = 1715
        self.assertEqual(Audience().poll(3, s, c, m)[0], RIGHT | C)
        m[28]["world_x"] = 1810
        c[28]["hp"] = 791
        self.assertEqual(Audience().poll(4, s, c, m)[0], RIGHT | C)

    def test_sun_quan_arm_swing_needs_the_live_nameplate_and_body(self):
        for case in ("near", "mirrored", "other_pose", "other_slot", "distant", "wide",
                     "unknown", "down", "phase", "late", "partner", "other_route"):
            with self.subTest(case=case):
                s, c, m = duel()
                s.update(section_signal=6, enemies=[dict(slot=1, shape=0x1B3C90)])
                m[28] = body(1313, 245, mode=3)
                if case == "mirrored":
                    m[28]["world_x"] = 1581
                elif case == "other_pose":
                    s["enemies"][0]["shape"] = 0x1A637A
                elif case == "other_slot":
                    s["enemies"][0]["slot"] = 8
                elif case == "distant":
                    m[28]["world_x"] = 1199
                elif case == "wide":
                    m[28]["world_y"] = 178
                elif case == "unknown":
                    s["boss"] = None
                elif case == "down":
                    m[28]["mode"] = 8
                    c[35]["hp"] = 0
                elif case == "phase":
                    s["phase_byte"] = 6
                elif case == "late":
                    s["section_signal"] = 7
                elif case == "partner":
                    c[36] = dict(role=5, form=5, hp=2)
                elif case == "other_route":
                    s["chapter_signal"] = 6
                response = Audience().poll(4, s, c, m)
                if case in ("near", "mirrored"):
                    self.assertEqual(response[0], (LEFT if case == "near" else RIGHT) | C)
                else:
                    self.assertIsNone(response)

    def test_charge_cannot_borrow_a_block_from_a_different_fight(self):
        for case in ("no_block", "lost_hp", "ordinary", "off_line", "slot", "wrong_boss"):
            with self.subTest(case=case):
                s, c, m = pounce()
                plan = Audience()
                if case != "no_block":
                    self.assertEqual(plan.poll(100, s, c, m)[0], LEFT | C)
                m[35] = body(1604, 245, mode=8, z=-74)
                m[28] = body(1246, 245, mode=6)
                s["boss"] = None
                if case == "lost_hp":
                    c[37]["hp"] -= 1
                elif case == "ordinary":
                    m[28]["mode"] = 2
                elif case == "off_line":
                    m[28]["world_y"] = 165
                elif case == "slot":
                    c[35]["role"] = 53
                elif case == "wrong_boss":
                    s["boss"] = dict(name="周泰", slot=1, hp_width=1056)
                self.assertIsNone(plan.poll(179, s, c, m))


class AudienceWindow(unittest.TestCase):
    def test_separate_first_then_turn_and_sweep_when_last_beast_really_left(self):
        s, c, m = duel()
        plan = Audience()
        self.assertEqual(plan.poll(10, s, c, m)[0], RIGHT | UP)
        m[35]["mode"] = 2
        self.assertIsNone(plan.poll(11, s, c, m))
        c[35]["hp"] = 0
        self.assertEqual(plan.poll(12, s, c, m)[0], LEFT)
        s["sprites"][0][5] = 1
        self.assertEqual(plan.poll(13, s, c, m)[0], DOWN)
        self.assertTrue(any((plan.poll(f, s, c, m) or (0,))[0] & B for f in range(14, 22)))
        self.assertIsNone(plan.poll(24, s, c, m))

    def test_wait_for_the_actual_pair_on_their_common_landing(self):
        for case in ("not_fallen", "beast_air", "boss_air", "far", "lane", "new_boss", "other_side",
                     "actor", "form", "second", "other_weapon", "slot", "transition", "form_missing",
                     "victory", "other_role", "no_header", "bad_camera", "not_solo", "later"):
            with self.subTest(case=case):
                s, c, m = duel()
                plan = Audience()
                if case == "not_fallen":
                    m[35].update(mode=2)
                elif case == "beast_air":
                    m[35].update(mode=1)
                elif case == "boss_air":
                    m[28].update(vertical_offset=-140)
                elif case == "far":
                    m[35].update(world_x=620)
                elif case == "lane":
                    m[28].update(world_y=180)
                elif case == "new_boss":
                    s["boss"]["name"] = "黄盖"
                elif case == "other_side":
                    s["boss"]["hp_width"] = 704
                elif case == "actor":
                    c[28]["role"] = 69
                elif case == "form":
                    c[28]["form"] = 22
                elif case == "second":
                    s["second_boss"] = dict(name="曹操")
                elif case == "other_weapon":
                    s["players"][2]["weapon_id_hint"] = "0x0246"
                elif case == "slot":
                    s["boss"]["slot"] = 2
                elif case == "transition":
                    s["transition"] = True
                elif case == "form_missing":
                    c[37]["form"] = None
                elif case == "victory":
                    c[28]["hp"] = 0
                elif case == "other_role":
                    c[35]["role"] = 59
                elif case == "no_header":
                    s["boss"] = None
                elif case == "bad_camera":
                    m[35]["world_x"] = None
                elif case == "not_solo":
                    c[36] = dict(hp=1)
                elif case == "later":
                    s["chapter"] = 6
                self.assertIsNone(plan.poll(10, s, c, m))

    def test_left_edge_can_pause_briefly_but_never_strike_an_unidentified_body(self):
        for case in ("left", "center", "other", "lost_camera", "body", "late", "ground", "wave",
                     "bad_phase", "different", "not_spent", "no_previous_confirmation", "extra_body", "later"):
            with self.subTest(case=case):
                s, c, m = duel()
                plan = Audience()
                plan.poll(1, s, c, m)
                c[35]["hp"] = 0
                s["sprites"][0][5] = 1
                if case != "no_previous_confirmation":
                    self.assertTrue(any((plan.poll(f, s, c, m) or (0,))[0] & B for f in range(2, 15)))
                s.update(camera=dict(x=1318, y=30), boss=None)
                s["players"][2]["gauge_full"] = 0
                if case == "center":
                    s["camera"]["x"] -= 100
                elif case == "other":
                    s["boss"] = dict(name="周泰")
                elif case == "lost_camera":
                    s["camera"] = None
                elif case == "body":
                    c[28]["form"] = 29
                elif case == "ground":
                    m[28]["vertical_offset"] = 0
                elif case == "wave":
                    c[35]["hp"] = 112
                elif case == "bad_phase":
                    s["phase_byte"] = 6
                elif case == "different":
                    c[37]["role"] = 9
                elif case == "not_spent":
                    s["players"][2]["gauge_full"] = 1
                elif case == "extra_body":
                    c[31] = dict(role=9, form=9, hp=198)
                elif case == "later":
                    s["section_signal"] = 6
                key = plan.poll(250 if case == "late" else 82, s, c, m)
                if case == "left":
                    self.assertEqual(key[0], 0)
                    self.assertEqual(plan.poll(83, s, c, m)[0], 0)
                    self.assertIsNone(plan.poll(86, s, c, m))
                else:
                    self.assertIsNone(key)

    def test_do_not_spend_on_a_new_wave_empty_footing_or_stale_window(self):
        for case in ("expired", "return", "change_health", "turn", "lost", "airborne", "spent", "panel"):
            with self.subTest(case=case):
                s, c, m = duel()
                plan = Audience()
                self.assertEqual(plan.poll(1, s, c, m)[0], RIGHT | UP)
                c[35]["hp"] = 0
                s["sprites"][0][5] = 1
                if case == "expired":
                    self.assertIsNone(plan.poll(240, s, c, m))
                    continue
                self.assertEqual(plan.poll(2, s, c, m)[0], DOWN)
                if case == "return":
                    c[35]["hp"] = 112
                    m[35]["mode"] = 1
                elif case == "change_health":
                    c[37]["hp"] -= 1
                elif case == "turn":
                    m[28]["world_x"] = 1500
                elif case == "lost":
                    del m[28]
                elif case == "airborne":
                    m[37]["vertical_offset"] = -20
                elif case == "spent":
                    s["players"][2]["gauge_full"] = 0
                elif case == "panel":
                    s["players"][2]["open_panel"] = "items"
                self.assertFalse(any((plan.poll(f, s, c, m) or (0,))[0] & B for f in range(3, 12)))


if __name__ == "__main__":
    unittest.main()
