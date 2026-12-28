"""Small state-conditioned adjustments, bounded inputs and confirmed identities."""
import unittest
import json
from unittest.mock import patch
if __package__:
    from . import solo_counsel as choice, solo_mount as mount, reactions
    from .test_live_chain import scene
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP, COIN, START
else:
    import solo_counsel as choice
    import solo_mount as mount
    import reactions
    from test_live_chain import scene
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP, COIN, START


class TestStairContacts(unittest.TestCase):
    def test_only_legacy_stairs_can_ignore_unchanged_soldiers_from_the_corridor(self):
        for portrait, role in ((5, 5), (14, 16)):
            p = dict(character_id=portrait, weapon_id_hint="0x0262", lives_with_current=2)
            s = dict(chapter_signal=7, phase_byte=1, players={1: p})
            c = {36: dict(role=role, form=role, hp=64)}
            c.update({i: dict(hp=12, role=r) for i, r in ((32, 70), (33, 60), (34, 56))})
            m = {i: dict(world_x=i*50, world_y=221, mode=2) for i in c}
            ai = choice.Counsel()
            self.assertIs(ai.stair_actors(s, c, m), c)
            self.assertIsNone(ai.room_slots)
            s["phase_byte"] = 3
            self.assertIs(choice.Counsel().stair_actors(s, c, m), c)
            self.assertEqual(set(ai.stair_actors(s, c, m)), {33, 36})
            self.assertIs(ai._actors(s, c, m), c)
            m[32]["world_y"] += 1
            self.assertEqual(set(ai.stair_actors(s, c, m)), {32, 33, 36})
            s["enemies"] = [dict(slot=7)]
            self.assertIs(ai.stair_actors(s, c, m), c)
            s["enemies"] = []
            self.assertIs(ai.stair_actors(s, c, m), c)

    def test_stairs_preserve_other_weapons_and_team_members(self):
        for mode, weapon, seats in (("R", "0x0262", 1), ("N", "0x024C", 1), ("N", "0x0262", 2)):
            p = dict(character_id=14, weapon_id_hint=weapon, lives_with_current=2)
            s = dict(chapter_signal=7, phase_byte=2, players={i+1: p for i in range(seats)})
            c = {36: dict(role=16, form=16, hp=64), 34: dict(role=56, hp=14)}
            m = {34: dict(world_x=1700, world_y=220, mode=2)}
            ai = choice.Counsel(mode)
            self.assertIs(ai.stair_actors(s, c, m), c)
            s["phase_byte"] = 3
            self.assertIs(ai.stair_actors(s, c, m), c)


class TestDiaoEvasion(unittest.TestCase):
    def test_b_then_release_to_direction_after_observed_lift(self):
        for role in (6, 17):
            for lift in (7, 8):
                for name, turn in ((choice.LEAP_IN, RIGHT), (choice.LEAP_OUT, LEFT)):
                    ai = choice.Counsel()
                    ai.lifted = None
                    p = {"gauge_full": 1, "panel_closed": True}
                    m = {36: {"mode": 2}}
                    keys = []
                    for t in range(32):
                        m[36]["vertical_offset"] = 0 if t < lift else -79
                        keys.append(ai._evasion(name, t, RIGHT, role, 1, {}, p, m))
                    self.assertEqual(keys[:8], [0]*5 + [B]*3)
                    self.assertEqual(keys[lift+21:lift+24], [B, turn, None])
                    self.assertFalse(any((key or 0) & B and key != B for key in keys))
                    p["gauge_full"] = 0
                    self.assertIsNone(ai._evasion(name, lift+21, RIGHT, role, 1, {}, p, m))

    def test_no_second_b_if_grounded_or_wrong_character(self):
        ai = choice.Counsel()
        ai.lifted = None
        p = {"gauge_full": 1, "panel_closed": True}
        m = {36: {"mode": 2, "vertical_offset": 0}}
        for t in (8, 28, 29):
            self.assertIsNone(ai._evasion(choice.LEAP_IN, t, LEFT, 6, 1, {}, p, m))
        for name in choice.DIAO_EVASION:
            self.assertIsNone(choice.option(name, 5, LEFT, 2))
        self.assertEqual([choice.option(choice.TUCK, i, LEFT, 17) for i in range(9)],
                         [0]*5 + [LEFT | B]*3 + [None])


