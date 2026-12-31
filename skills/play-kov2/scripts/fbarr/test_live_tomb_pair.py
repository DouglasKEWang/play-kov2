"""Two-seat Zuo Ci. Keep the original single survivor's route and aerial defence intact."""
import unittest

if __package__:
    from .live_duo import Controller
    from .live_tomb_pair import BankExit, Bears, TombPair, bear_cover, shore_pair, writ
    from .pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from .test_live_tactics import body, pack, scene
else:
    from live_duo import Controller
    from live_tomb_pair import BankExit, Bears, TombPair, bear_cover, shore_pair, writ
    from pgm import A, B, C, DOWN, LEFT, RIGHT, UP
    from test_live_tactics import body, pack, scene


def prepare(distance=-185):
    s, c, m = scene(who=5)
    t, cc, mm = scene(seat=2)
    s.update(chapter=6, chapter_signal=6, phase_byte=2, section_signal=6,
             boss=dict(name="左慈", hp_pixels=704, slot=1))
    s["players"][1].update(weapon_id_hint="0x0262", gauge_full=5)
    s["players"][2] = t["players"][2]
    s["players"][2].update(weapon_id_hint="0x0243", gauge_full=0)
    s["enemies"][0]["is_boss"] = True
    c[37] = cc[37]
    c[28].update(role=44, form=44, hp=704)
    m.update({28: body(600 + distance, 192, 2, -85), 36: body(600, 192), 37: body(600, 192)})
    return s, c, m


def after_crane(holder=1):
    s, c, m = prepare()
    s.update(timer_hint=8, enemies=[], boss=None,
             drops=[dict(kind="seal_refill", center_x=105, lane_y=174)])
    c[28].update(hp=1)
    carrier = s["players"][holder]
    pack(carrier, ("0x0230", 2), ("0x0233", 1), ("0x023A", 1))
    pack(s["players"][3-holder], ("0x0231", 2))
    return s, c, m


class CaveApproachTests(unittest.TestCase):
    @staticmethod
    def pair():
        s, c, m = prepare(130)
        s.update(section_signal=6, boss=None, enemies=[])
        for seat in (1, 2):
            s["players"][seat]["gauge_full"] = 1
        s["players"][1]["weapon_id_hint"] = "0x024D"
        c[29] = dict(hp=120, role=65, form=65)
        m[28] = body(640, 200, 1, -85)
        m[29] = body(680, 170, 1, -20)
        m[36], m[37] = body(600, 188), body(600, 213)
        return s, c, m

    def test_cut_off_the_guard_before_the_crane_portrait(self):
        for start in (10, 1957):
            s, c, m = self.pair()
            ai = TombPair()
            self.assertEqual(ai.poll(start, s, c, m)[1:], (UP, UP))
            m[29] = body(665, 182, 2)
            self.assertEqual(ai.poll(start + 1, s, c, m)[1:], (DOWN, UP))
            m[36] = body(600, 188, 8)
            self.assertEqual(ai.poll(start + 2, s, c, m)[1:], (0, UP))
            self.assertNotIn(1, ai.follow)
            c[29]["hp"] = 0
            s["boss"] = dict(name="左慈", hp_pixels=704)
            m[28] = body(680, 190, 2, -85)
            ai.poll(start + 3, s, c, m)
            self.assertEqual((ai.line.fan, ai.line.lance), (90, 80))
            self.assertFalse(ai.follow)

    def test_same_slots_on_oil_route_or_stale_crane_do_not_start_an_escort(self):
        for change in (dict(section_signal=5), dict(pause_combat=True),
                       dict(boss=dict(name="左慈")), dict(transition=True)):
            s, c, m = self.pair()
            ai = TombPair()
            ai.poll(0, dict(s, **change), c, m)
            self.assertIsNone(ai.cave_slot)
        for guard in (body(900, 170, 1, -20), body(680, 170, 3), {}):
            s, c, m = self.pair()
            ai = TombPair()
            ai.poll(1, s, c, {**m, 29: guard})
            self.assertIsNone(ai.cave_slot)
        s, c, m = self.pair()
        ai = TombPair()
        ai.poll(0, s, c, m)
        c[28]["hp"] = 0
        ai.poll(1, s, c, m)
        self.assertIsNone(ai.cave_slot)

    def test_bears_at_opposite_edges_turn_back_only_free_players(self):
        s, c, m = self.pair()
        s.update(phase_byte=8, section_signal=7, camera=dict(x=600))
        for k in (28, 29):
            c[k].update(role=67, form=67)
        m.update({28: body(1090, 207, 8, -18), 29: body(584, 247),
                  36: body(917, 200, 3), 37: body(895, 200)})
        keys = RIGHT | A, RIGHT
        self.assertEqual(bear_cover(s, c, m, keys)[1:], (RIGHT | A, LEFT | DOWN))
        for front in (body(1050, 207), body(1000, 207, 8)):
            self.assertIsNone(bear_cover(s, c, {**m, 28: front}, keys))
        m[29] = body(688, 247)
        self.assertIsNone(bear_cover(s, c, m, keys))

    def test_side_step_does_not_abort_the_partners_attack(self):
        s, c, m = self.pair()
        s.update(phase_byte=8, section_signal=8)
        c[28].update(role=67, form=67)
        c[29]["hp"] = 0
        m[28] = body(754, 187, 3)
        keys = RIGHT, UP | A
        self.assertEqual(bear_cover(s, c, m, keys)[1:], (DOWN, UP | A))
        for change in (dict(section_signal=7), dict(boss=dict(name="孙权")), dict(pause_combat=True)):
            self.assertIsNone(bear_cover(dict(s, **change), c, m, keys))
        m[36] = body(600, 188, 6, -10)
        self.assertIsNone(bear_cover(s, c, m, keys))


