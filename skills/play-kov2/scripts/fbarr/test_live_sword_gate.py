"""Prevent a missed turn, runaway recasts, and reporting an unpressed key."""
import unittest
from types import SimpleNamespace

if __package__:
    from .live_casts import attempts
    from .live_sword_gate import SwordGate
    from .test_live_duo_weapons import game
    from .pgm import DOWN, LEFT, RIGHT, UP, B
else:
    from live_casts import attempts
    from live_sword_gate import SwordGate
    from test_live_duo_weapons import game
    from pgm import DOWN, LEFT, RIGHT, UP, B


def arrival():
    s, c, m = game(chapter=5, phase=0)
    s.update(boss={"name": "周泰"})
    s["players"][1]["weapon_id_hint"] = "0x0262"
    c[28] = dict(role=36, form=36, hp=1056)
    m[28] = dict(world_x=1428, world_y=210, mode=2, vertical_offset=0)
    m[36].update(world_x=1375, world_y=188)
    m[37].update(world_x=1376, world_y=212)
    return s, c, m


def low():
    s, c, m = arrival()
    v = SwordGate()
    v.done, v.lower, v.bird, v.last = True, True, 10, 190
    c[28]["hp"] = 562
    m[28].update(world_x=1252, world_y=206, mode=3, vertical_offset=-56)
    m[36].update(world_x=1174, world_y=223)
    m[37].update(world_x=1153, world_y=226)
    v.poll(350, s, c, m)
    m[28].update(world_x=1212, world_y=210, mode=2, vertical_offset=0)
    return s, c, m, v


def staggered():
    s, c, m = arrival()
    m[28].update(world_x=1401, world_y=247)
    m[36].update(world_x=1356, world_y=196)
    m[37].update(world_x=1260, world_y=203)
    s["players"][1].update(gauge_full=3)
    s["players"][2].update(gauge_full=2, inventory_slot_count=1,
                           item_candidates=[dict(id="0x021B", slot=1, count=1)],
                           selected_slot=1, hud_item_id="0x021B", hud_item_count=1)
    return s, c, m


class LongChargeTests(unittest.TestCase):
    def test_meet_below_the_charge_when_spear_came_in_first(self):
        s, c, m = staggered()
        m[28].update(world_x=1488, world_y=210)
        m[36].update(world_x=1004, world_y=186)
        m[37].update(world_x=1240, world_y=198)
        s["players"][1]["gauge_full"] = 4
        s["players"][2]["gauge_full"] = 1
        c[36]["hp"], c[37]["hp"] = 72, 77
        v = SwordGate()
        self.assertEqual(v.poll(12, s, c, m)[0], (RIGHT | DOWN, LEFT | DOWN))
        self.assertTrue(v.wide)
        m[36].update(world_x=1070, world_y=240)
        m[37].update(world_x=1060, world_y=240)
        m[28].update(world_x=1290)
        self.assertEqual(v.poll(13, s, c, m)[0], (UP, 0))

    def test_high_health_can_start_before_the_nameplate_with_both_reserves(self):
        s, c, m = staggered()
        v = SwordGate()
        s.update(section_signal=0, boss=None)
        m[28].update(world_x=1568, world_y=221)
        m[36].update(world_x=1375, world_y=188)
        m[37].update(world_x=1377, world_y=208)
        c[36]["hp"], c[37]["hp"] = 45, 27
        for p in s["players"].values():
            p["lives_with_current"] = 2
        self.assertEqual(v.poll(100, s, c, m)[0], (LEFT | DOWN, LEFT | DOWN))
        self.assertTrue(v.deep_pull)
        s["players"][2].update(inventory_slot_count=0, item_candidates=[])
        self.assertIsNone(SwordGate().poll(100, s, c, m))

    def test_rear_swordsman_shortens_the_wait_for_the_third_hold(self):
        s, c, m = arrival()
        v = SwordGate()
        v.deep_pull = v.regroup = v.aligned = True
        v.since, v.relay = 60, 2
        c[28]["hp"] = 202
        m[28].update(world_x=1274, world_y=186)
        m[36].update(world_x=980, world_y=240)
        m[37].update(world_x=1012, world_y=241)
        c[30] = dict(role=53, hp=80)
        m[30] = dict(world_x=941, world_y=247, mode=2, vertical_offset=0)
        self.assertEqual(v._below_charge(101, s, c, m)[0], (0, LEFT))
        self.assertIsNone(v.turn)
        m[30]["mode"] = 3
        self.assertEqual(v._below_charge(102, s, c, m)[0], (UP, 0))
        self.assertEqual(v.turn, 102)


