"""Recorded inputs and two independent counterfactuals. Does not need ROMs."""
import unittest
from hashlib import sha256
from unittest.mock import patch

if __package__:
    from . import xuhuang as x
    from .test_niujin import expand
else:
    import xuhuang as x
    from test_niujin import expand


class Clock:
    region, fps = 0, 60

    def __init__(self):
        self.frame = x.START
        self.origin = None
        self.trials = {}
        self.moves = []
        self.arm = None

    def save(self, slot):
        assert self.frame in (x.FORK, x.DURING) and slot == 28 and self.origin is None
        self.origin = self.frame
        checks = x.TRIALS if self.frame == x.FORK else x.EXTRA
        self.arm = next(key for key in checks if key not in self.trials)
        self.trials[self.arm] = []

    def load(self, slot):
        assert slot == 28 and self.origin is not None
        self.frame = self.origin
        self.origin = self.arm = None

    def screen(self):
        if self.frame == x.START:
            return x.nj.CHECKS[self.frame].crc
        if self.arm:
            checks = x.TRIALS if self.origin == x.FORK else x.EXTRA
            return checks[self.arm][-1][self.frame].crc
        return x.CHECKS[self.frame].crc

    def step(self, n, a, b):
        self.frame += n
        (self.moves if self.arm is None else self.trials[self.arm]).extend([(a, b)] * n)