class ShoreTests(unittest.TestCase):
    def ready(self):
        s, c, m = prepare()
        s.update(phase_byte=4, section_signal=4, enemies=[], boss=None, timer_hint=8,
                 camera=dict(x=1600, y=7), sprites=[(-66, 134, 192, 123, 22, 0, 0x7A98E6)])
        for seat, x in ((1, 316), (2, 192)):
            s["players"][seat].update(center_x=x, lane_y=180, panel_closed=True, position_valid=True)
            m[seat+35] = body(1023+x, 187)
        c[28].update(role=55, form=55, hp=0)
        return s, c, m

    def test_early_bank_still_requires_the_empty_shore_and_matching_fan_and_spear(self):
        s, c, m = self.ready()
        s["section_signal"] = 3
        c[36]["hp"] = 11
        self.assertIsNone(shore_pair(s, c, m))
        s["players"][1]["weapon_id_hint"] = "0x024C"
        self.assertEqual(shore_pair(s, c, m)[1:], (UP | LEFT, UP | RIGHT))
        self.assertIsNone(shore_pair(dict(s, enemies=[dict(slot=1)]), c, m))
        self.assertIsNone(shore_pair(dict(s, timer_hint=19), c, m))
        self.assertIsNone(shore_pair(dict(s, sprites=[]), c, m))

    def test_ice_fan_can_leave_a_cleared_bank_when_it_stays_in_section_three(self):
        s, c, m = self.ready()
        s["section_signal"] = 3
        s["players"][1]["weapon_id_hint"] = "0x024D"
        self.assertIsNone(shore_pair(s, c, m))
        s["timer_hint"] = 7
        self.assertEqual(shore_pair(s, c, m)[1:], (UP | LEFT, UP | RIGHT))
        self.assertIsNone(shore_pair(dict(s, edge_attacks=[dict(slot=4)]), c, m))

    def test_bridge_body_must_be_still_and_invisible_then_recheck_the_bank(self):
        s, c, m = self.ready()
        s.update(section_signal=3, timer_hint=7)
        k = BankExit()
        c[34] = dict(role=56, form=56, hp=61)
        m[34] = body(1188, 184)
        for f in range(100, 130):
            self.assertIsNone(k.poll(f, s, c, m))
        self.assertEqual(k.poll(130, s, c, m)[1:], (UP | LEFT, UP | RIGHT))
        self.assertEqual(c[34]["hp"], 61)
        m[34]["world_x"] += 1
        self.assertIsNone(k.poll(131, s, c, m))
        self.assertIsNone(k.poll(132, dict(s, enemies=[dict(slot=7)]), c, m))
        self.assertIsNone(k.poll(180, s, c, m))
        m[34]["mode"] = 3
        for f in range(181, 220):
            self.assertIsNone(k.poll(f, s, c, m))

    def test_healthy_pair_regroups_before_leaving_the_raft(self):
        s, c, m = self.ready()
        s["players"][1]["weapon_id_hint"] = "0x024C"
        for one, two in ((44, 30), (12, 34), (12, 5)):
            with self.subTest(one=one, two=two):
                c[36]["hp"], c[37]["hp"] = one, two
                self.assertIsNone(shore_pair(dict(s, section_signal=3), c, m))
                self.assertEqual(shore_pair(s, c, m)[1:], (UP | LEFT, UP | RIGHT))

    def test_two_paths_converge_even_between_arrow_flashes(self):
        s, c, m = self.ready()
        self.assertEqual(shore_pair(s, c, m)[1:], (UP | LEFT, UP | RIGHT))
        s["players"][1]["center_x"] = 224
        self.assertEqual(shore_pair(s, c, m)[1:], (UP, UP | RIGHT))

    def test_never_pull_a_survivor_or_fighting_pair_out(self):
        s, c, m = self.ready()
        for alt in (dict(players={2: s["players"][2]}), dict(timer_hint=31), dict(sprites=[]),
                    dict(phase_byte=2), dict(section_signal=3), dict(hit_lanes=[{}]),
                    dict(transition=True), dict(enemies=[{}]), dict(pause_combat=True)):
            self.assertIsNone(shore_pair(dict(s, **alt), c, m))
        for change in (dict(open_panel=True), dict(position_valid=False), dict(form_hint=32),
                       dict(character_id=6), dict(pose_hint=3)):
            both = {1: dict(s["players"][1], **change), 2: s["players"][2]}
            self.assertIsNone(shore_pair(dict(s, players=both), c, m))
        self.assertIsNone(shore_pair(s, c, {**m, 37: body(1200, 187, 2, -28)}))
        c[28].update(hp=3)
        m[28] = body(1200, 170)
        self.assertIsNone(shore_pair(s, c, m))


