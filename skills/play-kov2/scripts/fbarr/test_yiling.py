"""Check chapter-five route splits, controller timing and independent trial inputs."""
import contextlib
from hashlib import sha256
import io
from pathlib import Path
import unittest
from unittest.mock import patch

if __package__:
    from . import yiling as y
    from .test_niujin import expand
else:
    import yiling as y
    from test_niujin import expand


class RouteClock:
    region, fps = 0, 60

    def __init__(self, route, begin=y.START):
        self.frame = begin
        self.points = route.checks
        self.visits = {}
        self.arm = None
        self.moves = []

    def step(self, n, p, q):
        self.frame += n
        if not self.arm:
            self.moves.extend([(p, q)] * n)

    def save(self, slot):
        assert slot == 28 and self.arm is None
        count = self.visits.get(self.frame, 0)
        self.visits[self.frame] = count + 1
        self.arm = self.frame, list(y.TRIALS[self.frame].values())[count][2]

    def load(self, slot):
        assert slot == 28 and self.arm
        self.frame, self.arm = self.arm[0], None

    def screen(self):
        if self.frame == y.START:
            return y.xu.CHECKS[y.START].crc
        return (self.arm[1] if self.arm else self.points)[self.frame].crc


class YilingTests(unittest.TestCase):
    def setUp(self):
        for target, key, val in ((y.zh, "crc32", lambda v: v), (y.zh.replay, "read_ram", None)):
            p = patch.object(target, key, val)
            p.start()
            self.addCleanup(p.stop)

    def test_router(self):
        for key, br in y.ROUTES.items():
            with self.subTest(route=key):
                g = RouteClock(br)
                checks = y.resume(g, key, compare=(key == "north"))
                self.assertIsNone(g.arm)
                self.assertEqual(g.frame, br.end)
                self.assertEqual(g.moves, expand(y.read_inputs(key)))
                self.assertEqual([m["frame"] for m in checks if m["branch"] == "main"], sorted(br.checks))
                self.assertEqual(br.guide[-1][0], br.end)
                self.assertEqual(tuple(sorted(br.cues)), br.cues)
                self.assertFalse(any((a | b) & 3 for a, b in g.moves))
                if key == "north":
                    self.assertEqual(g.visits, {y.AXE: 1, y.RETURN: 4})
                else:
                    self.assertFalse(g.visits)
        with self.assertRaises(ValueError):
            y.resume(RouteClock(y.CHU, y.START-1), "north")

    def test_recording(self):
        for key, digest in (
            ("north", "113b7132a0fd32cf7c9d8aa0bf7ae74d89e9dbc9ca4a75b9290835ae33af5a23"),
            ("gourd", "e5db0716294a77ad985dbf72e9ee25e17280a89d7ee2a65a803af3ed00730ca6"),
            ("wagon", "1a96ac83115444bdc684c29c772ee535e413e3bf0d9f1af4afa56bbcedf69f4d"),
        ):
            data = Path(y.__file__).with_name(y.ROUTES[key].filename).read_bytes()
            self.assertEqual(sha256(data.replace(b"\r\n", b"\n")).hexdigest(), digest)
        a, b = y.CHU.checks, y.WAGON.checks
        self.assertEqual(a[100853].fields["votes"], {"A": 2, "B": 0})
        self.assertEqual(b[100865].fields["votes"], {"A": 0, "B": 2})
        self.assertEqual(b[110778].fields["water"], (0, 0))
        self.assertEqual(b[110908].fields["water"], (1, 0))
        self.assertEqual(b[110932].fields["xu"], (0, 1))
        self.assertEqual(a[y.STONE].fields["xu"], (0, 1))
        self.assertEqual(a[y.AXE].fields["xu"], (0, 0))
        self.assertEqual(a[114428].fields["chu"], (1, 0))

    def test_gourd(self):
        span = y.STONE - y.START
        a, b = (expand(y.read_inputs(k)) for k in ("gourd", "north"))
        self.assertEqual(a[:span], b[:span])
        self.assertNotEqual(a[span:span+90], b[span:span+90])
        checks = y.GOURD.checks
        self.assertEqual(checks[115697].fields["armor_drop"], checks[115798].fields["armor"][0])
        self.assertEqual(checks[121808].fields["water"], (0, 0))
        self.assertEqual(checks[121882].fields["ground_lotus"], 2)
        self.assertEqual(checks[121917].fields["panel_sel1"], 2)
        self.assertEqual(checks[121942].fields["xu"], (0, 1))

    def test_finish_and_crouch(self):
        main = expand(y.read_inputs("north"))
        at = y.AXE-y.START
        short = expand(y.TRIALS[y.AXE]["axe"][0])
        self.assertEqual([b for _, b in short], [8]*4 + [68]*4 + [0]*102)
        self.assertEqual([a for a, _ in short], [a for a, _ in main[at:at+110]])
        self.assertFalse(any(a & (64 | 128 | 512) for a, _ in main[113074-y.START:y.RETURN-y.START]))
        trials = {k: expand(v[0]) for k, v in y.TRIALS[y.RETURN].items()}
        for key in ("kong", "zhao", "idle"):
            self.assertEqual(trials[key][:149], expand(y.APPROACH_BODY))
        self.assertEqual(trials["kong"][149:227], [(136, 0)]*78)
        self.assertEqual(trials["zhao"][149:227], [(0, 136)]*78)
        self.assertEqual(trials["idle"][149:], [(0, 0)]*506)
        self.assertFalse(any(b & 512 for _, b in trials["auto"]))
        for origin, trial_set in y.TRIALS.items():
            for key, (moves, _, checks) in trial_set.items():
                self.assertEqual(origin + len(expand(moves)), max(checks))
                if origin == y.RETURN:
                    self.assertEqual(checks[max(checks)].fields["ground_chu"], int(key != "idle"))

    def test_north_first_super_is_menglong(self):
        buttons = [p2 for p1, p2 in expand(y.read_inputs("north"))]
        self.assertEqual(buttons[105489-y.START:105497-y.START], [8]*4 + [68]*4)
        self.assertEqual(buttons[105524-y.START:105555-y.START], [8]*23 + [16]*4 + [160]*4)
        self.assertFalse(any(key & 128 for key in buttons[105555-y.START:113102-y.START]))

    def test_cli(self):
        self.assertEqual(y._args(["roms", "--compare"]).route, "north")
        for bad in (["--route", "wagon", "--compare"], ["--route", "wagon", "--start-at", "110933"],
                    ["--route", "other"], ["--paused"]):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                y._args(["roms", *bad])


if __name__ == "__main__":
    unittest.main()
