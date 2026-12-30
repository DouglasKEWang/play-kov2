"""Nanjun group defense: inputs are gated by actors, projectiles and live inventory."""
import unittest

if __package__:
    from .live_upper_pair import PalacePair, UpperStreet, UpperDoor
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
else:
    from live_upper_pair import PalacePair, UpperStreet, UpperDoor
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP


def foot(x, y, mode=2):
    return dict(world_x=x, world_y=y, mode=mode, vertical_offset=0)


def hero(weapon, bars=0):
    return dict(lives_with_current=1, weapon_id_hint=weapon, panel_closed=True,
                gauge_full=bars, inventory_slot_count=0)


class Base(unittest.TestCase):
    def setUp(self):
        self.one, self.two = hero("0x024C"), hero("0x0243")
        self.state = dict(chapter=5, chapter_signal=7, phase_byte=1, section_signal=3,
                          players={1: self.one, 2: self.two}, pause_combat=False,
                          camera=dict(x=1200, y=171), sprites=[])
        self.c = {36: dict(role=5, form=5, hp=10), 37: dict(role=13, form=13, hp=40)}
        self.m = {36: foot(1485, 303), 37: foot(1486, 308)}
        self.f = 100

    def call(self, first=0, second=0, **kw):
        self.f += 1
        return self.plan.poll(self.f, self.state, self.c, self.m, (first, second), **kw)

    def enemy(self, k, r, x, y, action=2):
        self.c[k] = dict(role=r, hp=36)
        self.m[k] = foot(x, y, action)


class Street(Base):
    def setUp(self):
        super().setUp()
        self.plan = UpperStreet()

    def birds(self, dx=25, dy=-31):
        self.enemy(28, 70, 1350, 290)
        self.enemy(29, 70, 1510, 312)
        self.state["sprites"] = [(277 + dx, 128 + dy, 16, 12, 5, 0, 0x5E1B38)]

    def attack(self):
        self.one["gauge_full"] = 1
        self.birds()
        for key in [UP] + [DOWN] * 5:
            self.assertIsNone(self.call(key))
        return self.call(DOWN)

    def test_fan_interrupts_second_guard_opening_wheel(self):
        self.enemy(28, 53, 1465, 300, 3)
        self.enemy(29, 58, 1337, 290)
        self.assertIsNone(self.call(LEFT | C))
        self.enemy(30, 58, 1341, 288)
        self.assertIsNone(self.call(C))
        self.c[36]["hp"] = 25
        self.assertIsNone(self.call(LEFT | C))
        self.c[36]["hp"] = 10
        masks = [self.call(LEFT | C, A)[1] for _ in range(10)]
        self.assertEqual(masks[0], (DOWN, A))
        self.assertIn((LEFT | A, A), masks)
        self.assertFalse(any(a & (B | C | D) for a, _ in masks))

    def test_flame_does_not_trigger_in_any_crowd(self):
        for k in range(28, 31):
            self.enemy(k, 58, 1450, 300, 3)
        self.assertIsNone(self.call(LEFT | C))

    def test_confirmation_requires_both_charge_and_effect(self):
        name, masks = self.attack()
        self.assertIn("八阵图", name)
        self.assertIn("大鹏展翅", name)
        self.assertEqual(masks, (B, DOWN))
        self.assertFalse(self.plan.confirmed)
        self.state["effects"] = {"bagua": {"stone_ticks": 350}}
        self.call()
        self.assertFalse(self.plan.confirmed)
        self.one["gauge_full"] = 0
        self.call()
        self.assertTrue(self.plan.confirmed)
        self.assertIn(UP | A, [self.call()[1][1] for _ in range(6)])

    def test_no_charge_may_jump_but_cannot_cast(self):
        self.birds()
        self.assertEqual(self.call()[1][0], B)
        self.assertIsNone(self.plan.spell)
        self.m[36]["mode"] = 8
        self.assertEqual(self.call(LEFT)[1][0], LEFT)
        self.assertNotIn(1, self.plan.actions)

    def test_no_unintentional_reserved_special(self):
        self.birds()
        self.one["gauge_full"] = 1
        for key in [UP, RIGHT] + 7 * [DOWN]:
            self.assertIsNone(self.call(key))
        self.c[29]["hp"] = 0
        for key in [UP] + 6 * [DOWN]:
            self.assertIsNone(self.call(key))
        self.assertIsNone(self.plan.spell)

    def test_false_projectiles(self):
        self.birds()
        for sprite in ((285, 90, 16, 12, 6, 0, 0x5E1B38),
                       (285, 90, 32, 12, 5, 0, 0x5E1B38),
                       (285, 90, 16, 12, 5, 0, 0x5E1B39),
                       (285, 20, 16, 12, 5, 0, 0x5E1B38)):
            self.state["sprites"] = [sprite]
            self.assertIsNone(self.call())
        self.birds()
        self.state["camera"] = {}
        self.assertIsNone(self.call())

    def test_rear_and_final_shots(self):
        self.birds(-50)
        self.call()
        self.c[28]["hp"] = self.c[29]["hp"] = 0
        self.assertIsNone(self.call())
        self.state["sprites"] = [(424, 98, 16, 12, 5, 0, 0x5E1B55)]
        self.one["gauge_full"] = 1
        self.assertIsNone(self.call())
        self.one["gauge_full"] = 0
        keys = [self.call(0, LEFT)[1] for _ in range(20)]
        self.assertEqual(keys, [(B, LEFT)] * 3 + [(RIGHT, LEFT)] * 17)
        self.assertIsNone(self.call())

    def test_gaps_interrupt_pending_moves(self):
        self.attack()
        self.assertIsNone(self.call(busy=True))
        self.state["sprites"] = []
        self.assertIsNone(self.call())
        self.assertIsNone(self.plan.spell)
        self.birds()
        self.one.update(gauge_full=0, open_panel="items")
        self.assertIsNone(self.call())
        self.one["open_panel"] = None
        self.assertIsNone(self.call(D))
        self.assertIsNone(self.call(0, D))
        self.state["boss"] = {"hp": 1}
        self.assertIsNone(self.call())
        self.state["boss"] = None
        self.c[38] = dict(hp=1)
        self.assertIsNone(self.call())
        del self.c[38]
        self.state["players"].pop(2)
        self.assertIsNone(self.call())

