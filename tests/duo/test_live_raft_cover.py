"""Two seats on the raft. Verify each item against its actual owner's inventory."""
import unittest

if __package__:
    from .live_pair_board import RaftEvasion
    from .test_live_mountain_ride import actor, foot, player, MountainCase
    from .pgm import A, C, D, DOWN, LEFT, RIGHT, UP
else:
    from live_pair_board import RaftEvasion
    from test_live_mountain_ride import actor, foot, player, MountainCase
    from pgm import A, C, D, DOWN, LEFT, RIGHT, UP


class RiverBank(MountainCase):
    def setUp(self):
        super().setUp()
        self.plan = RaftEvasion()
        self.s.update(phase_byte=4, section_signal=3)
        self.a.update(player("0x024D", "0x021C", 1), lives_with_current=2)
        self.b.update(player("0x0243", "0x022A", 3))
        self.c.update({36: actor(5, 32), 37: actor(13, 69)})
        self.m.update({36: foot(731, 198, 6), 37: foot(765, 198)})
        for k, x in enumerate((698, 764, 900), 28):
            self.c[k], self.m[k] = actor(63, 57), foot(x, 200, 1 if k == 30 else 8)

    def cleared(self, *, debit=True):
        self.assertEqual(self.tick((RIGHT, LEFT)), (RIGHT, D))
        if debit:
            self.b.update(player("0x0243", "0x022A", 2))
        for k in (28, 29, 30):
            self.c[k]["hp"] = 0
        self.assertEqual(self.tick((A, UP)), (A, 0))
        self.m[36]["mode"] = 2

    def test_gold_then_medicine_with_separate_confirmations(self):
        self.cleared()
        self.assertTrue(self.plan.cover.gold_spent)
        self.assertEqual(self.tick((A, LEFT)), (D, LEFT))
        self.a.update(inventory_slot_count=0, item_candidates=[])
        self.c[36]["hp"] = 62
        self.assertEqual(self.tick((A, RIGHT)), (0, RIGHT))
        self.assertIsNone(self.tick())

    def test_no_new_wheel_after_a_missed_debit(self):
        self.cleared(debit=False)
        for _ in range(40):
            order = self.tick()
            self.assertFalse(order and any(k & D for k in order))
        self.assertFalse(self.plan.cover.gold_spent)

    def test_one_incoming_and_one_still_down(self):
        self.m[30]["mode"] = 2
        self.assertIsNone(self.tick())
        self.m[30]["mode"] = 1
        self.m[29]["mode"] = 3
        self.assertIsNone(self.tick())
        self.m[29]["mode"] = 8
        self.assertIsNone(self.tick(busy=True))
        self.assertIsNone(self.tick((D, UP)))

    def test_skip_heal_near_a_threat_or_if_partner_is_weaker(self):
        self.cleared()
        self.c[29]["hp"] = 7
        self.assertIsNone(self.tick())
        self.c[29]["hp"] = 0
        self.c[37]["hp"] = 20
        self.assertIsNone(self.tick())
        self.assertFalse(self.plan.cover.medicine_tried)

    def test_close_medicine_wheel_when_the_next_wave_arrives(self):
        self.cleared()
        self.a.update(hud_item_id="0x022A")
        self.assertEqual(self.tick((A, UP)), (C, UP))
        self.a.update(open_panel="items", panel_closed=False)
        self.c[29]["hp"] = 7
        self.assertEqual(self.tick((A, RIGHT)), (C, RIGHT))
        self.assertIsNone(self.plan.cover.wheel)

    def test_axe_pincer_preserves_second_seat(self):
        self.c.update({28: actor(56, 80), 29: actor(56, 80)})
        self.c[30]["hp"] = 0
        self.m.update({28: foot(996, 170, 1), 29: foot(1354, 215),
                       36: foot(1121, 161), 37: foot(1203, 209)})
        self.m[29]["world_y"] = 160
        self.assertIsNone(self.tick())
        self.m[29]["world_y"] = 215
        for key in [DOWN]*3 + [LEFT | DOWN]*3 + [LEFT | A]*3:
            self.assertEqual(self.tick((LEFT, RIGHT)), (key, RIGHT))
        self.assertIsNone(self.tick())


if __name__ == "__main__":
    unittest.main()
