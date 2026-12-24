"""Offline boundary tests for the Guan Yu practice. No game data required."""
import contextlib
import io
import json
import unittest
from unittest.mock import Mock, patch

import guan_check as drill
from fbarr import guan_fire, live_duo, live_items, pgm
from fbarr.test_live_duo import pair, stack


class Practice(unittest.TestCase):
    def test_preflight_never_launched(self):
        with patch.object(drill.play, "paths", return_value=("games", "host")), \
             patch.object(drill.update, "verified_version", return_value="fixture"), \
             patch.object(pgm, "realtime_binary", return_value="host"), \
             patch.object(pgm, "PGM", side_effect=AssertionError):
            for args in ([], ["--check"]):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(drill.main(args), 0)
                info = json.loads(out.getvalue())
                self.assertFalse(info["started"])
                self.assertEqual(info["players"], ["普通关羽", "血赵云"])

    def test_selection_and_roster_are_separate(self):
        pads = []
        for n, *pair_keys in drill.OPENING:
            keys = tuple(map(pgm.keymask, pair_keys)) + (0,) * (2 - len(pair_keys))
            pads.extend([keys] * n)
        self.assertEqual(len(pads), 4479)
        for end in drill.duo.UNLOCKS:
            self.assertEqual(pads[end-48:end], ([(pgm.B | pgm.C | pgm.D, 0)]*4 + [(0, 0)]*4)*6)
        self.assertEqual(pads[2234], (pgm.RIGHT, pgm.LEFT))
        self.assertEqual(pads[2258], (0, pgm.UP))
        self.assertEqual([pads[f] for f in range(2506, 2546, 10)], [(pgm.LEFT, 0)]*4)
        self.assertEqual(pads[2558], (pgm.A, pgm.A))
        s, c, _ = pair()
        self.assertTrue(live_duo.alive(1, s["players"][1], c))
        self.assertFalse(live_duo.alive(1, s["players"][1], c, drill.Approach.roster))
        s["players"][1]["character_id"] = 0
        c[36].update(role=0, form=0)
        self.assertTrue(live_duo.alive(1, s["players"][1], c, drill.Approach.roster))
        self.assertFalse(live_duo.alive(1, s["players"][1], c))

    def test_reject_resumption_and_wrong_screen(self):
        g = Mock(region=0, fps=60, frame=4479)
        with self.assertRaisesRegex(RuntimeError, "全新"):
            drill.run(g)
        g.step.assert_not_called()
        g.screen.return_value = b"wrong"
        with self.assertRaisesRegex(RuntimeError, "画面"):
            drill.check_picture(g)

    def test_dash_releases_and_restarts(self):
        for side in (pgm.RIGHT, pgm.LEFT):
            g = Mock()
            drill.dash(g, side)
            self.assertEqual([x.args for x in g.step.call_args_list],
                             [(2, side), (2, 0), (2, side), (2, side), (2, side | pgm.A)])

    def test_wrong_selection_never_sends_d(self):
        g = Mock(frame=10846)
        s, _, _ = pair()
        stack(s["players"][1], drill.WATER)
        with patch.object(drill, "verify", return_value={}), \
             patch.object(drill.kov2_state, "read_ram", return_value=s):
            with self.assertRaisesRegex(RuntimeError, "禁止按 D"):
                drill.take_both(g)
        self.assertFalse(any(k & pgm.D for call in g.step.call_args_list for k in call.args[1:]))

    def test_drops_and_possession_are_independent(self):
        s, c, _ = pair()
        s["players"][1]["character_id"] = 0
        c[36].update(role=0, form=0, hp=88)
        c[37]["hp"] = 80
        for p in s["players"].values():
            p["gauge_full"] = 1
        g = Mock(frame=10740)
        g.combat.return_value = c
        s["drops"] = [dict(item_id=drill.BLADE), dict(item_id=drill.WATER)]
        with patch.object(drill.kov2_state, "read_ram", return_value=s):
            row = drill.verify(g, ground=[drill.WATER, drill.BLADE], water=[0, 0], blade=[0, 0])
            self.assertEqual(row["hp"], [88, 80])
            with self.assertRaisesRegex(RuntimeError, "blade"):
                drill.verify(g, blade=[1, 0])
            s["drops"] = []
            stack(s["players"][1], drill.BLADE)
            stack(s["players"][2], drill.WATER)
            drill.verify(g, water=[0, 1], blade=[1, 0], ground=[])
            with self.assertRaisesRegex(RuntimeError, "water"):
                drill.verify(g, water=[1, 0])

    def test_guard_is_the_only_difference_in_the_control(self):
        class Game:
            frame = 10754
            def __init__(self):
                self.calls = []
            def step(self, n, k=0):
                self.calls[-1].extend([k]*n)
                self.frame += n
            def load(self, slot):
                self.calls.append([])
                self.frame = 10754
            def save(self, slot):
                pass
            def ram(self):
                return b"ram"
            def screen(self):
                return b"screen"
        g = Game()
        with patch.object(drill, "verify", side_effect=[dict(boss_hp=352), dict(boss_hp=342)]):
            drill.same_start(g, "guard", pgm.RIGHT, 22, guard=True)
        control, trial = g.calls
        self.assertEqual(len(control), 64)
        self.assertEqual(control[:20], [0]*20)
        self.assertEqual(trial[:20], [pgm.RIGHT | pgm.C]*20)
        self.assertEqual(control[20:], trial[20:])

    def test_unreliable_restore_stops_before_input(self):
        g = Mock(frame=10658)
        g.screen.return_value = b"screen"
        g.ram.side_effect = [b"before", b"different"]
        with self.assertRaisesRegex(RuntimeError, "对照起点"):
            drill.same_start(g, "recovery", pgm.RIGHT, 22)
        g.step.assert_not_called()

    def test_does_not_credit_damage_as_a_weapon_drop(self):
        g = Mock(frame=10692)
        rows = [dict(boss_hp=332, ground=[drill.WATER])] * 44
        rows += [dict(boss_hp=327, ground=[drill.WATER]),
                 dict(boss_hp=322, ground=[drill.WATER, drill.BLADE])]
        with patch.object(drill, "check_picture"), patch.object(drill, "verify", side_effect=rows):
            result = drill.third_timing(g)
        self.assertEqual(result["blade"], [45])
        self.assertEqual(result["five_damage_only"], [44])
        self.assertEqual(result["no_extra_damage"], list(range(44)))

    def test_no_snapshot_in_continuous_practice(self):
        g = Mock()
        g.motion.return_value = {28: dict(mode=3, attack_group=6)}
        with patch.object(drill, "approach"), patch.object(drill, "check_picture"), \
             patch.object(drill, "verify", return_value={}), patch.object(drill, "triple", return_value=[]), \
             patch.object(drill, "take_both", return_value={}):
            self.assertEqual(set(drill.run(g)), {"start", "hits"})
        g.save.assert_not_called()
        g.load.assert_not_called()


