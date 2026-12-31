"""Low-health sword escort at the road's two ambushes."""
import unittest
from types import SimpleNamespace

if __package__:
    from .live_casts import attempts
    from .live_chifeng_pass import ReservePass
    from .live_duo_weapons import WeaponRoutes
    from .live_sun_dragon import DragonPress
    from .test_live_duo_weapons import game
    from .pgm import LEFT, RIGHT, UP, DOWN, A, B
else:
    from live_casts import attempts
    from live_chifeng_pass import ReservePass
    from live_duo_weapons import WeaponRoutes
    from live_sun_dragon import DragonPress
    from test_live_duo_weapons import game
    from pgm import LEFT, RIGHT, UP, DOWN, A, B


def ambush(air=False):
    s, c, m = game(chapter=5, phase=1)
    s["section_signal"] = 2 if air else 1
    s["players"][1].update(weapon_id_hint="0x0262", lives_with_current=2, gauge_full=int(air))
    s["players"][2].update(gauge_full=2 if air else 3)
    m[36].update(world_x=1484 if air else 196, world_y=307 if air else 397)
    m[37].update(world_x=1487 if air else 206, world_y=306 if air else 403)
    for j, x in enumerate((1494, 1120, 1715, 1087, 1822) if air else (22, 665), start=28):
        c[j] = dict(role=70 if air else 59, hp=12 if air else 55)
        m[j] = dict(world_x=x, world_y=301 if air else 410, mode=1, vertical_offset=-90 if air else -40)
    return s, c, m


class GateWingTests(unittest.TestCase):
    def test_flanked_landing_leaves_kongming_out_of_the_wheel(self):
        route = WeaponRoutes()
        s, c, m = ambush()
        for age in range(6):
            self.assertEqual(route.poll(95+age, s, c, m)[0], (0, UP if age < 3 else DOWN | B))
        self.assertEqual(list(attempts(100, SimpleNamespace(weapon_routes=route))),
                         [(2, 95, RIGHT, "82B", "长枪阵", (1, 2))])
        self.assertIsNone(route.poll(187, s, c, m))

    def test_both_sides_grounded_gauge_inventory_and_team_are_required(self):
        for change in ("same", "ground", "gas", "health", "panel", "boss", "third", "phase"):
            with self.subTest(change=change):
                s, c, m = ambush()
                if change == "same":
                    m[28]["world_x"] = 370
                elif change == "ground":
                    m[37]["vertical_offset"] = -6
                elif change == "gas":
                    s["players"][2]["gauge_full"] = 2
                elif change == "health":
                    c[36]["hp"] = 70
                elif change == "panel":
                    s["players"][2]["open_panel"] = "items"
                elif change == "boss":
                    s["boss"] = {"name": "孙权"}
                elif change == "third":
                    c[38] = dict(hp=1)
                else:
                    s["phase_byte"] = 3
                self.assertIsNone(WeaponRoutes().poll(27, s, c, m))

    def test_overhead_bird_gets_lift_and_storm_together(self):
        route = WeaponRoutes()
        s, c, m = ambush(True)
        for age in range(8):
            self.assertEqual(route.poll(101+age, s, c, m)[0],
                             (LEFT, DOWN) if age < 4 else (RIGHT | B, UP | A))
        self.assertEqual(list(attempts(108, SimpleNamespace(weapon_routes=route))),
                         [(1, 101, RIGHT, "46B", "落雷术", (1, 2, 3, 4, 5))])
        self.assertFalse(list(attempts(109, SimpleNamespace(weapon_routes=route))))

    def test_suspended_command_and_unconfirmed_flock_do_not_cast(self):
        route = WeaponRoutes()
        s, c, m = ambush()
        route.poll(19, s, c, m)
        self.assertIsNone(route.poll(20, s, c, m, busy=True))
        self.assertIsNone(route.poll(21, s, c, m))
        s, c, m = ambush(True)
        route.poll(200, s, c, m, busy=True)
        m[28]["world_y"] -= 100
        route.poll(201, s, c, m)
        self.assertIsNone(route.wing.storm)
        m[28]["world_y"] += 100
        del c[32]
        route.poll(202, s, c, m)
        self.assertIsNone(route.wing.storm)


def court():
    s, c, m = game(chapter=5, phase=3)
    s.update(section_signal=4)
    s["players"][1].update(weapon_id_hint="0x0262", lives_with_current=2,
                           gauge_full=1, gauge_pixels=32)
    s["players"][2].update(gauge_full=3, inventory_slot_count=1,
                           item_candidates=[dict(id="0x0212", slot=1, count=1)],
                           hud_item_id="0x0212", hud_item_count=1)
    m[36].update(world_x=1769, world_y=193)
    m[37].update(world_x=1613, world_y=202)
    for j, (x, y) in enumerate(((1532, 180), (1465, 247), (1521, 181), (1310, 213)), 28):
        c[j] = dict(role=69, form=69, hp=112)
        m[j] = dict(world_x=x, world_y=y, mode=2, vertical_offset=0)
    return s, c, m


