"""Two independent player inventories, mounted charge response and the bridge transition."""
import unittest

if __package__:
    from .live_mountain_ride import MountainRide
    from .live_mountain_escort import MountainEscort, _rearguard_window, _foot_here
    from .live_pair_board import PairBoard, RaftEvasion
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
else:
    from live_mountain_ride import MountainRide
    from live_mountain_escort import MountainEscort, _rearguard_window, _foot_here
    from live_pair_board import PairBoard, RaftEvasion
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP


def foot(x, y, mode=2):
    return dict(world_x=x, world_y=y, mode=mode, vertical_offset=0)


def actor(role, hp):
    return dict(role=role, form=role, hp=hp)


def player(weapon, item, count):
    return dict(lives_with_current=1, weapon_id_hint=weapon, panel_closed=True, gauge_full=1,
                hud_item_id=item, hud_item_count=count, selected_slot=1, inventory_slot_count=1,
                item_candidates=[dict(slot=1, id=item, count=count)])


class MountainCase(unittest.TestCase):
    def setUp(self):
        self.f = 500
        self.a = player("0x024C", "0x0230", 2)
        self.b = player("0x0243", "0x0218", 1)
        self.s = dict(chapter=6, chapter_signal=6, phase_byte=0, section_signal=0,
                      pause_combat=False, players={1: self.a, 2: self.b})
        self.c = {28: actor(42, 704), 29: actor(48, 30), 36: actor(5, 10), 37: actor(13, 40)}
        self.m = {28: foot(1481, 190, 1), 29: foot(971, 219, 1),
                  36: foot(1223, 195), 37: foot(1249, 208)}

    def tick(self, keys=(0, 0), **kw):
        self.f += 1
        step = self.plan.poll(self.f, self.s, self.c, self.m, keys, **kw)
        return step[1] if step else None


class WallReserve(MountainCase):
    def setUp(self):
        super().setUp()
        self.plan = MountainRide()
        self.a.update(player("0x0262", "0x023A", 2), equipment_slot_count=1,
                      equipment_candidates=[dict(slot=1, count=1, id="0x026B")])
        self.b.update(gauge_full=0, equipment_slot_count=1,
                      equipment_candidates=[dict(slot=1, count=1, id="0x026D")])
        self.m[28] = foot(1729, 190, 1)
        self.m[36], self.m[37] = foot(1568, 188), foot(1566, 205)
        for k, role in ((29, 48), (30, 58), (31, 59)):
            self.c[k], self.m[k] = actor(role, 55), foot(885, 185, 1)

    def test_seals_wait_for_the_rear_wave(self):
        self.assertIsNone(self.tick(busy=True))
        self.assertEqual(self.tick(), (0, 0))
        self.m[31]["world_x"] = 1321
        self.assertEqual(self.tick(), (D, D))
        self.assertEqual(self.tick(), (0, 0))
        self.assertFalse(self.plan.paid)
        self.a["item_candidates"][0]["count"] = 1
        self.b.update(inventory_slot_count=0, item_candidates=[])
        self.assertEqual(self.tick(), (0, 0))
        self.assertEqual(self.plan.paid, {1, 2})

    def test_no_seal_on_charge_missing_receipt_or_discontinuity(self):
        self.a["item_candidates"][0]["count"] = 1
        self.assertIsNone(self.tick())
        self.a["item_candidates"][0]["count"] = 2
        self.assertEqual(self.tick(), (0, 0))
        self.f += 5
        self.m[31]["world_x"] = 1321
        self.assertIsNone(self.tick())
        self.assertIsNone(self.tick())

    def test_spear_in_emperor_armour_with_two_bars_waits_for_militia_reach(self):
        self.s["section_signal"] = 1
        self.assertIsNone(self.tick())
        self.b["gauge_full"] = 2
        self.assertEqual(self.tick(), (0, 0))
        self.assertTrue(self.plan.spear_front)
        self.m[31]["world_x"] = 1321
        self.assertEqual(self.tick(), (0, 0))
        self.m[31]["world_x"] = 1366
        self.assertEqual(self.tick(), (D, D))

    def test_charge_book_waits_for_contact_and_never_repeats(self):
        def press():
            self.f += 1
            return self.plan._pin_rider(self.f, self.s, self.c, self.m, 2, self.b)
        self.b.update(player("0x0243", "0x0225", 1), gauge_full=2)
        self.assertIsNone(press())
        self.c[36]["role"] = 26
        self.assertIsNone(press())
        self.m[28] = foot(1548, 190, 3)
        self.assertIsNone(press())
        self.m[28]["mode"] = 1
        self.b["gauge_full"] = 1
        self.assertIsNone(press())
        self.b["gauge_full"] = 2
        self.assertEqual(press(), D)
        self.assertEqual(press(), 0)
        self.b.update(inventory_slot_count=0, item_candidates=[])
        self.assertEqual(press(), 0)
        self.assertTrue(self.plan.charge_book.done)
        self.assertIsNone(press())

    def test_first_cao_ren_stops_attacking_when_charge_restarts(self):
        def press():
            self.f += 1
            return self.plan._pin_rider(self.f, self.s, self.c, self.m, 1, self.a)
        self.m[36], self.m[28] = foot(1487, 204), foot(1434, 198, 8)
        self.assertIsNone(press())
        self.c[36]["role"] = 26
        self.c[28]["hp"] = 249
        self.assertEqual(press(), LEFT | A)
        self.assertIsNone(press())
        self.f += 6
        self.m[28]["mode"] = 3
        self.assertEqual(press(), UP)
        self.plan.hold.clear()
        self.plan.extra = self.f
        self.assertIsNone(press())

    def test_book_requires_a_real_dismount_and_lethal_threat(self):
        self.plan.wall_wheels = {}
        self.plan.confirmed = True
        self.plan.extra = self.f - 100
        self.c[37]["hp"] = 2
        self.b.update(player("0x0243", "0x0225", 1), gauge_full=0)
        def press():
            self.f += 1
            answer = self.plan.follow(self.f, self.s, self.c, self.m, (LEFT, RIGHT))
            return answer[1] if answer else None
        self.assertIsNone(press())
        self.c[28] = actor(45, 195)
        self.m[28] = foot(1587, 220, 1)
        self.c[37]["hp"] = 19
        self.assertIsNone(press())
        self.c[37]["hp"] = 2
        self.assertEqual(press(), (LEFT, D))
        self.b.update(inventory_slot_count=0, item_candidates=[])
        self.assertEqual(press(), (LEFT, 0))
        self.assertIsNone(press())


