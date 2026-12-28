"""First B needs a fresh spear and the same airborne Zuo Ci. Attack is a separate decision."""

import unittest

if __package__:
    from .arena_panel import Panel, feature, scan
    from .arena_policy import validate
    from .pgm import A, B
else:
    from arena_panel import Panel, feature, scan
    from arena_policy import validate
    from pgm import A, B


class SunJump(unittest.TestCase):
    def setUp(self):
        self.p = dict(
            character_id=8,
            lives_with_current=1,
            position_valid=True,
            gauge_full=3,
            weapon_id_hint="0x0254",
            panel_closed=True,
            open_panel=None,
            form_hint=None,
        )
        self.s = dict(chapter_signal=8, players={1: self.p})
        self.c = {36: dict(role=9, form=9, hp=128), 28: dict(role=44, form=44, hp=704)}
        self.m = {
            k: dict(world_x=x, world_y=y, mode=2, vertical_offset=z, attack_group=0)
            for k, x, y, z in ((36, 160, 180, 0), (28, 288, 195, -85))
        }
        self.key = feature(*scan(self.c, self.m, (28,)), self.p)
        self.row = [*self.key, "原地跳"]
        self.panel = Panel(8, validate([self.row], 8, False))

    def press(self, f):
        return self.panel.decide(f, self.s, self.c, self.m, (28,))[0]

    def test_jump_does_not_include_an_attack(self):
        self.assertEqual([self.press(f) for f in range(19)], [0, 0] + [B] * 4 + [0] * 13)
        self.assertFalse(self.panel.active)
        self.m[36].update(vertical_offset=-42)
        fresh = feature(*scan(self.c, self.m, (28,)), self.p)
        self.panel.choices[fresh] = "点按"
        self.assertEqual(self.press(19), A)

    def test_jump_under_new_weapon_cancels_before_takeoff(self):
        self.assertFalse(self.press(0) or self.press(1))
        self.p["weapon_id_hint"] = None
        self.assertFalse(self.press(2))
        self.assertFalse(self.panel.active)

    def test_airborne_target_must_still_be_present(self):
        self.assertFalse(self.press(0) or self.press(1))
        self.m[28]["vertical_offset"] = 0
        self.assertFalse(self.press(2))
        self.assertFalse(self.panel.active)

    def test_jump_not_accepted_for_other_cases(self):
        for index, value in ((0, None), (0, "0x0255"), (7, -20), (6, 8), (10, 23), (15, 0)):
            with self.subTest(index=index):
                row = self.row[:]
                row[index] = value
                with self.assertRaises(ValueError):
                    validate([row], 8, False)
