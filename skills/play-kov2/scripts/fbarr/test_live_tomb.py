"""Chapter six tomb. Check the marker, ownership, dry floor and revalidation."""
import unittest

if __package__:
    from .live_foothold import Foothold
    from .live_tomb import fire_barrels
    from .live_throw import FIRE, RIPPLES
    from .pgm import B, C, DOWN, LEFT, RIGHT, UP
    from .test_live_tactics import body, pack, scene
else:
    from live_foothold import Foothold
    from live_tomb import fire_barrels
    from live_throw import FIRE, RIPPLES
    from pgm import B, C, DOWN, LEFT, RIGHT, UP
    from test_live_tactics import body, pack, scene


def crypt():
    s, c, m = scene(seat=2)
    p = s["players"][2]
    s.update(chapter=6, chapter_signal=6, phase_byte=2, section_signal=3, enemies=[])
    c[37]["hp"] = 33
    p.update(hp_pixels=33, weapon_id_hint="0x0243", gauge_full=1)
    pack(p, (FIRE, 6))
    s["sprites"].append([222, 196, 224, 36, 20, 0, 0x79F422])
    c[28] = dict(role=72, form=72, hp=10)
    m[28] = body(236, 212, mode=1, z=-208)
    return s, c, m


def barrels():
    s, c, m = crypt()
    s.update(section_signal=4)
    for i, x, y in ((28, 333, 165), (29, 463, 195)):
        c[i] = dict(role=65, form=65, hp=120)
        m[i] = body(x, y, mode=0)
    return s, c, m


