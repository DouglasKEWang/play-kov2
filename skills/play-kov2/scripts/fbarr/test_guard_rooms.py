"""Shared defense must discard stale visual cues when a room changes."""
import unittest

if __package__:
    from .pgm import A, C, DOWN, LEFT, RIGHT, UP
    from .reactions import Defense
    from .test_live_chain import foot, scene
else:
    from pgm import A, C, DOWN, LEFT, RIGHT, UP
    from reactions import Defense
    from test_live_chain import foot, scene


class GuardRoomChange(unittest.TestCase):
    @staticmethod
    def warning(seat, marked):
        s, c, m, _, _ = scene(seat=seat, target=32 if marked else 58,
                              gap=15 if marked else 63)
        if marked:
            m[28] = foot(185, 160, 3, -178)
            s["sprites"].append([185, 144, 32, 19, 5, 0, 0x5E384F])
        else:
            m[28] = foot(233, 160, 3)
        return s, c, m

    def test_only_own_previous_plain_attack_on_the_facing_close_swing_can_interrupt(self):
        for seat in range(1, 5):
            for direction in (1, -1):
                for dx, dy, previous, button, target, own, front, block in (
                        (31, 1, 1, A, 1, True, True, False),
                        (40, 12, 1, A, 1, True, True, False),
                        (41, 12, 1, A, 1, True, True, True),
                        (31, 13, 1, A, 1, True, True, True),
                        (31, 1, 0, A, 1, True, True, True),
                        (31, 1, 1, 0, 1, True, True, True),
                        (31, 1, 1, A | RIGHT, 1, True, True, True),
                        (31, 1, 1, A, 2, True, True, True),
                        (31, 1, 1, A, 1, False, True, True),
                        (31, 1, 1, A, 1, True, False, True)):
                    s, c, m, player, e = scene(role=5, seat=seat, gap=direction * dx, target=55)
                    player["panel_closed"] = True
                    e["shape"] = s["sprites"][1][6] = 0x4BAB67
                    s["sprites"][0][5] = int((direction < 0) == front)
                    s["sprites"][1][5] = int(direction > 0)
                    m[28] = foot(170 + dx * direction, 160 + dy, 2)
                    defense = Defense()
                    defense.poll(1, s, c, m)
                    m[28]["mode"] = 3
                    defense.close.sent_attacks(previous, {seat if own else seat % 4 + 1: target}, [button]*4)
                    keys = defense.poll(2, s, c, m)
                    self.assertEqual(keys.get(seat), (RIGHT if direction > 0 else LEFT) | C if block else None)

    def test_horizontal_swing_starts_only_after_the_attack_recovers(self):
        for seat in range(1, 5):
            for sign, toward in ((1, RIGHT), (-1, LEFT)):
                with self.subTest(seat=seat, sign=sign):
                    s, c, m, p, e = scene(role=13, seat=seat, gap=81 * sign, target=55)
                    e["shape"] = s["sprites"][1][6] = 0x4BAB67
                    s["sprites"][1][5] = int(sign > 0)
                    m[28] = foot(170 + 81 * sign, 169, 3)
                    m[35 + seat]["mode"] = 3
                    defense = Defense()
                    self.assertNotIn(seat, defense.poll(1, s, c, m))
                    m[35 + seat]["mode"] = 2
                    self.assertEqual(defense.poll(2, s, c, m)[seat], toward | C)
                    e["shape"] = 0x4BAD94
                    for frame in range(3, 10):
                        self.assertEqual(defense.poll(frame, s, c, m)[seat], toward | C)
                    self.assertNotIn(seat, defense.poll(10, s, c, m))

    def test_swing_requires_same_lane_incoming_body_and_real_windup(self):
        for who, x, y, flip, shape in ((55, 251, 189, 1, 0x4BAB67), (55, 251, 169, 0, 0x4BAB67),
                                      (55, 251, 169, 1, 0x4BAD94), (55, 310, 169, 1, 0x4BAB67),
                                      (48, 251, 169, 1, 0x4BAB67)):
            s, c, m, p, e = scene(role=13, seat=1, gap=x - 170, target=who)
            e["shape"] = s["sprites"][1][6] = shape
            s["sprites"][1][5] = flip
            m[28] = foot(x, y, 3)
            self.assertNotIn(1, Defense().poll(2, s, c, m))

    def test_sun_quan_cast_before_the_name_bar_and_release(self):
        for seat in range(1, 5):
            for who in (5, 16):
                s, c, m, p, e = scene(role=who, seat=seat, gap=-171, target=9)
                g = Defense()
                m[28] = foot(-1, 149, 3)
                e.update(shape=0x1C0296, center_x=244)
                s["sprites"][1] = [172, 108, 144, 79, 12, 0, 0x1C0296]
                p.update(weapon_id_hint="0x0262", center_x=407)
                self.assertEqual(g.poll(1, s, c, m).get(seat), RIGHT | DOWN)
                e["shape"] = 0x1B3C90
                self.assertEqual(g.poll(2, s, c, m).get(seat), RIGHT | DOWN)
                m[28]["mode"] = 2
                self.assertNotIn(seat, g.poll(3, s, c, m))
                for dx, dy, x, hand, tag in ((-171, -11, 401, "0x024D", 0x1C0296),
                                              (-130, -11, 401, "0x0262", 0x1C0296),
                                              (-171, 4, 401, "0x0262", 0x1C0296),
                                              (-171, -11, 350, "0x0262", 0x1C0296),
                                              (-171, -11, 401, "0x0262", 0x1B3C90)):
                    m[28] = foot(170+dx, 160+dy, 3)
                    p.update(center_x=x, weapon_id_hint=hand)
                    e["shape"] = tag
                    self.assertNotIn(seat, Defense().poll(0, s, c, m))

    def test_shield_lift_waits_for_recovery_and_rechecks_the_cue(self):
        for seat in range(1, 5):
            s, c, m, p, e = scene(seat=seat, target=59, gap=82)
            e["shape"] = 0x4E0387
            m[28] = foot(252, 168, 3)
            h = m[seat + 35]
            h["mode"] = 3
            g = Defense()
            first = g.poll(1, s, c, m)[seat]
            self.assertEqual(RIGHT | C, first)
            self.assertFalse(g.close.shield_after_strike(1, seat, h, DOWN))
            self.assertTrue(g.close.shield_after_strike(1, seat, h, first))
            self.assertNotIn(seat, g.close.plans)
            h["mode"] = m[28]["mode"] = 2
            self.assertEqual({}, g.poll(2, s, c, m))
            m[28]["mode"] = 3
            key = g.poll(3, s, c, m)[seat]
            self.assertFalse(g.close.shield_after_strike(3, seat, h, key))
            for f in range(4, 25):
                self.assertEqual({seat: RIGHT | C}, g.poll(f, s, c, m))
                self.assertFalse(g.close.shield_after_strike(f, seat, h, key))
            self.assertEqual({seat: 0}, g.poll(25, s, c, m))

    def test_second_shield_must_be_distinct_and_still_attacking(self):
        for seat in range(1, 5):
            s, c, m, p, e = scene(seat=seat, target=59, gap=82)
            e["shape"] = 0x4E0387
            m[28] = foot(252, 168, 3)
            g, h = Defense(), m[seat+35]
            key = g.poll(3, s, c, m)[seat]
            g.close.shield_after_strike(3, seat, h, key)
            first, = g.close.bodies
            self.assertIsNone(g.close.overlapping_shields(25, seat, h))
            g.close.bodies.append(first)
            self.assertIsNone(g.close.overlapping_shields(25, seat, h))
            g.close.bodies[-1] = (2, 59, foot(302, 166, 3), 0x4DFC2D, False)
            self.assertIsNone(g.close.overlapping_shields(25, seat, h))
            g.close.bodies[-1] = (2, 59, foot(302, 166, 3), 0x4DFC2D, True)
            self.assertIsNone(g.close.overlapping_shields(26, seat, h))
            self.assertIsNone(g.close.overlapping_shields(24, seat, h))
            self.assertEqual(g.close.overlapping_shields(25, seat, h), 0)
            self.assertEqual(g.close.overlapping_shields(26, seat, h), 1)
            g.close.bodies[-1][2]["mode"] = 8
            self.assertIsNone(g.close.overlapping_shields(27, seat, h))
            g.close.bodies[-1][2]["mode"] = 3
            self.assertIsNone(g.close.overlapping_shields(28, seat, h))

    def test_other_soldiers_keep_the_original_close_guard(self):
        s, c, m = self.warning(2, False)
        g = Defense()
        key = g.poll(1, s, c, m)[2]
        original = g.close.plans[2]
        self.assertFalse(g.close.shield_after_strike(1, 2, m[37], key))
        self.assertEqual(original, g.close.plans[2])

    @staticmethod
    def road_arrow():
        s, c, m, p, _ = scene(seat=2, target=53, gap=165)
        s.update(chapter=5, chapter_signal=7, phase_byte=0, section_signal=0)
        p.update(gauge_full=1, hp_pixels=14, lane_y=154, weapon_id_hint="0x0243",
                 panel_closed=True, lives_with_current=1)
        c[37]["hp"] = 14
        m[37]["world_y"] = 183
        s["sprites"].append([366, 122, 64, 9, 8, 1, 0x77EE0C])
        return s, c, m, p

    @staticmethod
    def hall_arrow():
        s, c, m, p = GuardRoomChange.road_arrow()
        s.update(phase_byte=1, section_signal=2)
        p.update(gauge_full=0, center_x=72, lane_y=209)
        m[37].update(world_y=415)
        c[37]["hp"] = 29
        s["sprites"][-1] = [220, 65, 64, 30, 14, 1, 0x4EBE49]
        return s, c, m, p

    def test_leave_falling_arrow_lane_then_block_the_following_straight_shot(self):
        s, c, m, p = self.hall_arrow()
        g = Defense()
        self.assertEqual({2: UP}, g.poll(1, s, c, m))
        s["sprites"].pop()
        for frame in range(2, 23):
            self.assertEqual({2: UP}, g.poll(frame, s, c, m))
        self.assertEqual({}, g.poll(23, s, c, m))
        s["sprites"].append([145, 169, 64, 10, 15, 1, 0x4EC759])
        self.assertEqual({2: RIGHT | C}, g.poll(24, s, c, m))
        p.update(center_x=370, lane_y=134)
        s["sprites"][-1] = [158, -10, 64, 30, 14, 0, 0x4EBE49]
        self.assertEqual({2: DOWN}, Defense().poll(1, s, c, m))

    def test_falling_shot_needs_an_incoming_trajectory_and_clear_control(self):
        s, c, m, p = self.hall_arrow()
        sprite = s["sprites"][-1]
        for row, key, value in (
                (s, "phase_byte", 0), (s, "section_signal", 3), (s, "boss", {"name": "周泰"}),
                (p, "weapon_id_hint", "0x0242"), (p, "gauge_full", 1),
                (p, "lives_with_current", 2), (p, "panel_closed", False),
                (m[37], "mode", 8), (c[37], "hp", 51),
                (sprite, 0, 141), (sprite, 0, 410), (sprite, 1, 114), (sprite, 2, 48), (sprite, 3, 16),
                (sprite, 4, 8), (sprite, 5, 0), (sprite, 6, 0x4EE9D6)):
            with self.subTest(key=key, value=value):
                old = row[key]
                row[key] = value
                self.assertEqual({}, Defense().poll(1, s, c, m))
                row[key] = old
        sprite[:2] = 136, 121  # projected lane still overlaps, now too close
        self.assertEqual({}, Defense().poll(1, s, c, m))
        sprite[:2] = 220, 65
        c[36] = dict(hp=1)
        self.assertEqual({}, Defense().poll(1, s, c, m))

    def test_low_road_arrows_allow_enough_time_to_move_off_the_line(self):
        s, c, m, p = self.road_arrow()
        g = Defense()
        self.assertEqual({2: DOWN}, g.poll(0, s, c, m))
        s["sprites"].pop()
        for f in range(1, 22):
            self.assertEqual({2: DOWN}, g.poll(f, s, c, m))
        self.assertEqual({}, g.poll(22, s, c, m))
        s["sprites"].append([14, 125, 64, 9, 8, 0, 0x77EE0C])
        m[37]["world_y"] = 213
        self.assertEqual({2: UP}, g.poll(23, s, c, m))

    def test_do_not_follow_a_shadow_or_an_arrow_leaving_the_player(self):
        s, c, m, p = self.road_arrow()
        for row, key, value in (
                (s, "chapter", 4), (s, "section_signal", 1), (s, "boss", {"name": "周泰"}),
                (c[37], "hp", 32), (p, "weapon_id_hint", "0x0242"), (p, "gauge_full", 0),
                (p, "lane_y", 179), (p, "lives_with_current", 2),
                (s["sprites"][-1], 4, 9), (s["sprites"][-1], 5, 0), (s["sprites"][-1], 6, 0x7F03A3)):
            with self.subTest(key=key, value=value):
                saved = row[key]
                row[key] = value
                self.assertEqual({}, Defense().poll(1, s, c, m))
                row[key] = saved
        c[36] = dict(hp=1)
        self.assertEqual({}, Defense().poll(1, s, c, m))

    def test_same_room_blink_and_cross_room_slot_reuse(self):
        for seat in range(1, 5):
            for marked, key in ((False, RIGHT | C), (True, DOWN)):
                for signal in (None, "chapter", "chapter_signal", "phase_byte"):
                    with self.subTest(seat=seat, marked=marked, signal=signal):
                        guard = Defense()
                        s, c, m = self.warning(seat, marked)
                        self.assertEqual(guard.poll(100, s, c, m), {seat: key})
                        s["enemies"] = []
                        if marked:
                            s["sprites"].pop()
                            m[28]["vertical_offset"] = -90
                        if signal:
                            s[signal] = 2
                        expected = {} if signal else {seat: key}
                        self.assertEqual(guard.poll(101, s, c, m), expected)
                        if signal:
                            self.assertEqual(guard.reasons, {})

    def test_new_room_can_issue_a_fresh_warning_immediately(self):
        guard = Defense()
        s, c, m = self.warning(4, False)
        self.assertEqual(guard.poll(100, s, c, m), {4: RIGHT | C})
        s, c, m = self.warning(3, True)
        s["phase_byte"] = 2
        self.assertEqual(guard.poll(101, s, c, m), {3: DOWN})


if __name__ == "__main__":
    unittest.main()
