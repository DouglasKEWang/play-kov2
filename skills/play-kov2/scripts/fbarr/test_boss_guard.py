"""Pure no-ROM tests for the C arena and per-seat policy."""
from struct import pack
from unittest import TestCase
from unittest.mock import patch

if __package__:
    from . import boss_guard as guard, kov2_state, pgm, reactions
    from .boss_openings import OPENINGS
else:
    import boss_guard as guard
    import kov2_state
    import pgm
    import reactions
    from boss_openings import OPENINGS


def motion(x, y, mode=2, z=0, group=0):
    return dict(world_x=x, world_y=y, mode=mode, vertical_offset=z, attack_group=group)


def setup(chars=(5, 11, 6, 1)):
    players, actors, moves = {}, {}, {}
    for seat, char in enumerate(chars, 1):
        players[seat] = dict(character_id=char, position_valid=True, hp_pixels=128,
                             center_x=125, lane_y=176, lives_with_current=1)
        role = reactions.PLAYER_ROLES[char]
        actors[seat+35] = dict(role=role, form=role, hp=128)
        moves[seat+35] = motion(125, 192)
    s = dict(players=players, sprites=[], enemies=[], chapter=None)
    return s, actors, moves


def foe(triple, role, x, y, mode=2, slot=28, z=0, group=0):
    s, actors, moves = triple
    actors[slot] = dict(role=role, hp=352, form=role)
    moves[slot] = motion(x, y, mode, z, group)
    s["enemies"].append(dict(slot=slot-27, is_boss=False))


def sprite(shape):
    return [100, 90, 80, 81, 13, 0, shape]


class Halberd(TestCase):
    def prepare(self, chars=(5, 11, 6, 1)):
        self.s, self.c, self.m = setup(chars)
        foe((self.s, self.c, self.m), 46, 272, 119, mode=3)
        self.s["enemies"][0]["shape"] = 0x3DFFFB
        for i, p in self.s["players"].items():
            p["sprite_index"] = i-1
            self.s["sprites"].append(sprite(0x128018))
        self.guard = reactions.Defense(challenge=True)

    def tick(self, f, seats=None):
        return self.guard.poll(f, self.s, self.c, self.m, managed=seats)

    def test_kneel_and_confirm_stand_for_both_variants(self):
        for char in range(9):
            self.prepare((char, char+9, 11, 1))
            self.assertEqual(self.tick(0), dict.fromkeys(range(1, 5), pgm.DOWN | pgm.B))
            for i, p in self.s["players"].items():
                shape, height = guard.CROUCH[p["character_id"] % 9]
                body = self.s["sprites"][i-1]
                body[6], body[3] = shape, height
            for j in range(1, 15):
                self.assertEqual(self.tick(j), dict.fromkeys(range(1, 5), pgm.DOWN | pgm.B if j < 3 else 0))
            self.m[28]["mode"] = 2
            self.assertEqual(self.tick(15), dict.fromkeys(range(1, 5), pgm.B))
            self.assertEqual(self.tick(16), {})

    def test_no_unconfirmed_rise_after_hit_or_changed_control(self):
        self.prepare()
        self.tick(0)
        self.c[36]["hp"] -= 1
        self.s["players"][3]["open_panel"] = "items"
        self.m[28]["mode"] = 2
        # 2P never crouched. A fresh B could jump into a second attack.
        self.assertNotIn(pgm.B, self.tick(1, {1, 2, 3}).values())
        self.assertNotIn(4, self.guard.boss_guard.kneeling)
        self.assertFalse(self.tick(3))

    def test_need_confirmed_ground_charge(self):
        for bad in ("form", "role", "shape", "same_lane", "air", "paired", "panel"):
            self.prepare((5,))
            if bad == "role":
                self.c[28]["role"] = 40
            if bad == "form":
                self.c[28]["form"] = 40
            if bad == "shape":
                self.s["enemies"][0]["shape"] = 0x3DFB3D
            if bad == "same_lane":
                self.m[28]["world_y"] = 192
            if bad == "air":
                self.m[28]["vertical_offset"] = -50
            if bad == "paired":
                foe((self.s, self.c, self.m), 42, 90, 90, slot=29)
            if bad == "panel":
                self.s["players"][1]["open_panel"] = "items"
            self.assertNotEqual(self.tick(0).get(1), pgm.DOWN | pgm.B)


