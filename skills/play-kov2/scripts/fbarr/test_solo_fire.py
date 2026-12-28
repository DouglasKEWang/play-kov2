"""Offline checks for the one-player fire route. No ROM or captured save needed."""
import unittest

if __package__:
    from . import solo_fire
    from .pgm import A, C, D, DOWN, RIGHT, UP
    from .live_items import FIRE, WATER
else:
    import solo_fire
    from pgm import A, C, D, DOWN, RIGHT, UP
    from live_items import FIRE, WATER


class FireTests(unittest.TestCase):
    def setUp(self):
        self.fire = solo_fire.Fire()
        self.p = dict(character_id=7, hp_pixels=54, lives_with_current=2, position_valid=True,
                      panel_closed=True, sprite_index=0, inventory_slot_count=1, selected_slot=1,
                      item_candidates=[dict(slot=1, id=FIRE, count=4)], hud_item_count=4, hud_item_id=FIRE)
        self.s = dict(chapter=1, section_signal=2, players={1: self.p}, camera=dict(x=0, y=22),
                      sprites=[[0]*7], pause_combat=False, boss=dict(name="夏侯惇", hp_width=352, hp_pixels=172),
                      enemies=[dict(is_boss=True, slot=1)], fire_sites=[], drops=[])
        self.c = {36: dict(role=8, form=8, hp=54), 28: dict(role=29, form=29, hp=172)}
        self.m = {36: dict(world_x=89, world_y=160, mode=2, vertical_offset=0),
                  28: dict(world_x=252, world_y=213, mode=2, vertical_offset=0)}
        self.s["fire_sites"] = [dict(point=point, world_x=x, world_y=y, burning=False, position_valid=True)
                                for (x, y), point in solo_fire.FIRE_POINTS.items()]

    def test_only_protect_active_fire_window(self):
        self.assertFalse(self.fire.waiting(10, self.s))
        self.fire.powder.all_lit = 100
        self.assertTrue(self.fire.waiting(100, self.s))
        self.assertTrue(self.fire.waiting(879, self.s))
        self.assertFalse(self.fire.waiting(880, self.s))
        self.assertFalse(self.fire.waiting(108, dict(self.s, chapter=2)))
        self.assertFalse(self.fire.waiting(108, dict(self.s, prompt="surrender")))
        self.fire.done = True
        self.assertFalse(self.fire.waiting(110, self.s))

    def poll(self, f=10, **kwargs):
        return self.fire.decide(f, self.s, self.c, self.m, **kwargs)

    def test_first_throw_requires_stock_and_selected_icon(self):
        self.p["item_candidates"][0]["count"] = self.p["hud_item_count"] = 3
        self.assertIsNone(self.poll())
        self.p["item_candidates"][0]["count"] = self.p["hud_item_count"] = 4
        self.p["hud_item_id"] = WATER
        self.assertEqual(self.poll(11)[0], C)
        self.p.update(open_panel="items", panel_closed=False,
                      panel_slots=[dict(id=FIRE, selected=True)])
        self.s["pause_combat"] = True
        for f in range(12, 24):
            self.assertEqual(self.poll(f)[0], 0)
        self.assertEqual(self.poll(24)[0], C)

    def test_throw_pulse_waits_for_actual_fire(self):
        self.assertEqual(self.poll()[0], D)
        for f in range(11, 75):
            self.assertEqual(self.poll(f)[0], 0)
        self.p["item_candidates"][0]["count"] = self.p["hud_item_count"] = 3
        self.assertIsNone(self.poll(75))
        self.s["fire_sites"][2]["burning"] = True
        self.assertTrue(self.poll(76)[0] & RIGHT)

    def test_fourth_requires_both_bars_landing_and_target_present(self):
        for d in self.s["fire_sites"]:
            d["burning"] = d["point"] != "right"
        self.m[36].update(world_x=189, world_y=200)
        self.p["item_candidates"][0]["count"] = self.p["hud_item_count"] = 1
        self.s["boss"]["hp_pixels"] = 176
        self.assertIsNone(self.poll())
        self.s["boss"]["hp_pixels"], self.c[28]["hp"] = 175, 176
        self.assertIsNone(self.poll(11))
        self.c[28]["hp"] = 175
        self.m[28]["vertical_offset"] = -1
        self.assertEqual(self.poll(12)[0], 0)
        self.m[28]["vertical_offset"] = 0
        self.s["fire_sites"][1]["position_valid"] = False
        self.assertIsNone(self.poll(13))
        self.s["fire_sites"][1]["position_valid"] = True
        self.assertIsNone(self.poll(14, guarded=True))
        self.assertEqual(self.poll(15)[0], D)
        self.s["fire_sites"][1]["burning"] = True
        self.assertEqual(self.poll(16)[0], 0)
        self.s["prompt"] = "surrender"
        self.assertIsNone(self.poll(17))
        self.s["prompt"] = None
        self.assertIsNone(self.poll(18))

    def aim_last(self):
        for d in self.s["fire_sites"]:
            d["burning"] = d["point"] != "right"
        self.m[36].update(world_x=190, world_y=199)
        self.p["item_candidates"][0]["count"] = self.p["hud_item_count"] = 1

    def test_last_throw_waits_for_rider_walking_out_before_ignition(self):
        self.aim_last()
        self.m[28].update(world_x=312, world_y=231)
        self.assertEqual(self.poll()[0], 0)
        for frame, x in enumerate(range(314, 326, 2), 11):
            self.m[28].update(world_x=x, world_y=230)
            self.assertEqual(self.poll(frame)[0], 0)
        self.assertLess(self.fire.released, 0)
        self.assertIsNone(self.fire.powder.all_lit)
        self.m[28].update(world_x=321)
        self.assertEqual(self.poll(17)[0], D)
        self.assertEqual(self.poll(18)[0], 0)

    def test_inner_rider_can_leave_during_the_last_throw(self):
        self.aim_last()
        self.m[28].update(world_x=261, world_y=232)
        self.assertEqual(self.poll()[0], 0)
        self.m[28].update(world_x=264, world_y=230)
        self.assertEqual(self.poll(11)[0], 0)
        self.assertLess(self.fire.released, 0)
        self.m[28].update(world_x=263)
        self.assertEqual(self.poll(12)[0], D)

    def test_last_throw_still_accepts_slow_steps_turns_and_the_inner_field(self):
        self.aim_last()
        for x0, x1 in ((323, 324), (327, 324), (234, 236), (207, 210)):
            with self.subTest(previous=x0, current=x1):
                self.fire = solo_fire.Fire()
                self.m[28].update(world_x=x0, world_y=169)
                self.assertEqual(self.poll()[0], 0)
                self.m[28].update(world_x=x1, world_y=170)
                self.assertEqual(self.poll(11)[0], D)

    def test_last_throw_does_not_compare_across_a_guard_or_airborne_frame(self):
        self.aim_last()
        self.m[28].update(world_x=320)
        self.assertEqual(self.poll()[0], 0)
        self.assertIsNone(self.poll(11, guarded=True))
        self.m[28].update(world_x=311)
        self.assertEqual(self.poll(12)[0], 0)
        self.m[28].update(vertical_offset=-8)
        self.assertEqual(self.poll(13)[0], 0)
        self.m[28].update(vertical_offset=0)
        self.assertEqual(self.poll(14)[0], 0)
        self.assertEqual(self.poll(15)[0], D)

    def test_early_throw_does_not_depend_on_rider_motion(self):
        self.m[28].update(world_x=322)
        self.assertEqual(self.poll()[0], D)

    def test_hidden_guan_uses_the_throw_window_only_on_the_ground(self):
        self.p.update(character_id=9)
        self.c[36].update(role=11, form=11, hp=88)
        self.s.update(section_signal=1, fire_sites=[])
        self.m[28].update(mode=1, world_x=1963, world_y=200)
        self.m[36].update(world_x=1782, world_y=170)
        self.assertEqual(self.poll(10)[0], 0)
        self.m[28].update(mode=3, attack_group=6, vertical_offset=-6)
        self.m[36].update(world_y=200)
        self.poll(11)
        self.assertIsNone(self.fire.charge)
        self.m[28].update(vertical_offset=0)
        self.assertEqual(self.poll(12)[0], RIGHT)
        self.assertEqual(self.fire.charge, (12, RIGHT))
        self.m[28].update(attack_group=1, vertical_offset=-6)
        self.poll(13)
        self.assertIsNone(self.fire.charge)

    def test_expert_jin_starts_during_the_grounded_entrance_throw(self):
        self.p.update(character_id=13, hp_pixels=80)
        self.c[36].update(role=15, form=15, hp=80)
        self.s.update(section_signal=1, fire_sites=[])
        self.m[36].update(world_x=1833, world_y=195)
        for case in ("normal", "expert", "air", "guard", "hidden", "spin", "off_lane"):
            with self.subTest(case=case):
                fire = solo_fire.Fire()
                expert = case != "normal"
                self.m[28].update(mode=1, world_x=1963, world_y=200, vertical_offset=0)
                fire.decide(10, self.s, self.c, self.m, expert=expert)
                self.m[28].update(mode=3, attack_group=1 if case == "spin" else 6,
                                  vertical_offset=-6 if case == "air" else 0,
                                  world_y=201 if case == "off_lane" else 200)
                state = dict(self.s, enemies=[]) if case == "hidden" else self.s
                step = fire.decide(11, state, self.c, self.m, expert=expert, guarded=case == "guard")
                if case != "expert":
                    self.assertIsNone(fire.charge)
                    continue
                self.assertEqual(step[0], RIGHT)
                self.assertEqual(fire.charge, (11, RIGHT))
                self.m[28].update(attack_group=1, vertical_offset=-6)
                self.assertIsNone(fire.decide(12, self.s, self.c, self.m, expert=True))
                self.assertIsNone(fire.charge)

    def test_live_opening_guard_and_visible_bottle(self):
        self.s.update(section_signal=1, fire_sites=[])
        self.m[28].update(mode=1, world_x=1963, world_y=200)
        self.m[36].update(world_x=1832, world_y=200)
        self.assertEqual(self.poll()[0], UP)
        self.m[28]["mode"] = 2
        self.assertEqual(self.poll(11)[0], RIGHT)
        self.assertIsNone(self.poll(12, guarded=True))
        self.assertIsNone(self.fire.charge)
        self.s["drops"] = [dict(item_id=WATER, center_x=290, lane_y=195)]
        self.p.update(center_x=250, lane_y=195)
        self.m[36]["mode"] = 3
        self.assertEqual(self.poll(13)[0], 0)
        self.m[36]["mode"] = 2
        self.assertEqual(self.poll(14)[0], RIGHT)
        self.s["drops"] = []
        self.assertIsNone(self.poll(15))
        self.assertFalse(self.fire.picked_water)
        self.p["item_candidates"].append(dict(slot=2, id=WATER, count=1))
        self.p["inventory_slot_count"] = 2
        self.assertIsNone(self.poll(16))
        self.assertTrue(self.fire.picked_water)

    def test_retry_after_interrupted_dash_requires_visible_low_target(self):
        self.s.update(section_signal=1, fire_sites=[])
        self.fire.opening = 0
        self.m[36].update(world_x=1800, world_y=200)
        self.m[28].update(world_x=1872, world_y=205, mode=8, vertical_offset=-70)
        self.assertIsNone(self.poll(650))
        self.m[28]["vertical_offset"] = 0
        self.assertEqual(self.poll(651)[0], RIGHT)
        self.assertEqual(self.poll(652)[0], RIGHT)
        self.s["enemies"] = []
        self.assertIsNone(self.poll(653))
        self.assertIsNone(self.fire.charge)

    def test_pickup_attempt_is_bounded_and_interruptible(self):
        self.s.update(section_signal=1, fire_sites=[], drops=[dict(item_id=WATER, center_x=300, lane_y=180)])
        self.p.update(center_x=300, lane_y=180)
        self.assertEqual(self.poll(12)[0], A)
        self.assertIsNone(self.poll(13, guarded=True))
        for f in range(14, 273):
            self.poll(f)
        self.assertIsNone(self.poll(273))
        self.assertFalse(self.fire.picked_water)

    def test_guan_yu_spaces_out_the_expert_runup_without_charging_the_throw(self):
        self.s.update(section_signal=1, fire_sites=[])
        self.p["character_id"] = 0
        self.c[36].update(role=0, form=0)
        self.m[28].update(world_x=252, world_y=203, mode=1)
        self.m[36].update(world_x=91, world_y=160)
        for expert, key in ((False, RIGHT), (True, 0)):
            policy = solo_fire.Fire()
            self.assertEqual(policy.decide(1, self.s, self.c, self.m, expert=expert)[0], key)
            self.assertIsNone(policy.charge)
        self.m[28].update(mode=3, attack_group=6)
        self.m[36]["world_y"] = 203
        self.assertEqual(policy.decide(2, self.s, self.c, self.m, expert=True)[0], 0)
        self.assertIsNone(policy.charge)
        self.m[28].update(mode=2, attack_group=0)
        self.assertEqual(policy.decide(3, self.s, self.c, self.m, expert=True)[0], RIGHT)
        self.assertEqual(policy.charge, (3, RIGHT))

    def test_short_stock_only_spent_once_on_nearby_staggered_rider(self):
        self.p["item_candidates"][0]["count"] = self.p["hud_item_count"] = 1
        self.m[36].update(world_x=143, world_y=212)
        self.assertIsNone(self.poll(301))
        self.m[28].update(mode=8, vertical_offset=-50)
        self.assertIsNone(self.poll(302))
        self.m[28]["vertical_offset"] = 0
        self.assertIsNone(self.poll(303, guarded=True))
        self.assertEqual(self.poll(304)[0], D)
        self.assertIsNone(self.poll(305))

    def test_lower_marker_clipped_does_not_block_a_visible_target(self):
        self.s["camera"]["y"] = 16
        self.s["fire_sites"] = [d for d in self.s["fire_sites"] if d["point"] != "lower"]
        self.assertEqual(self.poll()[0], D)

    def test_lower_site_fallback_requires_one_on_screen_anchored_marker(self):
        # R solo, Diao Chan. At camera Y=23 the bottom marker's origin
        # is (188, 200) even when only the upper and side sites are queued.
        self.s["camera"]["y"] = 23
        self.s["fire_sites"].pop()
        fallback = [188, 200, 32, 22, 21, 0, 0x73DFFA]
        self.s["sprites"].append(fallback)
        self.assertFalse(solo_fire._sites(self.s)["lower"]["burning"])
        self.s["sprites"].append(fallback)
        self.assertNotIn("lower", solo_fire._sites(self.s))
        self.s["sprites"].pop()
        self.s["camera"]["y"] = 22
        self.assertNotIn("lower", solo_fire._sites(self.s))
        self.s["camera"]["y"] = 16
        fallback[1] = 207
        self.assertNotIn("lower", solo_fire._sites(self.s))
        self.s["camera"]["y"] = 23
        self.s["sprites"][-1] = [97, 148, 208, 80, 19, 0, 0x73FBEA]
        self.assertTrue(solo_fire._sites(self.s)["lower"]["burning"])
        self.s["fire_sites"].pop()
        self.assertNotIn("lower", solo_fire._sites(self.s))

    def test_only_confirmed_flame_counts_in_partial_queue(self):
        self.s["fire_sites"].pop()
        for d in self.s["fire_sites"]:
            d["burning"] = True
        self.m[36].update(world_x=89, world_y=240)
        self.s["camera"]["y"] = 23
        self.s["sprites"].append([188, 200, 32, 22, 21, 0, 0x73DFFA])
        self.assertEqual(self.poll()[0], D)
        self.assertNotIn("lower", self.fire.powder.lit)
        self.s["sprites"][-1] = [97, 148, 208, 80, 19, 0, 0x73FBEA]
        self.assertEqual(self.poll(11)[0], 0)
        self.assertIn("lower", self.fire.powder.lit)

    def test_move_to_visible_alternative_when_upper_disappears(self):
        self.s["fire_sites"][2]["position_valid"] = False
        key, _ = self.poll()
        self.assertEqual(key, RIGHT | DOWN)
        self.m[36].update(world_x=219, world_y=200)
        self.s["sprites"][0][5] = 1
        self.assertEqual(self.poll(11)[0], D)

    def test_clipped_last_site_recenter_is_bounded_and_not_a_throw(self):
        self.s["camera"]["y"] = 10
        for d in self.s["fire_sites"]:
            d["burning"] = d["position_valid"] = d["point"] != "lower"
        self.p["item_candidates"][0]["count"] = self.p["hud_item_count"] = 1
        for f in range(30, 120):
            self.assertEqual(self.poll(f)[0], DOWN)
        self.assertIsNone(self.poll(120))
        self.m[36].update(world_y=240)
        self.s["camera"]["y"] = 26
        self.s["fire_sites"][3]["position_valid"] = True
        self.assertEqual(self.poll(121)[0], D)

    def test_normal_combat_does_not_consume_last_ignition_window(self):
        self.s["boss"]["hp_pixels"] = self.c[28]["hp"] = 185
        for d in self.s["fire_sites"]:
            d["burning"] = d["point"] != "right"
        self.m[36].update(world_x=189, world_y=200)
        self.p["item_candidates"][0]["count"] = self.p["hud_item_count"] = 1
        for f in range(1, 1650):
            self.assertIsNone(self.poll(f))
        self.s["boss"]["hp_pixels"] = self.c[28]["hp"] = 175
        self.s["fire_sites"] = [self.s["fire_sites"][1]]
        self.assertEqual(self.poll(1650)[0], D)

    def test_guard_against_wrong_role_other_seats_and_read_gap(self):
        self.s["players"][2] = dict(self.p)
        self.assertIsNone(self.poll())
        del self.s["players"][2]
        self.c[28]["role"] = 26
        self.assertIsNone(self.poll(11))
        self.c[28]["role"] = 29
        self.assertEqual(self.poll(12)[0], D)
        self.s["fire_sites"] = []
        self.s["boss"]["hp_pixels"] = 350
        self.assertIsNone(self.poll(900))


if __name__ == "__main__":
    unittest.main()
