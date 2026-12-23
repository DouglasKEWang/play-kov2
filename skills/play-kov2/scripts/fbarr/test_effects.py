"""Read-only M204 effects. All samples below are synthetic counters."""
import struct
import unittest

if __package__:
    from .kov2_state import read_effects, read_ram
else:
    from kov2_state import read_effects, read_ram


class Effects(unittest.TestCase):
    def setUp(self):
        self.ram = bytearray(0x20000)

    def cast(self, stones, phase, status, marker=18):
        struct.pack_into(">8H", self.ram, 0x1100C, stones, 0, 0, 0, phase, 0, status, marker)
        return read_effects(self.ram)

    def test_duration_is_not_a_hit_flag(self):
        for left in (350, 243, 207, 9, 1):
            self.assertEqual(self.cast(left, left + 50, left + 50)["bagua"],
                             {"stone_ticks": left, "status_ticks": left + 50})
        self.assertEqual(read_ram(self.ram)["effects"], read_effects(memoryview(self.ram)))
        self.assertIsNone(read_ram(self.ram)["boss"])

    def test_no_false_launch_from_wind_or_tail(self):
        for state in ((40, 120, 180), (100, 110, 120), (41, 131, 161), (0, 50, 50, 0),
                      (0, 0, 37, 0), (1, 51, 51, 0), (351, 401, 401)):
            self.assertIsNone(self.cast(*state)["bagua"])
        self.assertEqual(self.cast(0, 50, 50, 0)["shared_status_ticks"], 50)
        self.assertIsNone(self.cast(0, 0, 0, 0)["shared_status_ticks"])
        self.assertIsNone(self.cast(0, 0, 65535, 0)["shared_status_ticks"])

    def test_clock_does_not_wrap_or_consume_another_spell(self):
        self.cast(207, 257, 257)
        self.assertEqual(self.ram[0x11018:0x1101A], b"\x01\x01")
        self.ram[0x11017] = 1
        self.assertIsNone(read_effects(self.ram)["bagua"])
        with self.assertRaises(ValueError):
            read_effects(bytes(32768))
        with self.assertRaises(TypeError):
            read_effects("")

    def test_items_require_flag_and_bounded_values(self):
        self.ram[0x10A1E:0x10A22] = bytes((25, 20, 23, 12))
        self.assertEqual(read_effects(self.ram)["artifact_counters"], {})
        self.ram[0x10A22] = 1
        self.assertEqual(read_effects(self.ram)["artifact_counters"],
                         {"0x0212": 25, "0x0215": 20, "0x0214": 23})
        self.ram[0x10A1E:0x10A22] = bytes((0, 26, 255, 1))
        self.assertEqual(read_effects(self.ram)["artifact_counters"], {})


if __name__ == "__main__":
    unittest.main()
