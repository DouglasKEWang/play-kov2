"""Remuster only after a real juggle. No new item command in an unsafe lane."""
import unittest

if __package__:
    from .live_inventory import Items
    from .live_zhoutai import SWORDS, supply
    from .pgm import D
    from .test_live_tactics import body, pack
    from .test_live_zhoutai import gate
else:
    from live_inventory import Items
    from live_zhoutai import SWORDS, supply
    from pgm import D
    from test_live_tactics import body, pack
    from test_live_zhoutai import gate


class RearInfantry(unittest.TestCase):
    @staticmethod
    def lifted():
        s, c, m = gate(48)
        p = s["players"][2]
        p["gauge_full"] = 1
        pack(p, (SWORDS, 1))
        m[37] = body(510, 185)
        m[28] = body(736, 184, 8)
        m[28]["vertical_offset"] = -128
        m[29] = body(120, 168)
        m[35] = body(196, 214)
        return s, c, m

    def test_both_sides_rechecked_before_use(self):
        s, c, m = self.lifted()
        aim = supply(s, c, m, True)
        self.assertEqual((aim.seat, aim.code, aim.slots), (2, SWORDS, (28,)))
        p = s["players"][2]
        p["hud_item_id"] = "0x022A"
        self.assertIsNone(supply(s, c, m, False))
        p["hud_item_id"] = SWORDS
        self.assertEqual(supply(s, c, m, False), aim)
        for row, key, value in ((s, "section_signal", 2), (p, "gauge_full", 2),
                                (p, "panel_closed", False), (m[29], "world_x", 400),
                                (m[35], "world_x", 760), (c[35], "role", 60),
                                (c[28], "hp", 1056), (m[28], "world_x", 660),
                                (m[28], "vertical_offset", 0), (m[28], "mode", 3)):
            with self.subTest(key=key, value=value):
                old, row[key] = row[key], value
                self.assertIsNone(supply(s, c, m, True))
                row[key] = old

    def test_item_wheel_never_spends_for_wrong_identity_or_stale_stock(self):
        s, c, m = self.lifted()
        aim = supply(s, c, m, False)
        one, identity = {SWORDS: 1}, (11, 13, 1)
        self.assertIsNone(Items()._press(0, aim, identity, {SWORDS: 2}, c))
        self.assertIsNone(Items()._press(0, aim, (5, 5, 1), one, c))
        self.assertEqual(Items()._press(0, aim, identity, one, c)[0], D)
        c[28]["role"] = 35
        self.assertIsNone(Items()._press(0, aim, identity, one, c))
