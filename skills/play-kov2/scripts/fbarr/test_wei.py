"""Offline checks of the Wei ship exercise. No game data or native core required."""
import io
import json
import struct
import unittest
from contextlib import redirect_stderr
from hashlib import sha256
from unittest.mock import patch

if __package__:
    from . import wei, kov2_state as st
else:
    import wei
    import kov2_state as st


def expand(rows):
    return [(a, b) for n, a, b in rows for _ in range(n)]


def entry(ram, rows, lanes, queue, pos, row, lane):
    desc = bytes([len(rows)+1])+bytes(9)
    ram[pos:pos+10] = desc
    lanes[pos] = lane
    queue[desc] = len(rows)
    rows.append(row)


class Room(unittest.TestCase):
    def setUp(self):
        self.ram = bytearray(0x20000)
        self.args = (self.ram, [], {}, {})
        for index, number in enumerate((1, 2, 3, 5)):
            struct.pack_into(">HHB", self.ram, 0x15342+index*32, 63+number*256, 142, int(number == 2))
        self.ram[0x15532] = 1

    def add(self, pos, row, depth):
        ram, rows, queue, lanes = self.args
        entry(ram, rows, lanes, queue, pos, row, depth)

    def decode(self, *coords):
        return st._wei_ship(bytes(self.ram), *self.args[1:], *coords)

    def test_flat_and_raised_deck_ring(self):
        self.add(0x17C58, [106, 142, 48, 12, 19, 0, 0x7767A4], 175)
        deck = self.decode(11, 2, 774, 24)
        ring = deck["ring"]
        self.assertEqual((ring["stage"], ring["center_x"], ring["lane_y"]), ("flat", 130, 151))
        self.args[1][0] = [101, 134, 32, 28, 19, 0, 0x77683F]
        self.assertEqual(self.decode(11, 2, 779, 16)["ring"]["stage"], "raised")
        for coords in [(11, 1, 779, 16), (11, 2, 778, 16), (11, 2, 779, 17), (12, 2, 779, 16)]:
            self.assertIsNone(self.decode(*coords))
        self.args[3][0x17C58] = 176
        self.assertIsNone(self.decode(11, 2, 779, 16))

    def test_fourth_is_independent_of_ordinary_candles(self):
        self.add(0x17C80, [70, 49, 112, 66, 19, 0, 0x79C9CE], 142)
        self.add(0x17C76, [326, 49, 112, 66, 19, 0, 0x79C9CE], 142)
        scene = self.decode(13, 3, 969, 27)
        self.assertEqual([v["number"] for v in scene["visible"]], [4, 5])
        self.assertEqual(scene["hit"], [1, 3, 5])
        self.assertIs(scene["fourth_tilted"], False)
        self.args[1][0] = [58, 43, 112, 73, 19, 0, 0x79CD72]
        self.assertIsNone(self.decode(13, 3, 969, 27)["fourth_tilted"])
        self.args[3][0x17C80] = 0
        for phase in (13, 16):
            scene = self.decode(phase, 3, 969, 27)
            self.assertEqual(scene["hit"], [1, 3, 5])
            self.assertIs(scene["fourth_tilted"], True)

    def test_candle_during_late_countdown_and_hatch_entry(self):
        self.add(0x17C80, [80, 51, 112, 66, 19, 0, 0x79C9CE], 142)
        self.assertIs(self.decode(13, 4, 959, 25)["fourth_tilted"], False)
        self.args[1][0] = [68, 45, 112, 73, 19, 0, 0x79CD72]
        self.args[3][0x17C80] = 0
        for phase in (13, 16):
            scene = self.decode(phase, 4, 959, 25)
            self.assertEqual(scene["hit"], [1, 3, 5])
            self.assertIs(scene["fourth_tilted"], True)
        self.assertIsNone(self.decode(13, 5, 959, 25))
        self.assertIsNone(self.decode(15, 4, 959, 25))
        self.assertIsNone(self.decode(16, 4, 0, 16))

    def test_untrusted_counts_coordinates_or_descriptors_fail_closed(self):
        def scene():
            return self.decode(13, 2, 0, 16)
        self.assertIsNone(scene())
        self.add(0x17C58, [270, 60, 112, 66, 19, 0, 0x79CBA0], 142)
        self.assertIsNone(scene()["fourth_tilted"])
        for address in (0x15342, 0x15344, 0x15346, 0x153A2, 0x15532):
            self.ram[address] ^= 2
            self.assertIsNone(scene())
            self.ram[address] ^= 2
        self.args[2].clear()
        self.assertIsNone(scene())
        self.assertIsNone(st.read_ram(bytes(0x20000))["wei_ship"])


class InputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = wei.read_inputs()
        cls.log = expand(cls.rows)

    def span(self, start, end):
        return self.log[start-wei.START:end-wei.START]

    def test_exact_inputs_and_boundaries(self):
        self.assertEqual(len(self.rows), 1386)
        self.assertEqual(len(self.log), wei.END-wei.START)
        self.assertEqual(sha256(json.dumps(self.log, separators=(",", ":")).encode("ascii")).hexdigest(),
                         "6fc0dee27277488a9eb75c2fc4a42f10ca90a478a948e5d7ddefb42f7d6f0247")
        self.assertEqual(len(wei.CHECKS), 60)
        for table in (wei.CUES, wei.GUIDE):
            frames = [f for f, _ in table]
            self.assertEqual(frames, sorted(set(frames)))
            self.assertEqual(frames[-1], wei.END)
        with patch.object(wei.mh, "END", 0), self.assertRaises(ValueError):
            wei.read_inputs()
        for field in ("hp", "weapon1", "weapon2", "armor", "halberd", "fire", "token", "slots"):
            self.assertEqual(wei.CHECKS[wei.CELLAR].fields[field], wei.mh.CHECKS[wei.START].fields[field])

    def test_vote_and_deck(self):
        self.assertEqual(self.span(74252, 74280), [(64, 0)]*5 + [(0, 0)]*18 + [(0, 64)]*5)
        self.assertEqual(wei.CHECKS[74270].fields["votes"], {"A": 1, "B": 0})
        self.assertEqual([a for a, b in self.span(76115, 76148)], [136]*4+[0]*19+[64]*10)
        self.assertEqual(self.span(76148, 76304), [(0, 0)]*156)
        self.assertEqual(self.span(76304, 76362), [(0, 16)]*58)

    def test_jump_order_and_scoring(self):
        for index, (start, end) in enumerate(((77153, 77177), (77457, 77488), (80411, 80444)), 1):
            self.assertEqual([a for a, b in self.span(start, start+15)], [128]*4+[0]*7+[64]*4)
            self.assertEqual(wei.CHECKS[end].fields["candles"], (1, 3, 5)[:index])
        self.assertEqual(self.span(wei.FORK, wei.BLAST), expand([
            (4, 0, 128), (15, 0, 0), (4, 0, 64), (45, 0, 0), (4, 0, 128),
            (9, 0, 0), (4, 0, 64), (115, 0, 0)]))
        for frame in (80444, 80555, 80603):
            point = wei.CHECKS[frame].fields
            self.assertEqual(point["score"], wei.FINAL)
            self.assertEqual(point["fourth"], frame == 80603)
        self.assertEqual(self.span(80890, 80936), [(16, 0)]*4 + [(0, 0)]*4 + [(16, 0)]*38)

    def test_open_slots_stack_and_route_tradeoff(self):
        fields = {k: m.fields for k, m in wei.CHECKS.items()}
        self.assertEqual(self.span(81190, 81194), [(0, 384)]*4)
        self.assertEqual(self.span(81202, 81206), [(64, 0)]*4)
        for f, gold, used in ((81162, (4, 2), (8, 8)), (81202, (4, 0), (8, 7)),
                              (81241, (6, 0), (8, 7))):
            self.assertEqual((fields[f]["gold"], fields[f]["slots"]), (gold, used))
        self.assertEqual(self.span(81266, 81270), [(0, 512)]*4)
        self.assertEqual(self.span(81400, 81404), [(384, 0)]*4)
        self.assertEqual(fields[81397]["selected1"], "0x021E")
        self.assertEqual(fields[81406]["ground_herb"], 1)
        self.assertEqual(fields[81416]["slots"], (7, 7))
        self.assertEqual(fields[81416]["tactic"], (0, 2))
        self.assertEqual(fields[81495]["manual"], (1, 0))
        self.assertEqual(fields[81798]["ground_vermilion"], 1)
        for f in (81886, wei.END):
            self.assertEqual(fields[f]["slots"], (8, 8))
            self.assertEqual(fields[f]["vermilion"], (0, 1))
            self.assertEqual(fields[f]["seal"], (0, 1))
            self.assertEqual(fields[f]["halberd"], (0, 1))
            self.assertEqual(fields[f]["fire"], (0, 3))
            self.assertEqual(fields[f]["caoren"], (0, 1))
            self.assertEqual(fields[f]["hp"], wei.HP)

    def test_treasure_delta_and_exit(self):
        fields = {k: m.fields for k, m in wei.CHECKS.items()}
        for a, b, seat, drop in ((81495, 81611, 1, 60000), (81702, 81754, 0, 100000)):
            self.assertEqual(fields[a]["treasure"], (drop,))
            self.assertEqual(fields[b]["score"][seat] - fields[a]["score"][seat], drop)
        self.assertEqual(fields[82621]["gauge"], (0, 2))
        self.assertEqual(fields[82803]["selected2"], wei.mh.TACTIC)
        self.assertEqual(self.span(82936, 82991), [(4, 4)]*55)
        self.assertEqual(self.span(82991, wei.END), [(0, 0)]*241)
        self.assertEqual(fields[82936]["phase"], 16)
        self.assertEqual(fields[wei.END]["phase"], 13)


