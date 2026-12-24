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
