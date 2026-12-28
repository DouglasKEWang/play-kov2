"""Selection, capability and AV safety tests with no game files or devices."""
from collections import Counter
import contextlib
from hashlib import sha256
import io
from itertools import permutations
import json
from tempfile import TemporaryDirectory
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


class StalledAttack(unittest.TestCase):
    def setUp(self):
        self.watch = spar.StalledAttack()
        self.state = dict(players={1: dict(lives_with_current=2)}, chapter_signal=4,
                          phase_byte=9, section_signal=3, timer_hint=95)
        self.combat = {36: dict(hp=62), 28: dict(hp=665)}
        self.motion = {36: dict(mode=6, world_x=776, world_y=215, vertical_offset=-5),
                       28: dict(mode=8, world_x=850, world_y=207)}

    def tick(self, f, **extras):
        return self.watch.observe(f, dict(self.state, **extras), self.combat, self.motion)

    def test_a_stuck_hit_requires_fifteen_unbroken_seconds(self):
        self.assertFalse(any(self.tick(f) for f in range(900)))
        self.assertTrue(self.tick(900))
        self.assertFalse(self.tick(902))

    def test_countdown_changes_enemy_motion_and_pauses_restart_the_check(self):
        self.assertFalse(any(self.tick(f) for f in range(900)))
        self.assertFalse(self.tick(900, timer_hint=94))
        self.assertFalse(any(self.tick(f) for f in range(901, 1801)))
        self.motion = {**self.motion, 28: dict(self.motion[28], world_y=210)}
        self.assertFalse(any(self.tick(f) for f in range(1801, 2701)))
        self.assertFalse(self.tick(2701, prompt="dialogue"))
        self.assertFalse(any(self.tick(f) for f in range(2702, 3602)))
        self.assertFalse(self.tick(3602, position_suspended=True))

    def test_a_stationary_player_or_menu_never_counts(self):
        self.motion = {36: dict(mode=2)}
        self.assertFalse(any(self.tick(f) for f in range(1000)))
        self.motion = {36: dict(mode=3)}
        self.assertFalse(any(self.tick(f, pause_combat=True) for f in range(1000)))
        self.assertFalse(any(self.tick(f, timer_hint=None) for f in range(1000)))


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

    def test_mission_preflight_reads_the_battle_role_before_launch(self):
        argv = ["--team", "隐庞统", "--mission", "--mode", "R", "--headless"]
        row = [1, 0, 1, 203, 180, 80, 1, 2, "0x0253", 1, 52, 0, 58, 2, 52, "前挡"]
        data = dict(mode="R", role=19, choices=[row])
        with patch.object(spar.challenge, "paths", return_value=("roms", "exe")), \
                patch.object(pgm, "realtime_binary", return_value="host"), \
                patch.object(spar.update, "verified_version", return_value="test"), \
                patch.object(pgm, "PGM", side_effect=AssertionError):
            for status, src in (("ready", data), ("empty", dict(data, choices=[])),
                                ("missing", None), ("disabled", None)):
                extra = ["--goal", "score"] if status == "disabled" else []
                with patch.object(spar.Path, "read_text", autospec=True, return_value=json.dumps(src),
                                  side_effect=FileNotFoundError if src is None else None) as read, \
                        contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(spar.main(argv+extra+["--check"]), 0)
                profile = json.loads(out.getvalue())["solo_profile"]
                self.assertEqual(profile, dict(role=19, status=status, choices=int(status == "ready")))
                if extra:
                    read.assert_not_called()
                else:
                    self.assertEqual(read.call_args.args[0].name, "R-19.json")
            for broken in ("{", "{}", json.dumps(dict(data, role=16))):
                with patch.object(spar.Path, "read_text", return_value=broken), \
                        contextlib.redirect_stderr(io.StringIO()) as err:
                    self.assertEqual(spar.main(argv+["--start"]), 2)
                self.assertIn("单人实战选择", json.loads(err.getvalue())["error"])

    def test_review_destination_is_only_in_terminal_output(self):
        with TemporaryDirectory() as folder, \
                patch.object(spar.play, "config_path", return_value=spar.Path(folder)/"paths.json"), \
                patch.object(spar.challenge, "paths", return_value=("roms", "exe")), \
                patch.object(pgm, "realtime_binary", return_value="host"), \
                patch.object(spar.update, "verified_version", return_value="test"), \
                patch.object(pgm, "PGM"), patch.object(spar, "drive", return_value="达到练习帧数"), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(spar.main(["--start", "--team", "普通孔明", "--mission", "--headless",
                                        "--review", "--goal", "damage"]), 0)
            stats = json.loads(out.getvalue())
            dest = spar.Path(stats.pop("output"))
            self.assertEqual(dest.parent, spar.Path(folder)/"runs")
            self.assertEqual(stats, json.loads((dest/"summary.json").read_text("utf-8")))
            self.assertNotIn("verification", stats)
            self.assertEqual(stats["solo_profile"]["status"], "disabled")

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
        for argv in (["--mission"], ["--headless"], ["--frames", "0"], ["--frames", "18001"],
                     ["--mission", "--team", "庞统", "--frames", "240001"],
                     ["--boss", "步战孟优", "--mode", "R"]):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                spar.main(argv)

    def test_matching_the_reference_is_separate_from_winning(self):
        stats = dict(team=["普通孔明"], mode="N", route=dict(votes=["A"]),
                     buttons_sha256="one", completion=dict(total=4300))
        record = dict(name="普通孔明", mode="N", route=stats["route"],
                      audit=dict(buttons_sha256="one"), completion=stats["completion"])
        book = dict(runs=[record, dict(record, mode="R", completion=dict(total=5200))])
        self.assertEqual(spar.compare_mission(stats, book),
                         dict(finished=True, same_inputs=True, same_route=True, same_result=True))
        stats.update(buttons_sha256="two", route=dict(votes=["B"]))
        self.assertEqual(spar.compare_mission(stats, book),
                         dict(finished=True, same_inputs=False, same_route=False, same_result=True))
        del stats["completion"]
        self.assertFalse(spar.compare_mission(stats, book)["finished"])
        self.assertFalse(spar.compare_mission(stats, book)["same_result"])
        stats.update(team=["智孔明"])
        self.assertIsNone(spar.compare_mission(stats, book))

    def test_mission_digest_counts_the_same_inputs_with_or_without_video(self):
        game = Mock(frame=0, region=0, fps=60)
        game.step_av.return_value = (None, None)
        view = Mock()
        shown = spar.Screen(game, view, mission=True)
        quiet = spar.Screen(game, None, mission=True)
        for screen in (shown, quiet):
            screen.step(4, pgm.COIN)
            screen.step(2)
            screen.tick((pgm.LEFT | pgm.A,), "迎击")
        self.assertEqual(shown.buttons.digest(), quiet.buttons.digest())
        view.pump.return_value = False
        with self.assertRaises(spar.Closed):
            shown.tick((pgm.B,), "未执行")
        self.assertEqual(shown.buttons.digest(), quiet.buttons.digest())
        self.assertIsNone(spar.Screen(game, None).buttons)

    def test_headless_mission_observes_every_tick_and_never_joins_twice(self):
        for count, lives, pad in ((1, 2, pgm.A), (0, 2, pgm.A), (2, 2, pgm.A),
                                  (1, 3, pgm.A), (1, 2, pgm.START), (1, 2, pgm.COIN)):
            game = Mock(frame=0, region=0, fps=60)
            game.combat.return_value = {36: dict(hp=88, role=5, form=5)}
            view = dict(chapter=1, players={1: dict(character_id=5, lives_with_current=lives)},
                        enemies=[], transition=None, prompt=None)
            stats = dict(team=("普通孔明",), seats=(1,), boss=None, goal="auto", mission=True,
                         mode="R", actions=Counter())
            pilot = SimpleNamespace(guard=SimpleNamespace(reasons={}), labels={1: "观察"},
                                    chains=SimpleNamespace(events=[]), special=SimpleNamespace(events=[]),
                                    decide=Mock(return_value=(pad,)))

            def enter(screen, team, boss, mode):
                self.assertEqual(mode, "R")
                for _ in range(count):
                    screen.step(4, pgm.COIN)
                    screen.step(1, pgm.COIN)
                    screen.step(3)

            def step(n, *buttons):
                game.frame += n

            game.step.side_effect = step
            with patch.object(spar, "enter", enter), patch.object(spar.kov2_state, "read_ram", return_value=view), \
                    patch.object(spar.live_solo, "Pilot", return_value=pilot) as factory:
                if (count, lives, pad) != (1, 2, pgm.A):
                    with self.assertRaises(RuntimeError):
                        spar.drive(game, None, (None, stats), 3)
                    self.assertLessEqual(game.frame, count*8)
                    continue
                spar.drive(game, None, (None, stats), 3)
                self.assertEqual(game.frame, 11)
                factory.assert_called_once_with("auto", mode="R")
                self.assertEqual(pilot.decide.call_count, 3)
                self.assertEqual(stats["credits"], 1)
                keys = [pgm.COIN]*5 + [0]*3 + [pgm.A]*3
                expected = sha256(b"".join(k.to_bytes(2, "little") for k in keys))
                self.assertEqual(stats["buttons_sha256"], expected.hexdigest())
                self.assertEqual(stats["route"]["chapters"][0]["chapter"], 1)
                self.assertFalse(game.step_av.called)
                self.assertFalse(game.load.called)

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

    def test_recruit_damage_belongs_to_the_same_life(self):
        results = spar.Results(("普通孔明",))
        p = dict(character_id=5, lives_with_current=2)
        s = dict(players={1: p}, chapter_signal=6, phase_byte=0)
        for role, hp in ((5, 91), (26, 91), (26, 80), (26, 73), (5, 73), (5, 70),
                         (44, 1), (5, 64)):
            results.observe(s, {36: dict(role=role, form=5, hp=hp)})
        summary = results.seats[0]
        self.assertEqual((summary["hp_lost"], summary["hp_drops"]), (21, 3))
        self.assertEqual((summary["ally_hp_lost"], summary["ally_hp_drops"]), (18, 2))

    def test_last_hit_on_confirmed_recruit_counts_once(self):
        for hero, portrait, form, role, hp in (("普通孙权", 8, 9, 42, 21), ("普通孔明", 5, 5, 26, 25),
                                                ("霸孙权", 17, 20, 29, 11)):
            with self.subTest(role=role):
                results = spar.Results((hero,))
                p = dict(character_id=portrait, lives_with_current=2)
                state = dict(players={1: p}, chapter_signal=6, phase_byte=0)
                for active, life in ((form, hp), (role, hp), (role, hp-4), (role, 0),
                                     (role, 0), (form, 0), (form, 128)):
                    actor = dict(role=active, form=form, hp=life)
                    results.observe(state, {36: actor, 28: dict(role=42, form=42, hp=278)})
                    if not life:
                        self.assertIsNone(spar.live_solo.ally(state, actor))
                row = results.seats[0]
                self.assertEqual((row["hp_lost"], row["hp_drops"]), (hp, 2))
                self.assertEqual((row["ally_hp_lost"], row["ally_hp_drops"]), (hp, 2))

    def test_unverified_recruit_zero_does_not_claim_damage(self):
        for change in ("role", "form", "portrait", "badge", "phase", "transition",
                       "life", "unknown", "gap", "direct", "multiplayer"):
            with self.subTest(change=change):
                team = ("普通孔明", "普通赵云") if change == "multiplayer" else ("普通孔明",)
                results = spar.Results(team)
                p = dict(character_id=5, lives_with_current=None if change == "unknown" else 2)
                state = dict(players={1: p}, chapter_signal=6, phase_byte=0)
                actor = dict(role=5 if change == "direct" else 26, form=5, hp=25)
                results.observe(state, {36: actor})
                if change == "gap":
                    results.observe({}, {})
                actor.update(role=29 if change == "role" else 26, hp=0, form=4 if change == "form" else 5)
                state.update(phase_byte=8 if change == "phase" else 0, transition=change == "transition")
                p.update(character_id=6 if change == "portrait" else 5,
                         form_hint="夏侯惇" if change == "badge" else None)
                if change == "life":
                    p["lives_with_current"] = 1
                results.observe(state, {36: actor})
                self.assertEqual(results.seats[0]["hp_drops"], 0)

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
