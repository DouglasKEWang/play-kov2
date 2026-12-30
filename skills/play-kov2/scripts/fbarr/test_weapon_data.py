"""Offline tests for the fixed weapon table and M204 icon calibration."""
import unittest
from unittest.mock import Mock, patch

if __package__:
    from . import halberd_lab as spear, kov2_state as st, pgm, weapon_data as wd, weapon_lab as lab
else:
    import halberd_lab as spear
    import weapon_lab as lab
    import kov2_state as st
    import pgm
    import weapon_data as wd


class Weapons(unittest.TestCase):
    def test_fixed_factors_only(self):
        host = Mock()
        raw = bytes(v for key, (_, scale, _) in wd.CATALOG.items() for v in (key, scale))
        host._command.return_value = raw
        actual = pgm.PGM.weapon_factors(host)
        host._command.assert_called_once_with(22, expected=60)
        self.assertEqual(actual, wd.reference())
        self.assertEqual(len(actual), 30)
        self.assertEqual(len(set(wd.BASE.values())), 8)
        self.assertEqual([actual[k] for k in ("0x023F", "0x025C", "0x0255")], [93, 73, 52])
        self.assertEqual({actual[wd.IDS[name]] for name in wd.BASE.values()}, {64})
        for bad in (raw[:-1], raw + b"\0", raw[2:4]+raw[0:2]+raw[4:], raw[:1]+b"\0"+raw[2:]):
            with self.assertRaises(ValueError):
                wd.decode(bad)
        host._command.side_effect = RuntimeError("command failed with code 99")
        with self.assertRaisesRegex(RuntimeError, "build.py"):
            pgm.PGM.weapon_factors(host)

    def test_pickup_and_both_icons_agree(self):
        self.assertEqual(len(st._SELECTED_WEAPONS), 21)
        for key, pal, icon, hi, ground in st._WEAPON_ART:
            code = f"0x02{key:02X}"
            self.assertIn(code, wd.reference())
            self.assertEqual(st.HUD_ICONS[pal, icon], code)
            self.assertEqual(st._SELECTED_WEAPONS[pal, hi], code)
            if ground:
                self.assertEqual(st.BAG_DROPS[pal, *ground], code)
        self.assertEqual(st.BAG_DROPS[7, 0x5E0B5C, 80, 60], "0x023E")
        self.assertEqual(st.BAG_DROPS[5, 0x5E0B5C, 80, 60], "0x0259")
        self.assertNotIn((4, 0x5E0B5C, 80, 60), st.BAG_DROPS)

    def test_joining_kongming_checks_both_halves_of_the_sword_exchange(self):
        import struct
        ram = bytearray(0x20000)
        ram[0x13AD1] = 3
        ram[0x11534 + 0x12E] = 1

        def hand(tag, spare, count=1):
            struct.pack_into(">IIHH", ram, 0xDB86 + 32, tag, 0xA00040, 2, 0x201)
            return st._weapon_id_hint(ram, 1, 5, [{"id": spare, "count": count}], {}, [])

        self.assertEqual(hand(0x387440, "0x024C"), "0x0248")
        self.assertEqual(hand(0x3874C0, "0x0248"), "0x024C")
        self.assertIsNone(hand(0x3870C0, "0x024C"))  # Ma Chao appearance
        self.assertIsNone(hand(0x3874C0, "0x0248", 2))
        self.assertIsNone(hand(0x387500, "0x024C"))
        ram[0x13AD1] = 4
        self.assertIsNone(hand(0x3874C0, "0x0248"))

    def test_twin_swords_require_both_slot_and_spare(self):
        import struct
        for seat, who, sword, twin in ((0, 4, 0x3870C0, 0x387180), (1, 13, 0x38B280, 0x38B300)):
            ram = bytearray(0x20000)
            ram[0x11534 + 0x12E * seat] = 1
            for held, wanted, spare in ((sword, "0x0248", "0x024B"), (twin, "0x024B", "0x0248")):
                struct.pack_into(">IIHH", ram, 0xDB86 + 32*seat, held, 0xA00000 + 64*seat, 2, 0x200 + seat)
                for item, expect in ((spare, wanted), (wanted, None), ("0x024A", None)):
                    self.assertEqual(st._weapon_id_hint(ram, seat, who, [{"id": item}], {}, []), expect)

    def test_gate_bow_needs_matching_seat_tag_and_spare(self):
        import struct
        for seat, hero, plain, poison in ((0, 3, 0x386C80, 0x386D40), (1, 12, 0x38B140, 0x38B180)):
            ram = bytearray(0x20000)
            for tag, want, spare in ((plain, "0x0244", "0x0245"), (poison, "0x0245", "0x0244")):
                struct.pack_into(">IIHH", ram, 0xDB86 + 32*seat, tag, 0xA00000 + 64*seat, 2, 0x200 + seat)
                for ids, expected in (([spare], want), ([want], None), ([spare, "0x025D"], None), ([], None)):
                    ram[0x11534 + 0x12E*seat] = len(ids)
                    items = [{"id": i} for i in ids]
                    self.assertEqual(st._weapon_id_hint(ram, seat, hero, items, {}, []), expected)
                    self.assertIsNone(st._weapon_id_hint(ram, seat, 15-hero, items, {}, []))

    def test_two_bow_palettes_identify_ground_hud_and_ring(self):
        for pal, code in ((4, "0x0245"), (7, "0x025D")):
            self.assertEqual(st.BAG_DROPS[pal, 0x5E1538, 112, 16], code)
            self.assertEqual(st.HUD_ICONS[pal, 0x562B32], code)
            self.assertEqual(st._SELECTED_WEAPONS[pal, 0x563FDE], code)
        self.assertNotIn((5, 0x563FDE), st._SELECTED_WEAPONS)

    def test_blade_slot_checks_palette_and_active_selection(self):
        # With the same blade shape, the palette must agree with the live bag.
        ram = bytearray(0x20000)
        ram[0x11534] = ram[0x114CA] = 1
        content = [dict(id="0x0259", slot=1, count=1)]
        for pal, visible in ((5, True), (7, False), (4, False)):
            row = [40, 85, 32, 18, pal, 0, 0x563EC6]
            queue = {bytes(10): 0}
            slots = st._panel_slots(bytes(ram), 0, "items", content, [], queue, [row])
            self.assertEqual(bool(slots), visible)
            if visible:
                self.assertTrue(slots[0]["selected"])
                self.assertEqual(st._panel(bytes(ram), 0, queue, [row]), "items")
        self.assertEqual(st._panel_slots(bytes(ram), 0, "items", content, [], {}, [row]), [])


