"""Synthetic observations only. No game assets or practice states required."""
import unittest

if __package__:
    from . import solo_spacing, live_solo
    from .live_field import Field
    from .close_guard import CAO_HOP
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .test_live_chain import scene, foot
else:
    import solo_spacing, live_solo
    from live_field import Field
    from close_guard import CAO_HOP
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from test_live_chain import scene, foot


def crowded(role=5, seat=1):
    s, c, m, p, e = scene(role, seat, gap=64, target=53)
    s["chapter"] = s["chapter_signal"] = 2
    m[28]["mode"] = 3
    s["enemies"].append(dict(e, slot=2, center_x=108))
    m[29], c[29] = foot(108), dict(c[28])
    return s, c, m


def act(pilot, frame, s, c, m, key=0, *, uses=0, lock=False, guarded=False, seat=1):
    return pilot.decide(frame, s, c, m, key, role=c[35+seat]["role"], uses=uses,
                        lock=lock, guarded=guarded, seat=seat)


class OffLine(unittest.TestCase):
    def test_solo_entrance_keeps_the_whole_first_chapter(self):
        for role in (5, 13):
            s, c, m = crowded(role)
            s["chapter"] = s["chapter_signal"] = 1
            ai = live_solo.Pilot(mode="N")
            ai.decide(1234, s, c, m)
            c[36]["hp"] -= 11
            ai.decide(1235, s, c, m)
            self.assertFalse(hasattr(ai, "spacing"))

    def test_exact_advice_clears_the_step(self):
        pilot = solo_spacing.Spacing()
        s, c, m = crowded()
        self.assertEqual(act(pilot, 1, s, c, m)[0], DOWN)
        self.assertIsNone(act(pilot, 2, s, c, m, uses=1))
        self.assertIsNone(pilot.step)

    def test_direction_and_short_timeout(self):
        for lane, target in ((203, UP), (132, DOWN)):
            for role in (5, 13):
                s, c, m = crowded(role)
                s["players"][1]["lane_y"] = lane
                pilot = solo_spacing.Spacing()
                for frame in range(16):
                    self.assertEqual(act(pilot, frame, s, c, m)[0], target)
                self.assertIsNone(act(pilot, 16, s, c, m))
                self.assertIsNone(act(pilot, 40, s, c, m))

    def test_abort_on_damage_gap_or_protected_input(self):
        for kind in ("gap", "damage", "route", "item", "ab", "menu", "combo", "prompt", "air"):
            with self.subTest(kind=kind):
                pilot = solo_spacing.Spacing()
                s, c, m = crowded()
                self.assertIsNotNone(act(pilot, 10, s, c, m))
                if kind == "damage":
                    c[36]["hp"] -= 1
                if kind == "prompt":
                    s["prompt"] = "choice"
                if kind == "menu":
                    s["players"][1]["open_panel"] = True
                if kind == "air":
                    m[36]["vertical_offset"] = -12
                key = {"ab": A | B, "item": D, "combo": A}.get(kind, 0)
                self.assertIsNone(act(pilot, 12 if kind == "gap" else 11, s, c, m, key, lock=kind == "route"))
                self.assertIsNone(pilot.step)

    def test_keep_the_spear_on_a_single_front(self):
        for seat in range(1, 5):
            pilot = solo_spacing.Spacing()
            s, c, m = crowded(13, seat)
            m[29]["world_x"] = 210
            self.assertIsNone(act(pilot, 0, s, c, m, RIGHT | C, guarded=True, seat=seat))
            m[29]["world_x"] = 105
            self.assertEqual(act(pilot, 1, s, c, m, RIGHT | C, guarded=True, seat=seat)[0], DOWN)

    def test_turn_before_guard_and_do_not_open_panel_mid_attack(self):
        pilot = solo_spacing.Spacing()
        s, c, m = crowded()
        s["enemies"].pop()
        m[28]["world_x"] = 126
        self.assertEqual(act(pilot, 0, s, c, m, LEFT | C, guarded=True)[0], LEFT)
        m[36]["mode"] = 3
        self.assertEqual(act(pilot, 1, s, c, m, LEFT | C, guarded=True)[0], 0)
        self.assertIsNone(act(pilot, 2, s, c, m, C, guarded=False))

    def test_live_enemy_and_valid_coordinates_required(self):
        for case in ("gone", "dead", "unknown", "high", "moving", "distant"):
            s, c, m = crowded()
            if case == "gone":
                s["enemies"] = []
            if case == "dead":
                c[28]["hp"] = 0
            if case == "unknown":
                m[28]["world_y"] = None
            if case == "high":
                m[28]["vertical_offset"] = -167
            if case == "moving":
                m[28]["mode"] = 2
            if case == "distant":
                m[28]["world_x"] += 177
            self.assertIsNone(act(solo_spacing.Spacing(), 300, s, c, m))

    def test_mismatched_hud_or_form_does_not_control_the_seat(self):
        s, c, m = crowded(13)
        p = s["players"][1]
        p["character_id"] = 5
        self.assertIsNone(act(solo_spacing.Spacing(), 0, s, c, m))
        p["character_id"] = 11
        c[36]["form"] = 5
        self.assertIsNone(act(solo_spacing.Spacing(), 1, s, c, m))

    def test_only_automatic_solo_with_no_exact_advice_is_eligible(self):
        for goal in ("auto", "score", "damage"):
            s, c, m = crowded()
            ai = live_solo.Pilot(goal, mode="N")
            ai.decide(1234, s, c, m)
            self.assertEqual(hasattr(ai, "spacing"), goal == "auto")
            if goal == "auto":
                self.assertIs(ai.spacing.field, ai.field)

    def test_active_advice_expert_training_and_unrelated_roles_are_untouched(self):
        for role, mode, used, training in ((5, "N", 1, False), (13, "R", 0, False),
                                             (5, "N", 0, True), (8, "N", 0, False)):
            s, c, m = crowded(role)
            ai = live_solo.Pilot(mode=mode)
            ai.counsel.uses = used
            ai.counsel.training = training
            ai.decide(1234, s, c, m)
            self.assertFalse(hasattr(ai, "spacing"))


