"""离线练习测试。只用合成内存和模拟接口，不读取游戏文件。"""
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from zlib import crc32

if __package__:
    from . import practice as p
else:
    import practice as p


# Each P2 command would be an error if passed to FakeGame.step().
ROUTE = SimpleNamespace(TITLE=((1300, "", "coin"),), ROSTER=((600, "b+d", "a"),),
                        JOIN=((334, "", "start"),), TO_BATTLE=((1921, "a", "a"),))


class FakeGame:
    """One short generated trace. Deliberately give each branch different scores."""
    region, fps = 0, 60

    def __init__(self):
        self.frame = self.arm = 0
        self.slots, self.moves, self.loads = {}, [], []

    def step(self, count, p1=0):
        self.moves.append((count, p1))
        self.frame += count
        if self.frame == 4567:  # 4531 + three 4-frame taps + two gaps of 10 + delay 3 + 1
            self.arm = {"": 0, "a": 1, "down": 2}[p1]

    def save(self, slot):
        self.slots[slot] = self.frame, self.arm

    def load(self, slot):
        self.frame, self.arm = self.slots[slot]
        self.loads.append((slot, self.frame))

    def screen(self):
        return f"{self.frame}/{self.arm}".encode()

    def ram(self):
        data = bytearray(0x20000)
        for f, pos in ((2294, 0x139F1), (2346, 0x139EF), (2406, 0x139ED)):
            if self.frame >= f:
                data[pos] = 255
        data[0] = self.arm + 2 if 4570 <= self.frame < 4575 else 0
        data[0x13DD6] = 1
        data[0x13DDE:0x13DE2] = (123456 + self.arm).to_bytes(4, "big")
        return bytes(data)


def labels(data):
    return [{"value": data[0]}, {"value": 2}] if data[0] else []


def example():
    def result(i):
        trace = bytes(38) + bytes([2 + i]) * 5 + bytes(137)
        return p.Check(i + 2, 4570, 123456 + i, crc32(f"4572/{i}".encode()),
                       crc32(f"4711/{i}".encode()), crc32(trace))
    return p.Drill("张飞", 1, 3, 10, 3, "236A", crc32(b"4395/0"), crc32(b"4531/0"),
                   result(0), result(1), result(2))


