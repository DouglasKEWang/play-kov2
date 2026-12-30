"""Grounded Xu Chu in northern Yiling. Two confirmed seats, no other branch."""
import unittest

if __package__:
    from . import live_yiling, pgm
    from .test_live_duo import pair
else:
    import live_yiling
    import pgm
    from test_live_duo import pair


class YilingHammer(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = pair()
        self.s.update(chapter=5, chapter_signal=5, phase_byte=7, prompt=None, pause_combat=False)
        self.c[28].update(role=31, hp=1056)
        for slot, x in ((28, 220), (36, 120), (37, 160)):
            self.m[slot].update(world_x=x, world_y=180, mode=2, vertical_offset=0)
        self.p = self.s["players"]
        for i, code in ((1, "0x024C"), (2, "0x0243")):
            self.p[i].update(weapon_id_hint=code, gauge_full=1, panel_closed=True)
        self.ai = live_yiling.Hammer()

    def poll(self, f=0, busy=False):
        return self.ai.poll(f, self.s, self.c, self.m, (0, 0), busy)

    def test_avoid_ground_slam_then_confirm_pair(self):
        self.assertEqual([k for k, why in self.poll().values()], [pgm.UP, pgm.UP])
        self.c[28]["hp"] = 980
        moves = self.poll(1)
        self.assertEqual(moves[1][0], pgm.LEFT)
        self.assertEqual(moves[2][0], pgm.LEFT)
        for f in range(2, 5):
            self.poll(f)
        self.c[37]["hp"] -= 4
        result = self.poll(5)
        self.assertEqual(result[1][0], pgm.RIGHT | pgm.B)
        self.assertNotIn(2, result)
        self.assertEqual(self.poll(6, busy=True), {})
        self.assertFalse(self.ai.commands)

    def test_smoke_only_when_left_slot_verified(self):
        self.c[28]["hp"] = 620
        self.p[1].update(hud_item_id="0x022C", hud_item_count=2, selected_slot=1,
                         inventory_slot_count=3, item_candidates=[dict(slot=1, id="0x022C", count=2)])
        self.assertEqual(self.poll()[1][0], pgm.D)
        self.p[1]["hud_item_count"] = 1
        self.assertNotEqual(self.poll(20)[1][0], pgm.D)

    def test_respect_teammate_jump_and_do_not_attack_across_lanes(self):
        self.c[28]["hp"] = 620
        self.m[28].update(mode=3, world_y=222)
        result = self.ai.poll(5, self.s, self.c, self.m, (pgm.DOWN, pgm.A), reserved={1})
        self.assertNotIn(1, result)
        self.assertEqual(result[2][0], 0)
        self.m[28]["world_y"] = 180
        self.p[2]["gauge_full"] = 0
        self.assertEqual(self.poll(6)[2][0], pgm.UP)

    def test_wrong_phase_or_target(self):
        for obj, key, value in ((self.s, "phase_byte", 4), (self.s, "chapter", 6),
                                (self.c[28], "role", 39), (self.c[28], "hp", 0),
                                (self.m[28], "mode", 1), (self.s, "prompt", "dialogue")):
            with self.subTest(field=key):
                old, obj[key] = obj[key], value
                self.assertEqual(self.poll(), {})
                obj[key] = old
        self.p[2]["weapon_id_hint"] = "0x025C"
        self.assertEqual(set(self.poll()), {1})


if __name__ == "__main__":
    unittest.main()