class WritTests(unittest.TestCase):
    def test_prefer_more_seals_even_in_full_bag(self):
        for i in (1, 2):
            s, c, m = after_crane(i)
            pack(s["players"][i], ("0x0230", 2), ("0x0233", 1), ("0x023A", 1),
                 ("0x0214", 1), ("0x021E", 2), ("0x022B", 2), ("0x022D", 2), ("0x022A", 3))
            self.assertEqual(writ(s, c, m), (i, s["drops"][0]))

    def test_yield_to_food_except_at_other_seat(self):
        s, c, m = after_crane()
        meal = dict(kind="food", center_x=258, lane_y=174)
        s["drops"].append(meal)
        self.assertIsNone(writ(s, c, m))
        s["players"][2]["center_x"] = 250
        c[37]["hp"] -= 1
        self.assertIsNone(writ(s, c, m))
        c[37]["hp"] += 10
        self.assertEqual(writ(s, c, m)[0], 1)
        m[36]["vertical_offset"] = -10
        self.assertIsNone(writ(s, c, m))

    def test_skip_uncertain_stock_and_tied_owners(self):
        s, c, m = after_crane()
        s["players"][1]["inventory_slot_count"] = 4
        self.assertIsNone(writ(s, c, m))
        s["players"][1]["spent_seals"] = [dict(slot=4, id="0x0232", count=0)]
        self.assertEqual(writ(s, c, m)[0], 1)
        pack(s["players"][2], ("0x0231", 1), ("0x0234", 2), ("0x0237", 1), ("0x022E", 3))
        self.assertIsNone(writ(s, c, m))

    def test_release_for_threats_or_unsafe_pickup(self):
        for update in (dict(chapter=5), dict(section_signal=7), dict(phase_byte=8),
                       dict(enemies=[{}]), dict(timer_hint=3), dict(transition=True),
                       dict(boss=dict(name="左慈")), dict(prompt="vote"), dict(pause_combat=True)):
            s, c, m = after_crane()
            s.update(update)
            self.assertIsNone(writ(s, c, m))
        s, c, m = after_crane()
        c[28]["hp"] = 704
        self.assertIsNone(writ(s, c, m))
        c[28]["hp"] = 1
        s["players"][2]["open_panel"] = True
        self.assertIsNone(writ(s, c, m))
        del s["players"][2]
        self.assertIsNone(writ(s, c, m))


