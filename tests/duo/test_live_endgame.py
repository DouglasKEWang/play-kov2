"""Physical windows from the mounted, tomb and bear trials."""
import unittest

if __package__:
    from .live_chifeng_tomb import SwordCorridor
    from .live_tomb_pair import Bears
    from .test_live_tomb_pair import prepare
    from .live_duo import Controller
    from .live_mountain_ride import MountainRide
    from .live_mountain_tiger import SpearTiger
    from .live_spear_corridor import SpearCorridor
    from .live_endgame import Endgame, _lotus, _barrels, chapter_combat
    from .live_halberd import SPEAR, HALBERD
    from .live_tomb_weapon import TombWeapon
    from .pgm import A, B, C, D, LEFT, RIGHT, UP, DOWN
    from .test_live_tactics import body, pack, scene
else:
    from live_chifeng_tomb import SwordCorridor
    from live_tomb_pair import Bears
    from test_live_tomb_pair import prepare
    from live_duo import Controller
    from live_mountain_ride import MountainRide
    from live_mountain_tiger import SpearTiger
    from live_spear_corridor import SpearCorridor
    from live_endgame import Endgame, _lotus, _barrels, chapter_combat
    from live_halberd import SPEAR, HALBERD
    from live_tomb_weapon import TombWeapon
    from pgm import A, B, C, D, LEFT, RIGHT, UP, DOWN
    from test_live_tactics import body, pack, scene


def enemy(role, hp):
    return dict(role=role, form=role, hp=hp)


