"""格挡误开物品盘时，只有本人确认的新局面可接一次纯方向斜移。"""

import unittest
from unittest.mock import patch

if __package__:
    from . import arena_panel, arena_pot, arena_short, live_throw, pgm
else:
    import arena_panel
    import arena_pot
    import arena_short
    import live_throw
    import pgm


class WheelStep(unittest.TestCase):
    def scene(self, side=1, hero=17):
        self.pad = arena_panel.Panel(hero)
        self.player = dict(
            character_id=hero,
            weapon_id_hint="0x0254" if hero == 17 else "0x0242",
            gauge_full=2,
            panel_closed=True,
            open_panel=None,
            position_valid=True,
        )
        self.state = dict(chapter_signal=8, players={1: self.player}, pause_combat=False)
        self.slots = (28, 29)
        self.combat = {
            36: dict(role=self.pad.role, form=self.pad.role, hp=74),
            28: dict(role=44, form=44, hp=174),
            29: dict(role=23, form=23, hp=327),
        }
        self.body = dict(world_x=375, world_y=196, mode=2, vertical_offset=0)
        # The nearer opponent changes sides before the block ends.
        self.motion = {
            36: self.body,
            28: dict(self.body, world_x=375 + side * 171, vertical_offset=-85),
            29: dict(self.body, world_x=375 - side * 93),
        }
        self.side = side
        self.frame = 0

    def record(self, move):
        snap = arena_short.scan(self.combat, self.motion, self.slots)
        self.assertIsNotNone(snap)
        feature = arena_short.feature(*snap, self.player)
        self.pad.choices[feature] = move
        return feature

    def step(self):
        key, _ = self.pad.decide(self.frame, self.state, self.combat, self.motion, self.slots)
        self.frame += 1
        return key

    def block(self, guard="挡", open_after=1, missing_tick=None):
        self.record(guard)
        self.assertTrue(self.step() & pgm.C)
        self.state["pause_combat"] = True
        for tick in range(1, 30 if guard == "长挡" else 17):
            if open_after is not None and tick >= open_after:
                self.player.update(open_panel=None if tick == missing_tick else "items", panel_closed=False)
            self.step()
        self.assertFalse(self.pad.active)
        self.player.update(open_panel="items", panel_closed=False)
        self.motion[29]["world_x"] = self.body["world_x"] + self.side * 64

    def rejected(self):
        before = self.pad.tally
        self.assertEqual(self.step(), 0)
        self.assertFalse(any(self.pad.active))
        self.assertEqual(self.pad.tally, before)
        self.assertIsNone(self.pad.pending_b)
        self.assertIsNone(self.pad.drink)

    def test_four_diagonals_aim_at_fresh_target_then_release(self):
        buttons = pgm.A | pgm.B | pgm.C | pgm.D | pgm.COIN | pgm.START
        for side in (-1, 1):
            front, back = (pgm.LEFT, pgm.RIGHT) if side < 0 else (pgm.RIGHT, pgm.LEFT)
            for move, key in (
                ("上进", pgm.UP | front),
                ("下进", pgm.DOWN | front),
                ("上退", pgm.UP | back),
                ("下退", pgm.DOWN | back),
            ):
                for guard in ("挡", "背挡", "长挡"):
                    with self.subTest(side=side, move=move, guard=guard):
                        self.scene(side, hero=2 if guard == "背挡" else 17)
                        self.block(guard)
                        exact = self.record(move)
                        keys = [self.step() for _ in range(18)]
                        self.assertEqual(keys, [key] * 16 + [0, 0])
                        self.assertFalse(any(k & buttons for k in keys))
                        self.assertFalse(self.pad.active)
                        self.assertEqual(self.pad.tally, 2)
                        self.assertIn(exact, self.pad.used)
                        # A wheel left open after the step cannot authorize another step.
                        self.record("下进")
                        self.rejected()

    def test_requires_own_continuous_guard(self):
        for fault in ("already_open", "unknown_before", "not_seen", "skipped", "interrupted"):
            with self.subTest(fault=fault):
                self.scene()
                if fault == "already_open":
                    self.player.update(open_panel="items", panel_closed=False)
                else:
                    if fault == "unknown_before":
                        self.player.pop("panel_closed")
                    self.block(open_after=None if fault == "not_seen" else 1)
                    if fault == "skipped":
                        self.frame += 1
                    if fault == "interrupted":
                        self.pad.interrupt(self.frame)
                self.record("上进")
                self.rejected()

    def test_wheel_seen_late_interrupted_or_during_exit_does_not_authorize_a_step(self):
        for fault in ("late", "blink", "suspended"):
            with self.subTest(fault=fault):
                self.scene()
                self.block(
                    open_after=2 if fault == "late" else 1, missing_tick=6 if fault == "blink" else None
                )
                if fault == "suspended":
                    self.state["position_suspended"] = True
                self.record("上进")
                self.rejected()

    def test_other_panel_or_transformation_never_accepts_diagonal(self):
        for changes in (dict(open_panel="weapons"), dict(open_panel="armor"), dict(form_hint="ally")):
            with self.subTest(changes=changes):
                self.scene()
                self.block()
                self.player.update(changes)
                self.record("上退")
                self.rejected()

    def test_full_observation_must_match_including_second_opponent(self):
        for change in ("no_record", "stance", "second_hp", "height", "meter", "absent"):
            with self.subTest(change=change):
                self.scene()
                self.block()
                if change != "no_record":
                    self.record("下退")
                if change == "stance":
                    self.motion[29]["mode"] = 3
                if change == "second_hp":
                    self.combat[28]["hp"] -= 1
                if change == "height":
                    self.motion[28]["vertical_offset"] += 1
                if change == "meter":
                    self.player["gauge_full"] -= 1
                if change == "absent":
                    self.motion.clear()
                self.rejected()

    def test_no_one_axis_jump_burst_special_or_water_from_guard(self):
        for move in (
            "上",
            "下",
            "进",
            "退",
            "原地跳",
            "跳攻",
            "蹲避",
            "突围",
            "28B",
            "46B",
            "236B",
            "41236B",
            arena_pot.DRINK,
            arena_pot.RESERVE,
        ):
            with self.subTest(move=move):
                self.scene()
                self.block()
                self.record(move)
                self.rejected()

    def test_player_must_be_identified_grounded_and_unhurt_before_and_during_step(self):
        for fault in ("unreadable", "other", "second", "hurt", "recovered", "air", "knockdown", "busy"):
            for underway in (False, True):
                with self.subTest(fault=fault, underway=underway):
                    self.scene()
                    self.block()
                    if underway:
                        self.record("下进")
                        self.assertEqual(self.step(), pgm.DOWN | pgm.RIGHT)
                    if fault == "unreadable":
                        self.player.pop("character_id")
                    if fault == "other":
                        self.player["character_id"] = 2
                    if fault == "second":
                        self.state["players"][2] = dict(self.player)
                    if fault in ("hurt", "recovered"):
                        self.combat[36]["hp"] -= 1
                    if fault in ("hurt", "knockdown", "busy"):
                        self.body["mode"] = {"hurt": 8, "knockdown": 9, "busy": 6}[fault]
                    if fault == "air":
                        self.body["vertical_offset"] = -12
                    if not underway:
                        # A matching new entry cannot waive a hit suffered during the block.
                        self.record("下进")
                    self.rejected()

    def start_recovery(self, selected):
        self.scene()
        self.frame = 10
        self.motion[29]["world_x"] = 599
        self.motion[28]["world_x"] = 649
        water, gold = live_throw.WATER, live_throw.GOLD
        self.player.update(
            gauge_full=0,
            lives_with_current=1,
            hp_pixels=74,
            inventory_slot_count=2,
            selected_slot=1 if selected else 2,
            hud_item_id=water if selected else gold,
            hud_item_count=2 if selected else 1,
            item_candidates=[dict(id=water, slot=1, count=2), dict(id=gold, slot=2, count=1)],
        )
        items = self.pad.backup.tactics.items
        aim = live_throw.Aim(1, water, "常规补气", 160)
        ids = {1: (self.pad.hero, self.pad.role, 1)}
        key, _ = items.start(self.frame, self.state, self.combat, ids, aim)
        self.assertEqual(key, pgm.D if selected else pgm.C)
        items.finish(self.frame, (key,))
        self.frame += 1
        return items

    def test_existing_selection_keeps_ownership_until_closed(self):
        for opened in (True, False):
            for move in ("上进", "28B", "挡", "连打", arena_pot.DRINK):
                with self.subTest(opened=opened, move=move):
                    items = self.start_recovery(selected=False)
                    self.assertIsNotNone(items.active)
                    if opened:
                        self.player.update(open_panel="items", panel_closed=False)
                        self.state["pause_combat"] = True
                    self.record(move)
                    self.pad.backup.labels = {1: "等普通道具盘"}
                    with patch.object(self.pad.backup, "decide", return_value=(0,)) as fallback:
                        self.rejected()
                        fallback.assert_called_once_with(
                            self.frame - 1, self.state, self.combat, self.motion, (0,), seats={1}
                        )

    def test_pending_inventory_receipt_excludes_second_drink(self):
        items = self.start_recovery(selected=True)
        self.assertIsNotNone(items.pending)
        exact = self.record(arena_pot.DRINK)
        self.pad.backup.labels = {1: "等待扣件"}
        with patch.object(self.pad.backup, "decide", return_value=(0,)) as fallback:
            self.rejected()
            fallback.assert_called_once()
        self.assertNotIn(exact, self.pad.used)

    def test_water_cooldown_survives_return_to_direct_control(self):
        items = self.start_recovery(selected=True)
        until = items.wait[1, live_throw.WATER]
        exact = self.record(arena_pot.DRINK)
        self.pad.backup.labels = {1: "等待扣件"}
        with patch.object(self.pad.backup, "decide", return_value=(0,)):
            self.rejected()
            items.reset(self.frame)
            self.frame = until - 1
            self.assertEqual(self.step(), 0)
            self.assertNotIn(exact, self.pad.used)
            self.assertFalse(self.pad.backup.tactics.allow_water)
            self.assertEqual(self.step(), pgm.D)
            self.assertIn(exact, self.pad.used)

    def test_reopened_wheel_does_not_inherit_direction_or_attack(self):
        self.scene()
        self.block()
        self.record("上进")
        self.assertEqual(self.step(), pgm.RIGHT | pgm.UP)
        self.player.update(panel_closed=True, open_panel=None)
        self.state["pause_combat"] = False
        self.rejected()
        self.player.update(panel_closed=False, open_panel="items")
        self.state["pause_combat"] = True
        self.record("28A")
        self.rejected()

    def test_continuous_wheel_can_close_with_fresh_ordinary_attack(self):
        self.scene()
        self.block()
        self.record("上进")
        keys = [self.step() for _ in range(18)]
        self.assertEqual(keys, [pgm.UP | pgm.RIGHT] * 16 + [0, 0])
        self.body["world_x"] += 11
        self.record("28A")
        start = [self.step() for _ in range(6)]
        self.assertTrue(any(k & pgm.A for k in start))
        self.assertFalse(any(k & (pgm.B | pgm.C | pgm.D) for k in start))
        self.player.update(panel_closed=True, open_panel=None)
        self.state["pause_combat"] = False
        while self.pad.active:
            self.assertFalse(self.step() & (pgm.B | pgm.C | pgm.D))

    def test_corrupted_diagonal_cannot_smuggle_a_button(self):
        for button in (pgm.A, pgm.B, pgm.C, pgm.D, pgm.COIN, pgm.START):
            with self.subTest(button=button):
                self.scene()
                self.block()
                self.record("上进")
                with patch.object(arena_panel, "masks", return_value=(pgm.UP | pgm.RIGHT, button)):
                    with self.assertRaises(ValueError):
                        self.step()
                self.assertFalse(self.pad.active)

    def test_diagonal_stops_if_wheel_type_changes_or_frame_is_lost(self):
        for skipped in (False, True):
            with self.subTest(skipped=skipped):
                self.scene()
                self.block()
                self.record("上进")
                self.assertEqual(self.step(), pgm.UP | pgm.RIGHT)
                if skipped:
                    self.frame += 1
                else:
                    self.player["open_panel"] = "weapons"
                self.rejected()


if __name__ == "__main__":
    unittest.main()
