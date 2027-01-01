"""Nanjun ice fan, stacked books and observed launch confirmation."""
import unittest
from types import SimpleNamespace

if __package__:
    from .live_casts import attempts
    from .live_duo_weapons import WeaponRoutes
    from .live_ice_sun import IceSun
    from .live_sun_sword import DRAGON, MILITIA, SwordCover, SwordReturn, SwordRiver
    from .live_fan_palace import FanPalace
    from .pgm import A, B, D, DOWN, LEFT, RIGHT, UP
    from .test_live_sun_pair import actor, foot, inventory
else:
    from live_casts import attempts
    from live_duo_weapons import WeaponRoutes
    from live_ice_sun import IceSun
    from live_sun_sword import DRAGON, MILITIA, SwordCover, SwordReturn, SwordRiver
    from live_fan_palace import FanPalace
    from pgm import A, B, D, DOWN, LEFT, RIGHT, UP
    from test_live_sun_pair import actor, foot, inventory


class IceSunTests(unittest.TestCase):
    def setUp(self):
        self.plan = IceSun()
        self.one = dict(character_id=5, weapon_id_hint="0x024D", gauge_full=1,
                        panel_closed=True, sprite_index=0, lives_with_current=1)
        self.two = dict(self.one, character_id=11, weapon_id_hint="0x0243", gauge_full=4)
        inventory(self.one, "0x0230", 2)
        inventory(self.two, "0x0225", 2)
        self.s = dict(chapter=5, chapter_signal=7, phase_byte=3, section_signal=6,
                      boss=dict(name="孙权", slot=1, hp_width=1408), players={1: self.one, 2: self.two},
                      sprites=[(0, 0, 16, 32, 8, 1, 1)], pause_combat=False, effects={})
        self.c = {28: actor(9, 1408), 36: actor(5, 12), 37: actor(13, 14)}
        self.m = {28: dict(foot(1650), world_y=210), 36: dict(foot(1542), world_y=247),
                  37: dict(foot(1431), world_y=247)}
        self.frame = 0

    def step(self):
        self.frame += 1
        move = self.plan.poll(self.frame, self.s, self.c, self.m)
        return move[0] if move else None

    def start(self):
        self.assertEqual([self.step() for _ in range(12)], [(0, 0)]*12)
        self.assertEqual([self.step()[0] for _ in range(6)], [UP]*3 + [DOWN | B]*3)

    def lift(self):
        self.start()
        self.one["gauge_full"] = 0
        self.m[28].update(mode=12, vertical_offset=-20)
        self.s["effects"]["bagua"] = dict(stone_ticks=315)
        self.assertEqual(self.step(), (0, D))

    def hit(self):
        self.lift()
        inventory(self.two, "0x0225", 1)
        self.assertEqual(self.step(), (0, 0))
        self.m[36].update(world_x=1612, world_y=210)
        self.m[37].update(world_x=1615, world_y=210)
        self.s["effects"]["bagua"]["stone_ticks"] = 154
        self.assertEqual(self.step(), (RIGHT | A, 0))
        self.assertTrue(self.plan.paid)

    def test_sword_turns_zhao_yun_and_waits_for_damage_and_a_later_airborne_target(self):
        self.s.update(section_signal=4)
        self.one.update(weapon_id_hint="0x0262")
        self.lift()
        inventory(self.two, "0x0225", 1)
        self.assertEqual(self.step(), (0, 0))
        self.m[36].update(world_x=1610, world_y=210)
        self.m[37].update(world_x=1620, world_y=204)
        self.s["effects"]["bagua"]["stone_ticks"] = 154
        self.assertEqual(self.step(), (RIGHT | A, RIGHT))
        self.m[28].update(world_x=1710, mode=8, vertical_offset=-85)
        self.step()
        self.assertIsNone(self.plan.launch)
        self.c[28].update(hp=1382)
        self.m[28].update(world_x=1674)
        self.step()
        self.assertIsNone(self.plan.launch)
        self.m[28].update(world_x=1710)
        self.assertEqual(self.step(), (0, DOWN))
        self.assertIsNotNone(self.plan.launch)

    def test_only_sword_fast_route_can_start_with_section_four(self):
        self.s.update(section_signal=4)
        self.assertIsNone(self.step())
        self.one.update(weapon_id_hint="0x0262")
        self.s.update(section_signal=6)
        self.assertIsNone(self.step())

    def test_second_lift_needs_spare_meters_and_a_real_left_rebound(self):
        self.one.update(weapon_id_hint="0x0262")
        self.m[36].update(world_x=1736, world_y=200)
        self.m[28].update(world_x=1845, world_y=236, vertical_offset=-6, mode=3)
        self.c[28].update(hp=761)
        self.assertTrue(SwordReturn.ready(self.s, self.c, self.m))
        for p in (self.one, self.two):
            p["gauge_full"] = 0
            self.assertFalse(SwordReturn.ready(self.s, self.c, self.m))
            p["gauge_full"] = 1
        plan = SwordReturn(100)
        poll = lambda f: plan.poll(f, self.s, self.c, self.m)
        self.assertEqual(poll(100)[0], (UP, 0))
        self.assertEqual(poll(190)[0], (0, 0))
        self.m[28].update(world_x=1535, world_y=247, mode=12, vertical_offset=-24)
        self.assertEqual(poll(193)[0], (0, 0))
        self.m[36].update(world_x=1575, world_y=245)
        self.m[37].update(world_x=1565, world_y=241)
        self.assertEqual(poll(323)[0], (LEFT | A, LEFT))
        self.m[28].update(world_x=1490, mode=8, vertical_offset=-91)
        self.assertEqual(poll(352)[0], (0, 0))
        self.c[28]["hp"] -= 26
        self.m[28].update(world_x=1580)
        self.assertEqual(poll(353)[0], (0, 0))
        self.m[28].update(world_x=1490)
        self.assertEqual(poll(354)[0], (0, DOWN))
        self.assertEqual(plan.launch, 354)
        self.two.update(open_panel="items")
        self.assertIsNone(poll(355))

    def test_sword_with_one_bar_waits_for_the_lower_leopards_to_close(self):
        self.s.update(boss=None, section_signal=4)
        self.one.update(weapon_id_hint="0x0262", gauge_pixels=48)
        self.m[36].update(world_x=1758, world_y=190)
        self.m[37].update(world_x=1615, world_y=204)
        for slot, (x, y) in enumerate(((1529, 247), (1395, 247), (1406, 180), (1310, 216)), 28):
            self.c[slot] = actor(69, 112)
            self.m[slot] = dict(foot(x), world_y=y)
        palace = FanPalace()
        palace.cats, palace.storm = 50, None
        self.assertEqual(palace.poll(170, self.s, self.c, self.m)[0], (0, 0))
        self.assertTrue(palace.regroup)
        self.assertIsNone(palace.storm)
        self.m[30].update(world_x=1507, world_y=192)
        self.m[31].update(world_x=1502, world_y=247)
        self.assertEqual(palace.poll(194, self.s, self.c, self.m)[0], (LEFT, 0))
        self.assertEqual(palace.storm, 194)
        self.assertEqual(palace.targets, (1, 2, 3, 4))
        for slot in range(28, 32):
            self.c[slot]["hp"] = 0
        self.m[36].update(world_x=1478, world_y=247)
        self.assertEqual(palace.poll(694, self.s, self.c, self.m)[0], (RIGHT, 0))

    def test_water_troops_only_on_a_fresh_stand_up_and_no_half_command_after_a_gap(self):
        self.one.update(weapon_id_hint="0x0262", gauge_full=0)
        self.two.update(gauge_full=3)
        self.m[36].update(world_x=1802, world_y=218)
        self.m[37].update(world_x=1820, world_y=227)
        self.m[28].update(world_x=1871, world_y=247)
        self.c[28].update(hp=684)
        self.assertFalse(SwordRiver.ready(self.s, self.c, self.m))
        inventory(self.one, "0x0223", 2)
        self.assertTrue(SwordRiver.ready(self.s, self.c, self.m))
        self.plan.done = self.plan.sword = True
        self.assertIsNone(self.step())
        self.plan.strike, self.frame = 50, 180
        self.m[28]["mode"] = 8
        self.assertIsNone(self.step())
        self.m[28]["mode"] = 2
        self.assertEqual(self.step(), (D, DOWN))
        self.assertEqual(self.plan.river.launch, 182)
        self.frame += 1
        self.assertIsNone(self.step())
        self.assertIsNone(self.step())

    def test_gate_requires_both_expected_weapons_and_left_corner(self):
        self.assertIsNone(WeaponRoutes().poll(1, self.s, self.c, self.m, busy=True))
        for k, v in (("chapter_signal", 6), ("phase_byte", 0), ("section_signal", 7),
                     ("boss", dict(name="周泰")), ("second_boss", dict(name="曹操"))):
            self.assertIsNone(WeaponRoutes().poll(1, dict(self.s, **{k: v}), self.c, self.m))
        self.assertIsNone(WeaponRoutes().poll(1, self.s, {**self.c, 38: actor(2, 50)}, self.m))
        self.one["weapon_id_hint"] = "0x024C"
        self.assertIsNone(self.step())
        self.one["weapon_id_hint"] = "0x024D"
        self.m[36]["world_y"] = 175
        self.assertIsNone(self.step())
        self.m[36]["world_y"] = 247
        self.assertEqual(WeaponRoutes().poll(1, self.s, self.c, self.m)[0], (0, 0))

    def test_missed_lift_never_uses_book_or_recasts(self):
        self.start()
        for _ in range(70):
            self.assertIn(self.step(), (None, (0, 0)))
        self.assertTrue(self.plan.done)
        self.assertIsNone(self.plan.book)

    def test_stack_is_debited_once_and_requires_displacement(self):
        self.hit()
        self.m[28].update(mode=8, vertical_offset=-68)
        self.c[28]["hp"] -= 21
        for _ in range(8):
            self.assertEqual(self.step()[1], 0)
        self.m[28]["world_x"] += 18
        self.assertEqual([self.step()[1] for _ in range(8)], [DOWN]*4 + [UP | B]*4)

    def test_fast_entry_before_boss_hud_waits_for_a_longer_hit_confirm(self):
        self.s.update(section_signal=5, boss=None)
        self.lift()
        self.assertTrue(self.plan.early)
        inventory(self.two, "0x0225", 1)
        self.assertEqual(self.step(), (0, 0))
        self.m[36].update(world_x=1612, world_y=210)
        self.m[37].update(world_x=1620, world_y=210)
        self.s["effects"]["bagua"] = dict(stone_ticks=154)
        self.assertEqual(self.step(), (RIGHT | A, 0))
        self.m[28].update(world_x=1673, mode=8, vertical_offset=-65)
        self.c[28]["hp"] -= 21
        self.assertEqual(self.step()[1], 0)
        self.m[28]["world_x"] += 1
        self.assertEqual([self.step()[1] for _ in range(8)], [DOWN]*4 + [UP | B]*4)

    def test_upper_lane_shoots_left_only_when_leopard_and_boss_converge(self):
        self.plan.withdraw = 1200
        self.c[28]["hp"] = 622
        self.m[36].update(world_x=1463, world_y=168)
        self.m[37].update(world_x=1624, world_y=168)
        self.m[28].update(world_x=1501, world_y=218)
        cat = dict(foot(1575), world_y=197)

        def go(frame, cats):
            return self.plan._upper_lane(frame, self.s, self.c, self.m, cats)[0][1]

        self.assertFalse(go(1500, []) & B)
        self.assertNotIn("near", self.plan.stages)
        self.assertEqual(go(1501, [cat]), LEFT | DOWN)
        self.m[37].update(world_x=1600, world_y=177)
        self.m[28].update(world_x=1522, world_y=211)
        self.assertEqual([go(f, [cat]) for f in range(1502, 1517)],
                         [RIGHT]*3 + [RIGHT | DOWN]*3 + [DOWN]*3 + [LEFT | DOWN]*3 + [LEFT | B]*3)
        self.assertEqual(self.plan.fire, 1502)
        self.assertEqual(go(1517, []), 0)

    def test_fire_and_rush_protect_the_last_gauge(self):
        self.two["gauge_full"] = 1
        self.plan.stages["near"] = 15
        self.assertIsNone(self.plan._upper_lane(16, self.s, self.c, self.m, [foot(1600)]))
        self.assertIsNone(self.plan.fire)
        self.plan = IceSun()
        self.plan.stages = dict(near=15, pushed=275)
        self.plan.fire = 30
        self.assertIsNone(self.plan._upper_lane(280, self.s, self.c, self.m, []))
        self.assertIsNone(self.plan.chase)

    def test_absent_hud_is_not_enough_to_start_outside_fast_entry(self):
        self.s["boss"] = None
        self.assertIsNone(self.step())
        self.s.update(section_signal=5)
        self.c[28] = actor(69, 112)
        self.assertIsNone(self.step())
        self.assertIsNone(self.plan.start)

    def test_last_meter_kept_for_sun_when_archers_can_cover_the_leopards(self):
        self.s.update(boss=None, section_signal=5)
        palace = FanPalace()
        palace.cats, palace.storm = 1, None
        for slot, (x, y) in enumerate(((1553, 247), (1410, 247), (1526, 180), (1430, 180)), 28):
            self.c[slot] = actor(69, 112)
            self.m[slot] = dict(foot(x), world_y=y)
        self.m[36].update(world_x=1769, world_y=193)
        self.m[37].update(world_x=1614, world_y=202)
        self.two["gauge_full"] = 3
        self.assertIsNone(palace.poll(199, self.s, self.c, self.m))
        self.two["gauge_full"] = 4
        keys = [palace.poll(f, self.s, self.c, self.m)[0] for f in range(200, 215)]
        self.assertEqual([k[0] for k in keys], [0]*15)
        self.assertEqual([k[1] for k in keys[-3:]], [LEFT | B]*3)
        self.assertEqual(palace.cover_targets, (1, 2, 3, 4))
        ctl = SimpleNamespace(weapon_routes=SimpleNamespace(palace=palace))
        self.assertEqual(list(attempts(214, ctl)), [(2, 200, LEFT, "41236B", "火弓阵", (1, 2, 3, 4))])
        self.assertIsNone(palace.storm)
        self.assertIsNone(palace.poll(370, self.s, self.c, self.m))

    def test_turn_for_reinforcement_only_after_the_lower_lane_is_safe(self):
        self.s.update(boss=None, section_signal=5)
        self.two["gauge_full"] = 3
        palace = FanPalace()
        palace.cats, palace.storm, palace.fire = 1, None, 100
        palace.volley, palace.last_cover = None, 389
        self.m[36].update(world_x=1491, world_y=247, mode=3)
        self.m[37].update(world_x=1440, world_y=247, mode=3)
        for slot, (x, y) in enumerate(((1661, 233), (1810, 247), (1605, 214)), 28):
            self.c[slot] = actor(69, 112)
            self.m[slot] = dict(foot(x), world_y=y, mode=1 if slot == 29 else 2)
        for f in range(390, 400):
            self.assertFalse(palace.poll(f, self.s, self.c, self.m)[0][1] & B)
        self.assertIsNone(palace.volley)
        self.m[30]["world_y"] = 215
        self.assertEqual([palace.poll(f, self.s, self.c, self.m)[0][1] for f in range(400, 406)],
                         [UP]*3 + [DOWN | B]*3)
        ctl = SimpleNamespace(weapon_routes=SimpleNamespace(palace=palace))
        self.assertEqual(list(attempts(405, ctl)), [(2, 400, RIGHT, "82B", "长枪阵", (1, 2, 3))])
        self.assertFalse(list(attempts(406, ctl)))

    def test_miss_or_missing_dragon_cannot_force_a_second_formation(self):
        self.plan.withdraw = 10
        self.plan.stages.update(free=60)
        self.m[36].update(world_x=1500, world_y=168)
        self.m[37].update(world_x=1565, world_y=168)
        self.m[28].update(world_x=1280, world_y=175, mode=8)
        self.c[28]["hp"] = 570
        self.one["gauge_full"] = 0
        self.two["gauge_full"] = 1
        self.assertIsNone(self.plan._restore(280, self.s, self.c, self.m, []))
        self.assertIsNone(self.plan.dragon)
        self.plan = IceSun()
        self.plan.stages.update(free=60)
        inventory(self.two, "0x0212", 1)
        self.assertEqual(self.plan._restore(280, self.s, self.c, self.m, [])[0][1], D)
        self.m[28].update(mode=2, world_x=1611)
        inventory(self.two, "0x022D", 1)
        for f in range(281, 285):
            self.assertFalse(any(key & (B | D) for key in self.plan._restore(f, self.s, self.c, self.m, [])[0]))
        self.assertIsNone(self.plan.last_cast)
        self.s["effects"] = dict(artifact_counters={"0x0212": 24})
        self.one["gauge_full"] = self.two["gauge_full"] = 5
        self.assertEqual(self.plan._restore(285, self.s, self.c, self.m, [])[0], (UP, 0))

    def test_never_retries_if_item_is_still_held(self):
        self.lift()
        for _ in range(41):
            move = self.step()
            if move:
                self.assertFalse(move[1] & D)
        self.assertFalse(self.plan.paid)
        self.assertTrue(self.plan.done)

    def test_reversed_seats_duplicate_boss_or_missing_book_give_way(self):
        self.m[36]["world_x"], self.m[37]["world_x"] = 1431, 1542
        self.assertIsNone(self.step())
        self.m[36]["world_x"], self.m[37]["world_x"] = 1542, 1431
        self.c[29] = actor(9, 700)
        self.assertIsNone(self.step())
        del self.c[29]
        inventory(self.two, "0x0230", 2)
        self.assertIsNone(self.step())

    def test_recheck_before_first_cast(self):
        self.assertEqual([self.step() for _ in range(12)], [(0, 0)]*12)
        self.m[28]["world_x"] = self.m[36]["world_x"]-20
        self.assertIsNone(self.step())
        self.assertTrue(self.plan.done)
        self.assertIsNone(self.plan.book)

    def test_false_lift_does_not_spend_a_book(self):
        self.start()
        self.m[28].update(mode=12, vertical_offset=-20)
        self.assertIsNone(self.step())
        self.assertIsNone(self.plan.book)
        self.assertTrue(self.plan.done)

    def test_no_gauge_for_zhaoyun_preserves_book(self):
        self.start()
        self.one["gauge_full"] = 0
        self.two["gauge_full"] = 0
        self.m[28].update(mode=12, vertical_offset=-20)
        self.assertIsNone(self.step())
        self.assertIsNone(self.plan.book)

    def test_delay_new_lane_until_actual_movement_then_fire_once(self):
        # The same blocked approach can clear late. The remaining time is local to this phase.
        self.plan.stages = {k: 1 for k in ("stagger", "brace", "hurt", "high", "tossed", "over", "rising")}
        self.c[28]["hp"] = 521
        self.m[28].update(world_x=1479, world_y=230)
        self.m[36].update(world_x=1598, world_y=168)
        self.m[37].update(world_x=1387, world_y=172)

        def go(index):
            return self.plan._lower_line(index, self.s, self.c, self.m, [])[0][1]

        for f in range(30200, 30225):
            self.assertEqual(go(f), RIGHT)
        self.assertIsNone(self.plan.flank)
        self.m[28]["world_y"] = 220
        self.assertEqual([go(f) for f in range(30225, 30233)], [DOWN]*4 + [UP | B]*4)
        self.assertEqual(self.plan.flank, 30225)
        self.two["gauge_full"] = 1
        self.assertFalse(go(30233) & B)

    def test_expired_formation_releases_both_seats(self):
        self.assertEqual(self.step(), (0, 0))
        self.assertFalse(self.plan._ready(self.frame, "closing", False, 2))
        self.assertEqual(self.step(), (0, 0))
        self.assertEqual(self.step(), (0, 0))
        self.assertIsNone(self.step())
        self.assertTrue(self.plan.done)

    def test_midfight_snapshot_without_event_history_never_replays_book(self):
        self.lift()
        del self.plan.stages
        self.assertIsNone(self.step())
        self.assertTrue(self.plan.done)

    def test_pulse_cannot_continue_after_slot_reuse_or_interruption(self):
        self.hit()
        self.c[28]["hp"] = 0
        self.assertIsNone(self.step())
        self.c[28]["hp"] = 1408
        self.assertIsNone(self.step())
        self.assertTrue(self.plan.done)


