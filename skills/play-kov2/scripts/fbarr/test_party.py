"""Offline party checks. No game files, emulator process, keyboard or window required."""
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import json
import unittest
from unittest.mock import Mock, patch

if __package__:
    from . import party
else:
    import party


def sample(players):
    return {"chapter": 1, "players": {
        n: {"character_id": code, "character_name": name, "lives_with_current": 2,
            "hp_pixels": None if n == 4 else 80, "gauge_full": 0}
        for n, (code, name) in enumerate(party.TEAMS[players], 1)
    }}


class Recorder:
    """Fake scheduling surface. Deliberately has no reset, save, load or close methods."""
    frame, region, fps, closed = 0, 0, 60, False

    def __init__(self, players, bad=None):
        self.inputs = []
        self.calls = []
        self.bad = bad
        self.signatures = {**party.MENU, **party.PICTURES[players]}
        self.reads = []
        self.data = sample(players)

    def step(self, n, *masks):
        if len(masks) != 4 or n <= 0:
            raise AssertionError("Expected four masks and a positive duration")
        self.inputs.extend([tuple(map(party.keymask, masks))]*n)
        self.frame += n

    def diagnostics(self, n):
        self.calls.append((self.frame, n))
        self.inputs.extend([None]*n)
        self.frame += n

    def screen(self):
        self.reads.append(self.frame)
        return self.signatures[self.frame] ^ int(self.frame == self.bad)

    def ram(self):
        if self.frame == party.PANEL_FRAME:
            return self.panels
        if self.frame in party.UNLOCKS or self.frame in (4003, 4027):
            ram = bytearray(0x14000)
            for f, pos in zip(party.UNLOCKS, (0x139F1, 0x139EF, 0x139ED)):
                if self.frame >= f:
                    ram[pos] = 255
            return ram
        if self.frame not in party.END.values():
            raise AssertionError("Unexpected state check during the BIOS menu")
        return self.data


