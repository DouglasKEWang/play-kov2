"""Synthetic single-seat C observations for the Sima Yi double and the next pair.

Use plain dictionaries like the machine reader. No game, persisted inputs,
snapshots, recordings or other test modules are required.
"""

import unittest

if __package__:
    from . import arena_rounds as rounds
else:
    import arena_rounds as rounds


def actor(role, hp, x, y, mode=2, z=0, attack=0):
    return (
        dict(role=role, form=role, hp=hp),
        dict(world_x=x, world_y=y, vertical_offset=z, mode=mode, attack_group=attack),
    )


def sima(hp, x=423, y=211, mode=2, **kw):
    return actor(23, hp, x, y, mode, **kw)


def crane(hp):
    return actor(44, hp, 597, 213, 2 if hp else 8, -85)


def next_pair(hp=1056):
    return {28: actor(43, hp, 470, 180), 29: actor(37, hp, 470, 180)}


class Ring:
    def __init__(self, order=((44, 23), (43, 37)), cx=0):
        self.schedule = rounds.Schedule(order)
        self.frame = 0
        self.cx = cx

    def tick(self, roster, *, transition=False, enemies=None):
        self.frame += 1
        roster = dict(roster)
        roster[36] = actor(16, 23, 150, 218)
        c = {i: row[0] for i, row in roster.items() if row is not None}
        m = {i: row[1] for i, row in roster.items() if row is not None}
        s = dict(
            chapter_signal=8,
            transition=transition,
            camera=dict(x=self.cx, y=0),
            players={1: dict(character_id=14)},
        )
        if enemies is not None:
            s["enemies"] = enemies
        return self.schedule.observe(self.frame, s, c, m)

    def open(self):
        return self.tick({28: crane(704), 29: sima(704, 470, 180)})

    def birth(self, x=423, y=211, *, primary=None, extra=None):
        if primary is None:
            primary = sima(235, x, y, mode=3)
        if extra is None:
            extra = sima(100, x, y, mode=1)
        return self.tick({28: crane(248), 29: primary, 30: extra})

    def post(self, extra, *, left=0, primary=0, more=None):
        roster = {28: crane(left), 29: sima(primary, 157, 247, 2 if primary else 11), 30: extra}
        roster.update(more or {})
        return self.tick(roster)

    def stationary(self, extra, count=180):
        for _ in range(count):
            self.post(extra, left=141)


def witnessed(*, cx=0, x=423, y=211):
    r = Ring(cx=cx)
    r.open()
    r.birth(x=x, y=y)
    r.tick({28: crane(208), 29: sima(187, x, y), 30: sima(100, x + 45, y - 2, 1)})
    r.tick({28: crane(169), 29: sima(0, 3, 247, 8), 30: sima(100, 492, 179)})
    return r


