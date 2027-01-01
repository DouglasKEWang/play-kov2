"""Two-player Wu deck, hatch and late cabin lamp regressions."""
import struct
import unittest

if __package__:
    from . import kov2_state
    from .test_live_duo_weapons import game, route
    from .test_solo_chifeng import lids
    from .pgm import A, B, DOWN, LEFT, RIGHT, UP
else:
    import kov2_state
    from test_live_duo_weapons import game, route
    from test_solo_chifeng import lids
    from pgm import A, B, DOWN, LEFT, RIGHT, UP


def ring():
    s, c, m = game(phase=3)
    s.update(section_signal=2, wu_ship={"ring": {"stage": "flat"}})
    s["sprites"][0] = (0, 0, 64, 64, 1, 1, 0)
    m[36].update(world_x=948, world_y=172)
    m[37].update(world_x=835, world_y=175)
    return route.WeaponRoutes(), s, c, m


def lamp():
    s, c, m = game(phase=5)
    s.update(section_signal=3, camera={"x": 1010, "y": 23},
             wu_ship={"hit": [3, 5], "visible": [{"number": 5}, {"number": 6}]})
    s["players"][1]["gauge_full"] = 0
    m[36].update(world_x=1297, world_y=180)
    m[37].update(world_x=1256, world_y=195)
    c[33] = dict(role=59, hp=24)
    m[33] = dict(mode=2, world_x=1225, world_y=184, vertical_offset=0)
    nav = route.WeaponRoutes()
    nav.lamps.number = nav.lamps.tried = 6
    return nav, s, c, m


def second_wave():
    s, c, m = game(phase=18)
    s.update(section_signal=2, camera={"x": 0, "y": 24})
    s["players"][1]["gauge_full"] = 0
    m[36].update(world_x=90, world_y=190)
    m[37].update(world_x=109, world_y=165)
    for i, x in enumerate((20, 98, 52, 12), 29):
        c[i] = dict(role=55 if i == 29 else 69, hp=77 if i == 29 else 112)
        m[i] = dict(world_x=x, world_y=182, mode=1, vertical_offset=-68 if i == 29 else 0)
    nav = route.WeaponRoutes()
    nav.treasure.waves, nav.treasure.clear = 1, True
    nav.treasure.started = nav.treasure.last_cast = 0
    return nav, s, c, m


