"""Visible powder, airborne attack and archer signals on the first two maps."""
import unittest

if __package__:
    from . import live_duo, live_items, live_xinye_cover as cover, pgm
    from .test_live_duo import pair, stack
else:
    import live_duo
    import live_items
    import live_xinye_cover as cover
    import pgm
    from test_live_duo import pair, stack


class Powder(unittest.TestCase):
    def setUp(self):
        self.ai = live_items.Powder()
        self.s, self.c, self.m = pair()
        self.p = self.s["players"]
        self.s.update(section_signal=3, camera=dict(x=0, y=27), sprites=[[0, 0, 64, 69, 0, 0, 0]])
        self.s["boss"].update(hp_pixels=80, hp_width=352)
        self.c[28]["hp"] = 80
        self.m[28].update(world_x=320, world_y=204, mode=2, vertical_offset=0)
        self.s["fire_sites"] = [
            dict(point=n, position_valid=True, burning=False, center_x=x, lane_y=y-27)
            for (x, y), n in live_items.FIRE_POINTS.items()]
        self.p[1].update(character_id=5, center_x=185, lane_y=173, sprite_index=0)
        self.p[2].update(center_x=89, lane_y=133, sprite_index=0)
        self.m[36].update(world_x=185, world_y=200, mode=2, vertical_offset=0)
        self.m[37].update(world_x=89, world_y=160, mode=2, vertical_offset=0)
        self.target = dict(center_x=304, lane_y=173)
        for p in self.p.values():
            stack(p, live_items.FIRE, 2)

    def poll(self, f):
        return self.ai.decide(f, self.s, self.p, self.target, self.c, self.m)

    def test_one_release_until_its_own_flame_is_seen(self):
        self.assertEqual(self.poll(90).get(1), pgm.D)
        self.assertEqual(self.ai.thrown, {"right": 90})
        stack(self.p[1], live_items.FIRE, 1)
        self.assertNotIn(pgm.D, self.poll(110).values())
        self.assertFalse(self.ai.lit)
        self.s["fire_sites"][0]["burning"] = True
        self.assertNotIn(pgm.D, self.poll(111).values())
        self.s["fire_sites"][1]["burning"] = True
        available = {2: self.p[2]}
        self.assertEqual(self.ai.decide(112, self.s, available, self.target, self.c, self.m).get(2), pgm.D)
        self.assertEqual(self.ai.lit, {"left", "right"})

    def test_kongming_checks_feet_and_only_retries_a_visible_miss(self):
        self.p[2]["item_candidates"] = []
        self.m[36]["world_x"] = 215
        self.assertEqual(self.poll(20)[1], pgm.LEFT)
        self.m[36]["world_x"] = 185
        self.assertEqual(self.poll(25)[1], pgm.D)
        self.assertNotIn(pgm.D, self.poll(104).values())
        self.assertEqual(self.poll(105)[1], pgm.D)
        self.assertFalse(self.ai.lit)

    def test_foot_aim_requires_the_active_role_and_form_to_match_the_portrait(self):
        self.p[2]["item_candidates"] = []
        self.m[36]["world_x"] = 215
        for role, form in ((6, 6), (5, 13), (5, None)):
            with self.subTest(role=role, form=form):
                self.c[36].update(role=role, form=form)
                self.ai = live_items.Powder()
                self.assertEqual(self.poll(20)[1], pgm.D)

    def test_last_returning_rider_still_needs_both_hp_readings(self):
        self.ai.watch_lower = True
        self.p[1]["item_candidates"] = []
        self.m[36].update(world_x=80, world_y=190)
        self.m[37].update(world_x=98, world_y=235)
        for row in self.s["fire_sites"]:
            row["burning"] = row["point"] != "lower"
        self.assertNotIn(pgm.D, self.poll(10).values())
        self.m[28]["world_x"] = 298
        self.c[28]["hp"] = 176
        self.assertNotIn(pgm.D, self.poll(11).values())
        self.c[28]["hp"] = 80
        self.m[28]["world_x"] = 297
        self.assertEqual(self.poll(12).get(2), pgm.D)


