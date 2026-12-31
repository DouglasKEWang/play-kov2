"""Upper barrier, lateral fire and three attacking lancers in the mountain village."""
import unittest

if __package__:
    from .live_mountain_gate import MountainGate
    from .pgm import A, D, DOWN, LEFT, RIGHT, UP
else:
    from live_mountain_gate import MountainGate
    from pgm import A, D, DOWN, LEFT, RIGHT, UP


def foot(x, y, mode=2):
    return dict(world_x=x, world_y=y, mode=mode, vertical_offset=0)


class GateTest(unittest.TestCase):
    def setUp(self):
        self.plan = MountainGate()
        self.f = 400
        one = dict(lives_with_current=1, weapon_id_hint="0x024C", panel_closed=True)
        self.two = dict(one, weapon_id_hint="0x0243", inventory_slot_count=1, selected_slot=1,
                        hud_item_id="0x0218", hud_item_count=2,
                        item_candidates=[dict(id="0x0218", slot=1, count=2)])
        self.s = dict(chapter=6, chapter_signal=6, phase_byte=0, section_signal=0,
                      players={1: one, 2: self.two}, pause_combat=False, camera=dict(x=128, y=20),
                      sprites=[(355, 99, 128, 86, 8, 0, 0x78BF9C),
                               (404, 141, 128, 86, 8, 0, 0x78BF9C)])
        self.c = {36: dict(role=5, form=5, hp=10), 37: dict(role=13, form=13, hp=40),
                  34: dict(role=56, form=56, hp=25)}
        self.m = {36: foot(482, 177, 3), 37: foot(345, 197, 3)}

    def tick(self, keys=(0, 0), **kw):
        self.f += 1
        reply = self.plan.poll(self.f, self.s, self.c, self.m, keys, **kw)
        if reply:
            return reply[1]

    def sword_front(self):
        one = self.s["players"][1]
        one.update(weapon_id_hint="0x0262", gauge_full=0, inventory_slot_count=1, selected_slot=1,
                   hud_item_id="0x0223", hud_item_count=1,
                   item_candidates=[dict(id="0x0223", slot=1, count=1)])
        self.two.update(gauge_full=0, hud_item_id="0x022D", hud_item_count=3,
                        item_candidates=[dict(id="0x022D", slot=1, count=3)])
        self.m.update({36: foot(482, 180), 37: foot(495, 204)})
        for i, x, y in ((28, 65508, 211), (29, 579, 191), (30, 581, 210)):
            self.c[i] = dict(role=53, form=53, hp=80)
            self.m[i] = foot(x, y, 1)

    def test_sword_pass_uses_water_troops_once_then_the_selected_lotus(self):
        self.sword_front()
        self.assertIsNone(self.tick(busy=True))
        self.assertEqual(self.tick(), (D, LEFT | UP))
        self.assertEqual(self.tick(), (LEFT, LEFT | UP))
        self.m[36] = foot(430, 180)
        self.m[37] = foot(450, 191)
        self.assertEqual(self.tick(), (0, 0))
        for k in (28, 29, 30):
            self.c.pop(k)
        self.assertIsNone(self.tick())
        self.m.update({36: foot(1451, 186), 37: foot(1503, 199)})
        for i in range(28, 34):
            role = 47 if i == 28 else 48
            self.c[i] = dict(role=role, form=role, hp=75)
            self.m[i] = foot(1614 if i == 28 else 1540, 195, 1)
            if i < 33:
                self.assertIsNone(self.tick())
        self.assertEqual(self.tick(), (0, D))
        self.assertEqual(self.tick((RIGHT, A)), (0, A))
        self.f += 30
        self.assertIsNone(self.tick())

    def test_sword_pass_does_not_replace_a_throw_or_use_a_different_stack(self):
        self.sword_front()
        self.assertIsNone(self.tick((D, 0)))
        self.s["players"][1]["hud_item_id"] = "0x022D"
        self.assertIsNone(self.tick())
        self.s["players"][1]["hud_item_id"] = "0x0223"
        self.assertIsNone(self.tick(busy=True))
        self.two["gauge_full"] = 2
        self.assertIsNone(self.tick())
        self.two["gauge_full"] = 0
        self.s["sprites"].pop()
        self.assertIsNone(self.tick())

    def flank(self):
        self.tick()
        self.m.update({36: foot(538, 182), 37: foot(477, 168)})
        self.s["sprites"].pop(0)
        for i, x, y in ((28, 65500, 214), (29, 465, 190), (30, 468, 213)):
            self.c[i] = dict(role=53, form=53, hp=80)
            self.m[i] = foot(x, y, 1)
        self.tick()

    def early_wave(self, count=1):
        self.m[36] = foot(427, 177)
        self.m[37] = foot(280, 200)
        for i in range(28, 28 + count):
            self.c[i] = dict(role=53, form=53, hp=80)
            self.m[i] = foot(210 + (i-28)*115, 190, 1)

    def test_early_wave_is_recognised_before_upper_gate_is_in_striking_distance(self):
        self.early_wave()
        self.assertEqual(self.tick(), (DOWN, UP))
        self.assertFalse(self.plan.early.scroll)
        self.early_wave(3)
        self.assertEqual(self.tick(), (DOWN, D))
        self.assertNotEqual(self.tick()[1], D)
        self.two["item_candidates"][0]["count"] = self.two["hud_item_count"] = 1
        self.tick()
        self.assertTrue(self.plan.early.used)
        for i in range(28, 31):
            self.c[i]["hp"] = 0
        self.assertEqual(self.tick(), (RIGHT, RIGHT | UP))
        self.s["sprites"].pop(0)
        self.assertEqual(self.tick(), (RIGHT, RIGHT | UP))
        self.c[31] = dict(role=50, form=50, hp=69)
        self.m[31] = foot(655, 200, 0)
        self.assertEqual(self.tick(), (RIGHT, RIGHT | UP))
        self.m[31]["mode"] = 2
        self.assertIsNone(self.tick())
        self.assertTrue(self.plan.done)

    def test_early_wave_cannot_spend_twice_when_stock_stays_unchanged(self):
        self.early_wave(3)
        replies = [self.tick() for _ in range(45)]
        self.assertEqual(sum(bool(r and r[1] & D) for r in replies), 1)
        self.assertFalse(self.plan.early.used)
        self.assertTrue(self.plan.done)

    def test_early_wave_ignores_similar_poses_and_other_owners(self):
        self.early_wave()
        self.assertIsNone(self.tick(busy=True))
        self.assertIsNone(self.tick((D, 0)))
        for obj, key, value in ((self.c[28], "form", 47), (self.m[28], "mode", 2),
                                (self.m[36], "world_x", 480), (self.m[37], "world_x", 380),
                                (self.m[37], "vertical_offset", -20)):
            old = obj[key]
            obj[key] = value
            self.assertIsNone(self.tick())
            obj[key] = old
        self.assertIsNone(self.plan.early.start)

    def test_early_wave_hands_back_on_discontinuity_or_another_live_seat(self):
        for why in ("gap", "seat", "hit", "boss"):
            self.setUp()
            self.early_wave()
            self.tick()
            self.early_wave(3)
            if why == "gap":
                self.f += 1
            if why == "hit":
                self.m[36]["mode"] = 8
            if why == "seat":
                self.c[38] = dict(role=2, form=2, hp=100)
            if why == "boss":
                self.s["boss"] = dict(name="孟优")
            self.assertIsNone(self.tick())
            self.assertTrue(self.plan.done)

    def test_wait_for_clear_and_break_upper_gate_together(self):
        self.c[29] = dict(role=60, hp=4)
        self.assertIsNone(self.tick())
        self.c[29]["hp"] = 0
        inputs = [self.tick() for _ in range(9)]
        self.assertEqual([k[0] for k in inputs], [DOWN] * 3 + [RIGHT | DOWN] * 3 + [RIGHT | A] * 3)
        self.assertTrue(all(k[1] == RIGHT | UP for k in inputs))
        self.s["sprites"].pop(0)
        self.assertEqual(self.tick((RIGHT, 0)), (RIGHT, RIGHT | UP))
        self.s["sprites"].clear()
        self.assertIsNone(self.tick())

    def test_no_false_gate(self):
        for k, value in (("chapter_signal", 7), ("phase_byte", 1), ("section_signal", 1),
                         ("boss", {"name": "孟优"}), ("pause_combat", True),
                         ("camera", {}), ("sprites", self.s["sprites"][:1])):
            before = self.s.get(k)
            self.s[k] = value
            self.assertIsNone(self.tick())
            self.s[k] = before
        self.m[36]["world_y"] = 242
        self.assertIsNone(self.tick())
        self.m[36]["world_y"] = 177
        self.s["sprites"][0] = (355, 99, 128, 86, 8, 0, 0x78BF9B)
        self.assertIsNone(self.tick())

    def test_only_matching_pair(self):
        self.assertIsNone(self.tick((D, 0)))
        self.assertIsNone(self.tick(busy=True))
        self.c[36]["hp"] = 70
        self.assertIsNone(self.tick())
        self.c[36]["hp"] = 0
        self.assertIsNone(self.tick())
        self.c[36]["hp"] = 10
        self.two["lives_with_current"] = 2
        self.assertIsNone(self.tick())
        self.two["lives_with_current"] = 1
        self.two["weapon_id_hint"] = "0x024C"
        self.assertIsNone(self.tick())
        self.two["weapon_id_hint"] = "0x0243"
        self.c[38] = dict(role=2, form=2, hp=100)
        self.assertIsNone(self.tick())

    def ice(self):
        self.s["players"][1]["weapon_id_hint"] = "0x024D"
        self.s["camera"]["x"] = 0
        self.m[36], self.m[37] = foot(45, 192), foot(188, 202)
        self.two["gauge_full"] = 2

    def ambush(self):
        self.ice()
        self.s.update(section_signal=7, sprites=[])
        self.c[36]["hp"], self.c[37]["hp"] = 50, 60
        self.m[36], self.m[37] = foot(186, 184), foot(213, 185)
        for slot, role, x, y in ((28, 58, 102, 121), (29, 58, 458, 121), (30, 60, 116, 210)):
            self.c[slot] = dict(role=role, form=role, hp=55)
            self.m[slot] = foot(x, y, 1)
        self.m[30]["vertical_offset"] = -91

    def test_low_meter_spear_covers_the_landing_archer_with_a_selected_lotus(self):
        self.ambush()
        self.s["players"][1]["lives_with_current"] = 2
        self.two.update(hud_item_id="0x022D", hud_item_count=4, gauge_full=0,
                        item_candidates=[dict(id="0x022D", slot=1, count=4)])
        for _ in range(9):
            self.tick()
        self.m[30].update(world_x=176, vertical_offset=-36)
        self.assertIsNone(self.tick((0, A)))
        self.two["gauge_full"] = 1
        self.assertIsNone(self.tick())
        self.two.update(hud_item_count=3, gauge_full=0)
        self.assertIsNone(self.tick())
        self.two["hud_item_count"] = 4
        self.assertEqual(self.tick((LEFT, 0)), (LEFT, D))
        self.assertIsNone(self.tick())

    def lotus_wave(self):
        self.ice()
        self.s.update(camera=dict(x=735, y=33), sprites=[])
        self.s["players"][1].update(gauge_full=0, lives_with_current=2, inventory_slot_count=1,
                selected_slot=1, hud_item_id="0x022D", hud_item_count=3,
                item_candidates=[dict(id="0x022D", slot=1, count=3)])
        self.two["gauge_full"] = 1
        self.m[36], self.m[37] = foot(1148, 190), foot(1149, 215)
        self.assertIsNone(self.tick())
        self.s["camera"]["x"] = 1066
        self.m[36], self.m[37] = foot(1476, 190), foot(1481, 215)
        for k in range(28, 34):
            role = 47 if k == 28 else 48
            self.c[k] = dict(role=role, form=role, hp=75)
            self.m[k] = foot(1686 if k == 28 else 1581, 195, 1)

    def test_lotus_only_after_the_leader_and_rank_arrive(self):
        self.lotus_wave()
        self.m[28]["world_x"] = 1690
        self.assertIsNone(self.tick())
        self.m[28]["world_x"] = 1686
        self.m[31]["mode"] = 2
        self.assertIsNone(self.tick())
        self.m[31]["mode"] = 1
        self.assertEqual(self.tick(), (D, DOWN))
        one = self.s["players"][1]
        one["hud_item_count"] = one["item_candidates"][0]["count"] = 2
        self.assertEqual(self.tick(), (0, DOWN))
        self.assertTrue(self.plan.line_throw.done)
        self.assertIsNone(self.tick(busy=True))
        self.assertIsNone(self.tick())

    def test_lotus_respects_a_changed_wheel_and_last_life_and_stops_after_a_failed_throw(self):
        self.lotus_wave()
        one = self.s["players"][1]
        one["hud_item_id"] = "0x0226"
        self.assertIsNone(self.tick())
        one["hud_item_id"] = "0x022D"
        one["lives_with_current"] = 1
        self.assertIsNone(self.tick())
        self.setUp()
        self.lotus_wave()
        sequence = [self.tick() for _ in range(40)]
        self.assertEqual(sum(bool(r and r[0] & D) for r in sequence), 1)
        self.assertIsNone(sequence[-1])

    def test_high_archer_approach_keeps_left_facing_and_partner_input(self):
        self.ambush()
        outputs = [self.tick((RIGHT, UP)) for _ in range(9)]
        self.assertEqual([p[0] for p in outputs], [DOWN]*3 + [LEFT | DOWN]*3 + [LEFT | A]*3)
        self.assertTrue(all(p[1] == UP for p in outputs))
        self.assertIsNone(self.tick())
        self.assertIsNone(self.plan.ice.scroll)

    def test_ground_archer_or_other_battle_does_not_trigger(self):
        self.ambush()
        for target, prop, value in ((self.m[30], "vertical_offset", 0), (self.m[30], "world_x", 203),
                                    (self.m[28], "mode", 3), (self.c[29], "form", 51),
                                    (self.s["camera"], "x", 119), (self.two, "weapon_id_hint", "0x0244"),
                                    (self.s, "phase_byte", 4), (self.s, "pause_combat", True)):
            with self.subTest(prop=prop, value=value):
                old, target[prop] = target[prop], value
                self.assertIsNone(self.tick())
                target[prop] = old
        self.assertIsNone(self.tick((D, 0)))
        self.assertIsNone(self.tick(busy=True))
        self.assertEqual(self.tick(), (DOWN, 0))
        self.assertIsNone(self.tick(busy=True))
        self.assertIsNone(self.tick())

    def test_after_leap_hold_above_fire_then_share_militia_and_spear_formation(self):
        self.ambush()
        for _ in range(9):
            self.tick()
        self.s.update(section_signal=0, camera=dict(x=75, y=18))
        for slot in (28, 29, 30):
            self.c[slot]["hp"] = 0
        self.m[36], self.m[37] = foot(396, 173), foot(345, 187)
        self.assertEqual(self.tick(), (0, UP | RIGHT))
        self.assertIsNone(self.plan.ice.scroll.sent)
        for slot, x in enumerate((18, 561, 578), 28):
            self.c[slot] = dict(role=53, form=53, hp=80)
            self.m[slot] = foot(x, 196, 1)
        self.assertEqual(self.tick((LEFT, 0)), (LEFT, D))
        self.two["item_candidates"][0]["count"] = self.two["hud_item_count"] = 1
        self.tick()
        self.assertTrue(self.plan.ice.used)
        self.m[36], self.m[37] = foot(1504, 187), foot(1496, 215)
        for slot, (role, x) in enumerate(((47, 1650), (48, 1550), (48, 1560), (48, 1580)), 28):
            self.c[slot] = dict(role=role, form=role, hp=75)
            self.m[slot] = foot(x, 195, 1)
        self.two["gauge_full"] = 1
        self.assertIsNone(self.tick())
        self.two["gauge_full"] = 3
        self.assertEqual(self.tick(), (DOWN, UP))
        self.assertEqual(self.plan.targets, (1, 2, 3, 4))

    def test_ice_separates_preselection_from_a_confirmed_pincer(self):
        self.ice()
        self.assertIsNone(self.tick())
        for k, x in enumerate((65528, 565, 575), 28):
            self.c[k] = dict(role=53, form=53, hp=80)
            self.m[k] = foot(x, 196, 1)
        self.assertIsNone(self.tick())
        self.m[28]["world_x"] = 2
        self.assertEqual(self.tick((LEFT, RIGHT)), (LEFT, D))
        self.assertEqual(self.tick(), (0, 0))
        self.two["item_candidates"][0]["count"] = self.two["hud_item_count"] = 1
        self.assertEqual(self.tick(), (0, 0))
        self.assertTrue(self.plan.ice.used)
        self.assertIsNone(self.tick())
        self.s["camera"]["x"] = 128
        for k in (28, 29, 30):
            self.c[k]["hp"] = 0
        self.m[36], self.m[37] = foot(428, 180), foot(449, 196)
        self.assertEqual(self.tick(), (DOWN, DOWN))
        self.s["sprites"] = []
        self.m[36]["world_y"] = 176
        self.assertEqual(self.tick(), (RIGHT, RIGHT | UP))
        self.f += 2
        self.assertIsNone(self.tick())

    def test_ice_keeps_last_militia_and_never_fires_a_preselected_book(self):
        self.ice()
        self.two["item_candidates"][0]["count"] = self.two["hud_item_count"] = 1
        self.assertIsNone(self.tick())
        self.assertIsNone(self.plan.ice.scroll)
        self.two["item_candidates"][0]["count"] = self.two["hud_item_count"] = 2
        self.two.update(hud_item_id="0x0225", selected_slot=2, hud_item_count=1, inventory_slot_count=2)
        self.two["item_candidates"].append(dict(id="0x0225", slot=2, count=1))
        self.assertFalse(self.tick()[1] & D)
        self.assertIsNone(self.tick(busy=True))
        self.assertIsNone(self.tick())

    def test_mountain_spear_waits_for_leader_and_keeps_one_bar(self):
        self.ice()
        self.m[36], self.m[37] = foot(1501, 189), foot(1285, 205)
        for k, (r, x) in enumerate(((47, 1663), (48, 1557), (48, 1560), (48, 1605)), 28):
            self.c[k] = dict(role=r, form=r, hp=75)
            self.m[k] = foot(x, 195, 1)
        self.assertIsNone(self.tick())
        self.m[28]["world_x"] = 1659
        self.two["gauge_full"] = 1
        self.assertIsNone(self.tick())
        self.two["gauge_full"] = 2
        self.assertEqual(self.tick(), (DOWN, UP))
        self.assertEqual(self.plan.targets, (1, 2, 3, 4))
        self.assertEqual(self.tick(), (DOWN, UP))
        self.m[37]["mode"] = 8
        self.assertIsNone(self.tick())
        self.m[37]["mode"] = 2
        self.assertIsNone(self.tick())

    def test_lancers_confirmed_and_one_scroll_debited(self):
        self.flank()
        self.assertIsNone(self.tick())
        self.m[28]["world_x"] = 127
        self.assertIsNone(self.tick())
        self.m[28]["world_x"] = 128
        self.assertEqual(self.tick(), (0, D))
        self.assertEqual(self.tick(), (0, 0))
        self.two["item_candidates"][0]["count"] = self.two["hud_item_count"] = 1
        self.assertEqual(self.tick(), (0, 0))
        self.assertTrue(self.plan.done)
        self.assertIsNone(self.tick())

    def healed(self):
        self.c[36]["hp"] = 50
        self.two.update(equipment_slot_count=1, equipment_candidates=[dict(slot=1, count=1, id="0x026D")])

    def test_healed_fan_and_qin_armor_need_a_confirmed_scroll(self):
        self.c[36]["hp"] = 50
        self.assertIsNone(self.tick())
        self.healed()
        self.flank()
        self.m[28]["world_x"] = 128
        self.assertEqual(self.tick(), (0, D))
        self.two["item_candidates"][0]["count"] = self.two["hud_item_count"] = 1
        self.assertEqual(self.tick(), (0, 0))
        self.m[37]["world_y"] = 204
        self.assertEqual(self.tick((A, RIGHT)), (A, LEFT | UP))
        self.assertIsNone(self.tick((A, D)))
        self.assertIsNone(self.tick(busy=True))
        for i in (28, 29, 30):
            self.c[i]["hp"] = 0
        self.assertEqual(self.tick((A, LEFT)), (A, RIGHT | UP))
        self.m[37]["world_y"] = 165
        self.assertEqual(self.tick(), (0, RIGHT))

    def test_no_lane_override_if_scroll_failed_or_shows_another_coat(self):
        self.healed()
        self.two["equipment_candidates"][0]["id"] = "0x0277"
        self.assertIsNone(self.tick())
        self.healed()
        self.flank()
        self.m[28]["world_x"] = 128
        self.assertEqual(self.tick(), (0, D))
        for _ in range(38):
            self.tick()
        self.assertTrue(self.plan.done)
        self.assertIsNone(self.tick())

    def test_wait_for_the_complete_spear_wave_and_keep_the_fan_in_control(self):
        self.healed()
        self.flank()
        self.m[28]["world_x"] = 128
        self.tick()
        self.two["item_candidates"][0]["count"] = self.two["hud_item_count"] = 1
        self.tick()
        self.c[28] = dict(role=47, form=47, hp=60)
        self.m[28] = foot(670, 217)
        self.m[37] = foot(500, 211)
        for i in (29, 30, 31, 32):
            self.c[i] = dict(role=48, form=48, hp=50)
            self.m[i] = foot(600, 215, 1)
        self.c[32]["hp"] = 0
        self.assertIsNone(self.tick())
        self.c[32]["hp"] = 50
        self.assertEqual(self.tick((A, RIGHT)), (A, UP))
        self.m[37]["world_y"] = 187
        self.assertEqual(self.tick((A, RIGHT)), (A, 0))
        self.f += 110
        self.assertIsNone(self.tick())

    def test_flank_does_not_spend_a_different_item_or_during_airtime(self):
        self.flank()
        self.m[28]["world_x"] = 128
        self.two["hud_item_id"] = "0x0225"
        self.assertIsNone(self.tick())
        self.two["hud_item_id"] = "0x0218"
        self.two["hud_item_count"] = 1
        self.assertIsNone(self.tick())
        self.two["hud_item_count"] = 2
        self.m[37]["vertical_offset"] = -2
        self.assertIsNone(self.tick())
        self.m[37]["vertical_offset"] = 0
        self.m[29]["world_y"] = 252
        self.assertIsNone(self.tick())
        self.m[29]["world_y"] = 190
        self.c[30]["hp"] = 0
        self.assertIsNone(self.tick())

    def test_gap_or_external_input_cancels(self):
        for change in ("gap", "busy", "other", "damage"):
            with self.subTest(change=change):
                self.setUp()
                self.flank()
                self.m[28]["world_x"] = 128
                if change == "gap":
                    self.f += 2
                elif change == "damage":
                    self.m[36]["mode"] = 8
                self.assertIsNone(self.tick((0, D if change == "other" else 0), busy=change == "busy"))
                self.assertTrue(self.plan.done)


if __name__ == "__main__":
    unittest.main()
