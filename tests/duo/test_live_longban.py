"""Offline checks for the duo's Changban decisions, without game files."""
import unittest

if __package__:
    from . import live_duo, live_items, live_longban as lb, live_pack
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from .test_live_duo import pair, stack
else:
    import live_duo
    import live_items
    import live_longban as lb
    import live_pack
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
    from test_live_duo import pair, stack


class Route(unittest.TestCase):
    def setUp(self):
        self.s, self.c, self.m = pair()
        self.s.update(chapter=3, chapter_signal=3, section_signal=0, phase_byte=0, boss=None,
                      enemies=[], camera=dict(x=65, y=0))
        self.ai = live_duo.Controller()
        self.route = self.ai.changban
        self.one, self.two = self.s["players"].values()
        self.one.update(center_x=400, gauge_full=2, inventory_slot_count=0)
        self.two.update(center_x=405, gauge_full=3, inventory_slot_count=0)
        self.m[36].update(world_x=465, world_y=176)
        self.m[37].update(world_x=470, world_y=188)

    def go(self, f):
        return self.ai.decide(f, self.s, self.c, self.m)

    def survivor(self):
        self.s["players"].pop(2)
        self.c[37].update(hp=0)
        self.one.update(lives_with_current=1)
        self.c.pop(28)
        self.s.update(phase_byte=6, section_signal=1, camera=dict(x=461, y=0))
        self.m[36].update(world_x=709, world_y=177, mode=2, vertical_offset=0)
        self.c[33] = dict(role=53, form=53, hp=35)
        self.m[33] = dict(world_x=1045, world_y=240, mode=2, vertical_offset=0)

    def _counter(self, f, reaction=None):
        return self.route.priority(f, self.s, self.c, self.m, reaction or {})

    def _riders(self):
        self.s.update(phase_byte=0, section_signal=0, prompt=None, pause_combat=False,
                      sprites=[[0, 0, 48, 64, 1, 0, 0]], enemies=[], edge_attacks=[dict(slot=1)])
        self.c[36].update(role=5, form=5, hp=25)
        self.m[36].update(mode=2, vertical_offset=0)
        self.one.update(sprite_index=0, character_id=5, gauge_full=3)
        stack(self.one, lb.GOLD, 2)
        self.c[28].update(role=54, form=54, hp=25)
        self.m[28].update(world_x=590, world_y=180, mode=2, vertical_offset=0)

    def test_right_edge_throw_requires_refugee_exit_and_confirmed_item(self):
        self._riders()
        self.assertIsNone(self._counter(0))
        self.route.departed = 1
        self.assertIsNone(self._counter(2, {1: LEFT | C}))
        self.one["hud_item_id"] = live_items.WATER
        self.assertIsNone(self._counter(3))
        self.one["hud_item_id"] = lb.GOLD
        self.m[28]["vertical_offset"] = -20
        self.assertIsNone(self._counter(4))
        self.m[28]["vertical_offset"] = 0
        keys = [self._counter(f, {2: RIGHT | C})[1:] for f in range(5, 11)]
        self.assertEqual([k[0] for k in keys], [RIGHT]*4 + [D, 0])
        self.assertTrue(all(k[1] == RIGHT | C for k in keys))

    def test_no_throw_after_target_changes_lanes(self):
        self._riders()
        self.route.departed = 1
        for f in range(3, 7):
            self.assertEqual(self._counter(f)[1], RIGHT)
        self.m[28]["world_y"] += 40
        self.assertIsNone(self._counter(7))

    def test_approaching_group_needs_gauge_for_the_weapon_room(self):
        self._riders()
        self.route.departed = 1
        self.c[28]["hp"] = 90
        for i in (29, 30):
            self.c[i] = self.c[28].copy()
            self.m[i] = dict(self.m[28], world_x=735, mode=1)
        self.one["gauge_full"] = 2
        self.assertIsNone(self._counter(2))
        self.one["gauge_full"] = 3
        self.assertEqual([self._counter(f)[1] for f in range(3, 12)],
                         [RIGHT]*4 + [LEFT]*4 + [RIGHT | B])
        self.assertIsNone(self._counter(21))

    def test_single_scholar_exits_left_even_with_an_outside_rider(self):
        self.survivor()
        self.assertIsNone(self.route.entry)
        self.assertEqual(tuple(self.go(1)), (LEFT, 0))
        self.assertIn("枪房左侧", self.ai.label)
        self.s["section_signal"] = 2
        self.assertEqual(tuple(self.go(2)), (LEFT, 0))
        self.c[35] = dict(role=56, form=56, hp=21)
        self.m[35] = dict(world_x=647, world_y=177, mode=2, vertical_offset=0)
        self.go(3)
        self.assertNotIn("枪房左侧", self.ai.label)

    def test_a_missed_sprite_or_lost_position_does_not_make_a_single_survivor(self):
        self.survivor()
        for change in (dict(section_signal=0), dict(phase_byte=0), dict(chapter=2), dict(chapter_signal=2),
                       dict(pause_combat=True), dict(position_suspended=True), dict(prompt="dialogue"),
                       dict(transition="scene"), dict(boss=dict(name="张郃"))):
            self.assertFalse(self.route.scholar_alone(dict(self.s, **change), self.c, self.m))
        for k in (37, 38, 39):
            self.assertFalse(self.route.scholar_alone(self.s, {**self.c, k: dict(hp=2)}, self.m))
        for change in (dict(role=13), dict(form=9), dict(hp=0)):
            self.assertFalse(self.route.scholar_alone(self.s, {**self.c, 36: dict(self.c[36], **change)}, self.m))
        for change in (dict(character_id=11), dict(position_valid=False), dict(open_panel="items")):
            ps = {1: dict(self.one, **change)}
            self.assertFalse(self.route.scholar_alone(dict(self.s, players=ps), self.c, self.m))
        self.assertFalse(self.route.scholar_alone(self.s, self.c, {}))

    def test_fight_the_last_room_guard_before_crossing_the_room_for_a_drop(self):
        self.survivor()
        self.one.update(center_x=248, lane_y=163, hp_pixels=37, hp_width=88)
        self.c[30] = dict(role=56, form=56, hp=21)
        self.m[30] = dict(world_x=647, world_y=177, mode=2, vertical_offset=0, attack_group=0)
        self.s.update(enemies=[dict(slot=3, center_x=186, lane_y=163, xywh=[154, 108, 64, 55],
                                    sprite_index=1, is_boss=False, shape=2)],
                      drops=[dict(center_x=364, lane_y=164, item_id="0x0224", kind="inventory")])
        self.assertIn(1, live_items.allocate({1: self.one}, self.s["drops"], self.s["enemies"]))
        self.go(24)
        self.assertNotIn("分配拾取", self.ai.label)
        self.assertNotIn("枪房左侧", self.ai.label)
        self.s["drops"][0].update(observed_heal_pixels=16)
        self.go(25)
        self.assertIn("分配拾取", self.ai.label)

    def test_plan_before_the_first_action_and_reserve_a_slot(self):
        self.s["transition"] = "scene"
        self.assertEqual(self.go(5), (0, 0))
        self.assertEqual(self.route.plan, 5)
        self.two.update(item_candidates=[dict(id="0x022A", count=1)], inventory_slot_count=7)
        self.assertTrue(self.route.reserve(self.two, dict(kind="inventory", item_id="0x0223")))
        for code in (lb.GOLD, lb.SPEAR):
            self.assertFalse(self.route.reserve(self.two, dict(kind="inventory", item_id=code)))
        self.assertFalse(self.route.reserve(self.two, dict(kind="score")))
        self.assertIsNone(self.route.report()["in_bag_at"])

    def test_moving_camera_does_not_trigger_retreat(self):
        for f in range(56):
            self.s["camera"]["x"] += 1
            self.assertTrue(all(k & RIGHT for k in self.go(f)))
        self.assertFalse(self.route.edge.active)

    def test_locked_edge_releases_at_the_center_and_a_threat_interrupts(self):
        for f in range(12):
            self.assertTrue(all(k & RIGHT for k in self.go(f)))
        self.assertEqual(self.go(12), (LEFT, LEFT))
        self.one["center_x"], self.two["center_x"] = 210, 253
        self.assertEqual(self.go(13), (0, 0))
        self.assertEqual(self.route.edge.recovered, {1: 13, 2: 13})
        self.s["enemies"] = [dict(slot=1, center_x=318, lane_y=165,
                                  xywh=[276, 100, 80, 60], is_boss=False)]
        self.go(14)
        self.assertNotIn("中场观察", self.ai.label)
        self.s["enemies"] = []
        self.assertTrue(all(k & RIGHT for k in self.go(15)))

    def test_bridge_retreat_before_the_carts_but_not_on_the_well_rim(self):
        self.s.update(phase_byte=1, section_signal=1)
        for f in range(6):
            self.assertIsNone(self.route.edge.poll(f, self.s, self.one, 1))
        self.assertEqual(self.route.edge.poll(6, self.s, self.one, 1)[0], LEFT)
        self.s["well"] = dict(rim={})
        self.assertIsNone(self.route.edge.poll(7, self.s, self.one, 1))

    def test_door_and_non_changban_scene_do_not_trigger_edge_actions(self):
        for area, exit_hint in (((2, 0), None), ((3, 1), None), ((3, 0), "right")):
            self.s.update(chapter=area[0], phase_byte=area[1], exit_hint=exit_hint)
            for f in range(80):
                self.assertIsNone(self.route.edge.poll(f, self.s, self.one, 1))

    def test_escort_requires_elder_and_soldiers_and_spares_last_bar(self):
        self.s["camera"]["x"] = 377
        self.s["sprites"] = [(200, 100, 64, 48, 6, 0, 0x555BD7)]
        self.go(0)
        self.assertIsNone(self.route.elder)
        self.s["sprites"] = [[0]*7, (130, 100, 64, 48, 6, 1, 0x555BD7)]
        self.go(1)
        self.assertEqual(self.route.elder, 1)
        self.assertIsNone(self.route.attack)
        self.c.update({i: dict(role=58, hp=55) for i in range(28, 32)})
        self.go(2)
        self.assertIsNone(self.route.attack)  # Off-screen enemies are not a cue.
        self.s["enemies"] = [dict(slot=i, center_x=415, lane_y=self.one["lane_y"], is_boss=False,
                                   xywh=[395, 135, 40, 42]) for i in range(1, 5)]
        self.m[36].update(mode=2)
        self.assertEqual(self.go(3)[0], RIGHT)
        for f in range(4, 11):
            self.assertFalse(self.go(f)[1] & B)
        first, second = self.go(11)
        self.assertEqual(first, RIGHT | B)
        self.assertFalse(second & B)
        self.one["gauge_full"] = 1
        for f in range(12, 63):
            self.assertFalse(any(key & B for key in self.go(f)))

    def test_escort_returns_to_ordinary_combat_without_spare_energy(self):
        self.one["gauge_full"] = self.two["gauge_full"] = 1
        self.s["sprites"] = [(200, 100, 64, 48, 6, 1, 0x555BD7)]
        self.c.update({i: dict(role=58, hp=55) for i in range(28, 32)})
        self.assertIsNone(self.route._escort(20, self.s, self.c, self.s["players"], self.m[36], self.m[37]))
        self.assertIsNone(self.route.attack)

    def test_facing_away_turns_before_the_cast(self):
        self.s["sprites"] = [[0]*5+[1, 0], (130, 100, 64, 48, 6, 1, 0x555BD7)]
        self.c.update({i: dict(role=58, hp=55) for i in range(28, 32)})
        self.s["enemies"] = [dict(slot=i, center_x=415, lane_y=self.one["lane_y"], is_boss=False,
                                   xywh=[395, 135, 40, 42]) for i in range(1, 5)]
        self.m[36].update(mode=2)
        actions = [self.go(f) for f in range(56)]
        self.assertEqual([a for a, _ in actions[:12]], [RIGHT]*4 + [LEFT]*4 + [RIGHT | B]*4)
        self.assertFalse(any(b & B for _, b in actions))
        self.assertFalse(any(a & B for a, _ in actions[12:]))

    def test_elder_protection_includes_short_gaps_and_directed_attacks(self):
        self.one.update(center_x=288, lane_y=155)
        self.s["sprites"] = [(200, 100, 64, 48, 6, 1, 0x555BD7)]
        self.route.observe(20, self.s)
        check = self.route.crosses_escort
        self.assertTrue(check(20, self.one, A, 105))
        self.assertTrue(check(30, self.one, LEFT | A, 105))
        self.assertFalse(check(31, self.one, LEFT | A, 105))
        self.assertFalse(check(21, self.one, RIGHT | A, 105))
        self.assertFalse(check(21, self.one, LEFT | C, 105))
        self.one.update(center_x=400)
        self.assertFalse(check(21, self.one, LEFT | A, 105))
        self.assertTrue(check(21, self.one, LEFT | A, 295))
        self.one.update(lane_y=210)
        self.assertFalse(check(21, self.one, LEFT | A, 295))

    def test_confirm_thanks_and_gift_separately_from_departure(self):
        self.route.elder = 12
        self.s["sprites"] = [(-36, 100, 64, 48, 6, 1, 0x555BD7)]
        self.route.observe(32, self.s)
        self.s.update(prompt="dialogue", sprites=[(0, 0, 80, 64, 30, 0, 0x68A82B)])
        self.route.observe(33, self.s)
        self.assertEqual(self.route.departed, 32)
        self.assertIsNone(self.route.thanked)
        stack(self.two, lb.MILITIA)
        self.s["sprites"] = [(0, 0, 80, 64, 30, 0, 0x68A6E7)]
        self.route.observe(50, self.s)
        self.assertEqual(self.route.thanked, 50)
        self.s.update(prompt=None, drops=[dict(item_id=lb.MILITIA)])
        self.route.observe(62, self.s)
        self.assertEqual(self.route.gift, 62)
        self.assertIsNone(self.route.collected)
        stack(self.two, lb.MILITIA, 2)
        self.s["drops"] = []
        self.route.observe(84, self.s)
        self.assertEqual(self.route.report()["militia_received"], dict(seat=2, frame=84))

    def test_grass_door_follows_the_first_seat_even_before_scroll_finishes(self):
        self.s.update(section_signal=1, timer_hint=10, camera=dict(x=1013, y=0))
        self.route.elder = 1
        self.m[36].update(world_x=1228, world_y=164)
        self.m[37].update(world_x=1405, world_y=182)
        follow = lambda f, guarded=(): self.route.follow_at_door(f, self.s, self.c, self.m, guarded)
        self.assertIsNone(follow(80, {2}))
        self.s["timer_hint"] = 70
        self.assertIsNone(follow(81))
        self.s["timer_hint"] = 10
        self.assertEqual(follow(100)[1:], (0, LEFT))
        self.s["players"].pop(1)
        self.m[37]["world_x"] = 1184
        self.assertEqual(follow(108)[1:], (0, UP))
        self.assertEqual(self.route.entry, 100)
        self.assertIsNone(follow(740))
        self.c[36]["hp"] = 0
        self.assertIsNone(follow(110))

    def test_grass_door_does_not_replace_an_existing_route_or_menu(self):
        self.s.update(section_signal=1, timer_hint=9, camera=dict(x=1003, y=0))
        self.route.elder = 1
        self.m[37].update(world_x=1183, world_y=160)
        self.m[36].update(world_x=1040, world_y=175)
        self.one.update(open_panel="items")
        follow = lambda: self.route.follow_at_door(100, self.s, self.c, self.m, ())
        self.assertIsNone(follow())
        self.one.update(open_panel=None)
        self.route.entry = 85
        self.assertIsNone(follow())
        self.route.entry = None
        self.assertEqual(follow()[1:], (RIGHT, 0))

    def test_door_accepts_both_ends_of_a_running_step(self):
        self.s.update(section_signal=1, camera=dict(x=1029, y=0))
        self.route.elder = 12
        self.m[36].update(world_x=1176, world_y=168)
        self.m[37].update(world_x=1184, world_y=168)
        self.assertEqual(self.go(40), (UP, UP))
        self.m[36].update(world_x=1175)
        self.m[37].update(world_x=1185)
        self.assertEqual(self.go(41), (RIGHT, LEFT))

    def test_lone_hero_can_return_for_pursuers_but_cannot_abandon_adou(self):
        self.s.update(phase_byte=1, section_signal=3, camera=dict(x=1583, y=0),
                      well=dict(rim=dict(world_x=1962, position_valid=True)))
        self.m[37].update(world_x=1871, mode=2)
        self.c[36]["hp"] = 0
        self.c[32] = dict(role=56, hp=24)
        self.s["players"].pop(1)
        self.assertEqual(self.go(1), (0, LEFT))
        self.s["well"] = {}
        self.m[37]["world_x"] = 1440
        self.assertEqual(self.go(2), (0, LEFT))
        self.assertIsNone(self.route.regroup(3, self.s, self.c, self.s["players"], self.m, [dict(slot=4)]))
        self.assertIsNone(self.route.return_from_well)
        self.m[37]["world_x"] = 1871
        self.s["well"] = dict(rim=dict(world_x=1962, position_valid=True))
        for signal in ("adou", "entry_arrow"):
            self.s["well"][signal] = dict(sprite_index=4)
            self.assertIsNone(self.route.regroup(4, self.s, self.c, self.s["players"], self.m, []))
            del self.s["well"][signal]
        self.c[32]["hp"] = 0
        self.assertIsNone(self.route.regroup(5, self.s, self.c, self.s["players"], self.m, []))

    def cart_ready(self):
        self.s.update(phase_byte=1, section_signal=2,
                      road_carts=[dict(xywh=[435, 100, 192, 73], world_y=190, position_valid=True)])
        self.one.update(lives_with_current=2)
        self.two.update(weapon_id_hint="0x0243", lives_with_current=1)
        self.m[37]["vertical_offset"] = 0
        self.c[36]["hp"], self.c[37]["hp"] = 48, 20
        return self.route.well

    def test_line_up_before_the_well_scrolls_into_view_without_jumping_early(self):
        self.well_scene()
        self.one.update(lives_with_current=1)
        self.two.update(lives_with_current=1, weapon_id_hint="0x0243")
        self.c[37]["hp"] = 3
        self.s["well"]["rim"].update(position_valid=False, world_y=180)
        self.m[37].update(world_x=1868, world_y=180, mode=2, vertical_offset=0)
        w = self.route.well
        self.assertTrue(w.align_runner(self.s, self.c, self.m))
        self.assertFalse(w.jump)
        self.assertIsNone(w.rim_seen)
        self.s["pause_combat"] = True
        self.assertFalse(w.align_runner(self.s, self.c, self.m))
        self.s["pause_combat"] = False
        self.m[37]["world_y"] = 168
        self.assertFalse(w.align_runner(self.s, self.c, self.m))
        self.m[37]["world_y"] = 200
        self.m[37]["world_x"] = 2012
        self.assertFalse(w.align_runner(self.s, self.c, self.m))
        self.m[37]["world_x"] = 1868
        self.s["well"]["rim"].pop("world_x")
        self.assertFalse(w.align_runner(self.s, self.c, self.m))

    def test_block_cart_with_reserve_only_when_approach_is_verified(self):
        w = self.cart_ready()
        def screen(f, reason="冲车逼近，原地起跳"):
            return w.screen_cart(f, self.s, self.c, self.m, reason)
        self.assertIsNone(screen(5, "近身迎击"))
        self.assertIsNone(screen(6, "先松开方向，避免误出耗气招"))
        self.s["road_carts"][0]["world_y"] = 130
        self.assertIsNone(screen(7))
        self.s["road_carts"][0]["world_y"] = 185
        self.two["lives_with_current"] = 2
        self.assertIsNone(screen(8))
        self.two["lives_with_current"] = 1
        self.assertEqual(screen(10), RIGHT | C)
        self.assertEqual(screen(31, None), RIGHT | C)
        self.assertIsNone(screen(32))
        self.assertIsNone(screen(141))
        self.assertEqual(screen(142), RIGHT | C)
        self.s["well"] = {"rim": {}}
        self.assertIsNone(screen(143))

    def test_wounded_rescuer_covers_already_grounded_partner_at_rim(self):
        w = self.cart_ready()
        self.assertEqual(w.screen_cart(1, self.s, self.c, self.m, "冲车逼近，原地起跳"), RIGHT | C)
        self.well_scene()
        self.m[36].update(world_x=1806, world_y=212, vertical_offset=0)
        self.m[37].update(world_x=1871, world_y=168, mode=2, vertical_offset=0)
        self.c[36]["hp"] = 5
        w.rim_seen, w.wait, w.cover = 400, 170, 100
        w.edge, w.lane, w.child = 1871, 168, (1812, 185)
        def keys(f):
            return w.surface(f, self.s, self.c, self.m, {})[1:]
        self.assertEqual(keys(400), (LEFT | A, RIGHT))
        self.assertEqual(keys(463)[1], RIGHT)
        self.assertEqual(keys(464)[1], RIGHT | B)
        self.assertEqual(keys(468)[1], RIGHT)
        self.assertEqual(w.jump, {2: 464})
        self.assertFalse(w.descended)

    def well_scene(self):
        self.s.update(phase_byte=1, section_signal=4, camera=dict(x=1583, y=0),
                      well=dict(rim=dict(world_x=1962, position_valid=True),
                                adou=dict(world_x=1812, world_y=185, position_valid=True)),
                      sprites=[(35, 139, 64, 27, 7, 0, 0x56800A)])
        self.m[36].update(world_x=1871, world_y=160, mode=2)
        self.c[32] = dict(role=56, hp=3)
        self.one["score"] = 1927100

    def test_adou_requires_both_the_pickup_notice_and_the_score(self):
        self.well_scene()
        self.assertEqual(self.go(10), (LEFT | DOWN, 0))
        self.m[36].update(world_x=1814, world_y=183)
        self.assertEqual(self.go(11), (A, 0))
        self.s["well"]["adou_notice"] = dict(sprite_index=8)
        self.go(12)
        self.assertIsNone(self.route.adou_saved)
        self.one["score"] += 600000
        self.assertEqual(self.go(13), (LEFT, LEFT))
        self.assertEqual(self.route.report()["adou_score_at"], 13)

    def test_survivor_follows_an_empty_return_arrow_through_a_blink(self):
        for seat in (1, 2):
            self.setUp()
            self.well_scene()
            del self.s["well"]["adou"]
            self.c[32]["hp"] = self.c[35+(3-seat)]["hp"] = 0
            del self.s["players"][3-seat]
            self.m[35+seat].update(world_x=1871, world_y=172, vertical_offset=0)
            expected = (LEFT, 0) if seat == 1 else (0, LEFT)
            self.assertEqual(self.go(5), expected)
            self.s["sprites"] = []
            self.assertEqual(self.go(6), expected)
            self.assertIsNone(self.route.regroup(7, self.s, self.c, self.s["players"], self.m,
                                                 [dict(slot=2)]))
            self.assertIsNone(self.route.regroup(8, self.s, self.c, self.s["players"], self.m, []))

    def test_arrow_alone_does_not_override_team_or_danger(self):
        self.well_scene()
        del self.s["well"]["adou"]
        self.c[32]["hp"] = 0
        self.m[37].update(world_x=1871, mode=2)
        def check():
            return self.route.regroup(1, self.s, self.c, self.s["players"], self.m, [])

        self.assertIsNone(check())
        del self.s["players"][1]
        self.assertIsNone(check())
        self.c[36]["hp"] = 0
        self.s["edge_attacks"] = [dict(slot=4)]
        self.assertIsNone(check())
        self.s["edge_attacks"] = []
        self.s["well"]["entry_arrow"] = dict(sprite_index=1)
        self.assertIsNone(check())
        del self.s["well"]["entry_arrow"]
        self.s["sprites"] = []
        self.assertIsNone(check())

    def test_blood_zhao_yun_can_rescue_only_after_partner_leaves(self):
        self.well_scene()
        self.c[32]["hp"] = self.c[36]["hp"] = 0
        del self.s["players"][1]
        self.m[37].update(world_x=1812, world_y=185, vertical_offset=0)
        self.two["score"] = 241100
        self.assertEqual(self.go(12), (0, A))
        self.s["well"]["adou_notice"] = dict(sprite_index=5)
        self.go(13)
        self.assertIsNone(self.route.adou_saved)
        self.two["score"] += 600000
        self.assertEqual(self.go(14), (0, LEFT))
        self.assertEqual(self.route.report()["adou_score_at"], 14)

    def test_adou_ignores_other_arrows_and_yields_to_enemies(self):
        self.well_scene()

        def attempt(f):
            return self.route.regroup(f, self.s, self.c, self.s["players"], self.m, [])

        self.s["well"]["entry_arrow"] = dict(sprite_index=5)
        self.assertIsNone(attempt(1))
        del self.s["well"]["entry_arrow"]
        left = self.s["sprites"].pop()
        self.assertIsNone(attempt(2))
        self.s["sprites"].append(left)
        self.s["enemies"] = [dict(slot=2)]
        self.assertIsNone(attempt(3))
        self.s["enemies"] = []
        self.assertIsNotNone(attempt(4))
        self.one["score"] += 600000
        self.assertIsNone(attempt(132))
        self.assertIsNone(self.route.adou_saved)

    def test_left_marker_works_beyond_the_rim_only_for_remaining_troops(self):
        self.well_scene()
        self.s.update(section_signal=3, well={}, sprites=[(25, 135, 80, 28, 7, 1, 0x5682B5)])
        self.c[32].update(role=58)
        self.assertEqual(self.go(1), (LEFT, LEFT))
        self.s["sprites"] = []
        self.assertEqual(self.go(2), (LEFT, LEFT))
        self.c[32]["hp"] = 0
        self.assertIsNone(self.route.regroup(3, self.s, self.c, self.s["players"], self.m, []))
        self.c[35] = dict(role=56, hp=24)
        self.s["sprites"] = [(25, 135, 80, 28, 7, 1, 0x5682B5)]
        self.assertEqual(self.go(4), (LEFT, LEFT))

    def test_cavalry_response_is_limited_to_its_wave(self):
        self.s.update(section_signal=1, camera=dict(x=460, y=0))
        self.route.elder = 10
        self.c[28] = dict(role=58, hp=120)
        self.m[36].update(world_x=850)
        self.m[37].update(world_x=720)
        self.assertEqual(self.go(100), (LEFT | DOWN, DOWN))
        self.m[36].update(world_y=222)
        self.m[37].update(world_y=222)
        self.assertEqual(self.go(101)[0], LEFT)
        self.s["camera"]["x"] = 725
        self.go(102)
        self.assertNotIn("骑兵来袭", self.ai.label)

    def test_living_rider_at_the_hut_allows_entry_before_the_camera_is_free(self):
        self.s.update(section_signal=1, camera=dict(x=959, y=0))
        self.m[36].update(world_x=1051, world_y=220)
        self.m[37].update(world_x=1101, world_y=221)
        self.route.elder = 50
        self.c[30] = dict(role=54, form=54, hp=0)
        self.go(100)
        self.assertIsNone(self.route.entry)
        self.c[30]["hp"] = 48
        self.assertEqual(self.go(101), (RIGHT, RIGHT))
        self.assertEqual(self.route.entry, 101)

    def test_skip_spear_detour_with_a_spare_even_if_seven_slots_are_free(self):
        self.s.update(section_signal=1, camera=dict(x=1024, y=0))
        self.m[36].update(world_x=1230)
        self.m[37].update(world_x=1179)
        self.route.elder = 15
        stack(self.two, "0x023F")
        self.go(240)
        self.assertIsNone(self.route.entry)

    def test_hut_entry_checks_capacity_and_each_seat_position(self):
        self.s.update(section_signal=1, camera=dict(x=1024, y=0))
        self.m[36].update(world_x=1230)
        self.m[37].update(world_x=1179)
        self.route.elder = 15
        self.two["inventory_slot_count"] = 8
        self.go(240)
        self.assertIsNone(self.route.entry)
        self.two["inventory_slot_count"] = 0
        self.assertEqual(self.go(241), (LEFT, UP))
        self.assertEqual(self.route.entry, 241)
        self.assertIsNone(self.route.issue)
        self.assertIsNone(self.route.inside)

    def enter(self):
        self.route.entry = 1
        self.s.update(phase_byte=6, camera=dict(x=256, y=16), section_signal=1,
                      chests=[dict(style="wood", world_x=704, world_y=220)])
        self.c[28] = dict(role=56, hp=80)
        self.m[36].update(world_x=384, world_y=194)
        self.m[37].update(world_x=409, world_y=216)
        stack(self.two, lb.GOLD, 5)

    def test_room_retries_left_after_guard_clears(self):
        self.enter()
        self.route.inside, self.route.leave = 2, 18
        self.s["enemies"] = [dict(slot=1, xywh=[100, 120, 80, 64], lane_y=184)]
        self.assertIsNone(self.route._room(420, self.s, self.c, self.m[36], self.m[37]))
        self.c[28]["hp"] = 0
        self.assertEqual(self.go(421), (LEFT, LEFT))

    def test_right_chest_requires_confirmed_usable_resources(self):
        self.enter()
        self.assertEqual(self.go(20), (LEFT, D))
        self.two["hud_item_id"] = live_items.WATER
        self.one["gauge_full"] = 1
        for f in range(21, 29):
            a, b = self.go(f)
            self.assertFalse(b & D)
            self.assertFalse(a & B)
        self.assertIsNone(self.route.received)
        self.s.update(chests=[], drops=[dict(kind="weapon", item_id=lb.SPEAR, center_x=300, lane_y=165)])
        self.go(29)
        self.assertEqual(self.route.ground, 29)
        self.assertIsNone(self.route.upgrade)

    def test_the_powder_panel_does_not_close_the_spear_menu(self):
        self.enter()
        self.two.update(weapon_id_hint="0x0242")
        stack(self.two, lb.SPEAR)
        for f in range(20, 45):
            self.assertEqual(self.go(f), (0, 0))
        self.assertEqual(self.go(45), (0, C))
        self.two.update(open_panel="items", panel_closed=False,
                        panel_slots=[dict(id=lb.SPEAR, selected=True, direction=7)])
        self.s["pause_combat"] = True
        for f in range(46, 66):
            self.go(f)
        self.assertEqual(self.go(66), (0, UP | LEFT))
        self.assertEqual(self.route.received, 20)
        self.c[37]["hp"] -= 5
        self.assertEqual(self.go(67), (0, 0))
        self.assertIsNotNone(self.route.issue)
        self.assertIsNone(self.route.upgrade.used)

    def test_wrong_room_and_unknown_starter_are_never_approved(self):
        stack(self.two, lb.SPEAR)
        self.two["weapon_id_hint"] = "0x0242"
        change = live_pack.Upgrade(0, 2, self.two)
        self.assertEqual(change.poll(25, self.s), 0)
        self.assertIsNotNone(change.failure)
        self.two["weapon_id_hint"] = None
        self.s["phase_byte"] = 6
        change = live_pack.Upgrade(0, 2, self.two)
        self.assertEqual(change.poll(25, self.s), 0)
        self.assertIsNotNone(change.failure)
        self.assertIsNone(change.discarded)

    def test_cao_ren_seal_goes_before_overlapping_food_and_scroll(self):
        seal = dict(kind="inventory", item_id=live_items.CAO_REN_SEAL, center_x=400, lane_y=165)
        food = dict(kind="meat_skewer", center_x=405, lane_y=160, observed_heal_pixels=20)
        scroll = dict(seal, item_id="0x0223", center_x=370)
        self.assertEqual(live_items.allocate(self.s["players"], [scroll, food, seal], []), {1: seal})
        self.one.update(center_x=391, lane_y=165)
        self.assertEqual(live_items.pickup(self.one, seal, 1), RIGHT)
        self.one["center_x"] = 400
        self.assertEqual(live_items.pickup(self.one, seal, 1), A)
