"""用合成的单人场景检查牛金、周泰的近身防守。"""

import unittest
from copy import deepcopy

if __package__:
    from . import arena_guard, pgm
else:
    import arena_guard
    import pgm


class GuardTest(unittest.TestCase):
    def setUp(self):
        self.guard = arena_guard.Guard()
        self.player = dict(character_id=2, position_valid=True, panel_closed=True, weapon_id_hint="0x0242")
        self.foe = dict(slot=1, shape=0x2B1574)
        self.state = dict(chapter_signal=8, players={1: self.player}, enemies=[self.foe])
        self.combat = {36: dict(role=2, form=2, hp=100), 28: dict(role=30, form=30, hp=800)}
        self.me = dict(world_x=190, world_y=190, mode=2, vertical_offset=0)
        self.target = dict(self.me, world_x=212, mode=3)
        self.motion = {36: self.me, 28: self.target}

    def read(self, frame):
        observation = self.state, self.combat, self.motion
        snapshot = deepcopy(observation)
        result = self.guard.decide(frame, *observation)
        self.assertEqual(observation, snapshot)
        if result is not None:
            key, reason = result
            self.assertTrue(reason)
            self.assertIn(key, (0, pgm.UP, pgm.DOWN, pgm.C | pgm.LEFT, pgm.C | pgm.RIGHT, pgm.UP | pgm.A))
            return key

    def test_short_block_and_release(self):
        self.assertEqual([self.read(f) for f in range(10)], [pgm.RIGHT | pgm.C] * 9 + [0])

    def test_returning_hook_changes_side(self):
        self.foe["shape"] = 0x2A7CD9
        self.assertEqual(self.read(0), pgm.LEFT | pgm.C)
        self.target["world_x"] = 170
        self.assertEqual(self.read(10), pgm.RIGHT | pgm.C)

    def test_farther_hook_leaves_the_lane(self):
        self.foe["shape"] = 0x2A7CD9
        self.target["world_x"] = 219
        self.assertEqual(self.read(1), pgm.DOWN)
        self.me["world_y"] = 215
        self.assertEqual(self.read(2), 0)
        self.me["world_y"] = 222
        self.assertIsNone(self.read(3))

    def test_block_stops_on_injury(self):
        self.read(1)
        self.combat[36]["hp"] -= 1
        self.me["mode"] = 8
        self.assertIsNone(self.read(2))
        self.me["mode"] = 2
        self.target["mode"] = 2
        self.assertIsNone(self.read(3))

    def test_spear_user_can_punish_landing(self):
        self.foe["shape"] = 0x2A6393
        self.assertIsNone(self.read(1))
        self.player["weapon_id_hint"] = "0x0243"
        self.assertEqual(self.read(2), pgm.DOWN)

    def test_zhou_tai_rise_requires_consecutive_low_frames(self):
        self.combat[28].update(role=36, form=36)
        self.foe["shape"] = 0x34D7FA
        self.target.update(mode=8, vertical_offset=-18)
        self.assertEqual([self.read(f) for f in range(4)], [None, None, None, pgm.DOWN])
        self.assertIsNone(self.read(8))
        self.target["vertical_offset"] = -28
        self.assertIsNone(self.read(9))

    def test_pair_near_attack_wins_over_distant_one(self):
        self.target["world_x"] = 360
        self.state["enemies"].append(dict(slot=2, shape=0x3514BE))
        self.motion[29] = dict(self.me, world_x=145, world_y=202, mode=3)
        self.combat[29] = dict(role=36, form=36, hp=400)
        self.assertEqual(self.read(1), pgm.UP)
        self.combat[29].update(role=30, form=30)
        self.assertIsNone(self.read(2))

    def test_hook_lift_is_opt_in_and_single_enemy_only(self):
        self.foe["shape"] = 0x2A6D52
        self.assertEqual([self.read(f) for f in range(4)], [pgm.DOWN] * 4)
        self.guard = arena_guard.Guard(try_lift=True)
        self.assertEqual([self.read(f) for f in range(6)], [pgm.DOWN] * 3 + [pgm.UP | pgm.A] * 3)
        self.motion[29] = dict(self.me, world_x=400)
        self.combat[29] = dict(role=36, form=36, hp=400)
        self.assertEqual([self.read(f) for f in range(6, 10)], [pgm.DOWN] * 4)

    def test_edge_sighting_expires_even_while_bodies_move(self):
        self.state["enemies"] = []
        self.assertIsNone(self.read(0))
        self.state["edge_attacks"] = [self.foe]
        self.assertEqual(self.read(1), pgm.RIGHT | pgm.C)
        self.state["edge_attacks"] = []
        for frame in range(2, 98):
            self.target["world_x"] = 230 + frame % 2
            self.assertIsNotNone(self.read(frame))
        self.assertIsNone(self.read(98))

    def test_stationary_contact_expires(self):
        self.target.update(world_x=330, world_y=214)
        self.assertTrue(all(self.read(f) == 0 for f in range(90)))
        self.assertIsNone(self.read(90))

    def test_short_screen_shake_never_starts_block(self):
        self.target["mode"] = 2
        self.assertIsNone(self.read(0))
        self.target["mode"] = 3
        self.state.update(pause_combat=True, camera=dict(y=65535))
        self.player["position_valid"] = False
        self.assertEqual([self.read(f) for f in (1, 2, 3)], [pgm.DOWN, pgm.DOWN, None])

    def test_no_input_outside_single_seat_live_combat(self):
        for change in (
            dict(chapter_signal=3),
            dict(players={1: self.player, 2: self.player}),
            dict(prompt="continue"),
            dict(transition=True),
            dict(position_suspended=True),
        ):
            state = dict(self.state, **change)
            with self.subTest(change=change):
                self.assertIsNone(self.guard.decide(0, state, self.combat, self.motion))
        self.player["open_panel"] = "items"
        self.assertIsNone(self.read(1))
        self.player.pop("open_panel")
        self.combat[36]["form"] = 31
        self.assertIsNone(self.read(2))

    def test_missing_data_dead_or_unrelated_bodies(self):
        self.motion[28].pop("vertical_offset")
        self.assertIsNone(self.read(0))
        self.motion[28]["vertical_offset"] = 0
        self.combat[28].update(role=39, form=39)
        self.assertIsNone(self.read(1))
        self.combat[28].update(role=30, form=30, hp=0)
        self.assertIsNone(self.read(2))
        self.combat[28]["hp"] = 100
        self.combat[37] = dict(self.combat[36])
        self.assertIsNone(self.read(3))
