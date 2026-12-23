"""长坂坡检查点与观战调度离线测试，不启动游戏或创建窗口。"""
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import Mock, patch

if __package__:
    from . import longban as lb
else:
    import longban as lb


def expand(rows):
    return [(a, b) for n, a, b in rows for _ in range(n)]


def digest(rows):
    return hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode("ascii")).hexdigest()


class Recorder:
    """All frames are logical input positions. screen() returns a stand-in signature."""
    region, fps = 0, 60

    def __init__(self):
        self.trace = []
        self.slots = {}
        self.discarded = []

    @property
    def frame(self):
        return lb.START + len(self.trace)

    def step(self, n, a, b):
        if n <= 0:
            raise AssertionError("No progress")
        self.trace.extend([(a, b)]*n)

    def screen(self):
        if self.frame == lb.START:
            return lb.replay.RIVER_CHECKS[self.frame][0]
        for start, control in lb._controls(True, "all").items():
            if self.frame not in control.checks:
                continue
            keys = self.trace[start-lb.START:]
            if keys == expand(control.rows)[:len(keys)]:
                return control.checks[self.frame].crc
        return lb.CHECKS[self.frame].crc

    def save(self, slot):
        self.slots[slot] = len(self.trace)

    def load(self, slot):
        pos = self.slots[slot]
        self.discarded.append(self.trace[pos:])
        del self.trace[pos:]


