"""The two-slot attack belongs to the last spear on the Wu route."""
import unittest

if __package__:
    from .live_elephant import foot_supply, MILITIA
    from .live_tactics import Tactics
    from .live_foothold import Foothold
    from .test_live_foothold import weak
    from .test_live_tactics import body, pack
    from .pgm import A, B, D, DOWN, LEFT, RIGHT, UP
else:
    from live_elephant import foot_supply, MILITIA
    from live_tactics import Tactics
    from live_foothold import Foothold
    from test_live_foothold import weak
    from test_live_tactics import body, pack
    from pgm import A, B, D, DOWN, LEFT, RIGHT, UP


def mounted():
    s, c, m = weak()
    s.update(section_signal=1, boss=dict(slot=1, name="孟优", hp_width=704, hp_pixels=496))
    s["players"][2]["gauge_full"] = 1
    c[28] = dict(role=42, form=42, hp=496)
    m[28] = body(178, 181)
    return s, c, m


class Ride(unittest.TestCase):
    def test_do_not_join_a_rear_spearman_on_his_lane(self):
        s, c, m = mounted()
        s.update(section_signal=0, boss=None)
        m[28] = body(360, 150, mode=1)
        m[29] = body(22, 194, mode=3)
        plan = Foothold()
        self.assertEqual(plan.poll(10, s, c, m)[0], RIGHT | UP)
        m[37]["world_y"] = 151
        self.assertIsNone(plan.poll(12, s, c, m))
        m[37]["world_y"] = 191
        self.assertIsNone(plan.poll(66, s, c, m))

    def test_move_on_body_telegraph_but_no_metered_attacks_without_bar(self):
        s, c, m = mounted()
        s["boss"] = None
        m[28]["mode"] = 3
        plan = Foothold()
        self.assertEqual(plan.poll(13, s, c, m)[0], LEFT | DOWN)
        m[28]["mode"] = 2
        self.assertIsNone(plan.poll(15, s, c, m))

    def test_little_space_below_the_spear(self):
        s, c, m = mounted()
        m[28] = body(72, 225, mode=3)
        m[37]["world_y"] = 235
        self.assertEqual(Foothold().poll(20, s, c, m)[0], LEFT | A)
        m[37]["world_y"] = 208
        self.assertEqual(Foothold().poll(20, s, c, m)[0], RIGHT | DOWN)

    def test_spend_only_on_facing_body_and_confirmed_lane(self):
        s, c, m = mounted()
        plan = Foothold()
        self.assertEqual([plan.poll(22+i, s, c, m)[0] for i in range(5)], [LEFT]*4 + [RIGHT | B])
        s["players"][2]["gauge_full"] = 0
        self.assertFalse(plan.poll(27, s, c, m)[0] & B)
        for case in ("behind", "wait", "still", "no_meter", "dead", "wrong", "bar", "wide"):
            s, c, m = mounted()
            if case == "behind":
                m[28]["world_x"] = 90
            elif case == "wait":
                m[28]["world_x"] = 235
            elif case == "still":
                m[28]["mode"] = 8
            elif case == "no_meter":
                s["players"][2]["gauge_full"] = 0
            elif case == "dead":
                c[28]["hp"] = 0
            elif case == "wrong":
                c[28]["form"] = 45
            elif case == "bar":
                s["boss"]["slot"] = 2
            else:
                m[28]["world_y"] = 154
            with self.subTest(case=case):
                plan = Foothold()
                for i in range(8):
                    action = plan.poll(i, s, c, m)
                    self.assertFalse(action and action[0] & B)

    def test_interrupt_on_crossing_and_avoid_reissuing_when_the_bar_is_stale(self):
        s, c, m = mounted()
        plan = Foothold()
        plan.poll(10, s, c, m)
        m[28]["world_x"] = 85
        self.assertFalse(plan.poll(14, s, c, m)[0] & B)
        m[28]["world_x"] = 178
        self.assertFalse(plan.poll(15, s, c, m)[0] & B)
        s["boss"] = None
        self.assertIsNone(plan.poll(212, s, c, m))


    def test_hit_the_charging_flank_only_while_pinned(self):
        s, c, m = mounted()
        c[29] = dict(role=48, form=48, hp=10)
        m[28] = body(175, 190, mode=3)
        m[29] = body(41, 190, mode=3)
        self.assertEqual(Foothold().poll(10, s, c, m)[0], LEFT | A)
        for change in ("same", "far", "other", "knocked", "hidden", "alone"):
            s, c, m = mounted()
            c[29] = dict(role=48, form=48, hp=10)
            m[28] = body(175, 190, mode=3)
            m[29] = body(41, 190, mode=3)
            if change == "same":
                m[29]["world_x"] = 190
            elif change == "far":
                m[29]["world_y"] = 142
            elif change == "other":
                c[29]["role"] = 59
            elif change == "knocked":
                m[29]["mode"] = 8
            elif change == "hidden":
                s["boss"] = None
            else:
                c[29]["hp"] = 0
            with self.subTest(change=change):
                self.assertEqual(Foothold().poll(10, s, c, m)[0], LEFT | DOWN)

    def test_low_mounted_hp_one_stab_then_check_the_new_body(self):
        s, c, m = mounted()
        c[28]["hp"] = s["boss"]["hp_pixels"] = 205
        s["players"][2]["gauge_full"] = 0
        plan = Foothold()
        self.assertEqual([plan.poll(i, s, c, m)[0] for i in range(9)],
                         [DOWN]*3 + [DOWN | RIGHT]*3 + [RIGHT | A]*3)
        self.assertNotEqual(plan.poll(10, s, c, m)[0], DOWN)
        c[28]["form"] = c[28]["role"] = 45
        self.assertIsNone(plan.poll(11, s, c, m))
        c[28]["form"] = c[28]["role"] = 42
        plan = Foothold()
        self.assertEqual(plan.poll(10, s, c, m)[0], DOWN)
        c[37]["hp"] = 5
        self.assertNotEqual(plan.poll(13, s, c, m)[0], DOWN | RIGHT)


