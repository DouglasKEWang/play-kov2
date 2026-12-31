"""Regular and expert players use the same visible doors and inventory checks."""
import unittest
from unittest.mock import patch

if __package__:
    from . import solo_nanjun as nan
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
else:
    import solo_nanjun as nan
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP


def hand(code):
    return dict(panel_closed=True, inventory_slot_count=1, hud_item_id=code,
                selected_slot=1, hud_item_count=1,
                item_candidates=[dict(slot=1, id=code, count=1)])


class NanjunTest(unittest.TestCase):
    def setUp(self):
        self.n = nan.Nanjun()
        self.p = hand(nan.items.HERB)
        self.s = dict(chapter=5, chapter_signal=7, phase_byte=1, section_signal=4,
                      camera={"x": 1511, "y": 110}, players={1: self.p}, pause_combat=False,
                      sprites=[[366, 64, 48, 49, 7, 2, 0x56819A]])
        self.c = {36: dict(hp=104, role=5, form=5)}
        self.m = {36: dict(world_x=1919, world_y=287, vertical_offset=0, mode=2)}

    def key(self, f):
        return self.n.decide(f, self.s, self.c, self.m)[0]

    def stairs(self):
        self.s.update(phase_byte=3, section_signal=6, camera=dict(x=1390, y=25),
                      sprites=[[322, 186, 208, 38, 18, 1, 0x547BDD],
                               [360, 135, 64, 30, 7, 0, 0x56811E]])
        self.m[36].update(world_x=1806, world_y=214)

    def test_exit_uses_a_short_vertical_step_only_at_a_confirmed_blocked_lion(self):
        self.stairs()
        for i in range(36):
            self.assertIsNone(self.n.decide(i, self.s, self.c, self.m))
        self.s["sprites"].pop()
        self.assertEqual(self.n.decide(36, self.s, self.c, self.m)[0], DOWN)
        self.m[36]["world_y"] = 221
        self.assertEqual(self.n.decide(37, self.s, self.c, self.m)[0], DOWN)
        self.m[36]["world_y"] = 226
        self.assertIsNone(self.n.decide(38, self.s, self.c, self.m))

    def test_no_stair_action_on_threat_motion_missing_cue_or_blocked_input(self):
        self.stairs()
        for changes in ({"sprites": self.s["sprites"][1:]}, {"sprites": self.s["sprites"][:1]},
                        {"section_signal": 5}, {"enemies": [1]}, {"edge_attacks": [1]},
                        {"players": {1: self.p, 2: self.p}}, {"position_suspended": True}):
            guide = nan.Nanjun()
            for i in range(60):
                self.assertIsNone(guide.decide(i, dict(self.s, **changes), self.c, self.m))
        for i in range(40):
            self.m[36]["world_y"] = 213+i%2
            self.assertIsNone(self.n.decide(i, self.s, self.c, self.m))
        self.c[33] = dict(hp=1)
        for i in range(40, 80):
            self.assertIsNone(self.n.decide(i, self.s, self.c, self.m))

    def test_lion_wait_and_arrow_must_belong_to_the_current_section(self):
        self.stairs()
        self.s.update(section_signal=4, camera=dict(x=1393, y=25),
                      sprites=[(319, 186, 208, 38, 18, 1, 0x547BDD),
                               (174, 119, 208, 38, 17, 1, 0x547BDD),
                               (345, 135, 80, 28, 7, 0, 0x5682B5)])
        self.m[36].update(world_x=1807, world_y=215)
        for i in range(62):
            self.assertIsNone(self.n.decide(i, self.s, self.c, self.m))
        self.s["section_signal"] = 5
        marker = self.s["sprites"].pop()
        for i in range(62, 134):
            self.assertIsNone(self.n.decide(i, self.s, self.c, self.m))
        self.assertIsNone(self.n.decide(134, self.s, self.c, self.m))
        self.s["sprites"].append(marker)
        self.assertEqual(self.n.decide(135, self.s, self.c, self.m)[0], DOWN)

    def test_long_hall_both_lions_can_appear_in_section_four(self):
        self.stairs()
        self.s.update(section_signal=4, camera=dict(x=1391, y=25),
                      sprites=[(321, 186, 208, 38, 18, 1, 0x547BDD),
                               (176, 119, 208, 38, 17, 1, 0x547BDD),
                               (345, 135, 80, 28, 7, 0, 0x5682B5)])
        for i in range(72):
            self.assertIsNone(self.n.decide(i, self.s, self.c, self.m))
            if i == 31:
                self.s["sprites"].pop()  # blink
        self.assertEqual(self.n.decide(72, self.s, self.c, self.m)[0], DOWN)
        self.m[36]["world_y"] = 226
        self.assertIsNone(self.n.decide(73, self.s, self.c, self.m))

    def test_long_hall_preserves_missing_signals_and_ordinary_motion(self):
        self.stairs()
        self.s.update(section_signal=4)
        self.s["sprites"].append((177, 119, 208, 38, 17, 1, 0x547BDD))
        for change in (dict(sprites=self.s["sprites"][:2]), dict(sprites=self.s["sprites"][1:]),
                       dict(sprites=self.s["sprites"][::2]), dict(drops=[1]), dict(enemies=[1]),
                       dict(section_signal=3), dict(hit_lanes=[1]), dict(camera=dict(x=1391, y=25))):
            guide = nan.Nanjun()
            for i in range(90):
                self.assertIsNone(guide.decide(i, dict(self.s, **change), self.c, self.m))
        for i in range(90):
            self.m[36]["world_y"] = 214+i%2
            self.assertIsNone(self.n.decide(i, self.s, self.c, self.m))

    def test_upper_door_can_stall_at_both_lions_before_the_section_changes(self):
        self.stairs()
        self.s["section_signal"] = 5
        self.s["sprites"].append((177, 119, 208, 38, 17, 1, 0x547BDD))
        for i in range(72):
            self.assertIsNone(self.n.decide(i, self.s, self.c, self.m))
        self.assertEqual(self.n.decide(72, self.s, self.c, self.m)[0], DOWN)
        for change in (dict(visible=False, drops=[1]), dict(sprites=self.s["sprites"][1:]),
                       dict(enemies=[1]), dict(boss={"slot": 1}), dict(hit_lanes=[1]),
                       dict(camera=dict(x=1390, y=24))):
            guide = nan.Nanjun()
            for i in range(99):
                self.assertIsNone(guide.decide(i, dict(self.s, **change), self.c, self.m))

    def test_no_herb_take_direct_exit_and_do_not_turn_before_marker(self):
        self.s["sprites"][0][0] -= 1
        self.assertIsNone(self.n.decide(2, self.s, self.c, self.m))
        self.s["sprites"][0][0] += 1
        self.p["item_candidates"].clear()
        self.assertEqual(self.key(3), UP | RIGHT)

    def direct_route(self, hero=5):
        self.p.update(character_id=hero, lives_with_current=2)
        self.c[36].update(role=nan.reactions.PLAYER_ROLES[hero],
                          form=nan.reactions.PLAYER_ROLES[hero])
        if hero in (5, 14):
            self.p["item_candidates"].clear()
        self.assertEqual(self.key(3), UP | RIGHT)
        self.s.update(phase_byte=2, sprites=[], camera=dict(x=0, y=0))
        self.m[36].update(world_x=30, world_y=180)

    def test_direct_exit_runs_below_snakes_and_clears_them_before_turning_up(self):
        self.direct_route()
        self.assertEqual(self.key(10), DOWN | RIGHT)
        self.m[36].update(world_x=973, world_y=225)
        self.c[28] = dict(role=72, hp=10)
        self.m[28] = dict(world_x=740)
        self.assertEqual(self.key(400), LEFT)
        self.assertEqual(self.key(401), LEFT | A)
        self.c[28]["hp"] = 0
        self.assertEqual(self.key(402), RIGHT | UP)
        self.assertIsNone(self.n.cast)
        self.assertEqual(self.n.herb.attempts, 0)

    def test_archer_with_herb_never_throws_it_and_ignores_off_map_snake(self):
        self.direct_route(hero=3)
        self.assertEqual(self.key(9), DOWN | RIGHT)
        self.m[36].update(world_x=980, world_y=225)
        self.c[32] = dict(role=72, hp=12)
        self.m[32] = dict(world_x=1723)
        self.assertEqual(self.key(100), RIGHT | UP)
        self.assertIsNone(self.n.cast)
        self.assertEqual(self.n.herb.attempts, 0)

    def test_regular_sun_quan_avoids_the_extra_expert_encounter_with_the_spear(self):
        self.p.update(character_id=8, weapon_id_hint="0x0254", lives_with_current=2)
        self.c[36].update(role=9, form=9)
        for mode, key in (("N", RIGHT | UP), ("R", UP)):
            self.n = nan.Nanjun()
            move = self.n.decide(1, self.s, self.c, self.m, mode=mode)
            self.assertEqual(move[0], key)
            self.assertIs(self.n.upper, False)
        self.s.update(phase_byte=2, sprites=[], camera=dict(x=0, y=0))
        self.m[36].update(world_x=979, world_y=225)
        self.assertEqual(self.n.decide(2, self.s, self.c, self.m, mode="R")[0], RIGHT | UP)
        self.assertIsNone(self.n.cast)
        self.assertEqual(self.n.herb.attempts, 0)

    def test_expert_corridor_requires_weapon_door_and_matching_solo_owner(self):
        self.p.update(character_id=8, weapon_id_hint="0x0254", lives_with_current=2)
        self.c[36].update(role=9, form=9)
        sprites = self.s["sprites"]
        self.s["sprites"] = []
        self.assertIsNone(self.n.decide(1, self.s, self.c, self.m, mode="R"))
        self.s["sprites"] = sprites
        for change in (dict(weapon_id_hint=None), dict(weapon_id_hint="0x0255"),
                       dict(form_hint="夏侯惇"), dict(open_panel="items"), dict(lives_with_current=0),
                       dict(character_id=17)):
            p = dict(self.p, **change)
            s = dict(self.s, players={1: p})
            self.assertFalse(nan._spear_corridor(s, 9, p, "R"))
        self.s["players"][2] = dict(self.p)
        self.assertFalse(nan._spear_corridor(self.s, 9, self.p, "R"))

    def test_tyrant_keeps_the_spear_and_crosses_without_feeding_the_turtle(self):
        self.p.update(character_id=17, weapon_id_hint="0x0254", lives_with_current=2)
        self.c[36].update(role=20, form=20)
        self.m[36].update(world_x=1884)
        self.assertEqual(self.key(1), RIGHT)
        self.m[36].update(world_x=1901)
        self.assertEqual(self.key(2), UP)
        self.assertIs(self.n.upper, False)
        self.s.update(phase_byte=2, sprites=[], camera=dict(x=0, y=0))
        self.m[36].update(world_x=979, world_y=225)
        self.assertEqual(self.key(10), RIGHT | UP)
        self.assertIsNone(self.n.cast)
        self.assertEqual(self.n.herb.attempts, 0)

    def test_tyrant_route_requires_matching_identity_and_equipped_weapon(self):
        for index, code, extra in (
                (8, "0x0254", {}), (17, "0x0255", {}), (17, None, {}),
                (17, "0x0254", dict(form_hint="夏侯惇")),
                (17, "0x0254", dict(open_panel="items")),
                (17, "0x0254", dict(lives_with_current=0))):
            self.n = nan.Nanjun()
            self.p = dict(hand("0x0254"), character_id=index, weapon_id_hint=code, lives_with_current=2)
            self.p.update(extra)
            self.s["players"] = {1: self.p}
            role = nan.reactions.PLAYER_ROLES[index]
            self.c[36].update(role=role, form=role)
            self.assertEqual(self.key(3), UP | RIGHT)

    def test_confirmed_fire_archer_jumps_only_for_a_close_oncoming_snake(self):
        self.p.update(character_id=3, weapon_id_hint="0x0246", lives_with_current=2)
        self.c[36].update(role=3, form=3)
        self.assertEqual(self.key(3), UP)
        self.assertIs(self.n.upper, False)
        self.s.update(phase_byte=2, sprites=[], camera=dict(x=0, y=0))
        self.m[36].update(world_x=336, world_y=225)
        self.c[28] = dict(role=72, hp=10)
        self.m[28] = dict(world_x=310, world_y=225)
        self.assertEqual(self.key(8), RIGHT)
        self.m[28].update(world_x=472)
        self.assertEqual(self.key(9), RIGHT)
        self.m[28].update(world_x=453, world_y=195)
        self.assertEqual(self.key(10), RIGHT)
        self.m[28].update(world_y=238)
        self.assertEqual([self.key(f) for f in range(11, 18)],
                         [DOWN]*3 + [DOWN | RIGHT]*3 + [B])
        self.m[36].update(vertical_offset=-12)
        self.assertEqual(self.key(18), 0)
        self.m[36].update(world_x=973, world_y=224, vertical_offset=0)
        self.assertEqual(self.key(100), LEFT)
        self.assertEqual(self.key(102), 0)
        self.m[28].update(world_x=892)
        self.assertEqual(self.key(109), A)
        self.c[28]["hp"] = 0
        self.assertEqual(self.key(110), UP | RIGHT)
        self.assertIsNone(self.n.cast)
        self.assertEqual(self.n.herb.attempts, 0)

    def test_unconfirmed_or_hidden_archer_keeps_the_original_door(self):
        for identity, weapon in ((3, None), (3, "0x0244"), (12, "0x0246")):
            self.n = nan.Nanjun()
            self.p.update(character_id=identity, weapon_id_hint=weapon, lives_with_current=2)
            role = nan.reactions.PLAYER_ROLES[identity]
            self.c[36].update(role=role, form=role)
            self.assertEqual(self.key(3), UP | RIGHT)

    def test_no_solo_snake_inputs_without_verified_actor(self):
        self.direct_route()
        for change in (dict(character_id=3), dict(character_id=None), dict(lives_with_current=0),
                       dict(open_panel="items"), dict(form_hint=True)):
            state = dict(self.s, players={1: dict(self.p, **change)})
            self.assertIsNone(self.n.decide(4, state, self.c, self.m))
        self.s["players"][2] = dict(character_id=3)
        self.assertIsNone(self.n.decide(5, self.s, self.c, self.m))
        self.assertIsNone(self.n.since)

    def test_direct_snake_attack_has_a_time_limit_and_skips_turtle_return(self):
        self.direct_route(hero=14)
        self.m[36].update(world_x=980, world_y=225)
        self.c[30] = dict(role=72, hp=10)
        self.m[30] = dict(world_x=974)
        self.assertEqual(self.key(10), LEFT)
        self.assertEqual(self.key(1710), RIGHT | UP)
        self.n.corner = 1710
        self.s["timer_hint"] = 2
        self.assertEqual(self.key(1711), RIGHT | UP)
        self.s["timer_hint"] = 80
        self.n.returned = True
        self.assertEqual(self.key(1712), RIGHT | UP)

    def test_changing_phase_alone_does_not_open_the_wheel(self):
        self.assertEqual(self.key(5), UP)
        self.s.update(phase_byte=2, sprites=[])
        self.assertEqual(self.key(6), 0)
        self.assertIsNone(self.n.corner)
        self.s["camera"] = dict(x=0, y=0)
        self.m[36].update(world_x=30, world_y=180)
        self.assertEqual(self.key(10), RIGHT | DOWN)
        self.assertIsNone(self.n.corner)

    def test_confirm_solo_herb_stack_before_throw_then_wait_for_down_arrow(self):
        self.assertEqual(self.key(5), UP)
        self.s.update(phase_byte=2, sprites=[], camera={"x": 576, "y": 27})
        self.m[36].update(world_x=876, world_y=225)
        self.n.since = self.n.corner = self.n.facing = self.n.cleared = 5
        with patch.object(nan.reactions, "face_left", return_value=False):
            self.p.update(hud_item_id="0x023A")
            self.assertEqual(self.key(55), 0)
            self.p.update(hud_item_id=nan.items.HERB)
            self.assertEqual(self.key(56), B | C)
            self.assertEqual(self.key(57), 0)
        self.s["sprites"] = [[311, 159, 48, 49, 7, 0, 0x56819A]]
        self.assertEqual(self.key(390), DOWN)

    def test_only_the_separate_iron_boxes_are_valid_attack_targets(self):
        self.s.update(phase_byte=8, camera={"x": 0, "y": 6})
        self.m[36].update(world_x=214, world_y=195)
        self.s["chests"] = [{"style": "wood", "source": "fixed"}]
        self.assertFalse(self.key(48) & A)
        self.s["chests"].append({"style": "iron", "source": "first"})
        with patch.object(nan.reactions, "face_left", return_value=True):
            self.assertEqual(self.key(56), A)
        self.s.update(chapter_signal=5)
        self.assertIsNone(self.n.decide(57, self.s, self.c, self.m))

    def test_item_cursor_and_equipped_weapon_are_separate(self):
        self.p.update(hand(nan.ICE), character_id=5, lives_with_current=1, weapon_id_hint=nan.SWORD)
        self.s.update(phase_byte=8, camera={"x": 0, "y": 6})
        self.assertEqual(self.key(1), 0)
        self.assertEqual(self.key(8), D)
        self.assertEqual(self.key(10), 0)
        self.p.update(hand(nan.SWORD))
        self.assertNotEqual(self.key(45), B | C)
        self.p.update(weapon_id_hint=nan.ICE)
        self.assertEqual(self.key(46), B | C)
        self.assertNotEqual(self.key(47), B | C)
        self.assertNotEqual(self.key(80), B | C)

    def test_fire_fan_requires_both_swap_and_discard_receipts_solo_or_paired(self):
        for hero, role, paired in ((5, 5, False), (14, 16, False), (5, 5, True)):
            with self.subTest(hero=hero, paired=paired):
                self.n = nan.Nanjun()
                self.c[36].update(role=role, form=role)
                self.s.update(phase_byte=8, camera={"x": 0, "y": 6})
                if paired:
                    self.s["players"][2] = dict(character_id=11, weapon_id_hint="0x0243")
                self.p.update(hand(nan.ICE), character_id=hero, lives_with_current=1, weapon_id_hint=nan.FAN)
                self.assertEqual(self.key(0), 0)
                self.assertEqual(self.key(7), D)
                self.p["weapon_id_hint"] = nan.ICE
                self.assertNotEqual(self.key(43), B | C)
                self.p.update(hand(nan.FAN))
                self.p["hud_item_id"] = nan.SWORD
                self.assertNotEqual(self.key(44), B | C)
                self.p["hud_item_id"] = nan.FAN
                self.assertEqual(self.key(45), B | C)
                self.assertEqual(self.key(46), 0)
                self.p.update(item_candidates=[], inventory_slot_count=0, hud_item_id=None)
                self.assertEqual(self.key(47), RIGHT)
                self.assertEqual(self.n.discarded, 47)

    def test_do_not_replace_red_sword_or_guess_original_weapon(self):
        self.p.update(character_id=5, lives_with_current=1, weapon_id_hint=nan.RED)
        self.assertEqual(self.key(0), UP)
        self.assertFalse(self.n.upper)
        self.s.update(phase_byte=8, camera={"x": 0, "y": 6})
        for weapon in (nan.RED, None, "0x024A"):
            self.p.update(hand(nan.ICE), weapon_id_hint=weapon)
            self.assertEqual(self.key(8), RIGHT)
            self.assertIsNone(self.n.used)
        self.p.update(weapon_id_hint=nan.FAN, inventory_slot_count=2)
        self.p["item_candidates"].append(dict(slot=2, id=nan.RED, count=1))
        self.assertEqual(self.key(10), RIGHT)
        self.assertIsNone(self.n.used)

    def test_no_exchange_when_companion_wheel_or_foe_interrupts(self):
        self.p.update(hand(nan.ICE), character_id=5, lives_with_current=1, weapon_id_hint=nan.FAN)
        self.s.update(phase_byte=8, camera={"x": 0, "y": 6})
        self.assertEqual(self.key(1), 0)
        self.s["players"][2] = dict(open_panel="items")
        self.assertEqual(self.key(10), RIGHT)
        self.s["players"][2].clear()
        self.s["edge_attacks"] = [dict(slot=1)]
        self.assertEqual(self.key(11), RIGHT)
        self.assertIsNone(self.n.used)

    def test_wheel_rejects_ambiguous_counts_or_vanished_slot(self):
        self.p["item_candidates"][0].update(count=2)
        self.assertIsNone(self.n.herb.choose(1, self.s, self.p, nan.items.HERB))
        self.p.update(hand(nan.items.HERB), panel_closed=False, open_panel="items",
                      panel_slots=[dict(id="0x023A", selected=True, count=1)])
        self.assertIsNone(self.n.herb.choose(2, self.s, self.p, nan.items.HERB))


if __name__ == "__main__":
    unittest.main()
