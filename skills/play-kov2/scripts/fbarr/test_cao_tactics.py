"""Synthetic cues for the live Cao Ren decisions. No ROM or snapshot needed."""
import unittest

if __package__:
    from . import landing, live_combo
    from .pgm import UP, DOWN, LEFT, RIGHT, B
else:
    import landing
    import live_combo
    from pgm import UP, DOWN, LEFT, RIGHT, B


def fighter(x, y, mode=2, z=0):
    return dict(world_x=x, world_y=y, mode=mode, vertical_offset=z)


def actor(role, hp=44):
    return dict(role=role, form=role, hp=hp)


class CrowdBudget(unittest.TestCase):
    def setUp(self):
        self.ai = live_combo.Crowd()
        self.p = dict(position_valid=True, character_id=5, gauge_full=3, sprite_index=0)
        self.s = dict(players={1: self.p}, enemies=[dict(slot=j) for j in (1, 2, 3)],
                      sprites=[[0, 80, 80, 64, 4, 0, 123]], chapter_signal=3, phase_byte=1)
        self.c = {36: actor(5, 32), 37: actor(13, 22), 28: actor(56), 29: actor(53), 30: actor(60)}
        self.m = {36: fighter(120, 162), 28: fighter(227, 188), 29: fighter(256, 209),
                  30: fighter(148, 161)}

    def poll(self, f, guarded=()):
        return self.ai.poll(f, self.s, self.c, self.m, 1, guarded)

    def test_recheck_before_b_and_protect_two_bars(self):
        self.assertEqual([self.poll(f) for f in range(8)], [LEFT]*4 + [RIGHT | B]*4)
        self.assertEqual(self.poll(8), 0)
        self.assertIsNone(self.poll(9))
        self.assertIsNone(self.poll(13))
        self.p["gauge_full"] = 2
        self.assertIsNone(self.poll(700))
        self.p["gauge_full"] = 4
        self.assertEqual(self.poll(701), LEFT)
        self.assertIsNone(self.poll(702, {1: 0}))
        self.assertIsNone(self.poll(703))

    def test_do_not_waste_lightning_on_a_launched_pack_or_a_distant_partner(self):
        self.m[28].update(mode=8, vertical_offset=-60)
        self.m[30].update(mode=8)
        self.assertIsNone(self.poll(1))
        self.m[30].update(mode=2)
        self.c[36]["hp"] = 42
        self.m[37] = fighter(400, 160)
        self.assertIsNone(self.poll(2))
        self.m[37] = fighter(130, 161)
        self.assertEqual(self.poll(3), LEFT)

    def test_changban_recheck_after_no_b_but_keep_full_lock_on_b(self):
        self.s.update(section_signal=3)
        self.p["lives_with_current"] = 1
        self.s["players"][2] = {"lives_with_current": 1}
        self.assertEqual(self.poll(0), LEFT)
        self.c[29]["hp"] = self.c[30]["hp"] = 0
        self.assertIsNone(self.poll(3))
        self.c[29]["hp"] = self.c[30]["hp"] = 44
        self.assertIsNone(self.poll(17))
        self.p["gauge_full"] = 2
        self.assertIsNone(self.poll(18))
        self.p["gauge_full"] = 3
        self.assertEqual([self.poll(t) for t in range(19, 24)], [LEFT]*4 + [RIGHT | B])
        self.assertIsNone(self.poll(60))
        self.assertIsNone(self.poll(618))
        self.assertEqual(self.poll(619), LEFT)

    def test_unverified_wave_or_reserve_life_keeps_cooldown(self):
        for section, lives in [(4, 1), (3, 2)]:
            self.setUp()
            self.s.update(section_signal=section)
            self.p["lives_with_current"] = 1
            self.s["players"][2] = {"lives_with_current": lives}
            self.assertEqual(self.poll(0), LEFT)
            self.assertIsNone(self.poll(1, {1: 0}))
            self.assertIsNone(self.poll(19))

    def test_no_blind_or_duplicate_cast(self):
        for case in ("boss", "well", "other", "missing", "far", "healthy", "duplicate"):
            self.setUp()
            if case in ("boss", "well"):
                self.s[case] = {"active": True}
            if case == "other":
                self.c[36] = actor(16)
            if case == "missing":
                self.c[30]["hp"] = 0
            if case == "far":
                self.m[29]["world_y"] = 242
            if case == "healthy":
                self.c[36]["hp"] = self.c[37]["hp"] = 80
            if case == "duplicate":
                self.s["enemies"][2]["slot"] = 2
            self.assertIsNone(self.poll(0), case)
        self.setUp()
        for f in range(4):
            self.poll(f)
        self.s["enemies"] = self.s["enemies"][:1]
        self.assertIsNone(self.poll(4))