class LogTest(unittest.TestCase):
    def setUp(self):
        self.rows = lb.read_inputs()
        self.keys = expand(self.rows)
        self.prefix = expand(lb.replay._plan(False, False, False, False, river=True)[0])
        self.full = self.prefix + self.keys

    def test_exact_river_prefix_and_continuation(self):
        self.assertEqual((lb.START, len(self.prefix), len(self.full)), (40581, 40581, lb.END))
        self.assertEqual(digest(self.full[:47814]),
                         "adfb07b05ea77d1620c659b80be81fb07b3e765e37a458eaaa93b8e775749e8b")
        self.assertEqual(digest(self.full[:52122]),
                         "ec3c0a832244df6462e18b301348a4245c21543b7d0b5af67e07ce4e1d24240e")
        self.assertEqual(digest(self.full[:53820]),
                         "fd92ca63c79d63dccff75c1de93ba5d6b995c1c658b3227161de603ddf3fc280")
        self.assertEqual(digest(self.full[:55367]),
                         "174b6410221c81284573a6018769e336c148d183638932d1cb8a4881ac227f6f")
        self.assertEqual(len(self.rows), 1332)
        self.assertEqual(digest(self.rows),
                         "bb7ad9a82ce738216198e4f32c5e19f887bc4501b5f331ed553c8428f162eb36")
        self.assertTrue(all(a[1:] != b[1:] for a, b in zip(self.rows, self.rows[1:])))
        for data in (lb.CUES, lb.LABELS):
            frames = [n for n, text in data]
            self.assertEqual(frames, sorted(set(frames)))
            self.assertGreater(frames[0], lb.START)
            self.assertEqual(frames[-1], lb.END)
        self.assertTrue(lb.CONTROLS.keys() <= lb.CHECKS.keys())
        self.assertEqual(lb.LOG.name, "longban.json")

    def test_room_approach_and_box(self):
        self.assertEqual(self.full[45360:45598], expand([
            (130, 4, 4), (17, 0, 20), (46, 0, 4), (45, 0, 0)
        ]))
        self.assertEqual(self.full[45598:45669], expand([
            (31, 40, 40), (4, 16, 40), (4, 160, 40), (3, 0, 40),
            (4, 0, 512), (25, 0, 0),
        ]))
        control = lb.CONTROLS[lb.ROOM]
        self.assertEqual(len(expand(control.rows)), 84)
        self.assertEqual(expand(control.rows)[:16], [(40, 40)]*12 + [(40, 512)]*4)
        self.assertEqual(control.checks[45682].fields["chest_x"], 720)
        self.assertEqual(lb.CHECKS[45735].fields["chest_x"], 704)
        self.assertEqual(lb.CHECKS[45825].fields["drop"], lb.PEAR)
        self.assertEqual(lb.CHECKS[45825].fields["pear"], (0, 0))
        self.assertEqual(lb.CHECKS[45937].fields["pear"], (0, 1))

    def test_weapon_switch_lamp_and_daylight(self):
        for start, stop, key in ((46065, 46069, 256), (46093, 46105, 8),
                                 (46123, 46127, 256), (46145, 46149, 512),
                                 (47684, 47688, 512), (47730, 47734, 512)):
            self.assertEqual([b for _, b in self.full[start:stop]], [key]*(stop-start))
        for frame, code in ((46123, lb.PEAR), (46165, lb.NORMAL),
                            (47713, lb.PEAR), (47762, lb.NORMAL)):
            self.assertEqual(lb.CHECKS[frame].fields["selected2"], code)
        self.assertEqual(self.full[46812:46865], expand([
            (17, 16, 32), (7, 4, 32), (4, 64, 0), (25, 0, 0)
        ]))
        self.assertEqual(lb.CHECKS[46812].fields["drop"], lb.LAMP)
        self.assertEqual(lb.CHECKS[lb.EXIT].fields["lamp"], (1, 0))
        self.assertEqual(self.full[46865:47070],
                         [(16, 16)]*4 + [(0, 0)]*4 + [(16, 16)]*197)
        self.assertEqual(expand(lb.CONTROLS[lb.EXIT].rows), [(16, 16)]*233)
        self.assertEqual(lb.CHECKS[47178].fields["lives"], (2, 2))
        self.assertEqual(lb.CHECKS[47684].fields["drop"], lb.MILITIA)
        self.assertEqual(lb.CHECKS[lb.GIFT].fields["militia"], (0, 1))
        self.assertEqual(lb.CHECKS[lb.GIFT].fields["water"], (0, 1))

    def test_two_votes_and_bridge_detour(self):
        self.assertEqual(self.full[48440:48487],
                         [(64, 0)]*5 + [(0, 0)]*8 + [(0, 64)]*5 + [(0, 0)]*29)
        self.assertEqual(lb.CHECKS[48487].fields["votes"], {"A": 2, "B": 0})
        self.assertEqual(self.full[lb.BRIDGE:49126], [(4, 4)]*95)
        self.assertEqual(self.full[49126:49134], [(16, 8)]*4 + [(8, 68)]*4)
        branch = lb.CONTROLS[lb.BRIDGE]
        self.assertEqual(expand(branch.rows), [(40, 32)]*126)
        self.assertEqual(branch.checks[49157].fields["hp"], (24, 0))
        self.assertEqual(lb.CHECKS[49206].fields["hp"], (24, 16))
        self.assertEqual(self.full[50457:50505], expand([
            (19, 272, 0), (17, 0, 0), (4, 8, 8), (4, 24, 132), (4, 80, 0),
        ]))

    def test_discard_spare_weapon_only(self):
        self.assertEqual(self.full[lb.FULL:50724], expand([
            (12, 0, 24), (5, 0, 0), (4, 0, 256), (18, 0, 0),
            (4, 0, 16), (4, 0, 0), (4, 0, 384), (19, 0, 0),
        ]))
        self.assertEqual(lb.CHECKS[lb.FULL].fields["slots"], (6, 8))
        self.assertEqual(lb.CHECKS[lb.FULL].fields["normal"], (0, 1))
        self.assertEqual(lb.CHECKS[50671].fields["selected2"], lb.NORMAL)
        toss = lb.CHECKS[50724].fields
        self.assertEqual((toss["drop"], toss["normal"], toss["slots"]), (lb.NORMAL, (0, 0), (6, 7)))
        self.assertEqual(lb.CHECKS[50852].fields["water"], (0, 1))
        self.assertEqual(lb.CHECKS[50852].fields["fire"], (0, 4))
        self.assertEqual(lb.CHECKS[50852].fields["militia"], (0, 1))
        self.assertIsNone(lb.CHECKS[50977].fields["drop"])

    def test_carts_and_healing(self):
        self.assertEqual(self.full[51144:51277], [(4, 4)]*133)
        self.assertEqual(lb.CHECKS[51330].fields["hp"], (24, 16))
        for f in (51382, 51421, 52122):
            self.assertEqual(lb.CHECKS[f].fields["hp"], (48, 16))
        self.assertEqual(lb.CHECKS[52122].fields["normal"], (0, 0))
        self.assertEqual(lb.CHECKS[52122].fields["score"], (2376200, 2031300))

    def test_split_roles_and_child_reward(self):
        self.assertEqual(self.full[52402:52446],
                         [(272, 4)]*18 + [(0, 4)]*18 + [(0, 16)]*4 + [(0, 160)]*2 + [(8, 160)]*2)
        self.assertEqual(lb.CHECKS[52402].fields["gauge"], (0, 1))
        self.assertEqual(lb.CHECKS[52484].fields["gauge"], (0, 0))
        self.assertEqual([b for _, b in self.full[lb.WELL:lb.KID]],
                         [32]*192 + [160]*5 + [32]*38)
        main = self.full[lb.KID:53805]
        side = lb.CONTROLS[lb.KID]
        neutral = expand(side.rows)
        self.assertEqual(main, [(64, 32)]*4 + [(0, 32)]*6 + [(0, 0)]*15)
        self.assertEqual(neutral, [(0, b) for a, b in main])
        start = lb.CHECKS[lb.KID].fields["score"][0]
        self.assertEqual(side.checks[53805].fields["score"], (start,))
        self.assertEqual(lb.CHECKS[53805].fields["score"], (start + 600000,))
        self.assertEqual(lb.CHECKS[53820].fields["score"], (start + 600000,))
        self.assertNotEqual(lb.CHECKS[53805].crc, side.checks[53805].crc)

    def test_main_right_then_left_and_two_boxes(self):
        self.assertEqual([a for a, _ in self.full[54184:54227]],
                         [20]*17 + [32]*4 + [0]*4 + [64]*4 + [0]*14)
        self.assertEqual([b for _, b in self.full[54184:54345]],
                         [20]*35 + [0]*8 + [16]*4 + [0]*4 + [16]*52 + [0]*16 + [64]*4 + [0]*38)
        for f, lift in ((54184, 0), (54227, 0), (54345, 64), (54400, 86)):
            self.assertEqual(lb.CHECKS[f].fields["gate_lift"], lift)
        self.assertEqual(lb.CHECKS[lb.TWO_BOXES].fields["chests"], ("gate", "stream_1"))
        self.assertEqual(lb.CHECKS[54498].fields["armor_drop"], lb.BLADE)
        for f in (54536, 54558):
            self.assertEqual(lb.CHECKS[f].fields["drop"], lb.FAN)
            self.assertEqual(lb.CHECKS[f].fields["armor_drop"], lb.BLADE)
        self.assertEqual(self.full[54558:54599], expand([
            (10, 36, 32), (1, 0, 32), (3, 0, 0), (1, 64, 0),
            (3, 64, 64), (1, 0, 64), (22, 0, 0),
        ]))
        combined = lb.CHECKS[lb.FAN_ARMOR].fields
        self.assertEqual((combined["fan"], combined["weapon1"]), ((1, 0), lb.SWORD))
        self.assertEqual((combined["armor"], combined["armor_drop"]), (lb.EQUIPPED, lb.CHAIN))
        self.assertEqual(combined["slots"], (7, 6))

    def test_main_water_book_and_exit_with_blade(self):
        self.assertEqual([a for a, _ in self.full[54705:54803]],
                         [64]*4 + [0]*38 + [32]*28 + [0]*4 + [64]*4 + [0]*20)
        self.assertEqual([a for a, _ in self.full[54803:54878]],
                         [256]*4 + [0]*16 + [16]*10 + [0]*4 + [256]*4 + [0]*11 + [512]*4 + [0]*22)
        self.assertEqual([b for _, b in self.full[54921:55004]],
                         [40]*9 + [32]*39 + [0]*4 + [64]*4 + [0]*27)
        for f in (54878, 55004, 55367):
            mark = lb.CHECKS[f].fields
            self.assertEqual((mark["weapon1"], mark["weapon2"]), (lb.FAN, lb.PEAR))
            self.assertEqual((mark["armor"], mark["water"]), (lb.EQUIPPED, (1, 1)))
        self.assertEqual(lb.CHECKS[54921].fields["drop"], lb.BOOK)
        self.assertEqual(lb.CHECKS[55004].fields["book"], (0, 1))
        self.assertEqual(lb.CHECKS[55093].fields["selected1"], lb.replay.WATER)
        self.assertEqual(self.full[55034:55367], expand([
            (3, 0, 0), (4, 256, 256), (13, 0, 0), (6, 384, 0), (33, 0, 0),
            (4, 16, 16), (4, 0, 0), (116, 16, 16), (150, 0, 0),
        ]))

    def test_double_bottle_comparisons(self):
        drink, throw = lb.WELL_CONTROLS[54662], lb.WELL_CONTROLS[54705]
        first = self.full[:54662] + expand(drink.rows)
        second = self.full[:54705] + expand(throw.rows)
        self.assertEqual(first[:54902], second[:54902])
        self.assertEqual(first[54902:54906], [(0, 512)] * 4)
        self.assertEqual(second[54902:54906], [(0, 384)] * 4)
        self.assertEqual(second[54906:].count((0, 384)), 0)
        for control in (drink, throw):
            self.assertEqual(control.checks[54902].fields["water"], (0, 2))
        self.assertEqual(drink.checks[54949].fields["water"], (0, 1))
        self.assertEqual(drink.checks[54949].fields["gauge"], (0, 5))
        self.assertEqual(throw.checks[54919].fields["water"], (0, 0))
        self.assertEqual(throw.checks[55025].fields["water"], (2, 0))
        self.assertEqual(lb._args(["roms", "--compare-well", "water"]).compare_well, "water")

    def test_optional_well_controls_and_post_restore(self):
        swap = lb.WELL_CONTROLS[lb.TWO_BOXES]
        alternate = self.full[:lb.TWO_BOXES] + expand(swap.rows)
        self.assertEqual(digest(alternate),
                         "0c4ace28cbe5cb035c86680c72515c8e1e7dc8fdd08473a3516e9866a67f2219")
        self.assertNotEqual(alternate[lb.TWO_BOXES], self.full[lb.TWO_BOXES])
        for f, armor, ground in ((54496, lb.ARMOR, lb.BLADE), (54555, lb.EQUIPPED, lb.CHAIN),
                                 (54586, lb.EQUIPPED, lb.CHAIN), (54667, (lb.CHAIN, lb.BLADE), lb.LIGHT),
                                 (54736, (lb.CHAIN, lb.LIGHT), lb.BLADE)):
            mark = swap.checks[f].fields
            self.assertEqual((mark["armor"], mark["armor_drop"]), (armor, ground))
        for choice, branches in ((None, []), ("swap", ["swap"]), ("drift", ["drift"]),
                                 ("both", ["drift", "swap"]), ("water", ["drink", "stack"]),
                                 ("all", ["drift", "swap", "drink", "stack"])):
            g = Recorder()
            seen = []
            with patch.object(lb, "crc32", lambda x: x), patch.object(lb.replay, "read_ram", None):
                records = lb.resume(g, compare_well=choice, every=4,
                                    preview=lambda g, a, b, text: seen.append((g.frame, text)))
            actual = [r["branch"] for r in records if r["branch"] in ("swap", "drift", "drink", "stack")]
            self.assertEqual(list(dict.fromkeys(actual)), branches)
            self.assertEqual(len(g.discarded), len(lb.CONTROLS) + len(branches))
            self.assertEqual(g.frame, lb.END)
            self.assertEqual(g.trace, self.keys)
            self.assertEqual(records[-1]["frame"], lb.END)
            self.assertEqual(records[-1]["branch"], "main")
            self.assertEqual(any(f == 55440 and s.startswith("对照") for f, s in seen), "drift" in branches)
        for compare, choice in ((False, "swap"), (True, "other")):
            with self.assertRaises(ValueError):
                lb.resume(Recorder(), compare=compare, compare_well=choice)

    def test_well_entrance_and_drifting_chests(self):
        control = lb.WELL_CONTROLS[lb.TUNNEL]
        old = self.full[:lb.TUNNEL] + expand(control.rows)
        checks = control.checks
        self.assertEqual(digest(old),
                         "52280ae4f779ab94e5cbc22c1c3c788b048162cdbd647209b00116bf8d43b387")
        self.assertNotEqual(old[lb.TUNNEL], self.full[lb.TUNNEL])
        self.assertEqual(old[53820:53996], expand([
            (25, 4, 0), (5, 0, 0), (23, 32, 0), (4, 160, 0), (119, 32, 0),
        ]))
        self.assertEqual(lb.CHECKS[lb.TUNNEL].fields["water"], (0, 1))
        self.assertEqual(old[54495:54545], expand([
            (4, 64, 0), (20, 0, 0), (4, 64, 0), (22, 0, 0),
        ]))
        self.assertEqual([a for a, _ in old[54545:54665]], [0]*29+[32]*62+[64]*4+[0]*25)
        self.assertEqual([a for a, _ in old[54762:54807]], [24]*6+[16]*11+[64]*4+[0]*24)
        self.assertEqual([b for _, b in old[54979:55077]],
                         [24]*9+[16]*19+[64]*4+[0]*14+[24]*10+[64]*4+[0]*38)
        for f, item, name, before, end, after in (
            (54545, lb.FAN, "fan", (0, 0), 54665, (1, 0)),
            (54762, lb.replay.WATER, "water", (0, 1), 54807, (1, 1)),
            (54955, lb.BOOK, "book", (0, 0), 55077, (0, 1)),
        ):
            self.assertEqual(checks[f].fields["drop"], item)
            self.assertEqual(checks[f].fields[name], before)
            self.assertEqual(checks[end].fields[name], after)

    def test_optional_route_sword_book_and_water(self):
        control = lb.WELL_CONTROLS[lb.TUNNEL]
        old = self.full[:lb.TUNNEL] + expand(control.rows)
        checks = control.checks
        self.assertEqual([a for a, _ in old[54807:54896]],
                         [256]*4+[0]*27+[16]*9+[0]*4+[256]*4+[0]*16+[512]*4+[0]*21)
        self.assertEqual(checks[54851].fields["selected1"], lb.FAN)
        self.assertEqual(checks[54851].fields["weapon1"], lb.SWORD)
        for f in (54914, 55077, 55440):
            value = checks[f].fields
            self.assertEqual((value["weapon1"], value["weapon2"], value["water"]),
                             (lb.FAN, lb.PEAR, (1, 1)))
        self.assertEqual(checks[55025].fields["weapon1"], lb.SWORD)
        self.assertEqual(old[55077:55166], expand([
            (4, 256, 256), (16, 0, 0), (10, 16, 20), (3, 0, 0),
            (4, 256, 256), (13, 0, 0), (6, 384, 0), (33, 0, 0),
        ]))
        open_bags = checks[55107].fields
        self.assertEqual((open_bags["selected1"], open_bags["selected2"]), (lb.SWORD, lb.BOOK))
        toss = checks[55166].fields
        self.assertEqual((toss["drop"], toss["selected1"]), (lb.SWORD, lb.replay.WATER))
        self.assertEqual(toss["slots"], (7, 7))
        self.assertEqual(old[55166:55440],
                         [(16, 16)]*4+[(0, 0)]*4+[(16, 16)]*110+[(0, 0)]*156)
        self.assertEqual(checks[55440].fields["armor"], ("0x026B", "0x026A"))
        self.assertEqual(checks[55440].fields["book"], (0, 1))

    def test_optional_well_restore_on_failed_check(self):
        for variant, frame, start in (("drift", 55440, lb.TUNNEL), ("swap", 54736, lb.TWO_BOXES)):
            g = Recorder()
            with patch.object(lb, "crc32", lambda value: 0 if g.frame == frame else value), \
                    patch.object(lb.replay, "read_ram", None), self.assertRaisesRegex(RuntimeError, str(frame)):
                lb.resume(g, compare_well=variant)
            self.assertEqual(g.frame, start)
            self.assertEqual(g.trace, self.keys[:start-lb.START])
            self.assertEqual(g.discarded[-1], expand(lb.WELL_CONTROLS[start].rows))

    def test_invalid_log_and_missing_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "other.json"
            for payload in ([], [[1, 0, 0]], [[lb.END - lb.START, 48, 0]],
                            [[lb.END - lb.START, 0, False]], [[lb.END - lb.START, 0, 1024]]):
                path.write_text(json.dumps(payload), encoding="ascii")
                with self.assertRaises(ValueError):
                    lb.read_inputs(path)
        bad = lb.Control("oops", "", ((1, 0, 0),), {48000: lb.mark(1, "")})
        with patch.dict(lb.CONTROLS, {lb.ROOM: bad}), self.assertRaises(ValueError):
            lb.read_inputs()

    def test_every_input_and_native_restores(self):
        for every, compare in ((1, True), (4, True), (4, False)):
            g = Recorder()
            calls, checkpoints = [], []
            with patch.object(lb, "crc32", lambda x: x), patch.object(lb.replay, "read_ram", None):
                reports = lb.resume(
                    g, compare=compare, every=every,
                    preview=lambda game, a, b, label: calls.append(
                        (game.frame, a, b, label.startswith("对照"))
                    ),
                    checkpoint=lambda game, value: checkpoints.append(value)
                )
            self.assertEqual(g.frame, lb.END)
            self.assertEqual(g.trace, self.keys)
            self.assertEqual(set(g.slots), {29} if compare else set())
            self.assertEqual(g.discarded, [expand(c.rows) for c in lb.CONTROLS.values()] if compare else [])
            shown = [(f, a, b) for f, a, b, side in calls if not side]
            expected = [(i, a, b) for i, (a, b) in enumerate(self.keys, lb.START+1)
                        if i % every == 0 or i in lb.CHECKS]
            self.assertEqual(shown, expected)
            sides = [(f, a, b) for f, a, b, side in calls if side]
            expected_sides = [(i, a, b) for start, c in lb.CONTROLS.items()
                              for i, (a, b) in enumerate(expand(c.rows), start+1)
                              if i % every == 0 or i in c.checks]
            self.assertEqual(sides, expected_sides if compare else [])
            self.assertEqual(checkpoints, reports)
            self.assertEqual([r["frame"] for r in reports if r["branch"] == "main"], sorted(lb.CHECKS))
            self.assertEqual(reports[-1]["frame"], lb.END)
            self.assertEqual(reports[-1]["branch"], "main")

    def test_cold_start_only_replays_the_river_main_line(self):
        g = Recorder()
        with patch.object(lb.replay, "replay") as start, patch.object(lb, "crc32", lambda x: x), \
                patch.object(lb.replay, "read_ram", None):
            lb.play(g, every=4)
        start.assert_called_once_with(g, river=True, compare=False, every=4, preview=None)
        self.assertEqual(g.frame, lb.END)

    def test_mismatch_stops_before_next_input(self):
        g = Recorder()
        with patch.object(lb, "crc32", lambda x: 0), self.assertRaises(ValueError):
            lb.resume(g)
        self.assertFalse(g.trace)
        for stride in (0, True, 2):
            with self.assertRaises(ValueError):
                lb.resume(g, every=stride)
        for frame, expected in ((45598, 45598), (45682, 45598), (47098, 46865), (49157, 49031),
                                (53805, 53780)):
            g = Recorder()
            with patch.object(lb, "crc32", lambda x: 0 if frame == g.frame else x), \
                    patch.object(lb.replay, "read_ram", None), self.assertRaisesRegex(RuntimeError, str(frame)):
                lb.resume(g)
            self.assertEqual(g.frame, expected)
        g = Recorder()
        with patch.object(lb, "crc32", lambda x: 0 if g.discarded else x), \
                patch.object(lb.replay, "read_ram", None), self.assertRaisesRegex(RuntimeError, "恢复"):
            lb.resume(g)
        self.assertEqual(g.frame, 45598)


