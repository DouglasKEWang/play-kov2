import unittest

if __package__:
    from .live_duo import Controller
    from .live_fan_pass import FanPass, FanRider, MILITIA, LOTUS
    from .pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP
else:
    from live_duo import Controller
    from live_fan_pass import FanPass, FanRider, MILITIA, LOTUS
    from pgm import A, B, C, D, DOWN, LEFT, RIGHT, UP


def approach(column=False):
    item, count = (LOTUS, 2) if column else (MILITIA, 1)
    p = dict(character_id=5, lives_with_current=1, weapon_id_hint="0x024C", hp_pixels=22,
             panel_closed=True, position_valid=True, center_x=180, lane_y=170,
             item_candidates=[dict(id=item, count=count, slot=1)], inventory_slot_count=1,
             hud_item_id=item, hud_item_count=count, selected_slot=1)
    s = dict(chapter=6, chapter_signal=6, phase_byte=0, section_signal=0, camera=dict(x=60),
             players={1: p}, pause_combat=False)
    c = {36: dict(role=5, form=5, hp=25)}
    m = {36: dict(mode=2, vertical_offset=0, world_x=240, world_y=188)}
    slots = [(47, 215), (48, 105), (48, 157), (48, 170), (48, 112)] if column else [
        (53, -171), (53, 325), (53, 334)]
    for k, (role, dx) in enumerate(slots, 28):
        c[k] = dict(role=role, form=role, hp=75)
        m[k] = dict(mode=1, vertical_offset=0, world_x=240+dx, world_y=201)
    return s, c, m


class FanPassTests(unittest.TestCase):
    def test_no_scroll_for_early_one_sided_or_wrapped_wave(self):
        for change in (
                lambda s, c, m: m[28].update(world_x=65529),
                lambda s, c, m: m[28].update(world_x=41),
                lambda s, c, m: m[29].update(mode=8),
                lambda s, c, m: c[28].update(hp=0),
                lambda s, c, m: s["players"][1].update(weapon_id_hint="0x0248"),
                lambda s, c, m: s["players"][1].update(inventory_slot_count=2),
                lambda s, c, m: s["players"][1].update(lives_with_current=2),
                lambda s, c, m: s.update(prompt=True),
                lambda s, c, m: s.update(phase_byte=7),
                lambda s, c, m: c[36].update(hp=65),
                lambda s, c, m: s["players"].update({2: {}}),
                lambda s, c, m: c.update({39: dict(hp=33)})):
            s, c, m = approach()
            change(s, c, m)
            self.assertIsNone(FanPass().poll(100, s, c, m))

    def test_require_item_hud_and_issue_once(self):
        for column in (False, True):
            s, c, m = approach(column)
            hero = s["players"][1]
            trial = FanPass()
            self.assertEqual(trial.poll(99, s, c, m)[0], 0)
            self.assertEqual(trial.wheel.code, LOTUS if column else MILITIA)
            self.assertEqual(trial.poll(100, s, c, m)[0], D)
            self.assertEqual(trial.poll(101, s, c, m)[0], 0)
            hero["item_candidates"][0]["count"] -= 1
            self.assertEqual(trial.poll(102, s, c, m)[0], 0)
            self.assertIsNone(trial.wheel)
            self.assertIsNone(trial.poll(170, s, c, m))

    def test_column_wait_for_distance_leader_and_same_line(self):
        for change in (
                lambda c, m: c[28].update(hp=0),
                lambda c, m: m[31].update(world_y=90),
                lambda c, m: m[29].update(world_x=384),
                lambda c, m: m[31].update(vertical_offset=-46)):
            s, c, m = approach(True)
            change(c, m)
            self.assertIsNone(FanPass().poll(111, s, c, m))

    def test_no_stale_d_after_interruption_or_rider(self):
        for reason in ("busy", "boss", "rider", "gap", "changed"):
            s, c, m = approach()
            trial = FanPass()
            self.assertIsNotNone(trial.poll(100, s, c, m))
            if reason == "boss":
                s.update(boss=dict(name="孟优"))
            if reason == "rider":
                c.update({33: dict(hp=704, role=42)})
            if reason == "changed":
                s["players"][1].update(hud_item_count=2)
            choice = trial.poll(110 if reason == "gap" else 101, s, c, m, busy=reason == "busy")
            self.assertFalse(choice and choice[0] == D)

    def test_sixth_chapter_barricade_release_and_tap(self):
        ctrl = Controller()
        s, c, m = approach()
        p = s["players"][1]
        s.update(sprites=[(190, 96, 128, 86, 8, 0, 0x78BF9C)])
        keys = [ctrl._advance(j, s, p, 1)[0] for j in range(8)]
        self.assertEqual(set(keys), {0, A})
        p["center_x"] -= 30
        self.assertEqual(ctrl._advance(1, s, p, 1)[0], RIGHT)
        s.update(chapter=2, chapter_signal=2, phase_byte=5)
        p["center_x"] = 180
        self.assertEqual({ctrl._advance(j, s, p, 1)[0] for j in range(8)}, {RIGHT, RIGHT | A})


