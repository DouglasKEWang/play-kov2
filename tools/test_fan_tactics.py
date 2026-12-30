import unittest

import fit_fan_tactics as fan


class FanModelTests(unittest.TestCase):
    def test_reproducible_asset_and_pose_inputs(self):
        data = fan.samples()
        self.assertEqual(len(data), len({tuple(pose.items()) for pose, _, _ in data}))
        policy = fan.model(data)
        self.assertEqual(fan.encode(policy), fan.OUTPUT.read_bytes())
        self.assertEqual(fan.correct(policy["tree"], data), len(data))
        self.assertEqual(fan.fit([(p, a, "?") for p, a, _ in reversed(data)]), policy["tree"])

    def test_rebuild_separately_to_measure_transfer(self):
        data = fan.samples()
        for group, expected in (("A", (23, 159)), ("B", (31, 230))):
            tree = fan.fit([r for r in data if r[2] != group])
            held_out = [r for r in data if r[2] == group]
            self.assertEqual((fan.correct(tree, held_out), len(held_out)), expected)
