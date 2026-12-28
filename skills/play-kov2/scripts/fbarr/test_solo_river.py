"""China 204 N. The yellow direction indicator may be off for a frame."""
import unittest

if __package__:
    from . import solo_river as route
    from .solo_counsel import Counsel
    from .pgm import LEFT, RIGHT, DOWN, UP, A
else:
    import solo_river as route
    from solo_counsel import Counsel
    from pgm import LEFT, RIGHT, DOWN, UP, A


def bridge():
    s = dict(chapter=6, phase_byte=0, section_signal=2, timer_hint=5, players={1: {}},
             camera={"x": 1535, "y": 31}, sprites=[
                 (58, 169, 256, 64, 22, 0, 0x7A7835),
                 (313, 169, 256, 64, 22, 0, 0x7A7C39)])
    c = {36: dict(hp=118, role=2, form=2), 31: dict(role=58, hp=55)}
    m = {36: dict(mode=2, world_x=1823, world_y=216, vertical_offset=0),
         31: dict(mode=2, world_x=1514, world_y=168)}
    return s, c, m


def bank():
    s, c, m = bridge()
    s.update(phase_byte=8, section_signal=8, timer_hint=7, camera=dict(x=700, y=27),
             sprites=[(79, 137, 48, 74, 0, 1, 0x2)])
    s["players"][1].update(position_valid=True, sprite_index=0)
    c[36].update(role=17, form=17, hp=112)
    m[36].update(world_x=807, world_y=236)
    c[30] = dict(role=67, hp=40)
    m[30] = dict(mode=2, world_x=692, world_y=247, vertical_offset=0)
    # A live but remote slot from another segment must not hide this bear.
    c[31].update(role=48, hp=21)
    m[31].update(world_x=1641, world_y=195)
    return s, c, m


def lower_left_pair():
    p = dict(character_id=4, weapon_id_hint="0x024A", lives_with_current=2,
             position_valid=True, panel_closed=True)
    s = dict(chapter=6, chapter_signal=6, phase_byte=8, section_signal=7, timer_hint=20,
             players={1: p}, camera=dict(x=829, y=18), hit_lanes=[], enemies=[],
             edge_attacks=[dict(sprite_index=0, shape=0x52CDF1, slot=2),
                           dict(sprite_index=1, shape=0x52D68B, slot=3)],
             sprites=[(402, 132, 144, 57, 13, 1, 0x52CDF1),
                      (-111, 140, 160, 56, 14, 0, 0x52D68B)])
    c, m = {}, {}
    for i, role, hp, x, y in ((29, 67, 80, 1306, 203), (30, 67, 140, 790, 210),
                             (32, 48, 10, 767, 220), (36, 4, 58, 1243, 189)):
        c[i] = dict(role=role, form=role, hp=hp)
        m[i] = dict(world_x=x, world_y=y, mode=8 if i == 32 else 2,
                    vertical_offset=0, attack_group=0)
    return s, c, m


def lower_corner():
    s, c, m = lower_left_pair()
    s.update(section_signal=5, camera=dict(x=829, y=16),
             edge_attacks=[dict(sprite_index=0, shape=0x52CFF6, slot=2)],
             sprites=[(376, 144, 176, 58, 13, 1, 0x52CFF6),
                      (-60, 171, 144, 58, 14, 0, 0x52D278)])
    s["players"][1].update(character_id=16, weapon_id_hint="0x0253")
    del c[32], m[32]
    c[36].update(role=19, form=19, hp=112)
    c[29].update(hp=36)
    for i, x, y in ((36, 1244, 203), (29, 1303, 214), (30, 834, 241)):
        m[i].update(world_x=x, world_y=y)
    return s, c, m


class LowerCorner(unittest.TestCase):
    def test_move_horizontally_until_camera_finds_the_lower_foot(self):
        s, c, m = lower_corner()
        q = route.SplitBears()
        self.assertEqual(q.decide(1, s, c, m)[0], LEFT)
        s["camera"]["x"] = 757
        m[36]["world_x"] = 917
        self.assertEqual(q.decide(2, s, c, m)[0], LEFT)
        s["enemies"] = [{"slot": 3}]
        self.assertIsNone(q.decide(3, s, c, m))

    def test_require_both_walk_shapes_and_no_third_opponent(self):
        for case in ("extra", "attack", "hit", "body", "high", "left", "right", "missing",
                     "slot", "timer", "scroll", "panel", "closer", "early", "hp", "stale"):
            with self.subTest(case=case):
                s, c, m = lower_corner()
                if case == "extra":
                    c[31] = dict(role=58, hp=55, form=58)
                    m[31] = dict(world_x=890, world_y=198, mode=2)
                elif case == "attack":
                    m[29]["attack_group"] = 3
                elif case == "hit":
                    s["hit_lanes"] = [1]
                elif case == "body":
                    c[30]["form"] = 48
                elif case == "high":
                    m[30]["world_y"] = 239
                elif case == "left":
                    s["sprites"][1] = (-99, 171, 144, 58, 14, 0, 0x52D278)
                elif case == "right":
                    s["sprites"][0] = (376, 144, 176, 58, 12, 1, 0x52CFF6)
                elif case == "missing":
                    s["edge_attacks"] = []
                elif case == "slot":
                    s["edge_attacks"][0]["slot"] = 3
                elif case == "timer":
                    s["timer_hint"] = 21
                elif case == "scroll":
                    s["camera"]["x"] = 828
                elif case == "panel":
                    s["players"][1]["panel_closed"] = False
                elif case == "closer":
                    m[36]["world_x"] = 1210
                elif case == "early":
                    s["section_signal"] = 4
                elif case == "hp":
                    c[29]["hp"] = 140
                else:
                    s["edge_attacks"][0]["sprite_index"] = 41
                self.assertIsNone(route.SplitBears().decide(1, s, c, m))

    def test_left_motion_cancels_when_either_bear_starts_attacking(self):
        s, c, m = lower_corner()
        q = route.SplitBears()
        self.assertEqual(q.decide(1, s, c, m)[0], LEFT)
        m[29]["mode"] = 3
        self.assertIsNone(q.decide(2, s, c, m))


class ReachWoundedBear(unittest.TestCase):
    def view(self):
        s, c, m = lower_left_pair()
        del c[32], m[32]
        s["camera"]["y"] = 24
        s["players"][1].update(character_id=9, weapon_id_hint="0x023E")
        s["sprites"] = [(413, 100, 144, 57, 13, 1, 0x52CDF1),
                        (-108, 133, 144, 57, 14, 0, 0x52CDF1)]
        s["edge_attacks"][1]["shape"] = 0x52CDF1
        c[36].update(role=11, form=11, hp=120)
        c[29].update(hp=69)
        m[29].update(world_x=1317, world_y=177)
        m[36].update(world_x=1237)
        return s, c, m

    def test_reach_from_the_gap_with_the_long_blade(self):
        for walk in (1, 9, 14):
            s, c, m = self.view()
            q = route.SplitBears()
            for frame in range(walk):
                self.assertEqual(q.decide(frame, s, c, m)[0], RIGHT | UP)
            m[36].update(world_x=1243, world_y=187)
            self.assertEqual(q.decide(walk, s, c, m)[0], 0)
            for frame in range(walk+1, walk+9):
                self.assertEqual(q.decide(frame, s, c, m)[0],
                                 DOWN if frame < walk+5 else UP | A)
            m[36]["mode"] = 6
            self.assertIsNone(q.decide(walk+9, s, c, m))

    def test_dont_follow_a_moved_bear_or_use_another_blade(self):
        for reason in ("weapon", "lost", "lane", "hp", "moved", "danger", "extra",
                       "feet", "above", "far", "enemy", "hurt", "panel", "interrupted",
                       "wrong_role", "timing"):
            with self.subTest(reason=reason):
                s, c, m = self.view()
                q = route.SplitBears()
                self.assertEqual(q.decide(0, s, c, m)[0], RIGHT | UP)
                m[36]["world_y"] = 187
                if reason == "weapon":
                    s["players"][1]["weapon_id_hint"] = "0x023D"
                elif reason == "lost":
                    s["edge_attacks"].pop()
                elif reason == "lane":
                    s["hit_lanes"] = [{}]
                elif reason == "hp":
                    c[29]["hp"] -= 1
                elif reason == "moved":
                    m[29]["world_x"] += 1
                elif reason == "danger":
                    m[30]["attack_group"] = 1
                elif reason == "extra":
                    c[32] = dict(c[30])
                    m[32] = dict(m[30])
                elif reason == "feet":
                    m[36]["vertical_offset"] = -1
                elif reason == "above":
                    m[36]["world_y"] = 206
                elif reason == "far":
                    m[36]["world_x"] = 1225
                elif reason == "enemy":
                    s["enemies"] = [{}]
                elif reason == "hurt":
                    c[36]["hp"] -= 1
                elif reason == "panel":
                    s["players"][1]["open_panel"] = True
                elif reason == "wrong_role":
                    c[36].update(role=4, form=4)
                elif reason == "timing":
                    s["timer_hint"] = 21
                self.assertIsNone(q.decide(4 if reason == "interrupted" else 1, s, c, m))