class LockOn(unittest.TestCase):
    def setUp(self):
        self.lock = landing.AirGuard()
        self.s = dict(boss=dict(name="曹仁"), players={i: dict(position_valid=True) for i in range(1, 5)},
                      camera=dict(x=1072, y=1), sprites=[[340, 185, 32, 19, 5, 0, 0x5E384F]])
        self.c = {29: actor(26, 704), 36: actor(5), 37: actor(13), 38: actor(8), 39: actor(6)}
        self.m = {29: fighter(1412, 202, 1, -260), 36: fighter(1373, 190), 37: fighter(1412, 202),
                  38: fighter(1300, 202), 39: fighter(1412, 140)}

    def poll(self, f=10):
        return self.lock.poll(f, self.s, self.c, self.m)

    def test_nearby_teammate_also_leaves_the_splash_behind(self):
        self.assertEqual(self.poll(), {1: DOWN, 2: DOWN})
        self.s["sprites"].clear()
        self.m[37]["world_y"] += 35
        self.assertEqual(self.poll(11), {1: DOWN})
        self.assertEqual(self.poll(13), {})

    def test_lower_edge_four_seats(self):
        self.s.update(camera=dict(x=1072, y=29), sprites=[[399, 196, 32, 19, 5, 0, 0x5E384F]])
        self.m[29] = fighter(1471, 241, 3, -220)
        self.m[38] = fighter(1423, 237, 3)
        self.m[39] = fighter(1471, 241)
        self.assertEqual(self.poll(), {3: UP, 4: UP})
        self.c[38]["hp"] = 0
        self.assertEqual(self.poll(11), {4: UP})
        self.s["boss"]["slot"] = 1
        self.assertEqual(self.poll(12), {})

    def test_no_water_ripple_false_alarm(self):
        mark = self.s["sprites"][0]
        mark[-1] = 0x60DD33
        self.assertEqual(self.poll(), {})
        mark[-1] = 0x5E384F
        mark[0] += 50
        self.assertEqual(self.poll(), {})
        mark[0] -= 50
        self.m[29]["mode"] = 12
        self.assertEqual(self.poll(), {})
        self.m[29]["mode"] = 1
        self.s["prompt"] = "surrender"
        self.assertEqual(self.poll(), {})

    def test_short_lived_only(self):
        self.poll()
        self.s["sprites"].clear()
        for f in range(11, 40):
            self.poll(f)
        self.assertFalse(self.lock.active)


