"""Corner hit, the spear's flask, and the fan's cover after a pass."""
import unittest

if __package__:
    from .live_crane_corner import CraneCorner, LORE, NAVY, WATER
    from .live_tomb_pair import TombPair
    from .pgm import C, D, LEFT
    from .test_live_tomb_pair import body, pack, prepare
else:
    from live_crane_corner import CraneCorner, LORE, NAVY, WATER
    from live_tomb_pair import TombPair
    from pgm import C, D, LEFT
    from test_live_tomb_pair import body, pack, prepare


class Corner(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = prepare()
        self.s.update(section_signal=5, camera=dict(x=1500, y=15), pause_combat=False)
        self.one, self.two = self.s["players"].values()
        self.one.update(weapon_id_hint="0x024D", gauge_full=2)
        pack(self.one, (NAVY, 2))
        pack(self.two, (WATER, 1))
        self.m.update({36: body(1876, 206, 2, -8), 37: body(1913, 230, 6, -6),
                       28: body(1926, 223, 8, -85)})
        self.c[28]["hp"] = 443
        self.exchange = CraneCorner()

    def see(self, f=1):
        return self.exchange.observe(f, self.s, self.c, self.m, 28)

    def take(self, f, i=2, prev=0, moving=False):
        return self.exchange.poll(f, self.s, self.c, self.m, i, prev, moving)

    def test_only_both_airborne_and_a_recent_hit_can_change_the_formation(self):
        for row, key, bad in ((self.m[36], "vertical_offset", 0), (self.m[37], "world_x", 1650),
                              (self.m[28], "mode", 2), (self.m[28], "vertical_offset", -17),
                              (self.s, "section_signal", 6), (self.one, "weapon_id_hint", "0x024C"),
                              (self.two, "inventory_slot_count", 7), (self.two, "gauge_full", 1),
                              (self.c[28], "hp", 704), (self.one, "open_panel", "items")):
            old, row[key] = row.get(key), bad
            self.assertFalse(self.see(), (key, bad))
            row[key] = old
        pack(self.one, (NAVY, 2), (LORE, 1))
        self.assertFalse(self.see())
        pack(self.one, (NAVY, 2))
        pair = TombPair()
        self.assertIsNotNone(pair.poll(100, self.s, self.c, self.m))
        self.assertEqual(pair.corner.slot, 28)
        self.assertEqual((pair.line.fan, pair.line.lance), (90, 80))
        self.m[36]["vertical_offset"] = 0
        pair.poll(200, self.s, self.c, self.m)
        self.assertIsNone(pair.corner.slot)

    def test_one_drink_then_one_order_and_recheck_both_debits(self):
        self.assertTrue(self.see())
        self.assertIsNone(self.take(2))
        self.m[37] = body(1913, 230)
        self.assertIsNone(self.take(3, moving=True))
        self.assertIsNone(self.take(4, prev=C))
        self.assertEqual(self.take(5)[0], D)
        self.assertFalse(self.exchange.drunk)
        pack(self.two)
        self.two["gauge_full"] = 5
        self.assertEqual(self.take(6)[0], 0)
        self.assertTrue(self.exchange.drunk)
        self.one["gauge_full"] = 0
        self.m[36] = body(1830, 230)
        self.assertIsNone(self.take(7, 1))
        self.c[28]["hp"] = 255
        self.assertIsNone(self.take(8, 1))
        self.m[28] = body(1440, 220, 2, -85)
        self.assertIsNone(self.take(9, 1, LEFT | C))
        self.assertEqual(self.take(10, 1)[0], D)
        self.assertFalse(self.exchange.deployed)
        pack(self.one, (NAVY, 1))
        self.assertEqual(self.take(11, 1)[0], 0)
        self.assertTrue(self.exchange.deployed)
        self.assertIsNone(self.take(12, 1))

    def test_abort_when_an_open_wheel_outlasts_the_hit(self):
        self.assertTrue(self.see())
        self.m[37] = body(1913, 230)
        pack(self.two, ("0x0225", 1), (WATER, 1))
        self.assertEqual(self.take(2)[0], C)
        pack(self.two, ("0x0225", 1), (WATER, 1), selected=2)
        self.m[28]["mode"] = 3
        self.assertEqual(self.take(16)[0], 0)
        self.assertFalse(self.exchange.drunk)
        self.assertIsNone(self.take(17))

    def test_a_missing_flask_without_a_refill_does_not_unlock_cover(self):
        self.assertTrue(self.see())
        self.m[37] = body(1913, 230)
        self.assertEqual(self.take(2)[0], D)
        pack(self.two)
        self.take(3)
        self.assertFalse(self.exchange.drunk)
        self.c[28]["hp"] = 1
        self.assertFalse(self.see(4))