class OpeningGuard(unittest.TestCase):
    def damaged(self, role=5, *, loss=11, elapsed=36, name="前挡", life=2, mode="N"):
        s, c, m = crowded(role)
        s["chapter"] = s["chapter_signal"] = 1
        p = s["players"][1]
        p["lives_with_current"] = 2
        ai = live_solo.Pilot(mode=mode)
        ai.counsel.uses = 1
        ai.counsel.current = name, 100, (1, 0, 0), RIGHT, c[36]["hp"], 0, 2
        ai.counsel.picked = name
        ai._watch_opening(101, s, c, role)
        self.assertTrue(ai._exact_active())
        ai.counsel.picked = ai.counsel.current = None
        p["lives_with_current"] = life
        c[36]["hp"] -= loss
        ai._watch_opening(100+elapsed, s, c, role)
        s["chapter"] = s["chapter_signal"] = 2
        ai.decide(500, s, c, m)
        return ai

    def test_unanswered_guard_releases_spacing_without_erasing_the_match(self):
        for role in (5, 13):
            ai = self.damaged(role)
            self.assertEqual(ai.counsel.uses, 1)
            self.assertTrue(hasattr(ai, "spacing"))
            self.assertFalse(ai._exact_active())
            ai.counsel.uses += 1
            self.assertTrue(ai._exact_active())

    def test_do_not_infer_a_missed_guard_from_an_unrelated_hit(self):
        for case in (dict(loss=8), dict(elapsed=47), dict(name="抢攻"),
                     dict(life=1), dict(mode="R")):
            with self.subTest(case=case):
                ai = self.damaged(**case)
                self.assertFalse(hasattr(ai, "spacing"))
                self.assertTrue(ai._exact_active())


