"""The last bear and final pair on the Wu route with a sole 2P survivor."""
import unittest

if __package__:
    from .live_courtyard import FIRE_CART, screen
    from .live_inventory import Items
    from . import live_throw as throw
    from .live_foothold import Foothold
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .test_live_tactics import body, pack, scene
else:
    from live_courtyard import FIRE_CART, screen
    from live_inventory import Items
    import live_throw as throw
    from live_foothold import Foothold
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from test_live_tactics import body, pack, scene


def ending():
    s, c, m = scene(seat=2)
    s.update(chapter=6, chapter_signal=6, phase_byte=8, section_signal=6, enemies=[])
    s["players"][2].update(hp_pixels=45, weapon_id_hint="0x0243", gauge_full=1)
    c[37]["hp"] = 45
    c[28] = dict(role=67, form=67, hp=25)
    m.update({37: body(172, 189), 28: body(390, 178)})
    return s, c, m


class CourtyardTests(unittest.TestCase):
    def test_start_before_the_swing_if_one_injured_bear_is_in_range(self):
        s, c, m = ending()
        p = Foothold()
        self.assertEqual(p.poll(15, s, c, m)[0], DOWN)
        self.assertEqual(p.poll(19, s, c, m)[0], UP | A)
        self.assertIsNone(p.poll(28, s, c, m))
        p = Foothold()
        p.poll(15, s, c, m)
        c[37]["hp"] -= 17
        self.assertIsNone(p.poll(19, s, c, m))

    def test_do_not_approach_a_group_or_keep_fighting_a_phantom(self):
        s, c, m = ending()
        c[29] = dict(role=67, form=67, hp=120)
        self.assertIsNone(Foothold().poll(1, s, c, m))
        c[29]["hp"] = 0
        c[28]["hp"] = 120
        self.assertIsNone(Foothold().poll(2, s, c, m))
        c[28]["hp"] = 20
        m[28]["world_y"] = 219
        self.assertIsNone(Foothold().poll(3, s, c, m))
        m[28]["world_y"] = 184
        s["section_signal"] = 5
        self.assertIsNone(Foothold().poll(4, s, c, m))
        s["section_signal"] = 6
        c[36] = dict(role=5, form=5, hp=30)
        self.assertIsNone(Foothold().poll(5, s, c, m))

    def pair(self):
        s, c, m = ending()
        p = s["players"][2]
        pack(p, (throw.LOTUS, 2), (throw.SMOKE, 3))
        c[28].update(role=44, form=44, hp=704)
        c[29] = dict(role=9, form=9, hp=704)
        c[30] = dict(role=22, form=22, hp=704)
        m[29], m[30] = body(320, 173), body(365, 219)
        return s, c, m

    def test_only_offer_smoke_on_dry_ground_as_both_rulers_approach(self):
        s, c, m = self.pair()
        foot = {"ripple_frames": 0}
        def choose(menu=True):
            return screen(s, c, m, {2: foot}, menu)
        self.assertEqual(choose().slots, (29, 30))
        self.assertIsNone(choose(False))
        s["players"][2]["hud_item_id"] = throw.SMOKE
        self.assertEqual(choose(False).code, throw.SMOKE)
        foot["ripple_frames"] = 1
        self.assertIsNone(choose())
        foot["ripple_frames"] = 0
        c[29]["hp"] = 580
        self.assertIsNone(choose())
        c[29]["hp"] = 704
        m[30]["world_x"] = 100
        self.assertIsNone(choose())
        m[30]["world_x"] = 340
        c[36] = dict(role=5, form=5, hp=30)
        self.assertIsNone(choose())

    def test_pivot_only_on_airborne_cross_up_then_escape_on_convergence(self):
        s, c, m = self.pair()
        p = Foothold()
        self.assertIsNone(p.poll(10, s, c, m))
        m[30]["world_x"] = 40
        self.assertIsNone(p.poll(11, s, c, m))
        m[29].update(mode=8, vertical_offset=-100)
        self.assertEqual(p.poll(12, s, c, m)[0], LEFT)
        self.assertEqual(p.poll(16, s, c, m)[0], RIGHT | DOWN)
        self.assertEqual(p.poll(25, s, c, m)[0], LEFT)
        self.assertIsNone(p.poll(30, s, c, m))
        m[30].update(mode=3, world_x=270)
        self.assertIsNone(p.poll(40, s, c, m))
        m[30]["world_y"] = 210
        self.assertEqual(p.poll(41, s, c, m)[0], A | B)
        self.assertIsNone(p.poll(45, s, c, m))
        m[30]["mode"] = 2
        self.assertIsNone(p.poll(48, s, c, m))
        m[30]["mode"] = 3
        s["section_signal"] = 7
        self.assertEqual(p.poll(60, s, c, m)[0], A | B)
        c[30]["hp"] = 0
        self.assertIsNone(p.poll(61, s, c, m))

    def test_never_buy_an_eight_hp_breakout_on_the_last_eight(self):
        s, c, m = self.pair()
        p = Foothold()
        m[30]["world_x"] = 80
        m[29].update(mode=8, vertical_offset=-100)
        self.assertEqual(p.poll(10, s, c, m)[0], LEFT)
        m[30].update(mode=3, world_x=250, world_y=209)
        self.assertEqual(p.poll(30, s, c, m)[0], A | B)
        m[30].update(world_x=95)
        s["players"][2]["gauge_full"] = 0
        c[37]["hp"] = 11
        self.assertEqual(p.poll(31, s, c, m)[0], B)
        c[37]["hp"] = 8
        self.assertIsNone(p.poll(32, s, c, m))
        c[37]["hp"] = 3
        self.assertIsNone(p.poll(33, s, c, m))
        c[37]["hp"] = 11
        s["players"][2]["gauge_full"] = 1
        self.assertIsNone(p.poll(33, s, c, m))

    def test_guard_the_charge_then_step_away_from_the_other_ruler(self):
        s, c, m = self.pair()
        p = Foothold()
        c[37]["hp"] = 27
        m[30]["world_x"] = 32
        m[29].update(mode=8, vertical_offset=-100)
        self.assertEqual(p.poll(10, s, c, m)[0], LEFT)
        m[30].update(world_x=270, world_y=172, mode=3)
        self.assertEqual(p.poll(38, s, c, m)[0], A | B)
        m[30]["mode"] = 2
        self.assertIsNone(p.poll(60, s, c, m))
        s["players"][2]["gauge_full"] = 0
        m[29].update(mode=1, world_x=225, world_y=224, vertical_offset=0)
        m[30].update(mode=3, world_x=354, world_y=193)
        self.assertEqual(p.poll(70, s, c, m)[0], RIGHT | C)
        m[29].update(mode=3, world_x=171)
        m[30].update(world_x=-20)
        self.assertEqual(p.poll(102, s, c, m)[0], RIGHT | UP)
        c[37]["hp"] -= 10
        self.assertIsNone(p.poll(103, s, c, m))

    def test_intercept_sun_when_cao_is_overhead_and_disengage_after_launch(self):
        s, c, m = self.pair()
        p = Foothold()
        m[30]["world_x"] = 40
        m[29].update(mode=8, vertical_offset=-100)
        self.assertEqual(p.poll(10, s, c, m)[0], LEFT)
        m[30].update(world_x=270, world_y=172, mode=3)
        self.assertEqual(p.poll(38, s, c, m)[0], A | B)
        m[30]["mode"] = 2
        self.assertIsNone(p.poll(65, s, c, m))
        c[37]["hp"] = 19
        s["players"][2]["gauge_full"] = 0
        m[29].update(mode=6, vertical_offset=0, world_x=326, world_y=197)
        m[30].update(mode=3, vertical_offset=-84, world_x=160)
        self.assertEqual(p.poll(88, s, c, m)[0], DOWN)
        self.assertEqual(p.poll(92, s, c, m)[0], UP | A)
        m[29].update(mode=2)
        m[30].update(mode=8, vertical_offset=-127, world_x=-26)
        self.assertIsNone(p.poll(128, s, c, m))
        m[29].update(mode=3, world_x=197)
        self.assertEqual(p.poll(180, s, c, m)[0], LEFT | UP)
        m[30].update(mode=3, world_x=12, world_y=223, vertical_offset=0)
        m[29].update(world_x=355, world_y=230)
        self.assertEqual(p.poll(211, s, c, m)[0], LEFT | UP)
        m[30]["world_x"] = 26
        self.assertIsNone(p.poll(212, s, c, m))

    def test_fire_cart_only_when_the_pair_are_on_opposite_sides_and_off_line(self):
        s, c, m = self.pair()
        p = s["players"][2]
        s["section_signal"] = 7
        p["gauge_full"] = 0
        pack(p, (throw.SMOKE, 3), (FIRE_CART, 1))
        c[37]["hp"], c[30]["hp"] = 19, 197
        m[29].update(world_x=338, world_y=225)
        m[30].update(world_x=-4, world_y=216, mode=3)
        def choose():
            return screen(s, c, m, {2: {"ripple_frames": 0}}, True)
        aim = choose()
        self.assertEqual(aim.code, FIRE_CART)
        use = Items()
        self.assertEqual(use._press(30, aim, (11, 13, 1), throw.bag(p), c)[0], D)
        self.assertIsNone(use._press(31, aim, (5, 5, 1), throw.bag(p), c))
        c[30]["hp"] = 400
        self.assertIsNone(choose())
        self.assertIsNone(use._press(32, aim, (11, 13, 1), throw.bag(p), c))
        c[30]["hp"] = 197
        m[30]["world_y"] = 191
        self.assertIsNone(choose())
        m[30].update(world_y=216, world_x=400)
        self.assertIsNone(choose())

    def test_cart_avoidance_requires_a_real_inventory_change(self):
        s, c, m = self.pair()
        p = s["players"][2]
        court = Foothold()
        def engine(f):
            return court.poll(f, s, c, m)
        m[30]["world_x"] = 40
        m[29].update(mode=8, vertical_offset=-100)
        self.assertEqual(engine(10)[0], LEFT)
        m[30].update(world_x=270, world_y=172, mode=3)
        self.assertEqual(engine(38)[0], A | B)
        m[29].update(mode=2, vertical_offset=0, world_x=400, world_y=217)
        m[30].update(mode=2, world_x=40, world_y=215)
        s["section_signal"] = 7
        c[37]["hp"], p["gauge_full"] = 19, 0
        pack(p, (throw.SMOKE, 3), (FIRE_CART, 1))
        self.assertIsNone(engine(60))
        m[30].update(mode=3, world_x=35, world_y=210)
        m[29]["world_y"] = 210
        self.assertNotEqual(engine(63)[0], RIGHT | UP)
        pack(p, (throw.SMOKE, 3))
        self.assertEqual(engine(120)[0], RIGHT | UP)
        m[30]["mode"] = 2
        self.assertIsNone(engine(155))
        m[29].update(mode=8, vertical_offset=-50)
        m[30].update(world_x=20, world_y=198)
        self.assertEqual(engine(158)[0], DOWN)
        self.assertEqual(engine(162)[0], UP | A)
        m[30]["world_x"] = 320
        self.assertIsNone(engine(163))
        m[30]["world_x"] = 20
        self.assertIsNone(engine(164))

    def test_cart_response_expires_and_needs_an_airborne_opponent(self):
        s, c, m = self.pair()
        p = s["players"][2]
        court = Foothold()
        m[30]["world_x"] = 40
        m[29].update(mode=8, vertical_offset=-100)
        court.poll(10, s, c, m)
        m[30].update(world_x=270, world_y=172, mode=3)
        court.poll(38, s, c, m)
        c[37]["hp"], p["gauge_full"] = 19, 0
        s["section_signal"] = 7
        m[29].update(world_x=410, mode=8, vertical_offset=0)
        m[30].update(world_x=20, world_y=198, mode=2)
        court.courtyard.lift = 40, 19
        self.assertIsNone(court.poll(100, s, c, m))
        m[29]["vertical_offset"] = -70
        self.assertIsNone(court.poll(160, s, c, m))
    def test_circle_only_after_the_weaker_ruler_crosses_on_a_clear_lane(self):
        s, c, m = self.pair()
        p = s["players"][2]
        court = Foothold()
        m[30]["world_x"] = 40
        m[29].update(mode=8, vertical_offset=-100)
        court.poll(10, s, c, m)
        m[30].update(world_x=270, world_y=172, mode=3)
        court.poll(38, s, c, m)
        c[37]["hp"], p["gauge_full"] = 9, 0
        s["section_signal"] = 7
        m[29].update(world_x=360, world_y=240, mode=8, vertical_offset=-34)
        m[30].update(world_x=20, world_y=230, mode=3)
        c[30]["hp"] = 100
        self.assertIsNone(court.poll(80, s, c, m))
        court.courtyard.last_rise = 79
        m[30]["world_y"] = 150
        self.assertIsNone(court.poll(100, s, c, m))
        m[30]["world_y"] = 230
        self.assertEqual(court.poll(110, s, c, m)[0], LEFT | UP)
        m[30].update(world_x=190, mode=2)
        self.assertEqual(court.poll(155, s, c, m)[0], LEFT | UP)
        m[30]["world_x"] = 270
        self.assertIsNone(court.poll(180, s, c, m))
        m[30].update(world_x=20, mode=3)
        self.assertIsNone(court.poll(190, s, c, m))
    def _last_pair(self):
        s, c, m = self.pair()
        s["section_signal"] = 7
        c[30]["hp"], c[37]["hp"] = 0, 9
        s["players"][2]["gauge_full"] = 0
        c[29]["hp"] = 300
        m[29].update(mode=8, world_x=-60, world_y=195, vertical_offset=-90)
        return s, c, m

    def test_wait_off_line_for_the_return_then_recover_spear_range(self):
        s, c, m = self._last_pair()
        foot = Foothold()
        self.assertEqual(foot.poll(13, s, c, m)[0], UP)
        m[29].update(mode=3, world_x=68, vertical_offset=-10)
        self.assertEqual(foot.poll(77, s, c, m)[0], UP)
        m[29].update(mode=2, vertical_offset=0)
        self.assertIsNone(foot.poll(84, s, c, m))
        c[29]["hp"] = 218
        m[29].update(mode=8, world_x=-62, vertical_offset=-80)
        self.assertEqual(foot.poll(232, s, c, m)[0], UP)
        m[29].update(mode=2, world_x=65, vertical_offset=0, world_y=228)
        self.assertEqual(foot.poll(326, s, c, m)[0], DOWN)
        m[29]["world_y"] = 216
        self.assertEqual(foot.poll(331, s, c, m)[0], DOWN)
        self.assertEqual(foot.poll(335, s, c, m)[0], UP | A)
        self.assertIsNone(foot.poll(340, s, c, m))

    def test_catch_a_falling_last_opponent_only_after_cao_reaches_zero(self):
        s, c, m = self._last_pair()
        p = Foothold()
        c[29]["hp"] = 48
        m[29]["world_x"] = 35
        c[30]["hp"] = 5
        self.assertEqual(p.poll(11, s, c, m)[0], RIGHT)  # still turns to face Cao Cao
        c[30]["hp"] = 0
        m[29]["vertical_offset"] = -10
        self.assertIsNone(p.poll(12, s, c, m))
        m[29]["vertical_offset"] = -69
        self.assertEqual(p.poll(20, s, c, m)[0], DOWN)
        self.assertEqual(p.poll(23, s, c, m)[0], DOWN | LEFT)
        self.assertEqual(p.poll(26, s, c, m)[0], LEFT | A)
        self.assertIsNone(p.poll(29, s, c, m))
        c[29]["hp"] = 0
        self.assertIsNone(p.poll(33, s, c, m))
