"""Shared defense must discard stale visual cues when a room changes."""
import unittest

if __package__:
    from .pgm import C, DOWN, RIGHT
    from .reactions import Defense
    from .test_live_chain import foot, scene
else:
    from pgm import C, DOWN, RIGHT
    from reactions import Defense
    from test_live_chain import foot, scene


class GuardRoomChange(unittest.TestCase):
    @staticmethod
    def warning(seat, marked):
        s, c, m, _, _ = scene(seat=seat, target=32 if marked else 58,
                              gap=15 if marked else 63)
        if marked:
            m[28] = foot(185, 160, 3, -178)
            s["sprites"].append([185, 144, 32, 19, 5, 0, 0x5E384F])
        else:
            m[28] = foot(233, 160, 3)
        return s, c, m

    def test_same_room_blink_and_cross_room_slot_reuse(self):
        for seat in range(1, 5):
            for marked, key in ((False, RIGHT | C), (True, DOWN)):
                for signal in (None, "chapter", "chapter_signal", "phase_byte"):
                    with self.subTest(seat=seat, marked=marked, signal=signal):
                        guard = Defense()
                        s, c, m = self.warning(seat, marked)
                        self.assertEqual(guard.poll(100, s, c, m), {seat: key})
                        s["enemies"] = []
                        if marked:
                            s["sprites"].pop()
                            m[28]["vertical_offset"] = -90
                        if signal:
                            s[signal] = 2
                        expected = {} if signal else {seat: key}
                        self.assertEqual(guard.poll(101, s, c, m), expected)
                        if signal:
                            self.assertEqual(guard.reasons, {})

    def test_new_room_can_issue_a_fresh_warning_immediately(self):
        guard = Defense()
        s, c, m = self.warning(4, False)
        self.assertEqual(guard.poll(100, s, c, m), {4: RIGHT | C})
        s, c, m = self.warning(3, True)
        s["phase_byte"] = 2
        self.assertEqual(guard.poll(101, s, c, m), {3: DOWN})


if __name__ == "__main__":
    unittest.main()
