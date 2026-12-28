"""Synthetic transitions for the single-seat challenge, independent of the game installation."""

from collections import Counter
import io
import json
from unittest import TestCase, main
from unittest.mock import patch

if __package__:
    from . import arena, arena_select
    from .fbarr import arena_battle
else:
    import arena
    import arena_select
    from fbarr import arena_battle

pgm = arena.pgm


class Desk:
    region = frame = 0
    fps = 60
    diagnostics = None

    def step(self, n, key=0):
        self.frame += n

    def step_av(self, key=0):
        self.step(1, key)
        return self.frame, None

    def screen(self):
        return self.frame

    def ram(self):
        return samples(self)[0]

    def combat(self):
        return samples(self)[1]

    def party_motion(self):
        return samples(self)[2]


def enter(g, name, double, order):
    g.step(1, pgm.COIN)
    g.step(1)
    for _ in range(2):
        g.step(1, pgm.START)
        g.step(1)
    g.step(24)
    g.g.pairs = arena_select.itinerary(double, order)
    return dict(player=5, checks=[10, 12, 14], pairs=g.g.pairs)


def samples(g):
    f = g.frame
    n, t = divmod(max(0, f - 39), 24)
    hp = 77 if t < 6 else 0
    score = 1600 * n + (0 if t < 3 else 600 if t < 12 else 1600)
    p = dict(
        character_id=5,
        score=score,
        lives_with_current=1,
        form_hint=None,
        hp=128,
        gauge_full=5,
        gauge_pixels=64,
        gauge_max_hint=True,
        panel_closed=True,
        center_x=167,
        lane_y=205,
        position_valid=True,
        inventory_slot_count=0,
        item_candidates=[],
        equipment_candidates=[],
        spent_seals=[],
    )
    s = dict(chapter_signal=8, players={1: p}, drops=[], enemies=[], camera=dict(x=0, y=0), sprites=[])
    c = {36: dict(role=5, form=5, hp=128)}
    m = {36: dict(world_x=167, world_y=205, mode=2, vertical_offset=0)}
    if f >= 39 and n < 8:
        for i, role in enumerate(g.pairs[n], 28):
            c[i] = dict(role=role, form=role, hp=hp)
            m[i] = dict(world_x=315, world_y=211, mode=2, vertical_offset=0)
    return s, c, m


def cue(f):
    if f >= 231:
        return dict(kind="personal", total=12800, combo=9)
    j = (f - 39) % 24
    if j == 9:
        return dict(kind="slash")
    if j >= 12:
        return dict(kind="bonus", bonus=1000, combo=1)


class Display:
    shown = 0

    def pump(self, label):
        return True

    def present(self, picture, pcm, label):
        self.shown += 1


