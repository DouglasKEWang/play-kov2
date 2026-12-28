"""China 204 N rescue clearing, including off-screen soldiers after the fight."""
import unittest

if __package__:
    from . import solo_jiangling as route
    from .pgm import A, LEFT, DOWN, RIGHT, UP
else:
    import solo_jiangling as route
    from pgm import A, LEFT, DOWN, RIGHT, UP


def clearing():
    s = dict(chapter=5, phase_byte=5, section_signal=3, timer_hint=10,
             players={1: {}}, camera={"x": 1, "y": 25}, enemies=[],
             sprites=[(-1, 135, 512, 96, 23, 0, 0x71CC34)])
    c = {36: dict(hp=64, role=2, form=2), 30: dict(hp=11, role=58),
         32: dict(hp=1, role=59), 33: dict(hp=1, role=58)}
    m = {36: dict(mode=2, world_x=415, world_y=211, vertical_offset=0),
         30: dict(world_x=65477), 32: dict(world_x=520), 33: dict(world_x=1731)}
    return s, c, m


def cave():
    s, c, m = clearing()
    s.update(phase_byte=6, section_signal=5, timer_hint=None, camera={"x": 577, "y": 16})
    s["players"][1].update(sprite_index=0)
    m[36].update(world_x=935, world_y=167)
    return s, {36: c[36]}, {36: m[36]}


def cliff():
    s = dict(chapter=5, phase_byte=3, section_signal=4, camera=dict(x=479, y=19),
             players={1: dict(lives_with_current=2, position_valid=True, panel_closed=True,
                              weapon_id_hint="0x0253")},
             enemies=[], sprites=[(33, -19, 224, 128, 19, 0, 0x715625)])
    c = {36: dict(role=8, form=8, hp=78), 33: dict(role=56, hp=45)}
    m = {36: dict(world_x=894, world_y=161, mode=2, vertical_offset=0),
         33: dict(world_x=1711, world_y=239, mode=2, vertical_offset=0)}
    return s, c, m


def low_bear():
    s, c, m = cave()
    s.update(section_signal=5, timer_hint=11, camera=dict(x=65, y=16),
             sprites=[(300, 172, 176, 58, 13, 0, 0x52CFF6)])
    s["players"][1].update(position_valid=True, panel_closed=True)
    c[36].update(role=8, form=8)
    m[36].update(world_x=479, world_y=182, mode=2)
    c[29] = dict(role=67, form=67, hp=140)
    m[29] = dict(world_x=443, world_y=242, mode=2, vertical_offset=0)
    return s, c, m


class LowerEdge(unittest.TestCase):
    def test_a_back_tied_to_the_last_bear_is_enough_to_seek_the_feet(self):
        s, c, m = low_bear()
        self.assertEqual(route.walk(1, s, c, m)[0], DOWN)
        s["camera"]["y"] = 19
        s["enemies"] = [{"slot": 2}]
        self.assertIsNone(route.walk(2, s, c, m))

    def test_body_alignment_and_no_other_active_threat(self):
        for event in ("room", "timing", "attack", "occupied", "identity", "one_more",
                      "wrong_shape", "wrong_lane", "new_origin", "opposite_bank", "not_grounded",
                      "other_palette", "exit"):
            with self.subTest(event=event):
                s, c, m = low_bear()
                if event == "room":
                    s["section_signal"] = 6
                elif event == "timing":
                    s["timer_hint"] = 23
                elif event == "attack":
                    s["edge_attacks"] = [dict(slot=2)]
                elif event == "occupied":
                    s["players"][1]["position_valid"] = False
                elif event == "identity":
                    c[29]["form"] = 62
                elif event == "one_more":
                    c[30], m[30] = dict(c[29]), dict(m[29])
                elif event == "wrong_shape":
                    s["sprites"][0] = (300, 172, 176, 58, 13, 0, 0x52A000)
                elif event == "wrong_lane":
                    m[29]["world_y"] = 254
                elif event == "new_origin":
                    m[29]["world_x"] -= 20
                elif event == "opposite_bank":
                    m[36]["world_x"] -= 160
                elif event == "not_grounded":
                    m[29]["vertical_offset"] = -8
                elif event == "other_palette":
                    s["sprites"][0] = (300, 172, 176, 58, 14, 0, 0x52CFF6)
                elif event == "exit":
                    s["exit_hint"] = True
                self.assertIsNone(route.walk(5, s, c, m))


