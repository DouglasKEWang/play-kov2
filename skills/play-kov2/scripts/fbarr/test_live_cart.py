"""Observable cart approach, guard confirmation and safe cancellation."""
import unittest

if __package__:
    from .live_cart import CartCover
    from .pgm import A, B, C, D, RIGHT, UP
else:
    from live_cart import CartCover
    from pgm import A, B, C, D, RIGHT, UP


class RoadCart(unittest.TestCase):
    def setUp(self):
        self.cover = CartCover()
        self.state = dict(chapter=3, phase_byte=1, section_signal=3, players={
            1: dict(character_id=5, center_x=412, lives_with_current=1, panel_closed=True),
            2: dict(character_id=11, center_x=423, lives_with_current=1, panel_closed=True,
                    weapon_id_hint="0x0243", sprite_index=0)},
            road_carts=[self.cart(192, 445, 200), self.cart(288, 430, 170)],
            sprites=[(400, 100, 48, 60, 1, 0, 0x98360)])
        self.c = {36: dict(role=5, form=5, hp=32), 37: dict(role=13, form=13, hp=51)}
        self.m = {36: dict(world_y=214, mode=2, vertical_offset=0),
                  37: dict(world_y=162, mode=2, vertical_offset=0)}

    @staticmethod
    def cart(w, x, y):
        return dict(position_valid=True, xywh=(x, 80, w, 73), world_y=y)

    def poll(self, f=20, keys=(RIGHT | UP, RIGHT | C)):
        return {i: key for i, (key, _) in
                self.cover.poll(f, self.state, self.c, self.m, keys).items()}

    def test_charge_protects_attack_from_wheel(self):
        keys = []
        for age in range(6):
            self.state["road_carts"][0] = self.cart(192, 445 - 8*age, 200)
            keys.append(self.poll(20+age, (RIGHT if age < 5 else RIGHT | C, 0))[1])
        self.assertEqual(keys, [RIGHT, 0, RIGHT, RIGHT, RIGHT | A, 0])
        self.m[36]["mode"] = 3
        self.assertEqual(self.poll(26, (RIGHT | C, 0)), {1: 0})
        self.state["road_carts"].pop(0)
        self.assertEqual(self.poll(27), {2: RIGHT | C})

    def test_guard_then_attack_only_on_contact(self):
        for f in range(20, 23):
            self.assertEqual(self.poll(f)[2], RIGHT | C)
        self.m[37]["mode"] = 8
        self.assertEqual(self.poll(23)[2], A)
        self.m[37]["mode"] = 3
        self.assertEqual([self.poll(n)[2] for n in range(24, 29)], [A, 0, 0, 0, A])
        self.c[37]["hp"] -= 16
        self.assertNotIn(2, self.poll(29))

    def test_guard_timeout_and_no_automatic_retry(self):
        for f in range(20, 28):
            self.assertEqual(self.poll(f)[2], RIGHT | C)
        self.assertNotIn(2, self.poll(28))
        self.assertNotIn(2, self.poll(29))

    def test_missing_guard_sprite_and_wrong_mode(self):
        self.poll()
        self.m[37]["mode"] = 8
        self.state["sprites"] = []
        self.assertNotIn(2, self.poll(21))
        self.setUp()
        self.poll()
        self.m[37]["mode"] = 3
        self.assertNotIn(2, self.poll(21))

    def test_skip_paused_and_protected_inputs(self):
        for k in ("well", "boss", "pause_combat", "prompt", "exit_hint", "transition"):
            with self.subTest(flag=k):
                self.state[k] = True
                self.assertFalse(self.poll())
                self.state.pop(k)
        for key in (D, A | B, B):
            self.assertFalse(self.poll(keys=(RIGHT | key, RIGHT | C | key)))
        self.poll()
        self.assertFalse(self.poll(21, (D, B)))

    def test_conservative_eligibility(self):
        for i in (1, 2):
            for key, value in (("open_panel", True), ("character_id", 7), ("panel_closed", False)):
                self.setUp()
                self.state["players"][i][key] = value
                self.assertNotIn(i, self.poll())
        self.setUp()
        self.state["road_carts"] += self.state["road_carts"][:]
        self.assertFalse(self.poll())
        self.state["road_carts"] = [self.cart(192, 445, 165), self.cart(288, 430, 205)]
        self.assertFalse(self.poll())

    def test_seats_do_not_share_queues(self):
        self.poll()
        self.state["players"][1]["open_panel"] = "item"
        self.assertEqual(self.poll(21), {2: RIGHT | C})
        self.assertNotIn(2, self.poll(23))
        self.setUp()
        self.poll()
        self.state["road_carts"][-1] = self.cart(288, 300, 170)
        self.assertEqual(self.poll(21), {1: 0})
