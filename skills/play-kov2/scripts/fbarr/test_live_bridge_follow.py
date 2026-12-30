"""The optional Zhang He follow-up must not start or spend on weak evidence."""

import copy
import unittest

if __package__:
    from .live_bridge_follow import Follow, FORMATION, PHOENIX
    from .live_combo import Relay
    from .pgm import LEFT, RIGHT, UP, DOWN, A, B
    from .test_live_tactics import body, scene
else:
    from live_bridge_follow import Follow, FORMATION, PHOENIX
    from live_combo import Relay
    from pgm import LEFT, RIGHT, UP, DOWN, A, B
    from test_live_tactics import body, scene


class FollowTest(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = scene(who=5)
        second, c2, _ = scene(seat=2)
        self.one = self.s["players"][1]
        self.two = self.s["players"][2] = second["players"][2]
        self.one.update(weapon_id_hint="0x024C", gauge_full=2)
        self.two.update(weapon_id_hint="0x0243", gauge_full=4)
        self.c[37] = c2[37]
        self.c[36]["hp"], self.c[37]["hp"] = 45, 88
        self.c[28] = dict(role=32, form=32, hp=460)
        self.m.update({28: body(1169, 172, 12, -19), 36: body(1142, 167), 37: body(1129, 177)})
        self.s.update(chapter=3, phase_byte=1, section_signal=4, boss=dict(name="张郃", slot=1),
                      enemies=[dict(slot=1, is_boss=True)], effects={"bagua": dict(stone_ticks=140)})
        self.relay = Relay()
        vars(self.relay).update(stage=PHOENIX, name="张郃", paid=True, hit=145, connected=True,
                                launch=195, launch_hp=696)
        self.follow = Follow()

    def poll(self, age, **kwargs):
        result = self.follow.poll(300 + age, self.s, self.c, self.m, self.relay, **kwargs)
        return result and result[0]

    def retreat(self):
        self.assertEqual(self.poll(0), (0, LEFT | UP))
        self.assertEqual(self.relay.blocked, "张郃")
        self.m[37] = body(1057, 173)
        for t in range(1, 35):
            self.s["effects"]["bagua"]["stone_ticks"] = 140 - t
            self.assertIsNotNone(self.poll(t))
        self.s["effects"]["bagua"]["stone_ticks"] = 105

    def cast(self, t, seat, name):
        for j in range(8):
            self.assertEqual(self.poll(t+j), ((UP if j < 4 else DOWN | B, 0) if seat == 1
                                              else (0, DOWN if j < 4 else UP | B)))
            self.assertEqual(self.follow.casting, (seat, 300+t, name, 1))
        self.s["players"][seat]["gauge_full"] -= 1

    def dive(self, hp):
        self.retreat()
        self.cast(35, 2, PHOENIX)
        self.c[28]["hp"] = hp
        self.m[37] = body(1217, 176)
        for t in range(43, 134):
            self.assertEqual(self.poll(t), (0, 0))
            self.assertIsNone(self.follow.casting)

    def landed(self):
        self.dive(242)
        for t in range(134, 238):
            if t == 234:
                self.s["effects"] = {}
                self.m[28] = body(1243, 172, 8)
                self.m[37] = body(1181, 176)
            self.assertIsNotNone(self.poll(t))

    def tap(self):
        self.landed()
        self.cast(238, 1, FORMATION)
        self.s["effects"] = {"bagua": dict(stone_ticks=159)}
        self.m[28] = body(1243, 172, 12, -17)
        for t in range(246, 437):
            self.assertEqual(self.poll(t), (0, 0))
        for t in range(437, 441):
            self.assertEqual(self.poll(t), (0, RIGHT | A))

    def test_confirmed_formation_and_final_dive_leave_each_hero_a_bar(self):
        self.follow = Follow.__new__(Follow)  # A pilot saved before Follow had any fields.
        self.two["gauge_full"] = 3
        self.tap()
        self.c[28]["hp"] = 234
        self.m[28] = body(1351, 172, 8)
        self.m[37] = body(1233, 176)
        for t in range(441, 489):
            self.assertEqual(self.poll(t), (0, 0))
        self.cast(489, 2, PHOENIX)
        self.assertEqual([self.one["gauge_full"], self.two["gauge_full"]], [1, 1])
        self.c[28]["hp"] = 1
        self.assertIsNone(self.poll(497))
        self.assertIsNone(self.follow.casting)
        self.assertIsNone(self.follow.stage)

    def test_high_bob_waits_for_the_next_apex_then_uses_the_grounded_landing(self):
        self.one["lives_with_current"] = self.two["lives_with_current"] = 2
        self.c[36]["hp"], self.c[37]["hp"], self.c[28]["hp"] = 27, 53, 457
        self.m[28]["vertical_offset"] = -26
        self.assertEqual(self.poll(0), (0, LEFT | UP))
        self.m[37] = body(1057, 173)
        for t in range(1, 67):
            self.s["effects"]["bagua"]["stone_ticks"] = 140 - t
            self.assertIsNotNone(self.poll(t))
            self.assertIsNone(self.follow.casting)
        self.s["effects"]["bagua"]["stone_ticks"] = 73
        self.m[28]["vertical_offset"] = -28
        self.cast(67, 2, PHOENIX)
        self.c[28]["hp"] = 239
        self.m[28], self.m[37] = body(1213, 172, 8), body(1217, 176)
        self.s["effects"] = {}
        for t in range(75, 198):
            if t == 191:
                self.m[37] = body(1151, 176)
            keys = self.poll(t)
            self.assertIsNotNone(keys)
            if t == 185:
                self.assertEqual(keys[1], LEFT)
            self.assertIsNone(self.follow.casting)
        self.cast(198, 1, FORMATION)

    def test_high_start_needs_height_confirmation_before_spending(self):
        self.one["lives_with_current"] = self.two["lives_with_current"] = 2
        self.m[28]["vertical_offset"] = -27
        self.poll(0)
        self.m[37] = body(1057, 173)
        for t in range(1, 67):
            self.s["effects"]["bagua"]["stone_ticks"] = 140 - t
            self.assertIsNotNone(self.poll(t))
        self.s["effects"]["bagua"]["stone_ticks"] = 73
        self.m[28]["vertical_offset"] = -19
        self.assertIsNone(self.poll(67))
        self.assertIsNone(self.follow.casting)

    def test_reject_graze_mixed_lives_uncertain_equipment_and_different_battle(self):
        for row, key, value in ((self.one, "lives_with_current", 2), (self.two, "lives_with_current", 2),
                                (self.one, "gauge_full", 1), (self.two, "gauge_full", 2),
                                (self.two, "weapon_id_hint", "0x0242"), (self.one, "open_panel", "items"),
                                (self.one, "weapon_id_hint", "0x0248"), (self.two, "character_id", 2),
                                (self.m[28], "vertical_offset", -23), (self.m[37], "world_x", 1100),
                                (self.m[37], "world_y", 181), (self.m[37], "vertical_offset", -1),
                                (self.s, "section_signal", 5), (self.s, "transition", "scene"),
                                (self.c[28], "hp", 637), (self.c[37], "form", 29),
                                (vars(self.relay), "connected", False), (vars(self.relay), "paid", False),
                                (vars(self.relay), "hit", None), (vars(self.relay), "name", "曹仁")):
            with self.subTest(key=key, value=value):
                old = row[key]
                row[key] = value
                self.assertIsNone(self.poll(0))
                self.assertIsNone(self.follow.casting)
                row[key] = old
        self.assertIsNone(self.poll(0, busy=True))
        self.assertEqual(self.relay.stage, PHOENIX)

    def test_no_extra_formation_if_damage_falls_short(self):
        self.dive(283)
        self.assertIsNone(self.poll(134))
        self.assertIsNone(self.follow.casting)

    def recovery(self):
        self.one["lives_with_current"] = 2
        self.s["sprites"][0][5] = 1
        self.m.update({28: body(1233, 172, 8, -60), 37: body(1289, 178, 6)})
        self.c[28]["hp"] = 696
        self.s["effects"]["bagua"]["stone_ticks"] = 269
        vars(self.relay).update(stage="血赵云点 A 弹飞", role=32, side=LEFT, slot=1,
                                tap=272, tap_hp=704, hit=278, connected=False)

    def test_buffer_only_a_verified_last_life_spear_tap(self):
        self.recovery()
        for row, key, value in ((self.two, "lives_with_current", 2), (self.two, "gauge_full", 3),
                                (self.two, "open_panel", "items"), (self.one, "gauge_full", 1),
                                (self.m[28], "vertical_offset", -22), (self.m[37], "mode", 2),
                                (self.s, "section_signal", 5), (self.s, "sprites", []),
                                (self.c[28], "hp", 704),
                                (vars(self.relay), "hit", None), (vars(self.relay), "paid", False),
                                (vars(self.relay), "side", RIGHT), (vars(self.relay), "tap", 273)):
            with self.subTest(key=key, value=value):
                old = row[key]
                row[key] = value
                self.assertIsNone(self.poll(0))
                self.assertEqual(self.relay.stage, "血赵云点 A 弹飞")
                row[key] = old
        self.assertIsNone(self.poll(0, busy=True))
        self.assertIsNone(self.follow.buffered)
        self.assertIsNone(self.poll(0))
        self.assertEqual((self.relay.stage, self.relay.launch), (PHOENIX, 300))
        # The original tap animation did not finish. Do not press B.
        self.assertEqual(self.poll(4), (0, 0))
        self.assertIsNone(self.relay.stage)
        self.assertIsNone(self.follow.buffered)

    def second_rise(self):
        self.recovery()
        self.assertIsNone(self.poll(0))
        self.m.update({28: body(1221, 172, 8, -64), 37: body(1289, 178)})
        self.assertIsNone(self.poll(4))
        self.assertEqual(self.relay.stage, PHOENIX)
        self.m.update({28: body(1166, 172, 12, -20), 37: body(1129, 178, 6)})
        self.s["effects"]["bagua"]["stone_ticks"] = 164
        self.two["gauge_full"] -= 1
        self.relay.connected = True
        self.c[28]["hp"] = 342

    def test_only_six_hits_allow_early_rebound(self):
        self.second_rise()
        self.c[28]["hp"] += 59
        self.assertIsNone(self.poll(105))
        self.assertIsNone(self.follow.stage)

    def test_rebound_waits_for_height_and_uses_only_frozen_edge(self):
        self.second_rise()
        self.assertEqual(self.poll(105), (0, LEFT | UP))
        self.m[37] = body(1057, 172)
        self.c[29] = dict(role=58, hp=55)
        self.s["edge_attacks"] = [dict(slot=2)]
        self.m[29] = body(1512, 179, 12, -20)
        for t in range(106, 195):
            self.s["effects"]["bagua"]["stone_ticks"] = 269 - t
            self.m[28]["vertical_offset"] = -27 if t >= 191 else -25
            self.assertEqual(self.poll(t), (0, RIGHT if t >= 191 else LEFT))
        self.m[28]["vertical_offset"] = -28
        self.s["sprites"][0][5] = 0
        self.assertEqual(self.poll(195), (0, DOWN))
        self.m[29] = body(1512, 179, 8, -15)
        self.assertIsNone(self.poll(196))
        self.assertIsNone(self.follow.casting)

    def test_only_confirmed_final_tap_may_cross_into_section_five(self):
        self.tap()
        self.s["section_signal"] = 5
        self.follow.early = True
        original = copy.copy(self.follow)
        self.assertIsNone(self.poll(441))
        self.follow = copy.copy(original)
        self.c[28]["hp"] -= 8
        self.s["second_boss"] = dict(name="孟获")
        self.assertIsNone(self.poll(441))
        self.follow = copy.copy(original)
        self.s["second_boss"] = None
        self.assertEqual(self.poll(441), (0, 0))

    def test_falling_edge_soldier_only_allows_waiting_for_landing(self):
        self.dive(160)
        self.follow.early = True
        self.assertIsNotNone(self.poll(134))
        self.c[29] = dict(role=58, hp=55)
        self.s["edge_attacks"] = [dict(slot=2)]
        self.m[29] = body(1512, 179, 8, -12)
        for t in range(135, 155):
            self.assertIsNotNone(self.poll(t))
            self.assertIsNone(self.follow.casting)
        self.s["effects"] = {}
        self.m[28] = body(1262, 172, 8)
        self.m[37] = body(1199, 178)
        for t in range(155, 159):
            self.assertEqual(self.poll(t), (0, 0))
        self.assertIsNone(self.poll(159))
        self.assertIsNone(self.follow.casting)

    def test_cancel_when_threat_appears_even_after_first_direction(self):
        self.landed()
        for t in range(238, 242):
            self.assertEqual(self.poll(t), (UP, 0))
        original = self.follow
        for row, key, value in ((self.c, 29, dict(role=41, hp=350)),
                                (self.s, "second_boss", dict(name="孟获")),
                                (self.s, "edge_attacks", [dict(slot=2)]),
                                (self.s, "hit_lanes", [dict(seat_candidate=1)]),
                                (self.one, "gauge_full", 1), (self.two, "gauge_full", 1),
                                (self.c[28], "hp", 404), (self.c[37], "hp", 80)):
            with self.subTest(key=key, value=value):
                self.follow = copy.copy(original)
                old = row.get(key)
                row[key] = value
                self.assertIsNone(self.poll(242))
                self.assertIsNone(self.follow.casting)
                if old is None:
                    row.pop(key)
                else:
                    row[key] = old

    def test_no_b_without_confirmed_tap(self):
        self.tap()
        for t in range(441, 464):
            self.assertEqual(self.poll(t), (0, 0))
        self.assertIsNone(self.poll(464))
        self.assertIsNone(self.follow.stage)

    def test_interruption_or_rewind_cannot_resume_partial_motion(self):
        self.retreat()
        self.assertEqual(self.poll(35), (0, DOWN))
        saved = copy.copy(self.follow)
        self.assertIsNone(self.poll(37))
        self.assertIsNone(self.follow.casting)
        self.follow = saved
        self.assertIsNone(self.poll(1))
        self.assertIsNone(self.follow.casting)
