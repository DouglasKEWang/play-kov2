"""Synthetic interruptions between a live decision and its first attack button."""

import unittest

if __package__:
    from .arena_panel import Panel, feature, scan
    from .pgm import A, B, C, D, COIN, START
else:
    from arena_panel import Panel, feature, scan
    from pgm import A, B, C, D, COIN, START


SLOTS = (28,)


class TestQueuedInput(unittest.TestCase):
    def start(self, move):
        # Guan Yu's 236B and Zhao Yun's 28A both start with directions.
        hero, weapon = (0, "0x023D") if move == "236B" else (2, "0x0243")
        self.player = dict(
            character_id=hero,
            lives_with_current=1,
            position_valid=True,
            gauge_full=5,
            weapon_id_hint=weapon,
            panel_closed=True,
            open_panel=None,
            form_hint=None,
        )
        self.state = dict(
            chapter_signal=8,
            players={1: self.player},
            transition=None,
            prompt=None,
            pause_combat=False,
            position_suspended=False,
        )
        self.body = {36: dict(role=hero, form=hero, hp=128), 28: dict(role=30, form=30, hp=1056)}
        self.motion = {
            slot: dict(world_x=x, world_y=180, mode=2, vertical_offset=0, attack_group=0)
            for slot, x in ((36, 160), (28, 310))
        }
        self.key = feature(*scan(self.body, self.motion, SLOTS), self.player)
        self.panel = Panel(hero, {self.key: move})
        self.frame = 100
        pad = self.step()
        self.assertTrue(pad)
        self.assertFalse(pad & (A | B | D))

    def step(self):
        pad, _ = self.panel.decide(self.frame, self.state, self.body, self.motion, SLOTS)
        self.frame += 1
        self.assertFalse(pad & (COIN | START | D))
        return pad

    def before_button(self, move):
        self.start(move)
        button = B if move == "236B" else A
        for _ in range(12):
            if self.panel.active and self.panel.active[0] & button:
                return
            self.assertFalse(self.step() & (A | B | C))
        self.fail("没有进入预期出招窗口")

    def assert_released(self):
        self.assertEqual(self.step(), 0)
        # A recovery wait may retain neutral frames but never a queued input.
        self.assertFalse(any(self.panel.active))
        self.assertIsNone(self.panel.pending_b)

    def test_player_disappears_while_body_remains(self):
        for move in ("236B", "28A"):
            with self.subTest(move=move):
                self.before_button(move)
                self.state["players"] = {}
                self.assert_released()

    def test_freeze_between_directions_keeps_only_a_verified_body(self):
        # The portrait can blink for two directions before the special.
        self.start("236B")
        self.state.update(players={}, pause_combat=True)
        for _ in range(2):
            self.assertEqual(self.step(), 8)  # Down, no attack buttons
        self.state.update(players={1: self.player}, pause_combat=False)
        for _ in range(3):
            self.assertFalse(self.step() & (A | B))
        self.assertTrue(self.step() & B)

    def test_freeze_cannot_authorize_first_special_button(self):
        self.before_button("236B")
        self.state.update(players={}, pause_combat=True)
        self.assert_released()

    def test_freeze_cannot_reuse_directions_for_another_body(self):
        self.start("236B")
        self.state.update(players={}, pause_combat=True)
        self.body[36]["form"] = 30
        self.assert_released()

    def test_prompt_interrupts_before_button(self):
        for move in ("236B", "28A"):
            with self.subTest(move=move):
                self.before_button(move)
                self.state["prompt"] = "选路"
                self.assert_released()

    def test_knockdown_cancels_queued_attack(self):
        for move in ("236B", "28A"):
            for mode in (8, 9):
                with self.subTest(move=move, mode=mode):
                    self.before_button(move)
                    self.body[36]["hp"] -= 15
                    self.motion[36]["mode"] = mode
                    self.assert_released()

    def test_motion_eight_after_an_intact_block_still_allows_the_counter(self):
        self.start("快刺")
        self.motion[36]["mode"] = 8
        self.assertTrue(self.step())
        self.assertTrue(self.step() & A)

    def test_knockdown_cancels_the_taps_after_an_issued_strike(self):
        self.before_button("28A")
        self.assertTrue(self.step() & A)
        for _ in range(12):
            if self.panel.active and self.panel.active[0] == A:
                break
            self.step()
        else:
            self.fail("没有进入后续普通攻击窗口")
        self.body[36]["hp"] -= 13
        self.motion[36]["mode"] = 8
        self.assert_released()

    def test_special_needs_its_only_target_at_first_b(self):
        for fault in ("missing", "unreadable", "retired", "replacement"):
            with self.subTest(fault=fault):
                self.before_button("236B")
                if fault == "missing":
                    del self.body[28]
                elif fault == "unreadable":
                    del self.motion[28]
                elif fault == "retired":
                    self.body[28]["hp"] = 0
                else:
                    self.body[28].update(role=26, form=26)
                self.assert_released()

    def test_lost_weapon_icon_alone_allows_the_checked_special(self):
        self.before_button("236B")
        self.player["weapon_id_hint"] = None
        self.assertTrue(self.step() & B)

    def test_unowned_wheel_must_not_receive_queued_attack(self):
        self.before_button("28A")
        self.player.update(open_panel="items", panel_closed=False)
        self.state["pause_combat"] = True
        self.assert_released()

    def test_fresh_plain_attack_can_close_own_guard_wheel(self):
        self.start("挡")
        self.player.update(open_panel="items", panel_closed=False)
        self.state["pause_combat"] = True
        # A normal guard is sixteen frames followed by a release.
        for _ in range(16):
            self.assertFalse(self.step() & (A | B))
        self.motion[36]["world_x"] += 12
        follow = feature(*scan(self.body, self.motion, SLOTS), self.player)
        self.panel.choices[follow] = "连打"
        self.assertEqual(self.step(), A)
        self.player.update(open_panel=None, panel_closed=True)
        self.state["pause_combat"] = False
        self.assertEqual(self.step(), 0)


if __name__ == "__main__":
    unittest.main()
