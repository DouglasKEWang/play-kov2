"""Never spend a second scroll on the evidence of a key press alone."""
import unittest

if __package__:
    from .live_duo import Controller
    from .live_stern import MILITIA, NAVAL, WU
    from .live_throw import Aim, bag
    from .pgm import A, B, C, D, DOWN, RIGHT, UP
    from .test_live_ship import confrontation
    from .test_live_tactics import body, pack
else:
    from live_duo import Controller
    from live_stern import MILITIA, NAVAL, WU
    from live_throw import Aim, bag
    from pgm import A, B, C, D, DOWN, RIGHT, UP
    from test_live_ship import confrontation
    from test_live_tactics import body, pack


class TestShipReserve(unittest.TestCase):
    def setUp(self):
        self.ai = Controller(recruit_zhang_he=False)
        self.items = self.ai.tactics.items
        self.s, self.c, self.m = confrontation(0, 180, 160, 8, -60)
        self.p = self.s["players"][2]
        self.ids = {2: (11, 13, 1)}
        pack(self.p, (WU, 1), (MILITIA, 1))
        self.items.stern.returned = True

    def options(self, f=1):
        return [a.code for a in self.ai.tactics._options(f, self.s, self.c, self.m, {2})
                if a.code in (WU, MILITIA, NAVAL)]

    def test_a_lone_spear_can_use_preselected_militia_without_a_screen_clip(self):
        self.items.stern.returned = False
        self.c[37]["hp"] = 4
        pack(self.p, (MILITIA, 1), (WU, 1))
        self.assertEqual([MILITIA], self.options())
        for row, key, value in (
                (self.s, "transition", True), (self.s, "second_boss", True),
                (self.c[37], "hp", 9), (self.c[28], "role", 63), (self.c[28], "hp", 177),
                (self.p, "gauge_full", 1), (self.p, "weapon_id_hint", "0x0242"),
                (self.p, "lives_with_current", 2), (self.p, "position_valid", False),
                (self.p, "inventory_slot_count", 1), (self.p, "selected_slot", 2),
                (self.m[28], "mode", 3), (self.m[28], "vertical_offset", -16)):
            old = row.get(key)
            row[key] = value
            self.assertFalse(self.options(), key)
            row[key] = old
        for extra in ("0x022A", "0x021B"):
            pack(self.p, (MILITIA, 1), (extra, 1))
            self.assertFalse(self.options())
        pack(self.p, (WU, 1), (MILITIA, 1))
        self.assertFalse(self.options())
        pack(self.p, (MILITIA, 1), (WU, 1))
        self.c[36] = dict(hp=1)
        self.assertFalse(self.options())
        self.c[36]["hp"] = 0
        first = self.items.stern.choose(self.s, self.c, self.m)
        self.assertEqual(D, self.items.start(1, self.s, self.c, self.ids, first)[0])
        self.items.finish(1, (0, D))
        self.items.observe(2, self.s, self.c, self.m, self.ids, {2})
        self.assertFalse(self.items.stern.intercept)
        pack(self.p, (WU, 1))
        self.items.observe(3, self.s, self.c, self.m, self.ids, {2})
        self.assertTrue(self.items.stern.intercept)
        self.assertFalse(self.options(120))
        self.items.reset()
        self.assertFalse(self.items.stern.intercept)

    def test_boost_during_entry_requires_a_clear_wheel_then_another_check(self):
        self.items.stern.stranded = True
        self.c[37]["hp"] = 8
        self.c[28]["hp"] = 704
        self.p["gauge_full"] = 2
        pack(self.p, ("0x022A", 3), ("0x0225", 1))
        self.m[28] = body(self.m[37]["world_x"]+220, self.m[37]["world_y"]-22, 1, -90)
        ask = lambda menu: self.items.stern.boost(self.s, self.c, self.m, allow_menu=menu)
        self.assertEqual(ask(True).code, "0x0225")
        self.assertIsNone(ask(False))
        self.m[28]["vertical_offset"] = -5
        self.assertIsNone(ask(True))
        pack(self.p, ("0x0225", 1), ("0x022A", 3))
        self.assertEqual(ask(False).code, "0x0225")
        self.m[28]["mode"] = 3
        self.assertIsNone(ask(False))
        self.m[28]["mode"] = 1
        self.c[36] = dict(role=5, hp=16)
        self.assertIsNone(ask(False))

    def test_stale_book_plan_cannot_open_a_wheel_or_press_d_on_zhang_he(self):
        sun = "0x0225"
        self.c[37]["hp"] = 33
        aim = Aim(2, sun, "旧用书请求", 310, (28,))
        for ch, phase, role, form in ((3, 1, 32, 32), (3, 1, 35, 35), (4, 10, 32, 32),
                                      (4, 10, 35, 32), (4, 1, 35, 35)):
            self.s.update(chapter=ch, phase_byte=phase)
            self.c[28].update(role=role, form=form, hp=528)
            for pack_order in (((sun, 1),), ((MILITIA, 1), (sun, 1))):
                pack(self.p, *pack_order)
                self.assertIsNone(self.items.start(5, self.s, self.c, self.ids, aim))
                self.assertIsNone(self.items._press(5, aim, self.ids[2], bag(self.p),
                                                    self.c, self.s))
                self.assertIsNone(self.items.active)
                self.assertIsNone(self.items.request)
                self.items.finish(5, (0, D))
                self.assertFalse(self.items.boosted)
                self.assertIsNone(self.items.pending)

    def test_high_launch_uses_an_already_selected_book_once(self):
        self.items.stern.returned = False
        self.c[37]["hp"], self.c[28]["hp"] = 33, 528
        self.p["gauge_full"] = 1
        self.m[28] = body(self.m[37]["world_x"]-219, self.m[37]["world_y"]+12, 8, -136)
        pack(self.p, ("0x0225", 1), (MILITIA, 1))
        def check():
            return [a for a in self.ai.tactics._options(1, self.s, self.c, self.m, {2})
                    if a.code == "0x0225"]
        self.assertEqual(len(check()), 1)
        for row, key, value in ((self.p, "gauge_full", 2), (self.p, "position_valid", False),
                                (self.c[37], "hp", 40), (self.c[28], "hp", 212),
                                (self.c[28], "role", 63), (self.m[28], "vertical_offset", -18),
                                (self.m[28], "mode", 2), (self.s, "position_suspended", True)):
            old = row.get(key)
            row[key] = value
            self.assertEqual(check(), [], key)
            row[key] = old
        for extra in ("0x022A", "0x021B"):
            pack(self.p, ("0x0225", 1), (extra, 1))
            self.assertEqual(check(), [])
        pack(self.p, (MILITIA, 1), ("0x0225", 1))
        self.assertEqual(check(), [])
        pack(self.p, ("0x0225", 1), (MILITIA, 1))
        aim = check()[0]
        self.assertEqual(self.items.start(1, self.s, self.c, self.ids, aim)[0], D)
        self.items.finish(1, (0, D))
        self.assertTrue(self.items.boosted)
        self.items.cool = 0
        self.items.wait.clear()
        self.assertFalse(check())
        self.assertIsNone(self.items.stern.paid)

    def test_navals_are_reserved_for_a_wounded_boarding_and_a_confirmed_target(self):
        self.c[28]["hp"] = 574
        self.c[37]["hp"] = self.p["hp_pixels"] = 1
        self.p["gauge_full"] = 1
        pack(self.p, (NAVAL, 1), (WU, 1), (MILITIA, 1))
        self.assertEqual([], self.options())
        self.items.stern.stranded = True
        self.assertEqual([NAVAL], self.options())
        for row, key, value in (
                (self.s, "chapter", 5), (self.s, "transition", True), (self.s, "second_boss", True),
                (self.p, "gauge_full", 2), (self.p, "weapon_id_hint", "0x0242"),
                (self.p, "inventory_slot_count", 2), (self.p, "lives_with_current", 2),
                (self.c[28], "form", 36), (self.c[28], "hp", 215), (self.c[37], "hp", 9),
                (self.m[28], "mode", 3), (self.m[28], "world_y", 65)):
            with self.subTest(key=key, value=value):
                saved = row.get(key)
                row[key] = value
                self.assertEqual([], self.options())
                row[key] = saved
        self.c[36] = dict(hp=10)
        self.assertEqual([], self.options())

    def test_use_the_militia_only_after_a_naval_receipt_and_keep_wu_if_available(self):
        self.c[28]["hp"] = 390
        self.items.stern.stranded = True
        pack(self.p, (NAVAL, 1), (MILITIA, 1))
        first = self.items.stern.choose(self.s, self.c, self.m)
        self.assertEqual(NAVAL, first.code)
        self.assertEqual(D, self.items.start(1, self.s, self.c, self.ids, first)[0])
        self.items.finish(1, (0, D))
        self.items.observe(2, self.s, self.c, self.m, self.ids, {2})
        self.assertIsNone(self.items.stern.paid)
        pack(self.p, (MILITIA, 1))
        self.items.observe(4, self.s, self.c, self.m, self.ids, {2})
        self.assertEqual(NAVAL, self.items.stern.paid)
        self.assertEqual([MILITIA], self.options(120))
        self.m[28].update(mode=2, vertical_offset=0)
        self.assertFalse(self.options(120))
        self.m[28]["world_x"] += 148
        self.assertEqual([MILITIA], self.options(120))
        self.m[28].update(mode=8)
        pack(self.p, (MILITIA, 1), (WU, 1))
        self.assertFalse(self.options(120))
        self.c[28]["hp"] = 159
        self.assertEqual([WU], self.options(120))
        self.items.reset()
        self.assertFalse(self.items.stern.stranded)

    def test_last_life_lance_only_and_real_inventory(self):
        self.assertEqual([WU], self.options())
        for row, key, value in (
                (self.s, "chapter", 5), (self.s, "pause_combat", True),
                (self.s, "transition", True), (self.s, "second_boss", True),
                (self.c[37], "hp", 0), (self.c[28], "role", 36), (self.c[28], "hp", 216),
                (self.p, "gauge_full", 1), (self.p, "gauge_full", None),
                (self.p, "weapon_id_hint", "0x0242"), (self.p, "lives_with_current", 2),
                (self.p, "inventory_slot_count", 1), (self.m[28], "mode", 3)):
            with self.subTest(key=key, value=value):
                saved = row.get(key)
                row[key] = value
                self.assertFalse(self.options())
                row[key] = saved
        self.c[36] = dict(hp=1)
        self.assertFalse(self.options())
        self.c[36]["hp"] = 0
        self.items.stern.returned = False
        self.assertFalse(self.options())

    def test_receipt_opens_second_window_and_room_reset_closes_it(self):
        first = self.items.stern.choose(self.s, self.c, self.m)
        self.assertEqual(D, self.items.start(1, self.s, self.c, self.ids, first)[0])
        self.items.finish(1, (0, D))
        self.items.observe(2, self.s, self.c, self.m, self.ids, {2})
        self.assertIsNone(self.items.stern.paid)
        pack(self.p, (MILITIA, 1))
        self.items.observe(4, self.s, self.c, self.m, self.ids, {2})
        self.assertEqual(WU, self.items.stern.paid)
        self.assertFalse(self.options(120))
        self.c[28]["hp"] = 41
        self.assertEqual([MILITIA], self.options(120))
        self.m[28]["world_x"] -= 115
        self.assertFalse(self.options(120))
        self.items.reset()
        self.assertFalse(self.options(140))
        self.assertIsNone(self.items.stern.paid)

    def test_revalidate_owner_and_target_when_pressing_d(self):
        for code in (WU, NAVAL, MILITIA):
            aim = Aim(2, code, "test", 42, (28,))
            self.assertIsNone(self.items._press(8, aim, (5, 5, 1), bag(self.p), self.c))
            self.assertIsNone(self.items._press(9, aim, self.ids[2], {code: 2}, self.c))
        self.c[28]["hp"] = 35
        self.assertIsNone(self.items._press(9, aim, self.ids[2], {MILITIA: 1}, self.c))

    def test_spear_shortens_the_ground_chain_only_when_the_low_pass_is_near(self):
        self.c[28]["hp"] = 275
        self.c[37]["hp"] = 10
        self.m[37]["mode"] = 3
        x, y = self.m[37]["world_x"], self.m[37]["world_y"]
        self.c[30] = dict(role=44, form=44, hp=704)
        self.m[30] = body(x - 210, y + 11, 1, -80)
        reserve = self.items.stern
        reserve.paid = NAVAL

        def early():
            return reserve.low_pass(self.s, self.c, self.m, launching=True)

        self.assertTrue(early())
        for row, key, value in (
                (self.s, "transition", True), (self.s, "chapter", 3),
                (self.p, "gauge_full", 1), (self.p, "position_valid", False),
                (self.p, "lives_with_current", 2), (self.p, "weapon_id_hint", "0x0242"),
                (self.c[37], "hp", 8), (self.c[28], "hp", 215),
                (self.m[28], "mode", 3), (self.m[30], "vertical_offset", -90),
                (self.m[30], "world_y", y + 40), (self.m[30], "world_x", x + 350),
                (self.c[30], "role", 63), (self.c[30], "hp", 0)):
            with self.subTest(key=key, value=value):
                saved = row.get(key)
                row[key] = value
                self.assertFalse(early())
                row[key] = saved
        reserve.paid = None
        self.assertFalse(early())

    def test_landing_escape_requires_an_empty_pad_and_enough_hp(self):
        self.c[28]["hp"] = 237
        self.c[37]["hp"] = 10
        self.c[31] = dict(role=44, form=44, hp=704)
        self.m[31] = body(self.m[37]["world_x"] - 110, self.m[37]["world_y"] + 10, 1, -80)
        self.ai.last_frame = 17
        self.items.stern.paid = NAVAL

        def step(key=0):
            return self.ai._street_recovery(self.s, self.c, self.m, (0, key))[1]

        self.assertEqual(A | B, step())
        for key in (RIGHT | C, A, B, D):
            self.assertEqual(key, step(key))
        self.items.stern.stranded = True
        self.assertNotEqual(A | B, step())
        self.items.stern.stranded = False
        self.c[37]["hp"] = 8
        self.assertNotEqual(A | B, step())
        self.c[37]["hp"] = 10
        self.c[36] = dict(hp=4)
        self.assertNotEqual(A | B, step())

    def test_trail_keeps_loot_from_pulling_player_back(self):
        self.c[28]["hp"] = 0
        self.c[31] = dict(role=44, form=44, hp=704)
        self.m[31] = body(255, 202, 1, -80)
        self.ai.last_frame = 55

        def step(keys=(0, DOWN)):
            return self.ai._street_recovery(self.s, self.c, self.m, keys)

        self.assertEqual((0, DOWN), step())
        self.items.stern.paid = MILITIA
        self.assertEqual((0, RIGHT | C), step((0, RIGHT | C)))
        self.c[37]["hp"] = 5
        self.assertEqual((0, A), step((0, A)))
        self.c[37]["hp"] = 25
        self.assertEqual((0, RIGHT | UP), step())
        self.m[31]["world_x"] = -240
        self.m[37].update(world_x=338, world_y=134)
        self.ai.last_frame = 138
        self.assertEqual((0, 0), step())
        self.s["exit_hint"] = "up"
        self.assertEqual((0, DOWN), step())
        self.s["exit_hint"] = None
        self.ai.last_frame = 296
        self.assertEqual((0, DOWN), step())
