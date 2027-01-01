"""Cooperate through the mounted fight, the last meal and the river's rear attack."""
import unittest

if __package__:
    from .live_duo_supplies import Supplies
    from .live_mountain_escort import MountainEscort
    from .live_pair_board import RaftEvasion
    from .live_reserve_corridor import CraneFinish, CraneWard, ReserveCorridor
    from .pgm import C, D, DOWN, LEFT, RIGHT, UP
    from .test_live_mountain_ride import MountainCase, actor, foot, player
else:
    from live_duo_supplies import Supplies
    from live_mountain_escort import MountainEscort
    from live_pair_board import RaftEvasion
    from live_reserve_corridor import CraneFinish, CraneWard, ReserveCorridor
    from pgm import C, D, DOWN, LEFT, RIGHT, UP
    from test_live_mountain_ride import MountainCase, actor, foot, player


class SwordCover(MountainCase):
    def setUp(self):
        super().setUp()
        self.plan = MountainEscort()
        self.m[36], self.m[37] = foot(1223, 189), foot(1285, 215)
        self.a.update(player("0x0262", "0x022A", 2), lives_with_current=2, inventory_slot_count=2)
        self.a["item_candidates"].append(dict(slot=2, id="0x0228", count=1))
        self.b.update(player("0x0243", "0x0218", 2))
        for p, armor in ((self.a, "0x026D"), (self.b, "0x026B")):
            p.update(gauge_full=0, equipment_slot_count=1,
                     equipment_candidates=[dict(slot=1, count=1, id=armor)])

    def test_no_interruption_for_summon_or_another_inventory(self):
        self.assertIsNone(self.tick(busy=True))
        self.assertIsNone(self.tick((0, D)))
        self.a["item_candidates"][1]["id"] = "0x023A"
        self.assertIsNone(self.tick())
        self.a["item_candidates"][1]["id"] = "0x0228"
        self.a["lives_with_current"] = 1
        self.assertIsNone(self.tick())
        self.a["lives_with_current"] = 2
        self.assertEqual(self.tick(), (RIGHT | DOWN, RIGHT | DOWN))
        self.f += 1
        self.assertIsNone(self.tick())

    def upper(self):
        self.tick()
        self.m[28], self.m[36], self.m[37] = foot(1000, 226, 3), foot(1130, 177), foot(1138, 195)
        self.m[29], self.c[29] = foot(930, 177), actor(59, 7)

    def test_confirm_gold_before_one_press(self):
        self.upper()
        self.c[29]["hp"] = 45
        self.assertEqual(self.tick(), (0, UP))
        self.c[29]["hp"] = 7
        self.assertEqual([self.tick()[0] for _ in range(3)], [LEFT] * 3)
        self.a["hud_item_id"] = "0x022B"
        self.assertEqual(self.tick()[0], 0)
        self.a["hud_item_id"] = "0x022A"
        self.assertEqual(self.tick()[0], 0)

    def test_two_militia_windows_require_actual_debits(self):
        self.upper()
        self.assertEqual([self.tick()[0] for _ in range(5)], [LEFT] * 3 + [D, 0])
        self.m[28], self.m[36], self.m[37] = foot(1150, 226), foot(1190, 183), foot(1128, 185)
        self.assertFalse(self.tick()[1] & D)
        self.a["item_candidates"][0]["count"] = 1
        self.assertEqual(self.tick()[1], D)
        self.assertEqual(self.tick()[1], 0)
        self.b["hud_item_count"] = self.b["item_candidates"][0]["count"] = 1
        self.assertEqual(self.tick()[1], 0)
        self.m[28], self.m[36], self.m[37] = foot(1050, 226), foot(1104, 176), foot(1085, 176)
        self.assertFalse(self.tick()[1] & D)
        self.m[29]["world_x"] = 1165
        self.assertEqual(self.tick()[1], D)
        self.assertEqual(self.tick()[1], 0)

    def test_spear_blocks_close_attacker_after_dismount(self):
        self.tick()
        self.c[28] = actor(45, 26)
        self.m[28] = foot(1237, 168, 3)
        self.m[29] = foot(1258, 211, 2)
        self.assertFalse(self.tick()[1] & C)
        self.m[29]["mode"] = 3
        self.assertEqual(self.tick()[1], LEFT | C)
        self.assertFalse(self.tick(busy=True))

    def test_last_tiger_does_not_interrupt_the_other_player(self):
        self.plan = RaftEvasion()
        self.s.update(phase_byte=4, section_signal=4)
        self.c[28], self.m[28] = actor(68, 4), foot(1022, 209, 2)
        self.m[36], self.m[37] = foot(1154, 208), foot(1433, 208, 3)
        self.assertIsNone(self.tick((LEFT, UP)))
        self.m[28]["mode"] = 3
        self.a["lives_with_current"] = 1
        self.assertIsNone(self.tick((LEFT, UP)))
        self.a["lives_with_current"] = 2
        self.assertEqual(self.tick((LEFT, UP)), (DOWN, UP))
        self.c[28]["hp"] = 0
        self.assertIsNone(self.tick((LEFT, UP)))

    def corridor(self):
        self.a["equipment_candidates"][0]["id"] = "0x026F"
        self.b["equipment_candidates"][0]["id"] = "0x026D"
        self.a["gauge_full"], self.b["gauge_full"] = 2, 1
        return ReserveCorridor()

    def test_synchronized_snake_attack_needs_two_bars_and_three_flyers(self):
        path = self.corridor()
        a, b = foot(425, 218), foot(443, 247)
        wave = {28: (71, 159, 172, 8, -213), 29: (72, 415, 241, 2, 0)}
        args = self.s["players"], 100, a, b, wave, [], 0
        self.assertIsNone(path.poll(0, *args))
        wave[30] = wave[31] = wave[28]
        self.a["gauge_full"] = 1
        self.assertIsNone(path.poll(1, *args))
        self.a["gauge_full"] = 2
        self.assertEqual(path.poll(2, *args)[1:], (LEFT, DOWN))
        self.assertEqual(path.targets, (1, 2, 3, 4))
        self.assertIsNone(path.poll(6, *args))

    def test_stop_on_the_low_adjacent_spike_only_once(self):
        path = self.corridor()
        a, b = foot(1251, 247), foot(1250, 247)
        pins = [(1247, 210, 0x79EF1C)]
        args = self.s["players"], 835, a, b, {}, pins, 0
        self.assertIsNone(path.poll(0, *args))
        pins.append((1283, 225, 0x79EE4A))
        self.assertEqual(path.poll(1, *args)[1:], (0, 0))
        self.assertIsNone(path.poll(24, *args))

    def test_split_lanes_do_not_override_the_spear_attack(self):
        path = self.corridor()
        a, b = foot(1510, 247), foot(1846, 213)
        wave = {28: (65, 1913, 228, 2, 0), 29: (65, 1558, 234, 2, 0)}
        args = self.s["players"], 1470, a, b, wave, [], UP
        self.a["lives_with_current"] = 1
        self.assertIsNone(path.poll(0, *args))
        self.a["lives_with_current"] = 2
        self.assertEqual(path.poll(1, *args)[1:], (LEFT, UP))

    def test_cover_the_pickup_and_confirm_one_charge(self):
        self.corridor()
        self.s.update(phase_byte=2, section_signal=5)
        self.c[28], self.c[29] = actor(65, 120), actor(44, 704)
        self.m[28], self.m[29] = foot(2000, 170, 1), foot(1958, 200, 1)
        self.m[29]["vertical_offset"] = -85
        self.m[36], self.m[37] = foot(1915, 234, 3), foot(1915, 244)
        self.b.update(player("0x0243", "0x0215", 1))
        ward = CraneWard()
        args = self.s, self.c, self.m, (UP, LEFT)
        self.assertIsNone(ward.poll(1, *args, busy=True, valid=True))
        self.assertEqual(ward.poll(2, *args, busy=False, valid=True)[1], (UP, D))
        self.assertEqual(ward.poll(3, *args, busy=False, valid=True)[1], (UP, 0))

    def test_do_not_throw_if_the_spear_has_landed(self):
        self.corridor()
        self.s.update(phase_byte=2, section_signal=6)
        self.c[29] = actor(44, 213)
        self.m[36], self.m[37] = foot(1714, 164), foot(1698, 168, 6)
        self.a.update(hud_item_id="0x022D", gauge_full=0)
        self.a["item_candidates"][0]["id"] = "0x022D"
        self.b["gauge_full"] = 0
        plan = CraneFinish()
        args = self.s, self.c, self.m, 1, 29
        self.assertIsNone(plan.poll(0, *args))
        self.m[37]["vertical_offset"] = -39
        self.assertEqual(plan.poll(1, *args)[0], D)
        self.assertEqual(plan.poll(2, *args)[0], 0)


