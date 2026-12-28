"""Small synthetic C-mode fixtures. No host, game data, window, or control table."""

from contextlib import ExitStack, redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

if __package__:
    from . import arena, arena_select
    from .fbarr import arena_battle, arena_short, pgm
else:
    import arena
    import arena_select
    from fbarr import arena_battle, arena_short, pgm


def player(score=0):
    return dict(
        character_id=5,
        score=score,
        lives_with_current=1,
        gauge_full=5,
        position_valid=True,
        weapon_id_hint="0x024C",
        panel_closed=True,
        item_candidates=[],
        equipment_candidates=[],
        spent_seals=[],
        inventory_slot_count=0,
        center_x=226,
        lane_y=182,
    )


def body(role, hp):
    return dict(role=role, form=role, hp=hp)


def motion(x):
    return dict(world_x=x, world_y=182, mode=2, vertical_offset=0, attack_group=0)


def field(hud):
    return dict(chapter_signal=8, players=hud, sprites=[], enemies=[], drops=[], camera=dict(x=0, y=0))


class Machine:
    """Only the interfaces needed to observe synthetic rounds and hold 1P buttons."""

    region, fps, diagnostics = 0, 60, None
    opening = None
    closed = False
    personal = True
    idle = False

    def __init__(self):
        self.keys = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.closed = True

    @property
    def frame(self):
        return len(self.keys)

    def step(self, duration, *keys):
        if any(pgm.keymask(k) for k in keys[1:]):
            raise AssertionError("Only one seat may play")
        self.keys.extend([pgm.keymask(keys[0]) if keys else 0] * duration)

    def step_av(self, *keys):
        self.step(1, *keys)
        return self.frame, -self.frame

    @property
    def phase(self):
        return divmod(self.frame - self.opening, 24)

    def ram(self):
        if self.opening is None:
            cursor = [(54, 130, 32, 11, 27, 0, 0x680225)]
            if hasattr(self, "opponents"):
                y, x = arena_select.POS[next(self.opponents)]
                cursor = [(80 + 40 * x, 51 + 39 * y, 32, 32, 14, 0, 1088501)]
            return dict(sprites=cursor)
        if self.idle:
            return field({})
        index, tick = self.phase
        score = min(12800, index * 1600 + (0 if tick < 3 else 600 if tick < 12 else 1600))
        return field({1: player(score)})

    def combat(self):
        if self.idle:
            return {}
        index, tick = self.phase
        c = {36: body(5, 128)}
        if index < len(self.pairs):
            for enemy, role in enumerate(self.pairs[index]):
                c[28 + enemy] = body(role, 77 if tick < 6 + 3 * enemy else 0)
        return c

    def party_motion(self):
        return {36: motion(226), 28: motion(187), 29: motion(296)}

    def screen(self):
        if self.opening is None:
            return b"menu"
        index, tick = self.phase
        if index == 8 and self.personal:
            return dict(kind="personal", total=12800)
        if index < 8 and tick >= 12:
            return dict(kind="bonus", bonus=1000, combo=1)
        return None


class Display:
    depth = 5
    closed = False
    close_after = None

    def __init__(self):
        self.frames = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.closed = True

    def pump(self, caption):
        return self.close_after is None or len(self.frames) < self.close_after

    def present(self, picture, pcm, label, *, ahead=()):
        if picture != len(self.frames) + 1 or pcm != -picture:
            raise AssertionError("Frames and sound must remain ordered")
        if len(ahead) >= self.depth:
            raise AssertionError("Unbounded presentation queue")
        self.frames.append(picture)

    def stats(self):
        return {"presented": len(self.frames)}


