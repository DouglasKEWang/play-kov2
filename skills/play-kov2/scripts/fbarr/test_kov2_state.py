"""Synthetic fixtures for kov2_state. No game, emulator, ROM or external dependency."""
import contextlib
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest

if __package__:
    from .kov2_state import _xinye_fire, observe_late_mount, observe_mountain_pair
    from .kov2_state import (cave_flashes, compare_frames, item_ready, main, read_hit_labels, read_hud, read_ram,
                             read_screen_hits, read_visual_cues)
else:
    from kov2_state import _xinye_fire, observe_late_mount, observe_mountain_pair
    from kov2_state import (cave_flashes, compare_frames, item_ready, main, read_hit_labels, read_hud, read_ram,
                            read_screen_hits, read_visual_cues)


class Snapshot(unittest.TestCase):
    def test_mountain_pair_requires_two_live_bodies_and_two_matching_bars(self):
        d = self.data
        d[0x13DDA] = d[0x13DDA + 0x406] = 112
        d[0x11082] = d[0x11250] = d[0x17100] = 2
        struct.pack_into(">BBH", d, 0x1124C, 2, 2, 704)
        struct.pack_into(">BBH", d, 0x1141A, 1, 1, 352)
        struct.pack_into(">I", d, 0x11088, 0x905A2C+176)
        struct.pack_into(">I", d, 0x11256, 0x90572C+176)
        s = dict(chapter_signal=6, phase_byte=0, section_signal=0, players={1: {}, 2: {}},
                 timer_hint=94, camera=dict(x=1152, y=27))
        c = {28: dict(role=42, form=42, hp=704), 29: dict(role=41, form=41, hp=352)}
        m = {28: dict(world_x=1530, world_y=190, mode=1),
             29: dict(world_x=1369, world_y=168, mode=12)}
        self.assertEqual(observe_mountain_pair(d, s, c, m), [
            dict(name="孟优", panel="lower", slot=1, hp_pixels=704, hp_width=704),
            dict(name="孟获", panel="upper", slot=2, hp_pixels=352, hp_width=352)])
        self.assertNotIn("boss", s)
        self.assertNotIn("second_boss", s)
        for change in (dict(phase_byte=1), dict(transition=True), dict(timer_hint=0), dict(section_signal=2),
                       dict(players={1: {}}), dict(players={2: {}}), dict(prompt="dialogue")):
            self.assertIsNone(observe_mountain_pair(d, dict(s, **change), c, m))
        for other in ({28: c[28]}, {28: c[29], 29: c[28]}, {**c, 29: dict(c[29], hp=0)},
                      {**c, 29: dict(c[29], hp=41)}, {**c, 28: dict(c[28], role=45, form=45)}):
            self.assertIsNone(observe_mountain_pair(d, s, other, m))
        for change in (dict(world_x=1024), dict(world_y=251), dict(mode=0)):
            self.assertIsNone(observe_mountain_pair(d, s, c, {**m, 29: dict(m[29], **change)}))
        for offset in (0x11082, 0x11250, 0x17100, 0x1108B, 0x11259, 0x1124F, 0x1141D, 0x13DDA, 0x13DDA + 0x80C):
            with self.subTest(offset=offset):
                bad = bytearray(d)
                bad[offset] ^= 1 if offset != 0x13DDA else 112
                self.assertIsNone(observe_mountain_pair(bad, s, c, m))

    def test_only_review_mounted_panel_before_dismount(self):
        d = self.data
        d[0x13DDA], d[0x11082], d[0x17100], d[0x17121] = 1, 2, 1, 67
        struct.pack_into(">HhI", d, 0xF902, 0x0201, 197, 0x816E1C)
        struct.pack_into(">BBH", d, 0x1124C, 2, 1, 220)
        struct.pack_into(">I", d, 0x11088, 0x90592C+108)
        d[0x11084] = 4
        for pos in (0, 0x16E1C):
            struct.pack_into(">5H", d, pos, 97, 11, 0x0C42, 0xD5C4, 17*512+167)
        s = dict(chapter_signal=6, phase_byte=0, section_signal=4, players={1: {}}, timer_hint=78,
                 camera=dict(x=1021, y=33), sprites=read_ram(d, sprites=True)["sprites"])
        c = {36: dict(role=14, form=14), 28: dict(role=42, form=42, hp=220)}
        m = {28: dict(world_x=1232, world_y=197, vertical_offset=0, mode=3)}
        self.assertEqual(observe_late_mount(d, s, c, m),
                         dict(name="孟优", form="骑象", panel="lower", slot=1, hp_pixels=220, hp_width=704))
        self.assertNotIn("boss", s)
        for change in (dict(transition=1), dict(timer_hint=0), dict(sprites=[]), dict(section_signal=3),
                       dict(boss={"slot": 1}), dict(players={1: {}, 2: {}})):
            self.assertIsNone(observe_late_mount(d, dict(s, **change), c, m))
        for other in ({28: dict(c[28], role=45)}, {28: dict(c[28], hp=219)}, {36: dict(c[36], form=42)}):
            self.assertIsNone(observe_late_mount(d, s, {**c, **other}, m))
        for change in (dict(world_x=1490), dict(world_y=201), dict(vertical_offset=4)):
            self.assertIsNone(observe_late_mount(d, s, c, {28: dict(m[28], **change)}))
        for offset in (0x11082, 0x1124F, 0x11084, 0x17121, 0xF902, 0x11250, 0x16E1C):
            with self.subTest(offset=offset):
                bad = bytearray(d)
                bad[offset] ^= 4
                self.assertIsNone(observe_late_mount(bad, s, c, m))

    def test_wu_archer_cross_checks_both_upgrades_after_dropping_starter(self):
        self.player()
        self.data[0x13DD4:0x13DD7] = bytes((2, 0, 3))
        struct.pack_into(">IIHH", self.data, 0xDB86, 0x386D00, 0xA00000, 2, 0x200)
        self.word(0x13AD0, 7)
        self.number(0x114D4, 0x022A0300)
        self.data[0x11534] = 2

        def held():
            return read_ram(bytes(self.data))["players"][1]["weapon_id_hint"]

        for appearance, spare, current in ((0x386D00, 0x0245, "0x0246"),
                                           (0x386D40, 0x0246, "0x0245")):
            self.number(0xDB86, appearance)
            self.number(0x114D8, spare << 16 | 0x100)
            self.assertEqual(held(), current)
            for off, bad in ((0x13AD1, 6), (0x13DD4, 1), (0x13DD5, 1), (0x13DD6, 12),
                             (0x13DDA, 0), (0x13DDA + 0x406, 84), (0x11534, 3),
                             (0xDB91, 1), (0xDB8F, 0), (0x114DA, 2)):
                saved, self.data[off] = self.data[off], bad
                self.assertIsNone(held(), (off, bad))
                self.data[off] = saved
            self.number(0xDB86, 0x386440)  # transition
            self.assertIsNone(held())
            self.number(0xDB86, appearance)
            self.number(0x114D4, 0x02480100)
            self.assertIsNone(held())
            self.number(0x114D4, 0x022A0300)
            self.number(0x114D8, int(current, 16) << 16 | 0x100)
            self.assertIsNone(held())

    def test_hidden_archer_starter_after_baihe_requires_owner_and_complete_bag(self):
        self.player()
        self.data[0x13DD4:0x13DD7] = bytes((2, 0, 12))
        struct.pack_into(">IIHH", self.data, 0xDB86, 0x38B140, 0xA00000, 2, 0x200)
        self.number(0x114D4, 0x022A0300)
        self.data[0x11534] = 1

        def held():
            return read_ram(bytes(self.data))["players"][1]["weapon_id_hint"]

        for chapter in (3, 4, 5, 6):
            self.word(0x13AD0, chapter)
            self.assertEqual(held(), "0x0244")
        for pos, value in ((0x13DD4, 1), (0x13DD5, 1), (0x13DD6, 3), (0x13DDA, 0),
                           (0x13DDA + 0x406, 50), (0x13AD1, 2), (0x13AD1, 7),
                           (0xDB91, 1), (0xDB8F, 0), (0x11534, 2)):
            old, self.data[pos] = self.data[pos], value
            self.assertIsNone(held(), (pos, value))
            self.data[pos] = old
        for tag in (0, 0x386C80, 0x38B180, 0x38B1C0, 0x38B200, 0x38B240):
            self.number(0xDB86, tag)
            self.assertIsNone(held())
        self.number(0xDB86, 0x38B140)
        for bow in (0x0244, 0x0245, 0x0247, 0x025D):
            self.number(0x114D4, bow << 16 | 0x100)
            self.assertIsNone(held())

    def test_xinye_roof_is_observed_separately_from_the_route_request(self):
        intact = (0, 0, 224, 48, 20, 0, 0x742EBA)
        self.assertIsNone(_xinye_fire([], 2, 0))
        self.assertIs(_xinye_fire([intact], 2, 0), False)
        for w, start, stride in ((208, 0x73FBEA, 0x414), (224, 0x741462, 0x464)):
            for i in range(6):
                shape = start + i*stride
                flame = (0, 0, w, 80, 20, 0, shape)
                self.assertIs(_xinye_fire([intact, flame], 2, 0), True)
                self.assertIsNone(_xinye_fire([flame], 2, 5))
                self.assertIsNone(_xinye_fire([flame], 3, 0))
                self.assertIsNone(_xinye_fire([(*flame[:-1], shape+1)], 2, 0))

    def setUp(self):
        self.data = bytearray(0x20000)
        self.cur = 0
        self.lane = 0xF952
        self.word(0x13AD0, 1)
        self.word(0x13DC8, 3)
        self.word(0xF5CC, 498)
        self.word(0xF5D2, 16)

    def test_crane_approach_meal_follows_its_own_lane_for_any_party(self):
        self.player(3)
        self.data[0x145E0:0x145E3] = bytes((2, 2, 1))
        self.data[0x13AD0:0x13AD2] = bytes((2, 6))
        cur, lane = self.cur, self.lane
        for section, slot in ((3, 0x175EC), (4, 0x1761E), (5, 0x175D8), (7, 0x175EC)):
            self.word(0x13DC8, section)
            for pal, tag, h in ((6, 0x5872EC, 17), (6, 0x587323, 32), (6, 0x587387, 28),
                                (6, 0x5873DF, 29), (31, 0x58743A, 30), (6, 0x58743A, 30)):
                self.cur, self.lane = cur, lane
                self.draw(slot, 189, 190, 48, h, pal, tag, 229)
                drop, = read_ram(self.data)["drops"]
                self.assertEqual((drop["source"], drop["kind"], drop["observed_heal_pixels"],
                                  drop["center_x"], drop["lane_y"], drop["item_id"]),
                                 ("crane_approach", "food", 34, 213, 213, None))

    def test_crane_approach_meal_rejects_lookalikes_and_other_rooms(self):
        self.player()
        self.data[0x13AD0:0x13AD2] = bytes((2, 6))
        self.word(0x13DC8, 5)
        cur, lane = self.cur, self.lane
        self.draw(0x175EC, 200, 178, 48, 17, 6, 0x5872EC, 226)
        for off, bad in ((0x13AD0, 4), (0x13AD1, 5), (0x13DC9, 6), (0x13DC9, 2), (0x13DC9, 8)):
            old, self.data[off] = self.data[off], bad
            self.assertEqual(read_ram(self.data)["drops"], [])
            self.data[off] = old
        for w, h, pal, tag in ((32, 17, 6, 0x5872EC), (48, 18, 6, 0x5872EC),
                              (48, 17, 4, 0x5872EC), (48, 17, 6, 0x5872ED)):
            self.cur, self.lane = cur, lane
            self.draw(0x175EC, 200, 178, w, h, pal, tag, 226)
            self.assertEqual(read_ram(self.data)["drops"], [])

    def test_tomb_meal_stays_visible_during_each_draw_phase_for_the_pair(self):
        self.player()
        self.player(2)
        self.data[0x13DD4:0x13DD7] = bytes((2, 0, 5))
        self.data[0x141DA:0x141DD] = bytes((2, 1, 11))
        self.data[0x13AD0:0x13AD2] = bytes((2, 6))
        cur, lane = self.cur, self.lane

        def meal(palette, shape, height):
            self.cur, self.lane = cur, lane
            self.draw(0x17628, 240, 147, 48, height, palette, shape, 175)

        for section in (6, 7):
            self.word(0x13DC8, section)
            for pal, tag, height in ((6, 0x5875C9, 31), (6, 0x58762A, 33),
                                     (31, 0x587691, 29), (6, 0x587525, 19), (6, 0x587562, 33)):
                meal(pal, tag, height)
                drops = read_ram(self.data)["drops"]
                self.assertEqual([(d["kind"], d["observed_heal_pixels"]) for d in drops], [("food", 38)])
        for height, tag in ((31, 0x5875C9), (33, 0x58762A)):
            meal(6, tag, height)
            for off, bad in ((0x13AD0, 4), (0x13AD1, 5), (0x13DC9, 5),
                             (0x141DC, 1), (0x141E0, 0), (0x145E6, 10)):
                old, self.data[off] = self.data[off], bad
                self.assertEqual(read_ram(self.data)["drops"], [])
                self.data[off] = old
            meal(6, tag + 1, height)
            self.assertEqual(read_ram(self.data)["drops"], [])

    def test_arena_reuses_the_four_early_slots_after_victory(self):
        self.number(0x13AD0, 0x000800FF)
        self.player()
        self.draw(0x17538, 136, 148, 32, 21, 7, 0x5E1B02, 170)
        self.draw(0x17542, 194, 164, 32, 16, 6, 0x562862, 182)
        self.draw(0x1754C, 128, 151, 32, 35, 8, 0x5DFF97, 184)
        self.draw(0x17556, 101, 169, 32, 30, 7, 0x5E04C5, 196)
        self.draw(0x17628, 202, 151, 32, 21, 7, 0x5E1B02, 173)
        drops = read_ram(bytes(self.data))["drops"]
        self.assertEqual(sorted(d["center_x"] for d in drops if d["item_id"] == "0x021B"), [152, 218])
        self.assertEqual(sum(d["kind"] == "seal_refill" for d in drops), 1)
        self.assertIn("0x021E", {d["item_id"] for d in drops})
        self.assertIn("0x0231", {d["item_id"] for d in drops})
        self.number(0x13AD0, 0x00010000)
        self.assertEqual([d["center_x"] for d in read_ram(bytes(self.data))["drops"]], [218])

    def test_tiger_tally_arena_drop_and_palette(self):
        self.number(0x13AD0, 0x000800FF)
        self.player()
        self.draw(0x17538, 182, 156, 32, 12, 7, 0x5E0361, 181)
        self.draw(0x17542, 213, 156, 32, 12, 6, 0x5E0361, 181)
        self.draw(0x1754C, 234, 156, 32, 11, 7, 0x5E0361, 181)
        self.assertEqual([(d["kind"], d["item_id"], d["center_x"]) for d in read_ram(self.data)["drops"]],
                         [("inventory", "0x0239", 198)])

    def test_jiangxia_banner_drop_needs_matching_palette_and_size(self):
        self.word(0x13AD0, 3)
        self.player()
        self.draw(0x17632-0x320, 397, 159, 48, 7, 8, 0x605A50, flip=2)
        self.draw(0x17632, 397, 151, 48, 13, 6, 0x5E0336, 175)
        self.draw(0x1763C, 324, 151, 48, 13, 7, 0x5E0336, 175)
        self.draw(0x17646, 256, 151, 48, 12, 6, 0x5E0336, 175)
        self.assertEqual([(d["kind"], d["item_id"], d["center_x"], d["lane_y"])
                          for d in read_ram(self.data)["drops"]], [("inventory", "0x023B", 421, 159)])

    def test_white_tiger_highlight_is_distinct_from_riding_token(self):
        self.player()
        self.word(0x114CA, 0x0100)
        self.data[0x11534] = 5
        self.data[0x114D0] = 4
        # Xu Huang's entrance. The riding token is immediately below the artifact.
        wheel = ((0x021E0100, 402, 82, 7, 0x562FB2), (0x02440100, 430, 82, 7, 0x562B0E),
                 (0x022D0300, 430, 104, 7, 0x5629EE), (0x02390100, 374, 104, 7, 0x563282),
                 (0x02130100, 369, 81, 8, 0x564326))
        for i, (raw, x, y, pal, shape) in enumerate(wheel):
            self.number(0x114D4 + i*4, raw)
            self.draw(0x1153C + i*10, x, y, 32, 18 if i == 4 else 16, pal, shape)

        def slots():
            return read_ram(self.data)["players"][1]["panel_slots"]

        self.assertEqual(slots()[4], dict(id="0x0213", slot=5, count=1, direction=7, selected=True))
        self.assertEqual(slots()[3], dict(id="0x0239", slot=4, count=1, direction=4, selected=False))
        self.draw(0x11564, 369, 81, 32, 18, 7, 0x564326)
        self.assertFalse(slots())
        self.draw(0x11564, 369, 81, 32, 18, 8, 0x564326)
        self.number(0x114E4, 0x02130000)
        self.assertFalse(slots())

    def test_selected_spent_xu_chu_does_not_hide_zhang_he_or_niu_jin(self):
        self.player()
        self.word(0x114CA, 0x0100)
        self.data[0x11534] = 8
        self.data[0x114D0] = 4
        # Full wheel at the two kings. Slots 1 and 5 are spent. No live charge for Xu Chu.
        menu = ((0x02300000, 298, 84, 7, 0x563702), (0x021F0200, 326, 84, 8, 0x562FD6),
                (0x02330200, 326, 106, 6, 0x5628AA), (0x02340300, 326, 128, 6, 0x5628CE),
                (0x02320000, 293, 127, 7, 0x564D4E), (0x022E0300, 270, 128, 6, 0x5627F6),
                (0x022A0400, 270, 106, 7, 0x562982), (0x022C0100, 270, 84, 7, 0x5629CA))
        for i, (raw, x, y, pal, shape) in enumerate(menu):
            self.number(0x114D4 + i*4, raw)
            self.draw(0x1153C + i*10, x, y, 32, 18 if i == 4 else 16, pal, shape)

        def slots():
            return read_ram(self.data)["players"][1]["panel_slots"]

        self.assertEqual(slots()[4], dict(slot=5, id="0x0232", direction=2, count=0, selected=True))
        self.assertEqual(slots()[2], dict(slot=3, id="0x0233", direction=6, count=2, selected=False))
        self.assertEqual(slots()[3], dict(slot=4, id="0x0234", direction=3, count=3, selected=False))
        for raw, pal, shape in ((0x02320100, 7, 0x564D4E), (0x02310000, 7, 0x564D4E),
                                (0x02320000, 6, 0x564D4E), (0x02320000, 7, 0x56374A)):
            self.number(0x114D4 + 4*4, raw)
            self.draw(0x1153C + 4*10, 293, 127, 32, 18, pal, shape)
            self.assertFalse(slots())

    def test_banner_seventh_slot_with_spent_xiahou_dun(self):
        self.player()
        self.word(0x114CA, 0x0100)
        self.data[0x11534] = 7
        self.data[0x114D0] = 2
        # The third slot is an exhausted, highlighted seal before switching to the flag.
        menu = ((0x022C0300, 404, 70, 7, 0x5629CA), (0x022B0100, 432, 70, 5, 0x5629A6),
                (0x02300000, 427, 91, 7, 0x564CFE), (0x022A0400, 432, 114, 7, 0x562982),
                (0x02280100, 376, 114, 6, 0x56335A), (0x022D0100, 376, 92, 7, 0x5629EE),
                (0x023B0100, 376, 70, 6, 0x56325E))
        for i, (raw, x, y, pal, shape) in enumerate(menu):
            self.number(0x114D4 + i*4, raw)
            self.draw(0x1153C + i*10, x, y, 32, 18 if i == 2 else 16, pal, shape)

        def slots():
            return read_ram(self.data)["players"][1]["panel_slots"]

        self.assertEqual(slots()[6], dict(id="0x023B", slot=7, count=1, direction=7, selected=False))
        self.number(0x114EC, 0x023B0000)
        self.assertEqual(slots()[6]["count"], 0)
        self.data[0x114D0] = 6
        self.draw(0x11550, 432, 92, 32, 16, 7, 0x563702)
        self.draw(0x11578, 371, 69, 32, 18, 6, 0x5647D6)
        self.assertEqual(slots()[6], dict(id="0x023B", slot=7, count=0, direction=7, selected=True))
        self.number(0x114EC, 0x023B0100)
        self.assertEqual(slots()[6]["count"], 1)
        self.draw(0x11578, 371, 69, 32, 18, 7, 0x5647D6)
        self.assertFalse(slots())
        self.number(0x114EC, 0x023B0000)
        self.assertFalse(slots())

    def test_banner_exhaustion_and_wooden_soldier_attack(self):
        self.player()
        self.data[0x13DD4:0x13DD7] = bytes((2, 0, 5))
        self.data[0x11534] = 1
        self.number(0x114D4, 0x023B0100)
        self.draw(0x115DA, 186, 8, 32, 16, 6, 0x56325E)
        self.draw(0x115E4, 188, 0, 16, 8, 5, 0x564EE6)
        state = read_ram(self.data)
        self.assertEqual(state["players"][1]["selected_slot"], 1)
        self.assertTrue(item_ready(state, 1, "0x023B", 1))
        self.number(0xDB86, 0x3C4C24)
        self.assertIsNone(read_ram(self.data)["players"][1]["form_hint"])
        self.draw(0x1574E, 386, 92, 80, 75, 0, 0x50E545, 180, 1)
        self.number(0x114D4, 0x023B0000)
        # The stock has changed but the HUD still shows one charge.
        state = read_ram(self.data)
        self.assertIsNone(state["players"][1]["form_hint"])
        self.assertFalse(item_ready(state, 1, "0x023B"))
        self.draw(0x115E4, 188, 0, 16, 8, 5, 0x564EDA)
        state = read_ram(self.data)
        p = state["players"][1]
        self.assertEqual(p["spent_seals"], [dict(id="0x023B", slot=1, count=0)])
        self.assertEqual(p["item_candidates"], [])
        self.assertEqual((p["hud_item_id"], p["selected_slot"], p["hud_item_count"]), (None, None, 0))
        self.assertEqual(p["form_hint"], "木人")
        self.assertFalse(item_ready(state, 1, "0x023B"))
        self.draw(0x1574E, 390, 90, 64, 77, 0, 0x51040C, 180, 1)
        self.assertEqual(read_ram(self.data)["players"][1]["form_hint"], "木人")
        self.number(0xDB86, 0x387440)
        self.assertIsNone(read_ram(self.data)["players"][1]["form_hint"])
        self.number(0x114D4, 0x023B0001)
        self.assertFalse(read_ram(self.data)["players"][1]["spent_seals"])

    def test_tiger_tally_menu_selected_unselected_and_spent(self):
        self.player()
        self.word(0x114CA, 0x0100)
        self.data[0x11534] = 2
        self.number(0x114D4, 0x02390400)
        self.number(0x114D8, 0x021B0100)
        self.draw(0x1153C, 188, 89, 32, 18, 7, 0x5647FE, 175)
        self.draw(0x11546, 249, 90, 32, 16, 7, 0x562F46, 175)
        def slots():
            return read_ram(self.data)["players"][1]["panel_slots"]

        self.assertEqual(slots()[0], dict(id="0x0239", slot=1, count=4, direction=4, selected=True))
        self.number(0x114D4, 0x02390000)
        self.assertEqual(slots()[0]["count"], 0)
        self.assertFalse(item_ready(read_ram(self.data), 1, "0x0239"))
        self.draw(0x1153C, 188, 89, 32, 18, 6, 0x5647FE, 175)
        self.assertFalse(slots())
        self.data[0x114D0] = 1
        self.draw(0x1153C, 193, 90, 32, 16, 7, 0x563282, 175)
        self.draw(0x11546, 244, 89, 32, 18, 7, 0x564466, 175)
        self.assertEqual(slots()[0], dict(id="0x0239", slot=1, count=0, direction=4, selected=False))
        self.number(0x114D4, 0x02390100)
        self.assertEqual(slots()[0]["count"], 1)

    def test_tiger_tally_active_form_needs_matching_icon_body_and_slot(self):
        self.player()
        self.data[0x13DD4:0x13DD7] = bytes((2, 0, 5))
        self.data[0x11534] = 1
        self.number(0x114D4, 0x02390400)
        self.draw(0x115DA, 186, 8, 32, 16, 7, 0x563282)
        self.draw(0x115E4, 188, 0, 16, 8, 5, 0x564F0A)
        state = read_ram(self.data)
        self.assertEqual(state["players"][1]["hud_item_id"], "0x0239")
        self.assertTrue(item_ready(state, 1, "0x0239", 4))
        self.number(0xDB86, 0x3D3458)
        self.assertIsNone(read_ram(self.data)["players"][1]["form_hint"])
        self.draw(0x1574E, 52, 80, 160, 100, 0, 0x3EEAFE, 180)
        state = read_ram(self.data)
        self.assertEqual(state["players"][1]["form_hint"], "骑象孟优")
        self.assertFalse(item_ready(state, 1, "0x0239"))
        self.number(0x114D4, 0x023A0400)
        self.assertIsNone(read_ram(self.data)["players"][1]["form_hint"])
        self.number(0x114D4, 0x02390000)
        self.draw(0x115E4, 188, 0, 16, 8, 5, 0x564EDA)
        state = read_ram(self.data)
        self.assertEqual(state["players"][1]["form_hint"], "骑象孟优")
        self.assertFalse(item_ready(state, 1, "0x0239"))

    def test_arena_cannot_count_stale_or_conflicting_depths(self):
        self.number(0x13AD0, 0x000800FF)
        self.player()
        self.draw(0x17538, 136, 148, 32, 21, 7, 0x5E1B02)
        self.draw(0x17542, 194, 164, 32, 16, 6, 0x562862, 182)
        self.link(0x17542, 185)
        self.draw(0x1754C, 128, 151, 32, 35, 8, 0x5DFF97, 184)
        self.data[0x1754C:0x17556] = bytes(10)
        self.assertEqual(read_ram(bytes(self.data))["drops"], [])

    def word(self, addr, val):
        struct.pack_into(">H", self.data, addr, val)

    def number(self, addr, val):
        struct.pack_into(">I", self.data, addr, val)

    def link(self, pos, depth, flags=0x0201):
        struct.pack_into(">HhI", self.data, self.lane, flags, depth, 0x800000+pos)
        self.lane += 16

    def draw(self, pos, x, y, w, h, pal, shape, depth=None, flip=0):
        entry = struct.pack(">5H", x & 2047, y & 1023, flip << 13 | pal << 8 | shape >> 16,
                            shape & 65535, (w // 16) << 9 | h)
        self.data[pos:pos+10] = entry
        self.data[self.cur:self.cur+10] = entry
        self.cur += 10
        if depth is not None:
            self.link(pos, depth)

    def player(self, seat=1):
        n = seat - 1
        self.draw(0x1574E + n*100, -8 + 70*n, -2, 64, 69, n, 0x128478, 180+n)
        base = 0x13DD4 + 0x406*n
        self.number(base+10, 65600+n)
        self.word(base+4, 0xAB02)
        self.data[base+6] = 88 if not n else 80
        self.data[0x15D20 + 0x80*n] = 54
        if n < 3:
            self.number(0x14016 + 0x406*n, (0x90422C, 0x9042A4, 0x90592C)[n])
            self.data[0x14014 + 0x406*n] = 3

    def boss(self, hp=307):
        self.data[0x11082] = 2
        self.data[0x17100] = 1
        self.word(0x1124C, 0x0101)
        self.word(0x1124E, hp)
        self.number(0x11088, 0x90592C + hp // 8 * 4)
        self.data[0x11084] = hp % 8

    def test_small_negative_camera_is_scoped_to_chapter_one(self):
        self.player()
        self.word(0xF5CC, 65531)
        self.word(0xF5D2, 65534)
        snap = read_ram(self.data)
        self.assertEqual((snap["camera"]["x"], snap["camera"]["y"]), (-5, -2))
        self.assertEqual(snap["players"][1]["lane_y"], 182)
        self.word(0x13AD0, 2)
        self.assertFalse(read_ram(self.data)["players"][1]["position_valid"])
        self.word(0x13AD0, 1)
        self.word(0xF5D2, 65533)
        self.assertFalse(read_ram(self.data)["players"][1]["position_valid"])

    def test_negative_y_on_changban_needs_a_corresponding_foot_lane(self):
        self.player(2)
        self.word(0x13AD0, 0x0103)
        self.word(0xF5CC, 1215)
        self.word(0xF5D2, 65534)
        # A lone sentinel, with a distant or missing player, is insufficient.
        self.assertTrue(read_ram(self.data)["pause_combat"])
        self.draw(0x1574E, 234, 117, 64, 69, 0, 0x128478, 183)
        self.data[0x13DD4:0x13DD7] = bytes((2, 0, 5))
        for cy in (-2, -1, 0, 1):
            self.word(0xF5D2, cy & 65535)
            snap = read_ram(self.data)
            self.assertEqual(snap["camera"], {"x": 1215, "y": cy})
            self.assertFalse(snap["pause_combat"])
            self.assertEqual(183 - cy, snap["players"][1]["lane_y"])
        for word, cy in ((0x0103, -3), (0x0503, -2), (0x0102, -2)):
            self.word(0x13AD0, word)
            self.word(0xF5D2, cy & 65535)
            self.assertFalse(read_ram(self.data)["players"][1]["position_valid"])

    def test_baihe_negative_pan_checks_visible_feet_at_any_seat(self):
        for seat in (1, 2, 3, 4):
            with self.subTest(seat=seat):
                self.setUp()
                self.word(0x13AD0, 0x0202)
                self.word(0xF5CC, 995)
                self.word(0xF5D2, 65534)
                self.player(seat)
                self.assertTrue(read_ram(self.data)["pause_combat"])
                other = 1 + seat % 4
                base = 0x13DD4 + 0x406*(other-1)
                self.draw(0x1574E + 100*(other-1), 234, 117, 64, 69, other-1, 0x128478, 183)
                self.data[base:base+3] = bytes((2, 0, 5))
                for cy in (-2, -1, 0):
                    self.word(0xF5D2, cy & 65535)
                    s = read_ram(self.data)
                    self.assertEqual(s["camera"], {"x": 995, "y": cy})
                    self.assertEqual(s["players"][other]["lane_y"], 183 - cy)
                for cx, cy, room in ((65534, -2, 0x0202), (995, -3, 0x0202), (995, -2, 0x0502)):
                    self.word(0x13AD0, room)
                    self.word(0xF5CC, cx)
                    self.word(0xF5D2, cy & 65535)
                    self.assertFalse(read_ram(self.data)["players"][other]["position_valid"])

    def test_camera_pan_below_the_playfield_releases_attack_aim(self):
        self.draw(0x1574E, 303, 150, 112, 85, 0, 0x08F6D3, 240)
        self.data[0x13DD4:0x13DD7] = bytes([2, 0, 11])
        p = read_ram(self.data)["players"][1]
        self.assertEqual(p["clipped_edge"], "bottom")
        self.assertFalse(p["position_valid"])
        self.assertIsNone(p["lane_y"])

    def test_right_edge_hint_is_not_a_combat_position(self):
        self.draw(0x1574E, 380, 104, 144, 72, 0, 0x08F6D3, 182)
        self.data[0x13DD4:0x13DD7] = bytes([2, 0, 11])
        p = read_ram(self.data)["players"][1]
        self.assertEqual(p["clipped_edge"], "right")
        self.assertFalse(p["position_valid"])
        self.assertIsNone(p["center_x"])
        self.data[0x13DD4] = 0
        self.assertNotIn("clipped_edge", read_ram(self.data)["players"][1])

    def test_input_contract(self):
        for bad in (bytes(0x1FFFF), bytes(0x20001)):
            with self.assertRaises(ValueError):
                read_ram(bad)
        with self.assertRaises(TypeError):
            read_ram(0x20000)
        before = bytes(self.data)
        self.assertEqual(read_ram(memoryview(self.data)), read_ram(before))
        self.assertEqual(self.data, before)

    def test_stale_score_does_not_create_player(self):
        self.number(0x13DDE, 1000000)
        s = read_ram(self.data)
        self.assertEqual(s["players"], {})
        self.assertEqual(s["seat_candidates"], [None]*4)
        self.assertIsNone(s["camera"])
        self.assertIsNone(s["chapter"])
        self.assertNotIn("sprites", s)

    def test_sprite_cap_and_stop(self):
        for i in range(257):
            self.word(i*10+8, 0x0201)
        self.assertEqual(read_ram(self.data)["sprite_count"], 256)
        self.word(18, 0x8000)
        self.assertEqual(len(read_ram(self.data, sprites=True)["sprites"]), 1)

    def test_68000_seats_and_bars(self):
        for seat in (1, 2, 3, 4):
            self.player(seat)
        s = read_ram(self.data)
        self.assertEqual(s["camera"], {"x": 498, "y": 16})
        self.assertEqual((s["chapter"], s["section_signal"]), (1, 3))
        self.assertEqual([p["score"] for p in s["seat_candidates"]], list(range(65600,65604)))
        p = s["players"][1]
        self.assertEqual(p["sprite_index"], 0)
        self.assertEqual(p["xywh"], [-8,-2,64,69])
        self.assertEqual((p["center_x"], p["lane_y"]), (24,164))
        self.assertEqual((p["lives_with_current"], p["hp_pixels"], p["hp_width"]), (2,51,88))
        self.assertEqual(s["players"][2]["gauge_pixels"], 54)
        self.assertEqual(s["players"][3]["hp_pixels"], 51)
        self.assertIsNone(s["players"][4]["hp_pixels"])

    def test_fourth_seat_has_its_own_bar_and_gauge(self):
        self.player(4)
        base = 0x13DD4 + 3*0x406
        self.data[base:base+3] = bytes((2, 3, 1))
        self.data[base+6] = 96
        tail = 0x14014 + 3*0x406
        self.number(tail+2, 0x9059BC)
        self.data[0x15EA0] = 32
        p = read_ram(self.data)["players"][4]
        self.assertEqual((p["hp_pixels"], p["hp_width"], p["gauge_pixels"]), (96, 96, 32))
        self.number(tail+2, 0x9059B0)
        self.data[tail] = 4
        self.assertEqual(read_ram(self.data)["players"][4]["hp_pixels"], 76)
        self.number(tail+2, 0x905940)
        self.assertIsNone(read_ram(self.data)["players"][4]["hp_pixels"])

    def test_duplicate_actor_and_ambiguous_lane(self):
        self.player()
        self.link(0x1574E, 196)
        self.assertIsNone(read_ram(self.data)["players"][1]["lane_y"])
        self.data[0x157B2:0x157BC] = self.data[:10]
        self.assertEqual(read_ram(self.data)["players"], {})
        self.data[0x157B2:0x157BC] = bytes(10)
        self.data[10:20] = self.data[:10]
        self.assertEqual(read_ram(self.data)["players"], {})

    def test_impossible_bar_values(self):
        self.player()
        self.data[0x14014] = 9
        self.data[0x15D20] = 65
        p = read_ram(self.data)["players"][1]
        self.assertIsNone(p["hp_pixels"])
        self.assertIsNone(p["gauge_pixels"])
        self.data[0x14014] = 0
        for end in (0x904210,0x904215,0x904244):
            self.number(0x14016,end)
            self.assertIsNone(read_ram(self.data)["players"][1]["hp_pixels"])

    def test_verify_item_before_use_including_expired_ally_slot(self):
        self.player()
        self.data[0x11534] = 3
        self.number(0x114D4, 0x021F0100)
        self.number(0x114D8, 0x02330000)
        self.number(0x114DC, 0x02340100)
        self.data[0x114D0] = 2
        self.draw(0x115DA, 185, 8, 32, 16, 6, 0x5628CE)
        self.draw(0x115E4, 188, 0, 16, 8, 5, 0x564EE6)
        state = read_ram(self.data)
        p = state["players"][1]
        self.assertEqual((p["inventory_slot_count"], len(p["item_candidates"])), (3, 2))
        self.assertTrue(item_ready(state, 1, "0x0234"))
        self.assertTrue(item_ready(state, 1, "0x0234", 1))
        for seat, code, qty in ((1, "0x021F", 1), (1, "0x0234", 2), (True, "0x0234", 1),
                                (2, "0x0234", 1), (1, "0x0234", True), (1, "0x0233", 0)):
            self.assertFalse(item_ready(state, seat, code, qty))
        self.assertFalse(item_ready(dict(state, pause_combat=True), 1, "0x0234"))
        self.data[0x114CA] = 1  # menu opening, glyphs not yet visible
        self.assertFalse(item_ready(read_ram(self.data), 1, "0x0234"))
        self.data[0x114CA] = 0
        self.data[0x11534] = 9
        self.assertIsNone(read_ram(self.data)["players"][1]["inventory_slot_count"])
        self.assertFalse(item_ready(read_ram(self.data), 1, "0x0234"))

    def test_selected_fire_and_water(self):
        for n, (kind, palette, icon, digit, count) in enumerate((
            (0x022B, 5, 0x5629A6, 0x564EF2, 2),
            (0x021B, 7, 0x562F46, 0x564EE6, 1),
        )):
            self.player(n+1)
            bag = 0x114D4 + n*0x12E
            self.data[bag + 0x60] = 8
            self.data[bag - 4] = 7
            self.word(bag,0x022A)
            self.word(bag+2,0x0003)
            self.word(bag+28,kind)
            self.word(bag+30,count*256+127)
            self.draw(0x115DA+n*0x12E,186+240*n,8,32,16,palette,icon)
            self.draw(0x115E4+n*0x12E,188+240*n,0,16,8,5,digit)
            self.draw(0x15CB8+n*10,168+240*n,8,16,8,5,0x564F0A)
            p = read_ram(self.data)["players"][n+1]
            self.assertEqual(p["gauge_full"],4)
            self.assertEqual(p["hud_item_id"],f"0x{kind:04X}")
            self.assertEqual(p["item_candidates"],[{"slot":8,"id":p["hud_item_id"],"count":count}])
            self.data[bag+30] += 1
            self.assertIsNone(read_ram(self.data)["players"][n+1]["hud_item_id"])

    def test_unknown_glyphs_and_items(self):
        self.player()
        self.draw(0x15CB8,168,8,16,8,5,0x564F22)
        self.draw(0x115DA,186,8,32,16,7,0x5629A6)
        self.draw(0x115E4,188,0,16,8,5,0x564EE6)
        self.data[0x11534] = 1
        self.word(0x114D4,0x022B)
        self.word(0x114D6,0x0100)
        p = read_ram(self.data)["players"][1]
        self.assertIsNone(p["gauge_full"])
        self.assertIsNone(p["hud_item_id"])

    def test_five_stock_max_requires_flag_and_full_progress(self):
        self.player(2)
        self.draw(0x15CC2, 408, 9, 16, 8, 5, 0x564F16)
        self.data[0x15DA0] = 64
        p = read_ram(self.data)["players"][2]
        self.assertEqual(p["gauge_full"], 5)
        self.assertIsNone(p["gauge_max_hint"])
        self.data[0x15D9F] = 1
        self.assertTrue(read_ram(self.data)["players"][2]["gauge_max_hint"])
        self.data[0x15DA0] = 63
        self.assertIsNone(read_ram(self.data)["players"][2]["gauge_max_hint"])

    def test_consumed_middle_slot_leaves_stale_tail(self):
        self.player(2)
        start = 0x11602
        self.data[0x11662] = 2
        for k, row in enumerate((0x022A0300, 0x021B0100, 0x021B0100)):
            self.number(start + 4*k, row)
        p = read_ram(self.data)["players"][2]
        self.assertEqual([(v["id"], v["count"]) for v in p["item_candidates"]],
                         [("0x022A", 3), ("0x021B", 1)])
        self.number(start + 8, 0x022B0100)
        self.assertEqual(len(read_ram(self.data)["players"][2]["item_candidates"]), 2)
        self.data[0x11662] = 3
        self.assertEqual(len(read_ram(self.data)["players"][2]["item_candidates"]), 3)
        self.data[0x11662] = 9
        self.assertEqual(read_ram(self.data)["players"][2]["item_candidates"], [])

    def test_checked_character_ids_and_invalid_headers(self):
        self.player()
        self.data[0x13DD4] = 2
        order = (0, 6, 1, 7, 4, 8, 3, 2, 5, 9, 15, 10, 16, 13, 17, 12, 11, 14)
        names = "关羽 貂蝉 张飞 庞统 马超 孙权 黄忠 赵云 孔明 逆关羽 伪貂蝉 莽张飞 隐庞统 锦马超 霸孙权 猛黄忠 血赵云 智孔明"
        for code, name in zip(order, names.split()):
            self.data[0x13DD6] = code
            p = read_ram(self.data)["players"][1]
            self.assertEqual((p["character_id"], p["character_name"]), (code, name))
        self.data[0x13DD6] = 18
        self.assertIsNone(read_ram(self.data)["players"][1]["character_name"])
        self.data[0x13DD6] = 0
        self.data[0x13DD5] = 1
        self.assertIsNone(read_ram(self.data)["players"][1]["character_id"])

    def test_cao_ren_form_preserves_character_and_skips_spent_seal(self):
        self.draw(0x157B2, 115, 104, 240, 83, 1, 0x2495EE, 200)
        self.data[0x141DA:0x141DD] = bytes((2, 1, 11))
        self.data[0x11662] = 1
        self.number(0x11602, 0x023A0000)
        self.draw(0x11708, 426, 8, 32, 16, 7, 0x56323A)
        self.draw(0x11712, 428, 0, 16, 8, 5, 0x564EDA)
        p = read_ram(self.data)["players"][2]
        self.assertEqual((p["character_name"], p["form_hint"]), ("血赵云", "曹仁"))
        self.assertFalse(p["item_candidates"])
        self.assertIsNone(p["hud_item_id"])
        self.assertIsNone(read_ram(self.data)["boss"])
        self.data[0x11604] = 1
        self.assertIsNone(read_ram(self.data)["players"][2]["form_hint"])

    def test_xiahou_form_needs_the_spent_seal_and_timed_icon(self):
        self.draw(0x1574E, 112, 97, 160, 90, 0, 0x28D6AC, 184)
        self.data[0x13DD4:0x13DD7] = bytes((2, 0, 5))
        self.data[0x11534] = 1
        self.number(0x114D4, 0x02300000)
        self.draw(0x115DA, 186, 8, 32, 16, 7, 0x563702)
        self.draw(0x115E4, 188, 0, 16, 8, 5, 0x564EDA)
        self.assertIsNone(read_ram(self.data)["players"][1]["form_hint"])
        self.number(0xDB86, 0x38B780)
        p = read_ram(self.data)["players"][1]
        self.assertEqual((p["character_id"], p["form_hint"]), (5, "夏侯惇"))
        self.assertFalse(p["item_candidates"])
        self.assertIsNone(p["hud_item_id"])
        self.assertIsNone(p["weapon_id_hint"])
        self.assertIsNone(read_ram(self.data)["boss"])
        self.data[0x114D6] = 1
        self.assertIsNone(read_ram(self.data)["players"][1]["form_hint"])

    def test_zhang_he_form_preserves_kongming_identity(self):
        self.draw(0x1574E, 49, 104, 144, 90, 0, 0x2E5792, 184)
        self.data[0x13DD4:0x13DD7] = bytes((2, 0, 5))
        self.data[0x11534] = 1
        self.number(0x114D4, 0x02330000)
        self.number(0xDB86, 0x38B840)
        self.draw(0x115DA, 186, 8, 32, 16, 7, 0x56376E)
        self.draw(0x115E4, 188, 0, 16, 8, 5, 0x564EDA)
        p = read_ram(self.data)["players"][1]
        self.assertEqual((p["character_id"], p["form_hint"]), (5, "张郃"))
        self.assertFalse(p["item_candidates"])
        self.assertIsNone(p["hud_item_id"])
        self.assertIsNone(read_ram(self.data)["boss"])
        self.number(0xDB86, 0x3874C0)
        self.assertIsNone(read_ram(self.data)["players"][1]["form_hint"])

    def test_cheng_yu_needs_body_tag_selected_spent_seal_and_badge(self):
        start = self.cur
        self.draw(0x1574E, 91, 130, 96, 83, 0, 0x23B9E2, 211)
        self.data[0x13DD4:0x13DD7] = bytes((2, 0, 5))
        self.data[0x11534] = 1
        self.number(0x114D4, 0x022E0000)
        self.number(0xDB86, 0x38B6C0)
        self.draw(0x115DA, 186, 8, 32, 16, 7, 0x5636BA)
        self.draw(0x115E4, 188, 0, 16, 8, 5, 0x564EDA)
        state = read_ram(self.data)
        p = state["players"][1]
        self.assertEqual(p["form_hint"], "程昱")
        self.assertEqual(p["spent_seals"], [dict(id="0x022E", slot=1, count=0)])
        self.assertFalse(item_ready(state, 1, "0x022E"))
        for idx in (0x13DD6, 0x114D0, 0x114D5, 0x114D6, 0xDB89, 0x115DB):
            self.data[idx] ^= 1
            self.assertIsNone(read_ram(self.data)["players"][1]["form_hint"])
            self.data[idx] ^= 1

        # Keep the body in the render queue, but swap to a different form.
        self.data[0x1574E + 5] = self.data[start + 5] = 0x24
        self.assertIsNone(read_ram(self.data)["players"][1]["form_hint"])

    def test_niu_jin_ally_requires_kongming_body_tag_and_spent_seal(self):
        self.draw(0x1574E, 93, 102, 144, 87, 0, 0x29E28F, 184)
        self.data[0x13DD4:0x13DD7] = bytes((2, 0, 5))
        self.data[0x11534], self.data[0x114D0] = 8, 7
        self.number(0x114F0, 0x02340000)
        self.number(0xDB86, 0x38B7C0)
        self.draw(0x115DA, 186, 8, 32, 16, 7, 0x563792)
        self.draw(0x115E4, 188, 0, 16, 8, 5, 0x564EDA)
        state = read_ram(self.data)
        p = state["players"][1]
        self.assertEqual((p["character_name"], p["form_hint"]), ("孔明", "牛金"))
        self.assertIsNone(state["boss"])
        self.assertFalse(item_ready(state, 1, "0x0234"))
        for idx in (0x13DD6, 0x114D0, 0x114F1, 0x114F2, 0xDB89):
            self.data[idx] ^= 1
            self.assertIsNone(read_ram(self.data)["players"][1]["form_hint"])
            self.data[idx] ^= 1

    def test_active_general_can_have_charges_left(self):
        for code, badge, count, digit, shape, tag, name in (
                (0x0232, 0x562886, 1, 0x564EE6, 0x2D8D4C, 0x38B800, "许褚"),
                (0x0233, 0x5628AA, 2, 0x564EF2, 0x2E0123, 0x38B840, "张郃"),
                (0x0234, 0x5628CE, 2, 0x564EF2, 0x2A0123, 0x38B7C0, "牛金"),
                (0x0230, 0x56283E, 1, 0x564EE6, 0x280123, 0x38B780, "夏侯惇")):
            with self.subTest(name=name):
                self.setUp()
                self.draw(0x1574E, 154, 94, 144, 87, 0, shape, 180)
                self.data[0x13DD4:0x13DD7] = bytes((2, 0, 5))
                self.data[0x11534] = 1
                self.number(0x114D4, (code << 16) | (count << 8))
                self.number(0xDB86, tag)
                self.draw(0x115DA, 186, 8, 32, 16, 6, badge)
                self.draw(0x115E4, 188, 0, 16, 8, 5, digit)
                s = read_ram(self.data)
                p = s["players"][1]
                self.assertEqual((p["form_hint"], p["hud_item_count"]), (name, count))
                self.assertEqual(p["spent_seals"], [])
                self.assertFalse(item_ready(s, 1, f"0x{code:04X}"))
                for pos in (0x114D6, 0x13DD6, 0xDB89, 0x114D0):
                    self.data[pos] ^= 1
                    self.assertIsNone(read_ram(self.data)["players"][1]["form_hint"])
                    self.data[pos] ^= 1
                self.number(0xDB86, 0x3874C0)
                self.assertIsNone(read_ram(self.data)["players"][1]["form_hint"])

    def test_timed_lu_bu_and_xu_chu_end_before_their_gray_badges_disappear(self):
        for i, hero, shape, tag, seal, badge, form in (
                (1, 11, 0x3DEDAD, 0x38BA00, 0x0237, 0x5637FE, "吕布"),
                (0, 5, 0x2C6E2A, 0x38B800, 0x0232, 0x56374A, "许褚")):
            actor = 0x1574E + 100*i
            base = 0x13DD4 + 0x406*i
            offset = 0x12E*i
            drawn = self.cur
            self.draw(actor, 101, 90, 144, 88, i, shape, 174)
            self.data[base:base+3] = bytes((2, i, hero))
            self.data[0x11534 + offset] = 1
            self.number(0x114D4 + offset, seal << 16)
            self.number(0xDB86 + 0x20*i, tag)
            self.draw(0x115DA + offset, 186+240*i, 8, 32, 16, 7, badge)
            self.draw(0x115E4 + offset, 188+240*i, 0, 16, 8, 5, 0x564EDA)
            state = read_ram(self.data)
            p = state["players"][i+1]
            self.assertEqual((p["character_id"], p["form_hint"]), (hero, form))
            self.assertEqual(p["spent_seals"], [dict(slot=1, id=f"0x{seal:04X}", count=0)])
            self.assertFalse(item_ready(state, i+1, f"0x{seal:04X}"))
            self.assertIsNone(state["boss"])
            for pos in (actor+5, drawn+5):
                self.data[pos] ^= 8
            self.assertIsNone(read_ram(self.data)["players"][i+1]["form_hint"])
            for pos in (actor+5, drawn+5):
                self.data[pos] ^= 8
            for pos in (base+2, 0x114D0+offset, 0x114D6+offset, 0xDB89+0x20*i):
                self.data[pos] ^= 8
                self.assertIsNone(read_ram(self.data)["players"][i+1]["form_hint"])
                self.data[pos] ^= 8
            self.number(0xDB86+0x20*i, 0x38B100 if i else 0x387540)
            self.assertIsNone(read_ram(self.data)["players"][i+1]["form_hint"])

    def test_two_player_xu_huang_spent_seal_and_active_form(self):
        self.draw(0x157B2, 101, 90, 144, 88, 1, 0x390ABC, 174)
        self.data[0x141DA:0x141DD] = bytes((2, 1, 11))
        self.data[0x11662], self.data[0x115FE] = 1, 0
        self.number(0x11602, 0x02310000)
        self.number(0xDBA6, 0x38B9C0)
        self.draw(0x11708, 426, 8, 32, 16, 7, 0x563726)
        self.draw(0x11712, 428, 0, 16, 8, 5, 0x564EDA)
        state = read_ram(self.data)
        p = state["players"][2]
        self.assertEqual((p["character_id"], p["form_hint"]), (11, "徐晃"))
        self.assertEqual(p["spent_seals"], [dict(slot=1, id="0x0231", count=0)])
        self.assertFalse(item_ready(state, 2, "0x0231"))
        for pos in (0x141DC, 0x115FE, 0x11603, 0x11604, 0xDBA9):
            self.data[pos] ^= 1
            self.assertIsNone(read_ram(self.data)["players"][2]["form_hint"])
            self.data[pos] ^= 1

    def test_live_xu_huang_seal_does_not_allow_a_second_summon(self):
        for count, body in ((1, 0x39F21B), (2, 0x3A6AC5), (2, 0x38F271)):
            with self.subTest(count=count, body=body):
                self._check_refilled_xu(count, body)

    def _check_refilled_xu(self, count, body):
        self.cur, self.lane = 0, 0xF952
        self.draw(0x157B2, 101, 90, 144, 88, 1, body, 174)
        self.data[0x141DA:0x141DD] = bytes((2, 1, 11))
        self.data[0x11662], self.data[0x115FE] = 1, 0
        self.word(0x115F8, 0x0100)
        self.number(0x11602, 0x02310000 | (count << 8))
        self.number(0xDBA6, 0x38B9C0)
        self.draw(0x11708, 426, 8, 32, 16, 6, 0x562862)
        self.draw(0x11712, 428, 0, 16, 8, 5, 0x564EDA + 12 * count)
        state = read_ram(self.data)
        p = state["players"][2]
        self.assertEqual((p["hud_item_id"], p["hud_item_count"]), ("0x0231", count))
        self.assertEqual(p["form_hint"], "徐晃")
        self.assertFalse(item_ready(state, 2, "0x0231"))
        self.number(0xDBA6, 0x38B100)
        self.assertIsNone(read_ram(self.data)["players"][2]["form_hint"])
        self.number(0xDBA6, 0x38B9C0)
        self.cur = 0
        self.draw(0x157B2, 101, 90, 144, 88, 1, 0x8C31C)
        self.assertIsNone(read_ram(self.data)["players"][2]["form_hint"])

    def test_second_player_refilled_cao_ren_is_active_only_in_matching_form(self):
        self.draw(0x157B2, 103, 86, 96, 78, 1, 0x2482B5, 174)
        self.data[0x141DA:0x141DD] = bytes((2, 1, 11))
        self.data[0x11662], self.data[0x115FE] = 1, 0
        self.word(0x115F8, 0x0100)
        self.number(0x11602, 0x023A0100)
        self.number(0xDBA6, 0x38B700)
        self.draw(0x11708, 426, 8, 32, 16, 7, 0x56323A)
        self.draw(0x11712, 428, 0, 16, 8, 5, 0x564EE6)
        state = read_ram(self.data)
        self.assertEqual(state["players"][2]["form_hint"], "曹仁")
        self.assertFalse(item_ready(state, 2, "0x023A"))
        for pos in (0x141DC, 0x115FE, 0x11603, 0x11604, 0xDBA9):
            self.data[pos] ^= 1
            self.assertIsNone(read_ram(self.data)["players"][2]["form_hint"])
            self.data[pos] ^= 1

    def test_zhang_he_seventh_slot_is_top_left(self):
        self.player()
        self.word(0x114CA, 0x0100)
        self.data[0x11534] = 7
        self.data[0x114D0] = 6
        records = ((0x022C, 73, 92, 7, 0x5629CA), (0x0230, 101, 92, 6, 0x56283E),
                   (0x022A, 101, 114, 7, 0x562982), (0x021E, 101, 136, 7, 0x562FB2),
                   (0x0223, 45, 136, 7, 0x5632A6), (0x021F, 45, 114, 8, 0x562FD6),
                   (0x0233, 40, 91, 6, 0x563D0E))
        for i, (item, x, y, pal, shape) in enumerate(records):
            self.number(0x114D4+4*i, (item << 16) | 256)
            self.draw(0x1153C+10*i, x, y, 32, 18 if i == 6 else 16, pal, shape)
        self.draw(0x115DA, 186, 8, 32, 16, 6, 0x5628AA)
        self.draw(0x115E4, 188, 0, 16, 8, 5, 0x564EE6)
        p = read_ram(self.data)["players"][1]
        self.assertEqual((p["hud_item_id"], p["selected_slot"]), ("0x0233", 7))
        self.assertEqual(p["panel_slots"][6]["direction"], 7)

    def test_six_slot_xu_huang_belongs_to_blood_zhao_yun(self):
        self.player(2)
        offset = 0x12E
        self.word(0x114CA+offset, 0x0100)
        self.data[0x11534+offset], self.data[0x114D0+offset] = 6, 5
        slots = ((0x022B, 151, 103, 5, 0x5629A6), (0x0226, 179, 103, 6, 0x563312),
                 (0x025C, 179, 125, 4, 0x562A5A), (0x0215, 123, 125, 8, 0x562E6E),
                 (0x0214, 123, 103, 7, 0x562E4A), (0x0231, 146, 146, 6, 0x563CBE))
        for i, (item, x, y, pal, shape) in enumerate(slots):
            self.number(0x114D4+offset+4*i, (item << 16) | 256)
            self.draw(0x1153C+offset+10*i, x, y, 32, 18 if i == 5 else 16, pal, shape, 175)
        s = read_ram(self.data)
        self.assertEqual(s["players"][2]["panel_slots"][-1],
                         dict(id="0x0231", slot=6, count=1, direction=2, selected=True))
        self.assertFalse(item_ready(s, 2, "0x0231"))
        # This position was up-left in another, eight-slot menu. Reject an unrelated icon.
        self.number(0x114D4+offset+5*4, 0x02340100)
        self.assertFalse(read_ram(self.data)["players"][2]["panel_slots"])

    def test_niu_jin_in_eighth_slot_with_exhausted_zhang_he(self):
        self.player()
        self.word(0x114CA, 0x0100)
        self.data[0x11534], self.data[0x114D0] = 8, 7
        slots = ((0x022C, 245, 99, 7, 0x5629CA), (0x0230, 273, 99, 6, 0x56283E),
                 (0x022A, 273, 121, 7, 0x562982), (0x021F, 273, 143, 8, 0x562FD6),
                 (0x0233, 245, 143, 7, 0x56376E), (0x022D, 217, 143, 7, 0x5629EE),
                 (0x0228, 217, 121, 6, 0x56335A), (0x0234, 212, 98, 6, 0x563D36))
        for i, (item, x, y, pal, shape) in enumerate(slots):
            self.number(0x114D4+4*i, (item << 16) | (0 if i == 4 else 256))
            self.draw(0x1153C+10*i, x, y, 32, 18 if i == 7 else 16, pal, shape, 175)
        s = read_ram(self.data)
        p = s["players"][1]
        self.assertEqual(len(p["item_candidates"]), 7)
        self.assertEqual(p["spent_seals"], [dict(id="0x0233", slot=5, count=0)])
        self.assertEqual(p["panel_slots"][4], dict(id="0x0233", slot=5, count=0, direction=2, selected=False))
        self.assertEqual(p["panel_slots"][7], dict(id="0x0234", slot=8, count=1, direction=7, selected=True))
        self.assertFalse(item_ready(s, 1, "0x0233"))
        for raw in (0x02330100, 0x02330001, 0x023A0000, 0x02340000, 0x00000000):
            self.number(0x114E4, raw)
            self.assertFalse(read_ram(self.data)["players"][1]["panel_slots"])

    def test_selected_zero_use_cao_ren_is_only_a_menu_entry(self):
        self.player(2)
        offset = 0x12E
        self.word(0x114CA+offset, 0x0100)
        self.data[0x11534+offset] = 6
        slots = ((0x023A, 293, 121, 7, 0x5647AE), (0x0218, 326, 122, 6, 0x562EDA),
                 (0x0226, 326, 144, 6, 0x563312), (0x025C, 270, 144, 4, 0x562A5A),
                 (0x0215, 270, 122, 8, 0x562E6E), (0x0214, 298, 166, 7, 0x562E4A))
        for i, (item, x, y, pal, shape) in enumerate(slots):
            self.number(0x114D4+offset+4*i, (item << 16) | (256 if i else 0))
            self.draw(0x1153C+offset+10*i, x, y, 32, 16 if i else 18, pal, shape, 175)
        s = read_ram(self.data)
        p = s["players"][2]
        self.assertEqual(p["panel_slots"][0], dict(id="0x023A", slot=1, count=0, direction=8, selected=True))
        self.assertIsNone(p["selected_slot"])
        self.assertFalse(item_ready(s, 2, "0x023A"))

    def test_menu_direction_requires_complete_layout(self):
        self.player()
        self.word(0x114CA, 0x0100)
        self.data[0x11534] = 5
        self.data[0x114D0] = 4
        slots = ((0x022C, 163, 82, 7, 0x5629CA), (0x0230, 191, 82, 6, 0x56283E),
                 (0x022A, 191, 104, 7, 0x562982), (0x021E, 135, 104, 7, 0x562FB2),
                 (0x0223, 130, 81, 7, 0x564826))
        for i, (item, x, y, pal, shape) in enumerate(slots):
            self.number(0x114D4+4*i, (item << 16) | 256)
            self.draw(0x1153C+10*i, x, y, 32, 18 if i == 4 else 16, pal, shape, 175)
        p = read_ram(self.data)["players"][1]
        self.assertEqual(p["open_panel"], "items")
        self.assertEqual([i["direction"] for i in p["panel_slots"]], [8, 9, 6, 4, 7])
        self.assertEqual([i["id"] for i in p["panel_slots"] if i["selected"]], ["0x0223"])
        self.word(0x11564, 139)
        self.word(50, 139)
        self.assertEqual(read_ram(self.data)["players"][1]["panel_slots"], [])

    def test_sixth_menu_item_at_bottom(self):
        self.player()
        self.word(0x114CA, 0x0100)
        self.data[0x11534] = 6
        self.data[0x114D0] = 1
        slots = ((0x022C, 120, 68, 7, 0x5629CA), (0x0230, 143, 67, 6, 0x563C96),
                 (0x022A, 148, 90, 7, 0x562982), (0x021E, 92, 90, 7, 0x562FB2),
                 (0x0223, 92, 68, 7, 0x5632A6), (0x022D, 120, 112, 7, 0x5629EE))
        for i, (item, x, y, pal, shape) in enumerate(slots):
            self.number(0x114D4+4*i, (item << 16) | 256)
            self.draw(0x1153C+10*i, x, y, 32, 18 if i == 1 else 16, pal, shape, 175)
        entries = read_ram(self.data)["players"][1]["panel_slots"]
        self.assertEqual([p["direction"] for p in entries], [8, 9, 6, 4, 7, 2])
        self.assertTrue(entries[1]["selected"])
        self.assertEqual(entries[-1]["id"], "0x022D")

    def test_item_digits_and_armor_are_not_gauge_or_ordinary_items(self):
        self.player(2)
        self.data[0x11662] = 1
        self.data[0x11664] = 1
        self.number(0x11602, 0x022A0700)
        self.number(0x11642, 0x026A0100)
        self.draw(0x11708, 426, 8, 32, 16, 7, 0x562982)
        self.draw(0x11712, 428, 0, 16, 8, 5, 0x564F2E)
        self.draw(0x15CC2, 408, 9, 16, 8, 5, 0x564F2E)
        self.draw(0x1166A, 185, 128, 32, 18, 7, 0x5645CE)
        p = read_ram(self.data)["players"][2]
        self.assertEqual(p["hud_item_count"], 7)
        self.assertEqual(p["selected_slot"], 1)
        self.assertEqual(p["item_candidates"], [{"slot": 1, "id": "0x022A", "count": 7}])
        self.assertEqual(p["equipment_candidates"], [{"slot": 1, "id": "0x026A", "count": 1}])
        self.assertIsNone(p["gauge_full"])
        self.assertIsNone(p["open_panel"])
        self.word(0x115F8, 0x0102)
        s = read_ram(self.data)
        self.assertEqual(s["players"][2]["open_panel"], "armor")
        self.assertTrue(s["pause_combat"])
        self.word(0x115F8, 0x0100)
        self.data[0x11664] = 0
        p = read_ram(self.data)["players"][2]
        self.assertFalse(p["equipment_candidates"])
        self.assertEqual(p["open_panel"], "items")

    def test_robe_colors_distinguish_armor_not_spare_weapons(self):
        self.draw(0x17560, 125, 81, 48, 19, 7, 0x5E02DF, 99)
        self.draw(0x1756A, 165, 81, 48, 19, 5, 0x5E02DF, 99)
        self.draw(0x17574, 205, 81, 48, 15, 7, 0x5E02DF, 99)
        self.draw(0x1757E, 245, 81, 48, 19, 4, 0x5E02DF, 99)
        actual = read_ram(self.data)["drops"]
        self.assertEqual([(x["item_id"], x["kind"]) for x in actual],
                         [("0x0275", "equipment"), ("0x027B", "equipment")])

    def test_samoke_needs_the_cave_boss_not_an_earlier_bull(self):
        self.player()
        self.word(0x13AD0, 0x0106)
        self.word(0x13DC8, 6)
        self.boss(798 - 704)
        self.word(0x1124C, 0x0303)
        self.word(0x1124E, 798)
        self.draw(0x16E1C, 294, 100, 192, 58, 12, 0x43CB30, 172)
        self.data[0x17121] = 0x44
        self.assertEqual(read_ram(self.data)["boss"],
                         dict(name="沙摩柯", hp_pixels=798, hp_width=1056, slot=1))
        for extra in (7, 8):
            self.word(0x13DC8, extra)
            self.assertEqual(read_ram(self.data)["boss"]["name"], "沙摩柯")
        self.word(0x13DC8, 5)
        self.assertIsNone(read_ram(self.data)["boss"])
        self.word(0x13DC8, 6)
        for offset in (0x17121, 0x16E21, 0x11250, 0x11084, 0x17100):
            self.data[offset] ^= 1
            self.assertIsNone(read_ram(self.data)["boss"], offset)
            self.data[offset] ^= 1

    def test_cave_masks_scroll_and_count_edges_not_lit_frames(self):
        self.player()
        self.word(0x13AD0, 0x0106)
        self.word(0x13DC8, 4)
        self.word(0xF5CC, 78)
        self.draw(0x17C58, -13, 35, 64, 56, 21, 0x799E4A)
        self.draw(0x17C62, 106, 35, 64, 56, 21, 0x799F2E)
        on = read_ram(self.data)
        self.assertEqual(on["fire_cave"]["mask_x"], [19, 138])
        self.assertEqual(on["fire_cave"]["flash"], "right")
        off = {"fire_cave": dict(on["fire_cave"], flash=None)}
        left = {"fire_cave": dict(on["fire_cave"], flash="left")}
        self.assertEqual(cave_flashes(enumerate([off, on, on, off, on, off, on])),
                         ("right", "right", "right"))
        self.assertEqual(cave_flashes(enumerate([off, on, off, left, off, on])),
                         ("right", "left", "right"))
        self.assertIsNone(cave_flashes(enumerate([off, on, on, on])))
        self.assertIsNone(cave_flashes(enumerate([on, off, left, off, on])))
        self.assertIsNone(cave_flashes([(1, off), (2, on), (4, off), (5, on), (6, off), (7, on)]))
        self.word(0x13DC8, 5)
        self.assertIsNone(read_ram(self.data)["fire_cave"])

    def test_mask_chamber_requires_both_faces_and_own_iron_box(self):
        self.player()
        self.word(0x13AD0, 0x0606)
        self.word(0x13DC8, 5)
        self.word(0xF5CC, 414)
        self.word(0xF5D2, 27)
        self.draw(0x17C58, 49, 21, 64, 56, 19, 0x799E4A)
        self.draw(0x17C62, 149, -17, 64, 29, 8, 0x77A066)
        self.assertIsNone(read_ram(self.data)["fire_cave"])
        self.draw(0x17C6C, 249, 21, 64, 56, 19, 0x799E4A)
        state = read_ram(self.data)
        self.assertEqual(state["fire_cave"], dict(area="chamber", mask_x=[81, 281],
                                                 flash=None, iron_box=[181, -17]))
        self.assertIsNone(cave_flashes([(5, state)]))
        self.word(0x13DC8, 4)
        self.assertIsNone(read_ram(self.data)["fire_cave"]["iron_box"])

    def test_wood_ox_stays_distinct_from_horse_and_mismatched_slot(self):
        self.player()
        self.word(0x114CA, 0x0100)
        self.data[0x11534] = 1
        self.number(0x114D4, 0x02210100)
        self.draw(0x1153C, 122, 37, 32, 18, 8, 0x564556)
        self.draw(0x115DA, 186, 8, 32, 16, 8, 0x56301E)
        self.draw(0x115E4, 186, 0, 16, 8, 5, 0x564EE6)
        self.draw(0x17592, 155, 118, 48, 16, 8, 0x5E056F, 133)
        self.draw(0x175CE, 214, 152, 32, 22, 8, 0x5E053F, 200)
        state = read_ram(self.data)
        p = state["players"][1]
        self.assertEqual(p["panel_slots"][0]["id"], "0x0221")
        self.assertEqual(p["hud_item_id"], "0x0221")
        self.assertEqual([(d["item_id"], d["kind"]) for d in state["drops"]],
                         [("0x0221", "inventory"), ("0x0220", "inventory")])
        self.number(0x114D4, 0x02200100)
        self.assertFalse(read_ram(self.data)["players"][1]["panel_slots"])
        self.assertFalse(item_ready(read_ram(self.data), 1, "0x0221"))

    def test_matching_armor_herb_and_horse_drops(self):
        self.draw(0x175E2, 134, 195, 48, 14, 7, 0x5E00A9, 229)
        self.draw(0x175F6, 46, 153, 32, 30, 7, 0x5E04C5, 195)
        self.draw(0x17592, 214, 152, 32, 22, 8, 0x5E053F, 200)
        self.draw(0x175CE, 214, 152, 32, 22, 8, 0x660000, 200)
        self.link(0x17592, 241, flags=0)  # stale reference
        drops = read_ram(self.data)["drops"]
        self.assertEqual([(d["item_id"],d["kind"]) for d in drops],
                         [("0x026A", "equipment"), ("0x021E", "inventory"),
                          ("0x0220", "inventory")])

    def test_dialogue_is_distinct_from_route_vote(self):
        self.player()
        self.word(0x13AD0, 0x0102)
        self.assertFalse(read_ram(self.data)["pause_combat"])
        self.draw(0x17C58, 28, 74, 352, 93, 6, 0x68902C, 30071)
        self.draw(0x17C62, 112, 106, 32, 13, 4, 0x68984E, 30072)
        s = read_ram(self.data)
        self.assertEqual(s["prompt"], "dialogue")
        self.assertIsNone(s["choice_marks"])
        self.assertTrue(s["pause_combat"])
        self.draw(0x17C6C, 112, 122, 32, 13, 4, 0x68988C, 30072)
        s = read_ram(self.data)
        self.assertEqual(s["prompt"], "river_route")
        self.assertEqual(s["choice_marks"], {"A": 0, "B": 0})
        self.draw(0x17C80, 48, 105, 16, 15, 4, 0x6898E8, 30072)
        self.draw(0x17C8A, 64, 105, 16, 15, 4, 0x6898E8, 30072)
        self.assertEqual(read_ram(self.data)["choice_marks"], {"A": 2, "B": 0})
        self.draw(0x17C94, 80, 105, 16, 15, 4, 0x6898E8, 30072)
        self.assertEqual(read_ram(self.data)["choice_marks"], {"A": 3, "B": 0})

    def test_both_surrender_votes_visible(self):
        self.boss(1)
        self.draw(0x17C80, 28, 74, 352, 93, 6, 0x68902C, 30071)
        self.draw(0x17C8A, 112, 105, 32, 14, 4, 0x68982E, 30072)
        self.draw(0x17C94, 112, 121, 32, 14, 4, 0x68986C, 30072)
        self.draw(0x17CA8, 48, 121, 16, 15, 4, 0x6898E8, 30072)
        self.assertEqual(read_ram(self.data)["choice_marks"], {"A": 0, "B": 1})
        self.draw(0x17CB2, 64, 121, 16, 15, 4, 0x6898E8, 30072)
        s = read_ram(self.data)
        self.assertEqual(s["prompt"], "surrender")
        self.assertEqual(s["choice_marks"], {"A": 0, "B": 2})
        self.assertTrue(s["pause_combat"])

        self.draw(0x17CBC, 80, 105, 16, 15, 4, 0x6898E8, 30072)
        self.assertEqual(read_ram(self.data)["choice_marks"], {"A": 1, "B": 2})
        self.draw(0x17CC6, 96, 105, 16, 15, 4, 0x6898E8, 30072)
        self.assertEqual(read_ram(self.data)["choice_marks"], {"A": 2, "B": 2})
        self.draw(0x17CD0, 112, 105, 16, 15, 4, 0x6898E8, 30072)
        self.assertEqual(read_ram(self.data)["choice_marks"], {"A": 2, "B": 2})

    def test_hits_require_complete_matching_labels(self):
        self.assertEqual(read_ram(self.data)["hit_labels"], [])
        self.draw(0x175D8, 176, 66, 16, 11, 8, 0x567D9F, 365)
        self.assertFalse(read_ram(self.data)["hit_labels"])
        self.draw(0x175E2, 188, 68, 32, 9, 8, 0x567E08, 365)
        self.draw(0x17628, 163, 74, 16, 11, 8, 0x567D90, 324)
        self.draw(0x175F6, 175, 76, 32, 9, 8, 0x567E08, 324)
        labels = read_hit_labels(self.data)
        self.assertEqual(labels, read_ram(self.data)["hit_labels"])
        self.assertEqual(labels, [{"xy": [176, 66], "value": 3}, {"xy": [163, 74], "value": 2}])
        with self.assertRaises(ValueError):
            read_hit_labels(self.data[:-1])

    def test_hit_lanes_need_unambiguous_player_and_equal_depths(self):
        self.player(1)
        self.player(2)
        self.draw(0x175D8, 176, 66, 16, 11, 8, 0x567D9F, 365)
        self.draw(0x175E2, 188, 68, 32, 9, 8, 0x567E08, 365)
        self.assertEqual(read_ram(self.data)["hit_lanes"], [{"world_y": 180, "seat_candidate": 1}])
        self.word(0xF964, 180)
        self.assertEqual(read_ram(self.data)["hit_lanes"], [{"world_y": 180, "seat_candidate": None}])
        self.word(0xF984, 364)
        self.assertEqual(read_ram(self.data)["hit_lanes"], [{"world_y": None, "seat_candidate": None}])
        self.assertEqual(len(read_ram(self.data)["hit_labels"]), 1)

    def test_double_hit_labels_use_right_to_left_draw_order(self):
        self.player(1)
        for i, value in enumerate((10, 11, 20, 23)):
            x = 60 + i*90
            pos = 0x17560 + i*30
            depth = 362 + value
            self.draw(pos, x+12, 64, 16, 11, 8, 0x567D72 + 15*(value % 10), depth)
            self.draw(pos+10, x, 64, 16, 11, 8, 0x567D72 + 15*(value // 10), depth)
            self.draw(pos+20, x+24, 66, 32, 9, 8, 0x567E08, depth)
        state = read_ram(self.data)
        self.assertEqual(state["hit_labels"], read_hit_labels(self.data))
        self.assertEqual([h["value"] for h in state["hit_labels"]], [10, 11, 20, 23])
        self.assertEqual(state["hit_labels"][-1]["xy"], [330, 64])
        self.assertEqual(state["hit_lanes"], [{"world_y": 180, "seat_candidate": 1}] * 4)
        self.word(0xF974, 371)
        self.assertIsNone(read_ram(self.data)["hit_lanes"][0]["world_y"])

    def test_three_digit_hit_labels_and_depth(self):
        self.player(1)
        for i, value in enumerate((100, 107, 113)):
            x, pos, depth = 60 + 110*i, 0x17560 + i*40, 362 + value
            for j, digit in enumerate(reversed(str(value))):
                self.draw(pos+j*10, x+24-12*j, 64, 16, 11, 8, 0x567D72 + 15*int(digit), depth)
            self.draw(pos+30, x+36, 66, 32, 9, 8, 0x567E08, depth)
        s = read_ram(self.data)
        self.assertEqual(s["hit_labels"], [{"xy": [60+110*i, 64], "value": v}
                                           for i, v in enumerate((100, 107, 113))])
        self.assertEqual(s["hit_lanes"], [{"world_y": 180, "seat_candidate": 1}] * 3)
        self.word(0xF974, 461)
        self.assertIsNone(read_ram(self.data)["hit_lanes"][0]["world_y"])

    def test_reject_partial_or_leading_zero_in_triple(self):
        for i, (left, mid, high) in enumerate(((60, 72, 0), (61, 72, 1), (60, 71, 1))):
            pos = 0x17560 + i*40
            self.draw(pos, 84, 64, 16, 11, 8, 0x567D9F)
            self.draw(pos+10, mid, 64, 16, 11, 8, 0x567D72)
            self.draw(pos+20, left, 64, 16, 11, 8, 0x567D72 + 15*high)
            self.draw(pos+30, 96, 66, 32, 9, 8, 0x567E08)
        self.assertFalse(read_hit_labels(self.data))

    def test_incomplete_pair_not_counted_as_a_single_digit(self):
        for i, (x, tens) in enumerate(((60, 0), (61, 2), (60, 10), (60, 1))):
            pos = 0x17560 + i*30
            self.draw(pos, 72 if i != 3 else 73, 64, 16, 11, 8, 0x567D9F, 380)
            self.draw(pos+10, x, 64, 16, 11, 8, 0x567D72 + 15*tens, 380)
            self.draw(pos+20, 84, 66, 32, 9, 8, 0x567E08, 380)
        self.assertFalse(read_hit_labels(self.data))

    def test_no_stray_zero_or_shifted_hit(self):
        for i, (x, shape) in enumerate(((80, 0x567D72), (90, 0x567D9F),
                                        (80, 0x567DA0), (80, 0x567D81))):
            self.draw(0x17560 + 20*i, x, 50, 16, 11, 8, shape, 331)
            self.draw(0x1756A + 20*i, 92, 52, 32, 9, 8, 0x567E08, 331)
        self.assertFalse(read_ram(self.data)["hit_labels"])

    def test_blood_zhao_yun_down_pose_needs_a_valid_ground_line(self):
        self.draw(0x157B2, 156, 143, 144, 30, 1, 0x09CE38, 184)
        self.data[0x141DA:0x141DD] = bytes([2, 1, 11])
        self.data[0x141E0] = 80
        self.number(0x1441C, 0x9042A4)
        self.assertEqual(read_ram(self.data)["players"][2]["pose_hint"], "down")
        self.word(0xF5D2, 12)
        self.assertIsNone(read_ram(self.data)["players"][2]["pose_hint"])

    def test_dam_stage_and_flash_require_a_matched_gate(self):
        self.player()
        self.word(0x13AD0, 0x0202)
        self.word(0xF5CC, 1065)
        self.word(0xF5D2, 28)
        self.draw(0x17C58, 218, -11, 240, 192, 20, 0x747F41, 134)
        s = read_ram(self.data)
        self.assertEqual(s["dam"]["stage"], 3)
        self.assertFalse(s["pause_combat"])
        for pos in (0xBE18, 0xBE1C, 0xBEA4):
            self.word(pos, 0x7FFF)
        s = read_ram(self.data)
        self.assertEqual(s["dam"]["flash_level"], 31)
        self.assertTrue(s["pause_combat"])
        self.word(0xBE18, 0x7F80)
        self.assertIsNone(read_ram(self.data)["dam"]["flash_level"])
        self.word(0xF5CC, 980)
        self.assertIsNone(read_ram(self.data)["dam"])

    def test_changes_do_not_compare_respawn_or_new_room(self):
        self.player()
        self.boss(307)
        old = read_ram(self.data)
        self.data[0x14014] = 0
        self.boss(292)
        hurt = read_ram(self.data)
        self.assertEqual(compare_frames(old, hurt), {"scene_changed": False, "hp_delta": {1: -3},
                                                     "boss_hp_delta": -15})
        self.data[0x13DD9] = 1
        respawn = read_ram(self.data)
        self.assertFalse(compare_frames(hurt, respawn)["hp_delta"])
        self.word(0x13AD0, 0x0202)
        river = read_ram(self.data)
        self.assertEqual(compare_frames(respawn, river), {"scene_changed": True, "hp_delta": {},
                                                         "boss_hp_delta": None})
        blank = read_ram(bytes(0x20000))
        self.assertIsNone(compare_frames(river, blank)["scene_changed"])

    def test_low_chapter_byte_and_hidden_sprite(self):
        self.word(0x13AD0, 0x0402)
        self.draw(0x157B2, -808, 100, 144, 70, 1, 0x8BED0, 178)
        self.number(0x141E4, 29100)
        s = read_ram(self.data)
        self.assertEqual((s["chapter"], s["phase_byte"]), (2, 4))
        p = s["players"][2]
        self.assertFalse(p["position_valid"])
        self.assertEqual(p["score"], 29100)
        self.assertIsNone(p["center_x"])
        self.assertIsNone(p["lane_y"])

    def test_overlay_suspends_control_coordinates(self):
        self.draw(0x1574E, 280, 97, 64, 70, 0, 0x128478, 30428)
        self.draw(0x16E1C, 200, 92, 160, 80, 12, 0x2938C0, 30420)
        self.boss()
        s = read_ram(self.data)
        self.assertTrue(s["position_suspended"])
        self.assertFalse(s["players"][1]["position_valid"])
        self.assertIsNone(s["players"][1]["lane_y"])
        self.assertEqual(s["enemies"], [])
        self.assertIsNone(s["boss"]["slot"])
        self.assertIsNone(read_visual_cues(s, bytes(448*224*4)))

    def test_fire_sites_require_geometry_and_location(self):
        self.word(0xF5CC, 0)
        self.word(0xF5D2, 26)
        self.draw(0x17C58, 88, 157, 32, 22, 21, 0x73DFFA, 200)
        self.draw(0x17C62, 197, 105, 208, 80, 19, 0x740C3A, 200)
        self.draw(0x17C6C, 97, 65, 208, 80, 19, 0x74104E, 160)
        self.draw(0x17C76, 97, 145, 208, 80, 19, 0x740826, 240)
        s = read_ram(self.data)
        self.assertEqual([(v["point"], v["burning"]) for v in s["fire_sites"]],
                         [("left", False), ("right", True), ("upper", True), ("lower", True)])
        self.assertEqual(s["fire_sites"][0]["center_x"],104)
        self.assertEqual(s["fire_sites"][2]["lane_y"],134)
        self.word(0xF5CC, 50)
        self.assertEqual(read_ram(self.data)["fire_sites"], [])

    def test_four_fire_sites_in_alternating_slots(self):
        self.word(0xF5CC, 0)
        self.word(0xF5D2, 26)
        self.draw(0x17C6C, -3, 105, 208, 80, 19, 0x740C3A, 200)
        self.draw(0x17C80, 288, 157, 32, 22, 21, 0x73DFFA, 200)
        self.draw(0x17C94, 188, 117, 32, 22, 21, 0x73DFFA, 160)
        self.draw(0x17CA8, 188, 197, 32, 22, 21, 0x73DFFA, 240)
        sites = read_ram(self.data)["fire_sites"]
        self.assertEqual([(v["point"], v["burning"], v["lane_y"]) for v in sites],
                         [("left", True, 174), ("right", False, 174),
                          ("upper", False, 134), ("lower", False, 214)])
        self.word(0xF5CC, 50)
        self.assertEqual(read_ram(self.data)["fire_sites"], [])

    def test_xinye_armory_and_sixth_street_enemy(self):
        self.word(0xF5CC, 30)
        self.word(0xF5D2, 33)
        self.word(0x13AD0, 0x0602)
        self.draw(0x17C6C, 345, 139, 48, 25, 8, 0x779F93, 193)
        self.draw(0x17C76, 364, 178, 48, 25, 8, 0x779F93, 232)
        self.assertEqual([(b["world_x"], b["world_y"]) for b in read_ram(self.data)["chests"]],
                         [(399, 193), (418, 232)])
        self.word(0x13AD0, 0x0502)
        self.draw(0x16E1C + 500, 184, 132, 96, 79, 17, 4821954, 241)
        s = read_ram(self.data)
        self.assertFalse(s["chests"])
        self.assertEqual([(e["slot"], e["center_x"], e["lane_y"]) for e in s["enemies"]],
                         [(6, 232, 208)])

    def test_sixth_soldier_on_the_upper_deck_requires_a_live_drawing(self):
        self.player()
        self.word(0x13AD0, 0x0C04)
        self.word(0x13DC8, 2)
        self.word(0xF5D2, 16)
        self.draw(0x16E1C + 500, -23, 73, 96, 66, 17, 0x4D1D2F, 155)
        self.draw(0x16E1C + 600, 306, 135, 80, 58, 18, 0x4D1D2F, 203)
        e, = read_ram(self.data)["enemies"]
        self.assertEqual((e["slot"], e["center_x"], e["lane_y"]), (6, 25, 139))
        self.word(0x13DC8, 3)
        self.assertFalse(read_ram(self.data)["enemies"])
        self.word(0x13DC8, 2)
        self.data[0x13DDA + 0x406] = 88
        self.assertFalse(read_ram(self.data)["enemies"])
        self.data[0x13DDA + 0x406] = 0
        self.draw(0x16E1C, 188, 95, 80, 58, 12, 0x4D1D2F, 163)
        self.assertEqual([e["slot"] for e in read_ram(self.data)["enemies"]], [1])

    def test_lower_deck_does_not_join_the_upper_pursuit(self):
        self.player()
        self.word(0x13AD0, 0x0C04)
        self.word(0x13DC8, 2)
        self.draw(0x16E1C + 500, 204, 111, 96, 66, 17, 0x4D1D2F, 205)
        self.assertFalse(read_ram(self.data)["enemies"])

    def test_mountain_last_soldier_in_sixth_slot(self):
        self.word(0xF5CC, 640)
        self.word(0xF5D2, 31)
        self.word(0x13AD0, 0x0006)
        self.draw(0x16E1C + 500, 223, 107, 96, 56, 17, 0x4D1D2F, 191)
        e, = read_ram(self.data)["enemies"]
        self.assertEqual((e["slot"], e["center_x"], e["lane_y"]), (6, 271, 160))

    def test_second_chapter_room_objects(self):
        self.word(0xF5CC, 9)
        self.word(0xF5D2, 4)
        self.word(0x13AD0, 0x0802)
        self.draw(0x17C58, 98, 94, 64, 47, 19, 0x7A4171, 152)
        self.draw(0x17C6C, 73, 175, 48, 25, 8, 0x779F93, 196)
        self.draw(0x17C76, 78, 219, 48, 25, 8, 0x779F93, 240)
        self.draw(0x17C80, 361, 176, 48, 22, 8, 0x77A1AA, 194)
        s = read_ram(self.data)
        self.assertFalse(s["fire_sites"])
        self.assertEqual([c["style"] for c in s["chests"]], ["wood", "wood", "silver"])
        self.assertFalse(s["chests"][1]["position_valid"])
        self.assertEqual(s["chests"][2]["world_x"], 394)
        self.assertEqual(s["chests"][2]["lane_y"], 190)
        self.draw(0x17C8A, 214, 173, 64, 32, 8, 0x779E43, 200)
        self.assertEqual(read_ram(self.data)["chests"][3]["style"], "large")
        self.word(0x13AD0, 0x0402)
        self.assertFalse(read_ram(self.data)["chests"])

    def test_inventory_or_food_not_inferred_by_color_alone(self):
        self.draw(0x175C4, 280, 185, 32, 16, 6, 0x56283E, 217)
        self.draw(0x175EC, 314, 182, 16, 9, 6, 0x587498, 205)
        self.draw(0x1761E, 236, 188, 32, 9, 7, 0x5E002D, 209)
        self.draw(0x17664, 116, 168, 16, 9, 6, 0x555555, 191)
        drops = read_ram(self.data)["drops"]
        self.assertEqual([item["item_id"] for item in drops], ["0x0230", None, "0x022A"])
        self.assertEqual(drops[1]["kind"], "rice_ball")
        self.assertEqual(drops[1]["observed_heal_pixels"], 16)

    def test_challenge_seal_drops_require_matching_palette_and_size(self):
        seals = ((0x56281A, "0x022F"), (0x5628F2, "0x0235"),
                 (0x562916, "0x0236"), (0x56295E, "0x0238"))
        for i, (shape, code) in enumerate(seals):
            self.draw(0x17560+i*10, 108+i*32, 136, 32, 16, 6, shape, 168)
        self.draw(0x17588, 270, 136, 32, 16, 5, 0x56295E, 168)
        self.draw(0x17592, 334, 136, 16, 16, 6, 0x56295E, 168)
        self.assertEqual([d["item_id"] for d in read_ram(self.data)["drops"]],
                         [code for _, code in seals])

    def test_drops_and_shadows(self):
        self.draw(0x17560,145,147,32,21,7,0x5E1B02,183)
        self.draw(0x1756A,138,134,16,11,5,0x5E0043,159)
        self.draw(0x17574,230,160,16,10,7,0x5E006A,189)
        self.draw(0x1757E,396,152,48,16,7,0x5879D1,179)
        self.draw(0x17588,340,145,48,16,7,0x123456,175)
        self.draw(0x1725E,396,155,48,8,8,0x587E29,1)
        drops = read_ram(self.data)["drops"]
        self.assertEqual([i["item_id"] for i in drops],["0x021B","0x022B","0x022D",None])
        self.assertEqual((drops[0]["center_x"],drops[0]["lane_y"]),(161,167))
        self.assertEqual(drops[-1]["shadow_index"],5)

    def test_river_loot_types_and_food_or_score_no_inventory(self):
        fixtures = (
            (0x5E00D7, 48, 15, 7, "equipment", "0x026B"),
            (0x5E0108, 48, 14, 7, "equipment", "0x026C"),
            (0x5E019B, 48, 15, 7, "equipment", "0x026F"),
            (0x5879A6, 48, 13, 7, "score", None),
            (0x5879A6, 48, 13, 31, "score", None),
            (0x587562, 48, 33, 6, "food", None),
            (0x587691, 48, 29, 31, "food", None),
            (0x587525, 48, 19, 6, "food", None),
            (0x5E031C, 32, 11, 7, "inventory", "0x023A"),
            (0x5E037D, 32, 14, 7, "inventory", "0x0223"),
            (0x5E039D, 32, 14, 6, "inventory", "0x0224"),
            (0x5E0052, 32, 10, 7, "inventory", "0x022C"),
            (0x5874E2, 48, 21, 6, "meat_skewer", None),
            (0x587A49, 64, 16, 7, "score", None),
            (0x587A8D, 48, 8, 5, "score", None),
        )
        for i, (shape, width, height, pal, _, _) in enumerate(fixtures):
            self.draw(0x17560 + i*10, 100, 120, width, height, pal, shape, 150)
        drops = read_ram(self.data)["drops"]
        self.assertEqual([(v["kind"], v["item_id"]) for v in drops],
                         [row[-2:] for row in fixtures])
        self.assertEqual([v["observed_score"] for v in drops[3:5]], [5000, 5000])
        self.assertEqual([v["observed_heal_pixels"] for v in drops[5:8]], [38, 38, 38])
        self.assertEqual(drops[-3]["observed_heal_pixels"], 20)
        self.assertEqual([v["observed_score"] for v in drops[-2:]], [30000, 60000])

    def test_scoreboard_keeps_players_but_pauses_combat(self):
        self.player()
        self.draw(0x18000, 0, 0, 112, 84, 29, 0x68C403)
        self.assertIsNone(read_ram(self.data)["transition"])
        self.draw(0x1800A, 224, 0, 112, 84, 29, 0x68C403)
        s = read_ram(self.data)
        self.assertEqual(s["transition"], "scoreboard")
        self.assertTrue(s["pause_combat"])
        self.assertEqual(s["players"][1]["score"], 65600)

    def race_background(self, y=-19):
        self.word(0x13AD0, 4)
        self.draw(0x18000, 60, y, 256, 98, 21, 0x6F84A5)
        self.draw(0x1800A, -196, y, 256, 98, 21, 0x6F8AC9)

    def test_race_requires_separate_timer_and_score_confirmation(self):
        self.race_background()
        self.draw(0x18014, 168, 9, 16, 8, 5, 0x564F16)
        self.draw(0x1801E, 408, 9, 16, 8, 5, 0x564F0A)
        for t in (0x1FE6E, 0x1FF0A, 0x1FF4A, 0x1FF8E):
            self.word(t, 8)
        for p in (0x1FE70, 0x1FEC0, 0x1FEF0, 0x1FF4C):
            self.number(p, 8250030)
        s = read_ram(self.data)
        self.assertEqual(s["horse_race"], {"stage": "running", "time": 8, "score": 8250030,
                                            "meters": {1: 5, 2: 4}, "bonuses": {}})
        self.assertTrue(s["pause_combat"])
        self.assertEqual((s["chapter"], s["chapter_signal"], s["transition"]), (None, 4, "horse_race"))
        self.word(0x1FF0A, 7)
        self.assertIsNone(read_ram(self.data)["horse_race"]["time"])
        self.word(0x1FF0A, 8)
        self.number(0x1FEC0, 8250031)
        self.assertIsNone(read_ram(self.data)["horse_race"]["score"])
        self.number(0x1FEC0, 8250030)
        self.draw(0x18028, 408, 9, 16, 8, 5, 0x564F0A)
        self.assertEqual(read_ram(self.data)["horse_race"]["stage"], "interlude")

    def test_race_dismount_is_not_a_battle(self):
        self.race_background(-21)
        self.player()
        s = read_ram(self.data)
        self.assertTrue(s["pause_combat"])
        self.assertIsNone(s["camera"])
        self.assertFalse(s["players"][1]["position_valid"])
        self.assertEqual(s["horse_race"]["stage"], "interlude")
        self.word(0x13AD0, 3)
        self.assertIsNone(read_ram(self.data)["horse_race"])
        self.word(0x13AD0, 4)
        self.word(10, 170)
        self.assertIsNone(read_ram(self.data)["horse_race"])

    def test_race_results_match_actual_sprites_not_future_totals(self):
        self.race_background()
        self.draw(0x18014, 0, 0, 112, 84, 29, 0x68C403)
        self.draw(0x1801E, 224, 0, 112, 84, 29, 0x68C403)
        self.number(0x1FD94, 7000000)
        for n, total in enumerate((45000, 200000)):
            self.number(0x1FD84+4*n, total)
            for j, c in enumerate(reversed(str(total))):
                self.draw(0x18100+100*n+10*j, 204+224*n-12*j, 88, 16, 16, 17, 0x568FFF+20*int(c))
        s = read_ram(self.data)
        self.assertEqual(s["transition"], "scoreboard")
        self.assertEqual(s["horse_race"]["stage"], "results")
        self.assertEqual(s["horse_race"]["bonuses"], {1: 45000, 2: 200000})
        self.number(0x1FD84, 7000000)
        self.assertEqual(read_ram(self.data)["horse_race"]["bonuses"], {2: 200000})

    def test_chapter_four_title_intro_and_regular_play(self):
        self.word(0x13AD0, 4)
        self.draw(0x18000, 162, 62, 144, 31, 3, 0x6DADE7)
        self.draw(0x1800A, 130, 105, 192, 26, 3, 0x6DC011)
        self.assertEqual(read_ram(self.data)["transition"], "chapter_intro")
        self.cur = 0
        self.word(18, 0)
        self.draw(0x18000, 0, 0, 448, 224, 5, 0x6D42B4)
        self.assertEqual(read_ram(self.data)["transition"], "chapter_intro")
        self.cur = 0
        self.player()
        s = read_ram(self.data)
        self.assertEqual(s["chapter"], 4)
        self.assertFalse(s["pause_combat"])
        self.assertIsNone(s["horse_race"])

    def test_third_chapter_uses_its_own_chest_positions(self):
        self.word(0x13AD0, 3)
        self.word(0xF5CC, 689)
        self.draw(0x17C58, 23, 170, 48, 25, 8, 0x779F93, 193)
        self.draw(0x17C62, 330, 172, 64, 32, 8, 0x779E43, 196)
        self.draw(0x17C6C, 290, 172, 64, 32, 8, 0x779E43, 196)
        self.assertEqual([(c["world_x"], c["style"]) for c in read_ram(self.data)["chests"]],
                         [(736, "wood"), (1051, "large")])
        self.word(0x13AD0, 0x0802)
        self.assertFalse(read_ram(self.data)["chests"])

    def test_refuge_cart_and_boxes_need_matching_room_and_origin(self):
        self.word(0x13AD0, 0x0603)
        self.word(0xF5CC, 505)
        self.draw(0x17C58, 179, 128, 192, 48, 21, 0x73A38E, 180)
        self.draw(0x17C62, 215, 145, 48, 25, 8, 0x779F93, 186)
        self.draw(0x17C76, 238, 139, 64, 32, 8, 0x779E43, 183)
        s = read_ram(self.data)
        self.assertEqual(s["refuge_cart"]["stage"], "broken")
        self.assertEqual(s["refuge_cart"]["center_x"], 275)
        self.assertEqual([(k["world_x"], k["world_y"]) for k in s["chests"]],
                         [(744, 186), (775, 183)])
        self.word(0xF5CC, 507)
        self.assertIsNone(read_ram(self.data)["refuge_cart"])
        self.word(0xF5CC, 505)
        self.word(0x13AD0, 3)
        self.assertIsNone(read_ram(self.data)["refuge_cart"])
        self.assertFalse(read_ram(self.data)["chests"])

    def test_refuge_side_chests_and_offscreen_cart(self):
        self.word(0x13AD0, 0x0603)
        self.word(0xF5CC, 310)
        self.draw(0x17C58, 376, 128, 176, 55, 21, 0x73953F, 180)
        self.draw(0x17C62, 370, 181, 48, 25, 8, 0x779F93, 220)
        self.draw(0x17C6C, 170, 131, 48, 25, 8, 0x779F93, 170)
        s = read_ram(self.data)
        self.assertEqual(s["refuge_cart"]["stage"], "intact")
        self.assertIsNone(s["refuge_cart"]["center_x"])
        self.assertFalse(s["refuge_cart"]["position_valid"])
        self.assertEqual([k["world_x"] for k in s["chests"]], [704, 504])

    def test_spear_lamp_and_militia_drop_shapes(self):
        self.draw(0x1759C, 343, 161, 96, 52, 4, 0x5E0FF6, 220)
        self.draw(0x175C4, 248, 142, 32, 27, 8, 0x5E0505, 183)
        self.draw(0x1756A, 101, 181, 48, 14, 6, 0x5E1A81, 194)
        self.draw(0x17574, 103, 172, 32, 25, 4, 0x57D3A8, 164)
        self.draw(0x1757E, 343, 161, 96, 52, 7, 0x5E0FF6, 220)
        items = read_ram(self.data)["drops"]
        self.assertEqual([(it["item_id"], it["kind"]) for it in items],
                         [("0x0243", "weapon"), ("0x021F", "inventory"),
                          ("0x0218", "inventory")])
        self.assertEqual(items[0]["center_x"], 391)

    def test_equipped_spear_requires_matching_role_appearance_and_bag(self):
        self.player(2)
        self.data[0x141DA:0x141DD] = bytes((2, 1, 11))
        self.data[0x11662] = 1
        self.number(0x11602, 0x02430100)
        self.number(0xDBA6, 0x38B0C0)
        self.number(0xDBAA, 0xA00040)
        self.number(0xDBAE, 0x00020201)
        def equipped():
            return read_ram(self.data)["players"][2]["weapon_id_hint"]
        self.assertEqual(equipped(), "0x0242")
        self.number(0xDBA6, 0x38B100)
        self.assertIsNone(equipped())
        self.number(0x11602, 0x02420100)
        self.assertEqual(equipped(), "0x0243")
        self.number(0xDBA6, 0x38B700)
        self.assertIsNone(equipped())
        self.number(0xDBA6, 0x38B100)
        self.word(0xDBB0, 0x0200)
        self.assertIsNone(equipped())
        self.word(0xDBB0, 0x0201)
        self.data[0x141DC] = 2
        self.assertIsNone(equipped())

    def test_spear_icon_and_menu_are_independent_of_held_weapon(self):
        self.player(2)
        self.word(0x115F8, 0x0100)
        self.data[0x11662] = 1
        self.number(0x11602, 0x02430100)
        self.draw(0x1166A, 102, 95, 32, 18, 4, 0x563F8E)
        self.draw(0x11708, 426, 8, 32, 16, 4, 0x562AEA)
        self.draw(0x11712, 428, 0, 16, 8, 5, 0x564EE6)
        p = read_ram(self.data)["players"][2]
        self.assertEqual(p["hud_item_id"], "0x0243")
        self.assertEqual(p["panel_slots"][0]["id"], "0x0243")
        self.assertIsNone(p["weapon_id_hint"])

    def test_seven_slots_rearrange_last_three_items(self):
        self.player()
        self.word(0x114CA, 0x0100)
        self.data[0x11534] = 7
        self.data[0x114D0] = 5
        items = ((0x022C, 164, 66, 7, 0x5629CA), (0x0230, 192, 66, 6, 0x56283E),
                 (0x022A, 192, 88, 7, 0x562982), (0x021E, 192, 110, 7, 0x562FB2),
                 (0x0223, 136, 110, 7, 0x5632A6), (0x022D, 131, 87, 7, 0x563E76),
                 (0x021F, 136, 66, 8, 0x562FD6))
        for i, (item, x, y, pal, shape) in enumerate(items):
            self.number(0x114D4+4*i, (item << 16) | 256)
            self.draw(0x1153C+10*i, x, y, 32, 18 if i == 5 else 16, pal, shape)
        slots = read_ram(self.data)["players"][1]["panel_slots"]
        self.assertEqual([it["direction"] for it in slots], [8, 9, 6, 3, 1, 4, 7])
        self.assertTrue(slots[5]["selected"])
        self.assertEqual(slots[6]["id"], "0x021F")

    def test_eight_items_change_spear_direction_then_drop_spare(self):
        self.player(2)
        self.data[0x141DA:0x141DD] = bytes((2, 1, 11))
        self.word(0x115F8, 0x0100)
        self.data[0x11662] = 8
        self.data[0x115FE] = 5
        self.number(0xDBA6, 0x38B100)
        self.number(0xDBAA, 0xA00040)
        self.number(0xDBAE, 0x00020201)
        items = ((0x022A, 402, 60, 7, 0x562982), (0x021B, 430, 60, 7, 0x562F46),
                 (0x022B, 430, 82, 5, 0x5629A6), (0x023A, 430, 104, 7, 0x56323A),
                 (0x022C, 402, 104, 7, 0x5629CA), (0x0242, 369, 103, 7, 0x563F66),
                 (0x0218, 374, 82, 6, 0x562EDA), (0x022D, 374, 60, 7, 0x5629EE))
        for i, (item, x, y, pal, shape) in enumerate(items):
            self.number(0x11602+4*i, (item << 16) | 256)
            self.draw(0x1166A+10*i, x, y, 32, 18 if i == 5 else 16, pal, shape)
        p = read_ram(self.data)["players"][2]
        self.assertEqual([it["direction"] for it in p["panel_slots"]], [8, 9, 6, 3, 2, 1, 4, 7])
        self.assertEqual(p["weapon_id_hint"], "0x0243")
        self.word(0x115F8, 0)
        self.data[0x11662] = 7
        self.data[0x11616:0x1161E] = self.data[0x1161A:0x11622]
        self.draw(0x17592, 253, 116, 96, 52, 7, 0x5E0EBA, 168)
        s = read_ram(self.data)
        p = s["players"][2]
        self.assertEqual(s["drops"][0]["item_id"], "0x0242")
        self.assertEqual(p["weapon_id_hint"], "0x0243")
        self.assertEqual(p["item_candidates"][1]["id"], "0x021B")
        self.assertNotIn("0x0242", [it["id"] for it in p["item_candidates"]])
        self.word(0x115F8, 0x0100)
        self.draw(0x1166A+40, 374, 104, 32, 16, 7, 0x5629CA)
        self.draw(0x1166A+50, 369, 81, 32, 18, 6, 0x5643EE)
        # The seventh icon has the same descriptor as the old eighth one.
        self.data[0x1166A+60:0x1166A+70] = self.data[0x1166A+70:0x1166A+80]
        slots = read_ram(self.data)["players"][2]["panel_slots"]
        self.assertEqual([it["id"] for it in slots if it["selected"]], ["0x0218"])
        self.assertEqual(slots[5]["direction"], 4)

    def test_road_rams_are_visible_even_before_their_center_enters(self):
        self.word(0x13AD0, 0x0103)
        self.draw(0x17C58, 432, 90, 192, 73, 8, 0x780330, 170, flip=1)
        self.draw(0x17C62, -146, 157, 288, 73, 8, 0x781E31, 235, flip=1)
        self.draw(0x17C6C, 130, 144, 224, 62, 8, 0x781AC9, 208, flip=1)
        self.draw(0x17C76, 448, 90, 192, 73, 8, 0x780330, 170, flip=1)
        s = read_ram(self.data)
        self.assertEqual([r["world_y"] for r in s["road_carts"]], [170, 235])
        self.assertEqual([r["lane_y"] for r in s["road_carts"]], [154, 219])
        self.word(0x13AD0, 0x0603)
        self.assertFalse(read_ram(self.data)["road_carts"])

    def test_clipped_ram_has_no_safe_lane_coordinate(self):
        self.word(0x13AD0, 0x0103)
        self.word(0xF5D2, 0)
        self.draw(0x17C76, 372, 170, 288, 76, 8, 0x782357, 235, flip=1)
        edge = read_ram(self.data)["road_carts"][0]
        self.assertFalse(edge["position_valid"])
        self.assertIsNone(edge["lane_y"])

    def test_well_arrow_and_adou_have_separate_depth_rules(self):
        self.word(0x13AD0, 0x0103)
        self.word(0xF5CC, 1538)
        self.draw(0x17588, 360, 122, 128, 72, 21, 0x74B1B1, 180)
        self.draw(0x1756A, 242, 171, 64, 20, 6, 0x587B45, 185, flip=1)
        self.draw(0x17574, 399, 54, 48, 49, 7, 0x56819A, 30171)
        result = read_ram(self.data)["well"]
        self.assertEqual(set(result), {"adou", "rim", "entry_arrow"})
        self.assertEqual(result["adou"]["world_x"], 1812)
        self.assertEqual(result["rim"]["lane_y"], 164)
        self.assertNotIn("lane_y", result["entry_arrow"])
        self.word(0x13AD0, 0x0102)
        self.assertFalse(read_ram(self.data)["well"])

    def test_adou_text_is_not_an_inventory_item(self):
        self.word(0x13AD0, 0x0103)
        self.draw(0x175C4, 188, 151, 32, 12, 7, 0x6983AC, 15000)
        result = read_ram(self.data)
        self.assertEqual(result["well"], {"adou_notice": {"sprite_index": 0}})
        self.assertFalse(result["drops"])

    def test_well_gate_outlets_and_drifting_boxes(self):
        self.word(0x13AD0, 0x0503)
        self.draw(0x1756A, 163, -16, 176, 156, 21, 0x7B71C7, 145)
        self.draw(0x17C62, 382, 79, 112, 80, 19, 0x7B6447, 143)
        self.draw(0x17C6C, 270, 89, 48, 25, 8, 0x779F93, 120)
        self.draw(0x17C80, 94, 178, 48, 25, 8, 0x779F93, 222)
        self.draw(0x17C94, 239, 144, 48, 25, 8, 0x779F93, 198)
        self.draw(0x17CA8, 294, 165, 48, 25, 8, 0x779F93, 204)
        self.draw(0x17C9E, 210, 154, 48, 25, 8, 0x779F93, 181)
        result = read_ram(self.data)
        self.assertEqual(set(result["well"]), {"gate", "right_outlet"})
        self.assertEqual(result["well"]["gate"]["stage"], "closed")
        self.assertEqual([(it["world_y"], it["floating"]) for it in result["chests"]],
                         [(120, False), (222, True), (198, True), (204, True)])
        self.word(0x13AD0, 0x0103)
        self.assertFalse(read_ram(self.data)["chests"])
        self.assertFalse(read_ram(self.data)["well"])

    def test_raised_gate_and_armor_box_are_distinct_from_the_fan_box(self):
        self.word(0x13AD0, 0x0503)
        self.draw(0x1756A, 163, -102, 176, 156, 21, 0x7B71C7, 145)
        self.draw(0x17C6C, 166, 129, 48, 25, 8, 0x779F93, 184)
        self.draw(0x17C80, 166, 160, 48, 25, 8, 0x779F93, 215)
        result = read_ram(self.data)
        self.assertEqual(result["well"]["gate"]["stage"], "raised")
        self.assertEqual(result["well"]["gate"]["raised_pixels"], 86)
        self.assertEqual([(it["source"], it["floating"]) for it in result["chests"]],
                         [("gate", True), ("stream_1", True)])
        self.word(0xF5D2, 38)
        self.assertEqual(read_ram(self.data)["well"]["gate"]["stage"], "partial")
        self.word(0xF5D2, 0)
        self.assertNotIn("gate", read_ram(self.data)["well"])

    def test_bronze_armor_relay_keeps_third_players_iron_lotus(self):
        self.player(3)
        self.player(4)
        p3, p4 = 2*0x12E, 3*0x12E
        self.data[0x11534+p3] = 1
        self.number(0x114D4+p3, 0x022D0400)
        self.data[0x11536+p3] = 1
        self.number(0x11514+p3, 0x02690100)
        self.word(0x114CA+p3, 0x0102)
        self.draw(0x1153C+p3, 225, 171, 32, 18, 6, 0x5645A6)
        self.draw(0x175B0, 111, 169, 48, 15, 6, 0x5E0078, 218)
        s = read_ram(self.data)
        self.assertEqual(s["players"][3]["panel_slots"][0]["id"], "0x0269")
        self.assertFalse(s["players"][4]["equipment_candidates"])
        self.data[0x11536+p3] = 0
        self.word(0x114CA+p3, 0)
        self.draw(0x175EC, 319, 165, 48, 15, 6, 0x5E0078, 213)
        s = read_ram(self.data)
        self.assertEqual([it["center_x"] for it in s["drops"]], [135, 343])
        self.assertTrue(all(it["kind"] == "equipment" for it in s["drops"]))
        self.data[0x11536+p4] = 1
        self.number(0x11514+p4, 0x02690100)
        self.word(0x114CA+p4, 0x0102)
        self.draw(0x1153C+p4, 326, 164, 32, 18, 6, 0x5645A6)
        self.data[0x175EC:0x175F6] = bytes(10)
        s = read_ram(self.data)
        self.assertEqual(s["players"][4]["panel_slots"][0]["id"], "0x0269")
        self.assertFalse(s["players"][3]["equipment_candidates"])
        self.assertEqual(s["players"][3]["item_candidates"][0]["count"], 4)
        self.assertEqual([it["center_x"] for it in s["drops"]], [135])

    def test_counter_armor_and_chain_mail_share_a_shape(self):
        self.player(2)
        self.data[0x11664] = 1
        self.number(0x11642, 0x02770100)
        self.draw(0x175A6, 160, 153, 48, 14, 5, 0x5E00A9, 194)
        self.draw(0x175BA, 171, 157, 48, 14, 7, 0x5E00A9, 194)
        self.draw(0x175C4, 187, 151, 48, 14, 6, 0x5E00A9, 194)
        result = read_ram(self.data)
        self.assertEqual([(it["item_id"], it["kind"]) for it in result["drops"]],
                         [("0x0277", "equipment"), ("0x026A", "equipment")])
        player = result["players"][2]
        self.assertEqual(player["equipment_candidates"][0]["id"], "0x0277")
        self.assertFalse(player["item_candidates"])

    def test_counter_armor_highlight_checks_both_shape_and_palette(self):
        self.player(2)
        self.word(0x115F8, 0x0102)
        self.data[0x11664] = 1
        self.number(0x11642, 0x02770100)
        self.draw(0x1166A, 275, 133, 32, 18, 5, 0x5645CE)
        p = read_ram(self.data)["players"][2]
        self.assertEqual(p["open_panel"], "armor")
        self.assertEqual(p["panel_slots"][0]["id"], "0x0277")
        self.number(0x11642, 0x026A0100)
        self.assertFalse(read_ram(self.data)["players"][2]["panel_slots"])

    def test_fire_fan_drop_and_selected_menu_are_calibrated(self):
        self.player()
        self.data[0x13DD4:0x13DD7] = bytes((2, 0, 5))
        self.draw(0x1756A, 169, 166, 48, 19, 4, 0x5E08A9, 216)
        self.draw(0x17574, 181, 176, 48, 19, 7, 0x5E08A9, 224)
        self.draw(0x175C4, 110, 154, 32, 14, 6, 0x5E03DD, 195)
        self.word(0x114CA, 0x0100)
        self.data[0x11534] = 1
        self.number(0x114D4, 0x024C0100)
        self.draw(0x1153C, 202, 95, 32, 18, 4, 0x5640F6)
        self.draw(0x115DA, 184, 8, 32, 16, 4, 0x562C2E)
        self.draw(0x115E4, 186, 0, 16, 8, 5, 0x564EE6)
        result = read_ram(self.data)
        self.assertEqual([(it["item_id"], it["kind"]) for it in result["drops"]],
                         [("0x024C", "weapon"), ("0x0226", "inventory")])
        p = result["players"][1]
        self.assertEqual(p["hud_item_id"], "0x024C")
        self.assertEqual(p["panel_slots"][0]["id"], "0x024C")
        self.assertIsNone(p["weapon_id_hint"])

    def test_sun_quan_keeps_the_spear_and_checks_both_directions(self):
        self.player()
        self.data[0x13AD1] = 8
        self.number(0xDB8A, 0xA00000)
        self.number(0xDB8E, 0x00020200)

        def held(tag, *spares):
            self.data[0x11534] = len(spares)
            self.number(0xDB86, tag)
            for slot in range(3):
                self.number(0x114D4 + 4 * slot, spares[slot] if slot < len(spares) else 0)
            return read_ram(self.data)["players"][1]["weapon_id_hint"]

        for hero, long, staff in ((8, 0x387D00, 0x387D40), (17, 0x38B5C0, 0x38B600)):
            self.data[0x13DD4:0x13DD7] = bytes((2, 0, hero))
            self.assertEqual(held(long, 0x022C0100), "0x0254")
            self.assertEqual(held(long, 0x022C0100, 0x02550100), "0x0254")
            self.assertEqual(held(staff, 0x022C0100, 0x02540100), "0x0255")
            self.assertIsNone(held(staff))
            self.assertIsNone(held(staff, 0x02540200))
            self.assertIsNone(held(staff, 0x02550100))
            self.assertIsNone(held(long, 0x02540100))
            self.assertIsNone(held(long, 0x02550100, 0x02550100))
            self.assertIsNone(held(staff, 0x02540100, 0x023F0100))
            self.assertIsNone(held(long, 0x025C0100))
            self.assertIsNone(held(0x387D40 if hero == 17 else 0x38B600, 0x02540100))

    def test_guan_blades_with_an_independent_spare(self):
        self.player()
        self.data[0x13AD1] = 8
        self.data[0x11534] = 1
        self.number(0xDB8A, 0xA00000)
        self.number(0xDB8E, 0x00020200)
        for hero, tags in ((0, (0x386440, 0x386480, 0x386500)), (9, (0x38AF00, 0x38AF40, 0x38AFC0))):
            self.data[0x13DD4:0x13DD7] = bytes((2, 0, hero))
            for index, held in enumerate((0x023D, 0x023E, 0x0259)):
                self.number(0xDB86, tags[index])
                spare = 0x023D if index else 0x023E
                self.number(0x114D4, spare * 65536 + 0x100)
                self.assertEqual(read_ram(self.data)["players"][1]["weapon_id_hint"], f"0x{held:04X}")
                self.number(0x114D4, held * 65536 + 0x100)
                self.assertIsNone(read_ram(self.data)["players"][1]["weapon_id_hint"])
            self.number(0xDB86, 0x386480 if hero else 0x38AF40)
            self.assertIsNone(read_ram(self.data)["players"][1]["weapon_id_hint"])

    def test_strategist_needs_own_sword_tag_and_a_single_fire_fan(self):
        self.player()
        self.data[0x13DD4:0x13DD7] = bytes((2, 0, 14))
        self.data[0x13AD1] = 3
        self.data[0x11534] = 1
        self.number(0x114D4, 0x024C0100)
        self.number(0xDB86, 0x38B380)
        self.number(0xDB8A, 0xA00000)
        self.number(0xDB8E, 0x00020200)
        self.assertEqual(read_ram(self.data)["players"][1]["weapon_id_hint"], "0x0248")
        self.number(0xDB86, 0x387440)
        self.assertIsNone(read_ram(self.data)["players"][1]["weapon_id_hint"])
        self.number(0xDB86, 0x38B380)
        self.number(0x114D4, 0x024D0100)
        self.assertIsNone(read_ram(self.data)["players"][1]["weapon_id_hint"])

        self.number(0xDB86, 0x38B3C0)
        self.assertIsNone(read_ram(self.data)["players"][1]["weapon_id_hint"])
        self.number(0x114D4, 0x02480100)
        self.assertEqual(read_ram(self.data)["players"][1]["weapon_id_hint"], "0x024C")
        self.number(0x114D4, 0x02480200)
        self.assertIsNone(read_ram(self.data)["players"][1]["weapon_id_hint"])
        self.number(0x114D4, 0)
        self.data[0x11534] = 0
        self.assertEqual(read_ram(self.data)["players"][1]["weapon_id_hint"], "0x024C")
        self.data[0x13AD1] = 2
        self.assertIsNone(read_ram(self.data)["players"][1]["weapon_id_hint"])

    def test_zhikongming_requires_matching_ice_render_and_spare_fire_fan(self):
        self.player()
        self.data[0x13DD4:0x13DD7] = bytes((2, 0, 14))
        self.data[0x13AD1] = 7
        self.data[0x11534] = 1
        self.number(0x114D4, 0x024C0100)
        self.number(0xDB86, 0x38B380)
        self.number(0xDB8A, 0xA00000)
        self.number(0xDB8E, 0x00020200)

        def equipped():
            return read_ram(self.data)["players"][1]["weapon_id_hint"]

        self.assertIsNone(equipped())
        self.number(0x1FF14, 0xD090F4)
        self.number(0x1FF10, 12)
        self.assertIsNone(equipped())
        self.number(0x1FF10, 17)
        self.assertEqual(equipped(), "0x024D")
        self.number(0x1FF14, 0xD09000)
        self.assertIsNone(equipped())
        self.number(0x1FF14, 0xD090F4)
        self.number(0x114D4, 0x024D0100)
        self.assertIsNone(equipped())
        self.number(0xDB86, 0x38B3C0)
        self.assertEqual(equipped(), "0x024C")

    def test_equipped_fan_and_bag_must_complement_each_other(self):
        self.player()
        self.data[0x13DD4:0x13DD7] = bytes((2, 0, 5))
        self.data[0x11534] = 1
        self.number(0x114D4, 0x024C0100)
        self.number(0xDB86, 0x387440)
        self.number(0xDB8A, 0xA00000)
        self.number(0xDB8E, 0x00020200)
        def equipped():
            return read_ram(self.data)["players"][1]["weapon_id_hint"]
        self.assertEqual(equipped(), "0x0248")
        self.number(0xDB86, 0x3874C0)
        self.assertIsNone(equipped())
        self.number(0x114D4, 0x02480100)
        self.assertEqual(equipped(), "0x024C")
        self.data[0x13DD6] = 4
        self.assertIsNone(equipped())

    def test_wu_cabin_starting_sword_and_chifeng_require_a_single_complement(self):
        self.player()
        d = self.data
        d[0x13DD4:0x13DD7] = bytes((2, 0, 5))
        self.number(0xDB8A, 0xA00000)
        self.number(0xDB8E, 0x00020200)
        d[0x11534] = 2
        self.number(0x114D4, 0x022C0400)

        def held():
            return read_ram(d)["players"][1]["weapon_id_hint"]

        for phase in (18, 5, 9):
            d[0x13AD0:0x13AD2] = bytes((phase, 4))
            for appearance, spare, hand in ((0x387440, 0x0262, 0x0248), (0x387500, 0x0248, 0x0262)):
                self.number(0xDB86, appearance)
                self.number(0x114D8, spare << 16 | 0x100)
                self.assertEqual(held(), f"0x{hand:04X}")
                for off, bad in ((0x13AD1, 3), (0x13AD0, 10), (0x13DD4, 1), (0x13DD6, 14),
                                 (0x13DDA, 0), (0xDB8D, 64), (0xDB8F, 0), (0xDB91, 1),
                                 (0x11534, 3), (0x114DA, 2)):
                    good, d[off] = d[off], bad
                    self.assertIsNone(held(), (phase, off))
                    d[off] = good
                self.number(0x114D4, 0x02430100)
                self.assertIsNone(held())
                self.number(0x114D4, 0x022C0400)
                self.number(0x114D8, hand << 16 | 0x100)
                self.assertIsNone(held())

    def test_ice_fan_and_chifeng_remain_distinct_after_stepping_onto_raft(self):
        self.player()
        d = self.data
        d[0x13DD4:0x13DD7] = bytes((2, 0, 5))
        d[0x141DA:0x141DD] = bytes((2, 1, 11))
        d[0x141E0] = 64
        d[0x11534] = 1
        self.number(0xDB8A, 0xA00000)
        self.number(0xDB8E, 0x00020200)

        def held():
            return read_ram(d)["players"][1]["weapon_id_hint"]

        for phase, part in ((4, 2), (4, 3), (4, 4), (2, 3), (2, 4), (2, 5), (2, 6), (2, 7), (8, 7), (8, 8)):
            d[0x13AD0:0x13AD2] = bytes((phase, 6))
            d[0x13DC8:0x13DCA] = bytes((0, part))
            for tag, spare, hand in ((0x387480, 0x0262, "0x024D"), (0x387500, 0x024D, "0x0262")):
                self.number(0xDB86, tag)
                self.number(0x114D4, spare << 16 | 0x100)
                self.assertEqual(held(), hand)
                for off, bad in ((0x141E0, 0), (0x141DC, 2), (0x145E6, 50),
                                 (0x114D6, 2), (0x13DC9, 10), (0x13AD0, 1)):
                    good, d[off] = d[off], bad
                    self.assertIsNone(held(), (hand, phase, part, off))
                    d[off] = good

    def test_regular_kongming_with_both_fans_requires_complementary_tags_and_single_spare(self):
        self.player()
        self.data[0x13DD4:0x13DD7] = bytes((2, 0, 5))
        self.data[0x11534] = 1
        self.number(0xDB8A, 0xA00000)
        self.number(0xDB8E, 0x00020200)

        def equipped(chapter, tag, spare):
            self.data[0x13AD1] = chapter
            self.number(0xDB86, tag)
            self.number(0x114D4, spare)
            return read_ram(self.data)["players"][1]["weapon_id_hint"]

        for chapter in (6, 7):
            self.assertEqual(equipped(chapter, 0x387480, 0x024C0100), "0x024D")
            self.assertEqual(equipped(chapter, 0x3874C0, 0x024D0100), "0x024C")
            self.assertIsNone(equipped(chapter, 0x387480, 0x024D0100))
            self.assertIsNone(equipped(chapter, 0x3874C0, 0x024C0100))
            self.assertIsNone(equipped(chapter, 0x387480, 0x024C0200))
        self.assertIsNone(equipped(3, 0x387480, 0x024C0100))
        self.assertIsNone(equipped(5, 0x3874C0, 0x024D0100))

    def test_wuyu_and_ice_share_a_shape_but_not_a_palette(self):
        self.player()
        self.data[0x13DD4:0x13DD7] = bytes((2, 0, 5))
        self.word(0x114CA, 0x0100)
        self.data[0x11534] = 1
        self.number(0x114D4, 0x02610100)
        self.draw(0x1153C, 270, 162, 32, 18, 8, 0x56411E)
        self.draw(0x115DA, 186, 8, 32, 16, 8, 0x562C52)
        self.draw(0x115E4, 186, 0, 16, 8, 5, 0x564EE6)
        self.draw(0x17592, 274, 201, 48, 19, 8, 0x5E08E6, 214)
        self.draw(0x1759C, 170, 180, 48, 19, 4, 0x5E08E6, 194)
        self.draw(0x175A6, 245, 182, 48, 19, 5, 0x5E08E6, 196)
        self.number(0xDB86, 0x3874C0)
        self.number(0xDB8A, 0xA00000)
        self.number(0xDB8E, 0x00020200)
        s = read_ram(self.data)
        p = s["players"][1]
        self.assertEqual(p["hud_item_id"], "0x0261")
        self.assertEqual(p["panel_slots"][0]["id"], "0x0261")
        self.assertEqual(p["weapon_id_hint"], "0x024C")
        self.assertCountEqual([(x["item_id"], x["kind"]) for x in s["drops"]],
                              [("0x0261", "weapon"), ("0x024D", "weapon")])
        self.number(0x114D4, 0x024D0100)
        self.assertFalse(read_ram(self.data)["players"][1]["panel_slots"])
        self.number(0xDB86, 0x387540)
        self.assertIsNone(read_ram(self.data)["players"][1]["weapon_id_hint"])
        self.number(0x114D4, 0x024C0100)
        self.assertEqual(read_ram(self.data)["players"][1]["weapon_id_hint"], "0x0261")
        self.number(0x114D4, 0x02300000)
        self.assertEqual(read_ram(self.data)["players"][1]["weapon_id_hint"], "0x0261")
        self.number(0x114D4, 0x02610100)
        self.assertIsNone(read_ram(self.data)["players"][1]["weapon_id_hint"])
        self.number(0x114D4, 0x024C0100)
        self.number(0xDB8E, 0x00020201)
        self.assertIsNone(read_ram(self.data)["players"][1]["weapon_id_hint"])

    def test_cheng_seal_has_its_own_drop_and_highlight(self):
        self.player()
        self.word(0x114CA, 0x0100)
        self.data[0x11534] = 1
        self.number(0x114D4, 0x022E0100)
        self.draw(0x1153C, 63, 118, 32, 18, 6, 0x563C46)
        self.draw(0x115DA, 186, 8, 32, 16, 6, 0x5627F6)
        self.draw(0x115E4, 186, 0, 16, 8, 5, 0x564EE6)
        self.draw(0x17592, 133, 194, 32, 16, 6, 0x5627F6, 207)
        state = read_ram(self.data)
        self.assertEqual(state["players"][1]["panel_slots"][0]["id"], "0x022E")
        self.assertEqual(state["players"][1]["hud_item_id"], "0x022E")
        self.assertEqual(state["drops"][0]["item_id"], "0x022E")
        self.assertFalse(item_ready(state, 1, "0x022E"))
        self.number(0x114D4, 0x02300100)
        self.assertFalse(read_ram(self.data)["players"][1]["panel_slots"])

    def test_challenge_six_slot_menu_can_read_full_niu_jin_and_find_the_water(self):
        self.player()
        self.word(0x114CA, 0x0100)
        self.data[0x11534], self.data[0x114D0] = 6, 2
        icons = ((0x022C0300, 195, 106, 7, 0x5629CA), (0x024C0100, 223, 106, 4, 0x562C2E),
                 (0x02340900, 218, 127, 6, 0x563D36), (0x021B0500, 167, 128, 7, 0x562F46),
                 (0x02360700, 167, 106, 6, 0x562916), (0x02310400, 195, 150, 6, 0x562862))
        for i, (raw, x, y, palette, shape) in enumerate(icons):
            self.number(0x114D4+4*i, raw)
            self.draw(0x1153C+10*i, x, y, 32, 18 if i == 2 else 16, palette, shape, 175)
        self.draw(0x115DA, 186, 8, 32, 16, 6, 0x5628CE)
        self.draw(0x115E4, 188, 0, 16, 8, 5, 0x564F46)
        p = read_ram(self.data)["players"][1]
        self.assertEqual((p["selected_slot"], p["hud_item_id"], p["hud_item_count"]), (3, "0x0234", 9))
        self.assertEqual(len(p["panel_slots"]), 6)
        self.assertEqual([(s["direction"], s["count"]) for s in p["panel_slots"]
                          if s["id"] == "0x021B"], [(4, 5)])

    def test_challenge_general_icons_at_eight_or_nine_do_not_extend_gauges(self):
        for code, normal, chosen in ((0x022F, 0x56281A, 0x563C6E), (0x0235, 0x5628F2, 0x563D5E),
                                     (0x0236, 0x562916, 0x563D86), (0x0238, 0x56295E, 0x563DD6)):
            for n, digit in ((8, 0x564F3A), (9, 0x564F46)):
                self.setUp()
                self.player()
                self.word(0x114CA, 0x0100)
                self.data[0x11534], self.data[0x114D0] = 1, 0
                self.number(0x114D4, (code << 16) | (n << 8))
                self.draw(0x1153C, 162, 101, 32, 18, 6, chosen, 175)
                self.draw(0x115DA, 186, 8, 32, 16, 6, normal)
                self.draw(0x115E4, 188, 0, 16, 8, 5, digit)
                self.draw(0x15CB8, 168, 8, 16, 8, 5, digit)
                p = read_ram(self.data)["players"][1]
                self.assertEqual((p["hud_item_id"], p["hud_item_count"]), (f"0x{code:04X}", n))
                self.assertEqual(len(p["panel_slots"]), 1)
                self.assertIsNone(p["gauge_full"])

    def test_four_slot_layout_includes_the_spent_seal(self):
        self.player()
        self.word(0x114CA, 0x0100)
        self.data[0x11534] = 4
        icons = ((0x023A0000, 216, 67, 7, 0x5647AE), (0x02260100, 221, 112, 6, 0x563312),
                 (0x025C0100, 193, 90, 4, 0x562A5A), (0x02140100, 249, 90, 7, 0x562E4A))
        for i, (raw, x, y, palette, shape) in enumerate(icons):
            self.number(0x114D4+4*i, raw)
            self.draw(0x1153C+10*i, x, y, 32, 16 if i else 18, palette, shape, 175)
        state = read_ram(self.data)
        slots = state["players"][1]["panel_slots"]
        self.assertEqual([s["direction"] for s in slots], [8, 2, 4, 6])
        self.assertEqual((slots[0]["selected"], slots[0]["count"]), (True, 0))
        self.assertFalse(item_ready(state, 1, "0x023A"))
        self.number(0x114D4, 0x02310000)
        self.assertFalse(read_ram(self.data)["players"][1]["panel_slots"])

    def test_red_sword_shares_icon_but_not_palette_or_weapon_id(self):
        self.player()
        self.data[0x13DD4:0x13DD7] = bytes((2, 0, 5))
        self.word(0x114CA, 0x0100)
        self.data[0x11534] = 1
        self.number(0x114D4, 0x02620100)
        self.draw(0x1153C, 279, 90, 32, 18, 5, 0x564056)
        self.draw(0x115DA, 184, 8, 32, 16, 5, 0x562B9E)
        self.draw(0x115E4, 186, 0, 16, 8, 5, 0x564EE6)
        self.draw(0x17592, 182, 136, 80, 16, 5, 0x5E05C3, 200)
        self.number(0xDB86, 0x3874C0)
        self.number(0xDB8A, 0xA00000)
        self.number(0xDB8E, 0x00020200)
        s = read_ram(self.data)
        p = s["players"][1]
        self.assertEqual(p["hud_item_id"], "0x0262")
        self.assertEqual(p["panel_slots"][0]["id"], "0x0262")
        self.assertEqual(p["weapon_id_hint"], "0x024C")
        self.assertEqual((s["drops"][0]["kind"], s["drops"][0]["item_id"]), ("weapon", "0x0262"))
        self.number(0x114D4, 0x02480100)
        self.assertFalse(read_ram(self.data)["players"][1]["panel_slots"])
        self.word(0x114CA, 0)
        self.number(0xDB86, 0x387500)
        self.assertIsNone(read_ram(self.data)["players"][1]["weapon_id_hint"])
        self.number(0x114D4, 0x024C0100)
        self.assertEqual(read_ram(self.data)["players"][1]["weapon_id_hint"], "0x0262")

    def test_both_zhuge_liang_portraits_keep_their_own_tag_after_releasing_the_fan(self):
        self.player()
        self.data[0x13AD1] = 4
        self.data[0x11534] = 1
        self.number(0xDB8A, 0xA00000)
        self.number(0xDB8E, 0x00020200)
        for portrait, blade, fan, other in ((5, 0x387500, 0x3874C0, 0x38B440),
                                             (14, 0x38B440, 0x38B3C0, 0x387500)):
            self.data[0x13DD4:0x13DD7] = bytes((2, 0, portrait))
            for tag, slot, expected in ((fan, 0x02620100, "0x024C"), (blade, 0x024C0100, "0x0262"),
                                        (blade, 0, "0x0262"), (other, 0, None),
                                        (blade, 0x02620100, None)):
                self.number(0xDB86, tag)
                self.data[0x11534] = int(bool(slot))
                self.number(0x114D4, slot)
                self.assertEqual(read_ram(self.data)["players"][1]["weapon_id_hint"], expected)
        self.number(0x114D4, 0x024C0200)
        self.assertIsNone(read_ram(self.data)["players"][1]["weapon_id_hint"])

    def test_refill_and_dragon_artifact_are_different_drops(self):
        self.player()
        self.draw(0x17560, 122, 140, 32, 35, 8, 0x5DFF97, 186)
        self.draw(0x1756A, 210, 154, 32, 17, 6, 0x5E19E9, 198)
        self.draw(0x17574, 37, 143, 48, 19, 5, 0x5E0265, 172)
        s = read_ram(self.data)
        self.assertEqual([(x["item_id"], x["kind"]) for x in s["drops"]],
                         [(None, "seal_refill"), ("0x0212", "inventory"), ("0x0279", "equipment")])

    def test_blue_cart_book_needs_the_selected_palette(self):
        for palette, expected in ((6, True), (7, False)):
            self.setUp()
            self.player()
            self.word(0x114CA, 0x0100)
            self.data[0x11534] = 2
            self.data[0x114D0] = 1
            self.number(0x114D4, 0x02310000)
            self.number(0x114D8, 0x02240100)
            self.draw(0x1153C, 183, 78, 32, 16, 7, 0x563726)
            self.draw(0x11546, 234, 77, 32, 18, palette, 0x56484E)
            slots = read_ram(self.data)["players"][1]["panel_slots"]
            self.assertEqual(bool(slots), expected)
            if expected:
                self.assertEqual(slots[-1], dict(slot=2, direction=6, selected=True, count=1, id="0x0224"))

    def test_tomb_depleted_xu_vs_refilled_and_selected(self):
        self.player()
        self.draw(0x17560, 189, 139, 32, 16, 7, 0x563726, 158, flip=1)
        self.draw(0x1756A, 254, 142, 32, 16, 6, 0x562862, 161)
        self.word(0x114CA, 0x0100)
        self.data[0x11534] = 2
        self.data[0x114D0] = 1
        self.number(0x114D4, 0x02240100)
        self.number(0x114D8, 0x02310000)
        self.draw(0x1153C, 183, 78, 32, 16, 6, 0x5632CA)
        self.draw(0x11546, 234, 77, 32, 18, 7, 0x564D26)
        s = read_ram(self.data)
        self.assertEqual([(v["item_id"], v["kind"]) for v in s["drops"]],
                         [("0x0231", "spent_seal"), ("0x0231", "inventory")])
        self.assertEqual(s["players"][1]["panel_slots"][-1],
                         dict(slot=2, direction=6, selected=True, count=0, id="0x0231"))
        self.assertFalse(item_ready(s, 1, "0x0231"))
        self.number(0x114D8, 0x02310100)
        self.assertFalse(read_ram(self.data)["players"][1]["panel_slots"])

    def test_book_sword_and_equipped_fan_after_discard(self):
        for j, item, selected, icon, x in ((0, 0x0248, 0x564056, 0x562B9E, 184),
                                           (1, 0x0226, 0x56489E, 0x563312, 426)):
            self.player(j + 1)
            off = j*0x12E
            self.word(0x114CA + off, 0x0100)
            self.data[0x11534 + off] = 1
            self.number(0x114D4 + off, item << 16 | 0x0100)
            self.draw(0x1153C + off, 279 - 150*j, 90, 32, 18, 6, selected)
            self.draw(0x115DA + off, x, 8, 32, 16, 6, icon)
            self.draw(0x115E4 + off, x + 2, 0, 16, 8, 5, 0x564EE6)
        self.data[0x13DD4:0x13DD7] = bytes((2, 0, 5))
        self.number(0xDB86, 0x3874C0)
        self.number(0xDB8A, 0xA00000)
        self.number(0xDB8E, 0x00020200)
        players = read_ram(self.data)["players"]
        for j, code in ((1, "0x0248"), (2, "0x0226")):
            self.assertEqual(players[j]["hud_item_id"], code)
            self.assertEqual(players[j]["panel_slots"][0]["id"], code)
        self.word(0x114CA, 0)
        self.data[0x11534] = 0
        self.draw(0x17592, 182, 136, 80, 16, 6, 0x5E05C3, 200)
        result = read_ram(self.data)
        self.assertEqual(result["drops"][0]["item_id"], "0x0248")
        self.assertEqual(result["drops"][0]["kind"], "weapon")
        self.assertFalse(result["players"][1]["item_candidates"])
        self.assertEqual(result["players"][1]["weapon_id_hint"], "0x024C")

    def test_halberd_drop_and_highlight(self):
        self.word(0x13AD0, 0x0103)
        self.word(0x13DC8, 6)
        self.player(2)
        self.draw(0x175B0, 122, 154, 80, 65, 4, 0x5E1132, 221)
        self.word(0x115F8, 0x0100)
        self.data[0x11662] = 1
        self.number(0x11602, 0x025C0100)
        self.draw(0x1166A, 264, 80, 32, 18, 4, 0x563EEE)
        self.draw(0x11708, 426, 8, 32, 16, 4, 0x562A5A)
        self.draw(0x11712, 428, 0, 16, 8, 5, 0x564EE6)
        s = read_ram(self.data)
        self.assertEqual(s["drops"][0]["kind"], "weapon")
        self.assertEqual(s["drops"][0]["item_id"], "0x025C")
        self.assertEqual(s["players"][2]["hud_item_id"], "0x025C")
        self.assertEqual(s["players"][2]["panel_slots"][0]["id"], "0x025C")

        # Same graphics on the ground, HUD, and selected item at Lü Bu's fork.
        self.word(0x13AD0, 0x0506)
        self.word(0x13DC8, 14)
        self.assertEqual(read_ram(self.data)["drops"][0]["item_id"], "0x023F")
        self.number(0x11602, 0x023F0100)
        s = read_ram(self.data)
        self.assertIsNone(s["drops"][0]["item_id"])
        self.assertEqual(s["drops"][0]["possible_ids"], ["0x023F", "0x025C"])
        self.assertEqual(s["players"][2]["hud_item_id"], "0x023F")
        self.assertEqual(s["players"][2]["panel_slots"][0]["id"], "0x023F")
        self.assertFalse(item_ready(s, 2, "0x025C"))

    def test_lu_bu_seal_is_not_a_halberd(self):
        self.player(2)
        self.word(0x115F8, 0x0100)
        self.data[0x11662] = 1
        self.number(0x11602, 0x02370100)
        self.draw(0x1166A, 264, 80, 32, 18, 6, 0x563DAE)
        self.draw(0x11708, 426, 8, 32, 16, 6, 0x56293A)
        self.draw(0x11712, 428, 0, 16, 8, 5, 0x564EE6)
        self.draw(0x175B0, 304, 166, 32, 16, 6, 0x56293A, 194)
        s = read_ram(self.data)
        self.assertEqual(s["drops"][0]["item_id"], "0x0237")
        self.assertEqual(s["players"][2]["hud_item_id"], "0x0237")
        self.assertEqual(s["players"][2]["panel_slots"][0]["id"], "0x0237")

    def test_halberd_and_starting_spear_are_not_interchangeable(self):
        self.word(0x13AD0, 0x0103)
        self.word(0x13DC8, 6)
        self.player(2)
        self.data[0x141DA:0x141DD] = bytes((2, 1, 11))
        self.data[0x11662] = 1
        self.number(0x11602, 0x02430100)
        self.number(0xDBA6, 0x38B0C0)
        self.number(0xDBAA, 0xA00040)
        self.number(0xDBAE, 0x00020201)
        def equipped():
            return read_ram(self.data)["players"][2]["weapon_id_hint"]
        self.assertIsNone(equipped())
        self.draw(0x157BC, 235, 146, 64, 33, 1, 0x0BC2E5)
        self.assertEqual(equipped(), "0x025C")
        self.word(0x13AD0, 0x0506)
        self.assertIsNone(equipped())
        self.data[0x11662] = 2
        self.number(0x11606, 0x023F0100)
        self.assertEqual(equipped(), "0x025C")
        self.number(0x11606, 0x025C0100)
        self.assertEqual(equipped(), "0x023F")
        self.data[0x11662] = 1
        self.number(0x11602, 0x025C0100)
        self.assertIsNone(equipped())
        self.number(0xDBA6, 0x38B100)
        self.assertEqual(equipped(), "0x0243")

    def test_timer_estimate_needs_a_known_limit_and_active_player(self):
        self.word(0x13B16, 0x1F1F)
        self.assertIsNone(read_ram(self.data)["timer_hint"])
        self.player()
        for raw, cap, expected in ((31, 31, 30), (11, 31, 10), (1, 31, 0),
                                   (0, 31, 0), (99, 100, 98), (33, 31, None), (1, 2, None)):
            self.word(0x13B16, raw*256 + cap)
            self.assertEqual(read_ram(self.data)["timer_hint"], expected)

    def test_cave_clock_before_the_warning_and_during_the_bears(self):
        self.player()
        for stage, ticks, expected in ((0x0605, 49, 48), (0x0605, 20, 19),
                                       (0x0605, 11, 10), (0x0605, 4, 3),
                                       (0x0605, 0, 0), (0x0605, 72, None),
                                       (0x0305, 12, None), (0x0805, 12, None),
                                       (0x0604, 11, None), (0x0406, 11, None)):
            with self.subTest(stage=stage, ticks=ticks):
                self.word(0x13AD0, stage)
                self.word(0x13B16, ticks*256 + 71)
                self.assertEqual(read_ram(self.data)["timer_hint"], expected)

    def test_wu_hold_clock_is_local_to_the_two_tiger_waves(self):
        self.player()
        for phase, section, ticks, expected in (
                (18, 3, 51, 50), (18, 3, 4, 3), (18, 4, 23, 22),
                (18, 3, 0, 0), (18, 4, 0, 0), (18, 3, 52, None),
                (18, 2, 20, None), (18, 5, 4, 3), (18, 5, 33, 32), (18, 6, 10, None),
                (5, 3, 2, None), (5, 5, 6, None), (9, 5, 9, None)):
            with self.subTest(phase=phase, section=section, ticks=ticks):
                self.word(0x13AD0, phase*256 + 4)
                self.word(0x13DC8, section)
                self.word(0x13B16, ticks*256 + 51)
                self.assertEqual(read_ram(self.data)["timer_hint"], expected)

    def test_early_solo_tiger_room_clock_for_zhuge_liang(self):
        self.player()
        self.word(0x13AD0, 0x1204)
        self.word(0x13DC8, 2)
        self.data[0x13DD4:0x13DD7] = bytes((2, 0, 5))
        for ticks in (51, 47, 7, 4, 3, 2):
            self.word(0x13B16, (ticks << 8) | 51)
            self.assertEqual(read_ram(self.data)["timer_hint"], ticks - 1)
        self.data[0x13DD6] = 14
        self.assertEqual(read_ram(self.data)["timer_hint"], 1)
        for off, invalid in ((0x13DD4, 1), (0x13DD5, 1), (0x13DD6, 16),
                             (0x13DDA + 0x406, 33), (0x13AD0, 5), (0x13B17, 52)):
            saved, self.data[off] = self.data[off], invalid
            self.assertIsNone(read_ram(self.data)["timer_hint"])
            self.data[off] = saved

    def test_late_hold_clock_stays_off_for_multiple_players(self):
        self.player()
        self.word(0x13AD0, 0x1204)
        self.word(0x13DC8, 5)
        self.word(0x13B16, (10 << 8) | 51)
        self.assertEqual(read_ram(self.data)["timer_hint"], 9)
        self.data[0x13DDA + 0x406] = 1
        self.assertIsNone(read_ram(self.data)["timer_hint"])

    def test_oil_river_clock_stays_off_in_other_river_scenes(self):
        self.player()
        for stage, ticks, expected in ((0x0406, 51, 50), (0x0406, 52, None),
                                       (0x0006, 20, None), (0x0405, 51, None)):
            self.word(0x13AD0, stage)
            self.word(0x13B16, ticks*256 + 51)
            self.assertEqual(read_ram(self.data)["timer_hint"], expected)

    def test_third_chapter_title_and_dialogue(self):
        self.word(0x13AD0, 3)
        self.draw(0x17C58, 0, 0, 448, 224, 5, 0x6D2A30, 23)
        s = read_ram(self.data)
        self.assertEqual(s["transition"], "chapter_intro")
        self.assertEqual(s["chapter_signal"], 3)
        self.assertIsNone(s["chapter"])
        self.assertTrue(s["pause_combat"])
        self.cur = 0
        self.lane = 0xF952
        self.player()
        self.draw(0x17C58, 20, 66, 352, 93, 6, 0x68902C, 30071)
        s = read_ram(self.data)
        self.assertEqual(s["chapter"], 3)
        self.assertIsNone(s["transition"])
        self.assertEqual(s["prompt"], "dialogue")

    def test_boss_and_minion_do_not_share_hp(self):
        self.boss()
        self.draw(0x16E1C,172,96,160,90,10,0x28D6AC,197)
        self.draw(0x16E80,338,144,96,69,13,0x4DD282,222)
        s = read_ram(self.data)
        self.assertEqual((s["boss"]["hp_pixels"],s["boss"]["slot"]),(307,1))
        self.assertEqual([a["is_boss"] for a in s["enemies"]],[True,False])
        self.assertNotIn("hp_pixels",s["enemies"][1])
        self.assertEqual(s["enemies"][0]["lane_y"],181)
        self.word(0x1124E,306)
        self.assertIsNone(read_ram(self.data)["boss"])

    def test_baihe_soldier_holds_first_slot_when_cao_ren_arrives(self):
        self.boss(352)
        self.word(0x13AD0, 0x0202)
        self.word(0x1124C, 0x0202)
        self.word(0x1124E, 694)
        self.number(0x11088, 0x905AD4)
        self.data[0x11084] = 6
        self.draw(0x16E1C, 20, 98, 96, 58, 12, 0x4E7B07, 164)
        self.draw(0x16E80, 179, 18, 144, 132, 13, 0x253D2C, 169)
        s = read_ram(self.data)
        self.assertEqual(s["boss"]["slot"], 2)
        self.assertEqual([a["is_boss"] for a in s["enemies"]], [False, True])
        self.word(0x1124E, 693)
        self.assertIsNone(read_ram(self.data)["boss"])

    def test_second_chapter_double_boss_bar(self):
        self.boss(352)
        self.word(0x13AD0, 0x0202)
        self.word(0x1124C, 0x0202)
        self.word(0x1124E, 694)
        self.number(0x11088, 0x905AD4)
        self.data[0x11084] = 6
        self.draw(0x16E1C, 78, 99, 240, 82, 12, 0x248C4A, 186)
        s = read_ram(self.data)
        self.assertEqual(s["boss"], {"name": "曹仁", "hp_pixels": 694,
                                     "hp_width": 704, "slot": 1})
        self.assertTrue(s["enemies"][0]["is_boss"])
        self.word(0x1124E, 693)
        self.assertIsNone(read_ram(self.data)["boss"])
        self.word(0x1124E, 694)
        self.word(0x13AD0, 0x0802)
        self.assertIsNone(read_ram(self.data)["boss"])
        self.word(0x13AD0, 0x0202)
        self.word(0x1124C, 0x0201)
        self.assertIsNone(read_ram(self.data)["boss"])
        self.word(0x1124E, 285)
        self.number(0x11088, 0x9059B8)
        self.data[0x11084] = 5
        boss = read_ram(self.data)["boss"]
        self.assertEqual((boss["hp_pixels"], boss["hp_width"]), (285, 704))

    def test_jiangxia_duo_sima_yi_both_rows_and_confirmed_body(self):
        self.boss(352)
        self.word(0x13AD0, 0x0203)
        self.data[0x13DDA] = self.data[0x13DDA + 0x406] = 88
        self.word(0x13DC8, 4)
        self.word(0x1124C, 0x0202)
        self.word(0x1124E, 704)
        self.number(0x11088, 0x905AD8)
        self.data[0x11084] = 8
        self.draw(0x16E1C, 171, 73, 128, 86, 12, 0x219403, 176)
        self.assertIsNone(read_ram(self.data)["boss"])
        self.draw(0x1711C, 171, 160, 128, 16, 8, 0x230024)
        self.draw(0x16E80, 157, 92, 96, 63, 13, 0x4D200D, 183)
        state = read_ram(self.data)
        self.assertEqual(state["boss"], dict(name="司马懿", hp_pixels=704, hp_width=704, slot=1))
        self.assertEqual([e["is_boss"] for e in state["enemies"]], [True, False])
        self.word(0x13DC8, 6)
        self.word(0x1124C, 0x0201)
        self.word(0x1124E, 204)
        self.number(0x11088, 0x905990)
        self.data[0x11084] = 4
        self.assertEqual(read_ram(self.data)["boss"]["hp_pixels"], 204)
        for address, val in ((0x13DDA + 0x406, 0), (0x13DDA + 0x80C, 80),
                             (0x11084, 3), (0x11250, 1), (0x17100, 2),
                             (0x13DC9, 3), (0x13AD0, 1), (0x16E21, 0x2E)):
            old = self.data[address]
            self.data[address] = val
            self.assertIsNone(read_ram(self.data)["boss"], hex(address))
            self.data[address] = old

    def test_zhang_he_returning_from_jiangxia(self):
        self.boss(352)
        self.word(0x13AD0, 0x0303)
        self.data[0x13DDA] = self.data[0x13DDA+0x406] = 81
        self.word(0x13DC8, 8)
        self.word(0x1124C, 0x0202)
        self.word(0x1124E, 704)
        self.number(0x11088, 0x905AD8)
        self.data[0x11084] = 8
        self.draw(0x16E1C, 171, 73, 128, 86, 12, 0x2E9403, 176)
        self.assertIsNone(read_ram(self.data)["boss"])
        self.draw(0x1711C, 171, 160, 128, 16, 8, 0x300024)
        self.assertEqual(read_ram(self.data)["boss"], dict(name="张郃", hp_pixels=704, hp_width=704, slot=1))
        self.word(0x13DC8, 7)
        self.word(0x1124C, 0x0201)
        self.word(0x1124E, 204)
        self.number(0x11088, 0x905990)
        self.data[0x11084] = 4
        self.assertEqual(read_ram(self.data)["boss"]["hp_pixels"], 204)
        for address, val in ((0x13DC9, 10), (0x13DDA+0x406, 0), (0x13DDA+0x80C, 77), (0x13DC9, 6), (0x17100, 0),
                             (0x17121, 0x23), (0x16E21, 0x21), (0x11250, 1), (0x13AD0, 4)):
            old = self.data[address]
            self.data[address] = val
            self.assertIsNone(read_ram(self.data)["boss"], address)
            self.data[address] = old

    def test_zhang_he_after_well_matches_bar_body_and_shadow(self):
        self.boss(352)
        self.word(0x13AD0, 0x0103)
        self.word(0x13DC8, 5)
        self.word(0x1124C, 0x0202)
        self.word(0x1124E, 636)
        self.number(0x11088, 0x905AB8)
        self.data[0x11084] = 4
        self.draw(0x16E1C, 171, 73, 128, 86, 12, 0x2EC9A2, 176)
        self.draw(0x16E80, 163, 89, 96, 66, 13, 0x4D7425, 168)
        self.assertIsNone(read_ram(self.data)["boss"])
        self.draw(0x1711C, 171, 160, 128, 16, 8, 0x304274)
        state = read_ram(self.data)
        self.assertEqual(state["boss"], {"name": "张郃", "hp_pixels": 636,
                                         "hp_width": 704, "slot": 1})
        self.assertEqual([it["is_boss"] for it in state["enemies"]], [True, False])
        self.word(0x13AD0, 0x0503)
        self.assertIsNone(read_ram(self.data)["boss"])
        self.word(0x13AD0, 0x0103)
        self.word(0x13DC8, 3)
        self.assertIsNone(read_ram(self.data)["boss"])

    def test_zhang_he_at_screen_edge_keeps_health_without_target(self):
        self.boss(352)
        self.word(0x13AD0, 0x0103)
        self.word(0x13DC8, 4)
        self.word(0x1124C, 0x0202)
        self.word(0x1124E, 704)
        self.number(0x11088, 0x905AD8)
        self.data[0x11084] = 8
        self.draw(0x16E1C, 384, 50, 128, 93, 12, 0x2EBA5F, 156)
        self.draw(0x1711C, 384, 140, 128, 16, 8, 0x303FB0)
        state = read_ram(self.data)
        self.assertEqual(state["boss"]["hp_pixels"], 704)
        self.assertIsNone(state["boss"]["slot"])
        self.assertFalse(state["enemies"])

    def dual_boss(self):
        self.boss(30)
        self.word(0x13AD0, 0x0103)
        self.word(0x13DC8, 5)
        self.word(0x1124C, 0x0201)
        self.data[0x17100] = 2
        self.data[0x11250] = 2
        self.data[0x11252] = 8
        self.number(0x11256, 0x9057D8)
        self.word(0x1141A, 0x0101)
        self.word(0x1141C, 352)
        self.draw(0x16E1C, 56, 164, 144, 58, 12, 0x2EE80B, 222)
        self.draw(0x1711C, 56, 206, 144, 16, 8, 0x304904)

    def test_dual_boss_panels_with_and_without_upper_target(self):
        self.dual_boss()
        self.draw(0x16E80, 49, 81, 96, 77, 13, 0x48B02D, 200)
        result = read_ram(self.data)
        self.assertEqual(result["boss"]["hp_pixels"], 30)
        self.assertNotIn("pose_hint", result["boss"])
        self.assertEqual(result["second_boss"], {"name": "孟获", "hp_pixels": 352,
                                                "hp_width": 352, "slot": None})
        self.assertEqual([a["is_boss"] for a in result["enemies"]], [True, False])
        # Replace the active slot while keeping its existing depth record.
        self.draw(0x16E80, 221, 111, 192, 84, 13, 0x3F8454)
        self.draw(0x17126, 221, 190, 192, 16, 8, 0x42F99B)
        result = read_ram(self.data)
        self.assertEqual(result["second_boss"]["slot"], 2)
        self.assertTrue(all(a["is_boss"] for a in result["enemies"]))
        self.data[0x17100] = 1
        self.assertIsNone(read_ram(self.data)["second_boss"])

    def test_dual_boss_health_changes_do_not_cross_panels(self):
        self.dual_boss()
        before = read_ram(self.data)
        self.number(0x11088, 0x90592C)
        self.data[0x11084] = 0
        self.word(0x1124E, 0)
        self.word(0x1141C, 341)
        self.assertIsNone(read_ram(self.data)["second_boss"])
        self.number(0x11256, 0x9057D4)
        self.data[0x11252] = 5
        fallen = read_ram(self.data)
        self.assertEqual(fallen["boss"]["pose_hint"], "down")
        delta = compare_frames(before, fallen)
        self.assertEqual((delta["boss_hp_delta"], delta["second_boss_hp_delta"]), (-30, -11))
        self.word(0x13DC8, 6)
        self.number(0x11088, 0x905964)
        self.data[0x11084] = 3
        self.word(0x1124E, 115)
        recovered = read_ram(self.data)
        self.assertNotIn("pose_hint", recovered["boss"])
        delta = compare_frames(fallen, recovered)
        self.assertEqual((delta["boss_hp_delta"], delta["second_boss_hp_delta"]), (115, 0))

    def test_meng_huo_keeps_slot_two_when_zhang_he_leaves(self):
        self.dual_boss()
        self.word(0x13DC8, 7)
        self.data[0x11082] = 0
        self.data[0x17100] = 1
        self.draw(0x16E1C, 105, 88, 96, 80, 12, 0x4D2625)
        self.draw(0x16E80, 221, 111, 192, 84, 13, 0x40947C, 206)
        self.draw(0x17126, 221, 190, 192, 16, 8, 0x43013F)
        s = read_ram(self.data)
        self.assertIsNone(s["boss"])
        self.assertEqual((s["second_boss"]["name"], s["second_boss"]["slot"]), ("孟获", 2))
        self.assertEqual([a["is_boss"] for a in s["enemies"]], [False, True])
        self.data[0x11250] = 0
        self.assertIsNone(read_ram(self.data)["second_boss"])

    def test_food_and_seal_after_zhang_he_withdraws(self):
        self.draw(0x17560, 90, 134, 32, 16, 6, 0x5628AA, 202)
        self.draw(0x175C4, 125, 137, 32, 17, 8, 0x5E1A5B, 200)
        self.draw(0x175BA, 240, 151, 32, 25, 31, 0x5877B2, 212)
        self.draw(0x1757E, 55, 183, 32, 10, 6, 0x587AA9, 214)
        self.draw(0x17592, 167, 112, 32, 16, 31, 0x5628AA, 202)
        items = read_ram(self.data)["drops"]
        self.assertEqual([v["item_id"] for v in items], ["0x0233", "0x0215", None, None])
        self.assertEqual(items[2]["observed_heal_pixels"], 24)
        self.assertEqual(items[3]["observed_score"], 80000)

    def test_knife_strategy_and_silver_ingot(self):
        self.player(2)
        self.word(0x115F8, 0x0100)
        self.data[0x11662] = 1
        self.number(0x11602, 0x02270100)
        self.draw(0x1166A, 175, 111, 32, 18, 5, 0x5648C6)
        self.draw(0x11708, 426, 8, 32, 16, 5, 0x563336)
        self.draw(0x11712, 428, 0, 16, 8, 5, 0x564EE6)
        self.draw(0x175B0, 209, 181, 32, 14, 5, 0x5E03FD, 227)
        self.draw(0x175BA, 29, 182, 64, 16, 7, 0x587A05, 221)
        s = read_ram(self.data)
        p = s["players"][2]
        self.assertEqual(p["hud_item_id"], "0x0227")
        self.assertEqual(p["panel_slots"][0]["id"], "0x0227")
        self.assertEqual(s["drops"][0]["item_id"], "0x0227")
        self.assertEqual(s["drops"][1]["observed_score"], 15000)

    def test_third_chapter_walk_off_disables_combat(self):
        self.player()
        self.word(0x13AD0, 0x0103)
        self.word(0x13DC8, 8)
        self.assertFalse(read_ram(self.data)["pause_combat"])
        self.word(0x13AD0, 3)
        s = read_ram(self.data)
        self.assertTrue(s["pause_combat"])
        self.assertEqual(s["transition"], "chapter_end")
        self.assertIsNone(s["timer_hint"])

    def test_fourth_chapter_walk_off_and_fifth_chapter_start(self):
        self.player()
        self.word(0x13DC8, 7)
        self.word(0x13AD0, 0x0F04)
        self.assertFalse(read_ram(self.data)["pause_combat"])
        self.word(0x13AD0, 4)
        self.assertEqual(read_ram(self.data)["transition"], "chapter_end")
        self.word(0x13AD0, 5)
        self.word(0x13DC8, 0)
        result = read_ram(self.data)
        self.assertEqual(result["chapter"], 5)
        self.assertFalse(result["pause_combat"])

    def test_zero_hidden_and_wrong_chapter(self):
        self.boss(0)
        self.assertEqual(read_ram(self.data)["boss"]["hp_pixels"],0)
        self.data[0x11082]=0
        self.assertIsNone(read_ram(self.data)["boss"])
        self.boss(352)
        self.assertEqual(read_ram(self.data)["boss"]["hp_pixels"],352)
        self.word(0x13AD0,2)
        self.assertIsNone(read_ram(self.data)["boss"])

    def test_niu_jin_overlay_and_second_actor(self):
        self.draw(0x16E1C, 54, 77, 144, 83, 12, 0x29E7AF, 197)
        self.draw(0x16E80, 115, 90, 144, 86, 13, 0x2A5A77, 210)
        self.word(0x13AD0, 0x0F04)
        self.word(0x13DC8, 5)
        self.data[0x1712B] = 0x2B
        self.boss()
        previous = None
        for layer, hp in ((3, 1056), (3, 963), (3, 705), (2, 704), (2, 611), (1, 352), (1, 0)):
            with self.subTest(layer=layer, hp=hp):
                self.word(0x1124C, 0x0300 + layer)
                self.word(0x1124E, hp)
                width = hp - (layer - 1) * 352
                origin = 0x905A2C if layer == 2 else 0x90592C
                self.number(0x11088, origin + width // 8 * 4)
                self.data[0x11084] = width % 8
                now = read_ram(self.data)
                self.assertEqual(now["boss"], {"hp_pixels": hp, "hp_width": 1056, "slot": 2, "name": "牛金"})
                self.assertEqual([a["is_boss"] for a in now["enemies"]], [False, True])
                if previous:
                    delta = hp - previous["boss"]["hp_pixels"]
                    self.assertEqual(compare_frames(previous, now)["boss_hp_delta"], delta)
                previous = now
                self.word(0x13DC8, 6)
        for pos, value in ((0x11084, 7), (0x1712B, 0x30), (0x13DC9, 4), (0x13AD0, 16), (0x1124C, 2)):
            old = self.data[pos]
            self.data[pos] = value
            self.assertIsNone(read_ram(self.data)["boss"])
            self.data[pos] = old

    def test_niu_jin_direct_deck_duo_keeps_the_same_actor_and_wrapped_bar(self):
        self.draw(0x16E80, 115, 90, 144, 86, 13, 0x295A77, 210)
        self.word(0x13AD0, 0x0F04)
        self.data[0x1712B] = 0x2B
        self.boss()
        self.word(0x1124C, 0x0303)
        self.data[0x13DDA] = self.data[0x141E0] = 0x60
        self.data[0x13DD4:0x13DD7] = bytes((2, 0, 5))
        self.data[0x141DA:0x141DD] = bytes((2, 1, 11))
        for section, hp in ((4, 1056), (3, 978)):
            self.word(0x13DC8, section)
            self.word(0x1124E, hp)
            width = hp - 704
            self.number(0x11088, 0x90592C + width // 8 * 4)
            self.data[0x11084] = width % 8
            self.assertEqual(read_ram(self.data)["boss"],
                             dict(name="牛金", slot=2, hp_pixels=hp, hp_width=1056))
            for pos, val in ((0x13DC9, 2), (0x13DDA, 0), (0x145E6, 0x60), (0x149EC, 0x60),
                             (0x13DD4, 0), (0x141DB, 0), (0x141DC, 0), (0x16E85, 0x21), (0x1712B, 0x30), (0x11084, 7), (0x13AD0, 14)):
                old = self.data[pos]
                self.data[pos] = val
                self.assertIsNone(read_ram(self.data)["boss"], (section, pos))
                self.data[pos] = old

    def test_xu_huang_last_hit_during_chibi_section_change(self):
        self.draw(0x16E1C, 126, 104, 128, 83, 12, 0x39183A, 183)
        self.word(0x13AD0, 5)
        self.word(0x13DC8, 2)
        self.data[0x17121], self.data[0x13B16] = 0x3B, 59
        self.boss(4)
        self.word(0x1124C, 0x0301)
        self.assertEqual(read_ram(self.data)["boss"]["hp_pixels"], 4)
        self.word(0x1124E, 0)
        self.data[0x11084] = 0
        self.assertEqual(read_ram(self.data)["boss"]["hp_pixels"], 0)
        self.data[0x17100] = 0
        self.assertIsNone(read_ram(self.data)["boss"])

    def test_xu_huang_first_encounter_requires_body_shadow_and_chapter(self):
        self.draw(0x16E1C, 126, 104, 128, 83, 12, 0x39183A, 183)
        self.word(0x13AD0, 5)
        self.word(0x13DC8, 0)
        self.data[0x17121] = 0x3B
        self.boss()
        for group, layer, hp in ((0x38, 3, 1056), (0x39, 3, 958), (0x3A, 2, 643)):
            self.data[0x16E21] = self.data[5] = group
            self.word(0x1124C, 0x0300 + layer)
            self.word(0x1124E, hp)
            width = hp - (layer-1)*352
            self.number(0x11088, (0x905A2C if layer == 2 else 0x90592C) + width // 8 * 4)
            self.data[0x11084] = width % 8
            s = read_ram(self.data)
            self.assertEqual(s["boss"], dict(name="徐晃", slot=1, hp_pixels=hp, hp_width=1056))
            self.assertTrue(s["enemies"][0]["is_boss"])
            self.word(0x13DC8, 1)
        for pos, bad in ((0x16E21, 0x29), (0x17121, 0x2B), (0x13DC9, 2), (0x13AD0, 1), (0x11084, 99)):
            old = self.data[pos]
            self.data[pos] = bad
            self.assertIsNone(read_ram(self.data)["boss"])
            self.data[pos] = old

    def test_huarong_separate_bars_and_retired_panel(self):
        self.draw(0x16E1C, 91, 102, 80, 54, 12, 0x231234, 173)
        self.draw(0x16E80, 177, 96, 112, 80, 13, 0x1F1ABC, 179)
        self.word(0x13AD0, 0x0405)
        self.word(0x13DC8, 9)
        self.data[0x17121] = 0x24
        self.data[0x1712B] = 0x21
        self.boss(0)
        self.word(0x1124C, 0x0201)
        self.assertEqual(read_ram(self.data)["boss"]["name"], "程昱")
        self.data[0x17100] = 2
        self.data[0x11250] = 2
        for section, layer, hp in ((9, 3, 1056), (10, 3, 718), (11, 2, 514), (12, 1, 0)):
            self.word(0x13DC8, section)
            self.word(0x1141A, 0x0300+layer)
            self.word(0x1141C, hp)
            width = hp - (layer-1)*352
            self.number(0x11256, (0x90582C if layer == 2 else 0x90572C) + width // 8 * 4)
            self.data[0x11252] = width % 8
            s = read_ram(self.data)
            if section == 9:
                self.assertEqual(s["boss"]["hp_pixels"], 0)
            else:
                self.assertIsNone(s["boss"])
            self.assertEqual(s["second_boss"], dict(name="曹操", hp_width=1056, hp_pixels=hp, slot=2))
            self.data[0x11082] = 0
            self.data[0x17100] = 1
        for pos, bad in ((0x13AD0, 3), (0x13DC9, 13), (0x16E85, 0x51),
                         (0x1712B, 0x43), (0x17100, 2), (0x11252, 9)):
            old = self.data[pos]
            self.data[pos] = bad
            self.assertIsNone(read_ram(self.data)["second_boss"])
            self.data[pos] = old

    def test_sun_quan_with_two_blue_layers_in_wu(self):
        self.draw(0x16E1C, 181, 106, 96, 77, 12, 0x1A157D, 182)
        self.word(0x13AD0, 0x0307)
        self.word(0x13DC8, 7)
        self.data[0x17121] = 0x1E
        self.boss()
        for layer, hp in ((4, 1408), (4, 1074), (3, 983), (2, 600), (1, 24)):
            self.word(0x1124C, 0x0400 + layer)
            self.word(0x1124E, hp)
            width = hp - (layer-1)*352
            base = 0x905A2C if layer in (2, 4) else 0x90592C
            self.number(0x11088, base + width // 8 * 4)
            self.data[0x11084] = width % 8
            self.assertEqual(read_ram(self.data)["boss"],
                             dict(name="孙权", slot=1, hp_pixels=hp, hp_width=1408))
            self.word(0x13DC8, 8)
        for section in (6, 9, 12, 13, 14, 15):
            self.word(0x13DC8, section)
            self.assertEqual(read_ram(self.data)["boss"]["name"], "孙权")
        for pos, bad in ((0x13AD0, 0), (0x13DC9, 10), (0x13DC9, 11), (0x17121, 0x36),
                         (0x16E21, 0x38), (0x11084, 99), (0x1124C, 3)):
            old = self.data[pos]
            self.data[pos] = bad
            self.assertIsNone(read_ram(self.data)["boss"])
            self.data[pos] = old

    def test_sun_quan_early_second_seat_needs_visible_body_and_running_hud(self):
        self.player(2)
        self.data[0x13DDA] = 88
        self.number(0x14016, 0x904214)
        self.word(0x13AD0, 0x0307)
        self.word(0x13DC8, 5)
        self.word(0x13B16, (98 << 8) | 100)
        self.draw(0x16E1C, 181, 106, 96, 77, 12, 0x1CBB04, 182)
        self.data[0x17121] = 0x1F
        # The actor appears before the room cuts away. The four boss
        # layers are not active until after the transition.
        self.data[0x17100] = 1
        self.assertIsNone(read_ram(self.data)["boss"])
        self.boss(1408)
        self.word(0x1124C, 0x0404)
        self.number(0x11088, 0x905A2C + 352 // 8 * 4)
        self.assertEqual(read_ram(self.data)["boss"],
                         dict(name="孙权", slot=1, hp_pixels=1408, hp_width=1408))
        for pos, bad in ((0x13AD0, 6), (0x13DC9, 4), (0x16E21, 0x54),
                         (0x17121, 0x54), (0x17121, 0x37), (0x11084, 1), (0x17100, 2),
                         (0x11082, 0), (0x1124C, 3), (0x1124D, 1), (0x11250, 1), (0x1141A, 1),
                         (0x13B16, 1), (0x13B17, 1), (0x14014, 1), (0x13DDA, 0),
                         (0x13DDA + 0x406, 0), (0x13DDA + 0x80C, 88), (0x13DDA + 0xC12, 88)):
            with self.subTest(pos=hex(pos), bad=bad):
                previous, self.data[pos] = self.data[pos], bad
                self.assertIsNone(read_ram(self.data)["boss"])
                self.data[pos] = previous
        self.draw(0x16E1C, 181, 106, 96, 77, 13, 0x1CBB04, 182)
        self.assertIsNone(read_ram(self.data)["boss"])

    def test_huang_gai_wu_back_without_misreading_lu_meng(self):
        self.draw(0x16E1C, 165, 98, 96, 77, 12, 0x361234, 181)
        self.word(0x13AD0, 0x0607)
        self.data[0x17121] = 0x37
        self.boss()
        for section, layer, hp in ((7, 3, 968), (8, 2, 691), (9, 1, 324), (10, 1, 0)):
            self.word(0x13DC8, section)
            self.word(0x1124C, 0x0300 + layer)
            self.word(0x1124E, hp)
            width = hp - (layer - 1) * 352
            base = 0x905A2C if layer == 2 else 0x90592C
            self.number(0x11088, base + width // 8 * 4)
            self.data[0x11084] = width % 8
            self.assertEqual(read_ram(self.data)["boss"],
                             dict(name="黄盖", slot=1, hp_pixels=hp, hp_width=1056))
        for pos, bad in ((0x13AD0, 5), (0x13DC9, 6), (0x13DC9, 11), (0x16E21, 0x38),
                         (0x17121, 0x38), (0x11084, 1), (0x17100, 0), (0x1124C, 4)):
            old = self.data[pos]
            self.data[pos] = bad
            self.assertIsNone(read_ram(self.data)["boss"])
            self.data[pos] = old

    def test_huang_gai_early_gate_needs_a_live_second_seat_and_empty_first_bar(self):
        self.player(2)
        self.data[0x13DDA] = 88
        self.number(0x14016, 0x904214)
        self.word(0x13AD0, 0x0607)
        self.word(0x13DC8, 5)
        self.word(0x13B16, (96 << 8) | 100)
        self.draw(0x16E1C, 166, 92, 96, 77, 12, 0x361234, 181)
        self.data[0x17121] = 0x37
        self.boss(1048)
        self.word(0x1124C, 0x0303)
        self.number(0x11088, 0x90592C + 344 // 8 * 4)
        self.assertEqual(read_ram(self.data)["boss"],
                         dict(name="黄盖", slot=1, hp_pixels=1048, hp_width=1056))
        for pos, bad in ((0x13AD0, 5), (0x13DC9, 4), (0x13DC9, 6), (0x16E21, 0x49),
                         (0x17121, 0x4A), (0x17121, 0x38), (0x11084, 1), (0x17100, 2),
                         (0x11082, 1), (0x1124C, 2), (0x1124D, 1), (0x11250, 1), (0x1141A, 1),
                         (0x13B16, 1), (0x13B17, 1), (0x14014, 1), (0x13DDA, 0),
                         (0x13DDA + 0x406, 0), (0x13DDA + 0x80C, 88), (0x13DDA + 0xC12, 88)):
            with self.subTest(pos=hex(pos), bad=bad):
                previous, self.data[pos] = self.data[pos], bad
                self.assertIsNone(read_ram(self.data)["boss"])
                self.data[pos] = previous
        self.number(0x14016 + 0x406, 0x90428C)
        self.data[0x14014 + 0x406] = 0
        self.assertIsNone(read_ram(self.data)["boss"])

    def test_left_boat_gan_ning_before_and_after_the_fire_changes(self):
        self.player()
        self.draw(0x16E1C, 122, 111, 144, 73, 12, 0x321234, 198)
        self.word(0x13AD0, 0x0904)
        self.data[0x17121] = 0x34
        self.word(0x13B16, (31 << 8) | 100)
        for section, layer, hp in ((4, 2, 506), (7, 2, 352), (7, 1, 313)):
            self.word(0x13DC8, section)
            self.boss(hp)
            self.word(0x1124C, 0x0200 | layer)
            part = hp - 352*(layer-1)
            self.number(0x11088, (0x905A2C if layer == 2 else 0x90592C) + part//8*4)
            self.data[0x11084] = part % 8
            self.assertEqual(read_ram(self.data)["boss"],
                             dict(name="甘宁", slot=1, hp_pixels=hp, hp_width=704))
            too_many = 3 if (section, layer) == (7, 1) else 2
            for pos, value in ((0x17100, too_many), (0x11250, 1), (0x1141A, 1), (0x13B16, 1),
                               (0x13B17, 31), (0x13DDA, 0), (0x141E0, 96), (0x17121, 0x31),
                               (0x16E21, 0x29), (0x11084, 9)):
                before = self.data[pos]
                self.data[pos] = value
                self.assertIsNone(read_ram(self.data)["boss"], (section, hex(pos)))
                self.data[pos] = before
        self.word(0x13DC8, 8)
        self.assertIsNone(read_ram(self.data)["boss"])

    def test_left_gan_final_row_can_have_a_crane_without_a_second_bar(self):
        self.player()
        self.draw(0x16E1C, 122, 111, 144, 73, 12, 0x331234, 198)
        self.word(0x13AD0, 0x0904)
        self.data[0x17121] = 0x34
        self.word(0x13B16, (26 << 8) | 100)
        for section, hp in ((5, 268), (6, 263), (7, 184), (8, 156)):
            self.word(0x13DC8, section)
            self.boss(hp)
            self.word(0x1124C, 0x0201)
            self.data[0x17100] = 2
            self.assertEqual(read_ram(self.data)["boss"],
                             dict(name="甘宁", slot=1, hp_pixels=hp, hp_width=704))
            for pos, value in ((0x17100, 3), (0x11250, 1), (0x1141A, 1), (0x13B16, 1),
                               (0x13B17, 31), (0x13DDA, 0), (0x141E0, 96), (0x17121, 0x31),
                               (0x16E21, 0x29), (0x11084, 9)):
                before = self.data[pos]
                self.data[pos] = value
                self.assertIsNone(read_ram(self.data)["boss"], (section, hex(pos)))
                self.data[pos] = before

    def test_two_rows_gan_ning_lu_meng_meng_you_and_xiahou_yuan(self):
        self.draw(0x16E1C, 122, 111, 144, 73, 12, 0x321234, 198)
        self.draw(0x16E80, 163, 101, 160, 80, 13, 0x291234, 205)
        self.boss(299)
        self.word(0x1124C, 0x0201)
        for flag, section, body, shadow, name in (
                (0x0904, 5, 0x32, 0x34, "甘宁"), (0x0904, 6, 0x34, 0x34, "甘宁"),
                (0x0A04, 3, 0x32, 0x34, "甘宁"), (0x0A04, 4, 0x33, 0x34, "甘宁"),
                (0x0507, 4, 0x37, 0x38, "吕蒙"), (0x0507, 5, 0x38, 0x38, "吕蒙"),
                (0x0006, 1, 0x3E, 0x42, "孟优"), (0x0006, 2, 0x40, 0x43, "孟优"),
                (0x0006, 1, 0x41, 0x43, "孟优"), (0x0006, 2, 0x3F, 0x42, "孟优"),
                (0x0006, 3, 0x40, 0x43, "孟优"), (0x0006, 3, 0x41, 0x43, "孟优"),
                (0x0805, 7, 0x26, 0x28, "夏侯渊"), (0x0805, 9, 0x27, 0x28, "夏侯渊")):
            self.word(0x13AD0, flag)
            self.word(0x13DC8, section)
            self.data[0x16E21] = self.data[5] = body
            self.data[0x17121] = shadow
            s = read_ram(self.data)
            self.assertEqual(s["boss"], dict(name=name, slot=1, hp_pixels=299, hp_width=704))
            self.assertFalse(s["enemies"][1]["is_boss"])
            self.data[0x17121] = 0x29
            self.assertIsNone(read_ram(self.data)["boss"])

    def test_tomb_zuo_ci_needs_second_actor_and_both_bar_checks(self):
        self.player()
        self.word(0x13AD0, 0x0206)
        self.word(0x13DC8, 6)
        self.boss(287)
        self.word(0x1124C, 0x0201)
        self.draw(0x16E1C, 136, 120, 80, 65, 12, 0x212345, 160)
        self.draw(0x16E80, 252, 40, 176, 88, 13, 0x44E302, 178)
        self.data[0x1712B] = 0x45
        s = read_ram(self.data)
        self.assertEqual(s["boss"], dict(name="左慈", slot=2, hp_pixels=287, hp_width=704))
        self.assertEqual([v["is_boss"] for v in s["enemies"]], [False, True])
        # Solo late sections require the last strip, the crane's body
        # and shadow, the correct HUD arrangement and one live player.
        for section in (9, 10):
            self.word(0x13DC8, section)
            self.assertEqual(read_ram(self.data)["boss"], s["boss"])
            for addr, value in ((0x13DDA, 0), (0x13DDA+0x406, 80), (0x11250, 1), (0x1141A, 1),
                                (0x1712B, 0x44), (0x16E85, 0x22), (0x13DC9, 11)):
                old = self.data[addr]
                self.data[addr] = value
                self.assertIsNone(read_ram(self.data)["boss"], hex(addr))
                self.data[addr] = old
        self.word(0x13DC8, 7)
        self.word(0x1124C, 0x0202)
        self.word(0x1124E, 639)
        self.number(0x11088, 0x905A2C + 4*(287//8))
        self.assertEqual(read_ram(self.data)["boss"]["hp_pixels"], 639)
        for section in (9, 10):
            self.word(0x13DC8, section)
            self.assertIsNone(read_ram(self.data)["boss"])
        self.word(0x13DC8, 7)
        for off in (0x11084, 0x1712B, 0x16E85, 0x13AD0, 0x13DC9):
            self.data[off] ^= 4
            self.assertIsNone(read_ram(self.data)["boss"])
            self.data[off] ^= 4

    def test_solo_last_hall_early_pair_requires_both_full_hud_drawings(self):
        self.player()
        self.word(0x13AD0, 0x0806)
        self.word(0x13DC8, 6)
        self.data[0x11082] = self.data[0x11250] = self.data[0x17100] = 2
        self.draw(0x16E80, 29, 60, 128, 82, 13, 0x191234, 155)
        self.draw(0x16EE4, 239, 85, 144, 96, 14, 0x1F4567, 181)
        self.data[0x1712B], self.data[0x17135] = 0x1E, 0x21
        self.assertIsNone(read_ram(self.data)["observed_final_pair"])
        for addr, origin, hp in ((0x11082, 0x905A2C, 704), (0x11250, 0x90582C, 697)):
            self.word(addr + 0x1CA, 0x0202)
            self.word(addr + 0x1CC, hp)
            self.data[addr + 2] = (hp - 352) % 8
            self.number(addr + 6, origin + (hp - 352) // 8 * 4)
        state = read_ram(self.data)
        pair = state["observed_final_pair"]
        self.assertEqual((pair["lower"]["name"], pair["lower"]["hp_pixels"]), ("孙权", 704))
        self.assertEqual((pair["upper"]["name"], pair["upper"]["hp_pixels"]), ("曹操", 697))
        self.assertIsNone(state["boss"])
        self.assertIsNone(state["second_boss"])
        self.assertFalse(any(e["is_boss"] for e in state["enemies"]))
        for offset in (0x13AD0, 0x13AD1, 0x13DC9, 0x17100, 0x16E85, 0x1712B, 0x16EE9,
                       0x17135, 0x11082, 0x11250, 0x11084, 0x11252, 0x1124D, 0x1141B,
                       0x1124F, 0x1141D, 0x13DDA + 0x406):
            self.data[offset] ^= 8
            self.assertIsNone(read_ram(self.data)["observed_final_pair"], hex(offset))
            self.data[offset] ^= 8
        self.word(0x13DC8, 7)
        state = read_ram(self.data)
        self.assertIsNone(state["observed_final_pair"])
        self.assertEqual((state["boss"]["name"], state["second_boss"]["name"]), ("孙权", "曹操"))

    def test_last_hall_keeps_sun_and_cao_separate(self):
        self.player()
        self.word(0x13AD0, 0x0806)
        self.word(0x13DC8, 9)
        self.boss(255)
        self.word(0x1124C, 0x0201)
        self.data[0x17100] = self.data[0x11250] = 2
        self.word(0x1141A, 0x0202)
        self.word(0x1141C, 588)
        self.data[0x11252] = 4
        self.number(0x11256, 0x90582C + 116)
        self.draw(0x16E80, 29, 60, 128, 82, 13, 0x1B1234, 155)
        self.draw(0x16EE4, 239, 85, 144, 96, 14, 0x1F4567, 181)
        self.data[0x1712B], self.data[0x17135] = 0x1E, 0x21
        s = read_ram(self.data)
        self.assertEqual(s["boss"], dict(name="孙权", slot=2, hp_pixels=255, hp_width=704))
        self.assertEqual(s["second_boss"], dict(name="曹操", slot=3, hp_pixels=588, hp_width=704))
        for stage in (8, 10, 15, 16, 17):
            self.word(0x13DC8, stage)
            state = read_ram(self.data)
            self.assertEqual((state["boss"]["hp_pixels"], state["second_boss"]["hp_pixels"]), (255, 588))
        self.word(0x13DC8, 9)
        for off, key in ((0x1712B, "boss"), (0x16E85, "boss"), (0x11084, "boss"),
                         (0x17135, "second_boss"), (0x16EE9, "second_boss"), (0x11252, "second_boss")):
            self.data[off] ^= 8
            self.assertIsNone(read_ram(self.data)[key])
            self.data[off] ^= 8
        self.word(0x13DC8, 10)
        self.word(0x1141A, 0x0201)
        self.word(0x1141C, 0)
        self.data[0x11252] = 0
        self.number(0x11256, 0x90572C)
        self.assertEqual(read_ram(self.data)["second_boss"]["hp_pixels"], 0)
        self.data[0x17100], self.data[0x11082] = 1, 0
        self.assertIsNone(read_ram(self.data)["boss"])
        self.assertEqual(read_ram(self.data)["second_boss"]["name"], "曹操")
        self.word(0x13DC8, 17)
        self.assertIsNone(read_ram(self.data)["boss"])
        self.assertEqual(read_ram(self.data)["second_boss"]["name"], "曹操")
        self.data[0x11082] = 2
        self.word(0x13DC8, 11)
        self.data[0x17100], self.data[0x11250] = 1, 0
        self.assertEqual(read_ram(self.data)["boss"]["name"], "孙权")
        self.assertIsNone(read_ram(self.data)["second_boss"])
        for section in (8, 12):
            self.word(0x13DC8, section)
            self.assertIsNone(read_ram(self.data)["boss"])

    def test_lu_bu_and_true_lu_bu_require_the_correct_draw_slot_and_four_strips(self):
        self.player()
        self.boss()
        for phase, section, pos, shadow, pal, label in (
                (5, 11, 0x16E80, 0x1712B, 13, "吕布"), (8, 9, 0x16F48, 0x1713F, 15, "真吕布")):
            self.word(0x13AD0, (phase << 8) + 6)
            self.word(0x13DC8, section)
            self.draw(pos, 170, 86, 160, 105, pal, 0x3C302A, 174)
            self.data[shadow] = 0x3E
            for strip in (1, 2, 3, 4):
                self.word(0x1124C, 0x0400 + strip)
                hp = (strip-1)*352 + 307
                self.word(0x1124E, hp)
                self.number(0x11088, (0x90592C if strip % 2 else 0x905A2C) + 152)
                t = read_ram(self.data)
                self.assertEqual(t["boss"], dict(name=label, hp_pixels=hp, hp_width=1408, slot=pal-11))
                self.assertIsNone(t["second_boss"])
                for offset in (0x13AD0, pos+5, shadow, 0x11084, 0x1124C, 0x11250, 0x17100):
                    self.data[offset] ^= 8
                    self.assertIsNone(read_ram(self.data)["boss"], offset)
                    self.data[offset] ^= 8
            self.word(0x13DC8, 5)
            self.assertIsNone(read_ram(self.data)["boss"])
            self.data[shadow] = 0

    def test_crane_medallion_is_a_route_decision(self):
        self.player()
        self.word(0x13AD0, 0x0806)
        self.draw(0x17574, 9, 178, 48, 15, 7, 0x5E1AD1, 200)
        for section in (6, 7, 8):
            self.word(0x13DC8, section)
            medals = [d for d in read_ram(self.data)["drops"] if d["kind"] == "rematch_medallion"]
            if section == 6:
                self.assertEqual(medals, [])
            else:
                self.assertEqual([(d["item_id"], d["center_x"]) for d in medals], [(None, 33)])
        for offset in (0x13AD0, 0x13AD1, 0x13DC9, 0x17578):
            self.data[offset] ^= 1
            self.assertFalse(any(row["kind"] == "rematch_medallion" for row in read_ram(self.data)["drops"]))
            self.data[offset] ^= 1

    def test_c_mode_armor_left_edge_needs_shadow_and_palette(self):
        self.player()
        self.draw(0x1754C, 61, 160, 48, 15, 7, 0x5E019B, 186)
        self.draw(0x17538, 104, 162, 48, 14, 7, 0x5E01CC, 186)
        self.assertFalse(read_ram(self.data)["drops"])
        self.draw(0x1754C-0x320, 61, 170, 48, 8, 8, 0x60597C)
        self.draw(0x17538-0x320, 104, 170, 48, 8, 8, 0x605998)
        self.assertEqual([(d["item_id"], d["kind"], d["lane_y"]) for d in read_ram(self.data)["drops"]],
                         [("0x026F", "equipment", 170), ("0x0271", "equipment", 170)])

    def test_manual_boss_selection_changes_leftmost_drops(self):
        self.player()
        for slot, x, color in ((0x17538, 70, 6), (0x1754C, 117, 7)):
            shape = 0x5E0228 if color == 6 else 0x5E02A2
            self.draw(slot, x, 160, 48, 19, color, shape, 186)
            self.draw(slot-0x320, x, 170, 48, 8, 8, 0x60597C)
        self.assertEqual([d["item_id"] for d in read_ram(self.data)["drops"]], ["0x0272", "0x0274"])

    def test_c_mode_shared_icons_and_colors(self):
        self.player()
        for i, (pal, shape, height) in enumerate(((5, 0x5E0265, 19), (6, 0x5E0265, 19),
                                                  (5, 0x5E02A2, 19), (7, 0x5E02A2, 19),
                                                  (7, 0x5E0167, 16), (7, 0x5E01FA, 14),
                                                  (6, 0x5E0228, 19))):
            self.draw(0x17560+10*i, 30+50*i, 165, 48, height, pal, shape, 186)
        self.assertEqual([d["item_id"] for d in read_ram(self.data)["drops"]],
                         ["0x0279", "0x0273", "0x027A", "0x0274", "0x026E", "0x0270", "0x0272"])

    def test_c_mode_armor_panel_rejects_similar_robe(self):
        self.player(2)
        self.word(0x115F8, 0x0102)
        self.data[0x11664] = 1
        self.number(0x11642, 0x02740100)
        self.draw(0x1166A, 275, 133, 32, 18, 7, 0x56475E)
        self.assertEqual(read_ram(self.data)["players"][2]["panel_slots"][0]["id"], "0x0274")
        self.number(0x11642, 0x027A0100)
        self.assertFalse(read_ram(self.data)["players"][2]["panel_slots"])

    def test_crane_books_and_armor_identities(self):
        self.player()
        for i, (pal, shape, width, height) in enumerate((
                (6, 0x5E041D, 32, 14), (6, 0x5E043D, 32, 14),
                (7, 0x5E0136, 48, 15), (5, 0x5E02A2, 48, 19))):
            self.draw(0x17560 + 10*i, 50 + i*65, 157, width, height, pal, shape, 176)
        self.assertEqual({d["item_id"]: d["kind"] for d in read_ram(self.data)["drops"]},
                         {"0x0228": "inventory", "0x0229": "inventory",
                          "0x026D": "equipment", "0x027A": "equipment"})

    def test_second_crane_book_matches_selected_slot(self):
        self.player(2)
        self.word(0x115F8, 0x0100)
        self.data[0x11662] = 1
        self.number(0x11602, 0x02290100)
        self.draw(0x1166A, 265, 84, 32, 18, 6, 0x564916)
        self.draw(0x11708, 426, 8, 32, 16, 6, 0x56337E)
        self.draw(0x11712, 428, 0, 16, 8, 5, 0x564EE6)
        p = read_ram(self.data)["players"][2]
        self.assertEqual(p["hud_item_id"], "0x0229")
        self.assertEqual(p["panel_slots"][0]["id"], "0x0229")
        self.number(0x11602, 0x02280100)
        p = read_ram(self.data)["players"][2]
        self.assertIsNone(p["hud_item_id"])
        self.assertFalse(p["panel_slots"])

    def test_final_box_reward_requires_visible_shape(self):
        self.player()
        self.draw(0x17560, 283, 194, 32, 14, 7, 0x587AD1, 205)
        item = read_ram(self.data)["drops"][0]
        self.assertEqual((item["kind"], item["observed_score"]), ("score", 300000))

    def test_four_player_first_boss_has_one_and_a_half_rows(self):
        for seat in range(1, 5):
            self.player(seat)
        self.boss(352)
        self.word(0x1124C, 0x0202)
        self.word(0x1124E, 401)
        self.number(0x11088, 0x905544)
        self.data[0x11084] = 1
        self.draw(0x16E1C, 275, 129, 160, 90, 12, 0x28D6AC, 214)
        self.assertEqual(read_ram(self.data)["boss"],
                         {"name": "夏侯惇", "hp_pixels": 401, "hp_width": 528, "slot": 1})
        self.word(0x1124E, 529)
        self.number(0x11088, 0x905584)
        self.assertIsNone(read_ram(self.data)["boss"])
        self.word(0x1124C, 0x0201)
        self.word(0x1124E, 339)
        self.number(0x11088, 0x9054D4)
        self.data[0x11084] = 3
        self.assertEqual(read_ram(self.data)["boss"]["hp_pixels"], 339)
        self.data[0x13DDA + 3*0x406] = 0
        self.word(0x1124C, 0x0202)
        self.word(0x1124E, 375)
        self.number(0x11088, 0x905534)
        self.data[0x11084] = 7
        self.assertEqual(read_ram(self.data)["boss"]["hp_pixels"], 375)
        self.data[0x13DDA + 2*0x406] = 0
        self.assertIsNone(read_ram(self.data)["boss"])

    def test_boss_panel_moves_with_third_player(self):
        self.boss(308)
        self.number(0x11088, 0x9054C4)
        self.assertIsNone(read_ram(self.data)["boss"])
        self.player(3)
        self.assertEqual(read_ram(self.data)["boss"]["hp_pixels"], 308)

    def test_cli_uses_only_supplied_snapshot(self):
        self.player()
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"synthetic.ram"
            path.write_bytes(self.data)
            out=io.StringIO()
            with contextlib.redirect_stdout(out):
                main([str(path),"--sprites"])
            val=json.loads(out.getvalue())
            self.assertEqual(val["players"]["1"]["score"],65600)
            self.assertEqual(len(val["sprites"]),1)
            self.assertNotIn("seat_candidates",val)
            self.assertEqual(path.read_bytes(),self.data)


class Pixels(unittest.TestCase):
    def setUp(self):
        self.image=bytearray(448*224*4)

    def strip(self,x,y,n,rgb):
        start=(448*y+x)*4
        self.image[start:start+n*4]=(rgb.to_bytes(3,"little")+b"\xff")*n

    def test_bgrx(self):
        self.strip(37,18,96,0xFFE700)
        self.strip(37,22,96,0xBD7310)
        self.strip(41,19,48,0x7BEF00)
        self.strip(41,21,48,0x529C00)
        self.strip(92,12,74,0xFFE700)
        self.strip(91,15,76,0xBD7310)
        self.strip(97,13,54,0x00C6FF)
        self.strip(97,14,54,0x0008FF)
        hud=read_hud(self.image)
        self.assertEqual(hud["players"],{1:{"hp_pixels":48,"hp_width":88,"gauge_pixels":54}})
        self.strip(44,19,1,0)
        self.assertIsNone(read_hud(self.image)["players"][1]["hp_pixels"])
        self.strip(37,18,1,0)
        self.assertFalse(read_hud(self.image)["players"])

    def test_full_gauge_can_flash_red_and_white(self):
        self.strip(277, 18, 96, 0xFFE700)
        self.strip(277, 22, 96, 0xBD7310)
        self.strip(332, 12, 74, 0xFFE700)
        self.strip(331, 15, 76, 0xBD7310)
        self.strip(337, 13, 64, 0xFFDEFF)
        self.strip(337, 14, 64, 0xFF0000)
        self.assertEqual(read_hud(self.image)["players"][2]["gauge_pixels"], 64)
        self.strip(337, 14, 1, 0)
        self.assertNotEqual(read_hud(self.image)["players"][2]["gauge_pixels"], 64)

    def test_lower_row_seats_have_inverted_gauge_borders(self):
        for offset, width, hp, gauge in ((0, 88, 88, 24), (240, 96, 76, 32)):
            self.strip(37+offset, 202, width+8, 0xF7DE00)
            self.strip(37+offset, 206, width+8, 0xB56B08)
            self.strip(41+offset, 203, hp, 0x73E700)
            self.strip(41+offset, 205, hp, 0x4A9400)
            self.strip(91+offset, 208, 76, 0xB56B08)
            self.strip(92+offset, 211, 74, 0xF7DE00)
            self.strip(97+offset, 209, gauge, 0x0000F7)
            self.strip(97+offset, 210, gauge, 0x00BDF7)
        hud = read_hud(self.image)
        self.assertEqual(hud["players"], {
            3: {"hp_pixels": 88, "hp_width": 88, "gauge_pixels": 24},
            4: {"hp_pixels": 76, "hp_width": 96, "gauge_pixels": 32},
        })
        self.assertIsNone(hud["boss"])
        self.assertIsNone(hud["second_boss"])

    def test_visible_hit_counts_are_optional_and_need_both_parts(self):
        # Abstract stripes with the expected counts, no game image or font.
        self.assertEqual(read_screen_hits(self.image), [])
        x, y = 120, 68
        for j, width in enumerate((6, 2, 2, 3, 4, 5, 5, 4, 2, 2, 7)):
            self.strip(x, y+j, width, 0xFFFFFF)
        self.assertFalse(read_screen_hits(self.image))
        self.strip(x+12, y+2, 6, 0xFFFFFF)
        self.strip(x+24, y+2, 6, 0xFFFFFF)
        for j, width in enumerate((6, 6, 10, 5, 5, 9, 6, 8)):
            self.strip(x+12, y+j+3, width, 0xFFFFFF)
        self.assertEqual(read_screen_hits(self.image), [{"xy": [x, y], "value": 3}])
        self.strip(x, y, 1, 0)
        self.assertFalse(read_screen_hits(self.image))
        with self.assertRaises(ValueError):
            read_screen_hits(bytes(8))

    def test_visible_two_digit_counts_and_obscured_leading_digit(self):
        # Generated horizontal bars reproduce aggregate counts only.
        x, y = 100, 50
        for j, width in enumerate((6, 2, 2, 4, 4, 4, 3, 2, 3, 2, 6)):
            self.strip(x, y+j, width, 0xFFFFFF)
        self.strip(x+12, y+2, 6, 0xFFFFFF)
        self.strip(x+24, y+2, 6, 0xFFFFFF)
        for j, width in enumerate((6, 6, 10, 5, 5, 9, 6, 8)):
            self.strip(x+12, y+j+3, width, 0xFFFFFF)
        self.assertFalse(read_screen_hits(self.image))
        for j, width in enumerate((3, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2)):
            self.strip(x-12, y+j, width, 0xFFFFFF)
        self.assertEqual(read_screen_hits(self.image), [{"xy": [88, y], "value": 10}])
        self.strip(x-12, y, 2, 0)
        self.assertFalse(read_screen_hits(self.image))

    def test_visible_three_digits_with_a_middle_zero(self):
        x, y = 100, 50
        for j, width in enumerate((6, 2, 2, 4, 4, 4, 3, 2, 3, 2, 6)):
            for col in (x, x-12):
                self.strip(col, y+j, width, 0xFFFFFF)
        self.strip(x+12, y+2, 6, 0xFFFFFF)
        self.strip(x+24, y+2, 6, 0xFFFFFF)
        for j, width in enumerate((6, 6, 10, 5, 5, 9, 6, 8)):
            self.strip(x+12, y+j+3, width, 0xFFFFFF)
        self.assertFalse(read_screen_hits(self.image))
        for j, width in enumerate((3, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2)):
            self.strip(x-24, y+j, width, 0xFFFFFF)
        self.assertEqual(read_screen_hits(self.image), [{"xy": [76, y], "value": 100}])
        self.strip(x-24, y, 2, 0)
        self.assertFalse(read_screen_hits(self.image))

    def test_visible_23_with_an_overlapping_light_edge(self):
        # The extra pixels touch the tens column and the edge of the letters.
        x, y = 100, 70
        for j, width in enumerate((6, 3, 3, 4, 4, 3, 4, 3, 2, 2, 9)):
            self.strip(x, y+j, width, 0xFFFFFF)
        for j, width in enumerate((6, 2, 2, 3, 4, 5, 5, 4, 2, 2, 7)):
            self.strip(x+12, y+j, width, 0xFFFFFF)
        self.strip(x+24, y+2, 6, 0xFFFFFF)
        self.strip(x+36, y+2, 6, 0xFFFFFF)
        for j, width in enumerate((6, 6, 10, 5, 5, 9, 6, 13)):
            self.strip(x+24, y+j+3, width, 0xFFFFFF)
        self.assertEqual(read_screen_hits(self.image), [{"xy": [x, y], "value": 23}])
        self.strip(x, y, 3, 0)
        self.assertFalse(read_screen_hits(self.image))

    def test_dimmer_rooftop_palette(self):
        for y, rgb, x, width in (
            (18, 0xF7DE00, 37, 96), (22, 0xB56B08, 37, 96),
            (19, 0x73E700, 41, 51), (21, 0x4A9400, 41, 51),
            (12, 0xF7DE00, 92, 74), (15, 0xB56B08, 91, 76),
            (13, 0x00BDF7, 97, 16), (14, 0x0000F7, 97, 16),
        ):
            self.strip(x, y, width, rgb)
        p = read_hud(self.image)["players"][1]
        self.assertEqual((p["hp_pixels"], p["gauge_pixels"]), (51, 16))

    def test_boss_orange_and_ground_flame_are_independent(self):
        state = {"enemies": [{"xywh": [55, 50, 64, 32], "is_boss": True}],
                 "position_suspended": False}
        for y in range(50, 58):
            self.strip(55, y, 64, 0xCE4A00)
        first = read_visual_cues(state, self.image)
        self.assertEqual(first["flame_pixels"], 512)
        self.assertFalse(first["orange_cluster"])
        for y, rgb in enumerate((0xFF3100, 0xFF6300, 0xFF9C00, 0xFFCE00), 59):
            self.strip(55, y, 64, rgb)
        other = read_visual_cues(state, self.image)
        self.assertEqual(other["orange_pixels"], 256)
        self.assertEqual(other["flame_pixels"], 512)
        self.assertTrue(other["orange_cluster"])
        self.assertNotIn("blockable", other)

    def test_two_boss_bars_with_dimmer_palette(self):
        for y, length in ((202, 352), (210, 342)):
            self.strip(85, y, 360, 0xF7DE00)
            self.strip(85, y + 4, 360, 0xB56B08)
            self.strip(89, y + 1, length, 0xE70000)
            self.strip(89, y + 3, length, 0x940000)
        self.assertEqual(read_hud(self.image)["boss"], {"hp_pixels": 694, "hp_width": 704})
        self.strip(90, 210, 1, 0)
        self.assertIsNone(read_hud(self.image)["boss"])
        self.strip(90, 210, 1, 0xF7DE00)
        self.strip(90, 213, 1, 0)
        self.assertIsNone(read_hud(self.image)["boss"])

    def test_blue_boss_overlay_needs_two_full_red_rows_underneath(self):
        def draw(n):
            for y in (202, 210):
                self.strip(85, y, 360, 0xFFE700)
                self.strip(85, y + 4, 360, 0xBD7310)
                self.strip(89, y + 1, 352, 0xEF0000)
                self.strip(89, y + 3, 352, 0x9C0000)
            self.strip(89, 203, n, 0x8C8CFF)
            self.strip(89, 205, n, 0x6339AD)

        for n in (0, 1, 96, 259, 352):
            draw(n)
            self.assertEqual(read_hud(self.image)["boss"],
                             {"hp_pixels": 704 + n, "hp_width": 1056 if n else 704})
        for x, y in ((101, 205), (213, 203), (431, 213), (102, 214)):
            draw(96)
            self.strip(x, y, 1, 0)
            self.assertIsNone(read_hud(self.image)["boss"])

    def test_cave_blue_overlay_uses_dimmer_palette(self):
        for n in (352, 330, 26, 0):
            for y in (202, 210):
                self.strip(85, y, 360, 0xF7DE00)
                self.strip(85, y + 4, 360, 0xB56B08)
                self.strip(89, y + 1, 352, 0xE70000)
                self.strip(89, y + 3, 352, 0x940000)
            self.strip(89, 203, n, 0x8484F7)
            self.strip(89, 205, n, 0x5A31A5)
            self.assertEqual(read_hud(self.image)["boss"],
                             {"hp_pixels": 704 + n, "hp_width": 1056 if n else 704})
        self.strip(89, 203, 5, 0x8484F7)
        self.assertIsNone(read_hud(self.image)["boss"])

    def test_upper_red_panel_is_independent_of_the_two_lower_rows(self):
        for y, length in ((186, 341), (202, 30), (210, 0)):
            self.strip(85, y, 360, 0xFFE700)
            self.strip(85, y+4, 360, 0xBD7310)
            self.strip(89, y+1, length, 0xEF0000)
            self.strip(89, y+3, length, 0x9C0000)
        hud = read_hud(self.image)
        self.assertEqual(hud["second_boss"], {"hp_pixels": 341, "hp_width": 352})
        self.assertEqual(hud["boss"], {"hp_pixels": 30, "hp_width": 704})
        self.strip(94, 190, 1, 0)
        self.assertIsNone(read_hud(self.image)["second_boss"])
        self.assertEqual(read_hud(self.image)["boss"]["hp_pixels"], 30)

    def test_four_player_shifted_boss_panel(self):
        self.strip(277, 202, 104, 0xF7DE00)
        self.strip(277, 206, 104, 0xB56B08)
        for y, width, length in ((162, 360, 352), (170, 184, 49)):
            self.strip(85, y, width, 0xF7DE00)
            self.strip(85, y+4, width, 0xB56B08)
            self.strip(89, y+1, length, 0xE70000)
            self.strip(89, y+3, length, 0x940000)
        hud = read_hud(self.image)
        self.assertEqual(hud["boss"], {"hp_pixels": 401, "hp_width": 528})
        self.assertIsNone(hud["second_boss"])
        self.strip(260, 170, 1, 0)
        self.assertIsNone(read_hud(self.image)["boss"])

    def test_four_layers_and_upper_panel(self):
        for y in (186, 194, 202, 210):
            self.strip(85, y, 360, 0xFFE700)
            self.strip(85, y+4, 360, 0xBD7310)
            self.strip(89, y+1, 352, 0xEF0000)
            self.strip(89, y+3, 352, 0x9C0000)
        for y, n in ((187, 67), (203, 352), (211, 18)):
            self.strip(89, y, n, 0x8C8CFF)
            self.strip(89, y+2, n, 0x6339AD)
        hud = read_hud(self.image)
        self.assertEqual(hud["boss"], {"hp_pixels": 1074, "hp_width": 1408})
        self.assertEqual(hud["second_boss"], {"hp_pixels": 771, "hp_width": 1056})
        self.strip(440, 203, 1, 0xEF0000)
        self.strip(440, 205, 1, 0x9C0000)
        self.assertIsNone(read_hud(self.image)["boss"])
        self.strip(89, 203, 352, 0x8C8CFF)
        self.strip(89, 205, 352, 0x6339AD)
        self.strip(109, 213, 1, 0)
        self.assertIsNone(read_hud(self.image)["boss"])

    def test_red_bar_needs_borders(self):
        self.strip(89,203,307,0xEF0000)
        self.strip(89,205,307,0x9C0000)
        self.assertIsNone(read_hud(self.image)["boss"])
        self.strip(85,202,360,0xFFE700)
        self.strip(85,206,360,0xBD7310)
        self.assertEqual(read_hud(self.image)["boss"],{"hp_pixels":307,"hp_width":352})
        with self.assertRaises(ValueError):
            read_hud(self.image[:-4])


if __name__ == "__main__":
    unittest.main()
