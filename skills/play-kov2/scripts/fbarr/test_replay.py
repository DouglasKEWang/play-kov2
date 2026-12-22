"""Offline replay scheduling and input-log tests. No emulator files required."""
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

if __package__:
    from . import replay
else:
    import replay


def expand(rows):
    return [(a, b) for n, a, b in rows for _ in range(n)]


class Recorder:
    """Record the scheduler's output without emulating gameplay."""

    def __init__(self):
        self.region = 0
        self.fps = 60
        self.history = []
        self.slots = {}
        self.discarded = []

    @property
    def frame(self):
        return len(self.history)

    def step(self, n, a, b):
        self.history.extend([(a, b)] * n)

    def screen(self):
        if self.frame in replay.CHECKS:
            return replay.CHECKS[self.frame][0]
        if self.frame == replay.HIT and self.history[replay.FORK] == (0, 0):
            return replay.NEUTRAL_SIGNATURE
        if self.frame == replay.DAM_HIT and self.history[replay.DAM_FORK + 96] == (32, 64):
            return replay.DAM_BASIC
        if any(self.frame in route for route in replay.RELAY_POINTS.values()):
            segment = self.history[replay.RELAY_FORK:]
            for branch, (sequence, _) in replay.RELAY_CONTROLS.items():
                checks = replay.RELAY_POINTS[branch]
                if self.frame in checks and segment == expand(sequence)[:len(segment)]:
                    return checks[self.frame][0]
            return replay.RELAY_CHECKS[self.frame][0]
        if self.frame in replay.RIVER_CHECKS:
            return replay.RIVER_CHECKS[self.frame][0]
        if self.frame in replay.ROOM_CHECKS:
            return replay.ROOM_CHECKS[self.frame][0]
        if self.frame in replay.LIGHTNING_CHECKS:
            return replay.LIGHTNING_CHECKS[self.frame][0]
        if self.frame in replay.CHAPTER_CHECKS:
            return replay.CHAPTER_CHECKS[self.frame][0]
        if self.frame == replay.COMBO_HIT and self.history[replay.COMBO_FORK] == (0, 0):
            return replay.COMBO_NEUTRAL
        if self.frame in replay.COMBO_CHECKS:
            return replay.COMBO_CHECKS[self.frame][0]
        return replay.SIGNATURES[self.frame]

    def save(self, slot):
        self.slots[slot] = self.frame

    def load(self, slot):
        pos = self.slots[slot]
        self.discarded.append(self.history[pos:])
        del self.history[pos:]