class ReadoutTests(unittest.TestCase):
    def test_drop_pick_switch_are_independent(self):
        def seat(items):
            return {"score": 0, "item_candidates": [
                {"id": item, "count": 1} for item in items
            ]}

        g = SimpleNamespace(frame=45825, screen=lambda: lb.CHECKS[g.frame].crc, ram=lambda: b"")
        p2 = seat([])
        state = {"players": {1: seat([]), 2: p2},
                 "drops": [{"item_id": None}, {"item_id": lb.PEAR, "center_x": 391, "lane_y": 206}]}
        with patch.object(lb, "crc32", lambda value: value), \
                patch.object(lb.replay, "read_ram", return_value=state):
            self.assertEqual(lb._observe(g, "main", lb.CHECKS[g.frame])["pear"], (0, 0))
            p2["item_candidates"] = [{"id": lb.PEAR, "count": 1}]
            with self.assertRaisesRegex(RuntimeError, "pear"):
                lb._observe(g, "main", lb.CHECKS[g.frame])
            g.frame = 45937
            p2["hud_item_id"] = lb.GOLD
            with self.assertRaisesRegex(RuntimeError, "drop"):
                lb._observe(g, "main", lb.CHECKS[g.frame])
            state["drops"] = []
            self.assertEqual(lb._observe(g, "main", lb.CHECKS[g.frame])["pear"], (0, 1))
            g.frame = 46165
            with self.assertRaisesRegex(RuntimeError, "selected2"):
                lb._observe(g, "main", lb.CHECKS[g.frame])
            p2["hud_item_id"] = lb.NORMAL
            p2["item_candidates"] = [{"id": lb.NORMAL, "count": 1}]
            self.assertEqual(lb._observe(g, "main", lb.CHECKS[g.frame])["normal"], (0, 1))
            p2["weapon_id_hint"] = lb.NORMAL
            with self.assertRaisesRegex(RuntimeError, "weapon2"):
                lb._observe(g, "main", lb.CHECKS[g.frame])
            p2["weapon_id_hint"] = lb.PEAR
            self.assertEqual(lb._observe(g, "main", lb.CHECKS[g.frame])["weapon2"], lb.PEAR)
            state.update(refuge_cart={"stage": "intact"}, chests=[])
            with self.assertRaisesRegex(RuntimeError, "cart"):
                lb._observe(g, "main", lb.CHECKS[g.frame])
            del state["players"][1]
            with self.assertRaisesRegex(RuntimeError, "46165"):
                lb._observe(g, "main", lb.CHECKS[g.frame])

    def test_only_kongming_is_visible_above_the_well(self):
        g = SimpleNamespace(frame=53805, screen=lambda: lb.CHECKS[g.frame].crc, ram=lambda: b"")
        p = {"score": 2991600, "hp_pixels": 48, "gauge_full": 0,
             "lives_with_current": 2, "item_candidates": []}
        state = {"players": {1: p}, "drops": []}
        with patch.object(lb, "crc32", lambda value: value), \
                patch.object(lb.replay, "read_ram", return_value=state):
            record = lb._observe(g, "main", lb.CHECKS[g.frame])
            self.assertEqual(record["seats"], (1,))
            self.assertEqual(record["hp_pixels"], (48,))
            self.assertEqual(record["score"], (2991600,))
            state["players"] = {2: p}
            with self.assertRaisesRegex(RuntimeError, "53805"):
                lb._observe(g, "main", lb.CHECKS[g.frame])

    def test_armor_and_selected_items_are_separate_from_held_weapons(self):
        def player(armor, held, item, selected):
            return {"weapon_id_hint": held, "hud_item_id": selected, "open_panel": "items",
                    "item_candidates": [{"id": item, "count": 1}],
                    "equipment_candidates": [{"slot": 1, "id": armor, "count": 1}]}

        state = {"players": {1: player("0x026B", lb.FAN, lb.SWORD, lb.SWORD),
                             2: player(lb.BLADE, lb.PEAR, lb.BOOK, lb.BOOK)}, "drops": []}
        info = lb._summary(state)
        self.assertEqual(info["armor"], lb.EQUIPPED)
        self.assertEqual(info["sword"], (1, 0))
        self.assertEqual(info["book"], (0, 1))
        self.assertEqual(info["fan"], (0, 0))
        check = lb.CHECKS[lb.BOOK_CHECK]
        g = SimpleNamespace(frame=lb.BOOK_CHECK, screen=lambda: check.crc, ram=lambda: b"")
        with patch.object(lb, "crc32", lambda value: value), \
                patch.object(lb.replay, "read_ram", return_value=state):
            observed = lb._observe(g, "main", check)
            self.assertEqual((observed["weapon1"], observed["weapon2"]), (lb.FAN, lb.PEAR))
            state["players"][2]["hud_item_id"] = lb.GOLD
            with self.assertRaisesRegex(RuntimeError, "selected2"):
                lb._observe(g, "main", check)

    def test_gate_and_armor_drops_are_independent(self):
        p = {"item_candidates": []}
        state = {"players": {1: p, 2: p},
                 "drops": [{"item_id": lb.BLADE, "center_x": 332, "lane_y": 167},
                           {"item_id": lb.FAN, "center_x": 269, "lane_y": 198}],
                 "chests": [{"source": "stream_1"}, {"source": "gate"}],
                 "well": {"gate": {"stage": "raised", "raised_pixels": 86}}}
        info = lb._summary(state)
        self.assertEqual((info["drop"], info["drop_xy"]), (lb.FAN, (269, 198)))
        self.assertEqual((info["armor_drop"], info["armor_xy"]), (lb.BLADE, (332, 167)))
        self.assertEqual(info["chests"], ("gate", "stream_1"))
        g = SimpleNamespace(frame=54400, screen=lambda: lb.CHECKS[54400].crc, ram=lambda: b"")
        with patch.object(lb, "crc32", lambda value: value), \
                patch.object(lb.replay, "read_ram", return_value=state):
            self.assertEqual(lb._observe(g, "main", lb.CHECKS[54400])["gate"], "raised")
            state["well"]["gate"]["stage"] = "partial"
            with self.assertRaisesRegex(RuntimeError, "gate"):
                lb._observe(g, "main", lb.CHECKS[54400])
            del state["well"]
            with self.assertRaisesRegex(RuntimeError, "kov2_state"):
                lb._observe(g, "main", lb.CHECKS[54400])

    def test_hidden_actors_use_pictures(self):
        g = Mock(frame=47070)
        with patch.object(lb, "crc32", return_value=lb.CHECKS[g.frame].crc), \
                patch.object(lb.replay, "read_ram", side_effect=AssertionError):
            record = lb._observe(g, "main", lb.CHECKS[g.frame])
        g.ram.assert_not_called()
        self.assertNotIn("score", record)