class TestDeck(unittest.TestCase):
    def test_move_left_before_descending_and_keep_the_confirmed_exit(self):
        nav = route.WeaponRoutes()
        s, c, m = game()
        m[36].update(world_x=1163, world_y=223)
        m[37].update(world_x=992, world_y=197)
        self.assertEqual(nav.poll(0, s, c, m)[0], (LEFT | UP, LEFT))
        s.update(section_signal=2, sprites=s["sprites"][:2])
        m[37]["world_x"] = 889
        self.assertEqual(nav.poll(25, s, c, m)[0], (LEFT | DOWN,) * 2)
        self.assertIsNone(route.WeaponRoutes().poll(25, s, c, m))
        self.assertIsNone(nav.poll(520, s, c, m))

    def test_first_arrow_can_appear_after_section_advance(self):
        nav = route.WeaponRoutes()
        s, c, m = game()
        m[36].update(world_x=1164, world_y=163)
        m[37].update(world_x=1133, world_y=196)
        s.update(section_signal=2)
        for alternate in (dict(s, sprites=s["sprites"][:2]), dict(s, section_signal=3),
                          dict(s, enemies=[dict(slot=3)]), dict(s, edge_attacks=[dict(slot=2)])):
            self.assertIsNone(nav.poll(18, alternate, c, m))
            self.assertIsNone(nav.deck.deck)
        self.assertEqual(nav.poll(20, s, c, m)[0], (LEFT, LEFT))
        self.assertEqual(nav.deck.deck, 20)
        s["sprites"] = s["sprites"][:2]
        m[36]["world_x"] = 881
        self.assertEqual(nav.poll(95, s, c, m)[0], (LEFT | DOWN,) * 2)

    def test_coast_from_the_right_then_crouch_once_and_delay_the_swing(self):
        nav, s, c, m = ring()
        self.assertEqual(nav.poll(0, s, c, m)[0], (0, 0))
        m[36]["world_x"] = 942
        for f in range(1, 50):
            self.assertEqual(nav.poll(f, s, c, m)[0], (0, 0))
        for age in range(34):
            expected = DOWN | B if age < 4 else A if 23 <= age < 33 else 0
            self.assertEqual(nav.poll(50+age, s, c, m)[0], (expected, 0))
        self.assertEqual(nav.deck.attempt, 1)

    def test_diagonal_approach_and_retries_take_the_extra_step(self):
        nav, s, c, m = ring()
        m[36].update(world_x=1161, world_y=174)
        self.assertEqual(nav.poll(0, s, c, m)[0][0], LEFT | UP)
        m[36].update(world_x=948, world_y=172)
        nav.deck.attempt = 2
        self.assertEqual(nav.poll(1, s, c, m)[0][0], LEFT)
        m[36]["world_x"] = 935
        self.assertEqual(nav.poll(2, s, c, m)[0][0], RIGHT)

    def test_clear_was_interrupted_by_horsemen(self):
        nav, s, c, m = ring()
        nav.deck.attempt, nav.deck.empty, nav.deck.ring = 2, 1, 20
        c[28] = dict(role=63, hp=13)
        self.assertIsNone(nav.poll(21, s, c, m))
        self.assertEqual((nav.deck.attempt, nav.deck.empty, nav.deck.ring), (0, None, None))

    def test_high_lamp_recentre_only_after_several_neutral_jump_misses(self):
        nav, s, c, m = lamp()
        del c[33]
        m[36].update(world_x=1314, world_y=167)
        self.assertEqual(nav.poll(1, s, c, m)[0][0], UP)
        self.assertEqual(nav.lamps.quiet, 0)
        self.assertIsNone(nav.lamps.jump)
        m[36]["world_y"] = 164
        for f in range(2, 8):
            self.assertEqual(nav.poll(f, s, c, m)[0][0], 0)
        self.assertEqual(nav.poll(8, s, c, m)[0][0], B)
        m[36]["world_y"] = 167
        self.assertEqual(nav.poll(9, s, c, m)[0][0], B)

    def test_one_axe_retreats_right_then_stays_offscreen_with_hp(self):
        nav, s, c, m = lamp()
        self.assertIsNone(nav.poll(0, s, c, m))
        m[33]["world_x"] += 4
        self.assertEqual(nav.poll(1, s, c, m)[0], (UP, UP))
        m[36]["world_y"], m[37]["world_y"] = 162, 185
        m[33]["world_x"] += 4
        self.assertEqual(nav.poll(2, s, c, m)[0], (0, 0))
        m[33]["world_x"] = 1485
        for f in range(3, 9):
            self.assertEqual(nav.poll(f, s, c, m)[0][0], 0)
        self.assertEqual(nav.poll(9, s, c, m)[0][0], B)
        self.assertEqual(c[33]["hp"], 24)
        self.assertEqual(nav.lamps.tried, 7)

    def test_do_not_wait_for_a_charging_enemy_or_jump_with_a_visible_threat(self):
        nav, s, c, m = lamp()
        for f, x in enumerate((1225, 1225, 1221, 1217)):
            m[33]["world_x"] = x
            self.assertIsNone(nav.poll(f, s, c, m))
        m[33]["world_x"] = 1485
        m[36]["world_y"] = 162
        s["edge_attacks"] = [dict(slot=6)]
        self.assertIsNone(nav.poll(4, s, c, m))
        self.assertEqual(nav.lamps.quiet, 0)

    def test_only_a_confirmed_late_sixth_lamp_gets_the_fallback(self):
        for condition in ("earlier", "not_seen", "two_enemies", "wrong_section"):
            with self.subTest(condition=condition):
                nav, s, c, m = lamp()
                if condition == "earlier":
                    nav.lamps.tried = 5
                elif condition == "not_seen":
                    s["wu_ship"]["visible"].pop()
                elif condition == "two_enemies":
                    c[34], m[34] = dict(c[33]), dict(m[33])
                else:
                    s["section_signal"] = 2
                for f in range(2):
                    m[33]["world_x"] += 4
                    self.assertIsNone(nav.poll(f, s, c, m))

    def test_late_blast_descriptor_is_never_a_lamp(self):
        ram = bytearray(0x18000)
        for i, active in enumerate((1, 0, 1, 0)):
            struct.pack_into(">HHB", ram, 0x15342+32*i, 319+256*i, 142, active)
        ram[0x15532] = 2
        row = (313, 87, 192, 50, 19, 0, 0x79E39E)

        def read(sprite=row, depth=-20000, section=3):
            return kov2_state._wu_ship(bytes(ram), [sprite], {bytes(10): 0},
                                      {0x175EC: depth}, 5, section, 1022, 23)

        self.assertTrue(read()["blast"])
        self.assertIsNone(read(section=2))
        self.assertIsNone(read(depth=-19999))
        self.assertIsNone(read((314, *row[1:])))
        self.assertIsNone(read((257, 33, 128, 86, 19, 0, 0x79BB53), depth=142))

    def test_spears_cover_second_wave_only_after_the_third_tiger_is_in(self):
        nav, s, c, m = second_wave()
        m[32]["world_x"] = 8
        self.assertNotIn(B, nav.poll(149, s, c, m)[0])
        self.assertIsNone(getattr(nav, "tiger_cover", None))
        m[32]["world_x"] = 12
        self.assertEqual(nav.poll(150, s, c, m)[0], (LEFT, UP))
        for age in range(1, 6):
            self.assertEqual(nav.poll(150+age, s, c, m)[0][1], UP if age < 3 else DOWN | B)
        self.assertEqual(nav.treasure.waves, 1)
        s["players"][2]["gauge_full"] -= 1
        s["sprites"][0] = (0, 0, 64, 64, 1, 1, 0)
        m[36]["world_x"] = 72
        self.assertEqual(nav.poll(158, s, c, m)[0], (A, 0))
        self.assertEqual(nav.treasure.waves, 2)
        del c[29]
        self.assertEqual(nav.poll(159, s, c, m)[0], (0, 0))

    def test_do_not_replace_a_charged_kongming_or_spend_the_spears_last_bar(self):
        for condition in ("charged", "reserve", "no_handler", "water", "too_late"):
            with self.subTest(condition=condition):
                nav, s, c, m = second_wave()
                if condition == "charged":
                    s["players"][1]["gauge_full"] = 1
                elif condition == "reserve":
                    s["players"][2]["gauge_full"] = 1
                elif condition == "no_handler":
                    del c[29]
                elif condition == "water":
                    s["players"][1]["item_candidates"][0]["id"] = "0x021B"
                else:
                    m[32]["world_x"] = 32
                nav.poll(150, s, c, m)
                self.assertIsNone(getattr(nav, "tiger_cover", None))

    def test_last_life_spear_intercepts_before_all_tigers_pass_kongming(self):
        nav, s, c, m = second_wave()
        s["section_signal"] = 3
        s["players"][1].update(gauge_full=3, lives_with_current=2)
        c[37]["hp"] = 18
        nav.poll(149, s, c, m)
        self.assertIsNone(getattr(nav, "tiger_cover", None))
        m[32]["world_x"] = 16
        self.assertEqual(nav.poll(150, s, c, m)[0], (LEFT, UP))
        for f in range(151, 156):
            self.assertEqual(nav.poll(f, s, c, m)[0][1], UP if f < 153 else DOWN | B)
        s["players"][2]["gauge_full"] = 1
        nav.poll(158, s, c, m)
        self.assertEqual(nav.treasure.waves, 2)
        for i in (29, 30, 31):
            del c[i]
        c[32]["hp"] = 8
        m[36]["world_x"] = 58
        m[32].update(world_x=0, world_y=184, mode=8)
        self.assertEqual(nav.poll(340, s, c, m)[0], (LEFT, 0))
        s["sprites"][0] = (0, 0, 64, 64, 1, 1, 0)
        self.assertEqual(nav.poll(341, s, c, m)[0], (A, 0))
        m[32]["world_x"] = 80
        self.assertEqual(nav.poll(342, s, c, m)[0], (0, 0))

    def test_last_tiger_coverage_protects_healthy_parties_and_the_last_bar(self):
        for condition in ("healthy", "two_lives", "last_bar", "open_panel", "first_wave"):
            with self.subTest(condition=condition):
                nav, s, c, m = second_wave()
                s["section_signal"] = 3
                s["players"][1].update(gauge_full=3, lives_with_current=2)
                m[32]["world_x"] = 16
                if condition == "healthy":
                    c[37]["hp"] = 67
                elif condition == "two_lives":
                    s["players"][2]["lives_with_current"] = 2
                elif condition == "last_bar":
                    s["players"][2]["gauge_full"] = 1
                elif condition == "open_panel":
                    s["players"][2]["open_panel"] = "items"
                else:
                    nav.treasure.clear = False
                nav.poll(150, s, c, m)
                self.assertIsNone(getattr(nav, "tiger_cover", None))

    def test_clear_room_must_show_all_five_lids_before_early_open(self):
        nav, s, c, m = second_wave()
        nav.finish_tiger, nav.tiger_cover = True, (150, 2)
        nav.treasure.waves, nav.treasure.quiet = 2, 340
        for j in (29, 30, 31, 32):
            del c[j]
        s["sprites"].extend(lids((48, 64, 48, 64, 48)))
        nav.poll(361, s, c, m)
        self.assertIsNone(nav.treasure.lids)
        last = s["sprites"].pop()
        nav.poll(362, s, c, m)
        self.assertIsNone(nav.treasure.lids)
        s["sprites"].append(last)
        nav.poll(363, s, c, m)
        self.assertEqual(nav.treasure.lids, [0, 2, 4, 1, 3])