class InterruptedGuard(unittest.TestCase):
    def missed(self, *, shield=True):
        s, c, m, player, e = scene(13, target=59 if shield else 53, gap=75)
        s.update(chapter=2, chapter_signal=2, phase_byte=6 if shield else 0)
        e["shape"] = 0x4E0387 if shield else 0x4A0635
        m[28]["mode"] = m[36]["mode"] = 3
        pilot = solo_spacing.Spacing()
        for f in range(6):
            self.assertEqual(act(pilot, f, s, c, m, RIGHT | C, guarded=True), (0, "应变收招"))
        m[36]["mode"] = 2
        return pilot, s, c, m, player, e

    def test_swing_survives_the_players_attack(self):
        for shield in (True, False):
            pilot, s, c, m, _, e = self.missed(shield=shield)
            e["shape"] = 0x4E0567 if shield else 0x4A080A
            for f in range(6, 14):
                self.assertEqual(act(pilot, f, s, c, m, guarded=True)[0], RIGHT | C)
            self.assertIsNone(act(pilot, 14, s, c, m, guarded=True))
            self.assertIsNone(act(pilot, 15, s, c, m, guarded=True))

    def test_issued_guard_and_unrelated_release_are_not_retried(self):
        pilot, s, c, m, _, _ = self.missed()
        self.assertIsNone(act(pilot, 6, s, c, m, RIGHT | C, guarded=True))
        self.assertIsNone(act(pilot, 7, s, c, m, guarded=True))
        self.assertIsNone(act(pilot, 8, s, c, m, guarded=True))

    def test_require_same_threat_and_free_hero(self):
        for change in ("room", "hero", "foe", "alignment", "direction", "face", "gang", "recover",
                       "air", "other", "invisible", "shape", "slot", "gear", "advice", "prompt",
                       "panel", "formation", "gap", "hit", "move", "attack", "lock", "cancel"):
            with self.subTest(change=change):
                pilot, s, c, m, p, e = self.missed()
                changes = {"room": (s, "phase_byte", 0), "hero": (c[36], "hp", 72), "foe": (c[28], "hp", 0),
                           "alignment": (m[28], "world_y", 190), "direction": (s["sprites"][1], 5, 0),
                           "face": (s["sprites"][0], 5, 1), "gang": (s["players"], 2, dict(p)),
                           "recover": (m[28], "mode", 8), "air": (m[36], "vertical_offset", -8),
                           "other": (c[28], "role", 53), "invisible": (s, "enemies", []),
                           "shape": (e, "shape", 10), "slot": (e, "slot", 2),
                           "gear": (p, "weapon_id_hint", "0x0243"), "prompt": (s, "prompt", "choice"),
                           "panel": (p, "open_panel", True), "formation": (c[36], "form", 5),
                           "hit": (c[28], "hp", 331)}
                if change in changes:
                    mapping, key, value = changes[change]
                    mapping[key] = value
                if change == "slot":
                    m[29], c[29] = dict(m[28]), dict(c[28])
                f = 7 if change == "gap" else 6
                k = {"move": UP, "attack": A}.get(change, 0)
                self.assertIsNone(act(pilot, f, s, c, m, k, guarded=change != "cancel",
                                      uses=int(change == "advice"), lock=change == "lock"))
                self.assertIsNone(act(pilot, f + 1, s, c, m, guarded=True))


