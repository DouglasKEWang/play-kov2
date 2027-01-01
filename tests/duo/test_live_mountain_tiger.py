"""Reserve two Cao Ren uses, synchronize the White Tiger and stop at the dismount."""
if __package__:
    from .live_mountain_ride import MountainRide
    from .live_mountain_tiger import BOOK, TIGER, TigerCover
    from .pgm import B, C, D, DOWN, LEFT, UP
    from .test_live_mountain_ride import MountainCase, actor, foot
else:
    from live_mountain_ride import MountainRide
    from live_mountain_tiger import BOOK, TIGER, TigerCover
    from pgm import B, C, D, DOWN, LEFT, UP
    from test_live_mountain_ride import MountainCase, actor, foot


class TigerArrival(MountainCase):
    def setUp(self):
        super().setUp()
        self.plan = MountainRide()
        self.a.update(weapon_id_hint="0x024D", equipment_slot_count=1,
                      equipment_candidates=[dict(slot=1, count=1, id="0x026D")],
                      inventory_slot_count=2, hud_item_id="0x022A", hud_item_count=2,
                      item_candidates=[dict(slot=1, id="0x022A", count=2),
                                       dict(slot=2, id="0x023A", count=2)])
        self.b.update(equipment_slot_count=1, equipment_candidates=[dict(slot=1, count=1, id="0x026B")],
                      inventory_slot_count=3, item_candidates=[dict(id=code, slot=i, count=1)
                                                             for i, code in enumerate(("0x0218", TIGER, BOOK), 1)])
        self.s.update(section_signal=1, boss={"name": "孟优"})
        self.m.update({28: foot(1729, 190, 1), 36: foot(1568, 213), 37: foot(1566, 213)})
        for k, role in ((29, 48), (30, 58), (31, 59), (32, 48)):
            self.c[k], self.m[k] = actor(role, 55), foot(902, 199, 1)
        self.m[32] = foot(1721, 195, 8)

    def arm(self):
        self.assertEqual(self.tick(), (0, C))
        self.b.update(selected_slot=2, hud_item_id=TIGER)
        self.assertEqual(self.tick(), (C, 0))
        self.a.update(selected_slot=2, hud_item_id="0x023A")
        self.m[30]["world_x"] = 1120
        self.assertEqual(self.tick(), (0, 0))

    def test_select_without_spending_then_confirm_both_debits(self):
        self.arm()
        self.m[30]["world_x"] = 1200
        self.assertEqual(self.tick(), (D, D))
        self.a["item_candidates"][1]["count"] = self.a["hud_item_count"] = 1
        self.b["item_candidates"].pop(1)
        self.b["item_candidates"][1]["slot"] = 2
        self.b.update(selected_slot=1, inventory_slot_count=2, hud_item_id="0x0218")
        self.c[36]["role"] = 26
        self.tick()
        self.assertEqual(self.plan.paid, {1, 2})
        self.assertEqual(self.b["item_candidates"][0]["count"], 1)

    def test_do_not_substitute_the_militia_or_repeat_a_missing_debit(self):
        self.arm()
        self.m[30]["world_x"] = 1200
        self.b.update(selected_slot=1, hud_item_id="0x0218")
        self.assertIsNone(self.tick())
        self.b.update(selected_slot=2, hud_item_id=TIGER)
        self.assertEqual(self.tick(), (D, D))
        self.assertFalse(any(k and D in k for k in [self.tick() for _ in range(38)]))
        self.assertTrue(self.plan.done)

    def test_leave_higher_meter_other_routes_and_close_threats_alone(self):
        for option in ("bars", "seals", "missing", "health", "life", "left", "right", "other", "late"):
            self.setUp()
            if option == "bars":
                self.b["gauge_full"] = 2
            if option == "seals":
                self.a["item_candidates"][1]["count"] = 3
            if option == "missing":
                self.b["item_candidates"][2]["id"] = "0x0226"
            if option == "health":
                self.c[36]["hp"] = 33
            if option == "life":
                self.a["lives_with_current"] = 2
            if option == "left":
                self.m[29]["world_x"] = 1420
            if option == "right":
                self.m[32]["mode"] = 3
            if option == "other":
                self.c[38] = actor(5, 38)
            if option == "late":
                self.m[28]["mode"] = 2
            self.assertIsNone(self.tick(), option)
            self.assertIsNone(self.plan.tiger, option)

    def test_book_requires_wall_and_second_call_then_cover_stops_on_ko(self):
        self.plan.tiger = guard = TigerCover(0, "0x0218")
        self.plan.ally, self.plan.called = 26, True
        self.c[36]["role"] = 26
        self.c[28]["hp"] = 310
        self.b.update(selected_slot=3, hud_item_id=BOOK)
        self.assertIsNone(guard.press(1, self.s, self.c, self.m, self.b))
        self.m[28]["world_x"] = 1595
        self.assertEqual(guard.press(2, self.s, self.c, self.m, self.b), D)
        self.b["item_candidates"].pop()
        self.b.update(inventory_slot_count=2, hud_item_id="0x0218", selected_slot=1)
        self.assertEqual(guard.press(3, self.s, self.c, self.m, self.b), 0)
        self.assertTrue(guard.book.done)
        self.c[28] = actor(45, 184)
        self.plan.extra, self.plan.confirmed = 2, True
        follow = lambda f: self.plan.follow(f, self.s, self.c, self.m, (0, 0))
        self.assertEqual(follow(4)[1][0], DOWN)
        self.assertEqual(follow(5)[1][0], DOWN)
        self.assertEqual(follow(6)[1][0], DOWN)
        self.assertEqual(follow(7)[1][0], DOWN | LEFT)
        self.c[36]["role"] = 5
        self.assertFalse(follow(8)[1][0] & B)
        self.c[28]["hp"] = 0
        self.assertIsNone(follow(9))
