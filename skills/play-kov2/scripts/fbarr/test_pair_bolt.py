"""Nanjun bolt and physical path tests for a last-life duo."""
import unittest

if __package__:
    from .live_zhoutai import BoltPass
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .reactions import gate_bolts
else:
    from live_zhoutai import BoltPass
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from reactions import gate_bolts


class PairBoltTest(unittest.TestCase):
    def setUp(self):
        self.guard = BoltPass()
        self.frame = 0
        self.fan = dict(character_id=5, weapon_id_hint="0x024C", lives_with_current=1, hp_pixels=50,
                        panel_closed=True, position_valid=True, center_x=286, lane_y=157)
        self.spear = dict(character_id=11, weapon_id_hint="0x0243", lives_with_current=1, hp_pixels=11,
                          panel_closed=True, position_valid=True, center_x=321, lane_y=181)
        self.bolt = [30, 123, 64, 9, 8, 0, 0x77EE0C]
        self.s = dict(chapter=5, chapter_signal=7, phase_byte=0, section_signal=0, sprites=[self.bolt],
                      players={1: self.fan, 2: self.spear})
        self.c = {36: dict(role=5, form=5, hp=50), 37: dict(role=13, form=13, hp=11)}
        self.m = {k: dict(world_x=x, world_y=y, mode=2, vertical_offset=0)
                  for k, x, y in ((36, 829, 188), (37, 866, 212))}

    def dodge(self, keys=(RIGHT, RIGHT)):
        self.frame += 1
        return self.guard.poll(self.frame, self.s, self.c, self.m, keys)

    def test_shared_tip_and_lane_are_not_the_shadow(self):
        shot, = gate_bolts(self.s)
        self.assertEqual((94, 155, 192), (shot.front, shot.lane, shot.distance(self.fan)))
        self.assertIsNone(shot.distance(self.spear))
        self.assertEqual(self.dodge(), (1, RIGHT | UP))
        self.bolt[0] = 226
        self.assertIsNone(self.dodge())
        self.bolt[:2] = 30, 188
        self.assertIsNone(self.dodge())
        self.bolt[:] = [30, 123, 64, 5, 8, 2, 0x7F03A3]
        self.assertFalse(list(gate_bolts(self.s)))

    def test_follow_the_real_shot_direction_and_seat(self):
        self.bolt[0], self.bolt[5] = 370, 1
        self.assertEqual(self.dodge(), (1, RIGHT | UP))
        self.bolt[1] = 149
        self.assertEqual(self.dodge(), (2, RIGHT | DOWN))
        self.bolt[0] = 310
        self.assertIsNone(self.dodge())
        self.bolt[0], self.bolt[5] = 0, 0
        self.assertIsNone(self.dodge())

    def test_every_step_rechecks_approach_and_proposed_return(self):
        self.fan["lane_y"] = 137
        self.assertIsNone(self.dodge())
        self.fan["lane_y"] = 157
        self.assertEqual(self.dodge(), (1, RIGHT | UP))
        self.bolt[0] += 7
        self.fan["lane_y"] = 137
        self.assertEqual(self.dodge((RIGHT | DOWN, RIGHT)), (1, RIGHT | UP))
        self.assertIsNone(self.dodge((RIGHT | DOWN, RIGHT)))
        # At 34px, a same-direction bolt passes before the six-pixel
        # margin closes. An incoming bolt crosses even sooner.
        self.fan["lane_y"] = 157
        self.bolt[0] = 181
        self.assertEqual(self.dodge(), (1, RIGHT | UP))
        self.fan["lane_y"] = 137
        self.bolt[0] = 188
        self.assertIsNone(self.dodge((RIGHT | DOWN, RIGHT)))
        self.bolt[0], self.bolt[5] = 335, 1
        self.assertIsNone(self.dodge((RIGHT | DOWN, RIGHT)))
        self.s["sprites"].clear()
        self.fan["lane_y"] = 157
        self.assertIsNone(self.dodge())

    def test_leave_battle_and_other_action_owners_alone(self):
        for key in (A, B, C, D, 0, LEFT, RIGHT | C):
            self.assertIsNone(self.dodge((key, RIGHT)))
            self.assertIsNone(self.dodge((RIGHT, key)))
        for box, k, new in (
                (self.s, "chapter_signal", 5), (self.s, "phase_byte", 1), (self.s, "section_signal", 1),
                (self.s, "pause_combat", True), (self.s, "drops", [{}]), (self.s, "boss", {"name": "周泰"}),
                (self.s, "chests", [{}]), (self.c, 35, {"hp": 3}), (self.c, 38, {"hp": 17}),
                (self.c[36], "hp", 0), (self.c[37], "form", 41), (self.fan, "open_panel", True),
                (self.spear, "weapon_id_hint", "0x0242"), (self.fan, "lives_with_current", 2),
                (self.m[36], "mode", 8), (self.m[37], "vertical_offset", -8), (self.fan, "center_x", None),
                (self.fan, "position_valid", False), (self.spear, "panel_closed", False),
                (self.spear, "lane_y", 154), (self.s, "sprites", [self.bolt, self.bolt])):
            with self.subTest(key=k, new=new):
                present, old = k in box, box.get(k)
                box[k] = new
                self.assertIsNone(self.dodge())
                if present:
                    box[k] = old
                else:
                    del box[k]
        self.s["players"].pop(1)
        self.assertIsNone(self.dodge())


if __name__ == "__main__":
    unittest.main()