class LowerLeftPair(unittest.TestCase):
    def start(self, s, c, m):
        q = route.SplitBears()
        self.assertIsNone(q.decide(0, s, c, m))
        self.assertIsNone(q.decide(1, s, c, m))
        self.assertEqual(q.decide(2, s, c, m)[0], LEFT | UP)
        return q

    def test_two_still_edge_bodies_can_be_recovered_with_an_unrendered_soldier(self):
        for hero, role in ((4, 4), (17, 20)):
            s, c, m = lower_left_pair()
            s["players"][1].update(character_id=hero)
            c[36].update(role=role, form=role)
            q = self.start(s, c, m)
            m[36].update(world_x=964, world_y=168)
            s["camera"].update(x=802)
            self.assertEqual(q.decide(3, s, c, m)[0], LEFT | UP)
            self.assertIsNone(q.decide(100, s, c, m))

    def test_interrupt_both_on_motion_and_on_attack_without_waiting(self):
        for case in ("bear", "soldier", "attack", "fall", "hit", "visible", "sprite", "menu",
                     "exposed", "wrong_slot", "arrow", "unknown", "changed_hp", "moved_slot", "no_role"):
            with self.subTest(case=case):
                s, c, m = lower_left_pair()
                q = self.start(s, c, m)
                if case == "bear":
                    m[30]["world_x"] += 1
                elif case == "soldier":
                    m[32]["world_y"] -= 1
                elif case == "attack":
                    m[29]["attack_group"] = 1
                elif case == "fall":
                    m[29]["vertical_offset"] = -1
                elif case == "hit":
                    s["hit_lanes"] = [dict(world_y=189)]
                elif case == "visible":
                    s["enemies"] = [dict(slot=3)]
                elif case == "sprite":
                    s["sprites"][1] = (-111, 140, 160, 56, 13, 0, 0x52D68B)
                elif case == "menu":
                    s["players"][1]["panel_closed"] = False
                elif case == "exposed":
                    s["sprites"].append((-9, 100, 80, 90, 16, 0, 1))
                elif case == "wrong_slot":
                    s["edge_attacks"][1]["slot"] = 4
                elif case == "arrow":
                    s["sprites"].append((340, 22, 80, 28, 7, 0, 0x5682B5))
                elif case == "unknown":
                    c[32].update(role=49, form=49)
                elif case == "no_role":
                    c[32].pop("role")
                    c[32].pop("form")
                elif case == "changed_hp":
                    c[32]["hp"] = 9
                else:
                    m[30]["mode"] = 3
                self.assertIsNone(q.decide(3, s, c, m))


def left_and_lower_bears():
    p = dict(character_id=17, weapon_id_hint="0x0254", position_valid=True,
             lives_with_current=1, panel_closed=True, center_x=414, lane_y=158)
    s = dict(chapter=6, chapter_signal=6, phase_byte=8, section_signal=8, players={1: p},
             timer_hint=20, camera=dict(x=829, y=18), enemies=[], hit_lanes=[],
             edge_attacks=[dict(slot=3, sprite_index=0, shape=0x52CDF1)],
             sprites=[(-108, 139, 144, 57, 14, 0, 0x52CDF1), (265, 176, 160, 56, 13, 0, 0x52D68B)])
    c = {36: dict(role=20, form=20, hp=103)}
    m = {36: dict(world_x=1245, world_y=176, vertical_offset=0, mode=2)}
    for i, role, hp, x, y in ((29, 67, 140, 1166, 246), (30, 67, 140, 790, 210),
                              (32, 48, 75, 1577, 195), (33, 48, 75, 1065, 205)):
        c[i] = dict(role=role, form=role, hp=hp)
        m[i] = dict(world_x=x, world_y=y, vertical_offset=0, mode=2)
    return s, c, m


class ClippedLeftPair(unittest.TestCase):
    def scene(self, section=9):
        p = dict(character_id=13, weapon_id_hint="0x024A", panel_closed=True,
                 lives_with_current=1, position_valid=True, center_x=400, lane_y=190)
        s = dict(chapter=6, chapter_signal=6, phase_byte=8, section_signal=section,
                 timer_hint=9, camera=dict(x=829, y=20), players={1: p}, hit_lanes=[],
                 enemies=[dict(sprite_index=1, slot=3, shape=0x52CFF6, center_x=4, lane_y=206)],
                 edge_attacks=[dict(sprite_index=0, slot=2, shape=0x52D278)],
                 sprites=[(383, 125, 144, 58, 13, 1, 0x52D278),
                          (-84, 152, 176, 58, 14, 0, 0x52CFF6)])
        c, m = {}, {}
        for slot, role, hp, x, y in ((36, 15, 99, 1222, 210), (29, 67, 111, 1291, 199),
                                      (30, 67, 140, 823, 226)):
            c[slot] = dict(role=role, form=role, hp=hp)
            m[slot] = dict(mode=2, world_x=x, world_y=y, attack_group=0, vertical_offset=0)
        return s, c, m

    def test_level_return_across_the_visible_sprite_blink(self):
        for section, timer in ((8, 20), (9, 9)):
            s, c, m = self.scene(section)
            s["timer_hint"] = timer
            q = route.SplitBears()
            self.assertEqual(q.decide(0, s, c, m)[0], LEFT)
            s["edge_attacks"].append(s["enemies"].pop())
            m[36].update(world_x=1120)
            self.assertEqual(q.decide(1, s, c, m)[0], LEFT)
            s["enemies"].append(s["edge_attacks"].pop())
            self.assertEqual(q.decide(2, s, c, m)[0], LEFT)
            s["camera"].update(x=823)
            self.assertIsNone(q.decide(3, s, c, m))

    def test_stale_slot_requires_the_existing_room_evidence(self):
        s, c, m = self.scene()
        c[33] = dict(role=48, form=48, hp=64)
        m[33] = dict(mode=2, world_x=1636, world_y=210, attack_group=0, vertical_offset=0)
        q = route.SplitBears()
        self.assertIsNone(q.decide(0, s, c, m))
        counsel = Counsel("R")
        counsel.room_slots = {33: ((6, 2), (48, 64, 1636, 210, 2, 0, 0), False)}
        self.assertEqual(q.decide(1, s, counsel.bank_actors(s, c, m), m)[0], LEFT)
        m[33]["world_x"] -= 1
        self.assertIsNone(q.decide(2, s, counsel.bank_actors(s, c, m), m))

    def test_visible_foot_motion_and_danger_cancel_immediately(self):
        for case in ("motion", "attack", "fall", "different_hp", "form", "missing", "bad_mark",
                     "label", "render", "palette", "edge", "live", "pause", "lane", "arrow",
                     "open", "boss", "exit", "hidden", "room", "time", "far", "interrupted"):
            with self.subTest(case=case):
                s, c, m = self.scene()
                q = route.SplitBears()
                self.assertEqual(q.decide(0, s, c, m)[0], LEFT)
                m[36]["world_x"] = 1120
                if case == "motion":
                    m[30]["world_x"] += 1
                elif case == "attack":
                    m[29]["attack_group"] = 1
                elif case == "fall":
                    m[30]["vertical_offset"] = -1
                elif case == "different_hp":
                    c[29]["hp"] -= 1
                elif case == "form":
                    c[30]["form"] = 48
                elif case == "missing":
                    c[30].pop("form")
                    c[30].pop("role")
                elif case == "bad_mark":
                    s["enemies"][0]["sprite_index"] = 9
                elif case == "label":
                    s["enemies"][0]["slot"] = 2
                elif case == "render":
                    s["sprites"][1] = (-84, 108, 176, 58, 14, 0, 0x52CFF6)
                elif case == "palette":
                    s["sprites"][0] = (383, 125, 144, 58, 12, 1, 0x52D278)
                elif case == "edge":
                    s["edge_attacks"].clear()
                elif case == "live":
                    m[30]["mode"] = 3
                elif case == "pause":
                    s["pause_combat"] = True
                elif case == "lane":
                    s["hit_lanes"] = [dict(world_y=210)]
                elif case == "arrow":
                    s["sprites"].append((340, 22, 80, 28, 7, 0, 0x5682B5))
                elif case == "open":
                    s["players"][1]["panel_closed"] = False
                elif case == "boss":
                    s["boss"] = dict(slot=2)
                elif case == "exit":
                    s["exit_hint"] = True
                elif case == "hidden":
                    s["players"][1]["position_valid"] = False
                elif case == "room":
                    s["section_signal"] = 7
                elif case == "time":
                    s["timer_hint"] = 21
                elif case == "far":
                    m[29]["world_x"] = 1325
                self.assertIsNone(q.decide(2 if case == "interrupted" else 1, s, c, m))


