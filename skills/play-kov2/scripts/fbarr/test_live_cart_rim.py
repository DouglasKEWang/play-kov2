"""Offline boundaries for the lower lane long-cart intercept."""
import unittest

if __package__:
    from .live_cart import CartCover
    from .pgm import A, B, C, RIGHT
else:
    from live_cart import CartCover
    from pgm import A, B, C, RIGHT


class TestCartRim(unittest.TestCase):
    def setUp(self):
        self.cover = CartCover()
        self.s = {"chapter": 3, "phase_byte": 1, "section_signal": 2, "players": {
            1: {"character_id": 5, "lives_with_current": 2},
            2: {"character_id": 11, "lives_with_current": 1, "center_x": 108,
                "position_valid": True, "panel_closed": True, "weapon_id_hint": "0x0243"}},
            "road_carts": [{"position_valid": True, "xywh": [222, 110, 288, 76], "world_y": 190}]}
        self.c = {36: {"hp": 30, "role": 5, "form": 5}, 37: {"hp": 32, "role": 13, "form": 13}}
        self.m = {36: {"world_x": 720}, 37: {"world_x": 520, "world_y": 194,
                                             "mode": 2, "vertical_offset": 0}}

    def poll(self, f, key=0):
        return self.cover.poll(f, self.s, self.c, self.m, (A, key))

    def test_intercept_stops_after_one_attack(self):
        for age, gap in enumerate((114, 108, 99, 93, 83, 74, 52, 46, 40)):
            self.s["road_carts"][0]["xywh"][0] = 108 + gap
            if age == 6:
                self.m[37]["mode"] = 6
            result = self.poll(1900+age, B if age == 2 else 0)
            if age == 8:
                self.assertEqual({}, result)
            else:
                self.assertEqual({2}, set(result))
                self.assertEqual(RIGHT | C if age < 4 else A, result[2][0])

    def test_do_not_compete_with_existing_moves(self):
        for pad in (B, A, C | RIGHT):
            self.assertEqual({}, self.poll(4, pad))
        for field, value in (("weapon_id_hint", None), ("position_valid", False),
                             ("panel_closed", False), ("open_panel", True), ("pose_hint", 7)):
            self.setUp()
            self.s["players"][2][field] = value
            self.assertEqual({}, self.poll(4))
        self.setUp()
        self.m[37]["vertical_offset"] = -1
        self.assertEqual({}, self.poll(4))

    def test_no_shift_in_safe_lanes_or_other_situations(self):
        for field, value in (("world_x", 695), ("world_y", 180), ("mode", 3)):
            self.setUp()
            self.m[37][field] = value
            self.assertEqual({}, self.poll(5))
        for field, value in (("section_signal", 1), ("boss", 3), ("transition", 1)):
            self.setUp()
            self.s[field] = value
            self.assertEqual({}, self.poll(5))
        self.setUp()
        self.s["road_carts"][0]["xywh"][2] = 192
        self.assertEqual({}, self.poll(5))

    def test_cancel_on_hit_or_lost_contact(self):
        for what in ("damage", "gap", "gone", "stale", "new_lane"):
            self.setUp()
            self.assertIn(2, self.poll(12))
            self.s["road_carts"][0]["xywh"][0] -= 15
            if what == "damage":
                self.c[37]["hp"] -= 1
            if what == "gap":
                self.s["road_carts"][0]["xywh"][0] -= 40
            if what == "gone":
                self.s["road_carts"].clear()
            if what == "new_lane":
                self.s["road_carts"][0]["world_y"] += 5
            self.assertEqual({}, self.poll(15 if what == "stale" else 13))


if __name__ == "__main__":
    unittest.main()