class Recruit(unittest.TestCase):
    def test_fixed_segments_end_at_verified_handoffs(self):
        light = list(guan_fire.fixed_keys(guan_fire.FINISH_FIRE))
        fight = list(guan_fire.fixed_keys(guan_fire.REMATCH))
        self.assertEqual(len(light), 14082 - 13051)
        self.assertEqual(len(fight), 15352 - 14700)
        self.assertEqual([(f, pair) for f, pair in enumerate(light, 13051)
                          if any(k & pgm.D for k in pair)], [(13480, (0, pgm.D))])
        self.assertFalse(any(k & (pgm.B | pgm.COIN | pgm.START) for keys in light + fight for k in keys))
        self.assertFalse(any(k & pgm.D for keys in fight for k in keys))
        self.assertFalse(any(k for keys in light[13481-13051:] for k in keys))

    def test_throw_requires_three_sites_both_readings_and_selected_bomb(self):
        s, c, _ = pair()
        s.update(section_signal=3)
        s["boss"].update(hp_width=352, hp_pixels=167)
        c[28]["hp"] = 167
        lit = {"left", "upper", "right"}
        s["fire_sites"] = [dict(point=name, world_x=x, world_y=y, burning=name in lit,
                                position_valid=name != "lower")
                           for (x, y), name in drill.kov2_state.FIRE_POINTS.items()]
        stack(s["players"][2], live_items.FIRE)

        def attempt(frame=13480, sites=lit):
            guan_fire.check_keys(frame, (0, pgm.D), s, c, sites)

        attempt()
        with self.assertRaisesRegex(RuntimeError, "第四处"):
            attempt(13479)
        with self.assertRaisesRegex(RuntimeError, "第四处"):
            attempt(sites={"left", "right"})
        s["fire_sites"][0]["world_x"] += 1
        with self.assertRaisesRegex(RuntimeError, "第四处"):
            attempt()
        s["fire_sites"][0]["world_x"] -= 1
        s["fire_sites"][0]["burning"] = False
        with self.assertRaisesRegex(RuntimeError, "第四处"):
            attempt()
        s["fire_sites"][0]["burning"] = True
        for bar, hp in ((176, 176), (167, 176), (181, 167), (0, 0), (167, None)):
            s["boss"]["hp_pixels"], c[28]["hp"] = bar, hp
            with self.assertRaisesRegex(RuntimeError, "第四处"):
                attempt()
        s["boss"]["hp_pixels"] = c[28]["hp"] = 167
        stack(s["players"][2], live_items.WATER)
        with self.assertRaisesRegex(RuntimeError, "火焰弹"):
            attempt()

    def test_only_votes_can_use_b(self):
        s, c, _ = pair()
        for key in (pgm.B, pgm.COIN, pgm.START):
            with self.assertRaises(RuntimeError):
                guan_fire.check_keys(14082, (key, 0), s, c, set())
        s["prompt"] = "surrender"
        guan_fire.check_keys(14082, (pgm.B, 0), s, c, set())

    def test_reject_wrong_entry_or_changed_scene_before_input(self):
        g = Mock(frame=10934)
        with self.assertRaisesRegex(RuntimeError, "换刀后"):
            guan_fire.run(g, drill.Approach)
        g.frame = 10935
        g.screen.return_value = b"other scene"
        with self.assertRaisesRegex(RuntimeError, "画面"):
            guan_fire.run(g, drill.Approach)
        g.step.assert_not_called()

    def test_recruit_mode_preserves_the_cold_boot(self):
        g = Mock(frame=0)
        g.motion.return_value = {28: dict(mode=3, attack_group=6)}
        with self.assertRaisesRegex(RuntimeError, "分开运行"):
            drill.run(g, comparisons=True, recruit=True)
        with patch.object(drill, "approach"), patch.object(drill, "check_picture"), \
             patch.object(drill, "verify", return_value={}), patch.object(drill, "triple", return_value=[]), \
             patch.object(drill, "take_both", return_value={"equipped": True}), \
             patch.object(guan_fire, "run", return_value={"seal_frame": 15732}) as follow:
            result = drill.run(g, recruit=True)
        self.assertTrue(result["equipped"])
        self.assertEqual(result["recruit"]["seal_frame"], 15732)
        follow.assert_called_once_with(g, drill.Approach)
        g.save.assert_not_called()
        g.load.assert_not_called()


if __name__ == "__main__":
    unittest.main()
