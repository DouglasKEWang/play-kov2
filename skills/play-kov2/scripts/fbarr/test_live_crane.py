"""Flying Zuo Ci in the Wu-route tomb with Blood Zhao Yun as last survivor."""
import unittest

if __package__:
    from .live_crane import refill
    from .live_foothold import Foothold
    from .live_throw import WATER
    from .pgm import A, B, DOWN, LEFT, RIGHT, UP
    from .test_live_tactics import body, pack, scene
else:
    from live_crane import refill
    from live_foothold import Foothold
    from live_throw import WATER
    from pgm import A, B, DOWN, LEFT, RIGHT, UP
    from test_live_tactics import body, pack, scene


def flight():
    s, c, m = scene(seat=2)
    s.update(chapter=6, chapter_signal=6, phase_byte=2, section_signal=4, enemies=[])
    c[28]["hp"] = 0
    c[37]["hp"] = 7
    p = s["players"][2]
    p.update(weapon_id_hint="0x0243", gauge_full=1, hp_pixels=7)
    pack(p, (WATER, 1))
    c[29] = dict(role=44, form=44, hp=661)
    m.update({29: body(110, 168, 3, -81), 37: body(450, 176)})
    return s, c, m


class FlightTests(unittest.TestCase):
    def test_only_a_closing_dive_on_the_same_lane_counts(self):
        s, c, m = flight()
        plan = Foothold()
        self.assertIsNone(plan.poll(10, s, c, m))
        m[29]["world_x"] -= 8
        self.assertIsNone(plan.poll(11, s, c, m))
        m[29].update(world_x=112, world_y=236)
        self.assertIsNone(plan.poll(12, s, c, m))
        m[29].update(world_x=120, world_y=168)
        self.assertEqual(plan.poll(13, s, c, m)[0], DOWN)
        m[29]["world_x"] = 129
        plan.poll(14, s, c, m)
        plan.poll(15, s, c, m)
        self.assertEqual(plan.poll(16, s, c, m)[0], LEFT | DOWN)
        plan.poll(17, s, c, m)
        plan.poll(18, s, c, m)
        self.assertEqual(plan.poll(19, s, c, m)[0], LEFT | B)
        s.update(section_signal=5)
        m[29].update(world_x=315, mode=2, vertical_offset=-85)
        self.assertEqual(plan.poll(45, s, c, m)[0], DOWN)
        for f in range(46, 49):
            plan.poll(f, s, c, m)
        self.assertEqual(plan.poll(49, s, c, m)[0], UP | A)

    def test_stop_when_a_barrel_or_another_player_appears(self):
        s, c, m = flight()
        plan = Foothold()
        plan.poll(1, s, c, m)
        m[29]["world_x"] += 12
        self.assertEqual(plan.poll(2, s, c, m)[0], DOWN)
        c[28] = dict(role=65, form=65, hp=120)
        m[28] = body(380, 160, mode=1, z=-60)
        self.assertIsNone(plan.poll(3, s, c, m))
        c[28]["hp"] = 0
        c[36] = dict(role=5, form=5, hp=28)
        self.assertIsNone(plan.poll(4, s, c, m))

    def test_water_requires_empty_gauge_room_and_a_quiet_approach(self):
        s, c, m = flight()
        p = s["players"][2]
        self.assertIsNone(refill(s, c, m, True))
        p["gauge_full"] = 0
        self.assertIsNone(refill(s, c, m, True))
        m[29].update(mode=2, vertical_offset=-85)
        self.assertEqual(refill(s, c, m, False).code, WATER)
        m[29]["world_x"] = 336
        self.assertIsNone(refill(s, c, m, True))
        m[29]["world_x"] = 200
        c[34] = dict(role=56, form=56, hp=41)
        self.assertEqual(refill(s, c, m, True).seat, 2)
        s["enemies"] = [dict(slot=7)]
        self.assertIsNone(refill(s, c, m, True))
        s["enemies"] = []
        p["weapon_id_hint"] = "0x0244"
        self.assertIsNone(refill(s, c, m, True))

    def test_summon_cover_needs_a_real_drop_and_a_spent_bar_before_the_follow_up(self):
        s, c, m = flight()
        p = s["players"][2]
        plan = Foothold()
        plan.poll(1, s, c, m)
        m[29]["world_x"] += 12
        plan.poll(2, s, c, m)
        s["section_signal"] = 5
        c[28] = dict(role=65, form=65, hp=120)
        m[28] = body(205, 168, 1, -127)
        m[29] = body(123, 168, 1, -85)
        m[37] = body(268, 184)
        self.assertIsNone(plan.poll(30, s, c, m))
        p["gauge_full"] = 4
        self.assertEqual(plan.poll(31, s, c, m)[0], DOWN)
        self.assertEqual(plan.poll(35, s, c, m)[0], UP | B)
        c[28]["hp"] = 50
        m[28] = body(368, 180, 8, -6)
        m[29] = body(490, 192, 2, -85)
        self.assertIsNone(plan.poll(171, s, c, m))
        p["gauge_full"] = 3
        self.assertEqual(plan.poll(172, s, c, m)[0], DOWN)
        p["gauge_full"] = 2
        self.assertIsNone(plan.poll(185, s, c, m))

    def test_confirm_launcher_damage_before_closing_to_the_right_edge(self):
        s, c, m = flight()
        plan = Foothold()
        plan.poll(1, s, c, m)
        m[29]["world_x"] += 12
        plan.poll(2, s, c, m)
        plan.crane.pair = 9, 7, 3, True
        s.update(section_signal=5)
        s["players"][2]["gauge_full"] = 2
        c[29]["hp"] = 235
        m[29] = body(411, 175, 2, -85)
        m[37] = body(311, 178)
        self.assertEqual(plan.poll(100, s, c, m)[0], DOWN)
        self.assertEqual(plan.poll(165, s, c, m)[0], DOWN)
        c[29]["hp"] -= 12
        self.assertEqual(plan.poll(246, s, c, m)[0], LEFT)
        for f in range(247, 250):
            plan.poll(f, s, c, m)
        self.assertEqual(plan.poll(250, s, c, m)[0], RIGHT | B)
        self.assertEqual(plan.poll(325, s, c, m)[0], DOWN)