class PartyMotion(TestCase):
    def test_motion_and_legacy_agree(self):
        def row(k):
            return pack("<5I", 100+k, 199, 65535, 3, 2 if k == 28 else 0)
        all_slots = pgm.decode_motion(b"".join(map(row, range(28, 40))), party=True)
        old = pgm.decode_motion(b"".join(map(row, (28, 36, 37))))
        self.assertEqual(old, {k: all_slots[k] for k in old})
        self.assertEqual(all_slots[39]["vertical_offset"], -1)
        self.assertEqual(all_slots[29]["world_x"], 129)
        with self.assertRaises(ValueError):
            pgm.decode_motion(row(28)*12, party=True)

    def test_all_eighteen_heroes_on_any_seat(self):
        for char in range(18):
            data = setup([char]*4)
            foe(data, 44, 285, 195, mode=3, z=-67)
            out = reactions.Defense(challenge=True).poll(2, *data)
            self.assertEqual(out, dict.fromkeys([1, 2, 3, 4], pgm.RIGHT | pgm.C))

    def test_separate_directions_and_unthreatened_seats(self):
        data = setup()
        data[2][36] = motion(80, 195)
        data[2][37] = motion(290, 195)
        data[2][38] = motion(189, 235)
        data[2][39] = motion(189, 190)
        foe(data, 44, 154, 190, mode=3, z=-60, slot=32)
        self.assertEqual(reactions.Defense(challenge=True).poll(2, *data),
                         {1: pgm.RIGHT | pgm.C, 2: pgm.LEFT | pgm.C, 4: pgm.LEFT | pgm.C})

    def test_missing_and_unconfirmed_players_do_not_act(self):
        data = setup()
        foe(data, 41, 142, 194)
        s, actors, moves = data
        s["players"][1]["open_panel"] = "items"
        actors[37]["form"] = 39
        moves[38]["vertical_offset"] = -1
        actors[39]["hp"] = 0
        self.assertEqual(reactions.Defense(challenge=True).poll(1, *data), {})
        del moves[38]["vertical_offset"]
        self.assertEqual(reactions.Defense(challenge=True).poll(2, *data), {})

    def test_two_opposite_threats_choose_a_lane(self):
        data = setup((5,))
        foe(data, 44, 151, 192, mode=3, z=-70)
        foe(data, 29, 82, 193, mode=3, group=2, slot=29)
        self.assertEqual(reactions.Defense(challenge=True).poll(1, *data), {1: pgm.DOWN})

    def test_party_and_fresh_start(self):
        data = setup((5, 11))
        foe(data, 29, 443, 168)
        foe(data, 24, 433, 168, mode=3, slot=29)
        s, actors, moves = data
        s["sprites"] = [sprite(0x245712)]
        policy = reactions.Defense(challenge=True)
        for i in range(19):
            self.assertEqual(policy.poll(i, *data), {})
        for i in range(19, 23):
            self.assertEqual(policy.poll(i, *data)[2], pgm.RIGHT | pgm.B)
        self.assertEqual(policy.poll(23, *data)[1], pgm.RIGHT)
        actors[36]["hp"] -= 9
        self.assertEqual(policy.poll(24, *data), {2: pgm.RIGHT})
        self.assertEqual(policy.poll(0, *data), {})
        s["transition"] = "scoreboard"
        self.assertEqual(policy.poll(1, *data), {})
        self.assertFalse(policy.boss_guard.active)

    def test_lost_source_or_reversed_side_releases_guard(self):
        data = setup((5,))
        foe(data, 44, 255, 192, mode=3, z=-60, slot=30)
        policy = reactions.Defense(challenge=True)
        self.assertEqual(policy.poll(0, *data), {1: pgm.RIGHT | pgm.C})
        data[2][30]["world_x"] = 45
        self.assertEqual(policy.poll(1, *data), {})
        data[1][30]["hp"] = 0
        self.assertEqual(policy.poll(2, *data), {})
        self.assertFalse(policy.boss_guard.active)

    def test_no_visible_source_and_border_rules(self):
        data = setup((5,))
        foe(data, 41, 140, 226)
        data[2][36]["world_y"] = 235
        hidden = dict(data[0], enemies=[])
        policy = reactions.Defense(challenge=True)
        self.assertEqual(policy.poll(0, hidden, *data[1:]), {})
        self.assertEqual(policy.poll(1, *data), {1: pgm.UP})

    def test_selective_protection_never_writes_unassigned_seats(self):
        s, c, m = setup()
        foe((s, c, m), 41, 140, 192)

        class ReadOnly:
            frame = 11
            party_motion_available = True
            def party_motion(self):
                return m

            def combat(self):
                return c

            def ram(self):
                return b""

        policy = reactions.Defense(challenge=True)
        game = ReadOnly()
        pads = (pgm.LEFT, pgm.A, pgm.B, pgm.RIGHT | pgm.A)
        with patch.object(kov2_state, "read_ram", return_value=s):
            self.assertEqual(policy.protect(game, pads, seats={1, 3}),
                             (pgm.DOWN, pgm.A, pgm.DOWN, pgm.RIGHT | pgm.A))
            self.assertEqual(set(policy.reasons), {1, 3})
            self.assertEqual(set(policy.boss_guard.busy), {1, 3})
            game.frame += 1
            self.assertEqual(policy.protect(game, pads, seats=set()), pads)
            self.assertFalse(policy.boss_guard.busy)
            with self.assertRaises(ValueError):
                policy.protect(game, pads, seats={5})
            game.party_motion_available = False
            with self.assertRaises(ValueError):
                policy.protect(game, pads, seats={3})

    def test_ordinary_lu_bu_blocks_on_release_not_at_the_start_of_charge(self):
        data = setup([5])
        foe(data, 40, 448, 168, mode=3)
        policy = reactions.Defense(challenge=True)
        data[0]["sprites"] = [sprite(0x3DF22F)]
        for t in range(3):
            self.assertEqual(policy.poll(t, *data), {})
        data[0]["sprites"] = []
        data[2][28]["mode"] = 2
        self.assertEqual(policy.poll(3, *data), {1: pgm.RIGHT | pgm.C})
        self.assertEqual(policy.poll(9, *data), {})

    def test_true_lu_bu_run_releases_and_represses_only_that_seat(self):
        data = setup([5, 11])
        foe(data, 46, 40, 192, mode=3)
        data[2][36]["world_x"] = 386
        data[0]["sprites"] = [sprite(0x3E2982)]
        policy = reactions.Defense(challenge=True)
        for t in range(8):
            self.assertEqual(policy.poll(t, *data), {1: 0 if 4 <= t < 7 else pgm.RIGHT})

    def test_true_lu_bu_needs_matching_body_and_current_motion(self):
        data = setup([5])
        foe(data, 46, 448, 168, mode=3)
        s, actors, motion = data
        s["enemies"] = []
        policy = reactions.Defense(challenge=True)
        self.assertEqual(policy.poll(0, *data), {})
        s["sprites"] = [sprite(0x3DE92B)]
        self.assertEqual(policy.poll(1, *data), {1: pgm.RIGHT | pgm.UP})
        actors[28]["role"] = 36
        self.assertEqual(policy.poll(2, *data), {})
        actors[28]["role"] = 46
        motion[28]["mode"] = 2
        self.assertEqual(policy.poll(3, *data), {})

    def test_true_lu_bu_takes_a_different_direction_per_seat(self):
        data = setup([5, 11, 1, 6])
        foe(data, 46, 320, 192, mode=6)
        data[2][37].update(world_x=520)
        data[2][38].update(world_y=225)
        data[2][39].update(world_x=302)
        policy = reactions.Defense(challenge=True)
        self.assertEqual(policy.poll(0, *data), {1: pgm.LEFT | pgm.B, 2: pgm.RIGHT | pgm.B})
        for f in (1, 2, 3, 4):
            out = policy.poll(f, *data)
        self.assertEqual(out, {1: pgm.LEFT, 2: pgm.RIGHT})
        data[0]["sprites"] = [sprite(0x3DFB3D)]
        data[2][28]["mode"] = 3
        self.assertEqual(policy.poll(12, *data), {4: pgm.LEFT | pgm.B})

    def test_second_attack_can_interrupt_a_guard_on_only_one_seat(self):
        data = setup([5, 11])
        s, actors, moves = data
        moves[37]["world_y"] = 229
        foe(data, 40, 216, 196, mode=3)
        policy = reactions.Defense(challenge=True)
        s["sprites"] = [sprite(0x3D20DC)]
        self.assertEqual(policy.poll(10, *data), {1: pgm.RIGHT | pgm.C})
        s["sprites"] = []
        moves[28]["mode"] = 2
        policy.poll(11, *data)
        s["sprites"] = [sprite(0x3D17A5)]
        moves[28]["mode"] = 3
        self.assertEqual(policy.poll(12, *data), {1: pgm.UP})
        actors[36]["hp"] -= 1
        self.assertEqual(policy.poll(13, *data), {})

    def test_reappearing_spear_chooses_a_lane_at_the_wall(self):
        data = setup()
        s, _, moves = data
        foe(data, 46, 320, 192, mode=2)
        moves[37]["world_x"] = 519
        moves[38]["world_y"] = 229
        moves[39]["world_x"] = 300
        s["players"][1]["center_x"] = 28
        policy = reactions.Defense(challenge=True)
        self.assertEqual(policy.poll(10, *data), {})
        moves[28]["mode"] = 6
        self.assertEqual(policy.poll(11, *data),
                         {1: pgm.DOWN, 2: pgm.RIGHT | pgm.B, 4: pgm.UP})
        for t in range(12, 16):
            out = policy.poll(t, *data)
        self.assertEqual(out, {1: pgm.DOWN, 2: pgm.RIGHT, 4: pgm.UP})
        moves[28]["mode"] = 2
        policy.poll(16, *data)
        self.assertIn(4, policy.reasons)
        self.assertEqual(policy.poll(20, *data), {})
        self.assertFalse(any(v.action for v in policy.boss_guard.follow.values()))

    def test_lu_bu_near_thunder_uses_lane_or_a_facing_parry(self):
        for sign, side in ((1, pgm.RIGHT), (-1, pgm.LEFT)):
            data = setup([5, 11])
            s, _, moves = data
            moves[37]["world_y"] = 160
            foe(data, 40, 125 + sign*112, 192, mode=3)
            s["sprites"] = [sprite(0x3DF22F)]
            policy = reactions.Defense(challenge=True)
            policy.poll(1, *data)
            moves[28]["mode"] = 2
            s["sprites"] = []
            self.assertEqual(policy.poll(2, *data), {1: side | pgm.C, 2: pgm.DOWN})

    def test_teleport_cancels_old_direction_but_not_an_airborne_action(self):
        data = setup([5, 11])
        s, _, moves = data
        foe(data, 46, 403, 192, mode=3)
        s["sprites"] = [sprite(0x3DE92B)]
        policy = reactions.Defense(challenge=True)
        self.assertEqual(policy.poll(1, *data), dict.fromkeys((1, 2), pgm.RIGHT | pgm.UP))
        s["sprites"] = []
        moves[37]["vertical_offset"] = -3
        moves[28].update(mode=6, world_x=325)
        self.assertEqual(policy.poll(2, *data),
                         {1: pgm.LEFT | pgm.B, 2: pgm.RIGHT | pgm.UP})
        data[1][28]["hp"] = 0
        self.assertEqual(policy.poll(3, *data), {})
        self.assertFalse(policy.boss_guard.follow)

    def test_charged_followup_requires_current_actor_and_no_menu(self):
        data = setup([5])
        s, actors, moves = data
        foe(data, 46, 320, 192, mode=3)
        moves[36]["world_y"] = 170
        s["sprites"] = [sprite(0x3DEDAD)]
        policy = reactions.Defense(challenge=True)
        self.assertEqual(policy.poll(20, *data), {1: pgm.DOWN})
        moves[28]["mode"] = 2
        s["sprites"] = []
        self.assertEqual(policy.poll(21, *data), {1: pgm.RIGHT | pgm.DOWN | pgm.B})
        s["players"][1]["open_panel"] = "items"
        self.assertEqual(policy.poll(22, *data), {})
        self.assertFalse(policy.boss_guard.follow)
        actors[28]["role"] = 40
        s["players"][1]["open_panel"] = None
        self.assertEqual(policy.poll(23, *data), {})

    def test_ice_strike_is_a_new_pose_even_within_the_same_mode(self):
        for enemy_x, side in ((260, pgm.RIGHT), (30, pgm.LEFT)):
            s, actors, moves = setup([5, 11])
            moves[37]["world_y"] = 225
            foe((s, actors, moves), 46, enemy_x, 192, mode=3, z=-62)
            policy = reactions.Defense(challenge=True)
            self.assertEqual(policy.poll(10, s, actors, moves), {})
            s["sprites"] = [sprite(0x3D8E1B)]
            self.assertEqual(policy.poll(11, s, actors, moves), {1: side | pgm.C})
            moves[28]["world_x"] = 250 if side == pgm.LEFT else 30
            self.assertEqual(policy.poll(12, s, actors, moves), {})

    def test_ice_strike_needs_the_right_height_and_must_not_break_a_run(self):
        data = setup([5])
        s, _, moves = data
        foe(data, 46, 403, 192, mode=3)
        s["sprites"] = [sprite(0x3E2982)]
        policy = reactions.Defense(challenge=True)
        self.assertEqual(policy.poll(4, *data), {1: pgm.LEFT})
        s["sprites"] = [sprite(0x3D8E1B)]
        moves[28].update(world_x=244, vertical_offset=-62)
        self.assertEqual(policy.poll(5, *data), {1: pgm.LEFT})
        moves[28]["vertical_offset"] = -35
        self.assertEqual(policy.poll(8, *data), {})

    def test_true_lu_bu_ground_chase_has_a_facing_check(self):
        for shape, distance in [(0x3D20DC, 123), (0x3D47F7, 160)]:
            s, actors, moves = setup()
            moves[37]["world_y"] = 226
            moves[38]["mode"] = 8
            moves[39]["world_x"] += distance*2
            foe((s, actors, moves), 46, 125+distance, 192, mode=3)
            s["sprites"] = [sprite(shape)]
            policy = reactions.Defense(challenge=True)
            self.assertEqual(policy.poll(1, s, actors, moves),
                             {1: pgm.RIGHT | pgm.C, 4: pgm.LEFT | pgm.C})

    def test_low_lance_near_screen_edge_can_interrupt_a_retreat(self):
        s, actors, moves = setup([5, 11])
        s["players"][1]["center_x"] = 180
        s["players"][2]["center_x"] = 240
        moves[36].update(world_x=1528, world_y=220)
        moves[37].update(world_x=1610, world_y=220)
        foe((s, actors, moves), 46, 1828, 220, mode=3)
        s["sprites"] = [sprite(0x3E2982)]
        policy = reactions.Defense(challenge=True)
        self.assertEqual(policy.poll(42, s, actors, moves), {1: pgm.LEFT})
        moves[28].update(world_x=1346, mode=6)
        s["sprites"] = [sprite(0x3CE75C)]
        self.assertEqual(policy.poll(43, s, actors, moves), {1: pgm.UP, 2: pgm.UP})
        moves[28]["mode"] = 2
        policy.poll(44, s, actors, moves)
        moves[28].update(world_x=1728, mode=6)
        # The screen-relative test does not mistake the arena's world x for the wall.
        self.assertEqual(policy.poll(45, s, actors, moves)[1], pgm.LEFT | pgm.B)

    def test_rider_closes_only_the_upper_lane_on_an_ordinary_ice_jump(self):
        s, actors, moves = setup()
        foe((s, actors, moves), 40, 444, 188, mode=3)
        foe((s, actors, moves), 42, 422, 187, mode=3, slot=29)
        s["sprites"] = [sprite(0x3DFB3D)]
        moves[37]["world_y"] = 182
        moves[38]["world_y"] = 226
        moves[39]["world_x"] = 320
        policy = reactions.Defense(challenge=True)
        self.assertEqual(policy.poll(0, s, actors, moves), {1: pgm.DOWN, 2: pgm.UP})
        self.assertEqual(reactions.Defense().poll(0, s, actors, moves), {})

    def test_rider_must_be_a_live_confirmed_enemy_beside_lu_bu(self):
        for variant in ("not seen", "no hp", "player", "other lane", "too far", "on foot"):
            with self.subTest(variant=variant):
                s, actors, moves = setup([5])
                foe((s, actors, moves), 40, 444, 185, mode=3)
                foe((s, actors, moves), 42, 424, 185, mode=3, slot=29)
                s["sprites"] = [sprite(0x3E2982)]
                if variant == "not seen":
                    s["enemies"].pop()
                elif variant == "no hp":
                    actors[29]["hp"] = 0
                elif variant == "player":
                    actors[37], moves[37] = actors.pop(29), moves.pop(29)
                elif variant == "other lane":
                    moves[29]["world_y"] = 220
                elif variant == "too far":
                    moves[29]["world_x"] = 320
                else:
                    actors[29]["role"] = 45
                policy = reactions.Defense(challenge=True)
                self.assertEqual(policy.poll(0, s, actors, moves), {1: pgm.UP})

    def test_true_lu_bu_and_rider_crossing_uses_each_seats_position(self):
        data = setup()
        s, _, moves = data
        foe(data, 46, 450, 180, mode=3)
        foe(data, 42, 448, 180, mode=2, slot=29)
        s["sprites"] = [sprite(0x3DE92B)]
        moves[37]["world_x"] = 775
        moves[38]["world_y"] = 203
        moves[39].update(world_y=221, world_x=90)
        s["players"][4]["center_x"] = 36
        policy = reactions.Defense(challenge=True)
        self.assertEqual(policy.poll(0, *data),
                         {1: pgm.RIGHT, 2: pgm.LEFT, 3: pgm.RIGHT | pgm.UP, 4: pgm.UP})
        for f in range(1, 8):
            out = policy.poll(f, *data)
            if 4 <= f < 7:
                self.assertEqual((out[1], out[2], out[4]), (0, 0, pgm.UP))
            else:
                self.assertEqual((out[1], out[2]), (pgm.RIGHT, pgm.LEFT))
        moves[36]["world_x"], moves[37]["world_x"] = 290, 670
        moves[28]["mode"], moves[29]["mode"] = 2, 3
        s["sprites"] = []
        out = policy.poll(8, *data)
        self.assertEqual((out[1], out[2]), (pgm.DOWN, pgm.DOWN))

    def test_no_new_dash_into_charging_rider_or_after_lost_tracking(self):
        data = setup([5])
        foe(data, 46, 450, 180, mode=3)
        foe(data, 42, 430, 180, mode=3, slot=29)
        data[0]["sprites"] = [sprite(0x3DE92B)]
        self.assertEqual(reactions.Defense(challenge=True).poll(0, *data), {1: pgm.RIGHT | pgm.UP})
        data[2][29]["mode"] = 2
        data[2][36]["world_x"] = 225
        data[0]["sprites"] = [sprite(0x3DF22F)]
        policy = reactions.Defense(challenge=True)
        for f in range(8):
            self.assertEqual(policy.poll(f, *data), {1: pgm.RIGHT})
        data[2][29]["world_x"] = 470
        self.assertEqual(reactions.Defense(challenge=True).poll(0, *data), {1: pgm.RIGHT | pgm.UP})

    def test_after_ice_strike_avoid_the_second_bolt_only_in_open_space(self):
        data = setup()
        s, actors, moves = data
        foe(data, 46, 235, 240, mode=3)
        foe(data, 42, 100, 180, mode=3, slot=29)
        s["sprites"] = [sprite(0x3DD6C6)]
        for seat in range(1, 5):
            moves[35+seat]["world_y"] = 240
            s["players"][seat]["center_x"] = 200
        moves[37]["world_x"] = 345
        s["players"][3]["center_x"] = 36
        moves[39]["mode"] = 8
        self.assertEqual(reactions.Defense(challenge=True).poll(0, *data),
                         {1: pgm.UP | pgm.LEFT, 2: pgm.UP | pgm.RIGHT})
        actors[29]["hp"] = 0
        self.assertEqual(reactions.Defense(challenge=True).poll(0, *data), {})

    def test_do_not_dodge_off_a_clear_lane_into_the_elephant_behind(self):
        data = setup([5, 11])
        foe(data, 46, 285, 247, mode=3)
        foe(data, 42, 36, 180, mode=3, slot=29)
        data[0]["sprites"] = [sprite(0x3DFB3D)]
        data[2][36]["world_y"], data[2][37]["world_y"] = 230, 245
        self.assertEqual(reactions.Defense(challenge=True).poll(0, *data), {2: pgm.UP})

    def test_lower_edge_retreat_needs_room_and_does_not_restart_on_teleport(self):
        data = setup([5, 11])
        foe(data, 46, 1320, 222, mode=3)
        foe(data, 42, 1280, 196, mode=2, slot=29)
        s, _, moves = data
        for slot in (36, 37):
            moves[slot].update(world_x=1480, world_y=222)
        s["players"][1]["center_x"] = 206
        s["players"][2]["center_x"] = 399
        s["sprites"] = [sprite(0x3DE92B)]
        policy = reactions.Defense(challenge=True)
        self.assertEqual(policy.poll(0, *data), {1: pgm.LEFT | pgm.UP, 2: pgm.LEFT | pgm.UP})
        moves[28]["mode"] = 2
        s["sprites"] = []
        self.assertEqual(policy.poll(1, *data), {1: pgm.RIGHT, 2: pgm.LEFT | pgm.UP | pgm.B})
        moves[28].update(mode=6, world_x=1295)
        self.assertEqual(policy.poll(2, *data), {1: pgm.RIGHT, 2: pgm.UP})

    def test_rider_stomp_requires_attack_pose_distance_and_lower_lane(self):
        data = setup()
        foe(data, 42, 248, 241, mode=3, slot=29)
        data[2][36]["world_y"] = 247
        data[2][38].update(world_x=24, world_y=241)
        data[2][39].update(world_x=350, world_y=235)
        policy = reactions.Defense(challenge=True)
        self.assertEqual(policy.poll(4, *data), {})
        data[0]["sprites"] = [sprite(0x418897)]
        self.assertEqual(policy.poll(5, *data), {1: pgm.UP, 4: pgm.UP})
        data[1][29]["hp"] = 0
        self.assertEqual(policy.poll(6, *data), {})

    def test_teleport_does_not_send_a_player_into_the_elephant(self):
        data = setup([5, 11])
        foe(data, 46, 220, 181, mode=2)
        foe(data, 42, 550, 180, mode=2, slot=29)
        data[2][36].update(world_x=420, world_y=181)
        data[2][37].update(world_x=20, world_y=181)
        policy = reactions.Defense(challenge=True)
        self.assertEqual(policy.poll(0, *data), {})
        data[2][28]["mode"] = 6
        self.assertEqual(policy.poll(1, *data), {1: pgm.DOWN, 2: pgm.LEFT | pgm.B})

    def test_facing_alone_is_not_enough_for_a_rush(self):
        data = setup([5])
        foe(data, 26, 262, 182, mode=3)
        policy = reactions.Defense(challenge=True)
        self.assertEqual(policy.poll(0, *data), {})
        data[0]["sprites"] = [sprite(0x25889D)]
        self.assertEqual(policy.poll(1, *data), {1: pgm.DOWN})

    def test_fixture_coverage_and_no_hidden_spending(self):
        self.assertEqual({i for row in guard.GRID for i in row}, set(OPENINGS))
        self.assertEqual(len(OPENINGS), 20)
        for maximum, first, after, sequence in OPENINGS.values():
            self.assertTrue(0 < after < maximum)
            self.assertTrue(0 < first < 1200)
            self.assertTrue(any((a | b) & pgm.A for n, a, b in sequence))
            for n, a, b in sequence:
                self.assertGreater(n, 0)
                for pad in (a, b):
                    self.assertFalse(pgm.keymask(pad) & (pgm.B | pgm.D | pgm.COIN | pgm.START))
