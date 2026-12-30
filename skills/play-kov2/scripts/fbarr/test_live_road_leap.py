"""Offline checks for the two observed approach directions and false positives."""
import unittest

if __package__:
    from .live_road_leap import RISING_CUT, evade_cut, evade_dive
    from .lane_escape import LaneEscape
    from .pgm import B, C, DOWN, LEFT, RIGHT, UP
else:
    from live_road_leap import RISING_CUT, evade_cut, evade_dive
    from lane_escape import LaneEscape
    from pgm import B, C, DOWN, LEFT, RIGHT, UP


class RoadLeap(unittest.TestCase):
    def setUp(self):
        self.p = dict(character_id=5, position_valid=True, hp_pixels=44,
                      lives_with_current=1, lane_y=157)
        self.rival = dict(slot=2, sprite_index=0, shape=0x49DA13)
        self.s = dict(chapter=3, phase_byte=1, section_signal=2, players={1: self.p},
                      enemies=[self.rival], sprites=[[0, 0, 0, 0, 0, 0, 0x49DA13]])
        self.c = {36: dict(role=5, form=5, hp=44), 29: dict(role=53, hp=80)}
        self.m = {36: dict(mode=2, vertical_offset=0, world_x=314, world_y=157),
                  29: dict(mode=3, vertical_offset=-18, world_x=160, world_y=151)}

    def step(self):
        return evade_cut(self.s, self.c, self.m, 1, (5, 5))

    def test_left_launch_and_clear_lane(self):
        for shape in RISING_CUT:
            self.rival["shape"] = self.s["sprites"][0][6] = shape
            self.assertEqual(self.step(), DOWN)
        self.m[36]["world_y"] = 181
        self.assertIsNone(self.step())
        self.m[36]["world_y"] = 145
        self.assertEqual(self.step(), UP)

    def test_right_launch_with_a_spare_life(self):
        self.m[36].update(world_x=341, world_y=182)
        self.m[29].update(world_x=478, world_y=177)
        self.p.update(lives_with_current=2, lane_y=182, hp_pixels=17)
        self.c[36]["hp"] = 17
        self.s["sprites"][0][5] = 1
        self.assertEqual(self.step(), DOWN)
        self.c[36]["hp"] = 33
        self.assertIsNone(self.step())
        self.c[36]["hp"] = 17
        self.s["sprites"][0][5] = 0
        self.assertIsNone(self.step())

    def test_prevent_stale_and_turned_attacks(self):
        for key, value in (("mode", 1), ("mode", 2), ("mode", 8), ("vertical_offset", 0),
                           ("world_x", 500), ("world_x", None), ("world_y", None)):
            old = self.m[29][key]
            self.m[29][key] = value
            self.assertIsNone(self.step())
            self.m[29][key] = old
        self.c[29]["hp"] = 0
        self.assertIsNone(self.step())
        self.c[29].update(hp=60, role=52)
        self.assertIsNone(self.step())

    def test_reject_unconfirmed_pose_and_health(self):
        self.c[36]["hp"] = 49
        self.assertIsNone(self.step())
        self.c[36].update(hp=11, form=33)
        self.assertIsNone(self.step())
        self.c[36]["form"] = 5
        self.m[36]["mode"] = 3
        self.assertIsNone(self.step())
        self.m[36]["mode"] = 2
        self.rival["shape"] = 0x4A1939
        self.assertIsNone(self.step())
        self.rival.update(shape=0x49DA13, sprite_index=None)
        self.assertIsNone(self.step())

    def test_no_actions_around_inventory_well_and_boss(self):
        for k in ("well", "boss", "second_boss", "transition", "prompt", "pause_combat",
                  "position_suspended", "exit_hint"):
            self.s[k] = True
            self.assertIsNone(self.step())
            self.s.pop(k)
        self.s["players"][2] = dict(open_panel=True)
        self.assertIsNone(self.step())
        self.s["players"].pop(2)
        self.s["phase_byte"] = 5
        self.assertIsNone(self.step())

    def test_seat_is_explicit(self):
        self.s["players"][4] = self.s["players"].pop(1)
        self.c[39] = self.c.pop(36)
        self.m[39] = self.m.pop(36)
        self.assertIsNone(self.step())
        self.assertEqual(evade_cut(self.s, self.c, self.m, 4, (5, 5)), DOWN)


