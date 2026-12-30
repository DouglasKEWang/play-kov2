"""Boundary cases for the left-hand Sun Quan opening and the late handoff."""
import unittest

if __package__:
    from .live_sun_left import LeftSun
    from .pgm import A, C, D, DOWN, LEFT, RIGHT, UP
else:
    from live_sun_left import LeftSun
    from pgm import A, C, D, DOWN, LEFT, RIGHT, UP


def player(weapon, gauge, *codes):
    return dict(weapon_id_hint=weapon, lives_with_current=1, sprite_index=0, panel_closed=True,
                gauge_full=gauge, inventory_slot_count=len(codes), hud_item_id=codes[0],
                selected_slot=1, hud_item_count=1, item_candidates=[
                    dict(slot=i, id=code, count=1) for i, code in enumerate(codes, 1)])


def foot(x):
    return dict(world_x=x, world_y=200, mode=2, vertical_offset=0)


class LeftOpeningTest(unittest.TestCase):
    def setUp(self):
        self.plan = LeftSun()
        self.one = player("0x024C", 0, "0x022D", "0x0230", "0x0223", "0x023A", "0x0228")
        self.two = player("0x0243", 1, "0x0225", "0x0226")
        self.s = dict(chapter=5, chapter_signal=7, phase_byte=3, section_signal=5,
                      players={1: self.one, 2: self.two}, pause_combat=False,
                      sprites=[(0, 0, 16, 32, 8, 0, 1)])
        self.c = {28: dict(role=9, form=9, hp=1408), 36: dict(role=5, form=5, hp=40),
                  37: dict(role=13, form=13, hp=30)}
        self.m = {28: foot(1600), 36: foot(1510), 37: foot(1490)}
        self.f = 900

    def step(self, keys=(0, 0), busy=False):
        self.f += 1
        answer = self.plan.poll(self.f, self.s, self.c, self.m, keys, busy=busy)
        return answer and answer[1]

    def paid(self):
        # A preselected book must wait for the fan's first confirmed hit.
        self.assertEqual(self.step(), (A, 0))
        self.m[28].update(mode=8, vertical_offset=-10)
        self.assertEqual(self.step()[1], 0)
        self.c[28]["hp"] -= 20
        self.assertEqual(self.step()[1], D)
        self.assertEqual(self.step()[1], 0)
        self.assertFalse(self.plan.paid)
        self.two.update(player("0x0243", 1, "0x0226"))
        self.m[36]["mode"] = 6
        self.step()
        self.m[36]["mode"] = 2
        self.assertEqual(self.plan.paid, {"0x0225"})

    def test_reject_wrong_side_weapon_gauge_or_team(self):
        self.assertIsNone(self.step(busy=True))
        self.assertIsNone(self.step((0, D)))
        for obj, prop, value in ((self.one, "gauge_full", 1), (self.two, "gauge_full", 0),
                                 (self.one, "weapon_id_hint", None), (self.two, "lives_with_current", 2),
                                 (self.m[36], "world_x", 1690), (self.m[37], "world_y", 230),
                                 (self.m[28], "vertical_offset", -1), (self.c[36], "role", 26),
                                 (self.s, "section_signal", 7), (self.s, "pause_combat", True)):
            with self.subTest(prop=prop):
                saved = obj[prop]
                obj[prop] = value
                self.assertIsNone(self.step())
                obj[prop] = saved
        self.c[38] = dict(role=6, hp=20)
        self.assertIsNone(self.step())
        self.assertIsNone(self.plan.start)

    def test_inventory_must_be_complete_and_have_reserve(self):
        for p in (self.one, self.two):
            for item in p["item_candidates"]:
                item["count"] = 0
                self.assertIsNone(self.step())
                item["count"] = 1
        self.two["inventory_slot_count"] += 1
        self.assertIsNone(self.step())

    def test_no_book_without_contact_or_charge(self):
        self.assertEqual(self.step(), (A, 0))
        self.c[28]["hp"] -= 10
        self.assertEqual(self.step()[1], 0)
        self.m[28]["mode"] = 8
        self.two["gauge_full"] = 0
        self.assertFalse(any(self.step()[1] & D for _ in range(4)))

    def test_missing_debit_cancels_followup_without_retry(self):
        self.step()
        self.c[28]["hp"] -= 20
        self.m[28]["mode"] = 8
        self.assertEqual(self.step()[1], D)
        for _ in range(42):
            pair = self.step()
            if pair:
                self.assertFalse((pair[0] | pair[1]) & D)
        self.assertTrue(self.plan.done)
        self.assertFalse(self.plan.paid)

    def test_wait_for_right_edge_touch_and_landing(self):
        self.paid()
        self.m[36]["mode"] = 6
        self.m[28].update(world_x=1820, vertical_offset=-7)
        self.m[37]["world_x"] = 1550
        for _ in range(8):
            self.assertEqual(self.step()[1], 0)
        self.m[28].update(world_x=1790, vertical_offset=0)
        self.assertEqual(self.step()[1], 0)
        self.m[28]["world_x"] = 1820
        self.assertEqual(self.step()[1], LEFT)
        self.assertEqual(self.plan.commands[2][2:], ("46B", RIGHT))
        self.m[37]["mode"] = 8
        self.assertIsNone(self.step())
        self.assertNotIn(2, self.plan.commands)

    def test_interrupted_tap_and_lost_landing_cancel_followup(self):
        self.step()
        self.m[36]["mode"] = 8
        self.assertIsNone(self.step())
        self.assertFalse(self.plan.wheel)
        self.setUp()
        self.paid()
        self.plan.ready.clear()
        self.m[36]["mode"] = 6
        self.m[28].update(world_x=1820, mode=3, vertical_offset=0)
        self.assertEqual(self.step()[1], 0)
        self.assertTrue(self.plan.done)
        self.assertFalse(self.plan.chased)

    def test_no_cao_ren_seal_on_unknown_charge(self):
        self.paid()
        self.plan.xia = self.plan.chased = True
        self.plan.paid.update(("0x0230", "0x0223"))
        self.c[28]["hp"] = 300
        self.one["gauge_full"] = None
        self.assertFalse(self.step()[0] & (C | D))
        self.assertNotIn(1, self.plan.wheel)

    def test_reject_clones_and_unconfirmed_or_wrong_bar(self):
        self.c[29] = dict(role=9, hp=8)
        self.assertIsNone(self.step())
        self.c[29]["hp"] = 0
        self.s["boss"] = dict(name="孙权", slot=None, hp_width=1408, hp_pixels=1408)
        self.assertIsNone(self.step())
        self.s["boss"]["slot"] = 1
        self.paid()
        self.s["boss"]["slot"] = None
        self.assertIsNotNone(self.step())
        self.s["section_signal"] = 7
        self.c[29]["hp"] = 1
        self.assertIsNone(self.step())
        self.assertTrue(self.plan.done)

    def test_no_reentry_on_gap_busy_or_spurious_form(self):
        for reason in ("gap", "busy", "other", "seal", "dead", "swap", "seat"):
            with self.subTest(reason=reason):
                self.setUp()
                self.step()
                if reason == "gap":
                    self.f += 1
                elif reason == "other":
                    self.s["boss"] = dict(name="孙权", slot=2)
                elif reason == "seal":
                    self.c[36]["role"] = 29
                elif reason == "dead":
                    self.c[28]["hp"] = 0
                elif reason == "swap":
                    self.c[37]["form"] = 5
                elif reason == "seat":
                    self.c[39] = dict(role=2, hp=10)
                self.assertIsNone(self.step(busy=reason == "busy"))
                self.assertTrue(self.plan.done)
                self.assertFalse(self.plan.wheel)
                self.assertIsNone(self.step())

    def test_xiahou_reopens_space_without_wasting_a_seal(self):
        self.paid()
        self.plan.paid.add("0x0230")
        self.c[36]["role"] = 29
        self.m[28]["world_x"] = 1850
        self.m[36]["world_x"] = 1845
        self.assertEqual(self.step()[0], LEFT)
        self.m[36]["world_x"] = 1800
        self.assertEqual(self.step()[0], DOWN)
        self.assertEqual(self.plan.commands[1][2], "28B")

    def test_avoidance_requires_ground_or_wake_and_close_lane(self):
        self.paid()
        self.plan.paid.update(("0x0230", "0x023A"))
        self.plan.xia = True
        self.c[36]["role"] = 26
        self.c[28]["hp"] = 180
        self.m[28].update(mode=3, vertical_offset=0)
        self.m[37]["world_y"] = 267
        self.assertEqual(self.step()[0], LEFT | UP)
        self.assertEqual(self.plan.late_down, 0)
        self.assertNotEqual(self.step()[1], LEFT | UP)
        self.m[28]["mode"] = 8
        self.assertEqual(self.step()[0], DOWN)
        self.assertEqual(self.plan.commands[1][2], "236B")

    def test_dual_finish_only_after_cao_ren_returns(self):
        self.paid()
        self.plan.paid.update(("0x0230", "0x023A"))
        self.plan.xia = self.plan.cao = True
        self.c[28]["hp"] = 100
        self.m[36]["mode"] = 1
        self.m[37]["world_x"] = 1595
        self.plan.ready.clear()
        self.assertEqual(self.step(), (0, D))
        self.assertTrue(self.plan.finishing)
        self.m[36]["mode"] = 2
        self.assertEqual(self.step(), (C, 0))
        self.c[28]["hp"] = 0
        self.assertIsNone(self.step())
        self.assertFalse(self.plan.wheel)


if __name__ == "__main__":
    unittest.main()
