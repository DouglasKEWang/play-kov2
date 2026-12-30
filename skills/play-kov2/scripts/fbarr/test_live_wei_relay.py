"""State-only checks for the Wei ship. Do not infer a hit from the combo counter."""
import unittest

if __package__:
    from .live_wei_relay import WeiRelay, AxeReturn, BOOK, follow_deck_exit
    from .pgm import UP, DOWN, LEFT, RIGHT, A, B, C, D
else:
    from live_wei_relay import WeiRelay, AxeReturn, BOOK, follow_deck_exit
    from pgm import UP, DOWN, LEFT, RIGHT, A, B, C, D


class TestWeiRelay(unittest.TestCase):
    def setUp(self):
        def foot(x, y, mode=2):
            return dict(world_x=x, world_y=y, mode=mode, vertical_offset=0)

        def actor(role):
            return dict(role=role, form=role, hp=50)

        def player(hero, weapon):
            return dict(character_id=hero, weapon_id_hint=weapon, position_valid=True,
                        hp_pixels=50, lives_with_current=1, gauge_full=3, panel_closed=True,
                        sprite_index=0, inventory_slot_count=0, item_candidates=[])

        self.ai = WeiRelay()
        self.m = {36: foot(300, 218), 37: foot(300, 220), 29: foot(338, 220, 6)}
        self.c = {36: actor(5), 37: actor(13), 29: dict(actor(30), hp=1056)}
        self.one = player(5, "0x024C")
        self.two = player(11, "0x0243")
        self.select(BOOK, 1)
        self.s = dict(chapter=4, chapter_signal=4, phase_byte=15,
                      players={1: self.one, 2: self.two}, sprites=[(0,)*6],
                      boss=dict(name="牛金", slot=2), camera=dict(x=0))

    def test_temporarily_back_up_for_a_close_entry(self):
        self.m[29].update(world_x=500, world_y=236, mode=1)
        self.m[36].update(world_x=421, world_y=164)
        self.m[37].update(world_x=433, world_y=172)
        self.assertEqual(self.poll(10)[1:], (DOWN | LEFT, DOWN | LEFT))
        self.m[36]["world_x"], self.m[37]["world_x"] = 360, 379
        self.assertEqual(self.poll(11)[1:], (DOWN, DOWN))
        self.s["prompt"] = "dialogue"
        self.assertIsNone(self.poll(12))

    def test_exit_survives_a_disappearing_arrow(self):
        self.s.update(boss=None, camera={"x": 775}, phase_byte=11, timer_hint=9,
                      section_signal=2, wei_ship=dict(area="deck", ring=dict(stage="flat")))
        self.m[36].update(world_x=1108, world_y=170)
        self.m[37].update(world_x=1070, world_y=210)
        self.assertEqual(follow_deck_exit(self.s, self.c, self.m), (LEFT | DOWN, DOWN))
        self.s.update(phase_byte=12, wei_ship=None)
        self.assertIsNone(follow_deck_exit(self.s, self.c, self.m))
        self.m[37].update(world_y=317, vertical_offset=-120)
        self.assertEqual(follow_deck_exit(self.s, self.c, self.m), (LEFT | DOWN, 0))
        self.m[36]["world_x"] = 1067
        self.assertEqual(follow_deck_exit(self.s, self.c, self.m), (DOWN, 0))
        self.s["enemies"] = [dict(slot=1)]
        self.assertIsNone(follow_deck_exit(self.s, self.c, self.m))
        self.s["enemies"].clear()
        self.m[36].update(world_y=317, vertical_offset=-100)
        self.assertIsNone(follow_deck_exit(self.s, self.c, self.m))

    def test_early_exit_waits_for_one_confirmed_jumper(self):
        self.s.update(boss=None, camera={"x": 775}, phase_byte=12, timer_hint=8,
                      section_signal=1, wei_ship=None)
        self.m[36].update(world_x=1115, world_y=184)
        self.m[37].update(world_x=1090, world_y=213)
        self.assertIsNone(follow_deck_exit(self.s, self.c, self.m))
        self.m[37].update(world_y=317, vertical_offset=-100)
        self.assertEqual(follow_deck_exit(self.s, self.c, self.m), (LEFT | DOWN, 0))
        self.m[36]["world_x"] = 1065
        self.assertEqual(follow_deck_exit(self.s, self.c, self.m), (DOWN, 0))
        self.m[36].update(world_y=317, vertical_offset=-80)
        self.assertIsNone(follow_deck_exit(self.s, self.c, self.m))
        self.m[37].update(world_x=1046, world_y=175, vertical_offset=0)
        self.assertEqual(follow_deck_exit(self.s, self.c, self.m), (0, RIGHT | DOWN))

    def test_early_exit_rejects_other_rooms_and_danger(self):
        self.s.update(boss=None, camera={"x": 775}, phase_byte=12, timer_hint=8,
                      section_signal=1, wei_ship=None)
        self.m[36].update(world_x=1109, world_y=181)
        self.m[37].update(world_x=1390, world_y=317)
        for bad in (dict(timer_hint=None), dict(timer_hint=11), dict(timer_hint=0),
                    dict(section_signal=3), dict(phase_byte=11), dict(prompt="choice"),
                    dict(edge_attacks=[{}]), dict(enemies=[{}]), dict(transition="route")):
            with self.subTest(bad=bad):
                self.assertIsNone(follow_deck_exit({**self.s, **bad}, self.c, self.m))
        self.assertEqual(follow_deck_exit(dict(self.s, section_signal=2, timer_hint=None),
                                         self.c, self.m), (LEFT | DOWN, 0))
        self.one["open_panel"] = "items"
        self.assertIsNone(follow_deck_exit(self.s, self.c, self.m))

    def ground_sweep(self):
        self.c[29]["hp"] = 640
        self.m[29].update(world_x=360, world_y=220, mode=3, vertical_offset=0)
        self.s["enemies"] = [dict(is_boss=True, slot=2, palette=13, shape=0x2B522C)]
        return self.s["enemies"][0]

    def test_only_a_continuous_ground_sweep_holds_guard(self):
        icon = self.ground_sweep()
        self.assertEqual(self.poll(1)[1:], (RIGHT | C, RIGHT | C))
        self.m[29].update(world_x=261)
        icon["shape"] = 0x2B5546
        self.assertEqual(self.poll(2)[1:], (LEFT | C, LEFT | C))
        self.m[37].update(mode=8)
        self.assertEqual(self.poll(3)[1:], (LEFT | C, 0))
        self.m[37].update(mode=2)
        icon["shape"] = 0x2B587E
        self.assertEqual(self.poll(4)[1:], (LEFT | C, 0))
        self.c[36]["hp"] -= 1
        self.assertIsNone(self.poll(5))

    def test_niu_needs_a_fresh_windup_after_a_gap_or_end(self):
        icon = self.ground_sweep()
        self.assertIsNotNone(self.poll(1))
        icon["shape"] = 0x2B5546
        self.assertIsNone(self.poll(3))
        self.assertIsNone(self.poll(4))
        icon["shape"] = 0x2B522C
        self.assertIsNotNone(self.poll(5))
        icon["shape"] = 0x2A080B
        self.assertIsNone(self.poll(6))
        icon["shape"] = 0x2B5546
        self.assertIsNone(self.poll(7))

    def test_niu_guard_expires_on_a_frozen_windup(self):
        self.ground_sweep()
        self.assertIsNotNone(self.poll(0))
        for frame in range(1, 42):
            self.assertIsNotNone(self.poll(frame))
        self.assertIsNone(self.poll(42))
        self.assertIsNone(self.poll(43))

    def test_niu_guard_rejects_other_actors_and_loses_the_tail(self):
        icon = self.ground_sweep()
        for obj, key, bad in (
                (icon, "palette", 9), (icon, "slot", 3), (icon, "is_boss", False),
                (self.m[29], "mode", 6), (self.m[29], "vertical_offset", -1),
                (self.c[29], "role", 39), (self.c[29], "hp", 1056),
                (self.s, "phase_byte", 14), (self.s, "transition", "room"),
                (self.s, "second_boss", True), (self.s, "pause_combat", True),
                (self.one, "weapon_id_hint", None), (self.two, "open_panel", "items")):
            with self.subTest(key=key):
                self.ai = WeiRelay()
                icon["shape"] = 0x2B522C
                self.assertIsNotNone(self.poll(0))
                before, obj[key] = obj.get(key), bad
                self.assertIsNone(self.poll(1))
                obj[key] = before
                icon["shape"] = 0x2B5546
                self.assertIsNone(self.poll(2))

    def test_niu_guard_keeps_lift_and_distant_actors_alone(self):
        self.ground_sweep()
        self.m[36]["world_x"] = 110
        self.m[37]["world_y"] = 140
        self.assertIsNone(self.poll(1))
        self.ai = WeiRelay()
        self.m[36]["world_x"] = 300
        self.m[37]["world_y"] = 220
        self.ai.start = 2
        self.assertIsNone(self.ai._niu_guard(3, self.s, self.c, self.m))

    def test_niu_animating_without_a_sprite_is_not_a_guard_signal(self):
        icon = self.ground_sweep()
        self.assertIsNotNone(self.poll(0))
        self.s["enemies"] = []
        self.assertIsNone(self.poll(1))
        self.s["enemies"] = [icon]
        icon["shape"] = 0x2B587E
        self.assertIsNone(self.poll(2))

    def test_niu_damaged_or_skipped_animation_stops_guard(self):
        icon = self.ground_sweep()
        self.assertIsNotNone(self.poll(0))
        icon["shape"] = 0x2B587E
        self.assertIsNone(self.poll(1))
        icon["shape"] = 0x2B522C
        self.assertIsNotNone(self.poll(2))
        icon["shape"] = 0x2B5546
        self.c[29]["hp"] -= 12
        self.assertIsNone(self.poll(3))

    def rise(self, shape):
        icon = self.ground_sweep()
        self.c[29]["hp"] = 300
        self.m[29]["mode"] = 8
        icon["shape"] = shape
        return icon

    def test_only_the_seat_in_the_path_of_a_confirmed_rush_breaks_out(self):
        icon = self.rise(0x2A5FE9)
        self.m[37]["world_y"] = 166
        self.assertIsNone(self.poll(0))
        self.m[29].update(mode=3, world_x=354)
        icon["shape"] = 0x2B1574
        self.assertEqual(self.poll(1)[1:], (A | B, 0))
        self.assertIsNone(self.poll(2))

    def test_rush_requires_motion_towards_a_grounded_healthy_defender(self):
        for dx, hp, frame in ((6, 37, 1), (-6, 16, 1), (-6, 37, 3)):
            self.ai = WeiRelay()
            icon = self.rise(0x2A5FE9)
            self.m[37]["vertical_offset"] = -12
            self.c[36]["hp"] = hp
            self.assertIsNone(self.poll(0))
            self.m[29].update(mode=3, world_x=360+dx)
            icon["shape"] = 0x2B1574
            self.assertIsNone(self.poll(frame))

    def test_close_recovery_counter_needs_surplus_and_never_repeats(self):
        self.rise(0x2A65C7)
        self.two["gauge_full"] = 2
        self.assertIsNone(self.poll(0))
        self.two["gauge_full"] = 3
        self.m[37]["world_x"] = 180
        self.assertIsNone(self.poll(1))
        self.m[37]["world_x"] = 315
        for frame in range(2, 10):
            self.assertEqual(self.poll(frame)[1:], (0, LEFT if frame < 6 else RIGHT | B))
        self.assertIsNone(self.poll(10))
        self.assertIsNone(self.poll(11))

    def test_niu_counter_aborts_on_interruptions(self):
        for change in ("damage", "gap", "air", "panel"):
            self.ai = WeiRelay()
            self.two.update(open_panel=None, panel_closed=True)
            self.rise(0x2A65C7)
            self.assertIsNotNone(self.poll(0))
            if change == "damage":
                self.c[37]["hp"] -= 1
            elif change == "air":
                self.m[29]["vertical_offset"] = -5
            elif change == "panel":
                self.two.update(open_panel="items", panel_closed=False)
            self.assertIsNone(self.poll(2 if change == "gap" else 1))

    def test_niu_rechecks_the_lane_and_meter_on_the_b_frame(self):
        cases = (
            (self.m[29], "world_x", 248), (self.m[29], "world_x", 381),
            (self.m[29], "world_x", 314), (self.m[29], "world_y", 238),
            (self.two, "panel_closed", False), (self.two, "open_panel", "items"),
            (self.two, "gauge_full", 2), (self.two, "gauge_full", None),
            (self.m[37], "mode", 6), (self.c[29], "hp", 285),
        )
        for unit, key, changed in cases:
            with self.subTest(field=key, value=changed):
                self.ai = WeiRelay()
                self.rise(0x2A65C7)
                for frame in range(4):
                    self.assertEqual(self.poll(frame)[1:], (0, LEFT))
                before, unit[key] = unit.get(key), changed
                self.assertIsNone(self.poll(4))
                unit[key] = before
                self.assertIsNone(self.poll(5))

    def test_drake_follows_coordinates_when_the_back_input_flips_the_portrait(self):
        self.rise(0x2A65C7)
        self.assertEqual(self.poll(0)[1:], (0, LEFT))
        self.s["sprites"] = [(0, 0, 0, 0, 0, 1)]
        for frame in range(1, 4):
            self.assertEqual(self.poll(frame)[1:], (0, LEFT))
        self.assertEqual(self.poll(4)[1:], (0, RIGHT | B))

    def test_drake_can_aim_left_but_cancels_if_the_target_crosses_right(self):
        self.rise(0x2A65C7)
        self.m[29]["world_x"] = 242
        self.s["sprites"] = [(0, 0, 0, 0, 0, 1)]
        for frame in range(4):
            self.assertEqual(self.poll(frame)[1:], (0, RIGHT))
        self.m[29]["world_x"] = 355
        self.assertIsNone(self.poll(4))

    def close_axe(self):
        self.s.update(chapter=5, chapter_signal=5, phase_byte=0, camera={"x": 577},
                      boss={"name": "徐晃", "slot": 1})
        self.select("0x0226", 2)
        self.c[28] = dict(role=39, form=39, hp=1056)
        self.m[28] = dict(world_x=1084, world_y=210, vertical_offset=-94, mode=1)
        self.m[36].update(world_x=991, world_y=184)
        self.m[37].update(world_x=992, world_y=206)

    def test_close_axe_steps_back_before_the_ordinary_lift(self):
        self.close_axe()
        self.assertEqual(self.poll(0)[1:], (LEFT | UP, LEFT | UP))
        self.assertIsNone(self.ai.start)
        self.m[28].update(world_x=890, vertical_offset=0)
        self.s["camera"]["x"] = 518
        self.m[36].update(world_x=800, world_y=176)
        self.m[37].update(world_x=762, world_y=160)
        self.assertEqual(self.poll(1)[1:], (LEFT, 0))
        self.m[36].update(world_x=705)
        self.assertEqual(self.poll(2)[1:], (0, 0))
        self.assertIsNotNone(self.ai.appeared)
        self.assertIsNone(self.ai.start)

    def test_axe_escape_does_not_open_on_the_ground_with_a_book_or_at_distance(self):
        self.close_axe()
        for actor, key, bad in (
                (self.m[28], "vertical_offset", 0), (self.m[28], "world_x", 1104),
                (self.m[37], "world_y", 170), (self.two, "gauge_full", 1),
                (self.c[28], "form", 30), (self.two, "open_panel", "items")):
            before, actor[key] = actor.get(key), bad
            self.assertIsNone(self.ai._close_axe(1, self.s, self.c, self.m))
            actor[key] = before
        self.select(BOOK, 1)
        self.assertIsNone(self.ai._close_axe(1, self.s, self.c, self.m))

    def test_axe_escape_stops_on_damage_gap_or_timeout(self):
        self.close_axe()
        self.assertIsNotNone(self.poll(0))
        self.c[36]["hp"] -= 1
        self.assertIsNone(self.poll(1))
        self.assertIsNone(self.poll(2))
        self.ai = WeiRelay()
        self.assertIsNotNone(self.poll(0))
        self.assertIsNone(self.poll(2))
        self.ai = WeiRelay()
        for f in range(115):
            self.assertIsNotNone(self.poll(f))
        self.assertIsNone(self.poll(115))
        self.assertIsNone(self.poll(116))

    def wide_landing(self, hp=765, dx=334):
        self.close_axe()
        self.select("0x022D", 7)
        self.c[28]["hp"] = hp
        self.m[36].update(world_x=762, world_y=180)
        self.m[37].update(world_x=759, world_y=168)
        self.m[28].update(world_x=762+dx, mode=8, vertical_offset=0)
        self.s["boss"]["slot"] = None
        self.ai.room = (5, 0)
        self.ai.last, self.ai.start, self.ai.tap, self.ai.back = 499, 44, 271, 444
        self.ai.team_hp, self.ai.bars = (50, 50), 3
        self.one["gauge_full"] = self.two["gauge_full"] = 2
        self.ai.book = False
        self.ai.launch_hp = 1037
        self.ai.paid = self.ai.landed = self.ai.confirmed = True

    def returning_axe(self, hp=765):
        self.wide_landing(hp)
        self.assertEqual(self.poll(500)[1:], (0, 0))
        self.s["boss"]["slot"] = 1
        self.m[28].update(world_x=826, mode=2)

    def test_ground_return_needs_live_wide_landing(self):
        self.returning_axe()
        self.assertEqual(self.poll(501)[1:], (UP, 0))
        for i in range(502, 505):
            self.m[28]["world_x"] -= 2
            self.assertEqual(self.poll(i)[1:], (UP, 0))
        self.assertEqual(self.poll(505)[1:], (DOWN | B, 0))
        self.assertIsNone(self.ai.back)
        self.assertFalse(self.ai.confirmed)
        self.assertFalse(self.ai.landed)
        self.assertFalse(self.ai.paid)
        self.assertEqual(self.ai.walk_ins, 1)

    def test_wide_landing_cannot_replace_confirmation(self):
        for prop, value in (("paid", False), ("landed", False), ("book", True)):
            self.setUp()
            self.wide_landing()
            setattr(self.ai, prop, value)
            if prop == "paid":
                self.ai.bars = 2
            self.assertIsNone(self.poll(500))
            self.assertFalse(self.ai.wide_return)
        self.setUp()
        self.wide_landing(dx=366)
        self.assertIsNone(self.poll(500))
        self.setUp()
        self.wide_landing(dx=320)
        self.assertIsNotNone(self.poll(500))
        self.m[28].update(world_x=826, mode=2)
        self.s["boss"]["slot"] = 1
        self.assertEqual(self.poll(501)[1:], (0, 0))
        self.assertFalse(self.ai.wide_return)

    def test_no_second_lift_for_unconfirmed_reentry(self):
        for key, value in (("mode", 3), ("vertical_offset", -3), ("world_x", 827),
                           ("world_x", 750), ("world_y", 192)):
            self.setUp()
            self.returning_axe()
            self.m[28][key] = value
            action = self.poll(501)
            self.assertFalse(action and action[1] & UP)
        self.setUp()
        self.returning_axe()
        self.s["boss"]["slot"] = None
        self.assertEqual(self.poll(501)[1:], (0, 0))
        self.ai.walk_ins = 2
        self.s["boss"]["slot"] = 1
        self.assertEqual(self.poll(502)[1:], (0, 0))

    def test_recheck_ground_target_on_button(self):
        for key, value in (("pause_combat", True), ("position_suspended", True), ("slot", None),
                           ("mode", 3), ("world_x", 760), ("world_y", 191), ("hp", 472),
                           ("gauge_full", 0), ("panel_closed", False), ("vertical_offset", -1)):
            with self.subTest(key=key):
                self.setUp()
                self.returning_axe(474)
                for f in range(501, 505):
                    self.assertEqual(self.poll(f)[1:], (UP, 0))
                expected = (self.s if key in ("pause_combat", "position_suspended") else
                            self.s["boss"] if key == "slot" else self.c[28] if key == "hp" else
                            self.m[28] if key in self.m[28] else self.two)
                expected[key] = value
                self.assertIsNone(self.poll(505))
                self.assertIsNone(self.poll(506))

    def iron_return(self):
        self.wide_landing(128)
        self.ai.walk_ins = 2
        self.one["gauge_full"] = self.two["gauge_full"] = 0
        self.assertIsNotNone(self.poll(500))
        self.assertIsNotNone(self.ai.finish)
        self.m[28].update(world_x=901, mode=2)
        self.s["boss"]["slot"] = 1
        self.m[37].update(world_y=200)

    def test_lotus_waits_for_stock_receipt_and_does_not_repeat_blindly(self):
        self.iron_return()
        self.assertEqual(self.poll(501)[2], D)
        for f in range(502, 529):
            self.assertNotEqual(self.poll(f)[2], D)
        self.select("0x022D", 6)
        self.assertEqual(self.poll(529)[2], D)
        self.select("0x022D", 5)
        for f in range(530, 543):
            self.assertNotEqual(self.poll(f)[2], D)
        self.assertEqual(self.poll(543)[2], D)
        self.select("0x022D", 4)
        for f in range(544, 580):
            self.assertNotEqual(self.poll(f)[2], D)

    def test_lotus_requires_live_choice_and_position(self):
        for key, bad in (("panel_closed", False), ("hud_item_id", "0x021B"),
                         ("hud_item_count", 2), ("gauge_full", None),
                         ("position_valid", False), ("open_panel", "items")):
            self.setUp()
            self.iron_return()
            self.two[key] = bad
            action = self.poll(501)
            self.assertFalse(action and action[2] & D)
        self.setUp()
        self.iron_return()
        self.m[28]["mode"] = 3
        self.assertFalse(self.poll(501)[2] & D)
        self.m[28].update(mode=2)
        self.s["camera"]["x"] = 380
        self.assertFalse(self.poll(502)[2] & D)
        self.assertIsNone(self.poll(504))

    def test_lotus_never_starts_with_a_different_item_or_partial_stock(self):
        for key, value in (("hud_item_id", "0x021B"), ("hud_item_count", 4),
                           ("gauge_full", 1), ("inventory_slot_count", 2)):
            self.setUp()
            self.wide_landing(128)
            self.ai.walk_ins = 2
            self.one["gauge_full"] = self.two["gauge_full"] = 0
            self.two[key] = value
            self.assertIsNone(self.poll(500))
            self.assertIsNone(self.ai.finish)

    def floor_seal(self):
        self.close_axe()
        self.s.update(section_signal=1, boss=None, pause_combat=False, drops=[
            dict(item_id="0x0231", center_x=424, lane_y=185, kind="inventory")])
        self.c[28]["hp"] = 1
        self.m[28].update(world_x=1204, mode=2, vertical_offset=0)
        self.one.update(center_x=287, lane_y=185)
        for p, codes in ((self.one, ("0x022C", "0x0230", "0x0228", "0x021E",
                                     "0x023A", "0x0223", "0x021B", "0x0213")),
                         (self.two, ("0x021B", "0x022D", "0x0218", "0x0226",
                                     "0x022B", "0x0215", "0x0239", "0x0227"))):
            p.update(inventory_slot_count=8, item_candidates=[
                dict(slot=i, id=code, count=1) for i, code in enumerate(codes, 1)])

    def menu_for_seal(self):
        self.floor_seal()
        self.assertEqual(self.poll(0)[1:], (C, 0))
        self.s["pause_combat"] = True
        self.one.update(open_panel="items", panel_closed=False,
                        panel_slots=[dict(slot=4, id="0x021E", selected=False, count=1, direction="3")])
        for f in range(1, 9):
            self.assertEqual(self.poll(f)[1:], (0, 0))
        self.assertEqual(self.poll(9)[1:], (RIGHT | DOWN, 0))
        self.one["panel_slots"][0]["selected"] = True
        for f in range(10, 13):
            self.assertEqual(self.poll(f)[1:], (0, 0))
        self.assertEqual(self.poll(13)[1:], (C, 0))
        self.s["pause_combat"] = False
        self.one.update(open_panel=None, panel_closed=True, selected_slot=4,
                        hud_item_id="0x021E", hud_item_count=1)
        for f in range(14, 19):
            self.assertEqual(self.poll(f)[1:], (0, 0))

    def test_keep_everything_except_one_confirmed_herb(self):
        self.menu_for_seal()
        self.assertEqual(self.poll(19)[1:], (B | C, 0))
        self.assertEqual(self.poll(20)[1:], (0, 0))
        self.one["item_candidates"].pop(3)
        self.one["inventory_slot_count"] = 7
        for i, row in enumerate(self.one["item_candidates"], 1):
            row["slot"] = i
        self.assertEqual(self.poll(21)[1:], (RIGHT, 0))
        self.one["center_x"] = 414
        self.assertEqual(self.poll(22)[1:], (A, 0))
        self.one["item_candidates"].append(dict(slot=8, id="0x0231", count=1))
        self.one["inventory_slot_count"] = 8
        self.assertIsNone(self.poll(23))
        self.assertIsNone(self.poll(24))

    def test_do_not_toss_without_a_visible_seal_and_matching_menu(self):
        for change in ("lost", "duplicate", "heal", "wrong", "two", "other_room", "free",
                       "inside", "transition", "missing", "wounded", "partial", "spare", "hold"):
            with self.subTest(change=change):
                self.setUp()
                self.floor_seal()
                if change == "lost":
                    self.s["drops"].clear()
                elif change == "duplicate":
                    self.s["drops"] *= 2
                elif change == "heal":
                    self.s["drops"].append(dict(observed_heal_pixels=24))
                elif change == "wrong":
                    self.one["item_candidates"][3]["id"] = "0x021F"
                elif change == "two":
                    self.one["item_candidates"][3]["count"] = 2
                elif change == "other_room":
                    self.s["section_signal"] = 0
                elif change == "free":
                    self.two["item_candidates"].pop()
                    self.two["inventory_slot_count"] = 7
                elif change == "inside":
                    self.m[28]["world_x"] = 920
                elif change == "transition":
                    self.s["transition"] = True
                elif change == "missing":
                    self.c.pop(37)
                elif change == "wounded":
                    self.c[36]["hp"] = 9
                elif change == "partial":
                    self.one["item_candidates"].pop()
                elif change == "spare":
                    self.two["item_candidates"][7]["id"] = "0x0231"
                elif change == "hold":
                    self.one["item_candidates"][7]["id"] = "0x0231"
                self.assertIsNone(self.poll(0))

    def test_never_discard_water_weapons_or_other_seals_after_a_menu_change(self):
        for code in ("0x021B", "0x023A", "0x0230", "0x0228", "0x0277", "0x0239"):
            with self.subTest(code=code):
                self.setUp()
                self.menu_for_seal()
                self.one["hud_item_id"] = code
                self.assertIsNone(self.poll(19))
                self.one["hud_item_id"] = "0x021E"
                self.assertIsNone(self.poll(20))

    def test_seal_rechecks_stock_damage_and_gap_on_toss(self):
        for what in ("lost", "gap", "hit", "count", "slot", "busy", "new", "wrong"):
            with self.subTest(what=what):
                self.setUp()
                self.menu_for_seal()
                if what == "lost":
                    self.s["drops"] = []
                elif what == "hit":
                    self.c[37]["hp"] -= 1
                elif what == "count":
                    self.one["hud_item_count"] = 2
                elif what == "slot":
                    self.one["selected_slot"] = 6
                elif what == "busy":
                    self.m[36]["mode"] = 8
                elif what == "new":
                    self.one["item_candidates"][0]["count"] += 1
                elif what == "wrong":
                    self.one["item_candidates"][3]["id"] = "0x021F"
                self.assertIsNone(self.poll(20 if what == "gap" else 19))

    def test_seal_uses_open_slot_and_aborts_on_a_missing_candidate(self):
        self.floor_seal()
        self.one["item_candidates"].pop()
        self.one["inventory_slot_count"] = 7
        self.assertEqual(self.poll(0)[1:], (RIGHT, 0))
        self.setUp()
        self.floor_seal()
        self.assertEqual(self.poll(0)[1:], (C, 0))
        self.one.update(open_panel="items", panel_closed=False)
        self.s["drops"] = []
        self.assertEqual(self.poll(1)[1:], (C, 0))
        self.assertIsNone(self.poll(2))

    def test_leave_ring_and_late_boarding_alone(self):
        self.s.update(phase_byte=11, section_signal=2, camera={"x": 775}, boss=None,
                      timer_hint=29, wei_ship=dict(area="deck", ring=dict(stage="flat")))
        for i in (36, 37):
            self.m[i].update(world_x=1070, world_y=200)
        self.assertIsNone(follow_deck_exit(self.s, self.c, self.m))
        self.s["timer_hint"] = 8
        self.s["wei_ship"]["ring"]["stage"] = "raised"
        self.assertIsNone(follow_deck_exit(self.s, self.c, self.m))
        self.s["wei_ship"]["ring"]["stage"] = "flat"
        self.two["open_panel"] = "items"
        self.assertIsNone(follow_deck_exit(self.s, self.c, self.m))
        self.two["open_panel"] = None
        self.c[38] = dict(role=5, hp=80)
        self.assertIsNone(follow_deck_exit(self.s, self.c, self.m))

    def select(self, item, count):
        self.two.update(hud_item_id=item, hud_item_count=count, inventory_slot_count=1,
                        item_candidates=[dict(slot=1, count=count, id=item)])

    def poll(self, frame):
        return self.ai.poll(frame, self.s, self.c, self.m)

    def lift(self):
        self.assertEqual(self.poll(0)[1:], (UP, D))
        for f in range(1, 8):
            self.assertFalse(self.poll(f)[2] & D)
        self.one["gauge_full"] -= 1
        self.m[29].update(mode=12, vertical_offset=-21)
        self.s["effects"] = dict(bagua=dict(stone_ticks=156))
        for f in range(8, 88):
            self.assertEqual(self.poll(f)[1:], (0, 0))
        for f in range(88, 92):
            self.assertEqual(self.poll(f)[1:], (A, 0))
        self.m[29].update(mode=8, world_x=370, vertical_offset=-72)

    def test_book_only_when_active_item_and_unique(self):
        for bad in (dict(open_panel="items"), dict(panel_closed=False),
                    dict(hud_item_count=True), dict(hud_item_count=0), dict(inventory_slot_count=2),
                    dict(hud_item_id="0x021B"), dict(item_candidates=[])):
            with self.subTest(bad=bad):
                self.setUp()
                self.two.update(bad)
                order = self.poll(0)
                self.assertFalse(order and order[2] & D)
        self.setUp()
        self.select(BOOK, 2)
        self.assertFalse(self.poll(0)[2] & D)

    def test_skip_wrong_room_hud_form_weapon_and_extra_seats(self):
        for bad in (dict(prompt="route"), dict(chapter_signal=3), dict(transition=True),
                    dict(second_boss={"name": "徐晃"}), dict(boss=dict(name="牛金", slot=1)),
                    dict(camera={"x": None}), dict(players={}), dict(pause_combat=True)):
            with self.subTest(bad=bad):
                self.setUp()
                self.s.update(bad)
                self.assertIsNone(self.poll(0))
        for key, bad in ((29, dict(role=39)), (36, dict(hp=0)), (37, dict(form=26)), (38, dict(hp=70))):
            self.setUp()
            self.c.setdefault(key, {}).update(bad)
            self.assertIsNone(self.poll(0))
        self.setUp()
        self.one["weapon_id_hint"] = "0x0262"
        self.assertIsNone(self.poll(0))
        self.setUp()
        self.m[29]["vertical_offset"] = None
        self.assertIsNone(self.poll(0))

    def test_missing_meter_and_last_bar_on_ship(self):
        for value in (0, 1, True, None, 6):
            self.setUp()
            self.two["gauge_full"] = value
            self.assertIsNone(self.poll(0))

    def test_second_officer_can_spend_single_bars(self):
        self.s.update(chapter=5, chapter_signal=5, phase_byte=0, boss=dict(name="徐晃", slot=1))
        self.c[28] = dict(role=39, form=39, hp=1056)
        self.m[28] = dict(self.m[29], world_y=244, mode=2)
        self.one["gauge_full"] = self.two["gauge_full"] = 1
        self.assertEqual(self.poll(0)[1:], (UP, D))

    def test_interruption_cancels_before_spending(self):
        self.poll(100)
        self.assertIsNone(self.poll(102))
        self.assertIsNone(self.poll(103))
        self.setUp()
        self.poll(100)
        self.c[37]["hp"] -= 1
        self.assertIsNone(self.poll(101))
        self.setUp()
        for f in range(4):
            self.poll(f)
        self.one["gauge_full"] = 0
        self.assertIsNone(self.poll(4))

    def test_hit_count_cannot_substitute_for_real_damage(self):
        self.lift()
        self.s["hit_labels"] = [dict(value=32)]
        for f in range(92, 117):
            self.assertEqual(self.poll(f)[1:], (0, 0))
        self.assertIsNone(self.poll(117))

    def test_damage_without_flight_cannot_trigger_dive(self):
        self.lift()
        self.c[29]["hp"] -= 26
        self.m[29]["mode"] = 3
        for f in range(92, 117):
            self.poll(f)
        self.assertIsNone(self.poll(117))

    def test_confirm_dive_before_fire_fan(self):
        self.lift()
        self.c[29]["hp"] -= 26
        for f in range(92, 117):
            self.poll(f)
        for f in range(117, 125):
            self.assertEqual(self.poll(f)[1:], (0, DOWN if f < 121 else UP | B))
        self.m[29]["vertical_offset"] = -20
        self.c[29]["hp"] -= 91
        for f in range(125, 145):
            self.poll(f)
        for f in range(145, 157):
            self.assertEqual(self.poll(f)[1:], ((DOWN, DOWN | RIGHT, RIGHT | A)[(f-145)//4], 0))

    def test_drop_after_impact_forbids_spending_the_reserved_bar(self):
        self.lift()
        self.c[29]["hp"] -= 26
        for f in range(92, 121):
            self.poll(f)
        self.two["gauge_full"] = 1
        self.assertIsNone(self.poll(121))

    def test_retreat_offscreen_and_guard_real_swing(self):
        self.c[28] = dict(role=39, form=39, hp=340)
        self.m[28] = dict(self.m[29], world_x=480, mode=2)
        finish = AxeReturn(0, False)
        self.assertEqual(finish.poll(120, self.s, self.c, self.m)[1:], (UP, UP))
        self.m[28].update(world_x=366, mode=3)
        self.assertEqual(finish.poll(123, self.s, self.c, self.m)[1:], (RIGHT | C, RIGHT | C))

    def test_no_item_confusion_on_return(self):
        self.c[28] = dict(role=39, form=39, hp=340)
        self.m[28] = dict(self.m[29], world_x=401, mode=2)
        for item in ("0x021B", BOOK, "0x022D"):
            self.select(item, 1)
            finish = AxeReturn(0, False)
            keys = finish.poll(120, self.s, self.c, self.m)
            self.assertEqual(bool(keys[2] & D), item == "0x022D")
        self.two["hud_item_count"] = 2
        self.assertFalse(AxeReturn(0, False).poll(120, self.s, self.c, self.m)[2] & D)
