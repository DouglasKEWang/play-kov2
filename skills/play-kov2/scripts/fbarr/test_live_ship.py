"""Inventory and role checks for the lone Blood Zhao Yun on the Red Cliffs ships."""
import unittest

if __package__:
    from .live_duo import Controller
    from .live_ganning import ShipScholar, ShipSpear
    from .live_inventory import WEILINGXIAN
    from .live_items import allocate
    from .live_throw import Aim
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .test_live_chibi import road
    from .test_live_tactics import body, pack, scene
else:
    from live_duo import Controller
    from live_ganning import ShipScholar, ShipSpear
    from live_inventory import WEILINGXIAN
    from live_items import allocate
    from live_throw import Aim
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from test_live_chibi import road
    from test_live_tactics import body, pack, scene


def recovered():
    s, c, m = road()
    s.update(phase_byte=7, section_signal=3, enemies=[], timer_hint=15)
    p = s["players"][2]
    p.update(gauge_full=4, hp_pixels=2, hp_width=88)
    pack(p, (WEILINGXIAN, 1))
    c[37]["hp"] = 2
    c[28]["hp"] = c[29]["hp"] = 0
    # A distant foot soldier from the preceding deck is still in a live slot.
    c[34] = dict(hp=41, role=56, form=56)
    m[34] = body(860, 188)
    return s, c, m


class RedCliffsApproach(unittest.TestCase):
    def sword(self):
        self.s, self.c, self.m = scene("0x022D", who=5)
        self.s.update(chapter=4, chapter_signal=4)
        self.c[28] = dict(role=52, form=52, hp=93)
        self.m[28] = body(280, 183, mode=3)
        self.s["players"][1].update(gauge_full=0, weapon_id_hint="0x0248")

    def aim(self):
        policy = Controller(recruit_zhang_he=False).tactics
        return [x.slots for x in policy._options(70, self.s, self.c, self.m, {1})
                if x.code == "0x022D" and x.slots == (28,)]

    def test_lone_sword_intercepts_confirmed_charge_only(self):
        self.sword()
        self.assertEqual([(28,)], self.aim())
        for cause in ("near", "behind", "lane", "gauge", "reserve", "fan", "dying", "spent",
                      "invalid", "chest", "boss", "ally", "next"):
            with self.subTest(cause=cause):
                self.sword()
                p = self.s["players"][1]
                if cause == "near":
                    self.m[28]["world_x"] = 168
                elif cause == "behind":
                    self.m[28]["world_x"] = 24
                elif cause == "lane":
                    self.m[28]["world_y"] += 80
                elif cause == "gauge":
                    p["gauge_full"] = 2
                elif cause == "reserve":
                    p["lives_with_current"] = 2
                elif cause == "fan":
                    p["weapon_id_hint"] = "0x024C"
                elif cause == "dying":
                    self.c[28]["hp"] = 2
                elif cause == "spent":
                    pack(p)
                elif cause == "invalid":
                    del self.m[28]["world_y"]
                elif cause == "chest":
                    self.s["chests"] = [{}]
                elif cause == "boss":
                    self.s["boss"] = dict(name="甘宁", slot=2)
                elif cause == "ally":
                    self.c[37] = dict(role=13, form=13, hp=1)
                elif cause == "next":
                    self.s["phase_byte"] = 7
                self.assertEqual([], self.aim())


