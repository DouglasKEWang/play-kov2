"""Normal-input safeguards for a final spear user at the Nanjun gate."""
import unittest

if __package__:
    from .live_inventory import Items
    from .live_zhoutai import GateScholar, GateSpear, GateWind, MILITIA, NAVAL, TORTOISE, contact, guard_gate, hall_pressure, supply
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .test_live_tactics import body, pack, scene, throw
else:
    from live_inventory import Items
    from live_zhoutai import GateScholar, GateSpear, GateWind, MILITIA, NAVAL, TORTOISE, contact, guard_gate, hall_pressure, supply
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from test_live_tactics import body, pack, scene, throw


def gate(hp=32):
    s, c, m = scene(seat=2)
    s.update(chapter=5, chapter_signal=7, phase_byte=0, section_signal=1, boss=dict(name="周泰"))
    p = s["players"][2]
    p.update(gauge_full=0, weapon_id_hint="0x0243", hp_pixels=hp)
    pack(p, (throw.LOTUS, 2))
    c[37]["hp"] = hp
    c[28] = dict(role=36, form=36, hp=722)
    c[29] = dict(role=53, form=53, hp=80)
    c[35] = c[29].copy()
    m[28], m[29], m[35] = body(332, 197), body(242, 201), body(226, 174)
    return s, c, m