class RepeatedGuard(unittest.TestCase):
    def raised(self, role=53, hp=5, *, count=14, edge=True):
        s, c, m, p, e = scene(13, target=role, gap=66)
        s.update(chapter=2, chapter_signal=2, phase_byte=5)
        p["panel_closed"] = True
        if edge:
            s["edge_attacks"] = s.pop("enemies")
        c[28]["hp"] = hp
        e["shape"] = 0x4A3197 if role == 53 else 0x4E0387
        m[28]["mode"] = 3
        pilot = solo_spacing.Spacing()
        for f in range(14 - count, 14):
            self.assertIsNone(act(pilot, f, s, c, m, RIGHT | C, guarded=True))
        for f in range(14, 19):
            self.assertIsNone(act(pilot, f, s, c, m, RIGHT))
        e["shape"] = 0x4A0635 if role == 53 else 0x4E0737
        return pilot, s, c, m, p, e

    def test_punish_close_swordsman_then_stop(self):
        pilot, s, c, m, _, _ = self.raised()
        for f in (19, 20):
            self.assertEqual(act(pilot, f, s, c, m, RIGHT | C, guarded=True)[0], A)
        m[36]["mode"] = 3
        self.assertEqual(act(pilot, 21, s, c, m, RIGHT | C, guarded=True)[0], 0)
        m[36]["mode"] = 2
        self.assertIsNone(act(pilot, 22, s, c, m, RIGHT | C, guarded=True))

    def test_recheck_the_enemy_before_each_tap(self):
        for change in ("turned", "gone", "other", "power", "hp", "short", "panel", "guard", "uses", "mode"):
            with self.subTest(change=change):
                pilot, s, c, m, p, e = self.raised(count=4 if change == "short" else 14)
                c[28]["hp"] += 1 if change == "hp" else 0
                if change == "turned":
                    s["sprites"][0][5] = 1
                if change == "gone":
                    s["edge_attacks"].clear()
                if change == "other":
                    e.update(slot=2)
                    c[29], m[29] = dict(c[28]), dict(m[28])
                if change == "power":
                    p["weapon_id_hint"] = "0x0243"
                p["panel_closed"] = change != "panel"
                m[28]["mode"] = 2 if change == "mode" else 3
                self.assertIsNone(act(pilot, 19, s, c, m, RIGHT | C, guarded=change != "guard",
                                      uses=int(change == "uses")))

    def test_sustained_threat_holds_off_the_second_guard(self):
        for role, shape in ((53, 0x4A1939), (53, 0x4A1BE9), (59, 0x4E0737)):
            pilot, s, c, m, _, e = self.raised(role, 28, count=12, edge=False)
            e["shape"] = shape
            for f in range(19, 26):
                self.assertEqual(act(pilot, f, s, c, m, RIGHT | C, guarded=True)[0], 0)
            self.assertIsNone(act(pilot, 26, s, c, m, RIGHT | C, guarded=True))

    def test_an_unrelated_c_press_cancels_the_protection_window(self):
        pilot, s, c, m, _, _ = self.raised()
        self.assertIsNone(act(pilot, 19, s, c, m, C, guarded=False))
        self.assertIsNone(act(pilot, 20, s, c, m, RIGHT | C, guarded=True))

    def test_only_take_a_spear_finish_within_one_hit(self):
        for health in (1, 3, 5, 6, 21):
            pilot, s, c, m, _, _ = self.raised(hp=health)
            result = act(pilot, 19, s, c, m, RIGHT | C, guarded=True)
            self.assertEqual(result[0] if result else None, A if health <= 5 else None)


class CaoCharge(unittest.TestCase):
    def setUp(self):
        self.ai = live_solo.Pilot(mode="N")
        self.s, self.c, self.m, self.p, self.e = scene(13, target=26)
        self.p.update(panel_closed=True, lane_y=201, center_x=384)
        self.s.update(chapter=2, chapter_signal=2, phase_byte=2, dam=dict(stage=1))
        self.e["shape"] = 0x255A4C
        self.s["sprites"][1][5] = 0
        self.m[36], self.m[28] = foot(384, 216), foot(184, 216, 6)
        self.ai.city.gate, self.ai.route = (4, 1), (RIGHT, "破闸")

    def start(self, f=6):
        return self.ai._river_charge(f, self.s, self.c, self.m)

    def test_only_retry_against_a_new_gate_after_no_debit(self):
        self.assertEqual(self.start()[0], A | B)
        self.assertIsNone(self.start(7))
        last = self.ai.guard.escape.attempts[1]
        last.recovering = False
        self.assertIsNone(self.start(22))
        self.ai.city.gate = 23, 2
        self.s["dam"]["stage"] = 2
        self.c[36]["hp"] -= 8
        self.assertIsNone(self.start(24))
        self.c[36]["hp"] += 8
        self.assertEqual(self.start(25)[0], A | B)
        self.assertIsNone(self.start(26))

    def test_wrong_direction_and_airborne_shapes_are_not_a_charge(self):
        for data, key, val in ((self.e, "shape", 0), (self.e, "slot", 9), (self.c[28], "role", 53),
                               (self.c[28], "hp", 0), (self.m[28], "mode", 3), (self.m[28], "world_y", 149),
                               (self.m[28], "vertical_offset", -4), (self.m[28], "world_x", 370),
                               (self.p, "panel_closed", False), (self.p, "weapon_id_hint", "0x0243"),
                               (self.c[36], "hp", 15), (self.m[36], "mode", 3), (self.s["sprites"][1], 5, 1)):
            with self.subTest(key=key):
                old, data[key] = data[key], val
                self.assertIsNone(self.start())
                data[key] = old
        self.ai.route = None
        self.assertIsNone(self.start())

    def test_open_river_moves_without_spending_health(self):
        self.s["dam"]["stage"] = 3
        self.e["shape"] = 0x2609AB
        self.assertIsNone(self.start())
        self.ai.route = None
        self.assertEqual(self.start()[0], UP)
        self.m[36]["world_y"] -= 35
        self.assertEqual(self.start()[0], 0)
        self.m[28]["world_y"] = 174
        self.assertEqual(self.start()[0], DOWN)
        self.assertFalse(self.ai.guard.escape.attempts)