class BirthIdentity(unittest.TestCase):
    def test_confirmed_clone_is_not_a_third_boss(self):
        r = Ring()
        self.assertEqual(r.open().began, {28: 44, 29: 23})
        observed = r.birth()
        self.assertTrue(observed.defend)
        self.assertFalse(observed.finished or observed.pickup)
        self.assertEqual(set(r.schedule.current.tracks), {28, 29})
        self.assertFalse(r.schedule.current.flags)

    def test_copied_animation_does_not_require_one_world_coordinate(self):
        for x, y in ((423, 211), (260, 199), (91, 156)):
            with self.subTest(x=x, y=y):
                r = witnessed(x=x, y=y)
                self.assertTrue(r.post(sima(100, 307, 180)).finished)
                self.assertFalse(r.schedule.current.flags)

    def test_first_seen_duplicate_needs_positive_100(self):
        for hp in (1, 77, 99, 101, 704):
            with self.subTest(hp=hp):
                r = Ring()
                r.open()
                r.birth(extra=sima(hp, mode=1))
                self.assertIn("unassigned_actor", r.schedule.current.flags)

    def test_birth_requires_shared_grounded_feet_cast_and_spawn(self):
        cases = (
            ("x", sima(235, mode=3), sima(100, 407, 211, 1)),
            ("y", sima(235, mode=3), sima(100, 423, 223, 1)),
            ("height", sima(235, mode=3), sima(100, mode=1, z=-5)),
            ("airborne", sima(235, mode=3, z=-5), sima(100, mode=1, z=-5)),
            ("not casting", sima(235, mode=2), sima(100, mode=1)),
            ("not spawning", sima(235, mode=3), sima(100, mode=2)),
            ("primary attack", sima(235, mode=3, attack=1), sima(100, mode=1)),
            ("auxiliary attack", sima(235, mode=3), sima(100, mode=1, attack=1)),
            ("primary zero", sima(0, mode=3), sima(100, mode=1)),
        )
        for name, primary, extra in cases:
            with self.subTest(name=name):
                r = Ring()
                r.open()
                r.birth(primary=primary, extra=extra)
                self.assertIn("unassigned_actor", r.schedule.current.flags)

    def test_no_implicit_zero_for_missing_foot_components(self):
        for field in ("world_x", "world_y", "vertical_offset", "attack_group"):
            for missing in ("primary", "extra"):
                with self.subTest(missing=missing, field=field):
                    r = Ring()
                    r.open()
                    a, b = sima(235, mode=3), sima(100, mode=1)
                    del (a if missing == "primary" else b)[1][field]
                    r.birth(primary=a, extra=b)
                    self.assertIn("unassigned_actor", r.schedule.current.flags)

    def test_wrong_role_or_unrelated_pair_never_receives_exception(self):
        r = Ring()
        r.open()
        r.birth(extra=actor(44, 100, 423, 211, 1))
        self.assertIn("unassigned_actor", r.schedule.current.flags)
        r = Ring(((44, 39),))
        r.tick({28: crane(704), 29: actor(39, 1056, 470, 180)})
        r.birth(primary=actor(39, 235, 423, 211, 3))
        self.assertIn("unassigned_actor", r.schedule.current.flags)

    def test_simultaneous_three_actor_opening_is_still_rejected(self):
        r = Ring()
        self.assertIsNone(r.birth().began)
        self.assertFalse(r.schedule.rounds)
        self.assertEqual(r.schedule.next, 0)

    def test_existing_unknown_extra_is_not_forgiven(self):
        r = Ring()
        r.open()
        r.tick({28: crane(380), 29: sima(342), 31: actor(31, 34, 314, 213)})
        r.birth()
        r.post(sima(100, 307, 180))
        self.assertIn("unassigned_actor", r.schedule.current.flags)


