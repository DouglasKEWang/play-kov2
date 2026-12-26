"""Selection, capability and AV safety tests with no game files or devices."""
from collections import Counter
import contextlib
import io
from itertools import permutations
import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

if __package__:
    from . import spar
else:
    import spar

pgm = spar.pgm


class Selection(unittest.TestCase):
    def test_physical_order_after_the_three_codes(self):
        # Starting at the 关羽 column and moving right. Independently
        # measured cursor columns, portraits and combat ids in R mode.
        rows = (
            ("关羽 貂蝉 张飞 庞统 马超 孙权 黄忠 赵云 孔明", (0, 6, 1, 8, 4, 9, 3, 2, 5)),
            ("逆关羽 伪貂蝉 莽张飞 隐庞统 锦马超 霸孙权 猛黄忠 血赵云 智孔明",
             (11, 17, 12, 19, 15, 20, 14, 13, 16)))
        self.assertEqual(len(spar.PORTRAITS), 18)
        for row, (line, roles) in enumerate(rows):
            for col, (name, role) in enumerate(zip(line.split(), roles)):
                full, = spar.lineup([name])
                x, y, hud = spar.PORTRAITS[full]
                self.assertEqual((x, y), ((col+2) % 9, 1-row), name)
                self.assertEqual(spar.reactions.PLAYER_ROLES[hud], role, name)

    def test_unknown_duplicate_and_large_teams(self):
        for names in ([], ["吕布"], ["孔明", "普通孔明"], list(spar.PORTRAITS)[:5]):
            with self.assertRaises(ValueError):
                spar.lineup(names)
        self.assertEqual(spar.lineup(["赵云", "血赵云"]), ("普通赵云", "血赵云"))

    def test_skipped_portrait_and_cursor_swaps(self):
        start = ((6, 1), (0, 0), (3, 1), (4, 1))
        pool = start + ((5, 1), (1, 1), (2, 1), (0, 1), (8, 0))
        for n in range(1, 5):
            for goals in permutations(pool, n):
                now = list(start[:n])
                for _ in range(26):
                    if tuple(now) == goals:
                        break
                    index, key = spar._shift(now, goals)
                    x, y = now[index]
                    if key == pgm.UP:
                        next_cell = (x, 1-y)
                    else:
                        self.assertIn(key, (pgm.LEFT, pgm.RIGHT))
                        step = 1 if key == pgm.RIGHT else -1
                        next_cell = next(pos for d in range(1, 9)
                                         if (pos := ((x+step*d) % 9, y)) not in now)
                    self.assertNotIn(next_cell, now)
                    now[index] = next_cell
                self.assertEqual(tuple(now), goals)

    def test_ambiguous_cursors_stop_before_confirmation(self):
        marker = [12, 93, 32, 11, 27, 0, 0x680225]
        for tags in ([marker], [marker, marker[:-1]+[marker[-1]+26]]):
            with patch.object(spar.kov2_state, "read_ram", return_value=dict(sprites=tags)):
                with self.assertRaises(RuntimeError):
                    spar._positions(Mock(), 2)

    def test_inconsistent_modes_rejected_before_coin(self):
        with patch.object(spar.selection_check, "enter", side_effect=AssertionError):
            for mode, boss in (("C", None), ("E", None), ("R", "张郃")):
                with self.assertRaises(ValueError):
                    spar.enter(Mock(), ("血赵云",), mode=mode, boss=boss)