class IceFanTests(unittest.TestCase):
    def prepared(self, distance=76, mode=2):
        s, c, m = prepare(distance)
        s["players"][1].update(weapon_id_hint="0x024D", gauge_full=2)
        s["players"][2].update(gauge_full=2)
        m[28]["mode"] = mode
        return s, c, m

    def test_cast_only_under_a_hovering_target_and_name_each_move(self):
        for delta in (75, -75):
            s, c, m = self.prepared(delta)
            ai = TombPair()
            moves = [ai.poll(f, s, c, m) for f in range(500, 509)]
            self.assertEqual(moves[0][0], "普通孔明暴风术 / 血赵云子龙朱雀")
            self.assertEqual([step[1:] for step in moves],
                             [(DOWN, DOWN)] * 4 + [(UP | B, UP | B)] * 4 + [(0, 0)])

    def test_flyby_is_not_a_cast_window(self):
        for mode in (1, 3):
            args = self.prepared(mode=mode)
            ai = TombPair()
            self.assertFalse(any((a | b) & B for _, a, b in (ai.poll(f, *args) for f in range(11))))

    def test_revalidate_on_the_attack_edge_and_stop_on_hp_loss(self):
        for field, value in (("mode", 3), ("vertical_offset", -130),
                             ("world_x", 820), ("world_y", 235)):
            s, c, m = self.prepared()
            ai = TombPair()
            for f in range(4):
                self.assertEqual(ai.poll(f, s, c, m)[1:], (DOWN, DOWN))
            m[28][field] = value
            self.assertEqual(ai.poll(4, s, c, m)[1:], (0, 0))
        s, c, m = self.prepared()
        ai = TombPair()
        for f in range(4):
            ai.poll(f, s, c, m)
        c[36]["hp"] -= 1
        s["players"][2]["gauge_full"] = 0
        self.assertEqual(ai.poll(4, s, c, m)[1:], (0, 0))

    def test_do_not_guess_an_unknown_weapon_or_charge(self):
        for seat in (1, 2):
            for value in (None, -1, True, 6):
                s, c, m = self.prepared()
                s["players"][seat]["gauge_full"] = value
                self.assertIsNone(TombPair().poll(82, s, c, m))
        for seat in (1, 2):
            s, c, m = self.prepared()
            s["players"][seat]["weapon_id_hint"] = None
            self.assertIsNone(TombPair().poll(123, s, c, m))

    def test_close_swordsman_is_handled_before_the_flying_target(self):
        s, c, m = self.prepared()
        c[29], m[29] = dict(role=65, form=65, hp=120), body(542, 191)
        ai = TombPair()
        label, a, b = ai.poll(0, s, c, m)
        self.assertEqual((a, b), (DOWN, DOWN))
        self.assertEqual(label, "普通孔明迎风掸尘 / 血赵云大鹏展翅")
        for f in range(1, 7):
            label, a, b = ai.poll(f, s, c, m)
        self.assertEqual((a, b), (LEFT | A, UP | A))

    def test_displaced_partner_gets_long_range_cover_until_a_gap(self):
        s, c, m = self.prepared()
        m[37]["world_x"] = 759
        ai = TombPair()
        self.assertEqual(ai.poll(53, s, c, m)[1], LEFT)
        m[37]["world_x"] = 600
        self.assertEqual(ai.poll(55, s, c, m)[1], DOWN)


