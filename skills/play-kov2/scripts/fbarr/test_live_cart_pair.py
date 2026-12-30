"""The upper cart needs a run-up. A second tap alone does not guarantee a collision attack."""
import unittest

if __package__:
    from .live_cart_pair import A, LEFT, RIGHT, UP, CartPair
else:
    from live_cart_pair import A, LEFT, RIGHT, UP, CartPair


class CartPairTests(unittest.TestCase):
    def setUp(self):
        self.ram = CartPair()
        self.ps = {
            i: dict(character_id=char, hp_pixels=hp, lives_with_current=lives, panel_closed=True,
                    sprite_index=i, position_valid=True, weapon_id_hint=weapon)
            for i, char, hp, lives, weapon in ((1, 5, 38, 1, None), (2, 11, 20, 2, "0x0243"))
        }
        self.state = dict(chapter=3, phase_byte=1, section_signal=3, players=self.ps, camera={"x": 900},
                          sprites=[None, [185, 80, 48, 75, 2, 0, 0x12CFE0], [189, 80, 48, 75, 3, 0, 0x91E0E]])
        self.c = {36: dict(role=5, form=5, hp=38), 37: dict(role=13, form=13, hp=20)}
        self.m = {k: dict(world_x=1260, world_y=210, mode=2, vertical_offset=0) for k in (36, 37)}
        self.vehicle(420, 232)

    def vehicle(self, x, y):
        rect = [x, 107, 288, 73]
        self.state["sprites"][0] = [*rect, 8, 1, 0x781E31]
        self.state["road_carts"] = [dict(sprite_index=0, xywh=rect, position_valid=True, world_y=y)]

    def poll(self, f, **kwargs):
        return self.ram.poll(f, self.state, self.c, self.m, **kwargs)

    def approach(self):
        self.assertEqual(self.poll(70), (LEFT | UP, LEFT | UP))
        for seat in (36, 37):
            self.m[seat].update(world_x=1120, world_y=165)
        for tick in range(8):
            self.vehicle(430-6*tick, 171)
            if tick >= 6:
                self.m[36]["world_x"] += 5
                self.m[37]["world_x"] += 6
            expected = 0 if tick in (2, 3) else RIGHT
            self.assertEqual(self.poll(71+tick), (expected, expected))
        self.vehicle(382, 171)
        self.m[36]["world_x"] += 5
        self.m[37]["world_x"] += 6

    def test_dash_is_observed_before_the_attack(self):
        self.approach()
        self.assertEqual(self.poll(79), (RIGHT | A, RIGHT | A))
        self.assertEqual(self.poll(80), (RIGHT | A, RIGHT | A))
        self.assertEqual(self.poll(81), (0, 0))
        self.assertIsNone(self.poll(82))

    def test_repeat_allows_the_first_seat_to_start_attacking(self):
        self.approach()
        self.assertEqual(self.poll(79), (RIGHT | A, RIGHT | A))
        self.vehicle(376, 171)
        self.m[36]["mode"] = 3
        self.assertEqual(self.poll(80), (RIGHT | A, RIGHT | A))
        self.assertEqual(self.poll(81), (0, 0))

    def test_repeat_requires_the_same_cart_and_two_unhurt_grounded_players(self):
        for event in ("gone", "other", "stun", "hurt", "jump"):
            with self.subTest(event=event):
                self.setUp()
                self.approach()
                self.assertEqual(self.poll(79), (RIGHT | A, RIGHT | A))
                self.vehicle(376, 171)
                if event == "gone":
                    self.state["road_carts"].clear()
                elif event == "other":
                    self.vehicle(376, 178)
                elif event == "stun":
                    self.m[37]["mode"] = 8
                elif event == "hurt":
                    self.c[36]["hp"] -= 10
                else:
                    self.m[37]["vertical_offset"] = -5
                self.assertIsNone(self.poll(80))
                self.assertIsNone(self.poll(81))

    def test_each_seat_must_run_and_face_the_cart(self):
        for hero in (36, 37):
            self.setUp()
            self.approach()
            self.m[hero]["world_x"] -= 4
            self.assertIsNone(self.poll(79))
            self.setUp()
            self.approach()
            self.state["sprites"][hero-35][5] = 1
            self.assertIsNone(self.poll(79))

    def test_unrelated_lineup_and_healthy_pair_keep_their_defence(self):
        for obj, attr, value in (
                (self.ps[1], "lives_with_current", 2), (self.ps[2], "lives_with_current", 1),
                (self.c[36], "hp", 56), (self.c[37], "hp", 35), (self.ps[2], "character_id", 2),
                (self.ps[2], "weapon_id_hint", "0x0242"), (self.c[36], "form", 42),
                (self.state, "phase_byte", 6), (self.state, "section_signal", 2),
                (self.m[36], "world_x", 1090), (self.m[37], "world_y", 229)):
            with self.subTest(attr=attr, value=value):
                previous, obj[attr] = obj[attr], value
                self.assertIsNone(self.poll(0))
                obj[attr] = previous
        self.c[35] = dict(role=53, hp=22)
        self.assertIsNone(self.poll(0))
        del self.c[35]
        self.c[38] = dict(hp=32)
        self.assertIsNone(self.poll(0))

    def test_cancel_on_incomplete_or_stale_contact(self):
        for event in ("gap", "busy", "hit", "left", "other", "stopped", "short", "off", "wheel", "down"):
            with self.subTest(event=event):
                self.setUp()
                self.approach()
                if event == "hit":
                    self.m[37]["mode"] = 8
                if event == "left":
                    self.state["road_carts"].clear()
                if event == "other":
                    self.vehicle(382, 178)
                if event == "stopped":
                    self.vehicle(388, 171)
                if event == "short":
                    self.state["sprites"][0][2] = 192
                if event == "off":
                    self.state["road_carts"][0]["position_valid"] = False
                if event == "wheel":
                    self.ps[1]["panel_closed"] = False
                if event == "down":
                    self.c[36]["hp"] = 0
                self.assertIsNone(self.poll(80 if event == "gap" else 79, busy=event == "busy"))
                self.assertIsNone(self.poll(81))


if __name__ == "__main__":
    unittest.main()
