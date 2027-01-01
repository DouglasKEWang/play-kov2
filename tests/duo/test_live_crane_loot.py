"""Post-crane supplies are optional. Never hold a live battle for a drop."""
import unittest

if __package__:
    from .live_crane_loot import CraneLoot
    from .live_duo import Controller
    from .pgm import A, DOWN, LEFT, RIGHT, UP
    from .test_live_tactics import body, pack
    from .test_live_tomb_pair import after_crane
else:
    from live_crane_loot import CraneLoot
    from live_duo import Controller
    from pgm import A, DOWN, LEFT, RIGHT, UP
    from test_live_tactics import body, pack
    from test_live_tomb_pair import after_crane


def rest():
    s, c, m = after_crane()
    p = s["players"]
    s.update(timer_hint=9, camera=dict(x=1500, y=18), drops=[
        dict(kind="food", observed_heal_pixels=38, center_x=258, lane_y=174),
        dict(kind="seal_refill", center_x=75, lane_y=209),
        dict(kind="inventory", item_id="0x022D", center_x=160, lane_y=163)])
    p[1].update(weapon_id_hint="0x024D", center_x=196)
    p[2].update(center_x=195)
    pack(p[1], ("0x0230", 1), ("0x0262", 1), ("0x022D", 1))
    pack(p[2], ("0x023A", 1))
    c[36]["hp"], c[37]["hp"] = 112, 45
    m[28] = body(2078, 210, 1, -110)
    return s, c, m


