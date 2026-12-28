"""单人对徐晃的起招识别和撤销边界。只提供当前身体、脚点和座位状态。"""

import unittest
from copy import deepcopy

if __package__:
    from . import arena_axe, pgm
else:
    import arena_axe
    import pgm


class AxeGuardTest(unittest.TestCase):
    def setUp(self):
        self.guard = arena_axe.Guard()
        self.player = dict(character_id=6, position_valid=True, panel_closed=True, weapon_id_hint="0x024F")
        self.state = dict(chapter_signal=8, players={1: self.player}, enemies=[])
        self.hero = dict(role=6, form=6, hp=100)
        self.boss = dict(role=39, form=39, hp=800)
        self.combat = {36: self.hero, 28: self.boss}
        self.me = dict(world_x=150, world_y=190, vertical_offset=0, mode=2)
        self.enemy = dict(self.me, world_x=465, world_y=185)
        self.motion = {36: self.me, 28: self.enemy}

    def read(self, f):
        args = self.state, self.combat, self.motion
        before = deepcopy(args)
        answer = self.guard.decide(f, *args)
        self.assertEqual(before, args)
        if answer is not None:
            key, label = answer
            self.assertTrue(label)
            self.assertIn(key, (pgm.UP, pgm.DOWN, 0))
            return key

    def raise_axe(self, f=1):
        self.enemy["mode"] = 2
        self.assertIsNone(self.read(f - 1))
        self.enemy["mode"] = 3
        return self.read(f)

    def test_outside_screen_windup_move_wait_release(self):
        self.assertEqual(self.raise_axe(), pgm.DOWN)
        self.me["world_y"] = 214
        self.enemy["vertical_offset"] = -60
        self.assertEqual(self.read(2), pgm.DOWN)
        self.me["world_y"] = 215
        self.assertEqual(self.read(3), 0)
        self.enemy.update(world_x=300, vertical_offset=0)
        self.assertEqual(self.read(4), 0)
        self.enemy["mode"] = 2
        self.assertIsNone(self.read(5))

    def test_upper_exit_and_different_enemy_slot(self):
        self.me.update(world_x=330, world_y=208)
        self.enemy.update(world_x=120, world_y=213)
        self.motion[31] = self.motion.pop(28)
        self.combat[31] = self.combat.pop(28)
        self.assertEqual(self.raise_axe(), pgm.UP)

    def test_only_medium_to_long_aligned_windups(self):
        for dx, dy, expected in (
            (139, -1, None),
            (140, -16, pgm.DOWN),
            (330, -1, pgm.DOWN),
            (331, -1, None),
            (200, -17, None),
            (200, 17, None),
        ):
            with self.subTest(dx=dx, dy=dy):
                self.enemy.update(world_x=self.me["world_x"] + dx, world_y=self.me["world_y"] + dy)
                self.assertEqual(self.raise_axe(), expected)

    def test_no_crossing_attack_line_at_walls(self):
        for y, by in ((230, 222), (155, 160)):
            self.me["world_y"] = y
            self.enemy["world_y"] = by
            self.assertIsNone(self.raise_axe())

    def test_late_or_discontinuous_observation(self):
        self.enemy["mode"] = 3
        self.assertIsNone(self.read(0))
        self.assertIsNone(self.read(1))
        self.assertEqual(self.raise_axe(3), pgm.DOWN)
        self.assertIsNone(self.read(5))
        self.assertIsNone(self.read(6))

    def test_not_airborne_or_replaced_during_windup(self):
        for key, value in (("vertical_offset", -2), ("world_x", 450), ("world_y", 192)):
            with self.subTest(key=key):
                self.enemy.update(mode=2, world_x=465, world_y=185, vertical_offset=0)
                self.assertIsNone(self.read(0))
                self.enemy.update(mode=3)
                self.enemy[key] = value
                self.assertIsNone(self.read(1))

    def test_stalled_move_stops_at_six(self):
        self.assertEqual(self.raise_axe(), pgm.DOWN)
        self.assertEqual([self.read(f) for f in range(2, 8)], [pgm.DOWN] * 5 + [None])

    def test_motion_cap_not_reset_by_tiny_oscillations(self):
        self.raise_axe()
        for f in range(2, 28):
            self.me["world_y"] = 190 + f % 2
            self.assertEqual(self.read(f), pgm.DOWN)
        self.assertIsNone(self.read(28))

    def test_expiry_also_applies_to_explicit_wait(self):
        self.raise_axe()
        self.me["world_y"] = 220
        self.assertTrue(all(self.read(f) == 0 for f in range(2, 97)))
        self.assertIsNone(self.read(97))

    def test_double_encounter_disabled_without_second_sprite(self):
        self.guard = arena_axe.Guard(paired=True)
        self.assertIsNone(self.raise_axe())

    def test_xu_chu_in_same_spot_is_not_a_duplicate(self):
        self.assertEqual(self.raise_axe(), pgm.DOWN)
        self.combat[29] = dict(role=31, form=31, hp=800)
        self.motion[29] = dict(self.enemy)
        self.assertIsNone(self.read(2))
        self.combat.pop(29)
        self.motion.pop(29)
        self.assertIsNone(self.raise_axe(4))

    def test_changing_body_or_health_releases_direction(self):
        for actor, key, value in (
            (self.hero, "hp", 80),
            (self.boss, "hp", 0),
            (self.hero, "form", 31),
            (self.me, "mode", 8),
            (self.me, "vertical_offset", -10),
            (self.player, "weapon_id_hint", "0x024E"),
            (self.boss, "form", 30),
        ):
            with self.subTest(key=key, value=value):
                self.assertEqual(self.raise_axe(), pgm.DOWN)
                prior = actor[key]
                actor[key] = value
                self.assertIsNone(self.read(2))
                actor[key] = prior

    def test_menu_missing_reading_and_other_seat(self):
        self.player["open_panel"] = "items"
        self.assertIsNone(self.raise_axe())
        self.player.pop("open_panel")
        self.state["players"][2] = dict(self.player)
        self.assertIsNone(self.raise_axe())
        del self.state["players"][2]
        self.enemy.pop("world_x")
        self.assertIsNone(self.raise_axe())