class RecentEnemy(unittest.TestCase):
    def start(self, seat=1, role=5, gap=-107):
        self.seat = seat
        self.s, self.c, self.m, p, e = scene(role, seat, gap=gap, target=58)
        self.field = Field()
        self.ai = solo_spacing.Spacing(self.field)
        self.c[28]["hp"] = 15
        self.s["chapter"] = self.s["chapter_signal"] = 3
        self.field.observe(1, self.s, self.c, self.m)
        self.s["enemies"] = []
        self.m[28]["mode"] = 3

    def tick(self, frame, key=0, **kwargs):
        self.field.observe(frame, self.s, self.c, self.m)
        return act(self.ai, frame, self.s, self.c, self.m, key, seat=self.seat, **kwargs)

    def test_short_directional_guard_for_a_just_seen_soldier(self):
        for seat in range(1, 5):
            for gap, direction in ((-107, LEFT), (93, RIGHT)):
                self.start(seat, 13 if seat % 2 else 5, gap)
                for f in range(2, 14):
                    self.assertEqual(self.tick(f)[0], direction | C)
                self.assertIsNone(self.tick(14))

    def test_ignore_unknown_recycled_or_unreachable_contact(self):
        for patch in ({"role": 59}, {"hp": 0}, {"hp": 16}):
            self.start()
            self.c[28].update(patch)
            self.assertIsNone(self.tick(2))
        for field in ("world_y", "world_x"):
            self.start()
            self.m[28][field] -= 25
            self.assertIsNone(self.tick(2))
        self.start()
        self.field.seen.clear()
        self.assertIsNone(self.tick(2))

    def test_ignore_stale_position_and_stale_observation(self):
        self.start()
        for f in range(2, 20):
            self.field.observe(f, self.s, self.c, self.m)
        self.assertIsNone(self.tick(20))
        self.start()
        self.field.observe(2, self.s, self.c, self.m)
        self.assertIsNone(act(self.ai, 3, self.s, self.c, self.m))

    def test_end_guard_on_lost_contact_damage_or_other_priority(self):
        for reason in ("damage", "cross", "far", "lane", "prompt", "gap", "lock", "new_scene", "exact", "release"):
            self.start()
            self.assertEqual(self.tick(2)[0], LEFT | C)
            if reason == "damage":
                self.c[36]["hp"] -= 1
            if reason == "cross":
                self.m[28]["world_x"] = 240
            if reason == "far":
                self.m[28]["world_x"] -= 88
            if reason == "lane":
                self.m[28]["world_y"] += 30
            if reason == "prompt":
                self.s["prompt"] = "choice"
            if reason == "new_scene":
                self.s["phase_byte"] += 1
            if reason == "release":
                self.m[28]["mode"] = 2
            self.assertIsNone(self.tick(5 if reason == "gap" else 3, lock=reason == "lock", uses=reason == "exact"))

    def test_do_not_override_input_ownership(self):
        for key in (A, B, C, D, A | B):
            self.start()
            self.assertIsNone(self.tick(2, key))
        for condition in ("attack", "above_ground", "guard"):
            self.start()
            if condition == "attack":
                self.m[36]["mode"] = 3
            if condition == "above_ground":
                self.m[36]["vertical_offset"] = -6
            self.assertIsNone(self.tick(2, guarded=condition == "guard"))