def bank():
    s, c, m = approach(True)
    s.update(phase_byte=4, section_signal=3, sprites=[(0, 0, 64, 60, 1, 1, 1)])
    p = s["players"][1]
    p.update(sprite_index=0, hud_item_count=1, inventory_slot_count=8,
             spent_seals=[dict(id="0x0230", count=0, slot=8)])
    p["item_candidates"] = [dict(id=code, count=1, slot=j+1) for j, code in enumerate(
        (LOTUS, "0x021E", "0x0248", "0x022B", "0x021F", "0x022A", "0x022C"))]
    c = {36: dict(role=5, form=5, hp=45)}
    m = {36: m[36]}
    for k, dx, dy in ((28, -118, 7), (29, 198, 40)):
        c[k] = dict(role=56, form=56, hp=80)
        m[k] = dict(world_x=240+dx, world_y=188+dy, mode=k-27, vertical_offset=0)
    return s, c, m


class TigerTests(unittest.TestCase):
    def group(self, mirror=False):
        s, c, m = bank()
        p = s["players"][1]
        p.update(gauge_full=1, item_candidates=[], spent_seals=[], inventory_slot_count=0)
        s["sprites"] = [(138, 116, 64, 68, 0, int(not mirror), 1)]
        for i, role, dx, dy, mode in ((28, 55, -42, 20, 2), (29, 68, 170, -19, 3), (30, 68, 186, 16, 2)):
            c[i] = dict(role=role, form=role, hp=49)
            m[i] = dict(mode=mode, vertical_offset=0, world_x=240-dx if mirror else 240+dx, world_y=188+dy)
            s["sprites"].append((170-dx if mirror else 170+dx, 140+dy, 64, 50, i-16, 0, 2))
        return s, c, m

    def test_turned_sprite_and_completed_windup_still_one_cast(self):
        for mirror in (False, True):
            s, c, m = self.group(mirror)
            trial = FanPass()
            side, back = (RIGHT, LEFT) if mirror else (LEFT, RIGHT)
            self.assertEqual(trial.poll(9, s, c, m)[0], back)
            s["sprites"][0] = (138, 116, 64, 68, 0, int(mirror), 1)
            m[29]["mode"] = 2
            self.assertEqual([trial.poll(f, s, c, m)[0] for f in range(10, 18)],
                             [back]*3 + [side | B]*4 + [0])
            m[29]["mode"] = 3
            self.assertIsNone(trial.poll(18, s, c, m))

    def test_no_cast_for_a_single_or_inactive_tiger_or_no_encirclement(self):
        for change in (
                lambda: c[30].update(hp=0),
                lambda: c[28].update(form=56),
                lambda: c[30].update(role=55),
                lambda: m[29].update(mode=2),
                lambda: m[29].update(vertical_offset=-10),
                lambda: m[30].update(mode=8),
                lambda: m[28].update(world_x=264),
                lambda: m[29].update(world_x=180),
                lambda: m[29].update(world_y=150),
                lambda: s["sprites"].pop(),
                lambda: s["sprites"].__setitem__(2, (460, 155, 64, 44, 13, 0, 1)),
                lambda: s["players"][1].update(gauge_full=0),
                lambda: s["players"][1].update(sprite_index=None),
                lambda: s["players"][1].update(weapon_id_hint="0x0248"),
                lambda: s["players"].update({2: {}})):
            s, c, m = self.group()
            change()
            self.assertIsNone(FanPass().poll(19, s, c, m))

    def test_two_grounded_tigers_at_the_edge_need_a_spare_bar(self):
        for mirror in (False, True):
            s, c, m = self.group(mirror)
            p = s["players"][1]
            m[29]["mode"] = 2
            p.update(center_x=398 if mirror else 50)
            self.assertIsNone(FanPass().poll(2, s, c, m))
            p.update(gauge_full=2)
            trial = FanPass()
            for f in range(4):
                self.assertEqual(trial.poll(f, s, c, m)[0], LEFT if mirror else RIGHT)
            p.update(gauge_full=1)
            self.assertIsNone(trial.poll(4, s, c, m))
            self.assertIsNone(trial.tiger)

    def test_corner_needs_both_tigers_behind_and_in_bounds(self):
        for change in (
                lambda: p.update(center_x=110),
                lambda: p.update(center_x=None),
                lambda: p.update(center_x=-1),
                lambda: m[30].update(world_x=180),
                lambda: m[30].update(mode=1),
                lambda: m[29].update(vertical_offset=-16)):
            s, c, m = self.group()
            p = s["players"][1]
            p.update(center_x=50, gauge_full=3)
            m[29].update(mode=2)
            change()
            self.assertIsNone(FanPass().poll(31, s, c, m))

    def test_recheck_before_pressing_b(self):
        for change in (
                lambda: c[29].update(hp=0),
                lambda: m[28].update(world_x=260),
                lambda: m[30].update(world_x=560),
                lambda: m[29].update(world_y=248),
                lambda: m[36].update(mode=8),
                lambda: s.update(section_signal=4),
                lambda: s.update(pause_combat=True),
                lambda: s["players"][1].update(gauge_full=0),
                lambda: s["players"][1].update(open_panel="item")):
            s, c, m = self.group()
            trial = FanPass()
            for f in range(4):
                self.assertEqual(trial.poll(f, s, c, m)[0], RIGHT)
            change()
            self.assertIsNone(trial.poll(4, s, c, m))
            self.assertIsNone(trial.tiger)

    def test_busy_or_missed_observation_cancels_the_turn(self):
        for busy in (False, True):
            s, c, m = self.group()
            trial = FanPass()
            self.assertEqual(trial.poll(10, s, c, m)[0], RIGHT)
            self.assertIsNone(trial.poll(11 if busy else 14, s, c, m, busy=busy))
            self.assertIsNone(trial.tiger)