class FleetDive(unittest.TestCase):
    def setUp(self):
        self.p = dict(character_id=11, position_valid=True, lives_with_current=1, hp_pixels=10,
                      gauge_full=1, weapon_id_hint="0x0243", panel_closed=True)
        self.foe = dict(slot=2, shape=0x508D5E)
        self.s = dict(chapter=4, phase_byte=1, players={2: self.p}, enemies=[self.foe])
        self.c = {37: dict(role=13, form=13, hp=10), 29: dict(role=63, hp=67)}
        self.m = {37: dict(mode=2, vertical_offset=0, world_x=149, world_y=205),
                  29: dict(mode=3, vertical_offset=-7, world_x=291, world_y=207)}

    def step(self):
        return evade_dive(self.s, self.c, self.m, 2)

    def test_follow_the_live_attack_then_hold_the_clear_lane(self):
        self.assertEqual(self.step(), UP)
        self.m[29].update(world_x=65, world_y=197, vertical_offset=-22)
        self.foe["shape"] = 0x509296
        self.s["phase_byte"] = 4
        self.assertEqual(self.step(), DOWN)
        self.m[37]["world_y"] = 229
        self.assertEqual(self.step(), 0)
        self.m[29]["vertical_offset"] = 0
        self.assertIsNone(self.step())

    def test_lone_scholar_on_the_second_approach_and_last_slot(self):
        self.s.update(players={1: self.p}, phase_byte=2, enemies=[], edge_attacks=[self.foe])
        self.foe["slot"] = 8
        self.c[35], self.m[35] = self.c.pop(29), self.m.pop(29)
        self.p.update(character_id=5, weapon_id_hint="0x0248", gauge_full=2)
        self.c[36], self.m[36] = self.c.pop(37), self.m.pop(37)
        self.c[36].update(role=5, form=5)
        self.assertIsNone(self.step())
        self.assertEqual(evade_dive(self.s, self.c, self.m, 1), UP)
        self.c[37] = dict(hp=8)
        self.assertIsNone(evade_dive(self.s, self.c, self.m, 1))

    def lone_scholar_at_bank(self):
        self.s.update(players={1: self.p}, phase_byte=0, sprites=[[0, 0, 0, 0, 0, 1, 0x50823C]])
        self.foe.update(shape=0x50823C, sprite_index=0)
        self.c[36], self.m[36] = self.c.pop(37), self.m.pop(37)
        self.c[36].update(role=5, form=5, hp=88)
        self.p.update(character_id=5, weapon_id_hint="0x0248", gauge_full=0)
        self.m[29]["vertical_offset"] = 0

    def test_lone_scholar_can_block_visible_water_soldier_cuts_at_full_health(self):
        self.lone_scholar_at_bank()
        for phase in (0, 1, 2):
            self.s["phase_byte"] = phase
            for pose in (0x50823C, 0x5084F2, 0x5087B2):
                self.foe["shape"] = self.s["sprites"][0][6] = pose
                self.assertEqual(evade_dive(self.s, self.c, self.m, 1), RIGHT | C)
        self.m[29]["world_x"] = 66
        self.assertIsNone(evade_dive(self.s, self.c, self.m, 1))
        self.s["sprites"][0][5] = 0
        self.assertEqual(evade_dive(self.s, self.c, self.m, 1), LEFT | C)

    def test_last_scholar_releases_then_jumps_only_a_close_ground_burst(self):
        self.lone_scholar_at_bank()
        self.s.update(phase_byte=7, section_signal=2)
        self.p.update(center_x=176, lane_y=150, sprite_index=1)
        self.c[36]["hp"] = 21
        self.m[29]["mode"] = 8
        burst = [184, 91, 144, 77, 7, 0, 0x7878D1]
        self.s["sprites"] = [burst, [0] * 7]
        self.assertEqual(evade_dive(self.s, self.c, self.m, 1), 0)
        burst[3], burst[6] = 76, 0x787B8A
        self.assertEqual(evade_dive(self.s, self.c, self.m, 1), B)
        for obj, key, value in ((self.c[36], "hp", 54), (self.s, "section_signal", 3),
                                (self.p, "gauge_full", 1), (self.p, "weapon_id_hint", "0x024C"),
                                (self.m[29], "mode", 2), (self.s["sprites"][1], 5, 1),
                                (burst, 0, 34), (burst, 1, 146), (burst, 3, 65), (burst, 4, 8)):
            old = obj[key]
            obj[key] = value
            self.assertIsNone(evade_dive(self.s, self.c, self.m, 1))
            obj[key] = old
        self.c[37] = dict(role=13, hp=12)
        self.assertIsNone(evade_dive(self.s, self.c, self.m, 1))

    def test_last_scholar_jumps_only_the_incoming_long_slash(self):
        self.lone_scholar_at_bank()
        self.s.update(phase_byte=10, section_signal=3)
        self.s["sprites"].append([0, 0, 0, 0, 0, 0, 0])
        self.p["sprite_index"] = 1
        self.c[36]["hp"] = 8
        self.assertEqual(evade_dive(self.s, self.c, self.m, 1), B)
        self.s["sprites"][0][5] = 0
        self.assertIsNone(evade_dive(self.s, self.c, self.m, 1))
        self.s["sprites"][0][5] = 1
        self.s["sprites"][1][5] = 1
        self.assertIsNone(evade_dive(self.s, self.c, self.m, 1))
        self.s["sprites"][1][5] = 0
        for obj, key, value in ((self.c[36], "hp", 11), (self.s, "section_signal", 2),
                                (self.p, "gauge_full", 1), (self.p, "weapon_id_hint", "0x024C"),
                                (self.m[29], "world_x", 192), (self.m[29], "world_y", 238),
                                (self.foe, "shape", 0x5087B2), (self.p, "lives_with_current", 2)):
            old = obj[key]
            obj[key] = value
            self.assertIsNone(evade_dive(self.s, self.c, self.m, 1))
            obj[key] = old
        self.c[30] = dict(role=35, hp=704)
        self.assertIsNone(evade_dive(self.s, self.c, self.m, 1))

    def test_inner_deck_scholar_stops_when_gan_ning_has_spawned(self):
        self.lone_scholar_at_bank()
        self.s["phase_byte"] = 10
        self.p["gauge_full"] = 2
        self.assertEqual(evade_dive(self.s, self.c, self.m, 1), RIGHT | C)
        self.m[29].update(world_y=204, world_x=358)
        self.foe["shape"] = self.s["sprites"][0][6] = 0x504783
        self.assertEqual(evade_dive(self.s, self.c, self.m, 1), DOWN)
        self.m[29].update(vertical_offset=-40, world_y=209)
        self.foe["shape"] = self.s["sprites"][0][6] = 0x508D5E
        self.assertEqual(evade_dive(self.s, self.c, self.m, 1), UP)
        self.c[35] = dict(role=35, hp=710)
        self.assertIsNone(evade_dive(self.s, self.c, self.m, 1))

    def test_bank_scholar_skips_uncertain_slashes_and_active_partner(self):
        self.lone_scholar_at_bank()
        for row, key, value in ((self.s, "phase_byte", 7), (self.p, "gauge_full", 3),
                                (self.p, "weapon_id_hint", "0x024C"), (self.c[29], "role", 60),
                                (self.foe, "shape", 0x508D5E), (self.m[29], "world_y", 240),
                                (self.m[29], "vertical_offset", -7)):
            old, row[key] = row[key], value
            self.assertIsNone(evade_dive(self.s, self.c, self.m, 1), key)
            row[key] = old
        self.c[37] = dict(hp=12)
        self.assertIsNone(evade_dive(self.s, self.c, self.m, 1))

    def test_unstocked_approach_blocks_confirmed_slash_before_recentering(self):
        self.p.update(inventory_slot_count=0, item_candidates=[], gauge_full=1)
        self.c[37]["hp"] = 38
        self.foe.update(shape=0x50823C, sprite_index=0)
        self.s.update(sprites=[[0, 0, 0, 0, 0, 1, 0x50823C]])
        self.m[29].update(vertical_offset=0)
        for phase in (1, 2, 4):
            self.s["phase_byte"] = phase
            for pose in (0x50823C, 0x5084F2, 0x5087B2):
                self.foe["shape"] = self.s["sprites"][0][6] = pose
                self.assertEqual(self.step(), RIGHT | C)
        self.p["gauge_full"] = 3
        self.assertIsNone(self.step())
        self.p.update(gauge_full=1, inventory_slot_count=1, item_candidates=[dict(slot=1, id="0x021B", count=1)])
        self.assertIsNone(self.step())
        self.p["item_candidates"] = None
        self.assertIsNone(self.step())

    def test_archer_melee_requires_an_incoming_visible_swing(self):
        self.foe.update(shape=0x4EA90E, sprite_index=0)
        self.s.update(phase_byte=7, sprites=[[0, 0, 0, 0, 0, 1, 0x4EA90E]])
        self.c[29]["role"] = 60
        self.m[29].update(vertical_offset=0)
        def guard():
            return evade_dive(self.s, self.c, self.m, 2, stranded=True)
        self.assertEqual(guard(), RIGHT | C)
        self.assertIsNone(self.step())
        self.s["sprites"][0][5] = 0
        self.assertIsNone(guard())
        self.m[29]["world_x"] = 65
        self.assertEqual(guard(), LEFT | C)
        self.m[29]["mode"] = 2
        self.assertIsNone(guard())
        self.m[29]["mode"] = 3
        self.foe["shape"] = self.s["sprites"][0][6] = 0x4EBEF1
        self.assertIsNone(guard())
        self.foe["shape"] = self.s["sprites"][0][6] = 0x4EA90E
        self.s["phase_byte"] = 10
        self.assertIsNone(guard())

    def test_grounded_attack_must_face_the_spear_on_the_ramp(self):
        self.foe.update(shape=0x50823C, sprite_index=0)
        self.s.update(phase_byte=4, sprites=[[0, 0, 0, 0, 0, 1, 0x50823C]])
        self.m[29].update(vertical_offset=0)
        self.assertEqual(self.step(), RIGHT | C)
        self.m[29]["world_x"] = 28
        self.assertIsNone(self.step())
        self.foe["shape"] = self.s["sprites"][0][6] = 0x5087B2
        self.s["sprites"][0][5] = 0
        self.assertEqual(self.step(), LEFT | C)
        self.s["phase_byte"] = 2
        self.assertIsNone(self.step())

    def test_boarding_dive_requires_a_stranded_spear_and_stops_before_gan_ning(self):
        self.s["phase_byte"] = 10
        self.m[29]["world_x"] = 149 + 261
        self.assertIsNone(self.step())
        self.assertEqual(evade_dive(self.s, self.c, self.m, 2, stranded=True), UP)
        self.c[35] = dict(role=35, form=35, hp=704)
        self.assertIsNone(evade_dive(self.s, self.c, self.m, 2, stranded=True))

    def test_inner_dive_reverses_at_a_blocked_lane_and_stops_when_clear(self):
        self.s.update(phase_byte=10, section_signal=3)
        self.p.update(inventory_slot_count=0)
        lane = LaneEscape()
        def step(f):
            return evade_dive(self.s, self.c, self.m, 2, frame=f, escape=lane)
        self.assertEqual([step(f) for f in (1, 2)], [UP, UP])
        self.foe["shape"] = 0x509296
        self.assertEqual(step(3), DOWN)
        self.m[37]["world_y"] += 32
        self.assertEqual(step(4), DOWN)
        self.m[37]["world_y"] += 2
        self.assertEqual(step(5), 0)
        self.m[37]["world_y"] = 205
        self.assertEqual(step(6), UP)
        self.assertEqual(step(7), UP)
        self.s["section_signal"] += 1
        self.assertEqual(step(8), UP)
        self.m[29]["vertical_offset"] = 0
        self.assertIsNone(step(9))

    def test_critical_spear_blocks_an_incoming_cut_after_regaining_meter(self):
        self.s.update(phase_byte=10, sprites=[[0, 0, 0, 0, 0, 1], [0, 0, 0, 0, 0, 0]])
        self.foe.update(shape=0x50823C, sprite_index=0)
        self.p.update(inventory_slot_count=0, gauge_full=3, sprite_index=1)
        self.m[29].update(vertical_offset=0)
        self.assertEqual(self.step(), RIGHT | C)
        self.s["sprites"][1][5] = 1
        self.assertIsNone(self.step())

    def test_critical_spear_requires_confirmed_resources_and_no_boss(self):
        self.s.update(phase_byte=10)
        self.p.update(inventory_slot_count=1, item_candidates=[dict(slot=1, id="0x0225", count=1)])
        self.assertEqual(self.step(), UP)
        for obj, key, value in (
            (self.p, "inventory_slot_count", 2), (self.p, "open_panel", True),
            (self.p["item_candidates"][0], "id", "0x021B"), (self.p, "gauge_full", 3),
            (self.c[37], "hp", 11), (self.s, "phase_byte", 7),
            (self.c, 28, dict(role=35, form=35, hp=704)),
        ):
            with self.subTest(key=key):
                before = obj.get(key)
                obj[key] = value
                self.assertIsNone(self.step())
                if before is None:
                    obj.pop(key)
                else:
                    obj[key] = before

    def test_loaded_spear_vaults_only_one_confirmed_rising_swordsman(self):
        self.s.update(phase_byte=10, section_signal=3, enemies=[], edge_attacks=[self.foe])
        self.p.update(gauge_full=4, inventory_slot_count=2, item_candidates=[
            dict(slot=1, id="0x021B", count=1), dict(slot=2, id="0x022A", count=3)])
        self.c[37]["hp"] = 38
        self.m[29].update(world_x=149 + 224, world_y=200, vertical_offset=-13)
        self.c[34], self.m[34] = dict(role=56, hp=6), dict(world_x=920)
        self.assertEqual(self.step(), B)
        self.s["enemies"] = [self.foe]  # duplicate edge observation
        self.assertEqual(self.step(), B)
        for obj, field, value in (
                (self.s, "phase_byte", 7), (self.p, "gauge_full", 2),
                (self.p, "inventory_slot_count", 3), (self.p, "panel_closed", False),
                (self.p["item_candidates"][0], "count", 0), (self.p["item_candidates"][1], "count", 0),
                (self.m[34], "world_x", 430), (self.m[37], "vertical_offset", -5),
                (self.m[29], "world_x", 221), (self.m[29], "vertical_offset", 0),
                (self.m[29], "world_y", 160), (self.foe, "shape", 0x509296),
                (self.c[34], "role", 35), (self.c[29], "hp", 0), (self.c[37], "hp", 41)):
            with self.subTest(field=field, value=value):
                old, obj[field] = obj[field], value
                self.assertIsNone(self.step())
                obj[field] = old

    def test_do_not_reverse_into_an_inner_deck_slash(self):
        self.foe.update(shape=0x5042E9, sprite_index=0)
        self.s.update(phase_byte=7, sprites=[[0, 0, 0, 0, 0, 1, 0x5042E9], [0, 0, 0, 0, 0, 1, 0]])
        self.m[29].update(vertical_offset=0)
        self.c[37]["hp"] = 34
        self.p.update(gauge_full=3, sprite_index=1)
        self.assertIsNone(self.step())
        self.assertEqual(evade_dive(self.s, self.c, self.m, 2, stranded=True), RIGHT | C)
        self.s["phase_byte"] = 10
        self.assertIsNone(evade_dive(self.s, self.c, self.m, 2, stranded=True))
        self.s["sprites"][1][5] = 0
        self.assertEqual(evade_dive(self.s, self.c, self.m, 2, stranded=True), RIGHT | C)
        self.c[36] = dict(role=5, form=5, hp=9)
        self.assertIsNone(evade_dive(self.s, self.c, self.m, 2, stranded=True))

    def test_keep_other_openings_and_defenses(self):
        for p, name, value in (
                (self.s, "phase_byte", 0), (self.s, "phase_byte", 7),
                (self.s, "transition", True), (self.s, "boss", {"slot": 1}),
                (self.s, "prompt", "choice"), (self.s, "pause_combat", True),
                (self.s, "players", {1: {}, 2: self.p}), (self.p, "gauge_full", 3),
                (self.p, "weapon_id_hint", "0x0242"), (self.p, "lives_with_current", 2),
                (self.p, "panel_closed", False), (self.c[37], "hp", 21),
                (self.m[37], "mode", 6), (self.m[37], "vertical_offset", -9),
                (self.c[29], "role", 52), (self.c[29], "hp", 0),
                (self.m[29], "world_x", 360), (self.m[29], "world_y", 155),
                (self.m[29], "mode", 8), (self.foe, "shape", 0x504783)):
            with self.subTest(field=name, value=value):
                old = p.get(name)
                p[name] = value
                self.assertIsNone(self.step())
                p[name] = old
