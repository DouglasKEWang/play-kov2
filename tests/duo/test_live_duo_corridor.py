"""Choose between the wheel and a full-meter screen in the dry snake corridor."""
import unittest
from types import SimpleNamespace

if __package__:
    from .live_casts import attempts
    from .live_duo_weapons import WeaponRoutes
    from .test_live_duo_weapons import game
    from .pgm import B, C, D, DOWN, RIGHT, UP
else:
    from live_casts import attempts
    from live_duo_weapons import WeaponRoutes
    from test_live_duo_weapons import game
    from pgm import B, C, D, DOWN, RIGHT, UP


def entrance(x):
    s, c, m = game(chapter=5, phase=2)
    s.update(camera=dict(x=5, y=20), section_signal=3)
    s["players"][1]["weapon_id_hint"] = "0x0262"
    s["players"][2].update(inventory_slot_count=2, gauge_full=5, selected_slot=1,
                           hud_item_id="0x0225", hud_item_count=2,
                           item_candidates=[dict(slot=1, id="0x0225", count=2),
                                            dict(slot=2, id="0x022B", count=1)])
    m[36].update(world_x=x, world_y=180)
    m[37].update(world_x=x+8, world_y=185)
    for j, xx in enumerate((16, 565, 21, 590), 28):
        c[j] = dict(role=72, hp=10)
        m[j] = dict(mode=1, world_x=xx, world_y=186, vertical_offset=0)
    return s, c, m