class UpperEntry(Base):
    def setUp(self):
        super().setUp()
        self.plan = UpperDoor()
        self.m.update({36: foot(1831, 247), 37: foot(1912, 265)})

    def arrow(self):
        self.state["sprites"] = [(677, 3, 48, 49, 7, 2, 0x56819A)]

    def snake_room(self):
        self.state["phase_byte"] = 2
        self.m.update({36: foot(192, 177), 37: foot(194, 185)})
        self.enemy(28, 72, 3, 195)
        self.enemy(34, 56, 284, 210)
        self.one.update(inventory_slot_count=1, selected_slot=1,
                        hud_item_id="0x022D", hud_item_count=6,
                        item_candidates=[dict(slot=1, id="0x022D", count=6)])

    def test_arrow_required_both_feet_independent(self):
        self.assertIsNone(self.call())
        self.arrow()
        self.assertEqual(self.call()[1], (DOWN | RIGHT, UP))
        self.state["sprites"] = []
        self.m[36]["world_y"] = 278
        self.m[37]["world_x"] = 2047
        self.assertEqual(self.call(0, A)[1], (RIGHT, A))
        self.f += 2
        self.assertIsNone(self.call())

    def test_sign_never_supersedes_combat(self):
        self.arrow()
        self.enemy(28, 70, 1770, 247)
        self.assertIsNone(self.call())
        self.c.pop(28)
        self.one["lives_with_current"] = 2
        self.assertIsNone(self.call())
        self.one["lives_with_current"] = 1
        self.two["weapon_id_hint"] = "0x024C"
        self.assertIsNone(self.call())
        self.two["weapon_id_hint"] = "0x0243"
        self.c[36]["hp"] = 44
        self.assertIsNone(self.call())
        self.c[36]["hp"] = 27
        self.c[37]["role"] = 2
        self.assertIsNone(self.call())

    def test_arrow_cannot_be_reused_after_a_team_change_or_interrupt(self):
        for event in ('busy', 'other_item', 'weapon', 'missing', 'third', 'safer'):
            with self.subTest(event=event):
                self.setUp()
                self.arrow()
                self.assertIsNotNone(self.call())
                self.state["sprites"] = []
                if event == 'weapon':
                    self.two['weapon_id_hint'] = '0x0261'
                elif event == 'missing':
                    self.state["players"].pop(1)
                elif event == 'third':
                    self.state["players"][3] = self.two.copy()
                elif event == 'safer':
                    self.c[36]["hp"] = 90
                self.assertIsNone(self.call(D if event == 'other_item' else 0, busy=event == 'busy'))
                self.state["players"] = {1: self.one, 2: self.two}
                self.two['weapon_id_hint'] = '0x0243'
                self.c[36]["hp"] = 10
                self.assertIsNone(self.call())

    def test_last_snake_or_feet_can_change_before_throw(self):
        for event in ("gone", "jump", "lift"):
            with self.subTest(event=event):
                self.setUp()
                self.snake_room()
                self.call()
                if event == 'gone':
                    self.c[28]["hp"] = 0
                elif event == 'jump':
                    self.m[36]["mode"] = 6
                else:
                    self.m[36]["vertical_offset"] = -32
                self.assertIsNone(self.call())
                self.assertIsNone(self.plan.wheel)

    def test_close_only_our_wheel_on_last_snake(self):
        self.snake_room()
        self.one["hud_item_id"] = "0x022E"
        self.call()
        self.assertEqual(self.call()[1], (C, 0))
        self.one.update(open_panel="items", panel_closed=False)
        self.c[28]["hp"] = 0
        self.assertEqual(self.call(0, RIGHT)[1], (C, RIGHT))
        self.assertIsNone(self.call())

    def test_room_is_observed_again_after_gap_one_throw_only(self):
        self.arrow()
        self.call()
        self.f += 80
        self.state["sprites"] = []
        self.snake_room()
        self.assertEqual(self.call(UP, RIGHT)[1], (0, RIGHT))
        self.assertEqual(self.call(UP, LEFT)[1], (D, LEFT))
        self.one["hud_item_count"] = self.one["item_candidates"][0]["count"] = 5
        self.assertEqual(self.call(UP, B)[1], (0, B))
        self.assertIsNone(self.plan.wheel)
        for _ in range(15):
            self.assertEqual(self.call()[1], (0, 0))
        self.assertIsNone(self.call())
        self.f += 2
        self.assertIsNone(self.call())

    def test_item_recheck_and_missing_debit_do_not_retry(self):
        self.snake_room()
        self.call()
        self.one["hud_item_count"] = 5
        self.assertEqual(self.call()[1][0], 0)
        self.one["hud_item_count"] = 6
        self.assertEqual(self.call()[1][0], D)
        for _ in range(90):
            order = self.call()
            if order:
                self.assertFalse(order[1][0] & D)

    def test_no_risky_or_unowned_item_use(self):
        self.snake_room()
        self.assertIsNone(self.call(busy=True))
        self.assertIsNone(self.call(D))
        self.enemy(30, 59, 316, 205)
        self.assertIsNone(self.call())
        self.c.pop(30)
        self.one.update(inventory_slot_count=2)
        self.assertIsNone(self.call())
        self.one.update(inventory_slot_count=1)
        self.state["section_signal"] = 4
        self.assertIsNone(self.call())
        self.state["section_signal"] = 3
        self.c[28]["hp"] = 0
        self.assertIsNone(self.call())