class RoadVolleyTests(unittest.TestCase):
    def test_rear_bolt_after_the_first_regroup_must_cross_the_spear(self):
        s, c, m = self.road()
        m[36].update(world_x=1251, world_y=177)
        m[37].update(world_x=1251, world_y=203)
        c[36]["hp"], c[37]["hp"] = 88, 77
        for y, flip, aimed in ((156, 1, False), (119, 0, False), (156, 0, True)):
            ctrl = SwordGate()
            ctrl.regroup_at_gate = 10
            s["sprites"].append((154, y, 64, 9, 8, flip, 0x77EE0C))
            action = ctrl.poll(135, s, c, m)
            if aimed:
                self.assertEqual(action[0], (RIGHT, UP | RIGHT))
                self.assertEqual(ctrl.rear_volley, 135)
            else:
                self.assertIsNone(ctrl.rear_volley)
            s["sprites"].pop()

    def test_leading_spear_changes_the_first_arrow_lane(self):
        s, c, m = self.road()
        m[36].update(world_x=913, world_y=181)
        m[37].update(world_x=1015, world_y=207)
        s.update(camera=dict(x=601, y=27))
        self.assertEqual(SwordGate().poll(12, s, c, m)[0], (RIGHT | DOWN, RIGHT))
        m[37]["world_x"] = 879
        self.assertIsNone(SwordGate().poll(12, s, c, m))

    def road(self):
        s, c, m = game(chapter=5, phase=0)
        s.update(section_signal=0)
        s["players"][1].update(weapon_id_hint="0x0262", center_x=384, lane_y=157)
        s["players"][2].update(center_x=412, lane_y=182)
        m[36].update(world_x=983, world_y=188)
        m[37].update(world_x=1016, world_y=213)
        return s, c, m

    def test_split_from_a_rear_bolt_then_leave_the_lower_seat_at_the_rail(self):
        for y in (124, 148):
            s, c, m = self.road()
            s["sprites"].append((91, y, 64, 9, 8, 0, 0x77EE0C))
            ctrl = SwordGate()
            self.assertEqual(ctrl.poll(0, s, c, m)[0], (UP | RIGHT, DOWN | RIGHT))
            s["sprites"].pop()
            m[37]["world_y"] = 243
            self.assertEqual(ctrl.poll(30, s, c, m)[0], (UP | RIGHT, RIGHT))
            self.assertIsNone(ctrl.poll(126, s, c, m))

    def test_other_bolts_or_healthy_party_do_not_trigger_the_split(self):
        s, c, m = self.road()
        for y, flip in ((98, 0), (124, 1)):
            s["sprites"].append((91, y, 64, 9, 8, flip, 0x77EE0C))
            self.assertIsNone(SwordGate().poll(1, s, c, m))
        s["sprites"].append((91, 124, 64, 9, 8, 0, 0x77EE0C))
        c[36]["hp"] = 74
        self.assertIsNone(SwordGate().poll(2, s, c, m))
        c[36]["hp"] = 20
        s["players"][2]["lives_with_current"] = 2
        self.assertIsNone(SwordGate().poll(2, s, c, m))

    def before_portrait(self):
        s, c, m = staggered()
        s.update(section_signal=0, boss=None)
        s["players"][2].update(gauge_full=1)
        c[37]["hp"] = 7
        m[28].update(world_x=1553, world_y=210)
        m[36].update(world_x=1377, world_y=192)
        m[37].update(world_x=1375, world_y=216)
        return s, c, m

    def test_spear_makes_room_before_portrait_then_rechecks_charge(self):
        s, c, m = self.before_portrait()
        ctrl = SwordGate()
        self.assertEqual(ctrl.poll(10, s, c, m)[0], (LEFT | UP,) * 2)
        s.update(section_signal=1, boss=dict(name="周泰"))
        m[28]["world_x"] = 1423
        m[36].update(world_x=1309, world_y=172)
        m[37].update(world_x=1312, world_y=195)
        self.assertEqual(ctrl.poll(36, s, c, m)[0], (LEFT | UP,) * 2)
        self.assertTrue(ctrl.short_pull)
        m[36].update(world_x=1132, world_y=168)
        m[37].update(world_x=1120, world_y=168)
        m[28].update(world_x=1245, world_y=222)
        self.assertEqual(ctrl.poll(37, s, c, m)[0], (0, 0))
        self.assertIsNone(ctrl.turn)
        m[28]["world_x"] = 1226
        self.assertEqual(ctrl.poll(38, s, c, m)[0], (UP, 0))
        self.assertEqual(ctrl.turn, 38)

    def test_no_early_start_on_an_unverified_actor_or_different_reserves(self):
        s, c, m = self.before_portrait()
        for data, key, value in ((c[28], "form", 53), (c[28], "hp", 1000),
                                 (m[28], "mode", 3), (m[28], "world_x", 1600),
                                 (c[37], "hp", 38), (s["players"][2], "gauge_full", 2),
                                 (s["players"][2], "inventory_slot_count", 0),
                                 (s["players"][1], "gauge_full", 2)):
            with self.subTest(key=key, value=value):
                original = data[key]
                data[key] = value
                self.assertIsNone(SwordGate().poll(10, s, c, m))
                data[key] = original

    def test_the_last_ground_charge_needs_earlier_interception(self):
        s, c, m = staggered()
        ctrl = SwordGate()
        ctrl.regroup = ctrl.high = ctrl.short_pull = True
        ctrl.open, ctrl.since, ctrl.relay = 1, 400, 2
        m[28].update(mode=3, world_x=1305, world_y=222)
        m[36].update(world_x=1132, world_y=168)
        m[37].update(world_x=1154, world_y=172)
        self.assertEqual(ctrl.poll(460, s, c, m)[0], (UP, 0))
        self.assertEqual(ctrl.turn, 460)

    def test_a_stalled_entry_cannot_restart_the_retreat(self):
        s, c, m = self.before_portrait()
        ctrl = SwordGate()
        self.assertIsNotNone(ctrl.poll(5, s, c, m))
        self.assertIsNone(ctrl.poll(51, s, c, m))
        s.update(section_signal=1, boss=dict(name="周泰"))
        m[28]["world_x"] = 1423
        m[36].update(world_x=1309, world_y=172)
        m[37].update(world_x=1312, world_y=195)
        self.assertIsNone(ctrl.poll(52, s, c, m))
        self.assertFalse(ctrl.short_pull)

    def test_no_new_retreat_without_the_bolt_wave_and_the_water(self):
        s, c, m = staggered()
        m[28].update(world_x=1488, world_y=210)
        m[36].update(world_x=1354, world_y=176)
        m[37].update(world_x=1217, world_y=198)
        s["players"][2].update(gauge_full=1)
        ctrl = SwordGate()
        self.assertIsNone(ctrl.poll(200, s, c, m))
        ctrl.volley = 0
        old = s["players"][2]["item_candidates"]
        s["players"][2].update(item_candidates=[], inventory_slot_count=0)
        self.assertIsNone(ctrl.poll(201, s, c, m))
        s["players"][2].update(item_candidates=old, inventory_slot_count=1)
        self.assertEqual(ctrl.poll(202, s, c, m)[0], (DOWN | LEFT,) * 2)
        self.assertTrue(ctrl.regroup)
        m[28].update(world_x=1250, world_y=168)
        m[36].update(world_x=1130, world_y=240)
        m[37].update(world_x=1121, world_y=243)
        self.assertEqual(ctrl.poll(203, s, c, m)[0], (UP, 0))
        self.assertIsNone(ctrl.water)

    def test_empty_spear_wont_open_the_wheel_in_the_charge_lane(self):
        s, c, m = staggered()
        s["players"][2].update(gauge_full=0)
        m[28].update(world_x=1540, world_y=210, mode=3)
        m[36].update(world_x=1250, world_y=205)
        m[37].update(world_x=1310, world_y=216)
        ctrl = SwordGate()
        ctrl.open = ctrl.since = 100
        ctrl.relay, ctrl.regroup, ctrl.renewed = 1, True, True
        ctrl.poll(101, s, c, m)
        self.assertIsNone(ctrl.water)
        m[28].update(world_y=180)
        ctrl.poll(102, s, c, m)
        self.assertIsNotNone(ctrl.water)

    def test_rush_is_reserved_for_a_real_return_after_the_last_hold(self):
        s, c, m = staggered()
        ctrl = SwordGate()
        ctrl.open, ctrl.turn, ctrl.lift, ctrl.tap, ctrl.bird = 1, 25, 32, 154, 182
        ctrl.relay, ctrl.regroup, ctrl.renewed = 2, True, True
        m[28].update(world_x=1445, world_y=184, mode=1)
        m[36].update(world_x=1375, world_y=187, mode=3)
        m[37].update(world_x=1373, world_y=186, mode=3)
        c[28]["hp"] = 118
        ctrl.poll(452, s, c, m)
        self.assertIsNone(ctrl.closing)
        c[28]["hp"] = 24
        self.assertEqual(ctrl.poll(453, s, c, m)[0], (DOWN, LEFT))
        self.assertEqual(ctrl.closing, (453, "46B"))

    def test_no_second_crossing_without_damage_and_actual_landing(self):
        s, c, m = staggered()
        ctrl = SwordGate()
        ctrl.open, ctrl.turn, ctrl.lift, ctrl.tap, ctrl.bird = 1, 25, 32, 154, 182
        ctrl.relay, ctrl.regroup, ctrl.dry_start, ctrl.renewed = 1, True, True, True
        s["players"][1]["gauge_full"] = 0
        s["players"][2]["gauge_full"] = 3
        c[28]["hp"] = 213
        m[28].update(world_x=1340, world_y=232)
        m[36].update(world_x=1113, world_y=240, mode=6)
        m[37].update(world_x=1173, world_y=240)
        self.assertEqual(ctrl.poll(700, s, c, m)[0][1], RIGHT)
        self.assertEqual(ctrl.closing, (703, "28B", RIGHT))
        m[28].update(world_x=1337, world_y=233, mode=8)
        m[37].update(world_x=1333, world_y=243)
        s["players"][2]["gauge_full"] = 2
        ctrl.poll(785, s, c, m)
        self.assertIsNone(ctrl.bounce)
        c[28]["hp"], m[28]["vertical_offset"] = 147, -6
        ctrl.poll(786, s, c, m)
        self.assertIsNone(ctrl.bounce)
        m[28]["vertical_offset"] = 0
        self.assertEqual(ctrl.poll(787, s, c, m)[0][1], RIGHT)
        self.assertEqual(ctrl.closing, (790, "28B", RIGHT))

    def test_last_turn_waits_for_the_swordsman_on_the_right_to_drop(self):
        s, c, m = staggered()
        ctrl = SwordGate()
        ctrl.open, ctrl.turn, ctrl.lift, ctrl.tap, ctrl.bird = 1, 25, 32, 154, 182
        ctrl.relay, ctrl.regroup, ctrl.dry_start, ctrl.renewed = 1, True, True, True
        ctrl.reverse, ctrl.bounce, ctrl.closing = 700, 787, (790, "28B", RIGHT)
        s["players"][1]["gauge_full"] = 0
        s["players"][2]["gauge_full"] = 1
        c[28]["hp"] = 53
        m[28].update(world_x=886, world_y=233)
        m[36].update(world_x=1104, world_y=203)
        m[37].update(world_x=1111, world_y=209)
        c[30] = dict(role=53, form=53, hp=80)
        m[30] = dict(m[28], world_x=1231, mode=8)
        self.assertIsNone(ctrl.poll(1200, s, c, m))
        c[30]["hp"] = 2
        self.assertEqual(ctrl.poll(1201, s, c, m)[0], (LEFT | DOWN,) * 2)
        m[28].update(world_x=920)
        m[37].update(world_x=1051, world_y=229)
        self.assertEqual(ctrl.poll(1225, s, c, m)[0][1], LEFT)
        self.assertEqual(ctrl.closing, (1229, "28B", LEFT))

    def test_gate_food_stays_visible_until_death_and_heal_are_verified(self):
        s, c, m = staggered()
        ctrl = SwordGate()
        ctrl.regroup, ctrl.dry_start, ctrl.flanking = True, True, 600
        ctrl.closing = 630, "28B", LEFT
        s.update(camera={"x": 920, "y": 33})
        m[36].update(world_x=1212, world_y=190)
        m[37].update(world_x=1026, world_y=216)
        c[36]["hp"], c[37]["hp"] = 10, 3
        c[28]["hp"] = 0
        self.assertEqual(ctrl.poll(800, s, c, m)[0], (0, RIGHT))
        s["drops"] = [dict(kind="inventory", item_id="0x0213", center_x=171, lane_y=193),
                      dict(kind="food", center_x=65, lane_y=174)]
        self.assertEqual(ctrl.poll(864, s, c, m)[0], (0, LEFT | UP))
        c[37]["hp"] = 27
        self.assertEqual(ctrl.poll(900, s, c, m)[0], (0, RIGHT | DOWN))
        self.assertIsNone(ctrl.poll(1081, s, c, m))