def narrow_lip():
    s, c, m = cliff()
    s.update(camera=dict(x=480, y=23), sprites=[(32, -23, 224, 128, 19, 0, 0x715625)])
    for slot, role, hp, x, y, mode, z in ((29, 48, 17, 290, 163, 8, -140),
                                          (31, 51, 67, 65528, 151, 2, 0)):
        c[slot] = dict(role=role, hp=hp)
        m[slot] = dict(world_x=x, world_y=y, mode=mode, vertical_offset=z, attack_group=0)
    return s, c, m


class SwordCliff(unittest.TestCase):
    def edge(self, offset=410):
        s, c, m = cliff()
        cx = 894 - offset
        s.update(section_signal=5, camera=dict(x=cx, y=19),
                 sprites=[(512-cx, -19, 224, 128, 19, 0, 0x715625)])
        s["players"][1].update(character_id=4, weapon_id_hint="0x024A")
        c = {36: dict(role=4, form=4, hp=96), 28: dict(role=48, form=48, hp=15)}
        m = {36: m[36], 28: dict(mode=8, world_x=8, world_y=187, vertical_offset=-120)}
        return s, c, m

    def test_follow_second_cliff_face_with_qinggang(self):
        for edge in (410, 411, 414, 415):
            with self.subTest(edge=edge):
                self.assertEqual(route.walk(0, *self.edge(edge))[0], RIGHT | UP)
        self.assertIsNone(route.walk(0, *self.edge(409)))

    def test_other_carriers_rooms_and_actions_keep_original_rules(self):
        for key in ("hero", "weapon", "stage", "phase", "chapter", "shape", "above", "active",
                    "air", "attack", "boss", "prompt", "form", "panel"):
            with self.subTest(key=key):
                s, c, m = self.edge()
                if key == "hero":
                    s["players"][1]["character_id"] = 13
                elif key == "weapon":
                    s["players"][1]["weapon_id_hint"] = "0x0248"
                elif key == "stage":
                    s["section_signal"] = 4
                elif key == "phase":
                    s["phase_byte"] = 1
                elif key == "chapter":
                    s["chapter"] = 4
                elif key == "shape":
                    s["sprites"] = [(28, -19, 224, 128, 19, 0, 0x715624)]
                elif key == "above":
                    m[36]["world_y"] = 149
                elif key == "active":
                    s["enemies"] = [dict(slot=1)]
                elif key == "air":
                    m[36]["vertical_offset"] = -1
                elif key == "attack":
                    m[36]["mode"] = 3
                elif key == "boss":
                    s["boss"] = dict(name="徐晃")
                elif key == "prompt":
                    s["prompt"] = True
                elif key == "form":
                    c[36]["form"] = 44
                else:
                    s["players"][1]["open_panel"] = "items"
                self.assertIsNone(route.walk(0, s, c, m))

    def test_empty_stalled_ledge_fallback_for_the_whole_roster(self):
        roles = (0, 1, 2, 3, 4, 5, 6, 8, 9, 11, 12, 13, 14, 15, 16, 17, 19, 20)
        for hero, role in enumerate(roles):
            with self.subTest(hero=hero):
                s, c, m = self.edge(403)
                s["players"][1].update(character_id=hero, weapon_id_hint=None)
                c[36].update(role=role, form=role)
                c.pop(28)
                m.pop(28)
                g = route.ClearingExit()
                for f in range(90):
                    self.assertIsNone(route.walk(f, s, c, m, g))
                self.assertEqual(route.walk(90, s, c, m, g)[0], RIGHT | UP)

    def test_lower_ledge_waits_for_other_weapons_and_yields(self):
        for edge in (400, 403, 410, 414):
            with self.subTest(edge=edge):
                s, c, m = self.edge(edge)
                s["players"][1].update(weapon_id_hint="0x0248")
                m[28].update(attack_group=0, vertical_offset=0 if edge == 410 else -120)
                g = route.ClearingExit()
                for f in range(90):
                    self.assertIsNone(route.walk(f, s, c, m, g))
                self.assertEqual(route.walk(90, s, c, m, g)[0], RIGHT | UP)
                s["edge_attacks"] = [1]
                self.assertIsNone(route.walk(91, s, c, m, g))
                s["edge_attacks"] = []
                self.assertIsNone(route.walk(92, s, c, m, g))
                s["enemies"] = [dict(slot=1)]
                self.assertIsNone(route.walk(93, s, c, m, g))

    def test_wait_never_carries_over_changes_or_guesses_a_hazard(self):
        for event in ("lane", "camera", "moving", "close", "attack", "missing", "left", "drifting",
                      "lower", "foe", "hp", "new_room", "wave", "actor", "suspended", "at_edge", "rising"):
            with self.subTest(event=event):
                s, c, m = self.edge(399 if event == "left" else 410)
                s["players"][1].update(character_id=2, weapon_id_hint="0x0253")
                c[36].update(role=2, form=2)
                m[28].update(attack_group=0)
                g = route.ClearingExit()
                for f in range(94):
                    if f == 88:
                        if event == "camera":
                            s["camera"]["y"] = 20
                            s["sprites"][0] = (28, -20, 224, 128, 19, 0, 0x715625)
                        if event == "lane":
                            s["hit_lanes"] = [1]
                        if event == "at_edge":
                            m[28].update(world_x=24, vertical_offset=0)
                        if event == "rising":
                            m[28]["vertical_offset"] = -1
                        if event == "moving":
                            m[28]["world_y"] += 1
                        if event == "close":
                            m[28]["world_x"] = 400
                        if event == "missing":
                            m[28].pop("vertical_offset")
                        if event == "attack":
                            m[28]["attack_group"] = 1
                        if event == "lower":
                            m[36]["world_y"] = 149
                        if event == "foe":
                            c[28]["role"] = 56
                        if event == "hp":
                            c[36]["hp"] -= 1
                        if event == "new_room":
                            s["section_signal"] = 4
                        if event == "wave":
                            s["enemies"] = [dict(slot=1)]
                        if event == "actor":
                            m[36]["mode"] = 3
                        if event == "suspended":
                            s["position_suspended"] = True
                    if event == "drifting":
                        m[36]["world_y"] = 161 + f % 2
                    self.assertIsNone(route.walk(f, s, c, m, g))


