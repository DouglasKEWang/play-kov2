"""Synthetic, single credit. No emulator or game data needed."""
import unittest

if __package__:
    from .live_solo import Pilot
    from .pgm import A, B, C, UP, DOWN, LEFT, RIGHT
    from .test_live_chain import scene, foot
else:
    from live_solo import Pilot
    from pgm import A, B, C, UP, DOWN, LEFT, RIGHT
    from test_live_chain import scene, foot


class LandingSweep(unittest.TestCase):
    def landing(self, left=False):
        self.ai = Pilot(mode="N")
        self.s, self.c, self.m, self.p, self.e = scene(13, target=53, gap=38)
        self.p.update(lives_with_current=1, panel_closed=True, gauge_full=3)
        self.s.update(chapter=2, chapter_signal=2, phase_byte=0)
        self.e.update(shape=0x4A0635)
        self.s["sprites"][0][5] = int(left)
        self.s["sprites"][1][-1] = self.e["shape"]
        self.m[28]["mode"] = 3
        for i, gap, mode in ((2, -94, 3), (3, 29, 2)):
            self.s["enemies"].append(dict(self.e, slot=i, sprite_index=i))
            sprite = list(self.s["sprites"][1])
            sprite[5] = int(gap > 0)
            self.s["sprites"].append(sprite)
            self.c[27+i] = dict(self.c[28])
            self.m[27+i] = foot(170+gap, mode=mode)
        self.m[36]["vertical_offset"] = -8
        self.ai.guard_keys = {}
        self.ai.tactics.jump._flight[1] = object()
        self.assertIsNone(self.act(0, busy=True))
        self.ai.tactics.jump._flight.clear()
        self.m[36]["vertical_offset"] = 0
        self.ai.guard_keys[1] = DOWN

    def act(self, f, busy=False):
        return self.ai._landing_sweep(f, self.s, self.c, self.m, busy=busy)

    def test_use_a_single_meter_input_and_stop(self):
        for left in (False, True):
            self.landing(left)
            side = LEFT if left else RIGHT
            self.assertEqual([self.act(f)[0] for f in range(1, 8)],
                             [DOWN]*3 + [side | DOWN]*3 + [side | B])
            self.assertIsNone(self.act(8))

    def test_abort_before_committing_the_meter(self):
        for why in ("timing", "charge", "hurt", "weapon", "actor", "direction", "target",
                    "life", "stunned", "height", "distance", "lane", "turn", "missing",
                    "one_side", "boss", "busy", "guard", "panel", "crowd"):
            with self.subTest(why=why):
                self.landing()
                for f in range(1, 7):
                    self.assertIsNotNone(self.act(f))
                edits = {"charge": (self.p, "gauge_full", 2), "hurt": (self.c[36], "hp", 71),
                         "weapon": (self.p, "weapon_id_hint", "0x0243"), "actor": (self.c[36], "form", 5),
                         "direction": (self.s["sprites"][0], 5, 1), "target": (self.c[28], "hp", 0),
                         "life": (self.p, "lives_with_current", 2), "stunned": (self.m[36], "mode", 8),
                         "height": (self.m[29], "vertical_offset", -4), "distance": (self.m[28], "world_x", 310),
                         "lane": (self.m[28], "world_y", 192), "turn": (self.s["sprites"][2], 5, 1),
                         "missing": (self.e, "shape", 0), "one_side": (self.m[29], "world_x", 195),
                         "boss": (self.s, "boss", {"name": "曹仁"}), "guard": (self.ai.guard_keys, 1, RIGHT | C),
                         "panel": (self.p, "panel_closed", False), "crowd": (self.c[30], "hp", 0)}
                if why in edits:
                    target, k, v = edits[why]
                    target[k] = v
                self.assertIsNone(self.act(8 if why == "timing" else 7, busy=why == "busy"))
                self.assertIsNone(self.act(9))

    def test_replacement_in_same_lane_does_not_confirm_old_target(self):
        self.landing()
        for f in range(1, 7):
            self.act(f)
        self.e["slot"] = 8
        self.m[35], self.c[35] = self.m.pop(28), self.c.pop(28)
        self.assertIsNone(self.act(7))

    def test_no_landing_or_insufficient_reserve(self):
        self.landing()
        self.p["gauge_full"] = 1
        self.assertIsNone(self.act(1))
        self.p["gauge_full"] = 3
        self.assertIsNone(self.act(2))


if __name__ == "__main__":
    unittest.main()
