"""The fire fan route through the tomb. Exercise real inputs and inventory checks."""
import unittest

if __package__:
    from .live_tomb_entry import CraneCover, TombEntry, TombLotus, TombSwords
    from .pgm import A, B, C, D, LEFT, RIGHT
    from .test_live_tactics import body, pack
    from .test_live_tomb_entry import passage
else:
    from live_tomb_entry import CraneCover, TombEntry, TombLotus, TombSwords
    from pgm import A, B, C, D, LEFT, RIGHT
    from test_live_tactics import body, pack
    from test_live_tomb_entry import passage


def fan_route():
    s, c, m = passage()
    s["players"][1]["weapon_id_hint"] = "0x024C"
    return s, c, m


class FireFanCorridor(unittest.TestCase):
    def test_distant_bridge_slots_do_not_hide_the_next_guard(self):
        s, c, m = fan_route()
        for role in (48, 56):
            c[29] = dict(hp=18, role=role, form=role)
            for mode in (2, 8):
                m[29] = body(s["camera"]["x"] + 449, 205, mode)
                self.assertEqual(TombEntry().poll(0, s, c, m)[1:], (RIGHT | C, RIGHT | C))
                for key in ("enemies", "edge_attacks"):
                    visible = dict(s, **{key: [dict(slot=2)]})
                    self.assertIsNone(TombEntry().poll(0, visible, c, m))
        for marker in (body(s["camera"]["x"] + 448, 205), body(900, 205, 3), body(-500, 205), {}):
            self.assertIsNone(TombEntry().poll(0, s, c, {**m, 29: marker}))
        c[29]["form"] = 48
        self.assertIsNone(TombEntry().poll(0, s, c, m))
        c[29].update(role=44, form=44)
        self.assertIsNone(TombEntry().poll(0, s, c, m))

    def test_ice_fan_tracks_a_stationary_bridge_unit_across_the_bank_and_later_spikes(self):
        s, c, m = passage()
        s.update(camera=dict(x=0, y=16), section_signal=3)
        c[29] = dict(role=56, form=56, hp=61)
        m[29] = body(1188, 184)
        p = TombEntry()
        for f in range(30):
            self.assertIsNotNone(p.poll(f, s, c, m))
        s.update(camera=dict(x=820, y=16), section_signal=4)
        self.assertIsNotNone(p.poll(30, s, c, m))
        m[29] = body(1189, 184)
        self.assertIsNone(p.poll(31, s, c, m))
        self.assertIsNone(p.poll(32, dict(s, enemies=[dict(slot=2)]), c, m))

    def test_ice_fan_cannot_ignore_unknown_bridge_slots_mid_room(self):
        s, c, m = fan_route()
        self.assertIsNone(TombEntry().poll(0, dict(s, section_signal=5), c, m))
        c[29] = dict(role=48, form=48, hp=1)
        m[29] = body(1100, 200)
        s["players"][1]["weapon_id_hint"] = "0x024D"
        self.assertIsNone(TombEntry().poll(0, s, c, m))

    @staticmethod
    def pin(seat=36, x=385, y=235, dx=26, dy=0, tip=0x79EF1C):
        s, c, m = fan_route()
        c[28]["hp"] = 0
        s.update(camera=dict(x=780, y=16), sprites=[(x + dx - 8, y + dy - 48, 16, 32, 20, 0, tip)])
        m[seat], m[73 - seat] = body(780 + x, y), body(780 + 305, 245)
        return s, c, m

    def test_extended_last_pin_jumps_only_the_exposed_player_and_releases_b(self):
        for slot, dx, dy in ((36, 26, 12), (37, 40, -12)):
            s, c, m = self.pin(slot, dx=dx, dy=dy)
            policy = TombEntry()
            for frame in range(4):
                keys = policy.poll(frame, s, c, m)[1:]
                self.assertEqual(keys[slot - 36], RIGHT | B if frame < 3 else RIGHT)
                self.assertEqual(keys[37 - slot], RIGHT)

    def test_adjacent_pin_must_not_lend_its_distance_to_an_already_passed_tip(self):
        s, c, m = self.pin(dx=25)
        farther, _, _ = self.pin(dx=41, tip=0x79EF90)
        s["sprites"].extend(farther["sprites"])
        self.assertEqual(TombEntry().poll(0, s, c, m)[1], 0)

    def test_other_rows_or_weapons_keep_the_normal_wait(self):
        for args in (dict(x=384), dict(y=234), dict(dx=25), dict(dx=41), dict(dy=13), dict(tip=0x79EF90)):
            s, c, m = self.pin(**args)
            self.assertFalse(TombEntry().poll(0, s, c, m)[1] & B)
        s, c, m = self.pin()
        s["players"][1]["weapon_id_hint"] = "0x024D"
        self.assertEqual(TombEntry().poll(0, s, c, m)[1], 0)


