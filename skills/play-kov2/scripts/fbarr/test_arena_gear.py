"""Synthetic C inventory and rendered descriptors. No saved observations required."""

from copy import deepcopy
from struct import pack, pack_into
import unittest

if __package__:
    from . import arena_gear as gear
else:
    import arena_gear as gear


def scene(portrait=5, model=0x387480, spare="0x0248", blade=None):
    player = dict(
        character_id=portrait,
        lives_with_current=1,
        position_valid=True,
        panel_closed=True,
        sprite_index=0,
        weapon_id_hint=None,
        inventory_slot_count=1,
        item_candidates=[dict(id=spare, slot=1, count=1)],
    )
    state = dict(players={1: player}, chapter_signal=8, pause_combat=False)
    role = gear.HEROES[portrait]
    combat = {36: dict(hp=128, form=role, role=role)}
    data = bytearray(0x20000)
    data[0x13AD1] = 8
    data[0x13DD4:0x13DD7] = bytes([2, 0, portrait])
    data[0x13DDA] = 128
    data[0x11534] = 1
    data[0xDB86:0xDB92] = pack(">IIHH", model, 0xA00000, 2, 0x200)
    if blade:
        width, shape = blade
        body = pack(">5H", 80, 98, 0x12, 0x8248, 4 * 512 + 69)
        tip = pack(">5H", 82, 100, shape >> 16, shape & 65535, width // 16 * 512 + 25)
        data[:20] = body + tip
        data[0x1574E:0x15762] = body + tip
        state["sprites"] = [[80, 98, 64, 69, 0, 0, 0x128248], [82, 100, width, 25, 0, 0, shape]]
    return data, state, combat


def dual_spare_scene(goods=None, *, portrait=5, model=0x387480):
    """Build a closed 1P bag and its corresponding live slot records."""
    data, state, combat = scene(portrait, model)
    if goods is None:
        goods = (
            (0x022C, 3),
            (0x0248, 1),
            (0x024C, 1),
            (0x021B, 4),
            (0x0236, 7),
            (0x021E, 2),
            (0x023A, 4),
            (0x0235, 3),
        )
    player = state["players"][1]
    player.update(
        open_panel=None, panel_slots=[], item_candidates=[], spent_seals=[], inventory_slot_count=len(goods)
    )
    data[0x11534] = len(goods)
    for i, (item, count) in enumerate(goods):
        pack_into(">HBB", data, 0x114D4 + i * 4, item, count, 0)
        group = "item_candidates" if count else "spent_seals"
        player[group].append(dict(slot=i + 1, id=f"0x{item:04X}", count=count))
    return data, state, combat


def hand(data, state, combat):
    return gear.enrich(bytes(data), state, combat)["players"][1].get("weapon_id_hint")


class TestSupplementaryGear(unittest.TestCase):
    def test_both_directions_require_spare_and_model(self):
        for i, old, starter, new, current in (
            (3, "0x0244", 0x386C80, "0x025D", 0x386D80),
            (12, "0x0244", 0x38B140, "0x025D", 0x38B240),
            (4, "0x0248", 0x3870C0, "0x0249", 0x387100),
            (13, "0x0248", 0x38B280, "0x0249", 0x38B2C0),
            (5, "0x0248", 0x387440, "0x024D", 0x387480),
            (7, "0x0251", 0x387A40, "0x0252", 0x387AC0),
            (16, "0x0251", 0x38B500, "0x0252", 0x38B580),
        ):
            with self.subTest(portrait=i):
                self.assertEqual(hand(*scene(i, starter, new)), old)
                self.assertEqual(hand(*scene(i, current, old)), new)
                self.assertIsNone(hand(*scene(i, current, "0x0254")))
                self.assertIsNone(hand(*scene(i, starter, old)))

    def test_shared_strategist_tag_requires_the_rendered_tip(self):
        for offset in range(12):
            sword = (80, 0x13ABFD + 129 * offset)
            fan = (48, 0x140B15 + 79 * offset)
            self.assertEqual(hand(*scene(14, 0x38B380, "0x024D", sword)), "0x0248")
            self.assertEqual(hand(*scene(14, 0x38B380, "0x0248", fan)), "0x024D")
            self.assertEqual(hand(*scene(14, 0x38B3C0, "0x0248", fan)), "0x024C")
            self.assertIsNone(hand(*scene(14, 0x38B380, "0x0248", sword)))
        self.assertIsNone(hand(*scene(14, 0x38B380)))

    def test_foreign_or_duplicated_tip_is_ambiguous(self):
        for issue in ("duplicate", "body", "shape", "reference"):
            data, state, combat = scene(14, 0x38B380, blade=(48, 0x140B15))
            if issue == "duplicate":
                state["sprites"].append(state["sprites"][1])
                data[20:30] = data[10:20]
            elif issue == "body":
                state["players"][1]["sprite_index"] = 1
            elif issue == "shape":
                state["sprites"][1][6] += 1
            else:
                data[0x15758] ^= 1
            self.assertIsNone(hand(data, state, combat))

    def test_only_one_seat_correct_mode_and_valid_bag(self):
        for offset in (0x13AD1, 0x13DD4, 0x13DD6, 0x13DDA, 0x141E0, 0x11534, 0xDB8A, 0xDB8E, 0xDB90):
            data, state, combat = scene()
            data[offset] ^= 1
            self.assertIs(gear.enrich(data, state, combat), state)
        for issue in ("length", "other", "count", "form", "pause", "panel"):
            data, state, combat = scene()
            player = state["players"][1]
            if issue == "length":
                data.pop()
            elif issue == "other":
                combat[37] = dict(hp=1)
            elif issue == "count":
                player["item_candidates"][0]["count"] = 2
            elif issue == "form":
                combat[36]["role"] = 30
            elif issue == "pause":
                state["pause_combat"] = True
            else:
                player["panel_closed"] = False
            self.assertIs(gear.enrich(data, state, combat), state)

    def test_ice_fan_with_sword_and_fire_fan_in_reserve(self):
        for hp in (1, 54, 127, 128):
            with self.subTest(hp=hp):
                args = dual_spare_scene()
                args[2][36]["hp"] = hp
                before = deepcopy(args)
                self.assertEqual(hand(*args), "0x024D")
                self.assertEqual(args, before)
        args = dual_spare_scene()
        args[1]["players"][1]["weapon_id_hint"] = "0x024C"
        self.assertIs(gear.enrich(*args), args[1])

    def test_fire_after_exchange_requires_ice_back_in_the_bag(self):
        data, state, combat = dual_spare_scene(
            ((0x022C, 3), (0x0248, 1), (0x024D, 1), (0x021B, 6)), model=0x3874C0
        )
        self.assertEqual(hand(data, state, combat), "0x024C")
        state["players"][1]["panel_closed"] = False
        self.assertIsNone(hand(data, state, combat))
        state["players"][1]["panel_closed"] = True
        data[0x114D4 + 4 * 2 + 2] = 2
        self.assertIsNone(hand(data, state, combat))
        self.assertIsNone(hand(*dual_spare_scene(((0x0248, 1), (0x024D, 1)), portrait=14, model=0x3874C0)))

    def test_two_spares_require_a_complete_matching_live_bag(self):
        data, state, combat = dual_spare_scene(((0x024C, 1), (0x022C, 2), (0x0248, 1)))
        # Stale bytes outside the declared three slots must be ignored.
        pack_into(">HBB", data, 0x114D4 + 12, 0x024D, 1, 0)
        self.assertEqual(hand(data, state, combat), "0x024D")
        data[0x11534] = 4
        self.assertIsNone(hand(data, state, combat))
        for i in (0, 1, 2, 7):
            for field in (0, 1, 2):
                with self.subTest(slot=i + 1, byte=field):
                    data, state, combat = dual_spare_scene()
                    data[0x114D4 + i * 4 + field] ^= 1
                    self.assertIsNone(hand(data, state, combat))
        data, state, combat = dual_spare_scene()
        state["players"][1]["item_candidates"][2]["slot"] = 2
        self.assertIsNone(hand(data, state, combat))

    def test_two_spares_do_not_generalize_to_other_loadouts(self):
        for goods in (
            ((0x0248, 2), (0x024C, 1)),
            ((0x0248, 1), (0x024C, 2)),
            ((0x0248, 1), (0x024D, 1)),
            ((0x0248, 1), (0x0261, 1)),
            ((0x0248, 1), (0x024C, 1), (0x0262, 1)),
            ((0x0248, 1), (0x024C, 1), (0x0231, 0)),
        ):
            with self.subTest(goods=goods):
                self.assertIsNone(hand(*dual_spare_scene(goods)))
        for portrait, model in ((5, 0x387440), (5, 0x3874C0), (14, 0x387480), (14, 0x38B380)):
            with self.subTest(portrait=portrait, model=model):
                self.assertIsNone(hand(*dual_spare_scene(portrait=portrait, model=model)))
        for offset in (0x13DDA, 0xDB8A, 0xDB8E, 0xDB90):
            data, state, combat = dual_spare_scene()
            data[offset] ^= 1
            self.assertIsNone(hand(data, state, combat))

    def test_two_spares_require_a_confirmed_closed_panel(self):
        for field, value in (
            ("open_panel", "items"),
            ("open_panel", "armor"),
            ("open_panel", "unknown"),
            ("panel_closed", False),
            ("panel_closed", None),
            ("panel_slots", [{"slot": 1}]),
        ):
            with self.subTest(field=field, value=value):
                data, state, combat = dual_spare_scene()
                state["players"][1][field] = value
                self.assertIsNone(hand(data, state, combat))
        for flag in (1, 2, 255):
            data, state, combat = dual_spare_scene()
            data[0x114CA] = flag
            self.assertIsNone(hand(data, state, combat))

    def test_existing_hint_preserved_and_input_untouched(self):
        args = scene()
        before = deepcopy(args)
        self.assertEqual(hand(*args), "0x024D")
        self.assertEqual(args, before)
        args[1]["players"][1]["weapon_id_hint"] = "0x024C"
        self.assertIs(gear.enrich(*args), args[1])


if __name__ == "__main__":
    unittest.main()