class Clock:
    frame, fps, region = wei.START, 60, 0

    def __init__(self):
        self.log, self.trials = [], []
        self.snapshot = None

    def step(self, n, a, b):
        if n < 1:
            raise AssertionError("nonpositive step")
        self.log.extend([(a, b)]*n)
        self.frame += n

    def save(self, slot):
        assert self.frame == wei.FORK and slot == 28
        self.snapshot = self.frame, len(self.log)

    def load(self, slot):
        assert slot == 28
        self.frame, cut = self.snapshot
        self.trials.append(self.log[cut:])
        self.log = self.log[:cut]

    def screen(self):
        if self.frame == wei.START:
            return wei.mh.CHECKS[self.frame].crc
        if self.frame == wei.BLAST and self.log[-200:].count((0, 64)) == 4:
            return 0x56101f8d
        return wei.CHECKS[self.frame].crc


class Playback(unittest.TestCase):
    def setUp(self):
        crc = patch.object(wei.zh, "crc32", lambda x: x)
        ram = patch.object(wei.zh.replay, "read_ram", None)
        crc.start()
        ram.start()
        self.addCleanup(crc.stop)
        self.addCleanup(ram.stop)

    def test_main_and_controls_share_the_same_inputs_after_loading(self):
        for compare in (False, True):
            game, marks, images = Clock(), [], []
            events = wei.resume(game, every=4, compare=compare, checkpoint=lambda g, r: marks.append(r),
                                preview=lambda g, a, b, text: images.append((g.frame, text)))
            self.assertEqual(game.frame, wei.END)
            self.assertEqual(events, marks)
            self.assertEqual(game.log, expand(wei.read_inputs()))
            self.assertEqual([r["frame"] for r in events if r["branch"] == "main"], sorted(wei.CHECKS))
            self.assertEqual(len(game.trials), 2 if compare else 0)
            if compare:
                self.assertEqual([r["branch"] for r in events if r["frame"] == wei.BLAST],
                                 ["skip1", "skip2", "main"])
                self.assertEqual([i for i, pair in enumerate(zip(*game.trials)) if pair[0] != pair[1]],
                                 list(range(19, 23)) + list(range(81, 85)))
                self.assertEqual(sum(t.startswith("对照") for f, t in images if f == wei.BLAST), 2)
            else:
                self.assertIsNone(game.snapshot)

    def test_restore_on_interrupted_control_trial(self):
        game = Clock()

        def cancel(g, record):
            if record["branch"] != "main":
                raise RuntimeError("cancelled")

        with self.assertRaisesRegex(RuntimeError, "cancelled"):
            wei.resume(game, compare=True, checkpoint=cancel)
        self.assertEqual(game.frame, wei.FORK)

    def test_bad_state_no_step_and_drift(self):
        for key, value in (("region", 2), ("fps", 59), ("frame", 100)):
            game = Clock()
            setattr(game, key, value)
            with self.assertRaises(ValueError):
                wei.resume(game)
            self.assertFalse(game.log)
        game = Clock()
        game.step = lambda *a: None
        with self.assertRaises(RuntimeError):
            wei.resume(game)
        game = Clock()
        game.frame = wei.BLAST
        with patch.object(wei.zh, "crc32", lambda x: 0x56101f8d), self.assertRaisesRegex(RuntimeError, "80687"):
            wei._observe(game, wei.CHECKS[wei.BLAST])

    def test_cold_route_and_options(self):
        with patch.object(wei.mh, "play") as prior:
            game = Clock()
            wei.play(game)
            prior.assert_called_once_with(game, preview=None, every=1)
        with redirect_stderr(io.StringIO()):
            for args in (["--start-at", "83233"], ["--speed", "8"], ["--swap"]):
                with self.assertRaises(SystemExit):
                    wei._args(["roms", *args])
        parsed = wei._args(["roms", "--watch", "--start-at", "80487", "--paused", "--compare-candles"])
        self.assertTrue(parsed.compare_candles)
        self.assertEqual(parsed.start_at, wei.FORK)


if __name__ == "__main__":
    unittest.main()
