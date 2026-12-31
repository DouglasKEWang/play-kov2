"""China 204 Changban captain selection, sword receipt and well approach."""
import struct
import unittest

if __package__:
    from . import kov2_state, solo_changban, solo_equip, solo_sword
    from .pgm import A, D, DOWN, LEFT, RIGHT, UP
else:
    import kov2_state
    import solo_changban
    import solo_equip
    import solo_sword
    from pgm import A, D, DOWN, LEFT, RIGHT, UP


def scene(hero=4):
    role = solo_sword.reactions.PLAYER_ROLES[hero]
    p = dict(character_id=hero, inventory_slot_count=0, item_candidates=[], hp_pixels=88,
             lives_with_current=2, panel_closed=True, position_valid=True, center_x=405, lane_y=170)
    s = dict(chapter=3, chapter_signal=3, phase_byte=1, section_signal=2, pause_combat=False,
             players={1: p}, camera={"x": 1223, "y": 16}, enemies=[dict(slot=1)])
    c = {28: dict(role=60, hp=84), 29: dict(role=56, hp=80), 30: dict(role=56, hp=80),
         36: dict(role=role, form=role, hp=88)}
    m = {i: dict(world_x=x, world_y=y, mode=2, vertical_offset=0)
         for i, x, y in ((28, 1620, 178), (29, 1650, 206), (30, 1653, 217), (36, 1638, 187))}
    return s, c, m, p


def staggered(hero=4):
    s, c, m, p = scene(hero)
    s.update(section_signal=3, timer_hint=70, enemies=[dict(slot=3)], hit_lanes=[],
             drops=[dict(item_id="0x024A", kind="weapon", center_x=369, lane_y=179)])
    s["camera"].update(y=17)
    m[36].update(world_x=1635, world_y=204)
    p.update(center_x=402, lane_y=187)
    for i, dx, dy, state in ((28, 130, -8, 8), (29, 136, -13, 8), (30, -12, -21, 2),
                             (31, 136, 12, 8), (32, 130, 7, 2), (33, 151, -9, 8), (34, 150, -2, 8)):
        c[i] = dict(role=60 if i == 28 else 56, hp=32 if i == 28 else 40)
        m[i] = dict(world_x=1635+dx, world_y=204+dy, mode=state, vertical_offset=0)
    return s, c, m, p