class TombTests(unittest.TestCase):
    def test_lightning_is_relative_to_target_and_independent_of_start_time(self):
        for delta, target, first in ((-160, LEFT, 100), (163, RIGHT, 1000)):
            case = prepare(delta)
            actor = TombPair()
            commands = [actor.poll(f, *case)[1] for f in range(first, first + 10)]
            away = RIGHT if target == LEFT else LEFT
            self.assertEqual(commands[:9], [away] * 4 + [target | B] * 4 + [0])

    def test_foot_attack_is_not_a_jump_and_short_horizons_do_not_repeat_b(self):
        s, c, m = prepare(49)
        actor = TombPair()
        self.assertEqual(actor.poll(20, s, c, m)[1:], (LEFT, DOWN))
        commands = [actor.poll(f, s, c, m) for f in range(21, 28)]
        s["players"][1]["gauge_full"] = 0
        commands += [actor.poll(f, s, c, m) for f in range(28, 54)]
        self.assertEqual(commands[3][2], UP | A)
        self.assertFalse(any(row[1] & B for row in commands[8:]))
        self.assertFalse(any(row[2] & B for row in commands))

    def test_wrong_party_wrong_room_and_phantom_cranes_do_not_start(self):
        s, c, m = prepare()
        one, two = s["players"].values()
        for row, key, value in (
            (s, "chapter", 5), (s, "phase_byte", 8), (s, "section_signal", 9),
            (s, "second_boss", dict(name="孙权")), (s, "boss", dict(name="曹操")),
            (s, "transition", "clear"), (s, "prompt", "surrender"), (s, "position_suspended", True),
            (s, "players", {1: one}), (s, "players", {2: two}),
            (one, "weapon_id_hint", "0x0248"), (one, "open_panel", "items"), (one, "character_id", 14),
            (two, "weapon_id_hint", "0x025C"), (two, "character_id", 2), (two, "open_panel", "items"),
            (one, "gauge_full", 1), (two, "gauge_full", 1), (c[28], "hp", 0), (c[28], "hp", 1),
            (c[28], "form", 22), (c[28], "role", 46), (m[28], "vertical_offset", 0),
            (c[36], "hp", 0), (c[37], "hp", 0), (c[36], "role", 32),
            (c[37], "form", 39), (m[37], "mode", None), (c, 38, dict(hp=12)),
        ):
            with self.subTest(key=key, value=value):
                old = row.get(key)
                row[key] = value
                self.assertIsNone(TombPair().poll(30, s, c, m))
                if old is not None:
                    row[key] = old
                else:
                    row.pop(key)

    def test_stop_on_hp_loss_and_lost_target(self):
        s, c, m = prepare()
        pair = TombPair()
        for f in range(4):
            pair.poll(f, s, c, m)
        c[36]["hp"] -= 1
        self.assertEqual(pair.poll(4, s, c, m)[1], 0)
        c[28]["hp"] = 0
        self.assertIsNone(pair.poll(5, s, c, m))
        c[28]["hp"] = 1
        self.assertIsNone(pair.poll(6, s, c, m))

    def test_cold_resumption_requires_valid_gauge_again(self):
        s, c, m = prepare()
        pair = TombPair()
        self.assertIsNotNone(pair.poll(10, s, c, m))
        s["players"][1]["gauge_full"] = 0
        self.assertIsNone(pair.poll(500, s, c, m))

    def test_preserve_charge_if_opponent_changes_side_or_disappears(self):
        for condition in ("crossed", "spent", "too far", "pause", "target off scene"):
            s, c, m = prepare()
            pair = TombPair()
            for f in range(4):
                pair.poll(f, s, c, m)
            if condition == "crossed":
                m[28]["world_x"] = 710
            elif condition == "spent":
                s["players"][1]["gauge_full"] = 0
            elif condition == "too far":
                m[28]["world_x"] = 280
            elif condition == "pause":
                s["pause_combat"] = True
            else:
                c[28]["hp"] = 0
            action = pair.poll(4, s, c, m)
            self.assertFalse(action and action[1] & B, condition)

    def test_detect_sustained_attack_not_a_diving_crane(self):
        for y, key in ((209, DOWN), (240, UP)):
            s, c, m = prepare(-200)
            m[36]["world_y"] = y
            m[28].update(mode=3, world_y=y-4, vertical_offset=-85)
            s["enemies"][0]["shape"] = 0x455DEF
            self.assertEqual(TombPair().poll(0, s, c, m)[1], key)
            m[28]["vertical_offset"] = -57
            s["enemies"][0]["shape"] = 0x4522BB
            self.assertNotEqual(TombPair().poll(0, s, c, m)[1], key)

    def test_no_immediate_repeated_c_after_a_guard_opens_the_wheel(self):
        s, c, m = prepare()
        player = TombPair()
        player.poll(0, s, c, m)
        s["players"][1]["open_panel"] = "items"
        series = [player.poll(f, s, c, m)[1] for f in range(1, 30)]
        self.assertEqual(series[12], C)
        self.assertEqual(series.count(C), 1)
        self.assertEqual(sum(series), C)

    def test_a_lost_life_and_temporary_equipment_change_require_revalidation(self):
        s, c, m = prepare()
        player = TombPair()
        player.poll(10, s, c, m)
        s["players"][1]["gauge_full"] = 0
        c[37]["hp"] = 0
        self.assertIsNone(player.poll(11, s, c, m))
        c[37]["hp"] = 112
        self.assertIsNotNone(player.poll(12, s, c, m))
        s["players"][2]["weapon_id_hint"] = "0x025C"
        self.assertIsNone(player.poll(13, s, c, m))
        s["players"][2]["weapon_id_hint"] = "0x0243"
        self.assertIsNone(player.poll(14, s, c, m))

    def test_follow_active_crane_in_next_section_but_leave_finale_alone(self):
        s, c, m = prepare()
        pair = TombPair()
        pair.poll(1, s, c, m)
        s.update(section_signal=7)
        self.assertIsNotNone(pair.poll(2, s, c, m))
        s.update(phase_byte=8)
        self.assertIsNone(pair.poll(3, s, c, m))

    def test_never_start_from_hidden_or_duplicate_slots(self):
        s, c, m = prepare()
        s.update(boss=None, enemies=[])
        self.assertIsNone(TombPair().poll(40, s, c, m))
        s["enemies"] = [dict(slot=1)]
        self.assertIsNotNone(TombPair().poll(40, s, c, m))
        c[29], m[29] = c[28].copy(), m[28].copy()
        self.assertIsNone(TombPair().poll(40, s, c, m))

    def test_no_visible_boss_requires_the_same_still_airborne_target(self):
        s, c, m = prepare()
        actor = TombPair()
        actor.poll(0, s, c, m)
        s.update(boss=None, enemies=[])
        self.assertIsNotNone(actor.poll(1, s, c, m))
        self.assertIsNone(TombPair().poll(1, s, c, m))
        m[28]["vertical_offset"] = 0
        self.assertIsNone(actor.poll(2, s, c, m))

    def test_sustained_shape_stops_after_clearance(self):
        s, c, m = prepare()
        m[28].update(world_y=192, mode=3, vertical_offset=-85)
        m[36]["world_y"] = 225
        s["enemies"][0]["shape"] = 0x455833
        self.assertEqual(TombPair().poll(0, s, c, m)[1], 0)


