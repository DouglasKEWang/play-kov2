"""Zhou Tai's exit, the two-sided ambush and the eagle approach."""
import unittest

if __package__:
    from .live_duo_weapons import WeaponRoutes
    from .live_hidden_guard import hidden_guards
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from .test_live_duo_weapons import game
else:
    from live_duo_weapons import WeaponRoutes
    from live_hidden_guard import hidden_guards
    from pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from test_live_duo_weapons import game


class Street(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = game(chapter=5, phase=1)
        self.route = WeaponRoutes()
        self.one, self.two = self.s["players"].values()
        self.one.update(weapon_id_hint="0x0262", gauge_full=0)
        self.two.update(gauge_full=4)
        self.c[37]["hp"] = 75
        self.m[36].update(world_x=72, world_y=406)
        self.m[37].update(world_x=142, world_y=409, mode=6, vertical_offset=-24)
        self.s.update(camera=dict(x=0, y=217))
        self.foe(28, 59, 72, 407, mode=8)

    def foe(self, slot, role, x, y, mode=2, z=0):
        self.c[slot] = dict(role=role, hp=55 if role != 70 else 12)
        self.m[slot] = dict(world_x=x, world_y=y, mode=mode, vertical_offset=z)

    def order(self, f):
        return self.route.poll(f, self.s, self.c, self.m)

    def test_only_a_grounded_archer_on_the_same_line_starts_the_diagonal(self):
        self.foe(30, 60, 399, 402, mode=3, z=-42)
        self.assertIsNone(self.order(3))
        self.m[30].update(world_y=370, vertical_offset=0)
        self.assertIsNone(self.order(4))
        self.m[30]["world_y"] = 402
        self.assertEqual(self.order(5)[0], (RIGHT | DOWN, 0))
        self.assertEqual(self.order(29)[0], (RIGHT | DOWN, 0))
        self.assertIsNone(self.order(30))

    def test_guard_the_recovering_enemy_only_when_the_spear_faces_him(self):
        self.m[36].update(world_x=80, world_y=408, mode=3)
        self.m[37].update(world_x=81, world_y=417, mode=2, vertical_offset=0)
        self.assertIsNone(self.order(1))
        self.s["sprites"][1] = (0, 0, 64, 64, 1, 1, 0)
        self.assertEqual(self.order(2)[0], (A, LEFT | C))
        self.s["transition"] = "scene"
        self.assertIsNone(self.order(3))

    def test_release_a_stuck_wheel_before_closing_it_without_using_the_selected_item(self):
        self.s["section_signal"] = 2
        self.one.update(open_panel="items", panel_closed=False)
        self.assertEqual([self.order(f)[0] for f in range(12, 18)], [(0, 0)]*5 + [(C, 0)])
        self.one.update(open_panel=None, panel_closed=True)
        self.assertIsNone(self.order(18))

    def test_second_guard_enters_sword_and_spear_reach(self):
        self.s["section_signal"] = 2
        self.m[36].update(world_x=868, world_y=378, mode=3)
        self.m[37].update(world_x=762, world_y=402, mode=2, vertical_offset=0)
        self.foe(29, 59, 908, 396)
        self.assertIsNone(self.order(19))
        self.m[29]["world_y"] = 393
        self.assertEqual(self.order(20)[0], (A, DOWN))
        self.assertEqual(self.order(24)[0], (A, UP | A))
        self.assertIsNone(self.order(34))

    def test_incoming_guard_requires_a_free_sword_and_a_recovering_spear(self):
        self.s["section_signal"] = 2
        self.m[36].update(world_x=869, world_y=395, mode=6)
        self.m[37].update(world_x=855, world_y=426)
        self.foe(28, 59, 1000, 392, mode=3)
        self.foe(29, 61, 824, 439)
        self.assertIsNone(self.order(40))
        self.m[36]["mode"] = 2
        self.assertEqual(self.order(41)[0], (RIGHT | C, 0))
        self.assertIsNone(self.order(66))

    def test_split_above_the_left_pair_and_below_the_right_guard(self):
        self.s["section_signal"] = 2
        self.m[36].update(world_x=930, world_y=384)
        self.m[37].update(world_x=985, world_y=387, mode=2, vertical_offset=0)
        self.foe(28, 59, 1097, 415)
        self.foe(29, 61, 832, 392, mode=8, z=-7)
        self.foe(30, 61, 645, 375)
        for i in (28, 29, 30):
            self.c[i]["hp"] = 0
            self.assertIsNone(self.order(i))
            self.c[i]["hp"] = 55
        self.m[28]["world_y"] = 394
        self.assertIsNone(self.order(31))
        self.m[28]["world_y"] = 415
        self.assertEqual(self.order(32)[0], (UP, DOWN))
        self.assertEqual(self.order(43)[0], (UP, DOWN))
        self.assertEqual(self.order(44)[0], (UP, RIGHT | C))
        self.assertEqual(self.order(54)[0], (UP, RIGHT | C))
        self.assertIsNone(self.order(55))

    def lead(self):
        self.s.update(section_signal=2, camera=dict(x=950, y=180))
        self.m[36].update(world_x=1154, world_y=333)
        self.m[37].update(world_x=1154, world_y=358, mode=2, vertical_offset=0)
        self.foe(28, 70, 1732, 300, mode=1, z=-90)

    def test_no_meter_is_needed_to_intercept_a_single_leading_eagle(self):
        self.lead()
        self.two["weapon_id_hint"] = "0x025C"
        self.assertIsNone(self.order(2))
        self.two["weapon_id_hint"] = "0x0243"
        self.assertEqual(self.order(3)[0], (UP | RIGHT, UP | RIGHT))
        self.m[28].update(world_x=1220, world_y=334, mode=2)
        for frame in range(4, 8):
            self.assertEqual(self.order(frame)[0][0], DOWN)
        self.assertEqual(self.order(8)[0][0], UP | A)

    def test_duo_street_does_not_take_control_in_a_larger_party(self):
        self.lead()
        for extra in ((3,), (4,), (3, 4)):
            with self.subTest(extra=extra):
                party = dict(self.s["players"])
                bodies, actors = self.m.copy(), self.c.copy()
                for seat in extra:
                    party[seat] = dict(self.one, character_id=seat)
                    actors[35+seat] = dict(role=seat, form=seat, hp=32)
                    bodies[35+seat] = dict(self.m[36])
                group = dict(self.s, players=party)
                self.assertIsNone(self.route.poll(4, group, actors, bodies))
                self.assertFalse(hasattr(self.route.turtle, "lead_bird"))
        self.assertEqual(self.order(5)[0], (UP | RIGHT, UP | RIGHT))

    def test_unseen_guard_frozen_in_midair_cannot_hide_the_leader(self):
        self.lead()
        self.foe(33, 59, 872, 228, mode=8, z=-18)
        for frame in range(75):
            self.assertIsNone(self.order(frame))
        self.assertEqual(self.order(75)[0], (UP | RIGHT, UP | RIGHT))
        self.s["edge_attacks"] = [dict(slot=6)]
        self.assertIsNone(self.order(76))

    def test_movement_or_landing_keeps_a_hidden_guard_in_the_fight(self):
        self.lead()
        self.foe(33, 59, 872, 228, mode=8, z=-18)
        for frame in range(160):
            if frame == 64:
                self.m[33]["vertical_offset"] = -6
            if frame == 104:
                self.m[33]["vertical_offset"] = 0
            self.assertIsNone(self.order(frame))

    def test_unseen_grounded_hit_must_stay_far_from_both_players(self):
        self.lead()
        self.foe(33, 59, 758, 209, mode=8)
        self.c[33].update(form=59, hp=5)
        self.m[37]["world_x"] = 978
        for frame in range(82):
            self.assertFalse(hidden_guards(self.route.turtle, self.s, self.c, self.m))
        self.m[37]["world_x"] = 1154
        self.assertEqual(self.order(82)[0], (UP | RIGHT, UP | RIGHT))
        self.c[33]["hp"] = 4
        self.assertIsNone(self.order(83))

    def test_upper_sign_required_even_after_the_boat_guard_is_excluded(self):
        self.s.update(section_signal=3, camera=dict(x=1600, y=72))
        self.c[28]["hp"] = 0
        self.foe(33, 59, 758, 209, mode=8)
        self.m[36].update(world_x=1910, world_y=236)
        self.m[37].update(world_x=1874, world_y=248, mode=2, vertical_offset=0)
        for frame in range(80):
            self.assertIsNone(self.order(frame))
        self.s["sprites"].append((277, 102, 48, 49, 7, 2, 0x56819A))
        self.assertEqual(self.order(80)[0], (UP, RIGHT))
        self.s["edge_attacks"] = [dict(slot=6)]
        self.assertIsNone(self.order(81))
        self.s["edge_attacks"].clear()
        self.assertIsNone(self.order(82))

    def test_a_second_soldier_is_not_discarded_with_the_old_spear_guard(self):
        self.lead()
        self.foe(33, 59, 758, 209, mode=8)
        self.foe(31, 61, 1124, 343)
        for frame in range(80):
            self.assertIsNone(self.order(frame))
        self.c[31]["hp"] = 0
        self.assertEqual(self.order(80)[0], (UP | RIGHT, UP | RIGHT))

    def test_hidden_guard_returns_on_motion_shape_or_visibility_changes(self):
        self.foe(33, 59, 758, 209, mode=8)
        self.c[33].update(form=59, hp=5)
        for change in ("moved", "standing", "transformed", "visible"):
            self.m[33].update(world_x=758, mode=8)
            self.c[33]["form"] = 59
            for frame in range(76):
                result = hidden_guards(self.route.turtle, self.s, self.c, self.m)
            self.assertEqual(result, {33}, change)
            if change == "moved":
                self.m[33]["world_x"] += 1
            elif change == "standing":
                self.m[33]["mode"] = 2
            elif change == "transformed":
                self.c[33]["form"] = 61
            else:
                self.s["enemies"] = [dict(slot=6)]
            self.assertFalse(hidden_guards(self.route.turtle, self.s, self.c, self.m), change)

    def test_wait_below_the_upper_pair_then_jump_only_on_the_threatened_lane(self):
        self.lead()
        self.order(0)
        self.m[36].update(world_x=1253, world_y=358)
        self.m[37].update(world_x=1227, world_y=362)
        self.foe(29, 70, 1550, 263, z=-90)
        self.foe(28, 70, 1610, 278, z=-90)
        self.assertEqual(self.order(1)[0], (0, 0))
        self.s["sprites"].append((305, 123, 16, 10, 5, 1, 0x5E1B47))
        self.assertEqual(self.order(2)[0], (B, 0))
        self.c[28]["hp"] = self.c[29]["hp"] = 0
        self.assertEqual(self.order(3)[0], (B, RIGHT))
        self.s["sprites"].pop()
        self.assertIsNone(self.order(37))

    def test_split_flock_brings_the_isolated_spear_back_toward_the_sword(self):
        self.lead()
        self.order(0)
        self.m[36].update(world_x=1273, world_y=362)
        self.m[37].update(world_x=1465, world_y=306)
        self.foe(29, 70, 1550, 263, z=-90)
        self.foe(30, 70, 1240, 360, z=-90)
        self.assertEqual(self.order(1)[0][1], DOWN)
        self.m[37].update(world_x=1365)
        self.assertNotEqual(self.order(2)[0][1], DOWN)

    def test_leave_the_spear_on_the_last_bird_when_both_feet_would_clip(self):
        self.lead()
        self.order(0)
        self.s["camera"]["y"] = 208
        self.m[36].update(world_x=1162, world_y=432)
        self.m[37].update(world_x=1159, world_y=415)
        self.foe(28, 70, 1071, 435, z=-90)
        self.assertEqual(self.order(1)[0], (UP, DOWN))
        self.m[28]["world_y"] = 424
        self.assertNotEqual(self.order(2)[0][0], UP)
