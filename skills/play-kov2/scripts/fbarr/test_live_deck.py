"""Control ownership on deck, including the last bottle and a quiet healing window."""
import unittest

if __package__:
    from .live_deck import DeckDefense
    from .live_duo import Controller
    from .live_inventory import WEILINGXIAN
    from .live_tactics import Tactics
    from .live_throw import WATER
    from .pgm import B, C, D, DOWN, LEFT, RIGHT, UP
    from .test_live_tactics import body, pack, scene
else:
    from live_deck import DeckDefense
    from live_duo import Controller
    from live_inventory import WEILINGXIAN
    from live_tactics import Tactics
    from live_throw import WATER
    from pgm import B, C, D, DOWN, LEFT, RIGHT, UP
    from test_live_tactics import body, pack, scene


class Deck(unittest.TestCase):
    def make(self, i):
        self.i = i
        self.s, self.c, self.m = scene(who=5 if i == 1 else 11, seat=i)
        self.s.update(chapter=4, chapter_signal=4, phase_byte=7, section_signal=3)
        self.p = self.s["players"][i]
        self.p.update(weapon_id_hint="0x0248" if i == 1 else "0x0243", hp_width=88)
        pack(self.p, (WATER, 1))
        self.me = self.c[35+i]
        self.me["hp"] = 34
        for k in (28, 29):
            self.c[k] = dict(role=60, form=60, hp=41)
            self.m[k] = body(220+(k-28)*46, 188)
        self.deck = DeckDefense()

    def poll(self, f, guarded=(), busy=False):
        result = self.deck.poll(f, self.s, self.c, self.m, self.s["players"], guarded, busy=busy)
        if result:
            self.assertEqual(result[0], self.i)
            return result[1]

    def test_incoming_rider_can_hit_before_section_byte_catches_up(self):
        s = dict(chapter=4, phase_byte=0, section_signal=7, transition=True,
                 enemies=[dict(slot=1)], players={})
        c, m = {28: dict(role=52, hp=42)}, {28: dict(world_x=196, world_y=157, mode=3)}
        for i, role, weapon in ((1, 5, "0x024C"), (2, 13, "0x0243")):
            s["players"][i] = dict(position_valid=True, hp_pixels=48, lives_with_current=1,
                                    weapon_id_hint=weapon)
            c[35+i] = dict(role=role, form=role, hp=48)
            m[35+i] = dict(world_x=400, world_y=135+15*i, mode=2, vertical_offset=0)
        self.assertEqual(DeckDefense.entry_split(s, c, m), (UP, DOWN))
        for thing, name, value in ((s, "transition", False), (s, "enemies", []), (s, "prompt", "dialogue"),
                                  (s, "section_signal", 6), (c[28], "hp", 0), (m[28], "mode", 2),
                                  (m[28], "world_y", 210), (m[28], "world_x", 407),
                                  (s["players"][1], "weapon_id_hint", "0x0248"),
                                  (s["players"][2], "lives_with_current", 2), (c[36], "hp", 70)):
            old = thing.get(name)
            thing[name] = value
            self.assertIsNone(DeckDefense.entry_split(s, c, m), name)
            thing[name] = old

    def test_reserve_last_spear_bar_and_use_the_right_move(self):
        self.make(2)
        self.assertEqual([self.poll(i) for i in range(10)],
                         [DOWN]*3+[DOWN|RIGHT]*3+[RIGHT|B]*3+[None])
        self.assertIsNone(self.poll(234))
        self.p["gauge_full"] = 1
        self.assertIsNone(self.poll(400))
        self.make(1)
        self.p["gauge_full"] = 1
        self.assertEqual([self.poll(i) for i in range(9)], [LEFT]*4+[RIGHT|B]*4+[None])

    def test_no_delayed_button_when_control_or_target_changed(self):
        for seat in (1, 2):
            for event in ("gap", "ally", "busy", "guard", "budget", "hit", "turn", "panel", "boss",
                          "corpse", "other", "route", "wheel", "hidden"):
                with self.subTest(seat=seat, event=event):
                    self.make(seat)
                    stop = 4 if seat == 1 else 6
                    for i in range(stop):
                        self.assertIsNotNone(self.poll(i))
                    if event == "ally":
                        self.c[38] = dict(hp=80, role=6, form=6)
                    elif event == "budget":
                        self.p["gauge_full"] -= 1
                    elif event == "hit":
                        self.me["hp"] -= 8
                    elif event == "turn":
                        if seat == 1:
                            self.m[28]["world_y"] += 160
                        else:
                            self.s["sprites"][0][5] = 1
                    elif event == "panel":
                        self.p["panel_closed"] = False
                    elif event == "boss":
                        self.c[31] = dict(role=35, form=35, hp=704)
                    elif event == "corpse":
                        self.c[28]["hp"] = 0
                    elif event == "other":
                        self.c[30], self.c[31] = self.c.pop(28), self.c.pop(29)
                        self.m[30], self.m[31] = self.m.pop(28), self.m.pop(29)
                    elif event == "route":
                        self.s["chapter"] = 3
                    elif event == "wheel":
                        self.s["pause_combat"] = True
                    elif event == "hidden":
                        self.m[29].pop("world_y")
                    self.assertIsNone(self.poll(stop + int(event == "gap"),
                                                {seat: 0} if event == "guard" else (),
                                                event == "busy"))
                    self.assertIsNone(self.poll(stop+2))

    def test_keep_other_loadouts_out_of_the_interception(self):
        self.make(2)
        pack(self.p)
        self.assertIsNone(self.poll(22))
        self.make(1)
        self.p["weapon_id_hint"] = "0x024C"
        self.assertIsNone(self.poll(8))
        self.make(1)
        self.me["hp"], self.p["gauge_full"] = 54, 1
        self.assertIsNone(self.poll(8))

    def _no_refill(self, hp=10, bars=2):
        self.make(2)
        self.me["hp"] = hp
        self.p["gauge_full"] = bars
        self.s["edge_attacks"] = [dict(slot=2)]
        pack(self.p)

    def test_last_two_bars_wait_for_a_short_line_and_recheck_before_b(self):
        self._no_refill()
        self.m[29]["world_x"] = 133 + 191
        self.assertIsNone(self.poll(1))
        self.m[29]["world_x"] -= 1
        self.assertEqual([self.poll(f) for f in range(2, 8)], [DOWN]*3 + [DOWN | RIGHT]*3)
        self.s["edge_attacks"] = [dict(slot=1)]
        self.assertIsNone(self.poll(8))
        self._no_refill(hp=20, bars=3)
        self.m[29]["world_x"] = 133 + 190
        self.assertEqual([self.poll(f) for f in range(7)][-1], RIGHT | B)

    def test_a_wounded_arrival_differs_from_damage_during_the_crossing(self):
        self._no_refill(hp=37, bars=3)
        self.assertIsNone(self.poll(1))
        self.me["hp"] = 10
        self.assertIsNone(self.poll(2))
        self._no_refill(bars=1)
        self.assertIsNone(self.poll(1))
        self._no_refill()
        self.s["section_signal"] = 2
        self.assertIsNone(self.poll(1))
        self.s["section_signal"] = 3
        self.m[28]["world_y"] += 52
        self.assertIsNone(self.poll(2))
        self.m[28]["world_y"] -= 52
        self.assertEqual(self.poll(3), DOWN)
        pack(self.p, (WATER, 1))
        self.assertIsNone(self.poll(4))

    def _flank(self):
        self._no_refill(hp=27)
        self.assertIsNone(self.poll(1))
        self.me["hp"] = 19
        self.c[30] = dict(role=53, form=53, hp=80)
        self.m[30] = body(32, 188, 3)
        self.s["enemies"].append(dict(slot=3, shape=0x4A2E0D, sprite_index=1))
        self.s["sprites"][1][5] = 0

    def test_cover_the_throw_before_turning_to_two_archers(self):
        self._flank()
        self.assertEqual(self.poll(2), LEFT | C)
        self.s["sprites"][0][5] = 1
        self.s["enemies"][-1]["shape"] = 0x4A3017
        self.assertEqual(self.poll(3), LEFT | C)
        self.assertIsNone(self.poll(4, guarded={2}))
        self.assertIsNone(self.poll(5))
        self.s["enemies"][-1]["shape"] = 0x4A2E0D
        self.assertIsNone(self.poll(6))
        self.assertIsNone(self.deck.request)

    def test_avoid_repeated_c_when_a_throw_is_already_finishing(self):
        for event in ("one", "late", "panel", "busy", "hp", "gauge", "back", "high"):
            with self.subTest(event=event):
                self._flank()
                if event == "one":
                    self.c[29]["hp"] = 0
                if event == "late":
                    self.s["enemies"][-1]["shape"] = 0x4A3197
                if event == "panel":
                    self.p["panel_closed"] = False
                if event == "hp":
                    self.me["hp"] = 31
                if event == "gauge":
                    self.p["gauge_full"] = 1
                if event == "back":
                    self.s["sprites"][1][5] = 1
                if event == "high":
                    self.m[30]["vertical_offset"] = -32
                self.assertIsNone(self.poll(2, busy=event == "busy"))

    def test_low_spear_without_water_can_spend_on_a_mounted_archer_pair(self):
        self._no_refill(hp=27, bars=2)
        self.assertIsNone(self.poll(1))
        self.c[28].update(role=53, form=53)
        self.assertEqual(self.poll(2), DOWN)
        self.assertFalse(self.deck.stranded)
        self.c[29].update(role=63, form=63)
        self.assertIsNone(self.poll(3))
        self.assertIsNone(self.poll(8))
        self._no_refill(hp=33, bars=2)
        self.c[28].update(role=53, form=53)
        self.assertIsNone(self.poll(1))
        self._no_refill(hp=27, bars=2)
        self.c[28].update(role=53, form=53)
        self.m[28]["world_y"] += 26
        self.assertIsNone(self.poll(1))
        self.m[28]["world_y"] -= 14
        self.m[29]["world_y"] += 27
        self.assertIsNone(self.poll(2))
        self.m[29]["world_y"] -= 13
        self.assertEqual(self.poll(3), DOWN)
        self.m[37]["world_y"] -= 8
        self.assertEqual([self.poll(f) for f in range(4, 10)][-1], RIGHT | B)

    def _shore(self):
        self.make(1)
        self.s.update(phase_byte=2, section_signal=1, edge_attacks=[dict(slot=2)])
        self.p.update(gauge_full=2, hp_pixels=10)
        self.me["hp"] = 10
        for k in (28, 29):
            self.c[k].update(role=63, form=63, hp=38)

    def test_scholar_approach_needs_two_visible_live_swordsmen(self):
        self._shore()
        self.s["edge_attacks"] = [dict(slot=1)]
        self.assertIsNone(self.poll(1))
        self.s["edge_attacks"] = [dict(slot=2)]
        self.c[29]["hp"] = 37
        self.assertIsNone(self.poll(2))
        self.c[29]["hp"] = 38
        self.m[29]["world_x"] = 133 + 239
        self.assertIsNone(self.poll(3))
        self.m[29]["world_x"] -= 1
        self.assertEqual([self.poll(f) for f in range(4, 9)], [LEFT]*4 + [RIGHT | B])
        self.p["gauge_full"] = 1
        self.assertIsNone(self.poll(9))

    def test_preserve_other_ship_entries_and_release_before_b(self):
        for case in ("meter", "hp", "fan", "role", "attack", "panel", "ally"):
            with self.subTest(case=case):
                self._shore()
                self.assertEqual([self.poll(i) for i in range(4)], [LEFT]*4)
                if case == "meter":
                    self.p["gauge_full"] = 3
                elif case == "hp":
                    self.me["hp"] = 21
                elif case == "fan":
                    self.p["weapon_id_hint"] = "0x024C"
                elif case == "role":
                    self.c[29]["role"] = 52
                elif case == "attack":
                    self.s["edge_attacks"] = []
                elif case == "panel":
                    self.p["open_panel"] = "inventory"
                else:
                    self.c[37] = dict(hp=10)
                self.assertIsNone(self.poll(4))
                self.assertIsNone(self.poll(330))

    def test_airborne_threat_interrupts_before_thunder_button(self):
        self._shore()
        ai = Controller(recruit_zhang_he=False)
        ai.deck = self.deck
        args = self.s, self.c, self.s["players"], self.s["enemies"], {}, self.m
        self.assertEqual([ai._ordinary(f, *args) for f in range(4)], [(LEFT, 0)]*4)
        self.s["enemies"][0]["shape"] = 0x508D5E
        self.m[28].update(mode=3, vertical_offset=-12, world_y=196)
        self.assertEqual(ai._ordinary(4, *args), (UP, 0))
        self.assertIsNone(self.poll(5))

    def test_swordsman_has_to_be_safe_before_he_can_heal(self):
        self.make(1)
        self.s.update(timer_hint=18, enemies=[])
        self.me["hp"] = 23
        pack(self.p, (WEILINGXIAN, 1))
        ctrl = Tactics(mission=True, last_spear=True)

        def heal():
            return next((a for a in ctrl._options(88, self.s, self.c, self.m, {1})
                         if a.code == WEILINGXIAN), None)

        self.assertIsNone(heal())
        self.c[28]["hp"] = self.c[29]["hp"] = 0
        aim = heal()
        self.assertEqual(aim.seat, 1)
        wheel = ctrl.items
        self.assertIsNone(wheel._press(88, aim, (5, 5, 2), {WEILINGXIAN: 1}, self.c))
        self.assertEqual(D, wheel._press(88, aim, (5, 5, 1), {WEILINGXIAN: 1}, self.c)[0])
        self.s["phase_byte"] = 1
        self.assertIsNone(heal())
        self.s.update(phase_byte=7, timer_hint=6)
        self.assertIsNone(heal())

    def weak_rear(self):
        s, c, m = scene(who=5)
        s.update(chapter=4, chapter_signal=4, phase_byte=7, section_signal=2)
        s["players"][1].update(weapon_id_hint="0x024C", gauge_full=3, hp_width=88)
        s["players"][2] = dict(s["players"][1], weapon_id_hint="0x0243", character_id=11,
                               center_x=340, hp_width=80, hp_pixels=1, gauge_full=1)
        c[36]["hp"] = 38
        c[37] = dict(hp=1, role=13, form=13)
        c[28] = dict(hp=75, role=63, form=63)
        m[37] = body(345, 186)
        m[28] = body(99, 183, mode=3, z=-7)
        s["enemies"][0].update(shape=0x508D5E, center_x=91)
        s["sprites"][1][5] = 0
        return s, c, m

    def test_rear_spear_keeps_distance_while_scholar_meets_dive(self):
        s, c, m = self.weak_rear()
        self.assertEqual(DeckDefense.keep_distance(s, c, m), RIGHT)
        s["enemies"][0]["shape"] = 0x509296
        self.assertEqual(DeckDefense.keep_distance(s, c, m), RIGHT)
        for d, key, val in ((s, "chapter", 3), (s, "phase_byte", 10), (s, "transition", True),
                            (c[28], "hp", 0), (m[28], "mode", 2), (m[28], "vertical_offset", 0),
                            (c[37], "hp", 17), (m[36], "world_x", 357), (s["players"][2], "center_x", 408),
                            (s["players"][2], "gauge_full", 2), (s["players"][2], "lives_with_current", 2),
                            (s["players"][1], "weapon_id_hint", "0x0248")):
            with self.subTest(key=key, value=val):
                old = d[key]
                d[key] = val
                self.assertIsNone(DeckDefense.keep_distance(s, c, m))
                d[key] = old
        s["sprites"][1][5] = 1
        self.assertIsNone(DeckDefense.keep_distance(s, c, m))
        m[37]["world_x"], m[28]["world_x"] = 70, 278
        self.assertEqual(DeckDefense.keep_distance(s, c, m), LEFT)

    def test_heal_rear_spear_only_during_an_empty_deck_gap(self):
        s, c, m = self.weak_rear()
        use = Tactics(mission=True, last_spear=True)
        p = s["players"][2]
        pack(p, (WEILINGXIAN, 1))
        def herb():
            return next((v for v in use._options(10, s, c, m, {2}) if v.code == WEILINGXIAN), None)

        self.assertIsNone(herb())
        s["enemies"] = []
        c[28]["hp"] = 0
        self.assertEqual(herb().seat, 2)
        s["hit_lanes"] = [dict(x=8)]
        self.assertIsNone(herb())
        s["hit_lanes"] = []
        s["players"][1]["lives_with_current"] = 2
        self.assertIsNone(herb())
        s["players"][1]["lives_with_current"] = 1
        s["phase_byte"] = 10
        self.assertIsNone(herb())