class RearBearTests(unittest.TestCase):
    def setUp(self):
        self.case = prepare(-285)
        self.s, self.c, self.m = self.case
        self.s.update(phase_byte=8, section_signal=8, boss=None, enemies=[])
        self.c[28].update(role=67, form=67, hp=140)
        self.m[28].update(world_y=245, vertical_offset=0)
        for k in (36, 37):
            self.m[k]["world_y"] = 238

    def opposite_edges(self, weapon="0x024D"):
        self.s.update(section_signal=7, camera=dict(x=829, y=0))
        self.s["players"][1].update(weapon_id_hint=weapon)
        self.c[28]["hp"] = 140
        self.c[29] = dict(role=67, form=67, hp=41)
        self.m.update({28: body(790, 194), 29: body(1328, 230),
                       36: body(1231, 218), 37: body(1245, 219)})

    def last_wall(self):
        self.s.update(section_signal=6, camera=dict(x=718, y=0))
        self.m.update({28: body(734, 181, 8, -16),
                       36: body(746, 180), 37: body(752, 193)})

    def test_last_bear_at_wall_guard_and_rise_with_the_spear(self):
        self.last_wall()
        actor = Bears()
        for t in range(8):
            self.assertEqual(actor.poll(50+t, *self.case)[1:], (LEFT | C, DOWN if t < 4 else UP | A))
            self.m[28].update(mode=2, vertical_offset=0)
        self.m[37].update(mode=6, vertical_offset=-30)
        self.assertEqual(actor.poll(58, *self.case)[1:], (LEFT | C, 0))
        self.c[28]["hp"] = 0
        self.assertIsNone(actor.poll(59, *self.case))

    def test_wall_needs_a_single_bear_and_unbroken_observation(self):
        self.last_wall()
        for row, field, value in ((self.s, "pause_combat", True), (self.s, "section_signal", 8),
                                  (self.m[28], "mode", 3), (self.m[37], "world_y", 210),
                                  (self.m[36], "world_x", 725), (self.s["camera"], "x", 699),
                                  (self.s["players"][1], "weapon_id_hint", "0x024D"),
                                  (self.s["players"][2], "weapon_id_hint", "0x0242")):
            save = row[field]
            row[field] = value
            self.assertIsNone(Bears().poll(1, *self.case), (field, value))
            row[field] = save
        actor = Bears()
        self.assertIsNotNone(actor.poll(2, *self.case))
        self.m[28].update(mode=3)
        self.assertIsNone(actor.poll(4, *self.case))
        self.c[29] = dict(self.c[28])
        self.m[29] = body(768, 230)
        self.assertIsNone(Bears().poll(5, *self.case))

    def test_finish_the_weaker_flank_before_crossing_back(self):
        for weapon in ("0x024D", "0x0262"):
            self.opposite_edges(weapon)
            actor = Bears()
            self.assertEqual(actor.poll(12, *self.case)[1:], (RIGHT | A, RIGHT | A))
            self.s["enemies"] = []
            self.c[29]["hp"] = 1
            self.assertEqual(actor.poll(13, *self.case)[1:], (RIGHT | A, RIGHT | A))
            self.c[29]["hp"] = 0
            self.assertEqual(actor.poll(14, *self.case)[1:], (LEFT | UP, LEFT | UP))
            self.m[28].update(mode=3)
            self.m[36].update(world_x=945, world_y=200)
            self.m[37].update(world_x=948, world_y=200)
            self.assertEqual(actor.poll(15, *self.case)[1:], (LEFT | DOWN, LEFT | DOWN))
            self.m[28].update(mode=8, vertical_offset=-12)
            self.m[36].update(world_x=898)
            self.m[37].update(world_x=898)
            key = LEFT | A if weapon == "0x024D" else LEFT
            self.assertEqual(actor.poll(18, *self.case)[1:], (key, LEFT))
            self.c[28]["hp"] = 0
            self.assertIsNone(actor.poll(19, *self.case))

    def test_only_bears_at_opposite_edges_and_in_reach_can_start_the_turn(self):
        self.opposite_edges()
        for row, key, val in ((self.c[28], "hp", 55), (self.c[29], "hp", 72),
                              (self.m[28], "world_x", 848), (self.m[29], "world_x", 1260),
                              (self.m[36], "world_x", 1210), (self.m[37], "world_y", 171),
                              (self.m[28], "mode", 3), (self.s, "pause_combat", True),
                              (self.s["players"][1], "weapon_id_hint", "0x024C"),
                              (self.s["players"][2], "weapon_id_hint", "0x0242")):
            old = row[key]
            row[key] = val
            self.assertIsNone(Bears().poll(1, *self.case), (key, val))
            row[key] = old
        self.c[28]["hp"], self.c[29]["hp"] = 34, 30
        self.assertIsNotNone(Bears().poll(2, *self.case))

    def test_lower_lane_stops_at_reach_and_recovers_from_a_prior_overlap(self):
        actor = Bears()
        self.assertEqual(actor.poll(1, *self.case)[1:], (LEFT, LEFT))
        self.m[28].update(world_x=516, world_y=224, mode=8)
        self.assertEqual(actor.poll(2, *self.case)[1:], (0, 0))
        self.m[28].update(mode=2)
        self.assertEqual(actor.poll(3, *self.case)[1:], (LEFT | A, LEFT | A))
        self.m[28].update(world_x=600, world_y=229)
        self.m[36]["world_x"], self.m[37]["world_x"] = 606, 598
        for f in range(4, 23):
            actor.poll(f, *self.case)
        self.assertFalse(actor.separate)
        self.assertEqual(actor.poll(23, *self.case)[1:], (RIGHT | UP, LEFT | UP))
        self.s.update(boss=dict(name="曹操"))
        self.assertIsNone(actor.poll(24, *self.case))

    def raised_paw(self, weapon="0x0262"):
        self.s.update(section_signal=6, camera=dict(x=781, y=0))
        self.s["players"][1].update(weapon_id_hint=weapon)
        self.c[36]["hp"], self.c[37]["hp"] = 34, 62
        self.c[29] = dict(role=67, form=67, hp=19)
        self.m.update({28: body(828, 246, 3), 29: body(1311, 199),
                       36: body(942, 240), 37: body(996, 240)})

    def test_guard_near_caster_and_interrupt_paw_when_spear_is_in_reach(self):
        for weapon in ("0x024D", "0x0262"):
            self.raised_paw(weapon)
            actor = Bears()
            self.assertEqual(actor.poll(8, *self.case)[1:], (LEFT | C, LEFT))
            self.m[37]["world_x"] -= 9
            for f in range(9, 17):
                self.assertEqual(actor.poll(f, *self.case)[1:], (LEFT | C, DOWN if f < 13 else UP | A))
            self.assertEqual(actor.poll(17, *self.case)[1:], (LEFT | C, 0))
            self.m[28].update(mode=8, vertical_offset=-2)
            self.assertIsNone(actor.poll(18, *self.case))

    def test_never_preempt_nearby_second_bear_or_repeat_on_unchanged_attack(self):
        self.raised_paw()
        for row, key, val in ((self.m[28], "mode", 2), (self.m[28], "vertical_offset", -10),
                              (self.m[37], "world_y", 210), (self.m[29], "world_x", 1100),
                              (self.m[36], "mode", 3), (self.c[36], "hp", 70),
                              (self.s["players"][2], "open_panel", "items")):
            old = row[key]
            row[key] = val
            self.assertIsNone(Bears().poll(2, *self.case), (key, val))
            row[key] = old
        actor = Bears()
        self.m[37]["world_x"] -= 9
        self.assertEqual(actor.poll(0, *self.case)[1:], (LEFT | C, DOWN))
        for f in range(1, 22):
            actor.poll(f, *self.case)
        for f in range(22, 30):
            self.assertIsNone(actor.poll(f, *self.case))

    def test_bear_behind_us_and_frozen_bridge_unit_are_independent(self):
        self.c[32] = dict(role=48, form=48, hp=10)
        self.m[32] = body(1721, 195, 8, -67)
        actor = Bears()
        for f in range(24):
            self.assertIsNone(actor.poll(f, *self.case))
        self.assertIsNotNone(actor.poll(24, *self.case))
        self.m[32]["vertical_offset"] += 1
        self.assertIsNone(actor.poll(25, *self.case))
        self.s["edge_attacks"] = [dict(slot=5)]
        for f in range(26, 55):
            self.assertIsNone(actor.poll(f, *self.case))

    def test_only_the_ice_fan_reaches_the_last_bear_behind_the_camera_stop(self):
        self.s.update(section_signal=7, camera=dict(x=700, y=16))
        self.m.update({28: body(631, 171), 36: body(732, 182), 37: body(733, 182)})
        self.assertIsNone(Bears().poll(1, *self.case))
        self.s["players"][1]["weapon_id_hint"] = "0x024D"
        for row, key, value in ((self.s, "section_signal", 8), (self.s, "camera", None),
                                (self.m[28], "world_x", 616), (self.m[28], "world_y", 135),
                                (self.m[28], "vertical_offset", -50), (self.m[36], "mode", 3)):
            old = row[key]
            row[key] = value
            self.assertIsNone(Bears().poll(1, *self.case), key)
            row[key] = old
        actor = Bears()
        self.assertEqual(actor.poll(2, *self.case)[1:], (LEFT | A, 0))
        self.assertEqual(actor.poll(3, *self.case)[1:], (LEFT, 0))
        self.s["pause_combat"] = True
        self.assertEqual(actor.poll(4, *self.case)[1:], (0, 0))
        self.c[28]["hp"] = 0
        self.assertIsNone(actor.poll(5, *self.case))

    def test_hold_target_until_its_hp_is_zero_then_release(self):
        actor = Bears()
        self.assertEqual(actor.poll(700, *self.case)[1:], (LEFT, LEFT))
        self.m[28].update(world_x=479, mode=3)
        self.assertEqual(actor.poll(701, *self.case)[1:], (LEFT | UP, LEFT | UP))
        self.m[28].update(world_x=526, mode=2)
        self.assertEqual(actor.poll(702, *self.case)[1:], (LEFT | A, LEFT | A))
        self.assertEqual(actor.poll(703, *self.case)[1:], (LEFT, LEFT))
        self.c[28]["hp"] = 0
        self.assertIsNone(actor.poll(704, *self.case))

    def test_do_not_chase_other_bears_or_cut_across_the_kings(self):
        for role, hp in ((67, 140), (9, 1), (22, 704), (44, 704), (46, 1408)):
            with self.subTest(role=role):
                self.c[29] = dict(role=role, form=role, hp=hp)
                self.m[29] = body(651, 218)
                self.assertIsNone(Bears().poll(8, *self.case))
        self.c[29].update(role=44, form=44, hp=1)
        self.c[34] = dict(role=56, form=56, hp=62)
        self.assertIsNotNone(Bears().poll(8, *self.case))
        self.s["enemies"] = [dict(slot=7)]
        self.assertIsNone(Bears().poll(8, *self.case))

    def test_visible_front_bear_upper_lane_and_other_rooms_keep_their_normal_controls(self):
        for row, key, value in (
                (self.s, "phase_byte", 2), (self.s, "boss", dict(name="曹操")),
                (self.s, "prompt", "choice"), (self.s["players"][2], "open_panel", "items"),
                (self.c[36], "hp", 0), (self.c[28], "form", 68), (self.m[28], "world_y", 218),
                (self.m[28], "world_x", 850), (self.m[37], "world_x", 390)):
            old = row.get(key)
            row[key] = value
            self.assertIsNone(Bears().poll(245, *self.case), key)
            row[key] = old

    def test_upper_bear_requires_both_far_ahead_and_evades_toward_center(self):
        actor = Bears()
        self.m[28].update(world_y=190)
        self.assertIsNone(actor.poll(40, *self.case))
        self.m[28].update(world_x=230)
        self.assertEqual(actor.poll(41, *self.case)[1:], (LEFT | UP, LEFT | UP))
        self.m[28].update(world_x=475, mode=3)
        for k in (36, 37):
            self.m[k]["world_y"] = 178
        self.assertEqual(actor.poll(42, *self.case)[1:], (LEFT | DOWN, LEFT | DOWN))
        self.assertIsNone(actor.poll(500, *self.case))

    def test_close_up_stall_requires_both_on_ground_for_same_target(self):
        actor = Bears()
        self.m[28].update(world_x=220, world_y=176)
        actor.poll(100, *self.case)
        self.m[28].update(world_x=600)
        self.m[36].update(world_x=605, world_y=190)
        self.m[37].update(world_x=597, world_y=190)
        for f in range(101, 120):
            actor.poll(f, *self.case)
        self.assertFalse(actor.separate)
        self.m[36]["vertical_offset"] = -30
        actor.poll(120, *self.case)
        self.m[36]["vertical_offset"] = 0
        for f in range(121, 140):
            actor.poll(f, *self.case)
        self.assertFalse(actor.separate)
        self.assertEqual(actor.poll(140, *self.case)[1:], (RIGHT | UP, LEFT | UP))
        self.m[28]["mode"] = 3
        self.assertEqual(actor.poll(141, *self.case)[1:], (LEFT | A, RIGHT | A))
        self.assertIsNone(actor.poll(143, *self.case))

    def test_both_mission_sides_can_see_the_rear_target(self):
        for side in ("wei", "wu"):
            ctrl = Controller(side=side)
            self.assertEqual(ctrl.decide(100, *self.case), (LEFT, LEFT))
            self.assertIn("落单的熊", ctrl.label)
