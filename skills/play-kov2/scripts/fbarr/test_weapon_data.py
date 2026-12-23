"""Offline tests for the fixed weapon table and M204 icon calibration."""
import unittest
from unittest.mock import Mock

if __package__:
    from . import kov2_state as st, pgm, weapon_data as wd
else:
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
        self.assertEqual(len(st._C_PICK), 19)
        for key, pal, icon, hi, ground in st._C_WEAPONS:
            code = f"0x02{key:02X}"
            self.assertIn(code, wd.reference())
            self.assertEqual(st.HUD_ICONS[pal, icon], code)
            self.assertEqual(st._C_PICK[pal, hi], code)
            if ground:
                self.assertEqual(st.BAG_DROPS[pal, *ground], code)
        self.assertEqual(st.BAG_DROPS[7, 0x5E0B5C, 80, 60], "0x023E")
        self.assertEqual(st.BAG_DROPS[5, 0x5E0B5C, 80, 60], "0x0259")
        self.assertNotIn((4, 0x5E0B5C, 80, 60), st.BAG_DROPS)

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


if __name__ == "__main__":
    unittest.main()
