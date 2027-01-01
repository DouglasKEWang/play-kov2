"""A live jump and a confirmed knockback are separate commitments."""
import unittest
from types import SimpleNamespace

if __package__:
    from .live_casts import attempts
    from .live_sword_stern import SwordStern
    from .test_live_duo_weapons import at_stern
    from .pgm import A, B, RIGHT, DOWN, UP
else:
    from live_casts import attempts
    from live_sword_stern import SwordStern
    from test_live_duo_weapons import at_stern
    from pgm import A, B, RIGHT, DOWN, UP


def high():
    s, c, m = at_stern()
    s["players"][2].update(lives_with_current=2)
    c[37].update(hp=11)
    m[36].update(world_x=653, world_y=222)
    m[37].update(world_x=651, world_y=223)
    m[28].update(mode=3, world_x=923, world_y=221)
    return s, c, m


def level():
    s, c, m = at_stern()
    c[36]["hp"], c[37]["hp"] = 74, 66
    m[36].update(world_x=703, world_y=206)
    m[37].update(world_x=676, world_y=215)
    m[28].update(mode=3, world_x=912, world_y=210)
    s["players"][1]["gauge_full"], s["players"][2]["gauge_full"] = 4, 3
    return s, c, m


def walk_in():
    s, c, m = at_stern()
    c[36]["hp"], c[37]["hp"] = 11, 14
    m[28].update(world_x=835, world_y=152)
    m[36].update(world_x=703, world_y=202)
    m[37].update(world_x=694, world_y=207)
    return s, c, m