class Choices(unittest.TestCase):
    def archer(self, name, gap=149):
        s, c, m, p, e = scene(14, gap=gap, target=39)
        p.update(weapon_id_hint="0x0246", panel_closed=True)
        c[28]["hp"] = 1056
        e["is_boss"] = True
        s.update(chapter=5, chapter_signal=5, phase_byte=0, section_signal=0,
                 boss=dict(name="徐晃", hp_pixels=1056, slot=1), pause_combat=False)
        key = choice.observed(s, c, m, pose=True)
        pilot = choice.Counsel()
        pilot.owner, pilot.lookup = 14, {key: name}
        return pilot, s, c, m, p

    def test_pursuit_follows_only_an_actual_hit_on_the_same_target(self):
        for hit in (True, False):
            pilot, s, c, m, p = self.archer(choice.PURSUIT)
            keys = []
            for i in range(13):
                keys.append(pilot.decide(i, s, c, m)[0])
                m[36]["mode"] = 6
            self.assertEqual(keys, [A, A, 0, 0] + [DOWN]*3 + [DOWN | RIGHT]*3 + [RIGHT | A]*3)
            if hit:
                s["boss"]["hp_pixels"] = c[28]["hp"] = 1051
                m[28]["mode"] = 8
                self.assertEqual(pilot.decide(13, s, c, m)[0], DOWN)
                m[28]["world_x"] = m[36]["world_x"]-1
                self.assertIsNone(pilot.decide(14, s, c, m))
            else:
                self.assertIsNone(pilot.decide(13, s, c, m))

    def test_bow_stops_if_target_retires_or_the_actor_changes(self):
        for branch in ("leave", "hurt", "weapon", "turn", "missing", "panel", "slot", "second"):
            pilot, s, c, m, p = self.archer(choice.VOLLEY, gap=48)
            self.assertEqual(pilot.decide(0, s, c, m)[0], RIGHT | A)
            if branch == "leave":
                m[28]["mode"] = 1
            elif branch == "hurt":
                c[36]["hp"] -= 1
            elif branch == "weapon":
                p["weapon_id_hint"] = "0x0244"
            elif branch == "turn":
                s["sprites"][0][5] = 1
            elif branch == "missing":
                s["sprites"] = []
            elif branch == "panel":
                p["open_panel"] = "items"
            elif branch == "slot":
                s["boss"]["slot"] = 2
            else:
                s["players"][2] = {}
            self.assertIsNone(pilot.decide(1, s, c, m), branch)

    def test_bow_requires_visible_officer_in_front_and_no_protected_target(self):
        pilot, s, c, m, p = self.archer(choice.PURSUIT)
        self.assertIsNone(pilot.decide(0, s, c, m, hold_fire=True))
        c[29], m[29] = dict(role=48, hp=8), dict(m[28], world_x=213)
        self.assertIsNone(pilot.begin(choice.PURSUIT, 1, s, c, m))
        del c[29]
        m[28]["vertical_offset"] = -24
        self.assertIsNone(pilot.begin(choice.VOLLEY, 2, s, c, m))
        m[28]["vertical_offset"] = 0
        s["sprites"][0][5] = 1
        self.assertIsNone(pilot.begin(choice.VOLLEY, 3, s, c, m))
        for name in choice.ARCHERY:
            self.assertIsNone(choice.option(name, 0, LEFT, 3))
            self.assertIsNone(choice.option(name, 0, 0, 14))

    def test_crane_jump_counts_wing_cycles_only_in_a_matching_hover(self):
        s, c, m, p, e = scene(8, gap=52, target=44)
        p.update(weapon_id_hint="0x0253")
        s.update(chapter=6, chapter_signal=6, phase_byte=2, section_signal=7,
                 boss=dict(name="左慈", slot=1, hp_pixels=69))
        m[28].update(vertical_offset=-85, mode=3)
        c[28]["hp"] = 69
        e.update(is_boss=True, palette=13)
        key = choice.observed(s, c, m, pose=True)
        pilot = choice.Counsel()
        pilot.owner, pilot.lookup = 8, {key: "展翅前跳"}

        def wings(frame, shape):
            e["shape"] = shape
            return pilot.decide(frame, s, c, m)

        # Three frames of the same pose are not three wing openings.
        for f, pose in enumerate([0x455DEF, 0x4563BD, 0x4563BD, 0x4563BD, 0x455DEF, 0x4563BD]):
            self.assertIsNone(wings(f, pose))
        # Losing the boss, skipping an observation or changing lanes resets the count.
        e["slot"] = 2
        self.assertIsNone(wings(6, 0x455DEF))
        e["slot"] = 1
        self.assertIsNone(wings(7, 0x4563BD))
        self.assertIsNone(wings(8, 0x455DEF))
        self.assertIsNone(wings(9, 0x4563BD))
        m[28]["world_y"] += 1
        self.assertIsNone(wings(10, 0x455DEF))
        m[28]["world_y"] -= 1
        self.assertIsNone(wings(11, 0x4563BD))
        for i in range(3):
            self.assertIsNone(wings(20+3*i, 0x455833))
            self.assertIsNone(wings(21+3*i, 0x455DEF))
            out = wings(22+3*i, 0x4563BD)
            if i < 2:
                self.assertIsNone(out)
        self.assertEqual(out, (0, "展翅前跳"))
        self.assertEqual(pilot.uses, 1)
        for age in range(30):
            self.assertEqual(choice.option("展翅前跳", age, RIGHT, 8),
                             choice.option("前跳", age, RIGHT, 8))

    def test_special_opening_is_not_a_hit_count(self):
        s, c, m, p, e = scene(13, gap=80, target=32)
        p["gauge_full"] = 2
        s["boss"] = {"name": "张郃"}
        pole = choice.observed(s, c, m, pose=True)
        self.assertTrue(choice.direct_window(13, pole))
        for i, value in ((10, 400), (10, -80), (11, 48), (12, 59), (14, 0), (15, 0), (16, -19)):
            off = list(pole)
            off[i] = value
            self.assertFalse(choice.direct_window(13, off))
        self.assertFalse(choice.direct_window(13, pole[:15]))
        hint = choice.Counsel()
        self.assertIsNotNone(hint.begin("首领技", 32, s, c, m))
        m[28]["world_y"] += 48
        self.assertIsNotNone(hint.begin("首领技", 120, s, c, m))
        self.assertEqual(hint.cast_choices, dict(aligned=1, other=1))
        p["gauge_full"] = 0
        self.assertIsNone(hint.begin("首领技", 150, s, c, m))
        self.assertEqual(sum(hint.cast_choices.values()), 2)

    def test_no_move_can_continue_or_run_forever(self):
        for role in set(reactions.PLAYER_ROLES) | set(mount.ALLIES):
            for name in choice.MOVES:
                keys = [choice.option(name, i, LEFT, role) for i in range(32)]
                self.assertIsNone(keys[-1], (role, name))
                self.assertFalse(any((key or 0) & (START | COIN | D) for key in keys))

    def test_bad_or_conflicting_rows_cannot_redirect_a_decision(self):
        s, c, m, p, e = scene(5, target=42)
        key = list(choice.observed(s, c, m))
        row = key+["前挡"]
        valid = dict(role=5, mode="N", choices=[row])
        for invalid in ([], {}, dict(valid, choices=None), dict(valid, choices=""),
                        dict(valid, mode="R"), dict(valid, role=16), dict(valid, role=5.0),
                        dict(valid, choices=[["1"]+row[1:]]),
                        dict(valid, choices=[row[:8]+["unknown"]+row[9:]]),
                        dict(valid, choices=[key+["投币"]]),
                        dict(valid, choices=[row, key+["退让"]]),
                        dict(valid, choices=[row[:-1]]), dict(valid, choices=[[{}]+row[1:]])):
            with patch.object(choice.Path, "is_file", return_value=True), \
                    patch.object(choice.Path, "read_text", return_value=json.dumps(invalid)):
                with self.assertRaises(ValueError):
                    choice.Counsel().read(5)

    def test_storm_realigns_only_if_the_target_is_on_the_lower_lane(self):
        s, c, m, p, _ = scene(2, gap=89, target=44)
        s.update(chapter=6, chapter_signal=6, phase_byte=2, section_signal=6,
                 boss=dict(name="左慈", hp_pixels=470, slot=1))
        c[28].update(hp=470)
        m[36].update(world_x=1480, world_y=170)
        m[28].update(world_x=1568, world_y=198, vertical_offset=-85, mode=2)
        pilot = choice.Counsel()
        key = choice.observed(s, c, m, pose=True)
        pilot.owner, pilot.lookup = 2, {key: choice.FOLLOW}
        self.assertEqual([pilot.decide(i, s, c, m)[0] for i in range(8)], [LEFT]+[0]*6+[DOWN])
        m[36].update(world_y=206)
        self.assertIsNone(pilot.decide(8, s, c, m))
        m[36].update(world_y=170)
        m[28].update(world_y=171)
        pilot.sample = choice.observed(s, c, m, pose=True)
        self.assertIsNone(pilot.begin(choice.FOLLOW, 12, s, c, m))

    def test_storm_tap_lasts_one_frame_and_releases_after_a_hit(self):
        for role in (1, 9, 16, 20):
            s, c, m, p, _ = scene(role, gap=13, target=44)
            s.update(chapter=6, chapter_signal=6, phase_byte=2, section_signal=6,
                     boss=dict(name="左慈", hp_pixels=645, slot=1))
            p.update(position_valid=True, lives_with_current=2)
            c[28].update(role=44, hp=645, form=44)
            m[36].update(world_x=1481, world_y=158)
            m[28].update(mode=3, vertical_offset=-79, world_x=1494, world_y=152)
            key = choice.observed(s, c, m, pose=True)
            pilot = choice.Counsel()
            pilot.owner, pilot.lookup = role, {key: choice.STORM}
            self.assertEqual(pilot.decide(1, s, c, m), (LEFT, choice.STORM))
            for x, y, direction in ((1345, 169, RIGHT), (1410, 174, UP), (1480, 174, None),
                                     (1479, 162, LEFT), (1479, 174, None), (1481, 180, None), (1483, 170, None), (1450, 155, None)):
                self.assertEqual(choice.storm_tap(key[:3] + (x, y) + key[5:]), direction)
            m[28]["world_x"] += 8
            self.assertEqual(pilot.decide(2, s, c, m), (0, choice.STORM))
            c[28]["hp"] -= 101
            self.assertIsNone(pilot.decide(3, s, c, m))
            self.assertIsNone(pilot.current)
            pilot.sample = key
            self.assertIsNone(pilot.begin(choice.STORM, 8, s, c, m))
            c[28]["hp"] = 645
            s["phase_byte"] = 8
            self.assertIsNone(pilot.begin(choice.STORM, 9, s, c, m))
            self.assertEqual([choice.option(choice.STORM, a, LEFT, role) for a in range(15)],
                             [LEFT] + [0]*13 + [None])

    def test_sun_meter_move_needs_a_confirmed_airborne_crane_and_the_spear(self):
        for role, move in choice.CRANE.items():
            s, c, m, p, _ = scene(role, gap=56, target=44)
            s.update(chapter=6, chapter_signal=6, phase_byte=2, section_signal=6,
                     boss=dict(name="左慈", slot=1, hp_pixels=450))
            p.update(lives_with_current=2, weapon_id_hint="0x0254", gauge_full=1)
            c[28].update(role=44, hp=450, form=44)
            m[28].update(mode=2, vertical_offset=-85)
            h = choice.Counsel()
            h.sample = choice.observed(s, c, m, pose=True)
            self.assertEqual(h.begin(move, 21, s, c, m), (DOWN, move))
            self.assertEqual(choice.option(move, 4, RIGHT, role), UP | B)
            for code, bars in (("0x0255", 1), ("0x0254", 0), (None, 2)):
                p.update(weapon_id_hint=code, gauge_full=bars)
                self.assertIsNone(h.begin(move, 22, s, c, m))
            p.update(weapon_id_hint="0x0254", gauge_full=2)
            m[28].update(vertical_offset=0)
            h.sample = choice.observed(s, c, m, pose=True)
            self.assertIsNone(h.begin(move, 23, s, c, m))

    def bank_scenes(self, role=5):
        p = dict(character_id=5 if role == 5 else 14, lives_with_current=2,
                 weapon_id_hint="0x0262", inventory_slot_count=0, item_candidates=[])
        s = dict(chapter_signal=6, phase_byte=4, players={1: p}, enemies=[])
        c = {36: dict(role=role, form=role, hp=112)}
        m = {}
        for i, code, hp, x, y, mode in ((32, 48, 75, 1635, 195, 2),
                                        (33, 48, 3, 1799, 220, 8),
                                        (34, 56, 18, 1719, 208, 2)):
            c[i] = dict(role=code, form=code, hp=hp)
            m[i] = dict(world_x=x, world_y=y, mode=mode, vertical_offset=0, attack_group=0)
        return s, c, m, p

    def test_old_blade_sees_bank_remnants_only_on_the_crane_and_bear_routes(self):
        for role in (5, 16):
            hint = choice.Counsel("N")
            s, c, m, p = self.bank_scenes(role)
            for slot, code in ((28, 44), (29, 65), (30, 67), (31, 45)):
                c[slot] = dict(role=code, form=code, hp=112)
                m[slot] = dict(m[32])
            self.assertIs(hint.river_actors(s, c, m), c)
            s.update(phase_byte=2)
            self.assertIs(hint.crane_actors(dict(s, players={}), c, m), c)
            self.assertEqual(set(hint.crane_actors(s, c, m)), {28, 29, 30, 31, 36})
            self.assertIs(hint._actors(s, c, m), c)
            self.assertIsNone(hint.room_slots)
            s.update(phase_byte=8, section_signal=8, timer_hint=8)
            self.assertEqual(set(hint.bank_actors(s, c, m)), {28, 29, 30, 31, 36})
            self.assertEqual(set(hint.river_actors(s, c, m)), {28, 29, 30, 31, 36})
            self.assertIs(hint._actors(s, c, m), c)

    def test_old_blade_retains_returning_moving_and_same_room_units(self):
        hint = choice.Counsel("N")
        s, c, m, p = self.bank_scenes()
        self.assertIs(hint.river_actors(s, c, m), c)
        s.update(phase_byte=2, enemies=[dict(slot=5)])
        m[33]["world_x"] -= 1
        c[34]["hp"] -= 1
        self.assertEqual(hint.crane_actors(s, c, m), c)
        s.update(enemies=[])
        self.assertEqual(hint.crane_actors(s, c, m), c)
        self.assertIs(choice.Counsel("N").crane_actors(s, c, m), c)

    def test_old_bank_filter_excludes_unknown_hand_other_players_and_expert_mode(self):
        for reason in ("unknown", "unconfirmed", "multiplayer", "expert", "other"):
            hint = choice.Counsel("R" if reason == "expert" else "N")
            s, c, m, p = self.bank_scenes()
            hint.river_actors(s, c, m)
            s["phase_byte"] = 2
            if reason == "unknown":
                p["weapon_id_hint"] = None
            if reason == "unconfirmed":
                p["inventory_slot_count"] = 1
            if reason == "multiplayer":
                s["players"][2] = {}
            if reason == "other":
                p.update(character_id=9, weapon_id_hint="0x024D")
            self.assertIs(hint.crane_actors(s, c, m), c)
            self.assertIs(hint._actors(s, c, m), c)

    def test_legacy_boarding_keeps_the_ferry_through_a_blank_hud(self):
        for role in (5, 16):
            hint = choice.Counsel()
            s = dict(chapter_signal=4, phase_byte=1, players={1: {}}, enemies=[])
            c = {36: dict(role=role), 32: dict(role=56, hp=53)}
            m = {32: dict(world_x=947, world_y=183, mode=8, vertical_offset=0, attack_group=0)}
            self.assertIs(hint.ship_actors(s, c, m), c)
            self.assertIsNone(hint.room_slots)
            s.update(phase_byte=2)
            self.assertIs(hint.sword_actors(dict(s, players={}), c, m), c)
            self.assertNotIn(32, hint.sword_actors(s, c, m))
            self.assertIs(hint._actors(s, c, m), c)
            self.assertIs(hint.ship_actors(s, c, m), c)
            self.assertIs(hint.sword_actors(dict(s, phase_byte=3, players={}), c, m), c)
            s.update(phase_byte=3)
            self.assertNotIn(32, hint.sword_actors(s, c, m))
            m[32]["world_x"] += 1
            self.assertIn(32, hint.sword_actors(s, c, m))

    def test_boarding_keeps_drawn_and_new_contacts_and_other_modes(self):
        c = {36: dict(role=5), 32: dict(role=56, hp=53)}
        m = {32: dict(world_x=947, world_y=183, mode=8, vertical_offset=0, attack_group=0)}
        s = dict(chapter_signal=4, phase_byte=1, players={1: {}}, enemies=[])
        hint = choice.Counsel()
        hint.ship_actors(s, c, m)
        self.assertIn(32, hint.sword_actors(dict(s, phase_byte=2, enemies=[dict(slot=5)]), c, m))
        self.assertIn(32, hint.sword_actors(dict(s, phase_byte=2), c, m))
        for crew, role in (({1: {}, 2: {}}, 5), ({1: {}}, 9)):
            hint = choice.Counsel()
            c[36]["role"] = role
            self.assertIs(hint.ship_actors(dict(s, players=crew), c, m), c)
            self.assertFalse(getattr(hint, "deck_slots", {}))

    def test_legacy_blade_route_tracks_the_ship_without_rekeying_old_fights(self):
        for role in (5, 16):
            hint = choice.Counsel()
            s = dict(chapter_signal=4, phase_byte=2, players={1: {}}, enemies=[])
            c = {36: dict(role=role), 33: dict(role=56, hp=2)}
            m = {33: dict(world_x=1176, world_y=174, mode=8, vertical_offset=0)}
            self.assertIs(hint.sword_actors(s, c, m), c)
            self.assertIs(hint.sword_actors(s, c, m), c)
            s.update(phase_byte=3)
            self.assertNotIn(33, hint.sword_actors(s, c, m))
            self.assertIn(33, hint._actors(s, c, m))
            self.assertIsNone(hint.room_slots)
            s["enemies"] = [dict(slot=6)]
            self.assertIn(33, hint.sword_actors(s, c, m))
            s.update(phase_byte=5, enemies=[])
            self.assertNotIn(33, hint.sword_actors(s, c, m))
            m[33]["world_x"] += 1
            self.assertIn(33, hint.sword_actors(s, c, m))
            self.assertIs(hint.sword_actors(dict(s, phase_byte=1), c, m), c)
            self.assertIs(hint.sword_actors(dict(s, phase_byte=18), c, m), c)
            self.assertIs(hint.sword_actors(dict(s, players={1: {}, 2: {}}), c, m), c)

    def test_old_soldier_expires_across_rooms_but_an_approaching_one_is_kept(self):
        s, c, m, p, _ = scene(13, gap=7, target=48)
        s.update(chapter=6, chapter_signal=6, phase_byte=0, enemies=[])
        c[28]["hp"] = 57
        hint = choice.Counsel()
        hint.room_slots = {}
        hint.owner, hint.training = 13, True
        hint.decide(11, s, c, m)
        self.assertEqual(hint.sample[12], 48)
        s["phase_byte"] = 4
        self.assertEqual(hint.situation(s, c, m)[9], 0)
        hint.decide(12, s, c, m)
        self.assertEqual(hint.sample[9], 0)
        self.assertEqual(c[28]["hp"], 57)
        s["phase_byte"] = 8
        hint.decide(13, s, c, m)
        self.assertEqual(hint.sample[9], 0)
        m[28]["world_x"] += 1
        hint.decide(14, s, c, m)
        self.assertEqual(hint.sample[12], 48)
        s["phase_byte"] = 2
        hint.decide(15, s, c, m)
        self.assertEqual(hint.sample[9], 0)
        s["enemies"] = [{"slot": 1}]
        hint.decide(16, s, c, m)
        self.assertEqual(hint.sample[12], 48)

    def test_crane_air_defense_keeps_live_bodies_and_ignores_a_raft_soldier(self):
        s = dict(chapter_signal=6, phase_byte=4, players={1: {}}, enemies=[])
        c = {36: dict(role=9, form=9, hp=110), 33: dict(role=48, hp=22),
             28: dict(role=65, hp=18), 29: dict(role=44, hp=704), 31: dict(role=59, hp=3)}
        m = {i: dict(world_x=1652, world_y=205, mode=8, vertical_offset=0, attack_group=0)
             for i in c}
        helper = choice.Counsel()
        helper.room_slots = {}
        helper._actors(s, c, m, update=True)
        s.update(phase_byte=2)
        before = dict(helper.room_slots)
        self.assertEqual(set(helper.crane_actors(s, c, m)), {28, 29, 36})
        self.assertEqual(helper.room_slots, before)
        self.assertEqual(c[33]["hp"], 22)
        m[33]["world_x"] -= 1
        self.assertIn(33, helper.crane_actors(s, c, m))
        m[33]["world_x"] += 1
        s["enemies"] = [dict(slot=6)]
        self.assertIn(33, helper.crane_actors(s, c, m))
        s.update(enemies=[], phase_byte=8)
        self.assertIs(helper.crane_actors(s, c, m), c)
        s.update(phase_byte=2, players={1: {}, 2: {}})
        self.assertIs(helper.crane_actors(s, c, m), c)

    def test_upstream_archers_ignore_only_the_unchanged_street_soldier(self):
        for role in (3, 14):
            s = dict(chapter_signal=2, phase_byte=5, section_signal=3,
                     players={1: {}}, enemies=[])
            c = {36: dict(role=role, form=role), 33: dict(role=53, hp=74)}
            m = {33: dict(world_x=1055, world_y=193, mode=2, vertical_offset=0, attack_group=0)}
            hint = choice.Counsel()
            hint.room_slots = {}
            hint._actors(s, c, m, update=True)
            before = dict(hint.room_slots)
            s.update(phase_byte=3)
            m[29], c[29] = dict(m[33]), dict(role=62, hp=55)
            self.assertEqual(set(hint.xinye_actors(s, c, m)), {29, 36})
            self.assertEqual(hint.room_slots, before)
            self.assertIn(33, c)
            s.update(section_signal=2)
            self.assertIs(hint.xinye_actors(s, c, m), c)
            s.update(phase_byte=7)
            self.assertNotIn(33, hint.xinye_actors(s, c, m))
            m[33]["world_y"] += 1
            self.assertIs(hint.xinye_actors(s, c, m), c)
            m[33]["world_y"] -= 1
            s["enemies"] = [{"slot": 6}]
            self.assertIs(hint.xinye_actors(s, c, m), c)
            s["enemies"] = []
            s["players"][2] = {}
            self.assertIs(hint.xinye_actors(s, c, m), c)
            del s["players"][2]
            c[36]["form"] = 26
            self.assertIs(hint.xinye_actors(s, c, m), c)
            c[36]["form"] = role
            hint.room_slots = None
            self.assertIs(hint.xinye_actors(s, c, m), c)

    def test_cliff_can_ignore_a_previous_rooms_soldier_only_after_a_grounded_stop(self):
        s, c, m, _, _ = scene(6, gap=7, target=58)
        s.update(chapter_signal=3, phase_byte=1, section_signal=4,
                 enemies=[], camera={"x": 401, "y": 0})
        m[36].update(world_x=815, world_y=137, mode=2, vertical_offset=0)
        m[28].update(world_x=1720, world_y=207, mode=2)
        hint = choice.Counsel()
        hint.room_slots = {}
        hint._actors(s, c, m, update=True)
        s["chapter_signal"] = 5
        for frame in range(12):
            self.assertIs(hint.slope_actors(frame, s, c, m), c)
            hint._actors(s, c, m, update=True)
        self.assertNotIn(28, hint.slope_actors(12, s, c, m))
        m[36]["world_y"] = 100
        self.assertNotIn(28, hint.slope_actors(13, s, c, m))
        s["enemies"] = [{"slot": 1}]
        self.assertIn(28, hint.slope_actors(14, s, c, m))
        s["enemies"] = []
        m[28]["world_x"] -= 2
        self.assertIn(28, hint.slope_actors(15, s, c, m))
        m[28]["world_x"] += 2
        self.assertIn(28, hint.slope_actors(18, s, c, m))

    def test_cliff_keeps_a_fresh_offscreen_soldier_and_other_routes(self):
        s, c, m, _, _ = scene(0, gap=7, target=58)
        s.update(chapter_signal=5, phase_byte=1, section_signal=4,
                 enemies=[], camera={"x": 401, "y": 0})
        m[36].update(world_x=815, world_y=137, mode=2, vertical_offset=0)
        m[28].update(world_x=1720, world_y=207, mode=2)
        hint = choice.Counsel()
        hint.room_slots = {}
        for frame in range(21):
            hint._actors(s, c, m, update=True)
            self.assertIn(28, hint.slope_actors(frame, s, c, m))
        for field, value in [("section_signal", 3), ("phase_byte", 4), ("boss", {"name": "徐晃"}),
                             ("players", {1: {}, 2: {}}), ("transition", True)]:
            hint.cliff = 20, 0, (815, 137, 401), True
            self.assertIs(hint.slope_actors(21, dict(s, **{field: value}), c, m), c)
            self.assertIsNone(hint.cliff)

    def test_slope_releases_on_entering_the_next_section_above_the_lip(self):
        for before, after in ((4, 5), (5, 6)):
            for y in (104, 105, 106, 139):
                with self.subTest(section=after, foot=y):
                    s, c, m, _, _ = scene(9, gap=7, target=59)
                    s.update(chapter_signal=4, phase_byte=1, section_signal=before,
                             enemies=[], camera={"x": 401, "y": 0})
                    m[36].update(world_x=816, world_y=138, mode=2, vertical_offset=0)
                    m[28].update(world_x=1693, world_y=194, mode=2)
                    hint = choice.Counsel()
                    hint.room_slots = {}
                    hint._actors(s, c, m, update=True)
                    s["chapter_signal"] = 5
                    for f in range(13):
                        actors = hint.slope_actors(f, s, c, m)
                        hint._actors(s, c, m, update=True)
                    self.assertNotIn(28, actors)
                    m[36]["world_y"] = y
                    s["section_signal"] = after
                    actors = hint.slope_actors(13, s, c, m)
                    if y <= 105:
                        self.assertIs(actors, c)
                        self.assertIsNone(hint.cliff)
                        m[36]["world_y"] = 139
                        for f in range(14, 26):
                            self.assertIs(hint.slope_actors(f, s, c, m), c)
                        self.assertNotIn(28, hint.slope_actors(26, s, c, m))
                    else:
                        self.assertNotIn(28, actors)

    def test_north_slope_six_rechecks_old_soldiers_and_current_attackers(self):
        # Expert north route, after the last catapult. Outside the visible
        # field a standing archer from an earlier room still has 25 HP.
        s, c, m, _, _ = scene(12, gap=7, target=59)
        s.update(chapter_signal=4, phase_byte=1, section_signal=5, enemies=[],
                 camera={"x": 401, "y": 0})
        m[36].update(world_x=817, world_y=139, mode=2, vertical_offset=0)
        c[28]["hp"] = 25
        m[28].update(world_x=1831, world_y=208, mode=2)
        hint = choice.Counsel()
        hint.room_slots = {}
        hint._actors(s, c, m, update=True)
        s["chapter_signal"] = 5
        for frame in range(12):
            self.assertIs(hint.slope_actors(frame, s, c, m), c)
            hint._actors(s, c, m, update=True)
        self.assertNotIn(28, hint.slope_actors(12, s, c, m))
        s['section_signal'] = 6
        self.assertNotIn(28, hint.slope_actors(13, s, c, m))
        self.assertIn(28, hint.slope_actors(14, dict(s, enemies=[{"slot": 1}]), c, m))
        m[28]["world_x"] -= 1
        self.assertIn(28, hint.slope_actors(15, s, c, m))
        self.assertIs(hint.slope_actors(16, dict(s, section_signal=7), c, m), c)
        self.assertIsNone(hint.cliff)
        fresh = choice.Counsel()
        fresh.room_slots = {}
        for frame in range(15):
            fresh._actors(s, c, m, update=True)
            self.assertIn(28, fresh.slope_actors(frame, s, c, m))

    def test_step_away_from_the_bottom_is_part_of_the_route(self):
        hint = choice.Counsel()
        self.assertTrue(hint.edge_step)
        table = dict(role=13, mode="N", contacts="room", choices=[])
        for stored, expected in ((table, False), (dict(table, edge="left"), True)):
            with patch.object(choice.Path, "is_file", return_value=True), \
                    patch.object(choice.Path, "read_text", return_value=json.dumps(stored)):
                hint.read(13)
            self.assertEqual(hint.edge_step, expected)
        with patch.object(choice.Path, "is_file", return_value=True), \
                patch.object(choice.Path, "read_text", return_value=json.dumps(dict(table, edge="bad"))):
            with self.assertRaises(ValueError):
                hint.read(13)

    def test_room_filter_is_explicit_and_survives_input_parsing(self):
        hint = choice.Counsel()
        table = dict(role=13, mode="N", contacts="room", choices=[])
        with patch.object(choice.Path, "is_file", return_value=True), \
                patch.object(choice.Path, "read_text", return_value=json.dumps(table)):
            hint.read(13)
        self.assertEqual(hint.room_slots, {})
        with patch.object(choice.Path, "is_file", return_value=True), \
                patch.object(choice.Path, "read_text", return_value=json.dumps(dict(table, contacts="x"))):
            with self.assertRaises(ValueError):
                hint.read(13)

    def test_equipment_hp_and_foe_change_the_observation(self):
        s, c, m, p, e = scene(5, target=42)
        before = choice.observed(s, c, m)
        self.assertEqual(len(before), 15)
        for obj, k in ((p, "weapon_id_hint"), (p, "gauge_full"), (p, "lives_with_current"),
                       (c[28], "hp"), (c[36], "hp"), (m[28], "world_y"), (m[36], "world_x")):
            old = obj[k]
            obj[k] = old+1 if type(old) is int else "0x024D"
            self.assertNotEqual(before, choice.observed(s, c, m), k)
            obj[k] = old
        p["open_panel"] = "items"
        self.assertIsNone(choice.observed(s, c, m))

    def test_pose_tables_distinguish_a_turn_a_jump_and_attack_startup(self):
        s, c, m, p, _ = scene(16, target=9)
        key = list(choice.observed(s, c, m, pose=True))
        self.assertEqual((len(key), key[15:]), (18, [1, 0, 0]))
        self.assertEqual(tuple(key[:15]), choice.observed(s, c, m))
        data = dict(role=16, mode="R", choices=[key+["截击"]])
        pilot = choice.Counsel("R")
        with patch.object(choice.Path, "is_file", return_value=True), \
                patch.object(choice.Path, "read_text", return_value=json.dumps(data)):
            pilot.read(16)
        for row, field, change in ((s["sprites"][0], 5, 1), (m[28], "vertical_offset", -1),
                                   (m[28], "attack_group", 3)):
            before = row[field]
            row[field] = change
            self.assertIsNone(pilot.decide(3, s, c, m))
            row[field] = before
        self.assertEqual(pilot.decide(4, s, c, m)[1], "截击")
        for invalid in (key[:15]+["挑击"], key[:15]+[2, 0, 0, "截击"], key[:17]+["?", "前挡"]):
            with patch.object(choice.Path, "is_file", return_value=True), \
                    patch.object(choice.Path, "read_text", return_value=json.dumps(
                        dict(data, choices=data["choices"]+[invalid]))):
                with self.assertRaises(ValueError):
                    pilot.read(16)

    def test_fourth_flame_interrupts_an_attack_but_not_a_guard(self):
        s, c, m, p, e = scene(2, target=29)
        s["boss"] = dict(name="夏侯惇")
        p["gauge_full"] = 1
        key = choice.observed(s, c, m)
        hint = choice.Counsel()
        hint.owner = 2
        hint.lookup[key] = "前跳"
        self.assertIsNotNone(hint.decide(20, s, c, m))
        self.assertIsNone(hint.decide(21, s, c, m, hold_fire=True))
        self.assertIsNone(hint.current)
        hint.lookup[key] = "首领技"
        self.assertIsNone(hint.decide(22, s, c, m, hold_fire=True))
        hint.lookup[key] = "前挡"
        self.assertEqual(hint.decide(23, s, c, m, hold_fire=True), (C | RIGHT, "前挡"))
        for move in choice.EVASIVE:
            for age in range(30):
                self.assertFalse((choice.option(move, age, RIGHT, 2) or 0) & (A | D | COIN | START))

    def test_no_match_is_a_noop_and_a_hit_interrupts(self):
        s, c, m, p, e = scene(2, target=42)
        hint = choice.Counsel()
        hint.owner = 2
        self.assertIsNone(hint.decide(99, s, c, m))
        key = choice.observed(s, c, m)
        hint.lookup[key] = "前挡"
        self.assertEqual(hint.decide(100, s, c, m), (C | RIGHT, "前挡"))
        c[36]["hp"] -= 1
        self.assertIsNone(hint.decide(101, s, c, m))
        self.assertIsNone(hint.current)
        c[36]["hp"] += 1
        self.assertEqual(hint.decide(210, s, c, m), (C | RIGHT, "前挡"))
        p["open_panel"] = "items"
        self.assertIsNone(hint.decide(211, s, c, m))

    def test_a_sidestep_can_loop_through_a_different_guard_mark(self):
        s, c, m, p, e = scene(1, target=61)
        s.update(chapter=2, chapter_signal=2, phase_byte=6, section_signal=0)
        c[28]["hp"] = 72
        m[28].update(world_x=400, world_y=160, mode=3)
        hint = choice.Counsel()
        hint.owner = 1
        for f in range(0, 301, 15):
            step = f % 30 == 0
            m[36].update(world_x=457, world_y=217 if step else 231)
            sign = choice.observed(s, c, m)
            hint.lookup[sign] = "下切" if step else "前挡"
            key = hint.decide(f, s, c, m)
            if step and f >= 270:
                self.assertIsNone(key)
            else:
                self.assertIsNotNone(key)
        # A different threat is a new decision. A short reprieve also
        # expires the old observation so normal defensive movement returns.
        c[28]["hp"] = 69
        hint.lookup[choice.observed(s, c, m)] = "下切"
        self.assertIsNotNone(hint.decide(315, s, c, m))
        c[28]["hp"] = 72
        self.assertIsNotNone(hint.decide(345, s, c, m))

    def test_empty_room_guard_and_attack_cycle_yields_to_travel(self):
        for walking in (False, True):
            s, c, m, p, e = scene(1, target=70)
            s.update(chapter=6, chapter_signal=6, phase_byte=2, section_signal=4,
                     enemies=[], edge_attacks=[], sprites=[])
            c[28]["hp"] = 0
            hint = choice.Counsel()
            hint.owner = 1
            for n in range(20):
                dx = 6*n if walking else (0, 3, 12)[n % 3]
                m[36].update(world_x=1081+dx, world_y=175)
                sign = choice.observed(s, c, m)
                self.assertEqual(sign[9], 0)
                hint.lookup[sign] = "抢攻" if dx == 3 else "后挡"
                move = hint.decide(n*48, s, c, m)
                if n == 19 and not walking:
                    self.assertIsNone(move)
                else:
                    self.assertIsNotNone(move)
            self.assertIsNotNone(hint.decide(1020, s, c, m))

    def test_tomb_spikes_allow_retreat_without_disabling_the_stall_limit(self):
        for phase, section, sprites, allow in (
                (2, 5, [(342, 36, 16, 112, 20, 0, 0x79EF1C),
                        (374, 139, 16, 23, 20, 0, 0x79EE4A)], True),
                (2, 5, [(342, 36, 16, 112, 20, 0, 0x79EF1C)] * 2, False),
                (2, 5, [(342, 36, 16, 112, 20, 0, 0x79EF1C),
                        (374, 139, 16, 23, 8, 0, 0x79EE4A)], False),
                (2, 4, [(x, 36, 16, 112, 20, 0, 0x79EF1C) for x in (342, 374)], False),
                (8, 5, [(x, 36, 16, 112, 20, 0, 0x79EF1C) for x in (342, 374)], False)):
            s, c, m, p, e = scene(1, target=70)
            s.update(chapter=6, chapter_signal=6, phase_byte=phase, section_signal=section,
                     enemies=[], edge_attacks=[], sprites=sprites)
            c[28]["hp"] = 0
            hint = choice.Counsel()
            hint.owner = 1
            for n in range(39):
                m[36].update(world_x=1110+(n % 2)*3, world_y=182)
                sign = choice.observed(s, c, m)
                hint.lookup[sign] = "退让" if n % 2 else "后挡"
                move = hint.decide(n*48, s, c, m)
                if n == 19:
                    self.assertEqual(move is not None, allow)
                if n == 38 and allow:
                    self.assertIsNone(move)

    def test_returning_to_the_exit_mark_does_not_repeat_a_jump_forever(self):
        for hand in (False, True):
            s, c, m, p, e = scene(5, target=70)
            s["enemies"] = []
            s["sprites"] = [[345, 135, 80, 28, 7, 0, 0x5682B5]] if hand else []
            hint = choice.Counsel()
            hint.owner = 5
            hint.lookup[choice.observed(s, c, m)] = "原地跳"
            limit = 3 if hand else 15
            for i in range(limit):
                self.assertIsNotNone(hint.decide(48*i, s, c, m))
            self.assertIsNone(hint.decide(48*limit, s, c, m))
            self.assertEqual(hint.uses, limit)
            self.assertIsNotNone(hint.decide(48*limit+100, s, c, m))

    def test_reverse_guard_waits_for_all_matching_enemies_to_land(self):
        s, c, m, p, e = scene(6, target=9)
        m[28].update(mode=8, vertical_offset=-6)
        hint = choice.Counsel()
        hint.owner = 6
        hint.lookup[choice.observed(s, c, m)] = "落地后挡"
        self.assertIsNone(hint.decide(5, s, c, m))
        c[29], m[29] = dict(c[28]), dict(m[28])
        hint.lookup[choice.observed(s, c, m)] = "落地后挡"
        m[28].update(vertical_offset=0)
        self.assertIsNone(hint.decide(6, s, c, m))
        del m[29]["vertical_offset"]
        self.assertIsNone(hint.decide(7, s, c, m))
        m[29].update(vertical_offset=0)
        self.assertEqual(hint.decide(8, s, c, m), (C | LEFT, "落地后挡"))

    def test_confirm_facing_before_intercept_after_block(self):
        for left in (True, False):
            s, c, m, p, _ = scene(5, target=9)
            m[28]["world_x"] = m[36]["world_x"] + (-128 if left else 128)
            key = choice.observed(s, c, m)
            pilot = choice.Counsel()
            pilot.owner, pilot.lookup = 5, {key: "迎面截击"}
            s["sprites"][0][5] = int(not left)
            self.assertIsNone(pilot.decide(72, s, c, m))
            s["sprites"][0][5] = int(left)
            self.assertEqual(choice.observed(s, c, m), key)
            self.assertEqual(pilot.decide(73, s, c, m)[0], DOWN)
            for f in range(74, 77):
                pilot.decide(f, s, c, m)
            self.assertEqual(pilot.decide(77, s, c, m)[0],
                             choice.option("截击", 4, LEFT if left else RIGHT, 5))

    def test_crane_is_a_threat_in_its_own_fight_only(self):
        s, c, m, p, _ = scene(2, target=44)
        s.update(chapter=6, chapter_signal=6, phase_byte=2)
        c[28]["hp"] = 704
        self.assertEqual(choice.observed(s, c, m)[12], 44)
        s["phase_byte"] = 8
        c[30] = dict(role=22, hp=269)
        m[30] = dict(m[28], world_x=m[36]["world_x"]-178)
        key = choice.observed(s, c, m)
        self.assertEqual((key[9], key[10], key[12]), (1, -178, 22))
        pilot = choice.Counsel()
        pilot.owner, pilot.lookup = 2, {key: "前挡"}
        self.assertEqual(pilot.decide(30, s, c, m)[0], LEFT | C)
        c[30]["hp"] = 0
        self.assertEqual(choice.observed(s, c, m)[9:], (0, 0, 0, -1, 0, 0))

    def test_upper_cao_cao_can_be_the_last_boss(self):
        s, c, m, p, e = scene(6, target=22)
        p["gauge_full"] = 5
        s["second_boss"] = dict(name="曹操", slot=1)
        hint = choice.Counsel()
        self.assertIsNotNone(hint.begin("首领技", 93, s, c, m))
        s["second_boss"] = None
        self.assertIsNone(hint.begin("首领技", 94, s, c, m))

    def test_blocked_move_with_three_section_staff(self):
        for hero in (9, 20):
            s, c, m, p, e = scene(hero)
            s["boss"] = dict(name="夏侯惇", slot=1)
            p.update(gauge_full=5, weapon_id_hint="0x0255")
            for move in ("破围", "首领技"):
                self.assertIsNone(choice.Counsel().begin(move, 80, s, c, m))

    def test_recruits_are_not_the_original_players_meter_move(self):
        s, c, m, p, e = scene(17, target=42)
        s.update(chapter_signal=6, chapter=6, phase_byte=0, boss=dict(name="孟优"))
        c[36].update(role=26)
        p.update(gauge_full=1, form_hint="曹仁")
        hint = choice.Counsel()
        self.assertIsNotNone(hint.begin("首领技", 18, s, c, m))
        self.assertEqual(hint.cast_choices, dict(ally=1, aligned=0, other=0))

    def test_confirm_both_roles_and_allow_badge_to_blink(self):
        for role in reactions.PLAYER_ROLES:
            s, c, m, p, e = scene(role, target=42)
            s.update(chapter_signal=6, chapter=6, phase_byte=0, pause_combat=False)
            for guest, (name, _) in mount.ALLIES.items():
                c[36].update(role=guest)
                for badge in (name, None):
                    p.update(form_hint=badge)
                    self.assertEqual(mount.ally(s, c[36]), guest)
                    self.assertEqual(choice.observed(s, c, m)[8], name)
                p.update(form_hint="牛金")
                self.assertIsNone(mount.ally(s, c[36]))
                self.assertIsNone(choice.observed(s, c, m))
            p.update(form_hint=None)
            c[36].update(form=None)
            self.assertIsNone(mount.ally(s, c[36]))

    def test_last_life_summon_needs_a_live_identified_final_enemy(self):
        s, c, m, p, _ = scene(5, target=9)
        p.update(panel_closed=True, hud_item_id="0x023A", hud_item_count=1,
                 selected_slot=1, inventory_slot_count=1,
                 item_candidates=[dict(slot=1, id="0x023A", count=1)])
        s.update(chapter_signal=6, chapter=6, phase_byte=8, pause_combat=False,
                 boss=dict(name="孙权", slot=1, hp_pixels=352))
        self.assertIsNone(mount.Mount().decide(1, s, c, m))
        p["lives_with_current"] = 1
        c[36]["hp"] = p["hp_pixels"] = 112
        self.assertIsNone(mount.Mount().decide(2, s, c, m))
        c[36]["hp"] = p["hp_pixels"] = 77
        self.assertEqual(mount.Mount().decide(3, s, c, m)[0], D)
        c[28]["role"] = 44
        self.assertIsNone(mount.Mount().decide(4, s, c, m))
        s.update(boss=None, second_boss=dict(name="曹操", slot=3, hp_pixels=240))
        c[30] = dict(role=22, hp=239)
        m[30] = dict(m[28])
        self.assertIsNone(mount.Mount().decide(5, s, c, m))
        c[30]["hp"] = 240
        guard = mount.Mount()
        self.assertEqual(guard.decide(6, s, c, m)[0], D)
        c[36]["role"] = 26
        for f in range(7, 16):
            self.assertEqual(guard.decide(f, s, c, m)[0],
                             mount.motion_key("236B", RIGHT, f-7))
        m[30]["world_x"] = m[36]["world_x"]-178
        self.assertEqual(guard.decide(16, s, c, m)[0], LEFT)
        c[30]["hp"] = 0
        self.assertEqual(guard.decide(17, s, c, m)[0], 0)

    def test_recruit_pauses_for_a_flickering_bar_and_resets_for_another_target(self):
        s, c, m, p, e = scene(5, target=22)
        s.update(chapter_signal=6, chapter=6, phase_byte=8, pause_combat=False,
                 second_boss=dict(name="曹操", slot=1, hp_pixels=352))
        c[36]["role"] = 26
        ctl = mount.Mount()
        self.assertEqual(ctl.decide(10, s, c, m)[0], DOWN)
        for f in (11, 12, 13, 14, 15):
            s["second_boss"]["hp_pixels"] = 351
            self.assertEqual(ctl.decide(f, s, c, m)[0], 0)
        s["second_boss"]["hp_pixels"] = 352
        self.assertEqual(ctl.decide(16, s, c, m)[0], RIGHT | B)
        s["boss"] = dict(name="孙权", slot=2, hp_pixels=100)
        c[29] = dict(role=9, hp=100)
        m[29] = dict(m[28], world_x=m[36]["world_x"]-8)
        self.assertEqual(ctl.decide(17, s, c, m)[0], DOWN)

    def test_mount_rechecks_the_selected_emblem_before_summoning(self):
        s, c, m, p, e = scene(5, target=42)
        p.update(panel_closed=True, hud_item_id="0x0230", hud_item_count=3,
                 selected_slot=1, inventory_slot_count=1,
                 item_candidates=[dict(slot=1, id="0x0230", count=3)])
        guard = mount.Mount()
        self.assertIsNone(guard.decide(8, s, c, m))
        s.update(chapter_signal=6, chapter=6, phase_byte=0, pause_combat=False)
        self.assertEqual(guard.decide(9, s, c, m)[0], D)
        self.assertNotEqual(guard.decide(10, s, c, m)[0], D)
        p.update(hud_item_count=2)
        self.assertNotEqual(mount.Mount().decide(50, s, c, m)[0], D)
        c[36]["role"] = 29
        for f in range(51, 55):
            self.assertEqual(guard.decide(f, s, c, m)[0], DOWN)
        self.assertEqual(guard.decide(55, s, c, m)[0], UP | B)
        self.assertEqual(guard.decide(60, s, c, m)[0], DOWN)
        c[36]["role"] = 5
        guard.decide(61, s, c, m)
        self.assertIsNone(guard.cast)


if __name__ == "__main__":
    unittest.main()
