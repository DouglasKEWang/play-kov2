"""普通孔明的临战选招、命中确认、追击及中断。"""

import unittest

if __package__:
    from . import arena_caster, pgm
else:
    import arena_caster
    import pgm


class CasterTest(unittest.TestCase):
    def setUp(self):
        self.caster = arena_caster.Caster()
        self.player = dict(
            character_id=5,
            panel_closed=True,
            position_valid=True,
            sprite_index=0,
            weapon_id_hint=arena_caster.FIRE,
            gauge_full=5,
            lives_with_current=1,
        )
        self.state = dict(
            chapter_signal=8,
            players={1: self.player},
            camera={"x": 0},
            sprites=[(110, 150, 48, 70, 0, 0, 1)],
        )
        self.combat = {36: dict(role=5, form=5, hp=92), 28: dict(role=30, form=30, hp=720)}
        self.me = dict(world_x=120, world_y=190, vertical_offset=0, mode=2)
        self.enemy = dict(self.me, world_x=172)
        self.motion = {36: self.me, 28: self.enemy}

    def pair(self):
        self.combat[29] = dict(role=36, form=36, hp=900)
        self.motion[29] = dict(self.enemy, world_x=190)

    def read(self, frame):
        answer = self.caster.decide(frame, self.state, self.combat, self.motion)
        if answer is not None:
            key, reason = answer
            self.assertTrue(reason)
            self.assertFalse(key & (pgm.D | pgm.START | pgm.COIN))
            return pgm.keymask(key)

    def paid_spell(self):
        self.assertEqual([self.read(f) for f in range(8)], [pgm.LEFT] * 4 + [pgm.RIGHT | pgm.B] * 4)
        self.player["gauge_full"] = 4
        self.assertEqual(self.read(8), 0)
        self.assertEqual((self.caster.tried, self.caster.paid), (1, 1))

    def test_face_and_camera_required(self):
        self.enemy["world_x"] = 68
        self.assertIsNone(self.read(0))
        self.state["sprites"][0] = (110, 150, 48, 70, 0, 1, 1)
        self.state["camera"]["x"] = 80
        self.assertIsNone(self.read(1))
        self.state["camera"]["x"] = 0
        self.assertEqual([self.read(f) for f in range(2, 10)], [pgm.RIGHT] * 4 + [pgm.LEFT | pgm.B] * 4)

    def test_approach_stop_and_reassess(self):
        self.enemy.update(world_x=270, world_y=165)
        self.assertEqual(self.read(0), pgm.RIGHT | pgm.UP)
        self.me.update(world_x=210, world_y=165)
        self.assertEqual(self.read(1), 0)
        self.assertEqual(self.caster.tried, 0)
        self.assertEqual(self.read(2), pgm.LEFT)

    def test_stalled_approach_yields(self):
        self.enemy["world_x"] = 290
        self.assertTrue(all(self.read(f) == pgm.RIGHT for f in range(12)))
        self.assertIsNone(self.read(12))
        self.enemy["world_x"] = 174
        self.assertIsNone(self.read(13))

    def test_no_spell_at_edges_out_of_range_or_below_finisher_threshold(self):
        for x in (164, 395):
            self.caster = arena_caster.Caster()
            self.enemy["world_x"] = x
            self.assertIsNone(self.read(0))
        self.enemy["world_x"] = 195
        self.state["edge_attacks"] = [dict(slot=1)]
        self.assertIsNone(self.read(1))
        self.state["edge_attacks"] = []
        self.combat[28]["hp"] = 89
        self.assertIsNone(self.read(2))

    def test_shadows_and_alternate_roles_do_not_start(self):
        self.player["character_id"] = 14
        self.assertIsNone(self.read(0))
        self.player["character_id"] = 5
        self.combat[28]["form"] = 36
        self.assertIsNone(self.read(1))
        self.combat[28]["form"] = 30
        self.combat[37] = dict(self.combat[36])
        self.assertIsNone(self.read(2))
        del self.combat[37]
        self.combat[28].update(role=36, form=36)
        self.assertIsNone(self.read(3))

    def test_weapon_and_gauge_verified_before_cast(self):
        for change in (
            dict(weapon_id_hint=None),
            dict(weapon_id_hint=arena_caster.ICE),
            dict(gauge_full=4),
            dict(gauge_full=True),
            dict(gauge_full=6),
            dict(position_valid=False),
            dict(panel_closed=False),
            dict(open_panel="items"),
        ):
            with self.subTest(change=change):
                self.caster = arena_caster.Caster()
                saved = self.player.copy()
                self.player.update(change)
                self.assertIsNone(self.read(0))
                self.player.clear()
                self.player.update(saved)
                self.assertEqual(self.caster.tried, 0)

    def test_reserve_and_limit_are_independent(self):
        self.caster = arena_caster.Caster(ready=1, reserve=2)
        self.player["gauge_full"] = 2
        self.assertIsNone(self.read(0))
        self.player["gauge_full"] = 3
        self.assertEqual(self.read(1), pgm.LEFT)
        self.caster = arena_caster.Caster(maximum=0, ready=1)
        self.assertIsNone(self.read(2))

    def test_unpaid_spell_stops_without_tap_or_second_spend(self):
        self.read(0)
        for f in range(1, 8):
            self.read(f)
        self.assertTrue(all(self.read(f) == 0 for f in range(8, 22)))
        self.assertIsNone(self.read(22))
        self.assertIsNone(self.read(23))
        self.assertEqual((self.caster.tried, self.caster.paid), (1, 0))

    def test_damage_confirms_followup_without_counting_another_bar(self):
        self.paid_spell()
        self.assertEqual(self.read(9), 0)
        self.combat[28]["hp"] -= 12
        self.assertEqual([self.read(f) for f in range(10, 14)], [pgm.A] * 3 + [0])
        self.assertEqual(self.caster.paid, 1)

    def test_contact_at_unreachable_height_does_not_tap(self):
        self.paid_spell()
        self.enemy.update(mode=8, vertical_offset=-81)
        self.combat[28]["hp"] -= 8
        self.assertEqual(self.read(9), 0)
        self.enemy["vertical_offset"] = -41
        self.assertEqual(self.read(10), pgm.A)

    def test_pair_must_be_together_and_followup_uses_fan_attack(self):
        self.pair()
        self.motion[29]["world_x"] = 260
        self.assertIsNone(self.read(0))
        self.caster = arena_caster.Caster()
        self.motion[29]["world_x"] = 188
        self.paid_spell()
        self.combat[28]["hp"] -= 20
        self.assertEqual(
            [self.read(f) for f in range(9, 18)],
            [pgm.DOWN] * 3 + [pgm.DOWN | pgm.RIGHT] * 3 + [pgm.RIGHT | pgm.A] * 3,
        )

    def test_changed_roster_cancels_and_cannot_restart(self):
        self.pair()
        self.assertEqual(self.read(0), pgm.LEFT)
        self.combat[29]["hp"] = 0
        self.assertIsNone(self.read(1))
        self.combat[29]["hp"] = 300
        self.assertIsNone(self.read(2))
        self.assertIsNone(self.caster.busy)

    def test_injury_switch_menu_large_debit_and_pause_cancel(self):
        for actor, key, value in (
            (self.combat[36], "hp", 70),
            (self.player, "weapon_id_hint", arena_caster.ICE),
            (self.player, "open_panel", "items"),
            (self.player, "gauge_full", 3),
            (self.state, "pause_combat", True),
        ):
            with self.subTest(key=key):
                self.caster = arena_caster.Caster()
                self.assertEqual(self.read(0), pgm.LEFT)
                saved = actor.copy()
                actor[key] = value
                self.assertIsNone(self.read(1))
                self.assertIsNone(self.caster.busy)
                actor.clear()
                actor.update(saved)

    def test_missed_observation_releases_direction(self):
        self.read(0)
        self.assertIsNone(self.read(2))
        self.assertIsNone(self.caster.busy)

    def test_no_contact_deadline_stops_waiting(self):
        self.paid_spell()
        self.assertTrue(all(self.read(f) == 0 for f in range(9, 72)))
        self.assertIsNone(self.read(72))
        self.assertIsNone(self.caster.busy)

    def test_reject_unsupported_tactics(self):
        for config in (
            dict(solo="82A"),
            dict(pair="82B"),
            dict(chase="unknown"),
            dict(maximum=6),
            dict(ready=0),
            dict(reserve=5),
            dict(span=8),
        ):
            with self.subTest(config=config), self.assertRaises(ValueError):
                arena_caster.Caster(**config)
