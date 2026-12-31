"""Solo pickup decisions, inventory handoff, and priority for immediate danger."""
import unittest

if __package__:
    from . import solo_well, solo_xinye
    from .pgm import B, C, D
    from .solo_equip import WeaponSlot
    from .test_live_tactics import pack, scene
else:
    import solo_well
    import solo_xinye
    from pgm import B, C, D
    from solo_equip import WeaponSlot
    from test_live_tactics import pack, scene


FIRE, RED, WATER = "0x024C", "0x0262", "0x021B"
SPEAR, STAFF = "0x0254", "0x0255"


class WeaponSlotTest(unittest.TestCase):
    def setup_room(self, hero=5, hand=FIRE, target=RED):
        self.s, self.c, self.m = scene(who=hero)
        self.s.update(chapter=4, chapter_signal=4, phase_byte=18, section_signal=2,
                      enemies=[], timer_hint=40)
        del self.c[28], self.m[28]
        self.p = self.s["players"][1]
        self.p["weapon_id_hint"] = hand
        pack(self.p, (target, 1), (WATER, 2))
        self.gear = WeaponSlot()

    def key(self, f, **options):
        action = self.gear.decide(f, self.s, self.c, self.m, **options)
        return action[0] if action else None

    def start(self, **options):
        self.assertEqual([self.key(f, **options) for f in range(9)], [None] * 8 + [0])

    def test_switch_before_throw_and_verify_both_receipts(self):
        self.setup_room()
        self.start()
        self.assertEqual(self.key(9), D)
        self.assertEqual(self.key(10), 0)
        pack(self.p, (FIRE, 1), (WATER, 2))
        self.assertEqual(self.key(11), 0)
        self.assertIsNone(self.gear.swapped)
        self.p["weapon_id_hint"] = RED
        self.assertIsNone(self.key(12))
        self.assertEqual(self.gear.swapped, (12, RED))
        self.assertEqual([self.key(f) for f in range(13, 22)], [None] * 8 + [0])
        self.assertEqual(self.key(22), B | C)
        self.assertEqual(self.key(23), 0)
        self.assertIsNone(self.gear.discarded)
        pack(self.p, (WATER, 2))
        self.assertIsNone(self.key(24))
        self.assertEqual(self.gear.discarded, (24, FIRE))

    def test_sun_quan_recovers_full_b_moves_unless_on_a_staff_mission(self):
        for hero in (8, 17):
            self.setup_room(hero, STAFF, SPEAR)
            self.assertFalse(any(self.key(f, weapon_goal=STAFF) for f in range(30)))
            self.assertFalse(self.gear.tried)
            self.start()
            self.assertEqual(self.key(9), D)
            self.setup_room(hero, SPEAR, STAFF)
            self.assertFalse(any(self.key(f, weapon_goal=STAFF) for f in range(30)))
            self.assertFalse(self.gear.tried)

    def test_no_repeated_key_after_failed_receipt_or_ambiguous_hand(self):
        self.setup_room()
        self.assertEqual([v for i in range(110) if (v := self.key(i))], [D])
        self.assertIsNone(self.gear.swapped)
        self.assertIsNone(self.gear.discarded)
        for hand in (None, "0x023E", "0x0262"):
            self.setup_room(hand=hand)
            self.assertFalse(any(self.key(f) for f in range(15)))
            self.assertFalse(self.gear.tried)

    def test_slot_or_identity_change_danger_and_competing_action_cancel(self):
        for failure in ("qty", "low", "hp", "room", "busy", "enemy", "players", "gap", "timer"):
            with self.subTest(failure=failure):
                self.setup_room(hand=RED, target=FIRE)
                self.start()
                if failure == "qty":
                    pack(self.p, (FIRE, 1), (WATER, 1))
                if failure == "low":
                    self.p["weapon_id_hint"] = "0x0248"
                if failure == "hp":
                    self.c[36]["hp"] -= 1
                if failure == "room":
                    self.s["section_signal"] += 1
                if failure == "enemy":
                    self.s["enemies"] = [dict(slot=1)]
                if failure == "players":
                    self.s["players"][2] = {}
                if failure == "timer":
                    self.s["timer_hint"] = 6
                self.assertIsNone(self.key(13 if failure == "gap" else 9, busy=failure == "busy"))
                self.assertIsNone(self.gear.active)

    def test_no_second_spare_in_well_or_xinye(self):
        self.setup_room(hand="0x0248")
        pack(self.p)
        self.assertIn(FIRE, solo_well.objectives(self.p))
        for weapon in (FIRE, RED, "0x024D"):
            self.p["weapon_id_hint"] = weapon
            self.assertNotIn(FIRE, solo_well.objectives(self.p))
        self.p["weapon_id_hint"] = "0x0248"
        pack(self.p, (RED, 1))
        self.assertNotIn(FIRE, solo_well.objectives(self.p))
        self.assertIn(WATER, solo_well.objectives(self.p))
        self.setup_room(12, "0x0244", "0x025D")
        self.assertIsNone(solo_xinye._wanted(14, self.p, solo_xinye.BOW))
        pack(self.p)
        self.assertIsNone(solo_xinye._wanted(14, self.p))
        self.assertEqual(solo_xinye._wanted(14, self.p, solo_xinye.BOW), solo_xinye.BOW)

    def test_explicit_restricted_weapon_preserves_the_full_move_spare(self):
        for hero, old, goal in ((4, "0x0248", "0x024A"), (13, "0x0248", "0x024A"),
                                (12, "0x0244", "0x0246")):
            self.setup_room(hero, goal, old)
            self.assertFalse(any(self.key(f, weapon_goal=goal) for f in range(30)))
            self.assertFalse(self.gear.tried)
            self.start()
            self.assertEqual(self.key(9), D)


if __name__ == "__main__":
    unittest.main()