class Arrival(MountainCase):
    def setUp(self):
        super().setUp()
        self.plan = MountainRide()

    def send(self):
        self.assertEqual(self.tick(), (D, D))
        self.a["item_candidates"][0]["count"] = 1
        self.b.update(inventory_slot_count=0, item_candidates=[])
        self.assertEqual(self.tick(), (0, 0))
        self.c[36]["role"] = 29
        self.m[28]["mode"] = 2

    def test_no_charge_into_an_unconfirmed_room(self):
        self.assertIsNone(self.tick(busy=True))
        self.assertIsNone(self.tick((D, 0)))
        self.s["second_boss"] = dict(name="孟获")
        self.assertIsNone(self.tick())
        self.s["second_boss"] = None
        self.c[30] = actor(41, 352)
        self.assertIsNone(self.tick())
        self.c.pop(30)
        self.c[38] = actor(7, 20)
        self.assertIsNone(self.tick())
        self.c.pop(38)
        self.c[29]["hp"] = 0
        self.assertIsNone(self.tick())

    def test_both_items_selected_and_walk_in_range(self):
        for data, key, bad in ((self.a, "hud_item_id", "0x023A"), (self.b, "hud_item_count", 2),
                               (self.b, "weapon_id_hint", "0x0261"), (self.a, "gauge_full", 0),
                               (self.m[36], "world_x", 1160), (self.m[37], "world_y", 243),
                               (self.m[28], "mode", 3), (self.c[28], "hp", 680)):
            original = data[key]
            data[key] = bad
            self.assertIsNone(self.tick())
            data[key] = original
        self.assertEqual(self.tick(), (D, D))

    def test_missing_debit_never_retries_d(self):
        self.tick()
        for _ in range(35):
            self.assertEqual(self.tick(), (0, 0))
        self.assertIsNone(self.tick())
        self.assertTrue(self.plan.done)

    def test_independent_confirmation_before_chasing(self):
        self.tick()
        self.b.update(inventory_slot_count=0, item_candidates=[])
        self.assertEqual(self.tick(), (0, 0))
        self.assertEqual(self.tick()[1], RIGHT | UP)
        self.assertEqual(self.plan.paid, {2})
        self.a["item_candidates"][0]["count"] = 1
        self.tick()
        self.assertEqual(self.tick()[0], 0)
        self.c[36]["role"] = 29
        self.assertEqual(self.tick()[0], RIGHT)

    def test_summon_slash_and_charged_spear(self):
        self.send()
        self.m[28]["world_x"] = 1362
        self.assertEqual([self.tick() for _ in range(8)], [(DOWN, DOWN)] * 4 + [(UP | B, UP | B)] * 4)
        self.b["gauge_full"] = 0
        self.tick()
        self.tick()
        self.assertEqual(self.tick()[1], DOWN)
        self.c[28] = actor(45, 198)
        self.assertIsNone(self.tick())
        self.assertTrue(self.plan.done)

    def test_evasive_line_changes_when_already_near_bottom(self):
        self.send()
        self.c[28]["hp"] = 370
        self.m[28].update(world_x=1323, world_y=220, mode=3)
        self.m[36]["world_y"] = 222
        self.assertEqual(self.tick()[0], UP | RIGHT)
        self.m[36]["mode"] = 8
        self.assertEqual(self.tick()[0], 0)
        self.assertNotIn(1, self.plan.hold)

    def test_rear_escape_requires_a_real_attack_and_enough_health(self):
        self.send()
        self.b["gauge_full"] = 0
        self.m[29] = foot(1150, 210, 3)
        self.c[37]["hp"] = 8
        self.assertFalse(self.tick()[1] & B)
        self.c[37]["hp"] = 9
        self.m[29]["mode"] = 2
        self.assertFalse(self.tick()[1] & B)
        self.m[29]["mode"] = 3
        self.assertEqual([self.tick()[1] for _ in range(3)], [A | B] * 3)
        self.assertFalse(self.tick()[1] & B)

    def test_abort_on_frame_gap_or_lost_ally(self):
        self.send()
        self.f += 1
        self.assertIsNone(self.tick())
        self.assertTrue(self.plan.done)
        self.setUp()
        self.send()
        self.c[36]["hp"] = 0
        self.assertIsNone(self.tick())

    def recovered(self):
        self.c[36]["hp"] = 45
        self.b.update(equipment_slot_count=1, equipment_candidates=[dict(slot=1, count=1, id="0x026D")])
        self.send()
        self.tick()
        self.c[36]["role"] = 5
        self.a["hud_item_count"] = 1

    def test_healed_fan_requires_known_coat_and_reserve_seal(self):
        self.c[36]["hp"] = 45
        self.assertIsNone(self.tick())
        self.b.update(equipment_slot_count=1, equipment_candidates=[dict(slot=1, count=1, id="0x026D")])
        self.a["hud_item_count"] = self.a["item_candidates"][0]["count"] = 1
        self.assertIsNone(self.tick())
        self.a["hud_item_count"] = self.a["item_candidates"][0]["count"] = 2
        self.assertEqual(self.tick(), (D, D))

    def test_right_edge_and_bottom_charge_use_distinct_escape_lanes(self):
        self.recovered()
        self.s["camera"] = dict(x=812, y=25)
        self.m[28] = foot(1240, 216, 3)
        self.c[28]["hp"] = 386
        self.assertEqual(self.tick()[0], UP)
        self.m[36]["mode"] = 8
        self.assertEqual(self.tick()[0], 0)
        self.m[36] = foot(1200, 228)
        self.assertEqual(self.tick()[0], UP | RIGHT)

    def test_second_order_is_once_only_and_must_be_debited(self):
        self.recovered()
        self.c[28]["hp"] = 285
        self.a["hud_item_id"] = "0x023A"
        self.assertFalse(self.tick()[0] & D)
        self.a["hud_item_id"] = "0x0230"
        self.assertEqual(self.tick()[0], D)
        for _ in range(55):
            self.assertFalse(self.tick()[0] & D)
        self.assertIsNone(self.tick())
        self.assertTrue(self.plan.done)
        self.assertFalse(self.plan.confirmed)

    def test_xiahou_after_dismount_never_changes_companion_input(self):
        self.recovered()
        self.c[28]["hp"] = 288
        self.assertEqual(self.tick()[0], D)
        self.c[36]["role"] = 29
        self.a.update(inventory_slot_count=0, item_candidates=[])
        self.tick()
        self.assertTrue(self.plan.confirmed)
        self.c[28] = actor(45, 186)
        self.m[28] = foot(1300, 198)
        def follow(one=0):
            return self.plan.follow(self.f + 2, self.s, self.c, self.m, (one, A | LEFT))
        self.assertEqual(follow()[1], (DOWN, A | LEFT))
        self.assertIsNone(follow(B))
        self.c[36]["role"] = 5
        self.assertIsNone(follow())

    def test_writ_in_danger_of_scrolling_off_only_blocks_forward_walk(self):
        self.plan.extra, self.plan.confirmed = self.f - 500, True
        self.c[28] = actor(45, 0)
        self.s.update(section_signal=2, timer_hint=7, drops=[dict(kind="seal_refill", center_x=56)],
                      hit_lanes=[dict(slot=3)])
        def follow(two=RIGHT):
            return self.plan.follow(self.f, self.s, self.c, self.m, (RIGHT | UP, two))
        self.assertEqual(follow()[1], (UP, 0))
        self.assertIsNone(follow(A | RIGHT))
        self.assertIsNone(follow(LEFT))
        self.s["drops"][0]["center_x"] = 199
        self.assertIsNone(follow())
        self.s["drops"][0]["center_x"] = 58
        self.s["timer_hint"] = 4
        self.assertIsNone(follow())

    def test_dismounted_spears_require_independent_threats(self):
        self.c[28], self.m[28] = actor(45, 59), foot(1410, 247, 3)
        self.c[36]["role"] = 29
        self.m[36], self.m[37] = foot(1164, 195), foot(1079, 240)
        self.m[29] = foot(1461, 201)
        def cover(age, keys=(RIGHT, A)):
            return self.plan._spears(self.f + age, self.c, self.m, keys)
        self.assertIsNone(cover(0))
        self.m[29]["mode"] = 3
        self.assertEqual(cover(1)[1], (DOWN, A))
        self.assertEqual(cover(5)[1], (UP | B, A))
        self.assertIsNone(cover(12))
        self.c[31], self.m[31] = actor(48, 3), foot(1044, 247)
        self.assertIsNone(cover(35))
        self.assertEqual(cover(36, (LEFT, 0))[1], (LEFT, UP))
        self.assertIsNone(cover(37, (LEFT, D)))
        self.assertIsNone(cover(60, (LEFT, 0)))

    def ice_gear(self):
        self.c[36]["hp"], self.c[37]["hp"] = 36, 51
        self.a.update(weapon_id_hint="0x024D", equipment_slot_count=1,
                      equipment_candidates=[dict(slot=1, count=1, id="0x026D")])
        self.b.update(equipment_slot_count=1, equipment_candidates=[dict(slot=1, count=1, id="0x026B")])
        self.m[36], self.m[37] = foot(1568, 198), foot(1567, 206)
        self.m[28] = foot(1729, 190, 1)
        for k, r in ((29, 48), (30, 58), (31, 59)):
            self.c[k], self.m[k] = actor(r, 55), foot(991, 202)

    def test_ice_formation_waits_for_pursuers_and_checks_equipment(self):
        self.ice_gear()
        self.assertIsNone(self.tick())
        self.m[30]["world_x"] = 1070
        self.c[29]["hp"] = 0
        self.assertIsNone(self.tick())
        self.c[29]["hp"] = 45
        self.b["equipment_candidates"][0]["id"] = "0x026D"
        self.assertIsNone(self.tick())
        self.b["equipment_candidates"][0]["id"] = "0x026B"
        self.assertEqual(self.tick(), (D, D))

    def cao_gear(self, *, seals=3, militia=1):
        self.ice_gear()
        self.a.update(gauge_full=2, inventory_slot_count=2, hud_item_id="0x0262", hud_item_count=1,
                      item_candidates=[dict(slot=1, id="0x0262", count=1),
                                       dict(slot=2, id="0x023A", count=seals)])
        self.b["gauge_full"] = 2
        self.b["item_candidates"][0]["count"] = self.b["hud_item_count"] = militia

    def test_cao_selects_first_then_checks_active_stock_and_all_three_pursuers(self):
        self.cao_gear(seals=4, militia=2)
        self.assertEqual(self.tick((0, UP)), (C, UP))
        self.a.update(selected_slot=2, hud_item_id="0x023A", hud_item_count=4)
        self.assertEqual(self.tick(), (0, 0))
        self.m[30]["world_x"] = 1070
        self.assertEqual(self.tick(), (D, D))
        self.a["item_candidates"][1]["count"] = self.a["hud_item_count"] = 3
        self.b["item_candidates"][0]["count"] = self.b["hud_item_count"] = 1
        self.c[36]["role"] = 26
        self.tick()
        self.assertEqual(self.plan.paid, {1, 2})
        self.assertEqual(self.plan.ally, 26)
        self.m[28].update(world_x=1698, mode=2)
        self.assertEqual([self.tick()[0] for _ in range(9)],
                         [DOWN]*3 + [DOWN | RIGHT]*3 + [RIGHT | B]*3)
        self.assertEqual(self.tick()[0], 0)  # Release before the original hero returns.
        self.c[36]["role"] = 5
        self.c[28]["hp"] = 510
        self.assertEqual(self.tick()[0], D)
        self.assertFalse(self.plan.confirmed)
        self.c[36]["role"] = 26
        self.a["item_candidates"][1]["count"] = self.a["hud_item_count"] = 2
        self.tick()
        self.assertTrue(self.plan.confirmed)
        self.c[36]["role"] = 5
        self.c[28]["hp"] = 348
        self.plan.move.clear()
        self.assertEqual(self.tick()[0], D)
        self.assertFalse(self.plan.confirmed)
        self.c[36]["role"] = 26
        self.a["item_candidates"][1]["count"] = self.a["hud_item_count"] = 1
        self.tick()
        self.assertTrue(self.plan.confirmed)
        self.c[36]["role"] = 5
        self.assertFalse(self.tick()[0] & D)
        self.assertEqual(self.plan.uses, 3)

    def test_no_wheel_if_resources_are_short_or_a_pursuer_is_already_close(self):
        self.cao_gear(seals=2)
        self.assertIsNone(self.tick())
        self.cao_gear()
        self.a["gauge_full"] = 1
        self.assertIsNone(self.tick())
        self.a["gauge_full"] = 2
        self.m[30]["world_x"] = 1450
        self.assertIsNone(self.tick())
        self.m[30]["world_x"] = 958
        self.assertEqual(self.tick(), (C, 0))
        self.f += 1
        self.assertIsNone(self.tick())
        self.assertTrue(self.plan.done)

    def test_lower_lane_cut_and_armor_recovery_leave_the_other_seat_in_control(self):
        self.cao_gear()
        self.plan.ally, self.plan.extra, self.plan.confirmed = 26, self.f-200, True
        self.s.update(section_signal=2, timer_hint=10, camera=dict(x=1152))
        self.c[28], self.m[28] = actor(45, 31), foot(1428, 201, 3)
        self.m[36], self.m[37] = foot(1516, 247), foot(1477, 247, 8)
        self.c[29], self.m[29] = actor(59, 55), foot(1341, 247, 3)
        def follow(keys=(0, RIGHT)):
            self.f += 1
            reply = self.plan.follow(self.f, self.s, self.c, self.m, keys)
            return reply[1] if reply else None
        self.assertIsNone(follow())
        self.m[29]["vertical_offset"] = -53
        self.assertEqual(follow(), (DOWN, RIGHT))
        self.m[36]["mode"] = 8
        self.assertIsNone(follow())
        self.m[36]["mode"] = 2
        self.assertIsNone(follow())
        self.c[28]["hp"] = 0
        self.s["drops"] = [dict(item_id="0x026F", center_x=62)]
        self.assertEqual(follow((A | LEFT, B)), (LEFT, B))
        self.assertIsNone(follow((A | B, 0)))
        self.assertIsNone(follow((D, 0)))
        self.m[36]["world_x"] = 1231
        self.assertIsNone(follow((A, B)))
        self.m[36]["world_x"] = 1380
        self.s["timer_hint"] = 4
        self.assertIsNone(follow((A, B)))

    def test_ice_requires_a_second_summon_and_a_selected_wu_book(self):
        self.ice_gear()
        self.m[30]["world_x"] = 1070
        self.send()
        self.tick()
        self.c[36]["role"] = 5
        self.a["hud_item_count"] = 1
        self.m[28]["world_x"] = 1780
        self.c[28]["hp"] = 415
        self.assertEqual(self.tick()[0], D)
        self.c[36]["role"] = 29
        self.c[28]["hp"] = 255
        self.s["players"][2] = player("0x0243", "0x0226", 1)
        self.assertFalse(self.tick()[1] & D)
        self.a.update(inventory_slot_count=0, item_candidates=[])
        self.s["players"][2] = player("0x0243", "0x0225", 1)
        self.assertFalse(self.tick()[1] & D)
        self.s["players"][2] = player("0x0243", "0x0226", 1)
        self.assertEqual(self.tick()[1], D)
        self.assertIsNone(self.plan.book_paid)
        self.assertFalse(self.tick()[1] & D)
        self.s["players"][2].update(inventory_slot_count=0, item_candidates=[])
        self.tick()
        self.assertEqual(self.plan.book_paid, self.f)


