"""Verify the learned choices are relative, local and can relinquish the pad."""
import unittest

if __package__:
    from .live_fan_kings import FanKings, _LABELS, _POLICY, _rivals, _signals, _choose, _technique
    from .live_items import XIAHOU_SEAL
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
else:
    from live_fan_kings import FanKings, _LABELS, _POLICY, _rivals, _signals, _choose, _technique
    from live_items import XIAHOU_SEAL
    from pgm import A, B, C, DOWN, LEFT, RIGHT, UP


def body(x, y, mode=2, z=0):
    return dict(world_x=x, world_y=y, mode=mode, vertical_offset=z)


class FireFanTests(unittest.TestCase):
    def setUp(self):
        self.player = dict(character_id=5, lives_with_current=1, weapon_id_hint="0x024C",
                           gauge_full=0, inventory_slot_count=1, panel_closed=True,
                           item_candidates=[dict(id=XIAHOU_SEAL, slot=1, count=1)])
        self.s = dict(chapter=6, chapter_signal=6, phase_byte=8, section_signal=5,
                      players={1: self.player}, timer_hint=98)
        self.c = {36: dict(role=5, form=5, hp=79), 28: dict(role=44, form=44, hp=704),
                  29: dict(role=9, form=9, hp=704), 30: dict(role=22, form=22, hp=704)}
        self.m = {36: body(1488, 177), 28: body(1758, 220, 1, -120),
                  29: body(1694, 180, 8), 30: body(1714, 220, 8)}
        self.policy = FanKings()

    def act(self, f=1, busy=False):
        return self.policy.poll(f, self.s, self.c, self.m, busy=busy)

    def test_only_the_surviving_fire_fan_at_the_two_rulers(self):
        self.assertIsNone(self.act(busy=True))
        for patch in (dict(phase_byte=2), dict(players={1: self.player, 3: self.player}),
                      dict(transition="scoreboard"), dict(pause_combat=True),
                      dict(timer_hint=None), dict(position_suspended=True), dict(section_signal=7)):
            self.assertIsNone(self.policy.poll(1, dict(self.s, **patch), self.c, self.m))
        self.c[38] = dict(hp=1)
        self.assertIsNone(self.act())
        self.c.pop(38)
        self.c[30]["hp"] = 0
        self.assertIsNone(self.act())
        self.c[30]["hp"] = 704
        self.assertIsNotNone(self.act())

    def test_no_hand_off_during_entrance_or_with_a_missing_seal(self):
        self.m[29]["mode"] = 12
        self.assertIsNone(self.act())
        self.m[29]["mode"] = 2
        for patch in (dict(weapon_id_hint="0x024D"), dict(gauge_full=1),
                      dict(panel_closed=False, open_panel="items"), dict(character_id=14),
                      dict(inventory_slot_count=2), dict(item_candidates=[])):
            s = dict(self.s, players={1: dict(self.player, **patch)})
            self.assertIsNone(self.policy.poll(1, s, self.c, self.m))
        self.player["item_candidates"][0]["count"] = 0
        self.assertIsNone(self.act())

    def test_pose_is_independent_of_start_frame_scroll_score_and_damage(self):
        order = self.act()
        before = _rivals(self.c, self.m)
        for m in self.m.values():
            m["world_x"] -= 700
        self.s["timer_hint"] = 92
        self.c[36]["hp"] = 47
        self.player["score"] = 999
        self.assertEqual(before, _rivals(self.c, self.m))
        self.assertEqual(order, FanKings().poll(999, self.s, self.c, self.m))

    def test_tree_only_selects_short_techniques_and_never_operates_an_item(self):
        pair = _rivals(self.c, self.m)
        signals = _signals(175, pair, pair, 2)
        leaves = set()

        def trace(node):
            if isinstance(node, str):
                leaves.add(node)
                self.assertIn(node, _LABELS)
                keys, _ = _technique(node, 175, pair)
                self.assertLessEqual(sum(n for _, n in keys), 56)
                for key, n in keys:
                    self.assertGreater(n, 0)
                    self.assertFalse(key & ~(UP | DOWN | LEFT | RIGHT | A | B | C))
                return
            field, cut, yes, no = node
            self.assertIn(field, signals)
            self.assertIs(type(cut), int)
            trace(yes)
            trace(no)

        trace(_POLICY["tree"])
        self.assertTrue({"jab", "236A", "guard", "cross"} <= leaves)

    def test_wait_for_a_real_step_during_the_intro(self):
        for f in range(1, 103):
            if f == 23:
                self.m[29]["mode"] = self.m[30]["mode"] = 2
            self.assertEqual(self.act(f)[0], RIGHT)
            self.assertFalse(self.policy.duel.press)
        self.m[36]["world_x"] += 3
        self.m[29]["world_x"] -= 5
        self.assertEqual([self.act(f)[0] for f in range(103, 108)], [RIGHT, A, A, A, 0])
        self.assertIsNone(self.policy.approach)

    def test_hold_the_far_approach_until_the_lead_enters_range(self):
        self.m[36].update(world_x=1472, world_y=185)
        for f in range(1, 8):
            self.assertEqual(self.act(f)[0], 0)
            self.m[29]["mode"] = 2
            self.m[29]["world_x"] -= 4
        self.m[29]["world_x"] -= 2
        self.assertEqual([self.act(f)[0] for f in range(8, 14)], [RIGHT, RIGHT, A, A, A, 0])
        self.assertIsNone(self.policy.approach)

    def test_opening_stops_on_a_changed_attack_not_on_a_clock(self):
        for patch in (dict(mode=3), dict(vertical_offset=-40), dict(world_y=211)):
            self.policy = FanKings()
            self.assertEqual(self.act()[0], RIGHT)
            lead = self.m[29].copy()
            self.m[29].update(patch)
            self.act(2)
            self.assertIsNone(self.policy.approach)
            self.m[29] = lead
        self.policy = FanKings()
        for f in range(1, 182):
            self.act(f)
        self.assertIsNone(self.policy.approach)

    def test_pause_or_lead_change_cancels_the_first_tap(self):
        for queued in (False, True):
            for change in ("pause", "turn", "stun", "exit", "panel"):
                with self.subTest(queued=queued, change=change):
                    self.setUp()
                    self.assertEqual(self.act()[0], RIGHT)
                    self.m[36]["world_x"] += 3
                    if queued:
                        self.assertEqual(self.act(2)[0], RIGHT)
                        self.assertTrue(self.policy.duel.press)
                    if change == "pause":
                        self.s["pause_combat"] = True
                    elif change == "turn":
                        self.m[30].update(world_x=1680, world_y=180)
                    elif change == "panel":
                        self.player["open_panel"] = "items"
                    else:
                        self.m[36]["mode"] = 8 if change == "stun" else 12
                    self.assertEqual(self.act(3 if queued else 2)[0], 0)
                    self.assertFalse(self.policy.duel.press)
                    self.assertIsNone(self.policy.approach)

    def test_pause_keeps_the_pad_released_and_damage_precedes_suspension(self):
        self.act()
        self.s["pause_combat"] = True
        self.assertEqual([self.act(f)[0] for f in range(2, 20)], [0] * 18)
        self.assertFalse(self.policy.duel.press)
        self.s["position_suspended"] = True
        self.c[29]["hp"] = 0
        self.c[36]["hp"] -= 8
        self.assertEqual(self.act(20)[0], 0)
        self.assertTrue(self.policy.hit)

    def test_old_practice_state_and_mismatched_introduction_actor(self):
        self.act()
        del self.policy.approach
        self.assertIsNotNone(self.act(2))
        self.c[28]["form"] = 67
        self.assertIsNone(self.act(3))

    def test_absent_training_data_leaves_the_normal_controller_available(self):
        from unittest.mock import patch
        with patch.dict(FanKings.poll.__globals__, {"_POLICY": None}):
            self.assertIsNone(self.act())

    def test_guard_and_pursuit_follow_changed_sides(self):
        self.m[29]["world_x"] = 1400
        foes = _rivals(self.c, self.m)
        signal = _signals(177, foes, (), 0)
        self.assertEqual(signal["rear"], 1)
        self.assertEqual(_technique("def", 177, foes)[0][0][0], LEFT | C)
        self.assertEqual(_technique("236A", 177, foes)[0][0][0], LEFT)
        self.assertIn(_choose(signal), _LABELS)

    def test_first_ko_does_not_forfeit_the_second(self):
        self.act()
        self.s["position_suspended"] = True
        self.s["section_signal"] = 7
        self.c[29]["hp"] = 0
        self.assertIsNotNone(self.act(2))
        self.assertEqual(self.policy.last, 2)
        self.c[30]["hp"] = 0
        self.assertIsNone(self.act(3))

    def test_missing_or_unknown_body_immediately_stops_the_attack(self):
        self.act()
        self.m[30].pop("world_y")
        self.assertIsNone(self.act(2))
        self.m[30]["world_y"] = 220
        self.c[30].update(role=9, form=9)
        self.assertIsNone(self.act(3))
        self.c[30].update(role=67, form=67)
        self.assertIsNone(self.act(4))

    def test_new_player_or_unconfirmed_summon_stops_early(self):
        self.act()
        self.c[36]["role"] = 29
        self.assertIsNone(self.act(2))
        self.c[36].update(role=5)
        self.c[37] = dict(hp=72)
        self.assertIsNone(self.act(3))

    def test_damage_breaks_attack_before_seal_and_recovery(self):
        self.act()
        self.c[36]["hp"] -= 12
        self.m[36]["mode"] = 8
        self.assertEqual(self.act(2)[0], 0)
        self.assertFalse(self.policy.duel.press)
        self.m[36]["mode"] = 2
        self.m[29].update(mode=8, vertical_offset=-48)
        self.assertEqual(self.act(3)[0], 0)
        self.assertIsNotNone(self.policy.wheel)
        self.assertFalse(self.policy.recruited)


if __name__ == "__main__":
    unittest.main()