class LastMeal(MountainCase):
    def setUp(self):
        super().setUp()
        self.plan = Supplies()
        self.food = dict(kind="food", observed_heal_pixels=38, center_x=145, lane_y=171)
        self.s.update(section_signal=2, timer_hint=11, camera=dict(x=1000, y=30),
                      enemies=[dict(slot=2, center_x=26, lane_y=187)], drops=[self.food])
        self.c[28] = actor(45, 0)
        self.m[36], self.m[37] = foot(1094, 213), foot(1091, 219)
        for i, hero, hp, x, y in ((1, 5, 3, 94, 183), (2, 11, 14, 91, 189)):
            self.c[35+i]["hp"] = hp
            self.s["players"][i].update(character_id=hero, hp_pixels=hp, hp_width=112,
                                         center_x=x, lane_y=y, position_valid=True, lives_with_current=3-i)

    def choose(self, code="0x022A"):
        self.f += 1
        self.plan.poll(self.f, self.s, self.c, self.m, busy=False)
        orders = {1: self.food, 2: dict(kind="inventory", item_id=code, center_x=170, lane_y=170)}
        self.plan.filter(self.f, self.s, self.s["players"], orders)
        return next(i for i, obj in orders.items() if obj is self.food)

    def test_only_a_near_safe_meal_for_a_critical_last_life(self):
        self.assertEqual(self.choose(), 2)
        self.assertEqual(self.choose("0x021B"), 1)
        self.a["lives_with_current"] = 1
        self.assertEqual(self.choose(), 1)
        self.a["lives_with_current"] = 2
        self.s["timer_hint"] = 7
        self.assertEqual(self.choose(), 1)
        self.s["timer_hint"] = 11
        self.s["hit_lanes"] = [dict(seat_candidate=2)]
        self.assertEqual(self.choose(), 1)
        self.s["hit_lanes"] = []
        self.m[29] = foot(1120, 202)
        self.assertEqual(self.choose(), 1)

    def test_blocked_item_returns_to_original_owner(self):
        self.assertEqual(self.choose(), 2)
        for _ in range(55):
            who = self.choose()
        self.assertEqual(who, 1)