class UpperWalk(unittest.TestCase):
    def test_release_four_frames_then_recheck_before_launching(self):
        s, c, m = walk_in()
        ctrl = SwordStern()
        for f in range(4):
            self.assertEqual(ctrl.poll(f, s, c, m)[0], (0, 0))
        m[28]["world_x"] -= 8
        m[36]["world_y"] -= 4
        self.assertEqual(ctrl.poll(4, s, c, m)[0], (UP, UP))
        self.assertEqual(ctrl.cast, 4)
        self.assertTrue(ctrl.walking)
        ctrl = SwordStern()
        ctrl.poll(1, s, c, m)
        m[28]["mode"] = 3
        for f in range(2, 6):
            result = ctrl.poll(f, s, c, m)
        self.assertIsNone(result)
        self.assertIsNone(ctrl.cast)

    def test_does_not_override_other_openings_or_a_close_guard(self):
        s, c, m = walk_in()
        for row, key, value in ((s["players"][2], "lives_with_current", 2),
                                (s["players"][2], "gauge_full", 1),
                                (s["players"][1], "weapon_id_hint", "0x024C"),
                                (c[36], "hp", 74), (m[28], "world_y", 202),
                                (m[28], "mode", 3), (m[28], "vertical_offset", -40)):
            with self.subTest(key=key, value=value):
                old = row[key]
                row[key] = value
                self.assertIsNone(SwordStern().poll(1, s, c, m))
                row[key] = old
        s["edge_attacks"] = [dict(slot=2)]
        c[29] = dict(role=63, hp=75)
        m[29] = dict(m[28], world_x=800)
        self.assertIsNone(SwordStern().poll(1, s, c, m))
        m[29]["world_x"] = 980
        self.assertEqual(SwordStern().poll(1, s, c, m)[0], (0, 0))

    def test_second_hold_needs_actual_damage_and_a_nearby_bounce(self):
        s, c, m = walk_in()
        m[28].update(mode=8, world_x=1047)
        m[36].update(world_x=940, world_y=153)
        m[37].update(world_x=1016, world_y=171)
        for p in s["players"].values():
            p["gauge_full"] = 1
        for hp, height in ((344, -23), (615, 0), (344, 0)):
            c[28]["hp"] = hp
            m[28]["vertical_offset"] = height
            ctrl = SwordStern()
            ctrl.started, ctrl.cast, ctrl.lift, ctrl.tap, ctrl.bird = 0, 4, 69, 140, 166
            ctrl.last, ctrl.walking, ctrl.upper = 408, True, True
            ctrl.poll(409, s, c, m)
            self.assertEqual(ctrl.recast, 409 if (hp, height) == (344, 0) else None)

    def test_empty_spear_uses_a_only_after_a_confirmed_wall_hit(self):
        s, c, m = walk_in()
        ctrl = SwordStern()
        ctrl.started, ctrl.cast, ctrl.tap, ctrl.lift = 0, 449, 584, 514
        ctrl.last, ctrl.walking, ctrl.upper, ctrl.blades = 597, True, True, True
        ctrl.hp = 345
        s["players"][2]["gauge_full"] = 0
        c[28]["hp"] = 327
        m[28].update(world_x=1153, world_y=182, mode=8, vertical_offset=-20)
        m[36].update(world_x=1137, world_y=182)
        m[37].update(world_x=1119, world_y=175)
        self.assertEqual(ctrl.poll(598, s, c, m)[0], (RIGHT | A, DOWN))
        for f in range(599, 613):
            self.assertFalse(ctrl.poll(f, s, c, m)[0][1] & B)
        m[28]["mode"] = 3
        self.assertIsNone(ctrl.poll(613, s, c, m))
        m[28]["mode"] = 8
        c[28]["hp"] = ctrl.hp
        self.assertIsNone(ctrl.poll(614, s, c, m))
        self.assertTrue(ctrl.done)

    def test_shorter_landing_needs_room_to_chase_and_three_bars(self):
        s, c, m = walk_in()
        c[28]["hp"] = 327
        m[28].update(world_x=1029, world_y=182, mode=8)
        m[37].update(world_x=1005, world_y=200)
        s["players"][2].update(gauge_full=0)
        for bars, distance, height, valid in ((2, 84, 0, False), (3, 84, -16, False),
                                             (3, 110, 0, False), (3, 84, 0, True)):
            with self.subTest(bars=bars, distance=distance, height=height):
                m[36].update(world_x=1029-distance, world_y=182)
                s["players"][1]["gauge_full"] = bars
                m[28]["vertical_offset"] = height
                ctrl = SwordStern()
                ctrl.started, ctrl.cast, ctrl.lift, ctrl.tap, ctrl.bird = 0, 4, 69, 140, 166
                ctrl.last, ctrl.walking, ctrl.upper = 408, True, True
                ctrl.poll(409, s, c, m)
                self.assertEqual(ctrl.short_landing, valid)
                self.assertEqual(ctrl.recast, 409 if valid else None)

    def test_run_until_both_weapons_reach_the_bounced_target(self):
        s, c, m = walk_in()
        s["players"][2]["gauge_full"] = 0
        c[28]["hp"] = 309
        m[28].update(mode=8, world_x=1141, world_y=182, vertical_offset=-21)
        m[36].update(world_x=1025, world_y=179)
        m[37].update(world_x=1001, world_y=181)
        ctrl = SwordStern()
        ctrl.started, ctrl.cast, ctrl.lift, ctrl.tap, ctrl.last = 0, 410, 475, 545, 558
        ctrl.walking = ctrl.upper = ctrl.blades = ctrl.short_landing = True
        ctrl.hp = 327
        self.assertEqual(ctrl.poll(559, s, c, m)[0], (RIGHT, RIGHT))
        m[36].update(world_x=1100)
        self.assertEqual(ctrl.poll(560, s, c, m)[0], (RIGHT | A, RIGHT))
        m[37].update(world_x=1096)
        self.assertFalse(ctrl.poll(561, s, c, m)[0][1] & B)

    def test_last_short_landing_hold_requires_a_confirmed_low_health_target(self):
        s, c, m = walk_in()
        s["players"][2]["gauge_full"] = 0
        m[28].update(mode=8, world_x=1153, world_y=182)
        m[36].update(world_x=1125, world_y=179)
        m[37].update(world_x=1148, world_y=187)
        for prior, bars, hp, expected in ((True, 1, 34, False), (False, 2, 34, False),
                                          (True, 2, 61, False), (True, 2, 34, True)):
            with self.subTest(prior=prior, bars=bars, hp=hp):
                s["players"][1]["gauge_full"] = bars
                c[28]["hp"] = hp
                ctrl = SwordStern()
                ctrl.started, ctrl.cast, ctrl.lift, ctrl.tap, ctrl.last = 0, 410, 475, 545, 905
                ctrl.walking = ctrl.upper = ctrl.blades = True
                ctrl.hp, ctrl.short_landing = 327, prior
                ctrl.poll(906, s, c, m)
                self.assertEqual(ctrl.pinned_once, expected)

    def test_last_wall_hold_requires_recovery_and_one_bar_in_reserve(self):
        s, c, m = walk_in()
        s["players"][2]["gauge_full"] = 0
        c[28]["hp"] = 115
        m[28].update(world_x=1153, world_y=182, mode=8)
        m[37].update(world_x=1119, world_y=191)
        for spent, bars, x, height in ((True, 2, 1153, 0), (False, 1, 1153, 0),
                                      (False, 2, 1142, 0), (False, 2, 1153, -12),
                                      (False, 2, 1153, 0)):
            with self.subTest(spent=spent, bars=bars, x=x, height=height):
                ctrl = SwordStern()
                ctrl.started, ctrl.cast, ctrl.tap, ctrl.lift, ctrl.recast = 0, 448, 583, 513, 448
                ctrl.last, ctrl.walking, ctrl.upper, ctrl.blades = 944, True, True, True
                ctrl.hp, ctrl.pinned_once = 345, spent
                s["players"][1]["gauge_full"] = bars
                m[36].update(world_x=x, world_y=182)
                m[28]["vertical_offset"] = height
                result = ctrl.poll(945, s, c, m)
                if not spent and bars == 2 and x == 1153 and not height:
                    self.assertEqual(result[0], (UP, UP))
                    self.assertTrue(ctrl.pinned_once)
                    self.assertEqual(ctrl.recast, 945)
                else:
                    self.assertEqual(ctrl.recast, 448)
                    self.assertEqual(ctrl.pinned_once, spent)