class LowerEdge(unittest.TestCase):
    def test_lower_foot_returns_to_view(self):
        s, c, m = left_and_lower_bears()
        self.assertEqual(route.walk(175548, s, c, m)[0], DOWN)
        m[36]['world_y'] = 221
        s['camera']['y'] = 21
        s['sprites'] = [(-111, 137, 160, 56, 14, 0, 0x52D68B), (259, 171, 176, 58, 13, 0, 0x52CFF6)]
        s['edge_attacks'][0]['shape'] = 0x52D68B
        self.assertEqual(route.walk(175579, s, c, m)[0], DOWN)
        s['camera']['y'] = 23
        self.assertIsNone(route.walk(175580, s, c, m))
        s['enemies'] = [dict(slot=2)]
        self.assertIsNone(route.walk(175580, s, c, m))

    def test_approach_stops_for_another_scene_or_signal(self):
        s, c, m = left_and_lower_bears()
        for change in (dict(timer_hint=21), dict(timer_hint=None), dict(timer_hint=0),
                       dict(section_signal=9), dict(enemies=[dict(slot=4)]),
                       dict(exit_hint=True), dict(transition=True), dict(prompt='dialogue'),
                       dict(hit_lanes=[dict(slot=3)]), dict(pause_combat=True),
                       dict(position_suspended=True), dict(boss=True), dict(second_boss=True),
                       dict(players={1: s['players'][1], 2:{}})):
            with self.subTest(change=change):
                self.assertIsNone(route.walk(175548, dict(s, **change), c, m))
        s['sprites'].append((151, 152, 80, 28, 7, 0, 0x5682B5))
        self.assertIsNone(route.walk(175548, s, c, m))

    def test_require_same_left_marker_and_both_matching_feet(self):
        s, c, m = left_and_lower_bears()
        for change in (dict(slot=2), dict(sprite_index=1), dict(sprite_index=-1),
                       dict(sprite_index=None), dict(shape=0x52D68B)):
            with self.subTest(change=change):
                mark = dict(s['edge_attacks'][0], **change)
                self.assertIsNone(route.walk(175548, dict(s, edge_attacks=[mark]), c, m))
        for marks in ([], s['edge_attacks'] * 2):
            self.assertIsNone(route.walk(175548, dict(s, edge_attacks=marks), c, m))
        for i in (0, 1):
            for field, value in ((0, 100), (1, 34), (4, 17), (6, 0x5682B5)):
                draw = s['sprites'].copy()
                changed = list(draw[i])
                changed[field] = value
                draw[i] = tuple(changed)
                self.assertIsNone(route.walk(175548, dict(s, sprites=draw), c, m))
        self.assertIsNone(route.walk(175548, dict(s, sprites=s['sprites'][: 1]), c, m))

    def test_only_a_grounded_close_pair_and_this_weapon(self):
        for field, value in (('character_id', 1), ('weapon_id_hint', '0x0255'), ('position_valid', False),
                            ('lives_with_current', 0), ('panel_closed', False), ('open_panel', 'items'),
                            ('pose_hint', 'hit'), ('form_hint', 9)):
            s, c, m = left_and_lower_bears()
            s['players'][1][field] = value
            self.assertIsNone(route.walk(175548, s, c, m))
        for i in (29, 30, 36):
            for name, value in (('hp', 0), ('role', 17), ('form', 17)):
                s, c, m = left_and_lower_bears()
                c[i][name] = value
                self.assertIsNone(route.walk(175548, s, c, m))
            for name, value in (('mode', 7), ('vertical_offset', -4), ('world_x', None), ('world_y', None)):
                s, c, m = left_and_lower_bears()
                m[i][name] = value
                self.assertIsNone(route.walk(175548, s, c, m))
        for i, x in ((36, 1175), (36, 1260), (29, 1110), (29, 1299), (30, 724)):
            s, c, m = left_and_lower_bears()
            m[i]['world_x'] = x
            self.assertIsNone(route.walk(175548, s, c, m))

    def test_no_bypass_for_visible_soldiers_or_other_foes(self):
        s, c, m = left_and_lower_bears()
        s['sprites'].append((201, 130, 64, 57, 17, 0, 0x5E0000))
        self.assertIsNone(route.walk(175548, s, c, m))
        s, c, m = left_and_lower_bears()
        c[33].update(role=9, form=9)
        self.assertIsNone(route.walk(175548, s, c, m))
        s, c, m = left_and_lower_bears()
        m[33]['mode'] = 3
        self.assertIsNone(route.walk(175548, s, c, m))
        s, c, m = left_and_lower_bears()
        del c[32], c[33]
        self.assertEqual(route.walk(175548, s, c, m)[0], DOWN)

    def test_left_right_case_stays_with_the_previous_rule(self):
        s, c, m = left_and_lower_bears()
        del c[32], c[33]
        m[29].update(world_x=1335, world_y=209)
        s['edge_attacks'].append(dict(slot=2))
        self.assertEqual(route.walk(175548, s, c, m)[0], LEFT)