class EndgameTests(unittest.TestCase):
    def test_stale_guard_stays_in_raw_read_and_reappears_on_motion(self):
        s = {"chapter": 6, "enemies": [], "edge_attacks": []}
        ai = Controller()
        c = {31: dict(role=59, form=59, hp=31)}
        m = {31: body(872, 228, 8, -18), 36: body(250, 210), 37: body(230, 195)}
        for f in range(75):
            self.assertIs(chapter_combat(f, s, c, m, ai), c)
        self.assertNotIn(31, chapter_combat(75, s, c, m, ai))
        self.assertEqual(c[31]["hp"], 31)
        m[31]["world_x"] -= 1
        self.assertIn(31, chapter_combat(76, s, c, m, ai))
        for f in range(77, 155):
            chapter_combat(f, s, c, m, ai)
        s["enemies"].append({"slot": 4})
        self.assertIn(31, chapter_combat(155, s, c, m, ai))

    def setUp(self):
        self.s, self.c, self.m = scene(seat=2)
        self.s.update(chapter=6, chapter_signal=6, phase_byte=0, section_signal=1,
                      boss=dict(slot=1, name="孟优", hp_width=704))
        self.hero = self.s["players"][2]
        self.hero.update(weapon_id_hint=SPEAR, hp_pixels=11, gauge_full=0)
        self.c[37]["hp"] = 11
        pack(self.hero, ("0x022D", 2), ("0x0225", 1), ("0x021B", 1))
        self.c.update({28: enemy(42, 421), 29: enemy(48, 75), 30: enemy(58, 29),
                       31: enemy(59, 30), 36: dict(role=26, form=5, hp=45)})
        self.m.update({28: body(1590, 230, 3), 29: body(1315, 194, 3),
                       30: body(1519, 168), 31: body(1438, 171, 8), 36: body(1568, 247, 6, -39),
                       37: body(1374, 181)})
        self.pair = self.s, self.c, self.m
        self.ctrl = Controller()
        self.end = Endgame()

    def poll(self, f, key=A | B):
        return self.end.poll(f, *self.pair, (RIGHT, key), self.ctrl)

    def test_lotus_one_tap_then_ordinary_control_and_receipt(self):
        self.assertEqual(self.poll(17)[1], (RIGHT, D))
        for f in (18, 19):
            self.assertEqual(self.poll(f)[1], (RIGHT, 0))
        self.assertIsNone(self.poll(20))
        self.assertIsNone(self.end.paid)
        pack(self.hero, ("0x022D", 1), ("0x0225", 1), ("0x021B", 1))
        self.assertIsNone(self.poll(29))
        self.assertEqual(self.end.paid, 29)

    def test_contact_rider_line_no_selection_and_near_death_do_not_delay_breakout(self):
        self.assertTrue(_lotus(*self.pair))
        for row, change in ((self.m[29], dict(world_x=1340)), (self.m[28], dict(world_y=172)),
                            (self.m[30], dict(mode=3, world_x=1470)), (self.hero, dict(panel_closed=False)),
                            (self.hero, dict(hud_item_id="0x021B")), (self.hero, dict(lives_with_current=2)),
                            (self.c[37], dict(hp=8)), (self.c[37], dict(hp=19)),
                            (self.c[28], dict(role=45, form=45)), (self.s, dict(phase_byte=4))):
            with self.subTest(change=change):
                before = dict(row)
                row.update(change)
                self.assertIsNone(self.poll(100))
                row.clear()
                row.update(before)
        self.assertIsNone(self.poll(100, DOWN))
        self.ctrl.relay.stage = "专注接力"
        self.assertIsNone(self.poll(101))

    def test_barrel_unfolding_is_a_separate_projectile_window(self):
        self.s.update(phase_byte=2, section_signal=4, boss=None)
        self.c.update({28: enemy(65, 120), 29: enemy(65, 120), 36: enemy(5, 10)})
        del self.c[30], self.c[31]
        self.m.update({28: body(700, 175, 0, -5), 29: body(830, 205, 0),
                       36: body(452, 246), 37: body(632, 245)})
        self.assertTrue(_barrels(*self.pair))
        self.m[28].update(mode=2, vertical_offset=0)
        self.assertIsNone(self.poll(10, RIGHT))
        self.m[28].update(mode=0, vertical_offset=-5)
        self.c[28] = enemy(64, 149)
        self.assertIsNone(self.poll(11, RIGHT))
        self.c[28] = enemy(65, 120)
        self.assertEqual(self.poll(12, RIGHT)[1], (RIGHT, D))

    def test_different_targets_keep_spear_for_ground_battles_and_crane_escort(self):
        pack(self.hero, (HALBERD, 1))
        self.assertIsNone(self.poll(200, RIGHT))
        self.c[28] = enemy(45, 198)
        self.assertIsNone(self.poll(201, RIGHT))
        del self.c[30], self.c[31]
        self.s.update(phase_byte=2, section_signal=5, boss=dict(name="左慈"))
        self.c.update({28: enemy(65, 120), 29: enemy(44, 284), 36: enemy(5, 72)})
        self.m.update({28: body(1680, 207), 29: body(1580, 168, 2, -85), 37: body(1456, 176)})
        self.assertIsNone(self.poll(203, RIGHT))
        self.c[28]["hp"] = 0
        self.m[29]["mode"] = 3
        self.assertIsNone(self.poll(204, RIGHT))
        self.m[29]["mode"] = 2
        self.hero["gauge_full"] = 1
        self.assertIsNone(self.poll(205, RIGHT))
        self.hero["gauge_full"] = 0
        self.assertEqual(self.poll(206, RIGHT)[1], (RIGHT, D))

    def test_selected_true_halberd_only_during_puppet_entrance(self):
        pack(self.hero, (HALBERD, 1))
        self.s.update(phase_byte=5, section_signal=10, boss=None)
        for k in range(28, 32):
            self.c[k] = enemy(64, 149)
            self.m[k] = body(1400+k, 185, 1)
        self.m[29]["mode"] = 3
        self.assertIsNone(self.poll(9, RIGHT))
        self.m[29]["mode"] = 1
        self.assertEqual(self.poll(10, RIGHT)[1], (RIGHT, D))

    def test_only_pull_the_leading_seat_back_for_a_wounded_last_bear(self):
        c = {36: enemy(5, 78), 28: enemy(67, 4)}
        m = {36: body(1206, 203), 37: body(861, 222, 6, -24), 28: body(777, 210, 8, -3)}
        group = {28: 67}
        self.assertTrue(TombWeapon._give_room(c, m, group, (RIGHT | UP, 0)))
        self.assertFalse(TombWeapon._give_room(c, m, group, (A | B, 0)))
        self.assertFalse(TombWeapon._give_room(c, m, {28: 67, 29: 67}, (RIGHT, 0)))
        c[28]["hp"] = 140
        self.assertFalse(TombWeapon._give_room(c, m, group, (RIGHT, 0)))
        c[28]["hp"] = 4
        m[36]["world_x"] = 920
        self.assertFalse(TombWeapon._give_room(c, m, group, (RIGHT, 0)))

    def test_dont_swap_under_forced_walk_and_still_allow_breakout(self):
        self.s.update(phase_byte=8, section_signal=7, timer_hint=99, boss=None)
        pack(self.hero, (HALBERD, 1))
        self.c[28] = enemy(67, 140)
        for k in (29, 30, 31):
            self.c[k]["hp"] = 0
        self.m[28] = body(1590, 180, 0)
        self.assertIsNone(self.poll(5, RIGHT))
        self.s["timer_hint"] = 28
        self.assertEqual(self.poll(6, RIGHT)[1], (RIGHT, D))
        arm = TombWeapon()
        arm.role = 67
        arm.swap.confirmed = HALBERD
        pack(self.hero, (SPEAR, 1))
        self.hero["weapon_id_hint"] = None
        self.assertIsNone(arm.poll(10, *self.pair, (0, A | B), False))
        self.assertFalse(arm.poll(11, *self.pair, (0, UP | B), False)[1][1] & B)

    def test_wounded_sword_steps_off_the_rear_sailor_line(self):
        s, c, m = prepare()
        s.update(phase_byte=4, section_signal=3, boss=None)
        pack(s["players"][1], ("0x021B", 1))
        c[36]["hp"] = 31
        c[28], c[29] = enemy(63, 31), enemy(63, 19)
        m.update({28: body(1066, 223, 8, -86), 29: body(447, 200, 2),
                  36: body(700, 203), 37: body(875, 213)})
        guard = Endgame()
        self.assertIsNone(guard._sailors(1, s, c, m, (LEFT, LEFT)))
        m[29]["mode"] = 3
        self.assertEqual(guard._sailors(2, s, c, m, (LEFT, LEFT))[1], (UP, LEFT))
        self.assertIsNone(guard._sailors(54, s, c, m, (LEFT, LEFT)))

    def test_river_lotus_needs_three_live_sailors_and_an_open_lane(self):
        self.s.update(phase_byte=4, section_signal=2, boss=None)
        self.s["sprites"][0][5] = 1
        pack(self.hero, ("0x022D", 2), (HALBERD, 1))
        self.c.update({28: enemy(63, 75), 29: enemy(63, 75), 30: enemy(63, 75), 36: enemy(5, 45)})
        self.c[31]["hp"] = 0
        self.m.update({28: body(650, 203, 1, -12), 29: body(954, 223),
                       30: body(830, 145, 1), 36: body(748, 205), 37: body(992, 211)})
        self.m[29]["mode"] = 3
        self.assertIsNone(self.poll(102, LEFT))
        self.m[29]["mode"] = 2
        self.assertEqual(self.poll(103, LEFT)[1], (RIGHT, D))
        self.assertIsNone(self.poll(110, LEFT))

    def test_last_lotus_on_landing_conserves_rare_items_and_never_retries(self):
        self.s.update(phase_byte=4, section_signal=3, boss=None)
        self.c.update({28: enemy(56, 80), 29: enemy(56, 80), 34: enemy(56, 71), 36: enemy(5, 45)})
        self.c[30]["hp"] = self.c[31]["hp"] = 0
        self.m.update({28: body(929, 170, 1), 29: body(1374, 215, 1),
                       34: body(1885, 200, 8), 36: body(1124, 165), 37: body(1189, 182)})
        pack(self.hero, ("0x022D", 1), (HALBERD, 1), ("0x0212", 1))
        self.m[29]["mode"] = 2
        self.assertIsNone(self.poll(1, 0))
        self.m[29]["mode"] = 1
        self.s["edge_attacks"] = [dict(slot=7)]
        self.assertIsNone(self.poll(2, 0))
        self.s["edge_attacks"] = []
        self.assertEqual(self.poll(3, 0)[1], (RIGHT, D))
        pack(self.hero, (HALBERD, 1), ("0x0212", 1))
        self.assertIsNone(self.poll(15, 0))
        self.assertEqual(self.end.paid, 15)
        self.assertIsNone(self.poll(40, 0))

    def test_only_recall_xiahou_from_selected_seal_during_dismount(self):
        s, c, m = prepare()
        s.update(phase_byte=0, section_signal=1, boss=dict(name="孟优"))
        one = s["players"][1]
        c[28] = enemy(45, 199)
        m.update({28: body(1595, 216, 1), 36: body(1568, 235), 37: body(1567, 225, 6, -23)})
        control = SpearTiger(0, 4, 29)
        control.confirmed = True
        pack(one, ("0x021B", 1), ("0x0230", 3))
        self.assertNotEqual(control.poll(250, s, c, m)[1][0], D)
        pack(one, ("0x0230", 3), ("0x021B", 1))
        self.assertEqual(control.poll(251, s, c, m)[1][0], D)
        self.assertNotEqual(control.poll(252, s, c, m)[1][0], D)
        c[36]["role"] = 29
        pack(one, ("0x0230", 2), ("0x021B", 1))
        control.poll(253, s, c, m)
        self.assertTrue(control.recalled)

    def test_tiger_waits_for_both_debits_and_cao_ren_then_stops_at_zero(self):
        s, c, m = prepare()
        s.update(phase_byte=0, section_signal=0, boss=dict(name="孟优"))
        one, two = s["players"][1], s["players"][2]
        one.update(gauge_full=2)
        two.update(gauge_full=2)
        for p, armor in ((one, "0x026B"), (two, "0x026D")):
            p.update(equipment_slot_count=1, equipment_candidates=[dict(slot=1, count=1, id=armor)])
        pack(one, ("0x023A", 4), ("0x0233", 4))
        pack(two, ("0x0213", 1), (HALBERD, 1))
        c[28] = enemy(42, 704)
        c[36]["hp"], c[37]["hp"] = 34, 12
        m.update({28: body(1729, 190, 1), 36: body(1568, 183), 37: body(1567, 207)})
        ride = MountainRide()
        self.assertEqual(ride.poll(1, s, c, m, (0, 0))[1], (0, 0))
        for k, role in enumerate((48, 58, 59), 29):
            c[k], m[k] = enemy(role, 55), body(1400, 196)
        self.assertEqual(ride.poll(2, s, c, m, (0, 0))[1], (D, D))
        pack(one, ("0x023A", 3), ("0x0233", 4))
        self.assertEqual(ride.poll(3, s, c, m, (0, 0))[1], (0, 0))
        self.assertFalse(ride.confirmed)
        pack(two, (HALBERD, 1))
        self.assertEqual(ride.poll(4, s, c, m, (0, 0))[1], (0, 0))
        self.assertFalse(ride.confirmed)
        c[36]["role"] = 26
        self.assertEqual(ride.poll(5, s, c, m, (0, 0))[1], (0, 0))
        self.assertTrue(ride.confirmed)
        m[28].update(world_x=1528, world_y=195, mode=8)
        self.assertEqual(ride.spear_tiger.poll(44, s, c, m)[1], (LEFT | A, DOWN))
        self.assertEqual(ride.spear_tiger.poll(48, s, c, m)[1][1], UP | B)
        c[28].update(role=45, form=45, hp=0)
        self.assertIsNone(ride.follow(49, s, c, m, (RIGHT, RIGHT)))

    def test_crane_departure_keeps_the_halberd_then_bears_return_the_spear(self):
        self.s.update(phase_byte=2, section_signal=7, boss=dict(name="左慈"))
        self.c[28] = enemy(44, 1)
        self.m[28] = body(1730, 197, 1, -76)
        for k in (29, 30, 31):
            self.c[k]["hp"] = 0
        pack(self.hero, (SPEAR, 1))
        self.hero["weapon_id_hint"] = None
        weapon = TombWeapon()
        weapon.role = 44
        weapon.swap.confirmed = HALBERD
        self.assertIsNone(weapon.poll(1, *self.pair, (0, RIGHT), False))
        self.assertEqual(weapon.role, 67)
        self.s.update(phase_byte=8, boss=None)
        self.c[28] = enemy(67, 120)
        self.m[28] = body(1452, 184)
        self.assertEqual(weapon.poll(2, *self.pair, (RIGHT, RIGHT), False)[1], (RIGHT, DOWN))
        self.c[28]["hp"] = 0
        self.assertEqual(weapon.poll(3, *self.pair, (RIGHT, RIGHT), False)[1], (RIGHT, D))

    def test_spike_row_requires_both_indicators_and_stable_feet(self):
        plan = SwordCorridor()
        one, two = body(1250, 245), body(1227, 241)
        tips = [(1285, 223, 0x79EE4A), (1246, 205, 0x79F002)]
        for f in range(15):
            self.assertIsNone(plan.spikes(f, one, two, tips[:1]))
        for f in range(15, 20):
            self.assertIsNone(plan.spikes(f, one, two, tips))
        one["world_x"] += 1
        for f in range(20, 25):
            self.assertIsNone(plan.spikes(f, one, two, tips))
        self.assertEqual(plan.spikes(25, one, two, tips), DOWN)
        self.assertEqual(plan.spikes(31, one, two, tips), RIGHT | A)
        self.assertIsNone(plan.spikes(34, one, two, tips))

    def test_snakes_leave_two_bars_reject_incomplete_or_interrupted_pair(self):
        s, c, m = prepare()
        for seat, armor in ((1, "0x026F"), (2, "0x026D")):
            s["players"][seat].update(equipment_slot_count=1,
                                      equipment_candidates=[dict(slot=1, id=armor, count=1)])
        pack(s["players"][2], ("0x0225", 1), ("0x022D", 2))
        foes = {28: (72, 395, 212, 8, -20), 29: (72, 209, 242, 2, -172)}
        plan = SwordCorridor()
        parts = s["players"], 48, body(334, 161), body(320, 195)
        s["players"][1]["gauge_full"] = 2
        self.assertIsNone(plan.crossing(1, *parts, foes))
        s["players"][1]["gauge_full"] = 3
        self.assertIsNone(plan.crossing(2, *parts, {28: foes[28]}))
        self.assertEqual(plan.crossing(3, *parts, foes), LEFT)
        self.assertEqual(plan.crossing(7, *parts, foes), RIGHT | B)
        parts[2]["mode"] = 8
        self.assertIsNone(plan.crossing(8, *parts, foes))

    def test_no_lotus_wait_for_the_first_barrel_to_stand(self):
        s, c, m = prepare()
        pack(s["players"][2], (HALBERD, 1), ("0x021B", 1))
        c.update({28: enemy(65, 120), 29: enemy(65, 120)})
        m.update({28: body(700, 175), 29: body(830, 205, 0),
                  36: body(496, 247), 37: body(690, 247)})
        plan = SwordCorridor()
        def step(f, foes):
            return plan.barrels(f, s["players"], c, m, foes)
        self.assertIsNone(step(2, {}))
        foes = {28: (65, 700, 175, 2, 0)}
        c[29] = enemy(64, 120)
        self.assertIsNone(step(3, foes))
        c[29] = enemy(65, 120)
        self.assertEqual(step(4, foes), LEFT)
        self.assertEqual(step(8, foes), RIGHT)
        self.assertIsNone(step(12, foes))

    def test_reserve_water_with_a_second_lightning_cast_and_backward_lance(self):
        s, _, _ = prepare()
        players = s["players"]
        one, two = players[1], players[2]
        one.update(gauge_full=1)
        pack(one, ("0x021B", 1))
        two.update(gauge_full=2)
        back = SwordCorridor()
        parts = (players, 192, body(513, 208), body(503, 214),
                 {29: (72, 214, 212, 2, 0), 30: (72, 284, 182, 8, -98)})
        self.assertEqual(back.clear_rear(80, *parts), RIGHT)
        self.assertEqual(back.clear_rear(84, *parts), LEFT | B)
        self.assertIsNone(back.clear_rear(88, *parts))
        one["gauge_full"] = 0
        plan = SpearCorridor()
        plan.from_bridge = True
        parts = (1485, body(1853, 244), body(1867, 246), players)
        self.assertIsNone(plan.turn_back(700, *parts, {28: (64, 1701, 175, 1, -203)}))
        barrels = {28: (65, 1701, 175, 1, -203)}
        self.assertEqual(plan.turn_back(701, *parts, barrels), UP)
        self.assertEqual(plan.turn_back(704, *parts, barrels), DOWN | B)
        self.assertIsNone(plan.turn_back(710, *parts, barrels))

    def test_down_barrel_uses_lightning_only_when_a_bar_will_remain(self):
        s, c, m = prepare()
        c[28] = enemy(65, 62)
        m.update({36: body(1900, 241), 37: body(1880, 246, 6)})
        foes = {28: (65, 1920, 230, 8, 0)}
        plan = SwordCorridor()
        parts = s["players"], c, m, foes
        s["players"][1]["gauge_full"] = 1
        self.assertIsNone(plan.finish_barrel(1, *parts))
        s["players"][1]["gauge_full"] = 2
        self.assertEqual(plan.finish_barrel(2, *parts), LEFT)
        self.assertEqual(plan.finish_barrel(6, *parts), RIGHT | B)
        self.assertIsNone(plan.finish_barrel(10, *parts))

    def test_same_lane_snakes_open_trigrams_then_spear_waits_for_hammer(self):
        s, _, _ = prepare()
        one, two = s["players"][1], s["players"][2]
        pack(two, (HALBERD, 1), ("0x021B", 1))
        one["gauge_full"] = 2
        foes = {28: (72, 395, 212, 8, -20), 29: (72, 209, 242, 2, -172)}
        plan = SwordCorridor()
        parts = s["players"], 39, body(325, 190), body(320, 195), foes
        self.assertEqual(plan.crossing(7, *parts), UP)
        self.assertEqual(plan.crossing(10, *parts), DOWN | B)
        self.assertIsNone(plan.crossing(16, *parts))
        snakes = {28: (71, 150, 203, 2, 0), 29: (72, 257, 212, 8, -164)}
        parts = s["players"], 135, body(330, 218), body(551, 241)
        self.assertIsNone(plan.regroup(19, *parts, foes))
        self.assertEqual(plan.regroup(20, *parts, snakes), LEFT)
        self.assertEqual(plan.regroup(57, *parts, snakes), LEFT)
        self.assertIsNone(plan.regroup(58, *parts, snakes))

    def test_retreat_against_camera_stop_turns_into_a_single_bear_counter(self):
        s, c, m = prepare()
        s.update(phase_byte=8, section_signal=8, camera=dict(x=700, y=6), boss=None)
        c[28] = enemy(67, 120)
        m.update({28: body(755, 168), 36: body(733, 175), 37: body(734, 176)})
        bears = Bears()
        bears.last, bears.slot, bears.upper, bears.separate = 0, 28, True, True
        for f in range(1, 13):
            self.assertEqual(bears.poll(f, s, c, m)[1:], (LEFT, LEFT))
        self.assertEqual(bears.poll(13, s, c, m)[1:], (0, DOWN))
        self.assertEqual(bears.poll(14, s, c, m)[1:], (LEFT | C, DOWN))
        c[29], m[29] = enemy(67, 120), body(989, 211)
        self.assertIsNone(bears.poll(15, s, c, m))


if __name__ == "__main__":
    unittest.main()
