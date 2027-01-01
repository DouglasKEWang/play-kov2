import unittest

if __package__:
    from . import live_solo, live_tomb_pair as pair
    from .live_crane_meal import CraneMeal
    from .pgm import A, B, C, D, LEFT, RIGHT, UP
    from .test_live_tactics import body, scene
else:
    import live_solo
    import live_tomb_pair as pair
    from live_crane_meal import CraneMeal
    from pgm import A, B, C, D, LEFT, RIGHT, UP
    from test_live_tactics import body, scene


def approach(duo=True):
    s, c, m = scene(who=5)
    s.update(chapter=6, chapter_signal=6, phase_byte=2, section_signal=4,
             camera=dict(x=1600, y=16), enemies=[],
             drops=[dict(source="crane_approach", kind="food", observed_heal_pixels=34,
                         center_x=113, lane_y=213)])
    c[28]["hp"] = 0
    c[36]["hp"] = 43
    m[36] = body(1713, 229)
    if duo:
        other, cc, _ = scene(seat=2)
        s["players"][2] = other["players"][2]
        c[37] = cc[37]
        c[37]["hp"] = 26
        m[37] = body(1696, 236)
    for p in s["players"].values():
        p.update(hp_width=112)
    return s, c, m


class MealTests(unittest.TestCase):
    def test_real_health_decides_and_other_player_keeps_moving(self):
        s, c, m = approach()
        ai = CraneMeal()
        s["players"][1]["hp_pixels"] = 3
        self.assertEqual(ai.poll(1, s, c, m, (LEFT, RIGHT))[1], (LEFT, A))
        c[37]["hp"] += 34
        s["drops"].clear()
        self.assertIsNone(ai.poll(2, s, c, m, (0, 0)))
        self.assertEqual(ai.receipt, (2, 2, 26, 60))

    def test_backtrack_only_before_the_escort_is_active(self):
        s, c, m = approach()
        m[36], m[37] = body(2000, 245), body(2001, 244)
        s["players"][1]["weapon_id_hint"] = "0x0262"
        s["players"][2].update(weapon_id_hint="0x0243", gauge_full=0)
        c[37]["hp"] = 9
        ai = CraneMeal()
        self.assertEqual(ai.poll(1, s, c, m, (RIGHT, RIGHT))[1], (RIGHT, LEFT | UP))
        c[28] = dict(role=65, form=65, hp=120)
        m[28] = body(1980, 175, 2)
        self.assertIsNone(ai.poll(2, s, c, m, (RIGHT, RIGHT)))
        m[28] = body(1980, 175, 1)
        m[37] = body(1735, 235)
        self.assertEqual(ai.poll(3, s, c, m, (LEFT, LEFT))[1], (LEFT, A))
        s["drops"].clear()
        c[37]["hp"] = 43
        self.assertIsNone(ai.poll(5, s, c, m, (LEFT, LEFT)))
        self.assertEqual(ai.receipt, (5, 2, 9, 43))

    def test_solo_tomb_variants_share_the_pre_crane_meal(self):
        for section in (3, 7):
            s, c, m = approach(False)
            s["section_signal"] = section
            c[36]["hp"] = 112
            self.assertIsNone(CraneMeal().poll(0, s, c, m, (RIGHT,)))
            c[36]["hp"] = 76
            self.assertEqual(CraneMeal().poll(1, s, c, m, (RIGHT,))[1], (A,))
            s["section_signal"] = 6
            self.assertIsNone(CraneMeal().poll(2, s, c, m, (RIGHT,)))

    def test_solo_near_full_recovers_to_limit(self):
        s, c, m = approach(False)
        ai = CraneMeal()
        c[36]["hp"] = 100
        self.assertEqual(ai.poll(1, s, c, m, (RIGHT,))[1], (A,))
        c[36]["hp"] = 112
        self.assertIsNone(ai.poll(2, s, c, m, (RIGHT,)))
        self.assertEqual(ai.receipt, (2, 1, 100, 112))
        self.assertIsNone(CraneMeal().poll(4, s, c, m, (RIGHT,)))

    def test_slow_pickup_must_start_at_the_food_and_never_resend(self):
        for distance, age, expected in ((7, 19, (19, 1, 3, 37)), (72, 19, None), (7, 23, None)):
            s, c, m = approach()
            ai = CraneMeal()
            c[36]["hp"] = 3
            self.assertEqual(ai.poll(0, s, c, m, (RIGHT, RIGHT))[1], (A, RIGHT))
            m[36] = body(1720, 235, 3)
            self.assertIsNone(ai.poll(6, s, c, m, (RIGHT, RIGHT)))
            self.assertIsNone(ai.poll(14, s, c, m, (RIGHT, RIGHT)))
            m[36] = body(1713+distance, 235, 2)
            c[36]["hp"] = 37
            self.assertIsNone(ai.poll(age, s, c, m, (RIGHT, RIGHT)))
            self.assertEqual(ai.receipt, expected)

    def test_solo_generic_loot_does_not_chase_the_meal_through_a_fight(self):
        s, c, m = approach(False)
        ai = live_solo.Pilot()
        s["drops"][0].update(center_x=330, lane_y=176)
        self.assertIsNone(ai._take(10, s, s["players"][1], []))
        self.assertIsNone(CraneMeal().poll(10, s, c, m, (RIGHT,)))

    def test_retry_is_bounded_and_an_unrelated_heal_cannot_count(self):
        for elapsed, hp, lives in ((2, 28, 1), (13, 60, 1), (3, 60, 0)):
            s, c, m = approach()
            ai = CraneMeal()
            ai.poll(0, s, c, m, (0, RIGHT))
            c[37]["hp"] = hp
            s["players"][2]["lives_with_current"] = lives
            self.assertIsNone(ai.poll(elapsed, s, c, m, (0, RIGHT)))
            self.assertIsNone(ai.receipt)
        s, c, m = approach()
        ai = CraneMeal()
        out = [ai.poll(f, s, c, m, (0, RIGHT)) for f in range(32)]
        self.assertEqual([f for f, step in enumerate(out) if step and step[1][1] == A], [0, 3, 6])

    def test_only_the_safe_moment_under_a_distant_crane(self):
        s, c, m = approach()
        c[36]["hp"] = 9
        c[28].update(hp=704, role=44, form=44)
        s.update(section_signal=5, boss=dict(name="左慈"))
        m[28] = body(1500, 178, 3, -85)
        m[36] = body(1750, 237)
        ai = CraneMeal()
        self.assertIsNone(ai.poll(1, s, c, m, (0, 0)))
        self.assertEqual(ai.poll(2, s, c, m, (0, 0))[1], (LEFT | UP, 0))
        m[28] = body(1760, 229, 3, -85)
        self.assertIsNone(ai.poll(3, s, c, m, (0, 0)))
        m[28] = body(1500, 178, 3, -25)
        self.assertIsNone(ai.poll(4, s, c, m, (0, 0)))

    def test_nearby_soldier_or_unknown_seat_prevents_pickup(self):
        s, c, m = approach()
        c[28]["hp"] = 40
        m[28] = body(1670, 236, 3)
        self.assertIsNone(CraneMeal().poll(1, s, c, m, (0, RIGHT)))
        c[28]["hp"] = 0
        for bad in (dict(hp_width=None), dict(character_id=None), dict(form_hint="将令")):
            s, c, m = approach()
            s["players"][1].update(bad)
            self.assertIsNone(CraneMeal().poll(1, s, c, m, (0, RIGHT)))

    def test_no_chase_on_unrecognized_drop_or_competing_action(self):
        s, c, m = approach()
        self.assertIsNone(CraneMeal().poll(0, s, c, m, (0, RIGHT), busy=True))
        for key in (B, C, D):
            self.assertIsNone(CraneMeal().poll(0, s, c, m, (key, RIGHT)))
        for field in ("hit_lanes", "pause_combat", "exit_hint", "prompt", "transition"):
            self.assertIsNone(CraneMeal().poll(0, dict(s, **{field: True}), c, m, (0, RIGHT)))
        d = s["drops"][0]
        for diff in (dict(source=None), dict(lane_y=None), dict(kind="score"),
                     dict(center_x=250), dict(observed_heal_pixels=None)):
            state = dict(s, drops=[dict(d, **diff)])
            self.assertIsNone(CraneMeal().poll(0, state, c, m, (0, RIGHT)))


class CraneSpacingTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = approach()
        self.s["players"][1].update(gauge_full=1)
        self.c[28].update(hp=420, role=44, form=44)
        self.m[28] = body(1694, 212, 8, -85)
        self.ai = pair.TombPair()
        self.ai.slot, self.ai.equipment = 28, ("0x024D", "0x0243")
        self.ai.line = pair._WIND

    def test_latch_only_after_real_meal_and_on_same_crane(self):
        ai = self.ai
        ai._regroup(self.s, self.c, self.m)
        self.assertEqual(ai.line, pair._WIND)
        ai.fed = True
        ai._regroup(self.s, self.c, self.m)
        self.assertEqual(ai.line, pair._FLANK)
        ai.line = pair._WIND
        self.m[28]["world_x"] = 1886
        ai._regroup(self.s, self.c, self.m)
        self.assertEqual(ai.line, pair._FLANK)
        self.c[29], self.m[29] = self.c[28], self.m[28]
        ai.line, ai.slot = pair._WIND, 29
        ai._regroup(self.s, self.c, self.m)
        self.assertEqual(ai.line, pair._WIND)

    def test_keep_fire_fan_and_early_fight_unchanged(self):
        self.ai.fed = True
        for weapon, hp in (("0x024C", 300), ("0x024D", 704)):
            self.ai.equipment = weapon, "0x0243"
            self.c[28]["hp"] = hp
            self.ai._regroup(self.s, self.c, self.m)
            self.assertEqual(self.ai.line, pair._WIND)

    def test_close_distance_only_when_charge_is_spent(self):
        self.ai.fed = True
        self.ai.line = pair._COVER
        self.m[28]["world_x"] = 1520
        self.ai._regroup(self.s, self.c, self.m)
        self.assertEqual(self.ai.line, pair._COVER)
        self.s["players"][1].update(gauge_full=0)
        self.ai._regroup(self.s, self.c, self.m)
        self.assertEqual(self.ai.line, pair._CLOSE)