class PalaceWingTests(unittest.TestCase):
    def test_thunder_rebuilds_last_charge_then_pair_turns_inward(self):
        s, c, m = court()
        route = WeaponRoutes()
        route.poll(0, s, c, m)
        palace = route.palace
        palace.cats, palace.storm = 1, None
        self.assertEqual(palace.poll(180, s, c, m)[0], (LEFT, 0))
        for j in (29, 30, 31):
            c[j]["hp"] = 0
        m[28].update(world_x=1810, world_y=247, mode=1)
        m[36].update(world_x=1567, world_y=247)
        m[37].update(world_x=1430, world_y=247)
        self.assertEqual(palace.poll(350, s, c, m)[0], (LEFT | A, RIGHT))
        self.assertEqual(palace.poll(355, s, c, m)[0], (LEFT, RIGHT | A))
        c[28]["hp"] = 0
        m[36]["world_x"] = 1519
        self.assertEqual(palace.poll(595, s, c, m)[0], (RIGHT, 0))

    def test_last_charge_requires_recovery_and_a_back_up(self):
        for case in ("bar", "book", "empty", "panel"):
            with self.subTest(case=case):
                s, c, m = court()
                if case == "bar":
                    s["players"][1]["gauge_pixels"] = 12
                elif case == "book":
                    s["players"][2]["item_candidates"][0]["id"] = "0x0225"
                elif case == "empty":
                    s["players"][2]["item_candidates"] = []
                else:
                    s["players"][2]["open_panel"] = "items"
                route = WeaponRoutes()
                route.poll(0, s, c, m)
                route.palace.cats, route.palace.storm = 1, None
                route.palace.poll(180, s, c, m)
                self.assertFalse(route.palace.pincer)

    def test_full_sun_quan_is_confirmed_airborne_before_the_dragon(self):
        s, c, m = court()
        m[36].update(world_x=1542, world_y=247)
        m[37].update(world_x=1430, world_y=247)
        c[28] = dict(role=9, form=9, hp=1408)
        m[28].update(world_x=1650, world_y=210)
        for j in (29, 30, 31):
            c[j]["hp"] = 0
        route = WeaponRoutes()
        for f in range(19):
            route.poll(f, s, c, m)
        sun = route.palace.sun
        self.assertEqual(sun.opening_item, "0x0212")
        self.assertIsNone(sun.book)
        m[28]["mode"] = 12
        s["players"][1]["gauge_full"] = 0
        route.poll(19, s, c, m)
        self.assertTrue(sun.book.once)
        self.assertEqual(sun.book.code, "0x0212")

    def test_dragon_pressure_needs_confirmation_and_a_new_stand(self):
        s, c, m = court()
        m[36].update(world_x=1737, world_y=218)
        m[37].update(world_x=1812, world_y=227)
        c[28] = dict(role=9, form=9, hp=1009)
        m[28].update(world_x=1871, world_y=247, mode=8, vertical_offset=-21)
        s["players"][2]["item_candidates"][0]["id"] = "0x0213"
        for p in s["players"].values():
            p["gauge_full"] = 5
        self.assertFalse(DragonPress.ready(s, c, m))
        s["effects"] = dict(artifact_counters={"0x0212": 16})
        self.assertTrue(DragonPress.ready(s, c, m))
        m[37]["mode"] = 6
        self.assertFalse(DragonPress.ready(s, c, m))
        m[37]["mode"] = 2
        press = DragonPress(12, c)
        self.assertEqual(press.poll(12, s, c, m)[0], (LEFT, DOWN))
        ctrl = SimpleNamespace(weapon_routes=SimpleNamespace(palace=SimpleNamespace(
            sun=SimpleNamespace(press=press))))
        self.assertEqual([a[4] for a in attempts(12, ctrl)], ["落雷术", "子龙朱雀"])
        del s["players"][2]
        self.assertIsNotNone(press.poll(13, s, c, m))
        self.assertIsNone(press.poll(15, s, c, m))


class ReservePassTests(unittest.TestCase):
    def setUp(self):
        self.route = ReservePass()
        self.s, self.c, self.m = court()
        self.s.update(chapter=6, chapter_signal=6, phase_byte=0, section_signal=0)
        for i, armour in enumerate(("0x026D", "0x026B"), 1):
            self.s["players"][i].update(gauge_full=0, equipment_slot_count=1,
                                        equipment_candidates=[dict(slot=1, id=armour, count=1)])
        self.m[36].update(world_x=469, world_y=182)
        self.m[37].update(world_x=248, world_y=209)

    def step(self, f, gates=()):
        return self.route.poll(f, self.s, self.c, self.m, (RIGHT, RIGHT), gates=gates)

    def test_pass_stays_in_the_upper_lane_only_while_the_gate_is_visible(self):
        panels = [(547, 193)]
        self.assertEqual(self.step(500, panels)[1], (DOWN, UP | RIGHT))
        self.assertIsNone(self.step(501))
        self.assertIsNone(self.step(502, panels))  # Never splice the motion.
        self.route = ReservePass()
        for f in range(500, 512):
            self.step(f, panels)
        self.m[36]["mode"] = 6
        self.assertEqual(self.step(515, panels)[1][0], 0)
        self.assertIsNone(self.step(680, panels))

    def test_one_charge_waits_for_the_captain_and_full_line(self):
        self.s["players"][1]["gauge_full"] = 1
        self.m[36].update(world_x=1503, world_y=184)
        self.m[37].update(world_x=1494, world_y=214)
        self.c[28].update(role=47, form=47)
        self.m[28].update(world_x=1683, mode=1)
        for k in range(29, 34):
            self.c[k] = dict(role=48, form=48, hp=75)
        self.assertIsNone(self.step(85))
        self.m[28]["world_x"] = 1608
        self.c[33]["hp"] = 0
        self.assertIsNone(self.step(86))
        self.c[33]["hp"] = 75
        self.assertEqual(self.step(87)[1], (LEFT, DOWN))
        ctrl = SimpleNamespace(mountain_gate=SimpleNamespace(reserve_pass=self.route))
        self.assertEqual(list(attempts(87, ctrl)), [(1, 87, RIGHT, "46B", "落雷术", (1, 2, 3, 4, 5, 6))])
        self.assertIsNone(self.step(89))