class Palace(Base):
    def setUp(self):
        super().setUp()
        self.state.update(phase_byte=3, section_signal=4)
        self.plan = PalacePair()

    def test_wait_for_the_lead_spear_to_clear_the_back_row(self):
        self.m.update({36: foot(1333, 181), 37: foot(1487, 191)})
        self.enemy(28, 53, 1618, 206, 1)
        self.assertIsNone(self.call())
        self.enemy(29, 53, 1636, 238, 1)
        self.assertEqual(self.call(0, B)[1], (RIGHT | C, B))
        self.m[36]["mode"] = 8
        self.assertIsNone(self.call())
        self.c[29]["hp"] = self.c[28]["hp"] = 0
        self.assertIsNone(self.call())

    def test_wind_for_the_exposed_teammate(self):
        self.m.update({36: foot(792, 173), 37: foot(991, 182)})
        self.enemy(28, 59, 1046, 188, 1)
        self.enemy(29, 59, 1100, 198, 1)
        self.assertIsNone(self.call())
        self.enemy(30, 58, 1124, 203, 1)
        self.assertEqual(self.call(0, A)[1], (DOWN, A))
        self.assertIsNone(self.call(busy=True))

    def den(self):
        self.one.update(sprite_index=0, gauge_full=1)
        self.state["sprites"] = [(80, 130, 64, 78, 0, 1, 0)]
        self.m.update({36: foot(1769, 193), 37: foot(1807, 215)})
        self.enemy(28, 69, 1665, 180, 1)

    def test_wait_for_beast_to_cross_the_rear_foot(self):
        self.den()
        self.assertEqual(self.call()[1], (LEFT | DOWN,) * 2)
        self.state["section_signal"] = 5
        self.m[36].update(world_x=1505, world_y=247)
        self.enemy(29, 69, 1508, 247, 1)
        self.assertEqual(self.call()[1], (LEFT | DOWN,) * 2)
        self.m[29].update(world_x=1498, vertical_offset=-12)
        self.assertEqual(self.call()[1], (LEFT | DOWN,) * 2)
        self.m[29]["vertical_offset"] = 0
        self.assertIsNone(self.call())
        self.assertTrue(self.plan.turned)
        self.m[28] = foot(1420, 220)
        self.assertIsNone(self.call())
        self.m[29] = foot(1432, 231)
        self.assertEqual(self.call(0, C)[1], (RIGHT, C))
        for _ in range(3):
            self.call()
        self.assertEqual(self.call()[1], (LEFT | B, 0))
        self.c[28] = dict(role=9, hp=1408)
        self.assertIsNone(self.call())

    def test_no_crossing_with_a_third_seat_or_unknown_threat(self):
        self.den()
        self.state["players"][3] = {}
        self.assertIsNone(self.call())
        self.state["players"].pop(3)
        self.c[38] = dict(hp=1)
        self.assertIsNone(self.call())
        self.c.pop(38)
        self.enemy(30, 53, 1482, 225)
        self.assertIsNone(self.call())
        self.c.pop(30)
        self.assertIsNone(self.call(busy=True))
        self.one["weapon_id_hint"] = None
        self.assertIsNone(self.call())

    def test_cross_lion_fire_by_lane_then_block_the_dart(self):
        self.den()
        self.c[28]["hp"] = 0
        self.plan.last = self.f
        self.plan.turned = True
        self.state.update(camera={"x": 1398, "y": 25}, sprites=[(230, 80, 32, 28, 4, 1, 0x5B7B26)])
        self.m.update({36: foot(1574, 184), 37: foot(1615, 177)})
        self.assertEqual(self.call()[1], (LEFT | DOWN,) * 2)
        self.m[36].update(world_y=219)
        self.m[37].update(world_y=218)
        self.state["sprites"] = [(392, 139, 32, 28, 4, 1, 0x5B7B26)]
        self.m[36]["world_x"] = self.m[37]["world_x"] = 1720
        self.assertEqual(self.call()[1], (LEFT | UP, UP))
        self.state["sprites"] = []
        self.assertIsNone(self.call())
        self.one.update(position_valid=True, hp_pixels=10)
        self.state["sprites"] = [(398, 177, 48, 6, 7, 0, 0x7CFE20)]
        self.assertEqual(self.call(UP, A)[1], (RIGHT | C, A))
        self.state["sprites"] = []
        for _ in range(7):
            self.assertEqual(self.call(UP, A)[1], (RIGHT | C, A))
        self.assertIsNone(self.call())

    def test_no_vent_override_on_other_waves_and_no_held_guard_on_boss(self):
        self.den()
        self.c[28]["hp"] = 0
        self.state.update(camera={"x": 1398, "y": 25}, sprites=[(230, 80, 32, 28, 4, 1, 0x5B7B26)])
        self.m.update({36: foot(1574, 184), 37: foot(1615, 177)})
        self.assertIsNone(self.call())
        self.plan.clear = True
        self.plan.hold[1] = self.f + 8
        self.enemy(28, 9, 1650, 210, 1)
        self.assertIsNone(self.call())
        self.c[28]["hp"] = 0
        self.state["pause_combat"] = True
        self.assertIsNone(self.call())
        self.state["pause_combat"] = False
        self.assertIsNone(self.call(D, UP))

    def test_no_queued_lightning_with_a_missing_gauge_or_facing(self):
        self.den()
        self.plan.retreat = self.plan.last = self.f
        self.plan.turned = True
        self.m[28] = foot(1690, 206)
        self.enemy(29, 69, 1640, 205)
        self.one["gauge_full"] = 0
        self.assertIsNone(self.call())
        self.one.update(gauge_full=1, sprite_index=None)
        self.assertIsNone(self.call())
        self.one.update(sprite_index=0)
        self.state["sprites"] = [(80, 130, 64, 78, 0, 0, 0)]
        self.assertIsNone(self.call())


if __name__ == "__main__":
    unittest.main()