class DeckSlash(unittest.TestCase):
    def test_level_slash_requires_both_reserves_and_nearby_seats(self):
        s, c, m = level()
        for slot in (1, 2):
            players = {**s["players"], slot: dict(s["players"][slot], gauge_full=1)}
            self.assertIsNone(SwordStern().poll(1, dict(s, players=players), c, m))
        m[37]["world_y"] = 239
        self.assertIsNone(SwordStern().poll(1, s, c, m))
        m[37]["world_y"] = 215
        ctrl = SwordStern()
        self.assertEqual(ctrl.poll(1, s, c, m)[0], (RIGHT, RIGHT))
        m[36]["world_x"] = 736
        self.assertEqual(ctrl.poll(2, s, c, m)[0][0], UP)
        self.assertEqual(ctrl.cast, 2)

    def test_abort_approach_if_slash_turns_into_a_jump(self):
        s, c, m = level()
        ctrl = SwordStern()
        self.assertEqual(ctrl.poll(1, s, c, m)[0], (RIGHT, RIGHT))
        m[28]["vertical_offset"] = -60
        self.assertIsNone(ctrl.poll(2, s, c, m))
        self.assertTrue(ctrl.done)
        self.assertIsNone(ctrl.cast)

    def test_no_second_hold_if_a_seat_only_has_one_bar(self):
        s, c, m = level()
        ctrl = SwordStern()
        ctrl.wall = 10
        m[28].update(mode=8, world_x=1117)
        c[28]["hp"] = 325
        m[36].update(world_x=965, world_y=247)
        m[37].update(world_x=941, world_y=247)
        s["players"][2]["gauge_full"] = 1
        self.assertIsNone(ctrl._wall(64, s["players"], c, m))
        self.assertIsNone(ctrl.recast)

    def test_second_phoenix_waits_for_damage_and_travel(self):
        s, c, m = level()
        ctrl = SwordStern()
        ctrl.wall, ctrl.recast, ctrl.floating = 1, 52, 148
        m[28].update(mode=12, world_x=1077, vertical_offset=-58)
        c[28]["hp"] = 325
        m[36].update(world_x=1051, world_y=210)
        m[37].update(world_x=1040, world_y=212)
        self.assertEqual(ctrl._wall(241, s["players"], c, m)[0], (RIGHT | A, 0))
        m[28].update(mode=8, world_x=1089)
        self.assertEqual(ctrl._wall(242, s["players"], c, m)[0][1], 0)
        c[28]["hp"] = 307
        m[28]["world_x"] = 1079
        self.assertEqual(ctrl._wall(243, s["players"], c, m)[0][1], 0)
        m[28]["world_x"] = 1089
        self.assertEqual(ctrl._wall(244, s["players"], c, m)[0][1], DOWN)
        self.assertEqual(ctrl.bird, 244)


