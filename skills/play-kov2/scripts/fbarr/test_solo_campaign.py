"""Campaign junctions and signs on both paths, for a single credit."""
import struct
import unittest

if __package__:
    from . import kov2_state, solo_campaign as route, reactions
    from .pgm import A, B, LEFT, RIGHT, DOWN, UP
else:
    import solo_campaign as route
    import kov2_state
    import reactions
    from pgm import A, B, LEFT, RIGHT, DOWN, UP


class Campaign(unittest.TestCase):
    def test_ship_archer_requires_a_live_body_and_a_unique_drawing(self):
        watch = route.DeckWatch()
        s = dict(chapter_signal=4, phase_byte=15, section_signal=3,
                 camera=dict(x=273, y=21), players={1: dict(center_x=409, position_valid=True)},
                 sprites=[[-42, 104, 96, 62, 15, 0, 0x4E693D]])
        c = {36: dict(hp=96, role=6), 31: dict(hp=23, role=60)}
        m = {31: dict(world_x=278, world_y=184, vertical_offset=0, mode=2)}
        for f in range(0, 200, 20):
            self.assertIsNone(watch.find(f, s, c, m, []))
        target = watch.find(200, s, c, m, [])
        self.assertEqual((target["slot"], target["center_x"], target["lane_y"]), (4, 6, 163))
        s["players"][1]["center_x"] = 300
        self.assertIsNotNone(watch.find(201, s, c, m, []))
        for bad in ([], s["sprites"]*2, [[-42, 104, 96, 62, 14, 0, 0x4E693D]]):
            self.assertIsNone(watch.find(202, dict(s, sprites=bad), c, m, []))
        self.assertIsNone(watch.find(203, s, {36: c[36], 31: dict(hp=0, role=60)}, m, []))
        wrong_line = {31: dict(m[31], world_y=234)}
        self.assertIsNone(watch.find(203, s, c, wrong_line, []))
        self.assertIsNone(watch.find(204, s, c, m, [target]))
        self.assertIsNone(watch.find(205, s, c, m, []))
        self.assertIsNone(watch.find(206, dict(s, section_signal=4), c, m, []))

    def dock(self, hero=20):
        s = dict(chapter_signal=4, phase_byte=0, section_signal=1, timer_hint=8,
                 camera=dict(x=1089, y=25), players={1: dict(lives_with_current=2,
                                                           panel_closed=True, position_valid=True)})
        c = {36: dict(role=hero, form=hero, hp=101), 28: dict(role=63, hp=12), 29: dict(role=63, hp=8)}
        m = {36: dict(world_x=1473, world_y=198, mode=2, vertical_offset=0)}
        m.update({i: dict(world_x=1300, world_y=22, mode=1, vertical_offset=0) for i in (28, 29)})
        return s, c, m

    def test_initial_boarding_short_timer_climb_after_stalling_at_right_rail(self):
        for hero in (0, 5, 9, 20):
            s, c, m = self.dock(hero)
            state = None
            for _ in range(12):
                state, key = route.board(state, s, c, m)
                self.assertIsNone(key)
            state, key = route.board(state, s, c, m)
            self.assertEqual(key[0], RIGHT | UP)
            m[36].update(world_x=1488, world_y=181)
            state, key = route.board(state, s, c, m)
            self.assertEqual(key[0], RIGHT | UP)
            m[36].update(mode=1, vertical_offset=-3)
            self.assertEqual(route.board(state, s, c, m), (None, None))

    def test_boarding_ramp_only_when_blocked_and_sailors_have_left(self):
        for key, value, group in (
                ("timer_hint", 10, "s"), ("timer_hint", 0, "s"), ("hit_lanes", [{}], "s"),
                ("edge_attacks", [{}], "s"), ("enemies", [{}], "s"), ("prompt", "choice", "s"),
                ("transition", True, "s"), ("camera", {"x": 1089, "y": 22}, "s"),
                ("role", 59, "c"), ("world_x", 1301, "m"), ("world_y", 24, "m"),
                ("mode", 2, "m"), ("vertical_offset", -1, "m"), ("panel_closed", False, "p"),
                ("pose_hint", "down", "p"), ("position_valid", False, "p"), ("mode", 8, "b")):
            s, c, m = self.dock()
            old = ("dock", (20, 101, 2), 1473, 198, 11)
            entry = {"s": s, "p": s["players"][1], "c": c[28], "m": m[28], "b": m[36]}[group]
            entry[key] = value
            self.assertEqual(route.board(old, s, c, m), (None, None), (key, value))

    def test_boarding_ramp_resets_when_walking_or_hurt_and_limits_retry(self):
        s, c, m = self.dock()
        for old in (("dock", (20, 101, 2), 1472, 198, 11), ("dock", (20, 112, 2), 1473, 198, 11)):
            state, key = route.board(old, s, c, m)
            self.assertIsNone(key)
            self.assertEqual(state[-1], 0)
        old = ("dock", (20, 101, 2), 1473, 198, 42)
        self.assertEqual(route.board(old, s, c, m), (None, None))

    def test_hidden_archer_can_keep_the_plain_bow_on_the_wei_route(self):
        for bow in ("0x0244", "0x0246"):
            self.assertEqual(route.river(14, dict(weapon_id_hint=bow))[0], A)
            self.assertEqual(route.river(3, dict(weapon_id_hint=bow))[0], B)
        self.assertEqual(route.river(14, dict(item_candidates=[dict(id="0x0246", count=1)]))[0], A)
        self.assertEqual(route.river(14, dict(item_candidates=[dict(id="0x0244", count=1)]))[0], B)
        for bow in (None, "0x0245", "0x0247", "0x025D"):
            self.assertEqual(route.river(14, dict(weapon_id_hint=bow))[0], B)

    def test_solo_wu_right_door_huang_gai_can_arrive_before_the_seventh_wave(self):
        for hp in (849, 831):
            raw = bytearray(0x20000)
            raw[0x13AD0], raw[0x13DDA] = 6, 112
            raw[0x11082], raw[0x17100] = 2, 1
            raw[0x16E21], raw[0x17121] = 0x36, 0x37
            struct.pack_into(">H", raw, 0x13DC8, 6)
            struct.pack_into(">BBH", raw, 0x1124C, 3, 3, hp)
            width = hp-704
            struct.pack_into(">I", raw, 0x11088, 0x90592C+width//8*4)
            raw[0x11084] = width % 8
            self.assertEqual(kov2_state._boss(raw, 7),
                             dict(name="黄盖", hp_pixels=hp, hp_width=1056, slot=None))
            for off, value in ((0x13DDA+0x406, 80), (0x13DC9, 5), (0x16E21, 0x49),
                               (0x17121, 0x4A), (0x11250, 1), (0x1141A, 1)):
                changed = raw.copy()
                changed[off] = value
                self.assertIsNone(kov2_state._boss(changed, 7))
            raw[0x13DC9], raw[0x13DDA+0x406] = 7, 80
            self.assertEqual(kov2_state._boss(raw, 7)["name"], "黄盖")

    def test_solo_wu_fifth_wave_can_still_have_gan_ning_on_the_lower_bar(self):
        for hp in (298, 181, 130):
            raw = bytearray(0x20000)
            raw[0x13AD0], raw[0x13DDA] = 10, 96
            raw[0x11082], raw[0x17100] = 2, 2
            raw[0x16E21], raw[0x17121] = 0x32, 0x34
            struct.pack_into(">H", raw, 0x13DC8, 5)
            struct.pack_into(">BBH", raw, 0x1124C, 2, 1, hp)
            struct.pack_into(">I", raw, 0x11088, 0x90592C+hp//8*4)
            raw[0x11084] = hp % 8
            self.assertEqual(kov2_state._boss(raw, 4),
                             dict(name="甘宁", hp_pixels=hp, hp_width=704, slot=None))
            for off, other in ((0x17100, 1), (0x1124D, 2), (0x11250, 1), (0x1141A, 2),
                               (0x13DDA+0x406, 66), (0x13DC9, 6), (0x16E21, 0x44),
                               (0x17121, 0x45), (0x11084, (hp+1) % 8)):
                bad = raw.copy()
                bad[off] = other
                self.assertIsNone(kov2_state._boss(bad, 4))

    def test_zhou_tai_pressure_requires_the_real_boss_and_a_reachable_lane(self):
        s = dict(chapter_signal=7, phase_byte=0, timer_hint=40,
                 players={1: {"weapon_id_hint": "0x024C"}},
                 boss=dict(name="周泰", slot=1, hp_pixels=390))
        troops = [dict(slot=2, is_boss=False), dict(slot=1, is_boss=True)]
        c = {28: dict(role=36, hp=390)}
        m = {36: dict(world_x=917, world_y=180),
             28: dict(world_x=781, world_y=187, vertical_offset=0, mode=2)}
        self.assertIs(route.palace_target(s, c, m, troops), troops[1])
        for patch in (dict(timer_hint=None), dict(timer_hint=60), dict(timer_hint=0),
                      dict(second_boss=True), dict(phase_byte=1), dict(chapter_signal=5),
                      dict(players={1: {"weapon_id_hint": "0x0248"}}),
                      dict(boss=dict(name="周泰", slot=2, hp_pixels=390))):
            self.assertIsNone(route.palace_target(dict(s, **patch), c, m, troops))
        for patch in (dict(world_y=240), dict(world_x=640), dict(vertical_offset=-81)):
            self.assertIsNone(route.palace_target(s, c, {36: m[36], 28: dict(m[28], **patch)}, troops))
        self.assertIsNone(route.palace_target(s, c, m, troops[:1]))
        c[28]["hp"] = 330
        self.assertIsNone(route.palace_target(s, c, m, troops))

    @staticmethod
    def scene(phase=1, section=1, x=425, y=178):
        s = dict(chapter_signal=4, phase_byte=phase, section_signal=section,
                 camera=dict(x=0, y=0), sprites=[])
        return s, {36: dict(hp=30, role=5, form=5)}, {
            36: dict(world_x=x, world_y=y, mode=2, vertical_offset=0)}

    def test_every_portrait_has_an_intent_for_both_late_votes(self):
        for who in reactions.PLAYER_ROLES:
            for signal in (4, 5, 7):
                key, purpose = route.approach(signal, who, {})
                self.assertIn(key, (A, B))
                self.assertTrue(purpose)
            self.assertIsNone(route.approach(3, who, {}))

    def test_weapons_and_herb_change_branch(self):
        for who, equipped, expected in ((2, "0x0243", A), (13, "0x0243", A),
                                        (5, "0x024C", B), (16, "0x024C", B), (6, "0x024F", A)):
            self.assertEqual(route.river(who, {})[0], B)
            self.assertEqual(route.river(who, dict(weapon_id_hint=equipped))[0], expected)
        herb = dict(item_candidates=[dict(id=route.HERB, count=1)], weapon_id_hint="0x024C")
        self.assertEqual(route.river(16, herb)[0], B)
        self.assertEqual(route.river(19, herb)[0], B)
        self.assertEqual(route.river(19, {})[0], A)

    def test_maintain_the_vote_direction_after_the_prompt(self):
        for vote, side, retreat in (("A", RIGHT, LEFT), ("B", LEFT, RIGHT)):
            s, c, m = self.scene(x=425 if vote == "A" else 138)
            s.update(prompt="choice", choice_marks={vote: 1})
            last, key = route.board(None, s, c, m)
            self.assertEqual(last, side)
            self.assertIsNone(key)
            self.assertEqual(route.vote(4, 4, s, 1, {"hp": 70})[0], 0)
            s["prompt"] = None
            self.assertEqual(route.board(last, s, c, m)[1][0], retreat | DOWN)
            m[36].update(world_y=230)
            self.assertEqual(route.board(last, s, c, m)[1][0], side | DOWN)

    def test_mirrored_markers_and_camera(self):
        for screen_x, flip, side in ((303, 0, RIGHT), (19, 1, LEFT)):
            s, c, m = self.scene(y=234)
            s.update(camera={"x": 70}, sprites=[[screen_x, 192, 80, 28, 7, flip, 0x5682B5]])
            self.assertEqual(route.board(None, s, c, m)[0], side)

    def test_wu_gangway_waits_for_pursuer_to_return_then_releases_combat(self):
        s, c, m = self.scene(7, 3, x=826, y=187)
        s.update(camera=dict(x=668, y=27), sprites=[(343, 188, 80, 28, 7, 0, 0x5682B5)])
        c[32], m[32] = dict(hp=1, role=60), dict(world_x=633, world_y=219, vertical_offset=0, mode=1)
        c[34], m[34] = dict(hp=4, role=59), dict(world_x=1702, world_y=198, vertical_offset=0, mode=2)
        mark, action = route.board(None, s, c, m)
        self.assertEqual(action[0], DOWN)
        soldier = dict(slot=5, center_x=77, lane_y=192, xywh=[45, 151, 64, 41], is_boss=False)
        s.update(sprites=[], enemies=[soldier])
        m[32].update(world_x=745, mode=2)
        m[36].update(world_x=1056, world_y=247)
        for role in (53, 59, 60, 63):
            c[32]["role"] = role
            self.assertEqual(route.board(mark, s, c, m), (mark, None))
        # Stale, dead and decorative actors cannot veto this exit.
        s["enemies"] = [dict(soldier, slot=7), dict(soldier, slot=None),
                        dict(soldier, xywh=[43, 180, 32, 12]), dict(soldier, is_boss=True)]
        self.assertEqual(route.board(mark, s, c, m)[1][0], RIGHT | DOWN)
        s["enemies"] = [soldier]
        m[32]["mode"] = 1
        self.assertEqual(route.board(mark, s, c, m)[1][0], RIGHT | DOWN)
        m[32]["mode"] = 2
        c[32]["hp"] = 0
        self.assertEqual(route.board(mark, s, c, m)[1][0], RIGHT | DOWN)
        c[32]["hp"] = 1
        s.update(section_signal=2, sprites=[(343, 188, 80, 28, 7, 0, 0x5682B5)])
        self.assertEqual(route.board(None, s, c, m)[1][0], RIGHT | DOWN)
        s["section_signal"] = 3
        s["phase_byte"] = 12
        self.assertEqual(route.board(None, s, c, m)[1][0], RIGHT | DOWN)

    def test_chains_ignore_distant_reinforcements_and_release_for_immediate_threats(self):
        s, c, m = self.scene(15, 3, x=746, y=173)
        s.update(camera=dict(x=625, y=27), sprites=[[271, 153, 96, 77, 19, 0, 0x70E9D7]])
        c[28], m[28] = {"hp": 1}, {"world_x": 1721}
        last, action = route.board(None, s, c, m)
        self.assertEqual(action[0], LEFT | DOWN)
        s["sprites"] = []
        m[36].update(world_x=655, world_y=208)
        self.assertEqual(route.board(last, s, c, m)[1][0], DOWN)
        m[36].update(world_y=244)
        self.assertEqual(route.board(last, s, c, m)[1][0], RIGHT | DOWN)
        m[28].update(world_x=850)
        self.assertEqual(route.board(last, s, c, m), (None, None))
        m[28].update(world_x=1721)
        m[36].update(world_x=1001)
        self.assertEqual(route.board(last, s, c, m), (None, None))

    def test_oscillation_on_the_last_step_releases_horizontal_on_either_route(self):
        for side, border, y in ((RIGHT, 373, 222), (LEFT, 160, 217)):
            for who in reactions.PLAYER_ROLES:
                s, c, m = self.scene(x=border, y=y)
                c[36].update(role=who, form=who)
                last = side
                for dx in [-2, 4]*6:
                    m[36].update(world_x=border+dx)
                    last, act = route.board(last, s, c, m)
                    self.assertNotEqual(act[0], DOWN)
                for dy in (0, 1, 2):
                    m[36].update(world_y=y+dy)
                    last, act = route.board(last, s, c, m)
                    self.assertEqual(act[0], DOWN)
                m[36].update(world_y=y+3)
                self.assertEqual(route.board(last, s, c, m), (side, (side | DOWN, "沿左下箭头上吴船"
                                                                    if side == LEFT else "沿右下箭头追曹军")))

    def test_hold_and_cabin_use_different_doors(self):
        for phase, section, x, camera, wait, key in (
                (18, 3, 481, 65, 3, LEFT | UP), (18, 4, 327, 11, 5, LEFT | UP),
                (5, 3, 1261, 970, 9, RIGHT | UP), (5, 4, 1504, 1089, 4, RIGHT | UP),
                (18, 5, 126, 0, 5, LEFT | UP), (5, 5, 1211, 974, 9, RIGHT | UP),
                (9, 3, 876, 634, 49, LEFT | DOWN)):
            with self.subTest(phase=phase, section=section):
                s, c, m = self.scene(phase, section, x, 208)
                s.update(players={1: {}}, camera=dict(x=camera, y=16), timer_hint=wait)
                self.assertEqual(route.board(None, s, c, m)[1][0], key)
                s["players"][2] = {}
                self.assertIsNone(route.board(None, s, c, m)[1])
                del s["players"][2]
                c[29] = dict(hp=55, role=59)
                self.assertIsNone(route.board(None, s, c, m)[1])
                del c[29]
                if phase == 5:
                    s["wu_ship"] = dict(area="cabin", hit=[3, 5])
                    self.assertIsNone(route.board(None, s, c, m)[1])
                if phase == 18:
                    s["timer_hint"] = 11
                    self.assertIsNone(route.board(None, s, c, m)[1])

    def test_wu_return_deck_ignores_only_stationary_invisible_reinforcements(self):
        s, c, m = self.scene(9, 3, 996, 204)
        s.update(players={1: {}}, camera=dict(x=581, y=16))
        for i, (x, y) in enumerate(((938, 202), (925, 181), (922, 228), (899, 183), (896, 228)), 28):
            c[i] = dict(role=59, hp=55)
            m[i] = dict(world_x=x, world_y=y, mode=2)
        self.assertEqual(route.board(None, s, c, m)[1][0], LEFT | DOWN)
        s["enemies"] = [dict(slot=1)]
        self.assertIsNone(route.board(None, s, c, m)[1])
        s["enemies"] = []
        m[29]["world_x"] -= 1
        self.assertIsNone(route.board(None, s, c, m)[1])

    def test_turn_back_only_at_the_wu_flagship_arrow(self):
        s, c, m = self.scene(10, 3, x=960, y=204)
        s.update(camera=dict(x=545, y=27), sprites=[[25, 165, 80, 28, 7, 1, 0x5682B5]])
        last, action = route.board(None, s, c, m)
        self.assertEqual(action[0], LEFT | DOWN)
        s.update(sprites=[])
        self.assertEqual(route.board(last, s, c, m)[1][0], LEFT | DOWN)
        s.update(boss=dict(name="甘宁"))
        self.assertEqual(route.board(last, s, c, m), (None, None))

    def test_left_deck_uses_its_own_camera_range_for_the_same_hand(self):
        s, c, m = self.scene(9, 4, x=996, y=204)
        s.update(camera=dict(x=580, y=22), sprites=[[25, 165, 80, 28, 7, 1, 0x5682B5]])
        last, result = route.board(None, s, c, m)
        self.assertEqual(result[0], LEFT | DOWN)
        s["sprites"] = []
        self.assertIsNone(route.board(None, s, c, m)[1])
        self.assertEqual(route.board(last, s, c, m)[1][0], LEFT | DOWN)
        c[28] = dict(hp=75, role=63)
        m[28] = dict(world_x=777, world_y=211)
        self.assertIsNone(route.board(last, s, c, m)[1])

    def test_bobbing_left_hand_is_anchored_to_the_screen(self):
        s, c, m = self.scene(10, 3, x=954, y=202)
        s.update(camera=dict(x=538, y=16), sprites=[[25, 165, 80, 28, 7, 1, 0x5682B5]])
        self.assertEqual(route.board(None, s, c, m)[1][0], LEFT | DOWN)
        s["sprites"][0][5] = 0
        self.assertEqual(route.board(None, s, c, m), (None, None))
        s["sprites"][0][5] = 1
        s["camera"].update(x=112)
        self.assertEqual(route.board(None, s, c, m), (None, None))

    def test_rail_on_later_decks_and_matching_world_marker(self):
        for phase, section in ((2, 1), (11, 1), (11, 2), (4, 2), (12, 2), (7, 3)):
            s, c, m = self.scene(phase, section, x=1171, y=164)
            s["camera"].update(x=779, y=27)
            marker = [232, 188, 80, 28, 7, 0, 0x5682B5]
            s["sprites"] = [[233, *marker[1:]]]
            self.assertEqual(route.board(RIGHT, s, c, m), (None, None))
            s["sprites"] = [marker]
            last, result = route.board(None, s, c, m)
            self.assertEqual(result[0], LEFT | DOWN)
            s["sprites"] = []
            m[36].update(world_x=998)
            self.assertEqual(route.board(last, s, c, m)[1][0], DOWN)
            m[36].update(world_y=232)
            self.assertEqual(route.board(last, s, c, m)[1][0], RIGHT | DOWN)
            m[36].update(vertical_offset=-4)
            self.assertEqual(route.board(last, s, c, m)[1][0], 0)
            s["section_signal"] += 1
            self.assertEqual(route.board(last, s, c, m), (None, None))
            s.update(section_signal=section, transition="scoreboard")
            self.assertEqual(route.board(last, s, c, m), (None, None))


if __name__ == "__main__":
    unittest.main()
