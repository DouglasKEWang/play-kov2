"""Verify the real-time gates on Sun Quan's right-hand opening and wake-up."""
import unittest

if __package__:
    from .live_sun_pair import SunPair, _Pressure
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
else:
    from live_sun_pair import SunPair, _Pressure
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP


def actor(r, hp):
    return dict(role=r, form=r, hp=hp)


def foot(x):
    return dict(world_x=x, world_y=199, mode=2, vertical_offset=0)


def inventory(p, item, qty):
    p.update(inventory_slot_count=1, selected_slot=1, hud_item_id=item, hud_item_count=qty,
             item_candidates=[dict(slot=1, id=item, count=qty)])


class SunTest(unittest.TestCase):
    def setUp(self):
        self.plan = SunPair()
        self.one = dict(weapon_id_hint="0x024C", lives_with_current=1, panel_closed=True,
                        sprite_index=0, gauge_full=1)
        self.two = dict(self.one, weapon_id_hint="0x0243")
        inventory(self.one, "0x0230", 3)
        inventory(self.two, "0x0225", 1)
        self.s = dict(chapter=5, chapter_signal=7, phase_byte=3, section_signal=5,
                      players={1: self.one, 2: self.two}, pause_combat=False,
                      sprites=[(0, 0, 16, 32, 8, 1, 1)], effects={})
        self.c = {28: actor(9, 1408), 36: actor(5, 10), 37: actor(13, 40)}
        self.m = {28: foot(1630), 36: foot(1732), 37: foot(1740)}
        self.f = 300

    def step(self, first=0, second=0, busy=False):
        self.f += 1
        result = self.plan.poll(self.f, self.s, self.c, self.m, (first, second), busy=busy)
        if result:
            return result[1]

    def lift(self):
        self.assertEqual(self.step(), (0, DOWN))
        self.m[28]["world_x"] += 5
        self.assertEqual([self.step()[0] for _ in range(10)], [0, 0] + [UP] * 3 + [DOWN | B] * 3 + [0, 0])
        self.s["effects"]["bagua"] = dict(stone_ticks=310)
        self.m[28].update(mode=12, vertical_offset=-21)
        self.one["gauge_full"] = 0

    def opened(self):
        self.lift()
        self.two['hud_item_id'] = '0x0218'
        self.assertEqual(self.step(), (0, C))
        self.two.update(open_panel="items", panel_closed=False)

    def tap(self):
        self.lift()
        self.assertEqual(self.step(), (0, D))
        self.assertEqual(self.step(), (0, 0))
        self.assertFalse(self.plan.paid)
        inventory(self.two, "0x0218", 2)
        self.assertEqual(self.step(), (0, 0))
        self.assertTrue(self.plan.paid)
        self.m[36] = foot(1670)
        self.m[37] = foot(1667)
        self.assertEqual(self.step(), (0, 0))
        self.s["effects"]["bagua"]["stone_ticks"] = 134
        self.assertEqual(self.step(), (LEFT | A, LEFT))

    def launch(self):
        self.tap()
        self.c[28]['hp'] -= 35
        self.m[28].update(mode=8, world_x=1570, vertical_offset=-30)
        for _ in range(26):
            self.assertFalse(self.step()[1] & B)
        moves = [self.step()[1] for _ in range(8)]
        self.assertEqual(moves, [DOWN] * 4 + [UP | B] * 4)

    def test_other_order_or_seat_owns_input(self):
        self.assertIsNone(self.step(busy=True))
        self.assertIsNone(self.step(D))
        self.assertIsNone(self.step(LEFT, D))
        self.c[38] = actor(2, 100)
        self.assertIsNone(self.step())
        self.assertIsNone(self.plan.start)

    def test_clones_and_ghost_bars(self):
        self.s["boss"] = dict(slot=1, name="孙权")
        self.c[29] = actor(9, 40)
        self.assertIsNone(self.step())
        self.c[29]['hp'] = 0
        self.c[28]['form'] = 29
        self.assertIsNone(self.step())
        self.c[28]['form'] = 9
        self.s["second_boss"] = dict(slot=2, name="曹操")
        self.assertIsNone(self.step())
        self.s["second_boss"] = None
        self.s["chapter"] = 7
        self.assertIsNone(self.step())

    def test_different_formation_or_supplies(self):
        self.m[37]["world_x"] = 1580
        self.assertIsNone(self.step())
        self.m[37]["world_x"] = 1740
        for p, k, bad in ((self.one, "gauge_full", 0), (self.two, "gauge_full", 0),
                          (self.one, "weapon_id_hint", "0x0261"), (self.two, "lives_with_current", 2),
                          (self.one, "inventory_slot_count", 0), (self.two, "inventory_slot_count", 2)):
            before = p[k]
            p[k] = bad
            self.assertIsNone(self.step())
            p[k] = before
        inventory(self.two, "0x0225", 2)
        self.assertIsNone(self.step())

    def test_wait_until_first_step_and_stop_if_missing(self):
        for _ in range(3):
            self.assertEqual(self.step(), (0, DOWN))
        self.assertIsNone(self.step())
        self.assertTrue(self.plan.done)

    def test_missing_lift_cannot_spend_book(self):
        self.lift()
        self.m[28].update(mode=2)
        for _ in range(39):
            self.assertFalse(self.step()[1] & D)
        self.assertIsNone(self.step())
        self.assertIsNone(self.plan.book)

    def test_missing_charge_debit(self):
        self.lift()
        self.one["gauge_full"] = 1
        self.assertIsNone(self.step())
        self.assertTrue(self.plan.done)

    def test_cancel_own_wheel_if_lift_or_readiness_lost(self):
        for change in ("charge", "lift", "feet", "effect"):
            with self.subTest(change=change):
                self.setUp()
                self.opened()
                if change == "charge":
                    self.two["gauge_full"] = 0
                elif change == "lift":
                    self.m[28]["mode"] = 2
                elif change == "feet":
                    self.m[37]["vertical_offset"] = -8
                else:
                    self.s["effects"].clear()
                self.assertEqual(self.step(), (0, C))
                self.assertIsNone(self.step())

    def test_missing_slot_closes_own_wheel(self):
        self.opened()
        for _ in range(13):
            self.assertEqual(self.step(), (0, 0))
        self.assertEqual(self.step(), (0, C))
        self.assertTrue(self.plan.done)

    def test_no_book_debit_means_no_attack(self):
        self.lift()
        self.assertEqual(self.step(), (0, D))
        for _ in range(35):
            self.assertEqual(self.step(), (0, 0))
        self.assertIsNone(self.step())
        self.assertFalse(self.plan.paid)

    def test_no_launch_on_same_hp_wrong_direction_or_lost_charge(self):
        self.tap()
        self.m[28].update(mode=8, world_x=1590, vertical_offset=-30)
        for _ in range(29):
            self.assertFalse(self.step()[1] & B)
        self.c[28]['hp'] -= 35
        self.m[28]["world_x"] = 1645
        self.assertFalse(self.step()[1] & B)
        self.m[28]["world_x"] = 1590
        self.two["gauge_full"] = 0
        self.assertFalse(self.step()[1] & B)

    def test_impact_required_before_follow_up(self):
        self.launch()
        for _ in range(29):
            self.assertEqual(self.step(), (0, 0))
        self.c[28]["hp"] -= 125
        moves = [self.step()[0] for _ in range(12)]
        self.assertEqual(moves, [DOWN] * 4 + [DOWN | LEFT] * 4 + [LEFT | A] * 4)

    def test_miss_cannot_start_pressure(self):
        self.launch()
        for _ in range(87):
            self.assertEqual(self.step(), (0, 0))
        self.assertIsNone(self.step())
        self.assertIsNone(self.plan.pressure)

    def test_interrupt_on_unsafe_state(self):
        for event in ("gap", "hit", "story", "busy", "grab"):
            with self.subTest(event=event):
                self.setUp()
                self.lift()
                if event == "gap":
                    self.f += 1
                elif event == "hit":
                    self.c[36]['hp'] -= 1
                elif event == "story":
                    self.s["prompt"] = True
                elif event == "grab":
                    self.m[37]["mode"] = 8
                self.assertIsNone(self.step(busy=event == "busy"))
                self.assertTrue(self.plan.done)

    def test_wall_escape_waits_for_the_landing_and_actionable_feet(self):
        plan = _Pressure()
        self.c[36]["role"] = 29
        self.c[28]["hp"] = 331
        self.m[28].update(world_x=1907, vertical_offset=-3, mode=8)
        self.m[36]["mode"] = 6
        plan.poll(200, self.s, self.c, self.m)
        self.assertIsNone(plan.edge)
        self.m[28]["vertical_offset"] = 0
        plan.poll(201, self.s, self.c, self.m)
        self.assertEqual(plan.edge, 201)
        self.assertIsNone(plan.escape)
        self.m[36]["mode"] = 2
        for f in range(202, 234):
            self.assertEqual(plan.poll(f, self.s, self.c, self.m)[1][0], UP)
        self.assertNotEqual(plan.poll(234, self.s, self.c, self.m)[1][0], UP)


if __name__ == "__main__":
    unittest.main()