class Stuck(unittest.TestCase):
    def test_unmoved_feet_despite_changing_sprite(self):
        for seat in range(1, 5):
            pilot = solo_spacing.Spacing()
            s, c, m = crowded(5, seat)
            m[35 + seat]["world_y"] = 176
            for idx in (28, 29):
                m[idx]["world_y"] = 176
            for f in range(5):
                s["players"][seat]["lane_y"] = 174 + f % 3
                self.assertEqual(act(pilot, f, s, c, m, seat=seat)[0], UP)
            self.assertEqual(act(pilot, 5, s, c, m, seat=seat)[0], DOWN)
            self.assertEqual(act(pilot, 6, s, c, m, seat=seat)[0], DOWN)

    def test_keep_direction_while_moving_or_facing_another_attack(self):
        for reason in ("cross", "moving", "boss"):
            pilot = solo_spacing.Spacing()
            s, c, m = crowded(5)
            s["players"][1]["lane_y"] = 176
            if reason == "cross":
                m[28]["world_y"] += 12
            if reason == "boss":
                s["boss"] = {"name": "夏侯惇"}
            for f in range(7):
                if reason == "moving":
                    m[36]["world_y"] = 160 - f
                self.assertEqual(act(pilot, f, s, c, m)[0], UP)

    def test_only_correct_defensive_movement(self):
        for guarded in (False, True):
            pilot = solo_spacing.Spacing()
            s, c, m = crowded(13)
            m[29]["world_x"] = 195
            for f in range(5):
                self.assertIsNone(act(pilot, f, s, c, m, UP, guarded=guarded))
            step = act(pilot, 5, s, c, m, UP, guarded=guarded)
            if guarded:
                self.assertEqual(step[0], DOWN)
            else:
                self.assertIsNone(step)

    def test_an_order_or_prompt_cancels_reversal(self):
        for lock in (True, False):
            pilot = solo_spacing.Spacing()
            s, c, m = crowded(5)
            s["players"][1]["lane_y"] = 176
            for frame in range(5):
                self.assertEqual(act(pilot, frame, s, c, m)[0], UP)
            if not lock:
                s["prompt"] = "choice"
            self.assertIsNone(act(pilot, 5, s, c, m, UP, lock=lock, guarded=True))


