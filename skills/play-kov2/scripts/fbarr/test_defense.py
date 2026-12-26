"""Offline tests for the read-only M204 defense reader and input-only comparisons."""
from pathlib import Path
import re
import unittest
from unittest.mock import Mock

if __package__:
    from . import armor_lab as lab, defense as d, fire_lab, pgm
else:
    import armor_lab as lab
    import defense as d
    import fire_lab
    import pgm


def packet():
    raw = bytearray()
    for i in range(0x69, 0x7C):
        raw.extend((i, *d.CATALOG[i][1:4]) if i in d.CATALOG else (i, 0, 0, 0))
    raw.extend(d.ROLES)
    for k, label in d.FOES.items():
        raw.append(k)
        raw.extend(d.reference()["incoming"][label].values())
    return raw


class ReadOnly(unittest.TestCase):
    def test_response(self):
        machine = object.__new__(pgm.PGM)
        machine._command = Mock(return_value=packet())
        table = machine.defense()
        machine._command.assert_called_once_with(21, expected=493)
        self.assertEqual(d.reference(), table)
        self.assertEqual(len(table["armor"]), 18)
        self.assertEqual(len(table["incoming"]), 21)
        self.assertEqual(d.ROLES[13], "血赵云")
        self.assertEqual(table["incoming"]["真吕布"]["孔明"], 76)
        self.assertEqual(table["incoming"]["真吕布"]["血赵云"], 66)
        self.assertEqual(table["incoming"]["木人"]["张飞"], 64)
        self.assertEqual(table["incoming"]["张郃"]["孙权"], 40)
        self.assertEqual(table["incoming"]["吕布"]["孙权"], 52)

    def test_reject_malformed(self):
        for pos in (0, 1, 3, 61, 76, 94, 95):
            raw = packet()
            raw[pos] = 1 if pos != 1 and pos != 95 else 0
            with self.subTest(pos=pos), self.assertRaises(ValueError):
                d.decode(raw)
        with self.assertRaises(ValueError):
            d.decode(packet()[:-1])
        raw = packet()
        raw[1] = 62
        self.assertEqual(d.decode(raw)["armor"][0]["factor64"], 62)

    def test_old_host_never_fakes_live_data(self):
        machine = object.__new__(pgm.PGM)
        machine._command = Mock(side_effect=RuntimeError("kov2pgm command failed with code 99"))
        with self.assertRaisesRegex(RuntimeError, "build.py"):
            machine.defense()

    def test_read_only_command_surface(self):
        src = Path(__file__).with_name("host.cpp").read_text(encoding="utf-8")
        dispatch = src.split("switch (cmd[0])", 1)[1].split("default:", 1)[0]
        self.assertEqual([int(n) for n in re.findall(r"case\s+(\d+)\s*:", dispatch)],
                         [0, 1, 2, 3, 4, 5, 6, 7, 20, 21, 22, 23, 26, 24, 25])
        self.assertIn("case 26: n=12*5*sizeof(unsigned);rc=motion(buf.data(),n,true);break;", dispatch)
        self.assertNotIn("SekWrite", src)
        reads, files = dispatch.split("case 20:", 1)[1].split("case 24:", 1)
        self.assertNotIn("cmd[1]", reads)
        self.assertIn("cmd[1]>stateLimit", files)
        self.assertIn("region ? 6 : export_practice(packet)", files)
        self.assertIn("region ? 6 : restore_practice(packet)", files)
        self.assertIn("!protect_practice(false,packet)", src)
        self.assertIn("protect_practice(true,packet)", src)
        self.assertIn("rc=defense(buf.data(),n)", dispatch)
        self.assertIn("case 22: rc=weapon_factors(buf.data(),n)", dispatch)
        self.assertNotRegex(reads, r"cmd\s*\[")
        self.assertNotRegex(files, r"cmd\s*\[[02-9]")

    def test_av_step_and_motion_are_separate(self):
        src = Path(__file__).with_name("host.cpp").read_text(encoding="utf-8")
        av = src.split("case 7:", 1)[1].split("case 20:", 1)[0]
        self.assertIn("step(1,cmd[1],cmd[2],cmd[3],cmd[4])", av)
        self.assertEqual(re.findall(r"cmd\[(\d+)\]", av), ["1", "2", "3", "4"])
        self.assertNotIn("Sek", av)
        motion = src.split("static int motion(", 1)[1].split("static int defense(", 1)[0]
        self.assertIn("slots[]={28,36,37}", motion)
        self.assertIn("rc=motion(buf.data(),n)", src)
        self.assertNotRegex(motion, r"cmd\s*\[|step\(|SekWrite|BurnDrvFrame")

    def test_fields_and_separate_utility(self):
        armor = {r["name"]: r for r in d.reference()["armor"]}
        self.assertEqual(armor["天师道袍"]["protections"], ("防雷", "防爆", "防偷"))
        self.assertEqual(armor["明光铠"]["protections"], ("防火",))
        self.assertEqual(armor["踏云天衣"]["utility"], ("跳跃",))
        self.assertEqual(armor["反刃甲"]["protections"], ())
        self.assertEqual(armor["反刃甲"]["utility"], ("反伤",))
        self.assertEqual(armor["蛮王藤甲"]["factor64"], 51)
        self.assertEqual(armor["鱼鳞宝衣"]["protections"], ("防木化", "防混乱"))
        self.assertEqual(armor["霸王战甲"]["protections"], armor["于吉仙衣"]["protections"])


