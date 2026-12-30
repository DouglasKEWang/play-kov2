"""Unit observations only. The native comparison is documented in b-specials.md."""
import unittest

if __package__:
    from . import live_special as special
    from .pgm import B, DOWN, LEFT, RIGHT, UP
else:
    import live_special as special
    from pgm import B, DOWN, LEFT, RIGHT, UP


def scene(seat=2, left=False):
    hero = dict(character_id=11, sprite_index=0, lives_with_current=1, hp_pixels=39,
                gauge_full=5, position_valid=True, weapon_id_hint="0x0243")
    s = dict(chapter=3, phase_byte=1, section_signal=3, boss=None, players={seat: hero},
             enemies=[dict(slot=1, is_boss=False, center_x=269, shape=special.REST)],
             sprites=[[0, 0, 0, 0, 0, int(left), 0]])
    c = {28: dict(role=32, form=32, hp=704), 35+seat: dict(role=13, form=13, hp=39)}
    m = {28: dict(world_x=201 if left else 363, world_y=180, vertical_offset=0, mode=6),
         35+seat: dict(world_x=282, world_y=180, vertical_offset=0, mode=2)}
    return s, c, m


class SpecialTest(unittest.TestCase):
    def setUp(self):
        self.policy = special.BossSpecial()
        self.s, self.c, self.m = scene()
        self.hero = self.s["players"][2]

    def tick(self, f, seat=2, veto=None):
        agent = self.policy
        agent.begin(f, self.s, self.c, self.m)
        e = self.s["enemies"][0] if self.s["enemies"] else None
        change = agent.engage(self.s, self.c, self.m, seat, e)
        pad = change[0] if change else 0
        keys = [0] * 4
        keys[seat-1] = pad if veto is None else veto
        agent.finish(keys)
        return pad

    def test_pre_nameplate_all_seats_and_mirroring(self):
        for i in range(1, 5):
            for left in (False, True):
                self.policy = special.BossSpecial()
                self.s, self.c, self.m = scene(i, left)
                back, side = (RIGHT, LEFT) if left else (LEFT, RIGHT)
                self.assertEqual(self.tick(0, i), back)
                self.s["sprites"][0][5] ^= 1  # normal back-step turns the sprite
                self.assertEqual([self.tick(f, i) for f in range(1, 5)], [back]*3 + [side | B])
                self.assertEqual(self.policy.target(i, self.s["enemies"]), self.s["enemies"][0])
                self.assertEqual(self.policy.events[-1]["event"], "出招")

    def test_lone_spear_can_spend_before_health_is_critical(self):
        for bars in (1, 2, 3):
            self.policy = special.BossSpecial(last_spear=True)
            self.s, self.c, self.m = scene()
            self.s["section_signal"] = 4
            self.s["players"][2]["gauge_full"] = bars
            self.assertEqual([self.tick(f) for f in range(5)], [LEFT]*4 + [RIGHT | B])
            self.s["players"][2]["gauge_full"] = bars-1
            self.c[28]["hp"] -= 7
            self.m[28]["mode"], self.m[37]["mode"] = 8, 6
            self.tick(5)
            self.assertEqual(self.policy.spent, 1)
            self.assertEqual(self.policy.events[-1]["event"], "首领扣血")

    def test_lone_spear_preserves_pair_and_target_checks(self):
        for case in ("off", "empty", "spare", "partner", "slot", "meng", "lane",
                     "blocked", "missing", "late", "nearby"):
            with self.subTest(case=case):
                self.policy = special.BossSpecial(last_spear=case != "off")
                self.s, self.c, self.m = scene()
                self.s["section_signal"] = 4
                p = self.s["players"][2]
                p["gauge_full"] = 2
                if case == "empty":
                    p["gauge_full"] = 0
                elif case == "spare":
                    p["lives_with_current"] = 2
                elif case == "partner":
                    self.s["players"][1] = dict(character_id=5, lives_with_current=1)
                elif case == "slot":
                    self.c[36] = dict(role=5, form=5, hp=8)
                elif case == "meng":
                    self.c[35] = dict(role=41, form=41, hp=250)
                elif case == "lane":
                    self.m[28]["world_y"] += 15
                elif case == "blocked":
                    self.c[30] = dict(role=56, form=56, hp=12)
                    self.m[30] = dict(self.m[28], world_x=330)
                    self.s["enemies"].append(dict(slot=3))
                elif case == "missing":
                    self.s["enemies"] = []
                elif case == "late":
                    self.c[28]["hp"] = 330
                elif case == "nearby":
                    self.s["players"][1] = dict(character_id=5, lives_with_current=1)
                    self.policy.begin(0, self.s, self.c, self.m)
                    self.s["players"].pop(1)
                self.assertEqual(self.tick(1), 0)
                self.assertFalse(self.policy.active)

    def test_preposition_after_confirmed_landing_only(self):
        for seat in range(1, 5):
            self.policy = special.BossSpecial()
            self.s, self.c, self.m = scene(seat, left=True)
            self.s.update(section_signal=4, boss=dict(name="张郃", slot=1))
            self.m[28].update(mode=1, vertical_offset=-48, world_x=112, world_y=161)
            self.assertEqual(self.tick(0, seat), 0)
            self.m[28]["vertical_offset"] = 0
            self.assertEqual(self.tick(1, seat), UP | LEFT)
            self.m[28]["mode"] = 6
            self.assertEqual(self.tick(2, seat), UP | LEFT)
            self.m[28]["mode"] = 2
            self.assertEqual(self.tick(3, seat), 0)
            self.m[28]["mode"] = 6
            self.assertEqual(self.tick(4, seat), 0)

    def test_full_reversal_near_a_crossing(self):
        self.emergency(boss_hp=177)
        self.m[28]["world_x"] = 303
        self.hero["gauge_full"] = 2
        self.assertEqual([self.tick(f) for f in range(1, 6)], [LEFT]*4 + [RIGHT | B])

    def test_entry_waits_for_the_return_of_the_rest_pose(self):
        self.m[28]["mode"] = 1
        self.assertEqual(self.tick(0), 0)
        self.m[28]["mode"] = 6
        self.assertEqual(self.tick(1), 0)
        self.s["enemies"][0]["shape"] = 0x2F7328
        self.assertEqual(self.tick(2), 0)
        self.s["enemies"][0]["shape"] = special.REST
        self.assertEqual(self.tick(3), LEFT)
        self.assertEqual(self.policy.spent, 0)

    def test_unknown_pose_delegates_after_a_bounded_wait(self):
        self.s["enemies"][0]["shape"] = None
        for f in range(60):
            self.assertEqual(self.tick(f), 0)
        self.policy.begin(60, self.s, self.c, self.m)
        self.assertIsNone(self.policy.engage(self.s, self.c, self.m, 2, self.s["enemies"][0]))
        self.assertFalse(self.policy.active)

    def test_lone_survivor_reserves_one_bar_except_in_immediate_danger(self):
        self.hero["gauge_full"] = 2
        self.c[37]["hp"] = 24
        self.c[36] = dict(hp=1)
        self.assertEqual(self.tick(0), 0)
        self.c[36]["hp"] = 0
        self.hero["lives_with_current"] = 2
        self.assertEqual(self.tick(1), 0)
        self.hero["lives_with_current"] = 1
        self.hero["gauge_full"] = 1
        self.assertEqual(self.tick(2), 0)
        self.hero["gauge_full"] = 2
        self.assertEqual(self.tick(3), LEFT)
        self.c[37]["hp"] = 10
        self.hero["gauge_full"] = 1
        self.assertEqual(self.tick(8), LEFT)
        self.hero["gauge_full"] = 0
        self.assertEqual(self.tick(11), 0)
        self.hero["gauge_full"] = 1
        self.c[28]["hp"] = 144
        self.assertEqual(self.tick(12), 0)

    def test_last_life_checked_on_all_four_seats(self):
        for i in range(1, 5):
            self.policy = special.BossSpecial()
            self.s, self.c, self.m = scene(i, left=True)
            self.policy.begin(0, self.s, self.c, self.m)
            self.policy.spent = 2
            self.s["players"][i]["gauge_full"] = 3
            self.c[i+35]["hp"] = 25
            self.assertEqual(self.tick(1, i), 0)
            self.c[i+35]["hp"] = 24
            self.assertEqual([self.tick(f, i) for f in range(2, 5)], [RIGHT, RIGHT, LEFT | B])

    def emergency(self, boss_hp=131):
        self.setUp()
        self.s.update(section_signal=4, boss=dict(name="张郃", slot=1))
        self.m[28].update(mode=2, world_x=338, world_y=172)
        self.hero.update(gauge_full=1)
        self.c[28]["hp"] = boss_hp
        self.c[37]["hp"] = 12
        self.policy.begin(0, self.s, self.c, self.m)
        self.policy.spent = 4

    def test_last_bar_checks_dragon_floor_and_waits_for_phoenix_damage(self):
        self.emergency()
        self.c[37]["hp"] = 17
        self.assertEqual(self.tick(1), 0)
        self.c[37]["hp"] = 16
        self.assertEqual([self.tick(f) for f in range(2, 7)], [DOWN]*4 + [UP | B])
        self.assertEqual(self.policy.events[-1]["move"], special.PHOENIX)
        self.hero.update(gauge_full=0)
        self.m[37]["mode"] = 6
        self.tick(7)
        self.assertEqual(self.policy.spent, 5)
        self.assertEqual(self.policy.events[-1]["event"], "耗气")
        for f in range(8, 55):
            self.tick(f)
        self.assertIn(2, self.policy.active)
        self.c[28]["hp"] = 72
        self.m[28]["mode"] = 8
        self.tick(55)
        self.assertEqual(self.policy.events[-1]["move"], special.PHOENIX)
        self.assertEqual(self.policy.events[-1]["event"], "首领扣血")

    def test_last_bar_requires_confirmed_solo_conditions_and_tail_room(self):
        for invalid in ("life", "player", "spear", "hp", "boss", "spent", "wake", "exhausted",
                        "unknown", "excess", "two_bars", "rematch"):
            with self.subTest(invalid=invalid):
                self.emergency()
                if invalid == "life":
                    self.hero["lives_with_current"] = 2
                elif invalid == "player":
                    self.c[39] = dict(hp=1)
                elif invalid == "spear":
                    self.hero["weapon_id_hint"] = "0x0242"
                elif invalid == "hp":
                    self.c[28]["hp"] = 83
                elif invalid == "boss":
                    self.s["boss"] = None
                elif invalid == "spent":
                    self.policy.spent = 1
                elif invalid == "wake":
                    self.m[28]["mode"] = 8
                elif invalid == "exhausted":
                    self.policy.spent = 5
                elif invalid == "unknown":
                    self.hero["gauge_full"] = True
                elif invalid == "excess":
                    self.hero["gauge_full"] = 6
                elif invalid == "two_bars":
                    self.hero["gauge_full"] = 2
                else:
                    self.policy.first_round_over = True
                self.assertEqual(self.tick(1), 0)
                self.assertFalse(self.policy.active)

    def test_emergency_cast_does_not_override_guard_or_recruitment(self):
        self.emergency()
        self.assertEqual(self.tick(1), DOWN)
        self.tick(2, veto=UP)
        self.assertFalse(self.policy.active)
        self.assertEqual(self.policy.events[-1]["move"], special.PHOENIX)
        self.assertEqual(self.policy.spent, 4)
        self.emergency()
        self.assertEqual(self.tick(1), DOWN)
        self.s["prompt"] = "dialogue"
        self.assertEqual(self.tick(2), 0)
        self.assertFalse(self.policy.active)
        self.emergency(boss_hp=145)
        self.assertEqual(self.tick(1), LEFT)

    def test_leave_rematch_to_the_recruitment_objective(self):
        self.c[28]["hp"] = 7
        self.assertEqual(self.tick(0), 0)
        self.c[28]["hp"] = 0
        self.assertEqual(self.tick(1), 0)
        self.c[28]["hp"] = 234
        self.assertEqual(self.tick(2), 0)
        self.assertFalse(self.policy.active)
        self.assertTrue(self.policy.first_round_over)
        self.assertEqual(self.tick(6), LEFT)

    def test_walking_away_after_crossing_does_not_trigger_a_rush(self):
        for seat in range(1, 5):
            for left in (False, True):
                self.policy = special.BossSpecial()
                self.s, self.c, self.m = scene(seat, left)
                step = -2 if left else 2
                foe = self.m[28]
                foe.update(mode=2, world_x=self.m[35+seat]["world_x"] + 11 * step)
                self.policy.begin(0, self.s, self.c, self.m)
                foe["world_x"] += step
                self.assertEqual(self.tick(1, seat), 0)
                self.assertFalse(self.policy.active)
                foe["world_x"] -= step
                self.assertEqual(self.tick(2, seat), RIGHT if left else LEFT)
                foe["world_x"] += step
                self.assertEqual(self.tick(3, seat), 0)
                self.assertFalse(self.policy.active)
                self.assertFalse(self.policy.blocked)

    def test_intercept_requires_visible_approach(self):
        self.s.update(section_signal=4, boss=dict(name="张郃", slot=1))
        self.m[28].update(mode=3, world_x=404)
        self.assertEqual(self.tick(0), 0)
        self.assertEqual(self.tick(1), 0)
        self.m[28].update(world_x=392)
        self.assertEqual([self.tick(f) for f in range(2, 7)], [LEFT]*4 + [RIGHT | B])

    def test_no_meter_for_soldiers_unknown_or_bleeding_out(self):
        for change in (dict(role=58), dict(form=18), dict(hp=0), dict(hp=219)):
            self.c[28].update(change)
            self.assertEqual(self.tick(0), 0)
            self.c[28] = scene()[1][28]
        for change in (dict(gauge_full=3), dict(gauge_full=None), dict(weapon_id_hint=None),
                       dict(weapon_id_hint="0x023F"), dict(weapon_id_hint="0x025C"),
                       dict(position_valid=False), dict(character_id=2), dict(form_hint="徐晃"),
                       dict(open_panel="items")):
            self.s["players"][2] = {**self.hero, **change}
            self.assertEqual(self.tick(0), 0)
        self.s["players"][2] = self.hero
        for change in (dict(mode=8), dict(mode=1), dict(vertical_offset=-20),
                       dict(world_y=211), dict(world_x=436), dict(world_x=241)):
            self.m[28] = {**scene()[2][28], **change}
            self.assertEqual(self.tick(0), 0)
        self.assertFalse(self.policy.active)

    def test_recheck_each_direction_and_cancel_on_veto(self):
        for change in ("face", "target", "weapon", "lane", "damage", "guard"):
            self.setUp()
            for f in range(4):
                self.assertEqual(self.tick(f), LEFT)
            if change == "face":
                self.m[28]["world_x"] = 235
            if change == "target":
                self.s["enemies"].clear()
            if change == "weapon":
                self.hero["weapon_id_hint"] = "0x0242"
            if change == "lane":
                self.m[28]["world_y"] += 22
            if change == "damage":
                self.c[37]["hp"] -= 1
            key = self.tick(4, veto=UP if change == "guard" else None)
            if change != "guard":
                self.assertEqual(key, 0)
            self.assertFalse(self.policy.active)
            self.assertEqual(self.tick(5), 0)
            self.assertEqual(self.policy.spent, 0)

    def test_blocking_minion_in_front_not_behind(self):
        self.s["enemies"].append(dict(slot=3, is_boss=False))
        self.c[30] = dict(hp=25, role=59)
        self.m[30] = dict(world_x=323, world_y=180, mode=2, vertical_offset=0)
        self.assertEqual(self.tick(0), 0)
        self.m[30]["world_x"] = 395
        self.assertEqual(self.tick(1), LEFT)
        self.m[30]["world_x"] = 310
        self.assertEqual(self.tick(2), 0)
        self.assertFalse(self.policy.active)

    def test_pause_during_cast_and_hp_confirmation(self):
        for f in range(5):
            self.tick(f)
        self.hero.update(gauge_full=4, position_valid=False)
        self.m[37]["mode"] = 6
        self.s["pause_combat"] = True
        self.tick(5)
        self.assertEqual(self.policy.events[-1]["event"], "耗气")
        self.s["players"] = {}
        self.m[28]["mode"] = 8
        self.c[28]["hp"] = 697
        self.tick(6)
        self.assertEqual(self.policy.events[-1]["event"], "首领扣血")
        self.assertEqual(self.policy.spent, 1)
        self.s, self.c, self.m = scene()
        self.assertEqual(self.tick(7), 0)

    def test_unconfirmed_cast_does_not_retry_on_global_hits(self):
        for f in range(5):
            self.tick(f)
        self.s["hit_labels"] = [dict(value=12)]
        self.hero["gauge_full"] = 4
        for f in range(5, 370):
            self.assertEqual(self.tick(f), 0)
        self.assertTrue(self.policy.blocked)
        self.assertFalse(self.policy.active)

    def test_no_followup_from_stale_frame_or_interrupted_objective(self):
        self.tick(0)
        self.tick(1)
        self.assertEqual(self.tick(4), LEFT)
        self.policy.begin(5, self.s, self.c, self.m)
        self.policy.finish((0, 0))
        self.assertFalse(self.policy.active)
        self.assertEqual(self.tick(6), 0)


if __name__ == "__main__":
    unittest.main()