class ExpertPickup(unittest.TestCase):
    def test_follow_ground_not_the_facing_sprite(self):
        s, c, m, p = staggered()
        q = solo_sword.Sword()
        self.assertEqual(q.decide(0, s, c, m, "R")[0], LEFT)
        self.assertEqual(q.drop, 0)
        for frame in range(1, 17):
            p.update(center_x=422 if frame == 5 else 410)
            m[36]["world_x"] = 1635 - 3*max(0, frame-5)
            if frame == 10:
                s["edge_attacks"] = [dict(slot=5)]
                m[28]["mode"] = 2
                m[32]["world_x"] = 1725
            self.assertEqual(q.decide(frame, s, c, m, "R")[0], LEFT if frame < 14 else A if frame % 2 else 0)
        s["edge_attacks"] = [dict(slot=1), dict(slot=2)]
        s["enemies"] = [dict(slot=5)]
        self.assertEqual(q.decide(17, s, c, m, "R")[0], A)
        p.update(item_candidates=[dict(slot=1, id="0x024A", count=1)],
                 inventory_slot_count=1, weapon_id_hint="0x0248")
        self.assertIsNone(q.decide(18, s, c, m, "R"))
        self.assertTrue(q.done)
        self.assertIsNone(q.exchange.used)

    def test_expert_only_requires_a_clear_approach(self):
        for char, mode in ((4, "N"), (13, "R"), (13, "N"), (4, "C")):
            s, c, m, _ = staggered(char)
            self.assertIsNone(solo_sword.Sword().decide(1, s, c, m, mode))
        s, c, m, p = staggered()
        for change in (dict(enemies=[dict(slot=5)]), dict(edge_attacks=[dict(slot=5)]),
                       dict(camera={}), dict(timer_hint=7), dict(section_signal=2),
                       dict(transition=True), dict(boss=True), dict(hit_lanes=[dict(slot=3)]),
                       dict(phase_byte=2), dict(prompt="dialogue"), dict(position_suspended=True)):
            with self.subTest(change=change):
                self.assertIsNone(solo_sword.Sword().decide(1, dict(s, **change), c, m, "R"))
        for change in (dict(panel_closed=False), dict(open_panel="items"), dict(form_hint=26),
                       dict(position_valid=False), dict(lives_with_current=0), dict(pose_hint="hit")):
            player = dict(p, **change)
            self.assertIsNone(solo_sword.Sword().decide(1, dict(s, players={1: player}), c, m, "R"))

    def test_stop_for_an_attacker_missing_foot_or_wrong_formation(self):
        for index, change in ((28, dict(mode=2)), (29, dict(mode=3)), (30, dict(world_y=188)),
                              (32, dict(world_x=1718)), (31, dict(vertical_offset=-4)),
                              (28, dict(world_x=None)), (36, dict(world_y=205)), (36, dict(world_x=1641))):
            with self.subTest(slot=index, change=change):
                s, c, m, _ = staggered()
                m[index].update(change)
                self.assertIsNone(solo_sword.Sword().decide(1, s, c, m, "R"))
        for change in (dict(hp=0), dict(role=53)):
            s, c, m, _ = staggered()
            c[28].update(change)
            self.assertIsNone(solo_sword.Sword().decide(1, s, c, m, "R"))
        s, c, m, _ = staggered()
        for i in (29, 31):
            m[i]["mode"] = 2
        self.assertIsNone(solo_sword.Sword().decide(1, s, c, m, "R"))

    def test_stale_motion_or_edge_never_starts_a_new_approach(self):
        for change in ("pause", "missing_slot", "lost_sword", "in_lane", "no_progress", "timeout"):
            s, c, m, _ = staggered()
            q = solo_sword.Sword()
            self.assertEqual(q.decide(0, s, c, m, "R")[0], LEFT)
            s["edge_attacks"] = [dict(slot=5)]
            if change == "missing_slot":
                s["edge_attacks"] = [dict(slot=8)]
            elif change == "lost_sword":
                s["drops"][0]["center_x"] -= 1
            elif change == "in_lane":
                m[32].update(world_x=1640, world_y=204)
            elif change in ("no_progress", "timeout"):
                if change == "timeout":
                    m[36]["world_x"] = 1605
                for f in range(1, 11 if change == "no_progress" else 45):
                    self.assertIsNotNone(q.decide(f, s, c, m, "R"))
            frame = dict(pause=2, no_progress=11, timeout=45).get(change, 1)
            self.assertIsNone(q.decide(frame, s, c, m, "R"), change)