class BladeCover(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = gate(4)
        self.m[37] = body(300, 220)
        self.m[28] = body(510, 215, mode=8, z=-70)
        self.m[29] = body(170, 218, mode=3)
        self.s["sprites"][1][5] = 0
        self.s["enemies"] = [dict(slot=2, sprite_index=1, shape=0x4A1939)]

    def cover(self, **opts):
        return GateSpear().poll(80, self.s, self.c, self.m, **opts)

    def test_plain_jump_with_a_released_stick_against_the_back_thrust(self):
        self.assertEqual(self.cover()[0], B)
        self.assertIsNone(self.cover(previous=LEFT))
        self.assertIsNone(self.cover(busy=True))
        self.assertIsNone(self.cover(reserved=True))
        self.s["players"][2]["panel_closed"] = False
        self.assertIsNone(self.cover())

    def test_wrong_side_or_airborne_hero_does_not_trigger_a_jump(self):
        self.s["sprites"][1][5] = 1
        self.assertIsNone(self.cover())
        self.s["sprites"][1][5] = 0
        self.m[37]["vertical_offset"] = -6
        self.assertIsNone(self.cover())
        self.m[37]["vertical_offset"] = 0
        self.m[28]["world_x"] = 95
        self.assertIsNone(self.cover())

    def test_leave_the_lower_lane_when_a_guard_would_end_during_the_swing(self):
        self.c[37]["hp"] = 11
        self.m[28] = body(316, 180, mode=1)
        self.m[29] = body(343, 223, mode=3)
        self.s["sprites"][1][5] = 1
        self.s["enemies"][0]["shape"] = 0x4A0AC8
        spear = GateSpear()
        self.assertEqual(spear.poll(78, self.s, self.c, self.m, guarding=True,
                                    close_guard=True, previous=RIGHT | C)[0], UP)
        self.assertTrue(spear.blade_cover)
        self.m[37]["world_y"] = 204
        self.assertIsNone(spear.poll(79, self.s, self.c, self.m, guarding=True))
        self.assertFalse(spear.blade_cover)

    def test_reserve_ordinary_control_when_a_hit_is_not_lethal(self):
        for target, field, new in ((self.c[37], "hp", 12), (self.m[29], "mode", 8),
                                    (self.c[29], "hp", 0), (self.s, "section_signal", 2)):
            with self.subTest(field=field):
                old, target[field] = target[field], new
                self.assertIsNone(self.cover(guarding=True))
                target[field] = old


class PairWind(unittest.TestCase):
    def setUp(self):
        s, c, m = self.s, self.c, self.m = gate(16)
        ally, front, _ = scene(who=5, seat=1)
        s["players"][1] = ally["players"][1]
        s["players"][1].update(weapon_id_hint="0x024C")
        c[36] = dict(front[36], hp=20)
        m[36], m[37] = body(282, 175), body(514, 200)
        m[28], m[29] = body(586, 203, 3), body(125, 213)
        s["edge_attacks"] = [dict(slot=1, shape=0x34F4C8)]
        s["enemies"] = [dict(slot=2)]
        self.wind = GateWind()

    def act(self, f, keys=(LEFT | DOWN, LEFT)):
        return self.wind.poll(f, self.s, self.c, self.m, keys)

    def test_clear_direction_then_disperse_the_soldier_at_the_rear(self):
        self.assertEqual([self.act(f) for f in range(7)], [0, 0] + [DOWN]*4 + [UP | B])
        self.m[36]["mode"] = 6
        self.assertIsNone(self.act(7))
        self.m[36]["mode"] = 2
        self.assertIsNone(self.act(8))

    def test_both_threats_must_remain_in_place(self):
        for row, key, value in ((self.m[29], "world_x", 385), (self.m[28], "mode", 2),
                                (self.m[37], "world_y", 240), (self.c[29], "hp", 0),
                                (self.s["players"][2], "gauge_full", 1), (self.s, "edge_attacks", [])):
            before = row[key]
            row[key] = value
            self.assertIsNone(self.act(0))
            row[key] = before
        self.assertIsNone(self.act(0, (C, 0)))
        self.assertEqual(self.act(0), 0)
        self.assertIsNone(self.act(2))


class Gate(unittest.TestCase):
    def test_cut_and_rear_throw_override_lane_change_only_on_a_live_crossfire(self):
        for condition in ("pair", "low", "same", "height", "out", "gone", "guard", "reserved", "earlier"):
            with self.subTest(condition=condition):
                s, c, m = gate(8 if condition == "low" else 11)
                m[28] = body(49, 190, 3)
                m[29] = body(286 if condition != "same" else 28, 195, 3, -25 if condition == "height" else 0)
                s["enemies"] = [dict(slot=1, shape=0x34F4C8)]
                s["edge_attacks"] = [dict(slot=2, shape=0x4A3017 if condition == "earlier" else 0x4A3197)]
                if condition == "gone":
                    c[29]["hp"] = 0
                if condition == "out":
                    m[29]["world_y"] += 20
                spear = GateSpear()
                result = spear.poll(1, s, c, m, busy=False, guarding=condition == "guard",
                                    reserved=condition == "reserved")
                self.assertEqual(bool(result and result[0] == (A | B)), condition == "pair")
                if condition == "pair":
                    self.assertNotEqual(spear.poll(2, s, c, m, busy=False, guarding=False)[0], A | B)

    def test_hook_and_airborne_soldier_must_overlap_before_spending_health(self):
        for case in ("pair", "low", "early", "same", "spent", "hold", "far", "other", "busy"):
            with self.subTest(case=case):
                s, c, m = gate(8 if case == "low" else 24)
                m[28] = body(33, 184, 3)
                m[29] = body(15 if case == "same" else 303, 195, 3, -12 if case == "early" else -45)
                if case == "far":
                    m[29]["world_y"] += 24
                if case == "spent":
                    c[29]["hp"] = 0
                s["enemies"] = [dict(slot=1, shape=0x35DDDE)]
                s["edge_attacks"] = [dict(slot=2, shape=0x49DA13 if case != "other" else 0x49A261)]
                spear = GateSpear()
                result = spear.poll(1, s, c, m, guarding=case == "hold", reserved=case == "busy")
                self.assertEqual(bool(result and result[0] == A | B), case == "pair")
                if case == "pair":
                    self.assertNotEqual(spear.poll(2, s, c, m)[0], A | B)

    def test_hook_burst_needs_a_second_opponent_in_the_same_lane_and_reserve_health(self):
        for case in ("both", "one", "low", "wide", "early", "back", "busy", "guard", "bar"):
            with self.subTest(case=case):
                s, c, m = gate(12 if case == "low" else 19)
                s["enemies"][0].update(slot=1, shape=0x352602 if case != "early" else 0x349A89)
                m[37], m[28] = body(300, 179), body(448, 172, 3)
                m[29] = body(506, 215 if case == "wide" else 170)
                c[35]["hp"] = 0
                if case == "one":
                    c[29]["hp"] = 0
                if case == "back":
                    m[29]["world_x"] = 180
                if case == "bar":
                    s["players"][2]["gauge_full"] = 1
                spear = GateSpear()
                step = spear.poll(
                    40, s, c, m, guarding=case == "guard", reserved=case == "busy")
                self.assertEqual(bool(step and step[0] == (A | B)), case == "both")
                if case == "both":
                    self.assertNotEqual(spear.poll(41, s, c, m)[0], A | B)

    def test_thrower_on_the_far_side_of_a_distant_zhou_tai(self):
        s, c, m = gate(5)
        s["section_signal"] = 2
        c[28]["hp"] = 124
        m[37] = body(500, 210)
        m[28] = body(145, 206, 3, -24)
        m[29] = body(696, 210, 3)
        e = s["enemies"][0]
        e.update(slot=2, shape=0x4A2E0D)
        spear = GateSpear()
        self.assertEqual(UP | RIGHT, spear.poll(1, s, c, m)[0])
        e["shape"] = 0x4A3197
        m[37]["world_y"] = 183
        self.assertEqual(UP | RIGHT, spear.poll(2, s, c, m)[0])
        self.assertIsNone(spear.poll(3, s, c, m, guarding=True))
        self.assertIsNone(spear.poll(4, s, c, m, reserved=True))
        for row, key, value in (
                (m[29], "mode", 2), (m[29], "world_y", 215), (m[29], "vertical_offset", -20),
                (m[28], "world_x", 865), (c[28], "hp", 250), (e, "shape", 0x4A0635),
                (c[37], "hp", 12)):
            with self.subTest(key=key, value=value):
                saved = row[key]
                row[key] = value
                self.assertIsNone(GateSpear().poll(1, s, c, m))
                row[key] = saved

    def test_late_second_slash_with_a_three_man_press(self):
        s, c, m = gate(13)
        s["section_signal"] = 2
        c[28]["hp"] = 261
        m[28] = body(201, 174)
        m[29] = body(215, 194, 3)
        m[35] = body(191, 200)
        e = s["enemies"][0]
        e.update(slot=2, shape=0x4A1939)

        def step(guard=True, previous=RIGHT | C, reserved=False):
            return spear.poll(30, s, c, m, previous=previous, guarding=guard,
                              close_guard=guard, reserved=reserved)

        spear = GateSpear()
        self.assertEqual(A | B, step()[0])
        self.assertIsNone(spear.poll(31, s, c, m, previous=RIGHT | C, guarding=True, close_guard=True))
        spear = GateSpear()
        self.assertIsNone(step(previous=0))
        self.assertIsNone(step(reserved=True))
        for row, key, value in (
                (e, "shape", 0x4A0635), (m[29], "mode", 2), (m[35], "world_x", 103),
                (c[35], "hp", 0), (c[37], "hp", 8), (m[28], "world_y", 224),
                (c[28], "hp", 401), (s["players"][2], "gauge_full", 1)):
            with self.subTest(key=key, value=value):
                saved = row[key]
                row[key] = value
                self.assertIsNone(step())
                row[key] = saved

    def test_recent_block_keeps_facing_the_windup_without_opening_the_wheel(self):
        s, c, m = gate(30)
        c[28]["hp"] = 587
        m[28] = body(285, 198, 3)
        e = s["enemies"][0]
        e["shape"] = 0x34E141

        def poll(age, previous=RIGHT):
            gate_spear = GateSpear()
            gate_spear.frame = 99
            gate_spear.last_block = 100 - age, RIGHT | C
            return gate_spear.poll(100, s, c, m, previous=previous)[0]

        self.assertEqual(RIGHT, poll(9))
        e["shape"] = 0x34E3CD
        self.assertEqual(RIGHT, poll(16))
        self.assertEqual(RIGHT | C, poll(17))
        self.assertEqual(RIGHT | C, poll(9, 0))
        e["shape"] = 0x34E8B7
        self.assertEqual(RIGHT | C, poll(12))
        e["shape"] = 0x34E141
        m[28]["vertical_offset"] = -10
        self.assertEqual(RIGHT | C, poll(9))
        m[28]["vertical_offset"] = 0
        s["sprites"][1][5] = 0
        self.assertEqual(RIGHT | C, poll(9))

    def test_initial_ground_rush_is_blocked_even_with_one_bar(self):
        s, c, m = gate(30)
        s["players"][2]["gauge_full"] = 1
        c[28]["hp"] = 1056
        hero = m[37]
        foe = m[28] = body(hero["world_x"] + 253, hero["world_y"] - 4, 3)
        target = s["enemies"][0]
        spear = GateSpear()
        for i, shape in enumerate((0x352602, 0x35298C, 0x352C7E, 0x353092, 0x3532D6)):
            target["shape"] = shape
            self.assertEqual(RIGHT | C, spear.poll(i, s, c, m)[0])
            self.assertIsNone(spear.cast)
        for row, key, value in (
                (c[28], "hp", 1048), (foe, "world_y", hero["world_y"] + 26),
                (foe, "vertical_offset", -20), (target, "shape", 0x35DDDE), (s, "section_signal", 2)):
            with self.subTest(key=key, value=value):
                saved = row[key]
                row[key] = value
                self.assertIsNone(GateSpear().poll(1, s, c, m))
                row[key] = saved
        for option in ("busy", "guarding", "reserved"):
            self.assertIsNone(GateSpear().poll(1, s, c, m, **{option: True}))
        s["sprites"][1][5] = 0
        self.assertIsNone(GateSpear().poll(1, s, c, m))
        foe["world_x"] = hero["world_x"] - 106
        self.assertEqual(LEFT | C, GateSpear().poll(1, s, c, m)[0])

    def test_last_hit_opening_saves_meter_then_rechecks_rush(self):
        s, c, m = gate(5)
        s["players"][2]["gauge_full"] = 1
        c[28]["hp"] = 1056
        m[28] = body(375, 203)
        spear = GateSpear()
        self.assertIn("靠近", spear.poll(100, s, c, m)[1])
        self.assertIsNone(spear.cast)
        m[28]["world_x"] = 207
        for f in range(101, 105):
            key, name = spear.poll(f, s, c, m)
            self.assertIn("猛龙出闸", name)
            self.assertFalse(key & B)
        m[28]["mode"] = 3
        self.assertIsNone(spear.poll(105, s, c, m))
        self.assertIsNone(spear.cast)
        m[28]["mode"] = 2
        spear = GateSpear()
        for f in range(1, 6):
            key, _ = spear.poll(f, s, c, m)
        self.assertTrue(key & B)
        for hp, boss in ((9, 1056), (5, 1040)):
            c[37]["hp"] = hp
            c[28]["hp"] = boss
            self.assertIn("日月双华", GateSpear().poll(1, s, c, m)[1])

    def test_move_off_the_arc_while_two_swordsmen_close(self):
        s, c, m = gate(25)
        s["edge_attacks"] = [dict(slot=1, shape=0x354644)]
        m[28] = body(365, 203, 3, -32)
        m[35] = body(100, 185, 8)
        self.assertEqual(GateSpear.evade_arc(s, c, m), UP)
        m[28]["world_y"] = 176
        self.assertEqual(GateSpear.evade_arc(s, c, m), DOWN)
        for target, key, value in (
                (m[28], "world_y", 155), (m[28], "vertical_offset", 0),
                (s["edge_attacks"][0], "shape", 0x35DDDE), (s, "second_boss", True),
                (m[29], "mode", 8), (m[35], "world_x", 180), (c[35], "hp", 0),
                (s["players"][2], "gauge_full", 1), (s["players"][2], "position_valid", False)):
            with self.subTest(key=key, value=value):
                old = target.get(key)
                target[key] = value
                self.assertIsNone(GateSpear.evade_arc(s, c, m))
                target[key] = old

    def test_close_crossfire_is_not_an_isolated_back_turn(self):
        for case in ("valid", "edge", "guard", "plan", "low", "face", "actor", "alone", "different_lane", "far"):
            with self.subTest(case=case):
                s, c, m = gate(34)
                s["enemies"] = [dict(slot=1, shape=0x34E141, sprite_index=1)]
                s["sprites"][0][5] = 1
                m[28], m[29] = body(191, 191, mode=3), body(-31, 196)
                if case == "edge":
                    s["edge_attacks"], s["enemies"] = s["enemies"], []
                elif case == "low":
                    c[37]["hp"] = 24
                elif case == "face":
                    s["sprites"][0][5] = 0
                elif case == "actor":
                    s["sprites"][1][5] = 0
                elif case == "alone":
                    c[29]["hp"] = 0
                elif case == "different_lane":
                    m[29]["world_y"] -= 40
                elif case == "far":
                    m[28]["world_x"] += 90
                skill = GateSpear()
                step = skill.poll(10, s, c, m, guarding=case == "guard", reserved=case == "plan")
                self.assertEqual(bool(step and step[0] == (A | B)), case in ("valid", "edge"))
                if case == "valid":
                    self.assertNotEqual(A | B, skill.poll(11, s, c, m)[0])

    def near_guard(self):
        s, c, m = gate(26)
        m[28], m[29] = body(137, 162), body(167, 192, mode=3)
        s["enemies"].append(dict(slot=2, sprite_index=1, shape=0x4A0635))
        c[29]["hp"] = 10
        skill = GateSpear()
        skill.poll(10, s, c, m)
        return skill, s, c, m

    def test_strike_after_retreat_rechecks_the_opposite_lane_and_target(self):
        skill, s, c, m = self.near_guard()
        skill.poll(11, s, c, m, previous=RIGHT | C)
        for tick in range(12, 22):
            skill.poll(tick, s, c, m, previous=UP)
        for tick in range(22, 27):
            key, _ = skill.poll(tick, s, c, m, previous=LEFT | UP if tick == 22 else DOWN,
                                guarding=True, close_guard=True)
            self.assertEqual(DOWN if tick < 26 else UP | A, key)
        m[37]["mode"] = 3
        self.assertIsNone(skill.poll(27, s, c, m, guarding=True, close_guard=True))
        self.assertIsNone(skill.counter)

    def test_retain_other_guards_or_skip_if_the_old_contact_is_gone(self):
        for case in ("other", "drop", "strong", "cross", "no_step", "old", "swing", "panel",
                     "guard", "busy", "behind", "wrong", "air", "another_lane", "gauge"):
            with self.subTest(case=case):
                skill, s, c, m = self.near_guard()
                skill.poll(11, s, c, m, previous=LEFT | C if case == "wrong" else RIGHT | C)
                if case == "drop":
                    c[29]["hp"] = 0
                elif case == "strong":
                    c[29]["hp"] = 80
                elif case == "cross":
                    m[28]["world_y"] += 24
                elif case == "swing":
                    m[28]["mode"] = 3
                elif case == "panel":
                    s["players"][2]["open_panel"] = "items"
                elif case == "behind":
                    s["sprites"][0][5] = 1
                elif case == "air":
                    m[29]["vertical_offset"] = -14
                elif case == "another_lane":
                    m[29]["world_y"] += 68
                elif case == "gauge":
                    s["players"][2]["gauge_full"] = 1
                skill.poll(36 if case == "old" else 12, s, c, m, busy=case == "busy",
                           guarding=case != "guard", close_guard=case != "other",
                           previous=LEFT if case == "no_step" else LEFT | UP)
                self.assertIsNone(skill.counter)

    def test_counter_expires_before_an_unconfirmed_button_press(self):
        skill, s, c, m = self.near_guard()
        skill.poll(11, s, c, m, previous=RIGHT | C)
        self.assertEqual(DOWN, skill.poll(12, s, c, m, previous=LEFT | DOWN,
                                          guarding=True, close_guard=True)[0])
        c[37]["hp"] -= 1
        self.assertIsNone(skill.poll(13, s, c, m, previous=DOWN, guarding=True, close_guard=True))
        self.assertIsNone(skill.counter)

    def flank(self, hp=24, hook=False):
        s, c, m = gate(hp)
        m[37] = body(400, 220, mode=3)
        m[29] = body(480, 223, mode=8)
        m[28] = body(245, 228, mode=3 if hook else 2)
        s["enemies"] = [dict(slot=1, shape=0x35E052 if hook else 0x34A0D1)]
        return s, c, m

    def test_break_a_confirmed_chain_turn_then_launch(self):
        s, c, m = self.flank()
        skill = GateSpear()
        self.assertEqual(0, skill.poll(10, s, c, m, chain_slot=2)[0])
        self.assertEqual(0, skill.poll(11, s, c, m)[0])
        m[37]["mode"] = 2
        self.assertEqual(LEFT, skill.poll(12, s, c, m)[0])
        s["sprites"][0][5] = 1
        for f in range(13, 17):
            self.assertEqual(DOWN, skill.poll(f, s, c, m)[0])
        self.assertEqual(UP | A, skill.poll(17, s, c, m)[0])
        m[37]["mode"] = 6
        self.assertIsNone(skill.poll(18, s, c, m))

    def test_active_hook_steps_diagonally_until_it_ends(self):
        for left in (True, False):
            with self.subTest(left=left):
                s, c, m = self.flank(hook=True)
                if not left:
                    s["sprites"][0][5] = 1
                    m[29]["world_x"] -= 160
                    m[28]["world_x"] += 310
                skill = GateSpear()
                self.assertEqual(0, skill.poll(10, s, c, m, chain_slot=2)[0])
                m[37]["mode"] = 2
                self.assertEqual(UP | (LEFT if left else RIGHT), skill.poll(11, s, c, m)[0])
                m[28]["mode"] = 2
                self.assertIsNone(skill.poll(12, s, c, m))

    def test_no_turn_from_unknown_target_or_unverified_crossfire(self):
        for case in ("busy", "guard", "plan", "bad_slot", "front", "missing", "no_hit", "dead",
                     "boss", "same_side", "hurt", "low", "flying", "hook", "stage", "gauge"):
            with self.subTest(case=case):
                s, c, m = self.flank(hook=case == "hook")
                skill = GateSpear()
                if case == "front":
                    s["sprites"][0][5] = 1
                elif case == "missing":
                    s["players"][2]["sprite_index"] = None
                elif case == "no_hit":
                    m[29]["mode"] = 2
                elif case == "dead":
                    c[29]["hp"] = 0
                elif case == "boss":
                    c[28]["role"] = 35
                elif case == "same_side":
                    m[29]["world_x"] = 330
                elif case == "hurt":
                    m[37]["mode"] = 8
                elif case == "low":
                    c[37]["hp"] = 32
                elif case == "flying":
                    m[28]["vertical_offset"] = -8
                elif case == "hook":
                    s["enemies"][0]["shape"] = 0x34E141
                elif case == "stage":
                    s["section_signal"] = 2
                elif case == "gauge":
                    s["players"][2]["gauge_full"] = 1
                self.assertIsNone(skill.poll(11, s, c, m, busy=case == "busy",
                                             guarding=case == "guard", reserved=case == "plan",
                                             chain_slot=0 if case == "bad_slot" else 2))

    def test_drop_the_turn_on_an_interruption(self):
        for case in ("gap", "death", "change", "menu", "cross", "damage", "guard", "lane", "expired"):
            with self.subTest(case=case):
                s, c, m = self.flank()
                skill = GateSpear()
                self.assertEqual(0, skill.poll(24, s, c, m, chain_slot=2)[0])
                if case == "death":
                    c[37]["hp"] = 0
                elif case == "change":
                    s["players"][2]["weapon_id_hint"] = "0x0240"
                elif case == "menu":
                    s["players"][2]["open_panel"] = "items"
                elif case == "cross":
                    m[28]["world_x"] = 555
                elif case == "damage":
                    c[37]["hp"] -= 4
                elif case == "lane":
                    m[28]["world_y"] += 55
                elif case == "expired":
                    for f in range(25, 85):
                        self.assertEqual(0, skill.poll(f, s, c, m)[0])
                tick = 85 if case == "expired" else 26 if case == "gap" else 25
                self.assertIsNone(skill.poll(tick, s, c, m, guarding=case == "guard"))
                self.assertIsNone(skill.turn)

    def test_blade_requires_a_facing_attacker_and_the_nearby_boss(self):
        s, c, m = self.flank()
        m[37]["mode"] = 2
        m[28] = body(320, 245)
        m[29] = body(520, 214, mode=3)
        s["enemies"].append(dict(slot=2, shape=0x4A0AC8, sprite_index=1))
        skill = GateSpear()
        self.assertEqual(RIGHT | C, skill.poll(15, s, c, m)[0])
        s["sprites"][1][5] = 0
        self.assertIsNone(skill.poll(16, s, c, m))
        s["sprites"][1][5] = 1
        m[28]["world_y"] += 30
        self.assertIsNone(skill.poll(17, s, c, m))

    def test_ground_throw_and_suspended_boss(self):
        s, c, m = self.flank(16)
        m[37]["mode"] = 2
        m[28] = body(280, 225, mode=8, z=-32)
        m[29] = body(502, 223, mode=3)
        s["enemies"].append(dict(slot=2, shape=0x4A2E0D, sprite_index=1))
        s["sprites"][0][5] = 1
        skill = GateSpear()
        self.assertEqual(RIGHT, skill.poll(5, s, c, m)[0])
        s["sprites"][0][5] = 0
        self.assertEqual(A, skill.poll(6, s, c, m)[0])
        m[28]["vertical_offset"] = -120
        self.assertIsNone(skill.poll(7, s, c, m))

    def test_dash_burst_needs_recent_guard_rear_soldier_and_more_than_eight_hp(self):
        for case in ("valid", "no_rear", "last", "no_guard", "old"):
            with self.subTest(case=case):
                s, c, m = self.flank(8 if case == "last" else 16)
                m[37]["mode"] = 2
                m[29] = body(535, 224)
                if case == "no_rear":
                    c[29]["hp"] = 0
                skill = GateSpear()
                skill.poll(50, s, c, m)
                skill.poll(51, s, c, m, previous=0 if case == "no_guard" else LEFT | C)
                tick = 58 if case == "old" else 55
                for f in range(52, tick):
                    skill.poll(f, s, c, m, previous=LEFT)
                m[28]["mode"] = 3
                s["enemies"][0]["shape"] = 0x352602
                key = skill.poll(tick, s, c, m, previous=LEFT)[0]
                self.assertEqual(A | B if case == "valid" else LEFT | C, key)

    def test_fast_second_hook_releases_the_old_direction(self):
        s, c, m = gate(34)
        s["enemies"] = [dict(slot=1, shape=0x35DDDE)]
        m[28] = body(m[37]["world_x"] + 78, m[37]["world_y"] + 3, mode=3)
        skill = GateSpear()
        self.assertEqual(RIGHT | C, skill.poll(1, s, c, m)[0])
        m[28]["mode"] = 2
        self.assertIsNone(skill.poll(2, s, c, m, previous=RIGHT | C))
        self.assertIsNone(skill.poll(3, s, c, m, previous=LEFT | DOWN))
        m[28]["mode"] = 3
        self.assertEqual(0, skill.poll(4, s, c, m, previous=LEFT | DOWN)[0])
        self.assertEqual(RIGHT | C, skill.poll(5, s, c, m, previous=0)[0])

    def test_hook_does_not_wait_on_missing_history_or_new_attack(self):
        for mode in ("gap", "other", "front", "far", "injured", "first", "menu"):
            with self.subTest(mode=mode):
                s, c, m = gate(34)
                s["enemies"] = [dict(slot=1, shape=0x35DDDE)]
                m[28] = body(m[37]["world_x"] + 78, m[37]["world_y"] + 3, mode=3)
                skill = GateSpear()
                skill.poll(1, s, c, m)
                m[28]["mode"] = 2
                skill.poll(2, s, c, m, previous=0 if mode == "first" else RIGHT | C)
                m[28]["mode"] = 3
                if mode == "other":
                    s["enemies"][0]["shape"] = 0x34E141
                elif mode == "far":
                    m[28]["world_x"] += 90
                elif mode == "injured":
                    c[37]["hp"] = 14
                elif mode == "menu":
                    s["players"][2].update(open_panel="items", panel_closed=False)
                action = skill.poll(9 if mode == "gap" else 3, s, c, m,
                                    previous=RIGHT if mode == "front" else LEFT)
                if mode == "menu":
                    self.assertIsNone(action)
                elif mode == "injured":
                    self.assertIn(action[0], (UP, DOWN))
                else:
                    self.assertEqual(action[0], RIGHT | C)

    def test_hall_looks_both_ways_before_moving_up(self):
        for case in ("left", "right", "last", "far", "ally", "wrong", "dead", "leap", "idle",
                     "other_lane", "unknown", "stairs", "health", "other_path", "menu"):
            with self.subTest(case=case):
                s, c, m = gate(50)
                s.update(phase_byte=1, section_signal=3, boss=None)
                m[37] = body(745, 403)
                p = s["players"][2]
                p["lane_y"] = 180
                slot = 35 if case == "last" else 28
                m[slot] = body(745 + (220 if case == "right" else -220), 405, mode=3)
                c[slot] = dict(role=53, hp=80)
                if case == "far":
                    m[slot]["world_x"] = 401
                elif case == "ally":
                    c[36] = dict(hp=3)
                elif case == "wrong":
                    c[slot]["role"] = 60
                elif case == "dead":
                    c[slot]["hp"] = 0
                elif case == "leap":
                    m[slot]["vertical_offset"] = -33
                elif case == "idle":
                    m[slot]["mode"] = 2
                elif case == "other_lane":
                    m[slot]["world_y"] = 360
                elif case == "unknown":
                    m[slot]["world_y"] = None
                elif case == "stairs":
                    p["lane_y"] = 127
                elif case == "health":
                    c[37]["hp"] = 0
                elif case == "other_path":
                    s["phase_byte"] = 4
                elif case == "menu":
                    p["open_panel"] = "items"
                self.assertEqual(hall_pressure(s, c, m), case in ("left", "right", "last"))

    def test_unconfirmed_boss_owner_or_temporary_form_cannot_take_control(self):
        for case in ("hidden", "boss", "dead", "player", "spare", "partner", "life", "weapon",
                     "jump", "stun", "phase", "vote", "lost", "meter", "invalid"):
            with self.subTest(case=case):
                s, c, m = gate()
                p = s["players"][2]
                if case == "hidden":
                    s["boss"] = None
                elif case == "boss":
                    c[28]["role"] = 35
                elif case == "dead":
                    c[28]["hp"] = 1
                elif case == "player":
                    p["character_id"] = 2
                elif case == "spare":
                    c[38] = dict(hp=2)
                elif case == "partner":
                    s["players"][1] = {}
                elif case == "life":
                    p["lives_with_current"] = 2
                elif case == "weapon":
                    p["weapon_id_hint"] = "0x0242"
                elif case == "jump":
                    m[37]["vertical_offset"] = -12
                elif case == "stun":
                    m[37]["mode"] = 8
                elif case == "phase":
                    s["phase_byte"] = 1
                elif case == "vote":
                    s["prompt"] = "choice"
                elif case == "lost":
                    m[28].pop("world_y")
                elif case == "meter":
                    p["gauge_full"] = False
                elif case == "invalid":
                    c[37]["form"] = 2
                self.assertIsNone(contact(s, c, m))
                self.assertIsNone(supply(s, c, m, True))
                self.assertIsNone(GateSpear().poll(1, s, c, m))

    def test_sweep_rechecks_side_and_lane_before_spending_the_last_bar(self):
        for case in ("ok", "turn", "lane", "injury", "gap", "guard", "menu"):
            with self.subTest(case=case):
                s, c, m = gate(43)
                s["players"][2]["gauge_full"] = 1
                tactic = GateSpear()
                for f in range(1, 7):
                    keys, _ = tactic.poll(f, s, c, m)
                    self.assertFalse(keys & B)
                if case == "turn":
                    m[28]["world_x"] = 22
                elif case == "lane":
                    m[28]["world_y"] = 228
                elif case == "injury":
                    c[37]["hp"] -= 1
                move = tactic.poll(9 if case == "gap" else 7, s, c, m, busy=case == "menu",
                                   guarding=case == "guard")
                self.assertEqual(move and move[0], RIGHT | B if case == "ok" else None)

    def test_facing_and_last_slot_are_required_for_a_pair_of_targets(self):
        s, c, m = gate(43)
        self.assertEqual(supply(s, c, m, False).slots, (29, 35))
        m[35]["world_x"] = 43
        self.assertIsNone(supply(s, c, m, True))
        m[35].update(world_x=253, vertical_offset=-61)
        self.assertIsNone(supply(s, c, m, True))
        m[35].update(vertical_offset=0)
        m[28]["world_x"] = 208
        self.assertIsNone(supply(s, c, m, True))

    def test_nearby_reinforcements_veto_the_wheel_before_use(self):
        s, c, m = gate()
        pack(s["players"][2], (throw.LOTUS, 1), (NAVAL, 1), (MILITIA, 1))
        self.assertEqual(supply(s, c, m, True).code, NAVAL)
        self.assertNotEqual(supply(s, c, m, False).code, NAVAL)
        m[35].update(mode=3)
        self.assertNotEqual(supply(s, c, m, True).code, NAVAL)
        m[28].update(mode=3)
        self.assertNotEqual(supply(s, c, m, True).code, NAVAL)

    def test_special_items_need_verified_selection_and_one_real_deduction(self):
        for code in (NAVAL, MILITIA, TORTOISE):
            with self.subTest(code=code):
                s, c, m = gate(4)
                pack(s["players"][2], (code, 1))
                aim = supply(s, c, m, False)
                self.assertEqual((aim.code, aim.slots), (code, (28,)))
                wheel = Items()
                ids = {2: (11, 13, 1)}
                self.assertEqual(wheel.start(20, s, c, ids, aim)[0], D)
                wheel.finish(20, (0, D))
                wheel.observe(21, s, c, m, ids, {2})
                self.assertIsNotNone(wheel.pending)
                self.assertFalse(wheel.stats)
                pack(s["players"][2])
                wheel.observe(22, s, c, m, ids, {2})
                self.assertIsNone(wheel.pending)
                self.assertEqual(sum(wheel.stats.values()), 1)
                self.assertFalse(wheel.flight)

    def test_no_artifact_before_critical_health_or_when_replaced(self):
        s, c, m = gate(12)
        pack(s["players"][2], (TORTOISE, 1))
        self.assertIsNone(supply(s, c, m, False))
        c[37]["hp"] = 4
        aim = supply(s, c, m, False)
        c[28]["role"] = 22
        self.assertIsNone(Items().start(30, s, c, {2: (11, 13, 1)}, aim))

    def test_back_out_before_the_blades_and_only_burst_when_flanked(self):
        s, c, m = gate(12)
        s.update(section_signal=2)
        m[28] = body(96, 188, mode=8)
        tactic = GateSpear()
        self.assertEqual(tactic.poll(1, s, c, m)[0], RIGHT)
        m[29] = body(171, 192, mode=3)
        self.assertEqual(tactic.poll(2, s, c, m)[0], A | B)
        self.assertNotEqual(tactic.poll(3, s, c, m)[0], A | B)
        c[37]["hp"] = 8
        self.assertNotEqual(tactic.poll(122, s, c, m)[0], A | B)
        c[37]["hp"] = 12
        m[29]["world_x"] = 89
        self.assertNotEqual(tactic.poll(123, s, c, m)[0], A | B)

    def test_flight_holds_a_lane_then_releases_when_the_boss_leaves(self):
        s, c, m = gate(4)
        s["section_signal"] = 2
        c[28]["hp"] = 36
        m[28].update(mode=8, vertical_offset=-102)
        tactic = GateSpear()
        keys = [tactic.poll(i, s, c, m)[0] for i in range(5)]
        self.assertEqual(keys, [DOWN]*4 + [UP | A])
        c[28]["hp"] = 0
        self.assertIsNone(tactic.poll(5, s, c, m))


class LastScholarAtNanjun(unittest.TestCase):
    def setUp(self):
        self.p = dict(character_id=5, lives_with_current=1, position_valid=True, gauge_full=1,
                      hp_pixels=47, weapon_id_hint="0x0248", panel_closed=True)
        pack(self.p, ("0x022C", 5), ("0x0230", 0))
        self.e = dict(slot=1, shape=0x4E1D13, sprite_index=0)
        self.s = dict(chapter=5, chapter_signal=7, phase_byte=0, section_signal=0,
                      players={1: self.p}, enemies=[self.e], sprites=[(0, 0, 0, 0, 0, 1)])
        self.c = {36: dict(role=5, form=5, hp=47), 28: dict(role=59, form=59, hp=35)}
        self.m = {36: body(104, 192), 28: body(209, 188, 3, -57)}

    def response(self):
        return guard_gate(self.s, self.c, self.m, 0)

    def test_only_a_live_jump_toward_the_survivor(self):
        self.assertEqual(self.response()[0], RIGHT | C)
        self.s["sprites"][0] = (0, 0, 0, 0, 0, 0)
        self.assertIsNone(self.response())
        self.m[28]["world_x"] = 25
        self.assertEqual(self.response()[0], LEFT | C)
        self.m[28]["world_y"] += 44
        self.assertIsNone(self.response())

    def test_other_players_and_unspent_seal_do_not_trigger(self):
        self.s["players"][2] = {}
        self.assertIsNone(self.response())
        self.s["players"].pop(2)
        self.c[37] = dict(hp=1)
        self.assertIsNone(self.response())
        self.c.pop(37)
        pack(self.p, ("0x0230", 1))
        self.assertIsNone(self.response())
        pack(self.p, ("0x022C", 4))
        self.assertIsNone(self.response())

    def test_different_actor_location_or_menu(self):
        for name, value in (("weapon_id_hint", "0x024C"), ("form_hint", "夏侯惇"),
                            ("character_id", 16), ("lives_with_current", 2), ("open_panel", "items")):
            self.s["players"][1] = dict(self.p, **{name: value})
            self.assertIsNone(self.response())
        self.s["players"][1] = self.p
        for name, value in (("chapter", 6), ("chapter_signal", 5), ("phase_byte", 6),
                            ("boss", {"name": "周泰"}), ("transition", True)):
            self.assertIsNone(guard_gate(dict(self.s, **{name: value}), self.c, self.m, A))

    def test_thrower_must_be_in_the_same_lane(self):
        self.e.update(shape=0x4A2E0D)
        self.c[28].update(role=53, form=53)
        self.m[28] = body(274, 190, 3)
        self.assertEqual(self.response()[0], RIGHT | C)
        self.m[28]["world_y"] += 44
        self.assertIsNone(self.response())

    def passage(self):
        self.ai = GateScholar()
        self.c[36]["hp"] = 33
        self.s.update(phase_byte=1, section_signal=4)
        self.p.update(center_x=400, lane_y=158)
        self.c[28].update(role=58, form=58)
        self.c[29] = dict(role=58, form=58, hp=55)
        self.m[36], self.m[28], self.m[29] = body(500, 180), body(370, 183, 3), body(250, 199)
        self.e.update(shape=0x4D72A1)
        self.s["sprites"] = [[0] * 7, [0] * 7]
        self.s["enemies"].append(dict(slot=2, shape=0x4D2DDE, sprite_index=1))

    def test_wall_bolt_requires_both_spears_and_a_live_charge(self):
        self.passage()
        for obj, key, value in ((self.p, "center_x", 220), (self.p, "gauge_full", 0),
                                (self.p, "weapon_id_hint", "0x024C"), (self.c[29], "hp", 0),
                                (self.m[29], "world_y", 212), (self.m[28], "world_x", 335),
                                (self.e, "shape", 0x4D2DDE), (self.s["sprites"][0], 5, 1),
                                (self.s, "section_signal", 3), (self.s, "phase_byte", 0)):
            old = obj[key]
            obj[key] = value
            self.assertIsNone(self.decide(1))
            obj[key] = old
        self.c[37] = {"hp": 1}
        self.assertIsNone(self.decide(2))
        self.c.pop(37)
        self.s["players"][2] = {}
        self.assertIsNone(self.decide(3))
        self.s["players"].pop(2)
        keys = [self.decide(f)[0] for f in range(4, 12)]
        self.assertIn(B, [key & B for key in keys])
        self.assertIsNone(self.decide(12))
        self.assertIsNone(self.decide(180))

    def test_wall_bolt_stops_on_an_interruption(self):
        self.passage()
        self.assertIsNotNone(self.decide(0))
        self.s["transition"] = True
        self.assertIsNone(self.decide(1))
        self.s["transition"] = False
        self.assertIsNone(self.decide(2))

    def test_only_a_low_corner_and_a_live_incoming_dive(self):
        self.passage()
        self.p.update(center_x=34, lane_y=202)
        self.c[28].update(role=70, form=70, hp=12)
        self.s["sprites"][0][5] = 1
        self.m[28] = body(628, 180, 3, -90)
        self.assertEqual(self.decide(0)[0], RIGHT | C)
        for obj, key, value in ((self.p, "center_x", 220), (self.p, "lane_y", 152),
                                (self.m[28], "mode", 2), (self.m[28], "world_y", 206),
                                (self.m[28], "vertical_offset", -10), (self.c[28], "hp", 0),
                                (self.s["sprites"][0], 5, 0)):
            old = obj[key]
            obj[key] = value
            self.assertIsNone(self.decide(1))
            obj[key] = old

    def test_approach_then_turn_only_at_the_visible_upper_arrow(self):
        self.passage()
        self.s.update(section_signal=5, camera={"x": 1600, "y": 90}, sprites=[], enemies=[])
        self.m[36]["world_x"] = 1902
        self.s["sprites"] = [(277, 84, 48, 49, 7, 2, 0x568180)]
        self.assertIsNone(self.decide(0))
        self.s["sprites"] = [(277, 84, 48, 49, 7, 2, 0x56819A)]
        self.s["enemies"].append(self.e)
        self.assertIsNone(self.decide(1))
        self.s["enemies"].clear()
        self.m[36]["world_x"] = 1886
        self.assertEqual(self.decide(2)[0], RIGHT)
        self.m[36]["world_x"] = 1902
        self.assertEqual(self.decide(3)[0], UP)
        self.s["sprites"] = [[0] * 7]
        self.assertEqual(self.decide(8)[0], UP)
        self.assertIsNone(self.decide(220))
        self.s["phase_byte"] = 2
        self.assertIsNone(self.decide(10))

    def test_split_two_grounded_spears_before_committing_to_a_strike(self):
        self.passage()
        self.s.update(phase_byte=3, section_signal=5)
        self.p.update(center_x=280, lane_y=184)
        self.s["sprites"][1][5] = 1
        self.m[28], self.m[29] = body(376, 174), body(526, 181)
        self.assertEqual(self.decide(0)[0], UP)
        for obj, key, value in ((self.p, "lane_y", 150), (self.s["sprites"][1], 5, 0),
                                (self.m[29], "mode", 8), (self.m[28], "world_y", 212),
                                (self.m[28], "vertical_offset", -18), (self.m[29], "world_x", 450),
                                (self.s, "section_signal", 6), (self.c[29], "hp", 0)):
            old = obj[key]
            obj[key] = value
            self.assertIsNone(self.decide(1))
            obj[key] = old

    def test_guard_only_the_incoming_ground_dash_at_the_stairs(self):
        self.passage()
        self.s.update(phase_byte=3, section_signal=6)
        self.c[28].update(role=53, form=53)
        self.e["shape"] = 0x4A1939
        self.assertEqual(self.decide(1)[0], LEFT | C)
        for obj, k, v in ((self.e, "shape", 0x4A2E0D), (self.s["sprites"][0], 5, 1),
                          (self.m[28], "world_x", 350), (self.m[28], "world_y", 204),
                          (self.s, "section_signal", 5), (self.s, "chapter", 6),
                          (self.p, "weapon_id_hint", "0x024C")):
            old = obj[k]
            obj[k] = v
            self.assertIsNone(self.decide(2))
            obj[k] = old

    def test_follow_the_bend_only_after_the_stair_fight_ends(self):
        self.passage()
        self.s.update(phase_byte=3, section_signal=6)
        self.p.update(center_x=406, lane_y=159)
        self.m[36] = body(1712, 184)
        self.assertIsNone(self.decide(0))
        self.s["enemies"] = []
        self.assertEqual(self.decide(1)[0], RIGHT | DOWN)
        for obj, key, value in ((self.p, "lane_y", 198), (self.p, "center_x", 320),
                                (self.m[36], "world_x", 1490), (self.m[36], "mode", 8),
                                (self.s, "section_signal", 5)):
            old = obj[key]
            obj[key] = value
            self.assertIsNone(self.decide(2))
            obj[key] = old
        self.s["hit_lanes"] = [True]
        self.assertIsNone(self.decide(3))

    def test_wait_for_two_beasts_and_a_confirmed_meter_change(self):
        self.passage()
        self.s.update(phase_byte=3, section_signal=6)
        self.p.update(center_x=197, lane_y=193, sprite_index=2, gauge_full=2)
        self.s["sprites"].append([0, 0, 0, 0, 0, 1, 0])
        for k in (28, 29):
            self.c[k].update(role=69, form=69, hp=112)
        self.m[28], self.m[29] = body(451, 179), body(382, 212, 1)
        self.assertIsNone(self.decide(0))
        self.m[29]["mode"] = 2
        self.assertIsNotNone(self.decide(1))
        self.assertIsNone(self.decide(140))
        self.p["gauge_full"] = 1
        self.assertIsNotNone(self.decide(141))
        self.p["gauge_full"] = 0
        self.assertIsNone(self.decide(300))

    def duel(self):
        self.c[36]["hp"] = 17
        self.c[28].update(role=36, form=36, hp=1056)
        self.e.update(shape=0x349E21)
        self.s.update(section_signal=1, boss={"name": "周泰"})
        self.m[28] = body(187, 188)
        self.p.update(gauge_full=2, sprite_index=1)
        self.s["sprites"].append((0, 0, 0, 0, 0, 0))
        self.ai = GateScholar()

    def decide(self, f):
        return self.ai.poll(f, self.s, self.c, self.m)

    def test_near_edge_charge_requires_a_live_throw_and_no_reserve(self):
        self.duel()
        self.s.update(section_signal=3)
        self.c[36]["hp"] = 6
        self.p.update(center_x=390, lane_y=160, gauge_full=0)
        self.m[28] = body(349, 195, 8)
        self.c[29] = dict(role=53, form=53, hp=60)
        self.m[29] = body(-106, 198, 3)
        thrown = dict(slot=2, shape=0x4A3197)
        self.s["enemies"].append(thrown)
        charge = [356, 158, 32, 16, 31, 0, 0x4A2FF3]
        self.s["sprites"] = [[0] * 7, [0] * 7, charge]
        self.assertEqual(self.decide(0)[0], B)
        for obj, key, value in ((self.p, "center_x", 240), (self.c[36], "hp", 20),
                                (self.m[28], "mode", 2), (self.s, "section_signal", 1),
                                (self.p, "gauge_full", 1), (self.c[29], "hp", 0),
                                (thrown, "shape", 0x49997A), (charge, 1, 100), (charge, 4, 7)):
            old = obj[key]
            obj[key] = value
            self.assertIsNone(self.decide(1))
            obj[key] = old

    def test_remote_attack_must_face_the_scholar_and_leave_room_below(self):
        self.duel()
        self.s.update(section_signal=3)
        self.c[36]["hp"] = 6
        self.p.update(gauge_full=0, lane_y=155)
        self.m[28] = body(374, 190, 3)
        self.e["shape"] = 0x35A2DD
        self.assertEqual(self.decide(0)[0], DOWN)
        for obj, key, value in ((self.p, "lane_y", 204), (self.p, "gauge_full", 1),
                                (self.m[28], "world_y", 153), (self.m[28], "mode", 8),
                                (self.e, "shape", 0x3598AA), (self.s, "section_signal", 1),
                                (self.s["sprites"], 0, (0, 0, 0, 0, 0, 0))):
            old = obj[key]
            obj[key] = value
            self.assertIsNone(self.decide(1))
            obj[key] = old

    def test_ranged_attack_and_rear_soldier_leave_diagonal_room(self):
        self.duel()
        self.s.update(section_signal=3)
        self.c[36]["hp"] = 6
        self.p.update(gauge_full=0, lane_y=155)
        self.m[28] = body(374, 190, 3)
        self.e["shape"] = 0x35A2DD
        self.c[29] = dict(role=53, form=53, hp=67)
        self.m[29] = body(-63, 217)
        self.assertEqual(self.decide(0)[0], DOWN)
        self.m[28]["world_y"] = 182
        self.assertEqual(self.decide(0)[0], RIGHT | DOWN)
        for obj, key, value in ((self.m[29], "world_x", 224), (self.c[29], "hp", 0),
                                (self.m[29], "vertical_offset", -10), (self.m[29], "world_y", 275),
                                (self.m[29], "mode", 8), (self.c[29], "form", 59)):
            old = obj[key]
            obj[key] = value
            self.assertEqual(self.decide(1)[0], DOWN)
            obj[key] = old
        self.s["sprites"][0] = (0, 0, 0, 0, 0, 0)
        self.m[28] = body(-162, 184, 3)
        self.m[29] = body(297, 206)
        self.assertEqual(self.decide(2)[0], LEFT | DOWN)

    def relief_case(self):
        self.duel()
        self.s.update(section_signal=2, pause_combat=False)
        self.p.update(gauge_full=0, center_x=334, lane_y=158)
        pack(self.p, ("0x0230", 0), ("0x021C", 1), (NAVAL, 2))
        self.c[29] = dict(role=53, form=53, hp=51)
        self.m[29] = body(314, 193)
        self.support = dict(slot=2, sprite_index=0, shape=0x49B9C7)
        self.s["enemies"].append(self.support)
        self.assertIsNone(self.decide(0))

    def test_wait_for_the_escort_and_guard_the_incoming_charge_off_center(self):
        self.relief_case()
        self.e["shape"] = 0x352296
        self.m[28].update(world_x=236, mode=3)
        self.assertEqual(self.decide(1)[0], DOWN)
        self.m[29]["world_x"] = 186
        self.assertIsNone(self.decide(2))
        self.m[28]["world_x"] = 369
        self.e["shape"] = 0x3537BE
        self.assertEqual(self.decide(3)[0], RIGHT | C)
        self.p["center_x"] = 215
        self.assertIsNone(self.decide(4))
        self.p["center_x"] = 330
        self.s["sprites"][0] = (0, 0, 0, 0, 0, 0)
        self.assertIsNone(self.decide(5))

    def test_retreat_only_from_a_throw_on_the_opposite_flank(self):
        self.relief_case()
        self.m[28].update(world_x=-150, mode=8)
        self.m[29].update(world_x=248, mode=3)
        self.support["shape"] = 0x4A2E0D
        self.assertEqual(self.decide(1)[0], LEFT)
        self.m[28]["world_x"] = 350
        self.assertEqual(self.decide(2)[0], RIGHT | A)
        self.m[29]["vertical_offset"] = -12
        self.assertIsNone(self.decide(3))

    def test_earlier_medicine_when_boss_is_below_half_and_everyone_is_down(self):
        self.relief_case()
        self.c[28]["hp"] = 420
        self.m[28].update(world_x=339, mode=8)
        self.assertIsNone(self.decide(1))
        self.m[29]["mode"] = 8
        self.assertEqual(self.decide(2)[0], 0)
        self.assertEqual(self.decide(6)[0], C)
        self.p.update(panel_closed=False, open_panel="items",
                      panel_slots=[dict(id="0x021C", count=1, selected=False, direction=6)])
        self.s["pause_combat"] = True
        self.assertEqual(self.decide(10)[0], RIGHT)
        self.p["panel_slots"][0]["selected"] = True
        self.assertEqual(self.decide(14)[0], C)
        self.p.update(panel_closed=True, open_panel=None)
        self.s["pause_combat"] = False
        pack(self.p, ("0x0230", 0), ("0x021C", 1), (NAVAL, 2), selected=2)
        self.assertEqual(self.decide(18)[0], D)
        self.c[36]["hp"] = 47
        self.e["shape"] = 0x35AA41
        self.m[28].update(world_x=245, mode=3, vertical_offset=-93)
        self.assertIsNone(self.decide(23))
        pack(self.p, ("0x0230", 0), (NAVAL, 2))
        self.assertEqual(self.decide(24)[0], DOWN)
        self.p["lane_y"] = 194
        self.assertIsNone(self.decide(25))

    def open_naval(self):
        self.relief_case()
        self.ai.healed_until = 300
        self.c[36]["hp"] = 47
        self.c[28]["hp"] = 307
        self.m[28].update(world_x=237, mode=8, vertical_offset=-27)
        self.m[29].update(world_x=-182)
        pack(self.p, ("0x0230", 0), (NAVAL, 2))
        self.assertEqual(self.decide(1)[0], 0)
        self.assertEqual(self.decide(5)[0], C)
        self.p.update(panel_closed=False, open_panel="items",
                      panel_slots=[dict(id=NAVAL, count=2, selected=False, direction=6)])
        self.s["pause_combat"] = True

    def test_do_not_select_naval_through_a_new_enemy(self):
        self.open_naval()
        self.m[29]["world_x"] = 232
        self.assertEqual(self.decide(12)[0], C)
        self.assertIsNone(self.decide(18))

    def test_unexpected_item_count_cancels_pending_selection(self):
        self.open_naval()
        pack(self.p, ("0x0230", 0), (NAVAL, 1))
        self.assertEqual(self.decide(19)[0], C)
        self.assertIsNone(self.decide(34))

    def test_wait_for_both_naval_charges_before_the_last_sidestep(self):
        self.open_naval()
        self.assertEqual(self.decide(18)[0], RIGHT)
        self.p["panel_slots"][0]["selected"] = True
        self.assertEqual(self.decide(26)[0], C)
        self.p.update(open_panel=None, panel_closed=True)
        self.s["pause_combat"] = False
        pack(self.p, ("0x0230", 0), (NAVAL, 2), selected=2)
        self.assertEqual(self.decide(34)[0], D)
        self.s["section_signal"] = 3
        self.c[36]["hp"] = 19
        self.m[28].update(world_x=34)
        self.m[29].update(world_x=156, mode=3)
        self.support["shape"] = 0x49D7B4
        self.assertIsNone(self.decide(35))
        pack(self.p, ("0x0230", 0), (NAVAL, 1), selected=2)
        self.assertEqual(self.decide(43)[0], D)
        self.assertIsNone(self.decide(46))
        self.m[28].update(world_x=309, mode=3, vertical_offset=0)
        self.e["shape"] = 0x35DDDE
        self.assertIsNone(self.decide(47))
        pack(self.p, ("0x0230", 0))
        self.assertEqual(self.decide(52)[0], UP)
        self.m[29]["world_x"] = 70
        self.assertIsNone(self.decide(54))

    def test_no_raw_bolt_at_entry_or_into_a_knockdown(self):
        self.duel()
        self.assertIsNone(self.decide(10))
        self.c[28]["hp"] -= 8
        self.m[28]["mode"] = 8
        self.assertIsNone(self.decide(11))
        self.m[28]["mode"] = 3
        self.e["shape"] = 0x35298C
        self.assertEqual(self.decide(12)[0], RIGHT | C)
        self.m[28]["mode"] = 2
        self.assertEqual(self.decide(14)[0], LEFT)
        self.assertEqual(self.decide(18)[0], RIGHT | B)
        self.assertIsNone(self.decide(24))
        self.assertEqual(self.decide(154)[0], LEFT)
        self.assertIsNone(self.decide(294))  # two attempts and still no cost
        self.p["gauge_full"] = 1
        self.assertEqual(self.decide(300)[0], LEFT)
        self.p["gauge_full"] = 0
        self.assertIsNone(self.decide(450))

    def test_guard_or_interrupt_support_only_with_a_window(self):
        self.duel()
        self.p["gauge_full"] = 0
        self.c[29] = dict(role=53, form=53, hp=54)
        self.m[29] = body(192, 184, 3)
        enemy = dict(slot=2, sprite_index=0, shape=0x4A0AC8)
        self.s["enemies"].append(enemy)
        self.assertIsNone(self.decide(1))
        self.m[28]["world_x"] = 279
        self.assertIsNone(self.decide(1))  # no turn from an advancing boss to a melee soldier
        self.m[28].update(world_x=187, mode=8)
        self.assertEqual(self.decide(2)[0], RIGHT | C)
        enemy["shape"] = 0x4A2E0D
        self.assertIsNone(self.decide(3))
        self.m[28].update(mode=2, world_x=345)
        self.assertEqual(self.decide(4)[0], RIGHT | A)
        self.c[29]["hp"] = 0
        self.assertIsNone(self.decide(5))

    def test_interrupt_and_no_handover_to_a_new_seat(self):
        self.duel()
        self.assertIsNone(self.decide(8))
        self.c[28]["hp"] -= 20
        self.assertEqual(self.decide(9)[0], LEFT)
        self.s["players"][2] = {}
        self.assertIsNone(self.decide(13))
        self.s["players"].pop(2)
        self.assertIsNone(self.decide(14))
        self.c[36]["hp"] = 26
        self.assertIsNone(self.decide(222))
        self.c[36]["hp"] = 10
        self.s["boss"]["name"] = "黄盖"
        self.assertIsNone(self.decide(223))

    def potion(self):
        self.duel()
        self.s.update(section_signal=2)
        self.c[36].update(hp=6)
        self.p.update(gauge_full=0)
        self.m[28].update(world_x=272, mode=8)
        self.c[29] = dict(role=53, form=53, hp=50)
        self.m[29] = body(334, 175, 8)
        pack(self.p, ("0x0230", 0), ("0x021C", 1))
        self.assertEqual(self.decide(0)[0], 0)
        self.assertEqual(self.decide(4)[0], C)
        self.p.update(panel_closed=False, open_panel="items",
                      panel_slots=[dict(id="0x021C", count=1, selected=False, direction=6)])
        self.s["pause_combat"] = True

    def test_recover_in_the_clear_and_keep_guard_after_real_use(self):
        self.potion()
        self.assertEqual(self.decide(17)[0], RIGHT)
        self.p["panel_slots"][0].update(selected=True)
        self.assertEqual(self.decide(25)[0], C)
        self.p.update(open_panel=None, panel_closed=True)
        self.s["pause_combat"] = False
        pack(self.p, ("0x0230", 0), ("0x021C", 1), selected=2)
        self.assertEqual(self.decide(33)[0], D)
        self.assertIsNone(self.decide(34))
        self.m[28].update(world_x=245, mode=3)
        self.e.update(shape=0x35298C)
        self.c[36]["hp"] = 36
        self.assertIsNone(self.decide(42))   # stack has not been consumed
        pack(self.p, ("0x0230", 0))
        self.assertEqual(self.decide(43)[0], RIGHT | C)
        self.assertIsNone(self.decide(900))

    def test_cancel_once_if_nearby_soldier_gets_up(self):
        self.potion()
        self.m[29]["mode"] = 2
        self.assertEqual(self.decide(13)[0], C)
        self.assertIsNone(self.decide(25))
        self.assertIsNone(self.decide(44))

    def test_step_away_from_two_armed_flanks(self):
        self.duel()
        self.p.update(gauge_full=0)
        self.s.update(section_signal=2, camera={"y": 12})
        self.m[28].update(world_x=321)
        for slot, x in ((29, 28), (30, 190)):
            self.c[slot] = dict(role=53, form=53, hp=65)
            self.m[slot] = body(x, 194)
        self.assertEqual(self.decide(0)[0], UP)
        self.m[29]["mode"] = 8
        self.assertIsNone(self.decide(1))

    def test_stage_three_running_slash_must_be_incoming(self):
        self.duel()
        self.s['section_signal'] = 3
        self.p['gauge_full'] = 0
        self.c[28]['hp'] = 413
        self.e.update(shape=0x3532D6)
        self.m[28].update(mode=3, world_x=298)
        self.assertEqual(self.decide(10)[0], RIGHT | C)
        self.s['sprites'][0] = (0, 0, 0, 0, 0, 0)
        self.assertIsNone(self.decide(11))
        self.s['sprites'][0] = (0, 0, 0, 0, 0, 1)
        self.m[28]['world_y'] += 36
        self.assertIsNone(self.decide(12))
        self.m[28].update(world_y=190, world_x=191)
        self.e.update(shape=0x34E141)
        self.assertEqual(self.decide(13)[0], RIGHT | C)
        self.s['section_signal'] = 2
        self.assertIsNone(self.decide(14))


if __name__ == "__main__":
    unittest.main()