class OnShip(unittest.TestCase):
    def test_palace_lull_inherits_the_same_checks_after_zhou_tai(self):
        for case in ("open", "wall", "partner", "enemy", "eighth", "panel", "rush", "reserve",
                     "stance", "road", "order", "wrong_spear", "other_gate", "low_time"):
            with self.subTest(case=case):
                s, c, m = recovered()
                s.update(chapter=5, chapter_signal=7, phase_byte=1, section_signal=2)
                p = s["players"][2]
                p["hp_pixels"] = c[37]["hp"] = 20
                if case == "wall":
                    s["phase_byte"] = 0
                elif case == "partner":
                    c[36] = dict(role=5, hp=22)
                elif case == "enemy":
                    s["enemies"] = [dict(slot=1)]
                elif case == "eighth":
                    c[35], m[35] = dict(role=53, hp=52), body(206, 183)
                elif case == "panel":
                    p["panel_closed"] = False
                elif case == "rush":
                    s["edge_attacks"] = [dict(slot=1)]
                elif case == "reserve":
                    c[37]["hp"] = 26
                elif case == "stance":
                    m[37]["mode"] = 8
                elif case == "road":
                    s["section_signal"] = 1
                elif case == "order":
                    s["prompt"] = "choice"
                elif case == "wrong_spear":
                    p["weapon_id_hint"] = "0x0242"
                elif case == "other_gate":
                    s["chapter_signal"] = 5
                elif case == "low_time":
                    s["timer_hint"] = 7
                choices = Controller().tactics._options(1, s, c, m, {2})
                self.assertEqual(any(t.code == WEILINGXIAN for t in choices), case == "open")

    def test_only_one_press_and_wait_for_inventory_acknowledgement(self):
        s, c, m = recovered()
        duo = Controller()
        self.assertEqual(duo.decide(1, s, c, m), (0, D))
        self.assertIsNotNone(duo.tactics.items.pending)
        self.assertFalse(duo.decide(2, s, c, m)[1] & D)
        self.assertEqual(c[37]["hp"], 2)
        c[37]["hp"] = s["players"][2]["hp_pixels"] = 32
        pack(s["players"][2])
        self.assertFalse(duo.decide(3, s, c, m)[1] & D)
        self.assertIsNone(duo.tactics.items.pending)

    def test_herb_keeps_the_existing_item_and_mission_safeguards(self):
        for case in ("ally", "clipped", "unknown", "two", "wrong", "already", "missing", "enemy",
                     "time", "room", "extra", "boss", "recruit", "panel", "far", "near", "wrapped",
                     "eighth", "edge", "arrow", "drift", "move", "spare", "hurt", "chest"):
            with self.subTest(case=case):
                s, c, m = recovered()
                p = s["players"][2]
                if case == "ally":
                    c[36] = dict(role=5, form=5, hp=20)
                elif case == "clipped":
                    p["position_valid"] = False
                elif case == "unknown":
                    p["hp_width"] = None
                elif case == "two":
                    pack(p, (WEILINGXIAN, 2))
                elif case == "wrong":
                    p["character_id"] = 2
                elif case == "already":
                    c[37]["hp"] = 30
                elif case == "missing":
                    p["inventory_slot_count"] = None
                elif case == "enemy":
                    s["enemies"] = [dict(slot=1)]
                elif case == "time":
                    s["timer_hint"] = 7
                elif case == "room":
                    s["chapter"] = 3
                elif case == "extra":
                    c[39] = dict(role=5, form=5, hp=1)
                elif case == "boss":
                    s["boss"] = dict(name="甘宁", slot=1)
                elif case == "panel":
                    p["open_panel"] = "equipment"
                elif case == "near":
                    m[34]["world_x"] = 192
                elif case == "wrapped":
                    m[34]["world_x"] = 65500
                elif case == "far":
                    m[34]["world_y"] = None
                elif case == "eighth":
                    c[35], m[35] = c[34].copy(), body(144, 178)
                elif case == "edge":
                    s["edge_attacks"] = [dict(slot=2)]
                elif case == "arrow":
                    s["exit_hint"] = True
                elif case == "drift":
                    s["phase_byte"] = 1
                elif case == "move":
                    m[37]["mode"] = 1
                elif case == "spare":
                    p["lives_with_current"] = 2
                elif case == "hurt":
                    c[37]["hp"] = 0
                elif case == "chest":
                    s["chests"] = [{}]
                ctrl = Controller(recruit_zhang_he=case == "recruit")
                options = ctrl.tactics._options(1, s, c, m, {2})
                self.assertFalse(any(t.code == WEILINGXIAN for t in options))

    def test_item_executor_rejects_another_role_owner_or_unrelated_action(self):
        s, c, m = recovered()
        for seat, identity, slots, count in [(1, (11, 13, 1), (), 1), (2, (5, 5, 1), (), 1),
                                             (2, (11, 13, 1), (28,), 1), (2, (11, 13, 1), (), 2)]:
            aim = Aim(seat, WEILINGXIAN, "船上恢复体力", 300, slots)
            wheel = Controller().tactics.items
            self.assertIsNone(wheel._press(1, aim, identity, {WEILINGXIAN: count}, c))