class ExpertExchange(unittest.TestCase):
    def equipped_scene(self, hero):
        s, c, m, p = scene(hero)
        s.update(section_signal=3, enemies=[])
        for i in (28, 29, 30):
            c[i]["hp"] = 0
        p.update(item_candidates=[dict(slot=1, id="0x024A", count=1)], inventory_slot_count=1,
                 selected_slot=1, hud_item_id="0x024A", hud_item_count=1, weapon_id_hint="0x0248")
        return s, c, m, p

    def test_one_frame_interrupt_does_not_count_previous_quiet_frame(self):
        q = solo_sword.Sword()
        s, c, m, _ = self.equipped_scene(4)
        self.assertEqual(q.decide(0, s, c, m, "R")[0], 0)
        s["edge_attacks"] = [dict(slot=1)]
        self.assertIsNone(q.decide(1, s, c, m, "R"))
        s["edge_attacks"] = []
        for f in range(2, 8):
            self.assertIsNone(q.decide(f, s, c, m, "R"))
            self.assertEqual(q.exchange.attempts, 1)
        self.assertEqual(q.decide(8, s, c, m, "R")[0], 0)
        self.assertEqual(q.exchange.attempts, 2)

    def test_reserve_last_try_when_a_guard_flashes_at_the_edge(self):
        q = solo_sword.Sword()
        s, c, m, p = self.equipped_scene(4)
        self.assertEqual(q.decide(0, s, c, m, "R")[0], 0)
        self.assertEqual(q.exchange.attempts, 1)
        for f in range(1, 12):
            s["edge_attacks"] = [dict(slot=1)] if f in (1, 4, 11) else []
            self.assertIsNone(q.decide(f, s, c, m, "R"))
            self.assertEqual(q.exchange.attempts, 1)
        s["edge_attacks"] = []
        for f in range(12, 18):
            self.assertIsNone(q.decide(f, s, c, m, "R"))
        self.assertEqual(q.decide(18, s, c, m, "R")[0], 0)
        self.assertEqual(q.exchange.attempts, 2)
        sent = []
        for f in range(19, 30):
            if f == 26:
                p.update(hud_item_id="0x0248", weapon_id_hint="0x024A")
                p["item_candidates"][0]["id"] = "0x0248"
            a = q.decide(f, s, c, m, "R")
            if a and a[0]:
                sent.append(a[0])
        self.assertEqual(sent, [D])
        self.assertEqual(q.exchange.swapped, 26)
        self.assertIsNone(q.exchange.dropped)

    def test_expert_jin_uses_seven_clear_frames_after_four_frame_gaps(self):
        # The last defeated guard flashed on and off every four frames.
        q = solo_sword.Sword()
        s, c, m, p = self.equipped_scene(13)
        s.update(section_signal=4)
        for f in range(54):
            s["enemies"] = [dict(slot=3)] if f < 48 and f % 8 >= 4 else []
            act = q.decide(f, s, c, m, "R")
            if f >= 4:
                self.assertIsNone(act, f)
            self.assertEqual(q.exchange.attempts, 1)
        self.assertEqual(q.decide(54, s, c, m, "R")[0], 0)
        self.assertEqual(q.exchange.attempts, 2)

    def test_leave_normal_timing_unchanged(self):
        for hero, mode in ((4, "N"), (13, "N")):
            q = solo_sword.Sword()
            s, c, m, p = self.equipped_scene(hero)
            self.assertEqual(q.decide(0, s, c, m, mode)[0], 0)
            s["edge_attacks"] = [dict(slot=2)]
            self.assertIsNone(q.decide(1, s, c, m, mode))
            s["edge_attacks"] = []
            self.assertEqual(q.decide(2, s, c, m, mode)[0], 0)
            self.assertEqual(q.exchange.attempts, 2)


