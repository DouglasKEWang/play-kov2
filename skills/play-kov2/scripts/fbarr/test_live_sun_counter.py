"""Synthetic checks for the split-ruler handoff, without a ROM or recorded input."""
import unittest

if __package__:
    from .live_items import FIRE
    from .live_sun_counter import SunCounter
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT
    from .test_live_tactics import body, pack, scene
else:
    from live_items import FIRE
    from live_sun_counter import SunCounter
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT
    from test_live_tactics import body, pack, scene


class SunCounterTest(unittest.TestCase):
    def setUp(self):
        self.ctrl, self.f = SunCounter(), 10
        self.s, self.c, self.m = scene(who=5)
        second, fighters, _ = scene(seat=2)
        self.s.update(chapter=6, chapter_signal=6, phase_byte=8, section_signal=7,
                      enemies=[], sprites=[[0, 0, 32, 48, 3, 1, 1], [0, 0, 32, 48, 4, 1, 2]])
        self.one, self.two = self.s["players"][1], second["players"][2]
        self.s["players"][2] = self.two
        self.one.update(gauge_full=0, weapon_id_hint="0x024C")
        self.two.update(gauge_full=0, weapon_id_hint="0x0243", sprite_index=1)
        pack(self.one, (FIRE, 5), ("0x022D", 2))
        self.c[36]["hp"] = 45
        self.c[37] = dict(fighters[37], hp=17)
        self.c[28] = dict(role=9, form=9, hp=704)
        self.m.update({36: body(900, 210), 37: body(908, 214, 3), 28: body(720, 210, 3)})
        self.sun = self.m[28]

    def tick(self, slots=(28,), gap=1):
        self.f += gap
        order = self.ctrl.poll(self.f, self.s, self.c, self.m, slots)
        return order and order[1:]

    def miss(self):
        keys = self.tick()
        if keys:
            self.assertFalse(keys[0] & (D | C))

    def chase(self):
        self.assertEqual(self.tick(), (D, 0))
        pack(self.one, (FIRE, 4), ("0x022D", 2))
        self.assertEqual(self.tick(), (0, 0))
        self.sun.update(mode=8)
        self.assertEqual(self.tick(), (LEFT, 0))

    def response(self, stage):
        self.chase()
        self.ctrl.stage = stage
        self.m[36].update(world_x=790)
        self.m[37].update(world_x=795, mode=2)
        self.sun.update(mode=3)
        self.tick()
        self.tick()

    def test_turn_first_then_use_once_and_verify_debit(self):
        self.s["sprites"][0][5] = 0
        self.assertEqual(self.tick(), (LEFT, 0))
        self.s["sprites"][0][5] = 1
        self.assertEqual(self.tick(), (D, 0))
        self.sun.update(mode=8)
        for _ in range(35):
            self.assertEqual(self.tick(), (0, 0))
        self.assertIsNone(self.tick())
        self.assertIsNone(self.tick())

    def test_aim_and_inventory_rechecked_after_hit_stop(self):
        for part, key, value in (
            ("sun", "world_x", 950), ("sun", "world_x", 300), ("sun", "world_y", 277),
            ("sun", "vertical_offset", -120), ("one", "sprite_index", None),
            ("one", "sprite_index", 7), ("one", "hud_item_id", "0x022D"),
            ("one", "hud_item_count", 4), ("one", "selected_slot", 2),
            ("one", "panel_closed", False), ("one", "inventory_slot_count", 0),
            ("fan", "mode", 8), ("fan", "vertical_offset", -12),
            ("s", "position_suspended", True), ("s", "pause_combat", True),
        ):
            with self.subTest(part=part, key=key, value=value):
                self.setUp()
                self.s["pause_combat"] = True
                self.miss()
                self.s["pause_combat"] = False
                {"sun": self.sun, "one": self.one, "fan": self.m[36], "s": self.s}[part][key] = value
                self.miss()
        self.setUp()
        self.s["pause_combat"] = True
        self.miss()
        self.s["pause_combat"] = False
        self.s["sprites"][0][5] = 0
        self.miss()

    def test_reject_unconfirmed_stack_and_open_panel(self):
        for key, value in (("selected_slot", 0), ("hud_item_count", 6), ("hud_item_id", "0x022D"),
                           ("inventory_slot_count", 3), ("panel_closed", False), ("open_panel", "items"),
                           ("sprite_index", None), ("weapon_id_hint", "0x024D")):
            with self.subTest(key=key):
                self.setUp()
                self.one[key] = value
                self.miss()

    def test_no_cross_scene_slot_or_roster_reuse(self):
        for reason in ("prompt", "transition", "phase", "partner", "seat", "form", "lost",
                       "both", "other", "gap", "extra", "position", "weapon"):
            with self.subTest(reason=reason):
                self.setUp()
                self.chase()
                slots, gap = (28,), 1
                if reason == "prompt":
                    self.s["prompt"] = "route"
                elif reason == "transition":
                    self.s["transition"] = "scoreboard"
                elif reason == "phase":
                    self.s["phase_byte"] = 4
                elif reason == "partner":
                    self.c[37]["hp"] = 0
                elif reason == "seat":
                    self.c[36]["role"] = 29
                elif reason == "form":
                    self.c[28]["form"] = 22
                elif reason == "lost":
                    slots = ()
                elif reason == "both":
                    slots = (28, 30)
                elif reason == "other":
                    self.c[29], self.m[29] = self.c[28].copy(), self.sun.copy()
                    slots = (29,)
                elif reason == "gap":
                    gap = 2
                elif reason == "extra":
                    self.c[38] = dict(hp=50)
                elif reason == "position":
                    self.sun["world_x"] = None
                else:
                    self.two["weapon_id_hint"] = "0x024D"
                self.assertIsNone(self.tick(slots, gap))
                self.assertIsNone(self.tick())

    def test_opening_and_pursuit_have_bounded_lifetimes(self):
        self.m[36].update(mode=3)
        self.assertEqual(self.tick(), (0, 0))
        self.ctrl.enter = self.f - 329
        self.assertEqual(self.tick(), (0, 0))
        self.assertIsNone(self.tick())
        self.setUp()
        self.chase()
        self.ctrl.enter = self.f - 4799
        self.assertIsNotNone(self.tick())
        self.assertIsNone(self.tick())

    def test_interrupt_while_waiting_for_the_first_shot(self):
        self.s["pause_combat"] = True
        self.miss()
        self.ctrl.enter = self.f - 330
        self.s["pause_combat"] = False
        self.assertIsNone(self.tick())
        self.assertIsNone(self.tick())

    def test_fire_rechecks_suspended_or_airborne_positions(self):
        for part, key, value in (
            ("s", "position_suspended", True), ("s", "pause_combat", True),
            ("one", "weapon_id_hint", None), ("one", "inventory_slot_count", 3),
            ("fan", "vertical_offset", -25), ("fan", "mode", 8),
            ("sun", "world_y", 320), ("sun", "world_x", 1250),
            ("sun", "vertical_offset", -90),
        ):
            with self.subTest(part=part, key=key):
                self.setUp()
                self.response("fire")
                {"sun": self.sun, "one": self.one, "fan": self.m[36], "s": self.s}[part][key] = value
                self.miss()

    def test_second_throw_needs_new_count_and_never_holds_d(self):
        self.response("fire")
        self.assertEqual(self.tick(), (D, LEFT | C))
        for _ in range(50):
            self.miss()
        for key, value in (("hud_item_id", "0x022D"), ("hud_item_count", 5),
                           ("selected_slot", 2), ("sprite_index", None), ("panel_closed", False)):
            with self.subTest(key=key):
                self.setUp()
                self.response("fire")
                self.one[key] = value
                self.miss()

    def test_unchanged_stock_never_rearms_but_a_confirmed_debit_can(self):
        self.response("fire")
        self.assertEqual(self.tick()[0], D)
        self.m[36]["mode"] = 3
        for _ in range(44):
            self.miss()
        self.m[36]["mode"] = 2
        pack(self.one, (FIRE, 3), ("0x022D", 2))
        self.assertEqual(self.tick()[0], D)
        self.assertEqual(self.tick()[0], 0)

    def test_each_seat_releases_on_hit(self):
        self.response("guard")
        self.assertEqual(self.tick(), (LEFT | C, LEFT | C))
        self.m[36].update(mode=8)
        self.assertEqual(self.tick(), (0, LEFT | C))
        self.m[37].update(mode=8)
        self.assertEqual(self.tick(), (0, 0))

    def test_low_hp_uses_a_not_an_unconfirmed_escape(self):
        for hp, expected in ((9, A | B), (8, A), (4, A), (1, A)):
            with self.subTest(hp=hp):
                self.setUp()
                self.response("corner")
                self.c[36]["hp"] = hp
                self.assertEqual(self.tick(), (expected, DOWN))

    def test_confirmed_airborne_target_then_tap_only_at_close_range(self):
        self.response("follow")
        self.c[28]["hp"] = 24
        self.sun.update(mode=8)
        self.assertEqual(self.tick(), (LEFT | A, DOWN))
        self.setUp()
        self.response("follow")
        self.c[28]["hp"] = 24
        self.sun.update(mode=8, world_x=380)
        self.assertEqual(self.tick(), (LEFT, LEFT))


if __name__ == "__main__":
    unittest.main()
