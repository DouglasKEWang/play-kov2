"""Only current visible ground anchors or calibrated attack poses can claim a seat."""
import unittest

if __package__:
    from . import reactions
    from .pgm import C, DOWN, LEFT, RIGHT, UP
    from .test_live_chain import scene, foot
else:
    import reactions
    from pgm import C, DOWN, LEFT, RIGHT, UP
    from test_live_chain import scene, foot


class AirDefense(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m, self.p, self.e = scene(target=32, gap=15)
        self.m[28] = foot(185, 160, 3, -178)
        self.s["sprites"].append([185, 144, 32, 19, 5, 0, 0x5E384F])
        self.guard = reactions.Defense()

    def poll(self, f=10):
        return self.guard.poll(f, self.s, self.c, self.m)

    def test_no_name_or_chapter_requirement_for_a_real_lock(self):
        for role in (26, 32, 35, 52, 80):
            self.c[28].update(role=role, form=role)
            self.s["chapter"] = self.s["chapter_signal"] = 5
            self.s["enemies"].clear()
            self.assertEqual(self.poll(), {1: DOWN})
            self.assertIn("红标", self.guard.reasons[1])

    def test_enemy_slot_seven_and_four_independent_seats(self):
        self.c[34], self.m[34] = self.c.pop(28), self.m.pop(28)
        for i, (x, y) in enumerate(((60, 160), (185, 215), (190, 166)), 2):
            self.s["players"][i] = dict(self.p, center_x=x, lane_y=y)
            self.c[35+i], self.m[35+i] = self.c[36].copy(), foot(x, y)
        self.assertEqual(self.poll(), {1: DOWN, 4: DOWN})
        self.s["sprites"].pop()
        self.s["players"][4]["open_panel"] = "item"
        self.assertEqual(self.poll(11), {1: DOWN})
        self.c[34]["hp"] = 0
        self.assertEqual(self.poll(12), {})

    def test_mark_at_arena_edge_turns_once_per_blocked_seat(self):
        # Challenge Zhang He: the upper walk limit here is Y=168.
        self.m[28] = foot(133, 168, 3, -228)
        self.s["sprites"][-1][:2] = [133, 152]
        for seat in range(1, 5):
            self.s["players"][seat] = dict(self.p, center_x=133, lane_y=168)
            self.c[35+seat] = self.c[36].copy()
            self.m[35+seat] = foot(133, 168)
        for i in range(15):
            # Two heroes are making progress. The other two are at the wall.
            for seat in (2, 3):
                self.m[35+seat]["world_y"] = 168 - i
            turn = UP if i < 4 else DOWN
            self.assertEqual(self.poll(10+i), {1: turn, 2: UP, 3: UP, 4: turn})
            if not i:
                self.s["sprites"].pop()

    def test_attack_recovery_and_interruption_do_not_count_as_stuck(self):
        self.m[36]["mode"] = 3
        for f in range(10, 17):
            self.assertEqual(self.poll(f), {1: DOWN})
        self.m[36]["mode"] = 2
        for f in range(17, 21):
            self.assertEqual(self.poll(f), {1: DOWN})
        self.p["open_panel"] = "item"
        self.assertEqual(self.poll(21), {})
        self.p["open_panel"] = None
        self.assertEqual(self.poll(22), {1: DOWN})

    def test_new_lock_or_room_discards_the_previous_turn(self):
        for change in ("slot", "room", "position"):
            with self.subTest(change=change):
                self.setUp()
                for f in range(10, 14):
                    self.assertEqual(self.poll(f), {1: DOWN})
                self.assertEqual(self.poll(14), {1: UP})
                if change == "slot":
                    self.c[29], self.m[29] = self.c.pop(28), self.m.pop(28)
                elif change == "room":
                    self.s["chapter"] += 1
                else:
                    self.s["sprites"][-1][0] += 8
                    self.m[28]["world_x"] += 8
                self.assertEqual(self.poll(15), {1: DOWN})

    def test_blink_invalidated_by_source_or_room(self):
        for mutation in ("mode", "role", "phase", "gap", "prompt"):
            self.setUp()
            self.poll()
            self.s["sprites"].pop()
            self.m[28]["vertical_offset"] = -90  # no independent high jump warning
            if mutation == "mode":
                self.m[28]["mode"] = 8
            elif mutation == "role":
                self.c[28]["role"] = 45
            elif mutation == "phase":
                self.s["phase_byte"] = 1
            elif mutation == "prompt":
                self.s["prompt"] = "dialogue"
            self.assertEqual(self.poll(12 if mutation == "gap" else 11), {})
            self.assertFalse(self.guard.air.locks)

    def test_dont_wait_inside_another_visible_charge(self):
        self.s["sprites"].pop()
        x, y = self.m[36]["world_x"], self.m[36]["world_y"]
        self.c[30] = dict(role=41, form=41, hp=352)
        self.m[30] = foot(x+180, y-15, 3)
        self.s["enemies"].append(dict(self.e, slot=3))
        self.assertEqual(self.poll(), {1: 0})
        self.m[30]["world_x"] -= 6
        self.assertEqual(self.poll(11), {1: DOWN})
        self.m[30]["world_x"] += 6
        self.assertEqual(self.poll(12), {1: 0})

    def test_finish_the_swing_before_guarding_a_rush(self):
        self.s["sprites"].pop()
        self.e["shape"] = 0x2FBF51
        self.m[28] = foot(self.m[36]["world_x"] + 98, self.m[36]["world_y"], 3)
        self.m[36]["mode"] = 3
        self.assertEqual(self.poll(), {1: 0})
        self.m[36]["mode"] = 2
        self.assertEqual(self.poll(11), {1: RIGHT | C})

    def test_high_jump_without_anchor_reserves_but_does_not_guess_a_side(self):
        self.s["sprites"].pop()
        self.assertEqual(self.poll(), {1: 0})
        self.assertFalse(self.guard.air.locks)
        self.assertNotIn("红标", self.guard.reasons[1])

    def test_ground_splash_and_diagonal_dive_are_separate(self):
        self.s["sprites"].pop()
        self.c[28].update(role=26, form=26)
        self.m[28] = foot(50, 168, 3, -49)
        self.e["shape"] = 0x25CDAB
        self.assertEqual(self.poll(), {1: DOWN})
        self.assertFalse(self.guard.air.active)
        self.assertIn("跳劈", self.guard.reasons[1])
        self.m[36]["world_y"] = 200
        self.p["lane_y"] = 200
        self.assertEqual(self.poll(11), {1: 0})
        self.m[28]["mode"] = 8
        self.assertEqual(self.poll(12), {})

    def test_charge_turns_into_a_lane_change_only_with_its_startup(self):
        self.s["sprites"].pop()
        self.c[28].update(role=52, form=52)
        self.m[28] = foot(311, 171, 3, 0)
        self.e["shape"] = 0x48DB09
        self.assertEqual(self.poll(), {1: UP})
        self.assertIn("压枪", self.guard.reasons[1])

    def test_no_ghost_red_marker_or_wrong_camera(self):
        self.c[28].update(role=52, form=52)
        self.s["camera"]["x"] += 39
        self.assertEqual(self.poll(), {})
        self.s["camera"]["x"] -= 39
        self.m[28]["vertical_offset"] = 0
        self.assertEqual(self.poll(), {})
        self.m[28]["vertical_offset"] = -132
        self.s["sprites"][-1][4] = 8
        self.assertEqual(self.poll(), {})

    def test_delayed_mark_after_attack_offscreen(self):
        self.s["sprites"].pop()
        self.s["edge_attacks"], self.s["enemies"] = self.s["enemies"], []
        self.e["shape"] = 0x2FC193
        self.m[28] = foot(365, 160, 3)
        self.assertEqual(self.poll(), {1: 0})
        self.s["edge_attacks"] = []
        self.m[28]["vertical_offset"] = -238
        for f in range(11, 78):
            self.assertEqual(self.poll(f), {1: 0})
        self.m[28]["world_x"] = 173
        self.s["sprites"].append([173, 144, 32, 19, 5, 0, 0x5E384F])
        self.assertEqual(self.poll(78), {1: DOWN})
        self.assertIn("红标", self.guard.reasons[1])

    def test_unmarked_ganning_does_not_impersonate_a_lock(self):
        self.c[28].update(role=35, form=35)
        self.m[28] = foot(193, 174, 3, -9)
        self.s["sprites"].pop()
        self.assertEqual(self.poll(), {})
        self.e["shape"] = 0x32FD79
        self.assertEqual(self.poll(), {1: UP})
        self.assertNotIn("红标", self.guard.reasons[1])
        self.assertFalse(self.guard.air.active)
        self.m[36]["vertical_offset"] = -3
        self.assertEqual(self.poll(11), {})

    def test_melee_requires_facing_startup_and_living_source(self):
        self.c[28].update(role=58, form=58)
        self.m[28] = foot(233, mode=3)
        self.assertEqual(self.poll(), {1: RIGHT | C})
        self.m[28]["world_x"] = 112
        self.assertEqual(self.poll(11), {})
        self.s["sprites"][1][5] = 0
        self.assertEqual(self.poll(12), {1: LEFT | C})
        self.c[28]["hp"] = 0
        self.assertEqual(self.poll(13), {})

    def test_no_more_alignment_during_diagonal_sweep(self):
        self.m[28] = foot(125, 191, 3)
        self.e["shape"] = 0x2FB0C6
        self.assertEqual(self.poll(), {1: 0})
        self.m[28]["world_y"] = 170
        self.assertEqual(self.poll(11), {1: UP})

    def test_xiahou_leap_has_no_host_group(self):
        self.s["boss"] = {"name": "夏侯惇"}
        self.c[28].update(role=29, form=29)
        self.m[28] = foot(256, 160, 3, -6)
        self.e["is_boss"] = True
        self.assertEqual(self.poll(), {})
        self.assertEqual(self.guard.poll(11, self.s, self.c, self.m, rematch=True), {1: UP})
