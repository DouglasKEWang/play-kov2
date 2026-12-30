"""Offline close-defense and protected meter checks on the Xinye route."""
import unittest
from unittest.mock import patch

if __package__:
    from . import live_duo, live_xinye_cover as cover, pgm
    from .test_live_duo import pair
    from .reactions import Threat
else:
    import live_duo
    import live_xinye_cover as cover
    import pgm
    from test_live_duo import pair
    from reactions import Threat


class XinyeSweep(unittest.TestCase):
    def setUp(self):
        self.party = {1: dict(sprite_index=0, center_x=260, lane_y=160),
                      2: dict(sprite_index=1, center_x=250, lane_y=172)}
        self.s = dict(chapter=2, phase_byte=5, section_signal=2, players=self.party,
                      sprites=[[236, 94, 48, 66, 17, 1, 0],
                               [226, 106, 48, 66, 18, 1, 0],
                               [322, 103, 96, 67, 16, 1, 0x4EAAD2]])
        self.key = pgm.RIGHT | pgm.C
        self.source = Threat("弓兵横扫", 370, 162, True, 15, 130)
        self.pulses = {i: (6, self.source, self.key, 18) for i in self.party}

    def turn(self, f=6, pads=None):
        return cover.turn_for_sweep(f, self.s, self.party, self.pulses, pads or (self.key, self.key))

    def test_once_per_seat_keeping_the_following_guard(self):
        self.assertEqual(self.turn(), (pgm.RIGHT, pgm.RIGHT))
        self.assertEqual(self.turn(7), (self.key, self.key))
        self.s["sprites"][0][5] = 0
        self.assertEqual(self.turn(), (self.key, pgm.RIGHT))
        self.assertEqual(self.turn(pads=(self.key, pgm.B)), (self.key, pgm.B))

    def test_do_not_delay_point_blank_or_late_guards(self):
        self.party[1]["center_x"] = 290
        self.assertEqual(self.turn(), (self.key, pgm.RIGHT))
        self.s["sprites"][2][6] = 0x4EAC68
        self.assertEqual(self.turn(), (self.key, self.key))

    def test_dont_touch_other_guards_or_unsafe_state(self):
        self.pulses[1] = 6, Threat("骑兵冲刺", 370, 162, True, 20, 112), self.key, 18
        self.assertEqual(self.turn(), (self.key, pgm.RIGHT))
        self.party[2]["open_panel"] = True
        self.assertEqual(self.turn(), (self.key, self.key))
        self.party[2]["open_panel"] = False
        self.s["phase_byte"] = 0
        self.assertEqual(self.turn(), (self.key, self.key))


class XinyeBomb(unittest.TestCase):
    def setUp(self):
        self.party = {1: dict(lane_y=180), 2: dict(lane_y=161)}
        self.motion = {36: dict(world_x=170, world_y=197, mode=2, vertical_offset=0),
                       37: dict(world_x=184, world_y=213, mode=2, vertical_offset=0)}
        self.state = dict(chapter=2, phase_byte=0, section_signal=1, players=self.party,
                          camera=dict(x=98, y=27), sprites=[
                              [102, 119, 32, 19, 26, 0, 0x4F2F0A],
                              [102, 177, 32, 10, 8, 2, 0x4F4CFD]])

    def poll(self, avoid=None, busy=()):
        avoid = {} if avoid is None else avoid
        cover.avoid_bomb(self.state, self.party, self.motion, avoid, busy, {})
        return avoid

    def test_do_not_push_past_armory_loot(self):
        self.state["section_signal"] = 0
        self.assertFalse(self.poll())

    def test_use_ground_shadow_and_camera_not_fixed_screen_coordinates(self):
        expected = {1: pgm.UP | pgm.RIGHT, 2: pgm.DOWN | pgm.RIGHT}
        self.assertEqual(self.poll(), expected)
        for sprite in self.state["sprites"]:
            sprite[0] += 65
        self.state["camera"]["x"] -= 65
        self.assertEqual(self.poll(), expected)
        self.state["sprites"][1][0] += 9
        self.assertFalse(self.poll())

    def test_falling_object_alone_shadow_alone_and_unrelated_sprites_do_nothing(self):
        sprites = self.state["sprites"]
        for rows in (sprites[:1], sprites[1:], [sprites[0], [102, 177, 32, 10, 8, 2, 999]]):
            self.state["sprites"] = rows
            self.assertFalse(self.poll())

    def test_existing_guards_motion_and_menus_take_priority(self):
        self.assertEqual(self.poll({1: 0}, busy={2}), {1: 0})
        self.motion[36]["mode"] = 8
        self.motion[37]["vertical_offset"] = -18
        self.assertFalse(self.poll())
        self.setUp()
        self.party[2]["open_panel"] = "items"
        self.assertFalse(self.poll())
        self.party[2]["open_panel"] = None
        self.state["chapter"] = 3
        self.assertFalse(self.poll())


class XinyePressure(unittest.TestCase):
    def setUp(self):
        self.ai = live_duo.Controller()
        self.s, self.c, self.m = pair()
        self.s.update(chapter=2, chapter_signal=2, phase_byte=5, section_signal=2,
                      camera={"x": 0, "y": 0}, boss=None, second_boss=None, prompt=None)
        self.s["players"][1].update(center_x=133, lane_y=162, gauge_full=3,
                                    sprite_index=0, hp_pixels=13)
        self.s["sprites"] = [[0, 80, 80, 64, 4, 0, 123]]
        self.c[36] = dict(role=5, form=5, hp=13)
        self.m[36] = dict(world_x=133, world_y=162, mode=2, vertical_offset=0)
        self.s["enemies"] = []
        for i, x in enumerate((73, 169, 235), 1):
            self.s["enemies"].append(dict(slot=i, center_x=x, lane_y=165, is_boss=False,
                                          xywh=(x-12, 110, 24, 56)))
            self.c[27+i] = dict(role=53, form=53, hp=56)
            self.m[27+i] = dict(world_x=x, world_y=165, mode=2, vertical_offset=0)

    def keys(self, f=1):
        with patch.object(self.ai.guard, "poll", return_value={}), \
                patch.object(self.ai.tactics, "poll", return_value={}), \
                patch.object(self.ai, "_ordinary", return_value=(pgm.RIGHT, pgm.LEFT)):
            return self.ai.decide(f, self.s, self.c, self.m)

    def test_ordinary_kongming_protects_a_surrounded_pair_without_using_the_other_pad(self):
        self.assertEqual([self.keys(i) for i in range(4)], [(pgm.LEFT, pgm.LEFT)] * 4)
        self.assertEqual(self.keys(4), (pgm.RIGHT | pgm.B, pgm.LEFT))

    def test_do_not_spend_in_the_first_alley(self):
        self.s["section_signal"] = 1
        self.assertEqual(self.keys(), (pgm.RIGHT, pgm.LEFT))

    def test_keep_two_bars_and_require_a_real_group(self):
        self.s["players"][1]["gauge_full"] = 2
        self.assertEqual(self.keys(), (pgm.RIGHT, pgm.LEFT))
        self.s["players"][1]["gauge_full"] = 3
        self.s["enemies"].pop()
        self.assertEqual(self.keys(2), (pgm.RIGHT, pgm.LEFT))

    def test_stop_before_b_when_the_third_bar_or_threat_disappears(self):
        for i in range(4):
            self.keys(i)
        self.s["players"][1]["gauge_full"] = 2
        self.assertFalse(self.keys(4)[0] & pgm.B)


if __name__ == "__main__":
    unittest.main()
