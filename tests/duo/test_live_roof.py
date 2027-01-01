"""Local controller regressions. No emulator, user game files or UI required."""
import unittest

if __package__:
    from . import live_roof as roof
    from .pgm import A, B, LEFT, RIGHT, UP
    from .test_live_duo import pair, stack
else:
    import live_roof as roof
    from pgm import A, B, LEFT, RIGHT, UP
    from test_live_duo import pair, stack


class Jumps(unittest.TestCase):
    def setUp(self):
        self.jumps = roof.GroundJumps()
        self.f = 0

    def run_samples(self, count, z=0, mode=2):
        keys = []
        for _ in range(count):
            keys.append(self.jumps.poll(self.f, {"vertical_offset": z, "mode": mode}))
            self.f += 1
        return keys

    def test_only_ground_to_air_to_ground_counts(self):
        # Mode 2 is common to both standing and jumping. Flight duration varies.
        self.assertEqual(self.run_samples(9), [0]*8 + [B])
        for n, duration in enumerate((39, 69, 48), 1):
            self.assertEqual(self.run_samples(2), [B, B])
            self.assertFalse(any(self.run_samples(duration, -9)))
            self.assertEqual(self.jumps.landed, n-1)
            self.assertEqual(self.run_samples(1), [0])
            self.assertEqual(self.jumps.landed, n)
            if n != 3:
                self.assertEqual(self.run_samples(2), [0, B])
        self.assertFalse(any(self.run_samples(55, -21, 1) + self.run_samples(55)))
        self.assertEqual(self.jumps.landed, 3)

    def test_already_airborne_and_ignored_input(self):
        self.assertFalse(any(self.run_samples(90, -188)))
        self.assertFalse(any(self.run_samples(8)))
        self.assertEqual(self.run_samples(4), [B, B, B, 0])
        self.run_samples(96)  # no vertical movement
        self.assertEqual(self.jumps.landed, 0)

    def test_missing_sample_or_hit_cannot_fake_a_landing(self):
        self.run_samples(9)
        self.run_samples(16, -26)
        self.assertFalse(any(self.run_samples(4, None) + self.run_samples(8)))
        self.assertEqual(self.run_samples(1), [B])
        self.assertFalse(any(self.run_samples(9, -4, 6) + self.run_samples(8)))
        self.assertEqual(self.run_samples(1), [B])
        self.run_samples(9, -45)
        self.f += 2
        self.assertFalse(any(self.run_samples(8)))
        self.assertEqual(self.jumps.landed, 0)


