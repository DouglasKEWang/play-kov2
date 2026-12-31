"""Zhou Tai's food can scroll off the left edge before the spear gets there."""
import unittest

if __package__:
    from .live_sword_gate import SwordGate
    from .pgm import A, LEFT, RIGHT
    from .test_live_sword_gate import arrival
    from .test_live_tactics import pack
else:
    from live_sword_gate import SwordGate
    from pgm import A, LEFT, RIGHT
    from test_live_sword_gate import arrival
    from test_live_tactics import pack


class RewardTests(unittest.TestCase):
    def setUp(self):
        self.gate = SwordGate()
        self.gate.high = self.gate.regroup = True
        self.s, self.c, self.m = arrival()
        self.s.update(boss=None, camera=dict(x=1305, y=33))
        self.c[28]["hp"] = 0
        self.c[36]["hp"], self.c[37]["hp"] = 74, 61
        self.m[36].update(world_x=1532, world_y=191)
        self.m[37].update(world_x=1450, world_y=221)
        self.food = dict(kind="food", center_x=49, lane_y=188, observed_heal_pixels=24)
        self.tiger = dict(kind="inventory", item_id="0x0213", center_x=131, lane_y=188)
        self.s["drops"] = [self.tiger]

    def poll(self, f):
        return self.gate.poll(f, self.s, self.c, self.m)

    def test_first_item_stops_camera_and_health_confirms_handoff(self):
        self.assertEqual(self.poll(10)[0], (0, 0))
        self.s["drops"].append(self.food)
        self.assertEqual(self.poll(31)[0], (0, LEFT))
        self.m[37]["world_x"] = 1354
        self.assertEqual(self.poll(90)[0], (0, A))
        self.s["players"][2]["hp_pixels"] = 85
        self.assertEqual(self.poll(91)[0], (0, A))
        self.c[37]["hp"] = 85
        self.assertEqual(self.poll(92)[0], (0, RIGHT))
        pack(self.s["players"][2], ("0x0213", 1))
        self.assertIsNone(self.poll(93))

    def test_delayed_food_is_not_reported_as_a_heal(self):
        self.assertEqual(self.poll(10)[0], (0, 0))
        self.assertEqual(self.poll(240)[0], (0, 0))
        keys, label = self.poll(241)
        self.assertEqual(keys, (0, LEFT))
        self.assertNotIn("回血确认", label)
        self.assertIsNone(self.poll(371))

    def test_no_early_hold_while_rewards_are_absent_or_party_is_busy(self):
        self.s["drops"] = []
        self.assertIsNone(self.poll(1))
        self.s["drops"] = [self.food]
        self.s["players"][2]["open_panel"] = "items"
        self.assertIsNone(self.poll(2))
        self.s["players"][2]["open_panel"] = None
        self.m[36]["mode"] = 8
        self.assertIsNone(self.poll(3))
        self.m[36]["mode"] = 2
        self.c[36]["hp"] = 31
        self.assertIsNone(self.poll(4))
        self.assertIsNone(self.gate.pickup)