class LandingWave(unittest.TestCase):
    def setup_hop(self, role=5, goal="auto", mode="N"):
        self.ai = live_solo.Pilot(goal, mode=mode)
        self.s, self.c, self.m, self.p, self.e = scene(role, gap=-90, target=26)
        self.s.update(chapter=2, chapter_signal=2, phase_byte=2, section_signal=3,
                      boss=dict(slot=1, name="曹仁", hp_pixels=704))
        self.p.update(lane_y=172, panel_closed=True, score=11000)
        self.e["shape"] = self.s["sprites"][1][-1] = CAO_HOP[0]
        self.c[28]["hp"] = 704
        self.m[36]["world_y"] = 199
        self.m[28].update(mode=3, world_y=168, vertical_offset=-6)

    def tick(self, f):
        return self.ai.decide(f, self.s, self.c, self.m)[0]

    def test_wait_out_the_landing_wave_before_returning_to_the_gate(self):
        for role in (5, 13):
            self.setup_hop(role)
            self.assertEqual(self.tick(500), DOWN)
            self.e["shape"] = self.s["sprites"][1][-1] = 123
            self.m[28].update(mode=2, vertical_offset=0)
            self.assertEqual(self.tick(501), DOWN)
            self.m[36]["world_y"] = 209
            self.p["lane_y"] = 182
            for frame in range(502, 525):
                self.assertEqual(self.tick(frame), 0)
            self.tick(525)
            self.assertFalse(self.ai.guard.close.wave.lanes)
            self.assertNotIn("等冲击波", self.ai.labels[1])

    def test_guard_the_last_gate_strike_only_before_the_flood(self):
        for role in (5, 13):
            for stage in (0, 1, 2, 3):
                self.setup_hop(role)
                self.s["camera"] = {"x": 0, "y": 27}
                self.s["dam"] = dict(stage=stage, xywh=[1283, 0, 320, 200])
                self.m[36].update(world_x=1306, world_y=162)
                self.m[28].update(world_x=1125, world_y=176, vertical_offset=-56)
                self.p["lane_y"] = 135
                self.assertEqual(self.tick(100), LEFT | C if role == 5 and stage == 2 else DOWN)

    def test_once_when_a_guard_held_against_the_dam_is_about_to_break(self):
        for why in ("good", "long", "alone", "low", "safe", "far", "committed", "stale", "rising", "gap", "over"):
            self.setup_hop()
            self.s["camera"] = {"x": 0, "y": 27}
            self.s["dam"] = dict(stage=2, xywh=[1283, 0, 320, 200])
            self.m[36].update(world_x=1306, world_y=162)
            self.m[28].update(world_x=1096 if why == "far" else 1115 if why == "long" else 1155, world_y=176,
                              vertical_offset=-57 if why == "safe" else -23)
            self.c[36]["hp"] = 24 if why == "low" else 49
            if why != "alone":
                self.c[29] = dict(role=50, hp=69)
                self.m[29] = foot(1179, 166)
                self.s["enemies"].append(dict(self.e, slot=2, shape=123))
            self.ai.guard_keys = {1: LEFT | C}
            self.ai.city.gate = 0, 2
            self.ai.route = None if why == "over" else (UP | LEFT, "白河水闸对线")
            self.ai.gate_arc = 15 if why == "gap" else 16, 28, -18 if why == "rising" else -28
            self.ai.guard.close.wave.lanes[28] = (17, 176)
            self.ai.guard.close.wave.steps[1] = (16 if why == "stale" else 17, 10, 28, 162, 176)
            if why == "committed":
                self.ai.cast = (15, LEFT, 28, 49, 5, "46B")
            self.ai._hold_gate(17, self.s, self.c, self.m)
            self.assertEqual(self.ai.guard_keys[1], A | B if why in ("good", "long") else LEFT | C, why)
            if why in ("good", "long"):
                self.assertIn(1, self.ai.guard.escape.attempts)
                self.ai.guard_keys = {1: LEFT | C}
                self.ai._hold_gate(17, self.s, self.c, self.m)
                self.assertEqual(self.ai.guard_keys[1], LEFT | C)

    def test_known_expert_training_and_nonautomatic_runs_stay_unchanged(self):
        for reason in ("known", "expert", "score", "training", "other", "form", "pause", "other_seat"):
            self.setup_hop(role=8 if reason == "other" else 5,
                           goal="score" if reason == "score" else "auto",
                           mode="R" if reason == "expert" else "N")
            if reason == "known":
                self.ai.counsel.uses = 1
            if reason == "training":
                self.ai.counsel.training = True
            if reason == "form":
                self.c[36]["form"] = 13
            if reason == "pause":
                self.s["pause_combat"] = True
            if reason == "other_seat":
                self.s["players"][2] = dict(self.p)
            self.tick(700)
            self.assertFalse(self.ai.guard.close.wave.lanes, reason)

    def test_stuck_hop_response_requires_grounded_facing_and_nearby_swing(self):
        self.setup_hop()
        self.m[28].update(world_y=216, vertical_offset=-14)
        for frame in range(5):
            self.assertEqual(self.tick(frame), UP)
        self.assertEqual(self.tick(5), LEFT | C)
        self.m[36]["mode"] = 3
        self.assertFalse(self.tick(6) & C)

    def test_keep_moving_when_ground_position_changes(self):
        self.setup_hop()
        self.m[28].update(world_y=216, vertical_offset=-14)
        for f in range(7):
            self.m[36]["world_y"] = 199 - f
            self.assertEqual(self.tick(f), UP)

    def test_no_enemy_cue_no_extended_ground_response(self):
        self.setup_hop()
        self.e["shape"] = self.s["sprites"][1][-1] = 123
        self.tick(810)
        self.assertFalse(self.ai.guard.close.wave.lanes)