class UpperJump(unittest.TestCase):
    def test_jump_is_not_guessed_from_position_alone(self):
        s, c, m = high()
        for changed in (dict(mode=2), dict(vertical_offset=-80), dict(world_y=195)):
            self.assertIsNone(SwordStern().poll(1, s, c, {**m, 28: dict(m[28], **changed)}))
        for seat in (1, 2):
            players = {**s["players"], seat: dict(s["players"][seat], gauge_full=0)}
            self.assertIsNone(SwordStern().poll(2, dict(s, players=players), c, m))
        self.assertIsNone(SwordStern().poll(3, dict(s, pause_combat=True), c, m))

    def test_release_before_second_up_and_cancel_on_loss_of_contact(self):
        s, c, m = high()
        ctrl = SwordStern()
        self.assertEqual(ctrl.poll(1, s, c, m)[0], (UP, UP))
        m[28].update(world_x=760, vertical_offset=-112)
        m[36].update(world_y=191)
        self.assertEqual([ctrl.poll(i, s, c, m)[0] for i in (2, 3, 4)], [(0, 0)] * 3)
        self.assertEqual([ctrl.poll(i, s, c, m)[0][0] for i in (5, 6, 7, 8)], [UP]*3+[DOWN | B])
        player = SimpleNamespace(weapon_routes=SimpleNamespace(stern=ctrl))
        self.assertEqual(list(attempts(8, player)), [(1, 5, RIGHT, "82B", "八阵图", (1,))])
        self.assertFalse(list(attempts(9, player)))
        self.assertIsNone(ctrl.poll(10, s, c, m))
        self.assertTrue(ctrl.done)

    def test_a_hit_has_to_move_gan_ning_towards_the_expected_landing(self):
        s, c, m = high()
        ctrl = SwordStern()
        ctrl.upper, ctrl.started, ctrl.last, ctrl.cast, ctrl.lift = True, 10, 179, 35, 100
        m[28].update(world_x=656, world_y=212, mode=12, vertical_offset=-40)
        m[36].update(world_x=635, world_y=211)
        m[37].update(world_x=618, world_y=206)
        self.assertEqual(ctrl.poll(180, s, c, m)[0], (RIGHT | A, 0))
        m[28].update(world_x=680, mode=8, vertical_offset=-60)
        self.assertEqual(ctrl.poll(181, s, c, m)[0][1], 0)
        c[28]["hp"] -= 18
        m[28].update(world_x=632)
        self.assertEqual(ctrl.poll(182, s, c, m)[0][1], 0)
        m[28].update(world_x=680)
        self.assertEqual(ctrl.poll(183, s, c, m)[0][1], DOWN)
        player = SimpleNamespace(weapon_routes=SimpleNamespace(stern=ctrl))
        self.assertEqual(list(attempts(183, player)), [(2, 183, RIGHT, "28B", "子龙朱雀", (1,))])
        for i in range(184, 191):
            ctrl.poll(i, s, c, m)
        m[28]["world_x"] = 860
        self.assertEqual(ctrl.poll(191, s, c, m)[0][0], RIGHT)
