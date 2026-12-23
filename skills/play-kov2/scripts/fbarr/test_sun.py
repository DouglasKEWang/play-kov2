"""Sun Quan control isolation, HUD evidence and negative comparisons."""
from hashlib import sha256
import unittest

if __package__:
    from . import sun
    from .test_wei import expand
else:
    import sun
    from test_wei import expand


class Sun(unittest.TestCase):
    def test_starts_after_ice(self):
        self.assertEqual(sun.START, sun.ice.END)
        self.assertEqual(sun.CHANGE, max(sun.CHECKS))
        self.assertEqual(len(expand(sun.read_inputs())), sun.CHANGE-sun.START)
        data = sun.LOG.read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(sha256(data).hexdigest(),
                         "71a437e795fc0ed80c5dc487598c4240e43aa7b7d012c5100fa6e103c5c91050")

    def inputs(self, name):
        return expand(sun.CASES[name][0])

    def final(self, name):
        return sun.CASES[name][2][sun.END].fields

    def test_fixed_seats_and_time(self):
        self.assertEqual(len(sun.CASES), 13)
        cast = sun.ZHUQUE-sun.CHANGE
        for rows, _, checks in sun.CASES.values():
            self.assertTrue(all(n > 0 for n, _, _ in rows))
            self.assertEqual(max(checks), sun.END)
            p1, p2 = zip(*expand(rows))
            self.assertEqual(len(p1), sun.END-sun.CHANGE)
            self.assertEqual(list(p2[cast-8:cast+110]), [8]*4 + [132]*4 + [0]*110)
            self.assertEqual(p1[cast+110:], p2[cast+110:])
            self.assertEqual(checks[116761].fields["boss"], 1408)

    def test_delayed_setup_preserves_zhao(self):
        old, new = self.inputs("fire_early"), self.inputs("fire_late")
        self.assertEqual([t+sun.CHANGE for t, (a, b) in enumerate(zip(old, new)) if a != b],
                         list(range(117002, 117010)))
        self.assertEqual([r[1] for r in old], [r[1] for r in new])
        self.assertEqual(self.final("fire_early")["score"], sun.BASE)
        self.assertEqual(self.final("fire_late")["score"][1]-sun.BASE[1], 61200)

    def test_only_insert_four_taps(self):
        for name, walk, gain in (("ice", 46, 91), ("red", 56, 97)):
            base = name+"_idle"
            a, b = self.inputs(name), self.inputs(base)
            when = [i+sun.CHANGE for i, pair in enumerate(zip(a, b)) if pair[0] != pair[1]]
            self.assertEqual(when, [sun.ZHUQUE+walk+n+j for n in (0, 15, 29, 42) for j in range(4)])
            self.assertEqual(self.final(base)["boss"] - self.final(name)["boss"], gain)
            self.assertEqual(self.final(name)["hp"], sun.HP)
            self.assertEqual(self.final(base)["score"][1], self.final(name)["score"][1])
        self.assertEqual(self.final("red_early")["hp"], (28, 51))

    def test_same_attack_frame_and_safer_exit(self):
        i = 117065 - sun.CHANGE
        a, b = self.inputs("guard_wait"), self.inputs("guard")
        self.assertEqual(a[:i], b[:i])
        self.assertEqual(a[i+12:], b[i+12:])
        self.assertEqual(a[i:i+12], [(0, 0)]*8 + [(64, 0)]*4)
        self.assertEqual(b[i:i+12], [(8, 0)]*4 + [(24, 0)]*4 + [(80, 0)]*4)
        self.assertEqual(self.final("guard_wait")["boss"] - self.final("guard")["boss"], 128)
        self.assertEqual(self.inputs("fire_s")[:i+272], b[:i+272])
        self.assertEqual(self.final("fire_s")["hp"], (60, 47))
        self.assertEqual(self.final("guard")["hp"], sun.HP)
        self.assertEqual(self.final("fire_s")["score"], self.final("guard")["score"])
        self.assertEqual(self.final("fire_s")["boss"], self.final("guard")["boss"])

    def test_cli_default_fork(self):
        args = sun._args(["rom", "--compare", "--watch", "--speed", "0.5"])
        self.assertEqual((args.start_at, args.speed, args.compare), (sun.CHANGE, .5, True))


if __name__ == "__main__":
    unittest.main()
