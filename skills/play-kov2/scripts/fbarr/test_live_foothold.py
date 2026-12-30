"""Recover the right-hand route under the first archer without diverting a party."""
import unittest

if __package__:
    from .live_foothold import Foothold
    from .pgm import A, RIGHT, UP, DOWN
    from .test_live_tactics import body, scene
else:
    from live_foothold import Foothold
    from pgm import A, RIGHT, UP, DOWN
    from test_live_tactics import body, scene


def weak():
    s, c, m = scene(seat=2)
    s.update(chapter=6, chapter_signal=6, section_signal=7, enemies=[])
    s["players"][2].update(gauge_full=0, weapon_id_hint="0x0243", hp_pixels=12)
    c[37]["hp"] = 12
    for k, role, x in ((28, 58, 70), (29, 58, 460), (30, 60, 65513)):
        c[k] = dict(role=role, form=role, hp=49)
        m[k] = body(x, 180, mode=1)
    return s, c, m


def storehouse():
    s, c, m = weak()
    s.update(phase_byte=7, section_signal=0, timer_hint=10)
    s["sprites"] += [[42, -14, 256, 80, 19, 0, 0x71F004], [155, 147, 64, 32, 8, 0, 0x779E43]]
    c[28] = dict(role=57, form=57, hp=5)
    m[28] = body(381, 186, mode=8, z=158)
    return s, c, m


class Route(unittest.TestCase):
    def test_rear_archer_has_a_bounded_window_and_needs_both_escorts(self):
        s, c, m = weak()
        a = Foothold()
        self.assertEqual(a.poll(10, s, c, m)[0], RIGHT | UP)
        self.assertIsNone(a.poll(61, s, c, m))
        c[29]["hp"] = 0
        self.assertIsNone(Foothold().poll(61, s, c, m))

    def test_never_act_for_another_fight_or_another_player(self):
        for case in ("wrong", "other", "spawn", "menu", "gap", "hurt", "companion", "healed", "boss"):
            with self.subTest(case=case):
                s, c, m = weak()
                if case == "wrong":
                    s["chapter_signal"] = 5
                elif case == "other":
                    c[37]["role"] = 26
                elif case == "spawn":
                    s["players"][2]["lives_with_current"] = 2
                elif case == "menu":
                    s["players"][2]["open_panel"] = "items"
                elif case == "gap":
                    s["position_suspended"] = True
                elif case == "hurt":
                    m[37]["mode"] = 8
                elif case == "companion":
                    c[36] = dict(role=5, form=5, hp=42)
                elif case == "healed":
                    c[37]["hp"] = 32
                elif case == "boss":
                    s["boss"] = dict(name="孟优")
                self.assertIsNone(Foothold().poll(12, s, c, m))

    def test_collect_on_live_drop_and_exit_before_timeout(self):
        s, c, m = storehouse()
        plan = Foothold()
        self.assertEqual(plan.poll(100, s, c, m)[0], A)
        self.assertEqual(plan.poll(104, s, c, m)[0], 0)
        s["drops"] = [dict(kind="score", observed_score=60000, center_x=177, lane_y=174)]
        self.assertEqual(plan.poll(120, s, c, m)[0], RIGHT)
        m[37]["world_x"] = 177
        self.assertEqual(plan.poll(127, s, c, m)[0], A)
        s["timer_hint"] = 4
        self.assertTrue(plan.poll(139, s, c, m)[0] & UP)
        m[37]["world_x"] = 92
        self.assertEqual(plan.poll(147, s, c, m)[0], UP)

    def test_leave_the_guard_and_unknown_rooms_to_the_combat_controller(self):
        s, c, m = storehouse()
        m[28]["vertical_offset"] = -14
        self.assertIsNone(Foothold().poll(21, s, c, m))
        m[28]["vertical_offset"] = 144
        s["sprites"].pop(-2)
        self.assertIsNone(Foothold().poll(22, s, c, m))

    def test_dormant_soldiers_only_on_return_and_stop_when_they_move(self):
        s, c, m = storehouse()
        s["timer_hint"] = 4
        plan = Foothold()
        plan.poll(111, s, c, m)
        s["phase_byte"] = 0
        for k in (28, 29):
            c[k] = dict(role=50, form=50, hp=69)
            m[k] = body(284, 226, mode=0)
        self.assertEqual(plan.poll(184, s, c, m)[0], RIGHT)
        self.assertIsNone(Foothold().poll(184, s, c, m))
        m[29]["mode"] = 2
        self.assertIsNone(plan.poll(185, s, c, m))

    def test_dodge_full_ranks_until_last_runner_slows(self):
        s, c, m = weak()
        s["section_signal"] = 0
        c[28].update(role=47, form=47)
        for k in range(29, 33):
            c[k] = dict(role=48, form=48, hp=72)
            m[k] = body(235, 184, mode=1)
        plan = Foothold()
        self.assertEqual(plan.poll(165, s, c, m)[0], DOWN)
        for k in range(29, 33):
            m[k]["mode"] = 2
        self.assertIsNone(plan.poll(195, s, c, m))
