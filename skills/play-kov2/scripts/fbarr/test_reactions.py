"""No live game or external packages required."""
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
import unittest

if __package__:
    from . import agent_game, pgm, reactions, kov2_state as state
else:
    import agent_game
    import pgm
    import reactions
    import kov2_state as state


def fighter(x, y, idx=0):
    return dict(center_x=x, lane_y=y, sprite_index=idx, position_valid=True, hp_pixels=76,
                character_id=5, form_hint=None, open_panel=None, item_candidates=[], gauge_full=0)


def encounter():
    p = fighter(416, 163)
    e = dict(center_x=446, lane_y=154, sprite_index=1, slot=1, is_boss=True,
             xywh=[398, 80, 96, 59], shape=0x299EC8)
    board = dict(chapter=1, chapter_signal=1, phase_byte=0, section_signal=2, prompt=None,
                 players={1: p}, enemies=[e], sprites=[[0]*7, [0]*5 + [1, e["shape"]]],
                 pause_combat=False, boss=dict(name="夏侯惇", hp_pixels=315), drops=[],
                 transition=None, effects={}, chests=[], camera=dict(x=1601, y=21))
    actors = {28: dict(role=29, hp=315), 36: dict(role=5, form=5, hp=76)}
    motion = {28: dict(world_x=2039, world_y=175, mode=3, attack_group=3),
              36: dict(world_x=2017, world_y=184, mode=2, attack_group=0)}
    return board, actors, motion


class WaveTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = encounter()
        self.c[28].update(role=26)
        self.s.update(chapter=2, boss=dict(name="曹仁"), edge_attacks=[])
        self.s["enemies"][0].update(shape=0x25889D)
        self.m[28].update(world_y=190, vertical_offset=-28)
        self.m[36].update(world_y=219, vertical_offset=0)
        self.s["players"][1].update(lane_y=195)
        self.guard = reactions.CloseGuard().wave

    def step(self, f, reasons=None):
        keys = {k: pgm.C for k in reasons or {}}
        self.guard.poll(f, self.s, self.c, self.m, self.s["players"], keys, reasons or {})
        return keys

    def test_wait_for_impact_after_the_jump_animation(self):
        self.assertEqual(self.step(5), {1: pgm.DOWN})
        self.s["enemies"].clear()
        self.m[28].update(mode=2, vertical_offset=0)
        self.m[36]["world_y"] = 231
        self.assertEqual(self.step(29), {1: 0})
        self.assertEqual(self.step(30), {})

    def test_wave_yields_to_priorities_and_checks_the_slot_again(self):
        self.assertEqual(self.step(7, {1: "曹仁红标"}), {1: pgm.C})
        self.assertEqual(self.step(8, {1: "曹仁跳劈，保持错线"}), {1: pgm.DOWN})
        self.s["enemies"].clear()
        self.c[28].update(role=53)
        self.assertEqual(self.step(9), {})
        self.c[28].update(role=26)
        self.assertEqual(self.step(10), {})

    def test_edge_cue_each_seat_chooses_its_own_input(self):
        self.s["edge_attacks"] = self.s.pop("enemies")
        for i in (2, 3, 4):
            self.s["players"][i] = fighter(311, 195)
            self.m[i+35] = self.m[36].copy()
        self.m[37]["vertical_offset"] = -13
        self.m[38]["world_y"] = 190
        self.m[39]["world_x"] += 700
        self.assertEqual(self.step(8), {1: pgm.DOWN, 3: pgm.UP})
        self.m[28]["mode"] = 8
        self.assertEqual(self.step(9), {})

    def test_no_guess_on_an_unconfirmed_or_replaced_body(self):
        self.s["enemies"][0]["shape"] = 0x25605F
        self.assertEqual(self.step(1), {})
        self.s["enemies"][0]["shape"] = 0x25889D
        self.m[28].pop("vertical_offset")
        self.assertEqual(self.step(2), {})


class AxeTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = encounter()
        self.s.update(boss=dict(name="徐晃", hp_pixels=550, slot=None), enemies=[], sprites=[],
                      camera=dict(x=577, y=21))
        self.c[28].update(role=39, hp=550)
        self.m[28].update(world_x=1163, world_y=200, vertical_offset=0, mode=8)
        self.m[36].update(world_x=991, world_y=210, vertical_offset=0)
        self.guard = reactions.Defense()

    def poll(self, f=1, **kw):
        return self.guard.poll(f, self.s, self.c, self.m, **kw)

    def start(self, f=2):
        self.assertEqual(self.poll(), {})
        self.m[28]["mode"] = 3
        return self.poll(f)

    def test_all_rosters_require_their_own_untransformed_body(self):
        for char, role in enumerate(reactions.PLAYER_ROLES):
            with self.subTest(character=char):
                self.setUp()
                self.s["players"][1]["character_id"] = char
                self.c[36].update(role=role, form=role)
                self.assertEqual(self.start(), {1: pgm.UP})
                self.c[36]["role"] = 39
                self.assertEqual(self.poll(3), {})

    def test_independent_seats_and_room_to_escape(self):
        for seat in (2, 3, 4):
            self.s["players"][seat] = dict(self.s["players"][1])
            self.c[35+seat] = dict(self.c[36])
            self.m[35+seat] = dict(self.m[36])
        self.m[37]["world_y"] = 178
        self.m[38]["world_x"] = 752
        self.assertEqual(self.start(), {1: pgm.UP, 4: pgm.UP})
        self.m[36]["world_y"] = 168
        self.assertEqual(self.poll(3), {1: 0, 4: pgm.UP})
        self.m[28]["mode"] = 2
        self.assertEqual(self.poll(4, managed={1}), {})
        self.assertEqual(self.poll(5), {})

    def test_no_health_match_no_motion_change_no_escape(self):
        for reason in ("stale", "wrong", "twin", "timing", "visible", "air", "narrow"):
            with self.subTest(reason):
                self.setUp()
                if reason == "stale":
                    self.m[28]["mode"] = 3
                elif reason == "wrong":
                    self.c[28]["hp"] = 551
                elif reason == "twin":
                    self.c[29] = dict(self.c[28])
                elif reason == "visible":
                    self.s["boss"]["slot"] = 1
                elif reason == "air":
                    self.m[28]["vertical_offset"] = -80
                elif reason == "narrow":
                    self.m[36]["world_y"] = 180
                self.assertEqual(self.start(4 if reason == "timing" else 2), {})

    def test_stop_on_damage_on_retreat_or_at_limit(self):
        for reason in ("hurt", "retire", "hold", "airborne"):
            with self.subTest(reason):
                self.setUp()
                self.assertEqual(self.start(), {1: pgm.UP})
                if reason == "hurt":
                    self.c[36]["hp"] -= 1
                elif reason == "retire":
                    self.s["boss"] = None
                elif reason == "airborne":
                    self.m[36]["vertical_offset"] = -12
                else:
                    for f in range(3, 35):
                        self.assertEqual(self.poll(f), {1: pgm.UP})
                    self.s["boss"]["slot"] = 1
                    self.m[28]["world_x"] = 1013
                    for f in range(35, 92):
                        self.assertEqual(self.poll(f), {1: 0})
                    self.assertEqual(self.poll(92), {})
                    continue
                self.assertEqual(self.poll(3), {})


class DefenseTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = encounter()
        self.guard = reactions.Defense()

    def poll(self, f=11309):
        return self.guard.poll(f, self.s, self.c, self.m)

    def prime(self):
        self.s, self.c, self.m = encounter()
        self.m[28].update(attack_group=0, mode=8)
        self.s["enemies"] = [dict(self.s["enemies"][0], shape=0x295464)]
        self.assertFalse(self.poll(11308))
        self.s, self.c, self.m = encounter()

    def test_facing_guard_and_release(self):
        self.prime()
        for f in range(11309, 11330):
            self.assertEqual(self.poll(f), {1: pgm.RIGHT | pgm.C})
        self.assertEqual(self.poll(11330), {})

    def test_no_guess_at_visible_overlap(self):
        self.prime()
        self.s["enemies"][0]["center_x"] = 417
        self.assertFalse(self.poll())

    def test_no_earlier_pose_or_frame_gap(self):
        self.assertFalse(self.poll())
        self.guard.reset()
        self.prime()
        self.assertFalse(self.poll(11310))

    def test_turned_back_or_different_lane(self):
        for change in ("turned", "other_lane", "same_pose", "different_mode", "wrong_role", "no_hp"):
            self.guard.reset()
            self.prime()
            if change == "turned":
                self.s["sprites"][0][5] = 1
            if change == "other_lane":
                self.m[28]["world_y"] += 40
            if change == "same_pose":
                self.guard.previous["shape"] = 0x299EC8
            if change == "different_mode":
                self.m[36]["mode"] = 6
            if change == "wrong_role":
                self.c[28]["role"] = 30
            if change == "no_hp":
                self.c[28]["hp"] = 0
            self.assertFalse(self.poll(), change)

    def test_invalidation(self):
        for change in ("panel", "boss", "hp", "gap", "cross"):
            self.guard.reset()
            self.prime()
            self.assertTrue(self.poll())
            if change == "panel":
                self.s["pause_combat"] = True
            if change == "boss":
                self.s["boss"] = None
            if change == "hp":
                self.c[36]["hp"] -= 5
            if change == "cross":
                self.m[28]["world_x"] -= 40
            self.assertFalse(self.poll(11311 if change == "gap" else 11310))

    def test_lane_change_on_approach_and_unknown(self):
        self.m[28].update(attack_group=2, world_x=2065, world_y=185)
        self.assertEqual(self.poll(), {1: pgm.UP})
        self.m[28]["attack_group"] = 6
        self.assertFalse(self.poll(11310))

    def test_landing_only_prepares_lane_for_known_followup(self):
        self.c[37] = dict(role=13, form=13, hp=45)
        self.m[37] = dict(mode=6, world_x=2148, world_y=163, vertical_offset=-2)
        self.m[28].update(attack_group=5)
        self.s["players"] = {2: dict(fighter(310, 180), character_id=11)}
        self.assertEqual(self.poll(), {2: pgm.UP})
        self.m[28].update(attack_group=2)
        self.assertFalse(self.poll(11310))
        self.m[37]["vertical_offset"] = -40
        self.m[28]["attack_group"] = 5
        self.assertFalse(self.poll(11311))

    def test_long_approach(self):
        self.m[28].update(attack_group=2, world_x=2188)
        self.assertEqual(self.poll(), {1: pgm.RIGHT | pgm.C})

    def test_rematch_rush_reacts_when_ally_enters_range_late(self):
        self.m[28].update(attack_group=4, world_x=2300, world_y=184)
        self.assertFalse(self.guard.poll(1, self.s, self.c, self.m, rematch=True))
        self.m[28]["world_x"] = 2287
        self.assertEqual(self.guard.poll(2, self.s, self.c, self.m, rematch=True), {1: pgm.UP})
        self.m[28]["mode"] = 2
        self.assertFalse(self.guard.poll(3, self.s, self.c, self.m, rematch=True))
        self.m[28]["mode"] = 3
        self.assertFalse(self.guard.poll(4, self.s, self.c, self.m))

    def test_second_seat_only(self):
        self.c[37] = dict(role=13, form=13, hp=68)
        self.m[37] = dict(mode=2, world_x=1879, world_y=187)
        self.m[28].update(attack_group=2, world_x=1927, world_y=188)
        self.s["players"] = {2: dict(fighter(323, 187), character_id=11)}
        self.assertEqual(self.poll(), {2: pgm.UP})