class DataTest(unittest.TestCase):
    def test_all_inputs_match_recorded_masks(self):
        masks = {"": 0, "a": 64, "up+a": 68, "right+a": 96,
                 "down": 8, "down+right": 40}
        digest = sha256()
        self.assertEqual(len({d.name for d in p.DRILLS}), 18)
        self.assertEqual(sorted(d.character for d in p.DRILLS), list(range(18)))
        for d in p.DRILLS:
            window = d.taps * 4 + d.gap * (d.taps - 1) + 148
            for branch in ("release", "plain", "special"):
                inputs = p.frames(d, branch)
                self.assertEqual(len(inputs), window)
                self.assertTrue(4531 < d.reference(branch).first <= 4531 + window - 2)
                digest.update(bytes(masks[k] for k in inputs))
        # Independent digest of all 54 recorded per-frame streams in cursor order.
        self.assertEqual(digest.hexdigest(),
                         "40a6e58fd4df19c54bef72c7c705af892738185e594ed0b89cb588589e2cf00c")

    def test_pulse_and_follow_up(self):
        by_name = {d.name: d for d in p.DRILLS}
        for name, gap, delay in (("孔明", 19, 10), ("血赵云", 10, 36)):
            d = by_name[name]
            prefix = (("a",) * 4 + ("",) * gap) * 3 + ("a",) * 4 + ("",) * delay
            move = ("down",) * 3 + ("down+right",) * 3 + ("right+a",) * 4
            for branch, tail in (("release", ()), ("plain", ("a",) * 4), ("special", move)):
                self.assertEqual(p.frames(d, branch), prefix + tail + ("",) * (148-delay-len(tail)))
        for name in ("赵云", "锦马超"):
            keys = p.frames(by_name[name], "special")
            pos = keys.index("right+a")
            self.assertEqual(keys[pos:pos+40],
                             ("right+a",) * 4 + ("",) * 4 + (("a",) * 4 + ("",) * 4) * 4)

    def test_results_and_tie(self):
        self.assertTrue(all(d.special.peak > d.release.peak for d in p.DRILLS))
        ties = [d.name for d in p.DRILLS if d.special.peak <= d.reference("plain").peak]
        self.assertEqual(ties, ["孙权"])
        s = next(d for d in p.DRILLS if d.name == "孙权")
        self.assertEqual((s.release.peak, s.plain.peak, s.special.peak), (3, 4, 4))
        self.assertEqual((s.plain.score, s.special.score), (5400, 59600))

    def test_roster_is_not_character_id(self):
        for i in range(18):
            g = FakeGame()
            g.slots[0] = (2234, 0)
            p.select_hero(g, i, ROUTE.TO_BATTLE)
            self.assertEqual(g.frame, 4395)
            d = i % 9 - 4
            path = [(4, "up"), (8, 0)] * (i // 9) + [(4, "left" if d < 0 else "right"), (8, 0)]*abs(d)
            self.assertEqual(g.moves[-2-len(path):-2], path)
            self.assertEqual(g.moves.count((3, "b+c+d")), 18)
            self.assertEqual(g.moves[-2:], [(68 - 6 * len(path), 0), (1921, "a")])

    def test_preview_and_argument_checks(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            self.assertEqual(p.main(["--list", "--hero", "孔明"]), 0)
        self.assertIn("5 HIT 5400", stdout.getvalue())
        self.assertNotIn("血赵云", stdout.getvalue())
        for args in ([], ["--hero", "孔明"], ["--list", "--hero", "其他"],
                     ["--all", "--hero", "孔明"]):
            with self.assertRaises(SystemExit) as error, redirect_stderr(io.StringIO()):
                p.main(args)
            self.assertEqual(error.exception.code, 2)


class SessionTest(unittest.TestCase):
    def play(self, g, drill, **options):
        with patch.object(p, "DRILLS", (drill,)), redirect_stdout(io.StringIO()):
            return p.run(g, [drill], ROUTE, labels, **options)

    def test_three_restores_and_all_frames(self):
        g, viewer = FakeGame(), Mock()
        self.assertEqual(self.play(g, example(), viewer=viewer), 3)
        self.assertEqual(g.loads, [(0, 2234)] + [(1, 4531)] * 3)
        self.assertEqual(g.moves[:3], [(1300, ""), (600, "b+d"), (334, "")])
        self.assertEqual(viewer.preview.call_count, 3 * 180)
        self.assertTrue(all(c.args[2] == 0 for c in viewer.preview.call_args_list))
        self.assertEqual(g.frame, 4711)

    def test_watch_closes_and_no_compare_still_checks(self):
        viewer, context = Mock(), Mock()
        game = FakeGame()
        context.__enter__ = Mock(return_value=game)
        context.__exit__ = Mock(return_value=False)
        modules = {"duo": ROUTE, "pgm": SimpleNamespace(PGM=Mock(return_value=context)),
                   "kov2_state": SimpleNamespace(read_hit_labels=labels),
                   "spectate": SimpleNamespace(Spectator=Mock(return_value=viewer),
                                               SpectatorClosed=EOFError, TclError=RuntimeError)}
        with patch.dict(sys.modules, modules), patch.object(p, "__package__", ""), \
                patch.object(p, "DRILLS", (example(),)), redirect_stdout(io.StringIO()):
            rc = p.main(["demo", "--all", "--no-compare", "--watch"])
        self.assertEqual(rc, 0)
        self.assertEqual(game.loads, [(0, 2234), (1, 4531)])
        self.assertEqual(viewer.preview.call_count, 180)
        viewer.finish.assert_called_once()
        viewer.close.assert_called_once()
        context.__exit__.assert_called_once()

    def test_drift_and_bad_measurements_are_rejected(self):
        d = example()
        for field in p.Check._fields:
            corrupt = d.special._replace(**{field: getattr(d.special, field) + 1})
            with self.assertRaisesRegex(RuntimeError, field):
                self.play(FakeGame(), d._replace(special=corrupt), compare=False)
        for field in ("character", "entry", "ready"):
            with self.assertRaises(RuntimeError):
                self.play(FakeGame(), d._replace(**{field: 0}))
        for attr, bad_value in (("frame", 1), ("fps", 50), ("region", 1)):
            game = FakeGame()
            setattr(game, attr, bad_value)
            with self.assertRaises(ValueError):
                self.play(game, d)
            self.assertFalse(game.moves)


if __name__ == "__main__":
    unittest.main()
