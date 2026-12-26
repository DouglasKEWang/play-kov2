import unittest

if __package__:
    from .item_terrain import RippleWindow
else:
    from item_terrain import RippleWindow


class ThrownItems(unittest.TestCase):
    def setUp(self):
        self.scope = RippleWindow()
        self.combat = {n: {"role": n - 36, "form": n - 36, "hp": 88} for n in range(36, 40)}
        self.motion = {n: {"world_x": 1200 + 80 * (n - 36), "world_y": 195} for n in self.combat}
        self.water = [65, 154, 96, 17, 23, 0, 0x60DCC9]
        self.frame = {"chapter_signal": 2, "phase_byte": 2, "section_signal": 5,
                      "camera": {"x": 1000, "y": 25}, "sprites": []}

    def observe(self, f):
        return self.scope.observe(f, self.frame, self.combat, self.motion)

    def test_each_seat_uses_current_camera_and_its_own_feet(self):
        for slot in range(36, 40):
            row = self.water.copy()
            row[0] += 80 * (slot - 36) + 80
            self.scope = RippleWindow()
            self.frame["camera"]["x"] = 1000
            self.frame["sprites"] = [row, row]
            self.assertEqual(self.observe(1)[slot-35]["terrain"], "unknown")
            self.frame["camera"]["x"] += 15
            row[0] -= 15
            for seat, result in self.observe(2).items():
                self.assertEqual(result["avoid"], ["0x022B", "0x022C"] if seat == slot-35 else [])

    def test_confirm_across_animation_gaps_then_expire(self):
        self.frame["sprites"] = [[145, 154, 96, 17, 23, 0, 0x60DCC9]]
        self.observe(10)
        self.frame["sprites"] = []
        self.observe(11)
        self.frame["sprites"] = [[141, 154, 112, 17, 23, 0, 0x60DC4E]]
        self.assertEqual(self.observe(12)[1]["terrain"], "water_cue")
        self.frame["sprites"] = []
        for f in range(13, 22):
            self.assertEqual(self.observe(f)[1]["terrain"], "water_cue")
        self.assertEqual(self.observe(22)[1]["terrain"], "unknown")

    def test_no_transfer_through_actor_change_or_scene_cut(self):
        self.frame["sprites"] = [[145, 155, 96, 15, 23, 0, 0x60DD33]]
        self.observe(1)
        self.combat[36]["role"] = 13
        self.assertEqual(self.observe(2)[1]["ripple_frames"], 1)
        self.assertEqual(self.observe(4)[1]["ripple_frames"], 1)
        self.frame["section_signal"] = 6
        self.assertEqual(self.observe(5)[1]["ripple_frames"], 1)
        self.frame["transition"] = True
        self.assertEqual(self.observe(6), {})
        self.frame["transition"] = False
        self.assertEqual(self.observe(7)[1]["ripple_frames"], 1)
        self.combat[36]["hp"] = 0
        self.assertNotIn(1, self.observe(8))

    def test_no_implicit_dry_when_missing_or_far_from_feet(self):
        self.frame["sprites"] = [[], [145, 190, 96, 17, 23, 0, 0x60DCC9],
                                 [145, 154, 96, 17, 23, 0, 0x60DCCE]]
        self.observe(1)
        self.assertTrue(all(q["terrain"] == "unknown" for q in self.observe(2).values()))
        del self.frame["sprites"]
        self.assertEqual(self.observe(3), {})
