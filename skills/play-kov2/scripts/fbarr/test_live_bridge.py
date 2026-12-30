"""State-only checks at the end of Changban."""
import unittest

if __package__:
    from .live_bridge import Bridge, Stern, pick
    from .pgm import LEFT, RIGHT, B, DOWN
else:
    from live_bridge import Bridge, Stern, pick
    from pgm import LEFT, RIGHT, B, DOWN


class BridgeTest(unittest.TestCase):
    def setUp(self):
        self.b = Bridge()
        self.pair = {i: dict(character_id=j, sprite_index=i-1, lives_with_current=1,
                             gauge_full=3 if i == 1 else 5, hp_pixels=80, position_valid=True,
                             weapon_id_hint=weapon) for i, j, weapon in (
                                 (1, 5, "0x0248"), (2, 11, "0x0243"))}
        self.s = dict(chapter=3, phase_byte=1, section_signal=4, players=self.pair,
                      sprites=[(120, 80, 40, 64, 6, 0, 0)]*2)
        self.targets = [dict(slot=1, center_x=300)]
        self.c = {36: dict(role=5, form=5, hp=38), 37: dict(role=13, form=13, hp=87),
                  28: dict(role=32, form=32, hp=704)}
        self.m = {k: dict(world_x=x, world_y=182, mode=2, vertical_offset=0)
                  for k, x in ((36, 1250), (37, 1300), (28, 1380))}

    def move(self, f=100, *, recruit=False, rematch=False, guarded=(), occupied=(), busy=False):
        self.b.observe(f, self.s, self.c, recruit=recruit, rematch=rematch)
        return self.b.poll(f, self.s, self.c, self.m, self.pair, self.targets, guarded, occupied, busy=busy)

    def test_fire_fan_only_yields_a_jab_during_overlapping_landing(self):
        self.s.update(chapter=4, phase_byte=10, enemies=[dict(slot=1, shape=0x3331DA)])
        self.c[28].update(role=35, form=35)
        self.m[28].update(mode=8, world_x=1256, world_y=176)
        self.m[37].update(mode=6, world_x=1237, world_y=187)
        self.pair[1].update(weapon_id_hint="0x024C", panel_closed=True)
        self.pair[2].update(panel_closed=True)
        def waits():
            return Stern.delay_fan(self.s, self.c, self.m)
        self.assertTrue(waits())
        for data, key, value in (
                (self.pair[1], "weapon_id_hint", "0x0248"), (self.pair[2], "panel_closed", False),
                (self.m[28], "vertical_offset", -4), (self.m[37], "mode", 2),
                (self.m[37], "world_y", 200), (self.m[28], "world_x", 1280),
                (self.s["enemies"][0], "shape", 0x3297A0), (self.s, "phase_byte", 7),
                (self.c[28], "form", 44), (self.c[37], "hp", 0)):
            old, data[key] = data[key], value
            self.assertFalse(waits(), key)
            data[key] = old
        self.s["players"].pop(1)
        self.assertFalse(waits())

    def test_opening_and_other_seat_never_cast_together(self):
        self.assertEqual(self.move(), (1, LEFT, "落雷术压制张郃"))
        for f in range(101, 105):
            key = self.move(f)
            self.assertEqual(key[0], 1)
        self.assertEqual(key[1], RIGHT | B)
        self.assertIsNone(self.move(105, guarded={1}))
        for f in range(106, 168):
            self.assertIsNone(self.move(f))
        self.assertEqual(self.move(168), (2, LEFT, "猛龙出闸压制张郃"))

    def fan_reviving(self):
        self.pair[1].update(weapon_id_hint="0x024C", lives_with_current=2)
        self.c[36]["hp"], self.c[37]["hp"] = 34, 46
        self.move(busy=True)
        self.c[28]["hp"], self.c[36]["hp"], self.c[37]["hp"] = 235, 0, 22
        self.pair[2]["gauge_full"] = 3
        self.m[36]["mode"] = 10
        self.c[30] = dict(role=41, form=41, hp=345)
        self.m[30] = dict(world_x=1320, world_y=165, mode=2, vertical_offset=0)
        self.targets = [dict(slot=3, center_x=240)]
        return self.pair.pop(1)

    def test_point_blank_meng_huo_during_revival_leaves_normal_attacks_and_rush_available(self):
        caster = self.fan_reviving()
        self.assertIsNone(self.move(101))
        self.pair[1] = dict(caster, lives_with_current=1, gauge_full=1)
        self.c[36]["hp"] = 88
        self.m[36].update(mode=1, vertical_offset=-60)
        self.m[30].update(world_x=1338, world_y=177)
        self.assertIsNone(self.move(102))
        self.assertEqual((self.b.next_turn, self.b.cool[2]), (0, 0))
        self.m[30].update(mode=8, world_x=1355)
        self.assertIsNone(self.move(103))
        self.m[30]["world_x"] = 1364
        self.assertIsNone(self.move(104))
        self.assertEqual((self.b.next_turn, self.b.cool[2]), (0, 0))
        self.m[30]["world_x"] += 1
        self.assertEqual(self.move(105), (2, LEFT, "猛龙出闸压制孟获"))

    def test_raised_meng_huo_does_not_reserve_the_ground_string(self):
        self.fan_reviving()
        self.m[30].update(mode=8, vertical_offset=-16)
        self.assertEqual(self.move(101)[2], "日月双华压制孟获")

    def test_revival_leaves_distant_meng_huo_alone(self):
        self.fan_reviving()
        self.m[30]["world_x"] = 1372
        self.assertEqual(self.move(101)[2], "日月双华压制孟获")

    def test_revival_leaves_last_bar_defense_alone(self):
        self.fan_reviving()
        self.pair[2]["gauge_full"] = 1
        self.assertEqual(self.move(101)[2], "日月双华压制孟获")

    def test_low_spear_can_line_up_under_smoke_without_reserving_an_empty_turn(self):
        self.c[36]["hp"], self.c[37]["hp"] = 88, 24
        self.pair[1].update(gauge_full=1, hud_item_id="0x022C")
        self.pair[2]["gauge_full"] = 2
        self.m[28].update(world_y=199)
        self.assertIsNone(self.move())
        self.assertEqual((self.b.next_turn, self.b.cool[2]), (0, 0))
        self.m[28].update(world_y=184, mode=8)
        self.assertIsNone(self.move(101))
        self.assertEqual((self.b.next_turn, self.b.cool[2]), (0, 0))
        self.m[28]["world_x"] = 1340
        self.assertEqual(self.move(102), (2, LEFT, "猛龙出闸压制张郃"))
        self.assertGreater(self.b.cool[2], 102)

    def test_smoke_support_does_not_hold_a_sweep_when_the_second_boss_arrives(self):
        self.c[36]["hp"], self.c[37]["hp"] = 88, 24
        self.pair[1].update(gauge_full=1, hud_item_id="0x022C")
        self.pair[2]["gauge_full"] = 2
        self.c[30] = dict(role=41, form=41, hp=352)
        self.m[28].update(world_y=199)
        self.assertEqual(self.move(), (2, DOWN, "日月双华压制张郃"))

    def test_ship_pressure_is_independent_and_cannot_cross_boss_or_menu(self):
        self.s.update(chapter=4, phase_byte=10, section_signal=3)
        b = Stern()
        def act(f):
            b.observe_ship(f, self.s, self.c)
            return b.poll(f, self.s, self.c, self.m, self.pair, self.targets, (), (), busy=False)
        self.assertIsNone(act(1))
        self.c[28].update(role=35, form=35)
        self.assertIsNone(act(2))
        self.c[37]["hp"] = 30
        self.assertIsNone(act(3))
        self.assertEqual(act(7), (1, LEFT, "落雷术压制甘宁"))
        self.assertIsNone(self.b.cast)
        self.pair[2]["open_panel"] = True
        self.assertIsNone(act(8))
        self.pair[2]["open_panel"] = False
        self.assertIsNone(act(9))
        self.c[28]["form"] = 44
        self.assertIsNone(act(10))
        self.assertIsNone(b.enabled)

    def test_team_reserve_depends_on_the_entry_not_later_chip_damage(self):
        self.move()
        self.assertFalse(self.b.emergency)
        self.c[36]["hp"] = 21
        self.c[37]["hp"] = 70
        self.move(101)
        self.assertFalse(self.b.emergency)
        self.move(104)
        self.assertTrue(self.b.emergency)
        self.pair[2]["lives_with_current"] = 2
        self.move(109)
        self.assertFalse(self.b.emergency)
        self.move(110, recruit=True)
        self.assertFalse(self.b.enabled)

    def fully_supplied(self):
        self.c[36]["hp"], self.c[37]["hp"] = 76, 50
        for p in self.pair.values():
            p.update(gauge_full=5, item_candidates=[dict(id="0x021B", count=1)])

    def test_healthy_caster_covers_wounded_spear_when_both_keep_water(self):
        self.fully_supplied()
        self.c[36]["hp"], self.c[37]["hp"] = 65, 31
        self.pair[1]["gauge_full"] = 3
        self.move()
        self.assertTrue(self.b.launcher and self.b.cover and self.b.emergency)
        self.assertFalse(self.b.fragile or self.b.stocked or self.b.backed)
        for row, name, value in ((self.c[37], "hp", 24), (self.c[37], "hp", 41),
                                 (self.c[36], "hp", 78), (self.pair[1], "item_candidates", []),
                                 (self.pair[2], "item_candidates", None),
                                 (self.pair[2], "weapon_id_hint", None),
                                 (self.pair[1], "weapon_id_hint", "0x024C"),
                                 (self.pair[2], "gauge_full", 4)):
            previous, row[name] = row[name], value
            self.b = Bridge()
            self.move()
            self.assertFalse(self.b.launcher or self.b.cover, (name, value))
            row[name] = previous

    def test_spare_caster_covers_the_wounded_spear_after_verified_swap(self):
        self.fully_supplied()
        self.pair[1].update(lives_with_current=2, gauge_full=2, weapon_id_hint="0x024C")
        self.c[36]["hp"], self.c[37]["hp"] = 5, 19
        self.move()
        self.assertTrue(self.b.cover and self.b.enabled and self.b.emergency and self.b.fragile)
        self.assertFalse(self.b.launcher or self.b.stocked)
        for seat, change in ((1, dict(weapon_id_hint="0x0248")), (1, dict(lives_with_current=1)),
                             (1, dict(item_candidates=None)), (2, dict(gauge_full=4)),
                             (2, dict(weapon_id_hint=None)), (2, dict(item_candidates=[])),
                             (2, dict(character_id=3))):
            old = self.pair[seat]
            self.pair[seat] = {**old, **change}
            self.b = Bridge()
            self.move()
            self.assertFalse(self.b.fragile, change)
            self.pair[seat] = old
        self.b = Bridge()
        self.move(recruit=True)
        self.assertFalse(self.b.enabled)

    def test_wounded_spear_keeps_short_hit_across_a_fan_revival(self):
        self.fully_supplied()
        self.pair[1].update(lives_with_current=2, gauge_full=2, weapon_id_hint="0x024C")
        self.c[36]["hp"], self.c[37]["hp"] = 7, 21
        self.move(busy=True)
        self.assertTrue(self.b.fan_revival)
        self.m[28]["world_y"] = 203
        self.c[36]["hp"], self.m[36]["mode"] = 0, 10
        self.pair.pop(1)
        self.assertIsNone(self.move(101))
        self.assertEqual((self.b.next_turn, self.b.cool[2]), (0, 0))
        self.targets = [dict(slot=3, center_x=250)]
        self.c[30] = dict(role=41, form=41, hp=330)
        self.m[30] = dict(world_x=1430, world_y=183, mode=3, vertical_offset=0)
        for frame in range(102, 221):
            self.assertIsNone(self.move(frame))
        self.assertEqual(self.move(221)[2], "日月双华压制孟获")

    def test_two_reserves_on_a_wounded_fan_and_spear_keep_range(self):
        self.fully_supplied()
        self.pair[1].update(lives_with_current=2, gauge_full=2, weapon_id_hint="0x024C")
        self.pair[2].update(lives_with_current=2, gauge_full=5, weapon_id_hint="0x0243")
        self.c[36]["hp"], self.c[37]["hp"] = 7, 25
        self.move(busy=True)
        self.assertTrue(self.b.enabled and self.b.fragile and self.b.cover and self.b.emergency)
        self.assertFalse(self.b.launcher or self.b.fan_revival)
        for seat, change in ((1, dict(weapon_id_hint=None)), (1, dict(item_candidates=[])),
                             (2, dict(weapon_id_hint=None)), (2, dict(gauge_full=4)),
                             (2, dict(lives_with_current=3))):
            old = self.pair[seat]
            self.pair[seat] = {**old, **change}
            self.b = Bridge()
            self.move(busy=True)
            self.assertFalse(self.b.fragile, change)
            self.pair[seat] = old
        self.b = Bridge()
        self.move(recruit=True)
        self.assertFalse(self.b.enabled)

    def test_last_life_fan_never_latches_revival(self):
        self.fully_supplied()
        self.pair[1].update(lives_with_current=1, gauge_full=2, weapon_id_hint="0x024C")
        self.c[36]["hp"], self.c[37]["hp"] = 22, 5
        self.b.observe(100, self.s, self.c, recruit=False, rematch=False, low_pair=True)
        self.assertTrue(self.b.fragile)
        self.assertFalse(self.b.fan_revival)

    def test_a_spare_spear_life_does_not_block_the_casters_own_refill(self):
        self.fully_supplied()
        self.pair[2]["lives_with_current"] = 2
        self.move()
        self.assertTrue(self.b.enabled and self.b.emergency)
        self.assertTrue(self.b.cover)
        self.assertFalse(self.b.stocked or self.b.launcher)
        for row, key, val in ((self.pair[2], "item_candidates", None), (self.pair[2], "gauge_full", 4),
                              (self.pair[1], "lives_with_current", 2), (self.pair[2], "weapon_id_hint", None),
                              (self.pair[1], "weapon_id_hint", "0x024C")):
            prev, row[key] = row[key], val
            self.b = Bridge()
            self.move()
            self.assertFalse(self.b.emergency, key)
            row[key] = prev

    def test_full_reserves_wait_for_damage_before_refilling(self):
        self.fully_supplied()
        self.move()
        self.assertTrue(self.b.stocked)
        self.assertFalse(self.b.emergency)
        self.pair[1]["gauge_full"] = 1
        self.c[36]["hp"], self.c[37]["hp"] = 66, 31
        self.move(101)
        self.assertFalse(self.b.emergency)
        self.c[37]["hp"] = 30
        self.move(102)
        self.assertTrue(self.b.emergency)
        self.pair[1]["item_candidates"] = []
        self.c[37]["hp"] = 54
        self.move(103)
        self.assertTrue(self.b.emergency)
        self.move(104, recruit=True)
        self.assertFalse(self.b.stocked)
        self.assertFalse(self.b.enabled)

    def test_partial_reserves_keep_the_original_healthy_plan(self):
        for hp, bars in (((88, 24), (2, 4)), ((38, 87), (3, 5))):
            self.fully_supplied()
            self.b = Bridge()
            self.c[36]["hp"], self.c[37]["hp"] = hp
            self.pair[1]["gauge_full"], self.pair[2]["gauge_full"] = bars
            self.move()
            self.c[36]["hp"], self.c[37]["hp"] = 45, 33
            self.move(101)
            self.assertFalse(self.b.stocked)
            self.assertFalse(self.b.emergency)
        for change in (dict(lives_with_current=2), dict(item_candidates=None),
                       dict(item_candidates=[]), dict(item_candidates=[dict(id="0x021B", count=2)])):
            self.fully_supplied()
            self.b = Bridge()
            self.pair[1].update(change)
            self.move()
            self.assertFalse(self.b.stocked, change)

    def test_nearby_caster_and_healthy_partner_keep_ordinary_opening(self):
        self.m[36].update(world_x=1364, world_y=170)
        self.m[28]["world_y"] += 18
        self.assertIsNone(self.move(100))
        self.assertEqual((self.b.next_turn, self.b.cool[1], self.b.cool[2]), (0, 0, 0))
        self.c[28]["hp"] -= 10
        self.m[28].update(mode=8, world_y=190)
        self.assertIsNone(self.move(101))
        self.m[36]["world_x"] = 1300
        self.assertEqual(self.move(102)[2], "落雷术压制张郃")

    def test_opening_hold_does_not_steal_other_close_fights(self):
        for release in ("fan", "wounded", "spent", "fallen", "late", "far", "spare"):
            with self.subTest(release=release):
                self.setUp()
                self.m[36].update(world_x=1364, world_y=170)
                self.move(99, busy=True)
                if release == "fan":
                    self.pair[1]["weapon_id_hint"] = "0x024C"
                elif release == "wounded":
                    self.c[37]["hp"] = 36
                elif release == "spent":
                    self.pair[2]["gauge_full"] = 4
                elif release == "fallen":
                    self.m[28].update(mode=8, vertical_offset=-14)
                elif release == "late":
                    self.c[28]["hp"] = 512
                elif release == "far":
                    self.m[37]["world_x"] -= 80
                elif release == "spare":
                    self.pair[1]["lives_with_current"] = 2
                self.assertEqual(self.move(100, guarded={1})[0], 2)

    def test_spare_spear_keeps_melee_and_allows_ranged_cover(self):
        self.fully_supplied()
        self.pair[2]["lives_with_current"] = 2
        self.assertIsNone(self.move(100, guarded={1}))
        self.assertTrue(self.b.emergency and self.b.cover)
        self.assertEqual((self.b.next_turn, self.b.cool[2]), (0, 0))
        self.m[37]["world_x"] -= 80
        self.assertEqual(self.move(101, guarded={1}), (2, DOWN, "日月双华压制张郃"))
        self.setUp()
        self.fully_supplied()
        self.pair[2]["lives_with_current"] = 2
        self.assertEqual(self.move(100)[2], "落雷术压制张郃")

    def test_observed_attack_landing_interrupts_a_sweep_with_a_spare_life(self):
        for shape in (0x2F4B80, None):
            with self.subTest(shape=shape):
                self.setUp()
                self.fully_supplied()
                self.pair[2]["lives_with_current"] = 2
                self.targets[0]["shape"] = shape
                self.m[28].update(mode=3, vertical_offset=-20)
                self.assertEqual(self.move(100, guarded={1})[1], DOWN)
                self.m[28]["vertical_offset"] = 0
                action = self.move(101, guarded={1})
                if shape:
                    self.assertIsNone(action)
                else:
                    self.assertEqual(action[1], DOWN)

    def test_wait_for_grouped_targets_only_during_the_spare_partners_hit_stun(self):
        for situation in ("split", "together", "recovered", "single", "unknown"):
            with self.subTest(situation=situation):
                self.setUp()
                self.fully_supplied()
                self.pair[2]["lives_with_current"] = 2
                self.m[37]["mode"] = 2 if situation == "recovered" else 8
                self.c[29] = dict(role=41, form=41, hp=0 if situation == "single" else 352)
                if situation != "unknown":
                    gap = 28 if situation == "together" else 136
                    self.m[29] = dict(self.m[28], world_x=self.m[28]["world_x"]+gap)
                if situation == "split":
                    self.assertIsNone(self.move(100, guarded={2}))
                    self.assertEqual(self.b.next_turn, 0)
                    self.m[29]["world_x"] = 1408
                    self.assertEqual(self.move(101, guarded={2})[2], "落雷术压制张郃")
                else:
                    self.assertEqual(self.move(100, guarded={2})[2], "落雷术压制张郃")

    def test_hit_frame_keeps_the_partner_visible_without_a_controllable_seat(self):
        self.fully_supplied()
        self.pair[2]["lives_with_current"] = 2
        self.m[37]["mode"] = 8
        self.c[29] = dict(role=41, form=41, hp=352)
        self.m[29] = dict(self.m[28], world_x=1516, mode=1, vertical_offset=-44)
        self.b.observe(100, self.s, self.c, recruit=False, rematch=False)
        def cast(f):
            return self.b.poll(f, self.s, self.c, self.m, {1: self.pair[1]},
                               self.targets, (), (), busy=False)
        self.assertIsNone(cast(100))
        self.assertEqual(self.b.next_turn, 0)
        self.c[37]["hp"] = 0
        self.b.observe(101, self.s, self.c, recruit=False, rematch=False)
        self.assertEqual(cast(101)[2], "落雷术压制张郃")

    def _wounded_spear(self):
        self.fully_supplied()
        self.c[36]["hp"], self.c[37]["hp"] = 21, 3
        self.pair[1].update(weapon_id_hint="0x024C", gauge_full=4)
        self.b.observe(99, self.s, self.c, recruit=False, rematch=False, low_pair=True)
        self.assertTrue(self.b.fragile)
        self.s["section_signal"] = 5
        self.c[29] = dict(role=41, form=41, hp=352)
        self.m[29] = dict(self.m[28], world_x=1490, mode=1)
        self.targets.append(dict(slot=2, center_x=410))

    def _last_string(self):
        self.fully_supplied()
        self.c[36]["hp"], self.c[37]["hp"] = 7, 16
        self.pair[1]["gauge_full"] = 3
        self.b.observe(99, self.s, self.c, recruit=False, rematch=False, low_pair=True)
        self.assertTrue(self.b.fragile)
        self.m[28]["world_y"] += 22

    def test_short_string_preserves_partner_and_no_empty_cooldown(self):
        self._last_string()
        self.assertIsNone(self.move(100, guarded={1}))
        self.assertEqual((self.b.cool[2], self.b.next_turn), (0, 0))
        self.assertEqual(self.move(101)[0], 1)
        self.assertEqual(self.b.cool[2], 0)

    def test_short_string_releases_if_the_enemy_breaks_away(self):
        self._last_string()
        self.m[28]["mode"], self.m[36]["mode"] = 8, 6
        self.pair[1]["gauge_full"] = 5
        self.assertIsNone(self.move(100, guarded={1}))
        self.m[28]["world_x"] += 76
        self.assertEqual(self.move(101, guarded={1}), (2, DOWN, "日月双华压制张郃"))

    def test_no_indefinite_hold_or_wait_against_airborne_foe(self):
        self._last_string()
        for f in range(100, 220):
            self.assertIsNone(self.move(f, guarded={1}))
        self.assertEqual(self.move(220, guarded={1})[0], 2)
        self.setUp()
        self._last_string()
        self.m[28]["vertical_offset"] = -23
        self.assertEqual(self.move(100, guarded={1})[0], 2)

    def test_wait_for_a_short_rush_line_during_the_entrance_only(self):
        self._wounded_spear()
        self.m[28]["world_y"] += 19
        self.assertIsNone(self.move(100, guarded={1}))
        self.assertEqual((self.b.next_turn, self.b.cool[2]), (0, 0))
        self.assertTrue(self.b.overlap)
        self.assertFalse(self.b.rescue)
        self.m[28]["world_y"] -= 6
        self.assertEqual(self.move(101, guarded={1}), (2, LEFT, "猛龙出闸压制张郃"))

    def test_wait_never_blocks_a_ranged_attack_indefinitely(self):
        self._wounded_spear()
        self.m[28]["world_y"] += 20
        for f in range(100, 115):
            self.assertIsNone(self.move(f, guarded={1}))
        self.assertEqual(self.move(115, guarded={1}), (2, DOWN, "日月双华压制张郃"))
        self.setUp()
        self._wounded_spear()
        self.m[28].update(world_y=202, world_x=1450)
        self.assertEqual(self.move(100, guarded={1})[1], DOWN)

    def test_abort_close_attack_landing_but_not_a_juggle(self):
        for mode in (3, 8):
            with self.subTest(mode=mode):
                self.setUp()
                self._wounded_spear()
                self.m[28].update(mode=mode, vertical_offset=-20)
                self.assertEqual(self.move(100, guarded={1})[1], DOWN)
                self.m[28]["vertical_offset"] = 0
                action = self.move(101, guarded={1})
                if mode == 3:
                    self.assertIsNone(action)
                else:
                    self.assertEqual(action[1], DOWN)

    def test_wounded_spear_heals_then_continues_against_the_survivor(self):
        self._wounded_spear()
        self.move(100, busy=True)
        self.c[28]["hp"] = 0
        self.m[29]["mode"] = 2
        self.pair[2]["gauge_full"] = 2
        self.assertIsNone(self.move(101, guarded={1}, rematch=True))
        self.assertTrue(self.b.rescue and self.b.overlap)
        self.c[37]["hp"] = 27
        self.s["section_signal"] = 6
        self.assertEqual(self.move(102, guarded={1}, rematch=True), (2, DOWN, "日月双华压制孟获"))

    def test_missing_overlap_or_partner_cannot_enable_the_relay(self):
        for issue in ("no overlap", "dead", "spare life"):
            with self.subTest(issue=issue):
                self.setUp()
                self._wounded_spear()
                if issue != "no overlap":
                    self.move(100, busy=True)
                self.c[28]["hp"] = 0
                if issue == "dead":
                    self.c[36]["hp"] = 0
                if issue == "spare life":
                    self.pair[1]["lives_with_current"] = 2
                self.assertIsNone(self.move(100 if issue == "no overlap" else 101, rematch=True))
                self.assertFalse(self.b.rescue)

    def test_meng_huo_must_overlap_then_outlast_zhang_he(self):
        self.fully_supplied()
        self.move(100, busy=True)
        self.c[29] = dict(role=41, form=41, hp=352)
        self.m[29] = self.m[28].copy()
        self.targets = [dict(slot=2, center_x=300)]
        self.move(101, busy=True)
        self.assertTrue(self.b.overlap)
        self.c[28]["hp"] = 1
        self.assertIsNone(self.move(102, rematch=True))
        self.c[28]["hp"] = 0
        self.pair[1]["gauge_full"] = 1
        self.assertEqual(self.move(103, rematch=True), (2, LEFT, "猛龙出闸压制孟获"))
        self.assertFalse(self.b.emergency)
        self.assertIsNone(self.move(104, rematch=True, guarded={2}))
        self.c[36]["hp"] = 0
        self.assertIsNone(self.move(105, rematch=True))
        self.assertFalse(self.b.enabled)

    def test_no_late_takeover_of_unrelated_fights(self):
        self.fully_supplied()
        self.move(100, busy=True)
        self.c[28] = dict(role=41, form=41, hp=352)
        self.assertIsNone(self.move(101))
        self.assertFalse(self.b.enabled)
        self.move(110)
        self.assertFalse(self.b.stocked)

    def test_fan_fights_leave_more_room_for_the_partner(self):
        self.pair[1]["weapon_id_hint"] = "0x024C"
        self.move()
        self.assertEqual(self.b.next_turn, 198)
        for f in range(101, 198):
            self.assertIsNone(self.move(f, guarded={1}))
        self.assertEqual(self.move(198), (2, LEFT, "猛龙出闸压制张郃"))

    def test_rush_is_a_single_target_move(self):
        self.targets.append(dict(slot=2, center_x=265))
        self.c[29] = dict(role=60, form=60, hp=55)
        self.m[29] = dict(self.m[28], world_x=1360)
        self.assertEqual(self.move(100, guarded={1}), (2, DOWN, "日月双华压制张郃"))
        self.m[29]["world_y"] += 30
        # The path cleared, but we already sent the first down input.
        self.assertEqual(self.move(101, guarded={1}), (2, DOWN, "日月双华压制张郃"))

    def test_recheck_must_validate_the_original_command(self):
        self.m[28].update(world_x=1385, world_y=205)
        for age in range(7):
            key = DOWN if age < 3 else DOWN | RIGHT if age < 6 else RIGHT | B
            self.assertEqual(self.move(100+age, guarded={1}), (2, key, "日月双华压制张郃"))
        self.assertEqual(self.b.next_turn, 168)
        self.assertEqual(self.b.cool[2], 235)

    def test_critical_partner_gets_cover_if_a_sweep_closes_too_early(self):
        self.c[36]["hp"], self.c[37]["hp"] = 23, 40
        self.m[28]["world_x"] = 1428
        for age in range(6):
            self.assertEqual(self.move(100 + age, guarded={1})[0], 2)
        self.c[36]["hp"] = 3
        self.m[36]["mode"] = 6
        self.m[37]["world_x"] += 20
        self.assertIsNone(self.move(106, guarded={1}))
        self.assertTrue(self.b.protect_lane)
        self.c[36]["hp"], self.m[36]["mode"] = 0, 11
        self.pair.pop(1)
        for f in range(107, 240):
            self.assertIsNone(self.move(f))
        self.assertEqual(self.b.cool[2], 235)
        self.m[28]["world_x"] += 30
        self.assertEqual(self.move(240), (2, DOWN, "日月双华压制张郃"))
        self.move(242)
        self.assertFalse(self.b.protect_lane)

    def test_partner_able_to_take_another_hit_keeps_the_sweep(self):
        self.c[36]["hp"], self.c[37]["hp"] = 23, 40
        self.m[28]["world_x"] = 1428
        for age in range(6):
            self.move(100 + age, guarded={1})
        self.c[36]["hp"], self.m[36]["mode"] = 9, 6
        self.m[37]["world_x"] += 20
        self.assertEqual(self.move(106, guarded={1}), (2, RIGHT | B, "日月双华压制张郃"))
        self.assertFalse(self.b.protect_lane)

    def test_wounded_spear_aborts_on_near_landing_without_switching_skills(self):
        for hp, lives, dx, dy, z, mode, cancel in (
                (17, 1, 25, -8, 0, 8, True), (24, 1, 48, 13, 0, 8, True),
                (25, 1, 25, -8, 0, 8, False), (17, 2, 25, -8, 0, 8, False),
                (17, 1, 49, -8, 0, 8, False), (17, 1, 25, 14, 0, 8, False),
                (17, 1, 25, -8, -2, 8, False), (17, 1, 25, -8, 0, 2, False)):
            with self.subTest(hp=hp, lives=lives, dx=dx, dy=dy, z=z, mode=mode):
                self.setUp()
                self.c[36]["hp"], self.c[37]["hp"] = 67, hp
                self.pair[2].update(gauge_full=4, lives_with_current=lives)
                self.m[36]["mode"] = 6
                foe = self.m[28]
                foe.update(world_x=1317, world_y=174, mode=8, vertical_offset=-11)
                self.assertEqual(self.move(100), (2, DOWN, "日月双华压制张郃"))
                foe.update(world_x=1300 + dx, world_y=182 + dy, vertical_offset=z, mode=mode)
                result = self.move(101)
                if cancel:
                    self.assertIsNone(result)
                    self.assertIsNone(self.b.cast)
                    self.assertIsNone(self.move(102))
                else:
                    self.assertEqual(result, (2, DOWN, "日月双华压制张郃"))

    def test_recheck_cancels_if_original_range_or_direction_is_lost(self):
        for x, y in ((1490, 218), (1210, 202), (1315, 182)):
            with self.subTest(x=x, y=y):
                self.setUp()
                self.m[28]["world_y"] += 20
                self.assertEqual(self.move(100, guarded={1})[1], DOWN)
                self.m[28].update(world_x=x, world_y=y)
                self.assertIsNone(self.move(101, guarded={1}))
                self.assertIsNone(self.b.cast)

    def test_new_blocker_stops_a_rush_without_switching_to_a_sweep(self):
        self.assertEqual(self.move(100, guarded={1}), (2, LEFT, "猛龙出闸压制张郃"))
        self.targets.append(dict(slot=2, center_x=265))
        self.c[29] = dict(role=60, form=60, hp=55)
        self.m[29] = dict(self.m[28], world_x=1360)
        self.assertIsNone(self.move(101, guarded={1}))
        self.assertIsNone(self.b.cast)

    def test_no_turn_reserved_without_a_first_direction(self):
        self.m[28]["world_y"] += 24
        self.assertIsNone(self.move(100, guarded={1}))
        self.assertEqual((self.b.next_turn, self.b.cool[2]), (0, 0))
        self.m[28]["world_y"] -= 1
        self.assertEqual(self.move(101, guarded={1})[1], DOWN)

    def test_ship_keeps_the_same_sweep_through_the_wider_recheck(self):
        self.s.update(chapter=4, phase_byte=10, section_signal=3)
        self.c[28].update(role=35, form=35)
        self.c[36]["hp"] = 85
        self.m[28]["world_y"] += 20
        b = Stern()
        for f in range(10, 17):
            b.observe_ship(f, self.s, self.c)
            act = b.poll(f, self.s, self.c, self.m, self.pair, self.targets, {1}, (), busy=False)
            self.assertEqual(act[2], "日月双华压制甘宁")
        self.assertEqual(act[1], RIGHT | B)

    def test_a_rush_keeps_its_original_side_during_turnaround(self):
        self.assertEqual(self.move(100, occupied={1})[1], LEFT)
        self.s["sprites"][1] = (120, 80, 40, 64, 6, 1, 0)
        self.assertEqual(self.move(101, occupied={1})[1], LEFT)
        self.m[28]["world_x"] = 1220
        self.assertIsNone(self.move(102, occupied={1}))

    def test_no_cast_for_other_objectives_or_a_wounded_opening(self):
        self.assertIsNone(self.move(recruit=True))
        self.assertIsNone(self.move(rematch=True))
        self.c[36]["hp"] = 10
        self.assertIsNone(self.move())
        self.c[36]["hp"] = 88
        self.assertIsNone(self.move(101))

    def test_low_health_spear_with_a_spare_life_can_launch(self):
        self.c[37]["hp"] = 14
        self.pair[2]["lives_with_current"] = 2
        self.assertEqual(self.move(guarded={1}), (2, DOWN, "子龙朱雀压制张郃"))
        self.m[28]["world_y"] += 29
        self.assertIsNone(self.move(101, guarded={1}))

    def test_last_life_does_not_inherit_the_spare_life_opening(self):
        self.c[37]["hp"] = 14
        self.assertIsNone(self.move())
        self.pair[2]["lives_with_current"] = 2
        self.assertIsNone(self.move(101))

    def test_remember_which_partner_started_and_check_state_on_every_input(self):
        for change in ("bar", "weapon", "hurt", "change", "lost", "map", "menu", "blocked"):
            with self.subTest(change=change):
                self.setUp()
                self.assertIsNotNone(self.move())
                if change == "bar":
                    self.pair[1]["gauge_full"] = 2
                elif change == "weapon":
                    self.pair[1]["weapon_id_hint"] = "0x024C"
                elif change == "hurt":
                    self.c[36]["hp"] -= 1
                elif change == "change":
                    self.c[28].update(role=41, form=41)
                elif change == "lost":
                    self.targets.clear()
                elif change == "map":
                    self.s["phase_byte"] = 5
                elif change == "menu":
                    self.pair[2]["open_panel"] = "items"
                self.assertIsNone(self.move(101, busy=change == "blocked"))

    def test_bridge_section_change_preserves_cooldown_not_an_interrupted_cast(self):
        self.assertIsNotNone(self.move())
        self.s["section_signal"] = 5
        self.b.observe(101, self.s, self.c, recruit=False, rematch=False)
        self.assertIsNone(self.move(102))
        self.assertIsNone(self.move(103))

    def test_second_boss_and_last_bar(self):
        self.c[30] = dict(role=41, form=41, hp=352)
        self.m[30] = dict(self.m[28], world_x=1460)
        self.targets = [dict(slot=3, center_x=333)]
        self.pair[2]["gauge_full"] = 1
        self.assertIsNone(self.move(guarded={1}))
        self.c[37]["hp"] = 21
        self.assertEqual(self.move(101, guarded={1}), (2, DOWN, "日月双华压制孟获"))

    def test_malformed_or_out_of_range_input_never_starts_a_motion(self):
        self.pair[2]["weapon_id_hint"] = None
        self.assertIsNone(self.move(guarded={1}))
        self.pair[2]["weapon_id_hint"] = "0x0243"
        self.m[28]["world_x"] = 1700
        self.assertIsNone(self.move(101))
        self.m[28].pop("vertical_offset")
        self.assertIsNone(self.move(102))
        self.assertIsNone(pick(1, self.pair[1], 28, {28}, self.s, self.c, self.m))


if __name__ == "__main__":
    unittest.main()