class Challenge(unittest.TestCase):
    def test_duration_and_pad_masks(self):
        frame = 0
        seen = set()
        for step in lab.OPEN:
            frame += step[0]
            if frame in lab.SCREENS:
                seen.add(frame)
        self.assertEqual((frame, seen), (4297, set(lab.SCREENS)))
        self.assertEqual(lab.SCREENS[1964], 0x2D47BA53)
        self.assertEqual({k for k, _, _ in lab.FLOOR}, set(range(0x69, 0x76)))
        for seat in (1, 2):
            self.assertEqual(set(lab.WALK[seat]), {0} | set(range(0x69, 0x76)))
            for key in lab.WALK[seat]:
                keys = lab.walk(seat, key)
                self.assertEqual(len(keys), 136)
                self.assertEqual(keys.count(pgm.A), 4 if key else 0)
                self.assertEqual(keys[104:], [0]*32)
                self.assertTrue(set(keys) <= {0, pgm.A, pgm.LEFT, pgm.RIGHT, pgm.UP, pgm.DOWN})

    def test_fire_uses_the_first_confirmed_hit(self):
        expected = [(25, 22), (21, 19), (8, 7), (8, 7), (21, 19), (21, 17), (8, 7),
                    (19, 17), (21, 17), (21, 17), (8, 7), (22, 19), (21, 19), (7, 6)]
        for item, pair in zip((0, *range(0x69, 0x76)), expected):
            self.assertEqual(tuple(d.opening_loss("黄盖", role, item, "火") for role in (5, 13)), pair)
        self.assertEqual(d.opening_loss("沙摩柯", 5, 0x6F, "火"), 23)
        self.assertEqual(d.opening_loss("沙摩柯", 5, 0x75, "火"), 9)
        self.assertEqual(d.opening_loss("沙摩柯", 5, 0x75, "爆"), 16)
        self.assertEqual(d.opening_loss("沙摩柯", 5, 0x74, "爆"), 14)
        for args in (("真吕布", 13, 0x6F, "火"), ("黄盖", 11, 0x75, "火"),
                     ("沙摩柯", 5, 0, "火"), ("黄盖", 5, 0x77, "火")):
            with self.assertRaises(ValueError):
                d.opening_loss(*args)

    def test_challenge_menu_skips_the_intro_after_all_three_unlocks(self):
        for steps in (lab.OPEN, fire_lab.MENU):
            frame = 0
            codes = []
            pads = {}
            for length, *keys in steps:
                pads[frame] = length, keys
                if keys == ["b+c+d"]:
                    codes.append(frame)
                frame += length
            self.assertEqual(len(codes), 18)
            self.assertTrue(all(f < 2606 for f in codes))
            self.assertEqual(pads[2606], (4, ["a", "a"]))
        self.assertEqual(pads[3277], (20, ["a", "a"]))
        self.assertEqual(pads[3455], (4, ["right"]))
        self.assertEqual(pads[3469], (4, ["a"]))

    def test_manual_select_relocates_gear(self):
        self.assertEqual(sum(x[0] for x in fire_lab.MENU), 3511)
        for down, right, f, *_ in fire_lab.SETUPS.values():
            self.assertEqual(3511 + sum(x[0] for x in fire_lab.selection(down, right)), f)
        drops = [dict(kind="equipment", item_id=lab.item_id(k), center_x=x, lane_y=y)
                 for k, x, y in lab.FLOOR]
        drops[0]["item_id"], drops[9]["item_id"] = drops[9]["item_id"], drops[0]["item_id"]
        plan = fire_lab.identify(drops[::-1])
        self.assertEqual(plan[0x6F], 0x75)
        self.assertEqual(plan[0x75], 0x6F)
        with self.assertRaises(RuntimeError):
            fire_lab.identify(drops[1:])
        drops[1]["center_x"] += 22
        with self.assertRaises(RuntimeError):
            fire_lab.identify(drops)

    def test_no_double_claim(self):
        with self.assertRaises(ValueError):
            lab.pickup(None, 0x6F, 0x6F)
        for x, y in lab.PAIRS:
            self.assertNotEqual(x, y)
            self.assertIn((y, x), lab.PAIRS)

    def test_matching_hits_required(self):
        hits = {f: (127, 127) for f in lab.FRAMES}
        hits.update({5177: (127, 119), 5180: (127, 111), 5199: (120, 111), 5202: (113, 111)})
        self.assertEqual(lab.verify_solo(1, 0x6F, hits)["loss_per_hit"], 7)
        self.assertEqual(lab.per_hit(2, 0x6D), 6)
        self.assertIsNone(lab.per_hit(1, 0x71))
        self.assertIsNone(lab.per_hit(2, 0x6C))
        hits[5177] = (127, 120)
        with self.assertRaises(RuntimeError):
            lab.verify_solo(1, 0x6F, hits)


if __name__ == "__main__":
    unittest.main()