class ShoreTests(unittest.TestCase):
    def test_militia_pass_does_not_use_up_shore_action(self):
        for mirror in (False, True):
            s, c, m = bank()
            if mirror:
                s["sprites"] = [(0, 0, 64, 60, 1, 0, 1)]
                for k in (28, 29):
                    m[k]["world_x"] = 480 - m[k]["world_x"]
            trial = FanPass()
            trial.tried.add(LOTUS)
            self.assertEqual(trial.poll(0, s, c, m)[0], 0)
            self.assertEqual(trial.poll(1, s, c, m)[0], D)
            self.assertEqual(trial.poll(2, s, c, m)[0], 0)
            self.assertIsNone(trial.poll(90, s, c, m))

    def test_lotus_requires_full_bag_one_last_piece_and_two_flanks(self):
        for change in (
                lambda p: p.update(spent_seals=[], inventory_slot_count=7),
                lambda p: p["item_candidates"][2].update(id="0x021B"),
                lambda p: p["item_candidates"][0].update(count=2),
                lambda p: p.update(spent_seals=[]),
                lambda p: p.update(sprite_index=None)):
            s, c, m = bank()
            change(s["players"][1])
            self.assertIsNone(FanPass().poll(0, s, c, m))
        for change in (
                lambda: s.update(section_signal=2),
                lambda: s.update(players={1: s["players"][1], 2: {}}),
                lambda: s.update(transition=True),
                lambda: m[29].update(world_x=50),
                lambda: m[28].update(world_x=161),
                lambda: m[29].update(world_y=280),
                lambda: c[28].update(hp=0),
                lambda: c[29].update(role=68, form=68),
                lambda: m[28].update(vertical_offset=-32),
                lambda: m[29].update(mode=3)):
            s, c, m = bank()
            change()
            self.assertIsNone(FanPass().poll(0, s, c, m))

    def test_stale_wheel_cannot_fire_after_scene_change(self):
        s, c, m = bank()
        trial = FanPass()
        self.assertEqual(trial.poll(3, s, c, m)[0], 0)
        s.update(phase_byte=0, section_signal=0)
        self.assertIsNone(trial.poll(4, s, c, m))
        self.assertIsNone(trial.wheel)