class CliffExit(unittest.TestCase):
    def test_hidden_frozen_bodies_at_the_414_pixel_edge(self):
        s, c, m = narrow_lip()
        g = route.ClearingExit()
        for f in range(90):
            self.assertIsNone(route.walk(f, s, c, m, g))
        self.assertEqual(route.walk(90, s, c, m, g)[0], RIGHT | UP)
        m[36]["world_y"] -= 1
        self.assertEqual(route.walk(91, s, c, m, g)[0], RIGHT | UP)
        m[29]["vertical_offset"] += 2
        self.assertIsNone(route.walk(92, s, c, m, g))

    def test_an_empty_screen_cannot_hide_an_ordinary_soldier(self):
        for reason in ("only_far_sailors", "same_lane", "falling", "alert", "approach",
                       "unknown", "wrong_body", "active", "gap", "old_edge"):
            with self.subTest(reason=reason):
                s, c, m = narrow_lip()
                g = route.ClearingExit()
                if reason == "only_far_sailors":
                    c.pop(29)
                    c.pop(31)
                elif reason == "same_lane":
                    m[29].update(vertical_offset=0)
                elif reason == "alert":
                    m[31].update(attack_group=3)
                elif reason == "approach":
                    m[29].update(world_x=410)
                elif reason == "unknown":
                    m[29].pop("world_y")
                elif reason == "wrong_body":
                    c[31]["role"] = 52
                elif reason == "active":
                    m[31].update(mode=3)
                elif reason == "old_edge":
                    m[36]["world_x"] += 1
                for f in range(110):
                    if reason == "falling":
                        m[29]["vertical_offset"] = -140 + f % 12
                    self.assertIsNone(route.walk(2*f if reason == "gap" else f, s, c, m, g))

    def test_wait_for_stall_and_yield_on_a_new_enemy(self):
        s, c, m = cliff()
        g = route.ClearingExit()
        for f in range(90):
            self.assertIsNone(route.walk(f, s, c, m, g))
        self.assertEqual(route.walk(90, s, c, m, g)[0], RIGHT | UP)
        for f in range(91, 97):
            m[36]["world_x"] += 3
            m[36]["world_y"] -= 1
            s["camera"]["x"] += 3
            s["sprites"][0] = (512-s["camera"]["x"], -19, 224, 128, 19, 0, 0x715625)
            self.assertEqual(route.walk(f, s, c, m, g)[0], RIGHT | UP)
        s["enemies"] = [{"slot": 1}]
        self.assertIsNone(route.walk(97, s, c, m, g))
        s["enemies"] = []
        self.assertIsNone(route.walk(98, s, c, m, g))

    def test_movement_or_a_camera_change_restarts_the_wait(self):
        for event in ("movement", "room", "enemy", "boss", "attack", "lane", "mark", "stock", "body",
                      "stale", "panel", "slot", "hp", "gap", "camera", "another"):
            s, c, m = cliff()
            g = route.ClearingExit()
            for f in range(90):
                self.assertIsNone(route.walk(f, s, c, m, g))
            if event == "movement":
                m[36]["world_y"] -= 1
            elif event == "room":
                s["section_signal"] = 3
            elif event == "enemy":
                s["enemies"] = [1]
            elif event == "boss":
                s["boss"] = {"name": "徐晃"}
            elif event == "attack":
                s["edge_attacks"] = [1]
            elif event == "lane":
                s["hit_lanes"] = [1]
            elif event == "mark":
                s["sprites"] = [(33, -18, 224, 128, 19, 0, 0x715625)]
            elif event == "stock":
                s["players"][1]["lives_with_current"] = 1
            elif event == "body":
                m[36]["mode"] = 3
            elif event == "stale":
                m[33]["world_y"] += 1
            elif event == "panel":
                s["players"][1]["open_panel"] = "items"
            elif event == "slot":
                m[33]["world_x"] = 319
            elif event == "hp":
                c[36]["hp"] = 66
            elif event == "camera":
                s["camera"]["y"] += 1
                s["sprites"][0] = (33, -20, 224, 128, 19, 0, 0x715625)
            elif event == "another":
                s["players"][2] = {}
            with self.subTest(event=event):
                self.assertIsNone(route.walk(91 if event == "gap" else 90, s, c, m, g))

    def test_existing_exits_need_no_delay(self):
        s, c, m = cliff()
        s["section_signal"] = 5
        g = route.ClearingExit()
        self.assertEqual(route.walk(9, s, c, m, g)[0], RIGHT | UP)
        s["section_signal"] = 4
        m[36]["world_x"] += 1
        self.assertEqual(route.walk(9, s, c, m, g)[0], RIGHT | UP)


