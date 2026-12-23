"""Two-seat continuation checks. Runs with the Python standard library alone."""
from hashlib import sha256
import unittest
from unittest.mock import patch

if __package__:
    from . import continuation, huarong, mengyou, raft, tomb, lumeng, recruit, rescue
    from . import finale, cart, carry, north, cheng
    from . import right
    from . import cao
    from . import relay214
    from . import golden, seven
    from . import axu
    from . import win214
    from . import wood
    from . import hammer
    from . import grotto, sanctum
    from . import lubu, den, twin
    from . import medal, duel
    from . import sunrise, windcoat, wuhall
    from . import wumount, wucrane, wuend
    from .test_niujin import expand
else:
    import continuation, huarong, mengyou, raft, tomb, lumeng, recruit, rescue
    import finale, cart, carry, north, cheng
    import right
    import cao
    import relay214
    import golden, seven
    import axu
    import win214
    import wood
    import hammer
    import grotto, sanctum
    import lubu, den, twin
    import medal, duel
    import sunrise, windcoat, wuhall
    import wumount, wucrane, wuend
    from test_niujin import expand

zh = continuation.zh


def variants(mod):
    return mod.trials(mod.read_inputs()) if hasattr(mod, "trials") else mod.TRIALS


CASES = (
    (wumount, 0xc767d4c4, "9cdcac3e443ead9595b76fe3064f8fd793dfd0e4654788817e8269d32c27b6cd"),
    (wucrane, 0xcc3ea591, "09bde2ffa91a0d145a50e0378f79baab3341fb67d73a3b190cf31125ecb902c8"),
    (wuend, 0xede8e6d1, "be872723c0c0e53ef111f9c9c9776bbeecb6fbe63bf2076ca9a5cb298fd1e9ad"),
    (sunrise, 0x1f40abce, "a7fee340a33be5230de6edd8d3cbc28138e75ff3e145ed90d03edb059b680be6"),
    (windcoat, 0xc8253a9b, "0df73da49006321501c8594221272f0126459956123f59a57f447a4e5c049333"),
    (wuhall, 0x2e7b3742, "786b8eeebae5fbc54a31b25936e2a8186799eeb1a358f13723235419e01a7705"),
    (medal, 0xae5b12ba, "958ba22555b4328c60b1c451b338b412237b39f99c5eed2a0d7f76ba38f7d52b"),
    (duel, 0xa078aef, "56529cbab76f22e13bcf8e08f95f6f300a1fac8b7084bcfc793029fff8becd3e"),
    (lubu, 0x25790182, "e18cea5fe790736ea79969142fca9fb234addf37ed0c83f2df1303253ad5e314"),
    (den, 0x62e8c727, "9f28dd8d82e84d5d7a47e827f8559bf9f4e78fd472ccdf50f89dd89899739afe"),
    (twin, 0xaeb25975, "a2bfbbc12eac3df4fb3bebb5257723587a101e85cf8fd4363c7430b9d06945a8"),
    (grotto, 0xed37cb68, "98dffd52ddc350e932ff6bc349fc1e11e3a65961c269db29ae1f8bd28026debf"),
    (sanctum, 0xc6bd7d2b, "49b1dda0a9ba54ef3dc934d7c33b44ac6bb669513b25856adb6f2690c2bd382c"),
    (hammer, 0x7c87091e, "c6beb01eb9f954a7ebdcd5e6745e0a9b8099bf90e192d83986dd73828a3a4c16"),
    (wood, 0xf664c94, "8d727e7d48985686be57e2269ba55caa2af71a127a12d5c469602726fe3ba7e6"),
    (win214, 0xe16ee7ce, "0f3fc0cb78bdbb9a1639759b17d060f42447354c3a36c150c4648580841e90ee"),
    (axu, 0x5d7e083, "9c1593c55572608b2b2409fe7465f5b7b35e3fde66abaaadf3ba39a3c199d54f"),
    (golden, 0x6a782f1b, "4a5cb6d0259ec3ea8b0799b8b68c3a286b89fce6dbaa8b10c6f8cba82acef30e"),
    (seven, 0x6b02102a, "9965e6ff05aa67fb1362ab9a0bfcdbb8fad8b6847f2f4396f664bcbf46c132fd"),
    (relay214, 0xf4fd8b3a, "c1f5d7dfe1066f02d060767e74779f90a21a11595e42ecea9f4011a7c0da4c20"),
    (cao, 0x6d15a221, "ba92fc675e3f4d5456914c452bd30a4a6efd13931f4d2dfa5eacb902ebe890f1"),
    (right, 0x6a782f1b, "5cb111e539ea0796ae0197dd475a889c772c6ef6a36846bcc90f274325b6ae46"),
    (finale, 0xadd05adb, "ce698e189f64bb37495b3cb6ac4bc10f334d3a28027947852885ee6985d0cce3"),
    (cart, 0x60ebd325, "459c5ab77fc2a3b24c040de32ad878a6e9b9cafcf11aa570e2f187a437fdea1c"),
    (carry, 0x430cbd58, "b3709329541c0def10e67a2b54625afca26ae41d8e18a66b04bed9dc63d068ba"),
    (north, 0x32f3210f, "f824146ec4961155156778429a69d057877e7786873e8302c47449c2e7adc605"),
    (cheng, 0x5fb864de, "231d9c14e3657569ca7cd221a36beca961d2fbfae0ff2577a9986fcec88cfad3"),
    (recruit, 0x430cbd58, "d4609d29c69dbf2af29daa38ac44e4e6d257f6ca75cee1b19fbfe5c06f691b2a"),
    (rescue, 0x32f3210f, "15fe5394bea37afafbed690c91c4d9dc97c5bf9f52a20d5d43fb22bf03add939"),
    (lumeng, 0x8f4e3984, "80c2783da4a0c534c2c2f0c8dcec8cc91d4602e103d340a949a62a9a5313ec4a"),
    (huarong, 0xae544490, "7bf19986fc370fae244f0495820772abf343c35102173f7ee1ee776ba40c4c72"),
    (mengyou, 0x99360622, "ca09f95bf7a85bf66451e92517b088bbc96115b663dbe3bba9c9d428606ad26e"),
    (raft, 0x4d1c05c9, "de361569d1d874613eca25ae6b710c93354f6ca49ec24fe4ddbdb45780fe8578"),
    (tomb, 0x4c15cecc, "951090eabd77ca39b4288fb3d166a51d6e67660718e90bdce44fa1336fbffc5e"),
)


class Clock:
    region, fps = 0, 60

    def __init__(self, mod, crc):
        self.mod, self.crc, self.frame = mod, crc, mod.START
        self.moves, self.arms, self.active = [], {}, None

    def step(self, n, a, b):
        if n <= 0 or (a | b) & 3:
            raise AssertionError((self.frame, n, a, b))
        self.frame += n
        out = self.moves if self.active is None else self.active[2]
        out.extend([(a, b)] * n)

    def save(self, slot):
        if slot != 28 or self.active:
            raise AssertionError("Nested comparison")
        arms = self.arms.setdefault(self.frame, [])
        _, _, points = list(variants(self.mod)[self.frame].values())[len(arms)]
        self.active = self.frame, points, []
        arms.append(self.active[2])

    def load(self, slot):
        if slot != 28 or not self.active:
            raise AssertionError("Unexpected restore")
        self.frame, self.active = self.active[0], None

    def screen(self):
        if self.frame == self.mod.START:
            return self.crc
        return (self.active[1] if self.active else self.mod.CHECKS)[self.frame].crc