class CraneBookTests(unittest.TestCase):
    def setUp(self):
        self.guard = CraneCover()
        self.s, self.c, self.m = passage()
        self.one = self.s["players"][1]
        pack(self.one, ("0x0230", 1), ("0x0228", 1))
        self.c[28].update(hp=120, role=65, form=65)
        self.c[29] = dict(hp=704, role=44, form=44)
        self.m.update({28: body(2000, 170, 1, -20), 29: body(1958, 200, 1, -85),
                       36: body(1914, 243), 37: body(1914, 246)})

    def act(self, f, busy=False):
        return self.guard.poll(f, self.s, self.c, self.m, (A, LEFT), busy=busy)

    def test_both_must_appear_in_front_and_spear_pad_is_independent(self):
        self.assertIsNone(self.act(0, busy=True))
        self.m[29] = body(1800, 200, 1, -85)
        self.assertIsNone(self.act(1))
        self.m[29] = body(1958, 200, 1, -85)
        self.c[28]["hp"] = 0
        self.assertIsNone(self.act(2))
        self.c[28]["hp"] = 120
        self.assertEqual(self.act(3)[1], (C, LEFT))
        self.one.update(open_panel="items", panel_closed=False)
        self.c[28]["hp"] = 0
        self.assertEqual(self.act(4)[1], (C, LEFT))
        self.assertIsNone(self.act(5))

    def _pass_over(self):
        self.s.update(section_signal=5)
        two = self.s["players"][2]
        pack(two, ("0x022D", 2))
        self.assertEqual(self.act(1)[1], (0, LEFT))
        self.m[29] = body(1910, 200, 1, -79)
        self.assertEqual(self.act(2)[1], (A, D))
        pack(two, ("0x022D", 1))
        self.assertEqual(self.act(3)[1], (A, 0))
        self.m.update({28: body(1653, 229, 3), 29: body(1598, 200, 8, -85),
                       36: body(1721, 223), 37: body(1520, 216, 6, -98)})
        two["gauge_full"] = 0

    def test_spear_covers_crane_crossing_and_fan_checks_real_health_loss(self):
        self._pass_over()
        self.assertIsNone(self.act(4))
        self.c[29]["hp"] = 679
        self.assertEqual(self.act(5)[1], (C, LEFT))
        self.one.update(open_panel="items", panel_closed=False)
        self.c[28]["hp"] = 0
        self.assertEqual(self.act(6)[1], (0, LEFT))
        self.c[29]["hp"] = 0
        self.assertEqual(self.act(7)[1], (C, LEFT))
        self.assertTrue(self.guard.done)

    def test_crane_crossing_does_not_treat_a_blank_inventory_as_a_spent_lotus(self):
        self._pass_over()
        self.c[29]["hp"] = 679
        two = self.s["players"][2]
        two.pop("inventory_slot_count")
        self.assertIsNone(self.act(4))
        pack(two, ("0x022D", 2))
        self.assertIsNone(self.act(5))
        pack(two, ("0x022D", 1))
        self.assertIsNone(self.act(460))

    def test_a_single_portrait_gap_can_only_release_keys_and_not_spend(self):
        self.assertEqual(self.act(0)[1], (C, LEFT))
        other = self.s["players"].pop(2)
        self.assertEqual(self.act(1)[1], (0, 0))
        self.s["players"][2] = other
        pack(self.one, ("0x0230", 1), ("0x0228", 1), selected=2)
        for f in range(2, 14):
            self.assertEqual(self.act(f)[1], (0, LEFT))
        self.assertEqual(self.act(14)[1], (D, LEFT))
        self.assertEqual(self.act(15)[1], (0, LEFT))
        pack(self.one, ("0x0230", 1))
        self.assertEqual(self.act(16)[1], (0, LEFT))
        self.assertIsNone(self.act(17))

    def test_lost_partner_and_missing_observations_cancel_unfinished_selection(self):
        self.assertEqual(self.act(4)[1], (C, LEFT))
        self.s["players"].pop(2)
        self.assertEqual(self.act(5)[1], (0, 0))
        self.assertIsNone(self.act(6))
        self.assertTrue(self.guard.done)
        self.setUp()
        self.assertEqual(self.act(10)[1], (C, LEFT))
        self.assertIsNone(self.act(12))


