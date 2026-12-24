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

    def test_no_receipt_for_partial_read_wrong_owner_or_floor(self):
        self.s.update(phase_byte=5, enemies=[], drops=[dict(item_id=roof.KNIFE, center_x=280, lane_y=165)])
        stack(self.two, roof.DAGGER)
        stack(self.one, roof.KNIFE)
        self.assertEqual(self.go(0), (0, LEFT))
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

    def test_close_cart_first_covers_and_then_splits(self):
        self.s["sprites"] = [(448, 171, 64, 32, 6, 0, 0x7842D4),
                             (350, 152, 128, 86, 8, 0, 0x78BF9C)]
        self.m[37].update(world_x=818, world_y=209)
        for f in range(15):
            self.assertIsNone(self.ai._street_cart(f, self.s, self.m[37]))
        self.assertEqual(self.ai._street_cart(15, self.s, self.m[37]), (RIGHT, UP))
        self.m[37]["world_y"] = 179
        self.assertEqual(self.ai._street_cart(16, self.s, self.m[37]), (RIGHT | A, RIGHT | A))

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