class SwordCoverTests(unittest.TestCase):
    def setUp(self):
        self.p = dict(character_id=5, weapon_id_hint="0x0262", gauge_full=0, panel_closed=True)
        self.q = dict(character_id=11, weapon_id_hint="0x0243", gauge_full=0, panel_closed=True)
        self.s = dict(players={1: self.p, 2: self.q}, effects={})
        self.c = {28: actor(9, 761), 36: actor(5, 5), 37: actor(13, 27)}
        self.m = {28: dict(foot(1837), mode=8, world_y=230), 36: dict(foot(1730), world_y=203),
                  37: dict(foot(1789), world_y=211)}
        self.cover = SwordCover(100)

    def test_requires_both_usable_items_and_a_down_boss_by_the_gate(self):
        inventory(self.q, MILITIA, 1)
        self.assertFalse(SwordCover.ready(self.s, self.c, self.m))
        self.q.update(inventory_slot_count=2)
        self.q["item_candidates"].append(dict(slot=2, id=DRAGON, count=1))
        self.assertTrue(SwordCover.ready(self.s, self.c, self.m))
        for change in (dict(mode=3), dict(vertical_offset=-18), dict(world_x=1400)):
            self.assertFalse(SwordCover.ready(self.s, self.c, {**self.m, 28: dict(self.m[28], **change)}))
        self.p["gauge_full"] = 1
        self.assertFalse(SwordCover.ready(self.s, self.c, self.m))

    def test_short_hud_gap_is_only_safe_after_the_militia_wheel_has_finished(self):
        self.cover.upper = 102
        self.cover.militia = SimpleNamespace(done=False, sent=106)
        self.assertFalse(self.cover.after_militia(self.s))
        self.cover.militia.done = True
        self.assertTrue(self.cover.after_militia(self.s))
        self.cover.turn = 120
        self.assertFalse(self.cover.after_militia(self.s))

    def test_unused_artifact_and_early_status_never_fire_a_skill(self):
        self.cover.militia = SimpleNamespace(done=True, sent=107)
        self.cover.upper, self.cover.turn, self.cover.counter, self.cover.evade = 108, 120, 150, 200
        self.cover.dragon = SimpleNamespace(done=True, sent=226)
        self.c[29] = actor(69, 38)
        self.m[29] = foot(1700)
        self.assertIsNone(self.cover.poll(227, self.s, self.c, self.m))
        self.s["effects"]["artifact_counters"] = {DRAGON: 25}
        self.assertIsNone(self.cover.poll(228, self.s, self.c, self.m))
        self.assertIsNone(self.cover.storm)
        self.p["gauge_full"] = 5
        self.assertEqual(self.cover.poll(230, self.s, self.c, self.m)[0][0], LEFT)
        self.assertEqual(self.cover.storm_targets, (2,))

    def test_journal_reports_which_side_is_attacked_and_stops_with_the_plan(self):
        plan = IceSun()
        plan.start, plan.last, plan.sword_cover = 1, 500, self.cover
        routes = SimpleNamespace(palace=SimpleNamespace(sun=plan))
        ctrl = SimpleNamespace(weapon_routes=routes)
        for name, seat, side, move, label, slots in (
                ("storm", 1, RIGHT, "46B", "落雷术", (2,)),
                ("rush", 2, LEFT, "46B", "猛龙出闸", (1,)),
                ("cast", 1, LEFT, "82B", "八阵图", (1,)),
                ("launch", 2, LEFT, "28B", "子龙朱雀", (1,))):
            plan.last += 15
            self.cover.storm_targets = (2,)
            setattr(self.cover, name, plan.last)
            self.assertEqual(list(attempts(plan.last, ctrl)), [(seat, plan.last, side, move, label, slots)])
        plan.done = True
        self.assertFalse(list(attempts(plan.last, ctrl)))


if __name__ == "__main__":
    unittest.main()
