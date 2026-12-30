"""Offline checks for the surviving Blood Zhao Yun's lane and target."""
import unittest

if __package__:
    from .live_duo import Controller
    from .live_menghuo import LastSpear
    from .pgm import A, B, DOWN, LEFT, RIGHT, UP
    from .test_live_tactics import body, scene
else:
    from live_duo import Controller
    from live_menghuo import LastSpear
    from pgm import A, B, DOWN, LEFT, RIGHT, UP
    from test_live_tactics import body, scene


class LastSpearTests(unittest.TestCase):
    def start(self, slot=3):
        self.rule = LastSpear()
        self.s, self.c, self.m = scene(who=11, seat=2)
        self.s.update(chapter=3, chapter_signal=3, section_signal=4, phase_byte=1, boss=None)
        self.s["players"][2].update(gauge_full=1, weapon_id_hint="0x0243")
        self.c[37]["hp"] = 1
        self.c[28] = dict(role=32, form=32, hp=0)
        self.c[27+slot] = dict(role=41, form=41, hp=80)
        self.m[27+slot] = body(180, 198)
        self.s["enemies"][0]["slot"] = slot

    def call(self, f, guard=()):
        reply = self.rule.poll(f, self.s, self.c, self.m, self.s["players"],
                               self.s["enemies"], guard)
        return reply[0] if reply is not None else None

    def test_spear_tip_uses_the_turn_as_a_clock_and_rechecks_the_lane(self):
        for first in (13, 44, 78):
            self.start()
            self.c[30]["hp"] = 119
            self.c[37]["hp"] = 9
            self.m[30].update(world_x=249, world_y=190)
            self.assertEqual(self.call(first), 0)
            self.assertEqual(self.call(first+1), A)
            self.assertIsNone(self.call(first+2, {2}))
            self.m[30]["world_y"] += 48
            self.assertIsNone(self.call(first+3))
            self.m[30].update(world_x=232, world_y=190, mode=8)
            self.c[30]["hp"] = 32
            self.assertEqual(self.call(first+7), A)
            self.m[30]["mode"] = 3
            self.assertNotEqual(self.call(first+8), A)

    def test_boss_can_be_in_another_slot_even_after_nameplate_is_gone(self):
        for slot in (2, 3, 8):
            self.start(slot)
            self.assertEqual(self.call(8), LEFT)
            self.s["sprites"][0][5] = 1
            self.assertEqual(self.call(9), LEFT)
            self.assertEqual(self.call(10), LEFT)
            self.assertEqual(self.call(11), LEFT)
            self.assertEqual(self.call(12), RIGHT | B)
            self.s["players"][2]["gauge_full"] = 0
            self.assertIsNone(self.call(13))

    def test_spend_one_bar_to_intercept_a_grounded_approach(self):
        self.start()
        self.c[37]["hp"] = 23
        self.c[30]["hp"] = 151
        self.m[30].update(world_x=self.m[37]["world_x"]+104, world_y=self.m[37]["world_y"]+9)
        self.assertIsNone(self.call(1, {2}))
        for row, key, val in ((self.c[37], "hp", 40), (self.m[30], "mode", 8),
                              (self.m[30], "world_x", self.m[37]["world_x"]+135),
                              (self.s["players"][2], "weapon_id_hint", "0x0242"),
                              (self.s["players"][2], "gauge_full", 2)):
            prior, row[key] = row[key], val
            self.assertIsNone(self.call(2), (key, val))
            row[key] = prior
        self.assertEqual([self.call(f) for f in range(3, 8)], [LEFT]*4 + [RIGHT | B])

    def test_last_hit_from_long_range_requires_reserve_and_a_clear_lane(self):
        self.start()
        self.m[30].update(world_x=305, world_y=198)
        self.assertIsNone(self.call(6))
        self.s["players"][2]["gauge_full"] = 4
        self.s["enemies"].append({"slot": 4})
        self.m[31] = body(201, 187)
        self.assertIsNone(self.call(7))
        self.m[31]["world_y"] += 50
        self.assertEqual([self.call(f) for f in range(8, 15)],
                         [DOWN]*3 + [DOWN | RIGHT]*3 + [RIGHT | B])

    def test_reach_uses_the_forward_wave_only_from_a_safe_distance(self):
        self.start()
        self.c[30]["hp"] = 222
        self.assertIsNone(self.call(1))
        self.m[30]["world_x"] = 290
        self.assertIsNone(self.call(2))
        self.m[30].update(world_x=255, mode=8)
        self.c[37]["hp"] = 20
        self.assertIsNone(self.call(3))
        self.c[37]["hp"] = 8
        keys = [self.call(f) for f in range(4, 11)]
        self.assertEqual(keys, [DOWN]*3 + [DOWN | RIGHT]*3 + [RIGHT | B])

    def test_ordinary_counter_does_not_take_over_recruitment_or_respawn(self):
        self.start()
        ctrl = Controller()
        self.assertEqual(ctrl.decide(1, self.s, self.c, self.m), (0, LEFT))
        self.assertIn("猛龙出闸", ctrl.label)
        pair = self.s["players"].copy()
        self.s["players"][1] = dict(lives_with_current=2)
        self.assertIsNone(ctrl.last_spear.poll(2, self.s, self.c, self.m, pair, self.s["enemies"], {}))
        self.s["players"].pop(1)
        recruiter = Controller(recruit_zhang_he=True)
        recruiter.decide(1, self.s, self.c, self.m)
        self.assertIsNone(recruiter.last_spear.frame)

    def test_yield_to_other_route_or_living_partner(self):
        for reason in ("guard", "dialogue", "handoff", "ally", "other", "form", "air",
                       "nameplate", "partner", "second_boss", "revive", "identity", "hidden"):
            with self.subTest(reason=reason):
                self.start()
                if reason == "dialogue":
                    self.s["prompt"] = "dialogue"
                elif reason == "handoff":
                    self.c[28]["hp"] = 1
                elif reason == "ally":
                    self.c[36] = dict(role=5, hp=12)
                elif reason == "other":
                    self.s["chapter"] = 5
                elif reason == "form":
                    self.c[37]["form"] = 33
                elif reason == "air":
                    self.m[37]["vertical_offset"] = -1
                elif reason == "nameplate":
                    self.s["boss"] = dict(name="张郃")
                elif reason == "partner":
                    self.s["players"][1] = dict(lives_with_current=2)
                elif reason == "second_boss":
                    self.s["second_boss"] = dict(name="张郃")
                elif reason == "revive":
                    self.s["players"][2]["lives_with_current"] = 2
                elif reason == "identity":
                    self.c[30]["form"] = 42
                elif reason == "hidden":
                    self.s["enemies"] = []
                self.assertIsNone(self.call(5, {2: 0} if reason == "guard" else ()))

    def test_only_counter_with_a_clear_front_line_and_cancel_on_interruption(self):
        for reason in ("lane", "health", "weapon", "cross", "distant", "high", "bar", "guard", "gap"):
            with self.subTest(reason=reason):
                self.start()
                self.assertEqual(self.call(10), LEFT)
                if reason == "lane":
                    self.s["enemies"].append(dict(slot=1))
                    self.c[28].update(role=56, form=56, hp=30)
                    self.m[28] = body(158, 195)
                elif reason == "health":
                    self.c[30]["hp"] -= 5
                elif reason == "weapon":
                    self.s["players"][2]["weapon_id_hint"] = "0x0242"
                elif reason == "cross":
                    self.m[30]["world_x"] = 105
                elif reason == "distant":
                    self.m[30]["world_y"] += 20
                elif reason == "high":
                    self.m[30]["vertical_offset"] = -25
                elif reason == "bar":
                    self.s["players"][2]["gauge_full"] = 0
                self.assertIsNone(self.call(12 if reason == "gap" else 11, {2: 0} if reason == "guard" else ()))
                self.assertIsNone(self.call(14))

    def test_jump_and_melee_onsets_use_different_distances_and_keep_escape_room(self):
        self.start()
        self.m[30].update(world_x=430, mode=6, vertical_offset=-32)
        self.assertEqual(self.call(1), UP)
        self.m[30].update(mode=3, vertical_offset=0)
        self.assertIsNone(self.call(2))
        self.m[30].update(world_x=240, world_y=181)
        self.assertEqual(self.call(3), DOWN)
        self.s["players"][2]["lane_y"] = 208
        self.assertEqual(self.call(4), UP)
        self.m[30]["world_y"] = 154
        self.assertEqual(self.call(5), 0)
        self.m[30]["world_y"] = 121
        self.assertIsNone(self.call(6))


if __name__ == "__main__":
    unittest.main()