class EndAndLoot(unittest.TestCase):
    def test_actual_main_at_100_or_one_remains_a_target(self):
        for left, primary in ((1, 0), (0, 1), (0, 100)):
            with self.subTest(left=left, primary=primary):
                r = Ring()
                r.open()
                r.birth()
                got = r.post(sima(100, 307, 180), left=left, primary=primary)
                self.assertTrue(got.defend)
                self.assertFalse(got.finished or got.pickup)
                self.assertIsNone(r.schedule.current.end)

    def test_missing_or_transition_is_not_a_reported_zero(self):
        r = Ring()
        r.open()
        r.birth()
        got = r.tick({28: crane(0), 30: sima(100, 307, 180)})
        self.assertFalse(got.finished or got.pickup)
        self.assertIsNone(r.schedule.current.tracks[29][-1].zero)
        got = r.tick({28: crane(0), 29: sima(0), 30: sima(100, 307, 180)}, transition=True)
        self.assertFalse(got.finished or got.pickup)
        self.assertIsNone(r.schedule.current.end)

    def test_both_zeros_can_be_observed_separately(self):
        r = witnessed()
        got = r.post(sima(77, 307, 180), more={29: None})
        self.assertTrue(got.finished)
        self.assertFalse(got.pickup)
        self.assertEqual(sum(t[-1].falls for t in r.schedule.current.tracks.values()), 1408)
        self.assertFalse(r.schedule.current.flags)

    def test_active_copy_does_not_block_recording_but_does_block_loot(self):
        for extra in (sima(100, 320, 180), sima(77, 310, 178, 3), sima(35, 0, 181, 8)):
            with self.subTest(extra=extra):
                r = witnessed()
                got = r.post(extra)
                self.assertTrue(got.finished)
                self.assertFalse(got.pickup)
                self.assertFalse(r.schedule.current.flags)
                again = r.post(extra)
                self.assertFalse(again.finished or again.pickup)
                self.assertTrue(r.post(None).pickup)

    def test_unseen_new_offscreen_or_moving_body_blocks_loot(self):
        r = witnessed()
        got = r.post(sima(100, 65488, 179))
        self.assertTrue(got.finished)
        self.assertFalse(got.pickup)
        for x in range(65487, 65470, -1):
            self.assertFalse(r.post(sima(100, x, 179)).pickup)

    def test_visible_but_frozen_copy_blocks_loot(self):
        r = witnessed()
        body = sima(100, 307, 185)
        r.stationary(body)
        got = r.post(body)
        self.assertTrue(got.finished)
        self.assertFalse(got.pickup)
        self.assertFalse(r.post(body).pickup)

    def test_frozen_attack_or_airborne_is_not_safe(self):
        for body in (
            sima(100, 65482, 179, attack=1),
            sima(100, 65482, 179, 3),
            sima(100, 65482, 179, z=-8),
        ):
            with self.subTest(body=body):
                r = witnessed()
                r.stationary(body)
                got = r.post(body)
                self.assertTrue(got.finished)
                self.assertFalse(got.pickup)

    def test_later_return_of_main_does_not_open_loot(self):
        r = witnessed()
        self.assertTrue(r.post(sima(100, 320, 180)).finished)
        got = r.post(sima(100, 309, 180), primary=100)
        self.assertFalse(got.finished or got.pickup)
        self.assertIsNone(r.schedule.current.end)
        self.assertIn("positive_after_zero", r.schedule.current.flags)

    def test_unconfirmed_body_blocks_even_with_known_clone(self):
        r = witnessed()
        got = r.post(sima(100, 310, 180), more={31: actor(31, 32, 370, 179)})
        self.assertFalse(got.pickup or got.finished)
        self.assertIn("unassigned_actor", r.schedule.current.flags)

    def test_reused_auxiliary_slot_is_no_longer_exempt(self):
        for extra in (sima(704, 65482, 179), actor(37, 100, 65482, 179)):
            with self.subTest(extra=extra):
                r = witnessed()
                got = r.post(extra)
                self.assertFalse(got.pickup or got.finished)
                self.assertIn("unassigned_actor", r.schedule.current.flags)


