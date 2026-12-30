"""Cross-check ship arrows, light order, the herb, and paired chest work."""
import unittest

if __package__:
    from . import live_duo_weapons as route
    from . import live_duo_turtle as turtle
    from .pgm import A, B, C, D, LEFT, RIGHT, DOWN, UP
else:
    import live_duo_weapons as route
    import live_duo_turtle as turtle
    from pgm import A, B, C, D, LEFT, RIGHT, DOWN, UP


def game(*, chapter=4, phase=2):
    p = dict(character_id=5, weapon_id_hint=route.FAN, position_valid=True, lives_with_current=1,
             hp_pixels=38, gauge_full=2, panel_closed=True, inventory_slot_count=1,
             item_candidates=[dict(id="0x021E", slot=1, count=1)], selected_slot=1,
             hud_item_id="0x021E", hud_item_count=1, sprite_index=0)
    q = dict(p, character_id=11, weapon_id_hint="0x0243", sprite_index=1, hp_pixels=21,
             inventory_slot_count=0, item_candidates=[])
    s = dict(chapter=chapter, chapter_signal=4 if chapter == 4 else 7,
             phase_byte=phase, section_signal=1, timer_hint=9, camera=dict(x=640, y=16),
             sprites=[(0, 0, 64, 64, 1, 0, 0), (0, 0, 64, 64, 1, 0, 0),
                      (371, 199, 80, 28, 7, 0, 0x5682B5)], players={1: p, 2: q}, pause_combat=False)
    c = {36: dict(role=5, form=5, hp=38), 37: dict(role=13, form=13, hp=21)}
    m = {k: dict(mode=2, world_x=x, world_y=198, vertical_offset=0) for k, x in ((36, 975), (37, 886))}
    return s, c, m


def at_stern():
    s, c, m = game(phase=9)
    s.update(section_signal=4, camera={"x": 440, "y": 24})
    s["players"][1].update(weapon_id_hint=route.SWORD)
    c[28] = dict(role=35, form=35, hp=704)
    c[37].update(hp=1)
    m[28] = dict(mode=2, world_x=815, world_y=239, vertical_offset=0)
    m[36].update(world_x=574, world_y=247)
    m[37].update(world_x=582, world_y=247)
    return s, c, m


