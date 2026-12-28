"""Exercise the collision and collection decisions without a cabinet."""
import unittest

if __package__:
    from .solo_blade import BLADE, Chase, items
    from .solo_xinye import Xinye
    from .test_solo_xinye import sample
    from .pgm import A, LEFT, RIGHT
else:
    from solo_blade import BLADE, Chase, items
    from solo_xinye import Xinye
    from test_solo_xinye import sample
    from pgm import A, LEFT, RIGHT


class Blade(unittest.TestCase):
    def setUp(self):
        self.player = dict(character_id=0, lives_with_current=2, item_candidates=[],
                           inventory_slot_count=0, center_x=220, lane_y=201)
        self.me = dict(mode=2, world_x=1210, world_y=201, vertical_offset=0)
        self.enemy = dict(self.me, mode=8, world_x=1296)
        self.bottle = dict(center_x=198, lane_y=201, item_id=items.WATER)
        self.blade = dict(center_x=302, lane_y=201, item_id=BLADE)
        self.floor = [self.bottle]
        self.chase = Chase()

    def step(self, frame, hp=84, foe=320, charge=(100, RIGHT)):
        return self.chase.decide(frame, dict(drops=self.floor), self.player,
                                 self.me, self.enemy, hp, foe, charge)

    def test_a_flickering_defeated_sprite_does_not_spend_the_two_attempts(self):
        for hero in (0, 9):
            city = Xinye()
            s, c, m = sample(hero)
            s["players"][1].update(panel_closed=True, weapon_id_hint="0x023D",
                                   item_candidates=[dict(id=BLADE, count=1, slot=1)],
                                   inventory_slot_count=1)
            city.decide(1, s, c, m)
            self.assertIsNone(city.equipment)
            s.update(phase_byte=6)
            for f in range(2, 26):
                s["enemies"] = [dict(slot=3)] if f in (6, 12, 19) else []
                city.decide(f, s, c, m)
                self.assertEqual(city.equipment.attempts, 0)
            self.assertIn("青龙偃月刀", city.decide(26, s, c, m)[1])
            self.assertEqual(city.equipment.attempts, 1)

    def test_flickering_order_tracks_the_room_and_the_actual_refill(self):
        city = Xinye()
        p = dict(self.player, position_valid=True, hp_pixels=88, center_x=270,
                 lane_y=170, inventory_slot_count=1,
                 item_candidates=[dict(slot=1, id=items.XIAHOU_SEAL, count=1)])
        s = dict(camera=dict(x=0), drops=[dict(kind="seal_refill", center_x=399, lane_y=164)])
        self.assertEqual(city._blade_writ(1, s, p), RIGHT)
        s.update(camera=dict(x=65), drops=[])
        self.assertEqual(city._blade_writ(2, s, p), RIGHT)
        p["center_x"] = 312
        self.assertEqual(city._blade_writ(3, s, p), A)
        self.assertEqual(city._blade_writ(4, s, p), 0)
        self.assertIsNone(city._blade_writ(8, s, p))
        s["drops"] = [dict(kind="seal_refill", center_x=334, lane_y=164)]
        self.assertEqual(city._blade_writ(9, s, p), A)
        p["item_candidates"][0]["count"] = 2
        self.assertIsNone(city._blade_writ(10, s, p))
        self.assertIsNone(city.writ)

    def test_no_order_when_bag_missing_or_room_changed(self):
        city = Xinye()
        city.writ = 25, 298, 148
        city._reset_room()
        self.assertIsNone(city.writ)
        s = dict(camera=dict(x=10), drops=[dict(kind="seal_refill", center_x=280, lane_y=128)])
        p = dict(self.player, position_valid=True, hp_pixels=1)
        self.assertIsNone(city._blade_writ(26, s, p))
        p["inventory_slot_count"] = 1
        self.assertIsNone(city._blade_writ(27, s, p))

    def test_follow_impact_only_when_the_bottle_and_health_agree(self):
        for f in range(114, 124):
            self.assertEqual(self.step(f)[0], 0)
        self.assertEqual(self.step(124)[0], RIGHT)
        for f in range(125, 155):
            self.step(f)
        self.assertEqual(self.step(155)[0], 0)
        self.assertEqual(self.step(156, foe=310)[0], RIGHT)
        self.assertEqual(self.chase.attempts, 2)

    def test_stop_on_interruption_or_attack(self):
        for why in ("hp", "lane", "attack", "gap", "owner"):
            self.setUp()
            self.step(118)
            if why == "lane":
                self.enemy["world_y"] += 37
            elif why == "attack":
                self.enemy["mode"] = 3
            elif why == "owner":
                self.player["character_id"] = 9
            self.assertIsNone(self.step(120 if why == "gap" else 119,
                                        hp=81 if why == "hp" else 84))
            self.assertTrue(self.chase.over)

    def test_never_treat_a_command_as_a_drop(self):
        self.floor.clear()
        self.assertIsNone(self.step(111))
        self.assertIsNone(self.step(113, charge=None))
        self.floor.append(self.bottle)
        self.assertIsNone(self.step(157))
        self.player["character_id"] = 1
        self.assertIsNone(self.step(120))

    def test_late_bottle_and_close_wall_recovery(self):
        self.floor.clear()
        self.assertIsNone(self.step(108))
        self.floor.append(self.bottle)
        for f in range(114, 150):
            self.step(f, charge=None)
        self.assertEqual(self.step(150, foe=310, charge=None)[0], RIGHT)
        for f in range(151, 158):
            self.step(f, foe=310, charge=None)
        self.enemy.update(mode=3, attack_group=6)
        self.assertEqual(self.step(158, foe=310, charge=None)[0], RIGHT | A)

    def test_the_last_steps_may_be_outside_the_right_edge(self):
        self.player.update(center_x=410, lane_y=173)
        self.blade.update(center_x=428, lane_y=173)
        self.floor = [self.blade]
        self.assertEqual(self.step(120)[0], A)

    def test_leave_space_for_the_blade_and_confirm_the_inventory(self):
        self.player.update(character_id=9)
        self.floor.append(self.blade)
        self.assertEqual(self.step(117)[0], LEFT)
        self.player.update(inventory_slot_count=7,
                           item_candidates=[dict(id=f"0x{0x0200+i:04X}", count=1) for i in range(7)])
        self.assertEqual(self.step(118)[0], RIGHT)
        self.player["center_x"] = 302
        self.assertEqual(self.step(119)[0], A)
        self.assertIsNone(self.step(304))
        self.player["item_candidates"].append(dict(id=BLADE, count=1))
        self.player["inventory_slot_count"] = 8
        self.assertIsNone(self.step(305))


if __name__ == "__main__":
    unittest.main()