class IcePincer(MountainCase):
    def setUp(self):
        super().setUp()
        self.plan = MountainEscort()
        self.a = self.s["players"][1] = player("0x024D", "0x022D", 2)
        self.a.update(lives_with_current=2, inventory_slot_count=2)
        self.a["item_candidates"].append(dict(id="0x0223", slot=2, count=1))
        self.b.update(inventory_slot_count=3)
        self.b["item_candidates"].extend([dict(id="0x0226", slot=2, count=1),
                                          dict(id="0x022D", slot=3, count=3)])
        self.m[36], self.m[37] = foot(1315, 185), foot(1250, 207)
        self.m[29] = foot(810, 240)
        self.c[36]["hp"] = 44
        self.c[30], self.c[31] = actor(58, 55), actor(59, 55)
        self.m[30], self.m[31] = foot(890, 170), foot(892, 177)

    def opening(self):
        self.assertEqual(self.tick(), (0, 0))
        self.m[30]["world_x"] = 955
        self.assertEqual(self.tick(), (D, D))
        self.a["item_candidates"][0]["count"] = self.a["hud_item_count"] = 1
        self.b.update(player("0x0243", "0x0226", 1))
        self.b.update(inventory_slot_count=2)
        self.b["item_candidates"].append(dict(id="0x022D", slot=2, count=3))
        self.tick()

    def test_reject_missing_chapter_life_reserve_partner_or_wrong_seal(self):
        for target, key, value in ((self.s, "chapter_signal", 5), (self.a, "lives_with_current", 1),
                                   (self.b, "hud_item_id", "0x0226"), (self.m[36], "vertical_offset", -18),
                                   (self.c[31], "role", 42), (self.b, "gauge_full", 2)):
            before = target[key]
            target[key] = value
            self.assertIsNone(self.tick())
            target[key] = before
        self.a["item_candidates"][1]["id"] = "0x023A"
        self.assertIsNone(self.tick())
        self.assertIsNone(self.plan.pincer)

    def test_no_repeat_if_only_one_stack_debited(self):
        self.m[30]["world_x"] = 1020
        self.assertEqual(self.tick(), (D, D))
        self.a["item_candidates"][0]["count"] = self.a["hud_item_count"] = 1
        for _ in range(40):
            keys = self.tick()
            self.assertFalse(keys and any(k & D for k in keys))
        self.assertTrue(self.plan.pincer.done)

    def test_needs_two_lotus_throws_and_preserves_a_larger_stack(self):
        self.a["item_candidates"][0]["count"] = self.a["hud_item_count"] = 1
        self.assertIsNone(self.tick())
        self.a["item_candidates"][0]["count"] = self.a["hud_item_count"] = 4
        self.m[30]["world_x"] = 1040
        self.assertEqual(self.tick(), (D, D))
        self.assertEqual(self.plan.pincer.opening[1].count, 4)

    def test_no_early_item_when_followers_never_arrive(self):
        replies = [self.tick() for _ in range(189)]
        self.assertTrue(all(not r or r == (0, 0) for r in replies))
        self.assertIsNone(replies[-1])

    def test_confirm_debits_and_ignore_brief_hud_blink_then_exit_on_gap(self):
        self.opening()
        self.s["players"].pop(2)
        self.assertIsNotNone(self.tick())
        self.s["players"][2] = self.b
        self.f += 2
        self.assertIsNone(self.tick())
        self.assertTrue(self.plan.pincer.done)

    def test_followup_only_when_rear_soldiers_come_close(self):
        self.opening()
        self.a["gauge_full"] = self.b["gauge_full"] = 0
        self.c[28]["hp"] = 555
        self.assertFalse(any(k & D for k in self.tick()))
        self.m[30].update(world_x=1120, world_y=210)
        self.assertEqual(self.tick()[1], D)
        self.b.update(player("0x0243", "0x022D", 3))
        self.b["gauge_full"] = 0
        self.m[31].update(world_x=1200, world_y=181)
        self.assertEqual(self.tick()[0], D)
        self.a.update(player("0x024D", "0x0223", 1))
        self.a.update(lives_with_current=2, gauge_full=0)
        self.tick()
        self.m[28].update(mode=3, world_x=1230, world_y=223)
        self.c[28]["hp"] = 227
        self.assertEqual(self.tick(), (D, UP))
        self.assertEqual(self.tick(), (0, UP))
        self.a.update(inventory_slot_count=0, item_candidates=[])
        self.m[37]["world_y"] = 181
        self.assertEqual(self.tick(), (0, 0))
        self.c[28].update(role=45, form=45, hp=82)
        self.m[28].update(mode=8, world_x=1410)
        self.assertEqual(self.tick()[1], D)
        self.assertNotEqual(self.tick()[1], D)

    def test_back_off_when_a_new_player_or_attack_takes_over(self):
        self.opening()
        self.c[38] = actor(5, 48)
        self.assertIsNone(self.tick())
        self.assertTrue(self.plan.pincer.done)
        self.setUp()
        self.opening()
        self.assertIsNone(self.tick(busy=True))
        self.assertTrue(self.plan.pincer.done)