class ExpertWell(unittest.TestCase):
    def late(self, hero=13):
        s, c, m, p = ExpertExchange().equipped_scene(hero)
        s.update(section_signal=4, timer_hint=49, hit_lanes=[], well={}, edge_attacks=[dict(slot=4)])
        c[31] = dict(role=56, hp=0)
        c[32] = dict(role=56, hp=21)
        m[32] = dict(world_x=1180, world_y=233, mode=2, vertical_offset=0, attack_group=0)
        m[36].update(world_x=1543, world_y=197)
        return solo_changban.Changban(), s, c, m, p

    def test_late_well_skirting_the_low_wall_before_dialogue(self):
        q, s, c, m, p = self.late()
        s["hit_lanes"] = [dict(world_y=197, seat_candidate=1)]
        self.assertEqual(q.decide(0, s, c, m, mode="R")[0], LEFT)
        s.update(hit_lanes=[], enemies=[dict(slot=3)])
        self.assertEqual(q.decide(1, s, c, m, mode="R")[0], RIGHT | DOWN)
        p.update(weapon_id_hint="0x024A", hud_item_id="0x0248")
        p["item_candidates"][0]["id"] = "0x0248"
        m[36].update(world_x=1851, world_y=201)
        s["camera"].update(x=1435)
        self.assertEqual(q.decide(2, s, c, m, mode="R")[0], RIGHT)
        s.update(prompt="dialogue")
        self.assertIsNone(q.decide(3, s, c, m, mode="R"))
        s.update(prompt=None)
        self.assertEqual(q.decide(4, s, c, m, mode="R")[0], LEFT)

    def test_do_not_turn_back_after_well_contact(self):
        for event in ("dialogue", "past", "child"):
            q, s, c, m, p = self.late()
            s["section_signal"] = 3
            if event == "dialogue":
                s.update(prompt="dialogue")
            elif event == "past":
                m[36].update(world_x=1975)
            else:
                s["well"] = dict(adou=dict(position_valid=True))
            q.decide(0, s, c, m, mode="R")
            s.update(section_signal=4, prompt=None, well={})
            m[36].update(world_x=1543)
            self.assertEqual(q.decide(1, s, c, m, mode="R")[0], LEFT, event)

    def test_only_approach_a_clear_unvisited_well_in_expert_jin(self):
        for change in ("other", "normal", "active", "attack", "height", "visible", "second",
                       "bad_edge", "wrong_role", "near", "rim", "late", "guard", "no_sword"):
            q, s, c, m, p = self.late(4 if change == "other" else 13)
            if change == "active":
                m[32].update(mode=3)
            elif change == "attack":
                m[32].update(attack_group=1)
            elif change == "height":
                m[32].update(vertical_offset=-2)
            elif change == "visible":
                s["enemies"] = [dict(slot=5)]
            elif change == "second":
                c[28]["hp"] = 1
            elif change == "bad_edge":
                s["edge_attacks"] = [dict(slot=5)]
            elif change == "wrong_role":
                c[32]["role"] = 58
            elif change == "near":
                m[32]["world_x"] = 1200
            elif change == "rim":
                s["well"] = dict(rim=dict(world_x=1962))
            elif change == "late":
                s["timer_hint"] = 7
            elif change == "no_sword":
                p.update(item_candidates=[], inventory_slot_count=0)
            act = q.decide(0, s, c, m, mode="N" if change == "normal" else "R", guarded=change == "guard")
            self.assertFalse(act and act[0] & RIGHT, change)

    def test_stop_the_late_return_on_contact_or_movement(self):
        for change in ("clear", "no_visit", "boss", "moving", "group", "visible", "edge", "lane", "time"):
            q, s, c, m, p = self.late()
            if change != "no_visit":
                q.decide(0, s, c, m, mode="R")
            s.update(prompt="dialogue")
            q.decide(1, s, c, m, mode="R")
            s.update(prompt=None)
            q.decide(2, s, c, m, mode="R")
            p.update(weapon_id_hint="0x024A", hud_item_id="0x0248")
            p["item_candidates"][0]["id"] = "0x0248"
            s.update(section_signal=5, edge_attacks=[], timer_hint=6)
            s["camera"].update(x=1363)
            for i, x, hp in ((31, 1310, 55), (32, 1867, 17)):
                c[i] = dict(role=58, hp=hp)
                m[i] = dict(world_x=x, world_y=208, mode=2, attack_group=0, vertical_offset=0)
            if change == "boss":
                c[28] = dict(role=32, hp=704)
            elif change == "moving":
                m[31]["mode"] = 3
            elif change == "group":
                m[31]["attack_group"] = 2
            elif change == "visible":
                s["enemies"] = [dict(slot=4)]
            elif change == "edge":
                s["edge_attacks"] = [dict(slot=4)]
            elif change == "lane":
                s["hit_lanes"] = [dict(world_y=208)]
            elif change == "time":
                s["timer_hint"] = 98
            act = q.decide(3, s, c, m, mode="R")
            self.assertEqual(bool(act and act[0] == LEFT), change == "clear", change)