class Interception(unittest.TestCase):
    def setUp(self):
        self.ai = solo_spacing.Spacing()
        self.s, self.c, self.m, self.p, _ = scene(5, gap=103, target=54)
        self.p.update(lives_with_current=1)
        self.s.update(chapter=3, chapter_signal=3)
        self.m[28]["mode"] = 3

    def move(self, tick=7, key=0, busy=False):
        return self.ai.intercept(tick, self.s, self.c, self.m, key, busy=busy)

    def street(self):
        self.s.update(chapter=2, chapter_signal=2, phase_byte=5)
        self.c[36]["hp"] = 50
        self.c[28].update(role=59, form=59)
        self.m[28]["world_y"] = self.m[36]["world_y"] = 177

    def test_street_charge_unlocks_the_turn_on_baihe_archers_only(self):
        self.street()
        self.assertEqual(self.move()[0], RIGHT | A)
        self.assertIsNone(self.move(14))
        self.s["phase_byte"] = 2
        self.m[28]["world_x"] = self.m[36]["world_x"] - 85
        self.assertIsNone(self.move(15))
        self.c[28].update(role=60, form=60)
        self.assertEqual(self.move(16)[0], LEFT | A)
        self.s["boss"] = {"name": "曹仁"}
        self.assertIsNone(self.move(24))
        self.s.pop("boss")
        self.assertIsNone(self.move(25))

    def test_street_does_not_claim_a_turn_before_a_confirmed_charge(self):
        self.street()
        for row, key, value in ((self.p, "lives_with_current", 2), (self.c[36], "hp", 51),
                                (self.c[28], "role", 60), (self.m[28], "mode", 2),
                                (self.m[28], "world_y", 196), (self.m[28], "vertical_offset", -6),
                                (self.s, "phase_byte", 2), (self.s, "prompt", True)):
            before = row.get(key)
            row[key] = value
            self.assertIsNone(self.move(), (key, value))
            row[key] = before
        self.assertIsNone(self.move(busy=True))
        self.assertIsNone(self.move(key=B))
        self.s["players"][2] = {}
        self.assertIsNone(self.move())

    def test_dont_turn_into_a_different_lane(self):
        for side in (-1, 1):
            self.ai = solo_spacing.Spacing()
            self.m[28]["world_y"] = self.m[36]["world_y"] + side * 19
            self.assertIsNone(self.move())
            self.m[28]["world_y"] -= side
            self.assertEqual(self.move()[0], RIGHT | A)

    def test_cooldown_then_recheck_target_side_and_health(self):
        self.assertEqual(self.move()[0], RIGHT | A)
        self.m[28]["world_x"] = 90
        self.assertIsNone(self.move(14))
        self.assertEqual(self.move(15)[0], LEFT | A)
        self.c[28]["hp"] = 0
        self.assertIsNone(self.move(23))

    def test_no_contact_or_already_busy(self):
        for row, key, value in ((self.p, "lives_with_current", 2), (self.c[36], "form", 13),
                                (self.c[28], "role", 59), (self.m[28], "world_y", 234),
                                (self.m[28], "world_x", None), (self.m[36], "vertical_offset", -6),
                                (self.s, "chapter", 2), (self.s, "prompt", True)):
            before = row.get(key)
            row[key] = value
            self.assertIsNone(self.move(), (key, value))
            row[key] = before
        for k in (LEFT | C, B, RIGHT | D):
            self.assertIsNone(self.move(key=k))
        self.assertIsNone(self.move(busy=True))


class CrowdedStart(unittest.TestCase):
    def setUp(self):
        self.ai = live_solo.Pilot(mode="N")
        self.s, self.c, self.m, p, e = scene(13, gap=114, target=53)
        self.s.update(chapter=2, chapter_signal=2, phase_byte=0, section_signal=0)
        p.update(lane_y=184, panel_closed=True, score=11000, gauge_full=3)
        self.s["sprites"][0][5] = 1
        self.m[36]["world_y"] = 184
        self.m[28].update(mode=3, world_y=187)
        for slot, dx, dy in ((2, -32, -1), (3, -31, -10), (4, -148, 10)):
            self.s["enemies"].append(dict(e, slot=slot, center_x=170 + dx, lane_y=184 + dy))
            self.c[27 + slot] = dict(self.c[28])
            self.m[27 + slot] = foot(170 + dx, 184 + dy)

    def tick(self, frame):
        return self.ai.decide(frame, self.s, self.c, self.m)[0]

    def test_cancel_before_the_first_direction_then_finish_the_dodge(self):
        for f in range(15):
            self.assertEqual(self.tick(f), UP)
            self.assertIsNone(self.ai.duel.cast)
        self.tick(15)
        self.tick(16)
        self.assertIsNone(self.ai.spacing.step)
        self.assertTrue(self.tick(17) & A)

    def test_an_already_started_motion_is_not_silently_broken(self):
        self.m[28]["mode"] = 2
        self.assertEqual(self.tick(10), DOWN)
        self.m[28]["mode"] = 3
        self.assertEqual(self.tick(11), DOWN)
        self.assertEqual(self.tick(12), DOWN)
        self.assertEqual(self.tick(13), DOWN | LEFT)
        self.tick(14)
        self.tick(15)
        self.assertEqual(self.tick(16), LEFT | B)


if __name__ == "__main__":
    unittest.main()