class Entry(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.game = Machine()
        self.view = Display()
        self.path = Path(self.stack.enter_context(TemporaryDirectory())).resolve()
        self.config = self.fake(arena.play, "config_path", return_value=self.path / "settings")
        self.fake(arena.update, "verified_version", return_value="test")
        self.fake(arena, "checked_paths", return_value=(None, None))
        self.launch = self.fake(pgm, "PGM", return_value=self.game)
        self.media = self.fake(arena.live_view, "media_modules")
        self.display = self.fake(arena.live_view, "View", return_value=self.view)
        self.fake(arena, "readings", return_value={})
        self.fake(arena_battle, "readings", return_value={})
        self.fake(arena_battle, "screen_read", new=lambda frame: frame)
        self.fake(arena_battle.Battle, "combat", return_value=(pgm.A, "tap"))
        self.fake(arena.kov2_state, "read_ram", new=lambda data, **kw: data)
        self.fake(arena, "enrich", new=lambda raw, state, combat: state)
        # Run the actual cold entry, three codes and menu confirmations.
        menu = arena.spar.selection_check
        self.fake(menu, "crc32", return_value=menu.BLUE[1][3])

        def unlocked(raw):
            mask = pgm.B | pgm.C | pgm.D
            keys = self.game.keys
            presses = sum(key == mask and (not i or keys[i - 1] != mask) for i, key in enumerate(keys))
            return list(arena.selection.ITEMS[: presses // 6])

        self.unlocked = self.fake(arena.selection, "unlocked", side_effect=unlocked)
        self.goals = self.fake(arena.spar, "_positions", wraps=arena.spar._positions)
        self.real_select = arena_select.select
        self.fake(arena_select, "select", side_effect=self.opening)

    def fake(self, owner, name, **kwargs):
        return self.stack.enter_context(patch.object(owner, name, **kwargs))

    def opening(self, seat, name, double, order):
        def menu(frame):
            self.game.opponents = iter(order)
            return 0x8B283CC0 if double else 0xB634DB6D

        with patch.object(arena.challenge, "crc32", side_effect=menu):
            plan = self.real_select(seat, name, double, order)
        self.game.opening, self.game.pairs = seat.frame, plan["pairs"]
        return plan

    def call(self, *args, code=0):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            actual = arena.main(list(args))
        self.assertEqual(actual, code, err.getvalue())
        return json.loads((err if code else out).getvalue())

    def test_default_check_and_explicit_review_check_never_start(self):
        for args in ((), ("--check", "--review", "--headless", "--double")):
            result = self.call(*args)
            self.assertFalse(result["started"])
            self.assertFalse(result["verified"])
        self.launch.assert_not_called()
        self.display.assert_not_called()
        self.config.assert_not_called()
        self.assertEqual(list(self.path.iterdir()), [])

    def test_invalid_double_order_never_launches(self):
        self.call("--start", "--double", "--order", *([next(iter(arena.CHOICES))] * 16), code=2)
        self.launch.assert_not_called()
        self.display.assert_not_called()

    def test_tampered_unlock_aborts_before_selection(self):
        self.unlocked.side_effect = [[]]
        self.call("--start", "--headless", code=2)
        self.goals.assert_not_called()
        self.assertIsNone(self.game.opening)
        self.assertTrue(self.game.closed)

    def test_nonzero_boot_cannot_resume(self):
        self.game.keys.append(0)
        self.call("--start", "--headless", code=2)
        self.assertEqual(self.game.frame, 1)
        self.unlocked.assert_not_called()

    def test_opening_credits_and_other_seats_are_guarded(self):
        seat = arena.Seat(self.game, None)
        seat.step(2, pgm.COIN)
        seat.step(1)
        with self.assertRaises(ValueError):
            seat.step(1, pgm.COIN)
        with self.assertRaises(ValueError):
            seat.step(1, 0, pgm.START)
        self.assertEqual(self.game.frame, 3)

    def check_finish(self, result, width):
        self.assertTrue(result["verified"], result["reason"])
        self.assertEqual(result["players"], 1)
        self.assertEqual((result["credits"], result["starts"]), (1, 2))
        self.assertEqual(result["codes"], list(arena.selection.ITEMS))
        self.assertEqual(self.unlocked.call_count, 4)
        self.assertEqual(len(result["rounds"]), 8)
        self.assertTrue(all(len(r["initial"]) == width for r in result["rounds"]))
        self.assertEqual(result["score"]["personal"]["total"], 12800)
        self.assertEqual(result["end"], self.game.frame)
        self.assertTrue(self.game.closed)
        self.assertFalse(any(k & (pgm.COIN | pgm.START) for k in self.game.keys[result["opening"] :]))
        for r in result["rounds"]:
            self.assertEqual(r["end"] - r["start"], 9 if width == 2 else 6)
            self.assertEqual(self.game.keys[r["end"] - 1], pgm.A)
            self.assertEqual(self.game.keys[r["end"]], 0)

    def test_headless_single_has_no_media_or_review_output(self):
        result = self.call("--start", "--headless")
        self.check_finish(result, 1)
        self.display.assert_not_called()
        self.media.assert_not_called()
        self.config.assert_not_called()
        self.assertFalse(set(result) & {"actions", "events", "plan", "receipts"})
        self.assertFalse(result["recording"])
        self.assertIsNone(result["output"])
        self.assertEqual(result["opening_fighter"]["hp"], 128)
        self.assertEqual(list(self.path.iterdir()), [])

    def test_buffered_double_is_one_seat_and_waits_for_both_zeroes(self):
        result = self.call("--start", "--double")
        self.check_finish(result, 2)
        self.assertEqual(self.view.frames, list(range(1, self.game.frame + 1)))
        self.assertTrue(self.display.call_args.kwargs["sound"])
        self.assertTrue(self.view.closed)
        self.config.assert_not_called()
        self.assertEqual(self.game.keys.count(pgm.C | pgm.D), 128)

    def test_review_is_explicit_and_ends_with_no_key(self):
        result = self.call("--start", "--mute", "--review")
        self.check_finish(result, 1)
        self.assertFalse(self.display.call_args.kwargs["sound"])
        self.assertEqual(self.game.keys.count(pgm.C | pgm.D), 0)
        self.assertTrue(result["recording"])
        dest = Path(result["output"])
        self.assertTrue(dest.resolve().is_relative_to(self.path.resolve()))
        rows = [
            json.loads(line) for line in (dest / "events.jsonl").read_text(encoding="utf8").splitlines()
        ]
        self.assertIsNone(rows[-1]["buttons"])
        self.assertEqual(rows[-1]["frame"], self.game.frame)
        saved = json.loads((dest / "summary.json").read_text(encoding="utf8"))
        self.assertTrue(saved["verified"])
        self.assertEqual(saved["buttons_sha256"], result["buttons_sha256"])

    def test_buffered_escape_stops_worker_and_releases_both_handles(self):
        self.view.close_after = 20
        result = self.call("--start")
        self.assertFalse(result["verified"])
        self.assertEqual(result["reason"], "窗口关闭")
        self.assertTrue(self.game.closed and self.view.closed)
        self.assertLessEqual(self.game.frame, self.view.close_after + self.view.depth)
        self.assertIsNone(self.game.opening)

    def second_seat(self, active):
        raw, combat, movement = self.game.ram, self.game.combat, self.game.party_motion

        def state():
            value = raw()
            if self.game.opening is not None and active():
                value["players"][2] = dict(player(), character_id=8)
            return value

        def bodies():
            value = combat()
            if active():
                value[37] = body(9, 128)
            return value

        def positions():
            value = movement()
            if active():
                value[37] = motion(128)
            return value

        self.game.ram, self.game.combat, self.game.party_motion = state, bodies, positions

    def test_second_player_is_not_a_second_opponent(self):
        self.second_seat(lambda: True)
        result = self.call("--start", "--headless", "--double")
        self.assertFalse(result["verified"])
        self.assertFalse(any(self.game.keys[result["opening"] :]))

    def test_second_player_join_during_fourth_wave_invalidates_one_seat(self):
        self.second_seat(lambda: self.game.phase[0] == 3)
        result = self.call("--start", "--headless")
        self.assertFalse(result["verified"])
        self.assertGreaterEqual(len(result["rounds"]), 3)

    def test_opening_evidence_belongs_to_the_first_valid_live_frame(self):
        raw = self.game.ram

        def state():
            value = raw()
            if self.game.frame == self.game.opening:
                value.update(chapter_signal=0, transition=True)
                value["players"][1]["lives_with_current"] = 2
            return value

        self.game.ram = state
        result = self.call("--start", "--headless", "--review")
        self.assertTrue(result["verified"])
        self.assertEqual(result["initial"], result["opening"] + 1)
        self.assertEqual(result["opening_fighter"]["frame"], result["initial"])
        self.assertEqual(result["opening_fighter"]["lives"], 1)

    def test_buffered_exit_preserves_partial_review_and_counts_only_delivered_keys(self):
        def pump(label):
            return self.game.opening is None or len(self.view.frames) < self.game.opening + 63

        self.view.pump = pump
        result = self.call("--start", "--review")
        self.assertFalse(result["verified"])
        self.assertEqual(result["reason"], "窗口关闭")
        dest = Path(result["output"])
        saved = json.loads((dest / "summary.json").read_text(encoding="utf8"))
        self.assertFalse(saved["verified"])
        self.assertEqual(saved["end"], self.game.frame)
        self.assertEqual(len(saved.get("rounds", ())), 3)
        self.assertEqual(len(saved["health"]), 3)
        self.assertEqual(len(saved["inventory"]), 3)
        self.assertEqual(saved["score"]["rounds"][1]["credited"], 3200)
        self.assertEqual(sum(saved["actions"].values()), saved["end"] - saved["opening"])
        self.assertTrue(self.game.closed and self.view.closed)

    def test_first_frame_limit_never_counts_as_success(self):
        result = self.call("--start", "--headless", "--frames", "1")
        self.assertEqual(result["end"], result["opening"])
        self.assertFalse(result["verified"])

    def test_missing_opening_fighter_cannot_wait_for_whole_match(self):
        self.game.idle = True
        result = self.call("--start", "--headless", "--frames", "12000")
        self.assertFalse(result["verified"])
        self.assertLessEqual(result["end"] - result["opening"], 3601)
        self.assertFalse(any(self.game.keys[result["opening"] :]))

    def test_no_personal_score_after_clear_has_a_bounded_wait(self):
        self.game.personal = False
        result = self.call("--start", "--headless", "--frames", "16000")
        self.assertTrue(result["cleared"])
        self.assertFalse(result["verified"])
        self.assertLessEqual(result["end"] - result["rounds"][-1]["end"], 9001)


class LostBody(unittest.TestCase):
    def setUp(self):
        self.state = field({1: player()})
        self.combat = {28: body(30, 880), 36: body(5, 128)}
        self.motion = {28: motion(187), 36: motion(226)}
        key = arena_short.feature(*arena_short.scan(self.combat, self.motion, (28,)), player())
        with patch.object(arena_battle, "readings", return_value={key: "28B"}):
            self.battle = arena_battle.Battle(((30,),), 5, 5)
        self.battle.kit = SimpleNamespace(done=True)
        cue = patch.object(arena_battle, "screen_read", return_value=None)
        cue.start()
        self.addCleanup(cue.stop)
        self.assertEqual(self.step(1)[0], pgm.DOWN)
        self.assertTrue(self.battle.panel.active)

    def step(self, frame):
        return self.battle.step(frame, self.state, self.combat, self.motion, lambda: None)

    def test_zero_hp_clears_buffered_action_even_if_hud_disappears(self):
        self.combat[36]["hp"] = 0
        self.state["players"] = {}
        observed = [self.step(i)[0] for i in range(2, 10)]
        self.assertEqual(observed, [0] * 8)
        self.assertEqual(self.battle.dead, 2)
        self.assertFalse(self.battle.panel.active)

    def test_zero_hp_stops_the_live_cast_and_discards_pending_drink(self):
        self.combat[36]["hp"] = 0
        pending = Mock()
        pending.poll.return_value = pgm.D, "pending"
        self.battle.panel.drink = pending
        self.assertEqual(self.step(2)[0], 0)
        self.assertFalse(self.battle.panel.active)
        self.assertIsNone(self.battle.panel.drink)
        pending.poll.assert_not_called()

    def test_after_zero_exit_is_quiet_while_checking_the_end_screen(self):
        self.combat[36]["hp"] = 0
        keys = []
        for frame in range(2, 4102):
            keys.append(self.step(frame)[0])
            if self.battle.reason:
                break
        self.assertTrue(self.battle.reason)
        self.assertFalse(any(keys))
        self.assertFalse(self.battle.schedule.cleared)


if __name__ == "__main__":
    unittest.main()
