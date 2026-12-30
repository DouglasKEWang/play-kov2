"""Only the first bridge fight, with a critically wounded caster and one life each."""
import unittest

if __package__:
    from . import live_tactics, live_throw, test_live_bridge, test_live_menghuo
    from .live_duo import Controller
    from .test_live_tactics import pack, scene
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
else:
    import live_tactics, live_throw, test_live_bridge, test_live_menghuo
    from live_duo import Controller
    from test_live_tactics import pack, scene
    from pgm import A, B, C, DOWN, LEFT, RIGHT, UP


class BridgeCover(unittest.TestCase):
    def setUp(self):
        case = test_live_bridge.BridgeTest()
        case.setUp()
        self.b, self.s, self.c, self.m = case.b, case.s, case.c, case.m
        self.pair, self.targets = case.pair, case.targets
        self.c[36]["hp"], self.c[37]["hp"] = 13, 40

    def step(self, f, guarded=(), *, low=True, rematch=False, recruit=False):
        self.b.observe(f, self.s, self.c, recruit=recruit, rematch=rematch, low_pair=low)
        return self.b.poll(f, self.s, self.c, self.m, self.pair, self.targets, guarded, (), busy=False)

    def test_keep_the_existing_openings_and_other_objectives(self):
        for args in (dict(low=False), dict(rematch=True), dict(recruit=True)):
            self.assertIsNone(self.step(1, **args))
        self.c[37]["hp"] = 16
        self.assertIsNone(self.step(4))
        self.c[37]["hp"] = 40
        self.assertIsNone(self.step(5))
        self.assertEqual(self.step(10, {1}), (2, DOWN, "子龙朱雀压制张郃"))
        self.assertTrue(self.b.emergency)
        self.assertTrue(self.b.cover)

    def test_first_round_requires_both_identified_last_lives(self):
        for changed in ("life", "portrait", "form", "third", "ok"):
            with self.subTest(changed=changed):
                self.setUp()
                if changed == "life":
                    self.pair[1]["lives_with_current"] = 2
                if changed == "portrait":
                    self.pair[2]["character_id"] = 7
                if changed == "form":
                    self.c[36]["form"] = 13
                if changed == "third":
                    self.pair[3] = {}
                ctrl = Controller(recruit_zhang_he=False)
                ctrl.special.begin(1, self.s, self.c, self.m)
                self.step(1, low=ctrl.special.low_pair)
                self.assertEqual(self.b.cover, changed == "ok")

    def test_cover_after_a_saved_hit_preserves_a_short_rush_and_spaces_casts(self):
        self.c[36]["hp"] = 23
        self.pair[1]["gauge_full"] = 2
        for p in self.pair.values():
            pack(p, (live_throw.WATER, 1))
        self.assertEqual(self.step(10, {1}), (2, LEFT, "猛龙出闸压制张郃"))
        self.assertTrue(self.b.cover)
        self.assertFalse(self.b.launcher)
        self.assertFalse(self.b.backed)
        self.assertFalse(self.b.fan)
        self.assertEqual(self.b.next_turn, 108)
        pack(self.pair[1], (live_throw.WATER, 2))
        self.step(15)
        self.assertFalse(self.b.cover)

    def test_before_b_does_not_spend_a_full_cooldown(self):
        self.assertEqual(self.step(40)[1], LEFT)
        self.assertIsNone(self.step(41, {1}))
        self.assertLess(self.b.cool[1], 40 + 245)
        self.assertIsNone(self.step(42))
        for f in range(115, 120):
            key = self.step(f, {2})
        self.assertEqual(key[1], RIGHT | B)
        self.assertIsNone(self.step(120, {1}))
        self.assertEqual(self.b.cool[1], 115 + 245)

    def _critical(self):
        self.c[36]["hp"], self.c[37]["hp"] = 7, 16
        for p in self.pair.values():
            pack(p, (live_throw.WATER, 1))

    def test_both_critical_keep_normal_spear_range_and_independent_refills(self):
        self._critical()
        self.assertEqual(self.step(10, {1}), (2, LEFT, "猛龙出闸压制张郃"))
        self.assertTrue(self.b.fragile and self.b.cover and self.b.emergency)
        self.assertFalse(self.b.backed or self.b.launcher or self.b.stocked)
        self.assertEqual(self.b.next_turn, 78)
        pack(self.pair[1])
        self.step(11)
        self.assertTrue(self.b.fragile)
        self.step(13)
        self.assertFalse(self.b.fragile)

    def test_never_assume_a_final_exchange_without_confirmed_supplies(self):
        for issue in ("water", "stack", "fan", "spear", "gauge", "life", "form", "late", "rematch"):
            with self.subTest(issue=issue):
                self.setUp()
                self._critical()
                if issue == "water":
                    pack(self.pair[1])
                if issue == "stack":
                    pack(self.pair[2], (live_throw.WATER, 2))
                if issue == "fan":
                    self.pair[1]["weapon_id_hint"] = "0x024C"
                if issue == "spear":
                    self.pair[2]["weapon_id_hint"] = "0x0242"
                if issue == "gauge":
                    self.pair[2]["gauge_full"] = 0
                if issue == "life":
                    self.pair[1]["lives_with_current"] = 2
                if issue == "form":
                    self.c[37]["form"] = 99
                if issue == "late":
                    self.step(9, low=False)
                self.step(10, rematch=issue == "rematch")
                self.assertFalse(self.b.fragile)

    def test_critical_spear_after_both_players_have_finished_their_bottles(self):
        self._critical()
        self.pair[1]["weapon_id_hint"] = "0x024C"
        self.c[36]["hp"], self.c[37]["hp"] = 21, 3
        self.step(10)
        self.assertTrue(self.b.enabled and self.b.cover and self.b.fragile)
        self.assertFalse(self.b.launcher)
        self.m[28].update(mode=3, world_x=150, world_y=177, vertical_offset=0)
        self.m[37].update(mode=2, world_x=195, world_y=180, vertical_offset=0)
        def escape(busy=False):
            keys, reasons = ({2: UP}, {2: "箭矢"}) if busy else ({}, {})
            self.b.long_reach(self.s, self.c, self.m, keys, reasons)
            return keys.get(2)
        pack(self.pair[1])
        self.assertIsNone(escape())
        pack(self.pair[2])
        self.assertEqual(escape(True), UP)
        self.assertEqual(escape(), A | B)
        self.assertIsNone(escape())

    def test_close_sweep_stays_off_line_and_preserves_other_defenses(self):
        self._critical()
        self.step(10)
        self.m[28].update(mode=8, world_y=172)
        self.m[36]["world_y"] = 163
        self.m[37]["world_y"] = 188

        def dodge(second=0, note="张郃起身或穿身，保持错线"):
            keys, reasons = {1: UP, 2: second}, {1: "张郃起身或穿身，保持错线", 2: note}
            self.b.long_reach(self.s, self.c, self.m, keys, reasons)
            return keys

        self.assertEqual(dodge(), {1: DOWN, 2: DOWN})
        self.assertEqual(dodge(LEFT | C), {1: DOWN, 2: LEFT | C})
        self.assertEqual(dodge(UP, "骑兵冲刺"), {1: DOWN, 2: UP})
        self.m[28].update(mode=3, world_y=213)
        self.m[36]["world_y"] = 183
        self.assertEqual(dodge(), {1: 0, 2: UP})
        self.m[37]["mode"] = 6
        self.assertEqual(dodge(), {1: 0, 2: 0})
        self.s["prompt"] = "choice"
        self.assertEqual(dodge(), {1: UP, 2: 0})

    def test_last_spear_checks_before_spending_two_remaining_bars(self):
        case = test_live_menghuo.LastSpearTests()
        case.start()
        case.c[30]["hp"], case.c[37]["hp"] = 281, 18
        case.m[30].update(world_x=307, world_y=176, mode=8)
        case.s["players"][2]["gauge_full"] = 2
        case.rule.cover = True
        self.assertIsNone(case.call(1))
        case.rule.fragile = True
        case.c[37]["hp"] = 8
        self.assertIsNone(case.call(2))
        case.c[37]["hp"] = 18
        self.assertIsNone(case.call(3, {2}))
        self.assertEqual(case.call(4), DOWN)
        case.m[30]["world_y"] = 120
        self.assertIsNone(case.call(5))
        case.m[30]["world_y"] = 176
        self.assertEqual(case.call(99), DOWN)
        case.m[30]["world_x"] += 200
        self.assertIsNone(case.call(100))
        case.m[30]["world_x"] -= 200
        self.assertEqual([case.call(f) for f in range(200, 207)][-1], RIGHT | B)
        case.c[30]["hp"] = 249
        self.assertIsNone(case.call(207))

    def test_only_a_confirmed_rush_with_a_partner_can_change_the_guard(self):
        self.step(1)
        self.m[37]["world_y"] += 6

        def response(cue="张郃正面突进"):
            guarded, reasons = {2: RIGHT | C}, {2: cue}
            self.b.sidestep(self.c, self.m, guarded, reasons)
            return guarded[2]

        self.assertEqual(response(), DOWN)
        self.assertEqual(response("张郃近身起手"), RIGHT | C)
        self.c[30] = dict(role=41, form=41, hp=352)
        self.assertEqual(response(), RIGHT | C)
        self.c[30]["hp"] = 0
        self.c[36]["hp"] = 0
        self.assertEqual(response(), RIGHT | C)

    def test_cover_permits_only_a_safe_self_refill(self):
        s, c, m = scene(who=5, seat=1)
        s.update(chapter=3, chapter_signal=3, phase_byte=1, section_signal=4,
                 boss=dict(name=live_throw.BOSSES[32], slot=1, hp_pixels=330))
        c[28] = dict(role=32, form=32, hp=330)
        p = s["players"][1]
        p["gauge_full"] = 0
        pack(p, (live_throw.WATER, 1), (live_throw.GOLD, 2))
        use = live_tactics.Tactics(mission=True, last_spear=True)
        use.bridge_refill = use.bridge_water_only = True
        self.assertEqual([(a.code, a.give) for a in use._options(500, s, c, m, {1})],
                         [(live_throw.WATER, False)])
        m[28]["world_x"] = m[36]["world_x"] + 50
        self.assertFalse(list(use._options(500, s, c, m, {1})))

    def test_after_the_handoff_move_off_line_then_check_the_wave(self):
        case = test_live_menghuo.LastSpearTests()
        case.start()
        case.c[30]["hp"], case.c[37]["hp"] = 145, 33
        case.m[30].update(world_x=284, world_y=203)
        self.assertIsNone(case.call(1))
        case.rule.cover = True
        self.assertEqual(case.call(2), UP)
        self.assertIsNone(case.call(3, {2}))
        case.m[30].update(world_x=237, world_y=202)
        self.assertEqual(case.call(4), DOWN)
        case.m[30]["world_y"] += 40
        self.assertIsNone(case.call(5))
