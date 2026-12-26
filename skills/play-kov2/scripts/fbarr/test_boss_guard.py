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