class SharedDefense(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = encounter()
        self.s["players"][1].update(center_x=200, lane_y=162)
        self.s.update(boss=None, enemies=[], sprites=[(270, 122, 48, 7, 1, 1, 0x4EC72A)])
        self.ai = reactions.Defense()

    def poll(self, f):
        return self.ai.poll(f, self.s, self.c, self.m)

    def test_same_arrow_any_chapter_mirrors_direction(self):
        for chapter in (1, 2, 3, 5):
            self.s.update(chapter=chapter, chapter_signal=chapter)
            self.assertEqual(self.poll(10), {1: pgm.RIGHT | pgm.C})
            self.assertEqual(self.ai.reasons, {1: "飞箭"})
        self.s["sprites"] = [(80, 122, 48, 7, 4, 0, 0x4EC759)]
        self.assertEqual(self.poll(11), {1: pgm.LEFT | pgm.C})

    def test_ignore_departing_arrow_other_lane_scenery_and_clipped(self):
        for x, y, w, h, flip, shape in ((270, 122, 48, 7, 0, 0x4EC72A),
                                        (270, 144, 48, 7, 1, 0x4EC72A),
                                        (270, 122, 48, 7, 1, 0x4EC72B),
                                        (270, 122, 48, 14, 1, 0x4EC72A),
                                        (480, 122, 48, 7, 1, 0x4EC72A)):
            self.s["sprites"] = [(x, y, w, h, 1, flip, shape)]
            self.assertEqual(self.poll(41), {})

    def test_hold_release_and_damage_cancel(self):
        for f in range(4):
            self.assertEqual(self.poll(f), {1: pgm.RIGHT | pgm.C})
        for f in range(4, 11):
            self.assertEqual(self.poll(f), {1: 0})
        self.assertEqual(self.poll(11), {1: pgm.RIGHT | pgm.C})
        self.c[36]["hp"] -= 9
        self.assertEqual(self.poll(12), {})
        self.assertFalse(self.ai.pulses)

    def test_no_guard_without_controllable_body(self):
        p = self.s["players"][1]
        for target, change in ((self.s, dict(transition="scene")), (self.s, dict(prompt="dialogue")),
                               (self.s, dict(pause_combat=True)), (p, dict(open_panel=True)),
                               (p, dict(position_valid=False)), (self.c[36], dict(form=13)),
                               (self.m[36], dict(mode=6)), (self.m[36], dict(vertical_offset=2))):
            before = target.copy()
            target.update(change)
            self.assertFalse(self.poll(88))
            target.clear()
            target.update(before)

    def test_character_profile_follows_the_hero_across_seats(self):
        self.ai = reactions.Defense({1: (11, 13), 2: (5, 5)})
        self.s["players"][1].update(character_id=11, center_x=170)
        self.s["players"][2] = fighter(170, 162)
        self.c[37], self.m[37] = self.c[36].copy(), self.m[36].copy()
        self.c[36].update(role=13, form=13)
        self.assertEqual(self.poll(1), {1: pgm.RIGHT | pgm.C})
        self.s["players"][2].update(center_x=190)
        self.assertEqual(self.poll(2), {1: pgm.RIGHT | pgm.C, 2: pgm.RIGHT | pgm.C})

    def test_diaochan_waits_for_ground_after_multi_jump(self):
        self.ai = reactions.Defense({1: (6, 6)})
        self.s["players"][1]["character_id"] = 6
        self.c[36].update(role=6, form=6)
        self.assertFalse(self.poll(1))
        self.m[36]["vertical_offset"] = -1
        self.assertFalse(self.poll(2))
        self.m[36]["vertical_offset"] = 0
        self.assertEqual(self.poll(3), {1: pgm.RIGHT | pgm.C})

    def test_archer_sweep_needs_an_actual_same_lane_enemy(self):
        self.s["sprites"] = [(30, 90, 96, 67, 12, 0, 0x4EAAD2)]
        self.assertFalse(self.poll(3))
        e = dict(shape=0x4EAAD2, lane_y=188, xywh=[30, 90, 96, 67], is_boss=False)
        self.s["enemies"] = [e]
        self.assertFalse(self.poll(4))
        e["lane_y"] = 162
        self.assertEqual(self.poll(5), {1: pgm.LEFT | pgm.C})
        self.assertEqual(self.ai.reasons, {1: "弓兵横扫"})

    def cart_contact(self, seat=1, hero=8, *, weapon="0x0254"):
        self.setUp()
        role = reactions.PLAYER_ROLES[hero]
        self.s["players"] = {seat: dict(fighter(414, 162), character_id=hero, weapon_id_hint=weapon)}
        self.c = {35+seat: dict(role=role, form=role, hp=76)}
        self.m = {35+seat: dict(world_x=481, world_y=183, vertical_offset=0, mode=2)}
        return self.m[35+seat]

    def roll(self, tick, seat=1):
        self.s["sprites"] = [(430 - 6*tick, 100, 288, 73, 8, 1, 0x781E31)]
        return self.poll(500+tick).get(seat)

    def test_long_spear_blocks_the_tail_once_on_recovering_control(self):
        for seat in range(1, 5):
            for hero in (8, 17):
                m = self.cart_contact(seat, hero)
                self.s.update(chapter=seat, chapter_signal=seat)
                self.assertEqual(self.roll(0, seat), pgm.RIGHT | pgm.C)
                m["mode"] = 8
                for t in range(1, 18):
                    self.assertIsNone(self.roll(t, seat))
                m["mode"] = 2
                self.assertEqual(self.roll(18, seat), pgm.RIGHT | pgm.C)
                self.assertIn("再挡", self.ai.reasons[seat])
                for t in range(19, 30):
                    self.assertIsNone(self.roll(t, seat))

    def test_guard_tail_needs_the_same_ram_and_an_unhurt_landing(self):
        for reason in ("unknown", "changed", "lost", "lane", "two", "damage", "gap",
                       "air", "retreat", "late", "early", "small", "hero", "open", "held"):
            with self.subTest(reason=reason):
                m = self.cart_contact(hero=5 if reason == "hero" else 17,
                                      weapon=None if reason == "unknown" else "0x0254")
                self.assertEqual(self.roll(0), pgm.RIGHT | pgm.C)
                m["mode"] = 2 if reason == "held" else 8
                last = 14 if reason == "early" else 24 if reason == "late" else 18
                for t in range(1, last):
                    if reason == "gap" and t == 17:
                        continue
                    if t == 8 and reason == "lost":
                        self.s["sprites"] = []
                        self.poll(500+t)
                    elif t == 8 and reason == "open":
                        self.s["players"][1]["open_panel"] = "items"
                        self.roll(t)
                        self.s["players"][1]["open_panel"] = None
                    else:
                        self.roll(t)
                m["mode"] = 2
                if reason == "damage":
                    self.c[36]["hp"] = 75
                if reason == "changed":
                    self.s["players"][1]["weapon_id_hint"] = "0x0255"
                if reason == "air":
                    m["vertical_offset"] = -1
                body = (430-6*last, 100, 288, 73, 8, 1, 0x781E31)
                self.s["sprites"] = [body]
                if reason == "two":
                    self.s["sprites"].append(body)
                if reason == "lane":
                    self.s["sprites"] = [(322, 109, *body[2:])]
                if reason == "retreat":
                    self.s["sprites"] = [(332, *body[1:])]
                if reason == "small":
                    self.s["sprites"] = [(322, 97, 192, 73, 8, 1, 0x780330)]
                self.assertFalse(self.poll(500+last))

    def test_cart_tail_gives_way_to_new_incoming_arrow(self):
        m = self.cart_contact()
        self.roll(0)
        m["mode"] = 8
        for t in range(1, 18):
            self.roll(t)
        m["mode"] = 2
        self.s["sprites"] = [(322, 100, 288, 73, 8, 1, 0x781E31),
                             (340, 122, 48, 7, 1, 0, 0x4EC72A)]
        self.assertEqual(self.poll(518), {1: pgm.LEFT | pgm.C})
        self.assertEqual(self.ai.reasons[1], "飞箭")

    def test_long_cart_uses_its_own_wheel_line(self):
        self.assertEqual(reactions.inward(dict(clipped_edge="bottom")), pgm.UP)
        self.s["sprites"] = [(212, 102, 288, 73, 8, 1, 0x781E31)]
        self.assertEqual(self.poll(5), {1: pgm.RIGHT | pgm.C})
        self.s["sprites"] = [(212, 102, 288, 73, 8, 1, 0x780330)]
        self.assertEqual(self.poll(15), {})

    def test_cart_and_rider_have_distinct_approach_distances(self):
        self.s["sprites"] = [(180, 97, 192, 73, 8, 1, 0x780330)]
        self.assertEqual(self.poll(5), {1: pgm.RIGHT | pgm.C})
        self.assertEqual(self.ai.reasons, {1: "冲车"})
        self.s["sprites"] = [(210, 62, 176, 100, 4, 1, 0x495745)]
        self.assertEqual(self.poll(9), {1: pgm.RIGHT | pgm.C})
        self.assertEqual(self.ai.reasons, {1: "骑兵冲刺"})

    def test_sustained_charge_releases_before_retry_without_blocking_a_reversal(self):
        for sprite in ((180, 97, 192, 73, 8, 1, 0x780330),
                       (210, 62, 176, 100, 4, 1, 0x495745)):
            with self.subTest(shape=sprite[-1]):
                self.ai.reset()
                self.s["sprites"] = [sprite]
                for f in range(8):
                    self.assertEqual(self.poll(f), {1: pgm.RIGHT | pgm.C})
                for f in range(8, 27):
                    self.assertEqual(self.poll(f), {1: 0})
                self.assertEqual(self.poll(27), {1: pgm.RIGHT | pgm.C})
                self.s["sprites"] = [(80, 122, 48, 7, 4, 0, 0x4EC759)]
                self.assertEqual(self.poll(28), {1: pgm.LEFT | pgm.C})
                self.assertEqual(self.ai.reasons, {1: "飞箭"})

    def test_brief_rider_gap_does_not_press_c_again_or_lock_movement(self):
        rider = (210, 62, 176, 100, 4, 1, 0x495745)
        self.s["sprites"] = [rider]
        for f in range(12):
            self.poll(f)
        self.s["sprites"] = []
        self.assertEqual(self.poll(12), {})
        self.assertEqual(self.poll(13), {})
        self.s["sprites"] = [rider]
        self.assertEqual(self.poll(14), {1: 0})
        self.s["sprites"] = [(80, 122, 48, 7, 4, 0, 0x4EC759)]
        self.assertEqual(self.poll(15), {1: pgm.LEFT | pgm.C})

    def test_solo_rechecks_a_fresh_charge_after_the_lane_clears(self):
        rider = (210, 62, 176, 100, 4, 1, 0x495745)
        for gap in (2, 7):
            for recheck in (True, False):
                self.ai = reactions.Defense(recheck_rider=recheck)
                self.s["sprites"] = [rider]
                for f in range(8):
                    self.assertEqual(self.poll(f), {1: pgm.RIGHT | pgm.C})
                self.s["sprites"] = []
                for f in range(8, 8 + gap):
                    self.assertEqual(self.poll(f), {})
                self.s["sprites"] = [rider]
                self.assertEqual(self.poll(8 + gap), {1: pgm.RIGHT | pgm.C if recheck else 0})

    def test_same_side_arrow_interrupts_cart_recovery(self):
        self.s["sprites"] = [(180, 97, 192, 73, 8, 1, 0x780330)]
        for f in range(10):
            self.poll(f)
        self.s["sprites"] = [(270, 122, 48, 7, 1, 1, 0x4EC72A)]
        self.assertEqual(self.poll(10), {1: pgm.RIGHT | pgm.C})
        self.assertEqual(self.ai.reasons, {1: "飞箭"})


class Navigation(unittest.TestCase):
    marker = [220, 77, 48, 49, 7, 2, 0x56819A]

    def setUp(self):
        self.route = reactions.StreetExit()
        self.cam = dict(x=1086, y=27)
        self.s = dict(chapter_signal=2, phase_byte=0, section_signal=1, camera=self.cam,
                      players={1: fighter(139, 160), 2: fighter(408, 172)},
                      exit_hint=state.xinye_exit([self.marker], self.cam, 2, 0, 1))

    def test_only_street_up_marker(self):
        self.assertEqual(self.s["exit_hint"]["center_x"], 244)
        for field in range(7):
            markers = self.marker.copy()
            markers[field] += 1
            self.assertIsNone(state.xinye_exit([markers], self.cam, 2, 0, 1))
        for scene in [(1, 0, 1), (2, 1, 1), (2, 0, 3)]:
            self.assertIsNone(state.xinye_exit([self.marker], self.cam, *scene))

    def test_flicker_entry_and_departure(self):
        self.assertEqual(self.route.poll(self.s), (pgm.RIGHT, pgm.LEFT))
        self.s.update(exit_hint=None, players={}, section_signal=None)
        for _ in range(21):
            self.assertEqual(self.route.poll(self.s), (0, 0))
        self.s.update(section_signal=65535, players={2: fighter(224, 168)})
        self.assertEqual(self.route.poll(self.s), (0, pgm.UP))
        self.s["phase_byte"] = 1
        self.assertIsNone(self.route.poll(self.s))
        self.assertIsNone(self.route.world_x)

    def test_standing_against_the_wall_only_realigns_the_trapped_player(self):
        self.route.poll(self.s)
        body = dict(world_x=1315, world_y=156, mode=2, vertical_offset=0)
        for f in range(18):
            self.assertEqual(self.route.align(f, 1, body, pgm.UP), pgm.UP)
        self.assertEqual(self.route.align(18, 1, body, pgm.UP), pgm.RIGHT)
        self.assertEqual(self.route.align(18, 2, body, 0), 0)
        body["world_x"] = 1319
        self.assertEqual(self.route.align(19, 1, body, pgm.UP), pgm.RIGHT)
        body["world_x"] = 1326
        self.assertEqual(self.route.align(20, 1, body, pgm.UP), pgm.UP)
        body["world_x"] = 1346
        for f in range(21, 40):
            pad = self.route.align(f, 1, body, pgm.UP)
        self.assertEqual(pad, pgm.LEFT)
        self.assertEqual(self.route.align(41, 1, body, pgm.UP), pgm.UP)

    def test_late_street_needs_the_real_arrow_and_no_enemies(self):
        arrow = state.xinye_exit([self.marker], self.cam, 2, 0, 2)
        self.assertEqual(arrow["world_x"], 1330)
        self.s.update(section_signal=2, exit_hint=None)
        self.assertIsNone(self.route.poll(self.s))
        self.s.update(exit_hint=arrow, enemies=[dict(slot=1)])
        self.assertIsNone(self.route.poll(self.s))
        self.s["enemies"] = []
        self.assertEqual(self.route.poll(self.s), (pgm.RIGHT, pgm.LEFT))
        self.s.update(exit_hint=None, enemies=[dict(slot=1)])
        self.assertIsNone(self.route.poll(self.s))
        self.assertIsNone(self.route.world_x)

    def test_pause_and_expire(self):
        self.route.poll(self.s)
        self.s.update(players={}, section_signal=None, exit_hint=None)
        for _ in range(31):
            self.route.poll(self.s)
        self.assertIsNone(self.route.world_x)

    def test_safely_leave_clipped_edge(self):
        self.assertEqual(reactions.inward(dict(clipped_edge="right")), pgm.LEFT)
        self.assertEqual(reactions.inward(dict(clipped_edge="left")), pgm.RIGHT)
        self.assertFalse(reactions.inward({}))

    def test_bridge_shows_hint(self):
        from types import SimpleNamespace
        self.s.update(chapter=2, drops=[], enemies=[], sprites=[[0]*7])
        self.s["players"][2]["clipped_edge"] = "left"
        g = SimpleNamespace(frame=400, screen=lambda: b"screen")
        obs = agent_game.observe(g, self.s)
        self.assertEqual(obs["exit_hint"]["direction"], "up")
        self.assertEqual(obs["players"]["2"]["clipped_edge"], "left")


class NativePackets(unittest.TestCase):
    def test_av_command(self):
        g = pgm.PGM.__new__(pgm.PGM)
        g.frame, g.fps = 0, 60

        def command(*args, expected):
            self.assertEqual(args, (7, 16, 64, 0, 0))
            self.assertEqual(expected, 448*224*4 + 735*4)
            g.frame += 1
            return bytes(pgm.VIDEO_BYTES) + bytes([1])*pgm.PCM_BYTES

        g._command = command
        v, a = g.step_av("left", "a")
        self.assertEqual((len(v), a[0], g.frame), (pgm.VIDEO_BYTES, 1, 1))
        with self.assertRaises(ValueError):
            g.step_av("left+right")
        g.fps = 59
        with self.assertRaises(ValueError):
            g.step_av()

    def test_reject_wrong_frame(self):
        g = pgm.PGM.__new__(pgm.PGM)
        g.frame, g.fps = 1, 60
        g._command = lambda *args, **kwargs: b""
        with self.assertRaises(RuntimeError):
            g.step_av()

    def test_motion_and_rejection(self):
        fields = [2039, 175, 65520, 3, 3] + [0]*10
        result = pgm.decode_motion(pack("<15I", *fields))
        self.assertEqual(result[28]["vertical_offset"], -16)
        for bad in (fields[:-1]+[1], [0, 0, 0, 0, 7]+[0]*10):
            with self.assertRaises(ValueError):
                pgm.decode_motion(pack("<15I", *bad))

    def test_feature_manifest_keeps_legacy_mode(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            exe = root / "kov2pgm.exe"
            exe.write_bytes(b"fixture")
            data = dict(protocol="PGM007A", source_sha256=pgm.TREE_SHA256,
                        exe_sha256=sha256(b"fixture").hexdigest())
            info = root / "build.json"
            info.write_text(json.dumps(data))
            self.assertEqual(pgm.verified_binary(exe), exe.resolve())
            with self.assertRaises(ValueError):
                pgm.realtime_binary(exe)
            data["features"] = ["duo-motion-v2", "av-60-v2"]
            info.write_text(json.dumps(data))
            self.assertEqual(pgm.realtime_binary(exe), exe.resolve())
