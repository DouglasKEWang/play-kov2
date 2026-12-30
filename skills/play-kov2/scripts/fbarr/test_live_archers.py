"""Keep Nanjun's first volley interruptible and account for its inventory receipt."""
import unittest

if __package__:
    from .live_duo import Controller
    from .live_tactics import _approaching_archers, _gate_smoke
    from .live_throw import LOTUS, SMOKE
    from .pgm import D
    from .test_live_tactics import scene, body, pack
else:
    from live_duo import Controller
    from live_tactics import _approaching_archers, _gate_smoke
    from live_throw import LOTUS, SMOKE
    from pgm import D
    from test_live_tactics import scene, body, pack


def approach():
    s, c, m = scene(code=LOTUS, seat=2)
    s.update(chapter=5, chapter_signal=7, phase_byte=0, section_signal=0, enemies=[])
    p = s["players"][2]
    p.update(weapon_id_hint="0x0243", gauge_full=0, hp_pixels=27)
    c[37]["hp"] = 27
    m[37] = body(562, 205)
    s["camera"]["x"] = 276
    c[28] = dict(role=53, form=53, hp=80)
    m[28] = body(990, 210, 1)
    for slot, y in ((29, 199), (35, 207)):
        c[slot] = dict(role=60, form=60, hp=59)
        m[slot] = body(786, y, 1)
    return s, c, m


class Nanjun(unittest.TestCase):
    def test_only_selected_lotus_and_actual_receipt_count(self):
        s, c, m = approach()
        self.assertEqual(_approaching_archers(s, c, m).slots, (29, 35))
        ai = Controller()
        self.assertEqual(ai.decide(1, s, c, m), (0, D))
        self.assertIsNotNone(ai.tactics.items.pending)
        self.assertFalse(ai.decide(2, s, c, m)[1] & D)
        pack(s["players"][2], (LOTUS, 2))
        self.assertFalse(ai.decide(3, s, c, m)[1] & D)
        self.assertIsNone(ai.tactics.items.pending)
        self.assertEqual(ai.tactics.items.stats["2P 铁莲花消耗"], 1)

    def test_gate_smoke_checks_ground_and_pack_before_spending(self):
        s, c, m = approach()
        p = s["players"][2]
        c[37]["hp"] = 23
        pack(p, (SMOKE, 1))
        dry = {2: dict(ripple_frames=0)}
        self.assertEqual(_gate_smoke(s, c, m, dry, True).slots, (29, 35))
        for terrain in ({}, {2: dict(ripple_frames=1)}, {2: dict(ripple_frames=0, terrain="water_cue")}):
            self.assertIsNone(_gate_smoke(s, c, m, terrain, True))
        for row, name, value in (
                (p, "lives_with_current", 2), (p, "gauge_full", 1), (p, "panel_closed", False),
                (p, "weapon_id_hint", "0x0242"), (c[37], "hp", 25), (c[28], "hp", 0),
                (c[29], "hp", 0), (m[29], "world_x", 990), (m[35], "world_y", 250),
                (m[29], "world_x", 368), (m[35], "world_x", 562),
                (s, "section_signal", 1), (s, "phase_byte", 1), (s, "chapter_signal", 8)):
            old, row[name] = row.get(name), value
            self.assertIsNone(_gate_smoke(s, c, m, dry, True), name)
            row[name] = old
        ai = Controller()
        self.assertEqual(ai.decide(1, s, c, m), (0, D))
        self.assertIsNotNone(ai.tactics.items.pending)
        self.assertFalse(ai.decide(2, s, c, m)[1] & D)
        pack(p)
        ai.decide(3, s, c, m)
        self.assertEqual(ai.tactics.items.stats["2P 烟雾弹消耗"], 1)

    def test_left_facing_and_incoming_wave(self):
        s, c, m = approach()
        s["sprites"][0][5] = 1
        self.assertIsNone(_approaching_archers(s, c, m))
        for slot in (29, 35):
            m[slot]["world_x"] = 340
        self.assertEqual(_approaching_archers(s, c, m).slots, (29, 35))

    def test_no_request_for_unclear_or_occupied_actor(self):
        for case in ("gauge", "held", "single", "prompt", "far", "lane", "cross", "high", "defend",
                     "spent", "last", "ally", "detour", "weapon", "boss", "stun", "other", "menu"):
            with self.subTest(case=case):
                s, c, m = approach()
                p = s["players"][2]
                if case == "gauge":
                    p["gauge_full"] = 1
                elif case == "held":
                    pack(p, (SMOKE, 1), (LOTUS, 3))
                elif case == "single":
                    c[35]["role"] = 58
                elif case == "prompt":
                    s["prompt"] = "choice"
                elif case == "far":
                    m[29]["world_x"] += 16
                elif case == "lane":
                    m[35]["world_y"] += 40
                elif case == "cross":
                    m[28] = body(602, 210, 3)
                elif case == "high":
                    m[29]["vertical_offset"] = -44
                elif case == "defend":
                    s["hit_lanes"] = [dict(slot=3)]
                elif case == "spent":
                    c[35]["hp"] = 0
                elif case == "last":
                    pack(p, (LOTUS, 1))
                elif case == "ally":
                    c[36] = dict(hp=4)
                elif case == "detour":
                    s["phase_byte"] = 4
                elif case == "weapon":
                    p["weapon_id_hint"] = "0x025C"
                elif case == "boss":
                    s["boss"] = dict(name="周泰", slot=1)
                elif case == "stun":
                    m[37]["mode"] = 8
                elif case == "other":
                    p["character_id"] = 5
                elif case == "menu":
                    p["open_panel"] = "items"
                self.assertIsNone(_approaching_archers(s, c, m))


if __name__ == "__main__":
    unittest.main()
