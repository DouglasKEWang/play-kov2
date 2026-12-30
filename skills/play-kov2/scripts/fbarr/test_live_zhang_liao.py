"""Seat, scene and resource guards for the Jiangling ambush."""
import unittest

if __package__:
    from . import live_combo, pgm
    from .test_live_duo import pair
else:
    import live_combo
    import pgm
    from test_live_duo import pair


class ZhangLiaoRelay(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = pair()
        self.s.update(chapter=5, chapter_signal=5, phase_byte=5)
        self.s["boss"].update(name="张辽", slot=1)
        self.c[28].update(role=33, hp=576)
        self.p, self.e = self.s["players"], self.s["enemies"][0]
        self.e.update(center_x=204, lane_y=163, xywh=[168, 70, 72, 90])
        self.p[1].update(center_x=158, gauge_full=1, weapon_id_hint="0x024C")
        self.p[2].update(center_x=105, gauge_full=1, weapon_id_hint="0x0243")
        self.relay = live_combo.Relay()

    def poll(self, f=0, allow=True):
        return self.relay.poll(f, self.s, self.p, self.e, allow, self.c, self.m)

    def test_single_bar_each_and_whiff_stops_retries(self):
        self.assertIsNone(self.poll(allow=False))
        self.assertEqual(self.poll(), (pgm.UP, 0))
        self.assertEqual(self.poll(4), (pgm.DOWN | pgm.B, 0))
        self.p[1]["gauge_full"] = 0
        self.assertIsNone(self.poll(8))
        self.p[1]["gauge_full"] = 1
        self.assertIsNone(self.poll(600))

    def test_require_verified_fight(self):
        for obj, field, other in (
                (self.s, "chapter", 6), (self.s, "phase_byte", 4),
                (self.s["boss"], "slot", 2), (self.e, "slot", 2),
                (self.c[28], "role", 31), (self.c[28], "hp", 0),
                (self.p[1], "character_id", 14), (self.p[2], "character_id", 2),
                (self.p[1], "weapon_id_hint", None), (self.p[2], "weapon_id_hint", "0x025C"),
                (self.p[1], "gauge_full", 0), (self.p[2], "gauge_full", 0)):
            with self.subTest(field=field, value=other):
                old, obj[field] = obj[field], other
                self.assertIsNone(self.poll())
                obj[field] = old
        self.assertEqual(self.poll(), (pgm.UP, 0))

    def test_other_bosses_still_keep_their_reserve(self):
        for name in ("程昱", "许褚", "夏侯渊", "牛金"):
            self.s["boss"]["name"] = name
            self.assertIsNone(self.poll())
            self.assertFalse(live_combo.can_spend(self.p[1], name))


if __name__ == "__main__":
    unittest.main()