class LessonTest(unittest.TestCase):
    def setUp(self):
        for obj, name, value in ((zh, "crc32", lambda v: v), (zh.replay, "read_ram", None)):
            p = patch.object(obj, name, value)
            p.start()
            self.addCleanup(p.stop)

    def test_input_integrity(self):
        for mod, _, digest in CASES:
            with self.subTest(lesson=mod.__name__):
                stream = mod.LOG.read_bytes().replace(b"\r\n", b"\n")
                self.assertEqual(sha256(stream).hexdigest(), digest)
                self.assertEqual(len(expand(mod.read_inputs())), mod.END - mod.START)
                self.assertEqual((mod.CUES[0][0], mod.CUES[-1][0]), (mod.START, mod.END))
                self.assertEqual(sorted(mod.CUES), list(mod.CUES))
                self.assertEqual(mod.GUIDE[-1][0], mod.END)
                self.assertEqual(sorted(mod.GUIDE), list(mod.GUIDE))
                self.assertEqual(max(mod.CHECKS), mod.END)

    def test_arms_keep_main_controller_frames(self):
        for mod, crc, _ in CASES:
            with self.subTest(lesson=mod.__name__):
                g, called = Clock(mod, crc), []
                def visit(game, record):
                    called.append((game.frame, record["branch"]))
                    record.clear()
                data = mod.resume(g, checkpoint=visit, compare=True)
                self.assertEqual(called, [(r["frame"], r["branch"]) for r in data])
                self.assertEqual([f for f, label in called if label == "main"], sorted(mod.CHECKS))
                self.assertEqual(g.frame, mod.END)
                self.assertIsNone(g.active)
                self.assertEqual(g.moves, expand(mod.read_inputs()))
                self.assertEqual(g.arms, {f: [expand(v[0]) for v in arms.values()]
                                          for f, arms in variants(mod).items()})
                for f, arms in variants(mod).items():
                    for name, (moves, _, points) in arms.items():
                        self.assertEqual(len(expand(moves)), max(points) - f, name)
                normal = Clock(mod, crc)
                records = mod.resume(normal)
                self.assertEqual([r["frame"] for r in records], sorted(mod.CHECKS))
                self.assertEqual(normal.moves, g.moves)
                self.assertFalse(normal.arms)

    def test_wrong_entry_rejected_before_input(self):
        for mod, crc, _ in CASES:
            for attr, bad in (("frame", mod.START+1), ("crc", crc ^ 1), ("region", 1), ("fps", 50)):
                g = Clock(mod, crc)
                setattr(g, attr, bad)
                with self.assertRaises(ValueError):
                    mod.resume(g)
                self.assertFalse(g.moves)
        with self.assertRaises(ValueError):
            raft.resume(Clock(raft, 0x4d1c05c9), every=0)

    def test_exception_restores_trial_fork(self):
        g = Clock(raft, 0x4d1c05c9)
        def interrupt(game, record):
            if record["branch"] == "bank":
                raise RuntimeError("abort")
        with self.assertRaisesRegex(RuntimeError, "abort"):
            raft.resume(g, checkpoint=interrupt, compare=True)
        self.assertIsNone(g.active)
        self.assertEqual(g.frame, 148916)
        self.assertEqual(g.moves, expand(raft.read_inputs())[:g.frame - raft.START])

    def test_loans_and_refill_are_not_summons(self):
        point = lambda f: tomb.CHECKS[f].fields
        self.assertTrue(point(155731)["can_drink1"])
        self.assertEqual(point(155743)["gauge"], (5, 0))
        self.assertEqual(point(158597)["spent_xu"], 1)
        self.assertEqual(point(158661)["used"][0], 8)
        self.assertEqual(point(158711)["exhausted1"], ((8, "0x0231"),))
        for name in ("dun", "he", "niu", "xu"):
            self.assertEqual(point(158816)[name][0], point(158783)[name][0]+1)
        self.assertEqual(point(158893)["spent_xu"], 0)
        self.assertEqual(point(158975)["xu"], (0, 0))
        self.assertEqual(point(159020)["xu"], (0, 1))

    def test_recruit_keeps_book_and_does_not_need_a_direction(self):
        branches = variants(recruit)
        self.assertEqual(sum(map(len, branches.values())), 8)
        end = recruit.CHECKS[recruit.END]
        spared = branches[97405]["book"][2][recruit.END]
        self.assertEqual(end.crc, spared.crc)
        self.assertEqual(spared.fields["team_score"], end.fields["team_score"])
        self.assertEqual((spared.fields["book"], end.fields["book"]), ((0, 2), (0, 1)))
        self.assertEqual(branches[99732]["plain"][2][recruit.END].crc, end.crc)
        for label in ("skip", "delay"):
            self.assertEqual(branches[99732][label][2][99744].fields["boss"], 4)
            self.assertEqual(branches[99732][label][2][99950].fields["ground_xu"], 0)
        self.assertEqual(branches[97904]["spear"][2][98239].fields["boss"], 479)
        self.assertEqual(recruit.CHECKS[98239].fields["boss"], 354)
        with self.assertRaises(ValueError):
            recruit.trials([(recruit.END - recruit.START, 0, 0)])

    def test_rescue_common_wait_and_failure(self):
        group = rescue.TRIALS[102034]
        self.assertEqual({v[2][102083].crc for v in group.values()}, {group["wait"][2][102083].crc})
        for key, (trial, _, points) in group.items():
            self.assertEqual(expand(trial)[:49], [(0, 0)]*49)
            self.assertEqual(points[102218].fields["prompt"], "dialogue" if key == "reverse" else None)
        self.assertEqual(expand(group["reverse"][0])[49:53], [(0, 80)]*4)
        self.assertEqual(expand(group["away"][0])[49:65], [(0, 16)]*12 + [(0, 80)]*4)
        self.assertEqual(rescue.CHECKS[103519].fields["timer"], 10)
        self.assertEqual(rescue.CHECKS[rescue.END].fields["xu"], (0, 1))

    def test_end_of_both_bosses_precedes_score_bonus(self):
        p = lambda f: finale.CHECKS[f].fields
        self.assertEqual(p(165669)["hp"], (65, 41))
        self.assertEqual(finale.TRIALS[165353]["still"][2][165669].fields["hp"], (36, 21))
        self.assertEqual(finale.TRIALS[165353]["face"][2][165669].fields["hp"], (29, 20))
        self.assertEqual(p(169843)["hp"], (39, 41))
        self.assertEqual(sum(p(171921)["score"]), 134085300)
        self.assertGreater(sum(p(171921)["score"]), sum(p(170315)["score"]))

    def test_cart_allocation_preserves_total_uses(self):
        def count(point):
            return sum(sum(point.fields[key]) for key in ("dun", "he", "niu", "xu", "caoren"))
        self.assertEqual(count(cart.CHECKS[111547]), 7)
        for f, name, total in [(111266, "cao", 9), (111266, "xu", 9), (111266, "both", 11),
                               (111362, "second", 5), (111453, "split", 6)]:
            checks = cart.TRIALS[f][name][2]
            self.assertEqual(count(checks[max(checks)]), total)
        self.assertEqual(count(carry.CHECKS[111572]), 11)
        end = carry.CHECKS[carry.END]
        self.assertEqual(count(end), 11)
        self.assertEqual(end.fields["xu"], (0, 3))
        self.assertEqual(end.fields["caoren"], (0, 2))
        self.assertEqual(end.fields["water"], (0, 1))
        self.assertEqual(end.fields["book"], (1, 2))
        same_prefix = expand(recruit.read_inputs()+rescue.read_inputs()+cart.read_inputs())
        spared = expand(carry.read_inputs())[:carry.LOAN-carry.START]
        self.assertEqual([i+carry.START for i, (a, b) in enumerate(zip(same_prefix, spared)) if a != b],
                         list(range(97405, 97409)))

    def test_north_last_hit_crouch_and_loan(self):
        for origin, name, success in [(112733, "kong_last", 0), (112784, "xu_a", 1),
                                      (112784, "zhao_last", 0), (113005, "near", 1), (113005, "short", 0),
                                      (113141, "stand", 0), (113141, "far", 0), (113141, "jump", 0),
                                      (113141, "one", 1), (113141, "tap", 1)]:
            points = north.TRIALS[origin][name][2]
            self.assertEqual(points[max(points)].fields["ground_chu"], success)
        self.assertEqual(north.CHECKS[112819].fields["form2"], "徐晃")
        for check, expected in ((north.CHECKS[114374], 7),
                                (north.TRIALS[113959]["four"][2][114006], 5)):
            self.assertEqual(sum(sum(check.fields[k]) for k in ("dun", "niu", "he", "chu", "xu", "caoren")),
                             expected)
        self.assertEqual(north.CHECKS[114173].fields["panel_sel2"], 8)
        self.assertEqual(north.CHECKS[114826].fields["caoren"], (0, 1))
        self.assertEqual(north.CHECKS[114826].fields["xu"], (0, 1))

    def test_cheng_guards_and_equipped_weapon(self):
        self.assertEqual(cheng.CHECKS[122151].fields["prompt"], "dialogue")
        self.assertEqual(cheng.CHECKS[122396].fields["ground_cheng"], 1)
        for name, (_, _, checks) in cheng.TRIALS[121929].items():
            self.assertIsNone(checks[122151].fields["prompt"])
            self.assertEqual(checks[max(checks)].fields["ground_wuyu"], 0)
            expected = {"guard2": (68, 104), "plain2": (68, 103)}.get(name, (67, 104))
            self.assertEqual(checks[122151].fields["hp"], expected)
        self.assertEqual(cheng.CHECKS[122489].fields["weapon1"], "0x024C")
        self.assertEqual(cheng.CHECKS[122600].fields["weapon1"], "0x0261")
        self.assertEqual(cheng.CHECKS[122739].fields["cheng"], (1, 0))
        trial = cheng.TRIALS[122600]
        a, b = expand(trial["fire"][0]), expand(trial["dark"][0])
        self.assertEqual([i for i in range(len(a)) if a[i] != b[i]], list(range(44, 48)))
        for key, amount in (("fire", 1034), ("dark", 1035)):
            self.assertEqual(trial[key][2][122840].fields["second_hp"], amount)

    def test_right_chamber_requires_fire_then_dash_and_protects_both_armors(self):
        main = expand(right.read_inputs())
        for key, offset, seat, mask in (("cancel", 115387, 0, 512), ("dry", 115918, 1, 512),
                                        ("coast", 116060, 1, 64), ("walk", 116046, 1, 32)):
            start = 115387 if key == "cancel" else 115918
            trial = expand(right.TRIALS[start][key][0])
            original = main[start-right.START:start-right.START+len(trial)]
            delta = [(start+i, a[0] ^ b[0], a[1] ^ b[1]) for i, (a, b) in enumerate(zip(original, trial)) if a != b]
            self.assertEqual(delta, [(i, 0 if seat else mask, mask if seat else 0)
                                     for i in range(offset, offset+4)])
        self.assertEqual(right.CHECKS[115481].fields["form1"], "许褚")
        self.assertFalse(right.CHECKS[115481].fields["ready_chu"])
        self.assertEqual(right.CHECKS[116434].fields["armor_drop"], "0x0275")
        move = right.TRIALS[116621]["move"][2][116720].fields
        self.assertEqual(move["armor"], ("0x026B", "0x0275"))
        self.assertEqual(right.CHECKS[116720].fields["armor"], move["armor"][::-1])
        self.assertEqual(right.CHECKS[right.END].fields["team_score"], 175_544_800)
        self.assertEqual(right.CHECKS[right.END].fields["hp"], (84, 79))
        self.assertEqual(right.TRIALS[118015]["zhao"][2][118347].fields["score"][1], 20_930_700)

    def test_cao_approach_from_the_boundary_and_early_guard(self):
        g = Clock(cao, 0x6d15a221)
        def stop_at_entry(game, record):
            self.assertEqual(record["branch"], "hold")
            raise RuntimeError("early")
        with self.assertRaisesRegex(RuntimeError, "early"):
            cao.resume(g, compare=True, checkpoint=stop_at_entry)
        self.assertIsNone(g.active)
        self.assertEqual((g.frame, g.moves), (cao.START, []))
        self.assertEqual(cao.CHECKS[122869].fields["hp"], (102, 104))
        for key, p2 in (("hold", 90), ("early", 88)):
            self.assertEqual(cao.TRIALS[cao.START][key][2][122869].fields["hp"], (102, p2))

    def test_cao_partial_chain_and_late_loan(self):
        mark = lambda f: cao.CHECKS[f].fields
        rows = expand(cao.read_inputs())
        self.assertEqual(mark(126564)["hits"], (2, 3))
        self.assertEqual(mark(126685)["hits"], (11,))
        self.assertEqual(mark(126685)["second_hp"], 390)
        for name, kept, hp in (("one", 0, 451), ("two", 1, 441)):
            moves, _, points = cao.TRIALS[126564][name]
            self.assertEqual(points[126685].fields["second_hp"], hp)
            main = rows[126564-cao.START:126685-cao.START]
            self.assertEqual([v[kept] for v in main], [v[kept] for v in expand(moves)])
            self.assertFalse(any(v[1-kept] for v in expand(moves)))
        self.assertEqual((mark(129992)["second_hp"], mark(129993)["second_hp"]), (1, 0))
        for name in ("dun", "he", "niu", "cheng", "xu", "caoren"):
            self.assertEqual(mark(131021)[name][0]+1, mark(131022)[name][0])
        no_loan = cao.TRIALS[130086]["split"][2][131022].fields
        self.assertEqual((no_loan["xu"], no_loan["caoren"]), ((0, 1), (0, 0)))
        trial = expand(cao.TRIALS[131233]["skip"][0])
        main = rows[131233-cao.START:131322-cao.START]
        self.assertEqual([(a[0]^b[0], a[1]^b[1]) for a, b in zip(trial, main) if a != b], [(64, 0)]*4)
        self.assertEqual(mark(cao.END)["team_score"], 213_352_400)
        self.assertEqual(mark(cao.END)["box"], (1, 0))
        self.assertEqual(mark(cao.END)["chapter"], 6)

    def test_corner_shared_prefix_stops_before_three_neutral_frames(self):
        corner = relay214.corner
        cutoff = corner.LIFT - corner.START
        self.assertEqual(cutoff, 2616)
        self.assertEqual((relay214.START, relay214.END), (96527, 96960))
        # The new replay must never send the last 94 frames of the old one.
        with patch.object(relay214.nj, "enter_chibi") as opening, patch.object(
                continuation, "run", return_value=[]) as segment:
            relay214.enter(object())
            opening.assert_called_once()
            args = segment.call_args.args
            self.assertEqual(expand(args[3]), expand(corner.read_inputs())[:cutoff])
            self.assertEqual(max(args[4]), corner.LIFT)
        self.assertEqual(relay214.CHECKS[96960].fields["score"], (342_696_100, 36_298_900))
        self.assertEqual(relay214.CHECKS[96960].fields["hits"], (214,))
        self.assertEqual(relay214.CHECKS[96960].fields["hp"], (68, 55))
        self.assertEqual(relay214.CHECKS[96960].fields["lives"], (3, 2))

    def test_relay214_order_and_two_frame_window(self):
        mod = relay214
        stream = expand(mod.read_inputs())
        self.assertEqual(stream[:3], [(0, 0)] * 3)
        for f in (96530, 96604, 96673, 96743, 96813, 96883):
            self.assertEqual([p for p, _ in stream[f-mod.START:f-mod.START+10]], [8]*3 + [24]*3 + [80]*4)
        for f in (96530, 96668, 96808):
            self.assertEqual([q for _, q in stream[f-mod.START:f-mod.START+8]], [8]*4 + [68]*4)
        for f in (96604, 96746, 96884):
            self.assertEqual([q for _, q in stream[f-mod.START:f-mod.START+4]], [80]*4)
        self.assertEqual([q for _, q in stream[96785-mod.START:96790-mod.START]], [4]*5)
        early, _, points = mod.TRIALS[96743]["early"]
        delta = [(f, x ^ p, y ^ q) for f, ((x, y), (p, q)) in
                 enumerate(zip(stream[96743-mod.START:], expand(early)), 96743) if (x, y) != (p, q)]
        self.assertEqual(delta, [(i, 0, 80) for i in (96744, 96745, 96748, 96749)])
        self.assertEqual(points[96885].crc, points[96960].crc)
        self.assertNotEqual(mod.CHECKS[96885].crc, mod.CHECKS[96960].crc)
        self.assertEqual(points[96960].fields["hits"], (185, 193))
        self.assertEqual(mod.CHECKS[96922].fields["hits"], (196, 203))


    def test_cheng_yu_second_route_and_last_slot(self):
        at = lambda f: golden.CHECKS[f].fields
        wait = golden.TRIALS[128990]
        self.assertEqual(wait["delay19"][2][129095].fields["hp"], (53, 79))
        for delay in (21, 40):
            self.assertEqual(wait[f"delay{delay}"][2][129095].fields["hp"], (84, 79))
        self.assertEqual(at(129450)["wuyu"], (1, 0))
        self.assertEqual(at(129450)["used"], (8, 6))
        wrong = golden.TRIALS[129371]["flat"][2][129450].fields
        self.assertEqual((wrong["smoke"], wrong["wuyu"]), ((1, 0), (0, 0)))
        self.assertEqual(at(129605)["weapon1"], "0x0261")
        self.assertEqual(at(golden.END)["used"], (6, 5))

    def test_all_carried_generals_refilled_on_the_same_frame(self):
        arms = seven.TRIALS[138650]
        generals = "dun he niu xu chu cheng caoren".split()
        for arm, expected in [(arms["five"][2], 5), (arms["six"][2], 6), (seven.CHECKS, 7)]:
            p, q = arm[138966].fields, arm[138967].fields
            self.assertEqual((p["refill"], q["refill"]), (1, 0))
            self.assertEqual([q[k][1] for k in generals], [p[k][1] for k in generals])
            gains = {k for k in generals if q[k][0] == p[k][0] + 1}
            self.assertEqual(len(gains), expected)
            self.assertEqual("xu" in gains, expected >= 6)
            self.assertEqual("caoren" in gains, expected == 7)
        end = seven.CHECKS[seven.END].fields
        self.assertEqual((end["xu"], end["caoren"]), ((0, 1), (0, 2)))
        self.assertEqual(end["team_score"], 215553400)
        self.assertEqual(end["chapter"], 6)


    def test_xu_chu_launch_changes_one_key_or_one_lane(self):
        p = lambda f: axu.CHECKS[f].fields
        seq = expand(axu.read_inputs())
        for at, tag, duration, bit in ((151641, "bare", 4, 128),
                                       (151761, "high", 41, 12),
                                       (151948, "no_b", 4, 128),
                                       (151948, "reverse", 8, 12)):
            data, _, alternate = axu.TRIALS[at][tag]
            trial = expand(data)
            original = seq[at - axu.START:at - axu.START + len(trial)]
            diff = [(x ^ u, y ^ v) for (x, y), (u, v) in zip(original, trial)
                    if (x, y) != (u, v)]
            self.assertEqual(diff, [(bit, 0)] * duration)
            self.assertEqual(alternate[152086].fields["boss"], 19)
        start = 151948 - axu.START
        self.assertEqual(seq[start:start+8], [(8, 272)] * 4 + [(132, 272)] * 4)
        reverse = expand(axu.TRIALS[151948]["reverse"][0])
        self.assertEqual(reverse[:8], [(4, 272)] * 4 + [(136, 272)] * 4)
        self.assertEqual(reverse[8:], seq[start+8:start+138])
        self.assertEqual(p(152123)["form1"], "许褚")
        self.assertEqual(p(151948)["pos1"], (186, 189))
        self.assertEqual(p(151948)["form1"], "许褚")
        self.assertEqual([p(f)["boss"] for f in (152008, 152009, 152086)], [19, 18, 0])
        self.assertEqual(p(152086)["hp"], (36, 74))

    def test_seventh_slot_loan_before_tablet_and_armor_exchange(self):
        p = lambda f: axu.CHECKS[f].fields
        self.assertEqual((p(152628)["lamp"], p(152628)["refill"]), ((2, 0), 1))
        for name in "dun he niu chu cheng xu caoren".split():
            self.assertEqual(p(152645)[name][0], p(152644)[name][0] + 1)
            self.assertEqual(p(152645)[name][1], 0)
        self.assertEqual(p(152645)["lamp"], p(152644)["lamp"])
        self.assertEqual(p(152880)["caoren"], (0, 3))
        self.assertEqual(p(152985)["armor"], ("0x026F", "0x026B"))
        self.assertEqual(sum(sum(p(axu.END)[g]) for g in "dun he niu chu cheng xu caoren".split()), 15)

    def test_win214_closes_the_corner_and_collects_the_seal(self):
        self.assertEqual(win214.START, relay214.END)
        p = lambda f: win214.CHECKS[f].fields
        self.assertEqual([p(f)["boss"] for f in (99784, 99785)], [1, 0])
        self.assertEqual(p(100623)["ground_xu"], 1)
        self.assertEqual(p(100678)["xu"], (0, 1))
        self.assertEqual(p(100678)["ground_xu"], 0)
        end = p(win214.END)
        self.assertEqual(end["team_score"], sum(end["score"]))
        self.assertEqual(end["team_score"], 380540500)
        self.assertEqual((end["book"], end["lamp"], end["xu"]), ((0, 2), (1, 0), (0, 1)))
        self.assertEqual((end["weapon2"], end["selected2"]), ("0x0243", "0x025C"))

    def test_win214_finishing_moves_are_isolated(self):
        origin = 99674
        seq = expand(win214.read_inputs())[origin - win214.START:]
        outcomes = {"no_ab": (46, 4), "no_28": (33, 8), "no_a": (14, 4),
                    "no_236": (0, 12), "late": (4, 8)}
        self.assertEqual(set(outcomes), set(win214.TRIALS[origin]))
        for tag, (hp, changed) in outcomes.items():
            rows, _, checks = win214.TRIALS[origin][tag]
            moves = expand(rows)
            self.assertEqual(sum(m != n for m, n in zip(seq, moves)), changed)
            self.assertEqual(checks[99811].fields["boss"], hp)
            if tag == "late":
                self.assertEqual(moves[11:19], [(80, 0)] * 4 + [(64, 0)] * 4)
                self.assertEqual(checks[100191].fields["xu"], (0, 0))
            else:
                self.assertTrue(all(a == x or a == 0 for move, ref in zip(moves, seq)
                                    for a, x in zip(move, ref)))

    def test_wood_ox_requires_the_recipient_to_stand_by_the_cart(self):
        forks = wood.TRIALS[156732]
        def branch(key):
            rows, _, marks = forks[key]
            return expand(rows), marks[157300].fields

        team, both = branch("team")
        solo, one = branch("solo")
        idle, neither = branch("no_ox")
        self.assertEqual(len(team), len(idle))
        self.assertEqual(len(team), len(solo))
        self.assertEqual([(a ^ x, b ^ y) for (a, b), (x, y) in zip(team, idle)
                          if a != x or b != y], [(512, 0)] * 4)
        self.assertEqual([a for a, _ in team], [a for a, _ in solo])
        self.assertEqual(team[26:], solo[26:])
        for k in ("dun", "he", "niu", "chu", "cheng", "xu", "caoren", "lives", "score"):
            self.assertEqual((both[k], one[k]), (neither[k], neither[k]))
        for end, hp, gauge, gold, lotus in ((both, (85, 85), (2, 1), 4, 4),
                                           (one, (85, 74), (2, 0), 4, 1),
                                           (neither, (74, 74), (1, 0), 1, 1)):
            self.assertEqual((end["hp"], end["gauge"]), (hp, gauge))
            self.assertEqual((end["gold"][0], end["lotus"][1]), (gold, lotus))

    def test_wood_cave_has_three_pulses_but_six_jumps(self):
        p = lambda f: wood.CHECKS[f].fields
        self.assertEqual([p(f)["flash"] for f in (153489, 153490, 153529, 153530, 153540, 153580, 153590)],
                         [None, "right", "right", None, "right", None, "right"])
        self.assertEqual(p(156063)["masks"], (61, 261))
        self.assertFalse(p(156448)["iron"])
        self.assertEqual(p(156449)["iron"], (181, -17))
        seq = expand(wood.read_inputs())
        for j in range(6):
            f = 156063 + j * 68 - wood.START
            control = [b for a, b in seq[f:f+35]]
            self.assertEqual(control, [128]*4 + [0]*27 + [64]*4)
        rows, _, check = wood.TRIALS[156403]["skip"]
        alternate = expand(rows)
        f = 156403 - wood.START
        self.assertEqual([(a ^ x, b ^ y) for (a, b), (x, y) in zip(seq[f:], alternate)
                          if a != x or b != y], [(0, 64)] * 4)
        self.assertFalse(check[156495].fields["iron"])

    def test_wood_pickup_confirms_slot_and_waits_to_use_it(self):
        p = lambda f: wood.CHECKS[f].fields
        self.assertEqual(p(156664)["ground_ox"], 1)
        self.assertEqual(p(156680)["ox"], (1, 0))
        self.assertEqual(p(156706)["panel_sel1"], 7)
        self.assertEqual(p(157095)["selected1"], "0x0221")
        self.assertEqual(p(157095)["ox"], (1, 0))
        for name in ("zhao", "wide"):
            checks = wood.TRIALS[156620][name][2]
            self.assertEqual(checks[max(checks)].fields["ground_ox"], 1)
            self.assertEqual(checks[max(checks)].fields["ox"], (0, 0))
        last = wood.TRIALS[156732]["hurry"][2][157036].fields
        self.assertEqual((last["ox"], last["hp"], last["gauge"]), ((0, 0), (74, 74), (1, 0)))

    def test_kongming_must_launch_before_xu_chu(self):
        p = lambda f: hammer.CHECKS[f].fields
        main = expand(hammer.read_inputs())[159887 - hammer.START:]
        self.assertEqual(main[:4], [(80, 0)] * 4)
        self.assertEqual(main[10:14], [(512, 0)] * 4)
        self.assertEqual(main[84:92], [(8, 0)] * 4 + [(132, 0)] * 4)
        self.assertEqual(main[235:247], [(8, 0)] * 4 + [(40, 0)] * 4 + [(96, 0)] * 4)
        for name, mask, hp, score in (("tap", 64, 798, 176542600),
                                      ("no_tap", 16, 925, 176490800),
                                      ("neither", 0, 925, 176490800)):
            rows, _, marks = hammer.TRIALS[159887][name]
            self.assertEqual(expand(rows), [(mask, 0)] * 4 + main[4:])
            end = marks[hammer.END].fields
            self.assertEqual((end["boss"], end["score"][0]), (hp, score))
        frames = (160040, 160048, 160056, 160064, 160072, 160149, 160162, 160175)
        self.assertEqual([p(f)["hits"][0] for f in frames], list(range(2, 10)))
        self.assertEqual(p(160123)["hits"], ())
        self.assertEqual(p(160175)["boss"], 895)
        self.assertEqual(p(hammer.END)["boss"], 798)
        self.assertEqual(p(hammer.END)["hp"], (74, 74))
        self.assertEqual(p(hammer.END)["team_score"] - sum(p(159730)["score"]), 78800)

    def test_samoke_second_attack_is_not_a_plain_swing(self):
        for start, tag, diff, hp in ((159971, "no_jump", 4, 966),
                                      (160075, "no_ax", 4, 864),
                                      (160075, "plain", 8, 840)):
            moves = expand(hammer.read_inputs())[start - hammer.START:]
            rows, _, marks = hammer.TRIALS[start][tag]
            other = expand(rows)
            self.assertEqual(len(other), len(moves))
            self.assertTrue(all(y == 0 for x, y in other))
            self.assertEqual(sum(a != b for a, b in zip(moves, other)), diff)
            self.assertEqual(marks[hammer.END].fields["boss"], hp)

    def test_cave_supplies_plate_positions_and_crane_books(self):
        g = lambda f: grotto.CHECKS[f].fields
        self.assertEqual(g(165990)["boss"], 0)
        self.assertEqual(g(165990)["hp"], (74, 74))
        self.assertEqual((g(166333)["selected1"], g(166390)["ox"]), ("0x0221", (0, 0)))
        self.assertEqual((g(166644)["gold"], g(166644)["lotus"]), ((4, 0), (0, 4)))
        self.assertEqual(g(166730)["hp"], (94, 112))
        self.assertEqual(g(167142)["gauge"], (1, 1))
        self.assertEqual((g(169620)["pos1"], g(169620)["pos2"]), ((100, 127), (150, 209)))
        self.assertEqual(g(169825)["timer"], 10)
        k = lambda f: sanctum.CHECKS[f].fields
        self.assertEqual(k(171341)["manual"], (0, 1))
        self.assertEqual(k(171410)["manual"], (0, 0))
        self.assertEqual(k(172013)["weapon1"], "0x0261")
        self.assertEqual([k(f)["lotus"][1] for f in (172013, 172217, 172304)], [4, 1, 0])
        self.assertEqual((k(172571)["timer"], k(172571)["hp"]), (93, (94, 112)))
        self.assertEqual((k(172846)["ground_canon"], k(172846)["ground_manual"]), (1, 0))
        self.assertEqual((k(172968)["selected2"], k(173068)["canon"]), ("0x0229", (0, 0)))
        self.assertEqual(k(sanctum.END)["hp"], g(166730)["hp"])
        self.assertEqual((k(sanctum.END)["boss_name"], k(sanctum.END)["boss"]), ("吕布", 1408))

    def test_lu_and_ordinary_halberd_are_exclusive(self):
        award = lubu.CHECKS
        weapon = lubu.TRIALS[184012]["weapon"][2]
        self.assertEqual(award[174811].fields["hits"], (9,))
        self.assertEqual(award[184420].fields["ground_lu"], 1)
        self.assertEqual(award[184537].fields["lu"], (0, 1))
        self.assertEqual(award[lubu.END].fields["ordinary_halberd"], (0, 0))
        self.assertEqual(weapon[184510].fields["selected2"], "0x023F")
        two = weapon[184531].fields
        self.assertEqual((two["lu"], two["ordinary_halberd"], two["halberd"]),
                         ((0, 0), (0, 1), (0, 1)))
        self.assertEqual((two["selected2"], two["weapon2"]), ("0x025C", "0x0243"))
        for mark, direction in ((award[184588], 7), (twin.CHECKS[188332], 1)):
            self.assertEqual((mark.fields["selected2"], mark.fields["panel_sel2"]),
                             ("0x0237", direction))

    def test_only_kongming_leaves_early(self):
        start = 184752
        rows, _, marks = den.TRIALS[start]["wait"]
        main = expand(den.read_inputs())[start - den.START:]
        alt = expand(rows)
        self.assertEqual(main[:79], [(8, b) for _, b in alt[:79]])
        self.assertEqual(alt[:79], [(0, b) for _, b in main[:79]])
        for path in (marks, den.CHECKS):
            self.assertEqual(path[184831].fields["timer"], 0)
            self.assertEqual(path[184831].fields["bomb"], (0, 1))
        self.assertEqual(marks[185411].fields["lives"], (2, 1))
        self.assertEqual(den.CHECKS[185197].fields["lives"], (3, 2))
        self.assertEqual(den.CHECKS[den.END].fields["hp"], (85, 103))

    def test_lu_jump_changes_one_boss_at_a_time(self):
        main = expand(twin.read_inputs())
        for start, tag, cut, end, fields in (
                (188812, "first", 188881, 189028, (660, 600)),
                (188812, "repeat", 188917, 189028, (583, 600)),
                (188812, "rise", 188940, 189028, (583, 600)),
                (189124, "strike", 189146, 189307, (481, 600)),
                (189124, "follow", 189190, 189307, (481, 549))):
            rows, _, marks = twin.TRIALS[start][tag]
            baseline = main[start - twin.START:end - twin.START]
            self.assertEqual(expand(rows),
                             [(a, b & ~128 if cut <= f < cut + 4 else b)
                              for f, (a, b) in enumerate(baseline, start)])
            last = marks[end].fields
            self.assertEqual((last["boss"], last["second_hp"]), fields)
            gain = twin.CHECKS[end].fields["score"][1] - last["score"][1]
            self.assertEqual(gain, 56000 if tag in ("first", "strike") else 0)
        self.assertEqual(twin.CHECKS[189220].fields["hp"], (76, 95))
        self.assertEqual(twin.TRIALS[189124]["follow"][2][189220].fields["hp"], (76, 85))

    def test_ko_is_not_a_safe_exit_and_rewards_are_counted_once(self):
        p = lambda f: twin.CHECKS[f].fields
        failed = twin.TRIALS[192260]["fall"][2]
        self.assertEqual((p(192786)["second_hp"], failed[192785].fields["second_hp"]), (0, 0))
        self.assertEqual(failed[192910].fields["hp"], (1, 1))
        self.assertEqual(failed[193005].fields["hp"], (0, 0))
        self.assertEqual(failed[193281].fields["lives"], (2, 1))
        self.assertEqual((p(193391)["hp"], p(193391)["lives"]), ((1, 17), (3, 2)))
        drops = p(193153)["treasure"]
        self.assertEqual((len(drops), sum(drops)), (8, 503000))
        self.assertEqual(p(193391)["team_score"] - p(193153)["team_score"], sum(drops))
        self.assertEqual(p(195215), p(twin.END))
        self.assertEqual(p(twin.END)["score"], (211232900, 83312500))
        self.assertEqual(p(twin.END)["team_score"], 294545400)

    def test_medal_route_redistributes_seals_before_both_refills(self):
        at = lambda f: medal.CHECKS[f].fields
        for before, after, returned in ((140905, 140955, 141131), (155742, 155768, 156035)):
            self.assertEqual(at(before)["used"][0], 8)
            for name in ("dun", "he", "niu", "cheng", "xu", "caoren"):
                self.assertEqual(at(after)[name], (at(before)[name][0] + 1, 0))
            self.assertEqual(at(returned)["xu"], (0, at(after)["xu"][0]))
            self.assertEqual((at(after)["lamp"], at(after)["fan"]), ((2, 0), (1, 0)))
        self.assertEqual(at(140905)["spent1"], ((3, "0x0233"),))
        self.assertEqual((at(150405)["water"], at(150405)["gauge"]), ((0, 0), (5, 0)))

    def test_second_player_with_charges_cannot_summon_twice(self):
        for mod, before, active, after, charges in ((medal, 136934, 137156, 138344, 1),
                                                   (duel, 159496, 159560, 159991, 2)):
            self.assertEqual([mod.CHECKS[t].fields["ready_xu"] for t in (before, active, after)],
                             [True, False, True])
            self.assertEqual(mod.CHECKS[active].fields["form2"], "徐晃")
            self.assertEqual(mod.CHECKS[active].fields["xu"], (0, charges))
            self.assertEqual(mod.CHECKS[after].fields["xu"], (0, charges))
            self.assertIsNone(mod.CHECKS[after].fields["form2"])

    def test_pick_up_medallion_or_face_two_bosses(self):
        m = medal.CHECKS[medal.END].fields
        self.assertEqual((m["pos1"], m["medallion"]), ((29, 187), 1))
        t = duel.CHECKS[157704].fields
        self.assertEqual(t["medallion"], 0)
        self.assertEqual((t["used"], t["team_score"]), (m["used"], m["team_score"]))
        rows, _, miss = duel.TRIALS[duel.START]["pass"]
        self.assertEqual(miss[157704].fields["medallion"], 1)
        took = expand(duel.read_inputs())[:159239 - duel.START]
        self.assertEqual(took[:4], [(64, 0)] * 4)
        self.assertEqual(expand(rows)[:len(took)], [(0, 0)] * 4 + took[4:])
        true = duel.CHECKS[159239].fields
        self.assertEqual((true["boss_name"], true["boss"]), ("真吕布", 1408))
        other = miss[159304].fields
        self.assertEqual((other["boss_name"], other["second_name"]), ("孙权", "曹操"))
        self.assertEqual((other["boss"], other["second_hp"]), (704, 704))

    def test_true_lu_single_inputs_and_spacing(self):
        def drops(frame, keys, start, end):
            trials = duel.TRIALS[frame]
            baseline = trials[keys[0]][2][start].fields
            for key in keys[1:]:
                self.assertEqual(trials[key][2][start].fields["hp"], baseline["hp"])
                for pos in ("pos1", "pos2", "boss"):
                    self.assertEqual(trials[key][2][start].fields[pos], baseline[pos])
            return [baseline["boss"] - trials[key][2][end].fields["boss"] for key in keys]
        self.assertEqual(drops(157668, ("wing", "fire", "late", "later"), 159548, 159623),
                         [6, 12, 0, 0])
        self.assertEqual(drops(159239, ("array", "wind", "bolt", "still"), 160962, 161113),
                         [0, 49, 32, 0])
        self.assertEqual(drops(159457, ("bird", "dragon", "idle"), 159477, 159685), [24, 3, 0])
        for start, a, b, frame, left, right in (
                (157668, "wing", "fire", 157775, (0, 0), (512, 0)),
                (159496, "change", "spear", 159496, (4, 512), (4, 0)),
                (161062, "break", "miss", 161106, (64, 0), (0, 0))):
            x, y = (expand(duel.TRIALS[start][k][0]) for k in (a, b))
            self.assertEqual(len(x), len(y))
            self.assertEqual([(i, u, v) for i, (u, v) in enumerate(zip(x, y), start) if u != v],
                             [(frame + j, left, right) for j in range(4)])
        trials = duel.TRIALS[161062]
        self.assertEqual(trials["break"][2][161340].fields["lives"], (3, 2))
        self.assertEqual(trials["miss"][2][161340].fields["lives"], (2, 1))

    def test_true_lu_reward_and_vermilion_item(self):
        p = lambda f: duel.CHECKS[f].fields
        self.assertEqual((p(167322)["selected2"], p(167509)["vermilion"]), ("0x0214", (0, 0)))
        self.assertEqual((p(168755)["hp"], p(168755)["timer"]), ((10, 47), 5))
        skip = duel.TRIALS[168932]["leave"][2][169217].fields
        self.assertEqual(p(169217)["team_score"] - skip["team_score"], 503000)
        self.assertEqual(p(170924)["score"], (201487500, 82493400))
        self.assertEqual(p(170924)["team_score"] - p(170923)["team_score"], 68619600)
        self.assertEqual(p(171081)["team_score"], 283980900)

    def test_wu_gate_corner_and_gray_seal(self):
        p = lambda n: sunrise.CHECKS[n].fields
        self.assertEqual(p(119349)["hp"], (60, 71))
        for k, rest in (("stand", 48), ("run", 35)):
            end = sunrise.TRIALS[119127][k][2][119349].fields
            self.assertEqual((end["hp"], end["boss"]), ((rest, 71), p(119349)["boss"]))
        self.assertEqual((p(120577)["selected2"], p(120944)["weapon2"]), ("0x025C", "0x025C"))
        self.assertEqual(p(123325)["spent1"], ((3, "0x0233"), (8, "0x023A")))
        self.assertEqual(p(123413)["caoren"], (1, 0))
        self.assertEqual(p(123687)["caoren"], (0, 1))
        other = sunrise.TRIALS[122948]["loan"][2][123556].fields
        self.assertEqual((other["caoren"], other["spent2"]), ((0, 0), ((1, "0x023A"),)))
        self.assertEqual(p(sunrise.END)["team_score"], 69729300)
        self.assertEqual(p(sunrise.END)["armor"], ("0x026B", "0x026D"))

    def test_wind_robe_needs_each_collision(self):
        main = expand(windcoat.read_inputs())
        for n, key, first, seat in ((115139, "one", 115293, 1), (115610, "two", 115637, 0),
                                    (115610, "three", 115679, 1)):
            rows, _, marks = windcoat.TRIALS[n][key]
            alt = expand(rows)
            expected = list(main[n - windcoat.START:115725 - windcoat.START])
            for i in range(first - n, first - n + 4):
                masks = list(expected[i])
                self.assertTrue(masks[seat] & 64)
                masks[seat] &= ~64
                expected[i] = tuple(masks)
            self.assertEqual(alt, expected)
            self.assertIsNone(marks[115725].fields["armor_drop"])
        self.assertEqual(windcoat.CHECKS[115725].fields["armor_drop"], "0x027A")
        self.assertEqual(windcoat.CHECKS[115841].fields["armor_drop"], "0x0277")
        self.assertEqual(windcoat.CHECKS[115873].fields["water"], (0, 1))

    def test_wind_robe_movement_is_measured_in_fixed_intervals(self):
        trials = windcoat.TRIALS[115814]
        a, b = (expand(trials[k][0]) for k in ("wind", "blade"))
        self.assertEqual([(i, y[1] ^ x[1]) for i, (x, y) in enumerate(zip(a, b), 115814) if x != y],
                         [(i, 64) for i in range(115829, 115833)])
        for k, speed in (("wind", 4), ("blade", 3)):
            pts = trials[k][2]
            self.assertEqual(pts[115875].fields["pos2"], (149, 179))
            for t in (115891, 115896, 115901):
                x, y = pts[t].fields["pos2"]
                self.assertEqual(pts[t+4].fields["pos2"], (x + 4 * speed, y))

    def test_wu_water_and_cao_ren_handoff(self):
        p = lambda f: wuhall.CHECKS[f].fields
        for t, name in ((116978, "曹仁"), (132969, "曹仁")):
            self.assertEqual((p(t)["form2"], p(t)["caoren"]), (name, (0, 1)))
        self.assertTrue(p(121480)["can_drink"])
        self.assertEqual((p(121513)["gauge"], p(121513)["water"]), ((0, 5), (0, 0)))
        self.assertEqual((p(122153)["hp"], p(122153)["boss"]), ((48, 63), 159))
        skip = wuhall.TRIALS[121433]["save"][2][122153].fields
        self.assertEqual((skip["hp"], skip["boss"]), ((1, 9), 323))
        self.assertEqual(p(130640)["hits"], (13,))
        main = expand(wuhall.read_inputs())
        for start, trial, first, mask in ((121433, "save", 121482, 512),
                                          (138907, "keep", 138962, 384)):
            alt = expand(wuhall.TRIALS[start][trial][0])
            same = main[start - wuhall.START:start - wuhall.START + len(alt)]
            self.assertEqual(alt, [(a, b & ~mask if first <= f < first + 4 else b)
                                   for f, (a, b) in enumerate(same, start)])
        self.assertEqual(p(139121)["caoren"], (1, 0))
        self.assertEqual(p(139469)["caoren"], (0, 1))
        self.assertEqual(p(wuhall.END)["armor"], ("0x026D", "0x027A"))
        self.assertEqual(p(wuhall.END)["team_score"], 74016400)

    def test_mengyou_weapon_pairs_and_armor(self):
        pairs = wumount.TRIALS[144909]
        for key in ("28b", "46b", "28a", "214a"):
            spear, halberd = (pairs[name + key] for name in ("pear", "halberd"))
            a, b = (expand(v[0]) for v in (spear, halberd))
            self.assertEqual(b, [(u, v | 512 if 144958 <= f < 144962 else v)
                                 for f, (u, v) in enumerate(a, 144909)])
            for trial in (spear, halberd):
                at = trial[2][145054].fields
                self.assertEqual((at["pos2"], at["gauge"]), ((423, 157), (0, 1)))
                result = trial[2][145078].fields
                self.assertEqual((result["hp"], result["boss"]), ((104, 103), 704))
                cost = int(trial is spear and key.endswith("b"))
                self.assertEqual(result["gauge"], (0, 1 - cost))
        main = wumount.CHECKS
        self.assertEqual(len(main[150665].fields["spent1"]), 3)
        self.assertEqual([main[150690].fields[k] for k in ("dun", "he", "caoren")], [(1, 0)] * 3)
        both = wumount.TRIALS[150776]["vine"][2][150963].fields
        self.assertEqual((both["armor"], both["armor_drop"]), (("0x026F", "0x027A"), "0x026D"))
        self.assertEqual(main[150963].fields["armor"], ("0x026D", "0x027A"))
        self.assertEqual(both["caoren"], main[150963].fields["caoren"])
        self.assertEqual(main[156190].fields["water"], (1, 0))
        self.assertEqual(wumount.TRIALS[156154]["miss"][2][156283].fields["water"], (0, 0))

    def test_crane_coop_recharge_and_expiry(self):
        p = lambda f: wucrane.CHECKS[f].fields
        self.assertEqual(p(158298)["hp"], (104, 112))
        self.assertEqual(wucrane.TRIALS[158140]["upper"][2][158298].fields["hp"], (104, 103))
        self.assertEqual(p(159731)["team_score"] - p(159593)["team_score"], 65600)
        self.assertEqual(p(159919)["gauge"], (5, 0))
        self.assertEqual(p(161590)["gauge"], (5, 5))
        idle = wucrane.TRIALS[161707]["idle"][2]
        for marks, last in ((idle, 162512), (wucrane.CHECKS, 162648)):
            self.assertEqual(marks[last].fields["gauge"], (5, 5))
            self.assertEqual(marks[last+1].fields["gauge"], (0, 0))
        for k in ("dun", "he", "caoren"):
            self.assertEqual((p(162942)[k], p(162966)[k]), ((1, 0), (2, 0)))
        keep = wucrane.TRIALS[162679]["own"][2][163010].fields
        self.assertEqual((keep["caoren"], p(163203)["caoren"]), ((0, 1), (0, 2)))
        self.assertEqual(p(164992)["medallion"], 0)
        self.assertNotIn("boss", p(166455))
        self.assertEqual((p(166475)["boss_name"], p(166475)["second_name"]), ("孙权", "曹操"))

    def test_wu_final_changes_only_the_described_buttons(self):
        main = expand(wuend.read_inputs())
        for start, name, masks, count in (
                (167629, "keepbook", (0, 512), 4),
                (169353, "keep", (0, 512), 4),
                (171988, "nogold", (0, 512), 35),
                (172160, "nofire", (512, 0), 8),
                (172633, "noherb", (512, 0), 8),
                (173126, "nosword", (64, 0), 8),
                (173126, "nospear", (0, 64), 24),
                (173686, "noloot", (64, 64), 40)):
            alt = expand(wuend.TRIALS[start][name][0])
            base = main[start - wuend.START:start - wuend.START + len(alt)]
            self.assertEqual(sum(a != b for a, b in zip(base, alt)), count, name)
            self.assertEqual(alt, [(a & ~masks[0], b & ~masks[1]) for a, b in base], name)
        trials = wuend.TRIALS[167629]
        with_book, without = (expand(trials[k][0]) for k in ("bookidle", "idle"))
        self.assertEqual(with_book[-707:], [(0, 0)] * 707)
        self.assertEqual(without, [(a, b & ~512 if 167680 <= f < 167684 else b)
                                   for f, (a, b) in enumerate(with_book, 167629)])
        for k in ("bookidle", "idle"):
            self.assertEqual(trials[k][2][168391].fields["hp"], (20, 40))

    def test_wu_final_score_and_upper_bar(self):
        p = lambda f: wuend.CHECKS[f].fields
        held = wuend.TRIALS[169353]["keep"][2][169594].fields
        for k in ("hp", "boss", "second_hp", "hits"):
            self.assertEqual(held[k], p(169594)[k])
        a, b = p(169353)["score"]
        self.assertEqual(held["score"], (a + 19200, b))
        self.assertEqual(p(169594)["score"], (a + 38400, b))
        self.assertEqual((p(171619)["boss"], p(171619)["second_hp"]), (0, 340))
        self.assertEqual((p(171988)["boss"], p(171988)["second_name"]), (None, "曹操"))
        self.assertEqual(p(172327)["second_hp"], 191)
        for start, key, value in ((171988, "nogold", 328), (172160, "nofire", 208)):
            self.assertEqual(wuend.TRIALS[start][key][2][172327].fields["second_hp"], value)
        self.assertEqual(p(173497)["second_hp"], 0)
        self.assertEqual(p(173923)["team_score"] - p(173497)["team_score"], 503000)
        skip = wuend.TRIALS[173686]["noloot"][2]
        self.assertEqual(skip[wuend.END].crc, wuend.CHECKS[wuend.END].crc)
        self.assertEqual(p(175551)["team_score"] - skip[175551].fields["team_score"], 503000)
        self.assertEqual(sum(p(175551)["score"]), 132834300)


if __name__ == "__main__":
    unittest.main()
