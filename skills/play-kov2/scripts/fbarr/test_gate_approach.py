"""Check that the Nanjun spear dodge chooses a traversable lane."""
import unittest

if __package__:
    from .live_duo import Controller
    from .pgm import A, DOWN, UP
    from .test_live_chain import scene
else:
    from live_duo import Controller
    from pgm import A, DOWN, UP
    from test_live_chain import scene


class Approach(unittest.TestCase):
    @staticmethod
    def dodge(hero, lane, *, section=0, hp=56, enemy=55, bars=1, gap=230,
              form=58, other=False, mode=3):
        s, c, m, p, e = scene(seat=2, target=58, gap=gap)
        s.update(chapter=5, chapter_signal=7, section_signal=section)
        p.update(lives_with_current=1, gauge_full=bars, panel_closed=True,
                 weapon_id_hint="0x0243", hp_pixels=hp)
        c[37]["hp"] = hp
        c[28].update(hp=enemy, form=form)
        m[37]["world_y"] = hero
        m[28].update(world_y=lane, mode=mode)
        if other:
            c[36] = dict(role=5, form=5, hp=44)
        ai = Controller()
        ai.chains.begin(0, s, c, m)
        ai.special.begin(0, s, c, m)
        ai.guard.close.bodies = [(1, 58, m[28], 0x4D2A6E, True)]
        avoid = {}
        ai._ordinary(0, s, c, s["players"], [e], avoid, m)
        return avoid.get(2)

    def test_same_lane_near_upper_edge(self):
        self.assertEqual(self.dodge(174, 174), DOWN)
        self.assertEqual(self.dodge(168, 168), DOWN)
        self.assertEqual(self.dodge(177, 174), DOWN)

    def test_old_direction_when_above_lane_is_open(self):
        self.assertEqual(self.dodge(189, 189), UP)
        self.assertEqual(self.dodge(182, 188), UP)
        self.assertEqual(self.dodge(201, 200), DOWN)
        self.assertEqual(self.dodge(174, 174, section=1), UP)
        self.assertEqual(self.dodge(174, 174, form=53), UP)

    def test_keep_short_range_interrupt(self):
        self.assertEqual(self.dodge(174, 174, hp=16, enemy=10, bars=0, gap=85), A)

    def test_no_charge_or_other_survivor(self):
        self.assertIsNone(self.dodge(174, 174, mode=2))
        self.assertIsNone(self.dodge(174, 174, gap=248))
        self.assertIsNone(self.dodge(174, 174, other=True))
        self.assertIsNone(self.dodge(174, 195))
