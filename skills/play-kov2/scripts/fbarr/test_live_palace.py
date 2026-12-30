"""Only the last spear at the Nanjun gate may break contact this way."""
import unittest

if __package__:
    from .live_duo import Controller
    from .live_palace import flanked
    from .pgm import B, DOWN
    from .test_live_tactics import body, scene
else:
    from live_duo import Controller
    from live_palace import flanked
    from pgm import B, DOWN
    from test_live_tactics import body, scene


def stairs():
    s, c, m = scene(seat=2)
    s.update(chapter=5, chapter_signal=7, phase_byte=6, section_signal=3)
    s["players"][2].update(weapon_id_hint="0x0243", gauge_full=2)
    c[28] = dict(role=58, hp=53)
    c[35] = dict(role=60, hp=60)
    m[35] = body(13, 188, mode=3)
    return s, c, m


class Palace(unittest.TestCase):
    def test_hold_wheel_while_boxed_in_and_move_only_on_a_live_attack(self):
        s, c, m = stairs()
        ai = Controller()
        for mode, z, y, urgent in ((2, 0, 188, False), (3, -22, 188, False),
                                   (3, 0, 223, False), (3, 0, 188, True)):
            m[35] = body(13, y, mode=mode, z=z)
            self.assertTrue(flanked(s, c, m))
            self.assertEqual(flanked(s, c, m, attacking=True), urgent)
            self.assertFalse(list(ai.tactics._options(1, s, c, m, {2})))
        self.assertEqual(ai._ordinary(1, s, c, s["players"], s["enemies"], {}, m), (0, DOWN))
        self.assertIn("两侧", ai.label)

    def test_wrong_scene_incomplete_data_and_second_player_are_not_opportunities(self):
        for case in ("backup", "wrong_form", "other_hero", "ally", "panel", "seat", "missing",
                     "distant", "same_side", "not_alive", "different", "rising", "other_room",
                     "boss", "no_weapon", "bad_x", "lifted", "transition"):
            with self.subTest(case=case):
                s, c, m = stairs()
                p = s["players"][2]
                if case == "backup":
                    p.update(lives_with_current=2)
                elif case == "wrong_form":
                    c[37].update(form=2)
                elif case == "other_hero":
                    p.update(character_id=5)
                elif case == "ally":
                    c[36] = dict(hp=1)
                elif case == "panel":
                    p.update(open_panel="items")
                elif case == "seat":
                    s["players"][1] = p.copy()
                elif case == "missing":
                    del m[35]
                elif case == "distant":
                    m[28].update(world_x=500)
                elif case == "same_side":
                    m[35].update(world_x=220)
                elif case == "not_alive":
                    c[28].update(hp=0)
                elif case == "different":
                    c[35].update(role=37)
                elif case == "rising":
                    m[35].update(mode=6)
                elif case == "other_room":
                    s.update(section_signal=4)
                elif case == "boss":
                    s.update(boss=dict(name="黄盖"))
                elif case == "no_weapon":
                    p.update(weapon_id_hint=None)
                elif case == "bad_x":
                    m[28].update(world_x=None)
                elif case == "lifted":
                    m[37].update(vertical_offset=-20)
                elif case == "transition":
                    s.update(transition=True)
                self.assertFalse(flanked(s, c, m))

    def test_blades_use_the_existing_sweep_with_a_second_check_before_b(self):
        s, c, m = stairs()
        s.update(section_signal=4)
        s["players"][2].update(gauge_full=3)
        s["enemies"] = [dict(slot=k, is_boss=False) for k in (1, 2, 8)]
        for k, x in ((28, 207), (29, 240), (35, 280)):
            c[k], m[k] = dict(role=53, hp=80), body(x, 189)
        ai = Controller()
        self.assertEqual(ai._ordinary(1, s, c, s["players"], s["enemies"], {}, m), (0, DOWN))
        self.assertIn("日月双华", ai.label)
        m[35].update(world_x=60)
        for f in range(2, 11):
            pad = ai.sweep.poll(f, s, c, m, s["enemies"], seat=2, guarded={}, roles=(53,))
            self.assertFalse((pad or 0) & B)


if __name__ == "__main__":
    unittest.main()