class Escort(MountainCase):
    def setUp(self):
        super().setUp()
        self.a = self.s["players"][1] = player("0x024C", "0x022D", 1)
        self.m.update({28: foot(540, 190, 1), 29: foot(77, 190, 1),
                       36: foot(116, 177, 3), 37: foot(311, 190)})
        self.plan = MountainEscort()

    def test_confirm_rear_soldier_and_motion_after_a_gap(self):
        for _ in range(3):
            self.assertIsNone(self.tick())
        self.f += 1
        for _ in range(3):
            self.assertIsNone(self.tick())
        self.assertEqual(self.tick(), (DOWN | RIGHT, DOWN | RIGHT))
        self.f += 1
        self.assertIsNone(self.tick())
        self.assertTrue(self.plan.done)

    def test_dont_commit_if_another_route_has_the_seal_or_the_pair_is_not_free(self):
        for change in ("busy", "seal", "weapon", "solo", "panel", "free", "action", "missing", "bag", "extra"):
            with self.subTest(change=change):
                self.setUp()
                if change == "seal":
                    self.a["item_candidates"][0]["id"] = "0x0230"
                elif change == "weapon":
                    self.b["weapon_id_hint"] = "0x0244"
                elif change == "solo":
                    del self.s["players"][2]
                elif change == "panel":
                    self.b["open_panel"] = "items"
                elif change == "free":
                    self.m[36]["mode"] = 2
                elif change == "missing":
                    del self.m[29]["world_x"]
                elif change == "bag":
                    self.a["inventory_slot_count"] = 2
                elif change == "extra":
                    self.c[38] = actor(4, 10)
                for _ in range(6):
                    self.assertIsNone(self.tick((D if change == "action" else 0, 0), busy=change == "busy"))
                self.assertIsNone(self.plan.start)

    def test_both_out_of_charge_and_two_soldiers_behind(self):
        self.c[28]["hp"] = 212
        self.m[36]["mode"] = self.m[28]["mode"] = 2
        self.a["gauge_full"] = self.b["gauge_full"] = 0
        self.assertFalse(_rearguard_window(self.s, self.c, self.m))
        self.c[31], self.m[31] = actor(48, 50), foot(90, 200)
        self.assertTrue(_rearguard_window(self.s, self.c, self.m))
        self.a["gauge_full"] = 1
        self.assertFalse(_rearguard_window(self.s, self.c, self.m))

    def foot_phase(self):
        self.c[28] = actor(45, 110)
        self.m[28] = dict(foot(476, 190, 8), vertical_offset=-63)
        self.s["section_signal"] = 1

    def test_no_standalone_foot_phase(self):
        self.foot_phase()
        self.assertTrue(_foot_here(self.s, self.c, self.m))
        self.assertIsNone(self.tick())
        self.s["second_boss"] = dict(name="孟获")
        self.assertFalse(_foot_here(self.s, self.c, self.m))
        self.s.pop("second_boss")
        self.c.pop(37)
        self.assertFalse(_foot_here(self.s, self.c, self.m))

    def test_only_one_scroll_during_the_launch(self):
        self.foot_phase()
        self.plan.start = self.f-20
        self.plan.last = self.plan.covering = self.f
        self.assertEqual(self.tick()[1], D)
        self.assertFalse(self.tick()[1] & D)
        self.b.update(item_candidates=[], hud_item_id=None, hud_item_count=0,
                      inventory_slot_count=0, selected_slot=None)
        self.tick()
        self.assertTrue(self.plan.paid)
        self.assertFalse(self.tick()[1] & D)