class IceFanRetreat(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = passage()
        self.s.update(section_signal=4, camera=dict(x=156, y=16))
        self.one, self.two = self.s["players"][1], self.s["players"][2]
        self.one.update(weapon_id_hint="0x024D", panel_closed=True)
        self.two.update(weapon_id_hint="0x0243", panel_closed=True)
        self.c[36]["hp"] = 9
        self.c[28].update(role=72, form=72, hp=10)
        self.m.update({36: body(347, 222), 37: body(395, 246), 28: body(156, 242)})
        pack(self.two, ("0x022D", 1), ("0x022C", 3))
        self.policy = TombLotus()

    def act(self, f, **kw):
        r = self.policy.poll(f, self.s, self.c, self.m, (RIGHT, LEFT), **kw)
        return r and r[1]

    def test_trailing_snake_cover_belongs_to_the_spear(self):
        self.assertEqual(self.act(1), (RIGHT, D))
        self.assertEqual(self.act(2), (RIGHT, 0))
        self.assertFalse(self.policy.done)
        pack(self.two, ("0x022C", 3))
        self.assertEqual(self.act(3), (RIGHT, 0))
        self.assertTrue(self.policy.done)
        self.assertIsNone(self.act(4))

    def test_no_throw_without_a_grounded_target_and_wounded_partner(self):
        for obj, key, val in ((self.c[36], "hp", 30), (self.m[37], "world_y", 191),
                              (self.c[28], "hp", 0), (self.c[28], "role", 71),
                              (self.m[28], "vertical_offset", -44), (self.m[28], "world_x", 410),
                              (self.one, "open_panel", "items"), (self.two, "panel_closed", False)):
            old = obj.get(key)
            obj[key] = val
            self.assertIsNone(self.act(1))
            obj[key] = old
        self.assertIsNone(self.act(1, busy=True))
        pack(self.two, ("0x022C", 3))
        self.assertIsNone(self.act(2))

    def test_smoke_on_recovery_needs_two_confirmed_hits_and_preselection(self):
        self.m.update({36: body(1735, 229, 3), 37: body(1866, 228),
                       28: body(1794, 175, 8), 29: body(1734, 205, 8)})
        self.c[28].update(role=65, form=65, hp=38)
        self.c[29] = dict(role=65, form=65, hp=100)
        self.s.update(camera=dict(x=1488, y=16))
        check = TombSwords()

        def run(f):
            return check.poll(f, self.s, self.c, self.m, (0, LEFT))

        self.assertIsNone(run(1))
        pack(self.two, ("0x022C", 3))
        for target, key, bad in ((self.c[29], "form", 44), (self.c[36], "hp", 40),
                                 (self.m[29], "mode", 3), (self.m[37], "mode", 6),
                                 (self.m[36], "world_x", 1848)):
            old = target[key]
            target[key] = bad
            self.assertIsNone(run(2))
            target[key] = old
        self.assertEqual(run(3)[1], (0, D))
        self.assertEqual(run(4)[1], (0, 0))
        pack(self.two, ("0x022C", 2))
        self.assertEqual(run(5)[1], (0, 0))
        self.assertIsNone(run(6))

    def test_close_panel_when_snake_slot_changes(self):
        pack(self.two, ("0x022C", 3), ("0x022D", 1))
        self.assertEqual(self.act(1), (RIGHT, C))
        self.two.update(panel_closed=False, open_panel="items")
        self.c[28].update(role=65, form=65)
        self.assertEqual(self.act(2), (RIGHT, C))
        self.assertTrue(self.policy.done)


class SecondSnake(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = fan_route()
        self.s["camera"]["x"] = 188
        self.m.update({36: body(405, 220), 37: body(450, 220), 28: body(540, 230)})
        self.one, self.two = self.s["players"][1], self.s["players"][2]
        pack(self.one, ("0x022D", 4))
        self.policy = TombLotus()
        self.keys = (LEFT | A, RIGHT | C)

    def step(self, f, **kwargs):
        result = self.policy.poll(f, self.s, self.c, self.m, self.keys, **kwargs)
        return result and result[1]

    def open_wheel(self):
        pack(self.one, ("0x0223", 1), ("0x022D", 4))
        self.assertEqual(self.step(1), (C, RIGHT | C))
        self.one.update(panel_closed=False, open_panel="items")
        self.s["pause_combat"] = True

    def test_throw_once_on_close_grounded_snake_keep_spear_orders(self):
        self.s["camera"]["x"] = 195
        self.m.update({36: body(455, 220), 37: body(575, 220), 28: body(643, 247)})
        self.assertEqual(self.step(1), (D, RIGHT | C))
        self.assertEqual(self.step(2), (0, RIGHT | C))
        self.assertFalse(self.policy.done)
        pack(self.one, ("0x022D", 3))
        self.assertEqual(self.step(3), (0, RIGHT | C))
        self.assertTrue(self.policy.done)
        self.assertIsNone(self.step(4))

    def test_no_rethrow_if_inventory_never_confirms(self):
        out = [self.step(f) for f in range(60)]
        self.assertEqual([v for v in out if v and v[0] & D], [(D, RIGHT | C)])
        self.assertTrue(self.policy.done)

    def test_first_snake_bat_and_out_of_range_targets_do_not_spend(self):
        for role, form, hp in ((71, 71, 5), (72, 71, 5), (72, 72, 0)):
            self.c[28].update(role=role, form=form, hp=hp)
            self.assertIsNone(self.step(0))
        self.c[28].update(role=72, form=72, hp=10)
        for target in (body(405, 220), body(594, 220), body(550, 248), body(520, 220, 3, -1),
                       body(540, 230, 0), body(540, 230, 8), {}):
            self.m[28] = target
            self.assertIsNone(self.step(1))
        self.m.update({36: body(480, 220), 37: body(500, 220), 28: body(637, 220)})
        self.assertIsNone(self.step(2))
        self.m[28]["world_x"] -= 1
        self.assertEqual(self.step(3), (D, RIGHT | C))

    def test_only_trailing_fan_in_the_second_wave_with_free_controls(self):
        self.assertIsNone(self.step(0, busy=True))
        for keys in ((D, RIGHT), (RIGHT, D)):
            self.assertIsNone(self.policy.poll(0, self.s, self.c, self.m, keys))
        for obj, key, value in ((self.s, "section_signal", 5), (self.s["camera"], "x", 181),
                                (self.s["camera"], "x", 196), (self.s, "pause_combat", True),
                                (self.m[36], "mode", 8), (self.m[36], "vertical_offset", -1),
                                (self.m[37], "world_x", 405), (self.m[37], "world_x", 526),
                                (self.one, "weapon_id_hint", "0x024D"), (self.two, "open_panel", "items"),
                                (self.two, "weapon_id_hint", "0x0242"), (self.s, "boss", dict(name="左慈"))):
            saved, obj[key] = obj[key], value
            self.assertIsNone(self.step(1), (key, value))
            obj[key] = saved
        self.s["camera"]["x"] = 182
        self.assertEqual(self.step(2), (D, RIGHT | C))

    def test_empty_or_incomplete_bag_does_not_open_the_wheel(self):
        pack(self.one, ("0x022D", 0))
        self.assertIsNone(self.step(0))
        pack(self.one, ("0x022D", 4))
        self.one["inventory_slot_count"] = 2
        self.assertIsNone(self.step(1))

    def test_mismatched_icon_count_or_selected_slot_cannot_throw(self):
        self.one["hud_item_count"] = 3
        self.assertEqual(self.step(0), (0, RIGHT | C))
        self.one.update(hud_item_count=4, selected_slot=2)
        self.assertEqual(self.step(1), (0, RIGHT | C))
        self.one["selected_slot"] = 1
        self.assertEqual(self.step(2), (D, RIGHT | C))

    def test_close_own_panel_when_snake_disappears(self):
        self.open_wheel()
        self.c[28]["hp"] = 0
        self.assertEqual(self.step(2), (C, RIGHT | C))
        self.c[28]["hp"] = 10
        self.assertIsNone(self.step(3))

    def test_visible_but_harmless_snake_does_not_authorize_delayed_d(self):
        for target in (body(200, 121), body(540, 220, 0), body(540, 220, 2, -41),
                       body(380, 220), body(594, 220), body(510, 253)):
            with self.subTest(target=target):
                self.setUp()
                self.open_wheel()
                self.one.update(panel_closed=True, open_panel=None)
                self.s["pause_combat"] = False
                pack(self.one, ("0x0223", 1), ("0x022D", 4), selected=2)
                self.m[28] = target
                self.assertIsNone(self.step(2))
                self.assertTrue(self.policy.done)
                self.m[28] = body(540, 220, 3)
                self.assertIsNone(self.step(3))

    def test_wheel_checks_approach_and_fresh_selection_before_d(self):
        self.m[28] = body(586, 239, 3)
        self.open_wheel()
        row = dict(id="0x022D", count=4, direction="6")
        self.one["panel_slots"] = [row]
        moves = []
        for frame in range(2, 80):
            first, second = self.step(frame)
            self.assertEqual(second, RIGHT | C)
            if not first:
                continue
            moves.append(first)
            if first == RIGHT:
                row["selected"] = True
            elif first == C:
                self.one.update(panel_closed=True, open_panel=None)
                self.s["pause_combat"] = False
                pack(self.one, ("0x0223", 1), ("0x022D", 4), selected=2)
                self.m[28] = body(586, 239, 2)
            elif first == D:
                break
        self.assertEqual(moves, [RIGHT, C, D])

    def test_interrupted_wheel_cannot_send_a_late_throw(self):
        self.open_wheel()
        self.assertIsNone(self.step(3))
        self.assertTrue(self.policy.done)
        self.one.update(open_panel=None, panel_closed=True)
        self.s["pause_combat"] = False
        pack(self.one, ("0x022D", 4))
        self.assertIsNone(self.step(4))


if __name__ == "__main__":
    unittest.main()