def rider(on_foot=False):
    s, c, m = approach()
    s.update(boss=dict(name="孟优", hp_width=704, slot=1), section_signal=2 if on_foot else 1)
    s["players"][1]["gauge_full"] = 0 if on_foot else 1
    role = 45 if on_foot else 42
    c[28] = dict(role=role, form=role, hp=74 if on_foot else 560)
    m[28].update(world_x=305, mode=3)
    return s, c, m


class RiderTests(unittest.TestCase):
    def test_avoidance_without_panel_does_not_spend_meter(self):
        s, c, m = rider()
        del s["boss"]
        for x, y, step in ((180, 226, UP | LEFT), (305, 180, DOWN | RIGHT)):
            m[36]["world_y"] = m[28]["world_y"] = y
            m[28]["world_x"] = x
            trial = FanRider()
            self.assertEqual(trial.poll(10, s, c, m)[0], step)
            m[28]["mode"] = 1
            self.assertIsNone(trial.poll(11, s, c, m))
            m[28]["mode"] = 3

    def test_cast_only_with_an_attacking_rider_and_valid_party(self):
        for change in (
                lambda: s["players"].update({2: {}}),
                lambda: c.update({39: dict(hp=14)}),
                lambda: s["players"][1].update(gauge_full=0),
                lambda: s["players"][1].update(weapon_id_hint="0x0248"),
                lambda: s.update(chapter=3),
                lambda: s.update(phase_byte=4),
                lambda: s["boss"].update(name="孟获"),
                lambda: c[28].update(form=45),
                lambda: m[28].update(mode=1),
                lambda: s["players"][1].update(open_panel=True)):
            s, c, m = rider()
            change()
            self.assertIsNone(FanRider().poll(100, s, c, m))
        s, c, m = rider()
        trial = FanRider()
        self.assertEqual([trial.poll(f, s, c, m)[0] for f in range(8)], [DOWN]*4 + [UP | B]*4)
        self.assertIsNone(trial.poll(8, s, c, m, busy=True))

    def test_cast_cannot_survive_gap_or_dismount(self):
        for change in ("gap", "off", "dead"):
            s, c, m = rider()
            trial = FanRider()
            for f in range(4):
                self.assertEqual(trial.poll(f, s, c, m)[0], DOWN)
            if change == "gap":
                s["players"][1]["gauge_full"] = 0
            elif change == "off":
                c[28].update(role=45, form=45)
            else:
                c[28].update(hp=0)
            self.assertIsNone(trial.poll(5 if change == "gap" else 4, s, c, m))

    def test_escape_only_when_pinched_and_above_cost(self):
        s, c, m = rider()
        s["players"][1]["gauge_full"] = 0
        c[29].update(role=48, form=48)
        m[29].update(world_x=195, mode=3)
        trial = FanRider()
        self.assertEqual(trial.poll(1, s, c, m)[0], A | B)
        c[36]["hp"] -= 8
        self.assertEqual(trial.poll(2, s, c, m)[0], 0)
        self.assertEqual(trial.poll(3, s, c, m)[0], DOWN)
        for h in (8, 7, 1):
            c[36]["hp"] = h
            self.assertEqual(FanRider().poll(1, s, c, m)[0], DOWN)
        c[36]["hp"] = 40
        m[29]["world_x"] = 280
        self.assertIsNone(FanRider().poll(1, s, c, m))

    def test_check_incoming_motion_of_rear_soldier(self):
        s, c, m = rider()
        s["players"][1]["gauge_full"] = 0
        c[29].update(role=58, form=58)
        m[29].update(world_x=120, mode=3)
        trial = FanRider()
        self.assertIsNone(trial.poll(100, s, c, m))
        m[29]["world_x"] -= 2
        self.assertIsNone(trial.poll(101, s, c, m))
        m[29]["world_x"] += 4
        self.assertEqual(trial.poll(102, s, c, m)[0], A | B)

    def test_clear_bottom_lane_until_dismount_apex_or_deadline(self):
        s, c, m = rider(True)
        s.update(section_signal=1)
        m[28].update(mode=1)
        trial = FanRider()
        self.assertIsNone(trial.poll(0, s, c, m))
        m[36]["world_y"] = 234
        for f, height in enumerate((0, -132, -160, -162), 1):
            m[28]["vertical_offset"] = height
            self.assertEqual(trial.poll(f, s, c, m)[0], UP if f <= 3 else 0)
        m[28]["vertical_offset"] = -34
        self.assertIsNone(trial.poll(5, s, c, m))
        trial = FanRider()
        self.assertEqual([trial.poll(f, s, c, m)[0] for f in range(97)], [UP]*96 + [0])

    def test_guard_towards_foot_attack_close_or_far(self):
        s, c, m = rider(True)
        for dx, span, key in ((-62, 25, C | LEFT), (276, 36, C | RIGHT)):
            m[28]["world_x"] = m[36]["world_x"] + dx
            trial = FanRider()
            self.assertEqual([trial.poll(f, s, c, m)[0] for f in range(span+1)], [key]*span + [0])
            self.assertIsNone(trial.poll(span+1, s, c, m))
        m[28]["world_x"] = 385
        self.assertIsNone(FanRider().poll(0, s, c, m))

    def test_bridge_requires_dead_rider_and_yields_to_food(self):
        s, c, m = rider(True)
        del s["boss"]
        s.update(timer_hint=8, camera=dict(x=1600, y=0), sprites=[(248, 200, 256, 64, 22, 0, 0x7A7C39)])
        m[36]["world_x"] = 1837
        trial = FanPass()
        self.assertIsNone(trial.crossing(s, c, m))
        c[28]["hp"] = 0
        c[36]["hp"] = 7
        self.assertIsNone(trial.crossing(s, c, m))
        c[36]["hp"] = 45
        s.update(drops=[dict(kind="inventory", item_id="0x021F")])
        self.assertIsNone(trial.crossing(s, c, m))
        s["timer_hint"] = 5
        self.assertEqual(trial.crossing(s, c, m)[0], DOWN)
        c[31] = dict(role=42, hp=12)
        self.assertIsNone(trial.crossing(s, c, m))

    def test_ferry_yields_to_moving_marines(self):
        s, c, m = rider(True)
        del s["boss"]
        s.update(phase_byte=4, camera=dict(x=1600, y=0), sprites=[(0, 0, 64, 64, 1, 0, 1)])
        c[28].update(role=63, form=63)
        m[28].update(mode=0)
        trial = FanPass()
        self.assertEqual(trial.crossing(s, c, m)[0], RIGHT)
        m[28]["mode"] = 2
        self.assertIsNone(trial.crossing(s, c, m))
