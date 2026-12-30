"""Regression checks for facing and avoiding spear charges at the Nanjun gate."""
import unittest

if __package__:
    from .close_guard import CloseGuard
    from .live_duo import Controller
    from .live_throw import LOTUS
    from .pgm import A, UP, DOWN
    from .test_live_tactics import body, scene
else:
    from close_guard import CloseGuard
    from live_duo import Controller
    from live_throw import LOTUS
    from pgm import A, UP, DOWN
    from test_live_tactics import body, scene


def attack(distance=220, gap=8):
    s, c, m = scene(seat=2)
    s.update(chapter=5, chapter_signal=7, phase_byte=0, section_signal=0)
    p = s["players"][2]
    p.update(hp_pixels=27, gauge_full=0, weapon_id_hint="0x0243")
    s["sprites"][1][5] = int(distance > 0)
    s["enemies"][0].update(center_x=p["center_x"]+distance, lane_y=p["lane_y"]+gap)
    c[37].update(hp=27)
    c[28] = dict(role=58, hp=55, form=58)
    m[28] = body(m[37]["world_x"]+distance, m[37]["world_y"]+gap, mode=3)
    s["drops"] = [dict(item_id=LOTUS, kind="inventory", center_x=101, lane_y=159)]
    return s, c, m


class Front(unittest.TestCase):
    def test_both_sides_and_all_seats_can_read_the_same_lane(self):
        guard = CloseGuard()
        self.assertIsNone(guard.spear_lane(body(100, 178)))
        for slot, seat in ((28, 1), (30, 2), (32, 3), (35, 4)):
            for direction in (-1, 1):
                s, c, m = attack(110*direction, -9)
                c[slot], m[slot] = c.pop(28), m.pop(28)
                c[35+seat], m[35+seat] = c.pop(37), m.pop(37)
                s["enemies"][0].update(slot=slot-27)
                guard.observe(2, s, c, m)
                self.assertEqual(guard.spear_lane(m[35+seat]), -9)
                s["sprites"][1][5] ^= 1
                guard.observe(3, s, c, m)
                self.assertIsNone(guard.spear_lane(m[35+seat]))

    def test_waits_for_visible_live_grounded_attacker(self):
        for case in ("role", "lifted", "gone", "faded", "travel", "wide", "wait", "blank"):
            with self.subTest(case=case):
                s, c, m = attack()
                if case == "role":
                    c[28]["role"] = 59
                elif case == "lifted":
                    m[28]["vertical_offset"] = -4
                elif case == "gone":
                    c[28]["hp"] = 0
                elif case == "faded":
                    s["enemies"].clear()
                elif case == "travel":
                    m[28]["world_x"] += 64
                elif case == "wide":
                    m[28]["world_y"] += 28
                elif case == "wait":
                    m[28]["mode"] = 2
                elif case == "blank":
                    m[37]["world_x"] = None
                guard = CloseGuard()
                guard.observe(5, s, c, m)
                self.assertIsNone(guard.spear_lane(m[37]))

    def test_wounded_spear_may_interrupt_a_nearly_defeated_attacker(self):
        for hp, gap, rival, key in ((23, -25, 7, A), (24, 96, 10, A), (24, 97, 10, DOWN),
                                    (25, -25, 7, DOWN), (23, -25, 11, DOWN)):
            with self.subTest(hp=hp, gap=gap, rival=rival):
                s, c, m = attack(gap, -19)
                c[37]["hp"], c[28]["hp"] = hp, rival
                self.assertEqual(Controller().decide(1, s, c, m), (0, key))

    def test_leave_lane_before_contact_then_pick_up_when_clear(self):
        for dy, key in ((8, UP), (0, UP), (-8, DOWN)):
            s, c, m = attack(gap=dy)
            ai = Controller()
            self.assertEqual(ai.decide(1, s, c, m), (0, key))
            self.assertIn("错开长枪", ai.label)
            s["enemies"].clear()
            c[28]["hp"] = 0
            ai.decide(2, s, c, m)
            self.assertIn("分配拾取", ai.label)

    def test_dont_route_to_pickups_through_hit_stun(self):
        s, c, m = attack()
        m[37]["mode"] = 8
        ai = Controller()
        ai.decide(5, s, c, m)
        self.assertNotIn("分配拾取", ai.label)
        self.assertNotIn("错开长枪", ai.label)

    def test_preserve_other_players_and_route_decisions(self):
        for case in ("team", "another", "extra", "map", "boss", "prompt", "plan", "recruit"):
            with self.subTest(case=case):
                s, c, m = attack()
                if case in ("team", "another"):
                    c[36 if case == "team" else 39] = dict(hp=10)
                elif case == "extra":
                    s["players"][2]["lives_with_current"] = 2
                elif case == "map":
                    s["phase_byte"] = 4
                elif case == "boss":
                    s["boss"] = dict(name="周泰", slot=4, hp_pixels=64)
                elif case == "prompt":
                    s["prompt"] = "dialogue"
                elif case == "plan":
                    s["chapter_signal"] = 5
                ai = Controller(recruit_zhang_he=case == "recruit")
                ai.decide(3, s, c, m)
                self.assertNotIn("错开长枪", ai.label)


if __name__ == "__main__":
    unittest.main()