class TombTests(unittest.TestCase):
    def test_leave_the_lower_lane_then_release_as_the_first_snake_descends(self):
        s, c, m = crypt()
        plan = Foothold()
        self.assertEqual(plan.poll(1, s, c, m)[0], LEFT | UP)
        m[28]["vertical_offset"] = -36
        self.assertIsNone(plan.poll(12, s, c, m))
        m[28]["vertical_offset"] = -220
        self.assertIsNone(plan.poll(13, s, c, m))
        s["sprites"].pop()
        self.assertIsNone(Foothold().poll(15, s, c, m))

    def test_cannot_bypass_the_last_survivor_check_or_a_live_boss(self):
        s, c, m = crypt()
        c[36] = dict(role=5, form=5, hp=12)
        self.assertIsNone(Foothold().poll(10, s, c, m))
        c[36]["hp"] = 0
        s["boss"] = dict(name="左慈", hp_pixels=704)
        self.assertIsNone(Foothold().poll(20, s, c, m))

    def test_approach_two_sleeping_barrels_then_stop_for_a_live_one(self):
        s, c, m = barrels()
        plan = Foothold()
        self.assertIsNone(plan.poll(1, s, c, m))
        m[37]["world_x"] += 43
        self.assertEqual(plan.poll(2, s, c, m)[0], RIGHT)
        m[29]["mode"] = 3
        self.assertIsNone(plan.poll(3, s, c, m))

    def test_fire_stays_in_the_tomb_and_never_overrides_a_water_cue(self):
        s, c, m = barrels()
        terrain = {2: dict(ripple_frames=0, terrain="unknown")}
        def choose():
            return fire_barrels(s, c, m, terrain, True)
        self.assertEqual(choose().slots, (28,))
        self.assertIsNone(fire_barrels(s, c, m, {}, True))
        s["phase_byte"] = 4
        self.assertIsNone(choose())
        s["phase_byte"] = 2
        terrain[2]["ripple_frames"] = 1
        self.assertIsNone(choose())
        terrain[2]["ripple_frames"] = 0
        s["sprites"].append([32, 40, 32, 16, 8, 0, next(iter(RIPPLES))])
        self.assertIsNone(choose())
        s["sprites"].pop()
        c[28]["form"] = 66
        self.assertIsNone(choose())
        c[28]["form"] = 65
        s["players"][2]["open_panel"] = "items"
        s["players"][2]["panel_closed"] = False
        self.assertIsNone(choose())

    def test_cross_hammers_only_after_observing_each_jump(self):
        s, c, m = barrels()
        c[28]["hp"] = c[29]["hp"] = 0
        s["sprites"].append([203, 59, 16, 115, 20, 0, 0x79EEA5])
        plan = Foothold()
        self.assertEqual(plan.poll(1, s, c, m)[0], RIGHT)
        self.assertEqual(plan.poll(10, s, c, m)[0], RIGHT | B)
        m[37]["vertical_offset"] = -78
        self.assertEqual(plan.poll(30, s, c, m)[0], RIGHT)
        self.assertEqual(plan.poll(34, s, c, m)[0], RIGHT | B)
        self.assertEqual(plan.poll(58, s, c, m)[0], RIGHT)
        m[37]["vertical_offset"] = -164
        self.assertEqual(plan.poll(59, s, c, m)[0], RIGHT | B)
        m[37]["vertical_offset"] = -205
        self.assertEqual(plan.poll(83, s, c, m)[0], RIGHT)
        m[37]["vertical_offset"] = 0
        self.assertIsNone(plan.poll(87, s, c, m))
        self.assertIsNone(plan.tomb.jump)

    def test_no_hammer_jump_during_another_action_or_after_damage(self):
        s, c, m = barrels()
        c[28]["hp"] = c[29]["hp"] = 0
        s["sprites"].append([203, 59, 16, 115, 20, 0, 0x79EEA5])
        m[37]["vertical_offset"] = -48
        self.assertIsNone(Foothold().poll(20, s, c, m))
        m[37]["vertical_offset"] = 0
        plan = Foothold()
        plan.poll(1, s, c, m)
        plan.poll(10, s, c, m)
        c[37]["hp"] -= 8
        m[37]["vertical_offset"] = -78
        self.assertIsNone(plan.poll(34, s, c, m))
        self.assertIsNone(plan.tomb.jump)

    def test_two_falling_barrels_confirmed_then_cast_without_bleeding_the_last_bar(self):
        s, c, m = barrels()
        c[37]["hp"] = 7
        s["players"][2]["gauge_full"] = 2
        m.update({28: body(160, 176, mode=1, z=-166), 29: body(285, 205, mode=1, z=-185),
                  37: body(220, 212, mode=2)})
        plan = Foothold()
        c[29]["hp"] = 0
        self.assertEqual(plan.poll(1, s, c, m)[0], 0)
        c[29]["hp"] = 120
        self.assertEqual(plan.poll(3, s, c, m)[0], 0)
        m[28]["vertical_offset"] = -49
        m[29]["vertical_offset"] = -66
        self.assertEqual(plan.poll(18, s, c, m)[0], UP)
        self.assertEqual(plan.poll(21, s, c, m)[0], DOWN | B)
        s["players"][2]["gauge_full"] = 1
        self.assertIsNone(plan.poll(22, s, c, m))
        m[28]["vertical_offset"] = -167
        self.assertIsNone(Foothold().poll(24, s, c, m))

    def test_decline_falling_barrels_when_far_interrupted_expired_or_healthy(self):
        s, c, m = barrels()
        s["players"][2]["gauge_full"] = 2
        m.update({28: body(160, 176, mode=1, z=-166), 29: body(285, 205, mode=1, z=-185),
                  37: body(220, 212, mode=2)})
        self.assertIsNone(Foothold().poll(1, s, c, m))
        c[37]["hp"] = 16
        m[29]["world_x"] = 390
        self.assertIsNone(Foothold().poll(1, s, c, m))
        m[29]["world_x"] = 285
        plan = Foothold()
        self.assertEqual(plan.poll(1, s, c, m)[0], 0)
        m[28]["vertical_offset"] = -49
        c[37]["hp"] -= 8
        self.assertIsNone(plan.poll(22, s, c, m))
        c[37]["hp"] += 8
        self.assertIsNone(plan.poll(65, s, c, m))

    def test_watch_the_floor_not_the_boss_sprite_then_release_after_guard(self):
        s, c, m = barrels()
        c[37]["hp"] = 7
        c[29] = dict(role=44, form=44, hp=704)
        m[28] = body(276, 188, mode=1, z=-25)
        m[29] = body(296, 212, mode=1, z=-85)
        m[37] = body(240, 211)
        plan = Foothold()
        s["sprites"].append([83, 162, 64, 33, 25, 0, 0x54EEA8])
        self.assertEqual(plan.poll(1, s, c, m)[0], 0)
        s["sprites"][-1][0] = 146
        self.assertEqual(plan.poll(21, s, c, m)[0], LEFT | C)
        s["sprites"][-1][4] = 14
        self.assertIsNone(plan.poll(22, s, c, m))
        s["sprites"][-1][4] = 25
        self.assertIsNone(plan.poll(60, s, c, m))
        s["boss"] = dict(name="左慈")
        self.assertIsNone(Foothold().poll(61, s, c, m))

    def test_dodge_crossing_wood_before_retargeting_the_crane(self):
        s, c, m = barrels()
        c[37]["hp"] = 7
        c[29] = dict(role=44, form=44, hp=689)
        m[28] = body(110, 176)
        m[29] = body(255, 220, z=-85)
        m[37] = body(235, 195)
        self.assertIsNone(Foothold().poll(1, s, c, m))
        c[28]["hp"] = 22
        plan = Foothold()
        self.assertEqual(plan.poll(2, s, c, m)[0], DOWN)
        self.assertEqual(plan.poll(5, s, c, m)[0], RIGHT | DOWN)
        self.assertEqual(plan.poll(8, s, c, m)[0], RIGHT)
        self.assertIsNone(plan.poll(12, s, c, m))
        m[29]["world_x"] = 211
        self.assertIsNone(Foothold().poll(13, s, c, m))