class StartTests(unittest.TestCase):
    def setUp(self):
        sign = patch.object(party, "_signature", lambda raw, frame: raw)
        read = patch.object(party.spectate.replay, "read_ram", lambda state: state)
        for ctx in (sign, read):
            ctx.start()
            self.addCleanup(ctx.stop)

    def test_legacy_schedule_for_existing_records(self):
        expected = {
            3: "d0cca1dad4231c6fee2a82165259dc30dd6aa0c2ac048198778f125fa6fd2961",
            4: "eb4c2d84b81e55dfe3cebcd571584d2184cda40f7b710767f2f9db7a2e059c17",
        }
        for n in (3, 4):
            g = Recorder(n)
            g.signatures = {**party.MENU, **party.LEGACY_PICTURES[n]}
            party.start(g, n, legacy=True)
            data = json.dumps(g.inputs, separators=(",", ":")).encode("ascii")
            self.assertEqual(sha256(data).hexdigest(), expected[n])

    def test_full_input_stream_and_handoff(self):
        expected = {
            3: "4e3c6bcfbe39ac1ef0b9ebf65d337d19f633a2d0df5981174d08b05a65110f1f",
            4: "73272ca59fd88565536680ffce452554b04ee2925c7c38becabc86c7df51a696",
        }
        for n in (3, 4):
            for stride in (None, 1, 4):
                g = Recorder(n)
                pictures, notes = [], []

                def display(game, masks, label):
                    self.assertIs(game, g)
                    self.assertTrue(label)
                    pictures.append((g.frame, masks))

                result = party.start(g, n, every=stride or 4, preview=display if stride else None,
                                     checkpoint=lambda game, event: notes.append(event))
                self.assertIs(result, g.data)
                self.assertEqual(g.frame, 5924 if n == 3 else 5948)
                self.assertEqual(len(g.inputs), g.frame)
                self.assertEqual(g.calls, [(1300, 4)])
                self.assertEqual(g.reads, sorted(g.signatures))
                self.assertEqual([r["frame"] for r in notes], [s.end for s in party.schedule(n)])
                self.assertEqual(notes[-1]["team"], ("孔明", "血赵云", "张飞") if n == 3
                                 else ("孔明", "血赵云", "黄忠", "张飞"))
                data = json.dumps(g.inputs, separators=(",", ":")).encode("ascii")
                self.assertEqual(sha256(data).hexdigest(), expected[n])
                ends = {s.end for s in party.schedule(n)}
                wanted = [(f, row or party.RELEASED) for f, row in enumerate(g.inputs, 1)
                          if stride and (f % stride == 0 or f in ends) and not 1300 < f < 1304]
                self.assertEqual(pictures, wanted)
                self.assertEqual(set(result["players"]), set(range(1, n+1)))
                g.step(1, 16, 32, 8, 4 if n == 4 else 0)
                self.assertEqual(g.frame, party.END[n]+1)

    def test_operator_menu_and_fourth_seat(self):
        for n in (3, 4):
            g = Recorder(n)
            party.start(g, players=n)
            rows = g.inputs
            self.assertEqual(rows[1300:1304], [None]*4)
            self.assertEqual(rows[1304:1464], [party.RELEASED]*160)
            buttons = [8, 8, 64] + [8]*5 + [64] + [8]*4 + [64] + [8]*4 + [64]
            expected = [item for key in buttons for item in [(key, 0, 0, 0)]*4 + [party.RELEASED]*15]
            self.assertEqual(rows[1464:1825], expected)
            self.assertEqual(rows[2785:2789], [tuple([1]*n + [0]*(4-n))]*4)
            self.assertEqual(rows[2859:2863], [tuple([2]*n + [0]*(4-n))]*4)
            self.assertTrue(all(not any(x[1:]) for x in rows[:2785] if x))
            if n == 3:
                self.assertTrue(all(x[3] == 0 for x in rows if x))

    def test_roster_and_seat_specific_cursor_steps(self):
        for n in (3, 4):
            g = Recorder(n)
            party.start(g, n)
            rows = g.inputs
            self.assertEqual(rows[3341:3401], [masks for count, masks in party._steps(*party.duo.ROSTER)
                                               for _ in range(count)])
            self.assertEqual(rows[3719:3743], [(32, 16, 0, 0)]*4 + [party.RELEASED]*8
                             + [(32 if n == 3 else 0, 4, 0, 0)]*4 + [party.RELEASED]*8)
            for frame in party.UNLOCKS:
                self.assertEqual(rows[frame-48:frame], ([(896, 0, 0, 0)]*4 + [party.RELEASED]*4)*6)
            self.assertEqual([rows[f][0] for f in (3791, 3803)], [16, 4] if n == 3 else [4, 16])
            selected = 3979 if n == 3 else 3971
            ready = 4003 if n == 3 else 4027
            self.assertEqual(rows[3947:selected],
                             ([(16, 0, 0, 0)]*4 + [party.RELEASED]*4)*(4 if n == 3 else 3))
            self.assertEqual(rows[selected:ready],
                             ([(0, 0, 32, 0)]*4 + [party.RELEASED]*4)*(1 if n == 3 else 4)
                             + [party.RELEASED]*(16 if n == 3 else 24))
            self.assertEqual(rows[ready:ready+4], [tuple([64]*n+[0]*(4-n))]*4)

    def test_fail_before_next_menu_action_or_player_input(self):
        for n in (3, 4):
            for frame in (1464, 1521, 1616, 1635, 1711, 1730, 1806, 2859, 3719, 4237 if n == 3 else 4261):
                g = Recorder(n, bad=frame)
                with self.assertRaisesRegex(RuntimeError, str(frame)):
                    party.start(g, n)
                self.assertEqual(len(g.inputs), frame)

    def test_optional_four_panels_uses_existing_session(self):
        for stride in (1, 4):
            g = Recorder(4)
            party.start(g)
            g.panels = sample(4)
            for i, (item, qty) in enumerate(party.PANEL_ITEMS, 1):
                g.panels["players"][i].update(open_panel="items", hud_item_id=item, hud_item_count=qty)
            events, previews = [], []
            result = party.open_panels(g, every=stride,
                                       checkpoint=lambda game, record: events.append(record),
                                       preview=lambda game, held, label: previews.append((game.frame, held)))
            self.assertIs(result, g.panels)
            self.assertEqual(g.inputs[5948:], [(16, 32, 8, 4)]*14 + [party.RELEASED]*12
                             + [(256, 256, 256, 256)]*4 + [party.RELEASED]*24)
            self.assertEqual(g.frame, 6002)
            self.assertEqual(g.calls, [(1300, 4)])
            self.assertEqual(previews[-1], (6002, party.RELEASED))
            self.assertEqual(events[-1]["items"], ("烟雾弹 ×3", "金珠 ×3", "铁莲花 ×4", "火焰弹 ×4"))

    def test_partial_panels_do_not_count_as_four(self):
        g = Recorder(3)
        party.start(g, 3)
        with self.assertRaises(ValueError):
            party.open_panels(g)
        self.assertEqual(g.frame, 5924)
        for field, value in (("open_panel", None), ("hud_item_count", 0), ("hud_item_id", "0x022D")):
            g = Recorder(4)
            party.start(g)
            g.panels = sample(4)
            for seat, (item, qty) in enumerate(party.PANEL_ITEMS, 1):
                g.panels["players"][seat].update(open_panel="items", hud_item_id=item, hud_item_count=qty)
            g.panels["players"][2][field] = value
            with self.assertRaisesRegex(RuntimeError, "2P"):
                party.open_panels(g)
            self.assertEqual(g.frame, 6002)

    def test_invalid_configuration_never_presses_a_key(self):
        for n in (2, 5, True, 4.0, "3"):
            g = Recorder(4)
            with self.assertRaises(ValueError):
                party.start(g, n)
            self.assertFalse(g.inputs)
        for prop, value in (("fps", 59), ("frame", 1), ("region", 1), ("closed", True),
                            ("diagnostics", None)):
            g = Recorder(4)
            setattr(g, prop, value)
            with self.assertRaises((RuntimeError, ValueError)):
                party.start(g)
            self.assertFalse(g.inputs)
        for every in (0, True, 3):
            with self.assertRaises(ValueError):
                party.start(Recorder(4), every=every)
        with patch.object(party.spectate.replay, "read_ram", None):
            g = Recorder(4)
            with self.assertRaisesRegex(RuntimeError, "kov2_state"):
                party.start(g)
            self.assertFalse(g.inputs)

    def test_mismatched_clock_step_stops_without_menu_changes(self):
        g = Recorder(4)
        g.diagnostics = lambda n: None
        with self.assertRaisesRegex(RuntimeError, "1304"):
            party.start(g)
        self.assertEqual(len(g.inputs), 1300)