class FallingThieves(unittest.TestCase):
    @staticmethod
    def _ambush():
        s, c, m = cave()
        s["players"][1].update(character_id=16, weapon_id_hint="0x0253", position_valid=True,
                               item_candidates=[dict(id="0x021B", count=1, slot=1)])
        c[36].update(role=19, form=19)
        m[36].update(world_x=935, world_y=152)
        for i in range(28, 32):
            c[i] = dict(role=62, form=62, hp=82)
            m[i] = dict(world_x=935, world_y=152, mode=1, vertical_offset=-240)
        return s, c, m

    def test_move_left_before_touchdown_not_toward_the_wall(self):
        s, c, m = self._ambush()
        c[33] = dict(role=58, hp=35)
        m[33] = dict(world_x=1178, world_y=218, mode=2, vertical_offset=0)
        self.assertEqual(route.walk(0, s, c, m)[0], LEFT)
        m[36]["world_x"] = 785
        m[29]["vertical_offset"] = -80
        m[30]["world_x"] = 842
        self.assertEqual(route.walk(1, s, c, m)[0], LEFT)
        m[29]["vertical_offset"] = -74
        self.assertIsNone(route.walk(2, s, c, m))

    def test_avoidance_never_overrides_another_fight(self):
        for reason in ("boss", "fighter", "not_water", "other", "weapon", "moving", "clipped",
                       "air", "room", "far", "landed", "duo", "few", "mixed", "behind"):
            s, c, m = self._ambush()
            p = s["players"][1]
            if reason == "boss":
                s["boss"] = {"name": "张郃"}
            elif reason == "fighter":
                c[29]["role"] = 59
            elif reason == "not_water":
                p["item_candidates"][0]["count"] = 0
            elif reason == "other":
                c[36].update(role=8, form=8)
                p["character_id"] = 7
            elif reason == "weapon":
                p["weapon_id_hint"] = "0x0251"
            elif reason == "moving":
                s["position_suspended"] = True
            elif reason == "clipped":
                p["position_valid"] = False
            elif reason == "air":
                m[36]["vertical_offset"] = -40
            elif reason == "room":
                s["section_signal"] = 6
            elif reason == "far":
                m[36]["world_x"] = 515
            elif reason == "landed":
                m[31]["mode"] = 2
            elif reason == "duo":
                s["players"][2] = {}
            elif reason == "few":
                c[28]["hp"] = 0
            elif reason == "mixed":
                m[31]["world_y"] = 190
            elif reason == "behind":
                m[30]["world_x"] = 860
            self.assertIsNone(route.walk(2, s, c, m), reason)