class FloorChargeTests(unittest.TestCase):
    def test_initial_entry_needs_low_lane_and_resources_for_three_lifts(self):
        s, c, m = staggered()
        ctrl = SwordGate()
        self.assertEqual(ctrl.poll(500, s, c, m)[0], (LEFT | DOWN,) * 2)
        s["players"][2].update(inventory_slot_count=0, item_candidates=[])
        self.assertIsNone(SwordGate().poll(500, s, c, m))
        s["players"][2]["gauge_full"] = 3
        self.assertEqual(SwordGate().poll(500, s, c, m)[0], (LEFT | DOWN,) * 2)
        m[28]["world_y"] = 199
        self.assertIsNone(SwordGate().poll(500, s, c, m))

    def test_just_moving_left_does_not_start_an_extra_hold(self):
        s, c, m = staggered()
        ctrl = SwordGate()
        ctrl.poll(3, s, c, m)
        m[28].update(world_x=1306, world_y=247)
        m[36].update(world_x=1174, world_y=247)
        m[37].update(world_x=1086, world_y=247)
        self.assertIsNone(ctrl.poll(4, s, c, m))
        self.assertIsNone(ctrl.turn)

    def test_no_water_when_a_bar_remains_even_at_last_intercept(self):
        s, c, m = staggered()
        ctrl = SwordGate()
        m[28].update(world_x=1491, mode=3, vertical_offset=-87)
        m[36].update(world_x=1201, world_y=198)
        m[37].update(world_x=1197, world_y=187)
        c[28]["hp"] = 243
        s["players"][2]["gauge_full"] = 1
        self.assertEqual(ctrl._reset_line(6000, s, c, m, 3)[0], (0, 0))
        self.assertIsNone(ctrl.water)
        m[28].update(world_x=1305, mode=2, vertical_offset=0)
        self.assertEqual(ctrl._low_return(6007, s, c, m)[0], (UP, 0))
        self.assertIsNone(ctrl.water)

    def test_renewed_formation_still_requires_true_air_hit(self):
        s, c, m = staggered()
        ctrl = SwordGate()
        ctrl.relay, ctrl.turn, ctrl.lift = 2, 601, 609
        m[28].update(world_x=1236, mode=12, vertical_offset=-58)
        m[36].update(world_x=1206, world_y=247)
        m[37].update(world_x=1205, world_y=247)
        c[28]["hp"] = 650
        self.assertEqual(ctrl._low_return(751, s, c, m)[0][1], 0)
        m[28].update(world_x=1263, mode=8, vertical_offset=-76)
        self.assertEqual(ctrl._low_return(766, s, c, m)[0][1], 0)
        c[28]["hp"] -= 12
        m[28].update(world_x=1238)
        self.assertEqual(ctrl._low_return(768, s, c, m)[0][1], 0)
        m[28].update(world_x=1263)
        self.assertEqual(ctrl._low_return(775, s, c, m)[0][1], DOWN)
        self.assertEqual(ctrl.bird, 775)