class Practice(unittest.TestCase):
    def setUp(self):
        self.ai = roof.WeaponPair()
        self.s, self.c, self.m = pair()
        self.s.update(chapter=2, chapter_signal=2, phase_byte=4, section_signal=2, boss=None)
        self.s["enemies"][0]["is_boss"] = False
        for i, (hero, role) in self.ai.roster.items():
            self.s["players"][i].update(character_id=hero, inventory_slot_count=0)
            self.c[i+35].update(role=role, form=role)
            self.m[i+35].update(world_x=1210 if i == 1 else 1244, world_y=190, vertical_offset=0)
        self.one, self.two = self.s["players"].values()

    def go(self, f):
        return self.ai.decide(f, self.s, self.c, self.m)

    def test_approach_then_independent_cover(self):
        self.assertEqual(self.go(0), (LEFT, RIGHT | A))
        self.m[36]["world_x"] = 1150
        keys = [self.go(i) for i in range(1, 10)]
        self.assertEqual([k[0] for k in keys], [0]*8 + [B])
        self.m[36]["vertical_offset"] = -33
        keys = [self.go(i) for i in range(10, 90)]
        self.assertFalse(any(a for a, b in keys))
        self.assertEqual({b for a, b in keys}, {RIGHT, RIGHT | A})
        self.m[36]["vertical_offset"] = 0
        self.assertEqual([self.go(i)[0] for i in range(90, 93)], [0, 0, B])
        self.assertEqual(self.ai.jumps.landed, 1)
        self.s["transition"] = "scene"
        self.assertEqual(self.go(93), (0, 0))

    def test_guard_by_partner_keeps_third_jump_observations(self):
        self.ai.hole = 2
        self.ai.jumps.landed, self.ai.jumps.press, self.ai.jumps.last = 2, 15, 16
        self.m[36].update(world_x=1150, mode=2, vertical_offset=-28)
        self.m[37].update(mode=2)

        def guard(f):
            return self.ai._ordinary(f, self.s, self.c, self.s["players"], [], {2: RIGHT}, self.m)

        self.assertEqual(guard(17), (0, RIGHT))
        self.assertEqual(self.ai.jumps.landed, 2)
        self.m[36]["vertical_offset"] = 0
        self.assertEqual(guard(18), (0, RIGHT))
        self.assertEqual(self.ai.jumps.landed, 3)

    def test_detect_each_dragon_mouth_and_leave_opening_animations_alone(self):
        self.ai.clear, self.ai.dragon = 1, 50
        self.s.update(phase_byte=8, enemies=[], chests=[])

        def heads(f, left, right):
            self.s["sprites"] = [(80, 50, 64, 47, 19, 0, left), (314, 50, 64, 40, 19, 0, right)]
            return self.ai._room(f, self.s, [], self.m[36], self.m[37])

        self.assertEqual(heads(67, 0x7A3AED, 0x7A5721), (A, 0))
        self.assertEqual(heads(103, 0x7A3DB5, 0x7A5721), (0, A))
        self.assertEqual(heads(139, 0x7A4171, 0x7A5929), (0, 0))
        self.assertEqual(heads(175, 0x7A4171, 0x7A5721), (0, A))
        self.assertIsNone(self.ai.dragon_open)
        self.assertEqual(heads(271, 0x7A4171, 0x7A5DA5), (0, A))
        self.assertEqual(self.ai.dragon_open, 271)

    def test_armory_approach_handles_both_sides_of_a_sprint_step(self):
        for x in (353, 365):
            self.assertEqual(self.ai._dragon_step(dict(world_x=x, world_y=161), True), 0)
        self.assertEqual(self.ai._dragon_step(dict(world_x=385, world_y=181), True), UP)
        self.assertEqual(self.ai._dragon_step(dict(world_x=385, world_y=160), True), LEFT)

    def test_blood_zhao_yun_steps_up_to_reach_the_left_dragon(self):
        duo = roof.live_duo.Controller()
        self.assertEqual(duo._dragon_step(dict(world_x=175, world_y=163), False), UP)
        self.assertEqual(duo._dragon_step(dict(world_x=175, world_y=160), False), 0)
        self.assertEqual(duo._dragon_step(dict(world_x=341, world_y=163), True), 0)
        self.assertEqual(self.ai._dragon_step(dict(world_x=147, world_y=163), False), 0)

    def test_lower_wood_and_silver_call_for_different_attacks(self):
        box = dict(style="wood", world_x=111, world_y=240)
        self.m[37].update(world_x=147, world_y=237)
        act = self.ai._remaining
        self.assertEqual(act(70, [box], self.m[36], self.m[37]), (0, LEFT))
        self.assertEqual(act(74, [box], self.m[36], self.m[37]), (0, 0))
        self.assertEqual(act(80, [box], self.m[36], self.m[37]), (0, A))
        box = dict(style="silver", world_x=394, world_y=194)
        self.m[36].update(world_x=334, world_y=195)
        self.assertEqual(act(90, [box], self.m[36], self.m[37]), (RIGHT, 0))
        self.assertEqual(act(100, [box], self.m[36], self.m[37]), (roof.DOWN, 0))
        self.assertEqual(act(104, [box], self.m[36], self.m[37]), (roof.DOWN | RIGHT, 0))
        self.assertEqual(act(108, [box], self.m[36], self.m[37]), (RIGHT | A, 0))

    def test_ground_chest_uses_visible_box_before_camera_can_advance(self):
        self.s.update(camera=dict(x=193, y=28), drops=[], sprites=[], phase_byte=5, section_signal=1)
        self.m[37].update(world_x=608, world_y=198)
        self.assertIsNone(self.ai._ground_herb(10, self.s, self.m[37]))
        self.s["sprites"] = [(420, 150, 48, 25, 8, 1, 0x779F93)]
        self.assertEqual(self.ai._ground_herb(16, self.s, self.m[37])[1], RIGHT | A)
        self.s["drops"] = [dict(item_id=roof.items.HERB, center_x=390, lane_y=160)]
        self.assertEqual(self.ai._ground_herb(18, self.s, self.m[37])[1], LEFT | UP)
        stack(self.two, roof.items.HERB)
        self.assertIsNone(self.ai._ground_herb(19, self.s, self.m[37]))

    def test_blue_book_uses_observed_lane_and_a_straggler_blocks_exit(self):
        self.ai = roof.WeaponPair("armory")
        self.ai.vault_at, self.ai.lock_at, self.ai.refilled = 1, 10, 7
        self.ai.opened, self.ai.vault_box = 266, 545
        self.s.update(phase_byte=6, camera=dict(x=0, y=28),
                      drops=[dict(item_id=roof.BOOK, center_x=251, lane_y=172)])
        stack(self.one, roof.LORE)
        self.m[37].update(world_x=244, world_y=210)

        def vault(f, targets=()):
            return self.ai._vault(f, self.s, self.m[36], self.m[37], targets)

        self.assertEqual(vault(550), (0, RIGHT | UP))
        stack(self.two, roof.BOOK)
        self.assertIsNone(vault(580, [dict(slot=3)]))
        self.assertEqual(self.ai.books, 580)
        self.s["players"] = {}
        roof.Regression("armory").observe(581, self.s, self.ai, (0, 0))

    def test_no_keys_on_bad_role_or_missing_motion(self):
        self.c[37]["form"] = 99
        self.assertEqual(self.go(0), (0, 0))
        self.c[37]["form"] = 8
        del self.m[36]
        self.assertEqual(self.go(1), (0, 0))

    def test_preposition_only_in_the_xiahou_entry_jump(self):
        self.s.update(chapter=1, chapter_signal=1, section_signal=1, phase_byte=0,
                      boss={"name": "夏侯惇", "slot": None}, enemies=[])
        self.m[28].update(mode=1, world_y=200, attack_group=0, vertical_offset=0)
        self.m[36].update(world_x=1810)
        self.m[37].update(world_x=2017)
        self.go(0)
        self.assertFalse(self.ai.dodging_entry)
        self.m[28]["vertical_offset"] = -16
        self.assertEqual(self.go(1), (UP | LEFT, UP | LEFT))
        self.m[28]["vertical_offset"] = 0
        self.m[36].update(world_x=1680, world_y=151)
        self.m[37].update(world_x=1800, world_y=152)
        self.assertEqual(self.go(2), (0, 0))
        self.s["section_signal"] = 2
        self.go(3)
        self.assertFalse(self.ai.dodging_entry)

    def test_powder_aim_stays_stable_through_diaochan_turn(self):
        fire = roof.items.Powder()
        fire.approach = True
        target = dict(point="upper", center_x=204, lane_y=160, position_valid=True, burning=False)
        self.s.update(chapter=1, section_signal=2, camera=dict(x=0, y=0),
                      boss=dict(name="夏侯惇", hp_pixels=156), fire_sites=[target],
                      sprites=[[0, 0, 0, 0, 0, 1, 0]], pause_combat=False)
        stack(self.one, roof.items.FIRE, 4)
        self.one.update(center_x=121, lane_y=153, sprite_index=0)
        self.m[36].update(world_x=123, world_y=153)
        self.m[37].update(world_x=292, world_y=175)

        def poll(f, seats):
            return fire.decide(f, self.s, seats, target, self.c, self.m)

        # Same feet, centre shifts four pixels when the facing flips.
        self.assertEqual(poll(100, self.s["players"]), {1: LEFT, 2: LEFT})
        self.s["sprites"][0][5] = 0
        self.one["center_x"] = 125
        self.assertEqual(poll(101, {1: self.one}), {1: LEFT})
        self.m[36]["world_x"] = 105
        self.one["center_x"] = 107
        self.assertEqual(poll(102, {1: self.one}), {1: roof.items.D})
        self.assertEqual(poll(103, self.s["players"]), {})

    def test_powder_approach_does_not_take_other_characters_off_combat(self):
        fire = roof.items.Powder()
        fire.approach = True
        target = dict(point="upper", center_x=204, lane_y=160, position_valid=True, burning=False)
        self.s.update(chapter=1, section_signal=2, camera=dict(x=0, y=0),
                      boss=dict(name="夏侯惇", hp_pixels=156), fire_sites=[target],
                      sprites=[[0, 0, 0, 0, 0, 1, 0]], pause_combat=False)
        stack(self.one, roof.items.FIRE, 4)
        self.one.update(character_id=5, center_x=121, lane_y=153, sprite_index=0)
        self.two.update(character_id=11)
        self.m[36]["world_x"] = 123
        self.assertEqual(fire.decide(100, self.s, self.s["players"], target, self.c, self.m), {1: RIGHT})

    def test_either_seat_can_get_stuck_on_the_left_lip_of_the_alley(self):
        self.s.update(phase_byte=0, section_signal=0, camera=dict(x=314, y=15), enemies=[], xinye_fire=True)
        self.ai.opening_seen = True
        for i in (1, 2):
            self.m[35+i].update(world_x=579, mode=2)
            self.m[38-i].update(world_x=613, mode=1)
            self.assertEqual(self.go(2*i), (RIGHT, 0) if i == 1 else (0, RIGHT))
            self.m[35+i]["world_x"] = 605
            self.assertEqual(self.go(2*i+1), (UP, 0) if i == 1 else (0, UP))

    def test_early_eagle_freezes_scroll_instead_of_chasing_a_world_coordinate(self):
        self.s.update(section_signal=1, camera=dict(x=153, y=13), enemies=[])
        self.m[36].update(world_x=567, world_y=171)
        self.s["sprites"].append([-80, 27, 80, 31, 25, 0, 0x54CE1F])
        self.assertEqual(self.go(1), (0, 0))
        self.assertIsNone(self.ai.eagle)
        self.s["sprites"][-1][0] = 133
        self.go(2)
        self.assertEqual(self.ai.eagle, 2)

    def test_eagle_reaches_mid_screen_before_section_change(self):
        self.s.update(section_signal=0, camera=dict(x=164, y=13), enemies=[])
        self.m[36].update(world_x=390, world_y=164)
        self.s["sprites"].append([10, 27, 80, 31, 25, 0, 0x54CE1F])
        self.go(1)
        self.assertIsNone(self.ai.eagle)
        self.s["sprites"][-1][0] += 2
        self.go(2)
        self.assertEqual(self.ai.eagle, 2)
        self.s["section_signal"] = 1
        self.assertEqual(self.go(30), (B, 0))

    def test_mid_screen_intercept_requires_clear_lane_and_live_bird(self):
        self.s.update(section_signal=0, camera=dict(x=164, y=13))
        self.m[36].update(world_x=390, world_y=164)
        self.s["sprites"].append([12, 27, 80, 31, 25, 0, 0x54CE1F])
        self.go(1)
        self.assertIsNone(self.ai.eagle)
        self.s["enemies"].clear()
        self.s["sprites"][-1][4] = 8
        self.go(2)
        self.assertIsNone(self.ai.eagle)
        self.s["sprites"][-1][4] = 25
        self.m[36]["vertical_offset"] = -3
        self.go(3)
        self.assertIsNone(self.ai.eagle)

    def test_eagle_shadow_does_not_trigger_and_jump_never_repeats_in_air(self):
        self.s.update(section_signal=1, enemies=[], camera=dict(x=24, y=13))
        self.m[36].update(world_x=438, world_y=160)
        self.s["sprites"].append([134, 40, 80, 49, 8, 0, 0x54CE1F])
        self.go(0)
        self.assertIsNone(self.ai.eagle)
        self.s["sprites"][-1][4] = 25
        keys = [self.go(i) for i in range(1, 30)]
        self.assertEqual(keys[-1], (B, 0))
        self.m[36]["vertical_offset"] = -15
        self.assertEqual([self.go(i)[0] for i in range(30, 41)], [0]*9 + [A, A])

    def test_only_approach_a_weapon_with_a_free_spare_slot(self):
        self.s.update(phase_byte=5, enemies=[], drops=[dict(item_id=roof.KNIFE, center_x=280, lane_y=165)])
        self.two["weapon_id_hint"] = "0x0251"
        stack(self.two, roof.items.WATER)
        self.assertEqual(self.go(0), (0, LEFT))
        self.assertFalse(self.ai.receipts)

    def test_no_receipt_for_partial_read_wrong_owner_or_floor(self):
        self.s.update(phase_byte=5, enemies=[], drops=[dict(item_id=roof.KNIFE, center_x=280, lane_y=165)])
        self.two["weapon_id_hint"] = "0x0251"
        stack(self.two, roof.DAGGER)
        stack(self.one, roof.KNIFE)
        # The wrong owner's weapon still occupies this seat's only spare slot.
        self.assertEqual(self.go(0), (0, 0))
        self.assertIsNone(self.ai.chase)
        self.assertFalse(self.ai.receipts)
        stack(self.one, roof.DAGGER)
        self.one["inventory_slot_count"] = 2
        self.go(1)
        self.assertFalse(self.ai.receipts)
        self.one["inventory_slot_count"] = 1
        self.go(2)
        self.assertEqual(self.ai.receipts, {roof.DAGGER: 2})
        self.assertIsNone(self.ai.finished)
        # Pickup is not a pass. A missing hand signal must stop before C/D/B+C.
        for f in range(3, 28):
            self.assertEqual(self.go(f), (0, 0))
        self.assertIn("换装中止", self.ai.finished)
        self.assertFalse(self.ai.equipped)

    def test_ground_choice_only_reports_knife(self):
        self.ai = roof.WeaponPair("armory")
        self.s.update(phase_byte=5, enemies=[])
        stack(self.two, roof.KNIFE)
        self.assertEqual(self.go(0), (0, 0))
        self.assertIsNone(self.ai.finished)
        self.assertEqual(self.ai.upgrade.seat, 2)

    def test_hand_is_not_a_spare_and_ground_finish_requires_a_swap(self):
        self.ai = roof.WeaponPair("armory")
        self.s.update(phase_byte=5, enemies=[])
        self.two["weapon_id_hint"] = roof.KNIFE
        self.ai.receipts[roof.KNIFE] = 0
        self.ai.equipped[2] = 140
        self.assertEqual(self.go(141), (0, 0))
        self.assertIn("已换巫刀", self.ai.finished)

    def test_does_not_exit_room_just_because_enemies_are_gone(self):
        self.s.update(phase_byte=8, enemies=[])
        self.ai.clear = 0
        self.assertEqual(self.go(57), (LEFT | UP, LEFT | UP))
        self.assertIsNone(self.ai.loot)

    def test_displaced_pair_can_reach_the_hole(self):
        self.m[36].update(world_x=1343, world_y=207)
        self.m[37].update(world_x=1179)
        self.assertEqual(self.go(0), (LEFT | UP, RIGHT | A))
        self.assertEqual(self.ai.hole, 0)

    def test_pangtong_attacks_the_left_flank_without_walking_off_screen(self):
        self.s.update(phase_byte=0, section_signal=1)
        e = self.s["enemies"][0]
        pack = [dict(e, slot=i) for i in range(1, 5)]
        self.assertEqual(self.ai._attack(0, self.s, self.two, 2, e, pack)[0], LEFT | A)
        self.assertEqual(self.ai._attack(4, self.s, self.two, 2, e, pack)[0], LEFT)
        self.two["center_x"] = 100
        self.assertEqual(self.ai._attack(8, self.s, self.two, 2, e, pack)[0], A)
        self.assertEqual(self.ai._attack(12, self.s, self.two, 2, e, pack)[0], 0)

    def test_armory_refill_precedes_dragon_inputs(self):
        self.ai = roof.WeaponPair("armory")
        self.s.update(phase_byte=6, enemies=[], chests=[], sprites=[],
                      drops=[dict(kind="seal_refill")])
        self.ai.armory_at = 9
        stack(self.one, roof.items.XIAHOU_SEAL)
        self.m[36].update(world_x=398, world_y=193)
        self.m[37].update(world_x=147, world_y=160)
        self.assertEqual(self.go(10), (A, 0))
        self.assertIsNone(self.ai.refilled)
        stack(self.one, roof.items.XIAHOU_SEAL, 2)
        self.m[36].update(world_x=359, world_y=160)
        self.assertEqual(self.go(11), (RIGHT, LEFT))
        self.assertEqual(self.ai.refilled, 11)
        first = {f: self.go(f) for f in range(12, 267)}
        self.assertEqual(first[28], (A, 0))   # Right head is on 1P's side here.
        self.assertEqual(first[100], (0, A))
        self.assertEqual(first[266], (0, 0))
        self.assertEqual([sum(k == A for k in seat) for seat in zip(*first.values())], [8, 12])
        self.assertIsNone(self.ai.opened)
        self.s["sprites"] = [(1, 1, 16, 16, 19, 0, shape) for shape in (0x7A4171, 0x7A5DA5)]
        second = {f: self.go(f) for f in range(267, 543)}
        self.assertEqual(second[267], (A, 0))
        self.assertEqual(second[303], (0, A))
        self.assertEqual(second[542], (0, 0))
        self.assertEqual([sum(k == A for k in seat) for seat in zip(*second.values())], [16, 8])
        self.assertIsNone(self.ai.books)
        self.s["sprites"].append((1, 1, 64, 32, 8, 0, 0x779E43))
        self.go(543)
        self.assertEqual(self.ai.vault_box, 543)
        self.assertIsNone(self.ai.books)
        self.one["item_candidates"].append(dict(id=roof.LORE, slot=2, count=1))
        self.one["inventory_slot_count"] = 2
        stack(self.two, roof.BOOK)
        self.assertEqual(self.go(544), (0, 0))
        self.assertEqual(self.ai.books, 544)

    def test_early_refill_then_low_box_and_closed_heads(self):
        ai = roof.WeaponPair("armory")
        self.s.update(phase_byte=6, chests=[dict(world_x=418, world_y=232, style="wood")],
                      sprites=[[0, 0, 0, 0, 0, 1, 0]], drops=[])
        stack(self.one, roof.items.XIAHOU_SEAL, 2)
        self.two.update(sprite_index=0)
        self.m[36].update(world_x=359, world_y=162)
        self.m[37].update(world_x=374, world_y=225)

        def check(f, targets=()):
            return ai._vault(f, self.s, self.m[36], self.m[37], targets)

        self.assertIsNone(check(118, self.s["enemies"]))
        self.assertEqual(check(119), (0, roof.DOWN))
        self.m[37]["world_y"] = 230
        self.assertEqual(check(120), (0, RIGHT))
        self.s["sprites"][0][5] = 0
        self.assertEqual(check(121), (0, A))
        self.assertIsNone(ai.vault_at)
        self.assertIsNone(ai.refilled)
        self.s["chests"] = []
        self.s["sprites"] = [[0, 0, 0, 0, 19, 0, 0x7A3AED]]
        self.assertIsNone(check(122))
        self.s["sprites"].append([0, 0, 0, 0, 19, 0, 0x7A5721])
        self.assertEqual(check(123), (0, UP))
        self.assertEqual((ai.vault_at, ai.refilled), (123, 123))

    def test_two_closed_heads_alone_do_not_count_a_refill(self):
        ai = roof.WeaponPair("armory")
        self.s.update(phase_byte=6, chests=[], drops=[],
                      sprites=[[0, 0, 0, 0, 19, 0, shape] for shape in (0x7A3AED, 0x7A5721)])
        stack(self.one, roof.items.XIAHOU_SEAL, 1)
        self.assertIsNone(ai._vault(100, self.s, self.m[36], self.m[37], []))
        self.assertIsNone(ai.refilled)

    def test_close_cart_first_covers_and_then_splits(self):
        self.s["sprites"] = [(448, 171, 64, 32, 6, 0, 0x7842D4),
                             (350, 152, 128, 86, 8, 0, 0x78BF9C)]
        self.m[37].update(world_x=818, world_y=209)
        for f in range(15):
            self.assertIsNone(self.ai._street_cart(f, self.s, self.m[37]))
        self.assertEqual(self.ai._street_cart(15, self.s, self.m[37]), (RIGHT, UP))
        self.m[37]["world_y"] = 179
        self.assertEqual(self.ai._street_cart(16, self.s, self.m[37]), (RIGHT | A, RIGHT | A))

    def test_cross_between_volleys_only_after_upper_barricade_breaks(self):
        ai = roof.WeaponPair("armory")
        upper = (320, 96, 128, 86, 8, 0, 0x78BF9C)
        lower = (335, 152, 128, 86, 8, 0, 0x78BF9C)
        cart = (433, 120, 144, 42, 6, 0, 0x7842D4)
        self.s.update(phase_byte=5, camera=dict(x=448, y=18), sprites=[cart, upper, lower])
        two = self.m[37]
        two.update(world_x=763, world_y=219)
        self.assertIsNone(ai._street_cart(0, self.s, two))
        self.assertEqual(ai._street_cart(45, self.s, two), (RIGHT, UP))
        # A missing camera sample is not evidence of an open lane.
        self.s["camera"] = None
        self.assertEqual(ai._street_cart(46, self.s, two), (RIGHT, UP))
        self.s.update(camera=dict(x=448, y=18), sprites=[cart, lower])
        self.assertEqual(ai._street_cart(47, self.s, two), (RIGHT, RIGHT | UP))
        two.update(world_x=827, world_y=203)
        self.assertEqual(ai._street_cart(48, self.s, two), (RIGHT, RIGHT))
        two.update(world_y=190)
        self.assertEqual(ai._street_cart(49, self.s, two), (RIGHT, RIGHT | roof.DOWN))
        two.update(world_x=962, world_y=203)
        self.assertEqual(ai._street_cart(50, self.s, two), (RIGHT | A, UP))
        two.update(world_y=179)
        self.assertEqual(ai._street_cart(51, self.s, two), (RIGHT | A, A))

    def test_lone_lower_barricade_does_not_trigger_the_crossing(self):
        ai = roof.WeaponPair("armory")
        self.s.update(phase_byte=5, camera=dict(x=458, y=36),
                      sprites=[(431, 110, 144, 42, 6, 0, 0x7842D4),
                               (325, 134, 128, 86, 8, 0, 0x78BF9C)])
        self.m[37].update(world_x=767, world_y=216)
        self.assertIsNone(ai._street_cart(0, self.s, self.m[37]))
        self.assertEqual(ai._street_cart(45, self.s, self.m[37]), (RIGHT, UP))

    def test_attack_during_weapon_selection_stops_before_input(self):
        self.ai = roof.WeaponPair("armory")
        self.s.update(phase_byte=5, enemies=[])
        stack(self.two, roof.KNIFE)
        self.two["weapon_id_hint"] = "0x0251"
        for f in range(25):
            self.go(f)
        self.m[37]["mode"] = 8
        self.assertEqual(self.go(25), (0, 0))
        self.assertIn("受到攻击", self.ai.finished)
        self.assertFalse(self.ai.equipped)

    def test_partial_goals_and_high_hp_never_pass(self):
        report = roof.Regression("roof")
        self.s.update(chapter=1, fire_sites=[dict(point=v, burning=True)
                                            for v in roof.items.FIRE_POINTS.values()])
        report.previous = (9, 176)
        report.observe(10, self.s, self.ai, (B, 0))
        result = report.result({})
        self.assertFalse(result["passed"])
        self.assertIn("令旗", result["missing"])
        self.assertIn("密室清箱", result["missing"])
        self.assertEqual(result["hp_before_fourth"], 176)
        self.assertEqual(len(result["errors"]), 2)

    def test_no_automatic_river_vote_when_the_weapon_window_has_closed(self):
        self.s.update(phase_byte=1, prompt="river_route")
        self.assertEqual(self.go(1), (0, 0))
        self.assertIn("未确认", self.ai.finished)

    def test_missed_roof_ends_without_spending_more_credits(self):
        self.s.update(chapter=3, chapter_signal=3)
        self.assertEqual(self.go(0), (0, 0))
        self.assertIn("未确认", self.ai.finished)