class FrozenEdge(unittest.TestCase):
    def test_main_zeros_frozen_edge_and_next_roster(self):
        # No transition signal was present when the fight counter restarted.
        for x, y, hp in ((65482, 179, 100), (65468, 186, 77), (920, 164, 100)):
            with self.subTest(x=x, y=y, hp=hp):
                r = witnessed()
                old = sima(hp, x, y)
                r.stationary(old)
                got = r.post(old)
                self.assertTrue(got.finished)
                self.assertTrue(got.pickup)
                self.assertFalse(got.defend)
                self.assertTrue(r.post(old).pickup)
                self.assertFalse(r.schedule.current.flags)
                self.assertIsNone(r.schedule.pending)
                entered = r.tick({**next_pair(), 30: old})
                self.assertEqual(entered.began, {28: 43, 29: 37})
                self.assertEqual(r.schedule.next, 2)
                self.assertEqual(set(r.schedule.current.tracks), {28, 29})
                self.assertTrue(r.tick({**next_pair(595), 30: old}).defend)
                self.assertFalse(r.schedule.current.flags)
                self.assertTrue(r.tick({**next_pair(0), 30: old}).finished)
                self.assertTrue(r.schedule.cleared)
                self.assertFalse(any(q.flags for q in r.schedule.rounds))

    def test_any_observed_sprite_blocks_retirement_even_without_validity_bit(self):
        for x, view in ((683, 235), (683, 236), (683, None), (65482, 0)):
            with self.subTest(x=x, view=view):
                r = witnessed()
                old = sima(100, x, 188)
                r.stationary(old)
                self.assertTrue(r.post(old).pickup)
                self.assertTrue(r.tick({**next_pair(), 30: old}).began)
                r.cx = view
                reported = [{"slot": 3, "center_x": 446, "lane_y": 155}]
                z = r.tick({**next_pair(0), 30: old}, enemies=reported)
                self.assertFalse(z.finished or z.pickup or r.schedule.cleared)
                self.assertIsNone(r.schedule.retired)
                self.assertIsNone(r.schedule._copy)

    def test_new_arena_can_scroll_past_the_old_world_x(self):
        r = witnessed()
        old = sima(100, 683, 188)
        r.stationary(old)
        self.assertTrue(r.post(old).pickup)
        self.assertTrue(r.tick({**next_pair(), 30: old}).began)
        for view in (0, 235, 241, 461, None, 554, 578, 0):
            r.cx = view
            self.assertTrue(r.tick({**next_pair(950), 30: old}, enemies=[{"slot": 1}]).defend)
            self.assertEqual(r.schedule.retired, None if view is None else 30)
            self.assertFalse(r.schedule.current.flags)
        r.cx = 461
        self.assertTrue(r.tick({**next_pair(0), 30: old}, enemies=[]).finished)
        self.assertTrue(r.schedule.cleared)

    def test_known_slot_or_missing_observation_is_not_ignored_in_new_camera(self):
        for enemies, current in (
            (None, sima(100, 683, 188)),
            ([{"slot": 3}], sima(100, 683, 188)),
            ([{"slot": 3, "center_x": 222, "position_valid": True}], sima(100, 683, 188)),
            ([], sima(100, 683, 189)),
            ([], sima(100, 683, 188, attack=1)),
            ([], sima(96, 683, 188)),
        ):
            with self.subTest(new=current, enemies=enemies):
                r = witnessed()
                old = sima(100, 683, 188)
                r.stationary(old)
                self.assertTrue(r.post(old).pickup)
                self.assertTrue(r.tick({**next_pair(), 30: old}).began)
                r.cx = 461
                z = r.tick({**next_pair(0), 30: current}, enemies=enemies)
                self.assertFalse(z.finished or z.pickup)
                self.assertIsNone(r.schedule.retired)
                self.assertIn("unassigned_actor", r.schedule.current.flags)

    def test_scrolling_during_original_battle_does_not_hide_a_copy(self):
        r = witnessed()
        old = sima(100, 683, 188)
        r.stationary(old)
        r.cx = 461
        got = r.tick({28: crane(0), 29: sima(0), 30: old}, enemies=[])
        self.assertFalse(got.pickup)
        self.assertIsNone(r.schedule.retired)

    def test_any_new_signature_after_handoff_is_not_the_frozen_body(self):
        for body in (
            sima(100, 65481, 179),
            sima(100, 65482, 180),
            sima(100, 65482, 179, z=-1),
            sima(100, 65482, 179, mode=3),
            sima(100, 65482, 179, attack=1),
            sima(99, 65482, 179),
            actor(39, 100, 65482, 179),
        ):
            with self.subTest(body=body):
                r = witnessed()
                old = sima(100, 65482, 179)
                r.stationary(old)
                self.assertTrue(r.post(old).pickup)
                self.assertTrue(r.tick({**next_pair(), 30: old}).began)
                got = r.tick({**next_pair(0), 30: body})
                self.assertFalse(got.finished or got.pickup or r.schedule.cleared)
                self.assertIn("unassigned_actor", r.schedule.current.flags)

    def test_disappearance_then_reuse_needs_new_evidence(self):
        r = witnessed()
        old = sima(100, 65482, 179)
        r.stationary(old)
        self.assertTrue(r.post(old).finished)
        self.assertTrue(r.tick({**next_pair(), 30: old}).began)
        r.tick(next_pair(900))
        self.assertFalse(r.tick({**next_pair(0), 30: old}).finished)
        self.assertIn("unassigned_actor", r.schedule.current.flags)

    def test_no_historical_approval_for_an_unwitnessed_frozen_extra(self):
        r = Ring()
        r.open()
        old = sima(100, 65482, 179)
        r.stationary(old)
        got = r.post(old)
        self.assertFalse(got.finished or got.pickup)
        self.assertIn("unassigned_actor", r.schedule.current.flags)

    def test_occupied_crane_slot_is_not_an_auxiliary_slot(self):
        # A remaining 55 in the former crane slot is not proof of a new victory.
        # Seeing a second Sima Yi cannot stand in for either original defeat.
        for saw_zero in (False, True):
            r = Ring()
            r.open()
            if saw_zero:
                r.tick({28: crane(0), 29: sima(21)})
            seen = r.tick({28: sima(100, 795, 168, mode=1), 29: sima(21, 795, 168, mode=3)})
            self.assertFalse(seen.finished or seen.pickup)
            for _ in range(12):
                seen = r.tick({28: sima(55, 1219, 170), 29: sima(0)})
                self.assertFalse(seen.finished or seen.pickup)
                self.assertIsNone(r.schedule.retired)
            q = r.schedule.current
            self.assertIn("changed_slot", q.flags)
            self.assertEqual(q.tracks[28][0].zero is not None, saw_zero)
            self.assertFalse(r.tick(next_pair()).began)
            self.assertFalse(r.schedule.cleared)

    def test_missing_camera_during_fade_waits_for_return_before_loot(self):
        r = witnessed(cx=21)
        old = sima(100, 683, 188)
        r.stationary(old, 3)
        self.assertTrue(r.post(old).finished)
        self.assertTrue(r.post(old).pickup)
        r.cx = None
        for _ in range(3):
            q = r.post(old)
            self.assertFalse(q.pickup or q.defend)
            self.assertIsNone(r.schedule.retired)
            self.assertIsNone(r.schedule.pending)
        r.cx = 21
        self.assertTrue(r.post(old).pickup)
        self.assertTrue(r.tick({**next_pair(), 30: old}).began)
        self.assertTrue(r.tick({**next_pair(0), 30: old}).finished)
        r.cx = None
        r.tick({**next_pair(0), 30: old})
        self.assertFalse(r.schedule.cleared)
        r.cx = 0
        r.tick({**next_pair(0), 30: old})
        self.assertTrue(r.schedule.cleared)

    def test_unknown_camera_never_hides_a_moved_copy_or_an_attack(self):
        for other in (
            sima(100, 682, 188),
            sima(100, 683, 188, attack=1),
            sima(99, 683, 188),
            sima(100, 683, 188, mode=3),
        ):
            r = witnessed(cx=21)
            old = sima(100, 683, 188)
            r.stationary(old, 3)
            r.post(old)
            r.cx = None
            self.assertFalse(r.post(old).pickup)
            self.assertFalse(r.post(other).pickup)
            self.assertIsNone(r.schedule.retired)
            r.cx = 21
            self.assertFalse(r.post(old).pickup)

    def test_camera_gap_has_a_deadline(self):
        r = witnessed(cx=21)
        old = sima(100, 683, 188)
        r.stationary(old, 3)
        r.post(old)
        r.cx = None
        for _ in range(91):
            self.assertFalse(r.post(old).pickup)
        self.assertIsNone(r.schedule._copy)
        self.assertIsNotNone(r.schedule.pending)

    def test_ordinary_success_is_unchanged(self):
        r = Ring()
        r.open()
        self.assertTrue(r.post(None, left=7).defend)
        self.assertTrue(r.post(None).finished)
        self.assertTrue(r.post(None).pickup)
        self.assertTrue(r.tick(next_pair()).began)
        self.assertTrue(r.tick(next_pair(0)).finished)
        self.assertTrue(r.schedule.cleared)
        self.assertFalse(any(q.flags for q in r.schedule.rounds))