class Arena(TestCase):
    def trial(self, double=False, view=None, action=pgm.A, limit=268):
        board = Desk()
        stats = dict(
            name="普通孔明",
            portrait=5,
            double=double,
            players=1,
            started=True,
            verified=False,
            pairs=arena_select.itinerary(double),
            actions=Counter(),
        )
        log = io.StringIO()
        with (
            patch.object(arena_select, "select", enter),
            patch.object(arena.kov2_state, "read_ram", lambda s, sprites: s),
            patch.object(arena_battle, "screen_read", cue),
            patch.object(arena_battle.Battle, "combat", return_value=(action, "A")),
        ):
            reason = arena.drive(board, view, (log, stats), limit)
        self.assertTrue(stats["started"] is True)
        self.assertEqual(stats["end"], board.frame)
        self.assertEqual(stats["credits"], 1)
        self.assertEqual(stats["starts"], 2)
        self.assertEqual(stats["initial"], 30)
        self.assertIsNone(json.loads(log.getvalue().splitlines()[-1])["buttons"])
        return stats, reason

    def test_last_zero_without_hud_cannot_borrow_old_player_health(self):
        # Final KO at 213. The last readable HUD belonged to the previous frame.
        original = samples

        def missing(g):
            state, actors, motion = original(g)
            if g.frame == 213:
                actors[36]["hp"] = 0
                state["players"] = {}
            elif g.frame > 213:
                # Scores return for the bonus, but the fighter never comes back.
                state["players"][1]["hp"] = 0
                del actors[36], motion[36]
            return state, actors, motion

        with patch(__name__ + ".samples", new=missing):
            for double in (False, True):
                with self.subTest(double=double):
                    result, _ = self.trial(double=double)
                    self.assertFalse(result["verified"])

    def test_last_opponent_active_after_transition_invalidates_ranking(self):
        # The same actor comes back for 16 frames across the bonus. On the
        # first personal screen the roster disappears, with no second zero.
        original = samples

        def returned(g):
            state, actors, motion = original(g)
            if g.frame == 214:
                state["transition"] = True
            elif 215 <= g.frame < 231:
                actors[28]["hp"] = 3
                motion[28]["mode"] = 2
            return state, actors, motion

        with patch(__name__ + ".samples", new=returned):
            for double in (False, True):
                with self.subTest(double=double):
                    result, _ = self.trial(double=double)
                    self.assertFalse(result["verified"])

    def test_one_retired_frame_then_empty_field_allows_ranking(self):
        # Mode 11 never becomes active. The slot clears before the bonus.
        original = samples

        def retired(g):
            state, actors, motion = original(g)
            if g.frame == 214:
                actors[28]["hp"] = 3
                motion[28].update(mode=11, attack_group=0)
            elif 215 <= g.frame < 231:
                del actors[28], motion[28]
            return state, actors, motion

        with patch(__name__ + ".samples", new=retired):
            for double in (False, True):
                with self.subTest(double=double):
                    result, reason = self.trial(double=double)
                    self.assertTrue(result["verified"], reason)
                    self.assertEqual(result["ordered"], 8)
                    self.assertEqual(result["rounds"][-1]["end"], 213)
                    self.assertEqual(result["score"]["personal"]["total"], 12800)

    def test_no_review_preserves_the_small_opening_record(self):
        stats, _ = self.trial()
        arena.compact_output(stats)
        self.assertEqual(set(stats["opening_fighter"]), {"frame", "hp", "lives", "bars"})
        self.assertEqual([stats["opening_fighter"][k] for k in ("hp", "lives", "bars")], [128, 1, 5])
        self.assertFalse({"events", "actions", "receipts", "plan"} & stats.keys())
        self.assertFalse(any("events" in r for r in stats["inventory"]))

    def test_review_path_outside_install_tree(self):
        folder = arena.Path(arena.__file__).resolve().parents[1]
        with patch.object(arena.play, "config_path", return_value=folder / "settings" / "paths.json"):
            with self.assertRaisesRegex(ValueError, "技能目录"):
                arena.review_path()

    def test_check_warns_if_only_generic_actions_are_available(self):
        from tempfile import TemporaryDirectory
        from contextlib import redirect_stdout

        with TemporaryDirectory() as temp:
            cfg = arena.Path(temp) / "paths.json"
            for review in (False, True):
                result = io.StringIO()
                with (
                    patch.object(arena.play, "config_path", return_value=cfg),
                    patch.object(arena, "checked_paths", return_value=("roms", "frontend")),
                    patch.object(arena.update, "verified_version", return_value="test"),
                    patch.object(arena, "readings", return_value={}),
                    redirect_stdout(result),
                ):
                    self.assertEqual(
                        arena.main(["--check", "--headless"] + (["--review"] if review else [])), 0
                    )
                stats = json.loads(result.getvalue())
                self.assertFalse(stats["recording"])
                self.assertEqual(stats["review_requested"], review)
                self.assertIsNone(stats["output"])
                self.assertIn("常规应对", stats["warning"])
                self.assertFalse(list(cfg.parent.iterdir()))

    def test_two_formats_eight_groups_no_display_bias(self):
        for double in (True, False):
            with self.subTest(double=double):
                display = Display()
                raw, _ = self.trial(double=double)
                live, _ = self.trial(double=double, view=display)
                self.assertEqual(display.shown, live["end"])
                self.assertEqual(raw, live)
                self.assertTrue(raw["verified"])
                self.assertEqual(raw["ordered"], 8)
                self.assertEqual(len(raw["rounds"]), 8)
                self.assertEqual(raw["score"]["personal"]["total"], 12800)
                json.dumps(raw, ensure_ascii=False)

    def test_health_counts_cleanup_once_before_award(self):
        row = arena.injury()
        state = dict(chapter_signal=8, players={1: dict(character_id=14)})
        for f, hp in ((15, 103), (20, 65), (21, 65), (207, 58), (212, 58), (213, 74)):
            arena.observe_health(row, state, dict(role=16, form=16, hp=hp), 14, 16, f, 20, 212)
        self.assertEqual(
            row,
            dict(
                events=2, lost=45, post_events=1, post_lost=7, start=103, at_ko=65, finish=58, recovered=0
            ),
        )

    def test_health_respects_identity_gaps_and_recovery(self):
        row = arena.injury()
        state = dict(chapter_signal=8, players={1: dict(character_id=0)})

        def see(f, hp, s=state, role=0):
            arena.observe_health(row, s, dict(role=role, form=0, hp=hp), 0, 0, f, 11, None)

        see(1, 110)
        see(2, 0, dict(state, transition=True))
        see(3, 0, dict(state, players={}))
        see(4, 0, dict(state, chapter_signal=1))
        see(5, 0, role=26)
        see(6, False)
        see(7, 128)
        see(8, 999)
        see(9, 0, dict(state, players={1: dict(character_id=False)}))
        see(10, 85)
        see(11, 83)
        self.assertEqual(
            row,
            dict(
                start=110, finish=83, lost=45, events=2, post_lost=0, post_events=0, at_ko=83, recovered=18
            ),
        )

    def test_health_is_separate_for_each_group(self):
        stats, _ = self.trial()
        self.assertEqual(len(stats["health"]), 8)
        self.assertTrue(
            all(q["start"] == q["at_ko"] == q["finish"] == 128 and q["lost"] == 0 for q in stats["health"])
        )
        self.assertTrue(stats["reconciled"])

    def test_no_credit_or_start_during_fight(self):
        for key in (pgm.START, pgm.COIN):
            with self.assertRaises(RuntimeError):
                self.trial(action=key)

    def test_frame_limit_cannot_spend_or_log_an_unsent_item(self):
        received = []
        observe = arena.Balance.observe

        def track(account, frame, state, body, pad, **kw):
            received.append((frame, pad))
            return observe(account, frame, state, body, pad, **kw)

        with patch.object(arena.Balance, "observe", track):
            stats, _ = self.trial(limit=42, action=pgm.D)
        self.assertEqual(received[-2:], [(41, pgm.D), (42, 0)])
        self.assertFalse(stats["verified"])

    def test_interrupted_session_is_not_a_completion(self):
        stats, _ = self.trial(limit=80)
        self.assertFalse(stats["verified"])

    def test_seat_refuses_second_coin_and_other_players(self):
        seat = arena.Seat(Desk(), None, mission=True)
        seat.step(3, pgm.COIN)
        seat.step(1, pgm.COIN)
        seat.step(1)
        with self.assertRaises(ValueError):
            seat.step(2, pgm.COIN)
        with self.assertRaises(ValueError):
            seat.step(3, pgm.A, pgm.RIGHT)


if __name__ == "__main__":
    main()