class Jiangling(unittest.TestCase):
    def test_zhao_and_zhang_fei_clear_the_lower_left(self):
        s, c, m = clearing()
        self.assertEqual(route.walk(20, s, c, m)[0], LEFT | DOWN)
        c[36].update(role=1, form=1, hp=86)
        s.update(section_signal=4, timer_hint=4)
        m[30]["world_x"] = 506
        self.assertEqual(route.walk(50, s, c, m)[0], LEFT | DOWN)

    def test_wait_for_invisible_foot_soldier(self):
        s, c, m = clearing()
        for x in (0, 415, 447, None):
            with self.subTest(x=x):
                m[30]["world_x"] = x
                self.assertIsNone(route.walk(10, s, c, m))
        c[30]["hp"] = 0
        self.assertEqual(route.walk(11, s, c, m)[0], LEFT | DOWN)

    def test_lower_left_sign_clears_only_a_still_hidden_entry(self):
        s, c, m = clearing()
        s.update(section_signal=4, timer_hint=11)
        c[31] = dict(role=59, form=59, hp=45)
        m[31] = dict(world_x=9, world_y=201, mode=1, vertical_offset=0, attack_group=0)
        cache = route.ClearingExit()
        for f in range(60):
            self.assertIsNone(route.walk(f, s, c, m, cache))
        s["sprites"].append((26, 149, 48, 49, 7, 0, 0x56819A))
        self.assertIsNone(route.walk(60, s, c, m))
        self.assertEqual(route.walk(60, s, c, m, cache)[0], LEFT | DOWN)
        s["sprites"].pop()
        for f in range(61, 171):
            self.assertEqual(route.walk(f, s, c, m, cache)[0], LEFT | DOWN)
        self.assertIsNone(route.walk(171, s, c, m, cache))

    def test_blink_does_not_override_foot_soldiers_or_huang_gai(self):
        for hazard in ("moved", "playing", "visible", "wrong", "other", "waiting", "gap", "hurt", "room"):
            s, c, m = clearing()
            s.update(section_signal=4, timer_hint=9)
            c[31] = dict(role=59, form=59, hp=55)
            m[31] = dict(world_x=10, world_y=208, mode=1, vertical_offset=0, attack_group=0)
            s["sprites"].append((26, 149, 48, 49, 7, 0, 0x56819A))
            cache = route.ClearingExit()
            for f in range(12):
                self.assertIsNone(route.walk(f, s, c, m, cache))
            self.assertEqual(route.walk(12, s, c, m, cache)[0], LEFT | DOWN)
            s["sprites"].pop()
            if hazard == "moved":
                m[31]["world_x"] += 1
            elif hazard == "playing":
                m[31]["mode"] = 2
            elif hazard == "visible":
                s["enemies"].append(dict(slot=4))
            elif hazard == "wrong":
                c[31].update(role=58, form=58)
            elif hazard == "other":
                m[30]["world_x"] = 124
            elif hazard == "waiting":
                s["sprites"].append((284, 82, 112, 65, 25, 1, 0x377402))
            elif hazard == "hurt":
                c[36]["hp"] -= 1
            elif hazard == "room":
                s["section_signal"] = 3
            self.assertIsNone(route.walk(15 if hazard == "gap" else 13, s, c, m, cache), hazard)

    def test_never_leave_while_huang_gai_waits(self):
        s, c, m = clearing()
        s["sprites"].append((284, 82, 112, 65, 25, 1, 0x377402))
        self.assertIsNone(route.walk(11, s, c, m))

    def test_exit_is_for_solo_rescue_only(self):
        for delta in (dict(chapter=4), dict(phase_byte=3), dict(prompt="dialogue"),
                      dict(transition=True), dict(boss={"name": "张辽"}), dict(players={}),
                      dict(players={1: {}, 2: {}}), dict(players={2: {}}), dict(camera={}),
                      dict(camera={"x": 125}), dict(timer_hint=99), dict(timer_hint=None),
                      dict(sprites=[])):
            with self.subTest(delta=delta):
                s, c, m = clearing()
                s.update(delta)
                self.assertIsNone(route.walk(12, s, c, m))

    def test_dead_airborne_busy_and_recruited_generals(self):
        s, c, m = clearing()
        for key, value in (("hp", 0), ("form", 30)):
            original = c[36][key]
            c[36][key] = value
            self.assertIsNone(route.walk(0, s, c, m))
            c[36][key] = original
        for key, value in (("vertical_offset", -8), ("mode", 6)):
            original = m[36][key]
            m[36][key] = value
            self.assertIsNone(route.walk(1, s, c, m))
            m[36][key] = original

    def test_lower_cliff_with_the_long_spear(self):
        for camera_x, hero, weapon, lane, expected in (
                (481, 10, "0x0241", 160, RIGHT | UP), (483, 10, "0x0241", 160, RIGHT | UP),
                (484, 10, "0x0241", 160, None), (483, 1, "0x0241", 160, None),
                (483, 10, "0x0240", 160, None), (483, 10, "0x0241", 149, None)):
            with self.subTest(camera_x=camera_x, hero=hero, weapon=weapon, lane=lane):
                s, c, m = clearing()
                s.update(phase_byte=3, section_signal=5, camera=dict(x=camera_x, y=25), timer_hint=None)
                s["sprites"] = [(512-camera_x, -25, 224, 128, 19, 0, 0x715625)]
                s["players"][1].update(character_id=hero, weapon_id_hint=weapon)
                m[36].update(world_x=895, world_y=lane)
                role = 12 if hero == 10 else 1
                c[36].update(role=role, form=role)
                self.assertEqual((route.walk(10, s, c, m) or (None,))[0], expected)

    def test_cliff_requires_matching_terrain_and_clear_path(self):
        s, c, m = clearing()
        s.update(phase_byte=3, section_signal=4, camera={"x": 416, "y": 23}, timer_hint=None)
        m[36].update(world_x=830, world_y=169)
        self.assertIsNone(route.walk(0, s, c, m))
        s["sprites"] = [(96, -23, 224, 128, 19, 0, 0x715625)]
        self.assertEqual(route.walk(1, s, c, m)[0], RIGHT | UP)
        s["enemies"].append({"slot": 1})
        self.assertIsNone(route.walk(2, s, c, m))

    def test_wide_stride_at_the_right_edge_before_the_last_wave(self):
        s, c, m = clearing()
        s.update(phase_byte=3, section_signal=5, camera={"x": 479, "y": 25}, timer_hint=None)
        s["sprites"] = [(33, -25, 224, 128, 19, 0, 0x715625)]
        m[36].update(world_x=895, world_y=160)
        for role in (0, 11, 3, 14, 13):
            c[36].update(role=role, form=role)
            self.assertEqual(route.walk(1, s, c, m)[0], RIGHT | UP)
        s["enemies"] = [dict(slot=1)]
        self.assertIsNone(route.walk(2, s, c, m))
        s["enemies"] = []
        s["sprites"] = []
        self.assertIsNone(route.walk(3, s, c, m))
        s.update(camera={"x": 480, "y": 25})
        s["sprites"] = [(32, -25, 224, 128, 19, 0, 0x715625)]
        self.assertEqual(route.walk(4, s, c, m)[0], RIGHT | UP)
        s["section_signal"] = 4
        self.assertIsNone(route.walk(5, s, c, m))
        # The ordinary Zhao Yun sample still has room to advance.
        s.update(section_signal=4, camera={"x": 481, "y": 23})
        s["sprites"] = [(31, -23, 224, 128, 19, 0, 0x715625)]
        c[36].update(role=2, form=2)
        self.assertIsNone(route.walk(4, s, c, m))

    def test_blinking_pass_avoid_the_corner_from_both_directions(self):
        s, c, m = clearing()
        s.update(phase_byte=3, section_signal=5, camera={"x": 577, "y": 8}, timer_hint=None)
        s["sprites"] = [(127, 37, 80, 34, 7, 1, 0x568345)]
        m[36].update(world_x=975, world_y=158)
        self.assertEqual(route.walk(20, s, c, m)[0], LEFT | UP)
        # The arrow disappears. The cart still identifies this exit.
        s["sprites"] = [(382, 30, 112, 117, 8, 0, 0x78ED6B)]
        m[36].update(world_x=735, world_y=112)
        self.assertEqual(route.walk(25, s, c, m)[0], RIGHT | UP)
        m[36].update(world_x=780, world_y=107)
        self.assertEqual(route.walk(28, s, c, m)[0], UP)
        m[36].update(world_y=91)
        self.assertEqual(route.walk(42, s, c, m)[0], LEFT | UP)
        m[36].update(world_x=705)
        self.assertEqual(route.walk(50, s, c, m)[0], UP)

    def test_snakes_beyond_the_five_sprite_slots(self):
        s, c, m = cave()
        c[33], c[34] = dict(role=72, hp=10), dict(role=72, hp=2)
        m[33], m[34] = dict(world_x=855, world_y=169), dict(world_x=855, world_y=165)
        self.assertEqual(route.walk(0, s, c, m)[0], LEFT)
        s["sprites"][0] = (280, 87, 144, 74, 0, 1, 0x8F956)
        self.assertEqual(route.walk(1, s, c, m)[0], A)
        m[36]["mode"] = 3
        c[34]["hp"] = 0
        self.assertEqual(route.walk(8, s, c, m)[0], A)
        c[33]["hp"] = 0
        self.assertIsNone(route.walk(9, s, c, m))
        m[36]["mode"] = 2
        self.assertEqual(route.walk(12, s, c, m)[0], LEFT)

    def test_fire_bow_closes_on_last_two_low_snakes_before_time_expires(self):
        s, c, m = cave()
        p = s["players"][1]
        p.update(character_id=12, weapon_id_hint="0x0246")
        s.update(section_signal=7, timer_hint=30, sprites=[(56, 116, 80, 74, 0, 1, 1)])
        c[36].update(role=14, form=14)
        m[36].update(world_x=586, world_y=166)
        for slot, x in ((29, 517), (31, 530), (34, 544)):
            c[slot] = dict(role=72, hp=10)
            m[slot] = dict(world_x=x, world_y=167 if slot == 29 else 239)
        self.assertEqual(route.walk(0, s, c, m)[0], A)
        c[34]["hp"] = 0
        self.assertEqual(route.walk(0, s, c, m)[0], LEFT)
        c[31]["hp"] = 0
        self.assertEqual(route.walk(0, s, c, m)[0], LEFT)
        m[36]["world_x"] = 581
        self.assertEqual(route.walk(0, s, c, m)[0], A)
        m[36]["world_x"] = 586
        for role, portrait, bow in ((14, 12, None), (14, 12, "0x0244"), (3, 3, "0x0246")):
            c[36].update(role=role, form=role)
            p.update(character_id=portrait, weapon_id_hint=bow)
            self.assertEqual(route.walk(0, s, c, m)[0], A)

    def test_only_seek_the_wounded_left_bear_when_its_own_edge_is_visible(self):
        s, c, m = cave()
        bear = (-96, 93, 160, 56, 12, 0, 0x52D68B)
        cue = dict(slot=1, sprite_index=1, shape=bear[-1])
        s.update(section_signal=6, camera={"x": 203, "y": 20}, edge_attacks=[cue])
        s["sprites"].append(bear)
        c[28] = dict(role=67, hp=9)
        m[28] = dict(world_x=179, world_y=170, mode=2)
        m[36].update(world_x=618, world_y=179)
        self.assertEqual(route.walk(1, s, c, m)[0], LEFT)
        for cue2 in ([], [dict(cue, slot=2)], [dict(cue, sprite_index=3)], [dict(cue, shape=1)]):
            self.assertIsNone(route.walk(1, dict(s, edge_attacks=cue2), c, m))
        self.assertIsNone(route.walk(1, dict(s, enemies=[{"slot": 1}]), c, m))
        self.assertIsNone(route.walk(1, dict(s, section_signal=5), c, m))
        c[28]["hp"] = 140
        self.assertIsNone(route.walk(1, s, c, m))
        c[28]["hp"] = 9
        c[29] = dict(role=72, hp=5)
        m[29] = dict(world_x=290, world_y=202, mode=2)
        self.assertIsNone(route.walk(1, s, c, m))
        c[29]["hp"] = 0
        s["camera"]["x"] = 175
        self.assertIsNone(route.walk(1, s, c, m))

    def test_last_bear_knocked_beyond_the_right_bank(self):
        s, c, m = cave()
        s.update(camera={"x": 67, "y": 10})
        c[36].update(role=12, form=12, hp=94)
        c[29] = dict(role=67, hp=75)
        m[29] = dict(world_x=554, world_y=198, mode=2)
        m[36].update(world_x=481, world_y=180)
        self.assertEqual(route.walk(0, s, c, m)[0], DOWN)
        m[36].update(world_y=210)
        self.assertEqual(route.walk(0, s, c, m)[0], UP)
        m[36].update(world_x=465, world_y=194)
        self.assertEqual(route.walk(0, s, c, m)[0], RIGHT)
        m[36]["world_x"] = 481
        m[29]["mode"] = 8
        self.assertEqual(route.walk(0, s, c, m)[0], RIGHT | A)
        self.assertEqual(route.walk(4, s, c, m)[0], RIGHT)
        for tx in (514, 620):
            m[29]["world_x"] = tx
            self.assertIsNone(route.walk(0, s, c, m))
        m[29]["world_x"] = 554
        m[36]["world_x"] = 451
        self.assertIsNone(route.walk(0, s, c, m))
        m[36]["world_x"] = 481
        c[33] = dict(role=67, hp=55)
        m[33] = dict(world_x=302, world_y=174)
        self.assertIsNone(route.walk(0, s, c, m))

    def test_move_around_cart_wheels_before_chasing_snakes(self):
        s, c, m = cave()
        c[34] = dict(role=72, hp=10)
        m[34] = dict(world_x=895, world_y=94)
        self.assertEqual(route.walk(0, s, c, m)[0], LEFT | UP)
        m[34].update(world_x=903, world_y=242)
        self.assertEqual(route.walk(1, s, c, m)[0], LEFT | DOWN)
        c[28], m[28] = dict(role=62, hp=82), dict(world_x=670, world_y=151)
        self.assertIsNone(route.walk(2, s, c, m))

    def test_bear_combat_and_upper_exit_are_different(self):
        s, c, m = cave()
        m[36].update(world_x=119, world_y=143)
        s["camera"]["x"] = 0
        c[29], m[29] = dict(role=67, hp=140), dict(world_x=12, world_y=160)
        self.assertEqual(route.walk(0, s, c, m)[0], RIGHT)
        m[36]["world_x"] = 150
        self.assertIsNone(route.walk(2, s, c, m))
        m[36]["world_x"] = 32
        m[29]["world_y"] = 147
        self.assertIsNone(route.walk(3, s, c, m))
        c[29]["hp"] = 0
        self.assertEqual(route.walk(4, s, c, m)[0], RIGHT | UP)
        m[36].update(world_x=205, world_y=169)
        self.assertEqual(route.walk(5, s, c, m)[0], UP)
        m[36]["world_y"] = 122
        self.assertEqual(route.walk(6, s, c, m)[0], LEFT | UP)

    def test_rolls_use_an_inside_lane_and_release_after_the_wave(self):
        s, c, m = cave()
        s.update(phase_byte=8, section_signal=6, camera={"x": 65, "y": 18})
        m[36].update(world_x=479, world_y=173)
        source = (163, 5, 112, 79, 19, 0, 0x796D43)
        s["sprites"] = [source]
        self.assertIsNone(route.walk(0, s, c, m))
        for shape in (0x796D43, 0x796F70, 0x79719D, 0x7973CA):
            s["sprites"] = [source, (75, 52, 112, 79, 19, 0, shape)]
            self.assertEqual(route.walk(1, s, c, m)[0], UP)
        m[36]["world_y"] = 131
        self.assertEqual(route.walk(2, s, c, m)[0], LEFT | UP)
        m[36].update(world_x=214, world_y=80)
        self.assertEqual(route.walk(3, s, c, m)[0], UP)
        s["sprites"] = [source]
        self.assertIsNone(route.walk(4, s, c, m))

    def test_no_boulder_rule_during_a_duel_or_on_the_next_screen(self):
        s, c, m = cave()
        s.update(phase_byte=8, section_signal=7, camera={"x": 65, "y": 18},
                 sprites=[(75, 52, 112, 79, 19, 0, 0x79719D)])
        m[36].update(world_x=475, world_y=181)
        for delta in (dict(enemies=[{"slot": 1}]), dict(camera={"x": 96}),
                      dict(boss={"name": "夏侯渊"}), dict(prompt="choice"),
                      dict(sprites=[(75, 52, 112, 79, 20, 0, 0x79719D)])):
            with self.subTest(delta=delta):
                self.assertIsNone(route.walk(2, {**s, **delta}, c, m))


if __name__ == "__main__":
    unittest.main()
