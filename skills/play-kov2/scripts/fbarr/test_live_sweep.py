"""Offline tests for selecting a crowd, an owner and an interruptible input."""
import unittest

if __package__:
    from .live_sweep import GateCrowd, RiderThunder, RidingWave, SpearSweep, road_cover
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .test_live_tactics import body, scene
else:
    from live_sweep import GateCrowd, RiderThunder, RidingWave, SpearSweep, road_cover
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from test_live_tactics import body, scene


class Cover(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = scene(who=5)
        self.s.update(chapter=3, phase_byte=1, section_signal=2)
        self.s["players"][2] = dict(self.s["players"][1], character_id=11, center_x=164)
        self.c[36]["hp"] = 16
        self.c[37] = dict(role=13, form=13, hp=9)
        self.m[37] = body(164, 182)
        self.c[28] = dict(role=53, hp=42)
        self.s["enemies"][0]["shape"] = 0x4A1939
        self.m[28] = body(225, 197, mode=3)

    def mounted(self):
        self.s["players"][1].update(lives_with_current=2)
        self.s["players"][2].update(lives_with_current=1, weapon_id_hint="0x0243")
        self.c[36]["hp"], self.c[37]["hp"] = 48, 33
        self.m[36] = body(355, 158)
        self.m[37] = body(380, 168)
        for j in range(28, 31):
            self.c[j] = dict(role=52, hp=50)
            self.m[j] = body(500+(j-28)*50, 180, mode=3)
        self.escape = RidingWave()

    def cross(self, f=110, keys=(RIGHT | C, RIGHT | C)):
        return self.escape.cross_guard(f, self.s, self.c, self.m, keys)

    def jammed(self):
        self.mounted()
        self.c[36].update(hp=88, role=5, form=5)
        self.c[37].update(hp=7)
        self.m[36].update(world_y=184)
        self.s["players"][1].update(center_x=396, lives_with_current=1)
        self.s.update(section_signal=3, road_carts=[
            dict(position_valid=True, xywh=[430, 110, 288, 73], world_y=170),
            dict(position_valid=True, xywh=[373, 130, 192, 73], world_y=200)])

    def test_two_rams_at_the_edge_require_a_fresh_read_after_release(self):
        self.jammed()
        self.assertEqual(self.cross(), 0)
        self.assertEqual(self.cross(111, (0, RIGHT | C)), A | B)
        self.assertIsNone(self.cross(112, (LEFT, 0)))
        self.assertIsNone(self.cross(113))
        self.assertIsNone(self.cross(225))

    def test_never_press_through_a_missing_ram_or_low_hp(self):
        self.jammed()
        self.assertIsNone(self.cross(108, (RIGHT | C, 0)))
        self.c[36]["hp"] = 31
        self.assertIsNone(self.cross(109))
        self.c[36]["hp"] = 44
        self.assertEqual(self.cross(), 0)
        self.s["road_carts"][0]["position_valid"] = False
        self.assertIsNone(self.cross(111))
        self.s["road_carts"][0]["position_valid"] = True
        self.assertIsNone(self.cross(112))
        self.jammed()
        self.assertEqual(self.cross(), 0)
        self.m[36]["mode"] = 8
        self.assertIsNone(self.cross(111))

    def counter(self, f):
        return self.escape.counter(f, self.s, self.c, self.m)

    def test_meet_separate_charges_at_separate_distances(self):
        self.mounted()
        self.assertEqual(self.counter(1), {2: A | B})
        self.m[28]["world_x"] = 480
        self.assertEqual(self.counter(2), {1: A | B})
        self.assertFalse(self.counter(3))
        self.c[36]["hp"] = 24
        self.assertEqual(self.counter(113), {2: A | B})
        self.assertFalse(self.counter(226))

    def test_charge_requires_trio_windup_hp_and_unobstructed_input(self):
        self.mounted()
        self.m[28]["mode"] = 2
        self.assertFalse(self.counter(1))
        self.m[28]["mode"] = 3
        self.c[30]["hp"] = 0
        self.assertFalse(self.counter(2))
        self.c[30]["hp"] = 60
        self.s["players"][1]["open_panel"] = "items"
        self.assertFalse(self.counter(3))
        self.s["players"][1]["open_panel"] = None
        self.m[37]["vertical_offset"] = -5
        self.assertFalse(self.counter(4))
        self.m[37]["vertical_offset"] = 0
        self.s["players"][1]["lives_with_current"] = 1
        self.assertFalse(self.counter(5))
        self.s["players"][1]["lives_with_current"] = 2
        self.c[37]["hp"] = 16
        self.assertFalse(self.counter(6))

    def cover(self, keys=(RIGHT, 0), busy=(), reasons=None):
        return road_cover(self.s, self.c, self.m, busy, reasons or {}, keys)

    def test_spear_keeps_countering_the_attack_the_scholar_blocks(self):
        self.assertEqual(self.cover((RIGHT, UP | A)), (RIGHT | C, UP | A))
        self.assertEqual(self.cover((B, 0)), (B, 0))
        self.assertEqual(self.cover(busy={1}), (RIGHT, 0))
        self.s["sprites"][1][5] = 0
        self.assertEqual(self.cover(), (RIGHT, 0))
        self.m[28]["world_x"] = 23
        self.assertEqual(self.cover(), (LEFT | C, 0))
        self.m[28]["world_y"] = 229
        self.assertEqual(self.cover(), (RIGHT, 0))
        self.m[28]["world_y"] = 185
        self.c[37]["hp"] = 50
        self.assertEqual(self.cover(), (RIGHT, 0))

    def test_mixed_carts_require_grounded_pair_and_release_each_seat(self):
        self.s["enemies"] = []
        self.s["road_carts"] = [dict(xywh=[240, 0, 192, 70], world_y=200, position_valid=True)]
        self.assertEqual(self.cover(), (RIGHT, 0))
        self.s["road_carts"].append(dict(xywh=[30, 0, 288, 70], world_y=235, position_valid=True))
        self.assertEqual(self.cover(), (DOWN, DOWN))
        self.assertEqual(self.cover((B, D)), (B, D))
        self.assertEqual(self.cover((RIGHT, B), {2}, {2: "冲车逼近，原地起跳"}), (DOWN, DOWN))
        self.m[37]["world_y"] = 246
        self.assertEqual(self.cover(), (DOWN, 0))
        self.m[37]["vertical_offset"] = -34
        self.assertEqual(self.cover(), (RIGHT, 0))
        self.m[37]["vertical_offset"] = 0
        self.s["well"] = {"rim": {}}
        self.assertEqual(self.cover(), (RIGHT, 0))
        del self.s["well"]
        self.s["section_signal"] = 3
        self.assertEqual(self.cover(), (RIGHT, 0))

    def test_lower_long_cart_keeps_the_trapped_seats_defence(self):
        self.s["enemies"] = []
        long = dict(xywh=[250, 110, 288, 76], world_y=190, position_valid=True)
        self.s["road_carts"] = [long, dict(xywh=[240, 85, 192, 73], world_y=165, position_valid=True)]
        self.m[36]["world_y"] = 165
        for y in (193, 199):
            self.m[37]["world_y"] = y
            for key, reason in ((RIGHT | C, "冲车"), (B, "冲车逼近，原地起跳"), (0, "松开 B")):
                with self.subTest(y=y, key=key):
                    self.assertEqual(self.cover((RIGHT, key), {2}, {2: reason}), (DOWN, key))
        # The same foot height is safe on the wider road or after the nose passes.
        long["world_y"] = 235
        self.assertEqual(self.cover(), (DOWN, DOWN))
        long.update(world_y=190, xywh=[-50, 110, 288, 76])
        self.assertEqual(self.cover(), (DOWN, DOWN))


class Thunder(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = scene(who=5)
        self.s.update(chapter=3, phase_byte=1, section_signal=1)
        self.s["edge_attacks"] = [dict(slot=1), dict(slot=2)]
        self.s["players"][2] = dict(self.s["players"][1], character_id=11)
        self.c[36]["hp"] = 14
        self.c[37] = dict(role=13, form=13, hp=24)
        self.c[28] = dict(role=52, form=52, hp=93)
        self.c[29] = dict(role=53, form=53, hp=80)
        self.m[29] = body(5, 163, mode=3, z=-34)
        self.action = RiderThunder()

    def key(self, f, guarded=()):
        return self.action.poll(f, self.s, self.c, self.m, self.s["players"], guarded)

    def test_either_side_counts_and_the_same_slot_does_not_count_twice(self):
        self.s["edge_attacks"] = [dict(slot=1)]
        self.assertIsNone(self.key(1))
        self.s["edge_attacks"].append(dict(slot=2))
        self.assertEqual([self.key(f) for f in range(2, 11)], [LEFT]*4+[RIGHT | B]*4+[None])
        self.assertIsNone(self.key(180))

    def test_early_screen_on_the_road_to_chibi_needs_two_last_lives(self):
        self.s.update(chapter=4, phase_byte=0)
        self.c[36]["hp"], self.c[37]["hp"] = 48, 70
        self.m[28]["world_x"] = 410
        self.s["players"][1]["lives_with_current"] = 2
        self.assertIsNone(self.key(1))
        self.s["players"][1]["lives_with_current"] = 1
        self.assertEqual(self.key(2), LEFT)
        self.s.update(chapter=3, phase_byte=1)
        self.assertIsNone(self.key(3))
        self.s.update(chapter=4, phase_byte=0)
        self.c[36]["hp"], self.c[37]["hp"] = 70, 54
        self.assertIsNone(self.key(300))

    def _wounded_spear(self):
        self.s.update(chapter=4, phase_byte=0, section_signal=0)
        self.s["players"][1].update(weapon_id_hint="0x024C", gauge_full=2)
        self.s["players"][2].update(weapon_id_hint="0x0243", gauge_full=1)
        self.c[36]["hp"], self.c[37]["hp"] = 38, 1

    def _arc(self):
        self._wounded_spear()
        self.s["players"][2].update(gauge_full=0)
        self.m.update({37: body(305, 180), 28: body(438, 180, mode=3)})
        self.s["enemies"] = [dict(slot=1, sprite_index=1, shape=0x4943D8)]
        return lambda: RidingWave.high_throw(self.s, self.c, self.m)

    def test_hold_ground_under_rider_throw_before_starting_an_air_attack(self):
        evade = self._arc()
        self.assertEqual(evade(), 0)
        self.m[37]["world_y"] = 194
        self.assertEqual(evade(), 0)
        self.m[37]["world_y"] = 205
        self.assertIsNone(evade())
        self.m[37]["world_y"] = 180
        self.s["sprites"][1][5] = 0
        self.assertIsNone(evade())
        self.m[28]["world_x"] = 200
        self.assertEqual(evade(), 0)
        self.s["enemies"][0]["shape"] = 0x4952DF  # a charge has a different answer
        self.assertIsNone(evade())

    def test_no_interference_with_attacks_panels_or_other_roads(self):
        evade = self._arc()
        self.s["players"][2]["gauge_full"] = 1
        self.assertIsNone(evade())
        self.s["players"][2]["gauge_full"] = 0
        for target, field, replacement in (
                (self.s["players"][2], "panel_closed", False), (self.c[37], "hp", 29),
                (self.c[36], "hp", 0), (self.c[28], "hp", 0), (self.c[28], "role", 53),
                (self.m[28], "mode", 8), (self.m[37], "mode", 6), (self.m[37], "vertical_offset", -6),
                (self.m[28], "world_x", 565), (self.s, "phase_byte", 2),
                (self.s["enemies"][0], "sprite_index", None)):
            with self.subTest(field=field):
                old, target[field] = target[field], replacement
                self.assertIsNone(evade())
                target[field] = old

    def test_last_spear_can_die_to_one_charge_before_his_scholar(self):
        self._wounded_spear()
        self.assertEqual([self.key(f) for f in range(1, 9)], [LEFT]*4 + [RIGHT | B]*4)
        self.assertIsNone(self.key(20))

    def test_two_bar_cover_rechecks_the_last_life_and_riders(self):
        self._wounded_spear()
        for f in range(1, 5):
            self.assertEqual(self.key(f), LEFT)
        self.c[37]["hp"] = 0
        self.assertIsNone(self.key(5))
        self.setUp()
        self._wounded_spear()
        self.assertEqual(self.key(1), LEFT)
        self.c[29]["hp"] = 0
        self.assertIsNone(self.key(2))

    def test_opening_quartet_cover_requires_a_visible_second_and_a_rushing_leader(self):
        self._wounded_spear()
        self.c[36]["hp"], self.c[37]["hp"] = 41, 50
        self.m[36].update(world_x=364, world_y=162)
        for i in range(28, 32):
            self.c[i] = dict(role=52, form=52, hp=93)
            self.m[i] = body(118 if i == 28 else 0, 180)
        self.assertIsNone(self.key(1))
        self.m[28]["mode"] = 3
        self.s.update(enemies=[], edge_attacks=[dict(slot=1)])
        self.assertIsNone(self.key(2))
        self.s["edge_attacks"].append(dict(slot=2))
        self.assertEqual(self.key(3), LEFT)
        self.s["players"][2]["gauge_full"] = 2
        self.assertIsNone(self.key(4))

    def test_two_bar_cover_is_only_for_a_last_life_in_danger(self):
        self._wounded_spear()
        self.c[38] = dict(hp=1)
        self.assertIsNone(self.key(1))
        self.c.pop(38)
        self.c[37]["hp"] = 17
        self.assertIsNone(self.key(2))
        self.c[37]["hp"] = 16
        self.assertIsNone(self.key(3, {1: C | LEFT}))
        for seat, change in ((1, dict(gauge_full=1)), (1, dict(weapon_id_hint="0x0248")),
                             (1, dict(lives_with_current=2)), (1, dict(panel_closed=False)),
                             (2, dict(weapon_id_hint="0x0242")), (2, dict(gauge_full=2)),
                             (2, dict(lives_with_current=2)), (2, dict(character_id=5))):
            with self.subTest(seat=seat, change=change):
                p = self.s["players"][seat]
                self.s["players"][seat] = dict(p, **change)
                self.assertIsNone(self.key(4))
                self.s["players"][seat] = p
        self.s["phase_byte"] = 1
        self.assertIsNone(self.key(5))
        self.s.update(phase_byte=0, section_signal=1)
        self.assertIsNone(self.key(6))
        self.s.update(section_signal=0)
        self.assertEqual(self.key(7), LEFT)

    def test_spear_waits_for_the_second_wave_to_finish_entering(self):
        self._wounded_spear()
        self.m[37] = body(133, 190)
        self.m[29] = body(355, 182, mode=1)
        sweep = SpearSweep()

        def response(f):
            return sweep.poll_riders(f, self.s, self.c, self.m)

        self.assertIsNone(response(1))
        self.s["players"][1]["gauge_full"] = 1
        self.assertIsNone(response(2))
        self.m[29]["mode"] = 2
        self.assertEqual([response(f) for f in range(3, 12)],
                         [DOWN]*3 + [DOWN | RIGHT]*3 + [RIGHT | B]*3)
        self.assertIsNone(response(15))

    def test_spear_rechecks_the_riders_and_partner_before_b(self):
        for reason in ("lost_rider", "lost_partner", "guard", "missing_meter"):
            with self.subTest(reason=reason):
                self.setUp()
                self._wounded_spear()
                self.s["players"][1]["gauge_full"] = 1
                self.m[37] = body(133, 190)
                self.m[29] = body(355, 182, mode=3)
                sweep = SpearSweep()
                for f in range(6):
                    self.assertIsNotNone(sweep.poll_riders(f, self.s, self.c, self.m))
                if reason == "lost_rider":
                    self.m[29]["mode"] = 1
                elif reason == "lost_partner":
                    self.c[36]["hp"] = 0
                elif reason == "missing_meter":
                    self.s["players"][2]["gauge_full"] = None
                guard = {2: RIGHT | C} if reason == "guard" else {}
                self.assertIsNone(sweep.poll_riders(6, self.s, self.c, self.m, guarded=guard))
                self.assertIsNone(sweep.poll_riders(7, self.s, self.c, self.m))

    def test_last_fan_carrier_can_use_one_bar_but_still_rechecks_riders(self):
        self.s.update(chapter=4, phase_byte=0)
        p = self.s["players"][1]
        p.update(weapon_id_hint="0x024C", gauge_full=2)
        self.c[36]["hp"] = 37
        self.s["players"].pop(2)
        # The HUD disappearing while the other seat is alive is insufficient.
        self.assertIsNone(self.key(1))
        self.c[37]["hp"] = 0
        self.m[28]["world_x"] = self.m[36]["world_x"] + 236
        self.assertIsNone(self.key(2))
        self.m[28]["world_x"] -= 1
        self.assertEqual(self.key(3), LEFT)
        self.m[28]["world_x"] += 80
        self.assertIsNone(self.key(4))
        self.m[28]["world_x"] -= 80
        self.assertIsNone(self.key(5))
        self.assertEqual([self.key(f) for f in range(300, 305)], [LEFT]*4 + [RIGHT | B])

    def test_lone_caster_requires_the_fan_and_no_other_active_seat(self):
        self.s.update(chapter=4, phase_byte=0)
        p = self.s["players"][1]
        self.s["players"].pop(2)
        self.c[37]["hp"] = 0
        p.update(weapon_id_hint="0x024C", gauge_full=2)
        for actor in (38, 39):
            self.c[actor] = dict(hp=1)
            self.assertIsNone(self.key(1))
            self.c.pop(actor)
        for changes in (dict(gauge_full=0), dict(lives_with_current=2), dict(weapon_id_hint="0x0248"),
                        dict(panel_closed=False)):
            with self.subTest(changes=changes):
                self.s["players"][1] = dict(p, **changes)
                self.assertIsNone(self.key(1))
        self.s["players"][1] = p
        self.assertIsNone(self.key(2, {1: C | LEFT}))
        self.assertEqual(self.key(3), LEFT)
        self.c[36]["hp"] -= 1
        self.assertIsNone(self.key(4))

    def test_preserve_normal_recovery_when_one_player_has_room(self):
        self.c[36]["hp"], self.c[37]["hp"] = 32, 3
        self.assertIsNone(self.key(1))
        self.c[36]["hp"], self.c[37]["hp"] = 31, 33
        self.assertEqual(self.key(2), LEFT)

    def test_last_two_lives_let_the_healthier_scholar_cover_the_spear(self):
        self.c[36]["hp"], self.c[37]["hp"] = 88, 57
        self.s["players"][1]["lives_with_current"] = 2
        self.assertIsNone(self.key(1))
        self.s["players"][1]["lives_with_current"] = 1
        self.assertIsNone(self.key(2))
        self.c[29]["hp"] = 93
        self.assertEqual(self.key(3), LEFT)
        self.assertIsNone(self.key(4, {1: RIGHT | C}))
        self.assertIsNone(self.key(304))
        self.s["section_signal"] = 2
        self.action = RiderThunder()
        self.assertIsNone(self.key(305))

    def test_real_meter_and_last_life_required(self):
        self.s["players"][1]["gauge_full"] = 2
        self.assertIsNone(self.key(1))
        self.s["players"][1]["gauge_full"] = 3
        for p in self.s["players"].values():
            p["lives_with_current"] = 2
        self.assertIsNone(self.key(2))
        self.s["players"][1]["lives_with_current"] = 1
        self.c[37]["hp"] = 80
        self.assertIsNone(self.key(3))

    def test_stop_for_defense_and_recheck_before_b(self):
        self.assertEqual(self.key(0), LEFT)
        self.assertIsNone(self.key(1, {1: RIGHT}))
        self.assertIsNone(self.key(2))
        for f in range(300, 304):
            self.assertEqual(self.key(f), LEFT)
        self.c[29]["hp"] = 0
        self.assertIsNone(self.key(304))

    def test_no_takeover_at_the_well_or_when_a_partner_is_absent(self):
        self.s["well"] = {"rim": {}}
        self.assertIsNone(self.key(1))
        del self.s["well"]
        del self.s["players"][2]
        self.assertIsNone(self.key(2))


class Sweep(unittest.TestCase):
    def group(self, seat=2, *, left=False):
        self.seat, self.action = seat, SpearSweep()
        self.s, self.c, self.m = scene(who=11, seat=seat)
        self.s["players"][seat].update(gauge_full=3, weapon_id_hint="0x0243")
        self.s["sprites"][0][5] = int(left)
        self.targets = self.s["enemies"] = []
        for n, role in enumerate((60, 56, 56), 1):
            self.c[27+n] = dict(role=role, form=role, hp=80)
            self.m[27+n] = body(133+(-1 if left else 1)*n*40, 183+4*n)
            self.targets.append(dict(slot=n, is_boss=False))

    def key(self, f, **kwargs):
        return self.action.poll(f, self.s, self.c, self.m, self.targets, seat=self.seat, **kwargs)

    def port(self, f, guarded=None, reasons=None, busy=()):
        return self.guard.poll(f, self.s, self.c, self.m, self.targets, guarded or {}, reasons or {}, busy)

    def start_port(self):
        self.group()
        self.s.update(chapter=5, phase_byte=0, section_signal=0)
        self.s["players"][2].update(lives_with_current=1, gauge_full=2)
        self.c[37]["hp"] = 35
        self.guard = GateCrowd()
        self.targets.pop()

    def militia(self):
        self.start_port()
        self.c[37]["hp"] = 30
        self.s["pause_combat"] = False
        self.s["players"][2].update(gauge_full=0, panel_closed=True, hud_item_id="0x0218",
                                    hud_item_count=1, selected_slot=1, inventory_slot_count=1,
                                    item_candidates=[dict(slot=1, id="0x0218", count=1)])
        self.targets.append(dict(slot=3, is_boss=False))
        for k in (28, 29, 30):
            self.c[k].update(role=59, form=59, hp=55)
            self.m[k] = body(310 + (k - 28) * 13, 188, mode=1 if k == 30 else 2)

    def test_use_selected_militia_once_for_three_fresh_shields(self):
        self.militia()
        self.assertEqual(self.port(100)[0], D)
        self.assertIsNone(self.port(101))
        self.s["players"][2]["hud_item_id"] = "0x022C"
        self.assertIsNone(self.port(140))

    def test_no_militia_action_for_a_split_or_damaged_rank_or_unconfirmed_selection(self):
        self.militia()
        for row, key, bad in ((self.c[30], "hp", 30), (self.c[29], "form", 58),
                              (self.m[28], "world_x", 15), (self.m[29], "world_y", 240),
                              (self.m[30], "mode", 8), (self.m[37], "mode", 3),
                              (self.s["players"][2], "hud_item_count", 2),
                              (self.s["players"][2], "panel_closed", False)):
            original = row[key]
            row[key] = bad
            self.assertIsNone(self.port(100))
            row[key] = original
        self.assertIsNone(self.port(100, guarded={2: LEFT | C}))
        self.assertIsNone(self.port(100, busy={2}))
        self.targets[2]["slot"] = 2
        self.assertIsNone(self.port(100))

    def pincer(self):
        self.start_port()
        self.s["players"][2]["gauge_full"] = 1
        self.c[37]["hp"] = 25
        self.c[29].update(role=60, form=60)
        for k, mode in ((30, 8), (31, 2)):
            self.c[k] = dict(role=53, form=53, hp=74)
            self.m[k] = body(24, 183, mode=mode)

    def test_last_bar_escapes_the_pincer_only_after_confirming_both_sides(self):
        self.pincer()
        self.assertEqual([self.port(f)[0] for f in range(7)][-1], RIGHT | B)
        self.assertFalse(self.guard.paid)
        self.s["players"][2]["gauge_full"] = 0
        self.port(10)
        self.assertTrue(self.guard.paid)
        self.pincer()
        for f in range(6):
            self.port(f)
        self.c[30]["hp"] = 0
        self.assertIsNone(self.port(6))
        self.assertIsNone(self.guard.sent)
        self.assertFalse(self.guard.paid)

    def test_last_bar_without_a_confirmed_pincer_is_reserved(self):
        for cause in ("health", "one", "same", "lane", "high", "missing", "duplicate", "defense"):
            with self.subTest(cause=cause):
                self.pincer()
                if cause == "health":
                    self.c[37]["hp"] = 35
                if cause == "one":
                    self.c[31]["hp"] = 0
                if cause == "same":
                    self.m[30]["world_x"] = 233
                if cause == "lane":
                    self.m[31]["world_y"] = 255
                if cause == "high":
                    self.m[30]["vertical_offset"] = -68
                if cause == "missing":
                    del self.m[31]["mode"]
                if cause == "duplicate":
                    self.targets[1] = self.targets[0]
                guard = {2: UP} if cause == "defense" else {}
                self.assertIsNone(self.port(0, guard))
                self.assertFalse(self.guard.paid)

    def test_port_uses_two_targets_and_verifies_first_spend_before_the_last_bar(self):
        self.start_port()
        p = self.s["players"][2]
        p["gauge_full"] = 1
        self.assertIsNone(self.port(0))
        p["gauge_full"] = 2
        self.assertIsNone(self.port(1, busy={2}))
        self.assertEqual(self.port(2)[0], DOWN)
        for f in range(3, 8):
            self.port(f)
        self.targets[1] = self.targets[0]
        self.assertIsNone(self.port(8))
        self.assertIsNone(self.guard.sent)
        self.start_port()
        self.assertEqual([self.port(f)[0] for f in range(7)][-1], RIGHT | B)
        self.s["players"][2]["gauge_full"] = 1
        self.assertIsNone(self.port(20))
        self.assertTrue(self.guard.paid)
        self.assertIsNone(self.port(250, {2: 0}))
        self.assertEqual(self.port(251)[0], DOWN)
        self.start_port()
        for f in range(7):
            self.port(f)
        self.s["players"][2]["gauge_full"] = 1
        self.assertIsNone(self.port(280))
        self.assertFalse(self.guard.paid)

    def test_port_respects_other_defenses_fights_and_lives(self):
        for issue in ("panel", "pair", "weapon", "life", "form", "boss", "entry", "other"):
            with self.subTest(stop=issue):
                self.start_port()
                if issue == "panel":
                    self.s["pause_combat"] = True
                if issue == "pair":
                    self.s["players"][1] = {}
                if issue == "weapon":
                    self.s["players"][2]["weapon_id_hint"] = "0x0242"
                if issue == "life":
                    self.s["players"][2]["lives_with_current"] = 2
                if issue == "form":
                    self.c[37]["form"] = 99
                if issue == "boss":
                    self.c[34] = dict(role=36, hp=1056)
                if issue == "entry":
                    self.s["section_signal"] = 1
                if issue == "other":
                    self.s["chapter"] = 4
                self.assertIsNone(self.port(1))
        self.start_port()
        self.c[28]["role"] = 53
        self.m[28]["mode"] = 3
        self.guard.paid = True
        self.assertIsNone(self.port(1, {2: DOWN}, {2: "箭矢"}))
        self.assertEqual(self.port(2, {2: DOWN}, {2: "近身迎击"})[0], RIGHT | C)
        self.m[28]["world_y"] += 50
        self.assertIsNone(self.port(3, {2: DOWN}, {2: "近身迎击"}))

    def test_interrupt_the_windup_once_before_a_rear_arrow_reaches_the_guard(self):
        self.start_port()
        self.guard.paid = True
        p = self.s["players"][2]
        p.update(gauge_full=1, center_x=308, lane_y=180)
        self.c[28].update(role=53, form=53)
        self.m[28] = body(self.m[37]["world_x"]+86, self.m[37]["world_y"], mode=3)
        self.targets[0]["shape"] = 0x4A1939
        arrow = [32, 140, 48, 6, 0, 0, 0x4EC72A]
        self.s["sprites"].append(arrow)
        self.assertEqual(self.port(20)[0], RIGHT | C)
        self.assertEqual(self.port(21, {2: RIGHT | C}, {2: "近身迎击"})[0], A)
        self.assertEqual(self.port(22)[0], RIGHT | C)
        self.assertEqual(self.port(23)[0], RIGHT | C)
        # A frame gap, a high arrow and a different pose leave the guard intact.
        self.assertEqual(self.port(28)[0], RIGHT | C)
        arrow[1] -= 30
        self.assertEqual(self.port(29)[0], RIGHT | C)
        arrow[1] += 30
        self.targets[0]["shape"] = 0x4A1BE9
        self.assertEqual(self.port(30)[0], RIGHT | C)
        self.targets[0]["shape"] = 0x4A1939
        self.assertIsNone(self.port(31, {2: LEFT | C}, {2: "飞箭"}))
        self.assertEqual(self.port(32)[0], RIGHT | C)
        p["gauge_full"] = 0
        self.assertEqual(self.port(33)[0], RIGHT | C)

    def riders(self, seat=2):
        self.group(seat)
        self.c[28].update(role=52, form=52, hp=60)
        self.c[35] = dict(role=54, form=54, hp=45)
        self.s["edge_attacks"] = [dict(slot=1), dict(slot=8)]
        self.m[35] = body(371, 225, mode=3, z=-42)

    def ride(self, f, **kwargs):
        return self.action.poll_riders(f, self.s, self.c, self.m, seat=self.seat, **kwargs)

    def test_rider_edge_warnings_share_slots_and_require_real_targets(self):
        for seat in range(1, 5):
            self.riders(seat)
            self.assertEqual([self.ride(f) for f in range(10)],
                             [DOWN]*3 + [DOWN | RIGHT]*3 + [RIGHT | B]*3 + [None])
            self.assertIsNone(self.ride(279))
            self.assertEqual(self.ride(280), DOWN)
        for cause in ("duplicate", "dead", "weak", "far", "high", "lane", "rear", "role", "bar"):
            with self.subTest(cause=cause):
                self.riders()
                if cause == "duplicate":
                    self.s["edge_attacks"] = [dict(slot=1), dict(slot=1)]
                elif cause == "dead":
                    self.c[35]["hp"] = 0
                elif cause == "weak":
                    self.c[35]["hp"] -= 1
                elif cause == "far":
                    self.m[35]["world_x"] += 1
                elif cause == "high":
                    self.m[35]["vertical_offset"] -= 1
                elif cause == "lane":
                    self.m[35]["world_y"] += 1
                elif cause == "rear":
                    self.m[35]["world_x"] = 39
                elif cause == "role":
                    self.c[35]["role"] = 63
                elif cause == "bar":
                    self.s["players"][2]["gauge_full"] = 2
                self.assertIsNone(self.ride(0))

    def _pair(self):
        self.riders()
        self.s.update(chapter=3, phase_byte=1, section_signal=2)
        self.s["players"][1] = dict(self.s["players"][2], character_id=5)
        self.s["players"][2]["lives_with_current"] = 1
        self.m[36] = body(40, 183)
        for slot in (31, 32):
            self.c[slot] = dict(role=52, form=52, hp=60)
            self.m[slot] = body(10, 185)
        self.c[36] = dict(role=5, form=5, hp=30)
        self.c[37]["hp"] = 61

    def cover(self, f, guarded=()):
        return self.action.cover_partner(f, self.s, self.c, self.m, self.s["players"], guarded)

    def _landing_pair(self):
        self._pair()
        self.m[36] = body(202, 172)
        self.m[37] = body(133, 190, z=-85)
        self.m[28] = body(275, 190)
        self.c[35].update(role=52, form=52)

    def yields(self, f=0):
        return self.action.give_room(f, self.s, self.c, self.m, self.s["players"])

    def test_hold_the_basic_hit_until_the_spear_lands_and_starts_casting(self):
        self._landing_pair()
        self.assertTrue(self.yields())
        self.m[37]["vertical_offset"] = 0
        self.assertFalse(self.yields())
        for f in range(7):
            self.assertIsNotNone(self.cover(f))
            self.assertTrue(self.yields(f))
        self.assertFalse(self.yields(7))
        self.assertIsNone(self.cover(7, {2: 0}))
        self.assertFalse(self.yields(7))
        self.m[37]["vertical_offset"] = -8
        self.assertFalse(self.yields(8))

    def test_a_second_life_an_unavailable_spear_or_one_rider_keeps_both_inputs(self):
        for reason in ("dead", "reserve", "form", "busy", "weapon", "low", "single", "lower",
                       "other", "unknown", "too_far", "stunned", "height", "well", "attack"):
            with self.subTest(reason=reason):
                self._landing_pair()
                if reason == "dead":
                    self.c[36]["hp"] = 0
                elif reason == "reserve":
                    self.s["players"][2]["lives_with_current"] = 2
                elif reason == "form":
                    self.c[37]["form"] = 27
                elif reason == "busy":
                    self.s["players"][1]["open_panel"] = "items"
                elif reason == "weapon":
                    self.s["players"][2]["weapon_id_hint"] = None
                elif reason == "low":
                    self.s["players"][2]["gauge_full"] = 2
                elif reason == "single":
                    self.s["edge_attacks"] = [dict(slot=1)]
                elif reason == "lower":
                    self.c[37]["hp"] = 26
                elif reason == "other":
                    self.c[35]["role"] = 53
                elif reason == "unknown":
                    self.s["players"][2]["sprite_index"] = None
                elif reason == "too_far":
                    self.m[36]["world_x"] += 98
                elif reason == "stunned":
                    self.m[36]["mode"] = 8
                elif reason == "height":
                    self.m[37]["vertical_offset"] = -120
                elif reason == "well":
                    self.s["well"] = {"rim": True}
                elif reason == "attack":
                    self.m[35]["mode"] = 8
                self.assertFalse(self.yields())

    def test_take_the_first_wave_only_when_the_spear_can_protect_the_partner(self):
        self._pair()
        self.assertEqual([self.cover(f) for f in range(7)],
                         [DOWN]*3 + [DOWN | RIGHT]*3 + [RIGHT | B])
        self.assertIsNone(self.cover(7, {2: 0}))
        self.assertIsNone(self.cover(8))
        self.c[36]["hp"] = 88
        del self.c[31], self.c[32]
        self.assertEqual(self.cover(281), DOWN)
        for cause in ("weaker", "both_hurt", "reserve", "well", "other_wave", "gone", "panel",
                      "earlier", "late", "alone", "reserve_gauge", "cover", "close", "unknown"):
            with self.subTest(cause=cause):
                self._pair()
                if cause == "weaker":
                    self.c[36]["hp"] = 67
                elif cause == "both_hurt":
                    self.c[37]["hp"] = 36
                elif cause == "reserve":
                    self.s["players"][2]["lives_with_current"] = 2
                elif cause == "well":
                    self.s["well"] = {"rim": True}
                elif cause == "other_wave":
                    self.c[28]["role"] = 53
                elif cause == "gone":
                    self.c[36]["hp"] = 0
                elif cause == "panel":
                    self.s["players"][1]["open_panel"] = True
                elif cause == "earlier":
                    self.s["phase_byte"] = 0
                elif cause == "late":
                    self.s["section_signal"] = 4
                elif cause == "alone":
                    del self.s["players"][1]
                elif cause == "close":
                    self.m[36]["world_x"] = 123
                elif cause == "unknown":
                    del self.m[36]["world_x"]
                elif cause == "reserve_gauge":
                    self.s["players"][2]["gauge_full"] = 2
                self.assertIsNone(self.cover(0, {2: 0} if cause == "cover" else ()))

    def test_rider_recheck_and_no_late_b(self):
        for cause in ("overlap", "outside", "hurt", "weapon", "covered", "gap", "face", "guard"):
            for reach, maximum in ((238, 255), (290, 300)):
                with self.subTest(cause=cause, reach=reach):
                    self.riders()
                    self.m[35]["world_x"] = 133 + reach
                    for f in range(6):
                        self.assertIsNotNone(self.ride(f, reach=reach))
                    self.m[35]["world_x"] = 133 + maximum
                    if cause in ("overlap", "covered"):
                        self.c[29].update(role=53, form=53, hp=60)
                        self.c[28]["hp"] = 0
                    if cause == "covered":
                        self.c[30].update(role=52, form=52, hp=65)
                        self.c[35]["hp"] = 0
                    elif cause == "outside":
                        self.m[35]["world_x"] += 1
                    elif cause == "hurt":
                        self.c[37]["hp"] -= 1
                    elif cause == "weapon":
                        self.s["players"][2]["weapon_id_hint"] = "0x0242"
                    elif cause == "face":
                        self.s["sprites"][0][5] = 1
                    pad = self.ride(7 if cause == "gap" else 6, reach=reach,
                                    guarded={2: 0} if cause == "guard" else ())
                    self.assertEqual(pad, RIGHT | B if cause == "overlap" else None)

    def test_rider_and_bridge_retries_do_not_interfere(self):
        self.riders()
        self.assertEqual(self.ride(1), DOWN)
        self.assertIsNone(self.key(1))
        self.c[28].update(role=60, form=60)
        self.assertEqual(self.key(2), DOWN)

    def test_motion_mirrors_for_any_selected_seat(self):
        for seat in range(1, 5):
            for left in (True, False):
                self.group(seat, left=left)
                side = LEFT if left else RIGHT
                self.assertEqual([self.key(f) for f in range(10)],
                                 [DOWN]*3 + [DOWN | side]*3 + [side | B]*3 + [None])
                self.assertIsNone(self.key(11))

    def test_grounded_unoccupied_owner_and_real_front_group(self):
        for case in ("low", "hero", "form", "weapon", "ally", "dead", "duplicate", "behind",
                     "distant", "lane", "air", "busy", "guard", "missing", "boss", "dialogue"):
            with self.subTest(case=case):
                self.group()
                p = self.s["players"][2]
                if case == "low":
                    p["gauge_full"] = 2
                elif case == "hero":
                    p["character_id"] = 2
                elif case == "form":
                    self.c[37]["form"] = 32
                elif case == "weapon":
                    p["weapon_id_hint"] = None
                elif case == "ally":
                    self.c[30]["role"] = 13
                elif case == "dead":
                    self.c[30]["hp"] = 0
                elif case == "duplicate":
                    self.targets[2] = self.targets[1]
                elif case == "behind":
                    self.m[30]["world_x"] = 70
                elif case == "distant":
                    self.m[30]["world_x"] = 364
                elif case == "lane":
                    self.m[30]["world_y"] = 231
                elif case == "air":
                    self.m[37]["vertical_offset"] = -8
                elif case == "missing":
                    p["sprite_index"] = None
                elif case == "boss":
                    self.targets[0]["is_boss"] = True
                elif case == "dialogue":
                    self.s["prompt"] = "dialogue"
                self.assertIsNone(self.key(8, busy={2} if case == "busy" else (),
                                           guarded={2: 0} if case == "guard" else ()))

    def test_no_late_b_after_interruption_or_handover(self):
        for cause in ("guard", "hurt", "spent", "handover", "missed", "scene"):
            with self.subTest(cause=cause):
                self.group()
                self.assertEqual(self.key(0), DOWN)
                self.assertIsNone(self.key(0))
                if cause == "hurt":
                    self.c[37]["hp"] -= 1
                elif cause == "spent":
                    self.s["players"][2]["gauge_full"] = 2
                elif cause == "handover":
                    self.seat = 1
                elif cause == "scene":
                    self.s["transition"] = "room"
                self.assertIsNone(self.key(2 if cause == "missed" else 1,
                                           guarded={2} if cause == "guard" else ()))
                self.seat = 2
                self.s["transition"] = None
                self.assertIsNone(self.key(3))

    def test_recheck_the_group_and_owner_before_pressing_b(self):
        for cause in ("behind", "facing", "weapon", "form", "life", "guard"):
            with self.subTest(cause=cause):
                self.group()
                for f in range(6):
                    self.assertIsNotNone(self.key(f))
                if cause == "behind":
                    for k in (28, 29, 30):
                        self.m[k]["world_x"] -= 200
                elif cause == "facing":
                    self.s["sprites"][0][5] = 1
                elif cause == "weapon":
                    self.s["players"][2]["weapon_id_hint"] = "0x0242"
                elif cause == "form":
                    self.c[37]["form"] = 29
                elif cause == "life":
                    self.s["players"][2]["lives_with_current"] = 2
                self.assertIsNone(self.key(6, guarded={2} if cause == "guard" else ()))
                self.assertIsNone(self.key(7))


if __name__ == "__main__":
    unittest.main()
