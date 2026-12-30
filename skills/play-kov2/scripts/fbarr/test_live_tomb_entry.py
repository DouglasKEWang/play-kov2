"""Only the tested weapons, roles and corridor may request joint inputs."""
import unittest

if __package__:
    from .live_tomb_entry import TombEntry
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from .test_live_tactics import body
    from .test_live_tomb_pair import prepare
else:
    from live_tomb_entry import TombEntry
    from pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from test_live_tactics import body
    from test_live_tomb_pair import prepare


def passage():
    s, c, m = prepare()
    s.update(section_signal=4, camera=dict(x=39, y=16), boss=None, enemies=[], sprites=[])
    s["players"][1]["weapon_id_hint"] = "0x024D"
    c[28].update(role=72, form=72, hp=10)
    m.update({28: body(391, 212, 8, -28), 36: body(325, 190), 37: body(323, 195)})
    return s, c, m


class TombEntryTests(unittest.TestCase):
    def test_cross_two_staggered_snakes_then_step_out_of_the_sword_line(self):
        s, c, m = passage()
        c[29] = dict(role=72, form=72, hp=10)
        s["camera"]["x"] = 0
        m.update({28: body(379, 212, 8, -52), 29: body(234, 242, 2, -208),
                  36: body(310, 190), 37: body(302, 195)})
        plan = TombEntry()
        self.assertEqual(plan.poll(1, s, c, m)[1:], (RIGHT | B, RIGHT | B))
        m[36]["vertical_offset"] = -15
        self.assertEqual(plan.poll(2, s, c, m)[1:], (RIGHT, RIGHT))
        for f in range(3, 37):
            plan.poll(f, s, c, m)
        s["camera"]["x"] = 192
        m.update({28: body(326, 237), 29: body(637, 186),
                  36: body(576, 220), 37: body(578, 224)})
        self.assertEqual(plan.poll(37, s, c, m)[1:], (RIGHT | A, DOWN))
        for f in range(38, 57):
            plan.poll(f, s, c, m)
        s["camera"]["x"] = 514
        c[28] = c[29] = dict(role=65, form=65, hp=36)
        m.update({28: body(741, 213), 29: body(746, 159),
                  36: body(748, 221), 37: body(698, 222, 6)})
        self.assertIn("向下错线", plan.poll(57, s, c, m)[0])
        m[36]["mode"] = 8
        self.assertNotIn("向下错线", plan.poll(58, s, c, m)[0])

    def test_front_guard_is_reserved_for_a_critically_wounded_fan(self):
        s, c, m = passage()
        s["camera"]["x"] = 0
        c[29] = dict(role=72, form=72, hp=10)
        m.update({28: body(389, 212, 8, -32), 29: body(290, 242, 8, -180)})
        for hp in (9, 12, 13, 26):
            with self.subTest(hp=hp):
                c[36]["hp"] = hp
                plan = TombEntry()
                result = plan.poll(10, s, c, m)
                self.assertEqual("前蛇先落" in result[0], hp <= 12)
                if hp <= 12:
                    self.assertEqual(result[1:], (RIGHT | C, RIGHT | C))

    def test_a_second_low_snake_or_fallen_partner_cancels_the_shared_jump(self):
        s, c, m = passage()
        s["camera"]["x"] = 0
        c[29] = dict(role=72, form=72, hp=10)
        m.update({28: body(379, 212, 8, -52), 29: body(280, 242, 8, -200),
                  36: body(310, 190), 37: body(302, 195)})
        plan = TombEntry()
        self.assertNotIn("高低两蛇", plan.poll(1, s, c, m)[0])
        m[29] = body(234, 242, 2, -208)
        m[37]["mode"] = 8
        self.assertNotIn("高低两蛇", plan.poll(2, s, c, m)[0])

    def test_river_can_start_one_section_later_but_a_fresh_cave_read_is_not_a_bridge(self):
        s, c, m = passage()
        s["camera"]["x"] = 0
        c[34] = dict(role=56, form=56, hp=61)
        m[34] = body(1188, 196)
        ctrl = TombEntry()
        self.assertIsNotNone(ctrl.poll(0, s, c, m))
        s.update(camera=dict(x=190, y=12))
        m.update({28: body(210, 240), 36: body(451, 211), 37: body(462, 217)})
        self.assertIn("回身防蛇", ctrl.poll(1, s, c, m)[0])
        m[37] = body(463, 217, 8)
        self.assertNotIn("回身防蛇", ctrl.poll(2, s, c, m)[0])
        s.update(section_signal=5, camera=dict(x=605, y=12))
        c[28]["hp"] = 0
        self.assertIsNotNone(ctrl.poll(3, s, c, m))
        self.assertIsNone(TombEntry().poll(3, s, c, m))
        c[34]["hp"] = 45
        self.assertIsNone(ctrl.poll(4, s, c, m))

    def test_ice_pair_only_leaps_with_snakes_behind_and_both_lanes_clear(self):
        s, c, m = passage()
        s.update(section_signal=3, sprites=[(321, 96, 80, 56, 20, 0, 0x79EAE9),
                                           (360, 129, 80, 56, 20, 0, 0x79ED21)])
        m[28] = body(169, 211, 2, -48)
        controller = TombEntry()
        self.assertEqual(controller.poll(0, s, c, m)[1:], (RIGHT | B, RIGHT | B))
        s["section_signal"] = 4
        for i in range(1, 6):
            key = RIGHT | (B if i < 3 else 0)
            self.assertEqual(controller.poll(i, s, c, m)[1:], (key, key))
        m[37] = body(335, 195, 8, -10)
        self.assertEqual(controller.poll(6, s, c, m)[2], 0)
        m[37] = body(335, 195)
        self.assertNotIn("成排落锤", controller.poll(7, s, c, m)[0])
        s["section_signal"] = 3
        m[28] = body(401, 211, 2, -48)
        self.assertNotIn("成排落锤", TombEntry().poll(0, s, c, m)[0])

    def test_ice_pair_release_pad_before_hopping_and_recheck_after_landing(self):
        s, c, m = passage()
        s.update(camera=dict(x=859, y=33), sprites=[(439, 201, 16, 4, 20, 0, 0x79EE42),
                 (408, 80, 16, 112, 20, 0, 0x79EF1C), (372, 65, 16, 112, 20, 0, 0x79EF1C)])
        c[28]["hp"] = 0
        m.update({36: body(1248, 246), 37: body(1231, 245)})
        controller = TombEntry()
        for f in range(20):
            key = B if 12 <= f < 15 else 0
            self.assertEqual(controller.poll(f, s, c, m)[1:], (key, key))
        m[36] = body(1248, 246, 2, -50)
        self.assertEqual(controller.poll(20, s, c, m)[1:], (RIGHT, 0))
        s["sprites"] = []
        self.assertNotIn("保持前向", controller.poll(22, s, c, m)[0])

    def test_ice_rear_cut_only_uses_followup_after_confirmed_stagger(self):
        s, c, m = passage()
        s["players"][1]["gauge_full"] = 3
        for i in (28, 29):
            c[i] = dict(role=65, form=65, hp=120)
        m.update({28: body(1702, 175, 1, -196), 29: body(1829, 205, 1, -213),
                  36: body(1817, 246), 37: body(1791, 244)})
        controller = TombEntry()
        self.assertEqual(controller.poll(20, s, c, m)[1], UP)
        m.update({28: body(1802, 175, 3), 29: body(1725, 205, 1),
                  36: body(1809, 218), 37: body(1800, 228, 6)})
        for f in range(21, 30):
            self.assertEqual(controller.poll(f, s, c, m)[1], 0)
        m[29] = body(1727, 205, 8)
        for f in range(30, 33):
            self.assertEqual(controller.poll(f, s, c, m)[1], 0)
        self.assertEqual(controller.poll(33, s, c, m)[1], LEFT)
        s["players"][1]["gauge_full"] = 1
        for f in range(34, 41):
            self.assertFalse(controller.poll(f, s, c, m)[1] & B)

    def test_cave_uses_last_spike_not_the_adjacent_row(self):
        s, c, m = passage()
        s["section_signal"] = 5
        c[28]["hp"] = 0
        policy = TombEntry()
        policy.poll(0, s, c, m)
        s.update(camera=dict(x=862, y=16), sprites=[(413, 177, 16, 32, 20, 0, 0x79EF1C)])
        m.update({36: body(1245, 247), 37: body(1242, 247)})
        self.assertEqual(policy.poll(1, s, c, m)[1:], (RIGHT, RIGHT))
        s["sprites"].append((443, 190, 16, 32, 20, 0, 0x79EF1C))
        m.update({36: body(1273, 245), 37: body(1270, 245)})
        for frame in range(2, 48):
            self.assertEqual(policy.poll(frame, s, c, m)[1:], (0, 0))
        s["sprites"][1] = (*s["sprites"][1][:-1], 0x79EF90)
        self.assertEqual(policy.poll(48, s, c, m)[1:], (RIGHT | B, RIGHT | B))

    def test_cave_standby_slot_does_not_hide_nearby_hammer(self):
        s, c, m = passage()
        s.update(section_signal=5, sprites=[(326, 94, 80, 80, 20, 0, 0x79E9D7)])
        c[28].update(role=66, form=66, hp=133)
        m[28] = body(1920, 186)
        self.assertEqual(TombEntry().poll(0, s, c, m)[1:], (RIGHT | C, RIGHT | C))
        for change in (dict(section_signal=4), dict(enemies=[{"slot": 1}]),
                       dict(edge_attacks=[{"slot": 1}]), dict(camera=dict(x=520, y=16))):
            self.assertIsNone(TombEntry().poll(0, dict(s, **change), c, m))
        for marker in (body(420, 186), body(1920, 186, 3), body(1920, 186, 2, -10), {}):
            self.assertIsNone(TombEntry().poll(0, s, c, {**m, 28: marker}))

    def test_cave_guards_first_wave_and_resets_on_new_route(self):
        s, c, m = passage()
        s.update(section_signal=5, camera=dict(x=70, y=16),
                 sprites=[(303, 94, 80, 80, 20, 0, 0x79E9D7)])
        c[28]["hp"] = 0
        policy = TombEntry()
        self.assertEqual(policy.poll(0, s, c, m)[1:], (RIGHT | C, RIGHT | C))
        s["section_signal"] = 4
        self.assertEqual(policy.poll(10, s, c, m)[1:], (RIGHT, RIGHT))
        s.update(section_signal=5, camera=dict(x=175, y=16), sprites=[])
        m[36], m[37] = body(460, 239), body(442, 228)
        self.assertEqual(policy.poll(15, s, c, m)[1:], (RIGHT, RIGHT | DOWN))

    def test_release_for_crane_even_before_banner(self):
        s, c, m = passage()
        policy = TombEntry()
        self.assertEqual(policy.poll(100, s, c, m)[1:], (RIGHT | C, RIGHT | C))
        c[29] = dict(role=44, form=44, hp=704)
        m[29] = body(400, 200, 1, -85)
        self.assertIsNone(policy.poll(101, s, c, m))

    def test_unverified_gear_roster_and_scene(self):
        s, c, m = passage()
        policy = TombEntry()
        for change in (dict(prompt="vote"), dict(phase_byte=4), dict(section_signal=6),
                       dict(pause_combat=True), dict(camera=None), dict(boss={"name": "左慈"}),
                       dict(players={2: s["players"][2]})):
            self.assertIsNone(policy.poll(3, dict(s, **change), c, m))
        self.assertIsNone(policy.poll(4, s, {**c, 38: dict(hp=1)}, m))
        self.assertIsNone(policy.poll(5, s, c, {**m, 28: {}}))
        c[28]["form"] = 71
        self.assertIsNone(policy.poll(6, s, c, m))
        c[28]["form"] = 72
        s["players"][2]["open_panel"] = "items"
        self.assertIsNone(policy.poll(7, s, c, m))
        s["players"][2].update(open_panel=None, weapon_id_hint="0x0242")
        self.assertIsNone(policy.poll(8, s, c, m))

    def test_release_guard_then_hit_and_reset_across_gaps(self):
        s, c, m = passage()
        policy = TombEntry()
        m[28]["vertical_offset"] = -60
        self.assertEqual(policy.poll(20, s, c, m)[1:], (RIGHT, RIGHT))
        m[28]["vertical_offset"] = -25
        for frame in range(21, 55):
            self.assertEqual(policy.poll(frame, s, c, m)[1:], (RIGHT | C, RIGHT | C))
        self.assertEqual(policy.poll(55, s, c, m)[1:], (0, 0))
        self.assertEqual(policy.poll(56, s, c, m)[1:], (RIGHT | A, RIGHT | A))
        self.assertEqual(policy.poll(58, s, c, m)[1:], (RIGHT | C, RIGHT | C))

    def test_weight_uses_each_lane_and_projected_sprite_feet(self):
        s, c, m = passage()
        s.update(camera=dict(x=192, y=16), sprites=[(435, 149, 80, 80, 20, 0, 0x79E9D7)])
        c[28]["hp"] = 0
        m.update({36: body(606, 245), 37: body(605, 208)})
        policy = TombEntry()
        self.assertEqual(policy.poll(0, s, c, m)[1:], (RIGHT | C, RIGHT | DOWN))
        s["sprites"] = []
        self.assertEqual(policy.poll(1, s, c, m)[1:], (0, RIGHT | DOWN))

    def test_spear_releases_direction_after_a_hammer_but_not_after_a_missed_sample(self):
        s, c, m = passage()
        s.update(camera=dict(x=192, y=16), sprites=[(435, 149, 80, 80, 20, 0, 0x79E9D7)])
        m.update({28: body(674, 243, 8, -16), 36: body(603, 245), 37: body(605, 245)})
        policy = TombEntry()
        self.assertEqual(policy.poll(80, s, c, m)[1:], (RIGHT | C, RIGHT | C))
        s["sprites"] = []
        self.assertEqual(policy.poll(81, s, c, m)[1:], (0, 0))
        self.assertEqual(policy.poll(82, s, c, m)[1:], (RIGHT | A, A))
        self.assertEqual(policy.poll(86, s, c, m)[1:], (RIGHT | C, RIGHT | C))

    def test_pin_only_jumps_on_own_lane_and_releases_b(self):
        s, c, m = passage()
        s.update(section_signal=5, camera=dict(x=875, y=16),
                 sprites=[(430, 190, 16, 32, 20, 0, 0x79EE42)])
        c[28]["hp"] = 0
        m.update({36: body(1267, 245), 37: body(1267, 204)})
        policy = TombEntry()
        for frame in range(48):
            self.assertEqual(policy.poll(frame, s, c, m)[1:], (0, RIGHT))
        s["sprites"][0] = (*s["sprites"][0][:-1], 0x79EF1C)
        for frame in range(48, 51):
            self.assertEqual(policy.poll(frame, s, c, m)[1:], (RIGHT | B, RIGHT))
        self.assertEqual(policy.poll(51, s, c, m)[1:], (RIGHT, RIGHT))
        # A later row must have its own wait, even with the same retraction shape.
        for frame in range(52, 69):
            self.assertEqual(policy.poll(frame, s, c, m)[1:], (RIGHT, RIGHT))
        m[36] = body(1367, 245)
        s["camera"]["x"] += 100
        self.assertEqual(policy.poll(69, s, c, m)[1:], (0, RIGHT))

    def test_only_the_late_kongming_skips_the_first_hammer(self):
        s, c, m = passage()
        m.update({28: body(391, 212, 8, -28), 36: body(283, 204), 37: body(283, 205)})
        policy = TombEntry()
        self.assertEqual(policy.poll(100, s, c, m)[1:], (RIGHT | B, RIGHT | C))
        m[36] = body(317, 204)
        self.assertEqual(policy.poll(102, s, c, m)[1:], (RIGHT | C, RIGHT | C))

    def test_earlier_spike_row_uses_next_retraction_phase(self):
        s, c, m = passage()
        s.update(camera=dict(x=862, y=16), sprites=[(443, 190, 16, 32, 20, 0, 0x79EF1C)])
        c[28]["hp"] = 0
        m.update({36: body(1273, 245), 37: body(1270, 245)})
        policy = TombEntry()
        for frame in range(47):
            self.assertEqual(policy.poll(frame, s, c, m)[1:], (0, 0))
        s["sprites"][0] = (*s["sprites"][0][:-1], 0x79EF90)
        self.assertEqual(policy.poll(47, s, c, m)[1:], (RIGHT | B, RIGHT | B))

    def test_rising_spikes_can_show_the_same_drawing(self):
        s, c, m = passage()
        s.update(camera=dict(x=862, y=16), sprites=[(443, 190, 16, 32, 20, 0, 0x79F002)])
        c[28]["hp"] = 0
        m.update({36: body(1273, 245), 37: body(1270, 245)})
        policy = TombEntry()
        for frame in range(43):
            policy.poll(frame, s, c, m)
        for frame, shape in enumerate((0x79EF90, 0x79EEA5, 0x79EF1C, 0x79EF1C), 43):
            s["sprites"][0] = (*s["sprites"][0][:-1], shape)
            self.assertEqual(policy.poll(frame, s, c, m)[1:], (0, 0))
        s["sprites"][0] = (*s["sprites"][0][:-1], 0x79EF90)
        self.assertEqual(policy.poll(47, s, c, m)[1:], (RIGHT | B, RIGHT | B))

    def test_follow_new_positions_and_drop_stale_motion(self):
        s, c, m = passage()
        c[28].update(role=65, form=65, hp=120)
        m[28] = body(260, 191)
        policy = TombEntry()
        keys = [policy.poll(f, s, c, m)[1:] for f in range(7)]
        self.assertEqual(keys[0], (DOWN, DOWN))
        self.assertEqual(keys[6], (LEFT | A, UP | A))
        c[28]["hp"] = 0
        self.assertEqual(policy.poll(7, s, c, m)[1:], (RIGHT, RIGHT))


if __name__ == "__main__":
    unittest.main()