def confrontation(bars=3, distance=82, hp=408, mode=2, height=0):
    s, c, m = road()
    s.update(phase_byte=10, section_signal=4, boss=dict(name="甘宁", slot=1))
    s["players"][2].update(gauge_full=bars, hp_pixels=22)
    s["enemies"] = [dict(slot=1, is_boss=True, center_x=130+distance, lane_y=174)]
    c[37]["hp"] = 22
    c[28] = dict(hp=hp, role=35, form=35)
    c[29]["hp"] = 0
    m[28] = body(m[37]["world_x"]+distance, m[37]["world_y"]+3, mode, height)
    return s, c, m


def poll(skill, f, field, **kw):
    s, c, m = field
    return skill.poll(f, s, c, m, s["players"], s["enemies"], **kw)


class LastSpearOnShip(unittest.TestCase):
    def test_ready_militia_followup_requires_the_back_of_an_early_draw(self):
        field = confrontation(0, distance=78, hp=98, mode=3)
        s, c, m = field
        p, foe = s["players"][2], s["enemies"][0]
        c[37]["hp"] = 4
        foe.update(shape=0x3297A0, sprite_index=1)
        s["sprites"][1][5] = 0
        self.assertIsNone(poll(ShipSpear(), 1, field))
        self.assertIsNone(poll(ShipSpear(), 1, field, militia=True, busy=True))
        for row, key, value in ((p, "weapon_id_hint", "0x0242"), (p, "panel_closed", False),
                                (c[37], "hp", 9), (foe, "shape", 0x32AD2D),
                                (foe, "shape", 0x329FBB), (foe, "sprite_index", None),
                                (m[28], "vertical_offset", -8)):
            old = row[key]
            row[key] = value
            self.assertIsNone(poll(ShipSpear(), 1, field, militia=True), key)
            row[key] = old
        s["sprites"][1][5] = 1
        self.assertIsNone(poll(ShipSpear(), 1, field, militia=True))
        s["sprites"][1][5] = 0
        skill = ShipSpear()
        self.assertEqual([poll(skill, n, field, militia=True, chain=True)[0] for n in range(1, 6)],
                         [DOWN, DOWN, DOWN, DOWN, UP | A])
        c[28]["hp"] -= 1
        self.assertIsNone(poll(skill, 6, field, militia=True))
        self.assertIsNone(skill.cast)

    def test_draw_on_final_life_keeps_the_lane_until_the_blade_has_cleared(self):
        field, skill = confrontation(1, mode=3), ShipSpear()
        s, c, m = field
        p = s["players"][2]
        c[37]["hp"] = 14
        pack(p, ("0x0226", 1))
        s["enemies"][0]["shape"] = 0x3297A0
        self.assertEqual(poll(skill, 1, field)[0], UP)
        m[28]["world_y"] = m[37]["world_y"] - 15
        self.assertEqual(poll(skill, 2, field)[0], DOWN)
        m[28]["world_y"] = m[37]["world_y"] - 36
        s["enemies"][0]["shape"] = 0x32AD2D
        self.assertEqual(poll(skill, 3, field)[0], 0)
        self.assertIsNone(poll(skill, 4, field, busy=True))
        m[28]["mode"] = 2
        self.assertIsNone(poll(skill, 5, field))
        self.assertIsNone(skill.cast)
        self.assertEqual(skill.retry, 0)

    def test_far_low_launch_closes_before_waking_draw_and_rechecks_meter(self):
        field, skill = confrontation(2, mode=8, height=-20), ShipSpear()
        s, c, m = field
        skill.recovered = True
        c[37]["hp"] = 10
        pack(s["players"][2], ("0x0223", 1))
        self.assertEqual(poll(skill, 1, field)[0], RIGHT)
        m[28].update(world_x=m[37]["world_x"] + 60, vertical_offset=0)
        self.assertEqual(poll(skill, 2, field)[0], 0)
        m[28]["mode"] = 3
        s["enemies"][0]["shape"] = 0x3297A0
        self.assertEqual([poll(skill, i, field)[0] for i in range(3, 10)],
                         [DOWN]*3 + [DOWN | RIGHT]*3 + [RIGHT | B])
        s["players"][2]["gauge_full"] = 1
        self.assertIsNone(poll(skill, 10, field))

    def test_same_falling_target_must_still_be_available(self):
        for case in ("ally", "menu", "gap", "height", "foe", "turn", "health", "item", "busy"):
            with self.subTest(case=case):
                field, skill = confrontation(2, mode=8, height=-20), ShipSpear()
                s, c, m = field
                p = s["players"][2]
                c[37]["hp"] = 10
                pack(p, ("0x0223", 1))
                skill.recovered = True
                self.assertEqual(poll(skill, 1, field)[0], RIGHT)
                m[28].update(world_x=m[37]["world_x"] + 60, mode=3, vertical_offset=0)
                s["enemies"][0]["shape"] = 0x3297A0
                if case == "ally":
                    c[36] = dict(hp=1)
                elif case == "menu":
                    p["open_panel"] = "items"
                elif case == "height":
                    m[28]["vertical_offset"] = -8
                elif case == "foe":
                    c[28]["form"] = 63
                elif case == "turn":
                    m[28]["world_x"] = m[37]["world_x"] - 60
                elif case == "health":
                    c[37]["hp"] = 4
                elif case == "item":
                    pack(p, ("0x022A", 1))
                result = poll(skill, 3 if case == "gap" else 2, field, busy=case == "busy")
                self.assertTrue(result is None or "日月双华" not in result[1])

    def test_dodge_keeps_other_openings_and_requires_a_live_grounded_draw(self):
        field, skill = confrontation(0, mode=3), ShipSpear()
        s, c, m = field
        p, foe = s["players"][2], s["enemies"][0]
        c[37]["hp"] = 14
        pack(p, ("0x022A", 1))
        foe["shape"] = 0x32A84B
        self.assertEqual(poll(skill, 1, field)[0], UP)
        for obj, key, value in (
                (p, "open_panel", True), (p, "gauge_full", 2), (p, "lives_with_current", 2),
                (p, "inventory_slot_count", 2), (p["item_candidates"][0], "id", "0x021B"),
                (p["item_candidates"][0], "id", "0x0226"), (c[37], "hp", 8),
                (p, "weapon_id_hint", "0x0242"), (c[37], "hp", 21),
                (c[28], "form", 63), (m[28], "vertical_offset", -7),
                (foe, "shape", 0x324AB4), (m[28], "world_x", m[37]["world_x"] + 155),
                (s, "transition", True), (s, "phase_byte", 7), (s, "pause_combat", True)):
            with self.subTest(key=key):
                before = obj.get(key)
                obj[key] = value
                self.assertIsNone(poll(skill, 2, field))
                if before is None:
                    obj.pop(key)
                else:
                    obj[key] = before
        skill.recovered = True
        self.assertIsNone(poll(skill, 3, field))

    def test_close_single_target_rechecks_before_spending(self):
        field, skill = confrontation(), ShipSpear()
        self.assertEqual(poll(skill, 5, field)[0], LEFT)
        field[0]["sprites"][0][5] = 1  # the opening turns away from Gan Ning
        self.assertEqual([poll(skill, f, field)[0] for f in range(6, 10)], [LEFT]*3+[RIGHT | B])
        field[0]["players"][2]["gauge_full"] -= 1
        self.assertIsNone(poll(skill, 10, field))
        self.assertIsNone(poll(skill, 11, field))

    def test_interruptions_and_new_bodies_never_carry_forward_the_button(self):
        for case in ("role", "meter", "identity", "weapon", "ally", "intercept", "health",
                     "hud", "guard", "turn", "distant", "motion", "stale", "room", "double"):
            with self.subTest(case=case):
                field, skill = confrontation(), ShipSpear()
                for f in range(4):
                    self.assertEqual(poll(skill, f, field)[0], LEFT)
                s, c, m = field
                if case == "role":
                    c[28]["role"] = 63
                elif case == "meter":
                    s["players"][2]["gauge_full"] = 4
                elif case == "identity":
                    c[37]["form"] = 5
                elif case == "weapon":
                    s["players"][2]["weapon_id_hint"] = "0x0242"
                elif case == "ally":
                    c[36] = dict(hp=1)
                elif case == "intercept":
                    s["enemies"].append(dict(slot=8))
                    m[35] = body(m[37]["world_x"]+30, m[37]["world_y"])
                elif case == "health":
                    c[37]["hp"] -= 1
                elif case == "hud":
                    s["players"][2]["open_panel"] = "inventory"
                elif case == "turn":
                    m[28]["world_x"] = m[37]["world_x"]-30
                elif case == "distant":
                    m[28]["world_y"] += 32
                elif case == "motion":
                    m[37]["mode"] = 3
                elif case == "room":
                    s["phase_byte"] = 7
                elif case == "double":
                    s["second_boss"] = dict(name="甘宁", slot=2)
                self.assertIsNone(poll(skill, 6 if case == "stale" else 4, field, busy=case == "guard"))
                self.assertIsNone(poll(skill, 7, field))

    def test_airborne_follow_up_and_last_bar_spacing(self):
        field = confrontation(2, mode=8, height=-35)
        skill = ShipSpear()
        self.assertEqual([poll(skill, i, field)[0] for i in range(5)], [DOWN]*4+[UP | B])
        field, skill = confrontation(1, distance=17, mode=8), ShipSpear()
        self.assertEqual(poll(skill, 2, field)[0], LEFT)
        field[2][28]["world_x"] += 30
        self.assertEqual(poll(skill, 3, field)[0], 0)
        for i in range(4, 98):
            self.assertEqual(poll(skill, i, field)[0], 0)
        self.assertIsNone(poll(skill, 98, field))
        field[2][28]["mode"] = 2
        self.assertEqual(poll(skill, 99, field)[0], LEFT)

    def test_meterless_finisher_uses_the_landing_and_hud_without_items(self):
        field, skill = confrontation(0, 180, 9, 8, -200), ShipSpear()
        field[0]["enemies"] = []
        self.assertEqual([poll(skill, i, field)[0] for i in range(7)],
                         [DOWN]*3+[DOWN | RIGHT]*3+[RIGHT | A])
        field[0]["boss"] = None
        self.assertIsNone(poll(ShipSpear(), 90, field))
        for args in ((0, 185, 40, 8, -174), (0, 185, 3, 2, 0), (0, 250, 3, 8, -174)):
            self.assertIsNone(poll(ShipSpear(), 1, confrontation(*args)))
        self.assertIsNone(poll(ShipSpear(), 2, confrontation(), chain=True))

    def test_does_not_send_a_lone_spear_for_kongmings_weapon(self):
        s, _, _ = confrontation()
        for code in ("0x024C", "0x024D", "0x0262"):
            drop = dict(kind="weapon", item_id=code, center_x=137, lane_y=173)
            self.assertFalse(allocate(s["players"], [drop], []))

    def test_both_halberds_and_recruit_route_keep_their_existing_controls(self):
        for code in ("0x023F", "0x025C"):
            s, c, m = confrontation()
            s["players"][2]["weapon_id_hint"] = code
            self.assertIsNone(poll(ShipSpear(), 1, (s, c, m)))
            s, c, m = recovered()
            s["players"][2]["weapon_id_hint"] = code
            self.assertFalse(any(a.code == WEILINGXIAN for a in
                                 Controller().tactics._options(1, s, c, m, {2})))
        self.assertFalse(Controller(side="wei", recruit_zhang_he=True).tactics.last_spear)


