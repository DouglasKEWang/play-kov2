"""Synthetic boundary tests for two tomb waves, independent of saves or FBNeo."""
from unittest import TestCase, main
if __package__:
    from .live_tomb_entry import TombEntry, TombSwords, _Seat
    from .pgm import A, B, D, DOWN, LEFT, RIGHT, UP
else:
    from live_tomb_entry import TombEntry, TombSwords, _Seat
    from pgm import A, B, D, DOWN, LEFT, RIGHT, UP


def body(x, y, state=2, z=0):
    return dict(world_x=x, world_y=y, mode=state, vertical_offset=z)


def unit(role):
    return dict(role=role, form=role, hp=90)


class TwoWaves(TestCase):
    def setUp(self):
        self.ctrl = TombSwords()
        self.s = dict(chapter=6, chapter_signal=6, phase_byte=2, section_signal=3,
                      players={1: dict(panel_closed=True, character_id=5, weapon_id_hint="0x024C", gauge_full=2),
                               2: dict(panel_closed=True, character_id=11, weapon_id_hint="0x0243", gauge_full=1)})
        self.c = {36: unit(5), 37: unit(13), 28: unit(65), 29: unit(65), 34: unit(56)}
        self.m = {36: body(279, 202), 37: body(354, 197), 28: body(370, 182),
                  29: body(492, 201), 34: body(1410, 181, 8)}
        self.at = 91

    def sample(self, gap=1, keys=(UP, UP | A), busy=False):
        self.at += gap
        order = self.ctrl.poll(self.at, self.s, self.c, self.m, keys, busy=busy)
        return order and order[1]

    def start(self):
        for _ in range(4):
            self.assertEqual(self.sample(), (LEFT, UP | A))

    def second(self):
        self.start()
        for _ in range(4):
            self.assertEqual(self.sample(), (RIGHT | B, UP | A))
        self.s["players"][1]["gauge_full"] -= 1
        self.assertIsNone(self.sample())
        self.s["section_signal"] = 4
        self.m.update({36:body(523, 195), 37:body(526, 197),
                       28:body(345, 160, 1, -154), 29:body(481, 178, 1, -126)})
        self.assertEqual(self.sample(), (DOWN, DOWN))

    def test_front_group_needs_real_enemies_reserve_and_partner(self):
        for key, value in [(28,body(370,182,0)), (29,body(492,201,1,-55)),
                           (29,body(980,210)), (28,body(180,196)), (37,body(204,217)),
                           (36,body(279,202,2,-3))]:
            with self.subTest(slot=key, body=value):
                prior = self.m[key]
                self.m[key] = value
                self.assertIsNone(self.sample())
                self.m[key] = prior
        self.s["players"][1]["gauge_full"] = 1
        self.assertIsNone(self.sample())
        self.s["players"][1]["gauge_full"] = 2
        self.s["enemies"] = [{"slot": 7}]
        self.assertIsNone(self.sample())
        self.s["enemies"] = []
        self.assertEqual(self.sample(), (LEFT, UP | A))

    def test_block_if_unsafe_before_b(self):
        for cause in ("hit","side","far","lane","panel","gauge","prompt","replaced","frame","busy",
                      "wrong weapon","changed form","idle partner","extra","using item","suspended","boss","pause","cold"):
            with self.subTest(cause=cause):
                self.setUp()
                self.start()
                if cause == "idle partner": self.m[37]["mode"] = 0
                if cause == "hit": self.m[36]["mode"] = 8
                if cause == "side": self.m[28]["world_x"] = 258
                if cause == "far": self.m[28]["world_x"] = 500
                if cause == "lane": self.m[28]["world_y"] = 100
                if cause == "panel": self.s["players"][2]["open_panel"] = "items"
                if cause == "gauge": self.s["players"][1]["gauge_full"] = 1
                if cause == "prompt": self.s["prompt"] = True
                if cause == "replaced":
                    self.m[30] = self.m.pop(29)
                    self.c[30] = self.c.pop(29)
                if cause == "wrong weapon": self.s["players"][1]["weapon_id_hint"] = "0x024D"
                if cause == "changed form": self.c[37]["form"] = 7
                if cause == "extra": self.c[38] = unit(9)
                if cause == "suspended": self.s["position_suspended"] = True
                if cause == "boss": self.s["second_boss"] = {"hp": 500}
                if cause == "pause": self.s["pause_combat"] = True
                if cause == "cold": self.s["phase_byte"] = 4
                self.assertIsNone(self.sample(gap=2 if cause=="frame" else 1, busy=cause=="busy",
                                              keys=(D if cause=="using item" else UP, UP)))
                self.assertTrue(self.ctrl.done)

    def test_spending_two_bars_does_not_arm_the_second_wave(self):
        self.start()
        for _ in range(4):
            self.assertEqual(self.sample(), (RIGHT | B, UP | A))
        self.s["players"][1]["gauge_full"] = 0
        self.assertIsNone(self.sample())
        self.assertFalse(self.ctrl.spent)

    def test_cancel_only_a_suppressed_fan_move_on_the_same_tick(self):
        entry = TombEntry()
        self.s.update(camera=dict(x=100, y=0))
        for f in range(4):
            entry.poll(f, self.s, self.c, self.m)
        order = entry.poll(4, self.s, self.c, self.m)
        self.assertIsNotNone(order)
        self.assertIsNotNone(entry.seats[0].move)
        other = entry.seats[1].move
        self.assertFalse(entry.cancel_fan(6, order[1]))
        self.assertFalse(entry.cancel_fan(4, D))
        self.assertTrue(entry.cancel_fan(4, order[1]))
        self.assertIsNone(entry.seats[0].move)
        self.assertEqual(entry.seats[1].move, other)

    def test_ambush_requires_spend_and_both_above(self):
        self.second()
        self.assertIsNone(TombSwords().poll(1,self.s,self.c,self.m,(0,0)))
        self.ctrl.drop = None
        self.m[29]["vertical_offset"] = -10
        self.assertIsNone(self.sample())
        self.m[29] = body(549,178,1,-126)
        self.assertIsNone(self.sample())
        self.m[29] = body(481,178,1,-126)
        self.ctrl.spent = False
        self.assertIsNone(self.sample())

    def test_drop_and_each_seat_reacts(self):
        self.second()
        self.m[28]["vertical_offset"] = -28
        self.m[29]["vertical_offset"] = -40
        self.m[36]["world_y"] = self.m[37]["world_y"] = 220
        self.assertEqual(self.sample(), (DOWN, DOWN))
        self.assertEqual(self.sample(), (DOWN, DOWN))
        self.assertEqual(self.sample(), (DOWN, DOWN))
        self.assertEqual(self.sample(), (LEFT | DOWN, DOWN))
        self.assertEqual(self.sample(), (LEFT | DOWN, UP | A))
        self.m[37]["mode"] = 8
        self.assertEqual(self.sample(), (LEFT | DOWN, 0))
        self.assertEqual(self.sample(), (LEFT | A, 0))
        self.c[30] = unit(44)
        self.m[30] = body(371,183,1,-161)
        self.assertIsNone(self.sample())
        self.assertTrue(self.ctrl.done)

    def test_no_spend_confirmation_or_not_visible_until_after_window(self):
        self.start()
        for _ in range(4):
            self.assertEqual(self.sample(), (RIGHT | B, UP | A))
        for _ in range(24):
            self.assertIsNone(self.sample())
        self.s["players"][1]["gauge_full"] = 1
        self.assertIsNone(self.sample())
        self.assertFalse(self.ctrl.spent)
        self.s["section_signal"] = 4
        self.m.update({28:body(115, 160, 1, -154), 29:body(244, 178, 1, -126)})
        self.assertIsNone(self.sample())

    def test_panels_invalid_signals_during_ambush(self):
        for case in ("blade slot", "real bridge enemy", "bridge attack", "boss", "interrupted",
                     "vertical", "phase", "menu", "unknown damage", "inactive slot", "low edge"):
            with self.subTest(case=case):
                self.setUp()
                self.second()
                if case == "blade slot":
                    self.c[31] = self.c.pop(28)
                    self.m[31] = self.m.pop(28)
                if case == "real bridge enemy": self.s["enemies"] = [{"slot":7}]
                if case == "bridge attack": self.s["edge_attacks"] = [{"slot":7}]
                if case == "boss": self.s["boss"] = {"hp":400}
                if case == "interrupted": self.m[37]["mode"] = 8
                if case == "vertical": self.m[36]["vertical_offset"] = -38
                if case == "phase": self.s["phase_byte"] = 1
                if case == "menu": self.s["players"][1]["panel_closed"] = False
                if case == "unknown damage": self.c[28]["form"] = 78
                if case == "inactive slot": self.m[29]["mode"] = 0
                if case == "low edge": self.m[29]["world_x"] = None
                self.assertIsNone(self.sample())
                self.assertTrue(self.ctrl.done)

    def test_independent_target_and_cancel_on_loss(self):
        self.second()
        self.m[28] = body(403, 188, 1, -28)
        self.m[29] = body(580, 188, 1, -40)
        self.m[36]["world_x"] = 461
        self.m[37]["world_x"] = 538
        self.assertEqual(self.sample(), (DOWN, DOWN))
        self.assertEqual((self.ctrl.moves[1][3], self.ctrl.moves[2][3]), (28, 29))
        self.c[29]["hp"] = 0
        self.assertEqual(self.sample(), (DOWN, 0))
        self.assertNotIn(2, self.ctrl.moves)
        self.assertIn(1, self.ctrl.moves)

    def test_corridor_south_and_falling_spike_for_both_sections(self):
        for section in (3, 4):
            with self.subTest(section=section):
                p = _Seat(1, fan=True)
                self.assertEqual(p.cross(1, section, 192, 382, 218, [])[0], RIGHT | DOWN)
                self.assertEqual(p.cross(2, section, 192, 590, 239, [(620,239,0x79EF1C)])[0], RIGHT | B)
                p = _Seat(2, fan=True)
                p.wait = 24
                self.assertEqual(p.cross(70, section, 212, 385, 243, [(427,243,0x79EF1C)])[0], 0)
                self.assertEqual(p.cross(71, section, 212, 385, 243, [(427,243,0x79EF90)])[0], RIGHT | B)

    def test_exit_on_empty_wave_idle_or_lost_observation(self):
        for i in range(4):
            self.setUp()
            self.second()
            if i == 0:
                self.c[28]["hp"] = self.c[29]["hp"] = 0
            if i == 1:
                self.ctrl.drop = (self.at - 46, {28,29})
            if i == 2:
                self.ctrl.landed = self.at - 75
                self.ctrl.drop = (self.at - 755, {28,29})
            self.assertIsNone(self.sample(gap=2 if i == 3 else 1))
            self.assertTrue(self.ctrl.done)


if __name__ == "__main__":
    main()
