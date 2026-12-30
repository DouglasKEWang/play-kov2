"""Dry Wu courtyard. Verify the formation, wheel receipts and response to moving targets."""
import unittest

if __package__:
    from .live_seal_kings import CAO_REN_SEAL, DRAGON, FIRE, SAILORS, WATER, SealKings
    from .pgm import C, D, DOWN, LEFT, UP
    from .test_live_tactics import body, pack
    from .test_live_twin_kings import entry
else:
    from live_seal_kings import CAO_REN_SEAL, DRAGON, FIRE, SAILORS, WATER, SealKings
    from pgm import C, D, DOWN, LEFT, UP
    from test_live_tactics import body, pack
    from test_live_twin_kings import entry


def courtyard():
    s, c, m = entry()
    s["camera"] = {"x": 1160, "y": 0}
    first, second = s["players"][1], s["players"][2]
    pack(first, ("0x022A", 2), (SAILORS, 2), (CAO_REN_SEAL, 2))
    pack(second, ("0x022C", 3), (FIRE, 3), (SAILORS, 1))
    m[36], m[37] = body(1520, 168), body(1300, 182)
    return s, c, m


class SealTests(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = courtyard()
        self.p, self.q = self.s["players"][1], self.s["players"][2]
        self.kings = SealKings()

    def tick(self, f):
        order = self.kings.poll(f, self.s, self.c, self.m)
        return order[1:] if order else None

    def test_begin_from_scene_and_not_clock(self):
        self.assertEqual(self.tick(10), (0, UP))
        self.m[29]["world_x"] -= 30
        self.m[37]["world_y"] -= 5
        self.assertEqual(self.tick(11), (C, UP))
        self.assertEqual(SealKings().poll(3600, self.s, self.c, self.m)[1:], (C, UP))
        self.p.update(open_panel="items", panel_closed=False)
        self.s["pause_combat"] = True
        for i in range(12, 25):
            self.assertEqual(self.tick(i), (0, 0))
        self.assertEqual(self.tick(25), (C, 0))
        self.p.update(open_panel=None, panel_closed=True)
        self.s["pause_combat"] = False
        self.m[37]["world_y"] = 168
        self.m[29]["world_x"] = 1560
        self.assertEqual(self.tick(26), (0, C))
        self.assertFalse(self.kings.lance.paid)

    def test_other_teams_and_resources_keep_their_routes(self):
        for extra in (WATER, DRAGON):
            for seat in (1, 2):
                s, c, m = courtyard()
                pack(s["players"][seat], (SAILORS, 1), (CAO_REN_SEAL, 2), (extra, 1))
                self.assertIsNone(SealKings().poll(0, s, c, m))
        for seats in (3, 4):
            self.c[35 + seats] = dict(hp=40)
            self.assertIsNone(self.tick(0))
            self.c.pop(35 + seats)
        self.p["weapon_id_hint"] = "0x024C"
        self.assertIsNone(self.tick(0))
        self.p["weapon_id_hint"] = "0x024D"
        pack(self.p, (CAO_REN_SEAL, 1), (SAILORS, 1))
        self.assertIsNone(self.tick(0))

    def test_stationary_old_fallen_slot_must_not_be_an_active_soldier(self):
        self.c[32], self.m[32] = dict(role=48, form=48, hp=10), body(1700, 190, 8, -60)
        self.assertEqual(self.tick(3), (0, UP))
        self.m[32]["world_x"] += 1
        self.assertIsNone(self.tick(4))
        self.s["edge_attacks"] = [{"slot": 5}]
        self.assertIsNone(self.tick(5))

    def test_lost_frame_prompt_and_death_cancel_pair(self):
        self.assertTrue(self.tick(3))
        self.assertIsNone(self.tick(5))
        self.assertTrue(self.tick(6))
        self.s["prompt"] = "dialogue"
        self.assertIsNone(self.tick(7))
        self.s["prompt"] = None
        self.assertTrue(self.tick(8))
        self.c[37]["hp"] = 0
        self.assertIsNone(self.tick(9))

    def test_no_unconfirmed_spend_or_second_use_on_timeout(self):
        pack(self.q, (SAILORS, 1))
        member = self.kings.lance
        def use(f):
            return member.act(f, self.s, self.c, self.m, 2, [29, 30], self.kings)[0]
        self.assertEqual(use(1), D)
        self.assertFalse(member.paid)
        self.assertEqual(use(2), 0)
        self.assertEqual(use(38), 0)
        self.assertTrue(member.failed)
        self.assertFalse(member.paid)
        self.assertIsNone(self.tick(39))

    def test_one_dark_frame_only_after_confirmed_seal(self):
        self.assertTrue(self.tick(2))
        dark = dict(self.s, chapter=None, section_signal=None, players={}, pause_combat=True)
        self.assertFalse(self.kings.quiet_frame(3, dark, self.c))
        self.kings.fan.paid = [CAO_REN_SEAL]
        self.assertTrue(self.kings.quiet_frame(3, dark, self.c))
        self.assertFalse(self.kings.quiet_frame(4, dark, self.c))
        self.assertTrue(self.tick(4))
        self.c[37]["hp"] = 0
        self.assertFalse(self.kings.quiet_frame(5, dark, self.c))

    def test_return_to_fan_only_after_confirmed_second_call_and_clear_gap(self):
        fan = self.kings.fan
        fan.escape, fan.since = (D, 3), 5
        self.m[29], self.m[30] = body(1100, 190, 8), body(1780, 192, 8)
        def key(f, role):
            result = fan._evade(f, 1420, role, [29, 30], self.m)
            return result[0] if result else None
        fan.paid = [CAO_REN_SEAL]
        self.assertIsNone(key(5, 26))
        fan.paid += [SAILORS, CAO_REN_SEAL]
        self.assertIsNone(key(5, 5))
        self.m[29]["mode"] = 3
        self.assertIsNone(key(5, 26))
        self.m[29]["mode"] = 8
        self.assertEqual(key(5, 26), D)
        self.assertEqual(key(6, 26), 0)

    def test_cached_input_never_holds_dismiss_across_frames(self):
        self.assertTrue(self.tick(10))
        self.kings.scene = "flank"
        self.kings.since = 10
        self.kings.ready = 13
        self.kings.echo = "收回曹仁", D, UP
        self.assertEqual(self.tick(11), (0, UP))

    def test_interception_or_chase_uses_the_current_target(self):
        self.assertTrue(self.tick(8))
        self.kings.scene = "flank"
        self.kings.since = 8
        self.kings.fan.want = self.kings.lance.want = None
        self.m[29] = body(1210, 182, 8, -40)
        self.m[30] = body(1680, 210, 8)
        self.kings._flank(9, self.c, self.m)
        self.assertEqual(self.tick(9)[1], DOWN)
        self.assertEqual(self.kings.lance.move[1:3], ("28A", LEFT))
        self.kings.lance.move = None
        self.m[30] = body(1010, 210, 8)
        self.kings._flank(10, self.c, self.m)
        self.assertEqual(self.tick(10)[1], DOWN)
        self.assertEqual(self.kings.lance.move[1:3], ("236A", LEFT))

    def test_only_fire_at_weakened_airborne_cao_cao(self):
        self.assertTrue(self.tick(30))
        self.m[30] = body(1500, 210, 3, -70)
        self.kings.lance.want = None
        self.c[30]["hp"] = 10
        self.kings._flank(31, self.c, self.m)
        self.assertIsNone(self.kings.lance.want)
        self.c[29]["hp"] = 0
        self.kings._flank(32, self.c, self.m)
        self.assertEqual(self.kings.lance.want, FIRE)


if __name__ == "__main__":
    unittest.main()
