"""A selected Azure Dragon must not hide the other six item directions."""
import unittest

if __package__:
    from . import kov2_state as st
else:
    import kov2_state as st


class DragonWheelTests(unittest.TestCase):
    def setUp(self):
        self.data = bytearray(0x12000)
        self.rows, self.queue = [], {}
        self.items = [dict(slot=i, id=code, count=n) for i, (code, n) in enumerate((
            ("0x022D", 3), ("0x0225", 2), ("0x0218", 1), ("0x022C", 3),
            ("0x0226", 1), ("0x0212", 1), ("0x0213", 1)), 1)]
        icons = [(19, 128, 16, 7, 0x5629EE), (47, 128, 16, 6, 0x5632EE),
                 (47, 150, 16, 6, 0x562EDA), (47, 172, 16, 7, 0x5629CA),
                 (-9, 172, 16, 6, 0x563312), (-14, 149, 18, 6, 0x5642FE),
                 (-9, 128, 16, 8, 0x562E26)]
        # Four independent wheels in the same synthetic sprite queue.
        for seat in range(4):
            offset = 0x12E*seat
            self.data[0x11534+offset] = 7
            self.data[0x114D0+offset] = 5
            for i, (x, y, h, pal, shape) in enumerate(icons):
                token = bytes([len(self.rows)+1])*10
                start = 0x1153C+offset+10*i
                self.data[start:start+10] = token
                self.queue[token] = len(self.rows)
                self.rows.append((x+96*seat, y, 32, h, pal, 0, shape))

    def wheel(self, seat=0):
        return st._panel_slots(bytes(self.data), seat, "items", self.items, [], self.queue, self.rows)

    def test_dragon_selected_and_two_books_above_right(self):
        for seat in range(4):
            slots = self.wheel(seat)
            self.assertEqual([v["direction"] for v in slots], [8, 9, 6, 3, 1, 4, 7])
            self.assertEqual([v["id"] for v in slots if v["selected"]], ["0x0212"])
            self.assertEqual((slots[1]["id"], slots[1]["count"]), ("0x0225", 2))

    def test_wrong_palette_unidentified_neighbor_or_crossed_wheel_stay_unknown(self):
        for idx, field, wrong in ((5, 4, 8), (5, 6, 0x564326), (4, 6, 0xFFFFFF),
                                  (5, 3, 16), (2, 0, 143)):
            with self.subTest(index=idx, field=field):
                original = self.rows[idx]
                change = list(original)
                change[field] = wrong
                self.rows[idx] = tuple(change)
                self.assertEqual(self.wheel(0), [])
                self.assertEqual(len(self.wheel(1)), 7)
                self.rows[idx] = original

    def test_reading_a_wheel_does_not_consume_or_invent_the_artifact(self):
        self.assertEqual(self.wheel()[5]["count"], 1)
        self.items[5]["count"] = 0
        self.assertEqual(self.wheel(), [])
        self.items[5].update(count=1, id="0x0213")
        self.assertEqual(self.wheel(), [])
