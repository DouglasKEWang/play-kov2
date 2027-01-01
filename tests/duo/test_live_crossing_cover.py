"""Replay the opening cavalry geometry without an emulator."""
import unittest

if __package__:
    from .live_crossing_cover import CrossingCover
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from .test_live_duo import pair
else:
    from live_crossing_cover import CrossingCover
    from pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from test_live_duo import pair


class OpeningRiders(unittest.TestCase):
    def setUp(self):
        self.cover = CrossingCover()
        s, c, m = self.s, self.c, self.m = pair()
        s.update(chapter=4, chapter_signal=4, section_signal=5, boss=None,
                 camera=dict(x=0, y=16), enemies=[dict(slot=i) for i in range(1, 5)])
        s["players"][1].update(panel_closed=True, lives_with_current=2, gauge_full=1)
        self.p = s["players"][2]
        self.p.update(panel_closed=True, weapon_id_hint="0x0243", lives_with_current=2, gauge_full=2)
        s["sprites"][0][5] = 1
        c[36]["hp"], c[37]["hp"] = 34, 20
        m[36].update(world_x=349, world_y=167, vertical_offset=0)
        m[37].update(world_x=341, world_y=173, vertical_offset=0)
        for j, (x, y, mode) in enumerate(((116, 180, 2), (15, 151, 1), (12, 200, 1), (9, 177, 1)), 28):
            c[j] = dict(role=52, hp=93)
            m[j] = dict(world_x=x, world_y=y, mode=mode, vertical_offset=0)

    def poll(self, f=1, keys=(LEFT, LEFT), **kwargs):
        return self.cover.poll(f, self.s, self.c, self.m, keys, **kwargs)

    def test_do_not_walk_back_into_the_surviving_rider(self):
        self.s.update(section_signal=0)
        self.m[29].update(world_x=417, world_y=154, mode=3)
        self.assertEqual(self.poll(keys=(A, UP | RIGHT))[0], (A, 0))
        self.assertIsNone(self.poll(keys=(0, UP), guarded={2: UP}))
        self.assertIsNone(self.poll(keys=(0, UP | A)))
        self.assertIsNone(self.poll(keys=(0, UP), busy=True))
        self.m[29].update(mode=2)
        self.assertIsNone(self.poll(keys=(0, UP)))
        self.m[29].update(mode=3, world_x=291)
        self.assertIsNone(self.poll(keys=(0, UP)))

    def test_one_sweep_leaves_partner_guard_and_confirmation_frames_intact(self):
        pads = []
        for age in range(9):
            if age == 7:
                self.p["gauge_full"] = 1
                self.m[37]["mode"] = 6
            pad, note = self.poll(100+age, (LEFT | C, 0), guarded={1: LEFT | C})
            self.assertEqual(pad[0], LEFT | C)
            self.assertIn("日月双华", note)
            self.assertEqual(self.cover.casting, (100, LEFT, "236B", (1, 2, 3, 4)))
            pads.append(pad[1])
        self.assertEqual(pads, [DOWN]*3 + [DOWN | LEFT]*3 + [LEFT | B]*3)
        self.assertIsNone(self.poll(109))
        self.assertIsNone(self.cover.casting)
        self.p["gauge_full"], self.m[37]["mode"] = 2, 2
        self.assertIsNone(self.poll(110))

    def test_does_not_take_the_last_bar_or_overwrite_another_action(self):
        for obj, key, bad in (
                (self.p, "gauge_full", 1), (self.p, "weapon_id_hint", "0x025C"),
                (self.p, "character_id", 2), (self.p, "panel_closed", False),
                (self.c[37], "form", 1), (self.m[37], "vertical_offset", -1),
                (self.s["players"][1], "open_panel", "items"),
                (self.s, "chapter", 3), (self.s, "phase_byte", 1),
                (self.s, "section_signal", 2), (self.s, "boss", dict(name="甘宁")),
                (self.s, "prompt", "dialogue"), (self.s["camera"], "x", 410),
                (self.s["sprites"][0], 5, 0)):
            with self.subTest(key=key, bad=bad):
                old, obj[key] = obj[key], bad
                self.assertIsNone(self.poll())
                obj[key] = old
        self.assertIsNone(self.poll(busy=True))
        self.assertIsNone(self.poll(guarded={2: 0}))
        for key in (A, B, C | RIGHT):
            self.assertIsNone(self.poll(keys=(0, key)))
        self.c[34] = dict(role=29, hp=540)
        self.assertIsNone(self.poll())

    def test_no_rear_duplicates_out_of_view_bodies_or_single_file_scraps(self):
        for obj, key, bad in (
                (self.s["enemies"][3], "slot", 1), (self.m[31], "world_x", 65534),
                (self.m[31], "world_x", 379), (self.m[28], "world_x", 115),
                (self.m[28], "world_y", 207), (self.m[29], "world_x", 110),
                (self.m[30], "vertical_offset", -5), (self.c[30], "role", 60),
                (self.m[28], "mode", 1), (self.c[28], "hp", 24)):
            with self.subTest(key=key, bad=bad):
                old, obj[key] = obj[key], bad
                self.assertIsNone(self.poll())
                obj[key] = old
        self.assertEqual(self.poll()[0][1], DOWN)

    def test_last_lives_shift_lanes_without_spending_the_last_bar(self):
        self.s["section_signal"] = 0
        self.s["players"][1].update(lives_with_current=1, gauge_full=2)
        self.p.update(lives_with_current=1, gauge_full=1)
        self.c[36]["hp"], self.c[37]["hp"] = 25, 27
        for age, y in enumerate((173, 174, 175, 176, 178, 179, 180, 181)):
            self.m[37]["world_y"] = y
            if age >= 6:
                self.s["camera"]["x"] = 8
            first = RIGHT | B if age >= 6 else RIGHT
            pad, label = self.poll(age, (first, LEFT))
            self.assertEqual(pad, (first, DOWN if age < 4 else DOWN | LEFT))
            self.assertIn("错线", label)
            self.assertIsNone(self.cover.casting)
        self.assertIsNone(self.poll(8))

    def test_no_lane_change_for_mixed_lives_or_when_guard_is_needed(self):
        self.s["section_signal"] = 0
        self.s["players"][1]["gauge_full"] = 2
        self.p.update(lives_with_current=1, gauge_full=1)
        self.c[36]["hp"] = 25
        self.assertIsNone(self.poll(0))
        self.s["players"][1]["lives_with_current"] = 1
        self.assertEqual(self.poll(1)[0], (LEFT, DOWN))
        self.assertIsNone(self.poll(2, guarded={2: LEFT | C}))
        self.assertIsNone(self.poll(3))

    def test_recheck_just_before_b_and_drop_stale_or_interrupted_turns(self):
        for reason in ("gap", "hurt", "guard", "enemy", "turn", "life", "meter", "busy"):
            with self.subTest(reason=reason):
                self.setUp()
                for f in range(6):
                    self.assertFalse(self.poll(f)[0][1] & B)
                if reason == "hurt":
                    self.c[37]["hp"] -= 1
                if reason == "enemy":
                    self.s["enemies"].pop()
                if reason == "turn":
                    self.s["sprites"][0][5] = 0
                if reason == "life":
                    self.p["lives_with_current"] = 1
                if reason == "meter":
                    self.p["gauge_full"] = 1
                self.assertIsNone(self.poll(7 if reason == "gap" else 6,
                                            guarded={2: LEFT | C} if reason == "guard" else (),
                                            busy=reason == "busy"))
                self.assertIsNone(self.cover.casting)


if __name__ == "__main__":
    unittest.main()
