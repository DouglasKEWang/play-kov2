"""Do not finish the wounded third guard while Adou and the well are still visible."""
import unittest

if __package__:
    from .live_well import Well
    from .pgm import LEFT, RIGHT, C
else:
    from live_well import Well
    from pgm import LEFT, RIGHT, C


class WellAfterDash(unittest.TestCase):
    def setUp(self):
        self.well = Well()
        self.players = {i: dict(position_valid=True, hp_pixels=20) for i in (1, 2)}
        self.state = dict(players=self.players, well=dict(
            rim=dict(position_valid=True, world_x=1962, world_y=180),
            adou=dict(position_valid=True, world_x=1812, world_y=185)))
        self.c = {36: dict(form=5, hp=40), 37: dict(form=13, hp=28)}
        self.m = {k: dict(world_x=1710, world_y=180, mode=2, vertical_offset=0) for k in (36, 37)}
        for i in (28, 29, 35):
            self.c[i] = dict(role=59, hp=54)
            self.m[i] = dict(world_x=1610, world_y=175, mode=8, vertical_offset=0)
        self.c[35]["hp"] = 44

    def try_cover(self):
        self.well._preserve(100, self.state, self.c, self.m)
        return self.well.cover

    def bolt(self, f):
        return self.well._cover_bolt(f, self.state, self.c, self.m)

    def arm_bolt(self):
        self.well.strike, self.well.wait = 30, 10
        self.well.edge, self.well.lane = 1870, 170
        self.players[1].update(lives_with_current=1, gauge_full=2, sprite_index=0)
        self.players[2].update(lives_with_current=1)
        self.state.update(sprites=[[0, 80, 80, 64, 4, 0, 123]])
        self.c[36]["hp"] = 31
        self.m[37].update(world_x=1871, world_y=170)
        for k in (28, 35):
            self.m[k].update(mode=2)

    def test_last_lives_wait_for_previous_strike_and_two_pursuers(self):
        self.arm_bolt()
        self.assertIsNone(self.bolt(69))
        self.m[35]["mode"] = 8
        self.assertIsNone(self.bolt(70))
        self.m[35]["mode"] = 2
        self.assertIsNotNone(self.bolt(71))
        self.c[36]["hp"] -= 1
        self.assertIsNone(self.bolt(72))
        self.assertIsNone(self.bolt(90))

    def test_last_lives_do_not_cast_without_rim_or_energy(self):
        self.arm_bolt()
        for gauge, lives, hp, x in [(1, 1, 30, 1871), (2, 2, 30, 1871), (2, 1, 37, 1871),
                                   (2, 1, 30, 1820)]:
            self.players[1]["gauge_full"] = gauge
            self.players[2]["lives_with_current"] = lives
            self.c[36]["hp"] = hp
            self.m[37]["world_x"] = x
            self.assertIsNone(self.bolt(100))

    def test_guard_after_the_first_arrow_while_runner_waits_at_the_well(self):
        self.arm_bolt()
        self.well.rim_seen, self.well.child = 10, (1812, 185)
        self.c[36]["hp"] = 48
        self.m[36].update(world_x=1815, world_y=191)
        self.c[28]["role"] = 60
        self.m[28].update(world_x=1590, world_y=199, mode=3)
        self.m[35]["mode"] = 8
        self.assertIsNone(self.bolt(90))
        self.assertEqual(self.well.surface(90, self.state, self.c, self.m, {})[1:], (LEFT | C, RIGHT))
        self.m[28]["world_y"] = 235
        self.assertNotEqual(self.well.surface(91, self.state, self.c, self.m, {})[1], LEFT | C)
        self.m[28]["world_y"] = 199
        self.players[2]["lives_with_current"] = 2
        self.assertNotEqual(self.well.surface(92, self.state, self.c, self.m, {})[1], LEFT | C)

    def test_older_routes_keep_two_guard_limit(self):
        self.assertIsNone(self.try_cover())
        del self.c[29]
        self.assertEqual(self.try_cover(), 100)

    def test_wounded_guard_after_pair_dash(self):
        self.well.paired_dash = True
        self.assertEqual(self.try_cover(), 100)
        self.assertEqual(self.well.child, (1812, 185))

    def test_healthy_inactive_and_four_guard_groups(self):
        self.well.paired_dash = True
        self.c[35]["hp"] = 54
        self.assertIsNone(self.try_cover())
        self.c[35]["hp"] = 40
        self.m[35]["mode"] = 1
        self.assertIsNone(self.try_cover())
        self.m[35]["mode"] = 8
        self.c[30], self.m[30] = self.c[29], self.m[29]
        self.assertIsNone(self.try_cover())

    def test_cannot_leave_partner_or_skip_adou_check(self):
        self.well.paired_dash = True
        self.players[1]["open_panel"] = True
        self.assertIsNone(self.try_cover())
        self.players[1]["open_panel"] = False
        self.state["well"]["adou"]["position_valid"] = False
        self.assertIsNone(self.try_cover())