class Relay(unittest.TestCase):
    def setUp(self):
        self.ai = live_combo.Relay()
        self.p = {1: dict(center_x=207, lane_y=194, gauge_full=4, sprite_index=0),
                  2: dict(center_x=167, lane_y=192, gauge_full=4, sprite_index=1, weapon_id_hint="0x0242")}
        self.e = dict(slot=2, center_x=243, lane_y=196, xywh=[115, 110, 256, 86], shape=0x23EA10)
        self.s = dict(boss=dict(name="曹仁", slot=2), effects={}, players=self.p,
                      sprites=[[0]*7 for i in range(2)], hit_labels=[])
        self.c = {29: actor(26, 528), 36: actor(5), 37: actor(13)}
        self.m = {29: fighter(1197, 213), 36: fighter(1161, 211), 37: fighter(1118, 208)}

    def poll(self, f, pair=None):
        return self.ai.poll(f, self.s, self.p if pair is None else pair, self.e, True, self.c, self.m)

    def charge(self):
        for f in range(4):
            self.assertEqual(self.poll(f), (0, LEFT))
        self.assertEqual(self.poll(4), (0, RIGHT | B))
        self.m[37]["mode"] = 6
        self.m[29]["mode"] = 8
        for f in range(5, 8):
            self.assertEqual(self.poll(f, {1: self.p[1]}), (0, RIGHT | B))
        self.p[2]["gauge_full"] = 3

    def test_only_confirmed_late_hits_trigger_bolt(self):
        self.charge()
        for f in range(8, 26):
            self.c[29]["hp"] -= 5
            self.s["hit_labels"] = [dict(value=18)]
            self.m[29]["vertical_offset"] = -44
            self.assertEqual(self.poll(f), (LEFT, 0) if f >= 23 else (0, 0))
        self.assertEqual(self.poll(26), (LEFT, 0))
        self.assertEqual(self.poll(27), (RIGHT | B, 0))
        self.ai.cancel()
        self.assertIsNone(self.poll(700))

    def test_hud_alone_cannot_trigger_bolt(self):
        self.charge()
        self.s["hit_labels"] = [dict(value=18)]
        for f in range(8, 33):
            self.assertEqual(self.poll(f), (0, 0))
        self.assertIsNone(self.poll(33))
        self.assertEqual(self.ai.blocked, "曹仁")

    def test_hidden_weapon_reserve_and_orientation(self):
        self.p[2]["weapon_id_hint"] = "0x025C"
        self.assertIsNone(self.poll(0))
        self.p[2]["weapon_id_hint"] = "0x0242"
        self.p[1]["gauge_full"] = 2
        self.assertIsNone(self.poll(0))
        self.p[1]["gauge_full"] = 3
        self.s["sprites"][1][5] = 1
        self.assertIsNone(self.poll(0))
        self.s["sprites"][0][5] = 1
        self.m[29]["world_x"] = 1039
        self.assertEqual(self.poll(0), (0, RIGHT))
        self.assertIsNone(self.poll(3))

    def test_splash_and_unsupported_motions_do_not_issue_a_second_paid_move(self):
        self.charge()
        self.c[28] = actor(59)
        self.assertIsNone(self.poll(8))
        self.assertIsNone(self.poll(600))

    def test_cancel_on_damage_and_stale_slot(self):
        self.charge()
        self.c[37]["hp"] -= 1
        self.assertIsNone(self.poll(8))
        self.setUp()
        self.charge()
        self.s["boss"]["slot"] = 1
        self.assertIsNone(self.poll(8))

    def test_no_bolt_without_gauge_confirmation_and_per_seat_reserve(self):
        self.charge()
        self.p[1]["gauge_full"] = 2
        self.s["hit_labels"] = [dict(value=18)]
        self.m[29]["vertical_offset"] = -44
        for f in range(8, 23):
            self.c[29]["hp"] -= 4
            self.assertEqual(self.poll(f), (0, 0))
        self.c[29]["hp"] -= 4
        self.assertIsNone(self.poll(23))
        self.assertEqual(self.ai.blocked, "曹仁")

    def test_incomplete_motion_or_new_side_cancels_before_b(self):
        self.assertEqual(self.poll(0), (0, LEFT))
        del self.m[29]["world_y"]
        self.assertIsNone(self.poll(1))
        self.setUp()
        self.assertEqual(self.poll(0), (0, LEFT))
        self.m[29]["world_x"] = self.m[37]["world_x"] - 10
        self.assertIsNone(self.poll(1))

    def test_midrange_and_ongoing_hit_label_skip_expensive_start(self):
        self.m[37]["world_x"] = 1140
        self.assertIsNone(self.poll(1))
        self.m[37]["world_x"] = 1118
        self.s["hit_labels"] = [dict(value=18)]
        self.assertIsNone(self.poll(2))
        self.s["hit_labels"].clear()
        self.assertEqual(self.poll(3), (0, LEFT))

    def test_close_branch_and_policy_selection(self):
        self.m[37]["world_x"] = 1176
        self.assertEqual(self.poll(0), (UP, 0))
        self.ai = live_combo.Relay(cao="dragon")
        self.assertIsNone(self.poll(0))
        self.ai = live_combo.Relay(cao="save")
        self.assertIsNone(self.poll(0))
        self.ai = live_combo.Relay(cao="phoenix")
        self.assertEqual(self.poll(0), (UP, 0))
        with self.assertRaises(ValueError):
            live_combo.Relay(cao="not-a-choice")


if __name__ == "__main__":
    unittest.main()
