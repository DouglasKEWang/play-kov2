"""Game-state tests for the single-player Chi Feng route."""
import unittest
from unittest.mock import patch

if __package__:
    from . import solo_chifeng as path
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
else:
    import solo_chifeng as path
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP


def actor(role, hp=66):
    return dict(role=role, form=role, hp=hp)


def feet(x, y, mode=2):
    return dict(world_x=x, world_y=y, mode=mode, vertical_offset=0)


def wheel(p, code, count=1):
    p.update(hud_item_id=code, hud_item_count=count, selected_slot=1, inventory_slot_count=1,
             panel_closed=True, item_candidates=[dict(slot=1, id=code, count=count)])


def lids(sizes):
    return [(x-w//2, 195-(17 if w == 48 else 23), w, 25 if w == 48 else 32,
             8, 0, 0x779F93 if w == 48 else 0x779E43)
            for x, w in zip(path.CENTERS, sizes)]


class SwordPath(unittest.TestCase):
    def setUp(self):
        self.p = dict(character_id=14, weapon_id_hint=path.FAN, lives_with_current=2,
                      position_valid=True, panel_closed=True, gauge_full=1)
        self.s = dict(players={1: self.p}, chapter_signal=4, phase_byte=2, section_signal=1,
                      camera=dict(x=620, y=0), timer_hint=23, pause_combat=False)
        self.c = {36: actor(16), 28: actor(63), 29: actor(63)}
        self.m = {36: feet(1010, 195), 28: feet(835, 196), 29: feet(890, 171)}
        self.path = path.ChiFeng()

    def key(self, f):
        result = self.path.decide(f, self.s, self.c, self.m)
        return None if result is None else result[0]

    def board(self):
        self.assertIsNone(self.key(12))
        for i in (28, 29):
            self.c[i]["hp"] = 0

    def test_left_deck_only_after_last_actual_sailor(self):
        self.c[30] = actor(63)
        self.m[30] = feet(813, 211)
        self.board()
        self.assertIsNone(self.key(13))
        self.c[30]["hp"] = 0
        self.assertEqual(self.key(14), LEFT | DOWN)
        self.assertIsNone(self.key(580))

    def test_no_unverified_weapon_and_no_teammate_or_transform(self):
        self.board()
        self.p["weapon_id_hint"] = None
        self.assertIsNone(self.key(13))
        self.p["weapon_id_hint"] = path.FAN
        self.s["players"][2] = dict(character_id=11)
        self.assertIsNone(self.key(14))
        del self.s["players"][2]
        self.c[36]["form"] = 5
        self.assertIsNone(self.key(15))
        self.c[36]["form"] = 16
        self.p["lives_with_current"] = 1
        self.assertIsNone(self.key(16))

    @patch.object(path.reactions, "face_left", return_value=True)
    def test_crouch_then_one_attack_at_ring(self, face):
        self.board()
        self.key(13)
        self.s.update(phase_byte=3, timer_hint=10)
        self.m[36] = feet(942, 170)
        self.assertIsNone(self.key(24))
        self.s["wu_ship"] = dict(ring=dict(stage="flat"))
        for f in range(25, 75):
            self.assertEqual(self.key(f), 0)
        self.assertEqual(self.key(75), DOWN | B)
        self.assertEqual(self.key(98), A)
        self.s["wu_ship"]["ring"]["stage"] = "raised"
        self.assertEqual(self.key(101), 0)
        self.s["wu_ship"] = None
        self.assertEqual(self.key(106), 0)
        self.assertEqual(self.key(128), LEFT)

    @patch.object(path.reactions, "face_left", return_value=True)
    def test_kongming_still_on_first_deck_section_checks_ring_before_timeout(self, face):
        self.p.update(character_id=5)
        self.c[36].update(role=5, form=5)
        self.board()
        self.assertEqual(self.key(13), LEFT | DOWN)
        self.s.update(phase_byte=3, section_signal=1, timer_hint=6)
        self.s["camera"]["x"] = 776
        self.m[36] = feet(1170, 165)
        self.s["wu_ship"] = dict(ring=dict(stage="flat"))
        self.assertIsNone(self.key(31))
        self.s["timer_hint"] = 5
        self.s["enemies"] = [dict(slot=1)]
        self.assertIsNone(self.key(32))
        self.s["enemies"] = []
        self.s["edge_attacks"] = [dict(slot=3)]
        self.assertIsNone(self.key(33))
        self.s["edge_attacks"] = []
        self.p["weapon_id_hint"] = None
        self.assertIsNone(self.key(34))
        self.p["weapon_id_hint"] = path.FAN
        self.s["wu_ship"] = None
        self.assertIsNone(self.key(35))
        self.s["wu_ship"] = dict(ring=dict(stage="flat"))
        self.assertTrue(self.key(36) & LEFT)
        self.c[29]["hp"] = 13
        self.assertIsNone(self.key(37))

    def test_two_layouts_and_incomplete_or_ambiguous_observations(self):
        self.s["camera"]["x"] = 0
        for sizes, order in (((48, 64, 48, 64, 48), [0, 2, 4, 1, 3]),
                             ((48, 64, 64, 48, 64), [1, 2, 4, 0, 3]),
                             ((48, 48, 64, 64, 64), [2, 3, 4, 0, 1]),
                             ((48, 48, 48, 48, 64), None), ((64, 48, 48, 48), None)):
            self.s["sprites"] = lids(sizes)
            self.assertEqual(path._order(path._boxes(self.s)), order)
        self.s["sprites"] = lids((48, 64, 48, 64, 48))
        self.s["sprites"].append(self.s["sprites"][0])
        self.assertIsNone(path._order(path._boxes(self.s)))

    @patch.object(path.reactions, "face_left", return_value=False)
    def test_lamps_need_visual_confirmation_and_grounding(self, face):
        self.board()
        self.s.update(phase_byte=5, wu_ship={"hit": [3], "visible": []})
        self.m[36] = feet(1057, 163)
        self.assertIsNone(self.key(13))
        self.s["wu_ship"]["visible"] = [{"number": 5}]
        self.assertEqual([self.key(f) for f in range(14, 21)], [0]*6 + [B])
        self.m[36]["vertical_offset"] = -23
        self.assertEqual(self.key(35), A)
        self.assertEqual(self.key(63), 0)
        self.s["wu_ship"]["hit"] = [2, 3, 5]
        self.assertIsNone(self.key(64))

    @patch.object(path.reactions, "face_left", return_value=False)
    def test_normal_fan_stops_turning_after_sixth_lamp_misses(self, face):
        self.p["character_id"] = 5
        self.c[36] = actor(5, 88)
        self.board()
        self.s.update(phase_byte=5, section_signal=2, timer_hint=8,
                      wu_ship={"hit": [3, 5], "visible": [{"number": 6}]})
        self.path.lamps.number = 6
        self.path.lamps.tried = 6
        self.m[36] = feet(1298, 165)
        self.assertEqual(self.key(14), 0)
        self.m[36] = feet(1306, 165)
        self.assertEqual([self.key(f) for f in range(15, 21)], [0]*5+[B])
        self.m[36]["vertical_offset"] = -49
        self.assertEqual(self.key(32), A)

    @patch.object(path.reactions, "face_left", return_value=False)
    def test_sixth_lamp_recovery_requires_a_visible_lamp_and_safe_footing(self, face):
        self.p["character_id"] = 5
        self.c[36] = actor(5, 88)
        self.board()
        self.s.update(phase_byte=5, section_signal=2, timer_hint=8,
                      wu_ship={"hit": [3, 5], "visible": [{"number": 5}]})
        self.path.lamps.number = 6
        self.path.lamps.tried = 6
        self.m[36] = feet(1306, 165)
        self.assertTrue(all(self.key(t) is None for t in range(14, 24)))
        self.s["wu_ship"]["visible"].append({"number": 6})
        self.c[28], self.m[28] = actor(59), feet(1205, 168)
        self.assertTrue(all(self.key(t) is None for t in range(24, 34)))

    @patch.object(path.reactions, "face_left", return_value=True)
    def test_strategist_leaves_room_after_two_turns_past_sixth_lamp(self, face):
        self.board()
        self.s.update(phase_byte=5, section_signal=2, timer_hint=8,
                      wu_ship={"hit": [3, 5], "visible": [{"number": 6}]})
        self.path.lamps.number = 6
        self.path.lamps.tried = 2
        self.m[36] = feet(1321, 160)
        self.assertEqual(self.key(50), LEFT)
        self.m[36] = feet(1313, 160)
        self.assertEqual(self.key(56), RIGHT)
        self.m[36] = feet(1321, 160)
        self.assertEqual(self.key(62), LEFT)
        self.m[36] = feet(1313, 160)
        self.assertEqual(self.key(68), LEFT)
        self.m[36] = feet(1304, 160)
        self.assertEqual(self.key(71), RIGHT)
        self.m[36] = feet(1309, 160)
        face.return_value = False
        self.assertEqual([self.key(f) for f in range(72, 79)], [0] * 6 + [B])

    @patch.object(path.reactions, "face_left", return_value=True)
    def test_strategist_does_not_back_into_an_approaching_soldier(self, face):
        self.board()
        self.s.update(phase_byte=5, section_signal=2,
                      wu_ship={"hit": [3, 5], "visible": [{"number": 6}]})
        self.path.lamps.number = 6
        self.path.lamps.tried = 2
        self.c[30], self.m[30] = actor(56), feet(1010, 175)
        for t, x in enumerate([1321, 1313, 1321, 1313], 50):
            self.m[36] = feet(x, 160)
            self.assertEqual(self.key(t), LEFT if x > 1316 else RIGHT)

    def test_only_one_water_when_empty_and_never_before_fifth_lamp(self):
        self.board()
        self.s.update(phase_byte=5, wu_ship={"hit": [3, 5]})
        self.p["gauge_full"] = 0
        wheel(self.p, path.items.WATER, 2)
        self.assertEqual(self.key(14), D)
        self.assertNotEqual(self.key(15), D)
        self.s["wu_ship"]["hit"] = [3]
        self.path = path.ChiFeng()
        self.assertNotEqual(self.key(16), D)

    def test_chest_sword_cannot_consume_a_second_weapon_slot(self):
        self.board()
        self.s.update(phase_byte=18, drops=[dict(kind="weapon", item_id=path.SWORD,
                                                center_x=245, lane_y=180)])
        self.p.update(center_x=180, lane_y=180)
        for code in ("0x0248", "0x024D", "0x0255"):
            self.path = path.ChiFeng()
            self.path.treasure.lids = []
            wheel(self.p, code)
            self.assertEqual(self.key(20), 0)
            self.assertTrue(self.path.treasure.leave)
            self.assertIsNone(self.path.treasure.found)
        self.path = path.ChiFeng()
        self.path.treasure.lids = []
        wheel(self.p, path.items.WATER)
        self.assertEqual(self.key(20), RIGHT)

    def test_long_sword_replacement_must_follow_the_actual_previous_hand(self):
        self.board()
        self.s["phase_byte"] = 18
        self.p["weapon_id_hint"] = "0x0248"
        self.path.treasure.lids = []
        wheel(self.p, path.SWORD)
        self.assertEqual(self.key(20), 0)
        self.assertEqual(self.key(24), D)
        self.p["weapon_id_hint"] = path.SWORD
        wheel(self.p, "0x0248")
        self.assertEqual(self.key(69), B | C)
        wheel(self.p, path.FAN)
        self.assertEqual(self.key(70), 0)

    def test_only_confirmed_sword_and_single_selected_fire_fan_can_drop(self):
        self.board()
        self.s["phase_byte"] = 18
        room = self.path.treasure
        room.lids = []
        wheel(self.p, path.SWORD)
        self.assertEqual(self.key(20), 0)
        self.assertEqual(self.key(24), D)
        self.assertEqual(self.key(40), 0)
        self.p["weapon_id_hint"] = path.SWORD
        wheel(self.p, path.FAN)
        self.assertEqual(self.key(69), B | C)
        wheel(self.p, path.items.WATER)
        self.assertEqual(self.key(70), 0)
        self.assertEqual(self.key(111), 0)
        self.assertEqual(self.key(112), UP | LEFT)

    def test_discard_guard_handles_a_switched_slot_and_bad_weapon_reads(self):
        self.board()
        self.s["phase_byte"] = 18
        for held, slot, n in ((None, path.FAN, 1), (path.FAN, path.SWORD, 1),
                              (path.SWORD, path.items.WATER, 1), (path.SWORD, path.FAN, 2)):
            self.path = path.ChiFeng()
            room = self.path.treasure
            room.lids, room.used = [], 10
            self.p["weapon_id_hint"] = held
            wheel(self.p, slot, n)
            self.assertEqual(self.key(55), 0)
            self.assertIsNone(room.drop)

    def test_fire_first_then_wait_for_three_tigers_before_flood(self):
        self.s["phase_byte"] = 18
        self.c[30] = actor(68)
        self.m[30] = feet(300, 181)
        self.m[36] = feet(90, 190)
        self.m[28] = feet(180, 186)
        self.m[29] = feet(290, 192)
        self.assertEqual(self.key(100), UP)
        self.m[36]["world_y"] = 165
        self.assertEqual(self.key(117), 0)
        self.assertEqual(self.key(124), LEFT)
        self.assertEqual(self.key(136), B | RIGHT)
        for i in (28, 29, 30):
            self.c[i]["hp"] = 0
        self.p["gauge_full"] = 0
        wheel(self.p, path.items.WATER)
        self.assertEqual(self.key(304), D)
        self.p["gauge_full"] = 5
        for i in (28, 29, 30):
            self.c[i] = actor(69)
            self.m[i] = feet(30-(i-28)*12, 186, 1)
        self.assertEqual(self.key(382), 0)
        self.m[30]["world_x"] = 8
        self.assertEqual(self.key(383), DOWN)
        self.assertEqual(self.key(389), RIGHT | B)


if __name__ == "__main__":
    unittest.main()