class SwordTest(unittest.TestCase):
    def test_jin_can_pick_before_distant_guards_return_but_not_change_weapons(self):
        s, c, m, p = scene(13)
        s.update(section_signal=3, timer_hint=65, enemies=[dict(slot=1), dict(slot=2)],
                 drops=[dict(item_id="0x024A", kind="weapon", center_x=404, lane_y=208)])
        p.update(center_x=390, lane_y=180)
        m[36].update(world_x=1623, world_y=205)
        m[28].update(world_x=1336, world_y=241)
        m[29].update(world_x=1478, world_y=233)
        m[30].update(world_x=1776, world_y=217, mode=8)
        q = solo_sword.Sword()
        self.assertEqual(q.decide(1, s, c, m, "N")[0], RIGHT | DOWN)
        p.update(center_x=396, lane_y=202)
        self.assertEqual(q.decide(3, s, c, m, "N")[0], A)
        self.assertFalse(q.done)
        for reason in ("alert", "close", "arrow", "missing", "crossing", "time", "lane", "guard"):
            s["edge_attacks"] = [dict(slot=1)] if reason == "alert" else []
            m[29].update(world_x=1500 if reason == "close" else 1478)
            m[28].update(mode=3 if reason == "arrow" else 2)
            m[30].update(world_x=None if reason == "missing" else 1776)
            s.update(section_signal=2 if reason == "crossing" else 3, timer_hint=7 if reason == "time" else 65)
            p.update(lane_y=170 if reason == "lane" else 202)
            self.assertIsNone(q.decide(5, s, c, m, "N", reason == "guard"), reason)
        p.update(item_candidates=[dict(slot=1, id="0x024A", count=1)], inventory_slot_count=1,
                 weapon_id_hint="0x0248", selected_slot=1, hud_item_id="0x024A", hud_item_count=1)
        s["drops"] = []
        self.assertIsNone(q.decide(6, s, c, m, "N"))
        self.assertIsNone(q.exchange.used)

    def test_close_jin_uses_one_turn_tap_without_changing_ordinary_ma_chao(self):
        for char, gap, hold in ((13, 19, 1), (13, -19, 1), (13, 45, 2), (4, 19, 2)):
            s, c, m, _ = scene(char)
            m[28].update(world_x=1620, world_y=233)
            m[36].update(world_x=1620+gap, world_y=225)
            s["section_signal"] = 3
            side = LEFT if gap > 0 else RIGHT
            q = solo_sword.Sword()
            keys = [q.decide(f, s, c, m, "N")[0] for f in range(hold+8)]
            self.assertEqual(keys, [side]*hold + [DOWN]*3 + [DOWN | side]*3 + [side | A]*2)
            c[28]["hp"] = 74
            self.assertIsNone(q.decide(hold+8, s, c, m, "N"))
            self.assertIsNone(q.cast)
            self.assertFalse(q.done)

    def test_measured_sword_tags_and_spare_must_agree(self):
        for hero, standard, new in ((4, 0x3870C0, 0x387140), (13, 0x38B280, 0x38B340)):
            def check(tag, *codes, count=1, seat=0, char=hero, owner=None, count_delta=0):
                ram = bytearray(0x20000)
                struct.pack_into(">IIHH", ram, 0xDB86 + seat*32, tag, 0xA00000 + 64*seat,
                                 2, 0x200+seat if owner is None else owner)
                ram[0x11534 + 0x12E*seat] = len(codes) + count_delta
                rows = [dict(id=code, count=count) for code in codes]
                return kov2_state._weapon_id_hint(ram, seat, char, rows, {}, [])
            self.assertEqual(check(standard, "0x022A", "0x024A"), "0x0248")
            self.assertEqual(check(new, "0x0248"), "0x024A")
            for wrong in (None, 0, 2):
                self.assertIsNone(check(new, "0x0248", count=wrong))
            self.assertIsNone(check(new, "0x0248", count_delta=1))
            self.assertIsNone(check(new, "0x0248", seat=1))
            self.assertIsNone(check(new, "0x0248", owner=0x201))
            self.assertIsNone(check(new, "0x0248", char=17-hero))
            self.assertIsNone(check(new, "0x024A"))
            self.assertIsNone(check(new, "0x0248", "0x0249"))
            self.assertIsNone(check(new))
        self.assertIsNone(check(0x38B300, "0x0248", char=13))
        self.assertEqual(check(0x38B300, "0x0248", seat=1, char=13), "0x024B")

    def test_captain_health_is_specific_to_difficulty(self):
        for hero in (4, 13):
            for mode, maximum in (("N", 84), ("R", 109)):
                for hp in (59, 77, 83, 84, 85, 108, 109, 110):
                    with self.subTest(hero=hero, mode=mode, hp=hp):
                        s, c, m, _ = scene(hero)
                        c[28]["hp"] = hp
                        expected = 28 if hp == maximum else None
                        self.assertEqual(solo_sword.captain(s, c, m, mode), expected)
                        action = solo_sword.Sword().decide(8, s, c, m, mode)
                        self.assertEqual(action is not None, hp == maximum)

    def test_expert_captain_still_needs_guards_a_visible_slot_and_ground(self):
        for change in ("guard", "hidden", "other", "entry", "air", "duplicate", "interrupted"):
            with self.subTest(change=change):
                s, c, m, _ = scene()
                c[28]["hp"] = 109
                q = solo_sword.Sword()
                if change == "guard":
                    c[29]["hp"] = 0
                elif change == "hidden":
                    s["enemies"] = []
                elif change == "other":
                    s["enemies"] = [dict(slot=2)]
                elif change == "entry":
                    m[28]["mode"] = 1
                elif change == "air":
                    m[28]["vertical_offset"] = -30
                elif change == "duplicate":
                    c[31] = c[28].copy()
                    m[31] = m[28].copy()
                else:
                    self.assertEqual(q.decide(8, s, c, m, "R")[0], LEFT)
                    c[28]["hp"] = 84
                self.assertIsNone(q.decide(9, s, c, m, "R"))
                self.assertIsNone(q.cast)

    def test_expert_changban_mode_reaches_ma_chao_sword_controller(self):
        for hero in (4, 13):
            s, c, m, _ = scene(hero)
            c[28]["hp"] = 109
            default = solo_changban.Changban()
            default.decide(2, s, c, m, mode="R")
            self.assertIsNone(getattr(default, "sword", None))
            ai = solo_changban.Changban(weapon_goal=solo_sword.NEW)
            action = ai.decide(2, s, c, m, mode="R")
            self.assertEqual(action, (LEFT, "面向弓兵队长"))
            self.assertFalse(ai.sword.done)

    def test_route_and_eligibility_require_the_captain_and_heavy_infantry(self):
        for hero in range(18):
            s, c, m, p = scene(hero)
            if hero in (4, 13):
                self.assertEqual(solo_changban._choice(p, 88)[0], A)
                self.assertEqual(solo_equip.PAIRS[hero], ("0x0248", "0x024A"))
                self.assertFalse(solo_equip.live_pack.replaceable(hero, *solo_equip.PAIRS[hero]))
            for mode in ("N", "R", "C"):
                c[28]["hp"] = 109 if mode == "R" else 84
                choice = solo_sword.Sword().decide(2, s, c, m, mode)
                self.assertEqual(choice is not None, hero in (4, 13) and mode in ("N", "R"))
        for reason in ("ordinary", "lone", "hidden", "guarded", "wrong_role", "ally",
                       "full", "unread", "other", "earlier", "air", "entry", "stale"):
            s, c, m, p = scene()
            if reason == "ordinary":
                c[28]["hp"] = 59
            elif reason == "lone":
                c[29]["hp"] = 0
            elif reason == "hidden":
                s["enemies"] = []
            elif reason == "wrong_role":
                c[36]["role"] = 15
            elif reason == "ally":
                c[36]["form"] = 26
            elif reason == "full":
                p.update(inventory_slot_count=8, item_candidates=[
                    dict(slot=i, id=f"0x022{i}", count=1) for i in range(1, 9)])
            elif reason == "unread":
                p.pop("inventory_slot_count")
            elif reason == "other":
                s["players"][2] = p.copy()
            elif reason == "earlier":
                s["section_signal"] = 1
            elif reason == "air":
                m[36]["vertical_offset"] = -22
            elif reason == "entry":
                m[28]["mode"] = 1
            elif reason == "stale":
                m[28]["world_x"] = 40
            self.assertIsNone(solo_sword.Sword().decide(3, s, c, m, "N", reason == "guarded"), reason)

    def test_align_mirror_slide_and_yield_to_the_normal_chain(self):
        s, c, m, p = scene()
        ai = solo_changban.Changban(weapon_goal=solo_sword.NEW)
        m[36]["world_y"] = 193
        self.assertEqual(ai.decide(0, s, c, m)[0], UP)
        m[36]["world_y"] = 187
        s["enemies"].extend([dict(slot=2), dict(slot=3)])
        self.assertIsNone(ai.decide(1, s, c, m))
        m[29]["world_y"] = 187
        keys = [ai.decide(f, s, c, m)[0] for f in range(2, 10)]
        m[36]["world_x"] = 1619
        keys += [ai.decide(f, s, c, m)[0] for f in range(10, 12)]
        self.assertEqual(keys, [LEFT]*2 + [DOWN]*3 + [DOWN | LEFT]*3 + [LEFT | A]*2)
        for f in range(12, 15):
            ai.decide(f, s, c, m)
        self.assertIsNone(ai.decide(15, s, c, m, guarded=True))
        self.assertIsNone(ai.sword.cast)
        self.assertEqual(ai.decide(16, s, c, m)[0], RIGHT)

    def test_receipt_requires_slot_and_hand_and_never_discards_the_long_sword(self):
        for hero in (4, 13):
            s, c, m, p = scene(hero)
            ai = solo_changban.Changban(weapon_goal=solo_sword.NEW)
            s.update(section_signal=3, drops=[dict(item_id="0x024A", kind="weapon",
                                                  center_x=405, lane_y=170)])
            self.assertIsNone(ai.decide(0, s, c, m))
            s["enemies"] = []
            self.assertEqual(ai.decide(1, s, c, m)[0], A)
            self.assertFalse(ai.sword.done)
            s["drops"] = []
            p.update(item_candidates=[dict(slot=1, id="0x024A", count=1)], inventory_slot_count=1,
                     selected_slot=1, hud_item_id="0x024A", hud_item_count=1)
            self.assertIsNone(ai.decide(2, s, c, m))
            self.assertTrue(ai.sword.done)
            p["weapon_id_hint"] = "0x0248"
            self.assertIsNone(ai.decide(3, s, c, m))
            for i in (28, 29, 30):
                c[i]["hp"] = 0
            sent = []
            for f in range(4, 46):
                if f == 20:
                    p.update(hud_item_id="0x0248", weapon_id_hint="0x024A")
                    p["item_candidates"][0]["id"] = "0x0248"
                action = ai.decide(f, s, c, m)
                if action and action[0]:
                    sent.append(action[0])
            self.assertEqual(sent, [D])
            self.assertEqual(ai.sword.exchange.swapped, 20)
            self.assertIsNone(ai.sword.exchange.dropped)

    def test_well_wall_requires_sustained_block_and_no_well_route(self):
        for hero in (4, 13, 0, 5, 7, 14, 16):
            s, c, m, p = scene(hero)
            ai = solo_changban.Changban()
            s.update(section_signal=3, enemies=[], camera={"x": 1456, "y": 16},
                     well={"rim": dict(world_x=1962, world_y=180, position_valid=False)})
            m[36].update(world_x=1871, world_y=190)
            for f in range(120):
                self.assertIsNone(ai.decide(f, s, c, m))
            key = ai.decide(120, s, c, m)
            self.assertEqual(key and key[0], None if hero in (5, 7, 14, 16) else RIGHT | DOWN)
            m[36]["world_y"] = 200
            self.assertIsNone(ai.decide(121, s, c, m))
            m[36]["world_y"] = 190
            self.assertIsNone(ai.decide(122, s, c, m))


if __name__ == "__main__":
    unittest.main()
