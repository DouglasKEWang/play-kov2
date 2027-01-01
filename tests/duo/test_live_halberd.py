"""Safe one-tap swaps and independent checks for Blood Zhao Yun."""
import unittest

if __package__:
    from .live_halberd import HALBERD, SPEAR, Swap
    from .pgm import C, D, RIGHT
    from .test_live_tactics import scene, pack
else:
    from live_halberd import HALBERD, SPEAR, Swap
    from pgm import C, D, RIGHT
    from test_live_tactics import scene, pack


class SwapTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = scene(seat=2)
        self.s.update(chapter=5, chapter_signal=7, phase_byte=3, section_signal=4)
        self.hero = self.s["players"][2]
        self.hero["weapon_id_hint"] = SPEAR
        pack(self.hero, ("0x021B", 1), (HALBERD, 1))
        self.swap = Swap()

    def step(self, f, target=HALBERD, safe=True):
        return self.swap.poll(f, self.s, self.c, self.m, target, safe=safe)

    def panel(self, opened):
        self.hero.update(open_panel="items" if opened else None, panel_closed=not opened,
                         panel_slots=[dict(slot=2, id=HALBERD, direction=6, count=1)] if opened else [])
        self.s["pause_combat"] = opened

    def select(self):
        self.assertEqual(self.step(10), C)
        self.panel(True)
        self.assertEqual([self.step(f) for f in range(11, 24)], [0]*13)
        self.assertEqual([self.step(f) for f in range(24, 35)], [RIGHT]*11)
        pack(self.hero, ("0x021B", 1), (HALBERD, 1), selected=2)
        self.assertEqual([self.step(f) for f in range(35, 39)], [0]*4)
        self.assertEqual(self.step(39), C)
        self.panel(False)
        self.assertEqual([self.step(f) for f in range(40, 53)], [0]*13)

    def test_exchange_in_both_directions_despite_hidden_halberd_tip(self):
        self.m[37]["mode"] = 3
        self.assertIsNone(self.step(9))
        self.m[37]["mode"] = 2
        self.select()
        self.assertEqual(self.step(53), D)
        self.m[37]["mode"] = 6
        for f in range(54, 63):
            self.assertEqual(self.step(f), 0)
        self.hero["weapon_id_hint"] = None
        pack(self.hero, ("0x021B", 1), (SPEAR, 1), selected=2)
        self.assertFalse(Swap().holding(self.hero, HALBERD))
        for f in range(63, 85):
            self.assertEqual(self.step(f), 0)
        self.m[37]["mode"] = 2
        self.assertIsNone(self.step(85))
        self.assertTrue(self.swap.holding(self.hero, HALBERD))
        self.assertEqual(self.step(201, SPEAR), D)
        pack(self.hero, ("0x021B", 1), (HALBERD, 1), selected=2)
        for f in range(202, 234):
            self.assertEqual(self.step(f, SPEAR), 0)
        self.assertFalse(self.swap.holding(self.hero, SPEAR))
        self.hero["weapon_id_hint"] = SPEAR
        self.assertIsNone(self.step(234, SPEAR))
        self.assertTrue(self.swap.holding(self.hero, SPEAR))
        self.assertFalse(self.swap.active)
        self.assertEqual(self.swap.confirmed, SPEAR)

    def test_abort_stale_selection_without_drinking_water(self):
        self.select()
        pack(self.hero, ("0x021B", 1), (HALBERD, 1))
        self.assertEqual(self.step(53), 0)
        self.assertFalse(self.swap.active)
        self.assertTrue(self.swap.failed)
        self.assertIsNone(self.step(54))

    def test_close_on_approach_or_gap_and_never_commit(self):
        self.assertEqual(self.step(0), C)
        self.panel(True)
        self.assertEqual(self.step(5), C)
        self.panel(False)
        self.assertEqual(self.step(6), 0)
        self.assertFalse(self.swap.active)
        self.assertIsNone(self.step(100, safe=False))
        self.assertEqual(self.step(101), C)
        self.panel(True)
        self.assertEqual(self.step(102, safe=False), C)

    def test_reject_different_character_partial_inventory_and_plain_halberd(self):
        for different in (dict(character_id=2), dict(weapon_id_hint=None), dict(inventory_slot_count=3),
                          dict(open_panel="items"), dict(form_hint=True), dict(lives_with_current=0)):
            with self.subTest(different=different):
                self.s["players"][2] = dict(self.hero, **different)
                self.assertIsNone(self.step(0))
        self.s["players"][2] = self.hero
        pack(self.hero, ("0x023F", 1))
        self.assertIsNone(self.step(1))
        pack(self.hero, ("0x023F", 1), (HALBERD, 1))
        self.assertIsNone(self.step(2))

    def test_no_success_if_other_inventory_changes_or_input_was_ignored(self):
        self.select()
        self.assertEqual(self.step(53), D)
        self.hero["weapon_id_hint"] = None
        pack(self.hero, ("0x021B", 2), (SPEAR, 1), selected=2)
        self.assertEqual({self.step(f) for f in range(54, 111)}, {0})
        self.assertFalse(self.swap.active)
        self.assertIsNone(self.swap.confirmed)
        self.assertFalse(self.swap.holding(self.hero, HALBERD))

    def test_direct_use_requires_movement_and_unchanged_hand(self):
        pack(self.hero, (HALBERD, 1))
        self.m[37]["vertical_offset"] = -2
        self.assertIsNone(self.step(0))
        self.m[37]["vertical_offset"] = 0
        self.assertEqual(self.step(1), D)
        self.assertEqual({self.step(f) for f in range(2, 19)}, {0})
        self.assertIsNone(self.step(19))
        self.assertFalse(self.swap.active)
        self.assertIsNone(self.step(20))


if __name__ == "__main__":
    unittest.main()