class CraneLootTests(unittest.TestCase):
    @staticmethod
    def combined():
        s, c, m = rest()
        pack(s["players"][1], ("0x0230", 1), ("0x023A", 3))
        pack(s["players"][2], ("0x0225", 1))
        c[36]["hp"], c[37]["hp"] = 58, 16
        c[34], m[34] = dict(role=56, form=56, hp=61), body(1188, 184)
        m[36], m[37] = body(1710, 166), body(1640, 175)
        return s, c, m

    def test_single_seal_holder_does_not_leave_before_food_appears(self):
        s, c, m = self.combined()
        pack(s["players"][1], ("0x023A", 1))
        c[36]["hp"], c[37]["hp"] = 9, 22
        c[32], m[32] = dict(role=48, form=48, hp=10), body(1721, 195, 8, -67)
        m[34] = body(1885, 200, 8, 0)
        m[36], m[37] = body(1914, 220), body(1900, 225)
        s.update(timer_hint=66, boss=dict(name="左慈"))
        actor = CraneLoot()
        for f in range(12):
            self.assertIsNone(actor.poll(f, s, c, m))
        self.assertEqual(actor.poll(12, s, c, m)[1:], (0, 0))
        s.update(timer_hint=10, boss=None)
        self.assertEqual(actor.poll(13, s, c, m)[1:], (LEFT | UP, 0))
        c[36]["hp"] = 47
        self.assertEqual(actor.poll(14, s, c, m)[1:], (LEFT | DOWN, 0))
        pack(s["players"][1], ("0x023A", 2))
        self.assertIsNone(actor.poll(15, s, c, m))
        self.assertTrue(actor.done)

    def test_bridge_damage_animation_must_remain_inert_and_off_the_enemy_list(self):
        s, c, m = self.combined()
        c[32], m[32] = dict(role=48, form=48, hp=10), body(1721, 195, 8, -67)
        m[34] = body(1885, 200, 8, 0)
        actor = CraneLoot()
        for f in range(20):
            m[32]["world_x"] += 1
            self.assertIsNone(actor.poll(f, s, c, m))
        s["edge_attacks"] = [dict(slot=5)]
        for f in range(20, 50):
            self.assertIsNone(actor.poll(f, s, c, m))

    def test_two_seals_on_fan_keep_spear_inside_until_both_are_credited(self):
        s, c, m = self.combined()
        at = CraneLoot()
        for f in range(12):
            self.assertIsNone(at.poll(f, s, c, m))
        self.assertEqual(at.poll(12, s, c, m)[1:], (LEFT | DOWN, RIGHT | DOWN))
        m[36], m[37] = body(1575, 227), body(1758, 192)
        self.assertEqual(at.poll(13, s, c, m)[1:], (A, A))
        self.assertEqual(at.poll(14, s, c, m)[1:], (0, 0))
        c[37]["hp"] += 38
        pack(s["players"][1], ("0x0230", 2), ("0x023A", 3))
        self.assertIsNotNone(at.poll(15, s, c, m))
        self.assertFalse(at.done)
        pack(s["players"][1], ("0x0230", 2), ("0x023A", 4))
        self.assertIsNone(at.poll(16, s, c, m))
        self.assertTrue(at.done)

    def test_combined_refill_never_ignores_a_visible_or_moving_bridge_soldier(self):
        s, c, m = self.combined()
        at = CraneLoot()
        for f in range(15):
            m[34]["world_x"] += 1
            self.assertIsNone(at.poll(f, s, c, m))
        m[34]["world_x"] = 1560
        for f in range(15, 30):
            self.assertIsNone(at.poll(f, s, c, m))
        c[34]["hp"] = 0
        self.assertIsNone(at.poll(30, dict(s, timer_hint=3), c, m))
        self.assertIsNone(at.poll(31, dict(s, enemies=[dict(slot=7)]), c, m))

    def test_wounded_double_holder_eats_first_and_does_not_chase_invisible_order_forever(self):
        s, c, m = self.combined()
        c[34]["hp"] = 0
        c[36]["hp"] = 8
        at = CraneLoot()
        self.assertEqual(at.poll(1, s, c, m)[1:], (RIGHT | DOWN, 0))
        c[36]["hp"] += 38
        self.assertEqual(at.poll(2, s, c, m)[1:], (LEFT | DOWN, 0))
        m[36] = body(1575, 227)
        s["drops"] = []
        for f in range(3, 317):
            self.assertEqual(at.poll(f, s, c, m)[1:], (0, 0))
        self.assertIsNone(at.poll(317, s, c, m))

    def test_same_food_and_refill_owner_changes_target_on_actual_heal(self):
        s, c, m = rest()
        at = CraneLoot()
        self.assertEqual(at.poll(10, s, c, m)[1:], (LEFT | UP, RIGHT))
        s["players"][2]["center_x"] = 258
        at.poll(11, s, c, m)
        self.assertEqual(at.poll(12, s, c, m)[2], A)
        c[37]["hp"] += 38
        self.assertEqual(at.poll(13, s, c, m)[2], LEFT | DOWN)
        pack(s["players"][2], ("0x023A", 2))
        self.assertIsNone(at.poll(14, s, c, m))
        self.assertIsNone(at.poll(15, s, c, m))

    def test_sword_keeps_the_post_battle_meal_separate(self):
        s, c, m = rest()
        s["players"][1]["weapon_id_hint"] = "0x0262"
        pack(s["players"][1], ("0x0230", 1), ("0x022D", 1))
        self.assertEqual(CraneLoot().poll(10, s, c, m)[1:], (LEFT | UP, RIGHT))
        s["section_signal"] = 4
        self.assertIsNone(CraneLoot().poll(10, s, c, m))

    def test_use_other_seat_when_health_or_seal_counts_change(self):
        s, c, m = rest()
        c[36]["hp"] = 9
        self.assertEqual(CraneLoot().poll(22, s, c, m)[1:], (RIGHT, LEFT | DOWN))
        pack(s["players"][2], ("0x023A", 2))
        c[36]["hp"] = 112
        self.assertEqual(CraneLoot().poll(23, s, c, m)[1:], (LEFT | DOWN, RIGHT))

    def test_shift_with_camera_without_attacking_an_invisible_order(self):
        s, c, m = rest()
        at = CraneLoot()
        s["drops"] = s["drops"][1:2]
        self.assertEqual(at.poll(3, s, c, m)[2], LEFT | DOWN)
        s.update(camera=dict(x=1380, y=53), drops=[])
        self.assertEqual(at.poll(4, s, c, m)[2], 0)
        s["camera"]["x"] = 1400
        self.assertEqual(at.poll(5, s, c, m)[2], LEFT)
        self.assertEqual(at.poll(7, s, c, m)[2], 0)

    def test_only_one_stationary_leftover_can_be_ignored_after_the_clock_starts(self):
        s, c, m = rest()
        at = CraneLoot()
        c[29], m[29] = dict(role=65, form=65, hp=85), body(1758, 247)
        for frame in range(12):
            self.assertIsNone(at.poll(frame, s, c, m))
        self.assertIsNotNone(at.poll(12, s, c, m))
        m[29]["world_x"] -= 1
        self.assertIsNone(at.poll(13, s, c, m))
        m[29]["mode"] = 3
        self.assertIsNone(at.poll(14, s, c, m))
        m[29]["mode"] = 2
        s.update(enemies=[dict(slot=2)])
        self.assertIsNone(at.poll(15, s, c, m))

    def test_no_hold_when_fight_is_live_or_uncertain(self):
        for field, value in (("chapter", 5), ("phase_byte", 8), ("section_signal", 4),
                             ("enemies", [{}]), ("edge_attacks", [{}]), ("second_boss", {"name": "曹操"}),
                             ("pause_combat", True), ("timer_hint", 3), ("transition", True)):
            s, c, m = rest()
            self.assertIsNone(CraneLoot().poll(44, dict(s, **{field: value}), c, m))
        for field, value in (("open_panel", True), ("weapon_id_hint", "0x024C"),
                             ("position_valid", False), ("inventory_slot_count", 8)):
            s, c, m = rest()
            s["players"][1][field] = value
            self.assertIsNone(CraneLoot().poll(44, s, c, m))
        s, c, m = rest()
        c[28]["hp"] = 5
        self.assertIsNone(CraneLoot().poll(44, s, c, m))
        c[28]["hp"] = 1
        m[28] = body(1680, 174, 2, -85)
        self.assertIsNone(CraneLoot().poll(44, s, c, m))
        s, c, m = after_crane(2)
        self.assertIsNone(CraneLoot().poll(44, s, c, m))

    def test_limited_wait_for_banner_and_missing_drops(self):
        s, c, m = rest()
        at = CraneLoot()
        s.update(timer_hint=46, boss=dict(name="左慈"), drops=[])
        for f in range(74):
            self.assertEqual(at.poll(f, s, c, m)[1:], (0, 0))
        self.assertIsNone(at.poll(74, s, c, m))
        s.update(timer_hint=10, boss=None)
        for f in range(75, 431):
            self.assertEqual(at.poll(f, s, c, m)[1:], (0, 0))
        self.assertIsNone(at.poll(431, s, c, m))

    def test_controller_uses_both_seats_in_tomb_only(self):
        s, c, m = rest()
        controller = Controller(side="wu", recruit_zhang_he=False)
        self.assertEqual(controller.decide(1200, s, c, m), (LEFT | UP, RIGHT))
        self.assertIn("补给", controller.label)