class XuHuangTests(unittest.TestCase):
    def setUp(self):
        for target, key, value in ((x.zh, "crc32", lambda v: v), (x.zh.replay, "read_ram", None)):
            p = patch.object(target, key, value)
            p.start()
            self.addCleanup(p.stop)

    def test_input_and_arrival(self):
        self.assertEqual(sha256(x.LOG.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
                         "3f3dd1e4237ca8073138c53c260ffd440aa2ff306dbd168cc6694da391635dbb")
        self.assertEqual(len(x.read_inputs()), 720)
        full = expand(x.read_inputs())
        self.assertEqual(len(full), x.END-x.START)
        self.assertFalse(any((a | b) & 3 for a, b in full))
        self.assertEqual(full[x.STRIKE-x.START], (64, 0))
        self.assertEqual(full[x.BIRD-x.START], (0, 8))
        self.assertEqual(x.BIRD-x.STRIKE, 29)
        for tap, bird, _, _ in x.TRIALS.values():
            arm = expand(x._variant(x.read_inputs(), tap, bird))
            changed = [x.FORK+i for i, row in enumerate(arm) if row != full[x.FORK-x.START+i]]
            expected = ([] if tap else list(range(x.STRIKE, x.STRIKE+4)))
            self.assertEqual(changed, expected + ([] if bird else list(range(x.BIRD, x.BIRD+8))))
        with self.assertRaises(ValueError):
            x._variant([], False, True)
        self.assertEqual(x.TRIALS["no_a"][-1][x.STOP].fields["boss"], 999)
        self.assertEqual(x.CHECKS[x.STOP].fields["boss"], 862)

    def test_same_second_seat_and_delayed_damage(self):
        arms = {key: expand(x._during(v[0])) for key, v in x.EXTRA.items()}
        for name, rows in arms.items():
            self.assertEqual(len(rows), x.SETTLED-x.DURING)
            self.assertEqual(rows[x.EVADE-x.DURING:], [(4, 4)] * (x.SETTLED-x.EVADE))
            self.assertEqual([b for _, b in rows], [b for _, b in arms["idle"]])
            self.assertEqual(x.EXTRA[name][-1][x.SETTLED].fields["hp"], (35, 60))
        for name, control, start, diff in (("fire", "move", 95735, 44), ("tap", "walk", 95746, 19)):
            self.assertEqual([x.DURING+i for i, (a, b) in enumerate(zip(arms[name], arms[control])) if a != b],
                             list(range(start, start+4)))
            self.assertEqual([arms[name][j][0] ^ arms[control][j][0] for j in range(start-x.DURING, start-x.DURING+4)],
                             [64]*4)
            a, b = (x.EXTRA[key][-1] for key in (name, control))
            self.assertEqual(a[95810].fields["boss"], b[95810].fields["boss"])
            self.assertEqual(b[x.SETTLED].fields["boss"]-a[x.SETTLED].fields["boss"], diff)
        inside = x.EXTRA["inside"][-1]
        self.assertEqual(inside[95735].fields["score"][0]-x.OPENING[0], 3900)
        self.assertEqual(inside[95739].fields["score"][1]-inside[95735].fields["score"][1], 61200)
        self.assertEqual(inside[95753].fields["score"][0]-inside[95739].fields["score"][0], 3900)
        self.assertEqual(x.FAN[0]-x.NORMAL[0], 22800)
        self.assertEqual(x.FAN[1], x.NORMAL[1])
        self.assertEqual(x.EXTRA["fire"][-1][95810].fields["hits"], (8,))
        with self.assertRaises(ValueError):
            x._during([(1000, 64)])

    def test_route_and_inventory(self):
        points = x.CHECKS
        self.assertEqual(points[91469].fields["niu"], (1, 0))
        self.assertEqual(points[95034].fields["gauge"], (1, 1))
        self.assertEqual(points[98685].fields["selected1"], "0x021F")
        self.assertEqual(points[99495].fields["boss"], 0)
        self.assertEqual(points[99495].fields["xu"], (0, 0))
        self.assertEqual(points[100118].fields["ground_xu"], 1)
        self.assertEqual(points[100165].fields["ground_xu"], 0)
        self.assertEqual([points[f].fields["ready_xu"] for f in (100165, 100222, 100244, x.END)],
                         [False, False, True, False])
        self.assertEqual(points[x.END].fields["xu"], (0, 1))
        self.assertEqual(points[x.END].fields["niu"], (1, 0))
        self.assertEqual(points[x.END].fields["hp"], (59, 60))
        self.assertEqual(x.CUES[-1][0], x.GUIDE[-1][0])
        self.assertEqual(x.CUES[-1][0], x.END)

    def test_replay_and_isolation(self):
        for compare in (True, False):
            g, seen, previews = Clock(), [], []
            with patch.object(x.nj, "through") as boot:
                out = x.play(g, compare=compare, every=4, checkpoint=lambda host, row: seen.append(row),
                             preview=lambda host, a, b, label: previews.append(host.frame))
                boot.assert_called_once()
                self.assertEqual(boot.call_args.args, (g, x.START))
            self.assertEqual(out, seen)
            self.assertEqual(g.frame, x.END)
            self.assertEqual(g.moves, expand(x.read_inputs()))
            self.assertEqual([r["frame"] for r in out if r["branch"] == "main"], list(x.CHECKS))
            self.assertEqual(len(out), 93 if compare else 61)
            self.assertTrue(set(x.CHECKS) <= set(previews))
            if not compare:
                self.assertFalse(g.trials)
                continue
            for name, (tap, bird, _, checks) in x.TRIALS.items():
                self.assertEqual(g.trials[name], expand(x._variant(x.read_inputs(), tap, bird)))
                self.assertEqual([r["frame"] for r in out if r["branch"] == name], list(checks))
            for name, (moves, _, checks) in x.EXTRA.items():
                self.assertEqual(g.trials[name], expand(x._during(moves)))
                self.assertEqual([r["frame"] for r in out if r["branch"] == name], list(checks))

    def test_rewind_on_failure(self):
        def stop(host, row):
            if row["branch"] == "inside":
                raise RuntimeError("stop")

        g = Clock()
        with self.assertRaisesRegex(RuntimeError, "stop"):
            x.resume(g, compare=True, checkpoint=stop)
        self.assertEqual(g.frame, x.DURING)
        self.assertIsNone(g.origin)
        with self.assertRaises(ValueError):
            x.resume(g)
        with self.assertRaises(ValueError):
            x.nj.through(g, x.START+1)


if __name__ == "__main__":
    unittest.main()
