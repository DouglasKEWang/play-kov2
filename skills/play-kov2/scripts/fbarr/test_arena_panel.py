"""核对单人战斗面板的选择优先级、按键有效期与补气反馈。"""

import unittest
from unittest.mock import Mock, patch

if __package__:
    from . import arena_panel, arena_pot, arena_short, pgm
else:
    import arena_panel
    import arena_pot
    import arena_short
    import pgm


class PanelTest(unittest.TestCase):
    def setUp(self):
        self.player = dict(
            character_id=2,
            gauge_full=2,
            position_valid=True,
            panel_closed=True,
            weapon_id_hint="0x0242",
            lives_with_current=1,
        )
        self.state = dict(chapter_signal=8, players={1: self.player}, pause_combat=False)
        self.combat = {36: dict(role=2, form=2, hp=100), 28: dict(role=26, form=26, hp=500)}
        self.me = dict(world_x=145, world_y=190, mode=2, vertical_offset=0)
        self.foe = dict(self.me, world_x=210)
        self.motion = {36: self.me, 28: self.foe}
        self.slots = (28,)
        self.setup_panel(2)

    def setup_panel(self, hero):
        self.panel = arena_panel.Panel(hero)
        self.backup = Mock()
        self.backup.tactics.items = self.panel.backup.tactics.items
        self.backup.labels = {1: "常规动作"}
        self.backup.decide.return_value = (pgm.LEFT,)
        self.panel.backup = self.backup

    def feature(self):
        me, targets = arena_short.scan(self.combat, self.motion, self.slots)
        return arena_short.feature(me, targets, self.player)

    def choose(self, action):
        key = self.feature()
        self.panel.choices[key] = action
        return key

    def read(self, frame):
        pad, label = self.panel.decide(frame, self.state, self.combat, self.motion, self.slots)
        self.assertTrue(label)
        self.assertFalse(pad & (pgm.COIN | pgm.START))
        return pgm.keymask(pad)

    def water(self, close=False):
        self.foe["world_x"] = 195 if close else 405
        self.player.update(
            gauge_full=0,
            item_candidates=[dict(id=arena_pot.WATER, slot=1, count=1)],
            hud_item_id=arena_pot.WATER,
            hud_item_count=1,
            selected_slot=1,
            inventory_slot_count=1,
        )
        return self.choose(arena_pot.DRINK)

    def test_first_drink_needs_clear_lane_and_live_position_at_confirmation(self):
        for name in ("hit_lanes", "hit_labels", "position_suspended"):
            with self.subTest(field=name):
                self.setup_panel(2)
                key = self.water()
                self.state[name] = True if name == "position_suspended" else [{"slot": 1}]
                self.assertFalse(self.read(0) & pgm.D)
                self.assertIsNone(self.panel.drink.pressed)
                self.assertNotIn(key, self.panel.used)
                self.state.pop(name)

    def test_cropped_enemy_does_not_replace_real_body_distance(self):
        for close in (False, True):
            self.setup_panel(2)
            self.water(close=close)
            self.state["edge_attacks"] = [{"slot": 1}]
            self.assertEqual(bool(self.read(0) & pgm.D), not close)

    def test_first_unmatched_observation_and_single_seat_fallback(self):
        initial = self.feature()
        self.assertEqual(self.read(1), pgm.LEFT)
        self.backup.decide.assert_called_once_with(1, self.state, self.combat, self.motion, (0,), seats={1})
        self.foe["world_x"] += 20
        self.assertEqual(self.read(2), pgm.LEFT)
        self.assertEqual(self.panel.first_miss, (1, initial))
        self.assertEqual(self.panel.skipped, 2)
        self.assertEqual(self.panel.tally, 0)

    def test_matched_action_is_short_and_counted_once(self):
        first = self.choose("连打")
        self.assertEqual([self.read(f) for f in range(24)], [pgm.A, 0, 0, 0] * 6)
        self.assertEqual(self.panel.tally, 1)
        self.assertEqual(self.panel.used, {first})
        self.assertEqual(self.read(24), pgm.A)
        self.assertEqual(self.panel.tally, 2)
        self.assertEqual(self.panel.used, {first})
        self.backup.decide.assert_not_called()

    def test_dropped_frame_forces_new_decision(self):
        self.choose("长挡")
        self.assertEqual(self.read(1), pgm.RIGHT | pgm.C)
        self.foe["world_x"] -= 5
        self.assertEqual(self.read(3), pgm.LEFT)
        self.assertFalse(self.panel.active)

    def test_hero_and_role_switch_release_queue(self):
        self.choose("长挡")
        self.read(0)
        self.player["character_id"] = 3
        self.assertEqual(self.read(1), 0)
        self.assertFalse(self.panel.active)
        self.player["character_id"] = 2
        self.combat[36]["role"] = 3
        self.assertEqual(self.read(2), 0)
        self.backup.decide.assert_not_called()

    def test_knockdown_precedes_matched_move(self):
        self.me["mode"] = 8
        self.choose("28A")
        self.assertEqual(self.read(1), 0)
        self.me["mode"] = 2
        self.assertEqual([self.read(f) for f in range(2, 7)], [0] * 5)
        self.assertEqual(self.read(7), pgm.LEFT)
        self.assertEqual(self.panel.tally, 0)

    def test_ordinary_keys_cannot_spend_item_coin_or_start(self):
        self.choose("上")
        for bad in ((pgm.D,), (pgm.RIGHT, pgm.START), (pgm.COIN,), (), (pgm.A,) * 31):
            with self.subTest(bad=bad), patch.object(arena_panel, "masks", return_value=bad):
                with self.assertRaises(ValueError):
                    self.read(0)
                self.assertFalse(self.panel.active)

    def test_first_reading_is_not_charged_as_a_spend(self):
        for frame, (bars, expense) in enumerate(
            ((None, 0), (1, 0), (0, 1), (5, 1), (None, 1), (True, 1), (6, 1), (-1, 1), (3, 3))
        ):
            self.player["gauge_full"] = bars
            self.read(frame)
            self.assertEqual(self.panel.expense, expense)

    def test_matching_response_wins_over_guard(self):
        self.combat[28].update(role=30, form=30)
        self.foe["mode"] = 3
        self.state["enemies"] = [dict(slot=1, shape=0x2B1574)]
        self.choose("上")
        self.assertEqual(self.read(0), pgm.UP)
        self.backup.decide.assert_not_called()

    def test_missing_response_allows_near_guard(self):
        self.combat[28].update(role=30, form=30)
        self.foe["mode"] = 3
        self.state["enemies"] = [dict(slot=1, shape=0x2B1574)]
        self.assertEqual(self.read(0), pgm.RIGHT | pgm.C)
        self.backup.decide.assert_not_called()

    def test_only_regular_kongming_uses_caster_before_guard(self):
        self.combat[28].update(role=30, form=30)
        self.panel.caster.decide = Mock(return_value=(pgm.UP, "施术"))
        self.assertEqual(self.read(1), pgm.LEFT)
        self.panel.caster.decide.assert_not_called()
        self.setup_panel(5)
        self.player.update(character_id=5, weapon_id_hint="0x024C", gauge_full=5)
        self.combat[36].update(role=5, form=5)
        self.panel.caster.decide = Mock(return_value=(pgm.UP, "施术"))
        self.panel.guard.decide = Mock(return_value=(pgm.DOWN, "避让"))
        self.assertEqual(self.read(2), pgm.UP)
        self.panel.guard.decide.assert_not_called()
        self.panel.caster.decide.return_value = None
        self.assertEqual(self.read(3), pgm.DOWN)

    def test_single_axe_guard_without_visible_sprite(self):
        self.combat[28].update(role=39, form=39)
        self.foe.update(world_x=440, world_y=185)
        self.assertEqual(self.read(0), pgm.LEFT)
        self.foe["mode"] = 3
        self.assertEqual(self.read(1), pgm.DOWN)

    def test_two_slots_never_run_single_axe_guard_even_if_one_body_missing(self):
        self.combat[28].update(role=39, form=39)
        self.slots = (28, 29)
        self.panel.axe.decide = Mock(side_effect=AssertionError("双首领不能进入单斧分支"))
        self.assertEqual(self.read(0), pgm.LEFT)
        self.combat[29] = dict(role=31, form=31, hp=400)
        self.motion[29] = dict(self.foe)
        self.assertEqual(self.read(1), pgm.LEFT)

    def test_rejected_drink_returns_control_without_counting_it(self):
        key = self.water(close=True)
        self.assertEqual([self.read(f) for f in range(3)], [pgm.LEFT] * 3)
        self.assertEqual(self.panel.skipped, 3)
        self.assertEqual(self.panel.tally, 0)
        self.assertNotIn(key, self.panel.used)
        self.assertIsNone(self.panel.drink.pressed)
        self.assertFalse(self.panel.drink.success)

    def test_drink_holds_until_feedback_and_then_resumes(self):
        key = self.water()
        self.assertEqual(self.read(0), pgm.D)
        self.assertEqual(self.read(1), 0)
        self.player.update(
            gauge_full=5,
            inventory_slot_count=0,
            item_candidates=[],
            hud_item_id=None,
            hud_item_count=None,
            selected_slot=None,
        )
        self.assertEqual(self.read(2), pgm.LEFT)
        self.assertTrue(self.panel.drink.success)
        self.assertEqual(self.panel.tally, 1)
        self.assertEqual(self.panel.used, {key})
        self.assertEqual(self.panel.expense, 0)

    def test_replenish_only_after_first_confirmed_uses_and_another_safe_opening(self):
        for field in ("allowed", "one_left", "edge", "early", "incomplete", "no_budget", "other"):
            self.setup_panel(2)
            self.me["world_x"] = 145
            self.state["edge_attacks"] = []
            self.combat[28].update(role=44, form=44)
            self.water()

            def set_qty(qty):
                self.player.update(
                    hud_item_count=qty, item_candidates=[dict(id=arena_pot.WATER, slot=1, count=qty)]
                )

            set_qty(3)
            self.assertEqual(self.read(0), pgm.D)
            self.player["gauge_full"] = 5
            set_qty(2)
            self.read(1)
            self.assertTrue(self.panel.drink.success)
            self.me["world_x"] = 155
            self.player["gauge_full"] = 0
            if field == "edge":
                self.state["edge_attacks"] = [1]
            if field == "one_left":
                set_qty(1)
            if field == "incomplete":
                self.panel.drink.success = False
            if field == "no_budget":
                self.panel.bars = 4
            if field == "other":
                self.combat[28].update(role=26, form=26)
            self.choose(arena_pot.DRINK)
            press = self.read(101 if field == "early" else 201)
            self.assertEqual(press, pgm.D if field == "allowed" else pgm.LEFT)
            if field == "allowed":
                set_qty(1)
                self.player["gauge_full"] = 5
                self.read(202)
                self.assertTrue(self.panel.drink.success)
                self.me["world_x"] = 175
                self.player["gauge_full"] = 0
                set_qty(3)
                self.choose(arena_pot.DRINK)
                self.assertNotEqual(self.read(410), pgm.D)

    def test_timed_out_drink_never_reissues_d(self):
        self.water()
        self.assertEqual(self.read(0), pgm.D)
        self.assertEqual([self.read(f) for f in range(1, 35)], [0] * 34)
        self.assertEqual([self.read(f) for f in range(35, 38)], [pgm.LEFT] * 3)
        self.assertEqual(self.panel.tally, 1)
        self.assertFalse(self.panel.drink.success)