class CheckTests(unittest.TestCase):
    def test_live_clock_and_operator_highlight(self):
        w, h = party.SIZE
        blank = bytearray(w*h*4)
        altered = blank.copy()
        altered[210*w*4] = 1
        for frame in (1464, 1730, 1806, 1975):
            self.assertEqual(party._signature(blank, frame), party._signature(altered, frame))
        for frame in (1521, 1616, 1635, 1711):
            self.assertNotEqual(party._signature(blank, frame), party._signature(altered, frame))
        altered[111*w*4] = 1
        self.assertNotEqual(party._signature(blank, 1464), party._signature(altered, 1464))
        with self.assertRaises(ValueError):
            party._signature(b"", 1464)

    def test_actual_players_not_join_prompts(self):
        for count in (3, 4):
            valid = sample(count)
            self.assertIs(party._verify_team(valid, count), valid)
            with self.assertRaises(RuntimeError):
                party._verify_team(sample(7-count), count)
            wrong = sample(count)
            wrong["players"][2]["character_id"] = 0
            with self.assertRaisesRegex(RuntimeError, "2P"):
                party._verify_team(wrong, count)
            wrong["chapter"] = None
            with self.assertRaisesRegex(RuntimeError, "第一章"):
                party._verify_team(wrong, count)


class WatchTests(unittest.TestCase):
    def test_cli_range(self):
        self.assertEqual(party._args(["roms"]).players, 4)
        args = party._args(["roms", "--players", "3", "--watch", "--start-at", "3791", "--paused"])
        self.assertEqual((args.players, args.start_at, args.paused), (3, 3791, True))
        self.assertTrue(party._args(["roms", "--panels", "--watch", "--start-at", "6002"]).panels)
        self.assertEqual(party._lesson(4, True).end, 6002)
        with redirect_stderr(io.StringIO()):
            for options in (["--players", "2"], ["--players", "3", "--watch", "--start-at", "5925"],
                            ["--watch", "--start-at", "-1"], ["--speed", "2"], ["--paused"],
                            ["--watch", "--every", "8"], ["--players", "3", "--panels"],
                            ["--watch", "--start-at", "6002"]):
                with self.assertRaises(SystemExit):
                    party._args(["roms", *options])

    def test_separate_input_cards_without_opening_a_window(self):
        for n in (3, 4):
            view = object.__new__(party.PartyViewer)
            view._building, view._party_width, view.count = False, 210, n
            view.frame = party.END[n]
            view._values = {}
            view._put = lambda key, value, *args: view._values.update({key: value})
            view._caption_line = Mock()
            view._buttons = (16, 32, 8, 4 if n == 4 else 0)
            view._refresh((16, 32), "战斗", sample(n))
            self.assertIn("张飞", view._values[f"team_seat{n}"])
            self.assertEqual(view._values["team_input3"], party.spectate._keys(8))
            if n == 3:
                self.assertIn("空席", view._values["team_seat4"])
                self.assertEqual(view._values["team_summary4"], "未加入")
            else:
                self.assertIn("黄忠", view._values["team_seat3"])
                self.assertIn("血 —", view._values["team_summary4"])
                self.assertEqual(view._values["team_input4"], party.spectate._keys(4))
            self.assertEqual(party._lesson(n).cues[-1][0], view.frame)

    def test_cli_restart_and_release(self):
        with patch.object(party, "PartyViewer") as view, patch.object(party, "PGM") as host, \
                patch.object(party, "start", side_effect=[party.spectate._Restart(), sample(4)]) as start:
            party.main(["roms", "--watch", "--speed", "max"])
            self.assertEqual(host.call_count, 2)
            self.assertEqual(host.return_value.__exit__.call_count, 2)
            self.assertEqual(start.call_args.args[1], 4)
            self.assertIs(start.call_args.kwargs["preview"], view.return_value.preview)
            view.return_value.finish.assert_called_once()
            view.return_value.close.assert_called_once()
        with patch.object(party, "PartyViewer") as view, patch.object(party, "PGM") as host, \
                patch.object(party, "start", side_effect=party.spectate.SpectatorClosed()):
            party.main(["roms", "--watch"])
            host.return_value.__exit__.assert_called_once()
            view.return_value.finish.assert_not_called()
            view.return_value.close.assert_called_once()

    def test_cli_menu_check_shares_game(self):
        with patch.object(party, "PartyViewer") as view, patch.object(party, "PGM") as host, \
                patch.object(party, "start") as start, patch.object(party, "open_panels") as panels:
            party.main(["roms", "--panels"])
            host.assert_called_once()
            self.assertIs(start.call_args.args[0], panels.call_args.args[0])
            host.return_value.__exit__.assert_called_once()
            view.assert_not_called()

    def test_cli_without_tk(self):
        with patch.object(party, "PartyViewer") as view, patch.object(party, "PGM") as host, \
                patch.object(party, "start") as start, redirect_stdout(io.StringIO()):
            party.main(["roms", "--players", "3"])
            self.assertEqual(start.call_args.args[1], 3)
            self.assertIsNone(start.call_args.kwargs["preview"])
            host.return_value.__exit__.assert_called_once()
            view.assert_not_called()


if __name__ == "__main__":
    unittest.main()
