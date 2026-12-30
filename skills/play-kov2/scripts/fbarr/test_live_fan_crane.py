"""Isolated Wu-route tests with live observations and no emulator."""
import unittest

if __package__:
    from .live_fan_crane import FanCrane, WATER, _JumpStrike, _Lure
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
else:
    from live_fan_crane import FanCrane, WATER, _JumpStrike, _Lure
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP


def body(x, y, mode=2, z=0):
    return dict(world_x=x, world_y=y, mode=mode, vertical_offset=z)


class FanCraneTests(unittest.TestCase):
    def setUp(self):
        self.p = dict(character_id=5, lives_with_current=1, weapon_id_hint="0x024C",
                      hp_pixels=41, position_valid=True, center_x=120, lane_y=160,
                      gauge_full=0, panel_closed=True, inventory_slot_count=0, item_candidates=[])
        self.s = dict(chapter=6, chapter_signal=6, phase_byte=2, section_signal=4,
                      players={1: self.p}, camera=dict(x=1280, y=20), pause_combat=False,
                      timer_hint=80, enemies=[], sprites=[])
        self.c = {36: dict(role=5, form=5, hp=41), 29: dict(role=44, form=44, hp=314)}
        self.me, self.crane = body(1400, 180), body(1325, 164, 8, -85)
        self.m = {36: self.me, 29: self.crane}
        self.ctrl = FanCrane()
        self.frame = 0

    def key(self, *, busy=False):
        order = self.ctrl.poll(self.frame, self.s, self.c, self.m, busy=busy)
        self.frame += 1
        return order[0] if order else None

    def water(self, count):
        self.p.update(inventory_slot_count=1, item_candidates=[dict(slot=1, id=WATER, count=count)],
                      selected_slot=1, hud_item_id=WATER, hud_item_count=count)

    def test_only_one_living_normal_fan_and_a_known_fight(self):
        self.assertIsNone(self.key(busy=True))
        for patch in (dict(transition=True), dict(phase_byte=8), dict(section_signal=3),
                      dict(boss=dict(name="曹操")), dict(second_boss=True), dict(players={2: self.p})):
            with self.subTest(patch=patch):
                self.assertIsNone(self.ctrl.poll(0, dict(self.s, **patch), self.c, self.m))
        for extra in (37, 38, 39):
            self.c[extra] = dict(hp=1)
            self.assertIsNone(self.key())
            del self.c[extra]
        self.p["weapon_id_hint"] = "0x024D"
        self.assertIsNone(self.key())

    def test_escort_precedes_the_crane_even_before_the_banner(self):
        self.c[28], self.m[28] = dict(role=65, form=65, hp=120), body(2000, 170)
        self.me.update(world_x=1914, world_y=236)
        self.assertEqual(self.key(), LEFT | UP)
        self.me["world_y"] = 170
        self.assertEqual(self.key(), DOWN)  # Start the fan sweep, not a jump.
        self.c[28]["role"] = self.c[28]["form"] = 67
        self.assertIsNone(self.key())

    def test_exactly_one_water_at_safe_range_and_one_use_edge(self):
        self.c[29]["hp"] = 60
        self.water(1)
        self.crane.update(world_x=1238, world_y=222)
        self.key()
        self.assertIsNone(self.ctrl.wheel)
        self.crane["world_x"] -= 1
        self.assertEqual(self.key(), 0)
        self.assertIsNotNone(self.ctrl.wheel)
        self.p["hud_item_count"] = 2
        self.assertNotEqual(self.key(), D)
        self.p["hud_item_count"] = 1
        self.assertEqual(self.key(), D)
        self.assertNotEqual(self.key(), D)
        self.p.update(inventory_slot_count=0, item_candidates=[])
        self.assertEqual(self.key(), 0)
        self.assertIsNone(self.ctrl.wheel)

    def test_no_drink_with_an_unsafe_or_uncertain_stack(self):
        self.c[29]["hp"] = 60
        self.crane.update(world_x=1170)
        self.water(2)
        self.key()
        self.assertFalse(self.ctrl.drink)
        self.water(1)
        for patch in (dict(inventory_slot_count=2), dict(gauge_full=1), dict(position_valid=False)):
            with self.subTest(patch=patch):
                ctrl = FanCrane()
                ctrl.poll(0, dict(self.s, players={1: dict(self.p, **patch)}), self.c, self.m)
                self.assertFalse(ctrl.drink)
                self.assertIsNone(ctrl.air)
        self.crane["mode"] = 3
        self.key()
        self.assertFalse(self.ctrl.drink)

    def test_jump_attack_waits_for_height_and_swings_once(self):
        self.assertEqual(self.key(), B)
        self.key()
        self.me["vertical_offset"] = -55
        self.assertEqual(self.key(), 0)
        self.me["vertical_offset"] = -56
        self.assertEqual(self.key(), A)
        for _ in range(5):
            self.key()
        self.assertEqual(self.key(), 0)
        self.me["vertical_offset"] = 0
        self.crane.update(mode=3, vertical_offset=-70)
        self.assertEqual(self.key(), LEFT | C)

    def test_pause_suppresses_both_jump_and_swing_without_using_the_strike(self):
        self.assertEqual(self.key(), B)
        self.s["pause_combat"] = True
        self.me["vertical_offset"] = -8
        self.assertEqual(self.key(), 0)
        self.me["vertical_offset"] = -57
        self.assertEqual(self.key(), 0)
        self.s["pause_combat"] = False
        self.assertEqual(self.key(), A)

    def test_jump_closes_lane_and_damage_refreshes_the_timeout(self):
        jump = _JumpStrike(0, 41)

        def act(age, hp, dx=-100, dy=-20):
            return jump.poll(age, self.s, self.me, self.crane, dx, dy, hp, 41)

        self.assertEqual(act(0, 314)[0], LEFT | UP)
        self.assertEqual(act(200, 274, dy=0)[0], LEFT)
        self.assertIsNotNone(act(400, 274))
        self.assertIsNone(act(401, 274))

    def test_damage_ends_jump_and_a_meter_edge_starts_luring(self):
        self.s["tomb_lightning"] = 0
        self.assertEqual(self.key(), B)
        self.me["mode"] = 8
        self.c[36]["hp"] -= 8
        self.assertEqual(self.key(), 0)
        self.me["mode"] = 2
        self.assertEqual(self.key(), UP)
        self.s["tomb_lightning"] = 100
        self.assertEqual(self.key(), 0)
        self.assertIsNone(self.ctrl.air)
        self.p["gauge_full"] = 1
        self.key()
        self.assertIsNone(self.ctrl.lure)

    def test_lure_needs_a_fresh_trigger_and_stops_without_damage(self):
        lure = _Lure(0)
        self.me["world_y"] = 164

        def act(age, meter):
            self.s["tomb_lightning"] = meter
            return lure.poll(age, self.s, self.p, self.me, -10, 314)

        self.assertEqual(act(0, 100)[0], LEFT | C)
        self.assertEqual(act(1, 0)[0], LEFT | C)
        self.assertEqual(act(2, 100)[0], 0)
        self.assertEqual(act(43, 59)[0], DOWN)
        self.me["world_y"] = 206
        self.assertEqual(act(44, 58)[0], 0)
        self.assertIsNone(act(501, 0))

    def mark(self, lift=0):
        self.s["sprites"] = [(104, 91 - lift, 32, 19, 7, 0, 0x5E38F7)]

    def retreat(self):
        self.c[29]["hp"] = 1
        self.crane.update(mode=1, vertical_offset=-85)
        self.s["timer_hint"] = 8
        self.mark()

    def test_retreat_requires_clear_screen_and_departing_crane(self):
        self.retreat()
        for patch in (dict(timer_hint=12), dict(enemies=[{}]), dict(hit_lanes=[{}]),
                      dict(boss=dict(name="左慈")), dict(edge_attacks=[{}])):
            self.assertIsNone(self.ctrl.poll(0, dict(self.s, **patch), self.c, self.m))
        self.crane["vertical_offset"] = -12
        self.assertIsNone(self.key())
        self.crane["vertical_offset"] = -85
        self.assertEqual(self.key(), RIGHT | DOWN)

    def test_retreat_waits_for_the_hidden_escort_to_stop(self):
        self.retreat()
        self.c[28], self.m[28] = dict(role=65, form=65, hp=120), body(1390, 190)
        for _ in range(12):
            self.assertIsNone(self.key())
        self.m[28]["world_x"] += 1
        for _ in range(12):
            self.assertIsNone(self.key())
        self.assertEqual(self.key(), RIGHT | DOWN)

    def test_marked_exit_reverses_only_the_axis_that_moves_the_wrong_way(self):
        self.retreat()
        self.s["timer_hint"] = 3
        self.me["world_y"] = 157
        for _ in range(10):
            self.assertEqual(self.key(), RIGHT | DOWN)
            self.me["world_x"] -= 1
            self.me["world_y"] += 1
        self.assertEqual(self.key(), LEFT | DOWN)
        self.s["sprites"] = []
        self.assertEqual(self.key(), RIGHT | DOWN)

    def test_refill_only_after_food_and_only_for_confirmed_empty_seal(self):
        self.retreat()
        self.s.update(drops=[dict(kind="seal_refill", center_x=120, lane_y=160)])
        self.p.update(inventory_slot_count=1, spent_seals=[dict(slot=1, id="0x0230", count=0)])
        self.assertNotIn(self.key(), (A, B))
        self.c[36]["hp"] += 38
        self.assertEqual(self.key(), A)
        self.p.update(spent_seals=[], item_candidates=[dict(slot=1, id="0x0230", count=1)])
        for _ in range(6):
            self.assertEqual(self.key(), RIGHT | DOWN)
        self.p.update(item_candidates=[])
        self.assertEqual(self.key(), RIGHT | DOWN)

    def test_clock_runs_short_before_refill(self):
        self.retreat()
        self.s.update(timer_hint=5, drops=[dict(kind="seal_refill", center_x=90, lane_y=160)])
        self.p.update(inventory_slot_count=1, spent_seals=[dict(slot=1, id="0x0230", count=0)])
        self.c[36]["hp"] = 79
        self.assertEqual(self.key(), RIGHT | DOWN)

    def test_mark_lifts_out_of_view_during_jump_then_swaps_pickup_on_landing(self):
        self.retreat()
        self.s["drops"] = [dict(kind="food", observed_heal_pixels=38, center_x=120, lane_y=160)]
        self.assertEqual(self.key(), A)
        for lift in (8, 56, 8):
            self.me["vertical_offset"] = -lift
            self.mark(lift)
            self.assertEqual(self.key(), 0)
        self.me["vertical_offset"] = 0
        self.mark()
        self.assertEqual({0, B}, {self.key() for _ in range(4)})
        self.s["sprites"] = []
        self.assertEqual({0, A}, {self.key() for _ in range(4)})
        self.c[36]["hp"] += 38
        self.assertEqual(self.key(), RIGHT | DOWN)


if __name__ == "__main__":
    unittest.main()