class Xinye(unittest.TestCase):
    def setUp(self):
        self.ai = live_duo.Controller()
        self.s, self.c, self.m = pair()
        self.s.update(chapter=2, chapter_signal=2, phase_byte=0, section_signal=1,
                      prompt=None, boss=None, second_boss=None, camera=dict(x=100, y=10),
                      enemies=[], sprites=[[0, 0, 64, 69, 0, 1, 0]])
        self.p = self.s["players"][1]
        self.p.update(character_id=5, sprite_index=0, lives_with_current=2,
                      position_valid=True, hp_pixels=32, center_x=185, lane_y=173)
        self.c[36].update(role=5, form=5, hp=32)
        self.m[36].update(world_x=285, world_y=183, mode=2, vertical_offset=0)
        self.m[37].update(mode=8, vertical_offset=0)
        stack(self.p, "0x022C", 4)
        self.use = self.ai.tactics.items
        self.use.terrain[1] = dict(terrain="unknown", ripple_frames=0)
        self.foe(1, 53, 110, 183, 0x49D7B4)
        self.foe(2, 53, 114, 180, 0x4A2E0D)

    def foe(self, slot, role, x, y, shape, mode=3, left=False):
        self.s["enemies"].append(dict(slot=slot, shape=shape, sprite_index=len(self.s["sprites"])))
        self.s["sprites"].append([x-100, y-70, 64, 69, 6, int(left), shape])
        self.m[27+slot] = dict(world_x=x, world_y=y, mode=mode, vertical_offset=0)
        self.c[27+slot] = dict(role=role, form=role, hp=41)

    def poll(self, frame, keys=(pgm.LEFT, pgm.RIGHT)):
        return cover.opening(self.ai, frame, self.s, self.c, self.m, keys)

    def test_pair_in_front_of_selected_smoke_and_receipt_after_one_edge(self):
        self.assertEqual(self.poll(1), (pgm.LEFT, pgm.RIGHT))
        key = self.poll(2)
        self.assertEqual(key, (pgm.D, pgm.RIGHT))
        self.use.finish(2, key)
        self.ai.reaction = {1: 0}
        self.assertEqual(self.poll(3, (0, pgm.RIGHT)), (pgm.DOWN, pgm.RIGHT))
        self.assertIsNotNone(self.use.pending)
        self.assertIsNotNone(self.use.track)
        self.assertIsNone(self.use.flight)
        stack(self.p, "0x022C", 3)
        self.use.observe(4, self.s, self.c, self.m, {1: (5, 5, 2)}, {1})
        self.assertEqual(self.use.stats["1P 烟雾弹消耗"], 1)

    def test_no_smoke_over_water_or_for_a_single_crouch(self):
        self.poll(1)
        self.use.terrain[1]["ripple_frames"] = 1
        self.assertEqual(self.poll(2)[0], pgm.LEFT)
        self.use.terrain[1]["ripple_frames"] = 0
        self.s["sprites"].append([100, 120, 16, 9, 0, 0, 0x60DC4E])
        self.assertEqual(self.poll(3)[0], pgm.LEFT)
        self.s["sprites"].pop()
        self.c[29]["hp"] = 0
        self.s["edge_attacks"] = [self.s["enemies"][0].copy()]
        self.assertEqual(self.poll(4)[0], pgm.LEFT)

    def test_moved_seat_uses_its_own_feet_and_leaves_unmanaged_inputs_alone(self):
        self.s["enemies"][0]["shape"] = 0x49DA13
        self.m[28].update(vertical_offset=-37)
        for i in (3, 4):
            self.s["players"][i] = self.p.copy()
            self.c[35+i] = self.c[36].copy()
            self.m[35+i] = self.m[36].copy()
        self.ai.roster = {3: (5, 5)}
        pads = pgm.A, pgm.RIGHT, pgm.LEFT, pgm.LEFT
        self.assertEqual(self.poll(0, pads), (pgm.A, pgm.RIGHT, pgm.DOWN, pgm.LEFT))
        self.ai.roster = {4: (5, 5)}
        self.assertEqual(self.poll(1, pads), (pgm.A, pgm.RIGHT, pgm.LEFT, pgm.DOWN))
        self.c[39]["form"] = 11
        self.assertEqual(self.poll(2, pads), pads)

    def test_only_an_incoming_airborne_attack_on_this_lane(self):
        self.s["enemies"][0]["shape"] = 0x49DA13
        self.assertEqual(self.poll(0)[0], pgm.LEFT)
        self.m[28].update(vertical_offset=-37, world_y=224)
        self.assertEqual(self.poll(1)[0], pgm.LEFT)
        self.m[28]["world_y"] = 183
        self.s["sprites"][1][5] = 1
        self.assertEqual(self.poll(2)[0], pgm.LEFT)
        self.s["sprites"][1][5] = 0
        self.m[36]["mode"] = 8
        self.assertEqual(self.poll(3)[0], pgm.LEFT)
        self.m[36]["mode"] = 2
        self.assertEqual(self.poll(4)[0], pgm.DOWN)
        self.s["transition"] = "scoreboard"
        self.assertEqual(self.poll(5)[0], pgm.LEFT)
        self.s["transition"] = None
        self.m[28]["mode"] = 8
        self.assertEqual(self.poll(6)[0], pgm.LEFT)

    def test_two_sided_archers_only_move_an_available_seat(self):
        self.s.update(phase_byte=2, section_signal=4, enemies=[])
        self.s["sprites"][0][5] = 0
        self.foe(1, 60, 112, 177, 0x4ECB4A)
        self.assertEqual(self.poll(1)[0], pgm.LEFT)
        self.foe(2, 60, 325, 188, 0x4E8C09, 2, True)
        self.p["open_panel"] = "items"
        self.assertEqual(self.poll(2)[0], pgm.LEFT)
        self.p["open_panel"] = None
        self.assertEqual(self.poll(3, (pgm.B, 0)), (pgm.B, 0))
        self.m[28]["world_y"] = 134
        self.assertEqual(self.poll(4)[0], pgm.LEFT)
        self.m[28]["world_y"] = 177
        self.assertEqual(self.poll(5), (pgm.DOWN, pgm.RIGHT))
        self.s["pause_combat"] = True
        self.assertEqual(self.poll(6)[0], pgm.LEFT)

    def test_refilled_seal_does_not_imply_a_clear_armory(self):
        self.s.update(phase_byte=6, section_signal=0, chests=[], drops=[])
        self.ai.vault_at = 20
        stack(self.p, live_items.XIAHOU_SEAL, 2)
        self.m[36].update(world_x=337, world_y=163)
        self.m[37].update(world_x=179, world_y=161, mode=2)
        self.ai.enemy_hp = {2: dict(hp=13, role=59, visible=False)}
        action = self.ai._vault(50, self.s, self.m[36], self.m[37], [])
        self.assertNotEqual(action, (pgm.RIGHT, pgm.LEFT))
        self.assertIsNone(self.ai.lock_at)
        self.assertEqual(self.ai.refilled, 50)
        self.assertIsNone(self.ai._vault(51, self.s, self.m[36], self.m[37], [{}]))
        self.ai.enemy_hp.clear()
        self.assertEqual(self.ai._vault(75, self.s, self.m[36], self.m[37], []),
                         (pgm.RIGHT, pgm.LEFT))
        self.assertEqual(self.ai.lock_at, 75)


if __name__ == "__main__":
    unittest.main()
