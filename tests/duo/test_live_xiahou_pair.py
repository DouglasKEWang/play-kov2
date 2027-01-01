"""Offline checks for the first N duo encounter. No native host needed."""
import unittest
from unittest.mock import patch

if __package__:
    from . import live_duo, live_items, live_xiahou_pair as policy, pgm
    from .test_live_duo import pair, stack
else:
    import live_duo
    import live_items
    import live_xiahou_pair as policy
    import pgm
    from test_live_duo import pair, stack


class XiahouPairTest(unittest.TestCase):
    def setUp(self):
        self.state, self.combat, self.motion = pair()
        self.state.update(section_signal=3)
        self.state["boss"].update(hp_width=352, hp_pixels=110)
        self.combat[28].update(hp=110)
        self.players = self.state["players"]
        for i in self.players:
            stack(self.players[i], live_items.FIRE, count=2)
        self.motion[28].update(world_x=420, world_y=175, vertical_offset=-35, attack_group=5)
        self.motion[36].update(world_x=411, world_y=160)
        self.motion[37].update(world_x=468, world_y=186)
        self.ctrl = policy.XiahouPair()
        self.powder = live_items.Powder()

    def evade(self, group=5, avoid=None):
        moves = {} if avoid is None else avoid
        self.ctrl.evade(group, self.players, moves, self.motion)
        return moves

    def lure(self, f=70, seat=1):
        return self.ctrl.lure(f, self.state, seat, self.combat, self.motion, self.powder)

    def test_early_entrance_requires_a_real_jump_and_respects_pickup(self):
        self.state["section_signal"] = 1
        self.motion[28].update(mode=1, vertical_offset=-16)
        self.motion[37]["vertical_offset"] = 0
        self.motion[36]["vertical_offset"] = 0
        moves = {}
        self.ctrl.arrival(self.state, self.players, moves, self.motion)
        self.assertEqual(moves, {})
        self.motion[28]["vertical_offset"] = -90
        self.state["drops"] = [{"item_id": live_items.FIRE}]
        self.ctrl.arrival(self.state, self.players, moves, self.motion)
        self.assertEqual(moves, {})
        self.state["drops"].clear()
        self.ctrl.arrival(self.state, self.players, moves, self.motion)
        self.assertEqual(moves, {1: pgm.UP, 2: pgm.DOWN})

    def test_no_early_entry_reversal_late_guard_or_pursuit(self):
        self.state["section_signal"] = 1
        self.motion[28].update(mode=1, vertical_offset=-50)
        self.motion[36]["vertical_offset"] = self.motion[37]["vertical_offset"] = 0
        moves = {2: pgm.LEFT | pgm.C}
        self.ctrl.arrival(self.state, self.players, moves, self.motion)
        self.assertEqual(moves, {1: pgm.UP, 2: pgm.LEFT | pgm.C})
        self.motion[28]["vertical_offset"] = 0
        self.motion[36]["world_y"] -= 45
        self.motion[37]["world_x"] += 130
        moves.clear()
        self.ctrl.arrival(self.state, self.players, moves, self.motion)
        self.assertEqual(moves, {1: 0})
        self.state["section_signal"] = 2
        moves.clear()
        self.ctrl.arrival(self.state, self.players, moves, self.motion)
        self.assertEqual(moves, {})
        self.assertFalse(self.ctrl.entry_airborne)

    def test_landing_lasts_beyond_initial_guard_without_reversing_it(self):
        self.assertEqual(self.evade(), {1: pgm.UP, 2: pgm.DOWN})
        self.assertEqual(self.evade(avoid={1: pgm.C | pgm.RIGHT}),
                         {1: pgm.C | pgm.RIGHT, 2: pgm.DOWN})
        self.assertEqual(self.evade(avoid={2: 0}), {1: pgm.UP, 2: 0})
        self.motion[28]["vertical_offset"] = 0
        self.assertEqual(self.evade(), {})

    def test_skip_other_attacks_heroes_outside_lane_and_hitstun(self):
        self.assertEqual(self.evade(4), {})
        self.motion[36]["world_x"] -= 200
        self.motion[37]["mode"] = 8
        self.assertEqual(self.evade(), {})
        self.motion[37].update(mode=2, world_y=221)
        self.assertEqual(self.evade(), {})

    def test_departing_attack_clears_distant_hero_but_not_close_pass(self):
        self.motion[28]["world_x"] = 480
        self.evade()
        self.motion[28]["world_x"] = 488
        self.assertEqual(self.evade(), {2: pgm.DOWN})
        self.assertEqual(self.evade(), {2: pgm.DOWN})
        self.motion[28]["world_x"] = 478
        self.assertEqual(self.evade(), {1: pgm.UP, 2: pgm.DOWN})

    def test_edge_and_missing_positions(self):
        self.players[1]["lane_y"] = 122
        self.players[2]["lane_y"] = 194
        self.assertEqual(self.evade(), {1: pgm.DOWN, 2: pgm.UP})
        self.motion[37].pop("world_y")
        self.assertEqual(self.evade(), {1: pgm.DOWN})
        self.assertIsNone(self.lure(seat=2))

    def test_fire_route_uses_floor_geometry_and_expires(self):
        self.assertTrue(self.lure()[0] & pgm.LEFT)
        self.assertIsNone(self.lure(f=690))
        self.assertIsNone(self.lure(f=40))
        self.ctrl = policy.XiahouPair()
        changed = {(x + 400, y - 10): k for (x, y), k in live_items.FIRE_POINTS.items()}
        with patch.object(live_items, "FIRE_POINTS", changed):
            self.assertTrue(self.lure()[0] & pgm.RIGHT)
            self.assertNotEqual(policy.fire_lane(1)[1], policy.fire_lane(2)[1])

    def test_never_start_a_new_lure_over_a_live_powder_sequence(self):
        self.powder.lit.update(("right", "upper"))
        self.players[1]["item_candidates"] = []
        self.assertIsNone(self.lure())
        self.assertIsNone(self.lure(seat=2))
        self.assertIsNone(self.ctrl.began)
        self.powder.lit.clear()
        stack(self.players[1], live_items.FIRE, 2)
        self.assertIsNotNone(self.lure())
        self.powder.lit.add("upper")
        self.assertIsNotNone(self.lure(f=71))
        self.assertEqual(self.ctrl.began, 70)

    def test_lure_needs_fire_stock_and_matching_host_bars(self):
        self.state["boss"]["hp_pixels"] = 210
        self.assertIsNone(self.lure())
        self.state["boss"]["hp_pixels"] = 110
        self.combat[28]["hp"] = 250
        self.assertIsNone(self.lure())
        self.combat[28]["hp"] = 110
        self.state["section_signal"] = 2
        self.assertIsNone(self.lure())
        self.state["section_signal"] = 3
        stack(self.players[2], live_items.FIRE, 1)
        self.assertIsNone(self.lure())
        self.powder.thrown["upper"] = 30
        self.assertIsNotNone(self.lure())
        self.assertIsNone(self.lure(f=120))
        self.powder.lit.update(("upper", "left", "right"))
        self.assertIsNone(self.lure())

    def test_retry_water_only_once_on_visible_low_hitstun(self):
        self.state["section_signal"] = 2
        self.combat[28]["hp"] = 244
        self.motion[28].update(mode=8, vertical_offset=-20)
        self.motion[37].update(mode=2, vertical_offset=0)
        water = live_duo.FirstBottle()
        follow = lambda: self.ctrl.follow(self.state, 2, self.combat, self.motion, water)
        self.assertEqual(follow(), (pgm.LEFT, 0, pgm.LEFT, pgm.LEFT, pgm.LEFT | pgm.A))
        self.assertIsNone(follow())

    def test_no_charge_into_an_attack_or_after_a_drop(self):
        self.state["section_signal"] = 2
        self.combat[28]["hp"] = 244
        self.motion[37].update(mode=2, vertical_offset=0)
        water = live_duo.FirstBottle()
        follow = lambda: self.ctrl.follow(self.state, 2, self.combat, self.motion, water)
        self.assertIsNone(follow())
        self.motion[28].update(mode=8, vertical_offset=-20)
        self.state["drops"] = [{"item_id": live_items.WATER}]
        self.assertIsNone(follow())
        self.state["drops"] = []
        stack(self.players[1], live_items.WATER)
        self.assertIsNone(follow())
        self.assertFalse(self.ctrl.retried)

    def lower_left(self, enabled):
        self.powder.watch_lower = enabled
        self.players[1]["item_candidates"] = []
        stack(self.players[2], live_items.FIRE)
        self.state.update(camera={"x": 0, "y": 10}, pause_combat=False)
        self.state["fire_sites"] = [
            dict(point=point, burning=point != "left", position_valid=point != "lower", world_y=y)
            for (x, y), point in live_items.FIRE_POINTS.items()]
        self.motion[28].update(mode=2, world_x=320, world_y=200, vertical_offset=0)
        self.motion[36].update(mode=2, world_x=180, world_y=195, vertical_offset=0)
        self.motion[37].update(mode=2, world_x=219, world_y=200, vertical_offset=0)

    def fire(self, frame=200):
        with patch.object(live_items, "face_left", return_value=True):
            return self.powder.decide(frame, self.state, self.players, None, self.combat, self.motion)

    def test_lower_flame_clipped_by_camera_keep_helper_low_without_throwing_blind(self):
        self.lower_left(True)
        self.assertEqual(self.fire(), {1: pgm.DOWN, 2: 0})
        self.motion[36]["world_y"] = 220
        self.motion[28]["world_x"] = 240
        self.assertEqual(self.fire(201), {1: 0, 2: 0})
        self.state["fire_sites"][-1]["position_valid"] = True
        self.state["camera"]["y"] = 28
        self.motion[28]["world_x"] = 335
        self.assertEqual(self.fire(202), {1: 0, 2: 0})
        self.motion[28]["world_x"] = 238
        self.assertEqual(self.fire(203), {1: 0, 2: pgm.D})
        self.assertEqual(self.fire(204), {1: 0, 2: 0})

    def test_helper_requires_opt_in_and_real_lower_clip(self):
        self.lower_left(False)
        self.assertFalse(self.fire()[1] & pgm.DOWN)
        self.lower_left(True)
        self.state["camera"]["y"] = 26
        self.assertFalse(self.fire(201)[1] & pgm.DOWN)
        self.state["camera"] = None
        self.assertFalse(self.fire(202)[1] & pgm.DOWN)

    def test_roster_and_rematch_are_isolated(self):
        class Other(live_duo.Controller):
            roster = {1: (6, 6), 2: (7, 7)}
        self.assertIsNone(Other().xiahou_pair)
        ai = live_duo.Controller()
        ai.rematch = True
        ai.guard.group = 5
        with patch.object(ai.xiahou_pair, "evade") as evade:
            ai.decide(4, self.state, self.combat, self.motion)
            evade.assert_not_called()


if __name__ == "__main__":
    unittest.main()