class CorridorTests(unittest.TestCase):
    def test_spear_in_recovery_does_not_lose_the_five_eagle_window(self):
        s, c, m = entrance(300)
        s.update(phase_byte=1)
        m[36].update(world_x=1460, world_y=306)
        m[37].update(world_x=1422, world_y=319, mode=3)
        for i, x in enumerate((1515, 1167, 1721, 1078, 1831), 28):
            c[i] = dict(role=70, hp=12)
            m[i] = dict(world_x=x, world_y=310, mode=2, vertical_offset=-90)
        route = WeaponRoutes()
        self.assertEqual(route.poll(80, s, c, m)[0], (0, 0))
        self.assertIsNone(route.turtle.storm)
        m[37]["mode"] = 2
        m[31]["world_x"], m[32]["world_x"] = 1200, 1650
        self.assertEqual(route.poll(97, s, c, m)[0][1], 0)
        self.assertEqual(route.turtle.storm, 97)
        self.assertEqual(list(attempts(97, SimpleNamespace(weapon_routes=route))),
                         [(1, 97, RIGHT, "46B", "落雷术", (1, 2, 3, 4, 5))])
        self.assertIsNone(route.poll(99, s, c, m))
        self.assertIsNone(route.poll(257, s, c, m))

    def test_lower_approach_can_find_the_last_pair_without_an_earlier_spear(self):
        s, c, m = entrance(300)
        s.update(phase_byte=1, section_signal=2)
        m[36].update(world_x=1227, world_y=383, mode=3)
        m[37].update(world_x=1398, world_y=391, mode=6)
        for i, x, y in ((28, 1141, 363), (29, 1355, 346)):
            c[i] = dict(role=70, hp=12)
            m[i] = dict(world_x=x, world_y=y, vertical_offset=-90, mode=2)
        c[30]["hp"] = c[31]["hp"] = 0
        route = WeaponRoutes()
        self.assertEqual(route.poll(100, s, c, m)[0], (UP, UP))
        m[36].update(world_y=361, mode=2)
        c[29]["hp"] = 0
        self.assertEqual(route.poll(101, s, c, m)[0][0], DOWN)
        self.assertIsNone(route.poll(441, s, c, m))
        self.assertIsNone(WeaponRoutes().poll(101, s, c, m))

    def test_early_flock_uses_a_spear_before_the_only_thunder(self):
        s, c, m = entrance(300)
        s.update(phase_byte=1, section_signal=2)
        m[36].update(world_x=1460, world_y=313)
        m[37].update(world_x=1469, world_y=310)
        for i, x in enumerate((1349, 1252, 1530, 1292, 1603), 28):
            c[i] = dict(role=70, hp=12)
            m[i] = dict(world_x=x, world_y=310, mode=2, vertical_offset=-90)
        route = WeaponRoutes()
        self.assertEqual(route.poll(100, s, c, m)[0], (0, DOWN))
        self.assertIsNone(route.turtle.lightning)
        m[29]["world_x"], m[32]["world_x"] = 1276, 1579
        for f in range(101, 108):
            self.assertEqual(route.poll(f, s, c, m)[0][0], 0)
        self.assertIsNotNone(route.poll(108, s, c, m))
        self.assertEqual(route.turtle.lightning, 108)

    def test_three_eagles_fall_before_the_last_pair_dives(self):
        s, c, m = entrance(300)
        s.update(phase_byte=1, section_signal=2)
        m[36].update(world_x=1501, world_y=337)
        m[37].update(world_x=1485, world_y=328)
        for i, x in enumerate((1530, 1100, 1522, 1334, 1563), 28):
            c[i] = dict(role=70, hp=12)
            m[i] = dict(world_x=x, world_y=337, mode=2, vertical_offset=-90)
        route = WeaponRoutes()
        self.assertEqual(route.poll(140, s, c, m)[0], (0, 0))
        m[29]["world_x"] = 1214
        self.assertEqual(route.poll(258, s, c, m)[0], (0, DOWN))
        for j in (28, 30, 32):
            c[j]["hp"] = 0
        m[31].update(world_x=1470, mode=6)
        self.assertEqual(route.poll(270, s, c, m)[0], (DOWN, DOWN))
        self.assertIsNone(route.turtle.lightning)
        m[31]["world_y"] -= 42
        self.assertEqual(route.poll(285, s, c, m)[0], (UP, UP))
        self.assertIsNone(route.turtle.lightning)
        self.assertIsNone(route.poll(620, s, c, m))

    def test_early_four_snakes_need_the_rear_pair_in_range(self):
        s, c, m = entrance(292)
        s["section_signal"] = 2
        s["players"][2]["item_candidates"][1]["id"] = "0x022D"
        route = WeaponRoutes()
        self.assertEqual(route.poll(62, s, c, m)[0], (RIGHT, RIGHT))
        m[36]["world_x"], m[37]["world_x"] = 306, 308
        self.assertEqual(route.poll(67, s, c, m)[0], (0, UP))
        self.assertEqual(route.turtle.volley, 67)

    def test_later_wave_waits_for_both_pairs_and_does_not_open_lotus(self):
        s, c, m = entrance(292)
        s["players"][2]["item_candidates"][1]["id"] = "0x022D"
        route = WeaponRoutes()
        self.assertEqual(route.poll(80, s, c, m)[0], (RIGHT, RIGHT))
        m[36]["world_x"], m[37]["world_x"] = 342, 350
        self.assertEqual(route.poll(97, s, c, m)[0], (RIGHT, RIGHT))
        self.assertIsNone(route.turtle.lotus)
        m[36]["world_x"], m[37]["world_x"] = 366, 374
        self.assertEqual(route.poll(105, s, c, m)[0], (0, UP))
        self.assertEqual(route.turtle.targets, (1, 2, 3, 4))
        self.assertIsNone(route.turtle.lotus)
        m[36]["world_x"], m[37]["world_x"] = 416, 424
        self.assertEqual(WeaponRoutes().poll(120, s, c, m)[0], (0, UP))
        s["players"][2]["gauge_full"] = 4
        self.assertEqual(WeaponRoutes().poll(120, s, c, m)[0], (0, C))

    def test_unseen_eagle_behind_camera_needs_the_real_upper_sign(self):
        s, c, m = entrance(292)
        s.update(phase_byte=1, section_signal=3, camera=dict(x=1600, y=71))
        for j in range(28, 32):
            del c[j]
        m[36].update(world_x=1832, world_y=248)
        m[37].update(world_x=1951, world_y=254)
        c[30] = dict(role=70, hp=2)
        m[30].update(world_x=1023, world_y=309, vertical_offset=-96, mode=2)
        route = WeaponRoutes()
        self.assertIsNone(route.poll(80, s, c, m))
        s["sprites"].append((277, 103, 48, 49, 7, 2, 0x56819A))
        s["edge_attacks"] = [dict(slot=3)]
        self.assertIsNone(route.poll(81, s, c, m))
        s["edge_attacks"] = []
        self.assertEqual(route.poll(82, s, c, m)[0], (RIGHT, UP))

    def test_early_bomb_requires_clear_approach_and_preserves_the_book(self):
        s, c, m = entrance(225)
        route = WeaponRoutes()
        self.assertEqual(route.poll(80, s, c, m)[0], (0, C))
        self.assertEqual(route.turtle.lotus.code, "0x022B")
        self.assertFalse(route.poll(81, s, c, m)[0][1] & D)
        m[28]["world_x"] = 246
        self.assertEqual(WeaponRoutes().poll(81, s, c, m)[0], (RIGHT, RIGHT))

    def test_switch_to_one_volley_when_full_instead_of_late_wheel(self):
        s, c, m = entrance(292)
        route = WeaponRoutes()
        for f in range(80, 86):
            expected = UP if f < 83 else DOWN | B
            self.assertEqual(route.poll(f, s, c, m)[0], (0, expected))
        ctrl = SimpleNamespace(weapon_routes=route)
        self.assertEqual(list(attempts(85, ctrl)), [(2, 80, RIGHT, "82B", "长枪阵", (1, 2, 3, 4))])
        self.assertFalse(list(attempts(86, ctrl)))
        self.assertIsNone(route.poll(88, s, c, m))
        self.assertEqual(route.poll(89, s, c, m)[0], (RIGHT, RIGHT))

    def test_no_volley_for_low_reserves_or_a_single_snake(self):
        s, c, m = entrance(292)
        s["players"][2]["gauge_full"] = 4
        self.assertEqual(WeaponRoutes().poll(80, s, c, m)[0], (RIGHT, RIGHT))
        s["players"][2]["gauge_full"] = 5
        for j in (29, 30, 31):
            c[j]["hp"] = 0
        self.assertEqual(WeaponRoutes().poll(80, s, c, m)[0], (RIGHT, RIGHT))