class WeaponTests(unittest.TestCase):
    def test_sword_stern_only_on_lower_edge_with_meters_and_red_spear(self):
        s, c, m = at_stern()
        self.assertEqual(route.WeaponRoutes().poll(3, s, c, m)[0], (UP, UP))
        for changed in (dict(s, section_signal=3), dict(s, phase_byte=10),
                        dict(s, timer_hint=None), dict(s, prompt="dialogue")):
            self.assertIsNone(route.WeaponRoutes().poll(3, changed, c, m))
        self.assertIsNone(route.WeaponRoutes().poll(3, s, {**c, 37: dict(c[37], hp=60)}, m))
        self.assertIsNone(route.WeaponRoutes().poll(3, s, c, {**m, 37: dict(m[37], world_y=186)}))
        for changes in (dict(weapon_id_hint="0x0244"), dict(gauge_full=0), dict(open_panel="items")):
            other = dict(s["players"][2], **changes)
            changed = dict(s, players={1: s["players"][1], 2: other})
            self.assertIsNone(route.WeaponRoutes().poll(3, changed, c, m))

    def test_phoenix_requires_air_hit_damage_and_flight_in_the_right_direction(self):
        s, c, m = at_stern()
        handler = route.SwordStern()
        handler.started, handler.last, handler.cast, handler.lift = 0, 198, 10, 106
        m[28].update(world_x=601, world_y=241, mode=12, vertical_offset=-58)
        m[36].update(world_x=622, world_y=240)
        m[37].update(world_x=636, world_y=234)
        self.assertEqual(handler.poll(199, s, c, m)[0], (LEFT | A, 0))
        m[28].update(world_x=580, mode=8, vertical_offset=-67)
        self.assertEqual(handler.poll(200, s, c, m)[0][1], 0)
        c[28].update(hp=686)
        m[28].update(world_x=622)
        self.assertEqual(handler.poll(201, s, c, m)[0][1], 0)
        m[28].update(world_x=580)
        self.assertEqual(handler.poll(202, s, c, m)[0][1], DOWN)
        # An external interruption while entering a skill cancels it.
        self.assertIsNone(handler.poll(204, s, c, m))
        self.assertIsNone(handler.poll(205, s, c, m))

    def test_failed_lift_does_not_repeat_the_meter_command(self):
        s, c, m = at_stern()
        handler = route.SwordStern()
        self.assertEqual(handler.poll(0, s, c, m)[0], (UP, UP))
        m[36].update(world_y=232)
        m[28].update(mode=3)
        keys = [handler.poll(t, s, c, m) for t in range(1, 275)]
        self.assertTrue(handler.done)
        self.assertEqual([i for i, ans in enumerate(keys) if ans and ans[0][0] & B], [3, 4, 5])
        self.assertFalse(any(ans and ans[0][1] & B for ans in keys))

    def test_zhou_tai_right_wall_is_a_retreat_not_an_immediate_launch(self):
        s, c, m = game(chapter=5, phase=0)
        s.update(boss=dict(name="周泰"))
        s["players"][1].update(weapon_id_hint=route.SWORD)
        c[28] = dict(role=36, form=36, hp=1056)
        m[28] = dict(world_x=1422, world_y=194, mode=2, vertical_offset=0)
        m[36].update(world_x=1377, world_y=176)
        m[37].update(world_x=1376, world_y=199)
        self.assertEqual(route.WeaponRoutes().poll(0, s, c, m)[0], (LEFT, LEFT))
        for variant in (dict(s, section_signal=2), dict(s, boss=dict(name="黄盖")),
                        dict(s, exit_hint=True), dict(s, chapter_signal=4)):
            self.assertIsNone(route.WeaponRoutes().poll(0, variant, c, m))
        self.assertIsNone(route.WeaponRoutes().poll(0, s, c, m, busy=True))
        s["players"][1].update(weapon_id_hint=route.FAN)
        self.assertIsNone(route.WeaponRoutes().poll(0, s, c, m))

    def test_keep_the_gold_when_the_wheel_has_already_changed_to_dragon_water(self):
        s, c, m = game(chapter=5, phase=0)
        s.update(boss=dict(name="周泰"))
        s["players"][1].update(weapon_id_hint=route.SWORD)
        p = s["players"][2]
        p.update(hud_item_id="0x021B", hud_item_count=1, inventory_slot_count=1,
                 item_candidates=[dict(id="0x021B", count=1, slot=1)])
        c[28] = dict(role=36, form=36, hp=246)
        c[29] = dict(role=53, form=53, hp=22)
        m[28] = dict(world_x=1470, world_y=189, mode=8, vertical_offset=-18)
        m[29] = dict(world_x=1078, world_y=185, mode=2, vertical_offset=0)
        m[36].update(world_x=1240, world_y=200)
        m[37].update(world_x=1194, world_y=202)
        gate = route.SwordGate()
        gate.finish = 0
        self.assertFalse(gate._counter(5, s, c, m)[0][1] & D)
        p.update(hud_item_id="0x022A", item_candidates=[dict(id="0x022A", count=1, slot=1)])
        self.assertEqual(gate._counter(5, s, c, m)[0][1], D)
        self.assertEqual(gate._counter(6, s, c, m)[0][1], 0)

    def test_do_not_lose_the_upper_arrow_to_an_unseen_guard_from_the_last_room(self):
        s, c, m = game(chapter=5, phase=1)
        s.update(section_signal=4, camera={"x": 1550, "y": 72},
                 sprites=[(327, 102, 48, 49, 7, 2, 0x56819A)])
        s["players"][1].update(weapon_id_hint=route.SWORD)
        c[34] = dict(role=56, form=56, hp=62)
        m[36].update(world_x=1790, world_y=245)
        m[37].update(world_x=1951, world_y=256)
        self.assertEqual(route.WeaponRoutes().poll(1, s, c, m)[0], (RIGHT, UP))
        self.assertIsNone(route.WeaponRoutes().poll(1, dict(s, enemies=[dict(slot=7)]), c, m))
        c[29] = dict(role=53, form=53, hp=70)
        self.assertIsNone(route.WeaponRoutes().poll(1, s, c, m))

    def test_reload_right_after_the_turtle_has_eaten_the_only_herb(self):
        s, c, m = game(chapter=5, phase=2)
        s.update(camera={"x": 576, "y": 16}, sprites=[(317, 170, 48, 49, 7, 0, 0x56819A)])
        s["players"][1].update(item_candidates=[], inventory_slot_count=0, weapon_id_hint=route.SWORD)
        nav = route.WeaponRoutes()
        self.assertEqual(nav.poll(7, s, c, m)[0], (DOWN, DOWN))
        s["sprites"] = []
        self.assertEqual(nav.poll(8, s, c, m)[0], (DOWN, DOWN))
        self.assertIsNone(nav.poll(240, s, c, m))

    def test_resume_after_changing_weapons_does_not_repeat_the_puzzle(self):
        s, c, m = game(phase=5)
        s["players"][1].update(weapon_id_hint=route.SWORD)
        self.assertEqual(route.WeaponRoutes().poll(20, s, c, m)[0], (UP | RIGHT, UP | RIGHT))
        s, c, m = game(chapter=5, phase=8)
        s["players"][1].update(weapon_id_hint=turtle.ICE)
        self.assertEqual(route.WeaponRoutes().poll(20, s, c, m)[0], (RIGHT, RIGHT))

    def test_turtle_needs_both_wooden_boxes_before_guessing_the_first_reel(self):
        s, _, _ = game(chapter=5, phase=8)
        s.update(section_signal=3, camera={"x": 0, "y": 0},
                 sprites=[(100, 148, 48, 25, 8, 0, 0x779F93), (118, 158, 64, 29, 8, 0, 0x77A066)])
        self.assertIs(turtle._paired_chests(s), s)
        s["sprites"].append((376, 148, 48, 25, 8, 0, 0x779F93))
        self.assertEqual(turtle._paired_chests(s)["chests"], [dict(style="iron", source="first")])
        self.assertNotIn("chests", s)

    def test_wait_for_real_exit_turn_both_players_to_the_left(self):
        s, c, m = game()
        nav = route.WeaponRoutes()
        old = dict(s, sprites=s["sprites"][:2])
        self.assertIsNone(nav.poll(0, old, c, m))
        self.assertEqual(nav.poll(1, s, c, m)[0], (LEFT | DOWN,)*2)
        self.assertEqual(nav.poll(5, old, c, m)[0], (LEFT | DOWN,)*2)
        self.assertIsNone(nav.poll(800, old, c, m))

    def test_skip_wrong_party_or_prompt_or_external_input(self):
        s, c, m = game()
        nav = route.WeaponRoutes()
        for changes in (dict(chapter_signal=7), dict(prompt="choice"), dict(transition=True),
                        dict(players={1: s["players"][1]}), dict(boss={"name": "甘宁"})):
            self.assertIsNone(nav.poll(0, dict(s, **changes), c, m))
        self.assertIsNone(nav.poll(1, s, c, m, busy=True))
        self.assertIsNone(nav.poll(2, s, {**c, 38: dict(hp=1)}, m))
        self.assertIsNone(nav.poll(3, s, {**c, 37: dict(c[37], form=41)}, m))

    def test_do_not_open_wrong_panel_to_free_a_weapon_slot(self):
        s, c, m = game(phase=18)
        p = s["players"][1]
        nav = route.WeaponRoutes()
        self.assertIsNone(nav._space(0, s, p, m[36]))
        for i in range(2, 9):
            p["item_candidates"].append(dict(id="0x023%d" % i, slot=i, count=1))
        p["inventory_slot_count"] = 8
        self.assertIsNone(nav._space(1, s, p, m[36]))
        p["item_candidates"][-1].update(id="0x022C", count=2)
        p.update(selected_slot=8, hud_item_id="0x022C", hud_item_count=2)
        self.assertEqual(nav._space(2, s, p, m[36])[0], (B | C, 0))
        self.assertEqual(nav._space(3, s, p, m[36])[0], (0, 0))

    def test_corridor_without_the_herb_does_not_open_a_wheel(self):
        s, c, m = game(chapter=5, phase=2)
        s.update(camera={"x": 540, "y": 0})
        p = s["players"][1]
        p["item_candidates"][0]["id"] = "0x021B"
        self.assertIsNone(route.WeaponRoutes().poll(0, s, c, m))

    def test_enter_right_door_only_after_blast(self):
        s, c, m = game(phase=5)
        s.update(section_signal=3, wu_ship=dict(hit=[3, 5], blast=True))
        nav = route.WeaponRoutes()
        self.assertEqual(nav.poll(0, s, c, m)[0], (RIGHT | UP, RIGHT | UP))
        s["wu_ship"] = None
        self.assertEqual(nav.poll(5, s, c, m)[0], (RIGHT | UP, RIGHT | UP))

    def test_no_herb_throw_on_the_wrong_level(self):
        s, c, m = game(chapter=5, phase=2)
        s.update(chapter_signal=5)
        self.assertIsNone(route.WeaponRoutes().poll(0, s, c, m))

    def test_never_swing_during_hatch_or_lamp_transition(self):
        s, c, m = game(phase=18)
        s.update(camera={"x": 1089, "y": 25}, section_signal=3)
        m[36].update(world_x=1341, world_y=176, mode=1)
        m[37].update(world_x=1275, world_y=198)
        del s["players"][1]
        nav = route.WeaponRoutes()
        self.assertEqual(nav.poll(7, s, c, m)[0], (0, RIGHT | UP))
        m[37].update(world_x=1416)
        self.assertEqual(nav.poll(8, s, c, m)[0], (0, LEFT | UP))
        m[36]["mode"] = 2
        self.assertIsNone(nav.poll(9, s, c, m))

    def test_second_partner_exits_to_upper_left_even_after_portrait_fades(self):
        s, c, m = game(phase=5)
        s.update(camera={"x": 0, "y": 26}, section_signal=3)
        m[36].update(world_x=233, world_y=173)
        m[37].update(world_x=85, world_y=160, mode=1, vertical_offset=-220)
        del s["players"][2]
        nav = route.WeaponRoutes()
        self.assertIsNone(nav.poll(980, s, c, m))
        nav.treasure.enter = 11
        self.assertEqual(nav.poll(981, s, c, m)[0], (UP | LEFT, 0))

    def test_spear_intercepts_dive_but_thunder_waits_for_all_birds(self):
        s, c, m = game(chapter=5, phase=1)
        s.update(section_signal=3)
        s["players"][1].update(weapon_id_hint=route.SWORD)
        m[36].update(world_x=1505, world_y=308)
        m[37].update(world_x=1518, world_y=304)
        for i, x in enumerate((1407, 1186, 1721, 1078, 1831), 28):
            c[i] = dict(role=70, hp=12)
            m[i] = dict(world_x=x, world_y=312, mode=6 if i == 28 else 2, vertical_offset=-90)
        ctrl = route.WeaponRoutes()
        self.assertEqual(ctrl.poll(10, s, c, m)[0], (0, 0))
        self.assertEqual(ctrl.poll(47, s, c, m)[0], (0, DOWN))
        self.assertEqual(ctrl.poll(51, s, c, m)[0], (0, UP | A))
        for i, x in enumerate((1420, 1300, 1545, 1272, 1623), 28):
            m[i]["world_x"] = x
        self.assertEqual(ctrl.poll(98, s, c, m)[0], (RIGHT, UP))
        self.assertEqual(ctrl.poll(102, s, c, m)[0], (LEFT | B, UP))
        self.assertIsNone(ctrl.poll(210, s, c, m))

    def test_spend_one_readied_fire_bomb_in_the_dry_corridor(self):
        s, c, m = game(chapter=5, phase=2)
        p = s["players"][2]
        p.update(inventory_slot_count=2, item_candidates=[dict(slot=1, id="0x022B", count=3),
                                                          dict(slot=2, id="0x022D", count=2)],
                 selected_slot=1, hud_item_id="0x022B", hud_item_count=3)
        m[36].update(world_x=258, world_y=180)
        m[37].update(world_x=266, world_y=185)
        c[29] = dict(role=72, hp=10)
        ctrl = route.WeaponRoutes()
        self.assertEqual(ctrl.poll(90, s, c, m)[0], (0, D))
        self.assertEqual(ctrl.poll(91, s, c, m)[0], (0, 0))
        p["item_candidates"][0]["count"] = p["hud_item_count"] = 2
        for f in range(92, 105):
            self.assertEqual(ctrl.poll(f, s, c, m)[0][1] & D, 0)

    def test_approach_before_opening_the_wheel_for_a_lotus(self):
        s, c, m = game(chapter=5, phase=2)
        p = s["players"][2]
        p.update(inventory_slot_count=2, item_candidates=[dict(slot=1, id="0x023A", count=1),
                                                          dict(slot=2, id="0x022D", count=1)],
                 selected_slot=1, hud_item_id="0x023A", hud_item_count=1)
        m[36].update(world_x=258, world_y=180)
        m[37].update(world_x=266, world_y=185)
        c[29] = dict(role=72, hp=10)
        route_ai = route.WeaponRoutes()
        self.assertEqual(route_ai.poll(90, s, c, m)[0], (RIGHT, RIGHT))
        m[36].update(world_x=327)
        m[37].update(world_x=335)
        self.assertEqual(route_ai.poll(113, s, c, m)[0], (0, C))

    def test_reserve_herb_and_throw_exactly_one_lotus(self):
        s, c, m = game(chapter=5, phase=2)
        s["camera"] = {"x": 0, "y": 16}
        p = s["players"][2]
        p.update(inventory_slot_count=1, item_candidates=[dict(slot=1, id="0x022D", count=3)],
                 selected_slot=1, hud_item_id="0x022D", hud_item_count=3)
        m[36].update(world_x=310)
        m[37].update(world_x=280)
        c[29] = dict(role=72, hp=10)
        nav = route.WeaponRoutes()
        self.assertEqual(nav.poll(90, s, c, m)[0], (0, D))
        self.assertEqual(nav.poll(91, s, c, m)[0], (0, 0))
        for f in range(92, 135):
            self.assertFalse(nav.poll(f, s, c, m)[0][1] & D)