class GateTests(unittest.TestCase):
    def test_high_pass_needs_an_upper_approach_and_room_for_both_seats(self):
        s, c, m = arrival()
        m[28].update(world_y=184)
        v = SwordGate()
        self.assertEqual(v.poll(1, s, c, m)[0], (LEFT | UP, LEFT | UP))
        self.assertTrue(v.upper_entry)
        m[28].update(world_x=1264, world_y=168)
        m[36].update(world_x=1184, world_y=168)
        m[37].update(world_x=1190, world_y=168)
        self.assertEqual(v.poll(2, s, c, m)[0], (RIGHT, RIGHT))
        self.assertFalse(v.regroup)

    def test_second_upper_line_hold_checks_distance_damage_and_facing(self):
        s, c, m = arrival()
        v = SwordGate()
        v.upper_entry, v.relay, v.turn, v.lift = True, 2, 100, 108
        v.tap, v.where, v.hp = 288, 1237, 588
        m[36].update(world_x=1210, world_y=221)
        m[37].update(world_x=1210, world_y=218)
        m[28].update(world_x=1237, world_y=221, mode=12, vertical_offset=-24)
        self.assertEqual(v._low_return(294, s, c, m)[0][1], RIGHT)
        m[28].update(mode=8, world_x=1264, vertical_offset=-74)
        c[28]["hp"] = 576
        self.assertEqual(v._low_return(317, s, c, m)[0][1], 0)
        m[28].update(world_x=1297)
        c[28]["hp"] = v.hp
        self.assertEqual(v._low_return(327, s, c, m)[0][1], 0)
        c[28]["hp"] = 576
        self.assertEqual(v._low_return(328, s, c, m)[0][1], DOWN)
        self.assertEqual(v.bird, 328)

    def test_full_strength_regroup_requires_a_low_charge_and_water_or_third_bar(self):
        s, c, m = arrival()
        c[36].update(hp=74)
        c[37].update(hp=61)
        s["players"][1].update(gauge_full=3)
        m[28].update(world_x=1508, world_y=233)
        m[36].update(world_y=182)
        m[37].update(world_y=195)
        v = SwordGate()
        self.assertFalse(v._can_regroup(s, c, m))
        s["players"][2].update(item_candidates=[dict(slot=1, id="0x021B", count=1)], inventory_slot_count=1)
        self.assertTrue(v._can_regroup(s, c, m))
        self.assertTrue(v.high)
        m[28].update(world_y=217)
        self.assertFalse(SwordGate()._can_regroup(s, c, m))

    def test_turn_before_the_low_charge(self):
        s, c, m = arrival()
        v = SwordGate()
        self.assertEqual(v.poll(1, s, c, m)[0], (LEFT, LEFT))
        m[28].update(world_x=1366)
        m[36].update(world_x=1185)
        m[37].update(world_x=1187)
        self.assertEqual(v.poll(2, s, c, m)[0], (RIGHT, RIGHT))
        for f in range(3, 8):
            v.poll(f, s, c, m)
        self.assertEqual(v.poll(8, s, c, m)[0], (UP, 0))
        ctrl = SimpleNamespace(weapon_routes=SimpleNamespace(gate=v))
        self.assertEqual(list(attempts(8, ctrl)), [(1, 8, RIGHT, "82B", "八阵图", (1,))])
        self.assertFalse(list(attempts(9, ctrl)))

    def test_dont_start_a_double_relay_from_low_reserve(self):
        for seat in (1, 2):
            s, c, m = arrival()
            s["players"][seat]["gauge_full"] = 1
            self.assertIsNone(SwordGate().poll(1, s, c, m))

    def test_second_lift_needs_recent_charge_free_hands_and_the_same_lane(self):
        for reason in ("expired", "low", "miss", "skip", "empty", "wheel", "nocharge"):
            s, c, m, v = low()
            if reason == "low":
                c[28]["hp"] = 1
            if reason == "miss":
                m[37]["world_y"] += 10
            if reason == "skip":
                v.renewed = True
            if reason == "empty":
                s["players"][2]["gauge_full"] = 0
            if reason == "wheel":
                s["players"][1]["panel_closed"] = False
            if reason == "nocharge":
                v.charge = None
            self.assertIsNone(v.poll(388 if reason == "expired" else 372, s, c, m), reason)

    def test_repeat_starts_immediately_then_cannot_repeat_again(self):
        s, c, m, v = low()
        self.assertEqual(v.poll(372, s, c, m)[0], (UP, 0))
        ctrl = SimpleNamespace(weapon_routes=SimpleNamespace(gate=v))
        self.assertEqual(list(attempts(372, ctrl)), [(1, 372, RIGHT, "82B", "八阵图", (1,))])
        for f in (373, 374):
            self.assertEqual(v.poll(f, s, c, m)[0], (UP, 0))
        self.assertEqual(v.poll(375, s, c, m)[0], (DOWN | B, 0))
        v.done, v.bird = True, 420
        v.charge = 650
        self.assertIsNone(v.poll(659, s, c, m))
