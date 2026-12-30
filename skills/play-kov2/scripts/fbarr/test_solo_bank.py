"""Read-only observations of delayed ground slashes at the river bank."""
import unittest

if __package__:
    from .solo_spacing import Spacing
    from .pgm import A, B, C, D, UP
    from .test_live_chain import scene
else:
    from solo_spacing import Spacing
    from pgm import A, B, C, D, UP
    from test_live_chain import scene


class SlowSwing(unittest.TestCase):
    def start(self, gap=49, pose=0x47DD08, edge=True):
        self.s, self.c, self.m, self.p, self.e = scene(13, gap=gap, target=50)
        self.ai = Spacing()
        self.s.update(chapter=2, chapter_signal=2, phase_byte=2, section_signal=3)
        self.e.update(shape=pose)
        self.s["sprites"][1][5] = int(gap > 0)
        self.s["sprites"][1][-1] = pose
        if edge:
            self.s["edge_attacks"], self.s["enemies"] = [self.e], []
        self.p.update(lane_y=212, lives_with_current=1, panel_closed=True)
        self.c[36]["hp"] = 23
        self.m[36]["world_y"] = self.m[28]["world_y"] = 237
        self.m[28]["mode"] = 3

    def act(self, f=1, key=0, *, uses=0, lock=False, guarded=False):
        return self.ai.decide(f, self.s, self.c, self.m, key, uses=uses, role=13, lock=lock, guarded=guarded)

    def test_leave_the_lane_and_release(self):
        for gap in (-80, 46):
            for pose in (0x47DD08, 0x47DFBE):
                for edge in (False, True):
                    self.start(gap, pose, edge)
                    self.assertEqual(self.act()[0], UP)
                    self.m[36]["world_y"] -= 18
                    self.assertEqual(self.act(2)[0], UP)
                    self.m[36]["world_y"] -= 1
                    self.assertIsNone(self.act(3))

    def test_no_stale_or_unrelated_threat(self):
        for reason in ("rear", "slot", "kind", "dead", "air", "far", "past", "pose", "walk", "unknown"):
            with self.subTest(reason=reason):
                self.start()
                self.assertEqual(self.act()[0], UP)
                if reason == "rear":
                    self.s["sprites"][1][5] = 0
                if reason == "slot":
                    self.e["slot"] = 9
                if reason == "kind":
                    self.c[28]["role"] = 53
                if reason == "dead":
                    self.c[28]["hp"] = 0
                if reason == "air":
                    self.m[28]["vertical_offset"] = -2
                if reason == "far":
                    self.m[28]["world_x"] += 250
                if reason == "past":
                    self.m[28]["world_y"] -= 4
                if reason == "pose":
                    self.e["shape"] = 0x47E27E
                if reason == "walk":
                    self.m[28]["mode"] = 2
                if reason == "unknown":
                    self.m[28]["world_x"] = None
                self.assertIsNone(self.act(2))

    def test_preserve_other_controls_and_advice(self):
        for key in (A, B, C, D, A | B):
            self.start()
            self.assertIsNone(self.act(key=key))
        for kw in (dict(guarded=True), dict(lock=True), dict(uses=1)):
            self.start()
            self.assertIsNone(self.act(**kw))
        for changes in (dict(lives_with_current=2), dict(weapon_id_hint="0x0248"),
                        dict(panel_closed=False), dict(lane_y=175)):
            self.start()
            self.p.update(**changes)
            self.assertIsNone(self.act())
        for changes in (dict(chapter=3), dict(phase_byte=5), dict(prompt="choice"),
                        dict(boss={"name": "曹仁"}), dict(second_boss=True)):
            self.start()
            self.s.update(**changes)
            self.assertIsNone(self.act())