class Raft(MountainCase):
    def setUp(self):
        super().setUp()
        self.plan = RaftEvasion()
        self.s["phase_byte"], self.s["section_signal"] = 4, 2
        self.c[36]["hp"] = 11
        self.m[36], self.m[37] = foot(208, 164), foot(215, 166)
        self.c[28], self.m[28] = actor(63, 48), foot(420, 168, 3)

    def test_second_line_spends_gold_only_when_all_three_sailors_are_down(self):
        self.a["weapon_id_hint"] = "0x024D"
        self.b.update(player("0x0243", "0x022A", 3))
        self.s["section_signal"] = 3
        self.m[36], self.m[37] = foot(800, 197, 3), foot(902, 205)
        for slot, x in enumerate((704, 635, 1150), 28):
            self.c[slot], self.m[slot] = actor(63, 35), foot(x, 201, 8)
        self.m[30]["mode"] = 2
        self.assertIsNone(self.tick())
        self.m[30]["mode"] = 8
        self.assertIsNone(self.tick(busy=True))
        self.assertEqual(self.tick((LEFT | A, LEFT)), (LEFT | A, D))
        self.b.update(player("0x0243", "0x022A", 2))
        self.assertEqual(self.tick((A, RIGHT)), (A, 0))
        self.assertIsNone(self.tick())

    def test_bank_lotus_needs_the_front_slot_and_two_flanks(self):
        self.s["section_signal"] = 4
        self.a["weapon_id_hint"] = "0x024D"
        self.b.update(player("0x0243", "0x022D", 3))
        self.m[36], self.m[37] = foot(1325, 165), foot(1308, 183)
        for slot, x in enumerate((900, 1452, 805), 28):
            self.c[slot] = actor(55 if slot == 28 else 68, 90)
            self.m[slot] = foot(x, 220, 1)
        self.assertIsNone(self.tick())
        self.m[37]["world_x"] = 1328
        self.c[30]["hp"] = 0
        self.assertIsNone(self.tick())
        self.c[30]["hp"] = 60
        self.assertEqual(self.tick((UP, RIGHT)), (UP, D))
        self.f += 10
        self.assertIsNone(self.tick())

    def test_ice_fan_turns_back_only_for_a_pincer_and_preserves_spear_input(self):
        self.a["weapon_id_hint"] = "0x024D"
        self.c[36]["hp"] = 58
        self.m[36], self.m[37] = foot(760, 219), foot(634, 219, 3)
        self.m[28] = foot(898, 194)
        self.c[29], self.m[29] = actor(63, 54), foot(896, 200)
        self.assertIsNone(self.tick())
        self.c[30], self.m[30] = actor(63, 35), foot(590, 223, 8)
        self.m[30]["vertical_offset"] = -20
        self.assertIsNone(self.tick())
        self.m[30]["vertical_offset"] = 0
        self.assertEqual(self.tick((RIGHT, A)), (DOWN, A))
        for _ in range(5):
            self.tick((RIGHT, A))
        self.assertEqual(self.tick((RIGHT, A)), (LEFT | A, A))
        self.m[36]["mode"] = 8
        self.assertIsNone(self.tick())

    def test_ice_spear_steps_out_only_while_fan_is_committed(self):
        self.a["weapon_id_hint"] = "0x024D"
        self.m[36], self.m[37] = foot(669, 193), foot(788, 206)
        self.m[28] = foot(830, 196, 1)
        self.m[28]["vertical_offset"] = -23
        self.assertIsNone(self.tick())
        self.m[36]["mode"] = 6
        self.assertEqual(self.tick((LEFT, RIGHT)), (LEFT, DOWN))
        self.f += 35
        self.assertIsNone(self.tick())

    def test_close_tiger_needs_both_players_in_the_lunge_lane(self):
        self.s["section_signal"] = 3
        self.a["weapon_id_hint"] = "0x024D"
        self.m[36], self.m[37] = foot(1055, 219), foot(1069, 218)
        self.c[28], self.m[28] = actor(68, 99), foot(1156, 220)
        self.assertIsNone(self.tick())
        self.m[28]["mode"] = 3
        self.m[37]["world_y"] = 195
        self.assertIsNone(self.tick())
        self.m[37]["world_y"] = 218
        self.assertIsNone(self.tick((0, D)))
        self.assertEqual(self.tick((LEFT, A)), (UP, UP))
        self.f += 25
        self.assertIsNone(self.tick())

    def test_water_soldier_landing_needs_both_coats_and_leaves_spear_alone(self):
        self.s["section_signal"] = 3
        self.c[36]["hp"] = 17
        self.m[36], self.m[37] = foot(703, 205), foot(719, 198, 3)
        self.m[28] = foot(780, 200, 1)
        self.assertIsNone(self.tick())
        self.a.update(equipment_slot_count=1, equipment_candidates=[dict(slot=1, count=1, id="0x026F")])
        self.b.update(equipment_slot_count=1, equipment_candidates=[dict(slot=1, count=1, id="0x026D")])
        self.a["weapon_id_hint"] = "0x024D"
        self.assertIsNone(self.tick())
        self.a["weapon_id_hint"] = "0x024C"
        self.m[28]["vertical_offset"] = -54
        self.assertIsNone(self.tick())
        self.m[28]["vertical_offset"] = -17
        self.assertEqual(self.tick((RIGHT, LEFT | A)), (RIGHT | DOWN, LEFT | A))
        self.m[36]["mode"] = 8
        self.assertIsNone(self.tick())
        self.m[36]["mode"] = 2
        self.f += 35
        self.assertIsNone(self.tick())

    def test_single_exposed_spear_blocks_on_both_sides_of_the_fan(self):
        self.a["weapon_id_hint"] = "0x024D"
        self.c[37]["hp"] = 4
        self.m[28]["vertical_offset"] = -43
        self.m[36] = foot(65, 212)
        self.assertEqual(self.tick((LEFT, RIGHT)), (LEFT, RIGHT | C))
        self.m[28]["world_x"] = 200
        self.assertIsNone(self.tick())
        self.m[28]["world_x"] = 400
        self.s["section_signal"] = 3
        self.assertIsNone(self.tick())
        self.m[36] = foot(304, 166, 3)
        self.assertEqual(self.tick((A, 0)), (A, RIGHT | C))
        self.m[37]["mode"] = 8
        self.assertIsNone(self.tick())

    def test_face_the_newly_landed_sailor_on_the_existing_attack_edge_only(self):
        self.s["section_signal"] = 3
        self.c[37]["hp"] = 4
        self.m[36], self.m[28] = foot(328, 210), foot(246, 167)
        self.assertIsNone(self.tick())
        self.assertIsNone(self.tick((0, LEFT | A)))
        self.assertEqual(self.tick((UP, A)), (UP, RIGHT | A))
        self.assertIsNone(self.tick())
        self.m[28]["vertical_offset"] = -6
        self.assertIsNone(self.tick((UP, A)))

    def test_shared_tiger_sidestep_requires_both_in_danger_and_can_be_interrupted(self):
        self.s["section_signal"] = 4
        self.c[28], self.m[28] = actor(68, 30), foot(435, 220)
        self.m[36] = foot(231, 218)
        self.assertIsNone(self.tick())
        self.m[37] = foot(224, 210)
        self.assertIsNone(self.tick((D, 0)))
        self.assertEqual(self.tick((LEFT, RIGHT)), (UP, UP))
        self.m[28]["mode"] = 8
        self.assertIsNone(self.tick(busy=True))
        self.assertIsNone(self.tick())

    def test_leap_only_when_it_threatens_both_players(self):
        self.m[36]["world_x"] = 172
        self.assertIsNone(self.tick())
        self.m[36]["world_x"] = 203
        self.assertEqual(self.tick((RIGHT, RIGHT)), (DOWN, DOWN))
        self.m[28]["mode"] = 2
        self.assertIsNone(self.tick())
        self.assertTrue(self.plan.done)

    def test_no_evasion_for_unknown_target_stale_warning_or_busy_players(self):
        for obj, key, change in ((self.c[28], "role", 55), (self.c[28], "form", 54),
                                 (self.m[28], "vertical_offset", -76), (self.m[36], "mode", 3),
                                 (self.m[37], "world_y", 187), (self.c[36], "hp", 44),
                                 (self.s, "position_suspended", True), (self.b, "open_panel", "items")):
            old = obj.get(key)
            obj[key] = change
            self.assertIsNone(self.tick())
            obj[key] = old
        self.assertIsNone(self.tick(busy=True))
        self.assertIsNone(self.tick((0, D)))
        self.assertIsNotNone(self.tick())
        self.f += 1
        self.assertIsNone(self.tick())
        self.assertTrue(self.plan.done)

    def pincer(self):
        self.s["section_signal"] = 3
        for i in (28, 29, 34):
            self.c[i] = actor(56, 50)
        self.m.update({28: foot(418, 200, 1), 29: foot(590, 166, 1), 34: foot(1820, 180, 8)})

    def test_landing_pincer_needs_two_sides_and_preserves_spear_input(self):
        self.pincer()
        self.assertIsNone(self.tick())
        self.m[29] = foot(0, 184, 1)
        for _ in range(38):
            self.assertEqual(self.tick((0, RIGHT)), (RIGHT | UP, RIGHT))
        self.assertIsNone(self.tick())

    def test_do_not_repeat_the_pincer_escape_after_being_hit(self):
        self.pincer()
        self.m[29] = foot(0, 184, 1)
        self.assertIsNotNone(self.tick())
        self.m[36]["mode"] = 8
        self.assertIsNone(self.tick())
        self.m[36]["mode"] = 2
        self.assertIsNone(self.tick())