class Runtime(unittest.TestCase):
    def test_read_only_default(self):
        with patch.object(spar.challenge, "paths", return_value=("roms", "exe")), \
             patch.object(spar.update, "verified_version", return_value="test"), \
             patch.object(pgm, "realtime_binary", return_value="host"), \
             patch.object(spar.live_view, "media_modules"), \
             patch.object(pgm, "PGM", side_effect=AssertionError), \
             patch.object(spar.live_view, "View", side_effect=AssertionError), \
             patch.object(spar.play, "config_path", side_effect=AssertionError):
            for argv in ([], ["--check", "--team", "庞统", "--mission", "--mode", "R", "--review"]):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(spar.main(argv), 0)
                meta = json.loads(out.getvalue())
                self.assertFalse(meta["started"])
                self.assertNotIn("output", meta)
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(spar.main(["--check", "--boss", "步战孟优"]), 0)
            meta = json.loads(out.getvalue())
            self.assertEqual(meta["mode"], "C")
            self.assertNotIn("actual_bosses", meta)

    def test_challenge_tracks_a_living_partner_while_offscreen(self):
        for mode, gone in (("N", False), ("C", True)):
            with self.subTest(mode=mode, gone=gone):
                game = Mock(frame=0, region=0, fps=60)
                view = Mock()
                team = ("普通庞统", "血赵云", "普通黄忠", "隐庞统")
                stats = dict(team=team, seats=(1, 4), mode=mode, boss="步战孟优",
                             goal="auto", actions=Counter())

                def step(*keys):
                    self.assertEqual(keys, (0, 0, 0, 0))
                    game.frame += 1
                    return b"picture", b"sound"

                def combat():
                    # The selected boss falls. Its partner is either still
                    # alive out of view, or has been replaced by a soldier.
                    return {28: dict(role=45, hp=352 if game.frame == 0 else 0),
                            29: dict(role=59 if gone and game.frame else 41, hp=260),
                            **{i: dict(hp=96) for i in range(36, 40)}}

                game.step_av.side_effect = step
                game.combat.side_effect = combat
                controller = SimpleNamespace(
                    guard=SimpleNamespace(reasons={}), labels={},
                    chains=SimpleNamespace(events=[]), special=SimpleNamespace(events=[]),
                    decide=Mock(return_value=(0, 0, 0, 0)))
                state = dict(players={}, enemies=[], transition=False, prompt=None)
                with patch.object(spar, "enter") as opening, \
                     patch.object(spar.kov2_state, "read_ram", return_value=state), \
                     patch.object(spar.live_squad, "Squad", return_value=controller):
                    spar.drive(game, view, (None, stats), 120)
                self.assertEqual(opening.call_args.kwargs["mode"], "N")
                self.assertEqual(stats["mode"], "C")
                self.assertEqual(stats["actual_bosses"], ["步战孟优", "孟获"])
                self.assertEqual(game.frame, 90 if gone else 120)
                self.assertEqual(controller.decide.call_args.kwargs["seats"], (1, 4))

    def test_bounded_and_single_player_story(self):
        for argv in (["--mission"], ["--frames", "0"], ["--frames", "18001"],
                     ["--mission", "--team", "庞统", "--frames", "240001"],
                     ["--boss", "步战孟优", "--mode", "R"]):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                spar.main(argv)

    def test_results_drop_transient_slots_and_keep_peak_score(self):
        results = spar.Results(("普通孔明",))
        p = dict(character_id=5, lives_with_current=2, score=1200)
        s = dict(players={1: p}, hit_labels=[dict(value=8)])
        hero = dict(role=5, form=5, hp=88)
        results.observe(s, {36: hero})
        hero["hp"] = 70
        results.observe(s, {36: hero})
        results.observe(s, {36: dict(hero, form=9, hp=1)})
        results.observe({}, {})
        p["score"] = 0
        results.observe(s, {36: dict(hero, hp=39)})
        self.assertEqual(results.peak, 8)
        self.assertEqual(results.seats, [dict(score=1200, hp_lost=18, hp_drops=1, starting_lives=2, lives=2)])

    def test_read_observe_act_one_tick_at_a_time(self):
        game = Mock(frame=100, region=0, fps=60)
        game.combat.return_value = {36: {"hp": 88}}
        view = Mock()
        def step(*keys):
            self.assertEqual(len(keys), 1)
            game.frame += 1
            return b"picture", b"sound"
        game.step_av.side_effect = step
        s = dict(chapter=1, players={1: {}}, enemies=[], transition=False, prompt=None)
        stats = dict(team=("普通孔明",), seats=(1,), boss=None, goal="auto", actions=Counter())
        controller = SimpleNamespace(guard=SimpleNamespace(reasons={}), labels={1: "观察"},
                                     chains=SimpleNamespace(events=[]), special=SimpleNamespace(events=[]),
                                     decide=Mock(return_value=(pgm.RIGHT,)))
        with patch.object(spar, "enter"), patch.object(spar.kov2_state, "read_ram", return_value=s), \
             patch.object(spar.live_squad, "Squad", return_value=controller):
            spar.drive(game, view, (None, stats), 3)
            self.assertEqual([c.args[0] for c in controller.decide.call_args_list], [100, 101, 102])
            self.assertEqual(game.frame, 103)
            self.assertEqual(view.present.call_count, 3)
            controller.decide.return_value = (pgm.COIN,)
            with self.assertRaises(RuntimeError):
                spar.drive(game, view, (None, stats), 1)
            self.assertEqual(game.frame, 103)
            view.pump.return_value = False
            controller.decide.return_value = (0,)
            self.assertEqual(spar.drive(game, view, (None, stats), 1), "窗口关闭")
            self.assertEqual(game.frame, 103)


if __name__ == "__main__":
    unittest.main()