class InterfaceTests(unittest.TestCase):
    def test_cli_and_range_checks(self):
        args = lb._args(["roms", "--watch", "--start-at", "45598", "--paused", "--speed", "0.5"])
        self.assertEqual((args.watch, args.start_at, args.paused, args.speed), (True, 45598, True, 0.5))
        self.assertEqual(lb._args(["roms"]).start_at, 40581)
        self.assertIsNone(lb._args(["roms"]).compare_well)
        self.assertEqual(lb._args(["roms", "--compare-well"]).compare_well, "both")
        self.assertEqual(lb._args(["roms", "--compare-well", "swap"]).compare_well, "swap")
        with redirect_stderr(io.StringIO()):
            for invalid in (["--start-at", str(lb.END+1)], ["--start-at", "-1"], ["--paused"],
                            ["--speed", "max"], ["--watch", "--every", "2"], ["--bad"],
                            ["--compare-well", "bad"], ["--main-only", "--compare-well"]):
                with self.assertRaises(SystemExit):
                    lb._args(["roms", *invalid])

    def test_cards_distinguish_held_and_spare_weapons(self):
        view = object.__new__(lb.LongbanViewer)
        view._card_width, view.frame = 440, lb.FULL
        lines = {}
        view._put = lambda name, value, *args: lines.update({name: value})
        view._caption_line = Mock()
        state = {"players": {2: {
            "item_candidates": [{"id": lb.NORMAL, "count": 1}], "weapon_id_hint": lb.PEAR,
        }}}
        with patch.object(lb.spectate.Spectator, "_refresh"):
            view._refresh((0, 0), "", state)
            self.assertIn("手持红缨梨花枪", lines["bag2"])
            self.assertIn("长枪×1", lines["bag2"])
            state["players"][2]["equipment_candidates"] = [{"slot": 1, "id": lb.BLADE}]
            view._refresh((0, 0), "", state)
            self.assertTrue(lines["bag2"].startswith("手持红缨梨花枪"))
            self.assertIn("反刃甲", lines["bag2"].split("背包")[0])
            del state["players"][2]["weapon_id_hint"]
            view._refresh((0, 0), "", state)
            self.assertNotIn("手持", lines["bag2"])

    def test_watch_restarts_and_closes_without_system_windows(self):
        with patch.object(lb, "LongbanViewer") as window, patch.object(lb, "PGM") as host, \
                patch.object(lb, "play", side_effect=[lb.spectate._Restart(), []]) as play:
            lb.run(lb._args(["roms", "--watch", "--start-at", "45000", "--speed", "max"]))
            self.assertEqual(host.call_count, 2)
            self.assertEqual(host.return_value.__exit__.call_count, 2)
            self.assertEqual(window.call_args.kwargs["start_at"], 45000)
            self.assertEqual(window.call_args.kwargs["lesson"].end, lb.END)
            self.assertIsNone(window.call_args.kwargs["speed"])
            self.assertTrue(play.call_args.kwargs["compare"])
            window.return_value.finish.assert_called_once()
            window.return_value.close.assert_called_once()
        with patch.object(lb, "LongbanViewer") as window, patch.object(lb, "PGM") as host, \
                patch.object(lb, "play", side_effect=lb.spectate.SpectatorClosed()):
            lb.run(lb._args(["roms", "--watch", "--main-only"]))
            window.return_value.finish.assert_not_called()
            window.return_value.close.assert_called_once()
            host.return_value.__exit__.assert_called_once()

    def test_headless_never_creates_a_window(self):
        with patch.object(lb, "LongbanViewer") as view, patch.object(lb, "PGM") as host, \
                patch.object(lb, "play", return_value=[]) as play, redirect_stdout(io.StringIO()):
            lb.main(["roms", "--main-only", "--start-at", "46093"])
            self.assertFalse(play.call_args.kwargs["compare"])
            self.assertIsNone(play.call_args.kwargs["preview"])
            view.assert_not_called()
            host.return_value.__exit__.assert_called_once()


if __name__ == "__main__":
    unittest.main()
