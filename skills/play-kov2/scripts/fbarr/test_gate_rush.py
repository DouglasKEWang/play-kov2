"""The solo survivor may use a spare bar at Zhou Tai's grounded entry."""
import unittest

if __package__:
    from .live_zhoutai import GateSpear, contact
    from .pgm import B, LEFT, RIGHT, UP
    from .test_live_tactics import body
    from .test_live_zhoutai import gate
else:
    from live_zhoutai import GateSpear, contact
    from pgm import B, LEFT, RIGHT, UP
    from test_live_tactics import body
    from test_live_zhoutai import gate


class Opening(unittest.TestCase):
    def shot(self, gap=57, dy=-1):
        s, c, m = gate(48)
        s["players"][2]["gauge_full"] = 2
        c[28]["hp"] = 1056
        x, y = m[37]["world_x"], m[37]["world_y"]
        m[28] = body(x + gap, y + dy)
        return GateSpear(), s, c, m

    def test_approach_first_and_check_before_b(self):
        ai, s, c, m = self.shot(220, -12)
        self.assertIsNone(contact(s, c, m))
        self.assertEqual(ai.poll(10, s, c, m)[0], RIGHT | UP)
        self.assertIsNone(ai.cast)
        m[28]["world_x"] = m[37]["world_x"] + 58
        m[28]["world_y"] = m[37]["world_y"]
        for f in range(11, 15):
            self.assertEqual(ai.poll(f, s, c, m)[0], LEFT)
        self.assertEqual(ai.poll(15, s, c, m)[0], RIGHT | B)

    def test_abort_without_retarget(self):
        for case in ("hit", "other", "bar", "far", "off", "side", "boss", "air", "rush",
                     "loot", "skip", "team", "gear", "wheel", "boss_hp", "morph", "form"):
            with self.subTest(case=case):
                ai, s, c, m = self.shot()
                for f in range(4):
                    self.assertEqual(ai.poll(f, s, c, m)[0], LEFT)
                hero = s["players"][2]
                if case == "hit":
                    c[37]["hp"] -= 1
                elif case == "other":
                    c[28]["role"] = 53
                elif case == "bar":
                    hero["gauge_full"] = 1
                elif case == "far":
                    m[28]["world_x"] += 35
                elif case == "off":
                    m[28]["world_y"] += 24
                elif case == "side":
                    m[28]["world_x"] -= 110
                elif case == "boss":
                    s["boss"]["name"] = "甘宁"
                elif case == "air":
                    m[28]["vertical_offset"] = -5
                elif case == "rush":
                    m[28]["mode"] = 3
                elif case == "loot":
                    s["chests"] = [1]
                elif case == "team":
                    c[36] = dict(role=5, form=5, hp=44)
                elif case == "gear":
                    hero["weapon_id_hint"] = "0x0242"
                elif case == "wheel":
                    hero["panel_closed"] = False
                elif case == "boss_hp":
                    c[28]["hp"] -= 1
                elif case == "morph":
                    c[37]["role"] = 42
                elif case == "form":
                    c[28]["form"] = 53
                self.assertIsNone(ai.poll(5 if case == "skip" else 4, s, c, m))
                self.assertIsNone(ai.cast)

    def test_no_start_if_busy_or_wrong_state(self):
        for busy in (dict(reserved=True), dict(guarding=True), dict(busy=True), dict(chain_slot=3)):
            ai, s, c, m = self.shot()
            self.assertIsNone(ai.poll(2, s, c, m, **busy))
        ai, s, c, m = self.shot()
        s["section_signal"] = 2
        self.assertIsNone(ai.poll(2, s, c, m))
        s["section_signal"] = 1
        s["players"][2]["gauge_full"] = 6
        self.assertIsNone(ai.poll(2, s, c, m))
