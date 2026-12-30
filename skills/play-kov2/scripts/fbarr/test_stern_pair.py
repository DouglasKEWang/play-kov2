"""Live fire-fan and spear spacing on the Wu ship. No emulator required."""
import unittest

if __package__:
    from .live_bridge import Stern
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
else:
    from live_bridge import Stern
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP


class FirePairTest(unittest.TestCase):
    def setUp(self):
        self.crew = {
            i: dict(character_id=char, weapon_id_hint=w, lives_with_current=1,
                    hp_pixels=40, position_valid=True, panel_closed=True, gauge_full=bars,
                    sprite_index=i-1)
            for i, char, w, bars in ((1, 5, "0x024C", 5), (2, 11, "0x0243", 2))}
        self.foe = dict(slot=1, center_x=260, shape=0x333CC7)
        self.s = dict(chapter=4, phase_byte=10, section_signal=3, players=self.crew,
                      enemies=[self.foe], sprites=[(120, 80, 40, 64, 6, 0, 0)]*2)
        self.c = {k: dict(role=role, form=role, hp=hp)
                  for k, role, hp in ((28, 35, 640), (36, 5, 52), (37, 13, 31))}
        self.m = {k: dict(world_x=x, world_y=216, mode=8 if k == 28 else 2, vertical_offset=0)
                  for k, x in ((28, 820), (36, 771), (37, 705))}
        self.b = Stern()
        self.observe(80)

    def observe(self, f):
        self.b.observe_ship(f, self.s, self.c, allow_cover=True)

    def cover(self, f=80, keys=(A, A)):
        steps = self.b.cover_wakeup(f, self.s, self.c, self.m, keys)
        return {i: v[0] for i, v in steps.items()}

    def cast(self, f=80):
        return self.b.poll(f, self.s, self.c, self.m, self.crew, [self.foe], (), (), busy=False)

    def wounded_opening(self):
        self.c[36]["hp"], self.c[37]["hp"] = 40, 54
        self.crew[2].update(open_panel=False, hud_item_id="0x022A", item_candidates=[dict(id="0x022A", count=3)])
        self.observe(90)

    def test_two_hit_buffer_and_confirmed_bead_allow_an_escort(self):
        self.wounded_opening()
        self.assertTrue(self.b.escort and self.b.fan_cover and self.b.enabled)
        for row, key, value in (
                (self.crew[2], "hud_item_id", "0x021C"), (self.crew[2], "item_candidates", []),
                (self.crew[2], "item_candidates", [{"id": "0x022A", "count": 0}]),
                (self.c[36], "hp", 32), (self.crew[2], "gauge_full", 3),
                (self.crew[1], "gauge_full", 2), (self.crew[2], "lives_with_current", 2)):
            old = row[key]
            row[key] = value
            self.observe(95)
            self.assertFalse(self.b.escort or self.b.enabled)
            row[key] = old
        self.observe(100)
        self.assertTrue(self.b.escort)
        self.crew[2]["gauge_full"] = 0
        self.crew[2]["item_candidates"] = []
        self.observe(101)
        self.assertTrue(self.b.escort)
        self.c[28]["hp"] = 0
        self.observe(102)
        self.assertFalse(self.b.escort or self.b.fan_cover)

    def test_leave_room_for_the_back_step_before_the_lightning_turn(self):
        self.wounded_opening()
        self.crew[2]["gauge_full"] = 1
        self.m[28]["mode"] = 2
        self.m[36]["world_x"] = 650
        self.assertIsNone(self.cast(90))
        self.m[36]["world_x"] = 658
        self.observe(91)
        self.assertEqual(self.cast(91)[0], 1)
        self.c[37]["hp"] = 0
        self.observe(92)
        self.assertIsNone(self.cast(92))
        self.assertIsNone(self.b.cast)

    def test_delayed_spear_reserve_requires_caster_already_empty(self):
        self.wounded_opening()
        self.crew[1]["gauge_full"] = self.crew[2]["gauge_full"] = 1
        self.c[36]["hp"] = 25
        self.c[28]["hp"] = 195
        self.assertTrue(self.b._release_reserve(1, self.s, self.c))
        self.assertFalse(self.b._release_reserve(2, self.s, self.c))
        self.crew[1]["gauge_full"] = 0
        self.c[28]["hp"] = 233
        self.assertIsNone(self.cast(90))
        self.c[28]["hp"] = 195
        self.observe(91)
        self.assertEqual(self.cast(91)[0], 2)
        self.c[36]["hp"] = 0
        self.assertFalse(self.b._release_reserve(2, self.s, self.c))

    def test_only_veto_the_jab_from_behind_a_grounded_stagger(self):
        self.wounded_opening()
        self.m[37].update(mode=6, world_x=620)
        self.m[36]["world_x"] = 873
        self.foe["shape"] = 0x331A9E
        self.assertEqual(self.cover(90, (A, 0)), {1: 0})
        self.assertFalse(self.cover(91, (A, A)))
        self.assertFalse(self.cover(92, (RIGHT, 0)))
        self.assertFalse(self.cover(93, (D, 0)))
        for row, key, value in (
                (self.m[36], "world_x", 767), (self.m[37], "mode", 2),
                (self.m[28], "vertical_offset", -3), (self.m[37], "world_y", 245),
                (self.foe, "shape", 0x33156C), (self.crew[2], "open_panel", True)):
            old = row[key]
            row[key] = value
            self.assertFalse(self.cover(94, (A, 0)))
            row[key] = old

    def test_fan_answers_only_the_late_rise_when_the_spear_is_out_of_meter(self):
        self.c[36]["hp"], self.c[37]["hp"] = 8, 16
        self.crew[2]["gauge_full"] = 0
        self.foe["shape"] = self.b.RISING[1]
        self.assertEqual(self.cover()[1], LEFT)
        self.foe["shape"] = self.b.RISING[-2]
        self.assertEqual([self.cover(f)[1] for f in range(81, 85)], [UP]*3 + [DOWN | B])
        self.assertEqual(self.cover(95)[1], LEFT)
        self.assertTrue(self.b.ward_used)

    def _pinch(self):
        self.c[36]["hp"], self.c[37]["hp"] = 29, 31
        self.crew[1]["gauge_full"] = 3
        self.crew[2].update(gauge_full=1, hud_item_id="0x021B",
                            item_candidates=[dict(id="0x021B", count=1)])
        self.foe["shape"] = self.b.RISING[-2]
        self.m[36]["world_x"] = 876
        self.m[37].update(mode=3, world_x=784)

    def _fall(self):
        self._pinch()
        self.c[28]["hp"] = 348
        self.foe["shape"] = 0x3331DA
        self.m[28]["vertical_offset"] = -45
        self.m[36].update(mode=3, world_x=760)
        self.m[37].update(mode=2, world_x=888)
        self.crew[2]["gauge_full"] = 3
        self.s["sprites"][1] = (120, 80, 40, 64, 6, 1, 0)

    def test_crossfire_lightning_only_while_the_spear_is_still_committed(self):
        self._pinch()
        self.assertEqual([self.cover(f, (RIGHT, 0))[1] for f in range(81, 86)],
                         [RIGHT]*4 + [LEFT | B])
        self.assertEqual(self.cover(86, (RIGHT, 0))[1], RIGHT)
        self.assertFalse(self.b.ward_used)
        self.crew[2]["hud_item_id"] = "0x022A"
        self.cover(87)
        self.assertIsNone(self.b.cross_bolt)

    def test_no_lightning_after_the_target_moves_or_the_ally_is_hit(self):
        self._pinch()
        for f in range(100, 104):
            self.cover(f)
        self.m[37]["world_x"] = 845
        self.assertNotEqual(self.cover(104).get(1), LEFT | B)
        self.assertIsNone(self.b.cross_bolt)
        self.m[37]["world_x"] = 784
        for f in range(110, 114):
            self.cover(f)
        self.c[37]["hp"] -= 8
        self.assertNotEqual(self.cover(114).get(1), LEFT | B)

    def test_confirm_a_falling_target_between_two_armed_players(self):
        self._fall()
        self.assertEqual([self.cover(f, (A, 0))[2] for f in range(110, 117)],
                         [DOWN]*3 + [DOWN | LEFT]*3 + [LEFT | B])
        self.assertFalse(self.cover(117, (A, 0)))
        self.assertNotIn(1, self.cover(118, (A, 0)))

    def test_stop_before_b_on_landing_missing_sprite_wrong_way_or_low_meter(self):
        self._fall()
        for row, key, value in (
                (self.m[28], "vertical_offset", -8), (self.m[28], "mode", 3),
                (self.crew[2], "gauge_full", 2), (self.crew[2], "sprite_index", 0),
                (self.crew[1], "panel_closed", False), (self.m[36], "mode", 8),
                (self.m[37], "world_y", 240), (self.foe, "shape", 0x3333B2)):
            with self.subTest(key=key):
                for f in range(120, 126):
                    self.cover(f, (A, 0))
                old, row[key] = row[key], value
                self.assertFalse(self.cover(126, (A, 0)))
                self.assertIsNone(self.b.assist)
                row[key] = old

    def test_follow_the_attacking_spear_only_until_the_fan_crosses_its_lane(self):
        self.c[36]["hp"], self.c[37]["hp"] = 29, 31
        self.crew[2]["gauge_full"] = 4
        self.foe["shape"] = self.b.RISING[-2]
        self.m[28]["world_y"] = 206
        self.m[37].update(mode=3, world_y=213)
        for y, expected in ((218, UP), (215, 0), (213, 0), (212, LEFT)):
            self.m[36]["world_y"] = y
            self.assertEqual(self.cover(), {1: expected})
        self.m[28]["world_y"] = 221
        self.m[36]["world_y"] = 208
        self.assertEqual(self.cover(), {1: DOWN})
        self.assertFalse(self.b.ward_used)

    def test_no_grouping_after_a_launcher_or_in_a_crossfire(self):
        self.c[36]["hp"], self.c[37]["hp"] = 29, 31
        self.crew[2]["gauge_full"] = 4
        self.foe["shape"] = self.b.RISING[-2]
        self.m[28]["world_y"] = 206
        self.m[37].update(mode=3, world_y=213)
        self.assertEqual(self.cover(), {1: UP})
        for row, key, value in ((self.m[37], "mode", 2), (self.m[37], "vertical_offset", -8),
                                (self.crew[2], "gauge_full", 2), (self.m[37], "world_x", 880),
                                (self.c[36], "hp", 40), (self.m[37], "world_y", 218)):
            original = row[key]
            row[key] = value
            self.assertEqual(self.cover()[1], LEFT)
            row[key] = original

    def test_no_late_button_after_attack_or_input_changes(self):
        self.c[36]["hp"], self.c[37]["hp"] = 8, 16
        self.crew[2]["gauge_full"] = 0
        self.foe["shape"] = self.b.RISING[-2]
        self.assertEqual([self.cover(f)[1] for f in range(81, 84)], [UP]*3)
        self.crew[2]["gauge_full"] = 1
        self.assertEqual(self.cover(84)[1], LEFT)
        self.crew[2]["gauge_full"] = 0
        self.assertEqual(self.cover(85)[1], UP)
        self.assertEqual(self.cover(87)[1], UP)
        self.s["effects"] = dict(bagua={"stone_ticks": 20})
        self.assertEqual(self.cover(88)[1], LEFT)
        self.assertFalse(self.b.ward_used)

    def test_only_the_actual_opening_enables_pairing(self):
        self.assertTrue(self.b.fan_cover)
        self.crew[2]["gauge_full"] = 4
        self.observe(84)
        self.assertFalse(self.b.fan_cover)
        self.crew[2]["gauge_full"] = 1
        self.observe(85)
        self.assertFalse(self.b.fan_cover)
        self.assertFalse(self.cover(85))
        self.c[28]["hp"] = 0
        self.observe(86)
        self.assertFalse(self.b.enabled)
        self.c[28]["hp"] = 640
        self.b.observe_ship(87, self.s, self.c)
        self.assertFalse(self.b.fan_cover)

    def test_wounded_caster_does_not_change_an_existing_disabled_turn(self):
        self.c[36]["hp"], self.c[37]["hp"] = 40, 54
        self.observe(90)
        self.assertFalse(self.b.enabled)
        self.assertFalse(self.b.fan_cover)
        self.assertIsNone(self.cast(90))
        self.c[37]["hp"] = 40
        self.observe(91)
        self.assertFalse(self.cover(91))

    def test_ordinary_cooldown_applies_to_a_pair_with_two_deep_reserves(self):
        self.crew[2]["gauge_full"] = 4
        self.observe(99)
        self.assertEqual(self.cast(99)[0], 1)
        self.assertEqual(self.b.cool[1], 99 + 135)

    def test_delay_lightning_at_nearby_landing_without_losing_spear_turn(self):
        self.assertEqual(self.cast()[0], 2)
        self.assertEqual(self.b.cool[1], 0)
        self.observe(91)
        self.foe["shape"] = 0x334051
        self.assertEqual(self.cast(91)[0], 1)
        self.assertEqual(self.b.cool[1], 91 + 120)
        self.observe(92)
        self.foe["shape"] = 0x3331DA
        self.assertEqual(self.cast(92)[0], 1)

    def test_ground_and_air_and_distant_cover_are_distinct(self):
        self.m[28]["vertical_offset"] = -7
        self.assertFalse(self.cover())
        self.assertEqual(self.cast()[0], 1)
        self.observe(90)
        self.m[28]["vertical_offset"] = 0
        self.m[36]["world_x"], self.m[37]["world_x"] = 719, 545
        self.assertEqual(self.cast(90)[0], 1)

    def test_separate_rear_cover_and_front_spear_and_mirror(self):
        self.assertEqual(self.cover(), {1: LEFT, 2: RIGHT | C})
        self.observe(90)
        self.m[36]["world_x"], self.m[37]["world_x"] = 855, 931
        self.s["sprites"][1] = (120, 80, 40, 64, 6, 1, 0)
        self.assertEqual(self.cover(90), {1: RIGHT, 2: LEFT | C})
        self.assertNotIn(2, self.cover(91, (A, D)))
        self.assertNotIn(2, self.cover(92))

    def test_no_persistent_or_repeated_guard(self):
        for f in range(80, 120):
            self.assertEqual(self.cover(f)[2], RIGHT | C)
        self.assertNotIn(2, self.cover(120))
        self.foe["shape"] = 0x3297A0
        self.m[28]["mode"] = 3
        self.assertNotIn(2, self.cover(121))

    def test_close_spear_starts_dapeng_then_rechecks_before_a(self):
        self.m[37]["world_x"] = 807
        self.assertEqual([self.cover(f)[2] for f in range(80, 85)], [DOWN]*4 + [UP | A])
        self.m[37]["mode"] = 6
        self.assertNotIn(2, self.cover(85))
        self.m[37]["mode"] = 2
        self.assertNotIn(2, self.cover(86))

    def test_lost_target_or_changed_side_does_not_issue_up_a(self):
        self.m[37]["world_x"] = 801
        for f in (80, 81, 82, 83):
            self.assertEqual(self.cover(f)[2], DOWN)
        self.m[28]["world_x"] = 790
        self.assertNotIn(2, self.cover(84))
        self.m[28]["world_x"] = 820
        self.assertNotIn(2, self.cover(85))

    def test_own_cast_item_and_air_have_precedence(self):
        self.assertFalse(self.cover(keys=(B, D)))
        self.assertNotIn(2, self.cover(81, keys=(A, C)))
        self.assertEqual(self.cast()[0], 2)
        self.assertNotIn(2, self.cover(82))
        self.m[36]["vertical_offset"] = -22
        self.assertFalse(self.cover(83))

    def test_wrong_role_missing_pose_or_failed_read_is_not_a_wakeup(self):
        for d, k, value in (
                (self.s, "phase_byte", 7), (self.s, "pause_combat", True), (self.s, "second_boss", True),
                (self.s, "position_suspended", True), (self.s, "prompt", True), (self.s, "transition", True),
                (self.foe, "slot", 2), (self.foe, "shape", 0x3297A0),
                (self.crew[1], "weapon_id_hint", "0x0248"), (self.crew[2], "weapon_id_hint", "0x0242"),
                (self.crew[1], "lives_with_current", 2), (self.crew[2], "open_panel", True),
                (self.crew[1], "panel_closed", False), (self.crew[2], "form_hint", True),
                (self.c[28], "form", 44), (self.c[28], "hp", 0), (self.c[37], "role", 5),
                (self.c[36], "hp", 0), (self.c, 38, {"hp": 1}), (self.m[28], "world_x", None)):
            with self.subTest(key=k, value=value):
                present, old = k in d, d.get(k)
                d[k] = value
                self.assertFalse(self.cover())
                if present:
                    d[k] = old
                else:
                    del d[k]
        self.crew.pop(1)
        self.assertFalse(self.cover())


if __name__ == "__main__":
    unittest.main()