class River(unittest.TestCase):
    def test_rush_only_with_an_edge_mark_and_a_defeated_boss(self):
        for role in (2, 9, 20):
            s, c, m = bridge()
            s.update(chapter_signal=6, section_signal=3, timer_hint=1,
                     sprites=s["sprites"][:1], edge_attacks=[dict(slot=4)])
            s["players"][1].update(lives_with_current=2)
            c[36].update(role=role, form=role)
            m[36].update(world_x=1426, world_y=227)
            rush = route.BridgeRush()
            self.assertEqual(rush.decide(1, s, c, m)[0], RIGHT)
            s.update(edge_attacks=[], timer_hint=0)
            self.assertEqual(rush.decide(2, s, c, m)[0], RIGHT)
            c[36]["hp"] -= 1
            self.assertIsNone(rush.decide(3, s, c, m))
            self.assertIsNone(rush.decide(4, s, c, m))
            s.update(edge_attacks=[dict(slot=4)])
            for what in (dict(timer_hint=2), dict(timer_hint=False), dict(section_signal=2),
                         dict(boss={"name": "孟优"}), dict(second_boss={"name": "孟获"}),
                         dict(transition=True), dict(edge_attacks=[dict(slot=3)])):
                self.assertIsNone(route.BridgeRush().decide(9, dict(s, **what), c, m))
            for enemy in (41, 42, 45, 67):
                c[31]["role"] = enemy
                self.assertIsNone(route.BridgeRush().decide(9, s, c, m))

    def test_last_left_bear_survives_the_other_bears_defeated_sprite(self):
        s, c, m = bank()
        s.update(chapter_signal=6, section_signal=6, timer_hint=14, camera={"x": 829, "y": 18},
                 edge_attacks=[dict(slot=3, sprite_index=1, shape=0x52D8BF)], enemies=[])
        s["players"][1].update(lives_with_current=2)
        s["sprites"].append((-120, 160, 144, 56, 14, 0, 0x52D8BF))
        c[36].update(role=2, form=2, hp=73)
        m[36].update(world_x=1245, world_y=197)
        del c[31]
        c[29] = dict(role=67, form=67, hp=0)
        c[30].update(form=67, hp=140)
        m[30].update(world_x=774, world_y=234, vertical_offset=0)
        for changes in (dict(edge_attacks=[]), dict(enemies=[dict(slot=3)]),
                        dict(enemies=[dict(slot=1)]), dict(exit_hint=True), dict(timer_hint=0)):
            self.assertIsNone(route.SplitBears().decide(1, dict(s, **changes), c, m))
        c[30]["hp"] = 36
        m[36]["world_y"] = m[30]["world_y"]
        self.assertIsNone(route.SplitBears().decide(1, s, c, m))
        c[30]["hp"] = 140
        m[36]["world_y"] = 197
        state = route.SplitBears()
        self.assertEqual(state.decide(1, s, c, m)[0], LEFT)
        s["enemies"] = [{"slot": 2}]
        m[36]["world_x"] = 1175
        self.assertEqual(state.decide(2, s, c, m)[0], LEFT)
        s["enemies"] = [{"slot": 3}]
        self.assertIsNone(state.decide(3, s, c, m))

    def test_wounded_bear_in_another_lane_at_the_left_edge(self):
        s, c, m = bank()
        s.update(chapter_signal=6, section_signal=6, timer_hint=14, camera={"x": 829, "y": 18},
                 edge_attacks=[dict(slot=3, sprite_index=1, shape=0x52D8BF)], enemies=[])
        s["players"][1].update(lives_with_current=2)
        s["sprites"].append((-115, 153, 144, 56, 14, 0, 0x52D8BF))
        c[36].update(role=2, form=2, hp=120)
        m[36].update(world_x=1245, world_y=176)
        del c[31]
        c[30].update(form=67, hp=10)
        m[30].update(world_x=779, world_y=228, vertical_offset=0)
        for changes in (dict(edge_attacks=[]), dict(exit_hint=True), dict(timer_hint=0),
                        dict(enemies=[dict(slot=3)]), dict(edge_attacks=[
                            dict(slot=2, sprite_index=1, shape=0x52D8BF)])):
            self.assertIsNone(route.SplitBears().decide(1, dict(s, **changes), c, m))
        state = route.SplitBears()
        self.assertEqual(state.decide(1, s, c, m)[0], LEFT)
        c[30]["hp"] = 0
        self.assertIsNone(state.decide(2, s, c, m))
        c[30]["hp"] = 10
        m[30]["world_y"] = 188
        self.assertIsNone(state.decide(3, s, c, m))

    def test_fire_bow_takes_the_last_clipped_bear_back_in_late_section(self):
        s, c, m = bank()
        s.update(chapter_signal=6, section_signal=11, timer_hint=7, camera={"x": 829, "y": 23},
                 edge_attacks=[dict(slot=3, sprite_index=1, shape=0x52CBF5)], enemies=[])
        p = s["players"][1]
        p.update(character_id=12, weapon_id_hint="0x0246", lives_with_current=1)
        s["sprites"].append((-73, 151, 144, 56, 14, 0, 0x52CBF5))
        c[36].update(role=14, form=14, hp=99)
        m[36].update(world_x=1231, world_y=209)
        del c[31]
        c[30].update(form=67, hp=125)
        m[30].update(world_x=821, world_y=226)
        for target, key, invalid in (
                (p, "weapon_id_hint", "0x0244"), (p, "character_id", 3), (s, "hit_lanes", [1]),
                (s, "enemies", [dict(slot=3)]), (s, "edge_attacks", []), (s, "timer_hint", 22),
                (s, "section_signal", 12), (s, "second_boss", dict(name="曹操")),
                (c, 29, dict(role=45, hp=2)), (s, "players", {1: p, 2: dict(p)}),
                (c[30], "hp", 0), (c[30], "form", 44), (m[30], "world_x", 829),
                (m[30], "world_y", 221), (m[36], "world_x", 1200)):
            with self.subTest(key=key):
                saved = dict(target)
                target[key] = invalid
                self.assertIsNone(route.SplitBears().decide(1, s, c, m))
                target.clear()
                target.update(saved)
        state = route.SplitBears()
        self.assertEqual(state.decide(1, s, c, m)[0], LEFT)
        m[36]["world_x"] = 1210
        self.assertEqual(state.decide(2, s, c, m)[0], LEFT)
        # The walking animation switches to a visible slot when only
        # the centre of the shoulders has passed x=0. The feet are outside.
        s.update(enemies=[dict(slot=3, palette=14, shape=0x52D278)], edge_attacks=[])
        self.assertIsNone(route.SplitBears().decide(3, s, c, m))
        self.assertEqual(state.decide(3, s, c, m)[0], LEFT)
        m[30]["world_x"] = 829
        s["enemies"] = []
        self.assertIsNone(state.decide(4, s, c, m))

    def test_chifeng_swordsman_can_bring_back_the_clipped_last_bear(self):
        s, c, m = bank()
        s.update(chapter_signal=6, section_signal=6, timer_hint=8, camera={"x": 829, "y": 18},
                 edge_attacks=[dict(slot=3, sprite_index=1, shape=0x52D486)], enemies=[])
        s["players"][1].update(character_id=5, weapon_id_hint="0x0262", lives_with_current=2)
        s["sprites"].append((-85, 151, 144, 57, 14, 0, 0x52D486))
        c[36].update(role=5, form=5, hp=104)
        m[36].update(world_x=1245, world_y=191)
        del c[31]
        c[30].update(form=67, hp=140)
        m[30].update(world_x=807, world_y=226)
        for changes in (dict(edge_attacks=[]), dict(enemies=[dict(slot=3)]),
                        dict(edge_attacks=[dict(slot=2, sprite_index=1, shape=0x52D486)]),
                        dict(hit_lanes=[{}]), dict(section_signal=7), dict(exit_hint=True)):
            self.assertIsNone(route.SplitBears().decide(1, dict(s, **changes), c, m))
        for change in (dict(character_id=14), dict(weapon_id_hint="0x024D")):
            other = dict(s, players={1: dict(s["players"][1], **change)})
            self.assertIsNone(route.SplitBears().decide(1, other, c, m))
        m[30]["world_x"] = 829
        self.assertIsNone(route.SplitBears().decide(1, s, c, m))
        m[30]["world_x"] = 807
        state = route.SplitBears()
        self.assertEqual(state.decide(1, s, c, m)[0], LEFT)
        m[36]["world_x"], s["camera"]["x"] = 970, 808
        s["enemies"] = [dict(slot=3)]
        self.assertIsNone(state.decide(2, s, c, m))

    def test_two_edge_bears_at_the_last_scroll_stop_need_a_level_return(self):
        s, c, m = bank()
        s.update(chapter_signal=6, section_signal=6, timer_hint=20, camera={"x": 829, "y": 22},
                 edge_attacks=[dict(slot=2), dict(slot=3)], enemies=[])
        s["players"][1].update(lives_with_current=2)
        c[36].update(role=2, form=2, hp=73)
        m[36].update(world_x=1244, world_y=170)
        del c[31]
        for i, hp, x, y in [(29, 55, 1309, 190), (30, 140, 774, 234)]:
            c[i] = dict(role=67, form=67, hp=hp)
            m[i] = dict(world_x=x, world_y=y, mode=2, vertical_offset=0)
        for changes in (dict(timer_hint=21), dict(enemies=[dict(slot=3)]), dict(exit_hint=True),
                        dict(camera={"x": 748, "y": 22}), dict(edge_attacks=[dict(slot=2)]),
                        dict(sprites=[(345, 135, 80, 28, 7, 0, 0x5682B5)])):
            self.assertIsNone(route.SplitBears().decide(1, dict(s, **changes), c, m))
        m[36]["world_y"] = 197
        self.assertIsNone(route.SplitBears().decide(1, s, c, m))
        m[36]["world_y"] = 170
        state = route.SplitBears()
        self.assertEqual(state.decide(0, s, c, m)[0], LEFT)
        m[36]["world_x"] = 1110
        for i in range(1, 120):
            self.assertEqual(state.decide(i, s, c, m)[0], LEFT)
        self.assertIsNone(state.decide(120, s, c, m))
        m[36]["world_x"] = 1244
        self.assertEqual(state.decide(121, s, c, m)[0], LEFT)
        s["enemies"] = [dict(slot=3)]
        self.assertIsNone(state.decide(122, s, c, m))
        s["enemies"] = []
        m[36]["world_x"] = 1024
        self.assertIsNone(state.decide(123, s, c, m))

    def test_left_bear_above_the_wounded_one_calls_for_a_horizontal_return(self):
        s, c, m = bank()
        s.update(chapter_signal=6, section_signal=6, timer_hint=20, camera={"x": 829, "y": 25},
                 edge_attacks=[dict(slot=2), dict(slot=3)], enemies=[])
        s["players"][1].update(lives_with_current=2)
        c[36].update(role=1, form=1, hp=87)
        m[36].update(world_x=1243, world_y=211)
        del c[31]
        for i, hp, x, y in [(29, 71, 1300, 226), (30, 140, 790, 185)]:
            c[i] = dict(role=67, form=67, hp=hp)
            m[i] = dict(world_x=x, world_y=y, mode=2, vertical_offset=0)
        for change in (dict(camera=dict(x=821, y=25)), dict(edge_attacks=[dict(slot=3)]),
                       dict(enemies=[dict(slot=2)]), dict(timer_hint=0), dict(exit_hint=True)):
            self.assertIsNone(route.SplitBears().decide(1, dict(s, **change), c, m))
        c[29]["hp"] = 140
        self.assertIsNone(route.SplitBears().decide(1, s, c, m))
        c[29]["hp"] = 71
        state = route.SplitBears()
        self.assertEqual(state.decide(1, s, c, m)[0], LEFT)
        m[36]["world_x"] = 1140
        self.assertIsNone(route.SplitBears().decide(2, s, c, m))
        self.assertEqual(state.decide(2, s, c, m)[0], LEFT)
        c[36]["hp"] -= 1
        self.assertIsNone(state.decide(3, s, c, m))

    def test_first_bank_pull_two_cropped_bears_back_toward_the_center(self):
        s, c, m = bank()
        s.update(chapter_signal=6, timer_hint=20, edge_attacks=[dict(slot=3), dict(slot=4)])
        s["players"][1].update(lives_with_current=1)
        m[36].update(world_x=1116)
        for i, x, y in ((30, 661, 194), (31, 1176, 228)):
            m[i].update(world_x=x, world_y=y, vertical_offset=0)
            c[i].update(role=67, form=67)
        for what in (dict(timer_hint=21), dict(section_signal=7), dict(pause_combat=True),
                     dict(edge_attacks=[dict(slot=3)]), dict(enemies=[dict(slot=4)]),
                     dict(sprites=[(4, 5, 80, 28, 7, 0, 0x5682B5)])):
            self.assertIsNone(route.SplitBears().decide(10, dict(s, **what), c, m))
        bears = route.SplitBears()
        self.assertEqual(bears.decide(10, s, c, m)[0], LEFT | UP)
        m[36]["world_x"] = 1020
        m[31]["world_x"] = 1199
        self.assertEqual(bears.decide(11, s, c, m)[0], LEFT | UP)
        m[30]["world_x"] = 700
        self.assertIsNone(bears.decide(12, s, c, m))
        m[30]["world_x"] = 661
        self.assertIsNone(bears.decide(13, s, c, m))
    def test_armed_sun_closes_to_the_last_confirmed_right_bear(self):
        s, c, m = bank()
        s.update(chapter_signal=6, section_signal=7, timer_hint=10, edge_attacks=[dict(slot=3)])
        p = s["players"][1]
        p.update(lives_with_current=2, character_id=17, weapon_id_hint="0x0254")
        c[36].update(role=20, form=20)
        c[30].update(form=67)
        c.pop(31)
        m[36].update(world_x=1101, world_y=183)
        m[30].update(world_x=1198, world_y=178)
        for extra in (dict(exit_hint=True), dict(timer_hint=11), dict(edge_attacks=[]),
                      dict(edge_attacks=[dict(slot=2)]), dict(pause_combat=True)):
            self.assertIsNone(route.SplitBears().decide(0, dict(s, **extra), c, m))
        p.update(weapon_id_hint="0x0255")
        self.assertIsNone(route.SplitBears().decide(0, s, c, m))
        p.update(weapon_id_hint="0x0254")
        bears = route.SplitBears()
        self.assertEqual(bears.decide(1, s, c, m)[0], RIGHT)
        m[36].update(world_x=1112)
        self.assertEqual(bears.decide(2, s, c, m)[0], DOWN)
        c[36]["hp"] -= 1
        self.assertIsNone(bears.decide(3, s, c, m))
        c[30].update(hp=0)
        self.assertIsNone(bears.decide(4, s, c, m))

    def bottom(self):
        s, c, m = bank()
        s.update(chapter_signal=6, phase_byte=8, section_signal=10, pause_combat=True,
                 camera=dict(x=1547, y=3))
        s["players"][1].update(position_valid=False, clipped_edge="bottom", lives_with_current=1)
        m[36].update(world_x=1835, world_y=227)
        c[30].update(role=22, hp=197)
        return s, c, m

    def test_wait_for_a_stuck_foot_then_cross_left_once(self):
        edge = route.LowerBank()
        s, c, m = self.bottom()
        for frame in range(12):
            self.assertIsNone(edge.leave(frame, s, c, m))
        for frame in range(12, 29):
            self.assertEqual(edge.leave(frame, s, c, m)[0], LEFT)
            if frame >= 14:
                m[36]["world_x"] -= 3
        for frame in range(29, 50):
            self.assertIsNone(edge.leave(frame, s, c, m))

    def test_changes_in_position_input_or_health_break_the_count(self):
        for change in ("step", "frame", "hp", "life", "body", "ruler", "suspended",
                       "open", "located", "active", "side", "tracking", "pair"):
            edge = route.LowerBank()
            s, c, m = self.bottom()
            for frame in range(12):
                self.assertIsNone(edge.leave(frame, s, c, m))
            if change == "step":
                m[36]["world_x"] += 1
            elif change == "hp":
                c[36]["hp"] -= 8
            elif change == "life":
                s["players"][1].update(lives_with_current=2)
            elif change == "body":
                m[36]["mode"] = 8
            elif change == "ruler":
                c[30]["hp"] = 0
            elif change == "suspended":
                s["position_suspended"] = True
            elif change == "open":
                s["players"][1]["open_panel"] = "items"
            elif change == "located":
                s["players"][1]["position_valid"] = True
            elif change == "active":
                s["pause_combat"] = False
            elif change == "side":
                s["players"][1]["clipped_edge"] = "right"
            elif change == "tracking":
                s["camera"].pop("x")
            elif change == "pair":
                s["players"][2] = {}
            self.assertIsNone(edge.leave(13 if change == "frame" else 12, s, c, m), change)

    def test_stop_lateral_when_foe_exits_or_our_feet_return(self):
        for change in ("body", "visible", "defeated", "hurt"):
            s, c, m = self.bottom()
            edge = route.LowerBank()
            for i in range(13):
                step = edge.leave(i, s, c, m)
            self.assertEqual(step[0], LEFT)
            if change == "visible":
                s["players"][1].update(position_valid=True, clipped_edge=None)
            if change == "body":
                m[36].update(vertical_offset=-24)
            if change == "defeated":
                c[30].update(hp=0)
                c[28] = dict(role=44, hp=704)
            if change == "hurt":
                c[36]["hp"] -= 10
            self.assertIsNone(edge.leave(13, s, c, m), change)

    def test_after_recovery_move_inward_only_if_the_rulers_are_far_to_the_left(self):
        edge = route.LowerBank()
        s, c, m = self.bottom()
        for frame in range(29):
            edge.leave(frame, s, c, m)
        s.update(pause_combat=False)
        s["players"][1].update(position_valid=True, clipped_edge=None)
        m[36].update(world_x=1793, world_y=226)
        m[30] = dict(world_x=1392)
        self.assertEqual(edge.regroup(31, s, c, m)[0], LEFT)
        self.assertIsNone(edge.regroup(168, s, c, m))
        c[29] = dict(role=9, hp=3)
        self.assertIsNone(edge.regroup(31, s, c, m))
        m[29] = dict(world_x=1888)
        self.assertIsNone(edge.regroup(31, s, c, m))
        m[29] = dict(world_x=1703)
        self.assertIsNone(edge.regroup(31, s, c, m))
        c[29]["hp"] = 0
        c[36]["hp"] -= 10
        self.assertIsNone(edge.regroup(31, s, c, m))
    def split(self, low=False):
        s, c, m = bank()
        s.update(chapter_signal=6, phase_byte=8, section_signal=10 if low else 9,
                 timer_hint=18, camera=dict(x=829, y=17),
                 edge_attacks=[{"slot": 1}], enemies=[])
        s["players"][1].update(character_id=12, weapon_id_hint="0x0246")
        c[36].update(role=14, form=14)
        m[36].update(world_x=1244, world_y=204)
        c[28] = dict(role=67, hp=28)
        m[28] = dict(mode=2, world_x=1291, world_y=180, vertical_offset=0)
        if low:
            s["sprites"].append((-73, 172, 176, 58, 14, 0, 0x52CFF6))
            m[30].update(world_x=834, world_y=243)
        else:
            s["edge_attacks"].append({"slot": 3})
            m[30].update(world_x=815, world_y=226)
        del c[31]
        return s, c, m

    def test_split_bears_needs_both_living_bodies_and_evidence_at_each_edge(self):
        s, c, m = self.split()
        self.assertEqual(route.SplitBears().decide(18, s, c, m)[0], UP)
        for flag in (dict(edge_attacks=[dict(slot=1)]), dict(section_signal=8),
                     dict(enemies=[dict(slot=1)]), dict(timer_hint=21), dict(transition=True),
                     dict(boss=dict(name="左慈")), dict(exit_hint=True), dict(prompt="choice")):
            self.assertIsNone(route.SplitBears().decide(18, dict(s, **flag), c, m))
        c[31] = dict(role=48, hp=14)
        self.assertIsNone(route.SplitBears().decide(18, s, c, m))
        del c[31]
        c[30]["role"] = 63
        self.assertIsNone(route.SplitBears().decide(18, s, c, m))

    def test_two_bears_turn_left_for_a_clipped_foot_or_another_weapon(self):
        s, c, m = self.split(low=True)
        self.assertEqual(route.SplitBears().decide(1, s, c, m)[0], LEFT)
        s["sprites"].pop()
        self.assertIsNone(route.SplitBears().decide(1, s, c, m))
        s, c, m = self.split()
        s["players"][1].update(weapon_id_hint="0x0244")
        self.assertEqual(route.SplitBears().decide(1, s, c, m)[0], LEFT)
        c[36].update(role=11, form=11)
        self.assertEqual(route.SplitBears().decide(1, s, c, m)[0], LEFT)

    def test_after_one_bear_falls_keep_the_other_until_visible(self):
        s, c, m = self.split()
        pair = route.SplitBears()
        pair.decide(1, s, c, m)
        c[28]["hp"] = 0
        self.assertEqual(pair.decide(2, s, c, m)[0], LEFT)
        s["enemies"] = [dict(slot=3)]
        self.assertIsNone(pair.decide(3, s, c, m))
        s["enemies"] = []
        self.assertIsNone(pair.decide(6, s, c, m))

    def test_bear_slash_does_not_turn_or_finish_after_taking_damage(self):
        for change in ("fell", "changed", "hurt", "behind"):
            s, c, m = self.split()
            m[36].update(world_y=180)
            s["sprites"][0] = (394, 90, 48, 74, 0, 0, 2)
            pair = route.SplitBears()
            self.assertEqual(pair.decide(10, s, c, m)[0], DOWN)
            self.assertIsNotNone(pair.strike)
            if change == "fell":
                c[28]["hp"] = 0
            elif change == "changed":
                c[28]["role"] = 59
            elif change == "hurt":
                c[36]["hp"] -= 12
                m[36]["mode"] = 8
            else:
                m[28]["world_x"] -= 118
            pair.decide(11, s, c, m)
            self.assertIsNone(pair.strike)
    def test_a_frozen_soldier_from_the_previous_room_cannot_hide_the_last_bear(self):
        s, c, m = bank()
        s.update(chapter_signal=6, timer_hint=8, camera=dict(x=829, y=16),
                 sprites=[(-25, 178, 144, 57, 14, 0, 0x52D486)], enemies=[], edge_attacks=[])
        m[36].update(world_x=1244, world_y=181)
        m[30].update(world_x=867, world_y=247)
        c[30].update(form=67, hp=66)
        m[31].update(world_x=1511, world_y=167, attack_group=0)
        c[31].update(form=48, hp=75)
        advice = Counsel()
        self.assertIs(advice.river_actors(s, c, m), c)
        self.assertIsNone(route.walk(0, s, c, m))
        advice.room_slots = {}
        advice._actors(dict(s, phase_byte=2), {31: c[31]}, m, update=True)
        late = dict(s, section_signal=9, timer_hint=19)
        self.assertNotIn(31, advice.bank_actors(late, c, m))
        self.assertIn(30, advice.bank_actors(late, c, m))
        visible = dict(late, enemies=[dict(slot=4)])
        self.assertIs(advice.bank_actors(visible, c, m), c)
        self.assertIs(advice.bank_actors(dict(late, phase_byte=4), c, m), c)
        present = advice.river_actors(s, c, m)
        self.assertNotIn(31, present)
        self.assertEqual(route.walk(0, s, present, m)[0], LEFT | DOWN)
        for patch in (dict(enemies=[dict(slot=4)]), dict(phase_byte=2),
                      dict(section_signal=9), dict(timer_hint=15), dict(transition=True)):
            self.assertIs(advice.river_actors(dict(s, **patch), c, m), c)
        m[31]["world_x"] -= 1
        self.assertIs(advice.river_actors(s, c, m), c)
        self.assertIn(31, c)

    def test_single_bear_below_the_screen_needs_visible_shoulders(self):
        s, c, m = bank()
        shape = (-60, 178, 144, 56, 14, 0, 0x52D8BF)
        s.update(timer_hint=14, camera=dict(x=829, y=7), sprites=[shape],
                 enemies=[], edge_attacks=[])
        m[36].update(world_x=1243, world_y=193)
        c[30].update(form=67, hp=140)
        m[30].update(world_x=834, world_y=237)
        self.assertIsNone(route.walk(0, s, c, m))  # another live slot
        c[31]["hp"] = 0
        for role in route.STYLES:
            c[36].update(role=role, form=role)
            self.assertEqual(route.walk(1, s, c, m)[0], LEFT | DOWN)
        for patch in (dict(timer_hint=15), dict(exit_hint="right"),
                      dict(enemies=[dict(slot=3)]), dict(pause_combat=True),
                      dict(sprites=[(*shape[:6], 0x52D8BE)]),
                      dict(sprites=[(122, *shape[1:])]),
                      dict(sprites=[shape, (350, 135, 80, 28, 7, 0, 0x5682B5)])):
            self.assertIsNone(route.walk(2, dict(s, **patch), c, m))
        for patch in (dict(world_y=230), dict(mode=3), dict(vertical_offset=-8)):
            self.assertIsNone(route.walk(3, s, c, {**m, 30: dict(m[30], **patch)}))
        c[30]["form"] = 48
        self.assertIsNone(route.walk(4, s, c, m))
        c[30]["form"] = 67
        m[36]["world_x"] = 1060
        self.assertIsNone(route.walk(5, s, c, m))
        m[36]["world_x"], m[30]["world_x"] = 860, 1268
        s["sprites"] = [(359, 178, 144, 56, 14, 1, 0x52D8BF)]
        self.assertEqual(route.walk(6, s, c, m)[0], RIGHT | DOWN)

    def test_two_parked_bears_scroll_until_the_nearer_one_returns(self):
        s, c, m = bank()
        s.update(timer_hint=20, camera=dict(x=829, y=22), edge_attacks=[dict(slot=2), dict(slot=3)])
        m[36].update(world_x=1245, world_y=182)
        c[29] = dict(role=67, hp=100)
        m[29] = dict(mode=2, world_x=1334, world_y=192, vertical_offset=0)
        m[30].update(world_x=790, world_y=210)
        self.assertEqual(route.walk(1, s, c, m)[0], LEFT)
        # Coming back to the middle is insufficient. Scroll another 30 px.
        s["camera"]["x"] = 799
        m[36]["world_x"] = 960
        self.assertEqual(route.walk(2, s, c, m)[0], LEFT)
        s["enemies"] = [dict(slot=3)]
        self.assertIsNone(route.walk(3, s, c, m))
        s["enemies"] = []
        m[29]["world_x"], m[30]["world_x"] = 799-57, 799+486
        self.assertEqual(route.walk(4, s, c, m)[0], RIGHT)

    def test_pair_must_be_outside_stationary_and_not_a_stray_slot(self):
        s, c, m = bank()
        s.update(timer_hint=20, edge_attacks=[dict(slot=2), dict(slot=3)])
        c[29] = dict(role=67, hp=100)
        m[29] = dict(mode=2, world_x=1205, world_y=192, vertical_offset=0)
        for patch in (dict(timer_hint=21), dict(timer_hint=0), dict(edge_attacks=[{}]),
                      dict(edge_attacks=[]), dict(edge_attacks=[dict(slot=1), dict(slot=3)]),
                      dict(exit_hint="right"), dict(sprites=[(350, 135, 80, 28, 7, 0, 0x5682B5)])):
            self.assertIsNone(route.walk(0, dict(s, **patch), c, m))
        for patch in (dict(world_x=1244), dict(world_x=1147), dict(world_y=252),
                      dict(mode=8), dict(mode=3), dict(vertical_offset=-7), dict(world_x=None)):
            self.assertIsNone(route.walk(0, s, c, {**m, 29: dict(m[29], **patch)}))
        self.assertEqual(route.walk(0, s, c, m)[0], LEFT)
        m[31]["world_x"] = 811
        self.assertIsNone(route.walk(0, s, c, m))

    def test_respond_to_a_visible_left_shoulder_when_pinned_at_the_right(self):
        s, c, m = bank()
        s.update(camera=dict(x=829, y=27), edge_attacks=[dict(sprite_index=0, shape=0x52CBF5, slot=3)],
                 sprites=[(-81, 153, 144, 56, 14, 0, 0x52CBF5)])
        c[30].update(form=67, hp=18)
        m[30].update(world_x=813, world_y=232)
        m[36].update(world_x=1245, world_y=214)
        q = route.SplitBears()
        s.update(chapter_signal=6)
        s["players"][1].update(lives_with_current=1)
        del c[31]
        for role in route.STYLES:
            c[36].update(role=role, form=role)
            self.assertEqual(q.decide(1, s, c, m)[0], LEFT)
        for patch in (dict(timer_hint=13), dict(section_signal=3), dict(edge_attacks=[]),
                      dict(edge_attacks=[dict(slot=4, sprite_index=0, shape=0x52CBF5)]),
                      dict(edge_attacks=[dict(slot=3, sprite_index=-1, shape=0x52CBF5)]),
                      dict(sprites=[(-161, 120, 144, 56, 14, 0, 0x52CBF5)]),
                      dict(sprites=[(-81, 153, 144, 56, 14, 0, 0x5682B5)]),
                      dict(sprites=[(-81, 153, 144, 56, 0, 0, 0x52CBF5)])):
            self.assertIsNone(q.decide(4, dict(s, **patch), c, m))
        m[36]["world_x"] = 1110
        self.assertIsNone(q.decide(3, s, c, m))
        m[36]["world_x"] = 1245
        self.assertEqual(q.decide(10, s, c, m)[0], LEFT)
        m[36]["world_x"] = 1101
        self.assertEqual(q.decide(11, s, c, m)[0], LEFT)
        m[30]["world_x"] = 859
        self.assertIsNone(q.decide(12, s, c, m))
        m[30]["world_x"] = 813
        m[36]["world_x"] = 1245
        c[30]["hp"] = 0
        self.assertIsNone(q.decide(13, s, c, m))

    def test_last_bear_get_on_lane_then_intercept(self):
        s, c, m = bank()
        for role in route.STYLES:
            c[36].update(role=role, form=role)
            self.assertEqual(route.walk(1, s, c, m)[0], LEFT | DOWN)
        m[36].update(world_x=798, world_y=241)
        self.assertEqual(route.walk(2, s, c, m)[0], LEFT)
        m[30].update(mode=3)
        self.assertEqual(route.walk(3, s, c, m)[0], LEFT | A)
        m[36].update(world_x=742, world_y=237)
        self.assertEqual(route.walk(4, s, c, m)[0], DOWN)
        m[36].update(world_y=246)
        m[30].update(mode=2)
        self.assertEqual(route.walk(9, s, c, m)[0], A)
        self.assertEqual(route.walk(13, s, c, m)[0], 0)
        c[30]["hp"] = 0
        self.assertIsNone(route.walk(14, s, c, m))

    def test_red_blade_requires_the_same_clipped_bear_and_no_incoming_attack(self):
        p = dict(character_id=14, weapon_id_hint="0x0262", position_valid=True)
        c = {36: dict(hp=112, role=16, form=16), 29: dict(hp=5, role=67, form=67)}
        m = {36: dict(mode=2, vertical_offset=0, world_x=1245, world_y=211),
             29: dict(mode=2, vertical_offset=0, world_x=1329, world_y=219)}
        edge = dict(sprite_index=0, shape=0x52D278, slot=2)
        s = dict(players={1: p}, timer_hint=12, camera=dict(x=829, y=25), chapter=6, phase_byte=8,
                 section_signal=9, sprites=[(421, 140, 144, 58, 13, 1, 0x52D278)], edge_attacks=[edge])
        self.assertEqual(route.walk(53, s, c, m)[0], RIGHT | A)
        for patch in (dict(hit_lanes=[{}]), dict(edge_attacks=[]), dict(edge_attacks=[dict(edge, slot=3)]),
                      dict(edge_attacks=[dict(edge, shape=1)]), dict(timer_hint=15), dict(section_signal=8),
                      dict(players={1: dict(p, weapon_id_hint="0x024F")}), dict(players={1: dict(p, form_hint=1)}),
                      dict(sprites=[(421, 100, 144, 58, 13, 1, 0x52D278)])):
            self.assertIsNone(route.walk(53, dict(s, **patch), c, m))
        m[29]["world_y"] += 6
        self.assertIsNone(route.walk(53, s, c, m))
        m[29]["world_y"] -= 6
        c[31] = dict(hp=49, role=48, form=48)
        m[31] = dict(world_x=1055, world_y=190, mode=2, vertical_offset=0)
        self.assertIsNone(route.walk(53, s, c, m))
        advice = Counsel()
        advice.room_slots = {}
        s.update(chapter_signal=6)
        advice._actors(dict(s, phase_byte=2), {31: c[31]}, m, update=True)
        self.assertEqual(route.walk(53, s, advice.river_actors(s, c, m), m)[0], RIGHT | A)

    def test_false_diao_chan_stabs_only_the_confirmed_bear_just_past_the_right_edge(self):
        body = dict(mode=2, vertical_offset=0, world_x=1233, world_y=211)
        p = dict(character_id=15, weapon_id_hint="0x024F", position_valid=True)
        foe = dict(hp=14, role=67, form=67)
        pos = dict(mode=2, vertical_offset=0, world_x=1343, world_y=226)
        c = {36: dict(hp=112, role=17, form=17), 29: foe, 32: dict(hp=17, role=48, form=48)}
        m = {36: body, 29: pos, 32: dict(world_x=1638, world_y=226)}
        s = dict(players={1: p}, timer_hint=7, camera=dict(x=829, y=25), chapter=6, phase_byte=8,
                 section_signal=8, sprites=[(420, 172, 80, 54, 14, 0, 0x52BF86)])
        self.assertEqual(route.walk(42, s, c, m)[0], DOWN)
        body["world_y"] = 223
        self.assertEqual(route.walk(43, s, c, m)[0], RIGHT | A)
        for obj, key, val in ((s, "timer_hint", 0), (s, "section_signal", 7), (s, "enemies", [1]),
                              (p, "weapon_id_hint", "0x024E"), (foe, "hp", 0), (foe, "form", 1),
                              (pos, "world_x", 1424), (pos, "mode", 8), (pos, "vertical_offset", -8),
                              (m[32], "world_x", 1110), (body, "mode", 6), (body, "world_x", 1191)):
            with self.subTest(key=key, value=val):
                old = obj.get(key)
                obj[key] = val
                self.assertIsNone(route.walk(44, s, c, m))
                obj[key] = old

    def test_last_bear_direction_and_limits(self):
        s, c, m = bank()
        m[30].update(world_x=1156, world_y=210)
        m[36].update(world_x=1050)
        self.assertEqual(route.walk(1, s, c, m)[0], RIGHT | UP)
        for patch in (dict(timer_hint=14), dict(timer_hint=0), dict(enemies=[dict(slot=3)]),
                      dict(position_suspended=True), dict(exit_hint="right"),
                      dict(sprites=[(350, 135, 80, 28, 7, 0, 0x5682B5)]),
                      dict(pause_combat=True), dict(boss=dict(hp=112)), dict(players={1:{}, 2:{}})):
            self.assertIsNone(route.walk(1, dict(s, **patch), c, m))
        for patch in (dict(world_x=1143), dict(mode=8), dict(vertical_offset=-30),
                      dict(world_x=1210), dict(world_x=None), dict(world_y=255)):
            self.assertIsNone(route.walk(1, s, c, {**m, 30: dict(m[30], **patch)}))
        m[31].update(world_x=782)
        for role in (67, 48, 22):
            c[31]["role"] = role
            self.assertIsNone(route.walk(1, s, c, m))

    def test_use_seam_even_between_arrows(self):
        s, c, m = bridge()
        self.assertEqual(route.walk(1, s, c, m)[0], RIGHT)
        m[36]["world_x"] = 1835
        self.assertEqual(route.walk(2, s, c, m)[0], DOWN)
        for role in route.STYLES:
            c[36].update(role=role, form=role)
            s.update(section_signal=3)
            self.assertEqual(route.walk(3, s, c, m)[0], DOWN)

    def test_reach_the_raft_after_the_camera_catches_up(self):
        s, c, m = bridge()
        del c[31]
        m[36].update(world_x=1838, world_y=239)
        s.update(camera=dict(x=1424, y=33), sprites=[(424, 167, 256, 64, 22, 0, 0x7A7C39)])
        for role in route.STYLES:
            c[36].update(role=role, form=role)
            self.assertEqual(route.walk(1, s, c, m)[0], RIGHT)
        for extra in (dict(drops=[{}]), dict(edge_attacks=[{}]), dict(enemies=[{}])):
            self.assertEqual(route.walk(2, dict(s, **extra), c, m)[0], DOWN)
        c[30] = dict(role=59, hp=1)
        self.assertEqual(route.walk(2, s, c, m)[0], DOWN)
        c[30]["hp"] = 0
        s.update(camera=dict(x=1552, y=33), sprites=[(296, 167, 256, 64, 22, 0, 0x7A7C39)])
        m[36]["world_x"] = 1966
        self.assertEqual(route.walk(3, s, c, m)[0], LEFT | DOWN)
        m[36]["world_x"] = 1836
        self.assertEqual(route.walk(4, s, c, m)[0], DOWN)
        s.update(camera=dict(x=1547, y=33), sprites=[(301, 167, 256, 64, 22, 0, 0x7A7C39)])
        self.assertEqual(route.walk(5, s, c, m)[0], DOWN)

    def test_return_after_overshooting(self):
        s, c, m = bridge()
        s.update(camera=dict(x=1600, y=31), sprites=[(248, 169, 256, 64, 22, 0, 0x7A7C39)])
        m[36].update(world_x=2015, world_y=215)
        self.assertEqual(route.walk(1, s, c, m)[0], LEFT | DOWN)
        m[36].update(world_x=1835, world_y=239)
        self.assertEqual(route.walk(2, s, c, m)[0], DOWN)

    def test_tomb_entrance_uses_visible_feet(self):
        s, c, m = bridge()
        s.update(phase_byte=4, section_signal=4, timer_hint=11, camera=dict(x=1600, y=5),
                 sprites=[(-66, 136, 192, 123, 22, 0, 0x7A98E6)])
        p = s["players"][1]
        p.update(position_valid=True, center_x=317)
        m[36].update(world_x=1351, world_y=192)
        self.assertEqual(route.walk(1, s, c, m)[0], LEFT | UP)
        p["center_x"] = 197
        m[36].update(world_x=1231, world_y=204)
        self.assertEqual(route.walk(2, s, c, m)[0], RIGHT | UP)
        p["center_x"] = 222
        self.assertEqual(route.walk(3, s, c, m)[0], UP)
        for patch in (dict(timer_hint=28), dict(camera=dict(x=944, y=5)),
                      dict(enemies=[{"slot": 1}]), dict(sprites=[])):
            self.assertIsNone(route.walk(4, dict(s, **patch), c, m))
        for role in (55, 56, 63, 68):
            c[28] = dict(role=role, hp=1)
            self.assertIsNone(route.walk(5, s, c, m))
        c[28]["hp"] = 0
        p["position_valid"] = False
        self.assertIsNone(route.walk(6, s, c, m))

    def _shore_pilot(self):
        s, c, m = bridge()
        s.update(phase_byte=4, section_signal=4, timer_hint=5, camera=dict(x=1600, y=7),
                 sprites=[(-66, 134, 192, 123, 22, 0, 0x7A98E6)])
        p = s["players"][1]
        p.update(position_valid=True, center_x=241, lives_with_current=2, character_id=7)
        c[36].update(hp=111, role=8, form=8)
        c[31] = dict(role=48, hp=23)
        m[31] = dict(mode=2, world_x=1620, world_y=246)
        m[36].update(world_x=1249, world_y=193)
        guide = route.ShoreHeading()

        def choose(f, sx):
            p["center_x"] = sx
            action = route.walk(f, s, c, m)
            return guide.steer(f, s, c, m, action) if action else None

        return s, c, m, choose

    def test_jitter_at_oil_river_redirects_only_at_the_same_feet(self):
        s, c, m, choose = self._shore_pilot()
        for f in range(24):
            self.assertEqual(choose(f, 211 if f % 2 else 241)[0],
                             (RIGHT if f % 2 else LEFT) | UP)
        self.assertEqual(choose(24, 241)[0], UP)
        self.assertEqual(choose(25, 211)[0], UP)
        m[36]["world_y"] -= 1
        self.assertEqual(choose(26, 241)[0], LEFT | UP)

    def test_shore_jitter_does_not_override_one_way_or_normal_progress(self):
        for moving in (True, False):
            s, c, m, choose = self._shore_pilot()
            for f in range(50):
                if moving:
                    m[36]["world_y"] -= 1
                sx = 211 if moving and f % 2 else 241
                self.assertEqual(choose(f, sx)[0], (RIGHT if sx == 211 else LEFT) | UP)

    def test_shore_marker_resets_on_interrupt_or_threat(self):
        for kind in ("damage", "life", "room", "shift", "edge", "lane",
                     "unit", "enemy", "gap", "transformed"):
            with self.subTest(kind=kind):
                s, c, m, choose = self._shore_pilot()
                for f in range(24):
                    choose(f, 211 if f % 2 else 241)
                if kind == "damage":
                    c[36]["hp"] -= 1
                elif kind == "life":
                    s["players"][1]["lives_with_current"] = 1
                elif kind == "room":
                    s["section_signal"] += 1
                elif kind == "shift":
                    m[36]["world_x"] += 1
                elif kind == "edge":
                    s["edge_attacks"] = [1]
                elif kind == "lane":
                    s["hit_lanes"] = [1]
                elif kind == "unit":
                    m[31]["world_x"] = 1550
                elif kind == "enemy":
                    s["enemies"] = [dict(slot=4)]
                elif kind == "transformed":
                    c[36]["form"] = 42
                action = choose(25 if kind == "gap" else 24, 241)
                if kind in ("enemy", "transformed"):
                    self.assertIsNone(action)
                else:
                    self.assertEqual(action[0], LEFT | UP)
                s.pop("edge_attacks", None)
                s.pop("hit_lanes", None)
                s.pop("enemies", None)
                m[31]["world_x"] = 1620
                c[36]["form"] = 8
                self.assertEqual(choose(26 if kind == "gap" else 25, 211)[0], RIGHT | UP)

    def test_oil_river_recognizes_small_horizontal_reversals_without_upward_progress(self):
        s, c, m, choose = self._shore_pilot()
        c[36].update(hp=106, role=3, form=3)
        s.update(section_signal=5)
        s["players"][1].update(character_id=3, lives_with_current=1)
        m[36].update(world_y=168)
        m[31]["world_x"] = 1604
        # World and sprite coordinates from two full cycles on the bank.
        cycle = ((1244, 209), (1244, 209), (1242, 226), (1240, 224),
                 (1242, 226), (1244, 228), (1247, 236), (1247, 236),
                 (1249, 219), (1251, 221), (1249, 219), (1247, 217))
        for f, (x, sx) in enumerate(cycle * 2):
            m[36]["world_x"] = x
            self.assertEqual(choose(f, sx)[0], UP | (RIGHT if sx < 214 else LEFT if sx > 230 else 0))
        m[36]["world_x"] = 1244
        self.assertEqual(choose(24, 209)[0], UP)
        m[36]["world_y"] -= 1
        self.assertEqual(choose(25, 209)[0], RIGHT | UP)

    def test_oil_river_does_not_cancel_an_actual_sidestep_or_claim_a_stale_reversal(self):
        for kind in ("drift", "wide", "hit", "lane", "life", "edge", "turn", "gap", "enemy", "room"):
            with self.subTest(kind=kind):
                s, c, m, choose = self._shore_pilot()
                for f in range(24):
                    x = (1240, 1247)[f % 2]
                    if kind == "drift":
                        x = 1240 + f // 2
                    elif kind == "wide":
                        x = (1235, 1250)[f % 2]
                    m[36]["world_x"] = x
                    choose(f, 241 if kind == "turn" or f % 2 else 211)
                if kind == "hit":
                    c[36]["hp"] -= 1
                elif kind == "lane":
                    m[36]["world_y"] += 1
                elif kind == "life":
                    s["players"][1]["lives_with_current"] = 1
                elif kind == "edge":
                    s["edge_attacks"] = [1]
                elif kind == "enemy":
                    m[31]["world_x"] = 1520
                elif kind == "room":
                    s["section_signal"] += 1
                self.assertEqual(choose(25 if kind == "gap" else 24, 241)[0], LEFT | UP)

    def test_bridge_guard_left_behind_cannot_block_the_tomb(self):
        s, c, m = bridge()
        s.update(phase_byte=4, section_signal=6, timer_hint=1, camera=dict(x=1600, y=0),
                 sprites=[(-66, 141, 192, 123, 22, 0, 0x7A98E6)])
        s["players"][1].update(position_valid=True, center_x=411)
        c[36].update(role=16, form=16)
        m[36].update(world_x=1439, world_y=208)
        c[34] = dict(role=56, hp=14)
        m[34] = dict(world_x=1717, world_y=223)
        self.assertEqual(route.walk(0, s, c, m)[0], LEFT | UP)
        m[34]["world_x"] = 1482
        self.assertIsNone(route.walk(1, s, c, m))
        m[34]["world_x"] = 830
        self.assertIsNone(route.walk(2, s, c, m))
        m[34].clear()
        self.assertIsNone(route.walk(2, s, c, m))

    def test_preserve_food_and_leave_fighting_to_pilot(self):
        s, c, m = bridge()
        for patch in (dict(players={1: {}, 2: {}}), dict(players={1: {"open_panel": True}}),
                      dict(phase_byte=4), dict(chapter=5), dict(prompt="对话"),
                      dict(transition=True), dict(camera=dict(x=1535, y=23)),
                      dict(boss={"name": "孟优"}), dict(second_boss={"name": "孟获"}),
                      dict(sprites=s["sprites"][:1])):
            self.assertIsNone(route.walk(1, dict(s, **patch), c, m))
        for role in (41, 42, 45):
            c[28] = dict(role=role, hp=25)
            self.assertIsNone(route.walk(2, s, c, m))
        c[28]["hp"] = 0
        c[36].update(role=31)
        self.assertIsNone(route.walk(3, s, c, m))


if __name__ == "__main__":
    unittest.main()