class Bridge(MountainCase):
    def setUp(self):
        super().setUp()
        self.plan = PairBoard()
        self.s.update(section_signal=2, timer_hint=10, camera=dict(x=1045, y=33),
                      drops=[dict(kind="seal_refill", center_x=135, lane_y=188)],
                      sprites=[(40, 30, 32, 8, 7, 0, 0x5DFF97)])
        self.c[28] = actor(45, 0)
        self.c[36]["hp"] = 6
        self.m[36] = foot(1331, 180)
        self.a.update(inventory_slot_count=2)
        self.a["item_candidates"].append(dict(slot=2, id="0x023A", count=3))

    def bridge(self):
        self.s["sprites"].append((299, 167, 256, 64, 22, 0, 0x7A7C39))
        self.s.update(camera=dict(x=1549, y=33), timer_hint=6, drops=[])
        self.m[36], self.m[37] = foot(1835, 239), foot(1839, 239)

    def test_lagging_partner_leaves_the_top_lip_before_the_leader_jumps(self):
        self.bridge()
        for rear, lead in ((36, 37), (37, 36)):
            self.m[lead] = foot(1839, 239)
            for y, action in ((191, RIGHT | DOWN), (215, RIGHT | DOWN), (216, RIGHT), (220, RIGHT)):
                self.m[rear] = foot(1607, y)
                keys = self.tick()
                self.assertEqual(keys[rear-36], action)
                self.assertEqual(keys[lead-36], DOWN)

    def test_advance_keeps_normal_heading_on_short_or_level_approach(self):
        self.bridge()
        self.m[36] = foot(1607, 191)
        for x, y in ((1678, 221), (1710, 195)):
            self.m[37] = foot(x, y)
            self.assertEqual(self.tick(), (RIGHT, RIGHT))

    def test_food_first_refill_then_cross(self):
        self.assertIsNone(self.tick())
        self.c[36]["hp"] += 38
        self.assertEqual(self.tick(), (DOWN | LEFT, RIGHT))
        self.m[36] = foot(1190, 221)
        self.assertEqual(self.tick(), (A, RIGHT))
        for row in self.a["item_candidates"]:
            row["count"] += 1
        self.assertEqual(self.tick(), (RIGHT, RIGHT))
        self.bridge()
        self.assertEqual(self.tick(), (DOWN, DOWN))

    def test_keep_the_bridge_still_until_partner_can_take_a_better_coat(self):
        self.b.update(character_id=11, position_valid=True, hp_pixels=40, center_x=125, lane_y=187,
                      equipment_slot_count=1, equipment_candidates=[dict(slot=1, id="0x0277", count=1)])
        self.s["drops"].append(dict(kind="equipment", item_id="0x026F", center_x=74, lane_y=141))
        self.tick()
        self.c[36]["hp"] += 38
        self.assertIsNone(self.tick())
        self.assertIsNone(self.plan.start)
        self.assertFalse(self.plan.leave)

    def test_prioritize_departure_when_time_is_short(self):
        self.tick()
        self.c[36]["hp"] += 38
        self.tick()
        self.s["timer_hint"] = 4
        self.assertEqual(self.tick(), (RIGHT, RIGHT))
        self.assertTrue(self.plan.leave)

    def test_one_player_entry_is_not_team_arrival(self):
        self.bridge()
        self.s["phase_byte"] = 4
        for seat in (36, 37):
            self.m[seat]["mode"] = 1
            self.assertEqual(self.tick(), (0, DOWN) if seat == 36 else (DOWN, 0))
            self.m[seat]["mode"] = 2
        self.m[36]["mode"] = self.m[37]["mode"] = 1
        self.assertIsNone(self.tick())
        self.m[36] = foot(1839, 691)
        self.assertIsNone(self.tick())

    def test_first_jumper_can_leave_the_hud_before_the_other_reaches_the_seam(self):
        for first in (1, 2):
            with self.subTest(first=first):
                self.setUp()
                self.bridge()
                self.s["phase_byte"] = 4
                self.m[35 + first] = foot(1835, 361, 1)
                self.m[38 - first] = foot(1823, 216)
                first_hud = self.s["players"].pop(first)
                self.assertIsNone(self.tick())
                self.s["players"][first] = first_hud
                self.assertEqual(self.tick()[2 - first], RIGHT)
                del self.s["players"][first]
                self.m[38 - first] = foot(1838, 216)
                self.assertEqual(self.tick(), (0, DOWN) if first == 1 else (DOWN, 0))
                self.f += 2
                self.assertIsNone(self.tick())

    def test_bridge_requires_empty_boss_slots_and_matching_seam(self):
        self.bridge()
        self.c[29] = actor(41, 1)
        self.assertIsNone(self.tick())
        self.c[29]["hp"] = 0
        self.c[28]["hp"] = 1
        self.assertIsNone(self.tick())
        self.c[28]["hp"] = 0
        self.s["camera"]["x"] += 1
        self.assertIsNone(self.tick())
        self.s["camera"]["x"] -= 1
        self.assertIsNone(self.tick(busy=True))
        self.assertIsNone(self.tick((0, D)))
        self.m[36]["world_x"] = 1945
        self.m[37]["world_x"] = 1752
        self.assertEqual(self.tick(), (LEFT | DOWN, RIGHT))


if __name__ == "__main__":
    unittest.main()
