"""Keep the launch tap separate from the hits during the phoenix."""
import unittest

if __package__:
    from . import phoenix as ph
    from .test_wei import expand
else:
    import phoenix as ph
    from test_wei import expand


def pads(name):
    return expand(ph.CASES[name][0])


def result(name):
    return ph.CASES[name][2][ph.END].fields


def difference(a, b):
    return [(i + ph.CHANGE, x, y) for i, (x, y) in enumerate(zip(pads(a), pads(b))) if x != y]


def peak(name):
    return max(max(c.fields["hits"] or (0,)) for c in ph.CASES[name][2].values())


class PhoenixTest(unittest.TestCase):
    def test_all_trials_reach_the_same_clock(self):
        self.assertEqual((ph.START, ph.CHANGE, ph.END), (ph.sun.ice.END, 116174, 117547))
        self.assertEqual(len(ph.CASES), 23)
        self.assertEqual(sum(len(m) for _, _, m in ph.CASES.values()), 55)
        for name, (rows, label, marks) in ph.CASES.items():
            with self.subTest(name=name):
                self.assertTrue(label and all(n > 0 for n, _, _ in rows))
                self.assertEqual(len(pads(name)), ph.END - ph.CHANGE)
                self.assertEqual(max(marks), ph.END)
                self.assertGreater(min(marks), ph.CHANGE)
        self.assertEqual(pads("Stock"), expand(ph.sun.CASES["ice"][0]))

    def test_only_remove_the_launch_attack(self):
        for name, left in (("NoTap", 16), ("NoLeftTap", 0)):
            diff = difference("Plus", name)
            self.assertEqual([f for f, _, _ in diff], list(range(117002, 117006)))
            self.assertTrue(all(a == 80 and b == left and p == q for _, (a, p), (b, q) in diff))
            self.assertEqual((peak(name), result(name)["boss"]), (5, 1256))
            self.assertEqual(result(name)["hp"], (60, 71))
            self.assertEqual(sum(result("Plus")["score"]) - sum(result(name)["score"]), 306000)
        self.assertEqual((peak("Plus"), result("Plus")["boss"]), (14, 945))
        self.assertEqual(ph.CASES["Plus"][2][117134].fields["hits"], (5, 7))

    def test_only_the_second_seat_pursues(self):
        for before, after, damage in (("Cast", "CastPlus", 32), ("Stock", "Plus", 38),
                                      ("Red", "RedPlus", 27), ("Fire", "FirePlus", 20)):
            diff = difference(before, after)
            self.assertEqual([f for f, _, _ in diff], list(range(117134, 117142)))
            self.assertEqual([q for _, _, (_, q) in diff], [8] * 4 + [68] * 4)
            self.assertTrue(all(a == b and p == 0 for _, (a, p), (b, _) in diff))
            self.assertEqual(result(before)["boss"] - result(after)["boss"], damage)
        self.assertEqual(sum(result("Plus")["score"]) - sum(result("Stock")["score"]), 168600)
        self.assertEqual(result("FirePlus")["hp"], (47, 71))

    def test_escape_matters_even_on_fourteen(self):
        for offset, name in enumerate(("First", "Plus", "At135", "At136", "At137", "Six")):
            self.assertEqual(difference("Stock", name)[0][0], 117133 + offset)
            self.assertEqual((peak(name), result(name)["boss"]), (14, 945))
            self.assertEqual(result(name)["hp"], (60, 71) if offset < 4 else (45, 54))
        self.assertEqual(result("Early"), result("Stock"))
        self.assertEqual(result("Solo")["boss"], 1408)
        self.assertEqual(result("NoArray")["boss"], 1392)


if __name__ == "__main__":
    unittest.main()
