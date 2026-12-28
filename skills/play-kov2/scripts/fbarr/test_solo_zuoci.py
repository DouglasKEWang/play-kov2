"""Check the measured single-player air intercepts and neutral exits."""
import unittest

if __package__:
    from . import solo_zuoci as sky
    from .pgm import A, B, DOWN, LEFT, RIGHT, UP
else:
    import solo_zuoci as sky
    from pgm import A, B, DOWN, LEFT, RIGHT, UP


def flying(role=2, dx=-59, dy=7):
    p = dict(position_valid=True, sprite_index=0, lives_with_current=1, gauge_full=1)
    if role == 6:
        p["weapon_id_hint"] = "0x024E"
    s = dict(chapter=6, phase_byte=2, section_signal=5, players={1: p},
             sprites=[(123, 128, 64, 88, 6, 1, 1)])
    c = {36: dict(hp=38, role=role, form=role), 29: dict(role=44, hp=665)}
    m = {36: dict(world_x=1565, world_y=212, vertical_offset=0, mode=2),
         29: dict(world_x=1565+dx, world_y=212+dy, vertical_offset=-85, mode=3)}
    return s, c, m


class Airborne(unittest.TestCase):
    def sun(self, role, dx, dy, *, speed=0, weapon="0x0254", bars=2, mode=2):
        s, c, m = flying(role, dx, dy)
        s["players"][1].update(character_id=8 if role == 9 else 17, weapon_id_hint=weapon,
                                gauge_full=bars, center_x=277, lane_y=140)
        s["boss"] = dict(name="左慈", slot=2, hp_pixels=665)
        m[29]["mode"] = mode
        pilot = sky.ZuoCi()
        previous = dict(m)
        previous[29] = dict(m[29], world_x=m[29]["world_x"] - speed)
        self.assertIsNone(pilot.decide(0, s, c, previous))
        return pilot, s, c, m

    def test_sun_quan_delays_jump_slash_or_uses_spare_meter_on_fast_pass(self):
        for hand in ("0x0254", "0x0255"):
            for dx, dy in ((-148, -13), (-128, -15), (-124, -11)):
                z, s, c, m = self.sun(9, dx, dy, speed=1, weapon=hand, bars=0)
                self.assertEqual([z.decide(t, s, c, m)[0] for t in range(1, 18)],
                                 [B]*4 + [0]*13)
                m[36]["vertical_offset"] = -39
                self.assertEqual([z.decide(t, s, c, m)[0] for t in range(18, 21)], [A]*3)
            for dx, dy in ((-88, -9), (-105, -12)):
                z, s, c, m = self.sun(9, dx, dy, speed=6, weapon=hand)
                self.assertEqual([z.decide(t, s, c, m) for t in range(1, 9)],
                                 [(k, "天灯阵对空") for k in [DOWN]*4 + [UP | B]*4])
        for dx, dy, speed, bars in ((-112, -12, 6, 5), (-105, -13, 6, 2), (-105, 0, 6, 1),
                                     (-88, -9, -6, 3), (-132, -9, 1, 5), (-128, -15, 6, 2)):
            z, s, c, m = self.sun(9, dx, dy, speed=speed, bars=bars)
            self.assertIsNone(z.decide(1, s, c, m))

    def test_regular_sun_claw_uses_crane_motion_and_direction_of_lane_error(self):
        for dx, dy, speed, mode in ((-56, 3, 0, 2), (-58, 1, 0, 2), (-52, 6, 1, 2),
                                    (-19, 2, -1, 2), (-21, -5, 0, 3), (-20, -7, 0, 3)):
            z, s, c, m = self.sun(9, dx, dy, speed=speed, mode=mode)
            self.assertEqual([z.decide(t, s, c, m) for t in range(1, 9)],
                             [(k, "霸王虎爪对空") for k in [DOWN]*4 + [UP | A]*4])
        for dx, dy, speed, mode in ((-56, -3, 0, 2), (-65, 7, 0, 2), (-50, 1, -1, 2),
                                    (-32, 0, 1, 2), (-52, 0, 2, 2), (-37, 2, 0, 3)):
            z, s, c, m = self.sun(9, dx, dy, speed=speed, mode=mode)
            self.assertIsNone(z.decide(1, s, c, m))
        z, s, c, m = self.sun(9, -56, 3)
        s["players"][1]["lives_with_current"] = 2
        self.assertIsNone(z.decide(1, s, c, m))
        z, s, c, m = self.sun(9, -56, 3, weapon="0x0255")
        self.assertIsNone(z.decide(1, s, c, m))

    def test_sun_breaks_stationary_zero_meter_wait_with_two_lives(self):
        z, s, c, m = self.sun(9, -36, 0, bars=0)
        s["players"][1]["lives_with_current"] = 2
        for t in range(1, 17):
            self.assertIsNone(z.decide(t, s, c, m))
        self.assertEqual([z.decide(t, s, c, m) for t in range(17, 25)],
                         [(key, "霸王虎爪对空") for key in [DOWN]*4 + [UP | A]*4])

    def test_sun_extra_life_wait_does_not_broaden_other_claw_windows(self):
        for dx, dy, mode, hand, bars in (
                (-36, 0, 3, "0x0254", 0), (-22, 0, 2, "0x0254", 0),
                (-66, 0, 2, "0x0254", 0), (-36, -1, 2, "0x0254", 0),
                (-36, 7, 2, "0x0254", 0), (-36, 0, 2, "0x0255", 0),
                (-36, 0, 2, "0x0254", 1), (-36, 0, 2, "0x0254", None)):
            z, s, c, m = self.sun(9, dx, dy, bars=bars, mode=mode, weapon=hand)
            s["players"][1]["lives_with_current"] = 2
            for f in range(1, 22):
                self.assertIsNone(z.decide(f, s, c, m))

    def test_sun_still_count_restarts_when_observation_or_safety_changes(self):
        for event in ("gap", "turn", "approach", "edge", "lane", "meter", "health"):
            z, s, c, m = self.sun(9, -36, 0, bars=0)
            p = s["players"][1]
            p["lives_with_current"] = 2
            for f in range(1, 17):
                self.assertIsNone(z.decide(f, s, c, m))
            if event == "turn":
                m[36]["world_y"] -= 1
            elif event == "approach":
                m[29]["world_x"] += 1
            elif event == "health":
                c[36]["hp"] -= 1
            elif event in ("edge", "lane"):
                s["edge_attacks" if event == "edge" else "hit_lanes"] = [{}]
            elif event == "meter":
                p["gauge_full"] = 1
            if event != "gap":
                self.assertIsNone(z.decide(17, s, c, m))
            s.pop("edge_attacks", None)
            s.pop("hit_lanes", None)
            p["gauge_full"] = 0
            self.assertIsNone(z.decide(18, s, c, m))
            self.assertIsNone(z.cast)

    def test_hidden_sun_roar_requires_a_spear_and_stationary_target(self):
        for dx, dy, hand, bars, key in (
                (-143, -2, "0x0254", 1, B), (-119, 4, "0x0254", 5, B),
                (-26, -2, "0x0254", 1, B), (-41, 2, "0x0254", 0, A),
                (-50, 2, "0x0255", 5, A), (-26, -2, "0x0255", 0, A),
                (-83, -2, "0x0255", 1, None), (-50, 3, "0x0255", 5, None),
                (-188, 4, "0x0254", 5, None), (-41, 2, None, 5, None),
                (-25, 0, "0x0254", 5, None), (-41, 2, "0x0254", None, None)):
            z, s, c, m = self.sun(20, dx, dy, weapon=hand, bars=bars, mode=3)
            if key is None:
                self.assertIsNone(z.decide(1, s, c, m))
            else:
                self.assertEqual([z.decide(t, s, c, m)[0] for t in range(1, 9)],
                                 [DOWN]*4 + [UP | key]*4)
        z, s, c, m = self.sun(20, -83, -2, speed=6)
        self.assertIsNone(z.decide(1, s, c, m))

    def test_sun_attached_paper_and_incoming_paper_are_different(self):
        for role in (9, 20):
            for dx, dy, palette, shape, blocked in (
                    (34, -60, 7, 0x5E38F7, True), (41, -60, 7, 0x5E38F7, True),
                    (-42, -59, 7, 0x5E38F7, True), (70, -60, 7, 0x5E38F7, False),
                    (2, -19, 7, 0x5E38F7, False), (8, -60, 12, 0x450F5B, False)):
                z, s, c, m = self.sun(role, -88, -2, speed=6 if role == 9 else 0)
                s["sprites"].append((277+dx-16, 140+dy-9, 32, 19, palette, 0, shape))
                self.assertEqual(z.decide(1, s, c, m) is None, blocked)
                self.assertFalse(sky._talisman(s, s["players"][1]))
        z, s, c, m = self.sun(20, -41, 2)
        self.assertEqual(z.decide(1, s, c, m)[0], DOWN)
        s["sprites"].append((295, 71, 32, 19, 7, 0, 0x5E38F7))
        self.assertIsNone(z.decide(2, s, c, m))
        self.assertIsNone(z.cast)

    def test_sun_rejects_invalid_identity_close_threat_and_interrupted_cast(self):
        for reason in ("portrait", "hand", "gap", "slot", "health", "dip", "soldier", "barrel"):
            z, s, c, m = self.sun(9, -88, -9, speed=6)
            if reason == "portrait":
                s["players"][1]["character_id"] = 17
            elif reason == "hand":
                s["players"][1]["weapon_id_hint"] = "0x0253"
            elif reason == "slot":
                s["boss"]["slot"] = 1
            elif reason == "health":
                s["boss"]["hp_pixels"] -= 1
            elif reason == "dip":
                m[29]["vertical_offset"] = -84
            elif reason in ("soldier", "barrel"):
                c[30] = dict(role=65 if reason == "barrel" else 51, hp=13)
                m[30] = dict(m[36], world_x=m[36]["world_x"]+86, mode=3)
            self.assertIsNone(z.decide(2 if reason == "gap" else 1, s, c, m))
        z, s, c, m = self.sun(20, -41, 2)
        self.assertEqual(z.decide(1, s, c, m)[0], DOWN)
        s["players"][1]["weapon_id_hint"] = "0x0255"
        self.assertIsNone(z.decide(2, s, c, m))
        self.assertIsNone(z.cast)

    def archer(self, dx, dy, *, z=-85, bars=2, wood=None):
        s, c, m = flying(14, dx, dy)
        s["players"][1].update(character_id=12, weapon_id_hint="0x0246", gauge_full=bars)
        s["boss"] = dict(name="左慈", slot=2, hp_pixels=665)
        m[29].update(vertical_offset=z, mode=2)
        if wood is not None:
            x, y, mode = wood
            c[28] = dict(role=65, hp=116)
            m[28] = dict(m[36], world_x=m[36]["world_x"]+x,
                         world_y=m[36]["world_y"]+y, mode=mode)
        return s, c, m

    def test_hidden_archer_catches_both_enemies_in_observed_approaches(self):
        for dx, dy, wood in ((-159, 34, (-91, 0, 2)), (-127, 34, (-67, 0, 2)),
                             (-93, 34, (-85, 0, 8)), (-69, 34, (-85, 0, 8)),
                             (-63, 34, (-85, 0, 8)), (-35, 19, (-85, -15, 1))):
            with self.subTest(dx=dx, dy=dy, wood=wood):
                s, c, m = self.archer(dx, dy, wood=wood)
                ctrl = sky.ZuoCi()
                self.assertEqual([ctrl.decide(t, s, c, m)[0] for t in range(8)],
                                 [DOWN]*4 + [UP | B]*4)

    def test_hidden_archer_holds_when_the_two_lines_no_longer_match(self):
        for dx, dy, wood in ((-160, 34, (-91, 0, 2)), (-127, 33, (-67, 0, 2)),
                             (-85, 34, (-84, 0, 8)), (-42, 31, (-85, -3, 2)),
                             (-33, 16, (-85, -18, 1)), (-85, 12, (-93, -23, 1)),
                             (-50, 6, (2, -6, 2)), (50, 6, (29, -6, 2))):
            with self.subTest(dx=dx, dy=dy, wood=wood):
                s, c, m = self.archer(dx, dy, wood=wood)
                self.assertIsNone(sky.ZuoCi().decide(0, s, c, m))
        for fail in ("two", "overhead", "right", "dive", "empty"):
            with self.subTest(fail=fail):
                s, c, m = self.archer(-85, 34, wood=(-85, 0, 8))
                if fail == "two":
                    c[30] = dict(c[28])
                elif fail == "overhead":
                    m[28]["vertical_offset"] = -15
                elif fail == "right":
                    s["sprites"][0] = (123, 128, 64, 88, 6, 0, 1)
                elif fail == "dive":
                    m[29]["mode"] = 3
                else:
                    s["players"][1]["gauge_full"] = 0
                self.assertIsNone(sky.ZuoCi().decide(1, s, c, m))

    def test_hidden_archer_prefers_meter_free_shot_at_long_range_or_on_a_dip(self):
        for dx, dy, z, bars, key in ((-32, 6, -85, 1, B), (-193, 14, -85, 1, B),
                                     (-50, 5, -85, 0, A), (-269, 7, -85, 2, A),
                                     (-159, 5, -76, 2, A), (-49, 6, -73, 1, A),
                                     (-43, 15, -85, 0, None), (-244, 15, -85, 1, None),
                                     (-261, 10, -75, 1, None), (-12, 1, -82, 1, None)):
            with self.subTest(dx=dx, dy=dy, z=z, bars=bars):
                s, c, m = self.archer(dx, dy, z=z, bars=bars)
                ctl = sky.ZuoCi()
                if key is None:
                    self.assertIsNone(ctl.decide(1, s, c, m))
                else:
                    self.assertEqual([ctl.decide(t, s, c, m)[0] for t in range(8)],
                                     [DOWN]*4 + [UP | key]*4)
        s, c, m = self.archer(-50, 5)
        for stale in (dict(weapon_id_hint=None), dict(weapon_id_hint="0x0244"),
                      dict(character_id=3), dict(weapon_id_hint="0x025D")):
            bad = dict(s, players={1: dict(s["players"][1], **stale)})
            self.assertIsNone(sky.ZuoCi().decide(1, bad, c, m))
        for panel in (None, dict(s["boss"], slot=1), dict(s["boss"], hp_pixels=664)):
            self.assertIsNone(sky.ZuoCi().decide(1, dict(s, boss=panel), c, m))

    def test_reverse_guan_yu_intercepts_level_crane_with_the_blue_dragon_blade(self):
        for dx, dy, z, weapon, meter, barrel, key in (
                (-140, -16, -85, "0x023E", 3, True, B),
                (-49, -10, -85, "0x023E", 0, False, A),
                (-49, -10, -85, "0x023E", 0, True, None),
                (-49, -10, -85, None, 3, False, None),
                (-49, -10, -77, "0x023E", 3, False, None),
                (-49, -10, -85, "0x023E", None, False, None),
                (-141, -10, -85, "0x023E", 3, False, None),
                (-49, -17, -85, "0x023E", 3, False, None)):
            with self.subTest(dx=dx, dy=dy, z=z, meter=meter, weapon=weapon, barrel=barrel):
                s, c, m = flying(11, dx, dy)
                s["players"][1].update(gauge_full=meter, weapon_id_hint=weapon)
                m[29]["vertical_offset"] = z
                if barrel:
                    c[30] = dict(hp=8, role=65)
                ctrl = sky.ZuoCi()
                if key is None:
                    self.assertIsNone(ctrl.decide(0, s, c, m))
                else:
                    self.assertEqual([ctrl.decide(f, s, c, m)[0] for f in range(8)],
                                     [DOWN] * 4 + [UP | key] * 4)
    def test_wait_out_crane_with_last_point_after_withdrawal(self):
        for hp in (0, 1, 2):
            with self.subTest(hp=hp):
                s, c, m = flying(2, -59, 7)
                c[29]["hp"] = hp
                z = sky.ZuoCi()
                chosen = z.decide(100, s, c, m)
                if hp <= 1:
                    self.assertIsNone(chosen)
                    self.assertIsNone(z.cast)
                else:
                    self.assertEqual(chosen[0], DOWN)
    def test_fire_bow_uses_an_upward_arrow_at_range_and_reserves_meter_for_close_flight(self):
        for dx, bars, key in ((-39, 1, B), (-52, 2, B), (-83, 1, B),
                              (-52, 0, A), (-84, 2, A), (-227, 3, A)):
            s, c, m = flying(3, dx, 4)
            s["players"][1].update(gauge_full=bars, weapon_id_hint="0x0246")
            s["boss"] = dict(name="左慈", slot=2, hp_pixels=665)
            z = sky.ZuoCi()
            self.assertEqual([z.decide(f, s, c, m)[0] for f in range(8)],
                             [DOWN]*4 + [UP | key]*4)

    def test_fire_bow_rejects_buried_slot_stale_bar_wrong_gear_and_dives(self):
        s, c, m = flying(3, -52, 4)
        p = s["players"][1]
        good = dict(name="左慈", slot=2, hp_pixels=665)
        z = sky.ZuoCi()
        p["weapon_id_hint"] = "0x0246"
        for panel in (None, dict(good, name="甘宁"), dict(good, slot=None),
                      dict(good, slot=1), dict(good, hp_pixels=664)):
            self.assertIsNone(z.decide(1, dict(s, boss=panel), c, m))
        s["boss"] = good
        for bad in (None, "0x0244", "0x0247"):
            p["weapon_id_hint"] = bad
            self.assertIsNone(z.decide(1, s, c, m))
        p["weapon_id_hint"] = "0x0246"
        for patch in (dict(mode=1), dict(vertical_offset=-76), dict(world_x=1530),
                      dict(world_x=1337), dict(world_y=227)):
            self.assertIsNone(z.decide(1, s, c, {36: m[36], 29: dict(m[29], **patch)}))
        c[28] = dict(role=65, hp=120)
        self.assertIsNone(z.decide(1, s, c, m))
        c[28]["hp"] = 0
        self.assertEqual(z.decide(1, s, c, m)[0], DOWN)
        p["weapon_id_hint"] = None
        self.assertIsNone(z.decide(2, s, c, m))

    def test_guan_yu_saves_the_dragon_for_a_close_level_pass(self):
        s, c, m = flying(0, -61, -13)
        p = s["players"][1]
        pilot = sky.ZuoCi()
        self.assertIsNone(pilot.decide(0, s, c, m))
        p["weapon_id_hint"] = "0x023E"
        m[29]["vertical_offset"] = -81
        self.assertIsNone(pilot.decide(1, s, c, m))
        m[29]["vertical_offset"] = -85
        m[29]["world_x"] = 1435
        self.assertIsNone(pilot.decide(2, s, c, m))
        m[29]["world_x"] = 1504
        self.assertEqual([pilot.decide(f, s, c, m) for f in range(3, 11)],
                         [(key, "狂龙出海对空") for key in [RIGHT]*4 + [LEFT | B]*4])
        self.assertIsNone(pilot.decide(11, s, c, m))
        for f in range(12, 23):
            self.assertIsNone(pilot.decide(f, s, c, m))
        p["gauge_full"] = 0
        m[29]["world_y"] = 210
        self.assertEqual(pilot.decide(23, s, c, m), (DOWN, "飞龙在天对空"))

    def test_wise_fan_requires_continuous_evidence(self):
        s, c, m = flying(role=16)
        s.update(chapter_signal=6)
        p = s["players"][1]
        p.update(character_id=14, item_candidates=[dict(id="0x024C", count=1)])
        ice = "0x024D"
        for lost in ("form", "bag", "gap", "transition", "owner", "contradiction", "team"):
            fan = sky.HeldFan()
            self.assertIs(fan.observe(1, s, c), s)
            p.update(weapon_id_hint=ice)
            fan.observe(2, s, c)
            p.update(weapon_id_hint=None)
            self.assertIs(fan.observe(3, s, c), s)
            p.update(weapon_id_hint=ice)
            fan.observe(4, s, c)
            fan.observe(5, s, c)
            p.update(weapon_id_hint=None)
            self.assertEqual(fan.observe(6, s, c)["players"][1]["weapon_id_hint"], ice)
            self.assertIsNone(p["weapon_id_hint"])
            if lost == "gap":
                self.assertIs(fan.observe(8, s, c), s)
                continue
            stale = dict(s, players={1: dict(p)})
            if lost == "team":
                stale["players"][2] = {}
            elif lost == "transition":
                stale.update(transition=True)
            else:
                stale["players"][1].update({
                    "form": dict(form_hint="曹仁"), "bag": dict(item_candidates=[]),
                    "owner": dict(character_id=5), "contradiction": dict(weapon_id_hint="0x0248")
                }[lost])
            self.assertIs(fan.observe(7, stale, c), stale)
            self.assertIs(fan.observe(8, s, c), s)

    def test_wise_kongming_uses_lanterns_or_early_jump(self):
        s, c, m = flying(role=16)
        pilot = sky.ZuoCi()
        self.assertIsNone(pilot.decide(0, s, c, m))
        s["players"][1].update(weapon_id_hint="0x024D")
        self.assertIsNone(pilot.decide(1, s, c, m))
        m[29]["vertical_offset"] = -71
        self.assertEqual([pilot.decide(f, s, c, m)[0] for f in range(2, 10)],
                         [DOWN]*4 + [UP | B]*4)
        s["players"][1]["gauge_full"] = 0
        self.assertEqual(pilot.decide(100, s, c, m)[0], B)
        m[36]["vertical_offset"] = -25
        self.assertEqual([pilot.decide(f, s, c, m)[0] for f in range(101, 113)],
                         [B]*3 + [0]*8 + [A])

    def test_jin_ma_chao_locks_the_crane_and_uses_its_measured_lanes(self):
        for dx, dy, power, expected in ((-179, 13, 2, UP), (-228, 26, 1, UP),
                                         (-229, 15, 5, None), (-151, 27, 2, None),
                                         (-131, 15, 0, DOWN), (-132, 15, 0, None),
                                         (-52, 5, 0, DOWN), (-5, 3, None, None)):
            s, c, m = flying(15, dx, dy)
            s["boss"] = dict(name="左慈", slot=2, hp_pixels=665)
            s["players"][1].update(character_id=13, weapon_id_hint="0x024A", gauge_full=power)
            result = sky.ZuoCi().decide(100, s, c, m)
            self.assertEqual(result and result[0], expected, (dx, dy, power))

    def test_jin_ma_chao_does_not_guess_a_reversed_sequence_under_the_talisman(self):
        for reason in ("panel", "slot", "hp", "weapon", "hero", "low", "barrel", "marker", "clear"):
            s, c, m = flying(15, -52, 5)
            p = s["players"][1]
            p.update(character_id=4 if reason == "hero" else 13, center_x=319, lane_y=193,
                     weapon_id_hint="0x0248" if reason == "weapon" else "0x024A")
            s["boss"] = dict(name="左慈" if reason != "panel" else "曹操",
                             slot=1 if reason == "slot" else 2, hp_pixels=664 if reason == "hp" else 665)
            if reason == "low":
                m[29]["vertical_offset"] = -77
            if reason == "barrel":
                c[28] = dict(role=65, hp=3)
            q = sky.ZuoCi()
            s["sprites"].append((12, 124, 32, 19, 7, 0, 0x5E38F7))
            if reason == "marker":
                self.assertEqual(q.decide(0, s, c, m), (UP, "落石阵对空"))
                s["sprites"].append((316, 124, 32, 19, 7, 0, 0x5E38F7))
            if reason == "clear":
                self.assertEqual([q.decide(f, s, c, m)[0] for f in range(1, 9)],
                                 [UP]*4 + [DOWN | B]*4)
            else:
                self.assertIsNone(q.decide(1, s, c, m), reason)
                self.assertIsNone(q.cast)

    def test_ma_chao_raining_stones_in_level_flight(self):
        s, c, m = flying(4, -131, -6)
        p = s["players"][1]
        pilot = sky.ZuoCi()
        for weapon in (None, "0x0248", "0x024B"):
            p["weapon_id_hint"] = weapon
            self.assertIsNone(pilot.decide(0, s, c, m))
        p["weapon_id_hint"] = "0x024A"
        self.assertEqual([pilot.decide(f, s, c, m)[0] for f in range(1, 9)],
                         [UP]*4 + [DOWN | B]*4)
        for f in range(9, 111):
            self.assertIsNone(pilot.decide(f, s, c, m))
        self.assertEqual(pilot.decide(111, s, c, m), (UP, "落石阵对空"))
        p["weapon_id_hint"] = None
        self.assertIsNone(pilot.decide(112, s, c, m))

    def test_ma_chao_ignores_dives_and_uses_kick_without_meter(self):
        for dx, dy, z in ((-69, -5, -72), (-5, 0, -78), (-25, 0, -83),
                          (-49, 0, -85), (-132, 0, -85), (-80, 7, -85)):
            s, c, m = flying(4, dx, dy)
            s["players"][1]["weapon_id_hint"] = "0x024A"
            m[29]["vertical_offset"] = z
            self.assertIsNone(sky.ZuoCi().decide(0, s, c, m))
        s, c, m = flying(4, -50, 0)
        s["players"][1].update(weapon_id_hint="0x024A", gauge_full=0)
        pilot = sky.ZuoCi()
        self.assertEqual([pilot.decide(f, s, c, m)[0] for f in range(8)],
                         [DOWN]*4 + [UP | A]*4)
        c[28] = dict(role=65, hp=120)
        self.assertIsNone(sky.ZuoCi().decide(0, s, c, m))

    def test_ground_launchers(self):
        for role, keys in ((2, [DOWN]*4 + [UP | A]*4),
                           (1, [DOWN]*3 + [DOWN | LEFT]*3 + [LEFT | A]*3),
                           (6, [DOWN]*4 + [UP | B]*4)):
            with self.subTest(role=role):
                pilot = sky.ZuoCi()
                args = flying(role=role)
                self.assertEqual([pilot.decide(f, *args)[0] for f in range(len(keys))], keys)
                self.assertIsNone(pilot.decide(len(keys), *args))

    def test_diao_chan_meter_and_claw(self):
        for weapon, gauge, button in (("0x024E", 0, A), ("0x024F", 2, B),
                                      ("0x0250", 3, A), (None, 2, A)):
            s, c, m = flying(role=6)
            s["players"][1].update(weapon_id_hint=weapon, gauge_full=gauge)
            pilot = sky.ZuoCi()
            for f in range(4):
                self.assertEqual(pilot.decide(f, s, c, m)[0], DOWN)
            self.assertEqual(pilot.decide(4, s, c, m)[0], UP | button)

    def test_hidden_diao_chan_intercepts_without_spending_meter(self):
        for hand, bars in (("0x024E", 0), ("0x024F", 1), ("0x024F", 5)):
            s, c, m = flying(17, -80, -9)
            s["players"][1].update(weapon_id_hint=hand, gauge_full=bars)
            pilot = sky.ZuoCi()
            self.assertEqual([pilot.decide(f, s, c, m)[0] for f in range(8)],
                             [DOWN]*4 + [UP | A]*4)
            self.assertIsNone(pilot.decide(8, s, c, m))

    def test_hidden_diao_chan_requires_a_clear_line_and_known_dagger(self):
        for dx, dy, hand in ((-93, 0, "0x024F"), (-75, 13, "0x024F"),
                             (-70, 4, None), (-70, 4, "0x0250")):
            s, c, m = flying(17, dx, dy)
            s["players"][1]["weapon_id_hint"] = hand
            self.assertIsNone(sky.ZuoCi().decide(1, s, c, m))
        s, c, m = flying(17, -92, 12)
        s["players"][1]["weapon_id_hint"] = "0x024F"
        c[28] = dict(role=65, hp=120)
        self.assertIsNone(sky.ZuoCi().decide(1, s, c, m))
        c[28]["hp"] = 0
        self.assertEqual(sky.ZuoCi().decide(2, s, c, m)[0], DOWN)

    def test_hidden_spearmen_use_measured_attacks_against_level_flight(self):
        cases = ((12, "0x0241", -90, 13, "虎炮", [RIGHT]*4 + [LEFT | B]*4),
                 (13, "0x0243", -61, -14, "日月双华",
                  [DOWN]*3 + [DOWN | LEFT]*3 + [LEFT | B]*3))
        for role, hand, dx, dy, name, keys in cases:
            s, c, m = flying(role, dx, dy)
            s["players"][1]["weapon_id_hint"] = hand
            pilot = sky.ZuoCi()
            self.assertEqual([pilot.decide(f, s, c, m) for f in range(len(keys))],
                             [(key, name+"对空") for key in keys])
            self.assertIsNone(pilot.decide(len(keys), s, c, m))
            for f in range(len(keys)+1, 18):
                self.assertIsNone(pilot.decide(f, s, c, m))

    def test_hidden_spearmen_no_meter_or_crane_leaving_level_flight(self):
        for role, hand, reach, lane in ((12, "0x0241", 82, 10), (13, "0x0243", 96, 8)):
            for energy, z in ((0, -85), (1, -77), (None, -85)):
                s, c, m = flying(role, -reach, lane)
                s["players"][1].update(weapon_id_hint=hand, gauge_full=energy)
                m[29]["vertical_offset"] = z
                pilot = sky.ZuoCi()
                self.assertEqual([pilot.decide(f, s, c, m)[0] for f in range(8)],
                                 [DOWN]*4 + [UP | A]*4)

    def test_hidden_spearmen_abort_on_sealed_weapon_or_live_barrel(self):
        for role, hand in ((12, "0x0241"), (13, "0x0243")):
            s, c, m = flying(role, -47, 3)
            p = s["players"][1]
            pilot = sky.ZuoCi()
            for f, weapon in enumerate((None, "0x0242", "0x023F", "0x025C")):
                p["weapon_id_hint"] = weapon
                self.assertIsNone(pilot.decide(f, s, c, m))
            p["weapon_id_hint"] = hand
            c[28] = dict(role=65, hp=35)
            self.assertIsNone(pilot.decide(4, s, c, m))
            c[28]["hp"] = 0
            self.assertIsNotNone(pilot.decide(5, s, c, m))
            p["weapon_id_hint"] = None
            self.assertIsNone(pilot.decide(6, s, c, m))
            self.assertIsNone(pilot.cast)

    def test_not_an_airborne_target(self):
        for who in (0, 3, 8, 13, 19):
            self.assertIsNone(sky.ZuoCi().decide(1, *flying(role=who)))
        for args in (flying(dx=-96), flying(dy=25), flying(1, -85)):
            self.assertIsNone(sky.ZuoCi().decide(1, *args))
        s, c, m = flying()
        for patch in (dict(chapter=5), dict(phase_byte=0), dict(players={}), dict(pause_combat=True),
                      dict(players={1: s["players"][1], 2: {}})):
            self.assertIsNone(sky.ZuoCi().decide(1, dict(s, **patch), c, m))
        for patch in (dict(vertical_offset=0), dict(mode=8), dict(world_x=None)):
            self.assertIsNone(sky.ZuoCi().decide(1, s, c, {36: m[36], 29: dict(m[29], **patch)}))
        c[28] = dict(role=65, hp=35)
        self.assertIsNone(sky.ZuoCi().decide(1, s, c, m))

    def test_cancel_on_damage_death_and_discontinuity(self):
        s, c, m = flying()
        pilot = sky.ZuoCi()
        self.assertEqual(pilot.decide(1, s, c, m)[0], DOWN)
        c[36]["hp"] -= 1
        self.assertIsNone(pilot.decide(2, s, c, m))
        self.assertEqual(pilot.decide(6, s, c, m)[0], DOWN)
        c[29]["hp"] = 0
        self.assertIsNone(pilot.decide(7, s, c, m))

    def test_finale_keeps_a_crane_slot_but_is_not_the_crane_fight(self):
        s, c, m = flying()
        s.update(phase_byte=8, section_signal=7)
        c[28] = dict(role=44, hp=704)
        m[28] = m[29]
        c[29] = dict(role=9, hp=704)
        c[30] = dict(role=22, hp=704)
        self.assertIsNone(sky.ZuoCi().decide(1, s, c, m))

    def test_turn_before_the_first_directional_key(self):
        s, c, m = flying()
        s["sprites"] = [(123, 128, 64, 88, 6, 0, 1)]
        pilot = sky.ZuoCi()
        self.assertEqual(pilot.decide(1, s, c, m)[0], LEFT)
        s["sprites"] = [(123, 128, 64, 88, 6, 1, 1)]
        self.assertEqual(pilot.decide(2, s, c, m)[0], DOWN)
        s["players"][1]["open_panel"] = "items"
        self.assertIsNone(pilot.decide(3, s, c, m))

    def test_water_fan_lightning_in_front_on_the_same_lane(self):
        s, c, m = flying(5, -147, 12)
        p = s["players"][1]
        self.assertIsNone(sky.ZuoCi().decide(1, s, c, m))
        p["weapon_id_hint"] = "0x024D"
        c[28] = dict(role=65, hp=120)
        pilot = sky.ZuoCi()
        self.assertEqual([pilot.decide(f, s, c, m)[0] for f in range(8)],
                         [RIGHT]*4 + [LEFT | B]*4)
        self.assertIsNone(pilot.decide(8, s, c, m))
        self.assertIsNone(pilot.decide(9, s, c, m))
        m[29]["world_x"] -= 3
        self.assertIsNone(sky.ZuoCi().decide(10, s, c, m))

    def test_water_fan_ground_and_confirmed_air_taps(self):
        s, c, m = flying(5, -52, 3)
        s["players"][1].update(weapon_id_hint="0x024D", gauge_full=0)
        pilot = sky.ZuoCi()
        self.assertEqual([pilot.decide(f, s, c, m)[0] for f in range(4)], [A]*4)
        m[29]["world_x"] -= 16
        for z, expected in ((-45, (A, "原地跳跃攻击对空")), (0, None)):
            m[36]["vertical_offset"] = 0
            pilot = sky.ZuoCi()
            self.assertEqual([pilot.decide(f, s, c, m)[0] for f in range(17)],
                             [B]*4 + [0]*13)
            m[36]["vertical_offset"] = z
            self.assertEqual(pilot.decide(17, s, c, m), expected)


    @staticmethod
    def _hidden_pang(dx=-46, dy=19):
        s, c, m = flying(19, dx, dy)
        s["players"][1].update(weapon_id_hint="0x0253", gauge_full=2)
        s["boss"] = dict(name="左慈", slot=2, hp_pixels=c[29]["hp"])
        m[29]["mode"] = 2
        if dx > 0:
            spr = s["sprites"][0]
            s["sprites"][0] = (*spr[:5], 0, spr[6])
        return s, c, m

    def test_talisman_interrupts_hidden_pang_jump_and_half_circle(self):
        # Same yellow mark as Jin Ma Chao. Observed A/B swap as well as
        # inverted axes. Never build a replacement sequence from the icon.
        for dx, dy in ((-46, 19), (-62, 7)):
            for center, left in ((235, 242), (145, 152)):
                s, c, m = self._hidden_pang(dx, dy)
                s["players"][1].update(center_x=center, lane_y=170)
                pilot = sky.ZuoCi()
                s["sprites"].append((left - 80, 102, 32, 19, 7, 0, 0x5E38F7))
                self.assertIsNotNone(pilot.decide(0, s, c, m))
                s["sprites"].append((left, 102, 32, 19, 7, 0, 0x5E38F7))
                self.assertIsNone(pilot.decide(1, s, c, m))
                self.assertIsNone(pilot.cast)
                self.assertIsNone(sky.ZuoCi().decide(2, s, c, m))

    def test_hidden_pang_decides_the_half_circle_from_facing_and_waits_before_spending_again(self):
        for dx, dy, side, back in ((-46, 19, LEFT, RIGHT), (22, -15, RIGHT, LEFT),
                                   (-433, -5, LEFT, RIGHT), (-362, 6, LEFT, RIGHT)):
            with self.subTest(dx=dx):
                s, c, m = self._hidden_pang(dx, dy)
                z = sky.ZuoCi()
                keys = (back, back | DOWN, DOWN, DOWN | side, side | B)
                self.assertEqual([z.decide(f, s, c, m) for f in range(20)],
                                 [(key, "落石阵对空") for key in keys for _ in range(4)])
                for f in range(20, 110):
                    self.assertIsNone(z.decide(f, s, c, m))
                self.assertEqual(z.decide(110, s, c, m), (back, "落石阵对空"))

    def test_hidden_pang_keeps_meter_at_jump_distance_and_checks_liftoff(self):
        for dx, bars, height in ((-60, 0, -34), (-75, 2, -50), (-55, 5, 0)):
            s, c, m = self._hidden_pang(dx, 7)
            s["players"][1]["gauge_full"] = bars
            z = sky.ZuoCi()
            self.assertEqual([z.decide(f, s, c, m)[0] for f in range(17)], [B]*4 + [0]*13)
            m[36]["vertical_offset"] = height
            key = z.decide(17, s, c, m)
            self.assertEqual(key, (A, "原地跳跃攻击对空") if height else None)
            self.assertEqual(z.next_special, 0)

    def test_hidden_pang_requires_confirmed_knife_crane_and_a_clear_approach(self):
        for dx, dy in ((4, -5), (-19, 0), (-54, 3), (-70, 13), (-101, 4), (-437, 1), (-22, 20)):
            self.assertIsNone(sky.ZuoCi().decide(0, *self._hidden_pang(dx, dy)))
        s, c, m = self._hidden_pang()
        for panel in (None, dict(s["boss"], hp_pixels=1), dict(s["boss"], slot=None)):
            self.assertIsNone(sky.ZuoCi().decide(0, dict(s, boss=panel), c, m))
        for bar in (None, 0, 6):
            s["players"][1]["gauge_full"] = bar
            self.assertIsNone(sky.ZuoCi().decide(0, s, c, m))
        s["players"][1]["gauge_full"] = 2
        for patch in (dict(vertical_offset=-76), dict(mode=3)):
            self.assertIsNone(sky.ZuoCi().decide(0, s, c, {36: m[36], 29: dict(m[29], **patch)}))
        c[28] = dict(role=65, hp=1)
        self.assertIsNone(sky.ZuoCi().decide(0, s, c, m))
        c[28]["hp"] = 0
        for bad in (None, "0x0251", "0x0252"):
            z = sky.ZuoCi()
            s["players"][1]["weapon_id_hint"] = "0x0253"
            self.assertEqual(z.decide(0, s, c, m)[0], RIGHT)
            s["players"][1]["weapon_id_hint"] = bad
            self.assertIsNone(z.decide(1, s, c, m))
            self.assertIsNone(z.cast)

    @staticmethod
    def _pang_pass(distance=131, speed=12, height=-53, before=-55, lane=-2, bars=5,
                   weapon="0x0253", side=1, stale=False, switch=False, mark=False, face=True):
        skybot = sky.ZuoCi()
        s, c, m = flying(8, side*(distance-speed), lane)
        p = s["players"][1]
        p.update(weapon_id_hint=weapon, gauge_full=bars, center_x=155, lane_y=216)
        s["boss"] = dict(name="左慈", slot=2, hp_pixels=c[29]["hp"])
        if (side == 1) == face:
            spr = s["sprites"][0]
            s["sprites"][0] = (*spr[:5], 0, spr[6])
        if mark:
            s["sprites"].append((139, 147, 32, 19, 7, 0, 0x5E38F7))
        m[29]["vertical_offset"] = before
        skybot.decide(1, s, c, m)
        m[29]["vertical_offset"] = height
        m[29]["world_x"] += side * speed
        if switch:
            c[29]["hp"] -= 1
        return skybot.decide(3 if stale else 2, s, c, m)

    def test_pang_storm_follows_a_confirmed_receding_dive(self):
        for side in (1, -1):
            self.assertEqual(self._pang_pass(side=side), (DOWN, "暴风术对空"))
        for change in (dict(distance=119), dict(distance=151), dict(speed=0), dict(speed=-12),
                       dict(height=-66), dict(before=-50), dict(lane=8), dict(bars=1),
                       dict(weapon="0x0251"), dict(stale=True), dict(switch=True),
                       dict(mark=True), dict(face=False)):
            self.assertIsNone(self._pang_pass(**change), change)

    def test_pang_meter_free_defense_in_flight(self):
        self.assertEqual(self._pang_pass(30, 9, -74, -75, -3, 0), (DOWN, "左右劈山对空"))
        self.assertEqual(self._pang_pass(135, 0, -75, -73, -3, 0), (B, "原地跳跃攻击对空"))
        self.assertIsNone(self._pang_pass(135, 0, -75, -73, -3, 0, face=False))
        self.assertIsNone(self._pang_pass(30, -9, -74, -75, -3, 0))
        self.assertIsNone(self._pang_pass(135, 0, -85, -85, -3, 0))
        self.assertIsNone(self._pang_pass(135, 0, -75, -73, -3, 0, mark=True))

    def test_pang_tong_storm_after_the_barrel_recoils(self):
        s, c, m = flying(8, -264, 15)
        p = s["players"][1]
        p.update(weapon_id_hint="0x0253", gauge_full=2)
        m[29]["mode"] = 2
        c[28] = dict(role=65, hp=77)
        pilot = sky.ZuoCi()
        self.assertIsNone(pilot.decide(0, s, c, m))
        m[28] = dict(mode=3)
        self.assertIsNone(pilot.decide(1, s, c, m))
        m[28]["mode"] = 8
        self.assertEqual([pilot.decide(f, s, c, m) for f in range(2, 10)],
                         [(key, "暴风术对空") for key in [DOWN]*4 + [UP | B]*4])
        for f in range(10, 112):
            self.assertIsNone(pilot.decide(f, s, c, m))
        self.assertEqual(pilot.decide(112, s, c, m), (DOWN, "暴风术对空"))
        p["weapon_id_hint"] = None
        self.assertIsNone(pilot.decide(113, s, c, m))
        self.assertIsNone(pilot.cast)

    def test_pang_tong_does_not_spend_on_unconfirmed_flights(self):
        for role, code, gauge, dx, dy, mode, height in (
                (8, None, 3, -264, 15, 2, -85),
                (8, "0x0251", 3, -264, 15, 2, -85),
                (19, "0x0253", 3, -264, 15, 2, -85),
                (8, "0x0253", 0, -264, 15, 2, -85),
                (8, "0x0253", 2, -264, 15, 3, -85),
                (8, "0x0253", 2, -264, 15, 2, -72),
                (8, "0x0253", 2, -100, 15, 2, -85),
                (8, "0x0253", 2, -350, 15, 2, -85),
                (8, "0x0253", 2, -264, 26, 2, -85)):
            s, c, m = flying(role, dx, dy)
            s["players"][1].update(weapon_id_hint=code, gauge_full=gauge)
            m[29].update(mode=mode, vertical_offset=height)
            self.assertIsNone(sky.ZuoCi().decide(0, s, c, m))


if __name__ == "__main__":
    unittest.main()