class LogTests(unittest.TestCase):
    def test_known_input_and_exact_boss_timing(self):
        rows = replay.read_inputs()
        normalized = json.dumps(rows, separators=(",", ":")).encode("ascii")
        self.assertEqual(hashlib.sha256(normalized).hexdigest(),
                         "b8d6498389023d67ec43f5d887c394627193e96cf1291bd06866af60c9a5644e")
        self.assertEqual(len(rows), 1087)
        keys = expand(rows)
        self.assertEqual(len(keys), 10761)
        self.assertEqual(keys[10559:10600], [(0, 272)] * 19 + [(0, 0)] * 22)
        self.assertEqual(keys[10600:10638], expand([
            (2, 0, 16), (2, 0, 0), (4, 0, 16), (2, 0, 80), (28, 0, 0)]))
        self.assertEqual(keys[10638:10705], expand([
            (12, 4, 272), (6, 20, 0), (25, 20, 272), (24, 20, 0)]))

    def test_extra_input_is_only_the_second_segment(self):
        rows = replay.read_inputs(replay.CHAPTER_LOG, frames=replay.CHAPTER_TWO - replay.FINISH)
        normalized = json.dumps(rows, separators=(",", ":")).encode("ascii")
        self.assertEqual(hashlib.sha256(normalized).hexdigest(),
                         "42c824e7c658c13e4821f584957bd04114537145295c4d10420964af039ea09b")
        self.assertEqual(len(rows), 800)
        extra = expand(rows)
        self.assertEqual(len(extra), 7890)
        keys = expand(replay.read_inputs()) + extra
        self.assertEqual(len(keys), 18651)
        self.assertEqual(keys[12572:12576], [(512, 512)] * 4)
        self.assertEqual(keys[12765:12769], [(0, 512)] * 4)
        self.assertEqual(keys[13500:13508], [(0, 16)] * 4 + [(272, 512)] * 4)
        self.assertEqual(keys[14179:14184], [(128, 0)] * 5)
        self.assertEqual(keys[14357:14362], [(0, 128)] * 5)
        with self.assertRaises(ValueError):
            replay.read_inputs(replay.CHAPTER_LOG)

    def test_optional_segment_reaches_chapter_two(self):
        expected_rows = replay.read_inputs() + replay.read_inputs(
            replay.CHAPTER_LOG, frames=replay.CHAPTER_TWO - replay.FINISH)
        for every, compare in ((1, False), (4, True)):
            g = Recorder()
            shown = []
            with patch.object(replay, "crc32", lambda frame: frame), patch.object(
                replay, "read_ram", None
            ):
                result = replay.replay(
                    g, every=every, compare=compare, chapter_two=True,
                    preview=lambda g, a, b, label: shown.append((g.frame, label))
                )
            self.assertEqual(g.history, expand(expected_rows))
            self.assertEqual(g.discarded, [[(0, 0)] * 41] if compare else [])
            self.assertEqual([n for n, text in shown if not text.startswith("对照")],
                             [n for n in range(1, 18652) if n % every == 0 or n == 18651])
            self.assertIn("第二章", shown[-1][1])
            self.assertEqual([x["frame"] for x in result if x["frame"] > replay.FINISH],
                             list(replay.CHAPTER_CHECKS))
            self.assertEqual(result[-1]["frame"], 18651)

    def test_unexpected_chapter_picture_stops_before_vote(self):
        g = Recorder()
        with patch.object(replay, "crc32", lambda frame: 0 if g.frame == 14179 else frame), \
                patch.object(replay, "read_ram", None), self.assertRaisesRegex(RuntimeError, "14179"):
            replay.replay(g, chapter_two=True, compare=False)
        self.assertEqual(g.frame, 14179)

    def test_combo_input_and_optional_control(self):
        rows = replay.read_inputs(replay.COMBO_LOG, frames=replay.COMBO_END - replay.CHAPTER_TWO)
        normalized = json.dumps(rows, separators=(",", ":")).encode("ascii")
        self.assertEqual(hashlib.sha256(normalized).hexdigest(),
                         "1f173ba948ee7e7162e9e4c53d2aee1951874e73117728d1896b0d0a5be804f5")
        self.assertEqual(len(rows), 572)
        self.assertEqual(len(expand(rows)), 3349)
        keys = expand(replay.read_inputs() + replay.read_inputs(
            replay.CHAPTER_LOG, frames=replay.CHAPTER_TWO - replay.FINISH) + rows)
        self.assertEqual(keys[21507:21749], expand([(4, 4, 0), (4, 136, 0), (234, 0, 0)]))
        self.assertEqual(keys[21749:21810], expand([(56, 0, 32), (5, 0, 16)]))
        self.assertEqual(keys[21810:21849], expand([(3, 0, 8), (4, 0, 132), (32, 0, 0)]))
        for compare in (False, True):
            g = Recorder()
            shown = []
            with patch.object(replay, "crc32", lambda frame: frame), patch.object(
                replay, "read_ram", None
            ):
                reports = replay.replay(
                    g, every=4, compare=compare, combo=True,
                    preview=lambda g, a, b, text: shown.append((g.frame, text))
                )
            self.assertEqual(g.frame, 22000)
            self.assertEqual(g.history, keys)
            self.assertEqual(g.discarded, [[(0, 0)] * 41, [(0, 0)] * 39] if compare else [])
            self.assertEqual([x["frame"] for x in reports if x["branch"] == "neutral"],
                             [10600, 21849] if compare else [])
            self.assertEqual([n for n, label in shown if not label.startswith("对照")],
                             list(range(4, 22001, 4)))
            self.assertEqual(reports[-1]["frame"], 22000)

    def test_recruit_and_score_are_checked_independently(self):
        self.assertEqual(replay._chapter_reference(13504)["fire"], [0, 1])
        self.assertEqual(replay._chapter_reference(13568)["fire"], [0, 0])
        self.assertEqual(replay._chapter_reference(16553)["recruit"], [0, 0])
        self.assertEqual(replay._chapter_reference(16941)["recruit"], [1, 0])
        self.assertEqual(replay._chapter_reference(16941)["water"], [0, 1])
        self.assertEqual(replay._chapter_reference(18189), {"score": [749900, 259800]})
        players = [{"gauge_full": 0}, {"gauge_full": 0}]
        attack = replay._combo_reference(21849, False, {}, players, {})
        idle = replay._combo_reference(21849, True, {}, players, {})
        self.assertEqual(attack["score"][1] - idle["score"][1], 3000)
        self.assertEqual(attack["gauge_full"], [0, 0])
        self.assertEqual(idle["gauge_full"], [0, 1])
        end = replay._combo_reference(22000, False, {}, players, {})
        self.assertEqual(end["gauge_pixels"], [0, 24])

    def test_room_and_lightning_logs_share_the_prefix(self):
        cases = [
            (replay.ROOM_LOG, 4423, 709,
             "2d5a0885fbf7a6ca45a090162e41d5964cd4c747933f129ed48d275915db7a2f"),
            (replay.LIGHTNING_LOG, 4542, 753,
             "1f2e5b2c8448bffd1b2891d7ecb5d41af59056d0edfc7cc9e09504b5f6f67ce7"),
        ]
        for path, frames, count, digest in cases:
            rows = replay.read_inputs(path, frames=frames)
            self.assertEqual(len(rows), count)
            raw = json.dumps(rows, separators=(",", ":")).encode("ascii")
            self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)
        normal = expand(replay._plan(False, False, True, False)[0])
        electric = expand(replay._plan(False, False, False, True)[0])
        self.assertEqual(len(normal), 26423)
        self.assertEqual(len(electric), 26049)
        self.assertEqual(normal[:21507], electric[:21507])
        self.assertNotEqual(normal[21507:21515], electric[21507:21515])
        self.assertEqual([a for a, _ in electric[25141:25149]], [16] * 4 + [160] * 4)
        # The nine input pulses and initial rests are identical across both rooms.
        sequence = expand([
            (4, 64, 0), (26, 0, 0), (4, 64, 0), (26, 0, 0), (4, 0, 64), (122, 0, 0),
            *([(4, 0, 64), (31, 0, 0)] * 3), *([(4, 64, 0), (31, 0, 0)] * 2),
            (4, 0, 64), (45, 0, 0)
        ])
        self.assertEqual(normal[25746:26156], sequence)
        self.assertEqual(electric[25428:25838], sequence)

    def test_two_distinct_room_endpoints(self):
        for lightning, end, has_combo in ((False, 26423, True), (True, 26049, False)):
            g = Recorder()
            events = []
            with patch.object(replay, "crc32", lambda frame: frame), patch.object(
                replay, "read_ram", None
            ):
                reports = replay.replay(
                    g, room=not lightning, lightning=lightning,
                    preview=lambda g, a, b, label: events.append((g.frame, label))
                )
            checks = replay.LIGHTNING_CHECKS if lightning else replay.ROOM_CHECKS
            self.assertEqual(g.frame, end)
            self.assertEqual(events[-1][0], end)
            self.assertIn("流马", events[-1][1])
            frames = [item["frame"] for item in reports]
            self.assertEqual(frames[-len(checks):], list(checks))
            self.assertEqual(replay.COMBO_HIT in frames, has_combo)
            self.assertEqual(len(g.discarded), 1 if lightning else 2)
            self.assertEqual(reports[-1]["frame"], end)

    def test_no_conflicting_routes_and_no_premature_horse(self):
        for flag in ("room", "combo"):
            g = Recorder()
            with self.assertRaises(ValueError):
                replay.replay(g, lightning=True, **{flag: True})
            self.assertEqual(g.frame, 0)
        for frame in (26374, 25991, 26423, 26049):
            checks = replay._room_reference(frame, {"enemies": []}, [{}, {}], [{}, {}], {})
            self.assertEqual(checks["horse"], [int(frame in (26423, 26049)), 0])

    def test_river_append_and_controls(self):
        delta = replay.read_inputs(replay.RIVER_LOG, frames=replay.RIVER_END - replay.ROOM_END)
        basic = replay.read_inputs(replay.DAM_CONTROL_LOG, frames=replay.DAM_HIT - replay.DAM_FORK)
        for rows, count, sha in (
            (delta, 1860, "e30e4b52c7fdc5700b5ac8464c1b6dd272d03fc5940ee759f9fdbeb28a35228a"),
            (basic, 58, "6731c28a779498c14f61e5b985af292b9aba8ac3e90e9d5453705b2bb7a6c6c4"),
        ):
            payload = json.dumps(rows, separators=(",", ":")).encode("ascii")
            self.assertEqual((len(rows), hashlib.sha256(payload).hexdigest()), (count, sha))
        prefix = expand(replay._plan(False, False, True, False)[0])
        keys = prefix + expand(delta)
        self.assertEqual(len(keys), 40581)
        self.assertEqual(keys[26942:26946], [(512, 0)] * 4)
        self.assertEqual(keys[28735:28745], [(64, 0)] * 5 + [(0, 64)] * 5)
        skills = keys[33878:34078]
        self.assertEqual(skills[:4], [(512, 8)] * 4)
        self.assertEqual([a for a, b in skills[107:119]], [8]*4 + [40]*4 + [96]*4)
        self.assertEqual([b for a, b in skills[96:104]], [8]*4 + [68]*4)
        for seat, start in enumerate((107, 96)):
            baseline = [buttons[seat] for buttons in expand(basic)]
            self.assertEqual(baseline[:start], [buttons[seat] for buttons in skills[:start]])
            self.assertEqual(baseline[start:], [64 if i % 8 < 4 else 0 for i in range(200-start)])
        self.assertEqual([b for a, b in keys[38410:38418]], [8]*4 + [68]*4)
        self.assertEqual([b for a, b in keys[38461:38473]], [8]*4 + [40]*4 + [96]*4)
        self.assertEqual([b for a, b in keys[38473:38524]], [0]*51)
        for every, compare in ((1, True), (4, False)):
            g = Recorder()
            shown = []
            with patch.object(replay, "crc32", lambda value: value), patch.object(
                replay, "read_ram", None
            ):
                reports = replay.replay(g, river=True, compare=compare, every=every,
                                        preview=lambda g, a, b, label: shown.append(
                                            (g.frame, a, b, label.startswith("对照"))))
            self.assertEqual(g.history, keys)
            self.assertEqual(g.discarded, [[(0, 0)]*41, [(0, 0)]*39, expand(basic)] if compare else [])
            self.assertEqual([r["frame"] for r in reports if r["branch"] == "basic"],
                             [34078] if compare else [])
            self.assertEqual([f for f, a, b, control in shown if not control],
                             [f for f in range(1, 40582) if f % every == 0 or f == 40581])
            self.assertEqual([(a, b) for f, a, b, control in shown if control and f > 33878],
                             expand(basic) if compare else [])
            self.assertEqual(reports[-1]["frame"], 40581)
        with self.assertRaises(ValueError):
            replay.replay(Recorder(), river=True, lightning=True)

    def test_dam_comparison_and_armor_checks(self):
        pair = [{"equipment_candidates": [{"id": code}]} for code in ("0x026B", "0x026A")]
        bags = [{replay.SMOKE: 4, replay.RECRUIT: 1, replay.HERB: 1},
                {replay.WATER: 1, replay.FIRE: 4}]
        for control, pixels, stage in ((True, 704, 0), (False, 689, 3)):
            out = {}
            checks = replay._river_reference(34078, control, {"dam": {"stage": stage}},
                                             pair, bags, out)
            self.assertEqual(checks["boss_pixels"], pixels)
            self.assertEqual(checks["dam_stage"], stage)
            self.assertEqual(out["dam_stage"], stage)
            self.assertEqual(checks["hp_pixels"], [60, 26])
            self.assertEqual(checks["smoke"], [4, 0])
        self.assertEqual(replay._river_reference(34436, False, {}, pair, bags, {})["boss_pixels"], 528)
        self.assertEqual(replay._river_reference(38524, False, {}, pair, bags, {})["seal"], [0, 0])
        bags[1][replay.SEAL] = 1
        proof = {}
        checks = replay._river_reference(38864, False, {}, pair, bags, proof)
        self.assertEqual(proof["seal"], [0, 1])
        self.assertEqual(checks["armor"], [["0x026B"], ["0x026A"]])
        self.assertEqual(replay._river_reference(40156, False, {}, pair, [], {}),
                         {"score": [2177900, 1574700]})

    def test_basic_branch_requires_both_matching_picture_and_boss_state(self):
        def seat(hp, items):
            return {"score": 0, "hp_pixels": hp, "item_candidates": [
                {"id": key, "count": amount} for key, amount in items.items()
            ]}
        pair = {1: seat(60, {replay.SMOKE: 4, replay.RECRUIT: 1, replay.HERB: 1}),
                2: seat(26, {replay.WATER: 1, replay.FIRE: 4})}
        state = {"players": pair, "boss": {"hp_pixels": 704}, "drops": [], "dam": {"stage": 0}}
        g = Mock(frame=34078)
        with patch.object(replay, "crc32", lambda screen: screen), \
                patch.object(replay, "read_ram", return_value=state):
            g.screen.return_value = replay.DAM_BASIC
            self.assertEqual(replay._observe(g, True)["branch"], "basic")
            state["boss"]["hp_pixels"] = 689
            with self.assertRaisesRegex(RuntimeError, "boss_pixels"):
                replay._observe(g, True)
            with self.assertRaisesRegex(RuntimeError, "画面不同步"):
                replay._observe(g)
            g.screen.return_value = replay.RIVER_CHECKS[34078][0]
            with self.assertRaisesRegex(RuntimeError, "dam_stage"):
                replay._observe(g)
            state["dam"]["stage"] = 3
            self.assertEqual(replay._observe(g)["branch"], "main")

    def test_relay_log_and_two_exact_forks(self):
        rows = replay.read_inputs(replay.RELAY_LOG, frames=3375)
        self.assertEqual(len(rows), 469)
        payload = json.dumps(rows, separators=(",", ":")).encode("ascii")
        self.assertEqual(hashlib.sha256(payload).hexdigest(),
                         "eb83121debca5d8c395eeebc7c3d43101d3e7ea83892d63b2d260e9e24d1194f")
        source = expand(replay._plan(False, False, False, False, river=True)[0])
        plan, end, jumps, controls, labels = replay._plan(False, False, False, False, relay=True)
        self.assertEqual(end, 35226)
        self.assertEqual(expand(plan), source[:31851] + expand(rows))
        self.assertNotEqual(expand(plan)[31851:31860], source[31851:31860])
        self.assertNotIn(33878, jumps)
        self.assertNotIn(34436, jumps)
        self.assertEqual(controls, {10559: 10600, 21810: 21849, 34830: 35226})
        self.assertEqual(list(labels), sorted(labels))
        self.assertEqual(labels[-1][0], end)
        self.assertFalse(any("破闸" in text for _, text in labels))
        self.assertEqual(list(replay._prefix([[2, 0, 16], [7, 32, 0]], 5)),
                         [[2, 0, 16], [3, 32, 0]])
        with self.assertRaises(ValueError):
            list(replay._prefix([[2, 0, 16]], 5))
        for flag in ("river", "lightning"):
            with self.assertRaises(ValueError):
                replay.replay(Recorder(), relay=True, **{flag: True})

    def test_relay_timing_repeatable_controls_and_main_only(self):
        keys = expand(replay._plan(False, False, False, False, relay=True)[0])
        final = keys[34830:]
        dragon = [(0, 32)]*4 + [(0, 144)]*4
        bolt = [(32, 0)]*4 + [(144, 0)]*4
        idle = [(0, 0)]
        guarded = dragon + idle*13 + [(272, 0)]*24
        walk = guarded + idle*165 + [(16, 0)]*54
        land = walk + idle*64 + [(64, 0)]*4
        pursuit = land + idle*36 + [(8, 0)]*4 + [(24, 0)]*4 + [(80, 0)]*4 + idle*122
        formation = [(4, 0)]*4 + [(136, 0)]*4 + idle*212
        fan, phoenix = [(64, 0)]*4 + idle*24, [(0, 8)]*4 + [(0, 132)]*4 + idle*174
        dodge = [(8, 8)]*24 + idle*166
        cases = [dragon + idle*388, dragon + idle*148 + bolt + idle*232,
                 dragon + idle*220 + bolt + idle*160, walk + idle*132, land + idle*64,
                 pursuit, formation + idle*28 + phoenix + dodge,
                 formation + fan + idle*182 + dodge, formation + fan + phoenix + idle*190,
                 formation + fan + phoenix + dodge, guarded + idle*351]
        self.assertEqual(final, guarded + idle*183 + bolt + idle*160)
        self.assertEqual(final[:228], cases[-1][:228])
        self.assertEqual(final[236:], cases[-1][236:])
        for every, compare in ((1, True), (4, True), (4, False)):
            g = Recorder()
            shown = []
            with patch.object(replay, "crc32", lambda value: value), patch.object(
                replay, "read_ram", None
            ):
                reports = replay.replay(g, relay=True, compare=compare, every=every,
                                        preview=lambda g, a, b, label: shown.append(
                                            (g.frame, a, b, label.startswith("对照"))))
            self.assertEqual(g.history, keys)
            self.assertEqual(g.discarded, [idle*41, idle*39] + cases if compare else [])
            self.assertEqual(set(g.slots), {29} if compare else set())
            self.assertEqual([r["branch"] for r in reports if r["frame"] == 35226],
                             ["solo", "early", "team", "walk", "land", "chase", "hold", "main"]
                             if compare else ["main"])
            self.assertEqual([n for n, a, b, side in shown if not side],
                             [f for f in range(1, 35227) if f % every == 0 or f == 35226])
            self.assertEqual([(a, b) for f, a, b, side in shown if side and f > 34830],
                             [pair for case in cases for i, pair in enumerate(case, 34831)
                              if i % every == 0 or i == 34830+len(case)] if compare else [])
            self.assertEqual(reports[-1]["picture_crc32"], "b062b529")

    def test_relay_independent_hit_labels_and_score_sharing(self):
        g = Mock(frame=35120)
        g.screen.return_value = 0x376a3648
        team = {1: {"hp_pixels": 54, "score": 1042600, "gauge_full": 0,
                    "item_candidates": [{"id": replay.RECRUIT, "count": 1}]},
                2: {"hp_pixels": 28, "score": 1387400, "gauge_full": 0,
                    "item_candidates": [{"id": replay.WATER, "count": 1},
                                        {"id": replay.FIRE, "count": 4}]}}
        state = {"players": team, "boss": {"hp_pixels": 552}, "drops": [],
                 "hit_labels": [{"value": 23}, {"value": 22}]}
        with patch.object(replay, "crc32", lambda value: value), patch.object(
            replay, "read_ram", return_value=state
        ):
            result = replay._observe(g, relay_branch="main")
            self.assertEqual(result["hit_labels"], [22, 23])
            state["hit_labels"] = [{"value": 45}]
            with self.assertRaisesRegex(RuntimeError, "hit_labels"):
                replay._observe(g, relay_branch="main")
            del state["hit_labels"]
            self.assertNotIn("hit_labels", replay._observe(g, relay_branch="main"))
            team[2]["score"] -= 1
            with self.assertRaisesRegex(RuntimeError, "score"):
                replay._observe(g, relay_branch="main")
        pair = [{}, {}]
        main = replay._relay_reference(35226, "main", {}, pair, {})
        hold = replay._relay_reference(35226, "hold", {}, pair, {})
        self.assertEqual(main["hp_pixels"], hold["hp_pixels"])
        self.assertEqual(main["hp_pixels"], [54, 28])
        self.assertEqual(hold["boss_pixels"] - main["boss_pixels"], 78)
        diff = [a-b for a, b in zip(main["score"], hold["score"])]
        self.assertEqual(diff, [177900, -88800])
        self.assertEqual(sum(diff), 89100)

    def test_walk_and_landing_attack_differ_only_by_one_press(self):
        walk = expand(replay.RELAY_CONTROLS["walk"][0])
        attack = expand(replay.RELAY_CONTROLS["land"][0])
        self.assertEqual(walk[:328], attack[:328])
        self.assertEqual(walk[332:], attack[332:])
        self.assertEqual(walk[328:332], [(0, 0)] * 4)
        self.assertEqual(attack[328:332], [(64, 0)] * 4)
        self.assertEqual(replay.RELAY_POINTS["walk"][35158][0],
                         replay.RELAY_POINTS["land"][35158][0])
        baseline = replay._relay_reference(35226, "walk", {}, [{}, {}], {})
        result = replay._relay_reference(35226, "land", {}, [{}, {}], {})
        self.assertEqual(result["gauge_full"], [1, 0])
        self.assertEqual(result["hp_pixels"], [54, 28])
        self.assertEqual(baseline["score"][1], result["score"][1])
        self.assertEqual(result["score"][0] - baseline["score"][0], 264000)
        self.assertEqual(baseline["boss_pixels"] - result["boss_pixels"], 2)

    def test_pursuit_continues_past_benchmark_then_rewinds(self):
        g = Recorder()
        with patch.object(replay, "crc32", lambda value: value), patch.object(
            replay, "read_ram", None
        ):
            result = replay.replay(g, relay=True)
        ids = [(r["branch"], r["frame"]) for r in result]
        self.assertEqual(g.frame, 35226)
        self.assertEqual(max(r["frame"] for r in result), 35450)
        self.assertEqual(ids[ids.index(("chase", 35332)) + 1], ("no_a", 35144))
        self.assertEqual(ids[ids.index(("speed", 35450)) + 1], ("hold", 35058))
        branches = dict(zip(replay.RELAY_CONTROLS, g.discarded[2:]))
        self.assertEqual(len(branches["chase"]), 502)
        self.assertEqual(branches["land"][:368], branches["chase"][:368])
        self.assertEqual(branches["chase"][368:380], [(8, 0)]*4 + [(24, 0)]*4 + [(80, 0)]*4)
        for frame, hit, boss in ((35226, 23, 574), (35242, 25, 568), (35260, 25, 568)):
            checks = replay._relay_reference(frame, "chase", {"hit_labels": []}, [{}, {}], {})
            self.assertEqual(checks["hit_labels"], [hit])
            self.assertEqual(checks["boss_pixels"], boss)
        end = replay._relay_reference(35332, "chase", {}, [{}, {}], {})
        self.assertEqual(end["score"], [1559100, 1476200])
        self.assertEqual(end["hp_pixels"], [54, 28])
        self.assertEqual(end["gauge_full"], [1, 0])

    def test_formation_controls_change_only_one_action(self):
        complete = expand(replay.RELAY_CONTROLS["speed"][0])
        self.assertEqual(len(complete), 620)
        self.assertEqual(complete[:8], [(4, 0)]*4 + [(136, 0)]*4)
        self.assertEqual(complete[220:224], [(64, 0)]*4)
        self.assertEqual(complete[248:256], [(0, 8)]*4 + [(0, 132)]*4)
        self.assertEqual(complete[430:454], [(8, 8)]*24)
        for name, lo, hi, hp, boss, p2 in [
            ("no_a", 220, 224, [54, 28], 704, 371200),
            ("no_28b", 248, 256, [24, 18], 694, 366200),
            ("no_down", 430, 454, [38, 15], 430, 429200),
            ("speed", 0, 0, [54, 28], 430, 429200),
        ]:
            trace = expand(replay.RELAY_CONTROLS[name][0])
            self.assertEqual(trace, complete[:lo] + [(0, 0)]*(hi-lo) + complete[hi:])
            self.assertTrue({35144, 35378, 35450} <= replay.RELAY_POINTS[name].keys())
            result = replay._relay_reference(35450, name, {}, [{}, {}], {})
            self.assertEqual(result["score"], [864700, p2])
            self.assertEqual(result["hp_pixels"], hp)
            self.assertEqual(result["boss_pixels"], boss)
            self.assertEqual(result["gauge_full"], [0, int(name == "no_28b")])
        self.assertEqual(replay.RELAY_POINTS["speed"][35144][0],
                         replay.RELAY_POINTS["no_down"][35144][0])

    def test_relay_cli_respects_main_only_and_conflicts(self):
        host = Mock()
        with patch.object(replay, "PGM") as pgm, patch.object(replay, "replay") as run, \
                redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            pgm.return_value.__enter__.return_value = host
            for option in ([], ["--main-only"]):
                with patch("sys.argv", ["replay.py", "roms", "--relay", *option]):
                    replay.main()
                args, kwargs = run.call_args
                self.assertEqual(args, (host,))
                self.assertTrue(kwargs["relay"])
                self.assertFalse(kwargs["river"])
                self.assertEqual(kwargs["compare"], not option)
            pgm.reset_mock()
            for other in ("--river", "--lightning"):
                with patch("sys.argv", ["replay.py", "roms", "--relay", other]), \
                        self.assertRaises(SystemExit):
                    replay.main()
            pgm.assert_not_called()

    def test_relay_restore_checked_before_next_comparison(self):
        g = Recorder()
        def screen_crc(value):
            if g.frame == 34830 and len(g.discarded) == 3:
                return 0
            return value
        with patch.object(replay, "crc32", screen_crc), patch.object(replay, "read_ram", None), \
                self.assertRaisesRegex(RuntimeError, "恢复"):
            replay.replay(g, relay=True)
        self.assertEqual(g.frame, 34830)
        self.assertEqual(len(g.discarded), 3)

    def test_bad_input(self):
        with tempfile.TemporaryDirectory() as d:
            file = Path(d) / "replay.json"
            for payload in ([1], {}, [[True, 0, 0]], [[10761, 1024, 0]], [[10761, 0, 48]],
                            [[-1, 0, 0]], [[10760, 0, 0]], [[10761, 0, 0, 0]]):
                with self.subTest(payload=payload), self.assertRaises(ValueError):
                    file.write_text(json.dumps(payload), encoding="ascii")
                    replay.read_inputs(file)

    def test_exact_preview_and_branch_restore(self):
        keys = expand(replay.read_inputs())
        for every in (1, 4):
            g = Recorder()
            shown, reported = [], []
            with patch.object(replay, "crc32", lambda frame: frame), patch.object(
                replay, "read_ram", None
            ):
                result = replay.replay(
                    g, every=every,
                    preview=lambda g, a, b, label: shown.append((g.frame, (a, b), label)),
                    checkpoint=lambda g, state: reported.append(state)
                )
            self.assertEqual(g.history, keys)
            self.assertEqual(g.discarded, [[(0, 0)] * 41])
            self.assertEqual(result, reported)
            self.assertEqual([item["frame"] for item in reported],
                             [10559, 10600, 10600, 10638, 10705, 10761])
            self.assertEqual([item["branch"] for item in reported].count("neutral"), 1)
            main = [(n, m) for n, m, label in shown if not label.startswith("对照")]
            sample = [n for n in range(1, 10762) if n % every == 0 or n == 10761]
            self.assertEqual(main, [(n, keys[n - 1]) for n in sample])
            self.assertEqual([n for n, m, label in shown if label.startswith("对照")],
                             [n for n in range(10560, 10601) if n % every == 0])

    def test_sequential_without_decoder(self):
        g = Recorder()
        with patch.object(replay, "crc32", lambda frame: frame), patch.object(
            replay, "read_ram", None
        ):
            reports = replay.replay(g, compare=False)
        self.assertEqual(g.history, expand(replay.read_inputs()))
        self.assertEqual(g.slots, {})
        self.assertEqual([x["frame"] for x in reports], [10559, 10600, 10638, 10705, 10761])
        self.assertTrue(all("hp_pixels" not in report for report in reports))

    def test_refuse_invalid_stride_and_stop_on_unexpected_frame(self):
        for invalid in (True, 0, -1, 3):
            with self.assertRaises(ValueError):
                replay.replay(Recorder(), every=invalid)
        g = Recorder()
        with patch.object(replay, "crc32", lambda frame: 0), self.assertRaises(RuntimeError):
            replay.replay(g)
        self.assertEqual(g.frame, 1856)


if __name__ == "__main__":
    unittest.main()