class ScholarOnShip(unittest.TestCase):
    def setUp(self):
        self.ai = ShipScholar()
        self.p = dict(character_id=5, lives_with_current=1, position_valid=True, gauge_full=1,
                      panel_closed=True, weapon_id_hint="0x0248", sprite_index=0)
        pack(self.p, ("0x022C", 5), ("0x0230", 2))
        self.s = dict(players={1: self.p}, chapter=4, phase_byte=10, pause_combat=False,
                      sprites=[(0, 0, 0, 0, 0, 0)])
        self.c = {36: dict(role=5, form=5, hp=78), 28: dict(role=35, form=35, hp=704)}
        self.m = {36: body(180, 181), 28: body(430, 180)}

    def step(self, f, **kw):
        return self.ai.poll(f, self.s, self.c, self.m, **kw)

    def menu(self):
        self.assertEqual(self.step(0)[0], 0)
        self.assertEqual(self.step(4)[0], C)
        self.s["pause_combat"] = True
        self.p.update(panel_closed=False, open_panel="items",
                      panel_slots=[dict(id="0x0230", direction=6, selected=False, count=2)])

    def seal(self):
        self.menu()
        self.assertEqual(self.step(17)[0], RIGHT)
        self.p["panel_slots"][0]["selected"] = True
        self.assertEqual(self.step(25)[0], C)
        self.p.update(panel_closed=True, open_panel=None)
        self.s["pause_combat"] = False
        pack(self.p, ("0x022C", 5), ("0x0230", 2), selected=2)
        self.assertEqual(self.step(33)[0], D)

    def test_critical_scholar_leaves_a_water_soldier_charging_from_behind(self):
        self.p["gauge_full"] = 0
        pack(self.p, ("0x022C", 2))
        self.c[36]["hp"] = 4
        self.c[29] = dict(role=63, hp=27)
        self.m[36] = body(340, 180)
        self.m[28] = body(220, 180)
        self.m[29] = body(145, 173)
        self.m[29]["mode"] = 3
        e = dict(slot=2, sprite_index=1, shape=0x509784)
        self.s.update(enemies=[e], sprites=[[0] * 7, [0] * 7])
        self.assertEqual(self.step(1)[0], RIGHT | B)
        self.assertIsNone(self.step(2, guarded=True))
        for obj, key, value in ((self.p, "gauge_full", 1), (self.c[36], "hp", 14),
                                (self.m[28], "world_x", 428), (self.m[29], "world_x", 534),
                                (self.m[29], "mode", 2), (self.m[29], "world_y", 205),
                                (self.s["sprites"][0], 5, 1), (self.s["sprites"][1], 5, 1),
                                (e, "shape", 0x509A3A), (self.c[29], "hp", 0)):
            old = obj[key]
            obj[key] = value
            self.assertIsNone(self.step(3))
            obj[key] = old

    def test_empty_meter_can_throw_one_selected_lotus_without_opening(self):
        self.c[36]["hp"] = 21
        self.m[28] = body(260, 160)
        self.p["gauge_full"] = 0
        pack(self.p, ("0x022D", 1), selected=1)
        self.assertIsNone(self.step(0, guarded=True))
        self.assertIsNone(self.step(1, busy=True))
        for obj, key, value in ((self.p, "gauge_full", 1), (self.c[36], "hp", 8),
                                (self.c[36], "hp", 64), (self.m[28], "world_y", 121),
                                (self.m[28], "world_x", 101), (self.m[28], "mode", 8)):
            old = obj[key]
            obj[key] = value
            self.assertIsNone(self.step(2))
            obj[key] = old
        pack(self.p, ("0x022D", 1), ("0x0230", 2), selected=1)
        self.assertIsNone(self.step(3))
        pack(self.p, ("0x022D", 2), selected=1)
        self.assertIsNone(self.step(4))
        pack(self.p, ("0x022D", 1), selected=1)
        self.assertEqual(self.step(5)[0], D)
        self.assertIsNone(self.step(6))
        self.assertIsNone(self.step(40))

    def test_receipts_before_spinning_and_second_seal(self):
        self.seal()
        self.assertIsNone(self.step(36))
        self.s['players'] = {}
        self.assertIsNone(self.step(37))
        self.s['players'] = {1: self.p}
        self.c[36]["role"] = 29
        self.p.update(form_hint="夏侯惇", weapon_id_hint=None)
        self.assertIsNone(self.step(38))  # no decrement
        pack(self.p, ("0x022C", 5), ("0x0230", 1), selected=2)
        self.assertEqual(self.step(65)[0], DOWN)
        self.assertEqual(self.step(69)[0], UP | B)
        self.assertEqual(self.ai.used, 1)
        self.p.update(form_hint=None, weapon_id_hint="0x0248")
        self.c[36]["role"] = 5
        self.m[28]["world_x"] = 280
        self.assertEqual(self.step(250)[0], LEFT)
        self.assertEqual(self.step(254)[0], RIGHT | B)
        self.assertIsNone(self.step(270))  # no meter spent yet
        self.p.update(gauge_full=0)
        self.assertEqual(self.step(271)[0], D)
        self.assertIsNone(self.step(272))
        self.c[36]["role"] = 29
        self.p.update(form_hint="夏侯惇", weapon_id_hint=None)
        pack(self.p, ("0x022C", 5))
        self.assertEqual(self.step(305)[0], DOWN)
        self.assertEqual(self.ai.used, 2)

    def test_other_branches_and_unowned_panels(self):
        for field, value in (("character_id", 16), ("lives_with_current", 2),
                             ("weapon_id_hint", "0x024C"), ("open_panel", "items")):
            self.s["players"] = {1: dict(self.p, **{field: value})}
            self.assertIsNone(self.step(0))
        self.s["players"] = {1: self.p, 2: {}}
        self.assertIsNone(self.step(0))
        self.s["players"] = {1: self.p}
        self.c[37] = dict(hp=7)
        self.assertIsNone(self.step(0))
        self.c.pop(37)
        self.c[36]["form"] = 29
        self.assertIsNone(self.step(0))
        self.c[36]["form"] = 5
        self.assertIsNone(self.step(0, busy=True))
        self.assertIsNone(self.step(0, guarded=True))
        self.s["chapter"] = 6
        self.assertIsNone(self.step(0))
        self.assertIsNone(self.ai.opened)

    def test_urgent_close_once_and_no_late_press(self):
        self.menu()
        self.m[28]["world_x"] = 220
        self.assertEqual(self.step(12)[0], C)
        self.assertIsNone(self.step(13))
        self.assertIsNone(self.step(33))

    def test_no_selection_after_handoff_or_stale_row(self):
        self.menu()
        self.p["panel_slots"][0]["count"] = 1
        self.assertEqual(self.step(17)[0], C)
        self.assertIsNone(self.step(25))
        self.ai = ShipScholar()
        self.s.update(pause_combat=False)
        self.p.update(panel_closed=True, open_panel=None)
        self.menu()
        self.s["players"][2] = {}
        self.assertIsNone(self.step(17))

    def test_no_repeat_when_hud_wrong_or_receipt_missing(self):
        self.menu()
        self.p["panel_slots"][0]["selected"] = True
        self.assertEqual(self.step(17)[0], C)
        self.p.update(panel_closed=True, open_panel=None)
        self.s["pause_combat"] = False
        self.assertIsNone(self.step(25))
        self.ai = ShipScholar()
        self.seal()
        self.assertIsNone(self.step(140))
        self.assertIsNone(self.step(180))

    def test_interrupt_during_release_does_not_close_another_menu(self):
        self.assertEqual(self.step(0)[0], 0)
        self.p.update(open_panel="items", panel_closed=False)
        self.assertIsNone(self.step(2, guarded=True))
        self.ai = ShipScholar()
        self.p.update(open_panel=None, panel_closed=True)
        self.menu()
        self.assertEqual(self.step(10, guarded=True)[0], C)
        self.assertIsNone(self.step(12, guarded=True))


if __name__ == "__main__":
    unittest.main()