class SwitchLab(unittest.TestCase):
    def test_c_matrix_is_exhaustive_for_both_forms(self):
        rows = [(h, k, wd.blocked(h, k)) for h in range(18) for k in wd.CHALLENGE[h % 9]]
        self.assertEqual(len(rows), 50)
        self.assertEqual(sum(len(x) for _, _, x in rows), 18)
        self.assertEqual(sum(len(wd.MOVES) for _ in rows), 250)
        self.assertEqual(len({k for _, k, _ in rows}), 24)
        damage = {**lab.WALL, **lab.BLADES, **lab.PAIRED}
        self.assertEqual(set(damage), set(range(18)))
        self.assertEqual(sum(map(len, damage.values())), 50)
        for hero, items in damage.items():
            self.assertEqual(set(items), set(wd.CHALLENGE[hero % 9]))
        for hero, key, missing in rows:
            self.assertEqual(tuple(m for m in wd.MOVES if m in missing), missing)
            self.assertEqual(wd.BASE[st.CHARACTERS[hero % 9]], wd.CATALOG[wd.CHALLENGE[hero % 9][0]][0])
        for hero in (4, 13):
            self.assertEqual(wd.blocked(hero, 0x4B), ())
        self.assertIsNone(wd.blocked(5, 0x4B))
        self.assertEqual(wd.blocked(12, 0x45), ("236",))
        self.assertEqual(wd.blocked(3, 0x45), ())
        for k in (0x61, 0x62):
            self.assertEqual(wd.blocked(5, k), ())
        self.assertEqual(wd.blocked(14, 0x62), ())
        self.assertIsNone(wd.blocked(14, 0x61))
        self.assertIsNone(wd.blocked(2, 0x5C))
        self.assertEqual(wd.blocked(11, 0x5C), ("236", "46", "28"))
        self.assertEqual(wd.blocked(11, 0x3F), wd.blocked(11, 0x5C))
        for bad in (-1, 18, True, "2"):
            with self.assertRaises(ValueError):
                wd.blocked(bad, 0x43)

    def test_overlapping_drawing_needs_two_matching_records(self):
        ram = bytearray(0x20000)
        desc = bytes(range(10))
        players = {1: dict(character_id=3), 2: dict(character_id=12)}
        places = (0x175CE, 0x175EC)
        for pos in (0, 10, *places):
            ram[pos:pos+10] = desc
        rows = [[24, 188, 112, 16, 4, 0, 0x5E15AC]] * 2
        depths = dict.fromkeys(places, 216)
        data = bytes(ram)

        def check():
            return st._overlapping_weapons(data, rows, players, {desc: None}, depths, 16)
        self.assertEqual(check(), [dict(item_id="0x0246", center_x=80, lane_y=200)])
        players[2]["character_id"] = 13
        self.assertEqual(check(), [])
        players[2]["character_id"] = 12
        depths[places[0]] = 215
        self.assertEqual(check(), [])
        depths[places[0]] = 216
        rows.pop()
        self.assertEqual(check(), [])

    def test_ordinary_and_hidden_c_pairs_cover_all_16_upgrades(self):
        self.assertEqual(sorted(p[0] for p in lab.PAIRS), list(range(9)))
        self.assertEqual({v for weapons in wd.CHALLENGE.values() for v in weapons[1:]}, set(lab.PAIR_WALK))
        self.assertEqual(len(lab.PAIR_WALK), 16)
        for dx, dy in lab.PAIR_WALK.values():
            self.assertEqual(len(lab.path(dx, dy)), 80)
            self.assertEqual(len(lab.path(dx-2, dy-4)), 80)

    def test_opposite_facing_and_air(self):
        self.assertEqual(lab.commands("236"), [(4, 8), (4, 40), (4, 160)])
        self.assertEqual(lab.commands("236", left=True), [(4, 8), (4, 24), (4, 144)])
        self.assertEqual(lab.commands("41236", left=True), [(4, 32), (4, 40), (4, 8), (4, 24), (4, 144)])
        self.assertEqual(lab.commands("236", air=True), [(4, 128), (5, 0)] + lab.commands("236"))
        for move in ("", "842", "28"):
            with self.assertRaises(ValueError):
                lab.commands(move, air=True)

    def test_hits_are_distinct_from_taps_and_adjacent_hits(self):
        game = Mock()
        game.frame = 100
        states = iter((704, 694, 678, 678, 678))

        def step(n, a, b):
            self.assertEqual((n, a, b), (1, 0, pgm.A if game.frame < 104 else 0))
            game.frame += 1

        def combat():
            return {28: dict(role=24, hp=next(states)), 29: dict(role=64, hp=600 - game.frame)}

        game.step.side_effect = step
        game.combat.side_effect = combat
        row = lab.hit_log(game, 2, (0,), 105)
        self.assertEqual(row, dict(start=100, taps=1, damage=26, events=[(102, 10), (103, 16)]))
        game.combat.side_effect = lambda: {28: dict(role=64, hp=704)}
        with self.assertRaises(RuntimeError):
            lab.hit_log(game, 2, (), 106)

    def test_bear_reaches_the_same_fork_with_normal_controls(self):
        def length(rows):
            for n, *keys in rows:
                self.assertGreater(n, 0)
                self.assertLessEqual(len(keys), 2)
                for value in keys:
                    self.assertEqual(pgm.keymask(value) & (pgm.COIN | pgm.START), 0)
            return sum(step[0] for step in rows)

        self.assertEqual(spear.FORK + length(spear.PICKUP), 184463)
        self.assertEqual(length(spear.BEAR) + 184595, 185326)
        self.assertEqual(length(spear.BUILD) + 185456, 188975)
        for key, hp in spear.HP.items():
            self.assertEqual(length(spear.equip(key, 132)), 132)
            self.assertEqual(length(spear.equip(key, 151)), 151)
            self.assertEqual(len(hp), 4)
            self.assertEqual(hp, sorted(set(hp), reverse=True))
        self.assertEqual(spear.equip(spear.SPEAR, 132)[6], (4, "", ""))
        for key in (spear.FIRE, spear.ORDINARY):
            self.assertEqual(spear.equip(key, 132)[6], (4, "", "d"))
        with self.assertRaises(ValueError):
            spear.equip(0x44, 151)

    def test_bag_must_contain_the_other_two_weapons(self):
        game = Mock()
        game.frame = 184595
        hud = dict(character_id=11, open_panel=None, weapon_id_hint=None,
                   item_candidates=[{"id": "0x0243"}, {"id": "0x023F"}])
        with patch.object(spear, "player", return_value=hud):
            spear.check_bag(game, spear.FIRE)
            with self.assertRaises(RuntimeError):
                spear.check_bag(game, spear.ORDINARY)
            hud["weapon_id_hint"] = "0x0243"
            with self.assertRaises(RuntimeError):
                spear.check_bag(game, spear.FIRE)
            hud["weapon_id_hint"] = None
            hud["item_candidates"].pop()
            with self.assertRaises(RuntimeError):
                spear.check_bag(game, spear.FIRE)


if __name__ == "__main__":
    unittest.main()