def unmounted():
    s, c, m = mounted()
    p = s["players"][2]
    p["gauge_full"] = 0
    pack(p, (MILITIA, 1))
    c[28] = dict(role=45, form=45, hp=116)
    s["boss"]["hp_pixels"] = 116
    m[28] = body(302, 184, mode=8, z=-125)
    c[29] = dict(role=58, form=58, hp=11)
    m[29] = body(73, 166)
    c[30] = dict(role=48, form=48, hp=35)
    m[30] = body(278, 171)
    return s, c, m


class Foot(unittest.TestCase):
    def test_militia_only_during_a_launch_and_after_dismount(self):
        s, c, m = unmounted()
        aim = foot_supply(s, c, m, True)
        self.assertEqual((aim.seat, aim.code, aim.slots), (2, MILITIA, (28,)))
        for case in ("mounted", "jump", "flank", "attack", "ally", "hidden", "other", "split", "no_room"):
            s, c, m = unmounted()
            if case == "mounted":
                c[28]["form"] = 42
            elif case == "jump":
                m[28]["mode"] = 3
            elif case == "flank":
                m[29]["world_x"] = 204
            elif case == "attack":
                m[29]["mode"] = 3
            elif case == "ally":
                c[36] = dict(hp=2)
            elif case == "hidden":
                s["boss"] = None
            elif case == "other":
                s.update(phase_byte=8)
            elif case == "split":
                pack(s["players"][2], (MILITIA, 2))
            else:
                m[28]["world_x"] = 205
            with self.subTest(case=case):
                self.assertIsNone(foot_supply(s, c, m, True))

    def test_militia_still_needs_the_same_owner_and_target_at_use(self):
        s, c, m = unmounted()
        tactic = Tactics(mission=True, last_spear=True)
        opts = list(tactic._options(100, s, c, m, {2}))
        self.assertTrue(any(x.code == MILITIA for x in opts))
        aim = foot_supply(s, c, m, False)
        self.assertIsNone(tactic.items._press(100, aim, (11, 13, 2), {MILITIA: 1}, c))
        c[28]["form"] = 42
        self.assertIsNone(tactic.items._press(100, aim, (11, 13, 1), {MILITIA: 1}, c))
        c[28]["form"] = 45
        self.assertEqual(tactic.items._press(100, aim, (11, 13, 1), {MILITIA: 1}, c)[0], D)
        self.assertFalse(tactic.items.stats)
        tactic.items.finish(100, (0, D))
        self.assertFalse(tactic.items.stats)
        pack(s["players"][2])
        tactic.items.observe(102, s, c, m, {2: (11, 13, 1)}, {2})
        self.assertEqual(tactic.items.stats["2P 民兵策消耗"], 1)

    def test_dismounted_leap_must_land_before_the_stab(self):
        s, c, m = unmounted()
        c[28]["hp"] = s["boss"]["hp_pixels"] = 56
        m[28] = body(48, 200, mode=3, z=-20)
        plan = Foothold()
        self.assertIsNone(plan.poll(1, s, c, m))
        s["section_signal"] = 2
        self.assertIsNone(plan.poll(2, s, c, m))
        m[28]["vertical_offset"] = 0
        self.assertEqual([plan.poll(i, s, c, m)[0] for i in range(3, 12)],
                         [DOWN]*3 + [DOWN | LEFT]*3 + [LEFT | A]*3)
        self.assertIsNone(plan.poll(12, s, c, m))
        m[28]["mode"] = 2
        self.assertIsNone(Foothold().poll(13, s, c, m))

    def test_separate_the_food_window_from_the_bridge_exit(self):
        s, c, m = unmounted()
        s.update(section_signal=2, timer_hint=10, boss=None)
        c[28]["hp"] = 0
        plan = Foothold()
        self.assertIsNone(plan.poll(0, s, c, m))  # Let pickup finish first.
        c[37]["hp"] = 44
        self.assertEqual(plan.poll(5, s, c, m)[0], RIGHT)
        s["camera"].update(x=1550, y=33)
        s["sprites"].append([298, 167, 256, 64, 22, 0, 0x7A7C39])
        m[37]["world_x"] = 1838
        self.assertEqual(plan.poll(10, s, c, m)[0], DOWN)
        c[30] = dict(role=42, hp=17)
        self.assertIsNone(plan.poll(11, s, c, m))
        c[30]["hp"] = 0
        s["timer_hint"] = 35
        self.assertIsNone(plan.poll(12, s, c, m))
        s.update(timer_hint=8, phase_byte=4)
        self.assertIsNone(plan.poll(13, s, c, m))

    def test_dormant_marines_can_leave_a_stationary_spear_waiting_forever(self):
        s, c, m = unmounted()
        s.update(phase_byte=4, section_signal=2, boss=None)
        c[37]["hp"] = 44
        for k in (28, 29, 30):
            c[k] = dict(role=63, form=63, hp=75)
            m[k] = body(390, 177, mode=0)
        plan = Foothold()
        self.assertEqual(plan.poll(10, s, c, m)[0], RIGHT)
        m[28]["mode"] = 3
        self.assertIsNone(plan.poll(11, s, c, m))
        c[28]["hp"] = c[30]["hp"] = 0
        self.assertEqual(plan.poll(12, s, c, m)[0], RIGHT)
        m[29]["world_x"] = 108
        self.assertIsNone(plan.poll(13, s, c, m))
        m[29]["world_x"] = 390
        c[29]["role"] = 68
        self.assertIsNone(plan.poll(14, s, c, m))

    def test_raft_deprioritizes_a_new_gold_bead_only_for_the_last_free_slot(self):
        s, c, m = unmounted()
        s.update(phase_byte=4, section_signal=3, boss=None)
        p = s["players"][2]
        stack = [(code, 1) for code in ("0x022D", "0x022C", "0x021E", "0x0226", "0x022B", "0x0225", "0x0224")]
        bead = dict(kind="inventory", item_id="0x022A")
        pack(p, *stack)
        self.assertTrue(Foothold.reserve_on_raft(s, c, bead))
        self.assertFalse(Foothold.reserve_on_raft(s, c, dict(kind="inventory", item_id="0x021B")))
        self.assertFalse(Foothold.reserve_on_raft(s, c, dict(kind="food", observed_heal_pixels=38)))
        pack(p, *stack[:-1])
        self.assertFalse(Foothold.reserve_on_raft(s, c, bead))
        for code in ("0x021B", "0x022A"):
            pack(p, *stack[:-1], (code, 1))
            self.assertFalse(Foothold.reserve_on_raft(s, c, bead))

    def test_walk_to_the_tomb_by_the_survivor_sprite_and_clear_bank(self):
        s, c, m = unmounted()
        p = s["players"][2]
        s.update(phase_byte=4, section_signal=3, boss=None, timer_hint=11)
        s["camera"].update(x=1600, y=6)
        s["sprites"].append([-66, 135, 192, 123, 22, 0, 0x7A98E6])
        p["center_x"] = 322
        m[37]["world_x"] = 1351
        c[28] = dict(role=56, hp=41)
        m[28] = body(1707, 188)
        plan = Foothold()
        self.assertEqual(plan.poll(12, s, c, m)[0], UP | LEFT)
        s["section_signal"] = 4
        p["center_x"] = 218
        m[37]["world_x"] = 1247
        self.assertEqual(plan.poll(13, s, c, m)[0], UP)
        c[28]["role"] = 68
        m[28] = body(1290, 205)
        self.assertIsNone(plan.poll(14, s, c, m))
        c[28]["hp"] = 0
        s["sprites"].pop()
        self.assertIsNone(plan.poll(15, s, c, m))

    def test_use_a_single_gold_bead_only_for_a_safe_two_sided_landing(self):
        s, c, m = unmounted()
        s.update(phase_byte=4, section_signal=3, boss=None)
        p = s["players"][2]
        stack = [(code, 1) for code in ("0x022A", "0x022D", "0x022C", "0x021E", "0x0226", "0x022B", "0x0225", "0x0224")]
        pack(p, *stack)
        m[37] = body(1150, 188)
        c[28] = dict(role=56, form=56, hp=80)
        c[29] = dict(role=56, form=56, hp=80)
        m[28], m[29] = body(866, 170, mode=1), body(1372, 215, mode=1)
        c[30]["hp"] = 0
        choice = Foothold.bead_on_landing
        aim = choice(s, c, m, True)
        self.assertEqual((aim.code, aim.slots), ("0x022A", (29,)))
        m[28]["world_x"] = 1707  # A retired slot cannot stand in for a flank.
        self.assertIsNone(choice(s, c, m, True))
        m[28]["world_x"] = 866
        m[29]["world_x"] = 1210
        self.assertIsNone(choice(s, c, m, True))
        m[29]["world_x"] = 1372
        m[29]["mode"] = 3
        self.assertIsNone(choice(s, c, m, True))
        m[29]["mode"] = 2
        for other in (stack[:-1], stack[:-1] + [("0x021B", 1)]):
            pack(p, *other)
            self.assertIsNone(choice(s, c, m, True))
